#!/bin/bash
# Best-effort local sensor: no common.sh, AgentDB, git, or network work here.
# Interrupt output is ignored by the host. Missing jq and all I/O failures are silent.
exec 2>/dev/null
command -v jq >/dev/null 2>&1 || exit 0
umask 077
INPUT=$(jq -ce '
  select(.hook_event_name == "Interrupt") |
  (.source // .interrupt_source) as $source |
  select($source == "user" or $source == "session") |
  select(.session_id | type == "string" and length > 0 and length <= 256) |
  select(.cwd | type == "string" and startswith("/")) |
  {session_id, hook_event_name, interrupt_source: $source, cwd}
' 2>/dev/null) || exit 0
PROJECT_ROOT=${CLAUDE_PROJECT_DIR:-$(printf '%s' "$INPUT" | jq -r '.cwd')}
[ -d "$PROJECT_ROOT" ] || exit 0
# Match session-start's project root even when the turn runs in a subdirectory.
if [ -z "${CLAUDE_PROJECT_DIR:-}" ]; then
  CANDIDATE=$PROJECT_ROOT
  while [ "$CANDIDATE" != / ]; do
    if [ -e "$CANDIDATE/.git" ]; then PROJECT_ROOT=$CANDIDATE; break; fi
    CANDIDATE=${CANDIDATE%/*}
    [ -n "$CANDIDATE" ] || break
  done
fi
RECORD=$(printf '%s' "$INPUT" | jq -c --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" '. + {ts: $ts}') || exit 0
mkdir -p "$PROJECT_ROOT/_meta/interrupts" || exit 0
printf '%s\n' "$RECORD" >> "$PROJECT_ROOT/_meta/interrupts/events.jsonl"
exit 0
