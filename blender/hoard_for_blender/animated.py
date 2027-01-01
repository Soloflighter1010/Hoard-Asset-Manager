"""What's animated in a file: the curves that something has, and having everything stay in the pose it's in while the scene is at other frames."""
from __future__ import annotations

import contextlib
import re

import bpy


def curves(one) -> list:
    """What's animated on something (an armature, a mesh's shape keys, a material…), by its own action."""
    data = one.animation_data
    return _of(data.action, getattr(data, "action_slot", None)) if data is not None and data.action is not None else []


def _of(action, slot) -> list:
    """An action's curves; from Blender 4.4 on, those for this one of its slots."""
    if not hasattr(action, "layers"):
        return list(action.fcurves)
    bags = [strip.channelbag(slot) for layer in action.layers for strip in layer.strips] if slot else []
    return [curve for bag in bags if bag is not None for curve in bag.fcurves]


def held(curve, frame: float, stops: bool) -> None:
    """Give a curve a keyframe where it already goes through on a frame, so that it stays as it is up to there, or from there on, whatever's keyframed on
    the other side. stops: it goes on from there all at once."""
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
            if stops:
                key.interpolation = "CONSTANT"
        elif key.co.x == were[0] and stops:
            key.handle_left_type, key.handle_right_type = were[1]
    curve.update()


@contextlib.contextmanager
def staying(context):
    """The scene can go to other frames and back in this, and what you've posed but haven't keyframed is as you left it."""
    scene, held = context.scene, []
    now, part = scene.frame_current, scene.frame_subframe
    for one in _animated():
        data = one.animation_data
        strips = [strip for track in data.nla_tracks for strip in track.strips if strip.action is not None]
        moved = curves(one) + [curve for strip in strips for curve in _of(strip.action, getattr(strip, "action_slot", None))]
        held += [(one, path, value) for path in dict.fromkeys(curve.data_path for curve in moved) if (value := _value(one, path)) is not None]
    try:
        yield
    finally:
        if (scene.frame_current, scene.frame_subframe) != (now, part):
            scene.frame_set(now, subframe=part)
        for one, path, value in held:
            if _value(one, path) != value:
                with contextlib.suppress(AttributeError, KeyError, TypeError, ValueError):   # (it's another file's, say)
                    _put(one, path, value)
        context.view_layer.update()


def _animated() -> list:
    """All in this file that has an animation."""
    kinds = [what.identifier for what in bpy.data.bl_rna.properties if what.type == "COLLECTION"]
    every = [one for kind in kinds for one in getattr(bpy.data, kind)]
    every += [one.node_tree for one in every if getattr(one, "node_tree", None) is not None]
    return [one for one in dict.fromkeys(every) if getattr(one, "animation_data", None) is not None]


def _value(one, path: str):
    """What's at a path of something's: a number, a name, or several numbers. None when there's nothing."""
    try:
        value = one.path_resolve(path)
    except ValueError:
        return None
    return value if isinstance(value, (bool, int, float, str)) else tuple(value) if hasattr(value, "__len__") else None


def _put(one, path: str, value) -> None:
    """Put it there."""
    at = re.fullmatch(r'(.*?)(?:\.?(\w+)|\["((?:[^"\\]|\\.)*)"\])', path, re.S)
    if at is None:
        raise ValueError(path)
    whose, name, own = at.groups()
    holder = one.path_resolve(whose) if whose else one
    if own is None:
        setattr(holder, name, value)
    else:
        holder[bpy.utils.unescape_identifier(own)] = value
