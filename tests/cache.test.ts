import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { authenticate } from '../src/auth';
import { CACHE_TTL_S, identityHash, freshnessStatus, copyPut, copyGet, copyInvalidate, acquireLease, assertFence,
  lookupResult, storeResult, CacheError } from '../src/cache';

const caller = async (name: string) => {
  const { env, tokens, db } = await setup().then(s => s);
  return { env, db, tokens, c: (await authenticate(new Request('https://x', { headers: { authorization: `Bearer ${tokens[name]}` } }), env, new Date()))! };
};
const NOW = new Date('2026-12-10T12:00:00Z');

test('per-class TTLs match PRD 4.5 and are enforced at read time', async () => {
  assert.deepEqual([CACHE_TTL_S.recall_query, CACHE_TTL_S.issue_body, CACHE_TTL_S.issue_list, CACHE_TTL_S.flight_state,
    CACHE_TTL_S.deploy_status, CACHE_TTL_S.deploy_failed, CACHE_TTL_S.live_check, CACHE_TTL_S.credential_liveness, CACHE_TTL_S.doc_body],
    [300, 60, 60, 10, 30, 300, 60, 0, null]);
  const { env, c } = await caller('reader');
  await copyPut(env, c, 'flight_state', 'f1', { s: 1 }, NOW);
  assert.deepEqual(await copyGet(env, c, 'flight_state', 'f1', new Date(NOW.getTime() + 9_000)), { s: 1 });
  assert.equal(await copyGet(env, c, 'flight_state', 'f1', new Date(NOW.getTime() + 10_001)), null, '10 s TTL expired');
  await copyPut(env, c, 'recall_query', 'q', { r: 1 }, NOW);
  assert.ok(await copyGet(env, c, 'recall_query', 'q', new Date(NOW.getTime() + 299_000)));
  assert.equal(await copyGet(env, c, 'recall_query', 'q', new Date(NOW.getTime() + 301_000)), null, '5 min TTL expired');
  await copyPut(env, c, 'credential_liveness', 'k', 1, NOW);
  assert.equal(await copyGet(env, c, 'credential_liveness', 'k', NOW), null, 'never cached');
  await copyPut(env, c, 'doc_body', 'immutable', 'x', NOW);
  assert.equal(await copyGet(env, c, 'doc_body', 'immutable', new Date(NOW.getTime() + 1e10)), 'x', 'immutable by version');
});

test('invalidation evicts copies by prefix and is scope-bound', async () => {
  const { env, c } = await caller('reader');
  await copyPut(env, c, 'issue_body', 'r/1', 'a', NOW); await copyPut(env, c, 'issue_body', 'r/2', 'b', NOW);
  assert.equal(await copyInvalidate(env, c, 'issue_body', 'r/1'), 1);
  assert.equal(await copyGet(env, c, 'issue_body', 'r/1', NOW), null);
  assert.equal(await copyGet(env, c, 'issue_body', 'r/2', NOW), 'b');
});

test('identity completeness: a missing component is a miss, any changed component is a different key', async () => {
  const base = { suite: 's', suite_version: '1', tree_hash: 't', lockfile_hash: 'l', runtime: 'node22', environment: 'darwin-arm64' };
  const h = await identityHash('workspace_check', base);
  assert.ok(h);
  assert.equal(await identityHash('workspace_check', { ...base, lockfile_hash: undefined }), null);
  assert.notEqual(await identityHash('workspace_check', { ...base, lockfile_hash: 'l2' }), h, 'lockfile change misses');
  assert.notEqual(await identityHash('workspace_check', { ...base, environment: 'linux-x64' }), h, 'environment change misses');
  assert.equal(await identityHash('workspace_check', { ...base, extra: 'ignored' }), h);
  assert.equal(await identityHash('unknown_class', base), null);
});

