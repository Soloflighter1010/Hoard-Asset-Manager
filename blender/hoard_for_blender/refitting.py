"""Refitting an outfit made for one avatar onto another, with the tools of yours that do it (fitters.py).

Vulpes Tailoring is a Blender add-on: when you have it switched on, Hoard fills in its tab for you (the outfit, the base it was made
for, the one it's going on, the avatar's body) and presses its buttons in turn, for each of the outfit's meshes. What comes out is
Vulpes Tailoring's own work, with its own settings (its deformer, how much it inflates): Hoard then puts it on the avatar's bones and
notes which product it came from, for the credits list. Its tab is as you left it afterwards.

Kisetter is in Unity, so Hoard only says which of your Unity projects it's in; what it fits comes back as the FBX it exports.
"""
from __future__ import annotations

import time
from pathlib import Path

import bpy

from . import fitters, importing, sending, wearing

# Vulpes Tailoring's buttons, in the order its tab has them
TO_REST, TRANSFER, WEIGHTS, SHAPE_KEYS = ("mesh.apply_scale_and_rest_pose", "mesh.transfer_clothes", "mesh.transfer_weightpaints",
                                          "mesh.transfer_blendshapes")
# what of its tab is changed while it works, and given back afterwards
ITS_OWN = ("select_clothes", "select_clothes_bind", "select_avatar_bind")
NOT_SCALED = 1e-4                # a scale this near 1 has nothing to apply
LOOK_AGAIN = 5.0                 # seconds before a Unity project is looked in again for Kisetter
_looked: dict = {}               # {a project's folder: (when it was looked in, whether Kisetter's there)}


class Cant(Exception):
    """Why it isn't refitted, in words for you, and what goes in their gap."""


def _there(op: str) -> bool:
    """Is this operator registered?"""
    kind, name = op.split(".")
    try:
        getattr(getattr(bpy.ops, kind), name).get_rna_type()
    except (AttributeError, KeyError):
        return False
    return True


def vulpes(context) -> bool:
    """Is Vulpes Tailoring installed and switched on, with what Hoard needs of it: its tab's settings, and its buttons that refit and
    weight a mesh. By what's there, not by its version: the buttons to apply scale and to give shape keys are used when it has them."""
    there = getattr(context.scene, "VULPES_CONSTANTS", None)
    return (fitters.vulpes_in(context.preferences.addons.keys()) is not None and there is not None
            and all(hasattr(there, name) for name in ("ORIGINAL_AVATAR", "TRANSFER_AVATAR"))
            and all(hasattr(context.scene, name) for name in ITS_OWN) and _there(TRANSFER) and _there(WEIGHTS))


def shape_keys_there() -> bool:
    """Has this Vulpes Tailoring the button that gives a refitted mesh the body's shape keys?"""
    return _there(SHAPE_KEYS)


def vulpes_bases(context) -> list[tuple[str, str]]:
    """The bases your copy of Vulpes Tailoring has, as it lists them: (what it calls one, its name)."""
    try:
        items = context.scene.VULPES_CONSTANTS.bl_rna.properties["ORIGINAL_AVATAR"].enum_items
    except (AttributeError, KeyError):
        return []
    return fitters.bases((i.identifier, i.name) for i in items)


def kisetter_projects() -> list:
    """The Unity projects Hoard has that Kisetter is in. The tab asks each time it's drawn, so each project's folder is looked in
    again only every few seconds."""
    now, out = time.monotonic(), []
    for p in sending.projects():
        held = _looked.get(p.location)
        if held is None or now - held[0] > LOOK_AGAIN:
            held = _looked[p.location] = (now, fitters.kisetter_in(Path(p.location)))
        if held[1]:
            out.append(p)
    return out


def _rig_of(ob):
    """The armature that moves this mesh, or None."""
    return next((m.object for m in ob.modifiers if m.type == "ARMATURE" and m.object), None) or (
        ob.parent if ob.parent and ob.parent.type == "ARMATURE" else None)


