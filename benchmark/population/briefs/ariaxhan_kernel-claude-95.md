## Progressive Autonomy

Agents start fully supervised. As confidence data accumulates, low-risk decisions are handled autonomously. High-risk or low-confidence decisions always escalate to the human.

### The Progression

| Phase | Agent behavior | Human role |
|-------|---------------|------------|
| Observe | All decisions shown to human. Agent suggests, human decides. | Full review |
| Assist | Low-complexity decisions auto-handled. Medium+ shown to human. | Reduced review |
| Lead | All tiers auto-handled. Escalate when confidence < threshold. | Spot-check |

### Confidence-Based Escalation
- Track: how often the human accepts vs modifies the agent's suggestion
- Score: `acceptance_rate = accepted / (accepted + modified)` per domain/tier
- Rule: `acceptance_rate >= 0.80 AND applications >= 5` → earn autonomy for that domain/tier
- Decay: 30 days without validation → lose autonomy, return to supervised

### What This Changes
- `/kernel:ingest` in observe mode: shows plan, waits for confirm at each step (current behavior)
- `/kernel:ingest` in assist mode: auto-executes tier 1 tasks, confirms tier 2+
- `/kernel:forge` already operates autonomously — this gives it guardrails

### Implementation
- AgentDB table: autonomy_scores (domain, tier, accepted, modified, rejected, last_validated)
- New `agentdb autonomy` subcommand: show current autonomy levels
- `/kernel:ingest` checks autonomy level before asking for confirmation
- Earned autonomy is domain+tier specific, not global

### Guard Rails
- Autonomy is NEVER earned for: destructive git ops, force push, main branch commits, secret handling
- Max 1 tier promotion per 10-session window
- Any rejection resets the counter for that domain/tier
- Human can override autonomy levels manually

### Part of
- #88 autonomous hardening epic