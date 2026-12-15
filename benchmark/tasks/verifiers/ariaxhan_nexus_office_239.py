#!/usr/bin/env python3
"""Oracle for nexus-office#239: Ask/chat surfaces use the dark palette in dark mode (explicit Night, and
Follow-device before settings JS runs), stay legible, and light mode is unchanged.
A small CSS evaluator resolves cascade-level custom properties and colours for every `.ask-*` rule in the
stylesheets linked by client/phone/office.html, in three simulated states:
  A  body[data-theme=dark]                 (saved/resolved Night)
  B  body without data-theme, OS prefers dark (first paint on load/refresh before settings JS)
  C  body[data-theme=light]                (light mode must stay light)
State B may alternatively be satisfied by an early inline script in office.html that sets the theme."""
import re, sys
from pathlib import Path

PH = Path('client/phone')
fails = []
def fail(m): fails.append(m)

html = (PH / 'office.html').read_text(errors='replace') if (PH / 'office.html').is_file() else ''
sheets = re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]*href=["\']/?([^"\']+)["\']', html) or ['office.css', 'office-v2.css']
css = ''
for s in sheets:
    p = PH / s.split('?')[0]
    if p.is_file():
        css += '\n' + p.read_text(errors='replace')
if not css.strip():
    print('FAIL: stylesheets not found'); sys.exit(1)
css = re.sub(r'/\*.*?\*/', '', css, flags=re.S)

# ---- CSS parsing: list of dict(sel, decls, media, order)
def parse(text, media=None, out=None, counter=None):
    out = [] if out is None else out
    counter = counter or [0]
    i, n = 0, len(text)
    while i < n:
        j = text.find('{', i)
        if j < 0: break
        head = text[i:j].strip()
        depth, k = 1, j + 1
        while k < n and depth:
            if text[k] == '{': depth += 1
            elif text[k] == '}': depth -= 1
            k += 1
        body = text[j + 1:k - 1]
        if head.startswith('@media'):
            parse(body, re.sub(r'\s+', '', head[6:]).lower(), out, counter)
        elif head.startswith('@'):
            pass
        else:
            decls = {}
            for d in split_decls(body):
                if ':' in d:
                    a, b = d.split(':', 1)
                    decls[a.strip().lower()] = b.strip().replace('!important', '').strip()
            counter[0] += 1
            out.append({'sel': head, 'decls': decls, 'media': media, 'order': counter[0]})
        i = k
    return out

def split_decls(body):
    res, cur, depth = [], '', 0
    for ch in body:
        if ch == '(': depth += 1
        if ch == ')': depth -= 1
        if ch == ';' and depth == 0:
            res.append(cur); cur = ''
        else:
            cur += ch
    res.append(cur)
    return [r for r in res if r.strip()]

rules = parse(css)

# ---- selector handling
def compounds(sel):
    sel = re.sub(r'\s*>\s*', ' ', sel.strip())
    return [c for c in re.split(r'\s+', sel) if c]

def match_compound(c, el):
    """el: dict tag, attrs. Supports tag, :root, [a], [a=v], :not([a]), :not([a=v]); classes never match body/html."""
    c = c.strip()
    m = re.match(r'^([a-zA-Z][\w-]*)?', c)
    tag = m.group(1)
    rest = c[len(tag or ''):]
    if tag and tag != el['tag']:
        return False
    if re.search(r'(?<![\[\w=-])\.[\w-]+', re.sub(r'\[[^\]]*\]', '', rest)):
        return False
    if re.search(r'#[\w-]+', re.sub(r'\[[^\]]*\]', '', rest)):
        return False
    for neg, inner in re.findall(r'(:not\()?\[([^\]]+)\]\)?', rest):
        mm = re.match(r'^([\w-]+)(?:=["\']?([^"\']*)["\']?)?$', inner.strip())
        a, v = mm.group(1), mm.group(2)
        has = a in el['attrs'] and (v is None or el['attrs'][a] == v)
        if bool(neg) == has:
            return False
    pseudo = re.sub(r'\[[^\]]*\]', '', re.sub(r':not\(\)', '', rest))
    for ps in re.findall(r':[\w-]+', pseudo):
        if ps == ':root':
            if el['tag'] != 'html': return False
        elif ps == ':not':
            continue
        else:
            return False
    return True

