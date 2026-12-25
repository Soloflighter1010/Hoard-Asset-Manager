"""Reading a .unitypackage, and the names in a .zip, straight from the file: hoard/packages.py says what's done with
them, and why everything a package claims is checked first.

Hoard for Blender carries this file as it is (scripts/build_blender.py), so it takes nothing from the rest of Hoard
but rules.py. Python 3.10 and newer, and the standard library only."""
from __future__ import annotations

import gzip
import json
import os
import re
import zipfile
import zlib

from .rules import clean_text, safe_name

MAX_ENTRIES = 500_000
MAX_PATHNAME = 4096
MAX_UNPACKED = 64 << 30          # 64 GiB, far beyond any real package: a gzip bomb stops here
MAX_PREVIEW = 512 * 1024         # Unity's previews are 128x128 pictures, a few KB each
GUID = re.compile(r"[0-9a-f]{32}")
PNG = b"\x89PNG\r\n\x1a\n"


class NotAPackage(ValueError):
    """A file that isn't what its name says (a damaged download, or something else named .unitypackage)."""


# ----------------------------------------------------------------------------- a .unitypackage, from a stream

def _read_exactly(stream, n: int) -> bytes:
    """n bytes of the stream, raising NotAPackage when it ends first."""
    data = stream.read(n)
    if len(data) != n:
        raise NotAPackage("the package ends partway")
    return data


def _skip(stream, n: int) -> None:
    """Move past n bytes of the stream, a megabyte at a time."""
    while n > 0:
        got = stream.read(min(n, 1 << 20))
        if not got:
            raise NotAPackage("the package ends partway")
        n -= len(got)


def _field(h: bytes, at: int, length: int) -> str:
    """A text field of a tar header, up to its first zero byte."""
    raw = h[at:at + length]
    return raw[:raw.index(0)].decode("utf-8", "replace") if 0 in raw else raw.decode("utf-8", "replace")


def _octal(h: bytes, at: int, length: int) -> int:
    """A number field of a tar header (octal); 0 when blank, -1 when it isn't a number."""
    s = _field(h, at, length).strip(" \x00")
    if not s:
        return 0
    try:
        return int(s, 8)
    except ValueError:
        return -1


REF = re.compile(rb"guid: ([0-9a-f]{32})")
MAX_SCAN = 64 << 20              # a text asset (a material, a prefab) larger than this isn't looked through
MAX_REFS = 20_000                # GUIDs noted as named by one package


def _scan(gz, size: int, refs: set) -> None:
    """Go through one asset's bytes, noting every GUID it names if it's a text asset (Unity's YAML: a material names
    its shader's GUID, a prefab each component's script's), else just passing over it."""
    head = gz.read(min(size, 1 << 16))
    if len(head) != min(size, 1 << 16):
        raise NotAPackage("the package ends partway")
    left = size - len(head)
    if not head.startswith(b"%YAML") or size > MAX_SCAN:
        _skip(gz, left)
        return
    tail = b""
    chunk = head
    while True:
        block = tail + chunk
        for m in REF.finditer(block):
            if len(refs) < MAX_REFS:
                refs.add(m.group(1).decode())
        tail = block[-48:]          # a GUID cut in two by a chunk's end is found in the next
        if left <= 0:
            return
        chunk = gz.read(min(left, 1 << 20))
        if not chunk:
            raise NotAPackage("the package ends partway")
        left -= len(chunk)


# ----------------------------------------------------------------------------- code that runs in Unity (issue #303)
#
# A package's scripts and plugins are compiled and loaded by Unity as soon as they're imported: an editor script can
# run before anything is opened. What's here says what code a package holds, and which of it runs in the editor; it's
# information, never a verdict, and nothing is sent anywhere to be checked.

CODE_KINDS = {".cs": "script", ".js": "script", ".dll": "plugin", ".so": "plugin", ".dylib": "plugin", ".bundle": "plugin"}
MAX_CODE_META = 64 * 1024        # a plugin's .meta (its import settings) larger than this isn't read
MAX_ASMDEF = 64 * 1024           # nor an assembly definition


def code_kind(path: str) -> str | None:
    """"script" (C#, or old UnityScript), "plugin" (a DLL or a native plugin) or None, by a path's ending. A file
    inside a macOS .bundle is the bundle's: only the bundle counts."""
    parts = path.replace("\\", "/").rstrip("/").split("/")
    if any(p.lower().endswith(".bundle") for p in parts[:-1]):
        return None
    return CODE_KINDS.get(os.path.splitext(parts[-1])[1].lower())


