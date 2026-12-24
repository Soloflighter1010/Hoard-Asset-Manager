"""The downloads view: what's on disk, with files, sizes, images and matches across stores."""
from __future__ import annotations

import os
import re
import stat
import subprocess
import sys
import unicodedata
from pathlib import Path

from . import previous, reach
from .paths import HERE
from .safety import DataFileError, read_json_file, safe_join, store_link
from .sets import product_link, public_page
from .tags import TagMatcher, TagStore, key_resolver, tag_overview


IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}


PREVIEW_HINT = re.compile(r"preview|thumb|cover|icon|promo|banner", re.I)


VERSION_RX = re.compile(r"\bv?\d+(?:\.\d+)*\b", re.I)


# ----------------------------------------------------------------------------- index

def _norm(s: str) -> str:
    """A name reduced to letters and digits, without version numbers, for matching across stores."""
    s = unicodedata.normalize("NFKC", s or "").lower()
    return re.sub(r"[\W_]+", "", VERSION_RX.sub(" ", s))


def _same_creator(a: str, b: str) -> bool:
    """True when two creator names are probably the same creator (or one is unknown)."""
    na, nb = _norm(a), _norm(b)
    if "unknowncreator" in (na, nb):
        return True
    return bool(na and nb and (na == nb or na in nb or nb in na))


def _thumbnail(folder: Path, files: list[str], listing=None) -> str | None:
    """_thumbnail.* saved by the downloader (a PNG, JPEG or GIF one first, which Hoard for Unity shows too: a WebP or
    AVIF one can have a copy beside it, issue #407), else a preview-looking image, else any image. listing: the names
    in the folder, when they've been listed already."""
    try:
        for p in sorted(folder.glob("_thumbnail.*") if listing is None else
                        (Path(n) for n in listing if n.lower().startswith("_thumbnail.")), key=lambda p: (p.suffix.lower() in (".webp", ".avif"), p.name)):
            if p.suffix.lower() in IMAGE_EXT:
                return p.name
    except OSError:
        pass
    images = [f for f in files if Path(f).suffix.lower() in IMAGE_EXT]
    for f in images:
        if PREVIEW_HINT.search(Path(f).stem):
            return f
    return images[0] if images else None


STORES = ("Booth", "Gumroad", "Jinxxy", "Payhip", "Itch", "Local")


def library_status(root: Path) -> dict:
    """What's actually under root, plus other places downloads might be, for troubleshooting."""
    stores = {}
    for store in STORES:
        m = root / store / "_manifest.json"
        count = 0
        if m.exists():
            try:
                data = read_json_file(m, 64 * 1024 * 1024)   # the same size-limited reader as everywhere else
                assets = data.get("assets") if isinstance(data, dict) else None
                count = sum(1 for a in assets.values() if isinstance(a, dict) and isinstance(a.get("files"), dict)
                            and a["files"]) if isinstance(assets, dict) else -1
            except (DataFileError, ValueError, OSError, RecursionError):
                count = -1
        stores[store] = {"manifest": str(m), "found": m.exists(), "assets": count}
    def subdirs(d: Path) -> list[Path]:
        """A folder's subfolders (at most 200), or none when it can't be read."""
        try:
            return [p for p in d.iterdir() if p.is_dir()][:200]
        except OSError:
            return []

    # the default folder, the parent, siblings, and subfolders of root
    candidates = [HERE / "downloads", root.parent, *subdirs(root.parent), *subdirs(root)]
    elsewhere = []
    for c in candidates:
        try:
            if c.resolve() != root.resolve() and any((c / s / "_manifest.json").exists() for s in STORES):
                elsewhere.append(str(c))
        except OSError:
            pass
    return {"root_exists": root.is_dir(), "stores": stores, "elsewhere": elsewhere}


def _linked_folder(location: str, look: bool = True) -> Path | None:
    """A Local item's own folder, if it's a plain absolute path that isn't a link. look=False: one on a drive that
    isn't connected now, so not looked at (whether it's a link is seen when it's back)."""
    from .downloader import valid_location
    if not valid_location(location) or (look and os.path.islink(location)):
        return None
    return Path(location)


