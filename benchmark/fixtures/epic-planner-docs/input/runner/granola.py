"""Global Granola triage (nexus-office#1272). Every synced Granola meeting flows through here, whatever
account recorded it: one agent call classifies its actionable items by domain, and each domain's items
go to the route that owns them. Nothing is dropped for being outside one workspace, and no workspace
receives another domain's items.

Routes (ROUTES below, plus any workspace GRANOLA_ROUTES entries {domain, about, repo}):
  job       Muse inbox: Muse keeps the NYC Jobs tracker
  personal  Muse inbox: Muse keeps Aria's personal layer
  client    ariaxhan/muse-asks issue: client work (IPG, Blink Build, Cloudflare, ...) Aria decides on
  aria      ariaxhan/muse-asks issue: anything only Aria can decide or do
  <ws>      an issue in that workspace's repo (TBS: Thinking-Brain-School/thinking-brain-school)
A meeting with no actionable item for anyone is recorded `none`, never routed.

Dedup key is the meeting's start minute + title, not its Granola id, so the same meeting re-synced
from a new account (the hello@ migration, #1274) is never triaged twice. Ledger: the runner `asks`
table, ref `granola-global:<key>[:<domain>]`; receipts one row per meeting in granola-routes.jsonl.
Run: python3.12 -m runner.granola [--dry-run]. Triggered by jobctl com.nexus.granola-processor.
"""
import datetime as dt
import json
import hashlib
import re
import subprocess
import sys
from pathlib import Path

from . import accounts, muse, store, workspace
from runner_sdk import pipeline

VAULT = Path.home() / 'Developer/Vaults'
SYNC_STATE = VAULT / '_meta/granola/state.json'
RECEIPTS = store.HOME / 'granola-routes.jsonl'
SINCE = dt.datetime(2026, 10, 9, tzinfo=dt.timezone.utc)  # first meeting on the TBS account app session (the 39)
LIMIT = 8
MAX_TEXT = 150_000  # whole transcript goes to the agent (over stdin); ~1 token per Korean char keeps it in context; past this, ask Aria rather than drop items
CREATE = 'CREATE TABLE IF NOT EXISTS asks(ref TEXT PRIMARY KEY, issue TEXT NOT NULL, account TEXT NOT NULL, at REAL NOT NULL)'
ROUTES = {
    'job': {'about': "Aria's own job search: applications, interviews, recruiters, take-home assignments, offers",
            'muse': 'NYC Jobs tracker'},
    'personal': {'about': "Aria's personal life: health, family, friends, errands, money, personal plans",
                 'muse': 'personal follow-ups'},
    'client': {'about': "Aria's consulting or client work outside the workspaces listed (IPG, Blink Build, Cloudflare, "
                        'collaborators, partners)', 'repo': 'ariaxhan/muse-asks'},
    'aria': {'about': 'Anything else needing a decision or action only Aria can take', 'repo': 'ariaxhan/muse-asks'},
}
ITEM = pipeline.ITEM
SCHEMA = pipeline.SCHEMA
PROMPT = """Triage this Granola meeting for Aria. Granola records all of her meetings, so it can be about any part
of her life. Find every concrete actionable item: a request, decision, commitment or follow-up that needs
someone on Aria's side to do something. Recaps, opinions, talk content with no follow-up, and pure
scheduling chatter are not items. Do not invent an owner or a commitment. Any job-search meeting (an interview,
recruiter call or networking for a role) is always a job item: record the company, role, stage, and next step
(including awaiting their reply) so the tracker stays current.
Give each item exactly one domain from this table:
{table}
Group each domain's items into one entry: a short plain title (no em dashes), outcome = two to four sentences
saying what was asked or decided and what done looks like, acceptance = one to five checkable items.
For TBS, this is a planning parent, not permission to execute mixed-course work. Include source_quotes:
one to six minimal literal request/decision excerpts (at most 1500 characters each) from the VERBATIM
transcript, never the summary. Include relevant later qualifications or deferrals, not only an earlier
aspiration. Exclude unrelated financial, personal and other-client material; never copy the whole meeting.
Recording labels such as System audio and Microphone are channels, not authenticated speaker identities.
Put your inferred scope in outcome as interpretation, not a quotation or a new user command. The recovery
coordinator will plan course-pure children using existing ownership; do not invent duplicate lesson work.
For all other domains source_quotes is an empty array; their existing routing is unchanged.
Return only JSON {{"items": [{{"domain", "title", "outcome", "acceptance", "source_quotes"}}]}}; an empty list when there is nothing.
Do not run commands or change anything.

Source: {source}
Meeting:
{text}"""


def routes():
    out = dict(ROUTES)
    for r in workspace.collect('GRANOLA_ROUTES'):
        out[r['domain']] = dict(r)
    for route in out.values():
        if route.get('repo', '').lower() == 'thinking-brain-school/thinking-brain-school':
            route.setdefault('render', lambda entry, item: body(entry, item, tbs=True))
            route.setdefault('title', lambda entry, text: 'TBS meeting source review required'
                             if text.startswith('## Goal\n') else entry['title'][:200])
            route.setdefault('labels', ['tracking'])
    return out


def meeting_time(raw):
    return pipeline.meeting_time(raw)


def key(meta):
    return pipeline.key(meta)


def brief(db, item, run=subprocess.run):
    return pipeline.brief(db, item, accounts=accounts, routes=routes,
                          prompt=PROMPT, schema=SCHEMA,
                          repo=Path(__file__).resolve().parent.parent, run=run)