def _in_editor_folder(path: str) -> bool:
    """Is it in a folder named Editor (Unity's: what's in one is for the editor alone)?"""
    return any(p.lower() == "editor" for p in path.replace("\\", "/").split("/")[:-1])


_PLATFORM = re.compile(r"^\s*(?:-\s*)?first:\s*$")
_OLD_PLATFORM = re.compile(r"^ {4}([A-Za-z0-9]+):\s*$")


def plugin_in_editor(meta: bytes) -> bool:
    """Do a plugin's import settings (its .meta: Unity's PluginImporter) load it in the editor? Its Editor platform
    on, or Any platform on without Editor left out. Older .meta files list the platforms without "first:"."""
    lines = meta.decode("utf-8", "replace").splitlines()
    enabled, current, exclude_editor, in_data, listed = {}, None, False, False, False
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith("platformData:"):
            in_data = True
            continue
        if not in_data:
            continue
        if _PLATFORM.match(line) and i + 1 < len(lines):
            key, _, value = lines[i + 1].strip().partition(":")
            current, listed = key.strip() or ("exclusions" if value.strip() == "Any" else ""), True
            continue
        m = None if listed else _OLD_PLATFORM.match(line)   # (the older shape: no "first:", each platform by name)
        if m:
            current = m.group(1)
            continue
        if s.startswith("enabled:") and current:
            enabled[current] = s.partition(":")[2].strip() == "1"
        elif s.startswith("Exclude Editor:"):
            exclude_editor = s.partition(":")[2].strip() == "1"
    return bool(enabled.get("Editor") or (enabled.get("Any") and not exclude_editor))


