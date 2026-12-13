Owner: kernel-claude lane

## Goal
Issues fixed by direct-to-main automation commits close by evidence from the commit message instead of sitting open until a human reconciles them.

### Deadline
2026-12-10T12:00:00-08:00

## Acceptance
- [ ] Direct-to-main automation commits reference the issue they resolve with Refs #NNN in the commit body
- [ ] A fix landing as a direct commit closes or is closable by evidence from the commit message, confirmed on a real landed commit

## Layer 1 - Source record (verbatim)

Source: ariaxhan/kernel-claude issue #278, body, finding 3, filed by app/github-actions 2026-12-05T01:45:29Z

> **3. Direct-to-main automation commits don't close the issues they fix.**
> Both #236 (96 days open) and #273 (this week) show the same gap: a fix landing as a direct commit instead of a PR means no "Closes #NNN" ever fires, so the issue sits open indefinitely even after the fix is live, and a human (or the next retrospective) has to manually reconcile it. Not proposing to ban direct pushes - the automation's own self-repair commits this week are a legitimate use of that - but proposing the automated-commit path reference the issue it resolves (`Refs #NNN` in the commit body is enough to be greppable) so retrospectives can close by evidence instead of by memory.

Text SHA256: `f9146e4da7604b8890b6bd9ef07e4c5e606390dee833c678869f537a7e69f3d9`

## Layer 2 - Engineered instruction

### Do what
Make direct-to-main automation commits reference the issue they resolve so retrospectives can close issues by evidence instead of by memory.

### Done when
A direct commit that fixes an issue carries Refs #NNN in its body, and the fixed issue is closed by that evidence.

### Non-goals
- Do not ban direct pushes
- The automation's own self-repair commits are a legitimate use of direct pushes
- No change to the PR flow, where Closes #NNN already fires

### Key files
- The automation commit path that lands direct-to-main commits, which is the self-improvement, research-scout, and maintenance workflow automation (see .github/workflows/self-improve.yml, research-scout.yml, maintenance.yml). Verify which script or workflow step writes the commit message before changing it
- the exact file is not on file in the request, so name it from the code, not from memory

### Constraints
- Refs #NNN in the commit body is enough to be greppable. Do not require a PR for automation self-repair commits.

### Prior work
- kernel-claude #278 (parent retrospective; this issue is its finding 3). Both #236 (96 days open) and #273 show the same gap: a fix landing as a direct commit instead of a PR means no "Closes #NNN" ever fires, so the issue sits open indefinitely even after the fix is live, and a human or the next retrospective has to manually reconcile it.

### Route
Directly-dispatched Studio agent, not the runner queue. The runner is offline.

### Simplify
Exempt. This is a commit-message convention; there is nothing to delete.

### Concrete example
Issue #236 stayed open for 96 days after its fix landed via direct commits b0de8a3, ef2d814, and 5d56b50, and was only closed manually during the #278 retrospective's hygiene pass. With Refs #236 in those commit bodies, the retrospective could have closed it by evidence.

### Known failure modes
- Adding the reference in a place that is not greppable (for example only in a PR description for a commit that lands directly) leaves the gap exactly as it is. Forcing automation self-repair through PRs instead would block the legitimate self-repair path.

### Who can do it
lane

### Deadline
2026-12-10T12:00:00-08:00

## Interpretation
Direct commits never fire Closes #NNN, so fixed issues sit open indefinitely until someone manually reconciles them. The fix is a greppable Refs #NNN in the commit body, not a ban on direct pushes.

### Artifacts
- .github/workflows/self-improve.yml
- .github/workflows/research-scout.yml
- .github/workflows/maintenance.yml

### Evidence
- #236 stayed open 96 days after its fix landed via direct commits b0de8a3, ef2d814, 5d56b50, and was closed manually during the #278 hygiene pass (stated in #278).
- #273 shows the same gap this week (stated in #278).

