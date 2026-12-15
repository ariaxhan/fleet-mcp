"""Policy regressions; sends launch text to the hook, never launches browsers."""
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class BrowserPolicy(unittest.TestCase):
    def test_hook(self):
        cases = {
            'cat tests/e2e/smoke.mjs': 0,
            'rg playwright tests/e2e': 0,
            'gh issue create --body "playwright chrome-headless-shell tests/e2e/smoke.mjs"': 0,
            'printf "%s" "node tests/e2e/smoke.mjs"': 0,
            'node tests/units.test.js': 0,
            'node helper.mjs tests/e2e/smoke.mjs': 0,
            "node -e 'tests/e2e/smoke.mjs'": 0,
            'node tests/e2e/reader-selection.mjs': 2,
            'npx node ./tests/e2e/export-roundtrip.mjs': 2,
            'CI=true node --trace-warnings tests/e2e/smoke.mjs': 2,
            'cat README.md && node tests/e2e/living-lab.mjs': 2,
            'bash -c "node tests/e2e/smoke.mjs"': 2,
            'npx playwright test': 2,
            '/opt/browser/chrome-headless-shell --headless': 2,
            'chromium --headless': 2,
            '"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless': 2,
        }
        for command, expected in cases.items():
            with self.subTest(command=command):
                result = subprocess.run(['bash', '.claude/hooks/block-local-browsers.sh'],
                                        input=json.dumps({'tool_input': {'command': command}}),
                                        text=True, capture_output=True, cwd=ROOT)
                print(f'hook exit={result.returncode}: {command}', flush=True)
                self.assertEqual(result.returncode, expected, result.stderr)

    def test_every_e2e_has_guard_before_browser_import(self):
        scripts = sorted((ROOT / 'tests/e2e').rglob('*.mjs'))
        self.assertTrue(scripts)
        for script in scripts:
            with self.subTest(script=script.name):
                source = script.read_text()
                guard = re.search(r"if \(process\.env\.CI !== 'true'\) \{\s*console\.error\([^\n]+\);\s*process\.exit\(2\);\s*\}", source)
                self.assertIsNotNone(guard, f'{script}: missing CI exit-2 guard')
                self.assertNotRegex(source, r"import\s+[^;]+from\s+['\"]playwright['\"]",
                                    'static browser imports run before the guard')
                browser_import = source.index("import('playwright')")
                self.assertLess(guard.end(), browser_import)
                print(f'guard PASS: {script.relative_to(ROOT)}', flush=True)


if __name__ == '__main__':
    unittest.main()
