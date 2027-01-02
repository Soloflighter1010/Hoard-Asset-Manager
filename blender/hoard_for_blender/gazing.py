"""A ring in front of an avatar's face round both eyes' aims, that the eyes look through, and its head looks at too as far as you say.

Moving the ring aims both eyes; inside it, each eye has a ring of its own, to aim that eye a little on its own. They begin where the eyes look already, so
nothing moves as they're added. Each eye turns to its own only as far as an eye does, and doesn't roll. The big ring goes with the head until you choose
otherwise: with the floor's circle or nothing, the eyes stay on one place while the head turns.
The head turns to it on top of what its own controls do. So that it can, the ball goes by where the head is before that, and neither waits for the other.
"""
from __future__ import annotations

from functools import lru_cache
from math import radians

from mathutils import Matrix, Quaternion, Vector

from . import posing
from .assembling import free_name, grow
from .contents import LONGEST_NAME
from .shared import dressing

WHOSE, BALL = "Eyes", "Look at"  # whose its bones are, as they're marked, and what the ring round both eyes' aims is called (each eye's own: "Look at.L")
EYES = {"LeftEye": "L", "RightEye": "R"}   # Unity's names for them, and their sides
EYES_FIRST, EYES_LAST = EYES
NAMED = {"eye", "eyeball", "eyebone", "faceeye", "jadjfaceeye"}   # what an eye's own bone is called, as dressing.plain() has it (the last is VRoid's)
SIDE, UP = radians(25), radians(15)   # how far an eye turns to a side, and up or down
HEAD_SIDE, HEAD_UP = radians(70), radians(45)   # and the head
FAR = 1.2                        # how far in front of the face the ball is, next to how far it is from the hips to the head
LOOKS = posing.MARK + " (looks)"   # what has a bone of its own turn to the ball


def eyes_of(rig) -> dict[str, str]:
    """{LeftEye or RightEye: its own bone}, for those this armature has in its head. Not one that something of the avatar's turns already."""
    found = _eyes(*posing._own(rig))
    return {which: bone for which, bone in found.items() if all(c.name.startswith(LOOKS) for c in rig.pose.bones[bone].constraints)}


@lru_cache(maxsize=32)
def _eyes(bones: tuple, kept: str) -> dict:
    """eyes_of's, by each bone's name and what it's in, and which is which as Unity has them."""
    top, above, said = posing._body(bones, kept).get("Head"), dict(bones), posing._read(kept)
    _, within = posing._whose(bones, kept)

    def deep(bone: str) -> int:
        """How many bones it's in."""
        many = 0
        while above.get(bone) and many < len(bones):
            bone, many = above[bone], many + 1
        return many
    out = {}
    for which, side in EYES.items() if top else ():
        those = [said[which]] if said.get(which) in above else sorted((name for name in above if _called(name, side)), key=deep)
        one = next((name for name in those if within(name, top)), None)
        if one:
            out[which] = one
    return out


def _called(name: str, side: str) -> bool:
    """Does a bone's name say that it's the eye on that side?"""
    word, its = dressing.plain(name)
    return its == side and word in NAMED


def before(rig, seen: tuple | None = None) -> str | None:
    """What's where the head is before it turns to the ball; None when there's no such thing."""
    return (seen or posing.added(rig))[0].get(WHOSE, {}).get("head")


def lacking(rig, seen: tuple, limbs: dict) -> bool:
    """Has an avatar eyes, and a head with controls, and not all of this?"""
    (found, own), parts = seen, posing.body(rig, seen).get("parts", {})
    there, eyes = found.get(WHOSE, {}), eyes_of(rig) if "Head" in parts else {}
    if not eyes:
        return False
    return not {"hold", "head", "turns", "as head", *(f"aim {which}" for which in eyes)} <= set(there) or \
        any(own.get(there.get(f"as {which}")) != bone for which, bone in eyes.items()) or not _alike(rig, there, parts["Head"][2])


def _alike(rig, there: dict, head: str) -> bool:
    """Does what's where the head is before it looks go by all that the head does, and the head by what looks?"""
    goes = lambda bone: {c.subtarget for c in rig.pose.bones[bone].constraints if c.type == "COPY_ROTATION"}   # noqa: E731
    return goes(head) == goes(there["head"]) | {there["as head"]}


