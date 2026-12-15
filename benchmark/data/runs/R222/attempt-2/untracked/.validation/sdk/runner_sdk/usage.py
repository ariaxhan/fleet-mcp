"""Subscription meters and account-level retry budgets; never generates work or buys credits."""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import sys
from pathlib import Path

FRESH_S = 7200
PROBE = Path.home() / 'usage-probe/read-usage.sh'


def ensure(db):
    db.execute("CREATE TABLE IF NOT EXISTS usage_control(key TEXT PRIMARY KEY, value TEXT NOT NULL, set_at REAL NOT NULL, by TEXT NOT NULL DEFAULT '')")
    db.execute("CREATE TABLE IF NOT EXISTS account_usage(account TEXT PRIMARY KEY, observed REAL NOT NULL, source TEXT NOT NULL, windows TEXT NOT NULL, status TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS account_backoff(account TEXT PRIMARY KEY, kind TEXT NOT NULL, until REAL NOT NULL, failures INTEGER NOT NULL, observed REAL NOT NULL)")


def epoch(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        try:
            return dt.datetime.fromisoformat(str(value).replace('Z', '+00:00')).timestamp()
        except ValueError:
            return None


def save(db, name, observed, source, windows, status='ok'):
    ensure(db)
    db.execute('INSERT OR REPLACE INTO account_usage VALUES(?,?,?,?,?)', (name, observed, source, json.dumps(windows), status))


def applicable_windows(name, windows):
    """Shared limits always apply; model-only limits require the configured model."""
    from . import accounts
    account = accounts.table().get(name, {})
    model = account.get('model', '')
    if account.get('cli') == 'claude' and not model:
        try:
            model = json.loads((Path(account.get('home') or Path.home() / '.claude') / 'settings.json').read_text()).get('model', '')
        except (OSError, ValueError):
            pass
    result = []
    for window in windows:
        specific = re.fullmatch(r'Current week \(([^)]+)\)', window.get('name', ''), re.I)
        if specific and specific[1].lower() != 'all models':
            family = specific[1].lower().split()[0]
            if not re.search(r'(?<![a-z])' + re.escape(family) + r'(?![a-z])', str(model).lower()):
                continue
        result.append(window)
    return result


def eligible(db, name, now=None):
    ensure(db)
    now = time.time() if now is None else now
    row = db.execute('SELECT until FROM account_backoff WHERE account=?', (name,)).fetchone()
    if row and row[0] > now:
        return False
    row = db.execute('SELECT observed,windows,status FROM account_usage WHERE account=?', (name,)).fetchone()
    if row and row[2] == 'ok':
        for window in applicable_windows(name, json.loads(row[1])):
            if window['used_percent'] >= 100 and (window.get('resets_at') or 0) > now:
                return False
    return True


# Usage control (Aria, Dec 11 2026 04:16 PT: "can we set up a way to like. control and allocate usage more
# carefully?"). Dec 10-11 night: six-plus lanes at once burned every account to its limit. Three rules on top of
# eligible() (which still refuses any account at 100%):
#  1. essential work (TBS hotfix, TBS, watchdog) always launches on any eligible account;
#  2. other work launches only on an account below THRESHOLD of its measured window, and only while that account
#     runs fewer than PER_ACCOUNT lanes (the throttle: no one account burns through at once);
#  3. `runner usage pause` defers all non-essential launches until `runner usage resume`.
# An unknown or stale meter does not block (missing data is not a measured limit); the throttle still applies.
ESSENTIAL = ('hotfix', 'tbs', 'watchdog')
CONTROL_DEFAULTS = {'paused': '', 'threshold': '80', 'per_account': '2'}


def control(db):
    ensure(db)
    out = dict(CONTROL_DEFAULTS)
    out.update({k: v for k, v in db.execute('SELECT key,value FROM usage_control')})
    return out


def set_control(db, key, value, by='', now=None):
    if key not in CONTROL_DEFAULTS:
        raise ValueError(f'unknown usage control {key!r}; one of {sorted(CONTROL_DEFAULTS)}')
    if key != 'paused':
        float(value)
    ensure(db)
    db.execute('INSERT OR REPLACE INTO usage_control VALUES(?,?,?,?)', (key, str(value), time.time() if now is None else now, by))
    db.commit()


def used(db, name, now=None):
    """Highest measured used_percent across this account's live windows, or None when unknown or stale."""
    ensure(db)
    now = time.time() if now is None else now
    row = db.execute('SELECT observed,windows,status FROM account_usage WHERE account=?', (name,)).fetchone()
    if not row or row[2] != 'ok' or not 0 <= now - row[0] <= FRESH_S:
        return None
    live = [w['used_percent'] for w in applicable_windows(name, json.loads(row[1]))
            if not w.get('resets_at') or w['resets_at'] > now]
    return max(live) if live else None


def essential(task):
    from . import triage
    if task is None or 'repo' not in task.keys():
        return True  # no task to classify (direct account choice): not gated
    return triage.lane_class(task) in ESSENTIAL


def admits(db, name, task, now=None):
    """(True, '') when this account may launch this task now, else (False, why). Essential work is never gated here."""
    if essential(task):
        return True, ''
    c = control(db)
    if c['paused']:
        return False, f"non-essential launches paused: {c['paused']}"
    pct = used(db, name, now)
    if pct is not None and pct >= float(c['threshold']):
        return False, f"{name} at {pct:g}% used (threshold {float(c['threshold']):g}%): reserved for essential work"
    running = db.execute('SELECT COUNT(*) FROM attempts WHERE account=? AND ended IS NULL', (name,)).fetchone()[0]
    if running >= int(float(c['per_account'])):
        return False, f"{name} already runs {running} lanes (throttle {int(float(c['per_account']))} for non-essential work)"
    return True, ''


def rank(db, name, now=None):
    ensure(db)
    now = time.time() if now is None else now
    row = db.execute('SELECT observed,windows,status FROM account_usage WHERE account=?', (name,)).fetchone()
    if not row or row[2] != 'ok' or not 0 <= now - row[0] <= FRESH_S or not eligible(db, name, now):
        return 0.0
    windows = [w for w in applicable_windows(name, json.loads(row[1])) if (w.get('resets_at') or 0) > now]
    if not windows:
        return 0.0
    headroom = min(100 - w['used_percent'] for w in windows) / 100
    # Prefer useful remaining capacity approaching its actual measured reset.
    return headroom * max(min(24, 86400 / max(3600, w['resets_at'] - now)) for w in windows)


def record_failure(db, account, text, now=None):
    """Classify a provider failure and pause the ACCOUNT, not the lane: account_backoff is read by eligible(),
    which every dispatch on every lane consults. A 429/quota pauses until the provider's stated reset time
    (resets_at, "Resets <date> at <time> (<zone>)", "try again in N", retry-after), else the meter's reset."""
    ensure(db)
    now = time.time() if now is None else now
    low = text.lower()
    if re.search(r'(?:you(?:[’\']ve| have) hit your (?:usage )?limit|rate_limit_error|insufficient_quota|usage_limit_reached|usage limit (?:reached|exceeded)|(?:rate.?limit|quota) (?:exceeded|exhausted|reached)|too many requests|(?:http(?: error)?|status(?: code)?|error(?: code)?)[ :]*429\b|capacity exhausted)', low):
        kind = 'quota'
    elif re.search(r'authentication|unauthorized|invalid.?token|token.{0,20}expired|not logged in|\b401\b|\b403\b', low):
        kind = 'auth'
    elif re.search(r'connection (?:reset|refused)|timed? out|timeout|network error|\b50[234]\b|service unavailable', low):
        kind = 'transport'
    else:
        return None  # Product/unknown failures retain the ordinary attempt budget.
    prior = db.execute('SELECT failures,observed FROM account_backoff WHERE account=?', (account,)).fetchone()
    failures = prior[0] + 1 if prior and now - prior[1] < 86400 else 1
    delay = min(21600, (300 if kind == 'quota' else 60) * 2 ** min(failures - 1, 9))
    if kind == 'auth':
        delay = 21600  # No rapid login retries; account status stays visible.
    until = now + delay
    explicit = re.search(r'(?:resets?_at|reset at|reset)[\s:=\"\']+(\d{10}(?:\.\d+)?|\d{4}-\d\d-\d\dT[0-9:.]+(?:Z|[+-]\d\d:\d\d))', text, re.I)
    retry = re.search(r'retry[-_ ]after[\s:=\"\']+(\d+(?:\.\d+)?)', text, re.I)
    reset = epoch(explicit[1]) if explicit else claude_reset(text, now)
    wait = re.search(r'(?:try again|resets?) in (\d+(?:\.\d+)?) ?(s|sec|seconds?|m|min|minutes?|h|hours?)\b', text, re.I)
    if not reset and wait:
        reset = now + float(wait[1]) * {'s': 1, 'm': 60, 'h': 3600}[wait[2][0].lower()]
    if reset and reset > now:
        until = reset
    elif retry:
        until = now + max(1, float(retry[1]))
    elif kind == 'quota':
        meter = db.execute('SELECT windows,observed FROM account_usage WHERE account=?', (account,)).fetchone()
        if meter and 0 <= now - meter[1] <= FRESH_S:
            resets = [w['resets_at'] for w in applicable_windows(account, json.loads(meter[0])) if w['used_percent'] >= 100 and (w.get('resets_at') or 0) > now]
            if resets:
                until = max(resets)
    db.execute('INSERT OR REPLACE INTO account_backoff VALUES(?,?,?,?,?)', (account, kind, until, failures, now))
    return {'kind': kind, 'until': until}


def codex_meter(home):
    files = sorted((Path(home) / 'sessions').glob('*/*/*/*.jsonl'), key=lambda p: p.stat().st_mtime, reverse=True)
    latest = None
    for path in files[:12]:
        # Tail avoids repeatedly reading large active conversation archives.
        with path.open('rb') as source:
            source.seek(max(0, path.stat().st_size - 2_000_000))
            lines = source.read().splitlines()
        for line in reversed(lines):
            try:
                event = json.loads(line)
                payload = event.get('payload', {})
                if payload.get('type') != 'token_count' or not payload.get('rate_limits'):
                    continue
                observed = epoch(event.get('timestamp'))
                windows = []
                for key in ('primary', 'secondary'):
                    w = payload['rate_limits'].get(key)
                    if w and isinstance(w.get('used_percent'), (int, float)):
                        windows.append({'name': key, 'used_percent': w['used_percent'], 'resets_at': epoch(w.get('resets_at')), 'window_minutes': w.get('window_minutes')})
                if observed and windows and (latest is None or observed > latest[0]):
                    latest = (observed, str(path), windows)
                break
            except (ValueError, TypeError, AttributeError):
                continue
    return latest


def claude_reset(text, now):
    from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
    match = re.search(r'Resets ([A-Z][a-z]{2} \d{1,2}) at (\d{1,2}(?::\d{2})?[ap]m) \(([^)]+)\)', text)
    if not match:
        return None
    try:
        zone = ZoneInfo(match[3])
        current = dt.datetime.fromtimestamp(now, zone)
        clock = match[2] if ':' in match[2] else match[2][:-2] + ':00' + match[2][-2:]
        reset = dt.datetime.strptime(f'{current.year} {match[1]} {clock}', '%Y %b %d %I:%M%p').replace(tzinfo=zone)
        if current.month == 12 and reset.month == 1:
            reset = reset.replace(year=current.year + 1)
        return reset.timestamp()
    except (ValueError, ZoneInfoNotFoundError):
        return None


def claude_meter(name):
    from . import accounts
    if sys.platform == 'win32' or not PROBE.is_file():
        return None
    # A separate tmux server inherits only this account's exact runner environment.
    # Existing personal/company tmux servers must never supply the probe identity.
    with tempfile.TemporaryDirectory(prefix='runner-usage-') as socket_dir:
        env = accounts.env(name)
        env.pop('TMUX', None)
        env['TMUX_TMPDIR'] = socket_dir
        # Installed Claude CLI declares this flag; agent-list view cannot run /usage.
        env['CLAUDE_CODE_DISABLE_AGENT_VIEW'] = '1'
        try:
            result = subprocess.run([str(PROBE)], env=env, capture_output=True, text=True, timeout=65)
        finally:
            # Timeout must not leave a probe session consuming background resources.
            tmux = shutil.which('tmux', path=env.get('PATH'))
            if tmux:
                subprocess.run([tmux, 'kill-server'], env=env, capture_output=True, timeout=5)
    if result.returncode:
        return None
    text = re.sub(r'\x1b\[[0-9;]*[A-Za-z]', '', result.stdout)
    windows = []
    for label, block in re.findall(r'(Current session|Current week[^\n]*)\n(.*?)(?=Current session|Current week|$)', text, re.S):
        percent = re.search(r'(\d+(?:\.\d+)?)%\s*used', block)
        if percent:
            # Parse only explicit calendar time and zone; retain unknown labels verbatim.
            windows.append({'name': label.strip(), 'used_percent': float(percent[1]), 'resets_at': claude_reset(block, time.time()), 'reset_label': next((line.strip() for line in block.splitlines() if 'Resets ' in line), '')})
    return (time.time(), str(PROBE) + ' /usage (isolated account tmux)', windows) if windows else None


def status(db, now=None):
    from . import accounts
    ensure(db)
    now = time.time() if now is None else now
    rows = []
    for name, account in accounts.table().items():
        meter = db.execute('SELECT observed,source,windows,status FROM account_usage WHERE account=?', (name,)).fetchone()
        backoff = db.execute('SELECT kind,until,failures FROM account_backoff WHERE account=?', (name,)).fetchone()
        rows.append({'account': name, 'scope': account['scope'], 'active': accounts.available(name), 'eligible': accounts.available(name) and eligible(db, name, now), 'rank': rank(db, name, now), 'meter': {'observed': meter[0], 'source': meter[1], 'windows': json.loads(meter[2]), 'status': meter[3] if 0 <= now - meter[0] <= FRESH_S else 'stale'} if meter else {'status': 'unknown'}, 'backoff': dict(zip(('kind', 'until', 'failures'), backoff)) if backoff else None,
                     'used_percent': used(db, name, now), 'resets_at': min((w['resets_at'] for w in applicable_windows(name, json.loads(meter[2])) if (w.get('resets_at') or 0) > now), default=None) if meter else None,
                     'running': db.execute('SELECT COUNT(*) FROM attempts WHERE account=? AND ended IS NULL', (name,)).fetchone()[0],
                     'non_essential': (lambda ok: 'open' if ok[0] else ok[1])(admits(db, name, {'repo': '', 'title': '', 'ref': ''}, now))})
    plan = []
    for task in db.execute("SELECT * FROM tasks WHERE state='ready' ORDER BY id"):
        task = dict(task)
        scope = accounts.scope(task['repo'], task)
        # The preview is the launch decision itself: accounts.choose() with the usage gate, model pins and canaries.
        account = accounts.choose(db, scope, task)
        gated = [admits(db, r['account'], task, now)[1] for r in rows if r['scope'] == scope and r['eligible']]
        plan.append({'task_id': task['id'], 'ref': task['ref'], 'scope': scope, 'essential': essential(task), 'account': account,
                     'reason': ('measured expiring headroom' if next(r['rank'] for r in rows if r['account'] == account) else 'normal routing; meter unknown or reset unparsed') if account
                     else ('; '.join(g for g in gated if g) or 'no same-scope account fits this task (pin, browser, cooling or capacity)')})
    return {'as_of': now, 'control': control(db), 'accounts': rows, 'allocation': plan, 'policy': 'preference preview, not quantified capacity reservations; existing backlog only; same scope and CLI capabilities; preserve configured models; no credit spending'}


def collect(db):
    from . import accounts
    ensure(db)
    for name, account in accounts.table().items():
        if not accounts.available(name):
            continue
        try:
            meter = codex_meter(account['home']) if account['cli'] == 'codex' else claude_meter(name)
            if meter:
                save(db, name, *meter)
            else:
                old = db.execute('SELECT account FROM account_usage WHERE account=?', (name,)).fetchone()
                if not old:
                    save(db, name, time.time(), account['cli'] + ' meter unavailable', [], 'unknown')
        except (OSError, subprocess.TimeoutExpired, RuntimeError):
            if not db.execute('SELECT account FROM account_usage WHERE account=?', (name,)).fetchone():
                save(db, name, time.time(), account['cli'] + ' probe failed', [], 'unknown')
    return status(db)


def main(argv=None):
    import argparse
    from . import store
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('status', 'collect', 'check', 'pause', 'resume', 'set'), nargs='?', default='status')
    parser.add_argument('args', nargs='*', help='pause: reason words; set: threshold|per_account VALUE')
    args = parser.parse_args(argv)
    db = store.connect()
    by = os.environ.get('USER', '')
    if args.action == 'pause':
        set_control(db, 'paused', ' '.join(args.args) or 'manual pause', by)
    elif args.action == 'resume':
        set_control(db, 'paused', '', by)
    elif args.action == 'set':
        if len(args.args) != 2:
            parser.error('set needs: threshold|per_account VALUE')
        set_control(db, args.args[0], args.args[1], by)
    print(json.dumps(collect(db) if args.action == 'collect' else status(db), indent=2))


if __name__ == '__main__':
    main()
