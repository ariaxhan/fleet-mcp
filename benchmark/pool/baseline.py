#!/usr/bin/env python3.12
"""Step 3 (fleet-mcp#28): measure personal-project baseline waste on the drawn pool, before preregistration.

Reads benchmark/tasks/pool.json and the surviving runner attempt logs (agent.log) for each pool task.
Only Codex logs carry a per-command trace (item.completed / command_execution); Claude logs hold a
final result record only, and many attempt directories were offloaded or deleted. Those attempts are
reported as NOT MEASURABLE with counts, never imputed. Every rate gives numerator and denominator.
Avoidability is not proven: counts measure repetition, not necessity (PRD Section 1.2).
Output: benchmark/data/baseline-waste.json (per-task rows + pooled rates) and baseline-waste.md.
"""
import json, os, re, shlex, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
READ = re.compile(r"\b(?:cat|sed -n '[^']*'|head(?: -n? ?\d+)?|tail(?: -n? ?\d+)?|nl(?: -ba)?|bat)\s+((?:[~/.\w][^\s;|&<>'\"]*))")
SLEEP = re.compile(r"(?:^|[\s;&|(])sleep\s+\d")
POLL = re.compile(r"vaults ctx\b|vaults wait\b|hcom listen|wait_agent|codex-lane await|fleet_wait_for|gh (?:issue|pr) (?:view|list|status|checks)")
GH = re.compile(r"(?:^|[\s;&|(])gh\s")
RECALL = re.compile(r"agentdb recall|recall_query")

def inner(cmd):
    m = re.match(r"^/bin/(?:zsh|bash) -lc (.*)$", cmd, re.S)
    if m:
        try: return shlex.split(m.group(1))[0]
        except Exception: return m.group(1)
    return cmd

def norm(c): return re.sub(r"\s+", " ", c.strip())

def measure(log):
    cmds = []
    with open(log, errors="replace") as f:
        for line in f:
            if '"command_execution"' not in line or '"item.completed"' not in line: continue
            try: j = json.loads(line)
            except Exception: continue
            it = j.get("item", {})
            if it.get("type") == "command_execution": cmds.append(norm(inner(it.get("command", ""))))
    rc = collections.Counter(cmds)
    reads = collections.Counter(p for c in cmds for p in READ.findall(c))
    return {"commands": len(cmds), "repeat_commands_extra": sum(v - 1 for v in rc.values() if v > 1),
            "file_reads": sum(reads.values()), "file_rereads_extra": sum(v - 1 for v in reads.values() if v > 1),
            "sleep_commands": sum(1 for c in cmds if SLEEP.search(c)),
            "poll_commands": sum(1 for c in cmds if POLL.search(c)),
            "gh_commands": sum(1 for c in cmds if GH.search(c)),
            "recall_commands": sum(1 for c in cmds if RECALL.search(c))}

def kind(log):
    with open(log, errors="replace") as f: l = f.readline()
    try: t = json.loads(l).get("type", "")
    except Exception: return "unparsed"
    return {"thread.started": "codex", "result": "claude-result-only"}.get(t, "unparsed")

