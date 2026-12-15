## GEPA Execution Traces

Record the full execution path for every task: **G**oal → **E**xploration → **P**lan → **A**ction → **O**utcome. Successes become replayable patterns. Failures become anti-patterns. The system learns from its own execution history.

### Why
AgentDB currently records learnings (what was learned) but not HOW work was done. We know the conclusion but not the journey. GEPA traces capture the reasoning chain so future sessions can replay successful approaches and avoid failed ones.

### Schema

```sql
CREATE TABLE execution_traces (
  id INTEGER PRIMARY KEY,
  session_id TEXT NOT NULL,
  task TEXT NOT NULL,
  stage TEXT CHECK(stage IN ('goal','exploration','plan','action','outcome')),
  agent TEXT,
  content TEXT NOT NULL,
  tokens_used INTEGER,
  duration_ms INTEGER,
  success BOOLEAN,
  created_at TEXT DEFAULT (datetime('now'))
);
```

### Trace Flow

```
agentdb trace goal "Add rate limiting to API endpoints"
agentdb trace exploration "Found express-rate-limit, considered custom middleware, checked _meta/research"
agentdb trace plan "Use express-rate-limit with Redis store, 3 files: middleware, config, tests"
agentdb trace action "Spawned surgeon, implemented in 2 iterations, adversary approved"
agentdb trace outcome "success" --tokens 45000 --duration 180000
```

### Learning Integration
- On success: extract reusable pattern → `agentdb learn pattern`
- On failure: extract anti-pattern → `agentdb learn failure`
- Query: find traces where input similar AND success=true → inject into agent context

### Implementation
- AgentDB migration 004: execution_traces table
- New `agentdb trace` subcommand
- `/kernel:ingest` and `/kernel:forge` auto-record traces
- `/kernel:metrics` shows trace success rates by task type

### Part of
- #88 autonomous hardening epic