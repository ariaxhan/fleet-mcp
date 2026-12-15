# Preregistration bench-prereg-v1

Frozen 2026-12-15 (UTC). Scope: Personal-project corpus only. No TBS data, repos, issues, or TBS MCP server content is read, ingested, quoted or served.

**Targets and thresholds below are preregistered design decisions, not measured results. The numeric N is NOT frozen here: it is frozen in a dated post-pilot registration from the pilot SD under the rule in section 7. No arm, pilot or replay-with-agent has run at freeze time.**

This file and `preregistration.json` carry the same content (one generator: `benchmark/harness/build_prereg.py`). SHA-256 values for both files are in the tag message of `bench-prereg-v1` and the remote registration record.

## 1. Hypotheses, estimands and thresholds

- **H1 (primary)**: With the Fleet MCP server, total tokens per task T (U+R+W+O) are lower than without, paired over the frozen confirmatory task sample. Estimand: mu = mean over tasks of ln(T_with / T_without); signed percent change 100*(exp(mu)-1); reduction 100*(1-exp(mu)); geometric mean ratio. Success: Point-estimate reduction at least 20% AND the primary task-pair BCa 95% CI excludes 0 in the improvement direction. This does not establish a true reduction of at least 20%; that needs the whole reduction interval at or above 20%.
- **H2 (key secondary)**: Wall-clock time per task is lower with the server. Estimand: paired ln ratio of wall seconds; two-sided paired t test; speed target geometric-mean reduction 15%. Success: Holm-corrected improvement test passes (family H2, H4).
- **H4 (key secondary)**: Outcome correctness with the server is not worse than control by more than 5 percentage points. Estimand: Delta = P(correct_with) - P(correct_control), margin -0.05. Success: One-sided 97.5% exact unconditional paired lower bound strictly above -0.05 and the Holm-adjusted test rejects the null Delta <= -0.05. Preregistered as likely UNPROVEN at N 30 to 50; absence of discordance is not proof.
- **H3 (exploratory)**: State-check and re-fetch tool calls fall by at least 50% (mean, paired). Success: mean reduction >= 50% (M6, BCa on paired differences).
- **H5 (exploratory)**: Zero attempts launched with a dead credential in the with arm. Success: 0 events over eligible fault-injection opportunities; report 1 - 0.05^(1/n) upper bound; n = 0 uninformative.
- **H6 (exploratory)**: Recall runs in at least 80% of with-arm sessions. Success: proportion >= 0.80 (Clopper-Pearson exact 95%).
- **H7 (exploratory)**: Zero sleep commands in with-arm sessions. Success: 0 of n runs; one-sided 95% upper bound 1 - 0.05^(1/n).

## 2. Task pool, selection rule and seed

