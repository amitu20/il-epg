#!/usr/bin/env python3
"""Build from this Mac without resetting or modifying the working checkout."""
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

STATE = Path.home() / 'Library/Application Support/il-epg'
FILES = ['epg.xml', 'epg.xml.gz', 'coverage.json']


def run(*args, cwd=None, timeout=180):
    return subprocess.run(args, cwd=cwd, check=True, timeout=timeout)


def main():
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / 'update.lock').open('w') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        stamp = STATE / 'last_success'
        if stamp.exists() and time.time() - stamp.stat().st_mtime < 4 * 3600:
            print('Successful update less than four hours ago; skipping.', flush=True)
            return
        print(time.strftime('Starting guide update %Y-%m-%d %H:%M:%S'), flush=True)
        with tempfile.TemporaryDirectory(prefix='build-', dir=STATE) as folder:
            run('git', 'clone', '--depth=1', 'https://github.com/amitu20/il-epg.git', folder)
            run(sys.executable, 'build_epg.py', cwd=folder, timeout=1500)
            summary = json.loads((Path(folder) / 'coverage.json').read_text())['summary']
            if not summary['per_source'].get('freetv'):
                raise RuntimeError('FreeTV unavailable from Mac; retaining published guide and retrying next hour')
            run(sys.executable, 'check_health.py', '--require-freetv', cwd=folder)
            run('git', 'config', 'user.name', 'epg-bot', cwd=folder)
            run('git', 'config', 'user.email', 'epg-bot@users.noreply.github.com', cwd=folder)
            run('git', 'add', *FILES, cwd=folder)
            if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=folder).returncode:
                run('git', 'commit', '-m', 'Update EPG (from Mac)', cwd=folder)
                # Do not force-push or resolve concurrent publication conflicts silently.
                run('git', 'push', 'origin', 'HEAD:main', cwd=folder)
            stamp.write_text(json.dumps(summary))
            print('Guide published and validated.', flush=True)


if __name__ == '__main__':
    main()
