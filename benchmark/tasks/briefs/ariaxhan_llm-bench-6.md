Owner: Nexus Office chat.

In one line: Turn the scattered result JSON files into one visible leaderboard so the bench is a decision tool, not a folder of files.

Goal: A single leaderboard (a markdown table in the repo, regenerated from results/*.json) that compares every benched model across the 42 tests, with the date of each run.

Why: Results live as scattered JSON files (devstral, lfm, qwen, codex, opus). No one can see at a glance which model wins. The bench is collaborative by design ("run it, submit results, build the most comprehensive local LLM performance map"), but without a visible leaderboard the map is invisible.

Origin: Aria, Dec 2 21:36 PT, main chat: more eval issues for llm-bench and model-familiarity-engine, focused on model evals. Filed as waiting for Aria so she can press it during the Dec 3 Agoda demo.

## Acceptance
- [ ] A leaderboard file (markdown table) lists every model with results in results/*.json, with per-model scores and the run date.
- [ ] The table is generated from the result files by a script (not hand-edited), so it stays in sync when new results land.
- [ ] A model with a partial run is shown as partial with the missing tests noted, never as a full score.
- [ ] The leaderboard states the grading revision (2026-10-02) so old scores are not mistaken for calibrated rankings.

