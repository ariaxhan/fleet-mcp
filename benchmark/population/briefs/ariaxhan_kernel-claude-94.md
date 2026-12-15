## Budget-Aware Agents

Track cost per-session and per-agent. Inject remaining budget into agent prompts so they adapt strategy when resources are constrained. Agents that know their budget make better decisions.

### 5-Layer Cost Protection

| Layer | What | When |
|-------|------|------|
| L1 | Hard caps | Per-session ceiling, enforced by orchestrator |
| L2 | Allocation | Triage sets budget per task based on complexity |
| L3 | Tracking | Per-agent token counts + cost in AgentDB |
| L4 | Alerts | Thresholds at 50%, 80%, 95% of budget |
| L5 | Awareness | Agents see remaining budget in system prompt |

### Budget by Tier

| Tier | Budget | Surgeon | Adversary | Reviewer |
|------|--------|---------|-----------|----------|
| Low | Minimal | — | — | — |
| Medium | Standard | 60% | — | 40% |
| High | Maximum | 40% | 30% | 30% |

### Implementation
- AgentDB migration: cost_tracking table (session_id, agent, tokens_in, tokens_out, cost_usd, timestamp)
- New `agentdb cost` subcommand: report per-session, per-agent costs
- Surgeon/adversary/reviewer prompts: inject `${BUDGET_REMAINING}` context
- `/kernel:metrics` shows cost trends
- Model routing: haiku for triage/simple, sonnet for implementation, opus for review/reasoning

### Cost Calculation
```
cost = (tokens_in * input_rate + tokens_out * output_rate)
# Rates from model config, updated per Anthropic pricing
```

### Part of
- #88 autonomous hardening epic