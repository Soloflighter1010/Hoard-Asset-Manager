"""A small picture of a .tga or a .psd, which no browser shows: textures are often one or the other.

Only every so many rows and pixels are read, so a texture of any size is quick. Plain Python: nothing here opens a
file, and what can't be made sense of comes to None.
"""
from __future__ import annotations

import struct
import zlib

LONGEST = 512                    # pixels along the longer side of a small copy, at most
MOST = 32_768                    # along a side of what it's made from
MOST_PACKED = 4096 * 4096        # pixels of a .tga that's packed, which has to be read from its beginning


def png(wide: int, rows: list[bytes], channels: int) -> bytes:
    """A .png of these rows: 1 channel (grey), 3 or 4."""
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))   # noqa: E731
    head = struct.pack(">IIBBBBB", wide, len(rows), 8, {1: 0, 3: 2, 4: 6}[channels], 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + r for r in rows), 6)) + chunk(b"IEND", b"")


def _together(planes: list[bytes]) -> bytes:
    """A row from one of each of its colours."""
    out = bytearray(len(planes[0]) * len(planes))
    for k, plane in enumerate(planes):
        out[k::len(planes)] = plane
    return bytes(out)


def small(data: bytes) -> bytes | None:
    """A small .png of a .tga."""
    try:
        after, mapped, kind = data[0], data[1], data[2]
        wide, tall, bits, how = struct.unpack_from("<HHBB", data, 12)
        if mapped or kind not in (2, 3, 10, 11) or not 0 < wide <= MOST or not 0 < tall <= MOST or bits not in ((8,) if kind in (3, 11) else (24, 32)):
            return None
        each, at = bits // 8, 18 + after
        if kind >= 10:
            if wide * tall > MOST_PACKED:
                return None
            data, at = _unpacked(data, at, wide * tall, each), 0
        if len(data) - at < wide * tall * each:
            return None
        step = -(-max(wide, tall) // LONGEST)
        rows = []
        for y in range(0, tall, step):
            row = data[at + y * wide * each:at + (y + 1) * wide * each]
            planes = [row[k::each][::step] for k in ((2, 1, 0, 3)[:each] if each > 1 else (0,))]   # (blue comes first)
            rows.append(_together([p[::-1] for p in planes] if how & 0x10 else planes))
        return png(len(rows[0]) // each, rows if how & 0x20 else rows[::-1], each)   # (most begin at the bottom)
    except (struct.error, IndexError, ValueError, zlib.error):
        return None


def _unpacked(data: bytes, at: int, pixels: int, each: int) -> bytes:
    """A run-length .tga's pixels."""
    out, left = bytearray(), pixels
    while left > 0:
        head = data[at]
        count = min((head & 0x7F) + 1, left)
        if head & 0x80:
            out += data[at + 1:at + 1 + each] * count
            at += 1 + each
        else:
            out += data[at + 1:at + 1 + count * each]
            at += 1 + count * each
        left -= count
    return bytes(out)


def _bits(data: bytes, wide: int) -> bytes:
    """One row of a .psd's, unpacked (PackBits)."""
    out, at = bytearray(), 0
    while at < len(data) and len(out) < wide:
        head = data[at]
        if head < 128:
            out += data[at + 1:at + 2 + head]
            at += 2 + head
        elif head > 128:
            out += data[at + 1:at + 2] * (257 - head)
            at += 2
        else:
            at += 1
    return bytes(out[:wide]).ljust(wide, b"\0")


def small_psd(data: bytes) -> bytes | None:
    """A small .png of a .psd, from the whole picture it keeps beside its layers."""
    try:
        sign, version, channels, tall, wide, depth, mode = struct.unpack_from(">4sH6xHIIHH", data, 0)
        if sign != b"8BPS" or version != 1 or depth != 8 or mode not in (1, 3) or not 0 < wide <= MOST or not 0 < tall <= MOST:
            return None
        colours = 1 if mode == 1 else 3
        if not colours <= channels <= 56:   # (Photoshop's own limit)
            return None
        at = 26
        for _ in range(3):   # (its colours, its settings and its layers)
            at += 4 + struct.unpack_from(">I", data, at)[0]
        packed = struct.unpack_from(">H", data, at)[0]
        at += 2
        if packed not in (0, 1):
            return None
        step, starts = -(-max(wide, tall) // LONGEST), []
        if packed:
            sizes = struct.unpack_from(f">{channels * tall}H", data, at)
            at += 2 * channels * tall
            for size in sizes[:colours * tall]:
                starts.append((at, size))
                at += size
        else:
            if len(data) - at < wide * tall * colours:
                return None
            starts = [(at + k * wide, wide) for k in range(colours * tall)]
        rows = []
        for y in range(0, tall, step):
            planes = []
            for c in range(colours):
                begin, size = starts[c * tall + y]
                row = data[begin:begin + size]
                planes.append((_bits(row, wide) if packed else row)[::step])
            rows.append(_together(planes))
        return png(len(rows[0]) // colours, rows, colours)
    except (struct.error, IndexError, ValueError, zlib.error):
        return None
