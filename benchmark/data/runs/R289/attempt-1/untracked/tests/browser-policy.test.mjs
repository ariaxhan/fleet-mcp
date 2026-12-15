import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import vm from 'node:vm';

const cases = [
  [0, 'cat tests/e2e/smoke.mjs'],
  [0, "rg 'playwright|chrome-headless-shell|tests/e2e/smoke.mjs' .claude/hooks"],
  [0, `gh issue create --body 'Use node tests/e2e/smoke.mjs and playwright or chrome-headless-shell'`],
  [0, 'node scripts/report.mjs tests/e2e/smoke.mjs'],
  [0, 'npx cat tests/e2e/smoke.mjs'],
  [0, `printf '%s' 'node tests/e2e/reader-selection.mjs'`],
  [2, 'node tests/e2e/smoke.mjs'],
  [2, 'node --trace-warnings ./tests/e2e/reader-selection.mjs'],
  [2, 'CI=true npx --yes node tests/e2e/export-roundtrip.mjs'],
  [2, 'cat README.md && node tests/e2e/living-lab.mjs'],
  [2, `bash -c 'node tests/e2e/keep-on-device.mjs'`],
  [2, '/opt/browser/chrome-headless-shell --headless'],
  [2, 'chromium --headless'],
  [2, 'npx playwright test'],
];
for (const [expected, command] of cases) {
  const result = spawnSync('bash', ['.claude/hooks/block-local-browsers.sh'], {
    input: JSON.stringify({ tool_input: { command } }), encoding: 'utf8',
  });
  assert.equal(result.status, expected, `${command}\n${result.stderr}`);
  console.log(`PASS hook exit ${result.status}: ${command}`);
}

for (const name of readdirSync('tests/e2e', { recursive: true }).filter(n => /\.(mjs|cjs|js|ts)$/.test(n))) {
  const source = readFileSync(`tests/e2e/${name}`, 'utf8');
  const guard = source.match(/if \(process\.env\.CI !== 'true'\) \{\s*console\.error\([^\n]+\);\s*process\.exit\(2\);\s*\}/);
  assert.ok(guard, `${name}: missing in-file CI guard`);
  const browserImport = source.search(/(?:from\s*|import\s*\()\s*['"]playwright/);
  assert.ok(browserImport > guard.index, `${name}: browser import precedes guard`);
  assert.ok(!/import\s+.*from\s*['"]playwright/.test(source), `${name}: static browser import executes before guard`);
  for (const CI of [undefined, '', 'false', '1']) {
    const exit = {};
    assert.throws(() => vm.runInNewContext(guard[0], {
      process: { env: { CI }, exit(code) { assert.equal(code, 2); throw exit; } },
      console: { error() {} },
    }), e => e === exit);
  }
  vm.runInNewContext(guard[0], { process: { env: { CI: 'true' } } });
  console.log(`PASS in-file guard before browser import: ${name}`);
}
