// Run against an already migrated local workerd instance, never a remote service.
import assert from 'node:assert/strict';
import { generateKeyPairSync, createHmac } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { writeFileSync } from 'node:fs';
import { runSuite } from '../sidecar/verification.mjs';
import { signRequest } from '../sidecar/sign.mjs';

const base = process.argv[2] ?? 'http://localhost:18750';
const target = new URL(base);
if (target.protocol !== 'http:' || target.hostname !== 'localhost') throw Error('local_surface_only');
const output = process.argv[3] ?? '/tmp/fleet-23-studio-receipt.json';
const tokenId = 'a'.repeat(32), token = `fmt_${tokenId}.${'A'.repeat(43)}`;
const verifier = createHmac('sha256', 'verify-local-key').update(token).digest('hex');
const { publicKey, privateKey } = generateKeyPairSync('ed25519');
const machine = 'm_' + 'f'.repeat(32);
const key = publicKey.export({ format: 'der', type: 'spki' }).subarray(12).toString('base64url');
const at = new Date().toISOString();
const sql = `INSERT OR REPLACE INTO tokens VALUES ('${tokenId}', '${verifier}', 1, 'verify-local', 'personal', 'personal-docs', '["verify:check","verify:suite"]', '["ariaxhan/fleet-mcp"]', 'local-test', '${at}', '2099-01-01', NULL);
INSERT OR REPLACE INTO machines VALUES ('${machine}','${key}','personal','personal-docs','${at}',NULL);
INSERT OR REPLACE INTO connector_status (machine_id,sidecar_version,last_seq,outbox_depth,dropped_for_boundary,last_heartbeat_at) VALUES ('${machine}','verify-23',0,0,0,'${at}');`;
execFileSync('node_modules/.bin/wrangler', ['d1', 'execute', 'fleet-mcp-staging', '--env', 'staging', '--local', '--command', sql], { stdio: 'pipe' });
const suite = runSuite();
assert.equal(suite.passed, true, 'actual registered suite');
writeFileSync(output + '.suite.json', JSON.stringify(suite, null, 2) + '\n');
const body = JSON.stringify(suite);
const push = await fetch(base + '/ingest/verification', { method: 'POST', body,
  headers: signRequest(privateKey, machine, 'POST', '/ingest/verification', body) });
assert.equal(push.status, 200, await push.text());
// Connector liveness and suite observation age are independent. Refresh only liveness.
const heartbeat = JSON.stringify({ sidecar_version: 'verify-23', records: [],
  heartbeat: { last_seq: 0, outbox_depth: 0, dropped_for_boundary: 0 } });
const alive = await fetch(base + '/ingest/fleet', { method: 'POST', body: heartbeat,
  headers: signRequest(privateKey, machine, 'POST', '/ingest/fleet', heartbeat) });
assert.equal(alive.status, 200, await alive.text());
const check = async input => {
  const r = await fetch(base + '/v1/verify/check', { method: 'POST',
    headers: { authorization: 'Bearer ' + token, 'content-type': 'application/json' }, body: JSON.stringify({ max_age_s: 3600, ...input }) });
  const value = await r.json();
  assert.equal(r.status, 200, JSON.stringify(value));
  return value;
};
const stored = await check({ identity: suite.identity });
const changed = await check({ identity: { ...suite.identity, lockfile_hash: '0'.repeat(64) } });
const forced = await check({ identity: suite.identity, force: true });
assert.equal(stored.run_id, suite.run_id);
assert.equal(stored.passed, true);
assert.equal(changed.cache_status, 'miss');
assert.equal(forced.reason, 'sidecar_rerun_required');
const checks = { actual_suite_passed: suite.passed, stored_run_matches: stored.run_id === suite.run_id,
  changed_lockfile_status: changed.cache_status, force_reason: forced.reason };
writeFileSync(output, JSON.stringify({ runtime: 'Cloudflare workerd local, signed Studio producer, actual registered typecheck',
  checks, suite, stored, changed, forced }, null, 2) + '\n');
console.log(JSON.stringify(checks));
