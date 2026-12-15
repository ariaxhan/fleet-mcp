"""Bind installation policy and optional services to the independent runner SDK.

No SDK module imports this package. Historical runner.* imports alias the SDK
module objects, preserving module state and existing integrations.
"""
import importlib
from contextvars import ContextVar
import json
import subprocess
from pathlib import Path
from runner_sdk import accounts, agent, mode, services, store, triage, workspace
from . import sdk_policy as policy


def _call(module, name, *args, **kwargs):
    return getattr(importlib.import_module('.' + module, __package__), name)(*args, **kwargs)


def _attempt_ended(db, attempt_id, outcome, summary):
    if any(r[2] for r in db.execute('PRAGMA database_list')):
        try:
            subprocess.Popen(['agentdb', 'emit', 'agent', 'runner-attempt', '0', json.dumps(
                {'attempt': attempt_id, 'outcome': outcome, 'summary': summary[:300]})], cwd=Path(__file__).parent,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            pass


def _env_policy(name, account, env):
    env['NEXUS_LANE'] = name
    return env


_EPIC_PARENT = ContextVar('epic_parent', default=None)


def _epic_judge(original, self, task_id, attempt_id, result, path):
    task = store.task(self.db, task_id)
    token = _EPIC_PARENT.set(task['ref'])
    try:
        return original(self, task_id, attempt_id, result, path)
    finally:
        _EPIC_PARENT.reset(token)


def install():
    for name in ('CODE', 'REGISTRY', 'LAND', 'EXAM_LAND', 'SPLIT', 'RESULT', 'AUTH',
                 'NO_WAIT', 'SUBAGENTS', 'AGENTDB', 'SHADOW', 'MUSE'):
        setattr(agent, name, getattr(policy, name))
    agent.OWNER_LOGIN = 'ariaxhan'
    store.ATTEMPT_ENDED = _attempt_ended
    accounts.ENV_POLICY = _env_policy
    accounts.PERSONAL['personal-claude']['oauth_token_keychain'] = 'claude-setup-token'
    accounts.CODEX = '/Users/slowember/.local/bin/codex'
    accounts.SCOPE_POLICY = policy.account_scope
    accounts.FALLBACK_SCOPE_POLICY = lambda task: policy.account_scope('', task)
    accounts.PRESERVE_SKILLS_SCOPES = ('tbs',)
    mode.EXAM_EXEMPT = policy.is_tbs
    mode.is_tbs = policy.is_tbs  # compatibility for host consumers
    mode.EXAM = policy.EXAM
    mode.LESSON = policy.re.compile(r'\blesson|\bL\d{3}\b|homeclass|curriculum', policy.re.I)
    triage.INTERNAL_REPOS = ('ariaxhan/nexus-office', 'ariaxhan/vaults')
    triage.ASK_ONLY_REPOS = ('ariaxhan/muse-asks',)
    workspace.POLICY = Path(__file__).with_name('workspace-policy.json')
    services.record.spawn = lambda *a, **k: _call('record', 'spawn', *a, **k)
    services.local_shadow.offer = lambda *a, **k: _call('local_shadow', 'offer', *a, **k)
    services.schedules.Schedules = lambda *a, **k: _call('schedules', 'Schedules', *a, **k)
    from runner_sdk import loop
    loop.BATCH_POLICY = policy.batch_policy
    loop.children_ok = lambda urls: _call('epic', 'children_ok', urls, parent=_EPIC_PARENT.get())
    if not getattr(loop.Runner.judge, '_epic_bound', False):
        original_judge = loop.Runner.judge
        def judge(self, *args, **kwargs):
            return _epic_judge(original_judge, self, *args, **kwargs)
        judge._epic_bound = True
        loop.Runner.judge = judge
