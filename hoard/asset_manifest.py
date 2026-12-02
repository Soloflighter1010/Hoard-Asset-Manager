"""The open asset manifest: what a creator says about an asset they ship, in asset-manifest.json at the top of its
folder or archive (docs/ASSET-MANIFEST.md; its shape is docs/schemas/asset-manifest-v1.schema.json).

It's creator-supplied metadata: the asset's name, creator, version and kind, the avatars it fits, what it needs, its
picture and files, and its public pages on the stores. Never buyer credentials, private links, license keys or proof
of ownership. Hoard reads it on this computer only: a store link in it is kept as a link for you to open, and never
fetched (not its page, not its picture). A manifest that doesn't check out is ignored, and why is said.

Another tool reads the same format with the schema and the checks docs/ASSET-MANIFEST.md lists (this module uses
Hoard's own: schema.py for the shape, sets.product_link for a store's public pages).
"""
from __future__ import annotations

import json
import re
import unicodedata
import zipfile
from pathlib import Path, PurePosixPath

NAME = "asset-manifest.json"
SCHEMA = "asset-manifest-v1.schema.json"
MAX_BYTES = 64 * 1024   # a manifest is a few hundred bytes: a bigger one isn't read
IMAGE_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif")
# Where a manifest's store links may point (the order a product's one page is taken in, when it has several)
STORES = ("booth", "gumroad", "payhip", "itch", "jinxxy")
# A manifest's category, as the product type Hoard gives it (hoard/tags.py's PRODUCT_TYPES)
CATEGORIES = {c: c.lower() for c in ("Avatar", "Clothing", "Accessory", "Hair", "Texture", "Shader", "Gimmick",
                                     "Script", "Tool", "Animation", "World", "Other")}


class ManifestError(ValueError):
    """A manifest that isn't one Hoard can use: problems says each reason (at most 20)."""

    def __init__(self, problems: list[str]):
        super().__init__("; ".join(problems))
        self.problems = problems


def _no_duplicates(pairs):
    """A JSON object's members, refusing a name given twice (which readers would take differently)."""
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise ManifestError([f"$.{k}: given more than once"])
        seen[k] = v
    return seen


def _plain(text: str) -> bool:
    """Text without control or invisible formatting characters (which can make a name look like another), or spaces
    at its ends or in runs."""
    norm = unicodedata.normalize("NFC", text)
    return (norm == text and not any(unicodedata.category(c)[0] == "C" for c in text)
            and text == text.strip() and "  " not in text)


def valid_rel(rel) -> bool:
    """A relative path written with /, of plain names only: no "..", ".", empty parts, drives, streams, or
    characters some systems can't have in a name (the same rule as Hoard's own data files)."""
    if not isinstance(rel, str) or not rel or len(rel) > 1000 or rel.startswith("/"):
        return False
    for part in rel.split("/"):
        if (part in ("", ".", "..") or part != part.strip() or re.search(r'[<>:"\\|?*\x00-\x1f\x7f-\x9f]', part)
                or any(unicodedata.category(c)[0] == "C" for c in part)):
            return False
    return True


def parse(data) -> dict:
    """A manifest from its bytes or text, checked: its shape (the schema), then what a shape can't say. Returns it,
    with each store link as Hoard keeps it (a product's public page, without its query); raises ManifestError."""
    from .schema import errors
    from .sets import product_link
    if isinstance(data, bytes):
        if len(data) > MAX_BYTES:
            raise ManifestError([f"$: larger than {MAX_BYTES // 1024} KB"])
        try:
            data = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ManifestError(["$: not UTF-8 text"]) from None
    if len(data) > MAX_BYTES:
        raise ManifestError([f"$: larger than {MAX_BYTES // 1024} KB"])
    try:
        m = json.loads(data, object_pairs_hook=_no_duplicates)
    except ValueError as e:
        if isinstance(e, ManifestError):
            raise
        raise ManifestError([f"$: not JSON ({e.args[0] if e.args else e})"]) from None
    problems = errors(m, SCHEMA)
    if problems:
        raise ManifestError(problems)
    for key in ("name", "creator"):
        if not _plain(m[key]):
            problems.append(f"$.{key}: has hidden or control characters, or extra spaces")
    for key in ("compatible_avatars", "dependencies"):
        for i, value in enumerate(m.get(key, [])):
            if not _plain(value):
                problems.append(f"$.{key}[{i}]: has hidden or control characters, or extra spaces")
        if len({v.casefold() for v in m.get(key, [])}) != len(m.get(key, [])):
            problems.append(f"$.{key}: an entry is given twice")
    links = {}
    for store, url in m.get("store_links", {}).items():
        kept = product_link(store, url)
        if not kept:
            problems.append(f"$.store_links.{store}: not a product's public page on that store (a download page, an "
                            "inventory or another site isn't one)")
        else:
            links[store] = kept
    for i, rel in enumerate(m["files"]):
        if not valid_rel(rel):
            problems.append(f"$.files[{i}]: not a plain relative path inside the asset")
    if len({f.casefold() for f in m["files"]}) != len(m["files"]):
        problems.append("$.files: a file is listed twice")
    if NAME in (f.casefold() for f in m["files"]):
        problems.append(f"$.files: lists {NAME} itself")
    if "thumbnail" in m and (not valid_rel(m["thumbnail"]) or not m["thumbnail"].lower().endswith(IMAGE_EXT)):
        problems.append("$.thumbnail: not a relative path to a PNG, JPEG, WebP or GIF picture inside the asset")
    if problems:
        raise ManifestError(problems[:20])
    if links:
        m["store_links"] = links
    return m


