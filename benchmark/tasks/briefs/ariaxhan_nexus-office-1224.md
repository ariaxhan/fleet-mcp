# Runner: drain live attempts before restart — restarts killed 77 attempts (14h)

## Summary

In the Nov 15–22 window, 77 attempts ended with outcome `machine` (14.1h), nearly all with summaries "runner restarted while attempt was live", "stopped for reclassification", or "redeploy". By day: Nov 15: 40 (cutover day), Nov 17: 9, Nov 19: 21, Nov 20: 4, Nov 21–22: 0. The rate dropped after the cutover settled, but every future restart or redeploy will kill live attempts the same way — the runner stops dispatching nothing and kills whatever is running.

## Fix

Graceful drain on shutdown: when the runner receives a stop/restart signal, stop picking new work and wait for live attempts to finish, up to a bounded drain window (10 minutes). Attempts that finish inside the window end normally; attempts still running when the window expires end as `machine` as today. The drain must be visible in the log (attempts drained vs killed). If the runner is stopped by launchd with a kill timeout shorter than the drain window, set the service's stop timeout to cover the drain.

## Acceptance

- [ ] A restart with live attempts drains them: attempts finishing within the window end with their real outcome, not `machine`
- [ ] The drain window is bounded (no restart hangs indefinitely on a stuck attempt)
- [ ] The log records drained vs killed counts per restart
- [ ] Covered by a test: stop signal with a live attempt that finishes inside the window ends normally

