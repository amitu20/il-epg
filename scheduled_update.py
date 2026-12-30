#!/usr/bin/env python3
"""Build from this Mac without resetting or modifying the working checkout."""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

STATE = Path.home() / 'Library/Application Support/il-epg'
FILES = ['epg.xml', 'epg.xml.gz', 'coverage.json']
OWNER = 'amitu20'


def run(*args, cwd=None, timeout=180):
    return subprocess.run(args, cwd=cwd, check=True, timeout=timeout)


def future_channels(folder):
    """Number of channels in the folder's guide with listings beyond the next 24 hours."""
    limit = datetime.now(timezone.utc) + timedelta(hours=24)
    try:
        root = ET.parse(Path(folder) / 'epg.xml').getroot()
    except (OSError, ET.ParseError):
        return 0
    return len({p.get('channel') for p in root.findall('programme')
                if datetime.strptime(p.get('stop'), '%Y%m%d%H%M%S %z') > limit})


def push(folder):
    """Push as the repository owner, whichever gh account happens to be active."""
    token = subprocess.run(['gh', 'auth', 'token', '--user', OWNER], check=True, timeout=30,
                           capture_output=True, text=True).stdout.strip()
    helper = f'!f() {{ echo username={OWNER}; echo "password=$EPG_PUSH_TOKEN"; }}; f'
    key = 'credential.https://github.com.helper'
    subprocess.run(['git', '-c', f'{key}=', '-c', f'{key}={helper}', 'push', 'origin', 'HEAD:main'],
                   cwd=folder, check=True, timeout=180, env={**os.environ, 'EPG_PUSH_TOKEN': token})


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
            before = future_channels(folder)
            run(sys.executable, 'build_epg.py', cwd=folder, timeout=1500)
            summary = json.loads((Path(folder) / 'coverage.json').read_text())['summary']
            if not summary['per_source'].get('freetv'):
                raise RuntimeError('FreeTV unavailable from Mac; retaining published guide and retrying next hour')
            healthy = not subprocess.run([sys.executable, 'check_health.py', '--require-freetv'],
                                         cwd=folder, timeout=180).returncode
            after = future_channels(folder)
            if not healthy:
                # A degraded build is still published when it beats what is live; it is retried next hour.
                if after <= before:
                    raise RuntimeError(f'Degraded build ({after} channels beyond 24h) is no better than the '
                                       f'published guide ({before}); retaining it and retrying next hour')
                print(f'Degraded build improves the published guide ({before} -> {after}); publishing.', flush=True)
            run('git', 'config', 'user.name', 'epg-bot', cwd=folder)
            run('git', 'config', 'user.email', 'epg-bot@users.noreply.github.com', cwd=folder)
            run('git', 'add', *FILES, cwd=folder)
            if subprocess.run(['git', 'diff', '--cached', '--quiet'], cwd=folder).returncode:
                run('git', 'commit', '-m', 'Update EPG (from Mac)', cwd=folder)
                # Do not force-push or resolve concurrent publication conflicts silently.
                push(folder)
            if healthy:
                stamp.write_text(json.dumps(summary))
                print('Guide published and validated.', flush=True)
            else:
                print('Degraded guide published; will retry next hour.', flush=True)


if __name__ == '__main__':
    main()
