"""An avatar's toggles, as switches in Blender: what each shows, hides and does to shape keys, as it does in VRChat.

They're worked out as the prefab comes in (shared/toggles.py) and kept with the avatar in your file, on its armature, so they're there
when you open it again, with or without the download. Each part they're about is known by a mark on it, so you can call it what you like.
A switch only touches what it's about: the parts it shows or hides, and the shape keys it sets. What two of them set, on one avatar, is as
the last one that's on has it, and as it was before any when none is. But those of the avatar's own menu, with its animators kept with it
(on its armature too), work out what they do together, as VRChat does: what one changes can depend on another, and a slider has every
value between. What they move, turn or size is in moving.py, and what they do to materials in tinting.py.
"""
from __future__ import annotations

import json
import math
import uuid
from functools import lru_cache

import bpy

from . import loading, moving, particles, tinting
from .assembling import CUT, MASKED, mask, masked, press, trimmed
from .shared import animators, toggles as reading

HELD = "hoard_toggles"           # on an armature (or an outfit's first part): its toggles, as text
PART = "hoard_part_"             # on each part, with a prefab's mark after it: which of what that prefab's toggles are about it is
WORN = "hoard_worn_"             # on the same, with a prefab's mark and a number after it: a material its animators can put on
LIVE = "hoard_animators_"        # on the same's data (its armature), with a prefab's mark after it: its animators, kept as text (animators.Live)
UNMASKED = "hoard_unmasked"      # on the same: its meshes have no Masks, as you've asked (ALL), or you've taken some of them away yourself (SOME)
ALL, SOME = "all", "some"
MOST_NAMES = 2000                # of its menu's that do nothing here, kept to list
STEPS = (0.0, 0.25, 0.5, 0.75, 1.0)   # where the panel's buttons put a slider
_lives: dict[str, tuple[int, object]] = {}   # {a prefab's mark: (how long its kept animators are, as read)}


WRONG = (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError, ZeroDivisionError)   # what's kept isn't as it was kept


def keep(work, dressed, holder, others=(), maker=None) -> int:
    """Keep a prefab's toggles with its avatar. work: the Assembler that made it. others: the meshes of the avatar that was here, when it's
    put on one: its toggles may set their shape keys too. maker: what made its materials (materials.Maker), when they're Unity's. How many
    there are."""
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
    kept = getattr(dressed, "live", None)
    moves, moved, about = moving.plan(work, dressed, kept) if kept is not None else ({}, [], set())
    looks = tinting.plan(work, kept, which, mark, _keeper(holder), maker) if kept is not None else {}
    tinted = {(mesh, slot) for mesh, slot in looks.get("tints", ())}
    said = {"of": mark, "rest": [bool(v) for v in dressed.rest.values()], "parts": parts,
            "keys": [[which[ob], name, value] for (ob, name), value in work.rested.items() if ob in which],
            "toggles": [{"name": s.name, "on": s.on, **_begun(s), **({"group": s.group} if getattr(s, "group", "") else {}), "shows": [[nodes[node], bool(on)] for node, on in s.shows],
                         "keys": [[None if node is None else which[work.made[node]], name, value] for node, name, value in s.keys if node is None or node in work.made],
                         **_setting(s), **_cuts(s, work, which), **({"together": True} if getattr(s, "together", False) else {}),
                         **({"moves": True} if about & set(getattr(s, "moves", ())) else {}),
                         **({"tints": True} if any((which.get(work.made.get(node)), slot) in tinted for node, slot in getattr(s, "tints", ())) else {})}
                        for s in dressed.switches]}
    named = [t["name"] for t in said["toggles"]]
    said["toggles"] = [t for t in said["toggles"] if does_something(said, t)]
    if not said["toggles"]:
        return 0
    more = {**({"moves": moves} if moves else {}), **({"looks": looks} if looks else {})}
    text = _live(dressed, said, nodes, work, which, holder, mark, more)
    if not text and more:   # (too much to keep: without those)
        text, more = _live(dressed, said, nodes, work, which, holder, mark, {}), {}
        for t in said["toggles"]:
            t.pop("moves", None), t.pop("tints", None)
        for k in [k for k in _keeper(holder).keys() if k.startswith(tinting.PICTURE + mark)]:
            del _keeper(holder)[k]
    if text:
        _keeper(holder)[LIVE + mark] = text
    else:   # (one that only works with others on needs the animators to work it out)
        for t in said["toggles"]:   # (nor can a slider, or one that only changes materials, do anything without)
            for k in ("together", "cuts", "swaps"):
                t.pop(k, None)
        said["toggles"] = [t for t in said["toggles"] if not t.get("slider")]
        said.pop("live", None)
    said["toggles"] = [t for t in said["toggles"] if does_something(said, t)]
    if not said["toggles"]:
        return 0
    unseen = [*getattr(dressed, "beyond", ()), *(name for name in named if name not in {t["name"] for t in said["toggles"]})]
    if unseen:
        said["beyond"], said["unseen"] = len(unseen), [name[:200] for name in unseen[:MOST_NAMES]]
    holder[HELD] = json.dumps([*held(holder), said])
    for ob, n in which.items():
        ob[PART + mark] = n
    if more:
        if moves:
            moving.begun(moves, moved, mark)
        _more(holder, said, [(n, ob) for ob, n in which.items()], (_animated(holder, said) or ({}, {}, {}, {}))[2])
    return len(said["toggles"])


