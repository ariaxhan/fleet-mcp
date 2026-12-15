#!/usr/bin/env python3
"""Oracle for kernel-claude#15: worktree isolation documented for parallel surgeons (offline doc checks)."""
import re, sys
from pathlib import Path

fails = []
def rd(p):
    f = Path(p)
    if not f.is_file(): fails.append(f'missing {p}'); return ''
    return f.read_text(errors='replace')

orch = rd('skills/orchestration/SKILL.md'); sur = rd('agents/surgeon.md')
lo, ls = orch.lower(), sur.lower()

def near(text, a, b, span=400):
    return any(re.search(b, text[max(0, m.start() - span): m.end() + span]) for m in re.finditer(a, text))

# orchestration skill: isolation pattern for tier 2+
if 'worktree' not in lo: fails.append('orchestration skill does not mention worktrees')
else:
    if not re.search(r'isolation\s*[:=]?\s*[`"\']?\s*[`"\']?worktree|worktree isolation|isolat\w* worktree|worktree\W+isolat', lo):
        fails.append('orchestration skill lacks the worktree isolation pattern (isolation: "worktree" / worktree isolation)')
    if not near(lo, r'worktree', r'tier[\s_-]*(2|two)\b|tier[\s_-]*2\+|tier[\s_-]*3'): fails.append('orchestration worktree guidance is not tied to tier 2+')
    if not near(lo, r'worktree', r'merge'): fails.append('orchestration skill does not describe merging the worktree branch on success')
    if not near(lo, r'worktree', r'fail|error|abandon|cleanup|clean up|delete|remove|discard'): fails.append('orchestration skill does not document the failure mode for worktrees')
    if not near(lo, r'worktree', r'tier[\s_-]*1[^0-9]'): fails.append('orchestration skill does not state tier 1 behavior (backwards compatible without worktrees)')
    elif not near(lo, r'tier[\s_-]*1[^0-9]', r"don't|do not|not use|no worktree|without|skip|unnecessary|optional|not needed|normal|existing|same"):
        fails.append('tier 1 worktree behavior not stated as unchanged / not required')

# surgeon agent: prepare and cleanup phases, failure path
if 'worktree' not in ls: fails.append('surgeon agent does not mention worktrees')
else:
    if not near(ls, r'worktree', r'prepare|setup|set up|create|add'): fails.append('surgeon has no worktree prepare phase')
    if not near(ls, r'worktree', r'cleanup|clean up|clean-up|remove|delete|prune'): fails.append('surgeon has no worktree cleanup phase')
    if not near(ls, r'worktree', r'fail|error|abort|stop'): fails.append('surgeon does not document worktree failure handling')
    if not near(ls, r'worktree', r"tier[\s_-]*1|without|not in a worktree|if running in|when running in|if in a worktree|if not|otherwise|optional|no worktree|if the surgeon is in|in worktree"):
        fails.append('surgeon worktree phases are not conditional (must work without worktrees)')
if fails: print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
