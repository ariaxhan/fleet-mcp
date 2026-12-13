# Task pool audit v2 (independent verification of fleet-mcp#28 pool, commit 65bc110, after TBS pattern widening)

Verdict: PASS WITH DISCLOSURES

The mechanics hold. The draw reproduces byte-for-byte, the pool is disjoint with fixed ranks, and every task matches the ledger and its brief hash. The "Tradition" finding from v1 is resolved. The remaining items are disclosures: the pool is runner-operations heavy, strata are title-regex classes, the baseline trace covers 7 of 60 tasks, and `snapshot.py` and `baseline.py` read live state.

I did not read TBS repos or content. I only searched the committed benchmark files and briefs for TBS terms.

## Check results

1. Draw reproducibility: PASS.
   - I copied benchmark/{pool,tasks,data} to a temp dir and ran `python3.12 draw.py` there. The new pool.json is `cmp`-identical to the committed one.
   - The candidates.json SHA-256 is d2b85df7...3a8, matching `candidates_sha256` in pool.json. Rerunning `ledger.py` gave an identical data/ledger.md.
   - `git status` is clean apart from this report.

2. Structure: PASS.
   - There are 60 tasks and 60 unique refs. Pilot has 10 and confirmatory has 50, with 0 overlap, and the code asserts disjointness.
   - Ranks are exactly 1..10 and 1..50. They come from RNG keys drawn after the shuffles.
   - Population by class is continuity 52, polling 35, reference 6, reexecution 73 (166 candidates). Pool allocation is 18, 15, 6, 21. Pilot allocation is 3, 3, 1, 3.

3. Ledger and briefs: PASS.
   - The ledger was opened with `mode=ro`. For all 60 tasks, state is `done` and the note matches `commit <hex>`.
   - Each brief file is non-empty and its sha256 equals `brief_sha256`. 0 failures.

