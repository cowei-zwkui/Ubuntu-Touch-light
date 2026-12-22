#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read the active DRM framebuffer, without changing display configuration."""
import ctypes as C
import fcntl
import json
import mmap
import os
from pathlib import Path
import struct

class Resources(C.Structure):
    _fields_ = [('count_fbs', C.c_int), ('fbs', C.POINTER(C.c_uint32)),
                ('count_crtcs', C.c_int), ('crtcs', C.POINTER(C.c_uint32)),
                ('count_connectors', C.c_int), ('connectors', C.POINTER(C.c_uint32)),
                ('count_encoders', C.c_int), ('encoders', C.POINTER(C.c_uint32)),
                ('min_width', C.c_uint32), ('max_width', C.c_uint32),
                ('min_height', C.c_uint32), ('max_height', C.c_uint32)]

class Crtc(C.Structure):
    _fields_ = [(k, C.c_uint32) for k in ['crtc_id', 'buffer_id', 'x', 'y', 'width', 'height']] + [('mode_valid', C.c_int)]

class Framebuffer(C.Structure):
    _fields_ = [(k, C.c_uint32) for k in ['fb_id', 'width', 'height', 'pitch', 'bpp', 'depth', 'handle']]

lib = C.CDLL('libdrm.so.2')
lib.drmModeGetResources.argtypes = [C.c_int]
lib.drmModeGetResources.restype = C.POINTER(Resources)
lib.drmModeGetCrtc.argtypes = [C.c_int, C.c_uint32]
lib.drmModeGetCrtc.restype = C.POINTER(Crtc)
lib.drmModeGetFB.argtypes = [C.c_int, C.c_uint32]
lib.drmModeGetFB.restype = C.POINTER(Framebuffer)
fd = os.open('/dev/dri/card0', os.O_RDWR | os.O_CLOEXEC)
resources = lib.drmModeGetResources(fd)
if not resources:
    raise RuntimeError('DRM resources unavailable')
for i in range(resources.contents.count_crtcs):
    crtc = lib.drmModeGetCrtc(fd, resources.contents.crtcs[i])
    if not crtc or not crtc.contents.buffer_id:
        continue
    fb = lib.drmModeGetFB(fd, crtc.contents.buffer_id)
    if not fb or not fb.contents.handle:
        continue
    meta = {name: int(getattr(fb.contents, name)) for name, _ in Framebuffer._fields_}
    assert meta['bpp'] == 32 and 0 < meta['width'] <= 4096 and 0 < meta['height'] <= 4096, meta
    request = bytearray(struct.pack('IIQ', meta['handle'], 0, 0))
    fcntl.ioctl(fd, 0xc01064b3, request, True)  # DRM_IOCTL_MODE_MAP_DUMB
    offset = struct.unpack('IIQ', request)[2]
    with mmap.mmap(fd, meta['pitch']*meta['height'], prot=mmap.PROT_READ, offset=offset) as pixels:
        Path('/tmp/ut-kms-screen.raw').write_bytes(pixels[:])
    Path('/tmp/ut-kms-screen.json').write_text(json.dumps(meta)+'\n')
    print(json.dumps(meta))
    break
else:
    raise RuntimeError('No readable active framebuffer')
os.close(fd)
