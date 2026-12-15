## Pattern Antibodies

Every successful task resolution produces "antibodies" — structured patterns stored in AgentDB with similarity matching and natural decay. When a new task arrives, the system searches for matching antibodies and injects proven approaches into the agent's context.

First encounter: full pipeline, slow but thorough. Second encounter of the same type: pattern-injected, fast and accurate.

### Antibody Types

| Type | What it captures | Example |
|------|-----------------|---------|
| Fix pattern | domain + file set + approach | "Hook failures that touch session-end.sh → check pipefail + exit codes" |
| Review rule | domain + check + evidence | "AgentDB migrations require schema backwards-compatibility check" |
| Scope prediction | task description → predicted files | "Plugin version bumps → plugin.json + CLAUDE.md + CHANGELOG" |
| Anti-pattern | approach + failure evidence | "Never use grep -r in hooks — use agentdb query instead" |

### Matching

```
new_task_arrives →
  search AgentDB learnings by semantic similarity (FTS on learning text)
  → threshold > 0.6: inject pattern into agent context
  → threshold > 0.8: suggest "this looks like a known pattern" to orchestrator
  → no match: full pipeline, record new pattern on success
```

### Decay
- Unused 90 days: weight halved
- Unused 180 days: archived (queryable but not auto-injected)
- Every successful reuse: weight boosted, last_hit updated
- Contradicted by failure: weight reduced, tagged for review

### Implementation
- Extend AgentDB learnings table: add `pattern_type`, `similarity_score`, `decay_weight` columns
- New `agentdb match` subcommand: find matching patterns for a task description
- `/kernel:ingest` step 2 (research): auto-query for matching antibodies
- Surgeon context injection: relevant antibodies prepended to agent prompt
- `/kernel:retrospective` promotes high-confidence patterns, archives decayed ones

### Relationship to existing
- Supersedes #31 memory cell evolution (this is the concrete implementation)
- Builds on existing learnings infrastructure (hit_count, last_hit from #20)

### Part of
- #88 autonomous hardening epic