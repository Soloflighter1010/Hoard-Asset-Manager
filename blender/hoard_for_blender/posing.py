"""Controls to pose an avatar: move a hand or a foot, and its arm or leg follows (IK), or turn each of its own bones (FK); and turn its body
from joint to joint, hips to head, or move its chest, and its back bends. A tail's tip can be moved as a hand can.

Everything the avatar has stays as it is: its bones, their names, and what its meshes are on. For each arm and leg, two bones that are only seen as
lines go exactly from joint to joint and are bent by Blender's IK; the avatar's own only turn as those do, whichever way they point themselves. How
far they do is IK on the hand's or the foot's control, so it can be keyframed. Turning a limb from one to the other keeps the pose it's in.
An avatar's own bones often end short of each other, or point another way (Unity has no use for where a bone ends), so they look apart, and
Blender's Auto IK can't bend one after another. What you turn (FK) is a chain that's joined at every joint: one for each limb and tail, and one from
the hips to the head, with a line from it to each shoulder and leg. The avatar's own turn as those do, how far is Follow on the hand's control, the
foot's, the tip's or the hips', and they're hidden while they follow either. What can't be moved as things are doesn't show, so there's nothing to grab
that does nothing.
A ring at the chest bends as many bones that don't show, from the hips up, and the back takes that bend before how you've turned its controls: so
both work at once, and how far it does is IK on the ring. It can be turned too (turning.py). The head has a ring too, that turns it, and that its neck points to; its neck takes a share
of that turn, and the top of the back leans a little to the ring. The hips have a control that everything on the body goes with, but for hands and feet
that are on IK, and a circle on the floor takes all of it along. A forearm and a shin take a share of how far the hand or the foot is twisted, as in
Unity. Each share is a number on the control, so it can be changed and keyframed.
Auto IK writes on a bone how it's turned in all, so the back's controls can't take the ring's bend themselves: it would come on top of that again. A
very short bone before each does (a joint), and has nothing else on it. One before each bone that begins a chain holds it in its place, so that it can
be pulled too: Auto IK doesn't touch a bone that can't be moved.
A tail has as many bones that are bent as it has of its own, joint to joint, and one control at its tip, which goes where what it's on does.
The bones added are marked as Hoard's, so they aren't sent to Unity (sending.py), and Remove takes all of it away.
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from math import atan2, cos, pi, radians, sin
from time import monotonic

import bpy
from mathutils import Matrix, Quaternion, Vector

from .animated import curves
from .assembling import free_name, gather, grow, undone
from .constraining import HELPER, HOLDS
from .contents import LONGEST_NAME
from .shared import dressing
from .words import say

KEPT = "hoard_controls"          # on an armature: {a limb with controls: how far its aim is from its elbow or knee}, as text
PART = "hoard_control"           # on each bone that's added: whose it is, and which: "Left arm|hold" (they can be renamed)
PARTS = ("hold", "aim", "up", "low", "as_up", "as_low")   # a limb's: its two controls, the two that are bent, and what its own two turn as
HUMANS = "hoard_humans"          # on an avatar's armature: {a human bone: its own bone for it}, as text, as Unity has them
SHAPE = "hoard_shape"            # on what a control is drawn as: which it is
IK = "IK"                        # on a hand's or a foot's control: 0 to 1, how far the limb follows it
TWIST = "Twist Share"            # and how much of the hand's twist its forearm takes, or of the foot's its shin
NECK = "Neck Share"              # on the head's: how much of its turn the neck takes
LEAN = "Chest Lean"              # and how far the top of the back leans to it
AHEAD = "Head Follow"            # and how far it turns with the chest: at 0 it goes on facing where it did
SHRUG = "Shoulder Share"         # and on a hand's: how far its shoulder goes with it
ALONG = "Limb Follow"            # and on the first of a limb's joined bones: how far it turns with the body
SEES, GLANCES = "Eye Follow", "Head Look"   # and on the ball the eyes look at: how far they do, and how far the head turns to it
SHARES = {TWIST: 0.5, NECK: 0.5, LEAN: 0.25, AHEAD: 1.0, SHRUG: 0.5, ALONG: 1.0, SEES: 1.0, GLANCES: 0.0}   # what each is at first
SHIN = 0.25                      # but a shin takes less than a forearm: half of it has a bent knee point sideways
FOLLOW = "Follow"                # on the hips' control: 0 to 1, how far the body follows its controls; and on a limb's, as far as it isn't on IK
HID = "hoard_hid"                # on what an avatar's own bone turns as: that bone was hidden for its control
FRONT = "front"                  # in what's KEPT: whether its bones showed in front of its meshes before
MARK = "Hoard IK"                # what each constraint is called
TURNS = MARK + " (FK)"           # and that of a limb's own bone, that follows what you turn
TAKES = "Takes a share"          # and those of what's added, that take a share of how far a control is turned
BENDS = "Bent by the chest"      # and those of the back's controls, that take what the ring at the chest does
CONTROLS, WORKINGS = "Pose Controls", "Pose Controls (workings)"   # their bone collections
LEFT, RIGHT, MIDDLE = (1.0, 0.3, 0.15), (0.2, 0.55, 1.0), (0.1, 0.95, 0.8)   # (seen on a dark view and on a light one, and on skin, fur and yellow)
WIRE = 5.0                       # how thick a control's lines are drawn, in pixels (Blender 4.2 and newer)
BIGGER = 1.3                     # how much bigger its shapes are than they were before 0.21.0, so that each is easy to see and to pick
# Each limb: Unity's names for its bones, what its controls are called (never what an avatar's own bone would be), and its colour
LIMBS = {"Left arm": (("LeftUpperArm", "LeftLowerArm", "LeftHand"), "Hand IK.L", "Elbow aim.L", LEFT),
         "Right arm": (("RightUpperArm", "RightLowerArm", "RightHand"), "Hand IK.R", "Elbow aim.R", RIGHT),
         "Left leg": (("LeftUpperLeg", "LeftLowerLeg", "LeftFoot"), "Foot IK.L", "Knee aim.L", LEFT),
         "Right leg": (("RightUpperLeg", "RightLowerLeg", "RightFoot"), "Foot IK.R", "Knee aim.R", RIGHT)}
# And what each of its joined bones is called, that you turn (a tail's are numbered)
JOINED = {f"{side} {limb}": tuple(f"{part} FK.{side[0]}" for part in parts)
          for side in ("Left", "Right") for limb, parts in (("arm", ("Upper arm", "Lower arm", "Hand")), ("leg", ("Upper leg", "Lower leg", "Foot")))}
BODY = "Body"
TRUNK = ("Hips", "Spine", "Chest", "UpperChest", "Neck", "Head")   # each is in the one before
# What the body's controls are called, and their colour
TORSO = {"Hips": ("Hips FK", MIDDLE), "Spine": ("Spine FK", MIDDLE), "Chest": ("Chest FK", MIDDLE), "UpperChest": ("Upper chest FK", MIDDLE),
         "Neck": ("Neck FK", MIDDLE), "Head": ("Head FK", MIDDLE), "LeftShoulder": ("Shoulder FK.L", LEFT), "RightShoulder": ("Shoulder FK.R", RIGHT)}
BACK = ("Spine", "Chest", "UpperChest")   # those the ring at the chest bends
REACH, LOOK = "Chest IK", "Head IK"   # what that ring is called, and the head's
SPINE, HEAD = "Back", "Head"     # what of the body can be IK or FK: what the chest's ring bends, and the neck and head
MOVE = "Hips IK"                 # what the control everything goes with is called
ROOT = "Root"                    # and the circle on the floor, that hands and feet on IK go with too
JOINT = 0.002                    # how long a joint is, next to the bone before it
TAIL = "Tail"                    # whose its bones are; a second tail's are "Tail 2"
TIP, TAIL_FK = "Tail IK", "Tail FK {}"   # what the control at its tip is called, and each of its joined bones
A_TAIL = re.compile(r"tail(?!or)|しっぽ|尻尾|尾巴|尾|꼬리", re.I)
NO_TAIL = re.compile(r"hair|pony|pig|twin|coat|dress|skirt|shirt|cape|cloth|ribbon|bow|scarf|belt|髪|リボン|머리|치마", re.I)   # (a ponytail, a coat's tails)
TAILS = 12                       # no more of them than this
ASKEW = radians(60)              # what a tail begins with is no part of it when it points this far from the rest: it's what it's on
CURL = radians(0.1)              # a straight tail begins this bent at each joint: Blender's IK can't bend one that's quite straight
BENT = radians(8)                # a limb begins at least this bent as it's worked out, so that a straight one knows which way to bend
TRIES = 100                      # how many times Blender's IK tries again for a back or a tail (500 if nothing says so, each time anything moves)
STIFF = {"Spine": 0.85, "Chest": 0.7, "UpperChest": 0.55}   # for Auto IK: what's nearer the hips bends less, so that the neck goes first
TOO_FAR = radians(40)            # Unity's own limit for how far an avatar's neck or head turns, whichever way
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


def added(rig) -> tuple[dict, dict]:
    """What was added to an armature, for kept(), body(), head() and tails() to find theirs in. They look for it themselves when they aren't given it,
    which takes a while on an avatar with hundreds of bones."""
    return _added(rig) if KEPT in rig else ({}, {})


def kept(rig, seen: tuple | None = None) -> dict[str, dict]:
    """{a limb: its controls, its own bones, and how far its aim is}, for those that have all of it. By the marks on what was added, and by
    what follows it, so that any of these bones can be renamed. seen: added()'s."""
    far = _read(str(rig.get(KEPT) or "{}"))
    found, own = (seen or added(rig)) if far else ({}, {})
    out = {}
    for limb in LIMBS:
        k = found.get(limb, {})
        ankle = found.get(f"{limb.split()[0]} foot", {}).get("ankle") if limb.endswith("leg") else None   # (stepping.py's, that the ring takes along)
        bones = [own.get(k.get("as_up")), own.get(k.get("as_low")), own.get(ankle) or own.get(k.get("hold"))]
        if bones[1] and not bones[2] and "hold" in k and f"{limb.split()[0]} foot" in found:   # (you've deleted its ankle: its foot is what follows one that's gone)
            lost = [rig.pose.bones[b] for to, b in own.items() if to not in rig.data.bones]
            bones[2] = next((b.name for b in sorted(lost, key=lambda b: len(b.parent_recursive)) if rig.pose.bones[bones[1]] in b.parent_recursive), None)
        if set(PARTS) <= set(k) and all(bones) and isinstance(far.get(limb), float):
            out[limb] = {**{part: k[part] for part in PARTS}, "bend": [k["up"], k["low"]], "as": [k["as_up"], k["as_low"]], "bones": bones, "far": far[limb],
                         "fk": _joined(k, len(bones)), "roll": k.get("roll as"), "ankle": ankle if own.get(ankle) else None}
    return out


