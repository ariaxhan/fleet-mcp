"""The execution record of every attempt, where Aria can read it (#1325).

`python3.12 -m runner record <attempt_id>` | `record --task <ref>` (every attempt of one issue) | `record --since-days N`.
After each attempt ends the loop runs this detached. It renders the complete transcript (every tool call
and result, subagents included), the agents/lanes that ran, every attempt of the issue, the issue's
current labels, and the full diff of every commit the attempt made. That file is pushed to the private
repo ariaxhan/runner-records, and one comment per issue (edited in place, never a new one per attempt)
links it with the attempt table, labels and changed files. A non-GitHub ref still gets its file.
"""
import fcntl, glob, json, os, re, subprocess, sys, time
from pathlib import Path

from . import accounts, agent, store, workspace

RECORDS_REPO = 'ariaxhan/runner-records'
CLONE = store.HOME / 'records'
MARKER = '<!-- runner-execution-record -->'
CODE = Path.home() / 'VaultsInternal/CodingVault'
SECRET = re.compile(r'(gh[pousr]_[A-Za-z0-9]{8,}|github_pat_[A-Za-z0-9_]{8,}|sk-[A-Za-z0-9_-]{12,}|[sr]k_(?:live|test)_[A-Za-z0-9]{8,}'
                    r'|whsec_[A-Za-z0-9]{8,}|xox[abpr]-[A-Za-z0-9-]{8,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{20,}'
                    r'|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{16,}'
                    r'|sbp_[A-Za-z0-9]{8,}|(?<=://)[^/\s:@]+:[^/\s@]+(?=@)'
                    r'|(?i:[\w-]*(?:password|passwd|secret|api_?key|token|_key)["\']?\s*[=:]\s*["\']?)[^\s"\',]{6,}'
                    r'|-----BEGIN [A-Z ]*PRIVATE KEY-----)')
SHA_PATTERNS = (re.compile(r'\[main ([0-9a-f]{7,40})\]'), re.compile(r'\b(?:landed|pushed)\b[^\n]{0,40}?\b([0-9a-f]{7,40})\b'),
                re.compile(r'\b[0-9a-f]{7,40}\.\.([0-9a-f]{7,40})\s+(?:HEAD|main)\s*->\s*main'))
PR_URL = re.compile(r'https://github\.com/[\w.-]+/[\w.-]+/pull/\d+')
MAX_RESULT, MAX_PATCH = 4000, 200_000


def redact(text):
    return SECRET.sub('[redacted]', text or '')


def fence(text, lang=''):
    text = redact(str(text))
    ticks = '`' * max(3, max((len(m) for m in re.findall(r'`+', text)), default=0) + 1)
    return f'{ticks}{lang}\n{text}\n{ticks}'


def clip(text, n=MAX_RESULT):
    text = redact(str(text))  # before the cut, so a clipped token cannot slip past
    return text if len(text) <= n else text[:n] + f'\n... [{len(text) - n} more characters]'


# ---- transcripts ---------------------------------------------------------------------------------------

def claude_homes():
    from . import accounts
    return {str(a.get('home') or Path.home() / '.claude') for a in accounts.table().values() if a['cli'] == 'claude'}


def claude_session(ref, started, ended, homes=None):
    """The Claude session file for this attempt: print mode logs only the final text, the session JSONL has
    every turn. It is the file in an account home, written during the attempt, whose prompt names this ref."""
    needle = f'end to end: {ref} '.encode()
    best = None
    for home in homes or claude_homes():
        for f in glob.glob(os.path.join(home, 'projects', '*', '*.jsonl')):
            try:
                st = os.stat(f)
            except OSError:
                continue
            if st.st_mtime < started or st.st_birthtime > (ended or time.time()) + 60 or st.st_birthtime < started - 120:
                continue
            with open(f, 'rb') as fh:
                if needle not in fh.read(200_000):
                    continue
            gap = abs(st.st_birthtime - started)
            if best is None or gap < best[0]:
                best = (gap, f)
    return best[1] if best else None


