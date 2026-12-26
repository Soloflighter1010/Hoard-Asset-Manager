"""The list of projects: the Creator Companion's and ALCOM's, with what Hoard notes about each.

The list itself is theirs: settings.json's "userProjects", which both copy into vcc.liteDb when they start (and,
when a newer Creator Companion has dropped that key, vcc.liteDb alone). Hoard adds and removes projects there, so
the three programs keep one list. When the key is missing, Hoard writes it whole (every project vcc.liteDb has, and
the change), as ALCOM does, so neither program loses a project.

What only Hoard keeps (favourites, when you last opened a project from Hoard, and the products from your library you
put in it) is in vpm-projects.json in Hoard's own folder; a picture you chose for a project's tile is beside it, in
project-pictures/ (never in the project), and the picture of its scene that Hoard for Unity takes, for a project you
haven't chosen one for, is in project-scenes/.
"""
from __future__ import annotations

from .. import storage

import hashlib
import os
import re
import secrets
import threading
import time
from pathlib import Path

from ..paths import data_dir
from ..safety import DataFileError, chosen_picture, clean_text, picture_kind
from ..storage import read_document as read_json_file, write_document as write_file_safely
from . import environment
from .project import TYPE_NAMES, UNKNOWN, summary

STATE = "vpm-projects.json"
SHARED = "unity-projects.json"   # (share)
MAX_PRELOADED = 500
MAX_PROJECT_TAGS = 12   # a project's tags (issue #190), and its folder: Hoard's own, never the Creator Companion's
_lock = storage.metadata_lock
PICTURES = "project-pictures"
PICTURE_NAME = re.compile(r"[0-9a-f]{16}\.(?:png|jpg|webp)")   # a project's "picture": new each time it's chosen
SCENES = "project-scenes"
SCENE_NAME = re.compile(r"([0-9a-f]{16})-[0-9a-f]{1,16}\.jpg")   # a project's "scene": its id, and when it was taken
MAX_SCENE = 4 << 20              # bytes of one: Hoard for Unity's are well under 200 KB


def _key(path: str) -> str:
    """A project's folder as it's compared and kept (case and separators as the system compares them)."""
    return os.path.normcase(os.path.normpath(path))


# ---- Hoard's own notes

def _state_path() -> Path:
    """Where Hoard's own notes on projects are kept (vpm-projects.json)."""
    return data_dir() / STATE


def load_state(strict: bool = False) -> dict:
    """Hoard's notes on projects (favourites, folders and tags, what went in from your library, backup choices), or
    none. strict: notes that are there but can't be read raise (DataFileError, OSError) rather than read as none, for
    a change that deletes what they don't name (a project's pictures)."""
    try:
        raw = read_json_file(_state_path(), 16 << 20)
    except FileNotFoundError:
        return {"projects": {}}
    except (DataFileError, OSError):
        if strict:
            raise
        return {"projects": {}}
    projects = raw.get("projects") if isinstance(raw, dict) else None
    return {**(raw if isinstance(raw, dict) else {}), "projects": projects if isinstance(projects, dict) else {}}


def save_state(state: dict) -> None:
    """Write Hoard's notes on projects."""
    import json
    write_file_safely(_state_path(), json.dumps(state, indent=1, ensure_ascii=False))


def git_app() -> str:
    """The Git app you chose to open repositories in (its program's path), or "" (issue #299)."""
    app = load_state().get("git_app")
    return app if isinstance(app, str) and len(app) <= 1000 and Path(app).is_absolute() else ""


def git_trusted(path: str) -> str | None:
    """The fingerprint of a repository's settings that run programs, as you trusted them (hoard/vpm/git.py), or None."""
    got = (load_state().get("git_trusted") or {}).get(_key(path))
    return got if isinstance(got, str) else None


