# Amendment bench-prereg-v2

Dated 2026-12-15 (UTC). Amends `bench-prereg-v1`. Scope: Personal-project corpus only. No TBS data, repos, issues, or TBS MCP server content is read, ingested, quoted or served.

**This amendment changes the execution harness and records a deviation before any remaining outcome exists. It changes no hypothesis, estimand, task pool, seed, model, threshold or analysis rule. No arm ran after R203 attempt-2 and none ran to produce this amendment (the isolation proof uses configuration listing, prompt rendering, and one tool-free control canary that is not a task).**

This file and `amendment-v2.json` carry the same content (one generator: `benchmark/harness/build_amendment.py`).

## 1. Original registration (unchanged)

- Tag `bench-prereg-v1` at commit `de040a1938d1040a07aa15f66ce880d89375721f`; preregistration.md sha256 e94da546db17ac771187e41160060e0916986db5a05c713034e9a7aa81418869; preregistration.json sha256 cf27bf088635d5a0905ecff674cd84ac2603e4a2626a63ef2b1ea9783856a5c0.
- benchmark/preregistration.md and .json are not modified by this amendment; build_prereg.py --check still reproduces them (it reads the preserved v1 config at benchmark/harness/config.v1.json).

## 2. Preserved pilot outcome: R203 attempt-2

- Status: postlaunch pilot outcome, retained, not replaced, not silently excluded. Arm with, cohort pilot, source head `c4e2fe8217b9b020f816028a221e5a4da85bd5c1`.
- Command: `python3.12 benchmark/harness/fleetbench.py run --run-id R203 --attempt 2 --repo "$PWD" --work "$PWD/benchmark/work"`
- Original metrics (from record.json, unmodified): {"end": "2026-12-15T05:05:18.393989+00:00", "exit_code": 0, "start": "2026-12-15T05:04:51.930130+00:00", "thread_id": "01a27816-d54e-7ba3-bdc2-218c6af7cfc0", "timed_out": false, "tokens": {"cache_read": 115732, "cache_write": 0, "ok": true, "output": 658, "raw_input": 133644, "raw_output": 658, "reasoning_output": 11, "total": 134302, "uncached_input": 17912}, "tool_calls": {"by_class": {"other": 3, "read": 3, "state_check": 1}, "by_type": {"command": 6}, "failed": 2, "mcp_server_calls": 0, "refetch": 0, "total": 6}, "turn_completed_events": 1, "verifier_correct": true, "wall_s": 26.463821790996008}
- Raw evidence: benchmark/data/runs/R203/attempt-2/ (events.jsonl, stderr.log, record.json, final.diff, tool-events.jsonl, receipts) and benchmark/data/verdicts/R203-a2.json; sha256 in section hashes. Per the task record, raw events and stderr are also in an encrypted append-only archive on the Studio host; that is not independently confirmed by this amendment.
- Attempt-1: R203 attempt-1 failed before agent launch (Wrangler absent, cause recorded in benchmark/verification/pilot/R203-prelaunch.json); an independent review permitted attempt-2 under the v1 harness-fault rule. That is distinct from the postlaunch deviation below.
- Deviations:
  - Unrelated Canva MCP startup attempted an upstream connection and failed with invalid_token (stderr.log) despite --ignore-user-config. This proves an attempted connection only, not successful access or tool use; mcp_server_calls in the record is 0. Effective schema overhead is unverified.
  - Server stdout and stderr were discarded (DEVNULL) at server start. This is data loss and is recorded as such; no empty or reconstructed server log is substituted.
  - A host skill read alone does not establish contamination; none is claimed.
- Independent adjudication: pilot_review session (independent of the producer) reviewed the frozen protocol and the actual run: a postlaunch retry is not allowed; host skill read alone does not establish contamination; no demonstrated untracked-file loss in this run. Recorded in benchmark/verification/pilot/R203-deviation.json.

## 3. Deviation handling (registered before remaining outcomes)

- **registered_before**: any remaining pilot or confirmatory outcome; no outcome beyond R203 attempt-2 exists at registration.
- **R203**: R203 attempt-2 stays in the pilot ledger as observed (original tokens, wall time, verdict). It is flagged harness_version=v1-pre-amendment, capture=incomplete(server logs), isolation=unverified(unrelated MCP startup attempted). It is never re-run, replaced, or deleted. The v1 rule that permits a same-task rerun applies only to faults before agent launch and does not apply to it.
- **pilot_use**: The pilot is variance and harness validation only (never pooled with confirmatory). The power-rule SD is computed twice, once over all pilot pairs including the R203 pair and once excluding it; this amendment adds one rule: the larger of the two SDs is the one fed to the v1 sample-size rule (conservative, chosen before any further pilot outcome). Both values and the choice are reported. The R203 pair's without arm runs under the amended harness, so that pair is mixed-harness and is labeled as such.
- **confirmatory**: Confirmatory and repeatability runs execute only under this amendment's harness. None can include R203. If the pilot shows the unrelated-startup problem persists after repair, the prelaunch gate aborts before launch (a harness fault under the v1 rule), the cause is fixed under a further dated amendment, and no outcome is used to choose the fix.
- **future_deviations**: Any later capture loss, unrelated MCP connection attempt in an agent stderr, or surface mismatch is recorded in the run's terminal record and in a deviation record before analysis. The run stays in intent-to-treat data. A sensitivity analysis excluding flagged runs is reported next to the primary, and the primary is not replaced by it. Successful unrelated tool use (any non-fleet MCP tool call in events) is reported as contamination of that run, never silently dropped.
- **no_diagnostic_arms**: No replacement or diagnostic arm is run to investigate R203.

