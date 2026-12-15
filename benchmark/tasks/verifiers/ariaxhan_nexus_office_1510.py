#!/usr/bin/env python3
"""Oracle for nexus-office#1510: adversarial contract tests for runner.epic.validate.

1. runner/tests/test_epic_contract.py must exist and pass offline under unittest.
2. It must have teeth: each invariant (duplicate ownership, cycle, unresolved unknowns, uncovered
   parent acceptance, independent children keeping empty depends_on) is broken in a temporary copy
   of runner/epic.py and the test module must then fail. Stdlib only, no network.
"""
import os, re, shutil, subprocess, sys, tempfile

TEST = 'runner/tests/test_epic_contract.py'
MOD = 'runner.tests.test_epic_contract'
EPIC = 'runner/epic.py'


def run(tree):
    exe = shutil.which('python3.12') or sys.executable
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    for k in list(env):
        if k.upper().endswith(('TOKEN', 'KEY', 'SECRET')) or k.startswith('GITHUB'): env.pop(k)
    try:
        r = subprocess.run([exe, '-m', 'unittest', MOD], cwd=tree, capture_output=True, text=True, timeout=45, env=env)
    except subprocess.TimeoutExpired:
        return 124, 'timeout'
    return r.returncode, r.stdout + r.stderr


if not os.path.isfile(TEST):
    print('FAIL: missing ' + TEST); sys.exit(1)
if not os.path.isfile(EPIC):
    print('FAIL: missing ' + EPIC); sys.exit(1)

fails = []
rc, out = run('.')
if rc != 0:
    print('FAIL: contract tests do not pass:\n' + out[-800:]); sys.exit(1)
m = re.search(r'Ran (\d+) test', out)
if not m or int(m.group(1)) < 5:
    fails.append('fewer than five tests ran')

src = open(EPIC, encoding='utf-8').read()
MUTANTS = {
    'duplicate ownership': (r"if key in ownership:", "if False:"),
    'cycle': (r"raise ValueError\('Dependency cycle'\)", "ordered.extend(k for k in graph if k not in ordered)"),
    'unresolved unknowns': (r"item\['resolved'\] is not True", "False"),
    'uncovered parent acceptance': (r"if coverage != set\(range\(1, len\(plan\['acceptance'\]\) \+ 1\)\):", "if False:"),
    'independent children get dependencies': (r"\n    return ordered\n", "\n    for _c in children: _c['depends_on'] = [{'id': sorted(ids)[0], 'reason': 'injected'}]\n    return ordered\n"),
}
for name, (pat, rep) in MUTANTS.items():
    new, n = re.subn(pat, lambda _m: rep, src, count=1)
    if n != 1:
        print('INTERNAL: mutation %s not applicable' % name); sys.exit(2)
    with tempfile.TemporaryDirectory() as d:
        t = os.path.join(d, 't')
        shutil.copytree('.', t, ignore=shutil.ignore_patterns('.git', '__pycache__', 'node_modules'))
        with open(os.path.join(t, EPIC), 'w', encoding='utf-8') as f: f.write(new)
        rc, o = run(t)
        if rc == 0:
            fails.append('tests do not detect broken invariant: ' + name)

if fails:
    print('FAILURES:')
    for f in fails: print(' - ' + f)
    sys.exit(1)
print('PASS')
