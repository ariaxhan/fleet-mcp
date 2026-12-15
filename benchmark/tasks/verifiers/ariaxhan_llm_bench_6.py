#!/usr/bin/env python3
"""Oracle for llm-bench#6: generated leaderboard from results/*.json (stdlib only, offline)."""
import glob, importlib.util, inspect, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

fails = []
def fail(m): fails.append(m)
root = Path.cwd()
SKIP = ('tests/', 'test_', 'experiments/', '_meta/', '.claude/', 'node_modules/', '.git/')

def rel(p): return str(p.relative_to(root)).replace(os.sep, '/')

# gather tracked results
res_files = sorted(p for p in (root / 'results').rglob('*.json')) if (root / 'results').is_dir() else []
runs = []
for f in res_files:
    try: d = json.loads(f.read_text())
    except Exception: continue
    if isinstance(d, dict) and isinstance(d.get('runs'), list):
        for r in d['runs']:
            runs.append((f, d, r))
if not runs: fail('no result runs found in results/')
all_ids = set()
for _, _, r in runs:
    if len(r.get('results', [])) >= 40:
        all_ids |= {x['test_id'] for x in r['results']}
n_tests = len(all_ids)
if n_tests != 42: fail(f'expected 42 tests in full run, saw {n_tests}')

# 1. leaderboard markdown
mds = [p for p in root.rglob('*.md') if 'leaderboard' in p.name.lower() and not any(s in rel(p) for s in ('node_modules/', '.git/'))]
if not mds: fail('no leaderboard markdown file')
else:
    text = max((p.read_text(errors='replace') for p in mds), key=len)
    low = text.lower()
    if '|' not in text or '---' not in text: fail('leaderboard has no markdown table')
    models = {r.get('model') for _, _, r in runs if r.get('model')}
    for m in models:
        if m not in text: fail(f'model {m} missing from leaderboard')
    if '2026-10-02' not in text: fail('grading revision 2026-10-02 not stated')
    dates = {str(d.get('timestamp', ''))[:10] for _, d, _ in runs if d.get('timestamp')}
    for dt in dates:
        if dt not in text: fail(f'run date {dt} missing')
    # partial runs
    partial = [(f, r) for f, _, r in runs if 0 < len(r.get('results', [])) < n_tests]
    if partial and 'partial' not in low: fail('partial runs not labelled partial')
    for f, r in partial:
        lines = [l for l in text.splitlines() if r['model'] in l and l.lstrip().startswith('|') and rel(f) in l.replace('\\', '/')] or \
                [l for l in text.splitlines() if r['model'] in l and l.lstrip().startswith('|') and 'partial' in l.lower()]
        if not lines: fail(f"partial model {r['model']} has no row marked partial"); continue
        miss = sorted(all_ids - {x['test_id'] for x in r['results']})
        if miss and not any(t in text for t in miss[:3]): fail('missing tests of partial run are not noted')
    # a full-run model row must not be labelled partial
    for f, _, r in runs:
        if len(r.get('results', [])) >= n_tests:
            rows = [l for l in text.splitlines() if l.lstrip().startswith('|') and r['model'] in l and rel(f) in l]
            if rows and all('partial' in l.lower() for l in rows): fail(f"full run {r['model']} shown as partial")
if not mds: sys.exit('\n'.join(fails) and (print('\n'.join(fails)) or 1))

# 2. generator: run it in a scratch copy with a new result file; the leaderboard must pick it up
cands = []
for p in root.rglob('*.py'):
    r = rel(p)
    if any(s in r for s in SKIP) or 'site-packages' in r or '.venv' in r: continue
    try: t = p.read_text(errors='replace')
    except Exception: continue
    if 'leaderboard' in (r + t).lower() and 'results' in t and 'json' in t: cands.append(p)
if not cands: fail('no generator script that reads results json and mentions leaderboard')

