"""More than names, in Look inside (hoard/packages.py): what a Unity prefab is made of, which images a material uses, and a
picture of an image, all read out of the download without importing it.

A download is a file anyone could have made. It's read by Hoard's own readers (packagereader, prefabs, fbxparts), which
check every size it claims; what's taken out of it goes in Hoard's cache, by a name Hoard gives it, and only a picture
a browser can show is ever given to the page. What's worked out is kept beside what Look inside read (packages.cache_dir),
so it's worked out once.
"""
from __future__ import annotations

import contextlib
import json
import os
import re
import shutil
import struct
import tempfile
import time
import zipfile
import zlib
from pathlib import Path

from . import animators, dressing, packages, prefabparts, prefabs, targa, toggles, unitymaterials
from .packages import NotAPackage, member_name

MAX_TEXTS = 512 << 20            # of prefabs, materials and animators, kept in memory while one is worked out
MAX_PICTURE = 48 << 20           # one image, as it is in the download
MAX_PICTURES = 256 << 20         # and all of those asked for at once
MOST_ASKED = 80
KEEP_WHOLE = 600                 # seconds a whole image waits for its small copy
SMALL = 512                      # pixels along the longer side of the small copies the page makes (ui/insidelook.js)
MAX_SMALL = 700 << 10
MOST_PIXELS = 72_000_000         # of an image the page is given to make small (one of 8192 by 8192 has 67 million)
FORMAT = 1                       # of what's kept: one more whenever what's worked out changes
SHOWN = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp"}
BEGINS = {"image/png": (b"\x89PNG\r\n\x1a\n",), "image/jpeg": (b"\xff\xd8\xff",), "image/gif": (b"GIF87a", b"GIF89a"), "image/webp": (b"RIFF",), "image/bmp": (b"BM",)}
IMAGES = (*SHOWN, ".tga", ".psd", ".tif", ".tiff", ".exr", ".hdr")
_GUID = re.compile(rb"guid: ([0-9a-f]{32})")
_SWITCHES = re.compile(rb"%YAML[^\n]*\n(?:%TAG[^\n]*\n)?--- !u!(74|91|114|206|221|1101|1102|1107|1109) ")
UNREADABLE = (NotAPackage, zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, zlib.error, EOFError)


class CantRead(ValueError):
    """Why it couldn't be, in words for the page."""


@contextlib.contextmanager
def _package(path: Path, listing: dict, n: int):
    """The stream of one of a download's packages: the .unitypackage itself (0), or the n-th in a .zip."""
    if listing["kind"] == "unitypackage":
        with open(path, "rb") as fh:
            yield fh
        return
    held = listing["packages"]
    name = held[n]["name"]
    k = sum(p["name"] == name for p in held[:n])   # (the k-th package of a name is its k-th member)
    with zipfile.ZipFile(path) as zf:
        info = [i for i in zf.infolist()[:packages.MAX_ZIP_MEMBERS] if not i.is_dir() and member_name(i) == name][k]
        with zf.open(info) as member:
            yield member


def _items(listing: dict, n: int) -> dict[str, dict]:
    """A package's assets, by GUID."""
    if listing.get("error"):
        raise CantRead(listing["error"])
    if listing["kind"] == "unitypackage":
        return {i["guid"]: i for i in listing["items"]} if n == 0 else {}
    return {i["guid"]: i for i in listing["packages"][n]["items"]} if 0 <= n < len(listing["packages"]) else {}


def ending(name: str) -> str:
    """A file's ending, as it's compared."""
    return os.path.splitext(name)[1].lower()


def _kept(path: Path) -> tuple[dict, Path]:
    """(what Look inside read of a download, where what's worked out about it is kept)."""
    listing = packages.look_inside(path)
    return listing, packages.cache_dir() / listing["id"]


def _remembered(folder: Path, name: str, work):
    """What work() comes to, kept in a file of its own."""
    file = folder / name
    try:
        return json.loads(file.read_text("utf-8"))
    except (OSError, ValueError):
        pass
    out = work()
    _put(folder, name, json.dumps(out, ensure_ascii=False).encode())   # (no room for it: it's worked out again the next time)
    return out


def _put(folder: Path, file: str, data: bytes) -> bool:
    """Something put in the cache, when there's room for it."""
    tmp = ""
    try:
        if shutil.disk_usage(folder).free < len(data) + packages.ROOM_TO_SPARE:
            return False
        fd, tmp = tempfile.mkstemp(dir=folder, prefix=".kept-")
        with os.fdopen(fd, "wb") as out:
            out.write(data)
        os.replace(tmp, folder / file)
        return True
    except OSError:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        return False


# ----------------------------------------------------------------------------- the images a material uses

