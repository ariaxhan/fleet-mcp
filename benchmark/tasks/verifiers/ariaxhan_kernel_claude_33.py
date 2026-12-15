#!/usr/bin/env python3
"""Oracle for kernel-claude#33: post-compaction context restoration via a PreCompact marker and a
UserPromptSubmit hook. Simulates a compaction offline: runs the repo's PreCompact hook in a scratch git
project, then the UserPromptSubmit hook twice. No network, no real AgentDB."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

fails = []
ROOT = Path.cwd()
def fail(m): fails.append(m)

# --- hooks.json: UserPromptSubmit entry pointing at an existing script
hj = ROOT / 'hooks/hooks.json'
restore = None
try:
    data = json.loads(hj.read_text())
    ups = data['hooks'].get('UserPromptSubmit')
    if not ups:
        fail('hooks.json has no UserPromptSubmit hook')
    else:
        for ent in ups:
            for h in ent.get('hooks', []):
                cmd = h.get('command', '')
                if h.get('type') == 'command' and 'CLAUDE_PLUGIN_ROOT' in cmd:
                    p = ROOT / cmd.replace('${CLAUDE_PLUGIN_ROOT}', '').lstrip('/').split(' ')[0]
                    if p.is_file():
                        restore = p
        if restore is None:
            fail('UserPromptSubmit hook command does not resolve to an existing script under the plugin root')
        for ent in ups:
            for h in ent.get('hooks', []):
                if isinstance(h.get('timeout'), (int, float)) and h['timeout'] > 15:
                    fail('UserPromptSubmit timeout too large for a per-message hook')
except Exception as e:
    fail('hooks/hooks.json unreadable: %s' % e)

pre = ROOT / 'hooks/scripts/pre-compact-commit.sh'
if not pre.is_file():
    fail('pre-compact-commit.sh missing')
if not (ROOT / 'hooks/scripts/post-compact-restore.sh').is_file() and restore is None:
    fail('no post-compaction restore script found')
elif restore is not None and not os.access(restore, os.X_OK) and False:
    pass

# --- static checks
if pre.is_file():
    ptxt = pre.read_text()
    if '.compact-marker' not in ptxt:
        fail('pre-compact-commit.sh does not write the .compact-marker')
    if re.search(r'compact-marker[^\n]*\$\$|/tmp/kernel-compact-marker', ptxt):
        fail('marker path must not be PID-scoped or in /tmp')
    if not re.search(r'compact', ptxt) or not re.search(r'sqlite3|agentdb', ptxt):
        fail('no compaction telemetry in pre-compact hook')
if restore is not None:
    rtxt = restore.read_text()
    if re.search(r'compact-marker[^\n]*\$\$|/tmp/kernel-compact-marker', rtxt):
        fail('restore script uses PID/tmp-scoped marker')
gi = ROOT / '.gitignore'
if not gi.is_file() or not re.search(r'^\s*/?(_meta/)?\.compact-marker\s*$|compact-marker', gi.read_text(), re.M):
    fail('.gitignore does not exclude .compact-marker')
tests = ROOT / 'tests'
if not tests.is_dir() or not any(re.search(r'compact', p.read_text(errors='replace'), re.I) and re.search(r'restor|marker', p.read_text(errors='replace'), re.I)
                                  for p in tests.rglob('*') if p.is_file() and p.suffix in ('.sh', '.py', '.bats', '.js')):
    fail('no test simulating compaction/restoration found under tests/')

# --- behavioural simulation
if pre.is_file() and restore is not None:
    tmp = Path(tempfile.mkdtemp())
    proj = tmp / 'proj'; vaults = tmp / 'vaults'
    proj.mkdir(); (vaults / '_meta/agentdb').mkdir(parents=True); (vaults / '_meta/agents').mkdir(parents=True)
    env = dict(os.environ)
    env.update({'CLAUDE_PROJECT_DIR': str(proj), 'KERNEL_VAULTS': str(vaults), 'HOME': str(tmp / 'home'),
                'CLAUDE_PLUGIN_ROOT': str(ROOT), 'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull,
                'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t.invalid', 'GIT_COMMITTER_NAME': 't',
                'GIT_COMMITTER_EMAIL': 't@t.invalid'})
    (tmp / 'home').mkdir()
    def run(script, stdin='{}', cwd=None):
        return subprocess.run(['bash', str(script)], input=stdin, capture_output=True, text=True,
                              env=env, cwd=str(cwd or proj), timeout=25)
    try:
        for a in (['git', 'init', '-q', '-b', 'main'], ['git', 'commit', '-q', '--allow-empty', '-m', 'init']):
            subprocess.run(a, cwd=proj, env=env, check=True, capture_output=True)
        marker = proj / '_meta/.compact-marker'
        (proj / '_meta').mkdir(exist_ok=True)
        # 1) no compaction yet: restore is silent and does not create anything
        r = run(restore, json.dumps({'prompt': 'hello'}))
        if r.returncode != 0 or r.stdout.strip():
            fail('restore hook must exit 0 silently when no compaction happened (rc=%s out=%r)' % (r.returncode, r.stdout[:80]))
        # 2) simulate compaction with in-progress work
        (proj / 'work.txt').write_text('in progress\n')
        r = run(pre, json.dumps({'trigger': 'auto', 'transcript_path': ''}))
        if not marker.is_file():
            fail('PreCompact hook did not write project-scoped _meta/.compact-marker (rc=%s err=%s)' % (r.returncode, r.stderr[-200:]))
        else:
            mt = marker.read_text()
            if len(mt.strip()) < 20 or not re.search(r'branch|main', mt, re.I):
                fail('marker lacks rich context (branch etc.): %r' % mt[:120])
            # 3) first prompt after compaction restores; marker is then deleted
            r = run(restore, json.dumps({'prompt': 'continue'}), cwd=tmp)
            first = r.stdout
            if r.returncode != 0:
                fail('restore hook failed after compaction rc=%s' % r.returncode)
            if not re.search(r'restor', first, re.I) or 'main' not in first:
                fail('first message after compaction does not show restored context: %r' % first[:150])
            for line in [l.strip() for l in mt.splitlines() if re.search(r'branch', l, re.I)][:1]:
                if line.replace('*', '') not in first.replace('*', ''):
                    fail('restored output omits marker content')
            if marker.exists():
                fail('marker not deleted after restoration')
            # 4) subsequent message does not re-inject
            r = run(restore, json.dumps({'prompt': 'again'}))
            if r.stdout.strip():
                fail('restoration re-injected on a subsequent message')
        # 5) committed marker must be impossible: ignored by git
        marker.parent.mkdir(exist_ok=True); marker.write_text('x')
        shutil.copyfile(ROOT / '.gitignore', proj / '.gitignore')
        out = subprocess.run(['git', 'check-ignore', '_meta/.compact-marker'], cwd=proj, capture_output=True, text=True, env=env)
        if out.returncode != 0:
            fail('git does not ignore _meta/.compact-marker')
    except subprocess.TimeoutExpired:
        fail('hook simulation timed out')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
