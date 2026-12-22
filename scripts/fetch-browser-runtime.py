#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fetch pinned browser dependencies and prepare an isolated native Vulkan loader.

Does not install packages, connect to a phone, or change the system provider.
"""
import hashlib
import io
import json
import subprocess
import tarfile
import urllib.request
from pathlib import Path

repo = Path(__file__).resolve().parent.parent
cache = repo / 'downloads/browser-runtime'
cache.mkdir(parents=True, exist_ok=True)
for item in json.loads((repo / 'metadata/noble-browser-native-packages.json').read_text()):
    path = cache / (item['Package'] + '.deb')
    if not path.exists():
        with urllib.request.urlopen(item['URL'], timeout=30) as response:
            path.write_bytes(response.read())
    data = path.read_bytes()
    if len(data) != int(item['Size']) or hashlib.sha256(data).hexdigest() != item['SHA256']:
        raise SystemExit('Package failed verification: ' + str(path))
    print('Verified:', item['Package'], item['Version'])
    if item['Package'] == 'libvulkan1':
        payload = subprocess.check_output(['dpkg-deb', '--fsys-tarfile', str(path)])
        with tarfile.open(fileobj=io.BytesIO(payload)) as archive:
            member = archive.getmember(item['Member'])
            if not member.isfile():
                raise SystemExit('Native loader must be a regular file')
            library = archive.extractfile(member).read()
        if hashlib.sha256(library).hexdigest() != item['PayloadSHA256']:
            raise SystemExit('Native loader payload failed verification')
        output = repo / 'build/browser-native/libvulkan.so.1'
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(library)
        output.chmod(0o644)
        print('Prepared private loader:', output)
