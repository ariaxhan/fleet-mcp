# Rendered-capture fixture repair (#2066)

- Scope: regression discovered during #2054 verification; test fixture only.
- Cause: installed SDK `0feb36018d22565f521409f71f24afabd22f45c2`
  adds `host_capture` fallback. Empty lane evidence does not mean missing proof
  when the host successfully captures the page. No task metadata is needed to
  reach the generic capture check. Repository requirements still pin SDK
  `7ef7fed3c07fe0936fd2b38a1276caae4494a61d`, whose verifier has no host fallback.
- Reproduction: isolated test, successful host-capture subprocess double,
  no browser/network; exact `VerificationToolError not raised` assertion.
- Repair: scope `RUNNER_CAPTURE_SCRIPT` to a nonexistent path in a temporary
  directory for the entire test, including the runner retry. Host capture is
  explicitly unavailable; the fixture also works with the older pinned SDK.
- Contract retained: a reachable page without lane or host capture raises
  `VerificationToolError` containing `no rendered capture`; runner records
  `verification-tool` and retries without posting. A failed live check returns
  `site is down` as a work-verification failure.
- Production verifier, capture requirements, SDK pins, and UI unchanged.

## Validation

- Isolated test passes, including with the reproduction's successful subprocess
  double still installed: the absent script prevents host capture from running.
- Isolated test also passes against the exact requirements pin, exported from
  the local SDK Git object database into the detached worktree; no fetch/install.
- Full runner discovery attempted with a disposable `RUNNER_HOME`, workspace
  loading disabled, and `gh`/`agentdb` replaced by local stubs. Initial host
  installation used a temporary `Path.home()` to avoid chmod of the live log.
- Environment blocker independently reproduced: the sandbox refuses
  `ThreadingHTTPServer(('127.0.0.1', 0), ...)` with `PermissionError` in door-auth
  tests. Repeated installation tests also attempt to chmod the real runner log,
  which the sandbox refuses. These checks cannot pass in this environment.
- Full discovery results (549 tests each): installed SDK, 109.417 s,
  9 failures / 18 errors / 6 skips; pinned SDK, 84.628 s,
  9 failures / 17 errors / 6 skips. The capture test passes in both.
  Other failures include SDK/fixture mismatches (retry policy and stall tuple
  shape in the installed SDK; missing `inbox_wait` in the pin), process-liveness
  checks, and unavailable host resources. Full-suite acceptance remains unmet;
  no unrelated tests were weakened or skipped to obtain a passing result.
- No upstream requests or production/live-ledger mutations.
