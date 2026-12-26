"""Run in Blender (tests/test_blender.py): makes the models the test's library is filled with, in the folder after --.

An avatar as an .fbx with two materials and no pictures of its own (as an FBX in a Unity package comes), the same with a
picture it names, an avatar and a jacket for it, each on a skeleton (for sample_prefabs.py), and an .obj, .gltf, .glb,
.stl, .ply, .usdc, .abc and .blend of a small hat."""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from tests.blender.sample_prefabs import SKELETON, WORN  # noqa: E402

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


def skeleton(bones):
    """An armature with these bones (sample_prefabs.SKELETON's: a name, what it's in, and where in that, as Unity has it: Y is up),
    and where each is in it."""
    data = bpy.data.armatures.new("Armature")
    ob = bpy.data.objects.new("Armature", data)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    at = {}
    for name, above, (x, y, z) in bones:
        way = at.get(above, (0, 0, 0))
        at[name] = (way[0] + x, way[1] - z, way[2] + y)
        if above:   # (the first is the armature itself)
            bone = data.edit_bones.new(name)
            bone.head = at[name]
            bone.tail = (at[name][0], at[name][1], at[name][2] + 0.08)
            bone.parent = data.edit_bones.get(above)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob, at


def on_bones(name, armature, at, bones, size, m, keys, badge=None):
    """A mesh with a small box at each of these bones, moved by that bone alone, and shape keys that lift the points of one. badge: a
    bone whose box has its UVs in the next tile."""
    points, faces, owners = [], [], []
    box = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    for bone in bones:
        first = len(points)
        points += [tuple(c + d * size for c, d in zip(at[bone], corner)) for corner in box]
        owners += [bone] * 8
        faces += [tuple(first + k for k in f) for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    ob = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    mesh.materials.append(m)
    layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        corner = box[loop.vertex_index % 8]
        layer.data[loop.index].uv = (0.5 + corner[0] * 0.2 + (owners[loop.vertex_index] == badge), 0.5 + corner[2] * 0.2)
    for bone in bones:
        ob.vertex_groups.new(name=bone).add([n for n, b in enumerate(owners) if b == bone], 1.0, "REPLACE")
    ob.shape_key_add(name="Basis")
    for key, bone in keys:
        held = ob.shape_key_add(name=key, from_mix=False)
        for n, b in enumerate(owners):
            if b == bone:
                held.data[n].co.z += 0.03
    ob.modifiers.new("Armature", "ARMATURE").object = armature
    return ob


empty()
rig, places = skeleton(SKELETON)
on_bones("Body", rig, places, [b[0] for b in SKELETON[1:]], 0.05, material("Skin"), [("Hide chest", "Chest"), ("Smile", "Head")])
bpy.ops.export_scene.fbx(filepath=str(out / "kitsu.fbx"), add_leaf_bones=False)
empty()
worn = [b for b in SKELETON if b[0] in WORN] + [("Ribbon", "Chest", (0, 0, 0.1)), ("Ribbon end", "Ribbon", (0, -0.2, 0))]
rig, places = skeleton(worn)
on_bones("Jacket", rig, places, [b[0] for b in worn[1:]], 0.06, material("Cloth"), [("Smile", "Chest")], badge="Spine")
bpy.ops.export_scene.fbx(filepath=str(out / "jacket.fbx"), add_leaf_bones=False)
empty()
rig, places = skeleton([b for b in SKELETON if b[0] in WORN])   # a cape with all that's unusual in one: see sample_prefabs.package
cape = on_bones("Cape", rig, places, WORN[1:], 0.07, material("Lining"), [("Smile", "Chest")])
for name in ("Unused", "Cloak", "Trim"):
    cape.data.materials.append(material(name))
for n, face in enumerate(cape.data.polygons):
    face.material_index = 2 if n < 6 else 0 if n < 12 else 3
sleeve = rig.pose.bones["Upper Arm_L"]
sleeve.rotation_mode, sleeve.rotation_euler, sleeve.scale = "XYZ", (0.3, 0.2, 0.4), (0.01, 0.01, 0.01)
bpy.ops.export_scene.fbx(filepath=str(out / "cape.fbx"), add_leaf_bones=False, axis_forward="Z", apply_scale_options="FBX_SCALE_ALL")
empty()
rig, places = skeleton([("Only", None, (0, 0, 0)), ("Root", "Only", (0, 0.3, 0)), ("Tail", "Root", (0, 0.3, 0.2))])
rig.name = "Only"
fur = on_bones("Fur", rig, places, ["Root", "Tail"], 0.1, material("Fur"), [])
fur.parent = rig   # (so the model has one top node)
bpy.ops.export_scene.fbx(filepath=str(out / "single.fbx"), add_leaf_bones=False)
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
