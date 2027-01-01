"""Putting a Unity prefab together in Blender: its models brought in once each, then every part where Unity shows it, with
its own materials and shape keys, hidden when it's hidden there, and an avatar's outfits on the avatar's own skeleton.

What the prefab comes to is worked out by Hoard's own reader (shared/prefabs.py and shared/dressing.py), which knows
nothing of Blender. Here each part is moved by how far Unity has it from where its model has it, so it doesn't matter
how Blender's importers turn a model or its bones. An outfit's own skeleton goes: its meshes are bound to the avatar's
bones, so that they fit as they do in Unity with the avatar in its pose, and bones the avatar hasn't got (a jacket's
strings, hair) are added to it.
"""
from __future__ import annotations

import math
import re
from collections import Counter

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

from . import contents, materials, particles, shaping
from .shared import dressing, prefabs

TURN = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # Unity's space to Blender's
BACK = TURN.inverted()
CLOSE = 2e-4                     # less than this apart is the same place
STANDS = "hoard_stands"          # on an avatar's armature: where it stood as it came in, for what's put on it later


def placed(place) -> Matrix:
    """A position, rotation (x y z w) and scale as a matrix."""
    at, (x, y, z, w), size = place
    turn = Quaternion((w, x, y, z))
    return Matrix.LocRotScale(Vector(at), turn.normalized() if turn.magnitude > 1e-9 else Quaternion(), Vector(size))


def turned(m: Matrix) -> Matrix:
    """A move in Unity's space, as the same in Blender's."""
    return TURN @ m @ BACK


def undone(m: Matrix) -> Matrix:
    """The way back. (Something scaled to nothing has none: it stays where it is.)"""
    return m.inverted_safe()


def same(a: Matrix, b: Matrix) -> bool:
    """Are these one place, near enough?"""
    return all(abs(x - y) < CLOSE for r, s in zip(a, b) for x, y in zip(r, s))


def free_name(all_of_them, name: str, most: int = 0, tried: dict | None = None) -> str:
    """This name, or with a number after it when something has it already. (Blender 4.0 would give it to the new one, and the
    number to yours.) most: bytes it may have, when that isn't as many as an object's (a bone's are 63 in every Blender). tried: {a name:
    the number to try first}, kept between calls, so that a thousand rocks called Rock don't each look past all those before them."""
    most = most or (contents.LONGEST_NAME if bpy.app.version < (5, 0, 0) else 255)
    short = lambda by: name.encode("utf-8")[:by].decode("utf-8", "ignore")   # noqa: E731
    n = tried.get(name, 0) if tried is not None else 0
    free = short(most) if not n else f"{short(most - 4)}.{n:03}"
    while free in all_of_them:
        n += 1
        free = f"{short(most - 4)}.{n:03}"
    if tried is not None:
        tried[name] = n + 1
    return free


def call(thing, all_of_them, name: str, tried: dict | None = None) -> None:
    """Give something a name nothing else has. tried: as free_name's."""
    if thing.name != name:
        thing.name = free_name(all_of_them, name, tried=tried)


class Kit:
    """A model as Blender brought it in: meshes ({its node's name: the object}), rig (its armature, or None), and where each
    object stood. What they're called in the model is said by called ({an object: its name there}), when Blender had to call
    them something else. again: the names of the meshes that a scene uses more than once, each of which is a copy, so that none
    starts as another was made to look."""

    def __init__(self, objects, names: list[str], called: dict | None = None):
        self.objects, called = objects, called or {}
        self.materials = {s.material for ob in objects if ob.type == "MESH" for s in ob.material_slots}
        self.where = {ob: ob.matrix_world.copy() for ob in objects}
        self.data = {ob: ob.data for ob in objects if ob.type == "MESH"}   # (as it came in)
        self.shared = {data for data, many in Counter(self.data.values()).items() if many > 1}   # (Blender's own count of its users can be wrong here)
        self.rigs = [ob for ob in objects if ob.type == "ARMATURE"]
        self.meshes, self.used, self.again = {}, set(), set()
        for held in [*objects, *(ob.data for ob in objects if ob.data), *(ob.data.shape_keys for ob in objects if ob.type == "MESH" and ob.data.shape_keys)]:
            held.animation_data_clear()   # (a model's own animation would move it from where the prefab has it)
        left = [ob for ob in objects if ob.type == "MESH"]
        short = lambda n: n.encode("utf-8")[:63].decode("utf-8", "ignore")   # noqa: E731
        for exact in (True, False):
            for name in names:
                if name in self.meshes:
                    continue
                found = next((ob for ob in left for its in [called.get(ob, ob.name)]
                              if its == short(name) or not exact and re.fullmatch(re.escape(short(name)[:59]) + r".*\.\d{3,}", its)), None)
                if found is not None:
                    self.meshes[name] = found
                    left.remove(found)
        if len(names) == 1 and len(left) == 1 and not self.meshes:   # (one mesh, called something else)
            self.meshes[names[0]] = left[0]

    def rig_of(self, bone: str):
        """The armature with this bone."""
        return next((r for r in self.rigs if bone in r.data.bones), None)


class Rig:
    """A skeleton in the scene: ob, nodes ({a bone: its node}), moves ({a bone: from a place in the armature at rest to where it
    is in the scene, posed}), world (the armature's own place), names of bones that were added (added), and base (where the
    armature stood as it came in), called (its name in Unity), and after ({a bone: from its node's place to its own, which never changes})."""

    def __init__(self, ob, base: Matrix):
        self.called = ob.name
        self.ob, self.base, self.nodes, self.moves, self.world, self.added, self.pose, self.after = ob, base, {}, {}, base.copy(), {}, {}, {}


