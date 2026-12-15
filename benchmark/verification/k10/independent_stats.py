#!/usr/bin/env python3.12
"""Independent recomputation of H1/H2 point statistics from indep.json (raw-derived). No scorer import."""
import json, sys, math, os, statistics as st, random, glob
ind = json.load(open(sys.argv[1])); sc = json.load(open(sys.argv[2]))['cohorts']['confirmatory']
rec, tot = ind['rec'], ind['tot']
ledger = {}
for l in open('benchmark/data/expected-runs.jsonl'):
    j = json.loads(l); ledger[j['run']] = j
pairs = {}
for r, x in rec.items():
    if x['cohort'] == 'confirmatory' and x['rep'] == 0:
        pairs.setdefault(x['task'], {})[x['arm']] = r
print('assigned tasks with both arms (confirmatory, repeat 0):', sum(1 for p in pairs.values() if len(p) == 2))
# runs in repeat sets: tasks with rep>0 exist separately
def norm_ppf(p):
    from statistics import NormalDist; return NormalDist().inv_cdf(p)
def Phi(z):
    from statistics import NormalDist; return NormalDist().cdf(z)
def bca(d, seed=20261123, B=10000):
    n = len(d); m = st.mean(d); rg = random.Random(seed)
    bs = sorted(st.mean([d[rg.randrange(n)] for _ in range(n)]) for _ in range(B))
    z0 = norm_ppf(min(max((sum(1 for b in bs if b < m) + .5 * sum(1 for b in bs if b == m)) / B, 1e-12), 1 - 1e-12))
    jk = [st.mean(d[:i] + d[i+1:]) for i in range(n)]; jm = sum(jk) / n
    a = sum((jm - j) ** 3 for j in jk) / (6 * (sum((jm - j) ** 2 for j in jk) ** 1.5))
    def q(al):
        z = norm_ppf(al); return Phi(z0 + (z0 + z) / (1 - a * (z0 + z)))
    return bs[min(max(math.floor(q(.025) * B), 0), B - 1)], bs[min(max(math.floor(q(.975) * B), 0), B - 1)]
def tci(d):
    from statistics import NormalDist
    n = len(d); m = st.mean(d); se = st.stdev(d) / math.sqrt(n)
    return m, se, n
out = {}
for name, key, mk in (('H1_tokens', None, lambda r: tot[r]), ('H2_wall', None, lambda r: rec[r]['wall'])):
    d = []; excl = []
    for t, p in sorted(pairs.items(), key=lambda kv: int(ledger[kv[1]['with']]['metadata']['task_rank'])):
        if len(p) != 2: continue
        a, b = mk(p['without']), mk(p['with'])
        # scorer rule: pair excluded when any attempt of either run lacks usage (token total is then absent)
        if name == 'H1_tokens':
            ra = [x for x in (p['without'], p['with'])]
            bad = False
            for r in ra:
                import glob
            if a <= 0 or b <= 0 or any(json.load(open(f))['tokens'] is None for r in ra for f in glob.glob(f'benchmark/data/runs/{r}/attempt-*/record.json') if os.path.exists(os.path.dirname(f)+'/events.jsonl')): excl.append(t); continue
        d.append(math.log(b / a))
    m, se, n = tci(d)
    out[name] = dict(n=n, mu=m, pct=100 * (math.exp(m) - 1), bca_pct=[100 * (math.exp(x) - 1) for x in bca(d)])
    print(name, json.dumps(out[name]), 'excluded', excl)
    s = sc[name]['summary']
    print('  scorer:', s['n'], s['mu'], s['pct_change'], s['bca_ci_pct_change'])
json.dump(out, open(sys.argv[3], 'w'), indent=1)
