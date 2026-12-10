"""The products the Media workflow's videos and posters show (promo/products, never in the repository), unpacked from
a zip of that folder: products.json and the pictures it names, side by side.

    python3 scripts/promo_products.py ZIP FOLDER

The zip comes from an address in the PROMO_PRODUCTS_URL secret (.github/workflows/media.yml), so all of it is checked
before anything is written: only products.json and pictures, each a plain file name (no folders, nothing that could
land outside FOLDER), within the sizes below, and products.json a list of products whose pictures are all in the zip.
FOLDER must be new or empty. Anything wrong, and nothing is written: it says what. Standard library only.
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

PICTURES = (".png", ".jpg", ".jpeg", ".webp", ".gif")   # (as scripts/screenshots.py reads them)
STORES = ("booth", "gumroad", "jinxxy", "payhip", "itch")
MAX_FILES = 2000                     # products.json and its pictures
MAX_FILE = 25 * 1024 * 1024          # one picture, or products.json
MAX_TOTAL = 400 * 1024 * 1024        # all of them, unpacked
PLAIN = re.compile(r"[^/\\:\x00-\x1f]{1,200}")   # a file name alone: no folder, drive, or control character


def read(zip_path: Path) -> dict[str, bytes]:
    """Every file in the zip, by name, once each is checked. ValueError says what's wrong."""
    files: dict[str, bytes] = {}
    total = 0
    with zipfile.ZipFile(zip_path) as z:
        entries = [i for i in z.infolist() if not i.is_dir()]
        if len(entries) > MAX_FILES:
            raise ValueError(f"the zip has {len(entries)} files; at most {MAX_FILES}")
        for info in entries:
            name = info.filename
            if not PLAIN.fullmatch(name) or name in (".", "..") or name != name.strip():
                raise ValueError(f"{name!r} isn't a plain file name: the zip is products.json and pictures, side by side")
            if name != "products.json" and not name.lower().endswith(PICTURES):
                raise ValueError(f"{name!r} isn't products.json or a picture ({', '.join(PICTURES)})")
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
    if "products.json" not in files:
        raise ValueError("the zip has no products.json")
    return files


def check(files: dict[str, bytes]) -> list[dict]:
    """products.json's products: each named, from a store screenshots.py knows, with its picture in the zip."""
    try:
        items = json.loads(files["products.json"].decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"products.json isn't JSON: {exc}") from None
    if not isinstance(items, list) or not items:
        raise ValueError("products.json isn't a list of products")
    for n, p in enumerate(items):
        if not isinstance(p, dict) or not isinstance(p.get("name"), str) or not p["name"].strip():
            raise ValueError(f"product {n + 1} in products.json has no name")
        if p.get("store") not in STORES:
            raise ValueError(f"{p['name']!r}: its store isn't one of {', '.join(STORES)}")
        if not isinstance(p.get("image"), str) or p["image"] not in files or p["image"] == "products.json":
            raise ValueError(f"{p['name']!r}: its picture isn't in the zip")
    return items


def unpack(zip_path: Path, folder: Path) -> int:
    """Check the zip, then write its files into folder (new or empty). Returns how many products it has."""
    files = read(zip_path)
    items = check(files)
    if folder.exists() and any(folder.iterdir()):
        raise ValueError(f"{folder} isn't empty")
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (folder / name).write_bytes(data)
    return len(items)


def main(argv: list[str]) -> int:
    """Unpack ZIP into FOLDER, as the Media workflow does; 1, saying why, when the zip isn't used."""
    if len(argv) != 2:
        sys.exit(__doc__)
    try:
        n = unpack(Path(argv[0]), Path(argv[1]))
    except (ValueError, zipfile.BadZipFile) as exc:
        print(f"::error::The products' zip wasn't used: {exc}", flush=True)
        return 1
    print(f"{n} products in {argv[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
