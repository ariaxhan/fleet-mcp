Owner: kernel-claude lane

## Goal
The retrospective skill declares the schema version that actually exists and validates.

## Deadline
2026-12-08T12:00:00-08:00

## Acceptance
- [ ] skills/retrospective/SKILL.md no longer declares kernel.retrospective-result/v2 anywhere; both occurrences read v1
- [ ] A retrospective report labeled v1 validates against the real validator

## Layer 1 - Source record (verbatim)

Source: ariaxhan/kernel-claude issue #278, body, finding 1, filed by app/github-actions 2026-12-05T01:45:29Z

> **1. `retrospective` skill declares a schema version the validator rejects - proven, not inferred.**
> `skills/retrospective/SKILL.md` frontmatter (`produces: kernel.retrospective-result/v2`) and the phase-4 body text both say `v2`. Only `schemas/kernel.retrospective-result.v1.schema.json` exists. Firing test run against the real validator:
> ```
> $ python3 orchestration/manifest/kernel-manifest validate /tmp/test-v2.json   # schema: kernel.retrospective-result/v2
> kernel-manifest: unknown schema 'kernel.retrospective-result/v2' (no kernel.retrospective-result.v2.schema.json in schemas/)
> exit 1
> ```
> A v1-labeled report validates fine (confirmed against the real `_meta/reports/retrospective-2026-08-29.json`). Per #236's own PR description the schema was deliberately kept at v1 with additive fields (`intelligence` block, `weaken`/`retire` ops, `belief|pattern|anomaly|question|architecture` artifact types already present in the v1 schema file) - so the fix is the version label, not a new schema.
> - `skills/retrospective/SKILL.md:12` - `kernel.retrospective-result/v2` -&gt; `kernel.retrospective-result/v1`
> - `skills/retrospective/SKILL.md:188` - same string, same fix.

Text SHA256: `5e579511a005deba2504bf6cfb424706061127452bf585e56d217dcfe9a17abf`

## Layer 2 - Engineered instruction

### Do what
Change the retrospective-result schema label from v2 to v1 in skills/retrospective/SKILL.md.

### Done when
No occurrence of kernel.retrospective-result/v2 remains in the skill, and a v1-labeled report validates against the real validator.

### Non-goals
- Do not create a v2 schema file
- Do not change the schema contents

### Key files
- skills/retrospective/SKILL.md (line 12 frontmatter and line 188 phase-4 body text)
- schemas/kernel.retrospective-result.v1.schema.json (the only schema file that exists)

### Constraints
- Change the version label only. The schema was deliberately kept at v1 with additive fields, so the fix is the label, not a new schema.

### Prior work
- kernel-claude #278 (parent retrospective; this issue is its finding 1). Proven, not inferred: a firing test against the real validator returned "kernel-manifest: unknown schema 'kernel.retrospective-result/v2'" with exit 1, while a v1-labeled report validates fine (confirmed against the real _meta/reports/retrospective-2026-08-29.json). Per #236's own PR description the schema was deliberately kept at v1 with additive fields (intelligence block, weaken/retire ops, belief/pattern/anomaly/question/architecture artifact types already present in the v1 schema file).

### Route
Directly-dispatched Studio agent, not the runner queue. The runner is offline.

### Simplify
Exempt. This is a two-line label correction; there is nothing to delete.

### Concrete example
Running python3 orchestration/manifest/kernel-manifest validate /tmp/test-v2.json with schema kernel.retrospective-result/v2 fails with "unknown schema 'kernel.retrospective-result/v2' (no kernel.retrospective-result.v2.schema.json in schemas/)" and exit 1. After this fix, the skill declares v1 and the same report validates.

### Known failure modes
- Creating a new v2 schema file instead of fixing the label would contradict the deliberate decision in #236 to keep the schema at v1 with additive fields.

### Who can do it
lane

## Interpretation
The retrospective skill declares v2 in two places but only a v1 schema file exists, so any v2-labeled report fails validation. The schema was deliberately kept at v1, so the fix is the label, not a new schema.

### Artifacts
- skills/retrospective/SKILL.md
- schemas/kernel.retrospective-result.v1.schema.json

