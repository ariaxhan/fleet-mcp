#!/usr/bin/env python3
"""Automatic edit tracking: no agent ever claims a file, and none steps on another's.

Every write tool (Claude Edit/Write/MultiEdit/NotebookEdit, Codex apply_patch) turns its paths red
for the session that wrote them; a shell command turns red whatever it newly changed (git status
before and after). A write to a path that is red for another live session is denied, the writer is
recorded as a waiter, and it is told through its inbox when the path turns green. Green means: clean
in every known checkout of the repo AND its last commit is on origin/<default>. A dead owner's dirty paths are saved as a patch and
taken over by the next writer; nothing is ever committed or discarded here.

Stdlib only and loaded by path from hooks, so it never imports the rest of nexus. Every failure of
the tracker itself allows the write and logs: it must never block on its own failure.
"""
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

MODE = 'enforce'  # 'enforce' denies; 'shadow' logs would-deny and allows; 'off'. NEXUS_EDITS_MODE overrides.
HOME = Path(os.environ.get('NEXUS_EDITS_HOME') or Path.home() / 'Library/Application Support/nexus')
ORPHAN_AFTER = 1800
SUBAGENT_IDLE = 600     # a subagent with no hook traffic for this long and no stop seen is not live
SWEEP_EVERY = 60
SHELL_QUICK = 3  # a longer command owns only the changed paths it names: others may edit meanwhile
WRITERS = {'Edit', 'Write', 'MultiEdit', 'NotebookEdit'}
PATCHERS = {'apply_patch', 'ApplyPatch'}
SHELLS = {'Bash', 'shell', 'exec_command', 'local_shell', 'unified_exec'}
# One pattern for decoded patch text and for raw transcript lines (land-gate.py reuses it).
PATCHED = re.compile(r'\*\*\* (?:Add|Update|Delete) File: ([^\\"\n]+)|\*\*\* Move to: ([^\\"\n]+)')

SCHEMA = """
CREATE TABLE IF NOT EXISTS edits(repo TEXT, path TEXT, owner TEXT, agent TEXT, checkout TEXT, ts REAL,
  state TEXT DEFAULT 'red', PRIMARY KEY(repo, path));
CREATE TABLE IF NOT EXISTS sessions(owner TEXT PRIMARY KEY, agent TEXT, pid INTEGER, flight TEXT,
  seen REAL, ended REAL, dead REAL);
CREATE TABLE IF NOT EXISTS waiters(repo TEXT, path TEXT, owner TEXT, flight TEXT, ts REAL,
  PRIMARY KEY(repo, path, owner));
CREATE TABLE IF NOT EXISTS checkouts(repo TEXT, root TEXT, PRIMARY KEY(repo, root));
CREATE TABLE IF NOT EXISTS shell(key TEXT PRIMARY KEY, owner TEXT, snap TEXT, ts REAL);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v REAL);
"""


def mode():
    return os.environ.get('NEXUS_EDITS_MODE') or MODE


def home():
    return Path(os.environ.get('NEXUS_EDITS_HOME') or HOME)


def connect():
    home().mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(str(home() / 'edits.sqlite'), timeout=15, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('PRAGMA busy_timeout=15000')
    db.executescript(SCHEMA)
    return db


def log(kind, **row):
    try:
        path = home() / 'edits' / 'log.jsonl'
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('a') as f:
            f.write(json.dumps({'ts': round(time.time(), 3), 'kind': kind, **row}, sort_keys=True) + '\n')
    except OSError:
        pass


def git(root, *args, timeout=20):
    try:
        p = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})
    except (OSError, subprocess.TimeoutExpired):
        return None
    return p.stdout if p.returncode == 0 else None


