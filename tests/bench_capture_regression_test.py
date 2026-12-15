"""Regression tests for fleet-mcp#62: isolation proof and outcome capture. Isolated and credential free:
fake codex scripts and a temp git repo only; no network, no Codex, no benchmark arm.
Run: python3.12 -m unittest tests/bench_capture_regression_test.py"""
import json, os, shutil, stat, subprocess, sys, tempfile, textwrap, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
H = os.path.join(ROOT, "benchmark", "harness")
sys.path.insert(0, H)
import fleetbench, outcome  # noqa: E402


def git_repo(path):
    os.makedirs(path)
    for a in (["init", "-q"], ["config", "user.email", "t@t"], ["config", "user.name", "t"]):
        subprocess.run(["git", *a], cwd=path, check=True)
    open(os.path.join(path, "a.txt"), "w").write("hello")
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=path, check=True)


def fake_codex(path, servers):
    open(path, "w").write("#!/bin/sh\necho '%s'\n" % json.dumps(servers))
    os.chmod(path, 0o755)


class Surface(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.bin = os.path.join(self.tmp, "codex")
        self.cfg = {"codex_bin": self.bin, "isolation_args": ["--ignore-user-config", "--disable", "apps"]}
        self.fleet = {"name": "fleet", "enabled": True, "transport": {"type": "streamable_http", "url": "http://127.0.0.1:8788/mcp", "bearer_token_env_var": "FLEETBENCH_MCP_TOKEN"}}
        self.args = ["-c", 'mcp_servers.fleet.enabled_tools=["a", "b"]']

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def check(self, arm, servers, tools=("a", "b")):
        fake_codex(self.bin, servers)
        return outcome.surface_check(self.cfg, arm, dict(os.environ), self.tmp, self.args if arm == "with" else [], list(tools) if arm == "with" else None)

    def test_control_with_no_servers_passes(self):
        self.assertTrue(self.check("without", [])["ok"])

    def test_control_with_any_server_fails(self):
        with self.assertRaises(RuntimeError):
            self.check("without", [self.fleet])

    def test_treatment_exactly_fleet_passes(self):
        self.assertTrue(self.check("with", [self.fleet])["ok"])

    def test_treatment_with_unrelated_server_fails(self):
        with self.assertRaises(RuntimeError) as c:
            self.check("with", [self.fleet, {"name": "canva", "enabled": True, "transport": {"type": "streamable_http", "url": "https://x.example/mcp"}}])
        self.assertIn("only fleet", str(c.exception))

    def test_treatment_non_loopback_fails(self):
        remote = dict(self.fleet, transport={"type": "streamable_http", "url": "https://example.com/mcp"})
        with self.assertRaises(RuntimeError):
            self.check("with", [remote])

    def test_enabled_tools_must_match_frozen_surface(self):
        with self.assertRaises(RuntimeError):
            self.check("with", [self.fleet], tools=("a", "c"))

    def test_userinfo_url_cannot_masquerade_as_loopback(self):
        bad = dict(self.fleet, transport=dict(self.fleet["transport"], url="http://127.0.0.1:1@evil.example/mcp"))
        with self.assertRaises(RuntimeError):
            self.check("with", [bad])

    def test_url_must_be_the_started_worker(self):
        fake_codex(self.bin, [self.fleet])
        with self.assertRaises(RuntimeError):
            outcome.surface_check(self.cfg, "with", dict(os.environ), self.tmp, self.args, ["a", "b"], "http://127.0.0.1:9999/mcp")

    def test_wrong_bearer_or_headers_fail(self):
        for extra in ({"bearer_token_env_var": "OTHER"}, {"http_headers": {"x": "y"}}):
            bad = dict(self.fleet, transport=dict(self.fleet["transport"], **extra))
            with self.assertRaises(RuntimeError):
                self.check("with", [bad])

    def test_duplicate_or_missing_enabled_tools_fail(self):
        fake_codex(self.bin, [self.fleet])
        dup = self.args + self.args
        for args in (dup, []):
            with self.assertRaises(RuntimeError):
                outcome.surface_check(self.cfg, "with", dict(os.environ), self.tmp, args, ["a", "b"])

    def test_malformed_enabled_tools_is_a_surface_failure_with_receipt(self):
        fake_codex(self.bin, [self.fleet])
        with self.assertRaises(RuntimeError) as c:
            outcome.surface_check(self.cfg, "with", dict(os.environ), self.tmp, ["-c", "mcp_servers.fleet.enabled_tools=[\"a\", "], ["a"])
        self.assertTrue(hasattr(c.exception, "receipt"))

    def test_isolation_args_may_not_define_servers(self):
        fake_codex(self.bin, [])
        cfg = dict(self.cfg, isolation_args=["-c", "mcp_servers.x.url=\"http://y\""])
        with self.assertRaises(RuntimeError):
            outcome.surface_check(cfg, "without", dict(os.environ), self.tmp, [])

    def test_auth_rotation_is_written_back_and_home_removed(self):
        auth = os.path.join(self.tmp, "src-auth.json")
        open(auth, "w").write('{"t": 1}')
        cfg = {"codex_home": {"mode": "per-run-private", "auth_source_env": "X_AUTH"}}
        home, _ = outcome.make_codex_home(cfg, self.tmp, {"X_AUTH": auth})
        open(os.path.join(home, "auth.json"), "w").write('{"t": 2}')
        outcome.remove_codex_home(home)
        self.assertEqual(open(auth).read(), '{"t": 2}')
        self.assertFalse(os.path.exists(home))

    def test_auth_untouched_when_copy_unchanged_or_host_changed(self):
        auth = os.path.join(self.tmp, "src-auth.json")
        open(auth, "w").write('{"t": 1}')
        cfg = {"codex_home": {"mode": "per-run-private", "auth_source_env": "X_AUTH"}}
        home, _ = outcome.make_codex_home(cfg, self.tmp, {"X_AUTH": auth})
        open(os.path.join(home, "auth.json"), "w").write('{"t": 2}')
        open(auth, "w").write('{"t": 3}')  # host refreshed independently: do not clobber
        outcome.remove_codex_home(home)
        self.assertEqual(open(auth).read(), '{"t": 3}')

    def test_unparseable_output_fails(self):
        open(self.bin, "w").write("#!/bin/sh\necho nope\n")
        os.chmod(self.bin, 0o755)
        with self.assertRaises(RuntimeError):
            outcome.surface_check(self.cfg, "without", dict(os.environ), self.tmp, [])

    def test_codex_home_holds_only_credential_copy(self):
        auth = os.path.join(self.tmp, "src-auth.json")
        open(auth, "w").write("{}")
        cfg = {"codex_home": {"mode": "per-run-private", "auth_source_env": "X_AUTH"}}
        home, rec = outcome.make_codex_home(cfg, self.tmp, {"X_AUTH": auth})
        self.assertEqual(os.listdir(home), ["auth.json"])
        self.assertEqual(stat.S_IMODE(os.stat(os.path.join(home, "auth.json")).st_mode), 0o600)
        outcome.remove_codex_home(home)
        self.assertFalse(os.path.exists(home))

    def test_pinned_config_disables_discovery(self):
        cfg = json.load(open(os.path.join(H, "config.json")))
        a = cfg["isolation_args"]
        for feat in ("apps", "plugins", "hooks", "memories", "computer_use", "browser_use"):
            self.assertIn(feat, a)
        self.assertIn("--ignore-user-config", a)
        self.assertIn("skills.include_instructions=false", a)
        self.assertEqual(cfg["surface_policy"]["without"]["mcp_servers"], [])


class Capture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.tree = os.path.join(self.tmp, "tree")
        git_repo(self.tree)
        self.adir = os.path.join(self.tmp, "adir")
        os.makedirs(self.adir)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_untracked_and_tracked_changes_captured(self):
        open(os.path.join(self.tree, "a.txt"), "w").write("changed")
        os.makedirs(os.path.join(self.tree, "new/sub"))
        open(os.path.join(self.tree, "new/sub/b.txt"), "w").write("brand new")
        r = outcome.capture_tree(self.tree, self.adir)
        self.assertTrue(r["complete"], r)
        diff = open(os.path.join(self.adir, "final.diff")).read()
        self.assertIn("+changed", diff)
        self.assertIn("new/sub/b.txt", diff)
        self.assertIn("+brand new", diff)
        man = json.load(open(os.path.join(self.adir, "untracked-manifest.json")))
        self.assertEqual([m["path"] for m in man["untracked"]], ["new/sub/b.txt"])
        self.assertEqual(open(os.path.join(self.adir, "untracked/new/sub/b.txt")).read(), "brand new")

    def test_oversize_untracked_is_recorded_as_loss_not_dropped(self):
        open(os.path.join(self.tree, "big.bin"), "wb").write(b"x" * 100)
        r = outcome.capture_tree(self.tree, self.adir, cap_bytes=10)
        self.assertEqual(r["uncopied"], ["big.bin"])
        man = json.load(open(os.path.join(self.adir, "untracked-manifest.json")))
        self.assertIn("sha256", man["untracked"][0])
        self.assertIn("loss", man["untracked"][0])

    def test_spaces_symlinks_binary_and_nested_repo_are_captured_or_listed(self):
        os.makedirs(os.path.join(self.tree, "dir with space"))
        open(os.path.join(self.tree, "dir with space", "f g.txt"), "w").write("sp")
        open(os.path.join(self.tree, "blob.bin"), "wb").write(bytes(range(256)))
        os.symlink("a.txt", os.path.join(self.tree, "link"))
        nested = os.path.join(self.tree, "nested")
        git_repo(nested)
        r = outcome.capture_tree(self.tree, self.adir)
        self.assertTrue(r["complete"], r)
        man = {m["path"]: m for m in json.load(open(os.path.join(self.adir, "untracked-manifest.json")))["untracked"]}
        self.assertEqual(man["dir with space/f g.txt"]["copied"], True)
        self.assertEqual(man["link"]["kind"], "symlink")
        self.assertEqual(open(os.path.join(self.adir, "untracked", "blob.bin"), "rb").read(), bytes(range(256)))
        self.assertTrue(os.path.exists(os.path.join(self.adir, "untracked", "nested", "a.txt")))

    def test_many_untracked_files_do_not_overflow_argv(self):
        for i in range(3000):
            open(os.path.join(self.tree, "f" + "x" * 80 + str(i)), "w").write("1")
        r = outcome.capture_tree(self.tree, self.adir)
        self.assertTrue(r["complete"], r)
        self.assertEqual(r["untracked_count"], 3000)

    def test_capture_never_raises_on_bad_tree(self):
        r = outcome.capture_tree(os.path.join(self.tmp, "missing"), self.adir)
        self.assertFalse(r["complete"] and r.get("untracked_count"))

    def test_server_stdout_stderr_kept(self):
        code = "import sys,time;print('out-line');sys.stderr.write('err-line\\n');sys.stdout.flush();sys.stderr.flush();time.sleep(30)"
        p, logs = outcome.start_logged_process([sys.executable, "-c", code], self.adir)
        deadline = __import__("time").time() + 10
        while __import__("time").time() < deadline and not (os.path.getsize(os.path.join(self.adir, "server-stderr.log")) and os.path.getsize(os.path.join(self.adir, "server-stdout.log"))):
            __import__("time").sleep(.05)
        outcome.stop_logged_process(p, logs)
        self.assertIn("out-line", open(os.path.join(self.adir, "server-stdout.log")).read())
        self.assertIn("err-line", open(os.path.join(self.adir, "server-stderr.log")).read())

    def test_verifier_full_output_not_truncated(self):
        code = "import sys;print('A'*5000);sys.stderr.write('E'*3000);sys.exit(3)"
        v = outcome.run_verifier([sys.executable, "-c", code], self.tree, self.adir, 30)
        self.assertEqual((v["status"], v["correct"], v["exit_code"]), ("failed", False, 3))
        self.assertEqual(os.path.getsize(os.path.join(self.adir, "verifier-stdout.log")), 5001)
        self.assertEqual(v["stderr_bytes"], 3000)
        self.assertEqual(len(v["stdout_tail"]), 500)

    def test_verifier_timeout_keeps_partial_output(self):
        code = "import sys,time;print('partial');sys.stdout.flush();time.sleep(30)"
        v = outcome.run_verifier([sys.executable, "-c", code], self.tree, self.adir, 1)
        self.assertEqual((v["status"], v["correct"]), ("timeout", False))
        self.assertIn("partial", open(os.path.join(self.adir, "verifier-stdout.log")).read())

    def test_verifier_timeout_kills_grandchildren(self):
        pidfile = os.path.join(self.tmp, "gc.pid")
        code = "import subprocess,sys,time;p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(60)']);open(%r,'w').write(str(p.pid));time.sleep(60)" % pidfile
        v = outcome.run_verifier([sys.executable, "-c", code], self.tree, self.adir, 1)
        self.assertEqual(v["status"], "timeout")
        pid = int(open(pidfile).read())
        deadline = __import__("time").time() + 5
        alive = True
        while alive and __import__("time").time() < deadline:
            try:
                os.kill(pid, 0)
                __import__("time").sleep(.1)
            except OSError:
                alive = False
        self.assertFalse(alive)

    def test_verifier_output_is_capped_by_watcher(self):
        v = outcome.run_verifier([sys.executable, "-c", "import sys\nwhile True: sys.stdout.write('x'*4096); sys.stdout.flush()"], self.tree, self.adir, 20, cap_bytes=100000)
        self.assertEqual((v["status"], v["correct"]), ("error", False))
        self.assertIn("cap", v["error"])

    def test_verifier_may_write_large_files_elsewhere(self):
        big = os.path.join(self.tmp, "big.bin")
        v = outcome.run_verifier([sys.executable, "-c", "open(%r,'wb').write(b'x'*5000000)" % big], self.tree, self.adir, 20, cap_bytes=1000000)
        self.assertEqual((v["status"], v["correct"]), ("passed", True))

    def test_missing_credential_source_fails_closed_and_leaves_no_home(self):
        cfg = {"codex_home": {"mode": "per-run-private", "auth_source_env": "X_AUTH"}}
        with self.assertRaises(SystemExit):
            outcome.make_codex_home(cfg, self.tmp, {"X_AUTH": os.path.join(self.tmp, "nope.json")})
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "codex-home")))

    def test_verifier_exception_is_recorded_not_raised(self):
        v = outcome.run_verifier([os.path.join(self.tmp, "no-such-verifier")], self.tree, self.adir, 5)
        self.assertEqual((v["status"], v["correct"]), ("error", False))
        self.assertIn("error", v)


