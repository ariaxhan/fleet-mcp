## Problem (Past Struggle S7)

pre-compact-commit.sh saves context snapshots. **Nothing restores them.** After compaction, Claude loses all methodology context, active contracts, and learnings — silently.

PostCompact hook output is NOT injected into context (Anthropic limitation). So we can't use PostCompact for restoration.

## Proven Workaround

Use the **PreCompact → UserPromptSubmit chain**:

1. PreCompact hook writes a marker file + rich checkpoint
2. Add a UserPromptSubmit hook that checks for the marker
3. On next user message post-compaction, inject full context restoration
4. Delete marker after injection

```json
// hooks.json addition
"UserPromptSubmit": [{
  "matcher": "",
  "hooks": [{
    "type": "command",
    "command": "\${CLAUDE_PLUGIN_ROOT}/hooks/scripts/post-compact-restore.sh",
    "timeout": 10
  }]
}]
```

## Teardown Fix: Marker Scope

**Original (broken):** \`/tmp/kernel-compact-marker-$$\`
PID changes between hook invocations — PreCompact writes with PID X, UserPromptSubmit reads with PID Y. Will never find the marker.

**Fixed:** Use project-scoped path instead of PID-scoped:
```bash
MARKER="$PROJECT_ROOT/_meta/.compact-marker"
```

This is:
- Unique per project (no cross-project leakage)
- Persistent across PID changes
- Cleaned up after restoration (rm after read)
- In .gitignore (don't commit temp markers)

## post-compact-restore.sh

```bash
#!/bin/bash
PROJECT_ROOT=$(find_project_root)  # or detect from hook context
MARKER="$PROJECT_ROOT/_meta/.compact-marker"

[ ! -f "$MARKER" ] && exit 0  # No compaction happened — fast exit (~1ms)

echo "## Context Restored After Compaction"
echo ""
cat "$MARKER"
rm "$MARKER"
```

## Telemetry Integration (#30)

Record compaction events:
```bash
agentdb emit session "compaction" --meta '{"had_active_contract": true, "restored": true}'
```

Track: how often does compaction happen? Does restoration work? Do sessions after compaction have different completion rates?

## Risk

UserPromptSubmit fires on EVERY user message. Must be fast. The file existence check (\`[ ! -f "$MARKER" ]\`) costs ~1ms — negligible.

## Done when

- [ ] UserPromptSubmit hook added to hooks.json
- [ ] post-compact-restore.sh created
- [ ] Marker uses project-scoped path (not PID-scoped)
- [ ] pre-compact-commit.sh writes marker with rich context
- [ ] First message post-compaction shows restored context
- [ ] Subsequent messages don't re-inject (marker deleted)
- [ ] .gitignore updated to exclude .compact-marker
- [ ] Telemetry: compaction event recorded (#30)
- [ ] Test: simulate compaction, verify restoration