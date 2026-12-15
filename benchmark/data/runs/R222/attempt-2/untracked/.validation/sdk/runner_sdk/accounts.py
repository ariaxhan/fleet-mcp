"""Which logged-in account runs an agent. Alternate Claude and Codex per attempt; a machine failure flips.

A workspace's repos use only that workspace's accounts (runner/workspace.py); every other repo uses the
personal homes. No secrets here: each account is a config directory the CLI already logged into, and the
agent loads that home's own config (model, hooks, MCP).
"""
import os, re, shutil, subprocess, time
from pathlib import Path

from . import workspace, platform

CODEX = shutil.which('codex') or 'codex'
ENV_POLICY = lambda name, account, env: env
# Every lane's Git: repo hooks never run and nothing asks for a signing key.
LANE_GIT = {'GIT_CONFIG_COUNT': '2', 'GIT_CONFIG_KEY_0': 'core.hooksPath', 'GIT_CONFIG_VALUE_0': '/dev/null',
            'GIT_CONFIG_KEY_1': 'commit.gpgsign', 'GIT_CONFIG_VALUE_1': 'false'}
SECRET = re.compile(r'KEY|TOKEN|SECRET', re.I)
PERSONAL = {
    'personal-codex': {'scope': 'personal', 'cli': 'codex', 'home': Path.home() / '.codex'},
    # default ~/.claude; authenticates with the long-lived `claude setup-token` in the keychain, not the expiring login
    'personal-claude': {'scope': 'personal', 'cli': 'claude', 'home': None},
    # Antigravity CLI (Gemini 4 family). Opt-in only: a lane runs here when the task pins a gemini-* model
    # (Aria 2026-12-10: pick the model per task by its strengths). Never in the default alternation, and never
    # Korean writing, which stays Codex-only. Auth is the agy login in the gui/501 login keychain.
    'personal-antigravity': {'scope': 'personal', 'cli': 'agy', 'home': None, 'explicit': True},
}
AGY = shutil.which('agy') or str(Path.home() / '.local/bin/agy')
AGY_DEFAULT_MODEL = 'gemini-4-neon-high'


def pinned_model(task):
    """The model a task pins: task['model'] when present, else a `[model:ID]` marker in its title or note."""
    if task is None:
        return ''
    keys = task.keys() if hasattr(task, 'keys') else ()
    if 'model' in keys and task['model']:
        return str(task['model'])
    text = ' '.join(str(task[k] or '') for k in ('title', 'note') if k in keys)
    m = re.search(r'\[model:([A-Za-z0-9._-]+)\]', text)
    return m.group(1) if m else ''


def table():
    t = dict(PERSONAL)
    for w in workspace.load():
        for n, a in getattr(w, 'ACCOUNTS', {}).items():
            t[n] = {**a, 'scope': w.NAME}
    return t


COOL_S = 1800  # an account whose last attempt was a machine failure sits out this long


SCOPE_POLICY = lambda repo, task=None: None
FALLBACK_SCOPE_POLICY = lambda task: None


def scope(repo, task=None):
    override = SCOPE_POLICY(repo)
    if override is not None:
        return override
    w = workspace.for_repo(repo)
    if w and getattr(w, 'ACCOUNTS', None):
        return w.NAME
    return FALLBACK_SCOPE_POLICY(task) or 'personal'


def available(name, now=None):
    """Retired company accounts cannot become a personal fallback, even by direct invocation."""
    account = table().get(name)
    return bool(account and workspace.active(account['scope'], now))


BROWSER = ('browser', 'chrome', 'signed-in', 'screenshot', 'connector')


def needs_browser(task):
    text = ' '.join(str(task.get(k) or '') for k in ('title', 'note')).lower()
    # Whole words: a Cloudflare error code `browser_signature_banned` in a failure note is not browser work
    # (fleet-mcp#53 Dec 10 was pinned to a hung Claude canary by it).
    return any(re.search(rf'(?<![a-z0-9_]){re.escape(w)}s?(?![a-z0-9_])', text) for w in BROWSER + tuple(workspace.collect('BROWSER')))


CLAUDE_CODE = ('claude code', '/autocompact', '/code-review')


def needs_claude_code(task):
    """Verifying Claude Code itself needs a logged-in claude, which only a Claude account's lane has; a Codex
    lane reaches "Not logged in" (kernel-claude#279/#280 spent their budgets that way, Dec 9 2026)."""
    text = ' '.join(str(task.get(k) or '') for k in ('title', 'note')).lower()
    return any(w in text for w in CLAUDE_CODE)


