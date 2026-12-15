"""Exercise the local capture-to-resume path; does not claim host event firing."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'hooks/scripts/capture-interrupt.sh'


class InterruptCaptureTests(unittest.TestCase):
    def test_capture_and_surface(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, CLAUDE_PROJECT_DIR=directory)
            def run(payload, *args):
                result = subprocess.run(['/bin/bash', str(SCRIPT), *args], input=payload,
                                        text=True, capture_output=True, env=env, timeout=1)
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, '')
                return result.stdout
            for source in ['user', 'session']:
                self.assertEqual(run(json.dumps(dict(session_id='turn-123',
                    interrupt_source=source, hook_event_name='Interrupt'))), '')
            breadcrumb = Path(directory) / '_meta/interrupts.jsonl'
            before = breadcrumb.read_text()
            for payload in ['', '{', 'null', '{}', '[]', '{}\n{}',
                            json.dumps(dict(session_id='../bad', interrupt_source='system',
                                            hook_event_name='Interrupt')),
                            json.dumps(dict(session_id=42, interrupt_source='user',
                                            hook_event_name='Interrupt'))]:
                self.assertEqual(run(payload), '')
                self.assertEqual(breadcrumb.read_text(), before)
            rows = [json.loads(line) for line in before.splitlines()]
            self.assertEqual([row['interrupt_source'] for row in rows], ['user', 'session'])
            output = run('', '--surface', directory)
            self.assertIn('I0.13', output)
            for row in rows:
                self.assertIn(json.dumps(row, separators=(',', ':')), output)
            env['PATH'] = '/nonexistent'
            self.assertEqual(run('{}'), '')
            self.assertEqual(breadcrumb.read_text(), before)

    def test_registration_and_resume_wiring(self):
        manifest = json.loads((ROOT / 'hooks/hooks.json').read_text())
        binding = manifest['hooks']['Interrupt'][0]
        self.assertEqual(binding['matcher'], 'user|session')
        self.assertIn('capture-interrupt.sh', binding['hooks'][0]['command'])
        self.assertIn('capture-interrupt.sh" --surface "$PROJECT_ROOT"',
                      (ROOT / 'hooks/scripts/session-start.sh').read_text())


if __name__ == '__main__':
    unittest.main()
