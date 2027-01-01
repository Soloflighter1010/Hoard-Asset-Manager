"""Controls for what swings by itself in VRChat, and hangs still in Blender: hair, ears, a skirt, a coat's tails, ribbons.

Which bones go together is what the avatar's own PhysBones say (shared/swinging.py), marked on the bones as it's imported, so that it holds when they're
renamed; or the ones you've selected. Each strand gets a control at its base, that curls all of it, and a circle round each of its bones, to turn that one
by itself. They join up, so Blender's Auto IK can pull a strand by its tip; and one you've chosen gets a ball at its tip that stays where you put it.

There can be hundreds of such bones, so what's added is as little as can be: two bones for each, and no drivers. A bone before each circle turns by its part
of the curl, whatever it's turned by itself, so that the circle holds only your own turn, as Blender's Auto IK needs it. The avatar's own bones turn as the two do from where they rest, and are where they always were.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

from mathutils import Matrix, Quaternion, Vector

from . import gripping, posing, sorting, stepping
from .assembling import free_name, grow, undone
from .contents import LONGEST_NAME
from .shared import swinging

STRAND = "hoard_strand"          # on an avatar's own bone: which strand it's in, and where in that: "3|0"
WHOSE = "Strand"                 # whose what's added is: "Strand 3"
CURLED, TURNED = posing.MARK + " (curl)", posing.MARK + " (turn)"   # what has an own bone take a strand's curl, and what you've turned it by
PULLED = "Pulled by its tip"     # and what bends a strand to the ball at its tip
TWICE = 2.0                      # the tip turns this many times as far as the control at the base, as far as its bones can share that
SHORT = 1e-3                     # a strand with two joints nearer to each other than this much of it is left alone
SIDE = re.compile(r"^(.*?)((?:[._ -](?:[lLrR]|left|right|Left|Right|LEFT|RIGHT))?(?:\.\d{3})?)$", re.S)   # (Blender goes by what a name ends with, to paste a pose flipped)


# ----------------------------------------------------------------------------- which they are

def remember(prefab, places: dict) -> None:
    """Mark the bones of each strand of a prefab that's been put together. places: {a node: (its armature, its bone)}. One that's marked already stays as
    it is: an outfit's bones can be the avatar's own."""
    last: dict = {}
    for way in swinging.strands(prefab):
        before, n = None, 0
        for rig, name in [places[node] for node in way if node in places]:
            bone = rig.data.bones[name]
            if STRAND in bone:
                before = None
                continue
            if before is None or bone.parent != before:
                last[rig] = last[rig] + 1 if rig in last else _last(rig) + 1
                n = 0
            bone[STRAND] = f"{last[rig]}|{n}"
            before, n = bone, n + 1


def _last(rig) -> int:
    """The highest number a strand of an armature has."""
    return max((_number(bone[STRAND])[0] for bone in rig.data.bones if STRAND in bone), default=0)


def _number(said) -> tuple[int, int]:
    """Which strand a bone is in, and where."""
    strand, _, n = str(said).partition("|")
    return (int(strand), int(n)) if strand.isdecimal() and n.isdecimal() else (0, 0)


def of(rig) -> dict[int, list[str]]:
    """{its number: its bones, first to last} for each strand that can have controls: not what the body's, a hand's or a tail's own controls turn, nor what
    an avatar's own constraints do."""
    marked = tuple((bone.name, bone.parent.name if bone.parent else "", str(bone[STRAND])) for bone in rig.data.bones if STRAND in bone)
    return {n: list(way) for n, way in _ways(marked, *posing._own(rig), _held(rig, marked), _tails(rig)).items()} if marked else {}


def _tails(rig) -> tuple:
    """The bones of its tails."""
    return tuple(bone for _, tail in posing.tails_of(rig) for bone in tail)


