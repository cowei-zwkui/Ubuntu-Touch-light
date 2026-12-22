#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fetch the exact Mir 53 development headers without installing ARM packages."""
import hashlib
import json
import subprocess
import urllib.request
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
out = repo / 'build/mir-sdk'
cache = repo / 'downloads/mir-sdk'
cache.mkdir(parents=True, exist_ok=True)
out.mkdir(parents=True, exist_ok=True)
for item in json.loads((repo / 'metadata/noble-mir-dev-packages.json').read_text()):
    path = cache / (item['Package'] + '.deb')
    if not path.exists():
        with urllib.request.urlopen('https://repo.ubports.com/' + item['Filename'], timeout=30) as stream:
            path.write_bytes(stream.read())
    if (path.stat().st_size != int(item['Size']) or
        hashlib.sha256(path.read_bytes()).hexdigest() != item['SHA256']):
        raise SystemExit(f'Package failed verification; retained for inspection: {path}')
    subprocess.run(['dpkg-deb', '-x', str(path), str(out)], check=True)
print('Verified Mir SDK:', out)
