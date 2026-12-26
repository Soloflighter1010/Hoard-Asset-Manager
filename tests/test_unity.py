"""The Unity package's plain-C# core, checked against material made by Hoard's own Python code: catalogs sealed by
the real seal(), canonical JSON from Python's json.dumps, and a .unitypackage built the way Unity builds them.

Needs a C# compiler and runtime (Mono's mcs and mono); skipped without them. GitHub Actions installs them.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import unittest.mock
from tests.isolation import IsolatedTestCase
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hoard import safety, sets  # noqa: E402

PACKAGE = REPO / "Packages" / "soloflighter.hoard"
CORE = PACKAGE / "Editor" / "Core"
HAVE_CSHARP = bool(shutil.which("mcs") and shutil.which("mono"))


def asset(name, folder, url, files, **extra):
    return {"store": "Booth", "name": name, "creator": "Kitsu Studio", "folder": folder, "url": url, "variants": None,
            "added": "2026-09-25T00:00:00+00:00", "files": files, "tags": ["rusk"], "suggested_tags": [], **extra}


def build_material(d: Path) -> None:
    """Everything CoreTests.cs checks against, made by Hoard's own code."""
    key = safety.integrity_key()
    # Both readers consume the versioned schema's examples. Each gets a sealed
    # catalog, so path and note checks run under the same trust as real exports.
    examples = json.loads((REPO / "docs/schemas/examples.json").read_text("utf-8"))
    expected_examples = []
    for n, example in enumerate(examples):
        folder = d / "schema-examples" / str(n)
        folder.mkdir(parents=True)
        doc = safety.seal({"format": "hoard-catalog", "version": 4,
                           "generated_at": "2026-11-08T00:00:00Z", "assets": [example["entry"]]})
        (folder / "catalog.json").write_text(json.dumps(doc), "utf-8")
        expected_examples.append({"folder": str(n), "name": example["name"], "valid": example["valid"]})
    (d / "schema-examples.json").write_text(json.dumps(expected_examples), "utf-8")
    (d / "integrity.key").write_text(key.hex(), "ascii")
    (d / "key_id.txt").write_text(safety._key_id(key))

    cases = [
        {"b": 1, "a": [True, False, None], "c": {"z": "last", "y": "first"}},
        {"日本": "ラスク", "emoji \U0001F98A": "fox", "\uffff": "bmp end", "\U00010000": "past bmp", "é": "e"},
        {"escapes": "quote \" backslash \\ slash / nl \n cr \r tab \t bs \b ff \f nul \u0000 esc \u001b del \u007f"},
        {"nested": {"deep": [{"k": [1, 2, {"x": -3}]}]}, "big": 12345678901234, "neg": -7},
        json.loads('{"dup": 1, "dup": 2, "other": "x"}'),
        {"line sep": "\u2028 and \u2029", "rtl": "a\u202eb", "zero width": "a\u200bb"},
    ]
    (d / "canonical_cases.json").write_text(json.dumps(cases, ensure_ascii=False, indent=1), "utf-8")
    (d / "canonical_sha256.txt").write_text("\n".join(hashlib.sha256(safety._canonical(c)).hexdigest() for c in cases))

    doc = {"format": "hoard-catalog", "version": 3, "assets": [{"name": "Kitsu ラスク \U0001F98A", "n": 3}]}
    (d / "seal_sealed.json").write_text(json.dumps(safety.seal(doc), ensure_ascii=False, indent=1), "utf-8")
    edited = safety.seal(doc)
    edited["assets"][0]["n"] = 4
    (d / "seal_edited.json").write_text(json.dumps(edited, ensure_ascii=False, indent=1), "utf-8")
    (d / "seal_unsealed.json").write_text(json.dumps(doc, ensure_ascii=False), "utf-8")

    # a downloads folder: good entries, entries breaking each promise, and a planted link
    root = d / "root"
    rusk = root / "Booth" / "Kitsu Studio" / "Rusk Avatar Base"
    rusk.mkdir(parents=True)
    (rusk / "Rusk.unitypackage").write_bytes(b"x")
    (rusk / "_thumbnail.png").write_bytes(b"\x89PNG")
    (root / "Booth" / "Kitsu Studio" / "Odd Link").mkdir()
    outside = d / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("secret")
    (root / "Booth" / "Kitsu Studio" / "Linked Away").symlink_to(outside, target_is_directory=True)
    (root / "Itch" / "Kitsu Studio" / "Paw Suit").mkdir(parents=True)
    (root / "Itch" / "Kitsu Studio" / "Paw Suit" / "PawSuit.unitypackage").write_bytes(b"x")
    good = [asset("Rusk Avatar Base", "Booth/Kitsu Studio/Rusk Avatar Base", "https://booth.pm/ja/items/1", ["Rusk.unitypackage"],
                  page="https://booth.pm/ja/items/1"),
            asset("Odd Link", "Booth/Kitsu Studio/Odd Link", "https://booth.pm.evil.example/x", []),
            asset("Linked Away", "Booth/Kitsu Studio/Linked Away", None, ["secret.txt"],
                  code={"scripts": 1, "plugins": 0, "editor": 2, "tools": [], "folders": []}),   # (more in the editor than there are: left out)
            asset("Paw Suit", "Itch/Kitsu Studio/Paw Suit", "https://kitsu.itch.io/paw-suit", ["PawSuit.unitypackage"], store="Itch",
                  code={"scripts": 3, "plugins": 1, "editor": 2, "tools": ["lilToon"], "folders": ["Assets/Kitsu/Scripts", "Assets/Kitsu/Editor"]},
                  page="https://kitsu.itch.io/paw-suit/download/SECRETKEY",   # a page of the buyer's own: never read as its page
                  needs=[   # what it needs (Hoard 4.0, hoard/needs.py): two kept, one link dropped, two broken ones left out
                      {"kind": "tool", "name": "Poiyomi Toon", "url": "https://www.poiyomi.com/", "versions": ["8.1"], "guids": ["a" * 32]},
                      {"kind": "tool", "name": "lilToon", "url": "https://lilxyzw.github.io.evil.example/", "versions": [], "guids": ["b" * 32]},
                      {"kind": "product", "name": "Rusk Avatar Base", "creator": "Kitsu Studio", "store": "Booth",
                       "folder": "Booth/Kitsu Studio/Rusk Avatar Base", "guids": ["c" * 32, "d" * 32]},
                      {"kind": "tool", "name": "Bad", "url": "https://www.poiyomi.com/", "versions": [], "guids": ["NOT A GUID"]},
                      {"kind": "product", "name": "Escaping", "creator": "x", "store": "Booth", "folder": "../x", "guids": ["e" * 32]}]),
            # your own, listed where it is (issue #80): a folder outside the downloads, named by the sealed catalog
            asset("My Textures", "Local/_linked/local-1", None, ["Mine.unitypackage", "sub/skin.png"], store="Local",
                  location=os.path.normpath(str(d / "mine")), note="A commission", your_note="For Rusk\n\nHue shifted to blue")]
    # a product in another library folder, on another drive (version 4)
    drive = d / "drive"
    (drive / "Booth" / "Kitsu Studio" / "Anko").mkdir(parents=True)
    (drive / "Booth" / "Kitsu Studio" / "Anko" / "Anko.unitypackage").write_bytes(b"x")
    good.append(asset("Anko", "Booth/Kitsu Studio/Anko", None, ["Anko.unitypackage"], library=os.path.normpath(str(drive))))
    mine = d / "mine"
    (mine / "sub").mkdir(parents=True)
    (mine / "Mine.unitypackage").write_bytes(b"x")
    (mine / "sub" / "skin.png").write_bytes(b"\x89PNG")
    bad = [asset("Escaping", "../outside", None, []), asset("Absolute", "/etc", None, []),
           asset("Hidden \u202e name", "Booth/x", None, []), {**asset("Wrong Store", "Booth/y", None, []), "store": "Steam"},
           asset("", "Booth/z", None, []), "not an object",
           asset("Relative Place", "Local/_linked/local-2", None, [], store="Local", location="mine"),
           asset("Placed Store Item", "Booth/w", None, [], location=os.path.normpath(str(d / "mine"))),
           asset("Relative Library", "Booth/v", None, [], library="drive"),
           asset("Library And Place", "Local/_linked/local-3", None, [], store="Local", library=os.path.normpath(str(drive)),
                 location=os.path.normpath(str(d / "mine")))]
    catalog = {"format": "hoard-catalog", "version": 4, "generated_at": "2026-09-25T00:00:00+00:00", "assets": good + bad,
               "sets": [   # your sets (Hoard 4.0): only products the catalog has, by their folders
                   {"name": "Kitsu, winter", "items": ["Itch/Kitsu Studio/Paw Suit", "Booth/Kitsu Studio/Rusk Avatar Base",
                                                       "Booth/Gone", "../outside", "Booth/Kitsu Studio/Rusk Avatar Base"]},
                   {"name": "Nothing here", "items": ["Booth/Gone"]}, {"name": "\u202ebad", "items": ["Booth/Kitsu Studio/Anko"]}]}
    (root / "catalog.json").write_text(json.dumps(safety.seal(catalog), ensure_ascii=False, indent=1), "utf-8")
    (d / "good_names.txt").write_text("|".join(a["name"] for a in good))

    # a product's public page, as Hoard decides it (sets.product_link), for HoardCatalog.PublicPage to agree with
    pages = [("Jinxxy", "https://jinxxy.com/my/inventory/3988217771405083873"), ("Jinxxy", "https://jinxxy.com/foxipso/StayPutVR"),
             ("Jinxxy", "https://jinxxy.com/foxipso"), ("Jinxxy", "https://jinxxy.com/foxipso/products"), ("Jinxxy", "https://jinxxy.com/my"),
             ("Jinxxy", "https://www.jinxxy.com/a/b?x=1#y"), ("Jinxxy", "https://jinxxy.com/a/b/c"), ("Jinxxy", "https://cdn.jinxxy.com/a"),
             ("Jinxxy", "https://jinxxy.com/MY/inventory"), ("Gumroad", "https://app.gumroad.com/d/0123456789abcdef"),
             ("Gumroad", "https://gumroad.com/d/0123"), ("Gumroad", "https://kitsu.gumroad.com/l/ears?layout=profile"),
             ("Gumroad", "https://gumroad.com/l/ears"), ("Gumroad", "https://kitsu.gumroad.com"), ("Gumroad", "https://app.gumroad.com/l/x"),
             ("Gumroad", "https://kitsu.gumroad.com/library"), ("Booth", "https://booth.pm/ja/items/1234"), ("Booth", "https://booth.pm/items/1"),
             ("Booth", "https://kitsu.booth.pm/"), ("Booth", "https://kitsu.booth.pm/items/5"), ("Booth", "https://accounts.booth.pm/library"),
             ("Booth", "https://booth.pm/ja/items/1/download"), ("Booth", "https://booth.pm/zh-cn/items/12"), ("Payhip", "https://payhip.com/b/AbC12"),
             ("Payhip", "https://payhip.com/order/x"), ("Itch", "https://kitsu.itch.io/paw-suit"), ("Itch", "https://kitsu.itch.io/paw-suit/download/KEY"),
             ("Itch", "https://kitsu.itch.io"), ("Itch", "https://itch.io/my-purchases"), ("Itch", "https://www.itch.io/x"),
             ("Booth", "http://booth.pm/items/1"), ("Booth", "https://u:p@booth.pm/items/1"), ("Booth", "https://booth.pm:8443/items/1"),
             ("Booth", "https://booth.pm.evil.example/items/1"), ("Local", "https://booth.pm/items/1"), ("Booth", "")]
    (d / "public_pages.json").write_text(json.dumps([[s, u, sets.product_link(s.lower(), u)] for s, u in pages]))

    # a second key: a catalog sealed with it, and one edited after sealing
    other = bytes(range(32))
    (d / "other.key").write_text(other.hex(), "ascii")
    saved = safety._integrity_key
    safety._integrity_key = other
    try:
        by_other = safety.seal({"format": "hoard-catalog", "version": 3, "assets": [{"name": "Sealed elsewhere"}]})
    finally:
        safety._integrity_key = saved
    (d / "seal_other_key.json").write_text(json.dumps(by_other, ensure_ascii=False, indent=1), "utf-8")
    by_other["assets"][0]["name"] = "Edited afterwards"
    (d / "seal_other_key_edited.json").write_text(json.dumps(by_other, ensure_ascii=False, indent=1), "utf-8")
    # Microsoft Store Python's private copy of Hoard's folder, as Windows keeps it
    store_py = d / "localappdata" / "Packages" / "PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0" / "LocalCache" / "Local" / "Hoard"
    store_py.mkdir(parents=True)
    (store_py / "integrity.key").write_text(other.hex(), "ascii")
    (d / "localappdata" / "Hoard").mkdir()
    (d / "localappdata" / "Hoard" / "integrity.key").write_text(key.hex(), "ascii")

    # a big library on disk: 3,000 products across 60 creators, each with a package and a picture
    big_root, big = d / "root_big", []
    for n in range(3000):
        creator, name = f"Creator {n % 60:02d}", f"Product {n:04d}"
        folder = big_root / "Booth" / creator / name
        folder.mkdir(parents=True)
        (folder / "pack.unitypackage").write_bytes(b"x")
        (folder / "_thumbnail.png").write_bytes(b"\x89PNG")
        big.append(asset(name, f"Booth/{creator}/{name}", None, ["pack.unitypackage"]))
    (big_root / "catalog.json").write_text(json.dumps(safety.seal({"format": "hoard-catalog", "version": 3,
                                            "generated_at": "2026-09-25T00:00:00+00:00", "assets": big})), "utf-8")
    (d / "big_count.txt").write_text(str(len(big)))
    (d / "left_out.txt").write_text(str(len(bad)))
    edited_root = d / "root_edited"
    edited_root.mkdir()
    sealed = safety.seal(catalog)
    sealed["assets"][0]["name"] = "Rusk Avatar Base (edited)"
    (edited_root / "catalog.json").write_text(json.dumps(sealed, ensure_ascii=False, indent=1), "utf-8")

    # a Unity package, as Unity builds them: a folder per asset with asset, asset.meta and pathname
    expected = {"0123456789abcdef0123456789abcdef": "Assets/Kitsu/Rusk/Rusk.prefab",
                "fedcba9876543210fedcba9876543210": "Assets/Kitsu/Rusk/Textures/ラスク_body.png",
                "00000000000000000000000000000001": "Assets/" + "Very Long Folder Name/" * 8 + "deep.mat"}
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.GNU_FORMAT) as tar:
        for guid, path in expected.items():
            for name, data in (("asset", b"\0" * 1500), ("asset.meta", b"fileFormatVersion: 2\n"),
                               ("pathname", (path + "\n00\n").encode())):
                # Unity writes "./<guid>/..." or "<guid>/...": both forms are here
                info = tarfile.TarInfo(f"./{guid}/{name}" if guid.startswith("0123") else f"{guid}/{name}")
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        folder_guid = "abcdefabcdefabcdefabcdefabcdef01"   # a folder: its pathname and meta, no asset (U5)
        for name, data in (("asset.meta", b"fileFormatVersion: 2\nfolderAsset: yes\n"), ("pathname", b"Assets/Kitsu\n00\n")):
            info = tarfile.TarInfo(f"{folder_guid}/{name}")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        long_info = tarfile.TarInfo("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa/" + "n" * 120)   # a long name, stored as a GNU 'L' entry
        long_info.size = 3
        tar.addfile(long_info, io.BytesIO(b"abc"))
    (d / "test.unitypackage").write_bytes(gzip.compress(raw.getvalue()))
    (d / "package_files_expected.txt").write_text("\n".join(sorted(f"{g} {p}" for g, p in expected.items())), "utf-8")
    expected[folder_guid] = "Assets/Kitsu"
    (d / "package_expected.txt").write_text("\n".join(sorted(f"{g} {p}" for g, p in expected.items())), "utf-8")
    (d / "not_a_package.unitypackage").write_bytes(gzip.compress(b"hello, this is not a tar file" * 3))
    build_zips(d, (d / "test.unitypackage").read_bytes())
    build_bundled(d)
    # what Hoard calls the picture of a project's scene (issue #775), however its path is written
    import ntpath
    import posixpath
    from hoard.vpm import listing
    ids = []
    for windows, path in ((True, "C:\\Users\\Mia\\Projects\\My Avatar"), (True, "c:/users/mia/projects/my avatar/"), (True, "D:\\VRChat\\ラスク Édition"),
                          (False, "/home/mia/Projects/My Avatar"), (False, "/home/mia/projects/my avatar"), (False, "/Users/mia/ラスク/")):
        with unittest.mock.patch.object(listing.os, "path", ntpath if windows else posixpath):
            ids.append({"windows": windows, "path": path, "id": listing.scene_id(path)})
    assert len({i["id"] for i in ids}) == 5   # (the first two are one project)
    (d / "scene_ids.json").write_text(json.dumps(ids), "utf-8")
    # what a check for updates found, written by the app's own code, for Hoard for Unity's "Update in Hoard" mark
    from hoard.asset_updates import AssetUpdates
    AssetUpdates(d / "asset-updates.json").record_check(["booth", "itch"], None, [
        {"key": "booth:rusk", "store": "booth", "name": "Rusk Avatar ラスク", "creator": "Kitsu Studio", "file": "rusk_v2.zip", "kind": "new"},
        {"key": "booth:rusk", "store": "booth", "name": "Rusk Avatar ラスク", "creator": "Kitsu Studio", "file": "rusk.unitypackage", "kind": "changed"},
        {"key": "itch:tailglow", "store": "itch", "name": "Tail Glow", "creator": "Mia", "file": "glow.zip", "kind": "new"}])
    # hostile packages (S-03, 2.3.1 review): headers claiming far more than follows them
    (d / "huge_name.unitypackage").write_bytes(gzip.compress(tar_header("././@LongLink", 8 ** 11 - 1, b"L") + b"x" * 100))
    (d / "too_big.unitypackage").write_bytes(gzip.compress(tar_header("0123456789abcdef0123456789abcdef/asset",
                                                                       8 ** 12 - 1, b"0") + b"x" * 100))


