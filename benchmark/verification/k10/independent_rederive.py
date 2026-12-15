#!/usr/bin/env python3.12
"""Independent K10 re-derivation. Does NOT import the scorer (score.py/stats.py/fleetbench.py).
Reads raw archive files only (events.jsonl, record.json, verdicts, ledger) plus scored.json for comparison.
usage: independent_rederive.py ROOT(benchmark/data) SCORED(report/scored.json) OUT.json"""
import json, sys, glob, os, math, random, hashlib
root, scored_p, out_p = sys.argv[1:4]
SEED = 3701215735
scored = json.load(open(scored_p))
runs = sorted(os.path.basename(p) for p in glob.glob(f"{root}/runs/R*"))
assert len(runs) == 160, len(runs)
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def attempts(r): return sorted(a for a in glob.glob(f"{root}/runs/{r}/attempt-*") if os.path.exists(a+"/events.jsonl"))  # superseded attempts hold record.json only
ledger = {}
for l in open(f"{root}/expected-runs.jsonl"):
    j = json.loads(l); ledger[j['run']] = j
def raw_tokens(att):
    """sum over turn.completed events"""
    I = R = W = O = n = 0
    for l in open(f"{att}/events.jsonl"):
        try: e = json.loads(l)
        except Exception: continue
        if e.get('type') == 'turn.completed':
            u = e['usage']; n += 1
            I += u['input_tokens']; R += u.get('cached_input_tokens', 0)
            W += u.get('cache_write_input_tokens', 0); O += u['output_tokens']
    return dict(turns=n, total=I + O, I=I, R=R, W=W, O=O, uncached=I - R - W)
def raw_cmds(att):
    c = 0
    for l in open(f"{att}/events.jsonl"):
        try: e = json.loads(l)
        except Exception: continue
        if e.get('type') == 'item.completed' and e['item'].get('type') == 'command_execution': c += 1
    return c
res = []; fails = []
sample = random.Random(SEED).sample(runs, 24)
for r in sorted(sample):
    for att in attempts(r):
        rec = json.load(open(f"{att}/record.json"))
        t = raw_tokens(att); row = dict(run=r, attempt=os.path.basename(att), checks={})
        c = row['checks']
        c['events_sha256'] = sha(f"{att}/events.jsonl") == rec['events_sha256']
        tk = rec['tokens'] or {}
        if tk.get('total') is None:
            c['tokens_missing_consistent'] = (t['turns'] == 0 or tk.get('ok') is False, t['turns'], tk)
        else:
            c['tokens_total'] = (t['total'] == tk['total'], t['total'], tk['total'])
            c['tokens_I'] = t['I'] == tk['raw_input']
            c['tokens_R'] = t['R'] == tk['cache_read']
            c['tokens_O'] = t['O'] == tk['output']
        if rec['tool_calls'] is None: c['interrupted_attempt_consistent'] = (rec['ready_for_scoring'] is False and rec['error'] is not None, rec['error'])
        else: c['cmd_count'] = (raw_cmds(att) == (rec['tool_calls'] or {}).get('by_type',{}).get('command', 0), raw_cmds(att), rec['tool_calls'])
        c['arm_vs_ledger'] = ledger[r]['arm'] == rec['arm']
        a = os.path.basename(att).split('-')[1]
        vp = f"{root}/verdicts/{r}-a{a}.json"
        if os.path.exists(vp):
            v = json.load(open(vp)); out = open(f"{att}/verifier-stdout.log").read()
            c['verdict_vs_stdout'] = (v['correct'] == (v['exit_code'] == 0 and v['status'] == 'passed'), v['correct'], v['exit_code'], out.strip()[-20:])
            c['stdout_sha'] = sha(f"{att}/verifier-stdout.log") == v['stdout_sha256']
        elif rec['ready_for_scoring'] is False: c['verdict_vs_stdout'] = (True, 'unscored interrupted attempt: no verdict expected')
        else: c['verdict_vs_stdout'] = (False, 'no verdict file')
        c['wall_ok'] = rec.get('wall_s') is None or  abs(rec['wall_s'] - (__import__('datetime').datetime.fromisoformat(rec['end']) - __import__('datetime').datetime.fromisoformat(rec['start'])).total_seconds()) < 5
        for k, v in c.items():
            ok = v if isinstance(v, bool) else (v[0] if isinstance(v, tuple) else False)
            if not ok: fails.append((r, row['attempt'], k, v))
        res.append(row)
# full-set paired recomputation (final attempt per run, confirmatory base pairs)
runrec = {}
for r in runs:
    a = attempts(r)[-1]; runrec[r] = json.load(open(f"{a}/record.json"))
    # summed over attempts for tokens per M1
tot = {}
for r in runs:
    s = 0
    for a in attempts(r):
        rc = json.load(open(f"{a}/record.json")); tk = raw_tokens(a)['total']; s += tk
    tot[r] = s
cnt = dict(runs=len(runs), attempts=sum(len(attempts(r)) for r in runs),
           arms={x: sum(1 for r in runs if runrec[r]['arm'] == x) for x in ('with', 'without')},
           cohorts={}, )
for r in runs: cnt['cohorts'][runrec[r]['cohort']] = cnt['cohorts'].get(runrec[r]['cohort'], 0) + 1
json.dump(dict(seed=SEED, sampled=sorted(sample), results=res, failures=[list(map(str, f)) for f in fails], counts=cnt, tot=tot,
               rec={r: dict(arm=runrec[r]['arm'], task=runrec[r]['task_id'], cohort=runrec[r]['cohort'], rep=runrec[r]['repeat_index'], wall=sum(json.load(open(f"{a}/record.json"))['wall_s'] for a in attempts(r))) for r in runs}),
          open(out_p, 'w'), indent=1)
print("sampled runs", len(sample), "attempt rows", len(res), "failures", len(fails))
for f in fails: print("FAIL", f)
print(cnt)
