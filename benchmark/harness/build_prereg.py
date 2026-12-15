#!/usr/bin/env python3.12
"""Build benchmark/preregistration.json and .md from one structure (bench-prereg-v1).

Run `python3.12 benchmark/harness/build_prereg.py` to write, `--check` to verify the committed files match.
The input manifest is the sha256 of every frozen input listed by benchmark/harness/readiness.py, taken from
benchmark/verification/issue-58-readiness.json (hashes), so the frozen protocol names the exact bytes it freezes.
No agent arm is launched by this script. No outcome informs any value in it.
"""
import hashlib, json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
SERVER_COMMIT = "391143100a6bfcf7972db476671b5838986690f1"
SRC_SHA = json.loads((ROOT / "benchmark/harness/treatment-surface.json").read_text())["mcp_source_sha256"]


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def build():
    cfg = json.loads((ROOT / "benchmark/harness/config.v1.json").read_text())
    surf = json.loads((ROOT / "benchmark/harness/treatment-surface.json").read_text())
    pool = json.loads((ROOT / "benchmark/tasks/pool-v2-amended.json").read_text())
    plan = json.loads((ROOT / "benchmark/data/plan.json").read_text())
    ready = json.loads((ROOT / "benchmark/verification/issue-58-readiness.json").read_text())
    manifest = json.loads((ROOT / "benchmark/tasks/manifests/ariaxhan_our4cuts-334.json").read_text())
    inputs = {k: v for k, v in sorted(ready["hashes"].items())}
    inputs_sha = hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()
    tasks = [{k: t[k] for k in ("role", "rank", "ref", "repo", "title", "waste_class", "draw_key", "brief_sha256")}
             for t in sorted(pool["tasks"], key=lambda t: (t["role"], t["rank"]))]
    P = {}
    P["schema"] = "fleet-mcp.preregistration/v1"
    P["tag"] = "bench-prereg-v1"
    P["frozen_date_utc"] = "2026-12-15"
    P["scope"] = "Personal-project corpus only. No TBS data, repos, issues, or TBS MCP server content is read, ingested, quoted or served."
    P["status_note"] = ("Targets and thresholds below are preregistered design decisions, not measured results. The numeric N is NOT frozen here: "
                        "it is frozen in a dated post-pilot registration from the pilot SD under the rule in section 7. No arm, pilot or replay-with-agent "
                        "has run at freeze time.")
    P["hypotheses"] = [
        {"id": "H1", "tier": "primary", "text": "With the Fleet MCP server, total tokens per task T (U+R+W+O) are lower than without, paired over the frozen confirmatory task sample.",
         "estimand": "mu = mean over tasks of ln(T_with / T_without); signed percent change 100*(exp(mu)-1); reduction 100*(1-exp(mu)); geometric mean ratio.",
         "success": "Point-estimate reduction at least 20% AND the primary task-pair BCa 95% CI excludes 0 in the improvement direction. This does not establish a true reduction of at least 20%; that needs the whole reduction interval at or above 20%."},
        {"id": "H2", "tier": "key secondary", "text": "Wall-clock time per task is lower with the server.",
         "estimand": "paired ln ratio of wall seconds; two-sided paired t test; speed target geometric-mean reduction 15%.",
         "success": "Holm-corrected improvement test passes (family H2, H4)."},
        {"id": "H4", "tier": "key secondary", "text": "Outcome correctness with the server is not worse than control by more than 5 percentage points.",
         "estimand": "Delta = P(correct_with) - P(correct_control), margin -0.05.",
         "success": "One-sided 97.5% exact unconditional paired lower bound strictly above -0.05 and the Holm-adjusted test rejects the null Delta <= -0.05. Preregistered as likely UNPROVEN at N 30 to 50; absence of discordance is not proof."},
        {"id": "H3", "tier": "exploratory", "text": "State-check and re-fetch tool calls fall by at least 50% (mean, paired).", "success": "mean reduction >= 50% (M6, BCa on paired differences)."},
        {"id": "H5", "tier": "exploratory", "text": "Zero attempts launched with a dead credential in the with arm.", "success": "0 events over eligible fault-injection opportunities; report 1 - 0.05^(1/n) upper bound; n = 0 uninformative."},
        {"id": "H6", "tier": "exploratory", "text": "Recall runs in at least 80% of with-arm sessions.", "success": "proportion >= 0.80 (Clopper-Pearson exact 95%)."},
        {"id": "H7", "tier": "exploratory", "text": "Zero sleep commands in with-arm sessions.", "success": "0 of n runs; one-sided 95% upper bound 1 - 0.05^(1/n)."},
    ]
    P["task_pool"] = {
        "frame": "benchmark/tasks/pool-v2-amended.json (Amendment C, fleet-mcp#59/#60/#61): reviewed safe set with a committed executable manifest and a passing independent oracle (fails at start, passes on reference).",
        "history": "The original v1 pool (benchmark/tasks/pool.json, seed 20261212) is retained in the repo; its run IDs R001-R200 are retired, never run, never recycled.",
        "seed": pool["seed"], "rng": pool["rng"], "size": pool["pool_size"], "pilot_size": pool["pilot_size"], "confirmatory_size": pool["confirmatory_size"],
        "selection_rule": pool["rule"], "pool_pop_by_class": pool["population_by_class"], "pool_by_class": pool["pool_by_class"], "pilot_by_class": pool["pilot_by_class"],
        "candidates_sha256": pool["candidates_sha256"], "pool_file_sha256": sha("benchmark/tasks/pool-v2-amended.json"),
        "ranked_tasks": tasks, "substitution": "No outcome-based substitution. A task found non-executable before any run is reported, never silently replaced.",
        "task_manifests": "benchmark/tasks/manifests/<task_id>.json holds start commit, hashed fixtures, clean shared memory snapshot, hashed treatment corpus, brief hash, limits, verifier argv; hashes are in the input manifest.",
        "baseline_waste": "benchmark/data/baseline-waste.json (measured on the original pool before this freeze; Codex-trace coverage is partial and labeled; repetition is not proven avoidability).",
    }
    P["arms"] = {
        "with": "Fleet MCP tools (exact list below) on top of today's baseline: brief, files, CLI, bash agentdb.",
        "without (control)": "Today's baseline only: brief, files, CLI, bash agentdb. No Fleet MCP server.",
        "control_arm_rule": "Control keeps bash agentdb access (honest 'today' baseline). The claim is 'improves on today's workflow', not 'improves on a memory-stripped agent'.",
        "unit": "One fresh `codex exec --ephemeral` agent per task-arm attempt; no agent runs both arms of a task; same brief, same start state.",
        "system_prompt_delta": {"text_appended_to_brief_for_with_arm_only": manifest["treatment_prompt_delta"], "sha256": hashlib.sha256(manifest["treatment_prompt_delta"].encode()).hexdigest(), "applies_to": "all 60 manifests (identical text, checked at freeze)", "prompt": "prompt = brief + (blank line + delta if arm == with)"},
        "order": "Arm order within each task randomized by the frozen seed (Random(seed|arm-order|ref|repeat)); blocks of 4 ranks shuffled by Random(seed|cohort|block|index); pilot before confirmatory; plan in benchmark/data/plan.json.",
        "plan_sha256": plan["plan_sha256"], "plan_file_sha256": sha("benchmark/data/plan.json"),
        "active_run_ids": "R201-R360: pilot 20, confirmatory 100 (50 tasks x 2; N may select a prefix by rank), repeatability 40.",
    }
    P["with_arm_tool_set"] = {"tools": surf["tools"], "resource_templates": surf["resource_templates"],
        "decisions": "Single fixed tool list, not scope-filtered per task. Pure reads are exposed as BOTH tools and resource templates; schema overhead is measured separately (M1b) and never subtracted. Admin endpoints and fleetctl are excluded from the with-arm schema. Enforced by mcp_servers.fleet.enabled_tools in config.json.",
        "config_file_sha256": sha("benchmark/harness/config.v1.json"), "surface_file_sha256": sha("benchmark/harness/treatment-surface.json"), "mcp_source_sha256": SRC_SHA,
        "evaluation_note": "The PRD asks that scope filtering and resources-only reads be evaluated in the spike. This freeze records the single configuration that will run; alternatives were not run as arms (no arm has run) and are not claimed as evaluated by data."}
    P["model_and_runtime"] = {"model_id": cfg["model"], "cli": "codex-cli " + cfg["codex_cli_version"], "reasoning_effort": cfg["reasoning_effort"], "sandbox": cfg["sandbox"],
        "cli_flags": cfg["isolation_args"], "limits": "Per task: wall timeout timeout_s = 1800 s hard bound (limits.wall_s); verifier timeout 60 s (30 s for three tasks); max_attempts 1; no turn or token cap is enforced by the CLI (limits.token_limit says so), tokens are recorded.",
        "network_and_live_mutation": "forbidden inside task worktree (task limits)", "recorded_per_run": "model ID, CLI version, reasoning setting, limits, tool config, exact prompt and its sha256, start-state hashes, price record, cache reset receipt, thread ID.",
        "model_identity_limit": "The model ID is a provider alias; immutable snapshot identity cannot be verified by the harness. Model-controlled claims are therefore disclosed with this limit and withheld (UNPROVEN) if identity cannot be verified.",
        "cohort_stop_rule": "If the provider changes the model behind the pinned ID or it becomes unavailable mid-study: stop the affected cohort, preserve all data, then either retain the pinned snapshot or amend (dated amendment, new tag) and restart the affected paired cohort. Versions are never pooled into one confirmatory claim.",
        "token_capture": "benchmark/verification/token-capture-receipt.json (confirmed on archived rollout evidence for the pinned model).",
        "price": "Cost is computed from tokens and a price record observed at run time (benchmark/prices/README.md); no price is frozen here; a missing price makes cost missing, never zero."}
    P["server"] = {"server_commit": SERVER_COMMIT, "production_version_observed": "https://mcp.ariaxhan.com/version reported commit " + SERVER_COMMIT + " (build 2026-12-15T02:12:19Z, stage shared-core-v1) on 2026-12-15 UTC",
        "source_unchanged_check": "git diff 3911431 HEAD -- src wrangler.toml migrations is empty at freeze, so the repository source equals the deployed commit.",
        "treatment_topology": "Local Cloudflare workerd Worker on the personal host, same source and staging bindings as the deployed server, with a dedicated Wrangler persistence directory (real D1, KV, R2 and Durable Object stores) per run. It is not a remote production reset; local workerd timing does not establish the effect of hosted latency, and any claim is limited to this topology.",
        "reset": "node benchmark/harness/isolated_store.mjs reset RUN; receipts benchmark/verification/issue-58-cold-reset.json and issue-58-task-surface.json.",
        "starting_state_snapshot_per_task": "Per manifest: detached worktree at start_commit, fixtures copied fresh (fixtures_sha256), fresh zero-learning AgentDB export shared by both arms (memory_sha256, AGENTDB_ROOT set, AGENTDB_GLOBAL points to a nonexistent path), treatment corpus imported from hashed committed bytes (treatment_corpus_sha256) containing only the shared brief, never the outcome. Pilot outputs and lessons never enter confirmatory corpus or baseline memory."}
    P["cache_condition"] = "Primary runs are cold: KV, verification and render stores reset in the run namespace, emptiness verified and receipt archived before every with run (nonzero count aborts before launch as a harness fault). Without runs record applicable=false. Within-run reuse allowed and measured. Provider prompt caching is a separate recorded condition balanced by the scheduling policy and included in token accounting. Warm-cache runs, if any, are a separate descriptive factor, never pooled. Each cache hit records its origin run ID and key; unexplained cross-run hits are protocol deviations."
    P["metrics"] = {"definitions_file": "benchmark/metrics.md", "definitions_sha256": sha("benchmark/metrics.md"),
        "summary": "M1 tokens (primary), M1a components, M1b schema overhead (reported separately), M2 model cost, M3 allocated server cost, M4 wall-clock, M5 tool calls, M6 state-check and refetch calls, M7 sleeps, M8 recall adoption, M9 correctness, M10 dead-credential launches, M11 reliability, M12 errors, M13 cache, M14 attempts. Frozen as written in the file at the hash above.",
        "token_normalization": "U = I - R - W; T = U + R + W + O = I + O; reasoning output is a subset of O and never added again. Missing fields or R + W > I make tokens missing, never zero-filled; unresolved accounting blocks analysis.",
        "capture": "Raw `codex exec --json` stream per attempt (events.jsonl), record.json, cache-reset receipt, final.diff; the scorer re-parses raw streams."}
    P["sample_size_rule"] = {"pilot": "10 pilot tasks x 2 arms = 20 runs (R201-R220 block): harness validation and variance only, never pooled with confirmatory.",
        "power": "Paired log ratios d_i. s = SD of pilot d_i; s_upper = s * sqrt((m-1)/chi2_quantile(0.05, m-1)) (one-sided 95% upper limit, normal-theory). Simulate the actual BCa decision rule and the paired t approximation, two-sided alpha 0.05, true ratio 0.80, target 80% power, every integer N 30 to 100, 1,000 synthetic samples per N per distribution, 10,000 resamples per sample, seed 20261123, with t5 and skewed sensitivities. Report power for excluding zero and power for the joint rule separately.",
        "rule": "Confirmatory N = first N with BCa improvement power >= 0.80, floored at 30 and capped at 50. If required N exceeds 50: execute 50, disclose achieved power and required N, label the target-sized-effect claim UNPROVEN. Pilot SD of zero fails planning explicitly. The numeric N and receipt are frozen in a dated post-pilot registration before any confirmatory outcome. No optional stopping or expansion on confirmatory effects. Floor 30 is a design decision, not a statistical guarantee.",
        "code": "benchmark/harness/power.py, stats.py, power-methods.md (hashes in input manifest)",
        "correctness_power": "Separate simulation over discordance rates and true differences at Holm first-step alpha 0.025, target 80%; at N 30-50 the -0.05 margin is preregistered as likely UNPROVEN; the margin is not widened and repetitions are not borrowed."}
    P["analysis_plan"] = {"primary": "Task-pair BCa bootstrap, 95%, 10,000 resamples, seed 20261215 (the frozen task seed), recomputing mu on whole pairs; endpoints transformed monotonically (order reversed for reduction). Degenerate BCa is an analysis failure; the t-interval never substitutes for primary success.",
        "robustness": "Paired t-interval on d_i, reported alongside, never chosen for being favorable.",
        "multiplicity": "H2 (wall-clock, paired t on log ratios, two-sided) and H4 (correctness) form one Holm family at familywise alpha 0.05 (ordered p compared with 0.025 then 0.05). Everything else is exploratory. Primary success alone never establishes correctness or a safe overall improvement.",
        "correctness_test": "Exact unconditional paired-binomial non-inferiority, margin -0.05, tail ordering by with-minus-control success proportion, upper-tail probability maximized over nuisance parameters, inverted for one-sided bounds; two-sided 95% interval from tail alpha 0.025; conservative 97.5% lower bound; numerical rule in power-methods.md (Bernstein bounds, p tolerance 1e-8, coordinate tolerance 1e-6, endpoints outward). Report discordant cell counts.",
        "missing_data": "Assigned tasks stay in the ledger. Aborts, timeouts, credential failures, worker deaths, exhausted retries are outcomes: tokens kept, correctness false. Failed tasks with positive totals stay in the primary plus a failure-stratified sensitivity table. Zero or missing totals are never log-transformed or fabricated: the pair is excluded and listed, and H1 becomes UNPROVEN. Sensitivity bounds cannot repair missing raw evidence. Missing raw artifact = data-loss failure.",
        "repeatability": "Ten confirmatory tasks drawn with Random('20261215|repeat-floor30') from confirmatory ranks 1-30 (so all ten are inside every N from 30 to 50): " + ", ".join(plan["repeat_tasks"]) + ". Two extra cold runs per arm each (40 runs; design minimum total 120 = 20 + 60 + 40). Mixed model on log tokens: fixed arm, order, scheduling block; task random intercept; task-specific random arm effect; residual run variance; task-cluster bootstrap intervals. If singular or nonconvergent: descriptive within-task-arm variances and paired task means with task bootstrap intervals, decomposition labeled UNPROVEN. Repetitions are never counted as independent tasks or pooled into the primary.",
        "zero_event": "Zero of n independent opportunities: one-sided 95% upper bound 1 - 0.05^(1/n); n = 0 uninformative; cluster by task and disclose dependence; zero observed never proves a zero rate.",
        "blinding": "Correctness verdicts are keyed by run ID only; the arm mapping is held separately until scoring completes.",
        "success_thresholds": {"H1": "point reduction >= 20% AND BCa 95% CI excludes 0", "H2": "target 15% reduction, Holm-corrected test passes", "H3": "mean reduction >= 50% (exploratory)", "H4": "lower bound > -0.05 under Holm", "H5": "zero dead-credential launches (exploratory)", "H6": "recall in >= 80% of with sessions (exploratory)", "H7": "zero sleep commands (exploratory)"},
        "scorer": "python3 benchmark/harness/fleetbench.py score --root benchmark/data (and --check). Statuses: MET, NOT MET (null result), UNPROVEN with what would prove it. Nothing rounded up; rounding to three decimals at write time only."}
    P["exclusion_rules"] = {"principle": "Decided before seeing results. Intent-to-treat: assignment preserved including tool non-adoption.",
        "never_excluded": "aborts, timeouts, credential failures, worker deaths, exhausted retries, wrong answers, failed verifications, non-adoption of tools.",
        "harness_faults_permitting_same_task_rerun": "(1) capture process failure before task launch; (2) fixture or memory initialization failing its hash check before agent exposure; (3) cache not cold before a with run. These abort before launch, create no run record, and the replacement runs under the same run ID in a new attempt directory only after the cause is logged. Original and replacement, reason and blinded adjudication are archived. Post-launch faults remain outcomes.",
        "selftest": "Runs stamped selftest are synthetic, excluded from scoring and never counted.",
        "no_replacement": "No outcome-based task substitution. Provider changes follow the cohort-stop rule.",
        "ordering": "A with run is refused unless tag bench-prereg-v1 exists; pilot is included."}
    P["verification_plan"] = {
        "producer": "The lane/agent that executes the benchmark runs and produces benchmark/data and report/scored.json.",
        "verifier_assignment": "A separate verifier session (different agent run, no shared prompt or context with the producer, read-only access to the archived raw data via the archive index hashes) assigned by issue fleet-mcp#37. The producer may not verify its own numbers. This resolves PRD 9.2 question 6 for this study; independence is evidenced by the verifier's own receipt naming its session, inputs and commands.",
        "procedure": "Re-run `fleetbench.py score --root benchmark/data` from archived raw data and compare to reported numbers; independently re-derive a random sample of raw metrics (tokens, assignments, outcomes) without importing the scorer, sample drawn with a seed chosen by the verifier and recorded before drawing; verify every archive index hash, second copy and restore drill (issue #41); confirm chronology: tag bench-prereg-v1 and the remote registration record predate the first with run's recorded start.",
        "tolerance": "Counts (runs, calls, commands, tokens, cells) must match exactly. Derived statistics: the deterministic scorer rerun must reproduce report/scored.json byte for byte at its three-decimal write precision; an independent re-derivation must agree within 1e-3 absolute on log ratios and 0.1 percentage point on percent changes, within 1e-6 on exact bounds (the stated bound coordinate tolerance), and BCa endpoints must match to three decimals under the frozen seed. Any exceedance is a mismatch.",
        "correctness_scoring": "Programmatic verifiers only (verifier_argv in each manifest, each with a passing independent oracle receipt). No LLM judge is used, so no judge agreement floor applies. If a judged component were ever added it requires a dated amendment with rubric, model and agreement floor before any run.",
        "verdict": "CERTIFIED or NOT CERTIFIED receipt (benchmark/verification/receipt.md). A mismatch or unresolvable provenance blocks publication; the result is NOT CERTIFIED, never quietly published. No result is claimed from a run whose raw data is missing.",
        "unproven_rule": "A result that cannot be proven is reported UNPROVEN with what would prove it. Null and adverse results are reported as results. Every headline number carries its CI and N.",
        "archive": "benchmark/data/DATA_INDEX.md, index.jsonl (hash-chained), expected-runs.jsonl (360 rows; R001-R200 retired by disposition), run-dispositions.json, run-id-mapping.json, RETENTION.md."}
    P["fault_injection"] = "Before experiments, exercise expired, missing, unknown and mid-run-expiring synthetic credentials in isolated personal-project fixtures (suite benchmark/suites/faults.suite.ts; receipts under faults/); expected deny or stop behavior, actual launches and eligible opportunities recorded per condition."
    P["registration"] = {"tag": "bench-prereg-v1", "tag_message_contains": "sha256 of benchmark/preregistration.md and benchmark/preregistration.json, commit SHA",
        "remote_record": "Annotated tag pushed to origin (ariaxhan/fleet-mcp) plus an RFC 3161 trusted timestamp token over the SHA-256 digests, stored in benchmark/verification/ . A local tag and self-recorded hash prove identity, not chronology; the remote records provide chronology.",
        "amendments": "Dated amendment entries appended under a new tag (bench-prereg-v2 ...); the original stays; affected results flagged with the amendment quoted."}
    P["amendment_history"] = [
        "Pool: original v1 pool (seed 20261212) found to have only a conditional upper bound of 49 safe executable tasks (< 60); Amendment C (dated 2026-12-15, tasks #59/#60/#61, blind review, seed 20261215) redrew the 60-task pool from the reviewed safe set before any arm ran. All v1 artifacts remain in the repo."]
    P["input_manifest"] = {"readiness_receipt": "benchmark/verification/issue-58-readiness.json", "readiness_status": ready["status"], "task_count": ready["task_count"], "executable_task_count": ready["executable_task_count"],
        "source_head_at_readiness": ready["source_head"], "files": len(inputs), "manifest_sha256": inputs_sha, "file_sha256": inputs}
    P["limitations"] = ["Single model (Codex gpt-6.1-sol, low reasoning, CLI 0.163.0); results generalize to Codex on these task families only.",
        "Local workerd treatment topology, not hosted latency.", "Model identity is an alias; no immutable snapshot check.", "Baseline waste measured from partial Codex traces on the original pool.",
        "N 30-50 likely cannot prove the correctness non-inferiority margin of -0.05 and may not prove a 20% reduction.", "No pilot variance exists at freeze; N is computed post-pilot under this registered rule."]
    return P


