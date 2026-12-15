"""See the work: GitHub issues -> tasks, plus each workspace's own intake (runner/workspace.py). Hash-deduped; requeued
on source change or on a reopen after the task finished.

The contract: every issue carries five fields, Do what / Done when / Who can do it / Deadline / Needs GUI session,
read from the GitHub issue form (### headings) or **bold** labels, falling back to frontmatter (kind, waits_on, done_when, deadline, owner)
until every intake repo has the form. Intake reads exactly one label, runner:off. Nothing is dropped: an issue it
cannot run gets a named state, and a rejection always posts its reason to the issue and gives the author a Needs
person task."""
import calendar, sqlite3, fnmatch, hashlib, json, re, subprocess, threading, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import dependencies, mode, triage, store, workspace

# Who can do it: the closed capability list, in this one place.
CAPABILITIES = ('lane', 'trusted-host', 'human', 'network', 'paid')
RUNS_IN_LANE = {'lane', 'network'}  # lanes have the network; paid spends money, which is a person's call
RUNNER_OFF = 'runner:off'
# Repos the runner never touches, by owner order (Aria, Dec 8 2026): tbs-gugumon
# is her dad's repo, out of scope entirely. Enforced here in intake, so no
# config entry or workspace can re-ingest it.
EXCLUDED_REPOS = frozenset({'thinking-brain-school/tbs-gugumon'})
CONTRACT_DEADLINE_S = 48 * 3600
# 'acceptance' is its own key: a v1 body carries its Done when as Acceptance checkboxes, but a v2 body carries an
# explicit ### Done when plus a ## Acceptance checklist; the explicit field wins in contract() so the two are never
# counted as two jobs (which would wrongly split the issue).
FIELDS = {'do what': 'do', 'done when': 'done_when', 'acceptance': 'acceptance', 'who can do it': 'who',
          'deadline': 'deadline', 'needs gui session': 'gui'}
_NAMES = '|'.join(sorted((re.escape(k) for k in FIELDS), key=len, reverse=True))
FIELD = re.compile(r'^ {0,3}(?:#{1,6}\s*(' + _NAMES + r')\s*:?\s*$|\*\*(' + _NAMES + r')\s*:?\s*\*\*\s*:?\s*(.*)$)', re.I)
HEADING = re.compile(r'^ {0,3}(?:#{1,6}\s+\S|\*\*[^*]+\*\*\s*:?\s*$|\*\*[^*]+:\*\*)')
NO_RESPONSE = '_no response_'  # what GitHub renders for an empty optional form field
ASK_LABEL = re.compile(r'^\*\*([^:]+):\*\*\s*(.*)$')
ASK_OPTION_ITEM = re.compile(r'^\d+[.)]\s+(.+?)\s*$')
ASK_BOLD = re.compile(r'\*\*')
ASK_NOTE_SECTIONS = ('Why', 'Origin', 'Surface of record')
ASK_NOTE_CAP = 2000  # same cap answer() uses for a decision note
ASK_OPTIONS_CAP = 4  # same cap lanes get (runner/agent.py)
ASK_FALLBACK = 'ask for the owner - answer in the host'
QUERY = """query($q:String!,$after:String){search(query:$q,type:ISSUE,first:50,after:$after){
 pageInfo{hasNextPage endCursor} nodes{... on Issue{number title body url repository{nameWithOwner} author{login}
 labels(first:20){nodes{name}}
 timelineItems(last:1,itemTypes:[REOPENED_EVENT]){nodes{... on ReopenedEvent{createdAt}}}}}}}"""
REPOSITORY_QUERY = """query($owner:String!,$name:String!,$after:String){repository(owner:$owner,name:$name){
 nameWithOwner issues(states:OPEN,first:50,after:$after,orderBy:{field:CREATED_AT,direction:DESC}){
 pageInfo{hasNextPage endCursor} nodes{number title body url repository{nameWithOwner} author{login}
 labels(first:20){nodes{name}}
 timelineItems(last:1,itemTypes:[REOPENED_EVENT]){nodes{... on ReopenedEvent{createdAt}}}}}}}"""



def digest(*parts):
    return hashlib.sha256('\x00'.join(parts).encode()).hexdigest()[:16]

