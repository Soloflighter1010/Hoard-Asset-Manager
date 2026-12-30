"""What's inside a product's files that Blender can open, and taking one of them out.

A download is often a .zip or a .unitypackage. This lists the models, .blend files and pictures in it, and takes out
only the one you import, into a folder of Blender's own temporary files. Nothing in your library is changed. A download
is a file anyone could have made, so names are made safe, nothing is written outside that folder, and a package is read
by Hoard's own reader (shared/packagereader.py), which checks every size it claims. No Blender in this file.
"""
from __future__ import annotations

import hashlib
import json
import os
import posixpath
import re
import shutil
import unicodedata
import zipfile
import zlib
from pathlib import Path
from urllib.parse import unquote

from . import library, unity
from .shared import packagereader, rules

MODEL, BLEND, IMAGE, PREFAB, MATERIAL, SCENE, AVATAR = "MODEL", "BLEND", "IMAGE", "PREFAB", "MATERIAL", "SCENE", "AVATAR"
PREFABS = (AVATAR, PREFAB)       # an avatar is a prefab with VRChat's avatar descriptor (unity.avatar): it's only listed apart
ORDER = (AVATAR, PREFAB, SCENE, MODEL, BLEND, MATERIAL, IMAGE)   # as the panel has them
KINDS = {**dict.fromkeys((".fbx", ".obj", ".glb", ".gltf", ".vrm", ".stl", ".ply", ".usd", ".usda", ".usdc", ".usdz", ".abc", ".dae"), MODEL),
         ".blend": BLEND,
         **dict.fromkeys((".png", ".jpg", ".jpeg", ".tga", ".tif", ".tiff", ".bmp", ".psd", ".exr", ".hdr", ".webp"), IMAGE)}
PACKAGE, ARCHIVE, ROOT = "PACKAGE", "ARCHIVE", "ROOT"   # folders that aren't like the others (sort_of)
ROOTS = ("Assets", "Packages")   # the outermost folders of a Unity project, and of what a package puts in one
UNITY = {".prefab": PREFAB, ".unity": SCENE, ".mat": MATERIAL}   # what only a Unity package can say enough about: they name others by GUID
TEXTS = (*PREFABS, SCENE, MATERIAL)   # those Unity saves as text, to be read whole
ARCHIVES = (".zip", ".unitypackage")
FORMAT = 6                       # of what's kept about each archive: raised when more is (4: scenes, 5: avatars, 6: a package's animators)
MAX_LISTED = 20_000              # files listed for one download
MAX_IN_PROJECT = 300_000         # files and folders looked at in a Unity project
SWITCHES = (".controller", ".anim", ".asset", ".overridecontroller", ".blendtree")   # what an avatar's toggles are made of: read, never listed
MAX_MEMBERS = 50_000
MAX_KEPT = 400                   # archives whose insides are kept
MAX_PICTURES = 64 << 20          # of Unity's own pictures kept for one archive, and
MAX_PICTURES_KEPT = 512 << 20    # for them all: those looked in longest ago go first
ROOM_TO_SPARE = 256 << 20        # left free on the disk, at least
LONGEST = 230                    # characters in a path on Windows, with room for what an importer adds
UNREADABLE = (packagereader.NotAPackage, zipfile.BadZipFile, zipfile.LargeZipFile, NotImplementedError, RuntimeError, OSError,
              EOFError, zlib.error, ValueError)


class Stopped(Exception):
    """You pressed Esc, or Blender is closing."""


class CantOpen(ValueError):
    """Why a file couldn't be read or taken out, in words for the panel."""


def kind(name: str) -> str | None:
    """MODEL, BLEND or IMAGE by a file's ending, or None for one Blender doesn't open. Not macOS's own hidden twins."""
    last = name.replace("\\", "/").rsplit("/", 1)[-1]
    return None if last.startswith("._") else KINDS.get(os.path.splitext(last)[1].lower())


def might_hold(name: str) -> bool:
    """Could this download hold something for Blender: a file it opens, or an archive, which may?"""
    return name.lower().endswith(ARCHIVES) or kind(name) in (MODEL, BLEND)


