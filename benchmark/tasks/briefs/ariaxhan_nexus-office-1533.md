Owner: Nexus Office chat

## Goal
Optimized Python must not report successful Git stress verification with assertions removed.

## Approach
Fail closed before exercising locks whenever Python __debug__ is false; verify normal and optimized invocations.

## Acceptance
- [ ] PYTHONOPTIMIZE=1 python3.12 scripts/stress_git_locks.py exits nonzero before reporting success.
- [ ] Normal Python invocation still verifies the lock cases.

<details>
<summary>Original requests and provenance</summary>

Source: Aria, Nexus Office side chat, 2026-12-07 16:25 PT; relayed verbatim in ariaxhan/nexus-office#1529

> we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it.

Text SHA256: `2d57c845c1fa0e6de63d8a2c2fd91b876b7edf1eb582778016e362308a704b5e`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
Concrete finding from #1529 stress exercise; implementation and diagnosis are agent findings, separate from the request.

### Artifacts
- docs/stress-exercise.md

### Evidence
- scripts/stress_git_locks.py used assert for its verification; Python optimization removes these checks.
- Guard now returns64 with git-lock stress requires assertions; disable PYTHONOPTIMIZE and -O.
- Normal invocation passed: output/stress-1529/git-locks-final.json.

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "PYTHONOPTIMIZE=1 python3.12 scripts/stress_git_locks.py exits nonzero before reporting success."
    },
    {
      "done": false,
      "text": "Normal Python invocation still verifies the lock cases."
    }
  ],
  "approach": "Fail closed before exercising locks whenever Python __debug__ is false; verify normal and optimized invocations.",
  "artifacts": [
    "docs/stress-exercise.md"
  ],
  "dependencies": [],
  "evidence": [
    "scripts/stress_git_locks.py used assert for its verification; Python optimization removes these checks.",
    "Guard now returns64 with git-lock stress requires assertions; disable PYTHONOPTIMIZE and -O.",
    "Normal invocation passed: output/stress-1529/git-locks-final.json."
  ],
  "goal": "Optimized Python must not report successful Git stress verification with assertions removed.",
  "interpretation": "Concrete finding from #1529 stress exercise; implementation and diagnosis are agent findings, separate from the request.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Aria, Nexus Office side chat, 2026-12-07 16:25 PT; relayed verbatim in ariaxhan/nexus-office#1529",
      "text": "we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Refuse stress tests when Python disables assertions"
}
```
<!-- /vaults.issue/v1 -->

</details>

