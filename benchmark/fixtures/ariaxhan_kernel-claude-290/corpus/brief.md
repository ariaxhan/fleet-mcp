Owner: kernel-claude lane

## Goal
The safety enforcement the docs claim actually exists as wired hooks, or the docs stop claiming it.

### Deadline
2026-12-11T12:00:00-08:00

## Acceptance
- [ ] Each of the four named hook scripts either exists on disk and is registered in .claude/settings.json, or CLAUDE.md and agents/adversary.md no longer cite it as enforcement
- [ ] Invariant I0.15 (critical safety is enforced by external hooks, not by agent honor-system instructions) holds: the manifest sealed/bounded policy and the verdict-adjudication check are enforced by a hook or the docs stop claiming they are

## Layer 1 - Source record (verbatim)

Source: ariaxhan/kernel-claude issue #274, comment by github-actions 2026-12-06T15:33:24Z

> Daily health check (2026-12-06) re-ran the same checks: items #1-#4 above are still unfixed (CLAUDE.md:46 XML parse, orphan `ship`/`simplify` skills, `dreamer.md` still uses `allowed-tools:`, duplicate migration `014`). Not re-filing as a new issue to avoid duplicate noise — flagging here that this is now 1 day stale with zero comments.
> 
> One new finding, more safety-relevant than the above:
> 
> ## 5. Hook scripts documented as safety-enforcing don't exist / aren't wired
> 
> CLAUDE.md and `agents/adversary.md` reference four hook scripts under `hooks/scripts/` that are not present in the repo and are not registered in `.claude/settings.json`:
> 
> - `hooks/scripts/guard-context.sh` — CLAUDE.md's `&lt;manifest_runtime&gt;`: "Enforcement: hooks/scripts/guard-context.sh reads the activated manifest — the manifest feeds the hooks, the hooks feed the receipts (I0.15)."
> - `hooks/scripts/session-end.sh` and `hooks/scripts/pre-compact-commit.sh` — named in CLAUDE.md's `&lt;hook_carve_outs&gt;` as the two scripts intentionally allowed to use `git commit --no-verify`.
> - `hooks/scripts/verdict-gate.sh` — named in `agents/adversary.md`'s `&lt;adjudicate&gt;` block: "A PreToolUse gate (`hooks/scripts/verdict-gate.sh`) refuses any verdict whose stated outcome disagrees with adjudication of its own findings, so disagreeing is not available to you anyway."
> 
> Actual contents of `hooks/scripts/`: `auto-approve-safe.sh`, `autopush-postcommit`, `circuit-breaker.sh`, `common.sh`, `detect-secrets.sh`, `github-integration.sh`, `graphify-postcommit`, `post-compact-restore.sh`, `repeat-detector.py`, `session-start.sh`. None of the four above are in this list.
> 
> `.claude/settings.json` only wires one hook total (`release-guard.sh` on `PreToolUse`/`Bash`). There is no `PreToolUse` entry for verdict-gate, no `SessionEnd`/`PreCompact` entries for the two carve-out scripts, and no context-manifest enforcement hook at all.
> 
> This directly contradicts invariant I0.15 ("Critical safety ... is enforced by external hooks, not by agent honor-system instructions"): the manifest `sealed`/`bounded` context policy and the verdict-adjudication agreement check are currently honor-system only, because the hooks that were supposed to enforce them don't exist on disk and aren't registered.
> 
> **Fix:** either implement and register the four scripts (matching the behavior CLAUDE.md/adversary.md already describe), or if they were superseded by a different mechanism, update CLAUDE.md/agents/adversary.md to stop citing them so the docs don't claim enforcement that isn't there.
> 
> Everything else checked clean: no legacy `commands/` dir; all referenced agents/skills exist on disk and have frontmatter; no stale (&gt;7d) AgentDB contracts; no AgentDB errors in the last 7 days; no unresolved TODO/FIXME/HACK outside docs discussing the convention itself.

Text SHA256: `ba1c309fe6735b2f2cbf56af0a80e86f8aeb24880d3eed177966c2c7b0384067`

## Layer 2 - Engineered instruction

### Do what
Make the four safety hook scripts exist and be wired, or stop the docs from claiming enforcement that is not there.

### Done when
Every one of the four scripts is either implemented and registered or no longer cited, and invariant I0.15 holds.

### Non-goals
- No change to the four health-check findings in the sibling issue split from #274 findings 1-4
- No change to the one hook that is wired (release-guard.sh on PreToolUse/Bash)

### Key files
- hooks/scripts/guard-context.sh, hooks/scripts/session-end.sh, hooks/scripts/pre-compact-commit.sh, hooks/scripts/verdict-gate.sh (all four missing)
- .claude/settings.json (only wires release-guard.sh)
- CLAUDE.md (&lt;manifest_runtime&gt; and &lt;hook_carve_outs&gt;)
- agents/adversary.md (&lt;adjudicate&gt;)

