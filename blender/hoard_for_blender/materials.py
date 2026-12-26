"""A Unity material as Blender's: its picture, colour, see-through parts, normal map, metal, roughness and glow, on a
Principled BSDF. What a material looks like is worked out by Hoard's own reader (shared/unitymaterials.py)."""
from __future__ import annotations

import bpy

ROUGH = 0.85                     # what a toon shader's own look is nearest to: no shine unless it says so


def _node(tree, kind: str, x: float, y: float):
    """A new node, at a place."""
    node = tree.nodes.new(kind)
    node.location = (x, y)
    return node


class Maker:
    """Makes a Blender material for each Unity one, once. pictures(a GUID) is where that picture is on the disk, or None."""

    def __init__(self, pictures):
        self.pictures, self.images, self.lost = pictures, {}, set()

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
            shader.inputs["Base Color"].default_value = (*colour[:3], 1.0)
        m.diffuse_color = (*colour[:3], 1.0)
        self.see_through(m, tree, shader, main, look)
        self.surface(tree, shader, look)
        self.glow(tree, shader, main, look)
        m.use_backface_culling = not look["two_sided"]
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