def normalize(url):
    """git@github.com:A/B.git, https://github.com/A/B, ssh://git@github.com:22/A/B -> github.com/a/b."""
    u = re.sub(r':\d+/', '/', url.strip()) if '://' in url else url.strip()
    m = re.match(r'^(?:[\w+.-]+://)?(?:[^@/]+@)?([^/:]+)[:/](.+?)(?:\.git)?/*$', u)
    if not m or u.startswith(('/', '.', 'file:')):
        return os.path.realpath(u.replace('file://', ''))
    return (m.group(1) + '/' + m.group(2)).lower()


_REPO_IDS = {}


def repo_id(root):
    if root not in _REPO_IDS:
        url = (git(root, 'remote', 'get-url', 'origin') or '').strip()
        _REPO_IDS[root] = normalize(url) if url else os.path.realpath(root)
    return _REPO_IDS[root]


def toplevel(path):
    probe = path if os.path.isdir(path) else os.path.dirname(path)
    while probe and not os.path.isdir(probe) and probe != os.path.dirname(probe):
        probe = os.path.dirname(probe)
    out = git(probe, 'rev-parse', '--show-toplevel')
    return os.path.realpath(out.strip()) if out else None


def locate(path, cwd):
    """(repo, rel, root) for a path in a git checkout and not ignored, else None."""
    full = os.path.realpath(os.path.join(cwd or os.getcwd(), os.path.expanduser(path)))
    root = toplevel(full)
    if not root:
        return None
    rel = os.path.relpath(full, root)
    if rel == '.' or rel.startswith('..') or rel == '.git' or rel.startswith('.git/'):
        return None
    if subprocess.run(['git', '-C', root, 'check-ignore', '-q', '--', rel], capture_output=True).returncode == 0:
        return None
    return repo_id(root), rel, root


def tool_paths(name, tool_input):
    """Paths a write tool will change (renames give both)."""
    data = tool_input if isinstance(tool_input, dict) else {'command': tool_input}
    if name in WRITERS:
        p = data.get('file_path') or data.get('notebook_path') or data.get('path')
        return [p] if p else []
    text = data.get('patch') or data.get('input') or data.get('command') or ''
    text = ' '.join(text) if isinstance(text, list) else str(text)
    if name in PATCHERS or '*** Begin Patch' in text:
        return [(a or b).strip() for a, b in PATCHED.findall(text)]
    return []


def fingerprint(path):
    """Content digest (mtime for big files): a stash/pop or touch that restores bytes is no edit."""
    try:
        st = os.stat(path)
        if st.st_size > 1 << 20 or not os.path.isfile(path):
            return 'm%d' % st.st_mtime_ns
        with open(path, 'rb') as f:
            return hashlib.sha1(f.read()).hexdigest()
    except OSError:
        return ''


def status(root):
    """{rel: (code, fingerprint)} of every dirty path in a checkout; renames give both paths."""
    out = git(root, 'status', '--porcelain=v1', '-z', '--ignore-submodules=all')
    if out is None:
        return None
    parts, res, i = out.split('\0'), {}, 0
    while i < len(parts):
        entry = parts[i]
        i += 1
        if len(entry) < 4:
            continue
        code, rel = entry[:2], entry[3:]
        names = [rel]
        if code[0] in 'RC' and i < len(parts):
            names.append(parts[i])
            i += 1
        for n in names:
            res[n] = (code, fingerprint(os.path.join(root, n)))
    return res


# ---------------------------------------------------------------- sessions

def agent_process():
    """(pid, harness) of the nearest claude/codex ancestor, else (None, '')."""
    out = subprocess.run(['ps', '-axo', 'pid=,ppid=,comm='], capture_output=True, text=True).stdout
    table = {}
    for line in out.splitlines():
        bits = line.split(None, 2)
        if len(bits) == 3 and bits[0].isdigit():
            table[int(bits[0])] = (int(bits[1]), os.path.basename(bits[2]).lower())
    pid = os.getppid()
    for _ in range(12):
        if pid not in table:
            break
        ppid, comm = table[pid]
        if comm in ('claude', 'codex') or comm.startswith('codex'):
            return pid, 'codex' if comm.startswith('codex') else 'claude'
        pid = ppid
    return None, ''


