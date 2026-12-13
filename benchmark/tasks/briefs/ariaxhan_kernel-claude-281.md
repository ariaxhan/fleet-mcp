## What should be built?

CLAUDE.md's own anti-pattern list requires budget caps for autonomous work: "autonomous_loop_without_budget_cap: /kernel:forge and tier 2+ multi-agent spawns require max_budget_usd. Stuck retries silently burn 3-4 figures." But grepping the live repo today for cost_tracking, agentdb cost, and cost_usd across .py/.sh/.md files (excluding research notes) returns zero hits outside of _meta/research/ and the AgentDB event log itself. max_budget_usd is a pre-flight ceiling declared on a contract before a loop starts (skills/orchestration/reference/orchestration-research.md) -- there is no running observability: no per-session/per-agent token or dollar ledger, no status-line visibility, no burn-rate alerting.

This isn't a new finding -- issue #94 ("feat(agentdb): budget-aware agents -- cost tracking and dynamic allocation") proposed exactly this 5-layer design (hard caps / allocation / tracking / alerts / awareness, with a cost_tracking AgentDB table and an agentdb-cost subcommand) and was closed 2026-03-31. Nine months later none of layers 3-5 (tracking, alerts, awareness) exist in the codebase -- only the pre-flight cap (layer 1) shipped, via the max_budget_usd contract field, and per _meta/research/plugin-gap-verdicts-2026-04.md H073 the gap was independently re-confirmed in April by comparing against claudetop/ccusage. It is still true in December.

Fresh evidence this is a live, active problem space (not stale): a December 2026 web search for Claude Code cost tooling returns multiple actively-maintained community plugins solving exactly this -- Tongas/burnline (last commit 2026-12-03, session/per-project/monthly cost computed from Claude Code's own cost data, no external pricing recalculation), uppinote20/claude-dashboard, rz1989s/claude-code-statusline. The ecosystem has converged on solving this; kernel has not.

Action: don't re-propose the full #94 design from scratch (research-before-coding -- the design already exists and was approved once). Instead:
1. Decide INSTALL vs BUILD for the companion piece, the same framing kernel already used for plugin-dev (H076 in plugin-gap-verdicts-2026-04.md): recommend burnline or similar as a companion status-line plugin for real-time visibility, since Claude Code already exposes its own cost data to these tools.
2. For what only kernel can know (per-agent/per-lane cost inside a forge or multi-agent run, which no generic status-line plugin tracks), build the minimum: the cost_tracking AgentDB table plus an agentdb-cost subcommand from #94's design, written at SessionEnd/write-end time, not real-time polling.
3. Wire /kernel:metrics to surface it, closing the loop #94 opened.

## Files likely affected

- orchestration/agentdb/ (migration for cost_tracking table, cost subcommand)
- skills/metrics/SKILL.md
- docs (recommend companion plugin)

## Scope

Medium (3-5 files)

## Done when

- [ ] A decision is recorded: install a companion status-line plugin (name it), build the AgentDB-side tracking, or both -- with the INSTALL-vs-BUILD reasoning stated, not assumed
- [ ] If building: cost_tracking table and agentdb-cost subcommand exist and are populated by at least one real session's write-end
- [ ] /kernel:metrics shows a cost figure that wasn't there before, verified by running it, not by reading the diff

## Additional context

Prior art: issue #94 (closed 2026-03-31, design never fully implemented), _meta/research/plugin-gap-verdicts-2026-04.md H073 (confirmed gap, April), _meta/research/plugin-landscape-2026-04.md (claudetop/ccusage comparison). Fresh Dec 2026 companion-plugin options found via web search: https://github.com/Tongas/burnline, https://github.com/uppinote20/claude-dashboard, https://github.com/rz1989s/claude-code-statusline
