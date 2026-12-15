"""Scheduled jobs: runner/schedules.json -> one process per job, one row per run. The runner is the only scheduler.

A job is {name, argv, every_s | at: [{hour?, minute?, weekday? (0=Sunday)}] | daemon: true | manual: true, timeout_s?,
env?, account?, proof?: argv}. A manual job (an engine: llm-bench, model-familiarity) never comes due; it runs only via
`runner run <name>` (docs/engines.md). Every finished run also appends a jobrun-shaped receipt (job com.nexus.<name>) to receipts.jsonl,
because the Feed relay and the receipts watch read receipts, not this table (#1144).
"""
import datetime, json, os, signal, subprocess, time
from pathlib import Path

from . import accounts, store, workspace

FILE = Path(__file__).with_name('schedules.json')
BASE_ENV = {'PATH': '/Users/slowember/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin',
            'VAULT_ROOT': '/Users/slowember/Developer/Vaults', 'HOME': str(Path.home())}
RECEIPTS = Path(os.environ.get('NEXUS_RECEIPTS', Path.home() / 'Library/Application Support/nexus-jobs/state/receipts.jsonl'))
CATCH_UP_S = 3600  # a calendar slot missed while the runner was down still runs within the hour
SCHEMA = """CREATE TABLE IF NOT EXISTS runs(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, started REAL NOT NULL, ended REAL, rc INTEGER,
  account TEXT NOT NULL DEFAULT '', pid INTEGER, log_path TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS runs_name ON runs(name, id);"""


def load():
    from . import workspace
    return {j['name']: j for j in json.loads(FILE.read_text()) + workspace.collect('SCHEDULES')}


def active(job, now=None):
    if not job:
        return False
    account = job.get('account', 'none')
    if account != 'none' and not accounts.available(account, now):
        return False
    text = json.dumps(job).lower()
    scope = job.get('workspace') or ('tbs' if job['name'].startswith('tbs-') or 'thinking-brain-school' in text else None)
    return not scope or workspace.active(scope, now)


