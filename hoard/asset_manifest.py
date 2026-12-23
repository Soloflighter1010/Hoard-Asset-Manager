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
# Where a manifest's store links may point (the order a product's one page is taken in, when it has several). Jinxxy's
# too, last: Hoard keeps such a link as a bookmark for you to open and never reads it (stores/policy.py: Hoard no
# longer reaches Jinxxy), so a creator who sells there has their manifest count all the same.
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
    for key in ("name", "creator", "generator"):
        if key in m and not _plain(m[key]):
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
    if m.get("thumbnail") and m["thumbnail"].casefold() not in have | {f.casefold() for f in m["files"]}:
        gone.append(m["thumbnail"])   # (its picture too, when it isn't one of the files: said once)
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


def _clutter(name: str) -> bool:
    """A system's own entry in a zip, never the asset's: macOS Finder's __MACOSX folder, .DS_Store, Thumbs.db..."""
    parts = name.split("/")
    return parts[0] == "__MACOSX" or parts[-1].lower() in (".ds_store", "thumbs.db", "desktop.ini")


def _zip_base(names) -> str:
    """Where a zip's manifest is looked for: its top, or its one top folder ("Jacket/") when the manifest is there,
    whatever clutter a system left beside it (a zip made in macOS Finder has __MACOSX/ too)."""
    names = [n for n in names if not _clutter(n)]
    tops = {n.split("/", 1)[0] for n in names}
    if NAME not in names and len(tops) == 1 and f"{next(iter(tops))}/{NAME}" in names:
        return next(iter(tops)) + "/"
    return ""


def in_zip(path: Path) -> dict | None:
    """The manifest at the top of a zip (or of its one top folder, as many are made), checked against what the zip
    holds, or None when there's none. Nothing is extracted: only the manifest is read, at most MAX_BYTES of it.
    Raises ManifestError."""
    try:
        with zipfile.ZipFile(path) as z:
            names = [i.filename for i in z.infolist() if not i.is_dir()]
            base = _zip_base(names)
            info = next((i for i in z.infolist() if i.filename == base + NAME), None)
            if info is None:
                return None
            if info.file_size > MAX_BYTES:
                raise ManifestError([f"$: larger than {MAX_BYTES // 1024} KB"])
            with z.open(info) as fh:
                raw = fh.read(MAX_BYTES + 1)
    except (zipfile.BadZipFile, OSError, RuntimeError, NotImplementedError) as e:
        raise ManifestError([f"$: the zip couldn't be read ({e})"]) from None
    present = [n[len(base):] for n in names if n.startswith(base) and n != base + NAME and not _clutter(n)]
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
                info = infos.get(_zip_base([i.filename for i in z.infolist() if not i.is_dir()]) + rel)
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
                              **({"generator": m["generator"]} if m.get("generator") else {}),
                              **({"thumbnail": m["thumbnail"]} if m.get("thumbnail") else {}),
                              **({"dependencies": m["dependencies"]} if m.get("dependencies") else {})}}


def clean_record(value) -> dict | None:
    """A Local record's note of its manifest ({"asset_id", "version", "thumbnail"?, "dependencies"?, "generator"?}),
    checked as the manifest was, or None (Local's records are read back from a file other programs can change)."""
    from .schema import SCHEMAS, _pattern
    props = SCHEMAS[SCHEMA]["properties"]
    if not isinstance(value, dict) or not set(value) <= {"asset_id", "version", "thumbnail", "dependencies", "generator"}:
        return None
    if "generator" in value and not (isinstance(value["generator"], str) and 0 < len(value["generator"]) <= 100
                                     and _plain(value["generator"])):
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


# ---------------------------------------------------------------- the manifests Hoard writes beside your downloads
# For the stores Hoard still reads, each downloaded product's folder gets an asset-manifest.json Hoard writes from what
# it knows (the catalog entry: its store page, name, creator, files, picture), so the folder still says what it is if
# the store can't be reached one day (as Jinxxy can't, since 5.2.1). It's marked as Hoard's ("generator"), never
# written over one the creator shipped or one you wrote, and kept up to date as the files change.
GENERATED_STORES = {"Booth": "booth", "Gumroad": "gumroad", "Payhip": "payhip", "Itch": "itch"}
GENERATOR = "Hoard"   # (its version follows: "Hoard 5.3.0")
_VERSION_IN_NAME = re.compile(r"(?<![0-9A-Za-z.])[vV]?(\d{1,4}(?:\.\d{1,4}){1,3})(?![0-9])")


def _id_part(text: str) -> str:
    """Text as one part of an asset_id: lower case letters, digits and -, at most 63 characters."""
    part = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower())
    return part.strip("-")[:63].strip("-")


