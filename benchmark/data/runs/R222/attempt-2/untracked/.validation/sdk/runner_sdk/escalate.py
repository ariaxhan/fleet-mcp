"""Emergency-only escalation ladder (Aria, Dec 8 2026).

Aria's words: do literally everything possible to do the task; only escalate
to her when there is absolutely no other choice, like it should be an
emergency. If agents have the option to say "needs a human", they default to
it out of over-caution and the work never gets done.

The ladder, in order. Every step must be attempted or proven inapplicable
for that task before the next one, and the ladder record must show the walk:

 1. Run it as written, in the right lane.
 2. Retry it, in case the failure was transient.
 3. Try the other provider (Claude vs Codex).
 4. Try a different approach (split it, simplify it, reframe it).
 5. Route it to the lane that can do it (network lane, trusted-host lane).
 6. Fill in what is missing by deriving it from the record (issue, related
    issues, repo history, filing source).
 7. Fix the Who by mapping an unknown value to the closest real capability.
 8. Re-check what it is waiting on (the dependency may have cleared; a cycle
    may have a stale link to break).
 9. Wait for the date, then run (date plus check).
10. Verify another way (host check, another lane, another source).
11. Human (Aria) -- only if nothing above works, and only for the emergency
    set: money out, a contract or commitment, speaking in her voice or
    sending as her, an irreversible action, an identity/security/privacy
    decision, information that exists nowhere except in her head, or a hold
    she placed that only she can lift.
12. Tim, Jihyun, or Caleb -- only if Aria cannot handle it. They are even
    later than she is: nothing is ever sent to them before Aria sees it
    (Aria correction, Dec 8 2026). Step 12 fires only when the blocker names
    one of them as the resolver, i.e. Aria cannot handle it herself.

History this is built from (AgentDB recall, Dec 8 2026):
- Dec 1 retry-spin fix: body-change requeue reset attempt counts and
  defeated the circuit breaker (5 batch issues looped to attempts 276-506).
  The fix capped the spin but left needs-human as the terminal state -- it
  fixed looping, not parking. So fix-based release here is PROBE-based, not
  edit-based: a source edit alone never releases a spent budget (see
  probe_fix); only evidence the named cause is now fixed does, and only
  once per (task, body, probe).
- Dec 1 batch never-hold/block: a narrow TBS-batches-only exemption, deleted
  in v2 slice 3. The general pattern (the runner inventing a hold/block
  gate) was never addressed -- this module is the general answer.
- Sep 3 preference + Foundation pattern: "never ask Aria to choose routine
  next steps" and "human approval gates removed; decompose ambiguous work
  and structurally refuse only money, client-main, Aria-voice,
  unrecoverable-delete". That precedent is implemented here as the
  emergency predicate, not as a comment.
- Reliability work (runner-sdk ac8ff80): fingerprint-gated wake + persistent
  budget fixed WAKE looping, not the PARKING decision.
- v2 3-strike stop: protects against infinite loops but strands the task --
  nothing re-checks whether the cause is fixed, and only a person release
  re-tries it. probe_fix() + release_on_fix() change that.

Every parking site must call decide() (or intake_gate() at intake) before
transitioning a task to needs-human. A task reaches step 11 only when steps
1-10 are exhausted or proven inapplicable for it, and step 12 only when
Aria cannot handle it.
"""
import re
import time

# ---------------------------------------------------------------------------
# The emergency set (step 11). Reuses loop.human_gate's patterns (password /
# credential / keychain, pricing / refund, in the user's name / voice,
# physical device, user must) and extends them to the full emergency set
# Aria named. Kept here, not imported from loop, so intake / triage /
# dependencies can use it without a loop import cycle.
# ---------------------------------------------------------------------------
MONEY = re.compile(
    r'\b(pay|payment|purchase|refund|pricing|price|cost|invoice|charge|spend|'
    r'money|billing (charge|payment|out))\b', re.I)
CONTRACT = re.compile(
    r'\b(commitment|agree(ment|d)? to|promise to|legal(ly)? binding|terms of service)\b'
    r'|\b(sign\w*|approv\w*|execut\w*|enter into)\b[^.\n]{0,40}\bcontract\b'
    r'|\bcontract\b[^.\n]{0,40}\b(sign\w*|signature)\b', re.I)
