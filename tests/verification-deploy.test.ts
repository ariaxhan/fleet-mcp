import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import type { Caller } from '../src/auth';
import { verifyDeployStatus, verifyLiveCheck } from '../src/verification-deploy';
const now = new Date('2026-12-12T12:00:00Z');
const deployment = { provider: 'vercel', id: 'dpl_abcdefgh1234' };
const url = 'https://fleet.example/page';
const caller: Caller = { tokenId: 'probe', principalId: 'p', tenantId: 'personal', namespaceId: 'personal-docs',
  capabilities: ['verify:deploy', 'verify:live'], sourceRepos: ['ariaxhan/fleet-mcp'], policyRevision: 1 };
async function fixture() {
  const { env, db } = await setup(); env.BUILD_SHA = 'worker1'; env.ENVIRONMENT = 'staging';
  const grant = (id = deployment.id, target = '', repo = 'ariaxhan/fleet-mcp') => db.prepare('INSERT INTO verify_target_grants VALUES (?, ?, ?, ?, ?, ?, ?)')
    .run(caller.tenantId, caller.namespaceId, caller.tokenId, repo, 'vercel', id, target);
  grant(); grant(deployment.id, url);
  return { env, db, grant };
}
const page = (text = 'green', id = deployment.id) => new Response(text, { headers: { 'x-fleet-deployment-id': id } });
test('deployment status cache requires immutable identity, fresh source and exact provider identity', async () => {
  const { env, db, grant } = await fixture(); let calls = 0;
  const request: typeof fetch = async () => { calls++; return Response.json({ id: deployment.id, readyState: 'READY', url: 'fleet.example' }); };
  const first = await verifyDeployStatus(env, caller, { deployment, gating: false }, now, request);
  assert.equal(first.body.gate_passed, false);
  assert.equal((await verifyDeployStatus(env, caller, { deployment, gating: false }, now, request)).body.cache_status, 'hit');
  assert.equal(calls, 1);
  const other = { ...deployment, id: 'dpl_another12345' }; grant(other.id);
  await assert.rejects(verifyDeployStatus(env, caller, { deployment: other }, now, request), /freshness_unmet/);
  await assert.rejects(verifyDeployStatus(env, caller, { deployment: { provider: 'vercel', id: 'production' } }, now, request), /immutable_deployment_required/);
  const later = new Date(now.getTime() + 31_000);
  await assert.rejects(verifyDeployStatus(env, caller, { deployment, gating: false }, later, async () => { throw Error('offline'); }), /freshness_unmet/);
  const rerun = await verifyDeployStatus(env, caller, { deployment, force: true }, now, request);
  assert.notEqual(first.body.run_id, rerun.body.run_id);
  assert.equal((db.prepare('SELECT COUNT(*) n FROM computed_results').get() as any).n, 2);
});
test('live gating always observes and binds result to actual deployment marker', async () => {
  const { env } = await fixture(); const input = { deployment, url, expected_text: 'green', gating: true }; let calls = 0;
  const request: typeof fetch = async () => { calls++; return page(); };
  const first = await verifyLiveCheck(env, caller, input, now, request);
  const second = await verifyLiveCheck(env, caller, input, new Date(now.getTime() + 1), request);
  assert.equal(calls, 2); assert.notEqual(first.body.run_id, second.body.run_id);
  assert.equal(second.body.gate_passed, true); assert.ok(Date.parse(String(second.body.source_observed_at)) >= now.getTime() + 1);
  await assert.rejects(verifyLiveCheck(env, caller, input, now, async () => page('green', 'dpl_wrong12345')), /freshness_unmet/);
  await assert.rejects(verifyLiveCheck(env, caller, input, now, async () => new Response('green')), /freshness_unmet/);
  await assert.rejects(verifyLiveCheck(env, caller, input, now, async () => { throw Error('offline'); }), /freshness_unmet/);
  const failed = await verifyLiveCheck(env, caller, input, now, async () => page('red'));
  assert.equal(failed.body.gate_passed, false);
});
test('cached live checks isolate expected text, deployment, worker runtime and caller target grants', async () => {
  const { env, grant } = await fixture(); const input = { deployment, url, expected_text: 'green', gating: false }; let calls = 0;
  const request: typeof fetch = async () => { calls++; return page(); };
  await verifyLiveCheck(env, caller, input, now, request);
  assert.equal((await verifyLiveCheck(env, caller, input, now, request)).body.cache_status, 'hit');
  await verifyLiveCheck(env, caller, { ...input, expected_text: 'red' }, now, request); assert.equal(calls, 2);
  env.BUILD_SHA = 'worker2'; await verifyLiveCheck(env, caller, input, now, request); assert.equal(calls, 3);
  await assert.rejects(verifyLiveCheck(env, { ...caller, tokenId: 'foreign' }, input, now, request), /not_found/);
  await assert.rejects(verifyLiveCheck(env, caller, { ...input, url: 'https://not-granted.example/' }, now, request), /not_found/);
  let redirects = 0;
  await assert.rejects(verifyLiveCheck(env, caller, { ...input, gating: true }, now, async () => {
    redirects++; return new Response(null, { status: 302, headers: { location: 'https://not-granted.example/' } });
  }), /not_found/);
  assert.equal(redirects, 1, 'ungranted redirect never fetched');
  grant(deployment.id, 'https://excluded.example/', 'synthetic/excluded-project');
  await assert.rejects(verifyLiveCheck(env, caller, { ...input, url: 'https://excluded.example/' }, now, request), /not_found/);
});
test('stale observations can never certify a gate and revoked grants remove cached visibility', async () => {
  const { env, db } = await fixture(); const input = { deployment, url, expected_text: 'green', gating: false };
  await verifyLiveCheck(env, caller, input, now, async () => page());
  const later = new Date(now.getTime() + 61_000);
  const stale = await verifyLiveCheck(env, caller, { ...input, allow_stale: true }, later, async () => { throw Error('must not probe'); });
  assert.equal(stale.body.cache_status, 'stale'); assert.equal(stale.body.gate_passed, false);
  await assert.rejects(verifyLiveCheck(env, caller, { ...input, gating: true, allow_stale: true }, later,
    async () => { throw Error('offline'); }), /freshness_unmet/);
  await assert.rejects(verifyLiveCheck(env, caller, { ...input, max_age_s: 3600 }, later,
    async () => { throw Error('offline'); }), /freshness_unmet/, 'caller cannot extend default TTL');
  db.prepare('DELETE FROM verify_target_grants WHERE url=?').run(url);
  await assert.rejects(verifyLiveCheck(env, caller, { ...input, allow_stale: true }, later, async () => page()), /not_found/);
});
test('cached live observations reauthorize every redirect and legacy observations are reobserved', async () => {
  const { env, db, grant } = await fixture();
  const middle = 'https://fleet.example/middle', final = 'https://fleet.example/final';
  grant(deployment.id, middle); grant(deployment.id, final);
  const input = { deployment, url, expected_text: 'green', gating: false };
  let calls = 0;
  const request: typeof fetch = async target => {
    calls++;
    if (String(target) === url) return new Response(null, { status: 302, headers: { location: middle } });
    if (String(target) === middle) return new Response(null, { status: 302, headers: { location: final } });
    return page();
  };
  await verifyLiveCheck(env, caller, input, now, request);
  assert.equal(calls, 3);
  const cached = await verifyLiveCheck(env, caller, input, now, request);
  assert.equal(cached.body.cache_status, 'hit'); assert.equal(calls, 3);
  db.prepare('DELETE FROM verify_target_grants WHERE url=?').run(middle);
  await assert.rejects(verifyLiveCheck(env, caller, input, now, request), /not_found/);
  grant(deployment.id, middle);
  const row = db.prepare('SELECT run_id,result FROM computed_results').get() as any;
  const result = JSON.parse(row.result); delete result.redirect_chain;
  db.prepare('UPDATE computed_results SET result=? WHERE run_id=?').run(JSON.stringify(result), row.run_id);
  assert.equal((await verifyLiveCheck(env, caller, input, now, request)).body.cache_status, 'miss');
  assert.equal(calls, 6);
});
test('missing prober deployment identity and oversized provider bodies fail closed', async () => {
  const { env } = await fixture();
  await assert.rejects(verifyDeployStatus(env, caller, { deployment }, now,
    async () => new Response('x'.repeat(1024 * 1024 + 1))), /freshness_unmet/);
  env.BUILD_SHA = '';
  await assert.rejects(verifyLiveCheck(env, caller, { deployment, url, expected_text: 'green' }, now, async () => page()), /freshness_unmet/);
});
