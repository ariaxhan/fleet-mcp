#!/bin/bash
# Best-effort local sensor only: no shared bootstrap, AgentDB, git or network.
exec 2>/dev/null
command -v jq >/dev/null 2>&1 || exit 0
ROOT="${CLAUDE_PROJECT_DIR:-$PWD}"
FILE="$ROOT/_meta/interrupts.jsonl"
if [ "${1:-}" = --surface ]; then
  ROOT="${2:-$ROOT}"
  FILE="$ROOT/_meta/interrupts.jsonl"
  [ -f "$FILE" ] || exit 0
  echo '## Recent external interrupts (I0.13)'
  echo 'Interrupts record external stops, not proof of anchor drift. Assess before resuming.'
  tail -n 5 "$FILE" | jq -c '{timestamp, session_id, interrupt_source, hook_event_name}' || true
  exit 0
fi
# Keep one compact record bounded; session IDs are data, never paths or commands.
RECORD=$(jq -cse '
  select(length == 1) | .[0] |
  select(.hook_event_name == "Interrupt") |
  select(.interrupt_source == "user" or .interrupt_source == "session") |
  select(.session_id | type == "string" and length > 0 and length <= 256) |
  {timestamp: (now | todateiso8601), session_id, interrupt_source, hook_event_name}
' 2>/dev/null) || exit 0
[ -n "$RECORD" ] || exit 0
umask 077
mkdir -p "$ROOT/_meta" || exit 0
printf '%s\n' "$RECORD" >> "$FILE" || true
exit 0
