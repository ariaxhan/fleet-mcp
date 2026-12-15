## Do what
Repair the existing rendered-capture verification regression (or update its fixture to the intended explicit contract while preserving real product capture requirements).

## Evidence
On unchanged nexus-office base 7ab09a93, `python3.12 -m unittest discover -s runner/tests` ran 549 tests in 224.325s, failed one, skipped six. Failure: runner/tests/test_runner.py:175, RunnerTest.test_missing_capture_is_tool_failure_but_live_failure_is_work_failure: AssertionError VerificationToolError not raised. Result has commit abc, live_url https://example.com/, evidence [], check_main mocked true and check_live mocked (True, False, ""). The test expects VerificationToolError containing no rendered capture.

## Done when
Reproduce in isolation; determine whether the SDK verifier regressed or the test lost required task metadata. Preserve missing-rendered-capture tool-failure vs live-page work-failure semantics. Run the isolated test and the full runner suite successfully. No production or live ledger mutations. Discovered during #2054 verification; documentation-only changes did not touch verifier or tests.