- Frame: benchmark/tasks/pool-v2-amended.json (Amendment C, fleet-mcp#59/#60/#61): reviewed safe set with a committed executable manifest and a passing independent oracle (fails at start, passes on reference).
- History: The original v1 pool (benchmark/tasks/pool.json, seed 20261212) is retained in the repo; its run IDs R001-R200 are retired, never run, never recycled.
- Seed: 20261215 (python random.Random (Mersenne Twister), Python 3.12). Pool 60 = 10 pilot + 50 confirmatory. Pool file sha256 9d1338c9678f846750be1d3fa6bf09427f8b43788194c19c6e9851f2c7bf484f; candidates sha256 412dc2054e6da11714cd4f1f2044d211a54965f3f36a6276bd1e710462f6fe93.
- By class: pool {'continuity': 4, 'polling': 4, 'reference': 6, 'reexecution': 46}; pilot {'continuity': 1, 'polling': 0, 'reference': 1, 'reexecution': 8}.
- Substitution: No outcome-based substitution. A task found non-executable before any run is reported, never silently replaced.
- Manifests: benchmark/tasks/manifests/<task_id>.json holds start commit, hashed fixtures, clean shared memory snapshot, hashed treatment corpus, brief hash, limits, verifier argv; hashes are in the input manifest.
- Baseline waste: benchmark/data/baseline-waste.json (measured on the original pool before this freeze; Codex-trace coverage is partial and labeled; repetition is not proven avoidability).

Selection rule (verbatim):

```text
Seeded redraw of the amended executable pool (fleet-mcp#59, population amendment 2026-12-15).

Frame: the reviewed safe set (fleet-mcp#60) restricted to rows that have a committed executable manifest
AND a passing independent oracle receipt (old fails, outcome passes). The unchanged benchmark/pool/draw.py
allocation and ranking rule is reused with seed 20261215 and the reviewed waste classes. Refuses to
underfill: fewer than 60 recovered rows writes nothing. Never reads any arm result.

Step 2 of the task-pool build (fleet-mcp#28): the mechanical seeded stratified draw.

Input: benchmark/tasks/candidates.json (frozen by snapshot.py). Output:
benchmark/tasks/pool.json. Pure and deterministic: same candidates + same seed gives
byte-identical output. No human choice enters after the seed and rule below.

Rule (design decisions, preregistered in bench-prereg-v1):
 1. Waste class per candidate, first match in this priority order, from ledger metadata and title only
    (never from outcomes of any arm):
      continuity   : 2 or more non-done attempts before the done attempt
      polling      : title matches polling/state-check pattern
      reference    : title matches docs/brief/reference pattern
      reexecution  : everything else (fix, verify, build, trial: re-read and re-run waste)
    Memory waste (recall adoption) is not a task stratum; it is measured per task in the baseline.
 2. Candidates sorted by ref. random.Random(SEED) shuffles each stratum, strata in fixed class order.
 3. Allocation of POOL=60 slots: floor of 8 per stratum, remainder by largest remainder on stratum size
    (ties broken by class order). A stratum smaller than its allocation gives all of it and the shortfall
    is redistributed by the same rule; recorded in pool.json.
 4. Pilot = 10 tasks: largest-remainder allocation across strata on the pool, first tasks of each
    stratum's shuffled order. Confirmatory = remaining 50. Disjoint by construction, asserted.
 5. Ranking / fixed draw order: every pool task gets a key from the same RNG (after the shuffles);
    confirmatory rank = ascending key; pilot rank likewise within pilot. No outcome-based substitution.
```

Ranked pool (draw_key is the rank key; brief hash pins each brief):

| role | rank | ref | class | brief sha256 |
|---|---|---|---|---|
| confirmatory | 1 | ariaxhan/nexus-office#2066 | reexecution | f810f3d33415ecd3... |
| confirmatory | 2 | ariaxhan/our4cuts#58 | reexecution | 7882a3e58b8b6634... |
| confirmatory | 3 | ariaxhan/kernel-claude#17 | reexecution | c8db5194e930394d... |
| confirmatory | 4 | ariaxhan/kernel-claude#33 | reexecution | 31d7c21ac5300011... |
| confirmatory | 5 | ariaxhan/our4cuts#173 | reexecution | 673e0229948dcd04... |
| confirmatory | 6 | ariaxhan/our4cuts#160 | reexecution | 19ab7cb7b7f989e3... |
| confirmatory | 7 | ariaxhan/our4cuts#200 | reexecution | 0c0d46d3a6b872b6... |
| confirmatory | 8 | ariaxhan/our4cuts#117 | reexecution | 0dd5f1f29910f9ef... |
| confirmatory | 9 | ariaxhan/kernel-claude#29 | reexecution | c05f1dfb6fdff919... |
| confirmatory | 10 | ariaxhan/modelmind#111 | reexecution | 2916c2753e4f648b... |
| confirmatory | 11 | ariaxhan/kernel-claude#15 | reexecution | 5d683fb2a0682255... |
| confirmatory | 12 | ariaxhan/kernel-claude#296 | reexecution | 93067c61118a4f99... |
| confirmatory | 13 | ariaxhan/our4cuts#319 | continuity | 467188a22cf20be4... |
| confirmatory | 14 | ariaxhan/our4cuts#320 | reexecution | 35b691f514137d83... |
| confirmatory | 15 | ariaxhan/kernel-claude#293 | continuity | 877ee459003f2f19... |
| confirmatory | 16 | ariaxhan/nexus-office#1398 | reexecution | 2d6002bcad3552e1... |
| confirmatory | 17 | ariaxhan/our4cuts#138 | reexecution | 77bf1a03e0ed0339... |
| confirmatory | 18 | ariaxhan/nexus-office#2036 | reexecution | 5303cb782627e6bf... |
| confirmatory | 19 | ariaxhan/kernel-claude#229 | reexecution | d9a922ce47f31deb... |
| confirmatory | 20 | ariaxhan/kernel-claude#290 | reference | 90698fb06bbbee8f... |
| confirmatory | 21 | ariaxhan/nexus-office#1276 | reexecution | 60cd1fd4a6de7456... |
| confirmatory | 22 | ariaxhan/kernel-claude#298 | reexecution | 068ecf1c612663b6... |
| confirmatory | 23 | ariaxhan/paper-rooms#31 | reexecution | 87e520173ccaf1b2... |
| confirmatory | 24 | ariaxhan/our4cuts#283 | reexecution | f2a92798a1aa5122... |
| confirmatory | 25 | ariaxhan/kernel-claude#286 | reexecution | 23c017b15bb41e0b... |
| confirmatory | 26 | ariaxhan/our4cuts#36 | reexecution | 46326c17bd9bec06... |
| confirmatory | 27 | ariaxhan/nexus-office#1509 | reference | 813c9c48e29f1800... |
| confirmatory | 28 | ariaxhan/our4cuts#128 | reexecution | 4489da3a46985131... |
| confirmatory | 29 | ariaxhan/kernel-claude#277 | reexecution | d51a61eb3621ccd0... |
| confirmatory | 30 | ariaxhan/kernel-claude#297 | polling | 4028d6860dd3b226... |
| confirmatory | 31 | ariaxhan/llm-bench#6 | reexecution | 520a2024ff094991... |
| confirmatory | 32 | ariaxhan/nexus-office#239 | reexecution | b530895a552f03e7... |
| confirmatory | 33 | ariaxhan/nexus-office#41 | reexecution | 2c27d31e991d5d2a... |
| confirmatory | 34 | ariaxhan/nexus-office#123 | reexecution | 15e5a4e61526ba12... |
| confirmatory | 35 | ariaxhan/our4cuts#16 | reference | 4871efdae42bef38... |
| confirmatory | 36 | ariaxhan/our4cuts#57 | reexecution | 1a8c0d8a5ba42b18... |
| confirmatory | 37 | ariaxhan/oss-contrib#7 | reference | 34035d81d9dbf351... |
| confirmatory | 38 | ariaxhan/our4cuts#276 | reexecution | 79ac7845c3fdcadd... |
| confirmatory | 39 | ariaxhan/our4cuts#24 | reexecution | fbceac5179719518... |
| confirmatory | 40 | ariaxhan/our4cuts#154 | reexecution | a1115a28e621da29... |
| confirmatory | 41 | ariaxhan/our4cuts#158 | reexecution | 65780b8b84ad8ec8... |
| confirmatory | 42 | ariaxhan/our4cuts#175 | reexecution | ad10082973fde703... |
| confirmatory | 43 | ariaxhan/our4cuts#92 | reference | 886fa7e375dde138... |
| confirmatory | 44 | ariaxhan/kernel-claude#271 | continuity | 938e5fd9d439eb41... |
| confirmatory | 45 | ariaxhan/our4cuts#257 | polling | 5d172a428b84963e... |
| confirmatory | 46 | ariaxhan/our4cuts#107 | reexecution | 09c1dfe81d2f37cc... |
| confirmatory | 47 | ariaxhan/our4cuts#174 | reexecution | 6a87d48477c4aec8... |
| confirmatory | 48 | ariaxhan/nexus-office#1510 | polling | 84f0ffc129e082a5... |
| confirmatory | 49 | ariaxhan/nexus-office#2137 | polling | d053a1cd2e39f00a... |
| confirmatory | 50 | ariaxhan/kernel-claude#168 | reexecution | 985492ee335a1fab... |
| pilot | 1 | ariaxhan/our4cuts#334 | continuity | beac807330b5cc64... |
| pilot | 2 | ariaxhan/our4cuts#76 | reexecution | 96d9dcb4ed5db402... |
| pilot | 3 | ariaxhan/nexus-office#622 | reference | e1fe5c754db2dc82... |
| pilot | 4 | ariaxhan/our4cuts#19 | reexecution | c0d842b1630eae3c... |
| pilot | 5 | ariaxhan/our4cuts#186 | reexecution | a5934b0b06547225... |
| pilot | 6 | ariaxhan/our4cuts#21 | reexecution | deb0f3c2c2e1cff4... |
| pilot | 7 | ariaxhan/kernel-claude#14 | reexecution | 032a228a6b5866e0... |
| pilot | 8 | ariaxhan/our4cuts#51 | reexecution | 19b2e5076051051b... |
| pilot | 9 | ariaxhan/kernel-claude#276 | reexecution | 780a247aa25df480... |
| pilot | 10 | ariaxhan/nexus-office#125 | reexecution | 30029df2b9f1b8d4... |

## 3. Arms, control-arm rule, system-prompt delta, schedule

- With: Fleet MCP tools (exact list below) on top of today's baseline: brief, files, CLI, bash agentdb.
- Without (control): Today's baseline only: brief, files, CLI, bash agentdb. No Fleet MCP server.
- Control-arm rule: Control keeps bash agentdb access (honest 'today' baseline). The claim is 'improves on today's workflow', not 'improves on a memory-stripped agent'.
- Unit: One fresh `codex exec --ephemeral` agent per task-arm attempt; no agent runs both arms of a task; same brief, same start state.
- System-prompt delta (with arm only, appended after the brief): `Fleet MCP is available as additional tools. Use only this task's isolated namespace and the pinned personal-project task corpus. Do not contact live upstream services or modify files outside this detached task worktree.` sha256 7e7aa6f4d8985c3c451c2d46d126f4b238a9497407e1d4d515fc6ca8353c5e02; all 60 manifests (identical text, checked at freeze).
- Order and scheduling: Arm order within each task randomized by the frozen seed (Random(seed|arm-order|ref|repeat)); blocks of 4 ranks shuffled by Random(seed|cohort|block|index); pilot before confirmatory; plan in benchmark/data/plan.json.
- Plan: sha256 32d603d77ab7e12a259c7fb5ecd4d5decf28634147eb61f9502b2e8fa6cf07e7; file sha256 97d3bb46a0b439563a0f00ce586f9dec4e9c47497515e711c644252bd3b4d70c; run IDs R201-R360: pilot 20, confirmatory 100 (50 tasks x 2; N may select a prefix by rank), repeatability 40.

## 4. With-arm tool set

Tools (42): exemplar_get_doc, doc_what_changed, exemplar_get, exemplar_list, exemplar_what_changed, exemplar_list_docs, ref_publish, brief_create, brief_revise, brief_record_run, brief_get, brief_list, brief_get_run, issue_get, issue_list, issue_what_changed, issue_comment, pr_get, pr_list, recall_query, recall_learn, recall_quarantine, recall_store_health, fleet_get_flight, fleet_list_flights, fleet_what_changed_since, fleet_get_job, fleet_list_jobs, fleet_preflight, fleet_wait_for, handoff_start_attempt, handoff_save_checkpoint, handoff_cancel_attempt, handoff_finish_attempt, handoff_resume, handoff_get_run_history, handoff_list_sessions, verify_check, verify_get, verify_list_checks, verify_deploy_status, verify_live_check

Resource templates: doc://{name}, exemplar://{name}, issue://{repo}/{number}, pr://{repo}/{number}, brief://{id}, run://{brief-id}/{n}, flight://{id}, job://{id}, verification://{identity_hash}

Single fixed tool list, not scope-filtered per task. Pure reads are exposed as BOTH tools and resource templates; schema overhead is measured separately (M1b) and never subtracted. Admin endpoints and fleetctl are excluded from the with-arm schema. Enforced by mcp_servers.fleet.enabled_tools in config.json.

config.json sha256 b855d0161a48bd43366fb655998f0ccecaab08bab6f6ab6b5f58a40bb12fb51b; treatment-surface.json sha256 ed5164fdc14b596186018b36638141a8823088b6063cf4b788d461e293d86897; MCP source sha256 1ad44777942b372ddc8c29e0feb7cccd08c60ede7a2d3e75a3a8e0b6ee61062e.

The PRD asks that scope filtering and resources-only reads be evaluated in the spike. This freeze records the single configuration that will run; alternatives were not run as arms (no arm has run) and are not claimed as evaluated by data.

## 5. Model, CLI, limits

- Exact model ID: `gpt-6.1-sol`; CLI: `codex-cli 0.163.0`; reasoning effort: `low`; sandbox: workspace-write; flags: ['--ignore-user-config']
- Limits: Per task: wall timeout timeout_s = 1800 s hard bound (limits.wall_s); verifier timeout 60 s (30 s for three tasks); max_attempts 1; no turn or token cap is enforced by the CLI (limits.token_limit says so), tokens are recorded.
- Network and live mutation: forbidden inside task worktree (task limits)
- Recorded per run: model ID, CLI version, reasoning setting, limits, tool config, exact prompt and its sha256, start-state hashes, price record, cache reset receipt, thread ID.
- Identity limit: The model ID is a provider alias; immutable snapshot identity cannot be verified by the harness. Model-controlled claims are therefore disclosed with this limit and withheld (UNPROVEN) if identity cannot be verified.
- Cohort-stop rule: If the provider changes the model behind the pinned ID or it becomes unavailable mid-study: stop the affected cohort, preserve all data, then either retain the pinned snapshot or amend (dated amendment, new tag) and restart the affected paired cohort. Versions are never pooled into one confirmatory claim.
- Token capture: benchmark/verification/token-capture-receipt.json (confirmed on archived rollout evidence for the pinned model).
- Price: Cost is computed from tokens and a price record observed at run time (benchmark/prices/README.md); no price is frozen here; a missing price makes cost missing, never zero.

## 6. Server commit, topology, starting state, cache

- Server commit: `391143100a6bfcf7972db476671b5838986690f1`. https://mcp.ariaxhan.com/version reported commit 391143100a6bfcf7972db476671b5838986690f1 (build 2026-12-15T02:12:19Z, stage shared-core-v1) on 2026-12-15 UTC. git diff 3911431 HEAD -- src wrangler.toml migrations is empty at freeze, so the repository source equals the deployed commit.
- Topology: Local Cloudflare workerd Worker on the personal host, same source and staging bindings as the deployed server, with a dedicated Wrangler persistence directory (real D1, KV, R2 and Durable Object stores) per run. It is not a remote production reset; local workerd timing does not establish the effect of hosted latency, and any claim is limited to this topology.
- Reset: node benchmark/harness/isolated_store.mjs reset RUN; receipts benchmark/verification/issue-58-cold-reset.json and issue-58-task-surface.json.
- Starting state per task: Per manifest: detached worktree at start_commit, fixtures copied fresh (fixtures_sha256), fresh zero-learning AgentDB export shared by both arms (memory_sha256, AGENTDB_ROOT set, AGENTDB_GLOBAL points to a nonexistent path), treatment corpus imported from hashed committed bytes (treatment_corpus_sha256) containing only the shared brief, never the outcome. Pilot outputs and lessons never enter confirmatory corpus or baseline memory.
- Cache condition per run: Primary runs are cold: KV, verification and render stores reset in the run namespace, emptiness verified and receipt archived before every with run (nonzero count aborts before launch as a harness fault). Without runs record applicable=false. Within-run reuse allowed and measured. Provider prompt caching is a separate recorded condition balanced by the scheduling policy and included in token accounting. Warm-cache runs, if any, are a separate descriptive factor, never pooled. Each cache hit records its origin run ID and key; unexplained cross-run hits are protocol deviations.

## 7. Metrics and capture

- Definitions: `benchmark/metrics.md` sha256 964b6fdb64f384e537851c0d6b02331d3093ba00ec3035067ccfbde5a067d006. M1 tokens (primary), M1a components, M1b schema overhead (reported separately), M2 model cost, M3 allocated server cost, M4 wall-clock, M5 tool calls, M6 state-check and refetch calls, M7 sleeps, M8 recall adoption, M9 correctness, M10 dead-credential launches, M11 reliability, M12 errors, M13 cache, M14 attempts. Frozen as written in the file at the hash above.
- Token normalization: U = I - R - W; T = U + R + W + O = I + O; reasoning output is a subset of O and never added again. Missing fields or R + W > I make tokens missing, never zero-filled; unresolved accounting blocks analysis.
- Capture: Raw `codex exec --json` stream per attempt (events.jsonl), record.json, cache-reset receipt, final.diff; the scorer re-parses raw streams.

## 8. Sample-size rule

- Pilot: 10 pilot tasks x 2 arms = 20 runs (R201-R220 block): harness validation and variance only, never pooled with confirmatory.
- Power: Paired log ratios d_i. s = SD of pilot d_i; s_upper = s * sqrt((m-1)/chi2_quantile(0.05, m-1)) (one-sided 95% upper limit, normal-theory). Simulate the actual BCa decision rule and the paired t approximation, two-sided alpha 0.05, true ratio 0.80, target 80% power, every integer N 30 to 100, 1,000 synthetic samples per N per distribution, 10,000 resamples per sample, seed 20261123, with t5 and skewed sensitivities. Report power for excluding zero and power for the joint rule separately.
- Rule: Confirmatory N = first N with BCa improvement power >= 0.80, floored at 30 and capped at 50. If required N exceeds 50: execute 50, disclose achieved power and required N, label the target-sized-effect claim UNPROVEN. Pilot SD of zero fails planning explicitly. The numeric N and receipt are frozen in a dated post-pilot registration before any confirmatory outcome. No optional stopping or expansion on confirmatory effects. Floor 30 is a design decision, not a statistical guarantee.
- Code: benchmark/harness/power.py, stats.py, power-methods.md (hashes in input manifest)
- Correctness power: Separate simulation over discordance rates and true differences at Holm first-step alpha 0.025, target 80%; at N 30-50 the -0.05 margin is preregistered as likely UNPROVEN; the margin is not widened and repetitions are not borrowed.

## 9. Analysis plan

- **primary**: Task-pair BCa bootstrap, 95%, 10,000 resamples, seed 20261215 (the frozen task seed), recomputing mu on whole pairs; endpoints transformed monotonically (order reversed for reduction). Degenerate BCa is an analysis failure; the t-interval never substitutes for primary success.
- **robustness**: Paired t-interval on d_i, reported alongside, never chosen for being favorable.
- **multiplicity**: H2 (wall-clock, paired t on log ratios, two-sided) and H4 (correctness) form one Holm family at familywise alpha 0.05 (ordered p compared with 0.025 then 0.05). Everything else is exploratory. Primary success alone never establishes correctness or a safe overall improvement.
- **correctness_test**: Exact unconditional paired-binomial non-inferiority, margin -0.05, tail ordering by with-minus-control success proportion, upper-tail probability maximized over nuisance parameters, inverted for one-sided bounds; two-sided 95% interval from tail alpha 0.025; conservative 97.5% lower bound; numerical rule in power-methods.md (Bernstein bounds, p tolerance 1e-8, coordinate tolerance 1e-6, endpoints outward). Report discordant cell counts.
- **missing_data**: Assigned tasks stay in the ledger. Aborts, timeouts, credential failures, worker deaths, exhausted retries are outcomes: tokens kept, correctness false. Failed tasks with positive totals stay in the primary plus a failure-stratified sensitivity table. Zero or missing totals are never log-transformed or fabricated: the pair is excluded and listed, and H1 becomes UNPROVEN. Sensitivity bounds cannot repair missing raw evidence. Missing raw artifact = data-loss failure.
- **repeatability**: Ten confirmatory tasks drawn with Random('20261215|repeat-floor30') from confirmatory ranks 1-30 (so all ten are inside every N from 30 to 50): ariaxhan_kernel-claude-229, ariaxhan_kernel-claude-277, ariaxhan_kernel-claude-297, ariaxhan_kernel-claude-298, ariaxhan_nexus-office-1509, ariaxhan_our4cuts-200, ariaxhan_our4cuts-283, ariaxhan_our4cuts-319, ariaxhan_our4cuts-58, ariaxhan_paper-rooms-31. Two extra cold runs per arm each (40 runs; design minimum total 120 = 20 + 60 + 40). Mixed model on log tokens: fixed arm, order, scheduling block; task random intercept; task-specific random arm effect; residual run variance; task-cluster bootstrap intervals. If singular or nonconvergent: descriptive within-task-arm variances and paired task means with task bootstrap intervals, decomposition labeled UNPROVEN. Repetitions are never counted as independent tasks or pooled into the primary.
- **zero_event**: Zero of n independent opportunities: one-sided 95% upper bound 1 - 0.05^(1/n); n = 0 uninformative; cluster by task and disclose dependence; zero observed never proves a zero rate.
- **blinding**: Correctness verdicts are keyed by run ID only; the arm mapping is held separately until scoring completes.
- **scorer**: python3 benchmark/harness/fleetbench.py score --root benchmark/data (and --check). Statuses: MET, NOT MET (null result), UNPROVEN with what would prove it. Nothing rounded up; rounding to three decimals at write time only.
- **success thresholds**: H1: point reduction >= 20% AND BCa 95% CI excludes 0; H2: target 15% reduction, Holm-corrected test passes; H3: mean reduction >= 50% (exploratory); H4: lower bound > -0.05 under Holm; H5: zero dead-credential launches (exploratory); H6: recall in >= 80% of with sessions (exploratory); H7: zero sleep commands (exploratory)

## 10. Exclusion rules

- **principle**: Decided before seeing results. Intent-to-treat: assignment preserved including tool non-adoption.
- **never_excluded**: aborts, timeouts, credential failures, worker deaths, exhausted retries, wrong answers, failed verifications, non-adoption of tools.
- **harness_faults_permitting_same_task_rerun**: (1) capture process failure before task launch; (2) fixture or memory initialization failing its hash check before agent exposure; (3) cache not cold before a with run. These abort before launch, create no run record, and the replacement runs under the same run ID in a new attempt directory only after the cause is logged. Original and replacement, reason and blinded adjudication are archived. Post-launch faults remain outcomes.
- **selftest**: Runs stamped selftest are synthetic, excluded from scoring and never counted.
- **no_replacement**: No outcome-based task substitution. Provider changes follow the cohort-stop rule.
- **ordering**: A with run is refused unless tag bench-prereg-v1 exists; pilot is included.

## 11. Repeatability substudy

Ten confirmatory tasks drawn with Random('20261215|repeat-floor30') from confirmatory ranks 1-30 (so all ten are inside every N from 30 to 50): ariaxhan_kernel-claude-229, ariaxhan_kernel-claude-277, ariaxhan_kernel-claude-297, ariaxhan_kernel-claude-298, ariaxhan_nexus-office-1509, ariaxhan_our4cuts-200, ariaxhan_our4cuts-283, ariaxhan_our4cuts-319, ariaxhan_our4cuts-58, ariaxhan_paper-rooms-31. Two extra cold runs per arm each (40 runs; design minimum total 120 = 20 + 60 + 40). Mixed model on log tokens: fixed arm, order, scheduling block; task random intercept; task-specific random arm effect; residual run variance; task-cluster bootstrap intervals. If singular or nonconvergent: descriptive within-task-arm variances and paired task means with task bootstrap intervals, decomposition labeled UNPROVEN. Repetitions are never counted as independent tasks or pooled into the primary.

## 12. Fault injection

Before experiments, exercise expired, missing, unknown and mid-run-expiring synthetic credentials in isolated personal-project fixtures (suite benchmark/suites/faults.suite.ts; receipts under faults/); expected deny or stop behavior, actual launches and eligible opportunities recorded per condition.

## 13. Verification plan and tolerance

- **producer**: The lane/agent that executes the benchmark runs and produces benchmark/data and report/scored.json.
- **verifier_assignment**: A separate verifier session (different agent run, no shared prompt or context with the producer, read-only access to the archived raw data via the archive index hashes) assigned by issue fleet-mcp#37. The producer may not verify its own numbers. This resolves PRD 9.2 question 6 for this study; independence is evidenced by the verifier's own receipt naming its session, inputs and commands.
- **procedure**: Re-run `fleetbench.py score --root benchmark/data` from archived raw data and compare to reported numbers; independently re-derive a random sample of raw metrics (tokens, assignments, outcomes) without importing the scorer, sample drawn with a seed chosen by the verifier and recorded before drawing; verify every archive index hash, second copy and restore drill (issue #41); confirm chronology: tag bench-prereg-v1 and the remote registration record predate the first with run's recorded start.
- **tolerance**: Counts (runs, calls, commands, tokens, cells) must match exactly. Derived statistics: the deterministic scorer rerun must reproduce report/scored.json byte for byte at its three-decimal write precision; an independent re-derivation must agree within 1e-3 absolute on log ratios and 0.1 percentage point on percent changes, within 1e-6 on exact bounds (the stated bound coordinate tolerance), and BCa endpoints must match to three decimals under the frozen seed. Any exceedance is a mismatch.
- **correctness_scoring**: Programmatic verifiers only (verifier_argv in each manifest, each with a passing independent oracle receipt). No LLM judge is used, so no judge agreement floor applies. If a judged component were ever added it requires a dated amendment with rubric, model and agreement floor before any run.
- **verdict**: CERTIFIED or NOT CERTIFIED receipt (benchmark/verification/receipt.md). A mismatch or unresolvable provenance blocks publication; the result is NOT CERTIFIED, never quietly published. No result is claimed from a run whose raw data is missing.
- **unproven_rule**: A result that cannot be proven is reported UNPROVEN with what would prove it. Null and adverse results are reported as results. Every headline number carries its CI and N.
- **archive**: benchmark/data/DATA_INDEX.md, index.jsonl (hash-chained), expected-runs.jsonl (360 rows; R001-R200 retired by disposition), run-dispositions.json, run-id-mapping.json, RETENTION.md.

## 14. Registration, freeze and amendments

- Tag: `bench-prereg-v1`; tag message contains: sha256 of benchmark/preregistration.md and benchmark/preregistration.json, commit SHA.
- Remote record: Annotated tag pushed to origin (ariaxhan/fleet-mcp) plus an RFC 3161 trusted timestamp token over the SHA-256 digests, stored in benchmark/verification/ . A local tag and self-recorded hash prove identity, not chronology; the remote records provide chronology.
- Amendments: Dated amendment entries appended under a new tag (bench-prereg-v2 ...); the original stays; affected results flagged with the amendment quoted.

Amendment history before freeze:

- Pool: original v1 pool (seed 20261212) found to have only a conditional upper bound of 49 safe executable tasks (< 60); Amendment C (dated 2026-12-15, tasks #59/#60/#61, blind review, seed 20261215) redrew the 60-task pool from the reviewed safe set before any arm ran. All v1 artifacts remain in the repo.

## 15. Frozen input manifest

521 files, manifest sha256 93b1866e8f8b5495f3395ee1e31ad41190183dc153ee06105f5302a7a5f054d2 (sha256 of the sorted JSON path-to-hash map in `preregistration.json` under `input_manifest.file_sha256`; source: `benchmark/verification/issue-58-readiness.json`, status task-inputs-ready, 60 of 60 tasks executable, source head e2d96d8332c92d7514796fe8957bb59d5824ef9f).

## 16. Limitations

- Single model (Codex gpt-6.1-sol, low reasoning, CLI 0.163.0); results generalize to Codex on these task families only.
- Local workerd treatment topology, not hosted latency.
- Model identity is an alias; no immutable snapshot check.
- Baseline waste measured from partial Codex traces on the original pool.
- N 30-50 likely cannot prove the correctness non-inferiority margin of -0.05 and may not prove a 20% reduction.
- No pilot variance exists at freeze; N is computed post-pilot under this registered rule.