class Item:
    """One file Blender can open, or this add-on can for it: source (the download it's in, relative to the product's folder), inside (its place in
    it: () for the download itself, (name,) in a .zip or a package, (package, name) in a package in a .zip), and for
    one in a Unity package, its guid, and picture, Unity's own of it: (the file it's kept in, where in that, its size), or None."""
    __slots__ = ("kind", "source", "inside", "size", "guid", "picture")

    def __init__(self, kind_, source, inside=(), size=None, guid=None, picture=None):
        self.kind, self.source, self.inside, self.size, self.guid, self.picture = kind_, source, tuple(inside), size, guid, picture

    @property
    def path(self) -> str:
        """Where it is, in its archive or the product's folder."""
        return self.inside[-1] if self.inside else self.source

    @property
    def name(self) -> str:
        """Its own name."""
        return self.path.rsplit("/", 1)[-1]

    @property
    def folder(self) -> tuple:
        """The folders it's in, the outermost first: an archive is one too."""
        *archives, last = (self.source, *self.inside)
        return tuple(part for path in (*archives, last.rpartition("/")[0]) for part in path.split("/") if part)

    @property
    def where(self) -> str:
        """Where it is, to read: the download, and its place in that."""
        return " › ".join((self.source, *self.inside))

    @property
    def archive(self) -> tuple:
        """The archive it's in: a download, or a package in one. () for a file of its own."""
        return (self.source, *self.inside[:-1]) if self.inside else ()


class Contents:
    """What a product's downloads hold: items, what each Unity package says about its models (looks: {archive:
    {"models", "materials", "images"}}), and the archives that couldn't be read ([(name, why)]). For a Unity project, guids: where
    each file is, by its GUID."""

    def __init__(self):
        self.items: list[Item] = []
        self.looks: dict[tuple, dict] = {}
        self.unread: list[tuple[str, str]] = []
        self.guids: dict[str, str] | None = None

    def of(self, which: str) -> list[Item]:
        """The items of one kind."""
        return [i for i in self.items if i.kind == which]


class Folder:
    """A folder of some files: folders ({a name: the Folder in it}), files (those straight in it) and count (those anywhere in it)."""

    def __init__(self):
        self.folders: dict[str, Folder] = {}
        self.files: list[Item] = []
        self.count = 0

    def at(self, place: tuple):
        """The folder at a place in this one, or None."""
        found = self
        for name in place:
            found = found.folders.get(name) if found else None
        return found

    def inward(self, place: tuple) -> tuple:
        """From a place, past every folder that holds nothing but one other."""
        found = self.at(place)
        while found is not None and not found.files and len(found.folders) == 1:
            [(name, found)] = found.folders.items()
            place = (*place, name)
        return place

    def outward(self, place: tuple) -> tuple | None:
        """From a place, to the one it was opened from; None at the outermost."""
        for n in range(len(place) - 1, -1, -1):
            found = self.at(place[:n])
            if found.files or len(found.folders) > 1:
                return place[:n]
        return None

    def listed(self, place: tuple) -> list[tuple]:
        """The folders at a place: [(what it's called, the place it opens, how many files are in it)], each as far in as there's a choice."""
        found = self.at(place)
        out = [self.inward((*place, name)) for name in sorted(found.folders, key=str.casefold)] if found else []
        return [(" / ".join(to[len(place):]), to, self.at(to).count) for to in out]


def sort_of(place: tuple, at: int = -1) -> str | None:
    """What one of the folders in a place is (the last, unless at says): a Unity package (PACKAGE), as a download or as one of
    those in a project's Packages; a .zip (ARCHIVE); the Assets or Packages at the top of a project, a package or a .zip (ROOT);
    or None, for a folder like any other."""
    if not place:
        return None
    at %= len(place)
    name = place[at]
    if name.lower().endswith(".unitypackage"):
        return PACKAGE
    if name.lower().endswith(".zip"):
        return ARCHIVE
    if name in ROOTS and (at == 0 or place[at - 1].lower().endswith(ARCHIVES)):
        return ROOT
    if at and place[at - 1] == "Packages" and sort_of(place, at - 1) == ROOT:
        return PACKAGE
    return None


def folders(items: list) -> Folder:
    """Some files, in their folders."""
    out = Folder()
    for item in items:
        at = out
        at.count += 1
        for name in item.folder:
            at = at.folders.setdefault(name, Folder())
            at.count += 1
        at.files.append(item)
    return out


def matching(items: list, search: str) -> list:
    """Those with every word asked for in their name, or in that of a folder they're in."""
    words = _plain(search).split()
    return [i for i in items if all(w in _plain(i.where) for w in words)] if words else items


