"""runner status | verify --attempt ID --result FILE | muse <op> | record <attempt|--task ref|--since-days N> | serve | tick [--dry-run] | ingest | land <checkout> | propose <checkout> --ref R --why W <paths> | run <job> | register <workspace file> | mode-report"""
import argparse, datetime, json

from . import intake, land, loop, schedules, store


def status(db):
    counts = dict(db.execute('SELECT state, count(*) FROM tasks GROUP BY state').fetchall())
    print('  '.join(f'{s}={counts.get(s, 0)}' for s in store.STATES))
    for r in db.execute("SELECT ref, attempts, note FROM tasks WHERE state='running' ORDER BY updated"):
        print(f'running  {r["ref"]}  attempt {r["attempts"]}')
    print('dependency waits and errors:')
    for r in db.execute("SELECT ref, dependency_note FROM tasks WHERE dependency_note!='' "
                        "AND state NOT IN ('done','retired') ORDER BY ref"):
        print(f'dependency  {r["ref"]}  {r["dependency_note"]}')
    print('intake exclusions (latest complete poll; holds prevent revival):')
    for r in db.execute('SELECT ref, reason, observed FROM dropped_refs ORDER BY ref'):
        when = datetime.datetime.fromtimestamp(r['observed']).isoformat(timespec='seconds')
        print(f'excluded  {r["ref"]}  {r["reason"]}  as of {when}')
    print('last 20 attempts:')
    for a in db.execute("""SELECT a.id, t.ref, a.started, a.ended, coalesce(a.outcome,'running') o, a.summary, a.account
                           FROM attempts a JOIN tasks t ON t.id=a.task_id ORDER BY a.id DESC LIMIT 20"""):
        when = datetime.datetime.fromtimestamp(a['started']).strftime('%m-%d %H:%M')
        print(f'  #{a["id"]:<4} {when}  {a["o"]:<8} {a["account"] or "-":<15} {a["ref"]:<44} {a["summary"][:80]}')
    print('scheduled jobs:')
    schedules.status(db)


def main():
    import sys
    if sys.argv[1:2] == ['epic']:
        from . import epic
        raise SystemExit(epic.main(sys.argv[2:]))
    if sys.argv[1:2] == ['verify']:
        from . import verify
        raise SystemExit(verify.main(sys.argv[2:]))
    if sys.argv[1:2] == ['usage']:
        from . import usage
        raise SystemExit(usage.main(sys.argv[2:]))
    if sys.argv[1:2] == ['local-shadow']:
        from . import local_shadow
        raise SystemExit(local_shadow.main(sys.argv[2:]))
    if sys.argv[1:2] == ['local-trial']:
        from . import local_trial
        raise SystemExit(local_trial.main(sys.argv[2:]))
    if sys.argv[1:2] == ['record']:
        from . import record
        raise SystemExit(record.main(sys.argv[2:]))
    if sys.argv[1:2] == ['propose']:
        from . import propose
        raise SystemExit(propose.main(sys.argv[2:]))
    if sys.argv[1:2] == ['muse']:
        from . import muse
        raise SystemExit(muse.main(sys.argv[2:]))
    p = argparse.ArgumentParser(prog='runner', epilog='Candidate preflight: runner verify --attempt ID --result FILE (no task-state writes).')
    p.add_argument('cmd', choices=['status', 'serve', 'tick', 'ingest', 'land', 'run', 'register', 'mode-report'])
    p.add_argument('path', nargs='?')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--commit', help='land this exact immutable commit; land only')
    args = p.parse_args()
    if args.commit and args.cmd != 'land':
        p.error('--commit is only supported by land')
    if args.cmd == 'run':
        raise SystemExit(schedules.run_now(args.path))
    if args.cmd == 'register':
        from . import workspace
        return print(workspace.register(args.path))
    if args.cmd == 'land':
        raise SystemExit(land.land(args.path, commit=args.commit))
    db = store.connect()
    if args.cmd == 'status':
        return status(db)
    if args.cmd == 'serve':
        return loop.serve()
    if args.cmd == 'mode-report':
        from . import mode
        return print(json.dumps(mode.report(db), indent=1))
    if args.cmd == 'ingest':
        return print(json.dumps(intake.ingest(db, loop.config())))
    print(json.dumps(loop.Runner(db, loop.config()).tick(dry_run=args.dry_run)))


if __name__ == '__main__':
    main()