def trust_git(path: str, fingerprint: str | None) -> None:
    """Trust a repository's settings that run programs, as they are (their fingerprint); None forgets it."""
    with _lock:
        state = load_state()
        kept = state.get("git_trusted") if isinstance(state.get("git_trusted"), dict) else {}
        kept.pop(_key(path), None)
        if fingerprint:
            kept[_key(path)] = fingerprint
        state["git_trusted"] = dict(list(kept.items())[-500:])
        save_state(state)


def set_git_app(app: str) -> str:
    """Choose the Git app (a program, or a Mac's .app), or none (""); returns it."""
    app = str(app or "").strip().strip('"')
    if app and (len(app) > 1000 or not Path(app).is_absolute() or not (Path(app).is_file() or (app.endswith(".app") and Path(app).is_dir()))):
        raise ValueError("That isn't a program on this computer: choose the app itself (its .exe, or a Mac's .app).")
    with _lock:
        state = load_state()
        state["git_app"] = app
        save_state(state)
    return app


def backup_prefs() -> dict:
    """How the backups panel decides which backups are old, and where old ones were last moved to."""
    from . import backup
    raw = load_state().get("backups")
    raw = raw if isinstance(raw, dict) else {}
    keep = raw.get("keep") if raw.get("keep") in backup.KEEP_CHOICES else 3
    days = raw.get("days") if raw.get("days") in backup.DAYS_CHOICES else 30
    moved = raw.get("moved_to") if isinstance(raw.get("moved_to"), str) and Path(raw["moved_to"]).is_absolute() else ""
    return {"keep": keep, "days": days, "moved_to": moved}


def set_backup_prefs(**changes) -> dict:
    """Change how old backups are told apart, or where they were last moved to; returns the choices as they are now."""
    with _lock:
        state = load_state()
        state["backups"] = {**backup_prefs(), **changes}
        save_state(state)
        return backup_prefs()


def note(path: str, **changes) -> dict:
    """Change what Hoard notes about a project (favourite, opened, preloaded, ...), returning it."""
    with _lock:
        state = load_state()
        entry = state["projects"].setdefault(_key(path), {})
        entry["path"] = path
        for k, v in changes.items():
            if v is None:
                entry.pop(k, None)
            else:
                entry[k] = v
        if isinstance(entry.get("preloaded"), list):
            entry["preloaded"] = entry["preloaded"][-MAX_PRELOADED:]
        save_state(state)
        return entry


def organize(path: str, folder=None, tags=None) -> dict:
    """Issue #190: the folder a project is kept in on Hoard's list, and its tags, as you name them (ALCOM and the
    Creator Companion have only a favourite). folder: a name, or "" for none; tags: words, as tags are kept."""
    from ..tags import clean_tag
    changes: dict = {}
    if folder is not None:
        name = clean_text(folder if isinstance(folder, str) else "", 60)
        changes["folder"] = name or None
    if tags is not None:
        kept = list(dict.fromkeys(t for t in (clean_tag(x) for x in (tags if isinstance(tags, list) else [])[:40]) if t))
        changes["tags"] = kept[:MAX_PROJECT_TAGS] or None
    return note(path, **changes)


def forget(path: str) -> None:
    """Forget what Hoard noted about a project (a deleted one): its favourite, what was put in it, its picture, ..."""
    with _lock:
        state = load_state()
        if state["projects"].pop(_key(path), None) is not None:
            save_state(state)
            _tidy_pictures(state)
    forget_scene(path)


# ---- a picture for a project's tile, of your choosing

def pictures_dir() -> Path:
    """Where the pictures chosen for projects' tiles are kept (Hoard's own folder: nothing is written in a project)."""
    return data_dir() / PICTURES


def has_picture(name) -> bool:
    """Whether a project has this picture now (never one replaced, or left from notes that are gone)."""
    return any(isinstance(e, dict) and e.get("picture") == name for e in load_state()["projects"].values())


def picture_file(name) -> Path | None:
    """A project's picture (its "picture", as noted), if it's a name Hoard gives one and it's there."""
    if not (isinstance(name, str) and PICTURE_NAME.fullmatch(name)):
        return None
    f = pictures_dir() / name
    return f if f.is_file() and not f.is_symlink() else None


