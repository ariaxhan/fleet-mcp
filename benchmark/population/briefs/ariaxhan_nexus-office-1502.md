Owner: Nexus Office chat - Studio fix lane (door / Serve / client surfaces).

## Goal
[watchdog-fix:loopback-down] Office door process SIGSTOPped into a wedged state; jobrun held a stopped child that reset all connections

## Approach
Restore intake eligibility using the existing completion criteria below; preserve the original scope and evidence verbatim.

## Acceptance
- [ ] the door stays up and serving with no stopped/wedged child across restarts; /api/health answers ok:true with a fresh snapshot through the phone path (both Serve forms) after a fresh kickstart cycle; and jobrun notices and recovers a stopped child, or the stop source is found and removed.

<details>
<summary>Original requests and provenance</summary>

Source: https://github.com/ariaxhan/nexus-office/issues/1502 legacy issue body; preserved verbatim during nexus-office#1538 intake repair, 2026-12-07. Original author message locator unavailable.

> Defect: the office door process entered a stopped (SIGSTOP) state while alive and holding its listen socket, so it reset every new connection until a kickstart restarted it. jobrun held the stopped child indefinitely and did not recover it on its own.
> 
> Evidence (incident 2026-12-05-1, all times PST Dec 5 2026 unless noted):
> - Poller 20:27:47 (04:27:47Z): loopback HTTP 503, phone_vm/phone_mb 503, signature loopback_down, 1 consecutive check.
> - jobrun wrapper PID 98767 started 20:27:42; child python serve.py PID 98877 started 20:27:48. The poll caught the startup window: snapshot_at 04:27:48Z, built 1 second after the poll.
> - 20:28:12: loopback 200 ok:true, snapshot age 24s, revision 2780193af692373f9cda269a7754d0e5c7f0d297. Door serving normally.
> - ~20:29:25 and ~20:29:40: loopback curl failed twice, connection refused/reset by peer (curl rc 7). Phone path 502 on both forms (Studio-side Serve curl: timeout, then 502; MacBook form: 502).
> - 20:30:00: child 98877 still alive, ps state T (stopped), 0.0% CPU, elapsed 02:27. lsof shows it still holds LISTEN on 127.0.0.1:8790. Runlog last write 20:28:14; no request served after that. New connections RST once the accept backlog filled.
> - Err log: previous child 97205 "Killed: 9"; launchctl LastExitStatus was 35072 (137, SIGKILL) before the kickstart. So the prior generation was SIGKILLed and this one SIGSTOPped; something is signaling door children. The signal sender is unknown.
> - Serve binding verified against the recorded good state, no drift: https://office.tail4f309a.ts.net proxy http://127.0.0.1:8790; node office 100.103.163.76. Registry OFFICE_TRUSTED_HOSTS still includes office.tail4f309a.ts.net. The phone 502s were downstream of the stopped backend, not a Serve config fault.
> - Repair applied by the watchdog (one permitted kickstart this incident): launchctl kickstart -k gui/501/com.aria.office-serve at ~20:30. Recovered: new job PID 8384, child 8613 state S, loopback 200 ok:true snapshot age 31s at 04:31:27Z, phone via Studio-side Serve 200 ok:true same snapshot/revision, phone via MacBook 200 ok:true same snapshot/revision at 04:31:40Z.
> - Secondary observation, same runlog, same day: 5 failed starts with ModuleNotFoundError: No module named 'runner_sdk' (serve.py line 73 -&gt; office_api -&gt; office_archive_reply -&gt; office_ask -&gt; runner.accounts -&gt; runner.sdk_binding), each followed by "jobrun exit 1", before a successful start at 04:21:34Z. The two starts after that (04:21:34Z, 04:27:48Z) imported fine. Whether the import failure shares a cause with the stop is unknown; the fix lane should determine that from the runlog at ~/Library/Application Support/nexus-jobs/logs/com.aria.office-serve.log.
> 
> Owner: Nexus Office chat - Studio fix lane (door / Serve / client surfaces).
> 
> Completion surface: the door stays up and serving with no stopped/wedged child across restarts; /api/health answers ok:true with a fresh snapshot through the phone path (both Serve forms) after a fresh kickstart cycle; and jobrun notices and recovers a stopped child, or the stop source is found and removed.
> 
> Stall: no fix dispatched - the all-issues hygiene watch (every 4h) verifies this issue on its surface and acts in the run that finds it stalled.

Text SHA256: `2af7a7824dd3319d547d3ce5b0c8a186d805eda3ca1163aa2a7a775116950757`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
Format-only intake backfill: existing Completion surface or Acceptance prose becomes unchecked acceptance. Original body remains authoritative scope and evidence; no new implementation or publishing authority.

### Artifacts

