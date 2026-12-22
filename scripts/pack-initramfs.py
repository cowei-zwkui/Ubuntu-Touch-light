#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Pack a private rescue tree as reproducible root-owned newc/gzip."""
import argparse
import gzip
import os
import stat
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('root', type=Path)
p.add_argument('output', type=Path)
a = p.parse_args()
root = a.root.resolve()
out = a.output.resolve()
if not root.is_dir() or not (root / 'init').is_file():
    p.error('Input must be a prepared initramfs tree with /init')
if out.is_relative_to(root) or out.exists():
    p.error('Output must be outside the tree and must not already exist')
data = bytearray()
ino = 0

def record(name, mode, content=b'', nlink=1, major=0, minor=0):
    global ino
    ino += 1
    encoded = name.encode() + b'\0'
    fields = [ino, mode, 0, 0, nlink, 0, len(content), 0, 0, major, minor, len(encoded), 0]
    data.extend(b'070701' + ''.join(f'{v:08x}' for v in fields).encode())
    data.extend(encoded)
    data.extend(b'\0' * (-len(data) % 4))
    data.extend(content)
    data.extend(b'\0' * (-len(data) % 4))

for f in sorted(root.rglob('*')):
    name = f.relative_to(root).as_posix()
    if name in {'dev/console', 'dev/null'}:
        continue
    s = f.lstat()
    mode = s.st_mode & ~0o022
    if stat.S_ISREG(mode):
        record(name, mode, f.read_bytes())
    elif stat.S_ISLNK(mode):
        record(name, mode, os.readlink(f).encode())
    elif stat.S_ISDIR(mode):
        record(name, mode, nlink=2)
    elif stat.S_ISCHR(mode) or stat.S_ISBLK(mode):
        record(name, mode, major=os.major(s.st_rdev), minor=os.minor(s.st_rdev))
    else:
        p.error(f'Unsupported inode: {name}')
record('dev/console', stat.S_IFCHR | 0o600, major=5, minor=1)
record('dev/null', stat.S_IFCHR | 0o666, major=1, minor=3)
record('TRAILER!!!', 0)
out.parent.mkdir(parents=True, exist_ok=True)
out.write_bytes(gzip.compress(data, compresslevel=6, mtime=0))
out.chmod(0o600)
print(f'{out}: {len(data)} bytes unpacked; {out.stat().st_size} bytes compressed; private output')
