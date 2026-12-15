#!/bin/bash
set -eo pipefail
# UserPromptSubmit stdout is injected into context; PostCompact stdout is not.
source "$(dirname "$0")/common.sh"
PROJECT_ROOT=$(get_project_root)
MARKER="$PROJECT_ROOT/_meta/.compact-marker"
[ -f "$MARKER" ] || exit 0

printf '## Context Restored After Compaction\n\n'
cat "$MARKER"
# Keep the marker if output fails, so the next prompt can retry.
rm "$MARKER"

VAULTS=$(detect_vaults)
AGENTDB=$(get_agentdb "$VAULTS")
if [ -f "$VAULTS/_meta/agentdb/agent.db" ]; then
    ACTIVE_CONTRACT=$(cd "$VAULTS" && "$AGENTDB" query "SELECT content FROM context WHERE type='contract' ORDER BY ts DESC LIMIT 1;" 2>/dev/null || true)
    HAD_ACTIVE_CONTRACT=false
    [ -z "$ACTIVE_CONTRACT" ] || HAD_ACTIVE_CONTRACT=true
    (cd "$VAULTS" && "$AGENTDB" emit session compaction "" \
        "{\"had_active_contract\":$HAD_ACTIVE_CONTRACT,\"restored\":true}") >/dev/null 2>&1 || true
fi
