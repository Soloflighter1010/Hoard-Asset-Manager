"""What each control goes with: a hand with nothing, the circle on the floor, the hips, the chest or the head; a foot with the first three; an elbow or a
knee with its hand or foot too; the head with the chest or the circle; and what the eyes look at with any of the first five.

A bone that doesn't show is over each of them, in nothing itself, and a constraint has it go with one of those. Which is a number on the control, Goes
With, so it can be keyframed; choosing another here leaves the control where it is. A hand on a hip stays there as the body walks, and one on a wall
stays there as the body moves away.
An arm or a leg that's turned joint by joint (FK) goes with the body all the way, or not at all, or anything between: that's a number on its first bone.
"""
from __future__ import annotations

import bpy
from mathutils import Matrix

from . import gazing, posing
from .animated import curves
from .assembling import free_name, grow
from .contents import LONGEST_NAME
from .words import say

WITH = "Goes With"               # on a control: which of these it goes with
NOTHING, FLOOR, HIPS, CHEST, FACE, END = range(6)   # (the last is the hand or the foot of an elbow or a knee)
SAME = 1e-5                      # a control that's moved by less than this is where it was


def controls(rig, seen: tuple | None = None, limbs: dict | None = None) -> dict[str, dict]:
    """{a control: {what it can go with: the bone that is, or None for nothing}}, for those that have a choice. seen: posing.added()'s, limbs: kept()'s."""
    seen = seen or posing.added(rig)
    return {control: places for control, _, places in _could(rig, seen, posing.kept(rig, seen) if limbs is None else limbs).values() if WITH in rig.pose.bones[control]}


def _could(rig, seen: tuple, limbs: dict) -> dict[tuple[str, str], tuple[str, str, dict]]:
    """{(whose it is, which of its parts): (the control, what's moved for it, what it could go with)}. An elbow comes after its hand, that it can go with."""
    whole, top = posing.body(rig, seen), posing.head(rig, seen)
    parts = whole.get("parts", {})
    back, root = next((parts[part] for part in reversed(posing.BACK) if part in parts), None), whole.get("root")
    low = {NOTHING: None, **({FLOOR: root} if root else {}), **({HIPS: parts["Hips"][2]} if parts else {})}
    chest, its_head = {CHEST: back[2]} if back else {}, {FACE: parts["Head"][2]} if "Head" in parts else {}
    out = {}
    for limb, k in limbs.items():
        arm = limb.endswith("arm")
        out[_whose(limb), "hold"] = k["hold"], k["hold"], {**low, **(chest | its_head if arm else {})}
        out[_whose(limb), "aim"] = k["aim"], k["aim"], {**low, **(chest if arm else {}), END: k["hold"]}
    if top and top["goes"] and back and root:   # (by its control: its own bone leans to the head, that can't go with what goes with it)
        out[posing.HEAD, "space"] = top["hold"], top["goes"], {FLOOR: root, CHEST: back[0]}
    ball, face = (seen[0].get(gazing.WHOSE, {}).get(part) for part in ("hold", "head"))
    if ball and face:   # (by where the head is before it turns to this)
        out[gazing.WHOSE, "space"] = ball, ball, {**low, **chest, FACE: face}
    return {which: one for which, one in out.items() if len(one[2]) > 1}


def _whose(limb: str) -> str:
    """Whose what's over a limb's controls is, as it's marked."""
    return f"{limb} space"


def _over(rig, control: str, bone: str, places: dict, over: str | None) -> bool:
    """Is a control held by what goes with all it could?"""
    its = rig.pose.bones[over].constraints if over else ()
    return (WITH in rig.pose.bones[control] and rig.data.bones[bone].parent is not None and rig.data.bones[bone].parent.name == over
            and any(c.type == "ARMATURE" and {t.subtarget for t in c.targets} == {at for at in places.values() if at} for c in its))


def _loose(rig, seen: tuple, limbs: dict) -> list[str]:
    """The limbs whose joined bones could go on facing where they did, and can't."""
    root, out = posing.body(rig, seen).get("root"), []
    for limb, k in limbs.items():
        there = seen[0].get(limb, {})
        joint, still = there.get("fk joint"), there.get("fk still")
        if root and k["fk"] and joint and rig.data.bones[joint].parent and not (
                still and posing.ALONG in rig.pose.bones[k["fk"][0][0]] and any(getattr(c, "subtarget", "") == root for c in rig.pose.bones[still].constraints)):
            out.append(limb)
    return out


