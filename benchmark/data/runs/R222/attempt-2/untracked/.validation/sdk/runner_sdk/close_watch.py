"""Close-watcher: a closed GitHub issue leaves the runner queue within seconds.

Aria, Dec 8 2026 23:04 PT: "closing an issue should automatically remove it from the runner's queue."

Standalone daemon (`python3.12 -m runner close-watch`), independent of the runner loop, so it keeps
working while the runner is down or disk-blocked. Every SWEEP_S it searches GitHub for issues that are
CLOSED and updated inside [watermark, now], rechecks each candidate's live state in batches of BATCH and
deletes each batch right after its recheck, with the exact call intake's retire_missing uses. It never infers
closure from absence (that stays intake's 5-minute backstop).

Consistency bound: FRESH_S governs recheck-to-COMMIT: before issuing COMMIT a batch whose age is
>= FRESH_S is rolled back. COMMIT itself can block; this is not a hard commit deadline. Post-commit
nodes(ids:) verification is a fresh live read: OPEN restores the task from deleted_receipts; only CLOSED
confirms the delete. The logged span is recheck request start -> verification complete, may exceed FRESH_S,
and logs bound_overrun. Missing/failed/inconclusive verification (including an overrun without confirmation)
enters durable unverified retry state. A reopen after verification is left to intake's backstop.

Never deleted here: a task in flight (store.IN_FLIGHT: state 'running' or a pending harvest job). Such a
candidate, like one whose recheck returned no node, whose batch went stale, or whose post-commit verification
failed, is unresolved: the new watermark never passes it (min of now - OVERLAP_S and its snapshot updatedAt -
OVERLAP_S), so a later sweep retries it. A hold is bounded: one candidate pins the watermark for at most
HOLD_SWEEPS consecutive sweeps (5 minutes), then the watermark advances past it (hold_expired, logged) and the
candidate is left to intake's 5-minute backstop.

Failure contract (coordinator authorization, Dec 9 2026; supersedes round 1's "API/DB failure mid-sweep: no
deletes, no watermark advance"): "a sweep is a sequence of atomic batches (25 refs each). Each batch is
individually verified CLOSED within 5s before its commit. A failure in batch N leaves batches 1..N-1 committed;
batch N and later retry next sweep." Each batch's deletes were individually verified, so a later batch's failure
does not invalidate them; one transaction for the whole sweep would hold the write lock across network calls or
let approvals go stale. Durable evidence: every delete lands in state_history + deleted_receipts (store.delete),
and every committed batch logs its own JSON summary line (refs deleted, timestamp, watermark position).
- A GitHub or DB failure in batch N rolls batch N back. If batches 1..N-1 committed, the watermark is written
  held below every candidate of batch N and later (and every unresolved one), then the error is raised; if none
  committed, the watermark is untouched. The retry re-reads the window; re-deleting a gone row is a no-op.
- If the watermark write fails, the deletes stand (logged per batch first); the retry re-reads the window.
- A watermark that is unreadable, malformed, or in the future at all (> now) falls back to the 24h seed (logged).
- Owner probes that fail (HTTP, transport exception, unknown type) fall back: a plain-repo owner to one
  repo: query per repo; a wildcard owner to org: (logged). A wildcard owner probed as a User uses user:.

Accepted residual bounds (documented, not engineered away):
- Reopen race: a reopen after the post-commit verification read is not restored here; intake re-creates it.
- Unverified deletes persist by ref beside the watermark, rechecked every sweep independently of search/task
  existence; errors hold the mark for HOLD_SWEEPS sweeps, then hold_expired leaves recovery to intake.
- Search index lag beyond OVERLAP_S: missed by the watcher, caught by intake's 5-minute retire.
- _start race: a delete landing between the loop's tick pick and _start wastes one spawn; poll retires it.
- No backoff or alerting on persistent sweep failure: logged only.
"""
import argparse, datetime, json, os, sqlite3, subprocess, time

from . import intake, store, workspace

SWEEP_S = 30
FIRST_RUN_LOOKBACK_S = 24 * 3600
FRESH_S = 5  # a CLOSED read older than this at delete time is discarded
BATCH = 25
HOLD_SWEEPS = 10  # one unresolved candidate pins the watermark at most this many sweeps
# Search indexing lags a close by seconds; each sweep re-reads this much before its own start so a close
# indexed late is still caught.
OVERLAP_S = 120
SEARCH_CAP = 1000  # GitHub search returns at most 1,000 results per query
REASON = 'source closed or deleted'  # byte-identical to store.retire_missing
QUERY = """query($q:String!,$after:String){search(query:$q,type:ISSUE,first:50,after:$after){issueCount
 pageInfo{hasNextPage endCursor} nodes{... on Issue{id number state updatedAt repository{nameWithOwner}}}}}"""
