#!/bin/bash
set -eo pipefail
# UserPromptSubmit stdout is injected into context on the next user message.
source "$(dirname "$0")/common.sh"
PROJECT_ROOT=$(get_project_root)
MARKER="$PROJECT_ROOT/_meta/.compact-marker"
[ -f "$MARKER" ] || exit 0

printf '## Context Restored After Compaction\n\n'
cat "$MARKER"
HAD_ACTIVE_CONTRACT=false
if grep -q '^<!-- had_active_contract=true -->$' "$MARKER"; then
    HAD_ACTIVE_CONTRACT=true
fi
rm "$MARKER"

# Telemetry must never pollute injected context or prevent restoration.
AGENTDB=$(get_agentdb "$(detect_vaults)")
(cd "$PROJECT_ROOT" && "$AGENTDB" emit session compaction "" \
    "{\"had_active_contract\":$HAD_ACTIVE_CONTRACT,\"restored\":true}") >/dev/null 2>&1 || true
