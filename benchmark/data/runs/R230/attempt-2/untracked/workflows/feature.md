# Feature Implementation

## Trigger
- task_type: feature
- issue_labeled: "feature"
- command: /kernel:ingest (feature request)

## Steps
Run in order after AgentDB read-start. Paths are relative to the plugin root.
Define scope, tier, acceptance criteria, and evals before implementation; create a
contract and run /kernel:tearitapart for tier 2+. Tier 1 executes directly;
tier 2+ delegates to the named agents. Ingest confirms each step with the human.
`retry` is the maximum additional attempts per step across all failure routes.

1. Scout — Map affected areas and identify dependencies.
   - agent: agents/scout.md
   - output: Affected files, risk areas, and proposed scope/tier.
   - skip_if: A current codebase map already covers the affected areas.
   - retry: 1
2. Researcher — Find anti-patterns and compare proven approaches.
   - agent: agents/researcher.md
   - output: Research evidence and the simplest approach meeting acceptance criteria.
   - skip_if: Familiar tier 1 task with sufficient cached research.
   - retry: 1
3. Surgeon — Implement the scoped feature and relevant tests.
   - agent: agents/surgeon.md
   - output: Minimal diff, passing evals, and an AgentDB checkpoint.
   - skip_if: Never.
   - retry: 3
4. Adversary — Verify acceptance criteria and edge cases.
   - agent: agents/adversary.md
   - output: Evidence-backed pass/fail verdict in AgentDB.
   - skip_if: Never.
   - retry: 3
5. Validator — Run pre-commit quality checks.
   - agent: agents/validator.md
   - output: Build, types, lint, tests, and security results where applicable.
   - skip_if: Never; record unavailable checks explicitly.
   - retry: 3

## On Failure
- Step 1 or 2 fails: Narrow the discovery question and retry that step.
- Step 3 fails: Diagnose the failure, narrow scope within the contract, and retry.
- Step 4 fails: Return to step 3 with verdict evidence, then rerun steps 4–5.
- Step 5 fails: Return to step 3 with failed checks, then rerun steps 4–5.
- Any retry limit exhausted, scope change required, or blocker: Checkpoint and stop; report to the human.
- On success: Record learnings and run AgentDB write-end before reporting completion.
