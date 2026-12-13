import { resourceAllowed } from './allowlist-admin';
import type { Env } from './handler';
import { type Caller, sha256Hex } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, type Outcome } from './core';
import { SOURCE_DB } from './recall-store';

// Handoff (PRD 3.2): fenced checkpoints, version-pinned resume with per-source watermarks,
// stable attempt ids, cancellation and supersession. One path; no parallel resume mechanism.
const ID = /^[\w.:#-]{1,128}$/;
const MAX_STATE_BYTES = 64 * 1024; // Design decision.
const MAX_PINS = 200, LESSON_CAP = 50; // Design decisions.

const canonical = (v: unknown): string => Array.isArray(v) ? `[${v.map(canonical).join(',')}]`
  : v && typeof v === 'object' ? `{${Object.keys(v).sort().map(k => `${JSON.stringify(k)}:${canonical((v as any)[k])}`).join(',')}}`
  : JSON.stringify(v);
const need = (c: Caller, cap: string) => { if (!c.capabilities.includes(cap)) throw new CoreError(403, 'forbidden'); };
const str = (v: unknown, re = ID) => { if (typeof v !== 'string' || !re.test(v)) throw new CoreError(400, 'invalid_input'); return v; };
const obj = (v: unknown): Record<string, any> => { if (!v || typeof v !== 'object' || Array.isArray(v)) throw new CoreError(400, 'invalid_input'); return v as any; };
const scope = (c: Caller) => [c.tenantId, c.namespaceId] as const;
const attemptId = (session: string, n: number) => `${session}#${n}`;

/** Runs a write once per (token, tool, key); a replay returns the original result, a different request conflicts. */
async function idempotent(env: Env, c: Caller, tool: string, key: string, request: unknown, now: Date,
  run: () => Promise<Outcome>): Promise<Outcome> {
  const hash = await sha256Hex(canonical(request));
  const prior = await env.DB.prepare('SELECT request_hash, result FROM idempotency WHERE token_id = ? AND tool = ? AND idempotency_key = ?')
    .bind(c.tokenId, tool, key).first<{ request_hash: string; result: string }>();
  if (prior) {
    if (prior.request_hash !== hash) throw new CoreError(409, 'idempotency_conflict');
    return { body: { ...JSON.parse(prior.result), replayed: true } };
  }
  const out = await run();
  await env.DB.prepare('INSERT OR IGNORE INTO idempotency VALUES (?, ?, ?, ?, ?, ?)')
    .bind(c.tokenId, tool, key, hash, JSON.stringify(out.body), now.toISOString()).run();
  return out;
}

async function session(env: Env, c: Caller, id: string) {
  if (!await resourceAllowed(env,c,'session',id)) throw new CoreError(404,'not_found');
  const row = await env.DB.prepare('SELECT * FROM handoff_sessions WHERE tenant_id = ? AND namespace_id = ? AND session = ?')
    .bind(...scope(c), id).first<any>();
  if (!row) throw new CoreError(404, 'not_found');
  return row;
}

/** Starts an attempt: takes the next fencing generation and supersedes any attempt still running. */
export async function startAttempt(env: Env, c: Caller, raw: unknown, now: Date): Promise<Outcome> {
  need(c, 'handoff:write');
  const i = obj(raw), id = str(i.session), key = str(i.idempotency_key, /^[\w.-]{8,128}$/), worker = str(i.worker);
  if (!await resourceAllowed(env,c,'session',id)) throw new CoreError(403,'forbidden');
  const task = str(i.task, /^[\w./#:-]{1,200}$/);
  return idempotent(env, c, 'handoff_start_attempt', key, { session: id, worker, task }, now, async () => {
    const at = now.toISOString(), [t, n] = scope(c);
    await env.DB.prepare(`INSERT OR IGNORE INTO handoff_sessions VALUES (?, ?, ?, ?, 'active', 0, 0, 0, ?, ?)`).bind(t, n, id, task, at, at).run();
    const s = await session(env, c, id);
    if (s.task !== task) throw new CoreError(409, 'task_mismatch');
    const num = s.attempt_count + 1, fence = s.fence + 1, aid = attemptId(id, num);
    // Compare-and-set on the fence: a racing starter loses with a conflict instead of reusing a generation.
    const claim = await env.DB.prepare(`UPDATE handoff_sessions SET fence = ?, attempt_count = ?, status = 'active', updated_at = ?
      WHERE tenant_id = ? AND namespace_id = ? AND session = ? AND fence = ?`).bind(fence, num, at, t, n, id, s.fence).run();
    if (!(claim as any).changes && (claim as any).meta?.changes === 0) throw new CoreError(409, 'fence_conflict');
    const live = await env.DB.prepare(`SELECT attempt_id FROM handoff_attempts WHERE tenant_id = ? AND namespace_id = ? AND session = ? AND state = 'running'`)
      .bind(t, n, id).all<{ attempt_id: string }>();
    await env.DB.batch([
      env.DB.prepare(`UPDATE handoff_attempts SET state = 'superseded', superseded_by = ?, ended_at = ?
        WHERE tenant_id = ? AND namespace_id = ? AND session = ? AND state = 'running'`).bind(aid, at, t, n, id),
      env.DB.prepare(`INSERT INTO handoff_attempts VALUES (?, ?, ?, ?, ?, ?, ?, 'running', NULL, NULL, NULL, NULL, ?, NULL)`)
        .bind(t, n, id, num, aid, worker, fence, at),
    ]);
    return { status: 201, targetId: aid, body: { session: id, attempt_id: aid, attempt_n: num, fence,
      superseded: live.results.map(r => r.attempt_id) } };
  });
}

interface Pins { docs: Record<string, number>; issues: { repo: string; number: number; version: number }[] }
function validatePins(raw: unknown): Pins {
  const p = raw === undefined ? {} : obj(raw), docs = p.docs === undefined ? {} : obj(p.docs), issues = p.issues ?? [];
  if (!Array.isArray(issues) || Object.keys(docs).length + issues.length > MAX_PINS) throw new CoreError(400, 'invalid_input');
  for (const [k, v] of Object.entries(docs)) if (!Number.isInteger(v) || (v as number) < 1 || k.length > 512) throw new CoreError(400, 'invalid_input');
  for (const x of issues) if (!x || typeof x.repo !== 'string' || !Number.isInteger(x.number) || !Number.isInteger(x.version) || x.version < 1) throw new CoreError(400, 'invalid_input');
  return { docs: docs as Record<string, number>, issues };
}

/** Saves an immutable checkpoint. A write under a stale fence, or by a non-running attempt, is rejected. */
export async function saveCheckpoint(env: Env, c: Caller, raw: unknown, now: Date): Promise<Outcome> {
  need(c, 'handoff:write');
  const i = obj(raw), id = str(i.session), key = str(i.idempotency_key, /^[\w.-]{8,128}$/), aid = str(i.attempt_id);
  if (!Number.isInteger(i.fence)) throw new CoreError(400, 'invalid_input');
  const state = obj(i.state), pins = validatePins(i.pins);
  const stateJson = canonical(state);
  if (new TextEncoder().encode(stateJson).length > MAX_STATE_BYTES) throw new CoreError(413, 'payload_too_large');
  const note = i.note === undefined ? null : String(i.note).slice(0, 1000);
  return idempotent(env, c, 'handoff_save_checkpoint', key, { id, aid, fence: i.fence, state, pins, note }, now, async () => {
    const [t, n] = scope(c), s = await session(env, c, id);
    const a = await env.DB.prepare('SELECT * FROM handoff_attempts WHERE tenant_id = ? AND namespace_id = ? AND attempt_id = ? AND session = ?')
      .bind(t, n, aid, id).first<any>();
    if (!a) throw new CoreError(404, 'not_found');
    if (i.fence < s.fence || a.fence !== i.fence)
      throw new CoreError(409, 'stale_fence', { current_fence: s.fence, attempt_state: a.state });
    if (a.state !== 'running') throw new CoreError(409, 'attempt_not_running', { attempt_state: a.state });
    // Pins must name versions that exist: a checkpoint never pins something it could not later serve.
    for (const [name, v] of Object.entries(pins.docs)) {
      const row = await env.DB.prepare(`SELECT 1 AS x FROM versions WHERE tenant_id = ? AND namespace_id = ? AND kind = 'doc' AND name = ? AND version = ?`)
        .bind(t, n, name, v).first();
      if (!row) throw new CoreError(422, 'pin_not_found', { name, version: v });
    }
    for (const x of pins.issues) {
      if (!PERSONAL_SOURCE_REPOS.includes(x.repo) || !c.sourceRepos.includes(x.repo)) throw new CoreError(403, 'source_not_allowlisted');
      const row = await env.DB.prepare('SELECT 1 AS x FROM issue_snapshots WHERE tenant_id = ? AND namespace_id = ? AND repo = ? AND number = ? AND version = ?')
        .bind(t, n, x.repo, x.number, x.version).first();
      if (!row) throw new CoreError(422, 'pin_not_found', { repo: x.repo, number: x.number, version: x.version });
    }
    const marks = await watermarks(env, c);
    const num = s.checkpoint_count + 1, cid = `${id}/${num}`, at = now.toISOString();
    const hash = await sha256Hex(canonical({ state, pins, fence: a.fence }));
    await env.DB.batch([
      env.DB.prepare(`INSERT INTO handoff_checkpoint_state VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
        .bind(t, n, id, num, cid, aid, a.fence, stateJson, JSON.stringify(pins), JSON.stringify(marks), note, at),
      env.DB.prepare(`INSERT INTO handoff_checkpoints VALUES (?, ?, ?, ?, ?)`).bind(t, n, cid, hash, at),
      env.DB.prepare(`UPDATE handoff_sessions SET checkpoint_count = ?, updated_at = ? WHERE tenant_id = ? AND namespace_id = ? AND session = ?`)
        .bind(num, at, t, n, id),
    ]);
    return { status: 201, targetId: cid, digest: hash, body: { checkpoint_id: cid, checkpoint_n: num, attempt_id: aid, fence: a.fence, saved_at: at, watermarks: marks } };
  });
}

/** Per-source watermarks at this instant: doc change-feed sequence, issue coverage, newest agent lesson. */
async function watermarks(env: Env, c: Caller) {
  const [t, n] = scope(c);
  const docs = await env.DB.prepare('SELECT COALESCE(MAX(seq), 0) AS seq FROM change_events WHERE tenant_id = ? AND namespace_id = ?').bind(t, n).first<{ seq: number }>();
  const cov = await env.DB.prepare('SELECT repo, covered_through FROM issue_coverage WHERE tenant_id = ? AND namespace_id = ?').bind(t, n).all<any>();
  const les = await env.DB.prepare('SELECT MAX(updated_at) AS at FROM recall_lessons WHERE tenant_id = ? AND namespace_id = ?').bind(t, n).first<{ at: string | null }>();
  return {
    docs: c.capabilities.includes('context:read') ? { change_seq: docs?.seq ?? 0 } : null,
    issues: c.capabilities.includes('issue:read') ? Object.fromEntries(cov.results.filter(r => c.sourceRepos.includes(r.repo)).map(r => [r.repo, r.covered_through])) : null,
    lessons: c.capabilities.includes('recall:read') ? { updated_through: les?.at ?? null } : null,
  };
}

/** Resume: the latest checkpoint plus composition against the pinned versions. Pinned versions are never replaced by newer ones. */
export async function resume(env: Env, c: Caller, p: URLSearchParams): Promise<Outcome> {
  need(c, 'handoff:read');
  const id = str(p.get('session')), [t, n] = scope(c), s = await session(env, c, id);
  const cp = await env.DB.prepare(`SELECT * FROM handoff_checkpoint_state WHERE tenant_id = ? AND namespace_id = ? AND session = ?
    ORDER BY checkpoint_n DESC LIMIT 1`).bind(t, n, id).first<any>();
  const attempts = await env.DB.prepare(`SELECT attempt_id, state, fence FROM handoff_attempts WHERE tenant_id = ? AND namespace_id = ? AND session = ? ORDER BY attempt_n DESC LIMIT 1`)
    .bind(t, n, id).first<any>();
  const base = { session: id, session_status: s.status, current_fence: s.fence, latest_attempt: attempts ?? null };
  // The server never fabricates a checkpoint (PRD 3.2): no checkpoint resumes to run history only, labeled partial.
  if (!cp) return { targetId: id, body: { ...base, checkpoint: null, complete: false, partial: true,
    partial_reasons: [{ source: 'checkpoint', reason: 'no_checkpoint' }], composition: null } };

  if (!await resourceAllowed(env,c,'checkpoint',`${id}/${cp.checkpoint_n}`)) throw new CoreError(404,'not_found');
  const pins: Pins = JSON.parse(cp.pins), marks = JSON.parse(cp.watermarks), reasons: { source: string; reason: string }[] = [];
  const composition: Record<string, unknown> = {};

  // Docs: report pinned vs current. Bodies come from the pinned version only; a newer version is flagged, never silently served.
  if (marks.docs === null || !c.capabilities.includes('context:read')) {
    if (Object.keys(pins.docs).length || marks.docs !== null) reasons.push({ source: 'docs', reason: 'not_authorized' });
  } else {
    const events = await env.DB.prepare(`SELECT seq, name, version, change_kind FROM change_events WHERE tenant_id = ? AND namespace_id = ? AND seq > ? AND kind = 'doc' ORDER BY seq LIMIT 500`)
      .bind(t, n, marks.docs.change_seq).all<any>();
    const pinned: unknown[] = [];
    for (const [name, v] of Object.entries(pins.docs)) {
      const repo = name.split('/').slice(0, 2).join('/');
      if (!c.sourceRepos.includes(repo) || !await resourceAllowed(env,c,'document',name,{source_repo:repo,path:name.split('/').slice(2).join('/'),version:String(v)}) || !await resourceAllowed(env,c,'source_path',name,{source_repo:repo,path:name.split('/').slice(2).join('/'),version:String(v)})) { reasons.push({ source: `doc:${name}`, reason: 'not_authorized' }); continue; }
      const cur = await env.DB.prepare('SELECT current_version AS v FROM resources WHERE tenant_id = ? AND namespace_id = ? AND kind = \'doc\' AND name = ?').bind(t, n, name).first<{ v: number }>();
      const row = await env.DB.prepare(`SELECT content_hash, status FROM versions WHERE tenant_id = ? AND namespace_id = ? AND kind = 'doc' AND name = ? AND version = ?`).bind(t, n, name, v).first<any>();
      if (!row) { reasons.push({ source: `doc:${name}`, reason: 'pinned_version_missing' }); continue; }
      pinned.push({ name, pinned_version: v, pinned_content_hash: row.content_hash, current_version: cur?.v ?? null,
        changed: (cur?.v ?? null) !== v, read_with: `exemplar_get_doc version=${v}` });
    }
    composition.docs = { watermark: marks.docs, pinned, events_since_checkpoint: (await Promise.all(events.results.map(async e => c.sourceRepos.some(r => e.name.startsWith(`${r}/`)) && await resourceAllowed(env,c,'document',e.name,{version:String(e.version)}) ? e : null))).filter(Boolean),
      events_truncated: events.results.length >= 500 };
  }

  if (marks.issues === null || !c.capabilities.includes('issue:read')) {
    if (pins.issues.length) reasons.push({ source: 'issues', reason: 'not_authorized' });
  } else {
    const out: unknown[] = [];
    for (const x of pins.issues) {
      if (!c.sourceRepos.includes(x.repo)) { reasons.push({ source: `issue:${x.repo}#${x.number}`, reason: 'not_authorized' }); continue; }
      const head = await env.DB.prepare('SELECT version, invalidated FROM issue_heads WHERE tenant_id = ? AND namespace_id = ? AND repo = ? AND number = ?').bind(t, n, x.repo, x.number).first<any>();
      if (!head) { reasons.push({ source: `issue:${x.repo}#${x.number}`, reason: 'source_unavailable' }); continue; }
      out.push({ repo: x.repo, number: x.number, pinned_version: x.version, current_version: head.version, changed: head.version !== x.version,
        invalidated: !!head.invalidated, read_with: `issue_get since_version=${x.version}` });
    }
    composition.issues = { watermark: marks.issues, pinned: out };
  }

  if (marks.lessons !== null && c.capabilities.includes('recall:read') && await resourceAllowed(env,c,'source_db',SOURCE_DB) && await resourceAllowed(env,c,'lesson_collection',SOURCE_DB)) {
    const les = await env.DB.prepare(`SELECT id, version, kind FROM recall_lessons WHERE tenant_id = ? AND namespace_id = ? AND moderation = 'active' AND status = 'active'
      AND updated_at > ? ORDER BY updated_at LIMIT ?`).bind(t, n, marks.lessons.updated_through ?? '', LESSON_CAP + 1).all<any>();
    composition.lessons = { watermark: marks.lessons, since_checkpoint: les.results.slice(0, LESSON_CAP), truncated: les.results.length > LESSON_CAP,
      note: 'Lesson ids only; read text through recall_query, which enforces quarantine.' };
  }
  for (const k of ['docs', 'issues', 'lessons'] as const)
    if (!(k in composition) && !reasons.some(r => r.source === k || r.source.startsWith(`${k.slice(0, -1)}:`)))
      reasons.push({ source: k, reason: 'not_authorized' });

  const partial = reasons.length > 0;
  return { targetId: cp.checkpoint_id, digest: await sha256Hex(canonical(cp.state)), body: { ...base, complete: !partial, partial, partial_reasons: reasons,
    checkpoint: { checkpoint_id: cp.checkpoint_id, checkpoint_n: cp.checkpoint_n, attempt_id: cp.attempt_id, fence: cp.fence, saved_at: cp.saved_at,
      state: JSON.parse(cp.state), pins, watermarks: marks, note: cp.note, stale_fence: cp.fence < s.fence },
    composition } };
}

/** Cancels an attempt. Records the reason; a finished attempt cannot be cancelled. */
export async function cancelAttempt(env: Env, c: Caller, raw: unknown, now: Date): Promise<Outcome> {
  need(c, 'handoff:write');
  const i = obj(raw), key = str(i.idempotency_key, /^[\w.-]{8,128}$/), aid = str(i.attempt_id), reason = String(i.reason ?? '').slice(0, 500);
  return idempotent(env, c, 'handoff_cancel_attempt', key, { aid, reason }, now, async () => {
    const [t, n] = scope(c), at = now.toISOString();
    const a = await env.DB.prepare('SELECT * FROM handoff_attempts WHERE tenant_id = ? AND namespace_id = ? AND attempt_id = ?').bind(t, n, aid).first<any>();
    if (!a) throw new CoreError(404, 'not_found');
    if (a.state !== 'running') throw new CoreError(409, 'attempt_not_running', { attempt_state: a.state });
    await env.DB.prepare(`UPDATE handoff_attempts SET state = 'cancelled', cancel_reason = ?, ended_at = ? WHERE tenant_id = ? AND namespace_id = ? AND attempt_id = ? AND state = 'running'`)
      .bind(reason, at, t, n, aid).run();
    return { targetId: aid, body: { attempt_id: aid, state: 'cancelled', cancel_reason: reason, ended_at: at } };
  });
}

/** Ends an attempt with an outcome and sets the session status. */
export async function finishAttempt(env: Env, c: Caller, raw: unknown, now: Date): Promise<Outcome> {
  need(c, 'handoff:write');
  const i = obj(raw), key = str(i.idempotency_key, /^[\w.-]{8,128}$/), aid = str(i.attempt_id);
  const outcome = String(i.outcome);
  if (!['done', 'failed', 'blocked', 'preempted'].includes(outcome)) throw new CoreError(400, 'invalid_input');
  const summary = String(i.summary ?? '').slice(0, 1000);
  if (!Number.isInteger(i.fence)) throw new CoreError(400, 'invalid_input');
  return idempotent(env, c, 'handoff_finish_attempt', key, { aid, outcome, summary, fence: i.fence }, now, async () => {
    const [t, n] = scope(c), at = now.toISOString();
    const a = await env.DB.prepare('SELECT * FROM handoff_attempts WHERE tenant_id = ? AND namespace_id = ? AND attempt_id = ?').bind(t, n, aid).first<any>();
    if (!a) throw new CoreError(404, 'not_found');
    const s = await session(env, c, a.session);
    if (i.fence < s.fence || a.fence !== i.fence) throw new CoreError(409, 'stale_fence', { current_fence: s.fence, attempt_state: a.state });
    if (a.state !== 'running') throw new CoreError(409, 'attempt_not_running', { attempt_state: a.state });
    const state = outcome === 'done' ? 'completed' : 'failed';
    await env.DB.batch([
      env.DB.prepare(`UPDATE handoff_attempts SET state = ?, outcome = ?, summary = ?, ended_at = ? WHERE tenant_id = ? AND namespace_id = ? AND attempt_id = ?`)
        .bind(state, outcome, summary, at, t, n, aid),
      env.DB.prepare(`UPDATE handoff_sessions SET status = ?, updated_at = ? WHERE tenant_id = ? AND namespace_id = ? AND session = ?`)
        .bind(outcome === 'done' ? 'completed' : 'active', at, t, n, a.session),
    ]);
    return { targetId: aid, body: { attempt_id: aid, state, outcome, ended_at: at } };
  });
}

/** Run history for a task: every attempt with stable id, state, supersession link and its checkpoint ids. */
export async function runHistory(env: Env, c: Caller, p: URLSearchParams): Promise<Outcome> {
  need(c, 'handoff:read');
  const task = str(p.get('task'), /^[\w./#:-]{1,200}$/), [t, n] = scope(c);
  const rows = await env.DB.prepare(`SELECT a.attempt_id, a.session, a.attempt_n, a.worker, a.fence, a.state, a.superseded_by, a.cancel_reason, a.outcome, a.summary, a.started_at, a.ended_at
    FROM handoff_attempts a JOIN handoff_sessions s ON s.tenant_id = a.tenant_id AND s.namespace_id = a.namespace_id AND s.session = a.session
    WHERE a.tenant_id = ? AND a.namespace_id = ? AND s.task = ? ORDER BY a.started_at, a.session, a.attempt_n LIMIT 500`).bind(t, n, task).all<any>();
  const cps = await env.DB.prepare(`SELECT k.attempt_id, k.checkpoint_id FROM handoff_checkpoint_state k JOIN handoff_sessions s
    ON s.tenant_id = k.tenant_id AND s.namespace_id = k.namespace_id AND s.session = k.session
    WHERE k.tenant_id = ? AND k.namespace_id = ? AND s.task = ? ORDER BY k.checkpoint_n`).bind(t, n, task).all<any>();
  const runs = rows.results.map(r => ({ ...r, checkpoint_ids: cps.results.filter(k => k.attempt_id === r.attempt_id).map(k => k.checkpoint_id) }));
  const last = runs.length ? runs[runs.length - 1] : null;
  return { targetId: task, body: { task, runs, prior_attempt: runs.length > 1 ? runs[runs.length - 2] : null, latest_attempt: last,
    truncated: rows.results.length >= 500 } };
}

export async function listSessions(env: Env, c: Caller, p: URLSearchParams): Promise<Outcome> {
  need(c, 'handoff:read');
  const state = p.get('state'), lim = Math.min(Math.max(Number(p.get('limit') ?? 50) || 50, 1), 200), [t, n] = scope(c);
  if (state && !['active', 'completed', 'abandoned', 'dead'].includes(state)) throw new CoreError(400, 'invalid_input');
  const rows = await env.DB.prepare(`SELECT session, task, status, fence, attempt_count, checkpoint_count, updated_at FROM handoff_sessions
    WHERE tenant_id = ? AND namespace_id = ? ${state ? 'AND status = ?' : ''} ORDER BY updated_at DESC LIMIT ?`)
    .bind(...(state ? [t, n, state, lim] : [t, n, lim])).all<any>();
  const permitted = await Promise.all(rows.results.map(async r => await resourceAllowed(env,c,'session',r.session) ? r : null));
  return { body: { sessions: permitted.filter(Boolean) } };
}
