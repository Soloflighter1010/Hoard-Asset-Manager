"""Local: your own packages, textures and materials, beside what you bought (issue #80).

A Local item is a folder (or a single file) you add from this computer. You choose, each time, whether Hoard copies
it into its own Local folder (inside the downloads folder) or lists it where it is:

- A copy is Hoard's, like a download: the routine checks cover it, and an editable copy can be made of it.
- An item listed where it is stays yours: Hoard reads it but never writes, moves or deletes anything there, and the
  routine checks leave it alone, since it's your working folder. Rescan picks up files you've added or removed.
  For its tile, a copy of one of its pictures is kept in Hoard's own Local folder (see keep_picture).
  Only a manifest Hoard sealed on this computer can name such a folder (see clean_manifest).

You can choose an item's picture (choose_picture): it's kept in Hoard's app-data folder (local-pictures/) and copied
as the item's _thumbnail.<ext> in Hoard's own folder for it, which the pages and Hoard for Unity show first.

Either way it's in Downloads (the Local tab), tagged and searched like the rest, and in catalog.json, so Hoard for
Unity can import it. Records are kept in Local/_manifest.json, as each store's are.
"""
from __future__ import annotations

import contextlib
import errno
import functools
import hashlib
import os
import re
import secrets
import shutil
import stat
import threading
import time
from pathlib import Path

from . import reach
from .common import log, now_iso
from .downloader import Manifest, STORE_DIRS, build_catalog, record_folder, valid_location
from .downloads import IMAGE_EXT, PREVIEW_HINT
from .paths import data_dir
from .safety import UnsafePath, _is_link, chosen_picture, clean_text, open_under, rel_to_path
from .storage import write_document as write_file_safely

LOCAL = STORE_DIRS["local"]
MAX_FILES = 20000
MOST_FILES = 500_000   # in Local altogether: its records and catalog.json stay a size Hoard, Unity and Blender read
MAX_PICTURE = 20 * 1024 * 1024   # bytes: a bigger image isn't copied for the picture
# system clutter (Finder's Icon\r holds a folder's custom icon: issue #411), and Hoard's own
SKIP = {".ds_store", "thumbs.db", "desktop.ini", "icon\r", "_manifest.json", "asset.json"}


class Stopped(ValueError):
    """A copy into Local given up part way, because it was stopped: nothing of it was kept."""


class CopyFailed(ValueError):
    """Copying a product into Local stopped part way (the disk filled up, say): nothing of it was kept or recorded,
    and adding it again later may work, unlike a ValueError about what was chosen."""


# a file's name the place it's copied to can't take (too long, say), or one that clashes with another file's on a
# system that ignores case: that file is left out, not the rest
NAME_ERRORS = (errno.EINVAL, errno.ENAMETOOLONG, errno.EEXIST)


# Local's records are read, changed and saved whole (_manifest.json): one change at a time, so none is saved over
# another's (Edit... beside a sync folder's look, an import, a rescan; issue #416). Held while a change is made.
WRITING = threading.RLock()


def _writes(change):
    """A change to Local's records, made holding WRITING."""
    @functools.wraps(change)
    def held(*args, **kwargs):
        """The change, made holding WRITING."""
        with WRITING:
            return change(*args, **kwargs)
    return held


def local_dir(root: Path) -> Path:
    """The Local folder in a library folder, where files added to Local are moved to."""
    return root / LOCAL


def pictures_dir() -> Path:
    """Where Hoard keeps the pictures chosen for Local products."""
    return data_dir() / "local-pictures"


def chosen_folders(root: Path) -> set[str]:
    """The catalog folders ("Local/...") of the items you chose a picture for."""
    try:
        keys = {f.stem for f in pictures_dir().iterdir()} if pictures_dir().is_dir() else set()
    except OSError:
        return set()
    if not keys or not (local_dir(root) / "_manifest.json").is_file():
        return set()
    return {f"{LOCAL}/{rec.get('folder')}" for key, rec in Manifest(local_dir(root)).assets.items() if key in keys}


def _chosen(key: str) -> Path | None:
    """The picture you chose for an item, if you did."""
    if not re.fullmatch(r"local-[0-9a-f]{12}", key or ""):
        return None
    for ext in (".png", ".jpg", ".webp"):
        f = pictures_dir() / (key + ext)
        if f.is_file() and not f.is_symlink():
            return f
    return None


def walk(source: Path) -> list[str]:
    """The files under source, as /-separated paths, without following links (a link is left out, as is anything
    that isn't a plain file) and without system clutter. Raises ValueError when there are too many."""
    found: list[str] = []
    for top, dirs, files in os.walk(source, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(top, d)))
        for name in sorted(files):
            if name.lower() in SKIP:
                continue
            full = os.path.join(top, name)
            try:
                st = os.stat(full, follow_symlinks=False)
            except OSError:
                continue
            if _is_link(st) or not stat.S_ISREG(st.st_mode):
                continue
            found.append(os.path.relpath(full, source).replace(os.sep, "/"))
            if len(found) > MAX_FILES:
                raise ValueError(f"That has more than {MAX_FILES:,} files. Add the folders inside it one at a time.")
    return found


def check_source(root: Path, path: str, copy: bool, around_ok: bool = False) -> Path:
    """The folder or file you typed, as a full path that's really there. Raises ValueError saying what's wrong.
    around_ok: a folder with Hoard's downloads folder inside it is fine (a folder of folders: split leaves that one
    out); added whole, it isn't: every download, Local itself too, would come into Local again."""
    text = str(path or "").strip().strip('"')
    if not text:
        raise ValueError("Enter the folder or file to add.")
    source = Path(os.path.expandvars(text)).expanduser()
    if not source.is_absolute():
        raise ValueError("Enter the full path, such as D:\\Packages\\My Textures.")
    source = Path(os.path.normpath(source))
    if os.path.islink(source):
        raise ValueError("That's a shortcut (a link). Choose the folder it leads to.")
    if not source.exists():
        raise ValueError("Nothing is there. Check the path.")
    inside = root.resolve()
    if source.resolve() == inside or inside in source.resolve().parents:
        raise ValueError("That's already inside Hoard's downloads folder.")
    if not around_ok and source.resolve() in inside.parents:
        raise ValueError("Hoard's downloads folder is inside that folder, so it would add everything Hoard has "
                         "downloaded. Choose the folder with your own things in it, or add each folder inside it "
                         "(Folders inside it).")
    if not copy and not source.is_dir():
        raise ValueError("To list something where it is, choose its folder. A single file can be copied in.")
    if not valid_location(str(source)):
        raise ValueError("Hoard can't use that path.")
    return source


MAX_SPLIT = 500   # packages one folder of folders can copy in at once (issue #109); listed where they are, any number
DEPTHS = (1, 2, 3)


