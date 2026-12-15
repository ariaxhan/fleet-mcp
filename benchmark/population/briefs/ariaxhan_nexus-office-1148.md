Owner: Nexus Office chat

## Goal
The digest-reader’s daily eval-design applications have a standing home as comments on this thread; no code changes are requested here.

### Deadline
2027-12-31T10:00:00-08:00

## Acceptance
- [ ] The thread remains the standing home for digest-reader eval-design applications, with one comment per run and no code changes requested or dispatched from this issue.

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/nexus-office/issues/1148

> Standing thread for the nexus-digest-reader's eval-design applications from the daily Nexus briefings.
> 
> Successor to nexus-office #764, deleted in the Nov 15 runner-cutover cleanup (deliberate cutover cleanup, not a rogue deletion).
> 
> How it works: each digest-reader run posts one comment with that day's research applications for the verification-by-execution eval work. No code changes are requested here; these are test/design items for the evals.
> 
> This is a standing comment thread, NOT a runner task. It carries no Acceptance section by design — do not add one, and do not dispatch a fix lane to it. The roadmap label keeps it out of runner intake.

Text SHA256: `92684487a00b68a283a3fe2bcf2acf94b4c13edba80c090d363db318e2a7e241`

## Layer 2 - Engineered instruction

### Do what
Keep this issue as the standing comment thread for the nexus-digest-reader’s eval-design applications: each digest-reader run posts one comment with that day’s research applications for the verification-by-execution eval work. No code changes are requested here.

### Done when
The thread keeps receiving one digest-reader comment per run, and no code change is requested or dispatched from this issue.

### Non-goals
- Do not request code changes here
- Do not dispatch a fix lane to this thread

### Key files
- nexus-office #764 (predecessor, deleted in the Nov 15 runner-cutover cleanup)

### Constraints
- Standing comment thread, not a runner task
- No code work is dispatched from this issue (runner:off label stays)

### Prior work
- nexus-office #764 (deleted in the Nov 15 runner-cutover cleanup; deliberate, not rogue)

### Route
digest-reader posts one comment per run on this thread; no lane dispatch.

### Simplify
Exempt. This is a standing thread; there is nothing to delete.

### Concrete example
Each digest-reader run posts one comment with that day’s research applications for the verification-by-execution eval work.

### Known failure modes
- Treating this thread as a code task and dispatching a fix lane to it

### Who can do it
lane

### Deadline
2027-12-31T10:00:00-08:00

## Interpretation
Standing comment thread, not a runner task: each digest-reader run posts one comment with that day’s research applications for the verification-by-execution eval work. This record is the format migration Aria ordered Dec 8 (every issue in the v2 format); it changes format only. The runner:off label stays, so no lane is dispatched to this thread, and the Acceptance below records the standing-thread condition, not a code task. The deadline is a format-required review date for a thread with no end date, not a due date.

### Artifacts
- nexus-office #764 (predecessor thread, deleted in the Nov 15 runner-cutover cleanup; deliberate, not rogue)

### Evidence
- Body verbatim: standing thread for the nexus-digest-reader’s eval-design applications from the daily Nexus briefings; successor to nexus-office #764, deleted in the Nov 15 runner-cutover cleanup (deliberate cutover cleanup, not a rogue deletion).
- Body verbatim: each digest-reader run posts one comment with that day’s research applications for the verification-by-execution eval work; no code changes are requested here; these are test/design items for the evals.
- Body verbatim: this is a standing comment thread, NOT a runner task; the roadmap label keeps it out of runner intake. Labels on file: aria, runner:off, runner:needs-human. The runner:off label is preserved by this migration (publish does not touch labels), so dispatch exclusion is unchanged.
- Deadline: no end date exists in the record for a standing thread; 2027-12-31 is a format-required review date, explicitly not a due date or urgency.

