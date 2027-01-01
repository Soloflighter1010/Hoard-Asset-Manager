"""One control at the base of each tail that curls all of it, on top of which each of its joined bones can still be turned.

A bone before each joined one turns by its part of the curl, and the joined one holds only your own turn: as Blender's Auto IK needs it, that writes a turn on
each bone it goes through. That's how strands.py curls hair too. A tail on IK goes to its tip's ball instead, and its curl doesn't show.
"""
from __future__ import annotations

from mathutils import Matrix

from . import posing
from .assembling import free_name, grow
from .contents import LONGEST_NAME

CALLED = "{} curl"               # what it's called: Tail curl
TWICE = 2.0                      # its tip turns twice as far as its curl


def lacking(rig, seen: tuple, limbs: dict) -> list[str]:
    """The tails that have joined bones, and nothing that curls those."""
    return [whose for whose, k in posing.tails(rig, seen).items() if k["fk"] and not _whole(seen[0].get(whose, {}), len(k["fk"]))]


def _whole(there: dict, many: int) -> bool:
    """Is all that curls a tail there?"""
    return {"curl", "bend", *(f"turn {n}" for n in range(many))} <= set(there)


def add(context, rig) -> None:
    """Give each tail its curl. Nothing moves."""
    lack = lacking(rig, posing.added(rig), {})
    if not lack:
        return
    for whose in lack:
        _off(context, rig, whose)
    bones, seen, taken = rig.data.bones, posing.added(rig), {bone.name for bone in rig.data.bones}
    new, joined, under, shorter, marks, sets = [], set(), {}, {}, {}, {posing.CONTROLS: [], posing.WORKINGS: []}

    def fresh(name: str, whose: str, shown: bool = False) -> str:
        """A free name for one that's added, marked as what it's for."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        marks[name] = whose
        sets[posing.CONTROLS if shown else posing.WORKINGS].append(name)
        return name
    for whose in lack:
        k = posing.tails(rig, seen)[whose]
        links, joint = [bones[control] for control, _ in k["fk"]], bones[seen[0][whose]["fk joint"]]
        first, inside = links[0], joint.parent.name if joint.parent else None
        along, up = first.matrix_local.to_3x3().col[1].copy(), bones[k["bend"][0]].matrix_local.to_3x3().col[0].copy()
        aside = along.cross(up)   # (turned about its X, the tail goes up)
        place = posing._frame(first.head_local.copy(), along, aside if aside.length > 0.1 else first.matrix_local.to_3x3().col[0].copy())
        curl = fresh(CALLED.format(whose), f"{whose}|curl", True)
        new += [(curl, inside, place, first.length, False), (fresh(f"{curl} (bend)", f"{whose}|bend"), inside, place, first.length * 0.5, False)]
        under[joint.name] = fresh(f"{first.name} (turn)", f"{whose}|turn 0")
        new.append((under[joint.name], inside, first.matrix_local.copy(), first.length * 0.3, False))
        for n, (before, link) in enumerate(zip(links, links[1:]), 1):   # (the one before ends a little sooner, and this is what's left of it)
            little = posing._short(before.length)
            shorter[before.name] = before.length - little
            turn = under[link.name] = fresh(f"{link.name} (turn)", f"{whose}|turn {n}")
            new.append((turn, before.name, link.matrix_local @ Matrix.Translation((0, -little, 0)), little, False))
            joined |= {turn, link.name}
    grow(context, rig, new, joined, under, shorter)
    posing._marked(rig, sets, marks)
    for whose in lack:
        _set(rig, whose, posing.added(rig))
    rig.update_tag()
    context.view_layer.update()


def _off(context, rig, whose: str) -> None:
    """Take away what there is of this on a tail. What was in it is in what that was in."""
    gone = {bone.name for bone in rig.data.bones if (mark := str(bone.get(posing.PART) or "").partition("|"))[0] == whose and (mark[2] in ("curl", "bend") or mark[2].startswith("turn "))}
    under = {}
    for bone in rig.data.bones:
        above = bone.parent
        while above is not None and above.name in gone:
            above = above.parent
        if bone.name not in gone and bone.parent is not None and bone.parent.name in gone and above is not None:
            under[bone.name] = above.name
    if under:
        grow(context, rig, [], (), under)
    posing._clear(context, rig, lambda its, part: its == whose and (part in ("curl", "bend") or part.startswith("turn ")))


def _set(rig, whose: str, seen: tuple) -> None:
    """What curls a tail, and how that looks."""
    pose, there, k = rig.pose.bones, seen[0][whose], posing.tails(rig, seen)[whose]
    curl, bend, many = pose[there["curl"]], pose[there["bend"]], len(k["fk"])

    def turns_as(bone, other, much: float) -> None:
        """Have a bone turn as another does, whichever way each rests, whatever turn of its own it has."""
        made = bone.constraints.new("COPY_ROTATION")
        made.name, made.target, made.subtarget, made.influence, made.owner_space, made.target_space = posing.TAKES, rig, other.name, much, "LOCAL", "LOCAL_OWNER_ORIENT"
    turns_as(bend, curl, min(TWICE / many, 1.0))
    for n in range(many):
        turn = pose[there[f"turn {n}"]]
        turns_as(turn, bend, 1.0)
        turn.ik_stiffness_x = turn.ik_stiffness_y = turn.ik_stiffness_z = 0.99   # (for Auto IK, that leaves it at what it's turned by)
    whole = sum(rig.data.bones[control].length for control, _ in k["fk"])
    curl.rotation_mode, curl.lock_location, curl.lock_scale = "XYZ", (True, True, True), (True, True, True)
    posing._round(curl, "curl", whole * 0.25, None)
    show(rig, whose)


def off(context, rig, limbs) -> None:
    """Nothing of it is an arm's or a leg's."""


def show(rig, limb: str) -> None:
    """Its curl shows while its joined bones do."""
    k = posing.tails(rig).get(limb)
    if k and k["curl"]:
        posing._hide(rig, k["curl"], posing.way_of(rig, k) != "FK")


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """A tail's joined bones are turned after it's curled: nothing more has to be."""
    return [], []


def forget(rig) -> None:
    """Nothing of it is left but its bones."""
