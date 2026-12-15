# Interrupt capture and resume

Capture is advisory, not a gate. The task supplied a 2026-12-11 verification of
https://code.claude.com/docs/en/hooks: Interrupt matches interrupt_source
(user/session/system); command status and stdout/stderr are ignored, with a default
30-second timeout. No external reference was fetched during this isolated task.
The Codex enum evidence establishes the event name, not live payload parity.

Unlike the Stop/SessionEnd autopush failures documented in
codex-stop-sessionend-autopush.md, capture starts no network or git work and nothing
depends on its completion. Nonblocking semantics do not guarantee execution or
persistence: timeout, termination, missing jq, or disk failure can lose telemetry.
The shared binding uses a 2-second timeout and silently skips failures.

Records contain UTC time, session ID, source and event only. They are appended to
project-local _meta/interrupts.jsonl (CLAUDE_PROJECT_DIR or hook working directory).
SessionStart replays the latest five without consuming them, so concurrent resumes
do not steal signals. These are historical signals, not a diagnosis that every
interrupt means anchor drift. The log retains history; manual cleanup is permitted.
Codex must launch the hook at the project root when no explicit override is supplied.

Alternatives: AgentDB learn adds CLI/database latency and failure modes in a dying
turn; a single overwritten record loses concurrent signals. Chosen: compact JSONL
append, bounded startup replay. jq escapes newlines in session IDs; invalid shapes
and system signals are ignored. No prompt or transcript content is retained.

Verification: synthetic registered-command capture/replay and negative inputs pass.
A host-fired live interrupt remains pending: this detached task runtime exposes no
way to install this manifest and interrupt a Claude/Codex turn without contacting
services outside task scope. Do not interpret synthetic payloads as live proof.
