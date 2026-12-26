"""The parts of an .fbx by name, without opening its meshes: what a Unity prefab means by a number.

A prefab names a part of a model (a bone, a mesh, a mesh's renderer) by a number Unity made from the part's place in
the model. So the model's tree is read (each node's name, what it's in, where it is) and the numbers made the same way:
the xxHash64 of a line such as "Type:Transform->//RootNode/root/Armature/Hips/Transform0". Models set up in an older
Unity have their numbers listed in their .meta instead. Only a binary .fbx's node records are read, with where each bone
was as its meshes were put on it and which material each face has; its other big arrays (points, weights) are passed by,
until shape_keys() is asked for them.
A model is a file anyone could have made, so every size it claims is checked. Plain Python, shared with Hoard for Blender.
"""
from __future__ import annotations

import math
import re
import struct
import zlib

from .unityyaml import unquoted, whole

MAX_NODES = 200_000
MAX_FACES = 20_000_000   # whose materials are read, in one model
_M = (1 << 64) - 1
_P1, _P2, _P3, _P4, _P5 = 0x9E3779B185EBCA87, 0xC2B2AE3D27D4EB4F, 0x165667B19E3779F9, 0x85EBCA77C2B2AE63, 0x27D4EB2F165667C5
_SIZES = {b"Y": ("<h", 2), b"C": ("<?", 1), b"I": ("<i", 4), b"F": ("<f", 4), b"D": ("<d", 8), b"L": ("<q", 8)}


class NotAModel(ValueError):
    """This .fbx can't be read: it's damaged, or saved as text."""


def _rol(x: int, r: int) -> int:
    """A 64-bit number's bits, moved r places round."""
    return ((x << r) | (x >> (64 - r))) & _M


def xxh64(data: bytes) -> int:
    """xxHash64 (seed 0), as a signed number."""
    n, i = len(data), 0
    if n >= 32:
        v = [(_P1 + _P2) & _M, _P2, 0, (-_P1) & _M]
        while i <= n - 32:
            for k, lane in enumerate(struct.unpack_from("<4Q", data, i)):
                v[k] = (_rol((v[k] + lane * _P2) & _M, 31) * _P1) & _M
            i += 32
        h = (_rol(v[0], 1) + _rol(v[1], 7) + _rol(v[2], 12) + _rol(v[3], 18)) & _M
        for x in v:
            h = ((h ^ ((_rol((x * _P2) & _M, 31) * _P1) & _M)) * _P1 + _P4) & _M
    else:
        h = _P5
    h = (h + n) & _M
    while i + 8 <= n:
        h = (_rol(h ^ ((_rol((struct.unpack_from("<Q", data, i)[0] * _P2) & _M, 31) * _P1) & _M), 27) * _P1 + _P4) & _M
        i += 8
    if i + 4 <= n:
        h = (_rol(h ^ ((struct.unpack_from("<I", data, i)[0] * _P1) & _M), 23) * _P2 + _P3) & _M
        i += 4
    while i < n:
        h = (_rol(h ^ ((data[i] * _P5) & _M), 11) * _P1) & _M
        i += 1
    h ^= h >> 33
    h = (h * _P2) & _M
    h ^= h >> 29
    h = (h * _P3) & _M
    h ^= h >> 32
    return h - (1 << 64) if h >> 63 else h


class Node:
    """A node of a model: name, kind ("Mesh", "LimbNode", "Null"...), its place (path, its names from the root's children
    down), parent (or None), children, props (its settings, as numbers), and what it holds: mesh (its mesh's own name),
    materials (names, in slot order), shapes (its shape keys' names, in order), drawn (the slots its faces use, in the order
    they're first used, as Unity numbers them; empty when it isn't said) and binds ({a bone: where it was, in the model, as this
    mesh was put on it}: the file's own 16 numbers). A bone has the last of those as its bind, or None."""
    __slots__ = ("name", "kind", "parent", "children", "props", "mesh", "materials", "shapes", "path", "skinned", "drawn", "binds", "bind")

    def __init__(self, name: str, kind: str, props: dict):
        self.name, self.kind, self.props = name, kind, props
        self.parent, self.children, self.mesh, self.materials, self.shapes, self.path, self.skinned = None, [], None, [], [], (), False
        self.drawn: list[int] = []
        self.binds: dict[Node, tuple] = {}
        self.bind: tuple | None = None


