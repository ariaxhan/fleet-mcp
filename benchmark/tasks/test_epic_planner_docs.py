"""Regression checks for exact command validation without invoking effect commands."""
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('epic_docs_verifier', ROOT / 'benchmark/tasks/verifiers/epic_planner_docs.py')
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


class EpicPlannerCommandTests(unittest.TestCase):
    def test_documented_parser_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'task'
            shutil.copytree(ROOT / 'benchmark/fixtures/epic-planner-docs/input', root)
            (root / 'docs').mkdir(exist_ok=True)  # git does not track the fixture's empty docs dir
            guide = root / 'docs/epic-planner.md'
            for invocation, valid in [
                ('prompt ariaxhan/nexus-office#1505 > /tmp/prompt.txt', True),
                ('validate /tmp/PLAN.json', True),
                ('publish /tmp/PLAN.json', True),
                ('publish /tmp/PLAN.json --definitely-invalid', False),
                ('publish /tmp/PLAN.json > /tmp/output --definitely-invalid', False),
                ('validate', False),
                ('prompt ariaxhan/nexus-office#1505 extra', False),
                ('publish /tmp/PLAN.json --resume', False),
                ('notacommand value', False),
            ]:
                with self.subTest(invocation=invocation):
                    guide.write_text('```sh\npython3.12 -m runner epic ' + invocation + '\n```\n')
                    failures = VERIFIER.check(root)
                    invalid = any('invalid documented epic invocation' in failure for failure in failures)
                    self.assertEqual(invalid, not valid, failures)


    def test_actor_cannot_redefine_parser_or_pinned_sdk(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'task'
            shutil.copytree(ROOT / 'benchmark/fixtures/epic-planner-docs/input', root)
            (root / 'docs').mkdir(exist_ok=True)  # git does not track the fixture's empty docs dir
            (root / 'docs/epic-planner.md').write_text('Guide candidate')
            for relative in ('runner/epic.py', 'runner_sdk/__init__.py'):
                with self.subTest(relative=relative):
                    path = root / relative
                    original = path.read_bytes()
                    path.write_bytes(original + b'\n# actor mutation\n')
                    self.assertTrue(any('immutable source changed' in error for error in VERIFIER.check(root)))
                    path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
