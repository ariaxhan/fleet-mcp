---
query: Interrupt lifecycle local capture versus Stop SessionEnd autopush
date: 2026-12-15
ttl: 30
status: implementation-tested-live-dispatch-pending
---
# Interrupt capture

Official source checked 2026-12-15:
https://code.claude.com/docs/en/hooks#interrupt

Current Claude Code docs require v2.1.335+, name the input field `source`, and
match on user/session/system. The issue's `interrupt_source` spelling is accepted
as a compatibility alias by capture-interrupt.sh; it is also the normalized stored
field. Both hosts share the binding, but Codex enum evidence alone does not prove
matcher/payload compatibility. Live dispatch remains unverified for both hosts.

Unlike the removed Stop/SessionEnd autopush described in
`codex-stop-sessionend-autopush.md`, this hook performs no network or Git operations,
loads no common.sh or AgentDB, and emits no decisions. Claude ignores output and
exit status except terminalSequence, and permits the next prompt while it runs.
That contract does not guarantee completion or eliminate filesystem stalls: the
binding has a two-second timeout and observation loss is acceptable. Missing jq,
invalid input, and local I/O errors return silently. System sources are excluded.

Storage: `<project>/_meta/interrupts/events.jsonl`, timestamp, host session ID,
normalized source, event and cwd. CLAUDE_PROJECT_DIR wins; otherwise payload cwd
is walked to its closest .git ancestor without running Git. No session ID becomes
a filename. One compact append per event; SessionStart surfaces the last five
records even without AgentDB. Entries are historical observations, not a claim
that every cancellation signals drift, and are retained rather than consumed so
concurrent resumes cannot steal another session's signal. No automatic rotation.

Verification: `python3 -m unittest discover -s tests -p test_interrupt.py` exercises
synthetic capture through the registered command and the real SessionStart script.
This is not live interrupt evidence. To close acceptance: load this plugin in a
fresh Claude Code >=2.1.335 session, interrupt an active response with Esc, inspect
the project events.jsonl, then resume/start a session and check the surfaced record.
Repeat with a session-origin interruption and Codex when its live contract can be
exercised. No live event was generated in this managed agent session; its tool API
does not expose a lifecycle interrupt control. Do not mark live acceptance complete.

Validation receipt: seven interrupt tests, 42 governance tests, 30 adapter tests,
generated-output checks, shell syntax, and diff whitespace checks passed. One
local capture measured 15.6 ms. The corpus must run with AGENTDB_ROOT/AGENTDB_DIR/
AGENTDB_GLOBAL unset so the managed session's database cannot override its fixtures.
Branch creation was refused by the filesystem sandbox because this checkout's Git
metadata points outside the writable workspace; no commit/push was possible here.
