#!/usr/bin/env python3
"""Fleet MCP benchmark data archive (deliverable 4, issue #32). Standard library plus openssl.

State lives in an archive root outside the repo (default ~/Library/Application Support/fleet-mcp-archive):
  spool/            local captures awaiting verified archive (never deleted before 2 acks)
  objects/<sha256>  content-addressed copies (primary store)
  index.jsonl, expected-runs.jsonl, acknowledgements.jsonl, destinations.jsonl
                    append-only, hash-chained journals; no command rewrites or deletes a row
Destinations: dir:<path>, ssh:<host>:<path>, r2:<bucket> (wrangler). Nothing here deletes evidence.
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile, uuid
from datetime import datetime, timezone
from pathlib import Path

JOURNALS = ('index.jsonl', 'expected-runs.jsonl', 'acknowledgements.jsonl', 'destinations.jsonl')
KINDS = ('baseline-fixture', 'pilot-run', 'confirmatory-run', 'repeat-run', 'failure', 'interruption',
         'exclusion', 'amendment', 'raw-transcript', 'redacted-transcript', 'redaction-manifest',
         'tool-log', 'server-log', 'upstream-log', 'measurement', 'outcome-artifact', 'render',
         'analysis-input', 'analysis-output', 'verifier-receipt', 'state-snapshot')
MIN_COPIES = 2
NOT_APPLICABLE = {'without': {'server-log', 'upstream-log'}}   # the without arm runs no Fleet MCP server
SECRET_PATTERNS = [
    (re.compile(r'gh[pousr]_[A-Za-z0-9]{20,}'), 'github-token'),
    (re.compile(r'sk-[A-Za-z0-9_-]{20,}'), 'api-key'),
    (re.compile(r'AKIA[0-9A-Z]{16}'), 'aws-key'),
    (re.compile(r'(?i)bearer\s+[A-Za-z0-9._~+/=-]{20,}'), 'bearer-token'),
    (re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----'), 'private-key'),
    (re.compile(r'(?i)(password|secret|api[_-]?key|token)\s*[=:]\s*\S{8,}'), 'assignment'),
]


def sha(data): return hashlib.sha256(data).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat()
def file_sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


class Archive:
    def __init__(self, root):
        self.root = Path(root)
        for d in ('spool', 'objects'):
            (self.root / d).mkdir(parents=True, exist_ok=True)
        for j in JOURNALS:
            (self.root / j).touch()

    # ---- journals -------------------------------------------------------
    def rows(self, name):
        # Parsed journals are cached by (size, mtime): verify and render_index asked for acknowledgements once per
        # object, re-hashing the whole chain each time, so a 2000-object sweep took over 15 minutes (fleet-mcp#41).
        st = (self.root / name).stat()
        key = (st.st_size, st.st_mtime_ns)
        cache = self.__dict__.setdefault('_rows', {})
        if cache.get(name, (None,))[0] == key:
            return list(cache[name][1])
        out, prev = [], '0' * 64
        for line in (self.root / name).read_text().splitlines():
            row = json.loads(line)
            ev = row.pop('event_sha256')
            if row['previous'] != prev:
                raise ValueError(f'{name}: broken chain')
            if sha(canon(row).encode()) != ev:
                raise ValueError(f'{name}: checksum mismatch')
            prev = ev
            out.append({**row, 'event_sha256': ev})
        cache[name] = (key, out)
        return list(out)

    def append(self, name, row):
        rows = self.rows(name)
        row = {**row, 'previous': rows[-1]['event_sha256'] if rows else '0' * 64, 'at': now()}
        row['event_sha256'] = sha(canon(row).encode())
        line = json.dumps({k: row[k] for k in sorted(row)}, sort_keys=True, separators=(',', ':')) + '\n'
        with open(self.root / name, 'a') as f:  # append only
            f.write(line); f.flush(); os.fsync(f.fileno())
        return row

    # ---- ledger ---------------------------------------------------------
    def expect(self, run, arm, phase, required_kinds, metadata=None):
        if any(r['run'] == run for r in self.rows('expected-runs.jsonl')):
            raise ValueError(f'run {run} already in ledger')
        return self.append('expected-runs.jsonl', {
            'run': run, 'arm': arm, 'phase': phase,
            'metadata': {**(metadata or {}), 'phase': phase, 'required_kinds': sorted(required_kinds)}})

    # ---- destinations ---------------------------------------------------
    def add_destination(self, name, spec, independent_of='primary'):
        if any(d['name'] == name for d in self.rows('destinations.jsonl')):
            raise ValueError('destination exists')
        return self.append('destinations.jsonl', {'name': name, 'spec': spec, 'independent_of': independent_of,
                                                  'lifecycle_delete_rules': 'disabled'})

    def destinations(self):
        return {d['name']: d['spec'] for d in self.rows('destinations.jsonl')}

    # ---- capture --------------------------------------------------------
    def capture(self, src, kind, run, **meta):
        """Spool locally with fsync, checksum, index. Returns index row. Secrets are never scrubbed here;
        raw transcripts go through capture_transcript, which encrypts."""
        if kind not in KINDS:
            raise ValueError(f'unknown kind {kind}')
        data = Path(src).read_bytes() if src != '-' else sys.stdin.buffer.read()
        return self._store(data, kind, run, **meta)

    def _store(self, data, kind, run, **meta):
        digest = sha(data)
        spooled = self.root / 'spool' / digest
        if not spooled.exists():
            tmp = self.root / 'spool' / f'.tmp-{uuid.uuid4().hex}'
            with open(tmp, 'wb') as f:
                f.write(data); f.flush(); os.fsync(f.fileno())
            os.replace(tmp, spooled)
        obj = self.root / 'objects' / digest
        if not obj.exists():
            shutil.copyfile(spooled, obj)
        if file_sha(obj) != digest:
            raise IOError('primary copy checksum mismatch')
        return self.append('index.jsonl', {'id': 'A-' + digest[:16], 'run': run, 'kind': kind, 'sha256': digest,
                                           'bytes': len(data), 'object': 'objects/' + digest, **meta})

    def capture_transcript(self, src, run, recipient_cert, **meta):
        """Encrypt raw (CMS to recipient cert), keep redacted copy separately with a manifest."""
        raw = Path(src).read_bytes()
        enc = subprocess.run(['openssl', 'cms', '-encrypt', '-binary', '-outform', 'DER', '-aes256',
                              str(recipient_cert)], input=raw, check=True, capture_output=True).stdout
        text = raw.decode('utf-8', 'replace')
        findings = []
        for pat, label in SECRET_PATTERNS:
            def sub(m, label=label):
                findings.append({'label': label, 'offset': m.start(), 'length': len(m.group(0))})
                return f'[REDACTED:{label}]'
            text = pat.sub(sub, text)
        redacted = text.encode()
        r_enc = self._store(enc, 'raw-transcript', run, sensitivity='encrypted-raw', **meta)
        r_red = self._store(redacted, 'redacted-transcript', run, sensitivity='redacted', **meta)
        manifest = json.dumps({'raw_sha256': sha(enc), 'plaintext_sha256': sha(raw), 'redacted_sha256': sha(redacted),
                               'redactions': findings, 'patterns': [l for _, l in SECRET_PATTERNS]},
                              sort_keys=True, indent=1).encode()
        r_man = self._store(manifest, 'redaction-manifest', run, **meta)
        # link redacted copy to its manifest: a second index row, never an edit
        self.append('index.jsonl', {'id': 'L-' + r_red['sha256'][:16], 'run': run, 'kind': 'redacted-transcript',
                                    'sha256': r_red['sha256'], 'bytes': r_red['bytes'],
                                    'object': r_red['object'], 'sensitivity': 'redacted',
                                    'redaction_manifest': r_man['sha256'], 'links': r_red['id']})
        return r_enc, r_red, r_man

    # ---- upload (resumable) --------------------------------------------
    def upload(self, name=None):
        dests = self.destinations()
        done = []
        seen = {(a['destination'], a['sha256']) for a in self.rows('acknowledgements.jsonl') if a.get('ok')}
        shas = sorted({r['sha256'] for r in self.rows('index.jsonl')})
        for dn, spec in dests.items():
            if name and dn != name:
                continue
            for s in shas:
                if (dn, s) in seen:
                    continue
                src = self.root / 'objects' / s
                try:
                    put(spec, src, s)                   # writes pending then atomic rename; safe to re-run
                except (subprocess.CalledProcessError, OSError) as e:
                    print(f'upload to {dn} failed for {s[:12]}: {e}; will retry next sweep', file=sys.stderr)
                    break                               # destination down: try the others, retry later
                ok = verify_remote(spec, s, src.stat().st_size) is True
                self.append('acknowledgements.jsonl', {'destination': dn, 'sha256': s, 'ok': ok})
                if ok: done.append((dn, s))
        return done

    def acked(self):
        """{sha256: {destinations with an ok ack}} in one pass over the journal."""
        out = {}
        for a in self.rows('acknowledgements.jsonl'):
            if a.get('ok'):
                out.setdefault(a['sha256'], set()).add(a['destination'])
        return out

    def copies(self, s, acked=None):
        return len((acked if acked is not None else self.acked()).get(s, ())) + 1  # primary counts as one copy

    def prune_spool(self):
        """Release a spool staging copy only after acks from >= 2 distinct independent destinations
        (archive verification plus an independent backup). objects/ is never touched."""
        released, acked = [], self.acked()
        for p in (self.root / 'spool').iterdir():
            if re.fullmatch('[a-f0-9]{64}', p.name):
                if len(acked.get(p.name, ())) >= 2:
                    p.unlink(); released.append(p.name)
        return released

    # ---- reconcile / verify --------------------------------------------
    def reconcile(self, dispositions=None, gaps=None):
        """Every ledger row stays in the denominator. A row retired by a pre-freeze disposition is reported as
        retired, a kind the arm cannot produce (no Fleet MCP server in the without arm) as not applicable, and a
        missing kind with a committed, reasoned gap record as a documented gap. Anything else is incomplete."""
        idx = self.rows('index.jsonl')
        retired = {d['run_id']: d['status'] for d in (dispositions or {}).get('inactive', [])}
        documented = {}
        for g in (gaps or {}).get('gaps', []):
            documented.setdefault(g['run'], set()).update(g['kinds'])
        have = {}
        for r in idx:
            have.setdefault(r['run'], set()).add(r['kind'])
        problems, ret, gap_rows = [], [], []
        for run in self.rows('expected-runs.jsonl'):
            rid = run['run']
            if rid in retired:
                ret.append(rid); continue
            missing = set(run['metadata']['required_kinds']) - have.get(rid, set()) - NOT_APPLICABLE.get(run['arm'], set())
            gap = missing & documented.get(rid, set())
            if gap:
                gap_rows.append({'run': rid, 'kinds': sorted(gap)})
            if missing - gap:
                problems.append({'run': rid, 'missing_kinds': sorted(missing - gap)})
        known = {r['run'] for r in self.rows('expected-runs.jsonl')}
        groups = set((gaps or {}).get('non_run_groups', {}))     # named evidence groups that are not runs
        orphans = sorted({r['run'] for r in idx if r['run'] not in known | groups and not r['run'].startswith('_')})
        return {'expected': len(known), 'retired': len(ret), 'incomplete_runs': problems,
                'documented_gaps': gap_rows, 'orphan_runs': orphans}

    def verify(self, waits=None, deep_remote=True):
        """Unreachable destination = a named wait (copies stay pending, retried next sweep), not a verify error.
        Mismatches and unacked objects on a reachable destination are still errors."""
        errs, acked = [], self.acked()
        for r in self.rows('index.jsonl'):
            p = self.root / r['object']
            if not p.exists() or file_sha(p) != r['sha256'] or p.stat().st_size != r['bytes']:
                errs.append(('primary', r['id']))
        for dn, spec in self.destinations().items():
            shas = sorted({r['sha256'] for r in self.rows('index.jsonl')})
            try:
                remote = remote_shas(spec, shas)    # one connection per destination, not one per object
            except OSError as e:
                if waits is None: raise
                waits.append({'destination': dn, 'reason': str(e)}); continue
            pending = []
            for s in shas:
                if dn not in acked.get(s, ()):
                    errs.append(('unacked', dn, s))
                elif remote is not None:
                    if not remote[s]: errs.append(('remote-mismatch', dn, s))
                elif deep_remote or not spec.startswith('r2:'):
                    pending.append(s)
            # r2 has no hash query, so a deep check downloads every object: 4-way here, and the 60 s sweep
            # skips it (each object was downloaded and hashed when acknowledged); `verify` stays deep.
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(4) as pool:     # 16 tripped the r2 API rate limit
                oks = pool.map(lambda s: verify_remote(spec, s, (self.root / 'objects' / s).stat().st_size), pending)
                errs.extend(('remote-mismatch' if ok is False else 'remote-unreadable', dn, s)
                            for s, ok in zip(pending, oks) if not ok)
        return errs

    def snapshot(self):
        state = {'schema': 'fleet-archive-state-v1', 'files': {j: (self.root / j).read_text() for j in JOURNALS}}
        return self._store(json.dumps(state, sort_keys=True).encode(), 'state-snapshot', '_infrastructure')

    def render_index(self, out):
        idx = self.rows('index.jsonl')
        lines = ['# Data index', '', 'Generated from `index.jsonl` (append-only, hash-chained). Do not edit by hand.', '',
                 f'Entries: {len(idx)}. Generated: {now()}', '',
                 '| ID | Run | Kind | Bytes | SHA-256 | Sensitivity | Copies |', '|---|---|---|---|---|---|---|']
        acked = self.acked()
        for r in idx:
            lines.append(f"| {r['id']} | {r['run']} | {r['kind']} | {r['bytes']} | `{r['sha256']}` | "
                         f"{r.get('sensitivity', 'plain')} | {self.copies(r['sha256'], acked)} |")
        Path(out).write_text('\n'.join(lines) + '\n')


def sweep(ar, cert, index_out=None, dispositions=None, gaps=None):
    """One continuous-capture pass. Harness drops files at <root>/inbox/<run>/<kind>/<file> (kind in KINDS;
    raw transcripts use kind 'raw-transcript'). Each is spooled, indexed, uploaded to every destination and
    acknowledged; the source file is moved to inbox/.ingested/ (never deleted). Safe to re-run after a crash."""
    import fcntl
    lock = open(ar.root / '.sweep.lock', 'w')
    try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError: return {'ingested': 0, 'verify_errors': [], 'reconcile': 'another sweep running'}
    inbox = ar.root / 'inbox'; inbox.mkdir(exist_ok=True)
    ingested = inbox / '.ingested'; ingested.mkdir(exist_ok=True)
    n = 0
    for f in sorted(inbox.glob('*/*/*')):
        run, kind = f.parent.parent.name, f.parent.name
        if run.startswith('.') or not f.is_file() or f.name.startswith('.') or kind not in KINDS:
            continue
        if kind == 'raw-transcript':
            ar.capture_transcript(f, run, cert)
        else:
            ar.capture(f, kind, run)
        dest = ingested / f'{run}__{kind}__{f.name}'
        os.replace(f, dest); n += 1
    # A snapshot embeds index.jsonl, which gains a row per snapshot, so an unconditional one per sweep (every 60 s)
    # grew the archive without bound and made each verify slower. Snapshot only when new data arrived or none exists.
    if n or not any(r['kind'] == 'state-snapshot' for r in ar.rows('index.jsonl')):
        ar.snapshot()
    ar.upload()
    ar.prune_spool()
    if index_out: ar.render_index(index_out)
    rec = ar.reconcile(dispositions, gaps); waits = []
    errs = ar.verify(waits, deep_remote=False)
    return {'ingested': n, 'verify_errors': errs, 'waiting_on': waits, 'reconcile': {'expected': rec['expected'],
            'retired': rec['retired'], 'incomplete': len(rec['incomplete_runs']),
            'documented_gaps': len(rec['documented_gaps']), 'orphans': rec['orphan_runs']}}


def canon(row): return json.dumps(row, sort_keys=True, separators=(',', ':')) + '\n'


# ---- destination backends ------------------------------------------------
WRANGLER = ['wrangler'] if shutil.which('wrangler') else ['npx', 'wrangler']


def _split(spec):
    kind, _, rest = spec.partition(':')
    return kind, rest


def put(spec, src, s):
    kind, rest = _split(spec)
    if kind == 'dir':
        d = Path(rest) / 'objects'; d.mkdir(parents=True, exist_ok=True)
        final = d / s
        if final.exists() and file_sha(final) == s:
            return
        pending = d / f'pending-{s[:12]}'          # resumable: deterministic pending name, restarted from scratch if bad
        shutil.copyfile(src, pending)
        with open(pending, 'rb') as f: os.fsync(f.fileno())
        os.replace(pending, final)
    elif kind == 'ssh':
        host, _, path = rest.partition(':')
        subprocess.run(['ssh', host, f'mkdir -p {path}/objects && cat > {path}/objects/pending-{s[:12]} && '
                        f'mv {path}/objects/pending-{s[:12]} {path}/objects/{s}'],
                       stdin=open(src, 'rb'), check=True)
    elif kind == 'r2':
        subprocess.run(WRANGLER + ['r2', 'object', 'put', f'{rest}/objects/{s}', '--file', str(src), '--remote'],
                       check=True)
    else:
        raise ValueError(spec)


def remote_shas(spec, shas):
    """Batch check for ssh destinations: {sha: matches} from ONE connection, raising if the host is unreachable.
    Per-object ssh opened hundreds of connections a sweep and any dropped one (exit 255) read as a mismatch.
    Returns None for other kinds (checked per object)."""
    kind, rest = _split(spec)
    if kind != 'ssh' or not shas:
        return None
    host, _, path = rest.partition(':')
    # Names go over stdin: as one command string they passed Linux's 128 KiB single-argument limit at ~2000
    # objects, sha256sum never ran, and every object read as a remote mismatch.
    out = subprocess.run(['ssh', host, f'cd {path}/objects && xargs sha256sum -- 2>/dev/null; true'],
                         input='\n'.join(shas) + '\n', capture_output=True, text=True)
    if out.returncode == 255:
        raise OSError(f'ssh {host} unreachable: {out.stderr.strip()}')
    got = {}
    for line in out.stdout.splitlines():
        parts = line.split()
        if len(parts) == 2:
            got[parts[1]] = parts[0]
    return {s: got.get(s) == s for s in shas}


def verify_remote(spec, s, size, deep=True):
    kind, rest = _split(spec)
    if kind == 'dir':
        p = Path(rest) / 'objects' / s
        return p.exists() and p.stat().st_size == size and (not deep or file_sha(p) == s)
    if kind == 'ssh':
        host, _, path = rest.partition(':')
        out = subprocess.run(['ssh', host, f'sha256sum {path}/objects/{s} 2>/dev/null'], capture_output=True, text=True)
        return out.stdout.split()[:1] == [s]
    if kind == 'r2':
        # The Cloudflare API throttles (429, code 971) under load. A failed read is retried with backoff and,
        # if it never succeeds, is None (unreadable), never reported as a hash mismatch.
        import time
        for wait in (0, 2, 5, 15, 30, 60):
            time.sleep(wait)
            with tempfile.TemporaryDirectory() as t:
                r = subprocess.run(WRANGLER + ['r2', 'object', 'get', f'{rest}/objects/{s}', '--file', f'{t}/o',
                                    '--remote'], capture_output=True)
                if r.returncode == 0 and Path(f'{t}/o').exists():
                    return file_sha(f'{t}/o') == s
        return None
    return False


# ---- restore drill ---------------------------------------------------------
def restore_drill(spec, dest, key=None):
    """Restore the newest state-snapshot from a destination alone, verify every object and chain, and (with
    key) decrypt raw transcripts to confirm they match their manifest."""
    kind, rest = _split(spec)
    if kind != 'dir':
        raise ValueError('drill runs against a directory copy (pull r2/ssh copies to a dir first)')
    objs = Path(rest) / 'objects'
    for p in objs.iterdir():
        if re.fullmatch('[a-f0-9]{64}', p.name) and file_sha(p) != p.name:
            raise AssertionError(f'object corrupt: {p.name}')
    snaps = []
    for p in objs.iterdir():
        if re.fullmatch('[a-f0-9]{64}', p.name):
            try:
                st = json.loads(p.read_bytes())
            except Exception:
                continue
            if isinstance(st, dict) and st.get('schema') == 'fleet-archive-state-v1':
                snaps.append((st, p.name))
    if not snaps:
        raise AssertionError('no state snapshot at destination')
    state, snap = max(snaps, key=lambda x: len(x[0]['files']['index.jsonl']))
    out = Path(dest); out.mkdir(parents=True, exist_ok=True)
    for j, body in state['files'].items():
        (out / j).write_text(body)
    a = Archive.__new__(Archive); a.root = out
    idx = a.rows('index.jsonl')
    for j in JOURNALS: a.rows(j)
    (out / 'objects').mkdir(exist_ok=True)
    for r in idx:
        data = (objs / r['sha256']).read_bytes()
        assert sha(data) == r['sha256'] and len(data) == r['bytes'], r['id']
        (out / 'objects' / r['sha256']).write_bytes(data)
    decrypted = 0
    if key:
        by_kind = {}
        for r in idx: by_kind.setdefault((r['run'], r['kind']), []).append(r)
        for (run, k), rs in by_kind.items():
            if k != 'raw-transcript': continue
            for r in rs:
                man = [m for m in idx if m['run'] == run and m['kind'] == 'redaction-manifest']
                m = json.loads((out / 'objects' / man[-1]['sha256']).read_bytes())
                if m['raw_sha256'] != r['sha256']: continue
                pt = subprocess.run(['openssl', 'cms', '-decrypt', '-inform', 'DER', '-inkey', str(key),
                                     '-in', str(out / r['object'])], check=True, capture_output=True).stdout
                assert sha(pt) == m['plaintext_sha256'], 'decrypted transcript mismatch'
                decrypted += 1
    receipt = {'checked_at': now(), 'snapshot_sha256': snap, 'objects_verified': len(idx),
               'chains_verified': list(JOURNALS), 'raw_transcripts_decrypted': decrypted, 'result': 'PASS'}
    (out / 'receipt.json').write_text(json.dumps(receipt, indent=1) + '\n')
    return receipt


def main(argv=None):
    p = argparse.ArgumentParser(prog='fleet-archive')
    p.add_argument('--root', default=os.environ.get('FLEET_ARCHIVE_ROOT',
                   str(Path.home() / 'Library/Application Support/fleet-mcp-archive')))
    sub = p.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('expect'); s.add_argument('run'); s.add_argument('--arm', required=True)
    s.add_argument('--phase', required=True); s.add_argument('--kinds', required=True)
    s = sub.add_parser('destination'); s.add_argument('name'); s.add_argument('spec')
    s = sub.add_parser('capture'); s.add_argument('src'); s.add_argument('--kind', required=True)
    s.add_argument('--run', required=True)
    s = sub.add_parser('transcript'); s.add_argument('src'); s.add_argument('--run', required=True)
    s.add_argument('--cert', required=True)
    s = sub.add_parser('sweep'); s.add_argument('--cert', required=True); s.add_argument('--index-out')
    s.add_argument('--dispositions'); s.add_argument('--gaps')
    sub.add_parser('upload'); sub.add_parser('verify')
    s = sub.add_parser('reconcile'); s.add_argument('--dispositions'); s.add_argument('--gaps')
    sub.add_parser('snapshot'); sub.add_parser('prune-spool')
    s = sub.add_parser('index'); s.add_argument('--out', default='benchmark/data/DATA_INDEX.md')
    s = sub.add_parser('drill'); s.add_argument('--from', dest='src', required=True)
    s.add_argument('--to', required=True); s.add_argument('--key')
    a = p.parse_args(argv)
    load = lambda f: json.loads(Path(f).read_text()) if f and Path(f).exists() else None
    ar = Archive(a.root)
    if a.cmd == 'expect': print(json.dumps(ar.expect(a.run, a.arm, a.phase, a.kinds.split(','))))
    elif a.cmd == 'destination': print(json.dumps(ar.add_destination(a.name, a.spec)))
    elif a.cmd == 'capture': print(json.dumps(ar.capture(a.src, a.kind, a.run)))
    elif a.cmd == 'transcript': print(json.dumps([r['id'] for r in ar.capture_transcript(a.src, a.run, a.cert)]))
    elif a.cmd == 'sweep':
        r = sweep(ar, a.cert, a.index_out, load(a.dispositions), load(a.gaps)); print(json.dumps(r)); return 1 if r['verify_errors'] else 0
    elif a.cmd == 'upload': print(len(ar.upload()), 'objects acknowledged')
    elif a.cmd == 'reconcile':
        r = ar.reconcile(load(a.dispositions), load(a.gaps))
        print(json.dumps(r, indent=1)); return 0 if not (r['incomplete_runs'] or r['orphan_runs']) else 1
    elif a.cmd == 'verify':
        # An unreachable destination (the Muse tunnel is VM-initiated) is named, not fatal: every reachable copy is
        # still checked deep. Fails on any error, or when fewer than MIN_COPIES destinations were verified.
        waits = []; e = ar.verify(waits)
        checked = len(ar.destinations()) - len(waits)
        if not e and not waits: print('OK'); return 0
        print(json.dumps({'errors': e, 'waiting_on': waits, 'destinations_verified': checked}))
        return 1 if e or checked < MIN_COPIES else 0
    elif a.cmd == 'snapshot': print(json.dumps(ar.snapshot()))
    elif a.cmd == 'prune-spool': print(ar.prune_spool())
    elif a.cmd == 'index': ar.render_index(a.out)
    elif a.cmd == 'drill': print(json.dumps(restore_drill('dir:' + a.src, a.to, a.key), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
