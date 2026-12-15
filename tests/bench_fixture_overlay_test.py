"""Fixture mounting checks only, never a benchmark arm or an actor invocation."""
import importlib.util
from pathlib import Path
import shutil
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('overlay_harness', ROOT / 'benchmark/harness/fleetbench.py')
HARNESS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HARNESS)


class FixtureOverlayTests(unittest.TestCase):
    def setUp(self):
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.root = Path(self.scratch.name)
        self.fixtures, self.tree = self.root / 'fixtures', self.root / 'tree'
        self.fixtures.mkdir()
        self.tree.mkdir()
        (self.fixtures / 'runner_sdk').mkdir()
        (self.fixtures / 'runner_sdk/__init__.py').write_text('PINNED = True\n')
        self.digest = HARNESS.tree_sha256(self.fixtures)

    def mount(self, paths, digest=None):
        return HARNESS.mount_fixture_overlays(self.fixtures, self.tree, paths, digest or self.digest)

    def test_mounts_identical_dependency_and_records_path(self):
        self.assertEqual(self.mount(['runner_sdk']), ['runner_sdk'])
        self.assertEqual((self.fixtures / 'runner_sdk/__init__.py').read_bytes(),
                         (self.tree / 'runner_sdk/__init__.py').read_bytes())

    def test_bad_paths_and_existing_targets_rejected(self):
        for paths in (['/runner_sdk'], ['../runner_sdk'], ['runner_sdk/../runner_sdk'],
                      ['runner_sdk/'], ['.'], ['runner_sdk', 'runner_sdk']):
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                self.mount(paths)
            self.assertFalse((self.tree / 'runner_sdk').exists())
        (self.tree / 'runner_sdk').mkdir()
        with self.assertRaises(ValueError):
            self.mount(['runner_sdk'])

    def test_fixture_and_destination_symlinks_rejected(self):
        (self.fixtures / 'runner_sdk/link.py').symlink_to(self.root / 'outside.py')
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.mount(['runner_sdk'])
        (self.fixtures / 'runner_sdk/link.py').unlink()
        (self.tree / 'runner_sdk').symlink_to(self.root / 'outside', target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.mount(['runner_sdk'])

    def test_unpinned_or_changed_fixture_rejected(self):
        with self.assertRaisesRegex(ValueError, 'pinned'):
            HARNESS.mount_fixture_overlays(self.fixtures, self.tree, ['runner_sdk'])
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            self.mount(['runner_sdk'], '0' * 64)


    def test_pinned_dependency_is_available_to_real_help_command(self):
        source = ROOT / 'benchmark/fixtures/epic-planner-docs/input'
        shutil.rmtree(self.fixtures)
        shutil.copytree(source, self.fixtures)
        shutil.copytree(source / 'runner', self.tree / 'runner')
        paths = HARNESS.mount_fixture_overlays(self.fixtures, self.tree, ['runner_sdk'],
                                              HARNESS.tree_sha256(self.fixtures))
        self.assertEqual(paths, ['runner_sdk'])
        home = self.root / 'home'
        home.mkdir()
        env = {'PATH': os.environ['PATH'], 'HOME': str(home), 'RUNNER_HOME': str(home),
               'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1'}
        result = subprocess.run(['python3.12', '-m', 'runner', 'epic', '--help'],
                                cwd=self.tree, env=env, text=True, capture_output=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('prompt,validate,publish', result.stdout)


if __name__ == '__main__':
    unittest.main()
