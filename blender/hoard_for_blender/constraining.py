"""An avatar's constraints, VRChat's and Unity's own, as Blender's: read by shared/constraints.py, and set on the same bones and parts.

Unity's put a part where its sources are, whatever it's in; it stands as they left it when the prefab was saved. So each source gets a
bone of its own standing just where the held part does now (or an empty, for a source that's no bone), and the held one copies that:
nothing moves as it comes in, and from then on it goes as it does in Unity. Those bones are in a bone collection that's hidden.

A bone isn't held itself, or nothing you did to it by hand would show (a twist bone's, say): one beside it is, in the same bone, and it's
moved on as that one is from where it was.
"""
from __future__ import annotations

import bpy
from mathutils import Matrix, Vector

from .assembling import free_name, gather, grow, turned, undone, up
from .contents import LONGEST_NAME
from .shared import constraints

HELPERS = "Constraints"          # the bone collection of what the held ones copy
HELPER = "hoard_helper"          # on each of those bones: it isn't the avatar's, so it isn't sent to Unity with it (sending.py)
HOLDS = "Held"                   # what the constraints on a bone that's held are called, that have it go on as the one beside it does
APART = 1e-3                     # moved by more than this as it's set, it isn't what Unity has: it's switched off
AXES = {"x": 0, "y": 2, "z": 1}  # Blender's ways, in something turned as Unity has it: which of Unity's each is