VOICE = re.compile(
    r"in (the )?user'?s? (name|voice)|send(ing)? as (aria|her|the user)|"
    r"speak(ing)? (for|as) (aria|her|the user)|post as (aria|her)|"
    r"in aria'?s (name|voice)|as aria\b", re.I)
IRREVERSIBLE = re.compile(
    r'\b(irreversible|cannot be undone|unrecoverable|permanently delete|'
    r'delete (forever|permanently)|drop (table|database)|truncate|'
    r'publish (to production|live)|wipe|destroy)\b', re.I)
IDENTITY = re.compile(
    r'\b(password|credential|keychain|secret|api key|token|auth|'
    r'pii|personal data|privacy|security|access (grant|granting)|'
    r'identity|face id|2fa|two-factor|sign-in|log ?in as|'
    r'only (aria|the user|she) (knows|can|could)|in (her|the user\'?s?) head|'
    r'user must|only user|aria must)\b', re.I)
HOLD_BY_ARIA = re.compile(
    r'\b(hold (she|aria) placed|aria (paused|stopped|held) this|'
    r'runner:off)\b', re.I)

EMERGENCY_PATTERNS = (
    ('money out', MONEY),
    ('contract or commitment', CONTRACT),
    ('speaking in her voice or sending as her', VOICE),
    ('irreversible action', IRREVERSIBLE),
    ('identity/security/privacy decision', IDENTITY),
    ('hold she placed that only she can lift', HOLD_BY_ARIA),
)

# Information that exists nowhere except in her head is its own emergency
# reason when the text says so explicitly; the IDENTITY pattern above covers
# the "only she knows / in her head" phrasings.
ONLY_IN_HEAD = re.compile(
    r'\b(only (aria|she|the user) knows|exists nowhere|in (her|aria\'?s) head|'
    r'only in (her|aria\'?s) (head|mind))\b', re.I)


def classify_emergency(text):
    """The emergency reason a blocker belongs to, or None.

    Text is the blocker / note / summary. Returns e.g. 'money out' or None.
    A non-emergency blocker never reaches step 11, however stuck it is.
    """
    text = text or ''
    if ONLY_IN_HEAD.search(text):
        return 'information that exists nowhere except in her head'
    for reason, pattern in EMERGENCY_PATTERNS:
        if pattern.search(text):
            return reason
    return None


# ---------------------------------------------------------------------------
# Step 12: Tim / Jihyun / Caleb -- only if Aria cannot handle it.
# ---------------------------------------------------------------------------
OTHERS = ('tim', 'jihyun', 'caleb')
_OTHER_RESOLVER = re.compile(
    r'\b(waits? on|needs?|waiting for|ask|reply from|decision (?:by|from|of)|'
    r'review by|sign-?off (?:by|from)|approval (?:by|from))\b'
    r'[^.\n]{0,80}\b(tim|jihyun|caleb)\b', re.I)


_TIM_PRODUCTS = re.compile(r'superpower|mommy', re.I)


def tim_to_caleb(person, text=''):
    """Tim's work goes to Caleb unless it is SuperPowerAI or MommyAI (Aria, Dec 12 2026 15:51 PT: anything not
    SuperPowerAI/MommyAI goes to Caleb)."""
    if (person or '').strip().lower() == 'tim' and not _TIM_PRODUCTS.search(text or ''):
        return 'caleb'
    return person


def route_others(text, owner=''):
    """The non-Aria person who alone can resolve this, or None.

    Aria cannot handle it only when the blocker names Tim, Jihyun, or Caleb
    as the resolver (waits on Tim's reply, needs Jihyun's decision, ...), or
    the task owner already is one of them. A passing mention does not route.
    """
    if (owner or '').strip().lower() in OTHERS:
        return tim_to_caleb((owner or '').strip().lower(), text)
    m = _OTHER_RESOLVER.search(text or '')
    return tim_to_caleb(m.group(2).lower(), text) if m else None


# ---------------------------------------------------------------------------
# Step 7: fix the Who by mapping an unknown value to the closest real
# capability. Closed list lives in intake.CAPABILITIES.
# ---------------------------------------------------------------------------
_WHO_MAP = {
    'lane.': 'lane', 'lanes': 'lane', 'agent': 'lane', 'agents': 'lane',
    'engine': 'lane', 'nexus': 'lane', 'modelmind': 'lane',
    'claude': 'lane', 'codex': 'lane', 'llm': 'lane', 'ai': 'lane',
    'person': 'human', 'people': 'human', 'aria': 'human',
    'tim': 'human', 'jihyun': 'human', 'caleb': 'human',
    'host': 'trusted-host', 'trusted_host': 'trusted-host',
    'trustedhost': 'trusted-host', 'trusted': 'trusted-host',
    'homeclass': 'lane', 'superpowerai': 'lane', 'mommyai': 'lane',
    'littlehello': 'lane', 'homeworship': 'lane',
    'paid': 'paid', 'network': 'network', 'human': 'human',
    'lane': 'lane', 'trusted-host': 'trusted-host',
}


