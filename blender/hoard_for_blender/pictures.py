"""A product's picture, made ready for Blender: which of its kinds of file it is, and the first frame of an animated one.

Blender shows PNG, JPEG and WebP pictures. A GIF or an AVIF it reads only as a film, and an animated WebP not at all; and
it looks through a whole film for the frame it shows, a second or more for a big one. So an animated picture's first
frame is put in a small file of its own, just as it was written: nothing is unpacked or drawn here. No Blender in this
file, so it's tested without one.
"""
from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

MOST = 32 * 1024 * 1024          # bytes of a first frame
KEPT = 500                       # first frames kept


class NotOne(ValueError):
    """It isn't the kind of picture it says it is, or it ends too soon."""


def kind_of(path: Path) -> str:
    """How Blender is to read it: "IMAGE" or "MOVIE", or "GIF" or "WEBP" for one whose first frame is read instead."""
    with open(path, "rb") as f:
        head = f.read(32)
    if head[:6] in (b"GIF87a", b"GIF89a"):
        return "GIF"
    if head[:4] == b"RIFF" and head[8:16] == b"WEBPVP8X" and len(head) > 20 and head[20] & 0x02:
        return "WEBP"
    if head[4:12] in (b"ftypavif", b"ftypavis"):
        return "MOVIE"
    return "IMAGE"


def first_frame(path: Path, kind: str) -> bytes:
    """An animated picture's first frame, as a file of the same kind. NotOne when it has none."""
    with open(path, "rb") as f:
        return _gif(f) if kind == "GIF" else _webp(f)


def _exactly(f, n: int) -> bytes:
    """The next n bytes."""
    got = f.read(n) if 0 <= n <= MOST else b""
    if len(got) != n:
        raise NotOne("it ends too soon")
    return got


def _blocks(f) -> bytes:
    """A GIF's data, in pieces of up to 255 bytes, each after its length, to the empty one that ends it."""
    out = bytearray()
    while len(out) <= MOST:
        length = _exactly(f, 1)
        out += length
        if not length[0]:
            return bytes(out)
        out += _exactly(f, length[0])
    raise NotOne("its first frame is too big")


def _gif(f) -> bytes:
    """A GIF of the first frame, twice: Blender 5 shows nothing of a film that has only one."""
    start = _exactly(f, 13)
    if start[10] & 0x80:   # its colours
        start += _exactly(f, 3 << ((start[10] & 7) + 1))
    shown = b""   # how the frame is shown: which of its colours is see-through
    while True:
        what = _exactly(f, 1)
        if what == b"\x21":
            label = _exactly(f, 1)
            held = _blocks(f)
            if label == b"\xf9":
                shown = what + label + held
        elif what == b"\x2c":
            frame = what + _exactly(f, 9)
            if frame[9] & 0x80:   # colours of its own
                frame += _exactly(f, 3 << ((frame[9] & 7) + 1))
            frame += _exactly(f, 1) + _blocks(f)
            return start + (shown + frame) * 2 + b"\x3b"
        else:
            raise NotOne("it has no frame")


def _webp(f) -> bytes:
    """A WebP of the first frame."""
    if _exactly(f, 12)[8:] != b"WEBP":
        raise NotOne("it isn't a WebP")
    while True:
        name, size = _part(f)
        if name == b"ANMF":
            break
        f.seek(size + size % 2, os.SEEK_CUR)
    where, left, parts = _exactly(f, 16), size - 16, b""
    see_through = False
    while left >= 8:
        name, size = _part(f)
        left -= 8 + size + size % 2
        if left < 0:
            break
        data = _exactly(f, size + size % 2)
        if name == b"ALPH":
            see_through = True
        elif name not in (b"VP8 ", b"VP8L"):
            continue
        parts += name + size.to_bytes(4, "little") + data
        if name != b"ALPH":
            if see_through:   # (its size is written with it, as the frame's is: one less, in 3 bytes each)
                parts = b"VP8X" + (10).to_bytes(4, "little") + bytes([0x10, 0, 0, 0]) + where[6:12] + parts
            return b"RIFF" + (len(parts) + 4).to_bytes(4, "little") + b"WEBP" + parts
    raise NotOne("it has no frame")


def _part(f) -> tuple[bytes, int]:
    """What the next part of a WebP is, and its size."""
    head = _exactly(f, 8)
    return head[:4], int.from_bytes(head[4:], "little")


def kept_frame(path: Path, kind: str, keep: Path) -> Path:
    """The first frame of an animated picture, in the add-on's own folder (keep): made once, and again when the picture
    has changed. The oldest go once there are many. OSError or NotOne when it can't be."""
    st = path.stat()
    seen = f"{path}|{st.st_size}|{st.st_mtime_ns}"
    at = keep / (hashlib.sha256(seen.encode("utf-8", "surrogatepass")).hexdigest()[:40] + "." + kind.lower())
    if at.is_file():
        return at
    data = first_frame(path, kind)
    keep.mkdir(parents=True, exist_ok=True)
    fd, part = tempfile.mkstemp(dir=keep, suffix=".part")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(part, at)
    except OSError:
        Path(part).unlink(missing_ok=True)
        raise
    try:
        for old in sorted((f for f in keep.iterdir() if f.is_file()), key=lambda f: f.stat().st_mtime, reverse=True)[KEPT:]:
            old.unlink(missing_ok=True)
    except OSError:
        pass   # (another Blender has it open, or tidied it first: the next one tidies)
    return at