def render_md(P):
    L = ["# Preregistration bench-prereg-v1", "",
         "Frozen " + P["frozen_date_utc"] + " (UTC). Scope: " + P["scope"], "", "**" + P["status_note"] + "**", "",
         "This file and `preregistration.json` carry the same content (one generator: `benchmark/harness/build_prereg.py`). SHA-256 values for both files are in the tag message of `bench-prereg-v1` and the remote registration record.", ""]
    L += ["## 1. Hypotheses, estimands and thresholds", ""]
    for h in P["hypotheses"]:
        L.append(f"- **{h['id']} ({h['tier']})**: {h['text']}" + (f" Estimand: {h['estimand']}" if 'estimand' in h else "") + f" Success: {h['success']}")
    t = P["task_pool"]
    L += ["", "## 2. Task pool, selection rule and seed", "", f"- Frame: {t['frame']}", f"- History: {t['history']}", f"- Seed: {t['seed']} ({t['rng']}). Pool {t['size']} = {t['pilot_size']} pilot + {t['confirmatory_size']} confirmatory. Pool file sha256 {t['pool_file_sha256']}; candidates sha256 {t['candidates_sha256']}.",
          f"- By class: pool {t['pool_by_class']}; pilot {t['pilot_by_class']}.", f"- Substitution: {t['substitution']}", f"- Manifests: {t['task_manifests']}", f"- Baseline waste: {t['baseline_waste']}", "", "Selection rule (verbatim):", "", "```text", t["selection_rule"].rstrip(), "```", "", "Ranked pool (draw_key is the rank key; brief hash pins each brief):", "",
          "| role | rank | ref | class | brief sha256 |", "|---|---|---|---|---|"]
    for x in t["ranked_tasks"]:
        L.append(f"| {x['role']} | {x['rank']} | {x['ref']} | {x['waste_class']} | {x['brief_sha256'][:16]}... |")
    a = P["arms"]
    L += ["", "## 3. Arms, control-arm rule, system-prompt delta, schedule", "", f"- With: {a['with']}", f"- Without (control): {a['without (control)']}", f"- Control-arm rule: {a['control_arm_rule']}", f"- Unit: {a['unit']}",
          f"- System-prompt delta (with arm only, appended after the brief): `{a['system_prompt_delta']['text_appended_to_brief_for_with_arm_only']}` sha256 {a['system_prompt_delta']['sha256']}; {a['system_prompt_delta']['applies_to']}.", f"- Order and scheduling: {a['order']}", f"- Plan: sha256 {a['plan_sha256']}; file sha256 {a['plan_file_sha256']}; run IDs {a['active_run_ids']}"]
    w = P["with_arm_tool_set"]
    L += ["", "## 4. With-arm tool set", "", "Tools (" + str(len(w["tools"])) + "): " + ", ".join(w["tools"]), "", "Resource templates: " + ", ".join(w["resource_templates"]), "", w["decisions"], "",
          f"config.json sha256 {w['config_file_sha256']}; treatment-surface.json sha256 {w['surface_file_sha256']}; MCP source sha256 {w['mcp_source_sha256']}.", "", w["evaluation_note"]]
    m = P["model_and_runtime"]
    L += ["", "## 5. Model, CLI, limits", "", f"- Exact model ID: `{m['model_id']}`; CLI: `{m['cli']}`; reasoning effort: `{m['reasoning_effort']}`; sandbox: {m['sandbox']}; flags: {m['cli_flags']}", f"- Limits: {m['limits']}", f"- Network and live mutation: {m['network_and_live_mutation']}", f"- Recorded per run: {m['recorded_per_run']}", f"- Identity limit: {m['model_identity_limit']}", f"- Cohort-stop rule: {m['cohort_stop_rule']}", f"- Token capture: {m['token_capture']}", f"- Price: {m['price']}"]
    s = P["server"]
    L += ["", "## 6. Server commit, topology, starting state, cache", "", f"- Server commit: `{s['server_commit']}`. {s['production_version_observed']}. {s['source_unchanged_check']}", f"- Topology: {s['treatment_topology']}", f"- Reset: {s['reset']}", f"- Starting state per task: {s['starting_state_snapshot_per_task']}", f"- Cache condition per run: {P['cache_condition']}"]
    mt = P["metrics"]
    L += ["", "## 7. Metrics and capture", "", f"- Definitions: `{mt['definitions_file']}` sha256 {mt['definitions_sha256']}. {mt['summary']}", f"- Token normalization: {mt['token_normalization']}", f"- Capture: {mt['capture']}"]
    ss = P["sample_size_rule"]
    L += ["", "## 8. Sample-size rule", "", f"- Pilot: {ss['pilot']}", f"- Power: {ss['power']}", f"- Rule: {ss['rule']}", f"- Code: {ss['code']}", f"- Correctness power: {ss['correctness_power']}"]
    ap = P["analysis_plan"]
    L += ["", "## 9. Analysis plan", ""] + [f"- **{k}**: {ap[k]}" for k in ("primary", "robustness", "multiplicity", "correctness_test", "missing_data", "repeatability", "zero_event", "blinding", "scorer")]
    L += ["- **success thresholds**: " + "; ".join(f"{k}: {v}" for k, v in ap["success_thresholds"].items())]
    ex = P["exclusion_rules"]
    L += ["", "## 10. Exclusion rules", ""] + [f"- **{k}**: {v}" for k, v in ex.items()]
    L += ["", "## 11. Repeatability substudy", "", ap["repeatability"], "", "## 12. Fault injection", "", P["fault_injection"]]
    v = P["verification_plan"]
    L += ["", "## 13. Verification plan and tolerance", ""] + [f"- **{k}**: {x}" for k, x in v.items()]
    r = P["registration"]
    L += ["", "## 14. Registration, freeze and amendments", "", f"- Tag: `{r['tag']}`; tag message contains: {r['tag_message_contains']}.", f"- Remote record: {r['remote_record']}", f"- Amendments: {r['amendments']}", "", "Amendment history before freeze:", ""] + ["- " + x for x in P["amendment_history"]]
    im = P["input_manifest"]
    L += ["", "## 15. Frozen input manifest", "", f"{im['files']} files, manifest sha256 {im['manifest_sha256']} (sha256 of the sorted JSON path-to-hash map in `preregistration.json` under `input_manifest.file_sha256`; source: `{im['readiness_receipt']}`, status {im['readiness_status']}, {im['executable_task_count']} of {im['task_count']} tasks executable, source head {im['source_head_at_readiness']}).", "", "## 16. Limitations", ""] + ["- " + x for x in P["limitations"]]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    P = build()
    j = json.dumps(P, indent=2, sort_keys=True) + "\n"
    md = render_md(P)
    jp, mp = ROOT / "benchmark/preregistration.json", ROOT / "benchmark/preregistration.md"
    if "--check" in sys.argv:
        assert jp.read_text() == j and mp.read_text() == md, "preregistration files differ from generator"
        print("ok")
    else:
        jp.write_text(j); mp.write_text(md)
        print(hashlib.sha256(jp.read_bytes()).hexdigest(), hashlib.sha256(mp.read_bytes()).hexdigest())
