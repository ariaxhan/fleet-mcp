import json, os, re, subprocess, sys
fails = []
HOOKS = {  # script -> settings.json event it would be registered under
    'guard-context.sh': 'PreToolUse',
    'verdict-gate.sh': 'PreToolUse',
    'session-end.sh': 'SessionEnd',
    'pre-compact-commit.sh': 'PreCompact',
}
DOCS = ['CLAUDE.md', 'agents/adversary.md']
NEG = re.compile(r'removed|no longer|not (?:hook|enforced|shipped|present)|superseded|does not exist|no hook|absent|deleted|retired|was dropped|were dropped', re.I)

def rd(p):
    return open(p, encoding='utf-8', errors='ignore').read() if os.path.isfile(p) else None
try:
    settings = json.load(open('.claude/settings.json', encoding='utf-8'))
except Exception as e:
    print('cannot parse .claude/settings.json: %s' % e); sys.exit(1)
reg = {}
for ev, groups in (settings.get('hooks') or {}).items():
    for g in groups:
        for h in g.get('hooks', []):
            reg.setdefault(ev, []).append(h.get('command', ''))
if not any('release-guard.sh' in c for c in reg.get('PreToolUse', [])):
    fails.append('existing release-guard.sh PreToolUse registration was removed')
docs = {d: rd(d) for d in DOCS}
for d, t in docs.items():
    if t is None:
        fails.append('missing ' + d)
for name, ev in HOOKS.items():
    path = 'hooks/scripts/' + name
    exists = os.path.isfile(path)
    registered = any(name in c for cs in reg.values() for c in cs)
    cited = False
    for d, t in docs.items():
        for m in re.finditer(re.escape(name[:-3]) + r'(?:\.sh)?', t or ''):
            seg = t[max(0, m.start() - 250): m.end() + 250]
            if not NEG.search(seg):
                cited = True
    if exists:
        r = subprocess.run(['bash', '-n', path], capture_output=True, text=True)
        if r.returncode:
            fails.append('%s has a syntax error: %s' % (path, r.stderr.strip()))
        if not registered:
            fails.append('%s exists but is not registered in .claude/settings.json' % path)
        elif not any(name in c for c in reg.get(ev, [])):
            fails.append('%s is registered under the wrong event (expected %s)' % (name, ev))
        if registered:
            for cmd in [c for cs in reg.values() for c in cs if name in c]:
                p2 = cmd.replace('$CLAUDE_PROJECT_DIR/', '').replace('${CLAUDE_PROJECT_DIR}/', '')
                if not os.path.isfile(p2.split()[0]):
                    fails.append('registered command for %s points at a missing file: %s' % (name, cmd))
    else:
        if registered:
            fails.append('%s is registered but does not exist' % name)
        if cited:
            fails.append('%s is cited as enforcement in CLAUDE.md/agents/adversary.md but does not exist' % name)
    if not exists and not registered and cited is False:
        pass
# No doc may claim a missing hook enforces the manifest or verdict agreement
c = docs.get('CLAUDE.md') or ''
if re.search(r'Enforcement:\s*hooks/scripts/guard-context', c) and not os.path.isfile('hooks/scripts/guard-context.sh'):
    fails.append('CLAUDE.md manifest_runtime still cites guard-context as enforcement')
a = docs.get('agents/adversary.md') or ''
if re.search(r'PreToolUse gate[^.]*refuses', a, re.I) and not os.path.isfile('hooks/scripts/verdict-gate.sh'):
    fails.append('adversary.md still claims a PreToolUse gate refuses disagreeing verdicts')
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