def add(context, rig) -> None:
    """Give the eyes their ball. Nothing moves."""
    if not lacking(rig, posing.added(rig), {}):
        return
    posing._clear(context, rig, lambda whose, part: whose == WHOSE and part != "hold")
    k, eyes, bones, pose = posing.body(rig), eyes_of(rig), rig.data.bones, rig.pose.bones
    face, tall, taken = k["parts"]["Head"][2], posing._tall(rig, k), {bone.name for bone in bones}
    ahead = posing._facing(rig, {limb: bones[one["bones"][0]].head_local for limb, one in posing.kept(rig).items()})
    up = posing._up(rig, ahead)
    lies = {which: posing._rigid(posing._rests(pose[bone].parent) @ pose[bone].matrix) for which, bone in eyes.items()}   # (as they look now, where they'd rest)
    ball = posing.added(rig)[0].get(WHOSE, {}).get("hold")
    middle = sum((lie.translation for lie in lies.values()), Vector()) / len(lies)
    place = bones[ball].head_local.copy() if ball else middle + ahead * tall * FAR
    side = ahead.cross(up).normalized()
    aims = {which: place + side * (lie.translation - middle).dot(side) for which, lie in lies.items()}   # (as far apart as the eyes: they look the same way)
    new, marks, sets = [], {}, {posing.CONTROLS: [], posing.WORKINGS: []}

    def fresh(name: str, part: str, shown: bool = False) -> str:
        """A free name for one that's added, marked as what it's for."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        marks[name] = f"{WHOSE}|{part}"
        sets[posing.CONTROLS if shown else posing.WORKINGS].append(name)
        return name

    def towards(at: Vector, to: Vector = place) -> Matrix:
        """Something at a place that points to the ball (or another place), its Z up."""
        way = (to - at).normalized()
        return posing._frame(at, way, way.cross(up))
    own, inside = bones[face], bones[face].parent.name if bones[face].parent else None
    head = fresh(f"{BALL} (head)", "head")
    turns = fresh(f"{BALL} (head turns)", "turns")
    new += [(head, inside, own.matrix_local.copy(), own.length * 0.4, False), (turns, head, towards(own.head_local), own.length * 0.3, False),
            (fresh(f"{BALL} (head as)", "as head"), turns, own.matrix_local.copy(), own.length * 0.2, False)]
    if not ball:
        ball = fresh(BALL, "hold", True)
        new.append((ball, head, Matrix.Translation(place), tall * 0.1, False))
    for which, bone in eyes.items():
        long = tall * 0.04
        looks = fresh(f"{BALL} ({which})", which)
        new += [(looks, bones[bone].parent.name, towards(lies[which].translation, aims[which]), long, False), (fresh(f"{BALL} ({which} as)", f"as {which}"), looks, lies[which], long * 0.5, False),
                (fresh(f"{BALL}.{EYES[which]}", f"aim {which}", True), ball, Matrix.Translation(aims[which]), tall * 0.05, False)]
    grow(context, rig, new)
    posing._marked(rig, sets, marks)
    _set(rig, eyes, face, tall, f"{WHOSE}|hold" in marks.values())
    _drawn(rig, ahead, up, (aims[EYES_FIRST] - aims[EYES_LAST]).length if len(aims) == 2 else tall * 0.06)
    rig.update_tag()
    context.view_layer.update()


def _set(rig, eyes: dict, face: str, tall: float, first: bool) -> None:
    """What looks at the ball, and how that looks itself. first: it's only just there."""
    pose, there, whole = rig.pose.bones, posing.added(rig)[0][WHOSE], posing.body(rig)["hold"]
    hold = pose[there["hold"]]
    if first:
        posing._shares(hold, {posing.SEES: 1.0}, any(posing._animated(rig, bone) for bone in eyes.values()))
        posing._shares(hold, {posing.GLANCES: 0.0})
        hold.lock_rotation = hold.lock_scale = (True, True, True)
        hold.lock_rotation_w = True
    for which in eyes:
        aim = pose[there[f"aim {which}"]]
        aim.lock_rotation = aim.lock_scale = (True, True, True)
        aim.lock_rotation_w = True
    for part, (side, high) in {"turns": (HEAD_SIDE, HEAD_UP), **dict.fromkeys(eyes, (SIDE, UP))}.items():
        looks = pose[there[part]].constraints.new("DAMPED_TRACK")
        looks.name, looks.target, looks.subtarget, looks.track_axis = posing.TAKES, rig, there.get(f"aim {part}", hold.name), "TRACK_Y"
        ends = pose[there[part]].constraints.new("LIMIT_ROTATION")
        ends.name, ends.owner_space, ends.euler_order = posing.TAKES, "LOCAL", "YXZ"   # (rolled first of all, so that none of that is left)
        ends.use_limit_x = ends.use_limit_y = ends.use_limit_z = True
        ends.min_x, ends.max_x, ends.min_y, ends.max_y, ends.min_z, ends.max_z = -high, high, 0.0, 0.0, -side, side
    head = pose[there["head"]]
    for c in [c for c in posing._followed(pose[face]) if c.type == "COPY_ROTATION"]:   # (it goes by all that the head does, but for this)
        made = head.constraints.new("COPY_ROTATION")
        made.name, made.target, made.subtarget, made.owner_space, made.target_space = posing.TAKES, rig, c.subtarget, c.owner_space, c.target_space
        _as_much(rig, c, made)
    for bone, part, much in ((face, "as head", ((hold, posing.GLANCES), (pose[whole], posing.FOLLOW))), *((bone, f"as {which}", ((hold, posing.SEES),)) for which, bone in eyes.items())):
        turned = pose[bone].constraints.new("COPY_ROTATION")
        turned.name, turned.target, turned.subtarget, turned.owner_space, turned.target_space = LOOKS, rig, there[part], "POSE", "POSE"
        posing._driven(rig, turned, much)