def _unseen(rig, top: dict) -> bool:
    """Does the neck take its share of how the head's ring is turned in what it goes with, and not of how it's turned from the chest? top: posing.head()'s."""
    if not top or not top["goes"] or not top["top"] or not top["bend"]:
        return False
    follows = lambda bone: {c.subtarget for c in rig.pose.bones[bone].constraints if c.type == "COPY_ROTATION"}   # noqa: E731
    return not top["seen"] or follows(top["seen"]) != {top["hold"]} or top["seen"] not in follows(top["bend"][0])


def lacking(rig, seen: tuple, limbs: dict) -> list:
    """Those of an avatar's controls that could go with something else, and can't."""
    return [*(which for which, one in _could(rig, seen, limbs).items() if not _over(rig, *one, seen[0].get(which[0], {}).get(which[1]))), *_loose(rig, seen, limbs),
            *([posing.HEAD] if _unseen(rig, posing.head(rig, seen)) else [])]


# ----------------------------------------------------------------------------- adding them

def add(context, rig) -> None:
    """Let each of an avatar's controls go with what you choose. Each goes with what it did, so nothing moves."""
    seen = posing.added(rig)
    limbs = posing.kept(rig, seen)
    could, loose = _could(rig, seen, limbs), _loose(rig, seen, limbs)
    lack = [which for which, one in could.items() if not _over(rig, *one, seen[0].get(which[0], {}).get(which[1]))]
    if lack:
        _hold(context, rig, {which: could[which] for which in lack}, posing.body(rig, seen).get("root"))
    if loose:
        _turn_free(context, rig, limbs, loose, posing.body(rig, seen)["root"])
    if _unseen(rig, posing.head(rig)):
        _see(context, rig, posing.head(rig))


def _hold(context, rig, those: dict, root: str | None) -> None:
    """Put something over each of these controls that goes with what it's to. those: _could()'s."""
    bones, went, stand = rig.data.bones, {}, {control: rig.pose.bones[control].matrix.copy() for control, *_ in those.values()}
    for which, (control, bone, places) in those.items():
        chosen, inside = rig.pose.bones[control].get(WITH), bones[bone].parent
        went[which] = chosen if chosen in places else CHEST if which[0] == posing.HEAD else FACE if which[0] == gazing.WHOSE else FLOOR if root and inside is not None and inside.name == root else NOTHING
    posing._clear(context, rig, lambda whose, part: (whose, part) in those)
    bones, taken, new, under, marks, sets = rig.data.bones, {b.name for b in rig.data.bones}, [], {}, {}, {posing.WORKINGS: []}
    for (whose, part), (control, bone, _) in those.items():
        under[bone] = name = free_name(taken, f"{control} (goes with what)", LONGEST_NAME)
        taken.add(name)
        marks[name] = f"{whose}|{part}"
        sets[posing.WORKINGS].append(name)
        new.append((name, None, bones[bone].matrix_local.copy(), bones[bone].length * 0.5, False))
    grow(context, rig, new, (), under)
    posing._marked(rig, sets, marks)
    names, pose = {whose: name for name, whose in marks.items()}, rig.pose.bones
    for which, (control, _, places) in those.items():
        hold = pose[control]
        hold[WITH] = went[which]
        hold.id_properties_ui(WITH).update(min=0, max=END, soft_min=0, soft_max=END, default=went[which], description=say(
            "What this goes with: 0 nothing, 1 the circle on the floor, 2 the hips, 3 the chest, 4 the head, 5 its hand or foot. Change it in Hoard's panel to keep it where it is"))
        goes = pose[names["|".join(which)]].constraints.new("ARMATURE")
        goes.name = posing.TAKES
        for what, bone in places.items():
            if bone:
                target = goes.targets.new()
                target.target, target.subtarget = rig, bone
                posing._driven(rig, target, ((hold, WITH),), ((what - 1, 0.0), (what, 1.0), (what + 1, 0.0)), "weight")
    rig.update_tag()
    context.view_layer.update()
    for control, there in stand.items():
        _put(context, pose[control], there)


def _put(context, bone, there: Matrix, keyed: bool = False) -> None:
    """Have a control be where it was, when it isn't, and keyframe that if need be. One that can't be turned isn't."""
    turns = not all(bone.lock_rotation)
    if max(abs(a - b) for r, s in zip(bone.matrix, there) for a, b in zip(r, s)) > SAME * max(1.0, there.translation.length):
        way, size = getattr(bone, posing._way(bone)).copy() if not turns and bone.rotation_mode != "AXIS_ANGLE" else None, bone.scale.copy()
        bone.matrix = there
        bone.scale = size
        if way is not None:
            setattr(bone, posing._way(bone), way)
    for what in ("location", *((posing._way(bone),) if turns else ())) if keyed else ():   # (at once: what's animated goes back to its keys otherwise)
        bone.keyframe_insert(what)
    context.view_layer.update()


