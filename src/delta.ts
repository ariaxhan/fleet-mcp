/** Delta engine: line-level unified diff between two versions of a text resource (PRD 7.2). */
export interface Delta { from_version: number; to_version: number; unified_diff: string; added: number; removed: number; unchanged: boolean }
const MAX_CELLS = 4_000_000; // Design decision: bound the LCS table; beyond it the caller gets the full body instead.
const CONTEXT = 3; // Design decision: unified diff context lines.

type Op = [' ' | '+' | '-', string];
function ops(a: string[], b: string[]): Op[] | null {
  let head = 0;
  while (head < a.length && head < b.length && a[head] === b[head]) head++;
  let tail = 0;
  while (tail < a.length - head && tail < b.length - head && a[a.length - 1 - tail] === b[b.length - 1 - tail]) tail++;
  const x = a.slice(head, a.length - tail), y = b.slice(head, b.length - tail);
  if ((x.length + 1) * (y.length + 1) > MAX_CELLS) return null;
  const w = y.length + 1, t = new Uint32Array((x.length + 1) * w);
  for (let i = x.length - 1; i >= 0; i--) for (let j = y.length - 1; j >= 0; j--)
    t[i * w + j] = x[i] === y[j] ? t[(i + 1) * w + j + 1] + 1 : Math.max(t[(i + 1) * w + j], t[i * w + j + 1]);
  const out: Op[] = a.slice(0, head).map(l => [' ', l]);
  let i = 0, j = 0;
  while (i < x.length || j < y.length) {
    if (i < x.length && j < y.length && x[i] === y[j]) { out.push([' ', x[i]]); i++; j++; }
    else if (j < y.length && (i === x.length || t[i * w + j + 1] >= t[(i + 1) * w + j])) out.push(['+', y[j++]]);
    else out.push(['-', x[i++]]);
  }
  for (const l of a.slice(a.length - tail)) out.push([' ', l]);
  return out;
}

export function computeDelta(from: string, to: string, fromVersion: number, toVersion: number): Delta | null {
  const o = ops(from.split('\n'), to.split('\n'));
  if (!o) return null;
  const added = o.filter(x => x[0] === '+').length, removed = o.filter(x => x[0] === '-').length;
  if (!added && !removed) return { from_version: fromVersion, to_version: toVersion, unified_diff: '', added, removed, unchanged: true };
  const lines: string[] = [];
  let aLine = 1, bLine = 1, k = 0;
  const near = o.map((_, i) => o.slice(Math.max(0, i - CONTEXT), i + CONTEXT + 1).some(x => x[0] !== ' '));
  while (k < o.length) {
    if (!near[k]) { if (o[k][0] !== '+') aLine++; if (o[k][0] !== '-') bLine++; k++; continue; }
    const start = k, a0 = aLine, b0 = bLine;
    let aN = 0, bN = 0; const body: string[] = [];
    while (k < o.length && near[k]) {
      body.push(o[k][0] + o[k][1]);
      if (o[k][0] !== '+') { aN++; aLine++; }
      if (o[k][0] !== '-') { bN++; bLine++; }
      k++;
    }
    void start;
    lines.push(`@@ -${a0},${aN} +${b0},${bN} @@`, ...body);
  }
  return { from_version: fromVersion, to_version: toVersion, unified_diff: lines.join('\n'), added, removed, unchanged: false };
}

/** Applies a unified diff produced by computeDelta; used to prove a delta reconstructs the new version. */
export function applyDelta(from: string, diff: string): string {
  if (!diff) return from;
  const src = from.split('\n'), out: string[] = [];
  let pos = 0;
  const lines = diff.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const m = /^@@ -(\d+),(\d+) \+(\d+),(\d+) @@$/.exec(lines[i]);
    if (!m) throw new Error('malformed_delta');
    const start = Number(m[1]) - 1;
    while (pos < start) out.push(src[pos++]);
    while (i + 1 < lines.length && !lines[i + 1].startsWith('@@ ')) {
      const l = lines[++i];
      if (l[0] === ' ') { out.push(src[pos++]); } else if (l[0] === '-') pos++; else if (l[0] === '+') out.push(l.slice(1));
    }
  }
  while (pos < src.length) out.push(src[pos++]);
  return out.join('\n');
}
