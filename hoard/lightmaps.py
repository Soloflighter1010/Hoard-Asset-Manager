"""A Unity scene's baked lighting: which lightmap each part uses, and which piece of it, without Unity.

Unity keeps it beside the scene, in a file of its own binary form that names each part by its number. Bakery, which many worlds
are lit with, keeps the same in a script in the scene. Either says a picture for each lightmap, and for each part which of those
is its own and where on it the part's second UV map goes. Plain Python, shared with Hoard for Blender.
"""
from __future__ import annotations

import re

from . import unitybinary
from .unityyaml import num, whole

LIGHTING = 1120                  # Unity's number for what it keeps a scene's baked lighting in
MAX_LIGHTING = 64 << 20          # one larger than this isn't read
MAX_MAPS = 512                   # lightmaps of one scene
_NAMED = re.compile(rb"m_LightingDataAsset: \{fileID: -?\d+, guid: ([0-9a-f]{32})")
_BAKERYS = re.compile(rb"^  bakedScaleOffset:\r?\n  - ", re.M)
UNITYS_OWN = b"0000000000000000f000000000000000"   # what a scene that was never baked names: nothing of its own
_WHERE = ("x", "y", "z", "w")


class Baked:
    """maps (the GUIDs of the lightmaps that are used), and lit ({a node: (which of them, (how much of it across, and up, and where that begins
    across, and up))}); missing: the scene has some, but it isn't here, or can't be read."""

    def __init__(self):
        self.missing = False
        self.maps: list[str] = []
        self.lit: dict = {}

    def keep(self, pieces) -> None:
        """Note the parts' pieces: [(a node or None, some lightmaps, which of them, (where it is))]. One that's no piece of a lightmap there is
        is passed by, and of two for one part, the later counts."""
        found = {}
        for node, maps, which, where in pieces:
            if node is not None and 0 <= which < len(maps) and maps[which] and where[0] and where[1] and all(abs(v) < 1e4 for v in where):
                found[node] = (maps[which], where)
        self.maps = list(dict.fromkeys(guid for guid, _ in found.values()))
        self.lit = {node: (self.maps.index(guid), where) for node, (guid, where) in found.items()}


def uv_map(meta: str) -> int | None:
    """Which of a model's UV maps its lightmap is for (or its only one, when it has fewer), by its settings (its .meta): None when Unity
    makes one itself as it brings the model in, which only Unity has."""
    if re.search(r"^\s+generateSecondaryUV: 1", meta, re.M):
        return None
    return 0 if re.search(r"^\s+swapUVChannels: 1", meta, re.M) else 1


def named(text: bytes) -> str | None:
    """The file a scene says Unity has its baked lighting in, by its GUID, or None."""
    found = _NAMED.search(text)
    return found[1].decode() if found and found[1] != UNITYS_OWN else None


def baked(made, text: bytes, data) -> Baked:
    """A scene's baked lighting: Unity's own, and Bakery's over it, part by part, as they are in Unity. made: the scene (prefabs.Prefab); text:
    its file; data(a GUID, how much at most): another file's, or None."""
    out, pieces, guid = Baked(), [], named(text)
    if guid is not None:
        held = data(guid, MAX_LIGHTING)
        try:
            pieces = list(_unitys(made, held or b""))
        except (unitybinary.Unreadable, KeyError, TypeError, AttributeError, IndexError):
            out.missing = True
    out.keep([*pieces, *_bakerys(made)])
    if out.lit and _BAKERYS.search(text):   # (lit by Bakery, a scene can do without Unity's)
        out.missing = False
    return out


def _unitys(made, held: bytes):
    """Unity's own: (a node or None, the lightmaps, which, which piece) of each part."""
    file = unitybinary.File(held)
    number = next((n for n, kind in file.objects.items() if kind == LIGHTING), None)
    if number is None:
        raise unitybinary.Unreadable("it's something else")
    said = file.read(number, ("m_Lightmaps", "m_LightmappedRendererData", "m_LightmappedRendererDataIDs"))

    def guid(ref: dict) -> str:
        """Which file a field names."""
        n = ref["m_FileID"]
        return file.outside[n - 1] if 0 < n <= len(file.outside) and ref["m_PathID"] else ""
    maps = [guid(m["m_Lightmap"]) for m in said["m_Lightmaps"][:MAX_MAPS]]
    for whose, piece in zip(said["m_LightmappedRendererDataIDs"], said["m_LightmappedRendererData"]):
        where = piece["lightmapST"]
        yield made.at(whose["targetObject"], whose["targetPrefab"]), maps, piece["lightmapIndex"], tuple(num(where[k]) for k in _WHERE)


def _bakerys(made):
    """Bakery's, as _unitys gives Unity's: each of its scripts has lightmaps of its own."""
    many = 0
    for node in made.nodes:
        for _script, fields in node.scripts:
            if not all(k in fields for k in ("maps", "bakedRenderers", "bakedIDs", "bakedScaleOffset")):
                continue
            maps, parts, which, where = (fields[k] for k in ("maps", "bakedRenderers", "bakedIDs", "bakedScaleOffset"))
            if not all(isinstance(v, list) for v in (maps, parts, where)) or many + len(maps) > MAX_MAPS:
                continue
            many += len(maps)
            maps = [str(m.get("guid") or "") if isinstance(m, dict) else "" for m in maps]
            for part, n, piece in zip(parts, _numbers(which), where):
                if isinstance(part, dict) and isinstance(piece, dict):
                    yield made.by_number.get(whole(part.get("fileID"))), maps, n, tuple(num(piece.get(k)) for k in _WHERE)


def _numbers(value) -> list[int]:
    """A list of whole numbers, as Unity writes one: all together, eight letters to each, its lowest pair first; or one to a line."""
    if isinstance(value, list):
        return [whole(v, -1) for v in value]
    text = str(value or "")
    if len(text) % 8 or not re.fullmatch(r"[0-9a-fA-F]*", text):
        return []
    held = bytes.fromhex(text)
    return [int.from_bytes(held[n:n + 4], "little", signed=True) for n in range(0, len(held), 4)]