FMT = '%Y-%m-%dT%H:%M:%SZ'


def watermark_path():
    return store.HOME / 'close-watch.json'


def iso(ts):
    return datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime(FMT)


def parse(stamp):
    return datetime.datetime.strptime(stamp, FMT).replace(tzinfo=datetime.timezone.utc).timestamp()


def read_watermark(now, log=None):
    try:
        since = json.loads(watermark_path().read_text())['since']
        if not isinstance(since, str):
            raise TypeError(f'since is {type(since).__name__}')
        if parse(since) > now:  # S2: zero tolerance; a future mark would clamp the window and drop backlog
            raise ValueError(f'since {since} is in the future')
        return since
    except FileNotFoundError:
        pass
    except (OSError, ValueError, KeyError, TypeError) as e:
        if log:
            log(json.dumps({'at': iso(now), 'watermark_fallback': f'{type(e).__name__}: {e}'[:300]}), flush=True)
    return iso(now - FIRST_RUN_LOOKBACK_S)


def read_holds():
    """{candidate key: consecutive sweeps it has pinned the watermark}; anything unreadable is no holds."""
    try:
        holds = json.loads(watermark_path().read_text()).get('holds', {})
        return {k: int(v) for k, v in holds.items()} if isinstance(holds, dict) else {}
    except (OSError, ValueError, AttributeError, TypeError):
        return {}


def read_unverified():
    """Load durable retry identities; corrupt retry entries fail closed, never silently advance."""
    try:
        state = json.loads(watermark_path().read_text())
    except (OSError, ValueError):
        return {}
    pending = state.get('unverified', {}) if isinstance(state, dict) else {}
    if not isinstance(pending, dict):
        raise ValueError('invalid unverified retry state')
    for k, v in pending.items():
        if (not isinstance(v, dict) or not isinstance(v.get('ref'), str) or k != v['ref'].lower()
                or not isinstance(v.get('node_id'), str) or not isinstance(v.get('sweeps'), int)
                or v['sweeps'] < 0 or v.get('reason') not in
                ('verify_failed', 'verify_missing_node', 'restore_error', 'bound_overrun_unverified')):
            raise ValueError(f'invalid unverified entry: {k}')
        parse(v['updatedAt'])
    return pending


def write_watermark(since, holds=None, unverified=None):
    path = watermark_path()
    tmp = path.with_name(f'{path.name}.{os.getpid()}.tmp')
    tmp.write_text(json.dumps({'since': since, 'holds': holds or {}, 'unverified': unverified or {}}))
    os.replace(tmp, path)


def patterns(cfg):
    """The same scopes intake reads."""
    return [r for r in list(cfg['repos']) + workspace.collect('INTAKE') if r.lower() not in intake.EXCLUDED_REPOS]


def owner_type(owner, run=subprocess.run):
    """'User' or 'Organization', or None when the probe fails (nonzero, unknown type, or a transport error)."""
    try:
        proc = run(['gh', 'api', f'users/{owner}', '--jq', '.type'], capture_output=True, text=True, timeout=60)
    except Exception:  # noqa: BLE001 - timeout, transport, anything: a failed probe falls back, never blocks a sweep
        return None
    kind = proc.stdout.strip() if proc.returncode == 0 else ''
    return kind if kind in ('User', 'Organization') else None


def scopes(pats, types):
    """Search qualifiers by the owner's probed type (`types`: owner -> 'User'|'Organization'|None): user: for a
    User, org: for an Organization. Probe failed: a wildcard owner keeps org:, plain repos get one repo: each."""
    wild = {p[:-2].lower(): p[:-2] for p in pats if p.endswith('/*')}
    exact = {}
    for p in pats:
        if not p.endswith('/*') and '/' in p and p.split('/', 1)[0].lower() not in wild:
            exact.setdefault(p.split('/', 1)[0], set()).add(p)
    out = [f"{'user' if types.get(o) == 'User' else 'org'}:{o}" for o in sorted(wild.values())]
    for owner in sorted(exact):
        kind = types.get(owner)
        if kind == 'Organization':
            out.append(f'org:{owner}')
        elif kind == 'User':
            out.append(f'user:{owner}')
        else:
            out += [f'repo:{r}' for r in sorted(exact[owner])]
    return out


