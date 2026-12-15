"""Delete each expected field from a real multi-assert test's command output."""
import pathlib
import subprocess
import unittest


class RunnerTests(unittest.TestCase):
    def test_each_assertion_can_fail_the_test(self):
        runner = pathlib.Path(__file__).with_name("run-tests.sh")
        definitions = runner.read_text().rsplit('main "$@"', 1)[0]
        script = definitions + r'''
agentdb() { [ "$1" = init ] || printf '%s\n' "$fixture"; }
fixture='Size: Counts:'
run_test first test_agentdb_status_healthy
fixture='DB: Counts:'
run_test middle test_agentdb_status_healthy
fixture='DB: Size:'
run_test last test_agentdb_status_healthy
fixture='DB: Size: Counts:'
run_test passing test_agentdb_status_healthy
[ "$FAIL_COUNT" -eq 3 ] && [ "$PASS_COUNT" -eq 1 ]
'''
        result = subprocess.run(
            ["bash", "-c", script, str(runner)],
            text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.count("FAIL:"), 3, result.stdout)
        for name in ("first", "middle", "last"):
            self.assertIn(f"{name}... FAIL", result.stdout)
        self.assertIn("passing... PASS", result.stdout)


if __name__ == "__main__":
    unittest.main()
