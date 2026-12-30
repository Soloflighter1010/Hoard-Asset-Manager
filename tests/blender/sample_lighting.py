"""Two Unity scenes with baked lighting, made here: one lit by Unity itself, one by Bakery, with the lightmaps and the binary file Unity
keeps its own in. For the tests of Hoard's own reader (tests/test_lightmaps.py) and those run in Blender."""
from __future__ import annotations

import struct

from hoard import fbxparts, unitybinary
from tests.blender import sample_prefabs
from tests.blender.sample_prefabs import GUID, NONE, SETTINGS, cube, here, placed, ref, stand_in, text, thing, tiny, used

HOUSE, LODGE, BARN = 1 << 50, 1 << 51, 1 << 52   # the scenes' uses of the model
RED, GREEN, BLUE, DARK = (2.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 0.5), (0.0, 0.0, 0.0)
NOT_LIT = 65535
TILE = ((0, 0, 0), (0, 0, 0, 1), (1, 1, 1))
WALL, POST, STONE, SHED, GATE, SHELF = 10, 20, 30, 40, 50, 80


# ----------------------------------------------------------------------------- a file of Unity's binary form

def field(sort: str, name: str, *inside, array: bool = False, aligned: bool = False) -> tuple:
    """A field, as such a file describes it."""
    return sort, name, inside, array, aligned


def several(name: str, sort: str, *inside) -> tuple:
    """A list of things, each with these inside it."""
    return field("vector", name, field("Array", "Array", field("int", "size"), field(sort, "data", *inside), array=True, aligned=True))


def names(name: str) -> tuple:
    """A field that names a part of a file."""
    return field("PPtr<Texture2D>", name, field("int", "m_FileID"), field("SInt64", "m_PathID"))


def four(name: str) -> tuple:
    """A field of four numbers."""
    return field("Vector4f", name, *(field("float", n) for n in "xyzw"))


LIGHTING = field(
    "LightingDataAsset", "Base", field("string", "m_Name", field("Array", "Array", field("int", "size"), field("char", "data"), array=True, aligned=True)), names("m_Scene"),
    several("m_Lightmaps", "LightmapData", names("m_Lightmap"), names("m_DirLightmap"), names("m_ShadowMask")), field("bool", "m_EnlightenSceneMapping", aligned=True),
    several("m_LightmappedRendererData", "RendererData", field("UInt16", "lightmapIndex"), field("UInt16", "lightmapIndexDynamic"), four("lightmapST"), four("lightmapSTDynamic")),
    several("m_LightmappedRendererDataIDs", "SceneObjectIdentifier", field("SInt64", "targetObject"), field("SInt64", "targetPrefab")), field("int", "m_LightmapsMode"))


def _written(one: tuple, value, out: bytearray) -> None:
    """A field's value, after those before it."""
    sort, _name, inside, array, aligned = one
    if array:
        value = value.encode() if isinstance(value, str) else value
        out += struct.pack("<i", len(value))
        for v in value:
            _written(inside[1], v, out)
    elif inside and inside[0][3]:
        _written(inside[0], value, out)
    elif inside:
        for f in inside:
            _written(f, value[f[1]], out)
    else:
        out += struct.pack("<" + unitybinary.NUMBERS[sort], value)
    if aligned:
        out += b"\0" * (-len(out) % 4)


