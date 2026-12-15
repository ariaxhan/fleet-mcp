## Layer 1 - Source record (verbatim)

Source: runner task 1602 for ariaxhan/Vaults#917: state running

> waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930


<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "schema": "vaults.issue/v1",
  "title": "Self-heal: unblock ariaxhan/Vaults#917",
  "owner": "aria",
  "goal": "Remove the blocker that keeps ariaxhan/Vaults#917 from running (waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930): fix its cause or apply a fallback, so ariaxhan/Vaults#917 proceeds on its next attempt.",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "text": "waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930",
        "source": "runner task 1602 for ariaxhan/Vaults#917: state running"
      }
    ]
  },
  "instruction": {
    "layer": 2,
    "note": "Runner self-heal interpretation of the failure.",
    "do_what": "Remove the blocker that keeps ariaxhan/Vaults#917 from running (waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930): fix its cause or apply a fallback, so ariaxhan/Vaults#917 proceeds on its next attempt.",
    "done_when": "ariaxhan/Vaults#917 is no longer blocked by this cause and runs to done.",
    "who_can_do_it": "lane",
    "deadline": "2026-12-13T02:56:02.165290+00:00",
    "non_goals": [
      "Do not do dependent tasks' work.",
      "Do not mark the broken thing fixed without fixing its cause."
    ],
    "key_files": [],
    "constraints": [
      "Preserve task and attempt evidence."
    ],
    "prior_work": [
      "ariaxhan/Vaults#917 entered a hold with no fix in flight."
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
    "runner task 1602 for ariaxhan/Vaults#917: state running"
  ],
  "dependencies": [],
  "deadline": "2026-12-13T02:56:02.165290+00:00",
  "acceptance": [
    {
      "text": "ariaxhan/Vaults#917 is no longer blocked by this cause and runs to done.",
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

Remove the blocker that keeps ariaxhan/Vaults#917 from running (waits on ariaxhan/Vaults#929 and ariaxhan/Vaults#930): fix its cause or apply a fallback, so ariaxhan/Vaults#917 proceeds on its next attempt.

### Done when

ariaxhan/Vaults#917 is no longer blocked by this cause and runs to done.

### Who can do it

lane

### Needs GUI session

no - self-heal repair runs in a headless lane; no keychain or screen needed

### Deadline

2026-12-13T02:56:02.165290+00:00

