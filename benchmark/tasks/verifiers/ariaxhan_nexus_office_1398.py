#!/usr/bin/env python3
"""Oracle for nexus-office#1398: static structural checks of the SwiftUI sources (stdlib, offline).
Swift cannot be compiled here, so the checks are semantic over the source text."""
import re, sys
from pathlib import Path

fails = []
swift = {str(p): p.read_text(errors='replace') for p in Path('app').rglob('*.swift')}
if not swift:
    print('FAIL: no swift sources under app/'); sys.exit(1)


def strip_comments(s):
    s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    return re.sub(r'//[^\n]*', '', s)


code = {k: strip_comments(v) for k, v in swift.items()}
allcode = '\n'.join(code.values())


def struct_body(name):
    for k, v in code.items():
        m = re.search(r'\bstruct\s+' + re.escape(name) + r'\b[^{]*\{', v)
        if m:
            i, depth = m.end(), 1
            while i < len(v) and depth:
                depth += {'{': 1, '}': -1}.get(v[i], 0); i += 1
            return v[m.end():i]
    return None


# 1. Issues tab removed everywhere
m = re.search(r'enum\s+OfficeTab[^{]*\{([^}]*)\}', allcode)
if not m:
    fails.append('OfficeTab enum not found')
elif re.search(r'\bissues\b', m.group(1)):
    fails.append('OfficeTab still has an issues case')
if re.search(r'\bIssuesScreen\b', allcode):
    fails.append('IssuesScreen still exists or is referenced')
if re.search(r'\bissuesStack\b', allcode):
    fails.append('issuesStack still exists')
shell = '\n'.join(v for k, v in code.items() if k.endswith(('OfficeShell.swift', 'Summary.swift')))
if re.search(r'OfficeTab\.issues|\.tag\(\s*\.issues\s*\)|case\s+\.issues\b', shell):
    fails.append('a tab route for issues remains')
if re.search(r'Label\(\s*"Issues"', allcode) or re.search(r'tabItem\s*\{[^}]*"Issues"', allcode):
    fails.append('an Issues tab/sidebar label remains')
if re.search(r'case\s+"issues"\s*:', allcode):
    fails.append('--screen issues deep-link case remains')

# 2. CardDetailScreen routes all_open to a dedicated view (not NeedsScreen, not plain)
cd = struct_body('CardDetailScreen')
view = None
if cd is None:
    fails.append('CardDetailScreen not found')
else:
    m = re.search(r'"all_open"[^\n{]*\{?\s*([A-Z]\w+)\s*\(', cd)
    if not m or m.group(1) in ('NeedsScreen',):
        fails.append('CardDetailScreen does not route "all_open" to a dedicated screen')
    else:
        view = m.group(1)
body = struct_body(view) if view else None
if view and body is None:
    fails.append(f'routed view {view} is not defined as a struct')
if body:
    if 'all_open' not in body:
        fails.append(f'{view} does not read the all_open card')
    for needle, why in [('Owner', 'Owner chip'), ('Repo', 'Repo chip/sort'), ('Priority', 'Priority sort'),
                        ('Age', 'Age sort'), ('OfficeRoute.item', 'tap opens item detail via OfficeRoute.item')]:
        if needle not in body:
            fails.append(f'{view} lacks {why}')
    if not (re.search(r'Any age', body) or re.search(r'NeedsScreen\.ages', body)):
        fails.append(f'{view} lacks the age menu (Any age / Over N days)')
    if not re.search(r'collaps', body, re.I):
        fails.append(f'{view} lacks collapsible repo sections')
    if not re.search(r'\.error', body):
        fails.append(f'{view} does not surface the card inventory error')
    if not re.search(r'\.count', body):
        fails.append(f'{view} shows no per-repo counts')
    if not re.search(r'(grouping|groups|Dictionary)', body):
        fails.append(f'{view} does not group by repo')
    if not re.search(r'\.filter|\.sorted|\.sort\b', body):
        fails.append(f'{view} has no filter/sort logic')

# 3. Needs You still has its controls (unchanged behaviour)
nb = struct_body('NeedsScreen')
if nb is None or not all(x in nb for x in ('Priority', 'Repo', 'Owner')):
    fails.append('NeedsScreen controls are missing or changed')

if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