def identity(event, pid=None, harness=''):
    sid = event.get('session_id') or os.environ.get('CODEX_THREAD_ID') or 'unknown-session'
    aid = event.get('agent_id')
    owner = f'{sid}/{aid}' if aid else sid
    agent = harness or ('codex' if 'turn_id' in event else 'claude')
    if event.get('agent_type'):
        agent += ':' + str(event['agent_type'])
    flight = os.environ.get('NEXUS_FLIGHT')
    if flight:
        agent += ' flight ' + flight
    return {'owner': owner, 'agent': agent, 'pid': pid, 'flight': flight, 'sub': bool(aid)}


def see(db, me, now):
    db.execute('INSERT INTO sessions(owner, agent, pid, flight, seen) VALUES(?,?,?,?,?) '
               'ON CONFLICT(owner) DO UPDATE SET seen=excluded.seen, pid=COALESCE(excluded.pid, pid), '
               'agent=excluded.agent, ended=NULL, dead=NULL',
               (me['owner'], me['agent'], me['pid'], me['flight'], now))


def pid_alive(pid):
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def alive(db, owner, now):
    if owner == 'unknown':
        return False
    s = db.execute('SELECT * FROM sessions WHERE owner=?', (owner,)).fetchone()
    if not s or s['ended']:
        return False
    if '/' in owner and now - (s['seen'] or 0) > SUBAGENT_IDLE:
        return False
    if s['pid']:
        return pid_alive(s['pid'])
    return now - (s['seen'] or 0) < ORPHAN_AFTER


# ---------------------------------------------------------------- write guard

def save_patch(owner, root, rels, now):
    body = git(root, 'diff', 'HEAD', '--', *rels) or ''
    for rel in rels:
        if git(root, 'ls-files', '--error-unmatch', '--', rel) is None and os.path.isfile(os.path.join(root, rel)):
            p = subprocess.run(['git', '-C', root, 'diff', '--no-index', '--', '/dev/null', rel],
                               capture_output=True, text=True)
            body += p.stdout
    if not body:
        return None
    out = home() / 'orphans' / f"{owner.replace('/', '_')}-{int(now)}.patch"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('a') as f:
        f.write(body)
    return str(out)


def ancestors(rel):
    bits = rel.split('/')
    return [rel] + ['/'.join(bits[:i]) + '/' for i in range(1, len(bits))]


def holder(db, repo, rel):
    marks = ancestors(rel)
    q = 'SELECT * FROM edits WHERE repo=? AND path IN (%s)' % ','.join('?' * len(marks))
    return db.execute(q, (repo, *marks)).fetchall()


def touch(db, me, targets, now=None, shell=False):
    """Record targets as red for me unless another live session holds one. Returns blocked rows.

    One BEGIN IMMEDIATE transaction: of two simultaneous writers exactly one wins.
    """
    now = now or time.time()
    blocked, enforce = [], mode() == 'enforce'
    db.execute('BEGIN IMMEDIATE')
    try:
        see(db, me, now)
        for repo, rel, root in targets:
            db.execute('INSERT OR IGNORE INTO checkouts VALUES(?,?)', (repo, root))
            for row in holder(db, repo, rel):
                if row['owner'] != me['owner'] and alive(db, row['owner'], now):
                    blocked.append((repo, rel, root, row))
        if blocked and not shell:
            log('deny' if enforce else 'would-deny', owner=me['owner'], agent=me['agent'],
                paths=[[r, p] for r, p, _, _ in blocked], holders=[b[3]['owner'] for b in blocked])
            if enforce:
                for repo, rel, _, _ in blocked:
                    db.execute('INSERT OR REPLACE INTO waiters VALUES(?,?,?,?,?)',
                               (repo, rel, me['owner'], me['flight'], now))
                db.execute('COMMIT')
                return blocked
        held = {(r, p) for r, p, _, _ in blocked}
        for repo, rel, root in targets:
            if (repo, rel) in held:
                if shell:
                    log('shell-overlap', owner=me['owner'], repo=repo, path=rel)
                continue
            row = db.execute('SELECT * FROM edits WHERE repo=? AND path=?', (repo, rel)).fetchone()
            if row and row['owner'] not in (me['owner'], 'unknown'):
                patch = save_patch(row['owner'], row['checkout'] or root, [rel], now)
                log('takeover', owner=me['owner'], previous=row['owner'], repo=repo, path=rel, patch=patch)
            db.execute('INSERT OR REPLACE INTO edits VALUES(?,?,?,?,?,?,?)',
                       (repo, rel, me['owner'], me['agent'], root, now, 'red'))
        db.execute('COMMIT')
    except BaseException:
        db.execute('ROLLBACK')
        raise
    return blocked


