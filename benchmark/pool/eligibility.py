#!/usr/bin/env python3.12
"""Audit the full original candidate set and preview a safe redraw, without replacing it."""
import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(root=ROOT):
    rule_path = root / 'benchmark/tasks/eligibility-rule-v1.json'
    rule = json.loads(rule_path.read_text())
    candidates_path = root / 'benchmark/tasks/candidates.json'
    pool_path = root / 'benchmark/tasks/pool.json'
    review_path = root / rule['classification_path']
    for path, key in ((candidates_path, 'original_candidates_sha256'),
                      (pool_path, 'original_pool_sha256'),
                      (review_path, 'classification_sha256')):
        if digest(path) != rule[key]:
            raise ValueError('frozen input changed: ' + str(path.relative_to(root)))
    candidates = json.loads(candidates_path.read_text())['candidates']
    reviews = json.loads(review_path.read_text())['candidates']
    refs = [c['ref'] for c in candidates]
    if len(refs) != len(set(refs)) or len(reviews) != len(refs):
        raise ValueError('duplicate or incomplete candidate coverage')
    by_ref = {r['ref']: r for r in reviews}
    if len(by_ref) != len(refs) or set(by_ref) != set(refs):
        raise ValueError('classification must cover every original candidate exactly once')
    tasks = []
    for index, candidate in enumerate(candidates):
        ref = candidate['ref']
        review = by_ref[ref]
        brief = 'benchmark/tasks/briefs/' + ref.replace('/', '_').replace('#', '-') + '.md'
        if review['brief_sha256'] != candidate['brief_sha256'] or digest(root / brief) != candidate['brief_sha256']:
            raise ValueError('brief hash differs: ' + ref)
        if review['status'] not in {'incompatible', 'recovery-required', 'eligible-evidence'}:
            raise ValueError('unknown eligibility status: ' + ref)
        tasks.append(dict(candidate, brief_file=brief, verifiable_outcome=candidate['outcome_note'],
                          role='prospective', rank=index + 1))
    preflight = load_module('eligibility_preflight', root / 'benchmark/tasks/preflight.py')
    audit = preflight.audit(root=root, tasks=tasks)
    checks = {r['ref']: r for r in audit['tasks']}
    if not set(rule['verified_recoveries']).issubset(refs):
        raise ValueError('reviewed recovery outside original candidate inventory')
    eligible, rows = [], []
    for candidate in candidates:
        ref = candidate['ref']
        evidence = rule['verified_recoveries'].get(ref)
        supported = False
        if evidence:
            path = root / evidence['path']
            if digest(path) != evidence['sha256']:
                raise ValueError('independent replay receipt changed: ' + ref)
            replay = json.loads(path.read_text())
            for relative, expected_hash in evidence['reviewed_files'].items():
                if digest(root / relative) != expected_hash:
                    raise ValueError('reviewed recovery file changed: ' + relative)
            task_id = ref.replace('/', '_').replace('#', '-')
            manifest_path = root / 'benchmark/tasks/manifests' / (task_id + '.json')
            manifest = json.loads(manifest_path.read_text())
            outcome = re.search(r'commit ([0-9a-f]{40})', candidate['outcome_note'])
            supported = (replay.get('ref') == ref and replay.get('passed') is True
                         and replay.get('fixture_source_hashes_verified') is True
                         and any(c.get('correct') is False and c.get('revision') == manifest['start_commit']
                                 for c in replay.get('checks', []))
                         and outcome is not None
                         and any(c.get('correct') is True and c.get('revision') == outcome.group(1)
                                 for c in replay.get('checks', [])))
        qualified = by_ref[ref]['status'] != 'incompatible' and checks[ref]['ready'] and supported
        if qualified:
            eligible.append(candidate)
        rows.append({'ref': ref, 'brief_sha256': candidate['brief_sha256'],
                     'screen_status': by_ref[ref]['status'], 'manifest_preflight': checks[ref]['ready'],
                     'independent_replay_supported': supported, 'qualified': qualified})
    draw = load_module('eligibility_draw', root / 'benchmark/pool/draw.py')
    if draw.SEED != rule['seed'] or draw.POOL != rule['required_pool_size']:
        raise ValueError('draw constants differ from eligibility rule')
    candidate_bytes = (json.dumps({'candidates': eligible}, indent=1) + '\n').encode()
    redraw = draw.build({'candidates': eligible}, hashlib.sha256(candidate_bytes).hexdigest()) if len(eligible) >= draw.POOL else None
    return {'schema': 'fleet-mcp.eligibility-feasibility/v1', 'rule_sha256': digest(rule_path),
            'candidate_count': len(candidates), 'qualified_count': len(eligible),
            'current_rule_candidate_ceiling': sum(r['status'] != 'incompatible' for r in reviews),
            'ceiling_is_conditional_on_supplied_equivalence_evidence': True,
            'required_pool_size': draw.POOL, 'shortfall': max(0, draw.POOL - len(eligible)),
            'status': 'preview-requires-independent-pool-review' if redraw else 'insufficient-qualified-candidates',
            'original_pool_preserved': digest(pool_path) == rule['original_pool_sha256'],
            'redrawn_pool': redraw, 'tasks': rows,
            'authority': 'No pool replacement, agent arm, pilot, freeze, or registration is performed.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    receipt = build()
    text = json.dumps(receipt, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
    else:
        print(text, end='')
    return 0 if receipt['redrawn_pool'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
