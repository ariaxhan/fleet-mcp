"""Homework vs Pop Quiz: the work mode, picked once at intake (#1288).

Fast path first, untouched: a P0 (live broken) or repair task keeps the path it has today. No signals are
computed for it and its prompt gets nothing added; the record only says "fast path".

Everything else is triaged from eight signals (subject, format, depth, importance, risk, reversibility,
clarity, time available):
- urgent (under 4h available) + clear + reversible = Pop Quiz, even when important.
- high risk, irreversible or unclear, and time allows = Homework.
- conflict: reversibility and risk win over speed, unless delay itself harms (urgent): then Pop Quiz,
  stated out loud as "fast path: delay harms".
- a new lesson or a full rewrite is Homework.
- Exam (#1408), deliberately rare: a destructive act against production named in the title (destructive():
  deleting, dropping or migrating production or customer data, force-push, rotating a secret, publishing to
  families; high risk and irreversible by definition), not urgent and not routine, or an explicit `exam` label. A destructive word in a body is context, not the task, so routine
  risky work stays Homework. Workspace exemptions (direct landing), enforced by repo here and in the landing
  path (exam_task). Exam work lands as an open pull request for Aria, never on main.
Time budget follows time available: under 4h Pop Quiz pace, 4h to 2d short Homework, over 2d (or no
deadline: plenty of time) full Homework. The budget is a floor for Homework.

Pilot: the mode is recorded on every item; the prompt guidance applies only to non-critical intake
(not fast path, priority 2 or lower) during the pilot window. `python3.12 -m runner mode-report`
compares fast-path intake-to-done time before and after PILOT_START and says STOP if it moved.
"""
import calendar, re, statistics, time

PILOT_START = '2026-11-28'
PILOT_DAYS = 7
MOVED = 1.10  # fast-path median allowed to drift 10% (noise) before the rollout stops

DEADLINE = re.compile(r'\b(?:due|deadline|by)\s*:?\s*(\d{4}-\d{2}-\d{2})(?:[ T](\d{1,2}):(\d{2}))?', re.I)
RISK = re.compile(r'migrat|payment|pricing|refund|entitlement|billing|auth\b|oauth|secret|credential|security|'
                  r'permission|delete|drop table|prod(uction)? data|customer data|schema|infra', re.I)
IRREVERSIBLE = re.compile(r'migrat|delete|drop table|irreversib|send (an )?(email|message)|announce|'
                          r'policy copy|cancellation|publish to families|force.?push', re.I)
UNCLEAR = re.compile(r'\bdesign\b|explore|figure out|investigate|unclear|\btbd\b|proposal|\bwhy\b|research|'
                     r'which (one|approach)|options?:', re.I)
CREATIVE = re.compile(r'lesson|curriculum|copy|story|illustrat|design|landing|marketing|essay|script', re.I)
NEW_LESSON = re.compile(r'\bnew lesson\b|\bfull rewrite\b|\brewrite (the |this )?lesson\b|\blesson \w+ from scratch\b', re.I)
LESSON = re.compile(r'\blesson|\bL\d{3}\b|curriculum', re.I)
CODE = re.compile(r'\.py\b|\.swift\b|\.js\b|\bapi\b|runner|test|bug|crash|build', re.I)
DESTRUCTIVE = re.compile(r'\b(delete|drop|wipe|purge|destroy|truncate|erase|migrate|migration|backfill)\b|'
                         r'force.?push|rewrite (git )?history|\b(rotate|revoke)\b[\w\s]{0,15}?\b(key|secret|credential|token)s?\b|'
                         r'publish to families|irreversib|cannot be (reverted|undone)', re.I)
# Self-scoped: the act itself reaches production. Everything else also needs a production scope in the title.
SELF_SCOPED = re.compile(r'force.?push|rewrite (git )?history|\b(rotate|revoke)\b|publish to families|irreversib|'
                         r'cannot be (reverted|undone)', re.I)
PROD_SCOPE = re.compile(r'\bprod(uction)?\b|\blive (data|db|database|table)s?\b|\bcustomers?\b|\bfamil(y|ies)\b|'
                        r'\bpaying\b|\breal users\b|\ball users\b', re.I)
ROUTINE = re.compile(r'\b(fix|bug|button|ui|display|dialog|confirm|tests?|fixtures?|dev|local|staging|dashboard|'
                     r'docs?|readme|typo|scripts?|cache|preview)\b', re.I)
