#!/usr/bin/env python3
"""Independent semantic oracle for oss-contrib#7, without outcome-byte matching."""
import re
from pathlib import Path
from urllib.parse import unquote


def check(root):
    readme = root / 'README.md'
    if not readme.is_file():
        return ['README.md missing']
    text = readme.read_text()
    targets = {'ledger.md'} | {p.name for p in root.glob('*.md')
                                if 'package' in p.name or 'assessment' in p.name}
    links = {unquote(link.split('#')[0]).removeprefix('./')
             for link in re.findall(r'\[[^\]]+\]\(([^)\s]+)(?:\s+"[^"]*")?\)', text)}
    failures = [f'missing record link: {name}' for name in sorted(targets - links)]
    for name in targets:
        if name in links and not (root / name).is_file():
            failures.append(f'linked record missing: {name}')
    return failures


if __name__ == '__main__':
    problems = check(Path.cwd())
    print('PASS: records index links ledger and every package/assessment' if not problems else '\n'.join(problems))
    raise SystemExit(bool(problems))
