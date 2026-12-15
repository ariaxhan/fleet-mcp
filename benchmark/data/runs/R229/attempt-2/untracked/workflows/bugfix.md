# Bug Fix

## Trigger
- task_type: "bug"
- issue_labeled: "bugfix"
- command: /kernel:ingest bugfix

## Steps
1. Scout — Reproduce the reported failure and map the affected code and file scope.
   - agent: agents/scout.md
   - output: Reproduction steps, expected versus actual behavior, affected files, and tier.
   - skip_if: Never; a reported bug needs reproducible evidence.
   - retry: See step 1 in On Failure.
   - on_failure: See step 1 in On Failure.
2. Researcher — Use the debug skill to isolate the root cause; check prior failures and anti-patterns.
   - agent: agents/researcher.md
   - output: Root-cause evidence, proposed minimal fix, and a regression evaluation.
   - skip_if: Never; establish the cause before changing code.
   - retry: See step 2 in On Failure.
   - on_failure: See step 2 in On Failure.
3. Surgeon — Write a regression test that fails for the reported bug, then implement the minimal fix.
   - agent: agents/surgeon.md
   - output: Regression test passing after the fix, plus targeted test results.
   - skip_if: Never.
   - retry: See step 3 in On Failure.
   - on_failure: See step 3 in On Failure.
4. Adversary — Verify the original reproduction and probe related edge cases for regressions.
   - agent: agents/adversary.md
   - output: PASS/FAIL verdict with reproduction and regression evidence.
   - skip_if: Tier is below 3; the executor still verifies the reproduction and tests.
   - retry: See step 4 in On Failure.
   - on_failure: See step 4 in On Failure.
5. Validator — Run applicable build, types, lint, tests, security, and diff checks before commit.
   - agent: agents/validator.md
   - output: Verification report with actual check results.
   - skip_if: Never; record checks that are not applicable with reasons.
   - retry: See step 5 in On Failure.
   - on_failure: See step 5 in On Failure.

## On Failure
- Step 1 fails: Gather missing reproduction details and stop implementation until reproducible.
- Step 2 fails: Narrow the hypothesis and retry once; stop if the cause remains unknown.
- Step 3 fails: Return to step 2 if the hypothesis is disproven; otherwise narrow the fix and retry step 3, at most 3 retries.
- Step 4 fails: Return to step 3 with reproduction evidence, then repeat step 4, at most 3 retries.
- Step 5 fails: Block commit, return implementation failures to step 3, then rerun verification. Stop after 3 retries.

## Execution Rules
- Read AgentDB and cached research at start; record learning and checkpoint at end.
- Tier 1: the executor performs applicable roles directly. Tier 2+: create a bounded contract and run /kernel:tearitapart before Surgeon; delegate implementation to Surgeon.
- Define acceptance criteria and evaluations before implementation. Preserve the task scope.
- In ingest mode, confirm each step with the human. Record skipped steps and their reasons.
- Stop and checkpoint on blockers or exhausted retries. Retries never reset the calling command's overall iteration limit.
