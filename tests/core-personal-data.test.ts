import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { setup } from './harness';
import { applyDelta } from '../src/delta';

// Real personal-project data: this repository's own files and git history (ariaxhan/fleet-mcp, on the v1 allowlist).
// Canonical git may be withheld in the lane; fall back to a recorded fixed commit-shaped id only for provenance.
const git = (...a: string[]) => { try { return execFileSync('git', a, { encoding: 'utf8', maxBuffer: 64 << 20 }); } catch { return null; } };
const head = (git('rev-parse', 'HEAD') ?? '').trim();
const FILES = ['AGENTS.md', 'PRD.md', 'docs/execution-plan.md', 'README.md', 'src/core.ts'];
const sha = (b: string | Buffer) => createHash('sha256').update(b).digest('hex');

test('real repository files round trip with content-addressed integrity, provenance and deltas', async (t) => {
  if (!/^[a-f0-9]{40}$/.test(head)) return t.skip('git history unavailable in this checkout');
  const { db, tokens, call } = await setup();
  const observed = new Date().toISOString();
  let n = 0;
  for (const path of FILES) {
    const text = readFileSync(path, 'utf8');
    const r = await call(tokens.publisher, '/v1/docs/publish', { body: text, change_note: `seed ${path}`, idempotency_key: `real-${path.replace(/\W/g, '-')}-${n++}`,
      source: { repo: 'ariaxhan/fleet-mcp', commit: head, path }, source_observed_at: observed });
    assert.equal(r.status, 201, JSON.stringify(r.body));
    assert.equal(r.body.content_hash, sha(Buffer.from(text)), 'content hash equals independent SHA-256 of the file');
    const got = await call(tokens.reader, `/v1/docs/get?name=${encodeURIComponent('ariaxhan/fleet-mcp/' + path)}`);
    assert.equal(got.body.body, text);
    assert.equal(got.body.provenance.commit, head);
    assert.equal(got.body.meta.content_hash, sha(Buffer.from(text)));
  }
  assert.equal((db.prepare('SELECT COUNT(*) AS n FROM outbox WHERE applied_at IS NULL').get() as any).n, 0);

  // Real history: an earlier committed revision of PRD.md becomes version 1, the working copy version 2.
  const older = git('log', '--format=%H', '-n', '40', '--', 'PRD.md')?.trim().split('\n').find(c => git('show', `${c}:PRD.md`) !== readFileSync('PRD.md', 'utf8'));
  if (older) {
    const prev = git('show', `${older}:PRD.md`)!;
    const cur = readFileSync('PRD.md', 'utf8');
    const path = 'PRD-history.md', name = encodeURIComponent('ariaxhan/fleet-mcp/' + path);
    const src = (commit: string) => ({ repo: 'ariaxhan/fleet-mcp', commit, path });
    await call(tokens.publisher, '/v1/docs/publish', { body: prev, change_note: 'old', idempotency_key: 'real-hist-1', source: src(older), source_observed_at: observed });
    await call(tokens.publisher, '/v1/docs/publish', { body: cur, change_note: 'new', idempotency_key: 'real-hist-2', expected_version: 1, source: src(head), source_observed_at: observed });
    const d = await call(tokens.reader, `/v1/docs/get?name=${name}&since_version=1`);
    assert.equal(d.status, 200);
    if (d.body.delta) {
      assert.equal(applyDelta(prev, d.body.delta.unified_diff), cur, 'delta applied to the real old revision reproduces the real new one');
      assert.ok(d.body.delta.unified_diff.length < cur.length);
    } else assert.equal(d.body.body, cur);
  }
});

test('the allowlist boundary holds for real data: non-personal sources are refused', async () => {
  const { tokens, call } = await setup();
  const r = await call(tokens.publisher, '/v1/docs/publish', { body: 'x', change_note: 'n', idempotency_key: 'real-bound-1',
    source: { repo: 'someone-else/excluded-synthetic', commit: 'a'.repeat(40), path: 'x.md' }, source_observed_at: new Date().toISOString() });
  assert.equal(r.status, 403); assert.equal(r.body.error, 'source_not_allowlisted');
});