class Assembler:
    """Puts one prefab together in a collection."""

    def __init__(self, context, prefab: prefabs.Prefab, dressed: dressing.Dressed, kits: dict[str, Kit], collection, material, merge: bool = True,
                 share: dict | None = None, names: dict | None = None, paint=None, alike: dict | None = None, light=None):
        self.context, self.prefab, self.dressed, self.kits, self.collection, self.material = context, prefab, dressed, kits, collection, material
        self.merge = merge                   # whether an outfit's bones become the avatar's, or its skeleton stays its own
        self.share = share                   # {(a mesh, its materials): the mesh data that's that}, for a scene: one of a hundred rocks is
                                             # each of them (only one nothing bends or changes: kept for all of a scene's parts)
        self.names = names                   # {"objects" or "meshes": free_name's tried}, kept for all of a scene's parts
        self.paint, self.alike = paint, alike if alike is not None else {}   # a particle's material, by Unity's for it (None: with no particles),
                                             # and the meshes they are, kept for all of a scene's parts
        self.light = light                   # a scene's baked lighting (lighting.Light), or None
        self.given_off = 0                   # particle systems that only another's particles give off: those aren't brought in
        self.beyond: set = set()             # and what the others do that Blender's don't
        self.sets: dict = {}                 # {what an armature is called in Unity: the avatar's bones that are its}
        self.past: set = set()               # {the shape keys that are set past what Unity shows}
        self.stood: dict = {}
        self.plain: dict = {}
        self.rests: dict = {}
        self.made: dict = {}                 # {a node: its object}
        self.after: dict = {}                # {a node whose object no bones bend: from that node's place to the object's, which never changes}
        self.hangs: dict = {}                # {the same: (the Rig it's on, the bone of it)}
        self.rigs: list[Rig] = []
        self.left_out: list[str] = []
        self.unsettled: list[str] = []      # [the parts with points that couldn't be fitted on their own bones (settle())]
        self.inside: dict = {}               # {a model's own top node: {a name: the node}}
        self.hidden = set()
        self.rested: dict = {}               # {(an object, a shape key): 0 to 100, with every toggle off}
        self.set_here: dict = {}             # {an object: {a shape key the prefab sets to more than nothing: 0 to 100}}
        self.unlinked: list = []             # [(an object, a shape key)]: an outfit's, kept as its prefab sets it, not following the body's
        self.unmatched: list = []            # [(a node's name, Unity's number for a shape key)]: set by the prefab, and its mesh hasn't got it

    # ------------------------------------------------------------------ where things are, in Unity's space

    def stands(self, node) -> Matrix:
        """Where a node is once the avatar is built: as the prefab has it, but what VRCFury snaps to a bone is at that bone."""
        chain = []
        while node is not None and node not in self.stood:
            chain.append(node)
            node = node.parent
        world = self.stood[node] if node is not None else Matrix()
        for n in reversed(chain):
            bone = self.dressed.onto.get(n) if n in self.dressed.snapped else None
            if bone is not None and bone is not n:
                at, turn, size = self.stands(bone).decompose()
                world = Matrix.LocRotScale(at, turn, self.size_of(n, size))
            else:
                world = world @ placed((n.at, n.turn, n.size))
            self.stood[n] = world
        return self.stood[n] if chain else world

    def unjoined(self, node) -> Matrix:
        """Where a node is in the prefab itself, before anything's joined."""
        if node not in self.plain:
            chain = []
            while node is not None and node not in self.plain:
                chain.append(node)
                node = node.parent
            world = self.plain[node] if node is not None else Matrix()
            for n in reversed(chain):
                world = self.plain[n] = world @ placed((n.at, n.turn, n.size))
            return world
        return self.plain[node]

    def size_of(self, node, theirs: Vector) -> Vector:
        """How big a node is once it's snapped to a bone this big, as VRCFury has it (dressing.sized)."""
        first, bone, how = self.dressed.snapped[node]
        if how == "own":
            return self.unjoined(node).to_scale()
        if not isinstance(how, str):
            return theirs * how
        by = abs(self.unjoined(first).to_scale().x) / max(abs(self.unjoined(bone).to_scale().x), 1e-9)
        if how == "tens" and by > 0:   # (up from three quarters of the way, as it does)
            tens = math.log10(by)
            by = 10.0 ** (math.ceil(tens) if tens % 1 > 0.75 else math.floor(tens))
        return theirs * by

    def rest(self, guid: str, name: str, mesh: bool = False, of: str = "") -> Matrix:
        """Where a model has one of its nodes, in the model: one with a mesh, or a bone, where it was as the model's meshes were put on it (of: a
        mesh's node, as that one was), since that's where Unity and Blender both measure a mesh from. (A bone and a mesh can have one name.) ""
        for its only top node, when that's what Unity takes the model for."""
        key = (guid, name, mesh, of)
        if key not in self.rests:
            out, held, binds = Matrix(), self.prefab.rest.get(guid, {}), self.prefab.binds.get(guid, {})
            places = held.get((name, mesh)) or held.get((name, not mesh)) or []
            bind = (binds.get((of, name)) or binds.get(("", name))) if not mesh else None
            if bind is not None:
                out, places = Matrix(bind[0]), places[len(places) - bind[1]:]
            for place in places:
                out = out @ placed(place)
            self.rests[key] = out
        return self.rests[key]

    def moved(self, node, guid: str, name: str, mesh: bool = False, of: str = "") -> Matrix:
        """How far the node is from where the model has the one of this name, in Blender's space."""
        return TURN @ self.stands(node) @ self.within(guid, name, mesh, of)

    def within(self, guid: str, name: str, mesh: bool = False, of: str = "") -> Matrix:
        """From a node's own place, in Unity's space, to the model's as Blender brought it in: the same wherever that node is."""
        return Matrix.Scale(self.prefab.sizes.get(guid, 1.0), 4) @ undone(self.rest(guid, name, mesh, of)) @ BACK

    # ------------------------------------------------------------------ skeletons

    def nodes_of(self, top) -> dict:
        """{a name: the node} for a model's own nodes, under its top one."""
        if top not in self.inside:
            own = [n for n in top.walk() if n is not top and n.whose is top]
            held = self.inside[top] = {}
            for n in (*(n for n in own if not n.mesh), *(n for n in own if n.mesh)):   # (a bone before a mesh of the same name)
                held.setdefault(n.part.rsplit("/", 1)[-1] if n.part else n.name, n)
        return self.inside[top]

    def stand(self, ob, base: Matrix, guid: str, top, nodes: dict) -> Rig:
        """A model's armature where Unity has it, posed as Unity has it. nodes: {a bone: its node}."""
        rig = Rig(ob, base)
        first = next((b.name for b in ob.data.bones if b.name in nodes), None)   # (one whose model was unpacked in Unity: its first bone says)
        rig.world = (self.moved(top, guid, "") if top.model or first is None else self.moved(nodes[first], guid, first)) @ base
        for bone in ob.data.bones:   # (a bone comes after the one it's in)
            node = nodes.get(bone.name)
            if node is not None:
                rig.nodes[bone.name] = node
                rig.moves[bone.name] = self.moved(node, guid, bone.name) @ base
                rig.after[bone.name] = self.within(guid, bone.name) @ base @ bone.matrix_local
            else:
                rig.moves[bone.name] = rig.moves[bone.parent.name] if bone.parent else rig.world
        ob.parent, ob.matrix_world = None, rig.world
        back = undone(rig.world)
        for bone in ob.data.bones:
            posed = rig.pose[bone.name] = back @ rig.moves[bone.name] @ bone.matrix_local
            above = bone.parent
            local = undone(bone.matrix_local) @ (above.matrix_local @ undone(rig.pose[above.name]) if above else Matrix()) @ posed
            ob.pose.bones[bone.name].matrix_basis = Matrix() if same(local, Matrix()) else local   # (the model may come in posed)
        self.rigs.append(rig)
        return rig

    def body(self) -> Rig | None:
        """The avatar's skeleton."""
        top = self.dressed.body
        if top is None:
            return None
        nodes = self.nodes_of(top)
        # (one whose model was unpacked in Unity: the model its own meshes are from)
        own = [top.model] if top.model else dict.fromkeys(n.mesh[0] for n in self.prefab.nodes if n.mesh and n.skinned and any(
            b is not None and b.whose is top for b in n.bones or []))
        share = lambda r: sum(b.name in nodes for b in r.data.bones)   # noqa: E731
        found = max(((share(r), guid, r) for guid in own if guid in self.kits for r in self.kits[guid].rigs), key=lambda f: f[0], default=None)
        if not found or not found[0]:
            return None
        _, guid, rig = found
        kit = self.kits[guid]
        base = kit.where[rig]
        if rig in kit.used or kit.again:   # (a scene with the same avatar twice: each has a skeleton of its own)
            rig = rig.copy()
            rig.data = rig.data.copy()
        else:
            kit.used.add(rig)
        return self.stand(rig, base, guid, top, nodes)

    def its_own(self, kit: Kit, guid: str, node, bones: dict, groups: list[str]) -> Rig | None:
        """A skeleton for a mesh that isn't on the avatar's: its model's, one for each time the model is used."""
        top = node.whose or node.parent or node
        key = (id(top), guid)
        if key not in self.own:
            source = next((r for r in kit.rigs if any(g in r.data.bones for g in groups)), None)
            if source is None:
                return None
            if source in kit.used or kit.again:
                ob = source.copy()
                ob.data = source.data.copy()
            else:
                ob = source
                kit.used.add(source)
            self.link(ob)
            nodes = self.nodes_of(top) if node.whose else bones
            self.own[key] = self.stand(ob, kit.where[source], guid, top if node.whose else node.root or node, nodes)
            self.own[key].called = top.name
            self.call(ob, bpy.data.objects, top.name)
            if not self.dressed.visible(top):
                self.hidden.add(ob)
        return self.own[key]

    def call(self, thing, all_of_them, name: str, kind: str = "objects") -> None:
        """Give something a name nothing else has, as call() does."""
        call(thing, all_of_them, name, self.names.setdefault(kind, {}) if self.names is not None else None)

    def link(self, ob) -> None:
        """An object, in the prefab's collection and no other."""
        for c in list(ob.users_collection):
            if c is not self.collection:
                c.objects.unlink(ob)
        if ob.name not in self.collection.objects:
            self.collection.objects.link(ob)

    # ------------------------------------------------------------------ meshes

    def run(self) -> None:
        """All of it."""
        for _ in self.steps():
            pass

    def steps(self):
        """All of it, a part at a time: how much is done after each, 0 to 1."""
        self.own: dict = {}
        self.linked: dict = {}               # {(a mesh, its materials): the mesh data that's that}, of a model's objects that are of one mesh
        drawn = [n for n in self.prefab.nodes if n.mesh]
        rig = self.body()
        if rig is not None:
            self.link(rig.ob)
            self.call(rig.ob, bpy.data.objects, (self.dressed.avatar or self.dressed.body).name)
            if self.dressed.avatar is not None:
                rig.ob[STANDS] = [x for row in rig.world for x in row]
        sources = {}
        for node in drawn:
            guid, number = node.mesh
            if guid == prefabs.BUILT_IN:
                shape = prefabs.SHAPES.get(number)
                if shape:
                    sources[node] = (None, shape)
                continue
            kit = self.kits.get(guid)
            what, name = self.prefab.parts.get(guid, {}).get(number, ("", ""))
            if kit is None or what != "Mesh" or name not in kit.meshes:
                if guid not in self.prefab.missing:
                    self.left_out.append(node.name)
                continue
            sources[node] = (kit, name)
        bound, rigid, many = [], [], max(len(sources), 1)
        for n, (node, (kit, name)) in enumerate(sources.items()):
            yield 0.3 * n / many
            alike = (kit.data[kit.meshes[name]] if kit else node.mesh, tuple(node.materials) if node.materials is not None else None, self.light.on(node) if self.light else None)
            plain = not (node.skinned or node.bones or node.shapes or node in self.dressed.cut)
            key = alike if self.share is not None and plain else None
            shared = self.share.get(key) if key is not None else None
            if kit is None:
                ob, base = (bpy.data.objects.new(name, shared) if shared is not None else primitive(name)), Matrix()
            else:
                source = kit.meshes[name]
                base = kit.where[source]
                if source in kit.used or name in kit.again:
                    ob = source.copy()
                    ob.data = shared if shared is not None else source.data.copy()
                else:
                    ob = source
                    kit.used.add(source)
                    if shared is not None:
                        ob.data = shared
                    elif ob.data in kit.shared:   # (two of the model's objects are of one mesh, which has the materials: only those that look alike stay so)
                        plain = plain and ob.data.shape_keys is None
                        ob.data = plain and self.linked.get(alike) or ob.data.copy()
                        if plain:
                            self.linked[alike] = ob.data
            ob.parent = None
            self.call(ob, bpy.data.objects, node.name)
            if shared is None:   # (one that's shared is called what it is: the model's mesh, or Unity's cube)
                self.call(ob.data, bpy.data.meshes, node.name if key is None else name, "meshes")
            if key is not None:
                self.share.setdefault(key, ob.data)
            self.link(ob)
            self.made[node] = ob
            if not self.dressed.visible(node) or node.lod:
                self.hidden.add(ob)
            groups = weighted(ob) if kit is not None else {}
            (bound if groups and (node.skinned or node.bones) else rigid).append((node, ob, base, kit, name, groups))
        for n, (node, ob) in enumerate(self.made.items()):   # (once every copy is made: each starts as the model has it)
            yield 0.3 + 0.3 * n / many
            self.dress(node, ob)
        plans = [(b, self.plan(rig, *b)) for b in bound]
        if rig is not None:
            self.add_bones(rig)
        for n, ((node, ob, base, _kit, _name, groups), plan) in enumerate(plans):
            yield 0.6 + 0.4 * n / len(plans)
            if self.bind(ob, base, groups, *plan):
                self.unsettled.append(node.name)
        for node, ob, base, kit, name, _groups in rigid:
            self.stand_on(rig, node, ob, base, kit, name)
        if self.paint is not None:
            for node, ob, base in self.systems():
                self.stand_on(rig, node, ob, base, None, node.name)
        if rig is not None:
            brought = {name for name, *_ in rig.added.values()}
            gather(rig.ob, {(self.dressed.avatar or self.dressed.body).name: [b.name for b in rig.ob.data.bones if b.name not in brought], **self.sets})
        for own in self.own.values():
            gather(own.ob, {own.called: [b.name for b in own.ob.data.bones]})
            if rig is not None:   # (it goes where the avatar goes, though not as it's posed)
                own.ob.parent, own.ob.matrix_parent_inverse = rig.ob, undone(rig.world)
        self.follow()
        self.begin()
        for node, cut in self.dressed.cut.items():
            if node in self.made:
                self.trim(self.made[node], cut, node in getattr(self.dressed.live, "tilings", ()))
        for ob in self.hidden:
            ob.hide_render = True
            ob.hide_set(True)

    def plan(self, rig: Rig | None, node, ob, base, kit, name, groups):
        """Which skeleton a mesh goes on, and for each of its groups: how far Unity has that bone, and which bone it is."""
        guid = node.mesh[0]
        if node.whose is not None:
            bones = {**self.nodes_of(node.whose), **node.moved} if node.moved else self.nodes_of(node.whose)
        else:
            held = [b for b in node.bones or [] if b is not None]
            bones = {b.name: b for b in held}
            if not all(g in bones for g in groups) and len(node.bones or []) == len(ob.vertex_groups):   # (renamed: in their order)
                bones = {**{g.name: b for g, b in zip(ob.vertex_groups, node.bones) if b is not None}, **bones}
        joined = rig is not None and any(self.on_it(bones.get(g)) for g in groups)
        on = rig if joined else self.its_own(kit, guid, node, bones, list(groups))
        moves, names = {}, {}
        for g in groups:
            bone = bones.get(g)
            moves[g] = self.moved(bone, guid, g, of=name) if bone is not None else self.moved(node, guid, name, True)
            names[g] = g if not joined else self.bone_for(rig, kit, guid, bone, g) if bone is not None else next(iter(rig.ob.data.bones)).name
        if joined and node.whose is not self.dressed.body:
            theirs = [bones[g] for g in groups if g in bones]
            within = next((n for n in up(node) if all(n in up(b) for b in theirs)), None)   # (what has both the mesh and its bones in it)
            if theirs and any(b.whose is not self.dressed.body for b in theirs) and within not in (None, self.dressed.avatar, self.dressed.body):
                held = self.sets.setdefault(within.name, {})
                held.update(dict.fromkeys(names.values()))
                held.update(dict.fromkeys(rig.added[b][0] for t in theirs for b in up(t) if b in rig.added))
        return on, moves, names

    def on_it(self, node) -> bool:
        """Is a bone the avatar's, or one that becomes the avatar's?"""
        if not self.merge:
            return node is not None and self.dressed.body is not None and node.whose is self.dressed.body
        return self.dressed.bone(node) is not None

    def bone_for(self, rig: Rig, kit: Kit, guid: str, node, group: str) -> str:
        """The bone of the avatar's a group goes on: its own, the one it's joined to, or one that's added for it."""
        theirs = node if node.whose is self.dressed.body else self.dressed.onto.get(node)
        while theirs is not None:   # (joined to something that isn't a bone: the nearest that is)
            name = theirs.part.rsplit("/", 1)[-1] if theirs.part else theirs.name
            if name in rig.nodes:
                return name
            theirs = theirs.parent
        if node in rig.added:
            return rig.added[node][0]
        source = kit.rig_of(group)
        above = node.parent
        is_bone = above is not None and (self.dressed.bone(above) is not None or source is not None and above.name in source.data.bones)
        parent = self.bone_for(rig, kit, guid, above, above.name) if is_bone else None
        name, n = group, 0
        while name in rig.ob.data.bones or any(name == a[0] for a in rig.added.values()):
            n += 1
            name = f"{group}.{n:03}"
        rig.moves[name] = rig.moves[parent] if parent else rig.world
        if source is None:
            return parent or next(iter(rig.ob.data.bones)).name
        bone = source.data.bones[group]
        place = undone(rig.moves[name]) @ self.moved(node, guid, group) @ kit.where[source] @ bone.matrix_local
        length = max((self.moved(node, guid, group) @ kit.where[source]).to_scale().length / max(rig.moves[name].to_scale().length, 1e-9) * bone.length, 1e-4)
        rig.added[node] = (name, parent, place, length, bone.use_deform)
        return name

    def add_bones(self, rig: Rig) -> None:
        """The bones outfits brought, in the avatar's armature."""
        if not rig.added:
            return
        grow(self.context, rig.ob, rig.added.values())

    def bind(self, ob, base: Matrix, groups: dict, rig: Rig | None, moves: dict, names: dict) -> int:
        """A mesh on a skeleton: its points put where, with the skeleton in its pose, they're where Unity has them. Returns how
        many couldn't be fitted on their own bones (settle())."""
        if rig is None:
            ob.matrix_world = next(iter(moves.values())) @ base
            return 0
        out = settle(ob, groups, {g: moves[g] @ base for g in groups}, {g: rig.moves.get(names[g], rig.world) for g in groups})
        put_on(ob, rig.ob, names)
        return out

    def stand_on(self, rig: Rig | None, node, ob, base: Matrix, kit, name: str) -> None:
        """A mesh with no bones of its own, where Unity has it: on the bone it's in, when it's in one."""
        self.after[node] = (self.within(node.mesh[0], name, True) if kit is not None else BACK) @ base
        world = TURN @ self.stands(node) @ self.after[node]
        for m in [m for m in ob.modifiers if m.type == "ARMATURE"]:
            ob.modifiers.remove(m)
        bone = self.dressed.bone(node) if rig is not None else None
        if not self.merge and any(n in r.nodes.values() for r in self.own.values() for n in up(node)):
            bone = None   # (it's on an outfit's own skeleton, that's still its own)
        while bone is not None and (bone.part.rsplit("/", 1)[-1] if bone.part else bone.name) not in rig.nodes:
            bone = bone.parent
        if bone is not None:
            called = bone.part.rsplit("/", 1)[-1] if bone.part else bone.name
        else:   # (not on the avatar: on an outfit's own skeleton, when it's in one of that's bones)
            bones, bone = {n: (r, b) for r in self.own.values() for b, n in r.nodes.items()}, node
            while bone is not None and bone not in bones:
                bone = bone.parent
            if bone is not None:
                rig, called = bones[bone]
        if rig is None:
            ob.matrix_world = world
            return
        ob.parent, ob.matrix_basis = rig.ob, world
        if bone is None:
            ob.parent_type, ob.matrix_parent_inverse = "OBJECT", undone(rig.world)
            return
        ob.parent_type, ob.parent_bone = "BONE", called
        self.hangs[node] = rig, called
        held = rig.ob.data.bones[called]
        ob.matrix_parent_inverse = undone(rig.world @ rig.pose[called] @ Matrix.Translation((0, held.length, 0)))

    # ------------------------------------------------------------------ its particle systems

    def systems(self) -> list[tuple]:
        """Its particle systems, each made as an object (that particles.fill() gives its particles, once all is where it goes): [(its node, the object,
        how far its size differs from what it's in)]."""
        out, theirs = [], [n for n in self.prefab.nodes if n.particles is not None]
        given_off = {self.prefab.by_number.get(n) for node in theirs for n in particles.particles.gives_off(node.particles)}
        for node in theirs:
            said, refs = particles.particles.read(*node.particles), node.materials or [prefabs.NOTHING]
            if node in given_off or not particles.particles.seen(said):
                self.given_off += node in given_off
                continue
            own, behind = particles.over(said)
            look, trails = own and self.paint(refs[0], own), behind and self.paint(refs[1] if len(refs) > 1 and refs[1][0] else refs[0], behind)
            if look is None and trails is None:
                continue
            self.beyond.update(particles.beyond(said))
            world, base, node.draws = turned(self.stands(node)), Matrix(), node.draws and said["plays"]
            if said["scaled"] != "whole":   # (only as big as it is itself; or as big as it says, from a shape that's as big as what it's in makes it)
                at, turn, size = world.decompose()
                mine = Vector((node.size[0], node.size[2], node.size[1])) if said["scaled"] == "own" else Vector((1.0, 1.0, 1.0))
                base = undone(world) @ Matrix.LocRotScale(at, turn, mine)
                if said["scaled"] == "shape" and said["from"]["kind"] != "point":
                    said["from"]["size"] = [s * by for s, by in zip(said["from"]["size"], (size.x, size.z, size.y))]
                    said["from"]["at"] = [s * by for s, by in zip(said["from"]["at"], (size.x, size.z, size.y))]
            if own and look is None:   # (what they look like is left out: only their trails are to be seen)
                said["drawn"]["as"] = "nothing"
            shape = said["from"]
            source = self.made.get(self.prefab.by_number.get(shape.get("of"))) if shape.get("of") else self.solid(shape["mesh"]) if shape["kind"] == "mesh" else None
            ob = particles.make(node.name, said, look, trails, self.solid(said["drawn"]["mesh"]), source)
            self.call(ob, bpy.data.objects, node.name)
            self.link(ob)
            self.made[node] = ob
            if not self.dressed.visible(node) or node.lod:
                self.hidden.add(ob)
            out.append((node, ob, base))
        return out

    def solid(self, ref):
        """One of Unity's meshes by itself, as an object that's in no scene: for particles that are it, or that come from it. None when it isn't here."""
        key = ("mesh", *(ref or prefabs.NOTHING))
        if key not in self.alike:
            guid, number, ob = *key[1:], None
            what, name = self.prefab.parts.get(guid, {}).get(number, ("", ""))
            kit = self.kits.get(guid)
            if guid == prefabs.BUILT_IN and number in prefabs.SHAPES:
                ob = primitive(prefabs.SHAPES[number])
            elif kit is not None and what == "Mesh" and name in kit.meshes:
                source = kit.meshes[name]
                ob = bpy.data.objects.new(name, source.data.copy())
                ob.shape_key_clear()
                ob.data.materials.clear()
                ob.data.transform(turned(Matrix.Scale(self.prefab.sizes.get(guid, 1.0), 4) @ undone(self.rest(guid, name, True))) @ kit.where[source])
            self.alike[key] = ob
        return self.alike[key]

    # ------------------------------------------------------------------ how they look

    def dress(self, node, ob) -> None:
        """Its materials, by Unity's numbers for them, and its shape keys as they're set: the others off."""
        if node.mesh[0] != prefabs.BUILT_IN:
            only_used(ob)
        given = []
        for n, ref in enumerate(node.materials or []):
            made = self.material(ref)
            if made is None:
                continue
            if n < len(ob.material_slots):
                ob.material_slots[n].link = "DATA"
                ob.data.materials[n] = made
                given.append(n)
            elif not ob.data.materials:
                ob.data.materials.append(made)
                given.append(0)
        if self.light and self.light.on(node) is not None:
            self.light.put(node, ob, given)
        if given:
            materials.fit(ob)
        keys = ob.data.shape_keys
        if keys is None:
            return
        if node.mesh[0] not in self.prefab.set_keys:   # (Blender sets them as the model's file has them; most of Unity's versions don't)
            for key in keys.key_blocks[1:]:
                key.value = 0
        names = self.prefab.shapes.get(node.mesh[0], {}).get(self.prefab.parts.get(node.mesh[0], {}).get(node.mesh[1], ("", ""))[1], [])
        for n, value in dressing.shapes_of(node).items():
            key = shaping.find(ob, names[n]) if n < len(names) else None
            key = key or (keys.key_blocks[n + 1] if n + 1 < len(keys.key_blocks) else None)
            if key is None:
                if value:
                    self.unmatched.append((node.name, n))
                continue
            if shaping.put(ob, key, value * 100):
                self.past.add(key.name)
            if value:
                self.set_here.setdefault(ob, {})[key.name] = value * 100

    def begin(self, others=()) -> None:
        """The shape keys that toggles set as the avatar begins (hiding what's under a jacket, say). others: the meshes of the avatar this has
        been put on, that those for all of them set too."""
        whose = lambda node: list(others or self.made.values()) if node is None else [] if others else [ob for ob in [self.made.get(node)] if ob is not None]   # noqa: E731
        first = self.dressed.from_switches
        for node, name, value in self.dressed.keys[:first]:
            self.past.update(press(whose(node), name, value))
        for node, name in (*((node, name) for switch in self.dressed.switches for node, name, _ in switch.keys), *self.dressed.watched,
                           *((None, name) for switch in self.dressed.switches for name, _ in switch.others)):
            for ob in whose(node):   # (as they are with all its toggles off, to go back to)
                key = shaping.find(ob, name)
                if key is not None:
                    self.rested.setdefault((ob, name), shaping.weight(ob, key))
        for node, name, value in self.dressed.keys[first:]:
            self.past.update(press(whose(node), name, value))

    def trim(self, ob, cut: list, switched: bool = False) -> None:
        """Leave out the parts of a mesh its shader doesn't draw: a Mask, so they're there when you want them. switched: its toggles can bring them
        back, so it isn't hidden, though none of it is left."""
        if trimmed(ob, cut, first=not switched) and not switched:
            self.hidden.add(ob)

    def follow(self) -> None:
        """Outfits whose shape keys go with the body's: a driver on each, so moving the body's moves theirs."""
        for node, base, given in self.dressed.follow:
            mine, theirs = self.made.get(node), self.made.get(base)
            if mine is None or theirs is None or not mine.data.shape_keys or not theirs.data.shape_keys:
                continue
            self.unlinked += [(mine, name) for name in goes_with(mine, theirs, given, self.set_here.get(mine))]


