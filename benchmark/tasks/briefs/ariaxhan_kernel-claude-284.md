Owner: kernel-claude lane

## Goal
The four stuck bot-filed issues drain through real implementation instead of being re-filed a fifth time.

### Deadline
2026-12-10T12:00:00-08:00

## Dependencies
kernel-claude #283 (the GITHUB_TOKEN trigger fix split from #282 improvement 1) must be merged first.

## Acceptance
- [ ] claude.yml is dispatched directly against issues 274, 278, 279, and 280, and each dispatch produces a run with a non-skipped conclusion
- [ ] The four issues are implemented or are progressing with real implementation attempts, not re-filed as new issues

## Layer 1 - Source record (verbatim)

Source: ariaxhan/kernel-claude issue #282, body, improvement 2, filed by app/github-actions 2026-12-07T22:27:03Z

> 2. Four consecutive cycles, zero landed outcome - the repos own halt signal is live.
> 
> CLAUDE.mds verification_budget rule: "Two consecutive cycles producing only tooling, receipts, or plans and zero landed outcome: halt and re-bound." This is now four: issue 274 (maintenance, 4 findings), issue 278 (last weeks retrospective, 3 findings - including a schema-label bug at skills/retrospective/SKILL.md lines 11 and 188 that is still kernel.retrospective-result/v2 when only a v1 schema file exists, re-confirmed this run), issue 279 (context-mgmt threshold vs. new auto-compact default), issue 280 (missing REVIEW.md). None closed, none implemented - directly explained by improvement 1, not a separate defect in each issues content.
> 
> Proposed action: do not re-file 274/278/279/280s content a second time. Once improvement 1 lands, re-dispatch claude.yml against those four existing issues directly (gh workflow run claude.yml -f issue=274 etc.) rather than creating new ones, so the backlog drains instead of growing a fifth copy next week.

Text SHA256: `9324518ace454ac58f5c5ef090744ba2b7a51cb73828802488198d2deafca372`

## Layer 2 - Engineered instruction

### Do what
Re-dispatch claude.yml directly against the four existing bot-filed issues so the backlog drains instead of growing a fifth copy.

### Done when
Each of issues 274, 278, 279, and 280 has a claude.yml run with a non-skipped conclusion and is implemented or progressing with real implementation attempts.

### Non-goals
- Do not re-file the content of 274, 278, 279, or 280 a second time
- Do not create new issues for their content
- Do not fix the trigger itself here; that is the sibling issue split from #282 improvement 1

### Key files
- .github/workflows/claude.yml (workflow_dispatch input issue: string, added by the sibling trigger-fix issue)
- the four existing issues 274, 278, 279, 280

### Constraints
- Dispatch with gh workflow run claude.yml -f issue=&lt;number&gt; for each of 274, 278, 279, 280. Run only after the trigger fix lands; dispatching before it exists cannot work.

### Prior work
- kernel-claude #282 (parent retrospective; this issue is its improvement 2). The four issues sat open with zero implementation across four consecutive cycles because the GITHUB_TOKEN anti-recursion break meant claude.yml could never fire for them; this is explained by the trigger fix, not by a separate defect in each issue's content. CLAUDE.md verification_budget rule: two consecutive cycles producing only tooling, receipts, or plans and zero landed outcome means halt and re-bound; this is now four cycles.

### Route
Directly-dispatched Studio agent, not the runner queue. The runner is offline.

### Simplify
Exempt. This is a re-dispatch job; the simplification is the negative: no new issues are created, so the backlog shrinks instead of growing.