def _held(rig, marked: tuple) -> tuple:
    """Those of them that something else turns already."""
    pose = rig.pose.bones
    return tuple(name for name, *_ in marked if any(not c.mute and not c.name.startswith((CURLED, TURNED)) for c in pose[name].constraints))


@lru_cache(maxsize=16)
def _ways(marked: tuple, bones: tuple, kept: str, held: tuple, tails: tuple) -> dict:
    """of()'s. marked: [(a bone, what it's in, its mark)], and posing._own()'s."""
    known = posing._whose(bones, kept)[0]
    human = {*posing._body(bones, kept).values(), *(bone for limb in posing._limbs(bones, kept).values() for bone in limb), *held,
             *(bone for side in gripping._fingers(bones, kept).values() for finger in side.values() for bone in finger),
             *(known(f"{side}Toes")[0] for side in ("Left", "Right") if known(f"{side}Toes")), *(known(f"{side}Eye")[0] for side in ("Left", "Right") if known(f"{side}Eye"))}
    sorted_, above, out = {}, {name: inside for name, inside, _ in marked}, {}
    for name, _, said in marked:
        sorted_.setdefault(_number(said)[0], []).append((_number(said)[1], name))
    for strand, its in sorted(sorted_.items()):
        way: list[str] = []
        for _, name in sorted(its):
            if name in human or way and above[name] != way[-1]:   # (what comes after that, by itself)
                way = []
            if name not in human:
                way.append(name)
        if way and not set(way) & set(tails):
            out[strand] = way
    return out


def choose(rig) -> list[int]:
    """Make strands of the bones of the avatar's own that are selected: one goes on for as long as there's one in the other. Their numbers."""
    bones, out = rig.data.bones, []
    chosen = [bone for bone in bones if posing.PART not in bone and sorting.chosen(rig, bone.name)]
    names = {bone.name for bone in chosen}
    only = lambda bone: [b.name for b in bone.children if b.name in names]   # noqa: E731
    for first in chosen:
        if first.parent and first.parent.name in names and len(only(first.parent)) == 1:
            continue
        out.append(_last(rig) + 1)
        way = first
        for n in range(len(chosen)):
            way[STRAND] = f"{out[-1]}|{n}"
            if len(only(way)) != 1:
                break
            way = bones[only(way)[0]]
    return out


def controls(rig, seen: tuple | None = None) -> dict[int, dict]:
    """{a strand: its curl, the avatar's own bones, its fk ([what you turn], one for each), turns (what takes the curl before that), and its tip, or None}
    for those that have all of it."""
    found, own = seen or posing.added(rig)
    out = {}
    for whose, one in found.items():
        if not whose.startswith(WHOSE + " ") or "curl" not in one or "bend" not in one:
            continue
        many = sum(part.startswith("turn ") for part in one)
        fk, turns = ([one.get(f"{what} {n}") for n in range(many)] for what in ("fk", "turn"))
        if fk and all(turns) and all(control in own for control in fk):
            out[int(whose.rpartition(" ")[2])] = {"curl": one["curl"], "bones": [own[control] for control in fk], "fk": fk, "turns": turns, "tip": one.get("tip")}
    return out


def lacking(rig, seen: tuple | None = None) -> list[int]:
    """The strands that could have controls, and haven't."""
    there = {bone for one in controls(rig, seen).values() for bone in one["bones"]}
    return [n for n, way in of(rig).items() if not there.issuperset(way)]


# ----------------------------------------------------------------------------- adding them

