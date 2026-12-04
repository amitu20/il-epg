#!/usr/bin/env python3
"""Fail visibly when published guide coverage or freshness is degraded."""
import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import xml.etree.ElementTree as ET


def check(folder, require_freetv=False):
    now = datetime.now(timezone.utc)
    summary = json.loads((folder / 'coverage.json').read_text())['summary']
    generated = datetime.strptime(summary['generated'], '%Y-%m-%d %H:%M UTC').replace(tzinfo=timezone.utc)
    errors = []
    if now - generated > timedelta(hours=12):
        errors.append('Guide generation is more than 12 hours old')
    root = ET.parse(folder / 'epg.xml').getroot()
    future = {p.get('channel') for p in root.findall('programme')
              if datetime.strptime(p.get('stop'), '%Y%m%d%H%M%S %z') > now + timedelta(hours=24)}
    if len(future) < 185:
        errors.append(f'Only {len(future)} channels have listings beyond the next 24 hours (minimum 185)')
    if require_freetv and not summary['per_source'].get('freetv'):
        errors.append('FreeTV supplied no programmes')
    print(f"Guide: {summary['matched']}/{summary['channels_total']} channels; {len(future)} extend beyond 24h")
    for error in errors:
        print('::error::' + error)
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--require-freetv', action='store_true')
    parser.add_argument('--directory', type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    raise SystemExit(bool(check(args.directory, args.require_freetv)))
