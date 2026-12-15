"""Isolated, opt-in Studio trial of a local Tradition Harness coding worker."""
import argparse
import difflib
import json
import os
import shutil
import subprocess
import tempfile
import time
import uuid
import shlex
import hashlib
import signal
from pathlib import Path

from . import accounts, store, workspace

HARNESS = Path.home() / 'VaultsInternal/CodingVault/the-tradition-harness'
MODEL = 'qwen3.8:27b'
EXCLUDED = {'.git', '.venv', 'node_modules', '__pycache__', '.pytest_cache', '.mypy_cache', '.local', '.mcp.json', '.envrc'}

def ignore_links(directory, names):
    return EXCLUDED.intersection(names) | {name for name in names if name.startswith('.env') or (Path(directory) / name).is_symlink()}
WORKER = '''import json, sys
from pathlib import Path
from tradition_harness.implement import implement
request = json.loads(Path(sys.argv[1]).read_text())
result = implement(request['contract'], tuple(request['paths']), request['test'],
                   cwd=Path(sys.argv[2]), model=request['model'], max_steps=request['max_steps'],
                   wall_seconds=request.get('wall_seconds', 600), token_budget=200000, subagents=0,
                   log_dir=Path(sys.argv[3]).parent / 'model-logs')
Path(sys.argv[3]).write_text(json.dumps(result, indent=2))
'''


def sandbox_profile(reads, writes):
    """Same Seatbelt boundary as the existing #1219 collector; local inference only."""
    system = ['/System', '/usr', '/bin', '/sbin', '/opt/homebrew', '/Library/Developer',
              '/Library/Frameworks', '/dev', '/private/etc', str(Path.home() / '.local/share/uv/python')]
    instructions = [Path.home() / '.claude/CLAUDE.md']
    for root in reads:
        instructions.extend(folder / name for folder in (Path(root), *Path(root).parents)
                            for name in ('AGENTS.md', 'CLAUDE.md'))
    def outside(paths):
        paths = [str(Path(p).resolve()) for p in paths]
        parents = sorted({str(a) for p in paths for a in Path(p).parents})
        return '(require-all ' + ''.join('(require-not (subpath ' + json.dumps(p) + '))' for p in paths) + ''.join('(require-not (literal ' + json.dumps(p) + '))' for p in parents) + ')'
    return ('(version 1)\n(allow default)\n(deny network-inbound)\n'
            '(deny network-outbound (require-not (remote ip "localhost:11434")))\n'
            '(deny file-read-data ' + outside([*system, *reads, *(p for p in instructions if p.is_file())]) + ')\n'
            '(deny file-write* ' + outside([*writes, '/private/tmp', '/private/var/folders', '/dev/null']) + ')\n')