def problems(assets: list[dict], checked: dict | None = None, failed: dict | None = None) -> dict:
    """What's wrong with each product, by its tag_key, for an error mark on its tile (issue #334): each as
    {"kind": "folder"} (a Local product's own folder isn't there), {"kind": "away"} (it's on a drive that isn't connected
    now: hoard/reach.py), {"kind": "missing", "n"} (files gone from disk),
    {"kind": "changed", "n"} (files the last check of the downloads found changed: downloader.last_integrity) or
    {"kind": "failed", "why", "at"} (a download of it that didn't finish: asset_updates' "failed"). A product with
    none isn't in it."""
    out: dict[str, list] = {}
    for a in assets:
        if a.get("away"):
            out.setdefault(a["tag_key"], []).append({"kind": "away"})
        elif a.get("folder_gone"):
            out.setdefault(a["tag_key"], []).append({"kind": "folder"})
        elif a.get("missing"):
            out.setdefault(a["tag_key"], []).append({"kind": "missing", "n": a["missing"]})
    changed: dict[str, int] = {}
    key_of = key_resolver()
    for x in (checked or {}).get("problems") or []:
        if x.get("kind") == "changed" and x.get("name"):
            k = key_of(x["store"], x["name"], x.get("store_id"))
            changed[k] = changed.get(k, 0) + 1
    for k, n in changed.items():
        out.setdefault(k, []).append({"kind": "changed", "n": n})
    for k, e in (failed or {}).items():
        out.setdefault(k, []).append({"kind": "failed", "why": e.get("why") or "", "at": e.get("at") or ""})
    return out


def _what_it_needs(assets: list[dict]) -> None:
    """Each manifest's dependencies, looked for among your downloads: its manifest's "needs", each {"name", "have":
    [{"id", "store"}]} (the products whose names are it, or start with it: "Poiyomi Toon Shader" is "Poiyomi Toon
    Shader 9.0"). Only your own downloads are looked in; nothing is fetched."""
    names = [(_norm(a["name"]), a) for a in assets]
    for a in assets:
        m = a.get("manifest")
        if not m or not m.get("dependencies"):
            continue
        needs = []
        for dep in m["dependencies"][:30]:
            want = _norm(dep)
            have = [{"id": b["id"], "store": b["store"]} for n, b in names
                    if b is not a and len(want) >= 4 and (n == want or n.startswith(want))][:5] if want else []
            needs.append({"name": dep, "have": have})
        a["manifest"] = {**m, "needs": needs}


def _local_records(root: Path) -> dict:
    """Local's records, by their catalog folders ("Local/..."): what only they keep, which catalog.json (read by Hoard
    for Unity, to its schema) doesn't carry: a product's folder in Local (issue #479), and whether it was taken out of
    the Local sync folder (issue #388). Empty when there's no Local, or its records can't be read."""
    from .downloader import Manifest
    try:
        if not (root / "Local" / "_manifest.json").is_file():
            return {}
        return {f"Local/{r['folder']}": r for r in Manifest(root / "Local").assets.values() if isinstance(r.get("folder"), str)}
    except (DataFileError, OSError, ValueError):
        return {}


def _plain(st) -> bool:
    """Whether what lstat said is an ordinary file: not a link, nor (on Windows) anything else that leads elsewhere."""
    return stat.S_ISREG(st.st_mode) and not getattr(st, "st_file_attributes", 0) & 0x400   # FILE_ATTRIBUTE_REPARSE_POINT


