"""The Muse file inbox, read with a filter (#1161).

runner muse list [--for REF] [--days N] [--limit N] [--json]   active view: open, recent, newest first
runner muse list --cursor FILE                                only messages newer than the id in FILE; advances it
runner muse show <id>                                         one message, archive included (lookup)
runner muse find <text>                                       search every folder, archive included
runner muse ask --from runner:<ref> --subject S --body B       one exact ask to Muse, written atomically
runner muse ack <id> --evidence E                             archive a reply after verification
runner muse sweep                                             archive explicitly completed outbox messages

Spec: ~/Library/Application Support/muse-inbox/README.md. The runner archives only outbox/ (its own
reads); inbox/ belongs to Muse, which archives what it handled. Nothing reads the folders whole.
"""
import datetime, json, os, re, secrets, subprocess, time
from pathlib import Path

ROOT = Path(os.environ.get('MUSE_INBOX', Path.home() / 'Library/Application Support/muse-inbox'))
DAYS = 7
LIMIT = 10
SWEEP_EVERY_S = 600
_last_sweep = 0.0


def _now():
    return datetime.datetime.now(datetime.timezone.utc)


def _iso(t):
    return t.strftime('%Y-%m-%dT%H:%M:%SZ')


def _when(m):
    try:
        return datetime.datetime.strptime(m.get('created_at', ''), '%Y-%m-%dT%H:%M:%SZ').replace(
            tzinfo=datetime.timezone.utc)
    except (ValueError, TypeError):
        return datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)


def _read(folder, root=None, since=None):
    """Messages in `folder`; with `since` (an id), only files named after it: ids sort by time, so older
    files are never opened."""
    d = (root or ROOT) / folder
    out = []
    for f in sorted(d.glob('*.json')) if d.is_dir() else []:
        if since and f.stem <= since:
            continue
        try:
            m = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
        if not isinstance(m, dict) or m.get('id') != f.stem:
            continue
        m['_folder'] = folder
        out.append(m)
    return out


def relevant(m, ref, exact=False):
    if not ref:
        return True
    ref = ref.lower()
    texts = (str(m.get(k, '')).lower() for k in ('from', 'subject', 'body', 'in_reply_to', 'id'))
    if exact:
        pattern = re.compile(r'(?<![\w/#.-])' + re.escape(ref) + r'(?![\w/#.-])')
        return any(pattern.search(text) for text in texts)
    return any(ref in text for text in texts)


def active(ref=None, days=DAYS, limit=LIMIT, root=None, direction=None, since=None):
    """Open messages from the last `days`, matching `ref`, newest first, at most `limit`.

    Done or archived messages never appear; an open ask older than the window is counted as stale
    instead of shown, so old items cannot dominate."""
    if days < 0 or not 1 <= limit <= 100 or direction not in (None, 'inbox', 'outbox'):
        raise ValueError('days must be nonnegative, limit 1..100, direction inbox or outbox')
    cutoff = _now() - datetime.timedelta(days=days)
    rows = [m for f in ((direction,) if direction else ('outbox', 'inbox')) for m in _read(f, root, since)
            if m.get('status', 'open') == 'open']
    if ref:
        rows = [m for m in rows if relevant(m, ref, exact=True) or
                (m.get('in_reply_to') and relevant(show(m['in_reply_to'], root) or {}, ref, exact=True))]
    fresh = sorted((m for m in rows if _when(m) >= cutoff), key=_when, reverse=True)
    # List is an index, never a batch of bodies. Read a selected message with show.
    return {'messages': [{k: v for k, v in m.items() if k != 'body'} for m in fresh[:limit]], 'more': max(0, len(fresh) - limit),
            'stale': sum(1 for m in rows if _when(m) < cutoff)}


def show(mid, root=None):
    if not mid or Path(mid).name != mid:
        return None
    for f in ('inbox', 'outbox', 'archive'):
        p = (root or ROOT) / f / f'{Path(mid).name}.json'
        if p.is_file():
            try:
                m = json.loads(p.read_text())
                if isinstance(m, dict) and m.get('id') == mid:
                    return dict(m, _folder=f)
            except (OSError, ValueError):
                continue
    return None


def find(text, root=None):
    if not text.strip():
        raise ValueError('find needs explicit lookup text')
    return sorted((m for f in ('inbox', 'outbox', 'archive') for m in _read(f, root) if relevant(m, text)),
                  key=_when, reverse=True)


