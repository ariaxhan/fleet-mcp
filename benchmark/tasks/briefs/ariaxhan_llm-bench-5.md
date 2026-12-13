Owner: Nexus Office chat.

In one line: Evaluate the two audition models with the full bench and publish a head-to-head comparison.

Goal: Full 42-test results for Flint 1.1 and Inkling 2 Mini, saved under results/, plus a comparison that shows where each wins and loses against the models already benched (devstral, lfm, qwen, codex, opus).

Why: The model watch flagged Flint 1.1 as the new workhorse-coder audition candidate and Inkling 2 Mini as the most actionable backtest. Neither has bench results yet. The bench exists to answer exactly this: which model to use. Without results for these two, the audition is a claim, not a measurement.

Origin: Aria, Dec 2 21:36 PT, main chat: more eval issues for llm-bench and model-familiarity-engine, focused on model evals. Filed as waiting for Aria so she can press it during the Dec 3 Agoda demo.

## Acceptance
- [ ] Full 42-test suite run on Flint 1.1 and on Inkling 2 Mini; result JSON files saved under results/ with the model name and date.
- [ ] A comparison (llm-bench compare output or a short table) shows both models against the already-benched models on the same tests.
- [ ] Any test that could not run on a model is listed as not-run with the reason, never silently omitted.
- [ ] The comparison states which model wins for the workhorse-coder slot and why, from the numbers.

