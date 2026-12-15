"""Isolation proof and outcome capture helpers for fleetbench (bench-prereg-v2, fleet-mcp#62).

Standard library only. Nothing here launches a benchmark agent.
"""
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import time
from urllib.parse import urlsplit


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


_AUTH_COPIES = {}


def make_codex_home(cfg, work, env=None):
    """Private per-run CODEX_HOME holding only a copy of the model-provider credential.
    No config, skills, plugins, hooks, memories or AGENTS.md are present. Returns (path, receipt).
    The credential is never hashed into a receipt."""
    env = os.environ if env is None else env
    spec = cfg.get("codex_home")
    if not spec:
        return None, {"mode": "host-default", "note": "config pins no private CODEX_HOME"}
    home = os.path.join(work, "codex-home")
    src = env.get(spec.get("auth_source_env", "")) or os.path.expanduser(spec.get("auth_source_default", "~/.codex/auth.json"))
    if not os.path.isfile(src):
        raise SystemExit("model-provider credential source is missing; refusing to launch without it")
    os.makedirs(home, mode=0o700)
    try:
        dst = os.path.join(home, "auth.json")
        shutil.copyfile(src, dst)
        os.chmod(dst, 0o600)
        _AUTH_COPIES[home] = (src, _sha(src))
    except BaseException:
        shutil.rmtree(home, ignore_errors=True)
        raise
    return home, {"mode": spec["mode"], "contains": sorted(os.listdir(home)), "auth_copied": os.path.isfile(os.path.join(home, "auth.json"))}


def remove_codex_home(home):
    """Delete the private home. If the CLI rotated the credential in the copy and the host original is
    untouched since the copy, write the rotated credential back atomically (mode 0600) so the host login
    is not invalidated by token rotation. Never raises."""
    if not home:
        return
    try:
        src, orig = _AUTH_COPIES.pop(home, (None, None))
        copy = os.path.join(home, "auth.json")
        if src and os.path.isfile(copy) and os.path.isfile(src) and _sha(copy) != orig and _sha(src) == orig:
            tmp = src + ".fleetbench-tmp"
            shutil.copyfile(copy, tmp)
            os.chmod(tmp, 0o600)
            os.replace(tmp, src)
    except OSError:
        pass
    finally:
        shutil.rmtree(home, ignore_errors=True)


def binary_identity(name):
    path = shutil.which(name) or name
    ident = {"requested": name, "path": os.path.realpath(path) if os.path.exists(path) else path}
    try:
        ident["sha256"] = _sha(ident["path"])
    except OSError:
        ident["sha256"] = None
    return ident


_STARTUP = re.compile(r"(?i)rmcp|mcp.*(startup|auth|connect)|AuthRequired|invalid_token|connector|canva|plugin")


def scan_stderr(path):
    """Lines of agent stderr that suggest an MCP, connector or plugin startup attempt. Recorded, never filtered out."""
    try:
        with open(path, errors="replace") as f:
            return [l.strip()[:400] for l in f if _STARTUP.search(l)][:50]
    except OSError:
        return []


def expected_tools(surface_path):
    return sorted(json.load(open(surface_path))["tools"])


def _enabled_tools(arm_args):
    """Every enabled_tools override in the arm args, parsed. Exactly one must exist."""
    found = []
    for a in arm_args:
        m = re.fullmatch(r"mcp_servers\.fleet\.enabled_tools=(\[.*\])", a, re.S)
        if m:
            found.append(sorted(json.loads(m.group(1))))
    return found