class Model:
    """roots (its top nodes), nodes (all of them, each before its children), clips (its animations' names), settings."""

    def __init__(self):
        self.roots: list[Node] = []
        self.nodes: list[Node] = []
        self.clips: list[str] = []
        self.settings: dict = {}


def _records(data: bytes, at: int, end: int, head: struct.Struct):
    """Each record from at to end: (its name, where its values are, how many, where what's in it is, where it ends)."""
    while at + head.size < end:
        stop, count, size, named = head.unpack_from(data, at)
        if not stop:
            return
        inside = at + head.size + named
        if stop <= at or stop > end or inside + size > stop:
            raise NotAModel("it's damaged")
        yield data[at + head.size:inside], inside, count, inside + size, stop
        at = stop


def _values(data: bytes, at: int, count: int, end: int) -> list:
    """A record's values: numbers and names; an array is passed by."""
    out = []
    for _ in range(min(count, 64)):
        kind = data[at:at + 1]
        at += 1
        if kind in _SIZES:
            form, size = _SIZES[kind]
            if at + size > end:
                raise NotAModel("it's damaged")
            out.append(struct.unpack_from(form, data, at)[0])
        elif kind in (b"S", b"R"):
            size = 4 + struct.unpack_from("<I", data, at)[0]
            if at + size > end:
                raise NotAModel("it's damaged")
            out.append(data[at + 4:at + size])
        elif kind in (b"f", b"d", b"l", b"i", b"b", b"c"):
            size = 12 + struct.unpack_from("<I", data, at + 8)[0]
            out.append(None)
        else:
            raise NotAModel("it's damaged")
        at += size
    return out


def _array(data: bytes, at: int, end: int, kind: bytes, most: int):
    """An array's numbers, of this kind (b"d" or b"i"), or none when it isn't one, or claims more than most."""
    if at + 13 > end or data[at:at + 1] != kind:
        return ()
    count, packed, size = struct.unpack_from("<III", data, at + 1)
    wide = 8 if kind == b"d" else 4
    if count > most or at + 13 + size > end:
        return ()
    held = data[at + 13:at + 13 + size]
    try:
        held = zlib.decompressobj().decompress(held, count * wide + 1) if packed else held
    except zlib.error:
        return ()
    return memoryview(held).cast(kind.decode()) if len(held) == count * wide else ()   # (every system Hoard is for keeps numbers as an .fbx does)


def _first_used(data: bytes, start: int, end: int, head: struct.Struct, room: list[int]) -> list[int]:
    """The slots a mesh's faces use, in the order they're first used. room: how many more faces are to be read."""
    for name, _, _, inner, stop in _records(data, start, end, head):
        if name == b"LayerElementMaterial":
            for held, at, _, inside, _ in _records(data, inner, stop, head):
                if held == b"Materials":
                    slots = _array(data, at, inside, b"i", room[0])
                    room[0] -= len(slots)
                    return [n for n in dict.fromkeys(slots) if n >= 0]
    return []


def _text(value) -> str:
    """A name in the file: up to where its class is written after it."""
    return value.split(b"\0\1")[0].decode("utf-8", "replace") if isinstance(value, bytes) else ""


def _settings(data, start, end, head) -> dict:
    """A record's settings (Properties70), by name."""
    out = {}
    for name, _, _, inner, stop in _records(data, start, end, head):
        if name == b"Properties70":
            for _, at, count, inside, _ in _records(data, inner, stop, head):
                values = _values(data, at, count, inside)
                if len(values) > 4 and isinstance(values[0], bytes):
                    out[values[0].decode("utf-8", "replace")] = values[4:]
    return out