def deny_message(blocked):
    lines = []
    for _, rel, _, row in blocked:
        lines.append(f"{rel} is being changed by session {row['owner']} ({row['agent']}); work on your other "
                     f"files first or wait until it lands. You will be told when it is free.")
    return '\n'.join(lines)


# ---------------------------------------------------------------- shell attribution

def shell_roots(cwd, command):
    roots = []
    for target in [cwd] + [a or b for a, b in re.findall(r"(?:^|[;&|(]\s*)cd\s+([^\s;&|)]+)|git\s+-C\s+(\S+)",
                                                         command or '')]:
        target = os.path.expanduser(str(target).strip('\'"'))
        root = toplevel(os.path.realpath(os.path.join(cwd or '/', target)))
        if root and root not in roots:
            roots.append(root)
    return roots[:3]


def shell_before(db, key, me, cwd, command):
    snap = {'command': command, 'roots': {root: status(root) for root in shell_roots(cwd, command)}}
    db.execute('INSERT OR REPLACE INTO shell VALUES(?,?,?,?)', (key, me['owner'], json.dumps(snap), time.time()))


def shell_after(db, key, me, now=None):
    row = db.execute('SELECT * FROM shell WHERE key=?', (key,)).fetchone()
    if not row:
        return []
    db.execute('DELETE FROM shell WHERE key=? OR ts<?', (key, time.time() - 86400))
    targets, snap = [], json.loads(row['snap'])
    if 'roots' not in snap:  # written before commands were kept
        snap = {'command': '', 'roots': snap}
    quick, command = time.time() - row['ts'] < SHELL_QUICK, snap['command']
    for root, before in snap['roots'].items():
        after = status(root)
        if before is None or after is None:
            continue
        for rel, mark in after.items():
            named = quick or os.path.basename(rel.rstrip('/')) in command
            if named and tuple(before.get(rel) or ()) != tuple(mark) and locate(rel, root):
                targets.append((repo_id(root), rel, root))
    if targets:
        touch(db, me, targets, now, shell=True)
    return targets


# ---------------------------------------------------------------- sweep: red -> green

def last_commit(root, rel):
    out = git(root, 'log', '-1', '--format=%H', '--', rel)
    return out.strip() if out and out.strip() else None


def is_ancestor(root, sha, ref):
    return subprocess.run(['git', '-C', root, 'merge-base', '--is-ancestor', sha, ref],
                          capture_output=True).returncode == 0


def landed(repo, rel, roots):
    """(True, sha) once the path's last commit in every checkout is on origin's default (and deployed)."""
    sha_seen = None
    for root in roots:
        sha = last_commit(root, rel)
        if not sha:
            continue
        base = (git(root, 'rev-parse', '--abbrev-ref', 'origin/HEAD') or 'origin/main').strip()
        if not is_ancestor(root, sha, base):
            return False, sha
        sha_seen = sha_seen or sha
    return True, sha_seen


def notify(owner, flight, repo, rel, sha):
    line = {'ts': time.time(), 'repo': repo, 'path': rel, 'sha': sha,
            'message': f"{rel} is free now; it landed in {sha[:12] if sha else 'no commit (change dropped)'}"}
    targets = [owner.replace('/', '_')] + (['flight-' + flight] if flight else [])
    for name in targets:
        path = home() / 'edits' / 'inbox' / f'{name}.jsonl'
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('a') as f:
            f.write(json.dumps(line, sort_keys=True) + '\n')


