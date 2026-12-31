"""The Local sync folder (issue #388): a folder on this computer whose contents are added to Local by themselves.

- Each folder put in it is listed where it is (as Add to Local's "list it where it is"); each file put in it directly
  is copied into Local. Each is a tile of its own.
- A file over 800 MB, or a folder or compressed file (an archive, a .unitypackage) over 8 GB, isn't added: Hoard
  says which, and why (Settings, under Local sync folder), and doesn't measure it again until it changes (or the
  limits do).
- It must be on a drive of this computer: a network share or a NAS is refused, as is a drive that doesn't answer
  (#368: a linked folder on a NAS that went away stopped the library loading).
- Hoard looks at it as it starts and every few minutes while it runs (a scheduled task), reading only what's new:
  what's in Local already, and what was too big before and hasn't changed, isn't read again. What changed in the last
  half minute (still being copied in, as a big file can be for minutes) waits for a look after, and a browser's
  download that hasn't finished (.crdownload, .part...) is left alone.
- A file over 100 MB is copied in by a task of its own (Add to Local, in Tasks, beside a download), not by the look:
  the look never holds up Hoard's tasks, nor Settings, while gigabytes are copied. One the drive has no room for (with
  512 MB to spare) is said, and tried again at the next look.
- Something taken out of the folder marks its tile ("not in the sync folder any more"). It's taken out of Local only
  when you say so (Remove from Local), with its tags and its places in sets kept until then.
"""
from __future__ import annotations

import json
import os
import shutil
import time
from pathlib import Path

from . import reach
from .paths import data_dir, on_network

MAX_FILE = 800 * 1024 * 1024        # a file bigger than this isn't added,
MAX_FOLDER = 8 * 1024 ** 3          # nor a folder bigger than this,
MAX_COMPRESSED = 8 * 1024 ** 3      # nor a compressed file (an archive, a .unitypackage) bigger than this
OVER_FILE = "It's over 800 MB."     # (what's said of one over MAX_FILE: a test holds the two together)
OVER_BIG = "It's over 8 GB."        # (of a folder or compressed file over its limit)
COMPRESSED = (".zip", ".7z", ".rar", ".tar", ".gz", ".tgz", ".xz", ".txz", ".bz2", ".tbz2", ".zst", ".lzh", ".lha",
              ".unitypackage")      # (a .unitypackage is a compressed archive of its own)
TASK_OVER = 100 * 1024 * 1024       # a file bigger than this is copied in by a task of its own, not by the look
SETTLE = 30                         # seconds since it last changed before it's taken (it may still be being copied)
PARTIAL = (".crdownload", ".part", ".partial", ".download", ".tmp", ".opdownload")   # (a download not finished)
ROOM = 512 * 1024 ** 2              # bytes left free on the downloads' drive once a file's copied in
HANDED_AGAIN = 3600                 # seconds before a file handed to a task, and not in Local since, is handed again
NO_ROOM = "There isn't room for it on the drive Hoard's downloads are on."
EVERY = 120                         # seconds between looks while Hoard runs
STATE = "local-sync.json"           # in Hoard's own folder: what was too big (and why), and the last look


def check_folder(cfg: dict, value: str, make: bool = False) -> Path:
    """The sync folder you chose, checked: a folder on this computer that answers, not inside one of Hoard's library
    folders (nor holding one). make: one that isn't there yet is made, once everything else about it is right (in a folder
    that's there: a mistyped path doesn't make a row of them). Raises ValueError saying why it can't be."""
    p = Path(os.path.expandvars(str(value or "").strip())).expanduser()
    if not p.is_absolute():
        raise ValueError("Choose the sync folder by its full path.")
    new = make and not os.path.lexists(p) and p.parent.is_dir()
    if not new:
        _check_place(p)
        if not p.is_dir():
            raise ValueError("That folder isn't there." if not make else
                             "Hoard can't make a folder there. Choose one that's there, or a new name inside one.")
    _check_place(p, cfg)
    if new:
        try:
            p.mkdir()
        except OSError as e:
            raise ValueError(f"That folder couldn't be made ({e.strerror or e}).") from None
    return p


