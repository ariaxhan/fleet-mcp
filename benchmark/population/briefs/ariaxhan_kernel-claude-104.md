## Bug: Missing MEMORY.md Causes read-start Error

Error #1 in the errors table:
\`\`\`
cat: /Users/ariaxhan/.claude/projects/.../MEMORY.md: No such file or directory
\`\`\`

This happens on first session in a project when the auto-memory system hasn't created MEMORY.md yet. The session-start hook (or agentdb read-start) tries to \`cat\` the file and fails.

### Expected
If MEMORY.md doesn't exist, the hook should silently skip it or create a minimal template — not error.

### Fix
- Add existence check before reading MEMORY.md: \`[ -f "\$MEMORY_PATH" ] && cat "\$MEMORY_PATH"\`
- Or: create a minimal MEMORY.md template if it doesn't exist
- This is likely in \`hooks/scripts/session-start.sh\` or the agentdb read-start flow