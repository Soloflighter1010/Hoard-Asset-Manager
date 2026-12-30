"""An avatar's toggles, as switches in Blender: what each shows, hides and does to shape keys, as it does in VRChat.

They're worked out as the prefab comes in (shared/toggles.py) and kept with the avatar in your file, on its armature, so they're there
when you open it again, with or without the download. Each part they're about is known by a mark on it, so you can call it what you like.
A switch only touches what it's about: the parts it shows or hides, and the shape keys it sets. What two of them set, on one avatar, is as
the last one that's on has it, and as it was before any when none is. But those of the avatar's own menu, with its animators kept with it
(on its armature too), work out what they do together, as VRChat does: what one changes can depend on another, and a slider has every
value between.
"""
from __future__ import annotations

import json
import math
import uuid
from functools import lru_cache

import bpy

from .assembling import press
from .shared import animators

HELD = "hoard_toggles"           # on an armature (or an outfit's first part): its toggles, as text
PART = "hoard_part_"             # on each part, with a prefab's mark after it: which of what that prefab's toggles are about it is
LIVE = "hoard_animators_"        # on the same's data (its armature), with a prefab's mark after it: its animators, kept as text (animators.Live)
STEPS = (0.0, 0.25, 0.5, 0.75, 1.0)   # where the panel's buttons put a slider
_lives: dict[str, tuple[int, object]] = {}   # {a prefab's mark: (how long its kept animators are, as read)}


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
                         "keys": [[None if node is None else which[work.made[node]], name, value] for node, name, value in s.keys if node is None or node in work.made],
                         **_setting(s)}
                        for s in dressed.switches]}
    said["toggles"] = [t for t in said["toggles"] if does_something(said, t)]
    if not said["toggles"]:
        return 0
    text = _live(dressed, said, nodes, work, which)
    if text:
        _keeper(holder)[LIVE + mark] = text
    holder[HELD] = json.dumps([*held(holder), said])
    for ob, n in which.items():
        ob[PART + mark] = n
    return len(said["toggles"])


def _setting(switch) -> dict:
    """What a toggle of the avatar's menu sets, kept with it: {"set": [its setting, its value, whose], "slider": whether it is one}."""
    setting = getattr(switch, "setting", None)
    if not setting:
        return {}
    param, value, whose = setting
    return {"set": [str(param), float(value), int(whose)], **({"slider": True, "value": float(value)} if getattr(switch, "slider", False) else {})}


def _live(dressed, said: dict, nodes: dict, work, which: dict) -> str:
    """The avatar's animators, as text to keep, when it has some its toggles set (or "", with too much to keep): and in said, where what they
    set is here ("live": {"state": its settings as it begins, "shows": [[which animator, a path, which part, shown with none of them]],
    "keys": [[the same, which mesh, a shape key, its value with none of them]]})."""
    kept = getattr(dressed, "live", None)
    if kept is None or not any("set" in t for t in said["toggles"]):
        return ""
    text = kept.live.pack()
    if not text:
        return ""
    said["live"] = {"state": {str(k): v for k, v in kept.state.items()},
                    "shows": [[n, path, nodes[node], bool(kept.shown[node])] for (n, path), node in kept.where.items() if node in nodes and node in kept.shown],
                    "keys": [[n, path, which[work.made[node]], name, float(value)] for (n, path), node in kept.where.items() if node in work.made
                             and work.made[node] in which for (part, name), value in kept.keys.items() if part is node]}
    return text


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


@lru_cache(maxsize=8)
def sliders(text: str) -> dict[tuple[int, int], float]:
    """Which of them are sliders: {(which prefab's, which toggle): where it is, 0 to 1}."""
    try:
        return {(n, i): min(max(float(t["value"]), 0.0), 1.0) for n, s in enumerate(json.loads(_read(text))) for i, t in enumerate(s["toggles"])
                if t.get("slider") and math.isfinite(float(t["value"]))}
    except (KeyError, TypeError, ValueError):
        return {}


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


def switch(holder, which: int, toggle: int, on: bool, value: float | None = None) -> None:
    """Turn one of them on or off, or put a slider at value (0 to 1). One of a group (an outfit picker's, that's one setting of the
    avatar's) turns the others of it off."""
    every = held(holder)
    about = every[which]["toggles"][toggle]
    if about.get("slider"):
        about["value"] = min(max(float(value if value is not None else 1.0 if on else 0.0), 0.0), 1.0)
        about["on"] = about["value"] > 0
        holder[HELD] = json.dumps(every)
        _settle(holder, every, which)
        return
    group = about.get("group")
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
    if "set" in about and _settle(holder, every, which):
        return
    lives = [_animated(holder, s) for s in every]
    parts = _parts(holder, every)
    now = _now(said, lives[which])
    mine = {node for node, _ in about["shows"]}
    for n, ob in parts[which]:
        needs, there = said["parts"][n]
        if mine & set(needs):
            _show(ob, there and all(now[node] for node in needs))
        for name in dict.fromkeys(name for part, name, _ in about["keys"] if part in (None, n)):
            if any(key == name for m, key, _ in said["keys"] if m == n):
                press([ob], name, _value(every, parts, lives, ob, name))