def set_picture(path: str, image) -> str | None:
    """Your own picture for a project's tile (safety.chosen_picture's image: its kind read from its bytes), or None
    to take it off; returns its name. Each picture chosen has a new name, so the page never shows an older one it
    kept. Raises ValueError with a plain explanation."""
    picture = chosen_picture(image) if image is not None else None
    with _lock:
        try:   # (notes that can't be read just now are never saved over, nor their pictures tidied away)
            state = load_state(strict=True)
        except (DataFileError, OSError):
            raise ValueError("Hoard's notes on your projects can't be read just now. Try again in a moment.") from None
        name = None
        if picture:
            data, kind = picture
            name = f"{secrets.token_hex(8)}.{kind}"
            pictures_dir().mkdir(parents=True, exist_ok=True)
            write_file_safely(pictures_dir() / name, data)
        entry = state["projects"].setdefault(_key(path), {})
        entry["path"] = path
        if name:
            entry["picture"] = name
        else:
            entry.pop("picture", None)
        try:
            save_state(state)
        except BaseException:
            if name:   # (not kept: no file left that nothing names)
                (pictures_dir() / name).unlink(missing_ok=True)
            raise
        _tidy_pictures(state)
    return name


def _tidy_pictures(state: dict) -> None:
    """Delete the pictures no project has any more (replaced, taken off, or their project deleted)."""
    keep = {e.get("picture") for e in state["projects"].values() if isinstance(e, dict)}
    try:
        found = list(pictures_dir().iterdir()) if pictures_dir().is_dir() else []
    except OSError:
        return
    for f in found:
        if f.name not in keep and PICTURE_NAME.fullmatch(f.name) and f.is_file() and not f.is_symlink():
            try:
                f.unlink()
            except OSError:
                pass


# ---- the picture of its scene (issue #775), which Hoard for Unity takes as Unity closes and as you save

def scene_id(path: str) -> str:
    """What the picture of a project's scene is called: made from its folder's path, as Hoard for Unity makes it
    (Editor/Core/ScenePicture.cs)."""
    return hashlib.sha256(_key(path).encode("utf-8", "surrogatepass")).hexdigest()[:16]


def scenes_dir() -> Path:
    """Where Hoard for Unity keeps them (Hoard's own folder: nothing is written in a project)."""
    return data_dir() / SCENES


def scene(path: str) -> str | None:
    """The picture of a project's scene, by a name that's new each time one is taken, so the page never shows an older one
    it kept; None when there's none, or what's there isn't one."""
    f = scenes_dir() / f"{scene_id(path)}.jpg"
    try:
        if f.is_symlink() or not f.is_file():
            return None
        held = f.stat()
        if not 0 < held.st_size <= MAX_SCENE:
            return None
        with open(f, "rb") as file:
            return f"{f.stem}-{held.st_mtime_ns:x}.jpg" if picture_kind(file.read(16)) == "jpg" else None
    except OSError:
        return None


def scene_file(name) -> tuple[str, Path] | None:
    """(the project, the file) of a picture of a scene, by the name scene() gave it: only while that's its project's, on
    the list."""
    said = SCENE_NAME.fullmatch(name) if isinstance(name, str) else None
    if not said:
        return None
    path = next((p for p in shared_paths()[0] if scene_id(p) == said[1]), None)
    return (path, scenes_dir() / f"{said[1]}.jpg") if path is not None and scene(path) == name else None


_reported: tuple = (None, {})   # what _uses last read, and the reports it read it from


def _uses() -> dict[str, list[tuple]]:
    """What each project uses, by Hoard for Unity's reports: {its path, as kept: [(store, name, the store's id)]}. Read again
    only when a report has changed: each tile's picture asks."""
    global _reported
    from .. import projects as reports
    try:
        with os.scandir(reports.projects_dir()) as found:
            now = sorted((f.name, f.stat().st_mtime_ns, f.stat().st_size) for f in found)
    except OSError:
        return {}
    if _reported[0] != now:
        uses: dict[str, list] = {}
        for r in reports.read_all():
            if r.get("path"):
                uses.setdefault(_key(r["path"]), []).extend((a["store"], a["name"], a.get("store_id")) for a in r["assets"])
        _reported = (now, uses)
    return _reported[1]


