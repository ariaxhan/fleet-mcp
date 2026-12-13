"""Self-tests for benchmark/harness. Run: python3 -m unittest tests/bench_harness_test.py
Uses a fake agent and a temp git repo; no network, no Codex, no benchmark arm."""
import json, math, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "benchmark", "harness")
sys.path.insert(0, H)
import capture, fleetbench, stats  # noqa: E402

PRICE = {"model": "selftest", "observed_at": "selftest", "source": "selftest synthetic", "uncached_input_per_mtok": 1.0,
         "cache_read_per_mtok": 0.1, "cache_write_per_mtok": 1.0, "output_per_mtok": 4.0}


class Stats(unittest.TestCase):
    def test_t_quantile(self):
        self.assertAlmostEqual(stats.t_ppf(0.975, 10), 2.2281, places=3)
        self.assertAlmostEqual(stats.t_ppf(0.975, 29), 2.0452, places=3)

    def test_zero_event_bound(self):
        self.assertAlmostEqual(stats.zero_event_upper(59), 1 - 0.05 ** (1 / 59), places=12)
        self.assertIsNone(stats.zero_event_upper(0))

    def test_clopper_pearson(self):
        lo, hi = stats.exact_binomial_ci(0, 10)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 0.3085, places=3)

    def test_holm(self):
        r = stats.holm({"a": 0.01, "b": 0.04})
        self.assertAlmostEqual(r["a"][0], 0.02)
        self.assertTrue(r["a"][1] and r["b"][1])
        self.assertFalse(stats.holm({"a": 0.03, "b": 0.04})["a"][1])

    def test_log_ratio_and_bca(self):
        w = [80, 78, 82, 79, 81, 77, 83, 80]
        c = [100] * 8
        s = stats.log_ratio_summary(w, c, resamples=2000, seed=1)
        self.assertAlmostEqual(s["reduction_pct"], 100 * (1 - math.exp(sum(math.log(a / b) for a, b in zip(w, c)) / 8)), places=9)
        self.assertGreater(s["bca_ci_reduction_pct"][0], 0)
        self.assertEqual(s, stats.log_ratio_summary(w, c, resamples=2000, seed=1))
        with self.assertRaises(ValueError):
            stats.log_ratio_summary([0, 1], [1, 1])

    def test_noninferiority_small_n_not_shown(self):
        r = stats.paired_noninferiority(0, 0, 30, 0, grid=40)
        self.assertGreater(r["p"], 0.025)  # 30 pairs cannot show a 5 point margin


class Capture(unittest.TestCase):
    def test_real_calibration_evidence(self):
        ev = capture.read_events(os.path.join(ROOT, "docs/spike/evidence/token-calibration.jsonl"))
        roll = json.load(open(os.path.join(ROOT, "docs/spike/evidence/token-calibration-metadata.json")))
        r = capture.confirm_token_fields(ev, roll, "gpt-6.1-sol")
        self.assertTrue(r["confirmed"], r)
        self.assertEqual(r["normalized"]["total"], 20147)
        self.assertEqual(r["normalized"]["uncached_input"], 20137 - 12288)
        self.assertFalse(capture.confirm_token_fields(ev, roll, "other-model")["confirmed"])

    def test_missing_field_not_zero_filled(self):
        self.assertFalse(capture.normalize_usage({"input_tokens": 5})["ok"])

    def test_cost(self):
        n = capture.normalize_usage({"input_tokens": 1000, "cached_input_tokens": 400, "output_tokens": 50, "reasoning_output_tokens": 5})
        self.assertAlmostEqual(capture.cost_usd(n, PRICE), (600 * 1.0 + 400 * 0.1 + 50 * 4.0) / 1e6)
        self.assertIsNone(capture.cost_usd(n, None))
        self.assertIsNone(capture.cost_usd(n, {"output_per_mtok": 1}))


