"""Interrupt capture and the SessionStart reader, using isolated local storage."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'hooks/scripts/capture-interrupt.sh'


class InterruptCapture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.env = {**os.environ, 'CLAUDE_PROJECT_DIR': str(self.project)}
        self.log = self.project / '_meta/logs/interrupts.jsonl'

    def call(self, data, env=None):
        config = json.loads((ROOT / 'hooks/hooks.json').read_text())
        binding = config['hooks']['Interrupt'][0]
        self.assertEqual(binding['matcher'], 'user|session')
        command = binding['hooks'][0]['command'].replace('${CLAUDE_PLUGIN_ROOT}', str(ROOT))
        result = subprocess.run([command], input=data, text=True, capture_output=True,
                                env=env or self.env, timeout=2)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))

    def payload(self, **extra):
        return json.dumps(dict(session_id='session-123', hook_event_name='Interrupt',
                               source='user', cwd=str(self.project), **extra))

    def test_capture_and_resume(self):
        self.call(self.payload())
        record = json.loads(self.log.read_text())
        self.assertEqual(record['session_id'], 'session-123')
        self.assertEqual(record['interrupt_source'], 'user')
        self.assertEqual(record['hook_event_name'], 'Interrupt')
        self.assertRegex(record['timestamp'], r'^\d{4}-\d\d-\d\dT')
        result = subprocess.run([str(SCRIPT), '--recall', str(self.project)],
                                capture_output=True, text=True, timeout=2)
        self.assertIn('session-123', result.stdout)
        self.assertIn('I0.13', result.stdout)
        startup = (ROOT / 'hooks/scripts/session-start.sh').read_text()
        self.assertIn('capture-interrupt.sh" --recall "$PROJECT_ROOT"', startup)

    def test_actual_session_start_surfaces_capture(self):
        self.call(self.payload())
        # Stop after the production startup prefix, before unrelated git/network work.
        import shutil
        scripts = self.project / 'scripts'
        scripts.mkdir()
        for name in ('session-start.sh', 'capture-interrupt.sh'):
            shutil.copy2(ROOT / 'hooks/scripts' / name, scripts / name)
        (scripts / 'common.sh').write_text("""
_kernel_hook_start() { :; }
detect_vaults() { printf '%s' "$CLAUDE_PROJECT_DIR"; }
get_agentdb() { printf /unused; }
get_project_root() { printf '%s' "$CLAUDE_PROJECT_DIR"; }
kernel_vaults_continuity_active() { exit 0; }
""")
        result = subprocess.run([str(scripts / 'session-start.sh')],
                                env=self.env, input='{}', text=True,
                                capture_output=True, timeout=2)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('External turn stops (I0.13)', result.stdout)
        self.assertIn('session-123', result.stdout)

    def test_legacy_source_and_payload_directory(self):
        data = json.loads(self.payload())
        data.pop('source')
        data['interrupt_source'] = 'session'
        self.call(json.dumps(data), {k: v for k, v in self.env.items() if k != 'CLAUDE_PROJECT_DIR'})
        self.assertEqual(json.loads(self.log.read_text())['interrupt_source'], 'session')

    def test_invalid_inputs_skip(self):
        for data in ('', '{', 'null', '[]', '{}', self.payload().replace('"user"', '"system"'),
                     self.payload().replace('"Interrupt"', '"Stop"'),
                     self.payload().replace('"session-123"', 'null')):
            with self.subTest(data=data):
                self.call(data)
                self.assertFalse(self.log.exists())

    def test_missing_jq_and_unwritable_directory(self):
        self.call(self.payload(), {**self.env, 'PATH': str(self.project)})
        self.assertFalse(self.log.exists())
        (self.project / '_meta').write_text('not a directory')
        self.call(self.payload())

    def test_concurrent_append_and_bounded_recall(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(self.call, [self.payload()] * 12))
        records = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual(len(records), 12)
        result = subprocess.run([str(SCRIPT), '--recall', str(self.project)],
                                capture_output=True, text=True, timeout=2)
        self.assertEqual(result.stdout.count('session-123'), 5)


if __name__ == '__main__':
    unittest.main()
