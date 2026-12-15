#!/usr/bin/env python3
"""Oracle for kernel-claude#277: harden claude.yml and test-autofix.yml (stdlib only, offline)."""
import re, sys
from pathlib import Path

FILES = ['.github/workflows/claude.yml', '.github/workflows/test-autofix.yml']
fails = []


def blocks(lines, indent, start=0, end=None):
    """Return {key: (first_line_idx, last_line_idx_exclusive)} for keys at the given indent."""
    end = len(lines) if end is None else end
    keys = []
    for i in range(start, end):
        l = lines[i]
        m = re.match(r'^( *)([A-Za-z0-9_\-\'"]+):(.*)$', l)
        if m and len(m.group(1)) == indent and not l.lstrip().startswith('#'):
            keys.append((m.group(2).strip('\'"'), i))
    out = {}
    for n, (k, i) in enumerate(keys):
        j = keys[n + 1][1] if n + 1 < len(keys) else end
        out[k] = (i, j)
    return out


for f in FILES:
    p = Path(f)
    if not p.is_file():
        fails.append(f'{f}: missing'); continue
    text = p.read_text()
    lines = text.splitlines()
    top = blocks(lines, 0)
    # 1. workflow-level permissions are empty
    if 'permissions' not in top:
        fails.append(f'{f}: no top-level permissions')
    else:
        i, j = top['permissions']
        first = re.sub(r'\s+#.*$', '', lines[i]).strip()
        body = [l for l in lines[i + 1:j] if l.strip() and not l.strip().startswith('#')]
        if not (re.fullmatch(r'permissions:\s*\{\s*\}', first) and not body):
            fails.append(f'{f}: top-level permissions is not empty ({{}})')
    # 2. concurrency
    if 'concurrency' not in top:
        fails.append(f'{f}: no top-level concurrency')
    else:
        i, j = top['concurrency']
        blk = '\n'.join(lines[i:j])
        g = re.search(r'group:\s*(.+)', blk)
        if not g:
            fails.append(f'{f}: concurrency has no group')
        elif not re.search(r'github\.(event\.(issue|pull_request|workflow_run)|sha|head_ref|ref)', g.group(1)):
            fails.append(f'{f}: concurrency group is not keyed to issue/PR/commit')
        if not re.search(r'cancel-in-progress:\s*(true|false)', blk):
            fails.append(f'{f}: cancel-in-progress not decided explicitly')
        if not re.search(r'#', blk):
            fails.append(f'{f}: cancel-in-progress decision is not documented in a comment')
    # 3. jobs
    if 'jobs' not in top:
        fails.append(f'{f}: no jobs'); continue
    ji, jj = top['jobs']
    jobs = blocks(lines, 2, ji + 1, jj)
    if not jobs:
        fails.append(f'{f}: no jobs parsed')
    for name, (a, b) in jobs.items():
        jb = lines[a:b]
        job_keys = blocks(lines, 4, a + 1, b)
        if 'timeout-minutes' not in job_keys:
            fails.append(f'{f}: job {name} lacks job-level timeout-minutes')
        else:
            t = re.search(r'timeout-minutes:\s*(\d+)', lines[job_keys['timeout-minutes'][0]])
            if not t or int(t.group(1)) <= 0:
                fails.append(f'{f}: job {name} timeout-minutes not a positive integer')
        if 'permissions' not in job_keys:
            fails.append(f'{f}: job {name} declares no job-level permissions')
        else:
            pi, pj = job_keys['permissions']
            pb = '\n'.join(lines[pi:pj])
            if re.search(r'permissions:\s*write-all', pb):
                fails.append(f'{f}: job {name} uses write-all')
        jtext = '\n'.join(jb)
        if 'claude-code-action' in jtext:
            pi, pj = job_keys.get('permissions', (0, 0))
            granted = '\n'.join(lines[pi:pj])
            if not re.search(r'(contents|pull-requests|issues|id-token):', granted):
                fails.append(f'{f}: agent job {name} has no explicit permissions')
    # 4. agent turn cap
    uses = [m.start() for m in re.finditer(r'uses:\s*anthropics/claude-code-action', text)]
    if not uses:
        fails.append(f'{f}: claude action step not found')
    for s in uses:
        nxt = re.search(r'\n\s*- (uses|name|run):', text[s + 10:])
        seg = text[s:s + 10 + (nxt.start() if nxt else len(text))]
        if not re.search(r'(--max-turns[ =]+[\'"]?\d+|max_turns:\s*[\'"]?\d+)', seg):
            fails.append(f'{f}: claude action invocation does not cap turns')

if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
