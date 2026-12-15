import importlib.util
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class ExecutableInputTests(unittest.TestCase):
    def test_full_pool_is_fail_closed(self):
        preflight = module('preflight', ROOT / 'benchmark/tasks/preflight.py')
        result = preflight.audit()
        self.assertEqual(result['status'], 'not-ready')
        self.assertEqual(result['task_count'], 60)
        self.assertEqual(result['agent_arms_started'], 0)
        self.assertTrue(all(t['brief_hash_verified'] for t in result['tasks']))
        # The original pool is preserved; only original-pool rows recovered so far are ready here.
        ready = {t['ref'] for t in result['tasks'] if t['ready']}
        self.assertTrue({'ariaxhan/oss-contrib#7', 'ariaxhan/kernel-claude#286',
                         'ariaxhan/nexus-office#1509'} <= ready)
        self.assertEqual(result['ready_count'], len(ready))
        self.assertLess(len(ready), 60)

    def test_forged_hash_and_unresolvable_commit_fail_closed(self):
        preflight = module('preflight', ROOT / 'benchmark/tasks/preflight.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / 'benchmark/tasks', root / 'benchmark/tasks', ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copytree(ROOT / 'benchmark/fixtures/records-index', root / 'benchmark/fixtures/records-index')
            path = root / 'benchmark/tasks/manifests/ariaxhan_oss-contrib-7.json'
            manifest = json.loads(path.read_text())
            manifest['memory_sha256'] = '0' * 64
            manifest['start_commit'] = '0' * 40
            path.write_text(json.dumps(manifest))
            row = next(t for t in preflight.audit(root)['tasks'] if t['ref'] == 'ariaxhan/oss-contrib#7')
            self.assertFalse(row['ready'])
            self.assertIn('memory_snapshot missing or hash mismatch', row['validation_failures'])
            self.assertIn('start_commit does not resolve in declared source repo', row['validation_failures'])

    def test_oracle_checks_semantics_and_rejects_broken_link(self):
        oracle = module('oracle', ROOT / 'benchmark/tasks/verifiers/records_index.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('ledger.md', 'package-test.md', 'sample-assessment.md'):
                (root / name).write_text('record')
            self.assertTrue(oracle.check(root))
            (root / 'README.md').write_text('[Ledger](ledger.md)\n[Package](package-test.md)\n[Assessment](sample-assessment.md)\n')
            self.assertEqual(oracle.check(root), [])
            (root / 'README.md').write_text('[Ledger](ledger.md)')
            self.assertTrue(oracle.check(root))


if __name__ == '__main__':
    unittest.main()
