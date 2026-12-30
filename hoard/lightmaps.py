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
UNITYS_OWN = b"0000000000000000f000000000000000"   # what a scene that was never baked names: nothing of its own
_WHERE = ("x", "y", "z", "w")


class Baked:
    """maps (the lightmaps' GUIDs, in order), and lit ({a node: (which of them, (how much of it across, and up, and where that begins across, and
    up))}); missing: the scene has some, but it isn't here, or can't be read."""

    def __init__(self):
        self.missing = False
        self.maps: list[str] = []
        self.lit: dict = {}


def is_lighting(data: bytes) -> bool:
    """Is a file what Unity keeps a scene's baked lighting in?"""
    if len(data) < 48 or data[:5] == b"%YAML" or data[8:11] != b"\0\0\0" or not unitybinary.OLDEST <= data[11] <= unitybinary.NEWEST:
        return False
    try:
        return LIGHTING in unitybinary.File(data).objects.values()
    except unitybinary.Unreadable:
        return False


def uv_map(meta: str) -> int | None:
    """Which of a model's UV maps its lightmap is for (or its only one, when it has fewer), by its settings (its .meta): None when Unity
    makes one itself as it brings the model in, which only Unity has."""
    if re.search(r"^\s+generateSecondaryUV: 1", meta, re.M):
        return None
    return 0 if re.search(r"^\s+swapUVChannels: 1", meta, re.M) else 1


def baked(made, text: bytes, data) -> Baked:
    """A scene's baked lighting: Bakery's when it has some, or Unity's own. made: the scene (prefabs.Prefab); text: its file; data(a GUID, how
    much at most): another file's, or None."""
    out = Baked()
    _bakery(made, out)
    named = _NAMED.search(text) if not out.lit else None
    if named is None or named[1] == UNITYS_OWN:
        return out
    held = data(named[1].decode(), MAX_LIGHTING)
    out.missing = held is None
    if held:
        try:
            _unitys(made, held, out)
        except (unitybinary.Unreadable, KeyError, TypeError, AttributeError, IndexError):
            out = Baked()
            out.missing = True
    return out


def _keep(out: Baked, node, which: int, where: tuple, begin: int = 0) -> None:
    """Note one part's piece, when it's one: there's such a lightmap, and the piece is some of it."""
    if node is not None and 0 <= which < len(out.maps) - begin and out.maps[begin + which] and where[0] and where[1] and all(abs(v) < 1e4 for v in where):
        out.lit[node] = (begin + which, where)


def _unitys(made, held: bytes, out: Baked) -> None:
    """Unity's own."""
    file = unitybinary.File(held)
    number = next((n for n, kind in file.objects.items() if kind == LIGHTING), None)
    if number is None:
        return
    said = file.read(number, ("m_Lightmaps", "m_LightmappedRendererData", "m_LightmappedRendererDataIDs"))

    def guid(ref: dict) -> str:
        """Which file a field names."""
        n = ref["m_FileID"]
        return file.outside[n - 1] if 0 < n <= len(file.outside) and ref["m_PathID"] else ""
    out.maps = [guid(m["m_Lightmap"]) for m in said["m_Lightmaps"][:MAX_MAPS]]
    for whose, piece in zip(said["m_LightmappedRendererDataIDs"], said["m_LightmappedRendererData"]):
        where = piece["lightmapST"]
        _keep(out, made.at(whose["targetObject"], whose["targetPrefab"]), piece["lightmapIndex"], tuple(num(where[k]) for k in _WHERE))


def _bakery(made, out: Baked) -> None:
    """Bakery's: each of its scripts has lightmaps of its own."""
    for node in made.nodes:
        for _script, fields in node.scripts:
            if not all(k in fields for k in ("maps", "bakedRenderers", "bakedIDs", "bakedScaleOffset")):
                continue
            maps, parts, which, where = (fields[k] for k in ("maps", "bakedRenderers", "bakedIDs", "bakedScaleOffset"))
            if not all(isinstance(v, list) for v in (maps, parts, where)) or len(out.maps) + len(maps) > MAX_MAPS:
                continue
            begin = len(out.maps)
            out.maps += [str(m.get("guid") or "") if isinstance(m, dict) else "" for m in maps]
            for part, n, piece in zip(parts, _numbers(which), where):
                if isinstance(part, dict) and isinstance(piece, dict):
                    _keep(out, made.by_number.get(whole(part.get("fileID"))), n, tuple(num(piece.get(k)) for k in _WHERE), begin)


def _numbers(value) -> list[int]:
    """A list of whole numbers, as Unity writes one: all together, eight letters to each, its lowest pair first; or one to a line."""
    if isinstance(value, list):
        return [whole(v, -1) for v in value]
    text = str(value or "")
    if len(text) % 8 or not re.fullmatch(r"[0-9a-fA-F]*", text):
        return []
    held = bytes.fromhex(text)
    return [int.from_bytes(held[n:n + 4], "little", signed=True) for n in range(0, len(held), 4)]
