"""What a Unity prefab comes to: its objects as they'd stand in a scene, without Unity.

A prefab rarely holds much itself. It says which models and other prefabs it's made of, and what's different: a material
swapped, a part hidden, a shape key set, a jacket put on. Those can be nested any number deep. open_prefab() works it all
out: a tree of nodes, each with where it is, whether it shows, its mesh (which model's, and which part of it), its
materials in slot order, its shape keys, its bones, and what joins an outfit to an avatar (VRCFury's and Modular Avatar's
own components). Nothing is run, and nothing is opened but what the prefab names, through Files. Plain Python, shared by
Look inside and Hoard for Blender.
"""
from __future__ import annotations

import collections
import re

from . import fbxparts, particles, unityyaml
from .unityyaml import num, whole

MAX_NESTED = 24                  # prefabs in prefabs
MAX_THINGS = 400_000             # objects a prefab may come to
MAX_PREFAB = 256 << 20           # a prefab larger than this isn't read
MAX_MODEL = 2 << 30
_BIG = 0x7FFFFFFFFFFFFFFF
GAME_OBJECT, TRANSFORM, MESH_RENDERER, MESH_FILTER, SKINNED, SCRIPT, INSTANCE, LODS, RECT = 1, 4, 23, 33, 137, 114, 1001, 205, 224
# Unity's own constraints: each is a script like any other here, whose GUID is this word and what kind it is (constraints.py)
CONSTRAINT = "unity's "
CONSTRAINTS = {1773428102: "parent", 1818360608: "position", 1818360609: "rotation", 1818360610: "scale", 895512359: "aim", 1183024399: "look"}
PARTICLES = (particles.SYSTEM, particles.RENDERER)
NOTHING = ("", 0)
BUILT_IN = "0000000000000000e000000000000000"   # Unity's own meshes, which no file has
SHAPES = {10202: "Cube", 10206: "Cylinder", 10207: "Sphere", 10208: "Capsule", 10209: "Plane", 10210: "Quad"}
# What a scene (or a prefab) can hold that isn't a model, and isn't brought in: counted, so it can be said (Prefab.left)
LEFT_OUT = {108: "light", 20: "camera", 218: "terrain", 215: "reflection probe", 220: "light probe group", 82: "sound",
            212: "sprite", 120: "line", 96: "trail", 102: "3D text", 223: "UI canvas", 328: "video", 182: "wind zone"}
SCENE_ROOTS = 1660057539         # a scene's own list of its top objects, in the order Unity shows them (Unity 2022 and newer)
UDON = "serializedProgramAsset:"  # what each of a VRChat world's scripts has, that nothing here reads: often most of a world scene


class CantOpen(ValueError):
    """Why a prefab can't be read, in words for the page or the panel."""


class Files:
    """Where a prefab's parts come from: a Unity package, a project, a folder. Each is asked for by its GUID."""

    def path(self, guid: str) -> str:
        """Its path in the project ("Assets/..."), or "" when it isn't here."""
        raise NotImplementedError

    def data(self, guid: str, limit: int) -> bytes | None:
        """What's in it, or None when it isn't here, or is larger than limit."""
        raise NotImplementedError

    def meta(self, guid: str) -> str:
        """Its .meta, or ""."""
        raise NotImplementedError


class Node:
    """A GameObject: name, shows (it's active itself), parent, children, at/turn/size (its position, rotation x y z w and
    scale in its parent, as Unity has them), tag, and what's on it: mesh ((the model's or mesh asset's GUID, its number)),
    materials ([(GUID, number)], in slot order; None as the model has them), shapes ({n: 0 to 100}), draws (its renderer is
    on), skinned, bones ([Node or None]), root (its root bone), scripts ([(GUID, fields)]), lod (0, or which level of detail
    this is), particles (a particle system's, and what draws it: particles.lean() of each; or None). One that's a model's: model (its GUID), part (its place in the model, "" for the model itself), whose (the
    model's own top node), own (its position, rotation and scale as the model has it), and moved ({the name of a bone its mesh is on in the
    model: the bone a prefab puts it on instead})."""
    __slots__ = ("name", "shows", "parent", "children", "at", "turn", "size", "tag", "mesh", "materials", "shapes", "draws",
                 "skinned", "bones", "root", "scripts", "lod", "particles", "model", "part", "whose", "own", "ids", "rect", "moved")

    def __init__(self, name: str = ""):
        self.name, self.shows, self.parent, self.children = name, True, None, []
        self.at, self.turn, self.size = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0], [1.0, 1.0, 1.0]
        self.tag, self.mesh, self.materials, self.shapes = "", None, None, {}
        self.draws, self.skinned, self.bones, self.root, self.scripts, self.lod = True, False, None, None, [], 0
        self.particles: tuple[dict, dict] | None = None
        self.model, self.part, self.whose, self.own, self.ids, self.rect = None, "", None, None, (), False
        self.moved: dict[str, Node] = {}

    def walk(self):
        """This node and every one under it."""
        waiting = [self]
        while waiting:
            node = waiting.pop()
            yield node
            waiting += node.children[::-1]

    @property
    def seen(self) -> bool:
        """Is it something to see: a mesh, or a particle system?"""
        return self.mesh is not None or self.particles is not None

    @property
    def visible(self) -> bool:
        """Does it show: it, and everything it's in, is active, and its renderer is on?"""
        node = self
        while node is not None:
            if not node.shows:
                return False
            node = node.parent
        return self.draws