def jsonl(path):
    try:
        lines = Path(path).read_text(errors='replace').splitlines()
    except OSError:
        return
    for line in lines:
        try:
            yield json.loads(line)
        except ValueError:
            if line.strip():
                yield {'type': '_text', 'text': line.rstrip()}


def block_text(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return '\n'.join(block_text(b.get('text') if isinstance(b, dict) and 'text' in b else
                                    b.get('content') if isinstance(b, dict) else b) for b in content)
    return '' if content is None else str(content)


def claude_events(path, agent_name='main'):
    """(kind, agent, title, body) for every turn of a Claude session, in order."""
    for e in jsonl(path):
        m = e.get('message') if isinstance(e.get('message'), dict) else None
        if not m:
            continue
        content = m.get('content')
        if isinstance(content, str):
            if e.get('type') == 'user':
                yield ('user', agent_name, 'prompt', content)
            continue
        for b in content if isinstance(content, list) else []:
            if not isinstance(b, dict):
                continue
            t = b.get('type')
            if t == 'text' and e.get('type') == 'assistant' and b.get('text', '').strip():
                yield ('say', agent_name, 'assistant', b['text'])
            elif t == 'text' and e.get('type') == 'user' and b.get('text', '').strip():
                yield ('user', agent_name, 'prompt', b['text'])
            elif t == 'tool_use':
                yield ('tool', agent_name, b.get('name', '?'), b.get('input') or {})
            elif t == 'tool_result':
                yield ('result', agent_name, 'error' if b.get('is_error') else 'result', block_text(b.get('content')))


def codex_events(path, agent_name='main'):
    for e in jsonl(path):
        if e.get('type') == '_text':
            yield ('say', agent_name, 'log', e['text'])
            continue
        it = e.get('item') or {}
        kind = it.get('type')
        if e.get('type') == 'item.started' and kind not in ('agent_message', 'reasoning', 'error'):
            body = {k: v for k, v in it.items() if k not in ('id', 'type', 'status', 'aggregated_output')}
            yield ('tool', agent_name, kind or '?', body)
        elif e.get('type') == 'item.completed':
            if kind == 'agent_message':
                yield ('say', agent_name, 'assistant', it.get('text', ''))
            elif kind == 'error':
                yield ('result', agent_name, 'error', it.get('message', ''))
            elif kind == 'command_execution':
                yield ('result', agent_name, f"exit {it.get('exit_code')}", it.get('aggregated_output', ''))
            elif kind not in ('reasoning',):
                yield ('result', agent_name, 'result', json.dumps({k: v for k, v in it.items() if k not in ('id', 'type')})[:MAX_RESULT])


def events(attempt, ref, account_cli):
    """Every event of the attempt, main agent and its subagents. Returns (events, transcript source paths)."""
    log = attempt['log_path']
    if account_cli == 'codex':
        return list(codex_events(log)), [log]
    session = claude_session(ref, attempt['started'], attempt['ended'])
    if not session:
        return [('say', 'main', 'log', Path(log).read_text(errors='replace') if Path(log).is_file() else '')], [log]
    out, sources = list(claude_events(session)), [session]
    for sub in sorted(glob.glob(os.path.join(session[:-6], 'subagents', '*.jsonl'))):
        name = 'subagent ' + Path(sub).stem.removeprefix('agent-')[:12]
        meta = Path(sub).with_suffix('.meta.json')
        if meta.is_file():
            try:
                name = 'subagent ' + (json.loads(meta.read_text()).get('agentType') or name)
            except ValueError:
                pass
        out += list(claude_events(sub, name))
        sources.append(sub)
    return out, sources


def agents_ran(evts, account):
    """The account's own agent plus every subagent/lane it dispatched."""
    rows = [f'main: {account}']
    for kind, who, title, body in evts:
        if kind == 'tool' and title in ('Agent', 'Task') and isinstance(body, dict):
            rows.append(redact(f"{body.get('subagent_type') or 'general-purpose'}"
                        f"{' (' + body['model'] + ')' if body.get('model') else ''}: {body.get('description', '')}"))
        elif kind == 'tool' and title in ('collab_tool_call', 'spawn_agent'):
            rows.append(f'codex subagent: {clip(json.dumps(body), 160)}')
    return rows


# ---- diffs ---------------------------------------------------------------------------------------------

def checkouts(repo):
    seen = [agent.repo_path(repo)] if repo else []
    return seen + [p for p in sorted(CODE.iterdir()) if (p / '.git').exists() and p not in seen] if CODE.is_dir() else seen


def remote_repo(path):
    url = agent.sh(['git', 'remote', 'get-url', 'origin'], cwd=path)
    m = re.search(r'github\.com[:/]([\w.-]+/[\w.-]+?)(?:\.git)?$', url.strip())
    return m.group(1) if m else ''


def commits(result_commit, texts, repo, window=None):
    """[(owner/repo, full sha, checkout)] for the result commit and every commit the transcript shows landing.
    A sha seen only in transcript text counts only if it was committed during the attempt (window), so a quoted
    earlier sha or a short-sha collision in another checkout is never attributed to this attempt."""
    wanted = []
    for c in re.split(r'[\s,]+', result_commit or ''):
        if '@' in c:
            r, s = c.split('@', 1)
            wanted.append((r, s))
        elif re.fullmatch(r'[0-9a-f]{7,40}', c):
            wanted.append((repo, c))
        elif (m := re.search(r'github\.com/([\w.-]+/[\w.-]+)/commit/([0-9a-f]{7,40})', c)):
            wanted.append((m.group(1), m.group(2)))
    for text in texts:
        for p in SHA_PATTERNS:
            wanted += [('?', s) for s in p.findall(text)]
    out, seen = [], set()
    blob = '\n'.join(texts)  # a transcript-only sha is looked up only in checkouts this attempt touched
    paths = [p for i, p in enumerate(checkouts(repo)) if i == 0 or str(p) in blob or f'/{p.name}' in blob]
    for r, short in wanted:
        for path in ([agent.repo_path(r)] if r != '?' else []) + paths:
            full = agent.sh(['git', 'rev-parse', '--verify', '-q', f'{short}^{{commit}}'], cwd=path).strip()
            if re.fullmatch(r'[0-9a-f]{40}', full):
                if r == '?' and window:
                    ts = agent.sh(['git', 'show', '-s', '--format=%ct', full], cwd=path).strip()
                    if not ts.isdigit() or not window[0] - 300 <= int(ts) <= window[1] + 300:
                        continue
                    r = ''
                if full not in seen:
                    seen.add(full)
                    out.append((remote_repo(path) or r or repo, full, path))
                break
    return out


def diff_section(found):
    lines, files, budget = [], [], MAX_PATCH
    for r, sha, path in found:
        url = f'https://github.com/{r}/commit/{sha}'
        stat = agent.sh(['git', 'show', '--stat', '--format=%H %s%n%an %aI', sha], cwd=path)
        names = agent.sh(['git', 'show', '--name-status', '--format=', sha], cwd=path).splitlines()
        files += [(r, sha, n) for n in names if n.strip()]
        patch = agent.sh(['git', 'show', '--format=', '--patch', sha], cwd=path, timeout=120)
        lines += [f'### [{r}@{sha[:10]}]({url})', fence(stat), '<details><summary>full patch</summary>', '',
                  fence(patch if len(patch) <= budget else patch[:max(budget, 0)] +
                        f'\n... [patch clipped here; the whole diff is at {url}]', 'diff'), '</details>', '']
        budget -= len(patch)
    return lines, files


# ---- the record ----------------------------------------------------------------------------------------

def labels(ref):
    if '#' not in ref:
        return []
    repo, n = ref.split('#')
    out = agent.sh(['gh', 'issue', 'view', n, '-R', repo, '--json', 'labels,state'], timeout=60)
    try:
        d = json.loads(out)
    except ValueError:
        return ['(labels unavailable: ' + out[:120] + ')']
    return [l['name'] for l in d.get('labels', [])] + [f"state: {d.get('state', '?').lower()}"]


def when(ts):
    return time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(ts)) if ts else 'running'


