import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';

const SHA = 'b'.repeat(40), OBSERVED = new Date().toISOString();
const doc = (body: string, key: string, base?: number) => ({ body, change_note: 'seed', idempotency_key: key, expected_version: base,
  source: { repo: 'ariaxhan/fleet-mcp', commit: SHA, path: 'AGENTS.md' }, source_observed_at: OBSERVED });
const DOC = 'ariaxhan/fleet-mcp/AGENTS.md';

test('fenced checkpoints, stale writers rejected, stable attempt ids with supersession', async () => {
  const { tokens, call } = await setup(), t = tokens.agent;
  const a1 = await call(t, '/v1/handoff/attempt', { session: 's1', task: 'fleet-mcp#25', worker: 'w1', idempotency_key: 'start-0001' });
  assert.equal(a1.status, 201);
  assert.deepEqual([a1.body.attempt_id, a1.body.fence], ['s1#1', 1]);
  assert.equal((await call(t, '/v1/handoff/attempt', { session: 's1', task: 'fleet-mcp#25', worker: 'w1', idempotency_key: 'start-0001' })).body.replayed, true);
  const cp1 = await call(t, '/v1/handoff/checkpoint', { session: 's1', attempt_id: 's1#1', fence: 1, state: { step: 'one' }, idempotency_key: 'cp-00001' });
  assert.equal(cp1.status, 201);
  assert.equal(cp1.body.fence, 1);

  const a2 = await call(t, '/v1/handoff/attempt', { session: 's1', task: 'fleet-mcp#25', worker: 'w2', idempotency_key: 'start-0002' });
  assert.deepEqual([a2.body.attempt_id, a2.body.fence, a2.body.superseded], ['s1#2', 2, ['s1#1']]);
  const stale = await call(t, '/v1/handoff/checkpoint', { session: 's1', attempt_id: 's1#1', fence: 1, state: { step: 'zombie' }, idempotency_key: 'cp-00002' });
  assert.equal(stale.status, 409);
  assert.equal(stale.body.error, 'stale_fence');
  const cp2 = await call(t, '/v1/handoff/checkpoint', { session: 's1', attempt_id: 's1#2', fence: 2, state: { step: 'two' }, idempotency_key: 'cp-00003' });
  assert.equal(cp2.body.fence, 2);

  assert.equal((await call(t, '/v1/handoff/cancel', { attempt_id: 's1#2', reason: 'owner stop', idempotency_key: 'cancel-001' })).body.state, 'cancelled');
  assert.equal((await call(t, '/v1/handoff/cancel', { attempt_id: 's1#2', reason: 'again', idempotency_key: 'cancel-002' })).body.error, 'attempt_not_running');
  assert.equal((await call(t, '/v1/handoff/checkpoint', { session: 's1', attempt_id: 's1#2', fence: 2, state: {}, idempotency_key: 'cp-00004' })).body.error, 'attempt_not_running');

  const h = await call(t, '/v1/handoff/history?task=' + encodeURIComponent('fleet-mcp#25'));
  assert.deepEqual(h.body.runs.map((r: any) => [r.attempt_id, r.state, r.superseded_by, r.fence]), [['s1#1', 'superseded', 's1#2', 1], ['s1#2', 'cancelled', null, 2]]);
  assert.deepEqual(h.body.runs[1].checkpoint_ids, ['s1/2']);
  assert.equal(h.body.prior_attempt.attempt_id, 's1#1');
  assert.equal((await call(t, '/v1/handoff/attempt', { session: 's1', task: 'other', worker: 'w', idempotency_key: 'start-0009' })).body.error, 'task_mismatch');
});

test('resume pins versions: a newer doc is flagged, never substituted; complete only when every source composes', async () => {
  const { tokens, call } = await setup(), t = tokens.agent;
  await call(t, '/v1/docs/publish', doc('one', 'key-00001'));
  await call(t, '/v1/handoff/attempt', { session: 's2', task: 'tk', worker: 'w', idempotency_key: 'start-0001' });
  assert.equal((await call(t, '/v1/handoff/checkpoint', { session: 's2', attempt_id: 's2#1', fence: 1, state: {}, pins: { docs: { [DOC]: 9 } }, idempotency_key: 'cp-00001' })).body.error, 'pin_not_found');
  const noCp = await call(t, '/v1/handoff/resume?session=s2');
  assert.equal(noCp.body.partial, true);
  assert.equal(noCp.body.checkpoint, null);
  const cp = await call(t, '/v1/handoff/checkpoint', { session: 's2', attempt_id: 's2#1', fence: 1, state: { step: 'x' }, pins: { docs: { [DOC]: 1 } }, idempotency_key: 'cp-00002' });
  assert.equal(cp.status, 201);
  assert.equal(cp.body.watermarks.docs.change_seq, 1);
  await call(t, '/v1/docs/publish', doc('two', 'key-00002', 1));

  const r = await call(t, '/v1/handoff/resume?session=s2');
  assert.equal(r.status, 200);
  assert.equal(r.body.complete, true, JSON.stringify(r.body.partial_reasons));
  assert.equal(r.body.partial, false);
  const pin = r.body.composition.docs.pinned[0];
  assert.deepEqual([pin.pinned_version, pin.current_version, pin.changed], [1, 2, true]);
  assert.deepEqual(r.body.composition.docs.events_since_checkpoint.map((e: any) => e.version), [2]);
  assert.equal(r.body.checkpoint.watermarks.docs.change_seq, 1);
  assert.equal(r.body.composition.docs.pinned[0].body, undefined, 'no newer body served');
});

test('partial results are labeled partial when a source cannot be composed', async () => {
  const { tokens, call } = await setup();
  await call(tokens.agent, '/v1/docs/publish', doc('one', 'key-00001'));
  await call(tokens.agent, '/v1/handoff/attempt', { session: 's3', task: 'tk', worker: 'w', idempotency_key: 'start-0001' });
  await call(tokens.agent, '/v1/handoff/checkpoint', { session: 's3', attempt_id: 's3#1', fence: 1, state: {}, pins: { docs: { [DOC]: 1 } }, idempotency_key: 'cp-00001' });
  // A caller without read access to docs, issues or lessons gets a partial, never a complete-looking answer.
  const r = await call(tokens.handoffonly, '/v1/handoff/resume?session=s3');
  assert.equal(r.body.complete, false);
  assert.equal(r.body.partial, true);
  assert.deepEqual(r.body.partial_reasons.map((x: any) => x.source).sort(), ['docs', 'issues', 'lessons']);
  assert.equal((await call(tokens.reader, '/v1/handoff/resume?session=s3')).status, 403);
  assert.equal((await call(tokens.agent, '/v1/handoff/resume?session=nope')).status, 404);
});

test('finish sets outcome and respects the fence', async () => {
  const { tokens, call } = await setup(), t = tokens.agent;
  await call(t, '/v1/handoff/attempt', { session: 's4', task: 'tk', worker: 'w', idempotency_key: 'start-0001' });
  assert.equal((await call(t, '/v1/handoff/finish', { attempt_id: 's4#1', fence: 0, outcome: 'done', idempotency_key: 'fin-00001' })).body.error, 'stale_fence');
  const f = await call(t, '/v1/handoff/finish', { attempt_id: 's4#1', fence: 1, outcome: 'done', summary: 'ok', idempotency_key: 'fin-00002' });
  assert.equal(f.body.state, 'completed');
  assert.equal((await call(t, '/v1/handoff/sessions?state=completed')).body.sessions[0].session, 's4');
});