def uses(path: Path) -> dict:
    """{a package's number: {a material's GUID: {"images": [the GUIDs of those that are in the package], "missing": how many
    aren't}}}, for every material in a download."""
    listing, folder = _kept(path)

    def work() -> dict:
        """One reading of each package that has any."""
        out = {}
        for n in range(1 if listing["kind"] == "unitypackage" else len(listing["packages"])):
            items = _items(listing, n)
            if not any(ending(i["path"]) == ".mat" for i in items.values()):
                continue
            texts = _texts(path, listing, n, items, (".mat",))
            held = {g: unitymaterials.read(data) for g, data in texts.items()}
            found = out[str(n)] = {}
            for g, m in held.items():
                if m is not None:
                    used = list(dict.fromkeys(p["guid"] for p in unitymaterials.whole_of(m, held.get).pictures.values()))
                    found[g] = {"images": [p for p in used if p in items and items[p]["size"] is not None], "missing": sum(p not in items and not prefabparts.UNITYS.fullmatch(p) for p in used)}
        return out
    return _remembered(folder, f"uses{FORMAT}.json", work)


def with_images(path: Path, want: dict[str, dict], items: dict[str, dict], n: int) -> dict[str, dict]:
    """What was chosen to take out of a package, with the images its materials use."""
    if len(want) == len(items) or not any(ending(i["path"]) == ".mat" for i in want.values()):
        return want
    held = uses(path).get(str(n), {})
    more = dict.fromkeys(p for g in want for p in held.get(g, {}).get("images", ()))
    return {**want, **{p: items[p] for p in more if p in items}}


# ----------------------------------------------------------------------------- one prefab

def _texts(path: Path, listing: dict, n: int, items: dict, endings: tuple, switches: bool = False, models: bool = False) -> dict[str, bytes]:
    """The files of a package with these endings; its animators (switches), which only how they begin tells from other settings;
    and its models' own settings (models), each under its GUID and "m"."""
    wanted, out, total = {g: ending(i["path"]) for g, i in items.items()}, {}, 0

    def read(guid: str, part: str, size: int, gz) -> bool:
        """The ones that are read."""
        nonlocal total
        kind = wanted.get(guid, "")
        text = part == "asset" and kind in endings
        other = switches and part == "asset" and kind in (".controller", ".anim", ".asset", ".blendtree", ".overridecontroller") and size <= animators.MAX_CONTROLLER
        settings = models and part == "asset.meta" and kind == ".fbx" and size <= unitymaterials.MAX_READ
        if not (text or other or settings) or size > prefabs.MAX_PREFAB or total + size > MAX_TEXTS:
            return False
        data = gz.read(size)
        if len(data) != size:
            raise NotAPackage("the package ends partway")
        if other and not _SWITCHES.match(data) or kind == ".anim" and size > animators.MAX_CLIP:
            return True
        total += size
        out[guid + "m" if settings else guid] = data
        return True
    try:
        with _package(path, listing, n) as stream:
            packages.read_unitypackage(stream, on_asset=read)
    except UNREADABLE as e:
        raise CantRead(packages._why(e)) from e
    return out


class _Files(prefabs.Files):
    """One package, by GUID, for prefabs.open_prefab: its models are in a folder of their own."""

    def __init__(self, items: dict, texts: dict[str, bytes], folder: Path):
        self.items, self.texts, self.folder = items, texts, folder

    def path(self, guid: str) -> str:
        """Where it is in the project."""
        return self.items[guid]["path"] if guid in self.items else ""

    def data(self, guid: str, limit: int) -> bytes | None:
        """What's in it."""
        if guid in self.texts:
            return self.texts[guid]
        with contextlib.suppress(OSError):
            return (self.folder / guid).read_bytes() if guid in self.items else None
        return None

    def meta(self, guid: str) -> str:
        """A model's settings."""
        return self.texts.get(guid + "m", b"").decode("utf-8", "replace")


def prefab(path: Path, n: int, guid: str) -> dict:
    """What a prefab is made of, as it begins in the game (prefabparts.said)."""
    listing, folder = _kept(path)
    items = _items(listing, n)
    if ending(items.get(guid, {}).get("path", "")) != ".prefab":
        raise CantRead("That isn't in it any more. Look inside it again.")
    return _remembered(folder, f"prefab{FORMAT}-{n}-{guid}.json", lambda: _worked_out(path, listing, n, items, guid))