def _joined(k: dict, many: int) -> list[tuple[str, str]]:
    """A limb's or a tail's joined bones, by what of it is which: (what you turn, what its own bone turns as) for each of its own. None unless
    it has them all."""
    both = [(k.get(f"fk {n}"), k.get(f"fk as {n}")) for n in range(many)]
    return both if all(one and other for one, other in both) else []


def body(rig, seen: tuple | None = None) -> dict:
    """The body's controls, as kept() has a limb's: hold (the hips', that has Follow), and {one of TORSO: (its control, what its own bone turns
    as, that bone)} as parts, for those that have all three, lines, reach (the ring at its chest, or None), move (what all of it goes with, or
    None), and root (the circle on the floor, or None). Nothing when it has none."""
    found, own = seen or added(rig)
    k, parts = found.get(BODY, {}), {}
    for part in TORSO:
        control, as_it = k.get(part), k.get(f"as {part}")
        if control and own.get(as_it):
            parts[part] = control, as_it, own[as_it]
    lines = [bone for part, bone in k.items() if part.startswith("line")]
    return {"hold": parts["Hips"][0], "parts": parts, "lines": lines, **{part: k.get(part) for part in ("reach", "move", "root")}} if "Hips" in parts else {}


def head(rig, seen: tuple | None = None) -> dict:
    """The head's ring, as tails() has a tail's: what's bent is its neck, if it has one, and what's turned instead (FK) are the body's two controls.
    With them goes (what the ring is in), and lean (what leans to it, or None) with top: the top of the back, as body() has it (None without one); and seen:
    how the ring is turned from there, that the neck takes its share of."""
    seen = seen or added(rig)
    (found, own), parts = seen, body(rig, seen).get("parts", {})
    k = found.get(HEAD, {})
    if "hold" not in k or "Head" not in parts:
        return {}
    those = [part for part in ("Neck", "Head") if part in parts and (part == "Head" or own.get(k.get("as 0")) == parts[part][2] and "bend 0" in k)]
    return {"hold": k["hold"], "bend": [k["bend 0"]] if len(those) > 1 else [], "as": [k["as 0"]] if len(those) > 1 else [],
            "bones": [parts[part][2] for part in those], "fk": [parts[part][:2] for part in those], "goes": k.get("goes"), "lean": k.get("lean"), "seen": k.get("seen"),
            "top": next((parts[part] for part in reversed(BACK) if part in parts), None)}


def tails(rig, seen: tuple | None = None) -> dict[str, dict]:
    """{Tail, Tail 2…: its control, those that are bent, what its own bones turn as, those bones, its joined ones, and what curls those, or None}, for those
    that have all of it."""
    found, own = seen or added(rig)
    out = {}
    for whose, k in found.items():
        many = sum(part.startswith("bend ") for part in k)
        bend, as_it = ([k.get(f"{what} {n}") for n in range(many)] for what in ("bend", "as"))
        bones = [own.get(bone) for bone in as_it]
        if whose.startswith(TAIL) and many > 1 and "hold" in k and all(bend) and all(bones):
            out[whose] = {"hold": k["hold"], "bend": bend, "as": as_it, "bones": bones, "fk": _joined(k, many), "curl": k.get("curl")}
    return dict(sorted(out.items(), key=lambda one: (len(one[0]), one[0])))


def lacking(rig, seen: tuple | None = None) -> bool:
    """Has it controls, but not all it could have? (It was given them by an older Hoard for Blender: those for its body and its tail came in 0.12,
    its chest's in 0.13, its hips', its head's and a limb's joined bones in 0.15, the circle on the floor and what takes a share in 0.16, its
    fingers', its feet's and what its shoulders do in 0.17, a ring that turns and what each goes with in 0.18, and what its eyes look at in 0.19.) Or you've deleted some of a limb's."""
    seen = seen or added(rig)
    had, there = _read(str(rig.get(KEPT) or "{}")), kept(rig, seen)
    return KEPT in rig and bool(any(limb in had and limb not in there for limb in limbs_of(rig)) or not body(rig, seen) and body_of(rig) or not tails(rig, seen) and tails_of(rig) or any(_incomplete(rig, seen).values()))


def shares_of(bone) -> list[str]:
    """Which numbers a control has that say how much of it something takes."""
    return [name for name in SHARES if name in bone] if bone is not None and PART in bone.bone else []


def too_far(rig, k: dict) -> bool:
    """Is a neck or a head bent further than one is, from what it's on? k: head()'s."""
    for bone in [rig.pose.bones[own] for own in k["bones"]]:
        rests, goes = ((bone.bone.parent.matrix_local, bone.parent.matrix) if bone.parent else (Matrix(), Matrix()))
        rest, now = (undone(on) @ at for on, at in ((rests, bone.bone.matrix_local), (goes, bone.matrix)))
        if rest.to_quaternion().rotation_difference(now.to_quaternion()).angle > TOO_FAR:
            return True
    return False


_asked: dict[int, tuple[float, bool]] = {}   # {an armature, as Blender has it in memory: when lacking() was last worked out for it, and what it said}


def lacks(rig, seen: tuple) -> bool:
    """lacking(), worked out once a second at most: a panel asks each time it's drawn, which is all the while you move something."""
    now, (when, said) = monotonic(), _asked.get(rig.as_pointer(), (0.0, False))
    if when == 0.0 or not 0 <= now - when < 1:
        said = lacking(rig, seen)
        _asked.clear()
        _asked[rig.as_pointer()] = now, said
    return said


def alone(top: dict) -> bool:
    """Does the head go by its ring while the body's off as well? One with 0.15's controls does, until it's given the rest. top: head()'s."""
    return bool(top) and not top["goes"]


def _by_itself(rig, k: dict, top: dict) -> bool:
    """Would a head with 0.15's ring lose some of its animation if it went by that only while the body's on? Then it stays as it was. k: body()'s."""
    ring, off = _animated(rig, top["hold"]), follows(rig, k) <= 0.5
    keyed = any(curve.data_path == _path(rig.pose.bones[k["hold"]], f'["{FOLLOW}"]') for curve in curves(rig))
    return ring and off or keyed and (ring or follows(rig, top) > 0)


def _incomplete(rig, seen: tuple | None = None) -> dict:
    """What those that are there lack: reach (a ring to bend the back by, that can be FK), move (a control the hips go with), joints (the body's controls
    that can't be pulled by themselves, or take the ring's bend), look (a ring for the head), chains ({a limb or a tail: what it has} for those
    without joined bones to turn), root (the circle on the floor), goes (what the head's ring is in), lean (what leans to it), and rolls ({a limb:
    what it has} for those whose lower part takes no share of a twist), and beside (what those in _beside() say it lacks of theirs)."""
    seen = seen or added(rig)
    k, bones, there, limbs = body(rig, seen), rig.data.bones, seen[0].get(BODY, {}), kept(rig, seen)
    rolls = {limb: one for limb, one in limbs.items() if not one["roll"]}
    chains = {whose: one for whose, one in {**limbs, **tails(rig, seen)}.items() if not one["fk"]}
    beside = [one for one in _beside() if one.lacking(rig, seen, limbs)]
    if not k:
        return {"chains": chains, "rolls": rolls, "beside": beside}
    apart = lambda part, bone: not bone.use_connect or part in BACK or bone.parent.name == k["hold"]   # noqa: E731
    top = head(rig, seen)
    takes = bool(top) and not (alone(top) and _by_itself(rig, k, top))   # (its ring can have what goes along with it)
    return {"reach": any(part in k["parts"] for part in BACK) and (not k["reach"] or IK not in rig.pose.bones[k["reach"]]),
            "move": not k["move"],
            "joints": [part for part, (control, *_) in k["parts"].items() if part != "Hips" and f"joint {part}" not in there and apart(part, bones[control])],
            "look": "Head" in k["parts"] and not top,
            "chains": chains, "root": not k["root"], "goes": takes and not top["goes"], "lean": takes and bool(top["top"] and top["bend"]) and not top["lean"],
            "rolls": rolls, "beside": beside}


def _beside() -> tuple:
    """What gives an avatar controls that go with these, and what those can do besides: what its hips turn round; its shoulders', its fingers' and its
    feet's; what turns its chest, what its eyes look at, what curls its tail, and what each goes with; what puts its other bones out of the way; and what
    sorts them all. Each has lacking(), add(), off(), steady(), show() and forget()."""
    from . import clearing, gazing, gripping, pivoting, riding, shrugging, sorting, stepping, turning, wagging   # (which have this one)
    return pivoting, shrugging, gripping, stepping, turning, gazing, wagging, riding, clearing, sorting


def _on_the_body() -> tuple:
    """Those of them that go by the body's controls, and not only by a limb's."""
    from . import riding, shrugging
    return shrugging, riding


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
    return _facing(rig, {limb: rig.pose.bones[bones[0]].matrix.translation for limb, bones in limbs.items()})


def _facing(rig, at: dict) -> Vector:
    """_forward's. at: {a limb: where it begins}."""
    back = undone(rig.matrix_world).to_3x3()
    pairs = [at[f"Left {part}"] - at[f"Right {part}"] for part in ("arm", "leg") if f"Left {part}" in at and f"Right {part}" in at]
    left = pairs[0].normalized() if pairs else back @ Vector((1, 0, 0))
    middle = lambda part: [place for limb, place in at.items() if limb.endswith(part)]   # noqa: E731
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
    older = any(_incomplete(rig).values())
    if not limbs and not whole and not behind and not older:
        return 0
    if rig.data.users > 1:   # (another avatar has the same: its own are left alone)
        rig.data = rig.data.copy()
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    _tidy(context, rig, limbs, whole, {bone for its in behind.values() for bone in its})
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
    if not made and not parts and not behind and not older:
        return 0
    if new:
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
    rig.update_tag()
    context.view_layer.update()
    _complete(context, rig, forward)
    _ground(context, rig)
    _share(context, rig)
    for beside in _beside():
        beside.add(context, rig)
    _feel(rig)
    _asked.clear()
    rig.update_tag()
    context.view_layer.update()
    return len(made) + bool(parts or older) + len(behind)


