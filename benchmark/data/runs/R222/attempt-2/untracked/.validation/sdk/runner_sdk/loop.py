"""Get the work: the tick. Intake, finish exited attempts, verify, close or retry, launch next."""
import re, json, os, shutil, signal, subprocess, sys, threading, time, traceback, urllib.parse, urllib.request
from pathlib import Path

from . import platform, accounts, agent, dependencies as dag, escalate, fallback, health, intake, mode, pipeline, store, triage, trusted_host, usage, workspace, self_heal, infra
from .services import record, schedules, local_shadow

OWNER = 'user'
HUMAN_GATE = re.compile(r'password|credential|keychain item|cannot reach|pricing|refund|pause copy|cancell?ation copy|'
                        r"in (the )?user'?s? (name|voice)|physical device|user must|only user", re.I)


def human_gate(text):
    """A blocker only a human can clear: the generic gate or a workspace's own (its HUMAN_GATE)."""
    return HUMAN_GATE.search(text) or any(re.search(g, text, re.I) for g in workspace.collect('HUMAN_GATE'))


# Compatibility symbol; hosts may supply their own decision gate.
ARIA_ONLY = re.compile(r"only user|user must|user'?s (own )?(decision|approval|call)|pricing|refund|policy copy|in (the )?user'?s? (name|voice)", re.I)


def owner(text, repo=''):
    """Who a blocked task waits on: a workspace person or the configured owner."""
    w = workspace.for_repo(repo)
    if not w or ARIA_ONLY.search(text or ''):
        return OWNER
    gates = getattr(w, 'PEOPLE_GATE', {})
    for p in getattr(w, 'PEOPLE', ()):
        if re.search(gates.get(p, rf'\b{re.escape(p)}\b'), text or '', re.I):
            return p.lower()
    return OWNER


HOLD_WAIT = re.compile(r'#\d+|\b\d{4}-\d{2}-\d{2}\b|depends on|until|waiting for|waits on|drip date|'
                       r'review cycle|plan limit|upgrade to|rate limit|billing|spending limit|Apple.s review|paused', re.I)
WAIT_REF = re.compile(r'(?<![\w/.-])([\w.-]+/[\w.-]+)?#(\d+)')
DEPENDENCY = re.compile(r'(?:waits on|waiting (?:on|for)|depends on)\s+`?([\w.-]+/[\w.-]+)?#(\d+)', re.I)
WAIT_DATE = re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')


def dependencies(note, repo, own):
    """Only explicit wait targets; incidental issue mentions are context, not prerequisites."""
    return {f'{r or repo}#{n}' for r, n in DEPENDENCY.findall(note)} - {own}


def hold_wake(note, repo, issue_state, today, own=None):
    """Wake only on CLOSED named issues. A bare date is not a check.
    Trusted-host checks belong to their queue and complete the wait when passing."""
    refs = {f"{r or repo}#{n}" for r, n in WAIT_REF.findall(note)} - {own}
    if refs:
        return all(issue_state(r) == 'CLOSED' for r in refs)
    return False