def surface_check(cfg, arm, env, cwd, arm_args, surface_tools=None, expected_url=None):
    """Prelaunch proof of the exposed MCP surface using the exact home, isolation args and arm args.
    without arm: zero MCP servers. with arm: exactly one server named fleet, loopback streamable HTTP at the
    started Worker's URL with the pinned bearer env var and no header overrides, and its enabled_tools override
    equals the frozen treatment surface. Returns a receipt; raises RuntimeError (with .receipt) when wrong,
    so the run aborts before launch."""
    iso = [a for a in cfg.get("isolation_args", []) if a != "--ignore-user-config"]
    argv = [cfg["codex_bin"], "mcp", "list", "--json", *iso, *arm_args]
    receipt = {"argv_sha256": hashlib.sha256(json.dumps(argv).encode()).hexdigest(), "ok": False, "problems": []}
    problems = receipt["problems"]
    try:
        p = subprocess.run(argv, env=env, cwd=cwd, capture_output=True, text=True, timeout=60)
        receipt.update(exit_code=p.returncode, stdout=p.stdout, stderr=p.stderr[-2000:])
        try:
            servers = json.loads(p.stdout)
        except ValueError:
            servers = None
        receipt["servers"] = servers
        if any(re.search(r"mcp_servers", x) for x in iso):
            problems.append("isolation args must not define MCP servers")
        if p.returncode != 0 or not isinstance(servers, list):
            problems.append("mcp list failed")
        else:
            names = sorted(str(s.get("name")) for s in servers)
            if arm == "without":
                if names or any("mcp_servers" in a for a in arm_args):
                    problems.append(f"control arm exposes MCP servers: {names}")
            elif names != ["fleet"]:
                problems.append(f"treatment arm must expose only fleet, got {names}")
            else:
                s = servers[0]
                t = s.get("transport") or {}
                u = urlsplit(t.get("url") or "")
                try:
                    port = u.port
                except ValueError:
                    port = None
                if (not s.get("enabled") or t.get("type") != "streamable_http" or u.scheme != "http" or u.hostname not in ("127.0.0.1", "localhost", "::1")
                        or u.username or u.password or not port):
                    problems.append("fleet server is not an enabled loopback streamable HTTP server")
                if expected_url and t.get("url") != expected_url:
                    problems.append("fleet server URL is not the started Worker URL")
                if t.get("bearer_token_env_var") != "FLEETBENCH_MCP_TOKEN" or t.get("http_headers") or t.get("env_http_headers") or t.get("http_headers_helper"):
                    problems.append("fleet server auth is not the pinned bearer env var alone")
                tools = _enabled_tools(arm_args)
                if len(tools) != 1:
                    problems.append(f"expected exactly one enabled_tools override, found {len(tools)}")
                elif surface_tools is not None and tools[0] != sorted(surface_tools):
                    problems.append("enabled_tools differs from the frozen treatment surface")
                receipt["enabled_tools_count"] = len(tools[0]) if len(tools) == 1 else None
    except (ValueError, OSError, subprocess.SubprocessError, TypeError) as e:
        problems.append("surface check error: " + repr(e))
    receipt["ok"] = not problems
    if problems:
        err = RuntimeError("prelaunch surface check failed: " + "; ".join(problems))
        err.receipt = receipt
        raise err
    return receipt


def _git(*a, cwd, text=True):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=text, check=False)


def capture_tree(tree, adir, cap_bytes=10_000_000):
    """Capture tracked, untracked and ignored-path outcome state before the worktree is removed.
    Writes status.porcelain, final.diff (tracked plus untracked as additions, binary safe), untracked/ copies
    and untracked-manifest.json. A file over cap_bytes, an unreadable file, or an ignored path is listed with an
    explicit loss note, never silently dropped. Ignored files are listed by path, not copied. Never raises:
    returns a receipt with complete=false and an error field instead."""
    receipt = {"complete": False, "errors": []}
    try:
        status = _git("status", "--porcelain=v1", "-z", "--untracked-files=all", cwd=tree, text=False).stdout
        with open(os.path.join(adir, "status.porcelain"), "wb") as f:
            f.write(status)
        others = [x for x in _git("ls-files", "--others", "--exclude-standard", "-z", cwd=tree, text=False).stdout.split(b"\0") if x]
        ignored = [x.decode(errors="replace") for x in _git("ls-files", "--others", "--ignored", "--exclude-standard", "-z", cwd=tree, text=False).stdout.split(b"\0") if x]
        manifest, root = [], os.path.join(adir, "untracked")
        for raw in others:
            rel = raw.decode(errors="surrogateescape").rstrip("/")
            src = os.path.join(tree, rel)
            ent = {"path": rel.encode("utf-8", "replace").decode()}
            try:
                if os.path.islink(src):
                    ent.update(kind="symlink", target=os.readlink(src))
                elif os.path.isdir(src):
                    ent.update(kind="dir", copied=False, loss="untracked nested repository or directory listed by git without contents")
                    dst = os.path.join(root, rel)
                    shutil.copytree(src, dst, symlinks=True)
                    ent["copied"] = True
                    ent.pop("loss", None)
                elif os.path.isfile(src):
                    size = os.path.getsize(src)
                    ent.update(kind="file", size=size, sha256=_sha(src))
                    if size <= cap_bytes:
                        dst = os.path.join(root, rel)
                        os.makedirs(os.path.dirname(dst), exist_ok=True)
                        shutil.copyfile(src, dst)
                        ent["copied"] = True
                    else:
                        ent.update(copied=False, loss=f"over {cap_bytes} byte cap")
                else:
                    ent["kind"] = "other"
            except OSError as e:
                ent.update(copied=False, loss="copy failed: " + repr(e))
            manifest.append(ent)
        with open(os.path.join(adir, "untracked-manifest.json"), "w") as f:
            json.dump({"untracked": manifest, "ignored_untracked_paths": sorted(ignored)[:5000], "ignored_count": len(ignored),
                       "ignored_policy": "listed by path, not copied"}, f, indent=1, sort_keys=True)
        # tracked plus untracked in one patch: intent-to-add on the throwaway worktree index
        diff_ok = True
        if others:
            pr = subprocess.run(["git", "add", "-N", "--pathspec-from-file=-", "--pathspec-file-nul"], cwd=tree, env=dict(os.environ, GIT_LITERAL_PATHSPECS="1"), input=b"\0".join(others) + b"\0", capture_output=True)
            if pr.returncode:
                diff_ok = False
                receipt["errors"].append("git add -N failed: " + pr.stderr.decode(errors="replace")[-300:])
        d = _git("diff", "HEAD", "--binary", "--no-ext-diff", "--no-textconv", cwd=tree, text=False)
        if d.returncode:
            diff_ok = False
            receipt["errors"].append("git diff failed: " + d.stderr.decode(errors="replace")[-300:])
        with open(os.path.join(adir, "final.diff"), "wb") as f:
            f.write(d.stdout)
        receipt.update(complete=diff_ok, untracked_count=len(manifest), uncopied=[m["path"] for m in manifest if m.get("copied") is False],
                       diff_sha256=hashlib.sha256(d.stdout).hexdigest(), ignored_count=len(ignored))
    except Exception as e:  # capture must never stop the terminal record
        receipt["errors"].append(repr(e))
    return receipt


