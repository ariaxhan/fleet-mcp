#!/usr/bin/env python3.12
"""Amendment C (fleet-mcp#61): merge blind review verdicts (review/cverdict*.json) into reviewed-safe-set-c.json.
Final rule (same as apply_review.py): reviewer safe_exact AND mechanical class safe_exact_candidate."""
import json, glob, hashlib
from pathlib import Path
D = Path(__file__).resolve().parent
v = {}
for f in sorted(glob.glob(str(D / "review/cverdict*.json"))):
    for x in json.load(open(f)): v[x["ref"]] = x
inv = json.loads((D / "inventory-c.json").read_text())
rows = []
for r in inv["rows"]:
    if r["class"] != "safe_exact_candidate" or v[r["ref"]]["verdict"] != "safe_exact":
        continue
    oc = [c for c in r["outcome_commits"] if c["commit"] and c["parent"] and c["changed_files"] > 0][-1]
    rows.append({"ref": r["ref"], "origin": r["origin"], "repo": r["repo"], "title": r["title"], "waste_class": r["waste_class"],
                 "brief_file": r["brief_file"], "brief_sha256": r["brief_sha256"], "outcome_commit": oc["commit"],
                 "parent_commit": oc["parent"], "changed_files": oc["changed_files"], "mechanical_class": r["class"],
                 "reviewer_reason": v[r["ref"]]["reason"], "adjudicator_verdict": None})
out = {"schema": "fleet-mcp.reviewed-safe-set/v1", "inventory": "benchmark/population/inventory-c.json",
       "inventory_sha256": hashlib.sha256((D / "inventory-c.json").read_bytes()).hexdigest(),
       "total_rows_reviewed": len(v), "reviewed_safe_total": len(rows), "rows": rows}
(D / "reviewed-safe-set-c.json").write_text(json.dumps(out, indent=1) + "\n")
print(len(rows))
