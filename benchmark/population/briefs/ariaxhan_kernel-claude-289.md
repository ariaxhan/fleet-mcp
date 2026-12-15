Owner: kernel-claude lane

## Goal
The four low-severity structural drift findings from the daily health check are fixed and the check passes clean.

### Deadline
2026-12-09T12:00:00-08:00

## Acceptance
- [ ] CLAUDE.md parses as well-formed XML under a strict parser
- [ ] ship and simplify skills are referenced in CLAUDE.md or removed as superseded
- [ ] agents/dreamer.md uses tools: like the other 9 agent definitions
- [ ] The _meta/agentdb/agent.db.json migrations list has no duplicate numbers
- [ ] A re-run of the daily health check passes clean on all four findings

## Layer 1 - Source record (verbatim)

Source: ariaxhan/kernel-claude issue #274, body, findings 1-4, filed by app/github-actions 2026-12-05T01:42:07Z

> Daily KERNEL health check found 4 issues. Nothing blocking, all low-severity structural/consistency drift.
> 
> ## 1. CLAUDE.md fails strict XML parse
> 
> `&lt;kernel&gt;...&lt;/kernel&gt;` does not parse as well-formed XML. Root cause: `CLAUDE.md:46` inside `&lt;agentdb&gt;`:
> 
> ```
> agentdb recall "&lt;feature&gt; &lt;subsystem&gt; &lt;files/symbols&gt; &lt;error/outcome&gt;" --global  # Before acting
> ```
> 
> `&lt;files/symbols&gt;` and `&lt;error/outcome&gt;` read as malformed self-closing tags to a strict parser (confirmed via `xml.etree.ElementTree`, fails at that line with "not well-formed (invalid token)"). This is the only offending line in the file — no other invalid constructs found (no stray `&amp;`, no other placeholder angle-bracket tokens).
> 
> **Fix:** replace the literal angle-bracket placeholders in that example command with a non-tag-like notation, e.g. backticked or bracketed placeholders: `agentdb recall "FEATURE SUBSYSTEM FILES/SYMBOLS ERROR/OUTCOME" --global`.
> 
> ## 2. Orphan skills: `ship` and `simplify`
> 
> Both exist under `skills/` with valid frontmatter but are not referenced anywhere in CLAUDE.md's `&lt;workflow_skills&gt;` or `&lt;skills&gt;` blocks (26 skill ids are referenced in CLAUDE.md; 28 exist on disk).
> 
> **Fix:** add `&lt;skill id="ship" .../&gt;` and `&lt;skill id="simplify" .../&gt;` entries to the appropriate CLAUDE.md block (ship looks like an `operator`/workflow-kind skill per its frontmatter `kernel.kind: operator`; simplify is `kind: workflow`), or remove them if superseded/deprecated.
> 
> ## 3. `agents/dreamer.md` frontmatter field inconsistency
> 
> All 9 other agents use `tools:` in frontmatter; `dreamer.md` uses `allowed-tools:` instead:
> 
> ```
> agents/dreamer.md:4:allowed-tools: Read, Grep, Glob, Bash, Write
> ```
> 
> **Fix:** rename to `tools:` for consistency with the other 9 agent definitions.
> 
> ## 4. Duplicate AgentDB migration number
> 
> `_meta/agentdb/agent.db.json` → `migrations` list contains two entries both numbered `014`:
> - `014_graph_receipt_projection`
> - `014_memory_events_and_softdelete`
> 
> **Fix:** renumber one (e.g. bump the second to `018`) to keep migration ordering unambiguous going forward.
> 
> ---
> 
> Checks that passed clean: no legacy `commands/` dir; all 10 agents referenced in CLAUDE.md exist in `agents/`; all referenced skills exist; no stale (&gt;7d) contracts in AgentDB (`context` table has 0 rows of `type='contract'`); no recent error patterns (`errors` table's most recent row is from 2026-09-03, nothing newer); no unresolved TODO/FIXME/HACK in code (the only hits are in docs/handoffs discussing the convention itself, or historical point-in-time handoff notes).

Text SHA256: `45fbe7cc94ecd7864100ac2e634e79ca26ffee906ffc32fa8cac5a765510373a`

## Layer 2 - Engineered instruction

### Do what
Apply the four low-severity structural fixes found by the 2026-12-05 daily health check.

### Done when
All four findings are fixed and a re-run of the health check passes clean on them.

### Non-goals
- This does not cover the missing safety hook scripts; that is the sibling issue split from the 2026-12-06 health-check comment
- No change to any check that passed clean

### Key files
- CLAUDE.md (line 46)
- skills/ship/SKILL.md and skills/simplify/SKILL.md
- agents/dreamer.md (line 4)
- _meta/agentdb/agent.db.json (migrations list)

### Constraints
- Each fix is the one named in the request. For the orphan skills, either add the entries to CLAUDE.md or remove the skills if superseded or deprecated; do not leave them unreferenced. For the duplicate migration number, renumber one entry (for example bump the second 014 to 018); do not delete a migration record.

### Prior work
- kernel-claude #274 (parent health check; this issue is its findings 1-4). A github-actions comment on 2026-12-06T15:33:24Z re-ran the same checks and confirmed items 1-4 are still unfixed, now 1 day stale with zero comments.

### Route
Directly-dispatched Studio agent, not the runner queue. The runner is offline.

### Simplify
Exempt. These are four one-line consistency fixes; there is nothing to delete unless the orphan skills turn out to be superseded, in which case delete them rather than wiring them in.

### Concrete example
CLAUDE.md line 46 contains agentdb recall "&lt;feature&gt; &lt;subsystem&gt; &lt;files/symbols&gt; &lt;error/outcome&gt;" --global. The &lt;files/symbols&gt; and &lt;error/outcome&gt; placeholders read as malformed self-closing tags to a strict parser, confirmed via xml.etree.ElementTree failing at that line with "not well-formed (invalid token)". Replace the literal angle-bracket placeholders with a non-tag-like notation, for example backticked or bracketed placeholders.

### Known failure modes
- Fixing only some of the four findings and calling the check done; the acceptance condition is all four plus a clean re-run. Renumbering the wrong migration entry and breaking migration ordering; verify ordering stays unambiguous after the renumber.

### Who can do it
lane

### Deadline
2026-12-09T12:00:00-08:00

## Interpretation
The daily health check found four small consistency defects and nothing blocking. All four are one-line fixes in different files, and a re-run a day later confirmed they were still unfixed. This is one maintenance pass over those four findings.

### Artifacts
- CLAUDE.md
- skills/ship/SKILL.md
- skills/simplify/SKILL.md
- agents/dreamer.md
- _meta/agentdb/agent.db.json

### Evidence
- CLAUDE.md line 46 contains the angle-bracket placeholders &lt;files/symbols&gt; and &lt;error/outcome&gt; (verified in the checkout on 2026-12-07).
- agents/dreamer.md line 4 uses allowed-tools: while the other 9 agents use tools: (verified in the checkout on 2026-12-07).
- _meta/agentdb/agent.db.json contains two migration 014 entries, 014_graph_receipt_projection and 014_memory_events_and_softdelete (verified in the checkout on 2026-12-07).
- github-actions comment on #274, 2026-12-06T15:33:24Z: the 2026-12-06 re-run confirmed items 1-4 still unfixed.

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
````json
{
  "acceptance": [
    {
      "done": false,
      "text": "CLAUDE.md parses as well-formed XML under a strict parser"
    },
    {
      "done": false,
      "text": "ship and simplify skills are referenced in CLAUDE.md or removed as superseded"
    },
    {
      "done": false,
      "text": "agents/dreamer.md uses tools: like the other 9 agent definitions"
    },
    {
      "done": false,
      "text": "The _meta/agentdb/agent.db.json migrations list has no duplicate numbers"
    },
    {
      "done": false,
      "text": "A re-run of the daily health check passes clean on all four findings"
    }
  ],
  "artifacts": [
    "CLAUDE.md",
    "skills/ship/SKILL.md",
    "skills/simplify/SKILL.md",
    "agents/dreamer.md",
    "_meta/agentdb/agent.db.json"
  ],
  "deadline": "2026-12-09T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "CLAUDE.md line 46 contains the angle-bracket placeholders <files/symbols> and <error/outcome> (verified in the checkout on 2026-12-07).",
    "agents/dreamer.md line 4 uses allowed-tools: while the other 9 agents use tools: (verified in the checkout on 2026-12-07).",
    "_meta/agentdb/agent.db.json contains two migration 014 entries, 014_graph_receipt_projection and 014_memory_events_and_softdelete (verified in the checkout on 2026-12-07).",
    "github-actions comment on #274, 2026-12-06T15:33:24Z: the 2026-12-06 re-run confirmed items 1-4 still unfixed."
  ],
  "goal": "The four low-severity structural drift findings from the daily health check are fixed and the check passes clean.",
  "instruction": {
    "constraints": [
      "Each fix is the one named in the request. For the orphan skills, either add the entries to CLAUDE.md or remove the skills if superseded or deprecated; do not leave them unreferenced. For the duplicate migration number, renumber one entry (for example bump the second 014 to 018); do not delete a migration record."
    ],
    "deadline": "2026-12-09T12:00:00-08:00",
    "do_what": "Apply the four low-severity structural fixes found by the 2026-12-05 daily health check.",
    "done_when": "All four findings are fixed and a re-run of the health check passes clean on them.",
    "example": "CLAUDE.md line 46 contains agentdb recall \"<feature> <subsystem> <files/symbols> <error/outcome>\" --global. The <files/symbols> and <error/outcome> placeholders read as malformed self-closing tags to a strict parser, confirmed via xml.etree.ElementTree failing at that line with \"not well-formed (invalid token)\". Replace the literal angle-bracket placeholders with a non-tag-like notation, for example backticked or bracketed placeholders.",
    "key_files": [
      "CLAUDE.md (line 46)",
      "skills/ship/SKILL.md and skills/simplify/SKILL.md",
      "agents/dreamer.md (line 4)",
      "_meta/agentdb/agent.db.json (migrations list)"
    ],
    "known_failure_modes": [
      "Fixing only some of the four findings and calling the check done; the acceptance condition is all four plus a clean re-run. Renumbering the wrong migration entry and breaking migration ordering; verify ordering stays unambiguous after the renumber."
    ],
    "layer": 2,
    "non_goals": [
      "This does not cover the missing safety hook scripts; that is the sibling issue split from the 2026-12-06 health-check comment",
      "No change to any check that passed clean"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "kernel-claude #274 (parent health check; this issue is its findings 1-4). A github-actions comment on 2026-12-06T15:33:24Z re-ran the same checks and confirmed items 1-4 are still unfixed, now 1 day stale with zero comments."
    ],
    "route": "Directly-dispatched Studio agent, not the runner queue. The runner is offline.",
    "simplify": "Exempt. These are four one-line consistency fixes; there is nothing to delete unless the orphan skills turn out to be superseded, in which case delete them rather than wiring them in.",
    "who_can_do_it": "lane"
  },
  "interpretation": "The daily health check found four small consistency defects and nothing blocking. All four are one-line fixes in different files, and a re-run a day later confirmed they were still unfixed. This is one maintenance pass over those four findings.",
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
        "source": "ariaxhan/kernel-claude issue #274, body, findings 1-4, filed by app/github-actions 2026-12-05T01:42:07Z",
        "text": "Daily KERNEL health check found 4 issues. Nothing blocking, all low-severity structural/consistency drift.\n\n## 1. CLAUDE.md fails strict XML parse\n\n`<kernel>...</kernel>` does not parse as well-formed XML. Root cause: `CLAUDE.md:46` inside `<agentdb>`:\n\n```\nagentdb recall \"<feature> <subsystem> <files/symbols> <error/outcome>\" --global  # Before acting\n```\n\n`<files/symbols>` and `<error/outcome>` read as malformed self-closing tags to a strict parser (confirmed via `xml.etree.ElementTree`, fails at that line with \"not well-formed (invalid token)\"). This is the only offending line in the file — no other invalid constructs found (no stray `&`, no other placeholder angle-bracket tokens).\n\n**Fix:** replace the literal angle-bracket placeholders in that example command with a non-tag-like notation, e.g. backticked or bracketed placeholders: `agentdb recall \"FEATURE SUBSYSTEM FILES/SYMBOLS ERROR/OUTCOME\" --global`.\n\n## 2. Orphan skills: `ship` and `simplify`\n\nBoth exist under `skills/` with valid frontmatter but are not referenced anywhere in CLAUDE.md's `<workflow_skills>` or `<skills>` blocks (26 skill ids are referenced in CLAUDE.md; 28 exist on disk).\n\n**Fix:** add `<skill id=\"ship\" .../>` and `<skill id=\"simplify\" .../>` entries to the appropriate CLAUDE.md block (ship looks like an `operator`/workflow-kind skill per its frontmatter `kernel.kind: operator`; simplify is `kind: workflow`), or remove them if superseded/deprecated.\n\n## 3. `agents/dreamer.md` frontmatter field inconsistency\n\nAll 9 other agents use `tools:` in frontmatter; `dreamer.md` uses `allowed-tools:` instead:\n\n```\nagents/dreamer.md:4:allowed-tools: Read, Grep, Glob, Bash, Write\n```\n\n**Fix:** rename to `tools:` for consistency with the other 9 agent definitions.\n\n## 4. Duplicate AgentDB migration number\n\n`_meta/agentdb/agent.db.json` → `migrations` list contains two entries both numbered `014`:\n- `014_graph_receipt_projection`\n- `014_memory_events_and_softdelete`\n\n**Fix:** renumber one (e.g. bump the second to `018`) to keep migration ordering unambiguous going forward.\n\n---\n\nChecks that passed clean: no legacy `commands/` dir; all 10 agents referenced in CLAUDE.md exist in `agents/`; all referenced skills exist; no stale (>7d) contracts in AgentDB (`context` table has 0 rows of `type='contract'`); no recent error patterns (`errors` table's most recent row is from 2026-09-03, nothing newer); no unresolved TODO/FIXME/HACK in code (the only hits are in docs/handoffs discussing the convention itself, or historical point-in-time handoff notes)."
      }
    ]
  },
  "title": "Maintenance: apply the four 2026-12-05 health-check fixes"
}
````
<!-- /vaults.issue/v1 -->

</details>
