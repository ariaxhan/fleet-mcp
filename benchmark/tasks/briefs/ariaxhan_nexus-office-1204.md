Convert the agentdb-requests-ingest poll into an event trigger (Studio scheduled-tasks audit, Aria Nov 21 16:06).

## Current state

`agentdb-requests-ingest` is a runner schedules.json entry (`nexus-office/runner/schedules.json`), every 1800 seconds. It ingests Aria's requests log into AgentDB. Command: `/usr/bin/python3 /Users/slowember/agentdb-ingest/requests-ingest.py` (timeout 120). The mirror file `/Users/slowember/agentdb-ingest/aria-requests-log.jsonl` is live (2.5 MB, updated today). This is the third leg of a 3-leg poll chain (VM extract 30m, VM mirror 30m, Studio ingest 30m); the VM audit already merges the mirror into extraction, and this conversion completes the collapse.

## Change

- Add a registry row `com.aria.agentdb-requests-ingest` in `_meta/services/jobs/registry.jsonl` (canonical; never hand-edit a plist): same command as above; a proof command per the registry requirement (exit code, or a freshness check on the ingest output; pick what the script actually proves); `watch_paths` on the mirror file; a single daily calendar backstop (suggest 04:30); `max_success_age_h` 26. jobctl already supports the `watch_paths` key (additive in the schedule dict). Run `jobctl sync` by full path (`_meta/services/jobs/jobctl`; it is not on PATH).
- Remove the entry from `runner/schedules.json` (commit in nexus-office). Restart the runner if needed for the removal to take effect, and verify the runner no longer fires the 30-minute schedule.

## Live fire test (required)

Do NOT append a fake row to the requests log (it is Aria's record; a fake row pollutes AgentDB). Instead, `touch` the mirror file (mtime change, no content change) and confirm the ingest fires within seconds: a fresh receipt appears and the run no-ops cleanly with no new rows. launchd StartInterval is distrusted on this machine (nexus-office #284); WatchPaths is a different mechanism, but only a live fire proves it.

## Acceptance

- [ ] Registry row `com.aria.agentdb-requests-ingest` exists with `watch_paths` on the mirror file and a single daily calendar backstop
- [ ] `jobctl sync` generated the plist with `WatchPaths`; the job fires from the watch, not from a 30-minute schedule
- [ ] The schedules.json entry is removed (committed); the runner no longer fires the 30-minute schedule
- [ ] Live fire test passed: a `touch` of the mirror file triggers the ingest within seconds, receipt confirms it, no fake rows added
- [ ] Owner: Nexus Office chat

