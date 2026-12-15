"""Nightly Chrome tab tidy: close agent leftovers in Aria's default-profile Chrome, and nothing else (#987).

Every act is bound to the default-profile pid, and the instance set is read again immediately before the close.
Ambiguous tabs stay open. The receipt is the newest entry in STATE; channel_ok means census, close and verify all held.
"""
import argparse, datetime, json, os, plistlib, re, subprocess, sys, tempfile, time
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

EXE = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
DEFAULT_DATA_DIR = str(Path.home() / 'Library/Application Support/Google/Chrome')
STATE = Path.home() / 'Library/Application Support/nexus-jobs/state/tab-tidy.json'
WORK = Path.home() / '.tab-cleanup'
SCRIPT = Path(__file__).with_name('tab_tidy_chrome.js')
LABEL = 'com.nexus.tab-tidy-act'
OFFICE_PORTS = {'8790', '8791', '8795', '8796'}
SEARCH_HOSTS = re.compile(r'^(www\.)?(google\.[a-z.]+|bing\.com|duckduckgo\.com)$')
HERS = re.compile(r'(^|\.)(mail\.google\.com|calendar\.google\.com|docs\.google\.com|drive\.google\.com|slack\.com|'
                  r'youtube\.com|music\.youtube\.com|spotify\.com|claude\.ai|chatgpt\.com)$')
SETTLE_S = 20
ACT_TIMEOUT_S = 150
KEEP_RUNS = 30


def instances(ps_output):
    """Chrome main processes from `ps -axww -o pid=,command=`: [{pid, data_dir, headless, default}]."""
    found = []
    for line in ps_output.splitlines():
        pid, _, command = line.strip().partition(' ')
        command = command.strip()
        if not pid.isdigit() or not (command == EXE or command.startswith(EXE + ' ')) or ' --type=' in command:
            continue
        match = re.search(r'--user-data-dir=(.+?)(?= --|$)', command)
        data_dir = match.group(1).strip('\'"') if match else ''
        headless = '--headless' in command
        found.append({'pid': int(pid), 'data_dir': data_dir or 'default', 'headless': headless,
                      'default': data_dir in ('', DEFAULT_DATA_DIR) and not headless})
    return sorted(found, key=lambda i: i['pid'])


def read_instances():
    return instances(subprocess.run(['/bin/ps', '-axww', '-o', 'pid=,command='], capture_output=True, text=True,
                                    timeout=30, check=True).stdout)


def default_pid(found):
    """The one default-profile pid, else None: two claimants is as ambiguous as none."""
    pids = [i['pid'] for i in found if i['default']]
    return pids[0] if len(pids) == 1 else None


def leftover(url):
    """The agent-leftover class a URL belongs to, or '' when it may be Aria's."""
    parts = urlsplit(url)
    host = (parts.hostname or '').lower()
    if parts.scheme == 'chrome':
        return 'chrome-internal'
    if parts.scheme not in ('http', 'https'):
        return ''
    if host in ('localhost', '127.0.0.1'):
        return '' if str(parts.port or '') in OFFICE_PORTS else 'localhost'
    if host == 'login.tailscale.com':
        return 'tailscale'
    if host == 'accounts.google.com':
        return 'google-sign-in'
    if SEARCH_HOSTS.match(host) and parts.path.rstrip('/') == '/search' and parse_qs(parts.query).get('q'):
        return 'search-results'
    return ''


def plan(first, second):
    """(targets, kept) from two censuses. Only a tab unchanged across both can close; ties resolve to keeping it."""
    before = {(t['id'], t['url']) for t in first}
    targets, kept, seen = [], [], set()
    for tab in sorted(second, key=lambda t: (t['window'], t['index'])):
        duplicate = tab['url'] in seen and not HERS.search(urlsplit(tab['url']).hostname or '')
        seen.add(tab['url'])
        reason = leftover(tab['url']) or ('duplicate' if duplicate else '')
        protected = (tab['index'] == 1 and tab['tabs'] > 1) or (tab['active'] and tab['tabs'] > 1)
        if reason and (tab['id'], tab['url']) in before and not protected:
            targets.append({**tab, 'reason': reason})
        else:
            kept.append(tab)
    return targets, kept