def missing(m: dict, present) -> list[str]:
    """What a manifest lists that isn't in the asset: present is every file there, as /-separated paths from the
    manifest's own folder. Compared as Windows and macOS do, letter case aside."""
    have = {p.casefold() for p in present}
    gone = [f for f in m["files"] if f.casefold() not in have]
    if m.get("thumbnail") and m["thumbnail"].casefold() not in have:
        gone.append(m["thumbnail"])
    return gone


def check(m: dict, present) -> dict:
    """The manifest, if everything it lists is in the asset; raises ManifestError saying what isn't."""
    gone = missing(m, present)
    if gone:
        more = f" and {len(gone) - 5} more" if len(gone) > 5 else ""
        raise ManifestError([f"$.files: not in the asset: {', '.join(gone[:5])}{more}"])
    return m


def in_folder(folder: Path, files: list[str] | None = None) -> dict | None:
    """The manifest at the top of a folder, checked against what's in it (files: its files, /-separated, when they're
    known already), or None when there's none. Never through a link out of the folder. Raises ManifestError."""
    from .safety import UnsafePath, open_under
    there = folder / NAME
    if not there.is_symlink() and not there.exists():   # (none: a link is there, to be refused below)
        return None
    try:
        with open_under(folder, NAME) as fh:
            raw = fh.read(MAX_BYTES + 1)
    except FileNotFoundError:
        return None
    except (UnsafePath, OSError) as e:
        raise ManifestError([f"$: couldn't be read ({e})"]) from None
    m = parse(raw)
    if files is None:
        from .local import walk
        files = walk(folder)
    return check(m, files)


def in_zip(path: Path) -> dict | None:
    """The manifest at the top of a zip (or of its one top folder, as many are made), checked against what the zip
    holds, or None when there's none. Nothing is extracted: only the manifest is read, at most MAX_BYTES of it.
    Raises ManifestError."""
    try:
        with zipfile.ZipFile(path) as z:
            names = [i.filename for i in z.infolist() if not i.is_dir()]
            tops = {n.split("/", 1)[0] for n in names}
            base = ""
            if NAME not in names and len(tops) == 1 and f"{next(iter(tops))}/{NAME}" in names:
                base = next(iter(tops)) + "/"
            info = next((i for i in z.infolist() if i.filename == base + NAME), None)
            if info is None:
                return None
            if info.file_size > MAX_BYTES:
                raise ManifestError([f"$: larger than {MAX_BYTES // 1024} KB"])
            with z.open(info) as fh:
                raw = fh.read(MAX_BYTES + 1)
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError) as e:
        raise ManifestError([f"$: the zip couldn't be read ({e})"]) from None
    present = [n[len(base):] for n in names if n.startswith(base) and n != base + NAME]
    return check(parse(raw), present)


def find(source: Path, files: list[str] | None = None) -> dict | None:
    """The manifest of what's being added: a folder's, or a zip's; None for anything else, or when there's none.
    Raises ManifestError for one that's there but doesn't check out."""
    if source.is_dir():
        return in_folder(source, files)
    if source.suffix.lower() == ".zip":
        return in_zip(source)
    return None