def package(source: Path, guessed_creator: str = "") -> dict:
    """What adding a folder (or zip, or file) as one package names it, as add() does when nothing is typed: its
    asset-manifest.json's name and creator first, else its own name and guessed_creator; with "ready" when it has a
    manifest that checks out (Hoard ready), and then "note", what that fills in under For."""
    given = _from_manifest(source, None)
    name = clean_text(source.stem if source.is_file() else source.name, 300) or "Untitled"
    if not given:
        return {"name": name, "creator": clean_text(guessed_creator, 200), "ready": False}
    return {"name": given["name"], "creator": given["creator"], "ready": True, "note": given["note"]}


def _own(folder: str, inside: Path) -> bool:
    """Is this Hoard's own downloads folder (inside), or a folder it's in?"""
    here = Path(folder).resolve()
    return here == inside or here in inside.parents


def _folder_below(folder, depth: int, inside: Path) -> bool:
    """Is there a folder, depth levels down, that split() would find? (The first ends the look.)"""
    try:
        with os.scandir(folder) as entries:
            return any(e.is_dir(follow_symlinks=False) and not _own(e.path, inside)
                       and (depth == 1 or _folder_below(e.path, depth - 1, inside)) for e in entries)
    except OSError:
        return False


def _split_source(root: Path, path: str, depth: int, copy: bool) -> Path:
    """The folder to split, once it's checked it can be. Raises ValueError."""
    if depth not in DEPTHS or isinstance(depth, bool):
        raise ValueError("Choose how many levels down each package is.")
    source = check_source(root, path, copy, around_ok=True)
    if not source.is_dir():
        raise ValueError("To add each folder inside as its own package, choose a folder.")
    return source


def check_split(root: Path, path: str, depth: int, copy: bool) -> None:
    """Whether split() has something to add, said before the task that adds it: at once for folders listed where they are,
    of which there can be thousands (the task counts them). Raises ValueError."""
    if copy:
        split(root, path, depth, copy, name=0)
    elif not _folder_below(_split_source(root, path, depth, copy), depth, root.resolve()):
        raise ValueError(f"There are no folders {'inside it' if depth == 1 else f'{depth} levels down'}.")


def split(root: Path, path: str, depth: int, copy: bool, name: int | None = None, say=None, stop=None) -> dict:
    """Issue #109: the packages in a folder of folders. Each folder depth levels down is one package, named for
    itself; from two levels down, the folder above it is who made it (a Creator/Product layout). A package whose
    asset-manifest.json checks out is named as it says (package()). Files in the folders above are left out, and
    counted in "loose". Links are never followed. Raises ValueError, for more than MAX_SPLIT to copy too. name: only the
    first so many are named ("count" is always all of them); say(line) and stop: for a task, which can be stopped."""
    source = _split_source(root, path, depth, copy)
    stopped = lambda: stop is not None and stop.is_set()   # noqa: E731
    say = say or (lambda line: None)
    level, loose, inside = [source], 0, root.resolve()
    for _ in range(depth):
        below = []
        for n, folder in enumerate(level):
            if stopped():
                break
            if n % 200 == 199:
                say(f"Looking in {source.name}: {len(below)} folders so far")
            try:
                entries = sorted(os.scandir(folder), key=lambda e: e.name.lower())
            except OSError:
                continue
            for e in entries:
                if e.is_symlink():
                    continue
                if e.is_dir(follow_symlinks=False):
                    if not _own(e.path, inside):   # never Hoard's own downloads folder
                        below.append(Path(e.path))
                elif e.is_file(follow_symlinks=False) and e.name.lower() not in SKIP:
                    loose += 1
        level = below
        if copy and len(level) > MAX_SPLIT:
            raise ValueError(f"That's more than {MAX_SPLIT} packages to copy. List them where they are instead, or add the "
                             "folders inside it one at a time.")
    if not level and not stopped():
        raise ValueError(f"There are no folders {'inside it' if depth == 1 else f'{depth} levels down'}.")
    have, packages = added_sources(root) if name != 0 else set(), []
    for n, f in enumerate(level if name is None else level[:name]):
        if stopped():
            break
        if n % 200 == 199:
            say(f"Looking in {source.name}: {n + 1} of {len(level)} folders")
        packages.append({"path": str(f), "rel": f.relative_to(source).as_posix(),
                         **package(f, f.parent.name if depth >= 2 else ""), "added": str(f.resolve()) in have})
    return {"packages": packages, "count": len(level), "loose": loose}


SAVE_AFTER = 5.0   # seconds of adding before Local's records are saved (list_each)


def _files_in(manifest: Manifest) -> int:
    """How many files Local's records list."""
    return sum(len(r.get("files") or ()) for r in manifest.assets.values() if isinstance(r, dict))


def list_each(cfg: dict, root: Path, packages: list[dict], each, out: dict, say=lambda n, pkg: None, stop=None,
              top: str = "") -> None:
    """Each of split()'s packages listed where it is, however many there are, into out as it goes: "added" (how many) and
    "left" (["rel: why"]), so what was added is known however this ends. each(pkg) is what add() is told of it. Local's
    records are saved every SAVE_AFTER seconds, or less often than that as saving them takes longer (once for each
    package, a thousand took minutes), and as it's stopped, or something goes wrong. top: the folder they're all in: when
    it can't be reached any more the rest are left, rather than each waited for in turn."""
    n, span = 0, SAVE_AFTER
    over = lambda: n >= len(packages) or (stop is not None and stop.is_set())   # noqa: E731
    local_dir(root).mkdir(parents=True, exist_ok=True)
    while not over():
        with WRITING:
            manifest, fresh, since = Manifest(local_dir(root)), 0, time.monotonic()
            files = _files_in(manifest)
            try:
                while not over() and time.monotonic() - since < span:
                    if files >= MOST_FILES:
                        out["left"].append(f"The last {len(packages) - n}: Local has {files:,} files in it now, the most "
                                           "Hoard can keep track of.")
                        return
                    pkg, n = packages[n], n + 1
                    say(n, pkg)
                    try:
                        files += len(add(cfg, root, pkg["path"], copy=False, manifest=manifest, **each(pkg))["files"])
                        fresh += 1
                        continue
                    except ValueError as e:
                        out["left"].append(f"{pkg['rel']}: {e}")
                    except OSError as e:   # (one that can't be read is no reason to leave out the rest)
                        out["left"].append(f"{pkg['rel']}: {e.strerror or e}")
                    if top and not reach.is_there(top):
                        out["left"][-1] = (f"The last {len(packages) - n + 1}: {Path(top).name} can't be reached any more. Add it "
                                           "again once it can: only what isn't in Local yet is added.")
                        return
            finally:
                if fresh:
                    since = time.monotonic()
                    manifest.save()
                    span = max(SAVE_AFTER, 8 * (time.monotonic() - since))
                    out["added"] += fresh