def fingerprints(tree, paths):
    return {str(p.relative_to(tree)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in tree.rglob('*') if p.is_file() and not p.is_symlink()
            and '__pycache__' not in p.parts and str(p.relative_to(tree)) not in paths}


def run_owned(argv, *, cwd, env, timeout, deadline=None):
    """A bounded process group; neither worker nor test descendants outlive cutoff."""
    if deadline is not None:
        timeout = min(timeout, deadline - time.time())
    if timeout <= 0:
        raise subprocess.TimeoutExpired(argv, 0)
    proc = subprocess.Popen(argv, cwd=cwd, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.communicate()
        raise


def main(argv=None):
    p = argparse.ArgumentParser(prog='runner local-trial')
    p.add_argument('--root', required=True, type=Path)
    p.add_argument('--contract', required=True)
    p.add_argument('--path', action='append', required=True, dest='paths')
    p.add_argument('--test', required=True)
    p.add_argument('--model', default=MODEL)
    p.add_argument('--max-steps', type=int, default=16)
    p.add_argument('--ref', default='manual')
    p.add_argument('--enqueue', action='store_true', help='freeze this pre-edit bounded contract for scheduled shadows')
    p.add_argument('--wall-seconds', type=int, default=600)
    args = p.parse_args(argv)
    root = args.root.expanduser().resolve(strict=True)
    if not root.is_dir() or args.max_steps < 1 or args.max_steps > 64:
        p.error('root must be a directory and max-steps must be 1..64')
    for rel in args.paths:
        path = Path(rel)
        if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] == '.git':
            p.error(f'path must be inside root: {rel}')
        target = (root / path).resolve()
        if not target.is_relative_to(root):
            p.error(f'path escapes root: {rel}')
    if not 1 <= args.wall_seconds <= 600:
        p.error('wall-seconds must be 1..600')
    scope = accounts.scope(args.ref.split('#')[0], dict(title=args.contract, note=str(root), ref=args.ref))
    if not workspace.active(scope):
        p.error('workspace hard cutoff: local trial is retired')
    deadline = workspace.cutoff(scope)
    if args.enqueue:
        from . import local_shadow
        print(json.dumps(local_shadow.enqueue(root, args.contract, args.paths, args.test, args.ref)))
        return 0
    python = HARNESS / '.venv/bin/python'
    if not python.exists():
        p.error(f'Tradition Harness Python missing: {python}')
    run_dir = store.HOME / 'local-trials' / (time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6])
    run_dir.mkdir(parents=True, exist_ok=False, mode=0o700)
    request = {'contract': args.contract, 'paths': args.paths, 'test': args.test,
               'model': args.model, 'max_steps': args.max_steps, 'ref': args.ref,
               'source_root': str(root), 'started': time.time(), 'wall_seconds': args.wall_seconds}
    (run_dir / 'request.json').write_text(json.dumps(request, indent=2))
    with tempfile.TemporaryDirectory(prefix='runner-local-trial-') as tmp:
        trial = Path(tmp) / 'tree'
        shutil.copytree(root, trial, ignore=ignore_links)
        protected = fingerprints(trial, args.paths)
        original = {rel: (trial / rel).read_text(errors='replace') if (trial / rel).is_file() else '' for rel in args.paths}
        receipt_path = run_dir / 'harness.json'
        env = {k: v for k, v in os.environ.items() if k in ('HOME', 'PATH', 'TMPDIR', 'LANG', 'LC_ALL')}
        env['PYTHONPATH'] = str(HARNESS / 'src')
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        profile = run_dir / 'sandbox.sb'
        profile.write_text(sandbox_profile([trial, HARNESS / 'src', HARNESS / '.venv', run_dir], [trial, run_dir]))
        sandbox = ['/usr/bin/sandbox-exec', '-f', str(profile)]
        try:
            proc = run_owned([*sandbox, str(python), '-c', WORKER, str(run_dir / 'request.json'),
                                   str(trial), str(receipt_path)], cwd=trial, env=env,
                                    timeout=args.wall_seconds + 30, deadline=deadline)
            (run_dir / 'worker.log').write_text((proc.stdout or '') + (proc.stderr or ''))
            result = json.loads(receipt_path.read_text()) if receipt_path.exists() else {
                'result': 'worker_failed', 'exit_code': proc.returncode,
                'error': (proc.stderr or '')[-2000:]}
        except subprocess.TimeoutExpired as exc:
            result = {'result': 'timed_out', 'error': str(exc)}
        result['protected_unchanged'] = protected == fingerprints(trial, args.paths)
        result['verification'] = 'ungraded'
        if deadline is not None and time.time() >= deadline:
            result.update(result='timed_out', verification='workspace_cutoff')
        elif result.get('result') == 'verified' and result['protected_unchanged']:
            try:
                check = run_owned([*sandbox, *shlex.split(args.test)], cwd=trial, env=env,
                                  timeout=120, deadline=deadline)
                (run_dir / 'independent-test.log').write_text(check.stdout + check.stderr)
                result['verification'] = 'gate_passed' if check.returncode == 0 else 'gate_failed'
            except (OSError, subprocess.TimeoutExpired) as exc:
                result['verification'] = 'check_unavailable'
                result['check_error'] = str(exc)
                if deadline is not None and time.time() >= deadline:
                    result.update(result='timed_out', verification='workspace_cutoff')
        patch = []
        for rel in args.paths:
            candidate = (trial / rel).read_text(errors='replace') if (trial / rel).is_file() else ''
            patch.extend(difflib.unified_diff(original[rel].splitlines(keepends=True),
                        candidate.splitlines(keepends=True), fromfile=f'a/{rel}', tofile=f'b/{rel}'))
        (run_dir / 'candidate.patch').write_text(''.join(patch))
    result.update(ref=args.ref, source_root=str(root), receipt_dir=str(run_dir),
                  candidate_patch=str(run_dir / 'candidate.patch'))
    (run_dir / 'result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))
    return 0 if result.get('result') in ('verified', 'already_passing') else 1
