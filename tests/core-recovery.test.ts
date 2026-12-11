import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { recoverOutbox, pruneIdempotency, OUTBOX_BACKOFF_BASE_S } from '../src/core';
import { reconcileAudit } from '../src/auth';

const SHA = 'c'.repeat(40);
const doc = (body: string, key: string, expected?: number, path = 'AGENTS.md') => ({ body, change_note: 'n', idempotency_key: key, expected_version: expected,
  source: { repo: 'ariaxhan/fleet-mcp', commit: SHA, path }, source_observed_at: new Date().toISOString() });
const NAME = encodeURIComponent('ariaxhan/fleet-mcp/AGENTS.md');
const pending = (db: any) => db.prepare('SELECT COUNT(*) AS n FROM outbox WHERE applied_at IS NULL').get().n;

test('crash between commit and delivery loses no event; recovery applies it and later events are not starved', async () => {
  const { db, env, tokens, call } = await setup();
  const realPut = env.CACHE.put.bind(env.CACHE);
  (env.CACHE as any).put = async () => { throw new Error('kv_down'); };
  const p1 = await call(tokens.publisher, '/v1/docs/publish', doc('one', 'key-r0001'));
  assert.equal(p1.status, 201, 'committed write survives delivery failure');
  assert.equal(pending(db), 1);
  const row = db.prepare('SELECT attempts, next_attempt_at, last_error FROM outbox').get() as any;
  assert.equal(row.attempts, 1); assert.equal(row.last_error, 'kv_down');
  // Backoff: an immediate retry is skipped, not hammered.
  assert.deepEqual(await recoverOutbox(env, new Date()), { applied: 0, failed: 0 });
  // The feed and history are intact while delivery is down.
  const mid = await call(tokens.reader, `/v1/docs/get?name=${NAME}`);
  assert.equal(mid.body.body, 'one', JSON.stringify(mid));
  (env.CACHE as any).put = realPut;
  const later = new Date(Date.now() + OUTBOX_BACKOFF_BASE_S * 1000 + 1000);
  assert.deepEqual(await recoverOutbox(env, later), { applied: 1, failed: 0 });
  assert.equal(pending(db), 0);
  assert.equal((await call(tokens.reader, `/v1/docs/get?name=${NAME}`)).body.meta.cache_status, 'hit');
  // Idempotent by sequence number: a second recovery changes nothing.
  assert.deepEqual(await recoverOutbox(env, later), { applied: 0, failed: 0 });
});

test('one failing event does not block later events', async () => {
  const { db, env, tokens, call } = await setup();
  const realGet = env.BLOBS.get.bind(env.BLOBS);
  (env.BLOBS as any).get = async (k: string) => k.includes('/blobs/') && failing ? null : realGet(k);
  let failing = true;
  await call(tokens.publisher, '/v1/docs/publish', doc('a', 'key-r0002', undefined, 'A.md'));
  failing = false;
  await call(tokens.publisher, '/v1/docs/publish', doc('b', 'key-r0003', undefined, 'B.md'));
  const rows = db.prepare('SELECT seq, applied_at FROM outbox ORDER BY seq').all() as any[];
  assert.equal(rows[0].applied_at, null); assert.ok(rows[1].applied_at);
});

test('optimistic concurrency: racing writers on one expected_version produce exactly one new version', async () => {
  const { db, tokens, call } = await setup();
  await call(tokens.publisher, '/v1/docs/publish', doc('v1', 'key-c0001'));
  const rs = await Promise.all([call(tokens.publisher, '/v1/docs/publish', doc('left', 'key-c0002', 1)),
    call(tokens.publisher, '/v1/docs/publish', doc('right', 'key-c0003', 1))]);
  assert.deepEqual(rs.map(r => r.status).sort(), [201, 409]);
  assert.equal(rs.find(r => r.status === 409)!.body.error, 'version_conflict');
  assert.equal(rs.find(r => r.status === 409)!.body.current_version, 2);
  assert.equal((db.prepare('SELECT COUNT(*) AS n FROM versions').get() as any).n, 2);
  assert.equal((await call(tokens.publisher, '/v1/docs/publish', doc('x', 'key-c0004'))).body.error, 'version_conflict', 'create over existing needs expected_version');
});

test('tombstone: delete appends a version, history is kept, feed reports it, reads return deleted', async () => {
  const { db, env, tokens, call } = await setup();
  await call(tokens.publisher, '/v1/docs/publish', doc('keep me', 'key-d0001'));
  const noRead = await call(tokens.reader, '/v1/docs/delete', { ...doc('', 'key-d0002', 1), body: undefined });
  assert.equal(noRead.status, 403);
  const body = { ...doc('', 'key-d0003', 1), body: undefined, change_note: 'retire' };
  const del = await call(tokens.publisher, '/v1/docs/delete', body);
  assert.equal(del.status, 201); assert.equal(del.body.version, 2);
  assert.equal((await call(tokens.publisher, '/v1/docs/delete', body)).body.replayed, true);
  assert.equal((await call(tokens.publisher, '/v1/docs/delete', { ...body, idempotency_key: 'key-d0004' })).body.error, 'version_conflict');
  const cur = await call(tokens.reader, `/v1/docs/get?name=${NAME}`);
  assert.equal(cur.status, 410); assert.equal(cur.body.error, 'deleted');
  assert.equal((await call(tokens.reader, `/v1/docs/get?name=${NAME}&version=1`)).body.body, 'keep me', 'history is never pruned');
  const hist = await call(tokens.reader, `/v1/docs/history?name=${NAME}`);
  assert.deepEqual(hist.body.versions.map((v: any) => [v.version, v.status]), [[1, 'active'], [2, 'deleted']]);
  const feed = db.prepare("SELECT change_kind FROM change_events ORDER BY seq").all() as any[];
  assert.deepEqual(feed.map(f => f.change_kind), ['created', 'deleted']);
  assert.equal((await call(tokens.reader, '/v1/changes')).body.resources.length, 0, 'tombstoned doc not in bootstrap');
  // Republish after delete continues the version sequence.
  assert.equal((await call(tokens.publisher, '/v1/docs/publish', doc('back', 'key-d0005', 2))).body.version, 3);
  void env;
});

