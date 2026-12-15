Daily KERNEL health check found 1 issue. Low-severity, non-blocking.

**Stale contract marked `active`: `_meta/contracts/yaml-skill-unification-2026-07-10.md`**

This is the only file in `_meta/contracts/`. It is dated `created: 2026-07-10` and still carries `status: active` — 5 months past the 7-day staleness threshold, and its content is now out of date with the live repo:

- Its stated GOAL is "Remove the kernel commands layer" and "YAML is the canonical machine-readable representation for resumable runtime state." The commands-layer removal is done (0 files under `commands/`, confirmed this run). But `CLAUDE.md`'s `manifest_runtime` block now states JSON is canonical ("stdlib parser, duplicate keys rejected"), not YAML — the contract's core premise was superseded by a later decision and never updated.
- `tests/fixtures/manifests/{handoff,checkpoint}-example.json` reference this file's path as an example `contract_ref`/`ref` string only (not its live content/status), so updating the status field will not break those fixtures.

Fix: update the frontmatter `status:` field to `resolved` or `superseded` (noting JSON won out over YAML), or move the file under a historical/archive location if `_meta/contracts/` is meant to hold only currently-active contracts. No code change required.

---

Checks that passed clean: no legacy `commands/` dir; `CLAUDE.md`'s kernel block parses as valid XML; all 10 agents in `agents/` have frontmatter (name, description, tools) and are referenced in `CLAUDE.md`, all consistently using `tools:` (not `allowed-tools:`); all 28 skills in `skills/*/SKILL.md` have valid frontmatter (name, description with embedded triggers) and are all referenced in `CLAUDE.md`; no orphan agents/skills either direction; AgentDB schema migrations 001-019 are sequential with no duplicates; AgentDB context table's most recent contract-type row is from 2026-12-05 (6 days old, not stale); AgentDB errors table's most recent row is from 2026-09-03 (3+ months old, no active error pattern); no unresolved TODO/FIXME/HACK in non-test files (hits are docs discussing the convention itself or this workflow's own checklist text).

### Do what
Mark _meta/contracts/yaml-skill-unification-2026-07-10.md resolved or superseded (JSON won over YAML), or move it to the historical location.

### Done when
No file in _meta/contracts/ older than 7 days carries status: active, and the example fixtures still pass.

### Who can do it
lane

### Needs GUI session
no - one frontmatter edit and tests

### Deadline
2026-12-18T17:00:00-08:00

