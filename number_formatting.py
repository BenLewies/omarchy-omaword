"""Bounded English dictation formatting. Standard library only; no I/O or models.

Dates are day + month; explicit meridiems become 24-hour times. Never infer a
month/year or AM/PM. Code, links, paths and existing numeric syntax are opaque.
"""
import re

ONES = dict(zip('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(), range(20)))
TENS = dict(zip('twenty thirty forty fifty sixty seventy eighty ninety'.split(), range(20, 100, 10)))
ORDINALS = dict(zip('first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth'.split(), range(1, 20)))
ORDINALS.update({'twentieth': 20, 'thirtieth': 30})
MONTHS = 'January February March April May June July August September October November December'.split()
MONTH = '(?:' + '|'.join(MONTHS) + ')'
CARD_WORD = '(?:' + '|'.join([*ONES, *TENS, 'hundred', 'thousand', 'million', 'billion', 'and']) + ')'
NUM_WORD = '(?:' + '|'.join([*ONES, *TENS, *ORDINALS]) + ')'
DAY = rf'(?:\d{{1,2}}(?:st|nd|rd|th)?|(?:twenty|thirty)[ -](?:' + '|'.join([*list(ONES)[1:10], *list(ORDINALS)[:9]]) + rf')|{NUM_WORD})'
HOUR = '(?:twenty[ -](?:one|two|three)|twenty|' + '|'.join(list(ONES)) + '|2[0-3]|1[0-9]|0?[0-9])'
MINUTE = r'(?:[0-5]?\d|(?:oh|zero)[ -](?:one|two|three|four|five|six|seven|eight|nine)|' + '|'.join([*ONES, *TENS]) + r')(?:[ -](?:one|two|three|four|five|six|seven|eight|nine))?'
MERIDIEM = r'(?:[ap]\.?[ \t]*m\.?|in the (?:morning|afternoon|evening)|at night)'
# Match complete protected spans, including digit-bearing tokens, before prose.
PROTECTED = re.compile(r'```[\s\S]*?(?:```|\Z)|`[^`\n]*(?:`|$)|(?:https?://|www\.)\S+|\S+@\S+|(?<!\w)(?:[~/]|[A-Za-z]:\\)\S+|\b[\w]*\d[\w]*(?:[.:/\-]\w+)*\b', re.M)


def cardinal(words):
    """Parse grammatical cardinal groups, rejecting adjacent unrelated numbers."""
    w = re.split(r'[ -]+', words.lower().strip())
    if len(w) == 1 and w[0].isdigit():
        return int(w[0]) if len(w[0]) <= 12 else None
    total = group = 0
    last = None
    scale = float('inf')
    for i, token in enumerate(w):
        if token == 'and':
            if last not in ('hundred', 'scale') or i == len(w)-1:
                return None
            last = 'and'
        elif token in ONES or token in TENS or token.isdigit():
            if token.isdigit() and len(token) > 12:
                return None
            n = int(token) if token.isdigit() else ONES.get(token, TENS.get(token))
            if last == 'number' or (last == 'tens' and not 0 < n < 10):
                return None
            group += n
            last = 'tens' if n in TENS.values() else 'number'
        elif token == 'hundred':
            if last != 'number' or not 1 <= group <= 9:
                return None
            group *= 100
            last = 'hundred'
        elif token in ('thousand', 'million', 'billion'):
            s = {'thousand':1000, 'million':10**6, 'billion':10**9}[token]
            if not group or s >= scale or last in ('and', 'scale'):
                return None
            total += group*s
            group = 0
            scale = s
            last = 'scale'
        else:
            return None
    return total + group


def day_value(s):
    s = s.lower()
    if re.fullmatch(r'\d{1,2}(?:st|nd|rd|th)?', s):
        n = int(re.match(r'\d+', s)[0])
    else:
        w = re.split('[ -]', s)
        n = ORDINALS.get(w[-1])
        if n is not None and len(w) == 2:
            n += TENS.get(w[0], -100)
        elif n is None:
            n = cardinal(s)
    return n if n is not None and 1 <= n <= 31 else None


def ordinal(n):
    return str(n) + ('th' if 10 <= n % 100 <= 20 else {1:'st',2:'nd',3:'rd'}.get(n % 10, 'th'))


def clock(hour, minute, meridiem=None):
    h = cardinal(hour)
    if minute.lower().startswith(('oh ', 'zero ')):
        m = cardinal(minute.split(' ', 1)[1])
    else:
        m = cardinal(minute)
    if h is None or m is None or not 0 <= h <= 23 or not 0 <= m <= 59:
        return None
    if meridiem:
        if not 1 <= h <= 12:
            return None
        suffix = meridiem.lower().replace('.', '').replace(' ', '')
        pm = suffix.startswith('p') or suffix in ('intheafternoon', 'intheevening', 'atnight')
        h = h % 12 + (12 if pm else 0)
        return f'{h:02}:{m:02}'
    if h > 12 and m < 10 and not minute.lower().startswith(('oh ', 'zero ')):
        return None
    return f'{h}:{m:02}'


def temporal(text):
    # Work before digit protection so already numeric dates/times also work.
    def date(m):
        n = day_value(m['day1'] or m['day2'])
        if n is None:
            return m[0]
        month = (m['month1'] or m['month2']).capitalize()
        maximum = 29 if month == 'February' else 30 if month in ('April','June','September','November') else 31
        return f'{n} {month}' if n <= maximum else m[0]
    dates = rf'\b(?:(?:the[ \t]+)?(?P<day1>{DAY})[ \t]+(?:of[ \t]+)?(?P<month1>{MONTH})|(?P<month2>{MONTH})[ \t]+(?:the[ \t]+)?(?P<day2>{DAY}))\b'
    text = re.sub(dates, date, text, flags=re.I)
    # Repair split decade + unit years only after a full named-month date,
    # and only where punctuation/end-of-input closes the date. Never merge
    # arbitrary digit sequences, account numbers or a following appointment time.
    split_year = rf'(?P<date>\b\d{{1,2}}[ \t]+{MONTH}[ \t]+)(?P<decade>(?:19|20)\d0)[ \t]+(?P<unit>[1-9]|one|two|three|four|five|six|seven|eight|nine)(?=[ \t]*(?:[,.;!?]|$))'
    text = re.sub(split_year, lambda m: m['date'] + str(int(m['decade']) + cardinal(m['unit'])), text, flags=re.I)
    # Spoken years following a month (including 'twenty twenty six').
    year_pattern = rf'(?P<month>{MONTH})(?:,[ \t]*|[ \t]+)(?P<year>{CARD_WORD}(?:[ -]{CARD_WORD})*)\b'
    def year(m):
        raw = m['year']; trailing = re.search(r'[ -]+and$', raw, re.I)
        core = raw[:trailing.start()] if trailing else raw
        n = cardinal(core)
        if n is None:
            words = core.split()
            for split in (1, 2):
                a = cardinal(' '.join(words[:split])); b = cardinal(' '.join(words[split:]))
                if a is not None and b is not None and 19 <= a <= 20 and 0 <= b < 100:
                    n = a*100+b; break
        if n is None or not 1000 <= n <= 2999:
            return m[0]
        return m['month']+' '+str(n)+(raw[trailing.start():] if trailing else '')
    text = re.sub(year_pattern, year, text, flags=re.I)
    text = re.sub(split_year, lambda m: m['date'] + str(int(m['decade']) + cardinal(m['unit'])), text, flags=re.I)
    # Ordinals in date-like contexts; leave "first impression" etc alone.
    text = re.sub(rf'\b(?P<prefix>the[ \t]+)(?P<day>{DAY})(?=[ \t]*(?:$|[.,!?;:]|\b(?:when|at|of|and|or)\b))',
                  lambda m: m[0] if day_value(m['day']) is None or not any(w in ORDINALS for w in re.split('[ -]', m['day'].lower())) else m['prefix'] + ordinal(day_value(m['day'])), text, flags=re.I)
    # Half/quarter past/to, with optional meridiem.
    relative = rf'\b(?P<part>half|quarter)[ \t]+(?P<rel>past|to)[ \t]+(?P<h>{HOUR})(?:[ \t]+(?P<suffix>{MERIDIEM}))?(?!\w)'
    def relative_clock(m):
        h = cardinal(m['h']); minute = 30 if m['part'].lower() == 'half' else 15
        if m['rel'].lower() == 'to':
            h = (h-2) % 12 + 1; minute = 60-minute
        return clock(str(h), str(minute), m['suffix']) or m[0]
    def render_time(m, minute=None):
        result = clock(m['h'], minute if minute is not None else m['m'] or 'zero', m['suffix'])
        if result is None:
            return m[0]
        # The final abbreviation dot also ends a sentence at end of input.
        if m['suffix'] and m['suffix'].endswith('.') and (not text[m.end():].strip() or re.match(r'[ \t]*[A-Z]', text[m.end():])):
            result += '.'
        return result
    # Apply relative times first to avoid consuming just the trailing hour.
    def render_relative(m):
        result = relative_clock(m)
        if m['suffix'] and m['suffix'].endswith('.') and not text[m.end():].strip():
            result += '.'
        return result
    text = re.sub(relative, render_relative, text, flags=re.I)
    text = re.sub(rf'\b(?P<h>1[0-2]|[1-9]):(?P<m>[0-5]\d)[ \t]*(?P<suffix>{MERIDIEM})(?!\w)', render_time, text, flags=re.I)
    text = re.sub(rf'\b(?P<h>1[0-2]|0?[1-9])(?P<m>)(?P<suffix>[ap]\.?m\.?)(?!\w)', render_time, text, flags=re.I)
    # Explicit meridiem and o'clock are unambiguous time cues.
    explicit = rf'\b(?P<h>{HOUR})(?:[ \t]+(?P<m>{MINUTE}))?(?:[ \t]+o[’\x27]?clock)?[ \t]+(?P<suffix>{MERIDIEM})(?!\w)'
    text = re.sub(explicit, render_time, text, flags=re.I)
    text = re.sub(rf'\b(?P<h>{HOUR})[ \t]+o[’\x27]?clock\b', lambda m: clock(m['h'], 'zero') or m[0], text, flags=re.I)
    # Contextual or standalone hour/minute pairs, without guessing AM/PM.
    pair = rf'(?P<h>{HOUR})[ \t]+(?P<m>{MINUTE})(?![\w-])'
    text = re.sub(rf'\b(?P<cue>at|by|until|from|after|before|around)[ \t]+{pair}', lambda m: m['cue'] + ' ' + (clock(m['h'],m['m']) or m['h']+' '+m['m']), text, flags=re.I)
    text = re.sub(rf'\A{pair}(?P<end>[.!?]?)\Z', lambda m: (clock(m['h'],m['m']) or m['h']+' '+m['m']) + m['end'], text, flags=re.I)
    return text


def mixed_numbers(text):
    """Handle ASR output mixing digits, scales, additive tens and decimal digits.

    Adjacent bare digits are deliberately not joined outside a scaled number or
    decimal expression. Dotted/comma-separated numeric tokens are not entered.
    """
    atom = r'(?:\d{1,12}|' + '|'.join([*ONES, *TENS]) + ')'
    continuation = rf'(?:\d{{1,12}}|{CARD_WORD}|point)'
    candidate = re.compile(r'(?<![\w.,:/-])' + atom + rf'(?:[ \t-]+{continuation})*(?!\w)', re.I)
    def replace(m):
        raw = m[0]
        if not re.search(r'\d', raw) or not re.search(r'\b(?:hundred|thousand|million|billion|point)\b', raw, re.I):
            return raw
        tail = re.search(r'[ \t-]+and$', raw, re.I)
        core = raw[:tail.start()] if tail else raw
        pieces = re.split(r'[ \t]+point[ \t]+', core, flags=re.I)
        if len(pieces) > 2:
            return raw
        n = cardinal(pieces[0])
        if n is None:
            return raw
        result = str(n)
        if len(pieces) == 2:
            digits = re.split(r'[ \t]+', pieces[1].lower())
            values = [int(d) if len(d) == 1 and d.isdigit() else ONES.get(d) for d in digits]
            if any(d is None or not 0 <= d <= 9 for d in values):
                return raw
            result += '.' + ''.join(str(d) for d in values)
        return result + (raw[tail.start():] if tail else '')
    return candidate.sub(replace, text)


def prose(text):
    text = mixed_numbers(text)
    text = temporal(text)
    text = re.sub(r'(?<=\d)[ \t]+(?:percent|per cent)\b', '%', text, flags=re.I)
    # Protect generated/existing digits before cardinal conversion.
    return map_unprotected(text, cardinal_prose)


def cardinal_prose(text):
    # Decimals retain individual zero digits.
    dec = rf'\b(?P<whole>{CARD_WORD}(?:[ -]{CARD_WORD})*)[ \t]+point[ \t]+(?P<frac>(?:' + '|'.join(ONES) + r')(?:[ \t]+(?:' + '|'.join(ONES) + r'))*)\b'
    def decimal(m):
        n = cardinal(m['whole'])
        return m[0] if n is None else str(n)+'.'+''.join(str(ONES[w]) for w in m['frac'].lower().split())
    text = re.sub(dec, decimal, text, flags=re.I)
    pattern = re.compile(r'\b(?:' + '|'.join([*ONES,*TENS]) + rf')(?:[ -]{CARD_WORD})*\b', re.I)
    def number(m):
        words = m[0]
        # Preserve common pronoun/idiom uses of "one".
        if words.lower() == 'one' and (re.search(r'\b(?:no|any|some|the|every|each|for)[ \t]+$', text[:m.start()], re.I) or re.match(r'[ \t]+another\b', text[m.end():], re.I)):
            return words
        # Greedy candidates may end with "and" joining clauses. Keep it intact.
        tail = re.search(r'[ -]+and$', words, re.I)
        core = words[:tail.start()] if tail else words
        n = cardinal(core)
        if n is None and re.search(r'\band\b', core, re.I):
            return re.sub(r'\b(?:' + '|'.join([*ONES,*TENS]) + r')(?:[ -](?:' + '|'.join([*ONES,*TENS,'hundred','thousand','million','billion']) + r'))*\b', lambda part: str(cardinal(part[0])) if cardinal(part[0]) is not None else part[0], words, flags=re.I)
        return str(n) + (words[tail.start():] if tail else '') if n is not None else words
    text = pattern.sub(number, text)
    text = re.sub(r'(?<=\d)[ \t]+(?:percent|per cent)\b', '%', text, flags=re.I)
    return text


def map_unprotected(text, fn):
    out=[]; end=0
    for m in PROTECTED.finditer(text):
        out.extend((fn(text[end:m.start()]), m[0])); end=m.end()
    out.append(fn(text[end:]))
    return ''.join(out)


def format_numbers(text, protected_phrases=()):
    # Protect code, URLs etc at entry, but allow digits in date/time phrases.
    opaque = re.compile(r'```[\s\S]*?(?:```|\Z)|`[^`\n]*(?:`|$)|(?:https?://|www\.)\S+|\S+@\S+|(?<!\w)(?:[~/]|[A-Za-z]:\\)\S+', re.M)
    phrases = sorted((p for p in protected_phrases if p), key=len, reverse=True)
    if phrases:
        opaque = re.compile(opaque.pattern + r'|(?<!\w)(?:' + '|'.join(re.escape(p) for p in phrases) + r')(?!\w)', re.M)
    out=[]; end=0
    # Upper bound prevents pathological large clipboard input from monopolising CPU.
    if len(text) > 50000:
        return text
    for m in opaque.finditer(text):
        out.extend((prose(text[end:m.start()]), m[0])); end=m.end()
    out.append(prose(text[end:]))
    return ''.join(out)
