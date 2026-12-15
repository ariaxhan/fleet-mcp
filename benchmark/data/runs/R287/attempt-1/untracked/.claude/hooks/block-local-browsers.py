"""Classify shell command positions, never quoted prose. No commands are executed."""
import json
import os
import re
import shlex
import sys

BROWSERS = {'playwright', 'chrome-headless-shell', 'chromium', 'chromium-browser',
            'chrome', 'google-chrome', 'Google Chrome', 'webkit', 'MiniBrowser', 'firefox'}


def blocked(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|()<>\n')
    lexer.whitespace = ' \t\r'
    lexer.whitespace_split = True
    lexer.commenters = '#'
    segments = [[]]
    for token in lexer:
        if token and all(c in ';&|()<>\n' for c in token):
            segments.append([])
        else:
            segments[-1].append(token)
    for words in segments:
        while words and (re.match(r'^\w+=', words[0]) or words[0] in {'env', 'command', 'exec', 'sudo'}):
            words = words[1:]
        if not words:
            continue
        exe = os.path.basename(words[0])
        args = words[1:]
        if exe in {'bash', 'sh', 'zsh'} and '-c' in args:
            i = args.index('-c')
            if i + 1 < len(args) and blocked(args[i + 1]):
                return True
        npx_target = ''
        if exe == 'npx':
            while args and args[0].startswith('-'):
                option = args.pop(0)
                if option in {'-p', '--package', '-c', '--call'} and args:
                    value = args.pop(0)
                    if option in {'-c', '--call'} and blocked(value):
                        return True
            if not args:
                continue
            npx_target = args[0]
            exe, args = os.path.basename(args[0]), args[1:]
        if exe.lower() in {name.lower() for name in BROWSERS}:
            return True
        if exe in {'node', 'nodejs'} or npx_target:
            if any(a in {'-e', '--eval', '-p', '--print', '-c', '--check'} for a in args):
                continue
            while args and args[0].startswith('-'):
                option = args.pop(0)
                if option in {'-r', '--require', '--import', '--loader'} and args:
                    args.pop(0)
            target = (args[0] if args else '') if exe in {'node', 'nodejs'} else npx_target
            if re.search(r'(^|/)tests/e2e/', target):
                return True
    return False


if __name__ == '__main__':
    command = json.load(sys.stdin).get('tool_input', {}).get('command', '')
    if blocked(command):
        print('BLOCKED: Paper Rooms browser automation runs in GitHub CI only.', file=sys.stderr)
        sys.exit(2)