def _event(kind, m, root):
    """One agentdb event per real ask/ack so the trail is searchable; the folder stays the store of record."""
    if root is not None:  # tests pass a temp root
        return
    try:
        subprocess.Popen(['agentdb', 'emit', 'agent', f'muse-{kind}', '0', json.dumps(
            {'id': m['id'], 'subject': m.get('subject', '')[:200]})], cwd=Path(__file__).parent,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


def ask(sender, subject, body, in_reply_to=None, root=None):
    if not sender.startswith('runner:') or not subject.strip() or not body.strip():
        raise ValueError('ask needs --from runner:<ref>, a subject and a body')
    now = _now()
    mid = f'{now.strftime("%Y%m%dT%H%M%SZ")}_{secrets.token_hex(3)}'
    msg = {'id': mid, 'from': sender, 'to': 'muse', 'created_at': _iso(now), 'subject': subject.strip(),
           'body': body.strip(), 'status': 'open', 'in_reply_to': in_reply_to}
    d = (root or ROOT) / 'inbox'
    tmp = d / f'{mid}.json.tmp'
    tmp.write_text(json.dumps(msg, indent=2))
    os.replace(tmp, d / f'{mid}.json')
    _event('ask', msg, root)
    return msg


def _archive(m, root):
    src = root / 'outbox' / f'{m["id"]}.json'
    dst = root / 'archive' / f'{m["id"]}.json'
    if dst.exists():
        raise ValueError('archive already contains this id')
    m.pop('_folder', None)
    m.update(status='done', handled_at=_iso(_now()), handled_by='runner:muse')
    tmp = dst.with_suffix(f'.{secrets.token_hex(6)}.tmp')
    try:
        tmp.write_text(json.dumps(m, indent=2))
        os.link(tmp, dst)  # exclusive publication: never replace an archived record
    finally:
        tmp.unlink(missing_ok=True)
    src.unlink()
    return m


def ack(mid, evidence, root=None):
    """Explicit runner acknowledgement AFTER verifying the reply on its affected surface."""
    root = root or ROOT
    m = show(mid, root)
    if not evidence.strip() or not m or m['_folder'] != 'outbox':
        raise ValueError('ack needs an outbox id and verification evidence')
    m['evidence'] = evidence.strip()
    out = _archive(m, root)
    _event('ack', out, root if root is not ROOT else None)
    return out


def sweep(root=None):
    """Move explicitly completed outbox records only. An answered ask is never proof of handling."""
    root = root or ROOT
    moved = []
    for m in _read('outbox', root):
        if (m.get('status') == 'done' and str(m.get('evidence', '')).strip()
                and str(m.get('handled_by', '')).startswith('runner:')):
            _archive(m, root)
            moved.append(m['id'])
    return moved


def tick(db=None):
    global _last_sweep
    if time.time() - _last_sweep < SWEEP_EVERY_S or not ROOT.is_dir():
        return []
    _last_sweep = time.time()
    moved = sweep()
    if moved:
        print(f'muse inbox: archived {len(moved)} handled replies', flush=True)
    return moved


def _line(m):
    return f'{m["_folder"]:<7} {m.get("id", "?")}  {m.get("from", "?")}  {m.get("subject", "")[:90]}'


def main(argv):
    import argparse
    p = argparse.ArgumentParser(prog='runner muse')
    p.add_argument('op', choices=['list', 'show', 'find', 'ask', 'ack', 'sweep'])
    p.add_argument('arg', nargs='?')
    p.add_argument('--for', dest='ref')
    p.add_argument('--days', type=int, default=DAYS)
    p.add_argument('--limit', type=int, default=LIMIT)
    p.add_argument('--json', action='store_true')
    p.add_argument('--from', dest='sender')
    p.add_argument('--subject')
    p.add_argument('--body')
    p.add_argument('--reply-to')
    p.add_argument('--direction', choices=['inbox', 'outbox'])
    p.add_argument('--evidence')
    p.add_argument('--cursor', help='file holding the last seen id; list reads only newer files and advances it')
    a = p.parse_args(argv)
    if a.op == 'list':
        cur = Path(a.cursor) if a.cursor else None
        since = (cur.read_text().strip() if cur and cur.is_file() else '') or None
        v = active(a.ref, a.days, 100 if cur else a.limit, direction=a.direction, since=since)
        if cur and v['messages']:
            newest = max(m['id'] for m in v['messages'])
            tmp = cur.with_suffix('.tmp')
            tmp.write_text(newest)
            os.replace(tmp, cur)
        if a.json:
            return print(json.dumps(v))
        for m in v['messages']:
            print(_line(m))
        print(f'{len(v["messages"])} shown, {v["more"]} more in window, {v["stale"]} open older than '
              f'{a.days}d (runner muse find to look up; archive: runner muse show <id>)')
    elif a.op == 'show':
        m = show(a.arg or '')
        print(json.dumps(m, indent=2) if m else 'not found')
        return 0 if m else 1
    elif a.op == 'find':
        for m in find(a.arg or '')[:a.limit]:
            print(_line(m))
    elif a.op == 'ack':
        print(json.dumps(ack(a.arg or '', a.evidence or ''), indent=2))
    elif a.op == 'ask':
        print(json.dumps(ask(a.sender or '', a.subject or '', a.body or '', a.reply_to), indent=2))
    else:
        print(json.dumps(sweep()))
    return 0
