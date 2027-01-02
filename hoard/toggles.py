"""What shows on an avatar as it begins: its clothes on or off, its shape keys, and the parts its shader leaves out.

A prefab can hold ten outfits, all of them switched on in Unity, that the avatar begins without: its animator turns them
off, or VRCFury or Modular Avatar does as the avatar is built. begin() works out how all of that leaves it, with every
setting at its default. Some are never switched off at all: Poiyomi and lilToon can leave out part of a mesh, by which
tile of its UV map it's in. Plain Python, shared with Hoard for Blender.
"""
from __future__ import annotations

import re

from . import added, animators, unitymaterials
from .animators import dicts, pointer, text
from .dressing import AVATAR, EDITOR_ONLY, Dressed
from .prefabs import NOTHING, Files, Node, Prefab
from .unityyaml import Unreadable, num, whole

FX = 5                           # which of an avatar's animators this is about: the others move its body
WRONG = (TypeError, ValueError, AttributeError, KeyError, Unreadable, RecursionError)
_SLOT = re.compile(r"m_Materials\.Array\.data\[(\d{1,3})\]")
_TILE = re.compile(r"(_UDIMDiscardRow|_UVTileDissolveAlpha_Row)([0-3])_([0-3])(?:_(.+))?")
DISCARD, DISSOLVE = "_UDIMDiscardRow", "_UVTileDissolveAlpha_Row"   # a tile that's left out once it's 1, and one that vanishes bit by bit until it's 1
BUTTON, TOGGLE, SUBMENU, RADIAL = 101, 102, 103, 203   # the kinds of VRChat's menu controls this follows (a radial puppet is a slider)
TWO_AXIS, FOUR_AXIS = 201, 202   # its puppets that move two ways: a slider from -1 to 1 for each of across and up, or one from 0 to 1 for each way
_AXES = {TWO_AXIS: ("across", "up"), FOUR_AXIS: ("up", "right", "down", "left")}
MAX_ITEMS = added.MAX_ITEMS      # of a menu, with all those in it
MAX_DEEP = added.MAX_DEEP        # menus in menus


def begin(out: Dressed, prefab: Prefab, files: Files, stop=lambda: None) -> None:
    """Put how the avatar begins in out: shows, keys and cut; and the materials it begins with on its nodes."""
    _Begins(out, prefab, files, stop).work()


def cut_of(tiling: dict, props: dict[str, float]) -> set[tuple[int, int]]:
    """The tiles of a UV map a Poiyomi or lilToon material leaves out ({(across, up)}), with props what it's told: tiling, one of its
    materials as tilings() has it: {"slot", "uv", "own" (its name, as a property names it), "off" ({a tile's property: its value}),
    "only" (properties that are only for a material named in them), "by" (DISCARD, or DISSOLVE)}."""
    off, by = dict(tiling["off"]), tiling.get("by", DISCARD)
    for name, value in props.items():
        found = _TILE.fullmatch(name)
        if found and found[1] == by and (unitymaterials.plain(found[4]) == tiling["own"] if found[4] else name not in tiling["only"]):
            off[f"{by}{found[2]}_{found[3]}"] = value
    return {(int(found[3]), int(found[2])) for n, v in off.items() if v > (0.5 if by == DISCARD else 0.999) for found in [_TILE.fullmatch(n)] if found}


class Switch:
    """One of an avatar's toggles: name (its place in the menu, "Clothing/Shirt"), on (as the avatar begins), shows ([(a node, whether it's on
    with the switch on)]), keys ([(a node with a mesh, or None for all of them, a shape key, 0 to 100 with the switch on)]) and group (the
    setting it shares with others of the menu, of which only one can be on: an outfit picker's, say; or ""). One of the avatar's menu has
    setting ((the setting, what it sets it to, whose: as Live has them), or None): its animators work out what it does, with the others as
    they are. slider: it's a radial puppet's, from 0 to 1, that setting its value as the avatar begins."""

    def __init__(self, name: str, on: bool, shows: list, keys: list, group: str = "", setting=None, slider: bool = False, cuts=(), swaps=()):
        self.name, self.on, self.shows, self.keys, self.group, self.setting, self.slider = name, on, shows, keys, group, setting, slider
        self.cuts = list(cuts)   # [(a node with a mesh, which of its materials, the tiles it leaves out with the switch on)]
        self.swaps = list(swaps)   # [(a node with a mesh, which of its materials, the material it has with the switch on: (a GUID, a number))]
        self.tints: list = []      # [(a node with a mesh, which of its materials)]: those whose colours, glow or other settings it changes
        self.moves: list = []      # [a node]: what it moves, turns or sizes: a bone, or a part
        self.together = False      # it changes nothing by itself, only with others on: the animators kept with the avatar work it out
        self.low = 0.0             # a slider's least: -1 for a two-axis puppet's
        self.tags: tuple = ()      # of its avatar's switches with one of these in common, only one is on (VRCFury's exclusive tags)
        self.last = False          # it goes on when the last of those goes off
        self.also: dict = {}       # {another setting: what it's set to with the switch on, and 0 with it off}
        self.others: list = []     # [(a shape key, 0 to 100 with the switch on)], of the meshes of an avatar that an outfit is put on


