"""An avatar's shoulders go a little way with its hands: up as a hand is raised, down as it's lowered, and forward as it reaches ahead.

Where the hand is, seen from the shoulder, says how far, so it never jumps, wherever the hand goes. It comes before the shoulder's own control, which can
still be turned on top of it. How much is a number on the hand's ring; an arm that isn't on IK leaves its shoulder alone.
"""
from __future__ import annotations

from math import radians

from mathutils import Matrix

from . import posing
from .assembling import free_name, grow

UP, DOWN, FORTH = radians(50), radians(10), radians(30)   # how far a shoulder goes with a hand that's as high, as low, or as far ahead as it gets


def lacking(rig, seen: tuple, limbs: dict) -> list[str]:
    """The arms with controls whose shoulders have some too, and don't go with them."""
    found = seen[0]
    there = found.get(posing.BODY, {})
    return [limb for limb in limbs if limb.endswith("arm") and f"joint {_shoulder(limb)}" in there and _shoulder(limb) in posing.body(rig, seen).get("parts", {})
            and (not {"reach", "goes"} <= set(found.get(_whose(limb), {})) or posing.SHRUG not in rig.pose.bones[limbs[limb]["hold"]])]


def _shoulder(limb: str) -> str:
    """The shoulder an arm is on, as Unity calls it."""
    return f"{limb.split()[0]}Shoulder"


def _whose(limb: str) -> str:
    """Whose what's added is, as it's marked."""
    return f"{limb.split()[0]} shoulder"


def add(context, rig) -> None:
    """Have each shoulder go with its hand. Nothing moves: one whose hand isn't where it rests is turned back by its own control. Where the hand's ring, or
    anything of the body, is animated already, it goes nowhere until you say so."""
    lack = lacking(rig, posing.added(rig), posing.kept(rig))
    if not lack:
        return
    off(context, rig, lack)
    limbs, bones, pose = posing.kept(rig), rig.data.bones, rig.pose.bones
    controls = {limb: posing.body(rig)["parts"][_shoulder(limb)][0] for limb in lack}
    stand = {limb: pose[control].matrix.copy() for limb, control in controls.items()}
    there, taken = posing._added(rig)[0][posing.BODY], {b.name for b in bones}
    new, under, marks, sets, lies = [], {}, {}, {posing.WORKINGS: []}, {}
    ahead = posing._facing(rig, {limb: bones[k["bones"][0]].head_local for limb, k in limbs.items()})
    up = posing._up(rig, ahead)
    for limb in lack:
        joint = bones[there[f"joint {_shoulder(limb)}"]]
        lies[limb] = Matrix.Translation(bones[controls[limb]].head_local) @ Matrix((up.cross(ahead), -ahead, up)).transposed().to_4x4()   # (X to its left, Y back, Z up)
        for part in ("reach", "goes"):
            name = free_name(taken, f"{limbs[limb]['hold']} (shoulder {part})", posing.LONGEST_NAME)
            taken.add(name)
            marks[name] = f"{_whose(limb)}|{part}"
            sets[posing.WORKINGS].append(name)
            new.append((name, joint.parent.name if joint.parent else None, lies[limb], bones[controls[limb]].length * 0.3, False))
        under[joint.name] = name
    grow(context, rig, new, (), under)
    posing._marked(rig, sets, marks)
    parts = {whose: name for name, whose in marks.items()}
    body = any(posing._animated(rig, name) for name in there.values())   # (its hands are somewhere else from it all the while)
    for limb in lack:
        _set(rig, limb, limbs[limb], parts[f"{_whose(limb)}|reach"], parts[f"{_whose(limb)}|goes"], lies[limb], body or posing._animated(rig, limbs[limb]["hold"]))
    rig.update_tag()
    context.view_layer.update()
    posing._turned(context, [(rig.pose.bones[control], stand[limb]) for limb, control in controls.items()])


def off(context, rig, limbs) -> None:
    """Take away what there is of this on these arms' shoulders."""
    those = {_whose(limb) for limb in limbs if limb.endswith("arm")}
    left = {bone.name for bone in rig.data.bones if str(bone.get(posing.PART, "")).partition("|")[0] in those}
    under = {bone.name: bone.parent.parent.name for bone in rig.data.bones if bone.parent and bone.parent.name in left and bone.name not in left and bone.parent.parent}
    if under:
        grow(context, rig, [], (), under)
    posing._clear(context, rig, lambda whose, part: whose in those)


def _set(rig, limb: str, k: dict, reach: str, goes: str, lies: Matrix, moved: bool) -> None:
    """One shoulder's constraints. lies: where both are, as the avatar rests. moved: it's animated already."""
    pose, bones = rig.pose.bones, rig.data.bones
    hold, left = pose[k["hold"]], -1 if limb.startswith("Left") else 1
    posing._shares(hold, {posing.SHRUG: posing.SHARES[posing.SHRUG]}, moved)
    at = pose[reach].constraints.new("COPY_LOCATION")
    at.name, at.target, at.subtarget = posing.TAKES, rig, hold.name
    rests = lies.inverted() @ bones[k["bones"][2]].head_local
    upper, lower, hand = (bones[bone].head_local for bone in k["bones"])
    far = (lower - upper).length + (hand - lower).length
    high, deep = min(max(rests.z, -0.9 * far), 0.5 * far), min(max(rests.y, -0.5 * far), 0.9 * far)   # (where it rests, so that it goes nowhere from there)
    ways = [{"Y": ("Z", (high, far), (0.0, left * UP)), "Z": ("Y", (-far, deep), (left * FORTH, 0.0))}]
    if high > -0.6 * far:
        ways.append({"Y": ("Z", (-far, high), (-left * DOWN, 0.0))})
    for way in ways:
        posing._bends(rig, pose[goes], reach, "LOCATION", way)
        posing._driven(rig, pose[goes].constraints[-1], ((hold, posing.SHRUG), (hold, posing.IK)))


def show(rig, limb: str) -> None:
    """Nothing of this shows."""


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """What has to be turned for a shoulder to stay as it is, once its arm is on IK, on FK or off: [(a bone, where it's to be)] before the arm is turned, and
    after it."""
    k = posing.body(rig)
    there = k.get("parts", {}).get(_shoulder(limb)) if limb.endswith("arm") else None
    if not there or posing.SHRUG not in rig.pose.bones[posing.kept(rig)[limb]["hold"]] or posing.follows(rig, k) <= 0.5:
        return [], []
    return [(rig.pose.bones[there[0]], rig.pose.bones[there[0]].matrix.copy())], []


def forget(rig) -> None:
    """Nothing of it is left but its bones."""
