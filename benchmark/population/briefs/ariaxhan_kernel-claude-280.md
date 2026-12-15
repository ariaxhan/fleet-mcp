Owner: kernel-claude lane

## Goal
Kernel's review methodology applies automatically under native /code-review and /ship, with no behavior change required from the user.

### Deadline
2026-12-09T12:00:00-08:00

## Acceptance
- [ ] REVIEW.md exists at repo root, distilled from skills/review/SKILL.md's Big 5, confidence threshold, and top ai-code-anti-patterns.md items
- [ ] A local /code-review run after adding the file is confirmed to surface its rules
- [ ] A decision is recorded on host-project scaffolding (done now, or explicitly deferred with a reason)

## Layer 1 - Source record (verbatim)

Source: ariaxhan/kernel-claude issue #280, body, filed by app/github-actions 2026-12-05T21:43:12Z

> ## What should be built?
> 
> Claude Code 2.1.333 added native support for a repo-root `REVIEW.md` file read by `/code-review`; 2.1.334 (2026-12-04) extended this to also read `REVIEW.md` in parent directories of changed files, and the same rules now apply during `/ship` (source: vandeblaak.com Claude Code roundup, 2026-12-04, citing the changelog — "Teams with existing REVIEW.md files for GitHub's Code Review service will see those same rules apply locally and during `/ship` operations").
> 
> kernel-claude ships a genuinely deep review methodology — `skills/review/SKILL.md` (Big 5 quality checks, &gt;80% confidence threshold, APPROVE/REQUEST CHANGES/COMMENT verdict), `agents/reviewer.md` (11-phase adversarial protocol including a security phase), and `_meta/research/ai-code-anti-patterns.md` — but none of it is visible to the *native* `/code-review` or `/ship` commands. Confirmed by `find . -maxdepth 2 -iname REVIEW.md` returning nothing: the repo has no `REVIEW.md` at all. Today, kernel's review rigor is only applied when someone explicitly invokes `/kernel:review` or the `reviewer`/`adversary` agents — anyone (including kernel's own maintainers) who runs the plain native `/code-review` or `/ship` gets zero of it.
> 
> This is a cheap, high-leverage integration point: a `REVIEW.md` distilled from the existing skill (Big 5 checklist + the &gt;80%-confidence bar + the top security anti-patterns from `ai-code-anti-patterns.md`) would make kernel's quality bar apply automatically on the surface most people actually use day-to-day, with no behavior change required from the user.
> 
> Action:
> 1. Author `REVIEW.md` at the kernel-claude repo root — a condensed pointer/checklist version of `skills/review/SKILL.md`'s Big 5 + confidence threshold + the highest-signal items from `_meta/research/ai-code-anti-patterns.md`, not a duplicate of the full skill.
> 2. Decide whether this should also be scaffolded into host projects when kernel is installed as a plugin elsewhere (consistent with the existing rule that "project-specific artifacts scaffold into the host project, not the plugin" — `CLAUDE.md` `&lt;anti_patterns&gt;` `promote_learning_to_prose`). If so, note the scaffold hook/skill that should generate it (e.g. `skills/init/SKILL.md` or `skills/governance-sync/SKILL.md`).
> 3. Confirm native pickup: run `/code-review` locally after adding the file and verify the rules surface in its output (the vendor's own docs were still inaccurate as of 2026-12-04 per the source article — verify behavior directly rather than trusting docs or the changelog alone).
> 
> ## Files likely affected
> 
> - REVIEW.md (new, repo root)
> - skills/init/SKILL.md or skills/governance-sync/SKILL.md (if host-project scaffolding is in scope)
> 
> ## Scope
> 
> Small (1-2 files)
> 
> ## Done when
> 
> - [ ] REVIEW.md exists at repo root, distilled from skills/review/SKILL.md's Big 5 + confidence threshold + top ai-code-anti-patterns.md items
> - [ ] A local `/code-review` run after adding the file is confirmed (not assumed) to surface its rules
> - [ ] A decision is recorded on host-project scaffolding (do it now, or explicitly defer with a reason)
> 
> ## Additional context
> 
> Source: "FRIDAY Claude Code news, 4 December 2026: auto-compact at 400K, REVIEW.md in /code-review and a new look in VS Code" — https://www.vandeblaak.com/blog/friday-claude-code-nieuws-2026-12-04/?lang=en

Text SHA256: `1a6d9b07df3999081aa55bb372d6d15b1e9eab132267328894873aed8ddd22e1`

## Layer 2 - Engineered instruction

### Do what
Author a repo-root REVIEW.md distilled from kernel's review methodology and confirm native /code-review picks it up.

### Done when
REVIEW.md exists at the repo root, a local /code-review run is confirmed to surface its rules, and a scaffolding decision is recorded.

### Non-goals
- Do not duplicate the full review skill into REVIEW.md; it is a condensed pointer and checklist
- No behavior change is required from users

### Key files
- REVIEW.md (new, repo root)
- skills/review/SKILL.md (Big 5 quality checks, &gt;80% confidence threshold, APPROVE/REQUEST CHANGES/COMMENT verdict)
- agents/reviewer.md (11-phase adversarial protocol including a security phase)
- _meta/research/ai-code-anti-patterns.md
- skills/init/SKILL.md or skills/governance-sync/SKILL.md (only if host-project scaffolding is in scope)

### Constraints
- Verify native pickup by running /code-review locally after adding the file; do not trust the vendor docs or changelog alone, since the vendor's own docs were still inaccurate as of 2026-12-04 per the source article. Follow the existing rule that project-specific artifacts scaffold into the host project, not the plugin (CLAUDE.md &lt;anti_patterns&gt; promote_learning_to_prose) when deciding the scaffolding question.

### Prior work
- kernel-claude #280 (this issue). kernel-claude #282 improvement 1 explains why this issue was never implemented: bot-filed issues could not trigger claude.yml. Two runner attempts on 2026-12-05 both blocked on Claude Code authentication (loggedIn=false); no code changed.

### Route
Directly-dispatched Studio agent, not the runner queue. The runner is offline.

### Simplify
Exempt. This is a new distilled file, not a deletion; the distillation itself is the simplification (a condensed checklist instead of a duplicate of the full skill).

### Concrete example
Claude Code 2.1.333 added native support for a repo-root REVIEW.md read by /code-review, and 2.1.334 extended it to parent directories of changed files and to /ship. Today kernel's review rigor only applies when someone explicitly invokes /kernel:review or the reviewer/adversary agents; anyone running plain native /code-review or /ship gets zero of it. A distilled REVIEW.md makes kernel's quality bar apply automatically on the surface most people actually use.

### Known failure modes
- Confirming pickup by reading docs instead of running /code-review locally; the source article says the vendor docs were inaccurate as of 2026-12-04. Duplicating the full skill instead of distilling it, which would create a second copy to keep in sync.

### Who can do it
lane

### Needs GUI session
yes - needs an authenticated interactive Claude Code session for native /code-review; a lane cannot provide one (the nested claude CLI reported loggedIn=false in 9 attempts on Dec 10)

### Deadline
2026-12-09T12:00:00-08:00

## Interpretation
Claude Code now reads a repo-root REVIEW.md natively, but kernel's deep review methodology lives only in its skill and agents, invisible to the native commands. The issue asks for a distilled REVIEW.md, a live confirmation that the native command surfaces it, and a recorded decision on whether host projects get one scaffolded too.

### Artifacts
- REVIEW.md (new, repo root)
- skills/review/SKILL.md
- _meta/research/ai-code-anti-patterns.md

### Evidence
- Confirmed by find . -maxdepth 2 -iname REVIEW.md returning nothing: the repo has no REVIEW.md at all (stated in the issue).
- Source article cited in the issue: "FRIDAY Claude Code news, 4 December 2026" at https://www.vandeblaak.com/blog/friday-claude-code-nieuws-2026-12-04/?lang=en
- Runner execution record on #280: 2 attempts on 2026-12-05, both blocker on Claude Code authentication unavailable (loggedIn=false, authMethod=none); 0 commits, 0 files.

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
      "text": "REVIEW.md exists at repo root, distilled from skills/review/SKILL.md's Big 5, confidence threshold, and top ai-code-anti-patterns.md items"
    },
    {
      "done": false,
      "text": "A local /code-review run after adding the file is confirmed to surface its rules"
    },
    {
      "done": false,
      "text": "A decision is recorded on host-project scaffolding (done now, or explicitly deferred with a reason)"
    }
  ],
  "artifacts": [
    "REVIEW.md (new, repo root)",
    "skills/review/SKILL.md",
    "_meta/research/ai-code-anti-patterns.md"
  ],
  "deadline": "2026-12-09T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Confirmed by find . -maxdepth 2 -iname REVIEW.md returning nothing: the repo has no REVIEW.md at all (stated in the issue).",
    "Source article cited in the issue: \"FRIDAY Claude Code news, 4 December 2026\" at https://www.vandeblaak.com/blog/friday-claude-code-nieuws-2026-12-04/?lang=en",
    "Runner execution record on #280: 2 attempts on 2026-12-05, both blocker on Claude Code authentication unavailable (loggedIn=false, authMethod=none); 0 commits, 0 files."
  ],
  "goal": "Kernel's review methodology applies automatically under native /code-review and /ship, with no behavior change required from the user.",
  "instruction": {
    "constraints": [
      "Verify native pickup by running /code-review locally after adding the file; do not trust the vendor docs or changelog alone, since the vendor's own docs were still inaccurate as of 2026-12-04 per the source article. Follow the existing rule that project-specific artifacts scaffold into the host project, not the plugin (CLAUDE.md <anti_patterns> promote_learning_to_prose) when deciding the scaffolding question."
    ],
    "deadline": "2026-12-09T12:00:00-08:00",
    "do_what": "Author a repo-root REVIEW.md distilled from kernel's review methodology and confirm native /code-review picks it up.",
    "done_when": "REVIEW.md exists at the repo root, a local /code-review run is confirmed to surface its rules, and a scaffolding decision is recorded.",
    "example": "Claude Code 2.1.333 added native support for a repo-root REVIEW.md read by /code-review, and 2.1.334 extended it to parent directories of changed files and to /ship. Today kernel's review rigor only applies when someone explicitly invokes /kernel:review or the reviewer/adversary agents; anyone running plain native /code-review or /ship gets zero of it. A distilled REVIEW.md makes kernel's quality bar apply automatically on the surface most people actually use.",
    "key_files": [
      "REVIEW.md (new, repo root)",
      "skills/review/SKILL.md (Big 5 quality checks, >80% confidence threshold, APPROVE/REQUEST CHANGES/COMMENT verdict)",
      "agents/reviewer.md (11-phase adversarial protocol including a security phase)",
      "_meta/research/ai-code-anti-patterns.md",
      "skills/init/SKILL.md or skills/governance-sync/SKILL.md (only if host-project scaffolding is in scope)"
    ],
    "known_failure_modes": [
      "Confirming pickup by reading docs instead of running /code-review locally; the source article says the vendor docs were inaccurate as of 2026-12-04. Duplicating the full skill instead of distilling it, which would create a second copy to keep in sync."
    ],
    "layer": 2,
    "needs_gui_session": "yes - needs an authenticated interactive Claude Code session for native /code-review; a lane cannot provide one (the nested claude CLI reported loggedIn=false in 9 attempts on Dec 10)",
    "non_goals": [
      "Do not duplicate the full review skill into REVIEW.md; it is a condensed pointer and checklist",
      "No behavior change is required from users"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "kernel-claude #280 (this issue). kernel-claude #282 improvement 1 explains why this issue was never implemented: bot-filed issues could not trigger claude.yml. Two runner attempts on 2026-12-05 both blocked on Claude Code authentication (loggedIn=false); no code changed."
    ],
    "route": "Directly-dispatched Studio agent, not the runner queue. The runner is offline.",
    "simplify": "Exempt. This is a new distilled file, not a deletion; the distillation itself is the simplification (a condensed checklist instead of a duplicate of the full skill).",
    "who_can_do_it": "lane"
  },
  "interpretation": "Claude Code now reads a repo-root REVIEW.md natively, but kernel's deep review methodology lives only in its skill and agents, invisible to the native commands. The issue asks for a distilled REVIEW.md, a live confirmation that the native command surfaces it, and a recorded decision on whether host projects get one scaffolded too.",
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
        "source": "ariaxhan/kernel-claude issue #280, body, filed by app/github-actions 2026-12-05T21:43:12Z",
        "text": "## What should be built?\n\nClaude Code 2.1.333 added native support for a repo-root `REVIEW.md` file read by `/code-review`; 2.1.334 (2026-12-04) extended this to also read `REVIEW.md` in parent directories of changed files, and the same rules now apply during `/ship` (source: vandeblaak.com Claude Code roundup, 2026-12-04, citing the changelog — \"Teams with existing REVIEW.md files for GitHub's Code Review service will see those same rules apply locally and during `/ship` operations\").\n\nkernel-claude ships a genuinely deep review methodology — `skills/review/SKILL.md` (Big 5 quality checks, >80% confidence threshold, APPROVE/REQUEST CHANGES/COMMENT verdict), `agents/reviewer.md` (11-phase adversarial protocol including a security phase), and `_meta/research/ai-code-anti-patterns.md` — but none of it is visible to the *native* `/code-review` or `/ship` commands. Confirmed by `find . -maxdepth 2 -iname REVIEW.md` returning nothing: the repo has no `REVIEW.md` at all. Today, kernel's review rigor is only applied when someone explicitly invokes `/kernel:review` or the `reviewer`/`adversary` agents — anyone (including kernel's own maintainers) who runs the plain native `/code-review` or `/ship` gets zero of it.\n\nThis is a cheap, high-leverage integration point: a `REVIEW.md` distilled from the existing skill (Big 5 checklist + the >80%-confidence bar + the top security anti-patterns from `ai-code-anti-patterns.md`) would make kernel's quality bar apply automatically on the surface most people actually use day-to-day, with no behavior change required from the user.\n\nAction:\n1. Author `REVIEW.md` at the kernel-claude repo root — a condensed pointer/checklist version of `skills/review/SKILL.md`'s Big 5 + confidence threshold + the highest-signal items from `_meta/research/ai-code-anti-patterns.md`, not a duplicate of the full skill.\n2. Decide whether this should also be scaffolded into host projects when kernel is installed as a plugin elsewhere (consistent with the existing rule that \"project-specific artifacts scaffold into the host project, not the plugin\" — `CLAUDE.md` `<anti_patterns>` `promote_learning_to_prose`). If so, note the scaffold hook/skill that should generate it (e.g. `skills/init/SKILL.md` or `skills/governance-sync/SKILL.md`).\n3. Confirm native pickup: run `/code-review` locally after adding the file and verify the rules surface in its output (the vendor's own docs were still inaccurate as of 2026-12-04 per the source article — verify behavior directly rather than trusting docs or the changelog alone).\n\n## Files likely affected\n\n- REVIEW.md (new, repo root)\n- skills/init/SKILL.md or skills/governance-sync/SKILL.md (if host-project scaffolding is in scope)\n\n## Scope\n\nSmall (1-2 files)\n\n## Done when\n\n- [ ] REVIEW.md exists at repo root, distilled from skills/review/SKILL.md's Big 5 + confidence threshold + top ai-code-anti-patterns.md items\n- [ ] A local `/code-review` run after adding the file is confirmed (not assumed) to surface its rules\n- [ ] A decision is recorded on host-project scaffolding (do it now, or explicitly defer with a reason)\n\n## Additional context\n\nSource: \"FRIDAY Claude Code news, 4 December 2026: auto-compact at 400K, REVIEW.md in /code-review and a new look in VS Code\" — https://www.vandeblaak.com/blog/friday-claude-code-nieuws-2026-12-04/?lang=en"
      }
    ]
  },
  "title": "No REVIEW.md: Claude Code's native /code-review and /ship can't see kernel's review methodology"
}
```
<!-- /vaults.issue/v1 -->

</details>
