#!/usr/bin/env python3
"""Oracle for nexus-office#622: brief generator must exclude dependency trees and refuse oversized derived scopes."""
import contextlib, importlib.util, io, json, os, sys, tempfile
from pathlib import Path

fails = []
def need(c, m):
    if not c: fails.append(m)

gen = Path('scripts/brief_record.py')
if not gen.is_file():
    print('FAIL: scripts/brief_record.py missing'); sys.exit(1)
sys.path.insert(0, os.getcwd())
spec = importlib.util.spec_from_file_location('brief_record_under_test', gen)
br = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(br)
except Exception as e:
    print('FAIL: cannot import generator:', e); sys.exit(1)

def touch(p):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text('x\n')

with tempfile.TemporaryDirectory() as d:
    base = Path(d) / 'repo'
    touch(base / 'svc/app.py'); touch(base / 'svc/sub/mod.py')
    for junk in ('svc/tts/.venv/lib/python3.12/site-packages/pkg/a.py', 'svc/venv/lib/b.py',
                 'svc/node_modules/dep/index.js', 'svc/__pycache__/app.cpython-312.pyc',
                 'svc/.git/objects/ab/cdef'):
        touch(base / junk)
    # 1. exclusion by default, for directory roots and glob roots
    try:
        got = br.expand_surface(base, ['svc'])
    except Exception as e:
        got = None; fails.append(f'expand_surface refused a small clean tree: {e}')
    if got is not None:
        bad = [p for p in got if any(part in ('.venv', 'venv', 'node_modules', '__pycache__', '.git') for part in Path(p).parts)]
        need(not bad, f'dependency/generated trees leaked into claim scope: {bad[:3]}')
        need('svc/app.py' in got and 'svc/sub/mod.py' in got, f'real files missing from claim scope: {got}')
    try:
        got = br.expand_surface(base, ['svc/**/*.py'])
        bad = [p for p in got if '.venv' in p or 'venv/' in p]
        need(not bad, f'glob root leaked dependency trees: {bad[:3]}')
    except Exception as e:
        fails.append(f'glob root over clean+venv tree failed: {e}')

    # 2. oversized derived scope refuses loudly (no record emitted)
    big = Path(d) / 'big'
    (big / 'src').mkdir(parents=True)
    for i in range(20000):
        (big / 'src' / f'f{i}.txt').write_text('')
    try:
        res = br.expand_surface(big, ['src'])
        fails.append(f'a 20000-path derived claim scope was accepted ({len(res)} paths)')
    except ValueError:
        pass
    except Exception as e:
        fails.append(f'oversized scope raised {type(e).__name__}, expected ValueError so the CLI refuses with rc 2')

    # 3. CLI: oversized scope -> rc 2 and no file; control run with a small root succeeds
    issue = {'number': 1, 'title': 'generator check', 'body': 'Check the generator, see ariaxhan/nexus-office#1, rc=0.\nDeadline: 2026-12-31T10:00:00-08:00', 'url': 'https://github.com/ariaxhan/nexus-office/issues/1',
             'createdAt': '2026-10-23T00:00:00Z', 'updatedAt': '2026-10-23T00:00:00Z', 'labels': [], 'comments': []}
    ij = Path(d) / 'issue.json'; ij.write_text(json.dumps(issue))
    def run(root, out, b):
        argv = ['generate', '--repo', 'ariaxhan/nexus-office', '--issue', '1', '--issue-json', str(ij), '--claim', root,
                '--base', str(b), '--tier', '2', '--check', 'true', '--simplify-verdict', 'exempt',
                '--simplify-basis', 'oracle control', '--out', str(out)]
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            try:
                return br.main(argv)
            except SystemExit as e:
                return e.code
            finally:
                run.err = err.getvalue()
    ok_out = Path(d) / 'ok.rec'
    rc_ok = run('svc', ok_out, base)
    need(rc_ok == 0 and ok_out.is_file(), f'control generation over a small root failed (rc={rc_ok}: {run.err[-200:]}); cannot judge CLI behaviour')
    if rc_ok == 0:
        text = ok_out.read_text()
        need('.venv' not in text and 'node_modules' not in text, 'generated record mentions excluded dependency trees as scope paths')
        big_out = Path(d) / 'big.rec'
        rc = run('src', big_out, big)
        need(rc == 2, f'oversized scope must refuse with rc 2, got {rc}')
        need(not big_out.exists(), 'oversized scope must not write a record')

if fails:
    print('FAIL'); [print(' -', f) for f in fails]; sys.exit(1)
print('PASS')
