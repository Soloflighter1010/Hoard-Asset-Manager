"""An avatar's controls sorted by what they're for, to show or hide each part of them in Blender's own list of bone collections; and how its joined bones
look.

What you turn (FK) is drawn as a circle round what's on it, with a line from joint to joint, a little thinner than the rings you move (IK), so that it's
plain which is which. One you've given a shape of your own keeps it.
"""
from __future__ import annotations

import bpy
import numpy as np

from . import fleshing, gripping, posing
from .assembling import gather, undone

STRANDS = "Strands"              # (hair, ears and clothes, that 0.19 could give controls: a file can still have them)
PARTS = ("Body", "Arms", "Legs", "Fingers", "Tails", STRANDS)   # what an avatar's controls are sorted in
ROUND = {"Head": (0.1, 0.2), "Neck": (0.05, 0.12), "LeftShoulder": (0.05, 0.1), "RightShoulder": (0.05, 0.1)}   # how wide a circle is at least, and at most, next to its body
WIDE, LONG, LAST, THIN = (0.12, 0.23), (0.1, 0.3), (0.25, 0.5), (0.02, 0.04)   # the rest of the body's; an arm's and a leg's, next to that bone; a hand's and a foot's; a tail's, next to all of it


def called(part: str) -> str:
    """What the collection for a part's controls is called."""
    return f"{posing.CONTROLS}: {part}"


def part_of(mark: str) -> str:
    """Which part something that's added is for, by what it's marked with."""
    whose = mark.partition("|")[0]
    what = whose.rpartition(" ")[2]
    return "Arms" if what == "arm" else "Legs" if what in ("leg", "foot") else "Fingers" if what in ("hand", *gripping.FINGERS) else "Tails" if whose.startswith(posing.TAIL) else STRANDS if whose.startswith("Strand ") else "Body"


def parts(rig) -> dict:
    """{one of PARTS: the collection its controls are in}, for those this armature has."""
    those = getattr(rig.data, "collections_all", rig.data.collections)   # (from Blender 4.1 on one can be in another)
    return {part: there for part in PARTS for there in [those.get(called(part))] if there is not None and there.bones}


def lacking(rig, seen: tuple, limbs: dict) -> bool:
    """Whatever else is added is sorted then."""
    return False


def add(context, rig) -> None:
    """Sort what was added, and draw what you turn as circles."""
    there = rig.data.collections.get(posing.CONTROLS)
    if there is not None:
        sets: dict[str, list] = {}
        for bone in list(there.bones):
            if posing.PART in bone:
                sets.setdefault(called(part_of(bone[posing.PART])), []).append(bone.name)
        gather(rig, sets)
        for name in [name for its in sets.values() for name in its]:
            there.unassign(rig.data.bones[name])
        if not there.bones:
            rig.data.collections.remove(there)
    _draw(rig)


def _draw(rig) -> None:
    """Each bone that's turned (FK), as a circle as wide as what's on it there. Not one with another shape: that's yours."""
    k, pose = posing.body(rig), rig.pose.bones
    tall, those = posing._tall(rig, k) if k else 0.0, {}   # {a control: (the avatar's own bones it's for, at least how wide, at most)}
    for part, (control, _, own) in k.get("parts", {}).items():
        those[control] = (own,), *(tall * much for much in ROUND.get(part, WIDE))
    for limb in posing.kept(rig).values():
        for (control, _), own in zip(limb["fk"], limb["bones"]):
            twists = () if own == limb["bones"][-1] else (kid.name for kid in rig.data.bones[own].children if posing.HELPER not in kid and kid.name not in limb["bones"])
            those[control] = (own, *twists), *(rig.data.bones[control].length * much for much in (LAST if own == limb["bones"][-1] else LONG))
    for tail in posing.tails(rig).values():
        whole = sum(rig.data.bones[control].length for control, _ in tail["fk"])
        for (control, _), own in zip(tail["fk"], tail["bones"]):
            those[control] = (own,), *(whole * much for much in THIN)
    for hand in gripping.hands(rig).values():
        for finger in hand["fingers"].values():
            for control, _ in finger["fk"]:
                those[control] = (), *(rig.data.bones[control].length * much for much in (0.3, 0.3))
    those = {control: one for control, one in those.items() if pose[control].custom_shape is None}
    flesh = fleshing.on(rig, {bone for bones, *_ in those.values() for bone in bones}) if any(bones for bones, *_ in those.values()) else None
    for control, (bones, least, most) in those.items():
        bone = pose[control]
        wide = min(max(1.15 * _thick(bone.bone, flesh.of(*bones)) if bones else least, least), most)
        bone.custom_shape, bone.use_custom_shape_bone_size, bone.custom_shape_scale_xyz = posing._shape("link"), False, (wide, bone.bone.length, wide)
        if hasattr(bone, "custom_shape_wire_width"):   # (Blender 4.2 and newer)
            bone.custom_shape_wire_width = 2.0


def _thick(bone, points: np.ndarray) -> float:
    """How far most of what's round the middle of a bone is from it, at rest; 0 when there's next to nothing."""
    if len(points) < 8:
        return 0.0
    at = fleshing.moved(points, undone(bone.matrix_local))
    at = at[np.abs(at[:, 1] / bone.length - 0.5) < 0.25]
    return float(np.percentile(np.hypot(at[:, 0], at[:, 2]), 80)) if len(at) >= 8 else 0.0


def off(context, rig, limbs) -> None:
    """Nothing of it is a limb's."""


def show(rig, limb: str) -> None:
    """What shows is as posing.py has it."""


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """Nothing of it has to be turned as a limb goes from one to the other."""
    return [], []


def forget(rig) -> None:
    """Its collections go once what was in them has (posing.remove)."""
