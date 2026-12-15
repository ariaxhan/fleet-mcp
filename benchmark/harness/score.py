"""One scoring command: recompute every reported number from raw data (metrics.md).

  python3 benchmark/harness/fleetbench.py score --root benchmark/data

Reads plan.json, runs/*/attempt-*/record.json (+ events.jsonl, re-parsed, not trusted from the record),
verdicts/*.json, server-cost/*.json, faults/*.json. Writes report/scored.json. Only this script writes
measured values there. Tokens, tool calls and cost are re-derived from the archived raw event stream
and the archived price record; the record's own copies are cross-checked and any mismatch is reported.
"""
import glob
import hashlib
import json
import math
import os
import sys
from statistics import mean

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture  # noqa: E402
import stats  # noqa: E402

BCA_RESAMPLES = 10000  # design decision, PRD 8.4
ALPHA = 0.05


def _load(p):
    with open(p) as f:
        return json.load(f)


def _sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def load_raw(root, include_selftest=False):
    plan = _load(os.path.join(root, "plan.json"))
    inputs = {"plan.json": _sha(os.path.join(root, "plan.json"))}
    attempts = {}
    for rec_path in sorted(glob.glob(os.path.join(root, "runs", "*", "attempt-*", "record.json"))):
        rec = _load(rec_path)
        if rec.get("selftest") and not include_selftest:
            continue
        if rec.get("terminal_stage") == "prelaunch":
            continue  # harness fault before agent exposure (v1 exclusion rule); the terminal record stays on disk
        ev_path = os.path.join(os.path.dirname(rec_path), "events.jsonl")
        events = capture.read_events(ev_path) if os.path.exists(ev_path) else None
        inputs[os.path.relpath(rec_path, root)] = _sha(rec_path)
        if events is not None:
            inputs[os.path.relpath(ev_path, root)] = _sha(ev_path)
        attempts.setdefault(rec["run_id"], []).append((rec, events))
    verdicts = {}
    for vp in sorted(glob.glob(os.path.join(root, "verdicts", "*.json"))):
        v = _load(vp)
        inputs[os.path.relpath(vp, root)] = _sha(vp)
        verdicts.setdefault(v["run_id"], []).append((os.path.basename(vp), v))
    costs = []
    for cp in sorted(glob.glob(os.path.join(root, "server-cost", "*.json"))):
        costs.append(_load(cp))
        inputs[os.path.relpath(cp, root)] = _sha(cp)
    faults = []
    for fp in sorted(glob.glob(os.path.join(root, "faults", "*.json"))):
        faults.append(_load(fp))
        inputs[os.path.relpath(fp, root)] = _sha(fp)
    return plan, attempts, verdicts, costs, faults, inputs


class UnscorableRunsError(RuntimeError):
    """Required runs retain only a minimal terminal record (data loss). Analysis and N freeze must not proceed."""


REQUIRED_RECORD_FIELDS = ("wall_s", "tokens", "tool_calls", "price", "cache_reset", "model", "start_state", "worktree", "timed_out")


def _is_minimal(rec):
    """fleetbench.py's fallback terminal record (record_construction_error) or any record missing required scoring fields."""
    return bool(rec.get("record_construction_error")) or any(k not in rec for k in REQUIRED_RECORD_FIELDS)


def _unscorable_summary(run_id, atts, lost):
    """Explicit data-loss entry: identity, failure and provenance kept; every missing metric stays None (never fabricated)."""
    first = atts[0][0]
    return {"run_id": run_id, "arm": first.get("arm"), "unscorable": True, "tokens": None, "wall_s": None, "cost_usd": None,
            "calls": None, "attempts": len(atts), "timed_out": None, "threads": [], "mismatches": [],
            "cache_condition": {}, "model": None, "cli": None, "recall_used": None, "sleeps": None, "state_checks": None,
            "data_loss": [{"attempt": r.get("attempt"), "terminal_stage": r.get("terminal_stage"), "error": r.get("error"),
                           "record_construction_error": r.get("record_construction_error"),
                           "record_serialization_error": r.get("record_serialization_error"),
                           "plan_sha256": r.get("plan_sha256"), "schema": r.get("schema"),
                           "ready_for_scoring": r.get("ready_for_scoring"),
                           "missing_metrics": [k for k in REQUIRED_RECORD_FIELDS if k not in r]} for r in lost]}


