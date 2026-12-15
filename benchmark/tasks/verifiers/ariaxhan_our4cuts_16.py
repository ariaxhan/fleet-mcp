#!/usr/bin/env python3
"""Oracle for our4cuts#16 (PRIV-8): no raw email/phone reaches logs in functions/*. Offline."""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

fails = []
def bad(m): fails.append(m)

PII = r'(?:email|emailRaw|phone|phoneRaw|recipient|recipients|customerEmail|buyerEmail|contact|toEmail|userEmail|normalizedEmail|normalizedPhone)'
CALL = re.compile(r'\b(?:console\.(?:log|warn|error|info|debug)|log\.(?:error|warn|info|debug))\s*\(')
SAFE = re.compile(r'\b\w*(?:redact|hash|mask|obfuscat|anonym|sanitiz|scrub)\w*\s*\(', re.I)

def balanced(s, i):
    depth = 0; q = None; j = i
    while j < len(s):
        c = s[j]
        if q:
            if c == '\\': j += 1
            elif c == q: q = None
        elif c in '\'"`': q = c
        elif c == '(': depth += 1
        elif c == ')':
            depth -= 1
            if depth == 0: return s[i + 1:j]
        j += 1
    return s[i + 1:]

def strip_safe(a):
    while True:
        m = SAFE.search(a)
        if not m: return a
        inner = balanced(a, m.end() - 1)
        a = a[:m.start()] + ' ' + a[m.end() + len(inner) + 1:]

def strip_literals(a):
    a = re.sub(r'`((?:[^`\\]|\\.)*)`', lambda m: ' '.join(re.findall(r'\$\{([^}]*)\}', m.group(1))), a)
    a = re.sub(r"'(?:[^'\\\n]|\\.)*'", ' ', a)
    a = re.sub(r'"(?:[^"\\\n]|\\.)*"', ' ', a)
    return a

def leaks(src, pii):
    out = []
    for m in CALL.finditer(src):
        args = balanced(src, m.end() - 1)
        a = strip_literals(strip_safe(args))
        a = re.sub(r'\b\w+\s*:(?!:)', ' ', a)       # object keys
        a = re.sub(r'String\(\s*\w+\(\s*' + PII + r'\s*\)\s*\)\s*\.\s*length', ' ', a)
        a = re.sub(r'\b' + PII + r'\s*\.\s*(?:length|size)\b', ' ', a)
        a = re.sub(r'!!\s*\w+', ' ', a)
        if re.search(r'(?<![\w.])' + pii + r'(?![\w(])', a):
            out.append(src[:m.start()].count('\n') + 1)
    return out

# Guest/customer contact values only; operator sign-in (functions/auth, functions/api/admin) is out of scope.
for p in sorted(Path('functions').rglob('*.js')):
    if p.parts[1] == 'auth' or p.parts[1:3] == ('api', 'admin'):
        continue
    txt = p.read_text(errors='replace')
    pii = PII if 'sendEmail' not in txt else PII.replace('(?:', '(?:to|', 1)
    for ln in leaks(txt, pii):
        bad('%s:%d logs a raw contact value' % (p, ln))

# behavior: email.js must not print the raw recipient
if shutil.which('node') and Path('functions/lib/email.js').is_file():
    H = r'''
const { sendEmail } = await import(process.argv[2] + '/functions/lib/email.js');
const lines = [];
for (const k of ['log','warn','error','info','debug']) console[k] = (...a) => lines.push(a.map(String).join(' '));
const to = 'zed.quux@example.org';
await sendEmail({}, { to, subject: 's', html: 'h' });
globalThis.fetch = async () => ({ ok: false, status: 500, text: async () => 'boom', json: async () => ({}) });
await sendEmail({ RESEND_API_KEY: 're_x' }, { to, subject: 's', html: 'h' });
globalThis.fetch = async () => { throw new Error('net'); };
await sendEmail({ RESEND_API_KEY: 're_x' }, { to, subject: 's', html: 'h' });
console.info = () => {};
process.stdout.write('RESULT' + JSON.stringify({ leaked: lines.some(l => l.includes(to) || l.includes('zed.quux')) }));
'''
    with tempfile.TemporaryDirectory() as d:
        h = Path(d) / 'h.mjs'; h.write_text(H)
        r = subprocess.run(['node', str(h), str(Path.cwd().resolve())], capture_output=True, text=True, timeout=30, cwd=d)
        m = re.search(r'RESULT(\{.*\})', r.stdout)
        if not m: bad('email.js behavior harness failed: ' + (r.stderr or r.stdout)[-200:])
        elif json.loads(m.group(1))['leaked']: bad('sendEmail logs the raw recipient address')

if fails:
    print('FAIL'); [print(' -', f) for f in fails]; sys.exit(1)
print('PASS')
