"""Run in Blender: a plain person to stand in for an avatar in the docs' pictures of Hoard for Blender, in Hoard's own clothes.

    blender -b --python promo/blender/standin.py -- OUT_FOLDER [--picture]

standin.fbx is a mannequin of Hoard's own, made here from nothing but Blender's shapes, so it's Hoard's to share as the rest of
Hoard is: grey, with round joints, a Unity humanoid's bones (eyes and every finger too), in a hoodie of Hoard's gold with the
mascot's face on its chest, dark trousers, and a little box on its back, as the mascot is one. Its arms hang a little (an A pose),
so that pose controls show clearly on it. --picture also has Cycles make standin.png, a look at it from the front and a little to
one side."""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mascot  # noqa: E402
from avatar import bending, moved_by, one, skeleton  # noqa: E402

TALL = 1.6                       # metres, to the top of its head
GOLD, INK, CREAM = (.87, .46, .03), (.016, .012, .01), (.9, .85, .77)   # Hoard's gold, dark and cream, as the mascot has them
SKIN, JOINT, CLOTH = (.4, .42, .46), (.16, .17, .2), (.05, .055, .07)   # the mannequin's grey, its joints', and its trousers'
FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")


def v(x, y, z) -> Vector:
    """A place, from its feet: x to its left, y to its back (it faces -Y), z up."""
    return Vector((x, y, z))


# ----------------------------------------------------------------------------- its bones

def places() -> dict:
    """{a bone: (the one it's in, where it begins, where it ends)}, as Unity names a humanoid's (with _L and _R)."""
    out = {"Hips": (None, v(0, 0, .9), v(0, 0, 1.0)), "Spine": ("Hips", v(0, 0, 1.0), v(0, .005, 1.13)),
           "Chest": ("Spine", v(0, .005, 1.13), v(0, .01, 1.26)), "Upper Chest": ("Chest", v(0, .01, 1.26), v(0, .01, 1.37)),
           "Neck": ("Upper Chest", v(0, .01, 1.37), v(0, 0, 1.42)), "Head": ("Neck", v(0, 0, 1.42), v(0, 0, 1.62))}
    for side, way in (("L", 1), ("R", -1)):
        x = lambda at: at * way   # noqa: E731
        shoulder, elbow, wrist, knuckles = v(x(.18), .01, 1.35), v(x(.36), .02, 1.13), v(x(.52), 0, .93), v(x(.585), -.005, .85)
        out[f"Shoulder_{side}"] = ("Upper Chest", v(x(.03), .01, 1.35), shoulder)
        out[f"Upper Arm_{side}"] = (f"Shoulder_{side}", shoulder, elbow)
        out[f"Lower Arm_{side}"] = (f"Upper Arm_{side}", elbow, wrist)
        out[f"Hand_{side}"] = (f"Lower Arm_{side}", wrist, knuckles)
        along, across = (knuckles - wrist).normalized(), Vector((0, -1, 0))
        for n, finger in enumerate(FINGERS):
            if finger == "Thumb":
                at, points, long = wrist + along * .02 + across * .025, (along + across * .9).normalized(), (.035, .03, .025)
            else:
                at, points, long = knuckles + across * (.027 - n * .018), along, (.04 - abs(n - 2) * .004, .027, .022)
            above = f"Hand_{side}"
            for k, length in enumerate(long):
                name = f"{finger} {('Proximal', 'Intermediate', 'Distal')[k]}_{side}"
                out[name] = (above, at, at + points * length)
                above, at = name, at + points * length
        hip, knee, ankle = v(x(.09), 0, .88), v(x(.1), -.01, .48), v(x(.1), .01, .08)
        out[f"Upper Leg_{side}"] = ("Hips", hip, knee)
        out[f"Lower Leg_{side}"] = (f"Upper Leg_{side}", knee, ankle)
        out[f"Foot_{side}"] = (f"Lower Leg_{side}", ankle, v(x(.1), -.1, .025))
        out[f"Toes_{side}"] = (f"Foot_{side}", v(x(.1), -.1, .025), v(x(.1), -.17, .025))
        out[f"Eye_{side}"] = ("Head", v(x(.035), -.085, 1.525), v(x(.035), -.085, 1.545))
    return out


# ----------------------------------------------------------------------------- its shapes

