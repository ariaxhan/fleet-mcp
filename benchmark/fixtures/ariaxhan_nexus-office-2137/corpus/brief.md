Owner: Nexus Office chat

### Do what
Reconcile nexus-office runner tests with the installed runner-sdk 10-minute stall policy, preserving bounded recovery and protection for productive owned work. Review the intended policy before changing expectations; do not increase the runtime timeout merely to pass old tests.

### Evidence
During #2136 attempt 2357-1797166226, unmodified main 0459c156 running `python3.12 -m unittest discover -s runner/tests` exited 1: 572 tests, three failures, six skipped.
- test_descendant_activity.DescendantActivity.test_real_owned_flock_wait_gets_bounded_default_and_explicit_override: mock times [100,1290,1301] assert no stall under twenty minutes; SDK now has ten-minute default.
- test_waiting.Waiting.test_recorded_owned_publication_wait_is_not_killed: both jsonl=False and True expect no kill after mark time.time()-600; already at the new ten-minute threshold.
Main 0459c156 explicitly records SDK 1624858 stall 20m -> 10m.

### Done when
Boundary assertions cover the intended ten-minute default, explicit override, and productive descendant behavior; `python3.12 -m unittest discover -s runner/tests` and `npm test` pass without weakening runtime recovery.

### Who can do it
Nexus Office chat, runner test repair lane.

### Needs GUI session
no