def read(data: bytes) -> Model:
    """A model's tree. Raises NotAModel."""
    if data[:18] != b"Kaydara FBX Binary":
        raise NotAModel("it's an .fbx saved as text" if data.lstrip()[:1] == b";" else "it isn't an .fbx")
    try:
        return _read(data)
    except (struct.error, IndexError, RecursionError) as e:
        raise NotAModel("it's damaged") from e


def _read(data: bytes) -> Model:
    """read()'s work, on a file that begins as one."""
    version = struct.unpack_from("<I", data, 23)[0]
    head = struct.Struct("<QQQB" if version >= 7500 else "<IIIB")
    model, nodes, others, links = Model(), {}, {}, []
    faces, room = {}, [MAX_FACES]   # {a mesh: the slots its faces use}
    stood: dict = {}   # {a bone's part in a mesh: where the bone was}
    for name, _, _, inner, stop in _records(data, 27, len(data), head):
        if name == b"GlobalSettings":
            model.settings = _settings(data, inner, stop, head)
        elif name == b"Objects":
            for kind, at, count, inside, over in _records(data, inner, stop, head):
                values = _values(data, at, count, inside)
                if len(values) < 2 or len(nodes) + len(others) > MAX_NODES * 4:
                    continue
                sort = _text(values[2]) if len(values) > 2 else ""
                if kind == b"Model":
                    nodes[values[0]] = Node(_text(values[1]), sort, _settings(data, inside, over, head))
                elif kind in (b"Geometry", b"Material", b"Deformer", b"AnimationStack"):
                    others[values[0]] = (kind, _text(values[1]), sort)
                    if kind == b"Geometry":
                        faces[values[0]] = _first_used(data, inside, over, head, room)
                    elif sort == "Cluster":
                        there = next((_array(data, a, i, b"d", 16) for n, a, _, i, _ in _records(data, inside, over, head) if n == b"TransformLink"), ())
                        if len(there) == 16 and all(math.isfinite(v) for v in there):
                            stood[values[0]] = tuple(there)
        elif name == b"Connections":
            for _, at, count, inside, _ in _records(data, inner, stop, head):
                values = _values(data, at, count, inside)
                if len(values) > 2 and values[0] == b"OO":
                    links.append((values[1], values[2]))
    held: dict = {}
    for child, parent in links:
        if child in nodes and (parent == 0 or parent in nodes):
            node = nodes[child]
            if node.parent is None and node is not nodes.get(parent):
                node.parent = nodes.get(parent)
                (node.parent.children if node.parent else model.roots).append(node)
        else:
            held.setdefault(parent, []).append(child)
    for key, node in nodes.items():
        for child in held.get(key, ()):
            kind, called, _ = others.get(child, (b"", "", ""))
            if kind == b"Geometry":
                node.mesh, node.drawn = called or node.name, faces.get(child, [])
                for deformer in held.get(child, ()):
                    what = others.get(deformer, (b"", "", ""))
                    node.skinned |= what[2] == "Skin"
                    if what[2] == "Skin":
                        node.binds = {nodes[b]: stood[c] for c in held.get(deformer, ()) if c in stood for b in held.get(c, ()) if b in nodes}
                    if what[2] == "BlendShape":
                        node.shapes += [others[c][1] for c in held.get(deformer, ()) if others.get(c, (b"", "", ""))[2] == "BlendShapeChannel"]
            elif kind == b"Material":
                node.materials.append(called)
    for part, there in stood.items():   # (the last, when they differ: as Blender's own importer has it)
        for bone in held.get(part, ()):
            if bone in nodes:
                nodes[bone].bind = there
    model.clips = [called for kind, called, _ in others.values() if kind == b"AnimationStack"]
    waiting, seen = [(n, ()) for n in model.roots[::-1]], set()
    while waiting and len(model.nodes) < MAX_NODES:
        node, above = waiting.pop()
        if id(node) in seen:
            continue
        seen.add(id(node))
        node.path = (*above, node.name)
        model.nodes.append(node)
        waiting += [(c, node.path) for c in node.children[::-1]]
    return model