# A wait on a machine condition names no issue, so hold_wake never sees it clear (fleet-mcp#32 sat
# waiting on the Muse reverse tunnel for a day after it came back; nexus-office#1587). Each entry is
# (blocker pattern, probe): the wait wakes when the probe passes. Fixed argv only, never lane text.
def _probe_muse():
    try:
        return subprocess.run(['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10', 'muse', 'true'],
                              capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


MACHINE_WAITS = [
    (re.compile(r'\bMuse\b[^.]{0,80}\b(?:tunnel|ssh|unreachable|offline|down)\b|localhost:2222', re.I), _probe_muse),
]


def machine_wait_cleared(note, waits=None):
    """True when the note names a machine condition (MACHINE_WAITS) and its probe now passes."""
    hits = [probe for rx, probe in (MACHINE_WAITS if waits is None else waits) if rx.search(note or '')]
    return bool(hits) and all(probe() for probe in hits)


NEEDS_FROM_WAIT = re.compile(r'^(On hold -> Needs You|Wait rechecked \d+ times|waits? on\b|Prerequisite already satisfied)', re.I)
OTHER_PEOPLE = {'tim', 'jihyun', 'caleb'}
# A wait whose recheck failed only because the lane that ran it could not reach the check (sandbox,
# no network, no tbs, no signed session, no credentials). Lanes are unconfined gui/501 children since
# 2026-12-09, so the cure is a fresh host attempt, never Needs You (Aria, Dec 10 2026).
CONFINED_WAIT = re.compile(
    r'sandbox|confine|no network|network (?:is )?(?:unreachable|unavailable)|not installed here|no signed session'
    r'|credentials?\b[^.]{0,40}\b(?:unavailable|unreachable|missing)|(?:missing|unavailable|no) (?:authenticated|credentials)'
    r'|is unavailable in this|cannot reach production|trusted[- ](?:runner|host|release)|Studio-capable|production-capable'
    r'|authenticated (?:production|real-surface|verification|render)|outside this lane|workspace authorization', re.I)
HOST_MOVE = 'Wait moved to a host lane that can run the check'
HOST_MOVE_EVERY_S = 86400  # one host attempt per day per task; a second confined failure inside it uses the gate
OTHER_PEOPLE_NOTE = re.compile(r"\b(Tim|Jihyun|Caleb)(?:'s)?\b")


def wait_refs(note, repo, own=None):
    """Every ref the wake check looks at: all #refs in the note, minus the task itself."""
    return {f'{r or repo}#{n}' for r, n in WAIT_REF.findall(note or '')} - {own}


PROCESS_START = time.time()
NOT_CODE_FIXABLE = re.compile(r'protected paths require owner publication|owner publication', re.I)
BUDGET_STOP = re.compile(r'^(?:failure budget spent|\d+ failed attempts today)', re.I)


def runner_code_probe(db, task_id, start=None):
    """(name, ok): the last failure was a machine failure and the runner code it ran through (runner-sdk, or the
    runner's own checkout) has a commit newer than that failure which this process has loaded. Named by SHA, so
    probe_fix releases once per fix, never per tick."""
    start = PROCESS_START if start is None else start
    last = store.last_attempt(db, task_id)
    if not last or last.get('outcome') != 'machine' or not last.get('ended'):
        return None
    if NOT_CODE_FIXABLE.search(last.get('summary') or ''):
        return None  # owner publication / host access: no runner commit fixes it, so a commit never retries it
    for root in (Path(__file__).resolve().parent.parent, Path.cwd()):
        try:
            out = subprocess.run(['git', '-C', str(root), 'log', '-1', '--format=%h %ct'], capture_output=True,
                                 text=True, timeout=10).stdout.split()
        except (OSError, subprocess.SubprocessError):
            continue
        if len(out) == 2 and last['ended'] < int(out[1]) <= start:
            return (f'runner code changed since the machine failure ({root.name}@{out[0]})', True)
    return None


def fingerprint_unchanged(stored, issue_state):
    """(unchanged, current): True only when the stored {ref: state} fingerprint parses
    and every stored ref still shows the same state. A missing, empty, or unparseable
    stored fingerprint counts as changed, so waits written before fingerprints existed
    wake exactly as before and are never stranded."""
    try:
        old = json.loads(stored or '')
    except (ValueError, TypeError):
        return False, {}
    if not isinstance(old, dict) or not old or any(not isinstance(v, str) for v in old.values()):
        return False, {}
    current = {ref: issue_state(ref) for ref in old}
    return current == old, current


def reviews():
    """Ambient review task sources (a workspace's REVIEWS): done with no commit when nothing needs changing."""
    return tuple(workspace.collect('REVIEWS'))
ATTEMPT_TIMEOUT_S = 90 * 60
FLOOR_WAIT_S = 300  # after a disk-floor refusal, no new launches for this long
LAUNCH_INLINE_S = 5  # a launch slower than this finishes off the tick; collect_launches picks it up
INTAKE_EVERY_S = 300  # GitHub is a budget: one search per scope every 5 minutes
STALL_S = 20 * 60  # cfg 'stall_s': no output and no CPU for 20 minutes is a dead lane
STALL_CPU_S = 2.0  # tree CPU seconds that count as activity over the window
CANARY_EVERY_S = 600  # a failed account is re-probed this often
CANARY_OK_S = 60  # a passing result covers only a burst of dispatches: a session that died since fails in minute 1, not hour 4 (#1225)
AUTH_DEAD = re.compile(r'auth dead|failed to authenticate|oauth (session|token)[^.\n]{0,40}(expired|revoked)|token (expired|revoked)|invalid api key|please run /login', re.I)
CANARY_TIMEOUT_S = 60
DEFAULT_CFG = {'workers': 8, 'repos': [], 'schedules': False}


def alert(kind, subject, text):
    """Log only. Hosts supply their own notification policy."""
    print(f'ALERT {kind} {subject}: {text}', flush=True)


def tree_cpu():
    """{pid: CPU seconds of the process and its live descendants}, including detached tool sessions."""
    if sys.platform == 'win32':
        return None  # no fabricated CPU measurement; hosts may inject a native sampler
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
                             text=True, env=env, **platform.process_options())
    except OSError as e:
        return False, f'claude did not start: {e}'
    try:
        out, _ = p.communicate(timeout=CANARY_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        try:
            platform.kill_tree(p.pid)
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


SHA = r'[0-9a-f]{4,40}'
SOURCE = re.compile(rf'\(source:\s*([\w.-]+/[\w.-]+)@({SHA})\s*\)')
QUALIFIED = re.compile(rf'([\w.-]+/[\w.-]+)@({SHA})')


def parse_commit(text):
    """(repo, sha) from a result's commit field; repo '' means the task's own repo, sha '' means none (#1233).
    Structured forms only: '<sha>', 'owner/repo@<sha>', or a ' (source: owner/repo@<sha>)' annotation. Free text is
    never split at '@'."""
    text = (text or '').strip()
    m = SOURCE.search(text)
    if m:
        return m.group(1), m.group(2)
    text = text.split(' (', 1)[0]  # any other trailing parenthetical is a note, never part of the commit
    m = QUALIFIED.fullmatch(text)
    if m:
        return m.group(1), m.group(2)
    return ('', text) if re.fullmatch(SHA, text) else ('', '')


def verify(task, result, path, check_main=on_main, check_live=live_ok, since=0):
    """None when the done claim holds, else why it does not. Every page claim needs a rendered capture."""
    if mode.exam_task(task):
        return check_pr(task, result, path=path)
    repo, commit = parse_commit(result['commit'])
    if repo:  # landed in a sibling repo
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


DONE_SUMMARY = re.compile(r'^commit (.*) on main, live (\S*)$')


def reverify(task, summary, check_main=on_main, check_live=live_ok):
    """The daily self-test's surface check of a done task: its commit is still on origin/main and its live page
    still answers. None when it holds. A done with no surface (split, review, closed at source, exam) holds."""
    m = DONE_SUMMARY.match(summary or '')
    if not m:
        return None
    repo, commit = parse_commit(m.group(1))
    if commit and not check_main(agent.repo_path(repo or task['repo']), commit):
        return f'commit {m.group(1)} is no longer on origin/main'
    url = m.group(2)
    if url and not submission_url_error(url) and urllib.parse.urlsplit(url).hostname != 'github.com':
        ok, _gated, why = check_live(url)  # a sign-in redirect still answers
        if not ok:
            return why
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
    commit = parse_commit(result['commit'])[1]
    if pr.get('mergedAt') or pr.get('state') != 'OPEN':
        return f"exam PR {m.group(0)} is {pr.get('state')}{' (merged)' if pr.get('mergedAt') else ''}; it must stay open for {OWNER}"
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
        if i['state'] == 'OPEN' and intake.runnable('', i['body']):
            good.append(u)
    return good


def gh_comment(ref, text, close=False):
    if '#' not in ref:
        return
    repo, n = ref.split('#')
    args = ['gh', 'issue', 'close' if close else 'comment', n, '-R', repo, '--comment' if close else '--body', text]
    subprocess.run(args, capture_output=True, text=True, timeout=60)


# State labels the mirror writes (created on demand when a repo lacks them).
LABEL_COLORS = {'runner:ready': '0E8A16', 'runner:running': '1D76DB', 'runner:waiting': 'FBCA04',
                'runner:needs-human': 'D93F0B', 'runner:done': '6E7781'}


def _ensure_labels(repo, labels):
    """Create labels a repo lacks, so the mirror never fails on a missing label.
    The mirror adds state + owner labels together (e.g. 'runner:needs-human,aria'),
    and gh rejects the whole add when any one of them is missing."""
    for name in (x.strip() for x in labels.split(',')):
        color = LABEL_COLORS.get(name, '6E7781')
        desc = 'Runner v2 task state' if name in LABEL_COLORS else 'Runner task owner'
        subprocess.run(['gh', 'label', 'create', name, '-R', repo, '--color', color,
                        '--description', desc, '--force'],
                       capture_output=True, text=True, timeout=60)


def label(ref, labels):
    """Mirror a state onto the issue (runner:waiting, runner:needs-human, plus its owner). Never read back."""
    if '#' not in ref:
        return
    repo, n = ref.split('#')
    try:
        subprocess.run(['gh', 'issue', 'edit', n, '-R', repo, '--add-label', labels], capture_output=True, text=True, timeout=60, check=True)
    except subprocess.CalledProcessError:
        _ensure_labels(repo, labels)
        try:
            subprocess.run(['gh', 'issue', 'edit', n, '-R', repo, '--add-label', labels], capture_output=True, text=True, timeout=60, check=True)
        except subprocess.CalledProcessError as exc:
            # The log used to show only "exit status 1": carry gh's stderr so the
            # next failure names its cause instead of looking like an access problem.
            detail = (exc.stderr or '').strip().splitlines()
            raise RuntimeError(f'{ref}: gh issue edit failed: {detail[-1] if detail else exc}') from exc


def unlabel(ref, labels):
    if '#' not in ref:
        return
    repo, n = ref.split('#')
    try:
        subprocess.run(['gh', 'issue', 'edit', n, '-R', repo, '--remove-label', labels], capture_output=True, text=True, timeout=60, check=True)
    except subprocess.CalledProcessError:
        pass  # removing a label the repo never had is already the wanted end state; verify below
    result = subprocess.run(['gh', 'issue', 'view', n, '-R', repo, '--json', 'labels'], capture_output=True, text=True, timeout=60, check=True)
    requested = set(labels.lower().split(','))
    remaining = {item['name'].lower() for item in json.loads(result.stdout)['labels']} & requested
    if remaining:
        raise RuntimeError(f'{ref}: labels still present: {sorted(remaining)}')


def mirror(db, ref, op, labels):
    try:
        (label if op == 'label' else unlabel)(ref, labels)
    except Exception as exc:
        print(f'label mirror {op} {ref}: {exc}', flush=True)
        db.execute('INSERT INTO label_mirror_retry(ref,op,labels,created) VALUES(?,?,?,?)',
                   (ref, op, labels, time.time()))


MIRROR_MAX_ATTEMPTS = 10  # identical failures stop here; the give-up is alerted, never looped forever


def retry_label_mirror(db):
    """Best-effort durable mirror delivery; never blocks a DB transition."""
    try:
        for row in db.execute('SELECT * FROM label_mirror_retry ORDER BY id LIMIT 20').fetchall():
            try:
                (label if row['op'] == 'label' else unlabel)(row['ref'], row['labels'])
                print(f"label mirror retry ok {row['ref']}", flush=True)
                db.execute('DELETE FROM label_mirror_retry WHERE id=?', (row['id'],))
            except Exception as exc:
                print(f"label mirror retry {row['ref']}: {exc}", flush=True)
                tries = row['attempts'] + 1
                if tries >= MIRROR_MAX_ATTEMPTS:
                    alert('label_mirror_gave_up', row['ref'],
                          f"mirror {row['op']} {row['labels']} failed {tries} times, last: {exc}; retry dropped, labels will not mirror")
                    db.execute('DELETE FROM label_mirror_retry WHERE id=?', (row['id'],))
                else:
                    db.execute('UPDATE label_mirror_retry SET attempts=attempts+1 WHERE id=?', (row['id'],))
    except Exception as exc:
        print(f'label mirror sweep: {exc}', flush=True)


# Evidence files a finished attempt keeps: the recorder (record.spawn)
# re-parses the result JSON and the log tail after finish(), and the next
# attempt's prompt carries the previous log tail. Everything else in the
# attempt dir is lane output: the repo copy in checkout/, the scrubbed
# home/, the harness auth dir. Aria's rule (Dec 8 2026): a task leaves the
# output it asked for and nothing else, so the workspace goes when the
# attempt ends and a retry always starts from a fresh one.
_EVIDENCE_FILES = frozenset({'agent.log', 'result.json', 'prompt.txt', 'boundary.json', 'schema.json'})


def _attempt_dir_candidate(path, root, task_id):
    """Resolve a candidate attempt dir, or return None if it is not a real
    attempt dir for this task under the attempts root."""
    try:
        resolved = Path(path).resolve()
    except OSError:
        return None
    if resolved == root or root not in resolved.parents or not resolved.is_dir():
        return None
    if not resolved.name.startswith(f"{task_id}-"):
        return None
    return resolved


WIP_REF = 'refs/runner/wip/{}'  # a not-done attempt's commit, kept in canonical for the next attempt (#1587)


def preserve_unfinished_commit(workdir, task_id):
    """Keep a not-done attempt's reported commit before its checkout is deleted (nexus-office#1587: task 740
    returned five blocker commits that existed only in checkout/, so every retry restarted from main).
    Fetches it into the canonical repo (boundary.json) as refs/runner/wip/<task>: a ref only, never main,
    never the working tree or index. Best-effort; returns the preserved SHA or None."""
    try:
        result = json.loads((workdir / 'result.json').read_text())
        rec = json.loads((workdir / 'boundary.json').read_text())
        sha = str(result.get('commit') or '').strip()
        canonical, checkout = Path(rec['canonical']), Path(rec['checkout'])
        # owner/repo@sha: work in a sibling checkout (task 1518 recovered fleet-mcp#32 as fleet-mcp@468c4c79,
        # which was then deleted with siblings/). Keep it in that sibling's canonical repo.
        sib = re.fullmatch(r'[\w.-]+/([\w.-]+)@([0-9a-f]{40})', sha)
        if sib:
            entry = (rec.get('siblings') or {}).get(sib.group(1)) or {}
            if not entry:
                return None
            sha, canonical, checkout = sib.group(2), Path(entry['canonical']), Path(entry['checkout'])
            if not checkout.resolve().is_relative_to(workdir.resolve()):
                return None
        elif checkout.resolve() != (workdir / 'checkout').resolve():
            return None
        if result.get('done') or not re.fullmatch(r'[0-9a-f]{40}', sha) or not (checkout / '.git').exists():
            return None
        pin = ['/usr/bin/git', '-c', 'core.hooksPath=/dev/null', '-c', 'core.fsmonitor=false']

        def run(cwd, *args):
            return subprocess.run([*pin, *args], cwd=cwd, capture_output=True, text=True, timeout=120)
        if run(checkout, 'cat-file', '-e', f'{sha}^{{commit}}').returncode:
            return None
        if run(checkout, 'update-ref', 'refs/runner/wip', sha).returncode:
            return None
        ref = WIP_REF.format(task_id)
        if run(canonical, 'fetch', '--no-tags', '--no-write-fetch-head', '--no-recurse-submodules',
               str(checkout), f'+refs/runner/wip:{ref}').returncode:
            return None
        print(f'attempt commit {sha} preserved as {ref} in {canonical}', flush=True)
        return sha
    except Exception as e:  # noqa: BLE001 - preservation never breaks cleanup
        print(f'attempt commit preservation failed for {workdir}: {e}', flush=True)
        return None


def drop_attempt_workspace(db, attempt_id):
    """Delete a finished attempt's workspace, keeping only its evidence files.

    The DB attempt row (outcome, summary, commit) is untouched; only files
    under store.HOME/'attempts' go. Covers the attempt's own dir (parent of
    its log_path) and any spawn-retry dir named {task}-{epoch}-{attempt}-retry.
    Best-effort and idempotent: never raises, so accounting never fails
    because cleanup failed. Returns True if anything was removed.
    """
    try:
        row = db.execute('SELECT task_id, log_path FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        if row is None:
            return False
        task_id = row['task_id']
        root = (store.HOME / 'attempts').resolve()
        dirs = []
        main = _attempt_dir_candidate(Path(row['log_path']).parent, root, task_id)
        if main is not None:
            dirs.append(main)
        try:
            for entry in root.iterdir():
                if entry.is_symlink() or not entry.is_dir():
                    continue
                if entry.name.startswith(f"{task_id}-") and entry.name.endswith(f"-{attempt_id}-retry"):
                    cand = _attempt_dir_candidate(entry, root, task_id)
                    if cand is not None and cand not in dirs:
                        dirs.append(cand)
        except OSError:
            pass
        removed = False
        for workdir in dirs:
            preserve_unfinished_commit(workdir, task_id)
            try:
                entries = sorted(workdir.iterdir())
            except OSError as e:
                print(f'attempt workspace cleanup failed for {workdir}: {e}', flush=True)
                continue
            for entry in entries:
                if entry.name in _EVIDENCE_FILES:
                    continue
                try:
                    if entry.is_dir() and not entry.is_symlink():
                        shutil.rmtree(entry)
                    else:
                        entry.unlink()
                    removed = True
                except OSError as e:
                    print(f'attempt workspace cleanup failed for {entry}: {e}', flush=True)
        return removed
    except Exception as e:  # noqa: BLE001 - cleanup never breaks accounting
        print(f'attempt workspace cleanup failed for attempt {attempt_id}: {e}', flush=True)
        return False


class Runner:
    @property
    def db(self):
        if threading.get_ident() == self._db_owner or not self._db_path:
            return self._main_db
        if not getattr(self._db_local, 'connection', None):
            self._db_local.connection = store.connect(self._db_path)
        return self._db_local.connection

    @db.setter
    def db(self, db):
        self._main_db = db
        self._db_owner = threading.get_ident()
        self._db_path = db.execute('PRAGMA database_list').fetchone()[2] if db is not None else ''
        if not hasattr(self, '_db_local'):
            self._db_local = threading.local()

    def kick_harvest(self):
        # In-memory ledgers cannot be reopened on another thread; harvest stays inline.
        if not self._db_path:
            return self.harvest()
        with self._harvest_lock:
            if self._harvester and self._harvester.is_alive():
                return
            def work():
                try:
                    self.harvest()
                except Exception as exc:
                    print(f'harvester: {exc}', flush=True)
                finally:
                    connection = getattr(self._db_local, 'connection', None)
                    if connection:
                        connection.close()
                        del self._db_local.connection
            self._harvester = threading.Thread(target=work, daemon=True, name='runner-harvest')
            self._harvester.start()

    def __init__(self, db, cfg, launch=agent.launch, issue=agent.issue, verify_fn=verify, comment=gh_comment,
                 repo_path=agent.repo_path, canary=None, cpu=tree_cpu, file_issue=None, check=trusted_host.run,
                 reverify_fn=reverify):
        self.db, self.cfg, self.running, self.launching = db, cfg, {}, {}  # launching: attempt id -> launch job
        # Filing is outbound like commenting: a runner given a test/host comment double never files for real.
        # The default root-cause filing goes through the dedupe gate on this runner's DB.
        if file_issue is not None:
            self.file_issue = file_issue
        elif comment is gh_comment:
            self.file_issue = lambda t, outcome, summary, evidence: file_root_cause(
                t, outcome, summary, evidence, db=self.db)
        else:
            self.file_issue = lambda *a: ''
        self.check, self.reverify = check, reverify_fn
        self.launch, self.issue, self.verify, self.comment, self.repo_path = launch, issue, verify_fn, comment, repo_path
        self.last_intake = 0.0
        self.canary, self.cpu, self.canaries = canary, cpu, {}  # account -> (checked at, ok)
        self.mounts_down, self._cpu = set(), None
        self.stopping = threading.Event()
        self._harvest_lock, self._harvester = threading.Lock(), None
        filename = db.execute('PRAGMA database_list').fetchone()[2]
        self._drain_record = Path(filename).with_name('restart-drain.json') if filename else None

    def recover(self):
        """Only the serving process: adopt live agents or unjudged results; requeue the rest."""
        for r in self.db.execute("SELECT id, ref, repo FROM tasks WHERE state='running'").fetchall():
            self.reclaim(r, 'runner restarted and the agent process was gone')
        self.reconcile_orphans()

    def reclaim_lost(self, now=None):
        """Every tick: a running task whose open attempt this process is neither watching nor launching (lane killed,
        host or runner restart, SSH/tunnel drop, lost poll) is adopted if its process or result still exists,
        otherwise ended as a machine failure and retried through finish(), so the failure budget and ladder still
        apply. Never left sitting in Running (tbs#543, Dec 10 2026). A pending harvest owns its attempt; an attempt
        with no pid is someone's launch until health.LAUNCH_GRACE_S, and a dead pid is reclaimed at once."""
        now = now or time.time()
        tracked = set(self.running) | set(self.launching)
        for r in self.db.execute("SELECT id, ref, repo FROM tasks WHERE state='running'").fetchall():
            a = store.last_attempt(self.db, r['id'])
            if not a or a['ended'] is not None or a['id'] in tracked:
                continue
            if self.db.execute("SELECT 1 FROM harvest_jobs WHERE attempt_id=? AND status='pending'", (a['id'],)).fetchone():
                continue
            if not a['pid'] and now - a['started'] < health.LAUNCH_GRACE_S:
                continue
            why = (f"launch never produced a process ({round((now - a['started']) / 60)}m)" if not a['pid']
                   else f"lane process gone without reporting (pid {a['pid']}; not watched by this runner)")
            self.reclaim(r, why)

    def reclaim(self, r, gone_why):
        db = self.db
        a = store.last_attempt(db, r['id'])
        if a and a['ended'] is None and a['pid'] and (Adopted(a['pid'], a['process_identity']).poll() is None
                or agent.parse_result(a['result_path'], a['log_path']) is not None):
            self.running[a['id']] = {'task': r['id'], 'ref': r['ref'], 'proc': Adopted(a['pid'], a['process_identity']), 'result': a['result_path'],
                                     'log': a['log_path'], 'path': self.repo_path(r['repo']), 'started': a['started']}
            lane = a['lane_id'] or triage.assign_lane(
                db, db.execute('SELECT * FROM tasks WHERE id=?', (r['id'],)).fetchone(), triage.allocation(self.cfg))
            if not a['lane_id']:  # attempts started before lane IDs get one on adoption
                db.execute('UPDATE attempts SET lane_id=? WHERE id=?', (lane, a['id']))
            print(f"adopted attempt {a['id']} pid {a['pid']} lane {lane}", flush=True)
            return
        if a and a['ended'] is not None and a['outcome'] == 'retired':
            return  # no effects for an attempt whose task identity could not be proven
        if a and a['ended'] is not None and a['outcome'] != 'done' and not store.accounted(db, a['id']):
            self.finish(r['id'], a['id'], a['outcome'], a['summary'])
            return
        if a and a['ended'] is None:
            print(f"reclaimed {r['ref']} attempt {a['id']}: {gone_why}", flush=True)
            self.finish(r['id'], a['id'], 'machine', gone_why)
            record.spawn(db, a['id'])
            return
        if not (a and db.execute("SELECT 1 FROM harvest_jobs WHERE attempt_id=? AND status='pending'", (a['id'],)).fetchone()):
            store.set_state(db, r['id'], 'ready')

    def reconcile_orphans(self):
        """Requeue running rows with no unfinished attempt or pending harvest, under the write lock.
        This is a current-row lifecycle invariant, independent of any retired attempt's identity.
        A replacement with its own live attempt is protected; ready rows are never changed.
        """
        self.db.execute('BEGIN IMMEDIATE')
        try:
            self.db.execute("UPDATE tasks SET state='ready', updated=? WHERE state='running' "
                            "AND NOT EXISTS (SELECT 1 FROM attempts a WHERE a.task_id=tasks.id AND a.ended IS NULL) "
                            "AND NOT EXISTS (SELECT 1 FROM harvest_jobs h WHERE h.task_id=tasks.id AND h.status='pending')",
                            (time.time(),))
            self.db.execute('COMMIT')
        except BaseException:
            self.db.rollback()
            raise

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
        for job in list(self.launching.values()):  # a launch thread still running kills what it spawns: no ghost lane
            job['abandoned'] = True
            job['done'].wait(10)
        self.launching.clear()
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
        trusted_host.work(self.db, self.comment, self.check)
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
                if attempt_id not in self.running and not self.db.execute(
                        'SELECT 1 FROM harvest_jobs WHERE attempt_id=?', (attempt_id,)).fetchone():
                    record.spawn(self.db, attempt_id)  # ended without a harvest (timeout, stall, cutoff) (#1325)
            except Exception as e:  # noqa: BLE001 - one bad poll never wedges the tick (#1233)
                print(f'poll {attempt_id} failed: {e}', flush=True)
                try:
                    ended = item['proc'].poll() is not None
                except Exception:
                    ended = False
                row = self.db.execute('SELECT ended,outcome,summary FROM attempts WHERE id=?', (attempt_id,)).fetchone()
                if ended and row and row['ended'] is None:
                    try:
                        self.finish(item['task'], attempt_id, 'failed', f'harvest error: {e}')
                    except Exception:
                        store.end_attempt(self.db, attempt_id, 'failed', f'harvest error: {e}')
                        store.set_state(self.db, item['task'], 'ready')
                if self.db.execute('SELECT ended,outcome,summary FROM attempts WHERE id=?', (attempt_id,)).fetchone()['ended']:
                    self.running.pop(attempt_id, None)  # ended in the db: harvested once, recorded once
                    record.spawn(self.db, attempt_id)
        self.kick_harvest()
        try:
            self.collect_launches()
            self.reclaim_lost()
        except Exception as e:  # noqa: BLE001 - reclaim never wedges the tick
            print(f'reclaim failed: {e}', flush=True)
        self.reconcile_orphans()
        if self.stopping.is_set():
            return []
        self.health()
        # A down dependency never stalls the whole queue (Aria, Dec 9 2026): infra is probed and repaired, a failed
        # self-test files its repair, and unrelated work keeps starting. Nothing here returns before pick.
        infra.tick(self.db, self.cfg)
        free = int(self.cfg['workers']) - len(self.running) - len(self.launching)
        if dry_run:
            return [r['ref'] for r in triage.pick(self.db, free, workspace.lanes(self.cfg),
                                                 reserve=int(self.cfg.get('reserved', 0)),
                                                 pools=triage.allocation(self.cfg))]
        # A pick that does not launch (no account, canary down, DAG) never holds a slot: pick again without it
        # (fleet-mcp#53 Dec 10: four dead picks ahead of it, inside the personal lane cap, froze dispatch for hours).
        picked, tried = [], set()
        while free > 0 and not self.stopping.is_set():
            batch = triage.pick(self.db, free, workspace.lanes(self.cfg), skip=tried,
                                 reserve=int(self.cfg.get('reserved', 0)), pools=triage.allocation(self.cfg))
            if not batch:
                break
            for t in batch:
                tried.add(t['id'])
                picked.append(t)
                before = len(self.running) + len(self.launching)
                self.start(t)
                free -= len(self.running) + len(self.launching) - before
        # A worker still idle: file a repair for a broken dependency instead of waiting on it (Aria, Dec 9 2026).
        self_heal.maybe_run(self.db, int(self.cfg['workers']) - len(self.running) - len(self.launching))
        try:  # blocker-age alarm: a hold over 30 min gets a new fix on a different lane (Aria, Dec 12 2026)
            self_heal.escalate_stale(self.db)
        except Exception as error:  # noqa: BLE001 - the alarm never wedges the tick
            print(f'blocker-age alarm failed: {error}', file=sys.stderr, flush=True)
        return [r['ref'] for r in picked]

    def health(self):
        """Is the runner stuck? One alert per stuck episode; the daily self-test (hourly while draining)."""
        try:
            health.watch(self.db, alert)
            if health.self_test_due(self.db):
                out = health.self_test(self.db, self.reverify, self.recheck, alert)
                if not out['ok']:  # a repair trigger, not a spawn block
                    self.file_self_test_repair(out['failures'])
        except Exception as e:  # noqa: BLE001 - the health check never wedges the tick
            print(f'health check failed: {e}', flush=True)

    def file_self_test_repair(self, failures, file=None):
        text = '; '.join(failures)[:1500]
        def make(deadline):
            title = 'Self-heal: repair failed runner self-test'
            do = f'Fix what makes the runner self-test fail: {text}'
            done = 'The next runner self-test passes (health_records kind=self-test ok=1).'
            locator = 'runner health_records kind=self-test'
            return self_heal.render(title, do, done, [{'text': text, 'source': locator}], locator,
                                    'The self-test failed; the runner kept starting unrelated work.', deadline)
        filed = self_heal.file_repair(self.db, 'self-test', make, file)
        if filed:
            print(f'self-test failed; filed repair {filed}; unrelated work continues', flush=True)
        return filed

    def recheck(self, t):
        """A waiting task's wake condition, evaluated now (a host-check wait is the trusted-host queue's)."""
        if trusted_host.match(t['note']):
            return not trusted_host.pending(self.db, t['id'])
        return hold_wake(t['note'], t['repo'], lambda ref: (self.issue(ref) or {}).get('state'), time.strftime('%Y-%m-%d'),
                         own=t['ref']) or machine_wait_cleared(t['note'])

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
        """Requeue a wait only on a meaningful change (hold_wake); drop its runner:waiting label."""
        retry_label_mirror(self.db)
        self.db.execute("DELETE FROM wait_rechecks WHERE task_id NOT IN (SELECT id FROM tasks WHERE state='waiting')")
        if store.normalize_waits(self.db):  # every waiting task names its blocker (Aria, Dec 10 2026)
            print('normalized waiting notes to their blockers', flush=True)
        today = time.strftime('%Y-%m-%d')
        cache = {}
        def state(ref):
            if ref not in cache:
                cache[ref] = (self.issue(ref) or {}).get('state')
            return cache[ref]
        def wake(t):
            mirror(self.db, t['ref'], 'unlabel', 'runner:waiting')
            self.db.execute('DELETE FROM wait_rechecks WHERE task_id=?', (t['id'],))
            store.set_state(self.db, t['id'], 'ready', f"Wait resolved; was waiting on: {t['note']}")
            self.db.execute("UPDATE tasks SET hold_dependencies='' WHERE id=?", (t['id'],))
            print(f"woke {t['ref']}", flush=True)

        for t in self.db.execute("SELECT id, ref, repo, note, hold_dependencies FROM tasks WHERE state='waiting'").fetchall():
            found = trusted_host.match(t['note'])
            # The trusted-host queue owns any wait with a pending check, whatever the note
            # says now (a person requeue rewrites the note); nothing here wakes it into a lane.
            if found or trusted_host.pending(self.db, t['id']):
                if found and not trusted_host.pending(self.db, t['id']):
                    trusted_host.enqueue(self.db, t['id'], found, trusted_host.not_before(t['note']))
                continue
            # Graph waits are refreshed on pick; only DAG dead/cycle rules escalate them.
            if self.db.execute('SELECT 1 FROM task_dependencies WHERE ref=? UNION '
                               'SELECT 1 FROM split_dependencies WHERE ref=?',
                               (t['ref'].lower(), t['ref'].lower())).fetchone():
                continue
            if t['hold_dependencies']:
                # B6: a lane-reported dependency hold whose DAG rows predate the fix:
                # wake on CLOSED like any dependency wait, but never count a generic recheck.
                if hold_wake(t['note'], t['repo'], state, today, own=t['ref']):
                    # #1216 / 1442: the prerequisite was already satisfied when the wait was
                    # recorded, so no change releases it. Waking would re-dispatch a lane that
                    # blocks on the same already-closed ref; escalate once, with the reason named.
                    unchanged, current = fingerprint_unchanged(t['hold_dependencies'], state)
                    if unchanged:
                        # Aria, Dec 10 2026: a task unblocks when what it waits on is done. The prerequisite was
                        # already CLOSED when the lane stopped (#1216 / 1442), so wake it once per closed set and
                        # issue body; if the lane stops on the same closed refs again, it stays waiting with the
                        # lane's own blocker named (never a redispatch loop, never an unexplained re-wrap).
                        refs = ', '.join(sorted(current))
                        probe = f'prerequisite already closed: {refs}'
                        body_hash = (store.task(self.db, t['id']) or {}).get('body_hash', '')
                        if not self.db.execute('SELECT 1 FROM fix_releases WHERE ref=? AND body_hash=? AND probe=?',
                                               (t['ref'], body_hash, probe)).fetchone():
                            self.db.execute('INSERT INTO fix_releases(ref,body_hash,probe,at) VALUES(?,?,?,?)',
                                            (t['ref'], body_hash, probe, time.time()))
                            store.clear_failure_budget(self.db, t['id'])
                            wake(t)
                        elif not store.wait_blocker(t['note']).startswith('lane stopped again'):
                            store.set_state(self.db, t['id'], 'waiting',
                                            f"lane stopped again after its prerequisite {refs} closed; the lane's "
                                            f"blocker: {store.wait_blocker(t['note'])}")
                    else:
                        wake(t)
                continue
            if self.budget_park(t):
                continue
            if not hold_wake(t['note'], t['repo'], state, today, own=t['ref']) and not machine_wait_cleared(t['note']):
                self.db.execute('INSERT INTO wait_rechecks(task_id,count,last_at) VALUES(?,1,?) '
                                'ON CONFLICT(task_id) DO UPDATE SET count=count+1,last_at=excluded.last_at',
                                (t['id'], time.time()))
                count = self.db.execute('SELECT count FROM wait_rechecks WHERE task_id=?', (t['id'],)).fetchone()[0]
                if count >= 3 and self.move_to_host(t):
                    continue
                if count >= 3:
                    # Ladder step 8/9: re-checked 3 times without clearing.
                    # The gate decides (at most once an hour per task): an
                    # emergency parks to Aria, a Tim/Jihyun/Caleb-only wait
                    # parks to them, anything else keeps waiting and the
                    # recheck count restarts.
                    if not escalate.walked_recently(self.db, t['ref']):
                        self.needs_person(t, OWNER, f"Wait rechecked 3 times without clearing: {t['note']}",
                                          context={'budget_spent': True})
                    self.db.execute('DELETE FROM wait_rechecks WHERE task_id=?', (t['id'],))
                continue
            wake(t)
        self.release_needs(state)

    def budget_park(self, t):
        """A wait whose blocker is a spent failure budget is not a wait on anything a recheck can see. Each pass
        probes for the fix (escalate.probe_fix, plus runner_code_probe) and retries once per fix; an expired budget
        retries. Never re-wrapped by the 3-recheck path (Aria, Dec 10 2026: diagnose, fix, reset, retry; never park)."""
        blocker = store.wait_blocker(t['note'])
        if not BUDGET_STOP.match(blocker):
            return False
        self.db.execute('DELETE FROM wait_rechecks WHERE task_id=?', (t['id'],))
        if not store.budget_spent(self.db, t['ref']):
            store.set_state(self.db, t['id'], 'ready', f'failure budget expired; retrying. Was: {blocker[:300]}')
            print(f"budget expired, retrying {t['ref']}", flush=True)
            return True
        task = store.task(self.db, t['id'])
        if escalate.probe_fix(self.db, task, extra_probes=[lambda: runner_code_probe(self.db, t['id'])]):
            print(f"blocker fixed, retrying {t['ref']}", flush=True)
        elif fallback.try_fallback(self.db, task, f'failure budget spent: {blocker[:160]}'):
            # A parked spent budget falls back like a Ready one (Aria, Dec 10 2026); the streak never expires, so
            # without this a wait sat until someone fixed it by hand (tbs-www#1775, waiting since Dec 9).
            mirror(self.db, t['ref'], 'unlabel', 'runner:waiting')
        return True

    def move_to_host(self, t):
        """A wait (or a wait-born Needs You row) that failed only on lane confinement goes back to ready for a
        lane that runs unconfined on this host, at most once per HOST_MOVE_EVERY_S. Never runner:off, a
        Tim/Jihyun/Caleb item, a human-only Who, or a spent failure budget (another path owns those)."""
        note = t['note'] or ''
        if (not CONFINED_WAIT.search(note) or 'runner:off' in note or 'failure budget spent' in note
                or 'Who can do it: human' in note or OTHER_PEOPLE_NOTE.search(note)
                or (('owner' in t.keys()) and (t['owner'] or '').lower() in OTHER_PEOPLE)):
            return False
        cur = store.task(self.db, t['id'])
        if cur is None or cur['state'] not in ('waiting', store.NEEDS_PERSON):  # the row moved meanwhile
            return False
        if self.db.execute('SELECT 1 FROM state_history WHERE task=? AND reason LIKE ? AND timestamp>?',
                           (t['ref'], HOST_MOVE + '%', time.time() - HOST_MOVE_EVERY_S)).fetchone():
            return False
        for label in ('runner:waiting', 'runner:needs-human'):
            mirror(self.db, t['ref'], 'unlabel', label)
        self.db.execute('DELETE FROM wait_rechecks WHERE task_id=?', (t['id'],))
        store.set_state(self.db, t['id'], 'ready', f"{HOST_MOVE} (unconfined gui/501 lane: network, tbs, keychain, "
                                                   f"signed session). Was: {note}")
        self.db.execute("UPDATE tasks SET hold_dependencies='' WHERE id=?", (t['id'],))
        print(f"moved {t['ref']} to a host lane: its wait failed on confinement", flush=True)
        return True

    def release_needs(self, state):
        """Needs You -> ready when the issue a former wait names closes (Aria, Dec 9 2026: an open
        issue is queued or in Needs You, no third state). Runs inside wake_holds, so at most once
        per INTAKE_EVERY_S. Only wait-born rows; never runner:off, never a Tim/Jihyun/Caleb item,
        never a graph wait (the DAG owns those). The note is kept in the release reason."""
        for t in self.db.execute("SELECT id, ref, repo, note, owner, hold_dependencies, dependency_note FROM tasks "
                                 "WHERE state=?", (store.NEEDS_PERSON,)).fetchall():
            note = t['note'] or ''
            if not NEEDS_FROM_WAIT.search(note) or 'Who can do it: human' in note:
                continue
            if 'runner:off' in note or (t['owner'] or '').lower() in OTHER_PEOPLE or OTHER_PEOPLE_NOTE.search(note):
                continue
            if self.move_to_host(t):
                continue
            if self.db.execute('SELECT 1 FROM task_dependencies WHERE ref=? UNION '
                               'SELECT 1 FROM split_dependencies WHERE ref=?',
                               (t['ref'].lower(), t['ref'].lower())).fetchone():
                continue
            unchanged, current = fingerprint_unchanged(t['hold_dependencies'], state)
            if unchanged:  # already satisfied when it stopped: the blocker was never this ref
                continue
            refs = (set(current) | wait_refs(note, t['repo'], own=t['ref'])
                    | wait_refs(t['dependency_note'], t['repo'], own=t['ref']))
            if not refs or not all(state(r) == 'CLOSED' for r in refs):
                continue
            mirror(self.db, t['ref'], 'unlabel', 'runner:needs-human')
            store.set_state(self.db, t['id'], 'ready',
                            f"Blocker closed ({', '.join(sorted(refs))}); released from Needs You. Was: {note}")
            self.db.execute("UPDATE tasks SET hold_dependencies='' WHERE id=?", (t['id'],))
            print(f"released {t['ref']} from needs-human: {', '.join(sorted(refs))} closed", flush=True)

    def start(self, t):
        """Guarded entry: a start() exception before any lane ran is counted against the
        task's budget (never silently re-picked every tick). See _start_failed."""
        try:
            return self._start(t)
        except Exception as e:  # noqa: BLE001 - one bad start never wedges the tick
            try:
                self._start_failed(t, e)
            except Exception as e2:  # noqa: BLE001 - accounting must never wedge the tick
                print(f'start failure accounting failed: {e2}', flush=True)
            return None

    def _start_failed(self, t, exc):
        """Count a start() exception against the task's failure budget. A task whose
        start_attempt already claimed it is accounted through the normal finish path;
        a task still ready gets its signature + streak recorded, and at budget it stops
        in Needs person through the same root-cause filing path as three_strikes."""
        try:
            task_id = t['id']
        except Exception:
            print(f'start failed for unknown task: {exc!r}', flush=True)
            return
        try:
            task = store.task(self.db, task_id)
            if task is None:
                return
            last = store.last_attempt(self.db, task_id)
            if task['state'] == 'running' and last and last['ended'] is None:
                try:
                    self.finish(task_id, last['id'], 'machine',
                                f'start failed after attempt {last["id"]} began: {type(exc).__name__}: {exc}')
                except Exception:
                    store.end_attempt(self.db, last['id'], 'machine',
                                      f'start failed: {type(exc).__name__}: {exc}')
                    store.set_state(self.db, task_id, 'ready')
                return
            if task['state'] != 'ready':
                return  # start() already moved it (waiting / needs-human / done): nothing to count
            summary = f'start failed: {type(exc).__name__}: {exc}'
            sig = store.signature(task['ref'], 'machine', summary)
            same = store.increment_signature(self.db, sig)
            streak = store.record_failure(self.db, task['ref'], 'machine', summary)
            total = store.failures_today(self.db, task['ref'])
            if same >= store.SIGNATURE_BUDGET or streak >= store.SIGNATURE_BUDGET:
                self.three_strikes(task, 'machine', summary, sig)
            elif total >= store.TASK_BUDGET:
                note = (f'{store.TASK_BUDGET} failed attempts today; no more until a person releases it. '
                        f'Last failure: {summary}')
                # Ladder gate, not an automatic park: the budget stop is a
                # waiting stop unless the failure is an emergency or only
                # Tim/Jihyun/Caleb can clear it.
                self.needs_person(task, OWNER, note, (), context={'budget_spent': True})
            else:
                print(f"start failed ({same}/{store.SIGNATURE_BUDGET} identical): {task['ref']}: {summary}",
                      flush=True)
        except Exception as e2:  # noqa: BLE001 - accounting must never wedge the tick
            print(f'start failure accounting failed: {e2}', flush=True)

    def _start(self, t):
        t = store.task(self.db, t['id'])
        if not t or t['state'] != 'ready':
            return
        if triage.refuse_non_lane(self.db, t):
            return
        if store.budget_spent(self.db, t['ref']) and not store.budget_released(self.db, t):
            # Ladder step 8: probe first -- a stopped task is re-triable when
            # its blocker is fixed. A source edit alone never releases it.
            if escalate.probe_fix(self.db, t):
                store.set_state(self.db, t['id'], 'ready', 'blocker fixed; failure budget released, retrying')
            else:
                self.needs_person(t, OWNER, 'failure budget spent', (),
                                  context={'budget_spent': True})
                return
        if self.stopping.is_set():
            return
        if time.time() < getattr(self, 'floor_wait_until', 0):
            return  # disk floor refused a checkout recently: stay ready, retry after the backoff
        scope_name = accounts.scope(t['repo'], t)
        if not workspace.active(scope_name):
            store.set_state(self.db, t['id'], 'waiting', f'{scope_name} work ended at its hard cutoff; transfer to the receiving owner')
            return
        live = self.issue(t['ref'])
        if live and live.get('state') == 'CLOSED':
            store.set_state(self.db, t['id'], 'done', 'closed at source')
            return
        if live:
            labels = {str(label.get('name', '') if isinstance(label, dict) else label).lower()
                      for label in live.get('labels') or []}
            if intake.RUNNER_OFF in labels:
                # runner:off added after the last intake: recheck before touching a checkout or a provider. Keep the
                # observed source hash so removing the label requeues through normal intake.
                title, body = live.get('title') or t['title'], live.get('body') or ''
                state, note = intake.classify(title, body, labels, t['repo'])
                store.upsert(self.db, t['source'], t['ref'], title, intake.digest(title, body, intake.RUNNER_OFF),
                             t['repo'], state, note, size=len(body))
                store.set_state(self.db, t['id'], state, note)
                return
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
            # No attempt is consumed, but never silently: Dec 10 2026 22:01 PT nine Ready tasks sat with 11 idle
            # workers and an empty log because tbs-claude had no claude-setup-token-tbs. Once per task per reason.
            missing = accounts.missing_credentials(scope_name)
            gated = [r for n, a in accounts.table().items() if a['scope'] == scope_name and accounts.available(n)
                     and usage.eligible(self.db, n) for ok, r in [usage.admits(self.db, n, t)] if not ok]
            why = (f"no brokered credential for {', '.join(missing)} ({', '.join(accounts.table()[n]['oauth_token_keychain'] for n in missing)} missing from keychain)"
                   if missing else ('usage control deferred: ' + '; '.join(gated)) if gated
                   else 'every same-scope account is at capacity or cooling')
            seen = self.__dict__.setdefault('no_account_noted', {})
            if seen.get(t['id']) != why:
                seen[t['id']] = why
                print(f"not started {t['ref']}: no {scope_name} account: {why}", flush=True)
            return
        tbl = accounts.table()
        if tbl[account]['cli'] == 'claude' and not self.check_canary(account):
            alt = [n for n, a in tbl.items() if n != account and a['scope'] == tbl[account]['scope']
                    and accounts.available(n) and usage.eligible(self.db, n) and usage.admits(self.db, n, t)[0]
                   and (a['cli'] == 'claude' or not (accounts.needs_browser(dict(t))
                                                      or accounts.needs_claude_code(dict(t))))
                   and (a['cli'] != 'claude' or self.check_canary(n))]
            if not alt:
                return  # stays queued until a canary passes
            account = alt[0]
        if self.stopping.is_set():
            return
        workdir = store.HOME / 'attempts' / f"{t['id']}-{int(time.time())}"
        workdir.mkdir(parents=True, exist_ok=True)
        log_path = workdir / 'agent.log'
        attempt_id = store.start_attempt(self.db, t['id'], log_path, account, triage.allocation(self.cfg))
        if attempt_id is None:
            return
        # Prompt prep, checkout copy and spawn run off the tick (tbs#543 Dec 10 2026: one TBS prompt took 4m45s and
        # froze polling, harvest and launches for every other lane). A fast launch still completes inline.
        job = {'task': t, 'live': live, 'path': path, 'previous': previous, 'workdir': workdir, 'log_path': log_path,
               'account': account, 'attempt': attempt_id, 'started': time.time(), 'done': threading.Event(),
               'abandoned': False, 'proc': None, 'result': None, 'failure': ''}
        self.launching[attempt_id] = job
        threading.Thread(target=self._launch_work, args=(job,), daemon=True, name=f'runner-launch-{attempt_id}').start()
        job['done'].wait(float(self.cfg.get('launch_inline_s', LAUNCH_INLINE_S)))
        self.collect_launches()

    def _launch_work(self, job):
        """Launch thread: no database access. Two tries; the second in a fresh workdir (the first try's harness dir
        already holds its auth.json, so retrying in place fails with FileExistsError and masks the real cause)."""
        t, workdir, first_failure, failure = job['task'], job['workdir'], '', ''
        try:
            for spawn_try in (1, 2):
                try:
                    text = agent.prompt(t, job['live'], job['path'], job['previous'])
                    (workdir / 'prompt.txt').write_text(text)
                    job['proc'], job['result'] = self.launch(t, text, job['path'], workdir, job['log_path'], job['account'])
                    break
                except Exception as exc:  # noqa: BLE001 - spawn failure is a machine failure
                    if type(exc).__name__ == 'FloorRefused':
                        # Disk floor (runner.disk_reserve): capacity, not a failure. No fresh-workdir retry;
                        # _launched requeues the task (Dec 10 2026: refusals spent budget and parked tasks).
                        job['floor_refused'] = str(exc)
                        break
                    failure = traceback.format_exc()
                    first_failure = first_failure or failure
                    print(f"spawn failed ({spawn_try}/2): {t['ref']} attempt {job['attempt']}\n{failure}", file=sys.stderr, flush=True)
                    if spawn_try == 1:
                        workdir = store.HOME / 'attempts' / f"{t['id']}-{int(time.time())}-{job['attempt']}-retry"
                        workdir.mkdir(parents=True, exist_ok=True)
            else:
                job['failure'] = first_failure or failure
            if job['abandoned'] and job['proc'] is not None:  # the tick already gave up on this launch: no ghost lane
                try:
                    platform.kill_tree(job['proc'].pid)
                except (OSError, AttributeError):
                    pass
        finally:
            job['done'].set()

    def collect_launches(self, now=None):
        """Main thread: finish completed launches; a launch past health.LAUNCH_GRACE_S is a machine failure, retried
        through finish(), and its thread kills whatever it spawns late. Never leaves a lane slot held."""
        now = now or time.time()
        for attempt_id, job in list(self.launching.items()):
            if not job['done'].is_set():
                if now - job['started'] < health.LAUNCH_GRACE_S:
                    continue
                job['abandoned'] = True
                del self.launching[attempt_id]
                mins = round((now - job['started']) / 60)
                print(f"launch hung: {job['task']['ref']} attempt {attempt_id} after {mins}m", flush=True)
                self.finish(job['task']['id'], attempt_id, 'machine', f'launch hung: no process after {mins}m')
                drop_attempt_workspace(self.db, attempt_id)
                continue
            del self.launching[attempt_id]
            try:
                self._launched(job)
            except Exception as e:  # noqa: BLE001 - one bad launch never wedges the tick
                print(f'launch {attempt_id} accounting failed: {e}', flush=True)
                self._start_failed(job['task'], e)

    def _launched(self, job):
        t, attempt_id, proc, result_file = job['task'], job['attempt'], job['proc'], job['result']
        if job.get('floor_refused'):
            store.end_attempt(self.db, attempt_id, 'deferred', job['floor_refused'], count_failure=False)
            drop_attempt_workspace(self.db, attempt_id)
            self.db.execute("UPDATE tasks SET state='ready', attempts=MAX(attempts-1,0), updated=? WHERE id=?",
                            (time.time(), t['id']))
            self.floor_wait_until = time.time() + float(self.cfg.get('floor_wait_s', FLOOR_WAIT_S))
            print(f"deferred {t['ref']} attempt {attempt_id}: disk floor; requeued", flush=True)
            return
        if job['failure']:
            failure = job['failure']
            store.end_attempt(self.db, attempt_id, 'machine', 'spawn failed twice: ' + failure.strip().splitlines()[-1])
            drop_attempt_workspace(self.db, attempt_id)
            return self.needs_person(t, OWNER, f'Spawn failed twice for attempt {attempt_id}. Traceback:\n{failure[-1500:]}')
        if getattr(proc, 'pid', None):
            self.db.execute('UPDATE attempts SET pid=?, result_path=?, process_identity=? WHERE id=?',
                            (proc.pid, str(result_file) if result_file else None, platform.process_identity(proc.pid), attempt_id))
        self.running[attempt_id] = {'task': t['id'], 'ref': t['ref'], 'proc': proc, 'result': result_file, 'log': job['log_path'],
                                    'path': job['path'], 'started': time.time()}
        try:
            local_shadow.offer(t, attempt_id, self.cfg)
        except Exception as exc:  # shadow collection never changes frontier delivery
            print(f'shadow offer unavailable: {exc}', flush=True)
        print(f"launched {t['ref']} attempt {attempt_id} as {job['account']}", flush=True)

    def reconnect(self):
        """A fresh connection to the same ledger (an in-memory test ledger has no file and keeps its own)."""
        name = self.db.execute('PRAGMA database_list').fetchone()[2]
        if name:
            self.db = store.connect(name)

    def poll(self, attempt_id, item):
        proc = item['proc']
        task = store.task(self.db, item['task'])
        if task is not None and item.get('ref') and task['ref'] != item['ref']:
            # tasks.id is INTEGER PRIMARY KEY (no AUTOINCREMENT): after an out-of-process delete (close-watch)
            # intake can reuse the id for a different issue. A different ref is the old row vanishing.
            task = None
        if task is None:  # source closed or deleted: the row is gone (receipt kept), so is the work
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            del self.running[attempt_id]
            self.db.execute("UPDATE attempts SET ended=?, outcome='retired', summary='source closed or deleted' WHERE id=?",
                            (time.time(), attempt_id))
            drop_attempt_workspace(self.db, attempt_id)
            return
        if isinstance(proc, Adopted) and proc.poll() is None and not proc.verified():
            if not item.get('identity_warning'):
                print(f'adoption held: attempt {attempt_id} pid {proc.pid} identity unknown; no cancellation or redispatch until observed process exits', flush=True)
                item['identity_warning'] = True
            return
        if not workspace.active(accounts.scope(task['repo'], task)):
            if proc.poll() is None:
                try:
                    proc.kill() if isinstance(proc, Adopted) else platform.kill_tree(proc.pid)
                except (OSError, AttributeError):
                    proc.kill()
                proc.wait()
            del self.running[attempt_id]
            store.end_attempt(self.db, attempt_id, 'cutoff', 'workspace hard cutoff; no personal fallback')
            store.set_state(self.db, item['task'], 'waiting', 'workspace hard cutoff; transfer to receiving owner')
            drop_attempt_workspace(self.db, attempt_id)
            return
        if proc.poll() is None:
            if time.time() - item['started'] < ATTEMPT_TIMEOUT_S:
                if not self.stalled(item):
                    return
                try:
                    proc.kill() if isinstance(proc, Adopted) else platform.kill_tree(proc.pid)  # the whole agent tree, not just its leader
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
        why = ('exit status unavailable after adoption' if isinstance(proc, Adopted)
               else f'signal {-proc.returncode}' if proc.returncode < 0 else f'exit {proc.returncode}')
        store.enqueue_harvest(self.db, attempt_id, item['task'], item['path'], item['result'], item['log'], why,
                              ref=item.get('ref'))

    def harvest(self):
        """Drain the durable harvest queue off the tick path: a failing job never stops the tick or the other jobs,
        and its third failure waits (not a person) with the attempt id, re-triable when verification can run."""
        for job in store.pending_harvests(self.db):
            if self.stopping.is_set():
                return
            try:
                self.harvest_one(job)
            except Exception as e:  # noqa: BLE001 - one bad harvest never wedges the tick (#1233)
                tries = store.harvest_failed(self.db, job['attempt_id'], f'{type(e).__name__}: {e}')
                print(f"harvest {job['attempt_id']} failed ({tries}/{store.HARVEST_TRIES}): {e}", flush=True)
                if tries < store.HARVEST_TRIES:
                    continue
                note = f"Harvest of attempt {job['attempt_id']} failed {tries} times: {type(e).__name__}: {e}"
                if self.db.execute('SELECT ended FROM attempts WHERE id=?', (job['attempt_id'],)).fetchone()['ended'] is None:
                    store.end_attempt(self.db, job['attempt_id'], 'machine', note)
                    # The attempt is recorded: drop the workspace like every other terminal path, so a
                    # harvest failure can never leave a checkout behind (per-repo cap of 4 live copies).
                    drop_attempt_workspace(self.db, job['attempt_id'])
                t = store.job_task(self.db, job)
                if t:
                    # Ladder: verification itself failed (step 10), so the
                    # task waits for verification to be possible again --
                    # retrying the work cannot fix a broken harvest.
                    self.needs_person(t, OWNER, note, context={'no_retry': True})
                record.spawn(self.db, job['attempt_id'])

    def harvest_one(self, job):
        """Idempotent: an attempt already ended in the ledger is a no-op. True when this call harvested it."""
        attempt_id = job['attempt_id']
        a = store.row(self.db.execute('SELECT ended,outcome,summary FROM attempts WHERE id=?', (attempt_id,)).fetchone())
        if not store.job_ref(self.db, job):
            t = store.task(self.db, job['task_id'])
            if t is not None:  # B1: legacy NULL-ref job with no durable identity evidence: fail closed
                self._retire_unproven(job, t, a)
                return True
        if a is None or a['ended'] is not None:
            t = store.job_task(self.db, job)
            last = store.last_attempt(self.db, job['task_id'])
            if t and t['state'] == 'running' and last and last['id'] == attempt_id and not store.accounted(self.db, attempt_id):
                if a and a['outcome'] != 'done':
                    self.finish(t['id'], attempt_id, a['outcome'], a['summary'])
                else:
                    # D5: a done attempt whose task still says running completed its work
                    # (verified commit on main): reconcile the task to done, never
                    # re-dispatch completed work as ready.
                    summary = a['summary'] if a and a['summary'] else f'harvest of attempt {attempt_id} completed'
                    store.set_state(self.db, t['id'], 'done', summary)
            store.harvest_done(self.db, attempt_id)
            return False
        if store.job_task(self.db, job) is None:
            # The source closed (or was deleted, its id possibly reused by another issue) after the agent
            # exited: nothing left to judge or comment on, and nothing of a replacement row is touched.
            self._retire_vanished(attempt_id)
            return True
        result = agent.parse_result(job['result_path'], job['log_path'])
        if result is None:
            self.finish(job['task_id'], attempt_id, 'machine', f"agent ended ({job['why']}) with no result JSON: "
                        + agent.tail(job['log_path'], 300).replace('\n', ' '))
        else:
            self.judge(job['task_id'], attempt_id, result, Path(job['path']))  # resolves the job's ref itself
        store.harvest_done(self.db, attempt_id)
        record.spawn(self.db, attempt_id)
        return True

    def _end_task_atomically(self, task_id, attempt_id, outcome, task_state, summary, extra=()):
        """End the attempt and move the task in one transaction (D5): success completion
        is atomic like failure finish(), so a crash between the two leaves both undone,
        never ended=True with the task still running. extra: (sql, params) writes to
        include in the same transaction; external effects (comments, labels) stay after
        the commit, like finish()'s notices."""
        self.db.execute('BEGIN IMMEDIATE')
        try:
            store.end_attempt(self.db, attempt_id, outcome, summary)
            store.set_state(self.db, task_id, task_state, summary)
            for sql, params in extra:
                self.db.execute(sql, params)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        # Recorded (and for done, verified + landed by the caller): drop the workspace.
        drop_attempt_workspace(self.db, attempt_id)

    def _retire_if_open(self, attempt_id):
        a = self.db.execute('SELECT ended FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        if a is not None and a['ended'] is None:
            self._retire_vanished(attempt_id)

    def _retire_vanished(self, attempt_id):
        """No execution record is scheduled: the recorder renders from the task row (nexus-office
        runner/record.py render/record), which is gone or now another issue. The attempt row, its log and
        result file stay as the receipt (accepted, close-watch round 3 R5)."""
        store.end_attempt(self.db, attempt_id, 'retired', 'source closed or deleted', count_failure=False)
        store.harvest_done(self.db, attempt_id)
        drop_attempt_workspace(self.db, attempt_id)
        print(f'attempt {attempt_id} retired: source closed or deleted; no execution record scheduled', flush=True)

    def _retire_unproven(self, job, t, a):
        """Retire without mutating the current task row: a legacy job with no durable ref cannot
        identify that row; clocks and integer ids cannot distinguish a replacement. No comment or record.
        reconcile_orphans independently requeues running rows with no unfinished attempt or pending
        harvest each tick (the next tick after asynchronous harvest), and at serve-start recover().
        """
        attempt_id = job['attempt_id']
        note = f"harvest of attempt {attempt_id} skipped: unproven task identity (legacy job without a ref)"
        if a is not None and a['ended'] is None:
            store.end_attempt(self.db, attempt_id, 'retired', note, count_failure=False)
        store.harvest_done(self.db, attempt_id)
        drop_attempt_workspace(self.db, attempt_id)
        print(f"attempt {attempt_id} retired: {note}; current task row unchanged", flush=True)

    def judge(self, task_id, attempt_id, result, path, ref=None):
        # identity by ref (given, else the harvest job's stored ref, else the attempt's prompt evidence), never by
        # id or clock (B1). Host overrides call judge(task_id, attempt_id, result, path): ref stays optional.
        if ref is None:
            job = self.db.execute('SELECT ref FROM harvest_jobs WHERE attempt_id=?', (attempt_id,)).fetchone()
            ref = job['ref'] if job else None
        job = {'task_id': task_id, 'attempt_id': attempt_id, 'ref': ref}
        t = store.job_task(self.db, job)
        if t is None:
            row = store.task(self.db, task_id)
            if row is not None and not store.job_ref(self.db, job):  # no identity evidence at all: fail closed
                a = store.row(self.db.execute('SELECT ended FROM attempts WHERE id=?', (attempt_id,)).fetchone())
                return self._retire_unproven(job, row, a)
            return self._retire_vanished(attempt_id)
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
            drop_attempt_workspace(self.db, attempt_id)
            return print(f"split {t['ref']} into {len(kids)}", flush=True)
        if t['source'] in reviews() and not result['commit']:
            self._end_task_atomically(task_id, attempt_id, 'done', 'done', 'reviewed: no change needed')
            return print(f"reviewed {t['ref']}", flush=True)
        a = self.db.execute('SELECT started FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        try:
            why = self.verify(t, result, path, since=a['started'] if a else 0)
        except VerificationToolError as e:
            return self.finish(task_id, attempt_id, 'verification-tool', f'verification tool failed: {e}')
        if why:
            return self.finish(task_id, attempt_id, 'failed', f'verification failed: {why}')
        if mode.exam_task(t):  # exam: the PR waits on the owner; the issue stays open until merged
            note = f"Exam: pull request {result['live_url']} awaits your review. It was not merged; merge or close it."
            self._end_task_atomically(task_id, attempt_id, 'done', store.NEEDS_PERSON, note,
                                     extra=(("UPDATE tasks SET options='[]', owner=? WHERE id=?", (OWNER, task_id)),))
            label(t['ref'], 'runner:needs-human,' + OWNER)
            self.comment(t['ref'], f"Exam work: opened for {OWNER}'s review, not merged.\n\n- Pull request: {result['live_url']}\n"
                                   f"- Head commit: {result['commit']}")
            return print(f"exam {t['ref']}: {result['live_url']}", flush=True)
        summary = f"commit {result['commit']} on main, live {result['live_url']}"
        self._end_task_atomically(task_id, attempt_id, 'done', 'done', summary)
        self.comment(t['ref'], f"Done and verified by the runner.\n\n- Commit on main: {result['commit']}\n"
                               f"- Live: {result['live_url']}\n- Rendered capture: "
                               + ', '.join(f'`{e}`' for e in result.get('evidence', [])), close=True)
        print(f"done {t['ref']}: {summary}", flush=True)

    def post(self, task_id, ref, state, key, text):
        """The one comment for a state change; a repeat of the same state and key posts nothing."""
        if store.comment_once(self.db, task_id, state, key):
            self.comment(ref, text)

    def needs_person(self, t, who, note, options=(), text=None, context=None):
        """Park to a person only through the ladder gate. Callers name the
        blocker; the gate decides whether it is Aria (step 11, emergency
        set), Tim/Jihyun/Caleb (step 12, only if Aria cannot handle it), or
        not a person at all -- in which case the task waits (or retries)
        instead of parking. The `who` argument is the caller's suggestion,
        never the decision: an emergency naming Tim still goes to Aria
        first (flipped order, Dec 8 2026). context may force budget_spent
        (a wait that already exhausted its rechecks walks the full ladder)."""
        task = store.task(self.db, t['id']) or dict(t)
        ctx = {'who_raw': task.get('who', ''),
               'who_mapped': escalate.map_who(task.get('who', '')) or '',
               'explicit_person': (task.get('who', '') or '').strip().lower() in ('human', 'paid'),
               'host_check': trusted_host.match(note)}
        # A trusted-host Who with no closed check and none queued has nothing to route to: triage hands it back
        # to a lane, the lane stops here again, and 'route' would set it Ready forever (tbs-www#1775).
        ctx['no_host_check'] = not ctx['host_check'] and not trusted_host.pending(self.db, task['id'])
        ctx['budget_spent'] = (context or {}).get('budget_spent', store.budget_spent(self.db, task['ref']))
        ctx.update({k: v for k, v in (context or {}).items() if k != 'budget_spent'})
        if 'alt_provider' not in ctx and store.budget_spent(self.db, task['ref']):
            # Every park of a spent budget sees the fallback (spawn failures included: Vaults#900 Dec 10 parked
            # "ladder exhausted" with an untried option left); the pick gate then grants it.
            ctx['alt_provider'] = self._alt_provider_available(task, '')
        decision = escalate.decide(self.db, task, note, context=ctx)
        if decision['action'] == 'aria':
            who = OWNER
            note = note + f" [ladder step 11: emergency: {decision['emergency']}]"
        elif decision['action'] == 'others':
            who = decision['person']
            note = note + f" [ladder step 12: {decision['reason']}]"
        elif decision['action'] in ('ready', 'route', 'retry'):
            store.set_state(self.db, t['id'], 'ready', decision['reason'])
            print(f"needs person declined, retrying {t['ref']}: {decision['reason']}", flush=True)
            return
        else:
            store.set_state(self.db, t['id'], 'waiting',
                            note + f" [ladder: {decision['reason']}]")
            self.db.execute("UPDATE tasks SET options=?,owner=? WHERE id=?",
                            (json.dumps(list(options)), who, t['id']))
            self.post(t['id'], t['ref'], 'waiting', f'{store.today()} {note}',
                      f'The runner is holding this issue until its blocker changes; it is not parked with a person.\n\nBlocker: {note}')
            try:
                label(t['ref'], 'runner:waiting')
            except Exception:
                pass
            print(f"needs person declined, waiting {t['ref']}: {decision['reason']}", flush=True)
            return
        store.set_state(self.db, t['id'], store.NEEDS_PERSON, note)
        self.db.execute("UPDATE tasks SET options=?, owner=? WHERE id=?",
                        (json.dumps(list(options)), who, t['id']))
        self.post(t['id'], t['ref'], store.NEEDS_PERSON, f'{store.today()} {note}',  # a re-stop after a release posts again
                  text or f'The runner needs a person on this issue.\n\nBlocker: {note}'
                  + ''.join(f'\n- Option: {o}' for o in options))
        mirror(self.db, t['ref'], 'label', f'runner:needs-human,{who}')
        if who != OWNER:
            mirror(self.db, t['ref'], 'unlabel', OWNER)
        print(f"needs person {t['ref']}: {note}", flush=True)

    def finish(self, task_id, attempt_id, outcome, summary, options=()):
        """Account once, atomically; only after commit mirror labels, post, or file."""
        if store.accounted(self.db, attempt_id):
            return
        t = store.task(self.db, task_id)
        if not t:  # S1: the task vanished (closed at source); retire the attempt, no effects for a missing task
            return self._retire_if_open(attempt_id)
        who = owner(summary, t['repo'])
        found = trusted_host.match(summary) if outcome == 'blocker' else None
        refs = dependencies(summary, t['repo'], t['ref']) if outcome == 'blocker' else set()
        # Source reads can block: resolve them before acquiring SQLite's write lock.
        # The wake fingerprint covers every ref the wake check looks at, not only the
        # explicit dependency targets: a blocker that names an already-closed ref in
        # passing ("waits on the trusted runner to provide the full #638 thread") holds
        # on that ref exactly as an explicit "waits on #638" does (1442). The fallback
        # is stored only when every named ref is already CLOSED at hold time, so an
        # open ref keeps the generic recheck path and its behaviour is unchanged.
        fp_refs = refs or wait_refs(summary, t['repo'], t['ref'])
        states = {ref: (self.issue(ref) or {}).get('state') for ref in fp_refs}
        store_fp = bool(refs) or (bool(fp_refs) and all(v == 'CLOSED' for v in states.values()))
        person = outcome == 'blocker' and not found and not refs and (human_gate(summary) or who != OWNER)
        row = self.db.execute('SELECT account FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        account = row['account'] if row else ''
        sig = store.signature(t['ref'], outcome, summary)
        notice = None
        # Escalation ladder: the gate decides BEFORE the transaction, so the
        # state written is the gated one. A blocker that names a person is
        # gated (step 11 Aria on the emergency set, step 12 Tim/Jihyun/Caleb
        # only if Aria cannot handle it); anything else waits.
        person_decision = None
        if person:
            person_decision = escalate.decide(self.db, t, summary, context={
                'budget_spent': True, 'who_raw': t.get('who', ''),
                'who_mapped': escalate.map_who(t.get('who', '')) or '',
                'explicit_person': (t.get('who', '') or '').strip().lower() in ('human', 'paid'),
                'dep_refs': sorted(refs), 'host_check': found,
                'date_text': (WAIT_DATE.search(summary or '') or [None])[0] or ''})
        self.db.execute('BEGIN IMMEDIATE')
        try:
            if store.accounted(self.db, attempt_id):
                self.db.rollback()
                return
            if not self.db.execute('SELECT 1 FROM tasks WHERE id=? AND ref=?', (task_id, t['ref'])).fetchone():
                self.db.rollback()  # S1: deleted (or id reused) between the read above and the write lock
                return self._retire_if_open(attempt_id)
            capacity = usage.record_failure(self.db, account, summary) if account and outcome == 'machine' else None
            quota = capacity and capacity['kind'] == 'quota'
            store.end_attempt(self.db, attempt_id, outcome, summary, count_failure=not quota)
            if quota:
                self.db.execute("UPDATE tasks SET state='ready', attempts=max(attempts-1,0), note=?, updated=? WHERE id=?",
                                (f"Capacity wait on {account} until {capacity['until']}; resume checkpoint, never repeat completed effects",
                                 time.time(), task_id))
            elif found:
                store.set_state(self.db, task_id, 'waiting', summary)
                self.db.execute("UPDATE tasks SET options=?, hold_dependencies='' WHERE id=?", (json.dumps(list(options)), task_id))
                trusted_host.enqueue(self.db, task_id, found, trusted_host.not_before(summary))
                notice = ('host', summary)
            elif person:
                # Count it like every other non-done attempt: a gate that requeues Ready would
                # otherwise re-dispatch a paraphrased blocker forever (nexus-office#1537: 15 in
                # 20 min). The signature/task budget then stops it at pick.
                store.increment_signature(self.db, sig)
                notice = self._apply_gate_state(t, who, summary, options, person_decision)
            else:
                same = store.increment_signature(self.db, sig)
                total = store.failures_today(self.db, t['ref'])
                if same >= store.SIGNATURE_BUDGET or store.streak_count(self.db, t['ref']) >= store.SIGNATURE_BUDGET:
                    existing = self.db.execute('SELECT filed FROM root_cause_filings WHERE signature=?', (sig,)).fetchone()
                    note = self.strike_note(outcome, summary, existing[0] if existing else 'pending filing')
                    decision = escalate.decide(self.db, t, summary, context={
                        'budget_spent': True, 'who_raw': t.get('who', ''),
                        'who_mapped': escalate.map_who(t.get('who', '')) or '',
                        'dep_refs': sorted(refs), 'host_check': found,
                        'alt_provider': self._alt_provider_available(t, account),
                        'date_text': (WAIT_DATE.search(summary or '') or [None])[0] or ''})
                    notice = self._apply_gate_state(t, OWNER, note, options, decision, kind='strikes')
                elif total >= store.TASK_BUDGET:
                    history = self.db.execute('SELECT outcome,summary FROM attempts WHERE task_id=? AND started>=? ORDER BY id',
                                              (task_id, day_start())).fetchall()
                    note = (f'{store.TASK_BUDGET} failed attempts today; no more until a person releases it. History:\n'
                            + '\n'.join(f"- {h['outcome']}: {' '.join(h['summary'].split())[:200]}" for h in history))
                    decision = escalate.decide(self.db, t, summary, context={
                        'budget_spent': True, 'who_raw': t.get('who', ''),
                        'who_mapped': escalate.map_who(t.get('who', '')) or '',
                        'dep_refs': sorted(refs), 'host_check': found,
                        'alt_provider': self._alt_provider_available(t, account),
                        'date_text': (WAIT_DATE.search(summary or '') or [None])[0] or ''})
                    who, notice = OWNER, self._apply_gate_state(t, OWNER, note, options, decision)
                elif outcome == 'blocker' and (refs or HOLD_WAIT.search(summary)):
                    store.set_state(self.db, task_id, 'waiting', summary)
                    self.db.execute('UPDATE tasks SET options=?,owner=?,hold_dependencies=? WHERE id=?',
                                    (json.dumps(list(options)), who, json.dumps(states) if store_fp else '', task_id))
                    for ref in refs:
                        # B6: a lane-reported dependency blocker is a dependency wait —
                        # but only when the ref is a live local task. Recording an edge
                        # to a ref with no task row trips refresh()'s dead rule on the
                        # next pick (test_2015_replay_stops_at_three: an external wait
                        # re-attempts until the signature budget stops it). An external
                        # ref stays on the hold_dependencies path: wake_holds wakes it
                        # on CLOSED and never counts a generic recheck.
                        if self.db.execute('SELECT 1 FROM tasks WHERE lower(ref)=?',
                                           (ref.lower(),)).fetchone():
                            self.db.execute('INSERT OR IGNORE INTO task_dependencies(ref,dependency_ref) VALUES(?,?)',
                                            (t['ref'].lower(), ref.lower()))
                    notice = ('hold', summary)
                else:
                    # Ladder step 2: an ordinary failure retries -- it never
                    # parks on the first failure. The signature / task budgets
                    # above stop the retrying; a requeue is a Ready task.
                    decision = escalate.decide(self.db, t, summary, context={
                        'budget_spent': False, 'who_raw': t.get('who', ''),
                        'who_mapped': escalate.map_who(t.get('who', '')) or '',
                        'dep_refs': sorted(refs), 'host_check': found})
                    store.set_state(self.db, task_id, 'ready',
                                    f"retrying (ladder step 2): {summary}")
                    self.db.execute("UPDATE tasks SET options=?,owner=? WHERE id=?",
                                    (json.dumps(list(options)), who, task_id))
                    notice = None
            self.db.execute('INSERT INTO attempt_accounting VALUES(?,?)', (attempt_id, time.time()))
            store.harvest_done(self.db, attempt_id)
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise
        if AUTH_DEAD.search(summary or '') and account and not quota:
            alert('auth_dead', account, 'attempt failed to authenticate; account skipped until its canary passes')
            self.canaries[account] = (time.time(), False)
        if notice:
            kind, note = notice
            if kind == 'strikes':
                self.three_strikes(t, outcome, summary, sig, options, notify_only=True)
            elif kind == 'person':
                self._person_notice(t, who, note, options)
            elif kind == 'ladder-wait':
                try:
                    label(t['ref'], 'runner:waiting')
                except Exception:
                    pass
                self.post(task_id, t['ref'], 'waiting', f'{store.today()} {note}',
                          f'The runner is holding this issue until its blocker changes; it is not parked with a person.\n\nBlocker: {note}')
            elif kind == 'host':
                self.post(task_id, t['ref'], 'waiting', json.dumps(found[:2]),
                          f'The runner will run this check itself on its host; no lane is dispatched for it.\n\nWaits on: {summary}')
            elif kind == 'hold':
                try:
                    label(t['ref'], 'runner:waiting')
                except Exception:
                    pass  # labels are a best-effort mirror of committed state
                self.post(task_id, t['ref'], 'waiting', json.dumps(sorted(refs)) if refs else summary,
                          f'The runner holds this issue until what it waits on resolves.\n\nWaits on: {summary}')
        # The attempt is recorded and the commit (if any) is landed: drop the
        # workspace so a task leaves the output it asked for and nothing else.
        drop_attempt_workspace(self.db, attempt_id)

    def _alt_provider_available(self, task, account):
        """Step 3 at budget: is there an option (lane account: provider + model) this task has not tried today?
        The pick-time gate then pins the task to it (fallback.grant); a spent budget falls back, never parks
        while an option is left (Aria, Dec 10 2026)."""
        try:
            return fallback.next_option(self.db, task) is not None
        except Exception:
            return False

    def _apply_gate_state(self, t, who, note, options, decision, kind='person'):
        """Write a gated state inside finish()'s transaction and return the
        notice to post after commit: ('person', note) for a step 11/12 park,
        ('strikes', note) for a 3-strike park (three_strikes files + posts),
        ('ladder-wait', note) when the ladder is exhausted without a person.
        A 'ready'/'route'/'retry' decision requeues the task Ready."""
        if decision['action'] == 'aria':
            self._person_state(t, OWNER,
                               note + f" [ladder step 11: emergency: {decision['emergency']}]", options)
            return ('person' if kind == 'person' else 'strikes', note)
        if decision['action'] == 'others':
            self._person_state(t, decision['person'],
                               note + f" [ladder step 12: {decision['reason']}]", options)
            return ('person' if kind == 'person' else 'strikes', note)
        if decision['action'] in ('ready', 'route', 'retry'):
            store.set_state(self.db, t['id'], 'ready', decision['reason'])
            self.db.execute("UPDATE tasks SET options=?,owner=? WHERE id=?",
                            (json.dumps(list(options)), who, t['id']))
            return None
        store.set_state(self.db, t['id'], 'waiting', note + f" [ladder: {decision['reason']}]")
        self.db.execute("UPDATE tasks SET options=?,owner=? WHERE id=?",
                        (json.dumps(list(options)), who, t['id']))
        # A 3-strike stop still files its root-cause issue: three_strikes
        # (notice phase) reads the state and posts the matching notice.
        return ('strikes' if kind == 'strikes' else 'ladder-wait', note)

    def _person_state(self, t, who, note, options):
        store.set_state(self.db, t['id'], store.NEEDS_PERSON, note)
        self.db.execute('UPDATE tasks SET options=?,owner=? WHERE id=?', (json.dumps(list(options)), who, t['id']))

    def _person_notice(self, t, who, note, options, text=None):
        try:
            label(t['ref'], f'runner:needs-human,{who}')
            if who != OWNER:
                unlabel(t['ref'], OWNER)
        except Exception:
            pass
        self.post(t['id'], t['ref'], store.NEEDS_PERSON, f'{store.today()} {note}',
                  text or f'The runner needs a person on this issue.\n\nBlocker: {note}'
                  + ''.join(f'\n- Option: {o}' for o in options))

    @staticmethod
    def strike_note(outcome, summary, filed):
        return (f'Stopped after {store.SIGNATURE_BUDGET} identical consecutive failures. Signature: {outcome}: "{store.normalize(summary)}". '
                f'What would change the result: fix the cause named in that summary (or change the issue so the '
                f'work is different), then move the task back to queued. Root-cause issue: {filed or "not filed"}')

    def _file_strike_once(self, t, outcome, summary, sig):
        """One durable root-cause filing per signature; returns the filed ref."""
        same = [a['summary'] for a in self.db.execute(
            'SELECT outcome, summary FROM attempts WHERE task_id=? ORDER BY id',
            (t['id'],)).fetchall() if store.signature(t['ref'], a['outcome'], a['summary']) == sig]
        existing = self.db.execute('SELECT filed FROM root_cause_filings WHERE signature=?', (sig,)).fetchone()
        filed = existing[0] if existing else ''
        try:
            if not existing:
                filed = self.file_issue(t, outcome, summary, same[-store.SIGNATURE_BUDGET:]) or ''
                if filed:
                    self.db.execute('INSERT OR IGNORE INTO root_cause_filings VALUES(?,?,?,?)',
                                    (sig, t['ref'], filed, time.time()))
        except Exception as e:  # noqa: BLE001 - the stop holds even when filing fails
            filed = f'(root-cause issue could not be filed: {e})'
        return filed

    def three_strikes(self, t, outcome, summary, sig, options=(), notify_only=False):
        """Identical-failure stop: one comment, one durable root-cause filing,
        and the ladder gate -- not an automatic park. Ladder step 4 (a
        different approach) is attempted first in the sense the stop only
        fires after identical retries; the gate then decides: an emergency
        parks to Aria (step 11), a Tim/Jihyun/Caleb-only blocker parks to
        them (step 12, only if Aria cannot handle it), and anything else
        waits -- re-triable when the cause is fixed (probe_fix) -- with the
        root-cause filing as the repair path. notify_only (from finish())
        files and posts the notice matching the state finish() already set;
        otherwise this applies the gated state itself."""
        filed = self._file_strike_once(t, outcome, summary, sig)
        note = self.strike_note(outcome, summary, filed)
        if notify_only:
            current = store.task(self.db, t['id'])
            if current and current['state'] == store.NEEDS_PERSON:
                self._person_notice(t, current.get('owner') or OWNER, note, options,
                                    text=f'The runner stopped retrying this issue.\n\n{note}')
            else:
                self.post(t['id'], t['ref'], 'waiting', f'{store.today()} {note}',
                          f'The runner stopped retrying this issue.\n\n{note}')
            return
        decision = escalate.decide(self.db, store.task(self.db, t['id']) or dict(t), summary, context={
            'budget_spent': True, 'who_raw': t.get('who', '') if isinstance(t, dict) else '',
            'who_mapped': escalate.map_who(t.get('who', '')) if isinstance(t, dict) else '',
            'alt_provider': self._alt_provider_available(
                store.task(self.db, t['id']) or dict(t),
                (self.db.execute('SELECT account FROM attempts WHERE task_id=? ORDER BY id DESC LIMIT 1',
                                 (t['id'],)).fetchone() or [''])[0])})
        if decision['action'] == 'aria':
            self.needs_person(t, OWNER, note, options, text=f'The runner stopped retrying this issue.\n\n{note}')
        elif decision['action'] == 'others':
            self.needs_person(t, decision['person'], note, options,
                              text=f'The runner stopped retrying this issue.\n\n{note}')
        else:
            store.set_state(self.db, t['id'], 'waiting', note + f" [ladder: {decision['reason']}]")
            self.post(t['id'], t['ref'], 'waiting', f'{store.today()} {note}',
                      f'The runner stopped retrying this issue.\n\n{note}')




def day_start(now=None):
    lt = time.localtime(now)
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))


def validate_root_cause(record):
    """Use the Studio validator lazily; portable installs retain the required shape checks."""
    import importlib.util
    from datetime import datetime
    path = Path.home() / 'VaultsInternal/.claude/skills/vaults-issue-writing/scripts/issue_record.py'
    try:
        spec = importlib.util.spec_from_file_location('runner_issue_record', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except (OSError, ImportError):
        required = {'schema', 'title', 'owner', 'goal', 'instruction', 'interpretation', 'artifacts',
                    'evidence', 'acceptance', 'deadline', 'source_record', 'never_contains', 'dependencies'}
        instruction = {'do_what', 'done_when', 'non_goals', 'key_files', 'constraints', 'prior_work',
                       'route', 'simplify', 'example', 'known_failure_modes', 'who_can_do_it', 'deadline', 'layer', 'note'}
        if not required <= record.keys() or not instruction <= record.get('instruction', {}).keys():
            raise ValueError('incomplete canonical root-cause record')
        if record['schema'] != 'vaults.issue/v1' or record['source_record']['layer'] != 1 or record['instruction']['layer'] != 2:
            raise ValueError('invalid canonical schema or layers')
        datetime.fromisoformat(record['deadline'])
        if record['instruction']['deadline'] != record['deadline']:
            raise ValueError('instruction deadline differs')
        acceptance = record['acceptance']
        if not isinstance(acceptance, list) or not 1 <= len(acceptance) <= 5 or any(
                not isinstance(a, dict) or not isinstance(a.get('text'), str) or not a['text'].strip()
                or type(a.get('done')) is not bool for a in acceptance):
            raise ValueError('acceptance requires 1-5 text and done items')
    else:
        module.validate(record)


def file_root_cause(t, outcome, summary, evidence, db=None):
    """File a canonical repair issue only after its rendered contract passes normal intake."""
    from datetime import datetime, timedelta, timezone
    if '#' not in t['ref']:
        return ''
    deadline = (datetime.now(timezone.utc) + timedelta(hours=48)).isoformat()
    title = f"Root cause: {t['ref']} failed {store.SIGNATURE_BUDGET} times the same way ({outcome})"
    do = f"Fix the cause of the repeated {outcome} failure on {t['ref']}."
    done = f"The failure cause is fixed and {t['ref']} is requeued by a person."
    gui = 'no - root-cause repair runs in a headless lane; no keychain or screen needed'
    locator = f"runner attempts for {t['ref']} (task_id={t['id']})"
    record = {'schema': 'vaults.issue/v1', 'title': title, 'owner': OWNER, 'goal': do,
              'source_record': {'layer': 1, 'requests': [
                  {'text': summary, 'source': locator + ': stop summary'},
                  *[{'text': text, 'source': locator + f': identical failure evidence {i}'}
                    for i, text in enumerate(evidence, 1)]]},
              'instruction': {'layer': 2, 'note': 'Runner-generated interpretation of the verbatim stop evidence.',
                              'do_what': do, 'done_when': done, 'who_can_do_it': 'lane', 'deadline': deadline,
                              'non_goals': ['Do not bypass the stop or merely repeat the failing attempt.'],
                              'key_files': [], 'constraints': ['Preserve task and attempt evidence.'],
                              'prior_work': [f'{t["ref"]} exhausted its identical-failure budget.'],
                              'route': t['repo'], 'simplify': 'Fix the cause with the smallest complete change.',
                              'example': f'After the fix, the failed check for {t["ref"]} passes.',
                              'known_failure_modes': ['Requeuing without fixing the cause repeats the failure.'],
                              'needs_gui_session': gui},
              'interpretation': 'The repeated stop evidence requires a root-cause repair before another attempt.',
              'artifacts': [], 'evidence': [locator], 'dependencies': [], 'deadline': deadline,
              'acceptance': [{'text': done, 'done': False}],
              'never_contains': ['Secrets, credentials, or invented user requests.']}
    try:
        validate_root_cause(record)
        # Source-first: the verbatim Layer 1 record, then the canonical JSON, then the engineered
        # Layer 2 fields. Source text remains quoted data; the builder's fence cannot be closed by
        # pasted evidence.
        body = intake.canonical_body(record, record['source_record']['requests'],
                                     [('Do what', do), ('Done when', done), ('Who can do it', 'lane'),
                                      ('Needs GUI session', gui), ('Deadline', deadline)])
        state, note = intake.classify(title, body, [], t['repo'])
        if state != 'ready':
            raise ValueError(f'rendered root-cause contract is {state}: {note}')
    except (ValueError, TypeError, KeyError) as error:
        print(f'root-cause issue not filed: {error}', file=sys.stderr, flush=True)
        return ''
    if db is None:
        return pipeline.file({'repo': t['repo']}, {'title': title}, {'source': 'runner', 'ref': t['ref']},
                             render=lambda entry, item: body)
    return pipeline.file({'repo': t['repo']}, {'title': title}, {'source': 'runner', 'ref': t['ref']},
                         render=lambda entry, item: body, db=db)


class Adopted:
    """An agent launched by a previous runner process: not our child, so watch it by pid."""
    returncode = 0

    def __init__(self, pid, identity=None):
        self.pid = pid
        self.identity = identity
        self.observed_identity = identity or platform.process_identity(pid)

    def verified(self):
        return bool(self.identity and platform.process_identity(self.pid) == self.identity)

    def poll(self):
        current = platform.process_identity(self.pid)
        if self.observed_identity and current and current != self.observed_identity:
            return 0  # original process ended; never adopt its PID replacement
        return None if platform.process_alive(self.pid) else 0

    def kill(self):
        if not self.verified():
            return  # legacy/unknown/reused PID: do not signal an unproven process
        try:
            platform.kill_tree(self.pid)
        except OSError:
            pass

    def wait(self):
        return 0


def serve(tick_s=10, stop_event=None):
    with platform.file_lock(store.HOME / 'sdk.lock'):
        _serve(tick_s, stop_event=stop_event)


def _serve(tick_s, stop_event=None):
    db = store.connect()
    # Serve start (re)claims running: a deliberate stop sets offline-intentional first, and only a
    # serve start clears it. Never set offline-intentional here: serve cannot tell an intentional
    # bootout from a crash, so the mode is owned by the operator, not the process.
    health.set_mode(db, 'running', reason='serve start', set_by='runner')
    runner = Runner(db, config(), canary=lambda a: claude_canary(env=accounts.env(a)))
    if stop_event is not None:
        runner.stopping = stop_event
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
