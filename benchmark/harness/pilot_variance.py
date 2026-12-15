"""Pilot-only variance from captured raw data. Run from the repository root.
Refuses incomplete pairs, duplicate postlaunch attempts and preexisting nonpilot outcomes.
No agent arm is launched and no missing measurement is reconstructed.
"""
import sys,pathlib,json,math,hashlib,datetime
from statistics import stdev
sys.path.insert(0,'benchmark/harness')
import score,power
root=pathlib.Path('benchmark/data');out=pathlib.Path('benchmark/analysis/pilot');out.mkdir(parents=True,exist_ok=True)
plan,attempts,verdicts,costs,faults,hashes=score.load_raw(str(root))
tasks=[t for t in plan['tasks'] if t['cohort']=='pilot'];expected={r['run_id'] for t in tasks for r in t['runs'] if r['repeat_index']==0}
assert len(tasks)==10 and len(expected)==20
other_ids={r['run_id'] for t in plan['tasks'] if t['cohort']!='pilot' for r in t['runs']}
confirmatory_observed=bool(other_ids & attempts.keys())
assert not confirmatory_observed,'Confirmatory or repeatability outcome exists before N freeze'
assert not (expected-attempts.keys()), sorted(expected-attempts.keys())
summ={};errors=[];threads=[]
for rid in sorted(expected):
 assert len(attempts[rid])==1,('Unadjudicated duplicate postlaunch attempts',rid)
 for rec,events in attempts[rid]:
  if not rec.get('ready_for_scoring'):errors.append({'run_id':rid,'not_ready':True})
  if rec.get('thread_id'):threads.append(rec['thread_id'])
 try:
  summ[rid]=score.summarize_run(rid,attempts[rid])
  if summ[rid]['mismatches']:errors.append({'run_id':rid,'mismatches':summ[rid]['mismatches']})
 except (KeyError,TypeError,ValueError) as e:errors.append({'run_id':rid,'unscorable':repr(e)})
assert len(set(threads))==len(threads),'duplicate agent thread'
rows=score.paired_rows(plan,summ,verdicts,'pilot')
flagged=next(r['task_id'] for r in rows if 'R203' in (r['with_run'],r['without_run']))
def correct(row,arm):
 s=row[arm];vs=verdicts.get(row[arm+'_run'])
 if not s or s['timed_out'] or not vs:return 0
 v=sorted(vs)[-1][1]
 return int(v.get('status') not in ('error','timeout') and bool(v.get('correct')))
def values(metric,exclude=False):
 vals=[];missing=[]
 for row in rows:
  if exclude and row['task_id']==flagged:continue
  if metric=='correctness':x=correct(row,'with')-correct(row,'without')
  else:
   def get(s):
    if s is None:return None
    if metric=='tokens':return s['tokens']['total'] if s.get('tokens') else None
    return s.get('wall_s')
   a,b=get(row['with']),get(row['without'])
   if a is None or b is None or not math.isfinite(a) or not math.isfinite(b) or min(a,b)<=0:
    missing.append(row['task_id']);continue
   x=math.log(a/b)
  vals.append({'task_id':row['task_id'],'value':x,'with_run':row['with_run'],'without_run':row['without_run']})
 return {'pairs':vals,'n':len(vals),'sd':stdev(v['value'] for v in vals) if len(vals)>1 else None,'missing_tasks':missing}
metrics={m:{'all_pairs':values(m),'excluding_R203':values(m,True)} for m in ('tokens','wall','correctness')}
for rid in sorted(expected):
 for p in sorted((root/'runs'/rid).rglob('*')):
  if p.is_file():hashes[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
for name in ['benchmark/harness/pilot_variance.py','benchmark/harness/score.py','benchmark/harness/capture.py','benchmark/harness/power.py','benchmark/harness/stats.py','benchmark/preregistration.md','benchmark/preregistration.json','benchmark/amendment-v2.md','benchmark/amendment-v2.json','benchmark/verification/pilot/power-interpretation-2026-12-15.md']:
 p=pathlib.Path(name)
 assert p.exists(),('Missing provenance',name)
 hashes['repo:'+name]=hashlib.sha256(p.read_bytes()).hexdigest()
valid=not errors and metrics['tokens']['all_pairs']['n']==10 and metrics['tokens']['excluding_R203']['n']==9 and math.isfinite(max(metrics['tokens']['all_pairs']['sd'] or 0,metrics['tokens']['excluding_R203']['sd'] or 0)) and max(metrics['tokens']['all_pairs']['sd'] or 0,metrics['tokens']['excluding_R203']['sd'] or 0)>0
r={'schema':'fleet-mcp.pilot-variance/v1','observed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'cohort':'pilot','pooling':'Pilot only, never pooled with confirmatory','inputs_sha256':hashes,'plan_sha256':plan['plan_sha256'],'errors':errors,'valid_for_planning':valid,'flagged_mixed_harness_task':flagged,'metrics':metrics,'deviations':['R203 v1 isolation unverified and server logs lost; retained by amendment v2'],'confirmatory_outcomes_observed':confirmatory_observed}
(out/'variance.json').write_text(json.dumps(r,indent=2)+'\n')
assert valid,('Invalid planning data',errors)
allp=metrics['tokens']['all_pairs'];ex=metrics['tokens']['excluding_R203'];assert allp['n']==10 and ex['n']==9
selected=max(allp['sd'],ex['sd']);assert selected>0
pilot=[p['value'] for p in allp['pairs']]
(out/'token-log-ratios.json').write_text(json.dumps(pilot,indent=2)+'\n')
sel={'observed_all_pair_sd':allp['sd'],'excluding_R203_sd':ex['sd'],'planning_sd':selected,'planning_df':9,'planning_sd_source':'benchmark/analysis/pilot/variance.json: max(tokens.all_pairs.sd,tokens.excluding_R203.sd); interpretation power-interpretation-2026-12-15.md','pilot_input_sha256':hashlib.sha256((out/'token-log-ratios.json').read_bytes()).hexdigest(),'variance_sha256':hashlib.sha256((out/'variance.json').read_bytes()).hexdigest(),'sd_upper95':selected*math.sqrt(9/power.chi2_ppf(.05,9)),'excluded_subset_upper95_sensitivity':ex['sd']*math.sqrt(8/power.chi2_ppf(.05,8))}
(out/'planning-input.json').write_text(json.dumps(sel,indent=2)+'\n')
print(json.dumps({'pairs':10,'planning_sd':selected,'sd_upper95':sel['sd_upper95']}))
