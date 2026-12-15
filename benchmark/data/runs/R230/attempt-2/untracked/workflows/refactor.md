# Refactor

## Trigger
- task_type: refactor
- issue_labeled: "refactor"
- command: /kernel:ingest (refactor request)

## Steps
Run in order after AgentDB read-start. Paths are relative to the plugin root.
Define scope, tier, acceptance criteria, and evals before implementation; create a
contract and run /kernel:tearitapart for tier 2+. Tier 1 executes directly;
tier 2+ delegates to the named agents. Ingest confirms each step with the human.
`retry` is the maximum additional attempts per step across all failure routes.

1. Scout — Map callers, interfaces, and behavior that must remain stable.
   - agent: agents/scout.md
   - output: Dependency map, behavior invariants, and proposed scope/tier.
   - skip_if: A current map already covers callers and behavior invariants.
   - retry: 1
2. Researcher — Compare behavior-preserving transformations.
   - agent: agents/researcher.md
   - output: Simplest transformation and risks using skills/refactor/SKILL.md.
   - skip_if: Familiar tier 1 transformation with sufficient cached research.
   - retry: 1
3. Surgeon — Establish green baseline tests, then refactor incrementally.
   - agent: agents/surgeon.md
   - output: Behavior-preserving diff, green tests before and after, and AgentDB checkpoint.
   - skip_if: Never.
   - retry: 3
4. Adversary — Verify behavior and interface compatibility.
   - agent: agents/adversary.md
   - output: Evidence-backed verdict covering invariants and affected callers in AgentDB.
   - skip_if: Never.
   - retry: 3
5. Validator — Run pre-commit quality checks.
   - agent: agents/validator.md
   - output: Build, types, lint, tests, and security results where applicable.
   - skip_if: Never; record unavailable checks explicitly.
   - retry: 3

## On Failure
- Step 1 or 2 fails: Narrow the dependency or transformation question and retry.
- Step 3 baseline fails: Stop and report existing failures before changing behavior.
- Step 3 transformation fails: Restore the last working checkpoint and retry a smaller transformation.
- Step 4 fails: Return to step 3 with invariant violations, then rerun steps 4–5.
- Step 5 fails: Return to step 3 with failed checks, then rerun steps 4–5.
- Any retry limit exhausted, scope change required, or blocker: Checkpoint and stop; report to the human.
- On success: Record learnings and run AgentDB write-end before reporting completion.
