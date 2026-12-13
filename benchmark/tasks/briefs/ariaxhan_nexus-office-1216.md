## Goal
A task whose blocker says it waits on another issue must hold until that issue changes. Today the runner re-runs it every 5 minutes and burns attempts.

## Evidence (2026-11-23, runner.sqlite)
- `ariaxhan/fleet-mcp#17` got 10 attempts between 01:50 and 02:37 UTC, about 5 minutes apart. Every one ended `blocker` with the same summary: "waits on ariaxhan/fleet-mcp#16: ... g1-verdict.md still says NO-GO".
- The task only reached `hold` after 10 attempts.
- The same pattern hit fleet-mcp#40 (7 attempts), #21 (4), #15 (3) and #25 (3).
- In total: 55 `blocker` attempts in 2h, most of them repeats.

## Do
- When an attempt's blocker names a dependency ("waits on <repo>#<n>"), put the task on hold keyed to that issue.
- Requeue only when that issue closes or its body or state changes, as `buzz_decision`/hold revival already does for decisions.
- Cap identical-blocker retries at 1. If two consecutive attempts end with the same blocker text, hold the task.
- Add a test that reproduces fleet-mcp#17's sequence.

## Acceptance
- [ ] A replayed fleet-mcp#17-style sequence gets 1 attempt, then holds, then requeues once when #16 changes
- [ ] Live: no task gets more than 2 consecutive attempts with the same blocker in 24h (runner.sqlite query posted)

