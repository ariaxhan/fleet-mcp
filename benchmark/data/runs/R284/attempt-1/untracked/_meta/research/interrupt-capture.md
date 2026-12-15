---
query: Interrupt source matcher local capture versus Stop SessionEnd autopush
date: 2026-12-15
---
# Interrupt capture

Official reference checked 2026-12-15:
https://code.claude.com/docs/en/hooks#interrupt

Claude Code >=2.1.335 uses `source` (user/session/system), not
`interrupt_source`. The matcher filters source. Output and exit status are
ignored except terminalSequence; the default timeout is 30 seconds. A next
prompt can arrive while the hook runs. This does not guarantee completion of
an arbitrary slow hook. Kernel requests two seconds and performs only JSON
parsing and a local append, without common.sh, AgentDB startup, network or git.
The legacy interrupt_source spelling is also accepted, without claiming that
it is a verified Codex payload. System interrupts are intentionally excluded.

Unlike the failed Stop/SessionEnd autopush (codex-stop-sessionend-autopush.md),
no turn control, repository gate or remote operation depends on completion.
Malformed input, missing jq and write failures silently return success.

Storage: CLAUDE_PROJECT_DIR, then payload cwd, then working directory;
`_meta/.runtime/interrupts.jsonl` is ignored runtime state. SessionStart uses
that same project selection and emits the last five JSON records, even without
an AgentDB database. Records preserve session ID, source, event and UTC time;
there is no invented identity for the interrupting person or session. Old
records remain historical signals, not a diagnosis or automatic drift stop.
A machine-local append log retains history; no automatic deletion is performed.

Validation: tests/test_capture_interrupt.py exercises capture and the actual
SessionStart reader block, malformed and ignored events, legacy spelling,
payload cwd, concurrent appends, missing jq and failed writes. These are
synthetic checks. Live host-fired Interrupt -> subsequent SessionStart remains
unverified. To verify in an installed Claude >=2.1.335 plugin session, press Esc
while it responds (not Ctrl+Enter or process exit), inspect the new record, then
resume in that project and confirm the I0.13 section includes its session/time.
Codex also requires a live payload before delivery parity can be claimed.
