"""A picture for something of your own: what you imported from Local, drawn on its own, for its tile here and in Hoard.

Another Blender draws it, with no window, from a copy of just those objects (drawing.py). So this one stays usable, and your
scene, its settings and its undo steps are left as they are. The picture goes in the folder Hoard keeps for the product in Local,
never in a folder of yours, and never over a picture you chose. It says inside that it was made here, so Hoard keeps it.
"""
from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import tempfile
import time
import zlib
from pathlib import Path

import bpy

from . import importing, library, particles, session

LONGEST = 240                    # seconds it may take
MOST = 20 << 20                  # bytes of a picture that's compared with those you chose
PNG = b"\x89PNG\r\n\x1a\n"


class Cant(Exception):
    """Why no picture is made, in words for you."""


def _own_folder(lib, p) -> Path | None:
    """The folder Hoard keeps for a product of Local, with no link on the way. It's made for one that's listed where it is, which may
    have none yet."""
    if p.store != "Local" or lib.root is None:
        return None
    at = lib.root
    try:
        for n, name in enumerate(p.folder.split("/")):
            at = at / name
            if n and p.location and not at.exists():
                at.mkdir()
            if library.leads_elsewhere(os.lstat(at)) or not at.is_dir():
                return None
    except (OSError, ValueError):
        return None
    return at


def _there(folder: Path) -> list[Path]:
    """The pictures it has now."""
    try:
        return [f for f in folder.glob("_thumbnail.*") if f.is_file()]
    except OSError:
        return []


def _yours(p, pictures: list[Path]) -> bool:
    """Is one of them a picture you chose: one of the product's own files, or one you gave it in Hoard?"""
    if not p.location and any(f.lower().startswith("_thumbnail.") for f in p.files):
        return True
    chosen = library.data_dir() / "local-pictures"
    try:
        given = [f for f in chosen.iterdir() if f.is_file()] if chosen.is_dir() else []
        for f in pictures:
            size = f.stat().st_size
            if size <= MOST and any(g.stat().st_size == size and g.read_bytes() == f.read_bytes() for g in given):
                return True
    except OSError:
        return True   # (it can't be told: it's left alone)
    return False


def of(p) -> list:
    """What's in this file from a product, that shows and could be drawn."""
    return [ob for ob in bpy.context.scene.objects if ob.library is None and (importing.marked(ob) or {}).get("folder") == p.folder]


def after(p) -> None:
    """Something was imported: when it's one of your own with no picture, make it one. Nothing is said when it can't be."""
    lib = session.state.lib
    if bpy.app.background or not session.preferences().pictures or p.store != "Local" or lib.picture(p) is not None:
        return
    try:
        start(p)
    except (Cant, OSError, RuntimeError):
        pass


def start(p) -> None:
    """Begin drawing a product's picture, from what's in this file of it. Raises Cant."""
    s, objects = session.state, of(p)
    if s.drawing:
        raise Cant("A picture is being drawn already. Wait for it.")
    shown = [ob for ob in objects if not (ob.hide_get() or ob.hide_viewport) and ob.type in ("MESH", "CURVE", "SURFACE", "META", "FONT")]
    shown = [ob for ob in shown if particles.MARK not in ob] or shown   # (they'd be drawn over what they're on, or a long way from it)
    if not shown:
        raise Cant("Import it first: its picture is made from what's in this file.")
    folder = _own_folder(s.lib, p)
    if folder is None:
        raise Cant("Its folder in Local isn't there any more.")
    if _yours(p, _there(folder)):
        raise Cant("You chose the picture it has. Take it off in Hoard first.")
    if not bpy.app.binary_path:
        raise Cant("Its picture couldn't be drawn.")
    try:
        work = Path(tempfile.mkdtemp(prefix="hoard-", dir=bpy.app.tempdir or None))
    except OSError as e:
        raise Cant("Its picture couldn't be drawn.") from e
    try:
        bpy.data.libraries.write(str(work / "things.blend"), set(objects), fake_user=False)
        (work / "shown.json").write_text(json.dumps([ob.name for ob in shown]), "utf-8", "surrogatepass")
        quiet = {"creationflags": subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS} if os.name == "nt" else {}
        run = subprocess.Popen([bpy.app.binary_path, "--background", "--factory-startup", "--disable-autoexec", "--threads", str(max((os.cpu_count() or 2) // 2, 1)),
                                "--python-exit-code", "3", "--python", str(Path(__file__).with_name("drawing.py")), "--", str(work)],
                               stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **quiet)
    except (OSError, RuntimeError) as e:
        shutil.rmtree(work, ignore_errors=True)
        raise Cant("Its picture couldn't be drawn.") from e
    s.drawing = {"of": p.key, "run": run, "work": work, "folder": folder, "began": time.monotonic()}
    if not bpy.app.background and not bpy.app.timers.is_registered(_look):
        bpy.app.timers.register(_look, first_interval=0.5, persistent=True)


def _look():
    """Is it drawn? Then it's put where it goes."""
    s = session.state
    if not s.drawing:
        return None
    if s.drawing["run"].poll() is None and time.monotonic() - s.drawing["began"] < LONGEST:
        return 0.3
    finish()
    return None


def finish() -> bool:
    """The other Blender is done, or has taken too long: keep what it drew. Was there a picture?"""
    s = session.state
    d, s.drawing = s.drawing, None
    try:
        if d["run"].poll() is None:
            d["run"].kill()
            d["run"].wait(10)
        data = (d["work"] / "picture.png").read_bytes() if d["run"].returncode == 0 else b""
        p = s.lib.by_key.get(d["of"]) if s.lib else None
        if not data.startswith(PNG) or p is None or _yours(p, _there(d["folder"])):   # (you may have chosen one meanwhile)
            return False
        _keep(d["folder"], data)
        s.no_picture.discard(p.key)
        if s.pictures is not None and "p:" + p.key in s.pictures:
            del s.pictures["p:" + p.key]
        session.redraw()
        return True
    except (OSError, subprocess.SubprocessError):
        return False
    finally:
        shutil.rmtree(d["work"], ignore_errors=True)


def _keep(folder: Path, data: bytes) -> None:
    """Put a picture in a product's folder, saying in it what made it (hoard/local.py, made_in_blender), in place of what was there."""
    said = b"tEXtSoftware\0Hoard for Blender"
    data = data[:33] + struct.pack(">I", len(said) - 4) + said + struct.pack(">I", zlib.crc32(said)) + data[33:]
    part = folder / f"_thumbnail.{os.getpid()}.part"
    try:
        part.write_bytes(data)
        os.replace(part, folder / "_thumbnail.png")
    except OSError:
        part.unlink(missing_ok=True)
        raise
    for old in _there(folder):
        if old.name != "_thumbnail.png":
            old.unlink(missing_ok=True)


def stop() -> None:
    """The add-on was switched off, or Blender is closing."""
    d, session.state.drawing = session.state.drawing, None
    if d:
        try:
            d["run"].kill()
            d["run"].wait(5)
        except (OSError, subprocess.SubprocessError):
            pass
        shutil.rmtree(d["work"], ignore_errors=True)
    if bpy.app.timers.is_registered(_look):
        bpy.app.timers.unregister(_look)
