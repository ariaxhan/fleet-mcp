# Feature Implementation

## Trigger
- task_type: "feature"
- issue_labeled: "feature"
- command: /kernel:ingest feature

## Steps
1. Scout — Map affected areas, count files, determine tier, and define acceptance criteria.
   - agent: agents/scout.md
   - output: Affected files, tier, acceptance criteria, and evaluation commands.
   - skip_if: An up-to-date codebase map already covers the scope.
   - retry: See step 1 in On Failure.
   - on_failure: See step 1 in On Failure.
2. Researcher — Find anti-patterns first, compare 2-3 approaches, and choose the simplest proven solution.
   - agent: agents/researcher.md
   - output: Research findings and chosen approach in _meta/research/.
   - skip_if: The task is familiar and tier 1; still check cached research.
   - retry: See step 2 in On Failure.
   - on_failure: See step 2 in On Failure.
3. Surgeon — Implement within the agreed scope, with tests for the acceptance criteria.
   - agent: agents/surgeon.md
   - output: Minimal implementation diff and passing targeted tests.
   - skip_if: Never.
   - retry: See step 3 in On Failure.
   - on_failure: See step 3 in On Failure.
4. Adversary — Challenge the implementation against acceptance criteria and edge cases.
   - agent: agents/adversary.md
   - output: PASS/FAIL verdict with evidence and actionable feedback.
   - skip_if: Tier is below 3; the executor still verifies evaluations.
   - retry: See step 4 in On Failure.
   - on_failure: See step 4 in On Failure.
5. Validator — Run applicable build, types, lint, tests, security, and diff checks before commit.
   - agent: agents/validator.md
   - output: Verification report with actual check results.
   - skip_if: Never; record checks that are not applicable with reasons.
   - retry: See step 5 in On Failure.
   - on_failure: See step 5 in On Failure.

## On Failure
- Step 1 fails: Narrow the scope and repeat step 1; stop if requirements remain blocked.
- Step 2 fails: Narrow the research question and retry once; stop and report unresolved unknowns.
- Step 3 fails: Diagnose with the debug skill, narrow scope, and retry step 3, at most 3 retries.
- Step 4 fails: Return to step 3 with the verdict evidence, then repeat step 4, at most 3 retries.
- Step 5 fails: Block commit, return implementation failures to step 3, then rerun verification. Stop after 3 retries.

## Execution Rules
- Read AgentDB and cached research at start; record learning and checkpoint at end.
- Tier 1: the executor performs applicable roles directly. Tier 2+: create a bounded contract and run /kernel:tearitapart before Surgeon; delegate implementation to Surgeon.
- Define acceptance criteria and evaluations before implementation. Preserve the task scope.
- In ingest mode, confirm each step with the human. Record skipped steps and their reasons.
- Stop and checkpoint on blockers or exhausted retries. Retries never reset the calling command's overall iteration limit.
