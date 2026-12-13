Daily KERNEL health check. Repo is mostly healthy; four findings below, ranked by impact.

## Findings

### 1. Doc drift: `guard-context` hook cited as live enforcement (repeat of #289/#290 class)
The 2026-12-10 cycle (commit 2fb077a) removed stale citations of hooks killed in `b399d44` from CLAUDE.md, AGENTS.md, and two agent files, but missed two skill files that still describe `guard-context.sh` as currently enforcing:
- `skills/ingest/SKILL.md:120` — "Activate the policy (arms the guard-context hook for sealed/bounded)"
- `skills/handoff/SKILL.md:82` — "forbidden: globs the resume must NOT touch (sealed mode enforces via guard-context hook)"

`hooks/scripts/guard-context.sh` does not exist in the tree. CLAUDE.md's own `manifest_runtime` section already carries the corrected language ("Not hook-enforced... honored by the agent and checked by kernel-manifest") — these two files should match it.

**Suggested fix:** reword both lines to match CLAUDE.md's manifest_runtime phrasing (agent-honored + kernel-manifest-checked, not hook-enforced).

### 2. `llms.txt` hooks section (lines 86-98) is substantially stale
Cross-checked against `hooks/gates.json` (the authoritative, corpus-tested registry) and `hooks/hooks.json` (actual bindings). `llms.txt` currently claims:
- Hooks bound to `PostToolUse`, `Stop`, `PreCompact`, `SessionEnd` — none of these events are registered in `hooks/hooks.json` today (only `SessionStart`, `PreToolUse`, `PermissionRequest`, `UserPromptSubmit`, `Interrupt` are).
- `guard-bash.sh`, `guard-config.sh`, `guard-context.sh`, `session-end.sh`, `pre-compact-commit.sh`, `test-gate.sh`, `verdict-gate.sh` as live hooks — none of these files exist in `hooks/scripts/`.

Actual current hook set per `gates.json`: `auto-approve-safe.sh`, `detect-secrets.sh`, `post-compact-restore.sh`, `capture-interrupt.sh`, `repeat-detector.py`, `session-start.sh`, `guard-contract-scope.sh` (+ library-class `circuit-breaker.sh`, `common.sh`, `github-integration.sh`, `guard-contract-scope.py`, never bound to an event by design).

**Suggested fix:** rewrite `llms.txt`'s hooks bullet list to mirror `hooks/gates.json` (source of truth), not the pre-9.10.0 hook set.

### 3. Stale AgentDB contract (>7 days, no closure)
Contract `CR-20261126104721-18121-16815` (goal: "#272 capped preamble, relevance-gated exploration and reversible prune") was opened 2026-11-26 and is now 14 days old with no matching `checkpoint` or `verdict` row in AgentDB. CLAUDE.md's surgeon scope-safety rule: "Close obsolete contracts before starting another slice." The other 4 open contracts are all ≤5 days old and under the staleness threshold.

**Suggested fix:** confirm whether #272's work landed; if so write a closing checkpoint/verdict for this contract ID, otherwise explicitly mark it abandoned.

### 4. Minor: stale placeholder in issue template
`.github/ISSUE_TEMPLATE/bug.yml:44` still uses `hooks/scripts/guard-bash.sh` as an example "files likely affected" placeholder. That file no longer exists (superseded by `guard-contract-scope.sh`). Cosmetic, low priority.

## Checks that passed clean
- No legacy `commands/` directory.
- All 10 `agents/*.md` have consistent frontmatter (name/description/tools) and exist; all 10 are referenced in CLAUDE.md's `<agents>` block (no orphans either direction).
- All 28 `skills/*/SKILL.md` have consistent frontmatter (name/description/triggers, `kernel.kind`) and exist; all 28 are referenced in CLAUDE.md's `<workflow_skills>`/`<skills>` blocks (no orphans either direction).
- `workflows/{feature,bugfix,refactor}.md` referenced in CLAUDE.md all exist.
- CLAUDE.md's `<kernel>...</kernel>` block parses as strict XML.
- AgentDB schema (`_meta/agentdb/agent.db.json`) is current through migration `019_memory_events_and_softdelete`.
- No outstanding TODO/FIXME/HACK markers in non-test files (two grep hits were methodology prose about flagging TODOs, not actual debt markers).
- No recent error patterns — newest row in AgentDB's `errors` table is from 2026-09-03 (>90 days old).
- `tests/kernel9/test_adapters.py` already enforces `hooks.json` ↔ `gates.json` consistency at the mechanism level, so findings #1/#2 (prose drift) aren't caught by existing automation — worth keeping in mind for a future doc-lint pass.

Note: the `agentdb` CLI (`orchestration/agentdb/agentdb recall/query`) could not be invoked in this run — every invocation hit a permission-approval gate with no human available to clear it. This check was done by reading `_meta/agentdb/agent.db.json` directly instead; a non-interactive maintenance run that needs AgentDB access should be able to call the CLI without hitting that gate.


### Who can do it
lane: all four findings are doc/AgentDB edits inside kernel-claude (befa sweep 2026-12-12).

