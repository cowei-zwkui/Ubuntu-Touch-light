#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Assemble a local light boot image. Does not access or flash a phone."""
import argparse
import hashlib
import struct
import subprocess
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
for name in ['kernel', 'dtb', 'ramdisk', 'output']:
    p.add_argument('--' + name, required=True, type=Path)
p.add_argument('--trial', action='store_true', help='Enable the initramfs 120-second userspace watchdog')
a = p.parse_args()
for f in [a.kernel, a.dtb, a.ramdisk]:
    if not f.is_file():
        p.error(f'Missing input: {f}')
if a.output.exists():
    p.error('Refusing to replace an existing output')
if a.kernel.read_bytes()[:2] != b'\x1f\x8b' or a.ramdisk.read_bytes()[:2] != b'\x1f\x8b':
    p.error('This device recipe expects a gzip kernel and gzip initramfs')
dt = a.dtb.read_bytes()
if len(dt) < 64 or struct.unpack('>I', dt[:4])[0] != 0xd7b7ab1e:
    p.error('Expected the Android DT table wrapper, not a raw FDT')
cmdline = ('bootopt=64S3,32N2,64N2 buildvariant=user light.root=ut-noble '
           'light.build=ut-native1 systemd.unified_cgroup_hierarchy=0 panic=5')
if a.trial:
    cmdline += ' light.kernel_trial=1'
a.output.parent.mkdir(parents=True, exist_ok=True)
args = ['mkbootimg', '--header_version', '2', '--pagesize', '2048', '--base', '0',
        '--kernel_offset', '0x40080000', '--ramdisk_offset', '0x51100000', '--second_offset', '0',
        '--tags_offset', '0x47c80000', '--dtb_offset', '0x47c80000',
        '--os_version', '12.0.0', '--os_patch_level', '2022-02',
        '--kernel', str(a.kernel), '--ramdisk', str(a.ramdisk), '--dtb', str(a.dtb),
        '--cmdline', cmdline, '--output', str(a.output)]
subprocess.run(args, check=True)
print(hashlib.sha256(a.output.read_bytes()).hexdigest(), a.output)
print('Local output only; it may contain your private keys and firmware. Do not publish it.')