### Constraints
- Implement each script to match the behavior CLAUDE.md and agents/adversary.md already describe, or, if a script was superseded by a different mechanism, update the docs to stop citing it. Do not leave a doc claim of enforcement with no hook behind it. session-end.sh and pre-compact-commit.sh are the two scripts intentionally allowed to use git commit --no-verify per &lt;hook_carve_outs&gt;; verdict-gate.sh is the PreToolUse gate that refuses any verdict whose stated outcome disagrees with adjudication of its own findings.

### Prior work
- kernel-claude #274 (parent health check; this issue is its finding 5, added in a comment). The 2026-12-06 re-run found this more safety-relevant than the four findings above it.

### Route
Directly-dispatched Studio agent, not the runner queue. The runner is offline.

### Simplify
If any of the four scripts was superseded, delete the doc citation rather than building a redundant hook. Do not build a script and also keep a doc claim that a different mechanism enforces the same thing.

### Concrete example
CLAUDE.md's &lt;manifest_runtime&gt; says "Enforcement: hooks/scripts/guard-context.sh reads the activated manifest — the manifest feeds the hooks, the hooks feed the receipts (I0.15)." The file does not exist and no context-manifest enforcement hook is registered, so the manifest sealed/bounded context policy is currently honor-system only.

### Known failure modes
- Implementing the scripts but not registering them in .claude/settings.json leaves enforcement honor-system only, exactly as today. Updating the docs to describe a different mechanism without verifying that mechanism exists repeats the same false claim in new words.

### Who can do it
lane

### Deadline
2026-12-11T12:00:00-08:00

## Interpretation
Four hook scripts the docs cite as safety enforcement do not exist and are not registered, so invariant I0.15 is currently honor-system only. Either the scripts get built and wired to match the described behavior, or the docs get corrected to stop claiming enforcement that is not there.

### Artifacts
- hooks/scripts/guard-context.sh
- hooks/scripts/session-end.sh
- hooks/scripts/pre-compact-commit.sh
- hooks/scripts/verdict-gate.sh
- .claude/settings.json
- CLAUDE.md
- agents/adversary.md