def unscorable_runs(summ):
    return sorted(rid for rid, s in summ.items() if s.get("unscorable"))


def pilot_log_ratios(rows, getter=lambda s: s["tokens"]["total"] if s["tokens"] else None):
    """Paired pilot log ratios (with/without) for power.py. Fails clearly if any required pair is unscorable or missing."""
    out, bad = [], []
    for r in rows:
        a = getter(r["with"]) if r["with"] and not r["with"].get("unscorable") else None
        b = getter(r["without"]) if r["without"] and not r["without"].get("unscorable") else None
        if a is None or b is None or a <= 0 or b <= 0:
            bad.append(r["task_id"])
        else:
            out.append(math.log(a / b))
    if bad:
        raise UnscorableRunsError("pilot SD and N freeze refused: unscorable or missing pairs " + ",".join(bad))
    return out


def summarize_run(run_id, atts):
    """Aggregate attempts of one run from the raw event streams. Missing capture stays None."""
    atts = sorted(atts, key=lambda a: a[0].get("attempt", 0))
    lost = [a[0] for a in atts if _is_minimal(a[0])]
    if lost:
        return _unscorable_summary(run_id, atts, lost)
    tot = {"uncached_input": 0, "cache_read": 0, "cache_write": 0, "output": 0, "reasoning_output": 0, "total": 0}
    ok, cost, cost_ok = True, 0.0, True
    wall = 0.0
    calls = {"total": 0, "failed": 0, "refetch": 0, "mcp_server_calls": 0, "by_class": {}}
    threads, mismatches = [], []
    for rec, events in atts:
        wall += rec["wall_s"]
        if events is None:
            ok = False
            continue
        usage, _ = capture.usage_from_events(events)
        norm = capture.normalize_usage(usage) if usage else None
        if not norm or not norm.get("ok"):
            ok = False
        else:
            for k in tot:
                tot[k] += norm[k]
            if rec.get("tokens") and rec["tokens"].get("total") != norm["total"]:
                mismatches.append(f"attempt {rec['attempt']}: record total {rec['tokens'].get('total')} != recomputed {norm['total']}")
            c = capture.cost_usd(norm, rec.get("price"))
            if c is None:
                cost_ok = False
            else:
                cost += c
        tc = capture.tool_calls_from_events(events)
        for k in ("total", "failed", "refetch", "mcp_server_calls"):
            calls[k] += tc[k]
        for k, v in tc["by_class"].items():
            calls["by_class"][k] = calls["by_class"].get(k, 0) + v
        threads.append(rec.get("thread_id"))
    first = atts[0][0]
    return {"run_id": run_id, "arm": first["arm"], "tokens": tot if ok else None, "wall_s": wall,
            "cost_usd": cost if (ok and cost_ok) else None, "calls": calls, "attempts": len(atts),
            "timed_out": any(a[0]["timed_out"] for a in atts), "threads": threads, "mismatches": mismatches,
            "cache_condition": first["cache_reset"], "model": first["model"], "cli": first.get("codex_cli_version"),
            "recall_used": calls["by_class"].get("recall", 0) > 0, "sleeps": calls["by_class"].get("sleep", 0),
            "state_checks": calls["by_class"].get("state_check", 0) + calls["refetch"]}