def _plain(text: str) -> str:
    """Text to search in: any width and any case."""
    return unicodedata.normalize("NFKC", text).casefold()


def why(e: BaseException) -> str:
    """Why an archive couldn't be read, as the panel says it."""
    if isinstance(e, CantOpen):
        return str(e)
    if isinstance(e, NotImplementedError):
        return "It's packed in a way Blender can't read. Unpack it yourself first."
    if isinstance(e, RuntimeError) and "password" in str(e).lower():
        return "It's locked with a password. Unpack it yourself first."
    return "It couldn't be read. It may be damaged."


# ----------------------------------------------------------------------------- listing

def _package(stream, at, stop, pictures: bytearray) -> dict:
    """What one .unitypackage holds, with Unity's own pictures of it added to pictures: {"items": [[kind, path, size, guid, [where its
    picture is in pictures, its size] or None]], "models": {guid: {a material in the model: a
    Unity material's guid}}, "materials": {guid: unity.material(...)}, "images": {guid: path}, "avatars": {a prefab's guid: unity.avatar(...)},
    "switches": [the GUIDs of its animators, animations and VRChat's menus and settings, which aren't listed: a prefab in another package can
    use them]}."""
    models, materials, avatars, seen, held = {}, {}, {}, {}, 0

    def picture(guid, png) -> bool:
        """Unity's picture of an asset, while there's room for more."""
        nonlocal held
        if len(pictures) + held + len(png) > MAX_PICTURES:
            return False
        seen[guid] = png
        held += len(png)
        return True

    def read(guid, part, size, gz) -> bool:
        """A model's settings, each material and each prefab are read; everything else is passed by."""
        if size > (unity.MAX_PREFAB if part == "asset" else unity.MAX_READ) or (part == "asset.meta" and size < 200):
            return False
        data = gz.read(min(size, 5))
        if part == "asset" and size > unity.MAX_READ and data != b"%YAML":   # (a texture or a model: never held whole)
            left = size - len(data)
            while left and (passed := len(gz.read(min(left, 1 << 20)))):
                left -= passed
            if left:
                raise packagereader.NotAPackage("the package ends partway")
            return True
        data += gz.read(size - len(data))
        if len(data) != size:
            raise packagereader.NotAPackage("the package ends partway")
        if part == "asset.meta":
            uses = unity.model_materials(data)
            if uses:
                models[guid] = uses
        else:
            found = unity.material(data) if size <= unity.MAX_READ else None
            if found:
                materials[guid] = found
            elif says := unity.avatar(data):   # (a scene can have one too: only the prefabs' are kept, below)
                avatars[guid] = says
        return True

    def checkpoint():
        """Between the package's parts: how far it's got, and whether to stop."""
        stop()
        at()
    assets = packagereader.read_unitypackage(stream, on_preview=picture, on_asset=read, checkpoint=checkpoint)
    items, images, switches = [], {}, []
    for guid, a in assets.items():
        path = rules.clean_text(a["path"], 1000)
        if a["size"] is not None and path.lower().endswith(SWITCHES) and len(switches) < MAX_LISTED:
            switches.append(guid)
        which = kind(path) or UNITY.get(os.path.splitext(path)[1].lower())
        if a["size"] is None or not which or not path:
            continue
        if which == IMAGE:
            images[guid] = path
        at = [len(pictures), len(seen[guid])] if guid in seen else None
        pictures += seen.get(guid, b"")
        items.append([which, path, a["size"], guid, at])
    items.sort(key=lambda i: i[1].casefold())
    return {"items": items[:MAX_LISTED], "models": {g: m for g, m in models.items() if g in assets},
            "materials": materials, "images": images, "avatars": {g: a for g, a in avatars.items() if assets.get(g, {}).get("path", "").lower().endswith(".prefab")},
            "switches": switches}


def _progress(fh, size, tell):
    """A function that tells how much of an open file has been read, 0 to 1."""
    def at():
        """Say how far the file has been read."""
        tell(min(fh.tell() / size, 1.0) if size else 1.0)
    return at


