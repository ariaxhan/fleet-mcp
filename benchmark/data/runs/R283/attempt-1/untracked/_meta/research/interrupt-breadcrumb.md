# Interrupt continuity breadcrumb

2026-12-15. Contract: CR-20261215033233-76043-2211.

The task supplies a 2026-12-11 verification of the official Claude hooks reference:
Interrupt matches interrupt_source (user, session, system); exit status/output are
ignored and the default timeout is 30 seconds. This implementation binds user|session
with a two-second timeout and performs only parsing and one project-local append.
It has no git/network/AgentDB calls. Missing jq, malformed payloads and write failures
silently lose telemetry, rather than becoming a turn gate. Unlike the Stop/SessionEnd
failure documented in codex-stop-sessionend-autopush.md, no downstream operation
requires capture completion. Local work is bounded in purpose; this is not a claim
that a stalled filesystem or arbitrarily large stdin cannot take time.

Storage: _meta/interrupts.jsonl under CLAUDE_PROJECT_DIR, payload cwd, or working
directory. SessionStart uses its resolved project root and replays the latest five
records without deleting them. Records carry UTC time, source enum, event and session
ID only; the source identifies a category, not a named person or supervising session.
A stop alone does not establish anchor drift. Historical records are labelled as such.
JSON escaping keeps embedded newlines/control characters out of terminal instructions.

Verification: tests/test_interrupt.py exercises the configured command, both sources,
malformed/system payloads, missing jq, concurrent appends and the replay entry point.
These are synthetic integration checks, not a live host interrupt. No live CLI hook
installation or interrupt control is available through this task's isolated tools;
external upstream services are prohibited. The live-fired acceptance item remains
unverified for both hosts. Codex enum support alone does not prove matcher/payload parity.
To close it: install this payload in an authorized host, interrupt a running turn,
then start/resume in the same project and record the real breadcrumb and startup output.
Do not substitute a synthetic payload for that evidence.