def _begun(switch) -> dict:
    """How a toggle begins, kept with it ("begins": whether it's on, or where a slider is), and what it does to the others: "tags" (of those with
    one in common, only one is on), "last" (it goes on when the last of those goes off), "also" ({another setting: what it sets it to}) and
    "others" ([[a shape key, its value]]: of an avatar's own meshes, when it's an outfit's)."""
    setting = getattr(switch, "setting", None)
    begins = float(setting[1]) if setting and getattr(switch, "slider", False) else bool(switch.on)
    held = {"tags": list(getattr(switch, "tags", ())), "last": bool(getattr(switch, "last", False)), "also": dict(getattr(switch, "also", {})),
            "others": [[name, float(value)] for name, value in getattr(switch, "others", ())]}
    return {"begins": begins, **{k: v for k, v in held.items() if v}}


def _more(holder, said: dict, parts: list, told: dict) -> None:
    """Have what a prefab's animators move, and the materials they tell something, be as they have them now. parts: [(which mesh, one of it)].
    told: {which mesh: {a setting of its materials: its value}}."""
    live, mark = _unpacked(holder, said), str(said.get("of", ""))
    if live is None or not live.more:
        return
    try:
        if live.more.get("moves"):
            moving.settle(live.more["moves"], moving.moved_by(live.more["moves"], live, _state(said, live)), moving.things_of(holder, holder_of), mark)
    except WRONG:
        pass
    try:
        if live.more.get("looks"):
            tinting.settle(live.more["looks"], told, parts, mark, _keeper(holder))
    except WRONG:
        pass


def _cuts(switch, work, which: dict) -> dict:
    """The tiles a toggle has a mesh's material leave out, kept with it: {"cuts": [[which mesh, which of its materials, [[across, up]]]]}; and
    whether it puts another material on one ("swaps")."""
    cuts = [[which[work.made[node]], int(slot), [list(t) for t in tiles]] for node, slot, tiles in getattr(switch, "cuts", ())
            if node in work.made and work.made[node] in which]
    worn = any(node in work.made and work.made[node] in which for node, _slot, _to in getattr(switch, "swaps", ()))
    return {**({"cuts": cuts} if cuts else {}), **({"swaps": True} if worn else {})}


