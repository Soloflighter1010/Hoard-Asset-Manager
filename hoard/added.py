"""What VRCFury's toggles and Modular Avatar's menu items do to an avatar, as animators of Unity's own kind.

Both make their part of an avatar's menu as the avatar is built: until then a toggle is a list of what it does (switch an
object, move a shape key, set a material's glow, play an animation), beside the avatar's own animators. Read() turns each into a
small animator of its own, as those tools do, so that toggles.py can follow it as it does the others: its sliders, its
materials, and what several of them do together. Plain Python, shared with Hoard for Blender.
"""
from __future__ import annotations

import json
import re

from . import animators, unitymaterials
from .animators import TRANSFORM, dicts, pointer, text
from .unityyaml import num, whole

OBJECT, RENDERER, SKINNED = 1, 23, 137    # Unity's numbers for what an animation sets something of
A_BIT = 1e-3                     # as good as nothing, on a slider that switches something on past its start
ON, SLIDES, PAGES = "on", "slides", "pages"
_SAFE = re.compile(r"[^A-Za-z0-9 _./()-]")
_DOES = {"AnimationClipAction", "MaterialPropertyAction", "MaterialAction", "ScaleAction", "PoiyomiUVTileAction", "FlipBookBuilderAction"}   # (the rest, toggles.py does by itself)
BUTTON, TOGGLE, SUBMENU, TWO_AXIS, FOUR_AXIS, RADIAL = 101, 102, 103, 201, 202, 203   # VRChat's kinds of menu controls
MAX_DEEP = 40                    # menus in menus (VRChat has no limit: this only stops a file that goes round and round)
MAX_ITEMS = 2000                 # of a menu, with all those in it


# ----------------------------------------------------------------------------- an animator, written

class Part:
    """One thing an animator does: when ([(a setting, [(a value of it, whether it's done there)])]: all of them, and between two values bit by
    bit), and what: an animation (clip: its GUID and number), or what it sets (sets: {(a path, what kind of thing, its field): a value} and
    swaps: {(a path, a field): (a material's GUID, its number)}). along: the setting that says how far through the animation it is."""

    def __init__(self, when: list, clip: tuple[str, int] | None = None, sets: dict | None = None, swaps: dict | None = None, along: str = ""):
        self.when, self.clip, self.sets, self.swaps, self.along = when, clip, sets or {}, swaps or {}, along


def _flow(value) -> str:
    """A value as Unity's text has it on one line. (A name's odd characters are written by number: a bracket in one isn't a bracket.)"""
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {_flow(v)}" for k, v in value.items()) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_flow(v) for v in value) + "]"
    if isinstance(value, str):
        return '"' + _SAFE.sub(lambda c: json.dumps(c[0], ensure_ascii=True)[1:-1] if ord(c[0]) > 0x7E else f"\\u{ord(c[0]):04x}", value) + '"'
    return repr(value)


def written(parts: list[Part]) -> bytes:
    """An animator that does all of these: a layer for each."""
    out, layers, number = ["%YAML 1.1"], [], [100]

    def thing(kind: int, name: str, fields: dict) -> int:
        """One object of it: its number."""
        number[0] += 1
        out.append(f"--- !u!{kind} &{number[0]}\n{name}:\n" + "\n".join(f"  {k}: {_flow(v)}" for k, v in fields.items()))
        return number[0]
    for part in parts:
        motion = {"fileID": part.clip[1], "guid": part.clip[0], "type": 2} if part.clip else {"fileID": thing(animators.CLIP, "AnimationClip", {
            "m_FloatCurves": [{"path": path, "classID": what, "attribute": field, "curve": {"m_Curve": [{"time": 0, "value": float(value)}]}}
                              for (path, what, field), value in part.sets.items()],
            "m_PPtrCurves": [{"path": path, "classID": RENDERER, "attribute": field, "curve": [{"time": 0, "value": {"fileID": to[1], "guid": to[0], "type": 2}}]}
                             for (path, field), to in part.swaps.items()]})}
        for param, line in part.when:
            motion = {"fileID": thing(animators.TREE, "BlendTree", {"m_BlendType": 0, "m_BlendParameter": param, "m_Childs": [
                {"m_Threshold": float(at), "m_Motion": motion if on else {"fileID": 0}} for at, on in line]})}
        state = thing(animators.STATE, "AnimatorState", {"m_WriteDefaultValues": 1, "m_Motion": motion, "m_TimeParameterActive": int(bool(part.along)), "m_TimeParameter": part.along})
        layers.append({"m_DefaultWeight": 1, "m_SyncedLayerIndex": -1, "m_StateMachine": {"fileID": thing(animators.MACHINE, "AnimatorStateMachine", {"m_DefaultState": {"fileID": state}})}})
    names = dict.fromkeys(name for part in parts for name in (*(param for param, _ in part.when), part.along) if name)
    thing(animators.CONTROLLER, "AnimatorController", {"m_AnimatorParameters": [{"m_Name": name, "m_Type": 1, "m_DefaultFloat": 0} for name in names], "m_AnimatorLayers": layers})
    return "\n".join(out).encode() + b"\n"


