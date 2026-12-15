## Layer 1 - Source record (verbatim)

Source: runner health.check (runner_stuck)

> lock-dead-pid nexus-office-71bcbc522995.lock: held by dead pid 45180


<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "schema": "vaults.issue/v1",
  "title": "Self-heal: repair stuck runner",
  "owner": "aria",
  "goal": "Fix what makes the runner stuck: lock-dead-pid nexus-office-71bcbc522995.lock: held by dead pid 45180",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "text": "lock-dead-pid nexus-office-71bcbc522995.lock: held by dead pid 45180",
        "source": "runner health.check (runner_stuck)"
      }
    ]
  },
  "instruction": {
    "layer": 2,
    "note": "Runner self-heal interpretation of the failure.",
    "do_what": "Fix what makes the runner stuck: lock-dead-pid nexus-office-71bcbc522995.lock: held by dead pid 45180",
    "done_when": "The next runner health check reports no stuck condition.",
    "who_can_do_it": "lane",
    "deadline": "2026-12-13T16:29:23.585342+00:00",
    "non_goals": [
      "Do not do dependent tasks' work.",
      "Do not mark the broken thing fixed without fixing its cause."
    ],
    "key_files": [],
    "constraints": [
      "Preserve task and attempt evidence."
    ],
    "prior_work": [
      "The runner health check reported it stuck."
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
    "runner health.check (runner_stuck)"
  ],
  "dependencies": [],
  "deadline": "2026-12-13T16:29:23.585342+00:00",
  "acceptance": [
    {
      "text": "The next runner health check reports no stuck condition.",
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

Fix what makes the runner stuck: lock-dead-pid nexus-office-71bcbc522995.lock: held by dead pid 45180

### Done when

The next runner health check reports no stuck condition.

### Who can do it

lane

### Needs GUI session

no - self-heal repair runs in a headless lane; no keychain or screen needed

### Deadline

2026-12-13T16:29:23.585342+00:00

