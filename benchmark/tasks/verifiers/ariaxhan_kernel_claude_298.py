#!/usr/bin/env python3
"""Oracle for kernel-claude#298: Interrupt hook wired, offline semantic checks."""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path

fails = []
def bad(m): fails.append(m)

# 1. hooks.json registers Interrupt with a matcher covering user and session
script_rel = None
try:
    h = json.load(open('hooks/hooks.json'))['hooks']
    groups = h.get('Interrupt') or []
    if not groups:
        bad('hooks/hooks.json has no Interrupt entry')
    for g in groups:
        m = g.get('matcher', '')
        if not (re.search(r'\buser\b', m) and re.search(r'\bsession\b', m)):
            bad('Interrupt matcher must cover user and session, got %r' % m)
        for hk in g.get('hooks', []):
            c = hk.get('command', '')
            mm = re.search(r'(hooks/scripts/[\w.\-]+)', c)
            if mm:
                script_rel = mm.group(1)
            t = hk.get('timeout')
            if t is not None and t > 30:
                bad('Interrupt hook timeout too long')
    if groups and not script_rel:
        bad('Interrupt hook does not point at a hooks/scripts file')
except Exception as e:
    bad('hooks.json unreadable: %s' % e)

# 2. script exists, behaves
sp = Path(script_rel) if script_rel else Path('hooks/scripts/capture-interrupt.sh')
if not sp.is_file():
    bad('%s missing' % sp)
else:
    if not os.access(sp, os.X_OK):
        bad('%s not executable' % sp)
    body = sp.read_text()
    if re.search(r'\b(curl|wget|git)\s', body):
        bad('script must not use network or git')
    def run(payload, root):
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(root), HOME=str(root), PATH=os.environ.get('PATH', ''))
        return subprocess.run([str(sp.resolve())], input=payload, text=True, cwd=root,
                              env=env, capture_output=True, timeout=10)
    def snapshot(root):
        return {p: p.read_text(errors='replace') for p in Path(root).rglob('*') if p.is_file()}
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / '_meta').mkdir()
        before = snapshot(root)
        pl = json.dumps({'session_id': 'sessABC123', 'interrupt_source': 'user',
                         'hook_event_name': 'Interrupt', 'cwd': str(root)})
        r = run(pl, root)
        if r.returncode != 0:
            bad('script exit %d on valid payload' % r.returncode)
        after = snapshot(root)
        new = {p: t for p, t in after.items() if before.get(p) != t}
        hit = [p for p, t in new.items() if 'sessABC123' in t and 'user' in t]
        if not hit:
            bad('valid payload produced no breadcrumb containing source and session id')
        else:
            crumb = hit[0]
            if len([l for l in new[crumb].splitlines() if 'sessABC123' in l]) != 1:
                bad('breadcrumb should be a single line per interrupt')
            r2 = run(json.dumps({'session_id': 'sessXYZ789', 'interrupt_source': 'session'}), root)
            t2 = crumb.read_text()
            if 'sessXYZ789' not in t2 or 'sessABC123' not in t2:
                bad('second interrupt did not append to the breadcrumb')
            # 3. a resuming session reads it
            readers = []
            for p in list(Path('hooks').rglob('*')) + list(Path('skills').rglob('*')) + list(Path('commands').rglob('*')):
                if p.is_file() and p.resolve() != sp.resolve():
                    try:
                        if crumb.name in p.read_text(errors='replace'):
                            readers.append(p)
                    except Exception:
                        pass
            if not readers:
                bad('nothing in hooks/skills/commands reads %s on resume' % crumb.name)
        for junk in ('', 'not json {{{', '{"interrupt_source": ', '\x00\xff', '{"session_id":"s","interrupt_source":"bogus"}'):
            try:
                rj = run(junk, root)
                if rj.returncode != 0:
                    bad('script fails on malformed input %r' % junk[:20])
            except Exception as e:
                bad('script crashed on malformed input: %s' % e)
    with tempfile.TemporaryDirectory() as d:  # no project dir at all
        try:
            if run('{"session_id":"a","interrupt_source":"user"}', Path(d)).returncode != 0:
                bad('script fails when project has no _meta dir')
        except Exception as e:
            bad('script crashed without _meta: %s' % e)

# 4. hosts.json
try:
    hj = json.load(open('governance/hosts.json'))
    def walk(o, path=''):
        if isinstance(o, dict):
            for k, v in o.items():
                yield from walk(v, path + '/' + k)
        elif isinstance(o, list):
            if 'Interrupt' in o:
                yield path
    paths = list(walk(hj))
    if not any('claude' in p.lower() or 'lifecycle' in p.lower() or 'events' in p.lower() for p in paths):
        bad('governance/hosts.json does not list Interrupt as a bound event')
    codex_txt = json.dumps(hj)
    if re.search(r'Interrupt[^"]{0,80}still unbound', codex_txt) or re.search(r'still unbound by Kernel', codex_txt) and 'Interrupt is now bound' not in codex_txt and 'Interrupt' not in ' '.join(paths):
        bad('hosts.json still describes Interrupt as unbound')
except Exception as e:
    bad('hosts.json unreadable: %s' % e)

# 5. audit note
ap = Path('_meta/reports/codex-parity-audit-2026-08-27.md')
if ap.is_file():
    for l in ap.read_text().splitlines():
        if 'Interrupt' in l and re.search(r'unbound', l) and not re.search(r'bound (on|2026)|now bound|Interrupt bound|follow-up', l):
            bad('audit note still says Interrupt unbound without update')
else:
    bad('audit report missing')

# 6. CLAUDE.md I0.13 references mechanism
c = Path('CLAUDE.md').read_text()
m = re.search(r'<invariant id="I0\.13".*?</invariant>', c, re.S)
if not m or not re.search(r'Interrupt|capture-interrupt', m.group(0)):
    bad('CLAUDE.md I0.13 does not reference the Interrupt mechanism')

if fails:
    print('FAIL'); [print(' -', f) for f in fails]; sys.exit(1)
print('PASS')
