"""Archive tests: python3 tests/archive.py. Uses a throwaway openssl key; no network."""
import json, subprocess, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts' / 'archive'))
import fleet_archive as fa


class T(unittest.TestCase):
    def setUp(self):
        self.t = Path(tempfile.mkdtemp())
        self.a = fa.Archive(self.t / 'a')
        self.a.add_destination('mirror', f'dir:{self.t / "m1"}')
        self.a.add_destination('second', f'dir:{self.t / "m2"}')
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', str(self.t / 'k.pem'),
                        '-out', str(self.t / 'c.pem'), '-subj', '/CN=drill', '-days', '2'], check=True, capture_output=True)

    def test_flow_and_drill(self):
        self.a.expect('R1', 'with', 'infrastructure-drill', ['raw-transcript', 'redacted-transcript', 'redaction-manifest', 'measurement'])
        self.assertEqual(len(self.a.reconcile()['incomplete_runs']), 1)  # missing run visible
        tr = self.t / 'tr.txt'; tr.write_text('hello token=abcdefgh12345678 ghp_' + 'a' * 30)
        self.a.capture_transcript(tr, 'R1', self.t / 'c.pem')
        m = self.t / 'm.json'; m.write_text('{"x":1}')
        self.a.capture(m, 'measurement', 'R1')
        self.assertEqual(self.a.reconcile(), {'expected': 1, 'retired': 0, 'incomplete_runs': [],
                                              'documented_gaps': [], 'orphan_runs': []})
        self.a.snapshot()
        self.a.upload(); self.assertEqual(self.a.upload(), [])  # idempotent resume
        self.assertEqual(self.a.verify(), [])
        self.assertTrue(self.a.prune_spool())
        red = [r for r in self.a.rows('index.jsonl') if r['kind'] == 'redacted-transcript'][0]
        body = (self.a.root / red['object']).read_text()
        self.assertNotIn('ghp_', body); self.assertIn('REDACTED', body)
        rc = fa.restore_drill(f'dir:{self.t / "m2"}', self.t / 'r', self.t / 'k.pem')
        self.assertEqual((rc['result'], rc['raw_transcripts_decrypted']), ('PASS', 1))

    def test_reconcile_dispositions(self):
        for run, arm in (('R1', 'without'), ('R2', 'with'), ('R3', 'with'), ('R4', 'with')):
            self.a.expect(run, arm, 'confirmatory', ['measurement', 'server-log'])
        m = self.t / 'm.json'; m.write_text('{}')
        for run in ('R1', 'R2', 'R3'): self.a.capture(m, 'measurement', run)
        r = self.a.reconcile({'inactive': [{'run_id': 'R4', 'status': 'retired'}]},
                             {'gaps': [{'run': 'R3', 'kinds': ['server-log']}]})
        self.assertEqual((r['retired'], r['incomplete_runs'], r['documented_gaps']),
                         (1, [{'run': 'R2', 'missing_kinds': ['server-log']}], [{'run': 'R3', 'kinds': ['server-log']}]))

    def test_feed_runs_idempotent(self):
        import feed_runs
        d = self.t / 'runs' / 'R9' / 'attempt-2'; d.mkdir(parents=True)
        (d / 'tool-events.jsonl').write_text('{}'); (d / 'final.diff').write_text('')
        feed_runs.main(['--root', str(self.a.root), str(self.t / 'runs')])
        self.assertTrue((self.a.root / 'inbox/R9/tool-log/a2__tool-events.jsonl').exists())
        self.assertTrue((self.a.root / 'inbox/R9/outcome-artifact/a2__final.diff').exists())
        r = fa.sweep(self.a, self.t / 'c.pem')
        self.assertEqual(r['ingested'], 2)
        feed_runs.main(['--root', str(self.a.root), str(self.t / 'runs')])
        self.assertEqual(fa.sweep(self.a, self.t / 'c.pem')['ingested'], 0)

    def test_feed_derives_tool_log_from_events(self):
        import feed_runs
        d = self.t / 'runs' / 'R7' / 'attempt-1'; d.mkdir(parents=True)
        ev = ['{"type":"thread.started"}', '{"type":"item.completed","item":{"type":"agent_message"}}',
              '{"type":"item.started","item":{"type":"command_execution"}}', '{"type":"item.completed","item":{"type":"mcp_tool_call"}}']
        (d / 'events.jsonl').write_text('\n'.join(ev) + '\n')
        feed_runs.main(['--root', str(self.a.root), str(self.t / 'runs')])
        got = (self.a.root / 'inbox/R7/tool-log/a1__tool-events.derived-from-events.jsonl').read_text().splitlines()
        self.assertEqual(got, ev[2:])

    def test_verify_cli_names_unreachable_destination(self):
        import io, contextlib
        from unittest import mock
        self.a.add_destination('muse', 'ssh:down:/x')
        m = self.t / 'm.json'; m.write_text('{}'); self.a.capture(m, 'measurement', 'R1'); self.a.upload('mirror'); self.a.upload('second')
        real = fa.remote_shas
        def fake(spec, shas):
            if spec.startswith('ssh:'): raise OSError('ssh down unreachable: refused')
            return real(spec, shas)
        out = io.StringIO()
        with mock.patch.object(fa, 'remote_shas', fake), contextlib.redirect_stdout(out):
            rc = fa.main(['--root', str(self.a.root), 'verify'])
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out.getvalue())['destinations_verified'], 2)

    def test_tamper_detected(self):
        f = self.t / 'f'; f.write_text('data'); self.a.capture(f, 'measurement', 'R9')
        self.a.upload()
        (self.t / 'm1/objects' / self.a.rows('index.jsonl')[0]['sha256']).write_text('bad!')
        self.assertTrue(self.a.verify())
        line = (self.a.root / 'index.jsonl').read_text().replace('R9', 'R8')
        (self.a.root / 'index.jsonl').write_text(line)
        with self.assertRaises(ValueError): self.a.rows('index.jsonl')

    def test_orphan_and_dup(self):
        f = self.t / 'f'; f.write_text('d'); self.a.capture(f, 'failure', 'GHOST')
        self.assertEqual(self.a.reconcile()['orphan_runs'], ['GHOST'])
        self.a.expect('R2', 'without', 'pilot', ['failure'])
        with self.assertRaises(ValueError): self.a.expect('R2', 'without', 'pilot', [])

    def test_sweep_resumes(self):
        d = self.a.root / 'inbox/R5/measurement'; d.mkdir(parents=True); (d / 'a.json').write_text('{}')
        t = self.a.root / 'inbox/R5/raw-transcript'; t.mkdir(parents=True); (t / 'x.txt').write_text('hi')
        r = fa.sweep(self.a, self.t / 'c.pem')
        self.assertEqual((r['ingested'], r['verify_errors']), (2, []))
        self.assertEqual(fa.sweep(self.a, self.t / 'c.pem')['ingested'], 0)
        self.assertTrue((self.a.root / 'inbox/.ingested/R5__measurement__a.json').exists())

    def test_idle_sweep_adds_no_snapshot(self):
        fa.sweep(self.a, self.t / 'c.pem')
        n = len(self.a.rows('index.jsonl'))
        fa.sweep(self.a, self.t / 'c.pem')
        self.assertEqual(len(self.a.rows('index.jsonl')), n)

    def test_ssh_batch_verify(self):
        good, bad = 'a' * 64, 'b' * 64
        real = fa.subprocess.run
        calls = []
        def fake(cmd, **kw):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, f'{good}  {good}\n{"c" * 64}  {bad}\n', '')
        fa.subprocess.run = fake
        try:
            self.assertEqual(fa.remote_shas('ssh:h:/p', [good, bad]), {good: True, bad: False})
            self.assertEqual(len(calls), 1)
            self.assertNotIn(good, ' '.join(calls[0]))   # names go over stdin, never argv (128 KiB arg limit)
            fa.subprocess.run = lambda cmd, **kw: subprocess.CompletedProcess(cmd, 255, '', 'refused')
            with self.assertRaises(OSError):
                fa.remote_shas('ssh:h:/p', [good])
        finally:
            fa.subprocess.run = real

    def test_unreachable_destination_is_named_wait(self):
        self.a.add_destination('down', 'ssh:down:/p')
        real_rs, real_put = fa.remote_shas, fa.put
        def rs(spec, shas):
            if spec.startswith('ssh:'): raise OSError('ssh down unreachable: refused')
            return real_rs(spec, shas)
        def put(spec, src, s):
            if spec.startswith('ssh:'): raise OSError('refused')
            return real_put(spec, src, s)
        fa.remote_shas, fa.put = rs, put
        try:
            r = fa.sweep(self.a, self.t / 'c.pem')
            self.assertEqual(r['verify_errors'], [])
            self.assertEqual([w['destination'] for w in r['waiting_on']], ['down'])
            self.assertEqual(fa.main(['--root', str(self.a.root), 'sweep', '--cert', str(self.t / 'c.pem')]), 0)
        finally:
            fa.remote_shas, fa.put = real_rs, real_put

if __name__ == '__main__': unittest.main()
