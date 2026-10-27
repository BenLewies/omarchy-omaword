#!/usr/bin/env python3
"""Unicode-aware word wildcard replacements for Voxtype's post-process hook."""
import json
from pathlib import Path
import re
import subprocess
import sys


def pattern_regex(pattern):
    if not pattern.strip() or not any(ch.isalnum() for ch in pattern):
        raise ValueError('A wildcard pattern must include at least one letter or number.')
    # Wildcards cannot swallow whitespace or sentence punctuation.
    parts = [r'\w*' if ch == '*' else r'\w' if ch == '?' else re.escape(ch) for ch in pattern]
    return r'(?<!\w)' + ''.join(parts) + r'(?!\w)'


def apply_rules(text, rules):
    if not rules:
        return text
    # More literal characters win when multiple patterns match at one position.
    ordered = sorted(rules.items(), key=lambda kv: (-sum(c not in '*?' for c in kv[0]), kv[0].casefold()))
    pattern = '|'.join('(?P<r%d>%s)' % (i, pattern_regex(source)) for i, (source, _) in enumerate(ordered))
    replacements = {'r%d' % i: target for i, (_, target) in enumerate(ordered)}
    # One pass: replacement text is literal and never re-matched by another rule.
    return re.sub(pattern, lambda match: replacements[match.lastgroup], text, flags=re.IGNORECASE)


def remove_ignored(text, words):
    """Remove literal whole phrases, case-insensitively, and tidy deletion gaps."""
    if not words:
        return text
    alternatives = '|'.join(re.escape(word) for word in sorted(words, key=len, reverse=True))
    pattern = r"(?<![\w'’\-])(?:" + alternatives + r")(?![\w'’\-])(?:[ \t]*,)?"
    cleaned, count = re.subn(pattern, '', text, flags=re.IGNORECASE)
    if not count:
        return text
    cleaned = re.sub(r'[ \t]{2,}', ' ', cleaned)
    cleaned = re.sub(r'[ \t]+([,.;:!?])', r'\1', cleaned)
    cleaned = re.sub(r',[ \t]*([.!?])', r'\1', cleaned)
    cleaned = re.sub(r'^[ \t]*[,;:.!?]*[ \t]*', '', cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r'[ \t]+$', '', cleaned, flags=re.MULTILINE)
    if not any(c.isalnum() for c in cleaned):
        return ''
    return cleaned


def process(text, state):
    previous = state.get('previous_command')
    if previous:
        result = subprocess.run(previous, shell=True, input=text, text=True, encoding='utf-8',
                                capture_output=True, timeout=state.get('timeout_ms', 30000) / 1000)
        if result.returncode:
            raise RuntimeError('The previous post-processing command failed.')
        text = result.stdout
    return remove_ignored(apply_rules(text, state.get('rules', {})), state.get('ignore', []))


def main():
    try:
        state = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
        text = sys.stdin.buffer.read().decode('utf-8')
        sys.stdout.buffer.write(process(text, state).encode('utf-8'))
    except Exception as error:
        print('Voxtype wildcard processing failed: ' + str(error), file=sys.stderr)
        sys.exit(1)  # Voxtype falls back to its original transcription.


if __name__ == '__main__':
    main()
