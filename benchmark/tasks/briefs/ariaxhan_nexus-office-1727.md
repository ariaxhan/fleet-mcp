Owner: Nexus Office chat

## Goal
Trial Clef 2 (`@cf/cloudflare/clef-2`) as the Attest re-score model in a staging copy of the gate worker; adopt only on measured improvement.

### Deadline
2026-12-13T17:00:00-08:00

## Acceptance
- [ ] In a staging copy of the gate worker, the re-score tier calls `@cf/cloudflare/clef-2` and replays the same questions over recorded past verdicts; verdicts, probabilities and latency compared against the persisted full-Clef rows.
- [ ] Adopt only on measured improvement: higher agreement with the recorded outcomes that shipped, no new holds, and latency at or below full Clef.

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/nexus-office/issues/1727 legacy body by ariaxhan created 2026-12-11T19:26:27Z, fetched 2026-12-11T22:00Z (body SHA256 40dc18f14d45535b22ea39ec4176338e9cb5fa33eb9b7e7def34432b0a26ac69); explicit canonical migration preserves the entire legacy body verbatim

> ## Feature
> Cloudflare shipped Clef 2 (`@cf/cloudflare/clef-2`) on Workers AI, Dec 11 2026: https://developers.cloudflare.com/changelog/post/2026-12-11-clef-2-workers-ai/
> 
> ## Why this is a delta, not a discovery
> Attest already runs Clef in production. The gate worker (~/workspace/attest-build/gate-worker/src/index.js, live version 5cecf40b) calls `@cf/cloudflare/clef-flash` for every change and `@cf/cloudflare/clef` for re-scores of holds and low-confidence verdicts. Clef 2 is a same-price, same-API successor to full Clef only: $0.24/M input tokens, same question types (noul/choice/score), same 64-question limit, same response format. Migration is a model-ID change. There is no clef-2-flash, so the flash tier is untouched.
> 
> ## What changed vs deployed Clef
> - Accuracy: large gains on classification and reasoning (MMLU-Pro 91.0 vs 66.0, PhishNChips 99.8 vs 79.4, When2Call 96.7 vs 72.5, BANKING77 96.0 vs 94.1). ToolRet is a small regression (65.3 vs 69.1 nDCG@10).
> - Speed: ~100 ms typical, up to 2.7x faster than Clef on long inputs.
> - Images: up to 32 per request (was 4). No Attest use: evidence is text manifests and diffs.
> 
> ## Trial: what it would prove
> In a staging copy of the gate worker, point the re-score tier at `@cf/cloudflare/clef-2` (model selector `clef-2`) and replay the same questions over recorded past verdicts. Compare verdicts and probabilities against the full-Clef rows already persisted, and measure latency. Adopt only on measured improvement: higher agreement with the recorded outcomes that shipped, no new holds, and latency at or below full Clef.
> 
> ## Scope
> - Staging only. Do not touch the production gate worker or the 0.85 platform default threshold.
> - No flash-tier change.
> - Do not adopt the experimental `ai.decision()` wrapper from the Dec 9 createAI entry; this trial uses the plain `env.AI.run()` path Attest already uses.
> 
> ## Source
> Changelog: https://developers.cloudflare.com/changelog/post/2026-12-11-clef-2-workers-ai/

Text SHA256: `40dc18f14d45535b22ea39ec4176338e9cb5fa33eb9b7e7def34432b0a26ac69`

## Layer 2 - Engineered instruction

### Do what
Point the staging gate worker's re-score tier at `@cf/cloudflare/clef-2` (model selector `clef-2`), replay recorded past verdicts, compare and measure.

### Done when
Both acceptance conditions hold, with the comparison recorded.

### Non-goals
- The production gate worker
- The 0.85 platform default threshold
- Any flash-tier change
- The experimental ai.decision() wrapper from the Dec 9 createAI entry

### Key files
- ~/workspace/attest-build/gate-worker/src/index.js (live version 5cecf40b)

### Constraints
- Staging only
- Use the plain env.AI.run() path Attest already uses

### Prior work
- Attest runs clef-flash for every change and full clef for re-scores of holds and low-confidence verdicts

### Route
Model-ID change in a staging copy, replay, compare.

### Simplify
Same price and API as full Clef; migration is a model-ID change.

### Concrete example
Replay a held verdict through clef-2 and compare probability and latency with its persisted full-Clef row.

### Known failure modes
- ToolRet small regression (65.3 vs 69.1 nDCG@10)
- No clef-2-flash exists

### Who can do it
lane

### Needs GUI session
no - Workers AI calls and staging worker only

### Deadline
2026-12-13T17:00:00-08:00

## Interpretation
Acceptance derived from the legacy "Trial: what it would prove" section (no Acceptance heading in the legacy body).

### Artifacts
- https://developers.cloudflare.com/changelog/post/2026-12-11-clef-2-workers-ai/

### Evidence
- Changelog https://developers.cloudflare.com/changelog/post/2026-12-11-clef-2-workers-ai/: MMLU-Pro 91.0 vs 66.0, PhishNChips 99.8 vs 79.4, When2Call 96.7 vs 72.5, BANKING77 96.0 vs 94.1; ~100 ms typical, up to 2.7x faster on long inputs.