def dur(a):
    return f"{((a['ended'] or time.time()) - a['started']) / 60:.0f}m"


def record_path(ref, attempt_id):
    safe = re.sub(r'[^\w.#-]', '_', ref).replace('#', '/')
    return f'{safe}/attempt-{attempt_id}.md'


def render(db, attempt_id, account_cli=None, label_fn=labels):
    from . import accounts
    a = db.execute('SELECT * FROM attempts WHERE id=?', (attempt_id,)).fetchone()
    t = store.task(db, a['task_id'])
    all_attempts = db.execute('SELECT * FROM attempts WHERE task_id=? ORDER BY id', (t['id'],)).fetchall()
    n = [x['id'] for x in all_attempts].index(attempt_id) + 1
    cli = account_cli or accounts.table().get(a['account'], {}).get('cli') or \
        ('codex' if '"item.started"' in agent.tail(a['log_path'], 200000) else 'claude')
    evts, sources = events(a, t['ref'], cli)
    result = agent.parse_result(a['result_path'], a['log_path']) or {}
    texts = [b if isinstance(b, str) else json.dumps(b) for k, _, _, b in evts if k != 'user']
    found = commits(result.get('commit', ''), texts, t['repo'], (a['started'], a['ended'] or time.time()))
    diff_lines, files = diff_section(found)
    prs = sorted(set(PR_URL.findall('\n'.join(texts))))
    tools = [e for e in evts if e[0] == 'tool']
    lab = label_fn(t['ref'])
    md = [f"# {t['ref']}: {t['title']}", '',
          f"Attempt {n} of {len(all_attempts)} for this issue · runner attempt id {attempt_id} · agent `{a['account']}` ({cli})",
          f"Started {when(a['started'])} · ended {when(a['ended'])} · {dur(a)} · outcome **{a['outcome'] or 'running'}**",
          f"Summary: {redact(a['summary'])}", '',
          f"Labels now: {', '.join(lab) or 'none'}", '',
          '## Attempts on this issue', '', '| # | id | agent | outcome | started | took | summary |', '|---|---|---|---|---|---|---|']
    md += [f"| {i} | {x['id']} | {x['account']} | {x['outcome'] or 'running'} | {when(x['started'])} | {dur(x)} | "
           f"{redact(x['summary'])[:140].replace('|', '/').replace(chr(10), ' ')} |" for i, x in enumerate(all_attempts, 1)]
    md += ['', '## Agents and lanes that ran', ''] + [f'- {r}' for r in agents_ran(evts, a['account'])]
    md += ['', f'## Changes ({len(found)} commits, {len(files)} files)', '']
    md += [f'- {r}@{s[:10]}: `{f}`' for r, s, f in files] or ['- no commit found for this attempt']
    md += [f'- PR: {p}' for p in prs]
    md += [''] + diff_lines
    counts = {}
    for _, _, name, _ in tools:
        counts[name] = counts.get(name, 0) + 1
    md += [f'## Tool calls ({len(tools)})', '', ', '.join(f'{k} ×{v}' for k, v in sorted(counts.items(), key=lambda x: -x[1])) or 'none', '',
           '## Full transcript', '', 'Sources: ' + ', '.join(f'`{s}`' for s in sources), '']
    step = 0
    for kind, who, title, body in evts:
        tag = '' if who == 'main' else f' · {who}'
        if kind == 'tool':
            step += 1
            md += [f'**{step}. tool `{title}`**{tag}', fence(clip(json.dumps(body, indent=1, ensure_ascii=False)
                                                                  if not isinstance(body, str) else body), 'json')]
        elif kind == 'result':
            md += [f'<details><summary>{title}{tag}</summary>', '', fence(clip(body)), '</details>', '']
        elif kind == 'user':
            md += [f'<details><summary>prompt{tag}</summary>', '', fence(clip(body, 30000)), '</details>', '']
        else:
            md += [f'**{title}**{tag}:', '', redact(clip(body, 20000)), '']
    summary = {'ref': t['ref'], 'n': n, 'total': len(all_attempts), 'tools': len(tools), 'labels': lab,
               'agents': agents_ran(evts, a['account']), 'files': files, 'commits': [(r, s) for r, s, _ in found], 'prs': prs}
    return '\n'.join(md) + '\n', summary


