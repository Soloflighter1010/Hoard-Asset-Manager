"""A Hoard library to try Hoard for Blender on: sealed by Hoard's own code, with models Blender made (make_models.py).

    python3 -m tests.blender.sample_library MODELS HOME     makes HOME/data and HOME/library
"""
from __future__ import annotations

import gzip
import io
import json
import os
import sys
import tarfile
import zipfile
from pathlib import Path

from tests.blender import sample_lighting, sample_prefabs

BODY, HAIR, BODY_MAP, HAIR_MAP, NORMAL_MAP, FBX, SCRIPT, FOLDER, TRIM = (c * 32 for c in "123456ab7")
PAGE = "https://booth.pm/en/items/4242"
PRIVATE = "https://app.gumroad.com/d/0123456789abcdef"   # a buyer's own page, which nothing shared may have in it


def material(name: str, textures: dict, colour: str = "{r: 1, g: 1, b: 1, a: 1}", floats: dict | None = None, old: bool = False) -> bytes:
    """A Unity material as Unity 2022 writes one (or, with old, as Unity 5 did)."""
    lines = ["%YAML 1.1", "%TAG !u! tag:unity3d.com,2011:", "--- !u!21 &2100000", "Material:", "  serializedVersion: 8",
             f"  m_Name: {name}", "  m_Shader: {fileID: 4800000, guid: " + "f" * 32 + ", type: 3}", "  m_CustomRenderQueue: -1",
             "  m_SavedProperties:", "    serializedVersion: 3", "    m_TexEnvs:"]
    for key, guid in textures.items():
        where = "{fileID: 2800000, guid: " + guid + ", type: 3}" if guid else "{fileID: 0}"
        if old:
            lines += ["      data:", "        first:", f"          name: {key}", "        second:", f"          m_Texture: {where}",
                      "          m_Scale: {x: 1, y: 1}", "          m_Offset: {x: 0, y: 0}"]
        else:
            lines += [f"    - {key}:", f"        m_Texture: {where}", "        m_Scale: {x: 2, y: 1}", "        m_Offset: {x: 0.5, y: 0}"]
    lines += ["    m_Ints: []", "    m_Floats:"] + [f"    - {k}: {v}" for k, v in (floats or {"_Cutoff": 0.5}).items()]
    lines += ["    m_Colors:", f"    - _Color: {colour}"]
    return "\n".join(lines).encode()


