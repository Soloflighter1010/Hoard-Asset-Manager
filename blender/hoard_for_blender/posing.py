"""Controls to pose an avatar: move a hand or a foot, and its arm or leg follows (IK), or turn each of its own bones (FK); and turn its body
from joint to joint, hips to head, or move its chest, and its back bends. A tail's tip can be moved as a hand can.

Everything the avatar has stays as it is: its bones, their names, and what its meshes are on. For each arm and leg, two bones that don't show go
exactly from joint to joint and are bent by Blender's IK; the avatar's own only turn as those do, whichever way they point themselves. How far
they do is IK on the hand's or the foot's control, so it can be keyframed. Turning a limb from one to the other keeps the pose it's in.
An avatar's own hips, spine, chest, neck and head often end short of each other, or point another way (Unity has no use for where a bone ends).
Their controls are one chain that's joined at every joint, with a line from it to each shoulder and leg; the avatar's own turn as those do, how
far is Follow on the hips', and they're hidden while they do. A ring at the chest bends as many bones that don't show, from the hips up, and the
back's controls take that bend before how you've turned them: so both work at once, and there's nothing to choose.
A tail has as many bones that don't show as it has of its own, joint to joint, and one control at its tip, which goes where what it's on does.
The bones added are marked as Hoard's, so they aren't sent to Unity (sending.py), and Remove takes all of it away.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from math import atan2, cos, pi, radians, sin

import bpy
from mathutils import Matrix, Quaternion, Vector

from .animated import curves
from .assembling import free_name, gather, grow, undone
from .constraining import HELPER, HOLDS
from .contents import LONGEST_NAME
from .shared import dressing

KEPT = "hoard_controls"          # on an armature: {a limb with controls: how far its aim is from its elbow or knee}, as text
PART = "hoard_control"           # on each bone that's added: whose it is, and which: "Left arm|hold" (they can be renamed)
PARTS = ("hold", "aim", "up", "low", "as_up", "as_low")   # a limb's: its two controls, the two that are bent, and what its own two turn as
HUMANS = "hoard_humans"          # on an avatar's armature: {a human bone: its own bone for it}, as text, as Unity has them
SHAPE = "hoard_shape"            # on what a control is drawn as: which it is
IK = "IK"                        # on a hand's or a foot's control: 0 to 1, how far the limb follows it
FOLLOW = "Follow"                # on the hips' control: 0 to 1, how far the body follows its controls
HID = "hoard_hid"                # on what a bone of the body turns as: that bone was hidden for its control
FRONT = "front"                  # in what's KEPT: whether its bones showed in front of its meshes before
MARK = "Hoard IK"                # what each constraint is called
BENDS = "Bent by the chest"      # and those of the back's controls, that take what the ring at the chest does
CONTROLS, WORKINGS = "Pose Controls", "Pose Controls (workings)"   # their bone collections
LEFT, RIGHT, MIDDLE = (1.0, 0.45, 0.25), (0.25, 0.75, 1.0), (1.0, 0.8, 0.2)   # (seen on a dark view and on a light one)
# Each limb: Unity's names for its bones, what its controls are called (never what an avatar's own bone would be), and its colour
LIMBS = {"Left arm": (("LeftUpperArm", "LeftLowerArm", "LeftHand"), "Hand IK.L", "Elbow aim.L", LEFT),
         "Right arm": (("RightUpperArm", "RightLowerArm", "RightHand"), "Hand IK.R", "Elbow aim.R", RIGHT),
         "Left leg": (("LeftUpperLeg", "LeftLowerLeg", "LeftFoot"), "Foot IK.L", "Knee aim.L", LEFT),
         "Right leg": (("RightUpperLeg", "RightLowerLeg", "RightFoot"), "Foot IK.R", "Knee aim.R", RIGHT)}
BODY = "Body"
TRUNK = ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")   # each is in the one before
# What the body's controls are called, and their colour
TORSO = {"Hips": ("Hips FK", MIDDLE), "Spine": ("Spine FK", MIDDLE), "Chest": ("Chest FK", MIDDLE), "UpperChest": ("Upper chest FK", MIDDLE),
         "Neck": ("Neck FK", MIDDLE), "Head": ("Head FK", MIDDLE), "LeftShoulder": ("Shoulder FK.L", LEFT), "RightShoulder": ("Shoulder FK.R", RIGHT)}
BACK = ("Spine", "Chest", "UpperChest")   # those the ring at the chest bends
REACH = "Chest IK"               # what that ring is called
TAIL = "Tail"                    # whose its bones are; a second tail's are "Tail 2"
TIP = "Tail IK"                  # what the control at its tip is called
A_TAIL = re.compile(r"tail(?!or)|しっぽ|尻尾|尾巴|尾|꼬리", re.I)
NO_TAIL = re.compile(r"hair|pony|pig|twin|coat|dress|skirt|shirt|cape|cloth|ribbon|bow|scarf|belt|髪|リボン|머리|치마", re.I)   # (a ponytail, a coat's tails)
TAILS = 12                       # no more of them than this
ASKEW = radians(60)              # what a tail begins with is no part of it when it points this far from the rest: it's what it's on
CURL = radians(0.1)              # a straight tail begins this bent at each joint: Blender's IK can't bend one that's quite straight
BENT = radians(8)                # a limb begins at least this bent as it's worked out, so that a straight one knows which way to bend
PLAIN = radians(1.5)             # bent by more than this, it's plain which way
FOLDED = radians(170)            # and no further than this


# ----------------------------------------------------------------------------- which of its bones they are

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
    return _limbs(*_own(rig))


def body_of(rig) -> dict[str, str]:
    """{one of TORSO: its own bone for it}, for those this armature has. None without its hips, and more of its body in them."""
    return _body(*_own(rig))


def tails_of(rig) -> list[tuple[str, list[str]]]:
    """Each tail this armature has: the bone it begins with, which may only be what it's on, and those that bend, two or more, first to last."""
    bones, out = rig.data.bones, []
    for chain in _tails(*_own(rig)):
        at = [bones[b].head_local for b in chain] + [bones[chain[-1]].tail_local]
        whole = sum((b - a).length for a, b in zip(at, at[1:]))
        ways = [(name, b - a) for name, a, b in zip(chain, at, at[1:]) if (b - a).length > 0.01 * whole]   # (not two joints in one place)
        while len(ways) > 2 and ways[0][1].angle(ways[1][1]) > ASKEW:
            ways.pop(0)
        if len(ways) > 2 and ways[-1][1].angle(ways[-2][1]) > ASKEW:   # (nothing says where a last bone points)
            ways.pop()
        if len(ways) > 1:
            out.append((chain[0], [name for name, _ in ways]))
    return out[:TAILS]


