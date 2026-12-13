## Layer 1 - Source record (verbatim)

Source: runner attempts for ariaxhan/Vaults#917 (task_id=1602): stop summary

> waits on ariaxhan/Vaults#930


Source: runner attempts for ariaxhan/Vaults#917 (task_id=1602): identical failure evidence 1

> waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930


Source: runner attempts for ariaxhan/Vaults#917 (task_id=1602): identical failure evidence 2

> waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930


Source: runner attempts for ariaxhan/Vaults#917 (task_id=1602): identical failure evidence 3

> waits on ariaxhan/Vaults#930


<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "schema": "vaults.issue/v1",
  "title": "Root cause: ariaxhan/Vaults#917 failed 3 times the same way (blocker)",
  "owner": "aria",
  "goal": "Fix the cause of the repeated blocker failure on ariaxhan/Vaults#917.",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "text": "waits on ariaxhan/Vaults#930",
        "source": "runner attempts for ariaxhan/Vaults#917 (task_id=1602): stop summary"
      },
      {
        "text": "waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930",
        "source": "runner attempts for ariaxhan/Vaults#917 (task_id=1602): identical failure evidence 1"
      },
      {
        "text": "waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930",
        "source": "runner attempts for ariaxhan/Vaults#917 (task_id=1602): identical failure evidence 2"
      },
      {
        "text": "waits on ariaxhan/Vaults#930",
        "source": "runner attempts for ariaxhan/Vaults#917 (task_id=1602): identical failure evidence 3"
      }
    ]
  },
  "instruction": {
    "layer": 2,
    "note": "Runner-generated interpretation of the verbatim stop evidence.",
    "do_what": "Fix the cause of the repeated blocker failure on ariaxhan/Vaults#917.",
    "done_when": "The failure cause is fixed and ariaxhan/Vaults#917 is requeued by a person.",
    "who_can_do_it": "lane",
    "deadline": "2026-12-15T02:35:15.853723+00:00",
    "non_goals": [
      "Do not bypass the stop or merely repeat the failing attempt."
    ],
    "key_files": [],
    "constraints": [
      "Preserve task and attempt evidence."
    ],
    "prior_work": [
      "ariaxhan/Vaults#917 exhausted its identical-failure budget."
    ],
    "route": "ariaxhan/Vaults",
    "simplify": "Fix the cause with the smallest complete change.",
    "example": "After the fix, the failed check for ariaxhan/Vaults#917 passes.",
    "known_failure_modes": [
      "Requeuing without fixing the cause repeats the failure."
    ],
    "needs_gui_session": "no - root-cause repair runs in a headless lane; no keychain or screen needed"
  },
  "interpretation": "The repeated stop evidence requires a root-cause repair before another attempt.",
  "artifacts": [],
  "evidence": [
    "runner attempts for ariaxhan/Vaults#917 (task_id=1602)"
  ],
  "dependencies": [],
  "deadline": "2026-12-15T02:35:15.853723+00:00",
  "acceptance": [
    {
      "text": "The failure cause is fixed and ariaxhan/Vaults#917 is requeued by a person.",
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

Fix the cause of the repeated blocker failure on ariaxhan/Vaults#917.

### Done when

The failure cause is fixed and ariaxhan/Vaults#917 is requeued by a person.

### Who can do it

lane

### Needs GUI session

no - root-cause repair runs in a headless lane; no keychain or screen needed

### Deadline

2026-12-15T02:35:15.853723+00:00

