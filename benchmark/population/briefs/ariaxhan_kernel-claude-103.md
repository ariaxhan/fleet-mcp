## Bug: All Errors Logged as 'unknown' Tool

The errors table has a \`tool\` column but every recorded error shows \`unknown\`:

\`\`\`
id  tool     error
5   unknown  Exit code 1 Parse error near line 2...
4   unknown  Exit code 1 Parse error near line 2...
3   unknown  Exit code 1 ls: No such file or directory...
\`\`\`

### Expected
The \`tool\` column should identify which tool/hook/command generated the error (e.g., \`Bash\`, \`agentdb\`, \`session-start\`).

### Root cause
The \`capture-error.sh\` hook likely doesn't have access to the tool name from the hook context, or it's not parsing it from the available environment variables.

### Fix
- Check what Claude Code exposes in the PostToolUse hook context (tool name should be available)
- Update \`hooks/scripts/capture-error.sh\` to extract and pass the tool name
- Backfill is not needed — this is a go-forward fix