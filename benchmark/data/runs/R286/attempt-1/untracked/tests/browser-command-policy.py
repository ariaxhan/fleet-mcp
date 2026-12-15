"""Classify shell execution words, never quoted prose. No commands are executed."""
import json
import os
import re
import shlex
import sys

BROWSERS = {'playwright', 'chromium', 'chromium-browser', 'chrome',
            'google-chrome', 'google-chrome-stable', 'chrome-headless-shell',
            'webkit', 'firefox', 'MiniBrowser', 'Google Chrome'}
ASSIGNMENT = re.compile(r'^[A-Za-z_][A-Za-z_0-9]*=')
E2E = re.compile(r'(?:^|/)tests/e2e/.+\.(?:mjs|cjs|js|ts)$')


def blocked_command(words):
    while words and (ASSIGNMENT.match(words[0]) or words[0] in {'env', 'command', 'exec', 'sudo'}):
        words = words[1:]
    if not words:
        return False
    executable = os.path.basename(words[0])
    args = words[1:]
    if executable in BROWSERS:
        return True
    if executable in {'bash', 'sh', 'zsh'} and '-c' in args:
        index = args.index('-c') + 1
        return index < len(args) and blocked(args[index])
    if executable not in {'node', 'nodejs', 'npx'}:
        return False
    # Eval/print text is not a script path. Stop at the first executable operand;
    # later operands are script arguments, which may merely quote a path.
    value_options = {'--require', '-r', '--import', '--loader', '--experimental-loader',
                     '--conditions', '--input-type', '--package', '-p'}
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in {'-e', '--eval', '--print'} or (executable != 'npx' and arg == '-p'):
            return False
        if arg in value_options:
            i += 2
            continue
        if arg == '--':
            i += 1
            break
        if not arg.startswith('-'):
            break
        i += 1
    if i == len(args):
        return False
    if executable == 'npx':
        return bool(E2E.search(args[i])) or blocked_command(args[i:])
    return bool(E2E.search(args[i]))


def blocked(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|()<>\n')
    lexer.whitespace = ' \t\r'
    lexer.whitespace_split = True
    words = []
    redirect = False
    for token in lexer:
        if token in {'<', '>', '>>', '<<', '<<<', '<>', '>&', '<&'}:
            redirect = True
            continue
        if redirect:
            redirect = False
            continue
        if token == '\n' or (token and all(c in ';&|() \n' for c in token)):
            if blocked_command(words):
                return True
            words = []
        else:
            words.append(token)
    return blocked_command(words)


if __name__ == '__main__':
    try:
        command = json.load(sys.stdin).get('tool_input', {}).get('command', '')
        deny = blocked(command)
    except (ValueError, TypeError, AttributeError) as error:
        print(f'BLOCKED: cannot parse Bash hook input: {error}', file=sys.stderr)
        sys.exit(2)
    if deny:
        print('BLOCKED: Paper Rooms browser automation runs in GitHub CI only.', file=sys.stderr)
        sys.exit(2)
