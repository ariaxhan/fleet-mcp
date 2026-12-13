// Suite: cache correctness and invalidation (PRD 4.5, 8.4 cache condition). Fresh in-memory D1/KV/R2 per case.
import { runSuite } from './lib';
import { setup } from '../../tests/harness';
import { authenticate } from '../../src/auth';
import { CACHE_TTL_S, identityHash, copyPut, copyGet, copyInvalidate, lookupResult, storeResult, acquireLease, assertFence, type CacheClass } from '../../src/cache';

const NOW = new Date('2026-12-10T12:00:00Z');
const at = (s: number) => new Date(NOW.getTime() + s * 1000);
async function fresh(name = 'reader') {
  const s = await setup();
  const c = (await authenticate(new Request('https://x', { headers: { authorization: `Bearer ${s.tokens[name]}` } }), s.env, new Date()))!;
  return { ...s, c };
}

await runSuite('cache', '1', async r => {
  // TTL table: [class, ttl seconds, offset inside, offset outside]. Expected hit inside, miss outside.
  const ttl: [CacheClass, number][] = [['recall_query', 300], ['issue_body', 60], ['issue_list', 60], ['flight_state', 10], ['deploy_status', 30], ['deploy_failed', 300], ['live_check', 60]];
  for (const [cls, t] of ttl) {
    await r.check(`ttl/${cls}`, async () => {
      const { env, c } = await fresh();
      await copyPut(env, c, cls, 'k', { v: 1 }, NOW);
      return [CACHE_TTL_S[cls], await copyGet(env, c, cls, 'k', at(t - 1)), await copyGet(env, c, cls, 'k', at(t + 1))];
    }, [t, { v: 1 }, null]);
  }
  await r.check('ttl/credential_liveness-never-cached', async () => {
    const { env, c } = await fresh(); await copyPut(env, c, 'credential_liveness', 'k', 1, NOW);
    return await copyGet(env, c, 'credential_liveness', 'k', NOW);
  }, null);
  await r.check('ttl/doc_body-immutable', async () => {
    const { env, c } = await fresh(); await copyPut(env, c, 'doc_body', 'v1', 'x', NOW);
    return await copyGet(env, c, 'doc_body', 'v1', at(1e8));
  }, 'x');
  await r.check('invalidation/prefix-evicts-only-matching', async () => {
    const { env, c } = await fresh();
    for (const k of ['r/1', 'r/2', 'q/1']) await copyPut(env, c, 'issue_body', k, k, NOW);
    const n = await copyInvalidate(env, c, 'issue_body', 'r/');
    return [n, await copyGet(env, c, 'issue_body', 'r/1', NOW), await copyGet(env, c, 'issue_body', 'r/2', NOW), await copyGet(env, c, 'issue_body', 'q/1', NOW)];
  }, [2, null, null, 'q/1']);
  await r.check('isolation/cross-namespace-copy-not-visible', async () => {
    const a = await fresh('reader'); await copyPut(a.env, a.c, 'issue_body', 'k', 'secret', NOW);
    const other = { ...a.c, namespaceId: 'other-namespace' };
    return await copyGet(a.env, other, 'issue_body', 'k', NOW);
  }, null);
  // Identity hash: every named component change must change the key; a missing component is a miss.
  const base = { suite: 's', suite_version: '1', tree_hash: 't', lockfile_hash: 'l', runtime: 'node22', environment: 'darwin-arm64' };
  for (const k of Object.keys(base)) {
    await r.check(`identity/change-${k}-misses`, async () => {
      const a = await identityHash('workspace_check', base);
      const b = await identityHash('workspace_check', { ...base, [k]: 'changed' });
      const c = await identityHash('workspace_check', { ...base, [k]: undefined });
      return [a !== null, b !== a, c];
    }, [true, true, null]);
  }
  await r.check('results/identity-hit-then-version-miss', async () => {
    const { env, c } = await fresh();
    const id = { input_hash: 'a'.repeat(64), check_name: 'em-dash-scan', check_version: '1', config_hash: 'c', runtime: 'w1' };
    const miss = await lookupResult(env, c, 'pure_byte_check', id, {}, NOW);
    const st = await storeResult(env, c, 'pure_byte_check', id, { ok: true }, NOW.toISOString(), NOW);
    const hit = await lookupResult(env, c, 'pure_byte_check', id, { maxAgeS: 60 }, NOW);
    const v2 = await lookupResult(env, c, 'pure_byte_check', { ...id, check_version: '2' }, {}, NOW);
    return [miss, hit?.run_id === st.run_id, hit?.cache_status, v2];
  }, [null, true, 'hit', null]);
  await r.check('results/forced-rerun-keeps-earlier-record', async () => {
    const { env, c, db } = await fresh();
    const id = { input_hash: 'b'.repeat(64), check_name: 'x', check_version: '1', config_hash: 'c', runtime: 'w1' };
    const a = await storeResult(env, c, 'pure_byte_check', id, 1, NOW.toISOString(), NOW);
    const b = await storeResult(env, c, 'pure_byte_check', id, 1, at(5).toISOString(), at(5), { force: true });
    return [a.run_id !== b.run_id, (db.prepare('SELECT count(*) n FROM computed_results').get() as any).n];
  }, [true, 2]);
  await r.check('results/incomplete-identity-rejected', async () => {
    const { env, c } = await fresh();
    try { await storeResult(env, c, 'pure_byte_check', { input_hash: 'c', check_name: 'x', check_version: '1', config_hash: 'c', runtime: '' }, 1, NOW.toISOString(), NOW); return 'stored'; }
    catch (e: any) { return e.code; }
  }, 'incomplete_identity');
  await r.check('single-flight/follower-coalesces-and-stale-fence-rejected', async () => {
    const { env, c } = await fresh();
    const a = await acquireLease(env, c, 'h', 'wa', 5000, NOW);
    const b = await acquireLease(env, c, 'h', 'wb', 5000, at(1));
    const b2 = await acquireLease(env, c, 'h', 'wb', 5000, at(6));
    const scope = `lease/${c.tenantId}/${c.namespaceId}/h`;
    let stale = 'accepted'; try { await assertFence(env, scope, a.fence); } catch (e: any) { stale = e.code; }
    return [a.leader, b.leader, b2.leader, b2.fence > a.fence, stale];
  }, [true, false, true, true, 'stale_fence']);
  // Cache condition per run (PRD 8.4): a cold reset leaves no copies, results or leases.
  await r.check('cold-condition/new-environment-has-empty-stores', async () => {
    const s = await fresh();
    const rows = (t: string) => (s.db.prepare(`SELECT count(*) n FROM ${t}`).get() as any).n;
    return [s.env.CACHE.m.size, s.env.BLOBS.m.size, rows('computed_results')];
  }, [0, 0, 0]);
});
