**What should be built?**

Add a provenance field to `agentdb learn` (and thread it through `recall`'s display) so a learning derived from untrusted external content (an issue body, a PR diff from a non-collaborator, scraped web content) is distinguishable from one derived from verified internal reasoning — instead of being recalled and trusted identically.

Context — why this is a real, current gap, not speculative:
- `cmd_learn` (`orchestration/agentdb/agentdb` ~line 675) accepts `--visibility` (agent|human_only|operational) and `--sensitivity` (low|medium|high), but neither is a provenance/trust field — they gate *who sees* a learning, not *where it came from* or *how verified it is*. There is no `source`/`origin` column on `learnings` at all. By contrast, `hypothesis add` (same file, ~line 2431) already accepts `--source`, so this asymmetry is internal to the codebase, not a deliberate scope cut.
- `_recall_emit` (`orchestration/agentdb/agentdb` ~line 1912), the function every `agentdb recall` call renders through, displays `[type] insight ↳ evidence` with no provenance marker, ranked purely by bm25 + hit_count + recency. A once-written, unverified learning becomes indistinguishable from a battle-tested one after a few hits.
- CLAUDE.md's own philosophy is "Pre-load over ask. Mine history upfront, inject context before work starts" and `skills/orchestration/SKILL.md`'s `<knowledge_injection>` block has the orchestrator inject recalled learnings straight into a fresh lane's prompt as trusted briefing material, with no re-verification step.
- This repo already runs write-capable agents against GitHub content (`claude.yml`, gated to OWNER/MEMBER/COLLABORATOR comment *authors* since #293 — but an issue *body* opened+labeled by a collaborator can still quote attacker-influenced text: a forwarded bug report, a pasted external PR description, content pulled in via WebFetch/WebSearch during research). Nothing stops an agent processing that text from calling `agentdb learn pattern "..."` with a plausible but false or adversarially-planted claim, which then recalls into every unrelated future session project-wide with no flag that it came from unvetted text. #293 gates who can *start* a run; nothing gates what a started run is allowed to *write into memory and have trusted later*.
- External validation (Dec 2026 research sweep): "Always-OnAgents: A Survey of Persistent Memory, State, and Governance in LLM Agents" (arxiv 2606.30306) and "A Survey on Long-Term Memory Security in LLM Agents: Attacks, Defenses, and Governance Across the Memory Lifecycle" (arxiv 2604.16548) both frame auto-recalled, provenance-free persistent memory as a fast-growing attack surface for always-on coding agents (cited growth from 14 papers in 2024 to 429 in 2026), precisely because systems that recall and trust stored memory without provenance are the textbook vulnerable shape. KERNEL's recall path matches that shape today.

**Files likely affected**
- `orchestration/agentdb/agentdb` (`cmd_learn`, `_recall_emit`, schema-upgrade path for the new column)
- `orchestration/agentdb/migrations/` — new additive, nullable `source` column on `learnings` (e.g. `internal|issue:<url>|pr:<url>|web:<url>`), PRAGMA-gated like the existing `visibility`/`sensitivity` columns
- `skills/orchestration/SKILL.md` (`<knowledge_injection>`) — require flagging non-internal-sourced learnings when injecting them into a lane's prompt
- `CLAUDE.md` / `<agentdb>` block — document the new flag
- `_meta/research/` — short note citing the external memory-security research grounding this

**Scope**
Medium (3-5 files)

**Done when**
- [ ] `learnings` gains an additive, nullable `source` column (migration, PRAGMA-gated, matches the 008/009 pattern) defaulting to NULL for existing rows — no behavior change for a do-nothing user
- [ ] `agentdb learn` accepts `--source <internal|issue:URL|pr:URL|web:URL>`, defaulting to `internal` when omitted (never silently inferred as verified)
- [ ] `_recall_emit`'s displayed line shows the source when it is not `internal` (e.g. a `[source: pr:...]` suffix) so an agent reading recall output can see when a learning did not originate from internal reasoning
- [ ] `skills/orchestration/SKILL.md`'s `<knowledge_injection>` block says to flag non-internal-sourced learnings when injecting them into a lane's prompt
- [ ] A learning written with `--source pr:https://...` is visibly distinguishable from one written with no flag — verified by running `agentdb learn` with and without `--source` and diffing `agentdb recall` output
- [ ] Existing learnings (pre-migration) continue to recall exactly as before

**Additional context**
This is scoped narrowly to the write/surface side only — it does not touch trigger gating (already handled by #293) and does not attempt automatic trust scoring or a block mechanism, only a visible, queryable provenance field. Pure-additive, non-disruptive.

Sources:
- https://arxiv.org/pdf/2606.30306
- https://arxiv.org/pdf/2604.16548

### Do what
Add an additive `source` field to `agentdb learn`/`learnings` and surface it in `agentdb recall` output and orchestration's knowledge-injection step, so content derived from untrusted external text (issue/PR bodies, web fetches) is distinguishable from internally-verified learnings instead of being recalled and trusted identically.

### Who can do it
lane

### Needs GUI session
no - agentdb script, migration, and skill doc changes only

### Deadline
2026-12-22T17:00:00-08:00
