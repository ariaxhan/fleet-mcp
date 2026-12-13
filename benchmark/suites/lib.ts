// Shared recorder for benchmark suites. Protocol reused from llm-bench (programmatic verifiers return
// a score plus details, never a judge) and model-familiarity-engine (hard gates; any failed hard gate
// is NOT CERTIFIED, pending gates give only a CONDITIONAL verdict). See benchmark/reuse-matrix.md.
import { mkdirSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

export type Status = 'PASS' | 'FAIL' | 'PENDING';
export interface Check { id: string; status: Status; hard: boolean; expected: unknown; observed: unknown; detail?: string }
export interface Recorder { pending(id: string, why: string): void; check(id: string, fn: () => unknown | Promise<unknown>, expected: unknown, opts?: { hard?: boolean }): Promise<void> }

export function verdict(checks: Check[]): 'CERTIFIED' | 'CONDITIONAL' | 'NOT CERTIFIED' {
  if (checks.some(c => c.hard && c.status === 'FAIL')) return 'NOT CERTIFIED';
  if (checks.some(c => c.status !== 'PASS')) return 'CONDITIONAL';
  return 'CERTIFIED';
}
const stable = (v: unknown): string => JSON.stringify(v, (_k, x) => x && typeof x === 'object' && !Array.isArray(x)
  ? Object.fromEntries(Object.entries(x).sort(([a], [b]) => a < b ? -1 : 1)) : x);

export async function runSuite(name: string, version: string, body: (r: Recorder) => Promise<void>): Promise<void> {
  const checks: Check[] = [];
  const r: Recorder = {
    pending(id, why) { checks.push({ id, status: 'PENDING', hard: false, expected: 'live run', observed: null, detail: why }); },
    async check(id, fn, expected, opts = {}) {
      const hard = opts.hard !== false;
      try {
        const observed = await fn();
        const ok = stable(observed) === stable(expected);
        checks.push({ id, status: ok ? 'PASS' : 'FAIL', hard, expected, observed });
      } catch (e: any) {
        checks.push({ id, status: 'FAIL', hard, expected, observed: null, detail: String(e?.stack ?? e).split('\n').slice(0, 3).join(' | ') });
      }
    },
  };
  await body(r);
  const out = {
    suite: name, suite_version: version, selftest: true,
    label: 'Fixture-only deterministic suite. No agent run, no benchmark arm, no measured saving. Synthetic identifiers only.',
    node: process.version, verdict: verdict(checks),
    counts: { pass: checks.filter(c => c.status === 'PASS').length, fail: checks.filter(c => c.status === 'FAIL').length, pending: checks.filter(c => c.status === 'PENDING').length },
    checks,
  };
  const body_ = JSON.stringify(out, null, 2) + '\n';
  const dir = process.env.SUITE_RESULTS_DIR ?? join(dirname(fileURLToPath(import.meta.url)), 'results');
  mkdirSync(dir, { recursive: true });
  writeFileSync(join(dir, `${name}.json`), body_);
  writeFileSync(join(dir, `${name}.sha256`), createHash('sha256').update(body_).digest('hex') + '\n');
  for (const c of checks) console.log(`${c.status.padEnd(4)} ${name}/${c.id}${c.detail ? '  ' + c.detail : ''}`);
  console.log(`${name}: ${out.verdict} (${out.counts.pass} pass, ${out.counts.fail} fail)`);
  if (out.counts.fail) process.exitCode = 1;
}
