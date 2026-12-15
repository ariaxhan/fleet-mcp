import os, re, sys
# The policy text is the vault-wide block that other repos already carry; key lines are checked case-insensitively.
KEY = ['minimum text. zero meaningful loss.', 'default: bullets + fragments.', 'delete anything removable.',
       'merge anything redundant.', 'shorten anything compressible.', 'do not emit while removable text remains.',
       'verbosity is a defect.', 'omission is also a defect.']
fails = []
best = None
for path in ('CLAUDE.md', '.claude/CLAUDE.md'):
    if not os.path.isfile(path):
        continue
    t = open(path, encoding='utf-8').read()
    errs = []
    heads = [(m.start(), m.group(0)) for m in re.finditer(r'^##\s+.*$', t, re.M)]
    comp = [h for h in heads if re.match(r'##\s+compression\s*[-\u2013\u2014:]+\s*mandatory\s*$', h[1], re.I)]
    if len(comp) != 1:
        errs.append('%s: expected exactly one "## compression - mandatory" block, found %d' % (path, len(comp)))
    else:
        pos = comp[0][0]
        if any(h[0] < pos for h in heads):
            errs.append('%s: compression block is not the first section (policy goes at top)' % path)
        nxt = [h[0] for h in heads if h[0] > pos]
        body = t[pos: nxt[0] if nxt else len(t)].lower()
        for k in KEY:
            if k not in body:
                errs.append('%s: policy block missing line %r' % (path, k))
        if len(re.findall(r'^\s*[*-]\s', body, re.M)) < 8:
            errs.append('%s: policy bullets missing' % path)
    if 'two completely separate apps' not in t:
        errs.append('%s: existing project rules were removed' % path)
    if not errs:
        best = path; break
    fails.extend(errs)
if best is None:
    if not fails:
        fails.append('no CLAUDE.md found')
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
