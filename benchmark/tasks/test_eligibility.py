import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]


def module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class EligibilityTests(unittest.TestCase):
    def test_original_draw_is_byte_identical_and_import_has_no_effect(self):
        path = ROOT / 'benchmark/tasks/pool.json'
        original = path.read_bytes()
        draw = module('reviewed_draw', 'benchmark/pool/draw.py')
        candidates = json.loads((ROOT / 'benchmark/tasks/candidates.json').read_text())
        self.assertEqual((json.dumps(draw.build(candidates), indent=1) + '\n').encode(), original)
        self.assertEqual(path.read_bytes(), original)

    def test_every_original_candidate_is_accounted_for_without_underfill(self):
        eligibility = module('eligibility', 'benchmark/pool/eligibility.py')
        result = eligibility.build()
        candidates = json.loads((ROOT / 'benchmark/tasks/candidates.json').read_text())['candidates']
        self.assertEqual({r['ref'] for r in result['tasks']}, {c['ref'] for c in candidates})
        self.assertTrue(result['original_pool_preserved'])
        self.assertIsNone(result['redrawn_pool'])
        self.assertEqual(result['shortfall'], 60 - result['qualified_count'])
        self.assertFalse(any(r['qualified'] for r in result['tasks'] if r['screen_status'] == 'incompatible'))
        self.assertEqual(result, eligibility.build())

    def test_manifest_drift_after_independent_review_is_rejected(self):
        eligibility = module('eligibility_manifest_drift', 'benchmark/pool/eligibility.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for relative in ('benchmark/tasks', 'benchmark/verification', 'benchmark/harness'):
                shutil.copytree(ROOT / relative, root / relative, ignore=shutil.ignore_patterns('__pycache__'))
            path = root / 'benchmark/tasks/manifests/ariaxhan_oss-contrib-7.json'
            manifest = json.loads(path.read_text())
            manifest['start_commit'] = '0' * 40
            path.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(ValueError, 'reviewed recovery file changed'):
                eligibility.build(root)

    def test_review_drift_and_duplicate_coverage_are_rejected(self):
        eligibility = module('eligibility_mutation', 'benchmark/pool/eligibility.py')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / 'benchmark/tasks', root / 'benchmark/tasks', ignore=shutil.ignore_patterns('__pycache__'))
            shutil.copytree(ROOT / 'benchmark/verification', root / 'benchmark/verification')
            rule_path = root / 'benchmark/tasks/eligibility-rule-v1.json'
            rule = json.loads(rule_path.read_text())
            path = root / rule['classification_path']
            review = json.loads(path.read_text())
            review['candidates'][1] = copy.deepcopy(review['candidates'][0])
            path.write_text(json.dumps(review))
            with self.assertRaisesRegex(ValueError, 'frozen input changed'):
                eligibility.build(root)
            rule_path = root / 'benchmark/tasks/eligibility-rule-v1.json'
            rule = json.loads(rule_path.read_text())
            rule['classification_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            rule_path.write_text(json.dumps(rule))
            with self.assertRaisesRegex(ValueError, 'every original candidate exactly once'):
                eligibility.build(root)


if __name__ == '__main__':
    unittest.main()
