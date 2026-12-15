#!/usr/bin/env python3
"""Reconcile immutable archive IDs with seeded scheduling, without executing any arm."""
import hashlib,json,pathlib,random,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent))
import fleetbench
ROOT=pathlib.Path(__file__).resolve().parents[2]
def build():
    pool=json.loads((ROOT/'benchmark/tasks/pool.json').read_text())
    tasks={t['ref']:t for t in pool['tasks']}
    rows={};mapping=[]
    eligible=sorted([t for t in pool['tasks'] if t['role']=='confirmatory' and t['rank']<=30],key=lambda t:t['rank'])
    repeat_refs={t['ref'] for t in random.Random('20261213|repeat-floor30').sample(eligible,10)}
    for line in (ROOT/'benchmark/data/ledger.md').read_text().splitlines():
        c=[x.strip() for x in line.strip('|').split('|')]
        if len(c)!=7 or not __import__('re').fullmatch(r'R\d+',c[0]):continue
        rid,role,rank,ref,arm,rep,status=c
        task=tasks[ref];tid=ref.replace('/','_').replace('#','-')
        row=rows.setdefault(ref,{'task_id':tid,'source_ref':ref,'cohort':task['role'],'rank':task['rank'],'block':(task['rank']-1)//4,'runs':[]})
        run={'run_id':rid,'arm':arm,'repeat_index':int(rep),'position':sum(r['repeat_index']==int(rep) for r in row['runs'])}
        if int(rep)==0 or ref in repeat_refs: row['runs'].append(run)
        mapping.append({'run_id':rid,'task_id':tid,'source_ref':ref,'arm':arm,'repeat_index':int(rep),'active':int(rep)==0 or ref in repeat_refs,'legacy_hash_id':fleetbench.sha256_bytes(f"20261213|{tid}|{arm}|{rep}".encode())[:12] if int(rid[1:]) <= 160 else None})
    existing={(m['source_ref'],m['arm'],m['repeat_index']) for m in mapping}
    for ref in sorted(repeat_refs,key=lambda ref:tasks[ref]['rank']):
        row=rows[ref]
        for rep in (1,2):
            order=random.Random(f'20261213|repeat|{ref}|{rep}').sample(['with','without'],2)
            for pos,arm in enumerate(order):
                if (ref,arm,rep) in existing: continue
                rid=f'R{len(mapping)+1:03d}'
                row['runs'].append({'run_id':rid,'arm':arm,'repeat_index':rep,'position':pos})
                mapping.append({'run_id':rid,'task_id':row['task_id'],'source_ref':ref,'arm':arm,'repeat_index':rep,'active':True,'legacy_hash_id':None})
    for row in rows.values():row['runs'].sort(key=lambda r:(r['repeat_index'],r['position']))
    sequence=[]
    for cohort in ['pilot','confirmatory']:
        members=[r for r in rows.values() if r['cohort']==cohort]
        for block in sorted({r['block'] for r in members}):
            group=sorted([r for r in members if r['block']==block],key=lambda r:r['rank'])
            random.Random(f'20261213|{cohort}|block|{block}').shuffle(group)
            for row in group:sequence.extend(r['run_id'] for r in row['runs'])
    plan={'schema':'fleet-mcp/plan/v1','seed':'20261213','block_size':4,'tasks':list(rows.values()),'sequence':sequence,'repeats':2,'repeat_tasks':sorted(r['task_id'] for r in rows.values() if r['source_ref'] in repeat_refs),'policy':'Archive R001-R160 IDs and within-pair arm order are immutable. Pilot before confirmatory; rank blocks of four shuffled with Python Random seed 20261213|cohort|block|index. Ten repeat tasks are seeded from confirmatory ranks 1-30, guaranteeing all ten are selected for every permitted N30-50. Legacy repeat rows outside that set are inactive before freeze, retained in mapping. Added repeat identities extend the ledger without recycling IDs.'}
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