def map_who(raw):
    """Closest real capability for a Who value, or None when unmappable."""
    if raw is None:
        return None
    value = str(raw).strip().lower()
    if not value:
        return None
    if value in _WHO_MAP:
        return _WHO_MAP[value]
    first = re.split(r'[\s,;/|]+', value)[0].strip(' .')
    if first in _WHO_MAP:
        return _WHO_MAP[first]
    if first.startswith('lane'):
        return 'lane'
    if 'trusted' in value and 'host' in value:
        return 'trusted-host'
    return None


# ---------------------------------------------------------------------------
# Step 6: derive missing fields from the record.
# ---------------------------------------------------------------------------
CADENCE_DEFAULT_S = 48 * 3600  # repo cadence default for a missing deadline
_DATE_RE = re.compile(r'\b(\d{4}-\d{2}-\d{2})(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?\b')
_MONTH_RE = re.compile(
    r'\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+(\d{1,2})(?:,?\s+(\d{4}))?\b', re.I)
_MONTHS = {m: i + 1 for i, m in enumerate(
    ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}
_DUE_RE = re.compile(r'\b(due|drip|deadline|by|until|on)\b[^.\n]{0,40}?(\d{4}-\d{2}-\d{2})', re.I)


def derive_deadline(text, now=None):
    """(epoch, source): a date found in the record, else the cadence default.

    Sources in order: an explicit due/drip/deadline date, any ISO date, a
    month-name date, then the repo cadence default (48h from now). A missing
    deadline is therefore derivable, never a park by itself.
    """
    from datetime import datetime
    from zoneinfo import ZoneInfo
    now = time.time() if now is None else now
    text = text or ''
    m = _DUE_RE.search(text)
    if m:
        try:
            return datetime.fromisoformat(m.group(2)).replace(
                tzinfo=ZoneInfo('America/Los_Angeles')).timestamp(), 'due/drip date in the record'
        except ValueError:
            pass
    m = _DATE_RE.search(text)
    if m:
        try:
            when = datetime.fromisoformat(m.group(1))
            return when.replace(tzinfo=ZoneInfo('America/Los_Angeles')).timestamp(), 'date in the record'
        except ValueError:
            pass
    m = _MONTH_RE.search(text)
    if m:
        from datetime import datetime as _dt
        year = int(m.group(3)) if m.group(3) else _dt.fromtimestamp(now).year
        try:
            when = _dt(year, _MONTHS[m.group(1).lower()[:3]], int(m.group(2)), tzinfo=ZoneInfo('America/Los_Angeles'))
            return when.timestamp(), 'date in the record'
        except ValueError:
            pass
    return now + CADENCE_DEFAULT_S, 'repo cadence default (48h)'


def derive_done_when(title, body):
    """A Done when derived from the record, or None.

    Acceptance checkboxes are the source (intake.contract already reads
    them); otherwise the title itself, when it states an observable outcome.
    """
    from . import intake as _intake
    c = _intake.contract(title or '', body or '')
    if c['done_when']:
        return c['done_when'][0], 'Acceptance / Done when in the record'
    title = (title or '').strip()
    if len(title) >= 8:
        return title, 'title as the observable outcome'
    return None, None


_FIELD_HEADING = re.compile(r'^ {0,3}(?:#{1,6}\s+\S|\*\*[^*]+:?\*\*)', re.I)


def derive_do(body):
    """A Do what derived from the record's own prose, or None.

    The first prose phrase outside any ### field section and outside
    frontmatter -- a phrase (8+ chars with a space), never a bare word or
    placeholder. Done when / Acceptance content is never borrowed as Do.
    """
    in_frontmatter = False
    seen_frontmatter = False
    in_field = False
    for line in (body or '').splitlines():
        stripped = line.strip()
        if not seen_frontmatter and stripped == '---':
            in_frontmatter, seen_frontmatter = True, True
            continue
        if in_frontmatter:
            if stripped == '---':
                in_frontmatter = False
            continue
        if _FIELD_HEADING.match(line):
            in_field = True
            continue
        if not stripped:
            continue
        if in_field:
            continue
        if stripped.startswith(('Depends on', 'waits on', '- [ ]', '- [x]')):
            continue
        if len(stripped) >= 8 and ' ' in stripped:
            return stripped, 'prose in the record'
    return None, None


def derived_contract(title, body, repo=''):
    """intake.contract plus step 6/7 derivations.

    Pure (no DB): the contract as the runner will run it. Returns the
    contract dict with 'derivations' -- a list of (field, value, source) --
    so callers can record what was derived and from where. intake.contract
    itself is untouched: its tests pin the underived values.
    """
    from . import intake as _intake
    c = _intake.contract(title, body, repo)
    derivations = []
    if c['deadline'] is None:
        epoch, source = derive_deadline((title or '') + '\n' + (body or ''))
        c['deadline'] = epoch
        c['deadline_text'] = c['deadline_text'] or ''
        derivations.append(('Deadline', epoch, source))
    raw_who = c['who']
    if raw_who and raw_who not in _intake.CAPABILITIES:
        mapped = map_who(raw_who)
        if mapped:
            c['who'] = mapped
            derivations.append(('Who can do it', mapped, f"mapped unknown Who {raw_who!r}"))
    if not c['has_do']:
        do, source = derive_do(body)
        if do:
            c['do'] = do
            c['has_do'] = True
            derivations.append(('Do what', do, source))
    if not c['done_when']:
        done, source = derive_done_when(title, body)
        if done:
            c['done_when'] = [done]
            derivations.append(('Done when', done, source))
    c['derivations'] = derivations
    return c


# ---------------------------------------------------------------------------
# The ladder record: durable, per task, steps in order with results.
# ---------------------------------------------------------------------------
STEPS = (
    (1, 'run as written, in the right lane'),
    (2, 'retry (transient failure)'),
    (3, 'other provider (Claude vs Codex)'),
    (4, 'different approach (split / simplify / reframe)'),
    (5, 'route to the lane that can do it'),
    (6, 'derive the missing piece from the record'),
    (7, 'fix the Who by mapping to the closest real capability'),
    (8, 're-check what it is waiting on'),
    (9, 'wait for the date, then run'),
    (10, 'verify another way'),
    (11, 'Human (Aria) -- emergency set only'),
    (12, 'Tim / Jihyun / Caleb -- only if Aria cannot handle it'),
)
_STEP_NAME = dict(STEPS)


def ensure(db):
    db.execute('CREATE TABLE IF NOT EXISTS escalation_ladder('
               'id INTEGER PRIMARY KEY, task_ref TEXT NOT NULL, step INTEGER NOT NULL, '
               'result TEXT NOT NULL, detail TEXT NOT NULL DEFAULT \'\', at REAL NOT NULL)')


def record_step(db, ref, step, result, detail=''):
    """One ladder step, in order. result: tried | inapplicable | done | parked.
    An identical step recorded within the last 60s is one walk, not two:
    a finish and its three-strikes notice decide the same blocker twice in
    one tick, and the record must show one walk."""
    ensure(db)
    row = db.execute('SELECT result, detail, at FROM escalation_ladder WHERE task_ref=? AND step=? '
                     'ORDER BY id DESC LIMIT 1', (ref, step)).fetchone()
    if row and row[0] == result and row[1] == (detail or '') and time.time() - row[2] < 60:
        return
    db.execute('INSERT INTO escalation_ladder(task_ref,step,result,detail,at) VALUES(?,?,?,?,?)',
               (ref, step, result, detail or '', time.time()))


def steps_for(db, ref):
    ensure(db)
    return [{'step': r[0], 'result': r[1], 'detail': r[2], 'at': r[3]}
            for r in db.execute('SELECT step,result,detail,at FROM escalation_ladder '
                               'WHERE task_ref=? ORDER BY id', (ref,)).fetchall()]


def already_recorded(db, ref, step, detail=''):
    ensure(db)
    row = db.execute('SELECT 1 FROM escalation_ladder WHERE task_ref=? AND step=? AND detail=?',
                     (ref, step, detail or '')).fetchone()
    return row is not None


def walked_recently(db, ref, seconds=3600):
    """True when this task walked the ladder within the window: wake_holds
    rechecks a stuck wait every tick, and must not re-walk (and re-record)
    the ladder on every pass."""
    ensure(db)
    row = db.execute('SELECT MAX(at) FROM escalation_ladder WHERE task_ref=?', (ref,)).fetchone()
    return bool(row and row[0] and time.time() - row[0] < seconds)


def walk_summary(db, ref):
    """The ladder-walk proof: every step, in order, with its result."""
    lines = []
    for s in steps_for(db, ref):
        lines.append(f"step {s['step']} ({_STEP_NAME.get(s['step'], '?')}): "
                     f"{s['result']}" + (f" -- {s['detail']}" if s['detail'] else ''))
    return '\n'.join(lines)


# ---------------------------------------------------------------------------
# Fix-based budget release (step 8 / the 3-strike fix): a stopped task is
# re-triable when its blocker is fixed. Probe-based only -- a source edit
# alone never releases a spent budget (Dec 1 retry-spin fix, preserved:
# test_budget_source_edit_cannot_dispatch).
# ---------------------------------------------------------------------------
_DEP_REF = re.compile(r'(?<![\w/.-])([\w.-]+/[\w.-]+)?#(\d+)')
_FILE_REF = re.compile(r'[\w./-]*\.(?:py|js|ts|json|yaml|yml|md|txt|sh)\b')


def probe_fix(db, task, extra_probes=()):
    """Probe name when the named cause of the last failure is now fixed.

    Built-in probes (DB only, no filesystem): a dependency ref named in the
    last failure summary whose task is now done. extra_probes: callables
    returning (name, ok) or a truthy value, e.g. a host check that a named
    credential / file now exists. Returns the probe name, or None.
    A release is recorded once per (task, body_hash, probe), so the same fix
    can never spin the task.
    """
    from . import store
    ensure(db)
    ref = task['ref'] if isinstance(task, dict) else task['ref']
    if not store.budget_spent(db, ref):
        return None
    last = store.last_attempt(db, task['id']) if isinstance(task, dict) and task.get('id') else None
    summary = (last or {}).get('summary') or (task.get('note') if isinstance(task, dict) else '') or ''
    probes = []
    for repo, num in _DEP_REF.findall(summary):
        dep = f"{repo or task.get('repo', '')}#{num}".lower()
        row = db.execute('SELECT state FROM tasks WHERE lower(ref)=?', (dep,)).fetchone()
        if row and row[0] == 'done':
            probes.append(f'dependency {dep} is now done')
    for probe in extra_probes or ():
        try:
            got = probe() if callable(probe) else probe
        except Exception:
            continue
        if isinstance(got, tuple) and len(got) == 2 and got[1]:
            probes.append(str(got[0]))
        elif got:
            probes.append(str(got))
    body_hash = task.get('body_hash', '') if isinstance(task, dict) else ''
    for name in probes:
        row = db.execute('SELECT 1 FROM fix_releases WHERE ref=? AND body_hash=? AND probe=?',
                         (ref, body_hash, name)).fetchone()
        if row:
            continue
        store.clear_failure_budget(db, task['id'])
        db.execute('INSERT INTO fix_releases(ref,body_hash,probe,at) VALUES(?,?,?,?)',
                   (ref, body_hash, name, time.time()))
        record_step(db, ref, 8, 'done', f'blocker fixed: {name}; failure budget released')
        if isinstance(task, dict) and task.get('state') in ('waiting', 'needs-human'):
            store.set_state(db, task['id'], 'ready',
                            f'blocker fixed: {name}; failure budget released, retrying')
        return name
    return None


# ---------------------------------------------------------------------------
# The gate: every parking site calls decide() before needs-human.
# ---------------------------------------------------------------------------
def decide(db, task, blocker='', context=None):
    """Walk the ladder for one task and return the decision.

    task: dict-like row (ref, id, title, repo, who, owner, note, body_hash).
    blocker: the failure / blocker text. context: optional dict with
      budget_spent, alt_provider (bool), splittable (bool), body, title,
      dep_refs, date_text, host_check (matched trusted-host check or None),
      derived (list of derivations already applied), who_raw, who_mapped,
      explicit_person (bool: the contract explicitly asks a person),
      no_retry (bool: a verification/wait path that must never retry).
    Returns {'action': 'retry'|'route'|'ready'|'waiting'|'aria'|'others',
             'person': 'user'|'tim'|'jihyun'|'caleb'|None,
             'reason': str, 'emergency': str|None}.
    The walk is recorded in escalation_ladder, steps 1-12 in order; steps
    proven inapplicable for this task are recorded as inapplicable, never
    silently skipped. 'waiting' is the terminal for a non-emergency task
    whose ladder is exhausted: a self-heal lane is dispatched to remove the
    blocker, the task is re-triable when fixed (probe_fix), it never parks to a person.
    """
    from . import intake as _intake
    ctx = context or {}
    ref = task['ref']
    title = ctx.get('title') or (task.get('title') if isinstance(task, dict) else '') or ''
    body = ctx.get('body') or ''
    text = f"{title}\n{body}\n{blocker}\n{task.get('note', '') if isinstance(task, dict) else ''}"
    who_raw = ctx.get('who_raw') or (task.get('who') if isinstance(task, dict) else '') or ''
    who_mapped = ctx.get('who_mapped') or map_who(who_raw)
    budget_spent = bool(ctx.get('budget_spent'))
    # A park that is really about a person -- an emergency, or the issue
    # explicitly asking a person ('human'/'paid' Who) -- is never resolved
    # by retrying: steps 2-4 record inapplicable for it and the walk
    # continues to step 11. A verification/wait path (no_retry) likewise
    # never retries: the task waits instead.
    # Only the blocker itself is classified. The title, body and prior note are context: an issue that merely
    # mentions a cost, a token or auth (or a note that already says 'emergency') parked as a false step-11
    # emergency (nexus-office#1215/#1468/#1537, fleet-mcp#29, Dec 9).
    _emergency = classify_emergency(blocker)
    _person_park = bool(_emergency) or (bool(ctx.get('explicit_person')) and who_mapped == 'human') \
        or who_mapped == 'paid'
    _no_retry = bool(ctx.get('no_retry'))

    # 1. Run it as written, in the right lane.
    if who_mapped in _intake.RUNS_IN_LANE:
        record_step(db, ref, 1, 'tried', f'ran as written on a {who_mapped} lane')
    elif who_mapped == 'trusted-host':
        record_step(db, ref, 1, 'inapplicable', 'trusted-host work never runs in a lane')
    else:
        record_step(db, ref, 1, 'tried', f'Who {who_raw!r} is not lane-runnable; routing (step 5) decides')

    # 2. Retry, in case the failure was transient.
    if _person_park or _no_retry:
        record_step(db, ref, 2, 'inapplicable',
                    'a person park / verification wait is not resolved by retrying')
    elif not budget_spent:
        record_step(db, ref, 2, 'done', 'retry available: budget not spent')
        return {'action': 'retry', 'person': None,
                'reason': 'retry: failure may be transient; budget not spent', 'emergency': None}
    else:
        record_step(db, ref, 2, 'tried', 'retries exhausted: failure budget spent')

    # 3. Try the other provider (Claude vs Codex).
    if _person_park or _no_retry:
        record_step(db, ref, 3, 'inapplicable',
                    'a person park / verification wait is not resolved by switching provider')
    elif ctx.get('alt_provider'):
        record_step(db, ref, 3, 'done', 'other provider available for the next attempt')
        return {'action': 'retry', 'person': None,
                'reason': 'retry on the other provider (Claude vs Codex)', 'emergency': None}
    else:
        record_step(db, ref, 3, 'inapplicable', 'no other provider available in this scope')

    # 4. Try a different approach (split it, simplify it, reframe it).
    if _person_park or _no_retry:
        record_step(db, ref, 4, 'inapplicable',
                    'a person park / verification wait is not resolved by reframing')
    elif ctx.get('splittable'):
        record_step(db, ref, 4, 'done', 'splittable: split into smaller attempts')
        return {'action': 'retry', 'person': None,
                'reason': 'split into smaller attempts and retry', 'emergency': None}
    else:
        record_step(db, ref, 4, 'tried',
                    'no split available (single Done when); a simplified re-attempt was the retry above')

    # 5. Route it to the lane that can do it. Routing cannot supply a
    # missing contract field: a contract-incomplete park falls through to
    # derivation (step 6) instead of routing to any lane.
    _missing_field = re.search(r'no (Do what|Done when|Who can do it|Deadline) field|unknown capability',
                               blocker or '')
    if _missing_field:
        record_step(db, ref, 5, 'inapplicable',
                    'contract incomplete: routing cannot supply the missing field')
    elif who_mapped in _intake.RUNS_IN_LANE:
        record_step(db, ref, 5, 'inapplicable', 'already on a lane that can do it')
    elif who_mapped == 'trusted-host' and ctx.get('no_host_check'):
        record_step(db, ref, 5, 'tried', 'trusted-host named but no runnable check found')
    elif who_mapped == 'trusted-host':
        record_step(db, ref, 5, 'done', 'trusted-host lane owns the check')
        return {'action': 'route', 'person': None,
                'reason': 'route to the trusted-host lane', 'emergency': None}
    elif who_mapped == 'network':
        record_step(db, ref, 5, 'done', 'network lane owns it')
        return {'action': 'route', 'person': None,
                'reason': 'route to the network lane', 'emergency': None}
    else:
        record_step(db, ref, 5, 'tried', f'no lane can do Who {who_raw!r}')

    # 6. Fill in what is missing by deriving it from the record. A derivation
    # only resolves the park when it supplies the field the park is about:
    # a derived deadline does not release a missing-Do-what park.
    derived = ctx.get('derived') or []
    _missing = re.search(r'no (Do what|Done when|Who can do it|Deadline) field|unknown capability',
                         blocker or '')
    _missing_field = 'Who can do it' if (_missing and 'capability' in _missing.group(0)) else (
        _missing.group(1) if _missing else None)
    _derived_fields = {f for f, _v, _s in derived}
    if _missing_field and _missing_field in _derived_fields:
        record_step(db, ref, 6, 'done', '; '.join(f'{f} from {s}' for f, _v, s in derived if f == _missing_field))
        return {'action': 'ready', 'person': None,
                'reason': f'missing {_missing_field} derived from the record; run it', 'emergency': None}
    if derived:
        record_step(db, ref, 6, 'tried',
                    'derived ' + '; '.join(f'{f} from {s}' for f, _v, s in derived)
                    + f'; still missing {_missing_field or "the parked field"}')
    else:
        record_step(db, ref, 6, 'tried', 'derivation attempted from the record; nothing derivable')

    # 7. Fix the Who by mapping an unknown value to the closest real capability.
    if who_raw and who_mapped and who_raw.strip().lower() != who_mapped:
        record_step(db, ref, 7, 'done', f"mapped Who {who_raw!r} to {who_mapped}")
        return {'action': 'route', 'person': None,
                'reason': f"Who mapped to {who_mapped}; route it", 'emergency': None}
    if not who_raw:
        record_step(db, ref, 7, 'inapplicable', 'no Who to fix')
    else:
        record_step(db, ref, 7, 'tried', f"Who {who_raw!r} is already a real capability")

    # 8. Re-check what it is waiting on.
    dep_refs = ctx.get('dep_refs') or []
    if dep_refs:
        cleared = [d for d in dep_refs
                   if (db.execute('SELECT state FROM tasks WHERE lower(ref)=?', (d.lower(),)).fetchone() or [None])[0] == 'done']
        if cleared:
            record_step(db, ref, 8, 'done', f"dependency cleared: {', '.join(cleared)}")
            return {'action': 'ready', 'person': None,
                    'reason': 'waited-on dependency is done; run it', 'emergency': None}
        record_step(db, ref, 8, 'tried', f"re-checked: still waiting on {', '.join(dep_refs)}")
    else:
        record_step(db, ref, 8, 'inapplicable', 'nothing waited on')

    # 9. Wait for the date, then run (date plus check).
    date_text = ctx.get('date_text') or ''
    if date_text:
        record_step(db, ref, 9, 'done', f'waiting for {date_text}, then run')
        return {'action': 'waiting', 'person': None,
                'reason': f'wait for {date_text}, then run', 'emergency': None}
    record_step(db, ref, 9, 'inapplicable', 'no date in the blocker or the record')

    # 10. Verify another way (host check, another lane, another source).
    if ctx.get('host_check'):
        record_step(db, ref, 10, 'done', f"host check available: {ctx['host_check']}")
        return {'action': 'route', 'person': None,
                'reason': 'verify another way: host check', 'emergency': None}
    record_step(db, ref, 10, 'tried', 'no host check or second source available for this blocker')

    # 11. Human (Aria) -- emergency set only. Two explicit-capability cases
    # are the issue author's own instruction, not an invented gate: 'paid'
    # spends money (money out), and 'human' asks a person, never a lane.
    # Otherwise only the emergency set parks to Aria.
    emergency = _emergency
    if emergency is None and who_mapped == 'paid':
        emergency = 'money out'
    if emergency is None and ctx.get('explicit_person') and who_mapped == 'human':
        emergency = 'explicit human capability: the issue asks a person, never a lane'
    if emergency:
        record_step(db, ref, 11, 'parked', f'emergency: {emergency}')
        return {'action': 'aria', 'person': 'user',
                'reason': f'emergency: {emergency}', 'emergency': emergency}
    record_step(db, ref, 11, 'inapplicable', 'not in the emergency set; Aria is not the next step')

    # 12. Tim / Jihyun / Caleb -- only if Aria cannot handle it.
    other = route_others(text, (task.get('owner') if isinstance(task, dict) else '') or '')
    if other:
        record_step(db, ref, 12, 'parked', f'Aria cannot handle it: {other} is the resolver')
        return {'action': 'others', 'person': other,
                'reason': f'Aria cannot handle it: {other} is the resolver', 'emergency': None}
    record_step(db, ref, 12, 'inapplicable', 'Aria could handle it; nobody else is the resolver')

    # Ladder exhausted, not an emergency, nobody else is the resolver. Waiting
    # alone is not an allowed outcome (Aria, Dec 12 2026: "the idea the concept
    # of something being held or blocked is no longer an acceptable status.
    # ever", "it MUST be fixed"): dispatch a lane to remove the blocker through
    # the self-heal filer (24h dedupe, live ledger only). Never park to a person.
    fix = _dispatch_unblock(db, ref, title, blocker or text)
    return {'action': 'waiting', 'person': None,
            'reason': 'ladder exhausted (steps 1-10 tried, not an emergency, '
                      'no other resolver); ' + fix + '; re-triable when fixed', 'emergency': None}


def _dispatch_unblock(db, ref, title, blocker):
    """File (or find) the repair lane that removes this task's blocker. Returns a note fragment."""
    from . import self_heal
    if not ref or (title or '').lower().startswith('self-heal'):
        return 'repair task itself: its own retry is the fix'
    key = f'unblock:{ref.lower()}'
    existing = self_heal.in_flight(db, key, time.time())
    if existing:
        return f'unblock fix in flight ({existing})'
    do = (f'Remove the blocker that keeps {ref} from running ({blocker.strip()[:300]}): fix its cause '
          f'or apply a fallback, so {ref} proceeds on its next attempt.')
    done = f'{ref} is no longer blocked by this cause and runs to done.'
    locator = f'runner task {ref}: escalation ladder steps 1-12'
    filed = self_heal.file_repair(
        db, key, lambda d: self_heal.render(f'Self-heal: unblock {ref}', do, done,
                                            [{'text': blocker.strip()[:500] or 'ladder exhausted', 'source': locator}],
                                            locator, f'{ref} exhausted the escalation ladder.', d))
    return f'unblock fix dispatched ({filed})' if filed else 'unblock fix filing retried next pass'


def intake_gate(db, task, title, body, note, context_extra=None):
    """The gate at intake for a contract park.

    task: the stored row after upsert. Returns (state, note, owner) -- the
    state to keep. A contract park that is not an emergency and has no other
    resolver becomes waiting (the issue gains its missing field by source
    edit, which requeues it), never needs-human. Derivations already applied
    by derived_contract are recorded as step 6.
    """
    from . import intake as _intake
    c = derived_contract(title, body, task.get('repo', '') if isinstance(task, dict) else '')
    context = {
        'title': title, 'body': body, 'budget_spent': True,
        'derived': c.get('derivations') or [],
        'who_raw': c['who'], 'who_mapped': map_who(c['who']) or c['who'],
        'explicit_person': c['who'].strip().lower() in ('human', 'paid'),
        'dep_refs': c['waits_on'],
    }
    context.update(context_extra or {})
    decision = decide(db, task, note, context=context)
    if decision['action'] == 'aria':
        return ('needs-human', note + f" [ladder step 11: emergency: {decision['emergency']}]", 'user')
    if decision['action'] == 'others':
        return ('needs-human', note + f" [ladder step 12: {decision['reason']}]", decision['person'])
    if decision['action'] in ('ready', 'route', 'retry'):
        return ('ready', '', task.get('owner', 'user') if isinstance(task, dict) else 'user')
    return ('waiting', note + ' [ladder: derivation attempted; waiting for the '
            'record to gain the missing field; a source edit requeues it]',
            task.get('owner', 'user') if isinstance(task, dict) else 'user')
