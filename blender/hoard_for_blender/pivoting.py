"""What the hips' control turns the whole body round: the hips, or the middle of the body, that a flip or a lean goes round.

The control stays what it was. What's in it is in a bone beside it instead, that goes by the control, or by one at the body's middle that's moved and turned
as the control is. Which is a number on the control, so it can be keyframed; choosing another here leaves the body where it is.
"""
from __future__ import annotations

from mathutils import Matrix

from . import posing, riding
from .assembling import free_name, grow
from .contents import LONGEST_NAME
from .words import say

ROUND = "Turns Round"            # on the hips' control: which of these it turns the body round
AT_HIPS, AT_MIDDLE = 0, 1
MIDDLE = 0.4                     # where the body's middle is, from its hips to where its neck or head begins
PARTS = ("middle", "goes")       # the one there, and the one that all the rest is in


def lacking(rig, seen: tuple, limbs: dict) -> bool:
    """Has an avatar a control for its hips that only turns round them?"""
    k, there = posing.body(rig, seen), seen[0].get(posing.BODY, {})
    if not k or not k["move"] or not ({"Neck", "Head"} & set(k["parts"])):
        return False
    bones = rig.data.bones
    move = bones[k["move"]]
    return (ROUND not in rig.pose.bones[k["move"]] or not set(PARTS) <= set(there) or bones[there["middle"]].parent != move.parent
            or bones[k["hold"]].parent != bones[there["goes"]])


def add(context, rig) -> None:
    """Let it turn round the body's middle. It goes on turning round the hips until you choose that, and nothing moves."""
    if not lacking(rig, posing.added(rig), {}):
        return
    there, bones = posing.added(rig)[0][posing.BODY], rig.data.bones
    k = posing.body(rig)
    left = {there[part] for part in PARTS if part in there}
    back = {kid.name: k["move"] for name in left for kid in bones[name].children if kid.name not in left}
    if back:
        grow(context, rig, [], (), back)
    posing._clear(context, rig, lambda whose, part: whose == posing.BODY and part in PARTS)
    bones, taken, marks = rig.data.bones, {bone.name for bone in rig.data.bones}, {}
    move, top = bones[k["move"]], bones[k["parts"]["Neck" if "Neck" in k["parts"] else "Head"][0]]
    above, lies, hips = move.parent.name if move.parent else None, move.matrix_local.copy(), bones[k["hold"]].head_local
    for part in PARTS:
        name = free_name(taken, f"{move.name} ({part})", LONGEST_NAME)
        taken.add(name)
        marks[part] = name
    place = Matrix.Translation((top.head_local - hips) * MIDDLE) @ lies
    # (the one the rest is in is in none itself: what it goes by is in all that the control is)
    inside = dict.fromkeys({k["hold"], *(kid.name for kid in move.children)}, marks["goes"])   # (the hips are in none, when you've deleted it)
    grow(context, rig, [(marks["middle"], above, place, move.length * 0.5, False), (marks["goes"], None, lies, move.length * 0.5, False)], (), inside)
    posing._marked(rig, {posing.WORKINGS: list(marks.values())}, {name: f"{posing.BODY}|{part}" for part, name in marks.items()})
    pose = rig.pose.bones
    move = pose[k["move"]]
    if ROUND not in move:
        move[ROUND] = AT_HIPS
    move.id_properties_ui(ROUND).update(min=AT_HIPS, max=AT_MIDDLE, soft_min=AT_HIPS, soft_max=AT_MIDDLE, default=AT_HIPS, description=say(
        "What this turns the body round: 0 the hips, 1 the middle of the body. Change it in Hoard's panel to keep the body where it is"))
    same = pose[marks["middle"]].constraints.new("COPY_TRANSFORMS")
    same.name, same.target, same.subtarget, same.owner_space, same.target_space = posing.TAKES, rig, move.name, "LOCAL", "LOCAL"   # (both rest the same way round)
    goes = pose[marks["goes"]].constraints.new("ARMATURE")
    goes.name = posing.TAKES
    for what, bone in ((AT_HIPS, move.name), (AT_MIDDLE, marks["middle"])):
        target = goes.targets.new()
        target.target, target.subtarget = rig, bone
        posing._driven(rig, target, ((move, ROUND),), ((AT_HIPS, float(what == AT_HIPS)), (AT_MIDDLE, float(what == AT_MIDDLE))), "weight")
    rig.update_tag()
    context.view_layer.update()


def go(context, rig, to: int) -> bool:
    """Have it turn round something else from now on. The body stays where it is, on this frame and on the keyframes after it."""
    k = posing.body(rig)
    there = posing.added(rig)[0].get(posing.BODY, {}).get("goes")
    move = rig.pose.bones[k["move"]] if k and k["move"] else None
    if there is None or move is None or move.get(ROUND, to) == to:
        return False
    goes = rig.pose.bones[there]

    def put(bone, was: Matrix, keyed: bool) -> None:
        """As far away as the body would have gone, and keyframed if need be."""
        bone.matrix = Matrix.Translation(was.translation - goes.matrix.translation) @ bone.matrix
        if keyed:
            bone.keyframe_insert("location")
        context.view_layer.update()
    riding.change(context, rig, [move], ROUND, to, lambda bone: goes.matrix.copy(), put)
    return True


def off(context, rig, limbs) -> None:
    """Nothing of it is a limb's."""


def show(rig, limb: str) -> None:
    """Nothing of it shows."""


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """Nothing of it has to be turned as a limb goes from one to the other."""
    return [], []


def forget(rig) -> None:
    """Nothing of it is left but its bones."""
