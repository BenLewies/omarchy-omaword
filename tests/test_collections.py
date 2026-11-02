import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend as b
import replacement_collections as c
from postprocess import process

class CollectionsTests(unittest.TestCase):
    def test_top_100_catalog(self):
        entries = c.catalog()[0]['entries']
        self.assertEqual(len(entries), 100)
        self.assertEqual(c.catalog()[0]['name'], 'Top 100 emojis')
        self.assertEqual([e['frequency_rank'] for e in entries], list(range(1, 101)))
        self.assertEqual([e['emoji'] for e in entries[:3]], ['😂', '❤️', '🤣'])
        self.assertEqual(entries[-1]['emoji'], '👋')
        text = '\n'.join(e['name'] + ' emoji' for e in entries)
        self.assertEqual(c.apply_collections(text, {}), '\n'.join(e['emoji'] for e in entries))
        aliases = [(a, e['emoji']) for e in entries for a in e['aliases']]
        self.assertEqual(c.apply_collections('\n'.join(a+' emoji' for a, _ in aliases), {}),
                         '\n'.join(e for _, e in aliases))

    def test_short_face_names(self):
        cases = {
            'rolling eyes emoji': '🙄',
            'hand over mouth emoji': '🤭',
            'tears of joy emoji': '😂',
            'smiling with hearts emoji': '🥰',
            'loudly crying emoji': '😭',
            'crying emoji': '😢',
            'smiling emoji': '☺️',
            'grinning emoji': '😀',
            'sun emoji': '☀️',
        }
        for phrase, expected in cases.items():
            with self.subTest(phrase=phrase):
                self.assertEqual(c.apply_collections(phrase, {}), expected)
                self.assertEqual(c.apply_collections(phrase, {'collections': {'emojis': False}}), phrase)

    def test_distinct_minimal_names(self):
        entries = c.catalog()[0]['entries']
        self.assertEqual(len({c.normalize(e['short_name']) for e in entries}), 100)
        for entry in entries:
            with self.subTest(emoji=entry['emoji']):
                phrase = entry['short_name'] + ' emoji'
                self.assertEqual(c.apply_collections(phrase, {}), entry['emoji'])
                self.assertEqual(c.apply_collections(phrase, {'collections': {'emojis': False}}), phrase)
        for phrase, expected in [('gift emoji', '🎁'), ('shrugging emoji', '🤷'), ('shrug emoji', '🤷'),
                                 ('cake emoji', '🎂'), ('point right emoji', '👉'), ('heartbeat emoji', '💓')]:
            self.assertEqual(c.apply_collections(phrase, {}), expected)
        names = {}
        for entry in entries:
            for name in [entry['name']] + entry['aliases']:
                key = c.normalize(name)
                self.assertIn(names.get(key), (None, entry['emoji']), key)
                names[key] = entry['emoji']

    def test_simple_verb_aliases(self):
        pairs = [
            ('pooping', 'poop', '💩'), ('grinning', 'grin', '😀'),
            ('laughing', 'laugh', '😂'), ('drooling', 'drool', '🤤'),
            ('shrugging', 'shrug', '🤷'), ('frowning', 'frown', '☹️'),
            ('raising hands', 'raise hands', '🙌'), ('growing heart', 'grow heart', '💗'),
            ('revolving hearts', 'revolve hearts', '💞'),
            ('smiling with hearts', 'smile with hearts', '🥰'),
            ('winking with tongue', 'wink with tongue', '😜'),
            ('kissing with closed eyes', 'kiss with closed eyes', '😚'),
            ('smiling', 'gentle smile', '☺️'),
        ]
        for continuous, simple, emoji in pairs:
            for name in (continuous, simple):
                with self.subTest(name=name):
                    self.assertEqual(c.apply_collections(name + ' emoji', {}), emoji)
        # Existing short aliases remain unambiguous.
        self.assertEqual(c.apply_collections('smile emoji kiss emoji', {}), '😄 💋')

    def test_matching(self):
        cases = [
            ('rolling on the floor laughing emoji and ROFL emoji', '🤣 and 🤣'),
            ('red heart emoji heart emoji', '❤️ ❤️'),
            ('thumbs up medium skin tone emoji', 'thumbs up medium skin tone emoji'),
            ('flag Namibia emoji', 'flag Namibia emoji'),
            ('ROFL\tEMOJI', '🤣'),
            ('rofl emojify unrofl emoji rofl emoji-like', 'rofl emojify unrofl emoji rofl emoji-like'),
            ('laughing without the suffix; rofl', 'laughing without the suffix; rofl'),
        ]
        for source, target in cases:
            with self.subTest(source=source):
                self.assertEqual(c.apply_collections(source, {}), target)
        self.assertEqual(process('Um, rofl emoji!', {'ignore':['um']}), '🤣')
        self.assertEqual(process('rofl emoji', {'collections':{'emojis':False}}), 'rofl emoji')
        self.assertEqual(process('rofl emoji', {'rules':{'rofl emoji':'custom'}}), 'custom')

    def test_toggle_and_preservation(self):
        with tempfile.TemporaryDirectory() as d, patch.object(b, 'run', return_value=SimpleNamespace(returncode=1, stdout='')):
            p=Path(d)/'config.toml'; p.write_text('# keep\n[output.post_process]\ncommand="cat"\n[text.replacements]\nhello="Hello"\n')
            def mutate(**kw):
                return b.mutate(dict(revision=b.snapshot(p)['revision'], **kw), p)
            self.assertTrue(b.snapshot(p)['collections'][0]['enabled'])
            mutate(action='apply_collections')
            self.assertEqual(b.tomllib.loads(p.read_text())['output']['post_process']['command'], b.hook_command(p))
            result=mutate(action='set_collection',collection='emojis',enabled=False)
            self.assertFalse(result['collections'][0]['enabled'])
            self.assertEqual(b.tomllib.loads(p.read_text())['output']['post_process']['command'], 'cat')
            mutate(action='save',mode='ignore',source='um')
            mutate(action='set_collection',collection='emojis',enabled=True)
            mutate(action='set_collection',collection='emojis',enabled=False)
            self.assertEqual(b.tomllib.loads(p.read_text())['output']['post_process']['command'], b.hook_command(p))
            self.assertEqual(b.wildcard_data(p)[1]['ignore'], ['um'])
            self.assertEqual(b.tomllib.loads(p.read_text())['text']['replacements'], {'hello':'Hello'})
            self.assertIn('# keep', p.read_text())
            for values in [('unknown', True), ('emojis', 'false')]:
                with self.assertRaises(ValueError): mutate(action='set_collection',collection=values[0],enabled=values[1])
            with self.assertRaises(ValueError): b.mutate(dict(action='set_collection',revision='stale',collection='emojis',enabled=True),p)

    def test_personal_emoji_migration_and_longest_name(self):
        with tempfile.TemporaryDirectory() as d, patch.object(b, 'run', return_value=SimpleNamespace(returncode=1, stdout='')):
            p=Path(d)/'config.toml'
            p.write_text('[text.replacements]\n"heart emoji"="❤️"\n"rofl emoji"="custom"\nhello="Hello"\n')
            result=b.mutate(dict(action='apply_collections',revision=b.snapshot(p)['revision']),p)
            self.assertEqual(b.tomllib.loads(p.read_text())['text']['replacements'], {'hello':'Hello'})
            state=b.wildcard_data(p)[1]
            self.assertEqual(process('red heart emoji rofl emoji',state),'❤️ custom')
            self.assertIn(dict(source='rofl emoji',target='custom',mode='exact'),result['rows'])
            result=b.mutate(dict(action='set_collection',collection='emojis',enabled=False,revision=result['revision']),p)
            self.assertEqual(process('rofl emoji',b.wildcard_data(p)[1]),'custom')
            b.mutate(dict(action='delete',old='rofl emoji',revision=result['revision']),p)
            self.assertNotIn('rofl emoji',b.wildcard_data(p)[1]['emoji_overrides'])

    def test_real_hook_without_runtime_dependencies(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'state.json';p.write_text('{"version":1,"rules":{}}')
            result=subprocess.run([sys.executable,'-B',str(Path(b.__file__).with_name('postprocess.py')),str(p)],
                                  input='rofl emoji and rolling on the floor laughing emoji',text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout,'🤣 and 🤣')
