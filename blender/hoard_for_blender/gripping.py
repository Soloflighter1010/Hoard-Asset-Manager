"""Controls for an avatar's fingers: one at the base of each that curls it, each joint to turn by itself, and a hand that closes with a slider.

How far a finger closes is worked out for each avatar, from its own hand: until its tip, or its claw, is at the palm, and not in it; and its thumb then
lies over the others. A bone that doesn't show takes what the sliders say, one for each finger adds what its own control does, and no more than all the
way; and its joints take their part of that, before how you've turned them: on a bone of its own before each, so that what you turn holds only your own
turn, as Blender's Auto IK needs it. Only the base turns to the side as well, as in Unity.
"""
from __future__ import annotations

import re
from functools import lru_cache
from math import cos, degrees, pi, radians, sin
from zlib import crc32

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import fleshing, posing
from .assembling import free_name, grow, undone
from .contents import LONGEST_NAME
from .words import say

FINGERS = ("Thumb", "Index", "Middle", "Ring", "Little")   # as Unity calls them, and has them: three joints each
JOINTS = ("Proximal", "Intermediate", "Distal")
WORDS = {"thumb": "Thumb", "親指": "Thumb", "index": "Index", "人指": "Index", "人差": "Index", "middle": "Middle", "中指": "Middle", "ring": "Ring", "薬指": "Ring",
         "little": "Little", "pinky": "Little", "pinkie": "Little", "小指": "Little"}
A_FINGER = re.compile(r"thumb|index|middle|(?<![a-z])ring(?![a-z])|ring(?=finger)|little|pinky|pinkie|親指|人指|人差|中指|薬指|小指")
MAXS = re.compile(r"^Bip\S*[ _][LR][ _]Finger([0-4])[12]?$")   # (3ds Max's: Bip01 L Finger0 is a thumb, and what's in it Finger01)
FIST, THUMB, SPREAD = "Fist", "Thumb", "Spread"   # on a hand's ring: how far its four fingers are closed, and its thumb, 0 to 1, and how far apart they are, -1 to 1
HELD = "Fingers"                 # and 0 to 1, how far its fingers follow their controls
FULL = radians(90)               # a finger's closed all the way when its control is turned this far
HALF = FULL / 2                  # and what adds it all up turns half as far as that, since two whole ones would be half a circle, which could be either way round
BACK = radians(30)               # it goes no further back than this
ASIDE = radians(45)              # or to the side
# Hoard's own hand poses: how far each finger is closed, and how far its base goes to the side (towards the thumb, for an index finger)
POSES = {"OPEN": ((0, 0), (0, 8), (0, 0), (0, -7), (0, -15)), "RELAXED": ((0.15, 0), (0.2, 0), (0.27, 0), (0.34, 0), (0.4, 0)),
         "FIST": ((1, 0), (1, 0), (1, 0), (1, 0), (1, 0)), "POINT": ((1, 0), (0, 0), (1, 0), (1, 0), (1, 0)),
         "PEACE": ((1, 0), (0, 9), (0, -9), (1, 0), (1, 0)), "THUMBS_UP": ((-0.3, 0), (1, 0), (1, 0), (1, 0), (1, 0))}
POSED = "hoard_hand_pose"        # on a pose asset that's made of one: which, and for which controls
PICTURE = 128                    # how wide and high its picture is
NO_JOINT = re.compile(r"metacarpal|palm|nub|end\b|_end|\.end", re.I)
CLOSED = (radians(85), radians(105), radians(70))   # how far the joints of a fist are bent, first to last


# ----------------------------------------------------------------------------- which of its bones they are

def fingers_of(rig) -> dict[str, dict[str, tuple]]:
    """{an arm: {one of FINGERS: its bones, two or three, base to tip}}, for those this armature has."""
    return _fingers(*posing._own(rig))


@lru_cache(maxsize=32)
def _fingers(bones: tuple, kept: str) -> dict:
    """fingers_of's: as Unity has them, or else by their names."""
    above, said, inside = dict(bones), posing._read(kept), {}
    for name, over in bones:
        inside.setdefault(over, []).append(name)
    _, within = posing._whose(bones, kept)
    out = {}
    for limb, (*_, hand) in posing._limbs(bones, kept).items():
        side = limb.split()[0]
        if not limb.endswith("arm"):
            continue
        its = {}
        for finger in FINGERS:
            chain = [said.get(f"{side} {finger} {joint}") for joint in JOINTS]
            chain = [bone for bone in chain if bone in above]
            if len(chain) < 2 or not all(within(b, a) for a, b in zip([hand, *chain], chain)):
                chains = [_chain(top, finger, inside) for top in above if _called(top) == finger and _called(above[top]) != finger and within(top, hand)]
                chain = max(chains, key=len, default=[])
            if len(chain) > 1:
                its[finger] = tuple(chain)
        if its:
            out[limb] = its
    return out