class Prefab:
    """root (or roots, of a scene), missing ({GUID: what it is, "a model", "a prefab"...}), models (GUIDs, in the order they come),
    odd (what couldn't be read, or what isn't one it reads: [(name, why)]), parts ({a model's GUID: fbxparts.numbers of it}), by_number ({an object's number:
    the node it's on}), stand_ins ({(the number of a prefab it uses, an object's number there): its number here, where the prefab gives it one}),
    shapes ({a model: {the node with a mesh: its shape keys' names, in order}}) rest ({a model: {(a node's name,
    whether it has a mesh): [where each it's in, and it, is in the one above, the top one first]}}, in the model's own size; a model that
    Unity takes for its only top node has where that is under ("", False)), binds ({a model: {(a mesh's node's name, or "", a bone's name): (a 4 by 4
    matrix, how many nodes below it)}}: where a bone was in the model as its meshes were put on it, for that mesh or for all, which needn't be
    where it rests; for a bone that has none, the nearest it's in that has), sizes ({a model: how many times that Unity makes it}), set_keys (the models whose shape keys start as their file has them, not at 0),
    left ({what it holds that isn't brought in, by LEFT_OUT's names: how many}, as it begins: a light on something taken out isn't)
    and unfound ([(the name of what a prefab uses, the field)]: a shape key a prefab sets on a part of what it uses that isn't there, or that Hoard couldn't find)."""

    def __init__(self):
        self.roots: list[Node] = []
        self.missing: dict[str, str] = {}
        self.models: list[str] = []
        self.odd: list[tuple[str, str]] = []
        self.parts: dict[str, dict] = {}
        self.shapes: dict[str, dict[str, list[str]]] = {}
        self.rest: dict[str, dict[tuple[str, bool], list]] = {}
        self.binds: dict[str, dict[tuple[str, str], tuple]] = {}
        self.sizes: dict[str, float] = {}
        self.set_keys: set[str] = set()
        self.by_number: dict[int, Node] = {}
        self.stand_ins: dict[tuple[int, int], int] = {}
        self.left: dict[str, int] = {}
        self.unfound: list[tuple[str, str]] = []

    @property
    def nodes(self):
        """Every node."""
        return [n for r in self.roots for n in r.walk()]

    def at(self, number: int, instance: int = 0) -> Node | None:
        """The node an object is on, by its number: in the prefab itself, or in what one of the prefabs it uses (instance: that one's
        number here) has it as."""
        return self.by_number.get(self.stand_ins.get((instance, number), (instance ^ number) & _BIG) if instance else number)


class _Thing:
    """An object of a prefab as it's worked out: what it is, its own part of a Node, and the objects it names, by number."""
    __slots__ = ("kind", "node", "holder", "father", "fields", "script", "gone", "refs", "was", "on")

    def __init__(self, kind: int):
        self.kind, self.node, self.holder, self.father, self.fields, self.script = kind, None, 0, 0, None, ("", 0)
        self.gone, self.refs, self.was, self.on = False, None, (), True


class _Asset:
    """A prefab or a model worked out: things {number: _Thing}, top (the number of its first Transform), and stand_ins (as
    Prefab's)."""

    def __init__(self):
        self.things: dict[int, _Thing] = {}
        self.top = 0
        self.stand_ins: dict[tuple[int, int], int] = {}
        self.order: list[int] = []        # a scene's top objects, in Unity's order: their Transforms', or PrefabInstances', numbers
        self.tops: dict[int, int] = {}    # {a PrefabInstance's number: its top Transform's number here}


def _ref(value) -> tuple[str, int]:
    """{fileID: n, guid: g} as (g, n): g is "" for one in the same file."""
    if not isinstance(value, dict):
        return NOTHING
    return str(value.get("guid") or ""), whole(value.get("fileID"))


def _three(value, otherwise) -> list[float]:
    """A position's or a size's three numbers (or a turn's four), each otherwise's where it isn't there."""
    return [num(value.get(k), o) for k, o in zip("xyzw", otherwise)] if isinstance(value, dict) else list(otherwise)


