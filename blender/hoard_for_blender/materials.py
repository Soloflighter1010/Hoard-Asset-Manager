"""A Unity material as Blender's: its picture, colour, matcaps, see-through parts, normal map, metal, roughness and glow, on a
Principled BSDF. What a material looks like is worked out by Hoard's own reader (shared/unitymaterials.py)."""
from __future__ import annotations

import math

import bpy

ROUGH = 0.85                     # what a toon shader's own look is nearest to: no shine unless it says so


def _node(tree, kind: str, x: float, y: float):
    """A new node, at a place."""
    node = tree.nodes.new(kind)
    node.location = (x, y)
    return node


class Maker:
    """Makes a Blender material for each Unity one, once. pictures(a GUID) is where that picture is on the disk, or None. caps, glow:
    with the material's matcaps and emission, or without (preparing.py)."""

    def __init__(self, pictures, caps: bool = True, glow: bool = True):
        self.pictures, self.images, self.lost, self.caps, self.glows = pictures, {}, set(), caps, glow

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
            return node.outputs["Alpha"]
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
        self.see_through(m, tree, shader, main, look)
        self.surface(tree, shader, look)
        if self.glows:
            self.glow(tree, shader, main, look)
        if self.caps:
            self.matcaps(tree, shader, out, look)
        m.use_backface_culling = not look["two_sided"]
        return m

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

    def particle(self, said: dict, look: dict | None, colour: str, uv: str):
        """A particle's material. said: what shared/particles.painted() says of it. look: as make()'s, for one that's lit as the rest of the scene
        is. colour, uv: what each particle's own colour, and its place in the picture, are called on its mesh."""
        if said["lit"] and look:
            m = self.make(look)
            tree = m.node_tree
            shader, own = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), _node(tree, "ShaderNodeAttribute", -200, 700)
            own.attribute_name = colour
            for name, out in (("Base Color", own.outputs["Color"]), ("Alpha", own.outputs["Alpha"])):
                socket = shader.inputs[name]
                under = socket.links[0].from_socket if socket.is_linked else None
                if name == "Base Color":
                    tree.links.new(self.times(tree, out, under or tuple(socket.default_value), -100, 500), socket)
                elif look["alpha"] != "SOLID":
                    tree.links.new(self.maths(tree, "MULTIPLY", under or socket.default_value, out, -100, 150), socket)
            m.use_backface_culling = False
            return m
        m = bpy.data.materials.new(said["name"][:60] or "Particles")
        m.use_nodes = True
        tree = m.node_tree
        tree.nodes.clear()
        end, own, where = _node(tree, "ShaderNodeOutputMaterial", 700, 0), _node(tree, "ShaderNodeAttribute", -700, -300), _node(tree, "ShaderNodeUVMap", -1200, 200)
        own.attribute_name, where.uv_map = colour, uv
        rgb, much = own.outputs["Color"], own.outputs["Alpha"]
        main = self.picture(tree, said["main"], -900, 200)
        if main:
            self.placed(tree, where.outputs[0], main)
            rgb, much = self.times(tree, main.outputs["Color"], rgb, -400, 200), self.maths(tree, "MULTIPLY", main.outputs["Alpha"], much, -400, -100)
        elif said["main"] or said["dot"]:   # (Unity's own soft dot; or its picture isn't here, and a dot is nearer to it than a square)
            middle, away = _node(tree, "ShaderNodeVectorMath", -1000, 200), _node(tree, "ShaderNodeVectorMath", -800, 200)
            middle.operation, away.operation = "SUBTRACT", "LENGTH"
            middle.inputs[1].default_value = (0.5, 0.5, 0.0)
            tree.links.new(where.outputs[0], middle.inputs[0])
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
                self.placed(tree, where.outputs[0], where_it)
                more = self.times(tree, where_it.outputs["Color"], more, -400, -600)
            rgb = self.laid(tree, "ADD", rgb, more, 1.0, 0, 300)
        much = self.maths(tree, "MULTIPLY", much, tint[3], 100, -100) if tint[3] < 0.999 else much
        clear, light = _node(tree, "ShaderNodeBsdfTransparent", 200, 100), _node(tree, "ShaderNodeEmission", 200, 0)
        light.inputs["Strength"].default_value = bright
        tree.links.new(rgb, light.inputs["Color"])
        how, out = said["how"], light.outputs[0]
        if how == "cut":
            much = self.maths(tree, "GREATER_THAN", much, said["cutoff"], 200, -200)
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
        return m

    def see_through(self, m, tree, shader, main, look: dict) -> None:
        """Its alpha, when that matters."""
        if look["alpha"] == "SOLID":
            return
        alpha, faded = main.outputs["Alpha"] if main else None, look["colour"][3]
        if alpha is None:
            shader.inputs["Alpha"].default_value = faded
        else:
            if faded < 0.999:
                alpha = self.maths(tree, "MULTIPLY", alpha, faded, -600, 60)
            if look["alpha"] == "CUT":
                alpha = self.maths(tree, "GREATER_THAN", alpha, look["cutoff"], -400, 60)
            tree.links.new(alpha, shader.inputs["Alpha"])
        if bpy.app.version >= (4, 2, 0):
            m.surface_render_method = "DITHERED"
        else:
            m.blend_method = "CLIP" if look["alpha"] == "CUT" else "HASHED"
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
            colour, much = picture.outputs["Color"], picture.outputs["Alpha"]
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
        strength.default_value = min(look["strength"], 50.0)
