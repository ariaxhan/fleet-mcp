"""Credential-free immutable scheduling checks. No benchmark arm executes."""
import importlib.util,json,pathlib,sys,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'benchmark/harness'))
import fleetbench,freeze_plan
class FreezeInputs(unittest.TestCase):
 def test_archive_identity_and_schedule(self):
  plan,mapping=freeze_plan.build()
  self.assertEqual(plan,json.loads((ROOT/'benchmark/data/plan.json').read_text()))
  self.assertEqual(len(mapping["runs"]),360)
  self.assertEqual(sum(r['active'] for r in mapping['runs']),160)
  self.assertEqual(set(plan['sequence']),{r['run_id'] for r in mapping['runs'] if r['active']})
  self.assertEqual(len(plan['repeat_tasks']),10)
  self.assertTrue(all(t['rank']<=30 for t in plan['tasks'] if t['task_id'] in plan['repeat_tasks']))
  for n in range(30,51):
   selected=[t for t in plan['tasks'] if t['cohort']=='pilot' or t['rank']<=n]
   self.assertEqual(sum(len(t['runs']) for t in selected),20+2*n+40)
  self.assertEqual(fleetbench.make_plan(plan['tasks'],'20261215'),plan)
  with self.assertRaises(ValueError):fleetbench.make_plan(plan['tasks'],'different-seed')
  with self.assertRaises(ValueError):fleetbench.make_plan(plan['tasks'][:1],'20261215')
 def test_tool_contract_matches_source(self):
  import hashlib,re
  src=(ROOT/'src/mcp.ts').read_text();c=json.loads((ROOT/'benchmark/harness/treatment-surface.json').read_text())
  self.assertEqual(c['mcp_source_sha256'],hashlib.sha256(src.encode()).hexdigest())
  self.assertEqual(c['tools'],re.findall(r"tool\('([^']+)'",src))
  self.assertEqual(c['resource_templates'],re.findall(r"uriTemplate:'([^']+)'",src))
if __name__=='__main__':unittest.main()