# ----------------------------------------------------------------------------- shape keys

class Shape:
    """One of a mesh's shape keys, as Unity has it: name; full (the weight at which all of it shows: 100, but for a few), steps (how many
    shapes there are on the way to it, itself among them), percent (how far on its file has it), odd (whether Blender's older importer
    stops at it); and moves(): which of the mesh's points it moves, and how far (x y z for each)."""

    def __init__(self, name: str, full: float, steps: int, percent: float, data: bytes, places: tuple):
        self.name, self.full, self.steps, self.percent, self.odd, self._data, self._places = name, full, steps, percent, False, data, places

    def moves(self) -> tuple:
        """Its points' numbers, and how far each goes: nothing for a shape that's damaged."""
        (a, b), (c, d) = self._places
        which, far = _array(self._data, a, b, b"i", MAX_FACES), _array(self._data, c, d, b"d", MAX_FACES * 3)
        return (which, far) if len(far) == len(which) * 3 else ((), ())


def shape_keys(data: bytes) -> list[tuple[str, tuple, list[Shape]]]:
    """The shape keys of each mesh that has any: [(its node's name, its points (x y z for each), its shape keys in Unity's order)]. Raises
    NotAModel."""
    return _keys(data)[0]


def without_odd_shapes(data: bytes) -> bytes | None:
    """The same file for Blender's older importer (4.4's and before), without the shape keys it gives up at, leaving out all that come after:
    one that's reached through others, or that doesn't say how strong it is for each of its points. None when it has none of those."""
    found, links = _keys(data)
    out = None
    for _name, _points, shapes in found:
        for shape in shapes:
            if shape.odd:
                out = out or bytearray(data)
                for at in links[id(shape)]:
                    struct.pack_into("<q", out, at, -1)   # (its shape is nothing's in the file)
    return bytes(out) if out else None


def _keys(data: bytes) -> tuple[list, dict]:
    """shape_keys(), and {id(a shape): where the file says what it's made of}."""
    if data[:18] != b"Kaydara FBX Binary":
        raise NotAModel("it isn't an .fbx")
    try:
        return _read_keys(data)
    except (struct.error, IndexError, RecursionError) as e:
        raise NotAModel("it's damaged") from e


def _read_keys(data: bytes) -> tuple[list, dict]:
    """_keys()'s work, on a file that begins as one."""
    head = struct.Struct("<QQQB" if struct.unpack_from("<I", data, 23)[0] >= 7500 else "<IIIB")
    things, links = {}, {}   # {its number: (its kind, its name, where its records are)}, {what holds: [(what it holds, where that's said)]}
    for name, _, _, inner, stop in _records(data, 27, len(data), head):
        if name == b"Objects":
            for kind, at, count, inside, over in _records(data, inner, stop, head):
                if kind in (b"Model", b"Geometry", b"Deformer"):
                    values = _values(data, at, count, inside)
                    if len(values) > 2 and len(things) < MAX_NODES * 4:
                        things[values[0]] = (_text(values[2]) if kind != b"Model" else "Model", _text(values[1]), (inside, over))
        elif name == b"Connections":
            for _, at, count, inside, _ in _records(data, inner, stop, head):
                values = _values(data, at, count, inside)
                if len(values) > 2 and values[0] == b"OO":
                    links.setdefault(values[2], []).append((values[1], at + 8))   # (after its "OO", and the kind of number that comes next)
    held = lambda key, sort: [(child, where) for child, where in links.get(key, ()) if things.get(child, ("",))[0] == sort]   # noqa: E731
    out, made, done = [], {}, set()
    for key, (sort, name, _) in things.items():
        for mesh, _ in held(key, "Mesh") if sort == "Model" else ():
            shapes = []
            for deformer, _ in held(mesh, "BlendShape") if mesh not in done else ():
                for channel, _ in held(deformer, "BlendShapeChannel"):
                    steps = held(channel, "Shape")
                    if steps:
                        shape = _shape(data, head, things, channel, [s for s, _ in steps])
                        shapes.append(shape)
                        made[id(shape)] = [where for _, where in steps]
                    else:
                        shapes.append(Shape(things[channel][1], 100.0, 0, 0.0, data, ((0, 0), (0, 0))))
            done.add(mesh)
            if shapes:
                points = next(((at, inside) for n, at, _, inside, _ in _records(data, *things[mesh][2], head) if n == b"Vertices"), (0, 0))
                out.append((name, _array(data, *points, b"d", MAX_FACES * 3), shapes))
    return out, made