def up(node) -> list:
    """A node, and each it's in."""
    out = []
    while node is not None:
        out.append(node)
        node = node.parent
    return out


def gather(armature, sets: dict) -> None:
    """An armature's bones in collections of their own: {what one's called: its bones}. A bone can be in several."""
    held = armature.data.collections
    for name, bones in sets.items():
        name = free_name((), name, contents.LONGEST_NAME)
        there = held.get(name) or held.new(name)
        for bone in bones:
            if bone in armature.data.bones:
                there.assign(armature.data.bones[bone])


def press(meshes, name: str, value: float) -> set[str]:
    """Set a shape key, 0 to 100 as Unity has it, on each of these that has it. Returns its name when that's past what Unity shows."""
    past = [shaping.put(ob, key, value) for ob in meshes for key in [shaping.find(ob, name)] if key is not None]
    return {name} if any(past) else set()


def goes_with(ob, theirs, given: dict | None, own: dict | None = None) -> list[str]:
    """A mesh's shape keys go with another's of the same name, or with those given ({its own: the other's}). own: {a shape key its prefab
    sets: to what, 0 to 100}; one of those set otherwise than the other's is kept as it is, since that's how you set it. Returns their names."""
    source, kept = theirs.data.shape_keys, []
    for key in ob.data.shape_keys.key_blocks[1:]:
        name = key.name if given is None else given.get(key.name)
        other = source.key_blocks.get(name) if name else None
        if other is None:
            continue
        if own and key.name in own and abs(own[key.name] - shaping.weight(theirs, other)) > 0.01:
            kept.append(key.name)
            continue
        key.slider_min, key.slider_max = min(key.slider_min, other.slider_min), max(key.slider_max, other.slider_max)
        driver = key.driver_add("value").driver
        driver.type = "AVERAGE"
        var = driver.variables.new()
        var.targets[0].id_type, var.targets[0].id = "KEY", source
        var.targets[0].data_path = other.path_from_id("value")
    return kept


