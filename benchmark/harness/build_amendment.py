#!/usr/bin/env python3.12
"""Build benchmark/amendment-v2.json and .md (bench-prereg-v2, fleet-mcp#62) from one structure.

`python3.12 benchmark/harness/build_amendment.py` writes; `--check` verifies the committed files match.
The amendment never edits preregistration.md/.json (bench-prereg-v1 stays byte for byte). It records the
postlaunch pilot outcome R203 attempt-2, the discarded server logs as data loss, the repaired isolation and capture
implementation with hashes, and the handling rules that bind every remaining outcome. No agent arm runs here.
"""
import hashlib, json, pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
DATE = "2026-12-15"
V1_COMMIT = "de040a1938d1040a07aa15f66ce880d89375721f"
V1_MD = "e94da546db17ac771187e41160060e0916986db5a05c713034e9a7aa81418869"
V1_JSON = "cf27bf088635d5a0905ecff674cd84ac2603e4a2626a63ef2b1ea9783856a5c0"
R203_SOURCE = "c4e2fe8217b9b020f816028a221e5a4da85bd5c1"
HASHED = [
    "benchmark/harness/config.json", "benchmark/harness/config.v1.json", "benchmark/harness/treatment-surface.json",
    "benchmark/harness/fleetbench.py", "benchmark/harness/outcome.py", "benchmark/harness/surface_proof.py", "benchmark/harness/capture.py",
    "benchmark/harness/isolated_store.mjs", "benchmark/harness/seed_corpus.mjs", "benchmark/harness/build_prereg.py",
    "tests/bench_capture_regression_test.py", "tests/bench_harness_test.py",
    "benchmark/verification/pilot/amendment-v2-surface-proof.json", "benchmark/verification/pilot/R203-deviation.json", "benchmark/verification/pilot/R203-prelaunch.json",
    "benchmark/verification/amendment-v2-review.md",
    "benchmark/data/runs/R203/attempt-2/record.json", "benchmark/data/runs/R203/attempt-2/events.jsonl", "benchmark/data/runs/R203/attempt-2/stderr.log",
    "benchmark/data/runs/R203/attempt-2/final.diff", "benchmark/data/runs/R203/attempt-2/tool-events.jsonl", "benchmark/data/runs/R203/attempt-2/cache-reset-receipt.json",
    "benchmark/data/runs/R203/attempt-2/treatment-corpus-receipt.json", "benchmark/data/verdicts/R203-a2.json",
    "benchmark/preregistration.md", "benchmark/preregistration.json", "benchmark/data/plan.json",
]


