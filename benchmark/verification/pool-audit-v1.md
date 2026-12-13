# Task pool audit (independent verification of fleet-mcp#28 pool, commit 0d3418c)

Verdict: PASS WITH DISCLOSURES

The mechanics hold: the draw reproduces byte-for-byte, the pool is disjoint and fixed-rank, and every task checks out against the ledger and its brief hash. Two things need action or disclosure. Three briefs (nexus-office #1219, #1194, #1364) mention "Tradition", a possible TBS adjacency. The pool is also heavily runner-operations work (nexus-office is 57%), and its baseline traces are thin. Details follow.

## Check results

1. Draw reproducibility: PASS.
   - I copied benchmark/{pool,tasks,data} to a temp dir and ran `python3.12 benchmark/pool/draw.py` there. The output pool.json is `cmp`-identical to the committed file. The candidates.json SHA-256 matches the one recorded in pool.json.
   - The `ledger.py` rerun is also byte-identical to the committed data/ledger.md. Committed outputs were not touched, and `git status` is clean apart from this report.

2. Pool structure: PASS.
   - There are 60 tasks and 60 unique refs. Pilot has 10 and confirmatory has 50, with 0 overlap.
   - Ranks are exactly 1..10 and 1..50. They come from RNG keys, and the disjointness assertion is in code.
   - The pool is a stratified draw of the 169 eligible candidates.

3. Ledger and briefs: PASS.
   - For all 60 tasks, the runner ledger (opened read-only) shows state `done` and a note matching `commit <hex>`.
   - Each brief file is non-empty and its sha256 equals `brief_sha256`.
   - The last attempt outcome is "done" for all 169 candidates, so the continuity count is well-defined.

4. Mechanical eligibility and stratification: PASS, with notes.
   - No hardcoded refs appear in snapshot.py or draw.py. Eligibility is state=done, the repo allowlist, a TBS regex on title and brief, a commit regex on the outcome note, and a non-empty brief.
   - Funnel: 302 done tasks in personal repos, minus 38 TBS-title, 50 no-commit and 45 TBS-brief exclusions, leaves 169.
   - Selection runs only through the seed 20261212 shuffle, with floor 8 per stratum and largest-remainder allocation.
   - Caveat: the stratum regexes are broad and title-only, and "polling" absorbs many runner-operations tasks. Examples are `stale`, `queue`, `dependency`, `cron`, `schedule`, `disk`, `receipt` and `\bwait`. The regex patterns are design choices, not measured, as the README says. They were authored after the candidate list existed, so the README's prereg claim relies on them not being tuned. I found no evidence of tuning, but I cannot verify the order of authoring.
   - Step 1 reads live state, so snapshot.py is not reproducible later. The README discloses this.

5. Representativeness: ACCEPTABLE ONLY WITH DISCLOSURE.
   - Class split (stratified by design, not proportional):

     | Class | Population (169) | Pool (60) |
     |---|---|---|
     | continuity | 53 (31%) | 17 (28%) |
     | polling | 35 (21%) | 14 (23%) |
     | reference | 8 (5%) | 8 (13%) |
     | reexecution | 73 (43%) | 21 (35%) |

     Reference is taken in full (13% vs 5%). Reexecution is under-weighted. Any pooled rate must be stratum-weighted before it is read as a population rate.
   - Repo split (population / pool):

     | Repo | Population | Pool |
     |---|---|---|
     | nexus-office | 103 (61%) | 34 (57%) |
     | Vaults | 26 (15%) | 9 (15%) |
     | kernel-claude | 20 (12%) | 9 (15%) |
     | our4cuts | 11 | 4 |
     | paper-rooms | 4 | 3 |
     | llm-bench | 3 | 0 |
     | oss-contrib | 2 | 1 |

     modelmind and model-familiarity-engine have zero eligible tasks. The pool is not skewed relative to its population. The population itself is 61% nexus-office, which is runner and ops work, and the selection did not correct for that.
     - Pilot is 6/10 nexus-office, 3 Vaults and 1 our4cuts. It has no kernel-claude or paper-rooms.
     - Confirmatory is 28/50 nexus-office.
   - Self-heal and watchdog titles are 10/60 in the pool (17%) vs 28/169 in the population (17%). They are proportionate and do not dominate. The wider runner-operations group, found by a keyword regex of my own, is about 27/60 (45%) vs 67/169 (40%). It is dominant but not worse than in the population.
   - Attempt counts (population / pool):

     | Attempts | Population | Pool |
     |---|---|---|
     | 1 | 83 (49%) | 35 (58%) |
     | 2 | 33 (20%) | 8 (13%) |
     | 3 | 12 (7%) | 3 (5%) |
     | 4 or more | 41 (24%) | 14 (23%) |

     Single-attempt tasks are over-represented by about 9 points. There are 8 candidates with 10 or more attempts (max 113), and the pool holds 2 of them (27 and 34 attempts). Those two supply roughly 59 of the pool's 182 attempts.
   - The pooled non-done rate (118/182 = 64.8%) is therefore driven by the two outliers and by the definition of non-done. Non-done outcomes include `preempted` (113) and `machine` (87) across the candidate set. Those are runner or infrastructure interruptions, not agent re-execution waste, so the continuity class mixes the two.

6. Baseline-waste recompute: PASS.
   - I recomputed from the raw agent.log files with independent code, for paper-rooms#41, nexus-office#1759 and paper-rooms#71.
     - paper-rooms#41: 52 commands, 3 repeat commands, 54 reads and 22 re-reads. All match the table.
     - nexus-office#1759: 27 commands, 25 reads and 10 re-reads. Match.
     - paper-rooms#71: 148 commands, 1 repeat, 114 reads and 71 re-reads. Match.
   - My crude substring sleep count for #41 gave 1, but inspection shows the matches were JS `const sleep =` text and not `sleep N` commands. The reported 0 is correct.
   - Unmeasurable cases are labeled and not imputed. Attempt log availability across the 182 pool attempts is missing 148, claude-result-only 17, codex 10 and unparsed 7. Only 6/60 tasks have a trace, and 0/10 of the pilot.
   - Caveats:
     - Re-read rate (58.6%, 282/481) is counted per path across `cat/sed/head/tail`, and `sed -n` windows of one file count as re-reads, so it is an upper-ish proxy for waste. Nothing is proven avoidable.
     - paper-rooms#71 and nexus-office#1671 together supply 267/448 commands, and #1671 alone supplies 136 of the 282 re-reads, so the pooled traced rates are dominated by one task.
     - The traced tasks are all Codex lane, confirmatory, and most are repo-specific.

7. Em dashes: PASS. A grep for U+2014 across benchmark/pool, benchmark/data and benchmark/tasks/README.md found none.

## TBS check on pool briefs

None of the 60 tasks concerns the Thinking Brain School, the teaching MCP, lessons or tutoring, and no brief matched "lesson", "tutor" or "teach". Three briefs contain "Tradition", a local-model roster and dashboard system in nexus-office:

- nexus-office#1219 is a coder audition, Inkling 2 Mini vs Qwen3.8-27B (it uses `tradition implement`, `tradition/roster.md`, and report paths under `tradition/auditions/`).
- nexus-office#1194 is a coder audition, SenseNova-Loop-9B (same Tradition roster and `tradition implement` paths).
- nexus-office#1364 is a `[watchdog-fix]` for the job `com.aria.tradition-dashboard`.

The snapshot TBS regex only catches `tradition-harness`. Whether this "Tradition" is the-tradition-harness could not be established without reading TBS content, which I did not do. Recommendation: the owner should decide, and if Tradition is TBS-adjacent, remove these three tasks. Removal would change the draw, so it would have to be a documented re-run, not a hand swap. In the meantime, disclose it.

## Required disclosures

- The pool is a completed-task, personal-project sample dominated by nexus-office runner operations (57% of the pool, 61% of the population). Self-heal and watchdog tasks are 17%. Results do not generalize to non-ops work. The pilot has no kernel-claude or paper-rooms, and llm-bench has none of its 3 candidates drawn.
- Selection bias: only `done` tasks that have a commit note are eligible, so failed and abandoned work is excluded. 27% of done tasks in personal repos (83 of 302) were dropped for TBS patterns in title or brief.
- The strata are title-regex, not behavior. Pool class shares differ from the population. Population-level claims need stratum weights (population/pool per class).
- Non-done attempts count runner `preempted` and `machine` interruptions as continuity waste. The 64.8% non-done rate is outlier-driven (two tasks with 27 and 34 attempts).
- Baseline: traced repeat-read, polling, sleep and recall rates cover 6/60 tasks (10 Codex attempts, 0 pilot). They are single-task-dominated, so treat them as unproven and report them as such. The sleep and poll rates (0 and 1.6%) are lower bounds because only a regex over shell commands is used.
- snapshot.py depends on live ledger and GitHub state. The reproducibility guarantee covers the draw and onward, from committed candidates.json.
- Ledger outcome notes are runner self-reports, not independent verification (README already states this).
- The three Tradition-mentioning briefs above.
