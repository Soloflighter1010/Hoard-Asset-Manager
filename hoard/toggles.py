"""What shows on an avatar as it begins: its clothes on or off, its shape keys, and the parts its shader leaves out.

A prefab can hold ten outfits, all of them switched on in Unity, that the avatar begins without: its animator turns them
off, or VRCFury or Modular Avatar does as the avatar is built. begin() works out how all of that leaves it, with every
setting at its default. Some are never switched off at all: Poiyomi and lilToon can leave out part of a mesh, by which
tile of its UV map it's in. Plain Python, shared with Hoard for Blender.
"""
from __future__ import annotations

import re

from . import animators, unitymaterials
from .animators import dicts, pointer, text
from .dressing import AVATAR, EDITOR_ONLY, Dressed
from .prefabs import NOTHING, Files, Node, Prefab
from .unityyaml import Unreadable, num, whole

FX = 5                           # which of an avatar's animators this is about: the others move its body
WRONG = (TypeError, ValueError, AttributeError, KeyError, Unreadable, RecursionError)
_SLOT = re.compile(r"m_Materials\.Array\.data\[(\d{1,3})\]")
_TILE = re.compile(r"_UDIMDiscardRow([0-3])_([0-3])(?:_(.+))?")


def begin(out: Dressed, prefab: Prefab, files: Files, stop=lambda: None) -> None:
    """Put how the avatar begins in out: shows, keys and cut; and the materials it begins with on its nodes."""
    _Begins(out, prefab, files, stop).work()


def _asset(value) -> tuple[str, int]:
    """(GUID, number) of a file VRCFury names in its own way: beside Unity's, "a GUID|its path"."""
    if not isinstance(value, dict):
        return "", 0
    guid, number = pointer(value.get("objRef"))
    if not guid:
        guid, number = pointer(value)
    return (guid or text(value.get("id")).split("|")[0].split(":")[0], number)


class Switch:
    """One of an avatar's toggles: name (its place in the menu, "Clothing/Shirt"), on (as the avatar begins), shows ([(a node, whether it's on
    with the switch on)]) and keys ([(a node with a mesh, or None for all of them, a shape key, 0 to 100 with the switch on)])."""

    def __init__(self, name: str, on: bool, shows: list, keys: list):
        self.name, self.on, self.shows, self.keys = name, on, shows, keys


class _Component:
    """A script on a node: its fields, and VRCFury's own features and actions, that it keeps by number (refs)."""

    def __init__(self, node: Node, fields: dict):
        self.node, self.fields = node, fields
        held = fields.get("references")
        self.refs = {text(r.get("rid")): (text(r["type"].get("class") if isinstance(r.get("type"), dict) else None), r["data"])
                     for r in dicts(held.get("RefIds") if isinstance(held, dict) else None) if isinstance(r.get("data"), dict)}

    def features(self, *kinds: str) -> list[tuple[str, dict]]:
        """VRCFury's features of these kinds here."""
        return [(k, data) for k, data in self.refs.values() if k in kinds]

    def actions(self, data: dict) -> list[tuple[str, dict]]:
        """What a feature does."""
        state = data.get("state") if isinstance(data.get("state"), dict) else data.get("action")
        found = [self.refs.get(text(a.get("rid"))) for a in dicts(state.get("actions") if isinstance(state, dict) else None)]
        return [a for a in found if a]


