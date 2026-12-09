#!/usr/bin/env python3
"""Unicode-aware word wildcard replacements for Voxtype's post-process hook."""
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from replacement_collections import apply_collections
from number_formatting import format_numbers


# Match whole emoji sequences, not bare keycap digits, # or *.
EMOJI = re.compile(
    r'(?:[#*0-9]\ufe0f?\u20e3|'
    r'[\U0001f1e6-\U0001f1ff]{2}|'
    r'[\U0001f300-\U0001faff\u2600-\u27bf\u2300-\u23ff'
    r'\u2b05-\u2b07\u2b1b\u2b1c\u2b50\u2b55\u3030\u303d\u3297\u3299'
    r'\u00a9\u00ae\u203c\u2049\u2122\u2139\u2194-\u2199\u21a9\u21aa])'
    r'[\ufe0e\ufe0f\U0001f3fb-\U0001f3ff\U000e0020-\U000e007f]*'
    r'(?:\u200d[\U0001f300-\U0001faff\u2600-\u27bf]'
    r'[\ufe0e\ufe0f\U0001f3fb-\U0001f3ff]*)*')


def remove_punctuation_after_emoji(text):
    """Strip Unicode punctuation after emojis, without crossing line breaks."""
    parts = []
    end = 0
    for match in EMOJI.finditer(text):
        parts.append(text[end:match.end()])
        end = match.end()
        while end < len(text):
            cursor = end
            while cursor < len(text) and text[cursor] in ' \t':
                cursor += 1
            if (cursor == len(text) or EMOJI.match(text, cursor)
                    or not unicodedata.category(text[cursor]).startswith('P')):
                break
            end = cursor + 1
    parts.append(text[end:])
    return ''.join(parts)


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
    if not any(c.isalnum() for c in cleaned) and not EMOJI.search(cleaned):
        return ''
    return cleaned


def clean_punctuation(text):
    """Normalize prose punctuation; leave code, URLs and numeric syntax alone."""
    protected = re.compile(r'```[\s\S]*?(?:```|\Z)|`[^`\n]*(?:`|$)|(?:https?://|www\.)[^\s]+|[^\s]+@[^\s]+|(?<!\w)(?:[~/]|[A-Za-z]:\\)\S+', re.M)

    def clean_prose(prose):
        prose = remove_punctuation_after_emoji(prose)
        # Missing spaces within one take. Restrict full-stop repairs to common
        # sentence starters so decimals, versions, abbreviations and dotted names
        # are not broadly rewritten.
        starters = r"(?:Then|On|I|We|You|He|She|It|They|The|There|This|That|Next|After|Before|But|So|However|Please|Let|Okay)\b"
        prose = re.sub(r'(?<=[a-z])([.!?])(?=' + starters + r')', r'\1 ', prose)
        prose = re.sub(r'(?<=\d:\d\d)([.!?])(?=' + starters + r')', r'\1 ', prose)

        def normalize(match):
            marks = re.sub(r'[ \t]', '', match.group())
            if '!' in marks or '?' in marks:
                # Keep expressive ?! / !?, but discard duplicate marks and dots.
                return ''.join(dict.fromkeys(c for c in marks if c in '!?'))
            if set(marks) == {'.'}:
                return '...' if len(marks) >= 3 else '.'
            return next(c for c in '.:;,' if c in marks)

        # Only punctuation at prose boundaries, never inside 3.14 or 12:30.
        prose = re.sub(r'''[,.!?;:](?:[ \t]*[,.!?;:])*(?=$|\s|["'”’\)\]\}])''',
                       normalize, prose)
        return re.sub(r'''(?<=\S)[ \t]+([,.!?;:])(?=$|\s|[,.!?;:"'”’\)\]\}])''',
                      r'\1', prose)

    parts = []
    end = 0
    for match in protected.finditer(text):
        parts.extend((clean_prose(text[end:match.start()]), match.group()))
        end = match.end()
    parts.append(clean_prose(text[end:]))
    return ''.join(parts)


def process(text, state):
    previous = state.get('previous_command')
    if previous:
        result = subprocess.run(previous, shell=True, input=text, text=True, encoding='utf-8',
                                capture_output=True, timeout=state.get('timeout_ms', 30000) / 1000)
        if result.returncode:
            raise RuntimeError('The previous post-processing command failed.')
        text = result.stdout
    text = remove_ignored(apply_collections(
        apply_rules(text, state.get('rules', {})), state), state.get('ignore', []))
    if state.get('number_formatting', False):
        text = format_numbers(text, protected_phrases=state.get('rules', {}).values())
    return clean_punctuation(text)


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