def _called(name: str) -> str:
    """Which finger a bone's name says it's of, or ""."""
    of_max = MAXS.match(name)
    if of_max:
        return FINGERS[int(of_max[1])]
    found = A_FINGER.search(re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower().replace("finger_", "finger"))
    return WORDS[found[0]] if found else ""


def _chain(top: str, finger: str, inside: dict) -> list:
    """A finger's bones from the first of that name on, without what's in the palm before it and what only says where it ends."""
    way = [top]
    while len(way) < 9:
        on = [bone for bone in inside.get(way[-1], ()) if _called(bone) == finger]
        if not on:
            break
        way.append(on[0])
    way = [bone for bone in way if not NO_JOINT.search(bone)]
    if len(way) > 3 and re.search(r"0(?!\d)(?<!\d\d)|00(?!\d)", way[0]):   # (numbered from 0, which is in the palm)
        way.pop(0)
    return way[:3]


# ----------------------------------------------------------------------------- how a hand is made, and how it closes

class Finger:
    """How a finger lies as its avatar rests, in its armature. frames: {each joint: along it, its X what it bends round}, long: how long each is, closed: how
    far each is turned, all the way closed, to: how far a thumb's base is turned to the side then, fans: how far its base goes to the side as the hand
    spreads, and as it closes up."""

    def __init__(self, bones: tuple, joints: list, hinge: Vector):
        self.bones, self.joints, self.hinge = bones, joints, hinge.normalized()
        self.long = [(b - a).length for a, b in zip(joints, joints[1:])]
        self.frames = [posing._frame(a, b - a, self.hinge) for a, b in zip(joints, joints[1:])]
        self.closed, self.to, self.fans = [0.0] * len(bones), 0.0, (0.0, 0.0)

    def bent(self, before: Vector) -> list:
        """How far each joint is bent already, from before (which way the palm points) on."""
        ways = [before, *(b - a for a, b in zip(self.joints, self.joints[1:]))]
        flat = [(way - self.hinge * way.dot(self.hinge)).normalized() for way in ways]
        return [a.angle(b, 0.0) * (1 if a.cross(b).dot(self.hinge) > 0 else -1) for a, b in zip(flat, flat[1:])]

    def places(self, angles, to: float = 0.0) -> list:
        """What takes each part of it from where it rests to where it is with its joints turned this far."""
        out, over = [], Matrix()
        for n, (frame, angle) in enumerate(zip(self.frames, angles)):
            turn = Matrix.Rotation(to, 4, "Z") @ Matrix.Rotation(angle, 4, "X") if not n else Matrix.Rotation(angle, 4, "X")
            over = over @ frame @ turn @ undone(frame)
            out.append(over)
        return out

    def whole(self) -> float:
        """How long it is."""
        return sum(self.long)

    def apart(self, others: dict) -> list:
        """How far each of its joints is from where the hand's first finger begins."""
        begins = next(iter(others.values())).joints[0]
        return [(at - begins).length for at in self.joints]


def hands_of(rig) -> dict[str, dict[str, Finger]]:
    """{an arm: how each finger of its hand lies and closes}. A right hand that's as the left one is, but the other way round, closes as that does."""
    arms, out = posing.limbs_of(rig), {}
    for limb, fingers in fingers_of(rig).items():
        out[limb] = _hand(rig, limb, arms[limb][2], fingers, out.get("Left arm"))
    return out