def _tidy(context, rig, limbs: dict, whole: dict, behind: set) -> None:
    """Take away what's left of controls that you've deleted some of, and all that goes with them, before their limbs, body or tail get new ones. The
    avatar stays in its pose. limbs: limbs_of()'s, of those. whole: body_of()'s, if it's that. behind: the tails' own bones, if it's those."""
    (found, _), pose = added(rig), rig.pose.bones
    those = {whose for whose in found if whose in limbs or whole and whose in (BODY, HEAD) or behind and whose.startswith(TAIL)}
    if not those:
        return
    stand = {bone.name: bone.matrix.copy() for bone in pose if any(c.influence > 0 and c.subtarget in rig.data.bones for c in _followed(bone))}   # (one that
    #   follows nothing any more is where the avatar itself is, which is no pose to keep)
    shoulders = [control for part, (control, *_) in body(rig).get("parts", {}).items() if part.endswith("Shoulder")]   # (they go with their hands)
    gone = {bone for whose in those for bone in found[whose].values()}
    left = [bone.name for bone in rig.data.bones if PART in bone and bone.name not in gone and bone.parent and bone.parent.name in gone]   # (a ring on the circle)
    were = {name: pose[name].matrix.copy() for name in (*shoulders, *left)}
    for one in _beside():
        one.off(context, rig, LIMBS if whole and one in _on_the_body() else limbs)
    _clear(context, rig, lambda whose, part: whose in those)
    pose = rig.pose.bones   # (by their names: those from before may be gone)
    for bone in [pose[name] for name in {*behind, *whole.values(), *(name for its in limbs.values() for name in its)}]:
        for c in [c for c in _followed(bone) if c.subtarget not in rig.data.bones]:
            c.driver_remove("influence")
            bone.constraints.remove(c)
            _hide(rig, bone.name, False)
    context.view_layer.update()
    for name in [name for name in were if name in pose]:
        pose[name].matrix = were[name]
        context.view_layer.update()
    _turned(context, [(pose[name], there) for name, there in stand.items() if not _followed(pose[name])], moved={whole.get("Hips")})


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
    new.append((hold, inside, _frame(at[-1], last, last.cross(side)), sum((b - a).length for a, b in zip(at, at[1:])) * 0.08, False))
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


def _complete(context, rig, forward: Vector) -> None:
    """Give those that are there what they lack (_incomplete says what). All of it lies as things are now, so nothing moves."""
    lack = _incomplete(rig)
    chains, loose = lack["chains"], lack.get("reach") and not body(rig)["reach"]
    _clear(context, rig, lambda whose, part: whose in chains and part.startswith("fk ") or whose == HEAD and lack.get("look")
           or whose == BODY and part.startswith("bend ") and loose)
    k, bones, there = body(rig), rig.data.bones, _added(rig)[0].get(BODY, {})
    taken, new, joined, under, shorter, sets, marks = {b.name for b in bones}, [], set(), {}, {}, {CONTROLS: [], WORKINGS: []}, {}

    def fresh(name: str, whose: str, seen: bool = False) -> str:
        """A free name for one that's added, marked as what it's for, that's seen or not."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        marks[name] = whose
        sets[CONTROLS if seen else WORKINGS].append(name)
        return name
    if loose:
        _ring(rig, k, forward, fresh, new, joined)
    if lack.get("move"):
        hips = bones[k["hold"]]
        under[hips.name] = fresh(MOVE, f"{BODY}|move", True)
        new.append((under[hips.name], hips.parent.name if hips.parent else None, hips.matrix_local.copy(), hips.length, False))
    for part in lack.get("joints", ()):
        control = bones[k["parts"][part][0]]
        before = control.parent
        if part in BACK and control.use_connect and before.name != k["hold"]:   # (the one before ends a little sooner, and what's left of it is the joint)
            long = _short(before.length)
            shorter[before.name] = before.length - long
            lies, inside = before.matrix_local @ Matrix.Translation((0, before.length - long, 0)), before.name
        else:   # (a chain begins here, at the hips too: Auto IK would turn those with the back, and not move them)
            long, inside = _short(control.length), before.name
            if part in BACK:   # (the ring turns one that isn't in the chain)
                inside = fresh(f"{control.name} (turn)", f"{BODY}|turn {part}")
                new.append((inside, before.name, control.matrix_local.copy(), control.length * 0.3, False))
            lies = control.matrix_local @ Matrix.Translation((0, -long, 0))
        joint = under[control.name] = fresh(f"{control.name} (joint)", f"{BODY}|joint {part}")
        new.append((joint, inside, lies, long, False))
        joined |= {control.name, *([joint] if inside in shorter else [])}
    if lack.get("look"):
        _neck(rig, k, fresh, new)
    for whose, one in chains.items():
        _links(rig, whose, one, fresh, new, joined)
    if new:
        grow(context, rig, new, joined, under, shorter)
        gather(rig, sets)
        rig.data.collections[WORKINGS].is_visible = False
        for name, whose in marks.items():
            bone = rig.data.bones[name]
            bone[HELPER], bone[PART] = True, whose
    for name, whose in marks.items():   # (a joint only holds what's on it)
        if "joint" in whose:
            bone = rig.pose.bones[name]
            bone.lock_ik_x = bone.lock_ik_y = bone.lock_ik_z = True
    if lack.get("reach"):
        _set_ring(rig)
    if lack.get("reach") or lack.get("joints"):
        _set_joints(rig)
    if lack.get("move"):
        _set_move(rig)
    if lack.get("look"):
        _set_neck(rig, marks)
    every = {**kept(rig), **tails(rig)}
    for whose in chains:
        _set_links(rig, whose, every[whose])
    if k:
        _show_body(rig)


def _rests(bone) -> Matrix:
    """From where something is to where it would rest if it were in a bone, for it to be there as that bone is now. Nothing moves it in none."""
    return bone.bone.matrix_local @ undone(bone.matrix) if bone else Matrix()


def _plain(bone) -> Matrix:
    """Where a bone would be with nothing done to it itself: where what it's in takes it."""
    return bone.parent.matrix @ undone(bone.parent.bone.matrix_local) @ bone.bone.matrix_local if bone.parent else bone.bone.matrix_local.copy()


def _animated(rig, bone: str) -> bool:
    """Has anything of a bone keyframes?"""
    return any(curve.data_path.startswith(rig.pose.bones[bone].path_from_id()) for curve in curves(rig))


def _marked(rig, sets: dict, marks: dict) -> None:
    """Put bones that were just added in their collections, and say on each what it's for: {its name: whose, and which}."""
    gather(rig, sets)
    rig.data.collections[WORKINGS].is_visible = False
    for name, whose in marks.items():
        bone = rig.data.bones[name]
        bone[HELPER], bone[PART] = True, whose


def _ground(context, rig) -> None:
    """Give a body that has none the circle on the floor, that its hips' control goes with, and those of its hands and feet. None of them moves. Hands
    and feet stay out of it where what the hips are in is animated: they never went along with that."""
    k = body(rig)
    if not k or k["root"] or not k["move"]:
        return
    _on_the_body()[1].off(context, rig, LIMBS)   # (its hands and feet may have gone with one you've deleted)
    pose, bones = rig.pose.bones, rig.data.bones
    move, limbs = pose[k["move"]], kept(rig)
    above, hips = move.parent, move.bone.matrix_local.translation
    rests, over, free = _rests(above), above, True
    while over is not None:
        over, free = over.parent, free and not _animated(rig, over.name)
    forward = _facing(rig, {limb: bones[one["bend"][0]].head_local for limb, one in limbs.items()})
    up = _up(rig, forward)
    soles = [(rests @ bones[one["hold"]].head_local).dot(up) for limb, one in limbs.items() if limb.endswith("leg")]
    ankles = min(soles) if soles else hips.dot(up) - _tall(rig, k)
    tall = max(hips.dot(up) - ankles, 1e-6)
    floor = 0.0 if 0 <= ankles < 0.4 * tall else ankles   # (an avatar's armature begins on the floor it stands on)
    name = free_name({b.name for b in bones}, ROOT, LONGEST_NAME)
    place = _frame(hips - up * (hips.dot(up) - floor), forward, forward.cross(up))   # (its Z is up)
    goes = [one[part] for one in limbs.values() for part in ("hold", "aim")] if free else []
    grow(context, rig, [(name, above.name if above else None, place, tall * 0.25, False)], (), {bone: name for bone in (move.name, *goes)},
         lies={bone: rests @ bones[bone].matrix_local for bone in goes})
    _marked(rig, {CONTROLS: [name]}, {name: f"{BODY}|root"})
    root = rig.pose.bones[name]
    root.lock_scale = (True, True, True)
    _round(root, "floor", 0.55 * tall, None)
    _show_body(rig)


