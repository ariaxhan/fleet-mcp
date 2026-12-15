"""Sensitivity for H1 (total tokens, 50 confirmatory pairs): uses the terminal successful attempt's tokens for every run.
Differs from the frozen scorer only for 3 pairs whose earlier attempts were operator-interrupted before any outcome
(R222 a2, R230 a1, R232 a1) or failed prelaunch. Labeled sensitivity, not the primary. Run: python3.12 -I this_file <repo root>."""
import glob, json, math, sys, os
root = sys.argv[1]
sys.path.insert(0, os.path.join(root, "benchmark", "harness"))
import stats
plan = json.load(open(os.path.join(root, "benchmark/data/plan.json")))
def tot(rid):
    best = None
    for f in sorted(glob.glob(os.path.join(root, f"benchmark/data/runs/{rid}/attempt-*/record.json"))):
        r = json.load(open(f))
        if r.get("ready_for_scoring") and r.get("tokens", {}) and r["tokens"].get("total"):
            best = r["tokens"]["total"]
    return best
w, c, ids = [], [], []
for t in plan["tasks"]:
    if t["cohort"] != "confirmatory":
        continue
    by = {r["arm"]: r["run_id"] for r in t["runs"] if r["repeat_index"] == 0}
    a, b = tot(by["with"]), tot(by["without"])
    if a and b:
        w.append(a); c.append(b); ids.append(t["task_id"])
s = stats.log_ratio_summary(w, c, 10000, seed=20261123)
out = {"label": "SENSITIVITY (not primary)", "n": len(w), "summary": s, "control_mean": sum(c)/len(c), "treatment_mean": sum(w)/len(w)}
json.dump(out, open(os.path.join(root, "benchmark/analysis/confirmatory/sensitivity_h1.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