# ---- publish -------------------------------------------------------------------------------------------

def git(*args, timeout=120):
    return subprocess.run(['git', *args], cwd=CLONE, capture_output=True, text=True, timeout=timeout)


def publish(rel, text, meta=None):
    """Commit the record into the private records repo; returns its GitHub URL."""
    CLONE.parent.mkdir(parents=True, exist_ok=True)
    with open(CLONE.parent / 'records.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if not (CLONE / '.git').is_dir():
            subprocess.run(['gh', 'repo', 'clone', RECORDS_REPO, str(CLONE)], capture_output=True, timeout=300, check=True)
        git('rebase', '--abort')  # the clone is ours alone: always start from the remote, never a half state
        if git('fetch', '-q', 'origin', 'main').returncode or git('reset', '-q', '--hard', 'origin/main').returncode:
            raise RuntimeError('records fetch failed')
        f = CLONE / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding='utf-8')
        f.with_suffix('.json').write_text(json.dumps(meta or {}), encoding='utf-8')
        git('add', rel, str(Path(rel).with_suffix('.json')))
        if git('diff', '--cached', '--quiet').returncode and git('commit', '-q', '-m', f'record {rel}').returncode:
            raise RuntimeError('records commit failed')
        for _ in range(3):
            if git('push', '-q', 'origin', 'HEAD:main').returncode == 0:
                break
            if git('pull', '-q', '--rebase', 'origin', 'main').returncode:
                git('rebase', '--abort')
        else:
            raise RuntimeError('records push failed')
    return f'https://github.com/{RECORDS_REPO}/blob/main/{rel}'


