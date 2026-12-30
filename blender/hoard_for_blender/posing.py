"""Controls to pose an avatar by its hands and feet: move one, and its arm or leg follows (IK), or turn each of its own bones (FK).

Everything the avatar has stays as it is: its bones, their names, and what its meshes are on. For each arm and leg, two bones that don't show go
exactly from joint to joint and are bent by Blender's IK; the avatar's own only turn as those do, whichever way they point themselves. How far
they do is IK on the hand's or the foot's control, so it can be keyframed. Turning a limb from one to the other keeps the pose it's in.
The bones added are marked as Hoard's, so they aren't sent to Unity (sending.py), and Remove takes all of it away.
"""
from __future__ import annotations

import json
from functools import lru_cache
from math import atan2, cos, pi, radians, sin

import bpy
from mathutils import Matrix, Vector

from .assembling import free_name, gather, grow, undone
from .constraining import HELPER
from .contents import LONGEST_NAME
from .shared import dressing

KEPT = "hoard_controls"          # on an armature: {a limb: the names of its bones and controls}, as text
HUMANS = "hoard_humans"          # on an avatar's armature: {a human bone: its own bone for it}, as text, as Unity has them
SHAPE = "hoard_shape"            # on what a control is drawn as: which it is
IK = "IK"                        # on a hand's or a foot's control: 0 to 1, how far the limb follows it
MARK = "Hoard IK"                # what each constraint is called
CONTROLS, WORKINGS = "Pose Controls", "Pose Controls (workings)"   # their bone collections
LEFT, RIGHT = (1.0, 0.45, 0.25), (0.25, 0.75, 1.0)   # (seen on a dark view and on a light one)
# Each limb: Unity's names for its bones, what its controls are called (never what an avatar's own bone would be), and its colour
LIMBS = {"Left arm": (("LeftUpperArm", "LeftLowerArm", "LeftHand"), "Hand IK.L", "Elbow aim.L", LEFT),
         "Right arm": (("RightUpperArm", "RightLowerArm", "RightHand"), "Hand IK.R", "Elbow aim.R", RIGHT),
         "Left leg": (("LeftUpperLeg", "LeftLowerLeg", "LeftFoot"), "Foot IK.L", "Knee aim.L", LEFT),
         "Right leg": (("RightUpperLeg", "RightLowerLeg", "RightFoot"), "Foot IK.R", "Knee aim.R", RIGHT)}
BENT = radians(8)                # a limb begins at least this bent as it's worked out, so that a straight one knows which way to bend
PLAIN = radians(1.5)             # bent by more than this, it's plain which way
FOLDED = radians(170)            # and no further than this


# ----------------------------------------------------------------------------- whose arms and legs they are

def rig_of(ob):
    """The armature of the avatar this is, or is part of; None when there's none, or it's another file's."""
    while ob is not None:
        found = ob if ob.type == "ARMATURE" else ob.find_armature()
        if found is not None:
            return found if found.library is None and found.override_library is None and found.data.library is None else None
        ob = ob.parent
    return None


def remember(rig, human: dict, nodes: dict) -> None:
    """Keep which of an avatar's bones is which, as its settings in Unity have it. human: {a human bone: its node}, nodes: {a bone: its node}."""
    bones = {node: bone for bone, node in nodes.items()}
    found = {name: bones[node] for name, node in human.items() if node in bones}
    if found:
        rig[HUMANS] = json.dumps(found)


def limbs_of(rig) -> dict[str, tuple[str, str, str]]:
    """{a limb: its upper bone, its lower one, and its hand or foot}, for each this armature has."""
    return _limbs(tuple((b.name, b.parent.name if b.parent else "") for b in rig.data.bones if HELPER not in b), str(rig.get(HUMANS) or "{}"))


@lru_cache(maxsize=32)
def _limbs(bones: tuple, kept: str) -> dict:
    """limbs_of's, from (each bone's name, what it's in): as Unity has them, or else by their names."""
    above, said = dict(bones), _read(kept)
    by_name: dict[str, list] = {}
    for name in above:
        by_name.setdefault(dressing.human_name(name), []).append(name)
    known = lambda human: ([said[human]] if said.get(human) in above else []) + by_name.get(human, [])   # noqa: E731

    def within(bone: str, top: str) -> bool:
        """Is a bone somewhere in another?"""
        bone = above.get(bone, "")
        while bone and bone != top:
            bone = above.get(bone, "")
        return bool(bone)
    out = {}
    for limb, ((upper, lower, end), *_) in LIMBS.items():
        # (many call a thigh Left leg, and what's below it Left knee)
        found = next(((a, b, c) for a in [*known(upper), *known(lower)] for b in known(lower) if within(b, a) for c in known(end) if within(c, b)), None)
        if found:
            out[limb] = found
    return out