### Never contains
- secret or credential values
- production gate worker changes

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "In a staging copy of the gate worker, the re-score tier calls `@cf/cloudflare/clef-2` and replays the same questions over recorded past verdicts; verdicts, probabilities and latency compared against the persisted full-Clef rows."
    },
    {
      "done": false,
      "text": "Adopt only on measured improvement: higher agreement with the recorded outcomes that shipped, no new holds, and latency at or below full Clef."
    }
  ],
  "artifacts": [
    "https://developers.cloudflare.com/changelog/post/2026-12-11-clef-2-workers-ai/"
  ],
  "deadline": "2026-12-13T17:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Changelog https://developers.cloudflare.com/changelog/post/2026-12-11-clef-2-workers-ai/: MMLU-Pro 91.0 vs 66.0, PhishNChips 99.8 vs 79.4, When2Call 96.7 vs 72.5, BANKING77 96.0 vs 94.1; ~100 ms typical, up to 2.7x faster on long inputs."
  ],
  "goal": "Trial Clef 2 (`@cf/cloudflare/clef-2`) as the Attest re-score model in a staging copy of the gate worker; adopt only on measured improvement.",
  "instruction": {
    "constraints": [
      "Staging only",
      "Use the plain env.AI.run() path Attest already uses"
    ],
    "deadline": "2026-12-13T17:00:00-08:00",
    "do_what": "Point the staging gate worker's re-score tier at `@cf/cloudflare/clef-2` (model selector `clef-2`), replay recorded past verdicts, compare and measure.",
    "done_when": "Both acceptance conditions hold, with the comparison recorded.",
    "example": "Replay a held verdict through clef-2 and compare probability and latency with its persisted full-Clef row.",
    "key_files": [
      "~/workspace/attest-build/gate-worker/src/index.js (live version 5cecf40b)"
    ],
    "known_failure_modes": [
      "ToolRet small regression (65.3 vs 69.1 nDCG@10)",
      "No clef-2-flash exists"
    ],
    "layer": 2,
    "needs_gui_session": "no - Workers AI calls and staging worker only",
    "non_goals": [
      "The production gate worker",
      "The 0.85 platform default threshold",
      "Any flash-tier change",
      "The experimental ai.decision() wrapper from the Dec 9 createAI entry"
    ],
    "note": "Migrated 2026-12-11 from the legacy body (verbatim in Layer 1) to carry a deadline in GitHub; substance unchanged.",
    "prior_work": [
      "Attest runs clef-flash for every change and full clef for re-scores of holds and low-confidence verdicts"
    ],
    "route": "Model-ID change in a staging copy, replay, compare.",
    "simplify": "Same price and API as full Clef; migration is a model-ID change.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Acceptance derived from the legacy \"Trial: what it would prove\" section (no Acceptance heading in the legacy body).",
  "never_contains": [
    "secret or credential values",
    "production gate worker changes"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "requests": [
      {
        "source": "https://github.com/ariaxhan/nexus-office/issues/1727 legacy body by ariaxhan created 2026-12-11T19:26:27Z, fetched 2026-12-11T22:00Z (body SHA256 40dc18f14d45535b22ea39ec4176338e9cb5fa33eb9b7e7def34432b0a26ac69); explicit canonical migration preserves the entire legacy body verbatim",
        "text": "## Feature\nCloudflare shipped Clef 2 (`@cf/cloudflare/clef-2`) on Workers AI, Dec 11 2026: https://developers.cloudflare.com/changelog/post/2026-12-11-clef-2-workers-ai/\n\n## Why this is a delta, not a discovery\nAttest already runs Clef in production. The gate worker (~/workspace/attest-build/gate-worker/src/index.js, live version 5cecf40b) calls `@cf/cloudflare/clef-flash` for every change and `@cf/cloudflare/clef` for re-scores of holds and low-confidence verdicts. Clef 2 is a same-price, same-API successor to full Clef only: $0.24/M input tokens, same question types (noul/choice/score), same 64-question limit, same response format. Migration is a model-ID change. There is no clef-2-flash, so the flash tier is untouched.\n\n## What changed vs deployed Clef\n- Accuracy: large gains on classification and reasoning (MMLU-Pro 91.0 vs 66.0, PhishNChips 99.8 vs 79.4, When2Call 96.7 vs 72.5, BANKING77 96.0 vs 94.1). ToolRet is a small regression (65.3 vs 69.1 nDCG@10).\n- Speed: ~100 ms typical, up to 2.7x faster than Clef on long inputs.\n- Images: up to 32 per request (was 4). No Attest use: evidence is text manifests and diffs.\n\n## Trial: what it would prove\nIn a staging copy of the gate worker, point the re-score tier at `@cf/cloudflare/clef-2` (model selector `clef-2`) and replay the same questions over recorded past verdicts. Compare verdicts and probabilities against the full-Clef rows already persisted, and measure latency. Adopt only on measured improvement: higher agreement with the recorded outcomes that shipped, no new holds, and latency at or below full Clef.\n\n## Scope\n- Staging only. Do not touch the production gate worker or the 0.85 platform default threshold.\n- No flash-tier change.\n- Do not adopt the experimental `ai.decision()` wrapper from the Dec 9 createAI entry; this trial uses the plain `env.AI.run()` path Attest already uses.\n\n## Source\nChangelog: https://developers.cloudflare.com/changelog/post/2026-12-11-clef-2-workers-ai/"
      }
    ]
  },
  "title": "Trial: Clef 2 as the Attest re-score model (replacing full Clef)"
}
```
<!-- /vaults.issue/v1 -->

</details>


