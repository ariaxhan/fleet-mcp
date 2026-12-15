#!/usr/bin/env python3.12
"""Population amendment 2026-12-15 (fleet-mcp#60): build the versioned candidate inventory.

Reads the runner ledger read-only, fetches new briefs with gh (personal repos only), checks outcome
commits in canonical personal checkouts (read-only git object and diff-name queries, no blob reads),
and classifies every original and new candidate with the one frozen rule in amendment-2026-12-15.json.
Chooses nothing: no draw happens here. Output: benchmark/population/inventory-v1.json and
benchmark/population/briefs/ (new briefs only; original briefs are never touched).
"""
import json, re, sqlite3, subprocess, hashlib, datetime, concurrent.futures as cf
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AMEND = ROOT / "benchmark/population/amendment-2026-12-15.json"
DB = Path.home() / "Library/Application Support/runner/runner.sqlite"
SRC = Path("/Users/slowember/VaultsInternal/CodingVault")
SNAP_EPOCH, CUTOFF_EPOCH = 1797131377, 1797292800
COMMIT = re.compile(r"commit ([0-9a-f]{7,40})")
LIVE_MARKERS = re.compile("|".join([
    r"log ?in\b|login|credential|oauth|password|token|api key|keychain|secret",
    r"instagram|twitter|tweet|post(?:ing)? to|publish|send (?:an? )?(?:email|message|dm|text)|imessage|sms|telegram|slack|discord|voice",
    r"testflight|app store|device|iphone|simulator acceptance|physical",
    r"offload|disk|volume|storage|rsync|\bdf\b|free space|backup",
    r"launchd|launchctl|plist|\bcron\b|crontab|runner[- ]|watchdog|self-heal|daemon|process|quarantine|heartbeat|doctor",
    r"deploy|production|prod\b|cloudflare|wrangler|\bd1\b|\bkv\b|\br2\b|render\.com|vercel|worker|dns|domain",
    r"gh (?:issue|pr)|github issue|issue(?:s)? (?:body|label|dedup)|pull request|\bpr\b|label|intake|reopen|requeue|re-queue|verification (?:fails|tool)",
    r"payment|stripe|billing|invoice|money|purchase",
    r"muse|inbox|ssh\b|tunnel|\bvm\b|tailscale",
    r"audition|trial:|benchmark(?:ing)? (?:model|hardware)|ollama|mlx|gpu|llama\.cpp",
    r"granola|calendar|gmail|google|notion|linear",
]), re.I)
TREATMENT = re.compile(r"fleet[- ]mcp|agentdb|recall (?:store|query|tool)|\bfleet_|issue context|mcp server", re.I)
TBS = re.compile(r"\btbs\b|thinking[- ]brain|tradition|teaching mcp|\blessons?\b|bwon|caleb|homeclass", re.I)
POLLING = re.compile(r"self-heal|watchdog|deploy-parity|doctor|health check|receipt|storm|stale|unblock|dependency|queue|\bwait|disk|ollama|cron|schedule", re.I)
REFERENCE = re.compile(r"\bwrite\b|\bdocs?\b|runbook|inventory|document|brief|exemplar|readme|guide|plan|report|summary|audit", re.I)

def sha(b): return hashlib.sha256(b).hexdigest()

def git(repo, *a):
    base = Path("/Users/slowember/VaultsInternal") if repo == "ariaxhan/Vaults" else SRC / repo.split("/")[1]
    r = subprocess.run(["git", "-C", str(base), *a], capture_output=True, text=True, timeout=60)
    return r.stdout.strip() if r.returncode == 0 else None

def waste_class(title, outs):
    nd = sum(1 for o in outs if o != "done") if outs and outs[-1] == "done" else 0
    if nd >= 2: return "continuity"
    if POLLING.search(title): return "polling"
    if REFERENCE.search(title): return "reference"
    return "reexecution"