def probe_owners(pats, types, run=subprocess.run, log=None):
    """Fill `types` for every owner (wildcard or plain) without a known type. A known type is kept for the
    process; a failed probe (None) is retried next sweep."""
    wild = {p[:-2].lower() for p in pats if p.endswith('/*')}
    for p in pats:
        if '/' not in p:
            continue
        owner = p.split('/', 1)[0]
        if p.endswith('/*') or owner.lower() not in wild:
            if types.get(owner) is None:
                types[owner] = owner_type(owner, run=run)
                if types[owner] is None and log:
                    log(json.dumps({'owner_probe_failed': owner, 'fallback': 'org:' if p.endswith('/*') else 'repo:'}),
                        flush=True)
    return types


def gql(args, what, run):
    proc = run(['gh', 'api', 'graphql', *args], capture_output=True, text=True, timeout=120)
    if proc.returncode:
        raise RuntimeError(f'close-watch {what}: {proc.stderr[-300:]}')
    payload = json.loads(proc.stdout)
    if payload.get('errors'):
        raise RuntimeError(f'close-watch {what}: {payload["errors"]}')
    return payload['data']


def search_window(scope, lo, hi, run):
    """All search nodes for one scope with updatedAt in [lo, hi]; splits the window when it hits the cap."""
    nodes, after, seen = [], None, set()
    while True:
        args = ['-f', f'query={QUERY}', '-f', f'q=is:issue is:closed {scope} updated:{iso(lo)}..{iso(hi)}']
        if after:
            args += ['-f', f'after={after}']
        page = gql(args, f'search {scope}', run)['search']
        if page.get('issueCount', 0) >= SEARCH_CAP:
            if hi - lo < 2:
                raise RuntimeError(f'close-watch search {scope}: {page["issueCount"]} matches in one second')
            mid = lo + (hi - lo) // 2
            return search_window(scope, lo, mid, run) + search_window(scope, mid + 1, hi, run)
        nodes += [n for n in page['nodes'] if n]
        if not page['pageInfo']['hasNextPage']:
            return nodes
        after = page['pageInfo'].get('endCursor')
        if not after or after in seen:
            raise RuntimeError(f'close-watch search {scope}: bad continuation cursor {after!r}')
        seen.add(after)


def closed_candidates(pats, since, until, types, run=subprocess.run):
    """{lower(ref): (ref, node id, updatedAt)} for issues the search reports CLOSED inside intake's scopes."""
    out = {}
    hi = int(until)
    lo = min(int(parse(since)), hi)
    for scope in scopes(pats, types):
        for n in search_window(scope, lo, hi, run):
            if n.get('state') != 'CLOSED':
                continue
            repo = n['repository']['nameWithOwner']
            if repo.lower() in intake.EXCLUDED_REPOS or not intake.matches(repo, pats):
                continue
            ref = f'{repo}#{n["number"]}'
            out[ref.lower()] = (ref, n['id'], n['updatedAt'])
    return out


def recheck(batch, run=subprocess.run):
    """Live state for a batch of (key, (ref, node id, updatedAt)): {key: 'CLOSED'|'OPEN'|...|None (no node)}."""
    ids = json.dumps([c[1] for _, c in batch])
    q = f'query{{nodes(ids:{ids}){{... on Issue{{id state}}}}}}'
    live = {n['id']: n for n in gql(['-f', f'query={q}'], 'recheck', run)['nodes'] if n}
    return {key: (live.get(nid) or {}).get('state') for key, (_, nid, _) in batch}


DELETABLE = f"SELECT id, ref FROM tasks t WHERE lower(ref)=? AND source='github' AND state!='done' AND NOT {store.IN_FLIGHT}"
DEFERRED = f"SELECT 1 FROM tasks t WHERE lower(ref)=? AND source='github' AND state!='done' AND {store.IN_FLIGHT}"


def restore(db, refs, log, at):
    """Return (restored refs, error refs). Only a different ref at the original id is a collision.
    Missing receipts and DB errors remain retryable. Each row and its history restore atomically.
    """
    restored, errors = [], []
    for ref in refs:
        try:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT 1 FROM tasks WHERE lower(ref)=?', (ref.lower(),)).fetchone():
                db.execute('COMMIT')
                restored.append(ref)
                continue
            rec = db.execute('SELECT row FROM deleted_receipts WHERE lower(ref)=? AND reason=? ORDER BY rowid DESC LIMIT 1',
                             (ref.lower(), REASON)).fetchone()
            if rec is None:
                raise ValueError('missing deleted receipt')
            row = {k: v for k, v in json.loads(rec[0]).items() if k != 'attempt_rows'}
            current = store.task(db, row['id'])
            if current and current['ref'].lower() != ref.lower():
                db.execute('ROLLBACK')
                log(json.dumps({'at': at, 'restore_collision': ref}), flush=True)
                continue
            db.execute(f"INSERT INTO tasks({','.join(row)}) VALUES({','.join('?' * len(row))})", list(row.values()))
            db.execute('INSERT INTO state_history(task,timestamp,from_state,to_state,reason) VALUES(?,?,?,?,?)',
                       (ref, time.time(), 'deleted', row['state'], 'close-watch: reopened during delete; restored'))
            db.execute('COMMIT')
            restored.append(ref)
        except (sqlite3.DatabaseError, ValueError, KeyError, TypeError) as e:
            if db.in_transaction:
                db.execute('ROLLBACK')
            errors.append(ref)
            log(json.dumps({'at': at, 'restore_error': ref, 'error': str(e)[:200]}), flush=True)
    if restored:
        log(json.dumps({'at': at, 'restored': restored}), flush=True)
    return restored, errors


