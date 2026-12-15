"""Serialize fast-forward publication without touching shared working files or index."""
import fcntl, hashlib, subprocess, sys, os
from pathlib import Path

from . import store


def land(checkout, run=subprocess.run, commit=None):
    env = dict(os.environ)
    for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR', 'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES', 'GIT_NAMESPACE', 'GIT_GRAFT_FILE', 'GIT_SHALLOW_FILE'):
        env.pop(key, None)

    custody_fd = None

    def git_run(*args, **kwargs):
        return run(*args, env=env, pass_fds=(() if custody_fd is None else (custody_fd,)), **kwargs)

    checkout = str(Path(checkout).resolve())
    inherited = env.get('TBS_GIT_LOCK_FD')
    if inherited is not None:
        try:
            custody_fd = int(inherited)
            gd = git_run(['git', 'rev-parse', '--absolute-git-dir'], cwd=checkout,
                         capture_output=True, text=True, timeout=600)
            expected = os.stat(Path(gd.stdout.strip()) / 'vault-git.lock')
            actual = os.fstat(custody_fd)
            if gd.returncode or (expected.st_dev, expected.st_ino) != (actual.st_dev, actual.st_ino):
                raise ValueError('inherited lock does not belong to explicit checkout')
            fcntl.flock(custody_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except (OSError, ValueError):
            print('land refused: invalid inherited repository lock custody', file=sys.stderr)
            return 1
    lock = store.HOME / 'locks' / (hashlib.sha256(checkout.encode()).hexdigest()[:16] + '.lock')
    lock.parent.mkdir(parents=True, exist_ok=True)
    with open(lock, 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        default = git_run(['git', 'symbolic-ref', '--quiet', '--short', 'refs/remotes/origin/HEAD'],
                      cwd=checkout, capture_output=True, text=True, timeout=600)
        branch = default.stdout.strip().removeprefix('origin/')
        if default.returncode or not branch or branch == default.stdout.strip():
            print(f'land failed: cannot determine origin default branch for {checkout}', file=sys.stderr)
            return 1
        # Never recurse into submodules: land moves only this repo's own commits.
        git = ['git', '-c', 'submodule.recurse=false']
        args = git + ['fetch', '--no-write-fetch-head', '--no-recurse-submodules', 'origin',
                      f'+refs/heads/{branch}:refs/remotes/origin/{branch}']
        fetched = git_run(args, cwd=checkout, capture_output=True, text=True, timeout=600)
        if fetched.returncode:
            print(f'land failed at {" ".join(args)}:\n{fetched.stdout}{fetched.stderr}', file=sys.stderr)
            return 1
        selected = commit or 'HEAD'
        if commit and (len(commit) != 40 or any(c not in '0123456789abcdef' for c in commit)):
            print('land failed: selected commit must be a full immutable SHA', file=sys.stderr)
            return 1
        snapshot = git_run(['git', 'rev-parse', '--verify', selected + '^{commit}'],
                       cwd=checkout, capture_output=True, text=True, timeout=600)
        resolved = snapshot.stdout.strip()
        if commit and resolved != commit:
            print('land failed: selected SHA is not an exact commit object', file=sys.stderr)
            return 1
        commit = resolved
        if snapshot.returncode or len(commit) != 40 or any(c not in '0123456789abcdef' for c in commit):
            print('land failed: cannot resolve immutable HEAD commit', file=sys.stderr)
            return 1
        ancestor = git_run(git + ['merge-base', '--is-ancestor', f'refs/remotes/origin/{branch}', commit],
                       cwd=checkout, capture_output=True, text=True, timeout=600)
        if ancestor.returncode:
            print('land refused: remote default is not an ancestor of the selected commit snapshot, or ancestry could not be read. '
                  'Local commits and working files are retained. Reconcile committed histories explicitly '
                  'after preserving unrelated work; landing never rebases or stashes a shared checkout.\n'
                  + ancestor.stderr, file=sys.stderr)
            return 1
        args = git + ['push', '--recurse-submodules=no', 'origin', f'{commit}:{branch}']
        p = git_run(args, cwd=checkout, capture_output=True, text=True, timeout=600)
        if p.returncode:
            print(f'land failed at {" ".join(args)}:\n{p.stdout}{p.stderr}', file=sys.stderr)
            return 1
        print(commit)
        return 0