def classify(repo, title, brief, note):
    hits = sorted({m.group(0).lower() for m in LIVE_MARKERS.finditer(title + "\n" + brief)})
    commits = COMMIT.findall(note)
    info = {"live_marker_hits": hits, "outcome_commits": []}
    for c in dict.fromkeys(commits):
        full = git(repo, "rev-parse", "--verify", c + "^{commit}")
        parent = git(repo, "rev-parse", "--verify", c + "^") if full else None
        files = (git(repo, "diff", "--name-only", parent, full) or "").splitlines() if parent else []
        info["outcome_commits"].append({"commit": full, "short": c, "parent": parent, "changed_files": len(files), "changed_file_names": files[:30],
                                        "repo_in_canonical_checkout": full is not None})
    ok = [c for c in info["outcome_commits"] if c["commit"] and c["parent"] and c["changed_files"] > 0]
    if repo == "ariaxhan/fleet-mcp" or TREATMENT.search(title + "\n" + brief): cls = "treatment_building"
    elif not ok: cls = "unrecoverable"
    elif hits: cls = "unsafe_live_effect"
    else: cls = "safe_exact_candidate"
    info["class"] = cls
    return info

def fetch(ref):
    repo, n = ref.split("#")
    r = subprocess.run(["gh", "api", f"repos/{repo}/issues/{n}", "--jq", ".body"], capture_output=True, text=True, timeout=60)
    return ref, (r.stdout if r.returncode == 0 else None)

def repo_dir(repo):
    return Path("/Users/slowember/VaultsInternal") if repo == "ariaxhan/Vaults" else SRC / repo.split("/")[1]

