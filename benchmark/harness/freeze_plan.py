#!/usr/bin/env python3
"""Reconcile immutable archive IDs with seeded scheduling, without executing any arm."""
import hashlib,json,pathlib,random,re,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import fleetbench
ROOT=pathlib.Path(__file__).resolve().parents[2]
def build():
    """Amendment C (fleet-mcp#58): active schedule = R201+ rows over pool-v2-amended.json; R001-R200 retired, kept in mapping."""
    old={t['ref']:t for t in json.loads((ROOT/'benchmark/tasks/pool.json').read_text())['tasks']}
    pool=json.loads((ROOT/'benchmark/tasks/pool-v2-amended.json').read_text())
    tasks={t['ref']:t for t in pool['tasks']}
    seed=str(pool['seed'])
    rows={};mapping=[]
    conf=sorted([t for t in pool['tasks'] if t['role']=='confirmatory' and t['rank']<=30],key=lambda t:t['rank'])
    repeat_refs={t['ref'] for t in random.Random(seed+'|repeat-floor30').sample(conf,10)}
    for line in (ROOT/'benchmark/data/ledger.md').read_text().splitlines():
        c=[x.strip() for x in line.strip('|').split('|')]
        if len(c)!=7 or not re.fullmatch(r'R\d+',c[0]):continue
        rid,role,rank,ref,arm,rep,status=c;n=int(rid[1:])
        tid=ref.replace('/','_').replace('#','-')
        if n<=200:
            mapping.append({'run_id':rid,'task_id':tid,'source_ref':ref,'arm':arm,'repeat_index':int(rep),'active':False,'retired':'superseded by amendment C pool (never run)','legacy_hash_id':fleetbench.sha256_bytes(f"20261213|{tid}|{arm}|{rep}".encode())[:12] if n<=160 else None})
            continue
        task=tasks[ref]
        row=rows.setdefault(ref,{'task_id':tid,'source_ref':ref,'cohort':task['role'],'rank':task['rank'],'block':(task['rank']-1)//4,'runs':[]})
        row['runs'].append({'run_id':rid,'arm':arm,'repeat_index':int(rep),'position':sum(r['repeat_index']==int(rep) for r in row['runs'])})
        mapping.append({'run_id':rid,'task_id':tid,'source_ref':ref,'arm':arm,'repeat_index':int(rep),'active':True,'retired':None,'legacy_hash_id':None})
    assert set(rows)==set(tasks),'ledger must cover every amended-pool task'
    assert {r for r in rows if len(rows[r]['runs'])>2}==repeat_refs,'ledger repeats differ from seeded selection'
    sequence=[]
    for cohort in ['pilot','confirmatory']:
        members=[r for r in rows.values() if r['cohort']==cohort]
        for block in sorted({r['block'] for r in members}):
            group=sorted([r for r in members if r['block']==block],key=lambda r:r['rank'])
            random.Random(f'{seed}|{cohort}|block|{block}').shuffle(group)
            for row in group:sequence.extend(r['run_id'] for r in sorted(row['runs'],key=lambda r:(r['repeat_index'],r['position'])))
    plan={'schema':'fleet-mcp/plan/v1','seed':seed,'block_size':4,'tasks':list(rows.values()),'sequence':sequence,'repeats':2,'repeat_tasks':sorted(r['task_id'] for r in rows.values() if r['source_ref'] in repeat_refs),'policy':'Amendment C (pool-v2-amended.json, seed 20261215). Archive R001-R200 belong to the superseded v1 pool, are retired and never recycled; active IDs are R201-R360 in the human ledger. Within-pair arm order is seeded by Random(seed|arm-order|ref|repeat) in extend_ledger.py. Ten repeat tasks are drawn with Random(seed|repeat-floor30) from confirmatory ranks 1-30, so all ten are selected for every permitted N30-50. Pilot before confirmatory; rank blocks of four shuffled with Python Random seed|cohort|block|index. No outcome informs any choice.'}
    plan['plan_sha256']=fleetbench.sha256_bytes(json.dumps(plan,sort_keys=True).encode())
    return plan,{'schema':'fleet-mcp/run-id-mapping/v1','ledger_sha256':fleetbench.sha256_file(ROOT/'benchmark/data/ledger.md'),'runs':mapping}
if __name__=='__main__':
    plan,mapping=build()
    for name,obj in [('plan.json',plan),('run-id-mapping.json',mapping)]:
        path=ROOT/'benchmark/data'/name
        value=json.dumps(obj,indent=2,sort_keys=True)+'\n'
        if '--check' in sys.argv:
            assert path.read_text()==value,name+' differs'
        else:path.write_text(value)
    print(json.dumps({'runs':len(mapping['runs']),'tasks':len(plan['tasks']),'plan_sha256':plan['plan_sha256']}))
