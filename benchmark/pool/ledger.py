#!/usr/bin/env python3.12
"""Writes benchmark/data/ledger.md: the expected-run ledger derived from pool.json. Every row is NOT RUN.
Arm order per task is randomized with random.Random(seed+1) over tasks in pool order (design decision).
Repeatability runs (PRD 8.4) are 10 confirmatory tasks chosen by the same RNG, 2 extra runs per arm."""
import json, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
p = json.loads((ROOT / "benchmark/tasks/pool.json").read_text())
rng = random.Random(p["seed"] + 1)
L = ["# Expected-run ledger (fleet-mcp#28)", "",
     f"Derived from `benchmark/tasks/pool.json` (seed {p['seed']}, arm-order seed {p['seed']+1}). No \"with\" run has occurred; every row is NOT RUN. Rows are never deleted: a failed, excluded or missing run keeps its row with the reason.", "",
     "| Run | Role | Task rank | Task | Arm | Repeat | Status |", "|---|---|---|---|---|---|---|"]
n = 0
tasks = sorted(p["tasks"], key=lambda t: (t["role"] != "pilot", t["rank"]))
conf = [t for t in tasks if t["role"] == "confirmatory"]
rep = {t["ref"] for t in rng.sample(conf, 10)}
for t in tasks:
    arms = ["with", "without"]; rng.shuffle(arms)
    for a in arms:
        n += 1; L.append(f"| R{n:03d} | {t['role']} | {t['rank']} | {t['ref']} | {a} | 0 | NOT RUN |")
    if t["ref"] in rep:
        for r in (1, 2):
            for a in arms:
                n += 1; L.append(f"| R{n:03d} | confirmatory-repeat | {t['rank']} | {t['ref']} | {a} | {r} | NOT RUN |")
L += ["", f"Total expected runs: {n} (pilot 20, confirmatory 100, repeatability 40). Design minimum 120 (PRD 8.4)."]
(ROOT / "benchmark/data/ledger.md").write_text("\n".join(L) + "\n")
print(n)
