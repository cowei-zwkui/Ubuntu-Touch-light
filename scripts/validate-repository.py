#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Validate published hashes, DT table format and obvious credential exclusions."""
import ast
import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
errors = []
for name, info in json.loads((repo / 'artifacts/manifest.json').read_text()).items():
    data = (repo / 'artifacts' / name).read_bytes()
    if len(data) != info['bytes'] or hashlib.sha256(data).hexdigest() != info['sha256']:
        errors.append(f'Artifact mismatch: {name}')
raw = (repo / 'artifacts/mt6833-msdc-alias.dtb').read_bytes()
dt = (repo / 'artifacts/mt6833-msdc-alias-wrapped.dtb').read_bytes()
if struct.unpack('>10I', dt[:40]) != (0xd7b7ab1e, len(dt), 32, 32, 1, 32, 2048, 0, len(raw), 64):
    errors.append('Incorrect Android DT table header')
if dt[64:] != raw:
    errors.append('DT table payload mismatch')
for f in repo.rglob('*'):
    if any(part in {'.git', 'build', 'dist', 'downloads', 'private', '__pycache__'} for part in f.relative_to(repo).parts):
        continue
    if not f.is_file():
        continue
    rel = str(f.relative_to(repo))
    if f.name in {'authorized_keys', 'id_ed25519', 'known_hosts', 'shadow', 'machine-id'} or re.fullmatch(r'ssh_host_.*_key(?:\.pub)?', f.name):
        errors.append(f'Private device file: {rel}')
    if f.suffix in {'.img', '.raw', '.core'}:
        errors.append(f'Unreviewed device image: {rel}')
    data = f.read_bytes()
    if re.search(rb'-----BEGIN (?:OPENSSH|RSA|EC|DSA|) ?PRIVATE' + rb' KEY-----', data):
        errors.append(f'Private key content: {rel}')
    if re.search(rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,})', data):
        errors.append(f'GitHub credential content: {rel}')
    if f.suffix == '.py' or data.startswith(b'#!/usr/bin/env python3'):
        ast.parse(data, filename=rel)
    if f.suffix == '.sh':
        subprocess.run(['bash', '-n', str(f)], check=True)
    if f.suffix == '.md':
        for link in re.findall(r'\]\(([^)]+)\)', data.decode()):
            if '://' not in link and not link.startswith('#') and not (f.parent / link.split('#')[0]).exists():
                errors.append(f'Broken local link: {rel} -> {link}')
for f in [repo / 'rootfs/overlay/usr/local/sbin/light-usb-setup', repo / 'rootfs/overlay/usr/local/sbin/light-usb-gadget', repo / 'initramfs/init']:
    if not f.stat().st_mode & 0o111:
        errors.append(f'Lost executable mode: {f.relative_to(repo)}')
if errors:
    raise SystemExit('\n'.join(errors))
print('OK: artifact hashes, DT table, source syntax, local links and credential exclusions')
