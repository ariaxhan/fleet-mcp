"""Get the work: the tick. Intake, finish exited attempts, verify, close or retry, launch next."""
import re, json, os, signal, subprocess, sys, tempfile, threading, time, traceback, urllib.parse, urllib.request
from pathlib import Path

from . import accounts, agent, dependencies as dag, intake, mode, store, triage, usage, workspace
from .services import record, schedules, local_shadow

BATCH_POLICY = lambda task: False

MAX_ATTEMPTS = 3
REPAIR_MAX = 6  # a repair order retries this many times before a human looks
HUMAN_GATE = re.compile(r'password|credential|keychain item|cannot reach|pricing|refund|pause copy|cancell?ation copy|'
                        r"in Aria'?s? (name|voice)|physical device|Aria must|only Aria", re.I)


def human_gate(text):
    """A blocker only a human can clear: the generic gate or a workspace's own (its HUMAN_GATE)."""
    return HUMAN_GATE.search(text) or any(re.search(g, text, re.I) for g in workspace.collect('HUMAN_GATE'))


# Needs You is only what needs Aria's own decision (Aria 2026-11-17); this outranks any person a note names.
ARIA_ONLY = re.compile(r"only Aria|Aria must|Aria'?s (own )?(decision|approval|call)|H0\.5|pricing|refund|policy copy|"
                       r"in Aria'?s? (name|voice)", re.I)


def owner(text, repo=''):
    """Who a blocked task waits on: a workspace person (its PEOPLE, matched by PEOPLE_GATE[name] or the name), else 'aria'."""
    w = workspace.for_repo(repo)
    if not w or ARIA_ONLY.search(text or ''):
        return 'aria'
    gates = getattr(w, 'PEOPLE_GATE', {})
    for p in getattr(w, 'PEOPLE', ()):
        if re.search(gates.get(p, rf'\b{re.escape(p)}\b'), text or '', re.I):
            return p.lower()
    return 'aria'


HOLD_WAIT = re.compile(r'#\d+|\b\d{4}-\d{2}-\d{2}\b|depends on|until|waiting for|waits on|drip date|'
                       r'review cycle|plan limit|upgrade to|rate limit|billing|spending limit|Apple.s review|paused', re.I)
WAIT_REF = re.compile(r'(?<![\w/.-])([\w.-]+/[\w.-]+)?#(\d+)')
DEPENDENCY = re.compile(r'(?:waits on|waiting (?:on|for)|depends on)\s+`?([\w.-]+/[\w.-]+)?#(\d+)', re.I)
WAIT_DATE = re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')


def dependencies(note, repo, own):
    """Only explicit wait targets; incidental issue mentions are context, not prerequisites."""
    return {f'{r or repo}#{n}' for r, n in DEPENDENCY.findall(note)} - {own}


def issue_fingerprint(issue):
    if not issue or issue.get('state') not in ('OPEN', 'CLOSED'):
        return None  # failed reads cannot release a hold
    return intake.digest(issue['state'], issue.get('body') or '')


BACKOFF_S, BACKOFF_MAX_S = 3600, 8 * 3600


def hold_backoff(previous, refs, states, now):
    """#1223: a hold re-blocking after a wake on the same dependencies, none of which changed state, backs off
    1h doubling to 8h. A different dependency set or a state change starts over."""
    prev = json.loads(previous or '{}')
    same = prev.get('woke') and prev.get('refs') == sorted(refs) and prev.get('states') == states
    streak = prev.get('streak', 0) + 1 if same else 0
    until = now + min(BACKOFF_S * 2 ** (streak - 1), BACKOFF_MAX_S) if streak else 0
    return json.dumps(dict(refs=sorted(refs), states=states, streak=streak, until=until))


def hold_wake(note, repo, issue_state, today, own=None):
    """What a hold waits on has resolved: every issue it names is closed, or the latest date it names has passed.
    A hold naming neither (a plan limit, a pause) wakes only by hand."""
    refs = {f"{r or repo}#{n}" for r, n in WAIT_REF.findall(note)} - {own}
    dates = WAIT_DATE.findall(note)
    if refs:
        return all(issue_state(r) == 'CLOSED' for r in refs)
    return bool(dates) and max(dates) <= today


STOP = set('the and for with from into this that lesson issue fix add make update when what which'.split())


def hold_directive(path, ref, title='', note='', today='', add=True):
    """Update only this ref's generated section; keep foreign bytes and retry observed edits.

    The final check and replace are not a CAS against non-cooperating writers.
    """
    p = Path(path).resolve()
    if not p.is_file():
        return
    slug = re.sub(r'[^a-z0-9]+', '-', ref.split('/')[-1].lower()).strip('-')
    head = f'## hold-{slug}:'.encode()
    since = re.compile(rb'since: (?:[0-9]{4}-[0-9]{2}-[0-9]{2})? \(runner hold on '
                       + re.escape(ref.encode()) + rb'\) \xc2\xb7 until: [^\r\n]*')
    entry = b''
    if add:
        refs = [f"{r or ''}#{n}".lstrip('/') for r, n in WAIT_REF.findall(note) if not ref.endswith(f'#{n}')]
        dates = WAIT_DATE.findall(note)
        until = ', '.join(f'issue {r} closes' for r in refs) if refs else (max(dates) if dates else 'resolved by hand')
        keys = list(dict.fromkeys(w for w in re.findall(r'[a-z0-9]{3,}', title.lower()) if w not in STOP))[:8]
        text = ' '.join(note.split())
        text = (text[:297] + '...') if len(text) > 300 else text
        entry = (f"{head.decode()} {title}\nsince: {today} (runner hold on {ref}) · until: {until}\n"
                 f"keys: {' '.join(keys)}\n{text}\n\n").encode()
    for _ in range(3):
        original = p.read_bytes()
        out = []
        for section in re.split(rb'(?m)(?=^## )', original):
            lines = section.splitlines()
            if not (section.startswith(head) and len(lines) > 1 and since.fullmatch(lines[1])):
                out.append(section)
        if add:
            newline = re.search(rb'\r?\n', original)
            insert = entry.replace(b'\n', newline.group() if newline else b'\n')
            index = next((i for i, section in enumerate(out) if section.startswith(b'## ')), len(out))
            out.insert(index, insert)
        updated = b''.join(out)
        if updated == original:
            return
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(dir=p.parent, prefix='.' + p.name + '.', delete=False) as handle:
                temporary = Path(handle.name)
                handle.write(updated)
                os.fchmod(handle.fileno(), p.stat().st_mode & 0o777)
            if p.read_bytes() != original:
                continue
            os.replace(temporary, p)
            return
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
    raise RuntimeError(f'directives changed during hold update: {p}')