def _worked_out(path: Path, listing: dict, n: int, items: dict, guid: str) -> dict:
    """The work of prefab()."""
    texts = _texts(path, listing, n, items, (".prefab", ".mat"), switches=True, models=True)
    if guid not in texts:
        raise CantRead("It's too large to read.")
    seen, waiting = {guid}, [guid]
    while waiting:
        for found in map(bytes.decode, _GUID.findall(texts.get(waiting.pop(), b""))):
            if found not in seen and found in items:
                seen.add(found)
                waiting.append(found)
    models = {g for g in seen if ending(items[g]["path"]) == ".fbx"}
    work = Path(tempfile.mkdtemp(prefix=".prefab-", dir=packages.cache_dir()))
    try:
        _models_out(path, listing, n, models, work)
        files = _Files(items, texts, work)
        try:
            made = prefabs.open_prefab(files, guid)
        except prefabs.CantOpen as e:
            raise CantRead(str(e)) from e
        if not made.roots:
            raise CantRead("It couldn't be read. It may be damaged.")
        dressed = dressing.dress(made, files)
        toggles.begin(dressed, made, files)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return prefabparts.said(made, dressed, files)


def _models_out(path: Path, listing: dict, n: int, models: set, folder: Path) -> None:
    """A package's models, in one reading, each by its GUID in a folder."""
    left = set(models)

    def on_asset(guid: str, part: str, size: int, gz) -> bool:
        """One of them."""
        if part != "asset" or guid not in left or size > prefabs.MAX_MODEL or shutil.disk_usage(folder).free < size + packages.ROOM_TO_SPARE:
            return False
        left.discard(guid)
        with open(folder / guid, "wb") as out:
            todo = size
            while todo:
                data = gz.read(min(todo, packages.CHUNK))
                if not data:
                    raise NotAPackage("the package ends partway")
                out.write(data)
                todo -= len(data)
        if not left:
            raise packages._Done
        return True
    if left:
        try:
            with _package(path, listing, n) as stream:
                packages.read_unitypackage(stream, on_asset=on_asset)
        except packages._Done:
            pass
        except UNREADABLE as e:
            raise CantRead(packages._why(e)) from e


# ----------------------------------------------------------------------------- pictures of images

def pictures(path: Path, asked: list[str]) -> dict[str, str]:
    """Take out the images asked for ("p:<package>:<GUID>", or "z:<a name in the .zip>"), all in one reading of each package.
    {what was asked: its name for picture()}, for those a browser can show. A name that begins with "small-" is a small copy;
    from any other the page makes one, and gives it back (keep_small)."""
    listing, folder = _kept(path)
    _forget_whole(folder)
    out: dict[str, str] = {}
    todo: dict[int, dict[str, str]] = {}
    held: dict[int, dict[str, dict]] = {}
    room, named = MAX_PICTURES, []
    for key in dict.fromkeys(asked[:MOST_ASKED]):
        kind, _, rest = key.partition(":")
        if kind == "p":
            n, _, guid = rest.partition(":")
            if not re.fullmatch(r"[0-9]{1,3}", n):
                continue
            if int(n) not in held:
                held[int(n)] = _items(listing, int(n))
            item = held[int(n)].get(guid)
            if item is None or ending(item["path"]) not in IMAGES or not 0 < (item["size"] or 0) <= MAX_PICTURE:
                continue
            name, size = f"i{int(n)}-{guid}", item["size"]
        elif kind == "z" and listing["kind"] == "zip" and not listing.get("error"):
            at = next((k for k, f in enumerate(listing["files"]) if f["name"] == rest), None)
            if at is None or ending(rest) not in IMAGES or not 0 < listing["files"][at]["size"] <= MAX_PICTURE or listing["files"][at]["locked"]:
                continue
            name, size = f"z{at}", listing["files"][at]["size"]
        else:
            continue
        there = next((f for f in (*(f"small-{name}{e}" for e in SHOWN), *(f"{name}{e}" for e in SHOWN)) if (folder / f).is_file()), None)
        if there:
            out[key] = there
        elif size <= room:
            room -= size
            if kind == "p":
                todo.setdefault(int(n), {})[guid] = key
            else:
                named.append((rest, name, key))
    for n, wanted in todo.items():
        _from_package(path, listing, n, wanted, folder, out)
    if named:
        _from_zip(path, named, folder, out)
    return out


def _forget_whole(folder: Path) -> None:
    """Let go of whole images the page never gave a small copy of: its window was closed partway."""
    with contextlib.suppress(OSError):
        for file in folder.iterdir():
            if _NAMED.fullmatch(file.name) and not file.name.startswith("small-") and time.time() - file.stat().st_mtime > KEEP_WHOLE:
                file.unlink()


def _from_zip(path: Path, named: list[tuple[str, str, str]], folder: Path, out: dict) -> None:
    """The images loose in a .zip."""
    with contextlib.suppress(*UNREADABLE), zipfile.ZipFile(path) as zf:
        by_name = {member_name(i): i for i in zf.infolist()[:packages.MAX_ZIP_MEMBERS][::-1] if not i.is_dir()}
        for called, name, key in named:
            with contextlib.suppress(*UNREADABLE, KeyError), zf.open(by_name[called]) as member:   # (one damaged: the rest still come)
                _keep(member.read(MAX_PICTURE), folder, name, called, key, out)


