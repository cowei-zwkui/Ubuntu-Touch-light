#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Remove the old Morph application after Angelfish has been deployed."""
import json
import os
from pathlib import Path
import subprocess
import tarfile

if os.geteuid() != 0 or 'VARIANT_ID=touch' not in Path('/etc/os-release').read_text():
    raise SystemExit('Run as root on the Ubuntu Touch phone only.')
if not Path('/opt/light-angelfish-qt6/usr/bin/angelfish').is_file():
    raise SystemExit('Deploy and verify Angelfish before removing Morph.')
packages = []
versions = {}
for name in ('morph-webapp-container-qt6', 'morph-browser-qt6'):
    result = subprocess.run(['dpkg-query', '-W', '-f=${Status}\t${Version}', name],
                            capture_output=True, text=True)
    if result.returncode == 0 and result.stdout.startswith('install ok installed\t'):
        packages.append(name)
        versions[name] = result.stdout.split('\t', 1)[1]
entries = [Path(path) for path in (
    '/usr/local/bin/light-morph-browser',
    '/usr/local/share/applications/morph-browser.desktop',
    '/etc/apparmor.d/local/usr.bin.morph-browser',
)]
if not packages and not any(path.exists() for path in entries):
    print('Morph application and custom launcher already removed.')
    raise SystemExit(0)
if packages:
    # Stop if other installed packages still need these; never force dependencies.
    subprocess.run(['dpkg', '--no-act', '--remove', *packages], check=True)
backup = Path('/var/backups/light-morph-removal')
backup.mkdir(mode=0o700)
(backup / 'packages.json').write_text(json.dumps(versions, indent=2) + '\n')
with tarfile.open(backup / 'custom-entry.tar.gz', 'w:gz') as archive:
    for path in entries:
        if path.exists():
            archive.add(path, arcname=str(path).lstrip('/'))
if packages:
    subprocess.run(['dpkg', '--remove', *packages], check=True)
for path in entries:
    path.unlink(missing_ok=True)
print('Removed Morph and its webapp-container executable package.')
print('Shared QML/Qt/Mesa/Vulkan libraries and user browsing data were retained.')