def _check_place(p: Path, cfg: dict | None = None) -> None:
    """Whether a sync folder could be here, there already or not: on a drive of this computer that answers; and (cfg:
    Hoard's settings) not in Hoard's own folder or a library folder, nor holding one. Raises ValueError saying why not."""
    from . import libraries
    from .config import root_dir
    from .local import local_dir
    if on_network(p):
        raise ValueError("The sync folder has to be on a drive of this computer, not a network share or a NAS.")
    if reach.away([str(p)], 3):
        raise ValueError(f"That drive doesn't answer just now: {p.anchor or p}")
    if cfg is None:
        return
    if _inside(p, data_dir()) or _inside(data_dir(), p):   # (its sign-ins and settings would be added to Local)
        raise ValueError("The sync folder can't be Hoard's own folder, nor hold it.")
    for lib in [*libraries.roots(cfg, root_dir(cfg)), local_dir(root_dir(cfg))]:
        if _inside(p, lib) or _inside(lib, p):
            raise ValueError("The sync folder can't be inside your downloads or library folders, nor hold one.")


NAME = "Hoard Sync"   # what a sync folder Hoard makes is called, unless you call it something else


def suggest(cfg: dict) -> str:
    """Where a new sync folder could go, to offer when there's none (it isn't made here): Hoard Sync beside the downloads
    folder, so on the drive you keep your assets on, else in Documents, else in your home folder. "" when none of
    those would do."""
    from .config import root_dir
    from .paths import documents_dir
    for parent in (root_dir(cfg).parent, documents_dir(), Path.home()):
        p = parent / NAME
        try:
            if parent.is_dir() and os.access(parent, os.W_OK) and not (p.exists() and not p.is_dir()):
                _check_place(p, cfg)
                return str(p)
        except (OSError, ValueError):
            continue
    return ""


def consider(cfg: dict, value: str) -> dict:
    """What a folder would be as the sync folder, before it's one: {"new": it isn't there, and would be made; "inside": how
    many things are in it, each to be a tile}, or {"error": why it can't be}. Nothing is made or changed."""
    from . import local
    p = Path(os.path.expandvars(str(value or "").strip())).expanduser()
    try:
        if p.is_absolute() and not os.path.lexists(p) and p.parent.is_dir():
            _check_place(p, cfg)
            return {"new": True, "inside": 0}
        p = check_folder(cfg, value)
        with os.scandir(p) as entries:
            return {"new": False, "inside": sum(not e.name.startswith(".") and e.name.lower() not in local.SKIP
                                                and not e.is_symlink() for e in entries)}
    except ValueError as e:
        return {"error": str(e)}
    except OSError as e:
        return {"error": f"That folder couldn't be read ({e.strerror or e})."}


def _inside(a: Path, b: Path) -> bool:
    """Is a the same folder as b, or inside it?"""
    try:
        a, b = Path(a).resolve(), Path(b).resolve()
    except OSError:
        return False
    return a == b or b in a.parents


def limit_words(limit: int) -> dict:
    """A limit as the page says it: {"gb": n} from a gigabyte, else {"mb": n}."""
    return {"gb": limit >> 30} if limit >= 1 << 30 else {"mb": limit >> 20}


def compressed(name: str) -> bool:
    """Whether a file is a compressed one (an archive, or a .unitypackage), which may be as big as a folder."""
    return name.lower().endswith(COMPRESSED)


def _load() -> dict:
    """What the last looks found: {"skipped": {path: [mtime_ns, size, why]}, "limits": [the limits then], "last":
    {...}}."""
    try:
        raw = json.loads((data_dir() / STATE).read_text("utf-8"))
        return raw if isinstance(raw, dict) and isinstance(raw.get("skipped"), dict) else {"skipped": {}}
    except (OSError, ValueError):
        return {"skipped": {}}


def _save(state: dict) -> None:
    """Keep what the last looks found."""
    from .safety import write_file_safely
    write_file_safely(data_dir() / STATE, json.dumps(state, ensure_ascii=False))


