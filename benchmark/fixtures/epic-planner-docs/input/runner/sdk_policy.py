"""Installation policy retained by the host; never shipped in the independent SDK."""
import re
from pathlib import Path

CODE = Path.home() / 'VaultsInternal/CodingVault'
REGISTRY = Path.home() / 'VaultsInternal/_meta/services/nexus-work-registry.json'
LAND = ('Follow the repository/workspace-specific installation and landing instructions, including any '
        'task-required guarded installer and its exact receipt-selected commit. When an exact commit is required, '
        'never substitute the checkout\'s latest HEAD. When no more specific road applies, use this fallback: '
        'run the repo\'s own tests, commit by name (git add <paths>; no AI attribution or Co-Authored-By), '
        'then land with `cd /Users/slowember/VaultsInternal/CodingVault/nexus-office && '
        'python3.12 -m runner land <checkout>`: it serializes fast-forward landing per repo, pins the selected '
        'commit, and pushes that exact commit to the remote default branch without changing shared working files or index. '
        'Other agents edit the same checkout concurrently: touch and stage only your own paths. If committed histories '
        'have diverged, preserve unrelated work and local commits, reconcile committed histories explicitly, then land again. '
        'Landing never automatically rebases or stashes. If the change has a live '
        'surface, deploy it through the repo\'s documented road and open the live URL yourself. Do not close the '
        'issue or comment on it; the runner verifies and closes.')
EXAM_LAND = ('This is exam work: it lands ONLY as an open pull request via `runner propose` (see Work mode above), never '
             'on main and never via `runner land`; never merge it. Run the repo\'s own tests first. Do not close the issue or '
             'comment on it; the runner verifies the PR and puts it in front of Aria.')
SPLIT = ('Act as the epic planner. First run `python3.12 -m runner epic prompt <owner/repo#number>` '
         'and follow its complete planning contract. Inspect the canonical checkout, primary evidence, prior issues '
         'and commits before deciding the split. Calculate estimated size, risk, file scope, dependencies and '
         'unknowns with evidence; resolve unknowns before handing work off. If one session suffices, execute '
         'the task instead. Otherwise produce 2..5 independently shippable children with exact ownership, '
         'implementation steps, context, constraints, resources, acceptance commands and definition of done. '
         'Write the structured plan to a JSON file; run `python3.12 -m runner epic validate PLAN.json`, then '
         '`python3.12 -m runner epic publish PLAN.json`. This is the only split publication path. '
         'The publisher preserves the parent objective and acceptance, links every child, and declares only '
         'justified prerequisite edges. Independent children must have no Depends on. Never make a child '
         'depend on its parent. Return done=true, commit="", live_url=the parent URL, evidence=[], '
         'children=[all published child URLs]. Leave the parent open; the DAG waits for actual child completion.')
RESULT = ('Finish with ONLY this JSON as your final message: {"done": true|false, "commit": "<sha on origin/main; owner/repo@sha if it landed in another repo>", '
          '"live_url": "<URL Aria can open that shows the result; if the change has no web page (backend, CLI, data, '
          'infra, tests), the GitHub commit URL https://github.com/<owner>/<repo>/commit/<sha>, never file:// or localhost>", "expect_text": "<exact text the live page must '

          'contain if the acceptance names one, else empty>", "evidence": ["<absolute paths of the PNGs from '
          'the live page showing the change, captured THIS attempt with the repo\'s documented capture command>"], "children": [], "blocker": "<empty, or the concrete thing only a human '
          'can resolve: a missing credential you cannot reach, or copy the repo instructions reserve for a human; or, when '
          'the task cannot finish until something else happens, \'waits on <the thing>\' naming it as owner/repo#N or a YYYY-MM-DD '
          'date (the runner holds the task and wakes it when that resolves)>", "options": [<with a blocker: 2-4 short concrete choices the owner '
          'can pick, your recommended one first, each a full sentence actionable on its own; else empty>]}. Nothing else is a blocker. '
          'When a choice is needed (which build source, which lesson to verify on, an unpublished lesson named in the '
          'acceptance, an approach), pick the most reasonable reading consistent with the repo instructions (AGENTS.md/CLAUDE.md), do it, and state the '
          'assumption in one line of your commit message. Never publish or freeze a parked lesson to satisfy a check: '
          'verify on its local preview or an equivalent published page instead. Figure it out and do it.')
