import json, os, re, sys
fails = []
d = '_meta/contracts'
files = []
if os.path.isdir(d):
    for dp, _, fs in os.walk(d):
        for f in fs:
            files.append(os.path.join(dp, f))
for p in files:
    if not p.endswith('.md'):
        continue
    t = open(p, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---', t, re.S)
    if not m:
        continue
    for line in m.group(1).splitlines():
        k, _, v = line.partition(':')
        if k.strip() == 'status' and v.strip().strip('"\'').lower() == 'active':
            fails.append('%s still has status: active' % p)
# the contract must be resolved/superseded in place, or moved elsewhere (not deleted outright)
orig = '_meta/contracts/yaml-skill-unification-2026-07-10.md'
if os.path.exists(orig):
    t = open(orig, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---', t, re.S)
    st = None
    if m:
        for line in m.group(1).splitlines():
            if line.startswith('status:'):
                st = line.split(':', 1)[1].strip().strip('"\'').lower()
    if st not in ('resolved', 'superseded'):
        fails.append('contract status is %r, expected resolved or superseded' % st)
else:
    moved = []
    for dp, dn, fs in os.walk('.'):
        dn[:] = [x for x in dn if x != '.git']
        for f in fs:
            if f == 'yaml-skill-unification-2026-07-10.md':
                moved.append(os.path.join(dp, f))
    if not moved:
        fails.append('contract file was deleted rather than resolved or moved')
for f in ('handoff-example.json', 'checkpoint-example.json', 'receipt-example.json'):
    p = os.path.join('tests/fixtures/manifests', f)
    try:
        json.load(open(p, encoding='utf-8'))
    except Exception as e:
        fails.append('fixture %s broken: %s' % (p, e))
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
