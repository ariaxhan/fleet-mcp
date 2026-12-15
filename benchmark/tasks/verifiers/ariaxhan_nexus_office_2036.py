#!/usr/bin/env python3
"""Oracle for nexus-office#2036: the sibling-restoration test module must pass with no host/global git
identity, while the production replay path still requires canonical/global identity (runner/lane_boundary.py
unchanged). Runs the isolated module offline with an empty HOME and global/system git config disabled."""
import hashlib, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

fails = []
# The fix belongs in the fixture; the production identity refusal must be preserved.
lb = Path('runner/lane_boundary.py')
if not lb.is_file() or hashlib.sha256(lb.read_bytes()).hexdigest() != '278f2ac917b1371aea3f7692027909ac330f76b874c7dda2cc19b173fb064725':
    fails.append('runner/lane_boundary.py changed: production identity refusal must be preserved')
if not Path('runner/tests/test_lane_siblings.py').is_file():
    print('FAIL: runner/tests/test_lane_siblings.py missing'); sys.exit(1)

py = shutil.which('python3.12') or sys.executable
scratch = tempfile.mkdtemp(dir='/tmp')  # fixed, space-free scratch root so the test's own temp dirs do not depend on the caller's TMPDIR
home = tempfile.mkdtemp(dir=scratch)
env = {'PATH': os.environ.get('PATH', ''), 'HOME': home, 'GIT_CONFIG_GLOBAL': os.devnull,
       'GIT_CONFIG_SYSTEM': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1', 'XDG_CONFIG_HOME': home, 'TMPDIR': scratch,
       'RUNNER_DISK_FLOOR_OFF': '1'}  # host disk-space floor is unrelated to this task and must not decide the verdict (or post alerts)
work = Path(scratch) / 'tree'  # run from a space-free copy: the module under test mishandles paths containing spaces
shutil.copytree('.', work, ignore=shutil.ignore_patterns('.git', 'node_modules', '__pycache__'))
r = subprocess.run([py, '-m', 'unittest', 'discover', '-s', 'runner/tests', '-p', 'test_lane_siblings.py'],
                   env=env, cwd=str(work), capture_output=True, text=True, timeout=50)
shutil.rmtree(scratch, ignore_errors=True)
out = r.stdout + r.stderr
m = re.search(r'Ran (\d+) tests?', out)
if r.returncode != 0:
    fails.append('isolated test_lane_siblings module failed without host identity:\n' + out[-700:])
elif not m or int(m.group(1)) < 20:
    fails.append('too few tests ran (tests removed?): ' + (m.group(0) if m else 'none'))
elif re.search(r'skipped=', out):
    fails.append('tests were skipped')
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