def picture_of(source: Path, rel: str, limit: int) -> tuple[bytes, str] | None:
    """The picture a manifest names (rel), read from the folder or zip it's in: (its bytes, "png", "jpg" or "webp"),
    or None. Never through a link out of the folder; from a zip, only that one file, at most limit bytes of it."""
    from .safety import UnsafePath, open_under, picture_kind
    if not valid_rel(rel):
        return None
    try:
        if source.is_dir():
            with open_under(source, rel) as fh:
                data = fh.read(limit + 1)
        elif source.suffix.lower() == ".zip":
            with zipfile.ZipFile(source) as z:
                infos = {i.filename: i for i in z.infolist()}
                tops = {n.split("/", 1)[0] for n in infos}
                base = "" if NAME in infos else f"{next(iter(tops))}/" if len(tops) == 1 else ""
                info = infos.get(base + rel)
                if info is None or info.file_size > limit:
                    return None
                with z.open(info) as fh:
                    data = fh.read(limit + 1)
        else:
            return None
    except (UnsafePath, OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError):
        return None
    kind = picture_kind(data) if data and len(data) <= limit else None
    return (data, kind) if kind else None


def as_local(m: dict) -> dict:
    """What a Local product takes from its manifest: its name, creator and kind; its page (the first of its store
    links, in STORES's order: kept as a link, never read); suggested tags (its kind and the avatars it fits); a note
    naming the avatars it fits (the page says "For <note>."); its thumbnail's path; and, kept with its record for
    Hoard ready, its ID, version and what it needs."""
    from .tags import clean_tag
    page = next(((s, m["store_links"][s]) for s in STORES if s in m.get("store_links", {})), None)
    tags = [clean_tag(t) for t in [CATEGORIES.get(m.get("category"), ""), *m.get("compatible_avatars", [])]]
    note = ", ".join(m.get("compatible_avatars", []))
    return {"name": m["name"], "creator": m["creator"], "page": page,
            "type": CATEGORIES.get(m.get("category")), "suggested_tags": [t for t in dict.fromkeys(tags) if t][:30],
            "note": note[:300], "thumbnail": m.get("thumbnail"),
            "from_manifest": {"asset_id": m["asset_id"], "version": m["version"],
                              **({"thumbnail": m["thumbnail"]} if m.get("thumbnail") else {}),
                              **({"dependencies": m["dependencies"]} if m.get("dependencies") else {})}}


def clean_record(value) -> dict | None:
    """A Local record's note of its manifest ({"asset_id", "version", "thumbnail"?, "dependencies"?}), checked as the
    manifest was, or None (Local's records are read back from a file other programs can change)."""
    from .schema import SCHEMAS, _pattern
    props = SCHEMAS[SCHEMA]["properties"]
    if not isinstance(value, dict) or not set(value) <= {"asset_id", "version", "thumbnail", "dependencies"}:
        return None
    needs = value.get("dependencies", [])
    if not isinstance(needs, list) or len(needs) > 30 or not all(isinstance(d, str) and 0 < len(d) <= 200 and _plain(d)
                                                                  for d in needs):
        return None
    for key in ("asset_id", "version"):
        v = value.get(key)
        if not isinstance(v, str) or len(v) > props[key]["maxLength"] or not _pattern(props[key]["pattern"]).search(v):
            return None
    if "thumbnail" in value and not (valid_rel(value["thumbnail"]) and value["thumbnail"].lower().endswith(IMAGE_EXT)):
        return None
    return value


def example() -> dict:
    """A small manifest that checks out, for the docs and the tests."""
    return {"schema_version": 1, "asset_id": "example-creator.cyberpunk-jacket", "name": "Cyberpunk Jacket",
            "creator": "Example Creator", "version": "2.4.0", "category": "Clothing",
            "compatible_avatars": ["Novabeast", "Rexouium"],
            "store_links": {"booth": "https://booth.pm/en/items/1234567"},
            "dependencies": ["Poiyomi Toon Shader"], "thumbnail": "preview.png",
            "files": ["CyberpunkJacket.unitypackage"]}


def _main(argv: list[str]) -> int:
    """python -m hoard.asset_manifest PATH...: checks each manifest, folder or zip, saying what's wrong."""
    worst = 0
    for arg in argv:
        p = Path(arg)
        try:
            if p.is_dir() or p.suffix.lower() == ".zip":
                m = find(p)
                if m is None:
                    print(f"{arg}: no {NAME} at its top")
                    worst = max(worst, 1)
                    continue
            else:
                m = parse(p.read_bytes())
            print(f"{arg}: OK ({m['name']} {m['version']} by {m['creator']}, {len(m['files'])} "
                  f"{'file' if len(m['files']) == 1 else 'files'})")
        except ManifestError as e:
            worst = 2
            print(f"{arg}: not a manifest Hoard can use:")
            for problem in e.problems:
                print(f"  {problem}")
        except OSError as e:
            worst = 2
            print(f"{arg}: couldn't be read ({e})")
    return worst


if __name__ == "__main__":
    import sys
    raise SystemExit(_main(sys.argv[1:]))