def _look(folder: Path, files: list[str], own: Path, linked: bool, not_here: bool, local: bool, was: dict | None) -> dict:
    """What a product's folder has on disk: its files with their sizes, the picture it shows, what its
    asset-manifest.json says and its previous versions. The folder is listed once, and the files in it are answered
    from that (on Windows a listing carries their sizes, so none is asked about on its own); a file in a subfolder,
    one that isn't there under its exact name, and a link are each looked at as safe_join allows. own: where a
    picture may come from (a linked item's copy in Local); local: a Local product, whose picture can be changed and
    whose manifest its record keeps; was: this product's last look, whose manifest is kept while its file is the same."""
    from .asset_manifest import NAME, one_zip, summary_of
    found, total, missing, newest, listing, stats = [], 0, 0, 0.0, {}, {}
    try:   # (resolved once, not again for each file: issue #476; safe_join does it itself if this can't)
        inside = folder.resolve() if files and not not_here else None
    except (OSError, ValueError):
        inside = None
    if not not_here:
        try:
            with os.scandir(inside or folder) as entries:
                listing = {d.name: d for d in entries}
        except OSError:   # (gone, or can't be read: each file says so for itself)
            pass
    if not_here:   # each of its files as it was recorded, none of them looked at
        found = [{"path": rel, "size": None, "missing": True} for rel in files]
    for rel in [] if not_here else files:
        try:
            st = listing[rel].stat(follow_symlinks=False) if rel in listing else None
            if st is None or not _plain(st):
                target = safe_join(folder, rel, inside)
                if target is None:
                    continue
                st = target.stat()
            total += st.st_size
            newest = max(newest, st.st_mtime)
            stats[rel] = (st.st_mtime_ns, st.st_size)
            found.append({"path": rel, "size": st.st_size})
        except OSError:
            missing += 1
            found.append({"path": rel, "size": None, "missing": True})
    folder_gone = bool(linked and found and missing == len(found) and not not_here and not folder.is_dir())
    # Pictures are only served from the downloads folder: an item listed where it is has a copy of one there
    # (Local/_linked/..., see local.keep_picture), never one from its own folder
    thumb = _thumbnail(own, []) if linked else _thumbnail(folder, files, None if not listing else listing)
    thumb_v = None
    if thumb and thumb.startswith("_thumbnail.") and local:   # a picture you can choose (local.py): a new one is a
        try:                                                  # new address
            thumb_v = own.joinpath(thumb).stat().st_mtime_ns // 1000000
        except OSError:
            pass
    says, sign = None, None
    if not local and not not_here:   # (read again only when its file, or the one zip it can be in, isn't the same)
        zipped = one_zip(files)
        try:
            m = listing[NAME].stat(follow_symlinks=False) if NAME in listing else None
            sign = (None if m is None else (m.st_mtime_ns, m.st_size), stats.get(zipped) if zipped else None)
        except OSError:
            sign = None
        if was and sign is not None and was.get("sign") == sign:
            says = was["manifest"]
        elif sign != (None, None):
            says = summary_of(folder, files)
    there = previous.FOLDER in listing or any("/" in f or "\\" in f for f in files)
    return {"files": found, "size": total, "missing": missing, "modified": newest or None, "folder_gone": folder_gone,
            "thumb": thumb, "thumb_v": thumb_v, "manifest": says, "sign": sign,
            # what updates replaced (hoard/previous.py)
            "previous": previous.listed(folder, files) if there and not linked else []}