test('freshness: unmet requirement is explicit, stale only when allowed', () => {
  const old = new Date(NOW.getTime() - 120_000).toISOString();
  assert.throws(() => freshnessStatus(old, NOW, { maxAgeS: 60 }), (e: any) => e instanceof CacheError && e.code === 'freshness_unmet');
  assert.equal(freshnessStatus(old, NOW, { maxAgeS: 60, allowStale: true }), 'stale');
  assert.equal(freshnessStatus(old, NOW, { maxAgeS: 300 }), 'fresh');
  assert.throws(() => freshnessStatus(old, NOW, { defaultTtlS: 30 }), (e: any) => e.code === 'freshness_unmet', 'class default TTL applies');
});

test('stored results: identity hit, freshness bound, forced rerun is a distinct record', async () => {
  const { env, c } = await caller('reader');
  const id = { input_hash: 'a'.repeat(64), check_name: 'em-dash-scan', check_version: '1', config_hash: 'c', runtime: 'w1' };
  assert.equal(await lookupResult(env, c, 'pure_byte_check', id, {}, NOW), null);
  const first = await storeResult(env, c, 'pure_byte_check', id, { ok: true }, NOW.toISOString(), NOW);
  const hit = await lookupResult(env, c, 'pure_byte_check', id, { maxAgeS: 60 }, NOW);
  assert.equal(hit?.run_id, first.run_id);
  assert.equal(hit?.cache_status, 'hit');
  const later = new Date(NOW.getTime() + 600_000);
  await assert.rejects(lookupResult(env, c, 'pure_byte_check', id, { maxAgeS: 60 }, later), (e: any) => e.code === 'freshness_unmet');
  assert.equal((await lookupResult(env, c, 'pure_byte_check', id, { maxAgeS: 60, allowStale: true }, later))?.cache_status, 'stale');
  const forced = await storeResult(env, c, 'pure_byte_check', id, { ok: true }, later.toISOString(), later, { force: true });
  assert.notEqual(forced.run_id, first.run_id);
  const { results } = await env.DB.prepare('SELECT run_id FROM computed_results').all<any>();
  assert.equal(results.length, 2, 'earlier record kept');
  assert.equal(await lookupResult(env, c, 'pure_byte_check', { ...id, check_version: '2' }, {}, NOW), null, 'new check version misses');
  await assert.rejects(storeResult(env, c, 'pure_byte_check', { ...id, runtime: '' }, 1, NOW.toISOString(), NOW), (e: any) => e.code === 'incomplete_identity');
});

test('single-flight lease and fencing: followers wait, a fenced stale worker cannot write', async () => {
  const { env, c } = await caller('reader');
  const a = await acquireLease(env, c, 'h1', 'worker-a', 5_000, NOW);
  assert.equal(a.leader, true);
  const b = await acquireLease(env, c, 'h1', 'worker-b', 5_000, new Date(NOW.getTime() + 1_000));
  assert.equal(b.leader, false, 'follower coalesces on the leader');
  // Lease expires, successor takes over with a higher fencing token.
  const b2 = await acquireLease(env, c, 'h1', 'worker-b', 5_000, new Date(NOW.getTime() + 6_000));
  assert.equal(b2.leader, true);
  assert.ok(b2.fence > a.fence);
  const scope = `lease/${c.tenantId}/${c.namespaceId}/h1`;
  await assertFence(env, scope, b2.fence);
  await assert.rejects(assertFence(env, scope, a.fence), (e: any) => e.code === 'stale_fence');
  const id = { content_hash: 'z'.repeat(64) };
  await assert.rejects(storeResult(env, c, 'versioned_body', id, 1, NOW.toISOString(), NOW, { fence: { scope, token: a.fence } }), (e: any) => e.code === 'stale_fence');
  const ok = await storeResult(env, c, 'versioned_body', id, 1, NOW.toISOString(), NOW, { fence: { scope, token: b2.fence } });
  assert.ok(ok.run_id);
});
