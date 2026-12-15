## Bug

`capture-error.sh` reads `CLAUDE_TOOL_USE_RESULT` as an env var while all other hooks use `INPUT=$(cat)` for stdin. Both errors tables have **0 rows**. Error capture has been non-functional since inception.

## Evidence

```sql
SELECT COUNT(*) FROM errors; -- returns 0 in both kernel-claude and Vaults AgentDBs
```

The hook reads `$CLAUDE_TOOL_USE_RESULT` (line 12) but Claude Code sends PostToolUseFailure data via stdin JSON.

## Fix

```bash
INPUT=$(cat)
TOOL=$(echo "$INPUT" | jq -r '.tool_name // "unknown"')
ERROR=$(echo "$INPUT" | jq -r '.tool_output.error // .tool_output.message // "unknown"')
FILE=$(echo "$INPUT" | jq -r '.tool_input.file_path // .tool_input.path // ""')
```

## Scope

1 file: `hooks/scripts/capture-error.sh`

## Done when

- [ ] capture-error.sh reads from stdin like all other hooks
- [ ] Deliberate Edit failure produces a row in errors table
- [ ] Test added to test suite verifying error capture