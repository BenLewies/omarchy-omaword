"""Repository checks; use omarchy plugin validate for the shell's own validation."""
import json
from pathlib import Path
root = Path(__file__).resolve().parents[1]
m = json.loads((root / 'manifest.json').read_text())
assert m['schemaVersion'] == 1
assert m['id'] == 'bjl.voxtype-replacements'
assert not m['id'].startswith('omarchy.')
assert m['license'] == 'MIT'
for name in ['README.md', 'LICENSE', 'SECURITY.md', 'backend.py', 'postprocess.py', 'preview.png'] + list(m['entryPoints'].values()):
    path = root / name
    assert path.is_file() and not path.is_symlink(), name
for path in root.rglob('*'):
    if '.git' in path.parts:
        continue
    assert not path.is_symlink(), str(path)
print('Manifest, license, entry points and distribution files present.')