def taper(points: list, radii: list, bm=None):
    """A limb along these points, thinner or thicker at each, its joints round."""
    bm = bm or bmesh.new()
    for (a, ra), (b, rb) in zip(zip(points, radii), zip(points[1:], radii[1:])):
        way = b - a
        turn = way.to_track_quat("Z", "Y").to_matrix().to_4x4()
        turn.translation = (a + b) / 2
        bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=ra, radius2=rb, depth=way.length, matrix=turn)
    return bm


def lump(where, size, bm=None):
    """A rounded lump: a ball stretched to size (its half-widths)."""
    bm = bm or bmesh.new()
    mascot.ball(bm, Vector(where), 1, size)
    return bm


def joints(bones: dict, mat) -> list:
    """The darker balls at its shoulders, elbows, wrists, hips, knees and ankles, as a mannequin's."""
    out = []
    for side in "LR":
        for bone, r in (("Upper Arm", .05), ("Lower Arm", .04), ("Hand", .032), ("Upper Leg", .07), ("Lower Leg", .055), ("Foot", .045)):
            ob = mascot.thing(f"Joint {bone} {side}", lump(bones[f"{bone}_{side}"][1], (r, r, r)), mat, None)
            moved_by(ob, bones[f"{bone}_{side}"][0] if bone in ("Lower Arm", "Lower Leg", "Foot", "Hand") else f"{bone}_{side}")
            out.append(ob)
    neck = mascot.thing("Joint neck", lump(bones["Neck"][1] + v(0, 0, .02), (.045, .045, .045)), mat, None)
    moved_by(neck, "Neck")
    return [*out, neck]


def body(bones: dict, skin, joint) -> list:
    """Its head, hands, forearms and the rest that the clothes don't cover."""
    parts = []
    head = lump(v(0, -.005, 1.525), (.1, .112, .118))
    lump(v(0, -.002, 1.47), (.078, .09, .062), head)   # (its jaw)
    parts.append(mascot.thing("Head", head, skin, None))
    moved_by(parts[-1], "Head")
    for side in "LR":   # (its eyes, that turn with their bones: dark ovals on its face)
        _, at, _ = bones[f"Eye_{side}"]
        parts.append(mascot.thing(f"Eye {side}", lump(at + v(0, -.03, 0), (.016, .008, .022)), joint, None))
        moved_by(parts[-1], f"Eye_{side}")
    for side in "LR":
        (_, elbow, wrist), (_, _, knuckles) = bones[f"Lower Arm_{side}"], bones[f"Hand_{side}"]
        arm = mascot.thing(f"Forearm {side}", taper([elbow, wrist], [.04, .03]), skin, None)
        moved_by(arm, f"Lower Arm_{side}")
        palm = lump((wrist + knuckles) / 2, (.02, .042, .05))
        palm_ob = mascot.thing(f"Palm {side}", palm, skin, None)
        turn = (knuckles - wrist).to_track_quat("Z", "Y").to_matrix().to_4x4()
        palm_ob.data.transform(Matrix.Translation((wrist + knuckles) / 2) @ turn @ Matrix.Translation(-(wrist + knuckles) / 2))
        moved_by(palm_ob, f"Hand_{side}")
        parts += [arm, palm_ob]
        for finger in FINGERS:
            names = [f"{finger} {k}_{side}" for k in ("Proximal", "Intermediate", "Distal")]
            for k, name in enumerate(names):
                _, a, b = bones[name]
                r = (.011 if finger == "Thumb" else .009) * (1 - k * .12)
                ob = mascot.thing(name, taper([a, b], [r, r * .9]), skin, None)
                mascot.ball(bm := bmesh.new(), b, r * .9)
                ob = one(name, [ob, mascot.thing(name + " tip", bm, skin, None)])
                moved_by(ob, name)
                parts.append(ob)
        (_, ankle, toes), (_, _, tip) = bones[f"Foot_{side}"], bones[f"Toes_{side}"]
        shoe = lump((ankle + toes) / 2 + v(0, 0, -.03), (.045, .085, .04))
        parts.append(mascot.thing(f"Shoe {side}", shoe, joint, None))
        moved_by(parts[-1], f"Foot_{side}")
        parts.append(mascot.thing(f"Toes {side}", lump((toes + tip) / 2 + v(0, 0, -.005), (.042, .045, .028)), joint, None))
        moved_by(parts[-1], f"Toes_{side}")
    return parts + joints(bones, joint)


