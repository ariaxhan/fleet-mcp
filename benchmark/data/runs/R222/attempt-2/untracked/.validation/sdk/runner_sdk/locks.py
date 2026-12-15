"""One lock manager: every Git writer takes the repo's lock here, and recovery lives inside the lock.

A lock is an flock on ~/Library/Application Support/runner/locks/<repo>.lock holding the owner's pid. The
kernel drops an flock when its holder dies, so a killed lane never blocks the next one. Because every writer
goes through this manager, a Git index.lock found while holding the repo lock was left by a dead writer --
unless a live process outside the manager holds it open. The manager clears index.lock on acquire only
when the recorded owner is dead AND no live process holds the file open: a dead record never proves
ownership of the current lock, and a live human Git writer's lock is never removed. No lane ever touches
index.lock itself.
"""
import fcntl, hashlib, json, os, re, subprocess, time
from contextlib import contextmanager
from pathlib import Path

from . import platform

ROOT = platform.data_home() / 'locks'
WAIT_S = 600


def log(text):
    print(f'locks: {text}', flush=True)


def lock_path(repo):
    repo = str(Path(repo).resolve())
    slug = re.sub(r'[^A-Za-z0-9]+', '-', Path(repo).name).strip('-') or 'repo'
    return ROOT / f'{slug}-{hashlib.sha256(repo.encode()).hexdigest()[:12]}.lock'


def _owner(path):
    try:
        return json.loads(Path(path).read_text() or '{}')
    except (OSError, ValueError):
        return {}


def _git_dir(repo):
    out = subprocess.run(['git', 'rev-parse', '--absolute-git-dir'], cwd=repo, capture_output=True, text=True)
    return Path(out.stdout.strip()) if out.returncode == 0 else Path(repo) / '.git'


def _held_by_live_process(lock_file):
    """True when a live process has this lock file open: the lock belongs to a live writer, not to the
    dead recorded owner. Git creates index.lock O_EXCL and holds the fd until it unlocks, so an open
    fd is the ownership proof a dead pid record can never give. A lookup failure fails safe (held):
    a lock whose ownership cannot be proved is never deleted."""
    target = os.path.realpath(lock_file)
    proc = Path('/proc')
    if proc.is_dir():
        try:
            for pid_dir in proc.iterdir():
                if not pid_dir.name.isdigit():
                    continue
                try:
                    fds = (pid_dir / 'fd').iterdir()
                except OSError:
                    continue
                for fd in fds:
                    try:
                        if os.path.realpath(fd) == target:
                            return True
                    except OSError:
                        continue
        except OSError:
            return True
        return False
    try:
        out = subprocess.run(['lsof', '-F', 'p', '--', str(lock_file)], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return True
    return any(line.startswith('p') and line[1:].strip().isdigit() for line in out.stdout.splitlines())


def _clear_stale(repo, previous):
    """The previous holder died holding the lock (a clean release empties the record): release its lock and
    the index.lock it left mid-commit, and say whose it was -- but only when no live process holds that
    index.lock open. A dead record never establishes ownership of the current lock: a live human's own Git
    outside the manager keeps its lock."""
    pid = previous.get('pid')
    if not pid or platform.process_alive(pid):
        return
    log(f'released lock on {repo} held by dead pid {pid}')
    stale = _git_dir(repo) / 'index.lock'
    if stale.exists():
        if _held_by_live_process(stale):
            log(f'kept index.lock in {repo}: a live process holds it; dead pid {pid} does not own it')
            return
        stale.unlink(missing_ok=True)
        log(f'removed index.lock in {repo} left by dead pid {pid}')


@contextmanager
def hold(repo, owner=None, wait_s=WAIT_S):
    """Exclusive per-repo lock. Blocks up to wait_s, then raises TimeoutError (a live writer is slow)."""
    path = lock_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    deadline = time.monotonic() + wait_s
    try:
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f'{repo}: lock held by live pid {_owner(path).get("pid")}')
                time.sleep(0.05)
        previous = _owner(path)
        _clear_stale(repo, previous)
        record = json.dumps({'pid': os.getpid(), 'owner': owner or '', 'since': time.time()}).encode()
        os.ftruncate(fd, 0)
        os.pwrite(fd, record, 0)
        try:
            yield
        finally:
            os.ftruncate(fd, 0)
    finally:
        os.close(fd)  # closing drops the flock


def git(repo, *args, owner=None, timeout=300):
    """Run one Git write under the repo lock."""
    with hold(repo, owner):
        return subprocess.run(['git', *map(str, args)], cwd=repo, capture_output=True, text=True, timeout=timeout)


def recover(repo):
    """A dead lane's lock: if no live process holds it, clear its record and any index.lock it left."""
    path = lock_path(repo)
    if not path.exists():
        return False
    previous = _owner(path)
    if previous.get('pid') and platform.process_alive(previous['pid']):
        return False
    with hold(repo, 'recover', wait_s=0):
        pass
    return True
