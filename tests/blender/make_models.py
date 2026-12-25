"""Run in Blender (tests/test_blender.py): makes the models the test's library is filled with, in the folder after --.

An avatar as an .fbx with two materials and no pictures of its own (as an FBX in a Unity package comes), the same with a
picture it names, and an .obj, .gltf, .glb, .stl, .ply, .usdc, .abc and .blend of a small hat."""
import sys
from pathlib import Path

import bpy

out = Path(sys.argv[sys.argv.index("--") + 1])
bpy.ops.preferences.addon_enable(module="io_scene_fbx")


def empty():
    """A file with nothing in it."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="io_scene_fbx")
    bpy.ops.preferences.addon_enable(module="io_scene_gltf2")


def picture(name, colour):
    """A 16 by 16 picture of one colour, saved as name."""
    image = bpy.data.images.new(name, 16, 16, alpha=True)
    image.pixels = list(colour) * 256
    path = out / name
    path.parent.mkdir(parents=True, exist_ok=True)
    image.filepath_raw, image.file_format = str(path), "PNG"
    image.save()
    return image


def cube(name, materials, collection=None):
    """A cube with these materials."""
    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.active_object
    ob.name = ob.data.name = name
    for m in materials:
        ob.data.materials.append(m)
    for n, face in enumerate(ob.data.polygons):
        face.material_index = n % max(len(materials), 1)
    if collection:
        for c in ob.users_collection:
            c.objects.unlink(ob)
        collection.objects.link(ob)
    return ob


def material(name, image=None):
    """A material, showing a picture when there is one."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    if image:
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        m.node_tree.links.new(node.outputs[0], next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0])
    return m


empty()
cube("Rusk", [material("Body"), material("\u9aea Hair"), material("Body.001")])   # (a Body.001 of its own)
bpy.ops.export_scene.fbx(filepath=str(out / "avatar.fbx"))
empty()
cube("Hoodie", [material("Cloth", picture("cloth.png", (0.1, 0.2, 0.8, 1.0)))])
bpy.ops.export_scene.fbx(filepath=str(out / "hoodie.fbx"), path_mode="STRIP")
empty()
for name, colour in (("body.png", (0.9, 0.7, 0.6, 1.0)), ("hair.png", (0.3, 0.1, 0.1, 0.5)), ("body_n.png", (0.5, 0.5, 1.0, 1.0))):
    picture(name, colour)
hats = bpy.data.collections.new("Hats")
bpy.context.scene.collection.children.link(hats)
felt = picture("textures/felt.png", (0.2, 0.6, 0.3, 1.0))
hat = cube("Hat", [material("Felt", felt)], hats)
bpy.ops.object.select_all(action="DESELECT")
hat.select_set(True)
bpy.context.view_layer.objects.active = hat
bpy.ops.wm.obj_export(filepath=str(out / "hat.obj"), path_mode="RELATIVE")
bpy.ops.export_scene.gltf(filepath=str(out / "hat.gltf"), export_format="GLTF_SEPARATE")
bpy.ops.export_scene.gltf(filepath=str(out / "hat.glb"), export_format="GLB")
bpy.ops.wm.ply_export(filepath=str(out / "hat.ply"))
bpy.ops.wm.usd_export(filepath=str(out / "hat.usdc"), selected_objects_only=True)
bpy.ops.wm.alembic_export(filepath=str(out / "hat.abc"), selected=True, as_background_job=False)
if bpy.app.version < (5, 0, 0):   # (Blender 5 no longer has Collada)
    bpy.ops.wm.collada_export(filepath=str(out / "hat.dae"), selected=True)
if hasattr(bpy.ops.wm, "stl_export") and bpy.app.version >= (4, 1, 0):
    bpy.ops.wm.stl_export(filepath=str(out / "hat.stl"))
else:
    bpy.ops.export_mesh.stl(filepath=str(out / "hat.stl"))
extra = bpy.data.collections.new("Spare parts")
bpy.context.scene.collection.children.link(extra)
cube("Buckle", [], extra)
cube("Pin", [])   # (in no collection, beside an empty one, as Blender's own first file has)
bpy.context.scene.collection.children.link(bpy.data.collections.new("Collection"))
script = bpy.data.texts.new("run_me.py")
script.write("import bpy\nbpy.app.driver_namespace['hoard_ran'] = True\n")
script.use_module = True   # (Blender runs it as the file opens, when Auto Run is on)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "hat.blend"))
felt.filepath = "//textures/felt.png"
bpy.ops.wm.save_mainfile()
print("MADE", sorted(p.name for p in out.rglob("*") if p.is_file()))
