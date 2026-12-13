#!/usr/bin/env python3.12
"""Step 1 of the task-pool build (fleet-mcp#28): freeze the eligible candidate set.

Reads the runner's task ledger read-only, applies the eligibility rule, fetches each
candidate's issue body (the recorded brief) with gh, and writes
benchmark/tasks/candidates.json and benchmark/tasks/briefs/<repo>#<n>.md.
Nothing here chooses tasks; choosing happens only in draw.py from the seed.
No TBS data: TBS repos are never queried; candidate titles and briefs matching the
TBS pattern are excluded and counted.
"""
import json, os, re, sqlite3, subprocess, sys, hashlib, concurrent.futures as cf
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DB = Path.home() / "Library/Application Support/runner/runner.sqlite"
PERSONAL = {"ariaxhan/nexus-office", "ariaxhan/Vaults", "ariaxhan/kernel-claude", "ariaxhan/our4cuts",
            "ariaxhan/paper-rooms", "ariaxhan/llm-bench", "ariaxhan/oss-contrib",
            "ariaxhan/modelmind", "ariaxhan/model-familiarity-engine"}
# fleet-mcp itself is excluded: its tasks build the treatment, so they cannot be control or held-out work.
TBS = re.compile(r"\btbs\b|thinking[- ]brain|tradition[- ]harness|teaching mcp|\blessons?\b|bwon|caleb|homeclass", re.I)
COMMIT = re.compile(r"commit [0-9a-f]{7,40}")

def fetch(ref):
    repo, n = ref.split("#")
    r = subprocess.run(["gh", "api", f"repos/{repo}/issues/{n}", "--jq", ".body"],
                       capture_output=True, text=True, timeout=60)
    return ref, (r.stdout if r.returncode == 0 else None), r.stderr.strip()[:120]

def main():
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    stats = {"done_tasks_in_personal_repos": 0, "excluded_tbs_title": 0, "excluded_no_commit_outcome": 0,
             "excluded_tbs_brief": 0, "excluded_no_brief": 0}
    cands = []
    for tid, repo, ref, title, note, attempts in db.execute(
            "select id,repo,ref,title,note,attempts from tasks where state='done' order by ref"):
        if repo not in PERSONAL:
            continue
        stats["done_tasks_in_personal_repos"] += 1
        if TBS.search(title):
            stats["excluded_tbs_title"] += 1; continue
        if not COMMIT.search(note):
            stats["excluded_no_commit_outcome"] += 1; continue
        outs = [r[0] or "" for r in db.execute("select outcome from attempts where task_id=? order by id", (tid,))]
        cands.append({"ref": ref, "repo": repo, "title": title, "outcome_note": note[:400],
                      "attempt_outcomes": outs, "log_dirs": [os.path.dirname(r[0]) for r in db.execute(
                          "select log_path from attempts where task_id=? order by id", (tid,))]})
    briefs = ROOT / "benchmark/tasks/briefs"
    kept = []
    with cf.ThreadPoolExecutor(8) as ex:
        for ref, body, err in ex.map(fetch, [c["ref"] for c in cands]):
            c = next(x for x in cands if x["ref"] == ref)
            if not body or not body.strip():
                stats["excluded_no_brief"] += 1; continue
            if TBS.search(body):
                stats["excluded_tbs_brief"] += 1; continue
            c["brief_sha256"] = hashlib.sha256(body.encode()).hexdigest()
            (briefs / (ref.replace("/", "_").replace("#", "-") + ".md")).write_text(body)
            kept.append(c)
    kept.sort(key=lambda c: c["ref"])
    out = {"schema": "fleet-mcp.pool-candidates/v1", "source": "runner.sqlite tasks state=done, read-only",
           "eligibility": "state done; repo in personal allowlist; fleet-mcp excluded; no TBS pattern in title or brief; outcome note records a commit; brief body retrievable and non-empty",
           "personal_repos": sorted(PERSONAL), "tbs_pattern": TBS.pattern, "stats": stats, "n_eligible": len(kept), "candidates": kept}
    (ROOT / "benchmark/tasks/candidates.json").write_text(json.dumps(out, indent=1) + "\n")
    print(stats, "eligible", len(kept))

main()
