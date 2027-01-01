"""What an avatar's meshes have on some of its bones, as it rests: where a sole touches the floor, how long a claw is, how thick a palm.

Its bones don't say: a finger's last one ends anywhere, and a foot's at the ankle. Only read, never changed.
"""
from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MOST = 0.5                       # a point is on the bone that has more of it than this


class Flesh:
    """points: where each is, in the armature, as it rests. on: {a bone: which of them are on it}. faces: each one's points, those of them that are all
    on these bones."""

    def __init__(self, points: np.ndarray, on: dict, faces: list):
        self.points, self.on, self.faces = points, on, faces

    def of(self, *bones: str) -> np.ndarray:
        """Where those are that are on any of these bones."""
        which = [self.on[bone] for bone in bones if bone in self.on]
        return self.points[np.concatenate(which)] if which else np.empty((0, 3))

    def surface(self, *bones: str, moved: np.ndarray | None = None, where=None) -> BVHTree | None:
        """The skin on these bones, to ask how near something is to it, and on which side; moved: where its points are now; where: whether a place is part
        of what you ask for. None when they've none."""
        points = self.points if moved is None else moved
        those = set(np.concatenate([self.on[bone] for bone in bones if bone in self.on] or [np.empty(0, int)]).tolist())
        faces = [face for face in self.faces if all(n in those for n in face) and (where is None or where(Vector(points[face].mean(axis=0))))]
        if not faces:
            return None
        number = {n: i for i, n in enumerate(sorted(those))}
        return BVHTree.FromPolygons([Vector(points[n]) for n in number], [[number[n] for n in face] for face in faces])


def on(rig, bones) -> Flesh:
    """What the meshes that show have on these bones; or those that don't, when none that shows has any."""
    bones = set(bones)
    worn = [ob for ob in bpy.data.objects if ob.type == "MESH" and ob.find_armature() == rig and any(group.name in bones for group in ob.vertex_groups)]
    shown = [ob for ob in worn if ob.visible_get()]
    for those in (shown, worn):
        found = [one for one in (_on(rig, ob, bones) for ob in those) if one is not None]
        if found:
            break
    else:
        return Flesh(np.empty((0, 3)), {}, [])
    points, those, faces, before = [], {}, [], 0
    for at, which, its in found:
        points.append(at)
        for bone, numbers in which.items():
            those.setdefault(bone, []).append(numbers + before)
        faces += [[n + before for n in face] for face in its]
        before += len(at)
    return Flesh(np.concatenate(points), {bone: np.concatenate(numbers) for bone, numbers in those.items()}, faces)


def _on(rig, ob, bones: set):
    """One mesh's: its points, {a bone: which are on it}, and the faces there. None when it has none there."""
    mesh, groups = ob.data, {group.index: group.name for group in ob.vertex_groups if group.name in bones}
    at = np.empty(len(mesh.vertices) * 3, np.float32)
    mesh.vertices.foreach_get("co", at)
    at = at.reshape(-1, 3).astype(float)
    keys = mesh.shape_keys
    if keys is not None and keys.use_relative:   # (as its shape keys have it now: a longer claw, say)
        shape = at.copy()
        for key in keys.key_blocks:
            if key.value and not key.mute and key.relative_key is not None and key.relative_key != key:
                one, other = (np.empty(len(at) * 3, np.float32) for _ in range(2))
                key.data.foreach_get("co", one)
                key.relative_key.data.foreach_get("co", other)
                shape += key.value * (one - other).reshape(-1, 3)
        at = shape
    to = rig.matrix_world.inverted_safe() @ ob.matrix_world
    at = at @ np.array(to.to_3x3()).T + np.array(to.translation)
    near = _near(rig, at, set(groups.values()))
    on: dict[str, list] = {}
    for n in np.flatnonzero(near).tolist():
        for group in mesh.vertices[n].groups:
            if group.weight > MOST and group.group in groups:
                on.setdefault(groups[group.group], []).append(n)
                break
    if not on:
        return None
    held = {n for numbers in on.values() for n in numbers}
    turned = to.determinant() < 0   # (seen in a mirror, its skin would be inside out)
    faces = [list(face.vertices)[::-1 if turned else 1] for face in mesh.polygons if near[face.vertices[0]] and held.issuperset(face.vertices)]
    return at, {bone: np.array(numbers) for bone, numbers in on.items()}, faces


def _near(rig, at: np.ndarray, bones: set) -> np.ndarray:
    """Which points could be on these bones: those not far from any. (Looking up what each point is on takes a while.)"""
    near = np.zeros(len(at), bool)
    for bone in (rig.data.bones[name] for name in bones if name in rig.data.bones):
        a, way = np.array(bone.head_local), np.array(bone.tail_local - bone.head_local)
        along = np.clip((at - a) @ way / max(way @ way, 1e-18), 0, 1)
        near |= np.linalg.norm(at - a - along[:, None] * way, axis=1) < 3 * bone.length + (bone.parent.length if bone.parent else 0.0)
    return near


def inside(points: np.ndarray, skin: BVHTree | None, far: float, enough: float = float("inf")) -> float:
    """How deep the deepest of some points is in a skin; 0 when none is, or what's nearest to it is further than far. It stops at one that's deeper than
    enough."""
    deep = 0.0
    for point in points if skin is not None else ():
        place, way, _, off = skin.find_nearest(Vector(point), far)
        if place is not None and off > deep and (Vector(point) - place).dot(way) < 0:
            deep = off
            if deep > enough:
                break
    return deep


def moved(points: np.ndarray, by: Matrix) -> np.ndarray:
    """Points, where something takes them."""
    return points @ np.array(by.to_3x3()).T + np.array(by.translation)