def _said_of(ob) -> list[str]:
    """What something says of itself, to tell which base it's for: its product's name (importing.mark), and its own name."""
    held = importing.marked(ob) or {}
    return [held.get("name", ""), ob.name, *([ob.parent.name] if ob.parent else [])]


class Plan:
    """What's refitted, onto what: the outfit's meshes, the avatar, and the avatar's body, which the outfit's weights and shape keys
    are taken from."""

    def __init__(self, meshes: list, avatar, body):
        self.meshes, self.avatar, self.body = meshes, avatar, body

    def guesses(self, bases_: list[tuple[str, str]]) -> tuple[str | None, str | None]:
        """The bases the outfit looks made for, and the avatar looks to be, by their products' names."""
        made_for = fitters.guess(bases_, *(w for ob in self.meshes for w in _said_of(ob)))
        return made_for, fitters.guess(bases_, *_said_of(self.body), self.avatar.name)


def plan(context) -> Plan:
    """The outfit that's selected (its meshes, or its armature), and the avatar it goes on: the one it's on already, the one that's
    selected too, or the one that's here (wearing.avatar_here). Raises Cant when either isn't clear."""
    picked = [ob for ob in context.selected_objects if ob.library is None and ob.visible_get()]
    meshes = [ob for ob in picked if ob.type == "MESH" and ob.data.library is None]
    rigs = {ob for ob in picked if ob.type == "ARMATURE"} | {r for r in map(_rig_of, meshes) if r is not None}
    if not meshes and not rigs:
        raise Cant("Select the outfit to refit: its meshes, or its armature.")
    someone = [r for r in rigs if wearing.is_someone(r, wearing.meshes_of(r))]
    avatar = someone[0] if len(someone) == 1 else None if someone else wearing.avatar_here(context, leave=rigs)
    if avatar is None:
        raise Cant("Bring in the avatar it goes on, or select it too.")
    body = _body_of(avatar)
    outfit = [ob for ob in meshes if ob not in body]
    for r in rigs - {avatar}:
        outfit += [c for c in r.children_recursive if c.type == "MESH" and c not in outfit and c.visible_get() and c.data.library is None]
    if not outfit:
        raise Cant("Select the outfit to refit: its meshes, or its armature.")
    bodies = sorted(body or [ob for ob in wearing.meshes_of(avatar, outfit)],
                    key=lambda ob: (not ob.name.casefold().startswith("body"), -len(ob.data.vertices)))
    if not bodies:
        raise Cant("{} has no body mesh for the outfit to take its weights from.", avatar.name)
    return Plan(outfit, avatar, bodies[0])


def _body_of(avatar) -> list:
    """The avatar's own body: its meshes that make it someone (eyes that move, a mouth that speaks), which an outfit's never are."""
    return [ob for ob in wearing.meshes_of(avatar) if wearing.is_someone(avatar, [ob])]


def _scaled(ob) -> bool:
    """Has it a scale Vulpes Tailoring needs applied first?"""
    return any(abs(s - 1) > NOT_SCALED for s in ob.scale)


def _press(op: str, part: str) -> None:
    """Press one of Vulpes Tailoring's buttons. What it says when it can't goes in the reason, as it says it."""
    kind, name = op.split(".")
    try:
        getattr(getattr(bpy.ops, kind), name)()
    except RuntimeError as e:
        raise Cant("Vulpes Tailoring stopped at {}: {}", part, fitters.reason(str(e))) from e


