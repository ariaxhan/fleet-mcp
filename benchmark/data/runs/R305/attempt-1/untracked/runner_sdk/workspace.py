"""Workspaces: what a client repo brings to the runner. The runner core names no client.

Register a repo: read and inspect it, write ONE file (a .py module, or a package dir for a workspace with
code), then `python3.12 -m runner register <path>`. config.json "workspaces" is the one central list.
Every name is optional except NAME and REPOS:
  NAME           lane group name (and account scope when ACCOUNTS is set)
  TITLE          display name (Office category); defaults to NAME
  REPOS          lowercase repos this workspace owns: 'org/' (whole org) or exact 'owner/repo'
  INTAKE         GitHub repos/globs whose open issues become tasks (defaults to none)
  LANES          max concurrent agents for this workspace, set from its size and work volume at setup
  ACCOUNTS       {account: {'cli': 'claude'|'codex', 'home': Path}}; absent = the personal accounts
  SCHEDULES      extra schedules.json-shaped jobs
  REVIEWS        task sources that may finish done with no commit
  BROWSER        extra words that route a task to a browser-capable agent
  HUMAN_GATE     extra regex: a blocker matching it waits for a human
  PEOPLE         names a blocker may wait on besides Aria (label + Office category, never Needs You)
  PEOPLE_GATE    {name: regex} matching a blocker that waits on that person; default the name itself
  TIMINGS        Path of a step-timings jsonl, for runner.report
  DIRECTIVES     Path of a directives markdown file; a hold writes a `## hold-<ref>` entry, its wake deletes it
  checkout(repo) -> Path | None
  prompt(task, body) -> str          extra prompt text for its tasks
   verify(task, result, path, since) -> None | str | NotImplemented
                                      registered authenticated production proof; fallback for unhandled tasks
  classify(title, body, labels, repo, source) -> (priority, reason) | None
  lesson_key(title) -> str | None    tasks with the same key never run at once
  ingest(db, cfg) -> dict            extra intake (chat, calls); counts, errors under 'errors'
  tick(db)                           ambient work each runner tick
Run a workspace module: python3.12 -m runner.workspace <NAME> <module> [args]
Print the registry as JSON (Office categories): python3.12 -m runner.workspace --registry
"""
import datetime, importlib, importlib.util, json, os, sqlite3, sys, time
from pathlib import Path

from . import store

_loaded = None


def load():
    global _loaded
    if _loaded is None:
        if os.environ.get('RUNNER_NO_WORKSPACES'):  # tests: the core alone, or a fake set via set_loaded()
            _loaded = []
            return _loaded
        try:
            dirs = json.loads((store.HOME / 'config.json').read_text()).get('workspaces', [])
        except (OSError, ValueError):
            dirs = []
        _loaded = []
        for d in dirs:
            d = Path(d).expanduser()
            if d.suffix == '.py':
                name = 'ws_' + d.stem.replace('-', '_').replace('.', '_')
                spec = importlib.util.spec_from_file_location(name, d)
            else:
                name = 'ws_' + d.parent.name.replace('-', '_')
                spec = importlib.util.spec_from_file_location(name, d / '__init__.py', submodule_search_locations=[str(d)])
            mod = importlib.util.module_from_spec(spec)
            sys.modules[name] = mod
            try:
                spec.loader.exec_module(mod)
            except Exception as e:  # noqa: BLE001 - a broken workspace is reported, the runner keeps serving the rest
                print(f'workspace {d}: {e}', flush=True)
                continue
            _loaded.append(mod)
    return _loaded


POLICY = store.HOME / 'workspace-policy.json'


def cutoff(name):
    """Personal-host retirement policy; workspace ownership survives retirement."""
    try:
        value = json.loads(POLICY.read_text()).get(name, {}).get('active_until')
        if value:
            stamp = datetime.datetime.fromisoformat(value)
            if stamp.tzinfo is None:
                raise ValueError('workspace cutoff requires a timezone')
            return stamp.timestamp()
    except FileNotFoundError:
        return None
    return None