def _own(rig) -> tuple[tuple, str]:
    """An avatar's own bones: (each one's name, what it's in), and which is which, as Unity has them."""
    return tuple((b.name, b.parent.name if b.parent else "") for b in rig.data.bones if HELPER not in b), str(rig.get(HUMANS) or "{}")


def _whose(bones: tuple, kept: str) -> tuple:
    """What finds an armature's human bones: those that could be one, as Unity has them or else by their names; and whether one's in another."""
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
    return known, within


@lru_cache(maxsize=32)
def _body(bones: tuple, kept: str) -> dict:
    """body_of's."""
    known, within = _whose(bones, kept)
    found: dict[str, str] = {}
    for hips in known("Hips"):
        last, those = hips, {"Hips": hips}
        for part in TRUNK[1:]:
            one = next((b for b in known(part) if within(b, last)), None)
            if one:
                last = those[part] = one
        if len(those) > max(len(found), 1):
            found = those
    for shoulder in ("LeftShoulder", "RightShoulder") if found else ():
        one = next((b for b in known(shoulder) if within(b, found["Hips"])), None)
        if one:
            found[shoulder] = one
    return found


@lru_cache(maxsize=32)
def _limbs(bones: tuple, kept: str) -> dict:
    """limbs_of's."""
    known, within = _whose(bones, kept)
    out = {}
    for limb, ((upper, lower, end), *_) in LIMBS.items():
        # (many call a thigh Left leg, and what's below it Left knee)
        found = next(((a, b, c) for a in [*known(upper), *known(lower)] for b in known(lower) if within(b, a) for c in known(end) if within(c, b)), None)
        if found:
            out[limb] = found
    return out


@lru_cache(maxsize=32)
def _tails(bones: tuple, kept: str) -> tuple:
    """The bones of each tail, first to last: those on its hips, not its back, that are called one, and what goes on from them."""
    body, (_, within), inside = _body(bones, kept), _whose(bones, kept), {}
    for name, above in bones:
        inside.setdefault(above, []).append(name)
    human = {*body.values(), *(b for limb in _limbs(bones, kept).values() for b in limb)}
    called = lambda name: bool(A_TAIL.search(name)) and not NO_TAIL.search(name) and name not in human   # noqa: E731

    def longest(name: str) -> list:
        """The longest way on from a bone, by those that are called a tail when there are any."""
        way = [name]
        while inside.get(way[-1]) and len(way) <= len(bones):
            on = [b for b in inside[way[-1]] if b not in human]
            on = [b for b in on if called(b)] or on
            if not on:
                break
            way.append(max(on, key=deep))
        return way

    @lru_cache(maxsize=None)
    def deep(name: str) -> int:
        """How many bones there are below one, one in the other."""
        below, on = 0, inside.get(name, [])
        while on:
            below, on = below + 1, [b for a in on for b in inside.get(a, [])]
        return below
    out, tops = [], [name for name, above in bones if called(name) and not called(above)] if body else []
    tops = [name for name in tops if within(name, body["Hips"]) and not any(within(name, body[part]) for part in TRUNK[1:] if part in body)]
    while tops:
        top = tops.pop(0)
        several = [b for b in inside.get(top, []) if called(b) and deep(b) > 1]
        if len(several) > 1:   # (what many tails are on)
            tops = several + tops
        else:
            out.append(tuple(longest(top)))
    return tuple(out)


def _read(text: str) -> dict:
    """What was kept, or nothing when it can't be read."""
    try:
        found = json.loads(text)
    except ValueError:
        return {}
    return found if isinstance(found, dict) else {}


def kept(rig) -> dict[str, dict]:
    """{a limb: its controls, its own bones, and how far its aim is}, for those that have all of it. By the marks on what was added, and by
    what follows it, so that any of these bones can be renamed."""
    far = _read(str(rig.get(KEPT) or "{}"))
    found, own = _added(rig) if far else ({}, {})
    out = {}
    for limb in LIMBS:
        k = found.get(limb, {})
        bones = [own.get(k.get(part)) for part in ("as_up", "as_low", "hold")]
        if set(k) == set(PARTS) and all(bones) and isinstance(far.get(limb), float):
            out[limb] = {**k, "bones": bones, "far": far[limb]}
    return out


def body(rig) -> dict:
    """The body's controls, as kept() has a limb's: hold (the hips', that has Follow), and {one of TORSO: (its control, what its own bone turns
    as, that bone)} as parts, for those that have all three, lines, and reach (the ring at its chest, or None). Nothing when it has none."""
    found, own = _added(rig) if KEPT in rig else ({}, {})
    k, parts = found.get(BODY, {}), {}
    for part in TORSO:
        control, as_it = k.get(part), k.get(f"as {part}")
        if control and own.get(as_it):
            parts[part] = control, as_it, own[as_it]
    lines = [bone for part, bone in k.items() if part.startswith("line")]
    return {"hold": parts["Hips"][0], "parts": parts, "lines": lines, "reach": k.get("reach")} if "Hips" in parts else {}