def act(*args, timeout=ACT_TIMEOUT_S):
    """Run one Chrome act as a direct-program LaunchAgent, which is what carries the Automation grant."""
    WORK.mkdir(exist_ok=True)
    domain = f'gui/{os.getuid()}'
    plist = Path.home() / f'Library/LaunchAgents/{LABEL}.plist'
    out, err = WORK / 'act.out', WORK / 'act.err'
    out.unlink(missing_ok=True)
    err.unlink(missing_ok=True)
    plist.write_bytes(plistlib.dumps({'Label': LABEL, 'RunAtLoad': True, 'StandardOutPath': str(out),
                                      'StandardErrorPath': str(err),
                                      'ProgramArguments': ['/usr/bin/osascript', '-l', 'JavaScript', str(SCRIPT), *map(str, args)]}))
    subprocess.run(['launchctl', 'bootout', f'{domain}/{LABEL}'], capture_output=True)
    try:
        subprocess.run(['launchctl', 'bootstrap', domain, str(plist)], capture_output=True, text=True, check=True)
        deadline = time.time() + timeout
        while time.time() < deadline:
            shown = subprocess.run(['launchctl', 'print', f'{domain}/{LABEL}'], capture_output=True, text=True).stdout
            code = re.search(r'last exit code = (\d+)', shown)
            if code:
                if code.group(1) != '0':
                    raise RuntimeError(f'{args[0]} exited {code.group(1)}: {err.read_text()[-300:] if err.exists() else ""}')
                return json.loads(out.read_text())
            time.sleep(1)
        raise RuntimeError(f'{args[0]} timed out after {timeout}s')
    finally:
        subprocess.run(['launchctl', 'bootout', f'{domain}/{LABEL}'], capture_output=True)
        plist.unlink(missing_ok=True)
        out.unlink(missing_ok=True)
        err.unlink(missing_ok=True)


def tidy(read=read_instances, chrome=act, sleep=time.sleep, dry_run=False):
    """One run; returns its receipt. A skip names its reason and closes nothing."""
    receipt = {'tabs_seen': 0, 'closed_count': 0, 'closed': [], 'kept_count': 0, 'channel_ok': False, 'skipped': '',
               'results': {}, 'instances_at_start': [], 'instances_at_close': [], 'dry_run': dry_run}
    start = read()
    receipt['instances_at_start'] = start
    pid = default_pid(start)
    if pid is None:
        receipt['skipped'] = 'no single default-profile Chrome at census'
        return receipt
    first = chrome('census', pid)
    sleep(SETTLE_S)
    second = chrome('census', pid)
    targets, kept = plan(first, second)
    receipt.update(tabs_seen=len(second), kept_count=len(kept), planned=[{'title': t['title'], 'reason': t['reason']} for t in targets])
    at_close = read()
    receipt['instances_at_close'] = at_close
    if default_pid(at_close) != pid:
        receipt['skipped'] = f'default-profile Chrome changed before close (was pid {pid})'
        return receipt
    if dry_run:
        receipt['channel_ok'] = True
        return receipt
    results = {}
    if targets:
        WORK.mkdir(exist_ok=True)
        with tempfile.NamedTemporaryFile('w', dir=WORK, suffix='.json', delete=False) as handle:
            json.dump([{'id': t['id'], 'url': t['url']} for t in targets], handle)
        try:
            results = {r['id']: r['result'] for r in chrome('close', pid, handle.name)}
        finally:
            Path(handle.name).unlink(missing_ok=True)
    closed = [t for t in targets if results.get(t['id']) == 'CLOSED']
    after = {t['id'] for t in chrome('census', pid)}
    receipt.update(closed_count=len(closed), closed=[t['title'] for t in closed], results=results)
    receipt['channel_ok'] = len(closed) == len(targets) and not after & {t['id'] for t in closed}
    return receipt


def record(receipt, path=None):
    path = path or STATE
    try:
        runs = json.loads(path.read_text()).get('runs', [])
    except (OSError, ValueError):
        runs = []
    now = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps({'last_run': now, 'runs': (runs + [{'at': now, **receipt}])[-KEEP_RUNS:]}, indent=1))
    temp.replace(path)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true', help='census and plan, close nothing, record nothing')
    args = parser.parse_args(argv)
    try:
        receipt = tidy(dry_run=args.dry_run)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as e:
        receipt = {'tabs_seen': 0, 'closed_count': 0, 'channel_ok': False, 'skipped': f'route failed: {e}'}
    if not args.dry_run:
        record(receipt)
    print(json.dumps(receipt, indent=1))
    return 0 if receipt['channel_ok'] or receipt['skipped'].startswith(('no single', 'default-profile')) else 1


if __name__ == '__main__':
    sys.exit(main())