def due(db, now):
    row = db.execute("SELECT v FROM meta WHERE k='swept'").fetchone()
    return not row or now - row['v'] >= SWEEP_EVERY


def sweep(db, now=None, force=False):
    now = now or time.time()
    db.execute('BEGIN IMMEDIATE')
    if not force and not due(db, now):
        db.execute('COMMIT')
        return None
    db.execute("INSERT OR REPLACE INTO meta VALUES('swept', ?)", (now,))
    db.execute('COMMIT')
    report = {'green': [], 'orphaned': [], 'unknown': 0}
    checkouts = {}
    for c in db.execute('SELECT * FROM checkouts').fetchall():
        if os.path.isdir(c['root']):
            checkouts.setdefault(c['repo'], []).append(c['root'])
    dirty = {root: status(root) for roots in checkouts.values() for root in roots}
    rows = {(r['repo'], r['path']): r for r in db.execute('SELECT * FROM edits').fetchall()}
    for repo, roots in checkouts.items():  # dirt nobody recorded is red for 'unknown'
        for root in roots:
            for rel in dirty.get(root) or {}:
                if (repo, rel) not in rows and not holder(db, repo, rel):
                    db.execute('INSERT OR IGNORE INTO edits VALUES(?,?,?,?,?,?,?)',
                               (repo, rel, 'unknown', 'unknown', root, now, 'red'))
                    report['unknown'] += 1
    orphans = {}
    for (repo, rel), row in rows.items():
        roots = checkouts.get(repo) or ([row['checkout']] if row['checkout'] and os.path.isdir(row['checkout']) else [])
        if not roots:
            continue
        def dirty_in(root):
            d = dirty.get(root)
            if d is None:
                d = dirty[root] = status(root) or {}
            return any(p == rel or (rel.endswith('/') and p.startswith(rel)) for p in d)
        if any(dirty_in(r) for r in roots):
            if row['owner'] != 'unknown' and row['state'] != 'orphaned' and not alive(db, row['owner'], now):
                s = db.execute('SELECT dead, ended FROM sessions WHERE owner=?', (row['owner'],)).fetchone()
                dead = (s and (s['dead'] or s['ended'])) or now
                db.execute('UPDATE sessions SET dead=COALESCE(dead, ?) WHERE owner=?', (dead, row['owner']))
                if now - dead > ORPHAN_AFTER:
                    orphans.setdefault((row['owner'], row['checkout'] or roots[0]), []).append((repo, rel))
            continue
        ok, sha = landed(repo, rel, roots)
        if not ok:
            continue
        db.execute('BEGIN IMMEDIATE')
        db.execute('DELETE FROM edits WHERE repo=? AND path=? AND ts=?', (repo, rel, row['ts']))
        waiting = db.execute('SELECT * FROM waiters WHERE repo=? AND path=?', (repo, rel)).fetchall()
        db.execute('DELETE FROM waiters WHERE repo=? AND path=?', (repo, rel))
        db.execute('COMMIT')
        for w in waiting:
            notify(w['owner'], w['flight'], repo, rel, sha)
        report['green'].append([repo, rel, sha])
    for (owner, root), paths in orphans.items():
        patch = save_patch(owner, root, [p for _, p in paths], now)
        for repo, rel in paths:
            db.execute("UPDATE edits SET state='orphaned' WHERE repo=? AND path=?", (repo, rel))
        log('orphan', owner=owner, paths=[p for _, p in paths], patch=patch)
        report['orphaned'].append([owner, patch])
    if report['green'] or report['orphaned']:
        log('sweep', **report)
    return report


