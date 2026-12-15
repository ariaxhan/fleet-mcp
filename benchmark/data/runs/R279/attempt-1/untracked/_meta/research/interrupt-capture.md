# Interrupt capture and resume

The issue author's 2026-12-11 verification of the official Claude Code hooks reference
reports `interrupt_source` values user/session/system and ignored command exit status
and stdout/stderr. No upstream services were contacted in this isolated task.

Unlike the Stop/SessionEnd autopush failure documented in
`codex-stop-sessionend-autopush.md`, this handler has no git, network, shared bootstrap,
or AgentDB startup. A two-second manifest timeout bounds it independently of the
reported non-blocking host contract. It captures user/session only, silently skipping
malformed input or missing jq. Records contain a timestamp, stopped session ID,
source category and event name; the source does not identify the interrupting person
or session, and is not alone proof of anchor drift.

Storage: current project `_meta/interrupts.jsonl` (CLAUDE_PROJECT_DIR or hook cwd).
SessionStart passes its resolved project root to the same script's --surface reader,
which emits the latest five records without consuming them. Historical records retain
timestamps and session IDs, and can also be consulted during handoff.

Verification: local payload-to-resume tests only. A genuine host-fired Interrupt and
subsequent SessionStart remain unverified: this task cannot install hooks or drive a
live interactive host without leaving its isolated worktree. Do not claim live parity.
