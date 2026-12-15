"""Policy regressions: only the hook runs launch-shaped strings; no browser starts."""
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / '.claude/hooks/block-local-browsers.sh'


class BrowserPolicy(unittest.TestCase):
    def hook(self, command, expected):
        result = subprocess.run(['bash', str(HOOK)], input=json.dumps({'tool_input': {'command': command}}), text=True, capture_output=True)
        self.assertEqual(result.returncode, expected, (command, result.stderr))
        print(f'hook exit={result.returncode}: {command}', flush=True)

    def test_reads_and_quoted_bodies(self):
        for command in [
            'cat tests/e2e/smoke.mjs',
            "rg 'playwright|chrome-headless-shell|tests/e2e/smoke.mjs' tests",
            "gh issue create --body 'node tests/e2e/smoke.mjs; npx playwright test'",
            "printf '%s' 'chrome-headless-shell'",
            "gh issue create --body 'Evidence:\nnode tests/e2e/smoke.mjs'",
        ]:
            with self.subTest(command=command):
                self.hook(command, 0)

    def test_launch_shapes(self):
        for command in [
            'node tests/e2e/export-roundtrip.mjs',
            'node ./tests/e2e/reader-selection.mjs',
            'CI=true /usr/bin/node --trace-warnings tests/e2e/keep-on-device.mjs',
            'npx --yes node tests/e2e/living-lab.mjs',
            'cat README.md && node tests/e2e/smoke.mjs',
            'echo ready\nnode tests/e2e/smoke.mjs',
            "bash -c 'node tests/e2e/smoke.mjs'",
            '/opt/chrome/chrome-headless-shell --headless',
            'chromium --headless',
            'npx playwright test',
        ]:
            with self.subTest(command=command):
                self.hook(command, 2)

    def test_every_e2e_has_guard_before_browser_import(self):
        scripts = sorted((ROOT / 'tests/e2e').rglob('*.mjs'))
        self.assertTrue(scripts)
        for script in scripts:
            with self.subTest(script=script.name):
                source = script.read_text()
                guard = re.search(r"if \(process\.env\.CI !== 'true'\) \{\s*console\.error\([^\n]+\);\s*process\.exit\(2\);\s*\}", source)
                self.assertIsNotNone(guard, f'{script}: missing CI guard')
                self.assertNotRegex(source, r"(?m)^import .*from ['\"]playwright['\"]", 'static imports execute before guards')
                # Before the guard: comments and Node built-ins only. This ensures
                # the guard check itself cannot accidentally launch a browser.
                prefix = source[:guard.start()]
                prefix = re.sub(r'/\*.*?\*/|//[^\n]*', '', prefix, flags=re.S)
                prefix = re.sub(r"import [^;]+ from 'node:[^']+';", '', prefix)
                self.assertEqual(prefix.strip(), '', f'{script}: code before guard')
                self.assertLess(guard.end(), source.index("await import('playwright')"))
                print(f'guard verified: {script.relative_to(ROOT)}', flush=True)


if __name__ == '__main__':
    unittest.main()
