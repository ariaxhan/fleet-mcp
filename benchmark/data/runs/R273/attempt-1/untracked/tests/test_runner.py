"""Exercise the real shell harness with failing assertions followed by success."""
import os
from pathlib import Path
import subprocess
import unittest

RUNNER = Path(__file__).with_name("run-tests.sh")
FRAMEWORK = RUNNER.read_text().split("# === AgentDB Tests ===", 1)[0]


class RunnerTests(unittest.TestCase):
    def test_assertions_stop_test_and_runner_continues(self):
        script = FRAMEWORK + r'''
first() { assert_equals expected wrong; echo UNREACHABLE; }
middle() { assert_equals ok ok; assert_contains haystack absent; echo UNREACHABLE; }
last() { assert_equals ok ok; assert_file_exists "$TEST_DIR/absent"; }
exit_status() { assert_exit_code 0 2; echo UNREACHABLE; }
passing() { assert_equals ok ok; }
expected_failure() {
  local ec=0
  bash -c 'exit 2' || ec=$?
  assert_exit_code 2 "$ec"
  assert_equals ok ok
}
run_test first first
run_test middle middle
run_test last last
run_test exit_status exit_status
run_test passing passing
run_test expected_failure expected_failure
[ "$FAIL_COUNT" -eq 4 ] && [ "$PASS_COUNT" -eq 2 ]
'''
        result = subprocess.run(
            ["bash", "-c", script, str(RUNNER.resolve())],
            capture_output=True, text=True, env={**os.environ, "TMPDIR": "/tmp"},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("FAIL:"), 4, result.stdout)
        self.assertEqual(result.stdout.count("... FAIL"), 4, result.stdout)
        self.assertEqual(result.stdout.count("... PASS"), 2, result.stdout)
        self.assertNotIn("UNREACHABLE", result.stdout)


if __name__ == "__main__":
    unittest.main()