def tails(rig) -> dict[str, dict]:
    """{Tail, Tail 2…: its control, those that are bent, what its own bones turn as, and those bones}, for those that have all of it."""
    found, own = _added(rig) if KEPT in rig else ({}, {})
    out = {}
    for whose, k in found.items():
        many = sum(part.startswith("bend ") for part in k)
        bend, as_it = ([k.get(f"{what} {n}") for n in range(many)] for what in ("bend", "as"))
        bones = [own.get(bone) for bone in as_it]
        if whose.startswith(TAIL) and many > 1 and "hold" in k and all(bend) and all(bones):
            out[whose] = {"hold": k["hold"], "bend": bend, "as": as_it, "bones": bones}
    return dict(sorted(out.items(), key=lambda one: (len(one[0]), one[0])))


def lacking(rig) -> bool:
    """Has it controls, but not those for its body or its tail (it was given them before Hoard for Blender 0.12), or its chest (0.13)?"""
    return KEPT in rig and bool(not body(rig) and body_of(rig) or not tails(rig) and tails_of(rig) or _unbent(rig))


def _unbent(rig) -> bool:
    """Has its body controls, and a back, but no ring at its chest to bend it by?"""
    k = body(rig)
    return bool(k) and not k["reach"] and any(part in k["parts"] for part in BACK)


def _added(rig) -> tuple[dict, dict]:
    """({whose: {which of its parts: the bone}} of all that was added, {one of those: the avatar's own bone that turns as it does})."""
    found, own = {}, {}
    for bone in rig.data.bones:
        whose, _, part = str(bone.get(PART) or "").partition("|")
        if part:
            found.setdefault(whose, {}).setdefault(part, bone.name)
    for bone in rig.pose.bones:
        for c in _followed(bone):
            own.setdefault(c.subtarget, bone.name)
    return found, own


def _followed(bone) -> list:
    """What has a bone turn as one of those that were added, and be where it is."""
    return [c for c in bone.constraints if c.type in ("COPY_ROTATION", "COPY_LOCATION") and c.name.startswith(MARK)]


def reachable(rig) -> bool:
    """Can Blender change this armature now? Not while its collection is hidden, or when it isn't in this scene. (Hidden by itself, it can.)"""
    hidden = rig.hide_get()
    try:
        rig.hide_set(False)
    except RuntimeError:
        return False
    seen = rig.visible_get()
    rig.hide_set(hidden)
    return seen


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
    """Give an avatar's body, arms, legs and tail the controls they haven't got, following them, posed as they are. How many it did."""
    every, whole, theirs = limbs_of(rig), {} if body(rig) else body_of(rig), tails_of(rig)
    limbs = {limb: bones for limb, bones in every.items() if limb not in kept(rig)}
    behind = {TAIL + (f" {n}" if n > 1 else ""): bones for n, (_, bones) in enumerate(theirs, 1)} if not tails(rig) else {}
    unbent = _unbent(rig)
    if not limbs and not whole and not behind and not unbent:
        return 0
    if rig.data.users > 1:   # (another avatar has the same: its own are left alone)
        rig.data = rig.data.copy()
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    forward, taken, new, sets, made = _forward(rig, every), {b.name for b in rig.data.bones}, [], {CONTROLS: [], WORKINGS: []}, {}

    def fresh(name: str) -> str:
        """A name that's free in this armature, and is now taken."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        return name
    parts, joined, lines = _chain(rig, whole, every, [top for top, _ in theirs], forward, fresh, new) if whole else ({}, set(), [])
    sets[CONTROLS] += [*(control for control, *_ in parts.values()), *lines]
    sets[WORKINGS] += [as_it for _, as_it, _ in parts.values()]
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
             "far": sum(long) * 0.6}
        place = Matrix.LocRotScale(joints[2], three[2].matrix.to_quaternion(), None)
        new += [(k["hold"], None, place, long[1] * 0.25, False), (k["aim"], None, Matrix.Translation(joints[1] + out * k["far"]), sum(long) * 0.08, False),
                (k["up"], above.name if above else None, upper, (e - s).length, False), (k["low"], k["up"], begins, (w - e).length, False),
                (k["as_up"], k["up"], _rigid(rests @ three[0].matrix), (e - s).length * 0.3, False),
                (k["as_low"], k["low"], begins @ undone(lower) @ _rigid(rests @ three[1].matrix), (w - e).length * 0.3, False)]
        sets[CONTROLS] += [k["hold"], k["aim"]]
        sets[WORKINGS] += [k[part] for part in ("up", "low", "as_up", "as_low")]
        made[limb] = k, (joints[2] - joints[1]) if limb.endswith("arm") else joints[0] - joints[2], long, bend + more
    behind = {whose: _behind(rig, bones, forward, fresh, new, joined) for whose, bones in behind.items()}
    sets[CONTROLS] += [k["hold"] for k in behind.values()]
    sets[WORKINGS] += [bone for k in behind.values() for bone in (*k["bend"], *k["as"])]
    if not made and not parts and not behind and not unbent:
        return 0
    grow(context, rig, new, joined)
    gather(rig, sets)
    rig.data.collections[WORKINGS].is_visible = False
    for limb, (k, along, long, bend) in made.items():
        for part in PARTS:
            bone = rig.data.bones[k[part]]
            bone[HELPER], bone[PART] = True, f"{limb}|{part}"
        _set(rig, limb, k, along, long, bend)
    for whose, k in behind.items():
        for name, part in ((k["hold"], "hold"), *((bone, f"{what} {n}") for what in ("bend", "as") for n, bone in enumerate(k[what]))):
            bone = rig.data.bones[name]
            bone[HELPER], bone[PART] = True, f"{whose}|{part}"
        _set_tail(rig, k)
    for name, which in [*((control, part) for part, (control, *_) in parts.items()), *((as_it, f"as {part}") for part, (_, as_it, _) in parts.items()),
                        *((line, f"line {n}") for n, line in enumerate(lines))]:
        bone = rig.data.bones[name]
        bone[HELPER], bone[PART] = True, f"{BODY}|{which}"
    rig[KEPT] = json.dumps({FRONT: rig.show_in_front, **_read(str(rig.get(KEPT) or "{}")), **{limb: k["far"] for limb, (k, *_) in made.items()}})
    if parts:
        _set_body(rig, parts, lines)
        rig.show_in_front = True   # (they're inside it)
    if _unbent(rig):
        _set_reach(context, rig, forward)
    rig.update_tag()
    context.view_layer.update()
    return len(made) + bool(parts or unbent) + len(behind)


def _behind(rig, bones: list, forward: Vector, fresh, new: list, joined: set) -> dict:
    """A tail's bones that are to be added, put in new as grow() takes them, and those that begin where the one they're in ends in joined. Returns
    what they're called, as tails() has them."""
    pose, many = [rig.pose.bones[b] for b in bones], len(bones)
    above = pose[0].parent
    rests = above.bone.matrix_local @ undone(above.matrix) if above else Matrix()   # from where things are to where they'd rest
    at = [rests @ b.matrix.translation for b in pose]
    last, before = rests.to_3x3() @ pose[-1].matrix.to_3x3() @ Vector((0, pose[-1].length, 0)), at[-1] - at[-2]
    after = [b for b in pose[-1].children if HELPER not in b.bone]
    if after:   # (it ends where the next begins, that points another way)
        nearest = min((rests @ b.matrix.translation - at[-1] for b in after), key=lambda way: way.angle(before, pi))
        last = nearest if nearest.length > 1e-3 * before.length else last
    at.append(at[-1] + last)
    out = rests.to_3x3() @ (_up(rig, forward) - forward)   # (the middle of it goes up and back as its tip comes nearer)
    hold = fresh(TIP)
    k = {"hold": hold, "bend": [fresh(f"{TIP} (bend {n + 1})") for n in range(many)], "as": [fresh(f"{TIP} (as {n + 1})") for n in range(many)], "bones": bones}
    inside = above.name if above else None
    for n, (own, start, end) in enumerate(zip(pose, at, at[1:])):
        along = end - start
        side = next(way for way in (out, rests.to_3x3() @ forward, Vector((0, 0, 1)), Vector((1, 0, 0))) if way.normalized().cross(along.normalized()).length > 0.1)
        new += [(k["bend"][n], k["bend"][n - 1] if n else inside, _frame(start, along, side), along.length, False),
                (k["as"][n], k["bend"][n], _rigid(rests @ own.matrix), along.length * 0.3, False)]
        if n:
            joined.add(k["bend"][n])
    new.append((hold, inside, _frame(at[-1], last, side), sum((b - a).length for a, b in zip(at, at[1:])) * 0.08, False))
    return k


