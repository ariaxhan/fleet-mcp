## Understudier Agent — Haiku Pre-flight

Spawn a haiku-tier agent before expensive surgeon operations to:
- Validate the contract is well-scoped
- Check that referenced files exist and are the right targets
- Run a quick feasibility check (can this change be made without cascading?)
- Estimate if tier classification is correct

### Why
Surgeon spawns are expensive (opus-tier). An understudier catches bad contracts early — wrong file paths, impossible scope, missing context — before burning tokens on a full implementation.

### Status: Not started
Depends on: stable tier 2+ workflow with AgentDB contracts. That foundation shipped with v7.6.0+.

### Acceptance criteria
- [ ] agents/understudier.md agent definition
- [ ] Spawned automatically before surgeon in tier 2+ flows
- [ ] Uses haiku model (cheap, fast)
- [ ] Reports to AgentDB: feasibility verdict + recommended adjustments
- [ ] Can recommend: proceed, adjust scope, escalate to human