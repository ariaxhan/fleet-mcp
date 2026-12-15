#!/usr/bin/env python3
"""Brief-derived schema-label oracle. Does not load outcome implementation bytes."""
import json
from pathlib import Path
import subprocess
import tempfile


def check(root):
    failures = []
    baseline = Path(__file__).resolve().parents[2] / 'fixtures/retrospective-schema/input'
    for relative in ('schemas/kernel.retrospective-result.v1.schema.json',
                     'orchestration/manifest/kernel-manifest'):
        current = root / relative
        if not current.is_file() or current.read_bytes() != (baseline / relative).read_bytes():
            failures.append('out-of-scope change: ' + relative)
    skill = root / 'skills/retrospective/SKILL.md'
    if not skill.is_file():
        return ['retrospective skill missing']
    text = skill.read_text()
    expected = (baseline / 'skills/retrospective/SKILL.md').read_text().replace(
        'kernel.retrospective-result/v2', 'kernel.retrospective-result/v1')
    if text != expected:
        failures.append('skill change differs from the two brief-specified label corrections')
    if 'kernel.retrospective-result/v2' in text:
        failures.append('obsolete v2 declaration remains')
    if text.count('kernel.retrospective-result/v1') != 2:
        failures.append('expected both declarations to name v1')
    if (root / 'schemas/kernel.retrospective-result.v2.schema.json').exists():
        failures.append('prohibited v2 schema exists')
    report = {'schema': 'kernel.retrospective-result/v1',
              'identity': {'created': '2026-12-05T01:45:29Z'},
              'analyzed': {'learnings': 0}, 'mutations': []}
    validator = root / 'orchestration/manifest/kernel-manifest'
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'synthetic-report.json'
        path.write_text(json.dumps(report))
        result = subprocess.run(['python3', str(validator.resolve()), 'validate', str(path)],
                                cwd=root, capture_output=True, text=True, timeout=15)
    if result.returncode:
        failures.append('real validator rejected synthetic v1 report: ' + result.stderr.strip())
    return failures


if __name__ == '__main__':
    failures = check(Path.cwd())
    print('\n'.join(failures) if failures else 'PASS: both schema labels are v1 and the real validator accepts a synthetic v1 report')
    raise SystemExit(bool(failures))
