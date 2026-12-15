import os, re, sys
fails = []
def rd(p):
    return open(p, encoding='utf-8', errors='ignore').read() if os.path.isfile(p) else None
claude, ingest, auto = rd('CLAUDE.md'), rd('commands/ingest.md'), rd('commands/auto.md')
for n, v in (('CLAUDE.md', claude), ('commands/ingest.md', ingest), ('commands/auto.md', auto)):
    if v is None:
        fails.append('missing ' + n)
if fails:
    print('\n'.join(fails)); sys.exit(1)
allt = claude + '\n' + ingest + '\n' + auto
wf = ''
if os.path.isdir('workflows'):
    for f in os.listdir('workflows'):
        wf += rd(os.path.join('workflows', f)) or ''
def lines(t):
    return [l for l in t.splitlines() if l.strip()]
def has(t, *pats, window=1):
    L = lines(t)
    for i in range(len(L)):
        seg = ' '.join(L[i:i + window])
        if all(re.search(p, seg, re.I) for p in pats):
            return True
    return False
# 1 skip research for familiar + tier 1
if not (has(claude, r'familiar', r'tier\W*(==|is|=)?\s*1|tier[_ ]?(likely)?[_ ]?1', r'skip', r'research', window=2)):
    fails.append('CLAUDE.md flow lacks skip-research for familiar + tier 1')
if not has(ingest, r'familiar', r'tier', r'skip', r'research', window=3):
    fails.append('ingest.md lacks skip-research branch for familiar + tier 1')
# 2 loop-back scope -> research
if not has(claude, r'scope', r'unknown', r'loop|back|return', r'research', window=2):
    fails.append('CLAUDE.md flow lacks scope-reveals-unknowns loop back to research')
if not has(ingest, r'scope', r'unknown', r'loop|back|return', r'research', window=3):
    fails.append('ingest.md lacks scope->research loop-back')
# 3 adversary rejection -> surgeon/execute retry with feedback
if not has(claude, r'adversary', r'reject', r'surgeon', r'loop|retry|back|return', window=2):
    fails.append('CLAUDE.md lacks adversary rejection loop to surgeon')
if not has(ingest, r'adversary', r'reject', r'retr|loop|return|back', r'feedback|evidence|reason', window=3):
    fails.append('ingest.md lacks adversary rejection retry with feedback')
# execution failure -> debug then retry
if not has(claude, r'(execute|fail)', r'debug', r'retry|again|then', window=2):
    fails.append('CLAUDE.md lacks execute-failure -> debug -> retry branch')
# 4 auto mode loops with max iteration limit and adversary retry
if not re.search(r'max[_ -]?(iteration|retr|attempt)', auto, re.I):
    fails.append('auto.md has no max iteration limit')
if not has(auto, r'adversary', r'reject', r'retr|loop|back|feed', window=3):
    fails.append('auto.md lacks adversary rejection retry loop')
if not has(auto, r'(approach|verify|fail)', r'loop|back|retry', r'phase|research|step|approach', window=3) :
    fails.append('auto.md lacks loop/branch logic after failures')
# 5 ingest asks human at branch points
ok = False
for m in re.finditer(r'branch', ingest, re.I):
    seg = ingest[max(0, m.start() - 600): m.end() + 900]
    if re.search(r'human|ask|confirm', seg, re.I):
        ok = True; break
if not ok:
    fails.append('ingest.md does not have the human confirm/ask at branch points')
# branch blocks must be conditional (IF ... -> ...) in ingest
if len(re.findall(r'\bIF\b|\bif\b[^.\n]{0,60}(→|->|then)', ingest)) < 3:
    fails.append('ingest.md has fewer than 3 conditional branch rules')
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
