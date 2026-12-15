"""Repeatability substudy analysis, prereg section 11 (frozen model, not chosen after the runs).
Model on log total tokens: fixed arm, order (position), scheduling block; task random intercept; task-specific
random arm effect; residual run variance (ML via scipy). Task-cluster bootstrap intervals for the arm effect.
If singular or nonconvergent: descriptive within-task-arm variances and paired task means with task bootstrap
intervals, decomposition labeled UNPROVEN. Repetitions are never pooled into the primary.
Run: python3 benchmark/analysis/repeatability/repeatability.py <repo root>"""
import glob, json, math, os, sys
import numpy as np
from scipy.optimize import minimize
root = sys.argv[1]
plan = json.load(open(os.path.join(root, "benchmark/data/plan.json")))
rt = set(plan["repeat_tasks"])

def rec(rid):
    best = None
    for f in sorted(glob.glob(os.path.join(root, f"benchmark/data/runs/{rid}/attempt-*/record.json"))):
        r = json.load(open(f))
        if r.get("ready_for_scoring") and (r.get("tokens") or {}).get("total"):
            best = r
    return best

rows, resets = [], []
for t in plan["tasks"]:
    if t["task_id"] not in rt:
        continue
    for r in t["runs"]:
        x = rec(r["run_id"])
        if x is None:
            rows.append(None); continue
        if r["arm"] == "with":
            resets.append(x["cache_reset"].get("applicable") is True)
        rows.append(dict(task=t["task_id"], arm=1 if r["arm"] == "with" else 0, rep=r["repeat_index"],
                         pos=r["position"], block=t["block"], y=math.log(x["tokens"]["total"]), run=r["run_id"]))
missing = sum(1 for r in rows if r is None)
rows = [r for r in rows if r]
tasks = sorted({r["task"] for r in rows})
blocks = sorted({r["block"] for r in rows})

def design(rs):
    X = np.array([[1, r["arm"], r["pos"]] + [1.0 if r["block"] == b else 0.0 for b in blocks[1:]] for r in rs])
    return X
def nll(theta, rs, X, ret=False):
    s0, s1, rho_, se = np.exp(theta[0]), np.exp(theta[1]), math.tanh(theta[2]), np.exp(theta[3])
    tot, XtVX, XtVy = 0.0, 0, 0
    G = np.array([[s0**2, rho_*s0*s1], [rho_*s0*s1, s1**2]])
    data = []
    for tk in tasks:
        idx = [i for i, r in enumerate(rs) if r["task"] == tk]
        Z = np.array([[1, rs[i]["arm"]] for i in idx]); V = Z @ G @ Z.T + se**2*np.eye(len(idx))
        Vi = np.linalg.inv(V); sign, ld = np.linalg.slogdet(V)
        data.append((idx, Vi, ld))
    XtVX = sum(X[i].T @ Vi @ X[i] for i, Vi, _ in data); y = np.array([r["y"] for r in rs])
    XtVy = sum(X[i].T @ Vi @ y[i] for i, Vi, _ in data)
    beta = np.linalg.solve(XtVX, XtVy)
    q = sum(ld + (y[i]-X[i]@beta) @ Vi @ (y[i]-X[i]@beta) for i, Vi, ld in data)
    return (beta, G, se, XtVX) if ret else 0.5*q
def fit(rs):
    X = design(rs); best = None
    for st in ([-1, -1, 0, -1], [-2, -2, 0, -0.5], [0, 0, 0.3, -1]):
        try:
            o = minimize(nll, st, args=(rs, X), method="Nelder-Mead", options={"maxiter": 4000, "xatol": 1e-6, "fatol": 1e-9})
        except Exception:
            continue
        if best is None or o.fun < best.fun:
            best = o
    beta, G, se, XtVX = nll(best.x, rs, X, True)
    s0, s1, rho, = G[0,0]**.5, G[1,1]**.5, G[0,1]/max(G[0,0]*G[1,1],1e-300)**.5
    singular = (not best.success) or min(s0, s1) < 1e-3 or abs(rho) > 0.999 or se < 1e-3
    cov = np.linalg.inv(XtVX)
    return dict(beta_arm=float(beta[1]), se_arm=float(cov[1,1]**.5), sd_task_intercept=float(s0), sd_task_arm=float(s1),
                corr=float(rho), sd_resid=float(se), converged=bool(best.success), singular=bool(singular), nll=float(best.fun))

def descriptive(rs):
    d = {}
    for tk in tasks:
        for a in (0, 1):
            v = [r["y"] for r in rs if r["task"] == tk and r["arm"] == a]
            d[(tk, a)] = v
    pooled = {a: float(np.mean([np.var(v, ddof=1) for (tk, aa), v in d.items() if aa == a and len(v) > 1])) for a in (0, 1)}
    diffs = {tk: float(np.mean(d[(tk,1)]) - np.mean(d[(tk,0)])) for tk in tasks if d[(tk,1)] and d[(tk,0)]}
    return d, pooled, diffs

main = fit(rows)
d, pooled, diffs = descriptive(rows)
rng = np.random.default_rng(20261215)
dv = np.array(list(diffs.values()))
bs = sorted(float(np.mean(rng.choice(dv, len(dv)))) for _ in range(10000))
paired = dict(mean_log_diff=float(dv.mean()), pct_change=float(math.exp(dv.mean())-1)*100, ci95_log=[bs[249], bs[9749]],
              ci95_pct=[(math.exp(bs[249])-1)*100, (math.exp(bs[9749])-1)*100], n_tasks=len(dv))
out = dict(label="REPEATABILITY SUBSTUDY (prereg section 11); not pooled into primary",
           n_runs=len(rows), missing_runs=missing, tasks=tasks, blocks=blocks,
           cache_reset_applicable_with_runs=dict(n=len(resets), all=bool(resets) and all(resets)),
           mixed_model=main, within_task_arm_variance_log_tokens=pooled, paired_task_means=paired,
           per_task_log_diff=diffs, decomposition_status="UNPROVEN" if main["singular"] else "model fit regular; decomposition from this fit only",
           bootstrap="task-cluster, 10000 resamples, seed 20261215 (paired task means)")
if not main["singular"]:
    bsb = []
    for _ in range(300):
        pick = rng.choice(tasks, len(tasks)); rs = []
        for k, tk in enumerate(pick):
            rs += [dict(r, task=f"{tk}#{k}") for r in rows if r["task"] == tk]
        tasks_bak = tasks; tasks = sorted({r["task"] for r in rs})
        try: bsb.append(fit(rs)["beta_arm"])
        except Exception: pass
        tasks = tasks_bak
    bsb.sort(); out["mixed_arm_effect_bootstrap_ci95_log"] = [bsb[int(.025*len(bsb))], bsb[int(.975*len(bsb))-1]] if len(bsb) > 50 else None
json.dump(out, open(os.path.join(root, "benchmark/analysis/repeatability/repeatability.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "per_task_log_diff"}, indent=1))
