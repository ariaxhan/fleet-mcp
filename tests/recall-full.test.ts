import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';
import { generateKeyPairSync } from 'node:crypto';
import { handle } from '../src/handler';
import { hmacHex } from '../src/auth';
import { PERSONAL_SOURCE_REPOS } from '../src/core';
import { connector } from '../src/issues';
import { recallQuery, recallHealth, syncRecall, SOURCE_DB } from '../src/recall';
import { setup, KEY } from './harness';
// @ts-ignore: plain ESM sidecar module
import { signRequest } from '../sidecar/fleet-sidecar.mjs';

const MACHINE = 'm_' + 'd'.repeat(32);
const p = (s: string) => new URLSearchParams(s);
const ago = (s: number) => new Date(Date.now() - s * 1000).toISOString();
const hb = { last_seq: 1, outbox_depth: 0, dropped_for_boundary: 0 };
const CAPS = ['recall:read', 'recall:health', 'recall:sync', 'recall:write', 'recall:flag', 'recall:moderate', 'admin', 'fleet:read', 'fleet:write', 'context:read'];
const admin = { ...connector, capabilities: CAPS };

async function rig(withMachine = true) {
  const s = await setup();
  const { publicKey, privateKey } = generateKeyPairSync('ed25519');
  if (withMachine) s.db.prepare(`INSERT INTO machines VALUES (?, ?, 'personal', 'personal-docs', '2026-11-23', NULL)`)
    .run(MACHINE, publicKey.export({ format: 'der', type: 'spki' }).subarray(12).toString('base64url'));
  const tokenFor = async (name: string, caps: string[]) => {
    const id = name.padEnd(32, 'e').replace(/[^a-f0-9]/g, 'e').slice(0, 32), token = `fmt_${id}.${'C'.repeat(43)}`;
    s.db.prepare(`INSERT INTO tokens VALUES (?, ?, 1, ?, 'personal', 'personal-docs', ?, ?, 'test', '2026-01-01', '2099-01-01T00:00:00Z', NULL)`)
      .run(id, await hmacHex(KEY, token), name, JSON.stringify(caps), JSON.stringify(PERSONAL_SOURCE_REPOS));
    return token;
  };
  const signed = async (method: string, path: string, payload?: unknown) => {
    const body = payload === undefined ? '' : JSON.stringify(payload);
    const r = await handle(new Request(`https://fixture${path}`, { method, body: method === 'GET' ? undefined : body,
      headers: signRequest(privateKey, MACHINE, method, path, body) }), s.env);
    return { status: r.status, body: await r.json() as any };
  };
  if (withMachine) await signed('POST', '/ingest/fleet', { sidecar_version: 't', records: [], heartbeat: hb });
  const op = await tokenFor('op', CAPS);
  const flagger = await tokenFor('flagger', ['recall:read', 'recall:flag']);
  return { ...s, op, flagger, signed };
}
const sync = (env: any, lessons: any[], at = new Date()) => syncRecall(env, admin, { source_repo: 'ariaxhan/fleet-mcp', source_db: SOURCE_DB,
  observed_at: at.toISOString(), report: { schema_version: 'v1', drift_flags: ['x'], errors_last_write: null }, lessons }, new Date());
const L = (id: string, what: string, why = 'because', kind = 'gotcha') => ({ id, kind, what, why, hit_count: 0, last_recalled: null });

test('BM25 ranking: rarer terms and field weight decide order, ties are deterministic', async () => {
  const { env } = await rig();
  await sync(env, [L('a', 'deploy the worker with wrangler', 'staging'), L('b', 'wrangler wrangler deploy deploy', 'x'),
    L('c', 'unrelated note', 'wrangler is mentioned only here'), L('d', 'sqlite tuning', 'index pages')]);
  const r: any = await recallQuery(env, admin, p('query=wrangler deploy'), new Date());
  assert.deepEqual(r.body.lessons.map((x: any) => x.id), ['b', 'a', 'c']);
  assert.ok(r.body.lessons[0].score > r.body.lessons[1].score);
  assert.equal(r.body.total_matches, 3);
  assert.equal((await recallQuery(env, admin, p('query=deploying'), new Date())).body.total_matches, 0);
  assert.equal((await recallQuery(env, admin, p('query=wrang'), new Date())).body.total_matches, 3, 'prefix of 4+ chars matches');
});