### Evidence
- Intake repair: https://github.com/ariaxhan/nexus-office/issues/1538

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "the door stays up and serving with no stopped/wedged child across restarts; /api/health answers ok:true with a fresh snapshot through the phone path (both Serve forms) after a fresh kickstart cycle; and jobrun notices and recovers a stopped child, or the stop source is found and removed."
    }
  ],
  "approach": "Restore intake eligibility using the existing completion criteria below; preserve the original scope and evidence verbatim.",
  "artifacts": [],
  "dependencies": [],
  "evidence": [
    "Intake repair: https://github.com/ariaxhan/nexus-office/issues/1538"
  ],
  "goal": "[watchdog-fix:loopback-down] Office door process SIGSTOPped into a wedged state; jobrun held a stopped child that reset all connections",
  "interpretation": "Format-only intake backfill: existing Completion surface or Acceptance prose becomes unchecked acceptance. Original body remains authoritative scope and evidence; no new implementation or publishing authority.",
  "owner": "Nexus Office chat - Studio fix lane (door / Serve / client surfaces).",
  "requests": [
    {
      "source": "https://github.com/ariaxhan/nexus-office/issues/1502 legacy issue body; preserved verbatim during nexus-office#1538 intake repair, 2026-12-07. Original author message locator unavailable.",
      "text": "Defect: the office door process entered a stopped (SIGSTOP) state while alive and holding its listen socket, so it reset every new connection until a kickstart restarted it. jobrun held the stopped child indefinitely and did not recover it on its own.\n\nEvidence (incident 2026-12-05-1, all times PST Dec 5 2026 unless noted):\n- Poller 20:27:47 (04:27:47Z): loopback HTTP 503, phone_vm/phone_mb 503, signature loopback_down, 1 consecutive check.\n- jobrun wrapper PID 98767 started 20:27:42; child python serve.py PID 98877 started 20:27:48. The poll caught the startup window: snapshot_at 04:27:48Z, built 1 second after the poll.\n- 20:28:12: loopback 200 ok:true, snapshot age 24s, revision 2780193af692373f9cda269a7754d0e5c7f0d297. Door serving normally.\n- ~20:29:25 and ~20:29:40: loopback curl failed twice, connection refused/reset by peer (curl rc 7). Phone path 502 on both forms (Studio-side Serve curl: timeout, then 502; MacBook form: 502).\n- 20:30:00: child 98877 still alive, ps state T (stopped), 0.0% CPU, elapsed 02:27. lsof shows it still holds LISTEN on 127.0.0.1:8790. Runlog last write 20:28:14; no request served after that. New connections RST once the accept backlog filled.\n- Err log: previous child 97205 \"Killed: 9\"; launchctl LastExitStatus was 35072 (137, SIGKILL) before the kickstart. So the prior generation was SIGKILLed and this one SIGSTOPped; something is signaling door children. The signal sender is unknown.\n- Serve binding verified against the recorded good state, no drift: https://office.tail4f309a.ts.net proxy http://127.0.0.1:8790; node office 100.103.163.76. Registry OFFICE_TRUSTED_HOSTS still includes office.tail4f309a.ts.net. The phone 502s were downstream of the stopped backend, not a Serve config fault.\n- Repair applied by the watchdog (one permitted kickstart this incident): launchctl kickstart -k gui/501/com.aria.office-serve at ~20:30. Recovered: new job PID 8384, child 8613 state S, loopback 200 ok:true snapshot age 31s at 04:31:27Z, phone via Studio-side Serve 200 ok:true same snapshot/revision, phone via MacBook 200 ok:true same snapshot/revision at 04:31:40Z.\n- Secondary observation, same runlog, same day: 5 failed starts with ModuleNotFoundError: No module named 'runner_sdk' (serve.py line 73 -> office_api -> office_archive_reply -> office_ask -> runner.accounts -> runner.sdk_binding), each followed by \"jobrun exit 1\", before a successful start at 04:21:34Z. The two starts after that (04:21:34Z, 04:27:48Z) imported fine. Whether the import failure shares a cause with the stop is unknown; the fix lane should determine that from the runlog at ~/Library/Application Support/nexus-jobs/logs/com.aria.office-serve.log.\n\nOwner: Nexus Office chat - Studio fix lane (door / Serve / client surfaces).\n\nCompletion surface: the door stays up and serving with no stopped/wedged child across restarts; /api/health answers ok:true with a fresh snapshot through the phone path (both Serve forms) after a fresh kickstart cycle; and jobrun notices and recovers a stopped child, or the stop source is found and removed.\n\nStall: no fix dispatched - the all-issues hygiene watch (every 4h) verifies this issue on its surface and acts in the run that finds it stalled."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "[watchdog-fix:loopback-down] Office door process SIGSTOPped into a wedged state; jobrun held a stopped child that reset all connections"
}
```
<!-- /vaults.issue/v1 -->

</details>