# Issue #414: a product's package carrying its own copies of lilToon and Poiyomi, for Hoard for Unity to leave out when
# the project has them already. Its GUIDs, and the folder each tool's files are in.
BUNDLED = {
    "product": {"11111111111111111111111111111111": "Assets/Kitsu/Rusk",
                "11111111111111111111111111111112": "Assets/Kitsu/Rusk/Rusk.prefab",
                "11111111111111111111111111111113": "Assets/Kitsu/Rusk/" + "Long Material Name " * 6 + ".mat",
                "11111111111111111111111111111114": "Assets/Kitsu/Rusk/package.json",      # the product's own manifest
                "11111111111111111111111111111115": "Assets/package.json",                 # names lilToon, but isn't a folder
                "11111111111111111111111111111116": "Assets/Kitsu/Rusk/Shaders/lilToonish/package.json"},  # no version
    "liltoon": {"22222222222222222222222222222221": "Assets/lilToon",
                "22222222222222222222222222222222": "Assets/lilToon/package.json",
                "22222222222222222222222222222223": "Assets/lilToon/Shader/lts.shader",
                "22222222222222222222222222222224": "Assets/lilToon/Editor/" + "lilInspector Partial " * 6 + ".cs"},
    "poiyomi": {"33333333333333333333333333333331": "Assets/_PoiyomiShaders",
                "33333333333333333333333333333332": "Assets/_PoiyomiShaders/package.json",
                "33333333333333333333333333333333": "Assets/_PoiyomiShaders/Shaders/Poiyomi Toon.shader"},
}