def when_on(slider: bool = False) -> list:
    """Done with a toggle on; or, for a slider's, bit by bit as it goes up."""
    return [(0, False), (1, True)] if not slider else [(0, False), (A_BIT, True), (1, True)]


def when_at(value: float, on: bool = True) -> list:
    """Done with a setting at one value (which of several outfits, say), or at any other (on: False)."""
    return [(value - 0.5 - A_BIT, not on), (value - 0.5, on), (value + 0.5 - A_BIT, on), (value + 0.5, not on)]


# ----------------------------------------------------------------------------- what one of them asks for

class Asked:
    """A toggle or a slider that VRCFury or Modular Avatar puts in the avatar's menu: name (its place in the menu), param (its setting), value
    (what it sets that to), kind (as VRChat numbers them), also ({another setting: what it's set to with this on}), tags (of those with one
    in common, only one is on), last (it's on when none of those is), and others ([(a shape key, 0 to 100)]: what it sets on the avatar an
    outfit goes on)."""

    def __init__(self, name: str, param: str, value: float, kind: int):
        self.name, self.param, self.value, self.kind = name, param, value, kind
        self.also: dict[str, float] = {}
        self.tags: tuple[str, ...] = ()
        self.last = False
        self.others: list[tuple[str, float]] = []


class Read:
    """All of them for one avatar. of: the work they're part of (toggles._Begins). asked: them; made: [(the node its paths begin at, its
    animator)]; taken: the VRCFury toggles among them, by what they're kept as (id()); called: {a path only these animators have: its node}."""

    def __init__(self, of):
        self.of = of
        self.asked: list[Asked] = []
        self.made: list[tuple[object, bytes]] = []
        self.taken: set[int] = set()
        self.called: dict[str, object] = {}
        self._paths: dict = {}
        self.reacts: set[int] = set()   # Modular Avatar's components that a menu item, or another of them, switches
        self._given: dict = {}          # {a node with a menu item on it: (its setting, its value)}
        for n, (c, data, share) in enumerate(of.toggles()):
            self.fury(n, c, data, share)
        self.modular()

    def path(self, node) -> str:
        """What a node is called in these animators."""
        if node not in self._paths:
            name = self._paths[node] = f"hoard:{len(self._paths)}"
            self.called[name] = node
        return self._paths[node]

    def add(self, base, parts: list[Part]) -> None:
        """An animator for these, if there are any."""
        if parts:
            self.made.append((base, written(parts)))

    # ------------------------------------------------------------------ VRCFury's

    def fury(self, n: int, c, data: dict, share: float) -> None:
        """One of its toggles, unless all it does is switch objects and set shape keys: toggles.py does that by itself."""
        does, slider = {kind for kind, _ in c.actions(data)}, text(data.get("slider")) == "1"
        flips = "FlipBookBuilderAction" in does
        shared = text(data.get("globalParam")).strip() if text(data.get("useGlobalParam")) == "1" else ""
        drives = [p.strip() for p in text(data.get("driveGlobalParam")).split(",") if p.strip()] if text(data.get("enableDriveGlobalParam")) == "1" else []
        if not (slider or shared or drives or does & _DOES):
            return
        slider = slider or flips
        self.taken.add(id(data))
        name = text(data.get("name")).strip("/ ") or c.node.name
        one = Asked(name, shared or f"hoard/{n}/{name}", 1.0, RADIAL if slider else BUTTON if text(data.get("holdButton")) == "1" else TOGGLE)
        one.also, (one.tags, one.last) = dict.fromkeys(drives, 1.0), tags_of(data)
        self.of.values.setdefault(one.param, share)
        self.asked.append(one)
        self.add(c.node, self.parts(c, data, one, SLIDES if slider else ON, text(data.get("sliderInactiveAtZero")) == "1"))

    def parts(self, c, data: dict, one: Asked, how: str, still: bool = False, page: list | None = None) -> list[Part]:
        """What one of its toggles does. how: ON, SLIDES or PAGES (only between two values of a slider: page). still: a slider that does nothing
        at all at 0."""
        out, slider, bits, all_or_nothing = [], how == SLIDES, {}, {}
        line = page if how == PAGES else when_on()
        for kind, said in c.actions(data):
            if kind == "AnimationClipAction":
                ref = asset(said.get("clip"))
                ref = (ref[0], ref[1] or 7400000)
                clip = self.of.reader.clip(*ref)
                if clip is not None:
                    played = slider and clip.length > 0
                    out.append(Part([(one.param, (when_on(True) if still else [(0, True), (1, True)]) if played else line)], clip=ref, along=one.param if played else ""))
            elif kind == "FlipBookBuilderAction" and how != PAGES:
                pages = dicts(said.get("pages")) or dicts(said.get("states"))
                for k, held in enumerate(pages):
                    low, high = k / len(pages), (k + 1) / len(pages)
                    between = [*([(low - A_BIT, False)] if k else []), (low, True), *([(high - 2 * A_BIT, True), (high - A_BIT, False)] if k + 1 < len(pages) else [(1, True)])]
                    out += self.parts(c, held if "state" in held else {"state": held}, one, PAGES, page=between)
            else:
                sets, swaps = self.does(kind, said, one)
                (all_or_nothing if kind == "ObjectToggleAction" else bits).setdefault("sets", {}).update(sets)
                bits.setdefault("swaps", {}).update(swaps)
        if bits.get("sets") or bits.get("swaps"):
            out.append(Part([(one.param, line)], sets=bits.get("sets"), swaps=bits.get("swaps")))
        if all_or_nothing.get("sets"):
            out.append(Part([(one.param, when_on(slider) if how != PAGES else line)], sets=all_or_nothing["sets"]))
        return out

    def does(self, kind: str, said: dict, one: Asked) -> tuple[dict, dict]:
        """({(a path, what kind of thing, its field): what it's set to}, {(a path, a field): a material}), of one of its actions."""
        of, sets, swaps = self.of, {}, {}
        if kind == "ObjectToggleAction":
            node, mode = of.named(said.get("obj")), whole(said.get("mode"))
            if node is not None:
                sets[(self.path(node), OBJECT, "m_IsActive")] = float(mode == 0 or mode == 2 and not of.out.shows.get(node, node.shows))
        elif kind == "BlendShapeAction" and said.get("blendShape"):
            name, value, every = text(said["blendShape"]), num(said.get("blendShapeValue"), 100.0), text(said.get("allRenderers", "1")) == "1"
            node = None if every else of.named(said.get("renderer"))
            sets.update({(self.path(n), SKINNED, "blendShape." + name): value for n in (of.within if every else [node]) if n is not None and n.mesh and name in of.shapes(n)})
            if every and of.top is None:
                one.others.append((name, value))
        elif kind == "PoiyomiUVTileAction":
            node, field = of.named(said.get("renderer")), tile_of(said)
            if node is not None:
                sets[(self.path(node), RENDERER, field)] = 0.0
        elif kind == "ScaleAction":
            node = of.named(said.get("obj"))
            if node is not None:
                sets.update({(self.path(node), TRANSFORM, f"{animators.SIZE}.{axis}"): was * num(said.get("scale"), 1.0) for axis, was in zip("xyz", node.size)})
        elif kind == "MaterialPropertyAction" and said.get("propertyName"):
            node = of.named(said.get("renderer2")) or of.named(said.get("renderer"))
            every = text(said.get("affectAllMeshes")) == "1"
            values = property_of(said)
            for n in [n for n in of.within if n.mesh] if every else [node] if node is not None and node.mesh else []:
                if not every or any(m is not None and any(unitymaterials.value_of(m, name) is not None for name in values) for ref in n.materials or () for m in [of.whole(ref[0])]):
                    sets.update({(self.path(n), RENDERER, "material." + name): value for name, value in values.items()})
        elif kind == "MaterialAction":
            node, to = of.named(said.get("renderer")) or of.named(said.get("obj")), asset(said.get("mat"))
            if node is not None and to[0]:
                swaps[(self.path(node), f"m_Materials.Array.data[{max(whole(said.get('materialIndex')), 0)}]")] = to
        return sets, swaps

    # ------------------------------------------------------------------ Modular Avatar's

    def modular(self) -> None:
        """Its menu items, and what its Object Toggles, Shape Changers, Material Setters and Material Swaps do with those on: each does what it
        says while the object it's on is active, and the menu items it's in are on. (Known by their fields: they're scripts like any other.)"""
        of = self.of
        self.items = {c.node: c.fields for c in of.scripts if isinstance(c.fields.get("Control"), dict) and "MenuSource" in c.fields}
        count: dict[str, int] = {}
        for node, fields in self.items.items():
            held, kind = fields["Control"], whole(fields["Control"].get("type"))
            if kind not in (BUTTON, TOGGLE):
                continue
            param = text(held["parameter"].get("name")) if isinstance(held.get("parameter"), dict) else ""
            by_itself = not param or text(fields.get("automaticValue")) == "1"
            param = param or f"hoard/{self.path(node)}/{node.name}"
            count[param] = count.get(param, 0) + 1
            value = float(count[param]) if by_itself else num(held.get("value"), 1.0)
            self._given[node] = (param, value)
            if text(fields.get("isDefault")) == "1":
                of.values[param] = value
            else:
                of.values.setdefault(param, 0.0)
        those = [c for c in of.scripts if dicts(c.fields.get("m_objects")) or dicts(c.fields.get("m_shapes")) or dicts(c.fields.get("m_swaps"))]
        switched: dict[object, list] = {}   # {an object an Object Toggle switches: [(when, on)]}
        for c in those:
            when = self.within_items(c.node)
            for o in dicts(c.fields.get("m_objects")) if when and text(c.fields.get("m_inverted")) != "1" else ():
                node = of.referred(o.get("Object"))
                if node is not None and "Active" in o:
                    switched.setdefault(node, []).append((when, text(o["Active"]) == "1"))
        for c in those:
            when = self.within_items(c.node)
            when += [w for w in self.while_active(c.node, switched) if w not in when]
            if not when:
                continue
            sets, swaps = self.reaction(c.fields)
            if sets or swaps:
                self.reacts.add(id(c))
                if text(c.fields.get("m_inverted")) == "1":   # (not all of them on: each of them, off)
                    self.add(c.node, [Part([(param, when_at(value, not on))], sets=sets, swaps=swaps) for param, value, on in when])
                else:
                    self.add(c.node, [Part([(param, when_at(value, on)) for param, value, on in when], sets=sets, swaps=swaps)])

    def within_items(self, node) -> list:
        """The toggles of its menu that a node is on, or in: [(a setting, its value, True)]."""
        out = []
        while node is not None:
            if node in self._given:
                out.append((*self._given[node], True))
            if node is self.of.top:
                break
            node = node.parent
        return out

    def while_active(self, node, switched: dict) -> list:
        """The same, for what has it active: an object it's on, or in, that one Object Toggle switches."""
        out = []
        while node is not None and node is not self.of.top:
            held, on = switched.get(node, []), self.of.out.shows.get(node, node.shows)
            if len(held) == 1 and held[0][1] != on and (held[0][1] or len(held[0][0]) == 1):
                out += [(param, value, held[0][1]) for param, value, _ in held[0][0]]
            node = node.parent
        return out

    def reaction(self, fields: dict) -> tuple[dict, dict]:
        """What one of its components does: as does() has it."""
        of, sets, swaps = self.of, {}, {}
        for o in dicts(fields.get("m_objects")):
            node = of.referred(o.get("Object"))
            if node is None:
                continue
            if "Active" in o:
                sets[(self.path(node), OBJECT, "m_IsActive")] = float(text(o["Active"]) == "1")
            elif "Material" in o and node.mesh and pointer(o["Material"])[0]:
                swaps[(self.path(node), f"m_Materials.Array.data[{max(whole(o.get('MaterialIndex')), 0)}]")] = pointer(o["Material"])
        for s in dicts(fields.get("m_shapes")):
            node, name = of.referred(s.get("Object")), text(s.get("ShapeName"))
            if node is not None and node.mesh and name:
                sets[(self.path(node), SKINNED, "blendShape." + name)] = 100.0 if whole(s.get("ChangeType")) == 0 else num(s.get("Value"))
        into = {pointer(s.get("From"))[0]: pointer(s.get("To")) for s in dicts(fields.get("m_swaps"))}
        root = of.referred(fields.get("m_root")) or of.top
        for node in root.walk() if root is not None and into else ():
            for slot, (guid, _) in enumerate(node.materials or [] if node.mesh else []):
                if guid and into.get(guid, ("", 0))[0]:
                    swaps[(self.path(node), f"m_Materials.Array.data[{slot}]")] = into[guid]
        return sets, swaps

    def installed(self, where: dict[str, str]) -> tuple[list[tuple[str, str]], list[Asked]]:
        """Its part of the menu: ([(where in the menu, a menu's GUID)], its own items). where: {the GUID of a menu that's there: its place}."""
        menus: list[tuple[str, str]] = []
        out: list[Asked] = []
        within: list = []            # the menu items that the one being read is in
        waiting = [c for c in self.of.scripts if "menuToAppend" in c.fields and "installTargetMenu" in c.fields]
        by_number = {c: [t.node for t in self.of.scripts if "installer" in t.fields and self.of.named(t.fields["installer"]) is c.node] for c in waiting}
        groups = {c.node: c.fields for c in self.of.scripts if _grouping(c.fields) and c.node not in self.items}   # (Modular Avatar's Menu Groups)

        def entry(node, at: str, deep: int) -> None:
            """The menu item on a node, and those in it. (A menu that's in itself isn't followed round and round.)"""
            fields = self.items.get(node)
            self.of.reader.stop()
            if fields is None or deep > MAX_DEEP or node in within or len(out) + len(menus) >= MAX_ITEMS:
                return
            within.append(node)
            held, kind = fields["Control"], whole(fields["Control"].get("type"))
            name = "/".join(p for p in (at, plain_name(text(fields.get("label")) or node.name)) if p)
            if kind == SUBMENU:
                guid = pointer(held.get("subMenu"))[0]
                if whole(fields.get("MenuSource")) == 1:
                    under(self.of.named(fields.get("menuSource_otherObjectChildren")) or node, name, deep + 1)
                elif guid:
                    menus.append((name, guid))
                    where.setdefault(guid, name)
            elif node in self._given:
                param, value = self._given[node]
                out.append(Asked(name, param, value, kind))
            else:
                ways = {RADIAL: ("",), TWO_AXIS: (" (across)", " (up)"), FOUR_AXIS: (" (up)", " (right)", " (down)", " (left)")}.get(kind, ())
                for way, p in zip(ways, dicts(held.get("subParameters"))):
                    if text(p.get("name")):
                        out.append(Asked(name + way, text(p["name"]), 1.0, TWO_AXIS if kind == TWO_AXIS else RADIAL))
            within.pop()

        def under(node, at: str, deep: int) -> None:
            """The menu items on what's in a node, one after another: and what a Menu Group on one of them puts in its place."""
            for child in node.children if deep <= MAX_DEEP else ():
                if child in self.items:
                    entry(child, at, deep)
                elif child in groups:
                    if child not in within:   # (a group that's in itself isn't followed round and round either)
                        within.append(child)
                        under(self.of.named(groups[child].get("targetObject")) or child, at, deep + 1)
                        within.pop()
                else:
                    for c in [c for c, spots in by_number.items() if child in spots]:
                        install(c, at, deep)

        def install(c, at: str, deep: int = 0) -> None:
            """What one of its Menu Installers puts there."""
            guid = pointer(c.fields.get("menuToAppend"))[0]
            group = next((f for x in self.of.scripts if x.node is c.node for f in [x.fields] if _grouping(f)), None)
            if c.node in self.items:
                entry(c.node, at, deep)
            elif group is not None:
                under(self.of.named(group["targetObject"]) or c.node, at, deep)
            elif guid:
                menus.append((at, guid))
                where.setdefault(guid, at)
        waiting = [c for c in waiting if not by_number[c]]   # (one that's put somewhere by name goes there, not where it says)
        for last in (False, False, False, True):
            for c in list(waiting):
                to = pointer(c.fields.get("installTargetMenu"))[0]
                if not to or to in where or last:   # (into a menu that's there, or that another of them puts there; or else in the first)
                    install(c, where.get(to, ""))
                    waiting.remove(c)
        return menus, out


