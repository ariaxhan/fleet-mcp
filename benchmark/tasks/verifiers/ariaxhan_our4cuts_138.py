#!/usr/bin/env python3
"""Oracle for our4cuts#138: event window copy is 48h everywhere in site copy (src/), and the annual
prepay clause in terms (en/ko/es) says pay 10 / use 12 (not pay 12 / use 14)."""
import re, sys
from pathlib import Path

fails = []
src = Path('src')
if not src.is_dir():
    print('FAIL: src/ missing'); sys.exit(1)

stale = re.compile(r'72[\s-]*(hours?|hrs?|h\b|시간|horas?)', re.I)
for p in sorted(src.rglob('*')):
    if p.is_file() and p.suffix in ('.ts', '.js', '.astro', '.md', '.json', '.mjs', '.tsx'):
        for i, line in enumerate(p.read_text(errors='replace').splitlines(), 1):
            if stale.search(line):
                fails.append('%s:%d still mentions a 72-hour window' % (p, i))

cfg = Path('src/content/config.ts')
t = cfg.read_text(errors='replace') if cfg.is_file() else ''
if not re.search(r'durationHours\s*:\s*48\b', t):
    fails.append('config durationHours is not 48')
for loc, word in (('en', '48 hours'), ('ko', '48시간'), ('es', '48 horas')):
    if not re.search(r'\b%s\s*:\s*"%s"' % (loc, re.escape(word)), t):
        fails.append('config duration.%s is not "%s"' % (loc, word))

# every locale of the event-facing pages carries the 48 figure
for page in ('qa', 'terms', 'contact', 'privacy'):
    for loc, pat in (('en', r'48[\s-]*hours?'), ('ko', r'48시간'), ('es', r'48 horas')):
        f = Path('src/content/%s/%s.ts' % (page, loc))
        if not f.is_file() or not re.search(pat, f.read_text(errors='replace')):
            fails.append('%s does not state the 48-hour window' % f)

need = {
    'en': r'pay 10 months,? use 12 months',
    'ko': r'10개월 요금으로 12개월',
    'es': r'12 meses de uso por la tarifa de 10 meses',
}
bad = {
    'en': r'pay 12 months,? use 14|14 months',
    'ko': r'12개월 요금으로 14개월|14개월',
    'es': r'14 meses',
}
for loc in ('en', 'ko', 'es'):
    f = Path('src/content/terms/%s.ts' % loc)
    tx = f.read_text(errors='replace') if f.is_file() else ''
    if not re.search(need[loc], tx):
        fails.append('terms/%s.ts lacks the pay 10 / use 12 annual prepay clause' % loc)
    if re.search(bad[loc], tx):
        fails.append('terms/%s.ts still has the pay 12 / use 14 clause' % loc)

if fails:
    print('FAIL'); [print(' -', x) for x in fails[:30]]; sys.exit(1)
print('PASS')
