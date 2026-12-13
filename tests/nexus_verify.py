#!/usr/bin/env python3
"""Tests for .nexus.py workspace surface verification (archive + production Worker)."""
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location('fleet_nexus', ROOT / '.nexus.py')
NEXUS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(NEXUS)

SOURCE_ONLY_RE = re.compile(
    r'(^|/)(docs|findings|_meta|evidence|tests?|\.github|\.claude|\.agents)/|'
    r'\.(md|txt)$|^(README|CHANGELOG|AGENTS|CLAUDE)\b'
)
COMMIT = 'a' * 40
SERVING = 'b' * 40


class FakeDeploymentPending(Exception):
    pass


def make_archive(root: Path, tool_bytes: bytes, dest_count: int = 2) -> None:
    (root / 'tool').mkdir(parents=True, exist_ok=True)
    (root / 'tool' / 'fleet_archive.py').write_bytes(tool_bytes)
    (root / 'index.jsonl').write_text('{"id":"A-1"}\n')
    (root / 'expected-runs.jsonl').write_text('{"run":"R001"}\n')
    (root / 'acknowledgements.jsonl').write_text('{"ok":true}\n')
    dests = [json.dumps({'name': f'dest-{i}', 'spec': f'dir:/tmp/d{i}'}) for i in range(dest_count)]
    (root / 'destinations.jsonl').write_text('\n'.join(dests) + '\n')


class NexusVerifyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.repo = self.base / 'repo'
        (self.repo / 'scripts' / 'archive').mkdir(parents=True)
        self.tool_bytes = b'#!/usr/bin/env python3\nprint("ok")\n'
        (self.repo / 'scripts' / 'archive' / 'fleet_archive.py').write_bytes(self.tool_bytes)
        self.archive = self.base / 'archive'
        make_archive(self.archive, self.tool_bytes)

    def tearDown(self):
        self.tmp.cleanup()

    def _call(self, files, *, live_url=f'https://github.com/ariaxhan/fleet-mcp/commit/{COMMIT}',
              fetch_version=None, is_ancestor=None, archive_root=None):
        return NEXUS.verify(
            {'repo': 'ariaxhan/fleet-mcp', 'ref': 'ariaxhan/fleet-mcp#32'},
            {'commit': COMMIT, 'live_url': live_url},
            self.repo,
            0,
            fetch_version=fetch_version or (lambda: {'environment': 'production', 'commit': SERVING}),
            is_ancestor=is_ancestor or (lambda p, old, new: True),
            archive_root=self.archive if archive_root is None else archive_root,
            landed_paths=lambda p, c, s: set(files),
            source_only_re=SOURCE_ONLY_RE,
            deployment_pending_cls=FakeDeploymentPending,
        )

    def test_docs_only_passes(self):
        self.assertIsNone(self._call(['docs/note.md', 'tests/archive.py']))

    def test_archive_change_passes_when_installed_matches_and_live(self):
        self.assertIsNone(self._call(['scripts/archive/fleet_archive.py', 'benchmark/data/index.jsonl']))

    def test_archive_change_raises_pending_when_installed_sha_differs(self):
        (self.archive / 'tool' / 'fleet_archive.py').write_bytes(b'stale\n')
        with self.assertRaises(FakeDeploymentPending) as ctx:
            self._call(['scripts/archive/fleet_archive.py'])
        self.assertIn('SHA-256', str(ctx.exception))

    def test_archive_change_raises_pending_when_fewer_than_two_destinations(self):
        make_archive(self.archive, self.tool_bytes, dest_count=1)
        with self.assertRaises(FakeDeploymentPending) as ctx:
            self._call(['benchmark/data/index.jsonl'])
        self.assertIn('fewer than 2 destinations', str(ctx.exception))

    def test_worker_change_passes_when_production_serves_descendant(self):
        self.assertIsNone(self._call(['src/index.ts']))

    def test_worker_change_raises_pending_when_production_lags(self):
        with self.assertRaises(FakeDeploymentPending) as ctx:
            self._call(['src/index.ts'], is_ancestor=lambda p, old, new: False)
        self.assertIn('does not include', str(ctx.exception))

    def test_worker_change_raises_pending_on_non_production_env(self):
        with self.assertRaises(FakeDeploymentPending):
            self._call(['src/index.ts'], fetch_version=lambda: {'environment': 'staging', 'commit': SERVING})

    def test_combined_archive_and_package_json_requires_both(self):
        self.assertIsNone(self._call(['scripts/archive/fleet_archive.py', 'package.json']))
        with self.assertRaises(FakeDeploymentPending):
            self._call(['scripts/archive/fleet_archive.py', 'package.json'],
                       is_ancestor=lambda p, old, new: False)
        (self.archive / 'tool' / 'fleet_archive.py').write_bytes(b'stale\n')
        with self.assertRaises(FakeDeploymentPending):
            self._call(['scripts/archive/fleet_archive.py', 'package.json'])

    def test_unknown_product_paths_delegate_to_default_verify(self):
        self.assertIs(self._call(['benchmark/harness/capture.py']), NotImplemented)

    def test_non_github_non_probe_url_delegates_to_default_verify(self):
        self.assertIs(self._call(['src/index.ts'], live_url='https://example.com/page'), NotImplemented)

    def test_workspace_meta_only_passes(self):
        self.assertIsNone(self._call(['.nexus.py', 'tests/nexus_verify.py']))


if __name__ == '__main__':
    unittest.main()
