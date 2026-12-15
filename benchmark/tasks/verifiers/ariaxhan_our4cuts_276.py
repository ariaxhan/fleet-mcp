#!/usr/bin/env python3
"""Oracle for our4cuts#276: 'Try it free' is in the primary nav and on the homepage (static check of the Astro source
and locale content; no build, no network)."""
import json, re, sys
from pathlib import Path

fails = []
LOCALES = ('en', 'es', 'ko')
content = {}
for l in LOCALES:
    try:
        content[l] = json.loads(Path('content/%s.json' % l).read_text(encoding='utf-8'))
    except Exception as e:
        print('FAIL: cannot read content/%s.json: %r' % (l, e)); sys.exit(1)

def common(l):
    return content[l].get('common', {})

nav_src = Path('src/components/Nav.astro').read_text(encoding='utf-8')
m = re.search(r'const\s+items\s*=\s*\[(.*?)\]\s*(?:as const)?\s*;', nav_src, re.S)
if not m:
    print('FAIL: primary nav items array not found in Nav.astro'); sys.exit(1)
entries = re.findall(r'\{[^{}]*\}', m.group(1))

def resolve(expr, l):
    expr = expr.strip()
    q = re.fullmatch(r'["\'`](.*)["\'`]', expr)
    if q:
        return q.group(1)
    if expr.startswith('r.'):
        node = common(l).get('routes', {}); parts = expr[2:].split('.')
    elif expr.startswith('c.'):
        node = common(l).get('chrome', {}); parts = expr[2:].split('.')
    else:
        return None
    for p in parts:
        node = node.get(p) if isinstance(node, dict) else None
    return node if isinstance(node, str) else None

found = False
for e in entries:
    to = re.search(r'\bto\s*:\s*([^,}]+)', e)
    lab = re.search(r'\blabel\s*:\s*([^,}]+)', e)
    if not to or not lab:
        continue
    ok = True
    for l in LOCALES:
        t = resolve(to.group(1), l)
        lb = resolve(lab.group(1), l)
        if t != '/try/' or not lb or not lb.strip():
            ok = False
    if ok:
        found = True
if not found:
    fails.append('no primary nav item links to /try/ with a non-empty label in en, es and ko')
else:
    en_label = [resolve(re.search(r'\blabel\s*:\s*([^,}]+)', e).group(1), 'en') for e in entries
                if re.search(r'\bto\s*:', e) and resolve(re.search(r'\bto\s*:\s*([^,}]+)', e).group(1), 'en') == '/try/']
    if not any(x and 'try it free' in x.lower() for x in en_label):
        fails.append('English nav label is not "Try it free": %r' % en_label)

# Homepage: Home section (or a component it imports) must link to /try/.
home = Path('src/page-sections/Home.astro')
if not home.is_file():
    fails.append('homepage section missing')
else:
    src = home.read_text(encoding='utf-8')
    texts = [src]
    for imp in re.findall(r'import\s+\w+\s+from\s+["\'](\.[^"\']+\.astro)["\']', src):
        p = (home.parent / imp)
        if p.is_file():
            body = p.read_text(encoding='utf-8')
            # only count imported components that are actually rendered
            name = re.search(r'import\s+(\w+)\s+from\s+["\']' + re.escape(imp), src).group(1)
            if re.search(r'<%s[\s/>]' % name, src):
                texts.append(body)
    if not any(re.search(r'["\'`]/try/?["\'`]|routes\.try|\br\.try\b', t) for t in texts):
        fails.append('homepage does not link to /try/')

if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
