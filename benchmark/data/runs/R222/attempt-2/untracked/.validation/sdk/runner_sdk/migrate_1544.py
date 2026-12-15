"""One-time migration to Runner v2 (nexus-office#1544). Delete after slice 4 verifies v2 live.

  python3.12 -m runner_sdk.migrate_1544 --db COPY.sqlite --repos o/r ...   dry run: GitHub writes recorded, not sent
  python3.12 -m runner_sdk.migrate_1544 --db LIVE.sqlite --repos ... --live  the real run (runner stopped)

What it does, in order, idempotently:
1. Rows: queued -> ready; hold/blocked -> waiting (a thing clears it) or needs-human (a person clears it), by note;
   retired -> deleted with a receipt kept (store.delete).
2. Every intake-excluded ref (the old dropped_refs bin) is fed through the new intake and gets a named state; the
   inferred contract is posted to the issue for a person to correct. The bin is then dropped.
3. Open issues with a Done when get a job title ('Do what - done when <one sentence>'); the number, body and history
   stay, and the old title goes in a comment first.
4. The legacy hold/blocked labels are deleted from every intake repo; GitHub's default labels stay.
5. Every migrated open row is stamped with its v2 source hash (final title, body, runner:off), so the first v2 intake
   reads the cutover itself as no change and re-sorts nothing (v1 hashed every label; v2 hashes only runner:off).
--only REPO...: touch only these repos (rows, excluded refs, renames, labels, hashes); any write outside them raises.
Prints one JSON receipt.
"""
import argparse, json, re, subprocess, sys
from datetime import datetime, timezone

from . import intake, loop, store, triage, trusted_host

LEGACY_LABELS = ('hold', 'blocked', 'parked', 'roadmap', 'on-hold', 'waiting on human')
# A legacy label meant a person said "not now". It survives as runner:off (the one off switch), or as Needs person
# when the label named a person; the migration never turns a parked issue into Ready work.
PERSON_LABELS = {'blocked', 'waiting on human', 'needs-aria', 'waiting on aria'}
PERSON_NOTE = re.compile(r'^(blocked on|intake review|exam:)|needs? (a )?person|answer|decide|decision|approv|review',
                         re.I)


def person_clears(note, legacy):
    """True when a person (not a thing) clears this wait: a human gate, a named person, or a decision."""
    note = note or ''
    if loop.human_gate(note) or loop.owner(note) != loop.OWNER or PERSON_NOTE.search(note):
        return True
    if trusted_host.match(note) or loop.HOLD_WAIT.search(note):
        return False
    return legacy == 'blocked'


def in_scope(ref_or_repo, only):
    return only is None or ref_or_repo.split('#')[0].lower() in only


def migrate_rows(db, only=None, unknown=()):
    counts = {'ready': 0, 'waiting': 0, 'needs-human': 0, 'deleted': 0}
    for row in db.execute("SELECT * FROM tasks WHERE state IN ('queued','hold','blocked','retired')").fetchall():
        if not in_scope(row['repo'] or row['ref'], only) or row['ref'] in unknown:
            continue
        if row['state'] == 'retired':
            store.delete(db, row['id'], 'retired before v2: source closed or deleted')
            counts['deleted'] += 1
            continue
        new = 'ready' if row['state'] == 'queued' else (
            store.NEEDS_PERSON if person_clears(row['note'], row['state']) else 'waiting')
        db.execute('UPDATE tasks SET state=?, note=? WHERE id=?',
                   (new, row['note'] or f"migrated from {row['state']}", row['id']))
        counts[new] += 1
    return counts


def view(ref):
    repo, n = ref.split('#')
    out = subprocess.run(['gh', 'issue', 'view', n, '-R', repo, '--json', 'title,body,labels,state,author,createdAt'],
                         capture_output=True, text=True, timeout=60)
    if out.returncode:
        return None
    i = json.loads(out.stdout)
    return {'title': i['title'], 'body': i['body'] or '', 'state': i['state'],
            'labels': [l['name'] for l in i['labels']], 'author': (i.get('author') or {}).get('login') or '',
            'createdAt': i.get('createdAt')}


def schema_comment(c, state, note, old_note):
    waits = ', '.join(c['waits_on']) or 'nothing'
    done = '\n'.join(f'- {d}' for d in c['done_when']) or '- (missing: add one observable release condition)'
    return ('The runner now reads three fields from every issue (nexus-office#1544). This is what it inferred '
            'for this one; correct the issue if any of it is wrong.\n\n'
            f'### Do what\n\n{c["do"]}\n\n### Done when\n\n{done}\n\n### Who can do it\n\n{c["who"]}\n\n'
            f'Waits on: {waits}\n\nState: **{state}**' + (f' ({note})' if note else '')
            + (f'\n\nWas excluded at intake: {old_note}' if old_note else ''))