def added_sources(root: Path) -> set[str]:
    """The folders and files already in Local, as added (copied in, or listed where they are), so adding a folder
    of folders again only adds what's new (issue #109). Packages added before Hoard kept this aren't known."""
    sdir = local_dir(root)
    if not (sdir / "_manifest.json").is_file():
        return set()
    out = set()
    wheres = [str(w) for rec in Manifest(sdir).assets.values() if isinstance(rec, dict)
              for w in [rec.get("source") or rec.get("location")] if w]
    # one on a drive that isn't connected now (where it's listed, or where a copy came from) is taken as it was
    # recorded: resolving it would wait on the drive
    away = reach.away(w for w in wheres if os.path.isabs(w))
    for where in wheres:
        if where in away:
            out.add(str(where))
        else:
            try:   # as split() compares it: resolved (a mapped drive, a junction or a link to the same folder)
                out.add(str(Path(where).resolve()))
            except (OSError, RuntimeError, ValueError):
                out.add(where)
    return out


@_writes
def add(cfg: dict, root: Path, path: str, name: str = "", creator: str = "", note: str = "", copy: bool = True,
        progress=None, catalog: bool = True, manifest: Manifest | None = None, page: tuple[str, str] | None = None,
        leave_out: frozenset = frozenset(), guessed_creator: str = "", group: str = "", stop=None) -> dict:
    """Add a folder or file to Local: copied into Hoard's Local folder, or listed where it is. Returns the record.
    Raises ValueError with a plain explanation. manifest: Local's records, open, to add this to and leave for the
    caller to save (another tool's library brought in saves them once, not once each); page: its page on a store,
    (store, page), as edit keeps it; leave_out: names of files at the top of the folder that aren't the product's (the
    other tool's own); guessed_creator: who made it, as a folder's name suggests (below what you typed, and what
    the asset's own asset-manifest.json says); group: one of Local's folders to put it in (issue #479), "" for none;
    stop: set, a copy is given up between files, and what was copied is deleted."""
    say = progress or (lambda line: None)
    source = check_source(root, path, copy)
    single = source.is_file()
    files = [source.name] if single else [f for f in walk(source) if f.lower() not in leave_out]
    if not files:
        raise ValueError("There are no files in that folder.")
    given = _from_manifest(source, None if single else files)   # (what its creator says of it: asset-manifest.json)
    name = (clean_text(name, 300) or (given or {}).get("name")
            or clean_text(source.stem if single else source.name, 300) or "Untitled")
    creator = (clean_text(creator, 200) or (given or {}).get("creator") or clean_text(guessed_creator, 200)
               or "You")
    note = clean_text(note, 300) or (given or {}).get("note") or ""
    page = page or (given or {}).get("page")
    sdir = local_dir(root)
    sdir.mkdir(parents=True, exist_ok=True)
    keep = manifest is None
    manifest = manifest if manifest is not None else Manifest(sdir)
    if keep and _files_in(manifest) + len(files) > MOST_FILES:
        raise ValueError(f"Local would have more than {MOST_FILES:,} files in it, the most Hoard can keep track of.")
    key = "local-" + secrets.token_hex(6)
    if copy:
        rec = manifest.record(key, creator, name)
    else:   # (nothing goes in a folder of its name: finding one no other has looks through them all)
        rec = manifest.assets[key] = {"key": key, "folder": f"_linked/{key}", "files": {}, "first_seen": now_iso()}
    try:
        return _add_to(cfg, root, manifest, key, rec, source, files, given, name, creator, note, page, group, copy, keep, catalog, say, stop)
    except BaseException:   # (nothing of one that isn't added is left in the records, for the next save to keep)
        manifest.assets.pop(key, None)
        raise


