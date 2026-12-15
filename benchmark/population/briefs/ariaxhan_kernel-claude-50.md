## Parent: #49

## What Changes

### Before (agentdb contracts)
```bash
agentdb contract '{"goal":"Add rate limiting","files":["src/middleware.ts"],"tier":2}'
# → invisible record in SQLite
# → only readable via agentdb query
# → dies when session ends
```

### After (GitHub Issues)
```bash
gh issue create --title "feat: add rate limiting" \
  --body "## Contract\nGoal: ...\nFiles: ...\nTier: 2" \
  --label "agent-contract,tier-2"
# → visible, searchable, commentable
# → agents post progress as comments
# → humans can add context, reprioritize
# → persists across sessions
```

### Protocol

**Creating work:**
- Tier 2+: Agent creates GitHub Issue with structured body (goal, files, tier, acceptance criteria)
- Labels: `agent-contract`, `tier-{N}`, agent name
- Assign to the agent type that will execute

**Progress tracking:**
- Surgeon posts checkpoint comments on the issue
- Each comment includes: files changed, tests status, blockers
- Comments use agent personality voice

**Completion:**
- Agent posts final comment with verdict
- Closes issue with completion summary
- Links to commit/PR

**AgentDB role (reduced):**
- `agentdb contract` still works for backward compat but is deprecated
- `agentdb write-end` still records telemetry (invisible)
- New: `agentdb emit` records that an issue was created/updated (telemetry)

### New labels needed

| Label | Color | Purpose |
|-------|-------|---------|
| `agent-contract` | `#1d76db` | Work created by agents |
| `tier-1` | `#0e8a16` | Direct execution |
| `tier-2` | `#fbca04` | Orchestrated |
| `tier-3` | `#d93f0b` | Full pipeline |
| `agent:surgeon` | `#bfd4f2` | Assigned to surgeon |
| `agent:adversary` | `#d4c5f9` | Assigned to adversary |
| `agent:researcher` | `#c2e0c6` | Assigned to researcher |
| `agent:dreamer` | `#f9d0c4` | Assigned to dreamer |

### Migration path

1. Keep `agentdb contract` working (backward compat)
2. Add `gh issue create` as PRIMARY path in commands/ingest.md and commands/auto.md
3. Update tier 2+ workflow: create issue → assign agent → track via comments
4. Deprecate agentdb contract in CLAUDE.md after 1 release cycle

## Done when

- [ ] Labels created on repo
- [ ] commands/ingest.md updated: tier 2+ creates GitHub Issue
- [ ] commands/auto.md updated: creates tracking issue
- [ ] agents/surgeon.md updated: posts progress as issue comments
- [ ] agents/adversary.md updated: posts verdict as issue comment
- [ ] Backward compat: agentdb contract still works
- [ ] Test: full tier 2 flow with GitHub Issue tracking