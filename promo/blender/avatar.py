"""Run in Blender (scripts/docs_pictures_blender.py): Hoard's mascot as an avatar, and a room to stand in, for the docs'
pictures of Hoard for Blender.

    blender -b --python promo/blender/avatar.py -- OUT_FOLDER

avatar.fbx is the mascot (mascot.py's own parts) on bones, half the size, with what it can put on as meshes of their own: the
party hat, glasses and bow of the drawing in hoard/web/mascot.js. tail.fbx is a fluffy tail for it to put on, as an outfit would be:
on the same hips, with bones of its own. room.fbx is a corner of a room with
some boxes and a lamp, room.blend the same for Blender, and room.hdr the light in it, baked here by Cycles as Unity would: one picture
that every part of the room has a piece of."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mascot  # noqa: E402
from mascot import DEPTH, U, at  # noqa: E402

STAND = 46.4 * U + .02   # how high the middle of its box is
LINE = 12 * U            # where its lid meets the box, from there
SIZE = .5                # of the drawing's model, for an avatar about as tall as a child
LIGHT = 512              # one side of room.hdr, in pixels


def up(v) -> Vector:
    """A place on the drawing, from the ground."""
    return Vector(v) + Vector((0, 0, STAND))


# ----------------------------------------------------------------------------- the avatar

def places() -> dict:
    """{a bone: (the one it's in, where it begins, where it ends)}. Its left is the picture's right."""
    out = {"Hips": (None, up((0, 0, -.9)), up((0, 0, -.55))), "Spine": ("Hips", up((0, 0, -.55)), up((0, 0, -.2))),
           "Chest": ("Spine", up((0, 0, -.2)), up((0, 0, LINE - .08))), "Neck": ("Chest", up((0, 0, LINE - .08)), up((0, 0, LINE))),
           "Head": ("Neck", up((0, 0, LINE)), up((0, 0, 1)))}
    for side, way in (("L", 1), ("R", -1)):
        arm = [up(at(x * way, y)) for x, y in ((20, 4), (27, 5), (35, 9), (43, 17), (46, 20))]
        leg = [up(at(11 * way, y, d)) for y, d in ((26, 0), (35, -.05), (43, 0))]
        for name, above, a, b in (("Shoulder", "Chest", *arm[0:2]), ("Upper Arm", f"Shoulder_{side}", *arm[1:3]), ("Lower Arm", f"Upper Arm_{side}", *arm[2:4]),
                                  ("Hand", f"Lower Arm_{side}", *arm[3:5]), ("Upper Leg", "Hips", *leg[0:2]), ("Lower Leg", f"Upper Leg_{side}", *leg[1:3]),
                                  ("Foot", f"Lower Leg_{side}", leg[2], leg[2] + Vector((0, -.2, -.03)))):
            out[f"{name}_{side}"] = (above, a, b)
    return out


def skeleton(bones: dict):
    """An armature with these."""
    data = bpy.data.armatures.new("Armature")
    rig = bpy.data.objects.new("Armature", data)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for name, (above, head, tail) in bones.items():
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = head, tail
        bone.parent = data.edit_bones.get(above) if above else None
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def moved_by(ob, share) -> None:
    """Which bones move this. share(a point's place) says how much of each, by name; a name alone is all of it."""
    groups = {}
    for v in ob.data.vertices:
        for bone, much in ({share: 1} if isinstance(share, str) else share(v.co)).items():
            if much > 0:
                groups.setdefault(bone, ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([v.index], much, "REPLACE")


def bending(first: str, second: str, joint: Vector, along: Vector, soft: float):
    """How much of a limb's point each of two bones moves, bending softly at the joint."""
    def share(p):
        """For one point."""
        much = min(1, max(0, (p - joint).dot(along) / (2 * soft) + .5))
        return {first: 1 - much, second: much}
    return share


def one(name: str, parts: list):
    """These objects as one mesh."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    parts[0].name = parts[0].data.name = name
    return parts[0]


def lifted(ob):
    """An object whose points are where they are over the ground, and not from the box's middle."""
    ob.data.transform(Matrix.Translation((0, 0, STAND)))
    return ob


def body(gold, rim, limb, bones: dict):
    """The mascot itself, on its bones."""
    parts = []
    for name, low, high, grow, mat, bone in (("Body", -1, LINE - .03, 1, gold, "Chest"), ("Lid", LINE + .03, 1, 1, gold, "Head"), ("Rim", LINE - .05, LINE + .05, .985, rim, "Chest")):
        ob = mascot.thing(name, mascot.slice_of(low, high, grow), mat, None)
        mascot.dress(ob)
        parts.append(lifted(ob))
        moved_by(ob, bone)
    for side in "LR":
        (_, hip, knee), (_, _, ankle), (_, shoulder, elbow), (_, _, wrist) = (bones[f"{b}_{side}"] for b in ("Upper Leg", "Lower Leg", "Upper Arm", "Lower Arm"))
        leg = mascot.thing(f"Leg {side}", mascot.tube([hip, knee, ankle], .075), limb, None)
        moved_by(leg, bending(f"Upper Leg_{side}", f"Lower Leg_{side}", knee, Vector((0, 0, -1)), .06))
        shoe, hand = bmesh.new(), bmesh.new()
        mascot.ball(shoe, ankle + Vector((0, -.1, -.05)), .15, (1, 1.55, .62))
        mascot.ball(hand, wrist + (wrist - elbow).normalized() * .04, .15)
        shoe, hand = mascot.thing(f"Foot {side}", shoe, limb, None), mascot.thing(f"Hand {side}", hand, limb, None)
        moved_by(shoe, f"Foot_{side}")
        moved_by(hand, f"Hand_{side}")
        arm = mascot.thing(f"Arm {side}", mascot.tube([shoulder, elbow, wrist], .07), limb, None)
        moved_by(arm, bending(f"Upper Arm_{side}", f"Lower Arm_{side}", elbow, ((elbow - shoulder).normalized() + (wrist - elbow).normalized()).normalized(), .06))
        parts += [leg, shoe, arm, hand]
    for ob in parts:
        if not ob.data.uv_layers:
            ob.data.uv_layers.new(name="UVMap")
    return one("Body", parts)


def hat(cloth, trim):
    """The party hat: a cone with two bands, and a ball on top, a little to one side."""
    tall, wide = 29 * U, 11 * U
    cone, bands = bmesh.new(), bmesh.new()
    bmesh.ops.create_cone(cone, segments=48, radius1=wide, radius2=.02, depth=tall)
    for low, high in ((.28, .4), (.58, .7)):
        r = lambda t: wide * (1 - t) + .02 * t + .008   # noqa: E731
        bmesh.ops.create_cone(bands, segments=48, radius1=r(low), radius2=r(high), depth=tall * (high - low), matrix=Matrix.Translation((0, 0, tall * ((low + high) / 2 - .5))))
    mascot.ball(bands, (0, 0, tall / 2 + .06), 3.4 * U)
    ob = one("Party hat", [mascot.thing("Party hat", cone, cloth, None), mascot.thing("Bands", bands, trim, None)])
    ob.data.transform(Matrix.Translation(up((.42, 0, 1 + tall / 2 - .1))) @ Matrix.Rotation(math.radians(9), 4, "Y"))
    return ob


def ring(bm, where, radius: float, thick: float) -> None:
    """A round wire, that faces the front."""
    round_, across = 48, 12
    rows = []
    for a in range(round_):
        t = math.tau * a / round_
        way = Vector((math.cos(t), 0, math.sin(t)))
        rows.append([bm.verts.new(where + way * (radius + thick * math.cos(s)) + Vector((0, thick * math.sin(s), 0))) for s in (math.tau * k / across for k in range(across))])
    for a in range(round_):
        for k in range(across):
            bm.faces.new((rows[a][k], rows[a][(k + 1) % across], rows[(a + 1) % round_][(k + 1) % across], rows[(a + 1) % round_][k]))


def glasses(frame):
    """Its reading glasses: two rings, a bridge, and arms back to the sides of its box."""
    bm, front = mascot.tube([up(at(-3, 2, -DEPTH - .07)), up(at(3, 2, -DEPTH - .07))], .028), -DEPTH - .07
    for way in (-1, 1):
        ring(bm, up(at(10 * way, 3, front)), 7.4 * U, .032)
    for way in (-1, 1):
        side = mascot.tube([up(at(17.2 * way, 2, front)), up(at(27 * way, 1, front + .16)), up(at(30.6 * way, 1, front + .5)), up(at(30.6 * way, 1, 0))], .022)
        mesh = bpy.data.meshes.new("side")
        side.to_mesh(mesh)
        side.free()
        bm.from_mesh(mesh)
        bpy.data.meshes.remove(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mascot.thing("Glasses", bm, frame, None)


def bow(cloth):
    """A bow under its mouth: two loops and a knot."""
    bm, middle = bmesh.new(), up(at(0, 23, -DEPTH - .1))
    for way in (-1, 1):
        made = bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=1)["verts"]
        for v in made:
            out = (v.co.x + 1) / 2   # (0 at the knot, 1 at the loop's end)
            v.co = middle + Vector((way * out * .42, v.co.y * .09 * (.6 + out * .6), v.co.z * (.07 + .2 * out)))
    mascot.ball(bm, middle, .1, (1, .9, 1.1))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return mascot.thing("Bow", bm, cloth, None)


def avatar(out: Path) -> None:
    """avatar.fbx."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="io_scene_fbx")
    gold, rim, limb = mascot.material("Gold", (.87, .46, .03)), mascot.material("Rim", (.015, .011, .009)), mascot.material("Limb", (.9, .85, .77))
    berry, mint, wire = mascot.material("Berry", (.6, .05, .2)), mascot.material("Mint", (.07, .7, .55)), mascot.material("Wire", (.03, .03, .04))
    bones = places()
    worn = {hat(berry, mint): "Head", glasses(wire): "Chest", bow(berry): "Chest"}
    meshes = [body(gold, rim, limb, bones), *worn]
    for ob, bone in worn.items():
        moved_by(ob, bone)
    rig = skeleton(bones)
    for ob in meshes:
        ob.data.transform(Matrix.Scale(SIZE, 4))
        ob.parent = rig
        ob.modifiers.new("Armature", "ARMATURE").object = rig
    rig.data.transform(Matrix.Scale(SIZE, 4))
    bpy.ops.export_scene.fbx(filepath=str(out / "avatar.fbx"), path_mode="STRIP", add_leaf_bones=False, apply_scale_options="FBX_SCALE_ALL", object_types={"MESH", "ARMATURE"})


def tail(out: Path) -> None:
    """tail.fbx: a tail on a chain of bones, from the avatar's own hips."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.preferences.addon_enable(module="io_scene_fbx")
    fur, tip = mascot.material("Berry", (.6, .05, .2)), mascot.material("Limb", (.9, .85, .77))
    hips = places()["Hips"]
    along = [up((x, y, z)) for x, y, z in ((.3, .5, -.62), (.62, .78, -.68), (1.02, .92, -.56), (1.34, .9, -.2), (1.46, .8, .24), (1.36, .7, .62))]   # (to one side, where the front shows it)
    wide = (.07, .15, .22, .25, .2, .03)
    bones = {"Hips": hips, **{f"Tail {n}": ("Hips" if n == 1 else f"Tail {n - 1}", along[n - 1], along[n]) for n in range(1, len(along))}}
    rig, bm, rows, steps, across = skeleton(bones), bmesh.new(), [], 40, 24

    def at_(t: float, values):
        """What these come to this far along, smoothly."""
        k = min(int(t), len(values) - 2)
        before, a, b, after = (values[min(max(k + n, 0), len(values) - 1)] for n in (-1, 0, 1, 2))
        f = t - k
        return (a * 2 + (b - before) * f + (before * 2 - a * 5 + b * 4 - after) * f ** 2 + (a * 3 - before - b * 3 + after) * f ** 3) * .5
    for n in range(steps + 1):
        t = (len(along) - 1) * n / steps
        where, way = at_(t, along), (at_(min(t + .05, len(along) - 1), along) - at_(max(t - .05, 0), along)).normalized()
        turn = way.to_track_quat("Z", "Y")
        rows.append([bm.verts.new(where + turn @ Vector((math.cos(s), math.sin(s), 0)) * max(at_(t, wide), .01)) for s in (math.tau * k / across for k in range(across))])
    for a, b in zip(rows, rows[1:]):
        for k in range(across):
            bm.faces.new((a[k], a[(k + 1) % across], b[(k + 1) % across], b[k]))
    for end in (rows[0], rows[-1]):
        bm.faces.new(end)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    ob = mascot.thing("Fluffy tail", bm, fur, None)
    ob.data.materials.append(tip)
    for face in ob.data.polygons:
        face.material_index = int(face.index >= across * steps * .74)
    ob.data.uv_layers.new(name="UVMap")

    def share(p):
        """How much of a point each of the tail's bones moves: the nearest two, by how near."""
        far = sorted((max((p - (along[n - 1] + along[n]) / 2).length, .01), f"Tail {n}") for n in range(1, len(along)))[:2]
        whole = sum(1 / d ** 3 for d, _ in far)
        return {name: 1 / d ** 3 / whole for d, name in far}
    moved_by(ob, share)
    ob.data.transform(Matrix.Scale(SIZE, 4))
    ob.parent = rig
    ob.modifiers.new("Armature", "ARMATURE").object = rig
    rig.data.transform(Matrix.Scale(SIZE, 4))
    bpy.ops.export_scene.fbx(filepath=str(out / "tail.fbx"), path_mode="STRIP", add_leaf_bones=False, apply_scale_options="FBX_SCALE_ALL", object_types={"MESH", "ARMATURE"})


# ----------------------------------------------------------------------------- the room

def slab(name: str, where, size, mat, round_: float = 0):
    """A box of this size."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, verts=bm.verts, vec=size)
    if round_:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=round_, segments=4, profile=.5, affect="EDGES")
    ob = mascot.thing(name, bm, mat, None)
    ob.location = where
    if not round_:
        for f in ob.data.polygons:
            f.use_smooth = False
    return ob


def room(out: Path) -> None:
    """room.fbx, room.blend and room.hdr."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ("io_scene_fbx", "cycles"):
        bpy.ops.preferences.addon_enable(module=name)
    wood, wall, box, lid, shade = (mascot.material(n, c) for n, c in (("Wood", (.42, .23, .12)), ("Plaster", (.62, .55, .5)), ("Crate", (.72, .38, .06)), ("Teal", (.05, .4, .36)), ("Shade", (1, .82, .5))))
    flat = bmesh.new()
    bmesh.ops.create_grid(flat, x_segments=1, y_segments=1, size=.5)
    bmesh.ops.scale(flat, verts=flat.verts, vec=(2.4, 1.7, 1))
    rug = mascot.thing("Rug", flat, lid, None)
    rug.location = (.1, -.2, .008)
    things = [slab("Floor", (0, 0, -.05), (4.4, 3.6, .1), wood), slab("Back wall", (0, 1.8, 1.3), (4.4, .1, 2.8), wall), slab("Side wall", (-2.2, 0, 1.3), (.1, 3.6, 2.8), wall),
              rug, slab("Shelf", (.75, 1.6, 1.55), (1.7, .36, .06), wood),
              slab("Big crate", (-1.45, 1.05, .4), (.8, .8, .8), box, .06), slab("Small crate", (-1.5, 1.1, 1.05), (.5, .5, .5), lid, .05), slab("Crate", (1.5, 1.1, .3), (.6, .6, .6), box, .05),
              slab("Books", (.3, 1.6, 1.71), (.34, .22, .26), lid, .02), slab("Tin", (1.1, 1.6, 1.68), (.2, .2, .2), box, .03)]
    lamp = bmesh.new()
    mascot.ball(lamp, (0, 0, 0), .16)
    lamp = mascot.thing("Lamp", lamp, shade, None)
    lamp.location = (-1.5, .95, 1.5)
    for ob in things + [lamp]:   # each has its own piece of one picture of light
        ob.data.uv_layers.new(name="UVMap")
        ob.data.uv_layers.new(name="Lightmap")
        ob.data.uv_layers.active_index = 1
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = things[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(island_margin=.012, area_weight=.35)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=.012)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.export_scene.fbx(filepath=str(out / "room.fbx"), path_mode="STRIP", object_types={"MESH"})
    kept = {name: bpy.data.collections.new(name) for name in ("Walls and floor", "Crates", "Shelf")}   # (for Blender, in collections)
    for ob in things + [lamp]:
        what = ob.name.split(".")[0].split()[-1].lower()
        kept["Crates" if what == "crate" else "Walls and floor" if what in ("floor", "wall", "rug") else "Shelf"].objects.link(ob)
        bpy.context.collection.objects.unlink(ob)
    for one_ in kept.values():
        bpy.context.scene.collection.children.link(one_)
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "room.blend"), check_existing=False, copy=True, compress=True)
    glow = bpy.data.lights.new("Glow", "POINT")
    glow.energy, glow.color, glow.shadow_soft_size = 55, (1, .72, .42), .16
    sky = bpy.data.lights.new("Window", "AREA")
    sky.energy, sky.color, sky.shape, sky.size, sky.size_y = 60, (.5, .68, 1), "RECTANGLE", 1.2, 1.6
    for light, where, turn in ((glow, (-1.5, .95, 1.5), (0, 0, 0)), (sky, (2.6, -1.2, 2.2), (math.radians(60), 0, math.radians(58)))):
        ob = bpy.data.objects.new(light.name, light)
        ob.location, ob.rotation_euler = where, turn
        bpy.context.collection.objects.link(ob)
    lamp.visible_shadow = lamp.visible_diffuse = False
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 192
    scene.cycles.use_denoising = False
    picture = bpy.data.images.new("Light", LIGHT, LIGHT, float_buffer=True)
    for mat in bpy.data.materials:
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = picture
        mat.node_tree.nodes.active = node
    bpy.ops.object.select_all(action="DESELECT")
    for ob in things + [lamp]:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = things[0]
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=6)
    picture.filepath_raw, picture.file_format = str(out / "room.hdr"), "HDR"
    picture.save()


if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--") + 1])
    avatar(folder)
    tail(folder)
    room(folder)
