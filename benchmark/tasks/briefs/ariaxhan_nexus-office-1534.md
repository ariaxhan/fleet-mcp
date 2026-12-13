Owner: Nexus Office chat

## Goal
Make a stale git index.lock recoverable automatically so it can never block the runner indefinitely again.

## Approach
Fix the recovery path end to end: restore a working reap for orphaned locks (lsof-checked, never touching a held lock), register the interactive reap hook where it actually fires, and schedule sync-clean so it runs on its own. Prove the fix by re-running the stress test: a stale lock must clear without human action and the runner must resume.

## Acceptance
- [ ] A stale 0-byte index.lock is cleared automatically (reap or scheduled sync-clean) and the runner resumes without human action.
- [ ] The reap path works (not a retired no-op) and the interactive hook is registered where it fires.
- [ ] sync-clean runs on a schedule, not only when invoked by hand.
- [ ] Proved by re-running the git lock stress test end to end on a scratch repo, with a stale lock left by a killed git.

<details>
<summary>Original requests and provenance</summary>

Source: Aria, Nexus Office side chat, 2026-12-07 16:25 PT

> we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it.

Text SHA256: `2d57c845c1fa0e6de63d8a2c2fd91b876b7edf1eb582778016e362308a704b5e`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
The stress test proved the serialization fix works but the recovery story does not. A stale lock's only automated escape is a sync-clean script that nothing schedules. The reap function the design relies on calls a retired no-op, and the hook that would reap for interactive git is not registered anywhere. The #1519 lock sitting 11 days is proof the gap is real.

### Artifacts
- VaultsInternal/_meta/services/vault-git-lock.py (refuses on existing index.lock; --reap retired, exit 75)
- VaultsInternal/_meta/services/git-lock.sh (reap_vault_locks calls retired --reap)
- VaultsInternal/_meta/services/reap-before-git.sh (PreToolUse hook, not registered in any settings.json)
- sync-clean-main.sh (lock guard runs before first git fetch; no launchd job or cron calls it)

### Evidence
- Stress test Dec 7 (scratch repo, Studio): vault-git-lock.py refuses a stale 0-byte lock (exit 75, preserved). reap_vault_locks does NOT remove it (exit 75, preserved) because it calls retired --reap. sync-clean refuses a fresh (&lt;1h) stale lock (exit 1).
- Killed git update-index mid-op left a real 0-byte orphaned index.lock; vault-git-lock.py refuses it, no automated recovery exists.
- 8 concurrent writers through vault-git-lock.py: all exit 0, all 8 commits landed, no exit 128. Control (8 raw writers): 7 of 8 failed exit 128. Serialization holds.
- reap-before-git.sh is not registered in ~/.claude/settings.json, VaultsInternal/.claude/settings.json, or any repo settings.json, so it never fires. Even if it fired, reap_vault_locks calls retired --reap.
- sync-clean has no launchd job, no cron, and no script invokes it. It only reaps locks &gt;1h old, refuses if any git process is running at that instant (git was running in ~20% of samples), and exits 1 with no retry.
- The #1519 lock sat 11 days (Nov 26 to Dec 7) before a human removed it.

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "A stale 0-byte index.lock is cleared automatically (reap or scheduled sync-clean) and the runner resumes without human action."
    },
    {
      "done": false,
      "text": "The reap path works (not a retired no-op) and the interactive hook is registered where it fires."
    },
    {
      "done": false,
      "text": "sync-clean runs on a schedule, not only when invoked by hand."
    },
    {
      "done": false,
      "text": "Proved by re-running the git lock stress test end to end on a scratch repo, with a stale lock left by a killed git."
    }
  ],
  "approach": "Fix the recovery path end to end: restore a working reap for orphaned locks (lsof-checked, never touching a held lock), register the interactive reap hook where it actually fires, and schedule sync-clean so it runs on its own. Prove the fix by re-running the stress test: a stale lock must clear without human action and the runner must resume.",
  "artifacts": [
    "VaultsInternal/_meta/services/vault-git-lock.py (refuses on existing index.lock; --reap retired, exit 75)",
    "VaultsInternal/_meta/services/git-lock.sh (reap_vault_locks calls retired --reap)",
    "VaultsInternal/_meta/services/reap-before-git.sh (PreToolUse hook, not registered in any settings.json)",
    "sync-clean-main.sh (lock guard runs before first git fetch; no launchd job or cron calls it)"
  ],
  "dependencies": [],
  "evidence": [
    "Stress test Dec 7 (scratch repo, Studio): vault-git-lock.py refuses a stale 0-byte lock (exit 75, preserved). reap_vault_locks does NOT remove it (exit 75, preserved) because it calls retired --reap. sync-clean refuses a fresh (<1h) stale lock (exit 1).",
    "Killed git update-index mid-op left a real 0-byte orphaned index.lock; vault-git-lock.py refuses it, no automated recovery exists.",
    "8 concurrent writers through vault-git-lock.py: all exit 0, all 8 commits landed, no exit 128. Control (8 raw writers): 7 of 8 failed exit 128. Serialization holds.",
    "reap-before-git.sh is not registered in ~/.claude/settings.json, VaultsInternal/.claude/settings.json, or any repo settings.json, so it never fires. Even if it fired, reap_vault_locks calls retired --reap.",
    "sync-clean has no launchd job, no cron, and no script invokes it. It only reaps locks >1h old, refuses if any git process is running at that instant (git was running in ~20% of samples), and exits 1 with no retry.",
    "The #1519 lock sat 11 days (Nov 26 to Dec 7) before a human removed it."
  ],
  "goal": "Make a stale git index.lock recoverable automatically so it can never block the runner indefinitely again.",
  "interpretation": "The stress test proved the serialization fix works but the recovery story does not. A stale lock's only automated escape is a sync-clean script that nothing schedules. The reap function the design relies on calls a retired no-op, and the hook that would reap for interactive git is not registered anywhere. The #1519 lock sitting 11 days is proof the gap is real.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Aria, Nexus Office side chat, 2026-12-07 16:25 PT",
      "text": "we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Git lock recovery is broken: reap path is dead, the hook is unregistered, sync-clean has no schedule, so a stale lock can still block the runner indefinitely"
}
```
<!-- /vaults.issue/v1 -->

</details>

