#!/usr/bin/env python3
"""Oracle for our4cuts#320: purchase welcome email must not tell buyers to Add to Home Screen (offline, node + stdlib)."""
import json, re, subprocess, sys
from pathlib import Path

fails = []
JS = r"""
import('./functions/lib/email-templates.js').then(m => {
  const out = [];
  for (const lang of ['en','ko','es']) for (const kind of ['event','venue']) {
    const r = m.purchaseWelcome({lang, kind, boothName:'Test booth', url:'https://our4cuts.com/v/test/', slug:'test', origin:'https://our4cuts.com', galleryHrs:72});
    out.push({lang, kind, subject: r.subject || '', html: r.html || ''});
  }
  console.log(JSON.stringify(out));
}).catch(e => { console.error(String(e)); process.exit(3); });
"""
BAD = re.compile(r"add to home screen|add to your home screen|home screen|홈 화면|añadir a pantalla de inicio|pantalla de inicio|full[ -]?screen|address bar|no address|전체 화면|주소창|pantalla completa|barra de direcciones", re.I)
SAFARI = re.compile(r"safari|사파리", re.I)
TAB = re.compile(r"\btab\b|탭|pestaña", re.I)

if not Path('functions/lib/email-templates.js').is_file():
    print('missing functions/lib/email-templates.js'); sys.exit(1)
r = subprocess.run(['node', '--input-type=module', '-e', JS.replace("import('./", "import('./")], capture_output=True, text=True, timeout=40)
if r.returncode != 0:
    r = subprocess.run(['node', '-e', JS], capture_output=True, text=True, timeout=40)
if r.returncode != 0:
    print('could not render purchaseWelcome:', r.stderr[-300:]); sys.exit(1)
for v in json.loads(r.stdout.strip().splitlines()[-1]):
    tag = f"{v['lang']}/{v['kind']}"
    text = re.sub(r'<[^>]+>', ' ', v['subject'] + ' ' + v['html'])
    m = BAD.search(text)
    if m: fails.append(f'{tag}: email still contains "{m.group(0)}"')
    if not SAFARI.search(text): fails.append(f'{tag}: email does not mention keeping the booth open in Safari')
    if not TAB.search(text): fails.append(f'{tag}: email does not say to keep it in a tab')

# regression test must exist and assert the phrase is absent
ok = False
for p in Path('tests').rglob('*'):
    if p.suffix not in ('.js', '.mjs', '.ts') or not p.is_file(): continue
    t = p.read_text(errors='replace')
    if 'purchaseWelcome' in t and re.search(r'home screen|홈 화면', t, re.I) and re.search(r'doesNotMatch|notMatch|not\.toMatch|not\.toContain|not\.toContain|\.includes\(.*\)\s*===\s*false|assert\.(ok|equal)\(\s*!|!\s*\w*\.?(html|text|body)?\w*\.includes|doesNotMatch|not\.match', t, re.I):
        ok = True
if not ok: fails.append('no test asserts the Add to Home Screen phrase is absent from purchaseWelcome output')
if fails: print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