class Holder:
    """Sets a prefab's constraints. places: {a node: (an armature, a bone), or (an object, "")}, theirs: the nodes that became another's bone,
    body: the armature it's all on, or None, over: how far what's in the prefab was moved to go on an avatar that was here."""

    def __init__(self, context, work, places: dict, theirs: set, body, over: Matrix):
        self.context, self.work, self.places, self.theirs, self.body, self.over = context, work, places, theirs, body, over
        self.new: dict = {}              # {an armature: the bones to add to it}
        self.names: dict = {}            # {an armature: names taken in it}
        self.fresh: dict = {}            # {something added: (where it rests in its armature, where it is in the scene)}
        self.beside_it: dict = {}        # {a bone that's held: the one beside it that's held instead}
        self.ways: dict = {}             # {the same: what its constraints do to it: "moves", "turns", "sizes"}
        self.set, self.left = 0, 0

    # ------------------------------------------------------------------ what's what

    def held(self, node) -> list[tuple]:
        """What a constraint on this node moves here: itself, or, when nothing of it came in, each thing right under it that did."""
        if node in self.places:
            return [] if node in self.theirs else [self.places[node]]
        return [found for child in node.children for found in self.held(child)]

    def nearest(self, node):
        """What a node is here: itself, or the nearest thing it's in that came in; None when none of them did."""
        return next((self.places[n] for n in up(node) if n in self.places), None)

    def stands(self, place) -> Matrix:
        """Where something is in the scene."""
        ob, bone = place
        if place in self.fresh:
            return self.fresh[place][1]
        return ob.matrix_world @ ob.pose.bones[bone].matrix if bone else ob.matrix_world.copy()

    def as_unity(self, node) -> Matrix:
        """Where a node is in the scene, turned as Unity has it turned (a bone is another way round in Blender)."""
        return self.over @ turned(self.work.stands(node))

    def there(self, node, place) -> Vector:
        """Where a source's own middle is, though what it's in is all that came in."""
        return self.stands(place).translation if self.places.get(node) == place else self.as_unity(node).translation

    # ------------------------------------------------------------------ what they copy

    def helper(self, on, at: Matrix, name: str):
        """Something that goes with a place, standing at a matrix now: a bone to be added, or an empty. on: None for what goes with nothing but
        the armature it's all on."""
        at = Matrix.LocRotScale(*at.decompose()[:2], None)
        ob, bone = on or (self.body, "")
        if ob is None or ob.type != "ARMATURE":
            empty = bpy.data.objects.new(free_name(bpy.data.objects, name), None)
            self.work.collection.objects.link(empty)
            empty.empty_display_size = 0.02
            if ob is not None:
                empty.parent, empty.matrix_parent_inverse = ob, undone(self.stands(on))
            empty.matrix_basis = at
            empty.hide_set(True)
            self.fresh[empty, ""] = None, at
            return empty, ""
        taken = self.names.setdefault(ob, {b.name for b in ob.data.bones})
        name = free_name(taken, name, LONGEST_NAME)
        taken.add(name)
        back = undone(ob.matrix_world)
        local = back @ at
        if bone:
            rests = self.fresh[on][0] if on in self.fresh else ob.data.bones[bone].matrix_local
            local = rests @ undone(back @ self.stands(on)) @ local
        self.fresh[ob, name] = Matrix.LocRotScale(*local.decompose()[:2], None), at
        length = 0.03 / max(ob.matrix_world.to_scale().length / 3 ** 0.5, 1e-9)
        self.new.setdefault(ob, []).append((name, bone or None, local, length, False))
        return ob, name

    def middle(self, node, place, called: str):
        """Something that's always where a source's own middle is."""
        at = self.there(node, place)
        return place if (self.stands(place).translation - at).length < 1e-4 else self.helper(place, Matrix.Translation(at), called + " (at)")

    def beside(self, stands: Matrix, node, place, called: str):
        """For one that only goes where its source goes, from some way off: something that stays that far from it, however the source turns.
        (It rests as far from the middle of the armature it's all on, or of the scene.)"""
        target, back = self.middle(node, place, called), undone(self.body.matrix_world) if self.body else Matrix()
        far = back @ stands.translation - back @ self.stands(target).translation
        apart = self.helper(None, undone(back) @ Matrix.LocRotScale(far, None, None), called)
        space = self.helper(None, self.body.matrix_world, called + " (within)") if self.body and target[0] is not self.body else None
        return apart, (self.keeps_off, apart, (target, space))

    def aimed(self, owner, stands: Matrix, node, place, called: str):
        """For one that turns to face its source: something in its place that points there, and in that something standing as it does."""
        ob, bone = owner
        above = ob.data.bones[bone].parent if bone else ob.parent
        above = (ob, above.name if above else "") if bone else (above, ob.parent_bone if ob.parent_type == "BONE" else "") if above else None
        target = self.middle(node, place, called)
        way = self.stands(target).translation - stands.translation
        turn = way.to_track_quat("Y", "Z") if way.length > 1e-6 else stands.to_quaternion()
        facing = self.helper(above, Matrix.LocRotScale(stands.translation, turn, None), called + " (facing)")
        return self.helper(facing, stands, called), (self.tracks, facing, target)

    def partly(self, c, stands: Matrix, name: str) -> tuple:
        """For one that's held along some of its ways only, which are those of what it's in, as Unity has that: something in its place that's
        held instead of it, that something's space, how it stands, and what the held one copies."""
        at, above = stands.translation, c.node.parent
        turn = lambda node: Matrix.LocRotScale(at, (self.as_unity(node) if node else self.over).to_quaternion(), None)   # noqa: E731
        space = self.helper(self.nearest(above), turn(above), name + " (within)")
        inside = self.helper(space, turn(c.node), name + " (held)")
        return inside, space, turn(c.node), self.helper(inside, stands, name + " (as held)")

    def instead(self, owner, stands: Matrix):
        """What a constraint on this is set on: itself, or for a bone, one beside it that stands as it does."""
        ob, name = owner
        if not name:
            return owner
        if owner not in self.beside_it:
            above = ob.data.bones[name].parent
            self.beside_it[owner] = self.helper((ob, above.name if above else ""), stands, name + " (held)")
        return self.beside_it[owner]

    # ------------------------------------------------------------------ setting them

    def run(self, found: list) -> None:
        """All of them."""
        self.context.view_layer.update()
        steps, more = [], []             # [(a constraint, what it's set on, the space it's in, [(what that copies, how much)])], and what else is set
        owners = []                      # [(what's held, how it stands, what it copies: a step of steps)]
        for c in found:
            sources = [(node, place, share) for node, share in c.sources for place in [self.nearest(node)] if place is not None]
            held = self.held(c.node)     # (none for one that holds a sound, a light or nothing you'd see)
            # (one that goes by where its source is in what that's in, not in the scene, is the same only when both are in one thing)
            if held and (not sources or c.local and any(node.parent is not c.node.parent for node, _, _ in sources)):
                self.left += 1
                continue
            some = any(any(w) and not all(w) for w in (c.moves, c.turns))
            for owner in held:
                able = [(node, place, share) for node, place, share in sources if place != owner and not (not owner[1] and owner[0] is place[0])]
                if not able:
                    continue
                if owner[1] and any(c.sizes) and not all(c.sizes):   # (a bone's own ways aren't Unity's)
                    self.left += 1
                    continue
                stands, name = self.stands(owner), owner[1] or owner[0].name
                on, space, at, copy = self.partly(c, stands, name) if some else (owner, None, stands, None)
                targets = []
                for node, place, share in able:
                    called, other = f"{name} on {node.name}", None
                    if c.kind in ("aim", "look"):
                        target, other = self.aimed(owner, at, node, place, called)
                    elif c.kind == "position" and (self.there(node, place) - at.translation).length > 1e-4:
                        target, other = self.beside(at, node, place, called)
                    else:
                        target = self.helper(place, at, called)
                    targets.append((target, share * c.how_much))
                    more += [other] if other else []
                if copy:
                    steps.append((c, on, space, targets, 1.0 - c.how_much))
                    space, targets = None, [(copy, 1.0)]
                self.ways.setdefault(owner, set()).update(way for way in ("moves", "turns", "sizes") if any(getattr(c, way)))
                owners.append((owner, stands, (c, self.instead(owner, stands), space, targets, 1.0 - sum(share for _, share in targets))))
        for armature, bones in self.new.items():
            grow(self.context, armature, bones)
            gather(armature, {HELPERS: [name for name, *_ in bones]})
            armature.data.collections[HELPERS].is_visible = False
            for name, *_ in bones:
                armature.data.bones[name][HELPER] = True
        for how, holder, target in more:
            how(self.on(holder), target)
        for step in steps:
            self.copies(*step)
        made = [(owner, stands, self.copies(*step)) for owner, stands, step in owners]
        for owner, held in self.beside_it.items():
            self.goes_as(owner, held, self.ways[owner])
        self.context.view_layer.update()
        self.fresh.clear()
        for owner, stands, added in made:   # (one that isn't as it was, because Unity hadn't settled it or it goes round in a ring)
            now = self.stands(owner)
            if any(abs(a - b) > APART * max(abs(stands.to_scale().x), 1.0) for r, s in zip(now, stands) for a, b in zip(r, s)):
                for one in added:
                    one.mute = True
                self.left += 1
            else:
                self.set += 1

    @staticmethod
    def on(place):
        """Where something's constraints are kept."""
        return place[0].pose.bones[place[1]] if place[1] else place[0]

    def keeps_off(self, holder, both: tuple) -> None:
        """What stays as far from the source as it rests from the middle of what it's in. both: the source, and that when it's an armature the
        source isn't a bone of."""
        target, space = both
        made = holder.constraints.new("COPY_LOCATION")
        made.target, made.use_offset = target[0], True
        if target[1]:
            made.subtarget = target[1]
        if space:
            self.within(made, space)
        elif self.body:
            made.owner_space = made.target_space = "POSE"

    @staticmethod
    def goes_as(owner, held, ways) -> None:
        """Have a bone move on, turn on and grow as the one beside it that's held does from where it was, on top of how it's posed. Each by itself:
        how far it goes has nothing to do with how it's turned, or how big it is."""
        (ob, name), (_, beside) = owner, held
        bone, other = ob.data.bones[name], ob.data.bones[beside]
        other.use_inherit_rotation, other.inherit_scale, other.use_local_location = bone.use_inherit_rotation, bone.inherit_scale, bone.use_local_location
        for way, kind, called in (("moves", "COPY_LOCATION", "place"), ("turns", "COPY_ROTATION", "turn"), ("sizes", "COPY_SCALE", "size")):
            if way not in ways:
                continue
            made = ob.pose.bones[name].constraints.new(kind)
            made.name, made.target, made.subtarget = f"{HOLDS} ({called})", ob, beside
            made.owner_space = made.target_space = "LOCAL"
            if way == "turns":
                made.mix_mode = "AFTER"
            else:
                made.use_offset = True
            if way == "moves":   # (the one beside it rests turned as this one stands, not as it rests)
                made.target_space = "LOCAL_OWNER_ORIENT"

    @staticmethod
    def tracks(holder, target) -> None:
        """What points at the source, always."""
        made = holder.constraints.new("TRACK_TO")
        made.target, made.track_axis, made.up_axis = target[0], "TRACK_Y", "UP_Z"
        if target[1]:
            made.subtarget = target[1]

    @staticmethod
    def within(made, space) -> None:
        """Have a constraint work in the space of something."""
        made.owner_space = made.target_space = "CUSTOM"
        made.space_object = space[0]
        if space[1]:   # (always, in an armature: Blender takes it for no space at all without)
            made.space_subtarget = space[1]

    def copies(self, c, owner, space, targets: list, sofar: float) -> list:
        """The held one's own: what each of these has, as far as each counts. Set one after another, each takes its part of what the ones
        before it came to. space: what it's held within, when it's along some ways only. sofar: how much is left to it."""
        added, holder = [], self.on(owner)
        for target, share in targets:
            sofar += share
            for kind, which in (("COPY_LOCATION", c.moves), ("COPY_ROTATION", c.turns), ("COPY_SCALE", c.sizes)):
                if not any(which):
                    continue
                made = holder.constraints.new(kind)
                made.name = f"{c.kind.capitalize()} ({target[1] or target[0].name})"[:63]
                made.target, made.influence = target[0], min(share / max(sofar, 1e-9), 1.0)
                if target[1]:
                    made.subtarget = target[1]
                if space or kind == "COPY_SCALE":
                    for axis, n in AXES.items():
                        setattr(made, "use_" + axis, which[n])
                if space:
                    self.within(made, space)
                if space and kind == "COPY_ROTATION":
                    made.euler_order = "YXZ"   # (Unity turns by z, then x, then y)
                if kind == "COPY_SCALE":
                    made.use_offset = True   # (the helper is at its own size: how much that changes is what's copied)
                added.append(made)
        return added


def hold(context, work, prefab, worn: dict, joined: set, body, over: Matrix) -> tuple[int, int]:
    """Set a prefab's constraints on what came in of it. worn: {a node of an outfit's skeleton that's gone: (the avatar's armature, its bone)},
    joined: those of them that became one of the avatar's own, body and over: a Holder's. How many were, and how many couldn't be."""
    found = constraints.read(prefab)
    if not found:
        return 0, 0
    places, theirs = dict(worn), set(joined)
    for rig in work.rigs:
        places.update({node: (rig.ob, bone) for bone, node in rig.nodes.items()})
        places.update({node: (rig.ob, name) for node, (name, *_) in rig.added.items()})
    for node, bone in work.dressed.onto.items():
        if bone in places and node not in places:
            places[node] = places[bone]
            theirs.add(node)
    places.update({node: (ob, "") for node, ob in work.made.items() if not any(m.type == "ARMATURE" for m in ob.modifiers)})
    holder = Holder(context, work, places, theirs, body, over)
    holder.run(found)
    return holder.set, holder.left
