# Confirmatory deviation: R230, R231, R232 attempt-1 (operator error, 2026-12-15 UTC)

Cause: the first driver launch ran with the local checkout lacking the bench-prereg-v1 and v2 tags (fetched from origin afterward), so with-arm runs R224 and R229 were refused before launch. A second driver was then started by mistake while R230 was still running, so R230, R231 and R232 overlapped on the shared local Worker port and were killed by SIGTERM (record.json error "SystemExit: terminated by signal 15") within seconds of launch. No agent outcome was observed for any of them: no verdict, tokens, or final diff were scored or inspected.

Handling: attempt-1 directories are preserved unmodified as interruption evidence and are not deleted. The three runs are re-executed as attempt 2 under the same harness, config, plan and arm. This is a pre-outcome operator fault, the same class as R203 attempt-1 (failed before any outcome). R224 and R229 never launched and run as attempt 1. Runs stay in the intent-to-treat data; any attempt-2 record is flagged retry_after_interruption and the analysis reports a sensitivity excluding these three pairs next to the primary.

## Addendum: missing node_modules (2026-12-15 UTC)

Root cause of every prelaunch "cache reset failed" record (R222, R224, R229, R231 attempts 1 and 2): this attempt's checkout had no node_modules, so isolated_store.mjs could not spawn wrangler (ENOENT). It affected only with-arm runs, which need the local Worker. No agent launched and no outcome was observed in any of them. `npm ci` fixed it. The affected runs are preserved as prelaunch-failure attempts and rerun as the next attempt number, the same class as R203 attempt-1 (fault before agent launch). Because of the retry, these pairs ran later than their planned block position; the primary analysis is unchanged and a sensitivity analysis excluding retried and reordered pairs is reported beside it.

## Addendum: relative --work path, R225 attempt-1 (2026-12-15 UTC)

R225 attempt-1 failed before any agent launch: `--work` was left at its relative default, so `git worktree add` (run with cwd in the task repo) created the worktree inside the task repo instead of the checkout and the fixture overlay step raised "fixture and worktree roots must exist". No outcome was observed. The stray worktree in the task repo was removed. attempt-1 is preserved as prelaunch-failure evidence; R225 was rerun as attempt 2 with an absolute `--work`. Same class as R203 attempt-1; the sensitivity analysis excluding retried pairs covers it.

## Addendum: resumed attempt, tags and interruptions (2026-12-15 UTC)

- R311 and R313 (with arm) were first refused before launch because the new checkout lacked the bench-prereg-v1 and v2 tags; no agent launched, no attempt directory, no outcome. Tags fetched; both ran as attempt 1.
- R314 attempt-1 (without arm) was killed by SIGTERM when the driver was restarted by the operator after the tag fix; no outcome was inspected. Preserved as interruption evidence; rerun as attempt 2.
- R222 attempt-2 was killed by an operator `timeout 170` wrapper while the agent was running; no outcome was inspected. Preserved; rerun as attempt 3. R229 (attempt 2) and R231 (attempt 3) completed normally.
- Consequence for scoring: the frozen scorer sums every attempt of a run and returns no total when any attempt has no usage events. Pairs R221/R222, R229/R230 and R231/R232 therefore appear as "missing or zero totals" in H1 (n 47 of 50 assigned). `benchmark/analysis/confirmatory/sensitivity_h1.py` reports H1 using the terminal successful attempt for all 50 pairs, labeled sensitivity. Neither changes the verdict.
