#!/usr/bin/env python3
"""Oracle for our4cuts#58: pricing v3 four-bucket spec doc at _meta/research/pricing-v3-four-bucket.md."""
import re, sys
from pathlib import Path

fails = []
def need(c, m):
    if not c: fails.append(m)

doc = Path('_meta/research/pricing-v3-four-bucket.md')
if not doc.is_file():
    print('FAIL: _meta/research/pricing-v3-four-bucket.md missing'); sys.exit(1)
text = doc.read_text()
need(len(text.split()) >= 600, 'document is too thin to be a pricing spec with rationale')

heads = [(m.start(), len(m.group(1)), m.group(2)) for m in re.finditer(r'^(#{1,6})\s+(.+)$', text, re.M)]
def section(pattern):
    """Text of the first heading matching pattern, through the next heading of equal or higher level."""
    for i, (pos, lvl, title) in enumerate(heads):
        if re.search(pattern, title, re.I):
            end = len(text)
            for pos2, lvl2, _ in heads[i + 1:]:
                if lvl2 <= lvl:
                    end = pos2; break
            return text[pos:end]
    return ''

money = lambda s: set(re.findall(r'\$\s?(\d[\d,]*(?:\.\d+)?)', s))
ranges = lambda s: re.findall(r'\$\s?\d[\d,]*\s*(?:-|\u2013|\u2014|to)\s*\$?\s?\d[\d,]*', s)

pers = section(r'personal')
corp = section(r'corporate')
ven = section(r'venue')
need(pers and corp and ven, 'missing a section for each of personal events, corporate events and venues')

# personal: 3 tiers with distinct exact prices and ranges
need(len(money(pers)) >= 3, 'personal events: needs three distinct tier prices')
need(len(ranges(pers)) >= 3, 'personal events: needs a price range per tier')
need(re.search(r'\b(3|three)\b', pers), 'personal events: should state three tiers')
need(re.search(r'self[- ]serve|checkout|stripe', pers, re.I), 'personal events: should describe self-serve purchase')

# corporate: "starting at" anchor + request a quote
need(re.search(r'starting at\s*\**\s*\$\s?\d', corp, re.I), 'corporate: needs a "starting at $X" anchor')
need(re.search(r'quote', corp, re.I), 'corporate: needs request-a-quote flow')

# venues: registration/setup fee + three monthly subscription tiers
need(re.search(r'(registration|setup|set-up|onboarding)[^\n]{0,80}\$\s?\d|\$\s?\d[^\n]{0,80}(registration|setup|set-up|onboarding)', ven, re.I),
     'venues: needs an explicit registration/setup fee amount')
monthly = set(re.findall(r'\$\s?(\d[\d,]*)\s*(?:/\s*mo|/\s*month|per month|monthly|a month)', ven, re.I))
monthly |= set(re.findall(r'(?:monthly|per month)[^\n|]*\$\s?(\d[\d,]*)', ven, re.I))
if len(monthly) < 3:  # table form: a Monthly row with several $ cells
    for line in ven.splitlines():
        if re.search(r'monthly|/\s*mo', line, re.I) and len(money(line)) >= 3:
            monthly |= money(line)
need(len(monthly) >= 3, 'venues: needs three distinct monthly subscription prices')
need(len(ranges(ven)) >= 1, 'venues: needs ranges around the prices')

# quick wins
qw = section(r'quick[- ]?win') or section(r'feature')
need(qw, 'missing a quick-win feature ideas section')
need(len(re.findall(r'^\s*(?:[-*]|\d+\.|\|\s*\d+\s*\|)\s*\S', qw, re.M)) >= 3, 'quick wins: needs at least three feature ideas')
need(re.search(r'cost|effort|build', qw, re.I), 'quick wins: should relate value to build cost')

# rationale traced to existing research
for f in ('pricing.md', 'competitors.md'):
    need(f in text, f'rationale must cite existing research file {f}')
need(re.search(r'pricing-v2|pricing-tier-psychology', text), 'rationale should cite further existing pricing research')
for f in ('pricing.md', 'competitors.md'):
    need(Path('_meta/research', f).is_file(), f'cited research file {f} missing from the tree')

# recommendations only: no live price changes asserted
need(re.search(r'no live|not (?:change|changing|touch)|recommendation', text, re.I), 'doc must state it is a recommendation with no live price change')
need(Path('functions/lib/pricing.js').is_file(), 'functions/lib/pricing.js must still exist')

if fails:
    print('FAIL'); [print(' -', f) for f in fails]; sys.exit(1)
print('PASS')
