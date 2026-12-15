"""See the work: GitHub issues -> tasks, plus each workspace's own intake (runner/workspace.py). Hash-deduped; requeued on source change or on a reopen after the task finished."""
import calendar, fnmatch, hashlib, json, re, subprocess, time
from pathlib import Path

from . import dependencies, mode, triage, store, workspace

# hold = a reason not to do it; blocked = waits on someone.
HOLD_LABELS = {'hold', 'blocked', 'wontfix', 'duplicate',
               'parked', 'roadmap', 'needs-aria', 'on-hold', 'waiting on aria', 'waiting on human'}  # legacy, repos not yet relabelled
# H0.5/H0.6: policy copy, a first-of-its-kind mechanism, or a message in a human's name waits for Aria.
NEEDS_ARIA_TITLE = re.compile(r'pricing|refund|\bpause\b|cancell?ation|new (engine|repo|deploy path)|'
                              r'(message|email|dm|reply) (to )?(families|parents|customers|the client)', re.I)
HOLD_TITLE = re.compile(r'on hold|paused|not scheduled|not tower work|human checklist|waiting on', re.I)
ACCEPTANCE = re.compile(r'^#+\s*(acceptance|done when)\b|^\*\*done when\*\*', re.I | re.M)
ASK_LABEL = re.compile(r'^\*\*([^:]+):\*\*\s*(.*)$')
ASK_OPTION_ITEM = re.compile(r'^\d+[.)]\s+(.+?)\s*$')
ASK_BOLD = re.compile(r'\*\*')
ASK_NOTE_SECTIONS = ('Why', 'Origin', 'Surface of record')
ASK_NOTE_CAP = 2000  # same cap answer() uses for a decision note
ASK_OPTIONS_CAP = 4  # same cap lanes get (runner/agent.py)
EPIC_TITLE = re.compile(r'expansion|\+\d+ lessons|backlog|roadmap|every (remaining )?lesson|L\d+-L\d+', re.I)
EPIC_LABELS = {'tracking', 'epic'}
CHECKBOX = re.compile(r'^\s*[-*]\s*\[ \]', re.M)
QUERY = """query($q:String!,$after:String){search(query:$q,type:ISSUE,first:50,after:$after){
 pageInfo{hasNextPage endCursor} nodes{... on Issue{number title body url repository{nameWithOwner}
 labels(first:20){nodes{name}}
 timelineItems(last:1,itemTypes:[REOPENED_EVENT]){nodes{... on ReopenedEvent{createdAt}}}}}}}"""
REPOSITORY_QUERY = """query($owner:String!,$name:String!,$after:String){repository(owner:$owner,name:$name){
 nameWithOwner issues(states:OPEN,first:50,after:$after,orderBy:{field:CREATED_AT,direction:DESC}){
 pageInfo{hasNextPage endCursor} nodes{number title body url repository{nameWithOwner}
 labels(first:20){nodes{name}}
 timelineItems(last:1,itemTypes:[REOPENED_EVENT]){nodes{... on ReopenedEvent{createdAt}}}}}}}"""



def digest(*parts):
    return hashlib.sha256('\x00'.join(parts).encode()).hexdigest()[:16]


def has_acceptance(body):
    return bool(ACCEPTANCE.search(body or '')) and bool(CHECKBOX.search(body or ''))


def drop_reason(title, body, labels):
    labels = {l.lower() for l in labels}
    held = sorted(labels & HOLD_LABELS)
    if held:
        return 'hold label: ' + ', '.join(held)
    if HOLD_TITLE.search(title):
        return 'hold title'
    if not ACCEPTANCE.search(body or ''):
        return 'missing Acceptance / Done when heading'
    if not CHECKBOX.search(body or ''):
        return 'missing unchecked checkbox'
    return None


def classify(title, body, labels):
    """(state, note) for a source item, or None when it is not eligible work."""
    labels = {l.lower() for l in labels}
    if drop_reason(title, body, labels):
        return None
    # Split only explicit programs; a long checklist is still one job (11-15: 8 splits made ~110 children).
    if labels & EPIC_LABELS or EPIC_TITLE.search(title):
        return 'queued', 'needs-split: program-sized issue; the runner splits it into small child issues'
    if NEEDS_ARIA_TITLE.search(title):
        return 'blocked', 'blocked on Aria: H0.5/H0.6 class (policy copy, new mechanism, or message to a human)'
    return 'queued', ''