test('delta engine through the API: since_version returns a diff, the full body when no smaller delta exists', async () => {
  const { tokens, call } = await setup();
  const big = Array.from({ length: 300 }, (_, i) => `row ${i}`).join('\n');
  await call(tokens.publisher, '/v1/docs/publish', doc(big, 'key-e0001'));
  await call(tokens.publisher, '/v1/docs/publish', doc(big.replace('row 150', 'ROW 150'), 'key-e0002', 1));
  const d = await call(tokens.reader, `/v1/docs/get?name=${NAME}&since_version=1`);
  assert.equal(d.body.body, undefined);
  assert.equal(d.body.delta.from_version, 1); assert.equal(d.body.delta.to_version, 2);
  assert.match(d.body.delta.unified_diff, /\+ROW 150/);
  assert.equal(d.body.meta.source, 'r2');
  assert.equal((await call(tokens.reader, `/v1/docs/get?name=${NAME}&since_version=1`)).body.meta.source, 'kv', 'delta copy reused');
  await call(tokens.publisher, '/v1/docs/publish', doc('tiny', 'key-e0003', 2));
  const full = await call(tokens.reader, `/v1/docs/get?name=${NAME}&since_version=2`);
  assert.equal(full.body.body, 'tiny');
  assert.equal(full.body.delta_skipped, 'diff_not_smaller_than_body');
  const eviction = await call(tokens.reader, `/v1/docs/get?name=${NAME}&since_version=1`);
  assert.equal(eviction.body.body, 'tiny', 'delta from v1 to v3 is not smaller than a one-line body');
});

test('change feed: expired cursor is explicit, never a partial delta', async () => {
  const { db, tokens, call } = await setup();
  const put = (i: number) => call(tokens.publisher, '/v1/docs/publish', doc(`v${i}`, `key-f000${i}`, i === 1 ? undefined : i - 1));
  await put(1);
  const early = (await call(tokens.reader, '/v1/changes')).body.next_cursor;
  for (let i = 2; i <= 4; i++) await put(i);
  db.exec('DELETE FROM outbox WHERE seq < 3; DELETE FROM change_events WHERE seq < 3');
  const stale = await call(tokens.reader, '/v1/changes?cursor=' + encodeURIComponent(early));
  assert.equal(stale.body.error, 'cursor_expired'); assert.equal(stale.status, 410);
  assert.ok(stale.body.next_cursor);
  assert.equal((await call(tokens.reader, '/v1/changes?cursor=' + encodeURIComponent(stale.body.next_cursor))).status, 200);
});

test('audit: a failed completion write is recovered, not dropped, and reconciles with the original time', async () => {
  const { db, env, tokens, call } = await setup();
  db.exec(`CREATE TRIGGER fail_done BEFORE INSERT ON audit WHEN NEW.result = 'ok' BEGIN SELECT RAISE(ABORT, 'audit down'); END`);
  const r = await call(tokens.publisher, '/v1/docs/publish', doc('x', 'key-a0001'));
  assert.equal(r.status, 201, 'effect completed');
  const rec = db.prepare('SELECT operation, result, content_digest, resolved_at FROM audit_recovery').all() as any[];
  assert.equal(rec.length, 1); assert.equal(rec[0].operation, 'ref_publish'); assert.equal(rec[0].resolved_at, null);
  assert.ok(rec[0].content_digest);
  db.exec('DROP TRIGGER fail_done');
  assert.equal(await reconcileAudit(env, new Date()), 1);
  assert.equal(await reconcileAudit(env, new Date()), 0);
  assert.equal((db.prepare("SELECT COUNT(*) AS n FROM audit WHERE operation = 'ref_publish' AND result = 'ok'").get() as any).n, 1);
});

test('audit failure before dispatch denies the protected operation', async () => {
  const { db, tokens, call } = await setup();
  db.exec(`CREATE TRIGGER fail_start BEFORE INSERT ON audit WHEN NEW.result = 'started' BEGIN SELECT RAISE(ABORT, 'audit down'); END`);
  const r = await call(tokens.publisher, '/v1/docs/publish', doc('x', 'key-a0002'));
  assert.equal(r.status, 503);
  assert.equal((db.prepare('SELECT COUNT(*) AS n FROM versions').get() as any).n, 0, 'no effect without audit');
});

test('idempotency retention prunes only keys past the window', async () => {
  const { db, env, tokens, call } = await setup();
  await call(tokens.publisher, '/v1/docs/publish', doc('x', 'key-i0001'));
  await pruneIdempotency(env, new Date());
  assert.equal((db.prepare('SELECT COUNT(*) AS n FROM idempotency').get() as any).n, 1);
  await pruneIdempotency(env, new Date(Date.now() + 31 * 86400_000));
  assert.equal((db.prepare('SELECT COUNT(*) AS n FROM idempotency').get() as any).n, 0);
});
