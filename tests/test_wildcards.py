import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import backend as b
from postprocess import apply_rules, process, pattern_regex


class MatcherTests(unittest.TestCase):
    def test_unicode_case_and_word_boundaries(self):
        self.assertEqual(apply_rules('Якубэс, якубюс! Якуб. НеЯкубэс.', {'Якуб*': 'Jacobus'}),
                         'Jacobus, Jacobus! Jacobus. НеЯкубэс.')

    def test_question_mark_and_no_whitespace_consumption(self):
        self.assertEqual(apply_rules('Jakubes Jakubas Jakubus Jakubbes Jakub s', {'Jakub?s': 'Jacobus'}),
                         'Jacobus Jacobus Jacobus Jakubbes Jakub s')
        self.assertEqual(apply_rules('omar key and omarkey', {'omar*': 'Omarchy'}), 'Omarchy key and Omarchy')

    def test_literal_regex_metacharacters_and_replacements(self):
        self.assertEqual(apply_rules('a.b aXb', {'a.b': '$1\\n'}), '$1\\n aXb')

    def test_specificity_single_pass_and_empty_rules(self):
        self.assertEqual(apply_rules('Jakubes', {'Jak*': 'Other', 'Jakub*': 'Jacobus', 'Jac*': 'Oops'}), 'Jacobus')
        self.assertEqual(apply_rules('unchanged\n', {}), 'unchanged\n')
        with self.assertRaises(ValueError): pattern_regex('*?')

    def test_existing_hook_runs_first(self):
        state={'previous_command': "tr 'a' 'b'", 'rules': {'b*': 'Done'}}
        self.assertEqual(process('aaa', state), 'Done')
        with self.assertRaises(RuntimeError):
            process('aaa', {'previous_command': 'exit 1', 'rules': {}})

    def test_stdin_stdout_unicode_integration(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'rules.json'; p.write_text(json.dumps({'rules': {'Якуб*': 'Jacobus'}}))
            result=subprocess.run([sys.executable,'-B',str(ROOT/'postprocess.py'),str(p)],input='Якубэс!',text=True,capture_output=True)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual(result.stdout,'Jacobus!')


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'config.toml'
        self.path.write_text('# keep comment\n[parakeet]\nmodel="model"\n[text.replacements]\n"omar key"="Omarchy"\n')
        self.mock=patch.object(b,'run',return_value=SimpleNamespace(returncode=1,stdout=''))
        self.mock.start();self.addCleanup(self.mock.stop)

    def save(self, **kwargs):
        return b.mutate(dict(action='save',revision=b.snapshot(self.path)['revision'],**kwargs),self.path)

    @patch.object(b.collections, "any_enabled", new=lambda state: False)
    def test_wildcard_lifecycle_preserves_exact_and_restores_hook(self):
        with self.path.open('a') as f: f.write('[output.post_process]\ncommand="cat"\ntimeout_ms=12345\n')
        self.save(source='Якуб*',target='Jacobus',mode='wildcard')
        doc=b.tomllib.loads(self.path.read_text())
        self.assertEqual(doc['text']['replacements'],{'omar key':'Omarchy'})
        self.assertEqual(doc['output']['post_process']['command'],b.hook_command(self.path))
        state=b.wildcard_data(self.path)[1]
        self.assertEqual(state['previous_command'],'cat')
        self.assertEqual(state['timeout_ms'],12345)
        self.assertIn('# keep comment',self.path.read_text())
        self.save(old='Якуб*',old_mode='wildcard',mode='exact',source='Якубэс',target='Jacobus')
        doc=b.tomllib.loads(self.path.read_text())
        self.assertEqual(doc['output']['post_process']['command'],'cat')
        self.assertEqual(doc['text']['replacements']['Якубэс'],'Jacobus')
        self.assertEqual(b.wildcard_data(self.path)[1]['rules'],{})

    @patch.object(b.collections, "any_enabled", new=lambda state: False)
    def test_delete_last_rule_removes_hook_without_previous_command(self):
        self.save(source='Якуб*',target='Jacobus',mode='wildcard')
        b.mutate(dict(action='delete',revision=b.snapshot(self.path)['revision'],old='Якуб*',old_mode='wildcard'),self.path)
        self.assertNotIn('command', b.tomllib.loads(self.path.read_text())['output']['post_process'])
        self.assertEqual(b.wildcard_data(self.path)[1]['rules'],{})

    def test_edit_and_duplicates_across_modes(self):
        self.save(source='Якуб*',target='Jacobus',mode='wildcard')
        with self.assertRaises(ValueError): self.save(source='якуб*',target='duplicate',mode='wildcard')
        self.save(source='Якуб*',target='literal asterisk',mode='exact')
        self.save(old='Якуб*',old_mode='wildcard',source='Як?б*',target='Jacobus',mode='wildcard')
        self.assertEqual(b.wildcard_data(self.path)[1]['rules'],{'Як?б*':'Jacobus'})

    def test_sidecar_conflict(self):
        self.save(source='Якуб*',target='Jacobus',mode='wildcard')
        old_rev=b.snapshot(self.path)['revision']
        p=b.wildcard_path(self.path);p.write_text(p.read_text()+'\n')
        with self.assertRaises(ValueError):
            b.mutate(dict(action='save',revision=old_rev,source='new',target='New'),self.path)

    def test_sidecar_rolled_back_when_config_write_fails(self):
        original=self.path.read_bytes()
        write=b.atomic_write
        def failing(path,data,mode=0o600):
            if path==self.path: raise OSError('Test failure')
            return write(path,data,mode)
        with patch.object(b,'atomic_write',side_effect=failing):
            with self.assertRaises(OSError): self.save(source='Якуб*',target='Jacobus',mode='wildcard')
        self.assertEqual(self.path.read_bytes(),original)
        self.assertFalse(b.wildcard_path(self.path).exists())


if __name__=='__main__': unittest.main()
