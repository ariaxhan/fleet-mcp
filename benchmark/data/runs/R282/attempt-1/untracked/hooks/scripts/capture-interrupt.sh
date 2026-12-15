#!/bin/bash
# Advisory only: local bounded records, no common.sh, AgentDB, git or network.
# All failures are deliberately silent; Interrupt cannot make a gate decision.
exec 2>/dev/null
umask 077
if [ "${1:-}" = --recall ]; then
  log="${2:?}/_meta/interrupts.jsonl"
  [ -s "$log" ] || exit 0
  echo '## Recent external interrupts (I0.13)'
  echo 'Historical signals, not proof of anchor drift: inspect before resuming the stopped work.'
  tail -n 5 "$log"
  exit 0
fi
command -v jq >/dev/null 2>&1 || exit 0
record=$(jq -cse '
  select(length == 1) | .[0] |
  select(type == "object") |
  select(.hook_event_name == "Interrupt") |
  select(.interrupt_source == "user" or .interrupt_source == "session") |
  select(.session_id | type == "string" and length > 0 and length <= 256) |
  {timestamp: (now | todateiso8601), session_id, interrupt_source, hook_event_name}
' ) || exit 0
# Hosts launch hooks in the project directory; Claude supplies an explicit override.
root="${CLAUDE_PROJECT_DIR:-$PWD}"
mkdir -p "$root/_meta" || exit 0
printf '%s\n' "$record" >> "$root/_meta/interrupts.jsonl"
exit 0
