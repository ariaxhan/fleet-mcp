"""Codex token, tool-call and cost capture (metrics.md sections M1, M2, M3, M8).

Input is the raw `codex exec --json` event stream archived per run. Nothing here invents a value:
a field that is absent in the raw stream is returned as None and flagged, never zero-filled.
"""
import json
import re

USAGE_FIELDS = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
                "output_tokens", "reasoning_output_tokens")
REQUIRED_FIELDS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")


def read_events(path):
    ev = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ev.append(json.loads(line))
            except json.JSONDecodeError:
                ev.append({"type": "_unparsed", "raw": line})
    return ev


def normalize_usage(u):
    """Disjoint components. Codex input_tokens is inclusive of cached input (verified by
    confirm-tokens against the pinned model: total_tokens == input_tokens + output_tokens).
    U = I - R - W, R = cached, W = cache write, O = output (reasoning output is a subset of O).
    T = U + R + W + O = I + O."""
    missing = [k for k in REQUIRED_FIELDS if k not in u]
    if missing:
        return {"ok": False, "missing": missing}
    I, R, O = u["input_tokens"], u["cached_input_tokens"], u["output_tokens"]
    W = u.get("cache_write_input_tokens", 0) or 0
    Uc = I - R - W
    if Uc < 0:
        return {"ok": False, "missing": [], "error": "cached plus cache-write exceeds input"}
    return {"ok": True, "uncached_input": Uc, "cache_read": R, "cache_write": W, "output": O,
            "reasoning_output": u["reasoning_output_tokens"], "total": Uc + R + W + O,
            "raw_input": I, "raw_output": O}


def usage_from_events(events):
    """Sum usage across turn.completed events (one per turn; all attempts inside one run archive)."""
    tot = {k: 0 for k in USAGE_FIELDS}
    seen = {k: False for k in USAGE_FIELDS}
    turns = 0
    for e in events:
        if e.get("type") == "turn.completed" and isinstance(e.get("usage"), dict):
            turns += 1
            for k in USAGE_FIELDS:
                if k in e["usage"]:
                    seen[k] = True
                    tot[k] += e["usage"][k]
    if turns == 0:
        return None, 0
    out = {k: tot[k] for k in USAGE_FIELDS if seen[k]}
    return out, turns


def cost_usd(norm, price):
    """Cost from tokens and the price record captured at run time. price: usd per 1M tokens for
    uncached_input, cache_read, cache_write (optional), output. Returns None if any needed price is absent."""
    if not norm or not norm.get("ok") or not price:
        return None
    need = {"uncached_input": "uncached_input_per_mtok", "cache_read": "cache_read_per_mtok",
            "output": "output_per_mtok"}
    for comp, key in need.items():
        if norm[comp] and key not in price:
            return None
    if norm["cache_write"] and "cache_write_per_mtok" not in price:
        return None
    g = lambda k: price.get(k, 0.0)
    return (norm["uncached_input"] * g("uncached_input_per_mtok") + norm["cache_read"] * g("cache_read_per_mtok")
            + norm["cache_write"] * g("cache_write_per_mtok") + norm["output"] * g("output_per_mtok")) / 1e6


SLEEP_RE = re.compile(r"(^|[;&|\s])sleep\s+\d")
STATE_RE = re.compile(r"(gh\s+(issue|pr|run)\s+(view|list|status|checks)|sqlite3\s|vaults\s+ctx|\bgh\s+api\b|git\s+status|wrangler\s+deployments)")
READ_RE = re.compile(r"(^|[;&|\s])(cat|sed\s+-n|head|tail|rg|grep|ls)\s")
VERIFY_RE = re.compile(r"(npm\s+(test|run\s+(test|check|build))|tsx\s+--test|pytest|playwright|tsc\b|verify)")
RENDER_RE = re.compile(r"(playwright|screenshot|chromium|render)")
AGENTDB_RE = re.compile(r"\bagentdb\s+(recall|learn)")


def _cmd(item):
    c = item.get("command")
    if isinstance(c, list):
        c = " ".join(c)
    return c or ""


