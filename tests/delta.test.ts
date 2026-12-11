import { test } from 'node:test';
import assert from 'node:assert/strict';
import { computeDelta, applyDelta } from '../src/delta';

test('delta reconstructs the new version and is smaller than the body for small edits', () => {
  const a = Array.from({ length: 200 }, (_, i) => `line ${i}`).join('\n');
  const b = a.replace('line 100', 'line one hundred').replace('line 5\n', '');
  const d = computeDelta(a, b, 1, 2)!;
  assert.equal(d.unchanged, false);
  assert.equal(applyDelta(a, d.unified_diff), b);
  assert.ok(d.unified_diff.length < b.length / 5);
  assert.equal(d.added, 1); assert.equal(d.removed, 2);
});
test('identical versions are unchanged with an empty diff', () => {
  const d = computeDelta('a\nb', 'a\nb', 1, 2)!;
  assert.deepEqual([d.unchanged, d.unified_diff], [true, '']);
});
test('edge cases: empty sides, insert at start, trailing newline', () => {
  for (const [a, b] of [['', 'x\ny'], ['x\ny', ''], ['b', 'a\nb'], ['a\n', 'a'], ['a', 'a\n'], ['1\n2\n3', '3\n2\n1']])
    assert.equal(applyDelta(a, computeDelta(a, b, 1, 2)!.unified_diff), b, JSON.stringify([a, b]));
});
test('oversized inputs return null so the caller serves the full body', () => {
  const big = (n: number) => Array.from({ length: 3000 }, (_, i) => `${n}-${i}`).join('\n');
  assert.equal(computeDelta(big(1), big(2), 1, 2), null);
});
