#!/usr/bin/env python3.12
"""Prelaunch isolation proof for bench-prereg-v2 (fleet-mcp#62). Launches no benchmark task.

For each arm it renders, with the pinned config and a private CODEX_HOME:
  1. `codex mcp list --json` (control must list none; treatment exactly the loopback fleet server with the frozen tool list),
  2. `codex debug prompt-input` (no network): no skills block, no global AGENTS.md, no plugin advert,
  3. optionally (--canary) one tool-free model call ("reply OK", empty directory, control configuration) with stderr
     captured and lsof sampling of remote peers, to show no unrelated upstream MCP startup connection occurs.
     --contrast repeats the canary with only the old pin (--ignore-user-config only, same private home) for comparison.
The model-provider transport is required and is expected in the peer list.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import outcome  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, "../.."))
BAD = re.compile(r"(?i)canva|rmcp|mcp.*(startup|auth)|AuthRequired|invalid_token|connector|plugin")


def peers(pid):
    p = subprocess.run(["lsof", "-nP", "-i", "-a", "-p", str(pid)], capture_output=True, text=True)
    return {m for m in re.findall(r"->([^\s]+)", p.stdout)}


def canary(argv, env, cwd, timeout=180):
    seen, t0 = set(), time.time()
    with tempfile.TemporaryFile("w+") as err, tempfile.TemporaryFile("w+") as out:
        p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=out, stderr=err, env=env, cwd=cwd, text=True)
        p.stdin.write("Reply with exactly: OK\n")
        p.stdin.close()
        while p.poll() is None and time.time() - t0 < timeout:
            seen |= peers(p.pid)
            time.sleep(0.25)
        if p.poll() is None:
            p.kill()
        err.seek(0); out.seek(0)
        e, o = err.read(), out.read()
    import socket
    known = {}
    for host in ("api.openai.com", "chatgpt.com", "auth.openai.com", "openai.canva.com", "canva.com"):
        try:
            known[host] = sorted({x[4][0] for x in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)})
        except OSError:
            known[host] = []
    attrib = {pr: [h for h, ips in known.items() if pr.rsplit(":", 1)[0] in ips] for pr in seen}
    return {"peer_attribution_by_dns_at_check_time": attrib, "dns_known_hosts": known, "exit_code": p.returncode, "stderr": e, "stderr_mcp_or_plugin_lines": [l for l in e.splitlines() if BAD.search(l)],
            "remote_peers": sorted(seen), "events_tail": o[-600:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--canary", action="store_true")
    ap.add_argument("--contrast", action="store_true")
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(HERE, "config.json")))
    surf = outcome.expected_tools(os.path.join(HERE, "treatment-surface.json"))
    work = tempfile.mkdtemp(prefix="surfproof-", dir="/var/tmp")
    res = {"schema": "fleet-mcp/surface-proof/v1", "codex": subprocess.run([cfg["codex_bin"], "--version"], capture_output=True, text=True).stdout.strip(),
           "config_sha256": outcome._sha(os.path.join(HERE, "config.json")), "isolation_args": cfg["isolation_args"], "arms": {}}
    try:
        for arm in ("without", "with"):
            os.makedirs(os.path.join(work, arm))
            home, hrec = outcome.make_codex_home(cfg, os.path.join(work, arm))
            env = dict(os.environ, CODEX_HOME=home)
            args = [x.replace("{mcp_url}", "http://127.0.0.1:8788/mcp") for x in cfg["arm_args"][arm]]
            rec = {"codex_home": hrec}
            rec["mcp_list"] = outcome.surface_check(cfg, arm, env, work, args, surf if arm == "with" else None)
            flags = [x for x in cfg["isolation_args"] if x != "--ignore-user-config"]
            p = subprocess.run([cfg["codex_bin"], "debug", "prompt-input", *flags, *args, "probe"], env=env, cwd=work, capture_output=True, text=True)
            text = p.stdout
            rec["prompt_input"] = {"exit_code": p.returncode, "bytes": len(text),
                                   "has_skills_block": "skills_instructions" in text, "has_global_agents_md": "Global pointer" in text or "# AGENTS.md instructions" in text,
                                   "has_plugin_advert": "recommended_plugins" in text, "has_multi_agent": "multi_agent_role" in text}
            if a.canary and arm == "without":
                tmp = tempfile.mkdtemp(prefix="canary-cwd-", dir="/var/tmp")
                rec["canary_isolated"] = canary([cfg["codex_bin"], "exec", "--json", "--ephemeral", "-m", cfg["model"], "-c", f'model_reasoning_effort="{cfg["reasoning_effort"]}"',
                                                 "--skip-git-repo-check", "-C", tmp, "-s", "read-only", *cfg["isolation_args"], "-"], env, tmp)
                if a.contrast:
                    rec["canary_old_pin_only"] = canary([cfg["codex_bin"], "exec", "--json", "--ephemeral", "-m", cfg["model"], "-c", f'model_reasoning_effort="{cfg["reasoning_effort"]}"',
                                                         "--skip-git-repo-check", "-C", tmp, "-s", "read-only", "--ignore-user-config", "-"], dict(os.environ), tmp)
                shutil.rmtree(tmp, ignore_errors=True)
            outcome.remove_codex_home(home)
            res["arms"][arm] = rec
    finally:
        shutil.rmtree(work, ignore_errors=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    json.dump(res, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps({k: v for k, v in res["arms"]["without"]["prompt_input"].items()}))
    print(json.dumps(res["arms"]["with"]["prompt_input"]))


if __name__ == "__main__":
    main()