def _up(rig, forward: Vector) -> Vector:
    """Which way is up for an armature, straight across from where its avatar faces."""
    up = undone(rig.matrix_world).to_3x3() @ Vector((0, 0, 1))
    up -= forward * up.dot(forward)
    return up.normalized() if up.length > 1e-9 else forward.orthogonal().normalized()


def _chain(rig, whole: dict, limbs: dict, tails: list, forward: Vector, fresh, new: list) -> tuple[dict, set, list]:
    """The body's bones that are to be added, each from its joint to the next, put in new as grow() takes them. Returns {one of TORSO: (its control,
    what its own bone turns as, that bone)}, those that begin where the one they're in ends, and the lines from the body to its shoulders, legs and tail."""
    pose, trunk = rig.pose.bones, [part for part in TRUNK if part in whole]
    at = {part: pose[bone].matrix.translation.copy() for part, bone in whole.items()}
    tall = (at[trunk[-1]] - at["Hips"]).length or pose[whole["Hips"]].length or 1.0
    up = _way_up(at, trunk, forward)
    above = pose[whole["Hips"]].parent
    rests = above.bone.matrix_local @ undone(above.matrix) if above else Matrix()   # from where things are to where they'd rest
    ends = {part: at[after] for part, after in zip(trunk, trunk[1:])}
    ends[trunk[-1]] = at[trunk[-1]] + _tip(pose[whole[trunk[-1]]], up, tall)
    for side in ("Left", "Right"):
        arm, shoulder = limbs.get(f"{side} arm"), f"{side}Shoulder"
        if shoulder in whole:
            own = pose[whole[shoulder]]
            ends[shoulder] = pose[arm[0]].matrix.translation.copy() if arm else own.matrix @ Vector((0, own.length, 0))
    parts, joined, lines = {}, set(), []
    held_by = lambda bone: next((p for p in reversed(trunk) if _is_in(bone, whole[p])), None)   # noqa: E731
    for part in ends:
        own, along = pose[whole[part]], ends[part] - at[part]
        near = along.length < 0.01 * tall   # (two joints in one place)
        along = up * 0.05 * tall if near else along
        out = next(way for way in ((forward, up) if part.endswith("Shoulder") else (up.cross(forward), forward, up)) if way.cross(along.normalized()).length > 0.1)
        held = held_by(own)
        control, as_it = fresh(TORSO[part][0]), fresh(f"{TORSO[part][0]} (as)")
        inside = parts[held][0] if held else above.name if above else None
        new += [(control, inside, _rigid(rests @ _frame(at[part], along, out)), (rests.to_3x3() @ along).length, False),
                (as_it, control, _rigid(rests @ own.matrix), (rests.to_3x3() @ along).length * 0.3, False)]
        parts[part] = control, as_it, whole[part]
        if held and part in TRUNK and (at[part] - ends[held]).length < 1e-4 * tall and (ends[held] - at[held]).length >= 0.01 * tall:
            joined.add(control)
    to = [(pose[whole.get(limb.replace("arm", "Shoulder").replace(" ", "")) or upper], limb.endswith("leg"), f"Joining line {LIMBS[limb][1][-1]}")
          for limb, (upper, *_) in limbs.items()]
    for bone, low, called in [*to, *((pose[top], True, "Joining line tail") for top in tails)]:   # (each stays with the bone it's drawn from, as what it goes to does)
        held = held_by(bone)
        begins = None if held is None else at[held] if low else ends[held]
        along = bone.matrix.translation - begins if held else Vector()
        if along.length > 0.01 * tall:
            out = next(way for way in (forward, up) if way.cross(along.normalized()).length > 0.1)
            lines.append(fresh(called))
            new.append((lines[-1], parts[held][0], _rigid(rests @ _frame(begins, along, out)), (rests.to_3x3() @ along).length, False))
    return parts, joined, lines


