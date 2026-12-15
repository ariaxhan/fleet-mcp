#!/usr/bin/env python3
"""Oracle for kernel-claude#296: claude.yml parse/gate fix and explicit dispatch from filing workflows."""
import re, sys
from pathlib import Path

fails = []
def need(c, m):
    if not c: fails.append(m)

try:
    import yaml
except ImportError:
    yaml = None

def load(p):
    t = Path(p).read_text()
    if yaml:
        try:
            return t, yaml.safe_load(t)
        except Exception as e:
            fails.append(f'{p} does not parse: {e}')
    return t, None

def steps_of(doc):
    out = []
    for j in (doc or {}).get('jobs', {}).values():
        out += j.get('steps', [])
    return out

# ---- claude.yml
t, d = load('.github/workflows/claude.yml')
if d is not None:
    job = d['jobs']['claude']
    cond = str(job.get('if', ''))
    last = job['steps'][-1]
    prompt = str(last.get('with', {}).get('prompt', ''))
    need('${{' in prompt and '}}' in prompt and 'Implement issue #{0}' in prompt,
         'parsed prompt is truncated (needs ${{ }} and Implement issue #{0})')
    ab = str(last.get('with', {}).get('allowed_bots', ''))
else:
    m = re.search(r'^\s*prompt:\s*(\S.*)?$', t, re.M)
    need(m and (m.group(1) or '').startswith(('>', '|', '"', "'")) , 'prompt scalar must be a block or quoted scalar')
    cond = t
    ab = t
need('workflow_dispatch' in cond and 'github.repository_owner' in cond and 'github-actions[bot]' in cond,
     'job gate must allow workflow_dispatch from repository owner and github-actions[bot]')
need(all(x in cond for x in ('OWNER', 'MEMBER', 'COLLABORATOR')), 'trusted-author checks lost')
need('github-actions[bot]' in ab and 'workflow_dispatch' in ab, 'allowed_bots must be scoped to github-actions[bot] on workflow_dispatch')
need("allowed_bots: '*'" not in t and 'allowed_bots: "*"' not in t and 'allowed_non_write_users' not in t,
     'must not widen allowed_bots or set allowed_non_write_users')
need(not re.search(r'^\s*prompt:\s*\$\{\{.*#\{0\}', t, re.M), 'prompt still an unquoted plain scalar containing #')

# ---- filing workflows
for name in ('maintenance', 'research-scout', 'self-improve'):
    p = f'.github/workflows/{name}.yml'
    t, d = load(p)
    need('auto-trigger' not in t.lower(), f'{p}: untrue auto-trigger claim remains')
    if d is not None:
        perms = d.get('permissions') or {}
        need(isinstance(perms, dict) and perms.get('actions') == 'write', f'{p}: needs permissions actions: write')
        steps = steps_of(d)
        idx_agent = [i for i, s in enumerate(steps) if 'claude-code-action' in str(s.get('uses', ''))]
        idx_disp = [i for i, s in enumerate(steps) if 'gh workflow run claude.yml' in str(s.get('run', ''))]
        need(idx_disp, f'{p}: no step runs gh workflow run claude.yml')
        if idx_disp and idx_agent:
            need(min(idx_disp) > max(idx_agent), f'{p}: dispatch must come after the agent step')
        for i in idx_disp:
            s = steps[i]; run = str(s['run'])
            need('--repo "$GITHUB_REPOSITORY"' in run and '--ref main' in run and re.search(r'-f issue="?\$\{?ISSUE_NUMBER', run),
                 f'{p}: dispatch command arguments wrong')
            need('exit' in run or '::error' in run, f'{p}: dispatch failure is not reported/failed')
            need(not s.get('continue-on-error') and '|| true' not in run, f'{p}: dispatch failure is swallowed')
            need('gh issue create' not in run, f'{p}: dispatch must not re-create issues')
    else:
        need(re.search(r'^\s*actions:\s*write', t, re.M), f'{p}: needs actions: write')
        need('gh workflow run claude.yml' in t and '--ref main' in t and '--repo "$GITHUB_REPOSITORY"' in t, f'{p}: dispatch missing')
        need('::error' in t or 'exit' in t, f'{p}: failure handling missing')

if fails:
    print('FAIL'); [print(' -', f) for f in fails]; sys.exit(1)
print('PASS')