def trunk_share(p) -> dict:
    """How much of a point of its middle each bone of its back moves, softly from one to the next."""
    steps = (("Hips", .9), ("Spine", 1.02), ("Chest", 1.15), ("Upper Chest", 1.28))
    for (low, a), (high, b) in zip(steps, steps[1:]):
        if p.z < b:
            much = min(1, max(0, (p.z - a) / (b - a)))
            return {low: 1 - much, high: much}
    return {"Upper Chest": 1}


def hoodie(bones: dict, gold, ink, cream) -> list:
    """A hoodie in Hoard's gold: its body, its sleeves, its hood down behind the neck, a pocket, its strings, and the mascot's face on
    its chest."""
    torso = lump(v(0, .005, 1.22), (.175, .115, .17))
    lump(v(0, 0, 1.07), (.16, .108, .13), torso)   # (its belly)
    for way in (-1, 1):   # (round its shoulders, so the sleeves go on from there)
        lump(v(way * .13, .008, 1.33), (.075, .085, .055), torso)
    parts = [mascot.thing("Hoodie", torso, gold, None)]
    moved_by(parts[0], trunk_share)
    hood = lump(v(0, .085, 1.375), (.12, .06, .065))
    lump(v(0, .06, 1.35), (.1, .07, .045), hood)
    parts.append(mascot.thing("Hood", hood, gold, None))
    moved_by(parts[-1], "Upper Chest")
    pocket = bmesh.new()
    bmesh.ops.create_cube(pocket, size=1, matrix=Matrix.LocRotScale(v(0, -.118, 1.05), None, (.17, .02, .08)))
    bmesh.ops.bevel(pocket, geom=pocket.edges[:], offset=.008, segments=3, affect="EDGES")
    parts.append(mascot.thing("Pocket", pocket, gold, None))
    moved_by(parts[-1], "Spine")
    face = bmesh.new()   # (the mascot's face: two eyes and a smile, in its dark)
    for way in (-1, 1):
        lump(v(way * .045, -.123, 1.27), (.016, .008, .02), face)
    smile = [v(.035 * math.sin(t), -.122 - .004 * math.cos(t), 1.225 - .016 * math.cos(t)) for t in (math.radians(a) for a in range(-80, 81, 20))]
    taper(smile, [.006] * len(smile), face)
    parts.append(mascot.thing("Face", face, ink, None))
    moved_by(parts[-1], "Chest")
    for way in (-1, 1):
        string = taper([v(way * .03, -.125, 1.34), v(way * .035, -.128, 1.2)], [.004, .004])
        mascot.ball(string, v(way * .035, -.128, 1.195), .008)
        parts.append(mascot.thing("String", string, cream, None))
        moved_by(parts[-1], "Upper Chest")
    for side in "LR":
        (_, shoulder, elbow), (_, _, wrist) = bones[f"Upper Arm_{side}"], bones[f"Lower Arm_{side}"]
        cuff = elbow + (wrist - elbow) * .85
        sleeve = taper([shoulder, elbow, cuff], [.054, .046, .04])
        mascot.ball(sleeve, shoulder, .054)
        mascot.ball(sleeve, elbow, .046)
        parts.append(mascot.thing(f"Sleeve {side}", sleeve, gold, None))
        moved_by(parts[-1], bending(f"Upper Arm_{side}", f"Lower Arm_{side}", elbow, ((elbow - shoulder).normalized() + (wrist - elbow).normalized()).normalized(), .05))
    return parts


def trousers(bones: dict, cloth) -> list:
    """Dark trousers, down to its ankles."""
    hips = lump(v(0, .01, .9), (.165, .115, .1))
    parts = [mascot.thing("Trousers", hips, cloth, None)]
    moved_by(parts[0], "Hips")
    for side in "LR":
        (_, hip, knee), (_, _, ankle) = bones[f"Upper Leg_{side}"], bones[f"Lower Leg_{side}"]
        leg = taper([hip, knee, ankle + v(0, 0, .03)], [.08, .058, .045])
        mascot.ball(leg, knee, .058)
        parts.append(mascot.thing(f"Leg {side}", leg, cloth, None))
        moved_by(parts[-1], bending(f"Upper Leg_{side}", f"Lower Leg_{side}", knee, Vector((0, 0, -1)), .06))
    return parts


