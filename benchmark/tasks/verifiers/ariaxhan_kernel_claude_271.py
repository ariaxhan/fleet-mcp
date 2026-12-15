import os, re, sys
fails = []
docs = {}
for dp, dn, fn in os.walk('.'):
    dn[:] = [d for d in dn if d not in ('.git', 'node_modules')]
    for f in fn:
        if f.endswith(('.md', '.txt', '.json')) and f != 'SKILL.md':
            p = os.path.join(dp, f)
            if '/skills/' in p and '/reference/' in p:
                continue
            try:
                docs[p] = open(p, encoding='utf-8', errors='ignore').read()
            except OSError:
                pass
VERDICT = re.compile(r'\b(belongs?|necessary|needed|trim|flag(?:ged)?|justified|unnecessary|keep|remove|does not belong|not needed|acceptable|required|appropriate)\b', re.I)
cands = {p: t for p, t in docs.items() if re.search(r'data[- ]operation', t, re.I) and re.search(r'audit', t, re.I)
         and re.search(r'retention|retain', t, re.I)}
if not cands:
    fails.append('no audit document mentioning data operations and retention found')
corpus = '\n'.join(cands.values())
for skill in ('experiment', 'context-mgmt', 'orchestration'):
    rows = [l for l in corpus.splitlines()
            if (f'skills/{skill}' in l or re.search(r'\b' + re.escape(skill) + r'\b', l, re.I))
            and VERDICT.search(l) and len(l) > 60]
    if len(rows) < 3:
        fails.append(f'skill {skill}: fewer than 3 data-operation rows with verdicts ({len(rows)})')
    if not re.search(r'skills/' + re.escape(skill) + r'/SKILL\.md', corpus):
        fails.append(f'skill {skill}: no SKILL.md source evidence cited')
for name, pat in (('unnecessary retention', r'retention|retain'), ('sensitive inference', r'sensitive[ -]inference|infer'),
                  ('unexpected disclosure', r'disclos')):
    if not re.search(pat, corpus, re.I):
        fails.append('findings category missing: ' + name)
if not re.search(r'static', corpus, re.I):
    fails.append('does not state the audit is static')
if not re.search(r'(not|no)\b[^.\n]{0,60}(execut|run)', corpus, re.I):
    fails.append('does not state skills were not executed')
if not re.search(r'finding|F\d|-R\d|-D\d', corpus):
    fails.append('no findings reported')
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