def build_index(root: Path, catalog: list[dict], libraries: list[Path] | None = None, progress=None,
                looks: dict | None = None, changed: set | None = None, known: dict | None = None,
                numbers: dict | None = None) -> dict:
    """The data behind the page: every downloaded asset with its files, sizes, image and matches. libraries: every
    library folder, the downloads folder (root) first (hoard/libraries.py); an asset in another one is named by its
    number there ("@1/Booth/...") wherever the page names a place, and one in a folder that isn't among them isn't
    shown. progress: called with how many records are read (issue #200). looks: what each product's folder had when
    it was last looked at, kept by the caller and brought up to date here; changed: the only products to look at on
    disk again (their folders, as catalog.json names them), the rest being as they were (None: every one). known:
    each product's id by its library folder and folder, as collect_catalog filled it (read from the records if not).
    numbers: the number each download goes by ("id"), kept by the caller, so one keeps its own as others come and go,
    and none is ever another's (the page's open details, what's ticked and the Library's Show in Downloads name it)."""
    from .library import store_for_url   # (here: library reads this module)
    libraries = libraries or [root]
    identities = {}
    from . import storage
    if known is not None:
        identities = {(lib or str(root), folder): uid for (lib, folder), uid in known.items()}
    elif storage.enabled():
        from .downloader import read_manifests
        for base in libraries:
            for record in read_manifests(base):
                identities[(str(base), record["store"] + "/" + record["folder"])] = record.get("library_id") or record.get("key")
    from .downloader import STORE_DIRS, local_manifests   # (Local products whose creator described them: Hoard ready)
    looks = looks if looks is not None else {}
    described = {(str(base), f"{STORE_DIRS['local']}/{folder}"): note   # (by the catalog's folder: Local/<creator>/...)
                 for base in libraries for folder, note in local_manifests(base).items()}
    assets, gone = [], 0
    local_recs = _local_records(root)   # (what only Local's records keep, by folder: its folder in Local, #479; #388's mark)
    # a Local item listed where it is, on a drive or share that doesn't answer now, isn't read at all (hoard/reach.py)
    # (when only some are looked at again, the rest's are as they were found, and none is waited for: a drive that's
    # back is noticed on its own, AppServer._drives_back)
    known = {} if changed is None else {sign[1]: sign[2] for sign, _here in looks.values() if sign[1]}
    away = {where for where, gone_away in known.items() if gone_away}
    away |= reach.away(e["location"] for e in catalog if e.get("location") and e["location"] not in known)
    key_of = key_resolver()
    seen = {}   # (this time's looks: a product no longer listed leaves them)
    numbers, here_before = {} if numbers is None else numbers, {}
    for i, e in enumerate(catalog):
        named = (e.get("library") or "", e["folder"])
        here_before[named] = here_before.get(named, 0) + 1   # (two records in one folder: each its own number)
        number = numbers.setdefault((*named, here_before[named]), len(numbers))
        if progress:
            progress(i + 1)
        linked = e.get("location")   # a Local item listed where it is (issue #80)
        lib = 0
        if e.get("library"):
            lib = next((n for n, r in enumerate(libraries) if n and str(r) == e["library"]), None)
            if lib is None:
                continue
        base = libraries[lib]
        place = f"@{lib}/{e['folder']}" if lib else e["folder"]   # how the page names it
        not_here = bool(linked) and linked in away
        folder = _linked_folder(linked, look=not not_here) if linked else safe_join(base, e["folder"])
        if folder is None:  # a folder that would lead outside the downloads isn't shown
            continue
        own = safe_join(base, e["folder"]) if linked else folder
        key, sign = (lib, e["folder"]), (tuple(e.get("files", [])), linked, not_here)
        was = looks.get(key)
        if changed is None or e["folder"] in changed or was is None or was[0] != sign:
            here = _look(folder, e.get("files", []), own, bool(linked), not_here, e["store"] == "Local", was and was[1])
        else:
            here = was[1]
        seen[key] = (sign, here)
        files, missing = here["files"], here["missing"]
        if files and missing == len(files) and not here["folder_gone"] and not not_here:
            # every file was deleted from disk: it isn't a download any more, so it isn't shown, and the library
            # offers it again (issue #24). Its record is kept, so downloading it again works as before. A Local
            # product listed where it is whose folder has gone is shown, saying so (issue #334): moved, it can be
            # listed again where it is now; there's nothing to download again.
            gone += 1
            continue
        source = store_for_url(e.get("page")) if e["store"] == "Local" else None
        mine = local_recs.get(e["folder"], {}) if e["store"] == "Local" and not lib else {}
        assets.append({
            "id": number,
            "store": e["store"],
            "name": e["name"],
            "creator": e["creator"],
            "variants": e.get("variants"),
            "url": store_link(e["store"], e.get("url")),
            # its public page (catalog.json), for credits; a Local product's, the store page you gave it (issue #416)
            "page": product_link(source or e["store"].lower(), e.get("page")),
            # what Copy store link copies: its public page, never a page of the buyer's own (a Gumroad purchase's link
            # is its download page, which opens its files for whoever has it)
            "public": public_page(source or e["store"].lower(), e.get("page"), e.get("url")),
            "source": source,   # (a Local product's page's store: its tab in Local, issue #416)
            "folder": place,
            "catalog_folder": e["folder"],   # as catalog.json (and Hoard for Unity's project reports) name it
            "library": lib,
            "abs_folder": str(folder),
            "linked": bool(linked),
            "sync_gone": mine.get("sync_gone") is True,   # (taken out of the Local sync folder: issue #388)
            "note": e.get("note"),
            # Hoard ready: a Local product its creator described in an asset-manifest.json that checked out
            # what its asset-manifest.json says (asset_manifest.py): a Local product's, as it was added; a download's,
            # its creator's or the one Hoard writes beside it
            "manifest": described.get((str(base), e["folder"])) if e["store"] == "Local"
                        else here["manifest"],
            "group": mine.get("group") if isinstance(mine.get("group"), str) else "",   # (one of Local's folders: #479)
            "tag_key": key_of(e["store"], e["name"], identities.get((str(base), e["folder"]))),
            "tags": [],
            "suggested": e.get("suggested_tags", []),
            "types": sorted({Path(f).suffix.lower().lstrip(".") for f in e.get("files", []) if Path(f).suffix}),
            "files": [dict(f) for f in files],   # (this index's own: what's kept in looks is never changed through it)
            "size": here["size"],
            "missing": missing,
            "folder_gone": here["folder_gone"],
            "away": not_here,   # its drive isn't connected now (it's shown as it was, and looked at again later)
            "added": e.get("added"),
            "modified": here["modified"],
            "thumb": f"{place}/{here['thumb']}" if here["thumb"] else None,
            "thumb_v": here["thumb_v"],
            "also_in": [],
            "previous": [dict(v) for v in here["previous"]],
        })

    looks.clear()
    looks.update(seen)

    # The same product bought on both stores: flag it, never merge it.
    by_name: dict[str, list] = {}
    for a in assets:
        by_name.setdefault(_norm(a["name"]), []).append(a)
    for group in by_name.values():
        if len({a["store"] for a in group}) < 2:
            continue
        for a in group:
            a["also_in"] = [{"id": b["id"], "store": b["store"]} for b in group
                            if b["store"] != a["store"] and _same_creator(a["creator"], b["creator"])]
    # ...and by its creator's own asset_id, whatever each store calls it: the same asset, said by its creator (never
    # by the manifests Hoard writes, which name it by each store's own id)
    by_id: dict[str, list] = {}
    for a in assets:
        m = a.get("manifest") or {}
        if m.get("asset_id") and not m.get("generator"):
            by_id.setdefault(m["asset_id"], []).append(a)
    for group in by_id.values():
        for a in group:
            known = {o["id"] for o in a["also_in"]}
            a["also_in"] += [{"id": b["id"], "store": b["store"]} for b in group
                             if b["id"] != a["id"] and b["store"] != a["store"] and b["id"] not in known]
    _what_it_needs(assets)

    return {"root": str(root), "assets": assets, "gone": gone, "status": library_status(root)}


