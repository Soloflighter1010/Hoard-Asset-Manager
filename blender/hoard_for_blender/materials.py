"""A Unity material as Blender's: its picture, colour, matcaps, see-through parts, normal map, metal, roughness and glow, on a
Principled BSDF. What a material looks like is worked out by Hoard's own reader (shared/unitymaterials.py)."""
from __future__ import annotations

import math

import bpy

from . import particles

ROUGH = 0.85                     # what a toon shader's own look is nearest to: no shine unless it says so


GREY = "Hoard: grey"            # a picture that's as see-through as it's dark, by its settings in Unity: its own alpha says nothing
WHICH = "Hoard: UV map "          # a node that says where on a mesh a decal is, that goes by its second UV map (1) or a later one, until fit() names that


def pictured(m) -> set:
    """The pictures a material uses."""
    return {n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None} if m.node_tree is not None else set()


def fit(ob) -> None:
    """Have the materials on a mesh, whose decals go by its second UV map or a later one, know what this mesh calls it."""
    layers = ob.data.uv_layers
    for held in ob.material_slots:
        tree = held.material.node_tree if held.material is not None else None
        for node in tree.nodes if tree is not None else ():
            if node.type == "UVMAP" and node.name.startswith(WHICH) and not node.uv_map:
                which = node.name[len(WHICH):].split(".")[0]
                if which.isdigit() and int(which) < len(layers):
                    node.uv_map = layers[int(which)].name


def _node(tree, kind: str, x: float, y: float):
    """A new node, at a place."""
    node = tree.nodes.new(kind)
    node.location = (x, y)
    return node


