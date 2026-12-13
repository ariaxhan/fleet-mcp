Owner: kernel-claude lane

## Goal
Candidate kernel-claude skills are statically audited for data misuse (SkillPrivus method) before any Agensi submission, so unnecessary retention, sensitive inference, and disclosure to unexpected recipients are caught first.

### Deadline
2026-12-12T12:00:00-08:00

## Acceptance
- [ ] Each candidate skill's SKILL.md and code statically audited, with every data operation listed
- [ ] Every listed data operation carries a verdict on whether it belongs in the task
- [ ] Unnecessary retention, sensitive inference, and unexpected-disclosure findings reported for the Agensi submission

## Layer 1 - Source record (verbatim)

Source: ariaxhan/kernel-claude issue #271, body as filed; finding sourced in the body to Morning Briefing 2026-11-23 (com.nexus.morning-briefing@2026-11-23T15:00:00Z)

> Finding: the SkillPrivus preprint (submitted Nov 19, 2026; https://arxiv.org/abs/2611.26747) audits agent-skill instructions and code statically, without executing them, flagging unnecessary data retention, sensitive inference, and disclosure to unexpected recipients. Its findings are static assessments, not observed breaches.
> 
> Source: Morning Briefing 2026-11-23 (com.nexus.morning-briefing@2026-11-23T15:00:00Z).
> 
> Application: before submitting any of the 28 skills to Agensi (scope still pending Aria's pick: the 3 flagship skills experiment, context-mgmt, orchestration, or the experiment engine only), run a SkillPrivus-style static audit over each candidate skill's SKILL.md and code: list every data operation and ask whether it belongs in the task at all. Agensi runs its own security scan plus manual review, so catching unnecessary retention or unexpected disclosure first avoids a rejected listing.
> 

Text SHA256: `44c441ffd32841a36090b5bae95a77fe1a8aa3f9f3107f09da81e87c53625121`

## Layer 2 - Engineered instruction

### Do what
Run a SkillPrivus-style static audit over each candidate skill's SKILL.md and code: list every data operation and ask whether it belongs in the task at all. Report unnecessary data retention, sensitive inference, and disclosure to unexpected recipients for the Agensi submission.

### Done when
Every candidate skill has a static audit listing each data operation with a verdict on whether it belongs in the task, and all unnecessary-retention, sensitive-inference, and unexpected-disclosure findings are reported for the Agensi submission.

### Non-goals
- No Agensi submission itself
- No executing skills: the audit is static only
- No picking the submission scope: that is Aria's pick

### Key files
- skills/experiment/SKILL.md
- skills/context-mgmt/SKILL.md
- skills/orchestration/SKILL.md
- skills/*/SKILL.md and skill code for each candidate skill

### Constraints
- Static assessment only: audit instructions and code without executing them
- Findings are static assessments, not observed breaches

### Prior work
- SkillPrivus preprint, submitted Nov 19, 2026: https://arxiv.org/abs/2611.26747
- Agensi scope still pending Aria's pick: the 3 flagship skills (experiment, context-mgmt, orchestration) or the experiment engine only

### Route
Directly-dispatched Studio agent, not the runner queue. The runner is offline.

### Simplify
Exempt. This is an audit job; there is nothing to delete.

### Concrete example
A skill that retains data beyond its task, infers sensitive attributes, or discloses data to an unexpected recipient is flagged with the exact data operation and why it does not belong.

### Known failure modes
- Submission scope is undecided: audit the set Aria picks (3 flagship skills or the experiment engine only); do not assume a set
- Agensi runs its own security scan plus manual review, so anything missed here can still reject the listing

### Who can do it
lane

### Deadline
2026-12-12T12:00:00-08:00

## Interpretation
The SkillPrivus preprint (submitted Nov 19, 2026) audits agent-skill instructions and code statically, without executing them. Before any kernel-claude skill is submitted to Agensi, run that style of audit over the candidate skills so Agensi's own security scan plus manual review does not reject the listing. Scope is still pending Aria's pick: the 3 flagship skills (experiment, context-mgmt, orchestration) or the experiment engine only. No deadline was on file; the deadline here was assigned by this canonical migration (2026-12-08) to match the sibling kernel-claude batch.

### Artifacts
- skills/experiment/SKILL.md
- skills/context-mgmt/SKILL.md
- skills/orchestration/SKILL.md

### Evidence
- SkillPrivus preprint submitted Nov 19, 2026: https://arxiv.org/abs/2611.26747
- Agensi runs its own security scan plus manual review (per the issue body as filed)
- Scope pending Aria's pick: 3 flagship skills or the experiment engine only (memory 2026-11-20)
- No deadline on file; deadline 2026-12-12T12:00:00-08:00 assigned by this canonical migration, 2026-12-08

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
      "text": "Each candidate skill's SKILL.md and code statically audited, with every data operation listed"
    },
    {
      "done": false,
      "text": "Every listed data operation carries a verdict on whether it belongs in the task"
    },
    {
      "done": false,
      "text": "Unnecessary retention, sensitive inference, and unexpected-disclosure findings reported for the Agensi submission"
    }
  ],
  "artifacts": [
    "skills/experiment/SKILL.md",
    "skills/context-mgmt/SKILL.md",
    "skills/orchestration/SKILL.md"
  ],
  "deadline": "2026-12-12T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "SkillPrivus preprint submitted Nov 19, 2026: https://arxiv.org/abs/2611.26747",
    "Agensi runs its own security scan plus manual review (per the issue body as filed)",
    "Scope pending Aria's pick: 3 flagship skills or the experiment engine only (memory 2026-11-20)",
    "No deadline on file; deadline 2026-12-12T12:00:00-08:00 assigned by this canonical migration, 2026-12-08"
  ],
  "goal": "Candidate kernel-claude skills are statically audited for data misuse (SkillPrivus method) before any Agensi submission, so unnecessary retention, sensitive inference, and disclosure to unexpected recipients are caught first.",
  "instruction": {
    "constraints": [
      "Static assessment only: audit instructions and code without executing them",
      "Findings are static assessments, not observed breaches"
    ],
    "deadline": "2026-12-12T12:00:00-08:00",
    "do_what": "Run a SkillPrivus-style static audit over each candidate skill's SKILL.md and code: list every data operation and ask whether it belongs in the task at all. Report unnecessary data retention, sensitive inference, and disclosure to unexpected recipients for the Agensi submission.",
    "done_when": "Every candidate skill has a static audit listing each data operation with a verdict on whether it belongs in the task, and all unnecessary-retention, sensitive-inference, and unexpected-disclosure findings are reported for the Agensi submission.",
    "example": "A skill that retains data beyond its task, infers sensitive attributes, or discloses data to an unexpected recipient is flagged with the exact data operation and why it does not belong.",
    "key_files": [
      "skills/experiment/SKILL.md",
      "skills/context-mgmt/SKILL.md",
      "skills/orchestration/SKILL.md",
      "skills/*/SKILL.md and skill code for each candidate skill"
    ],
    "known_failure_modes": [
      "Submission scope is undecided: audit the set Aria picks (3 flagship skills or the experiment engine only); do not assume a set",
      "Agensi runs its own security scan plus manual review, so anything missed here can still reject the listing"
    ],
    "layer": 2,
    "non_goals": [
      "No Agensi submission itself",
      "No executing skills: the audit is static only",
      "No picking the submission scope: that is Aria's pick"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "SkillPrivus preprint, submitted Nov 19, 2026: https://arxiv.org/abs/2611.26747",
      "Agensi scope still pending Aria's pick: the 3 flagship skills (experiment, context-mgmt, orchestration) or the experiment engine only"
    ],
    "route": "Directly-dispatched Studio agent, not the runner queue. The runner is offline.",
    "simplify": "Exempt. This is an audit job; there is nothing to delete.",
    "who_can_do_it": "lane"
  },
  "interpretation": "The SkillPrivus preprint (submitted Nov 19, 2026) audits agent-skill instructions and code statically, without executing them. Before any kernel-claude skill is submitted to Agensi, run that style of audit over the candidate skills so Agensi's own security scan plus manual review does not reject the listing. Scope is still pending Aria's pick: the 3 flagship skills (experiment, context-mgmt, orchestration) or the experiment engine only. No deadline was on file; the deadline here was assigned by this canonical migration (2026-12-08) to match the sibling kernel-claude batch.",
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
        "source": "ariaxhan/kernel-claude issue #271, body as filed; finding sourced in the body to Morning Briefing 2026-11-23 (com.nexus.morning-briefing@2026-11-23T15:00:00Z)",
        "text": "Finding: the SkillPrivus preprint (submitted Nov 19, 2026; https://arxiv.org/abs/2611.26747) audits agent-skill instructions and code statically, without executing them, flagging unnecessary data retention, sensitive inference, and disclosure to unexpected recipients. Its findings are static assessments, not observed breaches.\n\nSource: Morning Briefing 2026-11-23 (com.nexus.morning-briefing@2026-11-23T15:00:00Z).\n\nApplication: before submitting any of the 28 skills to Agensi (scope still pending Aria's pick: the 3 flagship skills experiment, context-mgmt, orchestration, or the experiment engine only), run a SkillPrivus-style static audit over each candidate skill's SKILL.md and code: list every data operation and ask whether it belongs in the task at all. Agensi runs its own security scan plus manual review, so catching unnecessary retention or unexpected disclosure first avoids a rejected listing.\n"
      }
    ]
  },
  "title": "Audit candidate skills for data misuse before the Agensi submission (SkillPrivus method). Done when every skill has a static data-operation audit and all findings are reported."
}
```
<!-- /vaults.issue/v1 -->

</details>

