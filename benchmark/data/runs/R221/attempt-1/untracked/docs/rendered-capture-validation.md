# Rendered capture fixture validation

- Scope: regression found during #2054 verification; test fixture only.
- Contract: product page work requires a fresh rendered PNG. Missing/stale capture is a verification-tool failure; an unreachable page is a work failure. Tooling/docs source-only verification remains unchanged.
- Fixture: supply product UI task title/repo to direct verification and runner harvest; disable optional host capture with `RUNNER_CAPTURE_SCRIPT=/nonexistent/capture-url.mjs`. Check fresh PNG acceptance and stale PNG rejection.
- Reproduction: unchanged test raises `AssertionError: VerificationToolError not raised` when the installed SDK's host capture successfully supplies a PNG. A disposable capture script reproduced this without network access. The original reported environment's SDK is unknown; missing task metadata alone was not reproduced locally.
- SDK difference: repository pins `7ef7fed3c07fe0936fd2b38a1276caae4494a61d`; installed SDK is `41e9d1436d5cc0a66749668a3d28d91a31654ce3`, which adds automatic host capture. Both pass the corrected isolated test. Production verifier and dependency pins are unchanged.
- Validation: `python3.12 -m unittest discover -s runner/tests -p test_runner.py -k test_missing_capture_is_tool_failure_but_live_failure_is_work_failure` passes on both SDKs; `git diff --check` passes.
- Full-suite acceptance remains blocked here: plain discovery ran 262 tests, with 30 failures, 57 errors, 3 skips. Sandbox denies live-log chmod, loopback socket binding and some process operations; import failures prevent complete discovery. A disposable-runtime run with the pinned SDK completed all 549 tests in 228.838s: 9 failures, 17 errors, 6 skips, including an unrelated Tim/Caleb ownership expectation mismatch. The capture regression passed. Logs: `/private/tmp/r221-full.log`, `/private/tmp/r221-suite.log`. Do not treat these runs as a full-suite pass.
- No deployment, production ledger writes or live service restart performed.
