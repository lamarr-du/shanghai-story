"""Structural PNG checks shared by the resume guard and compositor.

The PNG envelope is necessary but not sufficient for delivery. The compositor
also decodes every selected frame through OpenCV before accepting it.
"""

from __future__ import annotations
from pathlib import Path
import struct
import zlib


def png_envelope(data: bytes, expected: tuple[int, int, int] | None = None) -> bool:
    if not data.startswith(bytes.fromhex("89504e470d0a1a0a")):
        return False
    view = memoryview(data)
    pos = 8
    header = payload = False
    while pos + 12 <= len(view):
        count, tag = struct.unpack_from(">I4s", view, pos)
        end = pos + 8 + count
        if end + 4 > len(view) or count > 128 * 1024**2:
            return False
        if zlib.crc32(view[pos + 4 : end]) != struct.unpack_from(">I", view, end)[0]:
            return False
        if not header:
            if tag != b"IHDR" or count != 13:
                return False
            x, y, bits, channels = struct.unpack_from(">IIBB", view, pos + 8)
            if not x or not y or bits not in (8, 16) or channels not in (2, 6):
                return False
            if expected and ((x, y, bits) != expected or channels != 2):
                return False
            header = True
        elif tag == b"IHDR":
            return False
        elif tag == b"IDAT":
            payload = payload or bool(count)
        elif tag == b"IEND":
            return payload and count == 0 and end + 4 == len(view)
        pos = end + 4
    return False


def valid_png(path: Path, width: int, height: int, bits: int) -> bool:
    try:
        return path.is_file() and png_envelope(path.read_bytes(), (width, height, bits))
    except OSError:
        return False
