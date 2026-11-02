import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import backend as b

class DisconnectTests(unittest.TestCase):
    def test_disconnect_preserves_rules_and_restores_previous_hook(self):
        for previous in (None, 'cat'):
            with self.subTest(previous=previous), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'config.toml'
                path.write_text('# retain me\n[text.replacements]\nhello = "Hello"\n' + ('[output.post_process]\ncommand = "cat"\n' if previous else ''))
                with patch.object(b, 'run', return_value=SimpleNamespace(returncode=1, stdout='')):
                    result = b.mutate(dict(action='save', mode='wildcard', source='omar*', target='Omarchy', revision=b.snapshot(path)['revision']), path)
                    self.assertTrue(result['connected'])
                    before = json.loads(b.wildcard_path(path).read_text())
                    result = b.mutate(dict(action='disconnect', revision=result['revision']), path)
                    self.assertTrue(result['ok'])
                    self.assertFalse(result['connected'])
                    self.assertEqual(json.loads(b.wildcard_path(path).read_text()), before)
                    doc = b.tomllib.loads(path.read_text())
                    self.assertEqual(doc['output']['post_process'].get('command'), previous)
                    self.assertEqual(doc['text']['replacements']['hello'], 'Hello')
                    self.assertIn('# retain me', path.read_text())
                    # Applying again reconnects without losing the original chained command.
                    b.mutate(dict(action='apply_collections', revision=result['revision']), path)
                    self.assertEqual(b.tomllib.loads(path.read_text())['output']['post_process']['command'], b.hook_command(path))
                    self.assertEqual(json.loads(b.wildcard_path(path).read_text())['previous_command'], previous)

    def test_disconnect_does_not_remove_foreign_hook_and_refuses_busy(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'config.toml'
            path.write_text('[output.post_process]\ncommand="cat"\n')
            before = path.read_bytes()
            with patch.object(b, 'run', return_value=SimpleNamespace(returncode=0, stdout='recording')):
                with self.assertRaises(ValueError):
                    b.mutate(dict(action='disconnect', revision=b.snapshot(path)['revision']), path)
            self.assertEqual(path.read_bytes(), before)
            with patch.object(b, 'run', return_value=SimpleNamespace(returncode=1, stdout='')):
                b.mutate(dict(action='disconnect', revision=b.snapshot(path)['revision']), path)
            self.assertEqual(b.tomllib.loads(path.read_text())['output']['post_process']['command'], 'cat')
