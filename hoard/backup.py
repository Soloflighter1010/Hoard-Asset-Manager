"""Backup and restore (Settings, Backup): what you've set up in Hoard, in one file, to keep or to move to another
computer.

A backup holds your settings (the downloads folder and other library folders as places, used only where they exist and suit),
your tags, sets, archive and removed choices, and your library list, without its download links. Hidden products,
with the PIN and recovery words that hide them (as their slow hashes, never the words), go in only while the hidden
library is unlocked: a backup made while it's locked leaves them out, so the file never names them.

It never holds your store sign-ins, your itch.io key, the key Hoard seals its records with, your sets' short links
(their keys, and the tokens that delete them, stay on this computer: a restore keeps this computer's), or anything
downloaded: sign in to your stores again on the new computer, and copy the downloads folder yourself.

Restoring checks everything in the file the way Hoard checks what you change in Settings, saves a backup of how
things were first (so a restore can be undone), and replaces your settings, tags, sets and choices with the
backup's. The library list fills in only stores that have nothing listed yet: a store already read here is newer.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

from . import __version__
from .paths import documents_dir

FORMAT = {"format": "hoard-backup", "version": 1}
MAX_BYTES = 64 * 1024 * 1024
# (never browser_path: a program on one computer, chosen there in Settings, never by restoring a backup)
SETTINGS = ("browser_channel", "offline_images", "store_tags", "file_rules", "ask_files", "check_for_updates", "beta_updates", "close_to_taskbar",
            "notify_found", "device_events", "notify_counts_only", "apprise_events", "notify_delivery", "notify_digest_at",
            "price_rule", "price_min_pct", "routine_hours", "download_retries", "keep_previous", "new_days", "display",
            "request_delay", "payhip_shops", "stores")
ITEM_FIELDS = ("store", "id", "name", "creator", "creator_url", "thumbnail", "url", "variants", "archived", "gift",
               "added")   # not download_url or files: those are links to download what you bought


def _listed(item: dict) -> dict:
    """A product as a backup keeps it (ITEM_FIELDS). Its link is left out when it's the download page itself (a
    Gumroad purchase's, a receipt's among them: anyone with it can download what you bought)."""
    out = {k: item.get(k) for k in ITEM_FIELDS}
    if out.get("url") and (out["url"] == item.get("download_url") or "gumroad.com/d/" in str(out["url"])
                           or "gumroad.com/r/" in str(out["url"])):
        out["url"] = None
    return out


class BackupError(ValueError):
    """A file that isn't a Hoard backup, or one Hoard can't use."""


def backups_dir() -> Path:
    """Where backups go: a folder in Documents, outside Hoard's own, so uninstalling Hoard leaves them; or where you
    moved it to (issue #385)."""
    from .paths import placed
    return placed("backups") or documents_dir() / "Hoard backups"


# What Settings shows for Appearance that Hoard works out each time (every theme's colours and names), not what you
# chose: it made each backup about 14 KB bigger, and restoring never took it.
WORKED_OUT = ("theme_css", "themes", "theme_groups", "look", "shaped", "shape")


def _display(settings: dict) -> dict:
    """Appearance as you set it, for a backup (WORKED_OUT left out)."""
    d = settings.get("display")
    return {"display": {k: v for k, v in d.items() if k not in WORKED_OUT}} if isinstance(d, dict) else {}


def make(cfg: dict, settings: dict, lib, unlocked: bool) -> dict:
    """The backup, as a document. settings: what Settings shows (server.public_settings)."""
    from .marks import MarkStore
    from .sets import SetStore
    from .tags import TagStore, key_resolver
    from . import libraries
    from .config import root_dir
    marks = MarkStore().load()
    items, stores = lib.snapshot()
    # locked: hidden products are left out of everything, not just the marks (their keys are their names)
    out = set() if unlocked else set(marks["hidden"])
    chosen = {k: sorted(marks[k] - out) for k in ("archived", "unarchived", "removed")}
    if unlocked and marks.get("pin"):
        chosen.update(hidden=sorted(marks["hidden"]), pin=marks["pin"], recovery=marks["recovery"])
    tags = TagStore().load()
    for field in ("items", "excluded"):
        tags[field] = {k: v for k, v in tags[field].items() if k not in out}
    key_of = key_resolver()
    items = [i for i in items if key_of(i["store"], i["name"], i.get("id")) not in out]
    counts = {}
    for i in items:
        counts[i["store"]] = counts.get(i["store"], 0) + 1
    kept_sets = SetStore().load()
    targets = {k: t for k, t in (kept_sets.get("targets") or {}).items() if k not in out}   # (issue #457's target prices)
    return {
        **FORMAT, "made": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "hoard": __version__,
        "settings": {**{k: settings[k] for k in SETTINGS if k in settings}, **_display(settings), "root": str(root_dir(cfg)),
                     "library_folders": [str(f) for f in libraries.other_folders(cfg)]},
        "tags": tags,
        "sets": [{**{k: v for k, v in s.items() if k != "short"}, "items": [k for k in s["items"] if k not in out],
                  **({"products": {k: p for k, p in s["products"].items() if k not in out}} if s.get("products") else {})}
                 for s in kept_sets["sets"]],
        **({"targets": targets} if targets else {}),
        "marks": chosen,
        "library": {"items": [_listed(i) for i in items],
                    "stores": {s: {**{k: v for k, v in info.items() if k in ("updated", "first_read", "source")},
                                   **({"count": counts.get(s, 0)} if "count" in info else {})}
                               for s, info in stores.items()}},
    }


def save(doc: dict, folder: Path | None = None, label: str = "") -> Path:
    """Write a backup to a new file (never over another) and return where it went."""
    from .safety import write_file_safely
    folder = folder or backups_dir()
    folder.mkdir(parents=True, exist_ok=True)
    stem = f"Hoard backup {time.strftime('%Y-%m-%d %H%M')}{label}"
    path, n = folder / f"{stem}.json", 2
    while path.exists():
        path, n = folder / f"{stem} ({n}).json", n + 1
    write_file_safely(path, json.dumps(doc, ensure_ascii=False, indent=1))
    return path


def read(data: bytes | str) -> dict:
    """A backup file's contents, checked to be one. Raises BackupError."""
    if len(data) > MAX_BYTES:
        raise BackupError("That file is far larger than a Hoard backup.")
    try:
        doc = json.loads(data)
    except (ValueError, RecursionError, UnicodeDecodeError):
        raise BackupError("That isn't a Hoard backup (it can't be read as one).") from None
    if not isinstance(doc, dict) or doc.get("format") != FORMAT["format"]:
        raise BackupError("That isn't a Hoard backup.")
    if not isinstance(doc.get("version"), int) or doc["version"] > FORMAT["version"]:
        raise BackupError("That backup was made by a newer Hoard. Update Hoard, then restore it.")
    return doc


def summary(doc: dict) -> dict:
    """What a backup holds, counted, for the page to ask about before restoring it."""
    from .sets import SetStore
    from .tags import TagStore
    marks = doc.get("marks") if isinstance(doc.get("marks"), dict) else {}
    lib = doc.get("library") if isinstance(doc.get("library"), dict) else {}
    return {
        "made": doc.get("made") if isinstance(doc.get("made"), str) else None,
        "hoard": doc.get("hoard") if isinstance(doc.get("hoard"), str) else None,
        "tags": len(TagStore.sanitize(doc.get("tags"))["tags"]),
        "sets": len(SetStore.sanitize({"sets": doc.get("sets")})["sets"]),
        "items": len(lib.get("items")) if isinstance(lib.get("items"), list) else 0,
        "hidden": isinstance(marks.get("hidden"), list) and isinstance(marks.get("pin"), dict),
        "settings": isinstance(doc.get("settings"), dict),
    }


def store_items(doc: dict, store: str) -> int:
    """How many of one store's products a backup's library list has (to ask before bring_back)."""
    return len(_store_items(doc, store))


def _store_items(doc: dict, store: str) -> list[dict]:
    """One store's products in a backup's library list, as the file has them (checked by bring_back)."""
    lib_doc = doc.get("library") if isinstance(doc.get("library"), dict) else {}
    items = lib_doc.get("items") if isinstance(lib_doc.get("items"), list) else []
    return [i for i in items if isinstance(i, dict) and i.get("store") == store]


def bring_back(doc: dict, lib, store: str, folders: list[Path]) -> dict:
    """One store's products from a backup's library list, put back in the library and nothing else from it: for a
    store Hoard no longer reaches (stores/policy.py), whose list can't be read again (5.2.1 removed Jinxxy's when Hoard
    started again). A product listed here now stays as it is; the backup's others are added, as imported. Each one's
    picture, which can't be fetched from that store, is taken from its downloaded folder (folders: the downloads
    folder and the other library folders), where there is one: for each of its products listed, so one brought back
    before gets its picture too. Returns {"items": added, "pictures": given one}."""
    clean = lib.sanitize({"items": _store_items(doc, store), "stores": {}})
    have, _ = lib.snapshot()
    here = {i["key"] for i in have if i["store"] == store}
    new = [i for i in clean["items"] if i["store"] == store and i["key"] not in here]
    if new:
        lib.merge_store(store, new)
    listed = [i for i in lib.snapshot()[0] if i["store"] == store]   # (again: one brought back before gets its picture too)
    return {"items": len(new), "pictures": _pictures_from_downloads(store, listed, folders)}


def _pictures_from_downloads(store: str, items: list[dict], folders: list[Path]) -> int:
    """Give each item a picture from its downloaded folder (the downloader's _thumbnail, else a preview-looking image
    among its files), saved where the library keeps the picture at its address: matched by its library id, else by
    its name and creator. Never through a link out of a folder; one already saved stays. Returns how many were given
    one."""
    import hashlib
    from .downloader import STORE_DIRS, read_manifests
    from .downloads import _thumbnail
    from .library import IMAGE_TYPES, picture_type, saved_picture_file
    from .paths import THUMB_DIR
    from .safety import UnsafePath, open_under, safe_join, write_file_safely
    found = {}   # library id, or "name:" + its name and creator, folded -> (folder, the picture's path in it)
    for base in folders:
        for rec in read_manifests(base):
            if rec["store"] != STORE_DIRS[store] or rec.get("location") or not rec.get("folder"):
                continue
            folder = safe_join(base / rec["store"], rec["folder"])
            files = rec.get("files") or {}
            files = [f.get("path") if isinstance(f, dict) else f for f in (files.values() if isinstance(files, dict) else files)]
            files = [f for f in files if isinstance(f, str) and f]
            picture = _thumbnail(folder, files) if folder is not None and folder.is_dir() else None
            if not picture:
                continue
            named = "name:" + _who(rec.get("name"), rec.get("creator")) if rec.get("name") else ""
            for key in (str(rec.get("library_id") or ""), named):
                if key:
                    found.setdefault(key, (folder, picture))
    given = 0
    for item in items:
        url = item.get("thumbnail")
        got = found.get(str(item.get("id") or "")) or found.get("name:" + _who(item["name"], item.get("creator")))
        if not url or not got:
            continue
        h = hashlib.sha1(url.encode(), usedforsecurity=False).hexdigest()
        if saved_picture_file(h):
            continue
        try:
            with open_under(got[0], got[1]) as fh:
                data = fh.read(15 * 1024 * 1024 + 1)
        except (UnsafePath, OSError):
            continue
        ctype = picture_type(data)
        if len(data) > 15 * 1024 * 1024 or ctype not in IMAGE_TYPES:
            continue
        THUMB_DIR.mkdir(parents=True, exist_ok=True)
        write_file_safely(THUMB_DIR / f"{h}.{IMAGE_TYPES[ctype]}", data)
        given += 1
    return given


def _who(name, creator) -> str:
    """A product's name and creator, folded, to match a download to a listed product that has no id in common."""
    return f"{str(name or '').casefold()}\n{str(creator or '').casefold()}"


def restore(doc: dict, cfg: dict, lib, apply_settings, add_folder, dropped_short=None) -> dict:
    """Put a backup's contents in place. apply_settings(cfg, change) checks settings as Settings does (raising
    ValueError), returning the change to make; add_folder(path) adds a library folder (raising ValueError);
    dropped_short(record) is given the short link of each set here that the backup doesn't have, which the restore
    takes away (so its link can be deleted: nothing else could). Returns {"settings": [what was taken], "skipped":
    [what wasn't, and why], "items": library items added}."""
    from . import libraries
    from .config import deep_merge
    from .marks import KINDS, MarkStore, _SCRYPT
    from .sets import SetStore
    from .tags import TAG_KEY_RX, TagStore
    report = {"settings": [], "skipped": [], "items": 0}
    given = doc.get("settings") if isinstance(doc.get("settings"), dict) else {}
    for key in SETTINGS:
        if key not in given:
            continue
        try:
            deep_merge(cfg, apply_settings(cfg, {key: given[key]}))
            report["settings"].append(key)
        except (ValueError, TypeError, AttributeError):
            report["skipped"].append(f"the setting {key}, which isn't one this Hoard can use")
    root = given.get("root")
    if isinstance(root, str) and root:
        try:
            deep_merge(cfg, apply_settings(cfg, {"root": str(libraries.check_restored_root(root))}))
            report["settings"].append("root")
        except ValueError as e:
            report["skipped"].append(f"the downloads folder {root[:200]}, because {e}")
    for folder in given.get("library_folders") if isinstance(given.get("library_folders"), list) else []:
        try:
            add_folder(str(folder)[:1000])
        except ValueError as e:
            report["skipped"].append(f"the library folder {str(folder)[:200]} ({e})")
    from . import sets as _sets, tags as _tags
    marks = doc.get("marks") if isinstance(doc.get("marks"), dict) else {}
    # a backup made while locked has nothing of the hidden products here: their tags, sets and choices stay as they are
    keep = set() if isinstance(marks.get("pin"), dict) else set(MarkStore().keys("hidden"))
    if isinstance(doc.get("tags"), dict):
        with _tags._tag_lock:
            given, had = TagStore.sanitize(doc["tags"]), TagStore().load()
            for field in ("items", "excluded"):
                for k in keep & set(had[field]):
                    given[field][k] = had[field][k]
                    for t in had[field][k]:
                        given["tags"].setdefault(t, had["tags"].get(t) or {"match": None})
            TagStore()._save(TagStore.sanitize(given))
    if isinstance(doc.get("sets"), list):
        with _sets._lock:
            now = SetStore().load()
            given, had = SetStore.sanitize({"sets": doc["sets"]}), {s["id"]: s for s in now["sets"]}
            for gone in set(had) - {s["id"] for s in given["sets"]}:
                if had[gone].get("short") and dropped_short:
                    dropped_short(had[gone]["short"])
            for s in given["sets"]:
                before = had.get(s["id"]) or {"items": []}
                s["items"] += [k for k in before["items"] if k in keep and k not in s["items"]]
                s["products"] = {**(s.get("products") or {}),
                                 **{k: p for k, p in (before.get("products") or {}).items() if k in keep}}
                s.pop("short", None)   # (short links aren't in backups: this computer's own stay with their sets)
                if before.get("short"):
                    s["short"] = before["short"]
            # the target prices (issue #457): the backup's, or (one made before them) this computer's, with the hidden
            # products' kept as they are; only those of products on a wishlist stay
            targets = doc.get("targets") if isinstance(doc.get("targets"), dict) else (now.get("targets") or {})
            given["targets"] = {**targets, **{k: t for k, t in (now.get("targets") or {}).items() if k in keep}}
            SetStore()._save(SetStore.sanitize(given))
    with MarkStore._lock:
        ms = MarkStore()
        now = ms.load()
        for kind in KINDS:
            if kind == "hidden" and not isinstance(marks.get("pin"), dict):
                continue   # a backup made while locked: the hidden library here stays as it is
            values = marks.get(kind) if isinstance(marks.get(kind), list) else []
            now[kind] = {v for v in values if isinstance(v, str) and TAG_KEY_RX.match(v)} | (now[kind] & keep)
        for field in ("pin", "recovery"):
            h = marks.get(field)
            if (isinstance(h, dict) and isinstance(h.get("salt"), str) and isinstance(h.get("hash"), str)
                    and all(h.get(k) == v for k, v in _SCRYPT.items())):
                now[field] = h
        ms._save(now)
    lib_doc = doc.get("library") if isinstance(doc.get("library"), dict) else {}
    clean = lib.sanitize({"items": lib_doc.get("items") if isinstance(lib_doc.get("items"), list) else [],
                          "stores": lib_doc.get("stores") if isinstance(lib_doc.get("stores"), dict) else {}})
    have, _ = lib.snapshot()
    listed = {i["store"] for i in have}
    for store_name in sorted({i["store"] for i in clean["items"]} - listed):
        mine = [i for i in clean["items"] if i["store"] == store_name]
        lib.merge_store(store_name, mine, kept=clean["stores"].get(store_name) or {})   # (when each was added, too)
        report["items"] += len(mine)
    return report
