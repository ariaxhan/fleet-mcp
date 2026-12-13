## Fault
The stay-awake job fails on import on every run: `python3.12 -m runner.stay_awake` exits with `ModuleNotFoundError: No module named 'runner'`. The Studio sleep-prevention mechanism is therefore not running.

## Evidence (verified firsthand on the Studio, 2026-11-16 ~07:05 PT)
`~/Library/Application Support/runner/jobs/stay-awake.log` (792 bytes, mtime 2026-11-16 05:51):
- `=== 2026-11-15T20:19:09 start`
- `=== 2026-11-16T05:50:47 start` followed by 4 consecutive failures at 05:50:57, 05:51:07, 05:51:17, 05:51:27, each:
  `/Users/slowember/.local/bin/python3.12: Error while finding module specification for 'runner.stay_awake' (ModuleNotFoundError: No module named 'runner')`
- No `com.nexus.stay-awake` job in `launchctl list`; no LaunchAgent plist references stay_awake. Invoker unknown (possibly runner-internal scheduling).
- Related runner task 136 `[watchdog-fix:stay-awake-orphan-assertion] Studio sleep prevention has no owner` is RETIRED.

## Completion surface
Either the import path is fixed and a stay-awake run succeeds (log shows a clean run, Studio stays awake through a sleep window), or the job is deliberately retired and the log/schedule removed. A silently-failing sleep-prevention job is not an acceptable end state.

## Source
Work-supervision sweep 2026-11-16 06:54 PT run (fleet-jobs receipts probe).

## Acceptance

- [ ] The import path is fixed and a stay-awake run succeeds (log shows a clean run, Studio stays awake through a sleep window), or the job is deliberately retired and the log/schedule removed
- [ ] A silently-failing sleep-prevention job is not the end state (no failing stay-awake runs in the log)