def _hand(rig, limb: str, hand: str, fingers: dict, other: dict | None) -> dict[str, Finger]:
    """One of them. other: the left one's, for the right one."""
    bones = rig.data.bones
    flesh = fleshing.on(rig, [hand, *(bone for its in fingers.values() for bone in its)])
    at = {finger: [bones[bone].head_local.copy() for bone in its] for finger, its in fingers.items()}
    for finger, its in fingers.items():
        at[finger].append(_end(bones[its[-1]], at[finger], flesh.of(its[-1])))
    wrist, four = bones[hand].head_local.copy(), [finger for finger in FINGERS[1:] if finger in fingers]
    palm, ahead = _palm(rig, limb, wrist, at, four)
    out = {}
    for finger in four:
        along = at[finger][-1] - at[finger][0]
        out[finger] = Finger(fingers[finger], at[finger], along.cross(palm))
    for finger in four:
        out[finger].fans = _fans(finger, out, ahead, palm)
    if "Thumb" in fingers:
        out["Thumb"] = Finger(fingers["Thumb"], at["Thumb"], (at["Thumb"][-1] - at["Thumb"][0]).cross(palm))
    alike = bool(other) and other.keys() == out.keys() and all(
        len(one.long) == len(other[finger].long) and all(abs(a - b) < 0.02 * one.whole() for a, b in zip((*one.long, *one.apart(out)), (*other[finger].long, *other[finger].apart(other))))
        for finger, one in out.items())
    for finger in four:
        if alike:
            out[finger].closed = list(other[finger].closed)
        else:
            _close(out[finger], ahead, palm, flesh, hand)
    if "Thumb" in out:
        _close_thumb(out, palm, ahead, flesh, hand, other["Thumb"] if alike else None)
    return out


def _end(last, joints: list, skin: np.ndarray) -> Vector:
    """Where a finger ends: as far along its last bone as its mesh goes, or as the bone before it is long."""
    begins, before = joints[-1], joints[-1] - joints[-2]
    way = last.tail_local - last.head_local
    way = (way if way.angle(before, pi) < radians(50) else before).normalized()   # (many point anywhere)
    far = max(((Vector(p) - begins).dot(way) for p in skin), default=0.0)
    return begins + way * (far if 0.3 * before.length < far < 4 * before.length else before.length)


def _palm(rig, limb: str, wrist: Vector, at: dict, four: list) -> tuple[Vector, Vector]:
    """(which way a palm faces, which way its fingers point). A thumb is on the side of the index finger, so it's known whichever way it's turned."""
    firsts = [at[finger][0] for finger in four] or [at["Thumb"][-1]]
    ahead = (sum(firsts, Vector()) / len(firsts) - wrist).normalized()
    across = at[four[-1]][0] - at[four[0]][0] if len(four) > 1 else wrist + ahead * ahead.dot(at["Thumb"][0] - wrist) - at["Thumb"][0] if "Thumb" in at and four else Vector()
    across -= ahead * across.dot(ahead)
    if across.length < 1e-6 * max((firsts[0] - wrist).length, 1e-9):   # (one finger, and no thumb: it faces down, arms out)
        down = -posing._up(rig, posing._facing(rig, {limb: rig.data.bones[its[0]].head_local for limb, its in posing.limbs_of(rig).items()}))
        return (down - ahead * down.dot(ahead)).normalized(), ahead
    palm = ahead.cross(across).normalized()
    return (-palm if limb.startswith("Left") else palm), ahead