def _setting(switch) -> dict:
    """What a toggle of the avatar's menu sets, kept with it: {"set": [its setting, its value, whose], "slider": whether it is one}."""
    setting = getattr(switch, "setting", None)
    if not setting:
        return {}
    param, value, whose = setting
    low = float(getattr(switch, "low", 0.0))
    return {"set": [str(param), float(value), int(whose)], **({"slider": True, "value": float(value), **({"low": low} if low else {})}
                                                              if getattr(switch, "slider", False) else {})}


def _live(dressed, said: dict, nodes: dict, work, which: dict, holder, mark: str, more: dict) -> str:
    """The avatar's animators, as text to keep, when it has some its toggles set (or "", with too much to keep): and in said, where what they
    set is here ("live": {"state": its settings as they are now ("now": files from before 0.13 have them as it begins), "begun": as it begins, "shows": [[which animator, a path, which part, shown with none of them]],
    "keys": [[the same, which mesh, a shape key, its value with none of them]], "tiles" and "meshes": a mesh's materials that leave tiles
    out, "sizes": {which part: how big it is}, "settings": [[which mesh, a setting of its materials, its value with none of them]], "worn": [[which mesh, which of its materials, [[a GUID, a number, where Blender's is kept], ...]]], the first as it is before
    them}). The materials they can put on are kept on holder's data too, so they stay in the file while they're on nothing. more: what
    moving.py and tinting.py need, that's kept in the text."""
    kept = getattr(dressed, "live", None)
    if kept is None or not any("set" in t for t in said["toggles"]):
        return ""
    kept.live.more = more
    text = kept.live.pack()
    if not text:
        return ""
    tilings, worn, held = getattr(kept, "tilings", {}), [], 0
    told = {*tilings, *getattr(kept, "worn", {}), *(getattr(kept, "tinted", {}) if more.get("looks") else ())}   # (what's a mesh its animators tell things)
    for node, slots in getattr(kept, "worn", {}).items():
        if node not in work.made or work.made[node] not in which or work.material is None:
            continue
        for slot, refs in slots.items():
            those = []
            for ref in refs:
                made = work.material(tuple(ref)) if ref else None
                if made is None:
                    those = []
                    break
                name = f"{WORN}{mark}_{held}"
                _keeper(holder)[name], held = made, held + 1
                those.append([str(ref[0]), int(ref[1]), name])
            if len(those) > 1:
                worn.append([which[work.made[node]], int(slot), those])
    said["live"] = {"now": True, "state": {str(k): v for k, v in kept.state.items()}, "begun": {str(k): dict(v) for k, v in kept.state.items()},
                    "sizes": {str(nodes[node]): [float(v) for v in node.size] for node in kept.shown if node in nodes and any(abs(v - 1) > 1e-6 for v in node.size)},
                    "settings": [[which[work.made[node]], name, float(value)] for (node, name), value in getattr(kept, "settings", {}).items()
                                 if node in work.made and work.made[node] in which],
                    "tiles": [[which[work.made[node]], t] for node, held in tilings.items() if node in work.made and work.made[node] in which for t in held],
                    "meshes": [[n, path, which[work.made[node]]] for (n, path), node in kept.where.items() if node in told
                               and node in work.made and work.made[node] in which],
                    "worn": worn,
                    "shows": [[n, path, nodes[node], bool(kept.shown[node])] for (n, path), node in kept.where.items() if node in nodes and node in kept.shown],
                    "keys": [[n, path, which[work.made[node]], name, float(value)] for (n, path), node in kept.where.items() if node in work.made
                             and work.made[node] in which for (part, name), value in kept.keys.items() if part is node]}
    return text