def sha(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()


def build():
    cfg = json.loads((ROOT / "benchmark/harness/config.json").read_text())
    surf = json.loads((ROOT / "benchmark/harness/treatment-surface.json").read_text())
    rec = json.loads((ROOT / "benchmark/data/runs/R203/attempt-2/record.json").read_text())
    verdict = json.loads((ROOT / "benchmark/data/verdicts/R203-a2.json").read_text())
    proof = json.loads((ROOT / "benchmark/verification/pilot/amendment-v2-surface-proof.json").read_text())
    canary = proof["arms"]["without"]["canary_isolated"]
    A = {"schema": "fleet-mcp.amendment/v1", "tag": "bench-prereg-v2", "date_utc": DATE, "amends": "bench-prereg-v1",
         "scope": "Personal-project corpus only. No TBS data, repos, issues, or TBS MCP server content is read, ingested, quoted or served.",
         "status_note": "This amendment changes the execution harness and records a deviation before any remaining outcome exists. It changes no hypothesis, estimand, task pool, seed, model, threshold or analysis rule. No arm ran after R203 attempt-2 and none ran to produce this amendment (the isolation proof uses configuration listing, prompt rendering, and one tool-free control canary that is not a task)."}
    A["original_registration"] = {"tag": "bench-prereg-v1", "commit": V1_COMMIT, "preregistration_md_sha256": V1_MD, "preregistration_json_sha256": V1_JSON,
        "unchanged": "benchmark/preregistration.md and .json are not modified by this amendment; build_prereg.py --check still reproduces them (it reads the preserved v1 config at benchmark/harness/config.v1.json)."}
    A["preserved_pilot_outcome"] = {
        "run_id": "R203", "attempt": 2, "cohort": "pilot", "arm": "with", "status": "postlaunch pilot outcome, retained, not replaced, not silently excluded",
        "source_head": R203_SOURCE, "command": 'python3.12 benchmark/harness/fleetbench.py run --run-id R203 --attempt 2 --repo "$PWD" --work "$PWD/benchmark/work"',
        "original_metrics": {"tokens": rec["tokens"], "wall_s": rec["wall_s"], "exit_code": rec["exit_code"], "timed_out": rec["timed_out"], "tool_calls": rec["tool_calls"],
                             "turn_completed_events": rec["turn_completed_events"], "verifier_correct": verdict["correct"], "thread_id": rec["thread_id"], "start": rec["start"], "end": rec["end"]},
        "raw_evidence": "benchmark/data/runs/R203/attempt-2/ (events.jsonl, stderr.log, record.json, final.diff, tool-events.jsonl, receipts) and benchmark/data/verdicts/R203-a2.json; sha256 in section hashes. Per the task record, raw events and stderr are also in an encrypted append-only archive on the Studio host; that is not independently confirmed by this amendment.",
        "attempt_1": "R203 attempt-1 failed before agent launch (Wrangler absent, cause recorded in benchmark/verification/pilot/R203-prelaunch.json); an independent review permitted attempt-2 under the v1 harness-fault rule. That is distinct from the postlaunch deviation below.",
        "deviations": ["Unrelated Canva MCP startup attempted an upstream connection and failed with invalid_token (stderr.log) despite --ignore-user-config. This proves an attempted connection only, not successful access or tool use; mcp_server_calls in the record is 0. Effective schema overhead is unverified.",
                       "Server stdout and stderr were discarded (DEVNULL) at server start. This is data loss and is recorded as such; no empty or reconstructed server log is substituted.",
                       "A host skill read alone does not establish contamination; none is claimed."],
        "independent_adjudication": "pilot_review session (independent of the producer) reviewed the frozen protocol and the actual run: a postlaunch retry is not allowed; host skill read alone does not establish contamination; no demonstrated untracked-file loss in this run. Recorded in benchmark/verification/pilot/R203-deviation.json."}
    A["deviation_handling_rule"] = {
        "registered_before": "any remaining pilot or confirmatory outcome; no outcome beyond R203 attempt-2 exists at registration.",
        "R203": "R203 attempt-2 stays in the pilot ledger as observed (original tokens, wall time, verdict). It is flagged harness_version=v1-pre-amendment, capture=incomplete(server logs), isolation=unverified(unrelated MCP startup attempted). It is never re-run, replaced, or deleted. The v1 rule that permits a same-task rerun applies only to faults before agent launch and does not apply to it.",
        "pilot_use": "The pilot is variance and harness validation only (never pooled with confirmatory). The power-rule SD is computed twice, once over all pilot pairs including the R203 pair and once excluding it; this amendment adds one rule: the larger of the two SDs is the one fed to the v1 sample-size rule (conservative, chosen before any further pilot outcome). Both values and the choice are reported. The R203 pair's without arm runs under the amended harness, so that pair is mixed-harness and is labeled as such.",
        "confirmatory": "Confirmatory and repeatability runs execute only under this amendment's harness. None can include R203. If the pilot shows the unrelated-startup problem persists after repair, the prelaunch gate aborts before launch (a harness fault under the v1 rule), the cause is fixed under a further dated amendment, and no outcome is used to choose the fix.",
        "future_deviations": "Any later capture loss, unrelated MCP connection attempt in an agent stderr, or surface mismatch is recorded in the run's terminal record and in a deviation record before analysis. The run stays in intent-to-treat data. A sensitivity analysis excluding flagged runs is reported next to the primary, and the primary is not replaced by it. Successful unrelated tool use (any non-fleet MCP tool call in events) is reported as contamination of that run, never silently dropped.",
        "no_diagnostic_arms": "No replacement or diagnostic arm is run to investigate R203."}
    A["effective_isolation"] = {
        "codex_cli": "codex-cli " + cfg["codex_cli_version"], "model": cfg["model"], "reasoning_effort": cfg["reasoning_effort"],
        "pinned_isolation_args": cfg["isolation_args"],
        "private_codex_home": "Each attempt gets a private CODEX_HOME (mode 0700) containing only a copy of the model-provider credential (auth.json, mode 0600), created before launch and deleted after the terminal record is written (also on exception or SIGTERM). If the CLI rotated the credential inside the copy and the host original is unchanged since the copy, the rotated credential is written back atomically so the host login is not invalidated. No host config.toml, plugin, marketplace, skill list, hook, memory or global AGENTS.md is loaded or advertised to the agent. Model-provider transport remains necessary and allowed.",
        "disabled_discovery": "features apps, plugins, remote_plugin, memories, hooks, browser_use, browser_use_external, computer_use, in_app_browser, multi_agent, skill_search, skill_mcp_dependency_install, recommended_plugins and goals are disabled; skills.include_instructions=false removes the host skill list from the prompt; skip_host_skill_discovery is enabled.",
        "host_skill_policy": "Common to both arms: no host skill list is advertised and no plugin or app connector is loaded. The brief and task repository AGENTS.md (inside the detached worktree) are the only instruction sources, identical across arms. Host skills remain readable on disk as ordinary files under the unchanged filesystem sandbox; a read alone is not treated as contamination.",
        "prelaunch_gate": "Before agent launch the harness runs `codex mcp list --json` with the exact private home, isolation args and arm args, writes surface-prelaunch.json, and aborts the run if: control lists any MCP server; treatment lists anything but exactly one enabled streamable HTTP server named fleet on 127.0.0.1 or localhost; or the enabled_tools override differs from benchmark/harness/treatment-surface.json (" + str(len(surf["tools"])) + " tools).",
        "treatment_surface": {"servers": ["fleet (local workerd Worker on loopback, per-run stores)"], "tools": surf["tools"], "surface_file_sha256": sha("benchmark/harness/treatment-surface.json")},
        "control_surface": "No MCP server and no Fleet tool, resource or URL.",
        "prelaunch_proof": {"file": "benchmark/verification/pilot/amendment-v2-surface-proof.json", "sha256": sha("benchmark/verification/pilot/amendment-v2-surface-proof.json"),
                            "generator": "python3.12 benchmark/harness/surface_proof.py --canary --out <file>",
                            "result": {"control_mcp_servers": proof["arms"]["without"]["mcp_list"]["servers"], "treatment_mcp_server_names": [s["name"] for s in proof["arms"]["with"]["mcp_list"]["servers"]],
                                       "treatment_enabled_tools": proof["arms"]["with"]["mcp_list"]["enabled_tools_count"],
                                       "prompt_input_control": proof["arms"]["without"]["prompt_input"], "prompt_input_treatment": proof["arms"]["with"]["prompt_input"],
                                       "canary_exit_code": canary["exit_code"], "canary_stderr_mcp_or_plugin_lines": canary["stderr_mcp_or_plugin_lines"], "canary_remote_peers": canary["remote_peers"],
                                       "canary_peer_attribution_by_dns": canary["peer_attribution_by_dns_at_check_time"]},
                            "limits": "`codex mcp list` enumerates configured MCP servers but cannot enumerate app connectors or plugin-provided servers; those are covered only by the disabled features, the control-configuration canary below and the per-run stderr scan (stderr_unrelated_startup_lines in every record.json, recorded not filtered). The multi_agent prompt text cannot be pinned off in CLI 0.163.0 and is identical in both arms. No old-pin contrast canary is claimed; the v1 evidence is R203 stderr.log itself. The canary is one tool-free model call in an empty directory under the control configuration; the treatment differs only by the added local fleet server, which the listing proves. Peers were sampled with lsof every 250 ms and attributed by DNS resolution at check time, so a short-lived connection could be missed and attribution is by IP, not by TLS name. The proof shows no unrelated MCP startup error and only model-provider (chatgpt.com) peers; it does not prove the absence of every possible connection. Every attempt's stderr is scanned and recorded going forward."}}
    A["capture_repair"] = {
        "server_logs": "Isolated Worker stdout and stderr are written to server-stdout.log and server-stderr.log in the attempt directory and hashed in the record.",
        "outcome_artifacts": "Before worktree removal: status.porcelain, final.diff (git diff HEAD --binary after intent-to-add of every untracked non-ignored file, so tracked and untracked changes are both in the patch), untracked/ (byte copies, per-file cap " + str(cfg["untracked_file_cap_bytes"]) + " bytes), untracked-manifest.json (path, size, sha256, copied flag; a file over the cap is listed with its hash and an explicit loss note) and the ignored-path list (ignored files are listed by path, not copied; unreadable files and nested repositories are copied or listed with an explicit loss note).",
        "verifier": "Complete verifier stdout and stderr files (verifier-stdout.log, verifier-stderr.log) with hashes and byte counts; the verifier runs in its own process group, killed on timeout, with a watcher kills the group and reports status error if stdout or stderr exceeds verifier_output_cap_bytes; a timeout or an exception becomes status timeout or error with correct=false and partial output kept; the verdict file is written in every case. A verifier exception (status error) is a harness fault: ready_for_scoring is false and the run is reported, never silently dropped.",
        "terminal_record": "record.json (schema fleet-mcp/run/v2, terminal=true) is written in a finally block after agent, capture or verifier failure, with terminal_stage, error, surface receipt, capture receipt and verifier status; the try block spans worktree creation onward, so a failure before agent launch (cache reset, Worker readiness, corpus import) also leaves a terminal record with terminal_stage prelaunch. The worktree is removed and the private CODEX_HOME deleted only after capture and the record. The scorer skips prelaunch-aborted terminal records (a harness fault before agent exposure under the v1 exclusion rule); the record stays on disk.",
        "tests": "tests/bench_capture_regression_test.py (isolated, credential free, fake codex binaries, temp git repos): surface gate pass and fail cases, untracked capture, oversize loss recording, server log capture, full verifier output, verifier timeout, verifier exception, terminal record after verifier failure, tag guard.",
        "order_rule": "A non-selftest with run is refused unless both bench-prereg-v1 and bench-prereg-v2 tags exist; the effective enabled_tools list is proven only as the exact CLI override (mcp list does not emit tools), with a fail-closed gate."}
    A["cohort_handling"] = {"pilot": "20 runs R201-R220 under the v1 plan; R203 attempt-2 (v1 harness) retained; the other 19 runs execute under the amended harness.",
        "confirmatory_and_repeatability": "Unchanged schedule (plan.json sha256 below); all under the amended harness; N is still frozen post-pilot under the v1 rule with the SD choice stated in deviation_handling_rule.pilot_use.",
        "harness_version_field": "Every record carries its schema (fleet-mcp/run/v1 for R203 attempt-2, fleet-mcp/run/v2 afterwards). The run command refuses a non-selftest with arm unless both tags exist (the without arm is not tag-gated and is reviewed by the independent verifier), so no with-arm confirmatory record can be v1; R203 is the only v1 record and is a pilot record."}
    A["independent_review"] = {"file": "benchmark/verification/amendment-v2-review.md", "sha256": sha("benchmark/verification/amendment-v2-review.md"),
        "requirement": "A reviewer with no shared context with the producer reviewed the diff and tests before this freeze; blocker findings were fixed or refuted in the file."}
    A["hashes"] = {p: sha(p) for p in HASHED if p != "benchmark/harness/build_amendment.py"}  # the generator cannot hash itself stably alongside its output; it is covered by the commit
    A["registration"] = {"tag": "bench-prereg-v2", "tag_message_contains": "sha256 of benchmark/amendment-v2.md and benchmark/amendment-v2.json, commit SHA",
        "remote_record": "RFC 3161 timestamp token over the SHA-256 of the message file (tag name, commit, md hash, json hash), stored under benchmark/verification/registration/. The annotated tag is created locally at the freeze commit; its push to origin is performed by the trusted landing step and recorded in the README there.",
        "verify": "openssl ts -verify -data bench-prereg-v2.msg.txt -in bench-prereg-v2.tsr -CAfile freetsa-cacert.pem -untrusted freetsa-tsa.crt (OpenSSL 3 or newer)"}
    return A


def render_md(A):
    o = A["original_registration"]; p = A["preserved_pilot_outcome"]; d = A["deviation_handling_rule"]; e = A["effective_isolation"]; c = A["capture_repair"]
    L = ["# Amendment bench-prereg-v2", "", f"Dated {A['date_utc']} (UTC). Amends `{A['amends']}`. Scope: {A['scope']}", "", "**" + A["status_note"] + "**", "",
         "This file and `amendment-v2.json` carry the same content (one generator: `benchmark/harness/build_amendment.py`).", "",
         "## 1. Original registration (unchanged)", "", f"- Tag `{o['tag']}` at commit `{o['commit']}`; preregistration.md sha256 {o['preregistration_md_sha256']}; preregistration.json sha256 {o['preregistration_json_sha256']}.", f"- {o['unchanged']}", "",
         "## 2. Preserved pilot outcome: R203 attempt-2", "", f"- Status: {p['status']}. Arm {p['arm']}, cohort {p['cohort']}, source head `{p['source_head']}`.", f"- Command: `{p['command']}`",
         "- Original metrics (from record.json, unmodified): " + json.dumps(p["original_metrics"], sort_keys=True), f"- Raw evidence: {p['raw_evidence']}", f"- Attempt-1: {p['attempt_1']}", "- Deviations:"]
    L += [f"  - {x}" for x in p["deviations"]] + [f"- Independent adjudication: {p['independent_adjudication']}", "", "## 3. Deviation handling (registered before remaining outcomes)", ""]
    L += [f"- **{k}**: {v}" for k, v in d.items()]
    L += ["", "## 4. Effective isolation and tool surface", "", f"- CLI {e['codex_cli']}, model `{e['model']}`, reasoning `{e['reasoning_effort']}`.", "- Pinned isolation args: `" + " ".join(e["pinned_isolation_args"]) + "`",
          f"- Private CODEX_HOME: {e['private_codex_home']}", f"- Disabled discovery: {e['disabled_discovery']}", f"- Host skill policy: {e['host_skill_policy']}", f"- Prelaunch gate: {e['prelaunch_gate']}",
          f"- Treatment surface: one local server `fleet`; tools ({len(e['treatment_surface']['tools'])}): " + ", ".join(e["treatment_surface"]["tools"]) + f". surface file sha256 {e['treatment_surface']['surface_file_sha256']}.", f"- Control surface: {e['control_surface']}",
          f"- Prelaunch proof: `{e['prelaunch_proof']['file']}` sha256 {e['prelaunch_proof']['sha256']}; generator `{e['prelaunch_proof']['generator']}`.", "- Proof result: " + json.dumps(e["prelaunch_proof"]["result"], sort_keys=True), f"- Proof limits: {e['prelaunch_proof']['limits']}",
          "", "## 5. Capture repair", ""] + [f"- **{k}**: {v}" for k, v in c.items()]
    L += ["", "## 6. Cohort handling", ""] + [f"- **{k}**: {v}" for k, v in A["cohort_handling"].items()]
    L += ["", "## 7. Independent review", "", f"- `{A['independent_review']['file']}` sha256 {A['independent_review']['sha256']}. {A['independent_review']['requirement']}", "", "## 8. Frozen hashes (sha256)", ""] + [f"- `{k}`: {v}" for k, v in sorted(A["hashes"].items())]
    r = A["registration"]
    L += ["", "## 9. Registration", "", f"- Tag `{r['tag']}`; tag message contains: {r['tag_message_contains']}.", f"- {r['remote_record']}", f"- Verify: `{r['verify']}`"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    A = build()
    j = json.dumps(A, indent=2, sort_keys=True) + "\n"
    md = render_md(A)
    jp, mp = ROOT / "benchmark/amendment-v2.json", ROOT / "benchmark/amendment-v2.md"
    if "--check" in sys.argv:
        assert jp.read_text() == j and mp.read_text() == md, "amendment files differ from generator"
        print("ok")
    else:
        jp.write_text(j); mp.write_text(md)
        print(hashlib.sha256(jp.read_bytes()).hexdigest(), hashlib.sha256(mp.read_bytes()).hexdigest())