def _settled(path: str, is_file: bool, st: os.stat_result) -> bool:
    """Whether a file or folder in the sync folder has been still for SETTLE seconds: not still being copied in (a
    folder: nothing in it changed lately either)."""
    lately = time.time_ns() - SETTLE * 1_000_000_000
    if st.st_mtime_ns > lately:
        return False
    if is_file:
        return True
    for top, dirs, names in os.walk(path, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(top, d))]
        for n in [*names, *dirs]:
            try:
                if os.stat(os.path.join(top, n), follow_symlinks=False).st_mtime_ns > lately:
                    return False
            except OSError:
                continue
    return True


def _folder_size(folder: str, stop_at: int) -> int:
    """A folder's size in bytes, without following links; it stops counting once past stop_at."""
    total = 0
    for top, dirs, names in os.walk(folder, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(top, d))]
        for n in names:
            try:
                total += os.stat(os.path.join(top, n), follow_symlinks=False).st_size
            except OSError:
                continue
            if total > stop_at:
                return total
    return total


def scan(cfg: dict, root: Path) -> dict:
    """One look at the sync folder: what's new added, what's too big noted, what's gone marked.
    {"added": [names], "waiting": [names of what changed a moment ago, so may still be being copied: a look after takes
    them], "skipped": [{"name", "why"}], "gone": n, "error": why it couldn't be looked at, or None}."""
    from . import local
    from .downloader import Manifest, build_catalog
    out = {"added": [], "waiting": [], "skipped": [], "gone": 0, "error": None, "tasks": []}   # (tasks: big files, for tick to hand on)
    value = str(cfg.get("local_sync") or "").strip()
    if not value:
        return out
    folder = Path(value)
    state = _load()
    if on_network(folder) or reach.away([value], 3) or not folder.is_dir():
        out["error"] = f"The sync folder isn't there, or its drive doesn't answer: {folder}"
        _save({**state, "last": {"added": [], "gone": 0, "error": out["error"]}})   # (Settings says so)
        return out
    limits = [MAX_FILE, MAX_FOLDER, MAX_COMPRESSED]
    # (what was too big for other limits, as before they were raised, is measured again)
    skipped_before, skipped = (state.get("skipped") or {}) if state.get("limits") == limits else {}, {}
    handed_before, handed = state.get("handed") if isinstance(state.get("handed"), dict) else {}, {}
    have = local.added_sources(root)
    for entry in sorted(os.scandir(folder), key=lambda e: e.name.lower()):
        if entry.name.startswith(".hoard-adding-"):   # (Add to Hoard's copy, left by a Hoard that was stopped: explorer.py)
            _tidy_leftover(entry.path)
            continue
        if entry.name.startswith(".") or entry.name.lower() in local.SKIP or entry.is_symlink():
            continue
        try:
            where = str(Path(entry.path).resolve())
            # (the thing itself, not the listing's copy of it: on Windows a folder's listing keeps its entries' times
            # as they were, and NTFS brings them up to date late, so what was too big would look changed and be
            # measured again)
            st = os.stat(entry.path, follow_symlinks=False)
        except OSError:
            continue
        if where in have or entry.path in have:
            continue
        stamp = [st.st_mtime_ns, st.st_size]
        before = skipped_before.get(where)
        if isinstance(before, list) and before[:2] == stamp:   # (too big before, and not changed since: not read again)
            skipped[where] = before
            continue
        is_file = entry.is_file(follow_symlinks=False)
        if is_file and entry.name.lower().endswith(PARTIAL):
            continue   # (a download not finished: taken once it has, by its own name)
        if not _settled(entry.path, is_file, st):
            out["waiting"].append(entry.name)
            continue   # (still being copied in, maybe: a look after takes it, whole)
        if is_file and compressed(entry.name) and st.st_size > MAX_COMPRESSED:
            skipped[where] = [*stamp, OVER_BIG]
            continue
        if is_file and not compressed(entry.name) and st.st_size > MAX_FILE:
            skipped[where] = [*stamp, OVER_FILE]
            continue
        if not is_file and _folder_size(entry.path, MAX_FOLDER) > MAX_FOLDER:
            skipped[where] = [*stamp, OVER_BIG]
            continue
        if is_file and not _room_for(root, st.st_size):
            skipped[where] = [0, 0, NO_ROOM]   # (never its stamp: tried again at the next look, once there's room)
            continue
        if is_file and st.st_size > TASK_OVER:   # (copied by a task of its own: tick hands it on, once)
            was = handed_before.get(where)
            if not (isinstance(was, list) and len(was) > 2 and was[:2] == stamp and time.time() - was[2] < HANDED_AGAIN):
                out["tasks"].append(entry.path)
                was = [*stamp, int(time.time())]
            handed[where] = was
            continue
        try:
            local.add(cfg, root, entry.path, copy=is_file, catalog=False)
            out["added"].append(entry.name)
        except (OSError, local.CopyFailed) as e:   # (the drive, not the file: tried again at the next look)
            skipped[where] = [0, 0, str(e)]
        except ValueError as e:
            skipped[where] = [*stamp, str(e)]
    manifest, changed = Manifest(local.local_dir(root)), False
    for rec in manifest.assets.values():   # what came from the sync folder and has gone from it, marked (not removed)
        source = rec.get("source") or rec.get("location") if isinstance(rec, dict) else None
        if not source or not _inside(Path(source), folder):
            continue
        gone = not os.path.exists(source)
        out["gone"] += gone
        if bool(rec.get("sync_gone")) != gone:
            if gone:
                rec["sync_gone"] = True
            else:
                rec.pop("sync_gone", None)
            changed = True
    if changed:
        manifest.save()
    if out["added"] or changed:
        build_catalog(cfg, root)
    out["skipped"] = [{"name": Path(k).name, "why": v[2]} for k, v in skipped.items()]
    _save({"skipped": skipped, "limits": limits, "handed": handed,
           "last": {"added": out["added"][-50:], "gone": out["gone"], "error": out["error"]}})
    return out