### Never contains
- Guessing
- Summaries of summaries
- Invented details
- Interpretation burden
- Cross-references as substance
- Multiple jobs
- Over-explanation
- Shorthand

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "Direct-to-main automation commits reference the issue they resolve with Refs #NNN in the commit body"
    },
    {
      "done": false,
      "text": "A fix landing as a direct commit closes or is closable by evidence from the commit message, confirmed on a real landed commit"
    }
  ],
  "artifacts": [
    ".github/workflows/self-improve.yml",
    ".github/workflows/research-scout.yml",
    ".github/workflows/maintenance.yml"
  ],
  "deadline": "2026-12-10T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "#236 stayed open 96 days after its fix landed via direct commits b0de8a3, ef2d814, 5d56b50, and was closed manually during the #278 hygiene pass (stated in #278).",
    "#273 shows the same gap this week (stated in #278)."
  ],
  "goal": "Issues fixed by direct-to-main automation commits close by evidence from the commit message instead of sitting open until a human reconciles them.",
  "instruction": {
    "constraints": [
      "Refs #NNN in the commit body is enough to be greppable. Do not require a PR for automation self-repair commits."
    ],
    "deadline": "2026-12-10T12:00:00-08:00",
    "do_what": "Make direct-to-main automation commits reference the issue they resolve so retrospectives can close issues by evidence instead of by memory.",
    "done_when": "A direct commit that fixes an issue carries Refs #NNN in its body, and the fixed issue is closed by that evidence.",
    "example": "Issue #236 stayed open for 96 days after its fix landed via direct commits b0de8a3, ef2d814, and 5d56b50, and was only closed manually during the #278 retrospective's hygiene pass. With Refs #236 in those commit bodies, the retrospective could have closed it by evidence.",
    "key_files": [
      "The automation commit path that lands direct-to-main commits, which is the self-improvement, research-scout, and maintenance workflow automation (see .github/workflows/self-improve.yml, research-scout.yml, maintenance.yml). Verify which script or workflow step writes the commit message before changing it",
      "the exact file is not on file in the request, so name it from the code, not from memory"
    ],
    "known_failure_modes": [
      "Adding the reference in a place that is not greppable (for example only in a PR description for a commit that lands directly) leaves the gap exactly as it is. Forcing automation self-repair through PRs instead would block the legitimate self-repair path."
    ],
    "layer": 2,
    "non_goals": [
      "Do not ban direct pushes",
      "The automation's own self-repair commits are a legitimate use of direct pushes",
      "No change to the PR flow, where Closes #NNN already fires"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "kernel-claude #278 (parent retrospective; this issue is its finding 3). Both #236 (96 days open) and #273 show the same gap: a fix landing as a direct commit instead of a PR means no \"Closes #NNN\" ever fires, so the issue sits open indefinitely even after the fix is live, and a human or the next retrospective has to manually reconcile it."
    ],
    "route": "Directly-dispatched Studio agent, not the runner queue. The runner is offline.",
    "simplify": "Exempt. This is a commit-message convention; there is nothing to delete.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Direct commits never fire Closes #NNN, so fixed issues sit open indefinitely until someone manually reconciles them. The fix is a greppable Refs #NNN in the commit body, not a ban on direct pushes.",
  "never_contains": [
    "Guessing",
    "Summaries of summaries",
    "Invented details",
    "Interpretation burden",
    "Cross-references as substance",
    "Multiple jobs",
    "Over-explanation",
    "Shorthand"
  ],
  "owner": "kernel-claude lane",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "note": "Verbatim. Never summarized, never paraphrased, never edited. This is the record of intent.",
    "requests": [
      {
        "source": "ariaxhan/kernel-claude issue #278, body, finding 3, filed by app/github-actions 2026-12-05T01:45:29Z",
        "text": "**3. Direct-to-main automation commits don't close the issues they fix.**\nBoth #236 (96 days open) and #273 (this week) show the same gap: a fix landing as a direct commit instead of a PR means no \"Closes #NNN\" ever fires, so the issue sits open indefinitely even after the fix is live, and a human (or the next retrospective) has to manually reconcile it. Not proposing to ban direct pushes - the automation's own self-repair commits this week are a legitimate use of that - but proposing the automated-commit path reference the issue it resolves (`Refs #NNN` in the commit body is enough to be greppable) so retrospectives can close by evidence instead of by memory."
      }
    ]
  },
  "title": "Make direct-to-main automation commits reference the issue they fix. Done when such a commit carries Refs #NNN and the fixed issue is closed by that evidence."
}
```
<!-- /vaults.issue/v1 -->

</details>

