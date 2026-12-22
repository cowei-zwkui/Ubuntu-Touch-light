#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Replace Redmi boot frames 0, 38 and 44 in the tested MTK container.

Requires Pillow; input is the owner's original 48 MiB logo backup. Output retains
charging frames and certificate bytes, but is NOT re-signed. Tested unlocked only.
No flash commands are executed. Do not use on another model/container.
"""
import argparse
import hashlib
import json
import struct
import zlib
from pathlib import Path
from PIL import Image

SOURCE_SHA256 = {
    'acad3bd4b5a11286ecda65199ceb92f4fe911538d3f6982c68a8f0068e214fb7',  # logo_a
    '504a6c0f0a386c6ac6e79cafbd90256690ae4632a80fa1274469d0f2c41806e0',  # logo_b
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--png', type=Path, default=Path(__file__).resolve().parents[1] /
                        'rootfs/overlay/usr/share/plymouth/themes/light-ubuntu-touch/background.png')
    args = parser.parse_args()
    if args.original.resolve() == args.output.resolve():
        parser.error('Never overwrite the original backup')
    data = args.original.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest not in SOURCE_SHA256 or len(data) != 50331648:
        parser.error('Input differs from tested light logo; inspect its layout before porting')
    magic, length = struct.unpack_from('<II', data)
    count, total = struct.unpack_from('<II', data, 512)
    if (magic, length, count, total) != (0x58881688, 1838065, 51, 1838065):
        parser.error('Unexpected MTK image header')
    offsets = list(struct.unpack_from('<51I', data, 520)) + [total]
    with Image.open(args.png) as image:
        if image.size != (1080, 2408):
            parser.error('PNG must be 1080 x 2408')
        rgba = image.convert('RGBA')
        if rgba.getextrema()[3] != (255, 255):
            parser.error('PNG must be opaque')
        raw = rgba.tobytes('raw', 'BGRA')
    candidate = bytearray(data)
    replacements = {}
    frame_info = []
    # 0/38 are the ordinary Redmi graphic; 44 adds the unlocked indicator.
    # Retain the entire top 256 rows of 44, above the new artwork (y=670).
    for index in (0, 38, 44):
        start, end = 512 + offsets[index], 512 + offsets[index+1]
        original = zlib.decompress(data[start:end])
        replacement = original[:1080*256*4] + raw[1080*256*4:] if index == 44 else raw
        compressed = zlib.compress(replacement, 9)
        if len(compressed) > end - start:
            parser.error(f'Frame {index} needs {len(compressed)} bytes; slot is {end-start}; simplify artwork')
        candidate[start:end] = compressed.ljust(end-start, b'\0')
        replacements[index] = replacement
        frame_info.append({'index': index, 'compressed_bytes': len(compressed), 'slot_bytes': end-start})
    cursor = 0
    for index in replacements:
        start, end = 512 + offsets[index], 512 + offsets[index+1]
        assert candidate[cursor:start] == data[cursor:start]
        cursor = end
    assert candidate[cursor:] == data[cursor:]
    for i in range(count):
        first, last = 512 + offsets[i], 512 + offsets[i+1]
        original = zlib.decompress(data[first:last])
        assert zlib.decompress(candidate[first:last]) == replacements.get(i, original)
    # Exclusive creation protects an existing candidate, backup, or linked file.
    with args.output.open('xb') as output:
        output.write(candidate)
    manifest = {'source_sha256': digest,
                'candidate_sha256': hashlib.sha256(candidate).hexdigest(),
                'partition_bytes': len(candidate), 'frame_count': count,
                'changed_frames': frame_info, 'dimensions': [1080, 2408],
                'unchanged': 'All bytes outside frames 0,38,44 slots, including header, charging frames and cert blocks; not re-signed',
                'unlocked_indicator': 'Original top 256 rows of frame 44 preserved',
                'validation': 'All 51 frames decompressed; 48 untouched frames byte-identical'}
    args.output.with_suffix(args.output.suffix + '.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
