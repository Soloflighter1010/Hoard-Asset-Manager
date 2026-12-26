"""Run by picturing.py in a Blender of its own, with no window: draw the objects in things.blend, those in shown.json, as
picture.png, all three in the folder it's given. It draws with Cycles, on the processor, so it needs no graphics card. (sketching.py
draws with it too.)"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy
from mathutils import Euler, Vector

WIDE = 640                       # pixels along each side of the picture
BACKGROUND = (0.62, 0.60, 0.57)


def corners(objects, dg) -> list:
    """Points that everything drawn is within, as it's posed: some of its own, and enough of them."""
    out = []
    for ob in objects:
        held = ob.evaluated_get(dg)
        mesh = held.to_mesh()
        if mesh is None or not mesh.vertices:
            continue
        flat = numpy.empty(len(mesh.vertices) * 3, numpy.float32)
        mesh.vertices.foreach_get("co", flat)
        at = flat.reshape(-1, 3) @ numpy.array(held.matrix_world.to_3x3()).T + numpy.array(held.matrix_world.translation)
        at = at[numpy.isfinite(at).all(axis=1)]
        if len(at):
            keep = [f(at @ way) for way in numpy.array([(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z], numpy.float32)
                    for f in (numpy.argmin, numpy.argmax)]
            out.append(at[numpy.unique(keep)])
        held.to_mesh_clear()
    return numpy.concatenate(out).ravel().tolist() if out else []


def light(scene, way: tuple, energy: float) -> None:
    """A sun, from this way."""
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.angle = energy, 0.3
    sun.rotation_euler = Vector(way).to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(sun)


def world() -> "bpy.types.World":
    """A plain background, and soft light from all round."""
    out = bpy.data.worlds.new("picture")
    out.use_nodes = True
    nodes, links = out.node_tree.nodes, out.node_tree.links
    nodes.clear()
    seen, lit, mix, path, end = (nodes.new(f"ShaderNode{n}") for n in ("Background", "Background", "MixShader", "LightPath", "OutputWorld"))
    seen.inputs[0].default_value, lit.inputs[0].default_value, lit.inputs[1].default_value = (*BACKGROUND, 1), (1, 1, 1, 1), 0.55
    for a, b in ((path.outputs["Is Camera Ray"], mix.inputs[0]), (lit.outputs[0], mix.inputs[1]), (seen.outputs[0], mix.inputs[2]), (mix.outputs[0], end.inputs[0])):
        links.new(a, b)
    return out


def without_whats_lost() -> None:
    """Where a picture a material shows isn't there, Blender draws pink: plain grey says as much, and looks better."""
    for m in bpy.data.materials:
        if m.library or not m.node_tree:
            continue
        links = m.node_tree.links
        for node in [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and (n.image is None or not n.image.has_data and not n.image.size[0])]:
            for link in [x for out in node.outputs for x in out.links]:
                to = link.to_socket
                links.remove(link)
                if to.type == "RGBA":
                    to.default_value = (0.7, 0.7, 0.7, 1)


def main(work: Path) -> None:
    """Draw it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(work / "things.blend")) as (there, here):
        names = list(there.objects)
        here.objects = list(there.objects)
    shown = set(json.loads((work / "shown.json").read_text("utf-8", "surrogatepass")))
    scene = bpy.context.scene
    drawn = []
    for ob, name in zip(here.objects, names):
        if ob is None:
            continue
        scene.collection.objects.link(ob)
        ob.hide_viewport, ob.hide_render = False, name not in shown or ob.type in ("LIGHT", "CAMERA")
        if not ob.hide_render:
            drawn.append(ob)
    if not draw(scene, drawn, work / "picture.png"):
        sys.exit(4)


def draw(scene, drawn: list, to: Path, wide: int = WIDE, samples: int = 32) -> bool:
    """Draw these, on their own in this scene, as a picture. False when there's nothing to see of them."""
    without_whats_lost()
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    camera.data.lens, scene.camera = 85, camera
    camera.rotation_euler = Euler((math.radians(83), 0, math.radians(18)))   # (from its front, a little above and to one side)
    scene.collection.objects.link(camera)
    scene.render.resolution_x = scene.render.resolution_y = wide
    scene.render.resolution_percentage = 100
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    points = corners(drawn, dg)
    if not points:
        return False
    camera.location, _ = camera.camera_fit_coords(dg, points)
    back = camera.matrix_world.to_quaternion() @ Vector((0, 0, 1))
    far = max((Vector(p) - camera.location).length for p in zip(*[iter(points)] * 3))
    camera.location += back * far * 0.07   # (room round it)
    camera.data.clip_start, camera.data.clip_end = far / 1000, far * 10
    light(scene, (-0.5, -0.8, 0.9), 2.2)
    light(scene, (0.9, -0.3, 0.4), 0.8)
    light(scene, (0.2, 1.0, 0.7), 1.2)
    scene.world = world()
    scene.view_settings.view_transform = "Standard"
    scene.render.engine = "CYCLES"
    scene.cycles.device, scene.cycles.samples = "CPU", samples
    scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = 3, 24
    try:
        scene.cycles.use_denoising, scene.cycles.denoiser = True, "OPENIMAGEDENOISE"
    except TypeError:   # (a Blender built without it)
        scene.cycles.use_denoising = False
    scene.render.image_settings.file_format, scene.render.image_settings.color_mode = "PNG", "RGB"
    scene.render.filepath = str(to)
    bpy.ops.render.render(write_still=True)
    return True


if __name__ == "__main__":
    main(Path(sys.argv[sys.argv.index("--") + 1]))