def _share(context, rig) -> None:
    """Give a forearm and a shin their share of a twist, and the head's ring what it's in and what leans to it, where they have none. What's posed stays
    so; where a control is animated already, nothing takes a share until you say so."""
    lack = _incomplete(rig)
    k, top, pose, bones = body(rig), head(rig), rig.pose.bones, rig.data.bones
    taken, new, under, lies, marks, sets = {b.name for b in bones}, [], {}, {}, {}, {WORKINGS: []}

    def fresh(name: str, whose: str) -> str:
        """A free name for one that's added, marked as what it's for."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        marks[name] = whose
        sets[WORKINGS].append(name)
        return name
    lowers = {}   # {a limb: where its own forearm or shin is now}
    for limb, one in lack["rolls"].items():
        hold, lower, own, lowers[limb] = bones[one["hold"]], *_untwisted(rig, one), pose[one["bones"][1]].matrix.copy()
        roll, as_it = fresh(f"{hold.name} (twist)", f"{limb}|roll"), fresh(f"{hold.name} (twist as)", f"{limb}|roll as")
        new += [(roll, hold.name, lower, hold.length * 0.5, False), (as_it, roll, own, hold.length * 0.3, False)]
    stand = {bone: _unlooking(rig, bone) for bone in (*top["bones"], *((top["top"][2],) if top["top"] else ()))} if top else {}
    follows_it, moved = bool(top) and follows(rig, k) > 0.5, bool(top) and _animated(rig, top["hold"])
    if lack.get("goes"):
        ring, inside = pose[top["hold"]], pose[top["top"][0]] if top["top"] else pose[top["bones"][0]].parent
        goes = fresh(f"{ring.name} (goes with)", f"{HEAD}|goes")
        under[ring.name] = goes
        lies[ring.name] = _rests(inside) @ _plain(ring) if follows_it or not top["top"] else ring.bone.matrix_local.copy()
        as_floor = bones[k["root"]].matrix_local.to_quaternion() if k["root"] else None   # (so that it can be turned as that is)
        new.append((goes, inside.name if inside else None, Matrix.LocRotScale(lies[ring.name].translation, as_floor, None), ring.bone.length * 0.5, False))
    if lack.get("lean"):
        control, as_it, _ = top["top"]
        there, way = bones[control].matrix_local, (lies.get(top["hold"]) or bones[top["hold"]].matrix_local).translation
        way = way - there.translation
        turned = there.to_3x3().col[1].rotation_difference(way) @ there.to_quaternion()
        lean = fresh(f"{top['hold']} (lean)", f"{HEAD}|lean")
        new.append((lean, control, Matrix.LocRotScale(there.translation, turned, None), way.length, False))
        under[as_it] = lean   # (and so do its shoulders, and the lines to its arms)
        under |= {bone.name: lean for bone in bones[control].children if str(bone.get(PART, "")).startswith((f"{BODY}|line", f"{BODY}|joint Left", f"{BODY}|joint Right"))}
    if not new:
        return
    grow(context, rig, new, (), under, lies=lies)
    _marked(rig, sets, marks)
    pose, limbs, parts = rig.pose.bones, kept(rig), {whose: name for name, whose in marks.items()}
    for limb in lack["rolls"]:
        _set_roll(rig, limb, limbs[limb], pose[parts[f"{limb}|roll"]])
    if lack.get("goes") or lack.get("lean"):
        _set_head(context, rig, moved, stand)
    context.view_layer.update()
    for limb in lack["rolls"]:
        one = limbs[limb]
        if follows(rig, one) > 0.5 and pose[one["hold"]][TWIST]:   # (however its hand's twisted now, its forearm stays as it is)
            _turned(context, [(pose[bone], Matrix.LocRotScale(pose[bone].matrix.translation, lowers[limb].to_quaternion(), None)) for bone in (one["roll"], one["as_low"])])


def _untwisted(rig, one: dict) -> tuple[Matrix, Matrix]:
    """Where a forearm or a shin points, and what its own bone turns as, as they rest with a hand or a foot that isn't twisted: as they are now, when it
    isn't turned yet, or else as they were when it was given its controls. (Not when the avatar wasn't at rest then: now will have to do.)"""
    pose = rig.pose.bones
    hold, low, own = (pose[one[part]] for part in ("hold", "low", "as_low"))
    at, elbow = hold.bone.matrix_local.translation, low.bone.matrix_local.translation
    if hold.matrix_basis.to_quaternion().angle > 1e-3 and abs((at - elbow).length - low.bone.length) < 0.1 * low.bone.length:
        lower = _frame(at, at - elbow, low.bone.matrix_local.to_3x3().col[0])   # (it began a little more bent)
        turn = (lower @ undone(low.bone.matrix_local) @ own.bone.matrix_local).to_quaternion()
    else:
        rests = hold.bone.matrix_local @ undone(hold.matrix)
        lower, turn = Matrix.LocRotScale(at, (rests @ low.matrix).to_quaternion(), None), (rests @ own.matrix).to_quaternion()
    return lower, Matrix.LocRotScale(at, turn, None)


def _shares(hold, shares: dict, none: bool = False) -> None:
    """The numbers on a control that say how much of it something takes: {which: what it is at first}, or 0 for now."""
    tips = {TWIST: say("How much of the twist of the hand or the foot goes up the arm or the leg"), NECK: say("How much of the head's turn the neck takes"),
            LEAN: say("How far the chest leans to where you move the head"), AHEAD: say("At 0 the head goes on facing where it did when the body turns"),
            SHRUG: say("How far the shoulder goes with the hand"), ALONG: say("How far these bones turn with the body. At 0 they go on pointing where they did"),
            SEES: say("How far the eyes look at this. At 0 you turn their own bones"), GLANCES: say("How far the head turns to this as well")}
    for name, much in shares.items():
        hold[name] = 0.0 if none and name not in (AHEAD, ALONG) else much
        hold.id_properties_ui(name).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=much, description=tips[name])


def _set_roll(rig, limb: str, one: dict, roll) -> None:
    """What a forearm or a shin takes its share from: it goes with the hand or the foot, but points along the forearm, so all that's left is the twist."""
    pose = rig.pose.bones
    hold = pose[one["hold"]]
    _shares(hold, {TWIST: SHIN if limb.endswith("leg") else SHARES[TWIST]}, _animated(rig, hold.name))
    points = roll.constraints.new("DAMPED_TRACK")
    points.name, points.target, points.subtarget, points.track_axis = TAKES, rig, one["low"], "TRACK_NEGATIVE_Y"
    _takes(rig, pose[one["as_low"]], one["roll"], ((hold, TWIST),))


def _takes(rig, bone, other: str, much: tuple, local: bool = False, points: tuple = ((0.0, 0.0), (1.0, 1.0))) -> None:
    """One that was added is turned towards another, as much as the numbers on controls say: [(a control, which)]. local: as that one is turned itself."""
    turns = bone.constraints.new("COPY_ROTATION")
    turns.name, turns.target, turns.subtarget = TAKES, rig, other
    turns.owner_space = "LOCAL" if local else "POSE"
    turns.target_space = "LOCAL_OWNER_ORIENT" if local else "POSE"
    turns.mix_mode = "AFTER" if local else "REPLACE"
    _driven(rig, turns, much, points)


def _set_head(context, rig, moved: bool, stand: dict) -> None:
    """What takes a share of the head's ring. moved: the ring's animated already, so nothing does until you say so. stand: {one of its own bones: where
    it has to stay}."""
    k, top, pose = body(rig), head(rig), rig.pose.bones
    hold, whole = pose[top["hold"]], pose[k["hold"]]
    _shares(hold, {name: SHARES[name] for name in (AHEAD, *((NECK,) if top["bend"] else ()), *((LEAN,) if top["lean"] else ()))}, moved)
    for bone in [pose[name] for name in (*top["bend"], top["goes"], top["lean"]) if name]:
        for c in [c for c in bone.constraints if c.name.startswith(TAKES)]:
            c.driver_remove("influence")
            bone.constraints.remove(c)
    if k["root"]:
        _takes(rig, pose[top["goes"]], k["root"], ((hold, AHEAD),), points=((0.0, 1.0), (1.0, 0.0)))
    for bone in top["bend"]:
        _takes(rig, pose[bone], hold.name, ((hold, NECK),), local=True)
    if top["lean"]:
        leans = pose[top["lean"]].constraints.new("DAMPED_TRACK")
        leans.name, leans.target, leans.subtarget, leans.track_axis = TAKES, rig, hold.name, "TRACK_Y"
        _driven(rig, leans, ((hold, LEAN), (hold, IK)))
    for own in top["bones"]:   # (with the body off, its own neck and head turn by themselves too)
        for c in pose[own].constraints:
            if c.name.startswith(MARK) and c.subtarget in {hold.name, *top["as"]}:
                _driven(rig, c, ((hold, IK), (whole, FOLLOW)))
    _look(rig)
    rig.update_tag()
    context.view_layer.update()
    if follows(rig, k) <= 0.5:
        _turned(context, [(pose[own], stand[own]) for own in top["bones"]])
    elif follows(rig, top) > 0.5 and not moved:
        _fit_head(context, rig, stand)
    _show_body(rig)


def _feel(rig) -> None:
    """How what's moved answers: Blender's IK gives up sooner on a long chain, so that it's quick; and with Auto IK, what's nearest what you pull bends
    the most."""
    k, pose = body(rig), rig.pose.bones
    for c in [c for bone in pose if PART in bone.bone for c in bone.constraints if c.type == "IK"]:
        c.iterations = TRIES
    stiff = {control: STIFF.get(part, 0.0) for part, (control, *_) in k.get("parts", {}).items()}
    for one in (*kept(rig).values(), *tails(rig).values()):
        links = [control for control, _ in one["fk"]]
        stiff |= {control: 0.3 * (not n) if "aim" in one else 0.6 * (1 - n / (len(links) - 1)) for n, control in enumerate(links)}
    for control, much in stiff.items():
        bone = pose[control]
        bone.ik_stiffness_x = bone.ik_stiffness_y = bone.ik_stiffness_z = much
        bone.ik_stretch = 0.0


def _look(rig) -> None:
    """How the head's ring looks: round the top of the head, where it goes itself, so that it stays under your mouse. Tilted a little, to be seen from in
    front as well."""
    k, top, pose = body(rig), head(rig), rig.pose.bones
    hold, (control, as_it, _), tall = pose[top["hold"]], k["parts"]["Head"], _tall(rig, k)
    rest = lambda name: rig.data.bones[name].matrix_local.to_quaternion()   # noqa: E731
    up = rest(as_it).inverted() @ (rest(control) @ Vector((0, 1, 0)))
    tilt = Quaternion(up.orthogonal(), 0.0)
    if k["root"]:   # (its back a little lower)
        side = rest(hold.name).inverted() @ (rest(k["root"]) @ Vector((1, 0, 0)))
        tilt = Quaternion(side, radians(10))
    _round(hold, "ring", 0.4 * tall, (tilt @ Vector((0, 0, 1)).rotation_difference(up)).to_euler())
    hold.custom_shape_transform, hold.custom_shape_translation = None, up * 0.42 * tall


def _fit_head(context, rig, stand: dict, keyed: bool = False) -> None:
    """The head's ring, its neck, and the control at the top of the back, for its own bones to stay where they are: stand, {one of its own bones: that}."""
    k, pose = head(rig), rig.pose.bones
    hold, rest = pose[k["hold"]], lambda bone: bone.bone.matrix_local.to_quaternion()   # noqa: E731
    bend, (neck, face) = [pose[b] for b in k["bend"]], ([None] + [stand[own] for own in k["bones"]])[-2:]
    ring, way, much = face.translation, None, float(hold.get(NECK, 0.0))

    def put(bone, matrix: Matrix, *what: str) -> None:
        """Put a control there, and keyframe it at once: what's animated goes back to its keys when Blender next works anything out."""
        at = bone.location.copy()
        bone.matrix = matrix
        if "location" not in what:
            bone.location = at
        for one in (_way(bone), *what) if keyed else ():
            bone.keyframe_insert(one)
        context.view_layer.update()
    for _ in range(3 if k["lean"] else 1):   # (how far it leans changes how the ring is turned in what it's in, a little)
        put(hold, Matrix.LocRotScale(ring, face.to_quaternion(), None), "location")
        for bone in bend:   # (it points from where the neck begins to the ring, and takes its share of the ring's turn after that)
            turned = _plain(pose[k["seen"]]).to_quaternion().inverted() @ hold.matrix.to_quaternion() if k["seen"] else hold.matrix_basis.to_quaternion()
            turn = rest(bone).inverted() @ rest(hold) @ turned @ rest(hold).inverted() @ rest(bone)
            way = _as_it_is(rig, neck, k["as"][0], bone.name).to_quaternion() @ Quaternion().slerp(turn, much).inverted()
            ring = neck.translation + way @ Vector((0, bone.bone.length * (bone.parent.matrix.to_scale().x if bone.parent else 1.0), 0))
        if k["lean"]:
            put(pose[k["top"][0]], _leant(rig, k, stand, ring))
    put(hold, Matrix.LocRotScale(ring, face.to_quaternion(), None), "location")
    for bone in bend:
        put(bone, Matrix.LocRotScale(neck.translation, way, None))
    for as_it in [pose[b] for b in k["as"]]:
        put(as_it, Matrix.LocRotScale(as_it.matrix.translation, neck.to_quaternion(), None))