def binary(kind: int, shape: tuple, value: dict, outside: list[str], form: int = 22) -> bytes:
    """A file of one object, in the form Unity 2022 saves (22), or an older one."""
    words, fields = bytearray(), []

    def place(name: str) -> int:
        """Where a name is: in Unity's own list, or this file's."""
        at = unitybinary.COMMON.find(b"\0" + name.encode() + b"\0")
        if at >= 0:
            return at + 1 | 1 << 31
        words.extend(name.encode() + b"\0")
        return len(words) - len(name) - 1

    def walk(one: tuple, level: int) -> None:
        """A field, then those inside it."""
        sort, name, inside, array, aligned = one
        fields.append(struct.pack("<HBBIIiii", 1, level, array, place(sort), place(name), -1, len(fields), 0x4000 * aligned) + b"\0" * 8 * (form >= 19))
        for f in inside:
            walk(f, level + 1)
    walk(shape, 0)
    data = bytearray()
    _written(shape, value, data)
    meta = bytearray(b"2022.3.22f1\0" + struct.pack("<i?i", 19, True, 1) + struct.pack("<i?h", kind, False, -1) + b"\7" * 16 + struct.pack("<ii", len(fields), len(words)))
    meta += b"".join(fields) + words + struct.pack("<i", 0) * (form >= 21)
    head = 48 if form >= 22 else 20
    meta += struct.pack("<i", 1)
    meta += b"\0" * (-len(meta) % 4) + struct.pack("<qqIi" if form >= 22 else "<qIIi", 112000000, 0, len(data), 0) + struct.pack("<ii", 0, len(outside))
    for guid in outside:
        meta += b"\0" + bytes(int(guid[n:n + 2][::-1], 16) for n in range(0, 32, 2)) + struct.pack("<i", 3) + b"\0"
    meta += struct.pack("<i", 0) + b"\0"
    begin = -(-(head + len(meta)) // 16) * 16
    top = struct.pack(">4IB3sIqqq", 0, 0, form, 0, 0, b"", len(meta), begin + len(data), begin, 0) if form >= 22 else struct.pack(">4IB3s", len(meta), begin + len(data), form, begin, 0, b"")
    return bytes((top + meta).ljust(begin, b"\0") + data)


def lighting(maps: list[str], lit: list[tuple], form: int = 22) -> bytes:
    """What Unity keeps a scene's baked lighting in. maps: the lightmaps' GUIDs; lit: [(an object's number, the prefab's that it's in, which
    lightmap, which piece of it)]."""
    of = lambda n=0: {"m_FileID": n, "m_PathID": 2800000 if n else 0}   # noqa: E731
    xyzw = lambda v: dict(zip("xyzw", v))   # noqa: E731
    return binary(1120, LIGHTING, {
        "m_Name": "LightingData", "m_Scene": of(), "m_Lightmaps": [{"m_Lightmap": of(n + 1), "m_DirLightmap": of(), "m_ShadowMask": of()} for n in range(len(maps))],
        "m_EnlightenSceneMapping": True, "m_LightmappedRendererData": [{"lightmapIndex": which, "lightmapIndexDynamic": NOT_LIT, "lightmapST": xyzw(where), "lightmapSTDynamic": xyzw((1, 1, 0, 0))}
                                                                       for _, _, which, where in lit],
        "m_LightmappedRendererDataIDs": [{"targetObject": number, "targetPrefab": within} for number, within, _, _ in lit], "m_LightmapsMode": 0}, maps, form)


def hdr(rows: list) -> bytes:
    """A picture of light, as many programs save one (.hdr): rows of colours, the top one first."""
    def point(colour) -> bytes:
        """One point's: each a part of 256 of a power of two they share."""
        most = max(colour)
        power = 0
        while most and 2.0 ** power <= most:
            power += 1
        while most and 2.0 ** (power - 1) > most:
            power -= 1
        return bytes([*(min(255, int(c / 2.0 ** power * 256)) for c in colour), power + 128]) if most else bytes(4)
    return f"#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {len(rows)} +X {len(rows[0])}\n".encode() + b"".join(point(c) for row in rows for c in row)


# ----------------------------------------------------------------------------- the scenes

def tiny_house() -> bytes:
    """The model of the scenes, small enough to read a test by; make_models.py's has two UV maps."""
    return tiny([("House", None, (0, 0, 0), {"mesh": "House", "materials": ["Brick"]}), ("Roof", None, (0, 1, 0), {"mesh": "Roof", "materials": ["Brick"]})])


def tiny_posts() -> bytes:
    """The other one, whose two objects are of one mesh in make_models.py's."""
    return tiny([(name, None, (x, 0, 0), {"mesh": "House", "materials": ["Brick"]}) for name, x in (("Left post", 0), ("Right post", 2))])


def quad(number: int, material: str) -> list:
    """One of Unity's quads on an object, and what draws it."""
    return [(k, n, name, {**more, **({"m_Mesh": "{fileID: 10210, guid: 0000000000000000e000000000000000, type: 0}"} if k == 33 else {})}) for k, n, name, more in cube(number, material)]


def scenes(house: bytes, posts: bytes) -> tuple[dict, dict]:
    """({a GUID: (its path, its bytes)}, {a GUID: its .meta}). What's in them:

    - Lit.unity, lit by Unity. Wall and Gate: quads in red, the first on the lower left quarter of the first lightmap (red), the second on all of
      the second one (blue). Post: a cube in red, on the upper right quarter of the first, half of it green and half dark. Stone: a cube that
      isn't lit. House.fbx: its house is on all of the first lightmap, and its roof on the second's lower left quarter. Shelf: a quad with Unity's
      own material, on all of the second. House.fbx again, further off, with its own material: only its house is lit, by all of the second.
    - Baked.unity, by Bakery: Wall on the lower left quarter of the first lightmap, Shed (a cube) on all of the second; and House.fbx again, its
      house on the second lightmap, by the stand-in the scene has for it. Unity's own is there too, and says otherwise.
    - Lost.unity: Lit.unity without the file its lighting is in. Apart.unity: the same, whose file is in a package of its own (apart()).
    - Posts.unity: Posts.fbx in red, its left post on all of the first lightmap and its right one on all of the second.
    """
    drawn = {name: n for n, (what, name) in fbxparts.numbers(fbxparts.read(house)).items() if what == "MeshRenderer"}
    first = hdr([[DARK, DARK, DARK, GREEN], [DARK, DARK, DARK, GREEN], [RED, RED, DARK, DARK], [RED, RED, DARK, DARK]])
    second = hdr([[BLUE] * 4] * 4)
    low, high, whole = (0.5, 0.5, 0.0, 0.0), (0.5, 0.5, 0.5, 0.5), (1.0, 1.0, 0.0, 0.0)
    said = lighting([GUID["Light 0.hdr"], GUID["Light 1.hdr"]], [
        (WALL + 3, 0, 0, low), (GATE + 3, 0, 1, whole), (POST + 3, 0, 0, high), (STONE + 3, 0, NOT_LIT, whole), (drawn["House"], HOUSE, 0, whole), (drawn["Roof"], HOUSE, 1, low), (999, 0, 0, low),
        (SHELF + 3, 0, 1, whole), (drawn["House"], BARN, 1, whole)])
    settings = lambda name: [s if s[0] != 157 else (*s[:3], {**s[3], "m_LightingDataAsset": ref(name, 112000000, 2)}) for s in SETTINGS]   # noqa: E731
    standing = lambda number, name, x, how: placed(number, name, 0, ((x, 0, 0), *TILE[1:]), how(number, "Red.mat"))   # noqa: E731
    things = [*standing(WALL, "Wall", 0, quad), *standing(GATE, "Gate", 2, quad), *standing(POST, "Post", 4, cube), *standing(STONE, "Stone", 6, cube)]
    red = [(n, "m_Materials.Array.data[0]", ref("Red.mat", 2100000, 2)) for n in drawn.values()]
    shelf = [(k, n, name, {**more, **({"m_Materials": ["{fileID: 10303, guid: 0000000000000000f000000000000000, type: 0}"]} if k == 23 else {})}) for k, n, name, more in quad(SHELF, "Red.mat")]
    lit = text(*settings("LightingData.asset"), *things, used(HOUSE, "House.fbx", red), *placed(SHELF, "Shelf", 0, ((8, 0, 0), *TILE[1:]), shelf),
               used(BARN, "House.fbx", [(n, "m_Name", "Barn") for n, (what, name) in fbxparts.numbers(fbxparts.read(house)).items() if (what, name) == ("GameObject", "House")]))
    lost, further = text(*settings("Lost lighting.asset"), *things), text(*settings("Apart lighting.asset"), *things)
    bakery = (114, 63, "MonoBehaviour", {
        "m_GameObject": here(60), "m_Enabled": 1, "m_Script": "{fileID: 11500000, guid: " + "8" * 32 + ", type: 3}", "maps": [ref("Light 0.hdr", 2800000), ref("Light 1.hdr", 2800000)], "masks": [],
        "bakedRenderers": [here(WALL + 3), here(SHED + 3), here(70), NONE], "bakedIDs": "00000000" + "01000000" * 2 + "ffffffff",
        "bakedScaleOffset": [f"{{x: {x}, y: {y}, z: {z}, w: {w}}}" for x, y, z, w in (low, whole, whole, whole)]})
    baked = text(*settings("LightingData.asset"), *standing(WALL, "Wall", 0, quad), *standing(SHED, "Shed", 2, cube), used(LODGE, "House.fbx", red),
                 stand_in(70, 23, "MeshRenderer", "House.fbx", drawn["House"], LODGE), *thing(60, "!ftraceLightmaps", 0, (0, 0, 0), [bakery]))
    two = {name: n for n, (what, name) in fbxparts.numbers(fbxparts.read(posts)).items() if what == "MeshRenderer"}
    both = text(*settings("Posts lighting.asset"), used(HOUSE, "Posts.fbx", [(n, "m_Materials.Array.data[0]", ref("Red.mat", 2100000, 2)) for n in two.values()]))
    theirs = lighting([GUID["Light 0.hdr"], GUID["Light 1.hdr"]], [(two["Left post"], HOUSE, 0, whole), (two["Right post"], HOUSE, 1, whole)])
    files = {"Posts.unity": ("Scenes/Posts.unity", both), "Posts lighting.asset": ("Scenes/Posts/LightingData.asset", theirs), "Posts.fbx": ("Models/Posts.fbx", posts), "Lit.unity": ("Scenes/Lit.unity", lit), "Baked.unity": ("Scenes/Baked.unity", baked), "Lost.unity": ("Scenes/Lost.unity", lost), "Apart.unity": ("Scenes/Apart.unity", further), "House.fbx": ("Models/House.fbx", house),
             "LightingData.asset": ("Scenes/Lit/LightingData.asset", said), "Light 0.hdr": ("Scenes/Lit/Light 0.hdr", first), "Light 1.hdr": ("Scenes/Lit/Light 1.hdr", second)}
    return {GUID[n]: (f"Assets/Kitsu/{path}", data) for n, (path, data) in files.items()}, {GUID[n]: sample_prefabs.meta(n, {}) for n in ("House.fbx", "Posts.fbx")}


def apart() -> dict:
    """The file Apart.unity's lighting is in, for a package of its own: its Wall is on the lower left quarter of the first lightmap."""
    return {GUID["Apart lighting.asset"]: ("Assets/Kitsu/Scenes/Apart/LightingData.asset", lighting([GUID["Light 0.hdr"]], [(WALL + 3, 0, 0, (0.5, 0.5, 0.0, 0.0))]))}
