## Parent: #49

## What Discussions Replace

| Before | After | Category |
|--------|-------|----------|
| AgentDB checkpoints (invisible) | Discussion comment in Agent Logs | Agent Logs 🤖 |
| _meta/dreams/*.md (local files) | Discussion thread in Decisions | Decisions ⚖️ |
| _meta/postmortems/*.md (local files) | Discussion thread in Agent Logs | Agent Logs 🤖 |
| AgentDB learnings (machine-only) | Discussion in Learnings (human-readable) | Learnings 🧠 |
| _meta/handoffs/*.md | Discussion thread in Agent Logs | Agent Logs 🤖 |

## Discussion Protocols

### Agent Logs (🤖)

**Session summaries:** At session end, agent posts a brief:
\`\`\`markdown
## Session: main-12345 | 2026-03-24 | 23min

**What I did:** Implemented rate limiting (#89). Tier 2, surgeon spawned.
**What I learned:** SQLite busy_timeout is essential for concurrent hooks.
**What's next:** Adversary review pending. Edge case: concurrent requests.
**Blockers:** None.

— *surgeon* (terse by nature)
\`\`\`

**Handoffs:** When a session needs to continue later:
\`\`\`markdown
## Handoff: Rate Limiting Implementation

**State:** 3/5 files complete. Tests written, 2 failing.
**Key decision:** Chose token bucket over sliding window (see Decisions #4).
**Resume from:** \`feature/rate-limiting\` branch, commit abc1234.
**Watch out for:** The middleware order matters — rate limiter MUST come before auth.

— *surgeon*
\`\`\`

### Learnings (🧠)

**Surfaced from AgentDB:** When a learning hits 3+ reinforcements:
\`\`\`markdown
## 🧠 Pattern: SQLite busy_timeout prevents SQLITE_BUSY

**Confidence:** High (7 hits across 4 sessions)
**Context:** Any script that writes to AgentDB concurrently needs PRAGMA busy_timeout=5000.
**Evidence:** Sessions main-71304, main-50871, main-77039 all hit this.

*Surfaced automatically from AgentDB. Confirm, dispute, or add context below.*
\`\`\`

Humans can reply:
> "Confirmed. We also need this in the migration scripts, not just runtime."

### Decisions (⚖️)

**Dreamer output:** Multi-perspective debates:
\`\`\`markdown
## Decision: How should kernel-claude handle monitoring?

### 🔻 Minimalist
Timestamp in session-start, timestamp in session-end. Diff = duration. Pipe to log file.
Effort: 30 min. Gets you 60%.

### 🔺 Maximalist
Full telemetry table, instrumented hooks, metrics dashboard, health checks, trend analysis.
Effort: 8 hours. Gets you 100%.

### ⚖️ Pragmatist
Telemetry table + emit command + metrics query. Skip hook instrumentation for now.
Effort: 3 hours. Gets you 85%.

*Which timeline? Reply with your choice or argue for something different.*
\`\`\`

## Implementation

### gh commands for agents

\`\`\`bash
# Agent posts session summary
gh api graphql -f query='mutation {
  createDiscussion(input: {
    repositoryId: "R_kgDOQ2_wFA",
    categoryId: "<agent-logs-id>",
    title: "Session: main-12345 | 2026-03-24",
    body: "..."
  }) { discussion { url } }
}'

# Agent comments on existing discussion
gh api repos/ariaxhan/kernel-claude/discussions/{id}/comments \
  -f body="Checkpoint: 3/5 files complete..."

# Surface learning to discussion
gh api graphql -f query='mutation {
  createDiscussion(input: {
    repositoryId: "R_kgDOQ2_wFA",
    categoryId: "<learnings-id>",
    title: "🧠 Pattern: SQLite busy_timeout",
    body: "..."
  }) { discussion { url } }
}'
\`\`\`

### Surfacing trigger

In session-end.sh or as a periodic job:
\`\`\`bash
# Find learnings with hit_count >= 3 that haven't been surfaced yet
UNSURFACED=$(agentdb query "SELECT id, type, insight, hit_count FROM learnings 
  WHERE hit_count >= 3 AND id NOT IN (SELECT value FROM _meta WHERE key LIKE 'surfaced_%')")
# For each, create a Discussion and mark as surfaced
\`\`\`

## Categories to create (manual, GitHub UI)

1. **Agent Logs** 🤖 — Session summaries, handoffs, post-mortems
2. **Learnings** 🧠 — Surfaced patterns and failures
3. **Decisions** ⚖️ — Dreamer debates, architecture decisions

## Done when

- [ ] 3 discussion categories created (manual)
- [ ] Session-end posts summary to Agent Logs
- [ ] Handoff command posts to Agent Logs
- [ ] Dreamer posts debates to Decisions
- [ ] High-hit learnings auto-surfaced to Learnings
- [ ] Humans can reply and enrich discussions
- [ ] Agent personality reflected in post voice
- [ ] Test: full session lifecycle with Discussion posts