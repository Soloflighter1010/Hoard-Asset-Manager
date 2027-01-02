"""What a prefab is made of, to read: the things to see in it, under the models, prefabs and objects they're in, which of
them are hidden as it begins, and their materials and images. Hoard's Look inside and Hoard for Blender both show it."""
from __future__ import annotations

import re

from . import unitymaterials
from .dressing import EDITOR_ONLY, Dressed
from .prefabs import Files, Prefab

MOST = 2_000                     # parts listed
READ = 4 << 20                   # of a material
UNITYS = re.compile(r"0{16}[0-9a-f]0{15}")   # what comes with Unity, which no package has


def _shown(dressed: Dressed, node) -> bool:
    """Does it show as the avatar begins? (One with nothing of its own to draw: is it, and what it's in, switched on?)"""
    if node.mesh:
        return dressed.visible(node)
    while node is not None:
        if not dressed.shows.get(node, node.shows) or node.tag == EDITOR_ONLY:
            return False
        node = node.parent
    return True


def said(made: Prefab, dressed: Dressed, files: Files) -> dict:
    """{"name", "avatar" (it's a whole avatar), "parts": [{"name", "deep" (how far in), "hidden", "of" (the model it's from, or ""),
    "part" (there's something of it to see), "particles" (that's a particle system), "materials": [{"name", "guid", "images": [GUIDs]}], "at" (where it is in the
    prefab, as place_of() has it)}], "more" (parts left out of the
    list), "needs": {what sort: how many it uses that aren't in the package}, "odd": [what couldn't be read]}. Bones, and what
    only holds settings, are left out."""
    kept: set = set()
    for node in made.nodes:
        above = node if node.seen else None
        while above is not None and above not in kept:
            kept.add(above)
            above = above.parent
    read: dict[str, unitymaterials.Material | None] = {}
    mats: dict[str, dict | None] = {}

    def material(guid: str) -> unitymaterials.Material | None:
        """One of the package's materials."""
        if guid not in read:
            data = files.data(guid, READ) if files.path(guid).lower().endswith(".mat") else None
            read[guid] = unitymaterials.read(data) if data else None
        return read[guid]

    def worn(node) -> list[dict]:
        """A part's materials, each once, and the images of theirs that are in the package."""
        for guid in {ref[0] for ref in node.materials or [] if ref[0]} - set(mats):
            held = material(guid)
            whole = unitymaterials.whole_of(held, material) if held else None
            mats[guid] = {"name": whole.name, "guid": guid, "images": [p for p in unitymaterials.pictures(whole) if files.path(p)]} if whole else None
        return [m for ref in dict.fromkeys(node.materials or []) if (m := mats.get(ref[0]))]

    def model(node) -> str:
        """The model a node is from, by its file's name."""
        guid = node.mesh[0] if node.mesh else node.model if node.model and not node.part else ""
        return files.path(guid).rsplit("/", 1)[-1] if guid else ""
    parts, count, waiting = [], 0, [(r, 0) for r in made.roots[::-1]]
    while waiting:
        node, deep = waiting.pop()
        inside = [c for c in node.children if c in kept]
        # (one that only holds one more, as an armature's do: what's in it is said to be in what it's in)
        passed = deep and not node.seen and len(inside) < 2 and not (node.model and not node.part)
        if not passed:
            count += 1
            if count <= MOST:
                parts.append({"name": node.name, "deep": min(deep, 12), "hidden": not _shown(dressed, node), "of": model(node), "part": node.seen, "particles": node.particles is not None,
                              "materials": worn(node) if node.seen else [], "at": place_of(made, node)})
        waiting += [(c, deep + (not passed)) for c in inside[::-1]]
    needs: dict[str, int] = {}
    for sort in made.missing.values():
        needs[sort] = needs.get(sort, 0) + 1
    lost = {ref[0] for node in made.nodes if node.seen for ref in node.materials or [] if ref[0]}
    lost = {g for g in lost if not files.path(g) and not UNITYS.fullmatch(g)}
    if lost:
        needs["a material"] = len(lost)
    return {"name": made.roots[0].name if made.roots else "", "avatar": dressed.avatar is not None, "parts": parts, "more": max(count - MOST, 0),
            "needs": needs, "odd": list(dict.fromkeys(name for name, _ in made.odd))}


def place_of(made: Prefab, node) -> str:
    """Where a node is in a prefab or a scene, by number: which of its top objects, then which child of that, and so on ("0/3/1")."""
    out = []
    while node.parent is not None:
        out.append(next(n for n, c in enumerate(node.parent.children) if c is node))
        node = node.parent
    out.append(next((n for n, r in enumerate(made.roots) if r is node), -1))
    return "/".join(map(str, reversed(out)))


def at_place(made: Prefab, place: str):
    """The node at a place place_of() gave; None when there's none there."""
    try:
        steps = [int(n) for n in place.split("/")]
        node = made.roots[steps[0]] if 0 <= steps[0] < len(made.roots) else None
        for n in steps[1:]:
            node = node.children[n] if node is not None and 0 <= n < len(node.children) else None
        return node
    except (ValueError, IndexError):
        return None
