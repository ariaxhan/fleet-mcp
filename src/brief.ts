import type { Env } from './handler';
import { type Caller, sha256Hex, constantTimeEqual } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, MAX_BODY_BYTES, type Outcome } from './core';
import { computeDelta } from './delta';

const scope = (c: Caller) => [c.tenantId, c.namespaceId];
const canonical = (v: any): string => Array.isArray(v) ? `[${v.map(canonical).join(',')}]`
  : v && typeof v === 'object' ? `{${Object.keys(v).sort().map(k => `${JSON.stringify(k)}:${canonical(v[k])}`).join(',')}}` : JSON.stringify(v);
const need = (c: Caller, cap: string) => { if (!c.capabilities.includes(cap)) throw new CoreError(403, 'forbidden'); };
function object(v: any) { if (!v || typeof v !== 'object' || Array.isArray(v)) throw new CoreError(400, 'invalid_input'); return v; }
function text(v: any, max = 10000): string { if (typeof v !== 'string' || !v.trim() || v.length > max) throw new CoreError(400, 'invalid_input'); return v; }
function id(v: any) { const s = text(v, 128); if (!/^[\w.-]+$/.test(s)) throw new CoreError(400, 'invalid_input'); return s; }
function positive(v: any) { if (!Number.isSafeInteger(v) || v < 1) throw new CoreError(400, 'invalid_input'); return v as number; }
const metadata = (hash: string, version: number | null, now: Date, observed = now.toISOString(), computed = observed, source = 'd1') => ({ content_hash: hash, version, served_at: now.toISOString(), source_observed_at: observed, computed_at: computed, last_validated_at: now.toISOString(), source, cache_status: 'bypass' });
async function readOutcome(body: Record<string, any>, now: Date, version: number | null = null, observed?: string): Promise<Outcome> {
  const encoded = canonical(body), hash = await sha256Hex(encoded), size = new TextEncoder().encode(encoded).length;
  return { body: { ...body, meta: metadata(hash, version, now, observed) }, digest: hash, size };
}
const blobKey = (c: Caller, hash: string) => `${c.tenantId}/${c.namespaceId}/blobs/${hash}`;
function bodyFields(i: any) {
  const goal = text(i.goal), acceptance = i.acceptance, inputs = i.inputs, constraints = i.constraints ?? [];
  if (!Array.isArray(acceptance) || !acceptance.length || !acceptance.every(x => typeof x === 'string' && x.trim())
    || !Array.isArray(inputs) || !Array.isArray(constraints) || !constraints.every(x => typeof x === 'string')) throw new CoreError(400, 'invalid_input');
  const body = { goal, inputs, acceptance, constraints };
  if (new TextEncoder().encode(canonical(body)).length > MAX_BODY_BYTES) throw new CoreError(413, 'payload_too_large');
  return body;
}
async function head(env: Env, c: Caller, name: string) {
  const h = await env.DB.prepare('SELECT * FROM brief_heads WHERE tenant_id = ? AND namespace_id = ? AND id = ?').bind(...scope(c), name).first<any>();
  if (!h || !PERSONAL_SOURCE_REPOS.includes(h.source_repo) || !c.sourceRepos.includes(h.source_repo)) throw new CoreError(404, 'not_found');
  return h;
}
async function replay(env: Env, c: Caller, tool: string, key: string, hash: string): Promise<Outcome | null> {
  const r = await env.DB.prepare('SELECT request_hash, result FROM idempotency WHERE token_id = ? AND tool = ? AND idempotency_key = ?')
    .bind(c.tokenId, tool, key).first<any>();
  if (!r) return null;
  if (r.request_hash !== hash) throw new CoreError(409, 'idempotency_conflict');
  return { body: { ...JSON.parse(r.result), replayed: true } };
}
async function request(env: Env, c: Caller, tool: string, raw: any) {
  need(c, tool === 'brief_record_run' ? 'brief:record' : 'brief:write'); const i = object(raw), key = text(i.idempotency_key, 128);
  if (!/^[\w.-]{8,128}$/.test(key)) throw new CoreError(400, 'invalid_input');
  const { idempotency_key, ...rest } = i;
  const hash = await sha256Hex(canonical(rest));
  const prior = await replay(env, c, tool, key, hash);
  if (prior) await head(env, c, String(prior.body.id ?? prior.body.brief_id));
  return { i, key, hash, prior };
}
function receipt(env: Env, c: Caller, tool: string, key: string, hash: string, result: any, at: string) {
  return env.DB.prepare('INSERT INTO idempotency VALUES (?, ?, ?, ?, ?, ?)').bind(c.tokenId, tool, key, hash, JSON.stringify(result), at);
}
async function storedBody(env: Env, c: Caller, name: string, version: number) {
  const row = await env.DB.prepare("SELECT * FROM versions WHERE tenant_id = ? AND namespace_id = ? AND kind = 'brief' AND name = ? AND version = ?")
    .bind(...scope(c), name, version).first<any>();
  if (!row) throw new CoreError(404, 'not_found');
  const obj = await env.BLOBS.get(blobKey(c, row.content_hash));
  if (!obj) throw new CoreError(503, 'store_unavailable');
  const bytes = await obj.arrayBuffer();
  if (!constantTimeEqual(await sha256Hex(new Uint8Array(bytes)), row.content_hash)) throw new CoreError(503, 'integrity_failure');
  return { row, body: JSON.parse(new TextDecoder().decode(bytes)) };
}
async function writeBody(env: Env, c: Caller, name: string, version: number, body: any, note: string, repo: string, now: Date, source?: { commit: string; path: string }, observed = now.toISOString()) {
  const encoded = canonical(body), hash = await sha256Hex(encoded), size = new TextEncoder().encode(encoded).length, at = now.toISOString();
  await env.BLOBS.put(blobKey(c, hash), encoded, { sha256: hash });
  return { hash, statements: [
    env.DB.prepare('INSERT OR IGNORE INTO blobs VALUES (?, ?, ?, ?, ?, ?)').bind(...scope(c), hash, size, c.principalId, at),
    env.DB.prepare("INSERT INTO versions VALUES (?, ?, 'brief', ?, ?, ?, ?, 'active', ?, ?, ?, ?, ?, ?, ?)")
      .bind(...scope(c), name, version, hash, size, note, repo, source?.commit ?? '0'.repeat(40), source?.path ?? `briefs/${name}`, observed, at, c.principalId),
    env.DB.prepare("INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at) VALUES (?,?,'brief',?,?,?,?,?,?)")
      .bind(...scope(c), name, version, version === 1 ? 'created' : 'updated', repo, c.principalId, at),
    env.DB.prepare('INSERT INTO outbox (seq) VALUES (last_insert_rowid())'),
  ] };
}
export async function createBrief(env: Env, c: Caller, raw: unknown, now: Date): Promise<Outcome> {
  const tool = 'brief_create', r = await request(env, c, tool, raw); if (r.prior) return r.prior;
  const { i, key, hash } = r, body = bodyFields(i), name = i.id === undefined ? crypto.randomUUID() : id(i.id);
  const sourceRef = i.source_ref === undefined ? null : text(i.source_ref, 512);
  const repo = i.source?.repo ?? i.source_repo ?? sourceRef?.match(/^(ariaxhan\/[\w-]+)(?:#|\/|$)/)?.[1] ?? (c.sourceRepos.length === 1 ? c.sourceRepos[0] : undefined);
  const refRepo = sourceRef?.match(/^([^/#]+\/[^/#]+)(?:#|\/|$)/)?.[1];
  if (sourceRef && (!refRepo || refRepo !== repo || !PERSONAL_SOURCE_REPOS.includes(refRepo))) throw new CoreError(403, 'source_not_allowlisted');
  if (!repo || !PERSONAL_SOURCE_REPOS.includes(repo) || !c.sourceRepos.includes(repo)) throw new CoreError(403, 'source_not_allowlisted');
  if (i.source && (typeof i.source.commit !== 'string' || !/^[a-f0-9]{40}$/.test(i.source.commit) || typeof i.source.path !== 'string' || !/^[\w./-]{1,256}$/.test(i.source.path) || i.source.path.includes('..'))) throw new CoreError(400, 'invalid_input');
  if (i.source_observed_at !== undefined && (typeof i.source_observed_at !== 'string' || Number.isNaN(Date.parse(i.source_observed_at)))) throw new CoreError(400, 'invalid_input');
  const observed = new Date(Math.min(Date.parse(i.source_observed_at ?? now.toISOString()), now.getTime())).toISOString();
  const b = await writeBody(env, c, name, 1, body, 'created', repo, now, i.source, observed), result = { id: name, version: 1, content_hash: b.hash, uri: `brief://${name}` };
  try { await env.DB.batch([...b.statements,
    env.DB.prepare('INSERT INTO brief_heads VALUES (?, ?, ?, 1, ?, ?, \'open\')').bind(...scope(c), name, repo, sourceRef),
    receipt(env, c, tool, key, hash, result, now.toISOString())]); }
  catch { const p = await replay(env, c, tool, key, hash); if (p) return p; throw new CoreError(409, 'version_conflict'); }
  return { status: 201, targetId: name, digest: b.hash, body: result };
}
export async function reviseBrief(env: Env, c: Caller, raw: unknown, now: Date): Promise<Outcome> {
  const tool = 'brief_revise', r = await request(env, c, tool, raw); if (r.prior) return r.prior;
  const { i, key, hash } = r, name = id(i.brief_id), base = positive(i.base_version), note = text(i.change_note), changes = object(i.changes);
  if (!Object.keys(changes).length || Object.keys(changes).some(k => !['goal','inputs','acceptance','constraints'].includes(k))) throw new CoreError(400, 'invalid_input');
  const h = await head(env, c, name); if (h.current_version !== base) throw new CoreError(409, 'version_conflict', { current_version: h.current_version });
  const prior = await storedBody(env, c, name, base), body = bodyFields({ ...prior.body, ...changes }), version = base + 1;
  const b = await writeBody(env, c, name, version, body, note, h.source_repo, now, { commit: prior.row.source_commit, path: prior.row.source_path }, prior.row.source_observed_at), result = { id: name, version, content_hash: b.hash };
  try { await env.DB.batch([...b.statements,
    env.DB.prepare('UPDATE brief_heads SET current_version = ? WHERE tenant_id = ? AND namespace_id = ? AND id = ?').bind(version, ...scope(c), name),
    receipt(env, c, tool, key, hash, result, now.toISOString())]); }
  catch { const p = await replay(env, c, tool, key, hash); if (p) return p; throw new CoreError(409, 'version_conflict'); }
  return { status: 201, targetId: name, digest: b.hash, body: result };
}
function runShape(row: any) { return { ...row, lesson_ids: JSON.parse(row.lesson_ids), uri: `run://${row.brief_id}/${row.n}` }; }
export async function recordBriefRun(env: Env, c: Caller, raw: unknown, now: Date, retries = 8): Promise<Outcome> {
  const tool = 'brief_record_run', r = await request(env, c, tool, raw); if (r.prior) return r.prior;
  const { i, key, hash } = r, name = id(i.brief_id), version = positive(i.brief_version), h = await head(env, c, name);
  const summary = text(i.summary), worker = i.worker === undefined ? c.principalId : text(i.worker, 128), lessons = i.lesson_ids ?? [];
  if (!['done','failed','blocked','machine','preempted','retired'].includes(i.outcome) || typeof i.duration_s !== 'number' || !Number.isFinite(i.duration_s) || i.duration_s < 0
    || !Array.isArray(lessons) || !lessons.every(x => typeof x === 'string') || (i.bench_session !== undefined && typeof i.bench_session !== 'string')) throw new CoreError(400, 'invalid_input');
  const pin = await env.DB.prepare("SELECT 1 AS x FROM versions WHERE tenant_id = ? AND namespace_id = ? AND kind = 'brief' AND name = ? AND version = ?").bind(...scope(c), name, version).first();
  if (!pin) throw new CoreError(404, 'not_found');
  // The sequence allocation, run insertion, feed event and retry receipt share one transaction.
  const row = await env.DB.prepare('SELECT COALESCE(MAX(n), 0) + 1 AS n FROM brief_runs WHERE tenant_id = ? AND namespace_id = ? AND brief_id = ?').bind(...scope(c), name).first<any>();
  const n = row.n, at = now.toISOString(), result = { brief_id: name, brief_version: version, n, uri: `run://${name}/${n}` };
  try { await env.DB.batch([
    env.DB.prepare('INSERT INTO brief_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)').bind(...scope(c), name, n, version, i.outcome, summary, i.duration_s, worker, JSON.stringify(lessons), i.bench_session ?? null, at),
    env.DB.prepare("UPDATE brief_heads SET state = ? WHERE tenant_id = ? AND namespace_id = ? AND id = ?").bind(i.outcome === 'done' ? 'done' : i.outcome === 'retired' ? 'retired' : 'open', ...scope(c), name),
    env.DB.prepare("INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at) VALUES (?,?,'run',?,?,'created',?,?,?)").bind(...scope(c), `${name}/${n}`, n, h.source_repo, c.principalId, at),
    receipt(env, c, tool, key, hash, result, at)]); }
  catch { const p = await replay(env, c, tool, key, hash); if (p) return p; if (retries) return recordBriefRun(env, c, raw, now, retries - 1); throw new CoreError(409, 'version_conflict'); }
  return { status: 201, targetId: `${name}/${n}`, body: result };
}
export async function briefRunHistory(env: Env, c: Caller, p: URLSearchParams, now: Date): Promise<Outcome> {
  need(c, 'brief:read'); const name = id(p.get('id') ?? p.get('brief_id')); await head(env, c, name);
  const rows = await env.DB.prepare('SELECT brief_id,n,brief_version,outcome,summary,duration_s,worker,lesson_ids,bench_session,created_at FROM brief_runs WHERE tenant_id = ? AND namespace_id = ? AND brief_id = ? ORDER BY n').bind(...scope(c), name).all<any>();
  return { ...await readOutcome({ id: name, runs: rows.results.map(runShape) }, now, rows.results.at(-1)?.n ?? 0, rows.results.at(-1)?.created_at), targetId: name };
}
export async function getBriefRun(env: Env, c: Caller, p: URLSearchParams, now: Date): Promise<Outcome> {
  const out = await briefRunHistory(env, c, p, now), n = positive(Number(p.get('n'))), run = (out.body.runs as any[]).find(x => x.n === n);
  if (!run) throw new CoreError(404, 'not_found'); return { ...await readOutcome(run, now, run.n, run.created_at), targetId: run.uri };
}
export async function getBrief(env: Env, c: Caller, p: URLSearchParams, now: Date): Promise<Outcome> {
  need(c, 'brief:read'); const name = id(p.get('id')), h = await head(env, c, name);
  const version = p.has('version') ? positive(Number(p.get('version'))) : h.current_version;
  if (p.has('include_runs') && !['true','false'].includes(p.get('include_runs')!)) throw new CoreError(400, 'invalid_input');
  const { row, body } = await storedBody(env, c, name, version), out: any = { id: name, version, content_hash: row.content_hash, current_version: h.current_version,
    body_encoding: 'canonical-json', source_ref: h.source_ref, state: h.state, provenance: row.source_commit === '0'.repeat(40) ? { origin: 'authored' } : { repo: row.source_repo, commit: row.source_commit, path: row.source_path }, meta: { version, content_hash: row.content_hash, served_at: now.toISOString(), source_observed_at: row.source_observed_at, computed_at: row.created_at, last_validated_at: now.toISOString(), source: 'r2', cache_status: 'bypass' } };
  if (p.has('since_version')) {
    const since = positive(Number(p.get('since_version')));
    if (since > version) throw new CoreError(400, 'invalid_input');
    if (since === version) out.unchanged = true;
    else { const old = await storedBody(env, c, name, since); out.delta = computeDelta(canonical(old.body), canonical(body), since, version); out.field_changes = Object.fromEntries(Object.keys(body).filter(k => canonical(old.body[k]) !== canonical(body[k])).map(k => [k, { before: old.body[k], after: body[k] }])); if (!out.delta) { out.body = body; out.delta_skipped = 'unavailable'; } }
  } else Object.assign(out, body, { body_text: canonical(body) });
  if (p.get('include_runs') !== 'false') out.runs = ((await briefRunHistory(env, c, new URLSearchParams({ id: name }), now)).body.runs as any[]).slice(-5).reverse();
  return { targetId: name, digest: row.content_hash, size: new TextEncoder().encode(canonical(out)).length, body: out };
}
export async function listBriefs(env: Env, c: Caller, p: URLSearchParams, now: Date): Promise<Outcome> {
  need(c, 'brief:read'); const state = p.get('state'), limit = Number(p.get('limit') ?? 50), cursor = p.get('cursor') ?? '';
  if ((state && !['open','done','retired'].includes(state)) || !Number.isInteger(limit) || limit < 1 || limit > 200 || cursor.length > 128) throw new CoreError(400, 'invalid_input');
  const rows = await env.DB.prepare('SELECT * FROM brief_heads WHERE tenant_id = ? AND namespace_id = ? AND id > ? ORDER BY id').bind(...scope(c), cursor).all<any>();
  const eligible = rows.results.filter(h => PERSONAL_SOURCE_REPOS.includes(h.source_repo) && c.sourceRepos.includes(h.source_repo)
    && (!state || h.state === state) && (!p.has('source_ref') || h.source_ref === p.get('source_ref')));
  const briefs = [];
  for (const h of eligible.slice(0, limit)) {
    const b = await storedBody(env, c, h.id, h.current_version), run = await env.DB.prepare('SELECT outcome FROM brief_runs WHERE tenant_id = ? AND namespace_id = ? AND brief_id = ? ORDER BY n DESC LIMIT 1').bind(...scope(c), h.id).first<any>();
    briefs.push({ id: h.id, version: h.current_version, goal: b.body.goal, state: h.state, source_ref: h.source_ref, last_run_outcome: run?.outcome ?? null });
  }
  return readOutcome({ briefs, next_cursor: eligible.length > limit ? briefs[briefs.length - 1].id : null }, now);
}
