Owner: Nexus Office chat

## Goal
Fix the `com.vaults.doctor` fault `internal disk 24% free (&lt;25%)`: run the repo-offload sweep (see storage.md) so the check passes.

### Deadline
2026-12-11T16:00:00-08:00

## Acceptance
- [ ] The cause is fixed and `com.vaults.doctor` runs clean on its next scheduled run (runner status shows rc 0)

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/Vaults/issues/925 legacy body by ariaxhan created 2026-12-11T20:03:04Z, fetched 2026-12-11T22:00Z (body SHA256 39181b03a1bdaf07fa743107bd8931f82f123e3b4b8e81d7ee8abbb0f5e5392b); explicit canonical migration preserves the entire legacy body verbatim

> The scheduled job `com.vaults.doctor` reported a fault (`internal disk 24% free (&lt;25%): run repo-offload sweep, see storage.md`).
> 
> Owner: Nexus Office chat
> 
> Evidence:
> 
> ```
> Doctor check failed; diagnose, fix and verify this check.
> ```
> 
> ## Acceptance
> 
> - [ ] The cause is fixed and `com.vaults.doctor` runs clean on its next scheduled run (runner status shows rc 0)
> 
> &lt;!-- fault-intake:943af9bb1417500a --&gt;

Text SHA256: `39181b03a1bdaf07fa743107bd8931f82f123e3b4b8e81d7ee8abbb0f5e5392b`

## Layer 2 - Engineered instruction

### Do what
Diagnose, fix and verify the doctor disk check: run the repo-offload sweep per storage.md until internal disk free is at or above 25%.

### Done when
`com.vaults.doctor` runs clean on its next scheduled run (runner status shows rc 0).

### Non-goals
- Deleting anything unrecoverable

### Key files
- storage.md

### Constraints
- Use the documented repo-offload sweep

### Prior work

### Route
Repo-offload sweep per storage.md, then confirm the next scheduled doctor run.

### Simplify
Free disk to the 25% floor through the documented sweep.

### Concrete example
Internal disk at 24% free; offload sweep moves inactive repos; next doctor run rc 0.

### Known failure modes
- Doctor reruns before the sweep finishes and still reports &lt;25%

### Who can do it
lane

### Needs GUI session
no - shell sweep and runner status only

### Deadline
2026-12-11T16:00:00-08:00

## Interpretation
Filed by fault-intake from com.vaults.doctor; urgent because disk pressure stalls everything.

### Artifacts

### Evidence
- Doctor check failed; diagnose, fix and verify this check.

### Never contains
- secret or credential values
- unrecoverable deletion

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
````json
{
  "acceptance": [
    {
      "done": false,
      "text": "The cause is fixed and `com.vaults.doctor` runs clean on its next scheduled run (runner status shows rc 0)"
    }
  ],
  "artifacts": [],
  "deadline": "2026-12-11T16:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Doctor check failed; diagnose, fix and verify this check."
  ],
  "goal": "Fix the `com.vaults.doctor` fault `internal disk 24% free (<25%)`: run the repo-offload sweep (see storage.md) so the check passes.",
  "instruction": {
    "constraints": [
      "Use the documented repo-offload sweep"
    ],
    "deadline": "2026-12-11T16:00:00-08:00",
    "do_what": "Diagnose, fix and verify the doctor disk check: run the repo-offload sweep per storage.md until internal disk free is at or above 25%.",
    "done_when": "`com.vaults.doctor` runs clean on its next scheduled run (runner status shows rc 0).",
    "example": "Internal disk at 24% free; offload sweep moves inactive repos; next doctor run rc 0.",
    "key_files": [
      "storage.md"
    ],
    "known_failure_modes": [
      "Doctor reruns before the sweep finishes and still reports <25%"
    ],
    "layer": 2,
    "needs_gui_session": "no - shell sweep and runner status only",
    "non_goals": [
      "Deleting anything unrecoverable"
    ],
    "note": "Migrated 2026-12-11 from the legacy body (verbatim in Layer 1) to carry a deadline in GitHub; substance unchanged.",
    "prior_work": [],
    "route": "Repo-offload sweep per storage.md, then confirm the next scheduled doctor run.",
    "simplify": "Free disk to the 25% floor through the documented sweep.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Filed by fault-intake from com.vaults.doctor; urgent because disk pressure stalls everything.",
  "never_contains": [
    "secret or credential values",
    "unrecoverable deletion"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "https://github.com/ariaxhan/Vaults/issues/925 legacy body by ariaxhan created 2026-12-11T20:03:04Z, fetched 2026-12-11T22:00Z (body SHA256 39181b03a1bdaf07fa743107bd8931f82f123e3b4b8e81d7ee8abbb0f5e5392b); explicit canonical migration preserves the entire legacy body verbatim",
        "text": "The scheduled job `com.vaults.doctor` reported a fault (`internal disk 24% free (<25%): run repo-offload sweep, see storage.md`).\n\nOwner: Nexus Office chat\n\nEvidence:\n\n```\nDoctor check failed; diagnose, fix and verify this check.\n```\n\n## Acceptance\n\n- [ ] The cause is fixed and `com.vaults.doctor` runs clean on its next scheduled run (runner status shows rc 0)\n\n<!-- fault-intake:943af9bb1417500a -->"
      }
    ]
  },
  "title": "Fix com.vaults.doctor: internal disk 24% free (<25%): run repo-offload sweep, see storage.md"
}
````
<!-- /vaults.issue/v1 -->

</details>