def _fans(finger: str, out: dict, ahead: Vector, palm: Vector) -> tuple[float, float]:
    """How far a finger's base goes to the side as its hand spreads, and as its fingers close up: round the way the palm faces, as its control's Z is. out:
    the hand's fingers."""
    four = [name for name in FINGERS[1:] if name in out]
    middle, one = "Middle" if "Middle" in four else four[len(four) // 2], out[finger]
    along = one.joints[-1] - one.joints[0]
    flat = (along - palm * along.dot(palm)).normalized()
    splayed = ahead.angle(flat, 0.0) * (1 if ahead.cross(flat).dot(palm) > 0 else -1)
    off = (one.joints[0] - out[middle].joints[0]).dot(palm.cross(ahead))
    far = radians({0: 0, 1: 12, 2: 24}[min(abs(FINGERS.index(finger) - FINGERS.index(middle)), 2)])
    return far * (1 if off > 0 else -1), -splayed


def _close(one: Finger, ahead: Vector, palm: Vector, flesh, hand: str) -> None:
    """How far a finger closes: as a fist does, or less, until what's at its tip is at the palm and not in it."""
    begins, whole = one.joints[0], one.whole()
    skin = flesh.surface(hand, where=lambda at: (at - begins).dot(ahead) < 0)   # (not the skin it bends with)
    bent, tips, most = one.bent(ahead), _tips(one, flesh), CLOSED[:len(one.bones)]
    tries = {(a, b, c)[:len(most)] for a in range(0, 50, 7) for b in range(0, 56, 8) for c in range(0, 70, 10)}
    thin, best = 0.01 * whole, None
    for less in sorted(tries, key=lambda less: sum(a * b for a, b in zip(less, (1, 1.1, 0.8)))):
        angles = [full - radians(much) - was for full, much, was in zip(most, less, bent)]
        deep = max(fleshing.inside(fleshing.moved(points, by), skin, whole, thin) for points, by in zip(tips, one.places(angles)))
        if best is None or deep < best[0] - 1e-9:
            best = deep, angles
        if deep <= thin:
            break
    one.closed = best[1]


def _tips(one: Finger, flesh, most: int = 60) -> list:
    """What's on each bone of a finger, as far as it's in the outer half of it: what's nearer is folded where it bends. Not more than some of many points."""
    begins, every = one.joints[0], [flesh.of(bone) for bone in one.bones]
    way = np.array((one.joints[-1] - begins).normalized())
    far = [(points - np.array(begins)) @ way for points in every]
    ends = max((float(along.max()) for along in far if len(along)), default=0.0)
    every = [points[along > 0.55 * ends] for points, along in zip(every, far)]
    return [points[::max(1, -(-len(points) // most))] for points in every]


def _close_thumb(out: dict, palm: Vector, ahead: Vector, flesh, hand: str, other: Finger | None) -> None:
    """A thumb bends towards where it lies on the others as the hand is closed, and closes until it's there. other: the other hand's, when that's the same."""
    bones, joints = out["Thumb"].bones, out["Thumb"].joints
    begins, along, others = joints[0], joints[-1] - joints[0], [one for finger, one in out.items() if finger != "Thumb"]
    at = [by @ ((one.joints[1] + one.joints[2]) / 2) for one in others[:2] for by in one.places(one.closed)[1:2]]
    goal = sum(at, Vector()) / len(at) + palm * 0.2 * along.length if at else begins + ahead * along.length * 0.7 + palm * 0.4 * along.length
    hinge = along.cross(goal - begins)
    one = out["Thumb"] = Finger(bones, joints, hinge if hinge.length > 1e-3 * along.length * (goal - begins).length else along.cross(palm))
    if other is not None:
        one.to, one.closed = -other.to, list(other.closed)
        return
    moved = flesh.points.copy()
    for finger in others:
        for bone, by in zip(finger.bones, finger.places(finger.closed)):
            if bone in flesh.on:
                moved[flesh.on[bone]] = fleshing.moved(flesh.of(bone), by)
    skin = flesh.surface(hand, *(bone for finger in others for bone in finger.bones), moved=moved)
    tips = _tips(one, flesh, 40)

    def bad(angles) -> float:
        """How far from lying there it is, and how deep in the others, with its joints turned so: (its base to the side, and each joint)."""
        places = one.places(angles[1:], angles[0])
        lies = (places[-1] @ joints[-1] + places[-1] @ joints[-2]) / 2
        deep = max((fleshing.inside(fleshing.moved(points, by), skin, along.length / 2) for points, by in zip(tips, places)), default=0.0)
        return (lies - goal).length / along.length + 6 * deep / along.length + 0.03 * sum(abs(a) for a in angles)
    least, most = [-50, -20, 0, 0][:len(bones) + 1], [50, 60, 65, 75][:len(bones) + 1]
    begun = [[radians(to), radians(base), *[radians(20)] * (len(bones) - 1)] for to in (-30, 0, 30) for base in (0, 35)]
    score, now = min((bad(angles), angles) for angles in begun)
    for step in (16, 8, 4):
        better = True
        while better:
            better = False
            for n in range(len(now)):
                for way in (step, -step):
                    tried = [a + radians(way) * (i == n) for i, a in enumerate(now)]
                    if least[n] <= degrees(tried[n]) + 1e-6 and degrees(tried[n]) - 1e-6 <= most[n] and (said := bad(tried)) < score - 1e-6:
                        now, score, better = tried, said, True
    one.to, one.closed = now[0], now[1:]


# ----------------------------------------------------------------------------- adding them

def hands(rig, seen: tuple | None = None, limbs: dict | None = None) -> dict[str, dict]:
    """{an arm: hold (its ring, that has the sliders), grip (what takes them), and fingers: {one of FINGERS: its curl, what bends by it, its own bones and
    its joints, as posing.kept() has a limb's}}, for those that have all of it. limbs: kept()'s."""
    found, own = seen or posing.added(rig)
    out = {}
    for limb, k in (posing.kept(rig, (found, own)) if limbs is None else limbs).items():
        side, its = limb.split()[0], {}
        grip = found.get(f"{side} hand", {}).get("grip")
        if not limb.endswith("arm") or not grip or FIST not in rig.pose.bones[k["hold"]]:
            continue
        for finger in FINGERS:
            one = found.get(f"{side} {finger}", {})
            fk = posing._joined(one, sum(part.startswith("fk as") for part in one))
            bones = [own.get(as_it) for _, as_it in fk]
            if len(fk) > 1 and all(bones) and all(part in one for part in ("curl", "bend", *(f"turn {n}" for n in range(len(fk))))):
                its[finger] = {"curl": one["curl"], "bend": one["bend"], "fk": fk, "bones": bones}
        out[limb] = {"hold": k["hold"], "grip": grip, "fingers": its}
    return out


def lacking(rig, seen: tuple, limbs: dict) -> dict[str, list]:
    """{an arm with controls: those of its fingers that have none}. limbs: posing.kept()'s."""
    there = hands(rig, seen, limbs)
    lack = {limb: [finger for finger in its if finger not in there.get(limb, {"fingers": ()})["fingers"]] for limb, its in fingers_of(rig).items() if limb in limbs}
    return {limb: its for limb, its in lack.items() if its}


def off(context, rig, limbs) -> None:
    """Take away all of this on these arms' hands, whose own controls are about to go."""
    those = {f"{limb.split()[0]} {what}" for limb in limbs if limb.endswith("arm") for what in ("hand", *FINGERS)}
    posing._clear(context, rig, lambda whose, part: whose in those)


def add(context, rig) -> None:
    """Give the fingers of every hand that has controls theirs. They lie as the fingers rest, and are turned as those are now, so nothing moves. Fingers
    that are animated already go on so, until you turn their controls on."""
    lack = lacking(rig, posing.added(rig), posing.kept(rig))
    if not lack:
        return
    there, stand = hands(rig), {bone.name: bone.matrix.copy() for bone in rig.pose.bones}
    gone = {f"{limb.split()[0]} {what}" for limb, its in lack.items() for what in (*its, *(() if limb in there else ("hand", *FINGERS)))}
    posing._clear(context, rig, lambda whose, part: whose in gone)
    lack, there, limbs = lacking(rig, posing.added(rig), posing.kept(rig)), hands(rig), posing.kept(rig)
    made, bones, taken = hands_of(rig), rig.data.bones, {b.name for b in rig.data.bones}
    new, joined, marks, sets = [], set(), {}, {posing.CONTROLS: [], posing.WORKINGS: []}

    def fresh(name: str, whose: str, seen: bool = False) -> str:
        """A free name for one that's added, marked as what it's for, that's seen or not."""
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        marks[name] = whose
        sets[posing.CONTROLS if seen else posing.WORKINGS].append(name)
        return name
    for limb, its in lack.items():
        side, hand = limb.split()[0], bones[limbs[limb]["bones"][2]]
        if limb not in there:
            new.append((fresh(f"{limbs[limb]['hold']} (grip)", f"{side} hand|grip"), hand.name, posing._rigid(hand.matrix_local), hand.length * 0.3, False))
        for finger in its:
            one, whose = made[limb][finger], f"{side} {finger}"
            inside = bones[one.bones[0]].parent.name
            curl = f"{finger} curl.{side[0]}"
            new += [(fresh(curl, f"{whose}|curl", True), inside, one.frames[0], one.long[0], False), (fresh(f"{curl} (bend)", f"{whose}|bend"), inside, one.frames[0], one.long[0] * 0.5, False)]
            for n, (own, place, length) in enumerate(zip(one.bones, one.frames, one.long)):
                control = fresh(f"{finger} FK {n + 1}.{side[0]}", f"{whose}|fk {n}", True)
                before, little = fresh(f"{control} (turn)", f"{whose}|turn {n}"), posing._short(length)
                new.append((before, inside, place @ Matrix.Translation((0, -little, 0)), little, False) if n else (before, inside, place, length * 0.3, False))
                ends = one.joints[n + 1] if n + 1 == len(one.bones) else one.frames[n + 1] @ Vector((0, -posing._short(one.long[n + 1]), 0))
                lies = posing._frame(one.joints[n], ends - one.joints[n], one.hinge)
                new += [(control, before, lies, (ends - one.joints[n]).length, False), (fresh(f"{control} (as)", f"{whose}|fk as {n}"), control, posing._rigid(bones[own].matrix_local), length * 0.3, False)]
                joined |= {before, control} if n else set()
                inside = control
    grow(context, rig, new, joined)
    posing._marked(rig, sets, marks)
    names = {whose: name for name, whose in marks.items()}
    for limb, its in lack.items():
        side, hold = limb.split()[0], rig.pose.bones[limbs[limb]["hold"]]
        if limb not in there:
            _sliders(hold, 0.0 if any(posing._moving(rig, one.bones) for one in made[limb].values()) else 1.0)
            _grips(rig, hold, rig.pose.bones[names[f"{side} hand|grip"]])
        for finger in its:
            parts = {whose.partition("|")[2]: name for whose, name in names.items() if whose.startswith(f"{side} {finger}|")}
            _set(rig, hold, posing.added(rig)[0][f"{side} hand"]["grip"], finger, made[limb][finger], parts, posing.LIMBS[limb][3])
    rig.update_tag()
    context.view_layer.update()
    there = hands(rig)
    _stood(context, rig, [one for limb, its in lack.items() for finger, one in there[limb]["fingers"].items() if finger in its], stand)
    for limb in lack:
        _show(rig, there[limb])


def _sliders(hold, follow: float) -> None:
    """What a hand's ring has to close it by."""
    tips = {FIST: say("How far the fingers are closed"), THUMB: say("How far the thumb is closed"), SPREAD: say("How far apart the fingers are"),
            HELD: say("How far the fingers follow their controls")}
    for name, (least, first) in {FIST: (0.0, 0.0), THUMB: (0.0, 0.0), SPREAD: (-1.0, 0.0), HELD: (0.0, follow)}.items():
        hold[name] = first
        hold.id_properties_ui(name).update(min=least, max=1.0, soft_min=least, soft_max=1.0, default=float(name == HELD), description=tips[name])


def _grips(rig, hold, grip) -> None:
    """What takes the sliders: one way it's moved is how far the fingers are closed, another how far apart they are, and the third the thumb's."""
    for n, (name, least) in enumerate(((FIST, 0.0), (SPREAD, -1.0), (THUMB, 0.0))):
        posing._driven(rig, grip, ((hold, name),), ((least, least), (1.0, 1.0)), "location", n)


def _set(rig, hold, grip: str, finger: str, one: Finger, parts: dict, colour: tuple) -> None:
    """What bends one finger, and how its controls look. What it all comes to is on a bone that doesn't show, so that it's never more than closed."""
    pose = rig.pose.bones
    curl, bend, links = pose[parts["curl"]], pose[parts["bend"]], [pose[parts[f"fk {n}"]] for n in range(len(one.bones))]
    posing._bends(rig, bend, grip, "LOCATION", {"X": ("Z" if finger == "Thumb" else "X", (0.0, 1.0), (0.0, HALF))})
    if finger != "Thumb":
        for least, most, to in ((0.0, 1.0, (0.0, one.fans[0])), (-1.0, 0.0, (one.fans[1], 0.0))):
            posing._bends(rig, bend, grip, "LOCATION", {"Z": ("Y", (least, most), to)})
    posing._bends(rig, bend, curl.name, "ROTATION", {"X": ("X", (-FULL, FULL), (-HALF, HALF)), "Z": ("Z", (-ASIDE, ASIDE), (-ASIDE, ASIDE))})
    ends = bend.constraints.new("LIMIT_ROTATION")
    ends.name, ends.owner_space, ends.use_limit_x, ends.use_limit_z = posing.TAKES, "LOCAL", True, True
    ends.min_x, ends.max_x, ends.min_z, ends.max_z = -BACK / 2, HALF, -ASIDE, ASIDE
    for n, full in enumerate(one.closed):   # (in place of any turn of its own: Auto IK writes one on each bone it goes through)
        before = pose[parts[f"turn {n}"]]
        posing._bends(rig, before, bend.name, "ROTATION", {"X": ("X", (-HALF, HALF), (-full, full)), **({"Z": ("Z", (-ASIDE, ASIDE), (-ASIDE, ASIDE))} if not n else {})}, "REPLACE")
        before.ik_stiffness_x = before.ik_stiffness_y = before.ik_stiffness_z = 0.99   # (locked, it'd be taken for one that isn't turned)
    if one.to:
        posing._bends(rig, pose[parts["turn 0"]], bend.name, "ROTATION", {"Z": ("X", (-HALF, HALF), (-one.to, one.to))}, "BEFORE")
    for bone, n in ((curl, 0), *((link, n) for n, link in enumerate(links))):
        bone.rotation_mode, bone.lock_location, bone.lock_scale = "XYZ", (n == 0,) * 3, (True, True, True)   # (one that's joined can't be moved anyway, and Auto IK leaves alone what's locked)
        bone.lock_rotation = False, True, n > 0
        bone.lock_ik_y, bone.lock_ik_z = True, n > 0   # (a finger's middle and its tip bend one way)
        posing._colour(bone, colour)
    posing._round(curl, "curl", one.whole() * 0.6, None, colour)
    for own, (n, link) in zip(one.bones, enumerate(links)):
        posing._follow(rig, pose[own], parts[f"fk as {n}"], "COPY_ROTATION", hold, HELD)


def _stood(context, rig, those: list, stand: dict, keyed: bool = False) -> None:
    """Turn the joints of fingers for the avatar's own to be as they stand, whatever the sliders and the curls do. those: hands()' fingers, stand: {an own
    bone: where it is}."""
    pose = rig.pose.bones
    for n in range(len(JOINTS)):
        level = [(pose[one["fk"][n][0]], posing._as_it_is(rig, stand[one["bones"][n]], one["fk"][n][1], one["fk"][n][0])) for one in those if n < len(one["fk"])]
        for bone, _ in level:
            bone.matrix_basis = Matrix()
        context.view_layer.update()
        for bone, there in level:
            bone.rotation_euler = (bone.matrix.to_quaternion().inverted() @ there.to_quaternion()).to_euler("XYZ")
            if keyed:
                bone.keyframe_insert("rotation_euler")
        context.view_layer.update()


def show(rig, limb: str) -> None:
    """Nothing of a hand changes as its arm goes from one to the other."""


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """Nor has anything of it to be turned for that."""
    return [], []


def _show(rig, k: dict) -> None:
    """Show a hand's finger controls, or the avatar's own fingers: whichever turn them."""
    on = follows(rig, k)
    for one in k["fingers"].values():
        posing._hide(rig, one["curl"], not on)
        for own, (control, as_it) in zip(one["bones"], one["fk"]):
            posing._hide(rig, control, not on)
            posing._stand_in(rig, own, as_it, on)


# ----------------------------------------------------------------------------- using them

def follows(rig, k: dict) -> bool:
    """Do a hand's fingers follow their controls? k: one of hands()."""
    return float(rig.pose.bones[k["hold"]].get(HELD, 0.0)) > 0.5


def turn(context, rig, limb: str, on: bool) -> None:
    """Have a hand's fingers follow their controls, or turn by themselves, in the pose they're in; keyframed as posing.turn() is."""
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    k, pose = hands(rig)[limb], rig.pose.bones
    hold, those = pose[k["hold"]], list(k["fingers"].values())
    own, links = [bone for one in those for bone in one["bones"]], [control for one in those for control, _ in one["fk"]]
    keyed = posing._keyed(context, rig, [(hold, HELD)], [(pose[bone], posing._way(pose[bone])) for bone in (*own, *links)])
    stand = {bone: pose[bone].matrix.copy() for bone in own}
    if on:
        _stood(context, rig, those, stand, keyed)
    hold[HELD] = float(on)
    if keyed:
        hold.keyframe_insert(f'["{HELD}"]')
    rig.update_tag()
    context.view_layer.update()
    if not on:
        posing._turned(context, [(pose[bone], stand[bone]) for bone in own], keyed)
    posing._at_once(context, rig, [(hold, HELD)], keyed)
    _show(rig, k)


def strike(context, rig, limb: str, pose: str) -> None:
    """Put a hand in one of Hoard's own poses. All its fingers are as that has them: the sliders go back to nothing, and so does each joint's own turn."""
    k, bones, keyed = hands(rig)[limb], rig.pose.bones, context.scene.tool_settings.use_keyframe_insert_auto
    hold = bones[k["hold"]]
    for name in (FIST, THUMB, SPREAD):
        hold[name] = 0.0
        if keyed:
            hold.keyframe_insert(f'["{name}"]')
    for name, turn in _turns(k, limb, pose):
        bones[name].rotation_euler = turn
        if keyed:
            bones[name].keyframe_insert("rotation_euler")
    rig.update_tag()


def _turns(k: dict, limb: str, pose: str):
    """Each finger control of a hand's, and how far it's turned in a pose. k: one of hands()."""
    left = 1 if limb.startswith("Left") else -1   # (round the way the palm faces, one hand turns as the other does in a mirror)
    for finger, (curl, aside) in zip(FINGERS, POSES[pose]):
        if finger in k["fingers"]:
            one = k["fingers"][finger]
            yield one["curl"], (curl * FULL, 0.0, left * radians(aside))
            yield from ((control, (0.0, 0.0, 0.0)) for control, _ in one["fk"])


def keep(rig, called: dict) -> list:
    """Hoard's own poses as pose assets in this file, each for both hands, or for the one whose bones are selected as it's put on. called: {one of POSES:
    its name}. Those that are there already stay as they are. Returns the new ones."""
    there, out = hands(rig), []
    mine = {action.get(POSED) for action in _kept()}
    for pose, name in called.items():
        if _mark(there, pose) in mine:
            continue
        action = bpy.data.actions.new(name)
        action[POSED] = _mark(there, pose)
        curve = _curves(action, rig.name)
        for limb, k in there.items():
            for slider in (FIST, THUMB, SPREAD):
                curve(f'{rig.pose.bones[k["hold"]].path_from_id()}["{slider}"]', 0, 0.0)
            for bone, turn in _turns(k, limb, pose):
                for n, value in enumerate(turn):
                    curve(f"{rig.pose.bones[bone].path_from_id()}.rotation_euler", n, value)
        action.asset_mark()
        shown = action.preview_ensure()
        shown.image_size = (PICTURE, PICTURE)
        shown.image_pixels_float.foreach_set(_drawn(pose).ravel())
        out.append(action)
    return out


def _mark(there: dict, pose: str) -> str:
    """What a pose asset is known by: the pose, and the controls it's for. Two avatars whose controls have the same names share theirs."""
    names = sorted(name for k in there.values() for name in (k["hold"], *(one["curl"] for one in k["fingers"].values())))
    return f"{pose}|{crc32(chr(10).join(names).encode()):08x}"


def _kept() -> list:
    """The pose assets that were made here."""
    return [action for action in bpy.data.actions if POSED in action and action.library is None and action.asset_data is not None]


def _curves(action, name: str):
    """What gives an action a curve with one key on its first frame; from Blender 4.4 on, in a slot for an object of this name."""
    if hasattr(action, "layers"):
        strip = action.layers.new("Layer").strips.new(type="KEYFRAME")
        held = strip.channelbag(action.slots.new(id_type="OBJECT", name=name), ensure=True).fcurves
    else:
        held = action.fcurves

    def curve(path: str, which: int, value: float) -> None:
        """One of them."""
        held.new(path, index=which).keyframe_points.insert(1, value)
    return curve


def _drawn(pose: str) -> np.ndarray:
    """A pose's picture in the Asset Browser: a left hand from the palm's side, drawn from how far each finger is closed."""
    across, up = np.meshgrid((np.arange(PICTURE) + 0.5) / PICTURE, (np.arange(PICTURE) + 0.5) / PICTURE)
    out = np.zeros((PICTURE, PICTURE, 4), np.float32)

    def stroke(begins: tuple, ends: tuple, wide: float, shade: float) -> None:
        """A line with round ends, with a darker edge."""
        way = np.subtract(ends, begins)
        along = np.clip(((across - begins[0]) * way[0] + (up - begins[1]) * way[1]) / max(way @ way, 1e-9), 0, 1)
        far = np.hypot(across - begins[0] - along * way[0], up - begins[1] - along * way[1])
        for edge, tone in ((wide + 0.016, 0.1), (wide, shade)):
            over = np.clip((edge - far) * PICTURE, 0, 1)[..., None]
            out[:] = out * (1 - over) + np.array((tone, tone * 0.95, tone * 1.05, 1), np.float32) * over
    (curl, _), *four = POSES[pose]
    for n in (3, 2, 1, 0):   # (from the little finger)
        closed, aside = four[n]
        foot, long = (0.35 + 0.115 * n, 0.5), (0.36, 0.4, 0.37, 0.29)[n] * (1 - 0.8 * max(closed, 0))
        lean = radians(aside + (1 - closed) * (3, 0, -3, -7)[n])
        stroke(foot, (foot[0] - sin(lean) * long, foot[1] + cos(lean) * long), 0.05, 0.78)
    stroke((0.42, 0.28), (0.62, 0.28), 0.15, 0.78)
    stroke((0.37, 0.43), (0.68, 0.43), 0.07, 0.78)
    for n, (closed, _) in enumerate(four):   # (the tips of those that are closed lie on the palm)
        if closed > 0.6:
            stroke((0.35 + 0.115 * n, 0.5), (0.35 + 0.115 * n, 0.36), 0.05, 0.7)
    tip = (0.22, 0.62) if curl < 0 else (0.14 + 0.4 * curl, 0.5 - 0.17 * curl)
    stroke((0.34, 0.26), tip, 0.055, 0.84)
    return out


def forget(rig) -> None:
    """Take away the pose assets that were made for an avatar's controls, before those go: unless another avatar's have the same names, or you use one."""
    others = {_mark(hands(ob), pose) for ob in bpy.data.objects if ob != rig and ob.type == "ARMATURE" and posing.KEPT in ob for pose in POSES}
    mine = {_mark(hands(rig), pose) for pose in POSES} - others
    for action in _kept():
        if action[POSED] in mine and action.users <= int(action.use_fake_user):
            bpy.data.actions.remove(action)
