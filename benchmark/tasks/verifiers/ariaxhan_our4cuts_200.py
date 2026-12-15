#!/usr/bin/env python3
"""Oracle for our4cuts#200: Setup-kit cards (.pzhw .hw) become vertical: large full-width photo on top
(380px tall, object-fit contain on cream), name/desc/price below."""
import re, sys
from pathlib import Path

fails = []
css_p, astro_p = Path('src/styles/site.css'), Path('src/page-sections/Restaurants.astro')
if not css_p.is_file() or not astro_p.is_file():
    print('FAIL: expected files missing'); sys.exit(1)
css = re.sub(r'/\*.*?\*/', '', css_p.read_text(errors='replace'), flags=re.S)

def decls(selector_pred):
    out = {}
    for sel, body in re.findall(r'([^{}]+)\{([^{}]*)\}', css):
        sels = [s.strip() for s in sel.split(',')]
        if any(selector_pred(s) for s in sels):
            for k, v in re.findall(r'([\w-]+)\s*:\s*([^;]+)', body):
                out[k.strip().lower()] = v.strip().lower()
    return out

card = decls(lambda s: re.fullmatch(r'\.pzhw\s+\.hw', s) is not None)
img = decls(lambda s: re.fullmatch(r'\.pzhw\s+\.hw\s+\.hwimg', s) is not None)

if card.get('flex-direction') != 'column' or 'flex' not in card.get('display', ''):
    fails.append('kit card is not a vertical (column) flex layout')
if img.get('width') != '100%':
    fails.append('kit photo is not full width (width:100%%): %r' % img.get('width'))
if not re.fullmatch(r'380px', img.get('height', '')):
    fails.append('kit photo height is not 380px: %r' % img.get('height'))
if img.get('object-fit') != 'contain':
    fails.append('kit photo object-fit is not contain: %r' % img.get('object-fit'))
if 'cream' not in (img.get('background', '') + img.get('background-color', '')):
    fails.append('kit photo is not on a cream background')

html = astro_p.read_text(errors='replace')
m = re.search(r'class="pzhw".*?kits\.map\(.*?\n\s*\)\)\}', html, re.S)
blk = m.group(0) if m else ''
i_img, i_name, i_desc, i_price = (blk.find(x) for x in ('<img', 'kit.name}</h4>', 'kit.desc}', 'kit.price}'))
if min(i_img, i_name, i_desc, i_price) < 0:
    fails.append('kit card markup lacks photo/name/desc/price')
elif not (i_img < i_name < i_desc < i_price):
    fails.append('kit card order is not photo, name, desc, price')

if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
