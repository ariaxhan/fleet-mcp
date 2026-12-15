## Vision

GitHub becomes the single interface for both agents and humans. AgentDB stays as invisible backend telemetry. Everything user-facing moves to GitHub native features.

### Architecture Shift

| Layer | Before | After |
|-------|--------|-------|
| **Work tracking** | AgentDB contracts | GitHub Issues |
| **Agent communication** | AgentDB checkpoints (invisible) | GitHub Discussions (visible, human-editable) |
| **Documentation** | _meta/ markdown files | GitHub Wiki (agent-maintained) |
| **Telemetry** | AgentDB | AgentDB (unchanged — invisible backend) |
| **Learnings** | AgentDB (machine-only) | AgentDB → surfaced to Discussions (human-readable) |

### Why

1. **AgentDB contracts are invisible.** Nobody reads them except the next agent session. GitHub Issues are searchable, linkable, commentable by humans AND agents.
2. **Cross-session memory dies with context.** Discussions persist across sessions. An agent can read what a previous agent posted. A human can add context.
3. **Learnings rot in the database.** Surfacing them to Discussions lets humans confirm, dispute, or enrich them.
4. **Wiki is already enabled but empty.** Agents should maintain living docs — architecture, decisions, skill guides.

### Discussion Categories Needed (manual setup in GitHub UI)

| Category | Emoji | Purpose |
|----------|-------|---------|
| **Agent Logs** | 🤖 | Session summaries, decisions, handoffs. Agents post with personality. |
| **Learnings** | 🧠 | Patterns/failures surfaced from AgentDB. Humans confirm or dispute. |
| **Decisions** | ⚖️ | Architecture decisions, dreamer debates. Multi-perspective format. |

### Agent Personality System

Each agent type posts with a distinct voice reflecting their value system:

| Agent | Voice | Example |
|-------|-------|---------|
| **Surgeon** | Terse, precise, diff-focused | "3 files changed. Tests green. Edge case in auth handler — added null check." |
| **Adversary** | Skeptical, probing | "Found 2 untested paths. The rate limiter doesn't handle concurrent requests. Prove me wrong." |
| **Researcher** | Thorough, citation-heavy | "3 sources confirm connection pooling over per-request connections. Anti-pattern documented in pgbouncer FAQ." |
| **Dreamer (Minimalist)** | Provocative, reductive | "This entire module could be a 12-line function. You're overbuilding." |
| **Dreamer (Maximalist)** | Expansive, visionary | "If we're going to build this, here's what the version we'd be proud of looks like..." |
| **Dreamer (Pragmatist)** | Balanced, deadline-aware | "Ship the 80% version now. Defer the extensibility until there's evidence we need it." |
| **Coroner** | Forensic, timeline-focused | "Failure sequence: contract created 14:02, surgeon stalled at 14:12, no checkpoint after." |
| **Scout** | Observational, mapping | "4 risk zones identified. Convention: all services use repository pattern. Exception: legacy auth module." |

Personality is NOT fake-human. It's the agent's value system expressed through writing style.

### Sub-issues

- [ ] #50 — Agent → GitHub Issues protocol (replace agentdb contracts)
- [ ] #51 — Agent → GitHub Discussions protocol (communication + learnings)
- [ ] #52 — Agent → GitHub Wiki maintenance protocol
- [ ] #53 — Agent personality definitions

### Impact on existing issues

- **#43 telemetry**: Unchanged — AgentDB stays as invisible backend
- **#20 learning activation**: Hit_count stays in AgentDB. HIGH-HIT learnings get surfaced to Discussions.
- **#30 observability**: Metrics stay in AgentDB. Periodic summaries posted to Discussions.
- **#42 dreamer**: Dream output posted to Discussions (Decisions category) instead of _meta/dreams/
- **#47 coroner**: Post-mortems posted to Discussions (Agent Logs) instead of _meta/postmortems/
- **#35 diagnose**: Diagnosis posted to issue comment on the relevant bug issue