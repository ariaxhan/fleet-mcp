## Cartographer Agent — Whole-Codebase Reasoning

Uses 1M context window to load entire codebase and provide:
- Architecture maps (dependency graphs, module boundaries)
- Risk zone identification (high-churn files, tightly coupled modules)
- Convention extraction (naming patterns, error handling style)
- Impact analysis for proposed changes

### Why
Scout agent does targeted reconnaissance. Cartographer does holistic analysis — loading everything at once to find relationships that file-by-file scanning misses.

### Status: Not started
Foundation ready: scout agent exists, AgentDB provides session context, 1M context (Opus 4.6) is available.

### Acceptance criteria
- [ ] agents/cartographer.md agent definition
- [ ] Can load full repo into context (respects token limits)
- [ ] Outputs: architecture map, risk zones, conventions, impact analysis
- [ ] Reports to AgentDB with structured findings
- [ ] Triggered by: first interaction with unfamiliar codebase, /kernel:architecture command