def _turn_free(context, rig, limbs: dict, those: list, root: str) -> None:
    """Have the joined bones of these limbs go with the body as far as a number says: all the way at first."""
    bones, there, taken = rig.data.bones, posing.added(rig)[0], {b.name for b in rig.data.bones}
    new, under, marks, sets = [], {}, {}, {posing.WORKINGS: []}
    for limb in those:
        if "fk still" in there[limb]:   # (it's there, but what it goes by was deleted)
            continue
        joint = bones[there[limb]["fk joint"]]
        name = under[joint.name] = free_name(taken, f"{limbs[limb]['fk'][0][0]} (goes with)", LONGEST_NAME)
        taken.add(name)
        marks[name] = f"{limb}|fk still"
        sets[posing.WORKINGS].append(name)
        new.append((name, joint.parent.name, Matrix.LocRotScale(joint.tail_local, bones[root].matrix_local.to_quaternion(), None), limbs[limb]["far"] * 0.1, False))   # (so that it can be turned as that is)
    if new:
        grow(context, rig, new, (), under)
        posing._marked(rig, sets, marks)
    there, pose = posing.added(rig)[0], rig.pose.bones
    for limb in those:
        first, still = pose[limbs[limb]["fk"][0][0]], pose[there[limb]["fk still"]]
        for c in [c for c in still.constraints if c.name.startswith(posing.TAKES)]:
            c.driver_remove("influence")
            still.constraints.remove(c)
        if posing.ALONG not in first:
            posing._shares(first, {posing.ALONG: 1.0})
        posing._takes(rig, still, root, ((first, posing.ALONG),), points=((0.0, 1.0), (1.0, 0.0)))
    rig.update_tag()
    context.view_layer.update()


def _see(context, rig, top: dict) -> None:
    """Have the neck take its share of how the head's ring is turned from the chest, whatever that goes with."""
    posing._clear(context, rig, lambda whose, part: (whose, part) == (posing.HEAD, "seen"))
    bones = rig.data.bones
    ring, name = bones[top["hold"]], free_name({b.name for b in bones}, f"{top['hold']} (from the chest)", LONGEST_NAME)
    grow(context, rig, [(name, top["top"][0], ring.matrix_local.copy(), ring.length * 0.4, False)])
    posing._marked(rig, {posing.WORKINGS: [name]}, {name: f"{posing.HEAD}|seen"})
    pose = rig.pose.bones
    sees = pose[name].constraints.new("COPY_ROTATION")
    sees.name, sees.target, sees.subtarget, sees.owner_space, sees.target_space = posing.TAKES, rig, top["hold"], "POSE", "POSE"
    neck = pose[top["bend"][0]]
    for c in [c for c in neck.constraints if c.type == "COPY_ROTATION" and c.name.startswith(posing.TAKES)]:
        c.driver_remove("influence")
        neck.constraints.remove(c)
    posing._takes(rig, neck, name, ((pose[top["hold"]], posing.NECK),), local=True)
    rig.update_tag()
    context.view_layer.update()


def off(context, rig, limbs) -> None:
    """Take away what's over these limbs' controls. They stay where they are, and remember what they went with."""
    those = {_whose(limb) for limb in limbs}
    over = [bone for bone in rig.data.bones if str(bone.get(posing.PART, "")).partition("|")[0] in those]
    stand = {kid.name: rig.pose.bones[kid.name].matrix.copy() for bone in over for kid in bone.children}
    if not over:
        return
    posing._clear(context, rig, lambda whose, part: whose in those)
    for name, there in stand.items():
        _put(context, rig.pose.bones[name], there)


def show(rig, limb: str) -> None:
    """Nothing of this shows."""


def steady(rig, limb: str, ik: bool | None) -> tuple[list, list]:
    """Nor has anything of it to be turned as a limb goes from one to the other."""
    return [], []


def forget(rig) -> None:
    """Nothing of it is left but its bones."""


# ----------------------------------------------------------------------------- using them