def _ask_sections(body):
    """{label: text} for the hub template's **Label:** sections. A heading
    (## Acceptance) ends a section; blank lines inside one are skipped."""
    sections, current = {}, None
    for line in (body or '').splitlines():
        m = ASK_LABEL.match(line)
        if m:
            current = m.group(1).strip()
            sections[current] = ASK_BOLD.sub('', m.group(2)).strip()
            continue
        if line.startswith('#'):
            current = None
            continue
        if current is not None and line.strip():
            text = ASK_BOLD.sub('', line).strip()
            sections[current] = f"{sections[current]}\n{text}" if sections[current] else text
    return sections


def _first_paragraph(body):
    """First text block of a body, for a non-template ask body: the text
    before the first heading, HTML comments stripped, capped. A body
    filed without the hub template still renders its actual content in
    Office instead of the generic fallback (regression: muse-asks #75-82
    filed Nov 26 as plain paragraphs rendered as 'ask for Aria - answer
    in Office' with no context)."""
    lines = []
    for line in (body or '').splitlines():
        if line.strip().startswith('#'):
            break
        line = re.sub(r'<!--.*?-->', '', line).strip()
        if line:
            lines.append(line)
    return ' '.join(lines)[:ASK_NOTE_CAP] or None


def parse_ask_body(body):
    """(note, options) for an ask-only issue body (hub template).

    note = the explanation sections (Why + Origin + Surface of record),
    labeled, capped at ASK_NOTE_CAP -- the whole explanation as written,
    not a summary. Falls back to the one-liner when no explanation
    section exists, then to the body's first paragraph (a non-template
    body still shows its actual content, never a blank card), else None.
    options = the numbered list under
    **Options:**, capped at ASK_OPTIONS_CAP -- the label, not the first
    numbered list (a body may carry decoy lists above it).
    """
    sections = _ask_sections(body)
    parts = [f"{label}: {sections[label]}" for label in ASK_NOTE_SECTIONS if sections.get(label)]
    note = '\n\n'.join(parts)[:ASK_NOTE_CAP] or sections.get('In one line') or _first_paragraph(body) or None
    options = []
    for line in sections.get('Options', '').splitlines():
        m = ASK_OPTION_ITEM.match(line)
        if m:
            options.append(m.group(1).strip())
    return note, options[:ASK_OPTIONS_CAP]


def matches(repo, patterns):
    return any(fnmatch.fnmatch(repo.lower(), p.lower()) for p in patterns)


def github_issues(patterns, run=subprocess.run):
    """Read exact repositories directly; org wildcards retain scoped search."""
    out = []
    for p in patterns:
        wildcard = p.endswith('/*')
        scope = f'org:{p[:-2]}' if wildcard else f'repo:{p}'
        after = None
        while True:
            if wildcard:
                args = ['gh', 'api', 'graphql', '-f', f'query={QUERY}', '-f', f'q=is:issue is:open {scope}']
            else:
                owner, name = p.split('/', 1)
                args = ['gh', 'api', 'graphql', '-f', f'query={REPOSITORY_QUERY}',
                        '-f', f'owner={owner}', '-f', f'name={name}']
            if after:
                args += ['-f', f'after={after}']
            proc = run(args, capture_output=True, text=True, timeout=120)
            if proc.returncode:
                raise RuntimeError(f'github source {scope}: {proc.stderr[-300:]}')
            payload = json.loads(proc.stdout)
            if payload.get('errors'):
                raise RuntimeError(f'github source {scope}: ' + str(payload['errors']))
            data = payload['data']
            if wildcard:
                page = data['search']
            else:
                repository = data['repository']
                if repository is None:
                    raise RuntimeError(f'github repository {p} is inaccessible')
                page = repository['issues']
            for n in page['nodes']:
                if n:
                    out.append({'repo': n['repository']['nameWithOwner'], 'number': n['number'], 'title': n['title'],
                                'body': n['body'] or '', 'labels': [l['name'] for l in n['labels']['nodes']],
                                'reopened_at': reopened_at(n)})
            if not page['pageInfo']['hasNextPage']:
                break
            after = page['pageInfo']['endCursor']
    return out