def main():
    pool = json.loads((ROOT / "benchmark/tasks/pool.json").read_text())
    cand = {c["ref"]: c for c in json.loads((ROOT / "benchmark/tasks/candidates.json").read_text())["candidates"]}
    rows, att = [], collections.Counter()
    keys = ["commands", "repeat_commands_extra", "file_reads", "file_rereads_extra", "sleep_commands", "poll_commands", "gh_commands", "recall_commands"]
    for t in pool["tasks"]:
        outs = t["attempt_outcomes"]
        row = {"ref": t["ref"], "role": t["role"], "waste_class": t["waste_class"], "attempts": len(outs),
               "nondone_attempts": sum(1 for o in outs if o != "done"), "log_attempts": collections.Counter(), "trace": None}
        agg = collections.Counter()
        for d in cand[t["ref"]]["log_dirs"]:
            log = Path(d) / "agent.log"
            if not log.exists(): row["log_attempts"]["missing"] += 1; continue
            k = kind(log); row["log_attempts"][k] += 1
            if k == "codex":
                for a, b in measure(log).items(): agg[a] += b
        if row["log_attempts"].get("codex"): row["trace"] = {k: agg[k] for k in keys}
        row["log_attempts"] = dict(row["log_attempts"]); att.update(row["log_attempts"])
        rows.append(row)
    def pooled(sel):
        tr = [r for r in sel if r["trace"]]
        s = {k: sum(r["trace"][k] for r in tr) for k in keys}
        n = len(sel)
        return {"tasks": n, "tasks_with_codex_trace": len(tr), "totals": s,
                "tasks_with_recall_command": sum(1 for r in tr if r["trace"]["recall_commands"] > 0),
                "tasks_with_sleep_command": sum(1 for r in tr if r["trace"]["sleep_commands"] > 0),
                "rereads_per_read": [s["file_rereads_extra"], s["file_reads"]],
                "repeat_commands_per_command": [s["repeat_commands_extra"], s["commands"]],
                "sleep_per_command": [s["sleep_commands"], s["commands"]],
                "poll_per_command": [s["poll_commands"], s["commands"]],
                "tasks_with_multiple_attempts": [sum(1 for r in sel if r["attempts"] >= 2), n],
                "nondone_attempts_per_attempt": [sum(r["nondone_attempts"] for r in sel), sum(r["attempts"] for r in sel)]}
    out = {"schema": "fleet-mcp.baseline-waste/v1", "pool_sha256_note": "computed from benchmark/tasks/pool.json at seed %d" % pool["seed"],
           "attempt_log_availability": dict(att),
           "overall": pooled(rows), "by_role": {r: pooled([x for x in rows if x["role"] == r]) for r in ("pilot", "confirmatory")},
           "by_class": {c: pooled([x for x in rows if x["waste_class"] == c]) for c in pool["population_by_class"]},
           "limits": ["Only Codex attempt logs carry a command trace; Claude logs are result-only and are NOT MEASURABLE for repeat reads, polling, sleeps and recall.",
                      "Many attempt log directories were offloaded or deleted; those attempts are counted as missing, not imputed.",
                      "Counts measure repetition, not necessity: avoidability is bounded, not proven (PRD Section 1.2).",
                      "Read detection matches cat/sed -n/head/tail/nl/bat of a path; reads by other tools are not counted (lower bound).",
                      "Attempts per task and non-done attempts come from the runner ledger and cover every pool task."],
           "tasks": rows}
    (ROOT / "benchmark/data").mkdir(exist_ok=True)
    (ROOT / "benchmark/data/baseline-waste.json").write_text(json.dumps(out, indent=1) + "\n")
    o = out["overall"]
    def r(p): return f"{p[0]}/{p[1]}" + (f" = {100*p[0]/p[1]:.1f}%" if p[1] else " (undefined, denominator 0)")
    md = ["# Personal-project baseline waste on the task pool (fleet-mcp#28)", "",
          "Source: `benchmark/data/baseline-waste.json`, produced by `benchmark/pool/baseline.py` from `benchmark/tasks/pool.json` and the runner attempt logs. Measured before preregistration. Counts measure repetition, not proven avoidability.", "",
          f"Attempt log availability (all pool attempts): {out['attempt_log_availability']}", "",
          "| Slice | Tasks | Tasks with Codex trace | Extra file re-reads / reads | Extra repeat commands / commands | Sleep commands / commands | Poll commands / commands | Tasks with recall | Tasks with sleep | Multi-attempt tasks | Non-done / all attempts |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, p in [("overall", o)] + [(f"role {k}", v) for k, v in out["by_role"].items()] + [(f"class {k}", v) for k, v in out["by_class"].items()]:
        md.append(f"| {name} | {p['tasks']} | {p['tasks_with_codex_trace']} | {r(p['rereads_per_read'])} | {r(p['repeat_commands_per_command'])} | {r(p['sleep_per_command'])} | {r(p['poll_per_command'])} | {p['tasks_with_recall_command']}/{p['tasks_with_codex_trace']} | {p['tasks_with_sleep_command']}/{p['tasks_with_codex_trace']} | {r(p['tasks_with_multiple_attempts'])} | {r(p['nondone_attempts_per_attempt'])} |")
    md += ["", "## Limits", ""] + ["- " + l for l in out["limits"]]
    (ROOT / "benchmark/data/baseline-waste.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
main()