def _here(value, change):
    """A script's fields with each number of an object in the same file changed to what it is in the file that uses it."""
    if isinstance(value, dict):
        if "fileID" in value and not value.get("guid"):
            n = whole(value["fileID"])
            return {**value, "fileID": str(change(n))} if n else value
        return {k: _here(v, change) for k, v in value.items()}
    if isinstance(value, list):
        return [_here(v, change) for v in value]
    return value


_MANAGED = re.compile(r"managedReferences\[(-?\d+)\]\.")
_STEP = re.compile(r"([^.\[\]]+)|\[(\d+)\]")


def _put(fields: dict, path: str, value) -> None:
    """Set one of a script's fields, by its path as an override names it: content.links.Array.data[0].name; or, of what it keeps
    by number, managedReferences[1234].defaultOn."""
    managed = _MANAGED.match(path)
    if managed:
        held = fields.get("references")
        for r in (held.get("RefIds") or []) if isinstance(held, dict) else []:
            if isinstance(r, dict) and str(r.get("rid")) == managed[1] and isinstance(r.get("data"), dict):
                _put(r["data"], path[managed.end():], value)
        return
    steps = [int(n) if n else name for name, n in _STEP.findall(path.replace(".Array.data[", "[").replace(".Array.size", ".*size"))]
    at = fields
    for k, step in enumerate(steps):
        last, then = k == len(steps) - 1, steps[k + 1] if k + 1 < len(steps) else None
        if step == "*size":
            return
        if isinstance(step, int):
            if not isinstance(at, list) or step > 10_000:
                return
            while len(at) <= step:
                at.append({} if not last else "")
        elif not isinstance(at, dict):
            return
        if last:
            at[step] = value
            return
        held = at.get(step) if isinstance(at, dict) else at[step]
        if then == "*size":
            return
        if not isinstance(held, (dict, list)):
            held = [] if isinstance(then, int) else {}
            at[step] = held
        at = held


def _up(node: fbxparts.Node) -> list[fbxparts.Node]:
    """A model's node and all it's in, the top one first."""
    out = [node]
    while out[-1].parent is not None:
        out.append(out[-1].parent)
    return out[::-1]


