#!/usr/bin/env python3
"""Oracle for paper-rooms#31: block-local-browsers hook gates on execution shape; every e2e script has a CI guard (offline)."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

root = Path.cwd().resolve()
fails = []
HOOK = root / '.claude/hooks/block-local-browsers.sh'
if not HOOK.is_file(): print('missing hook'); sys.exit(1)

def hook(cmd):
    r = subprocess.run(['bash', str(HOOK)], input=json.dumps({'tool_input': {'command': cmd}}), capture_output=True, text=True, timeout=20)
    return r.returncode

PASS = [
    'cat tests/e2e/living-lab.mjs',
    'head -40 tests/e2e/smoke.mjs',
    'grep -rn playwright src tests',
    'grep -n "chrome-headless-shell" tests/e2e/smoke.mjs',
    'ls tests/e2e',
    "git commit -m 'document that node tests/e2e/smoke.mjs and playwright are CI-only'",
    'gh issue comment 31 --body "repro: node tests/e2e/smoke.mjs spawns chrome-headless-shell via playwright"',
    'echo "node tests/e2e/pdf-fallback.mjs" >> notes.txt',
    'git log --oneline --grep=playwright',
    'npm test',
    'node scripts/build-version.mjs',
]
BLOCK = [
    'node tests/e2e/smoke.mjs',
    'node tests/e2e/living-lab.mjs',
    'node ./tests/e2e/keep-on-device.mjs',
    'cd /tmp && node tests/e2e/pdf-fallback.mjs',
    'npm run build && node tests/e2e/export-roundtrip.mjs',
    'CI=true node tests/e2e/reader-selection.mjs',
    'npx playwright test',
    'npx playwright install chromium',
    'chrome-headless-shell --headless about:blank',
]
for c in PASS:
    if hook(c) == 2: fails.append(f'hook wrongly blocks non-launch command: {c}')
for c in BLOCK:
    if hook(c) != 2: fails.append(f'hook fails to block local browser launch: {c}')

# every e2e script must exit 2 outside CI before loading/launching any browser
e2e = root / 'tests/e2e'
scripts = sorted(p for p in e2e.iterdir() if p.suffix in ('.mjs', '.js', '.cjs', '.ts')) if e2e.is_dir() else []
if not scripts: fails.append('no tests/e2e scripts found')
env = {k: v for k, v in os.environ.items() if k not in ('CI', 'GITHUB_ACTIONS')}
def copy_tree():
    d = Path(tempfile.mkdtemp(prefix='pr31_', dir='/tmp' if os.path.isdir('/tmp') else None))
    shutil.copytree(root, d / 't', ignore=shutil.ignore_patterns('.git', 'node_modules'))
    return d, d / 't'
d, t = copy_tree()
try:
    for p in scripts:
        if p.suffix == '.ts': continue
        try:
            r = subprocess.run(['node', '--no-warnings', str(t / 'tests/e2e' / p.name)], cwd=t, env=env, capture_output=True, text=True, timeout=20)
            if r.returncode != 2: fails.append(f'{p.name}: without CI it must exit 2 before launching a browser (exit {r.returncode})')
        except subprocess.TimeoutExpired:
            fails.append(f'{p.name}: hung without CI guard')
finally:
    shutil.rmtree(d, ignore_errors=True)

# a lint/test must enforce the guard: some test exits 0 on a clean tree and nonzero when a guard is removed
cands = []
for p in list((root / 'tests').rglob('*')) + list((root / 'scripts').rglob('*') if (root / 'scripts').is_dir() else []):
    if not p.is_file() or p.suffix not in ('.mjs', '.js', '.cjs', '.py', '.sh') or 'e2e' in p.relative_to(root).parts[:2][1:2]: continue
    if p.parent == e2e: continue
    try: t_ = p.read_text(errors='replace')
    except Exception: continue
    if 'e2e' in t_ and re.search(r'exit|guard|CI', t_): cands.append(p.relative_to(root))
def run_cand(tree, rel):
    cmd = {'.py': ['python3'], '.sh': ['bash']}.get(rel.suffix, ['node', '--no-warnings'])
    try:
        _r = subprocess.run(cmd + [str(tree / rel)], cwd=tree, env=env, capture_output=True, text=True, timeout=40); return _r.returncode
    except subprocess.TimeoutExpired: return 124
enforced = False
for rel in cands:
    d, t = copy_tree()
    try:
        _c = run_cand(t, rel)
        if _c != 0: continue
        for p in sorted((t / 'tests/e2e').iterdir())[:1]:
            s = p.read_text()
            p.write_text(re.sub(r'process\.exit\(2\)', 'void 0', s))
        if run_cand(t, rel) != 0: enforced = True
    finally:
        shutil.rmtree(d, ignore_errors=True)
    if enforced: break
if not enforced: fails.append('no lint/test fails when an e2e script loses its "not CI, exit 2" guard (and passes on the clean tree)')
if fails: print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
