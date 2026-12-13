Owner: OSS chat (Muse) - OSS Contributions program

## Goal
The live state of ComposioHQ/awesome-claude-skills pull request #1742 (systematic-debugging skill) is recorded in ledger.md, current as of the check, with Aria's hold decision left exactly as it stands.

### Deadline
2026-12-09T10:30:00-08:00

## Acceptance
- [ ] The ledger.md row for ComposioHQ/awesome-claude-skills pull request #1742 matches GitHub exactly as of the check date, with any maintainer action quoted, and the oss:hold label and the hold decision are unchanged.
- [ ] ledger.md was updated in place for this pull request only, with no second registry created, and the change is committed on main in the oss-contrib repo.

## Layer 1 - Source record (verbatim)

Source: ariaxhan/oss-contrib#4, filed by ariaxhan, 2026-11-23T03:23:58Z

> PR: https://github.com/ComposioHQ/awesome-claude-skills/pull/1742
> 
> Posted 2026-08-26, awaiting maintainers. Review the diff in Office; approve = go to post, hold = keep. Never a merge on the external repo. State of record: ledger.md.

Text SHA256: `22fefd4e8e1ab75dc0478b3145671341b1d3aadad4cec063fd73ed7a4ee26826`

Source: ariaxhan/oss-contrib#4 comment by ariaxhan, 2026-11-23T03:33:28Z

> Office decision by the owner: hold: do not post; keep the package as is.

Text SHA256: `84e7a609b0b54c10e21c5d155a55215cd6cf06a92b4bcee7394ea255f7616e97`

## Layer 2 - Engineered instruction

### Do what
Check the live state of ComposioHQ/awesome-claude-skills pull request #1742 (systematic-debugging skill) on GitHub, compare it with its row in ledger.md, and update ledger.md plus a dated follow-up-log entry if anything changed. Leave Aria's hold decision exactly as it stands.

### Done when
The ledger.md row for ComposioHQ/awesome-claude-skills pull request #1742 matches GitHub exactly as of the check date, with any maintainer action quoted, and the oss:hold label and the hold decision are unchanged.

### Non-goals
- No opening, commenting on, or pushing to any external repo.
- No merging anything on an external repo.
- No new package discovery: 6 pull requests awaiting maintainers is at or above the cap of 3, so discovery is skipped while these await (ledger.md cap rule).
- No resubmission of a closed pull request.
- No second registry: ledger.md is the state of record; update it in place.
- No converting this pull request to an external listing.

### Key files
- ledger.md
- run-2026-11-20.md
- AGENTS.md
- README.md

### Constraints
- The hard gate in AGENTS.md: nothing public until Aria sees the complete package and says go; a runner agent never opens, comments on, or pushes to an external repo.
- Approval is never a merge on the external repo. Only Aria decides approve (go to post) or hold (keep), recorded in this repo as label oss:approved or oss:hold.
- Update ledger.md in place; never a second registry.
- Do not change any label on this issue. Preserve oss:review.
- Do not change the oss:hold label and do not change Aria's hold decision.
- Do not fix the validate failure by converting the pull request to an external listing (deleting the in-repo folder and linking externally). That is a direction change, not a CI fix, and it needs a new Aria decision.

### Prior work
- ledger.md (state of record): the row for this pull request and the follow-up log, latest sweep 2026-11-20.
- run-2026-11-20.md: the latest sweep record; all six pull requests still open, updated_at unchanged since 2026-08-26, 0 comments and 0 reviews.
- Closed oss-contrib #7 (Add a records index to README.md): the model of a completed issue in this repo, done and verified by the runner, commit ab913024e340c708d1ac2517355ce8c1f93d4372.
- run-2026-10-23.md: the validate check FAILURE was diagnosed in full. The Label ready-to-merge validator allows README-only changes with external links, while the repo CONTRIBUTING.md requires the in-repo skill folder plus relative link that this pull request follows. It is not a merge gate because there is no branch protection on main.
- Aria's decision on this issue, 2026-11-23T03:33:28Z, verbatim: 'Office decision by the owner: hold: do not post; keep the package as is.' Label oss:hold applied.
- Sibling issue in this repo: oss-contrib #5 (composio-community/awesome-codex-skills#259), the same systematic-debugging skill submitted to the Codex-skills list.