def choose(db, scope_name, task=None):
    """The other account from the last one used in this scope, unless that one is cooling after a machine failure.
    Browser work goes to Claude: only Claude agents get Claude in Chrome (Codex has no browser)."""
    from . import usage
    accts = table()
    # An account whose brokered credential is missing cannot start a lane: route to the scope's other account
    # instead of spawning, failing twice and parking the task as an identity emergency (tbs#355, Dec 9).
    candidates = [n for n, a in accts.items() if a['scope'] == scope_name and available(n) and usage.eligible(db, n)
                  and not (a.get('oauth_token_keychain') and not keychain_token(a['oauth_token_keychain']))]
    if task is not None:  # usage control: non-essential work only on an account under its threshold and throttle
        candidates = [n for n in candidates if usage.admits(db, n, task)[0]]
    gemini = pinned_model(task).lower().startswith('gemini')
    names = [n for n in candidates if bool(accts[n].get('explicit')) == gemini
             and (not gemini or accts[n]['cli'] == 'agy')]
    if gemini and not names:  # no Antigravity account in this scope: fall back to its regular accounts, never sit Ready
        names = [n for n in candidates if not accts[n].get('explicit')]  # (Aria Dec 12 2026: blocked is never a status)
    pin = _fallback_pin(db, task) if task is not None else None
    if pin:
        # A spent budget fell back to this option (fallback.grant): run it there, or wait for its capacity;
        # never silently back onto the option that just spent the budget.
        return pin if pin in candidates else None
    if not names:
        return None
    if task is not None and (needs_browser(task) or needs_claude_code(task)):
        names = [n for n in names if accts[n]['cli'] == 'claude']
        if not names:
            return None
    last = db.execute('SELECT account FROM attempts WHERE account IN (%s) ORDER BY id DESC LIMIT 1'
                      % ','.join('?' * len(names)), names).fetchone()
    order = names if not last or last[0] != names[0] else names[::-1]
    order.sort(key=lambda n: usage.rank(db, n), reverse=True)
    for n in order:
        r = db.execute('SELECT outcome, ended FROM attempts WHERE account=? AND ended IS NOT NULL ORDER BY id DESC LIMIT 1',
                       (n,)).fetchone()
        managed = db.execute('SELECT 1 FROM account_backoff WHERE account=?', (n,)).fetchone()
        if managed or not r or r[0] != 'machine' or time.time() - r[1] > COOL_S:
            return n
    return None


def missing_credentials(scope_name):
    """Accounts in this scope that choose() skips because their brokered keychain credential is absent."""
    return sorted(n for n, a in table().items() if a['scope'] == scope_name and available(n)
                  and a.get('oauth_token_keychain') and not keychain_token(a['oauth_token_keychain']))


def _fallback_pin(db, task):
    from . import fallback
    try:
        return fallback.pinned(db, task)
    except Exception:
        return None


def keychain_token(service, account='personal'):
    try:
        return platform.credential(service, account)
    except (OSError, subprocess.TimeoutExpired, NotImplementedError):
        return None


def env(name):
    if not available(name):
        raise RuntimeError(f'account {name} is retired; no personal fallback')
    a, e = table()[name], dict(os.environ)
    for k in list(e):  # no inherited credential leaks in; the host brokers the account's own identity below
        if SECRET.search(k) or k.startswith(('OPENAI_', 'AZURE_OPENAI_', 'CODEX_')) or k == 'CLAUDE_CONFIG_DIR':
            e.pop(k)
    e.update(LANE_GIT)
    if a['cli'] == 'codex':
        e['CODEX_HOME'] = str(a['home'])
    else:
        if a['home']:
            e['CLAUDE_CONFIG_DIR'] = str(a['home'])
        # A headless lane is never messaged: the hcom Stop hook (`hcom poll`) otherwise holds every `claude -p` open
        # for HCOM_TIMEOUT (unset = indefinitely). Dec 10 2026: the 60s canary always failed, so every Claude-only
        # task (kernel-claude#279/#280) sat Ready with zero lanes.
        e['HCOM_TIMEOUT'] = '1'
        e['CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS'] = '0'  # batch agents wait on slow rewrite subagents; the 10m default ends the attempt with no result JSON (Dec 1 #1942/#1944/#2014/#2015)
        tok = a.get('oauth_token_keychain') and keychain_token(a['oauth_token_keychain'])
        if tok:
            e['CLAUDE_CODE_OAUTH_TOKEN'] = tok
    e['ACCOUNT_SCOPE'] = a['scope']
    return ENV_POLICY(name, a, e)
