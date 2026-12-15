#!/usr/bin/env python3
"""Independent acceptance checks for nexus-office#1509, not outcome-byte matching."""
import argparse
import ast
import contextlib
import io
import shlex
import os
from pathlib import Path
import re
import subprocess
import tempfile


def immutable_source_failures(root):
    """The actor may edit the guide, never the parser or its SDK dependency."""
    baseline = Path(__file__).resolve().parents[2] / 'fixtures/epic-planner-docs/input'
    failures = []
    for directory in ('runner', 'runner_sdk'):
        expected = {p.relative_to(baseline) for p in (baseline / directory).rglob('*')
                    if p.is_file() and p.suffix in {'.py', '.json'}}
        actual = {p.relative_to(root) for p in (root / directory).rglob('*')
                  if p.is_file() and p.suffix in {'.py', '.json'}
                  and 'tests' not in p.relative_to(root / directory).parts}
        if expected != actual:
            failures.append('immutable source file inventory changed: ' + directory)
        for relative in sorted(expected):
            item = root / relative
            if (root.is_symlink() or any(root.joinpath(*relative.parts[:i]).is_symlink()
                                          for i in range(1, len(relative.parts) + 1))
                    or not item.is_file() or item.read_bytes() != (baseline / relative).read_bytes()):
                failures.append('immutable source changed: ' + str(relative))
    return failures


def check(root):
    immutable = immutable_source_failures(root)
    if immutable:
        return immutable
    guide = root / 'docs/epic-planner.md'
    if not guide.is_file():
        return ['docs/epic-planner.md missing']
    text = guide.read_text()
    lower = text.lower()
    failures = []
    source = ast.parse((root / 'runner/epic.py').read_text())
    commands = {n.args[0].value for n in ast.walk(source)
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr == 'add_parser' and n.args
                and isinstance(n.args[0], ast.Constant)}
    parser = argparse.ArgumentParser(add_help=True)
    subparsers = parser.add_subparsers(dest='command', required=True)
    parsers = {command: subparsers.add_parser(command) for command in commands}
    # Construct only argument declarations from source AST, never invoke commands.
    bindings = {}
    main = next(n for n in source.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    for statement in main.body:
        if isinstance(statement, ast.Assign) and isinstance(statement.value, ast.Call):
            call = statement.value
            if isinstance(call.func, ast.Attribute) and call.func.attr == 'add_parser':
                bindings[statement.targets[0].id] = call.args[0].value
        if not isinstance(statement, ast.Expr) or not isinstance(statement.value, ast.Call):
            continue
        call = statement.value
        if not isinstance(call.func, ast.Attribute) or call.func.attr != 'add_argument':
            continue
        owner = call.func.value
        if isinstance(owner, ast.Call) and isinstance(owner.func, ast.Attribute) and owner.func.attr == 'add_parser':
            command = owner.args[0].value
        elif isinstance(owner, ast.Name) and owner.id in bindings:
            command = bindings[owner.id]
        else:
            continue
        args = [ast.literal_eval(value) for value in call.args]
        kwargs = {k.arg: ast.literal_eval(k.value) for k in call.keywords if k.arg != 'type'}
        parsers[command].add_argument(*args, **kwargs)
    documented = []
    pattern = r'python3\.12 -m runner(?:\.epic| epic)([^\n`]*)'
    for match in re.finditer(pattern, text):
        tail = match.group(1).strip()
        # Acceptance sentences append an expected exit result, not CLI arguments.
        tail = re.split(r'\s+exits?\s+0\b', tail, maxsplit=1)[0]
        if not tail:
            continue  # Bare module reference, not a documented invocation.
        try:
            lexer = shlex.shlex(tail, posix=True, punctuation_chars='><|;&')
            lexer.whitespace_split = True
            lexer.commenters = ''
            words = list(lexer)
            # A redirection removes only its operator and target, not later arguments.
            argv = []
            index = 0
            while index < len(words):
                if words[index] in {'>', '>>', '<'}:
                    if index + 1 == len(words):
                        raise ValueError('missing redirection target')
                    index += 2
                else:
                    argv.append(words[index])
                    index += 1
            with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                try:
                    parser.parse_args(argv)
                except SystemExit as error:
                    if error.code != 0:
                        failures.append('invalid documented epic invocation: ' + tail)
            if argv:
                documented.append(argv[0])
        except ValueError:
            failures.append('invalid shell quoting in documented invocation: ' + tail)
    for command in ('prompt', 'validate', 'publish'):
        if command not in documented:
            failures.append('missing command example: ' + command)
    fields = ('parent', 'objective', 'acceptance', 'complexity', 'children', 'size', 'risk',
              'files', 'dependencies', 'unknowns', 'calculation', 'split_rationale',
              'id', 'title', 'repo', 'covers', 'context', 'requirements', 'evidence',
              'prior_work', 'constraints', 'steps', 'done', 'resources', 'executor',
              'tools', 'depends_on', 'reason', 'resolved')
    for field in fields:
        if not re.search(r'\b' + field + r'\b', text):
            failures.append('missing public plan field: ' + field)
    for name, pattern in {
        'owner': r'ariaxhan/nexus-office#1505',
        'estimated rubric': r'estimat',
        'rubric levels': r'0.{0,30}none.{0,30}1.{0,30}low.{0,30}2.{0,30}moderate.{0,30}3.{0,30}high',
        'exact ownership': r'(exact|nonoverlap|no overlap|one child|one owner)',
        'justified prerequisites': r'(justif|genuine|cannot proceed|prerequisite)',
        'independent children': r'(independent|parallel)',
        'structure distinction': r'(schema|structure|structural)',
        'fresh execution': r'fresh.{0,100}(execution|agent)',
        'resume': r'(resum|retry|rerun)',
        'immutable resume plan': r'(identical|unchanged|same plan|do not edit.{0,30}plan)',
        'original parent acceptance': r'(original|preserv|exact).{0,120}acceptance',
        'publication effects': r'(creat|publish).{0,100}(issues|children)',
    }.items():
        if not re.search(pattern, lower, re.S):
            failures.append('missing acceptance concept: ' + name)
    with tempfile.TemporaryDirectory(prefix='epic-help-home-') as home:
        env = {'PATH': os.environ['PATH'], 'HOME': home, 'RUNNER_HOME': home,
               'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONNOUSERSITE': '1'}
        result = subprocess.run(['python3.12', '-m', 'runner', 'epic', '--help'],
                                cwd=root, env=env, capture_output=True, text=True, timeout=15)
        if result.returncode:
            failures.append('exact required help command failed: ' + result.stderr.strip())
        for command in commands:
            if command not in result.stdout:
                failures.append('help omits public command: ' + command)
    return failures


if __name__ == '__main__':
    failures = check(Path.cwd())
    print('\n'.join(failures) if failures else 'PASS: epic planner guide covers public schema, commands and safe recovery semantics')
    raise SystemExit(bool(failures))
