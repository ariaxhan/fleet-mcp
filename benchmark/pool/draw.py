#!/usr/bin/env python3.12
"""Step 2 of the task-pool build (fleet-mcp#28): the mechanical seeded stratified draw.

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
"""
import json, random, re, hashlib, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261212
POOL, PILOT, FLOOR = 60, 10, 8
CLASSES = ["continuity", "polling", "reference", "reexecution"]
POLLING = re.compile(r"self-heal|watchdog|deploy-parity|doctor|health check|receipt|storm|stale|unblock|dependency|queue|\bwait|disk|ollama|cron|schedule", re.I)
REFERENCE = re.compile(r"\bwrite\b|\bdocs?\b|runbook|inventory|document|brief|exemplar|readme|guide|plan|report|summary|audit", re.I)

def waste_class(c):
    outs = c["attempt_outcomes"]
    nondone = sum(1 for o in outs[:len(outs)] if o != "done") if outs and outs[-1] == "done" else 0
    if nondone >= 2: return "continuity"
    if POLLING.search(c["title"]): return "polling"
    if REFERENCE.search(c["title"]): return "reference"
    return "reexecution"

def largest_remainder(total, weights, floor=0):
    keys = list(weights)
    alloc = {k: floor for k in keys}
    rest = total - floor * len(keys)
    s = sum(weights.values())
    exact = {k: rest * weights[k] / s for k in keys}
    for k in keys: alloc[k] += int(exact[k])
    left = total - sum(alloc.values())
    for k in sorted(keys, key=lambda k: (-(exact[k] - int(exact[k])), keys.index(k)))[:left]:
        alloc[k] += 1
    return alloc

def build(cand, candidates_sha256=None):
    cs = sorted(cand["candidates"], key=lambda c: c["ref"])
    for c in cs: c["waste_class"] = waste_class(c)
    rng = random.Random(SEED)
    strata = {k: [c for c in cs if c["waste_class"] == k] for k in CLASSES}
    for k in CLASSES: rng.shuffle(strata[k])
    sizes = {k: len(v) for k, v in strata.items()}
    # allocation with cap redistribution
    alloc = largest_remainder(POOL, sizes, FLOOR)
    for _ in range(4):
        over = {k: alloc[k] - sizes[k] for k in CLASSES if alloc[k] > sizes[k]}
        if not over: break
        short = sum(over.values())
        for k in over: alloc[k] = sizes[k]
        free = {k: sizes[k] - alloc[k] for k in CLASSES if sizes[k] > alloc[k]}
        extra = largest_remainder(short, free)
        for k in extra: alloc[k] += extra[k]
    assert sum(alloc.values()) == POOL, alloc
    chosen = {k: strata[k][:alloc[k]] for k in CLASSES}
    pilot_alloc = largest_remainder(PILOT, alloc)
    pilot, conf = [], []
    for k in CLASSES:
        pilot += chosen[k][:pilot_alloc[k]]
        conf += chosen[k][pilot_alloc[k]:]
    keys = {c["ref"]: rng.random() for c in sorted(pilot + conf, key=lambda c: c["ref"])}
    pilot.sort(key=lambda c: keys[c["ref"]]); conf.sort(key=lambda c: keys[c["ref"]])
    assert not ({c["ref"] for c in pilot} & {c["ref"] for c in conf}) and len(pilot) == PILOT and len(conf) == POOL - PILOT
    rows = []
    for role, lst in (("pilot", pilot), ("confirmatory", conf)):
        for i, c in enumerate(lst, 1):
            rows.append({"role": role, "rank": i, "ref": c["ref"], "repo": c["repo"], "title": c["title"],
                         "waste_class": c["waste_class"], "draw_key": keys[c["ref"]],
                         "brief_file": "benchmark/tasks/briefs/" + c["ref"].replace("/", "_").replace("#", "-") + ".md",
                         "brief_sha256": c["brief_sha256"], "verifiable_outcome": c["outcome_note"],
                         "attempt_outcomes": c["attempt_outcomes"]})
    out = {"schema": "fleet-mcp.task-pool/v1", "seed": SEED, "rng": "python random.Random (Mersenne Twister), Python 3.12",
           "candidates_sha256": candidates_sha256 or hashlib.sha256((ROOT / "benchmark/tasks/candidates.json").read_bytes()).hexdigest(),
           "rule": __doc__, "pool_size": POOL, "pilot_size": PILOT, "confirmatory_size": POOL - PILOT,
           "population_by_class": sizes, "pool_by_class": alloc, "pilot_by_class": pilot_alloc,
           "n_candidates": len(cs), "tasks": rows}
    return out


def main():
    cand = json.loads((ROOT / "benchmark/tasks/candidates.json").read_text())
    out = build(cand)
    (ROOT / "benchmark/tasks/pool.json").write_text(json.dumps(out, indent=1) + "\n")
    print("population", out["population_by_class"], "pool", out["pool_by_class"], "pilot", out["pilot_by_class"])


if __name__ == "__main__":
    main()
