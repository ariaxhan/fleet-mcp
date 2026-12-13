**What should be built?**

Wire a new `Interrupt` lifecycle hook that records who stopped a turn (a person, another session, or the system) into a place a resuming session actually reads -- giving invariant `I0.13` (`anchor-drift-stop` in `CLAUDE.md`) the external-trigger signal it currently assumes exists but has no mechanism to capture.

Why this is a real, currently-unbound gap, not a speculative idea:

- `governance/hosts.json` and `_meta/reports/codex-parity-audit-2026-08-27.md` already catalog `Interrupt` as a lifecycle event available on both Claude Code and Codex (full enum extracted from the `codex-cli` 0.150.1 binary includes `Interrupt`), explicitly flagged "still unbound by Kernel" since 2026-08-27. 3.5 months later, `hooks/hooks.json` still has no `Interrupt` entry -- confirmed by direct inspection today (2026-12-11).
- `CLAUDE.md`'s `I0.13` invariant states: "Self-detection is unreliable, accept external triggers (user signal, supervising agent intervention, gate failure) as canonical." But nothing currently feeds "a user or another session just interrupted this turn" into AgentDB, a checkpoint, or a chronicle -- the invariant is prose-only with no sensor behind it.
- Verified today against the current official Claude Code hooks reference (code.claude.com/docs/en/hooks): the `Interrupt` event fires when a turn is interrupted and carries a matcher field `interrupt_source` with exactly three values -- `user`, `session` (another session interrupted this one), `system`. This maps almost one-to-one onto I0.13's own taxonomy ("user signal" / "supervising agent intervention").
- Critically, `Interrupt` hooks cannot block -- exit code and stdout/stderr are ignored (only `terminalSequence` has any effect), and the default timeout is 30s. This makes it categorically different from the `Stop`/`SessionEnd` hooks KERNEL has twice built and then ripped out for this exact repo (`_meta/research/codex-stop-sessionend-autopush.md`; closed issues #193, #200) after Codex-side clamping/hanging broke them. An `Interrupt` hook that only ever does a fast local write cannot hang a turn or get silently discarded the way those did, because nothing downstream depends on its exit status.

**Files likely affected**

- `hooks/hooks.json` -- new `Interrupt` entry, matcher `user|session` (skip `system` unless a later pass finds a use for it), pointing at a new script
- `hooks/scripts/capture-interrupt.sh` (new) -- reads `session_id`, `interrupt_source`, `hook_event_name` from stdin JSON; appends a single-line breadcrumb (local file write or `agentdb learn pattern` call) -- no network, no git, sub-second, must not fail the hook if jq is missing (output is ignored anyway, so fail-open here is the correct posture, unlike `detect-secrets.sh`'s fail-closed one)
- `governance/hosts.json` -- flip `Interrupt` from "unbound" to bound once wired, for both the Claude and Codex entries if the script is host-agnostic
- `CLAUDE.md` -- `I0.13` gains a one-line pointer to the mechanism that now backs it
- `_meta/reference/heuristics.md` or a new `_meta/research/` note -- record why `Interrupt` is safe where `Stop`/`SessionEnd` previously weren't

**Scope**

Small (1-2 files) for the hook + script; touches 2 more docs/governance files to close the loop honestly (same pattern as issue #290).

**Done when**

- [ ] `hooks/hooks.json` registers `Interrupt` with a matcher on `interrupt_source`
- [ ] `hooks/scripts/capture-interrupt.sh` exists, is fast (no network/git calls), and degrades silently on malformed input rather than erroring
- [ ] A live-fired interrupt (actually interrupting a turn, not a synthetic payload) produces a readable breadcrumb that a subsequent /kernel:handoff or session-start recall can surface
- [ ] `governance/hosts.json` and `_meta/reports/codex-parity-audit-2026-08-27.md`'s "still unbound" note are updated to reflect the new state, or a follow-up note explains why they weren't
- [ ] `CLAUDE.md` `I0.13` references the mechanism

**Additional context**

Prior art on why this is not another doomed Stop/SessionEnd attempt: `_meta/research/codex-stop-sessionend-autopush.md`, closed issues #193 ("Codex clamps SessionEnd hooks to 3s"), #200. Those failed because something downstream depended on the hook completing cleanly (an autopush, a test gate). `Interrupt`'s own contract says nothing downstream ever waits on it, which is the structural reason this one can be fire-and-forget safe where those weren't. Catalog source: `governance/hosts.json` (line ~84) and `docs/kernel-9/HOST-CAPABILITIES.md` (line 56). Hook reference verified live 2026-12-11 against code.claude.com/docs/en/hooks. No production code changed by this issue's filing.

### Do what
Wire an Interrupt lifecycle hook that records who stopped a turn into a place a resuming session reads, backing invariant I0.13.

### Who can do it
lane

### Needs GUI session
no - hook script and config only

### Deadline
2026-12-20T17:00:00-08:00