def grow(context, armature, bones, joined=(), under=None, shorter=None, lies=None) -> None:
    """New bones in an armature: [(its name, the bone it's in or None, where, how long, whether meshes move with it)]. joined: those that begin
    where the one they're in ends. For bones that are there already: under, {one: what it's to be in now}, shorter, {one: how long it's to be}, and
    lies, {one: where it's to rest}."""
    view = context.view_layer
    was, hidden = view.objects.active, armature.hide_get()
    armature.hide_set(False)
    view.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")
    try:
        edit = armature.data.edit_bones
        for name in under or {}:   # (or it would go along as what it's joined to gets shorter)
            edit[name].use_connect = False
        for name, length in (shorter or {}).items():
            edit[name].length = length
        for name, parent, place, length, deform in bones:
            bone = edit.new(name)
            at, turn, _ = place.decompose()
            bone.head, bone.tail = (0, 0, 0), (0, length, 0)
            bone.matrix = Matrix.LocRotScale(at, turn, None)
            bone.length, bone.parent, bone.use_deform = length, edit.get(parent) if parent else None, deform
            bone.use_connect = name in joined
        for name, parent in (under or {}).items():
            edit[name].parent = edit[parent]
            edit[name].use_connect = name in joined
        for name, place in (lies or {}).items():
            edit[name].matrix = place
    finally:
        bpy.ops.object.mode_set(mode="OBJECT")
        view.objects.active = was
        armature.hide_set(hidden)