def source_b(allow, taken, stats):
    """Closed completed issues of the allowlist repos with a reference commit in the canonical checkout."""
    cutoff = datetime.datetime.fromtimestamp(CUTOFF_EPOCH, datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    out = []
    for repo in sorted(allow):
        r = subprocess.run(["gh", "api", "--paginate", f"repos/{repo}/issues?state=closed&per_page=100", "--jq",
                            '.[] | select(.pull_request|not) | select(.state_reason=="completed") | {n:.number,t:.title,b:.body,c:.created_at,x:.closed_at}'],
                           capture_output=True, text=True, timeout=900)
        issues = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
        log = subprocess.run(["git", "-C", str(repo_dir(repo)), "log", "--all", "--format=%H%x09%aI%x09%s"], capture_output=True, text=True).stdout.splitlines()
        commits = [l.split("\t", 2) for l in log if l.count("\t") >= 2]
        for i in issues:
            ref = f"{repo}#{i['n']}"
            stats["source_b_closed_completed_issues"] = stats.get("source_b_closed_completed_issues", 0) + 1
            if ref in taken: stats["source_b_already_in_frame"] = stats.get("source_b_already_in_frame", 0) + 1; continue
            if i["x"] > cutoff: stats["source_b_after_cutoff"] = stats.get("source_b_after_cutoff", 0) + 1; continue
            pat = re.compile(rf"(?:(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+(?:[\w./-]+)?#{i['n']}\b)|(?<![\w/])#{i['n']}(?!\d)", re.I)
            hits = [c for c in commits if c[1] >= i["c"] and pat.search(c[2])]
            if not hits: stats["source_b_no_reference_commit"] = stats.get("source_b_no_reference_commit", 0) + 1; continue
            if TBS.search(i["t"]): stats["source_b_tbs_title"] = stats.get("source_b_tbs_title", 0) + 1; continue
            if not (i["b"] or "").strip(): stats["source_b_no_brief"] = stats.get("source_b_no_brief", 0) + 1; continue
            if TBS.search(i["b"]): stats["source_b_tbs_brief"] = stats.get("source_b_tbs_brief", 0) + 1; continue
            hits.sort(key=lambda c: c[1])
            out.append({"ref": ref, "repo": repo, "title": i["t"], "body": i["b"], "attempt_outcomes": ["done"],
                        "outcome_note": f"commit {hits[-1][0]} (source B reference commit)", "origin": "new_issue"})
    return out

def main():
    amend = json.loads(AMEND.read_text())
    allow = set(amend["frame_expansion"]["repo_allowlist_unchanged"])
    cj = json.loads((ROOT / "benchmark/tasks/candidates.json").read_text())
    old = {c["ref"]: c for c in cj["candidates"]}
    db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    new, stats = [], {"ledger_done_allowlist_not_original": 0, "not_in_new_window": 0, "excluded_tbs_title": 0,
                      "excluded_no_commit_outcome": 0, "excluded_tbs_brief": 0, "excluded_no_brief": 0}
    q = "select id,repo,ref,title,note from tasks where state='done' order by ref"
    for tid, repo, ref, title, note in db.execute(q):
        if repo not in allow or ref in old: continue
        stats["ledger_done_allowlist_not_original"] += 1
        e = db.execute("select max(ended) from attempts where task_id=? and outcome='done'", (tid,)).fetchone()[0]
        if not e or not (SNAP_EPOCH < e <= CUTOFF_EPOCH): stats["not_in_new_window"] += 1; continue
        if TBS.search(title): stats["excluded_tbs_title"] += 1; continue
        if not COMMIT.search(note): stats["excluded_no_commit_outcome"] += 1; continue
        outs = [r[0] or "" for r in db.execute("select outcome from attempts where task_id=? order by id", (tid,))]
        new.append({"ref": ref, "repo": repo, "title": title, "outcome_note": note[:400], "attempt_outcomes": outs, "done_ended_epoch": e})
    bdir = ROOT / "benchmark/population/briefs"; bdir.mkdir(exist_ok=True)
    kept = []
    taken = set(old) | {c["ref"] for c in new}
    bnew = source_b(allow - {"ariaxhan/fleet-mcp"}, taken, stats)
    with cf.ThreadPoolExecutor(8) as ex:
        for ref, body in ex.map(fetch, [c["ref"] for c in new]):
            c = next(x for x in new if x["ref"] == ref)
            if not body or not body.strip(): stats["excluded_no_brief"] += 1; continue
            if TBS.search(body): stats["excluded_tbs_brief"] += 1; continue
            c["brief_sha256"] = sha(body.encode())
            c["brief_file"] = "benchmark/population/briefs/" + ref.replace("/", "_").replace("#", "-") + ".md"
            (ROOT / c["brief_file"]).write_text(body)
            kept.append(c)
    for c in bnew:
        c["brief_sha256"] = sha(c["body"].encode())
        c["brief_file"] = "benchmark/population/briefs/" + c["ref"].replace("/", "_").replace("#", "-") + ".md"
        (ROOT / c["brief_file"]).write_text(c["body"]); del c["body"]
    rows = []
    for origin, lst in (("original", [old[k] for k in sorted(old)]), ("new_ledger", sorted(kept, key=lambda c: c["ref"])), ("new_issue", sorted(bnew, key=lambda c: c["ref"]))):
        for c in lst:
            if origin == "original":
                bf = ROOT / "benchmark/tasks/briefs" / (c["ref"].replace("/", "_").replace("#", "-") + ".md")
                assert sha(bf.read_bytes()) == c["brief_sha256"]
                brief_file = str(bf.relative_to(ROOT))
            else:
                bf = ROOT / c["brief_file"]; brief_file = c["brief_file"]
            brief = bf.read_text()
            info = classify(c["repo"], c["title"], brief, c["outcome_note"])
            rows.append({"origin": origin, "ref": c["ref"], "repo": c["repo"], "title": c["title"], "brief_file": brief_file,
                         "brief_sha256": c["brief_sha256"], "waste_class": waste_class(c["title"], c["attempt_outcomes"]),
                         **info})
    summ = {}
    for r in rows:
        summ.setdefault(r["origin"], {}).setdefault(r["class"], 0); summ[r["origin"]][r["class"]] += 1
    safe = [r for r in rows if r["class"] == "safe_exact_candidate"]
    out = {"schema": "fleet-mcp.population-inventory/v1", "amendment": "benchmark/population/amendment-2026-12-15.json",
           "amendment_sha256": sha(AMEND.read_bytes()), "rule_v2_py_sha256": sha(Path(__file__).read_bytes()),
           "original_candidates_sha256": sha((ROOT / "benchmark/tasks/candidates.json").read_bytes()),
           "original_pool_sha256": sha((ROOT / "benchmark/tasks/pool.json").read_bytes()),
           "new_row_stats": stats, "mechanical_class_counts": summ, "mechanical_safe_total": len(safe),
           "mechanical_safe_by_waste_class": {k: sum(1 for r in safe if r["waste_class"] == k) for k in ("continuity", "polling", "reference", "reexecution")},
           "required": 60, "status": "mechanical pre-review inventory; safe_exact_candidate is not yet independently reviewed and is not an executable manifest",
           "rows": rows}
    (ROOT / "benchmark/population/inventory-v1.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in ("new_row_stats", "mechanical_class_counts", "mechanical_safe_total", "mechanical_safe_by_waste_class")}, indent=1))

if __name__ == "__main__": main()