def _set_reach(context, rig, forward: Vector) -> None:
    """Give a body that has controls the ring at its chest, that bends its back: as many bones as its back's controls, resting as they do."""
    k, bones, taken = body(rig), rig.data.bones, {b.name for b in rig.data.bones}
    back = [part for part in BACK if part in k["parts"]]
    controls, names = [k["parts"][part][0] for part in back], []
    for name in (*(f"{REACH} (bend {n + 1})" for n in range(len(back))), REACH):
        names.append(free_name(taken, name, LONGEST_NAME))
        taken.add(names[-1])
    *bend, hold = names
    top = bones[controls[-1]]
    tall = max((bones[k["parts"][next(part for part in reversed(TRUNK) if part in k["parts"])][0]].head_local - bones[k["hold"]].head_local).length, top.length)
    way = top.matrix_local.to_3x3() @ Vector((0, 1, 0))
    new = [(bone, inside, bones[control].matrix_local.copy(), bones[control].length, False) for bone, inside, control in zip(bend, (k["hold"], *bend), controls)]
    new.append((hold, k["hold"], _frame(top.tail_local.copy(), way, forward if forward.cross(way).length > 0.1 else way.orthogonal()), 0.1 * tall, False))
    grow(context, rig, new, {bone for bone, control in zip(bend[1:], controls[1:]) if bones[control].use_connect})
    gather(rig, {CONTROLS: [hold], WORKINGS: bend})
    rig.data.collections[WORKINGS].is_visible = False
    for name, part in ((hold, "reach"), *zip(bend, (f"bend {part}" for part in back))):
        bone = rig.data.bones[name]
        bone[HELPER], bone[PART] = True, f"{BODY}|{part}"
    pose = rig.pose.bones
    ring, those = pose[hold], [pose[name] for name in bend]
    _begun(those, [Quaternion()] * len(those))
    for bone in those:
        bone.ik_stiffness_y = 0.99   # (it hardly twists: that's for its controls)
    solve = those[-1].constraints.new("IK")
    solve.name, solve.target, solve.subtarget, solve.chain_count, solve.use_stretch = MARK, rig, hold, len(those), False
    for control, bone in zip(controls, bend):
        bends = pose[control].constraints.new("COPY_ROTATION")
        bends.name, bends.target, bends.subtarget, bends.mix_mode = BENDS, rig, bone, "BEFORE"
        bends.owner_space = bends.target_space = "LOCAL"
    ring.lock_rotation = ring.lock_scale = (True, True, True)
    ring.lock_rotation_w = True
    size = 0.32 * tall
    ring.custom_shape, ring.use_custom_shape_bone_size, ring.custom_shape_scale_xyz = _shape("ring"), False, (size, size, size)
    ring.custom_shape_rotation_euler = (radians(90), 0, 0)   # (flat round the body)
    ring.custom_shape_transform, ring.custom_shape_translation = pose[controls[-1]], (0, top.length, 0)   # (seen where the chest is, however its back's turned)
    _colour(ring, MIDDLE)
    if hasattr(ring, "custom_shape_wire_width"):   # (Blender 4.2 and newer)
        ring.custom_shape_wire_width = 3.0
    _hide(rig, hold, follows(rig, k) <= 0.5)


def _way_up(at: dict, trunk: list, forward: Vector) -> Vector:
    """Which way is up along the body, straight across from where it faces."""
    up = at[trunk[-1]] - at["Hips"]
    up -= forward * up.dot(forward)
    return up.normalized() if up.length > 1e-9 else forward.orthogonal().normalized()


def _tip(head, up: Vector, tall: float) -> Vector:
    """From where a head (or whatever the body ends in) begins to where it ends: as its own bone has it, when that's somewhere above it."""
    own = head.matrix.to_3x3() @ Vector((0, head.length, 0))
    return own if own.angle(up, pi) < radians(60) and 0.1 * tall < own.length < tall else up * 0.3 * tall


def _is_in(bone, top: str) -> bool:
    """Is a bone somewhere in another?"""
    while bone.parent is not None:
        bone = bone.parent
        if bone.name == top:
            return True
    return False


def _set_body(rig, parts: dict, lines: list) -> None:
    """The body's constraints, and how its controls look. One that's animated already goes on as it is, until you turn them on."""
    pose = rig.pose.bones
    hold = pose[parts["Hips"][0]]
    turned = tuple(f"{pose[own].path_from_id()}.{what}" for *_, own in parts.values() for what in ("rotation", "location"))
    hold[FOLLOW] = 0.0 if any(curve.data_path.startswith(turned) for curve in curves(rig)) else 1.0
    hold.id_properties_ui(FOLLOW).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0)
    for part, (control, as_it, own) in parts.items():
        control = pose[control]
        control.lock_scale = (True, True, True)
        moves = part == "Hips" and not pose[own].bone.use_connect   # (one that's joined to another can't be moved from it)
        control.lock_location = (not moves,) * 3
        for kind in ("COPY_ROTATION", *(("COPY_LOCATION",) if moves else ())):
            _follow(rig, pose[own], as_it, kind, hold, FOLLOW)
        _colour(control, TORSO[part][1])
    for line in lines:   # (only to be seen)
        pose[line].bone.hide_select, pose[line].custom_shape = True, _shape("line")
        _colour(pose[line], MIDDLE)
    _show_body(rig, parts, lines, hold[FOLLOW] > 0.5)