### Never contains
- A code change request
- A fix-lane dispatch
- A claim that this thread is a runner task

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "The thread remains the standing home for digest-reader eval-design applications, with one comment per run and no code changes requested or dispatched from this issue."
    }
  ],
  "artifacts": [
    "nexus-office #764 (predecessor thread, deleted in the Nov 15 runner-cutover cleanup; deliberate, not rogue)"
  ],
  "deadline": "2027-12-31T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Body verbatim: standing thread for the nexus-digest-reader’s eval-design applications from the daily Nexus briefings; successor to nexus-office #764, deleted in the Nov 15 runner-cutover cleanup (deliberate cutover cleanup, not a rogue deletion).",
    "Body verbatim: each digest-reader run posts one comment with that day’s research applications for the verification-by-execution eval work; no code changes are requested here; these are test/design items for the evals.",
    "Body verbatim: this is a standing comment thread, NOT a runner task; the roadmap label keeps it out of runner intake. Labels on file: aria, runner:off, runner:needs-human. The runner:off label is preserved by this migration (publish does not touch labels), so dispatch exclusion is unchanged.",
    "Deadline: no end date exists in the record for a standing thread; 2027-12-31 is a format-required review date, explicitly not a due date or urgency."
  ],
  "goal": "The digest-reader’s daily eval-design applications have a standing home as comments on this thread; no code changes are requested here.",
  "instruction": {
    "constraints": [
      "Standing comment thread, not a runner task",
      "No code work is dispatched from this issue (runner:off label stays)"
    ],
    "deadline": "2027-12-31T10:00:00-08:00",
    "do_what": "Keep this issue as the standing comment thread for the nexus-digest-reader’s eval-design applications: each digest-reader run posts one comment with that day’s research applications for the verification-by-execution eval work. No code changes are requested here.",
    "done_when": "The thread keeps receiving one digest-reader comment per run, and no code change is requested or dispatched from this issue.",
    "example": "Each digest-reader run posts one comment with that day’s research applications for the verification-by-execution eval work.",
    "key_files": [
      "nexus-office #764 (predecessor, deleted in the Nov 15 runner-cutover cleanup)"
    ],
    "known_failure_modes": [
      "Treating this thread as a code task and dispatching a fix lane to it"
    ],
    "layer": 2,
    "non_goals": [
      "Do not request code changes here",
      "Do not dispatch a fix lane to this thread"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "nexus-office #764 (deleted in the Nov 15 runner-cutover cleanup; deliberate, not rogue)"
    ],
    "route": "digest-reader posts one comment per run on this thread; no lane dispatch.",
    "simplify": "Exempt. This is a standing thread; there is nothing to delete.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Standing comment thread, not a runner task: each digest-reader run posts one comment with that day’s research applications for the verification-by-execution eval work. This record is the format migration Aria ordered Dec 8 (every issue in the v2 format); it changes format only. The runner:off label stays, so no lane is dispatched to this thread, and the Acceptance below records the standing-thread condition, not a code task. The deadline is a format-required review date for a thread with no end date, not a due date.",
  "never_contains": [
    "A code change request",
    "A fix-lane dispatch",
    "A claim that this thread is a runner task"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "https://github.com/ariaxhan/nexus-office/issues/1148",
        "text": "Standing thread for the nexus-digest-reader's eval-design applications from the daily Nexus briefings.\n\nSuccessor to nexus-office #764, deleted in the Nov 15 runner-cutover cleanup (deliberate cutover cleanup, not a rogue deletion).\n\nHow it works: each digest-reader run posts one comment with that day's research applications for the verification-by-execution eval work. No code changes are requested here; these are test/design items for the evals.\n\nThis is a standing comment thread, NOT a runner task. It carries no Acceptance section by design — do not add one, and do not dispatch a fix lane to it. The roadmap label keeps it out of runner intake."
      }
    ]
  },
  "title": "[digest-reader] Research applications for verification-by-execution evals (standing thread)"
}
```
<!-- /vaults.issue/v1 -->

</details>

