"""An avatar's toggles, as switches in Blender: what each shows, hides and does to shape keys, as it does in VRChat.

They're worked out as the prefab comes in (shared/toggles.py) and kept with the avatar in your file, on its armature, so they're there
when you open it again, with or without the download. Each part they're about is known by a mark on it, so you can call it what you like.
A switch only touches what it's about: the parts it shows or hides, and the shape keys it sets. What two of them set, on one avatar, is as
the last one that's on has it, and as it was before any when none is.
"""
from __future__ import annotations

import json
import uuid
from functools import lru_cache

import bpy

from . import particles
from .assembling import press

HELD = "hoard_toggles"           # on an armature (or an outfit's first part): its toggles, as text
PART = "hoard_part_"             # on each part, with a prefab's mark after it: which of what that prefab's toggles are about it is


def keep(work, dressed, holder, others=()) -> int:
    """Keep a prefab's toggles with its avatar. work: the Assembler that made it. others: the meshes of the avatar that was here, when it's
    put on one: its toggles may set their shape keys too. How many there are."""
    if not dressed.switches or holder is None:
        return 0
    mark, objects = uuid.uuid4().hex[:12], list(work.made.items())
    nodes, parts = {node: n for n, node in enumerate(dressed.rest)}, []
    for n, (node, ob) in enumerate(objects):
        above, needs, there = node, [], node.draws and not node.lod
        while above is not None:
            if above in nodes:
                needs.append(nodes[above])
            elif not dressed.shows.get(above, above.shows) or above.tag == "EditorOnly":
                there = False
            above = above.parent
        parts.append([needs, bool(there)])
    parts += [[[], True] for _ in others]
    which = {ob: n for n, ob in enumerate([*(ob for _, ob in objects), *others])}
    said = {"of": mark, "rest": [bool(v) for v in dressed.rest.values()], "parts": parts,
            "keys": [[which[ob], name, value] for (ob, name), value in work.rested.items() if ob in which],
            "toggles": [{"name": s.name, "on": s.on, **({"group": s.group} if getattr(s, "group", "") else {}), "shows": [[nodes[node], bool(on)] for node, on in s.shows],
                         "keys": [[None if node is None else which[work.made[node]], name, value] for node, name, value in s.keys if node is None or node in work.made]}
                        for s in dressed.switches]}
    said["toggles"] = [t for t in said["toggles"] if does_something(said, t)]
    if not said["toggles"]:
        return 0
    holder[HELD] = json.dumps([*held(holder), said])
    for ob, n in which.items():
        ob[PART + mark] = n
    return len(said["toggles"])


def does_something(said: dict, toggle: dict) -> bool:
    """Is any part or shape key here what this toggle is about? (One for a sound or a light isn't.)"""
    about = {n for n, _ in toggle["shows"]}
    named = {name for _, name, _ in said["keys"]}
    return any(about & set(needs) for needs, _ in said["parts"]) or any(name in named for _, name, _ in toggle["keys"])


def held(ob) -> list[dict]:
    """The toggles kept on an object: one of these for each prefab that brought some."""
    return json.loads(_read(str(ob.get(HELD) or "[]")))


@lru_cache(maxsize=8)
def listed(text: str) -> list[tuple[int, int, str, bool]]:
    """What the panel shows of them, each time it's drawn: [(which prefab's, which toggle, its name, whether it's on)]."""
    try:
        return [(n, i, str(t["name"]), bool(t["on"])) for n, s in enumerate(json.loads(_read(text))) for i, t in enumerate(s["toggles"])]
    except (KeyError, TypeError):
        return []


def _read(text: str) -> str:
    """The same text, with only what is one of these."""
    try:
        found = json.loads(text)
        return json.dumps([s for s in found if isinstance(s, dict) and all(k in s for k in ("of", "rest", "parts", "keys", "toggles"))])
    except (TypeError, ValueError):
        return "[]"


def holder_of(ob):
    """The object that has the toggles of the avatar this is, or is part of; None when there are none, or it's another file's."""
    while ob is not None:
        if HELD in ob and ob.library is None:
            return ob
        ob = ob.parent
    return None


def switch(holder, which: int, toggle: int, on: bool) -> None:
    """Turn one of them on or off. One of a group (an outfit picker's, that's one setting of the avatar's) turns the others of it off."""
    group = held(holder)[which]["toggles"][toggle].get("group")
    if on and isinstance(group, str) and group:
        for n, other in enumerate(held(holder)[which]["toggles"]):
            if n != toggle and other.get("group") == group and other.get("on"):
                _switch(holder, which, n, False)
    _switch(holder, which, toggle, on)


def _switch(holder, which: int, toggle: int, on: bool) -> None:
    """Turn one of them on or off, by itself."""
    every = held(holder)
    said = every[which]
    about = said["toggles"][toggle]
    about["on"] = on
    holder[HELD] = json.dumps(every)
    here = [ob for ob in bpy.data.objects if ob.type == "MESH" and holder_of(ob) in (holder, None)]   # (not a copy's)
    parts = [[(ob[PART + s["of"]], ob) for ob in here if PART + s["of"] in ob] for s in every]   # (one you've duplicated is there twice)
    now = list(said["rest"])
    for t in said["toggles"]:
        for node, shown in t["shows"] if t["on"] else ():
            now[node] = shown
    mine, come = {node for node, _ in about["shows"]}, []
    for n, ob in parts[which]:
        needs, there = said["parts"][n]
        if mine & set(needs):
            shown = there and all(now[node] for node in needs)
            ob.hide_render = not shown
            try:
                come += [ob] if shown and particles.MARK in ob and ob.hide_get() else []
                ob.hide_set(not shown)
            except RuntimeError:   # (it isn't in this scene)
                pass
        for name in dict.fromkeys(name for part, name, _ in about["keys"] if part in (None, n)):
            if any(key == name for m, key, _ in said["keys"] if m == n):
                press([ob], name, _value(every, parts, ob, name))
    if come:
        particles.woken(bpy.context, come)


def _value(every: list[dict], parts: list[list], ob, name: str) -> float:
    """What a mesh's shape key is to be, by all the toggles here: as the last one that's on has it, or as it was before any."""
    was, lit = [], []
    for said, those in zip(every, parts):
        mine = {n for n, other in those if other == ob}
        was += [value for n, key, value in said["keys"] if key == name and n in mine]
        lit += [value for t in said["toggles"] if t["on"] for n, key, value in t["keys"] if key == name and (mine if n is None else n in mine)]
    return (lit[-1:] or was)[0]
