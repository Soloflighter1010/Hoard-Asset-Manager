"""Controls for an avatar's feet: one at the heel that rolls a foot, and its toes.

Turned one way, a foot goes back on its heel; the other way, its heel comes up over the ball of the foot while the toes stay flat, and then over their
tips. The foot's ring stays where it is, so a step is one thing to turn. Where the heel and the tips are is measured on the avatar's own meshes, and
where the foot bends, it has toes to bend. Each place it can roll on is a bone that doesn't show, one in the other, and the last is where the ankle is
to be: that's what the leg reaches for, instead of the ring itself.
"""
from __future__ import annotations

from math import radians

import numpy as np
from mathutils import Matrix, Vector

from . import fleshing, posing
from .assembling import free_name, grow, undone
from .constraining import HELPER
from .contents import LONGEST_NAME

WORKS = ("heel", "tip", "ball", "ankle")   # what a foot rolls on, one in the other
BREAK = radians(45)              # it rolls this far over the ball of the foot, and from there on over its tips
MOST = radians(90)               # and no further than this, either way
AHEAD = radians(50)              # a toe points no further to the side than this


def toes_of(rig, limb: str, foot: str) -> list[str]:
    """A foot's own toes: the one Unity knows, or those that begin in front of the ankle and point ahead."""
    bones, side = rig.data.bones, limb.split()[0]
    known, within = posing._whose(*posing._own(rig))
    one = next((bone for bone in known(f"{side}Toes") if within(bone, foot)), None)
    if one:
        return [one]
    ahead, up = _ways(rig)
    its = [bone for bone in bones[foot].children if HELPER not in bone]
    begins = [(bone, bone.head_local - bones[foot].head_local) for bone in its]
    far = max(((way + _along(bone)).dot(ahead) for bone, way in begins), default=0.0)
    flat = lambda way: way - up * way.dot(up)   # noqa: E731
    return [bone.name for bone, way in begins if way.dot(ahead) > 0.2 * far > 0 and flat(_along(bone)).length and flat(_along(bone)).angle(ahead) < AHEAD]


def _along(bone) -> Vector:
    """Where a toe points: to what's on it, or as it does itself."""
    on = [b.head_local - bone.head_local for b in bone.children if HELPER not in b]
    return sum(on, Vector()) / len(on) if on else bone.tail_local - bone.head_local


def _ways(rig) -> tuple[Vector, Vector]:
    """Which way is ahead and which is up, as an avatar rests."""
    bones = rig.data.bones
    ahead = posing._facing(rig, {limb: bones[its[0]].head_local for limb, its in posing.limbs_of(rig).items()})
    return ahead, posing._up(rig, ahead)


def _sole(rig, foot: str, toes: list) -> tuple[Vector, Vector, Vector]:
    """Where a foot's heel, its tips and its ball are, as it rests: the first two on the floor, by its meshes; or about there, when it has none."""
    bones = rig.data.bones
    ahead, up = _ways(rig)
    ankle = bones[foot].head_local.copy()
    on = [b.name for toe in toes for b in (bones[toe], *bones[toe].children_recursive) if HELPER not in b]
    ball = sum((bones[toe].head_local for toe in toes), Vector()) / len(toes) if toes else None
    flesh = fleshing.on(rig, [foot, *on])
    points = flesh.of(foot, *on)
    if toes and len(points):   # (it goes the way its toes do, which may not be quite ahead)
        way = ball - ankle
        way -= up * way.dot(up)
        ahead = way.normalized() if way.length > 1e-6 and way.angle(ahead) < AHEAD else ahead
    if len(points) > 3:
        high = points @ np.array(up)
        floor = float(high.min())
        low = points[high < floor + 0.3 * max(ankle.dot(up) - floor, 1e-9)]
        far = low @ np.array(ahead)
        back, front = float(far.min()), float(far.max())
    else:
        ends = max((bones[b].tail_local.dot(ahead) for b in on), default=ankle.dot(ahead) + bones[foot].length)
        floor = min(ankle.dot(up), 0.0) if not toes else ball.dot(up) - 0.3 * abs(ankle.dot(up) - ball.dot(up))
        back, front = ankle.dot(ahead) - 0.3 * (ends - ankle.dot(ahead)), ends
    place = lambda far: ankle + ahead * (far - ankle.dot(ahead)) + up * (floor - ankle.dot(up))   # noqa: E731
    heel, tip = place(back), place(front)
    if ball is not None:
        ball = ankle + ahead * (ball - ankle).dot(ahead) + up * (ball - ankle).dot(up)
    return heel, tip, ball


# ----------------------------------------------------------------------------- adding them