# Dedupe-by-signature gate for issue filing (reliability item 4, nexus-office#1548):
# every filing path goes through file_once(). The signature is (repo, normalized
# title, normalized body); normalize() strips case, whitespace and numbers, so a
# retry with a new timestamp or attempt id still dedupes instead of filing again.
# The claim is recorded BEFORE the create runs (INSERT OR IGNORE on the UNIQUE
# signature), so two concurrent filers cannot both create: the loser sees the
# winner's pending claim, waits for its ref, and returns it instead of creating.
FILING_DEDUPE_WINDOW_S = 24 * 3600
_FILING_PENDING_TTL_S = 600  # a claim older than this with no ref is a dead creator; reclaim it
_FILING_WAIT_S = 30.0  # how long a loser waits for the winner's ref before giving up
_FILING_MIN_DISTINCT_TOKENS = 2  # a filing needs this many distinguishing words to be filed
# Words that carry no distinguishing content: a signature made only of these is a
# placeholder, never a key two distinct failures may share.
_FILING_GENERIC_WORDS = frozenset({
    'fail', 'failed', 'fails', 'failing', 'failure', 'failures', 'error', 'errors',
    'issue', 'issues', 'task', 'tasks', 'fix', 'fixes', 'fixed', 'fixing',
    'check', 'checks', 'checked', 'checking', 'test', 'tests', 'tested', 'testing',
    'run', 'runs', 'ran', 'running', 'broken', 'bug', 'bugs', 'problem', 'problems',
    'something', 'went', 'wrong', 'please', 'help', 'update', 'updates', 'updated',
    'updating', 'change', 'changes', 'changed', 'changing', 'make', 'makes', 'made',
    'done', 'todo', 'tbd', 'placeholder', 'placeholders', 'unknown', 'none', 'missing',
    'needed', 'required', 'general', 'generic', 'default', 'sample', 'thing', 'things',
    'stuff', 'again', 'still', 'also', 'just', 'very', 'really', 'much', 'many', 'more',
    'back', 'here', 'there', 'when', 'then', 'than', 'that', 'this', 'with', 'from',
    'into', 'about', 'after', 'before', 'over', 'under', 'lane', 'human', 'paid', 'user',
    'owner', 'route', 'do', 'what', 'who', 'can', 'the', 'and', 'for', 'are', 'was',
    'were', 'has', 'have', 'had', 'not', 'but', 'all', 'any', 'one', 'two', 'per', 'via',
    'its', 'his', 'her', 'our', 'your', 'their', 'them', 'they', 'she', 'him', 'you',
    'is', 'be', 'been', 'being', 'will', 'would', 'should', 'could', 'may', 'might',
    'must', 'shall', 'a', 'an', 'of', 'to', 'in', 'on', 'at', 'by', 'as', 'it', 'if',
    'or', 'so', 'no', 'yes',
})
FILING_SIGNATURES_SCHEMA = (
    'CREATE TABLE IF NOT EXISTS filing_signatures('
    'signature TEXT PRIMARY KEY, filed_ref TEXT NOT NULL, filed_at REAL NOT NULL)')
_FILING_IN_FLIGHT = threading.local()


def filing_signature(repo, title, body):
    """The filing key: (repo, normalized title, normalized body), hashed."""
    return digest(repo or '', store.normalize(title), store.normalize(body))


def _distinguishing_tokens(title, body):
    """Distinct content words in what the filing actually says: the title, the
    four contract field values, and the Layer 1 verbatim source quotes. Template
    scaffolding (headings, JSON keys, owner, notes) is never content, so it is
    not counted: a filing whose fields say nothing distinct has no tokens."""
    parts = [title or '']
    try:
        c = contract(title or '', body or '')
    except Exception:  # noqa: BLE001 - an unparseable body contributes only its title
        c = {'do': '', 'done_when': [], 'deadline_text': ''}
    parts.append(c.get('do') or '')
    parts.extend(c.get('done_when') or [])
    # Only the deadline's first line: form_fields appends any trailing body
    # text (a split trailer, a signature) to the last field, and that text is
    # template scaffolding, not the filing's content.
    deadline_lines = (c.get('deadline_text') or '').splitlines()
    parts.append(deadline_lines[0] if deadline_lines else '')
    for line in (body or '').splitlines():
        if line.strip().startswith('>'):
            parts.append(line.strip()[1:])
    words = re.findall(r'[a-z][a-z0-9]{2,}', store.normalize(' '.join(parts)))
    return {w for w in words if w not in _FILING_GENERIC_WORDS}


def _require_distinguishing_content(title, body):
    """Refuse a filing whose signature carries no distinguishing content: two
    distinct failures with only generic text must never collapse into one
    filing, and a placeholder must never suppress a real one."""
    if len(_distinguishing_tokens(title, body)) < _FILING_MIN_DISTINCT_TOKENS:
        raise ValueError('filing refused: signature carries no distinguishing content after '
                         'normalization (title and contract fields are only generic or placeholder '
                         'text); file the distinct failure with its real evidence instead')


def _ensure_filing_table(db):
    db.execute(FILING_SIGNATURES_SCHEMA)


def _commit(db):
    """Flush a gate write on connections that are not autocommit; a no-op on store.connect()."""
    try:
        db.commit()
    except Exception:  # noqa: BLE001 - autocommit connections have nothing to commit
        pass


def _wait_for_filing(db, sig, wait_s):
    """Ref of a pending claim once its creator records it, or None when the
    claim vanished (creator failed, claim released) or the wait expired."""
    deadline = time.time() + wait_s
    while True:
        row = db.execute('SELECT filed_ref FROM filing_signatures WHERE signature=?', (sig,)).fetchone()
        if row is None:
            return None
        if row[0]:
            return row[0]
        if time.time() >= deadline:
            return None
        time.sleep(0.05)


def _file_once_claimed(db, sig, create, *, log, wait_s):
    """Claim-then-create for one signature. The INSERT OR IGNORE is the atomic
    arbiter: of two concurrent claimers exactly one inserts the pending row."""
    for _ in range(4):
        now = time.time()
        row = db.execute('SELECT filed_ref, filed_at FROM filing_signatures WHERE signature=?',
                         (sig,)).fetchone()
        if row is not None and row[0]:
            if now - row[1] < FILING_DEDUPE_WINDOW_S:
                log(f'filing suppressed: duplicate of {row[0]} (signature {sig})')
                return row[0], True
            db.execute('DELETE FROM filing_signatures WHERE signature=?', (sig,))
            _commit(db)
            row = None
        if row is not None:  # pending claim, no ref yet
            if now - row[1] < _FILING_PENDING_TTL_S:
                ref = _wait_for_filing(db, sig, wait_s)
                if ref:
                    log(f'filing suppressed: duplicate of {ref} (signature {sig})')
                    return ref, True
                still = db.execute('SELECT 1 FROM filing_signatures WHERE signature=? AND filed_ref=?',
                                   (sig, '')).fetchone()
                if still:
                    raise RuntimeError(f'filing already in progress for signature {sig}; retry shortly')
                continue  # claim vanished: the creator failed; reclaim it
            db.execute('DELETE FROM filing_signatures WHERE signature=? AND filed_ref=?', (sig, ''))
            _commit(db)
            row = None
        claimed = db.execute('INSERT OR IGNORE INTO filing_signatures(signature, filed_ref, filed_at) '
                             'VALUES(?,?,?)', (sig, '', now))
        _commit(db)
        if claimed.rowcount == 1:
            break
        # Lost the INSERT race: the winner's row is there now; loop and read it.
    else:
        raise RuntimeError(f'filing gate could not claim signature {sig}')
    try:
        ref = create()
    except BaseException:
        db.execute('DELETE FROM filing_signatures WHERE signature=? AND filed_ref=?', (sig, ''))
        _commit(db)
        raise
    db.execute('UPDATE filing_signatures SET filed_ref=?, filed_at=? WHERE signature=? AND filed_ref=?',
               (ref, time.time(), sig, ''))
    _commit(db)
    return ref, False