def _parts(holder, every: list[dict]) -> list[list]:
    """For each prefab's toggles: [(which of its parts, a mesh of it)]."""
    here = [ob for ob in bpy.data.objects if ob.type == "MESH" and holder_of(ob) in (holder, None)]   # (not a copy's)
    return [[(ob[PART + s["of"]], ob) for ob in here if PART + s["of"] in ob] for s in every]   # (one you've duplicated is there twice)


def _show(ob, shown: bool) -> None:
    """Show a part, or hide it."""
    ob.hide_render = not shown
    try:
        ob.hide_set(not shown)
    except RuntimeError:   # (it isn't in this scene)
        pass


def _now(said: dict, live) -> list[bool]:
    """Whether each of what a prefab's toggles are about shows, by them all."""
    now = list(said["rest"])
    for t in said["toggles"]:
        for node, shown in t["shows"] if t["on"] and (live is None or "set" not in t) else ():
            now[node] = shown
    if live is not None:
        for node, shown in live[0].items():
            if 0 <= node < len(now):
                now[node] = shown
    return now


def _settle(holder, every: list[dict], which: int) -> bool:
    """Work out again what all of a prefab's toggles do together, by its animators kept with it, and show it: whether they were there."""
    said = every[which]
    live = _animated(holder, said)
    if live is None:
        return False
    parts = _parts(holder, every)
    lives = [live if n == which else _animated(holder, s) for n, s in enumerate(every)]
    now = _now(said, live)
    for n, ob in parts[which]:
        needs, there = said["parts"][n]
        if set(needs) & ({node for _, _, node, _ in said["live"]["shows"]} | {node for t in said["toggles"] for node, _ in t["shows"]}):
            _show(ob, there and all(now[node] for node in needs))
        for name in dict.fromkeys(name for m, name, _ in said["keys"] if m == n):
            press([ob], name, _value(every, parts, lives, ob, name))
    return True


def _animated(holder, said: dict):
    """What a prefab's animators set, with its toggles as they are now: ({which part: shown}, {(which mesh, a shape key): its value}); or
    None, when they aren't kept with it."""
    kept = said.get("live")
    live = _unpacked(holder, said)
    if not isinstance(kept, dict) or live is None:
        return None
    try:
        state = {int(k): {str(p): float(v) for p, v in d.items()} for k, d in kept["state"].items()}
        toggles = [t for t in said["toggles"] if isinstance(t.get("set"), list) and len(t["set"]) == 3]
        for t in toggles:   # (off first: an outfit picker's that's on sets the setting they share)
            param, value, whose = t["set"]
            if t.get("slider"):
                live.set(state, str(param), float(t["value"]), int(whose))
            elif not t["on"] and abs(live.value(state, str(param), int(whose)) - float(value)) < 1e-3:
                live.set(state, str(param), 0.0, int(whose))
        for t in toggles:
            param, value, whose = t["set"]
            if t["on"] and not t.get("slider"):
                live.set(state, str(param), float(value), int(whose))
        shows = {(int(n), str(path)): (int(node), bool(plain)) for n, path, node, plain in kept["shows"]}
        meshes: dict[tuple[int, str], list[int]] = {}
        plain_keys: dict[tuple[int, str], float] = {}
        for n, path, mesh, name, value in kept["keys"]:
            meshes.setdefault((int(n), str(path)), []).append(int(mesh))
            plain_keys[(int(mesh), str(name))] = float(value)
        where = lambda n, path: (shows[(n, path)][0] if (n, path) in shows else None, (n, path) if (n, path) in meshes else None)   # noqa: E731
        plain = {node: shown for node, shown in shows.values()}
        seen, keyed = live.seen(state, where, lambda node: plain.get(node, True),
                                lambda part, name: next((plain_keys[(m, name)] for m in meshes[part] if (m, name) in plain_keys), 0.0))
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    out = {}
    for (part, name), value in keyed.items():
        for mesh in meshes.get(part, ()):
            out[(mesh, name)] = value
    return seen, out


def _keeper(holder):
    """Where its animators are kept: on its data, that a toggle doesn't change, so undoing one doesn't keep them again; or on it."""
    data = getattr(holder, "data", None)
    return data if data is not None and getattr(data, "library", None) is None else holder


def _unpacked(holder, said: dict):
    """A prefab's animators, kept with it, as read: once, while it's the same."""
    mark = str(said.get("of", ""))
    text = _keeper(holder).get(LIVE + mark)
    if not isinstance(text, str) or not text:
        return None
    was = _lives.get(mark)
    if was is None or was[0] != len(text):
        _lives[mark] = was = (len(text), animators.Live.unpack(text))
    return was[1]


def _value(every: list[dict], parts: list[list], lives: list, ob, name: str) -> float:
    """What a mesh's shape key is to be, by all the toggles here: as the last one that's on has it, or as it was before any. Where a
    prefab's animators are kept with it, they say what its menu's toggles do, together."""
    was, lit = [], []
    for said, those, live in zip(every, parts, lives):
        mine = {n for n, other in those if other == ob}
        was += [value for n, key, value in said["keys"] if key == name and n in mine]
        if live is not None:
            lit += [live[1][(n, name)] for n in sorted(mine) if (n, name) in live[1]]
        lit += [value for t in said["toggles"] if t["on"] and (live is None or "set" not in t)
                for n, key, value in t["keys"] if key == name and (mine if n is None else n in mine)]
    return (lit[-1:] or was)[0]