EXAM_EXEMPT = lambda repo: False
ACCEPTANCE = re.compile(r'^\s*[-*] \[ \]|acceptance|done when', re.I | re.M)


def fast_path(priority, prio_reason=''):
    return priority == 0 or (prio_reason or '').startswith('repair')


def hours_available(body, now=None):
    """Deadline minus now, in hours; None when there is no deadline (plenty of time, not a rush)."""
    m = DEADLINE.search(body or '')
    if not m:
        return None
    hh, mm = (int(m.group(2)), int(m.group(3))) if m.group(2) else (23, 59)
    try:
        t = calendar.timegm(time.strptime(f'{m.group(1)} {hh}:{mm}', '%Y-%m-%d %H:%M'))
    except ValueError:
        return None
    return round((t - (now or time.time())) / 3600, 1)


def budget(hours):
    if hours is not None and hours < 4:
        return 'pop quiz pace'
    if hours is not None and hours <= 48:
        return 'short homework'
    return 'full homework'


def signals(title, body, labels=(), priority=3, now=None):
    text = f'{title}\n{body}'
    hours = hours_available(body, now)
    return {
        'subject': 'lesson' if LESSON.search(text) else 'code' if CODE.search(text) else 'other',
        'format': 'creative' if CREATIVE.search(title) else 'change',
        'depth': 'deep' if len(body or '') > 3000 or UNCLEAR.search(title) else 'shallow',
        'importance': 'high' if priority <= 2 or 'important' in {l.lower() for l in labels} else 'normal',
        'risk': 'high' if RISK.search(text) else 'low',
        'reversibility': 'low' if IRREVERSIBLE.search(text) else 'high',
        'clarity': 'low' if UNCLEAR.search(title) or not ACCEPTANCE.search(body or '') else 'high',
        'time': hours,
    }



def destructive(title):
    """The destructive act a title names against production, else ''. Narrow on purpose: a fix, a UI, a test,
    a dev script or a cache is routine even when it says delete or migrate; a destructive verb needs a production
    scope (production, customers, families, live data) unless the act reaches production by itself (force-push,
    rotating a secret, publishing to families)."""
    m = DESTRUCTIVE.search(title or '')
    if not m or ROUTINE.search(title):
        return ''
    if SELF_SCOPED.search(title):
        return SELF_SCOPED.search(title).group(0).lower()
    scope = PROD_SCOPE.search(title)
    return f'{m.group(0).lower()} {scope.group(0).lower()}' if scope else ''


def decide(title, body='', labels=(), priority=3, prio_reason='', now=None, repo=''):
    """{'mode', 'why', 'signals', 'hours', 'budget', 'line'}. line is the one-line record stored with the item."""
    if fast_path(priority, prio_reason):
        return {'mode': 'pop quiz', 'why': ['fast path'], 'signals': {}, 'hours': None,
                'budget': 'pop quiz pace', 'line': f'pop quiz · fast path ({prio_reason or "P0"}) · no triage'}
    s = signals(title, body, labels, priority, now)
    hours = s['time']
    urgent = hours is not None and hours < 4
    flags = [k for k, bad in (('risk high', s['risk'] == 'high'), ('irreversible', s['reversibility'] == 'low'),
                              ('unclear', s['clarity'] == 'low')) if bad]
    labelled = 'exam' in {l.lower() for l in labels}
    if EXAM_EXEMPT(repo):
        exam_why = []
    elif labelled:
        exam_why = ['exam label']
    elif destructive(title) and not urgent:  # destructive in kind: high risk and irreversible by definition
        exam_why = ['risk high', 'irreversible', f'destructive: {destructive(title)}']
    else:
        exam_why = []
    if exam_why:
        mode, why = 'exam', exam_why
    elif NEW_LESSON.search(title):  # title decides, like triage.py: a passing mention in a body is not the task
        mode, why = 'homework', ['new lesson / full rewrite']
    elif urgent and not flags:
        mode, why = 'pop quiz', ['urgent', 'clear', 'reversible']
    elif flags and not urgent:
        mode, why = 'homework', flags
    elif flags and urgent:
        mode, why = 'pop quiz', flags + ['fast path: delay harms']
    elif s['subject'] == 'lesson' or s['format'] == 'creative' or s['depth'] == 'deep':
        mode, why = 'homework', [w for w, on in (('lesson', s['subject'] == 'lesson'),
                                                 ('creative', s['format'] == 'creative'),
                                                 ('deep', s['depth'] == 'deep')) if on]
    else:
        mode, why = 'pop quiz', ['clear', 'reversible', 'shallow']
    b = 'pop quiz pace' if mode == 'pop quiz' else 'full homework' if mode == 'exam' else budget(hours)
    avail = 'no deadline (plenty)' if hours is None else f'{hours:g}h left'
    detail = ' '.join(f'{k}={v}' for k, v in s.items() if k != 'time')
    return {'mode': mode, 'why': why, 'signals': s, 'hours': hours, 'budget': b,
            'line': f'{mode} · {", ".join(why)} · {avail} · {b} · {detail}'}


