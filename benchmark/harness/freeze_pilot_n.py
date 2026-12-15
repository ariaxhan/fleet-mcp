"""Validate completed pilot planning and write a numeric preconfirmatory N receipt.

This command never launches benchmark arms or power simulations, tags, or publishes.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
from statistics import stdev

import power


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(path):
    return json.loads(Path(path).read_text())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def close(actual, expected):
    return isinstance(actual, (int, float)) and math.isfinite(actual) and math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-12)


def build_receipt(power_path, variance_path, token_path, planning_path, plan_path,
                  runs_dir, protocol_paths, stat_paths, recorded_at=None, repo_root=None):
    """Validate registered production output using actual observations and plan IDs."""
    output = load(power_path)
    result = output['result']
    repo_root = Path(repo_root).resolve() if repo_root else Path(__file__).resolve().parents[2]
    protocol_names = ('preregistration.md', 'preregistration.json', 'amendment-v2.md', 'amendment-v2.json')
    expected_protocols = {repo_root/'benchmark'/name for name in protocol_names}
    expected_stats = {repo_root/'benchmark/harness'/name for name in ('power.py','stats.py','parallel_power.py')}
    require({Path(p).resolve() for p in protocol_paths} == expected_protocols, 'canonical protocol identities required')
    require({Path(p).resolve() for p in stat_paths} == expected_stats, 'canonical statistical identities required')
    variance, tokens, planning, plan = map(load, (variance_path, token_path, planning_path, plan_path))
    provenance = variance.get('inputs_sha256', {})
    require(bool(provenance), 'variance source hashes required')
    resolved_sources = {}
    for identity, digest in provenance.items():
        base = repo_root if identity.startswith('repo:') else Path(runs_dir).parent.resolve()
        relative = identity.removeprefix('repo:')
        source = (base/relative).resolve()
        require(source.is_relative_to(base), 'source identity escapes its root')
        require(source.is_file() and sha(source) == digest, f'variance source hash mismatch: {identity}')
        resolved_sources[source] = digest
    required_sources = expected_protocols | (expected_stats-{repo_root/'benchmark/harness/parallel_power.py'}) | {Path(plan_path).resolve()}
    require(required_sources <= resolved_sources.keys(), 'required protocol, plan or code provenance absent')
    require(variance.get('valid_for_planning') is True and not variance.get('errors'), 'invalid pilot variance')
    metric = variance['metrics']['tokens']
    all_pairs, excluded = metric['all_pairs'], metric['excluding_R203']
    values = [p['value'] for p in all_pairs['pairs']]
    subset = [p for p in all_pairs['pairs'] if 'R203' not in (p['with_run'], p['without_run'])]
    require(tokens == values and len(tokens) == 10 and all(math.isfinite(x) for x in tokens), 'ten actual token pairs required')
    require(excluded['pairs'] == subset and len(subset) == 9 and all_pairs['n'] == 10 and excluded['n'] == 9, 'R203 sensitivity subset mismatch')
    observed = stdev(tokens)
    excluded_sd = stdev(p['value'] for p in subset)
    require(close(all_pairs['sd'], observed) and close(excluded['sd'], excluded_sd), 'variance SD mismatch')
    selected_sd = max(observed, excluded_sd)
    require(math.isfinite(selected_sd) and selected_sd > 0, 'positive finite planning SD required')
    upper = selected_sd * math.sqrt(9 / power.chi2_ppf(.05, 9))
    require(planning['planning_df'] == 9 and close(planning['planning_sd'], selected_sd)
            and close(planning['sd_upper95'], upper), 'planning input must use maximum raw SD with df9')
    require(planning['pilot_input_sha256'] == sha(token_path) and planning['variance_sha256'] == sha(variance_path), 'planning input hash mismatch')
    require(result.get('validation_only') is False and result['seed'] == 20261123
            and result['pilot_n'] == 10 and result['resamples'] == 10000,
            'production planning parameters required')
    require(result['simulation_parameters'] == dict(ns=list(range(30, 101)), trials=1000, resamples=10000, pilot_n=10), 'registered simulation grid required')
    require(close(result['pilot_sd'], observed) and close(result['planning_sd'], selected_sd)
            and close(result['sd_upper95'], upper)
            and result['planning_sd_source'] == planning['planning_sd_source']
            and bool(planning['planning_sd_source'].strip()), 'power SD inputs mismatch')
    implementation = {path.name:sha(path) for path in expected_stats}
    key_inputs = dict(pilot=tokens, ns=list(range(30,101)), trials=1000, resamples=10000, seed=20261123,
                      planning_sd=selected_sd, planning_sd_source=planning['planning_sd_source'],
                      implementation=implementation)
    input_key = hashlib.sha256(json.dumps(key_inputs,sort_keys=True,allow_nan=False).encode()).hexdigest()
    require(output.get('execution',{}).get('input_key') == input_key, 'production power implementation/input key mismatch')
    rows = result['rows']
    expected = {(shape, n) for shape in ('normal', 'student_t5', 'centered_exponential') for n in range(30, 101)}
    require(len(rows) == 213 and {(r['shape'], r['n']) for r in rows} == expected, '213 unique shape/N cells required')
    rates = ('bca_improvement', 't_improvement', 'point_target', 'bca_joint', 't_joint', 'bca_degenerate')
    for row in rows:
        require(row['trials'] == 1000 and close(row['mc_se_max'], .5/math.sqrt(1000)), 'invalid cell trial count or Monte Carlo SE')
        for name in rates:
            value = row[name]
            require(isinstance(value, (int, float)) and math.isfinite(value) and 0 <= value <= 1
                    and close(value*1000, round(value*1000)), 'invalid cell event rate')
        require(row['bca_joint'] <= min(row['bca_improvement'],row['point_target'])
                and row['t_joint'] <= min(row['t_improvement'],row['point_target']), 'joint rate exceeds marginal rate')
    passing = [r['n'] for r in rows if r['shape'] == 'normal' and r['bca_improvement'] >= .8]
    required = min(passing) if passing else None
    selected = min(50, max(30, required)) if required is not None else 50
    claim = 'UNPROVEN' if required is None or required > 50 else 'power-planned-only'
    require(result['required_n'] == required and result['selected_n'] == selected
            and result['required_n_exceeds_search'] == (None if required else 100)
            and result['target_claim'] == claim, 'registered N selection fields inconsistent')
    pilot_ids = {r['run_id'] for task in plan['tasks'] if task['cohort'] == 'pilot' for r in task['runs']}
    require(len(pilot_ids) == 20, 'plan must identify twenty pilot runs')
    pair_ids = {p[k] for p in all_pairs['pairs'] for k in ('with_run','without_run')}
    require(pair_ids == pilot_ids, 'variance pairs differ from plan pilot IDs')
    record_hashes = {}
    excluded_record_hashes = {}
    captured_ids = set()
    for path in sorted(Path(runs_dir).rglob('record.json')):
        record = load(path)
        run_id = path.relative_to(Path(runs_dir)).parts[0]
        require(run_id in pilot_ids and record.get('run_id') == run_id,
                f'nonpilot or mismatched raw record prevents freeze: {path}')
        if record.get('terminal_stage') == 'prelaunch' or record.get('selftest'):
            excluded_record_hashes[str(path)] = sha(path)
            continue
        require(run_id not in captured_ids, f'multiple postlaunch records for pilot ID: {run_id}')
        require(path.resolve() in resolved_sources, 'postlaunch raw record provenance absent')
        require(path.with_name('events.jsonl').resolve() in resolved_sources, 'raw events provenance absent')
        captured_ids.add(run_id)
        record_hashes[str(path)] = sha(path)
    proven_ids = {path.relative_to(Path(runs_dir).resolve()).parts[0] for path in resolved_sources
                  if path.name == 'record.json' and path.is_relative_to(Path(runs_dir).resolve())}
    require(proven_ids == pilot_ids, 'every pilot run needs analyzed raw record provenance')
    require(captured_ids == pilot_ids, 'every pilot run needs an actual raw record')
    paths = [power_path, variance_path, token_path, planning_path, plan_path, *protocol_paths, *stat_paths]
    recorded_at = recorded_at or datetime.now(timezone.utc).isoformat()
    require(datetime.fromisoformat(recorded_at).utcoffset() is not None, 'receipt date must include timezone')
    return dict(schema='fleet-mcp.pilot-confirmatory-n-freeze/v1', recorded_at=recorded_at,
                cohort='pilot', pooling='Pilot only, never pooled with confirmatory',
                selected_n=selected, required_n=required, required_n_exceeds_search=None if required else 100,
                target_claim=claim, target_power=.8, two_sided_alpha=.05,
                observed_all_pair_sd=observed, excluding_R203_sd=excluded_sd,
                planning_sd=selected_sd, planning_df=9, sd_upper95=upper,
                confirmatory_outcomes_observed=False,
                pilot_run_ids=sorted(pilot_ids), raw_record_sha256=record_hashes,
                excluded_record_sha256=excluded_record_hashes,
                inputs_sha256={str(path):sha(path) for path in paths},
                verification='Producer receipt, independent verification required before publication')


def write_receipt(path, receipt):
    """Identical retries are allowed; an existing different receipt is immutable."""
    path = Path(path)
    content = json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False)+'\n'
    if path.exists():
        require(path.read_text() == content, 'existing registration receipt differs; refusing overwrite')
        return
    with path.open('x') as stream:
        stream.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('power','variance','token','planning','plan','runs-dir','output'):
        parser.add_argument('--'+name, required=True)
    parser.add_argument('--protocol', action='append', required=True)
    parser.add_argument('--stat', action='append', required=True)
    parser.add_argument('--recorded-at')
    parser.add_argument('--repo-root')
    args = parser.parse_args()
    receipt = build_receipt(args.power,args.variance,args.token,args.planning,args.plan,args.runs_dir,
                            args.protocol,args.stat,args.recorded_at,args.repo_root)
    write_receipt(args.output,receipt)
    print(json.dumps(dict(selected_n=receipt['selected_n'],target_claim=receipt['target_claim'],receipt=args.output)))


if __name__ == '__main__':
    main()