test('corpus generation invalidation: learn, moderation and sync move the generation and a cached ranking never outlives it', async () => {
  const { env, db, op, signed } = await rig();
  await sync(env, [L('a', 'fleet freshness rule', 'observe')]);
  const gen = () => (db.prepare('SELECT generation g FROM recall_collections').get() as any).g;
  const g0 = gen();
  const q = async () => (await recallQuery(env, admin, p('query=freshness'), new Date())).body as any;
  assert.equal((await q()).meta.cache_status, 'bypass');
  assert.equal((await q()).meta.cache_status, 'hit', 'second identical query is served from the ranking cache');
  const { call } = await import('./harness').then(() => ({ call: async (path: string, body: unknown) => {
    const r = await handle(new Request(`https://fixture${path}`, { method: 'POST', headers: { authorization: `Bearer ${op}` }, body: JSON.stringify(body) }), env);
    return { status: r.status, body: await r.json() as any }; } }));
  const l = await call('/v1/recall/learn', { kind: 'pattern', what: 'freshness is enforced per class', why: 'PRD 4.5' });
  assert.equal(l.status, 202);
  assert.equal(gen(), g0 + 1);
  const after = await q();
  assert.equal(after.meta.cache_status, 'bypass', 'new generation, old ranking not served');
  assert.equal(after.total_matches, 2);
  assert.equal(after.meta.corpus_generation, g0 + 1);
  void signed;
  await call('/v1/recall/quarantine', { lesson_id: 'a', action: 'quarantine', reason: 'wrong' });
  assert.equal(gen(), g0 + 2);
  assert.equal((await q()).total_matches, 1);
  await sync(env, [L('a', 'fleet freshness rule', 'observe'), L('z', 'freshness again')]);
  assert.ok(gen() > g0 + 2);
});

test('learn is D1-first: served at once as pending_sync, ok after the sidecar writes, failed when it cannot', async () => {
  const { env, db, op, signed } = await rig();
  await sync(env, [L('a', 'unrelated', 'none')]);
  const call = async (path: string, body?: unknown) => {
    const r = await handle(new Request(`https://fixture${path}`, { method: body ? 'POST' : 'GET', headers: { authorization: `Bearer ${op}` },
      body: body ? JSON.stringify(body) : undefined }), env);
    return { status: r.status, body: await r.json() as any };
  };
  const w = await call('/v1/recall/learn', { kind: 'gotcha', what: 'synthetic zebra lesson', why: 'test', idempotency_key: 'k1', source: 'task#20' });
  assert.deepEqual([w.status, w.body.sync_status, w.body.version, w.body.writeback_status], [202, 'pending_sync', 1, 'pending']);
  // Durable before the sidecar does anything: the lesson is already served from D1.
  const q = (await call('/v1/recall/query?query=zebra')).body;
  assert.equal(q.lessons[0].id, w.body.lesson_id);
  assert.equal(q.lessons[0].sync_status, 'pending_sync');
  const again = await call('/v1/recall/learn', { kind: 'gotcha', what: 'synthetic zebra lesson', why: 'test', idempotency_key: 'k1' });
  assert.deepEqual([again.status, again.body.lesson_id, again.body.idempotent_replay], [200, w.body.lesson_id, true]);
  assert.equal((db.prepare("SELECT count(*) n FROM connector_jobs WHERE kind='lesson_writeback'").get() as any).n, 1);
  // A sync that predates the write-back must not erase the pending lesson.
  await sync(env, [L('a', 'unrelated', 'none')]);
  assert.equal((await call('/v1/recall/query?query=zebra')).body.total_matches, 1);
  const job = (await signed('GET', '/connector/work')).body.job;
  await signed('POST', '/connector/result', { job_id: job.job_id, status: 'done', reason_code: 'ok', observed_at: ago(1) });
  assert.equal((db.prepare('SELECT sync_status s FROM recall_lessons WHERE id=?').get(w.body.lesson_id) as any).s, 'ok');
  // The Studio twin arrives under its own id: one lesson remains, the learn row retires.
  await sync(env, [L('a', 'unrelated', 'none'), L('studio-1', 'synthetic zebra lesson', 'test')]);
  const twin: any = (await call('/v1/recall/query?query=zebra')).body;
  assert.deepEqual([twin.total_matches, twin.lessons[0].id], [1, 'studio-1']);
  // Failure path: job refused by the sidecar.
  const w2 = await call('/v1/recall/learn', { kind: 'gotcha', what: 'second yak lesson', why: 'test' });
  const job2 = (await signed('GET', '/connector/work')).body.job;
  await signed('POST', '/connector/result', { job_id: job2.job_id, status: 'failed', reason_code: 'write_failed' });
  assert.equal((db.prepare('SELECT sync_status s FROM recall_lessons WHERE id=?').get(w2.body.lesson_id) as any).s, 'failed');
  // Expiry also settles: no sidecar ever leases the third.
  const w3 = await call('/v1/recall/learn', { kind: 'gotcha', what: 'third gnu lesson', why: 'test' });
  db.prepare('UPDATE connector_jobs SET expires_at = ? WHERE job_id = (SELECT writeback_job_id FROM recall_lessons WHERE id = ?)').run(ago(1), w3.body.lesson_id);
  const h = (await call('/v1/recall/health')).body.stores[0];
  assert.equal(h.sync_failed_count, 2);
  assert.equal(h.pending_sync_count, 0);
  // Correction keeps the id and versions up.
  const fix = await call('/v1/recall/learn', { kind: 'gotcha', what: 'second yak lesson corrected', why: 'test', supersedes: w2.body.lesson_id });
  assert.deepEqual([fix.body.lesson_id, fix.body.version, fix.body.sync_status], [w2.body.lesson_id, 2, 'pending_sync']);
  assert.equal((await call('/v1/recall/learn', { kind: 'gotcha', what: 'x', why: 'y', supersedes: 'nope' })).status, 404);
  assert.equal((await call('/v1/recall/learn', { kind: 'gotcha', what: 'x', why: 'y', idempotency_key: 'bad key!' })).status, 400);
});