def _room_for(root: Path, size: int) -> bool:
    """Whether the downloads' drive has room for a file this big, with ROOM to spare (when it can't be told: yes)."""
    try:
        return shutil.disk_usage(root).free >= size + ROOM
    except OSError:
        return True


def _tidy_leftover(path: str) -> None:
    """Delete Add to Hoard's half-made copy (.hoard-adding-*) once it's an hour old: one a stopped Hoard left."""
    try:
        if time.time() - os.stat(path, follow_symlinks=False).st_mtime > 3600 and os.path.isfile(path) and not os.path.islink(path):
            os.unlink(path)
    except OSError:
        pass


def tick(srv) -> dict | None:
    """The scheduled look (as Hoard starts, then every EVERY seconds): skipped while a job is using Local (in the main
    lane or the side lane), so the two never write its records at once. Not while Local is turned off in Settings,
    Features (issue #422): the folder is left as it is, and looked at again once Local is on."""
    from .config import feature_on
    if not str(srv.cfg.get("local_sync") or "").strip() or not feature_on(srv.cfg, "local"):
        return None
    from .config import root_dir
    with srv.side_jobs.held(frozenset({"local"})) as free:   # (Local alone: a download or a refresh starts meanwhile)
        if not free:
            return None
        done = scan(srv.cfg, root_dir(srv.cfg))
    if done["added"] or done["gone"]:
        srv.forget_index()
    for path in done.get("tasks") or []:   # (big files: copied by Add to Local's task, shown in Tasks, beside a download)
        srv.jobs.start("add-local", [], local={"path": path, "name": "", "creator": "", "note": "", "copy": True, "depth": 0})
    return done


def view(cfg: dict) -> dict:
    """For Settings: the sync folder, what wasn't added and why, and what the last look said."""
    state = _load()
    now = state.get("limits") == [MAX_FILE, MAX_FOLDER, MAX_COMPRESSED]   # (what was too big for older limits: not said)
    return {"folder": str(cfg.get("local_sync") or ""),
            "skipped": [{"name": Path(k).name, "why": v[2]} for k, v in (state.get("skipped") or {}).items()
                        if now and isinstance(v, list) and len(v) > 2][:200],
            "last": state.get("last") or {}}
