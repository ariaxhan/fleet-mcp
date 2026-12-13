"""Shared library for replays R1-R7 (PRD Section 8.3).

Every replay result is a MECHANISM UPPER BOUND, not a measured saving: it
assumes each repeated fetch, read or check was avoidable. Replays report counts
only (calls, bytes, invocations); no wall-clock.

Scope (PRD Section 0): a session is in scope only if its cwd is under an
allowlisted personal-project repo AND its raw text carries none of the excluded
domain markers. Sessions whose scope cannot be established are excluded. The
marker test is a pass/fail string match; excluded content is never stored,
quoted or emitted, only counted.
"""
import glob, hashlib, json, os, re, sys

HOME = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EVID = os.path.join(ROOT, "docs", "spike", "evidence")
OUT = os.path.join(ROOT, "benchmark", "replays", "results")

LABEL = ("MECHANISM UPPER BOUND: assumes every repeated fetch/read/check was "
         "avoidable; necessity is not provable from transcripts. Not a measured "
         "agent saving. Only the agent experiment can show agents get faster or cheaper. "
         "Counts only; no wall-clock.")

ALLOW_CWD = re.compile(r"/(fleet-mcp|kernel-claude|llm-bench|model-familiarity-engine|runner-sdk)(/|$)")
# excluded-domain markers (Section 0). Pass/fail only; matches are never emitted.
EXCLUDE = re.compile(rb"\btbs\b|tbs-|teaching[-_ ]?mcp|homeclass|tutor[-_ ]launch", re.I)

CODEX_ROOT = os.path.join(HOME, ".codex", "sessions")
CLAUDE_ROOT = os.path.join(HOME, ".claude", "projects")
CLAUDE_DIRS = ["fleet-mcp", "kernel-claude", "llm-bench", "model-familiarity-engine", "runner-sdk"]


def sha(b):
    if isinstance(b, str):
        b = b.encode()
    return hashlib.sha256(b).hexdigest()


def _first_cwd(path, kind):
    try:
        with open(path, "rb") as f:
            for i, line in enumerate(f):
                if i > 40:
                    break
                try:
                    j = json.loads(line)
                except Exception:
                    continue
                if kind == "codex":
                    c = (j.get("payload") or {}).get("cwd")
                else:
                    c = j.get("cwd")
                if c:
                    return c
    except Exception:
        pass
    return ""


def discover():
    cands = [("codex", p) for p in glob.glob(CODEX_ROOT + "/**/*.jsonl", recursive=True)]
    for d in glob.glob(CLAUDE_ROOT + "/*"):
        base = os.path.basename(d)
        if any(base.endswith("-" + n) for n in CLAUDE_DIRS):
            cands += [("claude", p) for p in glob.glob(d + "/**/*.jsonl", recursive=True)]
    return sorted(cands, key=lambda x: x[1])


def scoped_sessions():
    """Return (in_scope list[(kind,path)], scope_record)."""
    ins, rec = [], {"considered": 0, "cwd_not_allowlisted": 0, "excluded_marker": 0, "unknown_cwd": 0, "in_scope": 0}
    for kind, p in discover():
        rec["considered"] += 1
        cwd = _first_cwd(p, kind)
        if not cwd:
            rec["unknown_cwd"] += 1
            continue
        if not ALLOW_CWD.search(cwd):
            rec["cwd_not_allowlisted"] += 1
            continue
        with open(p, "rb") as f:
            if EXCLUDE.search(f.read()):
                rec["excluded_marker"] += 1
                continue
        rec["in_scope"] += 1
        ins.append((kind, p))
    rec["rule"] = ("cwd under allowlisted personal repos (fleet-mcp, kernel-claude, llm-bench, "
                   "model-familiarity-engine, runner-sdk) and no excluded-domain marker in raw text; "
                   "unknown cwd excluded; baseline-report sessions not rebuildable from the repo are "
                   "replaced by these personal-project transcripts of the same waste class")
    rec["in_scope_sessions"] = [sha(p)[:16] + ":" + kind for kind, p in ins]
    rec["in_scope_input_sha256"] = sha("\n".join(sorted(sha(open(p, "rb").read()) for _, p in ins)))
    return ins, rec


def _txt(x):
    if isinstance(x, str):
        return x
    if isinstance(x, list):
        return "".join(_txt(i.get("text", "") if isinstance(i, dict) and "text" in i else (i if isinstance(i, str) else json.dumps(i))) for i in x)
    return json.dumps(x) if x is not None else ""