AUTH = ('Auth check, first minute: make one trivial authenticated call (e.g. `gh auth status`, plus any tool or MCP the '
        'task needs). If your own session or a required credential is dead (expired/revoked OAuth, "Failed to authenticate"), '
        'stop at once: reply with ONLY the line `AUTH DEAD: Failed to authenticate: <the error>` and no result JSON. The runner '
        'ends the attempt as machine and retries on a live account. Never work for hours on a dead session.')
NO_WAIT = ('Let commands you started finish, including a publish lock, deployment, tests, and your subagents. '
           'Use their supported wait tools and integrate their results; an owned command still running is not a blocker. '
           'Claude: start publications and other commands that may exceed ten minutes with Bash '
           'run_in_background=true and timeout=7200000 (two hours). A longer foreground timeout is capped '
           'at ten minutes, then receives only another ten minutes in the background. Retain the task ID/output '
           'path and consume its terminal result before final JSON; a child notification saying its own work '
           'is still running is interim. If a command times out, inspect existing receipts and current external '
           'state before resuming unfinished work; never start a duplicate publication. '
           'Codex: retain and resume a yielded exec session until actual exit. '
           'Never idle on an external dependency: no sleep loop, timed re-check, or next check in N minutes. '
           'If work cannot proceed until an independent external dependency resolves (another issue, a threshold '
           'holding), end the attempt NOW as blocked naming the wait: waits on owner/repo#N or the condition '
           '(include a YYYY-MM-DD recheck date for a condition). The runner holds the task and wakes it. '
           'A monitoring or sampling job is not an attempt work item: do one check, record the reading, end.')
SUBAGENTS = ('Use subagents freely for independent or parallel parts of the task (research, review, separate files); '
             'give each a precise brief and integrate their results yourself. '
             'Claude: subagents run shell commands in the foreground; the main agent alone owns background shell '
             'jobs, publications, and deployments. Delegate preparation, edits, bounded tests, and review; '
             'have subagents return completed artifacts. '
             'Do not delegate a publication to a child: print mode can exit and kill a child-owned background shell '
             'even with a two-hour command timeout. Start that command in the main agent, retain its task ID, '
             'and consume its terminal result. A child reporting running/waiting has not completed the work.')
AGENTDB = ('Memory: run `agentdb recall "<concrete nouns from this task: files, commands, systems>"` before starting '
           'and again after any surprise or failure. Record anything a future agent would step on with '
           '`agentdb learn <failure|gotcha|pattern|preference> "what" "why"`.')
SHADOW = ('Local-model shadow collection: after you determine a bounded implementation contract and an '
          'existing failing, isolated, credential-free acceptance test, BEFORE editing, enqueue one copied-tree '
          'comparison using `python3.12 -m runner local-trial --enqueue --root <checkout> --ref <this task ref> '
          '--contract <explicit mechanism and behavior> --path <owned file> [--path ...] --test <documented command>` '
          'from the nexus-office checkout. Keep snapshots below 200MB; exclude personal/client data. '
          'Skip if the test needs network, production effects, credentials or undocumented commands; '
          'record the concrete ineligibility reason in your evidence. This optional operation must never delay '
          'or replace your frontier work. Continue independently; never apply local output, change routing or '
          'treat its gate as live completion. After your work, independently review matching private '
          '`RUNNER_HOME/local-shadows/queue/<id>/<model-name>.json` receipts if available; preserve failures. '
          'Write `<model-name>.review.json` only after inspection with verdict verified or failed and an evidence '
          'path. Otherwise leave ungraded; a model claim or passing test alone earns no success credit.')