class Kept:
    """The avatar's animators, kept with it (Live), with where (which of them, a path: the node it names) for every path their animations
    name, state (its settings as it begins, as Live has them), and how what they set is with none of them: shown ({a node: whether}) and
    keys ({(a node with a mesh, a shape key): 0 to 100}); and tilings ({a node with a mesh: its materials that leave tiles out, as
    cut_of() has them, with "given": what else tells them}), for what they tell its materials; and worn, the materials they put on."""

    def __init__(self, live: animators.Live, where: dict, state: dict, shown: dict | None = None, keys: dict | None = None, tilings: dict | None = None,
                 worn: dict | None = None):
        self.live, self.where, self.state, self.shown, self.keys, self.tilings = live, where, state, shown or {}, keys or {}, tilings or {}
        self.worn = worn or {}   # {a node with a mesh: {which of its materials: [what it has before its animators, or None; each they can put on it]}}
        self.tinted: dict = {}   # {a node with a mesh: [which of its materials]}: those with settings an animation tells
        self.told: dict = {}     # {a node with a mesh: what else its materials are told, before the animators}
        self.settings: dict = {}   # {(a node with a mesh, a setting of its materials an animation tells): what it is before them, when that's not 0}
        self.materials: dict = {}   # {a GUID: that material (unitymaterials.Material)}, for each of tinted's, and those they can put on it
        self.pictures: list = []   # [(a GUID, whether it's numbers, not colours)]: the pictures those need, with the menu's switches on
        self.moved: dict = {}    # {what they move, turn or size: whether they only size it (a body's own bones are its body's to move)}


