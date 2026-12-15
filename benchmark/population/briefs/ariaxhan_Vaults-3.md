## Goal

Automated evaluation workflow integrated into natural Claude Code sessions.

## User Experience

```bash
# Start eval session
/eval start

# Claude loads HumanEval/0 automatically:
"Here's the problem: implement has_close_elements()..."

# User solves naturally, session ends

# Auto-triggered:
1. Transcript analyzed for zero-correction metrics
2. Patterns extracted to CollabVault/distillations/eval/
3. NEXUS config updated based on findings
4. Next problem queued

# Continue
/eval next  # Loads HumanEval/1
```

## Architecture

### Commands
- `/eval start` - Begin eval mode, load first problem
- `/eval next` - Load next unsolved problem
- `/eval status` - Show progress (5/164 complete, 92% zero-correction rate)
- `/eval report` - Generate findings summary

### Auto-Pipeline (Post-Session Hook)
1. **Analyze** - Parse transcript for corrections, tool usage, patterns
2. **Extract** - Generate insights ("LSP before edit: 100% success vs 40% without")
3. **Distill** - Write to `CollabVault/distillations/eval/{date}-{problem}.md`
4. **Update** - Modify NEXUS rules based on validated patterns
5. **Commit** - Auto-commit findings + config changes

### Storage
```
CollabVault/
├── distillations/
│   └── eval/
│       ├── 2026-01-28-humaneval-0.md
│       ├── 2026-01-28-humaneval-1.md
│       └── patterns/
│           ├── lsp-first-validated.md
│           └── ask-first-violations.md
├── _meta/
│   └── eval/
│       ├── progress.json  (5/164 complete)
│       └── baseline.json  (metrics over time)
```

## Integration

- Post-session hook: `.claude/hooks/post-session.md`
- Eval command: `.claude/commands/eval.md`
- Auto-distillation agent: `.claude/agents/eval-distiller.md`

## Success Criteria

- [ ] `/eval start` loads problem into session automatically
- [ ] Transcript auto-analyzed at session end
- [ ] Patterns auto-extracted to distillations
- [ ] NEXUS config auto-updated when patterns validated
- [ ] Zero manual script execution required