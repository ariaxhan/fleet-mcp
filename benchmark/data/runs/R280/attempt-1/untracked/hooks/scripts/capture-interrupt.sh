#!/bin/bash
# Local best-effort telemetry, never a gate. Do not source common.sh (git/DB work).
exec 2>/dev/null
umask 077

# SessionStart calls this before any network sync; retain history across resumes.
if [ "${1:-}" = "--recall" ]; then
    log="${2:-}/_meta/logs/interrupts.jsonl"
    if [ -s "$log" ]; then
        printf '\n## External turn stops (I0.13)\n'
        printf 'Recent stop signals, not automatic anchor-drift diagnoses; consider them before resuming.\n'
        tail -n 5 "$log" || true
    fi
    exit 0
fi

command -v jq >/dev/null 2>&1 || exit 0
# Bound retained metadata and reject control characters; no transcript or prompt text.
input=$(jq -cse '
    select(length == 1) | .[0] |
    select(type == "object" and .hook_event_name == "Interrupt") |
    (.source // .interrupt_source) as $source |
    select($source == "user" or $source == "session") |
    select(.session_id | type == "string") |
    select(.session_id | length > 0 and length <= 200) |
    select(.session_id | test("^[A-Za-z0-9_.:-]+$")) |
    {session_id, hook_event_name, interrupt_source: $source, cwd}
' 2>/dev/null) || exit 0
project="${CLAUDE_PROJECT_DIR:-$(printf '%s' "$input" | jq -er '.cwd | select(type == "string" and startswith("/"))')}"
case "$project" in /*) ;; *) exit 0 ;; esac
record=$(printf '%s' "$input" | jq -c '. + {timestamp: (now | todateiso8601)} | del(.cwd)') || exit 0
mkdir -p "$project/_meta/logs" || exit 0
printf '%s\n' "$record" >> "$project/_meta/logs/interrupts.jsonl" || true
exit 0
