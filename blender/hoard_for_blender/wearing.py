"""Putting an outfit on an avatar that's in the scene already: its meshes on the avatar's own skeleton, by the names of its
bones, so it moves with the avatar. Bones the avatar hasn't got (a skirt's, a tail's) are added to it.

An outfit's bones are where the avatar's are, when it's made for that avatar; but the avatar may have been moved, scaled,
posed or brought in another way since. So the outfit is laid over it by where the bones they share are, with the avatar
at rest, and each point goes where the avatar's bones will show it.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
from mathutils import Matrix, Vector

from .assembling import STANDS, goes_with, grow, put_on, settle, undone, weighted
from .particles import MARK
from .shared import dressing

NEAR = 0.003                     # metres: a better fit than this is no better


def humans(armature) -> dict[str, str]:
    """{a human bone: the name of the armature's bone for it}, the nearest its top where two could be."""
    out: dict[str, str] = {}
    for bone in sorted(armature.data.bones, key=lambda b: len(b.parent_recursive)):
        human = dressing.human_name(bone.name)
        if human:
            out.setdefault(human, bone.name)
    return out


def avatar_here(context, leave=()):
    """The avatar to put an outfit on: the one that's selected (or whose mesh is), or the only one there is. None when there's
    none, or no telling which."""
    view = context.view_layer
    there = [ob for ob in view.objects if ob.type == "ARMATURE" and ob not in leave and ob.library is None and ob.data.library is None and
             ob.visible_get() and len(humans(ob)) >= dressing.ENOUGH]
    for ob in filter(None, [view.objects.active, *context.selected_objects]):
        for held in (ob, ob.parent, *(m.object for m in ob.modifiers if m.type == "ARMATURE")):
            if held in there and (ob.select_get() or len(there) == 1):
                return held
    return there[0] if len(there) == 1 else None


def is_someone(armature, meshes) -> bool:
    """Is this a whole character, not something to wear? One has eyes that move, or a mouth that speaks."""
    eyes = {name for human, name in humans(armature).items() if human in ("LeftEye", "RightEye", "Jaw")}
    for ob in meshes:
        names = {g.name for g in ob.vertex_groups}
        keys = ob.data.shape_keys.key_blocks if ob.data.shape_keys else ()
        if eyes & names and eyes & set(weighted(ob)) or any(k.name.lower().startswith("vrc.v_") for k in keys):
            return True
    return False


def _affix(mine: list[str], theirs: set[str]) -> tuple[str, str]:
    """What an outfit's maker put before and after every bone's name ("Hips_Jacket"), when most have it."""
    votes = Counter()
    for name in mine:
        for other in theirs:
            if len(other) > 2 and other in name and other != name:
                before, _, after = name.partition(other)
                votes[(before, after)] += 1
    best = votes.most_common(1)
    return best[0][0] if best and best[0][1] >= 3 and sum(n in theirs for n in mine) < best[0][1] else ("", "")


def matched(outfit, avatar, wants: dict[str, str]) -> dict[str, str]:
    """{an outfit's bone: the avatar's bone it is}. wants: {an outfit's bone: the human bone, or the name, its maker says}."""
    theirs, human = avatar.data.bones, humans(avatar)
    before, after = _affix([b.name for b in outfit.data.bones], {b.name for b in theirs})
    out: dict[str, str] = {}
    taken = set()
    for bone in outfit.data.bones:   # (one comes after the one it's in)
        name = bone.name
        if (before or after) and name.startswith(before) and name.endswith(after):
            name = name[len(before):len(name) - len(after)]
        above = theirs.get(out.get(bone.parent.name, "")) if bone.parent else None
        near = [b.name for b in above.children] if above else []
        said = wants.get(bone.name, "")
        found = human.get(said) or (said if said in theirs else None) or \
            next((n for n in near if n == name), None) or next((n for n in near if dressing.plain(n) == dressing.plain(name)), None) or \
            human.get(dressing.human_name(name)) or (name if above is None and name in theirs else None)
        if found and found not in taken:
            out[bone.name] = found
            taken.add(found)
    return out


def goes_on(outfit, avatar, wants: dict[str, str]) -> dict[str, str]:
    """matched, when it's enough to say this is for an avatar; or nothing."""
    pairs = matched(outfit, avatar, wants)
    known = set(humans(avatar).values())
    return pairs if any(n in known for n in pairs.values()) or len(pairs) >= 3 and len(pairs) * 2 >= len(outfit.data.bones) else {}


def _laid(mine: list, theirs: list) -> tuple[Matrix, float] | None:
    """The move, turn and size that lay these places best over those, and how far apart they stay (in the middle, as many are
    closer as aren't). Those that are nowhere near the others are left out of it: a bone moved for this outfit, say."""
    a, b = np.array([list(v) for v in mine], float), np.array([list(v) for v in theirs], float)
    keep = np.ones(len(a), bool)
    for _ in range(4):
        x, y = a[keep], b[keep]
        if len(x) < 3:
            return None
        mx, my = x.mean(0), y.mean(0)
        u, d, vt = np.linalg.svd((y - my).T @ (x - mx) / len(x))
        if d[1] < 1e-3 * d[0]:   # (all in one line: there's no telling which way round)
            return None
        s = np.diag([1, 1, np.sign(np.linalg.det(u) * np.linalg.det(vt))])
        turn = u @ s @ vt
        size = np.trace(np.diag(d) @ s) / max(((x - mx) ** 2).sum(1).mean(), 1e-12)
        if size <= 0:
            return None
        off = np.linalg.norm(b - ((a - mx) @ (size * turn).T + my), axis=1) / size
        middle = float(np.median(off))
        now = off <= max(middle * 3, 1e-4)
        if (now == keep).all():
            break
        keep = now
    out = Matrix((size * turn).tolist()).to_4x4()
    out.translation = Vector(my) - out.to_3x3() @ Vector(mx)
    return out, middle


def _stood(avatar) -> Matrix:
    """The way from where an avatar stood as it came in to its own space: an outfit stands there too."""
    held = avatar.get(STANDS)
    return undone(Matrix([list(held[n:n + 4]) for n in range(0, 16, 4)]) if held is not None and len(held) == 16 else avatar.matrix_world)


class _Fit:
    """How an outfit is laid over an avatar: over (from the scene to the avatar's own space), and whether each is taken as it's
    posed now, or at rest."""

    def __init__(self, outfit, avatar, pairs: dict[str, str]):
        world = outfit.matrix_world
        best = None
        for posed, there_posed in ((False, False), (True, True), (True, False), (False, True)):
            mine = [world @ (outfit.pose.bones[a].head if posed else outfit.data.bones[a].head_local) for a in pairs]
            theirs = [avatar.pose.bones[b].head if there_posed else avatar.data.bones[b].head_local for b in pairs.values()]
            laid = _laid(mine, theirs) if len(mine) >= 3 else None
            if laid and (best is None or laid[1] < best[1] - NEAR):
                best = (*laid, posed, there_posed)
        if best:
            self.over, _, self.posed, self.there_posed = best
            return
        self.over, self.posed, self.there_posed = _stood(avatar), True, False
        apart = [avatar.data.bones[b].head_local - self.over @ (world @ outfit.pose.bones[a].head) for a, b in pairs.items()]
        self.over = Matrix.Translation(sum(apart, Vector()) / max(len(apart), 1)) @ self.over


def _at(armature, name: str, posed: bool) -> Matrix:
    """Where a bone is in its armature."""
    return armature.pose.bones[name].matrix if posed else armature.data.bones[name].matrix_local


def wear(context, outfit, avatar, pairs: dict[str, str], objects: list, onto: str | None = None) -> tuple[dict[str, str], Matrix]:
    """Put what's on the outfit's armature on the avatar's. pairs: matched's. objects: the outfit's. onto: the avatar's bone that
    the outfit's own bones go in, where nothing else says (hair, on the head). Returns {a bone of the outfit's:
    what it is on the avatar}, and how the outfit was moved, in the scene."""
    context.view_layer.update()
    world, fit = outfit.matrix_world.copy(), _Fit(outfit, avatar, pairs)
    skinned = {ob: weighted(ob) for ob in objects if ob.type == "MESH" and any(m.type == "ARMATURE" and m.object == outfit for m in ob.modifiers)}
    loose = [ob for ob in objects if ob not in skinned and ob.parent == outfit]
    bones = outfit.data.bones
    needed = {g for groups in skinned.values() for g in groups if g in bones} | {ob.parent_bone for ob in loose if ob.parent_type == "BONE" and ob.parent_bone in bones}
    for name in list(needed):
        while name not in pairs and bones[name].parent:
            name = bones[name].parent.name
            needed.add(name)
    mine = {b.name: fit.over @ world @ _at(outfit, b.name, fit.posed) for b in bones if b.name in needed}   # where each is, on the avatar
    names, moved, added = {}, {}, []
    taken = {b.name for b in avatar.data.bones}
    for bone in bones:
        name = bone.name
        if name not in needed:
            continue
        if name in pairs:
            names[name] = pairs[name]
            moved[name] = _at(avatar, pairs[name], fit.there_posed) @ undone(avatar.data.bones[pairs[name]].matrix_local)
            continue
        parent = (names.get(bone.parent.name) if bone.parent else None) or onto
        moved[name] = Matrix() if not parent else moved[bone.parent.name] if bone.parent and bone.parent.name in names else \
            _at(avatar, onto, fit.there_posed) @ undone(avatar.data.bones[onto].matrix_local)
        free, n = name, 0
        while free in taken:
            n += 1
            free = f"{name[:58]}.{n:03}"
        taken.add(free)
        names[name] = free
        place = undone(moved[name]) @ mine[name]
        added.append((free, parent, place, max(place.to_scale().length / 3 ** 0.5 * bone.length, 1e-4), bone.use_deform))
    posed = {} if fit.posed else {names[b.name]: (outfit.pose.bones[b.name].matrix_basis.copy(), b.length) for b in bones if b.name in names and b.name not in pairs}
    if added:
        grow(context, avatar, added)
    for name, (basis, length) in posed.items():   # (a tie that's been moved in the prefab stays so)
        basis.translation *= avatar.data.bones[name].length / max(length, 1e-9)
        avatar.pose.bones[name].matrix_basis = basis
    for ob, groups in skinned.items():
        stood = undone(world) @ ob.matrix_world
        groups = {g: held for g, held in groups.items() if g in names}
        if groups:
            settle(ob, groups, {g: mine[g] @ undone(bones[g].matrix_local) @ stood for g in groups}, {g: moved[g] for g in groups})
            put_on(ob, avatar, names)
        else:
            loose.append(ob)
    for ob in loose:
        at, bone = ob.matrix_world.copy(), ob.parent_bone if ob.parent_type == "BONE" else ""
        for m in [m for m in ob.modifiers if m.type == "ARMATURE"]:
            ob.modifiers.remove(m)
        if bone in names:
            hang(ob, avatar, names[bone], moved[bone], mine[bone] @ undone(world @ outfit.pose.bones[bone].matrix) @ at)
        elif onto:
            hang(ob, avatar, onto, _at(avatar, onto, fit.there_posed) @ undone(avatar.data.bones[onto].matrix_local), fit.over @ at)
        else:
            ob.parent, ob.parent_type, ob.matrix_parent_inverse, ob.matrix_basis = avatar, "OBJECT", Matrix(), fit.over @ at
    return names, avatar.matrix_world @ fit.over


def hang(ob, avatar, bone: str, moved: Matrix, place: Matrix) -> None:
    """An object on one of the avatar's bones. place: where it is in the avatar's space, with the bone moved that far."""
    held = avatar.data.bones[bone]
    ob.parent, ob.parent_type, ob.parent_bone = avatar, "BONE", bone
    ob.matrix_parent_inverse = undone(moved @ held.matrix_local @ Matrix.Translation((0, held.length, 0)))
    ob.matrix_basis = place


def bone_for(avatar, wanted: str) -> str | None:
    """The avatar's bone that a human bone, or a bone's name, is."""
    return humans(avatar).get(wanted) or (wanted if wanted in avatar.data.bones else None)


def hang_on(ob, avatar, bone: str) -> None:
    """An object with no skeleton of its own, on the bone it's for: where it stood, as the avatar did when it came in."""
    hang(ob, avatar, bone, Matrix(), _stood(avatar) @ ob.matrix_world)


def meshes_of(avatar, leave=()) -> list:
    """The avatar's meshes."""
    return [ob for ob in avatar.children_recursive if ob.type == "MESH" and ob not in leave and MARK not in ob]


def follow(ob, avatar, base: str, given: dict | None, leave=(), own: dict | None = None) -> list[str]:
    """An outfit's shape keys go with those of the avatar's mesh of this name, but for those its prefab sets otherwise (own, as
    goes_with has it). Returns the names of those."""
    theirs = next((o for o in sorted(meshes_of(avatar, leave), key=lambda o: o.name != base) if o.name == base or o.name.rpartition(".")[0] == base), None)
    if theirs is not None and theirs.data.shape_keys and ob.data.shape_keys:
        return goes_with(ob, theirs, given, own)
    return []