def read_archive(path: Path, tell=lambda part: None, stop=lambda: None, pictures: bytearray | None = None) -> dict:
    """What an archive holds, with Unity's own pictures of what's in it added to pictures: {"items": [[kind, inside, size, guid, where its
    picture is]], "looks": [[inside of the package, its looks]], "unread":
    [[name, why]]}. Raises one of UNREADABLE when it can't be read at all."""
    out = {"items": [], "looks": [], "unread": []}
    size = path.stat().st_size
    pictures = bytearray() if pictures is None else pictures

    def add(package: dict, under: list):
        """A package's items and looks, under its place in the download."""
        out["items"] += [[k, [*under, p], s, g, at] for k, p, s, g, at in package.pop("items")]
        out["looks"].append([under, package])
    if path.name.lower().endswith(".unitypackage"):
        with open(path, "rb") as fh:
            add(_package(fh, _progress(fh, size, tell), stop, pictures), [])
        return out
    with zipfile.ZipFile(path) as zf:
        infos = [i for i in zf.infolist()[:MAX_MEMBERS] if not i.is_dir()]
        total, done = sum(i.compress_size for i in infos if i.filename.lower().endswith(".unitypackage")) or 1, 0
        for info in infos:
            stop()
            name = packagereader.member_name(info)
            which = kind(name)
            if which and not info.flag_bits & 1:
                out["items"].append([which, [name], info.file_size, None, None])
            elif which or name.lower().endswith(ARCHIVES) and info.flag_bits & 1:
                out["unread"].append([name, "It's locked with a password. Unpack it yourself first."])
            elif name.lower().endswith(".unitypackage"):
                try:
                    with zf.open(info) as member:
                        add(_package(member, lambda done=done: tell(done / total), stop, pictures), [name])
                except UNREADABLE as e:
                    out["unread"].append([name, why(e)])
                done += info.compress_size
            elif name.lower().endswith((".zip", ".rar", ".7z")):
                out["unread"].append([name, "It's an archive inside an archive. Unpack it yourself first."])
    out["items"] = out["items"][:MAX_LISTED]
    out["unread"] = out["unread"][:50]
    return out


def _kept_at(keep: Path | None, path: Path) -> Path | None:
    """Where what an archive holds is kept: a name made from its path, size and time, so a changed one is read again."""
    if keep is None:
        return None
    st = path.stat()
    seen = json.dumps([FORMAT, str(path), st.st_size, st.st_mtime_ns])
    return keep / (hashlib.sha256(seen.encode("utf-8", "surrogatepass")).hexdigest()[:40] + ".json")


def archive(path: Path, keep: Path | None = None, tell=lambda part: None, stop=lambda: None) -> dict:
    """read_archive's answer, kept in keep (a folder of the add-on's own) so the next look is instant."""
    at = _kept_at(keep, path)
    if at is not None:
        try:
            held = json.loads(at.read_text("utf-8"))
            if isinstance(held, dict) and all(isinstance(held.get(k), list) for k in ("items", "looks", "unread")):
                os.utime(at)
                return held
        except (OSError, ValueError, RecursionError):
            pass
    pictures = bytearray()
    out = read_archive(path, tell, stop, pictures)
    if at is not None:
        try:
            keep.mkdir(parents=True, exist_ok=True)
            for file, data in ((at.with_suffix(".pictures"), pictures), (at, json.dumps(out, ensure_ascii=False).encode("utf-8", "surrogatepass"))):
                if data:
                    draft = at.with_suffix(f".{os.getpid()}.new")
                    draft.write_bytes(data)
                    os.replace(draft, file)
            _tidy(keep)
        except OSError:
            pass   # (only kept to save time)
    return out


def _tidy(keep: Path) -> None:
    """Let go of what was kept about the archives looked in longest ago, past MAX_KEPT, and of their pictures sooner."""
    files, total = sorted(keep.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True), 0
    for n, file in enumerate(files):
        pictures = file.with_suffix(".pictures")
        total += pictures.stat().st_size if pictures.is_file() else 0
        if n >= MAX_KEPT or n and total > MAX_PICTURES_KEPT:
            pictures.unlink(missing_ok=True)
        if n >= MAX_KEPT:
            file.unlink()


def _avatars_apart(out: Contents, said: dict) -> None:
    """The prefabs that are avatars, as a kind of their own. said: {a prefab's GUID: unity.avatar(...)}."""
    those = unity.avatars(said)
    for item in out.items:
        if item.kind == PREFAB and item.guid in those:
            item.kind = AVATAR


