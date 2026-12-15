#!/usr/bin/env python3
"""Oracle for kernel-claude#19: capture-error.sh must read the failure from stdin JSON (stdlib, offline).
Runs the real hook against a throwaway AgentDB and checks that the errors table gets a row."""
import json, os, shutil, sqlite3, subprocess, sys, tempfile
from pathlib import Path

root = Path.cwd()
hook = root / 'hooks/scripts/capture-error.sh'
agentdb = root / 'orchestration/agentdb/agentdb'
fails = []
for p in (hook, agentdb):
    if not p.is_file():
        print('FAIL: missing ' + str(p.relative_to(root))); sys.exit(1)
for tool in ('jq', 'sqlite3', 'bash'):
    if not shutil.which(tool):
        print('SKIP-FAIL: host lacks ' + tool); sys.exit(1)

# agentdb init uses sqlite '.read <path>', which breaks on paths containing spaces, so stage the
# throwaway project and a copy of the agentdb CLI under a space-free directory.
with tempfile.TemporaryDirectory(dir='/tmp' if os.path.isdir('/tmp') else None) as d:
    shutil.copytree(agentdb.parent, Path(d) / 'agentdb-cli')
    init_cli = Path(d) / 'agentdb-cli/agentdb'
    proj = Path(d) / 'vaults'
    (proj / '_meta/agentdb').mkdir(parents=True)
    base = {k: v for k, v in os.environ.items() if k != 'CLAUDE_TOOL_USE_RESULT'}
    base.update(KERNEL_VAULTS=str(proj), HOME=d, CLAUDE_PROJECT_DIR=str(proj))
    r = r_init = subprocess.run(['bash', str(init_cli), 'init'], cwd=proj, env=base, capture_output=True, text=True, timeout=30)
    db = proj / '_meta/agentdb/agent.db'
    if not db.is_file():
        print('FAIL: could not initialise throwaway agentdb: ' + (r.stdout + r.stderr)[-300:]); sys.exit(1)

    def rows():
        c = sqlite3.connect(db)
        try:
            return c.execute('SELECT tool, error, file FROM errors').fetchall()
        except sqlite3.OperationalError:
            print('init output: ' + (r_init.stdout + r_init.stderr)[-800:]); raise
        finally:
            c.close()

    marker = 'ORACLE-MARKER-4471'
    # Claude Code PostToolUseFailure style payload (also carries the short-form keys so any
    # reasonable field mapping of the stdin JSON is accepted).
    payload = {'hook_event_name': 'PostToolUseFailure', 'tool_name': 'Edit', 'tool': 'Edit',
               'tool_input': {'file_path': '/tmp/oracle-target.txt'},
               'tool_output': {'error': marker}, 'error': marker}
    before = len(rows())
    r = subprocess.run(['bash', str(hook)], cwd=proj, env=base, input=json.dumps(payload),
                       capture_output=True, text=True, timeout=30)
    after = rows()
    if len(after) != before + 1:
        fails.append(f'stdin failure payload produced {len(after) - before} new errors rows, expected 1 '
                     f'(hook rc={r.returncode}, stderr={r.stderr[-200:]!r})')
    else:
        tool, err, _ = after[-1]
        if tool != 'Edit':
            fails.append(f'recorded tool is {tool!r}, expected the stdin tool name Edit')
        if marker not in (err or '') and (err or '') in ('', 'unknown', 'unknown error'):
            fails.append('recorded error text does not come from stdin payload: ' + repr(err))
    # a hook that only reads the old env var must not be what produces rows
    env2 = dict(base, CLAUDE_TOOL_USE_RESULT=json.dumps({'tool': 'EnvOnly', 'error': 'env-only'}))
    n = len(rows())
    subprocess.run(['bash', str(hook)], cwd=proj, env=env2, input=json.dumps(payload), capture_output=True,
                   text=True, timeout=30)
    last = rows()[-1] if len(rows()) > n else None
    if last and last[0] == 'EnvOnly':
        fails.append('hook still reads CLAUDE_TOOL_USE_RESULT env var instead of stdin')

if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