def does_something(said: dict, toggle: dict) -> bool:
    """Is any part or shape key here what this toggle is about? (One for a sound or a light isn't.)"""
    about = {n for n, _ in toggle["shows"]}
    named = {name for _, name, _ in said["keys"]}
    return any(about & set(needs) for needs, _ in said["parts"]) or any(name in named for _, name, _ in toggle["keys"]) or \
        any(name in named for name, _ in toggle.get("others", ())) or \
        any(toggle.get(k) for k in ("cuts", "swaps", "together", "moves", "tints"))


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
    """Which of them are sliders: {(which prefab's, which toggle): where it is, 0 to 1 of the way from its least (0, or -1 for a two-axis
    puppet's) to 1}."""
    try:
        return {(n, i): min(max((float(t["value"]) - _low(t)) / (1 - _low(t)), 0.0), 1.0) for n, s in enumerate(json.loads(_read(text)))
                for i, t in enumerate(s["toggles"]) if t.get("slider") and math.isfinite(float(t["value"]))}
    except (KeyError, TypeError, ValueError):
        return {}


@lru_cache(maxsize=8)
def lows(text: str) -> dict[tuple[int, int], float]:
    """The sliders that go below 0: {(which prefab's, which toggle): their least}."""
    try:
        return {(n, i): _low(t) for n, s in enumerate(json.loads(_read(text))) for i, t in enumerate(s["toggles"]) if t.get("slider") and _low(t)}
    except (KeyError, TypeError):
        return {}


@lru_cache(maxsize=8)
def beyond(text: str) -> int:
    """How many of its menu's toggles and sliders do nothing you'd see in Blender, so they aren't among these."""
    try:
        return sum(int(s.get("beyond") or 0) for s in json.loads(_read(text)))
    except (TypeError, ValueError):
        return 0


@lru_cache(maxsize=8)
def unseen(text: str) -> list[tuple[int, str]]:
    """Those: [(which prefab's, its name)]."""
    try:
        return [(n, str(name)) for n, s in enumerate(json.loads(_read(text))) for name in s.get("unseen") or ()]
    except (KeyError, TypeError):
        return []


@lru_cache(maxsize=8)
def begins(text: str) -> dict[tuple[int, int], float]:
    """How they begin, as the avatar does: {(which prefab's, which toggle): 1 for on, 0 for off, or where a slider is, as sliders() has it}.
    Those kept before Hoard for Blender 0.14 aren't in it."""
    try:
        return {(n, i): min(max((float(t["begins"]) - _low(t)) / (1 - _low(t)), 0.0), 1.0) if t.get("slider") else float(bool(t["begins"]))
                for n, s in enumerate(json.loads(_read(text))) for i, t in enumerate(s["toggles"]) if "begins" in t}
    except (KeyError, TypeError, ValueError):
        return {}


class Menu:
    """One of an avatar's menus: name, place (where it is: (which prefab's, "Clothing/Tops")), items ([(which toggle, its name, whether it's on)]),
    menus (those in it), unseen (the names of what's in it that does nothing here), count (how many toggles are in it and in those) and on (how many are on)."""

    def __init__(self, name: str, place: tuple[int, str]):
        self.name, self.place = name, place
        self.items: list[tuple[int, str, bool]] = []
        self.menus: dict[str, Menu] = {}
        self.unseen: list[str] = []
        self.count = self.on = self.hidden = 0

    def within(self, path: str) -> Menu:
        """The menu at a path in this one, made when it isn't there."""
        menu = self
        for name in path.split("/") if path else ():
            if name not in menu.menus:
                menu.menus[name] = Menu(name, (menu.place[0], f"{menu.place[1]}/{name}" if menu.place[1] else name))
            menu = menu.menus[name]
        return menu

    def total(self) -> None:
        """Count what's in it."""
        for menu in self.menus.values():
            menu.total()
        self.count = len(self.items) + sum(m.count for m in self.menus.values())
        self.on = sum(on for *_, on in self.items) + sum(m.on for m in self.menus.values())
        self.hidden = len(self.unseen) + sum(m.hidden for m in self.menus.values())


