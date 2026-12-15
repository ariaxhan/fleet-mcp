#!/bin/bash
# Best-effort local telemetry only: no common.sh, AgentDB, git, or network work.
exec 2>/dev/null
command -v jq >/dev/null 2>&1 || exit 0
if [ "${1:-}" = --recall ]; then
  log="${CLAUDE_PROJECT_DIR:-$PWD}/_meta/interrupts.jsonl"
  [ -s "$log" ] || exit 0
  echo '## Recent external interrupts (I0.13)'
  echo 'Historical stop signals, not proof of drift; assess before resuming. Latest five:'
  tail -n 5 "$log" | jq -c '{timestamp, session_id, interrupt_source, hook_event_name}' || true
  exit 0
fi
payload=$(cat) || exit 0
record=$(printf '%s' "$payload" | jq -ces '
  select(length == 1) | .[0] |
  select(type == "object") |
  select(.hook_event_name == "Interrupt") |
  select(.interrupt_source == "user" or .interrupt_source == "session") |
  select((.session_id | type) == "string") |
  select((.session_id | length) > 0 and (.session_id | length) <= 256) |
  {timestamp: (now | todateiso8601), session_id, interrupt_source, hook_event_name}
') || exit 0
# The host runs hooks in the project; cwd is also supplied in its payload.
root=${CLAUDE_PROJECT_DIR:-$(printf '%s' "$payload" | jq -r 'if (.cwd | type) == "string" and (.cwd | startswith("/")) then .cwd else empty end')}
root=${root:-$PWD}
(umask 077; mkdir -p "$root/_meta" && printf '%s\n' "$record" >> "$root/_meta/interrupts.jsonl") || true
exit 0
