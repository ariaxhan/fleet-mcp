# Behavior-Preserving Refactor

## Trigger
- task_type: "refactor"
- issue_labeled: "refactor"
- command: /kernel:ingest refactor

## Steps
1. Scout — Map affected code, callers, public interfaces, and file scope; establish a green test baseline.
   - agent: agents/scout.md
   - output: Affected files, tier, behavioral invariants, and baseline test evidence.
   - skip_if: Never; behavior preservation requires a baseline.
   - retry: See step 1 in On Failure.
   - on_failure: See step 1 in On Failure.
2. Researcher — Compare 2-3 behavior-preserving approaches and identify coupling and refactoring anti-patterns.
   - agent: agents/researcher.md
   - output: Chosen approach, risks, and verification plan; load skills/refactor/SKILL.md.
   - skip_if: The task is familiar and tier 1; still check cached research.
   - retry: See step 2 in On Failure.
   - on_failure: See step 2 in On Failure.
3. Surgeon — Refactor in small steps while preserving interfaces and behavior; run tests after each step.
   - agent: agents/surgeon.md
   - output: Minimal refactor diff and green tests against the baseline.
   - skip_if: Never.
   - retry: See step 3 in On Failure.
   - on_failure: See step 3 in On Failure.
4. Adversary — Check behavior and interface compatibility against the baseline, including affected callers.
   - agent: agents/adversary.md
   - output: PASS/FAIL verdict with compatibility and regression evidence.
   - skip_if: Tier is below 3; the executor still verifies behavioral invariants.
   - retry: See step 4 in On Failure.
   - on_failure: See step 4 in On Failure.
5. Validator — Run applicable build, types, lint, tests, security, and diff checks before commit.
   - agent: agents/validator.md
   - output: Verification report with actual check results.
   - skip_if: Never; record checks that are not applicable with reasons.
   - retry: See step 5 in On Failure.
   - on_failure: See step 5 in On Failure.

## On Failure
- Step 1 fails: Stop and report baseline failures before refactoring; handle fixes as a separate bugfix task.
- Step 2 fails: Reduce the transformation scope and retry once; stop if a safe approach is unresolved.
- Step 3 fails: Restore the last working task checkpoint without discarding unrelated changes, reduce the transformation, and retry step 3, at most 3 retries.
- Step 4 fails: Return to step 3 with the behavioral difference, then repeat step 4, at most 3 retries.
- Step 5 fails: Block commit, return implementation failures to step 3, then rerun verification. Stop after 3 retries.

## Execution Rules
- Read AgentDB and cached research at start; record learning and checkpoint at end.
- Tier 1: the executor performs applicable roles directly. Tier 2+: create a bounded contract and run /kernel:tearitapart before Surgeon; delegate implementation to Surgeon.
- Define acceptance criteria and evaluations before implementation. Preserve the task scope.
- In ingest mode, confirm each step with the human. Record skipped steps and their reasons.
- Stop and checkpoint on blockers or exhausted retries. Retries never reset the calling command's overall iteration limit.