test('learn without any registered connector still stores the lesson durably, acknowledged failed', async () => {
  const { env, op } = await rig(false);
  await sync(env, [L('a', 'unrelated', 'none')]);
  const r = await handle(new Request('https://fixture/v1/recall/learn', { method: 'POST', headers: { authorization: `Bearer ${op}` },
    body: JSON.stringify({ kind: 'gotcha', what: 'orphan lesson', why: 'no sidecar' }) }), env);
  const b: any = await r.json();
  assert.deepEqual([r.status, b.sync_status, b.writeback_status], [202, 'failed', 'none']);
  assert.equal((await recallQuery(env, admin, p('query=orphan'), new Date())).body.total_matches, 1);
});

test('quarantine, flag and release through the control plane with capabilities, audit log and idempotency', async () => {
  const { env, db, op, flagger } = await rig();
  await sync(env, [L('a', 'secret-shaped injection text', 'bad'), L('b', 'benign injection note', 'ok')]);
  const post = async (token: string, body: unknown) => {
    const r = await handle(new Request('https://fixture/v1/recall/quarantine', { method: 'POST', headers: { authorization: `Bearer ${token}` }, body: JSON.stringify(body) }), env);
    return { status: r.status, body: await r.json() as any };
  };
  const get = async (token: string, qs: string) => {
    const r = await handle(new Request(`https://fixture/v1/recall/query?${qs}`, { headers: { authorization: `Bearer ${token}` } }), env);
    return { status: r.status, body: await r.json() as any };
  };
  assert.equal((await post(flagger, { lesson_id: 'a', action: 'quarantine', reason: 'x' })).status, 403, 'flag scope cannot quarantine');
  assert.equal((await post(flagger, { lesson_id: 'a', action: 'flag', reason: '' })).status, 400, 'reason required');
  const f = await post(flagger, { lesson_id: 'a', action: 'flag', reason: 'looks injected', idempotency_key: 'f1' });
  assert.deepEqual([f.status, f.body.status, f.body.version], [200, 'flagged', 2]);
  assert.deepEqual((await post(flagger, { lesson_id: 'a', action: 'flag', reason: 'looks injected', idempotency_key: 'f1' })).body.idempotent_replay, true);
  assert.equal((await get(flagger, 'query=injection')).body.lessons.map((x: any) => x.id).join(), 'b', 'flagged text is withheld');
  assert.equal((await get(flagger, 'query=injection&include_quarantined=true')).status, 403);
  const view = (await get(op, 'query=injection&include_quarantined=true')).body;
  assert.equal(view.lessons.find((x: any) => x.id === 'a').flagged, true);
  assert.equal((await post(flagger, { lesson_id: 'a', action: 'release', reason: 'ok' })).status, 403, 'flagger cannot release');
  assert.equal((await post(op, { lesson_id: 'a', action: 'quarantine', reason: 'confirmed' })).body.status, 'quarantined');
  assert.equal((await post(op, { lesson_id: 'a', action: 'quarantine', reason: 'again' })).status, 409);
  // A sync that re-delivers the lesson must not undo the quarantine.
  await sync(env, [L('a', 'secret-shaped injection text', 'bad'), L('b', 'benign injection note', 'ok')]);
  assert.equal((await get(op, 'query=injection')).body.lessons.map((x: any) => x.id).join(), 'b');
  const h = (await get(op, '')).status; void h;
  const health = (await handle(new Request('https://fixture/v1/recall/health', { headers: { authorization: `Bearer ${op}` } }), env).then(r => r.json())) as any;
  assert.deepEqual([health.stores[0].quarantined_count, health.stores[0].flagged_count, health.stores[0].learnings_count], [1, 0, 1]);
  assert.equal((await post(op, { lesson_id: 'a', action: 'release', reason: 'reviewed' })).body.status, 'active');
  assert.equal((await get(op, 'query=injection')).body.total_matches, 2);
  assert.equal((await post(op, { lesson_id: 'missing', action: 'flag', reason: 'x' })).status, 404);
  const log = db.prepare('SELECT action, to_state, principal_id FROM recall_moderation_log ORDER BY seq').all() as any[];
  assert.deepEqual(log.map(x => x.action), ['flag', 'quarantine', 'release']);
  // Cache cannot leak: warm the ranking, quarantine, query again.
  await get(op, 'query=benign');
  await post(op, { lesson_id: 'b', action: 'quarantine', reason: 'x' });
  assert.equal((await get(op, 'query=benign')).body.total_matches, 0);
});

