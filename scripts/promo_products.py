"""The products the Media workflow's videos and posters show (promo/products, never in the repository), unpacked from
a zip of that folder: products.json and the pictures it names, side by side.

    python3 scripts/promo_products.py ZIP FOLDER

The zip comes from an address in the PROMO_PRODUCTS_URL secret (.github/workflows/media.yml), so all of it is checked
before anything is written: products.json and pictures, each a plain file name (no folders, nothing that could land
outside FOLDER), within the sizes below, and products.json a list of products. A zip of the folder itself, as Finder
or Windows makes one (everything in one folder, with Finder's __MACOSX beside it), is taken as its files; anything
else in it that isn't a picture (scripts/export_screenshot_products.py's review.html, say) is left out, and so is a
product whose picture isn't there (as scripts/screenshots.py leaves it out), as long as one is. A name the zip didn't
mark as UTF-8 (Windows' Explorer) is read as UTF-8, or else Shift-JIS, as the exporter's Japanese names were written.
FOLDER must be new or empty, and is filled all at once. Anything wrong, and nothing is written: it says what.
Standard library only.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import zipfile
import zlib
from pathlib import Path

PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif")   # (as scripts/screenshots.py reads them)
STORES = ("booth", "gumroad", "jinxxy", "payhip", "itch")
MAX_FILES = 2000                     # products.json and its pictures
MAX_FILE = 25 * 1024 * 1024          # one picture, or products.json
MAX_TOTAL = 400 * 1024 * 1024        # all of them, unpacked
PLAIN = re.compile(r"[^/\\:\x00-\x1f]{1,200}")   # a file name alone: no folder, drive, or control character
LEFT_OUT = ("__MACOSX",)                          # Finder's copies of its own notes on each file
JUNK = (".DS_Store", "Thumbs.db", "desktop.ini")  # (what a computer leaves in a folder by itself)


def decoded(info: zipfile.ZipInfo) -> str:
    """The file's name: zipfile reads one not marked UTF-8 as cp437, which a Japanese name never is."""
    if info.flag_bits & 0x800:
        return info.filename
    raw = info.filename.encode("cp437")
    for encoding in ("utf-8", "cp932"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    return info.filename


def listed(z: zipfile.ZipFile) -> list[tuple[zipfile.ZipInfo, str]]:
    """The zip's files with the names they'll have in FOLDER (the one folder that holds them all taken away), and
    without Finder's and Windows' own. ValueError for a name that isn't a plain file name then."""
    entries = []
    for info in z.infolist():
        name = decoded(info)
        parts = name.split("/")
        if info.is_dir() or parts[0] in LEFT_OUT or parts[-1] in JUNK:
            continue
        entries.append((info, name))
    if len(entries) > MAX_FILES:
        raise ValueError(f"the zip has {len(entries)} files; at most {MAX_FILES}")
    tops = {n.split("/", 1)[0] for _, n in entries}
    if len(tops) == 1 and all("/" in n for _, n in entries):   # a zip of the folder itself: what's in it
        top = tops.pop()
        if top not in ("", ".", ".."):
            entries = [(i, n[len(top) + 1:]) for i, n in entries]
    for _, name in entries:
        if not PLAIN.fullmatch(name) or name in (".", "..") or name != name.strip():
            raise ValueError(f"{name!r} isn't a plain file name: the zip is products.json and pictures, side by side")
    return entries


def read(zip_path: Path) -> dict[str, bytes]:
    """products.json and every picture in the zip, by name, once each is checked; other files are left out.
    ValueError says what's wrong."""
    files: dict[str, bytes] = {}
    total = 0
    try:
        with zipfile.ZipFile(zip_path) as z:
            for info, name in listed(z):
                if name != "products.json" and not name.lower().endswith(PICTURES):
                    print(f"Left out {name!r}: not products.json or a picture")
                    continue
                if name in files:
                    raise ValueError(f"{name!r} is in the zip twice")
                if info.file_size > MAX_FILE:
                    raise ValueError(f"{name!r} is {info.file_size} bytes; at most {MAX_FILE}")
                with z.open(info) as f:   # (read no more than it says it holds: a zip can understate it)
                    data = f.read(MAX_FILE + 1)
                if len(data) > MAX_FILE or len(data) != info.file_size:
                    raise ValueError(f"{name!r} isn't the size the zip says it is")
                total += len(data)
                if total > MAX_TOTAL:
                    raise ValueError(f"the zip unpacks to more than {MAX_TOTAL} bytes")
                files[name] = data
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, zlib.error, OSError) as exc:
        raise ValueError(f"it couldn't be read ({type(exc).__name__}: {exc})") from None   # (encrypted, say)
    if "products.json" not in files:
        raise ValueError("the zip has no products.json")
    return files


def check(files: dict[str, bytes]) -> list[dict]:
    """products.json's products whose pictures are in the zip, each named and from a store screenshots.py knows."""
    try:
        items = json.loads(files["products.json"].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"products.json isn't JSON: {exc}") from None
    if not isinstance(items, list) or not items:
        raise ValueError("products.json isn't a list of products")
    shown = []
    for n, p in enumerate(items):
        if not isinstance(p, dict) or not isinstance(p.get("name"), str) or not p["name"].strip():
            raise ValueError(f"product {n + 1} in products.json has no name")
        if p.get("store") not in STORES:
            raise ValueError(f"{p['name']!r}: its store isn't one of {', '.join(STORES)}")
        if isinstance(p.get("image"), str) and p["image"] in files and p["image"] != "products.json":
            shown.append(p)
        else:
            print(f"Left out {p['name']!r}: its picture isn't in the zip")
    if not shown:
        raise ValueError("no product in products.json has its picture in the zip")
    return shown


def unpack(zip_path: Path, folder: Path) -> int:
    """Check the zip, then put its files in folder (new or empty) all at once. Returns how many products it shows."""
    files = read(zip_path)
    shown = check(files)
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ValueError(f"{folder} isn't an empty folder")
    folder.parent.mkdir(parents=True, exist_ok=True)
    temp = folder.parent / f".{folder.name}.unpacking-{os.getpid()}"
    try:
        temp.mkdir()
        for name, data in files.items():
            (temp / name).write_bytes(data)
        if folder.exists():
            folder.rmdir()
        temp.rename(folder)
    except OSError as exc:
        raise ValueError(f"{folder} couldn't be written: {exc}") from None
    finally:
        if temp.exists():
            shutil.rmtree(temp, ignore_errors=True)
    return len(shown)


def main(argv: list[str]) -> int:
    """Unpack ZIP into FOLDER, as the Media workflow does; 1, saying why, when the zip isn't used."""
    if len(argv) != 2:
        sys.exit(__doc__)
    try:
        n = unpack(Path(argv[0]), Path(argv[1]))
    except ValueError as exc:
        print(f"::error::The products' zip wasn't used: {exc}", flush=True)
        return 1
    print(f"{n} products in {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