MUSE = ('Muse-side work only (Muse cron bodies, Muse-side state, or questions only Muse can answer). '
        'Shell: `ssh muse` reaches Muse\'s VM as root (reverse tunnel the VM opens to Studio localhost:2222, '
        'key ~/.ssh/muse_vm_ed25519; trust scope: Studio access = VM root; details nexus-office #1154). '
        'Use it directly for Muse-side work you are already authorized to do instead of working around it '
        'or asking Aria. It grants no new access to Aria\'s accounts, money or identity; never use it for '
        'runner-side work. It lands as root, so ~ is /root: Muse\'s workspace (cron bodies under workspace/goals/.../crons/) is /home/hatch/workspace. '
        'Muse is reachable; "Studio cannot reach Muse" is never a blocker. Connection refused on 2222 means the VM tunnel is down: ask Muse to restore it via the inbox and end the attempt blocked naming that ask; never wait in a loop inside the attempt. '
        'Messages: the file inbox ~/Library/Application Support/muse-inbox/ (README.md there is the spec; '
        'asks to inbox/, replies in outbox/, Muse reads every 30 min); GitHub issues and the `muse` label are '
        'retired. One exact ask with evidence per message; verify the reply on your own affected surface. '
        'Your assigned task issue still stays open for runner verification and closure. '
        'Money, irreversible actions, identity, or Aria\'s voice go to her digest queue, never over SSH. '
        'Read it filtered, never whole: `python3.12 -m runner muse list --for <your ref>` (open, last 7 days, newest first); search every folder, archive included, with `python3.12 -m runner muse find <text>`; `runner muse show <id>` reads one message. Ask with `python3.12 -m runner muse ask --from runner:<ref> --subject S --body B`. Route to Muse when you cannot do a thing yourself: a browser action your sandbox blocks or a site login you lack (Muse runs its own Chromium on its VM), or a Muse-side permission; capabilities: docs/muse-channel.md. After independently verifying a reply, archive it with `python3.12 -m runner muse ack <id> --evidence E`; an answer alone is not completion. '
        'Office Ask is Studio chat, not Muse; the runner asks table is an intake dedup '
        'ledger, not a question queue. Do not create any new access path to Muse.')


def account_scope(repo, task=None):
    # Company ownership must fail closed even if its workspace cannot import.
    identity = (repo or '').lower()
    if identity.startswith('thinking-brain-school/') or identity in ('ariaxhan/thinking-brain-school', 'ariaxhan/tbs-engagement-meta'):
        return 'tbs'
    if task is not None:
        task = dict(task)
        title = str(task.get('title') or '')
        text = ' '.join(str(task.get(k) or '') for k in ('title', 'note', 'ref'))
        if re.search(r'(?i)(?:thinking-brain-school/|docs/tbs-handover/)', text) or re.search(
                r'(?i)\b(?:TBS|HomeClass|Mommy ?AI|LittleHello|Superpower ?AI|HomeWorship)\b', title):
            return 'tbs'
    return None


TBS = ('thinking-brain-school/',)
def is_tbs(repo):
    """TBS never uses a PR (Aria 2026-12-02): by repo, whatever the triage says."""
    r = (repo or '').lower()
    return r.startswith(TBS) or r.endswith('/thinking-brain-school')


EXAM = ('Work mode: EXAM (triage at intake: {line}). Really sensitive, dangerous or irreversible work: Aria reviews it '
        'before it lands. Do the full HOMEWORK review steps (cold read-over, reason it through, blind adversary). Do NOT '
        'commit at all (no git commit, no git add) and do NOT run `runner land`. Edit the files in the canonical '
        'checkout, leave them uncommitted, then open the pull '
        'request with ONLY `cd /Users/slowember/VaultsInternal/CodingVault/nexus-office && python3.12 -m runner propose '
        '<checkout> --ref {ref} --why "<why this is exam>" --body-file <file: what changed, the diff summary, how it was '
        'verified> <paths...>`. It commits exactly those paths onto a fresh exam/ branch from origin/main without '
        'touching HEAD or the shared index, pushes the branch, opens the PR against main, restores your paths in the '
        'checkout, and prints the PR URL then the commit. Never merge the PR and never enable auto-merge: Aria reviews '
        'it. Never perform the dangerous operation itself (no migration or backfill run, no deletion, '
        'no key rotation or revocation, no publish, no force-push): the PR carries the change, or a script or runbook '
        'for the operation, and Aria decides. Your result: commit = the printed commit, live_url = the PR URL, evidence = [].')


def batch_policy(task):
    return ((task['repo'] or '').lower() == 'thinking-brain-school/thinking-brain-school'
            and re.search(r'batch \d+', task['title'] or '', re.I) is not None)
