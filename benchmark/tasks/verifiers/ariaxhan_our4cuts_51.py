#!/usr/bin/env python3
"""Oracle for our4cuts#51: two-step "Post to Instagram" button on the share surface (stdlib + node --check, offline)."""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

fails = []
rj = Path('public/assets/result.js')
if not rj.is_file():
    print('FAIL: public/assets/result.js missing'); sys.exit(1)
js = rj.read_text()
code = re.sub(r'/\*.*?\*/', '', js, flags=re.S)
code_nc = re.sub(r'(?m)^\s*//.*$', '', code)

# the file must still parse as a module
if shutil.which('node'):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'result.mjs'; p.write_text(js)
        r = subprocess.run(['node', '--check', str(p)], capture_output=True, text=True, timeout=30)
        if r.returncode != 0:
            fails.append('result.js has a syntax error: ' + r.stderr[-200:])

# 1. button markup with the existing gradient class, labelled through i18n
m = re.search(r'<button[^>]*share-btn--ig[^>]*>(.*?)</button>', js, re.S)
if not m:
    fails.append('no Instagram button (share-btn--ig) in the share markup')
elif 'result.instagram' not in m.group(1) and 'result.instagram' not in m.group(0):
    fails.append('Instagram button is not labelled with data-i18n result.instagram')
css = Path('public/assets/share.css')
if not css.is_file() or '.share-btn--ig' not in css.read_text():
    fails.append('share.css lost the .share-btn--ig style')

# 2. platform deep links
if 'instagram://story-camera' not in code_nc:
    fails.append('no iOS deep link instagram://story-camera')
if not re.search(r"intent://story-camera#Intent;[^'\"`]*package=com\.instagram\.android[^'\"`]*scheme=instagram[^'\"`]*;end", code_nc):
    fails.append('no Android intent:// deep link for com.instagram.android')
if not re.search(r'browser_fallback_url', code_nc):
    fails.append('Android intent has no browser_fallback_url')
if not re.search(r'setTimeout[^;]*', code_nc) or 'pagehide' not in code_nc or 'clearTimeout' not in code_nc:
    fails.append('iOS fallback must be a timer cancelled on pagehide')
if code_nc.count('instagram.com') < 2 or not re.search(r'window\.open\([^)]*instagram\.com[^)]*_blank', code_nc):
    fails.append('no web fallback (iOS timer) and desktop new-tab open of instagram.com')

# 3. two steps in order: save to camera roll (existing path), then open Instagram
funcs = {}
for fm in re.finditer(r'(?:async\s+)?function\s+(\w+)\s*\([^)]*\)\s*\{', code_nc):
    i, depth = fm.end(), 1
    while i < len(code_nc) and depth:
        depth += {'{': 1, '}': -1}.get(code_nc[i], 0); i += 1
    funcs[fm.group(1)] = code_nc[fm.end():i]
openers = {n for n, b in funcs.items() if 'instagram://' in b}
ok = False
for n, b in funcs.items():
    if n == 'saveToCameraRoll':
        continue
    s = b.find('saveToCameraRoll(')
    if s < 0:
        continue
    later = b[s:]
    if 'instagram://' in later or any(re.search(r'\b' + o + r'\(', later) for o in openers if o != n):
        ok = True
if not ok:
    fails.append('no handler that saves the strip via saveToCameraRoll and then opens Instagram')
if not re.search(r'#btn-instagram|getElementById\([\'"][^\'"]*instagram|share-btn--ig', code_nc.split('SHARE_HTML', 1)[-1].split('`;', 1)[-1]) \
        and not re.search(r'addEventListener\(\s*[\'"]click', code_nc.split('`;', 1)[-1]):
    fails.append('Instagram button is never wired to a click handler')

# 4. i18n labels in all three locales
for loc in ('en', 'ko', 'es'):
    p = Path('public/v/i18n/%s.json' % loc)
    try:
        v = json.loads(p.read_text()).get('result.instagram')
    except Exception as e:
        fails.append('%s.json unreadable: %s' % (loc, e)); continue
    if not isinstance(v, str) or not v.strip():
        fails.append('%s.json lacks result.instagram' % loc)

# 5. cache-bust result.js?v= in both pages (start was v=16)
for page in ('public/result.html', 'public/v/_shell.html'):
    pp = Path(page)
    mm = re.search(r'result\.js\?v=(\d+)', pp.read_text()) if pp.is_file() else None
    if not mm:
        fails.append(page + ': no result.js?v= reference')
    elif int(mm.group(1)) <= 16:
        fails.append(page + ': result.js cache-bust version not bumped')

if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