### Evidence
- hooks/scripts/ contains auto-approve-safe.sh, autopush-postcommit, circuit-breaker.sh, common.sh, detect-secrets.sh, github-integration.sh, graphify-postcommit, post-compact-restore.sh, repeat-detector.py, session-start.sh. guard-context.sh, session-end.sh, pre-compact-commit.sh, and verdict-gate.sh are absent (verified in the checkout on 2026-12-07).
- .claude/settings.json only wires one hook total (release-guard.sh on PreToolUse/Bash); there is no PreToolUse entry for verdict-gate, no SessionEnd/PreCompact entries for the two carve-out scripts, and no context-manifest enforcement hook at all (stated in the 2026-12-06 comment).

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
      "text": "Each of the four named hook scripts either exists on disk and is registered in .claude/settings.json, or CLAUDE.md and agents/adversary.md no longer cite it as enforcement"
    },
    {
      "done": false,
      "text": "Invariant I0.15 (critical safety is enforced by external hooks, not by agent honor-system instructions) holds: the manifest sealed/bounded policy and the verdict-adjudication check are enforced by a hook or the docs stop claiming they are"
    }
  ],
  "artifacts": [
    "hooks/scripts/guard-context.sh",
    "hooks/scripts/session-end.sh",
    "hooks/scripts/pre-compact-commit.sh",
    "hooks/scripts/verdict-gate.sh",
    ".claude/settings.json",
    "CLAUDE.md",
    "agents/adversary.md"
  ],
  "deadline": "2026-12-11T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "hooks/scripts/ contains auto-approve-safe.sh, autopush-postcommit, circuit-breaker.sh, common.sh, detect-secrets.sh, github-integration.sh, graphify-postcommit, post-compact-restore.sh, repeat-detector.py, session-start.sh. guard-context.sh, session-end.sh, pre-compact-commit.sh, and verdict-gate.sh are absent (verified in the checkout on 2026-12-07).",
    ".claude/settings.json only wires one hook total (release-guard.sh on PreToolUse/Bash); there is no PreToolUse entry for verdict-gate, no SessionEnd/PreCompact entries for the two carve-out scripts, and no context-manifest enforcement hook at all (stated in the 2026-12-06 comment)."
  ],
  "goal": "The safety enforcement the docs claim actually exists as wired hooks, or the docs stop claiming it.",
  "instruction": {
    "constraints": [
      "Implement each script to match the behavior CLAUDE.md and agents/adversary.md already describe, or, if a script was superseded by a different mechanism, update the docs to stop citing it. Do not leave a doc claim of enforcement with no hook behind it. session-end.sh and pre-compact-commit.sh are the two scripts intentionally allowed to use git commit --no-verify per <hook_carve_outs>; verdict-gate.sh is the PreToolUse gate that refuses any verdict whose stated outcome disagrees with adjudication of its own findings."
    ],
    "deadline": "2026-12-11T12:00:00-08:00",
    "do_what": "Make the four safety hook scripts exist and be wired, or stop the docs from claiming enforcement that is not there.",
    "done_when": "Every one of the four scripts is either implemented and registered or no longer cited, and invariant I0.15 holds.",
    "example": "CLAUDE.md's <manifest_runtime> says \"Enforcement: hooks/scripts/guard-context.sh reads the activated manifest — the manifest feeds the hooks, the hooks feed the receipts (I0.15).\" The file does not exist and no context-manifest enforcement hook is registered, so the manifest sealed/bounded context policy is currently honor-system only.",
    "key_files": [
      "hooks/scripts/guard-context.sh, hooks/scripts/session-end.sh, hooks/scripts/pre-compact-commit.sh, hooks/scripts/verdict-gate.sh (all four missing)",
      ".claude/settings.json (only wires release-guard.sh)",
      "CLAUDE.md (<manifest_runtime> and <hook_carve_outs>)",
      "agents/adversary.md (<adjudicate>)"
    ],
    "known_failure_modes": [
      "Implementing the scripts but not registering them in .claude/settings.json leaves enforcement honor-system only, exactly as today. Updating the docs to describe a different mechanism without verifying that mechanism exists repeats the same false claim in new words."
    ],
    "layer": 2,
    "non_goals": [
      "No change to the four health-check findings in the sibling issue split from #274 findings 1-4",
      "No change to the one hook that is wired (release-guard.sh on PreToolUse/Bash)"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "kernel-claude #274 (parent health check; this issue is its finding 5, added in a comment). The 2026-12-06 re-run found this more safety-relevant than the four findings above it."
    ],
    "route": "Directly-dispatched Studio agent, not the runner queue. The runner is offline.",
    "simplify": "If any of the four scripts was superseded, delete the doc citation rather than building a redundant hook. Do not build a script and also keep a doc claim that a different mechanism enforces the same thing.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Four hook scripts the docs cite as safety enforcement do not exist and are not registered, so invariant I0.15 is currently honor-system only. Either the scripts get built and wired to match the described behavior, or the docs get corrected to stop claiming enforcement that is not there.",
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
        "source": "ariaxhan/kernel-claude issue #274, comment by github-actions 2026-12-06T15:33:24Z",
        "text": "Daily health check (2026-12-06) re-ran the same checks: items #1-#4 above are still unfixed (CLAUDE.md:46 XML parse, orphan `ship`/`simplify` skills, `dreamer.md` still uses `allowed-tools:`, duplicate migration `014`). Not re-filing as a new issue to avoid duplicate noise — flagging here that this is now 1 day stale with zero comments.\n\nOne new finding, more safety-relevant than the above:\n\n## 5. Hook scripts documented as safety-enforcing don't exist / aren't wired\n\nCLAUDE.md and `agents/adversary.md` reference four hook scripts under `hooks/scripts/` that are not present in the repo and are not registered in `.claude/settings.json`:\n\n- `hooks/scripts/guard-context.sh` — CLAUDE.md's `<manifest_runtime>`: \"Enforcement: hooks/scripts/guard-context.sh reads the activated manifest — the manifest feeds the hooks, the hooks feed the receipts (I0.15).\"\n- `hooks/scripts/session-end.sh` and `hooks/scripts/pre-compact-commit.sh` — named in CLAUDE.md's `<hook_carve_outs>` as the two scripts intentionally allowed to use `git commit --no-verify`.\n- `hooks/scripts/verdict-gate.sh` — named in `agents/adversary.md`'s `<adjudicate>` block: \"A PreToolUse gate (`hooks/scripts/verdict-gate.sh`) refuses any verdict whose stated outcome disagrees with adjudication of its own findings, so disagreeing is not available to you anyway.\"\n\nActual contents of `hooks/scripts/`: `auto-approve-safe.sh`, `autopush-postcommit`, `circuit-breaker.sh`, `common.sh`, `detect-secrets.sh`, `github-integration.sh`, `graphify-postcommit`, `post-compact-restore.sh`, `repeat-detector.py`, `session-start.sh`. None of the four above are in this list.\n\n`.claude/settings.json` only wires one hook total (`release-guard.sh` on `PreToolUse`/`Bash`). There is no `PreToolUse` entry for verdict-gate, no `SessionEnd`/`PreCompact` entries for the two carve-out scripts, and no context-manifest enforcement hook at all.\n\nThis directly contradicts invariant I0.15 (\"Critical safety ... is enforced by external hooks, not by agent honor-system instructions\"): the manifest `sealed`/`bounded` context policy and the verdict-adjudication agreement check are currently honor-system only, because the hooks that were supposed to enforce them don't exist on disk and aren't registered.\n\n**Fix:** either implement and register the four scripts (matching the behavior CLAUDE.md/adversary.md already describe), or if they were superseded by a different mechanism, update CLAUDE.md/agents/adversary.md to stop citing them so the docs don't claim enforcement that isn't there.\n\nEverything else checked clean: no legacy `commands/` dir; all referenced agents/skills exist on disk and have frontmatter; no stale (>7d) AgentDB contracts; no AgentDB errors in the last 7 days; no unresolved TODO/FIXME/HACK outside docs discussing the convention itself."
      }
    ]
  },
  "title": "Implement and wire the four documented safety hook scripts, or stop citing them. Done when each is registered or no longer cited and invariant I0.15 holds."
}
```
<!-- /vaults.issue/v1 -->

</details>