def go(context, rig, those, to: int) -> int:
    """Have these controls go with something else from now on, and stay where they are. How many did. Keyframed when Blender does that by itself, and
    when a control is animated already: what comes before stays as it was, and on each keyframe after this one it's where it was too."""
    rig.data.pose_position = "POSE"
    context.view_layer.update()
    pose, scene = rig.pose.bones, context.scene
    there = [pose[control] for control, places in controls(rig).items() if control in those and to in places and pose[control][WITH] != to]
    if not there:
        return 0
    (keys, same), frame = _keys(rig, there), scene.frame_current
    keyed = scene.tool_settings.use_keyframe_insert_auto or any(keys.values())
    stand, later = {frame: [(bone, bone.matrix.copy()) for bone in there]}, sorted({key for its in keys.values() for key in its if key > frame})
    for key in later:
        scene.frame_set(int(key), subframe=key % 1)
        stand[key] = [(bone, bone.matrix.copy()) for bone in there if key in keys[bone.name]]
    if later:
        scene.frame_set(frame)
    if keyed and (frame > scene.frame_start or any(key < frame for its in keys.values() for key in its)):
        _break(rig, frame - 1, there)
    for bone in there:
        bone[WITH] = to
        for key in (frame, *same[bone.name]) if keyed else ():
            bone.keyframe_insert(f'["{WITH}"]', frame=key)
    rig.update_tag()
    context.view_layer.update()
    posing._at_once(context, rig, [(bone, WITH) for bone in there], keyed)
    for key, its in stand.items():
        if key != frame:
            scene.frame_set(int(key), subframe=key % 1)
        for bone, was in its:
            _put(context, bone, was, keyed)
    if later:
        scene.frame_set(frame)
    return len(there)


def _moves(bone) -> tuple:
    """What of a control can be keyframed: where it is, and how it's turned if it can be."""
    return ("location",) if all(bone.lock_rotation) else ("location", posing._way(bone))


def _keys(rig, those: list) -> tuple[dict, dict]:
    """{a control: the frames it has keyframes on}, up to where it goes with something else already; and {a control: those after this frame on which what it
    goes with is keyframed as what it is now}, up to there."""
    paths = {posing._path(bone, what): bone.name for bone in those for what in _moves(bone)}
    switches = {posing._path(bone, f'["{WITH}"]'): bone.name for bone in those}
    out: dict[str, set] = {bone.name: set() for bone in those}
    now_with, ends, same = {bone.name: bone[WITH] for bone in those}, {}, {bone.name: [] for bone in those}
    now = bpy.context.scene.frame_current
    for curve in curves(rig):
        frames = [key.co.x for key in curve.keyframe_points]
        if curve.data_path in switches:
            bone = switches[curve.data_path]
            ends[bone] = min((key.co.x for key in curve.keyframe_points if key.co.x > now and round(key.co.y) != now_with[bone]), default=float("inf"))
            same[bone] = [frame for frame in frames if now < frame < ends[bone]]
        elif curve.data_path in paths:
            out[paths[curve.data_path]] |= set(frames)
    return {bone: sorted(frame for frame in its if frame < ends.get(bone, float("inf"))) for bone, its in out.items()}, same


def _break(rig, frame: int, those: list) -> None:
    """Keep controls as they are up to a frame, whatever they're given after it: their curves go through the same places, and stop there."""
    paths = {posing._path(bone, what) for bone in those for what in _moves(bone)}
    there = {curve.data_path for curve in curves(rig)}
    for bone in those:
        for what in (*_moves(bone), f'["{WITH}"]'):
            if posing._path(bone, what) not in there:
                bone.keyframe_insert(what, frame=frame)
    for curve in curves(rig):
        if curve.data_path in paths or curve.data_path in {posing._path(bone, f'["{WITH}"]') for bone in those}:
            points = curve.keyframe_points
            around = [max((key for key in points if key.co.x < frame), key=lambda key: key.co.x, default=None), min((key for key in points if key.co.x > frame), key=lambda key: key.co.x, default=None)]
            were = around[1].co.x if around[1] else None, around[1] and (around[1].handle_left_type, around[1].handle_right_type)
            for key in around:   # (Blender keeps a curve's shape as a key goes into it only between handles it doesn't place itself)
                if key is not None:
                    key.handle_left_type = key.handle_right_type = "FREE"
            if not any(key.co.x == frame for key in points):
                points.insert(frame, curve.evaluate(frame), options={"FAST"})
            for key in points:
                if key.co.x == frame:
                    key.handle_left_type = key.handle_right_type = "FREE"
                    key.interpolation = "CONSTANT"
                elif key.co.x == were[0]:
                    key.handle_left_type, key.handle_right_type = were[1]
            curve.update()