def add(context, rig, those: list | None = None) -> tuple[int, int]:
    """Give strands their controls: these, or all that have none. They lie as their bones rest, and are turned as those are now, so nothing moves. How
    many it did, and how many it left alone, as they're animated."""
    if rig.data.users > 1:   # (another avatar has the same: its own are left alone)
        rig.data = rig.data.copy()
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    lack, every = lacking(rig), of(rig)
    lack = [n for n in lack if those is None or n in those]
    alone = [n for n in lack if posing._moving(rig, every[n])]
    plans = {n: plan for n in lack if n not in alone for plan in [_plan(rig, every[n])] if plan}
    if not plans:
        return 0, len(alone)
    if posing.KEPT not in rig:
        rig[posing.KEPT] = json.dumps({posing.FRONT: rig.show_in_front})
    posing._clear(context, rig, lambda whose, part: whose in {f"{WHOSE} {n}" for n in plans})   # (what's left of it, when you've deleted some)
    new, joined, marks, sets, taken = [], set(), {}, {posing.CONTROLS: [], posing.WORKINGS: []}, {bone.name for bone in rig.data.bones}

    def fresh(name: str, whose: str, seen: bool = False) -> str:
        """A free name for one that's added, marked as what it's for, that's seen or not."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        marks[name] = whose
        sets[posing.CONTROLS if seen else posing.WORKINGS].append(name)
        return name
    for n, (bones, frames, long) in plans.items():
        whose, above = f"{WHOSE} {n}", rig.data.bones[bones[0]].parent
        inside = top = above.name if above else None
        curl = fresh(_called(bones[0], "curl"), f"{whose}|curl", True)
        new += [(curl, top, frames[0], long[0], False), (fresh(f"{curl} (bend)", f"{whose}|bend"), top, frames[0], long[0] * 0.5, False)]
        for k, (own, place, length) in enumerate(zip(bones, frames, long)):
            control = fresh(_called(own, "FK"), f"{whose}|fk {k}", True)
            turn, little = fresh(f"{control} (turn)", f"{whose}|turn {k}"), posing._short(length)
            last = k + 1 == len(bones)
            new += [(turn, inside, place @ Matrix.Translation((0, -little, 0)) if k else place, little if k else length * 0.3, False),
                    (control, turn, place, length if last else length - posing._short(long[k + 1]), False)]
            joined |= {turn, control} if k else set()
            inside = control
    grow(context, rig, new, joined)
    posing._marked(rig, sets, marks)
    names = {whose: name for name, whose in marks.items()}
    for n, (bones, _, long) in plans.items():
        _set(rig, bones, {part: names[f"{WHOSE} {n}|{part}"] for part in ("curl", "bend", *(f"{what} {k}" for what in ("fk", "turn") for k in range(len(bones))))}, sum(long))
    sorting.add(context, rig)
    there = sorting.parts(rig).get(sorting.STRANDS)
    if there is not None:
        there.is_visible = True
    rig.update_tag()
    context.view_layer.update()
    return len(plans), len(alone)


def _called(own: str, what: str) -> str:
    """What a control for an avatar's own bone is called: as that is, with what it does before the side it ends with."""
    name, side = SIDE.match(own).groups()
    return f"{name} {what}{side}"


def _plan(rig, bones: list) -> tuple | None:
    """Where a strand's controls lie, as it rests: (its bones, a frame at each, how long each is). None for one with two joints in one place."""
    rest = [rig.data.bones[name] for name in bones]
    at = [bone.head_local.copy() for bone in rest]
    last, before = rest[-1].tail_local - at[-1], at[-1] - at[-2] if len(at) > 1 else None
    after = [bone.head_local - at[-1] for bone in rest[-1].children if posing.HELPER not in bone and (bone.head_local - at[-1]).length > 1e-9]
    if after:
        last = min(after, key=lambda way: way.angle(before, 0.0)) if before and before.length > 1e-9 else after[0]
    elif before is not None and before.length > 1e-9 and last.angle(before, 4.0) > posing.ASKEW:   # (nothing says where a last bone points)
        last = before * 0.7
    at.append(at[-1] + last)
    ways = [b - a for a, b in zip(at, at[1:])]
    long = [way.length for way in ways]
    if min(long) < SHORT * sum(long) or sum(long) < 1e-6:
        return None
    on = rest[0].parent
    out, frames, others = at[0] - on.head_local if on else Vector(), [], stepping._ways(rig)
    for start, way in zip(at, ways):
        along = way.normalized()
        off = next((side for side in (out - along * out.dot(along), *(w - along * w.dot(along) for w in others)) if side.length > max(0.15 * out.length, 1e-6)),
                   along.orthogonal())
        frames.append(posing._frame(start, along, along.cross(off)))   # (about its X it turns out from what it's on, or ahead when it goes straight on from that)
    return bones, frames, long


