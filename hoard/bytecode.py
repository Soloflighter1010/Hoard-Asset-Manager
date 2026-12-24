"""Compiled copies of Hoard's own files, for a copy run from its source (Hoard.bat, run.sh): checked by each file's
hash, never by its date.

Python compiles a file each time it imports one with no compiled copy: about 0.35 s of every start for all of Hoard.
Hoard.bat and run.sh keep Python from writing the usual copies (PYTHONDONTWRITEBYTECODE), which are trusted by a
file's date and size: an update copied over an old install keeps its old dates, and an old copy could have run in
place of the new code. The copies written here hold their file's hash instead (PEP 552's checked hash), which Python
checks on every import: a copy of anything changed since is never used, only made again here. Written in the
background, a while after Hoard starts, for the next start. The apps (built by Nuitka) have no source to compile.
"""
from __future__ import annotations

import importlib.util
import py_compile
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKED_HASH = 0b11   # (a compiled copy's flags: hash-based, and checked when it's imported)


def stale(py: Path) -> bool:
    """Has this file no compiled copy checked by its hash, or one of another version of it?"""
    try:
        head = Path(importlib.util.cache_from_source(str(py))).read_bytes()[:16]
    except (OSError, ValueError):
        return True
    return (len(head) < 16 or head[:4] != importlib.util.MAGIC_NUMBER
            or int.from_bytes(head[4:8], "little") != CHECKED_HASH
            or head[8:16] != importlib.util.source_hash(py.read_bytes()))


def refresh(root: Path = HERE) -> int:
    """Write a hash-checked compiled copy of each file under root that has none or an old one. Returns how many."""
    made = 0
    for py in sorted(root.rglob("*.py")):
        if "__pycache__" in py.parts:
            continue
        try:
            if stale(py):
                py_compile.compile(str(py), doraise=True, invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
                made += 1
        except (OSError, ValueError, py_compile.PyCompileError):   # (a folder Hoard can't write to: started as it is)
            continue
    return made


def refresh_later(delay: float = 20.0) -> None:
    """refresh(), in the background once Hoard has started; nothing in an app built by Nuitka."""
    if getattr(sys, "frozen", False) or "__compiled__" in globals():
        return
    timer = threading.Timer(delay, refresh)
    timer.daemon = True
    timer.start()
