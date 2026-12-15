"""Resumable process-parallel primary planning, never launches benchmark arms."""
import argparse
from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
import hashlib
import json
import pathlib
import time

import power


def _cell(pilot, n, trials, resamples, seed, planning_sd, planning_sd_source):
    return power.primary(pilot, [n], trials, resamples, seed, planning_sd, planning_sd_source)


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def run(pilot, checkpoint_dir, ns=range(30, 101), trials=1000, resamples=10000,
        seed=power.SEED, planning_sd=None, planning_sd_source=None, workers=12,
        progress=print):
    """Return exact serial semantic result plus separate execution metadata.

    Each N job retains all original trials and all three independent shape RNGs.
    Checkpoints are atomic, checksummed and keyed by every input and implementation.
    A changed worker count may resume identical cells without changing the result.
    """
    def emit(message):
        if progress is print:
            progress(message, flush=True)
        else:
            progress(message)

    ns = list(ns)
    if not ns or ns != sorted(set(ns)) or min(ns) < 2 or workers < 1:
        raise ValueError('N values must be unique increasing integers >=2; workers positive')
    inputs = dict(pilot=pilot, ns=ns, trials=trials, resamples=resamples, seed=seed,
                  planning_sd=planning_sd, planning_sd_source=planning_sd_source,
                  implementation={name: hashlib.sha256(pathlib.Path(__file__).with_name(name).read_bytes()).hexdigest()
                                  for name in ('power.py', 'stats.py', 'parallel_power.py')})
    key = _digest(inputs)
    directory = pathlib.Path(checkpoint_dir) / key
    directory.mkdir(parents=True, exist_ok=True)
    completed = {}
    reused = []
    for n in ns:
        path = directory / f'n-{n}.json'
        if path.exists():
            record = json.loads(path.read_text())
            if (record.get('input_key') != key or record.get('n') != n
                    or record.get('sha256') != _digest(record.get('result'))):
                raise ValueError(f'invalid checkpoint: {path}')
            completed[n] = record['result']
            reused.append(n)
    emit(f'parallel power input={key} reused={len(reused)}/{len(ns)}')
    started = time.monotonic()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending = {pool.submit(_cell, pilot, n, trials, resamples, seed,
                               planning_sd, planning_sd_source): n for n in ns if n not in completed}
        while pending:
            done, _ = wait(pending, timeout=55, return_when=FIRST_COMPLETED)
            if not done:
                message = f'parallel power heartbeat completed={len(completed)}/{len(ns)} elapsed_s={int(time.monotonic()-started)}'
                emit(message)
            for future in done:
                n = pending.pop(future)
                result = future.result()
                record = dict(input_key=key, n=n, result=result, sha256=_digest(result))
                path = directory / f'n-{n}.json'
                temporary = path.with_suffix('.tmp')
                temporary.write_text(json.dumps(record, sort_keys=True, allow_nan=False)+'\n')
                temporary.replace(path)
                completed[n] = result
                message = f'parallel power completed n={n} cells={len(completed)}/{len(ns)}'
                emit(message)
    sample = completed[ns[0]]
    rows = [row for shape in ('normal', 'student_t5', 'centered_exponential')
            for n in ns for row in completed[n]['rows'] if row['shape'] == shape]
    result = power.primary_result(pilot, ns, trials, resamples, seed, sample['pilot_sd'],
                                  sample['planning_sd'], sample['planning_sd_source'],
                                  sample['sd_upper95'], rows)
    return result, dict(input_key=key, workers=workers, reused_n=reused,
                        checkpoint_dir=str(directory), elapsed_s=time.monotonic()-started)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pilot', required=True)
    parser.add_argument('--checkpoint-dir', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--workers', type=int, default=12)
    parser.add_argument('--ns', default=','.join(map(str, range(30, 101))))
    parser.add_argument('--trials', type=int, default=1000)
    parser.add_argument('--resamples', type=int, default=10000)
    parser.add_argument('--seed', type=int, default=power.SEED)
    parser.add_argument('--planning-sd', type=float)
    parser.add_argument('--planning-sd-source')
    args = parser.parse_args()
    pilot = json.loads(pathlib.Path(args.pilot).read_text())
    result, metadata = run(pilot, args.checkpoint_dir, [int(n) for n in args.ns.split(',')],
                           args.trials, args.resamples, args.seed, args.planning_sd,
                           args.planning_sd_source, args.workers)
    output = pathlib.Path(args.output)
    temporary = output.with_suffix(output.suffix+'.tmp')
    temporary.write_text(json.dumps(dict(result=result, execution=metadata), indent=2, sort_keys=True)+'\n')
    temporary.replace(output)


if __name__ == '__main__':
    main()
