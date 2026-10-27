#!/usr/bin/env python3
"""JSON bridge for the Omarchy Voxtype replacement editor."""
import copy
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import tomllib
sys.path.insert(0, str(Path(__file__).parent / 'vendor'))
sys.path.insert(0, str(Path(__file__).parent))
import tomlkit
from postprocess import pattern_regex

DEFAULT_IGNORE = ['um', 'umm', 'uh', 'uhh', 'erm', 'ermm']

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'voxtype/config.toml'


def run(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=20)


def wildcard_path(path):
    return path.with_name('wildcard-replacements.json')


def wildcard_data(path):
    sidecar = wildcard_path(path)
    raw = sidecar.read_bytes() if sidecar.exists() else b''
    state = json.loads(raw) if raw else {'version': 1, 'rules': {}}
    rules = state.get('rules')
    if state.get('version') != 1 or not isinstance(rules, dict) or any(not isinstance(v, str) for v in rules.values()):
        raise ValueError('Invalid wildcard replacements file.')
    for source in rules:
        pattern_regex(source)
    ignored = state.get('ignore', [])
    if not isinstance(ignored, list) or any(not isinstance(w, str) or not w.strip() or not any(c.isalnum() for c in w) for w in ignored):
        raise ValueError('Invalid ignore list.')
    if len({w.casefold() for w in ignored}) != len(ignored):
        raise ValueError('Duplicate ignore phrases.')
    return raw, state


def revision(raw, wildcard_raw=b''):
    return hashlib.sha256(raw + b'\0' + wildcard_raw).hexdigest()


def load(path=CONFIG):
    raw = path.read_bytes()
    doc = tomlkit.parse(raw.decode('utf-8'))
    replacements = doc.get('text', {}).get('replacements', {})
    if not isinstance(replacements, dict) or any(not isinstance(v, str) for v in replacements.values()):
        raise ValueError('The replacements table must contain text values.')
    return raw, doc, replacements


def hook_command(path):
    return shlex.join(['python3', '-B', str(Path(__file__).resolve().with_name('postprocess.py')), str(wildcard_path(path).resolve())])


def snapshot(path=CONFIG):
    raw, doc, replacements = load(path)
    wildcard_raw, state = wildcard_data(path)
    rows = [dict(source=k, target=v, mode='exact') for k, v in replacements.items()]
    rows += [dict(source=k, target=v, mode='wildcard') for k, v in state['rules'].items()]
    rows += [dict(source=w, target='', mode='ignore') for w in state.get('ignore', [])]
    rows.sort(key=lambda row: (row['source'].casefold(), row['mode']))
    result = dict(ok=True, revision=revision(raw, wildcard_raw), rows=rows)
    if (state['rules'] or state.get('ignore')) and doc.get('output', {}).get('post_process', {}).get('command') != hook_command(path):
        result['message'] = 'Cleanup is disconnected. Save a wildcard or ignore rule to reconnect it.'
    return result