def package(assets: dict, metas: dict | None = None, pictures: dict | None = None) -> bytes:
    """A .unitypackage as Unity makes one: {guid: (path, bytes, or None for a folder)}. pictures: Unity's own of some, by GUID."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        def add(name, data):
            """One entry."""
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        for guid, (path, data) in assets.items():
            if data is not None:
                add(f"{guid}/asset", data)
            add(f"{guid}/asset.meta", (metas or {}).get(guid) or f"fileFormatVersion: 2\nguid: {guid}\n".encode() + b"DefaultImporter:\n" * 12)
            add(f"{guid}/pathname", path.encode())
            if pictures and guid in pictures:
                add(f"{guid}/preview.png", pictures[guid])
    return gzip.compress(raw.getvalue())


def outfits(models: Path) -> bytes:
    """A package with several models in it: two use the same Unity material, two name the same picture, and one is damaged."""
    guid = {n: f"{k:032x}" for k, n in enumerate(("Coat", "Boots", "Hood", "Scarf", "Broken", "Body", "body.png", "cloth.png"), 0xC0)}
    read = lambda name: (models / name).read_bytes()   # noqa: E731
    at = "Assets/Kitsu/Winter"
    return package({
        **{guid[n]: (f"{at}/{n}.fbx", read(f)) for n, f in (("Coat", "avatar.fbx"), ("Boots", "avatar.fbx"), ("Hood", "hoodie.fbx"), ("Scarf", "hoodie.fbx"))},
        guid["Broken"]: (f"{at}/Broken.fbx", b"not a model"),
        guid["Body"]: (f"{at}/Body.mat", material("Body", {"_MainTex": guid["body.png"]})),
        guid["body.png"]: (f"{at}/Textures/body.png", read("body.png")), guid["cloth.png"]: (f"{at}/Textures/cloth.png", read("cloth.png"))})


def avatar(models: Path) -> bytes:
    """An avatar's package: the model's settings give its Body material a Unity material with another name; its hair,
    which they leave alone, has a material of the same name."""
    meta = ("fileFormatVersion: 2\nguid: " + FBX + "\nModelImporter:\n  serializedVersion: 22200\n  internalIDToNameTable: []\n"
            "  externalObjects:\n  - first:\n      type: UnityEngine:Material\n      assembly: UnityEngine.CoreModule\n      name: Body\n"
            "    second: {fileID: 2100000, guid: " + BODY + ", type: 2}\n"
            "  - first:\n      type: UnityEngine:Material\n      assembly: UnityEngine.CoreModule\n      name: Body.001\n"
            "    second: {fileID: 2100000, guid: " + TRIM + ", type: 2}\n  materials:\n    materialImportMode: 2\n").encode()
    read = lambda name: (models / name).read_bytes()   # noqa: E731
    return package({
        FOLDER: ("Assets/Kitsu", None),
        FBX: ("Assets/Kitsu/Rusk/FBX/Rusk.fbx", read("avatar.fbx")),
        BODY: ("Assets/Kitsu/Rusk/Materials/M_Rusk_Body.mat", material("M_Rusk_Body", {"_MainTex": BODY_MAP, "_BumpMap": NORMAL_MAP, "_MaskMap": None},
                                                                       "{r: 1, g: 0.9, b: 0.8, a: 1}")),
        TRIM: ("Assets/Kitsu/Rusk/Materials/M_Rusk_Trim.mat", material("M_Rusk_Trim", {"_MainTex": HAIR_MAP})),
        HAIR: ("Assets/Kitsu/Rusk/Materials/Hair.mat", material('"\\u9AEA Hair"', {"_MainTex": HAIR_MAP}, floats={"_TransparentMode": 2}, old=True)),
        BODY_MAP: ("Assets/Kitsu/Rusk/Textures/body.png", read("body.png")),
        HAIR_MAP: ("Assets/Kitsu/Rusk/Textures/hair.png", read("hair.png")),
        NORMAL_MAP: ("Assets/Kitsu/Rusk/Textures/body_n.png", read("body_n.png")),
        SCRIPT: ("Assets/Kitsu/Rusk/Editor/Setup.cs", b"class Setup {}"),
    }, {FBX: meta}, {FBX: read("cloth.png"), HAIR_MAP: read("hair.png")})


def whole(models: Path) -> bytes:
    """An avatar set up in Unity (sample_prefabs.py)."""
    return package(*set_up(models))


def project(models: Path, folder: Path) -> Path:
    """The same avatar in a Unity project of yours, with what Unity makes beside it: a package of its own in Packages, and
    things that aren't the project's to list."""
    files, metas = set_up(models)
    files["9" * 32] = ("Packages/com.kitsu.base/Runtime/Base.mat", material("Base", {}))
    for guid, (path, data) in files.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(data)
        (folder / (path + ".meta")).write_bytes(metas.get(guid) or f"fileFormatVersion: 2\nguid: {guid}\n".encode())
    for path in ("Assets/.hidden/x.fbx", "Assets/Old~/y.fbx", "Library/z.fbx", "Assets/New/not seen yet.fbx"):
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(b"x")
    (folder / "ProjectSettings").mkdir()
    (folder / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.22f1\n", "utf-8")
    return folder


def set_up(models: Path) -> tuple[dict, dict]:
    """What sample_prefabs.package gives, and its scene, with the models Blender made, or tiny ones where there's no Blender."""
    there = [models / f for f in ("kitsu.fbx", "jacket.fbx", "single.fbx", "cape.fbx", "odd.fbx")]
    files, metas = sample_prefabs.package(*([f.read_bytes() for f in there] if all(f.is_file() for f in there) else sample_prefabs.tiny_models()))
    files.update(sample_prefabs.scene())
    house, posts = models / "house.fbx", models / "posts.fbx"
    lit, more = sample_lighting.scenes(*((house.read_bytes(), posts.read_bytes()) if posts.is_file() else (sample_lighting.tiny_house(), sample_lighting.tiny_posts())))
    files.update(lit)
    metas.update(more)
    for name, picture in (("skin.png", "body.png"), ("cloth.png", "cloth.png"), ("matcap.png", "textures/felt.png"), ("mask.png", "body_n.png")):
        files[sample_prefabs.GUID[name]] = (f"Assets/Kitsu/Textures/{name}", (models / picture).read_bytes())
    return files, metas