def _leant(rig, k: dict, stand: dict, ring: Vector) -> Matrix:
    """Where the control at the top of the back is to be: turned away from the head's ring by as much as what's on it leans to that, so that its own bone
    stays as it stands."""
    (control, as_it, own), lean, much = k["top"], rig.pose.bones[k["lean"]], min(float(rig.pose.bones[k["hold"]].get(LEAN, 0.0)), 0.8)
    there, rest = _as_it_is(rig, stand[own], as_it, control), lambda name: rig.data.bones[name].matrix_local.to_quaternion()   # noqa: E731
    points = (there.to_quaternion() @ rest(control).inverted() @ rest(lean.name)) @ Vector((0, 1, 0))
    to = (ring - there.translation).normalized()
    axis, far = points.cross(to), points.angle(to, 0.0)
    back = Quaternion(axis, -far * much / (1 - much)) if axis.length > 1e-6 else Quaternion()
    return Matrix.LocRotScale(there.translation, back @ there.to_quaternion(), None)


def _short(long: float) -> float:
    """How long the joint at the end of a bone this long is: hardly to be seen, and no shorter than Blender keeps."""
    return min(max(JOINT * long, 2e-5), long / 2)


def _clear(context, rig, those) -> None:
    """Take away what's left of something that you've deleted a part of. those(whose, which of its parts) says whether a bone is of that."""
    gone = {bone.name for bone in rig.data.bones if PART in bone and those(*str(bone[PART]).partition("|")[::2])}
    if not gone:
        return
    for bone in rig.pose.bones:
        for c in [c for c in bone.constraints if getattr(c, "subtarget", "") in gone]:
            if rig.data.bones[c.subtarget].get(HID):
                _hide(rig, bone.name, False)
            c.driver_remove("influence")
            bone.constraints.remove(c)
    _cut(context, rig, gone)
    context.view_layer.update()


def _ring(rig, k: dict, forward: Vector, fresh, new: list, joined: set) -> None:
    """The chest's ring and what it bends, put in new as grow() takes them: as many bones as the back has controls, resting as they do."""
    bones, back = rig.data.bones, [part for part in BACK if part in k["parts"]]
    controls = [bones[k["parts"][part][0]] for part in back]
    bend = [fresh(f"{REACH} (bend {n + 1})", f"{BODY}|bend {part}") for n, part in enumerate(back)]
    met = [_meets(control, after) for control, after in zip(controls, controls[1:])]
    new += [(bone, inside, control.matrix_local.copy(), long or control.length, False) for bone, inside, control, long in zip(bend, (k["hold"], *bend), controls, [*met, 0.0])]
    joined |= {bone for bone, long in zip(bend[1:], met) if long}
    way = controls[-1].matrix_local.to_3x3() @ Vector((0, 1, 0))
    aside = way.cross(forward)   # (its X is to one side, for Blender's Paste Pose Flipped)
    place = _frame(controls[-1].tail_local.copy(), way, aside if aside.length > 0.1 else way.orthogonal())
    new.append((fresh(REACH, f"{BODY}|reach", True), k["hold"], place, 0.1 * _tall(rig, k), False))


def _meets(one, after) -> float:
    """How far it is from where a control begins to where the next does, if it ends there (but for a joint between them); 0 if it doesn't."""
    way = one.matrix_local.to_3x3().transposed() @ (after.head_local - one.head_local)
    return way.y if way.y > 0 and Vector((way.x, way.z)).length < 1e-4 * way.y and abs(way.y - one.length) < 3 * JOINT * way.y else 0.0


def _tall(rig, k: dict) -> float:
    """How far a body's controls reach, hips to head, or as far as the last of its back is long: what its rings are as big as."""
    bones, parts = rig.data.bones, k["parts"]
    top, last = next(part for part in reversed(TRUNK) if part in parts), next((part for part in reversed(BACK) if part in parts), "Hips")
    return max((bones[parts[top][0]].head_local - bones[k["hold"]].head_local).length, bones[parts[last][0]].length)


def _set_ring(rig) -> None:
    """The chest's ring: what bends goes to it, and how it looks. How far the back takes that is IK on it (one added before 0.15 had no such switch:
    always all of it)."""
    k, pose, there = body(rig), rig.pose.bones, _added(rig)[0][BODY]
    ring, bend = pose[k["reach"]], [pose[there[f"bend {part}"]] for part in BACK if part in k["parts"] and f"bend {part}" in there]
    ring[IK] = 1.0
    ring.id_properties_ui(IK).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0)
    if bend and not any(c.type == "IK" for c in bend[-1].constraints):
        _begun(bend, [Quaternion()] * len(bend))
        for bone in bend:
            bone.ik_stiffness_y = 0.99   # (it hardly twists: that's for its controls)
        solve = bend[-1].constraints.new("IK")
        solve.name, solve.target, solve.subtarget, solve.chain_count, solve.use_stretch = MARK, rig, ring.name, len(bend), False
    ring.lock_rotation = ring.lock_scale = (True, True, True)
    ring.lock_rotation_w = True
    _round(ring, "ring", 0.32 * _tall(rig, k), (radians(90), 0, 0))   # (flat round the body)


def _set_joints(rig) -> None:
    """What a ring bends is taken by the joint before each of the back's controls, and none by those themselves (as before 0.15)."""
    k, pose, there = body(rig), rig.pose.bones, _added(rig)[0][BODY]
    for part in BACK:
        bend, joint = there.get(f"bend {part}"), there.get(f"turn {part}") or there.get(f"joint {part}")
        if part not in k["parts"] or not joint:
            continue
        control = pose[k["parts"][part][0]]
        for c in [c for bone in (control, pose[joint]) for c in bone.constraints if c.name.startswith(BENDS)]:
            c.driver_remove("influence")
            (control if c.name in control.constraints else pose[joint]).constraints.remove(c)
        pose[joint].ik_stiffness_x = pose[joint].ik_stiffness_y = pose[joint].ik_stiffness_z = 0.99   # (for Auto IK: _show_body)
        if bend and k["reach"]:
            bends = pose[joint].constraints.new("COPY_ROTATION")
            bends.name, bends.target, bends.subtarget = BENDS, rig, bend
            bends.owner_space, bends.target_space = "LOCAL", "LOCAL_OWNER_ORIENT"   # (the joint lies as the bone before it)
            _switched(rig, bends, pose[k["reach"]], IK)
    for part, (control, *_) in k["parts"].items():
        if pose[control].bone.use_connect:   # (one that's joined can't be moved anyway, and Auto IK leaves alone what's locked)
            pose[control].lock_location = (False, False, False)


def _set_move(rig) -> None:
    """How the control that the whole body goes with looks."""
    k, pose = body(rig), rig.pose.bones
    move, hips = pose[k["move"]], pose[k["hold"]]
    move.lock_location, move.lock_scale = hips.lock_location, (True, True, True)
    _round(move, "square", 0.36 * _tall(rig, k), (radians(90), 0, 0))   # (flat round the hips)
    move.custom_shape_transform = hips


def _round(bone, shape: str, size: float, turn, colour: tuple = MIDDLE) -> None:
    """What a control is drawn as, how big in its armature, and which way round."""
    size *= BIGGER
    bone.custom_shape, bone.use_custom_shape_bone_size, bone.custom_shape_scale_xyz = _shape(shape), False, (size, size, size)
    if turn:
        bone.custom_shape_rotation_euler = turn
    _colour(bone, colour)
    _wide(bone)


def _wide(bone) -> None:
    """Its lines drawn thick enough to see. (Blender 4.2 and newer)"""
    if hasattr(bone, "custom_shape_wire_width"):
        bone.custom_shape_wire_width = WIRE


def _neck(rig, k: dict, fresh, new: list) -> None:
    """The head's ring, and the bone in its neck that points to it, put in new as grow() takes them. They're in what the avatar's own neck is in."""
    pose, those = rig.pose.bones, [k["parts"][part] for part in ("Neck", "Head") if part in k["parts"]]
    (control, as_it, own), top = those[0], pose[those[-1][2]]
    above, own, long = pose[own].parent, pose[own], rig.data.bones[control].length
    rests, inside = above.bone.matrix_local @ undone(above.matrix) if above else Matrix(), above.name if above else None
    at = rests @ top.matrix.translation
    if len(those) > 1:
        lies = _rigid(rests @ _as_it_is(rig, own.matrix, as_it, control))
        at = lies @ Vector((0, long, 0))
        bend = fresh(f"{LOOK} (neck)", f"{HEAD}|bend 0", True)
        new += [(bend, inside, lies, long, False), (fresh(f"{LOOK} (as)", f"{HEAD}|as 0"), bend, _rigid(rests @ own.matrix), long * 0.3, False)]
    new.append((fresh(LOOK, f"{HEAD}|hold", True), inside, _rigid(Matrix.Translation(at) @ (rests @ top.matrix).to_3x3().to_4x4()), rig.data.bones[those[-1][0]].length * 0.5, False))


def _set_neck(rig, marks: dict) -> None:
    """The head turns as its ring does, and its neck points to it. Animated already, they go on as they are, until you choose IK."""
    k, pose, parts = body(rig), rig.pose.bones, {whose: name for name, whose in marks.items()}
    hold, bend = pose[parts[f"{HEAD}|hold"]], parts.get(f"{HEAD}|bend 0")
    own = [pose[k["parts"][part][2]] for part in ("Neck", "Head") if part in k["parts"]]
    hold[IK] = 0.0 if _moving(rig, [bone.name for bone in own], True) else 1.0
    hold.id_properties_ui(IK).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0)
    if bend:
        points = pose[bend].constraints.new("DAMPED_TRACK")
        points.name, points.target, points.subtarget, points.track_axis = MARK, rig, hold.name, "TRACK_Y"
        _follow(rig, own[0], parts[f"{HEAD}|as 0"], "COPY_ROTATION", hold, IK)
        _only_seen(pose[bend], MIDDLE)
    _follow(rig, own[-1], hold.name, "COPY_ROTATION", hold, IK)
    hold.lock_scale, hold.lock_location = (True, True, True), (not bend,) * 3   # (without a neck there's nothing to bend)


def _only_seen(bone, colour: tuple) -> None:
    """A bone that's bent is drawn as a line, that can't be selected."""
    bone.bone.hide_select, bone.custom_shape = True, _shape("line")
    _colour(bone, colour)
    _wide(bone)