### Concrete example
Issue 278 (last week's retrospective) contains three findings, including a schema-label bug at skills/retrospective/SKILL.md lines 11 and 188 that still says kernel.retrospective-result/v2 when only a v1 schema file exists, re-confirmed in the 2026-12-07 run. Re-dispatching claude.yml against #278 implements that fix in place instead of filing a fifth weekly retrospective that repeats it.

### Known failure modes
- Re-filing the same content as new issues grows the backlog instead of draining it; the parent issue explicitly forbids it. Dispatching before the trigger fix lands produces skipped runs and looks like progress while nothing executes.

### Who can do it
lane

### Deadline
2026-12-10T12:00:00-08:00

## Interpretation
Four cycles produced only tooling, receipts, and plans with zero landed outcome, which is the repo's own halt signal. The cause is the broken trigger, not the content of the four issues, so the action is to re-dispatch against the existing issues once the trigger works.

### Artifacts
- .github/workflows/claude.yml

### Evidence
- #282 states four consecutive cycles (issues 274, 278, 279, 280) remain open with zero implementation, including last week's own retrospective (issue 278).
- #282 states the schema-label bug at skills/retrospective/SKILL.md lines 11 and 188 was re-confirmed in the 2026-12-07 run.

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
      "text": "claude.yml is dispatched directly against issues 274, 278, 279, and 280, and each dispatch produces a run with a non-skipped conclusion"
    },
    {
      "done": false,
      "text": "The four issues are implemented or are progressing with real implementation attempts, not re-filed as new issues"
    }
  ],
  "artifacts": [
    ".github/workflows/claude.yml"
  ],
  "deadline": "2026-12-10T12:00:00-08:00",
  "dependencies": [
    "kernel-claude #283 (the GITHUB_TOKEN trigger fix split from #282 improvement 1) must be merged first."
  ],
  "evidence": [
    "#282 states four consecutive cycles (issues 274, 278, 279, 280) remain open with zero implementation, including last week's own retrospective (issue 278).",
    "#282 states the schema-label bug at skills/retrospective/SKILL.md lines 11 and 188 was re-confirmed in the 2026-12-07 run."
  ],
  "goal": "The four stuck bot-filed issues drain through real implementation instead of being re-filed a fifth time.",
  "instruction": {
    "constraints": [
      "Dispatch with gh workflow run claude.yml -f issue=<number> for each of 274, 278, 279, 280. Run only after the trigger fix lands; dispatching before it exists cannot work."
    ],
    "deadline": "2026-12-10T12:00:00-08:00",
    "do_what": "Re-dispatch claude.yml directly against the four existing bot-filed issues so the backlog drains instead of growing a fifth copy.",
    "done_when": "Each of issues 274, 278, 279, and 280 has a claude.yml run with a non-skipped conclusion and is implemented or progressing with real implementation attempts.",
    "example": "Issue 278 (last week's retrospective) contains three findings, including a schema-label bug at skills/retrospective/SKILL.md lines 11 and 188 that still says kernel.retrospective-result/v2 when only a v1 schema file exists, re-confirmed in the 2026-12-07 run. Re-dispatching claude.yml against #278 implements that fix in place instead of filing a fifth weekly retrospective that repeats it.",
    "key_files": [
      ".github/workflows/claude.yml (workflow_dispatch input issue: string, added by the sibling trigger-fix issue)",
      "the four existing issues 274, 278, 279, 280"
    ],
    "known_failure_modes": [
      "Re-filing the same content as new issues grows the backlog instead of draining it; the parent issue explicitly forbids it. Dispatching before the trigger fix lands produces skipped runs and looks like progress while nothing executes."
    ],
    "layer": 2,
    "non_goals": [
      "Do not re-file the content of 274, 278, 279, or 280 a second time",
      "Do not create new issues for their content",
      "Do not fix the trigger itself here; that is the sibling issue split from #282 improvement 1"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "kernel-claude #282 (parent retrospective; this issue is its improvement 2). The four issues sat open with zero implementation across four consecutive cycles because the GITHUB_TOKEN anti-recursion break meant claude.yml could never fire for them; this is explained by the trigger fix, not by a separate defect in each issue's content. CLAUDE.md verification_budget rule: two consecutive cycles producing only tooling, receipts, or plans and zero landed outcome means halt and re-bound; this is now four cycles."
    ],
    "route": "Directly-dispatched Studio agent, not the runner queue. The runner is offline.",
    "simplify": "Exempt. This is a re-dispatch job; the simplification is the negative: no new issues are created, so the backlog shrinks instead of growing.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Four cycles produced only tooling, receipts, and plans with zero landed outcome, which is the repo's own halt signal. The cause is the broken trigger, not the content of the four issues, so the action is to re-dispatch against the existing issues once the trigger works.",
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
        "source": "ariaxhan/kernel-claude issue #282, body, improvement 2, filed by app/github-actions 2026-12-07T22:27:03Z",
        "text": "2. Four consecutive cycles, zero landed outcome - the repos own halt signal is live.\n\nCLAUDE.mds verification_budget rule: \"Two consecutive cycles producing only tooling, receipts, or plans and zero landed outcome: halt and re-bound.\" This is now four: issue 274 (maintenance, 4 findings), issue 278 (last weeks retrospective, 3 findings - including a schema-label bug at skills/retrospective/SKILL.md lines 11 and 188 that is still kernel.retrospective-result/v2 when only a v1 schema file exists, re-confirmed this run), issue 279 (context-mgmt threshold vs. new auto-compact default), issue 280 (missing REVIEW.md). None closed, none implemented - directly explained by improvement 1, not a separate defect in each issues content.\n\nProposed action: do not re-file 274/278/279/280s content a second time. Once improvement 1 lands, re-dispatch claude.yml against those four existing issues directly (gh workflow run claude.yml -f issue=274 etc.) rather than creating new ones, so the backlog drains instead of growing a fifth copy next week."
      }
    ]
  },
  "title": "Re-dispatch claude.yml against issues 274, 278, 279 and 280 once the trigger fix lands. Done when each has a non-skipped claude.yml run and real implementation progress."
}
```
<!-- /vaults.issue/v1 -->

</details>

