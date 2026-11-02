"""Bundled, independently enabled phrase collections (no network at runtime)."""
from functools import lru_cache
import json
from pathlib import Path
import re

@lru_cache(maxsize=1)
def catalog():
    return [json.loads(p.read_text(encoding='utf-8'))
            for p in sorted(Path(__file__).with_name('collections').glob('*.json'))]


def validate_settings(settings):
    if not isinstance(settings, dict) or any(type(v) is not bool for v in settings.values()):
        raise ValueError('Collection settings must map collection IDs to booleans.')


def enabled(collection, state):
    settings = state.get('collections', {})
    validate_settings(settings)
    return settings.get(collection['id'], collection.get('default_enabled', False))


def any_enabled(state):
    return any(enabled(c, state) for c in catalog())


def snapshot(state):
    return [dict(c, enabled=enabled(c, state)) for c in catalog()]


def normalize(name):
    return re.sub(r'[\s,:\-–]+', ' ', name.casefold().replace('’', "'")).strip()


@lru_cache(maxsize=16)
def matcher(ids, overrides=()):
    names = {}
    for collection in catalog():
        if collection['id'] not in ids:
            continue
        for entry in collection['entries']:
            for name in [entry['name']] + entry.get('aliases', []):
                name = normalize(name) + ' emoji'
                if name in names and names[name] != entry['emoji']:
                    raise ValueError('Ambiguous collection phrase: ' + name)
                names[name] = entry['emoji']
    names.update((normalize(k), v) for k, v in overrides)
    if not names:
        return None, names
    # Longest phrase first prevents matching "heart emoji" inside "red heart emoji".
    phrases = [r'[ \t,:–-]+'.join(re.escape(w).replace("'", "['’]") for w in name.split(' '))
               for name in sorted(names, key=lambda s: (-len(s), s))]
    pattern = re.compile(r"(?<![\w'’\-])(?:" + '|'.join(phrases) + r")(?![\w'’\-])", re.I)
    return pattern, names


def apply_collections(text, state):
    if 'emoji' not in text.casefold():
        return text
    pattern, names = matcher(tuple(c['id'] for c in catalog() if enabled(c, state)),
                             tuple(sorted(state.get('emoji_overrides', {}).items())))
    return pattern.sub(lambda m: names[normalize(m.group())], text) if pattern else text