### Route
Studio agent (network lane): read the pull request state through gh on the Studio and edit ledger.md in the oss-contrib checkout. Not the runner queue, because the job reads external GitHub state and edits the repo directly.

### Simplify
Exempt. This is a verification and recording job; there is nothing to delete.

### Concrete example
BehiSecc/awesome-claude-skills pull request #634 in this same program closed on 2026-11-01, not merged, because the linked repo had 14 stars and the list only adds repos with more than 60 stars. That is what a state change looks like here: the ledger row says CLOSED, not merged, gives the maintainer's reason, and records that no resubmission was made.

### Known failure modes
- GraphQL mergeable reads UNKNOWN when it is not computed yet; that is a timing pattern, not a state change (seen on the docker PRs on 2026-10-28, 2026-11-04 and 2026-11-11). Re-check through REST and do not record it as a change.
- A GitHub GraphQL rate limit hit mid-sweep on 2026-10-21 blocked reading a check log. If the rate limit is hit, stop and record that; do not record partial state as final.
- A pull request can disappear without closing: ccplugins/awesome-claude-code-plugins #398 and #399 went REST 404 with pull requests disabled repo-wide on 2026-10-26. Check that the pull request is still accessible, not just its state field.
- A pull request can close without merging: BehiSecc/awesome-claude-skills #634 closed on 2026-11-01, not merged, because the linked repo had 14 stars and the list only adds repos with more than 60 stars. A close is not a merge; record which one happened.
- The validate check reads FAILURE, but that is the diagnosed state, not a new failure: the validator contradicts CONTRIBUTING.md and there is no branch protection on main, so it is not a merge gate (run-2026-10-23.md). Do not treat the FAILURE as a new change and do not try to fix it.

### Who can do it
network

### Deadline
2026-12-09T10:30:00-08:00

## Interpretation
This issue is the Office review record for one pull request the OSS Contributions program posted to another maintainer's repo on 2026-08-26. The program rule (AGENTS.md) is that the pull request is reviewed in Office and Aria decides approve (go to post) or hold (keep); approval is never a merge on the external repo. The runner job is not the decision: it is re-checking the pull request's live state and recording it in ledger.md, so the decision, when Aria makes it, rests on current evidence. Nothing in this issue authorises any public action.

### Artifacts
- ledger.md
- run-2026-11-20.md