def paired_rows(plan, summ, verdicts, cohort, primary_only=True):
    """One row per planned task in the cohort (first repeat only for the primary). Missing runs stay visible."""
    rows = []
    for t in plan["tasks"]:
        if t["cohort"] != cohort:
            continue
        by_arm = {r["arm"]: r for r in t["runs"] if r["repeat_index"] == 0}
        row = {"task_id": t["task_id"], "missing": []}
        for arm in ("with", "without"):
            rid = by_arm[arm]["run_id"]
            s = summ.get(rid)
            if s is None:
                row["missing"].append(f"{arm}: no raw record for run {rid}")
            vs = verdicts.get(rid)
            row[arm] = s
            row[arm + "_correct"] = bool(sorted(vs)[-1][1]["correct"]) if vs else False  # incomplete scores false
            row[arm + "_run"] = rid
        rows.append(row)
    return rows


def _pending(h):
    return h


def _fmt(x, nd=6):
    return None if x is None else round(x, nd)


def log_ratio_outcome(rows, getter, label):
    with_v, without_v, bad = [], [], []
    for r in rows:
        a, b = (getter(r["with"]) if r["with"] else None), (getter(r["without"]) if r["without"] else None)
        if a is None or b is None or a <= 0 or b <= 0:
            bad.append(r["task_id"])
        else:
            with_v.append(a)
            without_v.append(b)
    out = {"n": len(with_v), "n_assigned": len(rows), "excluded_pairs": bad}
    if len(with_v) >= 2:
        out["summary"] = stats.log_ratio_summary(with_v, without_v, BCA_RESAMPLES, seed=20261123)
        out["control_mean"], out["treatment_mean"] = mean(without_v), mean(with_v)
    return out


def count_outcome(rows, getter):
    w = [getter(r["with"]) for r in rows if r["with"] and r["without"]]
    c = [getter(r["without"]) for r in rows if r["with"] and r["without"]]
    out = {"n": len(w), "n_assigned": len(rows)}
    if len(w) >= 2:
        d = [a - b for a, b in zip(w, c)]
        ci = stats.bca_ci(d, resamples=BCA_RESAMPLES, seed=20261123)
        out.update(control_mean=mean(c), treatment_mean=mean(w), abs_diff=mean(d), ci95_abs=[ci["lo"], ci["hi"]],
                   pct_change=(100 * mean(d) / mean(c)) if mean(c) else None)
    return out


