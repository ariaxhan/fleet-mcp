## What should be built?

Currently all surgeon agents work in the same worktree. When multiple surgeons run in parallel (tier 3), race conditions on file writes are possible.

Add worktree isolation so each surgeon gets its own git worktree.

### Approach
- When spawning surgeon for tier 2+, create: `git worktree add .worktrees/{contract_id} -b {type}/{name}`
- Surgeon works in isolated worktree
- On success: merge worktree branch to main, delete worktree
- On failure: delete worktree (no main pollution)

Claude Code natively supports `isolation: "worktree"` for the Agent tool. Document the pattern.

## Files likely affected

- skills/orchestration/SKILL.md (add worktree isolation pattern)
- agents/surgeon.md (add worktree prepare/cleanup phases)

## Scope

Small (1-2 files)

## Done when

- [ ] Orchestration skill documents worktree isolation for tier 2+
- [ ] Surgeon agent has worktree prepare/cleanup phases
- [ ] Failure mode documented (cleanup on error)
- [ ] Backwards compatible (works without worktrees for tier 1)