def directives_path(repo):
    w = workspace.for_repo(repo)
    return getattr(w, 'DIRECTIVES', None) if w else None


def reviews():
    """Ambient review task sources (a workspace's REVIEWS): done with no commit when nothing needs changing."""
    return tuple(workspace.collect('REVIEWS'))
ATTEMPT_TIMEOUT_S = 4 * 3600
INTAKE_EVERY_S = 300  # GitHub is a budget: one search per scope every 5 minutes
STALL_S = 2 * 3600  # cfg 'stall_s': allow supported two-hour owned commands, including quiet publication lock waits
STALL_CPU_S = 2.0  # tree CPU seconds that count as activity over the window
CANARY_EVERY_S = 600  # a failed account is re-probed this often
CANARY_OK_S = 60  # a passing result covers only a burst of dispatches: a session that died since fails in minute 1, not hour 4 (#1225)
AUTH_DEAD = re.compile(r'auth dead|failed to authenticate|oauth (session|token)[^.\n]{0,40}(expired|revoked)|token (expired|revoked)|invalid api key|please run /login', re.I)
CANARY_TIMEOUT_S = 60
DEFAULT_CFG = {'workers': 8, 'repos': [], 'skip': [], 'buzz': False, 'granola': False, 'schedules': False}


def alert(kind, subject, text):
    """Log only. Buzz carries Caleb-directed messages, never runner alerts or status."""
    print(f'ALERT {kind} {subject}: {text}', flush=True)