def _read(text: str) -> dict:
    """What was kept, or nothing when it can't be read."""
    try:
        found = json.loads(text)
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


def kept(rig) -> dict[str, dict]:
    """{a limb: its controls and the rest}, for those whose bones are all still there."""
    bones = rig.data.bones
    return {limb: k for limb, k in _read(str(rig.get(KEPT) or "{}")).items()
            if limb in LIMBS and isinstance(k, dict) and all(k.get(n) in bones for n in ("hold", "aim", "up", "low", "as_up", "as_low"))
            and isinstance(k.get("bones"), list) and len(k["bones"]) == 3 and all(b in bones for b in k["bones"])}


# ----------------------------------------------------------------------------- where everything goes

def _forward(rig, limbs: dict) -> Vector:
    """Which way the avatar faces, in its armature: from where its arms and legs begin."""
    at = lambda limb: rig.pose.bones[limbs[limb][0]].matrix.translation   # noqa: E731
    back = undone(rig.matrix_world).to_3x3()
    pairs = [at(f"Left {part}") - at(f"Right {part}") for part in ("arm", "leg") if f"Left {part}" in limbs and f"Right {part}" in limbs]
    left = pairs[0].normalized() if pairs else back @ Vector((1, 0, 0))
    middle = lambda part: [at(limb) for limb in limbs if limb.endswith(part)]   # noqa: E731
    arms, legs = middle("arm"), middle("leg")
    up = sum(arms, Vector()) / len(arms) - sum(legs, Vector()) / len(legs) if arms and legs else back @ Vector((0, 0, 1))
    way = left.cross(up)
    return way.normalized() if way.length > 1e-9 else (back @ Vector((0, -1, 0))).normalized()


def _frame(at: Vector, along: Vector, out: Vector) -> Matrix:
    """Something at a joint that points along a bone, its X towards where the limb's elbow or knee points."""
    y = along.normalized()
    x = (out - y * out.dot(y)).normalized()
    return Matrix.Translation(at) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()


def _outward(joints: list[Vector], usual: Vector) -> Vector:
    """Which way a limb's elbow or knee points: as it's bent now, or as they usually do when it's straight, or bent a little the wrong way."""
    first, second = joints[1] - joints[0], joints[2] - joints[1]
    far = joints[2] - joints[0]
    out = first - far * (first.dot(far) / max(far.length_squared, 1e-18))
    bend = first.angle(second, 0.0)
    if bend > PLAIN and (out.dot(usual) > 0 or bend > 2 * BENT):
        return out.normalized()
    out = usual - far * (usual.dot(far) / max(far.length_squared, 1e-18))
    return out.normalized() if out.length > 1e-6 else first.orthogonal().normalized()


def _rigid(m: Matrix) -> Matrix:
    """The same place and way round, at its own size."""
    at, turn, _ = m.decompose()
    return Matrix.LocRotScale(at, turn, None)


# ----------------------------------------------------------------------------- adding and removing them