def look(lib, product, keep: Path | None = None, tell=lambda name, part: None, stop=lambda: None) -> Contents:
    """Everything in a product's downloads that Blender can open. tell(name, 0 to 1) as each archive is read; stop() is
    called often, and may raise to end it."""
    out = Contents()
    for rel in product.files:
        stop()
        which = kind(rel)
        archived = rel.lower().endswith(ARCHIVES)
        path = lib.path(product, rel) if which or archived else None
        if path is None:
            continue
        if which:
            out.items.append(Item(which, rel, (), path.stat().st_size))
            continue
        try:
            held = archive(path, keep, lambda part, rel=rel: tell(rel, part), stop)
        except UNREADABLE as e:
            out.unread.append((rel, why(e)))
            continue
        at = _kept_at(keep, path)
        pictures = at.with_suffix(".pictures") if at else None
        out.items += [Item(k, rel, inside, size, guid, (pictures, *seen) if seen and pictures else None) for k, inside, size, guid, seen in held["items"]]
        for under, looks in held["looks"]:
            out.looks[(rel, *under)] = looks
        out.unread += [(f"{rel} › {name}", reason) for name, reason in held["unread"]]
    _avatars_apart(out, {g: a for looks in out.looks.values() for g, a in looks.get("avatars", {}).items()})
    out.items.sort(key=lambda i: (ORDER.index(i.kind), i.name.casefold(), i.source.casefold(), i.path.casefold()))
    return out


# ----------------------------------------------------------------------------- a Unity project

_GUID = re.compile(rb"^guid: ([0-9a-f]{32})", re.M)


def _files_of(root: Path, stop) -> list[tuple[str, int, int]]:
    """A project's own files that matter here: (where it is, its size, when it was changed), from Assets and the packages kept in
    Packages. Not what Unity passes by (names that begin with a dot or end with ~), nor anything through a link."""
    out, waiting, count = [], ["Assets", "Packages"], 0
    while waiting and count < MAX_IN_PROJECT:
        stop()
        here = waiting.pop()
        try:
            with os.scandir(root / here) as entries:
                found = sorted(entries, key=lambda e: e.name)
        except OSError:
            continue
        for e in found:
            count += 1
            name = e.name
            if name.startswith(".") or name.endswith("~") or name.lower() == "cvs":
                continue
            try:
                st = e.stat(follow_symlinks=False)
                if library.leads_elsewhere(st):
                    continue
                if e.is_dir(follow_symlinks=False):
                    waiting.append(f"{here}/{name}")
                elif kind(name) or name.lower().endswith((*UNITY, *SWITCHES)):
                    out.append((f"{here}/{name}", st.st_size, st.st_mtime_ns))
            except OSError:
                continue
    return out


def _known(root: Path, rel: str) -> tuple[str | None, object]:
    """(a project file's GUID, what a model's settings or a material say, or whether a prefab is an avatar). Only read."""
    ending = os.path.splitext(rel)[1].lower()
    with open(root / (rel + ".meta"), "rb") as fh:
        meta = fh.read(unity.MAX_READ if ending == ".fbx" else 4096)
    found = _GUID.search(meta)
    more = None
    if ending == ".fbx":
        more = unity.model_materials(meta)
    elif ending == ".mat":
        with open(root / rel, "rb") as fh:
            more = unity.material(fh.read(unity.MAX_READ))
    elif ending == ".prefab":
        with open(root / rel, "rb") as fh:
            more = unity.avatar(fh.read(unity.MAX_PREFAB)) or None
    return found[1].decode() if found else None, more


