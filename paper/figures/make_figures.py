#!/usr/bin/env python3
"""Generate paper tables/figure from report/scored.json (no hand-typed numbers).
Usage: python3 paper/figures/make_figures.py <repo-root>
"""
import json, sys, hashlib, pathlib
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
raw = (root / "report/scored.json").read_bytes()
d = json.loads(raw)
out = root / "paper/figures"
rows = []
for o in d["outcomes"]:
    if o["id"] in ("H1", "H2", "H3", "H4", "H6", "H7"):
        rows.append((o["id"], o["metric"], o["control"], o["treatment"], o["pct_change"], o["ci95"], o["n"], o["status"]))
with open(out / "table1_outcomes.csv", "w") as f:
    f.write("id,metric,control,treatment,pct_change,ci95,n,status\n")
    for r in rows:
        f.write(",".join('"%s"' % str(x).replace('"', "'") for x in r) + "\n")
# forest plot of percent change with BCa 95% CI (H1, H2)
c = d["cohorts"]["confirmatory"]
# BCa intervals from the cohort summaries (the H2 outcomes[] ci95 field holds the t-interval)
pts = [(k, c[key]["summary"]["pct_change"], c[key]["summary"]["bca_ci_pct_change"]) for k, key in (("H1", "H1_tokens"), ("H2", "H2_wall"))]
w, h = 520, 40 + 50 * len(pts)
sx = lambda v: 60 + (v + 40) / 40 * 400
s = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" font-family="sans-serif" font-size="12">' % (w, h)]
s.append('<line x1="%d" y1="10" x2="%d" y2="%d" stroke="#888"/>' % (sx(0), sx(0), h - 25))
s.append('<line x1="%d" y1="10" x2="%d" y2="%d" stroke="#c33" stroke-dasharray="4"/>' % (sx(-20), sx(-20), h - 25))
for i, (k, p, ci) in enumerate(pts):
    y = 35 + 50 * i
    s.append('<text x="5" y="%d">%s</text>' % (y + 4, k))
    s.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#000" stroke-width="2"/>' % (sx(ci[0]), y, sx(ci[1]), y))
    s.append('<circle cx="%.1f" cy="%d" r="4"/>' % (sx(p), y))
    s.append('<text x="%.1f" y="%d">%.1f%% [%.1f, %.1f]</text>' % (sx(ci[0]), y - 10, p, ci[0], ci[1]))
s.append('<text x="60" y="%d">percent change, with vs without (negative = fewer). Dashed: 20%% reduction bar (H1 only). UNPROVEN.</text>' % (h - 8))
s.append("</svg>")
(out / "fig1_h1_h2_forest.svg").write_text("\n".join(s))
print("scored.json sha256", hashlib.sha256(raw).hexdigest())
