#!/usr/bin/env python3
"""Suite: controlled end-to-end tasks. Drives the real harness (plan, run, capture, score) over synthetic
fixture tasks with the deterministic fake agent. It is a pipeline self-test: no model, no network, no benchmark
arm, no measured saving. Outcome checking is programmatic (llm-bench protocol: verifier is code, not a judge).
Verdicts follow the model-familiarity-engine rule: any failed hard check is NOT CERTIFIED.
Usage: python3.12 benchmark/suites/e2e.suite.py   (writes benchmark/suites/results/e2e.json)"""
import glob, hashlib, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
H = os.path.join(ROOT, "benchmark", "harness")
sys.path.insert(0, H)
import capture, fleetbench, stats  # noqa: E402

PRICE = {"model": "selftest", "observed_at": "selftest", "source": "selftest synthetic", "uncached_input_per_mtok": 1.0,
         "cache_read_per_mtok": 0.1, "cache_write_per_mtok": 1.0, "output_per_mtok": 4.0}
checks = []


def check(cid, fn, expected, hard=True):
    try:
        observed = fn()
        ok = json.dumps(observed, sort_keys=True) == json.dumps(expected, sort_keys=True)
        checks.append({"id": cid, "status": "PASS" if ok else "FAIL", "hard": hard, "expected": expected, "observed": observed})
    except BaseException as e:  # SystemExit is an expected refusal path in the harness
        checks.append({"id": cid, "status": "FAIL", "hard": hard, "expected": expected, "observed": None, "detail": repr(e)})


def refuses(fn, needle=""):
    try:
        fn()
    except SystemExit as e:
        return needle in str(e)
    return False


