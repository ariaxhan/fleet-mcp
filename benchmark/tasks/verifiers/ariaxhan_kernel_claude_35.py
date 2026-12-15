#!/usr/bin/env python3
"""Oracle for kernel-claude#35: /kernel:diagnose command (stdlib, offline, content checks)."""
import json, re, sys
from pathlib import Path

fails = []
cmd = Path('commands/diagnose.md')
if not cmd.is_file():
    print('FAIL: commands/diagnose.md missing'); sys.exit(1)
text = cmd.read_text()
low = text.lower()

# frontmatter
fm = re.match(r'^---\n(.*?)\n---\n', text, re.S)
if not fm:
    fails.append('no YAML frontmatter')
else:
    if not re.search(r'^name:\s*.*diagnose', fm.group(1), re.M):
        fails.append('frontmatter name does not identify diagnose')
    if not re.search(r'^description:\s*\S', fm.group(1), re.M):
        fails.append('frontmatter has no description')

# registered in plugin.json
try:
    plugin = json.loads(Path('.claude-plugin/plugin.json').read_text())
    cmds = plugin.get('commands', [])
    entries = cmds if isinstance(cmds, list) else list(cmds.values()) if isinstance(cmds, dict) else []
    if not any(isinstance(e, str) and e.endswith('diagnose.md') for e in entries):
        fails.append('commands/diagnose.md not registered in plugin.json commands array')
    else:
        for e in entries:
            if isinstance(e, str) and e.endswith('diagnose.md') and not (Path('.claude-plugin').parent / e).resolve().is_file():
                fails.append('plugin.json diagnose entry does not resolve to a file')
except Exception as ex:
    fails.append('plugin.json unreadable: %s' % ex)


def ordered(words, start=0):
    pos = start
    for w in words:
        m = re.search(w, low[pos:])
        if not m:
            return None, w
        pos += m.end()
    return pos, None


end_bug, miss = ordered(['reproduc', 'trace', 'isolat', 'hypothes', 'diagnos', 'hand'])
if end_bug is None:
    fails.append('bug mode workflow missing or out of order near: ' + miss)
if 'refactor' not in low:
    fails.append('refactor mode missing')
else:
    end_ref, miss = ordered([r'\bmap\b', r'dependenc', r'coupling', r'risk', r'diagnos', r'hand'], end_bug or 0)
    if end_ref is None:
        fails.append('refactor mode workflow (map, dependencies, coupling, risks, diagnose, handoff) missing/out of order near: ' + miss)
if not re.search(r'bug', low) or not re.search(r'default|--refactor|mode', low):
    fails.append('dual-mode selection not described')

# structured diagnosis output
for concept in ('root cause', 'affected files', 'blast radius', 'hypothes', 'tier', 'recommend'):
    if concept not in low.replace('_', ' '):
        fails.append('diagnosis output lacks field: ' + concept)
if not re.search(r'(output|format|diagnosis)', low):
    fails.append('no output format section')

# skills loaded
for sk in ('debug', 'testing', 'architecture'):
    if not re.search(r'skills/' + sk + r'\b|\b' + sk + r'\b skill|skill[^\n]*\b' + sk + r'\b', low):
        fails.append('does not load skill: ' + sk)
    elif not Path('skills/%s/SKILL.md' % sk).is_file():
        fails.append('referenced skill file missing: ' + sk)

# telemetry into events table
if not (re.search(r'telemetry|events? table|emit', low) and re.search(r'\bevent', low) and 'agentdb' in low):
    fails.append('no telemetry: diagnosis event recorded via agentdb events')

# handoff to ingest
if not re.search(r'/kernel:ingest|kernel:ingest', low):
    fails.append('no handoff to /kernel:ingest')

if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
