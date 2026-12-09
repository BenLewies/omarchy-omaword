#!/usr/bin/env python3
"""Optional, conflict-aware shortcut setup for Omarchy's Lua configuration."""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

START = '-- BEGIN OmaWord recommended shortcuts\n'
END = '-- END OmaWord recommended shortcuts\n'
PHRASES = '''do
  local ignore = hl.bind("I", function()
    hl.exec_cmd("omarchy-shell bjl.omaword-tabs ignore")
  end, { description = "OmaWord ignore list (hold F10 + I)", dont_inhibit = true, allow_input_capture = true })
  ignore:set_enabled(false)
  local timeout = hl.timer(function() ignore:set_enabled(false) end,
    { timeout = 5000, type = "oneshot" })
  timeout:set_enabled(false)
  hl.bind("F10", function()
    ignore:set_enabled(true)
    timeout:set_timeout(5000)
    timeout:set_enabled(true)
    hl.exec_cmd("omarchy-shell bjl.omaword-tabs replacements")
  end, { description = "OmaWord phrases", dont_inhibit = true, allow_input_capture = true })
  hl.bind("F10", function()
    ignore:set_enabled(false)
    timeout:set_enabled(false)
  end, { release = true, dont_inhibit = true, allow_input_capture = true })
end
'''
GROUPS = [
    ('F9 held — push-to-talk', [(0, 'F9', 75)],
     'o.bind_hold("F9", "Start dictation (push-to-talk)", "omarchy-dictation start", "Stop dictation (push-to-talk)", "omarchy-dictation stop")\n', True),
    ('Super+Ctrl+X — toggle dictation', [(68, 'X', 53)],
     'o.bind("SUPER + CTRL + X", "Toggle dictation", "omarchy-dictation toggle")\n', True),
    ('F10 — phrases; hold F10 + I — Ignore list', [(0, 'F10', 76), (0, 'I', 31)], PHRASES, False),
]


def run(*args):
    p = subprocess.run(args, capture_output=True, text=True, timeout=15)
    if p.returncode:
        raise RuntimeError(f'{args[0]} failed: {p.stderr.strip() or p.stdout.strip()}')
    return p.stdout


def active_binds():
    data = json.loads(run('hyprctl', '-j', 'binds'))
    if not isinstance(data, list) or any(not isinstance(b, dict) or
            not isinstance(b.get('modmask'), int) or not isinstance(b.get('key'), str)
            or not isinstance(b.get('keycode', 0), int) for b in data):
        raise RuntimeError('Could not read active shortcuts safely; nothing changed.')
    return data


def conflicts(binds, keys):
    return [b for b in binds for mask, name, code in keys
            if b['modmask'] == mask and
            (b['key'].upper() in (name, f'CODE:{code}') or b.get('keycode') == code)]


def plan(binds, has_dictation):
    result = []
    for label, keys, lua, dictation in GROUPS:
        clash = conflicts(binds, keys)
        reason = 'already assigned' if clash else 'omarchy-dictation is not installed' if dictation and not has_dictation else ''
        result.append(dict(label=label, keys=keys, lua=lua, reason=reason))
    return result


def atomic_write(path, content, mode):
    fd, name = tempfile.mkstemp(prefix='.omaword-shortcuts-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def apply(path, original, updated):
    with path.with_name(".omaword-shortcuts.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _apply(path, original, updated)


def _apply(path, original, updated):
    if path.is_symlink() or path.read_text() != original:
        raise RuntimeError('Shortcut configuration changed. Run setup again; nothing changed.')
    mode = path.stat().st_mode & 0o777
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup = path.with_name(path.name + '.omaword-backup-' + stamp)
    with backup.open('x') as f:
        os.chmod(backup, 0o600)
        f.write(original)
    atomic_write(path, updated, mode)
    try:
        run('hyprctl', 'reload')
        if run('hyprctl', 'configerrors').strip():
            raise RuntimeError('Hyprland reported configuration errors.')
    except Exception as error:
        if path.read_text() == updated:
            atomic_write(path, original, mode)
            run('hyprctl', 'reload')
            remaining = run('hyprctl', 'configerrors').strip()
            raise RuntimeError(f'Setup failed; original configuration restored. {error}' +
                               (' Existing configuration errors remain.' if remaining else '')) from error
        raise RuntimeError(f'Configuration changed during setup. Restore manually from {backup}.') from error
    return backup


def remove_block(text):
    if text.count(START) != 1 or text.count(END) != 1:
        raise RuntimeError('No unique OmaWord shortcut block found; nothing changed.')
    a = text.index(START)
    b = text.index(END, a) + len(END)
    block = text[a + len(START):b - len(END)]
    # Only remove a block produced by this version, never unknown user edits.
    possibilities = [''.join(g[2] for i, g in enumerate(GROUPS) if bits & (1 << i)) for bits in range(1, 8)]
    if block not in possibilities:
        raise RuntimeError('OmaWord shortcuts were edited; remove the marked block manually.')
    return text[:a] + text[b:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--remove', action='store_true', help='remove only the managed shortcut block')
    parser.add_argument('--check', action='store_true', help='preview availability without changes')
    args = parser.parse_args()
    path = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'hypr/bindings.lua'
    if path.is_symlink() or not path.is_file() or not path.with_name('hyprland.lua').is_file():
        raise RuntimeError('Setup requires Omarchy’s Lua Hyprland configuration. Nothing changed.')
    original = path.read_text()
    if START in original and not args.remove:
        print('OmaWord shortcuts are already configured. No changes needed.')
        return
    if run('hyprctl', 'configerrors').strip():
        raise RuntimeError('Resolve existing Hyprland configuration errors before setup.')
    binds = active_binds()
    choices = plan(binds, shutil.which('omarchy-dictation') is not None)
    print('\nOmaWord · Set up recommended shortcuts\n')
    for item in choices:
        print(f"  {item['label']}: {item['reason'] or 'available'}")
    print('\nExisting shortcuts are kept. Conflicting shortcut groups are skipped.\n')
    if args.check:
        return
    if not sys.stdin.isatty():
        raise RuntimeError('Open setup in a terminal to review and confirm the changes.')
    if args.remove:
        updated = remove_block(original)
        question = 'Remove the OmaWord shortcut block? [y/N] '
    else:
        selected = [i for i in choices if not i['reason']]
        if not selected:
            print('No free recommended shortcuts to add. Nothing changed.')
            return
        updated = original + ('\n' if not original.endswith('\n') else '') + START + ''.join(i['lua'] for i in selected) + END
        question = 'Add the available shortcuts shown above? [y/N] '
    if input(question).strip().lower() not in ('y', 'yes'):
        print('Cancelled. Nothing changed.')
        return
    # Recheck live bindings after the user has reviewed the plan.
    fresh = active_binds()
    if not args.remove and any(conflicts(fresh, i['keys']) for i in selected):
        raise RuntimeError('Shortcuts changed during review. Run setup again; nothing changed.')
    backup = apply(path, original, updated)
    print(f'Done. Configuration checked. Backup: {backup}')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'Could not finish setup: {error}', file=sys.stderr)
        sys.exit(1)
    finally:
        if sys.stdin.isatty():
            try:
                input('\nPress Enter to close…')
            except (EOFError, KeyboardInterrupt):
                pass