def _from_package(path: Path, listing: dict, n: int, wanted: dict[str, str], folder: Path, out: dict) -> None:
    """The images of one package."""
    items, left = _items(listing, n), set(wanted)

    def on_asset(guid: str, part: str, size: int, gz) -> bool:
        """One of them."""
        if part != "asset" or guid not in left or size > MAX_PICTURE:
            return False
        left.discard(guid)
        data = gz.read(size)
        if len(data) != size:
            raise NotAPackage("the package ends partway")
        _keep(data, folder, f"i{n}-{guid}", items[guid]["path"], wanted[guid], out)
        if not left:
            raise packages._Done
        return True
    try:
        with _package(path, listing, n) as stream:
            packages.read_unitypackage(stream, on_asset=on_asset)
    except packages._Done:
        pass
    except UNREADABLE as e:
        if not out:
            raise CantRead(packages._why(e)) from e


def _kind(data: bytes) -> str | None:
    """What kind of picture this is, by how it begins, of those a browser shows."""
    return next((k for k, begins in BEGINS.items() if data.startswith(begins) and (k != "image/webp" or data[8:12] == b"WEBP")), None)


def _pixels(data: bytes, kind: str) -> int:
    """How many pixels an image says it has: what showing it would take, whatever its file's size."""
    try:
        if kind == "image/png":
            wide, tall = struct.unpack_from(">II", data, 16)
        elif kind == "image/gif":
            wide, tall = struct.unpack_from("<HH", data, 6)
        elif kind == "image/bmp":
            wide, tall = map(abs, struct.unpack_from("<ii", data, 18))
        elif kind == "image/jpeg":
            at, tall, wide = 2, MOST_PIXELS, 2
            for _ in range(4_000):   # (its parts: it says its size in one before the picture itself)
                if data[at] == 0xFF and data[at + 1] in range(0xC0, 0xD0) and data[at + 1] not in (0xC4, 0xC8, 0xCC):
                    tall, wide = struct.unpack_from(">HH", data, at + 5)
                    break
                at += 1 if data[at + 1] == 0xFF else 2 + struct.unpack_from(">H", data, at + 2)[0]
        else:
            return 0   # (a .webp is never larger than 16383 by 16383, and Unity takes none)
    except (struct.error, IndexError):
        return MOST_PIXELS + 1
    return wide * tall


def _keep(data: bytes, folder: Path, name: str, called: str, key: str, out: dict) -> None:
    """Keep an image as a picture: as it is, when a browser can show it, or a small copy of one it can't."""
    kind = _kind(data)
    if kind is None and ending(called) in (".tga", ".psd"):
        data, name = (targa.small if ending(called) == ".tga" else targa.small_psd)(data) or b"", f"small-{name}"
        kind = _kind(data)
    if kind is None or _pixels(data, kind) > MOST_PIXELS:
        return
    file = name + next(e for e, k in SHOWN.items() if k == kind)
    if _put(folder, file, data):
        out[key] = file


_NAMED = re.compile(r"(?:small-)?(?:i\d{1,3}-[0-9a-f]{32}|z\d{1,6})(\.[a-z]{3,4})")


def _picture_file(cid: str, name: str) -> Path | None:
    """Where a picture that pictures() named is kept; None for any other name."""
    found = _NAMED.fullmatch(name or "")
    if not packages.CACHE_ID.fullmatch(cid or "") or not found or found[1] not in SHOWN:
        return None
    base = os.path.realpath(packages.cache_dir())
    path = os.path.realpath(os.path.join(base, cid, name))
    return Path(path) if path.startswith(base + os.sep) and os.path.isfile(path) else None


def picture(cid: str, name: str) -> tuple[bytes, str] | None:
    """(a picture kept by pictures(), what kind it is), by the name it gave; None for anything else."""
    path = _picture_file(cid, name)
    try:
        data = path.read_bytes() if path and path.stat().st_size <= MAX_PICTURE else b""
    except OSError:
        return None
    kind = _kind(data)
    return (data, kind) if kind else None


def keep_small(cid: str, name: str, data: bytes) -> str | None:
    """Keep the small copy the page made of a picture, in place of it. Its name; None when it isn't one."""
    path, kind = _picture_file(cid, name), _kind(data)
    if path is None or name.startswith("small-") or kind not in ("image/png", "image/jpeg", "image/webp") or len(data) > MAX_SMALL or \
            _pixels(data, kind) > SMALL * SMALL:
        return None
    small = f"small-{path.stem}" + next(e for e, k in SHOWN.items() if k == kind)
    if not _put(path.parent, small, data):
        return None
    with contextlib.suppress(OSError):
        path.unlink()
    return small
