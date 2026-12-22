#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Prepare the pinned ARM64 mobile browser in build/, without installing it."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request

repo = Path(__file__).resolve().parent.parent
cache = repo / 'downloads/angelfish-runtime'
runtime = repo / 'build/angelfish-runtime'
cache.mkdir(parents=True, exist_ok=True)
runtime.mkdir(parents=True, exist_ok=True)
plan = json.loads((repo / 'metadata/angelfish-qt6-runtime.json').read_text())


def fetch(item):
    path = cache / (item['Package'] + '.deb')
    if not path.exists():
        with urllib.request.urlopen(item['URL'], timeout=60) as response:
            data = response.read()
        if len(data) != int(item['Size']) or hashlib.sha256(data).hexdigest() != item['SHA256']:
            raise ValueError('Download verification failed: ' + item['Package'])
        temporary = path.with_suffix('.part')
        temporary.write_bytes(data)
        temporary.replace(path)
    data = path.read_bytes()
    if len(data) != int(item['Size']) or hashlib.sha256(data).hexdigest() != item['SHA256']:
        raise ValueError('Cached package verification failed: ' + str(path))
    return path


with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    packages = list(pool.map(fetch, plan['packages']))
for package in packages:
    subprocess.run(['dpkg-deb', '-x', str(package), str(runtime)], check=True)
print('Verified and extracted', len(packages), 'packages into', runtime)
print('No global package installation or phone connection performed.')