class _Opener:
    """Works prefabs out, each once."""

    def __init__(self, files: Files, out: Prefab, tell=lambda name: None, stop=lambda: None):
        self.files, self.out, self.tell, self.stop = files, out, tell, stop
        self.assets: dict[str, _Asset | None] = {}
        self.parts: dict[str, dict] = {}
        self.count = 0

    # ------------------------------------------------------------------ what's asked for by GUID

    def asset(self, guid: str, deep: int, sort: str = "a prefab") -> _Asset | None:
        """A prefab or a model, worked out; None when it isn't here or can't be read."""
        if guid in self.assets:
            return self.assets[guid]
        self.assets[guid] = None   # (one that's in itself: nothing)
        if deep > MAX_NESTED:
            raise CantOpen("It has too many prefabs inside each other.")
        self.stop()
        path = self.files.path(guid)
        if not path:
            self.out.missing.setdefault(guid, sort)
            return None
        name = path.rsplit("/", 1)[-1]
        self.tell(name)
        ending = name.lower().rsplit(".", 1)[-1]
        try:
            if ending == "prefab":
                data = self.files.data(guid, MAX_PREFAB)
                if data is None:
                    raise unityyaml.Unreadable("it's too large")
                self.assets[guid] = self.prefab(data.decode("utf-8", "replace"), deep)
            elif ending == "fbx":
                self.assets[guid] = self.model(guid)
            else:
                self.assets[guid] = self.plain(guid, name)
                self.out.odd.append((name, "it's a kind of model Hoard doesn't read the parts of"))
        except (unityyaml.Unreadable, fbxparts.NotAModel) as e:
            self.out.odd.append((name, str(e)))
        return self.assets[guid]

    def plain(self, guid: str, name: str) -> _Asset:
        """A model that isn't an .fbx (a .blend, an .obj): the whole of it, as one node."""
        out, node = _Asset(), Node(name.rsplit(".", 1)[0])
        node.model, node.whose = guid, None
        out.things[919132149155446097], out.things[-8679921383154817045] = self.pair(node, 919132149155446097, 0)
        out.top = -8679921383154817045
        if guid not in self.out.models:
            self.out.models.append(guid)
        return out

    @staticmethod
    def pair(node: Node, holder: int, father: int) -> tuple[_Thing, _Thing]:
        """A GameObject and its Transform."""
        thing, transform = _Thing(GAME_OBJECT), _Thing(TRANSFORM)
        thing.node = transform.node = node
        thing.holder = transform.holder = holder
        transform.father = father
        return thing, transform

    def binds(self, guid: str, model: fbxparts.Model, unit: float, axes, baked: bool) -> None:
        """Where a model's bones were as its meshes were put on them."""
        out, near = self.out.binds.setdefault(guid, {}), {}
        for node in model.nodes:
            for bone, there in node.binds.items():
                out.setdefault((node.name, bone.name), (fbxparts.stood(there, unit, axes, baked), 0))
            above = near.get(node.parent)
            if node.bind is not None:
                near[node] = (fbxparts.stood(node.bind, unit, axes, baked), 0)
            elif above is not None:
                near[node] = (above[0], above[1] + 1)
            if node in near and node.mesh is None:
                out.setdefault(("", node.name), near[node])

    def model(self, guid: str) -> _Asset:
        """A model's nodes, under the numbers Unity gives them."""
        data = self.files.data(guid, MAX_MODEL)
        if data is None:
            raise fbxparts.NotAModel("it's too large")
        model, meta = fbxparts.read(data), self.files.meta(guid)
        del data
        numbers = fbxparts.numbers(model, meta)
        self.parts[guid] = numbers
        if guid not in self.out.models:
            self.out.models.append(guid)
        by = {}
        for n, (kind, place) in numbers.items():
            by.setdefault((kind, place), n)
        remap = self.remapped(meta)
        self.out.shapes[guid], rest = {n.name: list(n.shapes) for n in model.nodes if n.mesh is not None}, self.out.rest.setdefault(guid, {})
        out, metres, alone = _Asset(), fbxparts.metres(model, meta), fbxparts.one_root(model, meta)
        unit, axes, baked = fbxparts.metres(model), fbxparts.axes(model), bool(re.search(r"^\s+bakeAxisConversion: 1", meta, re.M))
        self.out.sizes[guid] = metres / unit
        self.binds(guid, model, unit, axes, baked)

        def stands(node: fbxparts.Node, scale: float):
            """Where Unity has a node in what it's in."""
            held = fbxparts.place(node, scale)
            return fbxparts.turned(held, axes, baked) if axes and (baked or node.parent is None) else held

        if re.search(r"^\s+importBlendShapeDeformPercent: 1", meta, re.M):
            self.out.set_keys.add(guid)
        name = self.files.path(guid).rsplit("/", 1)[-1].rsplit(".", 1)[0]
        top = Node(name)
        top.model, top.whose, top.own = guid, None, ([0.0] * 3, [0.0, 0.0, 0.0, 1.0], [1.0] * 3)
        if alone:
            rest[("", False)] = [stands(model.roots[0], unit)]
        holder = by.get(("GameObject", ""), 919132149155446097)
        out.top = by.get(("Transform", ""), -8679921383154817045)
        if not alone:
            out.things[holder], out.things[out.top] = self.pair(top, holder, 0)
        fake = -1
        for node in model.nodes:
            self.count += 1
            if self.count > MAX_THINGS:
                raise CantOpen("It has too many objects.")
            path = node.path[1:] if alone else node.path
            place = "/".join(path)
            made = top if alone and not path else Node(node.name)
            made.model, made.part, made.whose = guid, place, None if made is top else top
            made.at, made.turn, made.size = stands(node, metres)
            made.own = (list(made.at), list(made.turn), list(made.size))
            rest.setdefault((node.name, node.mesh is not None), [stands(n, unit) for n in _up(node)])
            g, t = by.get(("GameObject", place)), by.get(("Transform", place))
            if g is None or g in out.things and made is not top:
                fake -= 1
                g, t = fake * 2, fake * 2 - 1
            t = t if t is not None else g * 2 + 1
            above = by.get(("Transform", "/".join(path[:-1])), out.top) if path else 0
            out.things[g], out.things[t] = self.pair(made, g, above)
            if node.mesh is not None:
                made.mesh = (guid, by.get(("Mesh", node.name), 0))
                made.skinned = node.skinned or bool(node.shapes)
                slots = [n for n in node.drawn if n < len(node.materials)]   # (in Unity's order: a slot no face uses has no number)
                made.materials = [remap.get(m, (guid, by.get(("Material", m), 0))) for m in ([node.materials[n] for n in slots] or node.materials)]
                for kind, called in ((SKINNED, "SkinnedMeshRenderer"), (MESH_RENDERER, "MeshRenderer"), (MESH_FILTER, "MeshFilter")):
                    number = by.get((called, place))
                    if number is not None:
                        thing = _Thing(kind)
                        thing.node, thing.holder = made, g
                        if kind == SKINNED:   # (its bones, as Unity numbers them: in the order the model's file has them)
                            thing.refs = {"bones": [], "root": 0, "named": [b.name for b in node.binds], "moved": {}}
                        out.things[number] = thing
        return out

    @staticmethod
    def remapped(meta: str) -> dict[str, tuple[str, int]]:
        """{a material's name in the model: the Unity material it's been given}."""
        found = re.findall(r"type: UnityEngine:Material[ ]*\r?\n[ ]+assembly: [^\n]*\n[ ]+name: ([^\n]*)\n[ ]+second: \{fileID: (-?\d+), "
                           r"guid: ([0-9a-f]{32})", meta)
        return {unityyaml.unquoted(name): (guid, int(n)) for name, n, guid in found}

    # ------------------------------------------------------------------ a prefab's own file

    def prefab(self, text: str, deep: int) -> _Asset:
        """A prefab's (or a scene's) objects, with what it's made of put in and changed as it says."""
        out, instances = _Asset(), []
        stand_ins = out.stand_ins
        renderers, transforms = [], []
        for thing in unityyaml.objects(text):
            self.count += 1
            if self.count > MAX_THINGS:
                raise CantOpen("It has too many objects.")
            if thing.stripped:
                f = thing.fields
                stand_ins[(_ref(f.get("m_PrefabInstance"))[1], _ref(f.get("m_CorrespondingSourceObject"))[1])] = thing.id
                continue
            if thing.kind == INSTANCE:
                instances.append(thing)
                continue
            if thing.kind in LEFT_OUT:   # (kept only to be counted: it goes, as anything does, with what it's on)
                out.things[thing.id] = made = _Thing(thing.kind)
                made.holder = _ref(thing.fields.get("m_GameObject"))[1]
                continue
            if thing.kind in PARTICLES:   # (a curve in one can be most of its file: only what's used is kept)
                out.things[thing.id] = made = _Thing(thing.kind)
                made.holder, made.fields = _ref(thing.fields.get("m_GameObject"))[1], particles.lean(thing.kind, thing.fields)
                thing.forget()
                continue
            if thing.kind == SCENE_ROOTS:
                out.order = [_ref(r)[1] for r in thing.fields.get("m_Roots") or [] if isinstance(r, dict)][:MAX_THINGS]
                continue
            if thing.kind not in (GAME_OBJECT, TRANSFORM, RECT, MESH_RENDERER, MESH_FILTER, SKINNED, SCRIPT, LODS) and thing.kind not in CONSTRAINTS:
                continue
            if thing.kind == SCRIPT and thing.mentions(UDON):   # (passed by unread: the memory it would take is what matters in a big world)
                continue
            made = _Thing(TRANSFORM if thing.kind == RECT else SCRIPT if thing.kind in CONSTRAINTS else thing.kind)
            out.things[thing.id] = made
            if made.kind == SCRIPT:
                made.script = (CONSTRAINT + CONSTRAINTS[thing.kind], 0) if thing.kind in CONSTRAINTS else thing.script
                made.fields = dict(thing.fields)
                made.holder = _ref(made.fields.get("m_GameObject"))[1]
                made.on = str(made.fields.get("m_Enabled", "1")) != "0"
                continue
            f = thing.fields
            if thing.kind == GAME_OBJECT:
                node = made.node = Node(str(f.get("m_Name", "")))
                node.shows, node.tag, made.holder = str(f.get("m_IsActive", "1")) != "0", str(f.get("m_TagString", "")), thing.id
                continue
            made.holder = _ref(f.get("m_GameObject"))[1]
            if made.kind == TRANSFORM:
                made.father = _ref(f.get("m_Father"))[1]
                made.fields = (_three(f.get("m_LocalPosition"), (0, 0, 0)), _three(f.get("m_LocalRotation"), (0, 0, 0, 1)),
                               _three(f.get("m_LocalScale"), (1, 1, 1)), thing.kind == RECT)
                transforms.append(made)
            else:
                made.fields = f
                renderers.append(made)
        for made in transforms:
            holder = out.things.get(made.holder)
            if holder is not None and holder.node is not None:
                made.node = holder.node
                made.node.at, made.node.turn, made.node.size, made.node.rect = made.fields
            made.fields = None
        for made in renderers:
            holder = out.things.get(made.holder)
            node = made.node = holder.node if holder is not None else None
            if node is not None:
                self.draws(made, node)
            else:   # (on an object that's in a prefab this one uses: put on it below, once that's here)
                continue
            made.fields = made.fields if made.kind == LODS else None
        for thing in instances:
            self.instance(out, thing, stand_ins, deep)
        for made in renderers:
            if made.node is None:
                holder = out.things.get(made.holder)
                if holder is not None and holder.node is not None:
                    made.node = holder.node
                    self.draws(made, made.node)
        self.taken_out(out.things)
        out.top = next((n for n, t in out.things.items() if t.kind == TRANSFORM and not t.gone and not out.things.get(t.father)), 0)
        return out

    @staticmethod
    def taken_out(things: dict[int, _Thing]) -> None:
        """An object a prefab takes out goes with all that's on it and in it, for every prefab that uses this one."""
        gone = [n for n, t in things.items() if t.kind == GAME_OBJECT and t.gone]
        if not gone:
            return
        inside: dict[int, list[_Thing]] = {}
        on: dict[int, list[_Thing]] = {}
        for t in things.values():
            on.setdefault(t.holder, []).append(t)
            if t.kind == TRANSFORM and t.father in things:
                inside.setdefault(things[t.father].holder, []).append(t)
        seen = set()
        while gone:
            n = gone.pop()
            if n not in seen:
                seen.add(n)
                for t in on.get(n, ()):
                    t.gone = True
                gone += [t.holder for t in inside.get(n, ())]

    def draws(self, made: _Thing, node: Node) -> None:
        """What a renderer, or a mesh filter, says of its node."""
        f = made.fields
        if made.kind == MESH_FILTER:
            node.mesh = _ref(f.get("m_Mesh"))
        elif made.kind in (MESH_RENDERER, SKINNED):
            node.draws = str(f.get("m_Enabled", "1")) != "0"
            node.materials = [_ref(m) for m in f.get("m_Materials") or [] if isinstance(m, dict)]
            if made.kind == SKINNED:
                node.skinned, node.mesh = True, _ref(f.get("m_Mesh"))
                weights = f.get("m_BlendShapeWeights")
                node.shapes = {n: num(w) for n, w in enumerate(weights) if num(w)} if isinstance(weights, list) else {}
                made.refs = {"bones": [_ref(b)[1] for b in f.get("m_Bones") or []] if isinstance(f.get("m_Bones"), list) else [],
                             "root": _ref(f.get("m_RootBone"))[1]}

    # ------------------------------------------------------------------ one prefab, or model, in another

    def instance(self, out: _Asset, thing: unityyaml.Thing, stand_ins: dict, deep: int) -> None:
        """What a prefab uses put into it: every object copied, under the number it has here, and changed as this says."""
        f = thing.fields
        guid = _ref(f.get("m_SourcePrefab") or f.get("m_ParentPrefab"))[0]
        source = self.asset(guid, deep + 1, "a prefab or a model") if guid else None
        changes = f.get("m_Modification") if isinstance(f.get("m_Modification"), dict) else {}
        if source is None:
            node = Node(self.said(changes, "m_Name") or "Missing")
            number = thing.id * 4 + 1
            out.things[number], out.things[number + 1] = self.pair(node, number, _ref(changes.get("m_TransformParent"))[1])
            return
        here: dict[int, int] = {}

        def number(n: int) -> int:
            """What an object of the source is numbered here."""
            if n not in here:
                here[n] = stand_ins.get((thing.id, n), (thing.id ^ n) & _BIG)
            return here[n]
        nodes: dict[int, Node] = {}

        def copied(node: Node | None) -> Node | None:
            """This prefab's own copy of a node."""
            if node is None:
                return None
            if id(node) not in nodes:
                new = nodes[id(node)] = Node(node.name)
                for k in ("shows", "tag", "mesh", "draws", "skinned", "lod", "model", "part", "own", "rect"):
                    setattr(new, k, getattr(node, k))
                new.at, new.turn, new.size = list(node.at), list(node.turn), list(node.size)
                new.materials = list(node.materials) if node.materials is not None else None
                new.shapes = dict(node.shapes)
                new.whose = copied(node.whose)
            return nodes[id(node)]
        fresh: dict[int, _Thing] = {}
        for n, old in source.things.items():
            self.count += 1
            if self.count > MAX_THINGS:
                raise CantOpen("It has too many objects.")
            if old.gone:
                continue
            new = fresh[n] = _Thing(old.kind)
            new.node, new.script, new.on = copied(old.node), old.script, old.on
            new.holder, new.father = number(old.holder) if old.holder else 0, number(old.father) if old.father and old.father in source.things else 0
            if old.fields is not None:
                new.fields = _here(old.fields, number)
            if old.refs is not None:
                new.refs = {"bones": [number(b) if b else 0 for b in old.refs["bones"]], "root": number(old.refs["root"]) if old.refs["root"] else 0,
                            "named": old.refs.get("named", []), "moved": {n: number(b) for n, b in old.refs.get("moved", {}).items()}}
            new.was = ((guid, n), *old.was[:MAX_NESTED])
        by_origin = None
        for change in changes.get("m_Modifications") or []:
            if not isinstance(change, dict):
                continue
            its, n = _ref(change.get("target"))
            target = fresh.get(n) if its in (guid, "") else None
            if target is None and its != guid:   # (named by the prefab it's really in, further down)
                if by_origin is None:
                    by_origin = {was: t for t in fresh.values() for was in t.was}
                target = by_origin.get((its, n))
            path = str(change.get("propertyPath", ""))
            if target is None and path.startswith("m_BlendShapeWeights."):
                target = self.only_skin(source, fresh)
                if target is None:
                    self.out.unfound.append((self.said(changes, "m_Name") or self.files.path(guid).rsplit("/", 1)[-1], path))
            if target is not None:
                self.change(target, path, change.get("value", ""), _ref(change.get("objectReference")))
        for gone in [*(changes.get("m_RemovedComponents") or f.get("m_RemovedComponents") or []), *(changes.get("m_RemovedGameObjects") or [])]:
            target = fresh.get(_ref(gone)[1])
            if target is not None:
                target.gone = True
                if target.kind in (MESH_RENDERER, SKINNED) and target.node is not None:
                    target.node.draws = False
        above = _ref(changes.get("m_TransformParent"))[1]
        for n, new in fresh.items():
            if new.kind == TRANSFORM and not new.father:
                new.father = above
            out.things[number(n)] = new
        if source.top in fresh:
            out.tops[thing.id] = number(source.top)

    @staticmethod
    def only_skin(source: _Asset, fresh: dict[int, _Thing]) -> _Thing | None:
        """The one skinned mesh of what a prefab uses, when it has only one: a shape key it sets on a part whose number Hoard didn't
        work out the way this Unity did can only be for that."""
        skins = [n for n, t in source.things.items() if t.kind == SKINNED]
        return fresh.get(skins[0]) if len(skins) == 1 and not source.things[skins[0]].gone else None

    @staticmethod
    def said(changes: dict, path: str) -> str:
        """The value the changes give a field, whoever's it is."""
        return next((str(c.get("value", "")) for c in changes.get("m_Modifications") or [] if isinstance(c, dict) and c.get("propertyPath") == path), "")

    @staticmethod
    def change(target: _Thing, path: str, value, ref: tuple[str, int]) -> None:
        """One of a prefab's changes to what it uses."""
        node, head = target.node, path.split(".", 1)[0]
        given = {"fileID": str(ref[1]), **({"guid": ref[0]} if ref[0] else {})} if ref[1] else value
        if target.kind == SCRIPT:
            if head == "m_Enabled":
                target.on = str(value) != "0"
            elif isinstance(target.fields, dict):
                _put(target.fields, path, given)
            return
        if target.kind in PARTICLES:
            _put(target.fields, path, given)
            return
        if node is None:
            return
        if head == "m_Name":
            node.name = str(value)
        elif head == "m_IsActive":
            node.shows = str(value) != "0"
        elif head == "m_TagString":
            node.tag = str(value)
        elif head in ("m_LocalPosition", "m_LocalRotation", "m_LocalScale") and path[-2:-1] == "." and path[-1] in "xyzw":
            held = {"m_LocalPosition": node.at, "m_LocalRotation": node.turn, "m_LocalScale": node.size}[head]
            k = "xyzw".index(path[-1])
            if k < len(held):
                held[k] = num(value, held[k])
        elif head == "m_Enabled" and target.kind in (MESH_RENDERER, SKINNED):
            node.draws = str(value) != "0"
        elif head == "m_Mesh":
            node.mesh = ref if ref[1] else None
        elif head == "m_Bones" and target.refs is not None and ref[1] and not ref[0]:   # (one that's taken away leaves the mesh where it was)
            found = re.search(r"\.Array\.data\[(\d{1,5})\]$", path)
            if found and int(found[1]) < len(target.refs["bones"]):
                target.refs["bones"][int(found[1])] = ref[1]
            elif found and int(found[1]) < len(target.refs.get("named", ())):
                target.refs["moved"][int(found[1])] = ref[1]
        elif head == "m_RootBone" and target.refs is not None and ref[1] and not ref[0]:
            target.refs["root"] = ref[1]
        elif head in ("m_Materials", "m_BlendShapeWeights"):
            found = re.search(r"\.Array\.data\[(\d{1,5})\]$", path)
            if found and head == "m_BlendShapeWeights":
                node.shapes[int(found[1])] = num(value)
            elif found:
                node.materials = node.materials if node.materials is not None else []
                while len(node.materials) <= min(int(found[1]), 200):
                    node.materials.append(NOTHING)
                if int(found[1]) < len(node.materials):
                    node.materials[int(found[1])] = ref
            elif path.endswith(".Array.size") and head == "m_Materials" and node.materials is not None:
                size = min(max(whole(value), 0), 200)
                node.materials = (node.materials + [NOTHING] * size)[:size]

    # ------------------------------------------------------------------ the tree

    def tree(self, asset: _Asset) -> list[Node]:
        """The nodes put together: what's in what, without what was taken out, with their bones and scripts."""
        things, tops = asset.things, []
        of = {n: t.node for n, t in things.items() if t.kind == TRANSFORM and t.node is not None and not t.gone}
        for n, thing in things.items():
            if thing.kind != TRANSFORM or thing.node is None or thing.gone:
                continue
            above = of.get(thing.father)
            if above is None:
                tops.append(thing.node)
            elif above is not thing.node and thing.node.parent is None:
                thing.node.parent = above
                above.children.append(thing.node)
        holders = {n: t.node for n, t in things.items() if t.kind == GAME_OBJECT}
        made: dict[int, dict] = collections.defaultdict(dict)
        for n, thing in things.items():
            node = holders.get(thing.holder)
            if node is None or thing.gone:
                continue
            if thing.kind == SCRIPT and thing.on:
                node.scripts.append((thing.script, thing.fields or {}))
            elif thing.kind in PARTICLES:
                made[id(node)][thing.kind] = thing.fields
            elif thing.kind == SKINNED and thing.refs:
                node.bones = [of.get(b) for b in thing.refs["bones"]] or None
                node.root = of.get(thing.refs["root"])
                node.moved = {thing.refs["named"][n]: of[b] for n, b in thing.refs.get("moved", {}).items() if b in of}
            elif thing.kind in LEFT_OUT:
                what = LEFT_OUT[thing.kind]
                self.out.left[what] = self.out.left.get(what, 0) + 1
            elif thing.kind == LODS and isinstance(thing.fields, dict):
                best: dict[int, int] = {}   # (one can be in several levels: it shows if it's in the nearest)
                for level, lod in enumerate(thing.fields.get("m_LODs") or []):
                    for r in (lod.get("renderers") or []) if isinstance(lod, dict) else []:
                        best.setdefault(_ref(r.get("renderer") if isinstance(r, dict) else None)[1], level)
                for number, level in best.items():
                    drawn = things.get(number)
                    if drawn is not None and drawn.node is not None:
                        drawn.node.lod = level
        for node in holders.values():
            held = made.get(id(node), {})
            if particles.SYSTEM in held and (particles.RENDERER in held or not node.mesh):
                drawn, node.mesh = held.get(particles.RENDERER, {}), None   # (one object is drawn one way: a mesh left on it isn't)
                node.particles, node.draws = (held[particles.SYSTEM], drawn), str(drawn.get("m_Enabled", "1")) != "0"
                node.materials = [_ref(m) for m in drawn.get("m_Materials") or [] if isinstance(m, dict)]
        # (what an object's number means, for what a script says: its GameObject, or anything on it)
        self.by_number = {n: node for n, t in things.items() for node in [t.node or holders.get(t.holder)] if node is not None and not t.gone}
        if asset.order:   # (a scene's, as Unity lists them; one it doesn't list comes after)
            rank = {of.get(asset.tops.get(n, n)): k for k, n in enumerate(asset.order)}
            tops.sort(key=lambda t: rank.get(t, len(rank)))
        kept, waiting = set(), list(tops)
        while waiting:   # (only what the tops lead to: never round in a circle)
            node = waiting.pop()
            if id(node) not in kept:
                kept.add(id(node))
                waiting += node.children
        return tops


