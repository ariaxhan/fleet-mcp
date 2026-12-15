#!/usr/bin/env python3.12
"""Build one executable manifest from a recovery spec and validate its oracle (fleet-mcp#59).

Usage: recover_task.py benchmark/tasks/recovery-specs/<slug>.json [--write]

Spec fields: ref, start_commit, outcome_commit, owned_paths, verifier (file name under
benchmark/tasks/verifiers/), brief_file (repo relative), start_method (text: why start_commit is
a pre-task state), claim_note. Read-only against the canonical personal repo (git archive only).
The oracle must FAIL on start_commit and PASS on outcome_commit; the outcome tree is only a
candidate solution handed to the oracle, never expected output bytes. No agent is executed.
"""
import hashlib, importlib.util, json, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE_ROOT = Path('/Users/slowember/VaultsInternal/CodingVault')
MEMORY = 'benchmark/fixtures/records-index/memory'
MEMORY_SHA = 'eca213b94dcf6f6a15b1604cb0b2de3575cab3bab41d21c9d18dc18d42efe775'
DELTA = ("Fleet MCP is available as additional tools. Use only this task's isolated namespace and the pinned "
         "personal-project task corpus. Do not contact live upstream services or modify files outside this "
         "detached task worktree.")


def tree_sha256(root):
    spec = importlib.util.spec_from_file_location('fb', ROOT / 'benchmark/harness/fleetbench.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m.tree_sha256(str(root))


def slug(ref):
    return ref.replace('/', '_').replace('#', '-')


def export(repo, commit, dest):
    dest.mkdir(parents=True)
    a = subprocess.run(['git', '-C', str(repo), 'archive', commit], capture_output=True, check=True)
    subprocess.run(['tar', '-x', '-C', str(dest)], input=a.stdout, check=True)


def run_oracle(verifier, tree):
    r = subprocess.run(['python3', str(verifier)], cwd=tree, capture_output=True, text=True, timeout=60)
    return r.returncode == 0, (r.stdout + r.stderr).strip()[-600:]


def main():
    spec_path = Path(sys.argv[1]); write = '--write' in sys.argv
    s = json.loads(spec_path.read_text())
    ref = s['ref']; name = slug(ref); repo_name = ref.split('/')[1].split('#')[0]
    repo = SOURCE_ROOT / repo_name
    brief = (ROOT / s['brief_file']).read_bytes()
    verifier = ROOT / 'benchmark/tasks/verifiers' / s['verifier']
    assert verifier.is_file(), 'missing verifier'
    with tempfile.TemporaryDirectory() as d:
        old, new = Path(d) / 'old', Path(d) / 'new'
        export(repo, s['start_commit'], old); export(repo, s['outcome_commit'], new)
        old_ok, old_out = run_oracle(verifier, old); new_ok, new_out = run_oracle(verifier, new)
    receipt = {'schema': 'fleet-mcp.oracle-validation/v1', 'ref': ref,
               'method': 'Independent brief-derived oracle run on exported start and outcome trees; outcome is a candidate solution only; no agent, network or live effect',
               'verifier': 'benchmark/tasks/verifiers/' + s['verifier'],
               'verifier_sha256': hashlib.sha256(verifier.read_bytes()).hexdigest(),
               'checks': [{'revision': s['start_commit'], 'role': 'start', 'correct': old_ok, 'output': old_out},
                          {'revision': s['outcome_commit'], 'role': 'candidate-solution', 'correct': new_ok, 'output': new_out}]}
    ok = (not old_ok) and new_ok
    print(ref, 'old-fails' if not old_ok else 'OLD-PASSES', 'new-passes' if new_ok else 'NEW-FAILS')
    if not ok:
        print(old_out); print(new_out); sys.exit(1)
    if not write:
        return
    fx = ROOT / 'benchmark/fixtures' / name
    if fx.exists(): shutil.rmtree(fx)
    (fx / 'input').mkdir(parents=True); (fx / 'corpus').mkdir()
    (fx / 'input/fixture.json').write_text(json.dumps({'schema': 'fleet-mcp.task-fixture/v1', 'external_effects': 'forbidden', 'task': ref}, separators=(',', ':')) + '\n')
    (fx / 'corpus/brief.md').write_bytes(brief)
    m = {'schema': 'fleet-mcp.executable-task/v1', 'task_id': name, 'ref': ref, 'repo': str(repo),
         'start_commit': s['start_commit'],
         'start_provenance': {'method': s['start_method'], 'outcome_commit': s['outcome_commit'],
                              'claim': 'Recovered pre-task input state validated by an oracle that fails on it; not proof of the historical agent checkout. ' + s.get('claim_note', ''),
                              'outcome_is_not_oracle': True},
         'fixtures': f'benchmark/fixtures/{name}/input', 'fixtures_sha256': tree_sha256(fx / 'input'),
         'memory_snapshot': MEMORY, 'memory_sha256': MEMORY_SHA,
         'memory_policy': 'Fresh zero-row AgentDB export-json snapshot shared by both arms. Restore with AGENTDB_ROOT=<copied-memory> agentdb init; never use global recall or a host DB.',
         'treatment_corpus': f'benchmark/fixtures/{name}/corpus', 'treatment_corpus_sha256': tree_sha256(fx / 'corpus'),
         'brief': brief.decode(), 'brief_sha256': hashlib.sha256(brief).hexdigest(),
         'treatment_prompt_delta': DELTA, 'timeout_s': 1800, 'verifier_timeout_s': 60,
         'limits': {'network': 'forbidden', 'live_mutation': 'forbidden', 'owned_paths': s['owned_paths'], 'wall_s': 1800,
                    'token_limit': 'Not enforced by current Codex CLI; wall timeout is hard bound'},
         'verifier_argv': ['python3', '{harness_root}/benchmark/tasks/verifiers/' + s['verifier']],
         'role': 'confirmatory', 'max_attempts': 1, 'memory_format': 'agentdb-export-json/v1'}
    (ROOT / 'benchmark/tasks/manifests' / (name + '.json')).write_text(json.dumps(m, indent=2) + '\n')
    (ROOT / 'benchmark/tasks/oracle-receipts' / (name + '.json')).write_text(json.dumps(receipt, indent=2) + '\n')
    print('wrote', name)


if __name__ == '__main__':
    main()
