#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Apply the tested phone UI patch to exactly the recorded Lomiri QML files."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

p = argparse.ArgumentParser(description=__doc__)
variants = p.add_mutually_exclusive_group()
variants.add_argument('--gestures', action='store_true',
               help='Apply short gestures after the base phone layout patch')
variants.add_argument('--statusbar', action='store_true',
               help='Apply smaller status text and a transparent collapsed bar last')
variants.add_argument('--statusbar-context', action='store_true',
               help='After gestures and statusbar, restrict transparency to home and sync drawer frames')
variants.add_argument('--spread-stack', action='store_true',
               help='After short gestures, use centered overlapping recent-app cards')
p.add_argument('root', type=Path, help='Absolute Ubuntu Touch root directory')
a = p.parse_args()
if not a.root.is_absolute():
    p.error('Root must be absolute')
root = a.root.resolve(strict=True)
release = (root / 'etc/os-release').resolve(strict=True)
if not release.is_relative_to(root) or 'VARIANT_ID=touch' not in release.read_text():
    p.error('Target must be an Ubuntu Touch root')
repo = Path(__file__).resolve().parent.parent
variant = ('spread-stack' if a.spread_stack else 'statusbar-context' if a.statusbar_context else 'statusbar-style' if a.statusbar
           else 'short-gestures' if a.gestures else 'phone-layout')
patch_name = 'lomiri-' + variant + '.patch'
label = variant.replace('-', ' ').capitalize()
records = json.loads((repo / 'metadata' / (variant + '.json')).read_text())
states = []
for record in records:
    file = (root / record['path']).resolve(strict=True)
    if not file.is_relative_to(root):
        p.error('QML target escapes root')
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    if digest == record['after_sha256']:
        states.append('after')
    elif digest == record['before_sha256']:
        states.append('before')
    else:
        p.error(f"Unrecognized QML version: {record['path']}; review before patching")
if all(state == 'after' for state in states):
    print(f'{label} already applied.')
elif all(state == 'before' for state in states):
    if shutil.which('patch') is None:
        p.error('GNU patch is required; prepare the files on a host with patch installed')
    backup = (root / ('var/backups/light-' + variant + '-original.tar.gz')).resolve()
    if not backup.is_relative_to(root):
        p.error('Backup path escapes root')
    backup.parent.mkdir(parents=True, exist_ok=True)
    if backup.exists():
        p.error(f'Backup already exists: {backup}; review it before applying again')
    with tarfile.open(backup, 'w:gz') as archive:
        for record in records:
            archive.add(root / record['path'], arcname=record['path'])
    backup.chmod(0o600)
    subprocess.run(['patch', '--batch', '--forward', '-p1', '-d', str(root),
                    '-i', str(repo / 'patches' / patch_name)], check=True)
    for record in records:
        if hashlib.sha256((root / record['path']).read_bytes()).hexdigest() != record['after_sha256']:
            raise SystemExit('Patched QML hash mismatch; restore the backup before restarting Lomiri')
    print(f'{label} applied. Backup: {backup}')
else:
    p.error('Mixed QML patch state; restore the saved originals before applying')
