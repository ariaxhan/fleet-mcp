#!/bin/zsh
# Scheduled recall sync (launchd, every 240 s) so recall_query stays inside the 300 s freshness default
# (src/recall.ts) without allow_stale. Token comes from the login keychain; nothing is printed or stored.
# Install: cp this file and sync-recall.py to ~/.local/bin/fleet-mcp-sync-recall.{sh,py}, then
# cp scripts/com.aria.fleet-mcp-recall-sync.plist ~/Library/LaunchAgents/ && launchctl load it.
set -eu
here="${0:A:h}"
export FLEET_RECALL_ROOT="${FLEET_RECALL_ROOT:-/Users/slowember/VaultsInternal/CodingVault/fleet-mcp}"
export FLEET_READ_PATH_TOKEN="$(security find-generic-password -s fleet-mcp-read-path-token-production -w)"
py="$here/sync-recall.py"; [ -f "$py" ] || py="$here/fleet-mcp-sync-recall.py"
exec /usr/bin/python3 "$py" https://mcp.ariaxhan.com