def refit(context, p: Plan, made_for: str, fit_to: str, shape_keys: bool = True, hide: bool = True) -> list:
    """Vulpes Tailoring's refit of each of the outfit's meshes, from the base it's made for to the avatar's: each comes out on the
    avatar's bones, weighted as its body is, and with its shape keys where shape_keys (driven by the body's, as Vulpes Tailoring sets
    them). The outfit's own meshes are hidden where hide. Returns what was made. Raises Cant, leaving out what it had made."""
    if made_for == fit_to:
        raise Cant("The outfit is made for this base already. Import it with Put it on the avatar.")
    scene = context.scene
    there = scene.VULPES_CONSTANTS
    kept = {name: getattr(scene, name) for name in ITS_OWN}, (there.ORIGINAL_AVATAR, there.TRANSFER_AVATAR)
    rigs = {r for r in (*map(_rig_of, p.meshes), p.avatar) if r is not None}
    posed = {r: r.data.pose_position for r in rigs}
    made: list = []
    importing._object_mode(context)
    try:
        there.ORIGINAL_AVATAR, there.TRANSFER_AVATAR = made_for, fit_to
        for r in rigs:
            r.data.pose_position = "REST"
        for ob in p.meshes:
            scene.select_clothes = ob
            rig = _rig_of(ob)
            if _scaled(ob) or rig is not None and rig is not p.avatar and _scaled(rig):
                if _there(TO_REST):
                    _press(TO_REST, ob.name)
                else:   # (a Vulpes Tailoring without that button: the same, done here)
                    _apply_scale(context, [ob, *([rig] if rig is not None and rig is not p.avatar else [])])
            before = set(bpy.data.objects)
            _press(TRANSFER, ob.name)
            fitted = _made_of(ob, [o for o in bpy.data.objects if o not in before and o.type == "MESH"])
            if fitted is None:
                raise Cant("Vulpes Tailoring didn't make one refitted mesh of {}.", ob.name)
            made.append(fitted)
            scene.select_clothes_bind, scene.select_avatar_bind = fitted, p.body
            _press(WEIGHTS, ob.name)
            if shape_keys and p.body.data.shape_keys and _there(SHAPE_KEYS):
                _press(SHAPE_KEYS, ob.name)
            _put_on(fitted, ob, p.avatar)
    except BaseException:
        bpy.data.batch_remove([o for o in made if o.name in bpy.data.objects])
        raise
    finally:
        _give_back(scene, kept)
        for r, was in posed.items():
            r.data.pose_position = was
    if hide:
        for ob in p.meshes:
            ob.hide_set(True)
        for r in rigs - {p.avatar}:   # (an outfit's own armature, once nothing of it shows)
            if not any(c.visible_get() for c in r.children_recursive if c.type == "MESH"):
                r.hide_set(True)
    return made


def _apply_scale(context, objects: list) -> None:
    """Their scale made part of them, as Vulpes Tailoring wants it before it refits."""
    for ob in context.selected_objects:
        ob.select_set(False)
    for ob in objects:
        ob.select_set(True)
    context.view_layer.objects.active = objects[0]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def _made_of(ob, new: list):
    """Which of what Vulpes Tailoring made is ob refitted: a copy of it, with as many points, that it names after it. None when
    there's no telling."""
    same = [o for o in new if len(o.data.vertices) == len(ob.data.vertices)]
    named = [o for o in same if o.name.startswith(ob.name)]
    return same[0] if len(same) == 1 else named[0] if len(named) == 1 else None


def _put_on(fitted, was, avatar) -> None:
    """The refitted mesh goes where the outfit's was, on the avatar's bones, named as it was, and says the same product it came from."""
    held = fitted.matrix_world.copy()
    fitted.parent = avatar
    fitted.matrix_world = held
    for c in list(fitted.users_collection):
        c.objects.unlink(fitted)
    for c in was.users_collection or [bpy.context.scene.collection]:
        c.objects.link(fitted)
    fitted.name = f"{was.name} (refitted)"
    if importing.marked(was):
        fitted[importing.TAG] = importing.marked(was)


def _give_back(scene, kept) -> None:
    """Vulpes Tailoring's tab as it was, but for what it pointed to that's gone."""
    pointed, (original, transfer) = kept
    for name, ob in pointed.items():
        try:
            setattr(scene, name, ob if ob is None or ob.name in bpy.data.objects else None)
        except (ReferenceError, TypeError):
            setattr(scene, name, None)
    there = scene.VULPES_CONSTANTS
    there.ORIGINAL_AVATAR, there.TRANSFER_AVATAR = original, transfer
