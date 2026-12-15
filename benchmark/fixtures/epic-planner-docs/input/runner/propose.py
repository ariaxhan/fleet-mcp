"""Exam landing (#1408): commit named paths onto a fresh branch from origin/main and open a PR for Aria.

The shared checkout is never switched, its HEAD and index never move: the commit is built in a throwaway index
from origin/main plus the named working-tree paths, pushed as exam/<repo>-<n>, and opened against main. The PR is
never merged here. Afterwards the named paths are restored to HEAD, so the change lives only on the branch and the
next `runner land` by another lane cannot carry it to main. TBS repos refuse: TBS never uses a PR.
"""
import argparse, fcntl, hashlib, json, os, re, subprocess, sys, tempfile
from pathlib import Path

from . import mode, store


def git(checkout, *args, env=None, run=subprocess.run):
    return run(['git', '-c', 'submodule.recurse=false', *args], cwd=checkout, capture_output=True, text=True,
               timeout=600, env=env)


def repo_slug(checkout, run=subprocess.run):
    url = git(checkout, 'remote', 'get-url', 'origin', run=run).stdout.strip()
    m = re.search(r'github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?/?$', url)
    return m.group(1) if m else ''


def body_text(ref, why, details, repo):
    issue = ref.split('#', 1)[1] if '#' in ref else ''
    same = issue and ref.split('#', 1)[0].lower() == repo.lower()
    link = (f'Closes #{issue}' if same else f'Task: {ref}') if issue else f'Task: {ref}'
    return (f'**Exam work: Aria reviews this before it lands. Do not auto-merge.**\n\n{link}\n\n'
            f'## Why this is exam\n{why}\n\n## What changed\n{details.strip()}\n')