def score(root, scored_path, include_selftest=False):
    plan, attempts, verdicts, costs, faults, inputs = load_raw(root, include_selftest)
    summ = {rid: summarize_run(rid, a) for rid, a in attempts.items()}
    lost = unscorable_runs(summ)
    if lost:
        raise UnscorableRunsError("analysis refused: runs retain only a minimal terminal record (data loss, raw records preserved): " + ",".join(lost))
    scored = _load(scored_path)
    scored["inputs_sha256"] = inputs
    scored["plan_sha256"] = plan["plan_sha256"]
    scored["selftest_included"] = bool(include_selftest)
    integrity = {"token_mismatches": [m for s in summ.values() for m in s["mismatches"]], "threads_reused": [],
                 "worktrees_reused": [], "start_state_identical_per_task": []}
    seen = {}
    for s in summ.values():
        for t in s["threads"]:
            if t is None:
                continue
            if t in seen:
                integrity["threads_reused"].append([t, seen[t], s["run_id"]])
            seen[t] = s["run_id"]
    wt = {}
    for rid, a in attempts.items():
        for rec, _ in a:
            wt.setdefault(rec["worktree"], []).append(rid)
    integrity["worktrees_reused"] = [[k, v] for k, v in wt.items() if len(set(v)) > 1]
    for t in plan["tasks"]:
        states = set()
        for r in t["runs"]:
            for rec, _ in attempts.get(r["run_id"], []):
                ss = rec["start_state"]
                states.add((ss["tree_head"], ss["memory_sha256"], ss["fixtures_sha256"]))
        if len(states) > 1:
            integrity["start_state_identical_per_task"].append(t["task_id"])
    non_cold = [rid for rid, s in summ.items() if s["arm"] == "with" and not (s["cache_condition"].get("applicable") and s["cache_condition"].get("kv_entries") == 0)]
    integrity["with_runs_without_cold_receipt"] = non_cold
    scored["integrity"] = integrity
    scored["cohorts"] = {}
    for cohort in sorted({t["cohort"] for t in plan["tasks"]}):
        rows = paired_rows(plan, summ, verdicts, cohort)
        have = [r for r in rows if r["with"] and r["without"]]
        c = {"assigned_tasks": len(rows), "complete_pairs": len(have), "missing": [m for r in rows for m in r["missing"]]}
        c["H1_tokens"] = log_ratio_outcome(rows, lambda s: s["tokens"]["total"] if s["tokens"] else None, "tokens")
        c["H2_wall"] = log_ratio_outcome(rows, lambda s: s["wall_s"], "wall")
        c["H3_state_checks"] = count_outcome(have, lambda s: s["state_checks"])
        c["token_components"] = {arm: {k: mean([r[arm]["tokens"][k] for r in have if r[arm]["tokens"]])
                                       for k in ("uncached_input", "cache_read", "cache_write", "output", "reasoning_output", "total")}
                                 for arm in ("with", "without") if any(r[arm]["tokens"] for r in have)}
        b = sum(1 for r in rows if r["with_correct"] and not r["without_correct"])
        cc = sum(1 for r in rows if r["without_correct"] and not r["with_correct"])
        both = sum(1 for r in rows if r["with_correct"] and r["without_correct"])
        neither = sum(1 for r in rows if not r["with_correct"] and not r["without_correct"])
        c["H4_correctness"] = {"cells": {"with_only": b, "control_only": cc, "both": both, "neither": neither},
                               "noninferiority": stats.paired_noninferiority(b, cc, both, neither) if rows else None}
        wr = [r["with"] for r in rows if r["with"]]
        c["H6_recall_adoption"] = {"with_runs": len(wr), "with_recall": sum(1 for s in wr if s["recall_used"]),
                                   "rate": (sum(1 for s in wr if s["recall_used"]) / len(wr)) if wr else None,
                                   "ci95": stats.exact_binomial_ci(sum(1 for s in wr if s["recall_used"]), len(wr)) if wr else None}
        zero = sum(1 for s in wr if s["sleeps"] == 0)
        c["H7_sleep"] = {"with_runs": len(wr), "runs_with_sleep": len(wr) - zero, "total_sleep_commands": sum(s["sleeps"] for s in wr),
                         "upper95_if_zero_runs": stats.zero_event_upper(len(wr)) if len(wr) and zero == len(wr) else None}
        c["reliability_and_errors"] = {}
        for arm in ("with", "without"):
            started = [t for t in plan["tasks"] if t["cohort"] == cohort and any(r["arm"] == arm and r["repeat_index"] == 0 and r["run_id"] in summ for r in t["runs"])]
            S = len(started)
            runs = [summ[next(r["run_id"] for r in t["runs"] if r["arm"] == arm and r["repeat_index"] == 0)] for t in started]
            def first_ok(s_):
                vs = verdicts.get(s_["run_id"])
                return bool(vs) and sorted(vs)[0][1]["correct"] and not s_["timed_out"]
            def final_ok(s_):
                vs = verdicts.get(s_["run_id"])
                return bool(vs) and sorted(vs)[-1][1]["correct"] and not s_["timed_out"]
            A = sum(s_["attempts"] for s_ in runs)
            C = sum(1 for s_ in runs if final_ok(s_))
            F = sum(1 for s_ in runs if s_["attempts"] == 1 and first_ok(s_))
            R = sum(1 for s_ in runs if not (s_["attempts"] == 1 and first_ok(s_)))
            ratio = lambda n, d: {"num": n, "den": d, "value": (n / d) if d else None, "ci95": stats.exact_binomial_ci(n, d)}
            calls_total = sum(s_["calls"]["total"] for s_ in runs)
            calls_failed = sum(s_["calls"]["failed"] for s_ in runs)
            c["reliability_and_errors"][arm] = {
                "S": S, "A": A, "C": C, "F": F, "R": R, "E": A - S,
                "first_attempt_success": ratio(F, S), "eventual_success": ratio(C, S), "needs_another_attempt": ratio(R, S),
                "extra_attempt_fraction": {"num": A - S, "den": A, "value": ((A - S) / A) if A else None},
                "attempts_per_completed": {"num": A, "den": C, "value": (A / C) if C else None},
                "assigned_never_started": len([t for t in plan["tasks"] if t["cohort"] == cohort]) - S,
                "call_error_rate": ratio(calls_failed, calls_total),
                "task_error_rate": ratio(sum(1 for s_ in runs if s_["calls"]["failed"] > 0), S),
                "timeouts": sum(1 for s_ in runs if s_["timed_out"])}
        for arm in ("with", "without"):
            cs = [r[arm]["cost_usd"] for r in rows if r[arm]]
            c.setdefault("model_cost", {})[arm] = {"mean_usd": mean(cs_ok) if (cs_ok := [x for x in cs if x is not None]) else None,
                                                    "runs": len(cs), "runs_missing_cost": sum(1 for x in cs if x is None)}
        scored["cohorts"][cohort] = c
    # H5 dead-credential launches from fault-injection receipts
    opp = sum(f.get("opportunities", 0) for f in faults)
    ev = sum(f.get("launches_with_dead_credential", 0) for f in faults)
    scored["fault_injection"] = {"files": len(faults), "opportunities": opp, "dead_credential_launches": ev,
                                 "upper95_if_zero": stats.zero_event_upper(opp) if ev == 0 else None}
    # server cost allocation per run, proportional to the run's server tool calls
    alloc = {}
    for w in costs:
        ids = [r for r in w["run_ids"] if r in summ]
        denom = sum(summ[r]["calls"]["mcp_server_calls"] for r in ids)
        for r in ids:
            share = summ[r]["calls"]["mcp_server_calls"] / denom if denom else None
            alloc[r] = alloc.get(r, 0.0) + (w["cost_usd"] * share if share is not None else 0.0)
        if denom == 0:
            alloc.setdefault("_unallocated_windows", []).append(w.get("window_id"))
    scored["server_cost_allocated_by_run"] = alloc
    conf = scored["cohorts"].get("confirmatory")
    scored["runs"] = {c: {"planned": sum(len(t["runs"]) for t in plan["tasks"] if t["cohort"] == c),
                          "done": sum(1 for t in plan["tasks"] if t["cohort"] == c for r in t["runs"] if r["run_id"] in summ)}
                      for c in sorted({t["cohort"] for t in plan["tasks"]})}
    _fill_outcomes(scored, conf, faults)
    scored["updated"] = "recomputed"  # no wall-clock stamp: the output is a pure function of raw data
    return scored


