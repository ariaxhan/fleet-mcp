## Layer 1 - Source record (verbatim)

Source: runner task ariaxhan/nexus-office#buzz: escalation ladder steps 1-12

> buzz watch: relay returned 502 Bad Gateway


<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "schema": "vaults.issue/v1",
  "title": "Self-heal: unblock ariaxhan/nexus-office#buzz",
  "owner": "user",
  "goal": "Remove the blocker that keeps ariaxhan/nexus-office#buzz from running (buzz watch: relay returned 502 Bad Gateway): fix its cause or apply a fallback, so ariaxhan/nexus-office#buzz proceeds on its next attempt.",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "text": "buzz watch: relay returned 502 Bad Gateway",
        "source": "runner task ariaxhan/nexus-office#buzz: escalation ladder steps 1-12"
      }
    ]
  },
  "instruction": {
    "layer": 2,
    "note": "Runner self-heal interpretation of the failure.",
    "do_what": "Remove the blocker that keeps ariaxhan/nexus-office#buzz from running (buzz watch: relay returned 502 Bad Gateway): fix its cause or apply a fallback, so ariaxhan/nexus-office#buzz proceeds on its next attempt.",
    "done_when": "ariaxhan/nexus-office#buzz is no longer blocked by this cause and runs to done.",
    "who_can_do_it": "lane",
    "deadline": "2026-12-13T00:57:15.599598+00:00",
    "non_goals": [
      "Do not do dependent tasks' work.",
      "Do not mark the broken thing fixed without fixing its cause."
    ],
    "key_files": [],
    "constraints": [
      "Preserve task and attempt evidence."
    ],
    "prior_work": [
      "ariaxhan/nexus-office#buzz exhausted the escalation ladder."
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
    "runner task ariaxhan/nexus-office#buzz: escalation ladder steps 1-12"
  ],
  "dependencies": [],
  "deadline": "2026-12-13T00:57:15.599598+00:00",
  "acceptance": [
    {
      "text": "ariaxhan/nexus-office#buzz is no longer blocked by this cause and runs to done.",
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

Remove the blocker that keeps ariaxhan/nexus-office#buzz from running (buzz watch: relay returned 502 Bad Gateway): fix its cause or apply a fallback, so ariaxhan/nexus-office#buzz proceeds on its next attempt.

### Done when

ariaxhan/nexus-office#buzz is no longer blocked by this cause and runs to done.

### Who can do it

lane

### Needs GUI session

no - self-heal repair runs in a headless lane; no keychain or screen needed

### Deadline

2026-12-13T00:57:15.599598+00:00