def _tidy(text) -> str:
    """Text as a manifest keeps a name: NFC, single spaces, no control characters."""
    text = unicodedata.normalize("NFC", str(text or ""))
    return " ".join("".join(c for c in text if unicodedata.category(c)[0] != "C").split())


def guess_version(files: list[str], fallback: str) -> str:
    """A version from the product's file names (Jacket_v2.4.unitypackage: 2.4), the highest one there; else fallback
    (the date its newest file was downloaded, as Hoard writes it)."""
    found = [m.group(1) for f in files for m in _VERSION_IN_NAME.finditer(PurePosixPath(f).stem)]
    if not found:
        return fallback
    return max(found, key=lambda v: tuple(int(n) for n in v.split(".")))


def from_catalog(entry: dict, product_id, category: str | None, version: str, thumbnail: str | None) -> dict | None:
    """The manifest Hoard writes for a downloaded product (a catalog entry from a store it still reads), checked as
    any manifest is; None when it can't be one (a name that isn't plain text, no files that can be listed)."""
    from . import __version__
    store = GENERATED_STORES.get(entry.get("store"))
    if not store:
        return None
    files = [f for f in entry.get("files") or [] if valid_rel(f) and f.casefold() != NAME][:500]
    own = _id_part(product_id or "") or _id_part(entry.get("name") or "")
    m = {"schema_version": 1, "asset_id": f"{store}.{own}"[:120].rstrip("-."), "name": _tidy(entry.get("name"))[:300],
         "creator": _tidy(entry.get("creator"))[:200], "version": version,
         **({"category": category.capitalize()} if category and category.capitalize() in CATEGORIES else {}),
         **({"store_links": {store: entry["page"]}} if entry.get("page") else {}),
         **({"thumbnail": thumbnail} if thumbnail and thumbnail.lower().endswith(IMAGE_EXT) else {}),
         "files": files, "generator": f"{GENERATOR} {__version__}"}
    # (what a manifest can do without, left out in turn when it doesn't check out: a page that isn't a product's own
    # public one, then a picture whose path a manifest can't name; never its name or its files)
    for drop in (None, "store_links", "thumbnail"):
        m.pop(drop, None)
        try:
            parse(json.dumps(m))
            return m
        except ManifestError:
            continue
    return None


def hoards_own(folder: Path) -> bool:
    """Whether the asset-manifest.json at the top of a folder is one Hoard wrote (so Hoard may replace or delete it):
    a manifest that checks out as a shape, whose generator is Hoard. Never through a link."""
    from .safety import UnsafePath, open_under
    try:
        with open_under(folder, NAME) as fh:
            raw = fh.read(MAX_BYTES + 1)
        m = parse(raw)
    except (UnsafePath, OSError, ManifestError):
        return False
    return str(m.get("generator") or "").split(" ", 1)[0] == GENERATOR


def write_beside(folder: Path, m: dict, base: Path) -> str:
    """Write Hoard's manifest at the top of a downloaded product's folder: "written", "same" (it's there already),
    or "kept" (one that isn't Hoard's is there: the creator's, or yours, which is never written over). base: the
    library folder it's in, which the write never leaves."""
    from .safety import write_file_safely
    there = folder / NAME
    if there.is_symlink() or (there.exists() and not hoards_own(folder)):
        return "kept"
    text = json.dumps(m, indent=2, ensure_ascii=False) + "\n"
    try:
        if there.exists() and there.read_text("utf-8") == text:
            return "same"
    except (OSError, UnicodeDecodeError):
        pass
    write_file_safely(there, text, base)
    return "written"


# ---------------------------------------------------------------- the manifest maker in Hoard's window
# (ui/ManifestMaker.svelte, hoard/api/manifest.py): a folder's files, the manifest there, a draft checked as any manifest
# is, and saved at the folder's top. The same checks as everywhere else: the maker never has rules of its own.
HOARDS_OWN = {"asset.json", "_manifest.json", NAME}   # Hoard's files beside a download (and _thumbnail.*): not the asset's


def listing(folder: Path) -> dict:
    """What the maker offers for a folder: its files (the asset's, Hoard's own left out, at most 500, "more" saying how
    many weren't listed) and the pictures among them, with the _thumbnail Hoard saved for a download. Never through a
    link. Raises ValueError for a folder with far too many files."""
    from .local import walk
    every = [f for f in walk(folder) if f.casefold() not in HOARDS_OWN and not f.startswith("_thumbnail.")]
    pictures = [f for f in every if f.lower().endswith(IMAGE_EXT)]
    pictures += sorted(p.name for p in folder.glob("_thumbnail.*")
                       if p.suffix.lower() in IMAGE_EXT and p.is_file() and not p.is_symlink())
    return {"files": every[:500], "more": max(0, len(every) - 500), "pictures": pictures[:200]}