def _moving(rig, bones: list, above: bool = False) -> bool:
    """Is one of these of its own bones animated already, or what the first is on?"""
    pose = rig.pose.bones
    those, over = [f"{pose[bone].path_from_id()}.rotation" for bone in bones], pose[bones[0]].parent if above else None
    while over is not None:
        those.append(f"{over.path_from_id()}.")
        over = over.parent
    return any(curve.data_path.startswith(tuple(those)) for curve in curves(rig))


def _links(rig, whose: str, k: dict, fresh, new: list, joined: set) -> None:
    """The joined bones of a limb or a tail that has none, put in new as grow() takes them: each from its joint to the next, as they are now."""
    pose = rig.pose.bones
    own = [pose[bone] for bone in k["bones"]]
    above = own[0].parent
    rests, inside = above.bone.matrix_local @ undone(above.matrix) if above else Matrix(), above.name if above else None
    places = [_as_it_is(rig, bone.matrix, as_it, bend) for bone, as_it, bend in zip(own, k["as"], k["bend"])]
    long = [rig.data.bones[bend].length for bend in k["bend"]]
    if len(own) > len(places):   # (a hand's or a foot's, to the middle of what's on it)
        along, out = _onward(own[-1], places[-1].to_3x3().col[1]), places[-1].to_3x3().col[0]
        places.append(_frame(own[-1].matrix.translation, along, out if out.cross(along.normalized()).length > 0.1 else places[-1].to_3x3().col[2]))
        long.append((rests.to_3x3() @ along).length)
    about = Matrix.Rotation(-pi / 2 if whose in JOINED else pi / 2, 4, "Y")   # (an elbow, a knee and a tail bend about their X: so Blender's Paste Pose Flipped works)
    places = [place @ about for place in places]
    names, places = [JOINED[whose][n] if whose in JOINED else TAIL_FK.format(n + 1) for n in range(len(own))], [_rigid(rests @ place) for place in places]
    joint, little = fresh(f"{names[0]} (joint)", f"{whose}|fk joint"), _short(long[0])
    new.append((joint, inside, places[0] @ Matrix.Translation((0, -little, 0)), little, False))
    inside = joint
    for n, (name, bone, place, length) in enumerate(zip(names, own, places, long)):
        control, as_it = fresh(name, f"{whose}|fk {n}", True), fresh(f"{name} (as)", f"{whose}|fk as {n}")
        new += [(control, inside, place, length, False), (as_it, control, _rigid(rests @ bone.matrix), length * 0.3, False)]
        joined.add(control)
        inside = control


def _onward(end, before: Vector) -> Vector:
    """From where a hand or a foot begins to the middle of where the bones on it do; or as far as its own bone goes, when there are none."""
    at = end.matrix.translation
    on = [bone.matrix.translation - at for bone in end.children if HELPER not in bone.bone]
    way, own = sum(on, Vector()) / max(len(on), 1), end.matrix.to_3x3() @ Vector((0, end.length, 0))
    long = end.parent.length * end.parent.matrix.to_scale().y if end.parent else own.length
    way = way if way.length > 0.05 * long else own
    return way if 0.05 * long < way.length < 2 * long and way.angle(before, 0.0) < radians(150) else before.normalized() * (0.3 * long or own.length)


def _set_links(rig, whose: str, k: dict) -> None:
    """A limb's or a tail's joined bones: what follows them, and how they and what bends look. A limb whose own bones are animated goes on so,
    until you choose IK or FK."""
    pose, hold, colour = rig.pose.bones, rig.pose.bones[k["hold"]], LIMBS[whose][3] if whose in LIMBS else MIDDLE
    hold[FOLLOW] = 0.0 if follows(rig, k) <= 0.5 and _moving(rig, k["bones"]) else 1.0
    hold.id_properties_ui(FOLLOW).update(min=0.0, max=1.0, soft_min=0.0, soft_max=1.0, default=1.0)
    for bone, (control, as_it) in zip(k["bones"], k["fk"]):
        _follow(rig, pose[bone], as_it, "COPY_ROTATION", hold, FOLLOW, TURNS)
        there = pose[bone].constraints
        there.move(len(there) - 1, next(n for n, c in enumerate(there) if c.name.startswith(MARK)))   # (before the one that's for IK)
        pose[control].lock_scale = (True, True, True)
        _colour(pose[control], colour)
    gather(rig, {CONTROLS: k["bend"]})
    for bone in k["bend"]:
        _only_seen(pose[bone], colour)
    _show(rig, k)


def _show(rig, k: dict) -> None:
    """Show what a limb or a tail can be moved by: its control and lines, its joined bones, or its own."""
    if not k["fk"]:   # (it was given its controls before 0.15: it shows all it has)
        return
    way = way_of(rig, k)
    for bone in (k["hold"], *([k["aim"]] if "aim" in k else []), *k["bend"]):
        _hide(rig, bone, way != "IK")
    for own, (control, as_it) in zip(k["bones"], k["fk"]):
        _hide(rig, control, way != "FK")
        _stand_in(rig, own, as_it, way != "OFF")


def _stand_in(rig, own: str, as_it: str, instead: bool) -> None:
    """Hide one of the avatar's own bones while something else is moved instead of it, or show it again, unless it was hidden before that."""
    from . import clearing   # (which has this one)
    mark = rig.data.bones[as_it]
    if instead and not _hidden(rig, own):
        mark[HID] = True
        _hide(rig, own, True)
    elif not instead and mark.get(HID):
        del mark[HID]
        _hide(rig, own, False)
    else:
        return
    clearing.turned_by_itself(rig, own, not instead)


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
        control.lock_location = (not moves,) * 3   # (but for those that are joined: _set_move)
        for kind in ("COPY_ROTATION", *(("COPY_LOCATION",) if moves else ())):
            _follow(rig, pose[own], as_it, kind, hold, FOLLOW)
        _colour(control, TORSO[part][1])
    for line in lines:   # (only to be seen)
        pose[line].bone.hide_select, pose[line].custom_shape = True, _shape("line")
        _colour(pose[line], MIDDLE)
        _wide(pose[line])


def _show_body(rig) -> None:
    """Show the body's controls, or its own bones: whichever of them turn it. A ring only while it's on IK, and the neck's and head's then not."""
    k, top = body(rig), head(rig)
    following = follows(rig, k) > 0.5
    looks = bool(top) and follows(rig, top) > 0.5 and (following or alone(top))
    for bone in (*k["lines"], *([k["move"]] if k["move"] else [])):
        _hide(rig, bone, not following)
    by_reach = bool(k["reach"]) and bends(rig, k) > 0.5
    if k["reach"]:
        _hide(rig, k["reach"], not following or not by_reach)
    for joint in _joints(rig):   # (Auto IK takes a locked one for one that isn't turned: only one that is has to be all but stiff instead)
        joint.lock_ik_x = joint.lock_ik_y = joint.lock_ik_z = not by_reach
    for bone in (top["hold"], *top["bend"]) if top else ():
        _hide(rig, bone, not looks)
    for control, as_it, own in k["parts"].values():
        by_ring = looks and own in top["bones"]
        _stand_in(rig, own, as_it, following or by_ring)
        _hide(rig, control, not following or by_ring)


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
        _round(bone, shape, size, turn.to_euler() if turn else None, LIMBS[limb][3])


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
    _round(hold, "ball", sum(bone.length for bone in bend) * 0.08, None)


def _begun(bend: list, turns: list) -> None:
    """What a tail is bent from: each of its bones turned so. A straight one a little, its middle up and back, so that Blender's IK can bend it."""
    ways = [bone.bone.matrix_local.to_quaternion() for bone in bend]
    joints = [((a.inverted() @ b) @ turn @ Vector((0, 1, 0))).angle(Vector((0, 1, 0)), 0.0) for a, b, turn in zip(ways, ways[1:], turns[1:])]
    if max(joints, default=CURL) < CURL:   # (one alone has nothing to bend at)
        turns = [turn @ Quaternion((0, 0, 1), CURL if n else -CURL * (len(bend) - 1) / 2) for n, turn in enumerate(turns)]
    for bone, turn in zip(bend, turns):
        bone.rotation_quaternion = turn


def _follow(rig, own, as_it: str, kind: str, hold, switch: str, called: str = MARK) -> None:
    """Have one of the avatar's own bones turn as one that was added does (or be where it is), as far as a control's switch says."""
    turns = own.constraints.new(kind)
    turns.name, turns.target, turns.subtarget, turns.owner_space, turns.target_space = called, rig, as_it, "POSE", "POSE"
    _switched(rig, turns, hold, switch)


def _switched(rig, constraint, hold, switch: str) -> None:
    """A constraint does as much as a control's switch says."""
    _driven(rig, constraint, ((hold, switch),))


def _driven(rig, what, much: tuple, points: tuple = ((0.0, 0.0), (1.0, 1.0)), prop: str = "influence", which: int = -1) -> None:
    """Something does as much as a number on a control says, or the least of several: [(a control, which)]. points: [(what that says, how much it does
    then)], where it isn't the same. prop, which: what of it, and which of its numbers. No Python in it, so Blender asks nobody whether it may run."""
    what.driver_remove(prop, which)
    curve = what.driver_add(prop, which)
    for modifier in list(curve.modifiers):
        curve.modifiers.remove(modifier)
    curve.keyframe_points.clear()
    for said, does in points:
        curve.keyframe_points.insert(said, does).interpolation = "LINEAR"
    curve.extrapolation = "CONSTANT"
    drive = curve.driver
    drive.type = "MIN" if len(much) > 1 else "AVERAGE"
    for hold, switch in much:
        var = drive.variables.new()
        var.targets[0].id, var.targets[0].data_path = rig, f'{hold.path_from_id()}["{switch}"]'


def _bends(rig, bone, by: str, how: str, ways: dict, mix: str = "ADD") -> None:
    """One bone turns as another is moved or turned: {which way it's turned: (which of the other's ways, from there to there, by this much to that much)}."""
    takes = bone.constraints.new("TRANSFORM")
    takes.name, takes.target, takes.subtarget, takes.owner_space, takes.target_space = TAKES, rig, by, "LOCAL", "LOCAL"
    takes.map_from, takes.map_to, takes.use_motion_extrapolate = how, "ROTATION", False
    takes.mix_mode_rot = mix
    ends = "" if how == "LOCATION" else "_rot"
    for to, (way, (least, most), (first, last)) in ways.items():
        to = to.lower()
        setattr(takes, f"map_to_{to}_from", way)
        setattr(takes, f"from_min_{way.lower()}{ends}", least)
        setattr(takes, f"from_max_{way.lower()}{ends}", most)
        setattr(takes, f"to_min_{to}_rot", first)
        setattr(takes, f"to_max_{to}_rot", last)