def settle(ob, groups: dict, given: dict, taken: dict) -> int:
    """Move a mesh's points to where they have to be for a skeleton to show them in their place. For each group: given, from the
    mesh to where it should show, and taken, how the skeleton moves what's on its bone. Returns how many points couldn't be
    fitted on their own bones (fitted() says how they were), so one bone scaled to nothing doesn't stop the whole import."""
    first_given, first_taken = next(iter(given.values())), next(iter(taken.values()))
    n = len(ob.data.vertices)
    if all(same(m, first_given) for m in given.values()) and all(same(m, first_taken) for m in taken.values()):
        ways, out = fitted([(np.zeros(1, dtype=int), np.ones(1))], 1, [first_given], [first_taken])   # (one move for all of them)
        reshape(ob, ways[0])
        return n if out else 0
    order = list(groups)
    ways, out = fitted([groups[g] for g in order], n, *(np.array([[list(r) for r in held[g]] for g in order], dtype=float) for held in (given, taken)))
    reshape(ob, ways)
    return out


FLAT = 1e-12                     # a way back with less than this determinant has none: something on it is scaled to nothing


def fitted(groups: list, n: int, given, taken) -> tuple:
    """For each of n points: the move that puts it where the skeleton shows it in its place, and how many had to be fitted
    some other way. groups: (its points, their weights) for each group, given and taken: each group's (4 4) matrices. A point
    on bones Blender can't undo (one scaled to nothing, or with no number at all) is fitted on those of its bones that can be,
    or on the first of all the groups' that can, or left where it is; and one whose place isn't a number is left where it is."""
    eye = np.eye(4)
    if not n:
        return np.zeros((0, 4, 4)), 0
    given, taken = np.asarray(given, dtype=float), np.asarray(taken, dtype=float)
    good = lambda m: np.isfinite(m).all(axis=(-2, -1)) & (np.abs(np.linalg.det(np.nan_to_num(m))) >= FLAT)   # noqa: E731
    known, undoable = np.isfinite(given).all(axis=(1, 2)), good(taken)
    stand_to = given[known][0] if known.any() else eye
    stand_back = taken[undoable][0] if undoable.any() else eye
    known &= np.isfinite(taken).all(axis=(1, 2))   # (a bone that isn't a number: as if it weren't there; one scaled to nothing still counts)
    given, taken = np.where(known[:, None, None], given, stand_to), np.where(known[:, None, None], taken, stand_back)
    to, back, own = np.zeros((n, 4, 4)), np.zeros((n, 4, 4)), np.zeros((n, 4, 4))
    total, owned, odd = np.zeros(n), np.zeros(n), np.zeros(n, dtype=bool)
    for k, (points, weights) in enumerate(groups):
        to[points] += weights[:, None, None] * given[k]
        back[points] += weights[:, None, None] * taken[k]
        total[points] += weights
        if undoable[k]:
            own[points] += weights[:, None, None] * taken[k]
            owned[points] += weights
        if not known[k]:
            odd[points] = True
    loose = total < 1e-6
    to[loose], back[loose], total[loose] = stand_to, stand_back, 1.0
    to, back = to / total[:, None, None], back / total[:, None, None]
    flat = ~good(back)
    mended = flat & (owned >= 1e-6)
    back[mended] = own[mended] / owned[mended, None, None]   # (on the bones it has that can be undone)
    back[~good(back)] = stand_back
    ways = np.empty((n, 4, 4))
    try:
        ways[:] = np.linalg.solve(back, to)
    except np.linalg.LinAlgError:   # (shouldn't be, now: the nearest there is, then, or where they are)
        try:
            ways[:] = np.linalg.pinv(back) @ to
        except np.linalg.LinAlgError:
            ways[:] = eye
    lost = ~np.isfinite(ways).all(axis=(1, 2))
    ways[lost] = eye
    return ways, int(np.count_nonzero((odd | flat | lost) & ~loose))


