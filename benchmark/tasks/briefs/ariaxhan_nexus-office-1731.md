## Layer 1 - Source record (verbatim)

Source: runner health_records kind=infra dependency=disk

> disk probe failed: 


<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "schema": "vaults.issue/v1",
  "title": "Self-heal: repair runner dependency disk",
  "owner": "aria",
  "goal": "Restore the runner dependency disk: its probe `/Users/slowember/.local/bin/python3.12 -c import shutil,sys;u=shutil.disk_usage('/System/Volumes/Data');sys.exit(0 if u.free/u.total>=0.25 else 1)` fails and 3 automatic repair(s) did not bring it back.",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "text": "disk probe failed: ",
        "source": "runner health_records kind=infra dependency=disk"
      }
    ]
  },
  "instruction": {
    "layer": 2,
    "note": "Runner self-heal interpretation of the failure.",
    "do_what": "Restore the runner dependency disk: its probe `/Users/slowember/.local/bin/python3.12 -c import shutil,sys;u=shutil.disk_usage('/System/Volumes/Data');sys.exit(0 if u.free/u.total>=0.25 else 1)` fails and 3 automatic repair(s) did not bring it back.",
    "done_when": "The probe `/Users/slowember/.local/bin/python3.12 -c import shutil,sys;u=shutil.disk_usage('/System/Volumes/Data');sys.exit(0 if u.free/u.total>=0.25 else 1)` exits 0 on the runner host.",
    "who_can_do_it": "lane",
    "deadline": "2026-12-12T04:15:11.190698+00:00",
    "non_goals": [
      "Do not do dependent tasks' work.",
      "Do not mark the broken thing fixed without fixing its cause."
    ],
    "key_files": [],
    "constraints": [
      "Preserve task and attempt evidence."
    ],
    "prior_work": [
      "3 automatic repair(s) ran without success."
    ],
    "route": "ariaxhan/nexus-office",
    "simplify": "Fix the cause with the smallest complete change.",
    "example": "After the fix, the failing check passes on its next run.",
    "known_failure_modes": [
      "Retrying without fixing the cause repeats the failure."
    ],
    "needs_gui_session": "no - self-heal repair runs in a headless lane; no keychain or screen needed"
  },
  "interpretation": "A broken dependency stalls the work on it; repairing it unblocks that work.",
  "artifacts": [],
  "evidence": [
    "runner health_records kind=infra dependency=disk"
  ],
  "dependencies": [],
  "deadline": "2026-12-12T04:15:11.190698+00:00",
  "acceptance": [
    {
      "text": "The probe `/Users/slowember/.local/bin/python3.12 -c import shutil,sys;u=shutil.disk_usage('/System/Volumes/Data');sys.exit(0 if u.free/u.total>=0.25 else 1)` exits 0 on the runner host.",
      "done": false
    }
  ],
  "never_contains": [
    "Secrets, credentials, or invented user requests."
  ]
}
```
<!-- /vaults.issue/v1 -->

</details>

## Layer 2 - Engineered instruction

### Do what

Restore the runner dependency disk: its probe `/Users/slowember/.local/bin/python3.12 -c import shutil,sys;u=shutil.disk_usage('/System/Volumes/Data');sys.exit(0 if u.free/u.total>=0.25 else 1)` fails and 3 automatic repair(s) did not bring it back.

### Done when

The probe `/Users/slowember/.local/bin/python3.12 -c import shutil,sys;u=shutil.disk_usage('/System/Volumes/Data');sys.exit(0 if u.free/u.total>=0.25 else 1)` exits 0 on the runner host.

### Who can do it

lane

### Needs GUI session

no - self-heal repair runs in a headless lane; no keychain or screen needed

### Deadline

2026-12-12T04:15:11.190698+00:00