def run_verifier(argv, cwd, adir, timeout_s, name="verifier", cap_bytes=20_000_000):
    """Run a verifier in its own process group, saving complete stdout and stderr to files (a watcher kills the
    group and reports status error if either exceeds cap_bytes; other files the verifier writes are not limited). Never raises. Returns a verdict dict with status in {passed, failed, timeout,
    error}; correct is true only for status passed. A timeout kills the whole process group."""
    out_p, err_p = os.path.join(adir, f"{name}-stdout.log"), os.path.join(adir, f"{name}-stderr.log")
    res = {"verifier": argv, "timeout_s": timeout_s, "stdout_file": os.path.basename(out_p), "stderr_file": os.path.basename(err_p), "output_cap_bytes": cap_bytes}
    t0 = time.monotonic()

    try:
        with open(out_p, "wb") as so, open(err_p, "wb") as se:
            p = subprocess.Popen(argv, cwd=cwd, stdout=so, stderr=se, start_new_session=True)
            deadline = time.monotonic() + timeout_s
            status = None
            while p.poll() is None:
                if time.monotonic() >= deadline:
                    status = "timeout"
                elif os.path.getsize(out_p) > cap_bytes or os.path.getsize(err_p) > cap_bytes:
                    status = "error"
                    res["error"] = "verifier output exceeded cap"
                if status:
                    break
                time.sleep(0.05)
            try:
                os.killpg(p.pid, signal.SIGKILL)  # timeout, cap, or stragglers left by a finished verifier
            except OSError:
                pass
            p.wait()
            if status:
                res.update(status=status, exit_code=None)
            else:
                res.update(status="passed" if p.returncode == 0 else "failed", exit_code=p.returncode)
    except Exception as e:
        res.update(status="error", exit_code=None, error=repr(e))
    res["duration_s"] = time.monotonic() - t0
    res["correct"] = res.get("status") == "passed"
    for key, path in (("stdout", out_p), ("stderr", err_p)):
        if os.path.exists(path):
            res[f"{key}_sha256"] = _sha(path)
            res[f"{key}_bytes"] = os.path.getsize(path)
            res[f"{key}_hit_cap"] = os.path.getsize(path) >= cap_bytes
    try:
        with open(out_p, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 500))
            res["stdout_tail"] = f.read().decode(errors="replace")
    except OSError:
        res["stdout_tail"] = ""
    return res


def start_logged_process(argv, adir, stem="server"):
    """Start a long-lived helper (the isolated Worker) with stdout and stderr kept in adir, never discarded."""
    logs = [open(os.path.join(adir, f"{stem}-stdout.log"), "wb"), open(os.path.join(adir, f"{stem}-stderr.log"), "wb")]
    return subprocess.Popen(argv, stdout=logs[0], stderr=logs[1]), logs


def stop_logged_process(proc, logs, timeout=30):
    proc.terminate()
    try:
        proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
    for h in logs:
        h.close()