### Evidence
- skills/retrospective/SKILL.md lines 12 and 188 say kernel.retrospective-result/v2; only schemas/kernel.retrospective-result.v1.schema.json exists (verified in the checkout on 2026-12-07).
- Validator firing test quoted in #278: v2 label fails with exit 1; a v1-labeled report validates fine.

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
      "text": "skills/retrospective/SKILL.md no longer declares kernel.retrospective-result/v2 anywhere; both occurrences read v1"
    },
    {
      "done": false,
      "text": "A retrospective report labeled v1 validates against the real validator"
    }
  ],
  "artifacts": [
    "skills/retrospective/SKILL.md",
    "schemas/kernel.retrospective-result.v1.schema.json"
  ],
  "deadline": "2026-12-08T12:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "skills/retrospective/SKILL.md lines 12 and 188 say kernel.retrospective-result/v2; only schemas/kernel.retrospective-result.v1.schema.json exists (verified in the checkout on 2026-12-07).",
    "Validator firing test quoted in #278: v2 label fails with exit 1; a v1-labeled report validates fine."
  ],
  "goal": "The retrospective skill declares the schema version that actually exists and validates.",
  "instruction": {
    "constraints": [
      "Change the version label only. The schema was deliberately kept at v1 with additive fields, so the fix is the label, not a new schema."
    ],
    "deadline": "2026-12-08T12:00:00-08:00",
    "do_what": "Change the retrospective-result schema label from v2 to v1 in skills/retrospective/SKILL.md.",
    "done_when": "No occurrence of kernel.retrospective-result/v2 remains in the skill, and a v1-labeled report validates against the real validator.",
    "example": "Running python3 orchestration/manifest/kernel-manifest validate /tmp/test-v2.json with schema kernel.retrospective-result/v2 fails with \"unknown schema 'kernel.retrospective-result/v2' (no kernel.retrospective-result.v2.schema.json in schemas/)\" and exit 1. After this fix, the skill declares v1 and the same report validates.",
    "key_files": [
      "skills/retrospective/SKILL.md (line 12 frontmatter and line 188 phase-4 body text)",
      "schemas/kernel.retrospective-result.v1.schema.json (the only schema file that exists)"
    ],
    "known_failure_modes": [
      "Creating a new v2 schema file instead of fixing the label would contradict the deliberate decision in #236 to keep the schema at v1 with additive fields."
    ],
    "layer": 2,
    "non_goals": [
      "Do not create a v2 schema file",
      "Do not change the schema contents"
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "kernel-claude #278 (parent retrospective; this issue is its finding 1). Proven, not inferred: a firing test against the real validator returned \"kernel-manifest: unknown schema 'kernel.retrospective-result/v2'\" with exit 1, while a v1-labeled report validates fine (confirmed against the real _meta/reports/retrospective-2026-08-29.json). Per #236's own PR description the schema was deliberately kept at v1 with additive fields (intelligence block, weaken/retire ops, belief/pattern/anomaly/question/architecture artifact types already present in the v1 schema file)."
    ],
    "route": "Directly-dispatched Studio agent, not the runner queue. The runner is offline.",
    "simplify": "Exempt. This is a two-line label correction; there is nothing to delete.",
    "who_can_do_it": "lane"
  },
  "interpretation": "The retrospective skill declares v2 in two places but only a v1 schema file exists, so any v2-labeled report fails validation. The schema was deliberately kept at v1, so the fix is the label, not a new schema.",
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
        "source": "ariaxhan/kernel-claude issue #278, body, finding 1, filed by app/github-actions 2026-12-05T01:45:29Z",
        "text": "**1. `retrospective` skill declares a schema version the validator rejects - proven, not inferred.**\n`skills/retrospective/SKILL.md` frontmatter (`produces: kernel.retrospective-result/v2`) and the phase-4 body text both say `v2`. Only `schemas/kernel.retrospective-result.v1.schema.json` exists. Firing test run against the real validator:\n```\n$ python3 orchestration/manifest/kernel-manifest validate /tmp/test-v2.json   # schema: kernel.retrospective-result/v2\nkernel-manifest: unknown schema 'kernel.retrospective-result/v2' (no kernel.retrospective-result.v2.schema.json in schemas/)\nexit 1\n```\nA v1-labeled report validates fine (confirmed against the real `_meta/reports/retrospective-2026-08-29.json`). Per #236's own PR description the schema was deliberately kept at v1 with additive fields (`intelligence` block, `weaken`/`retire` ops, `belief|pattern|anomaly|question|architecture` artifact types already present in the v1 schema file) - so the fix is the version label, not a new schema.\n- `skills/retrospective/SKILL.md:12` - `kernel.retrospective-result/v2` -> `kernel.retrospective-result/v1`\n- `skills/retrospective/SKILL.md:188` - same string, same fix."
      }
    ]
  },
  "title": "Retrospective skill declares a schema version the validator rejects"
}
````
<!-- /vaults.issue/v1 -->

</details>

