## R-Factor Continuous Quality Scoring

Replace the Big 5 pass/fail quality gates with a continuous scoring system inspired by crystallographic R-factors:
- Each code change gets a quality score (0.0 = perfect, 1.0 = terrible)
- Score components: input validation, edge cases, error handling, duplication, complexity
- Track score trends over time in AgentDB
- Alert when quality degrades (score trending up)

### Why
Binary pass/fail loses nuance. A function with 1 missing edge case and a function with 5 missing validations both "fail" the same way. Continuous scoring enables trend tracking and quality regression detection.

### Status: Not started — design phase
Needs: scoring rubric definition, AgentDB schema for score history, integration with /kernel:quality skill.

### Depends on
- Stable Big 5 quality checks (shipped in /kernel:quality skill)
- AgentDB telemetry for score storage (#43 — shipped)

### Acceptance criteria
- [ ] Scoring rubric: weighted components with clear 0-1 mapping
- [ ] AgentDB table: quality_scores (file, score, components, session)
- [ ] /kernel:quality updated to output scores alongside pass/fail
- [ ] Trend visualization in /kernel:metrics