def add(context, rig) -> int:
    """Give an avatar's arms and legs their controls, following them, posed as they are. How many it did."""
    limbs = {limb: bones for limb, bones in limbs_of(rig).items() if limb not in kept(rig)}
    if not limbs:
        return 0
    if rig.data.users > 1:   # (another avatar has the same: its own are left alone)
        rig.data = rig.data.copy()
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    forward, taken, new, sets, made = _forward(rig, limbs), {b.name for b in rig.data.bones}, [], {CONTROLS: [], WORKINGS: []}, {}

    def fresh(name: str) -> str:
        """A name that's free in this armature, and is now taken."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        return name
    for limb, bones in limbs.items():
        (_, hold, aim, _), three = LIMBS[limb], [rig.pose.bones[b] for b in bones]
        joints = [b.matrix.translation.copy() for b in three]
        long = [(b - a).length for a, b in zip(joints, joints[1:])]
        if min(long) < 1e-3 * max(long) or max(long) < 1e-9:   # (nothing to bend)
            continue
        out = _outward(joints, -forward if limb.endswith("arm") else forward)
        above = three[0].parent
        rests = above.bone.matrix_local @ undone(above.matrix) if above else Matrix()   # from where things are to where they'd rest
        s, e, w = (rests @ j for j in joints)
        way = (rests.to_3x3() @ out).normalized()
        upper, lower = _frame(s, e - s, way), _frame(e, w - e, way)
        u, hinge = (e - s).normalized(), upper.to_3x3().col[2]
        bend = atan2(u.cross((w - e).normalized()).dot(hinge), u.dot((w - e).normalized()))
        more = max(BENT - bend, 0.0)
        begins = Matrix.Translation(e) @ Matrix.Rotation(more, 4, hinge) @ Matrix.Translation(-e) @ lower
        k = {"bones": list(bones), "hold": fresh(hold), "aim": fresh(aim), **{part: fresh(f"{hold} ({part})") for part in ("up", "low", "as_up", "as_low")},
             "far": sum(long) * 0.6, "bend": bend + more}
        place = Matrix.LocRotScale(joints[2], three[2].matrix.to_quaternion(), None)
        new += [(k["hold"], None, place, long[1] * 0.25, False), (k["aim"], None, Matrix.Translation(joints[1] + out * k["far"]), sum(long) * 0.08, False),
                (k["up"], above.name if above else None, upper, (e - s).length, False), (k["low"], k["up"], begins, (w - e).length, False),
                (k["as_up"], k["up"], _rigid(rests @ three[0].matrix), (e - s).length * 0.3, False),
                (k["as_low"], k["low"], begins @ undone(lower) @ _rigid(rests @ three[1].matrix), (w - e).length * 0.3, False)]
        sets[CONTROLS] += [k["hold"], k["aim"]]
        sets[WORKINGS] += [k[part] for part in ("up", "low", "as_up", "as_low")]
        made[limb] = k, (joints[2] - joints[1]) if limb.endswith("arm") else joints[0] - joints[2], long
    if not made:
        return 0
    grow(context, rig, new)
    gather(rig, sets)
    rig.data.collections[WORKINGS].is_visible = False
    for name, *_ in new:
        rig.data.bones[name][HELPER] = True
    for limb, (k, along, long) in made.items():
        _set(rig, limb, k, along, long)
    rig[KEPT] = json.dumps({**_read(str(rig.get(KEPT) or "{}")), **{limb: k for limb, (k, *_) in made.items()}})
    rig.update_tag()
    context.view_layer.update()
    return len(made)


def _set(rig, limb: str, k: dict, along: Vector, long: list) -> None:
    """One limb's constraints, and how its controls look."""
    pose = rig.pose.bones
    hold, aim, low = pose[k["hold"]], pose[k["aim"]], pose[k["low"]]
    hold[IK] = 1.0
    hold.id_properties_ui(IK).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0)
    low.lock_ik_x = low.lock_ik_y = low.use_ik_limit_z = True   # (an elbow and a knee bend one way)
    low.ik_min_z, low.ik_max_z = -k["bend"], max(FOLDED - k["bend"], 0.0)
    solve = low.constraints.new("IK")
    solve.name, solve.target, solve.subtarget, solve.pole_target, solve.pole_subtarget = MARK, rig, k["hold"], rig, k["aim"]
    solve.pole_angle, solve.chain_count, solve.use_stretch = 0.0, 2, False
    for bone, as_it in zip(k["bones"], (k["as_up"], k["as_low"], k["hold"])):
        turns = pose[bone].constraints.new("COPY_ROTATION")
        turns.name, turns.target, turns.subtarget, turns.owner_space, turns.target_space = MARK, rig, as_it, "POSE", "POSE"
        drive = turns.driver_add("influence").driver
        drive.type = "AVERAGE"
        var = drive.variables.new()
        var.targets[0].id, var.targets[0].data_path = rig, f'{hold.path_from_id()}["{IK}"]'
    aim.lock_rotation = aim.lock_scale = hold.lock_scale = (True, True, True)
    aim.lock_rotation_w = True
    flat = Vector((0, 0, 1)).rotation_difference(hold.bone.matrix_local.to_3x3().inverted() @ along)
    for bone, shape, size, turn in ((hold, "ring", long[1] * (0.32 if limb.endswith("arm") else 0.42), flat), (aim, "ball", sum(long) * 0.06, None)):
        bone.custom_shape, bone.use_custom_shape_bone_size, bone.custom_shape_scale_xyz = _shape(shape), False, (size, size, size)
        if turn:
            bone.custom_shape_rotation_euler = turn.to_euler()
        colour = LIMBS[limb][3]
        bone.color.palette = "CUSTOM"
        bone.color.custom.normal, bone.color.custom.select, bone.color.custom.active = colour, [(c + 1) / 2 for c in colour], (1.0, 1.0, 1.0)
        if hasattr(bone, "custom_shape_wire_width"):   # (Blender 4.2 and newer)
            bone.custom_shape_wire_width = 3.0


