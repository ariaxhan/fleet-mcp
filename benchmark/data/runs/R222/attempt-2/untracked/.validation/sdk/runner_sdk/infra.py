"""Infra self-repair: the runner probes its own dependencies, repairs them itself, and keeps working.

Aria, Dec 9 2026 (voice call): "If something is broken, the runner fixes it. It does not just sit around
being held back by some kind of health check. A down dependency must never stall the whole queue."

Invariant: a down dependency never stalls the whole queue; the runner repairs it and keeps doing unrelated work.

cfg 'infra' (host config, no host names in the SDK) is a list of
    {"name": "ollama", "probe": [argv], "repair": [argv], "timeout": 10}
Each tick, at most once per EVERY_S per dependency:
1. probe (exit 0 = up, bounded by timeout so a hung service cannot hang the tick);
2. down -> run its repair (e.g. `launchctl kickstart -k gui/<uid>/<label>`, the storage policy's reclaim);
3. still down after MAX_REPAIRS consecutive repairs (or down checks, when no direct repair exists) -> file one canonical self-heal repair issue
   (self_heal.file_repair, 24h dedupe) and keep repairing on cadence.
Nothing here returns early from the tick or blocks spawning: unrelated work always starts.
Every decision is printed and recorded in health_records (kind 'infra').
"""
import json, subprocess, time

from . import health, self_heal

EVERY_S = 60
MAX_REPAIRS = 3
DEFAULT_TIMEOUT = 10
_state = {}  # name -> {'at', 'repairs', 'down_since'}


def _run(argv, timeout):
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return p.returncode == 0, (p.stdout + p.stderr).strip()[-300:]
    except subprocess.TimeoutExpired:
        return False, f'timed out after {timeout}s'
    except OSError as e:
        return False, f'{type(e).__name__}: {e}'


def _record(db, name, ok, detail, now):
    health.ensure(db)
    db.execute('INSERT INTO health_records(at, kind, ok, detail) VALUES(?, ?, ?, ?)',
               (now, 'infra', int(ok), json.dumps({'dependency': name, **detail})))
    db.commit()


def _issue(name, probe, why, repairs):
    def make(deadline):
        title = f'Self-heal: repair runner dependency {name}'
        do = (f'Restore the runner dependency {name}: its probe `{" ".join(probe)}` fails and '
              f'{repairs} automatic repair(s) did not bring it back.')
        done = f'The probe `{" ".join(probe)}` exits 0 on the runner host.'
        locator = f'runner health_records kind=infra dependency={name}'
        return self_heal.render(title, do, done, [{'text': f'{name} probe failed: {why}', 'source': locator}],
                                locator, f'{repairs} automatic repair(s) ran without success.', deadline)
    return make


def tick(db, cfg, now=None, log=print, run=_run, file=None):
    """Probe, repair, escalate. Returns [(name, status)]; never raises, never blocks spawning."""
    out = []
    for dep in cfg.get('infra') or ():
        try:
            out.append((dep['name'], _one(db, dep, now or time.time(), log, run, file)))
        except Exception as e:  # noqa: BLE001 - one bad dependency entry never wedges the tick
            log(f"infra {dep.get('name')}: check failed: {e}")
    return out


def _one(db, dep, now, log, run, file):
    name, timeout = dep['name'], dep.get('timeout', DEFAULT_TIMEOUT)
    st = _state.setdefault(name, {'at': 0.0, 'repairs': 0, 'down_since': None})
    if now - st['at'] < EVERY_S:
        return 'skipped'
    st['at'] = now
    up, why = run(dep['probe'], timeout)
    if up:
        if st['down_since'] is not None:
            log(f"infra {name}: up again after {st['repairs']} repair(s), {round(now - st['down_since'])}s down")
            _record(db, name, True, {'event': 'recovered', 'repairs': st['repairs']}, now)
        st.update(repairs=0, down_since=None)
        return 'up'
    st['down_since'] = st['down_since'] or now
    if not dep.get('repair'):
        st['repairs'] += 1  # no direct repair: each down check counts toward escalation
    if st['repairs'] >= MAX_REPAIRS:
        filed = self_heal.file_repair(db, f'infra:{name}', _issue(name, dep['probe'], why, st['repairs']),
                                      file, now, log)
        if filed:
            log(f'infra {name}: {st["repairs"]} repairs failed; filed {filed}; unrelated work continues')
        _record(db, name, False, {'event': 'escalated', 'why': why, 'filed': filed or ''}, now)
    if not dep.get('repair'):
        _record(db, name, False, {'event': 'down', 'why': why, 'checks': st['repairs']}, now)
        log(f'infra {name}: down ({why}); no direct repair configured; unrelated work continues')
        return 'down'
    ok, out = run(dep['repair'], max(timeout, 30))
    st['repairs'] += 1
    log(f"infra {name}: down ({why}); repair {st['repairs']} `{' '.join(dep['repair'])}` "
        f"{'ran' if ok else 'failed: ' + out}; unrelated work continues")
    _record(db, name, False, {'event': 'repair', 'why': why, 'repair_ok': ok, 'repair_out': out,
                              'attempt': st['repairs']}, now)
    return 'repaired' if ok else 'repair-failed'