def propose(checkout, ref, why, details, paths, title='', run=subprocess.run):
    checkout = str(Path(checkout).resolve())
    repo = repo_slug(checkout, run)
    if mode.is_tbs(repo) or mode.is_tbs(ref.split('#')[0]):
        print(f'propose refused: {repo or ref} is TBS; TBS never uses a PR, land it with `runner land`', file=sys.stderr)
        return 1
    if not repo or not paths or not why.strip():
        print('propose failed: need a GitHub origin, --why and at least one path', file=sys.stderr)
        return 1
    rel = []
    for p in paths:
        r = os.path.relpath(Path(checkout, p).resolve() if not Path(p).is_absolute() else Path(p).resolve(), checkout)
        if r.startswith('..'):
            print(f'propose failed: {p} is outside {checkout}', file=sys.stderr)
            return 1
        rel.append(r)
    lock = store.HOME / 'locks' / (hashlib.sha256(checkout.encode()).hexdigest()[:16] + '.lock')
    lock.parent.mkdir(parents=True, exist_ok=True)
    with open(lock, 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)  # same lock as land: one publication per checkout at a time
        r = git(checkout, 'fetch', '--no-write-fetch-head', '--no-recurse-submodules', 'origin',
                '+refs/heads/main:refs/remotes/origin/main', run=run)
        if r.returncode:
            print(f'propose failed at fetch:\n{r.stderr}', file=sys.stderr)
            return 1
        for p in rel:  # the exam change must exist only in the working tree: never committed, never staged
            if git(checkout, 'diff', '--quiet', 'refs/remotes/origin/main', 'HEAD', '--', p, run=run).returncode:
                print(f'propose refused: {p} differs between HEAD and origin/main (a local commit). Exam work is never '
                      'committed to main; an unlanded commit would carry it there.', file=sys.stderr)
                return 1
            if git(checkout, 'diff', '--cached', '--quiet', '--', p, run=run).returncode:
                print(f'propose refused: {p} is staged in the shared index (another lane, or a git add). Leave exam '
                      'edits unstaged.', file=sys.stderr)
                return 1
        prefix = 'exam/' + re.sub(r'[^\w.-]+', '-', ref.split('/')[-1]).strip('-').lower() + '-'
        listed = run(['gh', 'pr', 'list', '--repo', repo, '--state', 'open', '--json', 'url,headRefName', '-L', '200'],
                     cwd=checkout, capture_output=True, text=True, timeout=120)
        if listed.returncode:
            print(f'propose failed at gh pr list:\n{listed.stderr}', file=sys.stderr)
            return 1
        existing = [x['url'] for x in json.loads(listed.stdout or '[]') if x.get('headRefName', '').startswith(prefix)]
        if existing:
            print(f'propose refused: an exam PR for {ref} is already open for review: {existing[0]}. One PR per task; '
                  'report that PR instead of opening another.', file=sys.stderr)
            return 1
        with tempfile.TemporaryDirectory() as d:
            env = {**os.environ, 'GIT_INDEX_FILE': str(Path(d) / 'index')}
            steps = [('read-tree', 'refs/remotes/origin/main')]
            for p in rel:
                gone = not Path(checkout, p).exists()
                steps.append(('update-index', '--remove', '--', p) if gone else ('update-index', '--add', '--', p))
            for s in steps:
                r = git(checkout, *s, env=env, run=run)
                if r.returncode:
                    print(f'propose failed at git {" ".join(s)}:\n{r.stderr}', file=sys.stderr)
                    return 1
            tree = git(checkout, 'write-tree', env=env, run=run).stdout.strip()
        base_tree = git(checkout, 'rev-parse', 'refs/remotes/origin/main^{tree}', run=run).stdout.strip()
        if not tree or tree == base_tree:
            print('propose failed: the named paths do not differ from origin/main', file=sys.stderr)
            return 1
        subject = title or f'Exam: {ref}'
        commit = git(checkout, 'commit-tree', tree, '-p', 'refs/remotes/origin/main', '-m', subject,
                     '-m', f'Exam work for {ref}; awaits Aria review. Why: {why}', run=run).stdout.strip()
        if len(commit) != 40:
            print('propose failed: commit-tree produced no commit', file=sys.stderr)
            return 1
        branch = prefix + commit[:7]
        r = git(checkout, 'push', '--recurse-submodules=no', 'origin', f'{commit}:refs/heads/{branch}', run=run)
        if r.returncode:
            print(f'propose failed at push:\n{r.stderr}', file=sys.stderr)
            return 1
        pr = run(['gh', 'pr', 'create', '--repo', repo, '--base', 'main', '--head', branch, '--title', subject,
                  '--body', body_text(ref, why, details, repo)], cwd=checkout, capture_output=True, text=True,
                 timeout=120)
        url = (pr.stdout.strip().splitlines() or [''])[-1]
        if pr.returncode or '/pull/' not in url:
            print(f'propose failed at gh pr create (branch {branch} pushed):\n{pr.stdout}{pr.stderr}', file=sys.stderr)
            return 1
        # The change now lives on the branch: take it out of the shared tree so no lander can carry it to main.
        for p in rel:
            tracked = git(checkout, 'cat-file', '-e', f'HEAD:{p}', run=run).returncode == 0
            if tracked:
                git(checkout, 'restore', '--source=HEAD', '--worktree', '--', p, run=run)  # index untouched
            elif Path(checkout, p).is_file():
                Path(checkout, p).unlink()
        print(url)
        print(commit)
        return 0


def main(argv=None):
    a = argparse.ArgumentParser(prog='runner propose', description=__doc__)
    a.add_argument('checkout')
    a.add_argument('paths', nargs='+')
    a.add_argument('--ref', required=True, help='owner/repo#N of the task')
    a.add_argument('--why', required=True, help='why this is exam work')
    a.add_argument('--body-file', help='what changed, diff summary, verification')
    a.add_argument('--title', default='')
    o = a.parse_args(argv)
    details = Path(o.body_file).read_text() if o.body_file else ''
    return propose(o.checkout, o.ref, o.why, details, o.paths, o.title)