def private(paths: list[str]) -> set[str]:
    """Of these projects, those whose scene may show a product in your hidden library: Hoard for Unity says it uses one, or
    Hoard put one in it; or Hoard for Unity has said nothing of it, so it can't be told."""
    from ..marks import MarkStore
    from ..tags import tag_key
    hidden = MarkStore().keys("hidden") if paths else ()
    if not hidden:
        return set()
    uses, noted, out = _uses(), load_state()["projects"], set()
    for path in paths:
        k = _key(path)
        put = noted.get(k, {}).get("preloaded") if isinstance(noted.get(k), dict) else None
        put_in = {i.get("tag_key") for i in put if isinstance(i, dict)} if isinstance(put, list) else set()
        if k not in uses or not hidden.isdisjoint(put_in) or any(tag_key(*a) in hidden for a in uses[k]):
            out.add(path)
    return out


def forget_scene(path: str) -> None:
    """Delete the picture of a project's scene."""
    try:
        (scenes_dir() / f"{scene_id(path)}.jpg").unlink(missing_ok=True)
    except OSError:
        pass   # (it's only a picture: Hoard for Unity replaces it, and nothing shows it for a project that's gone)


def add_preloaded(path: str, items: list[dict]) -> None:
    """Note products from the library that went into a project (for its credits and the page)."""
    with _lock:
        state = load_state()
        entry = state["projects"].setdefault(_key(path), {"path": path})
        have = entry.get("preloaded") if isinstance(entry.get("preloaded"), list) else []
        known = {(i.get("tag_key"), i.get("file")) for i in have if isinstance(i, dict)}
        for i in items:
            if (i.get("tag_key"), i.get("file")) not in known:
                have.append({**i, "when": time.strftime("%Y-%m-%dT%H:%M:%S")})
        entry["preloaded"] = have[-MAX_PRELOADED:]
        save_state(state)


def remove_preloaded(path: str, tag_key: str) -> list[dict]:
    """Issue #378: forget a product put in a project (taken out again); returns what was noted of it."""
    with _lock:
        state = load_state()
        entry = state["projects"].get(_key(path))
        have = entry.get("preloaded") if entry and isinstance(entry.get("preloaded"), list) else []
        gone = [i for i in have if isinstance(i, dict) and i.get("tag_key") == tag_key]
        if gone:
            entry["preloaded"] = [i for i in have if not (isinstance(i, dict) and i.get("tag_key") == tag_key)]
            save_state(state)
        return gone


# ---- the shared list

def shared_paths(settings: environment.Settings | None = None) -> tuple[list[str], dict[str, dict]]:
    """(the projects, in their order; vcc.liteDb's record of each, by path)."""
    settings = settings or environment.Settings.load()
    db = environment.database(settings.folder)
    records = {_key(d["Path"]): d for d in db["projects"] if isinstance(d.get("Path"), str)}
    listed = settings.user_projects()
    if listed is None:
        listed = [d["Path"] for d in db["projects"] if isinstance(d.get("Path"), str)]
    return listed, records


