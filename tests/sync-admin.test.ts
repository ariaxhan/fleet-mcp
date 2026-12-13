import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { runSync } from '../src/sync-admin';
import type { Caller } from '../src/auth';
import { SOURCE_DB } from '../src/recall-store';

const caller: Caller = { tokenId: 'test', principalId: 'admin', tenantId: 'personal', namespaceId: 'personal-docs',
  policyRevision: 1, capabilities: ['admin', 'recall:sync', 'issue:read', 'connector:sync', 'connector:github'], sourceRepos: ['ariaxhan/fleet-mcp'] };
const now = new Date('2026-12-12T12:00:00Z');

test('recovery sync requires admin and refuses invalid or excluded targets before upstream access', async () => {
  const { env } = await setup();
  await assert.rejects(runSync(env, { ...caller, capabilities: ['recall:sync'] }, {}, 'agentdb', now), /forbidden/);
  await assert.rejects(runSync(env, caller, {}, 'other', now), /invalid_input/);
  await assert.rejects(runSync(env, caller, { repo: 'excluded/synthetic', idempotency_key: 'excluded-test' }, 'github', now), /source_not_allowlisted/);
});

test('agentdb recovery uses observed snapshot and reports persisted cursor without advancing on stale input', async () => {
  const { env, db } = await setup();
  const input = { idempotency_key: 'sync-test', source_db: SOURCE_DB, source_repo: 'ariaxhan/fleet-mcp', observed_at: now.toISOString(), lessons: [],
    report: { schema_version: '1', drift_flags: [] } };
  const result = await runSync(env, caller, input, 'agentdb', now);
  assert.equal(result.body.coverage, 'complete');
  assert.equal((result.body.sync_cursor as any).source_observed_at, now.toISOString());
  assert.equal((result.body.sync_cursor as any).generation, 1);
  await assert.rejects(runSync(env, caller, { ...input, idempotency_key: 'stale-test', observed_at: '2026-12-11T00:00:00Z' }, 'agentdb', now), /observation_conflict/);
  assert.equal(db.prepare('SELECT observed_at FROM recall_collections').get()?.observed_at, now.toISOString());
});

test('GitHub recovery reports complete issue and pull coverage using existing reconciliation', async () => {
  const { env, db } = await setup();
  const original = globalThis.fetch;
  globalThis.fetch = async () => Response.json([]);
  try {
    const result = await runSync(env, caller, { repo: 'ariaxhan/fleet-mcp', idempotency_key: 'github-test' }, 'github', now);
    assert.equal(result.body.coverage, 'complete');
    assert.equal((result.body.repos as any[])[0].issues.coverage, 'complete');
    assert.equal((result.body.repos as any[])[0].pulls.coverage, 'complete');
    assert.ok(db.prepare('SELECT covered_through FROM issue_coverage').get()?.covered_through);
    assert.ok(db.prepare('SELECT covered_through FROM pull_coverage').get()?.covered_through);
  } finally { globalThis.fetch = original; }
});


test('sync completion is replayed once and conflicting reuse is refused', async () => {
  const { env, db } = await setup();
  const input = { idempotency_key: 'coverage-test' };
  const first = await runSync(env, caller, input, 'agentdb', now);
  assert.equal(first.body.advanced, false);
  assert.equal(first.body.coverage, 'partial');
  assert.deepEqual((await runSync(env, caller, input, 'agentdb', now)).body, first.body);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM change_events WHERE kind='sync'").get()?.n, 1);
  await assert.rejects(runSync(env, caller, { ...input, extra: true }, 'agentdb', now), /idempotency_conflict/);
});

test('same-key concurrent recovery is rejected before dispatch', async () => {
  const { env } = await setup();
  const original = globalThis.fetch;
  let enter!: () => void, release!: () => void;
  const entered = new Promise<void>(resolve => { enter = resolve; });
  const gate = new Promise<void>(resolve => { release = resolve; });
  let requests = 0;
  globalThis.fetch = async () => { requests++; enter(); await gate; return Response.json([]); };
  const input = { repo: 'ariaxhan/fleet-mcp', idempotency_key: 'concurrent-test' };
  const first = runSync(env, caller, input, 'github', now);
  try {
    await entered;
    await assert.rejects(runSync(env, caller, { ...input, extra: true }, 'github', now), /sync_in_progress/);
    assert.equal(requests, 1);
  } finally { release(); await first; globalThis.fetch = original; }
});