def events(kind, path):
    """Normalized events: dict(kind in {user,call,out}, name, cmd, text, id)."""
    sid = sha(path)[:12]
    pend = {}
    with open(path, "rb") as f:
        for line in f:
            try:
                j = json.loads(line)
            except Exception:
                continue
            if kind == "claude":
                m = j.get("message") or {}
                c = m.get("content")
                if j.get("type") == "user" and isinstance(c, str) and not j.get("isSidechain"):
                    yield dict(sid=sid, k="user", text=c)
                elif isinstance(c, list):
                    for b in c:
                        if not isinstance(b, dict):
                            continue
                        if b.get("type") == "text" and j.get("type") == "user":
                            yield dict(sid=sid, k="user", text=b.get("text", ""))
                        elif b.get("type") == "tool_use":
                            inp = b.get("input") or {}
                            cmd = inp.get("command") or inp.get("file_path") or inp.get("path") or ""
                            yield dict(sid=sid, k="call", name=b.get("name", ""), cmd=str(cmd), id=b.get("id"), args=json.dumps(inp))
                        elif b.get("type") == "tool_result":
                            yield dict(sid=sid, k="out", id=b.get("tool_use_id"), text=_txt(b.get("content")))
            else:
                p = j.get("payload") or {}
                t = p.get("type")
                if j.get("type") == "event_msg" and t == "user_message":
                    yield dict(sid=sid, k="user", text=p.get("message", ""))
                elif j.get("type") == "response_item" and t in ("function_call", "custom_tool_call"):
                    raw = p.get("arguments") or p.get("input") or ""
                    cmd = raw
                    try:
                        a = json.loads(raw)
                        if isinstance(a, dict):
                            cmd = a.get("cmd") or a.get("command") or raw
                            if isinstance(cmd, list):
                                cmd = " ".join(cmd)
                    except Exception:
                        pass
                    yield dict(sid=sid, k="call", name=p.get("name", ""), cmd=str(cmd), id=p.get("call_id"), args=str(raw))
                elif j.get("type") == "response_item" and t in ("function_call_output", "custom_tool_call_output"):
                    yield dict(sid=sid, k="out", id=p.get("call_id"), text=_txt(p.get("output")))


def schema_overhead():
    """Measured schema overhead from spike evidence (exact, recomputed)."""
    def inp(name):
        for l in open(os.path.join(EVID, name)):
            j = json.loads(l)
            if j.get("type") == "turn.completed":
                return j["usage"]["input_tokens"]
    e, s = inp("schema-final-empty.jsonl"), inp("schema-final-schemas.jsonl")
    tools = json.load(open(os.path.join(EVID, "tool-schemas-final.json")))
    per = {t["name"]: len(json.dumps(t, separators=(",", ":"))) for t in tools}
    return dict(
        input_tokens_empty=e, input_tokens_with_schemas=s, schema_delta_input_tokens=s - e,
        tool_count=len(tools), schema_bytes_total=sum(per.values()), schema_bytes_by_tool=per,
        source="docs/spike/evidence/schema-final-empty.jsonl, schema-final-schemas.jsonl, tool-schemas-final.json",
        caveat="spike 10-tool set only; full-v1 schemas (handoff, brief, verify, render) are not built (G2 open), so full-v1 overhead is UNPROVEN and larger")


def save(name, result):
    os.makedirs(OUT, exist_ok=True)
    result["label"] = LABEL
    result["schema_overhead"] = schema_overhead()
    result["accounting_note"] = ("with-side total = reference/call bytes + tool output bytes + schema overhead "
                                 "(counted once per session that uses the server). Moving a block from a prompt "
                                 "into a tool response is not a saving; conservative_* fields count fetched bytes in full.")
    p = os.path.join(OUT, name + ".json")
    with open(p, "w") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({k: v for k, v in result.items() if k not in ("schema_overhead", "scope")}, indent=2, sort_keys=True))
    print("wrote", p, file=sys.stderr)


def is_gh_issue(cmd):
    m = re.search(r"\bgh\s+issue\s+(view|list)\b", cmd)
    return m


WRITE_RE = re.compile(r"\bsed\s+-i|\bapply_patch\b|\bgit\s+(commit|checkout|merge|rebase|pull)\b|>\s*\S|\btee\b|\bmv\b|\bcp\b|\bnpm\s+(install|i)\b")
WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", "apply_patch"}


def session_calls(kind, path):
    """List of call dicts in order: sid, i, name, cmd, out_bytes, out_sha, wrote(bool)."""
    outs, calls, users = {}, [], []
    for e in events(kind, path):
        if e["k"] == "out" and e.get("id"):
            outs[e["id"]] = e["text"]
        elif e["k"] == "call":
            calls.append(e)
        elif e["k"] == "user":
            users.append(e["text"])
    res = []
    for i, c in enumerate(calls):
        o = outs.get(c.get("id"), "")
        wrote = c["name"] in WRITE_TOOLS or bool(WRITE_RE.search(c["cmd"])) and c["name"] not in ("Read", "Grep", "Glob")
        res.append(dict(sid=c["sid"], i=i, name=c["name"], cmd=c["cmd"], out_bytes=len(o.encode()),
                        out_sha=sha(o), args_bytes=len(c.get("args", "").encode()), wrote=wrote))
    return res, users


def pct(a, b):
    return None if not b else round(100.0 * a / b, 4)
