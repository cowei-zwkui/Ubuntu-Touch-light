#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Download only the pinned generic UBports rootfs and verify size/SHA256."""
import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--output', required=True, type=Path)
a = p.parse_args()
f = json.loads((repo / 'metadata/noble-rootfs-download.json').read_text())['file']

def valid(path):
    if not path.is_file() or path.stat().st_size != f['size']:
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == f['checksum']

if a.output.exists():
    if not valid(a.output):
        p.error('Existing output does not match the pinned rootfs; it was not replaced')
else:
    temp = a.output.with_name(a.output.name + '.part')
    if temp.exists():
        p.error('A .part file already exists; inspect or move it before retrying')
    a.output.parent.mkdir(parents=True, exist_ok=True)
    url = 'https://system-image.ubports.com' + f['path']
    print('Downloading:', url, flush=True)
    with urllib.request.urlopen(url, timeout=60) as src, temp.open('xb') as dst:
        while block := src.read(1024 * 1024):
            dst.write(block)
    if not valid(temp):
        p.error('Downloaded .part failed checksum; retained for inspection')
    temp.rename(a.output)
print('Verified:', f['checksum'], a.output)