def atomic_write(path, data, mode=0o600):
    fd, tmp = tempfile.mkstemp(prefix='.replacements-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def backup(path, raw, stamp):
    target = path.with_name(path.name + '.bak.' + stamp)
    target.write_bytes(raw)
    target.chmod(0o600)


def sync_table(table, updated):
    for key in list(table):
        if key not in updated:
            del table[key]
    for key, value in updated.items():
        table[key] = value


def mutate(request, path=CONFIG):
    with path.with_suffix('.replacements.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        raw, doc, replacements = load(path)
        wildcard_raw, state = wildcard_data(path)
        if request.get('revision') != revision(raw, wildcard_raw):
            raise ValueError('Config changed elsewhere. Click Reload before editing again.')
        active = run('systemctl', '--user', 'is-active', 'voxtype.service').returncode == 0
        if active and run('voxtype', 'status').stdout.strip().lower() != 'idle':
            raise ValueError('Voxtype is busy. Finish recording/transcription, then try again.')
        expected = copy.deepcopy(tomllib.loads(raw.decode('utf-8')))
        exact = dict(replacements)
        wildcards = dict(state['rules'])
        ignored = dict.fromkeys(state.get('ignore', []), '')
        modes = {'exact': exact, 'wildcard': wildcards, 'ignore': ignored}
        mode, old_mode = request.get('mode', 'exact'), request.get('old_mode', 'exact')
        if mode not in modes or old_mode not in modes:
            raise ValueError('Choose Exact, Wildcard, or Ignore matching.')
        old = request.get('old', '')
        if old and old not in modes[old_mode]:
            raise ValueError('This replacement no longer exists. Click Reload.')
        if request['action'] == 'seed_ignore':
            if 'ignore' not in state:
                ignored.update(dict.fromkeys(DEFAULT_IGNORE, ''))
        elif request['action'] == 'delete':
            if not old:
                raise ValueError('Select a replacement to delete.')
            del modes[old_mode][old]
        elif request['action'] == 'save':
            source, target = request.get('source', '').strip(), request.get('target', '').strip()
            if not source or (mode != 'ignore' and not target):
                raise ValueError('Enter both the misheard phrase and its replacement.')
            if mode == 'ignore':
                if not any(c.isalnum() for c in source):
                    raise ValueError('An ignored phrase must contain a letter or number.')
                target = ''
            if mode == 'wildcard':
                pattern_regex(source)
            if any(k.casefold() == source.casefold() and (k != old or mode != old_mode) for k in modes[mode]):
                raise ValueError('That phrase already exists in this mode. Select it to edit.')
            if old:
                del modes[old_mode][old]
            modes[mode][source] = target
        else:
            raise ValueError('Unknown action')
        if exact != dict(replacements):
            if 'text' not in doc:
                doc['text'] = tomlkit.table()
            if 'replacements' not in doc['text']:
                doc['text']['replacements'] = tomlkit.table()
            sync_table(doc['text']['replacements'], exact)
            expected.setdefault('text', {})['replacements'] = exact
        command = hook_command(path)
        current_hook = doc.get('output', {}).get('post_process', {}).get('command')
        if wildcards or ignored:
            if current_hook != command:
                if current_hook and 'postprocess.py' in current_hook and 'wildcard-replacements.json' in current_hook:
                    raise ValueError('An older wildcard hook is configured. Restore its original command before reconnecting.')
                state['previous_command'] = str(current_hook) if current_hook is not None else None
                state['timeout_ms'] = int(doc.get('output', {}).get('post_process', {}).get('timeout_ms', 30000))
                if 'output' not in doc:
                    doc['output'] = tomlkit.table()
                if 'post_process' not in doc['output']:
                    doc['output']['post_process'] = tomlkit.table()
                doc['output']['post_process']['command'] = command
                expected.setdefault('output', {}).setdefault('post_process', {})['command'] = command
        elif current_hook == command:
            previous = state.get('previous_command')
            post = doc['output']['post_process']
            expected_post = expected['output']['post_process']
            if previous is None:
                del post['command']
                del expected_post['command']
            else:
                post['command'] = previous
                expected_post['command'] = previous
        state['rules'] = wildcards
        if ignored or 'ignore' in state or request['action'] == 'seed_ignore':
            state['ignore'] = list(ignored)
        output = tomlkit.dumps(doc).encode('utf-8')
        if tomllib.loads(output.decode('utf-8')) != expected:
            raise ValueError('Validation failed; config was not changed.')
        state_output = (json.dumps(state, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        state_changed = state != json.loads(wildcard_raw or b'{"version":1,"rules":{}}')
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        backup(path, raw, stamp)
        if state_changed and wildcard_raw:
            backup(wildcard_path(path), wildcard_raw, stamp)
        if path.read_bytes() != raw or wildcard_data(path)[0] != wildcard_raw:
            raise ValueError('Config changed during save; reload and try again.')
        # Publish the rules before enabling the hook, and roll them back on write failure.
        if state_changed:
            atomic_write(wildcard_path(path), state_output)
        try:
            atomic_write(path, output, path.stat().st_mode & 0o777)
        except Exception:
            if state_changed:
                if wildcard_raw:
                    atomic_write(wildcard_path(path), wildcard_raw)
                else:
                    wildcard_path(path).unlink(missing_ok=True)
            raise
        message = 'Saved. Voxtype will use these rules when it starts.'
        if active:
            try:
                result = run('systemctl', '--user', 'restart', 'voxtype.service')
                applied = result.returncode == 0
            except subprocess.TimeoutExpired:
                applied = False
            message = 'Saved and applied to Voxtype.' if applied else 'Saved, but Voxtype could not restart. Run: systemctl --user restart voxtype'
        return dict(snapshot(path), message=message)


def main():
    try:
        request = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {'action': 'load'}
        result = snapshot() if request['action'] == 'load' else mutate(request)
    except Exception as error:
        result = dict(ok=False, message=str(error))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
