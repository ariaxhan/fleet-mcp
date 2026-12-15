## Learning Decay

AgentDB learnings currently accumulate forever. 89 of 166 learnings have never been reinforced. Stale knowledge is worse than no knowledge — it's confidently wrong.

### Decay Formula

```
effective_weight = base_weight * exp(-lambda * days_since_last_hit)
# lambda = 0.05 → half-life ≈ 14 days
```

### Lifecycle

| Age (no hits) | Weight | Status |
|---------------|--------|--------|
| Fresh (< 7d) | 1.0 | Active: auto-injected when matched |
| Aging (7-30d) | 0.7–1.0 | Active: injected with lower priority |
| Stale (30-90d) | 0.2–0.7 | Passive: available on query, not auto-injected |
| Dormant (90-180d) | < 0.2 | Archived: queryable but flagged as potentially outdated |
| Dead (> 180d) | 0 | Pruned by retrospective |

### Boost Events
- Human confirms learning is still valid → full weight reset
- Pattern matched and task succeeded → weight boosted
- `/kernel:retrospective` validates → weight maintained
- Learning contradicted by new evidence → weight zeroed, tagged

### Implementation
- Add `decay_weight REAL DEFAULT 1.0` and `last_hit_at TEXT` to learnings table
- `agentdb read-start` filters by effective_weight > 0.2 (don't surface dead learnings)
- `agentdb prune` respects decay: auto-prune weight < 0.1 learnings
- `/kernel:retrospective` recalculates all weights, promotes survivors
- New `agentdb decay` subcommand: show weight distribution, identify at-risk learnings

### Part of
- #88 autonomous hardening epic
- Enables #96 pattern antibodies (antibodies need decay to stay relevant)