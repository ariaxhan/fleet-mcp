#!/usr/bin/env python3
"""Oracle for nexus-office#2066: the missing-rendered-capture test must be hermetic (stdlib, offline).

The regression: the test calls the SDK verifier with the default host capture, which runs
scripts/capture-url.mjs from the cwd; on a host where that capture works the 'no rendered capture'
tool failure never fires. The oracle simulates exactly such a host (a fake `node` on PATH that
produces a PNG) and runs the isolated test, then checks the test still pins the semantics."""
import os, re, stat, subprocess, sys, tempfile
from pathlib import Path

TEST = 'runner/tests/test_runner.py'
NAME = 'test_missing_capture_is_tool_failure_but_live_failure_is_work_failure'
fails = []

src = Path(TEST).read_text() if Path(TEST).is_file() else ''
if not src:
    print('FAIL: missing ' + TEST); sys.exit(1)
m = re.search(r'def ' + NAME + r'\(self\):(.*?)(?=\n    def |\Z)', src, re.S)
if not m:
    print('FAIL: test ' + NAME + ' removed'); sys.exit(1)
body = m.group(1)
# the real contracts must still be asserted, not deleted
if not re.search(r'assertRaisesRegex\(\s*loop\.VerificationToolError\s*,\s*[\'"]no rendered capture', body):
    fails.append('test no longer asserts VerificationToolError for a missing rendered capture')
if 'site is down' not in body or 'verification-tool' not in body:
    fails.append('test no longer pins live failure = work failure / tool-failure outcome')
if 'self.skipTest' in body or '@unittest.skip' in src.split('def ' + NAME)[0][-200:]:
    fails.append('test was skipped instead of repaired')

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    fake = d / 'bin'; fake.mkdir()
    node = fake / 'node'
    node.write_text('#!/bin/sh\n# fake host capture: honour --out and print a PNG path\n'
                    'out=""; while [ $# -gt 0 ]; do [ "$1" = "--out" ] && out="$2"; shift; done\n'
                    'mkdir -p "$out"; printf PNG > "$out/fake-capture.png"; echo "$out/fake-capture.png"\n')
    node.chmod(node.stat().st_mode | stat.S_IEXEC)
    home = d / 'home'; home.mkdir()
    env = dict(os.environ, PATH=str(fake) + os.pathsep + os.environ.get('PATH', ''), HOME=str(home),
               XDG_DATA_HOME=str(home / 'data'), XDG_STATE_HOME=str(home / 'state'),
               XDG_CONFIG_HOME=str(home / 'cfg'))
    env.pop('RUNNER_CAPTURE_SCRIPT', None)
    r = subprocess.run([sys.executable, '-m', 'unittest', 'runner.tests.test_runner.RunnerTest.' + NAME],
                       env=env, capture_output=True, text=True, timeout=50)
    if r.returncode != 0:
        fails.append('isolated test fails on a host with a working capture:\n' + (r.stdout + r.stderr)[-500:])

if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