def look_in_project(lib, project, keep: Path | None = None, tell=lambda name, part: None, stop=lambda: None) -> Contents:
    """Everything in a Unity project that Blender can open, read where it is. What each file's .meta says is kept (keep), and
    read again when it changes."""
    root = lib.folder(project)
    if root is None:
        raise CantOpen("That project isn't there any more.")
    out = Contents()
    out.guids = {}
    looks = out.looks[()] = {"models": {}, "materials": {}, "images": {}, "paths": {}}
    at = keep / (hashlib.sha256(json.dumps(["project", FORMAT, str(root)]).encode("utf-8", "surrogatepass")).hexdigest()[:40] + ".json") if keep else None
    held, now, avatars = {}, {}, {}
    try:
        held = json.loads(at.read_text("utf-8", "surrogatepass"))["files"] if at else {}
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        pass
    files = _files_of(root, stop)
    for n, (rel, size, changed) in enumerate(files):
        if n % 64 == 0:
            stop()
            tell(project.name, n / len(files))
        try:
            meta = os.stat(root / (rel + ".meta"), follow_symlinks=False).st_mtime_ns
            was = held.get(rel) if isinstance(held, dict) else None
            guid, more = was[3:] if isinstance(was, list) and len(was) == 5 and was[:3] == [meta, changed, size] else _known(root, rel)
        except OSError:   # (Unity hasn't seen it yet)
            meta = guid = more = None
        now[rel] = [meta, changed, size, guid, more]
        which = kind(rel) or UNITY.get(os.path.splitext(rel)[1].lower())
        if which:
            out.items.append(Item(which, rel, (), size, guid))
        if guid:
            out.guids.setdefault(guid, rel)
            if which == MODEL and more:
                looks["models"][guid] = more
            elif which == MATERIAL and more:
                looks["materials"][guid], looks["paths"][guid] = more, rel
            elif which == PREFAB and more:
                avatars[guid] = more
    if at and now != held:
        try:
            keep.mkdir(parents=True, exist_ok=True)
            draft = at.with_suffix(f".{os.getpid()}.new")
            draft.write_text(json.dumps({"files": now}, ensure_ascii=False), "utf-8", "surrogatepass")
            os.replace(draft, at)
        except OSError:
            pass   # (only kept to save time)
    _avatars_apart(out, avatars)
    out.items.sort(key=lambda i: (ORDER.index(i.kind), i.name.casefold(), i.path.casefold()))
    out.items = out.items[:MAX_LISTED]
    return out


# ----------------------------------------------------------------------------- taking files out

def _target(folder: Path, path: str, taken: set, n: int) -> Path:
    """Where a file goes under folder: as its own path says, each name made safe, so files that name each other still
    find each other; or in a short numbered folder when that would be too long for Windows."""
    parts = packagereader.out_parts(path)
    if parts is None:
        raise CantOpen("Its name leads outside the folder it's taken out to, so it was left where it is.")
    target = folder.joinpath(*parts)
    if os.name == "nt" and len(str(target)) > LONGEST:
        target = folder / str(n) / rules.safe_name(parts[-1], 60)
    while str(target).casefold() in taken:
        target = target.with_name("_" + target.name)
    taken.add(str(target).casefold())
    target.parent.mkdir(parents=True, exist_ok=True)
    return target


def _write(target: Path, stream, size: int, stop) -> None:
    """size bytes of stream, to a new file."""
    if size > shutil.disk_usage(target.parent).free - ROOM_TO_SPARE:
        raise CantOpen("There isn't room for it on the disk Blender keeps its temporary files on.")
    with open(target, "xb") as out:
        left = size
        while left > 0:
            stop()
            chunk = stream.read(min(left, 1 << 20))
            if not chunk:
                raise packagereader.NotAPackage("it ends partway")
            out.write(chunk)
            left -= len(chunk)


class _AllOut(Exception):
    """Every file asked for is out: the rest of a package needn't be read."""


def take_out(lib, product, items: list[Item], folder: Path, tell=lambda part: None, stop=lambda: None) -> dict[Item, Path]:
    """Where each of these files is, ready for Blender: one that isn't in an archive is where it is in your library, and
    the others are taken out into folder. Raises CantOpen, with why."""
    out: dict[Item, Path] = {}
    taken: set[str] = set()
    archives: dict[tuple, list[Item]] = {}
    for item in items:
        if item.inside:
            archives.setdefault(item.archive, []).append(item)
            continue
        path = lib.path(product, item.source)
        if path is None:
            raise CantOpen("That file isn't in your library any more.")
        out[item] = path
    for n, (where, wanted) in enumerate(archives.items()):
        path = lib.path(product, where[0])
        if path is None:
            raise CantOpen("That file isn't in your library any more.")
        under = folder / str(n)
        try:
            if where[0].lower().endswith(".unitypackage"):
                with open(path, "rb") as fh:
                    _from_package(fh, wanted, under, taken, out, _progress(fh, path.stat().st_size, tell), stop)
            else:
                with zipfile.ZipFile(path) as zf:
                    members: dict[str, zipfile.ZipInfo] = {}
                    for info in zf.infolist()[:MAX_MEMBERS]:
                        members.setdefault(packagereader.member_name(info), info)
                    if len(where) > 1:
                        with zf.open(members[where[1]]) as member:
                            _from_package(member, wanted, under, taken, out, lambda: None, stop)
                    else:
                        for k, item in enumerate(wanted):
                            info = members[item.path]
                            target = _target(under, item.path, taken, k)
                            with zf.open(info) as member:
                                _write(target, member, info.file_size, stop)
                            out[item] = target
                            tell((k + 1) / len(wanted))
        except KeyError:
            raise CantOpen("That download has changed since Blender looked in it. Choose Reload, then try again.") from None
        except UNREADABLE as e:
            raise CantOpen(why(e)) from e
    missing = [i for i in items if i not in out]
    if missing:
        raise CantOpen("That download has changed since Blender looked in it. Choose Reload, then try again.")
    return out