def _shape(which: str):
    """What a control is drawn as: a ring, or a ball of three. One of each for the whole file, in none of its scenes."""
    there = next((ob for ob in bpy.data.objects if ob.get(SHAPE) == which and ob.library is None), None)
    if there is not None:
        return there
    many, points, lines = 32, [], []
    for a, b in ((0, 1), (1, 2), (0, 2)) if which == "ball" else ((0, 1),):
        begins = len(points)
        for n in range(many):
            p = [0.0, 0.0, 0.0]
            p[a], p[b] = cos(2 * pi * n / many), sin(2 * pi * n / many)
            points.append(p)
            lines.append((begins + n, begins + (n + 1) % many))
    mesh = bpy.data.meshes.new(free_name(bpy.data.meshes, f"Pose control ({which})"))
    mesh.from_pydata(points, lines, [])
    ob = bpy.data.objects.new(free_name(bpy.data.objects, f"Pose control ({which})"), mesh)
    ob[SHAPE] = which
    return ob


def remove(context, rig) -> None:
    """Take every control away, and leave the avatar in the pose it's in."""
    all_of_them = kept(rig)
    for limb, k in all_of_them.items():
        if rig.pose.bones[k["hold"]].get(IK, 0.0) > 0:
            turn(context, rig, limb, False)
    for bone in rig.pose.bones:
        for c in [c for c in bone.constraints if c.name.startswith(MARK) and c.type == "COPY_ROTATION"]:
            c.driver_remove("influence")
            bone.constraints.remove(c)
    gone = [name for name in (_read(str(rig.get(KEPT) or "{}"))) if name in LIMBS]
    names = {k[part] for k in all_of_them.values() for part in ("hold", "aim", "up", "low", "as_up", "as_low")}
    names |= {b.name for n in (CONTROLS, WORKINGS) if n in rig.data.collections for b in rig.data.collections[n].bones if HELPER in b} if gone else set()
    _cut(context, rig, names)
    for name in (CONTROLS, WORKINGS):
        there = rig.data.collections.get(name)
        if there is not None and not there.bones:
            rig.data.collections.remove(there)
    del rig[KEPT]
    for ob in [ob for ob in bpy.data.objects if SHAPE in ob and ob.library is None and not ob.users]:
        mesh = ob.data
        bpy.data.objects.remove(ob)
        if mesh is not None and not mesh.users:
            bpy.data.meshes.remove(mesh)
    context.view_layer.update()


def _cut(context, rig, names: set) -> None:
    """Bones out of an armature."""
    view = context.view_layer
    was, hidden = view.objects.active, rig.hide_get()
    rig.hide_set(False)
    view.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        edit = rig.data.edit_bones
        for bone in [b for b in edit if b.name in names]:
            edit.remove(bone)
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
        view.objects.active = was
        rig.hide_set(hidden)


# ----------------------------------------------------------------------------- from one to the other

def follows(rig, k: dict) -> float:
    """How far a limb follows its control, 0 (each bone turns by itself) to 1."""
    return float(rig.pose.bones[k["hold"]].get(IK, 0.0))


def turn(context, rig, limb: str, ik: bool) -> None:
    """Have a limb follow its control, or have each of its bones turn by itself, in the pose it's in now."""
    k, pose = kept(rig)[limb], rig.pose.bones
    context.view_layer.update()
    three, hold, aim = [pose[b] for b in k["bones"]], pose[k["hold"]], pose[k["aim"]]
    stand = [b.matrix.copy() for b in three]
    if ik:
        joints = [m.translation for m in stand]
        usual = (stand[0].to_3x3() @ (undone(pose[k["as_up"]].bone.matrix_local) @ pose[k["up"]].bone.matrix_local).to_3x3()).col[0]
        out = _outward(joints, Vector(usual).normalized())
        hold.matrix = Matrix.LocRotScale(joints[2], stand[2].to_quaternion(), None)
        aim.matrix = Matrix.Translation(joints[1] + out * k["far"])
    hold[IK] = float(ik)
    rig.update_tag()
    context.view_layer.update()
    if not ik:
        for bone, there in zip(three, stand):
            at, size = bone.location.copy(), bone.scale.copy()
            bone.matrix = there
            bone.location, bone.scale = at, size   # (only how it's turned is the controls')
            context.view_layer.update()
    if context.scene.tool_settings.use_keyframe_insert_auto:
        hold.keyframe_insert(f'["{IK}"]')
        for bone in (hold, aim) if ik else three:
            for path in ("location",) * ik + ({"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(bone.rotation_mode, "rotation_euler"),):
                bone.keyframe_insert(path)