def _asmdef_editor_only(data: bytes) -> bool | None:
    """An assembly definition's (.asmdef) "includePlatforms" is just the Editor: True; another one: False; not one: None."""
    try:
        doc = json.loads(data.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(doc, dict) or not isinstance(doc.get("name"), str):
        return None
    platforms = doc.get("includePlatforms") if isinstance(doc.get("includePlatforms"), list) else []
    return platforms == ["Editor"]


def read_unitypackage(stream, on_preview=None, refs: set | None = None, on_asset=None, code: dict | None = None,
                      checkpoint=None) -> dict:
    """What a .unitypackage holds, from a stream of its (gzipped) bytes: {GUID: {"path", "size" (None for a folder),
    "preview" (has one)}}. on_preview(guid, png bytes) gets each preview that's a real PNG of a sensible size, and
    returns False for one it doesn't keep (that asset then has no preview). refs,
    when given, gets every GUID the package's text assets name (its own among them). on_asset(guid, "asset" or
    "asset.meta", size, stream), when given, is offered each asset's bytes (Extract): it reads exactly size of them
    and returns True, or returns False to pass them by. code, when given, gets what code_in() needs to say which code
    runs in the editor: {GUID: {"plugin_editor": a plugin's import settings load it there, "asmdef": an assembly
    definition is editor-only}}. checkpoint, when given, is called before each part of the package (to stop, by
    raising). Raises NotAPackage for anything that isn't one."""
    assets: dict[str, dict] = {}
    try:
        gz = gzip.GzipFile(fileobj=stream, mode="rb")
        long_name, unpacked = None, 0
        for count in range(MAX_ENTRIES):
            if checkpoint is not None:
                checkpoint()
            header = gz.read(512)
            if not header:
                if count == 0:
                    raise NotAPackage("the file is empty")
                break
            if len(header) != 512:
                raise NotAPackage("the package ends partway")
            if header == bytes(512):
                break                                                    # the end of the archive
            name = long_name if long_name is not None else (
                _field(header, 345, 155) + "/" + _field(header, 0, 100)
                if _field(header, 257, 6).startswith("ustar") and _field(header, 345, 155) else _field(header, 0, 100))
            long_name = None
            size, kind = _octal(header, 124, 12), chr(header[156])
            if size < 0:
                raise NotAPackage("not a Unity package")
            pad = (512 - size % 512) % 512
            unpacked += 512 + size + pad
            if unpacked > MAX_UNPACKED:
                raise NotAPackage("the package is larger than any real one")
            if kind == "L":                                              # a long name for the next entry
                if size > MAX_PATHNAME:
                    raise NotAPackage("not a Unity package")
                long_name = _read_exactly(gz, size).decode("utf-8", "replace").rstrip("\x00")
                _skip(gz, pad)
                continue
            parts = name.replace("\\", "/").lstrip("./").split("/")
            guid = parts[0] if len(parts) == 2 and GUID.fullmatch(parts[0]) else None
            part = parts[1] if guid else None
            if part == "pathname" and size <= MAX_PATHNAME:
                path = _read_exactly(gz, size).decode("utf-8", "replace").split("\n")[0].strip()
                _skip(gz, pad)
                if path:
                    assets.setdefault(guid, {"size": None, "preview": False})["path"] = path
            elif part in ("asset", "asset.meta") and kind in ("0", "\x00"):
                if part == "asset":
                    assets.setdefault(guid, {"size": None, "preview": False})["size"] = size
                if on_asset is not None and on_asset(guid, part, size, gz):
                    _skip(gz, pad)
                elif code is not None and part == "asset.meta" and size <= MAX_CODE_META:
                    meta = _read_exactly(gz, size)
                    _skip(gz, pad)
                    if b"PluginImporter:" in meta:
                        code.setdefault(guid, {})["plugin_editor"] = plugin_in_editor(meta)
                elif code is not None and part == "asset" and size <= MAX_ASMDEF:
                    data = _read_exactly(gz, size)
                    _skip(gz, pad)
                    if refs is not None and data.startswith(b"%YAML"):
                        refs.update(m.group(1).decode() for m in REF.finditer(data) if len(refs) < MAX_REFS)
                    elif b'"name"' in data[:4096] and data.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"{"):
                        editor_only = _asmdef_editor_only(data)
                        if editor_only is not None:
                            code.setdefault(guid, {})["asmdef"] = editor_only
                elif part == "asset" and refs is not None:
                    _scan(gz, size, refs)
                    _skip(gz, pad)
                else:
                    _skip(gz, size + pad)
            elif part == "preview.png" and 8 <= size <= MAX_PREVIEW and on_preview is not None:
                data = _read_exactly(gz, size)
                _skip(gz, pad)
                if data.startswith(PNG) and on_preview(guid, data) is not False:
                    assets.setdefault(guid, {"size": None, "preview": False})["preview"] = True
            else:
                if part == "preview.png" and 8 <= size <= MAX_PREVIEW:
                    assets.setdefault(guid, {"size": None, "preview": False})["preview"] = True
                _skip(gz, size + pad)
        else:
            raise NotAPackage("the package has more entries than any real one")
    except (OSError, EOFError, zlib.error) as e:   # gzip's own: not gzip at all, or damaged partway
        raise NotAPackage("not a Unity package, or a damaged one") from e
    return {g: a for g, a in assets.items() if a.get("path")}


# ----------------------------------------------------------------------------- the names in a .zip

def zip_name(info: zipfile.ZipInfo) -> str:
    """A zip member's name as its maker wrote it. A zip that doesn't say its names are UTF-8 (flag bit 11) is read as
    code page 437 by Python; most made on a Japanese computer are really Shift-JIS (cp932), and many others UTF-8."""
    if info.flag_bits & 0x800:
        return info.filename
    try:
        raw = info.filename.encode("cp437")
    except UnicodeEncodeError:
        return info.filename
    for codec in ("utf-8", "cp932"):
        try:
            return raw.decode(codec)
        except UnicodeDecodeError:
            pass
    return info.filename


def member_name(info: zipfile.ZipInfo) -> str:
    """A zip member's name as Look inside lists it (read_zip) and Extract finds it again: one spelling for both."""
    return clean_text(zip_name(info), 1000) or "(no name)"


def out_parts(path: str) -> list[str] | None:
    """A path from inside a package or zip as the folders and name it's written at, each a name that's safe on every
    system (safety.safe_name); None for one that climbs out ("..") or has nothing in it. An absolute path, or one
    with a drive, is taken as a path inside the folder it's written to."""
    parts = [p for p in str(path or "").replace("\\", "/").split("/") if p not in ("", ".")]
    if not parts or ".." in parts or len(parts) > 64:
        return None
    return [safe_name(p, 120) for p in parts]