def comment_body(db, task_id, links, summary):
    rows = db.execute('SELECT * FROM attempts WHERE task_id=? ORDER BY id', (task_id,)).fetchall()
    out = [MARKER, '**Execution record** (the runner keeps this comment current after every attempt)', '',
           f"Attempts: {len(rows)} · labels: {', '.join(summary['labels']) or 'none'}", '',
           '| # | agent | outcome | started | took | tool calls | full transcript + diff |', '|---|---|---|---|---|---|---|']
    for i, x in enumerate(rows, 1):
        link = links.get(x['id'])
        tools = summary['tools'] if x['id'] == summary.get('attempt') else (link or {}).get('tools', '')
        out.append(f"| {i} | {x['account']} | {x['outcome'] or 'running'} | {when(x['started'])} | {dur(x)} | "
                   f"{tools} | {"[record](" + link['url'] + ")" if link else ''} |")
    out += ['', f"Latest attempt agents: {'; '.join(summary['agents'])}", '',
            f"Latest attempt changes ({len(summary['commits'])} commits, {len(summary['files'])} files):"]
    out += [f'- [{r}@{s[:10]}](https://github.com/{r}/commit/{s})' for r, s in summary['commits']]
    out += [f"  - `{f.replace(chr(9), ' ')}` ({s[:7]})" for _, s, f in summary['files'][:60]]
    if len(summary['files']) > 60:
        out.append(f"  - ... {len(summary['files']) - 60} more in the record")
    out += [f'- PR: {p}' for p in summary['prs']]
    return '\n'.join(out)[:60000]


def upsert_comment(ref, body):
    repo, n = ref.split('#')
    p = subprocess.run(['gh', 'api', '--paginate', f'repos/{repo}/issues/{n}/comments',
                        '--jq', f'.[] | select(.body | startswith("{MARKER}")) | .id'], capture_output=True, text=True, timeout=120)
    if p.returncode:  # a failed lookup must never post a second marker comment
        raise RuntimeError(f'comment lookup failed: {p.stderr[:200]}')
    ids = [i for i in p.stdout.split() if i.isdigit()]
    if ids:
        args = ['gh', 'api', '-X', 'PATCH', f'repos/{repo}/issues/comments/{ids[0]}', '-f', f'body={body}']
    else:
        args = ['gh', 'issue', 'comment', n, '-R', repo, '--body', body]
    if subprocess.run(args, capture_output=True, text=True, timeout=60).returncode:
        raise RuntimeError('comment write failed')


