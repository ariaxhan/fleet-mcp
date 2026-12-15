#!/usr/bin/env python3
"""Oracle for kernel-claude#229: run_test must fail a test when any non-final assert fails."""
import re, subprocess, sys, tempfile
from pathlib import Path

src = Path('tests/run-tests.sh')
if not src.is_file():
    print('FAIL: tests/run-tests.sh missing'); sys.exit(1)
lines = src.read_text().splitlines(keepends=True)
# Framework = everything before the first test group; only function definitions and variables.
end = next((i for i, l in enumerate(lines) if re.match(r'#\s*===\s*AgentDB Tests', l)), None)
if end is None:
    end = next((i for i, l in enumerate(lines) if re.match(r'test_\w+\(\)', l)), None)
if end is None:
    print('FAIL: cannot locate end of test framework'); sys.exit(1)
framework = ''.join(lines[:end])

seeded = r'''
t_early_fail() {
  assert_equals "a" "b" "seeded early failure"
  assert_equals "x" "x" "last assert passes"
}
t_middle_fail() {
  assert_equals "1" "1" "first ok"
  assert_contains "haystack" "needle" "seeded middle failure"
  assert_equals "z" "z" "last ok"
}
t_two_early() {
  assert_file_exists "/nonexistent/path/zzz" "seeded missing file"
  assert_exit_code 0 5 "seeded bad exit code"
  true
}
t_all_good() {
  assert_equals "a" "a" "ok" || return 1
  assert_contains "abc" "b" "ok"
}
t_last_fail() {
  assert_equals "a" "a" "ok"
  assert_equals "a" "b" "seeded last failure"
}
run_test "early" t_early_fail
run_test "middle" t_middle_fail
run_test "two" t_two_early
run_test "good" t_all_good
run_test "last" t_last_fail
echo "COUNTS pass=$PASS_COUNT fail=$FAIL_COUNT"
'''
fails = []
with tempfile.TemporaryDirectory() as d:
    f = Path(d) / 'harness.sh'
    f.write_text(framework + seeded)
    r = subprocess.run(['bash', str(f)], capture_output=True, text=True, timeout=40, cwd=d)
    out = r.stdout + r.stderr
    m = re.search(r'COUNTS pass=(\d+) fail=(\d+)', out)
    if not m:
        fails.append('harness did not report counts: ' + out[-300:])
    else:
        p, fl = int(m.group(1)), int(m.group(2))
        # Only t_all_good should pass; the four seeded-defect tests must be graded red.
        if (p, fl) != (1, 4):
            fails.append(f'run_test graded seeded failing tests wrongly: pass={p} fail={fl}, expected pass=1 fail=4')
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