def zipped(files: dict) -> bytes:
    """A .zip of {name: bytes}."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return out.getvalue()


def locked(data: bytes) -> bytes:
    """The same .zip, saying its files are locked with a password."""
    out = bytearray(data)
    for sign, at in ((b"PK\x03\x04", 6), (b"PK\x01\x02", 8)):
        n = out.find(sign)
        while n >= 0:
            out[n + at] |= 1
            n = out.find(sign, n + 4)
    return bytes(out)


def make(models: Path, home: Path) -> Path:
    """The library, and Hoard's own folder (home/data, which HOARD_DATA_DIR has to name) with its settings and key."""
    from hoard import safety
    data, root = home / "data", home / "library"
    data.mkdir(parents=True, exist_ok=True)
    read = lambda name: (models / name).read_bytes()   # noqa: E731
    hat = {f"Hat/{n}": read(n) for n in ("hat.obj", "hat.mtl", "hat.gltf", "hat.bin", "hat.stl", "hat.ply", "hat.usdc", "hat.abc", "hat.glb", "hat.blend")}
    if (models / "hat.dae").is_file():   # (Blender 4's own)
        hat["Hat/hat.dae"] = read("hat.dae")
    hat["Hat/hat.vrm"] = hat["Hat/hat.glb"]   # (an avatar's .vrm is a .glb with more in it)
    hat["Hat/felt.png"] = hat["Hat/textures/felt.png"] = read("textures/felt.png")
    products = [
        ("Booth", "Rusk Avatar", "Kitsu Studio", {"Rusk_v1.unitypackage": avatar(models), "_thumbnail.png": read("body.png")},
         {"url": PAGE, "page": PAGE, "tags": ["avatar"], "your_note": "For Rusk\nBlue version"}),
        ("Booth", "\u30ad\u30c4\u30cd\u306e\u30d1\u30fc\u30ab\u30fc", "Kitsu Studio", {"Hoodie_v2.zip": zipped({
            "Hoodie/FBX/hoodie.fbx": read("hoodie.fbx"), "Hoodie/Textures/cloth.png": read("cloth.png"), "Hoodie/Old/cloth.png": read("body.png"),
            "Hoodie/readme.txt": b"hi", "Hoodie/Hoodie.unitypackage": avatar(models), "Hoodie/more.7z": b"7z",
            "__MACOSX/._hoodie.fbx": b"x"})}, {"tags": ["clothing"]}),
        ("Gumroad", "Felt Hat", "Maker", {"Hat.zip": zipped(hat), "hat.blend": read("hat.blend"), "textures/felt.png": read("textures/felt.png"),
                                         "hat.glb": read("hat.glb")}, {"url": PRIVATE, "page": "https://maker.gumroad.com/l/hat"}),
        ("Booth", "Winter Outfits", "Kitsu Studio", {"Winter.unitypackage": outfits(models), "extra.glb": read("hat.glb")}, {"tags": ["outfit"]}),
        ("Booth", "Whole Avatar", "Prefab Maker", {"Whole.unitypackage": whole(models), "Whole lighting.unitypackage": package(sample_lighting.apart(), {})}, {"tags": ["avatar"]}),
        ("Payhip", "Locked Box", "Someone", {"box.zip": locked(zipped({"box.fbx": b"x" * 40}))}, {}),
        ("Itch", "Painting Guide", "Author", {"guide.pdf": b"%PDF"}, {}),
        ("Itch", "Broken Pack", "Author", {"broken.unitypackage": gzip.compress(b"not a package" * 99), "bad.fbx": b"not a model"}, {}),
    ]
    assets = []
    for store, name, creator, files, more in products:
        folder = root / store / creator / name
        for rel, content in files.items():
            (folder / rel).parent.mkdir(parents=True, exist_ok=True)
            (folder / rel).write_bytes(content)
        assets.append({"store": store, "name": name, "creator": creator, "folder": f"{store}/{creator}/{name}", "url": None, "variants": None,
                       "added": "2026-12-01T00:00:00+00:00", "files": [f for f in files if not f.startswith("_")], "tags": [],
                       "suggested_tags": [], **more})
    mine = home / "my models"
    mine.mkdir()
    (mine / "mine.glb").write_bytes(read("hat.glb"))
    assets.append({"store": "Local", "name": "My hat", "creator": "Me", "folder": "Local/_linked/abc", "location": str(mine), "url": None,
                   "variants": None, "added": None, "files": ["mine.glb"], "tags": [], "suggested_tags": [], "note": "A test"})
    from hoard.downloader import validate_catalog_entry
    for a in assets:
        if validate_catalog_entry(a):
            raise AssertionError(validate_catalog_entry(a))
    doc = safety.seal({"format": "hoard-catalog", "version": 3, "generated_at": "2026-12-25T00:00:00+00:00", "assets": assets,
                       "sets": [{"name": "Winter", "items": [assets[1]["folder"], assets[2]["folder"], "Booth/Not/Here"]}]})
    (root / "catalog.json").write_text(json.dumps(doc, ensure_ascii=False), "utf-8")
    mine = project(models, home / "Unity" / "My Avatar")
    listed = safety.seal({"format": "hoard-unity-projects", "version": 1, "projects": [
        {"name": "My Avatar", "path": str(mine), "unity": "2022.3.22f1", "picture": None, "opened": 2}]})
    (data / "unity-projects.json").write_text(json.dumps(listed), "utf-8")
    (data / "config.json").write_text(json.dumps({"root": str(root)}), "utf-8")
    (data / "asset-updates.json").write_text(json.dumps({"items": {"x": {"store": "gumroad", "name": "Felt Hat", "files": ["a"]}}}), "utf-8")
    return root


if __name__ == "__main__":
    os.environ["HOARD_DATA_DIR"] = str(Path(sys.argv[2]) / "data")
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    print(make(Path(sys.argv[1]), Path(sys.argv[2])))