def spawn_sweep():
    subprocess.Popen([sys.executable, os.path.abspath(__file__), 'sweep'], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ---------------------------------------------------------------- inbox

def take_inbox(owner):
    path = home() / 'edits' / 'inbox' / f"{owner.replace('/', '_')}.jsonl"
    if not path.exists():
        return []
    taken = path.with_suffix(f'.taken-{os.getpid()}')
    try:
        os.rename(path, taken)  # atomic: each line is delivered exactly once
    except OSError:
        return []
    lines = [json.loads(x)['message'] for x in taken.read_text().splitlines() if x.strip()]
    taken.unlink()
    return lines


# ---------------------------------------------------------------- hook

def handle(event, pid=None, harness='', now=None):
    """One hook event -> (exit code, stdout, stderr)."""
    if mode() == 'off':
        return 0, '', ''
    now = now or time.time()
    me = identity(event, pid, harness)
    name, kind = event.get('tool_name') or '', event.get('hook_event_name') or ''
    db = connect()
    try:
        if kind in ('SubagentStop', 'SessionEnd'):
            db.execute('UPDATE sessions SET ended=? WHERE owner=?', (now, me['owner']))
            return 0, '', ''
        code, err = 0, ''
        if kind == 'PreToolUse' and (name in WRITERS or name in PATCHERS):
            targets = [t for p in tool_paths(name, event.get('tool_input') or {}) if (t := locate(p, event.get('cwd')))]
            blocked = touch(db, me, targets, now) if targets else []
            if blocked and mode() == 'enforce':
                code, err = 2, deny_message(blocked)
        elif kind == 'PreToolUse' and name in SHELLS:
            data = event.get('tool_input') or {}
            command = data.get('command') if isinstance(data, dict) else data
            command = ' '.join(command) if isinstance(command, list) else str(command or '')
            shell_before(db, event.get('tool_use_id') or me['owner'], me, event.get('cwd'), command)
        elif kind == 'PostToolUse' and name in SHELLS:
            shell_after(db, event.get('tool_use_id') or me['owner'], me, now)
        elif kind in ('PostToolUse', 'UserPromptSubmit'):
            db.execute('UPDATE sessions SET seen=? WHERE owner=?', (now, me['owner']))
        if due(db, now):
            spawn_sweep()
    finally:
        db.close()
    inbox = take_inbox(me['owner'])
    out = ''
    if inbox and code == 0 and kind in ('PreToolUse', 'PostToolUse', 'UserPromptSubmit'):
        out = json.dumps({'hookSpecificOutput': {'hookEventName': kind, 'additionalContext': '\n'.join(inbox)}})
    elif inbox:
        err = '\n'.join([err, *inbox]).strip()
    return code, out, err


def hook(stdin=sys.stdin):
    try:
        event = json.load(stdin)
    except ValueError:
        return 0
    try:
        pid, harness = agent_process()
        code, out, err = handle(event, pid, harness)
    except Exception as exc:  # the tracker never blocks on its own failure
        log('error', error=f'{type(exc).__name__}: {exc}', tool=event.get('tool_name'),
            event=event.get('hook_event_name'))
        return 0
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    return code


def show():
    db = connect()
    for r in db.execute("SELECT * FROM edits WHERE owner!='unknown' ORDER BY repo, path"):
        print(f"{r['state']:8} {r['repo']}:{r['path']}  {r['owner']} ({r['agent']}) {time.ctime(r['ts'])}")
    unknown = db.execute("SELECT COUNT(*) FROM edits WHERE owner='unknown'").fetchone()[0]
    print(f'{unknown} dirty paths with no recorded writer (unknown)')
    return 0


def main(argv):
    cmd = argv[0] if argv else 'status'
    if cmd == 'hook':
        return hook()
    if cmd == 'sweep':
        try:
            print(json.dumps(sweep(connect(), force=len(argv) > 1 and argv[1] == '--force')))
        except Exception as exc:
            log('error', error=f'sweep {type(exc).__name__}: {exc}')
            return 1
        return 0
    if cmd == 'status':
        return show()
    print('usage: edits.py hook|sweep [--force]|status', file=sys.stderr)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
