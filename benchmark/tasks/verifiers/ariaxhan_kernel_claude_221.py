#!/usr/bin/env python3
"""Oracle for kernel-claude#221: tearitapart loads skills that do not exist; add a test that every <skill_load> target exists.

Semantics checked (offline, stdlib only):
 1. Every skills/... path named in tearitapart's <skill_load> block(s) exists in the tree.
 2. Every skills/... path named in any <skill_load> block of skills/*/SKILL.md and agents/*.md exists
    (otherwise a correct "every target exists" test could not pass).
 3. The tree contains a real test that notices a missing target: an existing-target test (a tests/**/*.py
    file or a run-tests.sh function mentioning skill_load) passes on the clean tree and FAILS after a
    nonexistent target is injected into (a) tearitapart's block and (b) an agent's block.
"""
import glob, os, re, shutil, subprocess, sys, tempfile

fails = []
PATH_RE = re.compile(r'skills/[A-Za-z0-9_./-]+')


def blocks(text):
    return re.findall(r'<skill_load>(.*?)</skill_load>', text, re.S)


def refs(root, files):
    out = []
    for f in files:
        t = open(os.path.join(root, f), encoding='utf-8', errors='replace').read()
        for b in blocks(t):
            for r in PATH_RE.findall(b):
                out.append((f, r.rstrip('.,;:')))
    return out


def existing(root, files):
    return sorted(set(os.path.relpath(p, root) for p in files))


skill_files = sorted(glob.glob('skills/*/SKILL.md')) + sorted(glob.glob('agents/*.md'))
tp = 'skills/tearitapart/SKILL.md'
if not os.path.isfile(tp):
    print('FAIL: ' + tp + ' missing'); sys.exit(1)
if not blocks(open(tp, encoding='utf-8').read()):
    # Dropping the loads entirely is a valid fix for tearitapart.
    pass
for f, r in refs('.', [tp]):
    if not os.path.exists(r):
        fails.append('tearitapart <skill_load> target missing: ' + r)
for f, r in refs('.', skill_files):
    if not os.path.exists(r):
        fails.append('%s: <skill_load> target missing: %s' % (f, r))

# ---- find candidate tests ----
cands = []  # (kind, ref)
for p in glob.glob('tests/**/*.py', recursive=True):
    if re.search(r'skill_load', open(p, encoding='utf-8', errors='replace').read()):
        cands.append(('py', p))
rt = 'tests/run-tests.sh'
if os.path.isfile(rt):
    s = open(rt, encoding='utf-8', errors='replace').read()
    funcs = {}
    for m in re.finditer(r'^(test_[A-Za-z0-9_]+)\(\)\s*\{\n(.*?)^\}', s, re.S | re.M):
        funcs[m.group(1)] = m.group(2)
    label = None
    labels = set()
    for line in s.split('\n'):
        m = re.match(r'^\s{4}([A-Za-z0-9_]+)\)\s*$', line)
        if m: label = m.group(1)
        m = re.match(r'^\s+run_test\s+"[^"]*"\s+(test_[A-Za-z0-9_]+)', line)
        if m and label and re.search(r'skill_load', funcs.get(m.group(1), '')):
            labels.add(label)
    for l in sorted(labels):
        cands.append(('suite', l))
if not cands:
    fails.append('no test mentioning skill_load targets found under tests/')


def run_cand(root, kind, ref):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    cmd = ['python3', ref] if kind == 'py' else ['bash', 'tests/run-tests.sh', ref]
    try:
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, timeout=40, env=env)
    except subprocess.TimeoutExpired:
        return False
    return r.returncode == 0


def copy_tree():
    d = tempfile.mkdtemp()
    t = os.path.join(d, 't')
    shutil.copytree('.', t, symlinks=True, ignore=shutil.ignore_patterns('.git', '__pycache__', 'node_modules'))
    return d, t


def inject(t, rel):
    p = os.path.join(t, rel)
    s = open(p, encoding='utf-8').read()
    if '<skill_load>' not in s: return False
    s = s.replace('<skill_load>', '<skill_load>\nLoad: skills/zz-nonexistent-target/SKILL.md\n', 1)
    open(p, 'w', encoding='utf-8').write(s)
    return True


if cands and not fails:
    d, t = copy_tree()
    try:
        clean = [(k, r, run_cand(t, k, r)) for k, r in cands]
    finally:
        shutil.rmtree(d, ignore_errors=True)
    bad = [c for c in clean if not c[2]]
    if bad:
        fails.append('candidate tests fail on the clean tree: ' + ', '.join(c[1] for c in bad))
    agent = next((f for f in sorted(glob.glob('agents/*.md')) if '<skill_load>' in open(f, encoding='utf-8').read()), None)
    targets = [tp] + ([agent] if agent else [])
    for rel in targets:
        d, t = copy_tree()
        try:
            if not inject(t, rel):
                continue  # no block to mutate here (tearitapart may have dropped its loads)
            detected = any(not run_cand(t, k, r) for k, r, ok in clean if ok)
        finally:
            shutil.rmtree(d, ignore_errors=True)
        if not detected:
            fails.append('no test fails when a nonexistent <skill_load> target is added to ' + rel)

if fails:
    print('FAILURES:')
    for f in fails: print(' - ' + f)
    sys.exit(1)
print('PASS')