def _colour(bone, colour: tuple) -> None:
    """The colour a control is drawn in."""
    bone.color.palette = "CUSTOM"
    bone.color.custom.normal, bone.color.custom.select, bone.color.custom.active = colour, [(c + 1) / 2 for c in colour], (1.0, 1.0, 1.0)


def _arc(a: int, b: int, begins: float, ends: float, at: tuple = (0.0, 0.0, 0.0), wide: float = 1.0) -> list:
    """Part of a circle, as points: from one angle to another, in degrees."""
    out = []
    for n in range(17):
        p, turn = list(at), radians(begins + (ends - begins) * n / 16)
        p[a] += wide * cos(turn)
        p[b] += wide * sin(turn)
        out.append(tuple(p))
    return out


_PIN = [[(0, 0, 0), (0, 0.18, -0.62)], _arc(1, 2, 0, 360, (0, 0.23, -0.79), 0.18), _arc(0, 2, 0, 360, (0, 0.23, -0.79), 0.18)]   # (up is the back of the hand)
_ARC = [_arc(1, 2, -50, 50), *([(0, 0.52, z * 0.72), (0, 0.643, z * 0.766), (0, 0.74, z * 0.55)] for z in (1, -1))]   # (with an arrow's head at each end)
_ARCH = [_arc(0, 1, 25, 155)]


def _shape(which: str):
    """What a control is drawn as: a ring, a square with round corners, a ball of three rings, a ring that points forward, a line as long as its bone (or
    with a ring round its middle: a link), a pin over a knuckle, an arc behind a heel or in front of toes, a wide ring round both eyes (aim), or a
    ring with a cross in it for one eye. One of each for the whole file, in none of its
    scenes."""
    there = next((ob for ob in bpy.data.objects if ob.get(SHAPE) == which and ob.library is None), None)
    if there is not None:
        return there
    many, points, lines = 32, [(0, 0, 0), (0, 1, 0)] if which in ("line", "link") else [], [(0, 1)] if which in ("line", "link") else []
    for a, b in {"ball": ((0, 1), (1, 2), (0, 2)), "ring": ((0, 1),), "square": ((0, 1),), "floor": ((0, 1),), "link": ((0, 2),)}.get(which, ()):
        begins = len(points)
        for n in range(many):
            p, turn = [0.0, 0.5 if which == "link" else 0.0, 0.0], 2 * pi * (n + 0.5) / many
            p[a], p[b] = cos(turn), sin(turn)
            if which == "square":   # (each corner is a quarter of a small circle)
                p[a], p[b] = (0.25 * v + (0.75 if v > 0 else -0.75) for v in p[:2])
            points.append(p)
            lines.append((begins + n, begins + (n + 1) % many))
    if which == "floor":
        lines += [(len(points) + n, len(points) + (n + 1) % 3) for n in range(3)]
        points += [(-0.14, 1.08, 0), (0.14, 1.08, 0), (0, 1.3, 0)]
    if which == "aim":   # (round both eyes: wide at each end, narrower between, face on to them)
        for n in range(many * 2):
            turn = 2 * pi * (n + 0.5) / (many * 2)
            far = 1 + 0.45 * cos(2 * turn)
            points.append((far * cos(turn) / 1.45, 0.0, 0.75 * far * sin(turn) / 1.45))
            lines.append((n, (n + 1) % (many * 2)))
    if which == "eye":   # (a ring with a cross in it, face on)
        for n in range(many):
            turn = 2 * pi * (n + 0.5) / many
            points.append((cos(turn), 0.0, sin(turn)))
            lines.append((n, (n + 1) % many))
        lines += [(many, many + 1), (many + 2, many + 3)]
        points += [(-0.6, 0, 0), (0.6, 0, 0), (0, 0, -0.6), (0, 0, 0.6)]
    for way in {"curl": _PIN, "roll": _ARC, "toes": _ARCH}.get(which, ()):
        lines += [(len(points) + n, len(points) + n + 1) for n in range(len(way) - 1)]
        points += way
    mesh = bpy.data.meshes.new(free_name(bpy.data.meshes, f"Pose control ({which})"))
    mesh.from_pydata(points, lines, [])
    ob = bpy.data.objects.new(free_name(bpy.data.objects, f"Pose control ({which})"), mesh)
    ob[SHAPE] = which
    return ob


def remove(context, rig) -> None:
    """Take every control away, and leave the avatar in the pose it's in."""
    if rig.data.users > 1:   # (a linked duplicate of it keeps its own)
        rig.data = rig.data.copy()
    for one in _beside():
        one.forget(rig)
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    held = [bone for bone in rig.pose.bones if _followed(bone)]
    stand = [(bone, bone.matrix.copy()) for bone in held if any(c.influence > 0 for c in _followed(bone))]
    moved = {bone.name for bone, _ in stand if any(c.type == "COPY_LOCATION" for c in _followed(bone))}
    added, own = _added(rig)
    for name, its in own.items():   # (whatever of its controls you've deleted since)
        if name not in rig.data.bones or rig.data.bones[name].get(HID):
            _hide(rig, its, False)
    for bone in held:
        for c in _followed(bone):
            c.driver_remove("influence")
            bone.constraints.remove(c)
    context.view_layer.update()
    _turned(context, stand, moved=moved)
    if BODY in added and _read(str(rig.get(KEPT) or "{}")).get(FRONT) is False:
        rig.show_in_front = False
    _cut(context, rig, {b.name for b in rig.data.bones if PART in b})
    sorting = _beside()[-1]
    for there in [c for c in getattr(rig.data, "collections_all", rig.data.collections) if c.name in (CONTROLS, WORKINGS, *map(sorting.called, sorting.PARTS)) and not c.bones]:
        rig.data.collections.remove(there)
    del rig[KEPT]
    for ob in [ob for ob in bpy.data.objects if SHAPE in ob and ob.library is None and not ob.users]:
        mesh = ob.data
        bpy.data.objects.remove(ob)
        if mesh is not None and not mesh.users:
            bpy.data.meshes.remove(mesh)
    context.view_layer.update()


def _cut(context, rig, names: set) -> None:
    """Bones out of an armature, and what drives them (Blender keeps those before 4.3)."""
    for bone in [rig.pose.bones[n] for n in names if n in rig.pose.bones]:
        for c in bone.constraints:
            c.driver_remove("influence")
            for target in c.targets if c.type == "ARMATURE" else ():
                target.driver_remove("weight")
        bone.driver_remove("location")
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
    """How far a limb follows its control, or the body its own (body()'s), 0 (you turn each bone) to 1."""
    return float(rig.pose.bones[k["hold"]].get(FOLLOW if "parts" in k else IK, 0.0))


def bends(rig, k: dict) -> float:
    """How far the back takes what the ring at its chest does, 0 to 1. k: body()'s, that has one."""
    return float(rig.pose.bones[k["reach"]].get(IK, 1.0))   # (one added before 0.15 has no switch: always)


def way_of(rig, k: dict) -> str:
    """Whether a limb or a tail is on IK, on FK, or OFF: turned by its own bones."""
    return "IK" if follows(rig, k) > 0.5 else "FK" if not k["fk"] or float(rig.pose.bones[k["hold"]].get(FOLLOW, 0.0)) > 0.5 else "OFF"


def turn_body(context, rig, on: bool) -> None:
    """Have the body follow its controls, or have each of its own bones turn by itself, in the pose it's in now; keyframed as turn() is."""
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    k, pose = body(rig), rig.pose.bones
    reach, whole = [pose[k["reach"]]] if k["reach"] else [], [pose[k["move"]]] if k["move"] else []
    hold, controls, own = pose[k["hold"]], [pose[c] for c, *_ in k["parts"].values()], [pose[b] for *_, b in k["parts"].values()]
    moved = {bone.name for bone in (hold, own[0], *whole) if not own[0].bone.use_connect}
    top, bent = head(rig), _bent(rig)
    hidden = [pose[b] for b in (*bent, *((*top["bend"], *top["as"], top["hold"]) if top else ()))]
    keyed = _keyed(context, rig, [(hold, FOLLOW)], [*((b, "location") for b in (*reach, *((pose[top["hold"]],) if top else ()))), *((b, _way(b)) for b in (*reach, *hidden)),
                                                    *((b, what) for b in (*whole, *controls, *own) for what in ((_way(b), "location") if b.name in moved else (_way(b),)))])
    stand = [b.matrix.copy() for b in own]
    _loosen(rig)
    if on:   # (the hips' control lies in the one everything goes with as it did at first)
        turned = [_as_it_is(rig, m, as_it, control) for m, (control, as_it, _) in zip(stand, k["parts"].values())]
        _turned(context, [*((bone, turned[0]) for bone in whole), (hold, turned[0])], keyed, moved)
        if reach:
            _fit_ring(rig, k, {part: m for part, m in zip(k["parts"], turned)}, keyed)
            context.view_layer.update()
        _turned(context, list(zip(controls, turned)), keyed, moved)
        if top and follows(rig, top) > 0.5:
            _fit_head(context, rig, dict(zip((b.name for b in own), stand)), keyed)
            _turned(context, [(control, there) for part, control, there in zip(k["parts"], controls, turned) if part.endswith("Shoulder")], keyed)   # (on what leans)
    hold[FOLLOW] = float(on)
    if keyed:
        hold.keyframe_insert(f'["{FOLLOW}"]')
    rig.update_tag()
    context.view_layer.update()
    if not on:
        _turned(context, list(zip(own, stand)), keyed, moved)
    _at_once(context, rig, [(hold, FOLLOW)], keyed)
    _show_body(rig)


def _unlooking(rig, own: str) -> Matrix:
    """Where one of the avatar's own bones is, without what the head turns to look at something."""
    from . import gazing   # (which has this one)
    return gazing.without(rig, own)


def _as_it_is(rig, there: Matrix, as_it: str, control: str) -> Matrix:
    """Where a control has to be, and how turned, for one of the avatar's own bones to be there. as_it: what that one turns as, that's on the control."""
    rest = lambda name: rig.data.bones[name].matrix_local.to_quaternion()   # noqa: E731
    return Matrix.LocRotScale(there.translation, there.to_quaternion() @ rest(as_it).inverted() @ rest(control), None)


def _joints(rig) -> list:
    """The back's joints that take what its ring does, but for the one it begins at."""
    there = _added(rig)[0].get(BODY, {})
    return [rig.pose.bones[there[f"joint {part}"]] for part in BACK if f"joint {part}" in there and f"turn {part}" not in there]


def _bent(rig) -> list:
    """What the ring at the chest bends, from the hips up."""
    there = _added(rig)[0].get(BODY, {})
    return [there[f"bend {part}"] for part in BACK if f"bend {part}" in there]


