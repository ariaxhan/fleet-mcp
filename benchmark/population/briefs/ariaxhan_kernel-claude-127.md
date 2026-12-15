## Problem

AgentDB writes prolifically but reads are broken:
- **kernel-claude:** 258 learnings, 204 (79%) never read
- **modelmind:** 83 learnings, 41 (49%) never read
- Gotchas: 34/37 unread in kernel, 8/8 in modelmind
- `hit_count` only increments on duplicate `learn` calls, not actual reads
- `read-start` shows 5 failures + 5 patterns, **no gotchas**
- `inject-context` exists with role-scoped reads but is **never called in practice**
- SAE/topology patterns from research repos pollute hooks context (no domain filtering)

## Root Cause

Read is push-only (session-start dump) with no pull at decision points. `hit_count` is broken so we can't measure what's useful. `inject-context` was built but never wired into agent workflows.

## Acceptance Criteria

1. **Fix `read-start` tracking** — bump `hit_count` on surfaced learnings + add gotchas section
2. **Domain on `learn`** — populate the existing empty `domain` column. Explicit param when provided, PWD-basename fallback, "general" default
3. **Wire `inject-context` into agent templates** — surgeon, adversary, reviewer, researcher get role-scoped knowledge at spawn time

## Approach (from /kernel:dream — pragmatist won, integrity 0.80)

Three incremental changes, each independently shippable:
1. ~15 lines in agentdb CLI for read-start fix
2. ~20 lines in agentdb CLI for domain enforcement
3. ~5 lines per agent file (4-5 agents) for inject-context wiring

Tier 2: 8 files, small changes. Feature branch → surgeon → PR.

## Evidence

```
sqlite> SELECT type, COUNT(*), SUM(CASE WHEN hit_count=0 THEN 1 ELSE 0 END) as unread FROM learnings GROUP BY type;
failure|5|5
gotcha|37|34
pattern|216|165
```

Only hit_count increment is in `cmd_learn()` line 351 — dedup path, not read path.