#!/usr/bin/env python3
"""Small JSON bridge for the Omarchy Voxtype replacement editor."""
import copy
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib
sys.path.insert(0, str(Path(__file__).parent / 'vendor'))
import tomlkit

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'voxtype/config.toml'

def run(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=20)

def revision(raw):
    return hashlib.sha256(raw).hexdigest()

def load(path=CONFIG):
    raw = path.read_bytes()
    doc = tomlkit.parse(raw.decode())
    replacements = doc.get('text', {}).get('replacements', {})
    if not isinstance(replacements, dict) or any(not isinstance(v, str) for v in replacements.values()):
        raise ValueError('The replacements table must contain text values.')
    return raw, doc, replacements

def snapshot(path=CONFIG):
    raw, _, replacements = load(path)
    return dict(ok=True, revision=revision(raw), rows=[dict(source=k, target=v) for k, v in sorted(replacements.items(), key=lambda item: item[0].casefold())])

def mutate(request, path=CONFIG):
    with path.with_suffix('.replacements.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        raw, doc, replacements = load(path)
        if request.get('revision') != revision(raw):
            raise ValueError('Config changed elsewhere. Click Reload before editing again.')
        active = run('systemctl', '--user', 'is-active', 'voxtype.service').returncode == 0
        if active and run('voxtype', 'status').stdout.strip().lower() != 'idle':
            raise ValueError('Voxtype is busy. Finish recording/transcription, then try again.')
        expected = copy.deepcopy(tomllib.loads(raw.decode()))
        updated = dict(replacements)
        old = request.get('old', '')
        if old and old not in updated:
            raise ValueError('This replacement no longer exists. Click Reload.')
        if request['action'] == 'delete':
            if not old:
                raise ValueError('Select a replacement to delete.')
            del updated[old]
        else:
            source, target = request.get('source', '').strip(), request.get('target', '').strip()
            if not source or not target:
                raise ValueError('Enter both the misheard phrase and its replacement.')
            if any(k.casefold() == source.casefold() and k != old for k in updated):
                raise ValueError('That phrase already exists (matching ignores case). Select it to edit.')
            if old:
                del updated[old]
            updated[source] = target
        if 'text' not in doc:
            doc['text'] = tomlkit.table()
        if 'replacements' not in doc['text']:
            doc['text']['replacements'] = tomlkit.table()
        table = doc['text']['replacements']
        for k in list(table):
            if k not in updated:
                del table[k]
        for k, v in updated.items():
            table[k] = v
        output = tomlkit.dumps(doc).encode()
        expected.setdefault('text', {})['replacements'] = updated
        if tomllib.loads(output.decode()) != expected:
            raise ValueError('Validation failed; config was not changed.')
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        backup = path.with_name(path.name + '.bak.' + stamp)
        backup.write_bytes(raw)
        backup.chmod(0o600)
        fd, tmp = tempfile.mkstemp(prefix='.replacements-', dir=path.parent)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(output)
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(tmp, path.stat().st_mode & 0o777)
            if path.read_bytes() != raw:
                raise ValueError('Config changed during save; reload and try again.')
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        message = 'Saved. Voxtype will use these rules when it starts.'
        if active:
            result = run('systemctl', '--user', 'restart', 'voxtype.service')
            if result.returncode:
                message = 'Saved, but Voxtype could not restart. Run: systemctl --user restart voxtype'
            else:
                message = 'Saved and applied to Voxtype.'
        return dict(snapshot(path), message=message)

def main():
    try:
        request = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {'action': 'load'}
        if request['action'] not in ('load', 'save', 'delete'):
            raise ValueError('Unknown action')
        result = snapshot() if request['action'] == 'load' else mutate(request)
    except Exception as error:
        result = dict(ok=False, message=str(error))
    print(json.dumps(result))

if __name__ == '__main__':
    main()