def _shape(data: bytes, head: struct.Struct, things: dict, channel: int, steps: list[int]) -> Shape:
    """One shape key, from its channel and the shapes on the way to it, the last of which it is."""
    weights, percent, count = (), 0.0, 0
    for name, at, _, inside, _ in _records(data, *things[channel][2], head):
        if name == b"FullWeights":
            weights = _array(data, at, inside, b"d", MAX_FACES)
        elif name == b"DeformPercent":
            percent = _values(data, at, 1, inside)[0]
    given = [w if math.isfinite(w) and w > 0 else 100.0 for w in weights[:len(steps)]] + [100.0] * max(len(steps) - len(weights), 0)
    last = max(range(len(steps)), key=lambda n: (given[n], n))
    places = {b"Indexes": (0, 0), b"Vertices": (0, 0)}
    for name, at, _, inside, _ in _records(data, *things[steps[last]][2], head):
        if name in places:
            places[name] = (at, inside)
            if name == b"Indexes" and inside - at >= 13:
                count = struct.unpack_from("<I", data, at + 1)[0]
    shape = Shape(things[channel][1], given[last], len(steps), percent if isinstance(percent, float) and math.isfinite(percent) else 0.0, data,
                  (places[b"Indexes"], places[b"Vertices"]))
    shape.odd = len(steps) > 1 or len(weights) != count and not (len(weights) == 1 and count > 1)
    return shape


# ----------------------------------------------------------------------------- Unity's numbers

COMPONENTS = ("Transform", "MeshFilter", "MeshRenderer", "SkinnedMeshRenderer", "Animator", "Animation", "Light", "Camera")
_OLD = {1: "GameObject", 4: "Transform", 21: "Material", 23: "MeshRenderer", 33: "MeshFilter", 43: "Mesh", 95: "Animator", 111: "Animation",
        137: "SkinnedMeshRenderer", 74: "AnimationClip"}
_RECYCLED = re.compile(r"^    (\d{5,}): (.*)$", re.M)
_TABLE = re.compile(r"^  - first:\r?\n      (\d+): (-?\d+)\r?\n    second: (.*)$", re.M)


def one_root(model: Model, meta: str) -> bool:
    """Does Unity take the model's only top node for the model itself? It does, unless it's told to keep it."""
    return len(model.roots) == 1 and not re.search(r"^\s+preserveHierarchy: 1", meta, re.M)


def numbers(model: Model, meta: str = "") -> dict[int, tuple[str, str]]:
    """{a part's number (its fileID): (what it is, "GameObject", "Transform", "SkinnedMeshRenderer", "Mesh", "Material"...; its
    place, "" for the model itself and "Armature/Hips" for a node in it, or its own name for a mesh or a material)}."""
    out: dict[int, tuple[str, str]] = {}
    made: dict[str, int] = {}

    def add(kind: str, line: str, place: str) -> None:
        """One part: the first of its name ends in 0, the next in 1."""
        text = f"Type:{kind}->{line}"
        n = made[text] = made.get(text, -1) + 1
        out.setdefault(xxh64(f"{text}{n}".encode("utf-8", "surrogatepass")), (kind, place))
    alone = one_root(model, meta)
    top = "//RootNode/root"
    places = [((), None)] if not alone else []
    places += [(n.path[1:] if alone else n.path, n) for n in model.nodes]
    for path, _ in places:
        place = "/".join(path)
        line = f"{top}/{place}" if place else top
        add("GameObject", line, place)
        for c in COMPONENTS:
            add(c, f"{line}/{c}", place)
    for node in model.nodes:
        if node.mesh is not None:
            add("Mesh", node.name, node.name)
    for name in dict.fromkeys(m for n in model.nodes for m in n.materials):
        add("Material", name, name)
    for name in model.clips:
        add("AnimationClip", name, name)
    told = listed(meta)
    if told:   # (it names a node by its own name, not where it is; and its numbers are the ones a prefab uses, so they come first)
        where: dict[str, str] = {}
        for path, node in places:
            if node is not None:
                where.setdefault(node.name, "/".join(path))
        nodes = {"GameObject", *COMPONENTS}
        told = {n: (kind, where.get(name, name) if kind in nodes else name) for n, (kind, name) in told.items()}
        out = {**told, **{n: held for n, held in out.items() if n not in told}}
    return out