def through(lib, product, where: tuple, read, tell=lambda part: None, stop=lambda: None) -> None:
    """One of a product's Unity packages (an archive, as Item.archive has it), read from end to end: read(guid, part, size,
    stream) is given each asset and .meta, and says whether it took it. Raises CantOpen."""
    path = lib.path(product, where[0])
    if path is None:
        raise CantOpen("That file isn't in your library any more.")

    def checkpoint(at):
        """Between the package's parts."""
        def now():
            """Stop, when it's been asked to; and say how far it's got."""
            stop()
            at()
        return now
    try:
        if len(where) == 1:
            with open(path, "rb") as fh:
                packagereader.read_unitypackage(fh, on_asset=read, checkpoint=checkpoint(_progress(fh, path.stat().st_size, tell)))
            return
        with zipfile.ZipFile(path) as zf:
            info = next((i for i in zf.infolist()[:MAX_MEMBERS] if packagereader.member_name(i) == where[1]), None)
            if info is None:
                raise CantOpen("That download has changed since Blender looked in it. Choose Reload, then try again.")
            with zf.open(info) as member:
                packagereader.read_unitypackage(member, on_asset=read, checkpoint=checkpoint(lambda: None))
    except UNREADABLE as e:
        raise e if isinstance(e, CantOpen) else CantOpen(why(e)) from e


def named_in(path: Path) -> list[str]:
    """The files a .gltf or an .obj names and needs beside it (its .bin and pictures; its .mtl), as it writes them."""
    ending = path.suffix.lower()
    if ending not in (".gltf", ".obj") or path.stat().st_size > (256 << 20):
        return []
    if ending == ".obj":
        names = []
        with open(path, "rb") as fh:
            for line in fh:
                if line.startswith(b"mtllib "):
                    names.append(line[7:].decode("utf-8", "replace").strip())
                elif line.startswith((b"f ", b"vn ")):
                    break   # (an .obj names its .mtl before its faces)
        return names
    try:
        doc = json.loads(path.read_text("utf-8"))
        uris = [x.get("uri") for k in ("buffers", "images") for x in doc.get(k) or []]
    except (ValueError, AttributeError, TypeError, RecursionError):
        return []
    return [unquote(u) for u in uris if isinstance(u, str) and not u.startswith("data:")]


def take_named(lib, product, item: Item, model: Path, folder: Path, stop=lambda: None) -> int:
    """Put what a model in a .zip names (named_in) beside the copy that's been taken out, where it looks for them. A name
    that leads outside the folder, or isn't in the .zip, is passed by. Returns how many were taken out."""
    names, count = named_in(model), 0
    path = lib.path(product, item.source)
    if not names or path is None or len(item.inside) != 1 or not item.source.lower().endswith(".zip"):
        return 0
    top = os.path.realpath(folder)
    try:
        with zipfile.ZipFile(path) as zf:
            members = {packagereader.member_name(i).replace("\\", "/").casefold(): i for i in zf.infolist()[:MAX_MEMBERS] if not i.is_dir()}
            for name in dict.fromkeys(names[:500]):
                name = name.replace("\\", "/")
                info = members.get(posixpath.normpath(posixpath.join(posixpath.dirname(item.path), name)).casefold())
                parts = [p for p in name.split("/") if p not in ("", ".")]
                if info is None or info.flag_bits & 1 or not parts or any(rules.safe_name(p, 200) != p for p in parts if p != ".."):
                    continue
                target = Path(os.path.realpath(model.parent.joinpath(*parts)))
                if not str(target).startswith(top + os.sep) or target.exists():
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as member:
                    _write(target, member, info.file_size, stop)
                count += 1
    except UNREADABLE as e:
        raise CantOpen(why(e)) from e
    return count


