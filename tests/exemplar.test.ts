import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { authenticate } from '../src/auth';
import { publishDoc, getDoc, listReferences, referenceWhatChanged, deleteDoc } from '../src/core';
import { applyDelta } from '../src/delta';

test('exemplars share immutable versioning, scoped lists, deltas and retirement with docs', async () => {
  const { env, tokens } = await setup();
  const c = await authenticate(new Request('https://fixture', { headers: { authorization: `Bearer ${tokens.publisher}` } }), env, new Date());
  assert.ok(c);
  const now = new Date();
  const body = Array.from({ length: 60 }, (_, i) => `reference line ${i}`).join('\n');
  const input = { kind: 'exemplar' as const, name: 'style/reference', body, change_note: 'seed', idempotency_key: 'example-key-1',
    source: { repo: 'ariaxhan/fleet-mcp', commit: 'b'.repeat(40), path: 'AGENTS.md' }, source_observed_at: now.toISOString() };
  assert.equal((await publishDoc(env, c, input, now)).body.version, 1);
  assert.equal((await publishDoc(env, c, input, now)).body.replayed, true);
  const revised = body.replace('reference line 30', 'revised line 30');
  await publishDoc(env, c, { ...input, body: revised, expected_version: 1, idempotency_key: 'example-key-2' }, now);
  const p = { name: input.name, version: '1', since_version: null, max_age_s: null, allow_stale: null, consistency: null };
  assert.equal((await getDoc(env, c, p, now, 'exemplar')).body.body, body);
  await assert.rejects(getDoc(env, c, p, now), /not_found/);
  const d = await referenceWhatChanged(env, c, 'exemplar', input.name, '1', now);
  assert.equal(applyDelta(body, d.body.unified_diff as string), revised);
  assert.equal(d.body.to_version, 2);
  assert.equal((await listReferences(env, c, 'exemplar', 'style/', 50, now)).body.resources instanceof Array, true);
  assert.equal(((await listReferences(env, c, 'exemplar', 'style/', 50, now)).body.resources as any[])[0].version, 2);
  assert.deepEqual((await listReferences(env, { ...c, sourceRepos: [] }, 'exemplar', null, 50, now)).body.resources, []);
  await assert.rejects(publishDoc(env, c, { ...input, expected_version: 1, idempotency_key: 'example-key-3' }, now), /version_conflict/);
  await deleteDoc(env, c, { ...input, expected_version: 2, idempotency_key: 'example-key-4' }, now);
  assert.deepEqual((await listReferences(env, c, 'exemplar', null, 50, now)).body.resources, []);
  assert.equal((await getDoc(env, c, p, now, 'exemplar')).body.body, body);
  await assert.rejects(getDoc(env, c, { ...p, version: null }, now, 'exemplar'), /deleted/);
});

test('JSON exemplar changes report field paths and cached deltas honor historical source access', async () => {
  const { env, tokens } = await setup();
  const caller = await authenticate(new Request('https://fixture', { headers: { authorization: `Bearer ${tokens.publisher}` } }), env, new Date());
  assert.ok(caller);
  const c = { ...caller, sourceRepos: ['ariaxhan/fleet-mcp', 'ariaxhan/nexus-office'] };
  const now = new Date();
  const input = { kind: 'exemplar' as const, name: 'json/reference', body: '{"nested":{"a":1}}', change_note: 'seed', idempotency_key: 'json-key-01',
    source: { repo: 'ariaxhan/nexus-office', commit: 'b'.repeat(40), path: 'AGENTS.md' }, source_observed_at: now.toISOString() };
  await publishDoc(env, c, input, now);
  await publishDoc(env, c, { ...input, body: '{"nested":{"a":2}}', source: { ...input.source, repo: 'ariaxhan/fleet-mcp' }, expected_version: 1, idempotency_key: 'json-key-02' }, now);
  const delta = await referenceWhatChanged(env, c, 'exemplar', input.name, '1', now);
  assert.deepEqual(delta.body.field_changes, [{ path: '/nested/a', before: 1, after: 2, operation: 'replace' }]);
  await assert.rejects(referenceWhatChanged(env, caller, 'exemplar', input.name, '1', now), /delta_unavailable/);
});
