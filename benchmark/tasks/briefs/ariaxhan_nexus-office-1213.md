## Summary
A gate-blocked runner task loops forever: each attempt ends done:false with an empty blocker, the runner requeues it as a repair order, and the next worker does the same. Root cause is a semantic mismatch: the attempt prompt defines `blocker` as human-only, while the runner hold path triggers on outcome blocker plus a wait pattern. A worker that follows the prompt strictly cannot signal a hold.

## Repro (fleet-mcp, Nov 22 2026)
- ariaxhan/fleet-mcp#37 (independent verification, Phase 3) waits on all runs being captured. No runs exist.
- Attempt 1070 ended failed: "agent reported not done without a blocker". Requeued, redispatched.
- Attempt 1075 ended the same way (result.json: done false, blocker empty, commit 7d2744c). Same loop.
- Attempts 1070/1075 each wrote an honest NOT CERTIFIED receipt and refused to invent results. The workers behaved correctly; the loop is in the runner.
- By contrast, fleet-mcp#33, #35, #36 workers reported blockers naming their waits and the runner held them correctly. The #37 worker followed the prompt text strictly and left blocker empty.

## Root cause
- The attempt prompt result schema says blocker is empty, or the concrete thing only a human can resolve: a missing credential you cannot reach, or copy the repo instructions reserve for a human. A phase-gate wait is neither, so a strict worker leaves it empty.
- runner/loop.py finish(): a hold requires outcome blocker AND a wait pattern in the summary. done:false with an empty blocker falls through to the repair-order requeue.
- So a gated task whose worker follows the prompt can never reach hold; it burns one attempt per cycle indefinitely.

## Suggested fix (Nexus to decide)
- Widen the attempt prompt blocker definition to include waits on a named thing (gate, issue, run, date), with the hold path unchanged. Or: treat N identical consecutive gate-failures on one task as a hold. Either breaks the loop; the prompt fix is the smaller one.

## Related observation (same task, possibly separate bug)
- Attempt 1075 result.json was written 17:12 PT but the daemon logged no finish for it in 20+ minutes (task stayed running, attempt outcome stayed empty, worker process gone). The owner repaired it by hand (ended the attempt as failed, held the task). If the completion handler can lose an attempt, that is worth a look on its own.

## Acceptance
- [ ] A gate-blocked task whose worker reports done:false with a wait ends held, not requeued, on the next attempt cycle
- [ ] The attempt prompt blocker definition covers waits, or repeated identical gate-failures convert to a hold
- [ ] fleet-mcp#37 (held by hand) is unaffected by the fix: it wakes only when #34, #35, #36 close