def build_bundled(d: Path) -> None:
    """bundled.unitypackage: a product with lilToon 1.7.3 and Poiyomi 9.2.0 in it, each with a package.json, as creators
    ship them. Unity writes an asset's file before its pathname; the other way round is here too (Poiyomi's). Long
    names are GNU long-name entries for some, pax headers for others, as tools other than Unity write them."""
    manifests = {
        "11111111111111111111111111111114": {"name": "com.kitsu.rusk", "version": "1.0.0"},
        "11111111111111111111111111111115": {"name": "jp.lilxyzw.liltoon", "version": "1.7.3"},
        "11111111111111111111111111111116": {"name": "jp.lilxyzw.liltoon"},
        "22222222222222222222222222222222": {"name": "jp.lilxyzw.liltoon", "version": "1.7.3", "displayName": "lilToon"},
        "33333333333333333333333333333332": {"name": "com.poiyomi.toon", "version": "9.2.0"},
    }
    raw = io.BytesIO()

    def add(name: str, data: bytes | None, fmt: int) -> None:
        info = tarfile.TarInfo(name)
        if data is None:
            info.type = tarfile.DIRTYPE
        else:
            info.size = len(data)
        info.mtime = 1700000000
        raw.write(info.tobuf(fmt, "utf-8", "surrogateescape"))
        if data:
            raw.write(data + b"\0" * ((512 - len(data) % 512) % 512))

    for group, assets in BUNDLED.items():
        for n, (guid, path) in enumerate(assets.items()):
            fmt = tarfile.PAX_FORMAT if (n + len(group)) % 2 else tarfile.GNU_FORMAT
            folder = path.rsplit("/", 1)[-1] in ("Rusk", "lilToon", "_PoiyomiShaders")
            data = json.dumps(manifests[guid]).encode() if guid in manifests else (f"{group} {path}\n".encode() * 40)
            name = guid + "/" + ("x" * 120 if guid.endswith("4") else "")   # a long name for some: an 'L' or pax entry
            add(guid + "/", None, fmt)
            entries = [("asset.meta", b"fileFormatVersion: 2\nguid: " + guid.encode() + b"\n"), ("pathname", (path + "\n00\n").encode())]
            if not folder:
                entries.insert(0, ("asset", data))
            if group == "poiyomi":
                entries.reverse()   # its pathname first
            for entry, body in entries:
                add(f"{guid}/{entry}", body, fmt)
            if name != guid + "/":
                add(name, b"preview", fmt)
    add(".icon.png", b"\x89PNG", tarfile.GNU_FORMAT)   # not in an asset's folder: always kept
    raw.write(b"\0" * 1024)
    (d / "bundled.unitypackage").write_bytes(gzip.compress(raw.getvalue()))
    big = {"name": "jp.lilxyzw.liltoon", "version": "9.9.9", "pad": "x" * (70 * 1024)}   # no tool's manifest is this big
    raw = io.BytesIO()
    for entry, body in (("asset", json.dumps(big).encode()), ("pathname", b"Assets/Big/package.json\n00\n")):
        info = tarfile.TarInfo("44444444444444444444444444444441/" + entry)
        info.size = len(body)
        raw.write(info.tobuf(tarfile.GNU_FORMAT, "utf-8", "surrogateescape") + body + b"\0" * ((512 - len(body) % 512) % 512))
    raw.write(b"\0" * 1024)
    (d / "big_manifest.unitypackage").write_bytes(gzip.compress(raw.getvalue()))
    # a GNU long link name ('K') before an entry of an asset that's left out: it goes with that entry, and never falls on
    # the next one (the product's material, which would become a link)
    raw = io.BytesIO()
    for name, body, link in (("77777777777777777777777777777771/asset", b"tool", None),
                             ("77777777777777777777777777777771/pathname", b"Assets/lilToon/x.shader\n00\n", None),
                             ("77777777777777777777777777777771/preview.png", None, "t" * 120),
                             ("77777777777777777777777777777772/asset", b"product", None),
                             ("77777777777777777777777777777772/pathname", b"Assets/Kitsu/a.mat\n00\n", None)):
        info = tarfile.TarInfo(name)
        if link:
            info.type, info.linkname = tarfile.SYMTYPE, link
        else:
            info.size = len(body)
        raw.write(info.tobuf(tarfile.GNU_FORMAT, "utf-8", "surrogateescape"))
        if body:
            raw.write(body + b"\0" * ((512 - len(body) % 512) % 512))
    raw.write(b"\0" * 1024)
    assert b"././@LongLink" in raw.getvalue()   # (the 'K' header is there)
    (d / "linked.unitypackage").write_bytes(gzip.compress(raw.getvalue()))


