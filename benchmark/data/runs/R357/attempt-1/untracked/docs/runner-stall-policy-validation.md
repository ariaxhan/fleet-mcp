# Runner stall-policy test repair (#2137)

Owner: Nexus Office chat. Scope: tests only; no runtime/configuration/pin changes.

Policy reviewed before edits: main 0459c156 records SDK 1624858 reducing
inactivity from 20 to 10 minutes. Installed `runner_sdk.loop` defines
`STALL_S = 10 * 60`: unchanged output plus insufficient owned-tree CPU progress
stalls at `>= stall_s`; progress resets the mark. Explicit overrides apply;
the independent 90-minute attempt cap remains.

Coverage:
- Real owned flock wait: default 599/600/601 seconds; explicit 2-second and
  1200-second overrides immediately below, at and above each boundary.
- Recorded publication text, plain and JSONL: stays running at 599 seconds;
  tree killed, reaped, removed and finished as stalled at 600/601 seconds.
  Marks come from the SDK instead of assuming its private tuple shape.
- Descendant-only CPU progress after 601 seconds protects the quiet controller;
  another 599 seconds stays alive, 600 seconds without progress stalls.
- Existing real detached-grandchild and 90-minute hard-cap tests retained.

Validation (2026-12-15):
- Focused descendant/waiting suite: 9 tests, OK (final files).
- `git diff --check`: passed.
- `python3.12 -m unittest discover -s runner/tests`: 573 tests, 6 failures,
  18 errors, 6 skipped.
- `npm test`: same counts. Both full runs included the new descendant test;
  final override expansion and consistent mocked attempt start subsequently
  passed in the focused suite.

Full-suite acceptance remains blocked in this environment:
- Installed SDK 0.3.3 direct_url revision is
  `0feb36018d22565f521409f71f24afabd22f45c2`, rather than requirements pin
  `16248587a1392ab76abf0413071913b87cf34737`.
- Six failures concern existing liveness/recovery/owner/spawn expectations;
  installed SDK reports a two-failure recovery budget where tests expect three.
- Twelve errors are sandbox-denied socket binds; six lack the canonical issue
  validator under the isolated home.
- Isolated HOME avoided the host import's attempt to chmod live runner.log.
  No live service contacted or runtime policy relaxed to force a green suite.

Rerun both required commands with the pinned SDK, canonical validator and
permission to bind fixture loopback sockets before claiming full acceptance.
