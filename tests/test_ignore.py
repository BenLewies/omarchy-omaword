import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend as b
from postprocess import remove_ignored, process

class IgnoreTests(unittest.TestCase):
    def test_cleanup_and_boundaries(self):
        for original, expected in [
            ('Um, send it, uh, tomorrow.', 'send it, tomorrow.'),
            ('Um, send it uh tomorrow.', 'send it tomorrow.'),
            ('Send it, um.', 'Send it.'),
            ('Um. Hello.', 'Hello.'),
            ('um, uh, erm.', ''),
            ('umbrella thumb like so well', 'umbrella thumb like so well'),
            ("um-like uh-huh um’s", "um-like uh-huh um’s"),
            ('Hello\nUm, world.', 'Hello\nworld.'),
            ('unchanged  spacing\n', 'unchanged  spacing\n'),
        ]:
            with self.subTest(original=original):
                self.assertEqual(remove_ignored(original, b.DEFAULT_IGNORE), expected)
        self.assertEqual(remove_ignored('a.b aXb', ['a.b']), 'aXb')
        self.assertEqual(process('Um, Якубэс.', {'rules': {'Якуб*':'Jacobus'}, 'ignore':['um']}), 'Jacobus.')

    @patch.object(b.collections, "any_enabled", new=lambda state: False)
    def test_lifecycle(self):
        with tempfile.TemporaryDirectory() as d, patch.object(b, 'run', return_value=SimpleNamespace(returncode=1, stdout='')):
            p=Path(d)/'config.toml'; p.write_text('# keep\n[output.post_process]\ncommand="cat"\n')
            def mutate(**kw):
                return b.mutate(dict(revision=b.snapshot(p)['revision'], **kw), p)
            mutate(action='seed_ignore')
            self.assertEqual(b.wildcard_data(p)[1]['ignore'], b.DEFAULT_IGNORE)
            self.assertEqual(b.wildcard_data(p)[1]['previous_command'], 'cat')
            with self.assertRaises(ValueError): mutate(action='save',mode='ignore',source='UM')
            mutate(action='save',mode='ignore',old_mode='ignore',old='umm',source='ummm')
            self.assertIn('ummm', b.wildcard_data(p)[1]['ignore'])
            for w in b.wildcard_data(p)[1]['ignore']:
                mutate(action='delete',old_mode='ignore',old=w)
            self.assertEqual(b.tomllib.loads(p.read_text())['output']['post_process']['command'], 'cat')
            mutate(action='seed_ignore')
            self.assertEqual(b.wildcard_data(p)[1]['ignore'], [])
            self.assertIn('# keep', p.read_text())

    def test_keep_hook_with_ignore_only(self):
        with tempfile.TemporaryDirectory() as d, patch.object(b, 'run', return_value=SimpleNamespace(returncode=1, stdout='')):
            p=Path(d)/'config.toml'; p.write_text('')
            def mutate(**kw): return b.mutate(dict(revision=b.snapshot(p)['revision'], **kw), p)
            mutate(action='save',mode='wildcard',source='abc*',target='ABC')
            mutate(action='save',mode='ignore',source='um')
            mutate(action='delete',old_mode='wildcard',old='abc*')
            self.assertEqual(b.tomllib.loads(p.read_text())['output']['post_process']['command'], b.hook_command(p))
