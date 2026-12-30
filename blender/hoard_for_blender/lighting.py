"""A Unity scene's baked lighting, on Blender's materials.

Unity has it as pictures (lightmaps) of how much light falls on every part of a scene, and a piece of one for each part, by the part's
second UV map. Here each part keeps which piece is its own (PIECE), and its materials are copies that take that light in place of
Blender's: what the part would scatter glows, as bright as the lightmap says, and only its shine and its metal are lit by your own
lights. All of that is in one node group (GROUP) that every such material uses, so switching it off there switches it off everywhere.

Unity makes the second UV map itself for many models, and it's in no file but its own. A part of one of those gets the average of its
piece instead: as bright as it is in Unity, but evenly.
"""
from __future__ import annotations

import bpy
import numpy as np

from .shared import lightmaps, prefabs

GROUP = "Hoard: Baked Light"     # what every such material uses: its nodes ON and STRENGTH are for all of them
PLACE = "Hoard: Lightmap Place"  # where on a lightmap a point of a part is
PIECE = "hoard_light"            # on each part: how much of its lightmap is its own, across and up, and where that begins; or its even light
ON, STRENGTH = "On", "Strength"
SMALL = 512                      # a lightmap is looked at this many across, at most, for a part's average
LARGEST = 8192 * 8192            # points of one that's looked at so: its parts are left as they are when it has more


def _group(name: str, sockets):
    """A new node group: (the group, its input's outputs, its output's inputs). sockets: [(a name, in or out, its kind, what it is to begin
    with)]."""
    group = bpy.data.node_groups.new(name, "ShaderNodeTree")
    for called, way, kind, first in sockets:
        socket = group.interface.new_socket(called, in_out=way, socket_type=f"NodeSocket{kind}")
        if first is not None:
            socket.default_value = first
    begin, end = group.nodes.new("NodeGroupInput"), group.nodes.new("NodeGroupOutput")
    begin.location, end.location = (-900, 0), (700, 0)
    return group, begin.outputs, end.inputs


def _worked(group, node: str, how: str, x: float, y: float, *given):
    """A node that works something out (how), from what's given (each a socket, or a value; None leaves one as it is): its result."""
    made = group.nodes.new(node)
    made.operation, made.location = how, (x, y)
    for n, v in enumerate(given):
        if hasattr(v, "links"):
            group.links.new(v, made.inputs[n])
        elif v is not None:
            made.inputs[n].default_value = v
    return made.outputs["Value"] if node == "ShaderNodeMath" else made.outputs["Vector"]


def _mine(name: str, nodes=()):
    """This file's own group of that name, when it's still as it was made: with those nodes."""
    group = bpy.data.node_groups.get(name)
    return group if group is not None and group.library is None and group.bl_idname == "ShaderNodeTree" and all(n in group.nodes for n in nodes) else None


def light():
    """The group that puts baked light on a material: made once."""
    group = _mine(GROUP, (ON, STRENGTH))
    if group is not None:
        return group
    group, given, out = _group(GROUP, (("Base Color", "INPUT", "Color", (0.8, 0.8, 0.8, 1.0)), ("Metallic", "INPUT", "Float", 0.0), ("Light", "INPUT", "Color", (0.0, 0.0, 0.0, 1.0)),
                                       ("Emission", "INPUT", "Color", (0.0, 0.0, 0.0, 1.0)), ("Emission Strength", "INPUT", "Float", 0.0),
                                       ("Base Color", "OUTPUT", "Color", None), ("Emission", "OUTPUT", "Color", None)))
    on, strong = group.nodes.new("ShaderNodeValue"), group.nodes.new("ShaderNodeValue")
    for node, name, y in ((on, ON, 350), (strong, STRENGTH, 250)):
        node.name = node.label = name
        node.location, node.outputs[0].default_value = (-900, y), 1.0
    vector, maths = "ShaderNodeVectorMath", "ShaderNodeMath"
    scattered = _worked(group, maths, "SUBTRACT", -650, -100, 1.0, given["Metallic"])
    scale = group.nodes.new(vector)
    scale.operation, scale.location = "SCALE", (-250, 0)
    group.links.new(_worked(group, vector, "MULTIPLY", -450, 0, given["Base Color"], given["Light"]), scale.inputs[0])
    group.links.new(_worked(group, maths, "MULTIPLY", -450, 200, _worked(group, maths, "MULTIPLY", -650, 200, on.outputs[0], strong.outputs[0]), scattered), scale.inputs["Scale"])
    glow = group.nodes.new(vector)
    glow.operation, glow.location = "SCALE", (-250, -250)
    group.links.new(given["Emission"], glow.inputs[0])
    group.links.new(given["Emission Strength"], glow.inputs["Scale"])
    group.links.new(_worked(group, vector, "ADD", 0, -100, scale.outputs["Vector"], glow.outputs["Vector"]), out["Emission"])
    left = group.nodes.new(vector)   # (what Blender's own lights still light: with it on, only metal)
    left.operation, left.location = "SCALE", (0, 200)
    group.links.new(given["Base Color"], left.inputs[0])
    group.links.new(_worked(group, maths, "SUBTRACT", -250, 200, 1.0, _worked(group, maths, "MULTIPLY", -450, 400, on.outputs[0], scattered)), left.inputs["Scale"])
    group.links.new(left.outputs["Vector"], out["Base Color"])
    return group


