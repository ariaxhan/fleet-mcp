---
query: Interrupt lifecycle local capture source resume I0.13
date: 2026-12-15
ttl: 30
status: implementation-tested-live-dispatch-unverified
---
# Interrupt capture

Official reference: https://code.claude.com/docs/en/hooks#interrupt (checked 2026-12-15).
Current Claude documentation requires >=2.1.335 and names the matcher/payload field
`source`, with user/session/system values. Capture accepts legacy `interrupt_source`
as a fallback, but Codex's payload and matcher parity have not been live verified.
Source categorizes the interrupter; it does not identify a named person/session.
A user source can also mean an unattributed SDK interrupt. No inference of drift is made.

`hooks/hooks.json` registers user|session with a 2s timeout. The script validates
metadata with jq and appends one JSON line to `<project>/_meta/logs/interrupts.jsonl`.
Project means CLAUDE_PROJECT_DIR if set, otherwise payload cwd (hosts should supply
project-root cwd). No transcript, prompt, network, git, database, or shared helper
initialization is involved. Missing jq, malformed input and write failures silently
return success. System interrupts are intentionally skipped.

SessionStart invokes the same script's --recall mode immediately after project
resolution, before network sync; it prints the latest five records, including source,
session ID and timestamp. History is retained, not consumed or cleared by another
session. Runtime logs are already ignored by git. There is no log rotation in this
change, consistent with other local logs; only startup output is bounded.

Unlike the Stop/SessionEnd autopush failure documented in
`codex-stop-sessionend-autopush.md`, this hook starts no network descendants and
nothing depends on its status. Claude ignores output and exit code except
terminalSequence, and allows the next prompt while the hook runs. That is a
Claude contract, not proof of identical Codex behavior or an absolute no-hang claim.

Verification: isolated tests execute the registered command and actual SessionStart
prefix, including malformed input, missing jq, write failure and parallel appends.
Installed versions: Claude Code 2.1.346, codex-cli 0.163.0.
Live-fire acceptance remains OPEN: no real model turn was interrupted in this task.
To close it, load this plugin in a disposable project, start a turn, press Esc while
it responds, confirm a new record (not a synthetic payload), then start/resume a
session in that project and confirm the External turn stops section contains it.
Repeat on Codex before claiming host dispatch/payload parity. Ctrl+Enter queued
messages and process exit are not documented Claude Interrupt triggers.