def verify_deleted(db, pending, batch, run, log, at, verified=None, clock=time.monotonic):
    """Resolve durable entries only on CLOSED, successful OPEN restore, or genuine id collision."""
    try:
        states = recheck(batch, run=run)
        failed = False
    except Exception as e:  # noqa: BLE001 - transport failures remain durable
        states, failed = {}, True
        log(json.dumps({'at': at, 'verify_failed': str(e)[:300]}), flush=True)
    if verified is not None:
        verified.append(clock())  # verification complete; restoration/logging is outside the measured span
    restored = []
    for key, _ in batch:
        entry = pending[key]
        state = states.get(key)
        if state == 'CLOSED':
            del pending[key]
        elif state == 'OPEN':
            done, errors = restore(db, [entry['ref']], log, at)
            restored += done
            if errors:
                entry['reason'] = 'restore_error'
            else:
                del pending[key]
        else:
            entry['reason'] = 'verify_failed' if failed else 'verify_missing_node'
            log(json.dumps({'at': at, entry['reason']: entry['ref']}), flush=True)
    return restored


def watermark(now, cands, keys):
    mark = now - OVERLAP_S
    for k in set(keys):
        mark = min(mark, parse(cands[k][2]) - OVERLAP_S)
    return mark


def expire_unverified(pending, log, at):
    for k, v in list(pending.items()):
        if v['sweeps'] > HOLD_SWEEPS:
            log(json.dumps({'at': at, 'hold_expired': v['ref'], 'sweeps': v['sweeps'],
                            'left_to': 'intake backstop'}), flush=True)
            del pending[k]