def put_on(ob, armature, names: dict) -> None:
    """A mesh on a skeleton, in its space. names: {its group: the bone it's for there}."""
    rename_groups(ob, names)
    ob.parent, ob.parent_type, ob.matrix_parent_inverse, ob.matrix_basis = armature, "OBJECT", Matrix(), Matrix()
    held = [m for m in ob.modifiers if m.type == "ARMATURE"]
    for m in held[1:]:
        ob.modifiers.remove(m)
    modifier = held[0] if held else ob.modifiers.new("Armature", "ARMATURE")
    modifier.object = armature


def weighted(ob) -> dict:
    """{a vertex group: (its points, their weights)} for the groups that hold any."""
    out: dict[int, tuple[list, list]] = {}
    for v in ob.data.vertices:
        for g in v.groups:
            if g.weight > 0:
                points, weights = out.setdefault(g.group, ([], []))
                points.append(v.index)
                weights.append(g.weight)
    return {g.name: (np.array(out[g.index][0]), np.array(out[g.index][1])) for g in ob.vertex_groups if g.index in out}


def only_used(ob) -> None:
    """The materials a mesh's faces use, and no others, in the order its faces first use them: as Unity numbers them."""
    mesh = ob.data
    if len(mesh.materials) < 2 or not len(mesh.polygons):
        return
    faces = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("material_index", faces)
    faces = np.clip(faces, 0, len(mesh.materials) - 1)
    used, first = np.unique(faces, return_index=True)
    used = used[np.argsort(first)]
    if list(used) == list(range(len(mesh.materials))):
        return
    kept = [mesh.materials[int(n)] for n in used]
    now = np.zeros(len(mesh.materials), dtype=np.int32)
    now[used] = np.arange(len(used))
    mesh.materials.clear()
    for m in kept:
        mesh.materials.append(m)
    mesh.polygons.foreach_set("material_index", now[faces])
    mesh.update()