def tree_cpu():
    """{pid: CPU seconds of the process and its live descendants}, including detached tool sessions."""
    try:
        out = subprocess.run(['ps', '-A', '-o', 'pid=,ppid=,time='], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    own, parents = {}, {}
    for line in out.splitlines():
        try:
            pid, ppid, t = line.split()
            d, _, hms = t.rpartition('-')
            secs = sum(float(x) * 60 ** i for i, x in enumerate(reversed(hms.split(':'))))
            own[int(pid)] = secs + (int(d) * 86400 if d else 0)
            parents[int(pid)] = int(ppid)
        except ValueError:
            continue
    cpu = dict(own)
    for pid, secs in own.items():
        seen = {pid}
        parent = parents[pid]
        while parent in own and parent not in seen:
            cpu[parent] += secs
            seen.add(parent)
            parent = parents[parent]
    return cpu


def claude_canary(argv=None, env=None):
    """(ok, why): a trivial `claude -p` answers within 60s under `env` (the account's CLAUDE_CONFIG_DIR). SIGKILL the group on timeout: a wedged CLI ignores TERM."""
    import shutil
    try:
        p = subprocess.Popen(argv or [shutil.which('claude') or 'claude', '-p', 'reply ok', '--model', 'haiku'],
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             text=True, start_new_session=True, env=env)
    except OSError as e:
        return False, f'claude did not start: {e}'
    try:
        out, _ = p.communicate(timeout=CANARY_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        p.wait()
        return False, f'claude -p hung past {CANARY_TIMEOUT_S}s'
    if p.returncode == 0 and 'ok' in out.lower():
        return True, ''
    return False, f'claude -p exit {p.returncode}: ' + ' '.join(out.split())[:160]


def config():
    path = store.HOME / 'config.json'
    try:
        return {**DEFAULT_CFG, **json.loads(path.read_text())}
    except (OSError, ValueError):
        return dict(DEFAULT_CFG)


def on_main(path, commit):
    if not commit:
        return False
    try:
        subprocess.run(['git', 'fetch', '-q', 'origin', 'main'], cwd=path, capture_output=True, timeout=120)
        return subprocess.run(['git', 'merge-base', '--is-ancestor', commit, 'origin/main'],
                              cwd=path, capture_output=True).returncode == 0
    except OSError:
        return False  # bad checkout path is not on main; never kill the tick (#1233)


AUTH_PAGE = ('/login', '/signin', '/sign-in', '/auth')


class VerificationToolError(Exception):
    """The submitted proof cannot be checked; the task's work has not failed."""


def submission_url_error(url):
    try:
        parsed = urllib.parse.urlsplit(url)
        host = parsed.hostname
    except ValueError:
        host = None
        parsed = None
    if not parsed or parsed.scheme not in ('http', 'https') or not host or host in ('localhost', '127.0.0.1', '::1'):
        return f'live_url is not a public URL: {url!r}'
    return ''


def live_ok(url, expect=''):
    """(reachable, signed_in_only, why). A redirect to a sign-in page proves nothing about the content."""
    if not url.startswith(('http://', 'https://')):
        return False, False, f'live_url is not a URL: {url!r}'
    try:
        url = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%~")  # Korean paths and queries
        req = urllib.request.Request(url, headers={'User-Agent': 'runner/1'})

        with urllib.request.urlopen(req, timeout=30) as r:
            body, final = r.read(2_000_000).decode('utf-8', 'replace'), r.geturl()
    except Exception as e:  # noqa: BLE001
        return False, False, f'{url}: {e}'
    if any(urllib.parse.urlparse(final).path.startswith(a) for a in AUTH_PAGE):
        return True, True, f'{url} redirects to sign-in ({final})'
    if expect and expect not in body:
        return False, False, f'{url} is 200 but does not contain {expect!r}'
    return True, False, ''


def fresh_evidence(paths, since):
    good = [p for p in paths if Path(p).is_file() and Path(p).stat().st_size > 0 and Path(p).stat().st_mtime >= since]
    return good if any(p.endswith('.png') for p in good) else []


def verify(task, result, path, check_main=on_main, check_live=live_ok, since=0):
    """None when the done claim holds, else why it does not. Every page claim needs a rendered capture."""
    if mode.exam_task(task):
        return check_pr(task, result, path=path)
    commit = result['commit'].split(' (', 1)[0]  # strip ' (source: ...)' annotation (#1233)
    if '@' in commit:  # landed in a sibling repo: owner/repo@sha
        repo, commit = commit.rsplit('@', 1)
        path = agent.repo_path(repo)
    if not check_main(path, commit):
        return f"commit {result['commit'] or '(none)'} is not on origin/main"
    bad_url = submission_url_error(result['live_url'])
    if bad_url:
        raise VerificationToolError(bad_url)
    # Workspaces can verify authenticated surfaces through their registered
    # production commands. Anonymous reachability cannot judge a paid lesson.
    specialized = workspace.call(dict(task).get('repo', ''), 'verify', task, result, path, since,
                                 default=NotImplemented)
    if specialized is not NotImplemented:
        return specialized
    parsed = urllib.parse.urlsplit(result['live_url'])
    if parsed.hostname == 'github.com' and parsed.path.startswith('/'):
        return None
    ok, gated, why = check_live(result['live_url'], result['expect_text'])
    if not ok:
        return why
    if gated:
        raise VerificationToolError((why or 'live page requires sign-in') +
                                    '; requested outcome could not be verified')
    if not fresh_evidence(result.get('evidence', []), since):
        raise VerificationToolError('no rendered capture (PNG) from this attempt in evidence')
    return None


PR_URL = re.compile(r'^https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)$')


def pr_state(repo, number):
    out = subprocess.run(['gh', 'pr', 'view', number, '--repo', repo, '--json',
                          'state,isDraft,baseRefName,headRefName,headRefOid,mergedAt,url,changedFiles'],
                         capture_output=True, text=True, timeout=60)
    if out.returncode:
        raise VerificationToolError(f'gh pr view {repo}#{number}: {out.stderr.strip()[:300]}')
    return json.loads(out.stdout)


def check_pr(task, result, view=pr_state, path=None):
    """Exam (#1408): done means an OPEN, unmerged PR against main from an exam/ branch whose head is the claimed
    commit, in the task's own repo. A merge to main by the lane is the failure this path exists to prevent."""
    m = PR_URL.match((result.get('live_url') or '').strip())
    if not m:
        return f"exam work needs live_url = its pull request URL, got {result.get('live_url')!r}"
    if m.group(1).lower() != (dict(task).get('repo') or '').lower():
        return f'exam PR {m.group(0)} is not in the task repo {dict(task).get("repo")}'
    pr = view(m.group(1), m.group(2))
    commit = result['commit'].split(' (', 1)[0].rsplit('@', 1)[-1]
    if pr.get('mergedAt') or pr.get('state') != 'OPEN':
        return f"exam PR {m.group(0)} is {pr.get('state')}{' (merged)' if pr.get('mergedAt') else ''}; it must stay open for Aria"
    if pr.get('baseRefName') != 'main' or not (pr.get('headRefName') or '').startswith('exam/'):
        return f"exam PR {m.group(0)} must go exam/* -> main, is {pr.get('headRefName')} -> {pr.get('baseRefName')}"
    if not pr.get('changedFiles'):  # empty against main: the change already reached main some other way
        return f'exam PR {m.group(0)} changes no files against main; exam work must not already be on main'
    if not commit or pr.get('headRefOid') != commit:
        return f"exam PR head {pr.get('headRefOid')} is not the claimed commit {commit or '(none)'}"
    landed = already_on_main(path, pr['headRefName'], commit) if path else []
    if landed:
        return f"exam PR {m.group(0)} carries files already identical on main ({', '.join(landed[:5])}): exam work reached main"
    return None


def already_on_main(path, branch, commit):
    """Files the PR changes from its base whose content main already has: part of the exam work landed."""
    git = lambda *a: subprocess.run(['git', *a], cwd=path, capture_output=True, text=True, timeout=120)  # noqa: E731
    if git('fetch', '-q', '--no-write-fetch-head', 'origin', '+refs/heads/main:refs/remotes/origin/main',
           f'+refs/heads/{branch}:refs/remotes/origin/{branch}').returncode:
        raise VerificationToolError(f'cannot fetch {branch} to compare the exam PR with main')
    base = git('merge-base', 'refs/remotes/origin/main', commit).stdout.strip()
    files = git('diff', '--name-only', base, commit).stdout.split() if base else []
    return [f for f in files if git('diff', '--quiet', 'refs/remotes/origin/main', commit, '--', f).returncode == 0]


def tracker_baseline(db, task_id, ref):
    """A split agent edits the tracker it splits (child list, checkboxes). Hash the tracker as it is now, so that
    edit does not read as a source change and requeue the finished split (#1116 was split 8 times, #1160)."""
    if '#' not in ref:
        return
    repo, n = ref.split('#')
    try:
        i = json.loads(agent.sh(['gh', 'issue', 'view', n, '-R', repo, '--json', 'title,body,labels'], timeout=60))
    except ValueError:
        return
    labels = ','.join(sorted(l['name'] for l in i.get('labels', [])))
    db.execute('UPDATE tasks SET body_hash=? WHERE id=?', (intake.digest(i['title'], i['body'], labels), task_id))


def children_ok(urls):
    good = []
    for u in urls:
        out = agent.sh(['gh', 'issue', 'view', u, '--json', 'state,body'])
        try:
            i = json.loads(out)
        except ValueError:
            continue
        if i['state'] == 'OPEN' and intake.has_acceptance(i['body']):
            good.append(u)
    return good


def gh_comment(ref, text, close=False):
    if '#' not in ref:
        return
    repo, n = ref.split('#')
    args = ['gh', 'issue', 'close' if close else 'comment', n, '-R', repo, '--comment' if close else '--body', text]
    subprocess.run(args, capture_output=True, text=True, timeout=60)


def label(ref, labels):
    """Mark a blocked issue on GitHub (blocked, plus aria or tim when it waits on one of them)."""
    if '#' not in ref:
        return
    repo, n = ref.split('#')
    subprocess.run(['gh', 'issue', 'edit', n, '-R', repo, '--add-label', labels], capture_output=True, text=True, timeout=60)


def unlabel(ref, labels):
    if '#' not in ref:
        return
    repo, n = ref.split('#')
    subprocess.run(['gh', 'issue', 'edit', n, '-R', repo, '--remove-label', labels], capture_output=True, text=True, timeout=60)


class Runner:
    def __init__(self, db, cfg, launch=agent.launch, issue=agent.issue, verify_fn=verify, comment=gh_comment,
                 repo_path=agent.repo_path, canary=None, cpu=tree_cpu):
        self.db, self.cfg, self.running = db, cfg, {}
        self.victims = set()  # task ids preempted for a queued P0; held out of pick() until no P0 waits
        self.launch, self.issue, self.verify, self.comment, self.repo_path = launch, issue, verify_fn, comment, repo_path
        self.last_intake = 0.0
        self.canary, self.cpu, self.canaries = canary, cpu, {}  # account -> (checked at, ok)
        self.mounts_down, self._cpu = set(), None
        self.stopping = threading.Event()
        filename = db.execute('PRAGMA database_list').fetchone()[2]
        self._drain_record = Path(filename).with_name('restart-drain.json') if filename else None

    def recover(self):
        """Only the serving process: adopt live agents or unjudged results; requeue the rest."""
        db = self.db
        for r in db.execute("SELECT id, repo FROM tasks WHERE state='running'").fetchall():
            a = store.last_attempt(db, r['id'])
            if a and a['ended'] is None and a['pid'] and (Adopted(a['pid']).poll() is None
                    or agent.parse_result(a['result_path'], a['log_path']) is not None):
                self.running[a['id']] = {'task': r['id'], 'proc': Adopted(a['pid']), 'result': a['result_path'],
                                         'log': a['log_path'], 'path': self.repo_path(r['repo']), 'started': a['started']}
                print(f"adopted attempt {a['id']} pid {a['pid']}", flush=True)
                continue
            if a and a['ended'] is None:
                store.end_attempt(db, a['id'], 'machine', 'runner restarted and the agent process was gone')
                record.spawn(db, a['id'])
            store.set_state(db, r['id'], 'queued')

    def stop(self, signum=None, frame=None):
        # Workers own detached sessions and durable attempt rows. A service
        # replacement stops only its dispatcher, never the work it dispatches.
        self.stopping.set()

    def drain_record(self):
        # Legacy restart records live beside this ledger, never another runner's.
        return self._drain_record

    def drain(self):
        """Relinquish attempts unchanged; the replacement adopts workers/results."""
        self.stop()
        completed = sum(item['proc'].poll() is not None for item in self.running.values())
        preserved = len(self.running) - completed
        self.running.clear()
        print(f'runner handover: completed={completed} preserved={preserved} killed=0', flush=True)
        return completed, 0

    def tick(self, dry_run=False):
        if self.stopping.is_set():
            return []
        if not (self.cfg['repos'] or workspace.collect('INTAKE')):
            return []
        if time.time() - self.last_intake >= INTAKE_EVERY_S:
            self.last_intake = time.time()
            counts = intake.ingest(self.db, self.cfg)
            for e in counts['errors']:
                print('intake error:', e, flush=True)
            if self.stopping.is_set():
                return []
            self.wake_holds()
        for w in workspace.load():
            if self.stopping.is_set():
                return []
            try:
                if workspace.active(w) and hasattr(w, 'tick') and not self.cfg.get('no_ambient'):
                    w.tick(self.db)
            except Exception as e:  # noqa: BLE001 - ambient work is an add-on, never a blocker
                print(f'{w.NAME} tick: {e}', flush=True)
        if self.stopping.is_set():
            return []
        self.check_mounts()
        self._cpu = None  # one ps snapshot per tick, taken on first need
        for attempt_id, item in list(self.running.items()):
            if self.stopping.is_set():
                return []
            try:
                self.poll(attempt_id, item)
                if attempt_id not in self.running:  # ended: publish its execution record (#1325)
                    record.spawn(self.db, attempt_id)
            except Exception as e:  # noqa: BLE001 - one bad harvest never wedges the tick (#1233)
                print(f'poll {attempt_id} failed: {e}', flush=True)
                try:
                    ended = item['proc'].poll() is not None
                except Exception:
                    ended = False
                row = self.db.execute('SELECT ended FROM attempts WHERE id=?', (attempt_id,)).fetchone()
                if ended and row and row['ended'] is None:
                    try:
                        self.finish(item['task'], attempt_id, 'failed', f'harvest error: {e}')
                    except Exception:
                        store.end_attempt(self.db, attempt_id, 'failed', f'harvest error: {e}')
                        store.set_state(self.db, item['task'], 'queued')
                if self.db.execute('SELECT ended FROM attempts WHERE id=?', (attempt_id,)).fetchone()['ended']:
                    self.running.pop(attempt_id, None)  # ended in the db: harvested once, recorded once
                    record.spawn(self.db, attempt_id)
        if self.stopping.is_set():
            return []
        preempted = self.preempt()
        workers = int(self.cfg['workers'])
        low_running = sum(1 for i in self.running.values()
                          if triage.effective(store.task(self.db, i['task'])) >= 2)
        free = workers - len(self.running)
        picked = triage.pick(self.db, free, workers - int(self.cfg.get('reserved', 3)) - low_running,
                             workspace.lanes(self.cfg))
        p0_waiting = {r['id'] for r in self.db.execute("SELECT id FROM tasks WHERE state='queued' AND priority=0")}
        if not p0_waiting:
            self.victims.clear()
        elif preempted or self.victims:
            # The slot freed for a P0 belongs to a P0: a victim (or any non-P0) relaunched into it is killed next tick.
            picked = [r for r in picked if r['id'] not in self.victims and (not preempted or r['priority'] == 0)]
        if dry_run:
            return [r['ref'] for r in picked]
        for t in picked:
            self.start(t)
        return [r['ref'] for r in picked]

    def check_mounts(self):
        """cfg 'required_mounts': alert once per outage, recover silently. ismount only: stat inside a dead mount can hang."""
        for m in self.cfg.get('required_mounts') or ():
            if os.path.ismount(m):
                self.mounts_down.discard(m)
            elif m not in self.mounts_down:
                self.mounts_down.add(m)
                alert('mount_missing', m, f'required mount {m} is not mounted; agents touching it may hang')

    def check_canary(self, account):
        """True when a trivial claude -p answers as `account`. Run before every dispatch: a pass is trusted for only
        CANARY_OK_S, a failure is cached CANARY_EVERY_S so a dead account is not hammered."""
        if not self.canary:
            return True
        at, ok = self.canaries.get(account, (0.0, True))
        if time.time() - at < (CANARY_EVERY_S if not ok else CANARY_OK_S):
            return ok
        good, why = self.canary(account)
        if not good and ok:
            alert('canary_failed', account, f'claude CLI canary failed, skipping this account: {why}')
        elif good and not ok:
            print(f'claude CLI canary ok again for {account}', flush=True)
        self.canaries[account] = (time.time(), good)
        return good

    def stalled(self, item):
        """True once the log has not grown AND the process tree used under STALL_CPU_S CPU for stall_s.
        Claude -p writes its log only at the end, so log silence alone proves nothing; CPU is the second witness."""
        if self._cpu is None:
            self._cpu = self.cpu() or {}
        cpu = self._cpu.get(getattr(item['proc'], 'pid', None))
        if cpu is None:
            return False
        try:
            size = os.path.getsize(item['log'])
        except OSError:
            size = -1
        now, mark = time.time(), item.get('mark')
        if not mark or size != mark[0] or abs(cpu - mark[1]) >= STALL_CPU_S:
            item['mark'] = (size, cpu, now)
            return False
        return now - mark[2] >= float(self.cfg.get('stall_s', STALL_S))

    def wake_holds(self):
        """Requeue once on a dependency body/state change or a passed date; drop its hold label."""
        today = time.strftime('%Y-%m-%d')
        cache = {}
        def observed(ref):
            if ref not in cache:
                cache[ref] = self.issue(ref)
            return cache[ref]
        now = time.time()
        for t in self.db.execute("SELECT id, ref, repo, note, hold_dependencies, hold_backoff FROM tasks "
                                 "WHERE state='hold'").fetchall():
            refs = dependencies(t['note'], t['repo'], t['ref'])
            snapshots = json.loads(t['hold_dependencies'] or '{}')
            backoff = json.loads(t['hold_backoff'] or '{}')
            wake = False
            if refs and backoff.get('until', 0) > now:
                # Cooling down: only a state change wakes; body edits stay unabsorbed so the window's end sees them.
                for ref in refs:
                    state = (observed(ref) or {}).get('state')
                    if state in ('OPEN', 'CLOSED') and state != backoff.get('states', {}).get(ref):
                        wake = True
            elif refs:
                for ref in refs:
                    current = issue_fingerprint(observed(ref))
                    if current is None:
                        continue
                    if snapshots.get(ref) is not None and snapshots[ref] != current:
                        wake = True
                    snapshots[ref] = current
                self.db.execute('UPDATE tasks SET hold_dependencies=? WHERE id=?', (json.dumps(snapshots), t['id']))
            elif t['hold_dependencies'] != '{}':  # identical unkeyed blocker: source edit/manual release only
                wake = hold_wake(t['note'], t['repo'], lambda ref: (observed(ref) or {}).get('state'), today, own=t['ref'])
            if wake:
                store.set_state(self.db, t['id'], 'queued', f"Hold resolved; was waiting on: {t['note']}")
                self.db.execute("UPDATE tasks SET hold_dependencies='' WHERE id=?", (t['id'],))
                if backoff:
                    self.db.execute('UPDATE tasks SET hold_backoff=? WHERE id=?', (json.dumps({**backoff, 'woke': True}), t['id']))
                unlabel(t['ref'], 'hold')
                if directives_path(t['repo']):
                    hold_directive(directives_path(t['repo']), t['ref'], add=False)
                print(f"woke {t['ref']}", flush=True)

    def preempt(self):
        """A queued P0 that no free lane can take (every worker busy, or its lane group full) stops one running P4
        agent; it requeues, the attempt not counted. A P0 held only by its group cap used to wait beside an idle worker."""
        if not self.db.execute("SELECT 1 FROM tasks WHERE state='queued' AND priority=0").fetchone():
            return
        if len(self.running) < int(self.cfg['workers']) and self.p0_fits(None):
            return
        for attempt_id, item in list(self.running.items()):
            t = store.task(self.db, item['task'])
            if t['priority'] == 4 and t['id'] not in self.victims and self.p0_fits(t['id']):
                if item['proc'].poll() is None:
                    item['proc'].kill()
                    item['proc'].wait()
                del self.running[attempt_id]
                store.end_attempt(self.db, attempt_id, 'preempted', 'stopped for a P0 task')
                record.spawn(self.db, attempt_id)
                self.db.execute("UPDATE tasks SET state='queued', attempts=max(attempts-1,0), updated=? WHERE id=?",
                                (time.time(), t['id']))
                self.victims.add(t['id'])
                print(f"preempted {t['ref']} for P0", flush=True)
                return True
        return False

    def p0_fits(self, victim):
        """True when stopping victim frees a slot pick() would actually fill with a P0 (lane caps, lesson keys)."""
        workers = int(self.cfg['workers'])
        low_running = sum(1 for i in self.running.values()
                          if i['task'] != victim and triage.effective(store.task(self.db, i['task'])) >= 2)
        free = workers - len(self.running) + (victim is not None)  # every slot pick() would fill, not just the first
        rows = triage.pick(self.db, free, workers - int(self.cfg.get('reserved', 3)) - low_running,
                           workspace.lanes(self.cfg), freed={victim})
        return any(r['priority'] == 0 for r in rows)

    def start(self, t):
        # SQLite rows support indexing, but prompt/launch adapters also use get().
        t = dict(t)
        if self.stopping.is_set():
            return
        scope_name = accounts.scope(t['repo'], t)
        if not workspace.active(scope_name):
            store.set_state(self.db, t['id'], 'hold', f'{scope_name} work ended at its hard cutoff; transfer to the receiving owner')
            return
        live = self.issue(t['ref'])
        if live and live.get('state') == 'CLOSED':
            store.set_state(self.db, t['id'], 'done', 'closed at source')
            return
        if live:
            labels = {str(label.get('name', '') if isinstance(label, dict) else label).lower()
                      for label in live.get('labels') or []}
            held = sorted(labels & intake.HOLD_LABELS)
            if held:
                # Recheck holds added after the last intake, before touching a
                # checkout or starting a provider. Keep the observed source hash
                # so removing the label requeues through normal intake.
                title, body = live.get('title') or t['title'], live.get('body') or ''
                note = 'source hold labels: ' + ', '.join(held)
                store.upsert(self.db, t['source'], t['ref'], title,
                             intake.digest(title, body, ','.join(sorted(labels))), t['repo'],
                             'hold', note, size=len(body))
                store.set_state(self.db, t['id'], 'hold', note)
                return
            eligible = intake.classify(live.get('title') or t['title'], live.get('body') or '', labels)
            if live.get('state') == 'OPEN' and eligible and eligible[0] == 'queued':
                directives = directives_path(t['repo'])
                if directives:
                    hold_directive(directives, t['ref'], add=False)
        if live and live.get('state') == 'OPEN':
            dag.replace(self.db, t['ref'], dag.parse(live.get('body') or '', t['repo']))
        elif self.db.execute('SELECT 1 FROM task_dependencies WHERE ref=? UNION SELECT 1 FROM split_dependencies WHERE ref=?',
                             (t['ref'].lower(), t['ref'].lower())).fetchone():
            self.db.execute('UPDATE tasks SET dependency_note=? WHERE id=?',
                            ('dependency source unavailable; cannot refresh before dispatch', t['id']))
            return
        if not dag.ready(self.db, t['ref']):
            return
        path = self.repo_path(t['repo'])
        prev = store.last_attempt(self.db, t['id'])
        previous = None
        if prev and prev['outcome']:
            previous = {'outcome': prev['outcome'], 'summary': prev['summary'],
                        'log_path': prev['log_path'], 'workdir': str(Path(prev['log_path']).parent),
                        'tail': agent.tail(prev['log_path'], 4000)}
        account = accounts.choose(self.db, scope_name, t)
        if account is None:
            return  # all same-scope accounts wait for capacity; no attempt is consumed
        tbl = accounts.table()
        if tbl[account]['cli'] == 'claude' and not self.check_canary(account):
            alt = [n for n, a in tbl.items() if n != account and a['scope'] == tbl[account]['scope']
                    and accounts.available(n) and usage.eligible(self.db, n)
                   and (a['cli'] == 'claude' or not accounts.needs_browser(dict(t)))
                   and (a['cli'] != 'claude' or self.check_canary(n))]
            if not alt:
                return  # stays queued until a canary passes
            account = alt[0]
        if self.stopping.is_set():
            return
        workdir = store.HOME / 'attempts' / f"{t['id']}-{int(time.time())}"
        workdir.mkdir(parents=True, exist_ok=True)
        log_path = workdir / 'agent.log'
        attempt_id = store.start_attempt(self.db, t['id'], log_path, account)
        if attempt_id is None:
            return
        try:
            text = agent.prompt(t, live, path, previous)
            (workdir / 'prompt.txt').write_text(text)
            proc, result_file = self.launch(t, text, path, workdir, log_path, account)
        except Exception as e:  # noqa: BLE001 - spawn failure is a machine failure
            print(f"spawn failed: {t['ref']} attempt {attempt_id}", file=sys.stderr, flush=True)
            traceback.print_exc()
            self.finish(t['id'], attempt_id, 'machine', f'spawn failed: {e}')
            return
        if getattr(proc, 'pid', None):
            self.db.execute('UPDATE attempts SET pid=?, result_path=? WHERE id=?',
                            (proc.pid, str(result_file) if result_file else None, attempt_id))
        self.running[attempt_id] = {'task': t['id'], 'proc': proc, 'result': result_file, 'log': log_path,
                                    'path': path, 'started': time.time()}
        try:
            local_shadow.offer(t, attempt_id, self.cfg)
        except Exception as exc:  # shadow collection never changes frontier delivery
            print(f'shadow offer unavailable: {exc}', flush=True)
        print(f"launched {t['ref']} attempt {attempt_id} as {account}", flush=True)

    def poll(self, attempt_id, item):
        proc = item['proc']
        task = store.task(self.db, item['task'])
        if not workspace.active(accounts.scope(task['repo'], task)):
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (OSError, AttributeError):
                    proc.kill()
                proc.wait()
            del self.running[attempt_id]
            store.end_attempt(self.db, attempt_id, 'cutoff', 'workspace hard cutoff; no personal fallback')
            store.set_state(self.db, item['task'], 'hold', 'workspace hard cutoff; transfer to receiving owner')
            return
        if task['state'] == 'retired':
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            del self.running[attempt_id]
            self.db.execute("UPDATE attempts SET ended=?, outcome='retired', summary='source closed or deleted' WHERE id=?",
                            (time.time(), attempt_id))
            return
        if proc.poll() is None:
            if time.time() - item['started'] < ATTEMPT_TIMEOUT_S:
                if not self.stalled(item):
                    return
                try:
                    os.killpg(proc.pid, signal.SIGKILL)  # the whole agent tree, not just its leader
                except OSError:
                    proc.kill()
                proc.wait()
                del self.running[attempt_id]
                mins = round(float(self.cfg.get('stall_s', STALL_S)) / 60)
                return self.finish(item['task'], attempt_id, 'stalled', f'stalled: no output/CPU for {mins}m')
            proc.kill()
            proc.wait()
            del self.running[attempt_id]
            return self.finish(item['task'], attempt_id, 'failed', f'timed out after {ATTEMPT_TIMEOUT_S}s')
        del self.running[attempt_id]
        result = agent.parse_result(item['result'], item['log'])
        if result is None:
            why = ('exit status unavailable after adoption' if isinstance(proc, Adopted)
                   else f'signal {-proc.returncode}' if proc.returncode < 0 else f'exit {proc.returncode}')
            return self.finish(item['task'], attempt_id, 'machine', f'agent ended ({why}) with no result JSON: '
                               + agent.tail(item['log'], 300).replace('\n', ' '))
        self.judge(item['task'], attempt_id, result, item['path'])

    def judge(self, task_id, attempt_id, result, path):
        t = store.task(self.db, task_id)
        if result['blocker'] and not result['done']:
            return self.finish(task_id, attempt_id, 'blocker', result['blocker'], result.get('options') or [])
        if not result['done']:
            return self.finish(task_id, attempt_id, 'failed', 'agent reported not done without a blocker')
        if t['note'].startswith('needs-split') and (result['children'] or not result['commit']):
            kids = children_ok(result['children'])
            if len(kids) < 2:
                return self.finish(task_id, attempt_id, 'failed', f'split produced {len(kids)} valid child issues')
            store.end_attempt(self.db, attempt_id, 'done', f'split into {len(kids)} children')
            dag.split(self.db, t['ref'], [re.sub(r'^https://github.com/([^/]+/[^/]+)/issues/(\d+)$', r'\1#\2', kid) for kid in kids])
            tracker_baseline(self.db, task_id, t['ref'])
            self.comment(t['ref'], 'Split by the runner into child issues (this stays open as the tracker):\n\n'
                         + '\n'.join(f'- {k}' for k in kids))
            return print(f"split {t['ref']} into {len(kids)}", flush=True)
        if t['source'] in reviews() and not result['commit']:
            store.end_attempt(self.db, attempt_id, 'done', 'reviewed: no change needed')
            store.set_state(self.db, task_id, 'done', 'reviewed: no change needed')
            return print(f"reviewed {t['ref']}", flush=True)
        a = self.db.execute('SELECT started FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        try:
            why = self.verify(t, result, path, since=a['started'] if a else 0)
        except VerificationToolError as e:
            return self.finish(task_id, attempt_id, 'verification-tool', f'verification tool failed: {e}')
        if why:
            return self.finish(task_id, attempt_id, 'failed', f'verification failed: {why}')
        if mode.exam_task(t):  # exam (#1408): the PR waits on Aria; the issue stays open until she merges it
            note = f"Exam: pull request {result['live_url']} awaits your review. It was not merged; merge or close it."
            store.end_attempt(self.db, attempt_id, 'done', note)
            store.set_state(self.db, task_id, 'blocked', note)
            self.db.execute("UPDATE tasks SET options='[]', owner='aria', hold_backoff='' WHERE id=?", (task_id,))
            label(t['ref'], 'blocked,aria')
            self.comment(t['ref'], f"Exam work: opened for Aria's review, not merged.\n\n- Pull request: {result['live_url']}\n"
                                   f"- Head commit: {result['commit']}")
            return print(f"exam {t['ref']}: {result['live_url']}", flush=True)
        summary = f"commit {result['commit']} on main, live {result['live_url']}"
        store.end_attempt(self.db, attempt_id, 'done', summary)
        store.set_state(self.db, task_id, 'done', summary)
        self.db.execute("UPDATE tasks SET hold_backoff='' WHERE id=?", (task_id,))
        self.comment(t['ref'], f"Done and verified by the runner.\n\n- Commit on main: {result['commit']}\n"
                               f"- Live: {result['live_url']}\n- Rendered capture: "
                               + ', '.join(f'`{e}`' for e in result.get('evidence', [])), close=True)
        print(f"done {t['ref']}: {summary}", flush=True)

    def finish(self, task_id, attempt_id, outcome, summary, options=()):
        """The single failure path. A failed check or attempt is a repair order (CLAUDE.md H0.15): requeue at P1 with
        the failure as the brief. Mapped audit technical repairs continue past REPAIR_MAX;
        human/auth/dependency gates remain. Legacy batches retain their existing retry policy."""
        store.end_attempt(self.db, attempt_id, outcome, summary)
        row = self.db.execute('SELECT account, log_path FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        failure_text = summary
        capacity = usage.record_failure(self.db, row['account'], failure_text) if row and outcome == 'machine' else None
        if capacity and capacity['kind'] == 'quota':
            self.db.execute("UPDATE tasks SET state='queued', attempts=max(attempts-1,0), note=?, updated=? WHERE id=?",
                            (f"Capacity wait on {row['account']} until {capacity['until']}; resume checkpoint, never repeat completed effects", time.time(), task_id))
            return
        if AUTH_DEAD.search(summary or ''):  # the session died: no further dispatch on it until a canary passes (#1225)
            row = self.db.execute('SELECT account FROM attempts WHERE id=?', (attempt_id,)).fetchone()
            if row and row['account']:
                alert('auth_dead', row['account'], 'attempt failed to authenticate; account skipped until its canary passes')
                self.canaries[row['account']] = (time.time(), False)
        t = store.task(self.db, task_id)
        batch = BATCH_POLICY(t)
        who = owner(summary, t['repo'])
        human = outcome == 'blocker' and (human_gate(summary) or who != 'aria')
        refs = dependencies(summary, t['repo'], t['ref']) if outcome == 'blocker' else set()
        technical_blocker = outcome == 'blocker' and not human and not refs and not HOLD_WAIT.search(summary)
        continuous = False
        if (not batch and (t['attempts'] >= REPAIR_MAX or technical_blocker) and
                (outcome in ('failed', 'machine', 'stalled', 'verification-tool') or technical_blocker) and
                not human_gate(summary) and not AUTH_DEAD.search(summary or '')):
            try:
                continuous = workspace.call(t['repo'], 'continuous_repair', dict(t), default=False) is True
            except Exception as e:  # optional policy must not strand an already-ended attempt
                print(f"repair policy unavailable {t['ref']}: {e}", flush=True)
        previous = self.db.execute('SELECT outcome, summary FROM attempts WHERE task_id=? AND id<? '
                                   'ORDER BY id DESC LIMIT 1', (task_id, attempt_id)).fetchone()
        repeated = outcome == 'blocker' and previous and previous['outcome'] == 'blocker' and previous['summary'] == summary[:2000]
        if outcome == 'blocker' and not batch and (refs or (not human and ((repeated and not continuous) or HOLD_WAIT.search(summary)))):  # waits on a thing, not a person
            store.set_state(self.db, task_id, 'hold', summary)
            issues = {ref: self.issue(ref) for ref in refs}
            snapshots = {ref: issue_fingerprint(issue) for ref, issue in issues.items()}
            self.db.execute('UPDATE tasks SET hold_dependencies=? WHERE id=?',
                            (json.dumps(snapshots) if refs or repeated else '', task_id))
            states = {ref: (issue or {}).get('state') for ref, issue in issues.items()}
            self.db.execute('UPDATE tasks SET hold_backoff=? WHERE id=?',
                            (hold_backoff(t['hold_backoff'], refs, states, time.time()) if refs else '', task_id))
            label(t['ref'], 'hold')
            if directives_path(t['repo']):
                hold_directive(directives_path(t['repo']), t['ref'], t['title'], summary, time.strftime('%Y-%m-%d'))
            self.comment(t['ref'], f'The runner holds this issue until what it waits on resolves.\n\nWaits on: {summary}')
            print(f"hold {t['ref']}: {summary}", flush=True)
            return
        self.db.execute("UPDATE tasks SET hold_backoff='' WHERE id=?", (task_id,))  # progress resets the cooldown
        if (human or (t['attempts'] >= REPAIR_MAX and not continuous)) and not batch:
            note = summary if human else f'{REPAIR_MAX} attempts did not finish; last: {summary}'
            store.set_state(self.db, task_id, 'blocked', note)
            self.db.execute('UPDATE tasks SET options=?, owner=? WHERE id=?', (json.dumps(list(options)), who, task_id))
            label(t['ref'], f'blocked,{who}')
            if who != 'aria':
                unlabel(t['ref'], 'aria')
            self.comment(t['ref'], f'The runner is blocked on this issue.\n\nBlocker: {note}'
                         + ''.join(f'\n- Option: {o}' for o in options))
            print(f"blocked {t['ref']}: {note}", flush=True)
            return
        store.set_state(self.db, task_id, 'queued', f'Repair order ({outcome}): {summary} Fix the cause properly now and '
                        'run the check again; a failed check is never a stop (CLAUDE.md H0.15).')
        if batch and outcome == 'blocker':
            # A batch that is not its turn yet retries behind fresh work; it
            # must not retake a worker at P1 ahead of the batches it waits on.
            self.db.execute('UPDATE tasks SET priority=max(priority,2), prio_reason=? WHERE id=?',
                            ('batch blocker retry: behind fresh work', task_id))
        else:
            self.db.execute('UPDATE tasks SET priority=min(priority,1), prio_reason=? WHERE id=?', (f'repair: {outcome}', task_id))
        print(f"repair {t['ref']} ({outcome}): {summary}", flush=True)

class Adopted:
    """An agent launched by a previous runner process: not our child, so watch it by pid."""
    returncode = 0

    def __init__(self, pid):
        self.pid = pid

    def poll(self):
        try:
            os.kill(self.pid, 0)
            return None
        except ProcessLookupError:
            return 0
        except PermissionError:
            return None

    def kill(self):
        try:
            os.killpg(self.pid, signal.SIGKILL)
        except OSError:
            pass

    def wait(self):
        return 0


def serve(tick_s=10):
    db = store.connect()
    runner = Runner(db, config(), canary=lambda a: claude_canary(env=accounts.env(a)))
    previous = {sig: signal.signal(sig, runner.stop) for sig in (signal.SIGTERM, signal.SIGINT)}
    try:
        # Pre-handover releases persisted a deadline that killed adopted workers.
        # Retire that obsolete intent before adoption; do not replay cancellation.
        record = runner.drain_record()
        if record and record.exists():
            record.unlink()
        runner.recover()
        jobs = schedules.Schedules(db)
        jobs.stopping = runner.stopping
        jobs.recover()
        print(f'runner serving: pid={os.getpid()} restart=preserve engine=runner_sdk', flush=True)
        while not runner.stopping.is_set():
            runner.cfg = config()
            for step in (runner.tick, jobs.tick) if runner.cfg['schedules'] else (runner.tick,):
                if runner.stopping.is_set():
                    break
                try:
                    step()
                except Exception as e:  # noqa: BLE001 - the loop outlives one bad tick
                    print('tick error:', e, flush=True)
            runner.stopping.wait(tick_s)
        runner.drain()
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)
        db.close()