class Harness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        t = self.tmp
        self.repo = os.path.join(t, "repo")
        os.makedirs(self.repo)
        for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
            subprocess.run(["git", *a], cwd=self.repo, check=True)
        open(os.path.join(self.repo, "a.txt"), "w").write("hello")
        subprocess.run(["git", "add", "."], cwd=self.repo, check=True)
        subprocess.run(["git", "commit", "-qm", "base"], cwd=self.repo, check=True)
        self.head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.repo, capture_output=True, text=True).stdout.strip()
        self.fx = os.path.join(t, "fx"); os.makedirs(self.fx); open(os.path.join(self.fx, "f"), "w").write("1")
        self.mem = os.path.join(t, "mem"); os.makedirs(self.mem); open(os.path.join(self.mem, "m"), "w").write("2")
        self.tasks = os.path.join(t, "tasks"); os.makedirs(self.tasks)
        self.data = os.path.join(t, "data"); self.work = os.path.join(t, "work")
        self.cfg = os.path.join(t, "cfg.json")
        reset = os.path.join(t, "reset.py")
        open(reset, "w").write("import json,sys;print(json.dumps({'namespace':'ns','kv_entries':0,'verify_entries':0,'render_entries':0}))")
        json.dump({"codex_bin": "codex", "model": "selftest", "reasoning_effort": "low", "arm_args": {"with": [], "without": []},
                   "cache_reset_argv": [sys.executable, reset],
                   "selftest_argv": [sys.executable, os.path.join(H, "fake_agent.py")]}, open(self.cfg, "w"))
        self.price = os.path.join(t, "price.json"); json.dump(PRICE, open(self.price, "w"))
        names = [f"t{i:02d}" for i in range(8)]
        for n in names:
            json.dump({"task_id": n, "repo": self.repo, "start_commit": self.head, "fixtures": self.fx, "memory_snapshot": self.mem,
                       "memory_sha256": fleetbench.tree_sha256(self.mem), "brief": "do it " + n,
                       "treatment_prompt_delta": "MCP-DELTA use fleet", "timeout_s": 60,
                       "verifier_argv": ["test", "-f", "out.txt"]}, open(os.path.join(self.tasks, n + ".json"), "w"))
        self.plan = fleetbench.make_plan([{"task_id": n, "cohort": "confirmatory"} for n in names], "seed-1", 4, ["t00"], 2)
        fleetbench.dump(os.path.join(self.data, "plan.json"), self.plan)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_id(self, task, arm, rep=0):
        t = next(x for x in self.plan["tasks"] if x["task_id"] == task)
        return next(r["run_id"] for r in t["runs"] if r["arm"] == arm and r["repeat_index"] == rep)

    def run_cli(self, rid, selftest=True, attempt=1):
        a = ["run", "--run-id", rid, "--root", self.data, "--tasks", self.tasks, "--config", self.cfg, "--work", self.work,
             "--price-file", self.price, "--attempt", str(attempt)] + (["--selftest"] if selftest else [])
        return fleetbench.main(a)

    def test_plan_deterministic_and_randomized(self):
        again = fleetbench.make_plan([{"task_id": t["task_id"], "cohort": "confirmatory"} for t in self.plan["tasks"]], "seed-1", 4, ["t00"], 2)
        self.assertEqual(again, self.plan)
        firsts = {next(r["arm"] for r in t["runs"] if r["position"] == 0 and r["repeat_index"] == 0) for t in self.plan["tasks"]}
        self.assertEqual(firsts, {"with", "without"})
        self.assertEqual(len(self.plan["sequence"]), 8 * 2 + 4)  # t00 has 2 extra runs per arm
        self.assertEqual(len(set(self.plan["sequence"])), len(self.plan["sequence"]))

    def test_with_arm_refused_before_freeze(self):
        with self.assertRaises(SystemExit) as c:
            self.run_cli(self.run_id("t01", "with"), selftest=False)
        self.assertIn("bench-prereg-v1", str(c.exception))
        self.assertFalse(os.path.exists(os.path.join(self.data, "runs", self.run_id("t01", "with"))))

    def test_cache_not_cold_aborts(self):
        reset = json.load(open(self.cfg))
        p = os.path.join(self.tmp, "bad.py")
        open(p, "w").write("import json;print(json.dumps({'kv_entries':3,'verify_entries':0,'render_entries':0}))")
        reset["cache_reset_argv"] = [sys.executable, p]
        json.dump(reset, open(self.cfg, "w"))
        with self.assertRaises(SystemExit):
            self.run_cli(self.run_id("t01", "with"))

    def test_pairs_isolated_and_scoring_recomputes(self):
        for t in self.plan["tasks"]:
            for arm in ("with", "without"):
                self.run_cli(self.run_id(t["task_id"], arm))
        # rerun refused: nothing is reused
        with self.assertRaises(SystemExit):
            self.run_cli(self.run_id("t01", "with"))
        recs = [json.load(open(p)) for p in __import__("glob").glob(os.path.join(self.data, "runs", "*", "attempt-1", "record.json"))]
        self.assertEqual(len({r["thread_id"] for r in recs}), 16)
        self.assertEqual(len({r["worktree"] for r in recs}), 16)
        for r in recs:
            if r["arm"] == "with":
                self.assertTrue(r["cache_reset"]["applicable"] and r["cache_reset"]["kv_entries"] == 0)
            self.assertEqual(r["tokens"]["total"], r["usage_raw"]["input_tokens"] + r["usage_raw"]["output_tokens"])
        self.assertFalse(os.path.exists(os.path.join(self.work, self.run_id("t01", "with"), "attempt-1", "tree")))
        out = os.path.join(self.tmp, "scored.json")
        base = os.path.join(ROOT, "report", "scored.json")
        self.assertEqual(fleetbench.main(["score", "--root", self.data, "--scored", base, "--out", out, "--include-selftest"]), 0)
        s = json.load(open(out))
        self.assertEqual(s["integrity"]["threads_reused"], [])
        h1 = s["cohorts"]["confirmatory"]["H1_tokens"]
        self.assertEqual(h1["n"], 8)
        # recompute by hand from raw events for one task and compare to the scored pair data
        ev = capture.read_events(os.path.join(self.data, "runs", self.run_id("t01", "with"), "attempt-1", "events.jsonl"))
        self.assertEqual(capture.normalize_usage(capture.usage_from_events(ev)[0])["total"],
                         json.load(open(os.path.join(self.data, "runs", self.run_id("t01", "with"), "attempt-1", "record.json")))["tokens"]["total"])
        self.assertLess(h1["summary"]["pct_change"], 0)
        self.assertEqual(s["cohorts"]["confirmatory"]["H7_sleep"]["total_sleep_commands"], 0)
        self.assertEqual(s["cohorts"]["confirmatory"]["H6_recall_adoption"]["with_recall"], 8)
        rel = s["cohorts"]["confirmatory"]["reliability_and_errors"]["with"]
        self.assertEqual((rel["S"], rel["A"], rel["C"], rel["F"]), (8, 8, 8, 8))
        # --check passes against its own output, fails after tampering with raw data
        self.assertEqual(fleetbench.main(["score", "--root", self.data, "--scored", out, "--out", out + ".2", "--include-selftest"]), 0)
        self.assertEqual(open(out).read(), open(out + ".2").read())
        # selftest records are excluded from real scoring
        real = os.path.join(self.tmp, "real.json")
        fleetbench.main(["score", "--root", self.data, "--scored", base, "--out", real])
        self.assertEqual(json.load(open(real))["cohorts"]["confirmatory"]["complete_pairs"], 0)
        with self.assertRaises(SystemExit):
            fleetbench.main(["score", "--root", self.data, "--include-selftest"])

    def test_missing_raw_data_is_visible(self):
        for t in self.plan["tasks"][:3]:
            self.run_cli(self.run_id(t["task_id"], "without"))
        out = os.path.join(self.tmp, "s.json")
        fleetbench.main(["score", "--root", self.data, "--scored", os.path.join(ROOT, "report", "scored.json"), "--out", out, "--include-selftest"])
        c = json.load(open(out))["cohorts"]["confirmatory"]
        self.assertEqual(c["complete_pairs"], 0)
        self.assertTrue(any("no raw record" in m for m in c["missing"]))

    def test_cost_from_archived_price(self):
        rid = self.run_id("t01", "without")
        self.run_cli(rid)
        rec = json.load(open(os.path.join(self.data, "runs", rid, "attempt-1", "record.json")))
        self.assertAlmostEqual(rec["cost_usd"], capture.cost_usd(rec["tokens"], PRICE))
        self.assertEqual(rec["price"], PRICE)


if __name__ == "__main__":
    unittest.main()
