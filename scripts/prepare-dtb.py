#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Add the LK overlay symbol and build a one-entry Android DT table."""
import argparse
import shutil
import struct
import subprocess
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('dtb', type=Path)
p.add_argument('output', type=Path)
p.add_argument('--overlay', type=Path)
a = p.parse_args()
if a.dtb.read_bytes()[:4] != b'\xd0\x0d\xfe\xed':
    p.error('Input must be a raw FDT, not an Android DT table')
a.output.mkdir(parents=True, exist_ok=True)
out = a.output / 'mt6833-msdc-alias.dtb'
if out.resolve() == a.dtb.resolve():
    p.error('Output must differ from input')
shutil.copyfile(a.dtb, out)
mmc = subprocess.check_output(['fdtget', '-t', 's', str(out), '/__symbols__', 'mmc1'], text=True).strip()
if mmc != '/mmc@11240000':
    p.error(f'Unexpected mmc1 binding: {mmc}')
subprocess.run(['fdtput', '-t', 's', str(out), '/__symbols__', 'msdc1', mmc], check=True)
raw = out.read_bytes()
# Android dt_table_header (32 bytes) and one dt_table_entry (32 bytes).
header = struct.pack('>16I', 0xd7b7ab1e, len(raw) + 64, 32, 32, 1, 32, 2048, 0,
                     len(raw), 64, 0, 0, 0, 0, 0, 0)
(a.output / 'mt6833-msdc-alias-wrapped.dtb').write_bytes(header + raw)
if a.overlay:
    subprocess.run(['fdtoverlay', '-i', str(out), '-o', str(a.output / 'overlay-validated.dtb'),
                    str(a.overlay)], check=True)
print(out)