def listed(meta: str) -> dict[int, tuple[str, str]]:
    """The numbers an older Unity gave a model's parts, that its .meta lists: by what each is and a number of its own (100000: a
    GameObject), or in a table. {a number: (what it is, its own name, "" for the model itself)}."""
    out = {}
    for sort, number, name in [*((int(n) // 100000, n, name) for n, name in _RECYCLED.findall(meta)), *((int(s), n, name) for s, n, name in _TABLE.findall(meta))]:
        kind = _OLD.get(sort)
        if kind:
            name = unquoted(name)
            out[whole(number)] = (kind, "" if name == "//RootNode" else name)
    return out


# ----------------------------------------------------------------------------- where each node is

def _turn(degrees, order: int = 0) -> list[list[float]]:
    """An FBX rotation (degrees about X, Y and Z; order 0 is X first) as a 3 by 3 matrix."""
    x, y, z = (math.radians(d) for d in degrees)
    rx = [[1, 0, 0], [0, math.cos(x), -math.sin(x)], [0, math.sin(x), math.cos(x)]]
    ry = [[math.cos(y), 0, math.sin(y)], [0, 1, 0], [-math.sin(y), 0, math.cos(y)]]
    rz = [[math.cos(z), -math.sin(z), 0], [math.sin(z), math.cos(z), 0], [0, 0, 1]]
    first, then, last = {0: (rx, ry, rz), 1: (rx, rz, ry), 2: (ry, rz, rx), 3: (ry, rx, rz), 4: (rz, rx, ry), 5: (rz, ry, rx)}.get(order, (rx, ry, rz))
    return _times(last, _times(then, first))


def _times(a, b):
    """One 3 by 3 turn after another."""
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]


def _numbers(node: Node, name: str, otherwise) -> list[float]:
    """Three numbers of a node's settings, or otherwise when it doesn't have them."""
    values = node.props.get(name)
    if not values or len(values) < 3 or not all(isinstance(v, (int, float)) and abs(v) < 1e12 for v in values[:3]):
        return list(otherwise)
    return [float(v) for v in values[:3]]


def place(node: Node, scale: float = 1.0) -> tuple[list[float], list[float], list[float]]:
    """Where a node is in the one it's in, as Unity has it: position (in metres, by scale), rotation (x, y, z, w) and scale.
    Unity's X goes the other way from an .fbx's."""
    x, y, z = _numbers(node, "Lcl Translation", (0, 0, 0))
    order = (node.props.get("RotationOrder") or [0])[0]
    m = _turn(_numbers(node, "Lcl Rotation", (0, 0, 0)), order if isinstance(order, int) else 0)
    before, after = _numbers(node, "PreRotation", (0, 0, 0)), _numbers(node, "PostRotation", (0, 0, 0))
    if any(before):
        m = _times(_turn(before), m)
    if any(after):
        t = _turn(after)
        m = _times(m, [[t[j][i] for j in range(3)] for i in range(3)])
    m = [[v * (-1 if (i == 0) != (j == 0) else 1) for j, v in enumerate(row)] for i, row in enumerate(m)]
    return [-x * scale, y * scale, z * scale], quaternion(m), _numbers(node, "Lcl Scaling", (1, 1, 1))


def axes(model: Model) -> list[list[float]] | None:
    """How Unity turns a model that was saved with its axes another way (Z up, or facing backwards): a 3 by 3 matrix, in Unity's space.
    None for one that needs no turning, as most don't."""
    rows = []
    for name, usual in (("Coord", 0), ("Up", 1), ("Front", 2)):
        axis, sign = ((model.settings.get(name + what) or [otherwise])[0] for what, otherwise in (("Axis", usual), ("AxisSign", 1)))
        if axis not in (0, 1, 2) or sign not in (1, -1):
            return None
        rows.append([float(sign) if n == axis else 0.0 for n in range(3)])
    (a, b, c), (d, e, f), (g, h, i) = rows
    if rows == [[1, 0, 0], [0, 1, 0], [0, 0, 1]] or a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g) != 1:   # (or it isn't a turn)
        return None
    return [[v * (-1 if (r == 0) != (n == 0) else 1) + 0.0 for n, v in enumerate(row)] for r, row in enumerate(rows)]


def turned(place, by, baked: bool = False):
    """A place (as place() has it) once its model is turned by axes(): as Unity has a top node, or, when a model's settings have that
    baked in, any."""
    at, (x, y, z, w), size = place
    (p, q, r, s), c = quaternion(by), _times(by, [[v] for v in at])
    after = lambda a, b: (a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],   # noqa: E731
                          a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2])
    now, at = after((p, q, r, s), (x, y, z, w)), [row[0] for row in c]
    if not baked:
        return at, list(now), list(size)
    return at, list(after(now, (-p, -q, -r, s))), [row[0] for row in _times([[abs(v) for v in row] for row in by], [[v] for v in size])]