def sweep(db, cfg, run=subprocess.run, now=None, log=print, types=None, clock=time.monotonic):
    """One sweep: a sequence of atomic batches (module docstring: failure contract, consistency bound)."""
    now = time.time() if now is None else now
    at = iso(now)
    pending = read_unverified()
    retry_keys = set(pending)
    restored = []
    retry_batch = [(k, (v['ref'], v['node_id'], v['updatedAt'])) for k, v in pending.items()]
    for v in pending.values():
        v['sweeps'] += 1
    for i in range(0, len(retry_batch), BATCH):
        restored += verify_deleted(db, pending, retry_batch[i:i + BATCH], run, log, at)
    expire_unverified(pending, log, at)
    pats = patterns(cfg)
    types = probe_owners(pats, {} if types is None else types, run=run, log=log)
    since = read_watermark(now, log)
    prior_holds = read_holds()
    # Persist retry results even if search fails later in this sweep.
    if retry_batch:
        write_watermark(iso(min(parse(since), watermark(now, {k: (v['ref'], v['node_id'], v['updatedAt'])
                                               for k, v in pending.items()}, pending))), prior_holds, pending)
    cands = closed_candidates(pats, since, now, types, run=run)
    unresolved = [k for k in cands if db.execute(DEFERRED, (k,)).fetchone()]
    present = sorted((k for k in cands if k not in retry_keys and db.execute(DELETABLE, (k,)).fetchone()), key=lambda k: cands[k][0])
    deleted, stale, committed = [], [], 0
    for i in range(0, len(present), BATCH):
        batch = [(k, cands[k]) for k in present[i:i + BATCH]]
        try:
            read_at = clock()
            states = recheck(batch, run=run)
            unresolved += [k for k, st in states.items() if st is None]
            closed = [k for k, st in states.items() if st == 'CLOSED']
            if not closed:
                continue
            done = []
            db.execute('BEGIN IMMEDIATE')
            try:
                for key in closed:
                    row = db.execute(DELETABLE, (key,)).fetchone()
                    if row:
                        store.delete(db, row['id'], REASON)
                        done.append((key, row['ref']))
                    elif db.execute(DEFERRED, (key,)).fetchone():
                        unresolved.append(key)
                # Persist retry identity before COMMIT. Failed registration rolls back the delete;
                # crash/commit failure leaves a conservative retry that is safe even if the row exists.
                for k, ref in done:
                    pending[k] = {'ref': ref, 'node_id': cands[k][1], 'updatedAt': cands[k][2],
                                  'reason': 'verify_failed', 'sweeps': 1}
                all_cands = {**cands, **{k: (v['ref'], v['node_id'], v['updatedAt']) for k, v in pending.items()}}
                write_watermark(iso(watermark(now, all_cands, unresolved + present[i + BATCH:] + list(pending))),
                                prior_holds, pending)
                age = clock() - read_at
                if age >= FRESH_S:
                    db.execute('ROLLBACK')
                    for k, _ in done:
                        pending.pop(k, None)
                    stale += closed
                    unresolved += closed
                    log(json.dumps({'at': at, 'stale_batch_discarded': len(closed), 'age_s': round(age, 3)}), flush=True)
                    continue
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:
                    db.execute('ROLLBACK')
                raise
        except BaseException as e:
            if committed:  # batches 1..N-1 stand (authorized contract); hold the mark below batch N and later
                held = iso(min(watermark(now, cands, unresolved + present[i:]),
                               watermark(now, {k: (v['ref'], v['node_id'], v['updatedAt'])
                                               for k, v in pending.items()}, pending)))
                log(json.dumps({'at': at, 'batch_failed': i // BATCH + 1, 'error': f'{type(e).__name__}: {e}'[:300],
                                'committed_batches': committed, 'watermark': held}), flush=True)
                write_watermark(held, prior_holds, pending)
            raise
        committed += 1
        entry = {'at': at, 'batch': i // BATCH + 1, 'deleted': [r for _, r in done]}
        verified = []
        batch_restored = verify_deleted(db, pending, [(k, cands[k]) for k, _ in done], run, log, at, verified, clock)
        restored += batch_restored
        span = verified[0] - read_at
        entry['span_s'] = round(span, 3)
        if span >= FRESH_S:
            entry['bound_overrun'] = True
            for k, _ in done:
                if k in pending and pending[k]['reason'] != 'restore_error':
                    pending[k]['reason'] = 'bound_overrun_unverified'
        deleted += [r for _, r in done if r not in batch_restored]
        entry['unverified'] = len(pending)
        entry['watermark'] = iso(watermark(now, all_cands, unresolved + present[i + BATCH:] + list(pending)))
        log(json.dumps(entry), flush=True)
    holds, release = {}, []
    for k in set(unresolved):
        holds[k] = prior_holds.get(k, 0) + 1
        if holds[k] > HOLD_SWEEPS:
            release.append(k)
    for k in release:
        log(json.dumps({'at': at, 'hold_expired': cands[k][0], 'sweeps': holds[k], 'left_to': 'intake backstop'}),
            flush=True)
    for k in set(prior_holds) - set(holds):
        log(json.dumps({'at': at, 'hold_cleared': k}), flush=True)
    expire_unverified(pending, log, at)
    all_cands = {**cands, **{k: (v['ref'], v['node_id'], v['updatedAt']) for k, v in pending.items()}}
    mark = watermark(now, all_cands, [k for k in unresolved if k not in release] + list(pending))
    log(json.dumps({'at': at, 'since': since, 'closed_seen': len(cands), 'rechecked': len(present) + len(retry_batch),
                    'deleted': deleted, 'restored': restored, 'unresolved': len(set(unresolved)),
                    'stale': len(stale), 'unverified': len(pending), 'success': not pending}), flush=True)
    write_watermark(iso(mark), holds, pending)
    return deleted


def serve(sweep_s=SWEEP_S, once=False, log=print):
    from . import loop
    db = store.connect()
    types = {}  # owner type probes, once per owner per process
    while True:
        try:
            sweep(db, loop.config(), log=log, types=types)
        except Exception as e:  # noqa: BLE001 - see module docstring for what a failed sweep leaves behind
            log(json.dumps({'at': iso(time.time()), 'error': f'{type(e).__name__}: {e}'[:500]}), flush=True)
            if once:
                return 1
        if once:
            return 0
        time.sleep(sweep_s)


def main(argv):
    p = argparse.ArgumentParser(prog='runner close-watch', description='Delete runner tasks whose GitHub issue closed.')
    p.add_argument('--once', action='store_true', help='run one sweep and exit (1 on failure)')
    return serve(once=p.parse_args(argv).once)