def reclassify_excluded(db, write, fetch=view, only=None):
    """Feed every excluded ref through the new intake. Returns {ref: state}; 'closed' when the issue is closed.
    The bin goes once empty; a scoped run removes only the refs it named."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dropped_refs'").fetchone():
        return {}
    named = {}
    for ref, reason in db.execute('SELECT ref, reason FROM dropped_refs ORDER BY ref').fetchall():
        if not in_scope(ref, only):
            continue
        i = fetch(ref)
        if i is None:
            named[ref] = 'unknown — retry'
            continue
        if i['state'] != 'OPEN':
            row = store.task_by_ref(db, ref)
            if row is not None and row['state'] != 'done':
                store.delete(db, row['id'], 'excluded at intake; closed at source')
            named[ref] = 'closed'
            continue
        repo = ref.split('#')[0]
        row = store.task_by_ref(db, ref)
        old_note = (row['note'] if row is not None else '') or reason
        labels = list(i['labels'])
        legacy = sorted({l.lower() for l in labels} & (set(LEGACY_LABELS) | PERSON_LABELS))
        if legacy and not set(legacy) & PERSON_LABELS and intake.RUNNER_OFF not in labels:
            write.add_label(ref, intake.RUNNER_OFF)
            labels.append(intake.RUNNER_OFF)
        state, note = intake.classify(i['title'], i['body'], labels, repo)
        c = intake.contract(i['title'], i['body'], repo)
        if set(legacy) & PERSON_LABELS and state in ('ready', 'waiting'):
            state, note = store.NEEDS_PERSON, f"was labelled {', '.join(legacy)}: a person decides whether it runs"
        if state == 'waiting' and intake.RUNNER_OFF in labels and legacy:
            note = f"{note} (was labelled {', '.join(legacy)})"
        if state == 'split':  # the next live intake splits it; until then a person sees why it is not running
            state, note = store.NEEDS_PERSON, f"{len(c['done_when'])} Done when fields: the runner splits it on intake"
        if state == 'ready' and not c['waits_on']:
            refs = loop.dependencies(old_note, repo, ref)  # infer waits_on from the old note/labels
            if refs:
                state, note = 'waiting', 'waits on ' + ', '.join(sorted(refs))
                c['waits_on'] = sorted(refs)
        h = intake.digest(i['title'], i['body'], intake.RUNNER_OFF if intake.RUNNER_OFF in labels else '')
        store.upsert(db, 'github', ref, i['title'], h, repo, state, note, size=len(i['body']))
        row = store.task_by_ref(db, ref)
        if row['state'] != state:
            store.set_state(db, row['id'], state, note)
        if state == store.NEEDS_PERSON:
            db.execute('UPDATE tasks SET owner=? WHERE id=?', (i['author'] or store.OWNER, row['id']))
        if store.comment_once(db, row['id'], 'migrate-1544', 'schema'):
            write.comment(ref, schema_comment(c, state, note, old_note))
        named[ref] = state
    db.executemany('DELETE FROM dropped_refs WHERE ref=?',
                   [(r,) for r, state in named.items() if state != 'unknown — retry'])
    if db.execute('SELECT 1 FROM dropped_refs').fetchone():
        return named  # a scoped run leaves other repos' refs in the bin for their own run
    db.execute('DROP TABLE dropped_refs')
    return named


def job_title(title, body, repo=''):
    c = intake.contract(title, body, repo)
    # A missing Do what is never defaulted from the title: without the work description there is no
    # job title to rename to.
    if not c['do'] or not c['done_when'] or ' — done when ' in title:
        return None
    first = re.split(r'(?<=[.!?])\s|\n', ' '.join(re.sub(r'^\s*(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s*)?', '', line)
                                                for line in c['done_when'][0].splitlines()).strip())[0]
    title = f"{c['do']} — done when {first[:120]}"
    # GitHub rejects titles over 256 chars and the Do-what is unbounded, so a
    # computed title that long keeps the existing title instead of crashing
    # the migration (live run 1 died on thinking-brain-school#109, 1208 chars;
    # 40 of the 44 remaining renames are overlong).
    return title if len(title) <= 256 else None


def rename_open(db, write, fetch=view, only=None):
    renamed = []
    for row in db.execute("SELECT id, ref, repo, title FROM tasks WHERE source='github' AND state!='done'").fetchall():
        if not in_scope(row['ref'], only):
            continue
        i = fetch(row['ref'])
        if i is None or i['state'] != 'OPEN':
            continue
        new = job_title(i['title'], i['body'], row['repo'])
        if new and new != i['title']:
            write.comment(row['ref'], f'Renamed to a job title by the runner (nexus-office#1544). Old title: {i["title"]}')
            write.rename(row['ref'], new)
            db.execute('UPDATE tasks SET title=? WHERE id=?', (new, row['id']))
            renamed.append(row['ref'])
    return renamed


def stamp_hashes(db, write, fetch=view, only=None):
    """The v2 source hash of every open migrated row, from its final title (after any rename) and runner:off."""
    stamped = 0
    for row in db.execute("SELECT id, ref, title FROM tasks WHERE source='github' AND state!='done'").fetchall():
        if not in_scope(row['ref'], only):
            continue
        i = fetch(row['ref'])
        if i is None or i['state'] != 'OPEN':
            continue
        off = intake.RUNNER_OFF in [l.lower() for l in i['labels']] or row['ref'] in write.added_refs()
        db.execute('UPDATE tasks SET body_hash=? WHERE id=?',
                   (intake.digest(row['title'], i['body'], intake.RUNNER_OFF if off else ''), row['id']))
        stamped += 1
    return stamped


def delete_labels(repos, write, labels=LEGACY_LABELS):
    done = []
    for repo in repos:
        for name in labels:
            if write.delete_label(repo, name):
                done.append(f'{repo}:{name}')
    return done


def hydrate_deadlines(db, write, fetch, stored_times, only=None, unknown=()):
    """Hydrate source deadlines or backfill created + 48h, with a receipt for every decision.

    stored_times is captured before upsert can manufacture a migration-time creation date.
    An unavailable exclusion is untouched, including its task row, until its source can be read.
    """
    receipt = {'hydrated': [], 'backfilled': [], 'needs-human': [], 'unknown': list(unknown)}
    rows = db.execute("SELECT * FROM tasks WHERE state IN ('ready','waiting') AND COALESCE(deadline,0)=0").fetchall()
    for row in rows:
        ref = row['ref']
        if not in_scope(row['repo'] or ref, only) or ref in unknown:
            continue
        issue = fetch(ref) if row['source'] == 'github' else None
        c = intake.contract(issue['title'], issue['body'], row['repo']) if issue else {}
        deadline = c.get('deadline')
        basis = 'source Deadline'
        if deadline is None:
            created = intake.parse_deadline((issue or {}).get('createdAt') or '')
            basis = 'source createdAt + 48h'
            if created is None:
                created = stored_times.get(ref)
                basis = 'stored timestamp + 48h'
            if created is not None:
                deadline = created + intake.CONTRACT_DEADLINE_S
        if deadline is None:
            # Use the same retryable, one-comment escalation path as the picker.
            store.set_state(db, row['id'], store.NEEDS_PERSON, triage.NO_DEADLINE_NOTE)
            triage.escalate_missing_deadline(db, comment=write.comment, task_id=row['id'])
            receipt['needs-human'].append({'ref': ref, 'reason': triage.NO_DEADLINE_NOTE})
            continue
        db.execute('UPDATE tasks SET deadline=? WHERE id=?', (deadline, row['id']))
        item = {'ref': ref, 'deadline': deadline,
                'iso': datetime.fromtimestamp(deadline, timezone.utc).isoformat(), 'basis': basis}
        receipt['hydrated' if c.get('deadline') is not None else 'backfilled'].append(item)
    return receipt


class Live(intake.GitHub):
    def __init__(self):
        self.added = []

    def added_refs(self):
        return {r for r, _ in self.added}

    @staticmethod
    def rename(ref, title):
        repo, n = ref.split('#')
        subprocess.run(['gh', 'issue', 'edit', n, '-R', repo, '--title', title], capture_output=True, text=True,
                       timeout=60, check=True)

    @staticmethod
    def delete_label(repo, name):
        return subprocess.run(['gh', 'label', 'delete', name, '-R', repo, '--yes'], capture_output=True, text=True,
                              timeout=60).returncode == 0

    @staticmethod
    def create_label(repo, name):
        subprocess.run(['gh', 'label', 'create', name, '-R', repo, '--force', '--description',
                        'The runner does not run this issue'], capture_output=True, text=True, timeout=60, check=True)

    def add_label(self, ref, name):
        self.added.append((ref, name))
        repo, n = ref.split('#')
        subprocess.run(['gh', 'issue', 'edit', n, '-R', repo, '--add-label', name], capture_output=True, text=True,
                       timeout=60, check=True)


class DryRun(intake.Recorder):
    def __init__(self):
        super().__init__()
        self.renamed, self.labels, self.added, self.created_labels = [], [], [], []

    def create_label(self, repo, name):
        self.created_labels.append((repo, name))

    def add_label(self, ref, name):
        self.added.append((ref, name))

    def added_refs(self):
        return {r for r, _ in self.added}

    def rename(self, ref, title):
        self.renamed.append((ref, title))

    def delete_label(self, repo, name):
        self.labels.append((repo, name))
        return True


class Scoped:
    """Every GitHub write passes through here; one aimed outside the allowlist raises before it is sent."""

    def __init__(self, write, only):
        self.inner, self.only = write, only

    def __getattr__(self, name):
        attr = getattr(self.inner, name)
        if name not in ('comment', 'create', 'close', 'rename', 'add_label', 'create_label', 'delete_label'):
            return attr

        def guarded(target, *a):
            if not in_scope(target, self.only):
                raise PermissionError(f'migrate_1544 --only {sorted(self.only)}: refused {name} on {target}')
            return attr(target, *a)
        return guarded


def run(db, repos, write, fetch=view, only=None):
    only = {r.lower() for r in only} if only else None
    if only is not None:
        repos = [r for r in repos if in_scope(r, only)]
        write = Scoped(write, only)
    cache = {}
    fetch_once = lambda ref: cache[ref] if ref in cache else cache.setdefault(ref, fetch(ref))  # noqa: E731
    stored_times = {r['ref']: next((r[k] for k in ('created', 'updated') if r[k] is not None), None)
                    for r in db.execute('SELECT ref,created,updated FROM tasks')}
    # A dropped ref's observed time is also a pre-migration stored timestamp. Epoch 0 is a valid timestamp.
    if 'observed' in {r[1] for r in db.execute('PRAGMA table_info(dropped_refs)')}:
        for ref, observed in db.execute('SELECT ref,observed FROM dropped_refs'):
            if stored_times.get(ref) is None and observed is not None:
                stored_times[ref] = observed
    # Establish uncertainty before any legacy row (including retired) can be changed or deleted.
    unknown = []
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='dropped_refs' AND type='table'").fetchone():
        unknown = [r[0] for r in db.execute('SELECT ref FROM dropped_refs')
                   if in_scope(r[0], only) and fetch_once(r[0]) is None]
    receipt = {'rows': migrate_rows(db, only, unknown)}
    for repo in repos:  # runner:off must exist before any issue gets it
        write.create_label(repo, intake.RUNNER_OFF)
    named = reclassify_excluded(db, write, fetch_once, only)
    receipt['excluded'] = {'total': len(named), 'named': sum(s in store.STATES for s in named.values()),
                           'closed': sum(s == 'closed' for s in named.values()),
                            'unknown': sum(s == 'unknown — retry' for s in named.values()),
                            'dropped': sum(s not in (*store.STATES, 'closed', 'unknown — retry') for s in named.values()),
                           'by_state': {s: sum(v == s for v in named.values()) for s in set(named.values())},
                           'refs': named}
    receipt['renamed'] = rename_open(db, write, fetch_once, only)
    receipt['deadlines'] = hydrate_deadlines(db, write, fetch_once, stored_times, only,
                                            [r for r, s in named.items() if s == 'unknown — retry'])
    receipt['hashes_stamped'] = stamp_hashes(db, write, fetch_once, only)
    receipt['labels_deleted'] = delete_labels(repos, write)
    receipt['states'] = dict(db.execute('SELECT state, COUNT(*) FROM tasks GROUP BY 1').fetchall())
    return receipt


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--db', required=True)
    ap.add_argument('--repos', nargs='+', required=True, help='every intake repo (labels are deleted from each)')
    ap.add_argument('--live', action='store_true', help='send GitHub writes; without it they are recorded only')
    ap.add_argument('--only', nargs='+', help='touch only these repos; a write anywhere else raises')
    a = ap.parse_args(argv)
    db = store.connect(a.db)
    write = Live() if a.live else DryRun()
    receipt = run(db, a.repos, write, only=a.only)
    if not a.live:
        receipt['dry_run'] = {'comments': len(write.comments), 'renamed': len(write.renamed), 'labels': len(write.labels),
                              'runner_off_added': len(write.added)}
    json.dump(receipt, sys.stdout, indent=1, default=str)
    print()


if __name__ == '__main__':
    main()