def projects(progress=None) -> list[dict]:
    """Every project for the page: name, folder, Unity, kind, favourite, when made and opened, whether the folder is
    still there; most recently opened first. progress(how many there are) gives a function to call with how many
    are read (issue #200: Projects' splash counts them)."""
    try:
        settings = environment.Settings.load()
    except DataFileError as e:
        raise environment.DataFileError(f"The Creator Companion's settings can't be read ({e}).") from None
    listed, records = shared_paths(settings)
    state = load_state()["projects"]
    out, seen = [], set()
    tick = progress(len(listed)) if progress else None
    for n, path in enumerate(listed, 1):
        if tick:
            tick(n)
        k = _key(path)
        if k in seen:
            continue
        seen.add(k)
        record, mine = records.get(k, {}), state.get(k, {})
        info = summary(path)
        kind = info["type"] if info["type"] is not None else record.get("Type", UNKNOWN)
        opened = max(_ms(record.get("LastModified")), _iso_ms(mine.get("opened")))
        out.append({
            "path": path, "name": clean_text(Path(path).name, 200) or path,
            "exists": info["exists"], "unity": info["unity"] or (record.get("UnityVersion") if isinstance(record.get("UnityVersion"), str) else None),
            "type": kind, "type_name": TYPE_NAMES.get(kind, "Unknown"),
            "favorite": bool(mine["favorite"]) if "favorite" in mine else record.get("Favorite") is True,
            "created": _ms(record.get("CreatedAt")) or None, "opened": opened or None,
            "preloaded": len(mine.get("preloaded") or []),
            "packages": info.get("packages") or [],   # (its own, for Add packages' Used most: issue #375)
            "git": info["exists"] and os.path.exists(os.path.join(path, ".git")),   # (its own repository: issue #296)
            "folder": clean_text(mine.get("folder") if isinstance(mine.get("folder"), str) else "", 60) or None,   # (#190)
            "tags": [t for t in mine.get("tags") or [] if isinstance(t, str)][:MAX_PROJECT_TAGS] if isinstance(mine.get("tags"), list) else [],
            "picture": mine["picture"] if picture_file(mine.get("picture")) else None,   # (its tile's, as you chose)
            "scene": scene(path),   # (or this, without one: issue #775)
        })
    out.sort(key=lambda p: (p["opened"] or 0), reverse=True)
    kept_private = private([p["path"] for p in out if p["scene"]])
    for p in out:
        p["scene_private"] = p["path"] in kept_private
    share(out)
    return out


def share(found: list[dict]) -> None:
    """Say which Unity projects Hoard has, for Hoard for Blender: unity-projects.json in Hoard's own folder, sealed so it
    can tell that Hoard wrote it (docs/DATA-FORMATS.md). Written when it says something new. The picture of a project's
    scene is named where it's the one Hoard shows, and never where it may show a product of your hidden library."""
    import json
    from ..safety import seal, write_file_safely as write
    doc = seal({"format": "hoard-unity-projects", "version": 1, "projects": [
        {"name": p["name"], "path": p["path"], "unity": p["unity"], "picture": p["picture"], "opened": p["opened"],
         "scene": None if p["picture"] or p.get("scene_private") else p.get("scene")} for p in found if p["exists"]]})
    data, file = json.dumps(doc, indent=1, ensure_ascii=False), data_dir() / SHARED
    try:
        if not file.is_file() or file.read_text("utf-8") != data:
            write(file, data)
    except (OSError, ValueError):
        pass   # (Blender lists what it was told before)


