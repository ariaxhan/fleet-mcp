"""Budget fallback: a spent failure budget is resolvable, never a final state.

Aria, Dec 10 2026: "it should fall back to any other available option."

When a task spends its failure budget (store.SIGNATURE_BUDGET identical failures, or store.TASK_BUDGET in a
day), the pick-time gate asks next_option() for an option this task has not tried today and, if one exists,
grant()s it: the task is pinned to that option (accounts.choose honours the pin), its budget is cleared so the
pick gate lets it run, and the grant is recorded. The pinned option then gets its own budget; if it spends that
too, the next untried option is granted.

Options are the runner's lane accounts in the task's scope (accounts.table()): each is a different lane type
and model (Codex, Claude, Antigravity/Gemini). This runner has one host; the unconfined host lane for confined
waits is loop.HOST_MOVE, a separate path. Order: a provider (cli) that has not failed this task today first,
then any untried account; Antigravity last. Browser and Claude Code verification work only ever falls back to
a Claude account.

Loop cap: each option at most once per task per day (budget_fallbacks rows + accounts of today's failed
attempts). When none is left, next_option() returns None and the existing ladder decides (it waits with the
real blocker named and the tried options listed; never a reset-and-rerun of the same failing thing).
"""
import time

from . import accounts, store

ORDER = {'codex': 0, 'claude': 0, 'agy': 1}


def ensure(db):
    db.execute('CREATE TABLE IF NOT EXISTS budget_fallbacks(task_ref TEXT NOT NULL, day TEXT NOT NULL, '
               'account TEXT NOT NULL, tried TEXT NOT NULL, reason TEXT NOT NULL, at REAL NOT NULL, '
               'PRIMARY KEY(task_ref, day, account))')


def _day_start():
    lt = time.localtime()
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))


def tried(db, task):
    """Accounts this task already failed on today, plus every fallback already granted today."""
    ensure(db)
    used = {r[0] for r in db.execute("SELECT DISTINCT account FROM attempts WHERE task_id=? AND started>=? "
                                     "AND outcome IS NOT NULL AND outcome!='done' AND account IS NOT NULL",
                                     (task['id'], _day_start()))}
    used |= {r[0] for r in db.execute('SELECT account FROM budget_fallbacks WHERE task_ref=? AND day=?',
                                      (task['ref'], store.today()))}
    used -= {'', None}
    if not used:
        # The streak outlives the day (tbs-www#1775 spent it Dec 9 and sat waiting): the option that spent it is the
        # account of the latest failed attempt, so a new day falls back from that instead of knowing nothing.
        r = db.execute("SELECT account FROM attempts WHERE task_id=? AND outcome IS NOT NULL AND outcome!='done' "
                       "AND account IS NOT NULL AND account!='' ORDER BY started DESC LIMIT 1",
                       (task['id'],)).fetchone()
        if r:
            used.add(r[0])
    return used


def next_option(db, task):
    """The account to fall back to, or None when every option was tried today."""
    try:
        tbl = accounts.table()
        scope = accounts.scope(task['repo'], dict(task))
    except Exception:
        return None
    done = tried(db, task)
    if not done & set(tbl):
        return None  # the failing option is unknown, so no option can be proven different from it
    failed_clis = {tbl[a]['cli'] for a in done if a in tbl}
    claude_only = accounts.needs_browser(dict(task)) or accounts.needs_claude_code(dict(task))
    options = [n for n, a in tbl.items() if a['scope'] == scope and n not in done and accounts.available(n)
               and (a['cli'] == 'claude' or not claude_only)]
    options.sort(key=lambda n: (tbl[n]['cli'] in failed_clis, ORDER.get(tbl[n]['cli'], 2), n))
    return options[0] if options else None


def grant(db, task, account, reason='failure budget spent'):
    """Pin the task to account, clear its budget, requeue it Ready, and record the grant. Returns the note."""
    from . import escalate
    ensure(db)
    before = sorted(tried(db, task))
    db.execute('INSERT OR IGNORE INTO budget_fallbacks VALUES(?,?,?,?,?,?)',
               (task['ref'], store.today(), account, ','.join(before), reason[:300], time.time()))
    store.clear_failure_budget(db, task['id'])
    note = (f"budget fallback: {reason[:200]}; next attempt runs on {account} "
            f"(already tried today: {', '.join(before) or 'none'})")
    store.set_state(db, task['id'], 'ready', note)
    escalate.record_step(db, task['ref'], 3, 'done', note)
    print(f"budget fallback {task['ref']}: {account} (tried today: {', '.join(before) or 'none'}; {reason[:120]})",
          flush=True)
    return note


def pinned(db, task):
    """The account today's latest fallback grant pinned this task to, or None."""
    try:
        ref = task['ref']
    except (KeyError, IndexError, TypeError):
        return None
    ensure(db)
    r = db.execute('SELECT account FROM budget_fallbacks WHERE task_ref=? AND day=? ORDER BY at DESC LIMIT 1',
                   (ref, store.today())).fetchone()
    return r[0] if r else None


def try_fallback(db, task, reason='failure budget spent'):
    """Grant the next option if one exists. Returns the note, or None when options are exhausted."""
    account = next_option(db, task)
    return grant(db, task, account, reason) if account else None
