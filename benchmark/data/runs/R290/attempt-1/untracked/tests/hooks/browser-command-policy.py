"""Recognize browser launch commands; quoted documentation is ordinary argv data."""
import json
import os
import re
import shlex
import sys

BROWSERS = {'playwright', 'chrome-headless-shell', 'chromium', 'chromium-browser',
            'chrome', 'google-chrome', 'Google Chrome', 'firefox', 'webkit', 'MiniBrowser'}


def blocked(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|()<>\n')
    lexer.whitespace = ' \t\r'
    lexer.whitespace_split = True
    parts = [[]]
    for token in lexer:
        if token and all(c in ';&|()<>\n' for c in token):
            parts.append([])
        else:
            parts[-1].append(token)
    for argv in parts:
        while argv and (re.match(r'^\w+=', argv[0]) or argv[0] in {'env', 'command', 'exec', 'nohup'}):
            argv.pop(0)
        if not argv:
            continue
        exe = os.path.basename(argv[0])
        args = argv[1:]
        if exe in BROWSERS:
            return True
        if exe in {'sh', 'bash', 'zsh'} and '-c' in args:
            index = args.index('-c') + 1
            if index < len(args) and blocked(args[index]):
                return True
        if exe in {'node', 'nodejs', 'npx'}:
            if any(re.search(r'(?:^|/)tests/e2e/[^\s]+\.(?:mjs|cjs|js|ts)$', arg) for arg in args):
                return True
            if exe == 'npx' and any(os.path.basename(arg) in BROWSERS for arg in args if not arg.startswith('-')):
                return True
    return False


if __name__ == '__main__':
    try:
        command = json.load(sys.stdin).get('tool_input', {}).get('command', '')
        denied = blocked(command)
    except (ValueError, TypeError):
        print('BLOCKED: cannot parse browser-policy hook input.', file=sys.stderr)
        sys.exit(2)
    if denied:
        print('BLOCKED: Paper Rooms browser automation runs in GitHub CI only.', file=sys.stderr)
        sys.exit(2)
