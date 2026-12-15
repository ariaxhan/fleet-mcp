#!/usr/bin/env python3
"""Oracle for modelmind#111: add the `diagnose` exercise type (structure checks derived from the brief's file list)."""
import re, sys
from pathlib import Path

fails = []
def need(c, m):
    if not c: fails.append(m)
def rd(p):
    p = Path(p)
    return p.read_text() if p.is_file() else None
def strip_comments(s):
    s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
    return re.sub(r'(^|[^:])//[^\n]*', r'\1', s)

# 1. type definition
t = rd('src/types/exercises.ts')
need(t is not None, 'src/types/exercises.ts missing')
if t:
    t = strip_comments(t)
    need(re.search(r"EXERCISE_TYPES\s*=\s*\[[^\]]*'diagnose'", t, re.S), "'diagnose' not in EXERCISE_TYPES")
    m = re.search(r'(interface|type)\s+DiagnoseExercise\b(.*?)(?=\nexport |\Z)', t, re.S)
    need(m, 'DiagnoseExercise not declared')
    if m:
        need(re.search(r"type\s*:\s*'diagnose'", m.group(2)), "DiagnoseExercise must have type: 'diagnose'")
        need(len(re.findall(r'readonly\s+\w+|\n\s+\w+\??\s*:', m.group(2))) >= 3,
             'DiagnoseExercise must declare its own fields (flawed output, causes, correct cause)')
    u = re.search(r'export type Exercise\s*=(.*?);', t, re.S)
    need(u and 'DiagnoseExercise' in u.group(1), 'DiagnoseExercise not in Exercise union')

# 2. grading function
g = rd('src/domain/grading/gradeDiagnose.ts')
need(g is not None, 'src/domain/grading/gradeDiagnose.ts missing')
if g:
    need(re.search(r'export\s+(function|const)\s+gradeDiagnose\b', g), 'gradeDiagnose not exported')
    need(all(k in g for k in ('correct', 'explanation', 'conceptUpdates')), 'gradeDiagnose must return a GradeResult')
    need(not re.search(r'\b(fetch|localStorage|document|window|console)\b', g), 'grading must be pure')

# 3. component
comp_dir = Path('src/components/exercises')
comps = [p for p in comp_dir.glob('Diagnose*.tsx')] if comp_dir.is_dir() else []
need(comps, 'no Diagnose component in src/components/exercises')
for c in comps[:1]:
    s = c.read_text()
    need(re.search(r'export\s+(const|function|default)', s) and len(s.splitlines()) > 15, f'{c} is not a real component')
    need('exercise' in s and 'onAnswer' in s, f'{c} must take an exercise and report an answer')

# 4. dispatchers
r = rd('src/components/exercises/ExerciseRenderer.tsx') or ''
need(re.search(r"case\s+'diagnose'", r), "ExerciseRenderer lacks case 'diagnose'")
need(any(re.search(r"import\s*\{[^}]*\b%s\b[^}]*\}\s*from\s*'\./%s'" % (c.stem, c.stem), r) or
         re.search(r"import\s+%s\s+from\s+'\./%s'" % (c.stem, c.stem), r) for c in comps), 'ExerciseRenderer does not import the Diagnose component')
i = rd('src/domain/grading/index.ts') or ''
need(re.search(r"case\s+'diagnose'", i) and 'gradeDiagnose' in i, "grading index lacks case 'diagnose' dispatching gradeDiagnose")
need(re.search(r"import\s*\{\s*gradeDiagnose\s*\}\s*from\s*'\./gradeDiagnose'", i), 'grading index does not import gradeDiagnose')
need(re.search(r'export\s*\{[^}]*\bgradeDiagnose\b', i), 'grading index does not re-export gradeDiagnose')

# 5. tests
tp = rd('__tests__/domain/grading/gradeDiagnose.test.ts')
need(tp is not None, '__tests__/domain/grading/gradeDiagnose.test.ts missing')
if tp:
    need('gradeDiagnose' in tp and len(re.findall(r'\b(it|test)\(', tp)) >= 2 and 'expect(' in tp,
         'gradeDiagnose test must contain at least two real test cases')
    need(re.search(r'correct\W*:?\W*(true|false)|toBe\((true|false)\)', tp), 'tests must cover correct and incorrect answers')

if fails:
    print('FAIL'); [print(' -', f) for f in fails]; sys.exit(1)
print('PASS')