def _from_package(stream, wanted: list[Item], under: Path, taken: set, out: dict, at, stop) -> None:
    """These files of a .unitypackage, out of its stream."""
    todo = {i.guid: i for i in wanted}

    def read(guid, part, size, gz) -> bool:
        """The asset when it's one of them."""
        if part != "asset" or guid not in todo:
            return False
        item = todo.pop(guid)
        target = _target(under, item.path, taken, len(out))
        _write(target, gz, size, stop)
        out[item] = target
        if not todo:
            raise _AllOut
        return True

    def checkpoint():
        """Between the package's parts."""
        stop()
        at()
    try:
        packagereader.read_unitypackage(stream, on_asset=read, checkpoint=checkpoint)
    except _AllOut:
        pass


# ----------------------------------------------------------------------------- a model's textures

LONGEST_NAME = 63                # bytes of a name Blender 4 keeps: 21 Japanese or Korean characters


def _same_name(name: str, held: dict[str, dict | None]) -> dict | None:
    """What held has for a material of this name in Blender: the same name; one Blender cut short to this; or the name
    without the .001 Blender adds when a model has two of that name."""
    plain, dot, n = name.rpartition(".")
    for said in (name, plain) if dot and len(n) == 3 and n.isdigit() else (name,):
        size = len(said.encode("utf-8"))
        found = held.get(said.casefold()) or (next((m for whole, m in held.items() if m and whole.startswith(said.casefold())), None)
                                              if LONGEST_NAME - 6 <= size <= LONGEST_NAME else None)
        if found:
            return found
    return None


def looks_for(contents: Contents, item: Item, names: list[str]) -> dict[str, dict]:
    """{a material's name in the model: the Unity material it uses}, for these names: the one the model's settings give
    it, or else the package's material of the same name, as Unity itself looks for one."""
    looks = contents.looks.get(item.archive)
    if not looks:
        return {}
    given = {name.casefold(): looks["materials"].get(guid) for name, guid in looks["models"].get(item.guid, {}).items()}
    by_name: dict[str, dict] = {}
    for m in looks["materials"].values() if "paths" not in looks else _beside(item, looks):
        by_name.setdefault(m["name"].casefold(), m)
    found = {name: _same_name(name, given) or _same_name(name, by_name) for name in names}
    return {name: m for name, m in found.items() if m}


def _beside(item: Item, looks: dict) -> list[dict]:
    """A project's materials that a model may mean by their names: the nearest first, and none from another product's folder."""
    here = item.path.split("/")[:-1]
    out = []
    for guid, m in looks["materials"].items():
        there = looks["paths"][guid].split("/")[:-1]
        shared = next((n for n, (a, b) in enumerate(zip(here, there)) if a != b), min(len(here), len(there)))
        if shared >= min(len(here), 2):
            out.append((-shared, len(there), looks["paths"][guid], m))
    return [m for *_, m in sorted(out, key=lambda x: x[:3])]


def pictures_for(contents: Contents, item: Item, materials) -> dict[str, Item]:
    """{guid: its picture in the same package} for the pictures these Unity materials use."""
    held = {i.guid: i for i in contents.items if i.kind == IMAGE and i.archive == item.archive}
    guids = [m[k]["guid"] for m in materials for k in ("main", "normal") if m[k]]
    return {g: held[g] for g in guids if g in held}


def by_name(contents: Contents, item: Item, name: str) -> Item | None:
    """The picture of this name a model asks for by name: the one nearest it in the same archive, else in any of the
    product's downloads."""
    want = name.replace("\\", "/").rsplit("/", 1)[-1].casefold()
    same = [i for i in contents.items if i.kind == IMAGE and i.name.casefold() == want]

    def near(i: Item):
        """How near a picture is to the model: in its archive, then by how much of their folders they share, then whether
        its folder is named for textures."""
        a, b = i.path.split("/")[:-1], item.path.split("/")[:-1]
        shared = next((n for n, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        return (i.archive != item.archive, -shared, "tex" not in "/".join(a).casefold(), len(a))
    return min(same, key=near) if want and same else None