def active(name, now=None):
    name = getattr(name, 'NAME', name)
    end = cutoff(name)
    return end is None or (time.time() if now is None else now) < end


def group(repo):
    """Lane group of a repo: its workspace's NAME, else 'personal'."""
    w = for_repo(repo)
    return w.NAME if w else 'personal'


def lanes(cfg):
    """{group: max concurrent agents}."""
    out = {getattr(w, 'NAME'): int(getattr(w, 'LANES', 2)) for w in load()}
    out.setdefault('personal', int(cfg.get('personal_lanes', 2)))
    return out


def register(path):
    """Validate a workspace file or dir by loading it, then add it to config.json "workspaces"."""
    global _loaded
    path = str(Path(path).expanduser().resolve())
    cfgp = store.HOME / 'config.json'
    cfg = json.loads(cfgp.read_text())
    old = list(cfg.get('workspaces', []))
    cfg['workspaces'] = old + ([path] if path not in old else [])
    cfgp.write_text(json.dumps(cfg, indent=2))
    _loaded = None
    mods = load()
    w = next((m for m in mods if getattr(m, '__file__', '') and Path(m.__file__).resolve().as_posix().startswith(path)), None)
    if not w or not getattr(w, 'NAME', None) or not getattr(w, 'REPOS', None):
        cfg['workspaces'] = old
        cfgp.write_text(json.dumps(cfg, indent=2))
        raise SystemExit(f'not registered: {path} must load and define NAME and REPOS')
    return f"registered {w.NAME}: repos {list(w.REPOS)}, lanes {getattr(w, 'LANES', 2)}, intake {list(getattr(w, 'INTAKE', []))}"


def set_loaded(mods):
    global _loaded
    _loaded = list(mods)


def for_repo(repo):
    r = (repo or '').lower()
    for w in load():
        if any(r == p or (p.endswith('/') and r.startswith(p)) for p in getattr(w, 'REPOS', ())):
            return w
    return None


def named(name):
    return next((w for w in load() if getattr(w, 'NAME', None) == name), None)


def call(repo, fn, *args, default=None):
    w = for_repo(repo)
    f = w and getattr(w, fn, None)
    return f(*args) if f else default


def collect(attr):
    out = []
    for w in load():
        if attr in ('INTAKE', 'SCHEDULES', 'GRANOLA_ROUTES') and not active(w):
            continue
        v = getattr(w, attr, None)
        if v:
            out.extend([v] if isinstance(v, str) else v)  # one regex string is one entry, not its characters
    return out


def registry(db_path=None):
    """Every loaded workspace with live task counts: what the Office shows as categories."""
    counts = {}
    try:
        db = sqlite3.connect(f'file:{Path(db_path or store.HOME / "runner.sqlite")}?mode=ro', uri=True, timeout=10)
        try:
            cols = [c[1] for c in db.execute('PRAGMA table_info(tasks)')]
            who = "CASE WHEN state='blocked' AND owner!='aria' THEN 'people' ELSE state END" if 'owner' in cols else 'state'
            for repo, state, n in db.execute(f"SELECT repo, {who}, COUNT(*) FROM tasks WHERE state IN ('running','queued','blocked','hold') GROUP BY 1, 2"):
                w = for_repo(repo)
                if w:
                    c = counts.setdefault(w.NAME, {})
                    c[state] = c.get(state, 0) + n
        finally:
            db.close()
    except sqlite3.Error:
        pass
    return [{'name': w.NAME, 'title': getattr(w, 'TITLE', None) or w.NAME, 'repos': list(w.REPOS),
             'lanes': int(getattr(w, 'LANES', 2)),
             **{k: counts.get(w.NAME, {}).get(k, 0) for k in ('running', 'queued', 'blocked', 'hold', 'people')}} for w in load()]


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if args == ['--registry']:
        print(json.dumps(registry()))
        return 0
    w = named(args[0])
    if not w:
        raise SystemExit(f'no workspace {args[0]!r} in config.json')
    sys.argv = args[1:]
    m = importlib.import_module(f'{w.__name__}.{sys.argv[0]}')
    return m.main()


if __name__ == '__main__':
    sys.exit(main())