def last_slot(job, now):
    """The newest calendar minute <= now within CATCH_UP_S that matches one of job['at'], else None."""
    t = datetime.datetime.fromtimestamp(now).replace(second=0, microsecond=0)
    for _ in range(CATCH_UP_S // 60):
        wd = (t.weekday() + 1) % 7
        for a in job['at']:
            if a.get('minute', t.minute) == t.minute and a.get('hour', t.hour) == t.hour and a.get('weekday', wd) == wd:
                return t.timestamp()
        t -= datetime.timedelta(minutes=1)
    return None


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def receipt(name, job, started, rc):
    """Append one receipt in jobrun's shape; run the job's proof first if it declares one. Never raises."""
    rec = {'job': f'com.nexus.{name}', 'started': datetime.datetime.fromtimestamp(started, datetime.timezone.utc)
           .strftime('%Y-%m-%dT%H:%M:%SZ'), 'rc': rc, 'ok': rc == 0, 'duration_s': int(time.time() - started),
           'note': 'runner', 'stderr_tail': None, 'pid': None}
    if (job or {}).get('proof') and rc == 0:
        try:
            p = subprocess.run(job['proof'], capture_output=True, text=True, timeout=60, env={**os.environ, **BASE_ENV})
            rec.update(proof_rc=p.returncode, proof_ok=p.returncode == 0, proof_tail=(p.stdout + p.stderr).strip()[-500:] or None)
        except (OSError, subprocess.SubprocessError) as e:
            rec.update(proof_rc=-1, proof_ok=False, proof_tail=str(e)[-500:])
    try:
        RECEIPTS.parent.mkdir(parents=True, exist_ok=True)
        with RECEIPTS.open('a') as f:
            f.write(json.dumps(rec) + '\n')
    except OSError as e:
        print(f'job {name}: receipt not written: {e}', flush=True)


class Schedules:
    def __init__(self, db, jobs=None):
        self.db = db
        db.executescript(SCHEMA)
        self.jobs = jobs
        self.running = {}  # name -> (run_id, Popen | pid, started)

    def recover(self):
        """Adopt runs whose process outlived a runner restart (daemons above all); close the rest."""
        for r in self.db.execute('SELECT * FROM runs WHERE ended IS NULL').fetchall():
            if r['pid'] and alive(r['pid']):
                self.running[r['name']] = (r['id'], r['pid'], r['started'])
            else:
                self.db.execute('UPDATE runs SET ended=?, rc=-1 WHERE id=?', (time.time(), r['id']))

    def last(self, name):
        return self.db.execute('SELECT * FROM runs WHERE name=? ORDER BY id DESC LIMIT 1', (name,)).fetchone()

    def due(self, job, now):
        if not active(job, now):
            return False
        from . import usage
        account = job.get('account', 'none')
        if account != 'none' and not usage.eligible(self.db, account, now):
            return False
        if job.get('daemon'):
            return True
        if job.get('manual'):
            return False
        last = self.last(job['name'])
        started = max(last['started'], last['ended'] or 0) if last else 0  # a slot passed mid-run is not owed again
        if 'every_s' in job:
            return now - last['started'] >= job['every_s'] if last else True
        slot = last_slot(job, now)
        return slot is not None and slot > started

    def start(self, job):
        if not active(job):
            raise RuntimeError(f"job {job['name']} is past its workspace hard cutoff")
        log = store.HOME / 'jobs' / f"{job['name']}.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        acct = job.get('account', 'none')
        env = {**(accounts.env(acct) if acct in accounts.table() else os.environ), **BASE_ENV, **job.get('env', {})}
        with open(log, 'ab') as f:
            f.write(f"=== {datetime.datetime.now().isoformat(timespec='seconds')} start\n".encode())
            f.flush()
            proc = subprocess.Popen(job['argv'], cwd=job.get('cwd', str(Path.home())), env=env, stdout=f,
                                    stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True)
        rid = self.db.execute('INSERT INTO runs(name,started,account,pid,log_path) VALUES(?,?,?,?,?)',
                              (job['name'], time.time(), job.get('account', 'none'), proc.pid, str(log))).lastrowid
        self.running[job['name']] = (rid, proc, time.time())
        return rid

    def poll(self, name, job):
        rid, proc, started = self.running[name]
        rc = proc.poll() if hasattr(proc, 'poll') else (None if alive(proc) else 0)
        timeout = (job or {}).get('timeout_s')
        if rc is None and (job is None or (timeout and time.time() - started > timeout)):
            try:
                os.killpg(proc.pid if hasattr(proc, 'pid') else proc, signal.SIGKILL)
            except OSError:
                pass
            rc = -9
        if rc is None:
            return
        del self.running[name]
        self.db.execute('UPDATE runs SET ended=?, rc=? WHERE id=?', (time.time(), rc, rid))
        if not (job or {}).get('daemon'):
            receipt(name, job, started, rc)
        if rc:
            print(f'job {name} exited {rc}', flush=True)

    def tick(self, now=None):
        jobs = self.jobs if self.jobs is not None else load()
        now = now or time.time()
        for name in list(self.running):
            if getattr(self, 'stopping', None) is not None and self.stopping.is_set():
                return
            job = jobs.get(name)
            self.poll(name, job if active(job, now) else None)  # cutoff also stops cached/adopted jobs
        for name, job in jobs.items():
            if getattr(self, 'stopping', None) is not None and self.stopping.is_set():
                break
            if name not in self.running and self.due(job, now):
                self.start(job)
                print(f'job {name} started', flush=True)


def status(db):
    db.executescript(SCHEMA)
    jobs = load()
    print(f'{"job":<28} {"account":<16} {"last start":<12} {"rc":>4}  last success')
    for name in jobs:
        last = db.execute('SELECT * FROM runs WHERE name=? ORDER BY id DESC LIMIT 1', (name,)).fetchone()
        ok = db.execute('SELECT max(ended) FROM runs WHERE name=? AND rc=0', (name,)).fetchone()[0]
        fmt = lambda t: datetime.datetime.fromtimestamp(t).strftime('%m-%d %H:%M') if t else '-'
        rc = '-' if not last else ('run' if last['ended'] is None else last['rc'])
        print(f"{name:<28} {jobs[name].get('account', 'none'):<16} {fmt(last and last['started']):<12} {rc:>4}  {fmt(ok)}")


def run_now(name):
    """Run one job in the foreground (proof or manual); recorded like a scheduled run."""
    db = store.connect()
    s = Schedules(db, {name: load()[name]})
    s.start(s.jobs[name])
    rid, proc, _ = s.running[name]
    proc.wait()
    s.poll(name, s.jobs[name])
    return db.execute('SELECT rc FROM runs WHERE id=?', (rid,)).fetchone()[0]