@lru_cache(maxsize=8)
def menus(text: str) -> list[Menu]:
    """The menu each prefab brought, with its submenus: as the avatar has them in VRChat."""
    tops: dict[int, Menu] = {}
    for n, i, name, on in listed(text):
        within, _, own = name.rpartition("/")
        tops.setdefault(n, Menu("", (n, ""))).within(within).items.append((i, own, on))
    for n, name in unseen(text):
        within, _, own = name.rpartition("/")
        tops.setdefault(n, Menu("", (n, ""))).within(within).unseen.append(own)
    for top in tops.values():
        top.total()
    return [tops[n] for n in sorted(tops)]


def _low(toggle: dict) -> float:
    """A slider's least: 0, or -1 for a two-axis puppet's."""
    try:
        return -1.0 if float(toggle.get("low", 0.0)) < 0 else 0.0
    except (TypeError, ValueError):
        return 0.0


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


@loading.brings_out
def switch(holder, which: int, toggle: int, on: bool, value: float | None = None) -> None:
    """Turn one of them on or off, or put a slider at value (0 to 1 of the way from its least to 1). One of a group (an outfit picker's,
    that's one setting of the avatar's) turns the others of it off, and so does one that VRCFury has only one of on at a time."""
    those = held(holder)[which]["toggles"]
    about = those[toggle]
    on = bool(value) if value is not None and about.get("slider") else on
    tags = set(map(str, about.get("tags") or ()))
    with_it = [n for n, t in enumerate(those) if n != toggle and tags & set(map(str, t.get("tags") or ()))]
    for n in with_it if on else ():
        if those[n]["on"]:
            _press(holder, which, n, False)
    _press(holder, which, toggle, on, value)
    if with_it and not on and not any(those[n]["on"] for n in with_it):
        last = next((n for n in with_it if those[n].get("last")), None)
        if last is not None:
            _press(holder, which, last, True)


@loading.brings_out
def reset(holder) -> None:
    """Put every one of them back as it is when the avatar begins: what its animators go by at once, and then the others."""
    every = held(holder)
    for which, said in enumerate(every):
        live = _unpacked(holder, said)
        begun = said["live"].get("begun") if live is not None and isinstance(said.get("live"), dict) else None
        if not isinstance(begun, dict):
            continue
        try:
            said["live"].update({"now": True, "state": {str(k): dict(v) for k, v in begun.items()}})
            _is_now(said, live, _state(said, live))
        except WRONG:
            continue
        holder[HELD] = json.dumps(every)
        _settle(holder, every, which)
    text = str(holder.get(HELD))
    first, now, at = begins(text), {(n, i): on for n, i, _, on in listed(text)}, sliders(text)
    changed = [k for k, v in first.items() if (abs(at[k] - v) > 1e-3 if k in at else now.get(k) != bool(v))]
    for k in sorted(changed, key=lambda k: first[k]):   # (what's to be off first: one of an outfit picker's can take the others with it)
        _press(holder, *k, bool(first[k]), first[k] if k in at else None)


def _press(holder, which: int, toggle: int, on: bool, value: float | None = None) -> None:
    """switch(), without those that VRCFury turns off with it."""
    every = held(holder)
    said = every[which]
    about, live = said["toggles"][toggle], _unpacked(holder, said)
    if live is not None and about in _settable(said):   # (what it sets is one value, however many of them set it too)
        param, one, whose = about["set"]
        low = _low(about)
        to = low + min(max(float(value if value is not None else 1.0 if on else 0.0), 0.0), 1.0) * (1 - low) if about.get("slider") else float(one) if on else 0.0
        try:
            state = _state(said, live)
            live.set(state, str(param), to, int(whose))
            told = {(live.place(str(param), int(whose)), str(param))}
            for other, then in (about.get("also") or {}).items():
                live.set(state, str(other), float(then) if on else 0.0, 0)
                told.add((0, str(other)))
            said["live"].update({"now": True, "state": {str(k): v for k, v in state.items()}})
            _is_now(said, live, state, told)
        except WRONG:
            return
        holder[HELD] = json.dumps(every)
        _settle(holder, every, which)
        return
    group = about.get("group")
    same = [n for n, other in enumerate(said["toggles"]) if n != toggle and "set" in about and other.get("set") == about["set"]]   # (one that's there twice)
    if on and isinstance(group, str) and group:
        for n, other in enumerate(said["toggles"]):
            if n != toggle and n not in same and other.get("group") == group and other.get("on"):
                _switch(holder, which, n, False)
    for n in (toggle, *same):
        _switch(holder, which, n, on)


