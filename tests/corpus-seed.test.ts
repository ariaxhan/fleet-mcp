import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { prepareSeed, publishSeed } from '../scripts/corpus-seed.mjs';
const hash = (s: string) => createHash('sha256').update(s).digest('hex');
const source = { repo: 'ariaxhan/fleet-mcp', commit: 'a'.repeat(40), path: 'PRD.md' };
const manifest = (body = 'personal reference') => ({ schema: 'fleet.corpus-seed/v1', source_observed_at: '2026-12-12T00:00:00Z', entries: [{ kind: 'doc', source, sha256: hash(body) }] });
test('seed validates every boundary before reading immutable source bytes', () => {
  let reads = 0;
  assert.throws(() => prepareSeed({ schema: 'fleet.corpus-seed/v1', source_observed_at: '2026-12-12T00:00:00Z', entries: [...manifest().entries, { ...manifest().entries[0], source: { ...source, repo: 'unlisted/synthetic' } }] }, () => { reads++; return 'personal reference'; }), /source_not_allowlisted/);
  assert.equal(reads, 0);
});
test('seed verifies source hash and emits deterministic publication payloads', () => {
  assert.throws(() => prepareSeed(manifest(), () => 'modified'), /source_hash_mismatch/);
  const first = prepareSeed(manifest(), () => 'personal reference');
  assert.deepEqual(first, prepareSeed(manifest(), () => 'personal reference'));
  assert.equal(first[0].path, '/v1/refs/publish');
  assert.equal(first[0].input.body, 'personal reference');
});
test('brief source JSON maps to create path without fabricating content', () => {
  const body = JSON.stringify({ goal: 'Verify personal repo', inputs: [], acceptance: ['Verified'], constraints: [] });
  const m = { schema: 'fleet.corpus-seed/v1', source_observed_at: '2026-12-12T00:00:00Z', entries: [{ kind: 'brief', source, sha256: hash(body) }] };
  const [entry] = prepareSeed(m, () => body);
  assert.equal(entry.path, '/v1/briefs/create');
  assert.equal(entry.input.goal, 'Verify personal repo');
});
test('publication retains version hashes and stops on a failed entry', async () => {
  const entries = prepareSeed(manifest(), () => 'personal reference');
  const receipt = await publishSeed(entries, 'https://fleet.example', 'token', async () => Response.json({version: 1, content_hash: hash('personal reference')}));
  assert.equal(receipt[0].result.version, 1);
  await assert.rejects(publishSeed(entries, 'https://fleet.example', 'token', async () => Response.json({error:'forbidden'}, {status:403})), /seed_publish_failed/);
});

test('committed personal corpus seeds through real authenticated handlers and replays without new records', async () => {
  const { readFileSync } = await import('node:fs');
  const { execFileSync } = await import('node:child_process');
  const { setup } = await import('./harness');
  const { handle } = await import('../src/handler');
  const { db, env, tokens } = await setup();
  db.prepare("UPDATE tokens SET capabilities = ? WHERE principal_id = 'publisher'").run(JSON.stringify(['context:read','context:publish','brief:write','brief:read']));
  const manifest = JSON.parse(readFileSync('corpus/seed-manifest.json', 'utf8'));
  const entries = prepareSeed(manifest, s => execFileSync('git', ['show', `${s.commit}:${s.path}`]));
  const fetcher: typeof fetch = async (url, init) => handle(new Request(String(url), init), env);
  const first = await publishSeed(entries, 'https://fleet.example', tokens.publisher, fetcher);
  assert.equal(first.length, 3);
  assert.ok(first.every(x => x.result.version === 1 && x.result.content_hash?.length === 64));
  const second = await publishSeed(entries, 'https://fleet.example', tokens.publisher, fetcher);
  assert.deepEqual(second.map(x => x.result.content_hash), first.map(x => x.result.content_hash));
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM resources WHERE kind = 'exemplar'").get()?.n, 1);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM brief_heads').get()?.n, 1);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM versions WHERE kind = 'doc'").get()?.n, 1);
});

test('exemplar seeds preserve kind and explicit resource name', () => {
  const m = manifest();
  const [entry] = prepareSeed({...m, entries: [{...m.entries[0],kind:'exemplar',name:'personal-rule'}]}, () => 'personal reference');
  assert.equal(entry.input.kind, 'exemplar');
  assert.equal(entry.input.name, 'personal-rule');
});
