"""Browser policy regressions. Hook payloads are classified, never executed."""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / '.claude/hooks/block-local-browsers.sh'


def hook(command, expected):
    result = subprocess.run(['bash', str(HOOK)], input=json.dumps(
        {'tool_input': {'command': command}}), text=True, capture_output=True)
    assert result.returncode == expected, (command, result.returncode, result.stderr)
    print(f'PASS hook exit={result.returncode}: {command}')
    if result.stderr:
        print(result.stderr.strip())


for command in [
    'cat tests/e2e/smoke.mjs',
    'rg playwright tests/e2e/',
    "gh issue create --body 'playwright chrome-headless-shell tests/e2e/smoke.mjs'",
    "printf '%s' 'node tests/e2e/reader-selection.mjs'",
    'node scripts/report.mjs tests/e2e/smoke.mjs',
]:
    hook(command, 0)
for command in [
    'node tests/e2e/smoke.mjs',
    'node tests/e2e/reader-selection.mjs',
    'npx --no-install node ./tests/e2e/export-roundtrip.mjs',
    'CI=true /usr/bin/node --trace-warnings tests/e2e/new-journey.mjs',
    'cat README.md && node tests/e2e/living-lab.mjs',
    'echo ready\nnode tests/e2e/pdf-fallback.mjs',
    "bash -c 'node tests/e2e/smoke.mjs'",
    '/opt/browser/chrome-headless-shell --headless',
    'env DISPLAY=:0 chromium',
    'npx playwright test',
]:
    hook(command, 2)

# Exact executable prefix: deleting, weakening, or moving a guard fails the lint.
# Execute only this checked prefix: a failed regression can never launch a browser.
files = sorted((ROOT / 'tests/e2e').rglob('*.mjs'))
assert files
for path in files:
    source = path.read_text()
    prefix, rest = source.split('\n}\n', 1)
    assert prefix.startswith("if (process.env.CI !== 'true') {\n"), path
    assert len(prefix.splitlines()) == 3, path
    assert prefix.splitlines()[1].strip().startswith("console.error('BLOCKED:"), path
    assert 'CI-only' in prefix, path
    assert prefix.splitlines()[2].strip() == 'process.exit(2);', path
    result = subprocess.run(['node', '--input-type=module', '-e', prefix + '\n}\n'],
                            env={'PATH': __import__('os').environ['PATH']},
                            text=True, capture_output=True)
    assert result.returncode == 2 and 'BLOCKED:' in result.stderr, path
    print(f'PASS guard exit=2: {path.relative_to(ROOT)}')
print(f'PASS browser policy: 15 hook cases; {len(files)} in-file guards')
