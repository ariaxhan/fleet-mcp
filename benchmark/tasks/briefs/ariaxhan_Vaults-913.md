Owner: Nexus Office chat

## Goal
Fix the `com.nexus.agentdb-checks` fault `regression`: diagnose the failing AgentDB regression check, fix and re-prove it.

### Deadline
2026-12-12T09:00:00-08:00

## Acceptance
- [ ] The cause is fixed and `com.nexus.agentdb-checks` runs clean on its next scheduled run (runner status shows rc 0)

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/Vaults/issues/913 legacy body by ariaxhan created 2026-12-09T17:15:07Z, fetched 2026-12-11T22:00Z (body SHA256 bd5347f9f5d5078e852d4ed5013a178e79dfffd358b8372c75eb683ee9ffd2ea); explicit canonical migration preserves the entire legacy body verbatim

> The scheduled job `com.nexus.agentdb-checks` reported a fault (`regression`).
> 
> Owner: Nexus Office chat
> 
> Evidence:
> 
> ```
> AgentDB regression checks failed (rc=1); diagnose the failing check, fix and re-prove it.
> ```
> 
> ## Acceptance
> 
> - [ ] The cause is fixed and `com.nexus.agentdb-checks` runs clean on its next scheduled run (runner status shows rc 0)
> 
> &lt;!-- fault-intake:da0fddfc0d8b7d1d --&gt;
> 
> ### Who can do it
> 
> lane
> 

Text SHA256: `bd5347f9f5d5078e852d4ed5013a178e79dfffd358b8372c75eb683ee9ffd2ea`

## Layer 2 - Engineered instruction

### Do what
Diagnose the failing AgentDB regression check (rc=1), fix the cause and re-prove it.

### Done when
`com.nexus.agentdb-checks` runs clean on its next scheduled run (runner status shows rc 0).

### Non-goals
- Weakening or skipping the regression check to get a pass

### Key files

### Constraints

### Prior work

### Route
Read the job log, reproduce the failing check, fix the owning code or config.

### Simplify
Make the one failing check pass for a real reason.

### Concrete example
agentdb-checks rc=1 on a regression check; fix; next scheduled run rc 0.

### Known failure modes
- Passing check that hides a broken outcome

### Who can do it
lane

### Needs GUI session
no - job logs and CLI checks only

### Deadline
2026-12-12T09:00:00-08:00

## Interpretation
Filed by fault-intake from com.nexus.agentdb-checks.

### Artifacts

### Evidence
- AgentDB regression checks failed (rc=1); diagnose the failing check, fix and re-prove it.

### Never contains
- secret or credential values

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
````json
{
  "acceptance": [
    {
      "done": false,
      "text": "The cause is fixed and `com.nexus.agentdb-checks` runs clean on its next scheduled run (runner status shows rc 0)"
    }
  ],
  "artifacts": [],
  "deadline": "2026-12-12T09:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "AgentDB regression checks failed (rc=1); diagnose the failing check, fix and re-prove it."
  ],
  "goal": "Fix the `com.nexus.agentdb-checks` fault `regression`: diagnose the failing AgentDB regression check, fix and re-prove it.",
  "instruction": {
    "constraints": [],
    "deadline": "2026-12-12T09:00:00-08:00",
    "do_what": "Diagnose the failing AgentDB regression check (rc=1), fix the cause and re-prove it.",
    "done_when": "`com.nexus.agentdb-checks` runs clean on its next scheduled run (runner status shows rc 0).",
    "example": "agentdb-checks rc=1 on a regression check; fix; next scheduled run rc 0.",
    "key_files": [],
    "known_failure_modes": [
      "Passing check that hides a broken outcome"
    ],
    "layer": 2,
    "needs_gui_session": "no - job logs and CLI checks only",
    "non_goals": [
      "Weakening or skipping the regression check to get a pass"
    ],
    "note": "Migrated 2026-12-11 from the legacy body (verbatim in Layer 1) to carry a deadline in GitHub; substance unchanged.",
    "prior_work": [],
    "route": "Read the job log, reproduce the failing check, fix the owning code or config.",
    "simplify": "Make the one failing check pass for a real reason.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Filed by fault-intake from com.nexus.agentdb-checks.",
  "never_contains": [
    "secret or credential values"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "https://github.com/ariaxhan/Vaults/issues/913 legacy body by ariaxhan created 2026-12-09T17:15:07Z, fetched 2026-12-11T22:00Z (body SHA256 bd5347f9f5d5078e852d4ed5013a178e79dfffd358b8372c75eb683ee9ffd2ea); explicit canonical migration preserves the entire legacy body verbatim",
        "text": "The scheduled job `com.nexus.agentdb-checks` reported a fault (`regression`).\n\nOwner: Nexus Office chat\n\nEvidence:\n\n```\nAgentDB regression checks failed (rc=1); diagnose the failing check, fix and re-prove it.\n```\n\n## Acceptance\n\n- [ ] The cause is fixed and `com.nexus.agentdb-checks` runs clean on its next scheduled run (runner status shows rc 0)\n\n<!-- fault-intake:da0fddfc0d8b7d1d -->\n\n### Who can do it\n\nlane\n"
      }
    ]
  },
  "title": "Fix com.nexus.agentdb-checks: regression"
}
````
<!-- /vaults.issue/v1 -->

</details>

