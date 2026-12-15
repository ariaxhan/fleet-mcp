import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'hooks/scripts/capture-interrupt.sh'


class Interrupt(unittest.TestCase):
    def test_capture_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, 'CLAUDE_PROJECT_DIR': tmp}
            binding = json.loads((ROOT / 'hooks/hooks.json').read_text())['hooks']['Interrupt'][0]
            self.assertEqual(binding['matcher'], 'user|session')
            command = binding['hooks'][0]['command'].replace('${CLAUDE_PLUGIN_ROOT}', str(ROOT))
            for source in ['user', 'session']:
                result = subprocess.run([command], input=json.dumps(dict(
                    session_id='turn-1', interrupt_source=source, hook_event_name='Interrupt')),
                    text=True, capture_output=True, env=env, check=True)
                self.assertEqual(result.stdout + result.stderr, '')
            log = Path(tmp) / '_meta/interrupts.jsonl'
            rows = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual([r['interrupt_source'] for r in rows], ['user', 'session'])
            self.assertEqual(rows[0]['session_id'], 'turn-1')
            for payload in ['', '{', 'null', '{}', '[]', json.dumps(dict(
                    session_id='x', interrupt_source='system', hook_event_name='Interrupt'))]:
                result = subprocess.run([command], input=payload, text=True,
                                        capture_output=True, env=env, check=True)
                self.assertEqual(result.stdout + result.stderr, '')
            self.assertEqual(len(log.read_text().splitlines()), 2)
            recalled = subprocess.run([str(SCRIPT), '--recall', tmp], text=True,
                                      capture_output=True, check=True)
            self.assertIn('I0.13', recalled.stdout)
            self.assertIn('session', recalled.stdout)
            self.assertIn('turn-1', recalled.stdout)
            # Exercise the real startup entry, isolating HOME/vault and disabling
            # network-capable startup probes rather than contacting upstream.
            bins = Path(tmp) / 'bin'
            bins.mkdir()
            for name in ['git', 'gh']:
                stub = bins / name
                stub.write_text('#!/bin/sh\nexit 1\n')
                stub.chmod(0o755)
            startup = subprocess.run(['bash', str(ROOT / 'hooks/scripts/session-start.sh')],
                input='', text=True, capture_output=True, timeout=20, cwd=tmp,
                env={**env, 'HOME': tmp, 'KERNEL_VAULTS': tmp,
                     'PATH': str(bins) + os.pathsep + os.environ['PATH']})
            self.assertIn('Recent external interrupts (I0.13)', startup.stdout)
            self.assertIn('turn-1', startup.stdout)


    def test_missing_jq(self):
        result = subprocess.run(['/bin/bash', str(SCRIPT)], input='{}', text=True,
                                capture_output=True, env={**os.environ, 'PATH': '/nonexistent'})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout + result.stderr, '')
