"""What you can see of a product's files before you import one: a picture of each, and what a prefab is made of.

Unity keeps a small picture of most things in a package, and contents.py keeps those as it reads one. An image that has
none is taken out beside Blender, a few at a time, as their rows come into sight; Blender makes a small copy of each, one
at a time so the panel never waits long, and that's kept for the next time.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import time
from pathlib import Path

import bpy
import numpy

from . import contents, session, sketching, unpacking
from .shared import targa

AT_ONCE = 12                     # images taken out in one reading of a package
SHARP = " sharp"                 # after the name of an image's picture that's to be made from the image, whatever Unity has
MOST = 100 << 20                 # bytes of an image a picture is made from
KEPT = 2_000                     # small copies kept


def key(item) -> str:
    """What a file of the chosen product is called here."""
    said = "\0".join((session.state.product_key or "", item.source, *item.inside))
    return "f:" + hashlib.sha256(said.encode("utf-8", "surrogatepass")).hexdigest()[:40]


# ----------------------------------------------------------------------------- a picture of each

def picture(item, sharp: bool = False) -> int:
    """The icon of a file's picture; 0 when it has none, or it's still to come (it's asked for by being drawn). sharp: it's
    drawn bigger than Unity's own picture is, so an image has one made from itself, and Unity's until that's there."""
    if sharp and item.kind == contents.IMAGE and item.picture:
        return _icon(item, key(item) + SHARP) or _icon(item, key(item))
    return _icon(item, key(item))


def has_none(item) -> bool:
    """Is it known that there's no picture of it?"""
    return key(item) in session.state.no_picture


def is_to_come(item) -> bool:
    """Is a picture of it still to be drawn? (That takes a few seconds.)"""
    return key(item) in session.state.to_draw or session.state.sketching is not None and any(name == key(item) for name, _ in session.state.sketching["batch"])


def _icon(item, name: str) -> int:
    """The icon of the picture kept under this name, once it's been read; 0 until then, or when there's none."""
    s = session.state
    if s.pictures is None or name in s.no_picture:
        return 0
    held = s.pictures.get(name)
    if held is not None:
        return held.icon_id
    if name in s.coming:
        return 0
    if s.spent > 0.05:
        session.wait_for_more()
        return 0
    began = time.monotonic()
    found = _there(item, name)
    s.spent += time.monotonic() - began
    if found:
        return s.pictures[name].icon_id
    if found is None and item.kind != contents.IMAGE:
        sketching.ask(name, item)
    elif found is None:
        s.wanted.pop(name, None)
        s.wanted[name] = item   # (the last asked for is what's in sight now)
        _fetch()
    else:
        s.no_picture.add(name)
    return 0


def _there(item, name: str) -> bool | None:
    """Read the picture that's there already: Unity's, or the one made before. False when there's none to be had; None
    when one has to be made, from the image, or by drawing it."""
    if item.picture and not name.endswith(SHARP) and _unitys(item, name):
        return True
    if item.kind != contents.IMAGE and sketching.able(item):
        kept = sketching.kept(item)
        return read(name, kept) if kept is not None and kept.is_file() else None if kept is not None else False
    if item.kind != contents.IMAGE or not 0 < (item.size or 0) <= MOST:
        return False
    kept = _kept(item)
    return read(name, kept) if kept is not None and kept.is_file() else None


def _unitys(item, name: str) -> bool:
    """Unity's own picture of it, out of those kept with its package."""
    file, at, size = item.picture
    folder = Path(tempfile.mkdtemp(prefix="hoard-", dir=bpy.app.tempdir or None))
    try:
        with open(file, "rb") as f:
            f.seek(at)
            (folder / "picture.png").write_bytes(f.read(size))
        return read(name, folder / "picture.png")
    except OSError:
        return False
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def read(name: str, path: Path) -> bool:
    """Have Blender read a picture. One it can't is let go of."""
    pictures = session.state.pictures
    if name in pictures:
        del pictures[name]
    if session.read_picture(name, path):
        return True
    if name in pictures:
        del pictures[name]
    return False


def _kept(item) -> Path | None:
    """Where the small copy of an image is kept: a name made from its file, or the archive it's in, as it is now, and its place in it."""
    keep, path = session.keep_folder("images"), session.state.lib.path(session.product(), item.source)
    if keep is None or path is None:
        return None
    try:
        st = path.stat()
    except OSError:
        return None
    seen = json.dumps([str(path), st.st_size, st.st_mtime_ns, *item.inside])
    return keep / (hashlib.sha256(seen.encode("utf-8", "surrogatepass")).hexdigest()[:40] + ".png")


def _fetch() -> None:
    """Take the images last asked for out of their archives, beside Blender. Those asked for before them have been scrolled
    past: they're asked for again if they come back into sight."""
    s = session.state
    if s.coming or not s.wanted:
        return
    batch = dict(list(s.wanted.items())[-AT_ONCE:])
    s.wanted, s.coming = {}, batch
    items = list(dict.fromkeys(batch.values()))
    lib, product, folder = s.lib, session.product(), Path(tempfile.mkdtemp(prefix="hoard-", dir=bpy.app.tempdir or None))

    def work(stop) -> dict:
        """All of them in one reading; each by itself when one of them can't be."""
        try:
            return contents.take_out(lib, product, items, folder, stop=stop)
        except contents.CantOpen:
            out = {}
            for n, item in enumerate(items):
                try:
                    out.update(contents.take_out(lib, product, [item], folder / f"{n}-", stop=stop))
                except contents.CantOpen:
                    pass
            return out

    def then(got) -> None:
        """Make a picture of each, one at a time."""
        found = got if isinstance(got, dict) else {}
        for name, item in batch.items():
            session.state.steps.append(lambda name=name, item=item: _made(batch, name, item, found.get(item)))

    def after() -> None:
        """Let go of the images, once their pictures are made."""
        def tidy() -> None:
            """The last step."""
            shutil.rmtree(folder, ignore_errors=True)
            if session.state.coming is batch:
                session.state.coming = {}
        session.state.steps.append(tidy)
    session.beside(work, then, after)


def _made(batch: dict, name: str, item, path: Path | None) -> None:
    """The picture of an image that's been taken out, and a small copy kept."""
    s = session.state
    if s.coming is not batch or s.pictures is None:
        return   # (another product has been chosen since)
    if path is None or not read(name, path):
        s.no_picture.add(name)
        return
    kept, held = _kept(item), s.pictures[name]
    wide, tall = held.image_size
    if kept is None:
        return
    flat = numpy.empty(wide * tall, numpy.int32)
    held.image_pixels.foreach_get(flat)
    seen = flat.view(numpy.uint8).reshape(tall, wide, 4)[::-1].astype(numpy.uint16)   # (its first row is the picture's lowest)
    clear = seen[..., 3:]   # (Blender has made what's see-through darker, and will again as it reads the copy)
    seen[..., :3] = numpy.where(clear > 0, numpy.minimum((seen[..., :3] * 255 + clear // 2) // numpy.maximum(clear, 1), 255), 0)
    seen = seen.astype(numpy.uint8)
    try:
        part = kept.with_suffix(".part")
        part.write_bytes(targa.png(wide, [row.tobytes() for row in seen], 4))
        part.replace(kept)
        for old in sorted(kept.parent.glob("*.png"), key=lambda f: f.stat().st_mtime, reverse=True)[KEPT:]:
            old.unlink(missing_ok=True)
    except OSError:
        pass   # (it's only kept to save time)


# ----------------------------------------------------------------------------- what a prefab is made of

def parts(item):
    """What a prefab is made of (prefabparts.said), or in words why it can't be said; None while it's being read."""
    return session.state.parts.get(key(item))


def ask(item) -> None:
    """Read what a prefab is made of, beside Blender."""
    s, name = session.state, key(item)
    if name in s.parts:
        return
    s.parts[name] = None
    lib, product, held = s.lib, session.product(), s.contents
    folder = Path(tempfile.mkdtemp(prefix="hoard-", dir=bpy.app.tempdir or None))

    def then(got) -> None:
        """What it's made of, or why not."""
        s.parts[name] = got if isinstance(got, dict) else str(got) if isinstance(got, contents.CantOpen) else "It couldn't be read. It may be damaged."

    def after() -> None:
        """Let go of its models. (One that was stopped is read when it's asked for again.)"""
        shutil.rmtree(folder, ignore_errors=True)
        if s.parts.get(name, "") is None:
            del s.parts[name]
    session.beside(lambda stop: unpacking.parts(lib, product, item, held, folder, stop), then, after)
