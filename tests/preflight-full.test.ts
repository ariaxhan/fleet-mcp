import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { fleetPreflight } from '../src/connector';
import type { Caller } from '../src/auth';
const machine = 'm_' + 'd'.repeat(32);
const caller: Caller = { tokenId: 'test', principalId: 'fleet', tenantId: 'personal', namespaceId: 'personal-docs',
  capabilities: ['preflight:probe'], sourceRepos: ['ariaxhan/fleet-mcp'], policyRevision: 1 };
const now = new Date('2026-12-12T12:00:00Z');
async function fixture() {
  const h = await setup();
  h.db.prepare("INSERT INTO machines VALUES (?, 'unused','personal','personal-docs','2026-01-01',NULL)").run(machine);
  h.db.prepare("INSERT INTO connector_status(machine_id,sidecar_version,last_seq,outbox_depth,dropped_for_boundary,last_heartbeat_at) VALUES (?,'test',0,0,0,?)").run(machine, now.toISOString());
  h.db.prepare("INSERT INTO preflight_accounts VALUES ('studio','fleet','personal','personal-docs',?,'default')").run(machine);
  const check = async (input: any, c = caller) => (await fleetPreflight(h.env, c, { account: 'studio', ...input }, now)).body as any;
  return { ...h, check };
}
test('preflight isolates unknown local credentials from live server checks and rejects foreign accounts', async () => {
  const h = await fixture();
  h.db.prepare('DELETE FROM connector_status').run();
  const result = await h.check({ needs: ['server', 'claude-oauth', 'unsupported'] });
  assert.equal(result.checks[0].status, 'live');
  assert.deepEqual(result.blocked_needs, ['claude-oauth', 'unsupported']);
  assert.equal(result.checks[1].reason_code, 'connector_offline');
  assert.equal((await h.check({ needs: ['server'] })).go, true);
  await assert.rejects(h.check({ needs: [] }, { ...caller, principalId: 'foreign' }), /account_not_found/);
  await assert.rejects(h.check({ needs: [] }, { ...caller, capabilities: [] }), /forbidden/);
});
test('every local preflight queues a fresh probe and only accepts completion with a new observation', async () => {
  const h = await fixture();
  h.db.prepare('INSERT INTO probe_results VALUES (?,?,?,?,?,?)').run(machine, 'github', 'live', 'ok', '2026-12-12T11:59:59Z', now.toISOString());
  const result = await h.check({ needs: ['github'] });
  assert.equal(result.go, false);
  const id = result.checks[0].job_id;
  assert.equal(h.db.prepare('SELECT kind FROM connector_jobs WHERE job_id=?').get(id)!.kind, 'probe');
  h.db.prepare("UPDATE connector_jobs SET status='done' WHERE job_id=?").run(id);
  assert.equal((await h.check({ needs: ['github'], job_ids: { github: id } })).go, false);
  h.db.prepare('UPDATE probe_results SET source_observed_at=?').run(now.toISOString());
  assert.equal((await h.check({ needs: ['github'], job_ids: { github: id } })).go, true);
  assert.equal((await h.check({ needs: ['github'] })).go, false);
  await assert.rejects(h.check({ needs: ['codex-oauth'], job_ids: { 'codex-oauth': id } }), /job_not_found/);
});
test('GitHub server check probes each call and emits only fixed status codes', async () => {
  const h = await fixture(); h.env.GITHUB_TOKEN = 'fixture-secret';
  const original = globalThis.fetch; let calls = 0;
  globalThis.fetch = async (url, init) => {
    calls++; assert.equal(url, 'https://api.github.com/user'); assert.equal(init?.redirect, 'error');
    return new Response('private provider detail', { status: calls === 1 ? 200 : 401 });
  };
  try {
    const first = await h.check({ needs: ['server:github'] }); assert.equal(first.go, true);
    const second = await h.check({ needs: ['server:github'] }); assert.equal(second.checks[0].status, 'expired');
    assert.equal(calls, 2); assert.equal(JSON.stringify(second).includes('private provider detail'), false);
  } finally { globalThis.fetch = original; }
});
test('registered checkouts queue typed local work and revoked machines cannot be probed', async () => {
  const h = await fixture();
  h.db.prepare('INSERT INTO checkout_states VALUES (?,?,?,?,?,?,?,?,?)').run(machine, 'fleet-mcp', 'ariaxhan/fleet-mcp',
    'a'.repeat(40), 'main', 0, 'b'.repeat(64), now.toISOString(), now.toISOString());
  const result = await h.check({ needs: ['checkout:fleet-mcp', 'checkout:unregistered'] });
  const job = h.db.prepare('SELECT * FROM connector_jobs WHERE job_id=?').get(result.checks[0].job_id)!;
  assert.equal(job.kind, 'checkout_state'); assert.deepEqual(JSON.parse(String(job.params_json)), { repo: 'ariaxhan/fleet-mcp' });
  assert.equal(result.checks[1].reason_code, 'unsupported');
  h.db.prepare('UPDATE machines SET revoked_at=?').run(now.toISOString());
  await assert.rejects(h.check({ needs: ['server'] }), /account_not_found/);
});