def reopened_at(node):
    """Epoch of the issue's latest reopen, 0 if never reopened."""
    ev = ((node.get('timelineItems') or {}).get('nodes') or [None])[-1]
    if not ev or not ev.get('createdAt'):
        return 0
    return calendar.timegm(time.strptime(ev['createdAt'][:19], '%Y-%m-%dT%H:%M:%S'))


def ingest(db, cfg, gh=github_issues):
    """Returns counts of new/changed tasks. A source that fails is reported, never read as empty."""
    counts = {'new': 0, 'changed': 0, 'reopened': 0, 'errors': []}

    def put(source, ref, title, body, repo, labels=(), reopened_at=0):
        c = classify(title, body, labels)
        if c is None:
            return
        options = None
        if repo.lower() in triage.ASK_ONLY_REPOS:
            # Ask-only repo: every issue is a question for Aria, never executable
            # work -- ingest directly as blocked so no lane ever picks it up.
            # The note (explanation sections) and options (numbered Options,
            # max 4) come from the body (hub template), so the ask renders in
            # Office like a lane-blocked task instead of a stub.
            note, options = parse_ask_body(body)
            c = ('blocked', note or 'ask for Aria - answer in Office')
        r = store.upsert(db, source, ref, title, digest(title, body, ','.join(sorted(labels))), repo, *c, size=len(body),
                         reopened_at=reopened_at, options=options)
        dependencies.replace(db, ref, dependencies.parse(body, repo))
        if r is None and options is not None:
            # Self-heal: a row ingested before this parsing existed (or drifted
            # since) gets its note + options refreshed from the body even when
            # the body hash is unchanged. Blocked rows only: an answered
            # (queued) task keeps its owner-decision note. `updated` is
            # untouched: a data correction is not a state transition.
            row = db.execute('SELECT state, note, options FROM tasks WHERE ref=?', (ref,)).fetchone()
            if row and row['state'] == 'blocked':
                try:
                    stored = json.loads(row['options'] or '[]')
                except ValueError:
                    stored = None
                if row['note'] != c[1] or stored != options:
                    db.execute('UPDATE tasks SET note=?, options=? WHERE ref=?', (c[1], json.dumps(options), ref))
        prio, why = triage.classify(title, body, labels, repo, source)
        line = mode.decide(title, body, labels, prio, why, repo=repo)['line']
        db.execute('UPDATE tasks SET priority=?, prio_reason=?, triage=? WHERE ref=?', (prio, why, line, ref))
        if r:
            counts[r] += 1

    skip = set(cfg.get('skip', []))
    try:
        open_refs = set()
        dropped = {}
        repos = list(cfg['repos']) + workspace.collect('INTAKE')
        for i in gh(repos):
            ref = f"{i['repo']}#{i['number']}"
            open_refs.add(ref)
            if ref not in skip and matches(i['repo'], repos):
                reason = drop_reason(i['title'], i['body'], i['labels'])
                if reason:
                    dropped[ref] = reason
                put('github', ref, i['title'], i['body'], i['repo'], i['labels'], i.get('reopened_at', 0))
        store.replace_dropped(db, dropped)
        counts['dropped'] = len(dropped)
        counts['retired'] = store.retire_missing(db, 'github', open_refs - skip)
    except Exception as e:  # noqa: BLE001 - reported in status, next tick retries
        counts['errors'].append(f'github: {e}')
    for w in workspace.load():
        if workspace.active(w) and hasattr(w, 'ingest'):
            try:
                extra = w.ingest(db, cfg) or {}
                counts['errors'] += extra.pop('errors', [])
                counts.update(extra)
            except Exception as e:  # noqa: BLE001 - reported, next tick retries
                counts['errors'].append(f'{w.NAME}: {e}')
    dependencies.refresh(db)
    return counts