class _Seen:
    """What the avatar's animators leave it as, with its settings at some values: shows ({a node: whether it's on}), keys ({(a node,
    a shape key): 0 to 100}), props ({(a node, a setting of its materials): its value}), swaps ({(a node, which of its materials): the one
    it has instead}) and moves ({a node: [where it is, how it's turned, how big it is]})."""

    def __init__(self):
        self.shows: dict[Node, bool] = {}
        self.keys: dict[tuple[Node, str], float] = {}
        self.sizes: dict[Node, list[float]] = {}
        self.props: dict[tuple[Node, str], float] = {}
        self.swaps: dict[tuple[Node, int], tuple[str, int]] = {}
        self.moves: dict[Node, list] = {}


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
        self.made: dict[str, bytes] = {}                        # the animators made here (added.py), by what they're called
        self.reader = animators.Reader(self.data, stop)
        self.top = out.avatar
        self.within = [n for n in (out.avatar.walk() if out.avatar is not None else prefab.nodes) if not _left_out(n)]
        self.scripts = [_Component(n, fields) for n in self.within for _, fields in n.scripts]
        self.values: dict[str, float] = {}                      # what the avatar's settings are to begin with
        self.set: dict[Node, dict[str, float]] = {}             # {a node: what its materials are told}
        self.materials: dict[str, unitymaterials.Material | None] = {}
        self.fx: list[tuple[Node, str, dict[str, float], object]] = []   # the animators: (where their paths begin, a GUID, their own settings, whose)
        self.live: animators.Live | None = None                 # the same, to settle again with their settings changed
        self.given: dict[Node, dict[str, float]] = {}           # what its materials are told, before the animators
        self._tilings: dict[Node, list[dict]] | None = None
        self.worn_before: dict[Node, list[tuple[str, int]]] = {}   # {a node with a mesh: its materials, before the animators}
        self.whose: dict[object, int] = {None: 0}               # {a VRCFury component, or None for the avatar: its number, as Live has them}
        self.menus: list[tuple[str, str, object]] = []          # (where in the menu, a menu's GUID, whose: the VRCFury component, or None)
        self.global_: dict[object, set[str]] = {}               # {a VRCFury component: the settings it shares with the avatar's own}
        self.before: tuple[dict, int] = ({}, 0)                 # (shows, how many keys) before the animators
        self.later: list[tuple] = []                            # keys of the menu's switches that begin on
        self.sizes: dict[Node, list[float]] = {}                # {a part an animation sizes: how big, across, up and along}
        self._carries: set[Node] | None = None
        self.humans = set(out.human.values())                   # (the bones of its body)
        self.settings_: dict[tuple[Node, str], float] = {}      # {(a mesh, a setting of its materials): what those have it at}
        self.wholes: dict[str, unitymaterials.Material | None] = {}   # {a GUID: that material, with what it takes from those it's a variant of}
        self.pictures: dict[tuple[str, bool], None] = {}        # the pictures its materials need with the menu's switches on (Kept.pictures)
        self.told: dict[Node, dict[tuple, None]] = {}           # {a mesh: what the animators tell its materials ((a setting, its value), ...), each way that's been worked out}
        self.added: added.Read | None = None                    # what VRCFury's toggles and Modular Avatar's menu items add to the menu
        self.asked: dict[str, added.Asked] = {}                 # {one of the menu's: that, when it's one of those}

    def data(self, guid: str, limit: int) -> bytes | None:
        """A file, by its GUID: one of the prefab's, or an animator made here."""
        return self.made[guid] if guid in self.made else self.files.data(guid, limit)

    def work(self) -> None:
        """Everything, in the order it's done as the avatar is built: how it rests, its animators, and what's on."""
        for part in (self.settings, self.rests, self.animators, self.menu, self.turned_on, self.modular):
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
        if self.added is not None and path in self.added.called:
            return self.added.called[path]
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

    def shapes(self, node: Node) -> list[str]:
        """The shape keys of the mesh on a node."""
        return self.prefab.shapes.get(node.mesh[0], {}).get(self.prefab.parts.get(node.mesh[0], {}).get(node.mesh[1], ("", ""))[1], []) if node.mesh else []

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
        taken = self.added.taken if self.added is not None else ()   # (those with an animator of their own: it does all of this)
        out, many = self.out, [t for t in self.toggles() if id(t[1]) not in taken]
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
                out.switches[-1].tags, out.switches[-1].last = added.tags_of(data)
        out.from_switches = len(out.keys)
        out.keys += self.later
        for c, data, share in many:
            if share > 0:
                self.act(c, data, share)

    def tile(self, said: dict, value: float) -> None:
        """VRCFury's switch for one tile of a Poiyomi material: 1 leaves it out."""
        self.put(self.named(said.get("renderer")), animators.SCRIPT, added.tile_of(said), value)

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
                    self.wear(node, whole(said.get("materialIndex")), added.asset(said.get("mat")))
            elif kind == "AnimationClipAction":
                clip = self.reader.clip(*added.asset(said.get("clip")))
                if clip is not None:
                    for (path, what, field), value in clip.at(share if text(data.get("slider")) == "1" else None).items():
                        self.put(self.at(c.node, path), what, field, value)
                    for (path, field), to in clip.swaps.items():
                        self.swap(self.at(c.node, path), field, to)

    # ------------------------------------------------------------------ its animators

    def animators(self) -> None:
        """The avatar's own, then those VRCFury and Modular Avatar add to it."""
        todo: list[tuple[Node, str, dict[str, float], object]] = []
        for script, fields in self.top.scripts if self.top is not None else ():
            if script == AVATAR and text(fields.get("customizeAnimationLayers", "1")) == "1":
                todo += [(self.top, pointer(layer.get("animatorController"))[0], {}, None) for layer in dicts(fields.get("baseAnimationLayers"))
                         if whole(layer.get("type")) == FX and text(layer.get("isDefault")) != "1"]
            if script == AVATAR and text(fields.get("customExpressions", "1")) == "1":
                self.menus.append(("", pointer(fields.get("expressionsMenu"))[0], None))
        for c in self.scripts:
            for _, data in c.features("FullController"):
                own: dict[str, float] = {}
                for p in dicts(data.get("prms")):
                    own.update(self.reader.values(added.asset(p.get("parameters"))[0]))
                base = self.named(data.get("rootObjOverride")) or c.node
                todo += [(base, added.asset(one.get("controller"))[0], own, c) for one in dicts(data.get("controllers")) if whole(one.get("type"), FX) == FX]
                self.menus += [(text(m.get("prefix")).strip("/ "), added.asset(m.get("menu"))[0], c) for m in dicts(data.get("menus"))]
                shared = data.get("globalParams") if isinstance(data.get("globalParams"), list) else []
                self.global_.setdefault(c, set()).update(text(p).strip() for p in shared if text(p).strip())
            if "matchAvatarWriteDefaults" in c.fields and isinstance(c.fields.get("animator"), dict) and whole(c.fields.get("layerType"), FX) == FX:
                base = self.top if whole(c.fields.get("pathMode")) == 1 else (
                    self.at(self.top, text((c.fields.get("relativePathRoot") or {}).get("referencePath"))) if (c.fields.get("relativePathRoot") or {}).get("referencePath") else c.node)
                todo.append((base, pointer(c.fields["animator"])[0], {}, None))
        self.before = (dict(self.out.shows), len(self.out.keys))
        self.given = {node: dict(held) for node, held in self.set.items()}   # (what its materials are told, before the animators)
        self.worn_before = {node: list(node.materials) for node in self.within if node.mesh and node.materials is not None}
        for whose in [*(whose for _base, _guid, _own, whose in todo), *(whose for _at, _guid, whose in self.menus)]:
            self.whose.setdefault(whose, len(self.whose))   # (one with a menu and no animator of its own: its settings may be another's)
        try:   # (after the avatar's own, as they are in what those tools build)
            self.added = added.Read(self)
            for n, (base, made) in enumerate(self.added.made):
                self.made[f"hoard added {n}"] = made
                todo.append((base, f"hoard added {n}", {}, None))
        except WRONG:
            self.added = None
        self.live = animators.Live({}, [], {n: self.global_.get(c, set()) for c, n in self.whose.items() if n}, self.data, self.reader.stop)
        for _base, _guid, own, whose in todo:   # (a setting one of them shares is the whole avatar's, as that has it, where the avatar's list doesn't say)
            for name, value in own.items():
                if not self.live.place(name, self.whose[whose]):
                    self.values.setdefault(name, value)
        for base, guid, own, whose in todo:
            try:
                said = self.reader.begins(guid, self.live.given({0: self.values}, own, self.whose[whose])) if guid and base is not None else animators.Said()
            except WRONG:
                continue
            if guid and base is not None:
                self.fx.append((base, guid, own, whose))
                self.live.fx.append((guid, own, self.whose[whose]))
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
        elif field.startswith("m_LocalScale.") and what == animators.TRANSFORM:
            animators.sized(node, field[-1], value, share, self.sizes, out.shows, node.size)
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
            held, name = self.set.setdefault(node, {}), field[9:]
            held[name] = value + (1 - share) * (held[name] if name in held else self.setting(node, name))
            if not animated and self.live is not None:   # (a toggle of VRCFury's own that begins on, after the animators: what a press goes by too)
                self.given.setdefault(node, {})[name] = held[name]

    def key(self, node: Node, name: str, upto: int | None = None) -> float:
        """What a shape key is set to, 0 to 100: by the first upto of the keys set, or all of them."""
        found = next((v for n, k, v in self.out.keys[:upto][::-1] if k == name and n in (node, None)), None)
        return found if found is not None else self.own(node, name) or 0.0

    def own(self, node: Node, name: str) -> float | None:
        """What the prefab itself sets a mesh's shape key to, 0 to 100, when it sets it to more than nothing; or None."""
        names = self.shapes(node)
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

    # ------------------------------------------------------------------ the avatar's menu

    def menu(self) -> None:
        """Each toggle and button of the avatar's menu (VRChat's Expressions Menu, and those VRCFury adds), as a switch: what turning it on
        changes, by the animators, against what it is with it off; and each of its radial puppets, as a slider, by what it changes from 0
        to 1. The animators are kept with them, to work out again what they do together."""
        if not self.fx or self.live is None:
            return
        items = self.items()
        shared = {}
        for _name, param, value, whose, _kind in items:
            shared.setdefault((param, whose), set()).add(value)
        state = {0: dict(self.values)}
        plain = self.seen(state)
        taken, slid, alone = {s.name for s in self.out.switches}, [], []
        for name, param, value, whose, kind in items:
            self.reader.stop()
            asked = self.asked.get(name)
            now = self.live.value(state, param, whose)
            slider = kind in (RADIAL, TWO_AXIS)
            if name in taken:
                continue
            # (a slider can do one thing at its one end, another at the other, and others in between: an outfit picker, say)
            low = -1.0 if kind == TWO_AXIS else 0.0
            tried = [1.0, *([low] if low else []), *self.live.between(param, whose, low)] if slider else [value]
            off = plain if abs(now) < 1e-6 else self.seen(self.changed(state, param, 0.0, whose))
            shows, keys, cuts, swaps, tints, moves = self.does([self.seen(self.changed(state, param, v, whose)) for v in tried], off)
            if not (shows or keys or cuts or swaps or tints or moves or asked and asked.others):
                alone.append((name, param, value, whose, kind))
                continue
            taken.add(name)
            setting = (param, value, whose)
            if slider:   # (a slider changes nothing as the avatar begins: the animators have it as it is)
                self.out.switches.append(Switch(name, abs(now) > 0, shows, keys, setting=(param, now, whose), slider=True, cuts=cuts, swaps=swaps))
                self.out.switches[-1].low = low
                self.out.switches[-1].tints, self.out.switches[-1].moves = tints, moves
                self.asks(self.out.switches[-1], asked)
                slid += [node for node, _ in shows]
                continue
            begins = abs(now - value) < 1e-3
            for node, _ in shows:
                self.out.rest.setdefault(node, off.shows.get(node, self.before[0].get(node, node.shows)))
            # (a shape key the prefab itself sets begins as it sets it, as the animators' own do: the switch changes it)
            self.out.keys += [(node, key, own if (own := self.own(node, key)) is not None else off.keys.get((node, key), self.key(node, key, self.before[1])))
                              for node, key, _ in keys]
            if begins:
                self.later += [(node, key, v) for node, key, v in keys if self.own(node, key) is None]
            self.out.switches.append(Switch(name, begins, shows, keys, param if len(shared[(param, whose)]) > 1 else "", setting, cuts=cuts, swaps=swaps))
            self.out.switches[-1].tints, self.out.switches[-1].moves = tints, moves
            self.asks(self.out.switches[-1], asked)
        self.together(state, plain, items, alone, taken)
        self.out.beyond = [name for name, *_ in items if name not in taken]
        for node in slid:   # (what a slider shows or hides is as it begins, as the animators have it)
            self.out.rest.setdefault(node, plain.shows.get(node, self.before[0].get(node, node.shows)))
        self.keep(state)

    def asks(self, switch: Switch, asked: added.Asked | None) -> None:
        """What else a switch does, when it's one of VRCFury's or Modular Avatar's: to the menu's others, and to an avatar its outfit goes on."""
        if asked is not None:
            switch.tags, switch.last, switch.also, switch.others = asked.tags, asked.last, dict(asked.also), list(asked.others)
            self.later += [(None, name, value) for name, value in asked.others if switch.on and not switch.slider]

    def does(self, ons: list[_Seen], off: _Seen) -> tuple[list, list, list, list, list, list]:
        """What a switch changes against off, by any of ons (it on; or a slider at one place and another), as Switch has it: (shows, keys, cuts,
        swaps, tints, moves). Of what's changed by several, as the first has it."""
        shows, keys, cuts, swaps, tints, moves = {}, {}, {}, {}, {}, {}
        shown = lambda seen, node: seen.shows.get(node, self.before[0].get(node, node.shows))   # noqa: E731
        key = lambda seen, k: seen.keys[k] if k in seen.keys else self.key(*k, self.before[1])   # noqa: E731
        for on in ons:   # (what off has and on says nothing of is as it is with no animator)
            shows.update({node: shown(on, node) for node in (*on.shows, *off.shows) if node not in shows and shown(on, node) != shown(off, node)})
            # (nor is a shape key the prefab itself sets changed by one that says nothing of it)
            keys.update({k: key(on, k) for k in (*on.keys, *(k for k in off.keys if self.own(*k) is None)) if k not in keys and abs(key(on, k) - key(off, k)) > 0.01})
            for node, t, was, now in self.cuts(on, off):
                if was != now:
                    cuts.setdefault((node, t["slot"]), sorted(was))
            for k in (*on.swaps, *off.swaps):
                to = on.swaps.get(k, self.worn(*k))
                if to != off.swaps.get(k, self.worn(*k)) and to is not None:
                    swaps.setdefault(k, to)
            tints.update(dict.fromkeys(self.tints(on, off)))
            moves.update(dict.fromkeys(self.apart(on, off)))
        return list(shows.items()), [(*k, v) for k, v in keys.items()], [(*k, v) for k, v in cuts.items()], [(*k, v) for k, v in swaps.items()], list(tints), list(moves)

    def together(self, state: dict, plain: _Seen, items: list, alone: list, taken: set) -> None:
        """The toggles and buttons that change nothing by themselves, but something with the others on (one that adds a part to an outfit
        another puts on, say): switches too, that the animators kept with the avatar work out. Only those, so as it begins they're as
        the animators have it."""
        if not alone:
            return
        everything = {k: dict(v) for k, v in state.items()}
        for _name, param, value, whose, kind in items:
            self.live.set(everything, param, 1.0 if kind in (RADIAL, TWO_AXIS) else value, whose)
        for name, param, value, whose, kind in alone[:MAX_ITEMS]:
            self.reader.stop()
            if kind in (RADIAL, TWO_AXIS) or name in taken:
                continue
            on, off = self.seen(self.changed(everything, param, value, whose)), self.seen(self.changed(everything, param, 0.0, whose))
            shows, keys, *others = self.does([on], off)
            if not (shows or keys or any(others)):
                continue
            taken.add(name)
            self.out.watched += [(node, key) for node, key, _ in keys]
            for node, _ in shows:
                self.out.rest.setdefault(node, plain.shows.get(node, self.before[0].get(node, node.shows)))
            self.out.keys += [(node, key, own if (own := self.own(node, key)) is not None else plain.keys.get((node, key), self.key(node, key, self.before[1])))
                              for node, key, _ in keys]
            switch = Switch(name, abs(self.live.value(state, param, whose) - value) < 1e-3, [], [], "", (param, value, whose))
            switch.together = True
            self.asks(switch, self.asked.get(name))
            self.out.switches.append(switch)

    def keep(self, state: dict) -> None:
        """The animators, with every animation they can play and where each names, kept with the avatar for its menu's switches."""
        if not any(s.setting for s in self.out.switches):
            return
        self.live.everything()
        where = {(n, path): node for n, (base, _guid, _own, _whose) in enumerate(self.fx) for path in self.live.paths(n) for node in [self.at(base, path)] if node is not None}
        curves: dict[str, set[tuple[int, str]]] = {}   # {a path: what's set there, by what kind of thing and field}
        for path, what, field in self.live.curves():
            curves.setdefault(path, set()).add((what, field))
        shown = {node: self.before[0].get(node, node.shows) for (_n, path), node in where.items()
                 if any(f == "m_IsActive" or f.startswith("m_LocalScale.") for _w, f in curves.get(path, ()))}
        keys = {(node, f[11:]): self.key(node, f[11:], self.before[1]) for (_n, path), node in where.items() if node.mesh
                for _w, f in curves.get(path, ()) if f.startswith("blendShape.")}
        tiled = {node for (_n, path), node in where.items() if any(f.startswith("material.") and _TILE.fullmatch(f[9:]) for _w, f in curves.get(path, ()))}
        tilings = {node: [{**t, "given": self.given.get(node, {})} for t in held] for node, held in self.tilings().items() if node in tiled}
        worn = {}
        for n, (base, _guid, _own, _whose) in enumerate(self.fx):
            for path, field, to in self.live.worn(n):
                node, slot = self.at(base, path), _SLOT.fullmatch(field)
                if node is not None and node.mesh and slot:
                    worn.setdefault(node, {}).setdefault(int(slot[1]), set()).add(to)
        kept = self.out.live = Kept(self.live, where, {k: dict(v) for k, v in state.items()}, shown, keys, tilings,
                                    {node: {s: [self.worn(node, s), *sorted(held)] for s, held in slots.items()} for node, slots in worn.items()})
        kept.told = self.given
        told: dict[Node, set[str]] = {}
        for (n, path), node in where.items():
            how = {f.partition(".")[0] for w, f in curves.get(path, ()) if w == animators.TRANSFORM}
            if animators.SIZE in how and self.movable(n, path, animators.SIZE) or how & {animators.AT, animators.TURN, animators.ANGLES} and self.movable(n, path, animators.AT):
                kept.moved[node] = node in self.humans
            if node.mesh:
                told.setdefault(node, set()).update(f[9:] for _w, f in curves.get(path, ()) if f.startswith("material."))
        kept.settings = {(node, name): v for node, names in told.items() for name in names for v in [self.setting(node, name)] if v}
        for node, names in told.items():
            for slot in range(len(self.worn_before.get(node, ()))) if names else ():
                those = {ref[0]: self.whole(ref[0]) for ref in (self.worn(node, slot), *worn.get(node, {}).get(slot, ())) if ref and ref[0]}
                if any(m is not None and unitymaterials.setting_of(m, name)[0] for m in those.values() for name in names):
                    kept.tinted.setdefault(node, []).append(slot)
                    kept.materials.update({guid: m for guid, m in those.items() if m is not None})
        self.seen(state)
        for node, slots in kept.tinted.items():   # (every material that can be there, told each of what they are: one switch puts it on, and another colours it)
            given = self.given.get(node, {})
            for guid in {ref[0] for slot in slots for ref in (self.worn(node, slot), *worn.get(node, {}).get(slot, ())) if ref and ref[0] in kept.materials}:
                self.reader.stop()
                for props in ((), *self.told.get(node, ())):
                    self.needs(unitymaterials.look(unitymaterials.told(kept.materials[guid], {**given, **dict(props)})))
        kept.pictures = list(self.pictures)

    def carries(self) -> set[Node]:
        """What moves something you see when it's moved: each mesh, each bone one is on, and what those are in."""
        if self._carries is None:
            seen = [n for n in self.within if n.mesh or n.particles is not None]
            models = {n.whose for n in seen if n.mesh and (n.skinned or n.bones) and n.whose is not None}   # (one of a model's own: on that's bones)
            out = self._carries = set()
            for node in [*seen, *(b for n in seen for b in n.bones or [] if b is not None), *(n for n in self.within if n.whose in models and n not in models)]:
                while node is not None and node is not self.top and node not in out:
                    out.add(node)
                    node = node.parent
        return self._carries

    def movable(self, n: int, path: str, kind: str) -> Node | None:
        """What one of the animators moves, turns or sizes (animators.Live.moved()), when that can be seen. The bones of a body are moved and
        turned by its walking and standing, that aren't followed here, whatever these say: they're only sized."""
        node = self.at(self.fx[n][0], path) if n < len(self.fx) else None
        return node if node in self.carries() and (kind == animators.SIZE or node not in self.humans) else None

    def apart(self, on: _Seen, off: _Seen) -> list[Node]:
        """What's somewhere else, turned another way or another size by on than by off."""
        def far(a, b) -> bool:
            """Are two places apart?"""
            return any(abs(x - y) > 1e-5 for x, y in zip(a[0], b[0])) or any(abs(x - y) > 1e-4 for x, y in zip(a[2], b[2])) or \
                abs(sum(x * y for x, y in zip(a[1], b[1]))) < 1 - 1e-7
        return [node for node in dict.fromkeys([*on.moves, *off.moves])
                if far(on.moves.get(node) or (node.at, node.turn, node.size), off.moves.get(node) or (node.at, node.turn, node.size))]

    def whole(self, guid: str) -> unitymaterials.Material | None:
        """A material, with what it takes from those it's a variant of, worked out once."""
        if guid not in self.wholes:
            held = self.material(guid)
            self.wholes[guid] = unitymaterials.whole_of(held, self.material) if held else None
        return self.wholes[guid]

    def look(self, node: Node, slot: int, seen: _Seen) -> dict | None:
        """What one of a mesh's materials looks like, as the animators have it."""
        ref = seen.swaps.get((node, slot), self.worn(node, slot))
        m = self.whole(ref[0]) if ref and ref[0] else None
        return unitymaterials.look(unitymaterials.told(m, {**self.given.get(node, {}), **{p: v for (n, p), v in seen.props.items() if n is node}})) if m else None

    def needs(self, look: dict | None) -> None:
        """Have the pictures of how a material looks be kept."""
        self.pictures.update(dict.fromkeys(unitymaterials.shown(look) if look else ()))

    def tints(self, on: _Seen, off: _Seen) -> list[tuple[Node, int]]:
        """The materials that look another way by on than by off, as they're told: those that are another material altogether aren't among them."""
        out = []
        for node in dict.fromkeys(n for n, p in [*on.props, *off.props] if on.props.get((n, p)) != off.props.get((n, p))):
            for slot in range(len(self.worn_before.get(node, ()))):
                look, was = self.look(node, slot, on), self.look(node, slot, off)
                if look != was:
                    self.needs(look)
                    if on.swaps.get((node, slot), self.worn(node, slot)) == off.swaps.get((node, slot), self.worn(node, slot)):
                        out.append((node, slot))
        return out

    def changed(self, state: dict, param: str, value: float, whose: int) -> dict:
        """The settings, with one changed as the menu of whose does."""
        out = {k: dict(v) for k, v in state.items()}
        self.live.set(out, param, value, whose)
        for one in self.asked.values() if not whose else ():
            for other, to in one.also.items() if one.param == param else ():
                self.live.set(out, other, to if abs(value) > 0.5 else 0.0, 0)
        return out

    def items(self) -> list[tuple[str, str, float, int, int]]:
        """[(a toggle's, a button's or a slider's place in the menu, its setting, what it sets it to, whose it is, its kind)]."""
        out: list[tuple[str, str, float, int, int]] = []
        seen: set[str] = set()
        there: dict[str, str] = {}   # {a menu's GUID: where it is}

        def walk(guid: str, at: str, whose: int, deep: int) -> None:
            """One menu, and those in it."""
            if not guid or guid in seen or deep > MAX_DEEP:
                return
            seen.add(guid)
            there.setdefault(guid, at)
            for thing in self.reader.things(guid).values():
                for c in dicts(thing.fields.get("controls")) if thing.kind == animators.SCRIPT else ():
                    if len(out) >= MAX_ITEMS:
                        return
                    name = "/".join(p for p in (at, added.plain_name(text(c.get("name")))) if p)
                    kind, param = whole(c.get("type")), text(c["parameter"].get("name")) if isinstance(c.get("parameter"), dict) else ""
                    if kind == SUBMENU:
                        walk(pointer(c.get("subMenu"))[0], name, whose, deep + 1)
                    elif kind in (BUTTON, TOGGLE) and param:
                        value = num(c.get("value"), 1.0)
                        if abs(value) > 1e-6:
                            out.append((name or param, param, value, whose, kind))
                    elif kind == RADIAL:
                        held = dicts(c.get("subParameters"))
                        param = text(held[0].get("name")) if held else ""
                        if param:
                            out.append((name or param, param, 1.0, whose, kind))
                    elif kind in _AXES:   # (each way a slider of its own)
                        for way, held in zip(_AXES[kind], dicts(c.get("subParameters"))):
                            param = text(held.get("name"))
                            if param:
                                out.append((f"{name or param} ({way})", param, 1.0, whose, TWO_AXIS if kind == TWO_AXIS else RADIAL))
            seen.discard(guid)   # (one menu can be in two places: it's in both)
        for at, guid, whose in self.menus:
            walk(guid, at, self.whose.get(whose, -1), 0)
        asked = list(self.added.asked) if self.added is not None else []
        if self.added is not None:
            menus, own = self.added.installed(there)
            for at, guid in menus:
                walk(guid, at, 0, 0)
            asked += own
        found: dict[str, tuple] = {}   # (two of a menu's can have one name: each is there, the second with a number)
        for one in [i for i in out if i[3] >= 0] + asked:
            item = one if isinstance(one, tuple) else (one.name, one.param, one.value, 0, one.kind)
            name, n = item[0], 1
            while name in found and found[name][1:] != item[1:]:
                n += 1
                name = f"{item[0]} ({n})"
            if name not in found:
                found[name] = (name, *item[1:])
                if item is not one:
                    self.asked[name] = one
        return list(found.values())

    def seen(self, state: dict) -> _Seen:
        """What the animators leave shown, and shape keys at, with their settings as state has them."""
        out = _Seen()
        out.shows, keys = self.live.seen(state, self.where, lambda node: self.before[0].get(node, node.shows),
                                         lambda node, name: self.key(node, name, self.before[1]), lambda node: node.size, out.props, out.swaps, self.setting)
        out.keys, out.moves = keys, self.live.moved(state, self.movable, lambda node: (node.at, node.turn, node.size))
        told: dict[Node, list] = {}
        for (node, name), value in out.props.items():
            told.setdefault(node, []).append((name, value))
        for node, props in told.items():
            self.told.setdefault(node, {})[tuple(sorted(props))] = None
        return out

    def setting(self, node: Node, name: str) -> float:
        """What a setting of a mesh's materials is, before its animators: as what's set as the avatar is built has it, or its materials do."""
        held = self.given.get(node, {})
        if name in held:
            return held[name]
        if (node, name) not in self.settings_:
            those = (unitymaterials.value_of(m, name) for ref in self.worn_before.get(node, node.materials or ()) for m in [self.whole(ref[0])] if m is not None)
            self.settings_[(node, name)] = next((v for v in those if v is not None), 0.0)
        return self.settings_[(node, name)]

    def worn(self, node: Node, slot: int) -> tuple[str, int] | None:
        """The material a mesh has on one of its slots, as it is before its animators."""
        held = self.worn_before.get(node)
        return held[slot] if held is not None and 0 <= slot < len(held) else None

    def cuts(self, on: _Seen, off: _Seen) -> list[tuple[Node, dict, set, set]]:
        """For each material that leaves tiles out, that the animators tell anything: (its mesh, it, what it leaves out by on, by off)."""
        told = {node for node, _ in on.props} | {node for node, _ in off.props}
        out = []
        for node, held in self.tilings().items():
            if node not in told:
                continue
            mine = lambda seen: {**self.given.get(node, {}), **{p: v for (n, p), v in seen.props.items() if n is node}}   # noqa: E731,B023
            out += [(node, t, cut_of(t, mine(on)), cut_of(t, mine(off))) for t in held]
        return out

    def tilings(self) -> dict[Node, list[dict]]:
        """The materials of the avatar's meshes that can leave tiles out, as cut_of() has them: read once."""
        if self._tilings is None:
            self._tilings = {}
            for node in self.within:
                for slot, (guid, _) in enumerate(node.materials or [] if node.mesh else []):
                    m = self.whole(guid)
                    if m is None:
                        continue
                    on = lambda name, m=m: (m.floats.get(name) or 0) > 0.5   # noqa: E731
                    for by, uv, used in ((DISCARD, "_UDIMDiscardUV", on("_EnableUDIMDiscardOptions") or on("_UDIMDiscardCompile")),
                                         (DISSOLVE, "_UVTileDissolveUV", on("_EnableDissolve") and on("_UVTileDissolveEnabled"))):
                        if used:
                            self._tilings.setdefault(node, []).append({
                                "slot": slot, "uv": min(max(whole(m.floats.get(uv)), 0), 3), "own": unitymaterials.plain(m.tags.get("thry_rename_suffix") or m.name), "by": by,
                                "off": {n: v for n, v in m.floats.items() for found in [_TILE.fullmatch(n)] if found and found[1] == by and not found[4]},
                                "only": sorted(n[:-8] for n, v in m.tags.items() if n.endswith("Animated") and v == "2" and _TILE.fullmatch(n[:-8]))})
        return self._tilings

    def where(self, n: int, path: str) -> tuple:
        """(the node a path of one of the animators names, the same when it has a mesh), either None."""
        node = self.at(self.fx[n][0], path) if n < len(self.fx) else None
        return node, node if node is not None and node.mesh else None

    # ------------------------------------------------------------------ Modular Avatar's own

    def modular(self) -> None:
        """Its Object Toggles and Shape Changers: each does what it says while the object it's on is active, and the menu item
        it's under is on. (Known by their fields: they're scripts like any other in the file.)"""
        for c in self.scripts:
            objects, shapes = [o for o in dicts(c.fields.get("m_objects")) if "Active" in o], dicts(c.fields.get("m_shapes"))
            if not objects and not shapes or self.added is not None and id(c) in self.added.reacts:   # (one a menu item switches has an animator: added.py)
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
        for node, held in self.tilings().items():
            for t in held:
                gone = cut_of(t, self.set.get(node, {}))
                if gone:
                    self.out.cut.setdefault(node, []).append((t["slot"], t["uv"], gone))

def _left_out(node: Node | None) -> bool:
    """Is this, or something it's in, only for the editor? None of it is in the game, nor does what's on it do anything."""
    while node is not None:
        if node.tag == EDITOR_ONLY:
            return True
        node = node.parent
    return False