def _is_now(said: dict, live, state: dict, told: set | None = None) -> None:
    """Have each toggle that sets one of its animators' settings say whether it's on, and each slider where it is. told: only those that set one
    of these [(whose, a setting)]."""
    for t in _settable(said):
        param, one, whose = str(t["set"][0]), float(t["set"][1]), int(t["set"][2])
        if told is None or (live.place(param, whose), param) in told:
            is_now = live.value(state, param, whose)
            if t.get("slider"):
                t["value"] = min(max(is_now, _low(t)), 1.0)
            t["on"] = abs(t["value"]) > 1e-6 if t.get("slider") else abs(is_now - one) < 1e-3


def _switch(holder, which: int, toggle: int, on: bool) -> None:
    """Turn one of them on or off, by itself."""
    every = held(holder)
    said = every[which]
    about = said["toggles"][toggle]
    about["on"] = on
    holder[HELD] = json.dumps(every)
    lives = [_animated(holder, s) for s in every]
    parts = _parts(holder, every)
    now = _now(said, lives[which])
    mine, come = {node for node, _ in about["shows"]}, []
    for n, ob in parts[which]:
        needs, there = said["parts"][n]
        if mine & set(needs) and _show(ob, there and all(now[node] for node in needs)):
            come.append(ob)
        for name in dict.fromkeys(name for part, name, _ in about["keys"] if part in (None, n)):
            if any(key == name for m, key, _ in said["keys"] if m == n):
                press([ob], name, _value(every, parts, lives, ob, name))
    _woken(come)


def _parts(holder, every: list[dict]) -> list[list]:
    """For each prefab's toggles: [(which of its parts, a mesh of it)]."""
    here = [ob for ob in bpy.data.objects if ob.type == "MESH" and holder_of(ob) in (holder, None)]   # (not a copy's)
    return [[(ob[PART + s["of"]], ob) for ob in here if PART + s["of"] in ob] for s in every]   # (one you've duplicated is there twice)


def _show(ob, shown: bool) -> bool:
    """Show a part, or hide it: whether it's particles, and hidden until now (they're to be woken then)."""
    ob.hide_render = not shown
    try:
        come = shown and particles.MARK in ob and ob.hide_get()
        ob.hide_set(not shown)
    except RuntimeError:   # (it isn't in this scene)
        return False
    return come


def _woken(systems: list) -> None:
    """Have the particles of systems that now show be where they should be: those that play once do so now, as they do in Unity when they're switched on."""
    for ob in systems:
        if ob[particles.MARK] == "once":
            particles.play(bpy.context, ob)
    if systems:
        particles.woken(bpy.context, systems)


def _now(said: dict, live) -> list[bool]:
    """Whether each of what a prefab's toggles are about shows, by them all."""
    now = list(said["rest"])
    for node, shown in live[0].items() if live is not None else ():
        if 0 <= node < len(now):
            now[node] = shown
    for t in said["toggles"]:   # (VRCFury's own come after the animators, as they do in the avatar it builds)
        for node, shown in t["shows"] if t["on"] and (live is None or "set" not in t) else ():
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
    now, come = _now(said, live), []
    for n, ob in parts[which]:
        needs, there = said["parts"][n]
        if set(needs) & ({node for _, _, node, _ in said["live"]["shows"]} | {node for t in said["toggles"] for node, _ in t["shows"]}):
            come += [ob] if _show(ob, there and all(now[node] for node in needs)) else []
        for name in dict.fromkeys(name for m, name, _ in said["keys"] if m == n):
            press([ob], name, _value(every, parts, lives, ob, name))
        tiles = [t for m, t in said["live"].get("tiles", ()) if m == n]
        if tiles:
            _cut(holder, ob, tiles, live[2].get(n, {}))
        for m, slot, those in said["live"].get("worn", ()):
            if m == n:
                _wear(holder, ob, slot, those, live[3].get((n, slot)))
    _more(holder, said, parts[which], live[2])
    _woken(come)
    return True


