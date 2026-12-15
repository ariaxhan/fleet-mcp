"""score.summarize_run must retain fleetbench's minimal terminal fallback record as explicit data loss. No network, no credentials."""
import json, math, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "benchmark", "harness"))
import score  # noqa: E402

REC = {"schema": "fleet-mcp/run/v2", "terminal": True, "terminal_stage": "capture", "error": None,
       "run_id": "R999", "attempt": 1, "arm": "without", "ready_for_scoring": False,
       "record_construction_error": "synthetic final record error"}


class Unscorable(unittest.TestCase):
    def test_summarize_retains_identity_and_failure_without_measurements(self):
        before = json.dumps(REC, sort_keys=True)
        s = score.summarize_run("R999", [(dict(REC), None)])
        self.assertTrue(s["unscorable"])
        self.assertEqual((s["run_id"], s["arm"], s["attempts"]), ("R999", "without", 1))
        for k in ("tokens", "wall_s", "cost_usd", "calls", "timed_out"):
            self.assertIsNone(s[k])
        d = s["data_loss"][0]
        self.assertEqual(d["record_construction_error"], "synthetic final record error")
        self.assertEqual(d["terminal_stage"], "capture")
        self.assertIn("wall_s", d["missing_metrics"])
        self.assertIn("tokens", d["missing_metrics"])
        self.assertEqual(before, json.dumps(REC, sort_keys=True))
        self.assertEqual(score.unscorable_runs({"R999": s}), ["R999"])

    def test_pilot_log_ratios_fail_clearly(self):
        bad = score.summarize_run("R999", [(dict(REC), None)])
        good = {"run_id": "R998", "unscorable": False, "tokens": {"total": 100}}
        rows = [{"task_id": "T1", "with": good, "without": bad}]
        with self.assertRaises(score.UnscorableRunsError) as cm:
            score.pilot_log_ratios(rows)
        self.assertIn("T1", str(cm.exception))
        ok = [{"task_id": "T1", "with": good, "without": {"tokens": {"total": 200}}}]
        self.assertAlmostEqual(score.pilot_log_ratios(ok)[0], math.log(0.5))


if __name__ == "__main__":
    unittest.main()
