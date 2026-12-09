import json
import pathlib
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import backend as b

class NumberSettingsTests(unittest.TestCase):
    def test_toggle_preserves_rules_and_connection(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'config.toml'; p.write_text('# existing\nengine="parakeet"\n')
            with patch.object(b,'run',return_value=SimpleNamespace(returncode=1,stdout='')):
                r=b.mutate(dict(action='set_number_formatting',revision=b.snapshot(p)['revision'],enabled=True),p)
                self.assertTrue(r['number_formatting']); self.assertTrue(r['connected'])
                r=b.mutate(dict(action='save',revision=r['revision'],source='custom phrase',target='Custom'),p)
                self.assertTrue(r['number_formatting']); self.assertTrue(r['connected'])
                r=b.mutate(dict(action='set_number_formatting',revision=r['revision'],enabled=False),p)
                self.assertFalse(r['number_formatting']); self.assertIn('Custom',p.read_text())
                self.assertIn('# existing',p.read_text())
    def test_bad_flag_does_not_write(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'config.toml'; p.write_text('engine="parakeet"\n'); raw=p.read_bytes()
            with patch.object(b,'run',return_value=SimpleNamespace(returncode=1,stdout='')):
                with self.assertRaises(ValueError):
                    b.mutate(dict(action='set_number_formatting',revision=b.snapshot(p)['revision'],enabled='true'),p)
            self.assertEqual(p.read_bytes(),raw)
