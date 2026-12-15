#!/usr/bin/env python3
"""Oracle for nexus-office#41: resizable panes, layout presets, face colours (stdlib, offline).
SwiftUI cannot be compiled here, so these are structural source checks derived from the brief."""
import re, sys
from pathlib import Path

fails = []
base = Path('app/Office')
if not base.is_dir():
    print('FAIL: app/Office missing'); sys.exit(1)


def strip(s):
    s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    return re.sub(r'//[^\n]*', '', s)


src = {str(p): strip(p.read_text(errors='replace')) for p in base.rglob('*.swift')}
alls = '\n'.join(src.values())

# Panes: a real resizable split rather than a fixed HStack
split_files = [k for k, v in src.items() if re.search(r'\bHSplitView\b', v)]
if not split_files:
    fails.append('no HSplitView: panes are not resizable')

# Presets Focus / Compare / Minimal as a first-class choice
preset_files = [k for k, v in src.items()
                if all(re.search(r'\b' + w + r'\b', v, re.I) for w in ('focus', 'compare', 'minimal'))
                and re.search(r'enum\s+\w*(Preset|Layout)\w*', v)]
if not preset_files:
    fails.append('no layout preset type offering focus, compare and minimal')
elif not re.search(r'CaseIterable', '\n'.join(src[f] for f in preset_files)):
    fails.append('presets are not enumerable for a picker (CaseIterable)')
ui = [k for k, v in src.items() if 'Views' in k and re.search(r'(Picker|Menu|Button|Toggle)', v)
      and re.search(r'(layout|preset)', v, re.I)]
if not ui:
    fails.append('no view offers a layout preset control')

# Compare: two detail panes in a split, and a desk can be dropped on a pane
for f in split_files:
    v = src[f]
    i = v.lower().find('compare')
    if i < 0:
        continue
    seg = v[i:]
    if not re.search(r'(onDrop|dropDestination|deskDrop|DropDelegate)', seg):
        fails.append(f'{f}: compare layout has no drop handling for dragging a desk into a pane')
    break
else:
    if split_files:
        fails.append('HSplitView layout does not handle a compare preset')

# Shot harness: app-compare framing
shoot = Path('scripts/shoot.sh')
if not shoot.is_file() or not re.search(r'\bcompare\b', shoot.read_text()):
    fails.append('scripts/shoot.sh has no compare framing (app-compare.png)')
harness = '\n'.join(v for k, v in src.items() if 'Shot' in k)
if not re.search(r'compare', harness, re.I):
    fails.append('shot harness does not know a compare framing')

# Faces: deterministic, unique palette; strict hex parsing; unit tests for both
faces = src.get('app/Office/Model/Faces.swift', '')
m = re.search(r'coats\s*=\s*\[(.*?)\]', faces, re.S)
if not m:
    fails.append('Faces.coats palette not found')
else:
    colours = re.findall(r'"(#[0-9a-fA-F]{6})"', m.group(1))
    if len(colours) < 2 or len({c.lower() for c in colours}) != len(colours):
        fails.append('face palette has duplicate or too few colours')
if not re.search(r'func\s+normalise|func\s+parse\w*\(hex', faces + alls):
    fails.append('no strict hex parser')
tests = '\n'.join(strip(p.read_text(errors='replace')) for p in Path('app/OfficeTests').rglob('*.swift')) \
    if Path('app/OfficeTests').is_dir() else ''
if not (re.search(r'normalise|parse', tests) and re.search(r'Set\(|unique|distinct|duplicate', tests, re.I)):
    fails.append('no unit tests for palette uniqueness and hex parsing')

if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
