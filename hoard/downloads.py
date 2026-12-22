"""The downloads view: what's on disk, with files, sizes, images and matches across stores."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

from . import previous, reach
from .paths import HERE
from .safety import DataFileError, read_json_file, safe_join, store_link
from .sets import product_link, public_page
from .tags import TagMatcher, TagStore, tag_key, tag_overview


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


def _thumbnail(folder: Path, files: list[str]) -> str | None:
    """_thumbnail.* saved by the downloader (a PNG, JPEG or GIF one first, which Hoard for Unity shows too: a WebP or
    AVIF one can have a copy beside it, issue #407), else a preview-looking image, else any image."""
    try:
        for p in sorted(folder.glob("_thumbnail.*"), key=lambda p: (p.suffix.lower() in (".webp", ".avif"), p.name)):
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
    for x in (checked or {}).get("problems") or []:
        if x.get("kind") == "changed" and x.get("name"):
            k = tag_key(x["store"], x["name"], x.get("store_id"))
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


def build_index(root: Path, catalog: list[dict], libraries: list[Path] | None = None, progress=None) -> dict:
    """The data behind the page: every downloaded asset with its files, sizes, image and matches. libraries: every
    library folder, the downloads folder (root) first (hoard/libraries.py); an asset in another one is named by its
    number there ("@1/Booth/...") wherever the page names a place, and one in a folder that isn't among them isn't
    shown. progress: called with how many records are read (issue #200)."""
    from .library import store_for_url   # (here: library reads this module)
    libraries = libraries or [root]
    identities = {}
    from . import storage
    if storage.enabled():
        from .downloader import read_manifests
        for base in libraries:
            for record in read_manifests(base):
                identities[(str(base), record["store"] + "/" + record["folder"])] = record.get("library_id") or record.get("key")
    from .downloader import STORE_DIRS, local_manifests   # (Local products whose creator described them: Hoard ready)
    from .asset_manifest import summary_of
    described = {(str(base), f"{STORE_DIRS['local']}/{folder}"): note   # (by the catalog's folder: Local/<creator>/...)
                 for base in libraries for folder, note in local_manifests(base).items()}
    assets, gone = [], 0
    local_recs = _local_records(root)   # (what only Local's records keep, by folder: its folder in Local, #479; #388's mark)
    # a Local item listed where it is, on a drive or share that doesn't answer now, isn't read at all (hoard/reach.py)
    away = reach.away(e["location"] for e in catalog if e.get("location"))
    for i, e in enumerate(catalog):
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
        files, total, missing, newest = [], 0, 0, 0.0
        try:   # (resolved once, not again for each file: issue #476; safe_join does it itself if this can't)
            inside = folder.resolve() if e.get("files") and not not_here else None
        except (OSError, ValueError):
            inside = None
        if not_here:   # each of its files as it was recorded, none of them looked at
            files = [{"path": rel, "size": None, "missing": True} for rel in e.get("files", [])]
        for rel in [] if not_here else e.get("files", []):
            try:
                target = safe_join(folder, rel, inside)
                if target is None:
                    continue
                st = target.stat()
                total += st.st_size
                newest = max(newest, st.st_mtime)
                files.append({"path": rel, "size": st.st_size})
            except OSError:
                missing += 1
                files.append({"path": rel, "size": None, "missing": True})
        folder_gone = bool(linked and files and missing == len(files) and not not_here and not folder.is_dir())
        if files and missing == len(files) and not folder_gone and not not_here:
            # every file was deleted from disk: it isn't a download any more, so it isn't shown, and the library
            # offers it again (issue #24). Its record is kept, so downloading it again works as before. A Local
            # product listed where it is whose folder has gone is shown, saying so (issue #334): moved, it can be
            # listed again where it is now; there's nothing to download again.
            gone += 1
            continue
        # Pictures are only served from the downloads folder: an item listed where it is has a copy of one there
        # (Local/_linked/..., see local.keep_picture), never one from its own folder
        own = safe_join(base, e["folder"]) if linked else None
        thumb = (_thumbnail(own, []) if own is not None else None) if linked else _thumbnail(folder, e.get("files", []))
        thumb_v = None
        if thumb and thumb.startswith("_thumbnail.") and e["store"] == "Local":   # a picture you can choose (local.py):
            try:                                                              # a new one is a new address
                thumb_v = (own if linked else folder).joinpath(thumb).stat().st_mtime_ns // 1000000
            except OSError:
                pass
        source = store_for_url(e.get("page")) if e["store"] == "Local" else None
        mine = local_recs.get(e["folder"], {}) if e["store"] == "Local" and not lib else {}
        assets.append({
            "id": i,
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
                        else (summary_of(folder, e.get("files")) if folder is not None and not not_here else None),
            "group": mine.get("group") if isinstance(mine.get("group"), str) else "",   # (one of Local's folders: #479)
            "tag_key": tag_key(e["store"], e["name"], identities.get((str(base), e["folder"]))),
            "tags": [],
            "suggested": e.get("suggested_tags", []),
            "types": sorted({Path(f).suffix.lower().lstrip(".") for f in e.get("files", []) if Path(f).suffix}),
            "files": files,
            "size": total,
            "missing": missing,
            "folder_gone": folder_gone,
            "away": not_here,   # its drive isn't connected now (it's shown as it was, and looked at again later)
            "added": e.get("added"),
            "modified": newest or None,
            "thumb": f"{place}/{thumb}" if thumb else None,
            "thumb_v": thumb_v,
            "also_in": [],
            "previous": [] if linked else previous.listed(folder, e.get("files", [])),   # what updates replaced (hoard/previous.py)
        })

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
    subprocess.Popen(["xdg-open", str(p if p.is_dir() else p.parent)])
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
