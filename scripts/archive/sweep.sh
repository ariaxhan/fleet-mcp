#!/bin/sh
# Installed copy lives at <archive root>/sweep.sh. Uses a pinned copy of the tool so a checkout switch never breaks capture.
R="${FLEET_ARCHIVE_ROOT:-$HOME/Library/Application Support/fleet-mcp-archive}"
export PATH="$HOME/.local/bin:$HOME/local/node/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
# Cloudflare credentials: mode-600 file outside the repo (launchd cannot read this lane's keychain). Never committed.
if [ -z "$CLOUDFLARE_API_TOKEN" ] && [ -f "$R/secrets/cloudflare.env" ]; then
  set -a; . "$R/secrets/cloudflare.env"; set +a
fi
exec python3 "$R/tool/fleet_archive.py" --root "$R" sweep --cert "$R/tool/archive-recipient.pem" --index-out "$R/DATA_INDEX.md" \
  --dispositions "$R/tool/run-dispositions.json" --gaps "$R/tool/archive-gaps.json"