class _Begins:
    """The work of begin()."""

    def __init__(self, out: Dressed, prefab: Prefab, files: Files, stop):
        self.out, self.prefab, self.files = out, prefab, files
        self.reader = animators.Reader(files.data, stop)
        self.top = out.avatar
        self.within = [n for n in (out.avatar.walk() if out.avatar is not None else prefab.nodes) if not _left_out(n)]
        self.scripts = [_Component(n, fields) for n in self.within for _, fields in n.scripts]
        self.values: dict[str, float] = {}                      # what the avatar's settings are to begin with
        self.set: dict[Node, dict[str, float]] = {}             # {a node: what its materials are told}
        self.materials: dict[str, unitymaterials.Material | None] = {}

    def work(self) -> None:
        """Everything, in the order it's done as the avatar is built: how it rests, its animators, and what's on."""
        for part in (self.settings, self.rests, self.animators, self.turned_on, self.modular):
            try:
                part()
            except WRONG:
                continue   # (something of a newer version's: the rest still counts)
        self.tiles()

    # ------------------------------------------------------------------ where things are

    def named(self, value) -> Node | None:
        """The node a script's {fileID: n} names."""
        return self.prefab.by_number.get(whole(value.get("fileID"))) if isinstance(value, dict) and not value.get("guid") else None

    def at(self, base: Node | None, path: str) -> Node | None:
        """The node at a path: from base, or from the nearest thing it's in that has it."""
        while base is not None:
            node = base
            for name in path.split("/") if path else ():
                node = next((c for c in node.children if c.name == name), None)
                if node is None:
                    break
            if node is not None:
                return node
            if base is self.top:
                return None
            base = base.parent
        return None

    # ------------------------------------------------------------------ the avatar's settings

    def toggles(self) -> list[tuple[_Component, dict, float]]:
        """VRCFury's toggles, and how far on each is to begin with."""
        out, alone = [], self.top is None and self.out.body is None   # (clothes by themselves: they're there to be seen)
        for c in self.scripts:
            for _, data in c.features("Toggle"):
                slider = text(data.get("slider")) == "1"
                on = text(data.get("defaultOn")) == "1" or alone and not slider and any(node is not None and node.shows and mode == 0 for node, mode in self.shown_by(c, data))
                out.append((c, data, num(data.get("defaultSliderValue")) if slider else float(on)))
        return out

    def shown_by(self, c: _Component, data: dict) -> list[tuple[Node | None, int]]:
        """What a toggle turns on (0), off (1) or the other way (2)."""
        return [(self.named(said.get("obj")), whole(said.get("mode"))) for kind, said in c.actions(data) if kind == "ObjectToggleAction"]

    def settings(self) -> None:
        """What each of the avatar's settings is, before anyone changes it."""
        for script, fields in self.top.scripts if self.top is not None else ():
            if script == AVATAR:
                self.values.update(self.reader.values(pointer(fields.get("expressionParameters"))[0]))
        for c in self.scripts:
            for p in dicts(c.fields.get("parameters")):   # (Modular Avatar's)
                if p.get("nameOrPrefix") and text(p.get("isPrefix")) != "1":
                    self.values.setdefault(text(p["nameOrPrefix"]), num(p.get("defaultValue")))
        for _, data, share in self.toggles():
            if text(data.get("useGlobalParam")) == "1" and data.get("globalParam"):
                self.values[text(data["globalParam"])] = share
            if text(data.get("enableDriveGlobalParam")) == "1" and share:
                self.values.update({p.strip(): 1.0 for p in text(data.get("driveGlobalParam")).split(",") if p.strip()})

    # ------------------------------------------------------------------ VRCFury's features

    def rests(self) -> None:
        """What's set as the avatar is built; and what a toggle turns on is off until it does."""
        for c, data, _share in self.toggles():
            for kind, said in c.actions(data):
                if kind == "ObjectToggleAction" and text(data.get("slider")) != "1" and whole(said.get("mode")) == 0:
                    node = self.named(said.get("obj"))
                    if node is not None:
                        self.out.shows[node] = False
                elif kind == "PoiyomiUVTileAction":
                    self.tile(said, 1.0)
        for c in self.scripts:
            for _, data in c.features("ApplyDuringUpload"):
                self.act(c, data, 1.0)

    def turned_on(self) -> None:
        """The toggles that begin on; and all of them, to switch."""
        out, many = self.out, self.toggles()
        for c, data, share in many:
            if text(data.get("slider")) == "1":
                continue
            shows = [(node, mode) for node, mode in self.shown_by(c, data) if node is not None]
            for node, _ in shows:
                out.rest.setdefault(node, out.shows.get(node, node.shows))
            keys = []
            for kind, said in c.actions(data):
                every = text(said.get("allRenderers", "1")) == "1"
                node = None if every else self.named(said.get("renderer"))
                if kind == "BlendShapeAction" and said.get("blendShape") and (every or node is not None):
                    keys.append((node, text(said["blendShape"]), num(said.get("blendShapeValue"), 100.0)))
            if shows or keys:
                out.switches.append(Switch(text(data.get("name")).strip("/ ") or c.node.name, share >= 0.5,
                                           [(node, mode == 0 or mode == 2 and not out.rest[node]) for node, mode in shows], keys))
        out.from_switches = len(out.keys)
        for c, data, share in many:
            if share > 0:
                self.act(c, data, share)

    def tile(self, said: dict, value: float) -> None:
        """VRCFury's switch for one tile of a Poiyomi material: 1 leaves it out."""
        node, suffix = self.named(said.get("renderer")), text(said.get("renamedMaterial"))
        if node is not None and text(said.get("dissolve")) != "1":
            self.put(node, animators.SCRIPT, f"material._UDIMDiscardRow{whole(said.get('row'))}_{whole(said.get('column'))}" + (f"_{suffix}" if suffix else ""), value)

    def act(self, c: _Component, data: dict, share: float) -> None:
        """What one of VRCFury's features does, that far on."""
        for kind, said in c.actions(data):
            if kind == "ObjectToggleAction":
                node, mode = self.named(said.get("obj")), whole(said.get("mode"))
                if node is not None and text(data.get("slider")) != "1":
                    self.out.shows[node] = mode == 0 or mode == 2 and not self.out.shows.get(node, node.shows)
            elif kind == "BlendShapeAction":
                every = text(said.get("allRenderers", "1")) == "1"
                node = None if every else self.named(said.get("renderer"))
                if every or node is not None:
                    self.out.keys.append((node, text(said.get("blendShape")), num(said.get("blendShapeValue"), 100.0) * share))
            elif kind == "PoiyomiUVTileAction":
                self.tile(said, 0.0)
            elif kind == "MaterialPropertyAction" and whole(said.get("propertyType")) == 0:
                node = self.named(said.get("renderer2")) or self.named(said.get("renderer"))
                for n in [n for n in self.within if n.mesh] if text(said.get("affectAllMeshes")) == "1" else [node] if node else []:
                    self.put(n, animators.SCRIPT, "material." + text(said.get("propertyName")), num(said.get("value")) * share)
            elif kind == "MaterialAction" and share >= 0.5:
                node = self.named(said.get("renderer")) or self.named(said.get("obj"))
                if node is not None:
                    self.wear(node, whole(said.get("materialIndex")), _asset(said.get("mat")))
            elif kind == "AnimationClipAction":
                clip = self.reader.clip(*_asset(said.get("clip")))
                if clip is not None:
                    for (path, what, field), value in clip.at(share if text(data.get("slider")) == "1" else None).items():
                        self.put(self.at(c.node, path), what, field, value)
                    for (path, field), to in clip.swaps.items():
                        self.swap(self.at(c.node, path), field, to)

    # ------------------------------------------------------------------ its animators

    def animators(self) -> None:
        """The avatar's own, then those VRCFury and Modular Avatar add to it."""
        todo: list[tuple[Node, str, dict[str, float]]] = []
        for script, fields in self.top.scripts if self.top is not None else ():
            if script == AVATAR and text(fields.get("customizeAnimationLayers", "1")) == "1":
                todo += [(self.top, pointer(layer.get("animatorController"))[0], {}) for layer in dicts(fields.get("baseAnimationLayers"))
                         if whole(layer.get("type")) == FX and text(layer.get("isDefault")) != "1"]
        for c in self.scripts:
            for _, data in c.features("FullController"):
                own: dict[str, float] = {}
                for p in dicts(data.get("prms")):
                    own.update(self.reader.values(_asset(p.get("parameters"))[0]))
                base = self.named(data.get("rootObjOverride")) or c.node
                todo += [(base, _asset(one.get("controller"))[0], own) for one in dicts(data.get("controllers")) if whole(one.get("type"), FX) == FX]
            if "matchAvatarWriteDefaults" in c.fields and isinstance(c.fields.get("animator"), dict) and whole(c.fields.get("layerType"), FX) == FX:
                base = self.top if whole(c.fields.get("pathMode")) == 1 else (
                    self.at(self.top, text((c.fields.get("relativePathRoot") or {}).get("referencePath"))) if (c.fields.get("relativePathRoot") or {}).get("referencePath") else c.node)
                todo.append((base, pointer(c.fields["animator"])[0], {}))
        for base, guid, own in todo:
            try:
                said = self.reader.begins(guid, {**own, **self.values}) if guid and base is not None else animators.Said()
            except WRONG:
                continue
            for (path, what, field), (value, share) in said.floats.items():
                self.put(self.at(base, path), what, field, value, share, animated=True)
            for (path, field), to in said.swaps.items():
                self.swap(self.at(base, path), field, to)

    def put(self, node: Node | None, what: int, field: str, value: float, share: float = 1.0, animated: bool = False) -> None:
        """One thing an animation sets. share: how much of it, the rest being as it was. animated: an animator's, as it begins, which a
        shape key the prefab itself sets is kept over: that's how Unity shows it, and how you set it."""
        if node is None:
            return
        out = self.out
        if field == "m_IsActive":
            out.shows[node] = value + (1 - share) * out.shows.get(node, node.shows) >= 0.5
        elif field == "m_Enabled" and what in (23, 137):
            node.draws = value + (1 - share) * node.draws >= 0.5
        elif field.startswith("blendShape.") and node.mesh:
            name = field[11:]
            now, own = value + (1 - share) * self.key(node, name), self.own(node, name) if animated else None
            if own is not None and abs(own - now) > 0.01:
                out.kept.append((node, name, own, now))
                return
            out.keys.append((node, name, now))
        elif field.startswith("material.") and node.mesh:
            held = self.set.setdefault(node, {})
            held[field[9:]] = value + (1 - share) * held.get(field[9:], 0.0)

    def key(self, node: Node, name: str) -> float:
        """What a shape key is set to, 0 to 100."""
        found = next((v for n, k, v in self.out.keys[::-1] if k == name and n in (node, None)), None)
        return found if found is not None else self.own(node, name) or 0.0

    def own(self, node: Node, name: str) -> float | None:
        """What the prefab itself sets a mesh's shape key to, 0 to 100, when it sets it to more than nothing; or None."""
        names = self.prefab.shapes.get(node.mesh[0], {}).get(self.prefab.parts.get(node.mesh[0], {}).get(node.mesh[1], ("", ""))[1], [])
        found = num(node.shapes.get(names.index(name))) if name in names else 0.0
        return found or None

    def swap(self, node: Node | None, field: str, to: tuple[str, int]) -> None:
        """A material an animation changes for another."""
        slot = _SLOT.fullmatch(field)
        if node is not None and slot:
            self.wear(node, int(slot[1]), to)

    @staticmethod
    def wear(node: Node, slot: int, to: tuple[str, int]) -> None:
        """A material on one of a node's slots."""
        if to[0] and node.mesh and 0 <= slot < 100:
            node.materials = node.materials if node.materials is not None else []
            node.materials += [NOTHING] * (slot + 1 - len(node.materials))
            node.materials[slot] = to

    # ------------------------------------------------------------------ Modular Avatar's own

    def modular(self) -> None:
        """Its Object Toggles and Shape Changers: each does what it says while the object it's on is active, and the menu item
        it's under is on. (Known by their fields: they're scripts like any other in the file.)"""
        for c in self.scripts:
            objects, shapes = dicts(c.fields.get("m_objects")), dicts(c.fields.get("m_shapes"))
            if not objects and not shapes:
                continue
            on, above = True, c.node
            while above is not None and above is not self.top:
                on = on and self.out.shows.get(above, above.shows)
                on = on and all(text(fields.get("isDefault")) == "1" for _, fields in above.scripts if "isDefault" in fields and "Control" in fields)
                above = above.parent
            if on == (text(c.fields.get("m_inverted")) == "1"):
                continue
            for o in objects:
                node = self.referred(o.get("Object"))
                if node is not None:
                    self.out.shows[node] = text(o.get("Active")) == "1"
            for s in shapes:
                node = self.referred(s.get("Object"))
                if node is not None and node.mesh and s.get("ShapeName"):
                    self.out.keys.append((node, text(s["ShapeName"]), 100.0 if whole(s.get("ChangeType")) == 0 else num(s.get("Value"))))

    def referred(self, value) -> Node | None:
        """The node one of Modular Avatar's references names."""
        if not isinstance(value, dict):
            return None
        path = text(value.get("referencePath"))
        return self.named(value.get("targetObject")) or (self.at(self.top, path) if self.top is not None and path and path != "$$$AVATAR_ROOT$$$" else None)

    # ------------------------------------------------------------------ the tiles a shader leaves out

    def material(self, guid: str) -> unitymaterials.Material | None:
        """A material's own settings, read once."""
        if guid not in self.materials:
            data = self.files.data(guid, unitymaterials.MAX_READ) if guid else None
            self.materials[guid] = unitymaterials.read(data) if data else None
        return self.materials[guid]

    def tiles(self) -> None:
        """Poiyomi and lilToon number a UV map's tiles 0 to 3 up and across, and draw nothing in those set to 1. In an animation the
        name can have the material's own after it, for a mesh with two."""
        for node in self.within:
            for slot, (guid, _) in enumerate(node.materials or [] if node.mesh else []):
                held = self.material(guid)
                m = unitymaterials.whole_of(held, self.material) if held else None
                if m is None or not (m.floats.get("_EnableUDIMDiscardOptions") or m.floats.get("_UDIMDiscardCompile")):
                    continue
                own = _plain(m.tags.get("thry_rename_suffix") or m.name)
                off = {n: v for n, v in m.floats.items() if _TILE.fullmatch(n) and not _TILE.fullmatch(n)[3]}
                for name, value in self.set.get(node, {}).items():
                    found = _TILE.fullmatch(name)
                    if found and (_plain(found[3]) == own if found[3] else m.tags.get(name + "Animated") != "2"):
                        off[f"_UDIMDiscardRow{found[1]}_{found[2]}"] = value
                gone = {(int(found[2]), int(found[1])) for n, v in off.items() if v > 0.5 for found in [_TILE.fullmatch(n)]}
                if gone:
                    self.out.cut.setdefault(node, []).append((slot, min(max(whole(m.floats.get("_UDIMDiscardUV")), 0), 3), gone))


def _left_out(node: Node | None) -> bool:
    """Is this, or something it's in, only for the editor? None of it is in the game, nor does what's on it do anything."""
    while node is not None:
        if node.tag == EDITOR_ONLY:
            return True
        node = node.parent
    return False


def _plain(name: str) -> str:
    """A material's name as its shader's tools write it in a property's: letters and numbers."""
    return re.sub(r"[^0-9a-z]", "", name.lower())