class Maker:
    """Makes a Blender material for each Unity one, once. pictures(a GUID) is where that picture is on the disk, or None. caps, glow:
    with the material's matcaps and emission, or without (preparing.py). grey(a GUID): whether Unity takes how see-through that picture is from how light it is."""

    def __init__(self, pictures, caps: bool = True, glow: bool = True, grey=lambda guid: False):
        self.pictures, self.images, self.lost, self.caps, self.glows, self.grey = pictures, {}, set(), caps, glow, grey

    def image(self, guid: str, data: bool = False):
        """A picture as Blender's image: data for one that's numbers, not colours. None when it isn't here."""
        key = (guid, data)
        if key not in self.images:
            path, self.images[key] = self.pictures(guid), None
            if path:
                try:
                    image = bpy.data.images.load(str(path), check_existing=False)
                    if data:
                        image.colorspace_settings.name = "Non-Color"
                    if self.grey(guid):
                        image[GREY] = True
                    self.images[key] = image
                except RuntimeError:
                    path = None
            if not path:
                self.lost.add(guid)
        return self.images[key]

    def picture(self, tree, held: dict | None, x: float, y: float, data: bool = False):
        """A picture's node, repeated and moved as the material says; None without one."""
        image = self.image(held["guid"], data) if held else None
        if image is None:
            return None
        node = _node(tree, "ShaderNodeTexImage", x, y)
        node.image = image
        if held["scale"] != [1.0, 1.0] or held["offset"] != [0.0, 0.0]:
            place, where = _node(tree, "ShaderNodeMapping", x - 200, y), _node(tree, "ShaderNodeTexCoord", x - 400, y)
            place.inputs["Scale"].default_value = (*held["scale"], 1.0)
            place.inputs["Location"].default_value = (*held["offset"], 0.0)
            tree.links.new(where.outputs["UV"], place.inputs["Vector"])
            tree.links.new(place.outputs["Vector"], node.inputs["Vector"])
        return node

    def seen_through(self, tree, node):
        """How much of a picture is there: as its alpha says, or as light as it is, where Unity takes it from that."""
        if not node.image or GREY not in node.image:
            return node.outputs["Alpha"]
        light = _node(tree, "ShaderNodeRGBToBW", node.location[0] + 300, node.location[1] - 250)
        tree.links.new(node.outputs["Color"], light.inputs[0])
        return light.outputs[0] if node.image.colorspace_settings.name == "Non-Color" else self.maths(tree, "POWER", light.outputs[0], 1 / 2.2, node.location[0] + 450, node.location[1] - 250)

    def times(self, tree, out, colour, x: float, y: float):
        """A colour times another (a socket, or r g b)."""
        mix = _node(tree, "ShaderNodeMix", x, y)
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        tree.links.new(out, mix.inputs[6])
        if hasattr(colour, "links"):
            tree.links.new(colour, mix.inputs[7])
        else:
            mix.inputs[7].default_value = (*colour[:3], 1.0)
        return mix.outputs[2]

    def maths(self, tree, kind: str, a, b, x: float, y: float):
        """a + b, a * b..., each a socket or a number."""
        node = _node(tree, "ShaderNodeMath", x, y)
        node.operation = kind
        for n, v in enumerate((a, b)):
            if hasattr(v, "links"):
                tree.links.new(v, node.inputs[n])
            else:
                node.inputs[n].default_value = v
        return node.outputs[0]

    def channel(self, tree, node, which: str, x: float, y: float):
        """One channel of a picture."""
        if which == "A":
            return self.seen_through(tree, node)
        split = next((link.to_node for link in node.outputs["Color"].links if link.to_node.type == "SEPARATE_COLOR"), None)
        if split is None:
            split = _node(tree, "ShaderNodeSeparateColor", x, y)
            tree.links.new(node.outputs["Color"], split.inputs[0])
        return split.outputs["RGB".index(which)]

    def make(self, look: dict):
        """The material. look: what shared/unitymaterials.look() says of it."""
        m = bpy.data.materials.new(look["name"][:60] or "Material")
        m.use_nodes = True
        tree = m.node_tree
        shader = next((n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), None) or _node(tree, "ShaderNodeBsdfPrincipled", 0, 0)
        end = next((n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"), None) or _node(tree, "ShaderNodeOutputMaterial", 300, 0)
        if not end.inputs["Surface"].is_linked:
            tree.links.new(shader.outputs[0], end.inputs["Surface"])
        colour = look["colour"]
        main = self.picture(tree, look["main"], -900, 300)
        if main:
            out = main.outputs["Color"]
            if look["hsv"]:
                hue, s, v = look["hsv"]
                shift = _node(tree, "ShaderNodeHueSaturation", -600, 300)
                shift.inputs["Hue"].default_value, shift.inputs["Saturation"].default_value, shift.inputs["Value"].default_value = (0.5 + hue) % 1.0, s, v
                tree.links.new(out, shift.inputs["Color"])
                out = shift.outputs["Color"]
            if any(c < 0.999 for c in colour[:3]):
                out = self.times(tree, out, colour, -400, 300)
            tree.links.new(out, shader.inputs["Base Color"])
        else:
            shader.inputs["Base Color"].default_value, out = (*colour[:3], 1.0), None
        m.diffuse_color = (*colour[:3], 1.0)
        out, cuts, glows = self.layers(tree, shader, out, look)
        self.see_through(m, tree, shader, main, look, cuts)
        self.surface(tree, shader, look)
        if self.glows:
            self.glow(tree, shader, main, look)
            self.also_glows(tree, shader, glows)
        if self.caps:
            self.matcaps(tree, shader, out, look)
        m.use_backface_culling = not look["two_sided"]
        return m

    @staticmethod
    def by_its_mesh(picture) -> bool:
        """Is a picture laid where its mesh's own UV map has it? (A matcap's is by which way the mesh faces.)"""
        into = picture.inputs["Vector"]
        while into.is_linked and into.links[0].from_node.type == "MAPPING":
            into = into.links[0].from_node.inputs["Vector"]
        return not into.is_linked or into.links[0].from_node.type in ("TEX_COORD", "UVMAP")

    @staticmethod
    def placed(tree, where, picture) -> None:
        """Lay a picture where its particle says (where: a socket), instead of where its mesh's own UV map has it."""
        into = picture.inputs["Vector"]
        if into.is_linked:   # (it's repeated, or moved: that stays)
            turned = into.links[0].from_node
            into = turned.inputs["Vector"]
            if into.is_linked:
                tree.nodes.remove(into.links[0].from_node)
        tree.links.new(where, into)

    @staticmethod
    def ages():
        """The nodes that say how old a particle is, and what its picture says of it (particles.Pictures), the one time they're made. They ask the
        picture, and the settings of what gave it off: that's all that EEVEE tells a material of a particle."""
        name = "Hoard: a particle's age"
        tree = bpy.data.node_groups.get((name, None))
        if tree is not None:
            return tree
        tree = bpy.data.node_groups.new(name, "ShaderNodeTree")
        end, sums = _node(tree, "NodeGroupOutput", 900, 0), {}

        def asks(what: str, of: str, y: float):
            """The node that asks for one thing."""
            node = _node(tree, "ShaderNodeAttribute", -900, y)
            node.attribute_name, node.attribute_type = what, of
            return node

        def sum_of(kind: str, a, b, x: float, y: float):
            """One sum."""
            node = sums[x, y] = _node(tree, "ShaderNodeMath", x, y)
            node.operation = kind
            for socket, value in zip(node.inputs, (a, b)):
                if hasattr(value, "links"):
                    tree.links.new(value, socket)
                else:
                    socket.default_value = value
            return node.outputs[0]
        frame, first, last, lasts, again = (asks(what, of, 900 - 180 * n).outputs["Fac"] for n, (what, of) in enumerate((
            ("frame_current", "VIEW_LAYER"), ("frame_start", "INSTANCER"), ("frame_end", "INSTANCER"), ("lifetime", "INSTANCER"), (particles.ROUND, "INSTANCER"))))
        when, tint, sheet = (asks(what, "OBJECT", -50 - 180 * n) for n, what in enumerate((particles.WHEN, particles.TINT, particles.SHEET)))
        own, first_of = _node(tree, "ShaderNodeSeparateXYZ", -650, -50), _node(tree, "ShaderNodeSeparateXYZ", -650, -400)
        tree.links.new(when.outputs["Vector"], own.inputs[0])
        tree.links.new(sheet.outputs["Vector"], first_of.inputs[0])
        whole = sum_of("MAXIMUM", sum_of("SUBTRACT", last, first, -650, 500), 1e-4, -450, 500)
        since = sum_of("SUBTRACT", sum_of("DIVIDE", sum_of("SUBTRACT", frame, first, -650, 800), whole, -250, 800), own.outputs[0], -50, 800)
        since = sum_of("MULTIPLY", sum_of("FRACT", sum_of("DIVIDE", since, again, 100, 800), 0.0, 250, 800), sum_of("MULTIPLY", again, whole, 100, 500), 400, 800)
        age = sum_of("MINIMUM", sum_of("DIVIDE", since, sum_of("MAXIMUM", sum_of("MULTIPLY", lasts, own.outputs[1], -450, 200), 1e-4, -250, 200), 550, 800), 1.0, 700, 800)
        seconds = sum_of("DIVIDE", since, sum_of("MAXIMUM", asks("render.fps", "VIEW_LAYER", 1080).outputs["Fac"], 1.0, -650, 1080), 550, 500)
        for called, kind, out in (("Age", "Float", age), ("Seconds", "Float", seconds), ("Any", "Float", own.outputs[2]), ("Any other", "Float", when.outputs["Alpha"]),
                                  ("Color", "Color", tint.outputs["Color"]), ("Alpha", "Float", tint.outputs["Alpha"]), ("First picture", "Float", first_of.outputs[0]),
                                  ("Row", "Float", first_of.outputs[1])):
            tree.interface.new_socket(called, in_out="OUTPUT", socket_type="NodeSocket" + kind)
            tree.links.new(out, end.inputs[called])
        return tree

    def run(self, tree, held: dict, when, part, x: float, y: float) -> tuple:
        """A colour that's a run of them, at a time (a socket): (it, how much of it there is). part: between two of them, how far along."""
        said = []
        for n, end in enumerate(held["ends"]):
            if not isinstance(end[0], (list, tuple)):
                said.append((tuple(end[:3]), end[3]))
                continue
            ramp = _node(tree, "ShaderNodeValToRGB", x, y - 260 * n)
            tree.links.new(part if held["any"] else when, ramp.inputs[0])
            particles._stops(ramp.color_ramp, end)
            said.append((ramp.outputs["Color"], ramp.outputs["Alpha"]))
        if len(said) == 1:
            return said[0]
        (one, a), (other, b) = said
        return self.laid(tree, "MIX", one, other, part, x + 300, y), self.maths(tree, "ADD", self.maths(tree, "MULTIPLY", a, self.maths(tree, "SUBTRACT", 1.0, part, x + 300, y - 200), x + 450, y - 200),
                                                                                self.maths(tree, "MULTIPLY", b, part, x + 450, y - 350), x + 600, y - 200)

    def aged(self, tree, how: dict, uv: str) -> tuple:
        """(a particle's colour, how much of it there is, where on its picture it is, what's within how wide it is by now or None), at its age. how:
        what particles.over() says changes with it."""
        age, where = _node(tree, "ShaderNodeGroup", -2300, 0), _node(tree, "ShaderNodeUVMap", -2300, 400)
        age.node_tree, where.uv_map = self.ages(), uv
        said, at = age.outputs, where.outputs[0]
        rgb, much, inside = said["Color"], said["Alpha"], None

        def tinted(held: dict | None, when, y: float) -> None:
            """Its colour, times a run of them."""
            nonlocal rgb, much
            if held:
                more, clear = self.run(tree, held, when, said["Any"], -2000, y)
                rgb = self.times(tree, rgb, more, -1350, y) if hasattr(more, "links") or any(abs(c - 1) > 1e-3 for c in more) else rgb
                much = self.maths(tree, "MULTIPLY", much, clear, -1350, y - 200) if hasattr(clear, "links") or clear < 0.999 else much
        tinted(how["tints"], said["Age"], 0)
        if how["along"]:   # (a trail: from the particle back)
            split = _node(tree, "ShaderNodeSeparateXYZ", -2300, -500)
            tree.links.new(at, split.inputs[0])
            behind = self.maths(tree, "SUBTRACT", 1.0, split.outputs[0], -2150, -500)
            tinted(how["along"], behind, -600)
        for n, held in enumerate(how["over"]):
            tinted(held, said["Age"], -1200 - 600 * n)
        if how["narrow"] or how["over"] and not how["along"]:
            split, both = _node(tree, "ShaderNodeSeparateXYZ", -2300, -2000), _node(tree, "ShaderNodeCombineXYZ", -1300, -2000)
            tree.links.new(at, split.inputs[0])
            tree.links.new(split.outputs[0] if how["along"] else said["Age"], both.inputs[0])   # (how far along a ribbon a particle is goes with how old that is)
            across = split.outputs[1]
            if how["narrow"]:   # (it's as wide as its particle is by now: the picture's drawn that much narrower on what's as wide as it gets)
                ramp = _node(tree, "ShaderNodeValToRGB", -2300, -2200)
                tree.links.new(said["Age"], ramp.inputs[0])
                particles._stops(ramp.color_ramp, [(when, wide, wide, wide, 1.0) for when, wide in how["narrow"]])
                off = self.maths(tree, "DIVIDE", self.maths(tree, "SUBTRACT", across, 0.5, -2000, -2100), self.maths(tree, "MAXIMUM", ramp.outputs["Color"], 1e-4, -2000, -2250), -1850, -2100)
                inside = self.maths(tree, "LESS_THAN", self.maths(tree, "ABSOLUTE", off, 0.0, -1700, -2250), 0.5, -1550, -2250)
                across, much = self.maths(tree, "ADD", off, 0.5, -1550, -2100), self.maths(tree, "MULTIPLY", much, inside, -1100, -700)
            tree.links.new(across, both.inputs[1])
            at = both.outputs[0]
        return rgb, much, self.shown(tree, how["sheet"], said, at) if how["sheet"] else at, inside

    def shown(self, tree, s: dict, said, at):
        """Where on a sheet of pictures the one is that a particle shows at its age."""
        many = s["across"] if s["row"] is not None else s["across"] * s["down"]
        if s["fps"]:
            done = self.maths(tree, "MULTIPLY", said["Seconds"], s["fps"] / many, -2000, 900)
        else:
            ends = []
            for n, end in enumerate(s["over"]):
                if not isinstance(end, list):
                    ends.append(end)
                    continue
                if len(end) == 2 and end[0][0] == 0 and end[1][0] == 1:   # (straight from the one to the other)
                    ends.append(self.maths(tree, "ADD", self.maths(tree, "MULTIPLY", said["Age"], end[1][1] - end[0][1], -2000, 900 + 200 * n), end[0][1], -1850, 900 + 200 * n))
                    continue
                low, high = min(v for _, v in end), max(v for _, v in end)
                ramp = _node(tree, "ShaderNodeValToRGB", -2000, 900 + 250 * n)
                tree.links.new(said["Age"], ramp.inputs[0])
                particles._stops(ramp.color_ramp, [(t, *[(v - low) / (high - low)] * 3, (v - low) / (high - low)) for t, v in end])
                ends.append(self.maths(tree, "ADD", self.maths(tree, "MULTIPLY", ramp.outputs["Alpha"], high - low, -1850, 900 + 200 * n), low, -1700, 900 + 200 * n))
            done = ends[0]
            if len(ends) > 1:
                done = self.maths(tree, "ADD", done, self.maths(tree, "MULTIPLY", self.maths(tree, "SUBTRACT", ends[1], ends[0], -1550, 1100), said["Any other"], -1400, 1100), -1250, 1000)
            done = self.maths(tree, "MULTIPLY", done, s["times"], -1550, 900)
        which = self.maths(tree, "FLOOR", self.maths(tree, "MULTIPLY", self.maths(tree, "FRACT", self.maths(tree, "ADD", done, said["First picture"], -1700, 700), 0.0, -1550, 700),
                                                     many, -1400, 700), 0.0, -1250, 700)
        across = self.maths(tree, "MODULO", which, s["across"], -1100, 700)
        down = self.maths(tree, "FLOOR", self.maths(tree, "DIVIDE", which, s["across"], -1100, 550), 0.0, -950, 550) if s["row"] is None else said["Row"]
        split, both = _node(tree, "ShaderNodeSeparateXYZ", -1100, 400), _node(tree, "ShaderNodeCombineXYZ", -600, 500)
        tree.links.new(at, split.inputs[0])
        tree.links.new(self.maths(tree, "DIVIDE", self.maths(tree, "ADD", split.outputs[0], across, -900, 700), s["across"], -750, 700), both.inputs[0])
        tree.links.new(self.maths(tree, "DIVIDE", self.maths(tree, "ADD", split.outputs[1], self.maths(tree, "SUBTRACT", s["down"] - 1, down, -800, 550), -750, 400), s["down"], -700, 300), both.inputs[1])
        return both.outputs[0]

    def particle(self, said: dict, look: dict | None, how: dict):
        """A particle's material. said: what shared/particles.painted() says of it. look: as make()'s, for one that's lit as the rest of the scene
        is. how: what changes over a particle's life (particles.over())."""
        lost = bool(how.get("flat") and said["main"] and self.image(said["main"]["guid"]) is None)   # (its picture isn't here: a dot is nearer to it than a square)
        if said["lit"] and look and not lost:
            m = self.make(look)
            tree = m.node_tree
            shader, (rgb, much, where, inside) = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), self.aged(tree, how, particles.UV)
            for picture in [n for n in tree.nodes if n.type == "TEX_IMAGE" and self.by_its_mesh(n)] if how["sheet"] else ():
                self.placed(tree, where, picture)
            for name, out in (("Base Color", rgb), ("Alpha", much)):
                socket = shader.inputs[name]
                under = socket.links[0].from_socket if socket.is_linked else None
                if name == "Base Color":
                    tree.links.new(self.times(tree, out, under or tuple(socket.default_value), -100, 500), socket)
                elif look["alpha"] != "SOLID":
                    tree.links.new(self.maths(tree, "MULTIPLY", under or socket.default_value, out, -100, 150), socket)
                elif inside is not None:
                    tree.links.new(inside, socket)
                    if bpy.app.version >= (4, 2, 0):
                        m.surface_render_method = "DITHERED"
                    else:
                        m.blend_method = "CLIP"
            m.use_backface_culling = False
            m[particles.SOLID] = look["alpha"] == "SOLID"
            return m
        m = bpy.data.materials.new(said["name"][:60] or "Particles")
        m.use_nodes = True
        tree = m.node_tree
        tree.nodes.clear()
        end = _node(tree, "ShaderNodeOutputMaterial", 700, 0)
        rgb, much, where, inside = self.aged(tree, how, particles.UV)
        how_so = "over" if lost and said["how"] in ("cut", "solid") else "cut" if said["how"] == "solid" and inside is not None else said["how"]
        main = self.picture(tree, said["main"], -900, 200)
        if main:
            self.placed(tree, where, main)
            rgb, much = self.times(tree, main.outputs["Color"], rgb, -400, 200), self.maths(tree, "MULTIPLY", self.seen_through(tree, main), much, -400, -100)
        elif lost or said["dot"]:   # (Unity's own soft dot, or what's shown instead: there's only the one, on a sheet too)
            if how["sheet"]:
                where = _node(tree, "ShaderNodeUVMap", -1200, 200)
                where.uv_map = particles.UV
                where = where.outputs[0]
            middle, away = _node(tree, "ShaderNodeVectorMath", -1000, 200), _node(tree, "ShaderNodeVectorMath", -800, 200)
            middle.operation, away.operation = "SUBTRACT", "LENGTH"
            middle.inputs[1].default_value = (0.5, 0.5, 0.0)
            tree.links.new(where, middle.inputs[0])
            tree.links.new(middle.outputs[0], away.inputs[0])
            near = self.maths(tree, "MAXIMUM", self.maths(tree, "SUBTRACT", 1.0, self.maths(tree, "MULTIPLY", away.outputs["Value"], 2.0, -650, 200), -500, 200), 0.0, -350, 200)
            much = self.maths(tree, "MULTIPLY", self.maths(tree, "POWER", near, 1.6, -200, 200), much, -50, 100)
        tint, glow = said["colour"], said["glow"]
        bright = max(1.0, *(c + g for c, g in zip(tint, glow)))
        if any(abs(c - 1) > 1e-3 for c in tint[:3]):
            rgb = self.times(tree, rgb, [c / bright for c in tint[:3]], -100, 200)
        if any(glow):
            where_it = self.picture(tree, said["glows"], -900, -700)
            more = [g / bright for g in glow]
            if where_it:
                self.placed(tree, where, where_it)
                more = self.times(tree, where_it.outputs["Color"], more, -400, -600)
            rgb = self.laid(tree, "ADD", rgb, more, 1.0, 0, 300)
        much = self.maths(tree, "MULTIPLY", much, tint[3], 100, -100) if tint[3] < 0.999 else much
        clear, light = _node(tree, "ShaderNodeBsdfTransparent", 200, 100), _node(tree, "ShaderNodeEmission", 200, 0)
        light.inputs["Strength"].default_value = bright
        tree.links.new(rgb, light.inputs["Color"])
        how, out = how_so, light.outputs[0]
        if how == "cut":
            much = inside if said["how"] == "solid" else self.maths(tree, "GREATER_THAN", much, said["cutoff"], 200, -200)
        if how == "add":
            both = _node(tree, "ShaderNodeAddShader", 450, 0)
            tree.links.new(much if bright == 1.0 else self.maths(tree, "MULTIPLY", much, bright, 100, -250), light.inputs["Strength"])
            tree.links.new(clear.outputs[0], both.inputs[0])
            tree.links.new(light.outputs[0], both.inputs[1])
            out = both.outputs[0]
        elif how == "times":   # (what's behind it, darkened by its colour)
            tree.links.new(self.laid(tree, "MIX", (1.0, 1.0, 1.0), rgb, much, 0, -400), clear.inputs["Color"])
            out = clear.outputs[0]
        elif how != "solid":
            both = _node(tree, "ShaderNodeMixShader", 450, 0)
            tree.links.new(much, both.inputs[0])
            tree.links.new(clear.outputs[0], both.inputs[1])
            tree.links.new(light.outputs[0], both.inputs[2])
            out = both.outputs[0]
        tree.links.new(out, end.inputs["Surface"])
        m.diffuse_color = (*(c / bright for c in tint[:3]), 0.35)   # (in Solid view, where no material is drawn, you can see past it)
        if bpy.app.version >= (4, 2, 0):
            m.surface_render_method = "DITHERED" if how in ("cut", "solid") else "BLENDED"
        else:
            m.blend_method, m.shadow_method = {"cut": "CLIP", "solid": "OPAQUE"}.get(how, "BLEND"), "NONE"
        m[particles.SOLID] = said["how"] == "solid" and not lost
        return m

    def layers(self, tree, shader, under, look: dict) -> tuple:
        """Its decals, each laid over the colour under it (a socket, or None for one colour all over): (the colour then, [(what one does to how see-through
        it is, how much of it there is)], [(what glows, how much of it there is, how strongly)])."""
        y, cuts, glows = 1200.0, [], []
        for held in look["layers"]:
            image = self.image(held["picture"]["guid"]) if held["picture"] else None
            masks = [(self.image(mask["guid"], True), mask, which) for mask, which, _ in held["masks"]]
            if held["picture"] and image is None or any(one is None for one, *_ in masks):
                continue   # (without the picture that says where, it would be everywhere)
            frame = _node(tree, "NodeFrame", -2400, y)
            frame.label, before = "Decal: " + image.name if image else "Decal", set(tree.nodes)
            where = self.on_the_mesh(tree, held, y)
            colour, much = tuple(held["colour"]), held["alpha"]
            if image:
                picture = _node(tree, "ShaderNodeTexImage", -1400, y)
                picture.image, picture.extension = image, "CLIP" if held["clip"] else "REPEAT"
                tree.links.new(where, picture.inputs["Vector"])
                colour = self.times(tree, picture.outputs["Color"], colour, -1100, y) if any(abs(c - 1) > 1e-3 for c in colour) else picture.outputs["Color"]
                there = self.seen_through(tree, picture)
                much = self.maths(tree, "MULTIPLY", there, much, -1100, y - 200) if abs(much - 1) > 1e-3 else there
            elif held["clip"] and (held["turn"] or held["at"] != [0.0, 0.0] or held["size"] != [1.0, 1.0]):   # (a plain square of one colour)
                split = _node(tree, "ShaderNodeSeparateXYZ", -1600, y)
                tree.links.new(where, split.inputs[0])
                inside = [self.maths(tree, "LESS_THAN", self.maths(tree, "ABSOLUTE", self.maths(tree, "SUBTRACT", split.outputs[n], 0.5, -1450, y - 200 * n), 0.0, -1300, y - 200 * n), 0.5, -1150, y - 200 * n)
                          for n in (0, 1)]
                much = self.maths(tree, "MULTIPLY", self.maths(tree, "MULTIPLY", *inside, -1000, y - 100), much, -850, y - 100)
            if held["hue"] > 1e-3:
                shift = _node(tree, "ShaderNodeHueSaturation", -900, y)
                shift.inputs["Hue"].default_value = (0.5 + held["hue"]) % 1.0
                if hasattr(colour, "links"):
                    tree.links.new(colour, shift.inputs["Color"])
                else:
                    shift.inputs["Color"].default_value = (*colour, 1.0)
                colour = shift.outputs["Color"]
            for n, (_, mask, which) in enumerate(masks):
                there = self.channel(tree, self.picture(tree, mask, -1400, y - 400 - n * 300, data=True), which, -1100, y - 400 - n * 300)
                much = self.maths(tree, "MULTIPLY", much, there, -700, y - 400 - n * 300)
            if held["face"]:
                behind = _node(tree, "ShaderNodeNewGeometry", -900, y - 200).outputs["Backfacing"]
                much = self.maths(tree, "MULTIPLY", much, behind if held["face"] == 2 else self.maths(tree, "SUBTRACT", 1.0, behind, -700, y - 200), -550, y - 200)
            if held["cuts"]:
                cuts.append((held["cuts"], much))
            if held["glow"] > 1e-3:
                glows.append((colour, much, held["glow"]))
            if held["share"] > 1e-3:
                under = tuple(look["colour"][:3]) if under is None else under
                over = self.laid(tree, "MIX", self.times(tree, colour if hasattr(colour, "links") else self.plain(tree, colour, -600, y + 200), under, -500, y + 200),
                                 self.laid(tree, "ADD", under, colour, 1.0, -500, y), 0.5, -300, y + 100) if held["lays"] == "MIXED" else colour
                share = much if held["share"] > 0.999 else self.maths(tree, "MULTIPLY", much, held["share"], -400, y - 200)
                under = self.laid(tree, "MIX" if held["lays"] == "MIXED" else held["lays"], under, over, share, -200, y)
                if held["lays"] == "SUBTRACT":
                    under.node.clamp_result = True
            for node in set(tree.nodes) - before:
                node.parent = frame
            y += 900
        if under is not None and hasattr(under, "links"):
            tree.links.new(under, shader.inputs["Base Color"])
        return under, cuts, glows

    def plain(self, tree, colour, x: float, y: float):
        """One colour, as a socket."""
        given = _node(tree, "ShaderNodeRGB", x, y)
        given.outputs[0].default_value = (*colour[:3], 1.0)
        return given.outputs[0]

    def on_the_mesh(self, tree, held: dict, y: float):
        """Where on a decal's picture a point of the mesh is."""
        if held["uv"]:   # (named once it's on a mesh: fit())
            at = _node(tree, "ShaderNodeUVMap", -2400, y)
            at.name = f"{WHICH}{held['uv']}"
            out = at.outputs[0]
        else:
            out = _node(tree, "ShaderNodeTexCoord", -2400, y).outputs["UV"]
        if held["round"]:
            return self.round(tree, out, held, y)
        if held["mirror"]:
            split, both = _node(tree, "ShaderNodeSeparateXYZ", -2200, y), _node(tree, "ShaderNodeCombineXYZ", -1800, y)
            tree.links.new(out, split.inputs[0])
            across = self.maths(tree, "ABSOLUTE", self.maths(tree, "SUBTRACT", split.outputs[0], 0.5, -2100, y), 0.0, -2000, y) if held["mirror"] == 1 else \
                self.maths(tree, "MODULO", split.outputs[0], 0.5, -2000, y)
            tree.links.new(self.maths(tree, "ADD", across, 0.5, -1900, y), both.inputs[0])
            tree.links.new(split.outputs[1], both.inputs[1])
            out = both.outputs[0]
        place = _node(tree, "ShaderNodeMapping", -1650, y)
        place.vector_type = "TEXTURE" if held["turned"] else "POINT"
        place.inputs["Location"].default_value = (*held["at"], 0.0)
        place.inputs["Rotation"].default_value = (0.0, 0.0, held["turn"])
        place.inputs["Scale"].default_value = (*held["size"], 1.0)
        tree.links.new(out, place.inputs["Vector"])
        return place.outputs["Vector"]

    def round(self, tree, out, held: dict, y: float):
        """Where on a picture that goes round the middle of the UV map a point is: along it by which way from the middle that is, and up it by how far."""
        times, coil, up = held["round"]
        middle, split, both = _node(tree, "ShaderNodeVectorMath", -2250, y), _node(tree, "ShaderNodeSeparateXYZ", -2100, y), _node(tree, "ShaderNodeCombineXYZ", -1500, y)
        middle.operation, middle.inputs[1].default_value = "SUBTRACT", (0.5, 0.5, 0.0)
        tree.links.new(out, middle.inputs[0])
        tree.links.new(middle.outputs[0], split.inputs[0])
        far = _node(tree, "ShaderNodeVectorMath", -2100, y - 200)
        far.operation = "LENGTH"
        tree.links.new(middle.outputs[0], far.inputs[0])
        far = self.maths(tree, "LOGARITHM", self.maths(tree, "MAXIMUM", far.outputs["Value"], 1e-4, -1950, y - 200), 2.0, -1800, y - 200)
        turn = self.maths(tree, "MULTIPLY", self.maths(tree, "ARCTAN2", split.outputs[1], split.outputs[0], -1950, y), times / math.tau, -1800, y)
        tree.links.new(self.maths(tree, "ADD", turn, self.maths(tree, "MULTIPLY", far, coil, -1650, y - 200), -1600, y) if coil else turn, both.inputs[0])
        tree.links.new(self.maths(tree, "MULTIPLY", far, up, -1650, y - 350), both.inputs[1])
        return both.outputs[0]

    def also_glows(self, tree, shader, glows: list) -> None:
        """Decals that glow, beside what glows already."""
        lit, strength = shader.inputs.get("Emission Color") or shader.inputs["Emission"], shader.inputs["Emission Strength"]
        for n, (colour, much, how) in enumerate(glows):
            how = min(how, 50.0)
            if strength.default_value <= 0 or not lit.is_linked and not any(lit.default_value[:3]):
                out, strength.default_value = self.laid(tree, "MIX", None, colour, much, -100, -1000 - 200 * n), how
            else:
                under = lit.links[0].from_socket if lit.is_linked else tuple(lit.default_value[:3])
                share = how / strength.default_value
                colour = self.times(tree, colour if hasattr(colour, "links") else self.plain(tree, colour, -500, -1000 - 200 * n), [share] * 3, -300, -1000 - 200 * n) if abs(share - 1) > 1e-3 else colour
                out = self.laid(tree, "ADD", under, colour, much, -100, -1000 - 200 * n)
            tree.links.new(out, lit)

    def see_through(self, m, tree, shader, main, look: dict, cuts: list = ()) -> None:
        """Its alpha, when that matters, and how much of it is left when a toggle has it vanish. cuts: what its decals do to it (layers())."""
        left = look["left"]
        if look["alpha"] == "SOLID" and left > 0.999:
            return
        alpha, faded = self.seen_through(tree, main) if main and look["alpha"] != "SOLID" else None, look["colour"][3] if look["alpha"] != "SOLID" else 1.0
        cuts = cuts if look["alpha"] != "SOLID" else ()
        if alpha is None and not cuts:
            shader.inputs["Alpha"].default_value = faded * left
        else:
            if alpha is None:
                alpha = faded
            elif faded < 0.999:
                alpha = self.maths(tree, "MULTIPLY", alpha, faded, -600, 60)
            for how, much in cuts:
                alpha = much if how == 1 else self.maths(tree, {2: "MULTIPLY", 3: "ADD", 4: "SUBTRACT", 5: "MINIMUM", 6: "MAXIMUM"}[how], alpha, much, -500, 60)
            if not hasattr(alpha, "links"):
                alpha = self.maths(tree, "ADD", alpha, 0.0, -500, 60)
            if look["alpha"] == "CUT":
                alpha = self.maths(tree, "GREATER_THAN", alpha, look["cutoff"], -400, 60)
            if left < 0.999:
                alpha = self.maths(tree, "MULTIPLY", alpha, left, -250, 60)
            tree.links.new(alpha, shader.inputs["Alpha"])
        if bpy.app.version >= (4, 2, 0):
            m.surface_render_method = "DITHERED"
        else:
            m.blend_method = "CLIP" if look["alpha"] == "CUT" and left > 0.999 else "HASHED"
            m.shadow_method = "HASHED"

    def surface(self, tree, shader, look: dict) -> None:
        """How metallic and rough it is, and its normal map."""
        metal = self.picture(tree, look["metal"], -900, -50, data=True)
        rough = ROUGH if look["toon"] and not look["metal"] and not look["metallic"] else 1 - look["smooth"]
        shader.inputs["Metallic"].default_value = look["metallic"] if metal or not look["metal"] else 0.0
        shader.inputs["Roughness"].default_value = min(max(rough, 0.05), 1.0) if metal or not look["metal"] else 0.6
        if metal:
            tree.links.new(self.maths(tree, "MULTIPLY", self.channel(tree, metal, look["metal_in"], -650, -50), look["metallic"], -400, -50),
                           shader.inputs["Metallic"])
            which = look["smooth_in"]
            if which:
                said = self.maths(tree, "MULTIPLY", self.channel(tree, metal, which[-1], -650, -50), look["smooth"], -400, -200)
                tree.links.new(said if which[0] == "-" else self.maths(tree, "SUBTRACT", 1.0, said, -200, -200), shader.inputs["Roughness"])
        normal = self.picture(tree, look["normal"], -900, -400, data=True)
        if normal:
            bump = _node(tree, "ShaderNodeNormalMap", -400, -400)
            bump.inputs["Strength"].default_value = min(max(look["bump"], 0.0), 10.0)
            tree.links.new(normal.outputs["Color"], bump.inputs["Color"])
            tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])

    def matcaps(self, tree, shader, under, look: dict) -> None:
        """Its matcaps, each laid over the colour under it (a socket, or None for one colour all over), where its masks say."""
        faced, y = {}, 900.0
        for cap in look["matcaps"]:
            held = [(self.image(mask["guid"], True), mask, which, dark) for mask, which, dark in cap["masks"]]
            if self.image(cap["picture"]["guid"]) is None or any(image is None for image, *_ in held):
                continue   # (without the picture that says where, it would be everywhere)
            frame = _node(tree, "NodeFrame", 0, y)
            frame.label, before = "Matcap: " + self.image(cap["picture"]["guid"]).name, set(tree.nodes)
            picture = _node(tree, "ShaderNodeTexImage", -300, y)
            picture.image, picture.extension = self.image(cap["picture"]["guid"]), "EXTEND"
            tree.links.new(self.seen_from(tree, shader, cap, faced, y), picture.inputs["Vector"])
            colour, much = picture.outputs["Color"], self.seen_through(tree, picture)
            tint = [c * cap["strength"] for c in cap["colour"]]
            if any(abs(c - 1) > 0.001 for c in tint):
                colour = self.times(tree, colour, tint, 0, y)
            for n, (image, mask, which, dark) in enumerate(held):
                where = self.picture(tree, mask, -600, y - 300 - n * 300, data=True)
                there = self.channel(tree, where, which, -300, y - 300 - n * 300)
                much = self.maths(tree, "MULTIPLY", much, self.maths(tree, "SUBTRACT", 1.0, there, -100, y - 300 - n * 300) if dark else there, 0, y - 300 - n * 300)
            if under is None:
                given = _node(tree, "ShaderNodeRGB", 0, y + 200)
                given.outputs[0].default_value = (*look["colour"][:3], 1.0)
                under = given.outputs[0]
            if cap["tint"] > 0.001:
                colour = self.laid(tree, "MULTIPLY", colour, under, min(cap["tint"], 1.0), 200, y)
            x = 400
            for how, kind in (("replace", "MIX"), ("multiply", "MULTIPLY"), ("add", "ADD"), ("screen", "SCREEN"), ("mixed", "ADD")):
                if cap[how] > 0.001:
                    over = self.times(tree, colour, under, x, y - 200) if how == "mixed" else colour
                    under = self.laid(tree, kind, under, over, much if cap[how] > 0.999 else self.maths(tree, "MULTIPLY", much, min(cap[how], 1.0), x, y - 400), x + 200, y)
                    x += 400
            strength = shader.inputs["Emission Strength"]
            lit = shader.inputs.get("Emission Color") or shader.inputs["Emission"]
            if cap["glow"] > 0.001 and not lit.is_linked and strength.default_value * max(lit.default_value[:3]) <= 0:   # (a glow of its own comes first)
                tree.links.new(self.laid(tree, "MIX", None, colour, much, x, y - 200), lit)
                strength.default_value = min(cap["glow"], 50.0)
            for node in set(tree.nodes) - before:
                node.parent = frame
            y += 900
        if y > 900:
            tree.links.new(under, shader.inputs["Base Color"])

    def laid(self, tree, kind: str, under, over, much, x: float, y: float):
        """A colour over another (each a socket, or r g b; None: over black), as far as much says (a socket, or 0 to 1)."""
        mix = _node(tree, "ShaderNodeMix", x, y)
        mix.data_type, mix.blend_type = "RGBA", kind
        if hasattr(much, "links"):
            tree.links.new(much, mix.inputs[0])
        else:
            mix.inputs[0].default_value = much
        if not hasattr(under, "links"):
            mix.inputs[6].default_value = (*(under or (0.0, 0.0, 0.0))[:3], 1.0)
        else:
            tree.links.new(under, mix.inputs[6])
        if hasattr(over, "links"):
            tree.links.new(over, mix.inputs[7])
        else:
            mix.inputs[7].default_value = (*over[:3], 1.0)
        return mix.outputs[2]

    def seen_from(self, tree, shader, cap: dict, faced: dict, y: float):
        """Where on a matcap's picture a point looks: by which way it faces, as the view sees it."""
        bump = next((link.from_node for link in shader.inputs["Normal"].links), None)
        bumps = cap["bumps"] if bump is not None else 0.0
        if bumps not in faced:   # (one for all that face alike)
            flat = _node(tree, "ShaderNodeNewGeometry", -1500, y).outputs["Normal"]
            if bumps > 0.999:
                flat = bump.outputs["Normal"]
            elif bumps > 0.001:
                mix = _node(tree, "ShaderNodeMix", -1300, y)
                mix.data_type = "VECTOR"
                mix.inputs[0].default_value = bumps
                tree.links.new(flat, mix.inputs[4])
                tree.links.new(bump.outputs["Normal"], mix.inputs[5])
                flat = mix.outputs[1]
            turned = _node(tree, "ShaderNodeVectorTransform", -1100, y)
            turned.vector_type, turned.convert_from, turned.convert_to = "NORMAL", "WORLD", "CAMERA"
            tree.links.new(flat, turned.inputs[0])
            faced[bumps] = turned.outputs[0]
        place = _node(tree, "ShaderNodeMapping", -600, y)   # (the middle of the picture faces you)
        place.inputs["Scale"].default_value = (cap["border"], cap["border"], 0.0)
        place.inputs["Rotation"].default_value = (0.0, 0.0, cap["turn"] % 1.0 * 2 * math.pi)
        place.inputs["Location"].default_value = (cap["picture"]["offset"][0] + 0.5, cap["picture"]["offset"][1] + 0.5, 0.0)
        tree.links.new(faced[bumps], place.inputs["Vector"])
        return place.outputs["Vector"]

    def glow(self, tree, shader, main, look: dict) -> None:
        """What glows, and how strongly."""
        if look["strength"] <= 0 or not any(look["glow"]):
            return
        colour = shader.inputs.get("Emission Color") or shader.inputs["Emission"]
        same = main and look["emission"] and look["main"] and look["emission"]["guid"] == look["main"]["guid"]
        lit = main if same else self.picture(tree, look["emission"], -900, -750)
        mask = self.picture(tree, look["glow_mask"], -900, -1050, data=True)
        if look["emission"] and lit is None or look["glow_mask"] and mask is None:
            return   # (without the picture that says where, all of it would glow)
        out = lit.outputs["Color"] if lit else None
        if out is not None and any(c < 0.999 for c in look["glow"]):
            out = self.times(tree, out, look["glow"], -600, -750)
        if mask is not None:
            if out is None:
                given = _node(tree, "ShaderNodeRGB", -600, -900)
                given.outputs[0].default_value = (*look["glow"], 1.0)
                out = given.outputs[0]
            out = self.times(tree, out, mask.outputs["Color"], -400, -750)
        if look["glow_hue"] > 1e-3:
            if out is None:
                given = _node(tree, "ShaderNodeRGB", -600, -900)
                given.outputs[0].default_value = (*look["glow"], 1.0)
                out = given.outputs[0]
            shift = _node(tree, "ShaderNodeHueSaturation", -200, -750)
            shift.inputs["Hue"].default_value = (0.5 + look["glow_hue"]) % 1.0
            tree.links.new(out, shift.inputs["Color"])
            out = shift.outputs["Color"]
        strength = shader.inputs["Emission Strength"]
        if look["glow_over"]:   # (added to what's seen through it, however see-through it is)
            end = next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL")
            light, both = _node(tree, "ShaderNodeEmission", 0, -750), _node(tree, "ShaderNodeAddShader", 200, -300)
            colour, strength = light.inputs["Color"], light.inputs["Strength"]
            tree.links.new(shader.outputs[0], both.inputs[0])
            tree.links.new(light.outputs[0], both.inputs[1])
            tree.links.new(both.outputs[0], end.inputs["Surface"])
            end.location.x = max(end.location.x, 450)
        if out is not None:
            tree.links.new(out, colour)
        else:
            colour.default_value = (*look["glow"], 1.0)
        strength.default_value = min(look["strength"], 50.0) * (look["left"] if look["glow_over"] else 1.0)   # (one that's vanished doesn't glow)
