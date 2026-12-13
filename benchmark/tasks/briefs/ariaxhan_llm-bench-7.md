Owner: Nexus Office chat.

In one line: Run the bench on a schedule so model results stay current and regressions are caught, instead of going stale.

Goal: A scheduled run (weekly) that executes the bench on the current model roster, saves dated result files under results/, and records any score change against the previous run.

Why: The newest results are from Oct 1-2, over a month old. Models update; a bench that only runs when someone remembers it goes stale and its rankings become historical. A scheduled run keeps the leaderboard honest.

Origin: Aria, Dec 2 21:36 PT, main chat: more eval issues for llm-bench and model-familiarity-engine, focused on model evals. Filed as waiting for Aria so she can press it during the Dec 3 Agoda demo.

## Acceptance
- [ ] A scheduled job (weekly) runs the bench on the current model roster and saves dated results under results/.
- [ ] Each run records the model versions used, so a score change can be traced to a model update.
- [ ] A run that fails to complete is reported as failed (never a silent partial result), with the failing tests listed.
- [ ] The first scheduled run has completed and its results are in results/ and reflected in the leaderboard.