def _place():
    """The group that says where on a lightmap a point is: made once."""
    group = _mine(PLACE)
    if group is not None:
        return group
    group, given, out = _group(PLACE, (("UV", "INPUT", "Vector", None), ("Vector", "OUTPUT", "Vector", None)))
    own, split, where = group.nodes.new("ShaderNodeAttribute"), group.nodes.new("ShaderNodeSeparateXYZ"), group.nodes.new("ShaderNodeCombineXYZ")
    own.attribute_type, own.attribute_name = "OBJECT", PIECE
    own.location, split.location, where.location = (-650, -200), (-400, -300), (-150, -300)
    group.links.new(own.outputs["Vector"], split.inputs[0])
    group.links.new(split.outputs[2], where.inputs[0])
    group.links.new(own.outputs["Alpha"], where.inputs[1])
    group.links.new(_worked(group, "ShaderNodeVectorMath", "MULTIPLY_ADD", 100, 0, given["UV"], own.outputs["Vector"], where.outputs[0]), out["Vector"])
    return group


class Light:
    """One scene's baked lighting, put on its parts as they're made. baked: which lightmap each uses (shared/lightmaps.py). meta(a GUID): a
    model's settings. image(a GUID): a picture, as Blender's, or None. parts: how many it lit; even: how many of those by an average."""

    def __init__(self, baked: lightmaps.Baked, meta, image):
        self.baked, self.meta, self.image = baked, meta, image
        self.made: dict = {}         # {(a material, a lightmap, a UV map's name): its copy}
        self.sums: dict = {}         # {a lightmap: (its colours, small; how much of each is part of something)}
        self.there: dict = {}        # {a lightmap: it's here, and can be read}
        self.parts = self.even = 0

    def on(self, node) -> int | None:
        """Which lightmap a part uses, when it's here."""
        held = self.baked.lit.get(node)
        if held is None:
            return None
        which = held[0]
        if which not in self.there:
            image = self.image(self.baked.maps[which])
            self.there[which] = image is not None and min(image.size) > 0
            if image is not None:
                image.buffers_free()   # (its size is known by reading it in, and a large one is a quarter of a gigabyte)
        return which if self.there[which] else None

    def map_of(self, node, mesh) -> str | None:
        """What the UV map a part's lightmap is for is called on its mesh; None when only Unity has it."""
        guid, number = node.mesh
        layers = mesh.uv_layers
        if guid == prefabs.BUILT_IN:   # (Unity's own flat ones are laid out as here; how it lays its others out isn't known)
            which = 0 if prefabs.SHAPES.get(number) in ("Plane", "Quad") else None
        else:
            which = lightmaps.uv_map(self.meta(guid))
        return layers[min(which, len(layers) - 1)].name if which is not None and layers else None

    def put(self, node, ob, slots) -> None:
        """Light one part, by its materials in these slots, which are Unity's (a model's own aren't finished yet)."""
        which, where = self.baked.lit[node]
        image, uv = self.image(self.baked.maps[which]), self.map_of(node, ob.data)
        slots = [n for n in slots if any(node.type == "BSDF_PRINCIPLED" for node in ob.data.materials[n].node_tree.nodes)]
        if not slots or uv is None and image.size[0] * image.size[1] > LARGEST:
            return
        for n in slots:
            ob.data.materials[n] = self.copy(ob.data.materials[n], which, image, uv)
        ob[PIECE] = list(where) if uv is not None else [*self.average(which, image, where), 1.0]
        self.parts += 1
        self.even += uv is None

    def copy(self, m, which: int, image, uv: str | None):
        """A material lit by a lightmap, laid by that UV map (None: evenly, as each part says)."""
        key = (m, which if uv is not None else None, uv)
        if key in self.made:
            return self.made[key]
        out = self.made[key] = m.copy()
        if hasattr(out, "cycles"):
            out.cycles.emission_sampling = "NONE"   # (it's light that falls on it, not a lamp: Cycles needn't look for each part of a scene as one)
        tree = out.node_tree
        shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        x, y = shader.location.x, shader.location.y
        for node in [n for n in tree.nodes if n.type == "OUTPUT_MATERIAL" or n.type == "ADD_SHADER"]:
            node.location.x += 250
        shader.location.x += 250
        group = tree.nodes.new("ShaderNodeGroup")
        group.node_tree, group.label, group.location = light(), GROUP, (x, y)
        if uv is not None:
            laid, place, picture = tree.nodes.new("ShaderNodeUVMap"), tree.nodes.new("ShaderNodeGroup"), tree.nodes.new("ShaderNodeTexImage")
            laid.uv_map, place.node_tree, place.label, picture.image, picture.extension = uv, _place(), PLACE, image, "EXTEND"
            laid.location, place.location, picture.location = (x - 800, y - 1300), (x - 600, y - 1300), (x - 350, y - 1300)
            tree.links.new(laid.outputs[0], place.inputs[0])
            tree.links.new(place.outputs[0], picture.inputs["Vector"])
            tree.links.new(picture.outputs["Color"], group.inputs["Light"])
        else:
            own = tree.nodes.new("ShaderNodeAttribute")
            own.attribute_type, own.attribute_name, own.location = "OBJECT", PIECE, (x - 350, y - 1300)
            tree.links.new(own.outputs["Color"], group.inputs["Light"])
        for name, own in (("Base Color", "Base Color"), ("Metallic", "Metallic"), ("Emission", "Emission Color"), ("Emission Strength", "Emission Strength")):
            socket = shader.inputs[own]
            if socket.is_linked:
                tree.links.new(socket.links[0].from_socket, group.inputs[name])
            else:
                group.inputs[name].default_value = socket.default_value
        tree.links.new(group.outputs["Base Color"], shader.inputs["Base Color"])
        for link in list(shader.inputs["Emission Strength"].links):
            tree.links.remove(link)
        tree.links.new(group.outputs["Emission"], shader.inputs["Emission Color"])
        shader.inputs["Emission Strength"].default_value = 1.0
        return out

    def average(self, which: int, image, where: tuple) -> tuple[float, float, float]:
        """The light on a part, all of it alike: the average of its piece, without what's part of nothing (black)."""
        if which not in self.sums:
            self.sums[which] = _small(image)
        colours, much = self.sums[which]
        high, wide = much.shape
        size, at = where[:2], where[2:]
        (left, right), (low, up) = (sorted((min(max(a, 0.0), 1.0) * n, min(max(a + s, 0.0), 1.0) * n)) for a, s, n in zip(at, size, (wide, high)))
        piece = (slice(min(int(low), high - 1), max(int(np.ceil(up)), int(low) + 1)), slice(min(int(left), wide - 1), max(int(np.ceil(right)), int(left) + 1)))
        total = float(much[piece].sum())
        return tuple(float(c) for c in colours[piece].reshape(-1, 3).sum(axis=0) / total) if total > 0 else (0.0, 0.0, 0.0)

    def over(self) -> None:
        """Once all of it is lit: take away the materials that only their copies are used of."""
        for m in {m for m, *_ in self.made}:
            if not m.users:
                bpy.data.materials.remove(m)


