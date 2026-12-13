Owner: kernel-claude lane

## Goal
Kernel's proactive handoff fires before Claude Code's native auto-compact, so sessions are handed off as governed manifests instead of ungoverned summaries.

### Deadline
2026-12-09T12:00:00-08:00

## Acceptance
- [ ] Live /autocompact and /context behavior in this environment is confirmed with pasted actual output, not the vendor blog numbers alone
- [ ] skills/context-mgmt/SKILL.md's proactive-handoff threshold sits safely below the confirmed live auto-compact point, or hooks/scripts/session-start.sh is updated to set /autocompact 1M
- [ ] _meta/research/token-budget-research.md no longer states the ~967K-remaining assumption as current

## Layer 1 - Source record (verbatim)

Source: ariaxhan/kernel-claude issue #279, body, filed by app/github-actions 2026-12-05T21:42:55Z

> ## What should be built?
> 
> Claude Code 2.1.334 (shipped 2026-12-04) changed the default compaction threshold: "On `auto`, compaction starts at about 367K tokens; with the full window it is about 967K" (source: vandeblaak.com Claude Code news roundup, 2026-12-04, citing the official changelog). In plain terms: on a 1M-token-window model, the *default* auto-compact point moved from ~967K (~97% of window) down to ~367K (~37% of window) — roughly 2.6x more aggressive than before. `/autocompact 1M` restores the old full-window behavior; this is opt-in now, not default.
> 
> `skills/context-mgmt/SKILL.md:23` currently prescribes: "Monitor context usage. Compact or hand off proactively at ~60% capacity — not 80%, not at limit." That 60% figure (600K tokens on a 1M window) was chosen to compact *before* reaching the window limit. It now sits *above* the new default auto-compact point (~37%). If `/context`'s percentage is computed against the full 1M window (not against the new auto-compact point), kernel's own proactive-handoff rule fires too late: Claude Code's native auto-compact silently fires first at ~37%, replacing history with a generic summary before kernel's `kernel.handoff/v1` manifest ceremony (skills/handoff/SKILL.md) ever triggers.
> 
> This matters specifically because of kernel's own architecture claim in `CLAUDE.md` `&lt;manifest_runtime&gt;`: "resumes reconstruct bounded state from manifests, never inherit whole conversations." A native auto-compact firing first produces an *un*-governed summary, not a manifest — defeating the stated design for every session that crosses ~37% before kernel's 60% check runs.
> 
> Action: verify first (per kernel's own research-before-coding philosophy), then fix.
> 1. Confirm via `/autocompact` (no args, prints current setting) and `/context` what the actual live threshold and percentage denominator are in this environment/model.
> 2. If confirmed stale: either (a) lower `skills/context-mgmt/SKILL.md`'s proactive threshold to sit below the live default auto-compact point, or (b) have `hooks/scripts/session-start.sh` set/recommend `/autocompact 1M` so kernel's existing 60% rule stays valid, or (c) make the threshold dynamic (query `/autocompact` rather than hardcoding a percentage).
> 3. Update `_meta/research/token-budget-research.md` (dated 2026-03-25, assumes "Remaining for conversation: 967,350 tokens (96.7%)") — that assumption is the one the 60% rule was built on and is now outdated.
> 
> ## Files likely affected
> 
> - skills/context-mgmt/SKILL.md
> - hooks/scripts/session-start.sh
> - _meta/research/token-budget-research.md
> 
> ## Scope
> 
> Small (1-3 files)
> 
> ## Done when
> 
> - [ ] Live `/autocompact` + `/context` behavior in this environment is confirmed (paste actual output, not the vendor's blog numbers alone)
> - [ ] `skills/context-mgmt/SKILL.md`'s proactive-handoff threshold sits safely below the confirmed live auto-compact point, or session-start.sh is updated to set `/autocompact 1M`
> - [ ] `_meta/research/token-budget-research.md` no longer states the ~967K-remaining assumption as current
> 
> ## Additional context
> 
> Source: "FRIDAY Claude Code news, 4 December 2026: auto-compact at 400K, REVIEW.md in /code-review and a new look in VS Code" — https://www.vandeblaak.com/blog/friday-claude-code-nieuws-2026-12-04/?lang=en

Text SHA256: `ba8d253306aecb87f8c8dea9bda3807292f2212799c1a2e1e2c7c8d2e8308ca0`

## Layer 2 - Engineered instruction

### Do what
Verify the live auto-compact threshold, then fix the context-mgmt handoff rule so kernel's manifest handoff fires before Claude Code's native auto-compact.

### Done when
The live auto-compact point is confirmed from actual output, the context-mgmt threshold sits safely below it (or session-start.sh sets /autocompact 1M), and the token-budget research note no longer states the outdated 967K assumption.

### Non-goals
- No change to the handoff manifest format (skills/handoff/SKILL.md)
- No change to any other skill's thresholds

### Key files
- skills/context-mgmt/SKILL.md (line 23 prescribes compacting or handing off proactively at ~60% capacity)
- hooks/scripts/session-start.sh
- _meta/research/token-budget-research.md (dated 2026-03-25)

### Constraints
- Verify first, then fix, per kernel's own research-before-coding rule. Confirm behavior from live /autocompact and /context output in this environment; do not trust the vendor blog numbers alone. Choose one of the three fixes named in the request (lower the threshold, set /autocompact 1M in session-start.sh, or make the threshold dynamic) and record which one and why.

### Prior work
- kernel-claude #279 (this issue). kernel-claude #282 improvement 1 explains why this issue was never implemented: bot-filed issues could not trigger claude.yml. Two runner attempts on 2026-12-05 both blocked on Claude Code authentication (loggedIn=false); no code changed.

### Route
Directly-dispatched Studio agent, not the runner queue. The runner is offline.

### Simplify
Exempt. This is a threshold correction; there is nothing to delete. If the dynamic-threshold option is chosen, delete the hardcoded 60% figure rather than keeping both.

### Concrete example
Claude Code 2.1.334 moved the default auto-compact point to about 367K tokens on a 1M window (about 37%), while skills/context-mgmt/SKILL.md still says to hand off at ~60% (600K). A session crossing 37% today gets a native auto-compact summary instead of kernel's governed kernel.handoff/v1 manifest, which defeats the CLAUDE.md manifest_runtime claim that resumes reconstruct bounded state from manifests, never whole conversations.

### Known failure modes
- The vendor's own docs were still inaccurate as of 2026-12-04 per the source article, so verify behavior directly rather than trusting docs or the changelog alone. Do not assume /context percentages use the full 1M window as the denominator; confirm what the denominator is.

### Who can do it
lane

### Deadline
2026-12-09T12:00:00-08:00

## Interpretation
Claude Code 2.1.334 lowered the default auto-compact point to ~37% of the window, below kernel's 60% handoff rule. The issue asks to confirm the live threshold first, then fix the rule so the manifest ceremony still happens first. The live behavior must be confirmed from real output, not from the changelog.

### Artifacts
- skills/context-mgmt/SKILL.md
- hooks/scripts/session-start.sh
- _meta/research/token-budget-research.md

### Evidence
- skills/context-mgmt/SKILL.md line 23 prescribes compacting or handing off proactively at ~60% capacity (stated in the issue; file exists in the checkout).
- Source article cited in the issue: "FRIDAY Claude Code news, 4 December 2026" at https://www.vandeblaak.com/blog/friday-claude-code-nieuws-2026-12-04/?lang=en
- Runner execution record on #279: 2 attempts on 2026-12-05, both blocker on Claude Code authentication unavailable (loggedIn=false, authMethod=none); 0 commits, 0 files.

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
      "text": "Live /autocompact and /context behavior in this environment is confirmed with pasted actual output, not the vendor blog numbers alone"
    },
    {
      "done": false,
      "text": "skills/context-mgmt/SKILL.md's proactive-handoff threshold sits safely below the confirmed live auto-compact point, or hooks/scripts/session-start.sh is updated to set /autocompact 1M"
    },
    {
      "done": false,
      "text": "_meta/research/token-budget-research.md no longer states the ~967K-remaining assumption as current"
    }
  ],
  "artifacts": [
    "skills/context-mgmt/SKILL.md",
    "hooks/scripts/session-start.sh",
    "_meta/research/token-budget-research.md"
  ],
  "deadline": "2026-12-09T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "skills/context-mgmt/SKILL.md line 23 prescribes compacting or handing off proactively at ~60% capacity (stated in the issue; file exists in the checkout).",
    "Source article cited in the issue: \"FRIDAY Claude Code news, 4 December 2026\" at https://www.vandeblaak.com/blog/friday-claude-code-nieuws-2026-12-04/?lang=en",
    "Runner execution record on #279: 2 attempts on 2026-12-05, both blocker on Claude Code authentication unavailable (loggedIn=false, authMethod=none); 0 commits, 0 files."
  ],
  "goal": "Kernel's proactive handoff fires before Claude Code's native auto-compact, so sessions are handed off as governed manifests instead of ungoverned summaries.",
  "instruction": {
    "constraints": [
      "Verify first, then fix, per kernel's own research-before-coding rule. Confirm behavior from live /autocompact and /context output in this environment; do not trust the vendor blog numbers alone. Choose one of the three fixes named in the request (lower the threshold, set /autocompact 1M in session-start.sh, or make the threshold dynamic) and record which one and why."
    ],
    "deadline": "2026-12-09T12:00:00-08:00",
    "do_what": "Verify the live auto-compact threshold, then fix the context-mgmt handoff rule so kernel's manifest handoff fires before Claude Code's native auto-compact.",
    "done_when": "The live auto-compact point is confirmed from actual output, the context-mgmt threshold sits safely below it (or session-start.sh sets /autocompact 1M), and the token-budget research note no longer states the outdated 967K assumption.",
    "example": "Claude Code 2.1.334 moved the default auto-compact point to about 367K tokens on a 1M window (about 37%), while skills/context-mgmt/SKILL.md still says to hand off at ~60% (600K). A session crossing 37% today gets a native auto-compact summary instead of kernel's governed kernel.handoff/v1 manifest, which defeats the CLAUDE.md manifest_runtime claim that resumes reconstruct bounded state from manifests, never whole conversations.",
    "key_files": [
      "skills/context-mgmt/SKILL.md (line 23 prescribes compacting or handing off proactively at ~60% capacity)",
      "hooks/scripts/session-start.sh",
      "_meta/research/token-budget-research.md (dated 2026-03-25)"
    ],
    "known_failure_modes": [
      "The vendor's own docs were still inaccurate as of 2026-12-04 per the source article, so verify behavior directly rather than trusting docs or the changelog alone. Do not assume /context percentages use the full 1M window as the denominator; confirm what the denominator is."
    ],
    "layer": 2,
    "non_goals": [
      "No change to the handoff manifest format (skills/handoff/SKILL.md)",
      "No change to any other skill's thresholds"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "kernel-claude #279 (this issue). kernel-claude #282 improvement 1 explains why this issue was never implemented: bot-filed issues could not trigger claude.yml. Two runner attempts on 2026-12-05 both blocked on Claude Code authentication (loggedIn=false); no code changed."
    ],
    "route": "Directly-dispatched Studio agent, not the runner queue. The runner is offline.",
    "simplify": "Exempt. This is a threshold correction; there is nothing to delete. If the dynamic-threshold option is chosen, delete the hardcoded 60% figure rather than keeping both.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Claude Code 2.1.334 lowered the default auto-compact point to ~37% of the window, below kernel's 60% handoff rule. The issue asks to confirm the live threshold first, then fix the rule so the manifest ceremony still happens first. The live behavior must be confirmed from real output, not from the changelog.",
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
        "source": "ariaxhan/kernel-claude issue #279, body, filed by app/github-actions 2026-12-05T21:42:55Z",
        "text": "## What should be built?\n\nClaude Code 2.1.334 (shipped 2026-12-04) changed the default compaction threshold: \"On `auto`, compaction starts at about 367K tokens; with the full window it is about 967K\" (source: vandeblaak.com Claude Code news roundup, 2026-12-04, citing the official changelog). In plain terms: on a 1M-token-window model, the *default* auto-compact point moved from ~967K (~97% of window) down to ~367K (~37% of window) — roughly 2.6x more aggressive than before. `/autocompact 1M` restores the old full-window behavior; this is opt-in now, not default.\n\n`skills/context-mgmt/SKILL.md:23` currently prescribes: \"Monitor context usage. Compact or hand off proactively at ~60% capacity — not 80%, not at limit.\" That 60% figure (600K tokens on a 1M window) was chosen to compact *before* reaching the window limit. It now sits *above* the new default auto-compact point (~37%). If `/context`'s percentage is computed against the full 1M window (not against the new auto-compact point), kernel's own proactive-handoff rule fires too late: Claude Code's native auto-compact silently fires first at ~37%, replacing history with a generic summary before kernel's `kernel.handoff/v1` manifest ceremony (skills/handoff/SKILL.md) ever triggers.\n\nThis matters specifically because of kernel's own architecture claim in `CLAUDE.md` `<manifest_runtime>`: \"resumes reconstruct bounded state from manifests, never inherit whole conversations.\" A native auto-compact firing first produces an *un*-governed summary, not a manifest — defeating the stated design for every session that crosses ~37% before kernel's 60% check runs.\n\nAction: verify first (per kernel's own research-before-coding philosophy), then fix.\n1. Confirm via `/autocompact` (no args, prints current setting) and `/context` what the actual live threshold and percentage denominator are in this environment/model.\n2. If confirmed stale: either (a) lower `skills/context-mgmt/SKILL.md`'s proactive threshold to sit below the live default auto-compact point, or (b) have `hooks/scripts/session-start.sh` set/recommend `/autocompact 1M` so kernel's existing 60% rule stays valid, or (c) make the threshold dynamic (query `/autocompact` rather than hardcoding a percentage).\n3. Update `_meta/research/token-budget-research.md` (dated 2026-03-25, assumes \"Remaining for conversation: 967,350 tokens (96.7%)\") — that assumption is the one the 60% rule was built on and is now outdated.\n\n## Files likely affected\n\n- skills/context-mgmt/SKILL.md\n- hooks/scripts/session-start.sh\n- _meta/research/token-budget-research.md\n\n## Scope\n\nSmall (1-3 files)\n\n## Done when\n\n- [ ] Live `/autocompact` + `/context` behavior in this environment is confirmed (paste actual output, not the vendor's blog numbers alone)\n- [ ] `skills/context-mgmt/SKILL.md`'s proactive-handoff threshold sits safely below the confirmed live auto-compact point, or session-start.sh is updated to set `/autocompact 1M`\n- [ ] `_meta/research/token-budget-research.md` no longer states the ~967K-remaining assumption as current\n\n## Additional context\n\nSource: \"FRIDAY Claude Code news, 4 December 2026: auto-compact at 400K, REVIEW.md in /code-review and a new look in VS Code\" — https://www.vandeblaak.com/blog/friday-claude-code-nieuws-2026-12-04/?lang=en"
      }
    ]
  },
  "title": "context-mgmt's '~60% capacity' handoff trigger is now later than Claude Code's own default auto-compact point"
}
```
<!-- /vaults.issue/v1 -->

</details>