def _set(rig, bones: list, parts: dict, whole: float) -> None:
    """What bends a strand, and how its controls look."""
    pose, many = rig.pose.bones, len(bones)
    curl, bend = pose[parts["curl"]], pose[parts["bend"]]

    def copies(bone, other, name: str, mix: str = "REPLACE"):
        """Have a bone turn as another does, whichever way each of them rests."""
        made = bone.constraints.new("COPY_ROTATION")
        made.name, made.target, made.subtarget, made.mix_mode, made.owner_space, made.target_space = name, rig, other.name, mix, "LOCAL", "LOCAL_OWNER_ORIENT"
        return made
    copies(bend, curl, posing.TAKES).influence = min(TWICE / many, 1.0)
    side = rig.data.bones[curl.name].head_local.dot(_left(rig))
    colour = posing.MIDDLE if abs(side) < 0.1 * whole else posing.LEFT if side > 0 else posing.RIGHT
    for k, own in enumerate(bones):
        turn, link = pose[parts[f"turn {k}"]], pose[parts[f"fk {k}"]]
        copies(turn, bend, posing.TAKES)   # (all of it, in place of any turn of its own: Auto IK writes one on each bone it goes through)
        turn.ik_stiffness_x = turn.ik_stiffness_y = turn.ik_stiffness_z = link.ik_stiffness_y = 0.99
        rests = rig.data.bones[own].matrix_local.to_quaternion().inverted() @ rig.data.bones[link.name].matrix_local.to_quaternion()
        link.rotation_quaternion = rests.inverted() @ pose[own].matrix_basis.to_quaternion() @ rests   # (as it's turned itself: whatever else turns it goes on)
        copies(pose[own], turn, CURLED)
        copies(pose[own], link, TURNED, "AFTER")
        link.lock_location, link.lock_scale = (k == 0,) * 3, (True, True, True)
        posing._colour(link, colour)
        posing._stand_in(rig, own, link.name, True)
    curl.rotation_mode, curl.lock_location, curl.lock_scale = "XYZ", (True, True, True), (True, True, True)
    posing._round(curl, "curl", whole * 0.35, None, colour)


def _left(rig) -> Vector:
    """Which way is its left, as an avatar rests."""
    ahead, up = stepping._ways(rig)
    return up.cross(ahead).normalized()


# ----------------------------------------------------------------------------- a ball at the tip