def _drawn(rig, ahead: Vector, up: Vector, apart: float) -> None:
    """How the rings look: the big one round both eyes' own, each of those in its eye's colour, all face on to the avatar. apart: how far apart the
    eyes' own are."""
    pose, there = rig.pose.bones, posing.added(rig)[0][WHOSE]
    side = ahead.cross(up).normalized()
    facing = Matrix((side, ahead.normalized(), side.cross(ahead).normalized())).transposed()   # (the rings' X to the side, Z up, and they face forwards)
    for part, shape, size, colour in (("hold", "aim", apart * 1.15, posing.MIDDLE), *((f"aim {which}", "eye", apart * 0.3, posing.LEFT if side_of == "L" else posing.RIGHT)
                                                                                   for which, side_of in EYES.items())):
        if part not in there or there[part] not in pose:
            continue
        bone = pose[there[part]]
        posing._round(bone, shape, size / posing.BIGGER, (bone.bone.matrix_local.to_3x3().inverted() @ facing).to_euler(), colour)


def _as_much(rig, one, made) -> None:
    """A constraint does as much as another: by the same numbers on controls."""
    path = one.path_from_id("influence")
    drive = next((curve.driver for curve in rig.animation_data.drivers if curve.data_path == path), None) if rig.animation_data else None
    if drive is None:
        made.influence = one.influence
        return
    those = [var.targets[0].data_path for var in drive.variables]
    posing._driven(rig, made, tuple((rig.pose.bones[name], switch) for name, switch in (_read(path) for path in those)))


def _read(path: str) -> tuple[str, str]:
    """Which bone a number on one is on, and which it is, from how Blender has it: pose.bones["Hips IK"]["Follow"]."""
    bone, _, switch = path.removeprefix('pose.bones["').removesuffix('"]').rpartition('"]["')
    return bone.replace('\\"', '"').replace("\\\\", "\\"), switch


def without(rig, own: str) -> Matrix:
    """Where one of the avatar's own bones is, but for how far the head has turned to the ball: for its controls to take it on from there."""
    there, bone = posing.added(rig)[0].get(WHOSE, {}), rig.pose.bones[own]
    if not {"head", "as head"} <= set(there) or not any(c.name.startswith(LOOKS) and c.subtarget == there["as head"] and c.influence > 0 for c in bone.constraints):
        return bone.matrix.copy()
    turn: Quaternion = rig.pose.bones[there["head"]].matrix.to_quaternion()
    return Matrix.LocRotScale(bone.matrix.translation, turn, bone.matrix.to_scale())


def off(context, rig, limbs) -> None:
    """Nothing of it is a limb's."""


def show(rig, limb: str) -> None:
    """The ball always shows."""


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """Nothing of it has to be turned as a limb goes from one to the other."""
    return [], []


def forget(rig) -> None:
    """Nothing of it is left but its bones."""