def _show_body(rig, parts: dict, lines: list, following: bool) -> None:
    """Show the body's controls, or its own bones: whichever of them turn it."""
    for line in lines:
        _hide(rig, line, not following)
    for control, as_it, own in parts.values():
        mark = rig.data.bones[as_it]
        if following and not _hidden(rig, own):
            mark[HID] = True
            _hide(rig, own, True)
        elif not following and mark.get(HID):
            del mark[HID]
            _hide(rig, own, False)
        _hide(rig, control, not following)


def _holds_hide(rig, bone: str):
    """What says whether a bone is hidden in Pose Mode: itself, or from Blender 5 on, this armature's own of it."""
    return rig.pose.bones[bone] if "hide" in bpy.types.PoseBone.bl_rna.properties else rig.data.bones[bone]


def _hidden(rig, bone: str) -> bool:
    """Is a bone hidden in Pose Mode?"""
    return _holds_hide(rig, bone).hide


def _hide(rig, bone: str, hidden: bool) -> None:
    """Hide a bone in Pose Mode, or show it."""
    _holds_hide(rig, bone).hide = hidden


def _set(rig, limb: str, k: dict, along: Vector, long: list, bend: float) -> None:
    """One limb's constraints, and how its controls look. One that's animated already, or on a body that is, goes on as it is, until you choose IK."""
    pose = rig.pose.bones
    hold, aim, low = pose[k["hold"]], pose[k["aim"]], pose[k["low"]]
    turned = [f"{pose[bone].path_from_id()}.rotation" for bone in k["bones"]]
    above = pose[k["bones"][0]].parent
    while above is not None:   # (what it's on carries it, and its control wouldn't go along)
        turned.append(f"{above.path_from_id()}.")
        above = above.parent
    hold[IK] = 0.0 if any(curve.data_path.startswith(tuple(turned)) for curve in curves(rig)) else 1.0
    hold.id_properties_ui(IK).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0)
    low.lock_ik_x = low.lock_ik_y = low.use_ik_limit_z = True   # (an elbow and a knee bend one way)
    low.ik_min_z, low.ik_max_z = -bend, max(FOLDED - bend, 0.0)
    solve = low.constraints.new("IK")
    solve.name, solve.target, solve.subtarget, solve.pole_target, solve.pole_subtarget = MARK, rig, k["hold"], rig, k["aim"]
    solve.pole_angle, solve.chain_count, solve.use_stretch = 0.0, 2, False
    for bone, as_it in zip(k["bones"], (k["as_up"], k["as_low"], k["hold"])):
        _follow(rig, pose[bone], as_it, "COPY_ROTATION", hold, IK)
    aim.lock_rotation = aim.lock_scale = hold.lock_scale = (True, True, True)
    aim.lock_rotation_w = True
    flat = Vector((0, 0, 1)).rotation_difference(hold.bone.matrix_local.to_3x3().inverted() @ along)
    for bone, shape, size, turn in ((hold, "ring", long[1] * (0.32 if limb.endswith("arm") else 0.42), flat), (aim, "ball", sum(long) * 0.06, None)):
        bone.custom_shape, bone.use_custom_shape_bone_size, bone.custom_shape_scale_xyz = _shape(shape), False, (size, size, size)
        if turn:
            bone.custom_shape_rotation_euler = turn.to_euler()
        _colour(bone, LIMBS[limb][3])
        if hasattr(bone, "custom_shape_wire_width"):   # (Blender 4.2 and newer)
            bone.custom_shape_wire_width = 3.0


def _set_tail(rig, k: dict) -> None:
    """A tail's constraints, and how its control looks. One that's animated already goes on as it is, until you choose IK."""
    pose = rig.pose.bones
    hold, bend = pose[k["hold"]], [pose[b] for b in k["bend"]]
    turned = tuple(f"{pose[bone].path_from_id()}.rotation" for bone in k["bones"])
    hold[IK] = 0.0 if any(curve.data_path.startswith(turned) for curve in curves(rig)) else 1.0
    hold.id_properties_ui(IK).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0)
    _begun(bend, [Quaternion()] * len(bend))
    for bone in bend:
        bone.ik_stiffness_y = 0.99   # (it hardly twists, but one it has is kept)
    solve = bend[-1].constraints.new("IK")
    solve.name, solve.target, solve.subtarget, solve.chain_count, solve.use_stretch = MARK, rig, k["hold"], len(bend), False
    for bone, as_it in zip(k["bones"], k["as"]):
        _follow(rig, pose[bone], as_it, "COPY_ROTATION", hold, IK)
    hold.lock_rotation = hold.lock_scale = (True, True, True)
    hold.lock_rotation_w = True
    size = sum(bone.length for bone in bend) * 0.08
    hold.custom_shape, hold.use_custom_shape_bone_size, hold.custom_shape_scale_xyz = _shape("ball"), False, (size, size, size)
    _colour(hold, MIDDLE)
    if hasattr(hold, "custom_shape_wire_width"):   # (Blender 4.2 and newer)
        hold.custom_shape_wire_width = 3.0


