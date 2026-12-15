"""Browser-free hook regressions and mandatory in-file e2e guard lint."""
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / '.claude/hooks/block-local-browsers.sh'
GUARD = re.compile(
    r"if \(process\.env\.CI !== 'true'\) \{\s*"
    r"console\.error\('[^'\n]*CI-only[^'\n]*'\);\s*process\.exit\(2\);\s*\}"
)


class BrowserPolicy(unittest.TestCase):
    def test_hook_execution_shapes(self):
        cases = {
            'cat tests/e2e/smoke.mjs': 0,
            "rg 'playwright|chrome-headless-shell|tests/e2e/smoke.mjs' tests": 0,
            "gh issue create --body 'node tests/e2e/smoke.mjs; playwright; chrome-headless-shell'": 0,
            "printf '%s' 'node tests/e2e/reader-selection.mjs'": 0,
            'node tools/report.mjs tests/e2e/smoke.mjs': 0,
            'node --check tests/e2e/smoke.mjs': 0,
            'node tests/e2e/reader-selection.mjs': 2,
            'CI=true PW_BROWSER=webkit node ./tests/e2e/pdf-fallback.mjs': 2,
            '/usr/bin/node /repo/tests/e2e/future-script.mjs': 2,
            'node --no-warnings tests/e2e/smoke.mjs': 2,
            'node --import ./setup.mjs tests/e2e/smoke.mjs': 2,
            'npx --yes node tests/e2e/export-roundtrip.mjs': 2,
            'npx tests/e2e/future-script.mjs': 2,
            'npx tests/e2e/future-script.mjs --project webkit': 2,
            "gh issue create --body 'playwright\nnode tests/e2e/smoke.mjs'": 0,
            'npx --package node node tests/e2e/smoke.mjs': 2,
            'cat README.md && node tests/e2e/smoke.mjs': 2,
            'cat README.md\nnode tests/e2e/smoke.mjs': 2,
            'env CI=true node tests/e2e/smoke.mjs': 2,
            "bash -c 'node tests/e2e/smoke.mjs'": 2,
            'npx playwright test': 2,
            '/Applications/Chromium.app/Contents/MacOS/Chromium --headless': 2,
            'chrome-headless-shell --no-sandbox': 2,
            'webkit': 2,
        }
        for command, expected in cases.items():
            with self.subTest(command=command):
                result = subprocess.run(['bash', str(HOOK)], input=json.dumps({
                    'tool_input': {'command': command}}), text=True, capture_output=True)
                print(f'hook exit={result.returncode} expected={expected}: {command!r}', flush=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                if expected == 2:
                    self.assertIn('BLOCKED:', result.stderr)

    def test_every_e2e_has_early_guard(self):
        scripts = sorted(p for p in (ROOT / 'tests/e2e').rglob('*')
                         if p.suffix in {'.js', '.mjs', '.cjs', '.ts'})
        self.assertTrue(scripts)
        for script in scripts:
            with self.subTest(script=script.name):
                source = script.read_text()
                # Strip comments; guard must precede all executable code/imports.
                code = re.sub(r'/\*.*?\*/|//[^\n]*', '', source, flags=re.S).lstrip()
                match = GUARD.match(code)
                self.assertIsNotNone(match, f'{script}: missing early not-CI exit-2 guard')
                self.assertNotRegex(source, r"\bimport\s+[^;]*\bfrom\s*['\"]playwright['\"]")
                print(f'guard PASS: {script.relative_to(ROOT)}', flush=True)


if __name__ == '__main__':
    unittest.main()