def open_prefab(files: Files, guid: str = "", text: str | None = None, tell=lambda name: None, stop=lambda: None) -> Prefab:
    """A prefab worked out, by its GUID, or from its text (a scene's too). tell(name) as each file is read; stop() may raise
    to end it. Raises CantOpen."""
    out = Prefab()
    opener = _Opener(files, out, tell, stop)
    try:
        if text is None:
            data = files.data(guid, MAX_PREFAB)
            if data is None:
                raise CantOpen("It isn't there any more, or it's too large.")
            text = data.decode("utf-8", "replace")
            opener.assets[guid] = None
        asset = opener.prefab(text, 0)
    except unityyaml.Unreadable as e:
        if "text" in str(e):
            raise CantOpen("It's saved in Unity's binary form, which only Unity reads.") from e
        raise CantOpen("It couldn't be read. It may be damaged.") from e
    out.roots = opener.tree(asset)
    out.by_number, out.stand_ins = opener.by_number, asset.stand_ins
    drawn = [guid for n in out.nodes for guid, _ in ([n.mesh] if n.mesh else particles.meshes(n.particles) if n.particles else [])]
    for guid in drawn:   # (a model whose mesh is used on its own, its nodes unpacked in the prefab, is one of them too)
        if guid and guid != BUILT_IN and guid not in opener.parts and guid not in out.missing:
            path = files.path(guid)
            if not path:
                out.missing[guid] = "a model"
            elif path.lower().endswith(".fbx"):
                try:
                    opener.model(guid)
                except fbxparts.NotAModel as e:
                    opener.parts[guid] = {}
                    out.odd.append((path.rsplit("/", 1)[-1], str(e)))
            elif guid not in out.models:
                out.models.append(guid)
    out.parts = opener.parts
    used = {g for g in (*(n.model for n in out.nodes), *drawn) if g}
    out.models = [g for g in out.models if g in used]   # (not one that's only in what was taken out)
    return out