def _begun(bend: list, turns: list) -> None:
    """What a tail is bent from: each of its bones turned so. A straight one a little, its middle up and back, so that Blender's IK can bend it."""
    ways = [bone.bone.matrix_local.to_quaternion() for bone in bend]
    joints = [((a.inverted() @ b) @ turn @ Vector((0, 1, 0))).angle(Vector((0, 1, 0)), 0.0) for a, b, turn in zip(ways, ways[1:], turns[1:])]
    if max(joints, default=CURL) < CURL:   # (one alone has nothing to bend at)
        turns = [turn @ Quaternion((0, 0, 1), CURL if n else -CURL * (len(bend) - 1) / 2) for n, turn in enumerate(turns)]
    for bone, turn in zip(bend, turns):
        bone.rotation_quaternion = turn


def _follow(rig, own, as_it: str, kind: str, hold, switch: str) -> None:
    """Have one of the avatar's own bones turn as one that was added does (or be where it is), as far as a control's switch says."""
    turns = own.constraints.new(kind)
    turns.name, turns.target, turns.subtarget, turns.owner_space, turns.target_space = MARK, rig, as_it, "POSE", "POSE"
    drive = turns.driver_add("influence").driver
    drive.type = "AVERAGE"
    var = drive.variables.new()
    var.targets[0].id, var.targets[0].data_path = rig, f'{hold.path_from_id()}["{switch}"]'


def _colour(bone, colour: tuple) -> None:
    """The colour a control is drawn in."""
    bone.color.palette = "CUSTOM"
    bone.color.custom.normal, bone.color.custom.select, bone.color.custom.active = colour, [(c + 1) / 2 for c in colour], (1.0, 1.0, 1.0)


def _shape(which: str):
    """What a control is drawn as: a ring, a ball of three, or a line as long as its bone. One of each for the whole file, in none of its scenes."""
    there = next((ob for ob in bpy.data.objects if ob.get(SHAPE) == which and ob.library is None), None)
    if there is not None:
        return there
    many, points, lines = 32, [(0, 0, 0), (0, 1, 0)] if which == "line" else [], [(0, 1)] if which == "line" else []
    for a, b in {"ball": ((0, 1), (1, 2), (0, 2)), "ring": ((0, 1),)}.get(which, ()):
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
    if rig.data.users > 1:   # (a linked duplicate of it keeps its own)
        rig.data = rig.data.copy()
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    held = [bone for bone in rig.pose.bones if _followed(bone)]
    stand = [(bone, bone.matrix.copy()) for bone in held if any(c.influence > 0 for c in _followed(bone))]
    moved = {bone.name for bone, _ in stand if any(c.type == "COPY_LOCATION" for c in _followed(bone))}
    added, own = _added(rig)
    for bone in rig.data.bones:   # (whatever of the body's controls you've deleted since)
        if bone.get(HID) and bone.name in own:
            _hide(rig, own[bone.name], False)
    for bone in held:
        for c in _followed(bone):
            c.driver_remove("influence")
            bone.constraints.remove(c)
    context.view_layer.update()
    _turned(context, stand, moved=moved)
    if BODY in added and _read(str(rig.get(KEPT) or "{}")).get(FRONT) is False:
        rig.show_in_front = False
    _cut(context, rig, {b.name for b in rig.data.bones if PART in b})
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
    """How far a limb follows its control, or the body its own (body()'s), 0 (each bone turns by itself) to 1."""
    return float(rig.pose.bones[k["hold"]].get(FOLLOW if "parts" in k else IK, 0.0))


def turn_body(context, rig, on: bool) -> None:
    """Have the body follow its controls, or have each of its own bones turn by itself, in the pose it's in now; keyframed as turn() is."""
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    k, pose = body(rig), rig.pose.bones
    reach = [pose[k["reach"]]] if k["reach"] else []
    hold, controls, own = pose[k["hold"]], [pose[c] for c, *_ in k["parts"].values()], [pose[b] for *_, b in k["parts"].values()]
    moved = {bone.name for bone in (hold, own[0]) if not own[0].bone.use_connect}
    keyed = _keyed(context, rig, (hold, f'["{FOLLOW}"]'), [*((b, "location") for b in reach), *((b, what) for b in (*controls, *own) for what in ((_way(b), "location") if b.name in moved else (_way(b),)))])
    stand = [b.matrix.copy() for b in own]
    for ring in reach if on else ():   # (its controls are turned as its own bones are, and nothing's left for the ring to bend)
        ring.location = (0, 0, 0)
        if keyed:
            ring.keyframe_insert("location")
    if on:   # (each control as its own bone is, seen from what that one turns as)
        rest = lambda name: rig.data.bones[name].matrix_local.to_quaternion()   # noqa: E731
        turned = [m.to_quaternion() @ rest(as_it).inverted() @ rest(control) for m, (control, as_it, _) in zip(stand, k["parts"].values())]
        _turned(context, [(c, Matrix.LocRotScale(m.translation, q, None)) for c, m, q in zip(controls, stand, turned)], keyed, moved)
    hold[FOLLOW] = float(on)
    if keyed:
        hold.keyframe_insert(f'["{FOLLOW}"]')
    rig.update_tag()
    context.view_layer.update()
    if not on:
        _turned(context, list(zip(own, stand)), keyed, moved)
    _at_once(context, rig, (hold, f'["{FOLLOW}"]'), keyed)
    _show_body(rig, k["parts"], k["lines"] + [ring.name for ring in reach], on)


def _keyed(context, rig, switch: tuple, others: list) -> bool:
    """Is what's about to change to be keyframed, as Blender does it by itself? Then it's kept as it is until the frame before."""
    scene = context.scene
    keyed, now = scene.tool_settings.use_keyframe_insert_auto, scene.frame_current
    if keyed and now > scene.frame_start:
        _until(rig, now - 1, switch, others)
    return keyed


def _at_once(context, rig, switch: tuple, keyed: bool) -> None:
    """A switch that was keyframed goes from one to the other all at once, not little by little from one key to the next."""
    now = context.scene.frame_current
    for curve in curves(rig) if keyed else ():
        if curve.data_path == _path(*switch):
            for key in curve.keyframe_points:
                if key.co.x in (now - 1, now):
                    key.interpolation = "CONSTANT"


