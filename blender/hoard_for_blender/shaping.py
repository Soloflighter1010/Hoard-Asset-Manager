"""A model's shape keys as Unity has them. Blender's importers name them after another part of the file than Unity does, leave some
out (one that's reached through others stops Blender 4.4's importer, and all that come after are lost), and take each to be all there
at 100, where a file can say 1000: ten times stronger than in Unity.

So once Blender has brought a model in, its shape keys are checked against the file (shared/fbxparts.py), and made again from it when
they aren't what Unity would have. How strong one is set is kept within what Unity shows, unless you'd rather not.
"""
from __future__ import annotations

import numpy as np

from .shared import fbxparts

LONGEST = 63                     # bytes in a shape key's name
FULL = "hoard_full"              # on a mesh's shape keys: {the name of one that isn't all there at 100 in Unity: where it is}
FREE = "hoard_free"              # on a mesh's shape keys: whether they may go past what Unity shows
MOST = 10.0                      # as far as Blender lets one go


def clipped(name: str) -> str:
    """A name as Blender has it."""
    return name.encode("utf-8")[:LONGEST].decode("utf-8", "ignore")


def find(ob, name: str):
    """A mesh's shape key by its name in Unity, or None."""
    keys = ob.data.shape_keys if ob.type == "MESH" else None
    return (keys.key_blocks.get(name) or keys.key_blocks.get(clipped(name))) if keys else None


def put(ob, key, weight: float) -> bool:
    """Set a shape key to a weight as Unity has it, 0 to 100. Whether that's past what Unity shows."""
    keys = ob.data.shape_keys
    held = keys.get(FULL)
    full = float(held.get(key.name, 100.0)) if held else 100.0
    value, most = (weight / 100, full / 100) if full >= 100 else (weight / full, 1.0)
    past = not -1e-4 <= value <= most + 1e-4
    if not keys.get(FREE):
        value = min(max(value, 0.0), most)
    value = min(max(value, -MOST), MOST)
    key.slider_min, key.slider_max = min(key.slider_min, value, 0.0), max(key.slider_max, value, min(most, MOST))
    key.value = value
    return past


def weight(ob, key) -> float:
    """How far on a shape key is, as Unity has it."""
    held = ob.data.shape_keys.get(FULL)
    return key.value * min(float(held.get(key.name, 100.0)) if held else 100.0, 100.0)


def begin(objects, within: bool) -> None:
    """Whether what a model came with keeps its shape keys within what Unity shows."""
    for ob in objects:
        keys = ob.data.shape_keys if ob.type == "MESH" else None
        if keys is None:
            continue
        if not within:
            keys[FREE] = True
        for key in keys.key_blocks[1:] if within else ():
            put(ob, key, weight(ob, key))


def mend(data: bytes, objects: list) -> None:
    """Make the shape keys of these, that a model's file was just brought in as, what Unity has."""
    try:
        meshes = fbxparts.shape_keys(data)
    except fbxparts.NotAModel:
        return
    left = {ob.data: ob for ob in objects if ob.type == "MESH"}
    for name, points, shapes in meshes:
        if not len(points) or len(points) % 3:
            continue
        base, short = np.array(points, dtype=np.float64).reshape(-1, 3), clipped(name)
        alike = sorted((ob for ob in left.values() if len(ob.data.vertices) == len(base)), key=lambda ob: not ob.name.startswith(short[:59]))
        for ob in alike:
            now = _points(ob)
            way = _laid(base, now)
            if way is not None:
                del left[ob.data]
                if not _right(ob, shapes):
                    _made_again(ob, now, way, shapes)
                break


def _points(ob) -> np.ndarray:
    """Where a mesh's points are."""
    flat = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
    ob.data.vertices.foreach_get("co", flat)
    return flat.reshape(-1, 3).astype(np.float64)


def _laid(mine: np.ndarray, theirs: np.ndarray) -> np.ndarray | None:
    """How a model's own points were turned and sized to be these: a 3 by 3 matrix, or None when they aren't the same points."""
    a, b = mine - mine.mean(0), theirs - theirs.mean(0)
    u, d, vt = np.linalg.svd(b.T @ a)
    if d[0] <= 0:
        return np.eye(3) if np.abs(a).max() < 1e-9 and np.abs(b).max() < 1e-9 else None
    turn = np.diag([1, 1, np.sign(np.linalg.det(u) * np.linalg.det(vt)) if d[2] < 1e-6 * d[0] else 1]) # (flat: it's turned, not mirrored)
    way = u @ turn @ vt * (np.sqrt((b ** 2).sum() / max((a ** 2).sum(), 1e-30)))
    return way if np.abs(a @ way.T - b).max() < 1e-3 * max(np.abs(b).max(), 1e-9) else None


def _right(ob, shapes: list) -> bool:
    """Are a mesh's shape keys what Unity has already? As they nearly always are."""
    keys = ob.data.shape_keys.key_blocks[1:] if ob.data.shape_keys else []
    return [k.name for k in keys] == [clipped(s.name) for s in shapes] and not any(k.vertex_group for k in keys) and all(s.full == 100.0 and s.steps == 1 for s in shapes)


def _made_again(ob, base: np.ndarray, way: np.ndarray, shapes: list) -> None:
    """A mesh's shape keys, from the file, with the animation they had. way: from its space to the mesh's."""
    held = ob.data.shape_keys.animation_data if ob.data.shape_keys else None
    action, slot = (held.action, getattr(held, "action_slot", None)) if held else (None, None)
    if ob.data.shape_keys:
        ob.shape_key_clear()
    ob.shape_key_add(name="Basis", from_mix=False)
    full = {}
    for shape in shapes:
        which, far = shape.moves()
        key = ob.shape_key_add(name=shape.name, from_mix=False)
        key.value = 0.0
        if len(which):
            which, far = np.array(which), np.array(far, dtype=np.float64).reshape(-1, 3)
            kept = (which >= 0) & (which < len(base)) & np.isfinite(far).all(1)
            co = base.copy()
            np.add.at(co, which[kept], far[kept] @ way.T * min(100.0 / shape.full, 1.0))
            key.data.foreach_set("co", co.astype(np.float32).ravel())
        if shape.full != 100.0:
            full[key.name] = shape.full
    ob.data.shape_keys.use_relative = True
    if full:
        ob.data.shape_keys[FULL] = full
    if action is not None:
        held = ob.data.shape_keys.animation_data_create()
        held.action = action
        if slot is not None:   # (from Blender 4.4 on)
            held.action_slot = slot
    for shape, key in zip(shapes, ob.data.shape_keys.key_blocks[1:]):
        if shape.percent:
            put(ob, key, shape.percent)