### Evidence
- ledger.md row for ComposioHQ/awesome-claude-skills#1742: awaiting-review. validate check FAILURE, diagnosed 2026-10-23. Decision queued for Aria, default HOLD (leave as-is). No push or comment made.
- Latest sweep run-2026-11-20.md: all six pull requests still open, updated_at unchanged since 2026-08-26, 0 comments and 0 reviews.
- No verbatim Aria quote for the review ask itself is on file; the issue body filed 2026-11-23 is the verbatim source record. The standing rule behind it is AGENTS.md: review in Office, approve means go to post, hold means keep, approval is never a merge on the external repo.
- Deadline is estimated from effort: no real due date is on file for this issue. A single pull request state check is about 30 minutes of work, so the deadline is set on 2026-12-09 PT, a bit early as buffer, staggered in issue-number order across the morning.
- Live check 2026-12-08 from the Studio: ComposioHQ/awesome-claude-skills PR #1742 is OPEN, title Add Systematic Debugging skill, updated 2026-08-26T21:09:29Z, not merged, 0 reviews, 0 comments, checks: validate FAILURE, Socket Security Project Report SUCCESS, Socket Security Pull Request Alerts SUCCESS. No maintainer action since 2026-08-26. Aria hold decision unchanged. The ledger row must match this state as of 2026-12-08.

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
      "text": "The ledger.md row for ComposioHQ/awesome-claude-skills pull request #1742 matches GitHub exactly as of the check date, with any maintainer action quoted, and the oss:hold label and the hold decision are unchanged."
    },
    {
      "done": false,
      "text": "ledger.md was updated in place for this pull request only, with no second registry created, and the change is committed on main in the oss-contrib repo."
    }
  ],
  "artifacts": [
    "ledger.md",
    "run-2026-11-20.md"
  ],
  "deadline": "2026-12-09T10:30:00-08:00",
  "evidence": [
    "ledger.md row for ComposioHQ/awesome-claude-skills#1742: awaiting-review. validate check FAILURE, diagnosed 2026-10-23. Decision queued for Aria, default HOLD (leave as-is). No push or comment made.",
    "Latest sweep run-2026-11-20.md: all six pull requests still open, updated_at unchanged since 2026-08-26, 0 comments and 0 reviews.",
    "No verbatim Aria quote for the review ask itself is on file; the issue body filed 2026-11-23 is the verbatim source record. The standing rule behind it is AGENTS.md: review in Office, approve means go to post, hold means keep, approval is never a merge on the external repo.",
    "Deadline is estimated from effort: no real due date is on file for this issue. A single pull request state check is about 30 minutes of work, so the deadline is set on 2026-12-09 PT, a bit early as buffer, staggered in issue-number order across the morning.",
    "Live check 2026-12-08 from the Studio: ComposioHQ/awesome-claude-skills PR #1742 is OPEN, title Add Systematic Debugging skill, updated 2026-08-26T21:09:29Z, not merged, 0 reviews, 0 comments, checks: validate FAILURE, Socket Security Project Report SUCCESS, Socket Security Pull Request Alerts SUCCESS. No maintainer action since 2026-08-26. Aria hold decision unchanged. The ledger row must match this state as of 2026-12-08."
  ],
  "goal": "The live state of ComposioHQ/awesome-claude-skills pull request #1742 (systematic-debugging skill) is recorded in ledger.md, current as of the check, with Aria's hold decision left exactly as it stands.",
  "instruction": {
    "constraints": [
      "The hard gate in AGENTS.md: nothing public until Aria sees the complete package and says go; a runner agent never opens, comments on, or pushes to an external repo.",
      "Approval is never a merge on the external repo. Only Aria decides approve (go to post) or hold (keep), recorded in this repo as label oss:approved or oss:hold.",
      "Update ledger.md in place; never a second registry.",
      "Do not change any label on this issue. Preserve oss:review.",
      "Do not change the oss:hold label and do not change Aria's hold decision.",
      "Do not fix the validate failure by converting the pull request to an external listing (deleting the in-repo folder and linking externally). That is a direction change, not a CI fix, and it needs a new Aria decision."
    ],
    "deadline": "2026-12-09T10:30:00-08:00",
    "do_what": "Check the live state of ComposioHQ/awesome-claude-skills pull request #1742 (systematic-debugging skill) on GitHub, compare it with its row in ledger.md, and update ledger.md plus a dated follow-up-log entry if anything changed. Leave Aria's hold decision exactly as it stands.",
    "done_when": "The ledger.md row for ComposioHQ/awesome-claude-skills pull request #1742 matches GitHub exactly as of the check date, with any maintainer action quoted, and the oss:hold label and the hold decision are unchanged.",
    "example": "BehiSecc/awesome-claude-skills pull request #634 in this same program closed on 2026-11-01, not merged, because the linked repo had 14 stars and the list only adds repos with more than 60 stars. That is what a state change looks like here: the ledger row says CLOSED, not merged, gives the maintainer's reason, and records that no resubmission was made.",
    "key_files": [
      "ledger.md",
      "run-2026-11-20.md",
      "AGENTS.md",
      "README.md"
    ],
    "known_failure_modes": [
      "GraphQL mergeable reads UNKNOWN when it is not computed yet; that is a timing pattern, not a state change (seen on the docker PRs on 2026-10-28, 2026-11-04 and 2026-11-11). Re-check through REST and do not record it as a change.",
      "A GitHub GraphQL rate limit hit mid-sweep on 2026-10-21 blocked reading a check log. If the rate limit is hit, stop and record that; do not record partial state as final.",
      "A pull request can disappear without closing: ccplugins/awesome-claude-code-plugins #398 and #399 went REST 404 with pull requests disabled repo-wide on 2026-10-26. Check that the pull request is still accessible, not just its state field.",
      "A pull request can close without merging: BehiSecc/awesome-claude-skills #634 closed on 2026-11-01, not merged, because the linked repo had 14 stars and the list only adds repos with more than 60 stars. A close is not a merge; record which one happened.",
      "The validate check reads FAILURE, but that is the diagnosed state, not a new failure: the validator contradicts CONTRIBUTING.md and there is no branch protection on main, so it is not a merge gate (run-2026-10-23.md). Do not treat the FAILURE as a new change and do not try to fix it."
    ],
    "layer": 2,
    "non_goals": [
      "No opening, commenting on, or pushing to any external repo.",
      "No merging anything on an external repo.",
      "No new package discovery: 6 pull requests awaiting maintainers is at or above the cap of 3, so discovery is skipped while these await (ledger.md cap rule).",
      "No resubmission of a closed pull request.",
      "No second registry: ledger.md is the state of record; update it in place.",
      "No converting this pull request to an external listing."
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "ledger.md (state of record): the row for this pull request and the follow-up log, latest sweep 2026-11-20.",
      "run-2026-11-20.md: the latest sweep record; all six pull requests still open, updated_at unchanged since 2026-08-26, 0 comments and 0 reviews.",
      "Closed oss-contrib #7 (Add a records index to README.md): the model of a completed issue in this repo, done and verified by the runner, commit ab913024e340c708d1ac2517355ce8c1f93d4372.",
      "run-2026-10-23.md: the validate check FAILURE was diagnosed in full. The Label ready-to-merge validator allows README-only changes with external links, while the repo CONTRIBUTING.md requires the in-repo skill folder plus relative link that this pull request follows. It is not a merge gate because there is no branch protection on main.",
      "Aria's decision on this issue, 2026-11-23T03:33:28Z, verbatim: 'Office decision by the owner: hold: do not post; keep the package as is.' Label oss:hold applied.",
      "Sibling issue in this repo: oss-contrib #5 (composio-community/awesome-codex-skills#259), the same systematic-debugging skill submitted to the Codex-skills list."
    ],
    "route": "Studio agent (network lane): read the pull request state through gh on the Studio and edit ledger.md in the oss-contrib checkout. Not the runner queue, because the job reads external GitHub state and edits the repo directly.",
    "simplify": "Exempt. This is a verification and recording job; there is nothing to delete.",
    "who_can_do_it": "network"
  },
  "interpretation": "This issue is the Office review record for one pull request the OSS Contributions program posted to another maintainer's repo on 2026-08-26. The program rule (AGENTS.md) is that the pull request is reviewed in Office and Aria decides approve (go to post) or hold (keep); approval is never a merge on the external repo. The runner job is not the decision: it is re-checking the pull request's live state and recording it in ledger.md, so the decision, when Aria makes it, rests on current evidence. Nothing in this issue authorises any public action.",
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
  "owner": "OSS chat (Muse) - OSS Contributions program",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "note": "Verbatim. Never summarized, never paraphrased, never edited. This is the record of intent.",
    "requests": [
      {
        "source": "ariaxhan/oss-contrib#4, filed by ariaxhan, 2026-11-23T03:23:58Z",
        "text": "PR: https://github.com/ComposioHQ/awesome-claude-skills/pull/1742\n\nPosted 2026-08-26, awaiting maintainers. Review the diff in Office; approve = go to post, hold = keep. Never a merge on the external repo. State of record: ledger.md."
      },
      {
        "source": "ariaxhan/oss-contrib#4 comment by ariaxhan, 2026-11-23T03:33:28Z",
        "text": "Office decision by the owner: hold: do not post; keep the package as is."
      }
    ]
  },
  "title": "Re-check ComposioHQ awesome-claude-skills PR #1742 (systematic-debugging) and record its state in ledger.md"
}
```
<!-- /vaults.issue/v1 -->

</details>

