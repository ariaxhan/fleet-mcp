"""Local hook integration; synthetic payloads do not prove host event delivery."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'hooks/scripts/capture-interrupt.sh'


class InterruptTests(unittest.TestCase):
    def test_capture_and_recall_from_configured_command(self):
        binding = json.loads((ROOT / 'hooks/hooks.json').read_text())['hooks']['Interrupt'][0]
        self.assertEqual(binding['matcher'], 'user|session')
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, CLAUDE_PROJECT_DIR=directory, CLAUDE_PLUGIN_ROOT=str(ROOT))
            command = binding['hooks'][0]['command']
            for source in ('user', 'session'):
                result = subprocess.run(command, shell=True, env=env, input=json.dumps({
                    'hook_event_name': 'Interrupt', 'interrupt_source': source,
                    'session_id': 'session\n"unicode-☃'}), text=True, capture_output=True, timeout=1)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            records = [json.loads(line) for line in (Path(directory) / '_meta/interrupts.jsonl').read_text().splitlines()]
            self.assertEqual([r['interrupt_source'] for r in records], ['user', 'session'])
            replay = subprocess.check_output(['bash', str(SCRIPT), '--recall'], env=env, text=True)
            self.assertIn('Recent external interrupts (I0.13)', replay)
            self.assertIn('"interrupt_source":"session"', replay)
            startup = (ROOT / 'hooks/scripts/session-start.sh').read_text()
            self.assertIn('capture-interrupt.sh" --recall || true', startup)

    def test_invalid_payloads_and_missing_jq_are_silent(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, CLAUDE_PROJECT_DIR=directory)
            for payload in ('', 'broken', 'null', '[]', '{}', json.dumps({
                'hook_event_name': 'Interrupt', 'interrupt_source': 'system', 'session_id': 's'})):
                result = subprocess.run(['/bin/bash', str(SCRIPT)], input=payload, text=True,
                                        capture_output=True, env=env, timeout=1)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            env['PATH'] = directory
            result = subprocess.run(['/bin/bash', str(SCRIPT)], input='{}', text=True,
                                    capture_output=True, env=env, timeout=1)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            self.assertFalse((Path(directory) / '_meta').exists())

    def test_concurrent_capture_uses_payload_cwd(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ)
            env.pop('CLAUDE_PROJECT_DIR', None)
            def capture(index):
                subprocess.run(['/bin/bash', str(SCRIPT)], input=json.dumps({
                    'hook_event_name': 'Interrupt', 'interrupt_source': 'session',
                    'session_id': str(index), 'cwd': directory}), text=True, env=env, check=True, timeout=1)
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(capture, range(20)))
            records = [json.loads(line) for line in (Path(directory) / '_meta/interrupts.jsonl').read_text().splitlines()]
            self.assertEqual({r['session_id'] for r in records}, {str(i) for i in range(20)})


if __name__ == '__main__':
    unittest.main()