def stood(there, scale: float = 1.0, by=None, baked: bool = False) -> list[list[float]]:
    """A bone's bind (16 numbers) as a 4 by 4 matrix in the model, as Unity has it: its lengths in metres, by scale, turned as
    turned() has it."""
    out = _stood(there, scale)
    if by is None:
        return out
    whole_ = [[*row, 0.0] for row in by] + [[0.0, 0.0, 0.0, 1.0]]
    out = _times(whole_, out)
    return _times(out, [list(r) for r in zip(*whole_)]) if baked else out


def _times(a, b) -> list[list[float]]:
    """One matrix times another."""
    across = list(zip(*b))
    return [[sum(v * w for v, w in zip(row, column)) for column in across] for row in a]


def _stood(there, scale: float) -> list[list[float]]:
    """stood()'s, before any turning."""
    return [[there[j * 4 + i] * (-1 if (i == 0) != (j == 0) else 1) * (scale if j == 3 and i < 3 else 1) for j in range(4)] for i in range(4)]


def quaternion(m) -> list[float]:
    """A 3 by 3 rotation as x, y, z, w."""
    trace = m[0][0] + m[1][1] + m[2][2]
    if trace > 0:
        s = math.sqrt(trace + 1) * 2
        return [(m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4]
    i = max(range(3), key=lambda k: m[k][k])
    j, k = (i + 1) % 3, (i + 2) % 3
    s = math.sqrt(max(1 + m[i][i] - m[j][j] - m[k][k], 1e-12)) * 2
    q = [0.0, 0.0, 0.0, (m[k][j] - m[j][k]) / s]
    q[i], q[j], q[k] = s / 4, (m[j][i] + m[i][j]) / s, (m[k][i] + m[i][k]) / s
    return q


def metres(model: Model, meta: str = "") -> float:
    """What a length in the model is in metres, as Unity brings it in."""
    unit = (model.settings.get("UnitScaleFactor") or [1.0])[0]
    said = re.search(r"^\s+globalScale: ([0-9.eE+-]+)", meta, re.M)
    own = not re.search(r"^\s+useFileScale: 0", meta, re.M)
    try:
        by = float(said[1]) if said else 1.0
    except ValueError:
        by = 1.0
    return by * (float(unit) / 100 if own and isinstance(unit, (int, float)) and 0 < unit < 1e6 else 0.01)