def tbs_quotes(entry, item):
    """Verify only the mirror's explicit verbatim JSON transcript; never its summary."""
    match = re.search(r'^## Verbatim transcript\s*\n+```(?:text|json)\s*\n(.*?)\n```', item['text'], re.M | re.S)
    try:
        raw = json.loads(match[1]) if match else {}
        transcript = raw['transcript']
        if raw.get('truncated') is not False or not isinstance(transcript, str):
            raise ValueError('missing complete verbatim transcript')
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError('TBS Granola source verification: complete verbatim transcript unavailable') from exc
    quotes = entry.get('source_quotes')
    if not isinstance(quotes, list) or not 1 <= len(quotes) <= 6:
        raise ValueError('TBS Granola source verification: require 1–6 transcript excerpts')
    verified = []
    for quote in quotes:
        if (not isinstance(quote, str) or not quote.strip() or len(quote) > 1500
                or quote not in transcript or quote == transcript):
            raise ValueError('TBS Granola source verification: excerpt is missing, too long or not literal')
        at = transcript.index(quote)
        boundary = transcript.rfind('\n\n', 0, at)
        start = boundary + 2 if boundary >= 0 else 0
        # Preserve the recording label without turning it into a named person.
        label = transcript[start:at + len(quote)].split(':', 1)[0]
        if label not in ('System audio', 'Microphone'):
            label = 'Unidentified recording channel'
        verified.append((label, quote, at))
    return verified, hashlib.sha256(transcript.encode()).hexdigest()


def body(entry, item, *, tbs=False):
    if tbs:
        try:
            quotes, digest = tbs_quotes(entry, item)
        except ValueError:
            # Keep one visible owner without publishing an unverified model
            # request or stopping unrelated domains/meetings in this global pass.
            digest = hashlib.sha256(item['text'].encode()).hexdigest()
            mirror = item.get('mirror_path', 'not recorded')
            return ('## Goal\n\nSource review required before planning TBS work.\n\n'
                    'No verified transcript excerpt available; source review required.\n\n'
                    '## Approach\n\nTracking parent only. Transcript excerpts were unavailable '
                    'or failed literal verification. No generated request or acceptance has been accepted. '
                    'The recovery coordinator must inspect the first-party source and update this existing '
                    'parent before planning course-pure children.\n\n'
                    '## Acceptance\n\n- [ ] Review the first-party source, record minimal verified '
                    'TBS excerpts and separate interpretation, or document that no TBS action is supported.\n'
                    + f"\n## Source\n\n- {item['source']} ({item['ref']})\n"
                    + f'- Private cached mirror: `{mirror}`; SHA256 `{digest}`.\n'
                    + f"\n<!-- runner-ask:{item['ref']} -->")
        excerpts = '\n\n'.join(f'{label} (recording label only), transcript character {at}:\n'
                                + '\n'.join('> ' + line for line in quote.splitlines())
                                for label, quote, at in quotes)
        return ('## Verified transcript excerpts\n\n' + excerpts + '\n\n## Interpretation\n\n'
                + entry['outcome'].strip() + '\n\n## Approach\n\n'
                'Tracking parent only. The recovery coordinator plans course-pure children through '
                'existing ownership and mapping; this parent does not authorize product execution.\n\n'
                '## Acceptance\n\n' + ''.join(f'- [ ] {a}\n' for a in entry['acceptance'])
                + f"\n## Source\n\n- {item['source']} ({item['ref']})\n"
                + f'- Private cached verbatim transcript SHA256: `{digest}`; channel labels do not establish identity.\n'
                + f"\n<!-- runner-ask:{item['ref']} -->")
    return pipeline.body(entry, item)


def file(domain, entry, item, gh=subprocess.run):
    """Route one domain's entry. Returns the destination receipt (issue URL or muse message id)."""
    route = routes().get(domain) or ROUTES['aria']
    if route.get('muse'):
        msg = muse.ask(f'runner:granola-{item["key"]}', f'Granola {route["muse"]}: {entry["title"]}'[:200],
                       f'Add to {route["muse"]}.\n\n' + body(entry, item))
        return f'muse:{msg["id"]}'
    return pipeline.file(route, entry, item, render=route.get('render', body), gh=gh)


def _oversized(meta, item):
    return [{'domain': 'aria', 'title': f"Granola meeting too long to triage: {meta.get('title')}",
             'outcome': f'The transcript is {len(item["text"])} characters, over the {MAX_TEXT} limit, '
                        'so automatic triage refused it rather than drop part of it. Read it and '
                        'route its action items by hand.',
             'acceptance': ['Action items from this meeting are routed']}]


def run(db=None, sync=None, brief_fn=brief, file_fn=file, dry_run=False, limit=LIMIT):
    return pipeline.run(db or store.connect(), sync, root=VAULT, sync_state=SYNC_STATE,
                        receipts=RECEIPTS, since=SINCE, routes=routes, base_routes=ROUTES,
                        fallback_domain='aria', max_text=MAX_TEXT, oversized=_oversized,
                        brief_fn=brief_fn, file_fn=file_fn, create=CREATE,
                        dry_run=dry_run, limit=limit)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    limit = int(argv[argv.index('--limit') + 1]) if '--limit' in argv else LIMIT
    for r in run(dry_run='--dry-run' in argv, limit=limit):
        print(json.dumps(r))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
