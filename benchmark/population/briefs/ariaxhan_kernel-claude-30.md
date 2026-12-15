## Problem

Zero visibility into kernel-claude's actual impact. No way to answer:
- How long do sessions last? What tier dominates?
- Which agents get spawned? Do they succeed?
- Which hooks fail? How often? Which ones slow things down?
- Which learnings actually get used? Which are dead weight?
- Are adversary verdicts calibrated or rubber-stamping?
- Is the system getting better or worse over time?

Without data, every optimization is guesswork.

## Solution: Full Observability Stack

### 1. Telemetry Events Table (schema change)

```sql
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  category TEXT NOT NULL CHECK(category IN ('session','agent','hook','command','error','learning')),
  event TEXT NOT NULL,
  duration_ms INTEGER,
  metadata TEXT,  -- JSON blob for category-specific data
  agent TEXT,
  session_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_events_category ON events(category);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
CREATE INDEX IF NOT EXISTS idx_events_session ON events(session_id);
```

Migration: `003_telemetry.sql`

### 2. Instrumentation Points

| Where | What | Category | Metadata |
|-------|------|----------|----------|
| session-start.sh | Session begin | session | `{branch, uncommitted, project}` |
| session-end.sh | Session end + duration | session | `{duration_s, files_changed, commands_used}` |
| Agent spawn (commands) | Agent lifecycle | agent | `{agent_type, tier, contract_id, spawned_by}` |
| Agent completion | Agent result | agent | `{agent_type, duration_s, verdict, files_touched}` |
| Each hook script | Hook execution | hook | `{hook_name, duration_ms, exit_code, matched_tool}` |
| agentdb learn | Learning recorded | learning | `{type, domain, dedup_hit}` |
| agentdb error | Error captured | error | `{tool, error_class, file}` |
| Command invocation | Command used | command | `{command, tier, project_type}` |

### 3. `agentdb metrics` Command

New subcommand that queries the events table:

```
$ agentdb metrics

Sessions (last 7d): 14 | avg: 23min | median: 18min
  Tier 1: 9 (64%) | Tier 2: 4 (29%) | Tier 3: 1 (7%)

Agents spawned: 8
  surgeon: 4 (100% success) | researcher: 2 | adversary: 1 (FAIL) | scout: 1

Hooks (last 7d):
  session-start: 14 runs, avg 2.1s, 0 failures
  detect-secrets: 89 runs, avg 12ms, 2 failures
  guard-bash: 45 runs, avg 8ms, 0 failures

Commands: ingest(6) auto(4) validate(2) review(1) dream(1)

Learnings: 12 active | 3 reinforced | 2 pruned (stale)
  Most hit: "sqlite busy_timeout prevents SQLITE_BUSY" (7 hits)

Adversary verdicts: 1 total | 0 PASS | 1 FAIL
  ⚠ Sample size too small to calibrate

Health: OK
  Last push: success (2h ago)
  Last error: "Edit failed" (1d ago, resolved)
```

### 4. `agentdb health` Command

Quick health check for all subsystems:

```
$ agentdb health

agentdb: OK (v7.1.1, 3 tables, 2 migrations applied)
hooks: 9/9 scripts exist and executable
learnings: 12 active, 0 orphaned
events: 142 recorded (oldest: 7d ago)
disk: agent.db 48KB, WAL 12KB
dependencies: sqlite3 ✓ jq ✓ python3 ✓
```

### 5. `/kernel:metrics` Command

User-facing wrapper around `agentdb metrics` that formats output and provides actionable insights:

```
Based on your last 14 sessions:
- 64% of work is tier 1 (direct execution). Your skill set matches.
- Adversary sample size too small — consider running /kernel:tearitapart more on tier 2+ work.
- detect-secrets had 2 failures — check patterns are up to date (#29).
- Average session: 23 min. Sessions over 45 min tend to have lower completion rates.
```

## Implementation Order

1. Schema: migration 003_telemetry.sql (events table)
2. `agentdb emit` subcommand for recording events
3. Instrument session-start.sh + session-end.sh
4. Instrument each hook script (timing wrapper in common.sh)
5. `agentdb metrics` query command
6. `agentdb health` check command
7. commands/metrics.md wrapper
8. Update #24 session-start to include telemetry summary

## Done when

- [x] events table created via migration 003 (v7.2.0)
- [x] `agentdb emit <category> <event> [--duration N] [--meta '{}']` works
- [ ] session-start and session-end record events
- [ ] All hooks record execution time
- [ ] `agentdb metrics` outputs formatted dashboard
- [x] `agentdb health` basic checks (v7.2.0)
- [ ] commands/metrics.md created and registered
- [ ] Can answer: "how long are my sessions?", "which agents succeed?", "which hooks fail?"