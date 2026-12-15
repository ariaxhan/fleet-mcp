#!/usr/bin/env python3
"""fleet-mcp benchmark harness. Subcommands: plan, run, confirm-tokens, score.

  plan            seeded paired plan: arm order randomized per task, scheduling blocks, repeat runs
  run             one run: fresh worktree, fixtures, memory snapshot, cache reset receipt, fresh codex agent
  confirm-tokens  confirm Codex token fields for the pinned model against a raw stream and rollout
  score           recompute every reported number from raw data (see score.py)

Standard library only. Nothing here runs an experiment by itself: `run` refuses a "with" arm unless the
git tag bench-prereg-v1 exists (or --selftest, which stamps the record so the scorer excludes it).
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import random
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capture  # noqa: E402
import outcome  # noqa: E402

PREREG_TAG = "bench-prereg-v1"
AMENDMENT_TAG = "bench-prereg-v2"  # dated amendment (fleet-mcp#62); the v1 tag stays and is also required
ARMS = ("with", "without")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()


def tree_sha256(root):
    """Content hash of a directory: sorted relative paths plus file bytes. Used for snapshot checks."""
    h = hashlib.sha256()
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for f in sorted(fn):
            p = os.path.join(dp, f)
            h.update(os.path.relpath(p, root).encode() + b"\0")
            h.update(sha256_file(p).encode() + b"\0")
    return h.hexdigest()


def load(p):
    with open(p) as f:
        return json.load(f)


def dump(p, obj):
    os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
    with open(p, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
        f.write("\n")


# ---------------------------------------------------------------- plan

def make_plan(tasks, seed, block_size=4, repeat_tasks=(), repeats=2):
    """tasks: list of {task_id, cohort}. Deterministic in (tasks, seed, block_size, repeat_tasks)."""
    canonical_path = os.path.join(HERE, "../data/plan.json")
    if os.path.exists(canonical_path):
        canonical = load(canonical_path)
        canonical_ids = {t["task_id"] for t in canonical["tasks"]}
        requested_ids = {t["task_id"] for t in tasks}
        if requested_ids & canonical_ids:
            if requested_ids != canonical_ids or str(seed) != canonical["seed"] or block_size != canonical["block_size"]:
                raise ValueError("pooled personal tasks use the immutable archive plan; select confirmatory N by rank at execution, never regenerate IDs")
            if repeat_tasks and set(repeat_tasks) != set(canonical["repeat_tasks"]):
                raise ValueError("repeat selection differs from immutable archive ledger")
            return canonical
    tasks = sorted(tasks, key=lambda t: t["task_id"])
    rows = []
    for i, t in enumerate(tasks):
        rng = random.Random(f"{seed}|order|{t['task_id']}")
        order = list(ARMS)
        rng.shuffle(order)
        extra = repeats if t["task_id"] in repeat_tasks else 0
        runs = []
        for rep in range(1 + extra):
            ord_r = order if rep == 0 else random.Random(f"{seed}|order|{t['task_id']}|{rep}").sample(list(ARMS), 2)
            for pos, arm in enumerate(ord_r):
                rid = sha256_bytes(f"{seed}|{t['task_id']}|{arm}|{rep}".encode())[:12]
                runs.append({"run_id": rid, "arm": arm, "repeat_index": rep, "position": pos})
        rows.append({"task_id": t["task_id"], "cohort": t["cohort"], "block": i // block_size, "runs": runs})
    # execution sequence: blocks in order, tasks within a block shuffled by the seed
    sequence = []
    for b in sorted({r["block"] for r in rows}):
        members = [r for r in rows if r["block"] == b]
        random.Random(f"{seed}|block|{b}").shuffle(members)
        for r in members:
            for rep in sorted({x["repeat_index"] for x in r["runs"]}):
                sequence += [x["run_id"] for x in sorted(r["runs"], key=lambda x: x["position"]) if x["repeat_index"] == rep]
    plan = {"schema": "fleet-mcp/plan/v1", "seed": seed, "block_size": block_size,
            "repeat_tasks": sorted(repeat_tasks), "repeats": repeats, "tasks": rows, "sequence": sequence}
    plan["plan_sha256"] = sha256_bytes(json.dumps({k: v for k, v in plan.items() if k != "plan_sha256"}, sort_keys=True).encode())
    return plan


def find_run(plan, run_id):
    for t in plan["tasks"]:
        for r in t["runs"]:
            if r["run_id"] == run_id:
                return t, r
    raise SystemExit(f"run {run_id} not in plan")


# ---------------------------------------------------------------- run

def git(*a, cwd=None, check=True):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=check)


def prereg_frozen(repo):
    return all(git("rev-parse", "-q", "--verify", f"refs/tags/{t}", cwd=repo, check=False).returncode == 0 for t in (PREREG_TAG, AMENDMENT_TAG))


def cache_reset(cfg, arm, run_id, outdir):
    """Cold cache per run. With arm: run the configured reset command, require zero entries in the
    KV, verification and render stores in the run namespace, archive the receipt. Without arm: no
    server stores exist; the receipt records that. Any failure aborts the run before launch."""
    if arm == "without":
        rec = {"applicable": False, "reason": "no server in the control arm", "at": now()}
    else:
        argv = [a.replace("{run_id}", run_id) for a in cfg["cache_reset_argv"]]
        p = subprocess.run(argv, capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            raise SystemExit(f"cache reset failed: {p.stderr[-300:]}")
        r = json.loads(p.stdout)
        for store in ("kv", "verify", "render"):
            if r.get(f"{store}_entries") != 0:
                raise SystemExit(f"cache not empty after reset: {store}_entries={r.get(f'{store}_entries')}")
        rec = {"applicable": True, "namespace": r.get("namespace"), "kv_entries": 0, "verify_entries": 0,
               "render_entries": 0, "at": now(), "raw": r}
    dump(os.path.join(outdir, "cache-reset-receipt.json"), rec)
    return rec


def mount_fixture_overlays(fixtures, tree, paths, expected_sha256=None):
    """Verify copied inputs and copy declared absent dependency directories only."""
    fixtures, tree = Path(fixtures), Path(tree)
    if not isinstance(paths, list) or any(not isinstance(p, str) for p in paths):
        raise ValueError("fixture_overlay_paths must be an array of relative directory paths")
    if fixtures.is_symlink() or tree.is_symlink():
        raise ValueError("fixture and worktree roots must not be symlinks")
    if not fixtures.is_dir() or not tree.is_dir():
        raise ValueError("fixture and worktree roots must exist")
    for item in fixtures.rglob("*"):
        if item.is_symlink():
            raise ValueError("fixture symlinks are forbidden")
    if paths and not expected_sha256:
        raise ValueError("fixture overlays require a pinned fixture hash")
    if expected_sha256 and tree_sha256(fixtures) != expected_sha256:
        raise ValueError("fixture snapshot hash mismatch")
    planned = []
    for relative in paths:
        path = PurePosixPath(relative)
        if (not relative or path.is_absolute() or str(path) != relative
                or any(part in {".", ".."} for part in path.parts)
                or "\\" in relative or relative == "."):
            raise ValueError("unsafe fixture overlay path: " + relative)
        source, target = fixtures.joinpath(*path.parts), tree.joinpath(*path.parts)
        if not source.is_dir() or not source.resolve().is_relative_to(fixtures.resolve()):
            raise ValueError("fixture overlay source must be a contained directory")
        for parent in [target, *target.parents]:
            if parent == tree.parent:
                break
            if parent.is_symlink():
                raise ValueError("fixture overlay destination symlinks are forbidden")
        if not target.resolve().is_relative_to(tree.resolve()) or target.exists():
            raise ValueError("fixture overlay destination must be absent and contained")
        if any(path == previous or path in previous.parents or previous in path.parents
               for previous, _, _ in planned):
            raise ValueError("overlapping fixture overlay paths")
        planned.append((path, source, target))
    for _, source, target in planned:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source, target)
    return [str(path) for path, _, _ in planned]


def _raise_on_term(signum, frame):
    raise SystemExit(f"terminated by signal {signum}")


def run_one(args):
    cfg = load(args.config)
    plan = load(os.path.join(args.root, "plan.json"))
    task_row, run = find_run(plan, args.run_id)
    arm = run["arm"]
    task = load(os.path.join(args.tasks, task_row["task_id"] + ".json"))
    repo = task["repo"]
    if arm == "with" and not args.selftest and not prereg_frozen(args.repo or repo):
        raise SystemExit(f"refusing a 'with' run: tags {PREREG_TAG} and {AMENDMENT_TAG} must both exist (hard ordering rule)")
    outdir = os.path.join(args.root, "runs", args.run_id)
    attempt = args.attempt
    adir = os.path.join(outdir, f"attempt-{attempt}")
    if os.path.exists(adir):
        raise SystemExit(f"{adir} exists: runs and attempts are never overwritten")
    os.makedirs(adir)
    work = os.path.join(args.work, args.run_id, f"attempt-{attempt}")
    if os.path.exists(work):
        raise SystemExit(f"{work} exists: worktrees are never reused")
    os.makedirs(work)
    tree = os.path.join(work, "tree")
    receipt = None
    start_state = {}
    server = None
    server_logs = []
    connection = None
    argv = []
    prompt = ""
    mem = os.path.join(work, "agentdb")
    old_term = signal.signal(signal.SIGTERM, _raise_on_term)
    codex_home = None
    state = {"stage": "prelaunch", "error": None, "timed_out": False, "code": None, "t0": now(), "mono": time.monotonic()}
    surface = None
    capture_receipt = None
    verdict = None
    events = []
    usage = turns = norm = thread = tc = None
    try:
        git("worktree", "add", "--detach", tree, task["start_commit"], cwd=repo)
        if task.get("fixtures"):
            shutil.copytree(os.path.join(os.path.dirname(HERE), "..", task["fixtures"]), os.path.join(work, "fixtures"), symlinks=True)
        overlays = mount_fixture_overlays(os.path.join(work, "fixtures"), tree,
                                          task.get("fixture_overlay_paths", []), task.get("fixtures_sha256")) if task.get("fixtures") else []
        if task.get("fixture_overlay_paths") and not task.get("fixtures"):
            raise ValueError("fixture overlays require a fixture snapshot")
        if task.get("memory_snapshot"):
            shutil.copytree(os.path.join(os.path.dirname(HERE), "..", task["memory_snapshot"]), mem)
            got = tree_sha256(mem)
            if task.get("memory_sha256") and got != task["memory_sha256"]:
                raise SystemExit(f"memory snapshot hash mismatch: {got} != {task['memory_sha256']}")
        else:
            os.makedirs(mem)
        start_state = {"fixture_overlay_paths": overlays, "tree_head": git("rev-parse", "HEAD", cwd=tree).stdout.strip(), "memory_sha256": tree_sha256(mem),
                       "fixtures_sha256": tree_sha256(os.path.join(work, "fixtures")) if os.path.isdir(os.path.join(work, "fixtures")) else None}
        receipt = cache_reset(cfg, arm, args.run_id, adir)
        arm_args = cfg["arm_args"][arm]
        if arm == "with" and receipt.get("raw", {}).get("connection_file"):
            connection = load(receipt["raw"]["connection_file"])
            server, server_logs = outcome.start_logged_process(["node", os.path.join(HERE, "isolated_store.mjs"), "serve", receipt["raw"]["connection_file"]], adir)
            import urllib.request
            deadline = time.monotonic() + 60
            while True:
                try:
                    urllib.request.urlopen(connection["origin"] + "/health", timeout=1)
                    break
                except Exception:
                    if server.poll() is not None or time.monotonic() >= deadline:
                        server.terminate()
                        server.wait()
                        raise SystemExit("isolated Worker did not become ready")
                    time.sleep(.1)
            if not task.get("treatment_corpus") or tree_sha256(os.path.join(HERE, "../..", task["treatment_corpus"])) != task.get("treatment_corpus_sha256"):
                server.terminate()
                server.wait()
                raise SystemExit("missing or mismatched frozen treatment corpus")
            seeded = subprocess.run(["node", os.path.join(HERE, "seed_corpus.mjs"), receipt["raw"]["connection_file"], os.path.abspath(os.path.join(args.tasks, task_row["task_id"] + ".json"))], capture_output=True, text=True)
            if seeded.returncode:
                server.terminate()
                server.wait()
                raise SystemExit("treatment corpus import failed: " + seeded.stderr[-300:])
            dump(os.path.join(adir, "treatment-corpus-receipt.json"), json.loads(seeded.stdout))
            arm_args = [a.replace("{mcp_url}", connection["mcp_url"]) for a in arm_args]
        prompt = task["brief"] + ("\n\n" + task["treatment_prompt_delta"] if arm == "with" else "")
        argv = [cfg["codex_bin"], "exec", "--json", "--ephemeral", "-m", cfg["model"],
                "-c", f'model_reasoning_effort="{cfg["reasoning_effort"]}"', "-C", tree, "-s", cfg.get("sandbox", "workspace-write"),
                *cfg.get("isolation_args", []), *arm_args, "-"]
        if args.selftest and cfg.get("selftest_argv"):
            argv = [a.replace("{tree}", tree) for a in cfg["selftest_argv"]]
        env = dict(os.environ, FLEETBENCH_RUN_ID=args.run_id, AGENTDB_DIR=mem, AGENTDB_ROOT=mem, AGENTDB_GLOBAL=os.path.join(mem, ".disabled-global"))
        env.pop("FLEETBENCH_ARM", None)
        codex_home, home_receipt = outcome.make_codex_home(cfg, work, os.environ)
        if codex_home:
            env["CODEX_HOME"] = codex_home
        start_state["codex_home"] = home_receipt
        if server is not None:
            env["FLEETBENCH_MCP_TOKEN"] = connection["token"]
        if task.get("schema") == "fleet-mcp.executable-task/v1":
            initialized = subprocess.run(["agentdb", "init"], cwd=tree, env=env, capture_output=True, text=True, timeout=30)
            if initialized.returncode:
                raise SystemExit("isolated baseline memory initialization failed: " + initialized.stderr[-300:])
        if task.get("memory_format") == "agentdb-export-json/v1":
            import sqlite3
            memory_db = os.path.join(mem, "_meta/agentdb/agent.db")
            if not os.path.isfile(memory_db):
                raise SystemExit("baseline memory was not restored")
            with sqlite3.connect(memory_db) as db:
                learning_count = db.execute("SELECT COUNT(*) FROM learnings").fetchone()[0]
            if learning_count != 0:
                raise SystemExit("clean baseline restored nonzero learnings")
            start_state["baseline_learning_count"] = learning_count
        start_state["initialized_memory_sha256"] = tree_sha256(mem)
        start_state["memory_root_env"] = "AGENTDB_ROOT"
        start_state["global_memory_policy"] = "AGENTDB_GLOBAL points to a nonexistent per-run path; no ancestor search"
        if not (args.selftest and cfg.get("selftest_argv")):
            if not cfg.get("surface_policy"):
                raise SystemExit("config pins no surface_policy; refusing to launch without the prelaunch surface gate")
            surf_tools = outcome.expected_tools(os.path.join(HERE, "../..", cfg["treatment_surface"])) if arm == "with" else None
            try:
                surface = outcome.surface_check(cfg, arm, env, tree, arm_args, surf_tools, connection["mcp_url"] if connection else None)
            except RuntimeError as e:
                surface = getattr(e, "receipt", None)
                dump(os.path.join(adir, "surface-prelaunch.json"), surface)
                raise SystemExit(str(e))
            dump(os.path.join(adir, "surface-prelaunch.json"), surface)
        state["stage"] = "agent"
        state["t0"], state["mono"] = now(), time.monotonic()
        with open(os.path.join(adir, "events.jsonl"), "w") as out, open(os.path.join(adir, "stderr.log"), "w") as err:
            try:
                p = subprocess.run(argv, input=prompt, text=True, stdout=out, stderr=err, env=env, cwd=tree,
                                   timeout=task["timeout_s"])
                state["code"] = p.returncode
            except subprocess.TimeoutExpired:
                state["code"], state["timed_out"] = None, True
            except OSError:
                state["stage"] = "prelaunch"  # agent binary could not be spawned: harness fault, no agent exposure
                raise
        state["wall"] = time.monotonic() - state["mono"]
        state["t1"] = now()
        state["stage"] = "capture"
        if server is not None:
            outcome.stop_logged_process(server, server_logs)
            server = None
        capture_receipt = outcome.capture_tree(tree, adir, cfg.get("untracked_file_cap_bytes", 10_000_000))
        events = capture.read_events(os.path.join(adir, "events.jsonl"))
        usage, turns = capture.usage_from_events(events)
        norm = capture.normalize_usage(usage) if usage else None
        thread = next((e.get("thread_id") for e in events if e.get("type") == "thread.started"), None)
        tc = capture.tool_calls_from_events(events)
        state["stage"] = "verifier"
        if task.get("verifier_argv"):
            verifier_argv = [(os.path.abspath(os.path.join(HERE, "../..", a)) if a.startswith("benchmark/") else a.replace("{harness_root}", os.path.abspath(os.path.join(HERE, "../..")))) for a in task["verifier_argv"]]
            verdict = outcome.run_verifier(verifier_argv, tree, adir, task.get("verifier_timeout_s", 600), cap_bytes=cfg.get("verifier_output_cap_bytes", 20_000_000))
            verdict.update(run_id=args.run_id, verifier=task["verifier_argv"], at=now())
            dump(os.path.join(args.root, "verdicts", f"{args.run_id}-a{attempt}.json"), verdict)
        state["stage"] = "done"
    except BaseException as e:
        state["error"] = f"{type(e).__name__}: {e}"
        raise
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)  # cleanup and the terminal record must complete
        try:
            if server is not None:
                outcome.stop_logged_process(server, server_logs)
            if capture_receipt is None and os.path.isdir(tree) and state["stage"] != "prelaunch":
                capture_receipt = outcome.capture_tree(tree, adir, cfg.get("untracked_file_cap_bytes", 10_000_000))
            ev_path = os.path.join(adir, "events.jsonl")
            err_path = os.path.join(adir, "stderr.log")
            wall = state.get("wall", time.monotonic() - state["mono"])
            try:
                try:
                    price_rec = load(args.price_file) if args.price_file else None
                    codex_ident = outcome.binary_identity(cfg["codex_bin"])
                except Exception as e:
                    price_rec, codex_ident = None, {"error": repr(e)}
                rec = {"schema": "fleet-mcp/run/v2", "terminal": True, "terminal_stage": state["stage"], "error": state["error"],
                       "run_id": args.run_id, "attempt": attempt, "task_id": task_row["task_id"],
                       "arm": arm, "cohort": task_row["cohort"], "repeat_index": run["repeat_index"], "block": task_row["block"],
                       "selftest": bool(args.selftest), "model": cfg["model"], "reasoning_effort": cfg["reasoning_effort"],
                       "codex_cli_version": cfg.get("codex_cli_version"), "codex_bin": codex_ident,
                       "config_sha256": sha256_file(args.config), "argv_sha256": sha256_bytes(json.dumps(argv).encode()),
                       "prompt_sha256": sha256_bytes(prompt.encode()), "thread_id": thread, "start": state["t0"], "end": state.get("t1", now()),
                       "wall_s": wall, "timeout_s": task["timeout_s"], "timed_out": state["timed_out"], "exit_code": state["code"],
                       "turn_completed_events": turns, "usage_raw": usage, "tokens": norm,
                       "tool_calls": tc, "price": price_rec,
                       "cache_reset": receipt, "start_state": start_state, "worktree": os.path.relpath(work, args.work),
                       "events_sha256": sha256_file(ev_path) if os.path.exists(ev_path) else None,
                       "stderr_sha256": sha256_file(err_path) if os.path.exists(err_path) else None,
                       "stderr_unrelated_startup_lines": outcome.scan_stderr(err_path),
                       "surface_prelaunch": surface, "outcome_capture": capture_receipt,
                       "verifier_status": (verdict or {}).get("status"),
                       "server_logs": {n: sha256_file(os.path.join(adir, n)) for n in ("server-stdout.log", "server-stderr.log") if os.path.exists(os.path.join(adir, n))},
                       "plan_sha256": plan["plan_sha256"],
                       "ready_for_scoring": usage is not None and state["error"] is None and (verdict or {}).get("status") != "error"}
                rec["cost_usd"] = capture.cost_usd(norm, rec["price"])
            except Exception as e:
                rec = {"schema": "fleet-mcp/run/v2", "terminal": True, "terminal_stage": state["stage"], "error": state["error"],
                       "run_id": args.run_id, "attempt": attempt, "arm": arm, "ready_for_scoring": False,
                       "record_construction_error": repr(e)}
            try:
                dump(os.path.join(adir, "record.json"), rec)
            except (TypeError, ValueError) as e:
                rec["record_serialization_error"] = repr(e)
                with open(os.path.join(adir, "record.json"), "w") as f:
                    json.dump(rec, f, indent=1, sort_keys=True, default=str)
                    f.write("\n")
        finally:
            outcome.remove_codex_home(codex_home)
            if os.path.isdir(tree):
                git("worktree", "remove", "--force", tree, cwd=repo, check=False)
            signal.signal(signal.SIGTERM, old_term)
    print(json.dumps({"run_id": args.run_id, "attempt": attempt, "total_tokens": (norm or {}).get("total"),
                      "thread_id": thread, "verdict": (verdict or {}).get("correct")}))


# ---------------------------------------------------------------- confirm-tokens

def confirm(args):
    events = capture.read_events(args.events)
    roll = None
    if args.rollout:
        d = load(args.rollout)
        roll = d if isinstance(d, list) else capture.read_events(args.rollout)
    r = capture.confirm_token_fields(events, roll, args.model)
    r.update({"events_file": args.events, "events_sha256": sha256_file(args.events), "pinned_model": args.model,
              "pinned_cli": args.cli, "captured_at": now()})
    if args.out:
        dump(args.out, r)
    print(json.dumps(r, indent=1))
    return 0 if r["confirmed"] else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--tasks-file", required=True, help="JSON list of {task_id, cohort}")
    p.add_argument("--seed", required=True)
    p.add_argument("--block-size", type=int, default=4)
    p.add_argument("--repeat-tasks", nargs="*", default=[])
    p.add_argument("--root", default="benchmark/data")
    p = sub.add_parser("run")
    p.add_argument("--run-id", required=True)
    p.add_argument("--attempt", type=int, default=1)
    p.add_argument("--root", default="benchmark/data")
    p.add_argument("--tasks", default="benchmark/tasks/manifests")
    p.add_argument("--config", default="benchmark/harness/config.json")
    p.add_argument("--work", default="benchmark/work")
    p.add_argument("--price-file", help="price record observed at run time (see benchmark/prices/README.md)")
    p.add_argument("--repo")
    p.add_argument("--selftest", action="store_true")
    p = sub.add_parser("confirm-tokens")
    p.add_argument("--events", required=True)
    p.add_argument("--rollout")
    p.add_argument("--model", required=True)
    p.add_argument("--cli")
    p.add_argument("--out")
    p = sub.add_parser("score")
    p.add_argument("--root", default="benchmark/data")
    p.add_argument("--scored", default="report/scored.json")
    p.add_argument("--out", help="write here instead of --scored")
    p.add_argument("--include-selftest", action="store_true", help="test only; refuses to write the real scored.json")
    p.add_argument("--check", action="store_true", help="recompute and fail if --scored differs")
    a = ap.parse_args(argv)
    if a.cmd == "plan":
        plan = make_plan(load(a.tasks_file), a.seed, a.block_size, a.repeat_tasks)
        dump(os.path.join(a.root, "plan.json"), plan)
        print(plan["plan_sha256"])
    elif a.cmd == "run":
        run_one(a)
    elif a.cmd == "confirm-tokens":
        return confirm(a)
    elif a.cmd == "score":
        import score
        return score.main(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