4. Mechanical selection: PASS.
   - No hardcoded refs appear in snapshot.py or draw.py. Eligibility is state, repo allowlist, regexes and a non-empty brief. Selection is seed 20261212, a per-stratum shuffle, and largest-remainder allocation with a floor of 8.
   - The revision is a documented rerun and not a hand swap. Compared with 0d3418c, candidates.json differs only by removal of the 3 "Tradition" candidates (nexus-office #1219, #1194, #1364). Every other candidate record is identical.
   - Because the RNG stream shifted, the pool changed by 8 tasks (52 of 60 retained, 8 replaced). That is expected from a seeded rerun.
   - Adversarial note: the TBS regex was widened after the v1 audit looked at the pool. This is a legitimate correction. It is also a reason the README should keep its revision note, and it does.
   - The strata regexes (polling, reference) were authored after the candidate list existed. I found no evidence of tuning, but the order of authoring cannot be verified.

5. Representativeness: ACCEPTABLE WITH DISCLOSURE.

   | Class | Population (166) | Pool (60) |
   |---|---|---|
   | continuity | 52 (31%) | 18 (30%) |
   | polling | 35 (21%) | 15 (25%) |
   | reference | 6 (4%) | 6 (10%) |
   | reexecution | 73 (44%) | 21 (35%) |

   Reference is taken in full, and reexecution is under-weighted. The class split is stratified by design, not proportional.

   | Repo | Population | Pool |
   |---|---|---|
   | nexus-office | 100 (60%) | 34 (57%) |
   | Vaults | 26 | 9 |
   | kernel-claude | 20 | 9 |
   | our4cuts | 11 | 4 |
   | paper-rooms | 4 | 3 |
   | llm-bench | 3 | 0 |
   | oss-contrib | 2 | 1 |

   modelmind and model-familiarity-engine have no eligible candidates. The pilot is 7 nexus-office and 3 Vaults only. It has no kernel-claude, paper-rooms or our4cuts.

   Self-heal and watchdog titles are 11/60 (18%) in the pool vs 27/166 (16%) in the population. They are proportionate.

   | Attempts | Population | Pool |
   |---|---|---|
   | 1 | 82 (49%) | 35 (58%) |
   | 2 | 32 (19%) | 7 (12%) |
   | 3 | 12 (7%) | 4 (7%) |
   | 4 or more | 40 (24%) | 14 (23%) |

   - Single-attempt tasks are over-represented by about 9 points.
   - The population has attempt-heavy tails (113, 57, 34, 27, 18). The pool holds 34, 27 and 18, so 79 of its 198 attempts come from 3 tasks.
   - The pool non-done rate is 135/198 = 68.2%. The population rate is 465/636 = 73.1%.
   - Non-done outcomes in the pool are blocker 87, machine 29, failed 16, and 1 each of preempted, retired and verification-tool. The population's 113 `preempted` attempts are almost entirely concentrated in tasks not drawn. "Continuity waste" therefore mixes agent blockers with runner `machine` interruptions.

   TBS and term check:
   - No brief file and no pool.json, candidates.json or data file contains "tradition", "tbs", "thinking brain", "lesson", "teach", "tutor", "caleb", "bwon" or "homeclass". No title matches either.
   - The v1 Tradition tasks are gone from the pool and from the candidates.

6. Baseline-waste recompute: PASS.
   - I independently re-parsed raw codex agent.log files for two tasks.
     - nexus-office#1712: 12 commands, 0 repeats and 4 recall commands. All match the table (12 / 0 / recall 4).
     - kernel-claude#299: 27 commands, 0 repeats, 3 `agentdb recall` commands and 17 extra re-reads. All match. My independent read count was 27 vs the reported 29, a small regex difference that does not change the re-read figure.
     - sleep commands are 0 in both, as reported.
   - Unmeasurable cases are labeled and not imputed. Attempt log availability over 198 attempts is missing 161, claude-result-only 19, codex 11 and unparsed 7. The README and the limits list say Claude logs are not measurable and that the missing logs are counted as missing.
   - Trace coverage is 7 of 60 tasks, 1 of 10 in the pilot. The README states this.
   - Caveats:
     - The reference-class re-read rate (136/184) comes from one task, nexus-office#1671. That task alone supplies 136 of the 282 pooled re-reads.
     - Every one of the 7 traced tasks used `agentdb recall` (7/7). Baseline recall adoption is therefore at ceiling in the traced sample, though only 7 tasks are traced. The memory-waste measurement will not be able to show an adoption increase.
     - Sleep and poll rates are lower bounds, since only a regex over shell commands is used.
     - Missing-log count moved (v1: 148, now 161), apparently because of the changed pool, since baseline.py reads the live filesystem. It is not reproducible from the repo alone.

7. Em dashes: PASS. A grep for U+2014 across benchmark/pool, benchmark/data and benchmark/tasks/README.md found none.

## Required disclosures

- Population: the pool is a completed-task, personal-project sample dominated by nexus-office runner operations (57% of the pool, 60% of the population). Results do not generalize to non-ops work, and the pilot has no kernel-claude, paper-rooms or our4cuts task.
- Selection bias: only `done` tasks with a commit note are eligible, so failed and abandoned work is excluded. Of the 302 done tasks in personal repos, 136 were dropped by TBS title (40), no commit note (49) and TBS brief (47).
- Strata are title and ledger regex, not behavior. Class shares in the pool differ from the population, so any population-level claim needs stratum weights (population/pool per class). Reference is over-sampled 2.5x and reexecution under-sampled.
- The non-done rate (68.2%) is driven by a few high-attempt tasks and counts runner `machine` interruptions alongside blockers and failures. It is not pure agent re-execution waste.
- Baseline trace metrics (re-reads, repeats, polling, sleep, recall) cover 7/60 tasks and 1/10 pilot tasks, and are dominated by single tasks. They are unproven as pool baselines. Recall adoption in the traced tasks is already 100%.
- Reproducibility covers draw.py, ledger.py and onward from the committed candidates.json. snapshot.py and baseline.py depend on live ledger, GitHub and filesystem state.
- Outcome notes are runner self-reports and not an independent oracle (the README says so).
- The pool was redrawn once after the v1 audit, with a widened TBS pattern. This is recorded in the README revision note, and v1 is retained.
