"""Synthetic full-grid receipt validation, no benchmark or power execution."""
import copy
import hashlib
import json
import math
import pathlib
import sys
import tempfile
import unittest
from statistics import stdev
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'benchmark/harness'))
import power
import freeze_pilot_n as freeze


class FreezePilotN(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = pathlib.Path(self.temp.name)
        values = list(range(10))
        pairs = [dict(value=x, with_run=f'R{201+i*2}', without_run=f'R{202+i*2}') for i,x in enumerate(values)]
        excluded = [p for p in pairs if 'R203' not in (p['with_run'],p['without_run'])]
        sd = max(stdev(values),stdev(p['value'] for p in excluded))
        sigma = sd*math.sqrt(9/power.chi2_ppf(.05,9))
        self.write('token.json',values)
        self.write('variance.json',dict(valid_for_planning=True,errors=[],metrics=dict(tokens=dict(all_pairs=dict(n=10,sd=stdev(values),pairs=pairs),excluding_R203=dict(n=9,sd=stdev(p['value'] for p in excluded),pairs=excluded)))))
        self.write('planning.json',dict(planning_sd=sd,planning_df=9,sd_upper95=sigma,planning_sd_source='synthetic',pilot_input_sha256=freeze.sha(self.root/'token.json'),variance_sha256=freeze.sha(self.root/'variance.json')))
        rows=[]
        for shape in ('normal','student_t5','centered_exponential'):
            for n in range(30,101):
                rows.append(dict(shape=shape,n=n,trials=1000,bca_improvement=.8 if n>=40 else .7,t_improvement=.8,point_target=.5,bca_joint=.4,t_joint=.4,bca_degenerate=0,mc_se_max=.5/math.sqrt(1000)))
        self.result=dict(validation_only=False,seed=20261123,pilot_n=10,simulation_parameters=dict(ns=list(range(30,101)),trials=1000,resamples=10000,pilot_n=10),pilot_sd=stdev(values),planning_sd=sd,planning_sd_source='synthetic',sd_upper95=sigma,resamples=10000,rows=rows,required_n=40,required_n_exceeds_search=None,selected_n=40,target_claim='power-planned-only')
        self.write('power.json',dict(result=self.result,execution={}))
        self.write('plan.json',dict(tasks=[dict(cohort='pilot',runs=[dict(run_id=f'R{x}') for x in range(201,221)]),dict(cohort='confirmatory',runs=[dict(run_id='R221')])]))
        for name in ('benchmark/preregistration.md','benchmark/preregistration.json','benchmark/amendment-v2.md','benchmark/amendment-v2.json','benchmark/harness/power.py','benchmark/harness/stats.py','benchmark/harness/parallel_power.py'):
            path=self.root/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text('synthetic fixture')
        for run in range(201,221):
            (self.root/f'runs/R{run}/attempt-1').mkdir(parents=True)
            self.write(f'runs/R{run}/attempt-1/record.json',dict(run_id=f'R{run}',cohort='pilot',start='2026-01-01'))
            (self.root/f'runs/R{run}/attempt-1/events.jsonl').write_text('synthetic events')
        self.refresh_sources()
        self.bind_power()

    def refresh_sources(self):
        variance=json.loads((self.root/'variance.json').read_text())
        paths=[self.root/'plan.json',*(self.root/'runs').rglob('record.json'),*(self.root/'runs').rglob('events.jsonl')]
        variance['inputs_sha256']={str(path.relative_to(self.root)):freeze.sha(path) for path in paths}
        for name in ('benchmark/harness/power.py','benchmark/harness/stats.py','benchmark/preregistration.md','benchmark/preregistration.json','benchmark/amendment-v2.md','benchmark/amendment-v2.json'):
            variance['inputs_sha256']['repo:'+name]=freeze.sha(self.root/name)
        self.write('variance.json',variance)
        planning=json.loads((self.root/'planning.json').read_text())
        planning['variance_sha256']=freeze.sha(self.root/'variance.json')
        self.write('planning.json',planning)

    def bind_power(self):
        output=json.loads((self.root/'power.json').read_text())
        planning=json.loads((self.root/'planning.json').read_text())
        inputs=dict(pilot=json.loads((self.root/'token.json').read_text()), ns=list(range(30,101)),trials=1000,resamples=10000,seed=20261123,planning_sd=planning['planning_sd'],planning_sd_source=planning['planning_sd_source'],implementation={name:freeze.sha(self.root/'benchmark/harness'/name) for name in ('power.py','stats.py','parallel_power.py')})
        output['execution']=dict(input_key=hashlib.sha256(json.dumps(inputs,sort_keys=True,allow_nan=False).encode()).hexdigest())
        self.write('power.json',output)

    def write(self,name,value):
        (self.root/name).write_text(json.dumps(value))

    def build(self):
        return freeze.build_receipt(self.root/'power.json',self.root/'variance.json',self.root/'token.json',self.root/'planning.json',self.root/'plan.json',self.root/'runs',[self.root/'benchmark'/x for x in ('preregistration.md','preregistration.json','amendment-v2.md','amendment-v2.json')],[self.root/'benchmark/harness'/x for x in ('power.py','stats.py','parallel_power.py')],recorded_at='2026-12-15T00:00:00+00:00',repo_root=self.root)

    def test_valid_grid_and_hashes(self):
        receipt=self.build()
        self.assertEqual(receipt['selected_n'],40)
        self.assertEqual(receipt['planning_df'],9)
        self.assertEqual(len(receipt['inputs_sha256']),12)

    def test_rejects_incomplete_or_manipulated_grid(self):
        for change in ('missing','duplicate','validation','selected','rate'):
            result=copy.deepcopy(self.result)
            if change=='missing':result['rows'].pop()
            if change=='duplicate':result['rows'][-1]=result['rows'][0]
            if change=='validation':result['validation_only']=True
            if change=='selected':result['selected_n']=39
            if change=='rate':result['rows'][0]['bca_improvement']=float('nan')
            self.write('power.json',dict(result=result))
            with self.subTest(change=change),self.assertRaises(ValueError):self.build()

    def test_rejects_nonpilot_raw_record_despite_cohort_label(self):
        (self.root/'runs/R221/attempt-1').mkdir(parents=True)
        self.write('runs/R221/attempt-1/record.json',dict(run_id='R221',cohort='pilot',start='2026-01-01'))
        with self.assertRaises(ValueError):self.build()

    def test_receipt_write_never_overwrites_different_bytes(self):
        path=self.root/'receipt.json'
        freeze.write_receipt(path,self.build())
        original=path.read_bytes()
        freeze.write_receipt(path,self.build())
        with self.assertRaises(ValueError):freeze.write_receipt(path,dict(selected_n=50))
        self.assertEqual(path.read_bytes(),original)

    def test_cap_preserves_unproven_and_requires_conservative_sd(self):
        result=copy.deepcopy(self.result)
        for row in result['rows']:
            row['bca_improvement']=.7
        result.update(required_n=None,required_n_exceeds_search=100,selected_n=50,target_claim='UNPROVEN')
        self.write('power.json',dict(result=result))
        self.bind_power()
        receipt=self.build()
        self.assertEqual(receipt['selected_n'],50)
        self.assertEqual(receipt['target_claim'],'UNPROVEN')
        result['planning_sd']*=.99
        self.write('power.json',dict(result=result))
        with self.assertRaises(ValueError):self.build()

    def test_missing_pilot_record_rejected(self):
        (self.root/'runs/R220/attempt-1/record.json').unlink()
        with self.assertRaises(ValueError):self.build()

    def test_tampered_source_and_missing_provenance_rejected(self):
        for name in ('runs/R201/attempt-1/record.json','runs/R201/attempt-1/events.jsonl','benchmark/harness/power.py','benchmark/harness/parallel_power.py','benchmark/preregistration.md'):
            original=(self.root/name).read_text()
            (self.root/name).write_text(original+' ')
            with self.subTest(name=name),self.assertRaises(ValueError):self.build()
            (self.root/name).write_text(original)
        variance=json.loads((self.root/'variance.json').read_text())
        del variance['inputs_sha256']['runs/R201/attempt-1/events.jsonl']
        self.write('variance.json',variance)
        planning=json.loads((self.root/'planning.json').read_text())
        planning['variance_sha256']=freeze.sha(self.root/'variance.json')
        self.write('planning.json',planning)
        with self.assertRaises(ValueError):self.build()

    def test_zero_sd_fails_even_with_matching_numeric_fields(self):
        variance=json.loads((self.root/'variance.json').read_text())
        for subset in variance['metrics']['tokens'].values():
            subset['sd']=0
            for pair in subset['pairs']:pair['value']=0
        self.write('token.json',[0]*10)
        self.write('variance.json',variance)
        planning=json.loads((self.root/'planning.json').read_text())
        planning.update(planning_sd=0,sd_upper95=0,pilot_input_sha256=freeze.sha(self.root/'token.json'),variance_sha256=freeze.sha(self.root/'variance.json'))
        self.write('planning.json',planning)
        result=copy.deepcopy(self.result)
        result.update(pilot_sd=0,planning_sd=0,sd_upper95=0)
        self.write('power.json',dict(result=result))
        with self.assertRaises(ValueError):self.build()

    def test_added_postlaunch_attempt_refused_with_or_without_provenance(self):
        path=self.root/'runs/R201/attempt-2'
        path.mkdir()
        self.write('runs/R201/attempt-2/record.json',dict(run_id='R201',start='2026-01-02',selftest=False))
        (path/'events.jsonl').write_text('synthetic second attempt')
        with self.assertRaises(ValueError):self.build()
        self.refresh_sources()
        with self.assertRaises(ValueError):self.build()

    def test_prelaunch_abort_preserved_separately(self):
        path=self.root/'runs/R201/attempt-2'
        path.mkdir()
        self.write('runs/R201/attempt-2/record.json',dict(run_id='R201',terminal_stage='prelaunch',selftest=False))
        receipt=self.build()
        self.assertIn(str(path/'record.json'),receipt['excluded_record_sha256'])
        self.assertNotIn(str(path/'record.json'),receipt['raw_record_sha256'])