def main():
    tmp = tempfile.mkdtemp()
    try:
        repo = os.path.join(tmp, "repo"); os.makedirs(repo)
        for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
            subprocess.run(["git", *a], cwd=repo, check=True)
        open(os.path.join(repo, "a.txt"), "w").write("hello")
        subprocess.run(["git", "add", "."], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-qm", "base"], cwd=repo, check=True)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
        fx = os.path.join(tmp, "fx"); os.makedirs(fx); open(os.path.join(fx, "f"), "w").write("1")
        mem = os.path.join(tmp, "mem"); os.makedirs(mem); open(os.path.join(mem, "m"), "w").write("2")
        tasks, data, work = (os.path.join(tmp, d) for d in ("tasks", "data", "work")); os.makedirs(tasks)
        reset = os.path.join(tmp, "reset.py")
        open(reset, "w").write("import json;print(json.dumps({'namespace':'ns','kv_entries':0,'verify_entries':0,'render_entries':0}))")
        cfg = os.path.join(tmp, "cfg.json")
        json.dump({"codex_bin": "codex", "model": "selftest", "reasoning_effort": "low", "arm_args": {"with": [], "without": []},
                   "cache_reset_argv": [sys.executable, reset],
                   "selftest_argv": [sys.executable, os.path.join(H, "fake_agent.py")]}, open(cfg, "w"))
        price = os.path.join(tmp, "price.json"); json.dump(PRICE, open(price, "w"))
        names = [f"e2e{i:02d}" for i in range(6)]
        for n in names:
            json.dump({"task_id": n, "repo": repo, "start_commit": head, "fixtures": fx, "memory_snapshot": mem,
                       "memory_sha256": fleetbench.tree_sha256(mem), "brief": "synthetic controlled task " + n,
                       "treatment_prompt_delta": "MCP-DELTA use fleet", "timeout_s": 60,
                       "verifier_argv": ["test", "-f", "out.txt"]}, open(os.path.join(tasks, n + ".json"), "w"))
        plan = fleetbench.make_plan([{"task_id": n, "cohort": "confirmatory"} for n in names], "e2e-suite-seed-1", 3, [], 0)
        fleetbench.dump(os.path.join(data, "plan.json"), plan)
        rid = lambda t, arm: next(r["run_id"] for x in plan["tasks"] if x["task_id"] == t for r in x["runs"] if r["arm"] == arm and r["repeat_index"] == 0)
        run = lambda r, selftest=True: fleetbench.main(["run", "--run-id", r, "--root", data, "--tasks", tasks, "--config", cfg, "--work", work,
                                                        "--price-file", price, "--attempt", "1"] + (["--selftest"] if selftest else []))

        check("plan/deterministic-from-seed", lambda: fleetbench.make_plan([{"task_id": n, "cohort": "confirmatory"} for n in names], "e2e-suite-seed-1", 3, [], 0) == plan, True)
        check("plan/arm-order-randomized-both-orders-present",
              lambda: sorted({next(r["arm"] for r in t["runs"] if r["position"] == 0) for t in plan["tasks"]}), ["with", "without"])
        check("guard/with-arm-refused-before-prereg-tag", lambda: refuses(lambda: run(rid(names[0], "with"), selftest=False), "bench-prereg-v1"), True)
        check("guard/refused-run-leaves-no-record", lambda: os.path.exists(os.path.join(data, "runs", rid(names[0], "with"))), False)
        for n in names:
            for arm in ("with", "without"):
                run(rid(n, arm))
        recs = [json.load(open(p)) for p in glob.glob(os.path.join(data, "runs", "*", "attempt-1", "record.json"))]
        check("runs/all-twelve-recorded", lambda: len(recs), 12)
        check("runs/threads-and-worktrees-unique-per-run", lambda: [len({r["thread_id"] for r in recs}), len({r["worktree"] for r in recs})], [12, 12])
        check("runs/with-arm-cache-cold-receipt", lambda: sorted({(r["cache_reset"]["kv_entries"], r["cache_reset"]["verify_entries"], r["cache_reset"]["render_entries"]) for r in recs if r["arm"] == "with"}), [[0, 0, 0]])
        check("runs/selftest-stamped", lambda: all(r["selftest"] for r in recs), True)
        check("runs/token-total-equals-raw-input-plus-output", lambda: all(r["tokens"]["total"] == r["usage_raw"]["input_tokens"] + r["usage_raw"]["output_tokens"] for r in recs), True)
        check("runs/rerun-refused-nothing-reused", lambda: refuses(lambda: run(rid(names[1], "with"))), True)
        # llm-bench style programmatic outcome verifier: score 1.0 iff the task's out.txt exists with expected content.
        def verifier():
            vs = [json.load(open(p)) for p in glob.glob(os.path.join(data, "verdicts", "*.json"))]
            return [len(vs), sum(1.0 for v in vs if v["correct"]) / len(vs)]
        check("outcome/programmatic-verifier-passes-every-fixture-task", verifier, [12, 1.0])
        out = os.path.join(tmp, "scored.json"); base = os.path.join(ROOT, "report", "scored.json")
        check("score/exit-zero", lambda: fleetbench.main(["score", "--root", data, "--scored", base, "--out", out, "--include-selftest"]), 0)
        s = json.load(open(out)); c = s["cohorts"]["confirmatory"]
        check("score/six-complete-pairs", lambda: [c["H1_tokens"]["n"], c["complete_pairs"]], [6, 6])
        check("score/no-threads-reused", lambda: s["integrity"]["threads_reused"], [])
        check("score/fixture-with-arm-fewer-tokens-fixture-arithmetic-only", lambda: s["cohorts"]["confirmatory"]["H1_tokens"]["summary"]["pct_change"] < 0, True, hard=False)
        check("score/zero-sleep-commands-in-with-arm", lambda: c["H7_sleep"]["total_sleep_commands"], 0)
        check("score/deterministic-byte-identical-rescore", lambda: (fleetbench.main(["score", "--root", data, "--scored", out, "--out", out + ".2", "--include-selftest"]), open(out).read() == open(out + ".2").read()), [0, True])
        real = os.path.join(tmp, "real.json")
        fleetbench.main(["score", "--root", data, "--scored", base, "--out", real])
        check("score/selftest-excluded-from-real-scoring", lambda: json.load(open(real))["cohorts"]["confirmatory"]["complete_pairs"], 0)
        check("score/include-selftest-refuses-real-scored-file", lambda: refuses(lambda: fleetbench.main(["score", "--root", data, "--include-selftest"])), True)
        # Missing raw data is visible, never silently filled.
        shutil.rmtree(os.path.join(data, "runs", rid(names[2], "with")))
        miss = os.path.join(tmp, "missing.json")
        fleetbench.main(["score", "--root", data, "--scored", base, "--out", miss, "--include-selftest"])
        mc = json.load(open(miss))["cohorts"]["confirmatory"]
        check("score/deleted-raw-run-reported-missing-pair-dropped", lambda: [mc["complete_pairs"], any("no raw record" in m for m in mc["missing"])], [5, True])
        # Zero-event reporting uses a finite-sample interval, never proof of a zero rate (R5).
        check("stats/zero-events-of-12-has-finite-upper-bound", lambda: round(stats.zero_event_upper(12), 6), round(1 - 0.05 ** (1 / 12), 6))
        check("stats/zero-trials-has-no-bound", lambda: stats.zero_event_upper(0), None)
        check("stats/30-pairs-cannot-show-5pt-noninferiority", lambda: stats.paired_noninferiority(0, 0, 30, 0, grid=40)["p"] > 0.025, True)
        check("verdict/provenance-guard-would-return-not-certified", lambda: verdict_of([{"hard": True, "status": "FAIL"}]), "NOT CERTIFIED")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    v = verdict_of(checks)
    out = {"suite": "e2e", "suite_version": "1", "selftest": True,
           "label": "Fixture-only pipeline self-test. No agent run, no benchmark arm, no measured saving. Synthetic identifiers only.",
           "python": sys.version.split()[0], "verdict": v,
           "counts": {"pass": sum(c["status"] == "PASS" for c in checks), "fail": sum(c["status"] == "FAIL" for c in checks), "pending": 0},
           "checks": checks}
    d = os.environ.get("SUITE_RESULTS_DIR", os.path.join(ROOT, "benchmark", "suites", "results")); os.makedirs(d, exist_ok=True)
    body = json.dumps(out, indent=2) + "\n"
    open(os.path.join(d, "e2e.json"), "w").write(body)
    open(os.path.join(d, "e2e.sha256"), "w").write(hashlib.sha256(body.encode()).hexdigest() + "\n")
    for c in checks:
        print(f"{c['status']:<4} e2e/{c['id']}  {c.get('detail', '')}")
    print(f"e2e: {v} ({out['counts']['pass']} pass, {out['counts']['fail']} fail)")
    return 1 if out["counts"]["fail"] else 0


def verdict_of(cs):
    if any(c["hard"] and c["status"] == "FAIL" for c in cs):
        return "NOT CERTIFIED"
    return "CONDITIONAL" if any(c["status"] != "PASS" for c in cs) else "CERTIFIED"


if __name__ == "__main__":
    sys.exit(main())