def tip(context, rig, n: int, on: bool) -> None:
    """Give a strand a ball at its tip that the rest of it follows, or take it away. It stays as it is."""
    one, bones, pose = controls(rig)[n], rig.data.bones, rig.pose.bones
    if bool(one["tip"]) == on:
        return
    context.view_layer.update()
    if on:
        end = pose[one["fk"][-1]]
        place, above = end.matrix @ Matrix.Translation((0, end.length, 0)), bones[one["curl"]].parent
        name = free_name({bone.name for bone in bones}, _called(one["bones"][-1], "tip"), LONGEST_NAME)
        grow(context, rig, [(name, above.name if above else None, posing._rests(pose[above.name] if above else None) @ posing._rigid(place), end.length * 0.4, False)])
        posing._marked(rig, {posing.CONTROLS: [name]}, {name: f"{WHOSE} {n}|tip"})
        pose, links = rig.pose.bones, [rig.pose.bones[link] for link in one["fk"]]
        ball, whole = pose[name], sum(link.length for link in links)
        straight = max((a.matrix.col[1].xyz.angle(b.matrix.col[1].xyz, 0.0) for a, b in zip(links, links[1:])), default=1.0) < posing.CURL
        for k, link in enumerate(links if straight else ()):   # (Blender can't bend one that's quite straight: it begins a little out)
            link.rotation_quaternion = link.rotation_quaternion @ Quaternion((1, 0, 0), posing.CURL if k else -posing.CURL * (len(links) - 1) / 2)
        pulls = links[-1].constraints.new("IK")
        pulls.name, pulls.target, pulls.subtarget, pulls.chain_count, pulls.use_stretch, pulls.iterations = PULLED, rig, name, 2 * len(links) - 1, False, posing.TRIES
        ball.lock_rotation, ball.lock_rotation_w, ball.lock_scale = (True, True, True), True, (True, True, True)
        posing._round(ball, "ball", whole * 0.08, None, tuple(pose[one["curl"]].color.custom.normal))
        sorting.add(context, rig)
    else:
        turned = {link: _local(pose[link]) for link in one["fk"]}
        for c in [c for c in pose[one["fk"][-1]].constraints if c.name.startswith(PULLED)]:
            pose[one["fk"][-1]].constraints.remove(c)
        for link, turn in turned.items():
            _turn(pose[link], turn)
        posing._cut(context, rig, {one["tip"]})
    rig.update_tag()
    context.view_layer.update()


def _local(bone) -> Quaternion:
    """How a bone is turned from where it rests in what it's in, whatever turns it."""
    above = bone.parent
    own = bone.bone.convert_local_to_pose(bone.matrix, bone.bone.matrix_local, **({"parent_matrix": above.matrix, "parent_matrix_local": above.bone.matrix_local} if above else {}), invert=True)
    return own.to_quaternion()


def _turn(bone, turn: Quaternion) -> None:
    """Turn a bone itself so, and leave where it is and its size."""
    bone.matrix_basis = Matrix.LocRotScale(bone.location, turn, bone.scale)


# ----------------------------------------------------------------------------- and without them

def remove(context, rig) -> None:
    """Take the strands' controls away, and leave them in the pose they're in."""
    names = {bone.name for bone in rig.data.bones if str(bone.get(posing.PART) or "").startswith(WHOSE + " ")}
    if not any(posing.PART in bone and bone.name not in names for bone in rig.data.bones):
        posing.remove(context, rig)   # (it has no others)
        return
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    pose = rig.pose.bones
    held = [bone for bone in pose if any(c.name.startswith((CURLED, TURNED)) for c in bone.constraints)]
    turned = [(bone.name, _local(bone)) for bone in held]
    for name, turn in turned:
        bone = pose[name]
        for c in [c for c in bone.constraints if c.name.startswith((CURLED, TURNED))]:
            if c.subtarget not in rig.data.bones or rig.data.bones[c.subtarget].get(posing.HID):
                posing._hide(rig, name, False)
            bone.constraints.remove(c)
        _turn(bone, turn)
    posing._cut(context, rig, names)
    for there in [c for c in getattr(rig.data, "collections_all", rig.data.collections) if c.name == sorting.called(sorting.STRANDS) and not c.bones]:
        rig.data.collections.remove(there)
    rig.update_tag()
    context.view_layer.update()


# ----------------------------------------------------------------------------- finding them

def sorted_by(rig, there: dict) -> dict[str, list[int]]:
    """{the avatar's own bone that some are on, or "": their numbers}. there: controls()'s."""
    out: dict[str, list] = {}
    for n, one in there.items():
        above = rig.data.bones[one["bones"][0]].parent
        out.setdefault(above.name if above else "", []).append(n)
    return out


def strand_of(bone, rig) -> int:
    """The number of the strand a pose bone is a control of; 0 for none."""
    whose = str(bone.bone.get(posing.PART) or "").partition("|")[0] if bone is not None and bone.id_data == rig else ""
    return int(whose.rpartition(" ")[2]) if whose.startswith(WHOSE + " ") else 0