def feet(rig, seen: tuple | None = None, limbs: dict | None = None) -> dict[str, dict]:
    """{a leg: its roll (the control at the heel), WORKS, and its toes' parts: toes (the control that turns them all, or None), flat (what keeps them flat),
    and each: [(what turns one, what that own toe turns as, it)]}, for those that have all of it. limbs: posing.kept()'s."""
    found, own = seen or posing.added(rig)
    out = {}
    for limb in posing.kept(rig, (found, own)) if limbs is None else limbs:
        one = found.get(_whose(limb), {})
        if not limb.endswith("leg") or not all(part in one for part in ("roll", *WORKS)):
            continue
        each = [(one.get(f"toe {n}") or one.get("toes"), one[f"toe as {n}"], own.get(one[f"toe as {n}"])) for n in range(sum(part.startswith("toe as") for part in one))
                if f"toe as {n}" in one]
        if all(all(toe) for toe in each) and (not each or "flat" in one and "toes" in one):
            out[limb] = {"roll": one["roll"], **{part: one[part] for part in WORKS}, "toes": one.get("toes"), "flat": one.get("flat"), "each": each}
    return out


def _whose(limb: str) -> str:
    """Whose a foot's parts are, as they're marked."""
    return f"{limb.split()[0]} foot"


def lacking(rig, seen: tuple, limbs: dict) -> list[str]:
    """The legs with controls whose feet have no heel to roll by. Not those whose toes are animated: they'd lose that."""
    there = feet(rig, seen, limbs)
    return [limb for limb, k in limbs.items() if limb.endswith("leg") and limb not in there and not any(posing._animated(rig, toe) for toe in toes_of(rig, limb, k["bones"][2]))]


def add(context, rig) -> None:
    """Give the feet of every leg that has controls theirs. Nothing moves."""
    lack = lacking(rig, posing.added(rig), posing.kept(rig))
    if not lack:
        return
    stand = {bone.name: bone.matrix.copy() for bone in rig.pose.bones}
    found = posing.added(rig)[0]
    rolled = {limb: rig.pose.bones[found[_whose(limb)]["roll"]].rotation_euler.x for limb in lack if "roll" in found.get(_whose(limb), {})}   # (what's left of it)
    _again(rig, lack)
    posing._clear(context, rig, lambda whose, part: whose in {_whose(limb) for limb in lack})
    limbs, bones, taken = posing.kept(rig), rig.data.bones, {b.name for b in rig.data.bones}
    new, under, marks, sets, soles = [], {}, {}, {posing.CONTROLS: [], posing.WORKINGS: []}, {}

    def fresh(name: str, whose: str, seen: bool = False) -> str:
        """A free name for one that's added, marked as what it's for, that's seen or not."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        marks[name] = whose
        sets[posing.CONTROLS if seen else posing.WORKINGS].append(name)
        return name
    for limb in lack:
        k, side, whose = limbs[limb], limb[0], _whose(limb)
        hold, foot = bones[k["hold"]], bones[k["bones"][2]]
        toes = toes_of(rig, limb, foot.name)
        heel, tip, ball = soles[limb] = _sole(rig, foot.name, toes)
        ahead, up = (tip - heel).normalized(), _ways(rig)[1]
        lies = lambda at: Matrix.Translation(at) @ Matrix((up.cross(ahead), -ahead, up)).transposed().to_4x4()   # noqa: B023, E731  (X to its left, Y back, Z up)
        to, long = hold.matrix_local @ undone(posing._rigid(foot.matrix_local)), (tip - heel).length   # (from where the foot rests to where its ring does)
        roll = fresh(f"Foot roll.{side}", f"{whose}|roll", True)
        new.append((roll, hold.name, posing._rigid(to @ lies(heel)), long * 0.3, False))
        inside = hold.name
        for part, place in zip(WORKS, (lies(heel), lies(tip), lies(ball or tip), None)):
            name = fresh(f"{hold.name} ({part})", f"{whose}|{part}")
            new.append((name, inside, posing._rigid(to @ place) if place is not None else hold.matrix_local.copy(), long * 0.2, False))
            inside = name
        if k["roll"]:   # (what its shin takes its share of a twist from goes with the ankle)
            under[_added_part(rig, limb, "roll")] = inside
        if toes:
            flat = fresh(f"Toes FK.{side} (flat)", f"{whose}|flat")
            every = fresh(f"Toes FK.{side}", f"{whose}|toes", True)
            new += [(flat, foot.name, posing._rigid(lies(ball)), long * 0.2, False), (every, flat, posing._rigid(_forth(lies(ball))), (tip - ball).dot(ahead), False)]
            for n, toe in enumerate(toes):
                over, its = every, bones[toe]
                if len(toes) > 1:
                    along = _along(its)
                    over = fresh(f"Toe FK {n + 1}.{side}", f"{whose}|toe {n}", True)
                    new.append((over, every, posing._frame(its.head_local, along, up.cross(ahead)), along.length, False))
                new.append((fresh(f"{over} (as)", f"{whose}|toe as {n}"), over, posing._rigid(its.matrix_local), its.length * 0.3, False))
    grow(context, rig, new, (), under)
    posing._marked(rig, sets, marks)
    for limb in lack:
        _set(rig, limb, limbs[limb], {whose.partition("|")[2]: name for name, whose in marks.items() if whose.startswith(f"{_whose(limb)}|")}, soles[limb])
    there = feet(rig)
    for limb, turn in rolled.items():
        rig.pose.bones[there[limb]["roll"]].rotation_euler.x = turn
    rig.update_tag()
    context.view_layer.update()
    for limb in lack:
        if "ankle" not in found.get(_whose(limb), {"ankle"}):   # (its leg had nothing to go by: it's back at its ring, and its toes with it)
            show(rig, limb)
            continue
        posing._turned(context, [(rig.pose.bones[control], posing._as_it_is(rig, stand[own], as_it, control)) for control, as_it, own in there[limb]["each"]])
        show(rig, limb)


def off(context, rig, limbs) -> None:
    """Take away all of this on these legs, whose own controls are about to go."""
    posing._clear(context, rig, lambda whose, part: whose in {_whose(limb) for limb in limbs if limb.endswith("leg")})


def _forth(lies: Matrix) -> Matrix:
    """The same place, its Y the other way: along the foot, as its toes point."""
    return lies @ Matrix.Rotation(radians(180), 4, "X")


def _added_part(rig, limb: str, part: str) -> str:
    """One of the bones that were added for a limb."""
    return posing._added(rig)[0][limb][part]


def _again(rig, lack: list) -> None:
    """The legs of feet that lost some of this go by their rings themselves again, until it's all there."""
    for limb, k in posing.kept(rig).items():
        if limb in lack:
            _reaches(rig, k, k["ankle"], k["hold"])


