# agentdb recall fix Phase 1 and the memory experiment

## Context
This issue tracks work already dispatched to the runner through the file inbox. The inbox messages are the dispatch; this issue is the trackable record. Outbox message 20261126T173551Z_0d3a83 is Phase 1. Outbox message 20261126T173938Z_4162ac is the experiment.

## Phase 1: stop the rich-get-richer ranking
The read-start preamble scores by hit count times 10, uncapped, so every session opens with the popularity winners. Recall ranks by text match first with a hit boost capped at 20, which is milder. The prune rule hard-deletes zero-hit pattern and preference learnings older than 14 days, which destroys the unhit tail.

Changes, in `orchestration/agentdb/agentdb`:
1. Read-start: cap the hit term (match recall's shape, e.g. MIN(hit_count,20) times a small factor, or a log scale) and reserve 2 of the 10 preamble slots for low-hit or zero-hit learnings, rotating.
2. Recall: reserve 1 of the 8 slots for the best-matching learning with under 5 hits that passes the relevance floor. If none passes, the slot stays empty. Do not lower the floor.
3. Prune: stop hard-deleting learnings. Route all removal through the soft-archive path (with an event, reversible), aligned to the 46-day rule that already exists in cmd_decay.

## Experiment: same task, different learnings, measured outcome
Depends on Phase 1. Do not run the model comparisons until the Phase 1 commit exists.
- Tasks: real past fleet tasks, rebuilt from the recall queries in memory_events plus runner history. 20 to 30 to start. Only tasks where at least one learning is relevant.
- Conditions (same task, same model, only the memory differs): no memory, old recall top 8, new recall top 8 with the exploration slot, exploration-only as an option.
- Grading: known-mistake recurrence first (does the model repeat the specific failure the learning exists to prevent), llm-bench verified completion second where the task maps to a test.
- Harness: llm-bench. Do NOT use the model-familiarity engine as the grader. Its verdict is NOT CERTIFIED (judging failed on provenance). It cannot carry the verdict.
- Models: 2 to 3 to start, a strong model plus the Qwen workhorse. Not all 14.
- Run on DB copies, never the live DBs. Use `recall --ids` (zero side effects) to get the learnings per condition.

## Verification
- Phase 1: the recall eval harness `_meta/evals/recall` (29 positives, 16 negatives) before and after, no regression. Replay real queries on DB copies and measure tail surfacing and top-8 stability. Commit to main only if the gate passes.
- Experiment: report success rate and recurrence rate per condition, with the task list and the sample size. State the confidence limits honestly.

## Acceptance
- [ ] Phase 1 committed with the eval passing and replay numbers reported
- [ ] Experiment run with per-condition success and recurrence rates reported