def make_scratch():
    d = Path(tempfile.mkdtemp(prefix='lb6_'))
    sc = d / 'tree'
    shutil.copytree(root, sc, ignore=shutil.ignore_patterns('.git', '__pycache__', 'node_modules', '.venv'))
    ids = sorted(all_ids)
    def w(name, model, tids):
        (sc / 'results' / 'community').mkdir(parents=True, exist_ok=True)
        (sc / 'results' / 'community' / name).write_text(json.dumps({'timestamp': '2031-05-06T01:02:03+00:00', 'benchmark_revision': '2026-10-02-grading-v3',
            'runs': [{'model': model, 'provider': 'zzprov', 'total_score': 1.0, 'cohorts': {}, 'results': [{'test_id': t, 'score': 1.0, 'passed': True} for t in tids]}]}))
    w('zz-oracle-full.json', 'zz-oracle-full-model', ids)
    w('zz-oracle-part.json', 'zz-oracle-part-model', ids[:2])
    return sc

def lb_texts(sc):
    return '\n'.join(p.read_text(errors='replace') for p in sc.rglob('*.md') if 'leaderboard' in p.name.lower())

def check(sc, extra=''):
    t = lb_texts(sc) + extra
    if 'zz-oracle-full-model' in t and 'zz-oracle-part-model' in t and '2031-05-06' in t:
        part = [l for l in t.splitlines() if 'zz-oracle-part-model' in l and l.lstrip().startswith('|')]
        return bool(part) and all('partial' in l.lower() for l in part)
    return False

ok = False; tried = []; env_blocked = False
for c in cands:
    sc = make_scratch()
    try:
        before = lb_texts(sc)
        mod = c.relative_to(root)
        env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(sc / 'src'), str(sc)]), PYTHONDONTWRITEBYTECODE='1')
        r = subprocess.run([sys.executable, str(sc / mod)], cwd=sc, capture_output=True, text=True, timeout=40, env=env)
        tried.append(f'{mod} run: rc={r.returncode}')
        if check(sc): ok = True; break
        if 'ModuleNotFoundError' in r.stderr: env_blocked = True
        # import and call plausible entry points
        code = ('import importlib.util,sys,inspect,pathlib\n'
                'p=sys.argv[1]\ns=importlib.util.spec_from_file_location("lbmod",p);m=importlib.util.module_from_spec(s);sys.modules["lbmod"]=m;s.loader.exec_module(m)\n'
                'root=pathlib.Path.cwd()\nout=[]\n'
                'for n in ("main","generate","build","write","run","update","regenerate","leaderboard","make_leaderboard","build_leaderboard","write_leaderboard","generate_leaderboard"):\n'
                '  f=getattr(m,n,None)\n  if not callable(f): continue\n'
                '  for a in ((),(root,),(str(root),),(root,root/"LEADERBOARD.md")):\n'
                '    try:\n      v=f(*a)\n      if isinstance(v,str): out.append(v)\n      break\n    except TypeError: continue\n    except BaseException as e: print("ERR",n,e,file=sys.stderr); break\n'
                'print("\\n".join(out))\n')
        r2 = subprocess.run([sys.executable, '-c', code, str(sc / mod)], cwd=sc, capture_output=True, text=True, timeout=40, env=env)
        tried.append(f'{mod} import: rc={r2.returncode} {r2.stderr.strip()[-150:]}')
        if check(sc, r2.stdout): ok = True; break
        if 'ModuleNotFoundError' in r2.stderr: env_blocked = True
    except subprocess.TimeoutExpired:
        tried.append(f'{c} timeout')
    finally:
        shutil.rmtree(sc.parent, ignore_errors=True)
if cands and not ok:
    if env_blocked:
        # generator needs third-party deps unavailable offline: fall back to static semantic checks
        src = '\n'.join(c.read_text(errors='replace') for c in cands)
        if not (re.search(r'glob|rglob|ls-files|listdir|iterdir|walk', src) and 'json' in src and 'results' in src and re.search(r'write_text|open\(|write\(', src)):
            fail('generator does not enumerate results/*.json and write output')
    else:
        fail('generator did not regenerate the leaderboard with newly added result files: ' + '; '.join(tried))
if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
