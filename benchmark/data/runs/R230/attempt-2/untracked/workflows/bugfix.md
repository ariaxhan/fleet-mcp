# Bugfix

## Trigger
- task_type: bug
- issue_labeled: "bug"
- command: /kernel:ingest (bug report)

## Steps
Run in order after AgentDB read-start. Paths are relative to the plugin root.
Define scope, tier, acceptance criteria, and evals before implementation; create a
contract and run /kernel:tearitapart for tier 2+. Tier 1 executes directly;
tier 2+ delegates to the named agents. Ingest confirms each step with the human.
`retry` is the maximum additional attempts per step across all failure routes.

1. Scout — Locate the failing path and reproduction conditions.
   - agent: agents/scout.md
   - output: Reproduction steps, affected files, and proposed scope/tier.
   - skip_if: A verified reproduction and current affected-area map already exist.
   - retry: 1
2. Researcher — Investigate root cause using skills/debug/SKILL.md.
   - agent: agents/researcher.md
   - output: Evidence-backed cause, known failure patterns, and proposed fix.
   - skip_if: Root cause is already proven and supported by cached research.
   - retry: 1
3. Surgeon — Add a failing regression test, then fix the root cause.
   - agent: agents/surgeon.md
   - output: Regression test passing after the fix, minimal diff, and AgentDB checkpoint.
   - skip_if: Never.
   - retry: 3
4. Adversary — Reproduce the original bug and probe adjacent cases.
   - agent: agents/adversary.md
   - output: Evidence that the regression test fails before the fix and passes after; AgentDB verdict.
   - skip_if: Never.
   - retry: 3
5. Validator — Run pre-commit quality checks and existing regression tests.
   - agent: agents/validator.md
   - output: Build, types, lint, tests, and security results where applicable.
   - skip_if: Never; record unavailable checks explicitly.
   - retry: 3

## On Failure
- Step 1 fails: Narrow reproduction conditions and retry; stop if the bug remains unreproducible.
- Step 2 fails: Revisit reproduction evidence and retry the root-cause investigation.
- Step 3 fails: Recheck the hypothesis and regression test, then retry within scope.
- Step 4 fails: Return to step 3 with reproduction evidence, then rerun steps 4–5.
- Step 5 fails: Return to step 3 with failed checks, then rerun steps 4–5.
- Any retry limit exhausted, scope change required, or blocker: Checkpoint and stop; report to the human.
- On success: Record learnings and run AgentDB write-end before reporting completion.
