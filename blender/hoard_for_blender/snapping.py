"""A limb, a tail, the back or the head from IK to FK or back over a range of frames, in the poses it's in on each of them; and keyframes on every control.

First, each frame is gone to and the limb turned there, as posing.turn() does it on one, and what that changed is noted and put back, so that nothing that's
noted on one frame changes another. Only then is it all keyframed. What's before the range and after it stays as it was.
"""
from __future__ import annotations

import bpy
from mathutils import Euler, Quaternion

from . import pivoting, posing, riding, sorting
from .animated import curves, held

SWITCHES = (posing.IK, posing.FOLLOW)   # what goes from one to the other at once, not little by little
MOST = 2000                      # frames at once
CLOSE = 1e-6                     # a number that's changed by less than this hasn't


def frames_in(rig, first: int, last: int, every: bool) -> list[float]:
    """The frames to do: each that anything of this armature has a keyframe on, and the first and the last; or every one."""
    if every:
        return [float(n) for n in range(first, last + 1)]
    return sorted({float(first), float(last), *(round(key.co.x, 3) for curve in curves(rig) for key in curve.keyframe_points if first < key.co.x < last)})


def snap(context, rig, limb: str, ik: bool, first: int, last: int, every: bool = False, went=lambda part: None) -> int:
    """Have a limb follow its control (ik) or its joined bones from one frame to another, keyframed there in the poses it's in. How many frames it did. went:
    told how far it is, 0 to 1."""
    scene, auto = context.scene, context.scene.tool_settings.use_keyframe_insert_auto
    now, frames = (scene.frame_current, scene.frame_subframe), frames_in(rig, first, last, every)[:MOST]
    before = _stands(rig)
    scene.tool_settings.use_keyframe_insert_auto = False
    then, after = {}, {}   # {a frame: {(a bone, what of it): its numbers}}, as they were and as they're to be
    try:
        for n, frame in enumerate(frames):
            scene.frame_set(int(frame // 1), subframe=frame % 1)
            then[frame] = _stands(rig)
            posing.turn(context, rig, limb, ik)
            after[frame] = _stands(rig)
            _put(rig, then[frame])
            went((n + 1) / len(frames) * 0.9)
        those = [which for which, value in after[frames[0]].items() if any(_far(after[frame][which], then[frame][which]) for frame in frames)]
        _key(rig, those, frames, after, before, scene)
    finally:
        scene.tool_settings.use_keyframe_insert_auto = auto
        scene.frame_set(now[0], subframe=now[1])
    posing.shown(rig, limb)
    went(1.0)
    return len(frames)


def _stands(rig) -> dict:
    """{(a bone, what of it): its numbers}, for all that turning a limb may change: the controls, and the avatar's own bones."""
    out = {}
    for bone in rig.pose.bones:
        way = posing._way(bone)
        out[bone.name, "location"], out[bone.name, way] = tuple(bone.location), tuple(getattr(bone, way))
        if posing.PART in bone.bone:
            for switch in SWITCHES:
                if switch in bone:
                    out[bone.name, f'["{switch}"]'] = float(bone[switch]),
    return out


def _far(a: tuple, b: tuple) -> bool:
    """Is one of these further from the other than nothing?"""
    return max(abs(x - y) for x, y in zip(a, b)) > CLOSE


def _put(rig, stands: dict) -> None:
    """Have each of these be so again, if it isn't."""
    for (name, what), value in stands.items():
        bone = rig.pose.bones[name]
        if what.startswith("["):
            if bone[what[2:-2]] != value[0]:
                bone[what[2:-2]] = value[0]
        elif tuple(getattr(bone, what)) != value:
            setattr(bone, what, value)


def _key(rig, those: list, frames: list, after: dict, before: dict, scene) -> None:
    """Keyframe what changed on each of these frames, and a switch on the first. those: [(a bone, what of it)]. before: what each was before any of it, for
    those without keyframes."""
    first, last, paths = frames[0], frames[-1], {posing._path(rig.pose.bones[name], what): (name, what) for name, what in those}
    there: dict[str, list] = {}
    for curve in curves(rig):
        there.setdefault(curve.data_path, []).append(curve)
    keys = [key.co.x for its in there.values() for curve in its for key in curve.keyframe_points]
    ends = ([first - 1] if first > scene.frame_start or min(keys, default=first) < first else []) + ([last + 1] if last < scene.frame_end or max(keys, default=last) > last else [])
    _put(rig, {which: before[which] for which in those})
    for path, (name, what) in paths.items():
        for frame in ends:
            for curve in there.get(path, ()):
                held(curve, frame, frame < first)
            if path not in there:
                rig.pose.bones[name].keyframe_insert(what, frame=frame)
    for curve in curves(rig):
        if curve.data_path in paths:
            for key in [key for key in curve.keyframe_points if first <= key.co.x <= last][::-1]:
                curve.keyframe_points.remove(key)
    for (name, what), bone in ((which, rig.pose.bones[which[0]]) for which in those):
        was = None
        for frame in frames[:1] if what.startswith("[") else frames:
            was = _near(after[frame][name, what], was, what, bone)
            _put(rig, {(name, what): was})
            bone.keyframe_insert(what, frame=frame)
    for curve in curves(rig):
        if curve.data_path in paths:
            if curve.data_path.endswith('"]'):
                for key in curve.keyframe_points:
                    if first - 1 <= key.co.x <= last + 1:
                        key.interpolation = "CONSTANT"
            curve.update()


def _near(value: tuple, was: tuple | None, what: str, bone) -> tuple:
    """The same turn as numbers nearest those on the frame before, so that it goes the short way between them."""
    if was is None:
        return value
    if what == "rotation_quaternion":
        return value if Quaternion(value).dot(Quaternion(was)) >= 0 else tuple(-v for v in value)
    if what == "rotation_euler":
        turn = Euler(value, bone.rotation_mode)
        turn.make_compatible(Euler(was, bone.rotation_mode))
        return tuple(turn)
    return value


# ----------------------------------------------------------------------------- every control

def keyable(rig) -> list[tuple[str, str]]:
    """Each of an avatar's controls, and what of it can be keyframed: [(a control, what of it)]: where it is and how it's turned, unless it can't be, what it
    follows, what it goes with, and how much of it others take."""
    out, pose = [], rig.pose.bones
    for name in [bone.name for its in sorting.parts(rig).values() for bone in its.bones if posing.PART in bone]:
        bone = pose[name]
        if not all(bone.lock_location) and not bone.bone.use_connect:
            out.append((name, "location"))
        if not all(bone.lock_rotation):
            out.append((name, posing._way(bone)))
        out += [(name, f'["{number}"]') for number in (*SWITCHES, riding.WITH, pivoting.ROUND, *posing.SHARES) if number in bone]
    return out


def key_all(rig) -> int:
    """Keyframe all of that here. How many controls it has."""
    those = keyable(rig)
    for name, what in those:
        rig.pose.bones[name].keyframe_insert(what)
    now, switches = bpy.context.scene.frame_current, {posing._path(rig.pose.bones[name], what) for name, what in those if what[2:-2] in SWITCHES}
    for curve in curves(rig):
        for key in curve.keyframe_points if curve.data_path in switches else ():
            if key.co.x == now:
                key.interpolation = "CONSTANT"
    return len({name for name, _ in those})


class HOARD_KSI_controls(bpy.types.KeyingSetInfo):
    """All of an avatar's pose controls, as one of Blender's keying sets: it can be chosen in the Timeline, for I and for Auto Keying."""
    bl_idname = "hoard_controls"
    bl_label = "Hoard Pose Controls"
    bl_description = "Keyframe every one of an avatar's pose controls, what each follows and what it goes with"

    def poll(self, context):
        """Only for an avatar that has some."""
        rig = posing.rig_of(context.active_object)
        return rig is not None and posing.KEPT in rig

    def iterator(self, context, ks):
        """The avatar you've selected."""
        self.generate(context, ks, posing.rig_of(context.active_object))

    def generate(self, context, ks, data):
        """Each in a group by its control's name."""
        for name, what in keyable(data):
            ks.paths.add(data, posing._path(data.pose.bones[name], what), group_method="NAMED", group_name=name)
