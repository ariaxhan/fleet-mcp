# Test assertion failure propagation

Tier: 2. Verdict: PROCEED.

Compared approaches: enable errexit inside each test and capture status separately;
add explicit returns to every assertion; track an assertion-failure side channel.
Choose errexit: one central policy also rejects unexpected command failures.
Capture status in a separate statement to keep test execution unconditional.
Bash 3.2 does honor an explicit set -e within an OR-listed command substitution;
the regression verifies behavior rather than relying on that shell subtlety.
Expected nonzero commands must capture status explicitly before assertions.
Regression success: first/middle/last assertion failures count red, later tests run,
expected nonzero commands remain testable, and teardown still executes.

Quality checks: bounded string inputs; existing public harness interface retained;
no dependencies; expected failures captured locally; no security gates relaxed.
Fixture HOME, vault and AgentDB roots must remain isolated from host state.
SQLite .read filenames need quoting to support this checkout's spaces.

Exposed defects repaired: invalid placement of ! after an environment assignment;
nonexistent vault override fixture; no-match recall grep pipelines; SQLite .read
paths containing spaces. Existing security checksum mismatch remains red.
