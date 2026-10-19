import itertools
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import backend as b
from postprocess import apply_rules

class ReleaseTests(unittest.TestCase):
    def test_repeated_stars_complete_promptly(self):
        code = "from postprocess import apply_rules; assert apply_rules('a'*1000, {'a*a*a*a*a*a*a*a*b':'x'}) == 'a'*1000"
        subprocess.run([sys.executable, '-B', '-c', code], cwd=Path(b.__file__).parent, timeout=3, check=True)

    def test_atomic_matcher_preserves_short_pattern_semantics(self):
        texts = ['ab aab aaab.', 'aba', 'ab ba', 'Якубэс', 'a.a a?b', 'ababab']
        patterns = [''.join(p) for n in range(1,5) for p in itertools.product('ab*?', repeat=n) if 'a' in p or 'b' in p]
        for pattern in patterns:
            old = r'(?<!\w)' + ''.join(r'\w*' if c=='*' else r'\w' if c=='?' else re.escape(c) for c in pattern) + r'(?!\w)'
            for text in texts:
                self.assertEqual(apply_rules(text,{pattern:'X'}), re.sub(old,'X',text,flags=re.I), (pattern,text))

    def test_disconnect_retains_rules_and_exact_edits_do_not_reconnect(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(b,'run',return_value=SimpleNamespace(returncode=1,stdout='')):
            path=Path(tmp)/'config.toml';path.write_text('[output.post_process]\ncommand="cat"\n')
            def save(**req):
                return b.mutate(dict(revision=b.snapshot(path)['revision'],**req),path)
            save(action='save',mode='wildcard',source='Якуб*',target='Jacobus')
            save(action='disconnect')
            self.assertEqual(b.tomllib.loads(path.read_text())['output']['post_process']['command'],'cat')
            self.assertEqual(b.wildcard_data(path)[1]['rules'],{'Якуб*':'Jacobus'})
            save(action='save',source='omar key',target='Omarchy')
            self.assertEqual(b.tomllib.loads(path.read_text())['output']['post_process']['command'],'cat')
            save(action='save',mode='wildcard',old_mode='wildcard',old='Якуб*',source='Якуб*',target='Jacobus')
            self.assertEqual(b.tomllib.loads(path.read_text())['output']['post_process']['command'],b.hook_command(path))

    def test_disconnect_preserves_an_unrelated_new_hook(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(b,'run',return_value=SimpleNamespace(returncode=1,stdout='')):
            path=Path(tmp)/'config.toml';path.write_text('[output.post_process]\ncommand="cat"\n')
            b.mutate(dict(action='disconnect',revision=b.snapshot(path)['revision']),path)
            self.assertEqual(b.tomllib.loads(path.read_text())['output']['post_process']['command'],'cat')

    def test_missing_config_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'Set up Voxtype first'):
                b.snapshot(Path(tmp)/'missing.toml')

    def test_json_cli_failure_has_nonzero_exit(self):
        p=subprocess.run([sys.executable,'-B',b.__file__,'{'],capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0)
        self.assertFalse(json.loads(p.stdout)['ok'])
