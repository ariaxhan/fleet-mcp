import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { createBrief, reviseBrief, recordBriefRun, getBrief, getBriefRun, listBriefs, briefRunHistory } from '../src/brief';
import { sha256Hex, type Caller } from '../src/auth';
const caller: Caller = { tokenId: 'brief-test', principalId: 'writer', tenantId: 'personal', namespaceId: 'personal-docs',
  capabilities: ['brief:read','brief:write','brief:record'], sourceRepos: ['ariaxhan/fleet-mcp'], policyRevision: 1 };
const now = new Date(), params = (v: Record<string,string>) => new URLSearchParams(v);
const input = { id: 'brief-one', goal: 'Build personal resource', inputs: [], acceptance: ['Works'], constraints: ['Personal projects only'], source_ref: 'ariaxhan/fleet-mcp#19', idempotency_key: 'create-001' };

test('brief body versions and shared deltas remain independent from append-only run history', async () => {
  const { env, db } = await setup();
  const a = await createBrief(env, caller, input, now); assert.equal(a.body.version, 1);
  assert.equal((await createBrief(env, caller, input, now)).body.replayed, true);
  await assert.rejects(createBrief(env, caller, { ...input, goal: 'Different request' }, now), /idempotency_conflict/);
  const revision = { brief_id: input.id, base_version: 1, changes: { goal: 'Build revised personal resource' }, change_note: 'Clarify', idempotency_key: 'revise-001' };
  assert.equal((await reviseBrief(env, caller, revision, now)).body.version, 2);
  assert.equal((await reviseBrief(env, caller, revision, now)).body.replayed, true);
  await assert.rejects(reviseBrief(env, caller, { ...revision, idempotency_key: 'revise-002' }, now), /version_conflict/);
  const run = { brief_id: input.id, brief_version: 1, outcome: 'failed', summary: 'Prior version failed', duration_s: 2, worker: 'worker-one', lesson_ids: ['lesson-one'], idempotency_key: 'record-001' };
  assert.equal((await recordBriefRun(env, caller, run, now)).body.uri, 'run://brief-one/1');
  assert.equal((await recordBriefRun(env, caller, run, now)).body.replayed, true);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM versions WHERE kind = 'brief'").get()!.n, 2);
  const b = await getBrief(env, caller, params({ id: input.id }), now);
  assert.equal(b.body.version, 2); assert.equal((b.body.runs as any[])[0].brief_version, 1);
  const old = await getBrief(env, caller, params({ id: input.id, version: '1', include_runs: 'false' }), now);
  assert.equal(old.body.goal, input.goal); assert.equal(old.body.runs, undefined);
  const delta = await getBrief(env, caller, params({ id: input.id, since_version: '1' }), now);
  assert.match((delta.body.delta as any).unified_diff, /Build revised personal resource/);
  const reconstructed = (delta.body.delta as any).unified_diff.split('\n').filter((line: string) => line.startsWith('+')).map((line: string) => line.slice(1)).join('\n');
  assert.equal(await sha256Hex(reconstructed), delta.body.content_hash);
  assert.equal(delta.body.body_encoding, 'canonical-json');
  assert.equal(await sha256Hex(b.body.body_text as string), b.body.content_hash);
  assert.equal((await getBrief(env, caller, params({ id: input.id, since_version: '2' }), now)).body.unchanged, true);
  const runRead = await getBriefRun(env, caller, params({ id: input.id, n: '1' }), now);
  assert.equal(runRead.body.worker, 'worker-one');
  assert.equal(typeof (runRead.body.meta as any).source_observed_at, 'string');
  assert.equal(typeof runRead.size, 'number');
  assert.equal((await listBriefs(env, caller, params({}), now)).body.briefs instanceof Array, true);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM change_events WHERE kind = 'run'").get()!.n, 1);
});

