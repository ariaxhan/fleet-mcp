import { test } from 'node:test';
import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { setup } from './harness';
import { ingestVerification, verificationCheck } from '../src/verification';
import type { Caller } from '../src/auth';
const machine = { machineId: 'm_' + 'a'.repeat(32), tenantId: 'personal', namespaceId: 'personal-docs' };
const caller: Caller = { tokenId: 'x', principalId: 'x', tenantId: 'personal', namespaceId: 'personal-docs', capabilities: ['verify:check', 'verify:suite'], sourceRepos: ['ariaxhan/fleet-mcp'], policyRevision: 1 };
const identity = { repo: 'ariaxhan/fleet-mcp', suite: 'fleet-mcp-typecheck', suite_version: '1', tree_hash: 'a'.repeat(64), lockfile_hash: 'b'.repeat(64), runtime_hash: 'c'.repeat(64), environment_hash: 'd'.repeat(64) };
test('a failed rerun supersedes green even when receipt timestamps tie', async () => {
  const { db, env } = await setup();
  const now = new Date();
  db.prepare("INSERT INTO machines VALUES (?, 'key', 'personal', 'personal-docs', 'now', NULL)").run(machine.machineId);
  db.prepare("INSERT INTO connector_status (machine_id, sidecar_version, last_seq, outbox_depth, dropped_for_boundary, last_heartbeat_at) VALUES (?, 'full', 0, 0, 0, ?)").run(machine.machineId, now.toISOString());
  for (const passed of [true, false]) await ingestVerification(env, machine, new TextEncoder().encode(JSON.stringify({ identity, run_id: randomUUID(), passed, exit_code: passed ? 0 : 1, output_hash: 'e'.repeat(64), computed_at: now.toISOString(), source_observed_at: now.toISOString() })), now);
  assert.equal((await verificationCheck(env, caller, { identity }, now)).body.passed, false);
});
test('chronological failure wins over lexically later offset green timestamp', async () => {
  const { db, env } = await setup();
  const now = new Date('2026-12-12T14:00:00Z');
  db.prepare("INSERT INTO machines VALUES (?, 'key', 'personal', 'personal-docs', 'now', NULL)").run(machine.machineId);
  db.prepare("INSERT INTO connector_status (machine_id, sidecar_version, last_seq, outbox_depth, dropped_for_boundary, last_heartbeat_at) VALUES (?, 'full', 0, 0, 0, ?)").run(machine.machineId, now.toISOString());
  for (const [passed, at] of [[true, '2026-12-12T15:00:00+02:00'], [false, '2026-12-12T13:59:00Z']] as const) {
    await ingestVerification(env, machine, new TextEncoder().encode(JSON.stringify({ identity, run_id: randomUUID(), passed, exit_code: passed ? 0 : 1, output_hash: 'e'.repeat(64), computed_at: at, source_observed_at: at })), now);
  }
  assert.equal((await verificationCheck(env, caller, { identity, max_age_s: 10000 }, now)).body.passed, false);
});
test('late completion of an older observation cannot replace a newer failed rerun', async () => {
  const { db, env } = await setup();
  const now = new Date('2026-12-12T14:00:00Z');
  db.prepare("INSERT INTO machines VALUES (?, 'key', 'personal', 'personal-docs', 'now', NULL)").run(machine.machineId);
  db.prepare("INSERT INTO connector_status (machine_id, sidecar_version, last_seq, outbox_depth, dropped_for_boundary, last_heartbeat_at) VALUES (?, 'full', 0, 0, 0, ?)").run(machine.machineId, now.toISOString());
  for (const [passed, source_observed_at, computed_at] of [
    [false, '2026-12-12T13:59:00Z', '2026-12-12T13:59:30Z'],
    [true, '2026-12-12T13:58:00Z', '2026-12-12T13:59:50Z'],
  ] as const) await ingestVerification(env, machine, new TextEncoder().encode(JSON.stringify({identity, run_id: randomUUID(), passed, exit_code: passed ? 0 : 1, output_hash: 'e'.repeat(64), computed_at, source_observed_at})), now);
  assert.equal((await verificationCheck(env, caller, {identity}, now)).body.passed, false);
});