def file_once(db, repo, title, body, create, *, log=print, wait_s=_FILING_WAIT_S):
    """File once per signature per 24h. Returns (ref, suppressed): the new ref
    when this call created, or the existing ref with suppressed=True when an
    identical filing already exists in the window. The claim happens before
    create() runs, so two concurrent filers cannot both create; a failed create
    releases its claim so a retry can file. A placeholder signature is refused,
    never recorded."""
    sig = filing_signature(repo, title, body)
    _require_distinguishing_content(title, body)
    in_flight = getattr(_FILING_IN_FLIGHT, 'sigs', None)
    if in_flight is None:
        in_flight = _FILING_IN_FLIGHT.sigs = set()
    if sig in in_flight:
        # Nested gate on the same thread (a gated filer calling a gated create
        # for the same filing): the outer claim already owns this signature;
        # run the create directly instead of waiting on ourselves.
        return create(), False
    in_flight.add(sig)
    try:
        _ensure_filing_table(db)
        return _file_once_claimed(db, sig, create, log=log, wait_s=wait_s)
    finally:
        in_flight.discard(sig)


def filing_receipt(db, repo, title, body):
    """The stored filing record for a signature, or None: the suppression receipt."""
    _ensure_filing_table(db)
    row = db.execute('SELECT signature, filed_ref, filed_at FROM filing_signatures WHERE signature=?',
                     (filing_signature(repo, title, body),)).fetchone()
    return None if row is None else {'signature': row[0], 'filed_ref': row[1], 'filed_at': row[2]}


def _lines(body):
    """Body lines outside fenced code and HTML comments: an example is never a field."""
    lines, fence = [], None
    for line in re.sub(r'<!--.*?(?:-->|\Z)', '', body or '', flags=re.S).splitlines():
        marker = re.match(r'^ {0,3}(`{3,}|~{3,})', line)
        if fence:
            if re.match(r'^ {0,3}' + re.escape(fence[0]) + '{' + str(len(fence)) + r',}\s*$', line):
                fence = None
            continue
        if marker:
            fence = marker.group(1)
            continue
        lines.append(line)
    return lines


def frontmatter(body):
    """{key: value} from a leading --- block (the interim before issue forms). waits_on may be a list."""
    lines = (body or '').lstrip('\ufeff').splitlines()
    if not lines or lines[0].strip() != '---':
        return {}, body or ''
    out, key = {}, None
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == '---':
            return out, '\n'.join(lines[i + 1:])
        item = re.match(r'^\s+-\s+(.*)$', line)
        if item and key:
            out[key] = ([out[key]] if isinstance(out[key], str) and out[key] else out[key] or []) + [item.group(1).strip()]
            continue
        m = re.match(r'^([A-Za-z_]+)\s*:\s*(.*)$', line)
        if m:
            key = m.group(1).lower()
            value = m.group(2).strip().strip('"\'')
            out[key] = [v.strip() for v in value[1:-1].split(',') if v.strip()] if value.startswith('[') else value
    return {}, body or ''


def form_fields(body):
    """{field: [text, ...]} for the issue-form / bold-label fields. Each occurrence is its own entry, so two
    Done when fields are two jobs; a checklist under one Done when is one job."""
    out, current = {}, None
    for line in _lines(body):
        m = FIELD.match(line)
        if m:
            current = FIELDS[(m.group(1) or m.group(2)).lower()]
            out.setdefault(current, []).append((m.group(3) or '').strip())
            continue
        if HEADING.match(line):
            current = None
            continue
        if current is not None and line.strip():
            text = out[current][-1]
            out[current][-1] = f'{text}\n{line.rstrip()}' if text else line.strip()
    return {k: [v for v in vs if v and v.lower() != NO_RESPONSE] for k, vs in out.items()}


def _escalate():
    from . import escalate
    return escalate