def _cut(holder, ob, tiles: list, told: dict) -> None:
    """Leave out the tiles of a mesh its materials leave out, as its animators tell them now."""
    try:
        cut = [(int(t["slot"]), int(t["uv"]), reading.cut_of(t, {**{str(k): float(v) for k, v in t["given"].items()}, **told})) for t in tiles]
    except (KeyError, TypeError, ValueError, AttributeError):
        return
    if masked(ob) is False and holder.get(UNMASKED) != ALL:
        holder[UNMASKED] = SOME
    if masked(ob) is False and MASKED not in ob.vertex_groups:
        return
    if ob.data.users > 1 and (any(gone for *_, gone in cut) or ob.vertex_groups.get(MASKED)):   # (what's left out is noted in the mesh: not another's)
        ob.data = ob.data.copy()
    trimmed(ob, cut, masks=holder.get(UNMASKED) != ALL)


@lru_cache(maxsize=8)
def cuts(text: str) -> bool:
    """Do any of them leave out part of a mesh?"""
    try:
        return any(s["live"].get("tiles") for s in json.loads(_read(text)) if "live" in s)
    except (KeyError, TypeError, AttributeError):
        return False


def _cut_ones(holder) -> list:
    """The meshes of an avatar that have a Mask, or have had one; those you've taken off it too, as its toggles still go for them."""
    apart = {ob for parts in _parts(holder, held(holder)) for _, ob in parts}
    return [ob for ob in bpy.data.objects if ob.type == "MESH" and ob.library is None and ob.override_library is None and (holder_of(ob) == holder or ob in apart) and masked(ob) is not None]


def unmask(holder) -> None:
    """Take the Masks of an avatar's meshes away, and give them none from now on, so that they can be worked on as they are. Its toggles do all else."""
    holder[UNMASKED] = ALL
    for ob in _cut_ones(holder):
        held = ob.modifiers.get(MASKED)
        if held is not None:
            ob.modifiers.remove(held)
        ob[CUT] = True


def still_unmasked(avatar) -> None:
    """An outfit it has just put on has no Masks either, when you've asked for none."""
    holder = holder_of(avatar)
    if holder is not None and holder.get(UNMASKED) == ALL:
        unmask(holder)


def mask_again(holder) -> None:
    """Have them back, with what the toggles leave out now, and those you've taken away yourself."""
    holder.pop(UNMASKED, None)
    for ob in _cut_ones(holder):
        if masked(ob) is False:
            if MASKED in ob.vertex_groups:
                mask(ob)
            else:   # (you've taken that away too: it's worked out again)
                del ob[CUT]
    every = held(holder)
    for said, parts in zip(every, _parts(holder, every)):
        live = _animated(holder, said) if said.get("live", {}).get("tiles") else None
        for n, ob in parts if live is not None else ():
            tiles = [t for m, t in said["live"]["tiles"] if m == n]
            if tiles:
                _cut(holder, ob, tiles, live[2].get(n, {}))


def _wear(holder, ob, slot, those: list, to) -> None:
    """Put on one of a mesh's slots the material its animators put there now, or the one it has before them. One you've put on it stays."""
    try:
        name = next((k for g, number, k in those[1:] if to is not None and (g, number) == to), those[0][2])
        made, now = _keeper(holder).get(name), tinting.own(ob, int(slot))
        if isinstance(made, bpy.types.Material) and now != made and now in [_keeper(holder).get(k) for *_, k in those]:
            tinting.put_on(ob, int(slot), made)
    except (TypeError, ValueError, IndexError, AttributeError):
        pass