def turn(context, rig, limb: str, ik: bool) -> None:
    """Have a limb follow its control, or have each of its bones turn by itself, in the pose it's in now. When Blender keyframes by itself, this
    is too: from this frame on, and as it was until the one before."""
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    pose = rig.pose.bones
    if limb.startswith(TAIL):
        _turn_tail(context, rig, tails(rig)[limb], ik)
        return
    k = kept(rig)[limb]
    three, hold, aim = [pose[b] for b in k["bones"]], pose[k["hold"]], pose[k["aim"]]
    switch, following, turning = (hold, f'["{IK}"]'), [(hold, "location"), (hold, _way(hold)), (aim, "location")], [(b, _way(b)) for b in three]
    keyed = _keyed(context, rig, switch, [*following, *turning])
    stand = [b.matrix.copy() for b in three]
    if ik:
        joints = [m.translation.copy() for m in stand]
        usual = (stand[0].to_3x3() @ (undone(pose[k["as_up"]].bone.matrix_local) @ pose[k["up"]].bone.matrix_local).to_3x3()).col[0]
        out = _outward(joints, Vector(usual).normalized())
        hold.matrix = Matrix.LocRotScale(joints[2], stand[2].to_quaternion(), None)
        aim.matrix = Matrix.Translation(joints[1] + out * k["far"])
    hold[IK] = float(ik)
    if keyed:   # (at once: what's animated goes back to its keys when Blender next works anything out)
        for bone, what in [switch, *(following if ik else ())]:
            bone.keyframe_insert(what)
    rig.update_tag()
    context.view_layer.update()
    if not ik:
        _turned(context, list(zip(three, stand)), keyed)
    _at_once(context, rig, switch, keyed)


def _turn_tail(context, rig, k: dict, ik: bool) -> None:
    """turn(), for a tail."""
    pose = rig.pose.bones
    own, hold, bend = [pose[b] for b in k["bones"]], pose[k["hold"]], [pose[b] for b in k["bend"]]
    switch, following, turning = (hold, f'["{IK}"]'), [(hold, "location"), *((b, _way(b)) for b in bend)], [(b, _way(b)) for b in own]
    keyed = _keyed(context, rig, switch, [*following, *turning])
    stand = [b.matrix.copy() for b in own]
    if ik:   # (it's bent from the shape it's in, so that's the one it keeps)
        rest = lambda bone: bone.bone.matrix_local.to_quaternion()   # noqa: E731
        ways = [m.to_quaternion() @ rest(pose[a]).inverted() @ rest(b) for m, a, b in zip(stand, k["as"], bend)]
        above, big = bend[0].parent, bend[0].parent.matrix.to_scale().x if bend[0].parent else 1.0
        befores = [(above.matrix.to_quaternion(), rest(above)) if above else (Quaternion(), Quaternion()), *zip(ways, map(rest, bend))]
        hold.matrix = Matrix.LocRotScale(stand[-1].translation + ways[-1] @ Vector((0, bend[-1].bone.length * big, 0)), hold.matrix.to_quaternion(), None)
        _begun(bend, [rest(b).inverted() @ there @ is_now.inverted() @ way for b, way, (is_now, there) in zip(bend, ways, befores)])
    hold[IK] = float(ik)
    if keyed:
        for bone, what in [switch, *(following if ik else ())]:
            bone.keyframe_insert(what)
    rig.update_tag()
    context.view_layer.update()
    if not ik:
        _turned(context, list(zip(own, stand)), keyed)
    _at_once(context, rig, switch, keyed)


def _turned(context, stand: list, keyed: bool = False, moved=()) -> None:
    """Each bone turned as it was: [(it, its matrix then)], from the top down, and keyed if need be. Only that: where it is was never the controls',
    but for those that are moved, nor its size."""
    for bone, there in stand:
        at, size = bone.location.copy(), bone.scale.copy()
        bone.matrix = there
        bone.scale = size
        if bone.name not in moved:
            bone.location = at
        if any(c.name.startswith(HOLDS) and not c.mute for c in bone.constraints):   # (one an avatar's own constraint moves on from there)
            context.view_layer.update()
            turn, went = there.to_quaternion(), bone.matrix.copy()
            bone.matrix = Matrix.LocRotScale(2 * there.translation - went.translation, turn @ went.to_quaternion().inverted() @ turn, there.to_scale())
            bone.scale = size
            if bone.name not in moved:
                bone.location = at
        if keyed:
            for what in (_way(bone), "location")[:1 + (bone.name in moved)]:
                bone.keyframe_insert(what)
        context.view_layer.update()


# ----------------------------------------------------------------------------- keyframes

def _way(bone) -> str:
    """What says how a bone is turned."""
    return {"QUATERNION": "rotation_quaternion", "AXIS_ANGLE": "rotation_axis_angle"}.get(bone.rotation_mode, "rotation_euler")


def _path(bone, what: str) -> str:
    """Where something of a bone's is, from its armature."""
    return bone.path_from_id() + (what if what.startswith("[") else f".{what}")


def _until(rig, frame: int, switch: tuple, others: list) -> None:
    """Have what's about to change stay as it is up to a frame: each (a bone, what of it). What has no keys is the same on every frame, and after
    its last key it's the same from there on: a new one would change that."""
    there: dict[str, list] = {}
    for curve in curves(rig):
        there.setdefault(curve.data_path, []).append(curve)
    for bone, what in (switch, *others):
        its = there.get(_path(bone, what), ())
        if not its:
            bone.keyframe_insert(what, frame=frame)
        for curve in its:
            keys = [key.co.x for key in curve.keyframe_points]
            if frame not in keys and ((bone, what) == switch or max(keys, default=frame) < frame):
                curve.keyframe_points.insert(frame, curve.evaluate(frame))
