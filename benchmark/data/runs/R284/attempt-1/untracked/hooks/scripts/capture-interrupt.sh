#!/bin/bash
# Interrupt is observational: no common.sh, database, git, network, or hook output.
exec 2>/dev/null
command -v jq >/dev/null 2>&1 || exit 0
payload=$(cat) || exit 0
record=$(printf '%s' "$payload" | jq -ce '
  select(type == "object" and .hook_event_name == "Interrupt") |
  (.source // .interrupt_source) as $source |
  select($source == "user" or $source == "session") |
  select(.session_id | type == "string" and length > 0 and length <= 256) |
  {hook_event_name, session_id, interrupt_source: $source,
   captured_at: (now | todateiso8601)}
') || exit 0
root=${CLAUDE_PROJECT_DIR:-$(printf '%s' "$payload" | jq -r '.cwd | select(type == "string") // empty')}
root=${root:-$PWD}
[ -d "$root" ] || exit 0
umask 077
mkdir -p "$root/_meta/.runtime" || exit 0
printf '%s\n' "$record" >> "$root/_meta/.runtime/interrupts.jsonl"
exit 0