def contract(title, body, repo=''):
    """Four field values plus explicit Do/Who presence for classification. A missing Do what or Who can do
    it stays empty: it is never defaulted from the title or to 'lane', so classify() rejects the issue
    instead of dispatching invented work. Acceptance supplies legacy Done when; an embedded Deadline line
    is extracted from it. 'deadline' is epoch seconds or None; 'deadline_text' retains its written value."""
    meta, rest = frontmatter(body)
    form = form_fields(rest)
    done = (form.get('done_when') or form.get('acceptance')
            or ([meta['done_when']] if isinstance(meta.get('done_when'), str) and meta['done_when']
                else list(meta.get('done_when') or [])))
    who = ((form.get('who') or [''])[0] or meta.get('kind') or '').strip().lower()
    deadline_text = ((form.get('deadline') or [''])[0] or meta.get('deadline') or '').strip()
    embedded_deadlines = []
    def strip_deadline(text):
        kept = []
        for line in text.splitlines():
            m = re.match(r'^\s*(?:\*\*)?Deadline(?:\*\*)?\s*:\s*(.+?)\s*$', line, re.I)
            if m:
                embedded_deadlines.append(m[1])
            else:
                kept.append(line)
        return '\n'.join(kept).strip()
    done = [clean for text in done if (clean := strip_deadline(text))]
    # Explicit Done when wins, but v1 Acceptance may still supply the deadline.
    if form.get('done_when'):
        for text in form.get('acceptance') or []:
            strip_deadline(text)
    if not deadline_text and embedded_deadlines:
        deadline_text = embedded_deadlines[0]
    waits = meta.get('waits_on') or []
    waits = [waits] if isinstance(waits, str) else waits
    refs = dependencies.parse(rest, repo)
    for text in waits:
        for ref in dependencies.parse('Depends on: ' + text, repo):
            if ref not in refs:
                refs.append(ref)
    return {'do': (form.get('do') or [''])[0].strip(), 'done_when': done, 'who': who.split()[0] if who else '',
            'owner': _escalate().tim_to_caleb(meta.get('owner') or '', f'{title}\n{body}'), 'waits_on': refs, 'deadline': parse_deadline(deadline_text),
            'deadline_text': deadline_text, 'has_do': bool(form.get('do')),
            'has_who': bool(form.get('who') or meta.get('kind')),
            'gui': (form.get('gui') or [''])[0].strip(), 'has_gui': bool(form.get('gui'))}


STUDIO_TZ = ZoneInfo('America/Los_Angeles')  # the runner runs on the Studio; a bare date/time is Studio-local


def parse_deadline(text):
    """Epoch seconds for an ISO 8601 deadline, or None when missing or unparseable. Only the first non-empty line
    is the value: form_fields appends any trailing plain line (a Depends on, a signature) to the field, and that
    trailing text is not part of the deadline. A naive value is read as Studio-local time; an aware value is
    used as written."""
    lines = [line.strip() for line in (text or '').splitlines() if line.strip()]
    if not lines:
        return None
    try:
        when = datetime.fromisoformat(lines[0])
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=STUDIO_TZ)
    return when.timestamp()


def lane_default(c, title):
    """A missing or unknown Who becomes a lane and a missing Do what the title, everywhere intake reads a contract
    (classify, ingest, split children). Aria, Dec 12 2026: "the idea the concept of something being held or blocked
    is no longer an acceptable status. ever". Only an explicit human/paid Who still goes to a person."""
    if not c['has_who'] or c['who'] not in CAPABILITIES:
        c.update(who='lane', has_who=True)
    if not c['has_do']:
        c.update(do=title, has_do=True)
    return c


def classify(title, body, labels, repo=''):
    """(state, note): the one sort at the door. 'split' means more than one Done when (ingest splits it).

    Escalation ladder steps 6-7 run here first: a missing deadline is derived
    (due/drip date in the record, else the 48h cadence default), an unknown
    Who is mapped to the closest real capability, a missing Do what / Done
    when is derived from the record's own prose / Acceptance. Only a field
    no derivation can supply still parks -- and intake's gate (not this
    function) decides whether that park is a person at all.
    """
    if RUNNER_OFF in {l.lower() for l in labels}:
        return 'waiting', f'{RUNNER_OFF}: a person turned this off; removing the label releases it'
    from . import escalate
    c = lane_default(escalate.derived_contract(title, body, repo), title)
    if not c['done_when']:
        return store.NEEDS_PERSON, ('contract incomplete: no Done when field. Add "### Done when" (one observable '
                                    'release condition) to the issue, or frontmatter done_when:')
    # A derived deadline never parks: derived_contract always supplies one
    # (record date, else the cadence default), so this branch is unreachable
    # for ordinary bodies and is kept only as a guard.
    if c['deadline'] is None:
        return store.NEEDS_PERSON, ('contract incomplete: no Deadline field. Add "### Deadline" (an ISO date/time, '
                                    'set a bit early as buffer) to the issue, or frontmatter deadline:')
    # Strict before branching: a missing Do what or Who can do it (or an unknown capability) is rejected
    # here, before the split decision and before any trusted-host return, so no path can dispatch
    # defaulted fields.
    # A missing or unknown Who defaults to a lane and a missing Do what to the title (Aria, Dec 12 2026: "the idea
    # the concept of something being held or blocked is no longer an acceptable status. ever"). A form field
    # absent is never a reason to park; only an explicit human/paid Who still goes to a person.
    if c['who'] not in RUNS_IN_LANE and c['who'] != 'trusted-host':
        return store.NEEDS_PERSON, f"Who can do it: {c['who']}; a person does this, never a lane"
    if len(c['done_when']) > 1:
        return 'split', f"{len(c['done_when'])} Done when fields: one child issue each"
    if c['who'] == 'trusted-host':
        return 'waiting', 'trusted-host: ' + c['done_when'][0]
    if c['waits_on']:
        return 'waiting', 'waits on ' + ', '.join(c['waits_on'])
    derived = [s for f, _v, s in c['derivations'] if f == 'Deadline']
    if derived:
        # Deadlines are required (Aria 2026-12-11): a deadline-less issue is never queued as if it had one.
        return 'ready', DERIVED_DEADLINE_NOTE + derived[0]
    return 'ready', ''


DERIVED_DEADLINE_NOTE = 'deadline derived, not set on the issue: '