def in_pilot(priority, prio_reason='', now=None):
    start = calendar.timegm(time.strptime(PILOT_START, '%Y-%m-%d'))
    t = now or time.time()
    return start <= t < start + PILOT_DAYS * 86400 and not fast_path(priority, prio_reason) and priority >= 2


HOMEWORK = ('Work mode: HOMEWORK (triage at intake: {line}). Slow on purpose, budget {budget} is a floor, not a '
            'ceiling. Before landing run three steps: (1) cold read-over as a reader would, for sense, gaps and '
            'anything that does not hold together; (2) reason through it: logic, edge cases, assumptions, what '
            'breaks it; (3) blind adversary: a fresh subagent with no stake and no context of your reasoning '
            'whose job is to find flaws. A real flaw found by a step: fix it and run that step again. Then verify '
            'on the live surface in normal operating state; anything under 100 percent goes back for a fix and '
            'is verified again. Done means verified live, never a local build or another agent\'s say-so.')
EXAM = 'Work mode: EXAM. Human review required before landing. {line}'
POP_QUIZ = ('Work mode: POP QUIZ (triage at intake: {line}). Do it now, no review cycle in front of it. Verify '
            'live right after it lands; a miss gets fixed forward and verified again until right.')


def exam_task(task):
    """The landing path's own check: exam triage and not an exempt repo. Exam changes how work lands, so it is never
    pilot-gated and never trusts the triage alone for exempt workspaces."""
    t = dict(task)
    return (t.get('triage') or '').startswith('exam') and not EXAM_EXEMPT(t.get('repo') or t.get('ref', '').split('#')[0])


def guidance(task):
    """Prompt text for a task in the pilot; '' for fast path or outside the pilot (prompt unchanged). Exam: always."""
    line = task['triage'] if 'triage' in task.keys() else ''
    if exam_task(task):
        return EXAM.format(line=line, ref=dict(task).get('ref', ''))
    if not line or not in_pilot(task['priority'], task['prio_reason']):
        return ''
    b = next((x for x in ('pop quiz pace', 'short homework', 'full homework') if x in line), '')
    return (HOMEWORK if line.startswith('homework') else POP_QUIZ).format(line=line, budget=b)


def report(db, now=None):
    """Fast-path intake-to-done minutes before vs since PILOT_START, plus homework defect rate (rework)."""
    start = calendar.timegm(time.strptime(PILOT_START, '%Y-%m-%d'))
    rows = db.execute("""SELECT t.created, t.priority, t.prio_reason, t.triage, t.attempts,
                                min(a.ended) done FROM tasks t JOIN attempts a ON a.task_id=t.id
                         WHERE a.outcome='done' AND t.created IS NOT NULL GROUP BY t.id""").fetchall()
    before, after, hw = [], [], []
    for r in rows:
        if fast_path(r['priority'], r['prio_reason']):
            (after if r['created'] >= start else before).append((r['done'] - r['created']) / 60)
        elif (r['triage'] or '').startswith('homework') and r['created'] >= start:
            hw.append(r['attempts'] > 1)
    med = lambda xs: round(statistics.median(xs), 1) if xs else None  # noqa: E731
    b, a = med(before), med(after)
    verdict = ('no data yet' if b is None or a is None else
               'STOP: fast path moved' if a > b * MOVED else 'ok: fast path unchanged')
    return {'pilot_start': PILOT_START, 'pilot_days': PILOT_DAYS, 'fast_path_minutes_before': b,
            'fast_path_minutes_after': a, 'fast_path_n': [len(before), len(after)],
            'homework_rework_rate': round(sum(hw) / len(hw), 2) if hw else None, 'homework_n': len(hw),
            'verdict': verdict}