def already(folder: Path) -> dict | None:
    """The manifest at the top of a folder, for the maker to start from: {"manifest": what it says (as far as it's
    JSON), "problems": why it doesn't check out ([] when it does), "hoards": whether Hoard wrote it}; None when
    there's none. Never through a link."""
    from .safety import UnsafePath, open_under
    if not (folder / NAME).exists() and not (folder / NAME).is_symlink():
        return None
    try:
        with open_under(folder, NAME) as fh:
            raw = fh.read(MAX_BYTES + 1)
    except (UnsafePath, OSError) as e:
        return {"manifest": None, "problems": [f"$: couldn't be read ({e})"], "hoards": False}
    try:
        shape = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        shape = None
    try:
        m = parse(raw)
        check(m, walk_present(folder))
        problems = []
    except ManifestError as e:
        problems = e.problems
    return {"manifest": shape if isinstance(shape, dict) else None, "problems": problems,
            "hoards": not problems and str(shape.get("generator") or "").split(" ", 1)[0] == GENERATOR}


def walk_present(folder: Path) -> list[str]:
    """Every file in a folder, as a manifest's files are checked against (Hoard's _thumbnail among them)."""
    from .local import walk
    return walk(folder) + [p.name for p in folder.glob("_thumbnail.*") if p.is_file() and not p.is_symlink()]


def draft(value, folder: Path | None) -> tuple[dict | None, list[str]]:
    """A manifest the maker made (as an object), checked: (the manifest as it's saved, []) when it checks out
    against the folder (when there is one), else (None, what's wrong)."""
    if not isinstance(value, dict):
        return None, ["$: not a manifest"]
    try:
        m = parse(json.dumps(value, ensure_ascii=False))
        if folder is not None:
            check(m, walk_present(folder))
    except ManifestError as e:
        return None, e.problems
    except (TypeError, ValueError) as e:
        return None, [f"$: {e}"]
    return m, []


def save(folder: Path, value, replace: bool = False) -> dict:
    """Save a manifest the maker made at the top of folder. Raises ManifestError for one that doesn't check out, and
    FileExistsError when another manifest is there that isn't Hoard's, unless replace. A manifest you save is yours:
    any generator is dropped, so Hoard never writes over it after."""
    from .safety import write_file_safely
    value = {k: v for k, v in value.items() if k != "generator"} if isinstance(value, dict) else value
    m, problems = draft(value, folder)
    if problems:
        raise ManifestError(problems)
    there = folder / NAME
    if there.is_symlink():
        raise ManifestError([f"$: {NAME} there is a link; Hoard doesn't write through one"])
    if there.exists() and not replace and not hoards_own(folder):
        raise FileExistsError(str(there))
    write_file_safely(there, json.dumps(m, indent=2, ensure_ascii=False) + "\n", folder)
    return m


def one_zip(files) -> str | None:
    """The one zip a download is (its files: one .zip, beside nothing but what Hoard keeps with it), or None."""
    own = [f for f in files or [] if not f.startswith("_thumbnail.") and f not in ("asset.json", NAME)]
    return own[0] if len(own) == 1 and "/" not in own[0] and own[0].lower().endswith(".zip") else None


def zip_manifest(folder: Path, files) -> dict | None:
    """The creator's manifest inside a download that's one zip (one_zip), checked, or None (none, or one that doesn't
    check out). Only the manifest is read from the zip, never through a link."""
    rel = one_zip(files)
    if not rel or (folder / rel).is_symlink():
        return None
    try:
        return in_zip(folder / rel)
    except ManifestError:
        return None


def _summary(m: dict) -> dict:
    """What the Downloads index keeps of a manifest: its asset_id, version, generator and what it needs."""
    return {"asset_id": m["asset_id"], "version": m["version"], **({"generator": m["generator"]} if m.get("generator") else {}),
            **({"dependencies": m["dependencies"]} if m.get("dependencies") else {})}


def summary_of(folder: Path, files=None) -> dict | None:
    """What the Downloads index keeps of a download's own asset-manifest.json (its creator's, or the one Hoard
    wrote): its asset_id, version, generator and what it needs, as a Local product's from_manifest is; None when it
    has none, or one whose shape doesn't check out. A download that's one zip with its creator's manifest inside
    (files: the record's) has that one, over any Hoard wrote. Its files aren't checked against the folder here (the
    index reads every product's each time it's built): it's what the manifest says, never more. Never through a
    link."""
    from .safety import UnsafePath, open_under
    there, top = folder / NAME, None
    try:
        if not there.is_symlink() and there.is_file():
            with open_under(folder, NAME) as fh:
                top = parse(fh.read(MAX_BYTES + 1))
    except (UnsafePath, OSError, ManifestError):
        top = None
    if top is None or top.get("generator"):   # (none, or only Hoard's: the creator's, in its zip, comes first)
        inside = zip_manifest(folder, files) if files else None
        if inside:
            return _summary(inside)
    return _summary(top) if top else None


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
