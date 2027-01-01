"""The ring at an avatar's chest can be turned as well as moved: the chest turns as it does, and each bone of the back takes an equal part of that.

Moving the ring still bends the back to it, and the turn comes on top of that, so the two don't fight. That takes the chest a little away from where the
ring itself is, so it's drawn round the chest, wherever that ended up. Pulled further than the back reaches, it still goes on with your mouse.
"""
from __future__ import annotations

from . import posing
from .assembling import free_name, grow
from .contents import LONGEST_NAME

TURNED = posing.BENDS + " (turned)"   # what has a joint of the back take its part (posing.py takes it off with the rest of what the ring does)
PARTS = ("shown", "beyond")      # where the ring is drawn, and how far it is past where the back reaches


def _joints(rig, there: dict, k: dict) -> list[str]:
    """What takes the chest ring's turn, from the hips up. there: what of the body's was added, k: posing.body()'s."""
    return [joint for part in posing.BACK if part in k["parts"] for joint in [there.get(f"turn {part}") or there.get(f"joint {part}")] if joint]


def lacking(rig, seen: tuple, limbs: dict) -> bool:
    """Has an avatar a ring at its chest that can't be turned?"""
    k, there = posing.body(rig, seen), seen[0].get(posing.BODY, {})
    if not k or not k["reach"] or posing.IK not in rig.pose.bones[k["reach"]]:
        return False
    takes = lambda joint: any(c.name.startswith(TURNED) and c.subtarget == k["reach"] for c in rig.pose.bones[joint].constraints)   # noqa: E731
    return not all(part in there for part in PARTS) or not all(takes(joint) for joint in _joints(rig, there, k))


def add(context, rig) -> None:
    """Let the ring at the chest be turned. Nothing moves."""
    if not lacking(rig, posing.added(rig), {}):
        return
    posing._clear(context, rig, lambda whose, part: whose == posing.BODY and part in PARTS)
    k, there, bones = posing.body(rig), posing.added(rig)[0][posing.BODY], rig.data.bones
    back = [part for part in posing.BACK if part in k["parts"] and f"bend {part}" in there]
    joints = _joints(rig, there, k)
    if not back or not joints:
        return
    ring, taken, marks = bones[k["reach"]], {bone.name for bone in bones}, {}
    for part in PARTS:
        name = free_name(taken, f"{ring.name} ({part})", LONGEST_NAME)
        taken.add(name)
        marks[name] = f"{posing.BODY}|{part}"
    shown, beyond = marks
    grow(context, rig, [(shown, k["parts"][back[-1]][0], ring.matrix_local.copy(), ring.length * 0.5, False),
                        (beyond, there[f"bend {back[-1]}"], ring.matrix_local.copy(), ring.length * 0.4, False)])
    posing._marked(rig, {posing.WORKINGS: [shown, beyond]}, marks)
    pose = rig.pose.bones
    ring = pose[k["reach"]]
    for bone, other, space in ((beyond, ring.name, "POSE"), (shown, beyond, "LOCAL")):   # (as far from the chest as the ring is from what it bends)
        goes = pose[bone].constraints.new("COPY_LOCATION")
        goes.name, goes.target, goes.subtarget, goes.owner_space, goes.target_space, goes.use_offset = posing.TAKES, rig, other, space, space, space == "LOCAL"
    for joint in joints:
        for c in [c for c in pose[joint].constraints if c.name.startswith(TURNED)]:
            c.driver_remove("influence")
            pose[joint].constraints.remove(c)
        takes = pose[joint].constraints.new("COPY_ROTATION")
        takes.name, takes.target, takes.subtarget, takes.mix_mode = TURNED, rig, ring.name, "AFTER"
        takes.owner_space, takes.target_space = "LOCAL", "LOCAL_OWNER_ORIENT"   # (each lies another way)
        posing._driven(rig, takes, ((ring, posing.IK),), ((0.0, 0.0), (1.0, 1.0 / len(joints))))
    ring.lock_rotation, ring.lock_rotation_w = (False, False, False), False
    ring.custom_shape_transform, ring.custom_shape_translation = pose[shown], (0, 0, 0)
    rig.update_tag()
    context.view_layer.update()


def off(context, rig, limbs) -> None:
    """Nothing of it is a limb's, and it goes with the rest of the body's."""


def show(rig, limb: str) -> None:
    """The ring shows as posing.py has it."""


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """Nothing of it has to be turned as a limb goes from one to the other."""
    return [], []


def forget(rig) -> None:
    """Nothing of it is left but its bones."""