class TerminalRecord(unittest.TestCase):
    """End to end with the fake agent: a missing verifier must still leave record.json, final.diff with the
    untracked file, and a verdict, instead of crashing before the record is written."""
    def test_verifier_failure_still_writes_terminal_record(self):
        tmp = tempfile.mkdtemp()
        try:
            repo = os.path.join(tmp, "repo")
            git_repo(repo)
            head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
            tasks, data, work = (os.path.join(tmp, d) for d in ("tasks", "data", "work"))
            os.makedirs(tasks)
            json.dump({"task_id": "t00", "repo": repo, "start_commit": head, "brief": "do it", "treatment_prompt_delta": "MCP-DELTA",
                       "timeout_s": 60, "verifier_argv": [os.path.join(tmp, "missing-verifier")]}, open(os.path.join(tasks, "t00.json"), "w"))
            plan = fleetbench.make_plan([{"task_id": "t00", "cohort": "confirmatory"}], "s", 4, [], 2)
            fleetbench.dump(os.path.join(data, "plan.json"), plan)
            reset = os.path.join(tmp, "reset.py")
            open(reset, "w").write("import json;print(json.dumps({'namespace':'ns','kv_entries':0,'verify_entries':0,'render_entries':0}))")
            cfg = os.path.join(tmp, "cfg.json")
            json.dump({"codex_bin": "codex", "model": "selftest", "reasoning_effort": "low", "arm_args": {"with": [], "without": []},
                       "cache_reset_argv": [sys.executable, reset], "selftest_argv": [sys.executable, os.path.join(H, "fake_agent.py")]}, open(cfg, "w"))
            rid = plan["tasks"][0]["runs"][0]["run_id"]
            fleetbench.main(["run", "--run-id", rid, "--root", data, "--tasks", tasks, "--config", cfg, "--work", work, "--selftest"])
            adir = os.path.join(data, "runs", rid, "attempt-1")
            rec = json.load(open(os.path.join(adir, "record.json")))
            self.assertTrue(rec["terminal"])
            self.assertEqual(rec["verifier_status"], "error")
            self.assertTrue(rec["outcome_capture"]["complete"])
            self.assertIn("out.txt", open(os.path.join(adir, "final.diff")).read())
            self.assertTrue(os.path.exists(os.path.join(adir, "untracked", "out.txt")))
            self.assertFalse(json.load(open(os.path.join(data, "verdicts", f"{rid}-a1.json")))["correct"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class EarlyFailure(unittest.TestCase):
    def test_failure_before_agent_launch_still_leaves_terminal_record_and_no_credential(self):
        tmp = tempfile.mkdtemp()
        try:
            repo = os.path.join(tmp, "repo")
            git_repo(repo)
            head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
            tasks, data, work = (os.path.join(tmp, d) for d in ("tasks", "data", "work"))
            os.makedirs(tasks)
            json.dump({"task_id": "t00", "repo": repo, "start_commit": head, "brief": "b", "treatment_prompt_delta": "d", "timeout_s": 60}, open(os.path.join(tasks, "t00.json"), "w"))
            plan = fleetbench.make_plan([{"task_id": "t00", "cohort": "confirmatory"}], "s", 4, [], 2)
            fleetbench.dump(os.path.join(data, "plan.json"), plan)
            reset = os.path.join(tmp, "reset.py")
            open(reset, "w").write("import sys;sys.exit(3)")
            auth = os.path.join(tmp, "auth.json")
            open(auth, "w").write("{}")
            cfg = os.path.join(tmp, "cfg.json")
            json.dump({"codex_bin": "codex", "model": "m", "reasoning_effort": "low", "arm_args": {"with": [], "without": []}, "cache_reset_argv": [sys.executable, reset],
                       "codex_home": {"mode": "per-run-private", "auth_source_env": "FLEETBENCH_TEST_AUTH"}, "selftest_argv": [sys.executable, os.path.join(H, "fake_agent.py")]}, open(cfg, "w"))
            rid = plan["tasks"][0]["runs"][0]["run_id"]
            os.environ["FLEETBENCH_TEST_AUTH"] = auth
            with self.assertRaises(SystemExit):
                fleetbench.main(["run", "--run-id", rid, "--root", data, "--tasks", tasks, "--config", cfg, "--work", work, "--selftest"])
            adir = os.path.join(data, "runs", rid, "attempt-1")
            rec = json.load(open(os.path.join(adir, "record.json")))
            self.assertTrue(rec["terminal"])
            self.assertEqual(rec["terminal_stage"], "prelaunch")
            self.assertIn("cache reset failed", rec["error"])
            self.assertFalse(os.path.exists(os.path.join(work, rid, "attempt-1", "codex-home")))
            self.assertFalse(os.path.exists(os.path.join(work, rid, "attempt-1", "tree")))
        finally:
            os.environ.pop("FLEETBENCH_TEST_AUTH", None)
            shutil.rmtree(tmp, ignore_errors=True)


class SurfaceGateInRun(unittest.TestCase):
    def test_surface_failure_aborts_before_launch_with_record_and_no_credential(self):
        tmp = tempfile.mkdtemp()
        try:
            repo = os.path.join(tmp, "repo")
            git_repo(repo)
            head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
            tasks, data, work = (os.path.join(tmp, d) for d in ("tasks", "data", "work"))
            os.makedirs(tasks)
            json.dump({"task_id": "t00", "repo": repo, "start_commit": head, "brief": "b", "treatment_prompt_delta": "d", "timeout_s": 60}, open(os.path.join(tasks, "t00.json"), "w"))
            plan = fleetbench.make_plan([{"task_id": "t00", "cohort": "confirmatory"}], "s", 4, [], 2)
            fleetbench.dump(os.path.join(data, "plan.json"), plan)
            reset = os.path.join(tmp, "reset.py")
            open(reset, "w").write("import json;print(json.dumps({'namespace':'ns','kv_entries':0,'verify_entries':0,'render_entries':0}))")
            auth = os.path.join(tmp, "auth.json")
            open(auth, "w").write("{}")
            bin_ = os.path.join(tmp, "codex")
            fake_codex(bin_, [{"name": "canva", "enabled": True, "transport": {"type": "streamable_http", "url": "https://x.example"}}])
            cfg = os.path.join(tmp, "cfg.json")
            json.dump({"codex_bin": bin_, "model": "m", "reasoning_effort": "low", "arm_args": {"with": [], "without": []}, "cache_reset_argv": [sys.executable, reset],
                       "surface_policy": {"without": {"mcp_servers": []}}, "isolation_args": [], "codex_home": {"mode": "per-run-private", "auth_source_env": "FLEETBENCH_TEST_AUTH"}}, open(cfg, "w"))
            rid = next(r["run_id"] for r in plan["tasks"][0]["runs"] if r["arm"] == "without")
            os.environ["FLEETBENCH_TEST_AUTH"] = auth
            with self.assertRaises(SystemExit):
                fleetbench.main(["run", "--run-id", rid, "--root", data, "--tasks", tasks, "--config", cfg, "--work", work])
            adir = os.path.join(data, "runs", rid, "attempt-1")
            rec = json.load(open(os.path.join(adir, "record.json")))
            self.assertEqual(rec["terminal_stage"], "prelaunch")
            self.assertIn("surface check failed", rec["error"])
            self.assertTrue(os.path.exists(os.path.join(adir, "surface-prelaunch.json")))
            self.assertFalse(os.path.exists(os.path.join(work, rid, "attempt-1", "codex-home")))
            self.assertFalse(os.path.exists(os.path.join(adir, "events.jsonl")))
        finally:
            os.environ.pop("FLEETBENCH_TEST_AUTH", None)
            shutil.rmtree(tmp, ignore_errors=True)


class RunFaults(unittest.TestCase):
    def setup_run(self, tmp, cfg_extra):
        repo = os.path.join(tmp, "repo")
        git_repo(repo)
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True).stdout.strip()
        tasks, data, work = (os.path.join(tmp, d) for d in ("tasks", "data", "work"))
        os.makedirs(tasks)
        json.dump({"task_id": "t00", "repo": repo, "start_commit": head, "brief": "b", "treatment_prompt_delta": "d", "timeout_s": 60}, open(os.path.join(tasks, "t00.json"), "w"))
        plan = fleetbench.make_plan([{"task_id": "t00", "cohort": "confirmatory"}], "s", 4, [], 2)
        fleetbench.dump(os.path.join(data, "plan.json"), plan)
        reset = os.path.join(tmp, "reset.py")
        open(reset, "w").write("import json;print(json.dumps({'namespace':'ns','kv_entries':0,'verify_entries':0,'render_entries':0}))")
        cfg = os.path.join(tmp, "cfg.json")
        base = {"codex_bin": os.path.join(tmp, "no-such-codex"), "model": "m", "reasoning_effort": "low", "arm_args": {"with": [], "without": []}, "cache_reset_argv": [sys.executable, reset], "isolation_args": []}
        base.update(cfg_extra)
        json.dump(base, open(cfg, "w"))
        rid = next(r["run_id"] for r in plan["tasks"][0]["runs"] if r["arm"] == "without")
        return ["run", "--run-id", rid, "--root", data, "--tasks", tasks, "--config", cfg, "--work", work], os.path.join(data, "runs", rid, "attempt-1")

    def test_missing_surface_policy_refuses_launch(self):
        tmp = tempfile.mkdtemp()
        try:
            argv, adir = self.setup_run(tmp, {})
            with self.assertRaises(SystemExit) as c:
                fleetbench.main(argv)
            self.assertIn("surface_policy", str(c.exception))
            self.assertFalse(os.path.exists(os.path.join(adir, "events.jsonl")))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_agent_spawn_failure_is_prelaunch_not_an_outcome(self):
        tmp = tempfile.mkdtemp()
        try:
            argv, adir = self.setup_run(tmp, {"surface_policy": {"without": {"mcp_servers": []}}})
            real = outcome.surface_check
            outcome.surface_check = lambda *a, **k: {"ok": True}
            try:
                with self.assertRaises(OSError):
                    fleetbench.main(argv)
            finally:
                outcome.surface_check = real
            rec = json.load(open(os.path.join(adir, "record.json")))
            self.assertEqual(rec["terminal_stage"], "prelaunch")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_glob_named_untracked_files_are_captured(self):
        tmp = tempfile.mkdtemp()
        try:
            tree = os.path.join(tmp, "t")
            git_repo(tree)
            for n in ("a*b", ":(glob)x", "a1b"):
                open(os.path.join(tree, n), "w").write(n)
            adir = os.path.join(tmp, "a")
            os.makedirs(adir)
            r = outcome.capture_tree(tree, adir)
            self.assertTrue(r["complete"], r)
            diff = open(os.path.join(adir, "final.diff")).read()
            for n in ("a*b", ":(glob)x", "a1b"):
                self.assertIn("+" + n, diff)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TagGuard(unittest.TestCase):
    def test_with_arm_needs_both_tags(self):
        tmp = tempfile.mkdtemp()
        try:
            repo = os.path.join(tmp, "r")
            git_repo(repo)
            self.assertFalse(fleetbench.prereg_frozen(repo))
            subprocess.run(["git", "-c", "tag.gpgsign=false", "tag", "bench-prereg-v1"], cwd=repo, check=True)
            self.assertFalse(fleetbench.prereg_frozen(repo))
            subprocess.run(["git", "-c", "tag.gpgsign=false", "tag", "bench-prereg-v2"], cwd=repo, check=True)
            self.assertTrue(fleetbench.prereg_frozen(repo))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
