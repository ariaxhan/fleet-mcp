#!/usr/bin/env python3.12
"""Amendment C ledger extension (fleet-mcp#58): append R201+ rows for the 60-task amended pool.

Archive R001-R200 belong to the superseded v1 pool and are never deleted or recycled; their status becomes
RETIRED-SUPERSEDED (never run). New rows follow pool-v2-amended.json: pilot ranks 1-10 then confirmatory 1-50,
within-pair arm order seeded by Random('20261215|arm-order|<ref>|<repeat>'), ten repeat tasks drawn with
Random('20261215|repeat-floor30') from confirmatory ranks 1-30. Idempotent. Starts no agent."""
import json, pathlib, random, re
ROOT = pathlib.Path(__file__).resolve().parents[2]
SEED = '20261215'
def main():
    path = ROOT / 'benchmark/data/ledger.md'
    lines = path.read_text().splitlines()
    out, have = [], 0
    for line in lines:
        c = [x.strip() for x in line.strip('|').split('|')]
        if len(c) == 7 and re.fullmatch(r'R\d+', c[0]):
            have = max(have, int(c[0][1:]))
            if int(c[0][1:]) <= 200 and c[6] == 'NOT RUN':
                line = line.replace('| NOT RUN |', '| RETIRED-SUPERSEDED |')
        out.append(line)
    if have > 200:
        path.write_text('\n'.join(out) + '\n'); return have
    pool = json.loads((ROOT / 'benchmark/tasks/pool-v2-amended.json').read_text())['tasks']
    pilot = sorted([t for t in pool if t['role'] == 'pilot'], key=lambda t: t['rank'])
    conf = sorted([t for t in pool if t['role'] == 'confirmatory'], key=lambda t: t['rank'])
    repeat = {t['ref'] for t in random.Random(f'{SEED}|repeat-floor30').sample([t for t in conf if t['rank'] <= 30], 10)}
    out += ['', '## Amendment C schedule (fleet-mcp#58, pool-v2-amended.json, seed 20261215)', '',
            'R001-R200 above are retired, never run, and never recycled. These rows are the active schedule. No agent arm has run.', '',
            '| Run | Role | Task rank | Task | Arm | Repeat | Status |', '|---|---|---|---|---|---|---|']
    n = 200
    for t in pilot + conf:
        reps = [0] + ([1, 2] if t['ref'] in repeat else [])
        for rep in reps:
            for arm in random.Random(f"{SEED}|arm-order|{t['ref']}|{rep}").sample(['with', 'without'], 2):
                n += 1
                role = t['role'] if rep == 0 else 'confirmatory-repeat'
                out.append(f"| R{n:03d} | {role} | {t['rank']} | {t['ref']} | {arm} | {rep} | NOT RUN |")
    out += ['', f'Total expected runs after amendment: {n} rows (R001-R200 retired; R201-R{n} active: pilot 20, confirmatory 100, repeatability 40).']
    path.write_text('\n'.join(out) + '\n')
    return n
if __name__ == '__main__': print(main())