## 4. Effective isolation and tool surface

- CLI codex-cli 0.163.0, model `gpt-6.1-sol`, reasoning `low`.
- Pinned isolation args: `--ignore-user-config --disable apps --disable plugins --disable remote_plugin --disable memories --disable hooks --disable browser_use --disable browser_use_external --disable computer_use --disable in_app_browser --disable multi_agent --disable skill_search --disable skill_mcp_dependency_install --disable recommended_plugins --disable goals --enable skip_host_skill_discovery -c skills.include_instructions=false -c suppress_unstable_features_warning=true`
- Private CODEX_HOME: Each attempt gets a private CODEX_HOME (mode 0700) containing only a copy of the model-provider credential (auth.json, mode 0600), created before launch and deleted after the terminal record is written (also on exception or SIGTERM). If the CLI rotated the credential inside the copy and the host original is unchanged since the copy, the rotated credential is written back atomically so the host login is not invalidated. No host config.toml, plugin, marketplace, skill list, hook, memory or global AGENTS.md is loaded or advertised to the agent. Model-provider transport remains necessary and allowed.
- Disabled discovery: features apps, plugins, remote_plugin, memories, hooks, browser_use, browser_use_external, computer_use, in_app_browser, multi_agent, skill_search, skill_mcp_dependency_install, recommended_plugins and goals are disabled; skills.include_instructions=false removes the host skill list from the prompt; skip_host_skill_discovery is enabled.
- Host skill policy: Common to both arms: no host skill list is advertised and no plugin or app connector is loaded. The brief and task repository AGENTS.md (inside the detached worktree) are the only instruction sources, identical across arms. Host skills remain readable on disk as ordinary files under the unchanged filesystem sandbox; a read alone is not treated as contamination.
- Prelaunch gate: Before agent launch the harness runs `codex mcp list --json` with the exact private home, isolation args and arm args, writes surface-prelaunch.json, and aborts the run if: control lists any MCP server; treatment lists anything but exactly one enabled streamable HTTP server named fleet on 127.0.0.1 or localhost; or the enabled_tools override differs from benchmark/harness/treatment-surface.json (42 tools).
- Treatment surface: one local server `fleet`; tools (42): exemplar_get_doc, doc_what_changed, exemplar_get, exemplar_list, exemplar_what_changed, exemplar_list_docs, ref_publish, brief_create, brief_revise, brief_record_run, brief_get, brief_list, brief_get_run, issue_get, issue_list, issue_what_changed, issue_comment, pr_get, pr_list, recall_query, recall_learn, recall_quarantine, recall_store_health, fleet_get_flight, fleet_list_flights, fleet_what_changed_since, fleet_get_job, fleet_list_jobs, fleet_preflight, fleet_wait_for, handoff_start_attempt, handoff_save_checkpoint, handoff_cancel_attempt, handoff_finish_attempt, handoff_resume, handoff_get_run_history, handoff_list_sessions, verify_check, verify_get, verify_list_checks, verify_deploy_status, verify_live_check. surface file sha256 ed5164fdc14b596186018b36638141a8823088b6063cf4b788d461e293d86897.
- Control surface: No MCP server and no Fleet tool, resource or URL.
- Prelaunch proof: `benchmark/verification/pilot/amendment-v2-surface-proof.json` sha256 aae9acf9bec1279c84caae6051b100f391075d807c8dc9d024597ba57bf5a784; generator `python3.12 benchmark/harness/surface_proof.py --canary --out <file>`.
- Proof result: {"canary_exit_code": 0, "canary_peer_attribution_by_dns": {"104.18.32.47:443": ["chatgpt.com"]}, "canary_remote_peers": ["104.18.32.47:443"], "canary_stderr_mcp_or_plugin_lines": [], "control_mcp_servers": [], "prompt_input_control": {"bytes": 10373, "exit_code": 0, "has_global_agents_md": false, "has_multi_agent": true, "has_plugin_advert": false, "has_skills_block": false}, "prompt_input_treatment": {"bytes": 10373, "exit_code": 0, "has_global_agents_md": false, "has_multi_agent": true, "has_plugin_advert": false, "has_skills_block": false}, "treatment_enabled_tools": 42, "treatment_mcp_server_names": ["fleet"]}
- Proof limits: `codex mcp list` enumerates configured MCP servers but cannot enumerate app connectors or plugin-provided servers; those are covered only by the disabled features, the control-configuration canary below and the per-run stderr scan (stderr_unrelated_startup_lines in every record.json, recorded not filtered). The multi_agent prompt text cannot be pinned off in CLI 0.163.0 and is identical in both arms. No old-pin contrast canary is claimed; the v1 evidence is R203 stderr.log itself. The canary is one tool-free model call in an empty directory under the control configuration; the treatment differs only by the added local fleet server, which the listing proves. Peers were sampled with lsof every 250 ms and attributed by DNS resolution at check time, so a short-lived connection could be missed and attribution is by IP, not by TLS name. The proof shows no unrelated MCP startup error and only model-provider (chatgpt.com) peers; it does not prove the absence of every possible connection. Every attempt's stderr is scanned and recorded going forward.