def classify_command(cmd):
    cls = []
    if SLEEP_RE.search(cmd):
        cls.append("sleep")
    if STATE_RE.search(cmd):
        cls.append("state_check")
    if READ_RE.search(cmd):
        cls.append("read")
    if VERIFY_RE.search(cmd):
        cls.append("verification")
    if RENDER_RE.search(cmd):
        cls.append("render")
    if AGENTDB_RE.search(cmd):
        cls.append("recall")
    return cls or ["other"]


def tool_calls_from_events(events, server_name="fleet"):
    """Count completed tool items. Classes are not disjoint (a call may carry several); the
    per-class totals therefore may exceed the call total, and `total` is authoritative."""
    calls, by_type, by_class = [], {}, {}
    seen_norm = {}
    refetch = 0
    errors = 0
    for e in events:
        if e.get("type") != "item.completed":
            continue
        it = e.get("item", {})
        t = it.get("type")
        if t == "command_execution":
            cmd = _cmd(it)
            classes = classify_command(cmd)
            kind = "command"
            norm = re.sub(r"\s+", " ", cmd.strip())
            if "state_check" in classes or "read" in classes:
                seen_norm[norm] = seen_norm.get(norm, 0) + 1
                if seen_norm[norm] > 1:
                    classes.append("refetch")
                    refetch += 1
            failed = it.get("exit_code") not in (None, 0) or it.get("status") == "failed"
        elif t == "mcp_tool_call":
            kind = "mcp"
            classes = ["mcp_server" if it.get("server") == server_name else "mcp_other"]
            tool = it.get("tool", "")
            if tool in ("fleet_wait_for", "fleet_what_changed_since", "fleet_get_flight", "fleet_list_flights",
                        "fleet_get_job", "fleet_list_jobs", "issue_get", "issue_list", "pr_get", "pr_list"):
                classes.append("state_check")
            if tool.startswith("recall_"):
                classes.append("recall")
            failed = it.get("status") == "failed" or bool(it.get("error"))
        else:
            continue
        by_type[kind] = by_type.get(kind, 0) + 1
        for c in classes:
            by_class[c] = by_class.get(c, 0) + 1
        errors += 1 if failed else 0
        calls.append({"kind": kind, "classes": classes, "failed": failed,
                      "server": it.get("server"), "tool": it.get("tool")})
    return {"total": len(calls), "by_type": by_type, "by_class": by_class, "failed": errors,
            "mcp_server_calls": by_class.get("mcp_server", 0), "refetch": refetch}


def confirm_token_fields(events, rollout_events=None, pinned_model=None):
    """Confirm token fields exist and reconcile, for the pinned model. Returns a receipt dict.
    The exec stream has no model field, so the model is read from a session rollout turn_context
    when supplied; if absent the model confirmation is reported as unverified, not assumed."""
    usage, turns = usage_from_events(events)
    receipt = {"turn_completed_events": turns, "fields_present": sorted(usage) if usage else [],
               "required_fields": list(REQUIRED_FIELDS)}
    norm = normalize_usage(usage) if usage else {"ok": False, "missing": list(REQUIRED_FIELDS)}
    receipt["normalized"] = norm
    receipt["fields_ok"] = bool(norm.get("ok"))
    model = None
    rollout_total = None
    for r in rollout_events or []:
        if r.get("type") == "turn_context":
            model = r.get("model") or (r.get("payload") or {}).get("model")
        if r.get("type") == "token_count":
            rollout_total = (r.get("info") or {}).get("total_token_usage", {}).get("total_tokens")
    receipt["model_observed"] = model
    receipt["model_matches_pinned"] = (model == pinned_model) if (model and pinned_model) else None
    receipt["rollout_total_tokens"] = rollout_total
    receipt["reconciles"] = (rollout_total == norm.get("total")) if (rollout_total is not None and norm.get("ok")) else None
    receipt["confirmed"] = bool(receipt["fields_ok"] and receipt["model_matches_pinned"] and receipt["reconciles"])
    return receipt
