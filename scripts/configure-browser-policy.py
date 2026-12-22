#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Enable Morph's local AppArmor include without changing other app policies."""
import argparse
import os
from pathlib import Path
import stat
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('root', type=Path, help='Absolute Ubuntu Touch root directory')
parser.add_argument('--reload', action='store_true', help='Reload only the Morph profile on the live phone')
args = parser.parse_args()
if not args.root.is_absolute():
    parser.error('Root must be absolute')
root = args.root.resolve(strict=True)
release = (root / 'etc/os-release').resolve(strict=True)
if not release.is_relative_to(root) or 'VARIANT_ID=touch' not in release.read_text():
    parser.error('Target must be an Ubuntu Touch root')
profile = (root / 'etc/apparmor.d/usr.bin.morph-browser').resolve(strict=True)
if not profile.is_relative_to(root):
    parser.error('Profile escapes target root')
text = profile.read_text()
include = '  #include if exists <local/usr.bin.morph-browser>\n'
anchor = '  #include <abstractions/base>\n'
if 'profile "morph-browser" "/usr/bin/morph-browser"' not in text or anchor not in text:
    parser.error('Unexpected Morph policy layout; review before changing')
if include not in text:
    mode = stat.S_IMODE(profile.stat().st_mode)
    with tempfile.NamedTemporaryFile(mode='w', dir=profile.parent, prefix='.light-morph-', delete=False) as output:
        staging = Path(output.name)
        try:
            output.write(text.replace(anchor, anchor + include, 1))
            output.flush()
            os.fsync(output.fileno())
            staging.chmod(mode)
            os.replace(staging, profile)
        finally:
            staging.unlink(missing_ok=True)
if args.reload:
    if root != Path('/') or os.geteuid() != 0:
        parser.error('Reload is only allowed as root on the live phone')
    subprocess.run(['apparmor_parser', '-r', str(profile)], check=True)
print('Morph local policy include configured:', profile)
