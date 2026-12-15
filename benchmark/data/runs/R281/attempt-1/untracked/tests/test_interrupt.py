"""Exercise capture and the real session-start consumer in an isolated project."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / 'hooks/scripts/capture-interrupt.sh'


class InterruptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)
        self.env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project),
                        KERNEL_VAULTS=str(self.project), HOME=str(self.project),
                        KERNEL_CACHE_DIR=str(self.project / 'cache'))
        self.log = self.project / '_meta/interrupts/events.jsonl'

    def capture(self, **changes):
        data = dict(session_id='session-1', source='user',
                    hook_event_name='Interrupt', cwd=str(self.project))
        data.update(changes)
        return self.run_capture(json.dumps(data))

    def run_capture(self, payload, env=None):
        result = subprocess.run(['/bin/bash', str(CAPTURE)], input=payload,
                                text=True, capture_output=True, env=env or self.env,
                                timeout=2)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
        return result

    def test_sources_and_legacy_field(self):
        self.capture()
        self.capture(source='session', session_id='other')
        self.capture(source=None, interrupt_source='session')
        rows = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual([r['interrupt_source'] for r in rows], ['user', 'session', 'session'])
        self.assertTrue(all(r['ts'].endswith('Z') for r in rows))

    def test_invalid_and_system_inputs_are_silent(self):
        for payload in ['', '{', 'null', '[]', '{}']:
            self.run_capture(payload)
        for changes in [dict(source='system'), dict(source='bogus'), dict(session_id=None),
                        dict(session_id=''), dict(cwd=None), dict(hook_event_name='Stop')]:
            self.capture(**changes)
        self.assertFalse(self.log.exists())

    def test_missing_jq_is_silent(self):
        empty = self.project / 'empty-bin'
        empty.mkdir()
        self.run_capture('{}', dict(self.env, PATH=str(empty)))
        self.assertFalse(self.log.exists())

    def test_write_failure_is_silent(self):
        (self.project / '_meta').write_text('not a directory')
        self.capture()

    def test_concurrent_records_and_escaped_session_id(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(lambda n: self.capture(session_id=f'{n}\n"quoted"'), range(20)))
        rows = [json.loads(line) for line in self.log.read_text().splitlines()]
        self.assertEqual(len(rows), 20)
        self.assertEqual(len({r['session_id'] for r in rows}), 20)

    def test_nested_cwd_finds_project_without_git_command(self):
        (self.project / '.git').mkdir()
        nested = self.project / 'src'
        nested.mkdir()
        env = dict(self.env)
        del env['CLAUDE_PROJECT_DIR']
        self.run_capture(json.dumps(dict(session_id='nested', source='user',
                         hook_event_name='Interrupt', cwd=str(nested))), env)
        self.assertEqual(json.loads(self.log.read_text())['session_id'], 'nested')

    def test_registered_command_and_real_session_start_surface(self):
        config = json.loads((ROOT / 'hooks/hooks.json').read_text())
        binding = config['hooks']['Interrupt'][0]
        self.assertEqual(binding['matcher'], '^(user|session)$')
        command = binding['hooks'][0]['command'].replace('${CLAUDE_PLUGIN_ROOT}', str(ROOT))
        subprocess.run([command], input=json.dumps(dict(session_id='resume-me', source='session',
                       cwd=str(self.project), hook_event_name='Interrupt')), text=True,
                       env=self.env, check=True, timeout=2)
        # No remotes or AgentDB: run the shipped SessionStart, not an extracted snippet.
        subprocess.run(['git', 'init', '-q', str(self.project)], check=True)
        result = subprocess.run([str(ROOT / 'hooks/scripts/session-start.sh')], input='{}',
                                text=True, capture_output=True, cwd=self.project,
                                env=self.env, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Recent external interrupts (I0.13', result.stdout)
        self.assertIn('resume-me', result.stdout)
        self.assertIn('"interrupt_source":"session"', result.stdout)


if __name__ == '__main__':
    unittest.main()
