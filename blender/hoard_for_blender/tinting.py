"""What an avatar's toggles and sliders do to its materials: other colours, a glow, a shine, or fading away.

In Unity a toggle tells one mesh's materials some of their settings, and leaves the materials as they are. So here: a mesh with a material that's
told something has a copy of it, made again as Unity would show it (shared/unitymaterials.py), and its own back once it's told nothing. A
material you've put on yourself is left alone.
"""
from __future__ import annotations

import hashlib
import json
from contextlib import contextmanager

import bpy

from . import materials
from .shared import unitymaterials

LOOK = "hoard_look_"             # on a material, with a prefab's mark after it: which of those kept with its toggles it is
OF = "hoard_copy_of"             # on a copy: the material it's of
SAID = "hoard_copy_as"           # and how it looks, in short
PICTURE = "hoard_picture_"       # on what has the toggles, with a prefab's mark and a number after it: a picture one of them needs, so it stays in the file


def plan(work, kept, which: dict, mark: str, keeper, maker) -> dict:
    """What's kept for them: {"materials": [what unitymaterials.kept() says of each], "tints": [[which mesh, which of its materials]], "told":
    {which mesh: what its materials are told before the animators}, "pictures": [[its GUID, whether it's numbers, where on keeper it is]], "lost": the same
    of those that aren't here, "with": [whether its matcaps, whether its glow]}. Each material here is marked with which it is."""
    those, tints, told = {}, [], {}
    for node, slots in kept.tinted.items():
        mesh = which.get(work.made.get(node))
        if mesh is None or work.material is None or maker is None:
            continue
        for slot in slots:
            refs = kept.worn.get(node, {}).get(slot) or [node.materials[slot] if node.materials and slot < len(node.materials) else None]
            for ref in refs:
                made = work.material(tuple(ref)) if ref and ref[0] in kept.materials else None
                if made is not None:
                    made[LOOK + mark] = those.setdefault(ref[0], len(those))
                    if [mesh, slot] not in tints:
                        tints.append([mesh, slot])
        if kept.told.get(node):
            told[str(mesh)] = dict(kept.told[node])
    if not tints:
        return {}
    pictures, lost = [], []
    for guid, data in kept.pictures:
        image = maker.image(guid, data)
        if image is None:
            lost.append([guid, bool(data)])
        else:
            name = f"{PICTURE}{mark}_{len(pictures)}"
            keeper[name] = image
            pictures.append([guid, bool(data), name])
    return {"materials": [unitymaterials.kept(kept.materials[guid]) for guid in those], "tints": tints, "told": told, "pictures": pictures, "lost": lost,
            "with": [bool(maker.caps), bool(maker.glows)]}


def _said(look: dict) -> str:
    """How something looks, in short."""
    return hashlib.sha256(json.dumps(look, sort_keys=True).encode()).hexdigest()[:20]


def own(ob, slot: int):
    """The material a mesh has on one of its slots, or the one that's a copy of; None when there's no such slot."""
    now = ob.material_slots[slot].material if 0 <= slot < len(ob.material_slots) else None
    return now[OF] if now is not None and isinstance(now.get(OF), bpy.types.Material) else now


def put_on(ob, slot: int, m) -> None:
    """Put a material on one of a mesh's slots: this one's only, when another object is of the same mesh."""
    held = ob.material_slots[slot]
    if held.link == "DATA" and ob.data.users > 1:
        held.link = "OBJECT"
    held.material = m
    if m is not None and ob.type == "MESH":
        materials.fit(ob)


@contextmanager
def as_they_are(objects):
    """While it's open, these have their own materials, not the copies its toggles have put on: Unity, which has the toggles, finds those by name."""
    held = [(ob, n, slot.material) for ob in objects for n, slot in enumerate(ob.material_slots) if slot.material is not None and own(ob, n) != slot.material]
    try:
        for ob, n, _ in held:
            ob.material_slots[n].material = own(ob, n)
        yield
    finally:
        for ob, n, was in held:
            ob.material_slots[n].material = was


def settle(said: dict, told: dict, parts: list, mark: str, keeper) -> None:
    """Have each mesh's materials look as its animators tell them now. told: {which mesh: {a setting: its value}}. parts: [(which mesh, one of it)]."""
    copies = {(m[OF], m[SAID]): m for m in bpy.data.materials if isinstance(m.get(OF), bpy.types.Material) and SAID in m and m.library is None}
    maker, looks, left = None, {}, set()
    there = {(str(guid), bool(data)) for guid, data, *_ in (*said["pictures"], *said.get("lost", ()))}
    slots: dict[int, list[int]] = {}
    for mesh, slot in said["tints"]:
        slots.setdefault(int(mesh), []).append(int(slot))
    for mesh, ob in parts:
        for slot in slots.get(mesh, ()):
            mine = own(ob, slot)
            if mine is None:
                continue
            now, at = ob.material_slots[slot].material, mine.get(LOOK + mark)
            if not isinstance(at, int) or not 0 <= at < len(said["materials"]):   # (one you've put on it)
                continue
            props = {str(k): float(v) for k, v in {**said["told"].get(str(mesh), {}), **told.get(mesh, {})}.items()}
            key = (at, tuple(sorted(props.items())))
            if key not in looks:
                m = unitymaterials.from_kept(said["materials"][at])
                look, plain = unitymaterials.look(unitymaterials.told(m, props)), unitymaterials.look(m)
                # (before 0.15, the pictures of some weren't kept: as it is without its toggles is nearer to it than blank)
                blank = {p for p in unitymaterials.shown(look) if p not in there} & set(unitymaterials.shown(plain))
                looks[key] = look if look != plain and not (blank and materials.pictured(mine)) else None
            want, look = mine, looks[key]
            if look is not None:
                want = copies.get((mine, _said(look)))
                if want is None:
                    maker = maker or _maker(said, keeper)
                    want = copies[(mine, _said(look))] = maker.make(look)
                    want.name, want[OF], want[SAID] = f"{mine.name[:50]} (toggled)", mine, _said(look)
            if want != now:
                put_on(ob, slot, want)
                left.add(now)
    for m in left:   # (a copy nothing has any more: it's made again when it's needed)
        if OF in m and not m.users:
            bpy.data.materials.remove(m)


def _maker(said: dict, keeper):
    """What makes the copies, of the pictures kept with the toggles."""
    out = materials.Maker(lambda guid: None, *(bool(v) for v in said["with"]))
    for guid, data, name in said["pictures"]:
        image = keeper.get(str(name))
        if isinstance(image, bpy.types.Image):
            out.images[(str(guid), bool(data))] = image
    return out