## 5. Capture repair

- **server_logs**: Isolated Worker stdout and stderr are written to server-stdout.log and server-stderr.log in the attempt directory and hashed in the record.
- **outcome_artifacts**: Before worktree removal: status.porcelain, final.diff (git diff HEAD --binary after intent-to-add of every untracked non-ignored file, so tracked and untracked changes are both in the patch), untracked/ (byte copies, per-file cap 10000000 bytes), untracked-manifest.json (path, size, sha256, copied flag; a file over the cap is listed with its hash and an explicit loss note) and the ignored-path list (ignored files are listed by path, not copied; unreadable files and nested repositories are copied or listed with an explicit loss note).
- **verifier**: Complete verifier stdout and stderr files (verifier-stdout.log, verifier-stderr.log) with hashes and byte counts; the verifier runs in its own process group, killed on timeout, with a watcher kills the group and reports status error if stdout or stderr exceeds verifier_output_cap_bytes; a timeout or an exception becomes status timeout or error with correct=false and partial output kept; the verdict file is written in every case. A verifier exception (status error) is a harness fault: ready_for_scoring is false and the run is reported, never silently dropped.
- **terminal_record**: record.json (schema fleet-mcp/run/v2, terminal=true) is written in a finally block after agent, capture or verifier failure, with terminal_stage, error, surface receipt, capture receipt and verifier status; the try block spans worktree creation onward, so a failure before agent launch (cache reset, Worker readiness, corpus import) also leaves a terminal record with terminal_stage prelaunch. The worktree is removed and the private CODEX_HOME deleted only after capture and the record. The scorer skips prelaunch-aborted terminal records (a harness fault before agent exposure under the v1 exclusion rule); the record stays on disk.
- **tests**: tests/bench_capture_regression_test.py (isolated, credential free, fake codex binaries, temp git repos): surface gate pass and fail cases, untracked capture, oversize loss recording, server log capture, full verifier output, verifier timeout, verifier exception, terminal record after verifier failure, tag guard.
- **order_rule**: A non-selftest with run is refused unless both bench-prereg-v1 and bench-prereg-v2 tags exist; the effective enabled_tools list is proven only as the exact CLI override (mcp list does not emit tools), with a fail-closed gate.

## 6. Cohort handling

- **pilot**: 20 runs R201-R220 under the v1 plan; R203 attempt-2 (v1 harness) retained; the other 19 runs execute under the amended harness.
- **confirmatory_and_repeatability**: Unchanged schedule (plan.json sha256 below); all under the amended harness; N is still frozen post-pilot under the v1 rule with the SD choice stated in deviation_handling_rule.pilot_use.
- **harness_version_field**: Every record carries its schema (fleet-mcp/run/v1 for R203 attempt-2, fleet-mcp/run/v2 afterwards). The run command refuses a non-selftest with arm unless both tags exist (the without arm is not tag-gated and is reviewed by the independent verifier), so no with-arm confirmatory record can be v1; R203 is the only v1 record and is a pilot record.

## 7. Independent review

- `benchmark/verification/amendment-v2-review.md` sha256 d150fa53029d9e7b9ee79e21ffe2d6f6c1a870065faa62ce303d4794f201de6c. A reviewer with no shared context with the producer reviewed the diff and tests before this freeze; blocker findings were fixed or refuted in the file.

## 8. Frozen hashes (sha256)

