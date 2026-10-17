import importlib.util
import pathlib
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace
spec = importlib.util.spec_from_file_location('backend', str(pathlib.Path(__file__).resolve().parents[1] / 'backend.py'))
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
class BackendTests(unittest.TestCase):
    def test_formats_and_preservation(self):
        for content in ['# keep\nengine="parakeet"\n', '[text]\nspoken_punctuation=true\nreplacements={"old"="Old"}\n', '[text.replacements]\n"old"="Old"\n[parakeet]\nmodel="x"\n']:
            with self.subTest(content=content), tempfile.TemporaryDirectory() as d:
                p=pathlib.Path(d)/'config.toml'; p.write_text(content)
                with patch.object(b, 'run', return_value=SimpleNamespace(returncode=1,stdout='')):
                    r=b.mutate(dict(action='save', revision=b.snapshot(p)['revision'], source='omar key', target='Omarchy'),p)
                    self.assertTrue(r['ok']); self.assertIn('Omarchy',p.read_text())
                    self.assertTrue(list(p.parent.glob('*.bak.*')))
                    r=b.mutate(dict(action='save', revision=r['revision'], old='omar key',source='oh marky',target='Omarchy'),p)
                    r=b.mutate(dict(action='delete',revision=r['revision'],old='oh marky'),p)
                    self.assertEqual(b.tomllib.loads(p.read_text()).get('text',{}).get('replacements',{}),b.tomllib.loads(content).get('text',{}).get('replacements',{}))
                    if '# keep' in content: self.assertIn('# keep',p.read_text())
    def test_conflicts_duplicates_and_busy(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'config.toml'; p.write_text('[text.replacements]\n"omar key"="Omarchy"\n')
            raw=p.read_bytes(); rev=b.snapshot(p)['revision']
            with patch.object(b,'run',return_value=SimpleNamespace(returncode=1,stdout='')):
                for request in [dict(action='save',revision='stale',source='new',target='New'),dict(action='save',revision=rev,source='OMAR KEY',target='x'),dict(action='save',revision=rev,source='',target='x')]:
                    with self.assertRaises(ValueError): b.mutate(request,p)
                    self.assertEqual(p.read_bytes(),raw)
            with patch.object(b,'run',return_value=SimpleNamespace(returncode=0,stdout='recording')):
                with self.assertRaises(ValueError): b.mutate(dict(action='save',revision=rev,source='new',target='New'),p)
                self.assertEqual(p.read_bytes(),raw)
if __name__=='__main__': unittest.main()