def spec(sel):
    s = re.sub(r'\[[^\]]*\]', ' [a] ', sel)
    return (len(re.findall(r'#', s)), len(re.findall(r'\.[\w-]+|\[a\]|:(?!root)[\w-]+', s)) + (1 if ':root' in s else 0), len(re.findall(r'(?<![.\w#:\[-])[a-zA-Z][\w-]*', s)))

STATES = {
    'A': {'html': {'tag': 'html', 'attrs': {}}, 'body': {'tag': 'body', 'attrs': {'data-theme': 'dark'}}, 'os': 'light'},
    'B': {'html': {'tag': 'html', 'attrs': {}}, 'body': {'tag': 'body', 'attrs': {}}, 'os': 'dark'},
    'C': {'html': {'tag': 'html', 'attrs': {}}, 'body': {'tag': 'body', 'attrs': {'data-theme': 'light'}}, 'os': 'light'},
}

def media_ok(media, st):
    if not media: return True
    if 'prefers-color-scheme:dark' in media: return STATES[st]['os'] == 'dark'
    if 'prefers-color-scheme:light' in media: return STATES[st]['os'] == 'light'
    return True

def applies(sel, st):
    """Returns the remaining (element-level) selector if the leading html/body conditions hold, else None."""
    cs = compounds(sel)
    S = STATES[st]
    i = 0
    while i < len(cs):
        tag = re.match(r'^([a-zA-Z][\w-]*)?', cs[i]).group(1)
        if tag in ('html', 'body') or cs[i].startswith(':root'):
            el = S['html'] if (tag == 'html' or cs[i].startswith(':root')) else S['body']
            if not match_compound(cs[i], el): return None
            i += 1
        else:
            break
    return ' '.join(cs[i:])

# ---- custom properties on html/body per state
def body_vars(st):
    S = STATES[st]
    entries = []
    for r in rules:
        if not media_ok(r['media'], st): continue
        for sel in r['sel'].split(','):
            cs = compounds(sel)
            if not cs: continue
            last = cs[-1]
            tag = re.match(r'^([a-zA-Z][\w-]*)?', last).group(1)
            for who in ('html', 'body'):
                el = S[who]
                if (tag in (who, None) or last.startswith(':root')) and match_compound(last, el) and \
                   all(match_compound(c, S['html']) for c in cs[:-1]):
                    for k, v in r['decls'].items():
                        if k.startswith('--'):
                            entries.append(((0 if who == 'html' else 1), spec(sel), r['order'], k, v))
    entries.sort()
    vs = {}
    for _, _, _, k, v in entries:
        vs[k] = v
    return vs

# ---- colours
NAMED = {'white': (255, 255, 255, 1), 'black': (0, 0, 0, 1), 'transparent': (0, 0, 0, 0)}
def parse_color(v, vs, depth=0):
    v = v.strip()
    if depth > 8: return None
    m = re.match(r'^var\(\s*(--[\w-]+)\s*(?:,(.*))?\)$', v, re.S)
    if m:
        if m.group(1) in vs:
            return parse_color(vs[m.group(1)], vs, depth + 1)
        return parse_color(m.group(2), vs, depth + 1) if m.group(2) else None
    if v.lower() in NAMED: return NAMED[v.lower()]
    m = re.match(r'^#([0-9a-fA-F]{3,8})$', v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4): h = ''.join(c * 2 for c in h)
        if len(h) == 6: h += 'ff'
        if len(h) != 8: return None
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (int(h[6:8], 16) / 255,)
    m = re.match(r'^rgba?\(([^)]*)\)$', v)
    if m:
        parts = [p for p in re.split(r'[\s,/]+', m.group(1).strip()) if p]
        try:
            rgb = [float(p.rstrip('%')) * (2.55 if p.endswith('%') else 1) for p in parts[:3]]
            a = float(parts[3].rstrip('%')) / (100 if parts[3].endswith('%') else 1) if len(parts) > 3 else 1
            return tuple(rgb) + (a,)
        except ValueError:
            return None
    m = re.match(r'^color-mix\(\s*in\s+srgb\s*,(.*)\)$', v, re.S)
    if m:
        args, cur, depth2 = [], '', 0
        for ch in m.group(1):
            if ch == '(': depth2 += 1
            if ch == ')': depth2 -= 1
            if ch == ',' and depth2 == 0: args.append(cur); cur = ''
            else: cur += ch
        args.append(cur)
        if len(args) != 2: return None
        def part(a):
            mm = re.match(r'^(.*?)(?:\s+([\d.]+)%)?\s*$', a.strip(), re.S)
            tail = re.match(r'^([\d.]+)%\s+(.*)$', a.strip(), re.S)
            if tail: return tail.group(2), float(tail.group(1))
            return mm.group(1), (float(mm.group(2)) if mm.group(2) else None)
        (c1, p1), (c2, p2) = part(args[0]), part(args[1])
        if p1 is None and p2 is None: p1 = p2 = 50
        elif p1 is None: p1 = 100 - p2
        elif p2 is None: p2 = 100 - p1
        t = p1 + p2
        a, b = parse_color(c1, vs, depth + 1), parse_color(c2, vs, depth + 1)
        if not a or not b: return None
        return tuple((a[i] * p1 + b[i] * p2) / t for i in range(4))
    return None