def reshape(ob, ways) -> None:
    """Move a mesh's points, and those of its shape keys: ways is one matrix, or one for each."""
    mesh = ob.data
    blocks = mesh.shape_keys.key_blocks if mesh.shape_keys else []
    if ways.ndim == 2 and np.allclose(ways, np.eye(4), atol=1e-6):
        return
    for held in [mesh.vertices, *(b.data for b in blocks)]:
        flat = np.empty(len(held) * 3, dtype=np.float32)
        held.foreach_get("co", flat)
        co = np.hstack([flat.reshape(-1, 3), np.ones((len(held), 1), dtype=np.float32)])
        out = co @ ways.T if ways.ndim == 2 else np.einsum("nij,nj->ni", ways, co)
        held.foreach_set("co", out[:, :3].astype(np.float32).ravel())
    if ways.ndim == 2 and np.linalg.det(ways[:3, :3]) < 0:
        mesh.flip_normals()
    mesh.update()


def rename_groups(ob, names: dict) -> None:
    """Each group called what its bone is on this skeleton; two that are one bone's now, put together."""
    held = {}
    for group in list(ob.vertex_groups):
        want = names.get(group.name, group.name)
        held.setdefault(want, []).append(group)
    renamed = []
    for want, groups in held.items():
        keep = groups[0]
        for other in groups[1:]:
            # (gathered first: adding to a point's groups moves them)
            given = [(v.index, g.weight) for v in ob.data.vertices for g in v.groups if g.group == other.index]
            for point, weight in given:
                keep.add([point], weight, "ADD")
        renamed.append((keep, want, groups[1:]))
    extra = [g for _, _, more in renamed for g in more]
    wanted = {keep.name: want for keep, want, _ in renamed}
    for name in [g.name for g in extra]:
        ob.vertex_groups.remove(ob.vertex_groups[name])
    for n, group in enumerate(ob.vertex_groups):   # (through names nothing has: two can swap theirs)
        wanted[f"hoard {n}"] = wanted.pop(group.name)
        group.name = f"hoard {n}"
    for group in ob.vertex_groups:
        group.name = wanted[group.name]


