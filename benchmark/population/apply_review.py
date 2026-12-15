#!/usr/bin/env python3.12
"""Merge the independent review verdicts into the inventory: writes reviewed-safe-set-v1.json.
Final rule: reviewer verdict safe_exact AND (mechanical class safe_exact_candidate OR adjudicator verdict safe_exact)."""
import json, glob, hashlib
from pathlib import Path
D = Path(__file__).resolve().parent
v, a = {}, {}
for f in sorted(glob.glob(str(D / "review/verdict*.json"))):
    for x in json.load(open(f)): v[x["ref"]] = x
for f in sorted(glob.glob(str(D / "review/adjv*.json"))):
    for x in json.load(open(f)): a[x["ref"]] = x
inv = json.loads((D / "inventory-v1.json").read_text())
rows, counts = [], {}
for r in inv["rows"]:
    rv = v[r["ref"]]["verdict"]; av = a.get(r["ref"], {}).get("verdict")
    final = rv == "safe_exact" and (r["class"] == "safe_exact_candidate" or av == "safe_exact")
    counts[(r["origin"], final)] = counts.get((r["origin"], final), 0) + 1
    if final:
        oc = [c for c in r["outcome_commits"] if c["commit"] and c["parent"] and c["changed_files"] > 0][-1]
        rows.append({"ref": r["ref"], "origin": r["origin"], "repo": r["repo"], "title": r["title"], "waste_class": r["waste_class"],
                     "brief_file": r["brief_file"], "brief_sha256": r["brief_sha256"],
                     "outcome_commit": oc["commit"], "parent_commit": oc["parent"], "changed_files": oc["changed_files"],
                     "mechanical_class": r["class"], "reviewer_reason": v[r["ref"]]["reason"],
                     "adjudicator_verdict": av})
by = lambda k: {x: sum(1 for r in rows if r[k] == x) for x in sorted({r[k] for r in rows})}
out = {"schema": "fleet-mcp.reviewed-safe-set/v1", "inventory": "benchmark/population/inventory-v1.json",
       "inventory_sha256": hashlib.sha256((D / "inventory-v1.json").read_bytes()).hexdigest(),
       "total_rows_reviewed": len(inv["rows"]), "reviewed_safe_total": len(rows), "required": 60,
       "by_origin": by("origin"), "by_repo": by("repo"), "by_waste_class": by("waste_class"),
       "status": "reviewed candidate set only: no executable manifest, oracle or fixture exists; #59 recovers and may drop rows, and redraws with seed 20261215 if at least 60 survive",
       "rows": rows}
(D / "reviewed-safe-set-v1.json").write_text(json.dumps(out, indent=1) + "\n")
print(len(rows), out["by_origin"], out["by_waste_class"])