def _add_to(cfg, root, manifest, key, rec, source, files, given, name, creator, note, page, group, copy, keep, catalog, say, stop) -> dict:
    """add()'s record, filled in: what it is, and its files, copied in or listed where they are."""
    sdir, single = local_dir(root), source.is_file()
    rec.update(name=name, creator=creator, note=clean_text(note, 300) or None, url=None,
               source=str(source.resolve()))   # where it came from: adding a folder of folders again skips it (#109)
    if page:
        rec["page_store"], rec["page"] = page
    if given:   # (its kind and the avatars it fits, as a store's own tags are: suggestions; and which asset it is)
        if given["suggested_tags"]:
            rec["suggested_tags"] = given["suggested_tags"]
        rec["from_manifest"] = given["from_manifest"]
    if group_name(group):
        rec["group"] = group_name(group)
    base = source.parent if single else source
    if copy:
        dest = rel_to_path(sdir, rec["folder"])
        dest.mkdir(parents=True, exist_ok=True)
        made = []   # (each file this copied in, taken back if it can't all be)
        for n, rel in enumerate(files, 1):
            if stop is not None and stop.is_set():
                _take_back(made, dest, sdir)
                raise Stopped("Stopped. Nothing was added.")
            say(f"Copying {n:,} of {len(files):,}: {rel}")
            digest, target = hashlib.sha256(), None
            try:   # a name Hoard won't use (Preview?.png) leaves out that file, not the rest: they're kept, and recorded
                target = rel_to_path(dest, rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                with open_under(base, rel) as src, open(target, "xb") as out:
                    made.append(target)
                    for block in iter(lambda: src.read(1024 * 1024), b""):
                        digest.update(block)
                        out.write(block)
            except (UnsafePath, OSError, ValueError) as e:
                if isinstance(e, OSError) and e.errno not in NAME_ERRORS:   # (the disk, not the name: a full one, say)
                    _take_back(made, dest, sdir)
                    raise CopyFailed(f"There isn't room to copy {name} into Hoard's Local folder, so nothing was added. "
                                     "Make some room on that drive, then add it again."
                                     if e.errno in (errno.ENOSPC, getattr(errno, "EDQUOT", errno.ENOSPC)) else
                                     f"{rel} couldn't be copied ({e.strerror or e}), so nothing was added.") from None
                log(f"Local: left out {rel} ({e})")
                if made and made[-1] is target:   # (only this one's own copy, never a file it clashed with)
                    target.unlink(missing_ok=True)
                continue
            st = os.stat(target)
            rec["files"][f"f{n}"] = {"path": rel, "size": st.st_size, "sha256": digest.hexdigest(), "mtime_ns": st.st_mtime_ns}
        if (given or {}).get("thumbnail"):   # (the picture its manifest names, for its tile, as a store's is kept)
            from .asset_manifest import picture_of
            got = picture_of(source, given["thumbnail"], MAX_PICTURE)
            try:   # (a picture that can't be written, a full disk say, is no reason to lose what was copied)
                if got:
                    write_file_safely(dest / f"_thumbnail.{got[1]}", got[0], root=sdir)
            except OSError as e:
                log(f"Local: {source.name}'s picture wasn't kept: {e}")
    else:
        rec["location"] = str(source)
        rec["files"] = _listing(source, files)
        try:   # (as when it's copied: a picture that can't be written is no reason not to list it)
            keep_picture(sdir, rec, source, key)
        except OSError as e:
            log(f"Local: {source.name}'s picture wasn't kept: {e}")
    if not rec["files"]:
        raise ValueError("None of those files could be read.")
    if not keep:   # (the caller's to save, with the rest it adds)
        return rec
    manifest.save()
    if catalog:   # (several added together build it once, at the end)
        build_catalog(cfg, root)
    n = len(rec["files"])
    log(f"Local: added {name} ({n:,} {'file' if n == 1 else 'files'}, {'copied in' if copy else 'listed where it is'})")
    return rec


def _from_manifest(source: Path, files: list[str] | None) -> dict | None:
    """What a folder's or zip's asset-manifest.json says of it, for Local (asset_manifest.as_local), or None when it
    has none, or one that doesn't check out (then why is logged, and it's added as if it had none)."""
    from . import asset_manifest
    try:
        found = asset_manifest.find(source, files)
    except asset_manifest.ManifestError as e:
        log(f"Local: {source.name}'s {asset_manifest.NAME} isn't used: {e}")
        return None
    except (ValueError, OSError) as e:   # (a folder too big to list, or one that can't be read: its add says so,
        log(f"Local: {source.name}'s {asset_manifest.NAME} wasn't read: {e}")   # and the rest go on)
        return None
    return asset_manifest.as_local(found) if found else None


def _take_back(made: list[Path], dest: Path, sdir: Path) -> None:
    """The files a copy into Local made, deleted, with the product's folder (dest) and those made for them that are
    left empty (never one with anything else in it, nor Local's own folder)."""
    for target in made:
        with contextlib.suppress(OSError):
            target.unlink(missing_ok=True)
    for folder in sorted({t.parent for t in made} | {dest}, key=lambda f: len(f.parts), reverse=True):
        while folder != sdir and sdir in folder.parents:
            try:
                folder.rmdir()   # (only when it's empty)
            except OSError:
                break
            folder = folder.parent


@_writes
def add_dropped(cfg: dict, root: Path, staged: Path, filename: str, name: str = "", creator: str = "", note: str = "",
                page: tuple[str, str] | None = None, catalog: bool = True) -> dict:
    """Issue #456: a file dropped on Hoard's window, as the page sent it in (hoard/dropped.py's staged copy), added to
    Local as a product of its own: moved into its folder there (copied only when Local is on another drive), under
    the file's own name. name: the product's (its file's name without its ending, when it's left empty); page: its
    page on a store, (store, page). Returns the record; raises ValueError. The staged copy is gone either way."""
    try:
        filename = clean_text(filename, 150) or "file"
        name = clean_text(name, 300) or clean_text(Path(filename).stem, 300) or "Untitled"
        creator = clean_text(creator, 200) or "You"
        sdir = local_dir(root)
        sdir.mkdir(parents=True, exist_ok=True)
        manifest = Manifest(sdir)
        key = "local-" + secrets.token_hex(6)
        rec = manifest.record(key, creator, name)
        rec.update(name=name, creator=creator, note=clean_text(note, 300) or None, url=None)
        if page:
            rec["page_store"], rec["page"] = page
        dest = rel_to_path(sdir, rec["folder"])
        dest.mkdir(parents=True, exist_ok=True)
        target = rel_to_path(dest, filename)
        if os.path.lexists(target):   # (a new folder, so never: but a file is never put over another)
            raise ValueError(f"{filename} is there already.")
        shutil.move(str(staged), str(target))
        digest = hashlib.sha256()
        with open(target, "rb") as got:
            for block in iter(lambda: got.read(1024 * 1024), b""):
                digest.update(block)
        st = os.stat(target)
        rec["files"]["f1"] = {"path": filename, "size": st.st_size, "sha256": digest.hexdigest(), "mtime_ns": st.st_mtime_ns}
    except (UnsafePath, OSError) as e:
        raise ValueError(f"{filename} couldn't be added: {getattr(e, 'strerror', None) or e}") from None
    finally:
        with contextlib.suppress(OSError):
            staged.unlink()   # (moved already, unless it couldn't be)
    manifest.save()
    if catalog:
        build_catalog(cfg, root)
    log(f"Local: added {name} (dropped on Hoard's window)")
    return rec


def keep_picture(sdir: Path, rec: dict, source: Path, key: str = "") -> None:
    """An item listed where it is: a copy of one of its pictures in Hoard's Local folder, as _thumbnail.<ext>, for its
    tile. Pictures are only shown from inside the downloads folder, so the folder itself (yours, anywhere on this
    computer) is never served. The one you chose comes first (choose_picture), then one named like a preview, then
    any. Nothing in your folder is written; a picture that can't be read is skipped."""
    try:
        dest = rel_to_path(sdir, rec["folder"])
    except UnsafePath:
        return
    chosen = _chosen(key)
    if chosen:   # (choose_picture put it there: put back if it's gone)
        if not any(dest.glob("_thumbnail.*")):
            try:
                write_file_safely(dest / ("_thumbnail" + chosen.suffix), chosen.read_bytes(), root=sdir)
            except OSError:
                pass
        return
    preferred = (rec.get("from_manifest") or {}).get("thumbnail")   # (the one its manifest names, first)
    if preferred:
        from .asset_manifest import picture_of
        got = picture_of(source, preferred, MAX_PICTURE)
        if got:
            for old in dest.glob("_thumbnail.*") if dest.is_dir() else []:
                old.unlink(missing_ok=True)
            dest.mkdir(parents=True, exist_ok=True)
            write_file_safely(dest / f"_thumbnail.{got[1]}", got[0], root=sdir)
            return
    if made_in_blender(dest / "_thumbnail.png"):   # (you've seen it, and it shows the thing itself: any picture among its files may not)
        return
    images = [f["path"] for f in rec.get("files", {}).values() if Path(f["path"]).suffix.lower() in IMAGE_EXT
              and (f.get("size") or 0) <= MAX_PICTURE]
    images.sort(key=lambda rel: (not PREVIEW_HINT.search(Path(rel).stem), rel.count("/"), rel.lower()))
    for old in dest.glob("_thumbnail.*") if dest.is_dir() else []:
        old.unlink(missing_ok=True)
    for rel in images[:5]:
        try:
            with open_under(source, rel) as fh:   # never through a link out of your folder
                data = fh.read(MAX_PICTURE + 1)
        except (UnsafePath, OSError):
            continue
        if not data or len(data) > MAX_PICTURE:
            continue
        dest.mkdir(parents=True, exist_ok=True)
        write_file_safely(dest / ("_thumbnail" + Path(rel).suffix.lower()), data, root=sdir)
        return


def made_in_blender(picture: Path) -> bool:
    """Is this a picture Hoard for Blender drew of what you imported (issue #773)? It says so inside, at its start."""
    try:
        with open(picture, "rb") as fh:
            return b"tEXtSoftware\0Hoard for Blender" in fh.read(100)
    except OSError:
        return False


def _own_thumbnails(dest: Path, rec: dict) -> list[Path]:
    """The _thumbnail.* files Hoard keeps in an item's folder: never one of the item's own files."""
    mine = {str(f.get("path", "")).lower() for f in rec.get("files", {}).values()} if not rec.get("location") else set()
    try:
        found = list(dest.glob("_thumbnail.*")) if dest.is_dir() and not dest.is_symlink() else []
    except OSError:
        return []
    return [f for f in found if f.name.lower() not in mine and f.is_file() and not f.is_symlink()]


@_writes
def choose_picture(cfg: dict, root: Path, key: str, image, rec: dict | None = None) -> None:
    """Your own picture for an item's tile (safety.chosen_picture's image), or None to go back to one of its own.
    Copied as _thumbnail.<ext> into Hoard's folder for it: an item's copy in Local, or Local/_linked/... for one listed
    where it is, so nothing of yours is written. rec: its record, when it's in hand (not read again). Raises
    ValueError with a plain explanation."""
    sdir = local_dir(root)
    rec = rec if rec is not None else find(Manifest(sdir), key)
    if not re.fullmatch(r"local-[0-9a-f]{12}", key):
        raise ValueError("That isn't in Local any more.")
    try:
        dest = rel_to_path(sdir, rec["folder"])
    except UnsafePath:
        raise ValueError("Its folder can't be used any more.") from None
    if not rec.get("location") and not dest.is_dir():
        raise ValueError("Its folder isn't there any more.")
    if not rec.get("location") and any(str(f.get("path", "")).lower().startswith("_thumbnail.")
                                       for f in rec.get("files", {}).values()):
        raise ValueError("It has a _thumbnail picture of its own, which is the one shown. Change that file instead.")
    picture = chosen_picture(image) if image is not None else None
    if picture and picture[1] == "webp":   # (Hoard for Unity shows PNG and JPEG pictures)
        raise ValueError("Choose a PNG or JPEG picture.")
    for old in [*pictures_dir().glob(key + ".*"), *_own_thumbnails(dest, rec)]:
        old.unlink(missing_ok=True)
    if picture:
        data, kind = picture
        pictures_dir().mkdir(parents=True, exist_ok=True)
        write_file_safely(pictures_dir() / f"{key}.{kind}", data)
        write_file_safely(dest / f"_thumbnail.{kind}", data, root=sdir)
    elif rec.get("location") and not reach.is_away(rec["location"]):   # one of its own pictures again, as when it was
        try:                                                              # added (when its drive is connected)
            keep_picture(sdir, rec, record_folder(sdir, rec), key)
        except UnsafePath:
            pass
    log(f"Local: {'chose a picture for' if picture else 'took the chosen picture off'} {rec.get('name')}")


def _forget_picture(sdir: Path, rec: dict) -> None:
    """Remove the copy keep_picture made (with the asset.json Hoard keeps beside it), and its folder
    (Local/_linked/...) once that's empty."""
    try:
        dest = rel_to_path(sdir, rec["folder"])
    except UnsafePath:
        return
    for old in [*dest.glob("_thumbnail.*"), dest / "asset.json"] if dest.is_dir() and not dest.is_symlink() else []:
        if old.is_file() and not old.is_symlink():
            old.unlink(missing_ok=True)
    for d in (dest, dest.parent):
        if d != sdir and sdir in d.parents:
            try:
                d.rmdir()   # only when empty
            except OSError:
                pass


def _listing(folder: Path, files: list[str]) -> dict:
    """The record's file list: each file's path, size and when it last changed, skipping any that's gone or unsafe."""
    out = {}
    for n, rel in enumerate(files, 1):
        try:
            st = os.stat(rel_to_path(folder, rel), follow_symlinks=False)
        except (UnsafePath, OSError):
            continue
        out[f"f{n}"] = {"path": rel, "size": st.st_size, "mtime_ns": st.st_mtime_ns}
    return out


def find(manifest: Manifest, key: str) -> dict:
    """A Local product's record. Raises ValueError when it isn't there any more."""
    rec = manifest.assets.get(key) if isinstance(key, str) else None
    if rec is None:
        raise ValueError("That isn't in Local any more.")
    return rec


@_writes
def edit(cfg: dict, root: Path, key: str, *, name=None, creator=None, note=None, link=None, build: bool = True) -> dict:
    """Change a Local product (issue #416): its name, who made it, its note, or the link to its page on a store (a
    product's public page on Booth, Gumroad, Jinxxy, Payhip or itch.io, as Add products by link takes it; "" takes it
    off). Each left as None stays as it is. Renamed, its tags, its kind and note, your choices for it (hidden, for
    adults...) and its places in your sets follow it to its new name. Its files and its folder aren't touched. build:
    catalog.json made again (several changed together make it once, at the end). Returns the record; raises
    ValueError with a plain explanation."""
    from . import storage
    from .marks import MarkStore
    from .safety import DataFileError
    from .sets import SetStore
    from .tags import TagStore, legacy_tag_key
    from .wishlists import LinkError, product_page_link
    manifest = Manifest(local_dir(root))
    rec = find(manifest, key)
    was = rec["name"]
    if name is not None:
        name = clean_text(name, 300)
        if not name:
            raise ValueError("Give it a name.")
        others = [str(r.get("name") or "") for k, r in manifest.assets.items() if k != key]
        new_key = legacy_tag_key("local", name)
        if (name.casefold() != was.casefold() and any(n.casefold() == name.casefold() for n in others)) or \
                (new_key != legacy_tag_key("local", was) and any(legacy_tag_key("local", n) == new_key for n in others)):
            # (kept in JSON, a product is known by its name with its version and punctuation left out: "Fox Kit v2" is
            # "Fox Kit", whose tags and marks it would take on)
            raise ValueError("Another product in Local already has that name. Choose a different one.")
        rec["name"] = name
    if creator is not None:
        rec["creator"] = clean_text(creator, 200) or "You"
    if note is not None:
        rec["note"] = clean_text(note, 300) or None
    if link is not None:
        page = rec.get("page")
        if not str(link).strip():
            rec.pop("page", None)
            rec.pop("page_store", None)
        else:
            try:
                rec["page_store"], rec["page"] = product_page_link(str(link))
            except LinkError:   # (its one reason: not a product's page on those stores)
                raise ValueError("That isn't a product's page on Booth, Gumroad, Jinxxy, Payhip or itch.io.") from None
        if rec.get("page") != page:
            rec.pop("suggested_tags", None)   # (the tags its old page gave it go with it)
    # (with the metadata kept in SQLite, a Local product is known by its folder, which doesn't change: issue #416).
    # Kept in JSON, it's known by its name, which another of the same name shares: theirs is copied, not taken from it.
    # Moved first, and put back if one can't be (its tags kept busy by Hoard for Unity, say), so a rename is all or none.
    old, new = legacy_tag_key("local", was), legacy_tag_key("local", rec["name"])
    moved = []
    shared = any(legacy_tag_key("local", str(r.get("name") or "")) == old for k, r in manifest.assets.items() if k != key)
    try:
        if old != new and not storage.enabled():
            for kept in (TagStore(), MarkStore(), SetStore()):
                kept.rekey(old, new, keep=shared)
                moved.append(kept)
        manifest.save()
    except (OSError, DataFileError) as e:
        for kept in reversed(moved):
            kept.rekey(new, old)
        raise ValueError(f"It couldn't be changed: {getattr(e, 'strerror', None) or e}. Try again in a moment.") from None
    if build:
        build_catalog(cfg, root)
    log(f"Local: changed {rec['name']}" + (f" (was {was})" if was != rec["name"] else ""))
    return rec


@_writes
def fill_in(cfg: dict, root: Path, key: str, got: dict, picture: bytes | None = None) -> tuple[dict, bool]:
    """Fill in a Local product from its page on a store (issue #416; got: wishlists.from_product_page's shape): its
    name and creator, the tags its creator gave it there (as suggestions, as a store's are, in place of any an earlier
    page gave), and its picture (picture: the page's, fetched, when there was one). A picture you chose for it, or one
    of its own (a _thumbnail file in it), stays the one shown. Whether it's for adults is the caller's to mark. Returns
    the record, and whether the page's picture is the one shown now; raises ValueError."""
    import base64
    from .tags import clean_tag
    try:   # (a name another product in Local has stays as it was: the rest is still filled in)
        rec = edit(cfg, root, key, name=got.get("name") or None, creator=got.get("creator") or None, build=False)
    except ValueError:
        rec = edit(cfg, root, key, creator=got.get("creator") or None, build=False)
    tags = [t for t in dict.fromkeys(clean_tag(x) for x in got.get("store_tags") or [] if isinstance(x, str)) if t][:30]
    manifest = Manifest(local_dir(root))
    rec = find(manifest, key)
    if tags:
        rec["suggested_tags"] = tags
    else:
        rec.pop("suggested_tags", None)
    manifest.save()
    build_catalog(cfg, root)   # (once, with its suggested tags in it)
    used = False
    if picture and _chosen(key) is None:   # (one you chose is never replaced: it's yours)
        try:
            choose_picture(cfg, root, key, base64.b64encode(picture).decode("ascii"))
            used = True
        except ValueError as e:   # (one of its own, or a kind Hoard for Unity can't show)
            log(f"Local: kept {rec['name']}'s picture ({e})")
    return rec, used


def fill_from_page(cfg: dict, root: Path, key: str, got: dict) -> dict:
    """Fill in a Local product from its page, as read (got: wishlists.from_product_page's shape): its picture fetched
    from its store's own image host (only from there, redirects too), then fill_in, then 18+ when its store says so
    (as a store's own mark does, issue #311), unless you said it isn't, which wins. Returns what was done, for the
    page: {name, creator, tags, picture, adult}. Raises ValueError."""
    from .library import STORES, fetch_picture
    from .marks import MarkStore
    from .sets import STORE_IMAGE_HOSTS, product_picture
    from .tags import tag_key
    picture, store = None, got.get("store")
    url = product_picture(store, got.get("thumbnail"))
    if url and store in STORES and store in STORE_IMAGE_HOSTS:
        fetched = fetch_picture(url, STORES[store]["referer"], hosts=STORE_IMAGE_HOSTS[store])
        picture = fetched[0] if fetched and fetched[1] in ("image/png", "image/jpeg") else None
    rec, used = fill_in(cfg, root, key, got, picture)
    adult = got.get("adult") is True
    if adult:
        marks, mark = MarkStore(), tag_key("local", rec["name"], rec.get("key"))
        if mark in marks.keys("not_adult"):
            adult = False   # (you said it isn't for adults: your word wins over its store's)
        else:
            marks.change("adult", {mark}, True)
    return {"name": rec["name"], "creator": rec["creator"], "tags": len(rec.get("suggested_tags") or []),
            "picture": used, "adult": adult}


@_writes
def rescan(cfg: dict, root: Path, key: str) -> dict:
    """An item listed where it is: read its folder again, so files you added show and ones you removed go."""
    manifest = Manifest(local_dir(root))
    rec = find(manifest, key)
    if not rec.get("location"):
        raise ValueError("Only things listed where they are can be rescanned. A copy in Hoard only changes when you add it again.")
    if reach.is_away(rec["location"]):
        raise ValueError(f"Its folder is on a drive that isn't connected now: {rec['location']}")
    try:
        folder = record_folder(local_dir(root), rec)
    except UnsafePath:
        raise ValueError("Its folder can't be used any more.") from None
    if not folder.is_dir():
        raise ValueError(f"Its folder isn't there any more: {folder}")
    rec["files"] = _listing(folder, walk(folder))
    keep_picture(local_dir(root), rec, folder, key)
    manifest.save()
    build_catalog(cfg, root)
    return rec


def _resolved(where: str) -> str:
    """A folder as added_sources compares it: resolved (a mapped drive, a junction), unless it can't be."""
    try:
        return str(Path(where).resolve())
    except (OSError, RuntimeError, ValueError):
        return str(where)


def _linked(root: Path) -> list[tuple[str, dict]]:
    """Local's items listed where they are, as (key, record)."""
    sdir = local_dir(root)
    if not (sdir / "_manifest.json").is_file():
        return []
    return [(k, rec) for k, rec in Manifest(sdir).assets.items() if isinstance(rec, dict) and rec.get("location")]


def _places(root: Path) -> list[tuple[str, dict, str]]:
    """Local's items listed where they are, as (key, record, its folder, resolved). One on a drive that isn't connected now
    has its folder as it was recorded (resolving it would wait on the drive); all are asked about together."""
    linked = _linked(root)
    away = reach.away(str(rec["location"]) for _, rec in linked)
    return [(key, rec, where if where in away else _resolved(where))
            for key, rec, where in ((key, rec, str(rec["location"])) for key, rec in linked)]


def linked_at(root: Path, folder: Path) -> tuple[str, dict] | None:
    """The item listed where it is in this very folder, as (key, record), or None."""
    want = _resolved(str(folder))
    return next(((key, rec) for key, rec, where in _places(root) if where == want), None)


def linked_ones(root: Path) -> dict[str, str]:
    """{the folder it's in: its key} for every item listed where it is, to look many up at once (linked_at, for one)."""
    out: dict[str, str] = {}
    for key, _, where in _places(root):
        out.setdefault(where, key)
    return out


def linked_inside(root: Path, folder: Path) -> list[str]:
    """The keys of the items listed where they are in folders inside this one (any depth down)."""
    top = Path(_resolved(str(folder)))
    return [key for key, _, where in _places(root) if top in Path(where).parents]


def _differs(old: dict, new: dict) -> bool:
    """Whether a folder read again holds other files than its record says: one added, one gone, one another size, or
    one changed since (when the record knows when it last changed: records from before 6.0.0 beta 3 don't)."""
    def by_path(files):
        """A record's file list by each file's path."""
        return {f.get("path"): f for f in (files or {}).values() if isinstance(f, dict)}
    a, b = by_path(old), by_path(new)
    if a.keys() != b.keys():
        return True
    for path, f in a.items():
        g = b[path]
        if f.get("size") != g.get("size"):
            return True
        if f.get("mtime_ns") is not None and g.get("mtime_ns") is not None and f["mtime_ns"] != g["mtime_ns"]:
            return True
    return False


def check_linked(cfg: dict, root: Path, keys=None, stop=None, catalog: bool = True, after: str = "", longest: float | None = None) -> dict:
    """Read Local's items listed where they are again (keys: only these; None: all of them), so files added to their
    folders show, and ones changed or removed are as they are now: what a rescan does, by itself. Nothing in those
    folders is written, moved or deleted. One on a drive that isn't connected now, or whose folder isn't there any
    more, is left as it was recorded, so its tile says so (downloads.problems) and its tags and sets are kept.
    Each folder is read without holding Local's records (it can take a while), then what changed is saved at once.
    after, longest: from the item after this one (by its key), for so many seconds at most, going round to the first ("next"
    is where to go on from, "" once all were).
    Returns {"checked", "changed": [names], "missing": n (folder gone), "away": n (drive not connected), "next"}."""
    sdir = local_dir(root)
    with WRITING:
        wanted = None if keys is None else set(keys)
        todo = [(k, str(rec["location"]), rec) for k, rec in _linked(root) if wanted is None or k in wanted]
    out = {"checked": 0, "changed": [], "missing": 0, "away": 0, "next": ""}
    at = next((n + 1 for n, (key, *_) in enumerate(todo) if key == after), 0) if after else 0
    todo = todo[at:] + todo[:at]
    fresh: dict[str, tuple[str, dict, Path]] = {}
    away, since, last = reach.away(where for _, where, _ in todo), time.monotonic(), ""
    for key, where, rec in todo:
        if stop is not None and stop.is_set():
            break
        if longest is not None and time.monotonic() - since > longest:
            out["next"] = last
            break
        last = key
        if where in away:
            out["away"] += 1
            continue
        try:
            folder = record_folder(sdir, rec)
        except UnsafePath:
            continue
        if not folder.is_dir() or os.path.islink(folder):
            out["missing"] += 1
            continue
        try:
            listing = _listing(folder, walk(folder))
        except ValueError:   # (more than MAX_FILES now: left as it was)
            continue
        out["checked"] += 1
        if listing and _differs(rec.get("files"), listing):
            fresh[key] = (where, listing, folder)
    if fresh:
        with WRITING:
            manifest = Manifest(sdir)
            for key, (where, listing, folder) in fresh.items():
                rec = manifest.assets.get(key)
                if not isinstance(rec, dict) or str(rec.get("location") or "") != where:
                    continue   # (taken out of Local, or changed, while its folder was being read)
                rec["files"] = listing
                keep_picture(sdir, rec, folder, key)
                out["changed"].append(rec.get("name") or key)
            if out["changed"]:
                manifest.save()
        if out["changed"] and catalog:
            build_catalog(cfg, root)
    if out["changed"]:
        log(f"Local: read again {len(out['changed'])} listed where they are, changed since: "
            + ", ".join(out["changed"][:10]) + ("…" if len(out["changed"]) > 10 else ""))
    return out


def link(cfg: dict, root: Path, path: str, depth: int = 0, group: str = "", creator: str = "", progress=None,
         stop=None, name: str = "", note: str = "") -> dict:
    """A folder you added (or dropped on Hoard's window: hoard/linkdrop.py), linked into Local where it is: as one
    product (depth 0; name: called something else than its folder), or each folder depth levels down as a product of its
    own (split), kept together in one of Local's folders (group, issue #479). Nothing in it is copied, moved or changed. Dropped again, what's in Local already is read again now
    (check_linked), what's new is added, and nothing is added twice; one already in a folder of Local's stays in it.
    Returns {"added", "checked", "changed", "left": ["rel: why"], "group"}. Raises ValueError."""
    say = progress or (lambda line: None)
    group = group_name(group)
    out = {"added": 0, "checked": 0, "changed": 0, "left": [], "group": group}
    again: list[str] = []
    if not depth:
        source = check_source(root, path, copy=False)
        found = linked_at(root, source)
        if found:
            again.append(found[0])
        elif _resolved(str(source)) in added_sources(root):
            raise ValueError(f"{source.name} is in Local already, copied into Hoard. To link its folder instead, take "
                             "that copy out of Local first.")
        else:
            say(f"Linking {source.name}")
            add(cfg, root, str(source), name, creator, note, copy=False, catalog=False, group=group)
            out["added"] = 1
    else:
        packages = split(root, path, depth, copy=False, say=say, stop=stop)["packages"]
        new, linked = [pkg for pkg in packages if not pkg["added"]], linked_ones(root)
        # (what's there already is read again; a copy in Hoard of one is left as it is)
        again += [linked[at] for at in (_resolved(pkg["path"]) for pkg in packages if pkg["added"]) if at in linked]
        try:
            list_each(cfg, root, new, lambda pkg: {"name": pkg["name"], "creator": creator or pkg["creator"], "note": note, "group": group}, out,
                      lambda n, pkg: say(f"Linking {n} of {len(new)}: {pkg['name']}"), stop, path)
        except BaseException:   # (what was linked before it went wrong shows, in Unity and Blender too)
            if out["added"]:
                build_catalog(cfg, root)
            raise
    if again:
        say("Checking what's in Local already")
        if group:   # (in no folder of Local's yet: into this one; one you put in another stays there)
            with WRITING:
                manifest = Manifest(local_dir(root))
                moved = 0
                for key in again:
                    rec = manifest.assets.get(key)
                    if isinstance(rec, dict) and not rec.get("group"):
                        rec["group"] = group
                        moved += 1
                if moved:
                    manifest.save()
        done = check_linked(cfg, root, keys=again, stop=stop, catalog=False)
        out["checked"], out["changed"] = done["checked"], len(done["changed"])
    if out["added"] or out["changed"]:
        build_catalog(cfg, root)
    return out


@_writes
def remove(cfg: dict, root: Path, key: str) -> dict:
    """Take an item out of Local. A copy's files (only the ones Hoard copied) are deleted with it, and its folder when
    that leaves it empty; an item listed where it is is only forgotten: nothing in your folder is touched."""
    sdir = local_dir(root)
    manifest = Manifest(sdir)
    rec = find(manifest, key)
    deleted = _take_out(sdir, manifest, key, rec)
    manifest.save()
    build_catalog(cfg, root)
    return {"deleted": deleted, "listed": bool(rec.get("location"))}


@_writes
def remove_some(cfg: dict, root: Path, keys: list[str], say=None, stop=None) -> dict:
    """Take several items out of Local at once, each as remove() does: {"taken_out": how many, "deleted": files}. One that
    has gone since is passed by. stop (an Event) ends it between two: those before it are out."""
    sdir = local_dir(root)
    manifest = Manifest(sdir)
    out = {"taken_out": 0, "deleted": 0}
    try:
        for n, key in enumerate(dict.fromkeys(keys), 1):
            if stop is not None and stop.is_set():
                break
            rec = manifest.assets.get(key)
            if not isinstance(rec, dict):
                continue
            if say:
                say(f"Take out of Local: {n:,} of {len(keys):,}")
            out["deleted"] += _take_out(sdir, manifest, key, rec)
            out["taken_out"] += 1
    finally:   # (whatever happens, what's out is written down as out)
        if out["taken_out"]:
            manifest.save()
            build_catalog(cfg, root)
    return out


def _take_out(sdir: Path, manifest: Manifest, key: str, rec: dict) -> int:
    """The item's own part of it, but for saving Local's records: how many files were deleted."""
    deleted = 0
    if not rec.get("location"):
        try:
            folder = rel_to_path(sdir, rec["folder"])
        except UnsafePath:
            folder = None
        if folder is not None:
            dirs = set()
            for old in _own_thumbnails(folder, rec):   # a picture you chose for it
                old.unlink(missing_ok=True)
            for rel in [f.get("path") for f in rec.get("files", {}).values()] + ["asset.json"]:   # (Hoard's, beside them)
                try:
                    target = rel_to_path(folder, rel)
                    st = os.stat(target, follow_symlinks=False)
                except (UnsafePath, OSError):
                    continue
                if _is_link(st) or not stat.S_ISREG(st.st_mode):
                    continue
                try:
                    os.unlink(target)
                    deleted += rel != "asset.json"
                except OSError:
                    continue
                dirs.update(target.parents)
            for d in sorted((d for d in dirs | {folder, folder.parent} if d != sdir and sdir in d.parents),
                            key=lambda d: len(d.parts), reverse=True):
                try:
                    d.rmdir()   # only when empty
                except OSError:
                    pass
    else:
        _forget_picture(sdir, rec)
    for old in pictures_dir().glob(key + ".*") if re.fullmatch(r"local-[0-9a-f]{12}", key) else []:
        old.unlink(missing_ok=True)
    manifest.assets.pop(key)
    return deleted


MAX_GROUP = 60   # a Local folder's name, at most (issue #479)


def group_name(value) -> str:
    """A Local folder's name, as kept (issue #479): one line, at most MAX_GROUP characters; "" for none."""
    return clean_text(value, MAX_GROUP) if isinstance(value, str) else ""


@_writes
def set_group(root: Path, folders: list, group) -> int:
    """Issue #479: Local products (by their catalog folders, "Local/...", as the page names them) put in one of Local's
    folders, group by name, or taken out of theirs (""). A folder only keeps them together: a product's files, and
    where they are (copied in, or listed where they are), don't change, and one in no folder is as it always was.
    Returns how many changed."""
    group = group_name(group)
    wanted = {f[len(LOCAL) + 1:] for f in folders if isinstance(f, str) and f.startswith(LOCAL + "/")}
    manifest = Manifest(local_dir(root))
    n = 0
    for rec in manifest.assets.values():
        if rec.get("folder") in wanted and (rec.get("group") or "") != group:
            if group:
                rec["group"] = group
            else:
                rec.pop("group", None)
            n += 1
    if n:
        manifest.save()   # (only Local's records keep it: catalog.json, which Hoard for Unity reads, doesn't change)
    return n


@_writes
def rename_group(root: Path, old, new) -> int:
    """Issue #479: one of Local's folders renamed (into another, when it has that name: they're one then), or removed
    (new ""): what's in it stays in Local, in no folder. Returns how many products it held."""
    old, new = group_name(old), group_name(new)
    manifest = Manifest(local_dir(root))
    n = 0
    for rec in manifest.assets.values():
        if old and rec.get("group") == old:
            if new:
                rec["group"] = new
            else:
                rec.pop("group", None)
            n += 1
    if n and old != new:
        manifest.save()
    return n


@_writes
def note_manifest(root: Path, key: str, m: dict) -> bool:
    """Note the manifest you saved for a Local product with the maker (its ID, version, picture and what it needs), as
    one it was added with is noted: Hoard ready, and its version, from now on. Where the manifest is one of its files
    (it came with what you added), its size is noted again too, so a check of your downloads takes it as it is now.
    False when there's no such product."""
    from .asset_manifest import NAME, as_local
    man = Manifest(local_dir(root))
    rec = man.assets.get(key)
    if rec is None:
        return False
    rec["from_manifest"] = as_local(m)["from_manifest"]
    for f in (rec.get("files") or {}).values():
        if str(f.get("path") or "").casefold() == NAME:
            try:
                st = os.stat(rel_to_path(record_folder(local_dir(root), rec), f["path"]), follow_symlinks=False)
            except (UnsafePath, OSError):
                continue
            f.update(size=st.st_size, mtime_ns=st.st_mtime_ns)
            f.pop("sha256", None)
    man.save()
    return True


def by_folder(root: Path, folder: str) -> tuple[str, dict] | None:
    """The Local item a catalog folder ("Local/...") names, as (key, record), or None."""
    return by_folders(root, [folder]).get(folder) if isinstance(folder, str) else None


def by_folders(root: Path, folders: list) -> dict[str, tuple[str, dict]]:
    """The same for several, reading Local's records once: {a folder: (key, record)}, for those that are there."""
    wanted = {f[len(LOCAL) + 1:] for f in folders if isinstance(f, str) and f.startswith(LOCAL + "/")}
    sdir = local_dir(root)
    if not wanted or not (sdir / "_manifest.json").is_file():
        return {}
    out: dict[str, tuple[str, dict]] = {}
    for key, rec in Manifest(sdir).assets.items():
        if rec.get("folder") in wanted:
            out.setdefault(f"{LOCAL}/{rec['folder']}", (key, rec))
    return out