def _reaches(rig, k: dict, before: str | None, now: str) -> None:
    """What a leg reaches for, and its foot turns as. before: what it was, unless that's gone."""
    pose = rig.pose.bones
    for bone in (pose[k["low"]], pose[k["bones"][2]]):
        for c in bone.constraints:
            if c.name.startswith(posing.MARK) and hasattr(c, "subtarget") and (c.subtarget == before or c.subtarget not in rig.data.bones):
                c.subtarget = now


def _set(rig, limb: str, k: dict, parts: dict, sole: tuple) -> None:
    """One foot's constraints, and how its controls look."""
    pose, (heel, tip, ball), colour = rig.pose.bones, sole, posing.LIMBS[limb][3]
    hold, roll, long = pose[k["hold"]], pose[parts["roll"]], (sole[1] - sole[0]).length
    bends = BREAK if ball is not None else 0.0
    posing._bends(rig, pose[parts["heel"]], roll.name, "ROTATION", {"X": ("X", (-MOST, 0.0), (-MOST, 0.0))})
    posing._bends(rig, pose[parts["tip"]], roll.name, "ROTATION", {"X": ("X", (bends, MOST), (0.0, MOST - bends))})
    if bends:
        posing._bends(rig, pose[parts["ball"]], roll.name, "ROTATION", {"X": ("X", (0.0, bends), (0.0, bends))})
    roll.rotation_mode, roll.lock_location, roll.lock_scale, roll.lock_rotation = "XYZ", (True, True, True), (True, True, True), (False, True, True)
    posing._round(roll, "roll", long * 0.55, None, colour)
    _reaches(rig, k, k["hold"], parts["ankle"])
    if "toes" not in parts:
        return
    flat, every = pose[parts["flat"]], pose[parts["toes"]]
    posing._bends(rig, flat, roll.name, "ROTATION", {"X": ("X", (0.0, bends), (0.0, -bends))})
    posing._switched(rig, flat.constraints[-1], hold, posing.IK)
    for name in [every.name, *(name for part, name in parts.items() if part.startswith("toe ") and " as " not in part)]:
        bone = pose[name]
        bone.lock_location, bone.lock_scale = (True, True, True), (True, True, True)
        posing._colour(bone, colour)
    posing._round(every, "toes", (tip - ball).length * 1.25, None, colour)
    for n, toe in enumerate(toes_of(rig, limb, k["bones"][2])):
        posing._follow(rig, pose[toe], parts[f"toe as {n}"], "COPY_ROTATION", hold, posing.FOLLOW)


# ----------------------------------------------------------------------------- as its leg goes from one to the other

def show(rig, limb: str) -> None:
    """Show what a foot can be moved by as its leg is now: its heel on IK, and its toes' controls or its own."""
    k = feet(rig).get(limb)
    if not k:
        return
    way = posing.way_of(rig, posing.kept(rig)[limb])
    posing._hide(rig, k["roll"], way != "IK")
    if k["toes"]:
        posing._hide(rig, k["toes"], way == "OFF")
    for control, as_it, own in k["each"]:
        posing._hide(rig, control, way == "OFF")
        posing._stand_in(rig, own, as_it, way != "OFF")


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """What has to be turned for a foot's toes to stay as they are, once its leg is on IK (True), on FK (False) or off (None): [(a bone, where it's to be)]
    before the leg is turned, and after it."""
    k, pose = feet(rig).get(limb), rig.pose.bones
    if not k or not k["toes"]:
        return [], []
    if ik is None:
        return [], [(pose[own], pose[own].matrix.copy()) for *_, own in k["each"]]
    each = [(pose[control], posing._as_it_is(rig, pose[own].matrix, as_it, control)) for control, as_it, own in k["each"]]
    return [], [*([(pose[k["toes"]], pose[k["toes"]].matrix.copy())] if len(each) > 1 else []), *each]


def forget(rig) -> None:
    """Nothing of it is left but its bones."""