def _ms(value) -> int:
    """A time from the Creator Companion's database, in milliseconds (0 when there's none)."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _iso_ms(value) -> int:
    """A time Hoard noted (ISO 8601), in milliseconds (0 when it can't be read)."""
    if not isinstance(value, str):
        return 0
    try:
        return int(time.mktime(time.strptime(value[:19], "%Y-%m-%dT%H:%M:%S")) * 1000)
    except (ValueError, OverflowError):
        return 0


def add(path: str) -> None:
    """List a project (first, as ALCOM adds them)."""
    with _lock:
        settings = environment.Settings.load()
        listed, _ = shared_paths(settings)
        listed = [p for p in listed if _key(p) != _key(path)]
        settings.set_projects([path] + listed)
        settings.save()


def path_key(path: str) -> str:
    """A project's folder as the list compares it (_key), for another module."""
    return _key(path)


def listed_keys() -> set[str]:
    """The projects listed now, as the list compares them."""
    return {_key(p) for p in shared_paths()[0]}


def add_many(paths: list[str]) -> None:
    """List several projects at once (issue #477): first, in the order given, as add() lists one; saved once."""
    with _lock:
        settings = environment.Settings.load()
        listed, _ = shared_paths(settings)
        new = list({_key(p): p for p in paths}.values())
        keys = {_key(p) for p in new}
        settings.set_projects(new + [p for p in listed if _key(p) not in keys])
        settings.save()


# Issue #477: the Unity projects in a folder of them, looked for this many folders down, and in this many folders at
# most (a project's own folders aren't looked in; nor are hidden ones, nor links).
FIND_DEPTH, FIND_MOST = 2, 2000


def find_projects(folder: Path) -> dict:
    """The Unity projects in a folder (it, or the folders in it, FIND_DEPTH down), for adding them all at once (issue
    #477): {"projects": [{"path", "name", "unity", "listed"}], "others": folders in it with no project in them,
    "more": whether it stopped at FIND_MOST folders}. Raises ValueError for a folder that can't be read."""
    from .project import is_project, read_unity_version
    if not folder.is_absolute() or not folder.is_dir():
        raise ValueError("Choose a folder, by its full path.")
    listed = listed_keys()
    found, looked, others, more = [], 0, 0, False

    def one(path: Path) -> None:
        """A project found: its name, Unity version, and whether it's listed already."""
        version, _ = read_unity_version(path)
        found.append({"path": str(path), "name": path.name, "unity": str(version) if version else "",
                      "listed": _key(str(path)) in listed})

    def walk(here: Path, level: int) -> bool:
        """Look in here's folders; whether any project was found under it."""
        nonlocal looked, others, more
        try:
            entries = sorted((e for e in os.scandir(here) if not e.name.startswith(".")), key=lambda e: e.name.casefold())
        except OSError:
            return False
        any_here = False
        for e in entries:
            try:
                if not e.is_dir(follow_symlinks=False):
                    continue
            except OSError:
                continue
            if looked >= FIND_MOST:
                more = True
                return any_here
            looked += 1
            path = Path(e.path)
            if is_project(path):
                one(path)
                any_here = True
            elif level < FIND_DEPTH and walk(path, level + 1):
                any_here = True
            elif level == 1:
                others += 1
        return any_here

    if is_project(folder):
        one(folder)
    else:
        try:
            os.scandir(folder).close()
        except OSError as e:
            raise ValueError(f"That folder can't be read: {e.strerror or e}.") from None
        walk(folder, 1)
    return {"projects": found, "others": others, "more": more}


def remove(path: str) -> bool:
    """Take a project off the list (its folder is left alone)."""
    with _lock:
        settings = environment.Settings.load()
        listed, _ = shared_paths(settings)
        kept = [p for p in listed if _key(p) != _key(path)]
        if len(kept) == len(listed):
            return False
        settings.set_projects(kept)
        settings.save()
        return True


def rename(old: str, new: str) -> None:
    """A project's folder renamed (issue #290): the list (settings.json) has it where it was, by its new path, and
    Hoard's notes on it (favourite, folder and tags, what went in from your library) follow it."""
    with _lock:
        settings = environment.Settings.load()
        listed, _ = shared_paths(settings)
        settings.set_projects([new if _key(p) == _key(old) else p for p in listed])
        settings.save()
        state = load_state()
        entry = state["projects"].pop(_key(old), None)
        if entry is not None:
            state["projects"][_key(new)] = {**entry, "path": new}   # (over notes kept for one taken off the list there)
            save_state(state)
            _tidy_pictures(state)
        if scene_id(old) != scene_id(new):   # (they're one when only its capitals changed, on Windows)
            forget_scene(new)   # (one left from a project that was there)
            try:
                os.replace(scenes_dir() / f"{scene_id(old)}.jpg", scenes_dir() / f"{scene_id(new)}.jpg")
            except OSError:
                pass   # (it had none, or Hoard for Unity takes another as Unity closes)


def find(path: str) -> str | None:
    """The list's own copy of a project's path (the one in settings.json), or None when it isn't on the list."""
    listed, _ = shared_paths()
    return next((p for p in listed if _key(p) == _key(path)), None)
