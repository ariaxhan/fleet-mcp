Observed while verifying nexus-office#2002 (production SHA parity is verified separately).

`python3.12 -m unittest discover -s runner/tests` ran 541 tests in 272.093s: one error, three skips. Isolated `python3.12 -m unittest discover -s runner/tests -p test_lane_siblings.py` reproduces the error.

Failure: PreparedSiblingLanding.test_incomplete_attempt_preserves_and_restores_after_main_advances, runner/tests/test_lane_siblings.py:193: restored checkout has no manifest. Immediately preceding diagnostic: trusted exact-commit publication failed; no committer identity configured in canonical checkout or global config; canonical files preserved.

The fixture creates canonical repositories without local committer identity; its `sh` helper sets identity per command only. The production replay path correctly requires canonical/global identity. Repair the fixture to configure a credential-free test identity in its temporary canonical repositories, preserve the production identity refusal, then rerun the isolated module and full runner suite. Do not change owner global git config.

Owner: Nexus Office runner lane. Acceptance: isolated module and full suite pass without relying on host global identity. Source: #2002 required verification command and this attempt's observed terminal output. Logs: /tmp/e2002-current/tests.log and /tmp/e2002-current/siblings-tests.log.

