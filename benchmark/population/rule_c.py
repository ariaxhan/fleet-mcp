#!/usr/bin/env python3.12
"""Population amendment C (fleet-mcp#61): collect new rows under amendment-2026-12-15-c.json.

Source C1: ledger done tasks and closed completed issues in the window (2026-12-15T00:00Z, cutoff_c].
Source C2: merged PRs that name a closing issue; brief is the issue body, reference is the PR merge commit.
Rows already in inventory-v1.json are never duplicated. Classification reuses rule_v2.classify unchanged.
Output: benchmark/population/inventory-c.json and briefs/ (new briefs only). Chooses nothing, draws nothing.
"""
import json, re, sqlite3, subprocess, hashlib, datetime, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_v2 as v2

ROOT = v2.ROOT
AMEND = ROOT / "benchmark/population/amendment-2026-12-15-c.json"
LO, HI = 1797292800, 1797300000
CLOSE = re.compile(r"(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+(?:[\w./-]+)?#(\d+)", re.I)
iso = lambda e: datetime.datetime.fromtimestamp(e, datetime.timezone.utc).isoformat().replace("+00:00", "Z")

def gh_lines(path, jq):
    r = subprocess.run(["gh", "api", "--paginate", path, "--jq", jq], capture_output=True, text=True, timeout=900)
    return [json.loads(l) for l in r.stdout.splitlines() if l.strip()]

def main():
    allow = set(json.loads((ROOT / "benchmark/population/amendment-2026-12-15.json").read_text())["frame_expansion"]["repo_allowlist_unchanged"]) - {"ariaxhan/fleet-mcp"}
    inv = json.loads((ROOT / "benchmark/population/inventory-v1.json").read_text())
    taken = {r["ref"] for r in inv["rows"]}
    stats = {"c1_ledger_in_window": 0, "c1_issues_in_window": 0, "c2_merged_prs": 0, "c2_with_closing_issue": 0,
             "c2_already_in_frame": 0, "c2_no_merge_commit_in_checkout": 0, "c2_tbs": 0, "c2_no_brief": 0}
    cand = []
    db = sqlite3.connect(f"file:{v2.DB}?mode=ro", uri=True)
    for tid, repo, ref, title, note in db.execute("select id,repo,ref,title,note from tasks where state='done' order by ref"):
        if repo not in allow or ref in taken: continue
        e = db.execute("select max(ended) from attempts where task_id=? and outcome='done'", (tid,)).fetchone()[0]
        if not e or not (LO < e <= HI): continue
        if v2.TBS.search(title) or not v2.COMMIT.search(note): continue
        stats["c1_ledger_in_window"] += 1
        outs = [r[0] or "" for r in db.execute("select outcome from attempts where task_id=? order by id", (tid,))]
        cand.append({"ref": ref, "repo": repo, "title": title, "outcome_note": note[:400], "attempt_outcomes": outs, "origin": "c1_ledger"})
        taken.add(ref)
    for repo in sorted(allow):
        base = v2.repo_dir(repo)
        log = subprocess.run(["git", "-C", str(base), "log", "--all", "--format=%H%x09%aI%x09%s"], capture_output=True, text=True).stdout.splitlines()
        commits = [l.split("\t", 2) for l in log if l.count("\t") >= 2]
        for i in gh_lines(f"repos/{repo}/issues?state=closed&per_page=100",
                          '.[] | select(.pull_request|not) | select(.state_reason=="completed") | {n:.number,t:.title,b:.body,c:.created_at,x:.closed_at}'):
            ref = f"{repo}#{i['n']}"
            if ref in taken or not (iso(LO) < i["x"] <= iso(HI)): continue
            pat = re.compile(rf"(?:(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+(?:[\w./-]+)?#{i['n']}\b)|(?<![\w/])#{i['n']}(?!\d)", re.I)
            hits = sorted([c for c in commits if c[1] >= i["c"] and pat.search(c[2])], key=lambda c: c[1])
            if not hits or v2.TBS.search(i["t"]) or not (i["b"] or "").strip() or v2.TBS.search(i["b"]): continue
            stats["c1_issues_in_window"] += 1
            cand.append({"ref": ref, "repo": repo, "title": i["t"], "body": i["b"], "attempt_outcomes": ["done"],
                         "outcome_note": f"commit {hits[-1][0]} (source C1 reference commit)", "origin": "c1_issue"}); taken.add(ref)
        prs = gh_lines(f"repos/{repo}/pulls?state=closed&per_page=100",
                       '.[] | select(.merged_at) | {n:.number,t:.title,b:.body,m:.merged_at,sha:.merge_commit_sha}')
        best = {}
        for p in prs:
            if p["m"] > iso(HI): continue
            stats["c2_merged_prs"] += 1
            for n in set(CLOSE.findall((p["t"] or "") + "\n" + (p["b"] or ""))):
                if n not in best or p["m"] > best[n]["m"]: best[n] = p
        for n, p in sorted(best.items(), key=lambda kv: int(kv[0])):
            ref = f"{repo}#{n}"; stats["c2_with_closing_issue"] += 1
            if ref in taken: stats["c2_already_in_frame"] += 1; continue
            r = subprocess.run(["gh", "api", f"repos/{repo}/issues/{n}"], capture_output=True, text=True)
            if r.returncode: continue
            iss = json.loads(r.stdout)
            if "pull_request" in iss: continue
            if not (iss.get("body") or "").strip(): stats["c2_no_brief"] += 1; continue
            if v2.TBS.search(iss["title"]) or v2.TBS.search(iss["body"]): stats["c2_tbs"] += 1; continue
            if not v2.git(repo, "rev-parse", "--verify", p["sha"] + "^{commit}"): stats["c2_no_merge_commit_in_checkout"] += 1; continue
            cand.append({"ref": ref, "repo": repo, "title": iss["title"], "body": iss["body"], "attempt_outcomes": ["done"],
                         "outcome_note": f"commit {p['sha']} (source C2 PR #{p['n']} merge commit)", "origin": "c2_pr"}); taken.add(ref)
    bdir = ROOT / "benchmark/population/briefs"
    rows = []
    for c in sorted(cand, key=lambda c: c["ref"]):
        body = c.pop("body", None)
        if body is None:
            body = v2.fetch(c["ref"])[1]
            if not body or not body.strip() or v2.TBS.search(body): continue
        c["brief_file"] = "benchmark/population/briefs/" + c["ref"].replace("/", "_").replace("#", "-") + ".md"
        (ROOT / c["brief_file"]).write_text(body); c["brief_sha256"] = v2.sha(body.encode())
        info = v2.classify(c["repo"], c["title"], body, c["outcome_note"])
        rows.append({"origin": c["origin"], "ref": c["ref"], "repo": c["repo"], "title": c["title"], "brief_file": c["brief_file"],
                     "brief_sha256": c["brief_sha256"], "waste_class": v2.waste_class(c["title"], c["attempt_outcomes"]), **info})
    counts = {}
    for r in rows: counts.setdefault(r["origin"], {}).setdefault(r["class"], 0); counts[r["origin"]][r["class"]] += 1
    out = {"schema": "fleet-mcp.population-inventory-c/v1", "amendment": "benchmark/population/amendment-2026-12-15-c.json",
           "amendment_sha256": v2.sha(AMEND.read_bytes()), "rule_c_py_sha256": v2.sha(Path(__file__).read_bytes()),
           "stats": stats, "mechanical_class_counts": counts, "rows": rows}
    (ROOT / "benchmark/population/inventory-c.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({"stats": stats, "counts": counts, "rows": len(rows)}, indent=1))

if __name__ == "__main__": main()