def lum(c):
    def f(x):
        x /= 255
        return x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])
def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + .05) / (min(la, lb) + .05)

# ---- evaluation
def evaluate(st):
    vs = body_vars(st)
    out = []
    paper = parse_color('var(--paper)', vs)
    ink = parse_color('var(--ink)', vs)
    if st in ('A', 'B'):
        if not paper or lum(paper) > 0.2:
            out.append('page surface (--paper) is not dark in state %s: %s' % (st, vs.get('--paper')))
        if not ink or lum(ink) < 0.5:
            out.append('page text (--ink) is not light in state %s: %s' % (st, vs.get('--ink')))
    else:
        if not paper or lum(paper) < 0.7:
            out.append('light mode surface changed (--paper) in state C')
        if not ink or lum(ink) > 0.2:
            out.append('light mode text changed (--ink) in state C')
    if st in ('A', 'B') and (not paper or lum(paper) > 0.2):
        return out
    for r in rules:
        if not media_ok(r['media'], st): continue
        for sel in r['sel'].split(','):
            sel = sel.strip()
            if '.ask-' not in sel: continue
            rest = applies(sel, st)
            if rest is None or '.ask-' not in rest: continue
            if st != 'C' and re.search(r'data-theme=["\']?light', sel): continue
            d = r['decls']
            bg = None
            for k in ('background', 'background-color'):
                if k in d:
                    first = d[k].split(' url(')[0]
                    bg = parse_color(first, vs)
            fg = parse_color(d['color'], vs) if 'color' in d else None
            if st in ('A', 'B'):
                if bg and bg[3] > 0.5 and lum(bg) > 0.35:
                    out.append('light surface in dark mode (%s): %s { background:%s } resolves to rgb%s' % (st, sel, d.get('background', d.get('background-color')), tuple(int(x) for x in bg[:3])))
                if fg:
                    base = bg if (bg and bg[3] > 0.9) else paper
                    if bg and 0 < bg[3] < 0.9 or (bg and bg[3] > 0.9 and False):
                        pass
                    if contrast(fg, base) < 3.0 if (bg and bg[3] > 0.9) else contrast(fg, base) < 4.5:
                        out.append('illegible text in dark mode (%s): %s { color:%s } contrast %.2f' % (st, sel, d['color'], contrast(fg, base)))
            else:
                if bg and bg[3] > 0.5 and lum(bg) < 0.1 and '.ask-' in sel and 'dark' not in sel:
                    out.append('dark surface leaked into light mode: %s' % sel)
    return out

resA = evaluate('A')
resB = evaluate('B')
resC = evaluate('C')
for m in resA: fail('[explicit Night] ' + m)
if resB:
    # alternative: an early inline script in office.html sets the theme before first paint
    inline = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', html, re.S | re.I)
    early = any(re.search(r'prefers-color-scheme', s) and re.search(r'data-?theme|dataset\.theme|classList', s) for s in inline)
    if not early:
        for m in resB: fail('[Follow device, first paint] ' + m)
for m in resC: fail('[light mode] ' + m)

if fails:
    print('FAIL'); [print(' -', x) for x in fails[:12]]; sys.exit(1)
print('PASS')