def _small(image) -> tuple:
    """(A lightmap's colours, by blocks: the sum of each; how much of each block isn't black)."""
    wide, high = image.size
    held = np.empty(wide * high * 4, np.float32)
    image.pixels.foreach_get(held)
    image.buffers_free()
    np.nan_to_num(held, copy=False)
    np.clip(held, 0.0, 1e4, out=held)
    held = held.reshape(high, wide, 4)[:, :, :3]
    if not image.is_float:   # (one of 8 bits is kept as it's shown, not as light adds up)
        held = np.where(held <= 0.04045, held / 12.92, ((held + 0.055) / 1.055) ** 2.4)
    step = max(1, -(-max(wide, high) // SMALL))
    rows, cols = np.arange(0, high, step), np.arange(0, wide, step)
    added = lambda a: np.add.reduceat(np.add.reduceat(a, rows, axis=0), cols, axis=1)   # noqa: E731
    return added(held), added((held.max(axis=2) > 1e-5).astype(np.float32))


# ----------------------------------------------------------------------------- the panel's switch

def groups() -> list:
    """Every group that puts baked light on materials: one that came from another file is numbered."""
    return [g for g in bpy.data.node_groups if g.name.startswith(GROUP) and g.library is None and g.users and ON in g.nodes and STRENGTH in g.nodes]


def is_on() -> bool:
    """Is the baked lighting on?"""
    return any(g.nodes[ON].outputs[0].default_value > 0 for g in groups())


def switch(on: bool) -> None:
    """Turn the baked lighting on or off, everywhere in this file."""
    for group in groups():
        group.nodes[ON].outputs[0].default_value = float(on)