def box(gold, ink) -> list:
    """The little box on its back: the mascot's own shape, lid and all, with two straps."""
    bm = mascot.box()
    bmesh.ops.scale(bm, verts=bm.verts, vec=(.11, .09, .12))
    bmesh.ops.translate(bm, verts=bm.verts, vec=v(0, .205, 1.2))
    rim = bmesh.new()
    bmesh.ops.create_cube(rim, size=1, matrix=Matrix.LocRotScale(v(0, .205, 1.255), None, (.225, .185, .012)))
    straps = bmesh.new()
    for way in (-1, 1):
        taper([v(way * .07, .16, 1.3), v(way * .085, .04, 1.385), v(way * .09, -.06, 1.37), v(way * .1, -.115, 1.27)], [.011] * 4, straps)
    parts = [mascot.thing("Box", bm, gold, None), mascot.thing("Box rim", rim, ink, None), mascot.thing("Straps", straps, ink, None)]
    for ob in parts:
        moved_by(ob, "Upper Chest")
    return parts


# ----------------------------------------------------------------------------- all of it

def standin(out: Path, picture: bool = False) -> None:
    """standin.fbx, and standin.png when asked."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in ("io_scene_fbx", "cycles"):
        bpy.ops.preferences.addon_enable(module=name)
    skin, joint, cloth = mascot.material("Skin", SKIN), mascot.material("Joints", JOINT), mascot.material("Trousers", CLOTH)
    gold, ink, cream = mascot.material("Hoodie", GOLD), mascot.material("Dark", INK), mascot.material("Cream", CREAM)
    bones = places()
    parts = [*body(bones, skin, joint), *hoodie(bones, gold, ink, cream), *trousers(bones, cloth), *box(gold, ink)]
    for ob in parts:
        if not ob.data.uv_layers:
            ob.data.uv_layers.new(name="UVMap")
    whole = one("Body", parts)
    rig = skeleton(bones)
    rig.name = rig.data.name = "Hoard stand-in"
    whole.parent = rig
    whole.modifiers.new("Armature", "ARMATURE").object = rig
    out.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.fbx(filepath=str(out / "standin.fbx"), path_mode="STRIP", add_leaf_bones=False, apply_scale_options="FBX_SCALE_ALL",
                             object_types={"MESH", "ARMATURE"})
    if picture:
        photograph(out / "standin.png")
        photograph(out / "standin-back.png", True)


def photograph(to: Path, behind: bool = False) -> None:
    """A look at it, by Cycles: from in front and a little to its left (or behind it), on a floor, in soft light."""
    scene = bpy.context.scene
    for ob in [o for o in scene.objects if o.type in ("CAMERA", "LIGHT") or o.name == "Floor"]:
        bpy.data.objects.remove(ob)
    floor = bmesh.new()
    bmesh.ops.create_grid(floor, x_segments=1, y_segments=1, size=4)
    mascot.thing("Floor", floor, mascot.material("Floor", (.3, .3, .32)), None)
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    camera.location = (-1.5, 3.3, 1.15) if behind else (1.5, -3.3, 1.15)
    camera.rotation_euler = ((v(0, 0, .82) - camera.location).to_track_quat("-Z", "Y")).to_euler()
    camera.data.lens = 60
    scene.camera = camera
    for name, where, power in (("Key", (2, -2.5, 3), 180), ("Fill", (-2.5, -1.5, 2), 60), ("Back", (0, 2.5, 3), 150)):
        light = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
        light.data.energy, light.data.size = power, 2
        light.location = where
        light.rotation_euler = ((v(0, 0, 1) - Vector(where)).to_track_quat("-Z", "Y")).to_euler()
        scene.collection.objects.link(light)
    scene.world = bpy.data.worlds.new("World")
    scene.world.color = (.05, .05, .055)
    scene.render.engine, scene.cycles.samples, scene.cycles.device = "CYCLES", 64, "CPU"
    scene.render.resolution_x, scene.render.resolution_y, scene.render.filepath = 800, 1000, str(to)
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    standin(Path(args[0]), "--picture" in args)
