"""A folder dropped on Hoard's window, linked into Local where it is: nothing in it is copied, moved or changed.

A page is never told where something dropped on it is on this computer, only its name. Hoard's own window is: from
source, pywebview's (app.open_window hears each drop on the page, with each file's full path); in Hoard's apps on
Windows, the Tauri shell's (WebView2 says where each dropped thing is, and the shell passes that on: hoard/shell.py's
"dropped" event). Either way the window notes the paths here (Drops.note), and the page, which saw a folder dropped,
asks for them by the folders' names (/api/local/where). Where the window can't say (a web browser, the apps on a Mac
or Linux), the page has you choose the folder with the system's picker instead, or type where it is.

What's found is described (describe): its name, whether it's in Local already (dropped again, it's checked now, as
local.link does), and how many folders and files are directly inside, so the page can offer to link it as one product
or each folder inside it as a product of its own, kept together in one of Local's folders (issue #479)."""
from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path

WITHIN = 20.0        # seconds: what a window noted longer ago than this isn't the drop the page asks about
WAIT = 2.0           # seconds the page's question waits for the window's note (the two come separately)
KEEP = 8             # drops kept, at most
MAX_PATHS = 500      # paths one drop notes, at most
MAX_NAMES = 50       # folders one question asks about, at most


def _same(a: str, b: str) -> bool:
    """Two names of things in a folder, the same on this system (Windows and a Mac ignore case)."""
    return a == b or (os.name == "nt" or sys.platform == "darwin") and a.casefold() == b.casefold()


class Drops:
    """What Hoard's window noted of the last few drops on its page: when, and the full path of each thing dropped."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._seen: list[tuple[float, list[str]]] = []
        self._changed = threading.Condition()

    def note(self, paths) -> None:
        """A drop on the page, as the window saw it: the full path of each thing dropped (others are left out)."""
        good = [p for p in (paths or [])[:MAX_PATHS] if isinstance(p, str) and 0 < len(p) <= 1000 and os.path.isabs(p)]
        if not good:
            return
        with self._changed:
            self._seen = (self._seen + [(self._clock(), good)])[-KEEP:]
            self._changed.notify_all()

    def _match(self, names: list[str]) -> dict[str, str]:
        """The newest drop's paths for these names (caller holds _changed)."""
        now = self._clock()
        for at, paths in reversed(self._seen):
            if now - at > WITHIN:
                break
            found = {}
            for name in names:
                for p in paths:
                    if _same(os.path.basename(os.path.normpath(p)), name):
                        found[name] = p
                        break
            if found:
                return found
        return {}

    def find(self, names, wait: float = WAIT) -> dict[str, str]:
        """{name: full path} for the dropped things with these names, from the newest drop the window noted that has
        any of them: waited for a moment, as the window's note may come just after the page's question. Names it
        doesn't know are left out."""
        names = [n for n in (names or [])[:MAX_NAMES] if isinstance(n, str) and n and len(n) <= 300]
        if not names:
            return {}
        end = self._clock() + max(0.0, wait)
        with self._changed:
            while True:
                found = self._match(names)
                left = end - self._clock()
                if len(found) == len(names) or left <= 0:
                    return found
                self._changed.wait(min(left, 0.25))


MAX_LOOK = 5000   # entries directly inside a dropped folder that are counted, at most


def describe(root: Path, path: str) -> dict:
    """A folder to link, for the page: {"path", "name", "folders" (directly inside, as many as MAX_LOOK), "files"
    (directly inside), "linked" (it's in Local already, listed where it is: its catalog folder, "Local/..."),
    "inside_linked" (how many of the folders inside it are)}. Raises ValueError saying what's wrong (local.check_source's
    words: not a folder, inside Hoard's downloads folder, a link...)."""
    from . import local
    source = local.check_source(root, path, copy=False, around_ok=True)
    folders = files = 0
    try:
        with os.scandir(source) as entries:
            for n, e in enumerate(entries):
                if n >= MAX_LOOK:
                    break
                if e.is_symlink() or e.name.lower() in local.SKIP:
                    continue
                if e.is_dir(follow_symlinks=False):
                    folders += 1
                elif e.is_file(follow_symlinks=False):
                    files += 1
    except OSError as e:
        raise ValueError(f"That folder couldn't be read ({e.strerror or e}).") from None
    found = local.linked_at(root, source)
    inside = sum(1 for k in local.linked_inside(root, source))
    return {"path": str(source), "name": source.name, "folders": folders, "files": files,
            "linked": f"{local.LOCAL}/{found[1]['folder']}" if found else "", "inside_linked": inside}


EVERY = 300   # seconds between Hoard's own reads of the folders listed where they are, while it runs


def tick(srv) -> dict | None:
    """The scheduled read of Local's items listed where they are (local.check_linked): files added to, changed in or
    removed from their folders show without a rescan. As the Local sync folder's look (localsync.tick): skipped while
    a task is using Local, in the main lane or the side lane, and while Local is turned off in Settings, Features."""
    from .config import feature_on, root_dir
    from . import local
    if not feature_on(srv.cfg, "local"):
        return None
    side = getattr(srv, "side_jobs", None)
    if not srv.jobs.busy.acquire(blocking=False):
        return None
    if side is not None and not side.busy.acquire(blocking=False):
        srv.jobs.busy.release()
        srv.jobs.kick()
        return None
    try:
        done = local.check_linked(srv.cfg, root_dir(srv.cfg))
    finally:
        if side is not None:
            side.busy.release()
        srv.jobs.busy.release()
        srv.jobs.kick()
        if side is not None:
            side.kick()
    if done["changed"]:
        srv.forget_index()
    return done
