## Triage Agent

Lightweight haiku-based complexity classifier. Runs before any expensive agent spawns. Single API call that determines the execution strategy for the entire task.

### Why
Currently, tier classification is manual (count files, guess complexity). A triage agent uses the actual task description + codebase context to classify accurately in one cheap call. Wrong tier = wasted tokens (under-scoped) or wasted orchestration overhead (over-scoped).

### Classification Output

| Tier | Complexity | Strategy | Budget signal |
|------|-----------|----------|---------------|
| Low | 1-2 files, known pattern | Execute directly, no agents | Minimal |
| Medium | 3-5 files, some unknowns | Surgeon + review | Standard |
| High | 6+ files, cross-cutting | Full pipeline: surgeon + adversary + review | Maximum |

### Triage Factors
- Task description keywords and scope signals
- Number of files likely touched (based on patterns, co-change history)
- Domain complexity (auth/payments = auto-bump)
- Presence of unknowns (unfamiliar tech = bump up)
- Recent failures in same area (bump up)

### Implementation
- New `agents/triage.md` — haiku model, single-call, structured JSON output
- Wire into `/kernel:ingest` step 3 (scope) as optional pre-classifier
- Store classifications in AgentDB for accuracy tracking
- Compare triage prediction vs actual tier after task completion → feedback loop

### Relationship to existing
- Complements #40 understudier (understudier = cheap pre-flight, triage = complexity classification)
- Replaces manual "count files → determine tier" in CLAUDE.md

### Part of
- #88 autonomous hardening epic