class _CreationIssueRecord:
    """The canonical validator plus the runner's creation rule: a new issue must carry the v2 five-field
    template (a Layer 1 source_record and a Layer 2 instruction). Classic v1 records stay readable and
    renderable through the underlying module, but they never authorize a new creation: a legacy record
    with five manually supplied headings is still a legacy record, not a new contract."""

    def __init__(self, module):
        self._module = module

    def __getattr__(self, name):
        return getattr(self._module, name)

    def validate(self, record):
        record = self._module.validate(record)
        if 'source_record' not in record or 'instruction' not in record:
            raise ValueError('creation requires the v2 four-field template: a Layer 1 source_record and a '
                             'Layer 2 instruction; a classic record cannot authorize a new issue')
        return record

    def extract(self, body):
        return self.validate(self._module.extract(body))


def issue_validator():
    """Load the canonical validator lazily; missing policy fails closed before creation."""
    import importlib.util
    path = Path.home() / 'VaultsInternal/.claude/skills/vaults-issue-writing/scripts/issue_record.py'
    try:
        spec = importlib.util.spec_from_file_location('runner_creation_issue_record', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except (OSError, ImportError) as error:
        raise ValueError(f'canonical issue validator unavailable: {path}') from error
    return _CreationIssueRecord(module)


def validate_creation(title, body, repo=''):
    """All creation roads require canonical JSON and a complete four-field contract."""
    if not isinstance(title, str) or not title.strip() or not isinstance(body, str):
        raise ValueError('creation requires a non-empty title and text body')
    record = issue_validator().extract(body)
    if record['title'] != title:
        raise ValueError('creation title differs from canonical JSON')
    lines = _lines(body)
    for name in ('Do what', 'Done when', 'Who can do it', 'Deadline', 'Needs GUI session'):
        if not any(re.fullmatch(r'###\s+' + re.escape(name) + r'\s*', line, re.I) for line in lines):
            raise ValueError('creation requires ### ' + name)
    c = contract(title, body, repo)
    state, reason = classify(title, body, [], repo)
    # Creation validates the contract, not dispatch eligibility: dependencies and
    # trusted-host/person capabilities are valid issues that must never enter a lane.
    # A GUI session is part of the contract since 2026-12-09: a headless lane cannot
    # read the login keychain, so a task that needs it must say so or the runner
    # picks the wrong lane. The heading must carry a yes/no answer.
    gui_word = (c.get('gui') or '').strip().split()[0].lower() if (c.get('gui') or '').strip() else ''
    if (not c['has_do'] or not c['has_who'] or len(c['done_when']) != 1
            or c['deadline'] is None or c['who'] not in CAPABILITIES or gui_word not in ('yes', 'no')):
        raise ValueError(f'creation contract is {state}: {reason}')
    if 'instruction' in record:
        import html
        ins = record['instruction']
        for actual, expected in ((c['do'], ins['do_what']), (c['done_when'][0], ins['done_when']),
                                 (c['who'], ins['who_can_do_it'])):
            if html.unescape(actual).strip() != expected.strip():
                raise ValueError('creation fields differ from canonical JSON instruction')
        if c['deadline'] != parse_deadline(record['deadline']):
            raise ValueError('creation deadline differs from canonical JSON')
        # The heading and the JSON agree on yes/no; the reason lives in the JSON.
        gui_word = (c.get('gui') or '').strip().split()[0].lower() if (c.get('gui') or '').strip() else ''
        if gui_word != ins['needs_gui_session'].strip().split()[0].lower():
            raise ValueError('creation GUI session differs from canonical JSON instruction')
    return record


def runnable(title, body):
    """True when an issue carries a Done when (a split child or a watchdog filing must)."""
    return bool(contract(title, body)['done_when'])


def file_watchdog(repo, title, body, filer, log=print, db=None):
    """A watchdog files only an issue that passes the full creation contract: canonical vaults.issue/v1 JSON
    with all four fields (Do what, Done when, Who can do it, Deadline). A body without Done when or
    Deadline is logged, never filed; a body with them that fails validate_creation raises before any write,
    exactly like GitHub.create, so a watchdog can never file a plain-text issue (nexus-office#1554-#1557
    class). The filing goes through the dedupe gate before the filer runs."""
    c = contract(title, body, repo)
    if not c['done_when']:
        log(f'watchdog filing not filed (no Done when): {repo}: {title}')
        return None
    if c['deadline'] is None:
        log(f'watchdog filing not filed (no Deadline): {repo}: {title}')
        return None
    validate_creation(title, body, repo)
    own_db = db is None
    db = db if db is not None else store.connect()
    try:
        ref, _suppressed = file_once(db, repo, title, body, lambda: filer(repo, title, body), log=log)
        return ref
    finally:
        if own_db:
            db.close()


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
    filed Nov 26 as plain paragraphs rendered as 'ask for the owner - answer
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
                                'author': (n.get('author') or {}).get('login') or '',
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


class GitHub:
    """The intake's outbound writes: a rejection reason, split children, the parent's close."""

    @staticmethod
    def comment(ref, text):
        repo, n = ref.split('#')
        subprocess.run(['gh', 'issue', 'comment', n, '-R', repo, '--body', text], capture_output=True, text=True,
                       timeout=60, check=True)

    @staticmethod
    def create(repo, title, body, db=None, run=None):
        validate_creation(title, body, repo)
        own_db = db is None
        db = db if db is not None else store.connect()
        try:
            def _create():
                out = (run or subprocess.run)(
                    ['gh', 'issue', 'create', '-R', repo, '--title', title, '--body', body],
                    capture_output=True, text=True, timeout=60, check=True).stdout
                return f"{repo}#{out.strip().rstrip('/').rsplit('/', 1)[-1]}"
            ref, _suppressed = file_once(db, repo, title, body, _create)
            return ref
        finally:
            if own_db:
                db.close()

    @staticmethod
    def find_child(repo, parent_ref, done_when):
        """Ref of an already-created split child, or None. Lists issues (never the lagging search index)
        for the deterministic split marker, so a create that was accepted remotely but whose response was
        lost is reconciled instead of duplicated."""
        marker = split_marker(parent_ref, done_when)
        page = 1
        while True:
            out = subprocess.run(['gh', 'api', f'repos/{repo}/issues?state=all&per_page=100&page={page}'],
                                 capture_output=True, text=True, timeout=60, check=True).stdout
            issues = json.loads(out)
            for issue in issues:
                if not issue.get('pull_request') and marker in (issue.get('body') or ''):
                    return f"{repo}#{issue['number']}"
            if len(issues) < 100:
                return None
            page += 1

    @staticmethod
    def close(ref, text):
        repo, n = ref.split('#')
        subprocess.run(['gh', 'issue', 'close', n, '-R', repo, '--comment', text], capture_output=True, text=True,
                       timeout=60, check=True)


class Recorder:
    """Writes for an injected (test or host) source: recorded, never sent.

    With a db, create() dedupes exactly like GitHub.create: one record per
    signature per 24h, the second call returning the existing ref. Without a
    db (a bare test double) it records every call, as before."""

    def __init__(self, db=None):
        self.comments, self.created, self.closed = [], [], []
        self._db = db

    def comment(self, ref, text):
        self.comments.append((ref, text))

    def create(self, repo, title, body):
        validate_creation(title, body, repo)
        if self._db is None:
            self.created.append((repo, title, body))
            return f'{repo}#new{len(self.created)}'

        def _create():
            self.created.append((repo, title, body))
            return f'{repo}#new{len(self.created)}'
        ref, _suppressed = file_once(self._db, repo, title, body, _create)
        return ref

    def find_child(self, repo, parent_ref, done_when):
        marker = split_marker(parent_ref, done_when)
        for i, (r, _title, body) in enumerate(self.created, 1):
            if r == repo and marker in body:
                return f'{repo}#new{i}'
        return None

    def close(self, ref, text):
        self.closed.append((ref, text))


def split_marker(parent_ref, done_when):
    """Deterministic marker for one split child: the retry reconciliation key."""
    return f'<!-- runner.split/v1:{digest(parent_ref, done_when)} -->'


def canonical_body(record, requests, fields, trailer=''):
    """Render a generated canonical issue body: the Layer 1 source record (verbatim) first, then the
    canonical JSON fence (which carries the source_record ahead of the engineered fields), then the
    Layer 2 engineered instruction (the five ### fields). The source record precedes the instruction in
    the body as written, and the body passes validate_creation when the record agrees with the fields."""
    import html
    issue_validator().validate(record)
    encoded = json.dumps(record, ensure_ascii=False, indent=2)
    fence = '`' * max(3, max((len(x) for x in re.findall(r'`+', encoded)), default=0) + 1)
    parts = ['## Layer 1 - Source record (verbatim)', '']
    for request in requests:
        parts += ['Source: ' + html.escape(request['source'], quote=False), '']
        parts += ['> ' + html.escape(line, quote=False) for line in request['text'].split('\n')]
        parts += ['', '']
    parts += ['<details>', '<summary>Canonical JSON (edit this through issue_record.py)</summary>', '',
              '<!-- vaults.issue/v1 -->', fence + 'json', encoded, fence, '<!-- /vaults.issue/v1 -->', '',
              '</details>', '', '## Layer 2 - Engineered instruction', '']
    for name, value in fields:
        parts += [f'### {name}', '', value, '']
    if trailer:
        parts += [trailer, '']
    return '\n'.join(parts)


def child(parent, c, done_when):
    """(title, body) of one split child: a job title and the five fields as the issue form renders them. The child
    inherits the parent's deadline as written, so it is not rejected for a missing Deadline on its first intake.
    The body is source-first: the verbatim Layer 1 source record, then the canonical JSON (with the
    Layer 1 source_record ahead of the Layer 2 instruction), then the engineered fields."""
    first = ' '.join(done_when.split())
    title = f"{c['do']} — done when {first[:120]}"
    deadline = next((line.strip() for line in c['deadline_text'].splitlines() if line.strip()), '')
    # The child runs in the same lane context as its parent: a parent that needs
    # a GUI session produces a child that needs one too.
    parent_gui_yes = bool((c.get('gui') or '').strip()) and (c.get('gui') or '').strip().split()[0].lower() == 'yes'
    gui_value = ('yes - inherited from parent ' + parent + ': the child runs in the same lane context as the parent task'
                 if parent_gui_yes else
                 'no - split child runs in a headless lane; no keychain or screen needed')
    record = {
        'schema': 'vaults.issue/v1', 'title': title, 'owner': c.get('owner') or store.OWNER,
        'goal': c['do'], 'deadline': deadline,
        'source_record': {'layer': 1, 'requests': [
            {'text': c['do'], 'source': parent + ': Do what'},
            {'text': done_when, 'source': parent + ': Done when'}]},
        'instruction': {'layer': 2, 'note': 'One release condition split from the parent contract.',
                        'do_what': c['do'], 'done_when': done_when, 'who_can_do_it': c['who'],
                        'deadline': deadline, 'non_goals': [], 'key_files': [],
                        'constraints': [], 'prior_work': [parent], 'route': parent.split('#')[0],
                        'simplify': 'Keep one Done when per issue.',
                        'example': done_when, 'known_failure_modes': [],
                        'needs_gui_session': gui_value},
        'interpretation': 'Split the parent contract into one observable release condition.',
        'acceptance': [{'text': done_when, 'done': False}], 'dependencies': [],
        'artifacts': [], 'evidence': [parent], 'never_contains': ['Invented parent requests.']}
    body = canonical_body(record, record['source_record']['requests'],
                          [('Do what', c['do']), ('Done when', done_when), ('Who can do it', c['who']),
                           ('Needs GUI session', gui_value), ('Deadline', c['deadline_text'])],
                          trailer='Split from ' + parent + ' by the runner (one Done when per issue).\n\n'
                                  + split_marker(parent, done_when))
    return title, body


def _create_split_child(write, repo, parent_ref, c, done_when):
    """Create one split child, reconciling an ambiguous create instead of duplicating it: a create that
    was accepted remotely but whose response was lost leaves a child carrying the deterministic split
    marker, and the retry finds that child (by receipt, by a pre-create marker check, or by reconciling
    the failed call) instead of filing a second one."""
    find = getattr(write, 'find_child', None)
    if callable(find):
        existing = find(repo, parent_ref, done_when)
        if existing:
            return existing
    try:
        return write.create(repo, *child(parent_ref, c, done_when))
    except Exception:
        if callable(find):
            existing = find(repo, parent_ref, done_when)
            if existing:
                return existing
        raise


def ingest(db, cfg, gh=github_issues, write=None):
    """Returns counts of new/changed tasks. A source that fails is reported, never read as empty. Every open issue
    gets a named state; none is dropped. write: outbound GitHub writes, real only when the source is real."""
    write = write or (GitHub if gh is github_issues else Recorder(db))
    counts = {'new': 0, 'changed': 0, 'reopened': 0, 'rejected': 0, 'split': 0, 'errors': []}

    def put(source, ref, title, body, repo, labels=(), reopened_at=0, author=''):
        prior = store.task_by_ref(db, ref)
        deadline_stop = prior is not None and prior['state'] == store.NEEDS_PERSON and prior['note'] == triage.NO_DEADLINE_NOTE
        effective_body = body
        if deadline_stop and prior['deadline'] and contract(title, body, repo)['deadline'] is None:
            due = datetime.fromtimestamp(prior['deadline'], STUDIO_TZ).isoformat()
            effective_body += f'\n\n### Deadline\n\n{due}\n'
        state, note = classify(title, effective_body, labels, repo)
        from . import escalate
        c = lane_default(escalate.derived_contract(title, effective_body, repo), title)
        options = None
        if repo.lower() in triage.ASK_ONLY_REPOS:
            # Ask-only repo: every issue is a question for the owner, never executable work. The note (explanation
            # sections) and options (numbered Options, max 4) come from the body (hub template).
            note, options = parse_ask_body(body)
            state, note = store.NEEDS_PERSON, note or ASK_FALLBACK
        elif state == 'split':
            if source == 'github' and not db.execute("SELECT 1 FROM tasks WHERE ref=? AND note LIKE 'split into %'",
                                                     (ref,)).fetchone():
                children = []
                for d in c['done_when']:
                    saved = db.execute('SELECT child_ref FROM split_children WHERE parent_ref=? AND done_when=?',
                                       (ref, d)).fetchone()
                    if saved:
                        child_ref = saved['child_ref']
                    else:
                        child_ref = _create_split_child(write, repo, ref, c, d)
                        # Autocommit each receipt before the next external create can fail.
                        db.execute('INSERT INTO split_children(parent_ref,done_when,child_ref) VALUES(?,?,?)',
                                   (ref, d, child_ref))
                    children.append(child_ref)
                note = 'split into ' + ', '.join('#' + r.split('#')[-1] for r in children)
                write.close(ref, note)
                counts['split'] += 1
                store.upsert(db, source, ref, title, digest(title, body), repo, 'done', note, size=len(body))
            return
        h = digest(title, body, RUNNER_OFF if RUNNER_OFF in {l.lower() for l in labels} else '')
        r = store.upsert(db, source, ref, title, h, repo, state, note, size=len(body), reopened_at=reopened_at,
                         options=options)
        dependencies.replace(db, ref, c['waits_on'])
        row = store.task_by_ref(db, ref)
        if c['who']:
            # B3: persist the contract capability so pick()/start() refuse a non-lane
            # contract whatever its state history; a person requeue cannot launder a
            # trusted-host/human/paid task into a lane. Only set, never clear: a stale
            # non-empty value fails closed, and intake corrects it on the next cycle.
            db.execute('UPDATE tasks SET who=? WHERE id=?', (c['who'], row['id']))
        gated_owner = None
        if state == store.NEEDS_PERSON and options is None:
            # Escalation ladder gate: a contract park is a person only for the
            # emergency set (step 11, Aria) or when Aria cannot handle it
            # (step 12, Tim/Jihyun/Caleb). Otherwise it waits for the record
            # to gain the missing field; a source edit requeues it.
            state, note, gated_owner = escalate.intake_gate(db, row, title, effective_body, note)
            store.set_state(db, row['id'], state, note)
            if gated_owner:
                db.execute('UPDATE tasks SET owner=? WHERE id=?', (gated_owner, row['id']))
            row = store.task_by_ref(db, ref)
        if deadline_stop and row['state'] == store.NEEDS_PERSON and state == 'ready' and c['deadline'] is not None:
            store.set_state(db, row['id'], 'ready', note)
            row = store.task_by_ref(db, ref)
            r = r or 'changed'
        if r and note.startswith(('contract incomplete', 'unknown capability')):
            # A contract park counts as rejected whether the gate left it
            # waiting or sent it to a person: the issue cannot run as written.
            # A waiting park still belongs to its author (48h to complete the
            # contract); a park the gate sent to Aria / Tim / Jihyun / Caleb
            # keeps the gate's owner and only gains an answer deadline.
            counts['rejected'] += 1
            if state == 'waiting':
                db.execute('UPDATE tasks SET owner=?, deadline=? WHERE id=?',
                           (author or store.OWNER, time.time() + CONTRACT_DEADLINE_S, row['id']))
            elif state == store.NEEDS_PERSON and not row['deadline']:
                db.execute('UPDATE tasks SET deadline=? WHERE id=?',
                           (time.time() + CONTRACT_DEADLINE_S, row['id']))
        elif r and state == store.NEEDS_PERSON and options is None and not gated_owner:
            db.execute('UPDATE tasks SET owner=? WHERE id=?', (c['owner'] or author or store.OWNER, row['id']))
        if r and state == 'waiting' and note.startswith('trusted-host: '):
            from . import trusted_host
            # The check is the Done when (the note), never Context prose: fleet-mcp#54 ran a doc placeholder.
            done_when = note[len('trusted-host: '):]
            found = trusted_host.match(done_when)
            if found:
                trusted_host.enqueue(db, row['id'], found, trusted_host.not_before(done_when))
            else:
                # Tag names stay out of the note: 'keychain-read' alone tripped the identity emergency.
                note = 'trusted-host named, but no closed check is named in the issue: name the check in Done when'
                # Ladder step 10 (verify another way) has nothing to verify
                # with; the gate decides whether this is a person at all.
                state, note, _owner = escalate.intake_gate(db, row, title, body, note,
                                                           {'no_host_check': True})
                store.set_state(db, row['id'], state, note)
                if state == 'waiting':
                    db.execute('UPDATE tasks SET owner=?, deadline=? WHERE id=?',
                               (author or store.OWNER, time.time() + CONTRACT_DEADLINE_S, row['id']))
        if c['deadline'] is not None and state in ('ready', 'waiting'):
            # The work's own due date, from the contract; the queue orders by it (earliest deadline first).
            # A derived deadline is only ever written once: an explicit deadline in the body always wins,
            # otherwise a stored deadline stands. Writing the 48h cadence default on every ingest would
            # push the due date forward forever and clobber backfilled deadlines (ladder step 6 derives
            # a missing field; it must not rewrite a present one).
            explicit = contract(title, effective_body, repo)['deadline'] is not None
            stored = db.execute('SELECT deadline FROM tasks WHERE id=?', (row['id'],)).fetchone()[0]
            # A bump from the Office (nexus-office client/office_queue.py) moved this deadline within its tier; it
            # stands until the issue's own deadline changes (Aria, Dec 10 2026: bump items up easily).
            try:
                bumped = db.execute('SELECT 1 FROM queue_bumps WHERE task_id=? AND source_deadline=?',
                                    (row['id'], c['deadline'])).fetchone()
            except sqlite3.OperationalError:
                bumped = None
            if (explicit or not stored) and not bumped:
                db.execute('UPDATE tasks SET deadline=? WHERE id=?', (c['deadline'], row['id']))
        contract_park = note.startswith(('contract incomplete', 'unknown capability'))
        if source == 'github' and options is None and row['state'] == state and row['note'] == note \
                and (state == store.NEEDS_PERSON or contract_park) \
                and store.comment_once(db, row['id'], 'intake', note):
            # A rejection with no posted reason is impossible: the reason goes to the issue once per change.
            # A waiting contract park posts too -- its author has to see what is missing to fix it.
            try:
                write.comment(ref, f'The runner cannot run this issue yet.\n\n{note}\n\n'
                                   + (f'@{author}: please complete the contract within 48 hours.' if author else ''))
            except Exception as e:  # noqa: BLE001 - the state is still named; the post retries on the next change
                db.execute('DELETE FROM state_comments WHERE task_id=?', (row['id'],))
                counts['errors'].append(f'{ref}: reason not posted: {e}')
        if r is None and options is not None and row['state'] == store.NEEDS_PERSON:
            # Self-heal an ask row whose note/options drifted from its body; not a state transition.
            try:
                stored = json.loads(row['options'] or '[]')
            except ValueError:
                stored = None
            if row['note'] != note or stored != options:
                db.execute('UPDATE tasks SET note=?, options=? WHERE ref=?', (note, json.dumps(options), ref))
        line = mode.decide(title, body, labels, repo=repo)['line']
        db.execute('UPDATE tasks SET triage=? WHERE ref=?', (line, ref))
        if r:
            counts[r] += 1

    try:
        open_refs = set()
        repos = [r for r in list(cfg['repos']) + workspace.collect('INTAKE')
                 if r.lower() not in EXCLUDED_REPOS]
        for i in gh(repos):
            ref = f"{i['repo']}#{i['number']}"
            open_refs.add(ref)
            if i['repo'].lower() in EXCLUDED_REPOS:
                continue
            if matches(i['repo'], repos):
                try:
                    put('github', ref, i['title'], i['body'], i['repo'], i['labels'], i.get('reopened_at', 0),
                        i.get('author', ''))
                except Exception as e:  # noqa: BLE001 - preserve partial receipts and continue this source
                    counts['errors'].append(f'{ref}: {e}')
        counts['deleted'] = store.retire_missing(db, 'github', open_refs)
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
