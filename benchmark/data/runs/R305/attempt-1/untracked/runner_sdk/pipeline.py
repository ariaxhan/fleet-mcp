"""Domain-independent structured agent pipeline and durable meeting routing."""
import datetime as dt
import json
import re
import subprocess
import tempfile
from pathlib import Path

ITEM = {'type': 'object', 'additionalProperties': False, 'required': ['domain', 'title', 'outcome', 'acceptance', 'source_quotes'],
        'properties': {'domain': {'type': 'string'}, 'title': {'type': 'string'}, 'outcome': {'type': 'string'},
                       'acceptance': {'type': 'array', 'items': {'type': 'string'}},
                       'source_quotes': {'type': 'array', 'maxItems': 6,
                                         'items': {'type': 'string', 'maxLength': 1500}}}}
SCHEMA = {'type': 'object', 'additionalProperties': False, 'required': ['items'],
          'properties': {'items': {'type': 'array', 'items': ITEM}}}

def meeting_time(raw):
    try:
        parsed = dt.datetime.fromisoformat(str(raw))
    except ValueError:
        zone = {'PST': -8, 'PDT': -7}.get(str(raw)[-3:])
        if zone is None:
            raise ValueError(f'unknown Granola meeting timezone: {raw!r}')
        return dt.datetime.strptime(raw[:-4], '%b %d, %Y %I:%M %p').replace(tzinfo=dt.timezone(dt.timedelta(hours=zone)))
    if parsed.tzinfo is None:
        raise ValueError(f'unknown Granola meeting timezone: {raw!r}')
    return parsed


def key(meta):
    when = meeting_time(meta['date']).astimezone(dt.timezone.utc).strftime('%Y%m%dT%H%M')
    return f"{when}:{re.sub(r'[^a-z0-9]+', '-', (meta.get('title') or '').lower()).strip('-')[:60]}"


def brief(db, item, *, accounts, routes, prompt, schema, repo, scope="personal", run=subprocess.run):
    """Spawn a structured agent with failover inside the selected account scope."""
    table = '\n'.join(f'  {d}: {r["about"]}' for d, r in routes().items())
    text = prompt.format(table=table, source=item['source'], text=item['text'])
    first = accounts.choose(db, scope)
    names = [first] + [n for n, a in accounts.table().items()
                       if a.get('scope') == scope and n != first]
    for name in names:
        with tempfile.TemporaryDirectory() as d:
            schema_path, result = Path(d) / 'schema.json', Path(d) / 'result.json'
            schema_path.write_text(json.dumps(schema))
            try:
                p = run(accounts.argv(name, text, repo, schema_path, result, stdin_prompt=True), cwd=str(repo), env=accounts.env(name),
                        input=text, capture_output=True, text=True, timeout=600)
            except Exception:
                continue
            out = result.read_text() if result.is_file() else p.stdout
        for m in reversed(re.findall(r'\{.*"items".*\}', out, re.S)):
            try:
                return json.loads(m)['items'], name
            except (ValueError, KeyError):
                continue
    return None, first


def body(entry, item):
    return (entry['outcome'].strip() + '\n\n## Acceptance\n\n' + ''.join(f'- [ ] {a}\n' for a in entry['acceptance'])
            + f"\n## Source\n\n- {item['source']} ({item['ref']})\n\n<!-- runner-ask:{item['ref']} -->")


def file(route, entry, item, *, render=body, gh=subprocess.run):
    """File one structured entry using a host-supplied route renderer."""
    issue_body = render(entry, item)
    title = route.get('title', lambda e, b: e['title'][:200])(entry, issue_body)
    argv = ['gh', 'issue', 'create', '-R', route['repo'], '--title', title, '--body', issue_body]
    for label in route.get('labels', ()):
        argv += ['--label', label]
    p = gh(argv, capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise RuntimeError('issue create failed: ' + p.stderr.strip()[-300:])
    return p.stdout.strip()


def run(db, sync, *, root, sync_state, receipts, since, routes, base_routes,
        fallback_domain, max_text, oversized, brief_fn, file_fn, create,
        dry_run=False, limit=8):
    db.execute(create)
    sync = sync or json.loads(sync_state.read_text())
    # last_error also carries standing per-meeting faults (plan-locked summary-only,
    # open transcript faults) that never clear and never mean the census is
    # incomplete; only a real failure kind blocks triage. A stuck meeting is
    # permanently skipped and announced in state, so it does not block the rest.
    kind = sync.get('last_error_kind')
    if kind and kind != 'stuck_meeting':
        raise RuntimeError(f'Granola sync has an error ({kind}); refusing an incomplete census')
    pending, seen = [], set()
    for mid, meta in (sync.get('synced') or {}).items():
        k = key(meta)
        if k in seen:  # same meeting synced from both accounts in one census: triage once
            continue
        if meeting_time(meta['date']) >= since and not db.execute('SELECT 1 FROM asks WHERE ref=?', (f'granola-global:{k}',)).fetchone():
            seen.add(k)
            pending.append((mid, meta, k))
    pending.sort(key=lambda t: meeting_time(t[1]['date']))
    done = []
    for mid, meta, k in pending[:limit]:
        path = (root / meta['path']).resolve()
        if not path.is_relative_to((sync_state.parent / 'meetings').resolve()) or not path.is_file():
            raise ValueError(f'Granola meeting mirror missing: {mid}')
        item = {'ref': f'granola:{mid}', 'key': k, 'source': f"Granola meeting {meta.get('title')!r} ({meta['date']})",
                'text': path.read_text(errors='replace'), 'mirror_path': str(path)}
        if len(item['text']) > max_text:  # surface oversized input once; never block newer meetings
            entries, account = oversized(meta, item), 'none'
        else:
            entries, account = brief_fn(db, item)
        if entries is None:
            raise RuntimeError(f'Granola triage produced no decision: {mid}')
        routed = {}
        for e in entries:
            if not e.get('acceptance'):
                continue
            d = e.get('domain') if e.get('domain') in routes() else fallback_domain
            ref = f'granola-global:{k}:{d}'
            row = db.execute('SELECT issue FROM asks WHERE ref=?', (ref,)).fetchone()
            old = 'repo' in routes()[d] and d not in base_routes and db.execute(  # pre-#1272 workspace filing
                "SELECT issue FROM asks WHERE ref LIKE ? AND issue NOT IN ('not work', 'processed on VM')",
                (f"granola:%{item['ref'].split(':', 1)[1][:8]}%",)).fetchone()
            row = row or old
            if row:
                routed[d] = row['issue']
                continue
            routed[d] = 'dry-run' if dry_run else file_fn(d, e, item)
            if not dry_run:
                db.execute('INSERT INTO asks(ref, issue, account, at) VALUES(?,?,?,strftime("%s","now"))', (ref, routed[d], account))
                db.commit()  # a filed destination survives a later domain's failure, so a retry never refiles it
        receipt = {'meeting_id': mid, 'key': k, 'title': meta.get('title'), 'routes': routed or {'none': ''},
                   'items': entries if dry_run else None, 'account': account,
                   'at': dt.datetime.now(dt.timezone.utc).isoformat()}
        done.append(receipt)
        if dry_run:
            continue
        db.execute('INSERT INTO asks(ref, issue, account, at) VALUES(?,?,?,strftime("%s","now"))',
                   (f'granola-global:{k}', json.dumps(receipt['routes']), account))
        db.commit()
        receipts.parent.mkdir(parents=True, exist_ok=True)
        with receipts.open('a') as stream:
            stream.write(json.dumps({x: v for x, v in receipt.items() if v is not None}) + '\n')
    return done