# ----------------------------------------------------------------------------- what their fields say

def _grouping(fields: dict) -> bool:
    """Are these the fields of Modular Avatar's Menu Group? (It puts what's in an object, or another it names, in the menu where it is.)"""
    return "targetObject" in fields and "installer" not in fields and "m_objects" not in fields and "Control" not in fields

def asset(value) -> tuple[str, int]:
    """(GUID, number) of a file VRCFury names in its own way: beside Unity's, "a GUID|its path"."""
    if not isinstance(value, dict):
        return "", 0
    guid, number = pointer(value.get("objRef"))
    if not guid:
        guid, number = pointer(value)
    return (guid or text(value.get("id")).split("|")[0].split(":")[0], number)


def tags_of(data: dict) -> tuple[tuple[str, ...], bool]:
    """(the tags of a VRCFury toggle: of those with one in common, only one is on; whether it's the one that's on when no other is)."""
    tags = tuple(sorted({t.strip() for t in text(data.get("exclusiveTag")).split(",") if t.strip()})) if text(data.get("enableExclusiveTag")) == "1" else ()
    return tags, bool(tags) and text(data.get("exclusiveOffState")) == "1"


def tile_of(said: dict) -> str:
    """The field of a mesh's materials that a VRCFury tile action sets."""
    suffix = text(said.get("renamedMaterial"))
    by = "_UVTileDissolveAlpha_Row" if text(said.get("dissolve")) == "1" else "_UDIMDiscardRow"
    return f"material.{by}{whole(said.get('row'))}_{whole(said.get('column'))}" + (f"_{suffix}" if suffix else "")


def property_of(said: dict) -> dict[str, float]:
    """{a setting of a material, as an animation names it: its value}, of a VRCFury material action: a number, a colour, four numbers, or how a
    picture is repeated and moved."""
    name, kind = text(said.get("propertyName")), whole(said.get("propertyType"))
    if kind in (1, 2, 3):
        held, axes = (said.get("valueColor"), "rgba") if kind == 1 else (said.get("valueVector"), "xyzw")
        name = name + "_ST" if kind == 3 and not name.endswith("_ST") else name
        return {f"{name}.{axis}": num(held.get(axis)) for axis in axes} if isinstance(held, dict) else {}
    return {name: num(said.get("value"))}


_TAGS = re.compile(r"<[^<>]{0,80}>")    # (a menu's names can be in Unity's rich text: <b>Hat</b>, <color=#f00>Red</color>)


def plain_name(name: str) -> str:
    """A menu control's name without Unity's rich text, and the slashes that would make it a menu of its own."""
    return " ".join(_TAGS.sub("", name).replace("/", " ").split())