- `benchmark/data/plan.json`: 97d3bb46a0b439563a0f00ce586f9dec4e9c47497515e711c644252bd3b4d70c
- `benchmark/data/runs/R203/attempt-2/cache-reset-receipt.json`: a31357292c7e7b964f83318d116642e305fa365a50ebbb2228bd4551e9f21661
- `benchmark/data/runs/R203/attempt-2/events.jsonl`: 689eb742827c9921c8568735df96ff68aaa022104a15cea379e282fe12ddeec0
- `benchmark/data/runs/R203/attempt-2/final.diff`: fd1410a5bbe1dc8db524c90c5cfe41bef48780a984896bb7a9048063dcc89342
- `benchmark/data/runs/R203/attempt-2/record.json`: eff02199448d307e48c100168fccbbdff971f80c09a3289bb7abda0a5c5d2970
- `benchmark/data/runs/R203/attempt-2/stderr.log`: cd9f62632216ead899f4aa6184f7847019b4dcef03b13652468e20b69f253521
- `benchmark/data/runs/R203/attempt-2/tool-events.jsonl`: b41ae6d4a65698d13bbaf52ddddf008b15c6e20b4466191853015b5a4e35cce6
- `benchmark/data/runs/R203/attempt-2/treatment-corpus-receipt.json`: 18f219c2220b78c715b6c28d5feb165e10055c568cc8c1ddb0a19e1c0ab77a05
- `benchmark/data/verdicts/R203-a2.json`: 0ae4ceb6a9bdb4c2da40c17f6bc9e5208e4372b639531b0d418ead3b8eee3ee4
- `benchmark/harness/build_prereg.py`: cba9fc8f66f6ec3ba772719524f30baff6249148e06a0a348e3d813acc6c551b
- `benchmark/harness/capture.py`: f1048d896d9c06cab1a83843e8c6281e623d5d20f6279e73cd9cb54f4571cffe
- `benchmark/harness/config.json`: ca427d104e2ccce342c32cac2aca020e4efb5c4a749e155f73e3d24a6e2ad013
- `benchmark/harness/config.v1.json`: b855d0161a48bd43366fb655998f0ccecaab08bab6f6ab6b5f58a40bb12fb51b
- `benchmark/harness/fleetbench.py`: 1a989988a18abf0bb461fedfbbc6a32e0b447096252ebfdd9c8592a11c70f9b0
- `benchmark/harness/isolated_store.mjs`: 8908e5302e54d79b3e4fa5a2c14c30253070423a2f96afb27cac4002bb7a02fd
- `benchmark/harness/outcome.py`: 7fe1e7b57c75b80d3008f3fbbb89f33198f43ce1a859343ab7f339402e422f03
- `benchmark/harness/seed_corpus.mjs`: ada8af4586458ce9a2c0a0580e1ecb63e56d4dd4db2441ba323af78cb87b509f
- `benchmark/harness/surface_proof.py`: f9f9680b67191ed6261a99ec3e732796239b0ebeb502b8b2cc2dfc1620110f86
- `benchmark/harness/treatment-surface.json`: ed5164fdc14b596186018b36638141a8823088b6063cf4b788d461e293d86897
- `benchmark/preregistration.json`: cf27bf088635d5a0905ecff674cd84ac2603e4a2626a63ef2b1ea9783856a5c0
- `benchmark/preregistration.md`: e94da546db17ac771187e41160060e0916986db5a05c713034e9a7aa81418869
- `benchmark/verification/amendment-v2-review.md`: d150fa53029d9e7b9ee79e21ffe2d6f6c1a870065faa62ce303d4794f201de6c
- `benchmark/verification/pilot/R203-deviation.json`: 3096961fb84868f1c135608667051b70db93430c5d4a6016c1cd1ef595d1a765
- `benchmark/verification/pilot/R203-prelaunch.json`: b1a77e544f1378742c687551a6bb67c111932b2458c129623484148ebd2f0a67
- `benchmark/verification/pilot/amendment-v2-surface-proof.json`: aae9acf9bec1279c84caae6051b100f391075d807c8dc9d024597ba57bf5a784
- `tests/bench_capture_regression_test.py`: 71ed39fec48e179b6327579d81ebe94619493dd56bb177d902dc0a0072f29f21
- `tests/bench_harness_test.py`: 01f9595f670b3c57bbd80134df9e91a75545ddce440a46b5699edee2f22c26df

## 9. Registration

- Tag `bench-prereg-v2`; tag message contains: sha256 of benchmark/amendment-v2.md and benchmark/amendment-v2.json, commit SHA.
- RFC 3161 timestamp token over the SHA-256 of the message file (tag name, commit, md hash, json hash), stored under benchmark/verification/registration/. The annotated tag is created locally at the freeze commit; its push to origin is performed by the trusted landing step and recorded in the README there.
- Verify: `openssl ts -verify -data bench-prereg-v2.msg.txt -in bench-prereg-v2.tsr -CAfile freetsa-cacert.pem -untrusted freetsa-tsa.crt (OpenSSL 3 or newer)`
