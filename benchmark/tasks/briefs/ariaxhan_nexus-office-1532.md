Owner: Nexus Office chat

## Goal
Concurrent Xcode builds can fail the recurring stress exercise before tests run.

## Approach
Use a unique DerivedData directory for every exercise run; preserve the original failure and successful isolated run.

## Acceptance
- [ ] Every exercise native test command uses its own DerivedData directory.
- [ ] Concurrent builds do not share the exercise build database.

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
- #1529: /tmp/nexus-1529-state-tests.log line34: unable to attach DB ... build.db: database is locked.
- Isolated rerun passed: /tmp/nexus-1529-state-tests-isolated.log.
- Repair implemented in runner/stress_exercise.py run_command.

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "Every exercise native test command uses its own DerivedData directory."
    },
    {
      "done": false,
      "text": "Concurrent builds do not share the exercise build database."
    }
  ],
  "approach": "Use a unique DerivedData directory for every exercise run; preserve the original failure and successful isolated run.",
  "artifacts": [
    "docs/stress-exercise.md"
  ],
  "dependencies": [],
  "evidence": [
    "#1529: /tmp/nexus-1529-state-tests.log line34: unable to attach DB ... build.db: database is locked.",
    "Isolated rerun passed: /tmp/nexus-1529-state-tests-isolated.log.",
    "Repair implemented in runner/stress_exercise.py run_command."
  ],
  "goal": "Concurrent Xcode builds can fail the recurring stress exercise before tests run.",
  "interpretation": "Concrete finding from #1529 stress exercise; implementation and diagnosis are agent findings, separate from the request.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Aria, Nexus Office side chat, 2026-12-07 16:25 PT; relayed verbatim in ariaxhan/nexus-office#1529",
      "text": "we had issues with git lock stuff, stress test it to verify the fix actually works. same thing across the system. file a nexus wide stress test to identify potential issues, run edge cases, and overall stablize the system. this includes looking in detail at all the logs and records we have and seeing where we can use the data to improve the system. and this should be a regularly scheduled exercise, including prompt injection and hacking kind of tests too. red team the fuck out of it."
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Keep recurring Office tests out of shared Xcode build databases"
}
```
<!-- /vaults.issue/v1 -->

</details>

