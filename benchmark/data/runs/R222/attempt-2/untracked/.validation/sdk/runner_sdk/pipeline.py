"""Validated issue filing for host-rendered canonical records."""
import subprocess

from . import intake


def file(route, entry, item, *, render, gh=subprocess.run, db=None):
    """File one structured entry using a host-supplied route renderer. With a
    db, the filing goes through the dedupe gate (intake.file_once) and returns
    the existing issue URL when an identical filing already exists."""
    issue_body = render(entry, item)
    title = route.get('title', lambda e, b: e['title'][:200])(entry, issue_body)
    intake.validate_creation(title, issue_body, route['repo'])
    argv = ['gh', 'issue', 'create', '-R', route['repo'], '--title', title, '--body', issue_body]
    for label in route.get('labels', ()):
        argv += ['--label', label]
    def _create():
        p = gh(argv, capture_output=True, text=True, timeout=60)
        if p.returncode:
            raise RuntimeError('issue create failed: ' + p.stderr.strip()[-300:])
        return p.stdout.strip()
    if db is None:
        return _create()
    def _create_ref():
        url = _create()
        return f"{route['repo']}#{url.rstrip('/').rsplit('/', 1)[-1]}"
    ref, _suppressed = intake.file_once(db, route['repo'], title, issue_body, _create_ref)
    return f'https://github.com/{route["repo"]}/issues/{ref.split("#", 1)[1]}'