def with_tags(index: dict) -> dict:
    """The index with your current tags on every asset, read fresh so a change shows straight away."""
    data = TagStore().load()
    by_id = {a["id"]: a for a in index["assets"]}
    assets = []
    matcher = TagMatcher(data["tags"])
    for a in index["assets"]:
        mine = TagStore.tags_for(data, a["tag_key"], a["name"], matcher)
        assets.append({**a, "tags": mine,
                       "suggested": [t for t in a["suggested"]
                                     if t not in mine and t not in data["tags"] and t not in data["hidden"]],
                       "copy_keys": [by_id[o["id"]]["tag_key"] for o in a["also_in"] if o["id"] in by_id]})
    return {**index, "assets": assets, "tagset": tag_overview(data, assets)}


def reveal(p: Path) -> str:
    """Show a folder, or a file within its folder, in Explorer, Finder or the file manager."""
    if sys.platform == "win32":
        if p.is_dir():
            os.startfile(str(p))  # noqa: S606 - opens a folder inside the download root
        else:
            subprocess.Popen(f'explorer /select,"{p}"')
        return "Explorer"
    if sys.platform == "darwin":
        subprocess.Popen(["open", "-R", str(p)] if p.is_file() else ["open", str(p)])
        return "Finder"
    try:
        subprocess.Popen(["xdg-open", str(p if p.is_dir() else p.parent)])
    except FileNotFoundError:   # (no desktop, or one with nothing that opens folders)
        raise OSError(f"Hoard found nothing on this computer to open folders with. It's here: {p}") from None
    return "your file manager"


def print_status(root: Path, count: int, config_path: Path | None) -> None:
    """Print which folder is being browsed and what's in it, with hints when nothing is found."""
    st = library_status(root)
    print(f"Library folder: {root}" + ("" if st["root_exists"] else "   <- this folder doesn't exist"))
    for store, info in st["stores"].items():
        state = (f"{info['assets']} assets" if info["assets"] >= 0 else "manifest unreadable") if info["found"] \
            else "no downloads here"
        print(f"  {store:<8} {state}")
    if count == 0:
        where = f"`root` in {config_path}" if config_path and Path(config_path).exists() \
            else f"no config.json was found{f' at {config_path}' if config_path else ''}, so the default folder is used"
        print(f"\nNo downloaded assets found. Check the library folder above ({where}).")
        for other in st["elsewhere"]:
            print(f"  Downloads exist in: {other}  - set \"root\" to this folder in config.json")
