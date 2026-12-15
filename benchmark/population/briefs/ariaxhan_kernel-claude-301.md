Daily KERNEL health check. One real inconsistency found; everything else passed.

## Finding: `ship` skill is tagged no-ambient but doesn't carry the gate

CLAUDE.md:240 tags `ship` with `no-ambient="true"`, and CLAUDE.md:244 claims:
> no-ambient skills carry disable-model-invocation: true — side-effecting or expensive operations never fire without an explicit invocation (test-enforced).

Three things don't match that claim:

1. `skills/ship/SKILL.md` frontmatter (lines 1-9) has no `disable-model-invocation` key — only `name`, `description`, `allowed-tools`, `kernel.kind/version/side_effects/confirmation`. The other 5 no-ambient skills (forge, experiment, init, landing-page, governance-sync) all have it.
2. `orchestration/router/skill_signals.py` has no "MUST NEVER be auto-suggested" exclusion comment or guard for `ship`, unlike forge/init/landing-page/governance-sync, which each call out `disable-model-invocation: true` explicitly in a comment next to their signal list.
3. No test in `tests/` enforces presence of `disable-model-invocation` on no-ambient skills at all (checked `tests/test_governance.py`, `tests/kernel9/measure_ambient.py`, and grepped the whole `tests/` tree) — so "(test-enforced)" in CLAUDE.md:244 is itself inaccurate, independent of the `ship` gap.

`ship` has `side_effects: writes_remote` and pushes/tags releases, so this is safety-adjacent: per I0.15, side-effecting operations should be gated by something enforceable, not left to the router's ordinary signal-matching.

**Suggested fix (pick one):**
- Add `disable-model-invocation: true` to `skills/ship/SKILL.md` frontmatter and a matching exclusion comment in `orchestration/router/skill_signals.py`, to actually match the no-ambient contract; or
- If `ship` is intentionally ambient-suggestable (its own trigger phrases include "push to main", which reads like it's meant to be reachable from a plain request), remove `no-ambient="true"` from CLAUDE.md:240 instead.
- Either way, add a test asserting every skill CLAUDE.md tags `no-ambient="true"` has `disable-model-invocation: true` in its SKILL.md frontmatter, so "(test-enforced)" stops being an aspirational claim.

## Everything else checked clean

- **Structure**: all 10 `agents/*.md` have tools + role content; all 27 `skills/*/SKILL.md` have `name`+`description` frontmatter; no legacy `commands/` directory; CLAUDE.md's `<kernel>` block parses as well-formed XML.
- **Consistency**: every agent/skill/workflow referenced in CLAUDE.md has a matching file, and vice versa — no orphans in either direction. Referenced hook scripts and `orchestration/manifest/kernel-manifest` all exist.
- **AgentDB** (`_meta/agentdb/agent.db.json`): schema at migration 019 (current). 5 contracts in the last ~18 days; 4 lack an explicit `verdict` row but all are confirmed landed via checkpoint entries citing real commit SHAs (#273 → 7c910da, #277 → 970f9d5, #281 → fc2e42f; #275 was a research/pilot task, reviewed not landed-via-commit). Not filing this as a defect, but note: contracts without a closing `verdict` make "is this done" greppable only through checkpoints, not the contract's own close exemplified by the `<contract>` rule. Most recent error-table entry is 2026-09-03 — no active error patterns.
- **Scan**: no live TODO/FIXME/HACK in code — the 9 grep hits are all either documentation discussing the convention (`skills/build/reference/refactor-research.md`, `_meta/reference/output-quality.md`, `agents/scout.md`) or historical handoff notes with open threads (`_meta/handoffs/*.md`, expected to carry stale TODOs as a record). `find -mtime +90` returned 0 files, but that's mtime-after-checkout noise, not a real staleness signal in this environment.

Minor, not filing separately: 4 of 10 agent files (`adversary.md`, `dreamer.md`, `surgeon.md`, `reviewer.md`) don't state their own spawn condition in-file — it's only documented centrally in CLAUDE.md's `<agents>` block. Low severity since the other 6 agent files do state it in-file; consider backfilling for consistency next time one of those four is touched.
