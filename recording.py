"""Recording countdown and guarded duration changes for OmaWord."""
import datetime
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import tomllib

CONFIG = Path(os.environ.get('XDG_CONFIG_HOME', str(Path.home() / '.config'))) / 'voxtype/config.toml'
RUNTIME = Path(os.environ.get('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}'))

def snapshot(config=CONFIG, runtime=RUNTIME, now=None):
    doc = tomllib.loads(config.read_text())
    limit = int(doc.get('audio', {}).get('max_duration_secs', 60))
    location = doc.get('state_file', 'auto')
    state_path = runtime / 'voxtype/state' if location == 'auto' else Path(location)
    state, started = 'stopped', 0
    try:
        with state_path.open() as stream:
            state = stream.read(128).strip()
            started = os.fstat(stream.fileno()).st_mtime
    except OSError:
        pass
    remaining = max(0, math.ceil(limit - max(0, (time.time() if now is None else now) - started)))
    return dict(state=state, limit=limit, remaining=remaining if state == 'recording' else limit)

def run(*args):
    return subprocess.run(args, capture_output=True, text=True, timeout=30)

def save(value, expected):
    seconds = int(value)
    if not 5 <= seconds <= 3600:
        raise ValueError('Choose 5 to 3600 seconds.')
    with CONFIG.with_suffix('.replacements.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        current = snapshot()
        if current['limit'] != int(expected):
            raise ValueError('The limit changed elsewhere. Try again with the refreshed value.')
        active = run('systemctl', '--user', 'is-active', 'voxtype.service').returncode == 0
        if active and run('voxtype', 'status').stdout.strip() != 'idle':
            raise ValueError('Finish recording and transcription before applying a new limit.')
        backup = CONFIG.with_name(CONFIG.name + '.bak.countdown.' + datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        backup.write_bytes(CONFIG.read_bytes())
        backup.chmod(0o600)
        result = run('voxtype', 'config', 'set', 'audio.max_duration_secs', str(seconds))
        if result.returncode:
            raise ValueError(result.stderr.strip() or 'Could not save recording limit.')
        if active and run('systemctl', '--user', 'restart', 'voxtype.service').returncode:
            raise ValueError('Limit saved, but restart failed. Restart the Voxtype service before recording.')
        return dict(ok=True, message=f'Limit set to {seconds} seconds.' + ('' if active else ' Applies when Voxtype starts.'))

def locate_overlay(layers, monitors):
    origins = {m['name']: (m['x'], m['y']) for m in monitors}
    for name, output in layers.items():
        for surfaces in output.get('levels', {}).values():
            for surface in surfaces:
                if surface.get('namespace', '').startswith('voxtype-osd') and surface.get('alpha', 1) > 0 and surface.get('w', 0) > 0:
                    x, y = origins.get(name, (0, 0))
                    return dict(screen=name, x=surface['x'] - x, y=surface['y'] - y, width=surface['w'])
    return None


def overlay_geometry():
    try:
        layers = subprocess.run(['hyprctl', 'layers', '-j'], capture_output=True, text=True, timeout=1, check=True)
        monitors = subprocess.run(['hyprctl', 'monitors', '-j'], capture_output=True, text=True, timeout=1, check=True)
        return locate_overlay(json.loads(layers.stdout), json.loads(monitors.stdout))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
        return None


def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'set':
        try:
            result = save(sys.argv[2], sys.argv[3])
        except Exception as error:
            result = dict(ok=False, message=str(error))
        print(json.dumps(result), flush=True)
        return
    while True:
        try:
            result = snapshot()
            result["overlay"] = overlay_geometry() if result["state"] == "recording" else None
        except Exception:
            result = dict(state='unavailable', limit=60, remaining=60)
        print(json.dumps(result), flush=True)
        time.sleep(0.25)

if __name__ == '__main__':
    main()
