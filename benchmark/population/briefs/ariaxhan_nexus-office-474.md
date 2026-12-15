**Defect:** `tests/test_serve.py` — `ChatTest.test_sphinx_block_is_applied_as_an_unblock_and_shown_on_the_roster` is timing-sensitive and fails on slower/shared CI runners while passing on the Studio.

**Evidence (2026-10-20, PR #473's pr-validation gate):**
- Run 39384536119 attempt 1 (macos-14): FAILED — IndexError at tests/test_serve.py:1831, `d = self.applied[0]` — the list was empty. The test's `decided()` wait (on the bot's `decided` flag) returned, but the monkeypatched `apply_decision` had not yet appended.
- Attempt 2 (re-run, same commit): the same test PASSED (the run failed later on an unrelated import defect).
- On the Studio: the single test and the full 167-test module pass repeatedly, under both local time and TZ=UTC.

**Read:** the decision's apply step completes asynchronously after the `decided` flag becomes visible; the test indexes `self.applied` without waiting for it. Fast hardware masks the race; a loaded runner loses it.

**Fix shape:** in the test, wait on the applied list with the existing `until` helper (as `decided()` does for the flag) before indexing `self.applied[0]`. Same pattern is worth checking in the sibling `_BotDecisions` tests.

**Owner:** Nexus Office chat (door test suite). **Completion surface:** the pr-validation check on PR #473 (or a successor PR) green across repeated runs, with the test unchanged in what it asserts.