def _fit_ring(rig, k: dict, stand: dict, keyed: bool = False) -> None:
    """The ring at the chest, and what it bends, as the back is now: the ring is where the chest ends, and nothing's left for the back's controls to do.
    stand: {one of BACK: where its control is to be}."""
    pose, rest, back = rig.pose.bones, lambda bone: bone.bone.matrix_local.to_quaternion(), [part for part in BACK if part in k["parts"]]   # noqa: E731
    ring, bend = pose[k["reach"]], [pose[b] for b in _bent(rig)]
    if len(bend) != len(back):
        return
    above, ways = bend[0].parent, [stand[part].to_quaternion() for part in back]
    befores = [(above.matrix.to_quaternion(), rest(above)), *zip(ways, map(rest, bend))]
    _begun(bend, [rest(b).inverted() @ there @ now.inverted() @ way for b, way, (now, there) in zip(bend, ways, befores)])
    last = stand[back[-1]]
    ring.matrix = Matrix.Translation(last.translation + ways[-1] @ Vector((0, bend[-1].bone.length * above.matrix.to_scale().x, 0))) @ ring.matrix.to_3x3().to_4x4()
    ring.matrix_basis = Matrix.Translation(ring.location)   # (not turned)
    for bone, what in ((ring, "location"), (ring, _way(ring)), *((b, _way(b)) for b in bend)) if keyed else ():
        bone.keyframe_insert(what)


def _loosen(rig) -> None:
    """The back's joints have no turn of their own. (Auto IK writes on each bone it goes through how it's turned: on these, what the ring did.)"""
    for joint in _joints(rig):
        joint.matrix_basis = Matrix()


def _keyed(context, rig, switches: list, others: list) -> bool:
    """Is what's about to change to be keyframed, as Blender does it by itself? Then it's kept as it is until the frame before. switches: [(a control,
    IK or FOLLOW)], others: [(a bone, what of it)]."""
    scene = context.scene
    keyed, now = scene.tool_settings.use_keyframe_insert_auto, scene.frame_current
    if keyed and now > scene.frame_start:
        _until(rig, now - 1, [(bone, f'["{switch}"]') for bone, switch in switches], others)
    return keyed


def _at_once(context, rig, switches: list, keyed: bool) -> None:
    """A switch that was keyframed goes from one to the other all at once, not little by little from one key to the next."""
    now, those = context.scene.frame_current, {_path(bone, f'["{switch}"]') for bone, switch in switches}
    for curve in curves(rig) if keyed else ():
        if curve.data_path in those:
            for key in curve.keyframe_points:
                if key.co.x in (now - 1, now):
                    key.interpolation = "CONSTANT"


def turn(context, rig, limb: str, ik: bool | None) -> None:
    """Have a limb, a tail, the back or the head follow its control (IK), or its joined bones that you turn (FK), or for None its own bones, in the pose
    it's in now. (The back and the head have no Off of their own: that's the body's.) When Blender keyframes by itself, this is too: from this frame on, and as it was until the one before."""
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    if limb in (SPINE, HEAD):
        (_turn_back if limb == SPINE else _turn_head)(context, rig, bool(ik))
        return
    pose, k = rig.pose.bones, {**kept(rig), **tails(rig)}[limb]
    own, hold, links = [pose[b] for b in k["bones"]], pose[k["hold"]], [pose[control] for control, _ in k["fk"]]
    switches = [(hold, IK), *([(hold, FOLLOW)] if links else [])]
    rolls = [pose[b] for b in k["as"]] if "aim" in k else []
    following = [(hold, "location"), *([(hold, _way(hold))] if rolls else []), *([(pose[k["aim"]], "location")] if rolls else ((pose[b], _way(pose[b])) for b in k["bend"]))]
    twist = [pose[k["roll"]]] if rolls and k["roll"] else []
    first, last = ([pair for one in both for pair in one] for both in zip(*(one.steady(rig, limb, ik) for one in _beside())))
    keyed = _keyed(context, rig, switches, [*following, *((b, _way(b)) for b in (*twist, *rolls, *links, *own, *(b for b, _ in (*first, *last))))])
    stand = [b.matrix.copy() for b in own]
    if ik and rolls:
        joints = [m.translation.copy() for m in stand]
        usual = (stand[0].to_3x3() @ (undone(pose[k["as_up"]].bone.matrix_local) @ pose[k["up"]].bone.matrix_local).to_3x3()).col[0]
        out = _outward(joints, Vector(usual).normalized())
        rolled = undone(hold.matrix) @ pose[k["ankle"]].matrix if k["ankle"] else Matrix()   # (a foot that's rolled stays so)
        hold.matrix = Matrix.LocRotScale(joints[2], stand[2].to_quaternion(), None) @ undone(rolled)
        for what in ("location", _way(hold)) if keyed else ():
            hold.keyframe_insert(what)
        context.view_layer.update()   # (its elbow or knee may go with it)
        pose[k["aim"]].matrix = Matrix.Translation(joints[1] + out * k["far"])
    elif ik:
        _bent_as(rig, k, stand)
    hold[IK] = float(bool(ik))
    if len(switches) > 1:
        hold[FOLLOW] = float(ik is not None)
    if keyed:   # (at once: what's animated goes back to its keys when Blender next works anything out)
        for bone, what in [*((bone, f'["{switch}"]') for bone, switch in switches), *(following if ik else ())]:
            bone.keyframe_insert(what)
    rig.update_tag()
    context.view_layer.update()
    _turned(context, first, keyed)
    if ik:   # (a limb is bent as a hinge is: how far its own bones are turned round themselves is kept on what they turn as)
        _turned(context, [(bone, Matrix.LocRotScale(m.translation, m.to_quaternion(), None)) for bone, m in zip([*twist, *rolls], [*stand[1:2] * len(twist), *stand])], keyed)
    elif links and ik is False:
        _turned(context, [(link, _as_it_is(rig, m, as_it, link.name)) for link, m, (_, as_it) in zip(links, stand, k["fk"])], keyed)
    else:
        _turned(context, list(zip(own, stand)), keyed)
    _turned(context, last, keyed)
    _at_once(context, rig, switches, keyed)
    shown(rig, limb)


def shown(rig, limb: str) -> None:
    """Show what a limb, a tail, the back or the head follows now, and hide what it doesn't."""
    if limb in (SPINE, HEAD):
        _show_body(rig)
        return
    _show(rig, {**kept(rig), **tails(rig)}[limb])
    for one in _beside():
        one.show(rig, limb)


def _bent_as(rig, k: dict, stand: list) -> None:
    """A tail's control and what bends, for its own bones to stay where they stand: it's bent from the shape it's in, so that's the one it keeps, and its
    control is where its last bone ends."""
    pose, rest = rig.pose.bones, lambda bone: bone.bone.matrix_local.to_quaternion()   # noqa: E731
    hold, bend = pose[k["hold"]], [pose[b] for b in k["bend"]]
    ways = [m.to_quaternion() @ rest(pose[a]).inverted() @ rest(b) for m, a, b in zip(stand, k["as"], bend)]
    above, big = bend[0].parent, bend[0].parent.matrix.to_scale().x if bend[0].parent else 1.0
    befores = [(above.matrix.to_quaternion(), rest(above)) if above else (Quaternion(), Quaternion()), *zip(ways, map(rest, bend))]
    _begun(bend, [rest(b).inverted() @ there @ is_now.inverted() @ way for b, way, (is_now, there) in zip(bend, ways, befores)])
    hold.matrix = Matrix.LocRotScale(stand[-1].translation + ways[-1] @ Vector((0, bend[-1].bone.length * big, 0)), hold.matrix.to_quaternion(), None)


def _turn_head(context, rig, ik: bool) -> None:
    """turn(), for the head. Its neck's and its head's joined bones are the body's, that has its own switch: with that off, its own bones are turned, and
    this is how it'll be once it's on again."""
    k, whole, pose = head(rig), body(rig), rig.pose.bones
    hold, top, on = pose[k["hold"]], k["top"] if k["lean"] else None, follows(rig, whole) > 0.5
    if not on and not alone(k):
        hold[IK] = float(ik)
        return
    links = [*([(pose[top[0]], top[1], top[2])] if top else []), *((pose[control if on else own], as_it, own) for (control, as_it), own in zip(k["fk"], k["bones"]))]
    hidden = [pose[b] for b in (*k["bend"], *k["as"])]
    keyed = _keyed(context, rig, [(hold, IK)], [(hold, "location"), (hold, _way(hold)), *((b, _way(b)) for b in (*hidden, *(link for link, *_ in links)))])
    stand = {own: _unlooking(rig, own) for *_, own in links}
    hold[IK] = float(ik)
    if keyed:
        hold.keyframe_insert(f'["{IK}"]')
    if ik:
        _fit_head(context, rig, stand, keyed)
    rig.update_tag()
    context.view_layer.update()
    if not ik:
        _turned(context, [(link, _as_it_is(rig, stand[own], as_it, link.name) if on else stand[own]) for link, as_it, own in links], keyed)
    _at_once(context, rig, [(hold, IK)], keyed)
    _show_body(rig)


def _turn_back(context, rig, ik: bool) -> None:
    """turn(), for the back: its controls take over what the chest's ring did, or the ring what they did."""
    k, pose = body(rig), rig.pose.bones
    ring, controls = pose[k["reach"]], {part: pose[k["parts"][part][0]] for part in BACK if part in k["parts"]}
    keyed = _keyed(context, rig, [(ring, IK)], [(ring, "location"), *((c, _way(c)) for c in (ring, *controls.values(), *(pose[b] for b in _bent(rig))))])
    stand = {part: c.matrix.copy() for part, c in controls.items()}
    _loosen(rig)
    if ik:
        _fit_ring(rig, k, stand, keyed)
    ring[IK] = float(ik)
    if keyed:
        ring.keyframe_insert(f'["{IK}"]')
    rig.update_tag()
    context.view_layer.update()
    _turned(context, [(controls[part], there) for part, there in stand.items()], keyed)
    _at_once(context, rig, [(ring, IK)], keyed)
    _show_body(rig)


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


def _until(rig, frame: int, switches: list, others: list) -> None:
    """Have what's about to change stay as it is up to a frame: each (a bone, what of it). What has no keys is the same on every frame, and after
    its last key it's the same from there on: a new one would change that."""
    there: dict[str, list] = {}
    for curve in curves(rig):
        there.setdefault(curve.data_path, []).append(curve)
    for bone, what in (*switches, *others):
        its = there.get(_path(bone, what), ())
        if not its:
            bone.keyframe_insert(what, frame=frame)
        for curve in its:
            keys = [key.co.x for key in curve.keyframe_points]
            if frame not in keys and ((bone, what) in switches or max(keys, default=frame) < frame):
                curve.keyframe_points.insert(frame, curve.evaluate(frame))