# Where a texture is on each side of Unity's cube, by which way (Unity's) the side faces: how far along it is from a point's x, y and z
CUBE_UV = {(0, 0, 1): lambda x, y, z: (0.5 - x, 0.5 + y), (0, 0, -1): lambda x, y, z: (0.5 - x, 0.5 - y), (0, 1, 0): lambda x, y, z: (0.5 - x, 0.5 - z),
           (0, -1, 0): lambda x, y, z: (0.5 - x, 0.5 + z), (1, 0, 0): lambda x, y, z: (0.5 + z, 0.5 + y), (-1, 0, 0): lambda x, y, z: (0.5 - z, 0.5 + y)}


def primitive(shape: str):
    """One of Unity's own meshes, the size Unity has it, with a texture where Unity has it on its cube, plane and quad."""
    mesh, bm = bpy.data.meshes.new(shape), bmesh.new()
    laid = bm.loops.layers.uv.new("UVMap")   # (made first: Blender lays a texture on a shape only where it has a UV map already)
    if shape == "Cube":
        bmesh.ops.create_cube(bm, size=1.0)
        bm.normal_update()
        for face in bm.faces:
            n = face.normal
            on = CUBE_UV[-round(n.x), round(n.z), -round(n.y)]
            for corner in face.loops:
                at = corner.vert.co
                corner[laid].uv = on(-at.x, at.z, -at.y)
    elif shape in ("Sphere", "Capsule"):
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=0.5, calc_uvs=True)
        if shape == "Capsule":
            for v in bm.verts:
                v.co.z += 0.5 if v.co.z > 0 else -0.5
    elif shape == "Cylinder":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=0.5, radius2=0.5, depth=2.0, calc_uvs=True)
    elif shape == "Plane":
        bmesh.ops.create_grid(bm, x_segments=10, y_segments=10, size=5.0, calc_uvs=True)
    else:   # (a quad stands up, facing Unity's -Z: Blender's +Y)
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True, matrix=Matrix.Rotation(np.pi / 2, 4, "X") @ Matrix.Rotation(np.pi, 4, "Y"))
    bm.to_mesh(mesh)
    bm.free()
    return bpy.data.objects.new(shape, mesh)


def clear(kits: dict[str, Kit]) -> None:
    """Take away what came in with the models and isn't used: outfits' own skeletons, and the materials and pictures the
    models name, which Unity's took the place of."""
    meshes, rigs, materials = set(), set(), set()
    for kit in kits.values():
        meshes.update(kit.data.values())
        for ob in kit.objects:
            data = ob.data
            if ob.type == "MESH":
                meshes.add(data)
                materials.update(m for m in kit.materials if m is not None)
            elif ob.type == "ARMATURE":
                rigs.add(data)
            if ob not in kit.used:
                bpy.data.objects.remove(ob)
    for held, kind in ((meshes, bpy.data.meshes), (rigs, bpy.data.armatures)):
        for data in held:
            if data.users == 0:
                kind.remove(data)
    pictures = set()
    for m in materials:
        if m.users == 0:
            pictures.update(n.image for n in (m.node_tree.nodes if m.node_tree else ()) if n.type == "TEX_IMAGE" and n.image)
            bpy.data.materials.remove(m)
    for image in pictures:
        if image.users == 0:
            bpy.data.images.remove(image)


MASKED = "Hidden in Unity"   # the vertex group, and the Mask, of what a mesh's shader leaves out
CUT = "hoard_cut"                # on a mesh that has had one: with no Mask on it any more, you've taken that away


def trimmed(ob, cut: list, first: bool = False, masks: bool = True) -> bool:
    """Leave out the parts of a mesh its shader doesn't draw (cut: [(which of its materials, which UV map, {(across, up): a tile it
    leaves out})]), with a Mask, or put them back: again, with a toggle. A Mask that you've taken away stays away, and its vertex group is kept up with. first:
    as it comes in, when a mesh that's all left out is only hidden. masks: whether it may have one. Whether it's all left out."""
    mesh = ob.data
    count = len(mesh.polygons)
    starts, slots, gone = np.empty(count, np.int32), np.empty(count, np.int32), np.zeros(count, bool)
    if not count:
        return False
    mesh.polygons.foreach_get("loop_start", starts)
    mesh.polygons.foreach_get("material_index", slots)
    corners = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", corners)
    many = np.diff(starts, append=len(mesh.loops))
    for slot, which, tiles in cut:
        if which >= len(mesh.uv_layers):
            continue
        flat = np.empty(len(mesh.loops) * 2, np.float32)
        mesh.uv_layers[which].data.foreach_get("uv", flat)
        at = np.floor(np.add.reduceat(flat.reshape(-1, 2), starts, axis=0) / many[:, None])
        for across, up in tiles:
            gone |= (slots == slot) & (at[:, 0] == across) & (at[:, 1] == up)
    if first and gone.all():
        return True
    group, taken = ob.vertex_groups.get(MASKED), masked(ob) is False
    if group is None and (taken or not gone.any()):
        return bool(gone.all())
    if group is None:
        group = ob.vertex_groups.new(name=MASKED)
    group.remove(list(range(len(mesh.vertices))))
    if gone.any():
        kept = np.zeros(len(mesh.vertices), bool)
        kept[corners[np.repeat(~gone, many)]] = True
        group.add(np.flatnonzero(~kept).tolist(), 1.0, "REPLACE")
    ob[CUT] = True
    if masks and not taken:
        mask(ob)
    return bool(gone.all())


def masked(ob) -> bool | None:
    """Has a mesh the Mask that leaves parts of it out? False when it had one and you've taken it away, None when it never had."""
    return True if MASKED in ob.modifiers else False if CUT in ob or MASKED in ob.vertex_groups else None


def mask(ob) -> None:
    """Have what's in that vertex group left out."""
    held = ob.modifiers.get(MASKED) or ob.modifiers.new(MASKED, "MASK")
    held.vertex_group, held.invert_vertex_group = MASKED, True
