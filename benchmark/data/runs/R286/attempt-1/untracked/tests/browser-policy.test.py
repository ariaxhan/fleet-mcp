"""Browser-free regressions: hook classification and mandatory in-file guards."""
import json
import os
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / '.claude/hooks/block-local-browsers.sh'
GUARD = re.compile(
    r"if \(process\.env\.CI !== 'true'\) \{\s*"
    r"console\.error\('[^']*CI-only[^']*'\);\s*process\.exit\(2\);\s*\}"
)


class BrowserPolicy(unittest.TestCase):
    def hook(self, command, expected):
        result = subprocess.run(['bash', str(HOOK)], input=json.dumps({
            'tool_input': {'command': command}}), text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, (command, result.stderr))
        print(f'HOOK exit={result.returncode}: {command}', flush=True)

    def test_reads_and_quoted_bodies_pass(self):
        for command in [
            'cat tests/e2e/smoke.mjs',
            'sed -n "1,80p" tests/e2e/reader-selection.mjs',
            'rg "playwright|chrome-headless-shell|tests/e2e/smoke.mjs" .',
            "gh issue create --body 'node tests/e2e/smoke.mjs; playwright chrome-headless-shell'",
            "printf '%s' 'node tests/e2e/reader-selection.mjs'",
            'node scripts/report.mjs tests/e2e/smoke.mjs',
            "node -e 'console.log(\"tests/e2e/smoke.mjs\")'",
            'npx eslint tests/e2e/smoke.mjs',
        ]:
            with self.subTest(command=command):
                self.hook(command, 0)

    def test_execution_is_blocked(self):
        for command in [
            'node tests/e2e/smoke.mjs',
            'node tests/e2e/reader-selection.mjs',
            'CI=true node ./tests/e2e/export-roundtrip.mjs',
            'env CI=true /usr/bin/node --trace-warnings tests/e2e/future.mjs',
            'node --require ./setup.cjs tests/e2e/future.mjs',
            'npx --yes node tests/e2e/reader-marking.mjs',
            'npx ./tests/e2e/future.mjs',
            'cat README.md\nnode tests/e2e/future.mjs',
            'node > /tmp/e2e.log tests/e2e/future.mjs',
            'cat README.md && node tests/e2e/keep-on-device.mjs',
            "bash -c 'node tests/e2e/smoke.mjs'",
            '/usr/bin/chromium --headless',
            'chrome-headless-shell --no-sandbox',
            'npx playwright test',
            'webkit',
        ]:
            with self.subTest(command=command):
                self.hook(command, 2)

    def test_every_e2e_has_guard_before_browser_import(self):
        scripts = sorted(p for p in (ROOT / 'tests/e2e').rglob('*')
                         if p.suffix in {'.js', '.mjs', '.cjs', '.ts'})
        self.assertTrue(scripts)
        for script in scripts:
            with self.subTest(script=script.name):
                source = script.read_text()
                guard = GUARD.search(source)
                self.assertIsNotNone(guard, f'{script}: missing CI guard')
                self.assertNotRegex(source, r"import\s+.*?\s+from\s+['\"]playwright['\"]",
                                    'Static imports run before the guard')
                browser_import = source.index("await import('playwright')")
                self.assertLess(guard.end(), browser_import)
                # Run only the literal guard, never import/launch browser code.
                for ci in ['', 'false', '1']:
                    result = subprocess.run(['node', '--input-type=module', '-e', guard.group()],
                                            env={**os.environ, 'CI': ci}, capture_output=True)
                    self.assertEqual(result.returncode, 2)
                print(f'GUARD exit=2 (CI unset/false/1): {script.relative_to(ROOT)}', flush=True)


if __name__ == '__main__':
    unittest.main(verbosity=2)
