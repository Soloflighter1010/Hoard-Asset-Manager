"""Issue #456: files dropped on Hoard's window from a file manager (File Explorer, Finder, Files...), added to Local.

A page is never told where a dropped file is on this computer, only what's in it. So the page sends each file in, a
part at a time (at most PART bytes, as base64 in JSON, as every request to Hoard is), and Hoard keeps it in a hidden
folder in its downloads folder (STAGING). That folder is on the same drive as Local, so adding a file moves it there
instead of copying it again. Nothing is added to Local until you say so. A file sent but not added (you closed the
window, or Hoard closed while it was being sent) is deleted then, or the next time a file is dropped.

The file you dropped is never changed, moved or deleted: Hoard has only the copy the page sent."""
from __future__ import annotations

import base64
import binascii
import contextlib
import os
import secrets
import shutil
import threading
import time
from pathlib import Path

from .safety import safe_name

STAGING = ".hoard-dropped"      # in Hoard's downloads folder (its "." keeps it out of sight)
PART = 4 * 1024 * 1024          # bytes in one request, at most
MOST = 64 * 1024 ** 3           # bytes in one file, at most
MAX_FILES = 100                 # files being sent, or sent and waiting to be added, at once
ROOM = 512 * 1024 ** 2          # bytes left free on the drive once the files being sent are in
STALE = 6 * 3600                # seconds: a file left from a send that never finished, in an earlier run, is deleted

_LOCK = threading.Lock()
_SENT: dict[str, dict] = {}     # token: {"path", "name", "size", "got", "at"}


def staging(root: Path) -> Path:
    """The hidden folder in Hoard's downloads folder where dropped files wait to be added."""
    return root / STAGING


def file_name(name) -> str:
    """A dropped file's own name, as one name in a folder: no folders before it, no character a system refuses, never
    a name Windows keeps for itself. Raises ValueError when nothing usable is left."""
    text = str(name or "").replace("\\", "/").rsplit("/", 1)[-1]
    cleaned = safe_name(text, 150)
    if cleaned in ("", "_", ".", ".."):
        raise ValueError("That file has no name Hoard can use.")
    return cleaned


def _tidy(root: Path) -> None:
    """Delete what an earlier run left in the staging folder: files nobody is sending or adding now, untouched for
    STALE seconds. (Caller holds _LOCK.)"""
    folder, now = staging(root), time.time()
    live = {str(x["path"]) for x in _SENT.values()}
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return
    for entry in entries:
        with contextlib.suppress(OSError):
            if entry.path not in live and now - entry.stat(follow_symlinks=False).st_mtime > STALE:
                if entry.is_dir(follow_symlinks=False):
                    shutil.rmtree(entry.path, ignore_errors=True)
                else:
                    os.unlink(entry.path)


def start(root: Path, name, size) -> str:
    """Begin taking in a dropped file: its name and size, as the page has them. Returns its token, for its parts and
    for adding it. Raises ValueError saying why it can't be taken."""
    filename = file_name(name)
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise ValueError("That file's size can't be read.")
    if size > MOST:
        raise ValueError(f"{filename} is too large to drop on Hoard. Use Add to Local... and choose it there.")
    folder = staging(root)
    with _LOCK:
        if len(_SENT) >= MAX_FILES:
            raise ValueError("Hoard is taking in enough dropped files for now. Add those first.")
        folder.mkdir(parents=True, exist_ok=True)
        if folder.is_symlink() or not folder.is_dir():   # (only ever its own folder: never tidied through a link)
            raise ValueError(f"Hoard can't use {folder} for dropped files. Delete it, and drop them again.")
        _tidy(root)
        waiting = sum(x["size"] - x["got"] for x in _SENT.values())
        try:
            free = shutil.disk_usage(folder).free
        except OSError:
            free = None
        if free is not None and free < waiting + size + ROOM:
            raise ValueError(f"There isn't room for {filename} on the drive with Hoard's downloads folder.")
        token = secrets.token_hex(16)
        path = folder / f"{token}.part"
        with open(path, "xb"):
            pass
        _SENT[token] = {"path": path, "name": filename, "size": size, "got": 0, "at": time.time()}
    return token


def part(token, at, data) -> int:
    """One part of a file being taken in: at, where in the file it starts; data, its bytes as base64. A part already
    taken (the same one sent again) is fine. Returns how many bytes of the file are in. Raises ValueError."""
    sent = _SENT.get(token) if isinstance(token, str) else None
    if sent is None:
        raise ValueError("Hoard isn't taking in that file now. Drop it again.")
    if isinstance(at, bool) or not isinstance(at, int) or not isinstance(data, str) or len(data) > PART * 4 // 3 + 8:
        raise ValueError("That part of the file can't be read.")
    try:
        raw = base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("That part of the file can't be read.") from None
    with _LOCK:
        if token not in _SENT:
            raise ValueError("Hoard isn't taking in that file now. Drop it again.")
        if at < 0 or at > sent["got"] or at + len(raw) > sent["size"] or not raw and sent["size"]:
            raise ValueError("That part of the file can't be read.")
        if at + len(raw) <= sent["got"]:   # (taken already)
            return sent["got"]
        raw = raw[sent["got"] - at:]
        with open(sent["path"], "r+b") as out:
            out.seek(sent["got"])
            out.write(raw)
        sent["got"] += len(raw)
        sent["at"] = time.time()
        return sent["got"]


def taken(tokens: list) -> list[dict]:
    """Files that have come in whole, for adding, each {"path", "name", "size"}: all of them, or none (ValueError, for
    one that isn't there or hasn't all come in). They're no longer the page's to cancel: whoever adds them moves
    them, or deletes them."""
    with _LOCK:
        sent = [_SENT.get(t) if isinstance(t, str) else None for t in tokens]
        if not sent or any(x is None for x in sent) or len(set(tokens)) != len(tokens):
            raise ValueError("Hoard isn't taking in those files now. Drop them again.")
        for x in sent:
            if x["got"] != x["size"]:
                raise ValueError(f"{x['name']} hasn't all come in yet.")
        for t in tokens:
            del _SENT[t]
    return [{"path": x["path"], "name": x["name"], "size": x["size"]} for x in sent]


def is_staged(root: Path, path) -> bool:
    """Whether path is one of the files in the staging folder that this module names (a token's), and nothing else:
    a task that adds dropped files only ever moves one of these."""
    p = Path(str(path or ""))
    name = p.name
    return (p.parent == staging(root) and not staging(root).is_symlink() and name.endswith(".part") and len(name) == 37
            and all(c in "0123456789abcdef" for c in name[:32]) and p.is_file() and not p.is_symlink())


def cancel(tokens) -> int:
    """Files you won't add after all (the window closed): deleted from the staging folder. Returns how many."""
    gone = 0
    for token in tokens if isinstance(tokens, list) else []:
        with _LOCK:
            sent = _SENT.pop(token, None) if isinstance(token, str) else None
        if sent:
            with contextlib.suppress(OSError):
                os.unlink(sent["path"])
            gone += 1
    return gone
