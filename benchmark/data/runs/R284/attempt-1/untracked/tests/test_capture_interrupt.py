import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'hooks/scripts/capture-interrupt.sh'


class CaptureInterruptTest(unittest.TestCase):
    def test_capture_and_resume(self):
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ, CLAUDE_PROJECT_DIR=temp)
            for source in ('user', 'session'):
                payload = dict(session_id='session\nquoted"', hook_event_name='Interrupt', source=source)
                result = subprocess.run(['bash', str(SCRIPT)], input=json.dumps(payload),
                                        text=True, capture_output=True, env=env)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            records = [json.loads(line) for line in Path(temp, '_meta/.runtime/interrupts.jsonl').read_text().splitlines()]
            self.assertEqual([r['interrupt_source'] for r in records], ['user', 'session'])
            self.assertEqual(records[0]['session_id'], 'session\nquoted"')
            # Execute the actual SessionStart reader block without unrelated startup side effects.
            startup = (ROOT / 'hooks/scripts/session-start.sh').read_text()
            block = startup.split('# BEGIN INTERRUPT RECALL\n')[1].split('# END INTERRUPT RECALL')[0]
            result = subprocess.run(['bash', '-c', block], env=dict(env, PROJECT_ROOT=temp),
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 0)
            self.assertIn('I0.13', result.stdout)
            self.assertIn('session', result.stdout)

    def test_invalid_inputs_are_silent(self):
        with tempfile.TemporaryDirectory() as temp:
            for payload in ('', '{', 'null', '[]', '{"hook_event_name":"Interrupt","source":"system"}',
                            '{"hook_event_name":"Stop","source":"user","session_id":"s"}'):
                result = subprocess.run(['bash', str(SCRIPT)], input=payload, text=True,
                                        capture_output=True, env=dict(os.environ, CLAUDE_PROJECT_DIR=temp))
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            self.assertFalse(Path(temp, '_meta/.runtime/interrupts.jsonl').exists())

    def test_legacy_field_payload_cwd_and_concurrent_appends(self):
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ)
            env.pop('CLAUDE_PROJECT_DIR', None)
            payload = json.dumps(dict(cwd=temp, session_id='legacy',
                                     hook_event_name='Interrupt', interrupt_source='session'))
            processes = [subprocess.Popen(['bash', str(SCRIPT)], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
                         for _ in range(12)]
            for process in processes:
                self.assertEqual(process.communicate(payload), ('', ''))
                self.assertEqual(process.returncode, 0)
            records = [json.loads(line) for line in Path(temp, '_meta/.runtime/interrupts.jsonl').read_text().splitlines()]
            self.assertEqual(len(records), 12)
            self.assertTrue(all(r['interrupt_source'] == 'session' for r in records))

    def test_missing_jq_and_unwritable_destination(self):
        with tempfile.TemporaryDirectory() as temp:
            payload = json.dumps(dict(session_id='s', source='user', hook_event_name='Interrupt'))
            result = subprocess.run(['/bin/bash', str(SCRIPT)], input=payload, text=True,
                                    capture_output=True, env=dict(os.environ, PATH=temp))
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            Path(temp, '_meta').write_text('a file prevents creating the directory')
            result = subprocess.run(['/bin/bash', str(SCRIPT)], input=payload, text=True,
                                    capture_output=True, env=dict(os.environ, CLAUDE_PROJECT_DIR=temp))
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))

    def test_manifest(self):
        group, = json.loads((ROOT / 'hooks/hooks.json').read_text())['hooks']['Interrupt']
        self.assertEqual(group['matcher'], 'user|session')
        self.assertTrue(group['hooks'][0]['command'].endswith('/capture-interrupt.sh'))


if __name__ == '__main__':
    unittest.main()