def links_of(db, task_id):
    """Records already pushed for this task's attempts (the clone holds them)."""
    t = store.task(db, task_id)
    out = {}
    for x in db.execute('SELECT id FROM attempts WHERE task_id=?', (task_id,)):
        rel = record_path(t['ref'], x['id'])
        if (CLONE / rel).is_file():
            try:
                tools = json.loads((CLONE / rel).with_suffix('.json').read_text()).get('tools', '')
            except (OSError, ValueError):
                tools = ''
            out[x['id']] = {'url': f'https://github.com/{RECORDS_REPO}/blob/main/{rel}', 'tools': tools}
    return out


def record(db, attempt_id, comment=True):
    a = db.execute('SELECT * FROM attempts WHERE id=?', (attempt_id,)).fetchone()
    t = store.task(db, a['task_id'])
    if not workspace.active(accounts.scope(t['repo'], dict(t))):
        return 'retired: workspace cutoff; publication skipped'
    text, summary = render(db, attempt_id)
    url = publish(record_path(t['ref'], attempt_id), text, {'tools': summary['tools'], 'commits': summary['commits']})
    summary['attempt'] = attempt_id
    newer = db.execute('SELECT 1 FROM attempts WHERE task_id=? AND id>? AND ended IS NOT NULL', (t['id'], attempt_id)).fetchone()
    if a['outcome'] == 'done' and not newer and '#' in t['ref']:  # labels state the current fact on a done issue
        stale = {'blocked', 'hold'} & set(summary['labels'])
        if stale:
            repo, n = t['ref'].split('#')
            agent.sh(['gh', 'issue', 'edit', n, '-R', repo, '--remove-label', ','.join(sorted(stale))], timeout=60)
            summary['labels'] = [l for l in summary['labels'] if l not in stale]
    if comment and not newer and '#' in t['ref']:  # only the newest attempt writes the comment, whatever finishes last
        with open(CLONE.parent / 'comment.lock', 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            upsert_comment(t['ref'], comment_body(db, t['id'], links_of(db, t['id']), summary))
    return url


def spawn(db, attempt_id):
    """Fire and forget from the loop; file-backed runner db only, never a test :memory: db."""
    a = db.execute('SELECT task_id FROM attempts WHERE id=?', (attempt_id,)).fetchone()
    t = store.task(db, a['task_id']) if a else None
    if t and not workspace.active(accounts.scope(t['repo'], dict(t))):
        return
    files = [r[2] for r in db.execute('PRAGMA database_list') if r[2]]
    if not files or Path(files[0]).resolve() != (store.HOME / 'runner.sqlite').resolve():
        return  # the serving runner's db only: a test db's attempt ids mean nothing to the recorder
    try:
        with open(store.HOME / 'records.log', 'ab') as log:
            subprocess.Popen([sys.executable, '-m', 'runner', 'record', str(attempt_id)], cwd=Path(__file__).parent.parent,
                             stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    except OSError:
        pass


def main(argv):
    db = store.connect()
    if argv[:1] == ['--task']:
        ids = [r['id'] for r in db.execute('SELECT a.id FROM attempts a JOIN tasks t ON t.id=a.task_id WHERE t.ref=? '
                                           'AND a.ended IS NOT NULL ORDER BY a.id', (argv[1],))]
    elif argv[:1] == ['--since-days']:
        since = time.time() - float(argv[1]) * 86400
        ids = [r['id'] for r in db.execute('SELECT id FROM attempts WHERE ended>? ORDER BY task_id, id', (since,))]
    else:
        ids = [int(x) for x in argv]
    rc = 0
    tasks = [db.execute('SELECT task_id FROM attempts WHERE id=?', (i,)).fetchone()[0] for i in ids]
    for k, i in enumerate(ids):  # the comment is written once, after the last attempt of each task, when backfilling
        last = k == len(ids) - 1 or tasks[k] != tasks[k + 1]
        try:
            print(i, record(db, i, comment=last), flush=True)
        except Exception as e:  # noqa: BLE001 - one bad record never stops the rest
            print(i, 'failed:', e, flush=True)
            rc = 1
    return rc
