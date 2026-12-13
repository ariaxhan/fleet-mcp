com.nexus.sustained-metrics-435 is failing rc=2 on every 30-minute tick — 3 consecutive failures — and the job is no longer resolvable through jobctl.

Evidence (verified live on the Studio, 2026-11-16 ~14:00 PT):
- Receipts (`~/Library/Application Support/nexus-jobs/state/receipts.jsonl`): rc=2, ok=false, 10s each, note "runner", at 2026-11-16T20:48:19Z, 21:18:29Z, 21:48:41Z. Same job ran rc=0 earlier today (02:54, 03:24, 03:54Z).
- Error log (`~/Library/Logs/nexus-jobs/com.nexus.sustained-metrics-435.err.log`): `jobctl resolve exited 0: error: /Users/slowember/Library/Application Support/nexus-jobs/registry.jsonl:96: state must be enabled|retired, got 'disabled'`
- The registry as it stands does NOT match that error: 51 lines / 35 jobs, zero rows with a state outside enabled|retired, no `sustained-metrics` entry at all, no line 96, unchanged since 2026-11-15 20:59:07 PST. The error text is stale or refers to a state jobctl no longer sees.
- `jobctl resolve com.nexus.sustained-metrics-435` run live returns rc=4 with no output — the job is not resolvable. No plist in ~/Library/LaunchAgents and no launchctl entry for it.
- Second err-log line: `jobrun: child setpgid (35229 to 35229): Operation not permitted` (secondary; may be noise).

Likely shape: a legacy nexus-jobs scheduled job whose registry entry is gone (never migrated / removed in the cutover), while something — the runner, per the receipt note — still invokes it every 30 minutes and fails at resolve. Fix is either re-register the job properly with a valid state, or retire/remove its schedule so it stops failing every tick. Do not just silence the receipt.

## Acceptance
- [ ] com.nexus.sustained-metrics-435 either runs rc=0 on its schedule or is retired/removed so no new rc=2 receipts appear for 2 consecutive ticks
- [ ] The resolve error is explained on this issue (which registry state it hit, or why the entry is absent)