def _settable(said: dict) -> list[dict]:
    """The toggles that set one of the avatar's settings."""
    return [t for t in said["toggles"] if isinstance(t.get("set"), list) and len(t["set"]) == 3]


def _state(said: dict, live) -> dict:
    """An avatar's settings, as its toggles and sliders have them now: {whose: {a setting: its value}}."""
    state, toggles = {int(k): {str(p): float(v) for p, v in d.items()} for k, d in said["live"]["state"].items()}, _settable(said)
    if said["live"].get("now"):
        return state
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
    return state


def _animated(holder, said: dict):
    """What a prefab's animators set, with its toggles as they are now: ({which part: shown}, {(which mesh, a shape key): its value},
    {which mesh: {a property its materials are told: its value}}, {(which mesh, which of its materials): the one they put on (a GUID, a
    number)}); or None, when they aren't kept with it."""
    kept = said.get("live")
    live = _unpacked(holder, said)
    if not isinstance(kept, dict) or live is None:
        return None
    try:
        state, toggles = _state(said, live), _settable(said)
        shows = {(int(n), str(path)): (int(node), bool(plain)) for n, path, node, plain in kept["shows"]}
        meshes: dict[tuple[int, str], list[int]] = {}
        plain_keys: dict[tuple[int, str], float] = {}
        for n, path, mesh, name, value in kept["keys"]:
            meshes.setdefault((int(n), str(path)), []).append(int(mesh))
            plain_keys[(int(mesh), str(name))] = float(value)
        for n, path, mesh in kept.get("meshes", ()):
            if int(mesh) not in meshes.setdefault((int(n), str(path)), []):
                meshes[(int(n), str(path))].append(int(mesh))
        where = lambda n, path: (shows[(n, path)][0] if (n, path) in shows else None, (n, path) if (n, path) in meshes else None)   # noqa: E731
        plain = {node: shown for node, shown in shows.values()}
        props, swaps = {}, {}
        sizes = {int(node): tuple(float(v) for v in size) for node, size in kept.get("sizes", {}).items()}
        settings = {(int(mesh), str(name)): float(value) for mesh, name, value in kept.get("settings", ())}
        first = lambda held, part, name: next((held[(m, name)] for m in meshes[part] if (m, name) in held), 0.0)   # noqa: E731
        seen, keyed = live.seen(state, where, lambda node: plain.get(node, True), lambda part, name: first(plain_keys, part, name),
                                lambda node: sizes.get(node, (1.0, 1.0, 1.0)), props, swaps, lambda part, name: first(settings, part, name))
    except (KeyError, TypeError, ValueError, AttributeError):
        return None
    out, told, put = {}, {}, {}
    for (part, name), value in keyed.items():
        for mesh in meshes.get(part, ()):
            out[(mesh, name)] = value
    for (part, name), value in props.items():
        for mesh in meshes.get(part, ()):
            told.setdefault(mesh, {})[name] = value
    for (part, slot), to in swaps.items():
        for mesh in meshes.get(part, ()):
            put[(mesh, slot)] = (str(to[0]), int(to[1]))
    # (what one of its menu's is about, that its animators say nothing of as they are now, is as it is with none of them: not as the avatar begins)
    named = {key for t in toggles for _, key, _ in t["keys"]}
    for (mesh, name), value in plain_keys.items():
        if name in named:
            out.setdefault((mesh, name), value)
    for node in {node for t in toggles for node, _ in t["shows"]} & set(plain):
        seen.setdefault(node, plain[node])
    return seen, out, told, put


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
        if live is None or not any((n, name) in live[1] for n in mine):   # (what an outfit's set on the avatar it's on, that its animators don't know of)
            lit += [value * (float(t["value"]) if t.get("slider") else 1.0) for t in said["toggles"] if t["on"] and mine for key, value in t.get("others") or () if key == name]
    return (lit[-1:] or was)[0]