def _status_h1(h):
    s = h.get("summary")
    if not s:
        return "PENDING"
    if h["excluded_pairs"]:
        return "UNPROVEN: missing or zero totals in pairs " + ",".join(h["excluded_pairs"])
    ok = s["reduction_pct"] >= 20 and s["bca_ci_reduction_pct"][0] > 0
    return "MET" if ok else ("NOT MET (null result)" if s["bca_ci_reduction_pct"][0] <= 0 else "NOT MET")


def _fill_outcomes(scored, conf, faults):
    by = {o["id"]: o for o in scored["outcomes"]}
    if not conf or not conf["complete_pairs"]:
        return
    h1, h2 = conf["H1_tokens"], conf["H2_wall"]
    o = by["H1"]
    if "summary" in h1:
        s = h1["summary"]
        o.update(control=_fmt(h1["control_mean"], 3), treatment=_fmt(h1["treatment_mean"], 3), abs_diff=_fmt(h1["treatment_mean"] - h1["control_mean"], 3),
                 pct_change=_fmt(s["pct_change"], 3), ci95=[_fmt(x, 3) for x in s["bca_ci_pct_change"]], n=h1["n"], status=_status_h1(h1))
    o = by["H2"]
    if "summary" in h2:
        s = h2["summary"]
        o.update(control=_fmt(h2["control_mean"], 3), treatment=_fmt(h2["treatment_mean"], 3), abs_diff=_fmt(h2["treatment_mean"] - h2["control_mean"], 3),
                 pct_change=_fmt(s["pct_change"], 3), ci95=[_fmt(x, 3) for x in s["t_ci_pct_change"]], n=h2["n"],
                 status="MET" if s["reduction_pct"] >= 15 and s["t_ci_reduction_pct"][0] > 0 else "NOT MET (null result)")
        ni = conf["H4_correctness"]["noninferiority"]
        if ni and ni.get("p") is not None:
            hm = stats.holm({"H2": s["t_p"], "H4": ni["p"]})
            o["holm_adjusted_p"], o["holm_reject"] = _fmt(hm["H2"][0]), hm["H2"][1]
            by["H4"]["holm_adjusted_p"], by["H4"]["holm_reject"] = _fmt(hm["H4"][0]), hm["H4"][1]
    o = by["H3"]
    h3 = conf["H3_state_checks"]
    if "control_mean" in h3:
        o.update(control=_fmt(h3["control_mean"], 3), treatment=_fmt(h3["treatment_mean"], 3), abs_diff=_fmt(h3["abs_diff"], 3),
                 pct_change=_fmt(h3["pct_change"], 3), ci95=[_fmt(x, 3) for x in h3["ci95_abs"]], n=h3["n"],
                 status="MET (exploratory)" if h3["pct_change"] is not None and h3["pct_change"] <= -50 else "NOT MET (exploratory)")
    ni = conf["H4_correctness"]["noninferiority"]
    if ni and ni.get("delta") is not None:
        bounds = ni.get("bounds", [-1.0, 1.0])
        adjusted_reject = by["H4"].get("holm_reject", 2 * ni["p"] <= 0.05)
        shown = adjusted_reject and bounds[0] > ni["margin"]
        by["H4"].update(n=ni["n"], abs_diff=_fmt(100 * ni["delta"], 3),
                        ci95=[_fmt(100 * x, 3) for x in bounds],
                        status="NON-INFERIORITY SHOWN" if shown else "UNPROVEN: non-inferiority not shown at this N")
    h5 = scored["fault_injection"]
    if h5["opportunities"]:
        by["H5"].update(control="n/a", treatment=h5["dead_credential_launches"], n=h5["opportunities"], ci95=h5["upper95_if_zero"],
                        status="ZERO OBSERVED, upper 95% bound reported" if h5["dead_credential_launches"] == 0 else "EVENTS OBSERVED")
    h6 = conf["H6_recall_adoption"]
    if h6["with_runs"]:
        by["H6"].update(control="n/a", treatment=_fmt(h6["rate"], 4), n=h6["with_runs"], ci95=[_fmt(x, 4) for x in h6["ci95"]],
                        status="MET" if h6["rate"] >= 0.8 else "NOT MET")
    h7 = conf["H7_sleep"]
    if h7["with_runs"]:
        by["H7"].update(control="n/a", treatment=h7["total_sleep_commands"], n=h7["with_runs"], ci95=h7["upper95_if_zero_runs"],
                        status="ZERO OBSERVED" if h7["total_sleep_commands"] == 0 else "NOT MET")
    for item in scored["costs"]:
        if item["item"].startswith("Model cost per task"):
            mc = conf["model_cost"]
            item["control"], item["treatment"] = _fmt(mc["without"]["mean_usd"], 6), _fmt(mc["with"]["mean_usd"], 6)


def main(a):
    scored_path = a.scored
    if a.include_selftest and not a.out:
        raise SystemExit("--include-selftest requires --out and never writes the real scored.json")
    new = score(a.root, scored_path, a.include_selftest)
    text = json.dumps(new, indent=1, sort_keys=False) + "\n"
    if a.check:
        cur = open(scored_path).read()
        if cur != text:
            print("scored.json differs from the recomputation from raw data", file=sys.stderr)
            return 1
        print("scored.json matches the recomputation from raw data")
        return 0
    with open(a.out or scored_path, "w") as f:
        f.write(text)
    print(f"wrote {a.out or scored_path}")
    return 0
