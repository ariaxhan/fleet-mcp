## Analyzer Agent

Holistic batch analysis agent. Before dispatching any task, the analyzer reads the full context — open issues, in-progress contracts, recent changes — and detects conflicts, orders dependencies, and prevents wasted work.

### Why
Today, each session operates in isolation. Two sessions can work on overlapping files without knowing. The analyzer agent provides the "peripheral vision" that catches conflicts before they become merge pain.

### Capabilities
1. **Conflict detection**: Two tasks touch the same files → flag before starting either
2. **Dependency ordering**: Task B depends on Task A's output → sequence correctly
3. **Batch intelligence**: Group related tasks for efficient execution
4. **Parallel identification**: Independent tasks → safe to parallelize
5. **Risk assessment**: This area had 3 failures recently → flag for extra review

### Data Sources
- AgentDB: active contracts, recent learnings, failure history
- GitHub: open issues, in-progress PRs, recent commits
- Git: recent diffs, file change frequency

### Implementation
- New `agents/analyzer.md` — opus model, reads full context before task dispatch
- Wire into `/kernel:ingest` between classify and scope steps
- Output: structured analysis with recommendations (proceed/sequence/block)
- Store analyses in AgentDB for pattern building

### Part of
- #88 autonomous hardening epic
- Complements #71 entropy-adaptive coordination