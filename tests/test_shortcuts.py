import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import setup_shortcuts as s


class ShortcutSetupTests(unittest.TestCase):
    def test_named_and_keycode_conflicts_skip_whole_chord(self):
        for bind in [dict(modmask=0, key='i', keycode=0), dict(modmask=0, key='', keycode=76)]:
            result = s.plan([bind], True)
            self.assertTrue(result[2]['reason'])
            self.assertFalse(result[0]['reason'])

    def test_modified_keys_do_not_conflict(self):
        result = s.plan([dict(modmask=64, key='F9')], True)
        self.assertFalse(result[0]['reason'])

    def test_dictation_dependency_and_existing_toggle(self):
        self.assertTrue(s.plan([], False)[0]['reason'])
        result = s.plan([dict(modmask=68, key='x')], True)
        self.assertTrue(result[1]['reason'])
        self.assertFalse(result[2]['reason'])

    def test_malformed_runtime_response_fails_closed(self):
        with patch.object(s, 'run', return_value='[{"key":"F9"}]'):
            with self.assertRaises(RuntimeError):
                s.active_binds()

    def test_removal_preserves_surrounding_config_for_all_combinations(self):
        for bits in range(1, 8):
            block = ''.join(g[2] for i, g in enumerate(s.GROUPS) if bits & (1 << i))
            text = '-- before\n' + s.START + block + s.END + '-- after\n'
            self.assertEqual(s.remove_block(text), '-- before\n-- after\n')
        with self.assertRaises(RuntimeError):
            s.remove_block(s.START + 'user edits\n' + s.END)

    def test_apply_backs_up_and_preserves_existing_configuration(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'bindings.lua'; p.write_text('-- personal\n')
            with patch.object(s, 'run', return_value=''):
                backup = s.apply(p, '-- personal\n', '-- personal\n-- appended\n')
            self.assertEqual(backup.read_text(), '-- personal\n')
            self.assertEqual(p.read_text(), '-- personal\n-- appended\n')

    def test_failed_validation_restores_original(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'bindings.lua'; p.write_text('original\n')
            with patch.object(s, 'run', side_effect=['ok', 'Lua error', 'ok', '']):
                with self.assertRaisesRegex(RuntimeError, 'original configuration restored'):
                    s.apply(p, 'original\n', 'bad\n')
            self.assertEqual(p.read_text(), 'original\n')

    def test_concurrent_change_is_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'bindings.lua'; p.write_text('new user edits\n')
            with self.assertRaisesRegex(RuntimeError, 'changed'):
                s.apply(p, 'old\n', 'replacement\n')
            self.assertEqual(p.read_text(), 'new user edits\n')

    def test_concurrent_edits_during_validation_are_not_rolled_back(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'bindings.lua'; p.write_text('original\n')
            def edited(*args):
                p.write_text('concurrent edits\n')
                raise RuntimeError('reload failed')
            with patch.object(s, 'run', side_effect=edited):
                with self.assertRaisesRegex(RuntimeError, 'Restore manually'):
                    s.apply(p, 'original\n', 'updated\n')
            self.assertEqual(p.read_text(), 'concurrent edits\n')