def tar_entries(path: Path) -> dict:
    """A package's entries: each one's name, kind, size and bytes."""
    with tarfile.open(path, "r:gz") as tar:
        return {m.name: (m.type, m.size, tar.extractfile(m).read() if m.isfile() else None) for m in tar.getmembers()}


def build_zips(d: Path, package: bytes) -> None:
    """test.unitypackage zipped, as products come: deflated and stored, ZIP64, with a comment, with Shift-JIS names
    and no flag saying so, locked with a password, and damaged."""
    import zipfile
    name = "衣装/ラスク.unitypackage"
    with zipfile.ZipFile(d / "deflated.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("衣装/README.txt", "hi")
        zf.writestr(name, package)
    with zipfile.ZipFile(d / "stored.zip", "w", zipfile.ZIP_STORED) as zf:
        zf.writestr("Rusk.unitypackage", package)
    with zipfile.ZipFile(d / "zip64.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        with zf.open("Rusk.unitypackage", "w", force_zip64=True) as f:
            f.write(package)
    with zipfile.ZipFile(d / "comment.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        zf.comment = b"made by a store " * 100
        zf.writestr("Rusk.unitypackage", package)
    raw = name.encode("cp932")   # (Python writes a name it can't put in ASCII as UTF-8, flagged: swapped in after)
    stand_in = ("x" * (len(raw) - len(".unitypackage")) + ".unitypackage").encode()
    with zipfile.ZipFile(d / "sjis.zip", "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(stand_in.decode(), package)
    (d / "sjis.zip").write_bytes((d / "sjis.zip").read_bytes().replace(stand_in, raw))
    locked = bytearray((d / "stored.zip").read_bytes())   # the "encrypted" flag set, as a password-locked zip has it
    for sig, at in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        i = locked.index(sig)
        locked[i + at] |= 1
    (d / "locked.zip").write_bytes(bytes(locked))
    damaged = bytearray((d / "stored.zip").read_bytes())
    damaged[30 + len("Rusk.unitypackage") + 40] ^= 0xFF   # a byte of the package itself: its CRC no longer matches
    (d / "damaged.zip").write_bytes(bytes(damaged))


def tar_header(name: str, size: int, kind: bytes) -> bytes:
    """A GNU tar header claiming whatever size it's given, whatever follows it, the way a hostile package could."""
    h = bytearray(512)
    h[0:len(name)] = name.encode()
    h[100:108], h[108:116], h[116:124], h[136:148] = b"0000644\0", b"0000000\0", b"0000000\0", b"00000000000\0"
    h[124:136] = (f"{size:011o}\0" if size < 8 ** 11 else f"{size:012o}").encode()
    h[156:157], h[257:265] = kind, b"ustar  \0"
    h[148:156] = b" " * 8
    h[148:156] = f"{sum(h):06o}\0 ".encode()
    return bytes(h)


@unittest.skipUnless(HAVE_CSHARP, "needs a C# compiler and runtime (mono-mcs, mono-runtime)")
class UnityCore(IsolatedTestCase):

    def test_core_against_hoards_own_material(self):
        d = Path(tempfile.mkdtemp(prefix="hoard-unity-"))
        build_material(d)
        shutil.copytree(REPO / "tests" / "unity" / "gifs", d / "gifs")   # GIFs and what Chromium shows for them
        # the release's .unitypackage, built by the release script, for the reader to read back
        built = subprocess.run([sys.executable, str(REPO / "scripts" / "build_vpm.py")], capture_output=True, text=True, timeout=120)
        self.assertEqual(built.returncode, 0, built.stdout + built.stderr)
        version = json.loads((PACKAGE / "package.json").read_text("utf-8"))["version"]
        shutil.copy(REPO / "dist" / "vpm" / f"soloflighter.hoard-{version}.unitypackage", d / "release.unitypackage")
        import re
        expected = []
        for meta in PACKAGE.rglob("*.meta"):
            guid = re.search(r"^guid: ([0-9a-f]{32})\r?$", meta.read_text("utf-8"), re.M).group(1)
            rel = meta.relative_to(PACKAGE).as_posix()[:-5]
            expected.append(f"{guid} Packages/soloflighter.hoard/{rel}")
        (d / "release_expected.txt").write_text("\n".join(sorted(expected)), "utf-8")
        exe = d / "CoreTests.exe"
        build = subprocess.run(["mcs", "-langversion:7.2", "-out:" + str(exe), "-r:System.dll", "-r:System.Core.dll",
                                *map(str, sorted(CORE.glob("*.cs"))), str(REPO / "tests" / "unity" / "CoreTests.cs")],
                               capture_output=True, text=True, timeout=180)
        self.assertEqual(build.returncode, 0, build.stdout + build.stderr)
        run = subprocess.run(["mono", str(exe), str(d)], capture_output=True, text=True, timeout=120)
        failed = [line for line in run.stdout.splitlines() if line.startswith("FAIL")]
        self.assertEqual(failed, [], run.stdout[-3000:])
        self.assertIn("ALL PASSED", run.stdout, run.stdout + run.stderr)
        # issue #414: the copy without lilToon is a package Python's tarfile reads, with every other entry as it was
        before, after = tar_entries(d / "bundled.unitypackage"), tar_entries(d / "bundled-trimmed.unitypackage")
        lil = set(BUNDLED["liltoon"])
        self.assertEqual({n for n in after}, {n for n in before if n.lstrip("./").split("/")[0] not in lil})
        self.assertTrue(any(len(n) > 100 for n in after), "a long name kept")
        for n, entry in after.items():
            self.assertEqual(entry, before[n], n)
        with tarfile.open(d / "linked-trimmed.unitypackage", "r:gz") as tar:
            kept = tar.getmembers()
        self.assertEqual(sorted(m.name for m in kept), ["77777777777777777777777777777772/asset", "77777777777777777777777777777772/pathname"])
        self.assertTrue(all(m.isfile() and not m.linkname for m in kept), "a left-out entry's long link name fell on the next entry")
        # issue #86: Hoard reads the report the window wrote, and makes the very credits list the window makes
        from hoard import projects
        report = projects.read_project(Path((d / "project_report_path.txt").read_text("utf-8")))
        self.assertIsNotNone(report)
        self.assertEqual((report["name"], report["unity"], report["updated"]), ("My Avatar", "2022.3.22f1", "2026-10-01T12:00:00+00:00"))
        self.assertEqual([a["status"] for a in report["assets"]], ["yes", "yes", "yes", "partly", "imported"])
        for style in projects.STYLES:
            self.assertEqual(projects.credits_text(report, style), (d / f"project_credits_{style}.txt").read_text("utf-8"), style)

    def test_core_has_no_unity_references(self):
        """The core must compile without Unity, so it can be tested here; Unity-only code lives in Editor/."""
        for f in CORE.glob("*.cs"):
            text = f.read_text("utf-8")
            self.assertNotIn("using UnityEngine", text, f.name)
            self.assertNotIn("using UnityEditor", text, f.name)


class UnityPackage(IsolatedTestCase):
    """The package VCC installs: complete, with fixed GUIDs, editor-only, and built the same way every time."""
    PKG = PACKAGE

    def test_manifest(self):
        m = json.loads((self.PKG / "package.json").read_text("utf-8"))
        self.assertEqual((m["name"], m["author"]["name"], m["unity"]), ("soloflighter.hoard", "SoloFlighter", "2022.3"))
        self.assertRegex(m["version"], r"^\d+\.\d+\.\d+$")
        self.assertIn(f"## {m['version']}", (self.PKG / "CHANGELOG.md").read_text("utf-8"), "each version has changelog notes")

    def test_the_import_log_keeps_what_the_app_writes(self):
        # the Hoard app adds entries to ProjectSettings/Hoard/imports.json (hoard/vpm/imports.py, issue #155); Hoard for
        # Unity rewrites the file when it adds its own, so it reads and writes back every field the app's entries have
        from hoard.vpm import imports
        written = imports.entries([{"store": "booth", "name": "Rusk", "creator": "Kitsu", "file": "r.zip", "package": "com.r",
                                    "added": ["Packages/com.r"], "already_there": 1}], "2026-10-21T00:00:00Z")[0]
        log = (self.PKG / "Editor" / "ImportLog.cs").read_text("utf-8")
        for key in written:
            self.assertIn(f'v.Str("{key}")' if key not in ("added", "left") else f'"{key}")', log, f"{key}: read")
            self.assertIn(f'\\"{key}\\": ', log, f"{key}: written back")

    def test_editor_only(self):
        for asmdef in self.PKG.rglob("*.asmdef"):
            d = json.loads(asmdef.read_text("utf-8"))
            self.assertEqual(d["includePlatforms"], ["Editor"], f"{asmdef.name}: nothing may reach an upload")
        core = json.loads((CORE / "SoloFlighter.Hoard.Core.asmdef").read_text("utf-8"))
        self.assertTrue(core["noEngineReferences"], "the core stays testable outside Unity")

    def test_metas(self):
        sys.path.insert(0, str(REPO / "scripts"))
        import build_vpm
        seen = set()
        for p in self.PKG.rglob("*"):
            if p.suffix == ".meta":
                continue
            meta = p.with_name(p.name + ".meta").read_text("utf-8")
            guid = build_vpm.meta_guid(p)
            self.assertIn(f"guid: {guid}", meta, f"{p.name}: GUIDs come from the path, so they never change")
            self.assertNotIn(guid, seen)
            seen.add(guid)

    def test_build(self):
        import zipfile
        out = subprocess.run([sys.executable, str(REPO / "scripts" / "build_vpm.py")], capture_output=True, text=True, timeout=120)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        version = json.loads((self.PKG / "package.json").read_text("utf-8"))["version"]
        dist = REPO / "dist" / "vpm"
        z = zipfile.ZipFile(dist / f"soloflighter.hoard-{version}.zip")
        names = z.namelist()
        self.assertIn("package.json", names, "package.json at the zip's root, as VCC and package-list-action expect")
        self.assertTrue(all(n + ".meta" in names for n in names if not n.endswith(".meta")))
        self.assertEqual((dist / "package.json").read_bytes(), (self.PKG / "package.json").read_bytes())
        with tarfile.open(dist / f"soloflighter.hoard-{version}.unitypackage", "r:gz") as tar:
            paths = [tar.extractfile(m).read().decode() for m in tar.getmembers() if m.name.endswith("/pathname")]
        self.assertTrue(paths and all(p.startswith("Packages/soloflighter.hoard/") for p in paths))
        self.assertIn("Packages/soloflighter.hoard/Editor/HoardWindow.cs", paths)


class TemplateLayout(IsolatedTestCase):
    """VRChat's template-package layout: a Unity project at the root, the package in Packages/, the listing's
    details in source.json, and the two workflows (pinned) that release and list it."""

    def test_layout(self):
        self.assertIn("!soloflighter.hoard", (REPO / "Packages" / ".gitignore").read_text())
        self.assertTrue((REPO / "ProjectSettings" / "ProjectVersion.txt").read_text().startswith("m_EditorVersion: 2022.3"))
        source = json.loads((REPO / "source.json").read_text("utf-8"))
        # the website's own address: the github.io one forwards there, by way of http, and VCC won't follow a
        # redirect from https to http, so a listing added by it couldn't be added at all
        self.assertEqual(source["url"], "https://hoard.furryup.link/index.json")
        self.assertEqual(source["githubRepos"], ["Soloflighter1010/Hoard-Asset-Manager"])
        self.assertIn(source["url"], (REPO / "README.md").read_text("utf-8"))

    def test_workflows(self):
        import re
        release = (REPO / ".github" / "workflows" / "unity-release.yml").read_text()
        listing = (REPO / ".github" / "workflows" / "build-listing.yml").read_text()
        self.assertEqual(re.search(r"^name: (.+)$", release, re.M).group(1), "Build Release",
                         "build-listing waits for a workflow by this name")
        app = (REPO / ".github" / "workflows" / "release.yml").read_text()
        self.assertEqual(re.search(r"^name: (.+)$", app, re.M).group(1), "Release", "and for the app's, by this name")
        media = (REPO / ".github" / "workflows" / "media.yml").read_text()
        self.assertEqual(re.search(r"^name: (.+)$", media, re.M).group(1), "Media", "and for the videos', by this name")
        blender = (REPO / ".github" / "workflows" / "blender-release.yml").read_text("utf-8")
        self.assertEqual(re.search(r"^name: (.+)$", blender, re.M).group(1), "Blender Release", "and for the Blender add-on's, by this name")
        self.assertIn("workflows: [Build Release, Release, Media, Blender Release]", listing,
                      "after the Unity package's release, the app's (its download buttons: latest.json), the videos' and the Blender add-on's")
        self.assertRegex(listing, r"repository: vrchat-community/package-list-action\s+ref: [0-9a-f]{40}")
        self.assertIn("--current-listing-url", listing, "rebuild from every release, so no version drops out")

    def test_website_loads_nothing_from_other_sites(self):
        import re
        for f in ("index.html", "app.js", "styles.css"):
            text = (REPO / "Website" / f).read_text("utf-8")
            loads = re.findall(r'(?:src=|from |url\()\s*["\']?(https?://[^"\')\s]+)', text)
            self.assertEqual(loads, [], f)

if __name__ == "__main__":
    unittest.main()
