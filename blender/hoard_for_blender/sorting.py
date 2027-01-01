"""An avatar's controls sorted by what they're for, to show or hide each part of them; how its joined bones look; and where each control is on a small
figure, to pick it from.

What you turn (FK) is drawn as a circle round what's on it, with a line from joint to joint, a little thinner than the rings you move (IK), so that it's
plain which is which. One you've given a shape of your own keeps it.
"""
from __future__ import annotations

import bpy
import numpy as np

from . import fleshing, gripping, posing
from .assembling import gather, undone

STRANDS = "Strands"              # (the one that strands.py's are in)
PARTS = ("Body", "Arms", "Legs", "Fingers", "Tails", STRANDS)   # what an avatar's controls are sorted in
SIDES = ("Right", "Left")        # as you see one that faces you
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
    for bone in rig.data.bones:   # (each strand's: whose it is, the avatar's own bone that turns as it does says)
        if str(bone.get(posing.PART) or "").startswith("Strand ") and "|fk " in bone[posing.PART] and pose[bone.name].custom_shape is None:
            those[bone.name] = (), bone.length * 0.3, bone.length * 0.3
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


# ----------------------------------------------------------------------------- picking one

def _figure() -> tuple:
    """Each row of the figure, seven wide: what's at each place, the one of these that shows. Its right side is on your left, as it faces you."""
    middle = [("Eyes|hold",), ("Head|hold", "Body|Head"), ("Body|Neck",), ("Body|reach",), ("Body|UpperChest",), ("Body|Chest",), ("Body|Spine",), ("Body|Hips",), ("Body|move",),
              (), (), (), ("Body|root",)]
    sides = {2: {2: ("Body|{}Shoulder",)}, 3: {1: ("{} arm|fk 0",)}, 4: {1: ("{} arm|aim", "{} arm|fk 1")}, 6: {0: ("{} arm|hold", "{} arm|fk 2")},
             9: {2: ("{} leg|aim", "{} leg|fk 0")}, 10: {2: ("{} leg|fk 1",), 1: ("{} foot|roll",)}, 11: {2: ("{} leg|hold", "{} leg|fk 2"), 1: ("{} foot|toes",)}}
    rows = []
    for n, at in enumerate(middle):
        row: list[tuple] = [(), (), (), at, (), (), ()]
        for place, those in sides.get(n, {}).items():
            for side, where in zip(SIDES, (place, 6 - place)):
                row[where] = tuple(mark.format(side) for mark in those)
        rows.append(row)
    hands = [(f"{side} {finger}|curl",) for side, fingers in zip(SIDES, (gripping.FINGERS[::-1], gripping.FINGERS)) for finger in fingers]
    return *rows, [*hands[:5], (), *hands[5:]]


FIGURE = _figure()


def figure(rig, seen: tuple | None = None) -> list[list[str]]:
    """The rows of the figure for an avatar: the control at each place, or "" where none shows. Without rows that have none; and one for each tail."""
    found = (seen or posing.added(rig))[0]
    shows = lambda marks: next((bone for mark in marks for bone in [found.get(mark.partition("|")[0], {}).get(mark.partition("|")[2])] if bone and not posing._hidden(rig, bone)), "")   # noqa: E731
    rows = [[shows(marks) for marks in row] for row in FIGURE]
    for k in posing.tails(rig, seen).values():
        rows.append([bone for bone in (k["hold"], *([k["curl"]] if k["curl"] else []), *(control for control, _ in k["fk"])) if not posing._hidden(rig, bone)])
    return [row for row in rows if any(row)]


def moves(rig, bone: str) -> bool:
    """Is a control one you move, and not one you turn?"""
    return str(rig.data.bones[bone].get(posing.PART) or "").rpartition("|")[2] in ("hold", "aim", "reach", "move", "root", "tip")


def chosen(rig, bone: str) -> bool:
    """Is a bone selected in Pose Mode?"""
    return _selects(rig, bone).select


def _selects(rig, bone: str):
    """What says whether a bone is selected in Pose Mode: itself, or its armature's own of it before Blender 5."""
    return rig.pose.bones[bone] if "select" in bpy.types.PoseBone.bl_rna.properties else rig.data.bones[bone]


def pick(rig, bone: str, too: bool = False) -> None:
    """Select a control, as well as what's selected if you say so, and show the part it's in."""
    for other in rig.data.bones if not too else ():
        _selects(rig, other.name).select = False
    _selects(rig, bone).select = True
    rig.data.bones.active = rig.data.bones[bone]
    there = parts(rig).get(part_of(str(rig.data.bones[bone].get(posing.PART) or "")))
    if there is not None and bone in there.bones:
        there.is_visible = True