test('store health keeps live connector health apart from the historical schema report', async () => {
  const { env, db, op } = await rig();
  await sync(env, [L('a', 'x lesson')], new Date(Date.now() - 60_000));
  const health = async () => (await handle(new Request('https://fixture/v1/recall/health', { headers: { authorization: `Bearer ${op}` } }), env).then(r => r.json())) as any;
  let h = await health();
  assert.equal(h.stores[0].schema_report.report_kind, 'historical');
  assert.deepEqual(h.stores[0].schema_report.drift_flags, ['x']);
  assert.ok(h.stores[0].schema_report.observed_at);
  assert.equal(h.connector_health.report_kind, 'live');
  assert.equal(h.connector_health.status, 'fresh');
  assert.equal(h.connector_health.machines[0].machine_id, MACHINE);
  // The connector goes quiet: live health degrades, the historical report is untouched.
  db.prepare('UPDATE connector_status SET last_heartbeat_at = ?').run(ago(3600));
  h = await health();
  assert.equal(h.connector_health.status, 'offline');
  assert.deepEqual(h.stores[0].schema_report.drift_flags, ['x']);
  // A stale report is refused by default and served labeled with allow_stale.
  db.prepare("UPDATE recall_collections SET observed_at='2000-01-01T00:00:00Z'").run();
  const refused = await handle(new Request('https://fixture/v1/recall/health', { headers: { authorization: `Bearer ${op}` } }), env);
  assert.equal(refused.status, 409);
});

const REAL = '/Users/slowember/VaultsInternal/CodingVault/fleet-mcp/_meta/agentdb/agent.db';
test('ranks the real personal lesson corpus (skipped where the Studio store is absent)', { skip: !existsSync(REAL) }, async () => {
  const dir = mkdtempSync(join(tmpdir(), 'recall-real-'));
  for (const ext of ['', '-wal', '-shm']) if (existsSync(REAL + ext)) copyFileSync(REAL + ext, join(dir, 'agent.db' + ext));
  const src = new DatabaseSync(join(dir, 'agent.db'), { readOnly: true });
  const rows = src.prepare(`SELECT id, type kind, insight what, coalesce(evidence, '') why, coalesce(hit_count, 0) hit_count, last_hit last_recalled
    FROM learnings WHERE archived_at IS NULL AND visibility = 'agent' AND sensitivity = 'low'`).all() as any[];
  src.close();
  assert.ok(rows.length >= 30, `real corpus has ${rows.length} agent-visible lessons`);
  const { env } = await rig();
  const synced = await sync(env, rows.map(r => ({ ...r, last_recalled: r.last_recalled ?? null })));
  assert.equal((synced.body as any).synced, rows.length);
  const t0 = performance.now();
  const r: any = await recallQuery(env, admin, p('query=prereg freeze blocked&limit=5'), new Date());
  const ms = performance.now() - t0;
  assert.ok(r.body.total_matches > 0 && r.body.lessons.length <= 5);
  const scores = r.body.lessons.map((x: any) => x.score);
  assert.deepEqual([...scores].sort((a, b) => b - a), scores);
  console.log(`# real corpus: ${rows.length} lessons, ${r.body.total_matches} matches, top "${r.body.lessons[0].what.slice(0, 70)}", ${ms.toFixed(0)} ms (in-memory SQLite, not Worker latency)`);
  assert.equal(((await recallQuery(env, admin, p('query=prereg freeze blocked&limit=5'), new Date())).body.meta as any).cache_status, 'hit');
});