test('concurrent duplicate creates, revisions, and runs have atomic receipts and no duplicate effects', async () => {
  const { env, db } = await setup();
  const created = await Promise.all([createBrief(env, caller, input, now), createBrief(env, caller, input, now)]);
  assert.equal(created.length, 2); assert.equal(db.prepare('SELECT COUNT(*) AS n FROM brief_heads').get()!.n, 1);
  const revisions = await Promise.allSettled([1,2].map(n => reviseBrief(env, caller, { brief_id: input.id, base_version: 1,
    changes: { goal: `Revision ${n}` }, change_note: 'Race', idempotency_key: `revise-00${n}` }, now)));
  assert.equal(revisions.filter(x => x.status === 'fulfilled').length, 1);
  const base = { brief_id: input.id, brief_version: 1, outcome: 'done', summary: 'Complete', duration_s: 1, idempotency_key: 'record-001' };
  await Promise.all([recordBriefRun(env, caller, base, now), recordBriefRun(env, caller, base, now)]);
  await Promise.all([2,3].map(n => recordBriefRun(env, caller, { ...base, idempotency_key: `record-00${n}` }, now)));
  const runs = (await briefRunHistory(env, caller, params({ id: input.id }), now)).body.runs as any[];
  assert.deepEqual(runs.map(r => r.n), [1,2,3]);
  assert.equal((await listBriefs(env, caller, params({ state: 'done' }), now)).body.briefs instanceof Array, true);
});

test('brief permissions, source isolation, validation and integrity fail closed', async () => {
  const { env } = await setup();
  await createBrief(env, caller, input, now);
  await assert.rejects(getBrief(env, { ...caller, sourceRepos: [] }, params({ id: input.id }), now), /not_found/);
  await assert.rejects(createBrief(env, { ...caller, capabilities: ['brief:read'] }, input, now), /forbidden/);
  await assert.rejects(createBrief(env, caller, { ...input, source_repo: 'ariaxhan/fleet-mcp', source_ref: 'synthetic/excluded#1', idempotency_key: 'create-003' }, now), /source_not_allowlisted/);
  await assert.rejects(createBrief(env, caller, { ...input, source_ref: 'synthetic/excluded#1', source_repo: 'synthetic/excluded', idempotency_key: 'create-002' }, now), /source_not_allowlisted/);
  await assert.rejects(recordBriefRun(env, caller, { brief_id: input.id, brief_version: 9, outcome: 'done', summary: 'Done', duration_s: 0, idempotency_key: 'record-001' }, now), /not_found/);
  await assert.rejects(getBrief(env, caller, params({ id: input.id, version: '-1' }), now), /invalid_input/);
  for (const key of (env.BLOBS as any).m.keys()) (env.BLOBS as any).m.set(key, new TextEncoder().encode('{}').buffer);
  await assert.rejects(getBrief(env, caller, params({ id: input.id }), now), /integrity_failure/);
});

 test('seeded brief provenance survives revisions and replay respects updated repo permissions', async () => {
  const { env } = await setup();
  const seeded = { ...input, source_observed_at: '2026-11-01T00:00:00.000Z', source: { repo: 'ariaxhan/fleet-mcp', commit: 'a'.repeat(40), path: 'PRD.md' } };
  await createBrief(env, caller, seeded, now);
  await reviseBrief(env, caller, { brief_id: input.id, base_version: 1, changes: { goal: 'Seed clarified' }, change_note: 'Clarification', idempotency_key: 'revise-001' }, now);
  const brief = await getBrief(env, caller, params({ id: input.id }), now);
  assert.deepEqual(brief.body.provenance, seeded.source);
  assert.equal((brief.body.meta as any).source_observed_at, seeded.source_observed_at);
  await assert.rejects(createBrief(env, { ...caller, sourceRepos: [] }, seeded, now), /not_found/);
  assert.equal(typeof (brief.body.meta as any).source_observed_at, 'string');
});


test('brief source observation timestamps reject invalid values and clamp future observations', async () => {
  const { env } = await setup();
  await assert.rejects(createBrief(env, caller, { ...input, source_observed_at: 'invalid' }, now), /invalid_input/);
  await createBrief(env, caller, { ...input, source_observed_at: '2099-01-01T00:00:00.000Z' }, now);
  const brief = await getBrief(env, caller, params({ id: input.id }), now);
  assert.equal((brief.body.meta as any).source_observed_at, now.toISOString());
});
