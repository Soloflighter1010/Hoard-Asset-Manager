"""Unity's particle systems in Blender: an object for each, that gives off Blender's own particles.

What a system does is said by Hoard's own reader (shared/particles.py). Here each becomes an emitter: a mesh with one small face for each
particle there'll ever be, where that one begins and turned the way it goes, and a table (two UV maps, that the emitter's textures read) of
when it comes, how long it lasts, how fast it goes and how big it is. So Blender's own particle settings do the rest, and everything in
Blender's Particles tab still works on them.

How a particle goes is worked out as Unity does it (ways()), and Blender's own speed, gravity and drag are the ones that come nearest (fitted()).
What it looks like changes with its age, which EEVEE's materials can't ask of a particle. So each system has up to SHOWN pictures, that its
particles take in turn, and each picture says when those that have it come (pictures()): its material works their age out from that.

A particle in Unity is a picture that faces whoever is looking. In a render, that's the scene's camera; in the viewport it's you: each picture
is there twice, in what faces the one and what faces the other (faces()), and follow() turns that as you turn the view.
"""
from __future__ import annotations

import json
import math
import re
import time
import zlib

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import animated
from .shared import particles
from .words import say

MARK = "hoard_particles"         # on an object that's a particle system: how it plays ("loops" or "once")
SAID = "hoard_system"            # and what particles.read() says of it
GIVEN = {"look": "hoard_look", "behind": "hoard_trail_look", "mesh": "hoard_mesh", "source": "hoard_from"}   # its materials (its own, and its trails'),
#                                  and the objects with the mesh its particles are, and with the one they come from
FITS = "hoard_fits"              # the scene it was worked out for: its first and last frame, and how many there are in a second
START = "hoard_start"            # on the nodes of a system from before Hoard for Blender 0.12: which of their inputs says when it began
FACES = "Hoard: what particles face"
HOLDS = "hoard_held_by"          # on what's held so, or turned as something else is: what it's held by. (Blender only saves what's used, and that a thing is in it isn't a use.)
SOLID = "hoard_solid"            # on a material of theirs that you can't see through
WHEN, TINT, SHEET, ROUND = "hoard_when", "hoard_tint", "hoard_sheet", "hoard_round"   # what a picture says of its particles: materials.py reads them
MANY = 5000                      # particles of one system at once, at most
AGAIN = 4 * MANY                 # and of one that comes again and again, in a round of it
IN_ALL = 100_000                 # and in all of the scene: fewer come of one that would be more, for as long as the scene is
EXACT = 1000                     # particles that Blender gives each its own face, however many there are
SHOWN = 32                       # different pictures of one system, at most
FINER = 6                        # as many times more, for those that are slowed down
STEPS = 24                       # how many steps a particle's way is worked out in
BITS = 12                        # how many steps a trail's shape is drawn in
PIECES = 5                       # how many pieces of its own a trail that bends is made of, at most: each follows the particle, that much later
DOWN = 9.81
UV = "UVMap"
STAYS = 60.0                     # seconds of a system that has been going since before the scene began, at most
STILL = 5e-4                     # metres a second: slower than this, Blender can't say which way something goes
SPECK = 1e-3                     # metres: how big an emitter's faces are
BEGAN = re.compile(r"frame([+-][\d.]+)")   # in what turns a picture as it goes: the frame it began at
OWN = "Hoard: working particles out"   # the scene they're worked out in, while they are
LONG, WORK, HELD = 3000, 10_000_000, 300_000_000   # the most frames they're worked out for ahead, of how many particles in all of those, and the most memory for that
WANDERS = 0.3                    # how much of what the air stirs a particle by is left to chance on its way
UNITYS = np.array(((-1.0, 0.0, 0.0), (0.0, 0.0, -1.0), (0.0, 1.0, 0.0)))   # Unity's x, y and z, in Blender


# ----------------------------------------------------------------------------- when they come

def start_of(said: dict) -> float:
    """How long before the scene begins a system began, in seconds: one that loops has been going for long enough that there's something to see."""
    if not said["loops"]:
        return 0.0
    life, rate = min(particles.most_of(said["life"]), STAYS), particles.most_of(said["rate"])
    whole_of_it = min(said["most"] / rate, STAYS) if rate else 0.0
    rounds = math.ceil(max(min(life, whole_of_it) if rate else life, said["long"] if said["bursts"] else 0.0) / said["long"])
    return (rounds * said["long"] + 0.35 * min(life, said["long"]) + said["wait"]) / max(said["speed"], 1e-3)


def comes(said: dict) -> tuple:
    """(when each particle comes, in seconds from when its system begins, in order; how long until the same come again)."""
    long, life, rate = said["long"], max(particles.most_of(said["life"]), 1e-3), particles.most_of(said["rate"])
    most, uneven = min(said["most"], MANY), any(isinstance(end, list) for end in said["rate"])
    if rate > 0 and said["loops"] and not uneven and not said["bursts"]:
        many = int(min(rate * life + 1, most))
        return np.arange(many) / rate, max(many / rate, life * 1.001)
    chance, one = np.random.default_rng(7), []
    if uneven:   # (how many have come by each time, the other way round)
        come = [particles.summed(end) for end in said["rate"]]
        come = np.array([(t, (a + b) / 2) for (t, a), (_, b) in zip(come[0], come[-1])])
        many = min(round(come[-1, 1] * long), AGAIN)
        one += (np.interp((np.arange(many) + 0.5) / max(many, 1), come[:, 1] / max(come[-1, 1], 1e-9), come[:, 0]) * long).tolist()
    elif rate > 0:
        one += (np.arange(min(math.ceil(rate * long - 1e-6), AGAIN)) / rate).tolist()
    for when, least, most_of_it, likely, times, gap in said["bursts"]:
        for n in range(times):
            if len(one) < AGAIN and chance.random() < likely:
                one += [when + n * gap] * min(math.ceil(least + (most_of_it - least) * chance.random()), most)
    if not one and said["bursts"]:   # (one that only sometimes comes: this time it does)
        when, _, most_of_it, *_ = max(said["bursts"], key=lambda b: b[3])
        one += [when] * min(math.ceil(most_of_it), most)
    rounds = max(math.ceil(min(life, STAYS) / long), 1) if said["loops"] else 1
    kept: list = []
    for when in sorted(t + n * long for n in range(rounds) for t in one):
        if len(kept) < most or kept[-most] + life <= when:   # (it gives off no more while there are as many as there may be)
            kept.append(when)
    again = max(rounds * long, life * 1.001, kept[-most] + life - kept[0] if len(kept) >= most else 0.0) if kept and said["loops"] else math.inf
    return np.array(kept[:AGAIN]), again


class Each:
    """Numbers for many at once: a particle each, or a picture each. The same ones whenever they're asked for."""

    def __init__(self, many: int, seed: int):
        self.many, self.seed, self.held = many, seed, {}

    def random(self, what: str, least: float = 0.0, most: float = 1.0):
        """One of each's own, by what it's for."""
        if what not in self.held:
            self.held[what] = np.random.default_rng([self.seed, zlib.crc32(what.encode())]).random(self.many)
        return least + (most - least) * self.held[what]

    def amount(self, ends: list, when, what: str):
        """An amount at a time (or at each's own): its own, between the amount's ends."""
        said = [np.interp(when, [t for t, _ in end], [v for _, v in end]) if isinstance(end, list) else end for end in ends]
        return np.broadcast_to(said[0] if len(said) == 1 else said[0] + (said[1] - said[0]) * self.random(what), (self.many,)).astype(float)

    def colour(self, held: dict, when, what: str):
        """A colour, and how much of it there is: (many, 4)."""
        said, when = [], self.random(what) if held["any"] else np.broadcast_to(when, (self.many,))
        for end in held["ends"]:
            runs = isinstance(end[0], (list, tuple))
            said.append(np.stack([np.interp(when, [k[0] for k in end], [k[n + 1] for k in end]) for n in range(4)], 1) if runs else np.tile(end, (self.many, 1)))
        return said[0] if len(said) == 1 else said[0] + (said[1] - said[0]) * self.random(what)[:, None]

    def any_way(self, what: str):
        """Any way at all: (many, 3)."""
        up, round_ = self.random(what + " up", -1.0, 1.0), self.random(what, 0.0, math.tau)
        out = np.sqrt(np.maximum(1 - up * up, 0))
        return np.stack((np.cos(round_) * out, np.sin(round_) * out, up), 1)


# ----------------------------------------------------------------------------- where they begin, and which way they go

def unit(v):
    """As long as one, whichever way it is."""
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def about(axis, by):
    """How a turn about each axis (as long as one) by an angle turns things: (many, 3, 3)."""
    x, y, z = np.moveaxis(np.asarray(axis, float), -1, 0)
    c, s = np.cos(by), np.sin(by)
    return np.moveaxis(np.array(((c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s), (y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s),
                                 (z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)))), (0, 1), (-2, -1))


def begins(said: dict, each: Each, born, source=None, own=None) -> tuple:
    """(where each particle begins, which way it goes), in the system's own space as Unity has it, from the shape it comes from. source: the object
    they come from, when that's a mesh. own: what takes something in the scene to that space."""
    s, many = said["from"], each.many
    none, ahead = np.zeros((many, 3)), np.tile((0.0, 0.0, 1.0), (many, 1))
    if s["kind"] == "point":
        return none, ahead
    part = each.random("round")
    if s["goes round"] == "on":
        part = born * s["round speed"] % 1.0
    elif s["goes round"] == "back":
        part = 1 - np.abs(born * s["round speed"] % 2.0 - 1)
    elif s["goes round"] == "spread":
        together = max([b[2] for b in said["bursts"]] or [min(particles.most_of(said["rate"]) * particles.most_of(said["life"]), said["most"])])
        part = np.arange(many) / max(together, 1.0) % 1.0
    turned = np.stack((np.cos(part * s["arc"]), np.sin(part * s["arc"]), np.zeros(many)), 1)
    deep = lambda power: each.random("deep", (1.0 - s["thick"]) ** power, 1.0) ** (1.0 / power)   # noqa: E731  (how far out in it: as full everywhere)
    forward = ahead
    if s["kind"] in ("ball", "half ball"):
        up = each.random("up", 0.0 if s["kind"] == "half ball" else -1.0, 1.0)
        forward = turned * np.sqrt(np.maximum(1 - up * up, 0))[:, None] + ahead * up[:, None]
        place = forward * (deep(3.0) * s["radius"])[:, None]
    elif s["kind"] == "cone":
        out = deep(2.0)
        forward = turned * np.sin(out * s["angle"])[:, None] + ahead * np.cos(out * s["angle"])[:, None]
        place = turned * (out * s["radius"])[:, None] + forward * each.random("along", 0.0, s["long"])[:, None]
    elif s["kind"] == "circle":
        forward, place = turned, turned * (deep(2.0) * s["radius"])[:, None]
    elif s["kind"] == "ring":
        round_ = each.random("about", 0.0, math.tau)
        forward = turned * np.cos(round_)[:, None] + ahead * np.sin(round_)[:, None]
        place = turned * s["radius"] + forward * (deep(2.0) * s["ring"])[:, None]
    elif s["kind"] == "line":
        forward, place = np.tile((0.0, 1.0, 0.0), (many, 1)), np.stack((each.random("along", -s["radius"], s["radius"]), none[:, 0], none[:, 0]), 1)
    elif s["kind"] == "mesh":
        place, forward = _surface(s, each, source, own) if source is not None else (none, ahead)
    else:
        place = np.stack([each.random(k, -0.5, 0.5) for k in "xyz"], 1)
        if s["kind"] == "sheet":
            place[:, 2] = 0.0
        else:   # (each one is moved out to a face; or to two, which meet at an edge)
            side = np.floor(each.random("side", 0.0, 2.9999))
            for k in range(3) if s["kind"] in ("box faces", "box edges") else ():
                out = (side == k) == (s["kind"] == "box faces")
                place[:, k] = np.where(out, np.where(each.random(f"face {k}") < 0.5, -0.5, 0.5), place[:, k])
    place = place * s["size"]
    for much, to in ((s["any way"], each.any_way("any way")), (s["outward"], unit(place))):
        if much > 0:
            forward = unit(forward * (1 - much) + to * much)
    if s["loose"] > 0:
        place = place + each.any_way("loose") * each.random("how loose", 0.0, s["loose"])[:, None]
    for k in (2, 0, 1):   # (the order Unity turns things in)
        if s["turn"][k]:
            by = about(np.eye(3)[k], math.radians(s["turn"][k])).T
            place, forward = place @ by, forward @ by
    return place + s["at"], forward


def _surface(s: dict, each: Each, source, own) -> tuple:
    """Places on the mesh they come from, and which way it faces there."""
    mesh = source.data
    held = mesh.vertices if s["points"] else mesh.polygons
    if not len(held):
        return np.zeros((each.many, 3)), np.tile((0.0, 0.0, 1.0), (each.many, 1))
    at, spots, facing = np.floor(each.random("on it", 0.0, 0.99999) * len(held)).astype(int), np.empty(len(held) * 3, np.float32), np.empty(len(held) * 3, np.float32)
    held.foreach_get("co" if s["points"] else "center", spots)
    held.foreach_get("normal", facing)
    spots, facing = spots.reshape(-1, 3)[at], facing.reshape(-1, 3)[at]
    if s["of"]:   # (another part of the prefab: from where that is)
        there = np.array(source.matrix_world)
        spots, facing = (spots @ there[:3, :3].T + there[:3, 3]) @ own[:3, :3].T + own[:3, 3], unit(facing @ there[:3, :3].T @ own[:3, :3].T)
    else:
        spots, facing = spots @ UNITYS, facing @ UNITYS
    return spots + facing * s["out"], facing


# ----------------------------------------------------------------------------- how they go

def ways(said: dict, each: Each, place, speed, size, life, own):
    """How far each particle has come from where it began, in the system's own space, at even steps of its life: (STEPS + 1, many, 3). own: what takes
    a way in Unity's world to that space."""
    moves, back, stirs, pushed = said["moves"], said["held back"], said["stirred"], said["pushed"]
    three = lambda of, x, what: np.stack([each.amount(end, x, f"{what} {k}") for k, end in enumerate(of)], 1)   # noqa: E731
    fine = FINER if back else 1   # (what's slowed down hard is mostly done with that in the first step)
    begun, out, dt = place, [np.zeros_like(place)], (life / STEPS / fine)[:, None]
    if stirs:   # (three waves on each axis, that go every way: near enough to Unity's noise)
        chance = np.random.default_rng([each.seed, 3])
        waves, shift = chance.normal(size=(3, 3, 3)), chance.random((3, 3)) * math.tau
        waves *= stirs["fine"] * 3.0 / np.linalg.norm(waves, axis=-1, keepdims=True)
    for n in range(STEPS * fine):
        x = (n + 0.5) / STEPS / fine
        push = np.array((0.0, -DOWN, 0.0)) @ own.T * each.amount(said["falls"], x, "falls")[:, None]
        if pushed:
            by = three(pushed["by"], x, "pushed")
            push = push + (by @ own.T if pushed["world"] else by)
        now = speed + push * dt
        if back:
            fast = np.maximum(np.linalg.norm(now, axis=1), 1e-6)
            slower = fast
            if back["how much"] > 0:
                slower = fast - np.maximum(fast - each.amount(back["speed"], x, "held to"), 0) * (1 - max(1 - back["how much"], 1e-4) ** (dt[:, 0] * 30))
            drag = each.amount(back["drag"], x, "drag") * (size * size * math.pi / 4 if back["by size"] else 1.0)
            slower = slower / (1 + drag * slower * dt[:, 0]) if back["by speed"] else slower * np.exp(-drag * dt[:, 0])
            now = now * (slower / fast)[:, None]
        flow, speed, spun = (speed + now) / 2, now, place
        if moves:
            by, middle = three(moves["by"], x, "by"), np.array(moves["about"])
            flow = flow + (by @ own.T if moves["world"] else by) + unit(place - middle) * each.amount(moves["out"], x, "out")[:, None]
            axis = three(moves["round"], x, "round")
            much = np.linalg.norm(axis, axis=1)
            if much.any():
                spun = np.einsum("nij,nj->ni", about(unit(axis), much * dt[:, 0]), place - middle) + middle
        if stirs:
            strong = three(stirs["by"], x, "stirred")
            at = place[:, None, None, :] + np.array((0.0, 0.0, x * float(life.mean()) * stirs["drifts"] / stirs["fine"]))
            flow = flow + np.sin((at * waves).sum(-1) + shift).sum(-1) * 0.4 * strong
        if moves:
            flow = flow * each.amount(moves["times"], x, "times")[:, None]
        place = spun + flow * dt
        if (n + 1) % fine == 0:
            out.append(place - begun)
    return np.array(out)


def bends(drag: float, times, second: float) -> tuple:
    """How far a speed of one, and a push of one, have come by each time: a frame at a time, as Blender goes."""
    if drag <= 0:
        return times, times * times / 2
    keeps, steps = math.exp(-drag / second), times * second
    gone = (1 - keeps ** steps) / (1 - keeps)
    return gone / second, (keeps / (1 - keeps) * (steps - gone) + steps / 2) / second ** 2


def fitted(way, life, second: float) -> tuple:
    """Blender's own (where each begins, from where it does in Unity, and its speed as it does (many, 3), gravity, drag) that come nearest to ways,
    in metres and seconds. way: (steps + 1, many, 3). second: how many frames there are in one."""
    at = np.arange(len(way))[:, None] / (len(way) - 1) * life[None, :]
    some = np.arange(len(life)) if len(life) <= 200 else np.linspace(0, len(life) - 1, 200).astype(int)

    def nearest(drag: float, out: bool, those) -> tuple:
        """The beginnings (out: they may be further out than Unity's), the speeds and the one gravity that come nearest with a drag, and how far off they are."""
        times, there = at[:, those], way[:, those]
        goes, falls = bends(drag, times, second)
        counts = (times * second > 0.99).astype(float) if out else np.ones_like(times)   # (until the next frame no one sees where it is)
        many = np.maximum(counts.sum(0), 1.0)
        first = goes - (goes * counts).sum(0) / many if out else goes
        first = first * counts
        whole = np.maximum((first * first).sum(0), 1e-12)

        def without(v):
            """What's left of a way, when a beginning and a speed have done what they can."""
            v = (v - (v * counts).sum(0) / many if out else v) * counts
            return v - first * ((v * first).sum(0) / whole)
        left, more = without(there[..., 2]), without(falls)
        pull = float((left * more).sum() / max((more * more).sum(), 1e-12))
        pull = pull if abs(pull) >= 1e-3 * DOWN else 0.0
        rest = there - np.stack((np.zeros_like(falls), np.zeros_like(falls), pull * falls), -1)
        speed = (rest * first[..., None]).sum(0) / whole[:, None]
        begins = ((rest - speed * goes[..., None]) * counts[..., None]).sum(0) / many[:, None] if out else np.zeros_like(speed)
        return begins, speed, pull, float((np.linalg.norm(rest - begins - speed * goes[..., None], axis=-1) ** 2 * counts).sum())

    def best(out: bool) -> tuple:
        """(how far off it is, the drag that's nearest)"""
        tried = [0.0, *(np.geomspace(0.05, 40, 48) / max(float(life.mean()), 1e-3))]
        off = [nearest(d, out, some)[3] for d in tried]
        n = int(np.argmin(off)) if min(off) < 0.98 * off[0] - 1e-9 else 0
        if not n:
            return off[0], 0.0
        low, high = tried[max(n - 1, 0)], tried[min(n + 1, len(tried) - 1)]   # (between those on either side of it)
        for _ in range(24):
            a, b = low + (high - low) * 0.382, low + (high - low) * 0.618
            low, high = (low, b) if nearest(a, out, some)[3] < nearest(b, out, some)[3] else (a, high)
        return nearest((low + high) / 2, out, some)[3], (low + high) / 2
    (off, drag), out = best(False), False
    path = float((np.linalg.norm(np.diff(way[:, some], axis=0), axis=-1).sum(0) ** 2).sum()) * len(way)
    if off > 0.05 ** 2 * path:   # (one that shoots out, then drifts: it's further out in a frame or two)
        nearer, other = best(True)
        further = nearest(other, True, some)[0]
        soon = np.linalg.norm(way[:len(way) // 6 + 1, some] - further, axis=-1).mean(1).min() < 0.35 * np.linalg.norm(further, axis=-1).mean()
        if nearer < 0.3 * off and soon:
            drag, out = other, True
    begins, speed, pull, _ = nearest(drag, out, np.arange(len(life)))
    return begins, speed, pull, drag


# ----------------------------------------------------------------------------- what they face

# For each way a particle can face: how Unity's right, up and away for it go, in what its pictures are held by
FACING = {"you": ((1, 0, 0), (0, 1, 0), (0, 0, -1)), "upright": ((1, 0, 0), (0, 0, 1), (0, 1, 0)), "flat": ((-1, 0, 0), (0, 0, -1), (0, -1, 0)),
          "own": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)), "world": ((-1, 0, 0), (0, 0, -1), (0, 1, 0)), "way": ((0, 0, 1), (1, 0, 0), (0, 1, 0))}


def faces(upright: bool, camera: bool):
    """What a file's pictures are held by, so that they face whoever is looking: you, in the viewport (follow() turns it), or the scene's camera, in
    a render. upright: only turned about, never tipped."""
    name = FACES + (", in renders" if camera else "") + (", upright" if upright else "")
    ob = bpy.data.objects.get((name, None))
    if ob is None:
        ob = bpy.data.objects.new(name, None)
        ob.rotation_euler = (math.pi / 2, 0, 0)
        if upright or camera:
            goes = ob.constraints.new("COPY_ROTATION")
            goes.target, goes.use_x, goes.use_y = faces(False, camera) if upright else bpy.context.scene.camera, not upright, not upright
            ob.rotation_euler = (0 if upright else math.pi / 2, 0, 0)
    if upright:
        ob[HOLDS] = faces(False, camera)
    return ob


def _hold(ob, by) -> None:
    """Put a picture in what it's held by, which is kept with it."""
    ob.parent = by
    if by is not None:
        ob[HOLDS] = by


@bpy.app.handlers.persistent
def mend(*_args) -> None:
    """Have what lost what it was held by held again: Hoard for Blender 0.12 and 0.13 made it so that Blender left that out of what it saved. And have what
    those made while this file is open kept."""
    for ob in [ob for ob in bpy.data.objects if MARK in ob and SAID in ob and ob.library is None]:
        try:
            said = json.loads(ob[SAID])
            how, by, facing, beside = said["drawn"]["as"], said["drawn"]["faces"], said["from"].get("facing"), None
        except (AttributeError, KeyError, TypeError, ValueError):   # (one that something else has changed: the others are mended all the same)
            continue
        for n, system in enumerate(ob.particle_systems):
            pictures = system.settings.instance_collection
            own = n == 0 and by == "own" and (how == "picture" or how == "mesh" and ob.get(GIVEN["mesh"]) is not None) and not facing
            for picture in pictures.objects if pictures is not None and pictures.library is None else ():
                if WHEN not in picture or HOLDS in picture or picture.library is not None:
                    continue
                if picture.parent is not None:
                    _hold(picture, picture.parent)
                elif picture.hide_render != picture.hide_viewport:   # (one for you, and one for the camera)
                    _hold(picture, faces(how == "upright", picture.hide_viewport))
                elif own:
                    beside = beside or _beside(ob.name, ob)
                    _hold(picture, beside)


def _beside(name: str, holder):
    """What holds the pictures of a system whose particles are turned as it is."""
    ob = bpy.data.objects.new(name[:50] + " " + say("(turned as it is)"), None)
    goes = ob.constraints.new("COPY_ROTATION")
    goes.target = holder
    return ob


def see(scene, turned=None) -> bool:
    """Say which way whoever is looking faces: turned (their view's own turn), or the scene's camera's. Returns whether that's another way than before."""
    camera, changed = scene.camera if scene is not None else None, False
    for holder in _holding(", in renders"):
        for goes in holder.constraints:
            if goes.type == "COPY_ROTATION" and goes.target != camera:
                goes.target, changed = camera, True
    turned = turned or (camera.matrix_world.to_quaternion() if camera is not None else Matrix.Rotation(math.pi / 2, 4, "X").to_quaternion())
    for holder in _holding(""):
        if holder.rotation_euler.to_quaternion().rotation_difference(turned).angle > 1e-4:
            holder.rotation_euler, changed = turned.to_euler(), True
    for tree in those_facing():
        sees = tree.nodes.get("Camera")
        if sees is not None and not sees.inputs["Object"].is_linked and sees.inputs["Object"].default_value != camera:
            sees.inputs["Object"].default_value = camera
        for name, axis in (("Right", (1.0, 0.0, 0.0)), ("Up", (0.0, 1.0, 0.0))):
            node, way = tree.nodes.get(name), turned.to_matrix() @ Vector(axis)
            if node is not None and (Vector(node.vector) - way).length > 1e-4:
                node.vector, changed = way, True
    return changed


def _holding(which: str) -> list:
    """What holds pictures so (faces()): this file's, and those that came with what was added from another."""
    out, name = [], FACES + which
    for n in range(100):
        ob = bpy.data.objects.get(name if n == 0 else f"{name}.{n:03}")
        if ob is None and n:
            break
        if ob is not None:
            out.append(ob)
    return out


def those_facing() -> list:
    """The nodes that said which way that is, for particles from before Hoard for Blender 0.12."""
    return [tree for tree in bpy.data.node_groups if tree.name.startswith(FACES)]


class _Watch:
    """What follow() knew the last time: each 3D view's turn, which of them was turned last, and how long the particles took."""
    seen: dict = {}
    last = 0
    slow = False


def follow() -> float:
    """Particles face you as you turn the view: called again and again while Blender is open. Returns how soon it wants to be."""
    if not (_holding("") or any(tree.users for tree in those_facing())) or bpy.app.is_job_running("RENDER"):
        return 1.0
    views = {}
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == "VIEW_3D" and area.spaces.active.region_3d is not None:
                views[area.as_pointer()] = (area.spaces.active.region_3d.view_matrix.to_3x3().transposed(), window)
    if not views:
        return 1.0
    moved = [at for at, (turned, _) in views.items() if at not in _Watch.seen or any((a - b).length > 1e-4 for a, b in zip(turned, _Watch.seen[at]))]
    _Watch.seen = {at: turned for at, (turned, _) in views.items()}
    if moved or _Watch.last not in views:
        _Watch.last = moved[-1] if moved else next(iter(views))
    if moved and _Watch.slow:   # (a scene full of them: once the view is still)
        return 0.15
    turned, window = views[_Watch.last]
    if see(window.scene, turned.to_quaternion()):
        began = time.perf_counter()
        window.view_layer.update()
        _Watch.slow = time.perf_counter() - began > 0.05
    return 0.03 if moved else 0.1


@bpy.app.handlers.persistent
def _framed(scene, *_) -> None:
    """Another frame: its camera may be another too."""
    if scene.name.startswith(OWN):
        return
    for holder in _holding(", in renders"):
        for goes in holder.constraints:
            if goes.type == "COPY_ROTATION" and goes.target != scene.camera:
                goes.target = scene.camera


def start() -> None:
    """The add-on is switched on."""
    for when in (bpy.app.handlers.frame_change_pre, bpy.app.handlers.render_init):
        when.append(_framed)
    bpy.app.handlers.load_post.append(mend)
    if not bpy.app.background:
        bpy.app.timers.register(mend, first_interval=0.5)
        bpy.app.timers.register(follow, first_interval=1.0, persistent=True)
        bpy.app.timers.register(keep, first_interval=1.0, persistent=True)


def stop() -> None:
    """And off."""
    for when in (bpy.app.handlers.frame_change_pre, bpy.app.handlers.render_init):
        if _framed in when:
            when.remove(_framed)
    if mend in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(mend)
    for one in (follow, keep, mend):
        if bpy.app.timers.is_registered(one):
            bpy.app.timers.unregister(one)


# ----------------------------------------------------------------------------- their pictures

def over(said: dict) -> tuple:
    """(what a system's own material does over a particle's life, and what its trails' does), as materials.py takes them. None: it has none of those."""
    aged = {"tints": said["tints"], "sheet": {**said["sheet"], "fps": said["sheet"]["fps"] * max(said["speed"], 1e-3)} if said["sheet"] else None, "along": None, "over": [], "narrow": None,
            "flat": said["drawn"]["as"] != "mesh"}
    t = said["trail"]
    behind = {"tints": said["tints"] if t["tinted"] else None, "sheet": None, "along": None if t["joined"] else t["colour"], "over": [t["colour"], t["over"]] if t["joined"] else [t["over"]],
              "narrow": narrows(said)[0], "flat": True} if t else None   # (a ribbon goes from the youngest to the oldest)
    return aged if said["drawn"]["as"] != "nothing" else None, behind


def narrows(said: dict) -> tuple:
    """(how wide a system's trails are over a particle's life, of the widest: [(when, 0 to 1)], or None when that's all the same; the widest)."""
    t = said["trail"]
    runs = [*([said["grows"][0]] if t["sized"] and said["grows"] else []), *([t["wide"]] if t["joined"] else [])]
    times = sorted({when for run in runs for end in run if isinstance(end, list) for when, _ in end} | {0.0, 1.0})
    times = times if len(times) <= 32 else np.linspace(0, 1, 32).tolist()
    much = [math.prod(abs(sum(particles.at(end, when) for end in run) / len(run)) for run in runs) for when in times]
    most = max(*much, 1e-9)
    return [(when, m / most) for when, m in zip(times, much)] if most - min(much) > 1e-3 * most else None, most


def beyond(said: dict) -> list:
    """What a system does that Blender's own particles don't, in words."""
    moves, t = said["moves"], said["trail"]
    return [*map(say, said["left"]), *([say("ribbons that join them")] if t and t["joined"] else []), *([say("going round in circles")] if moves and not all(map(particles.nothing, moves["round"])) else [])]


def _middle(ends: list) -> float:
    """What an amount is all in all."""
    return sum(float(np.trapezoid([v for _, v in e], [t for t, _ in e]) if hasattr(np, "trapezoid") else np.trapz([v for _, v in e], [t for t, _ in e]))
               if isinstance(e, list) else e for e in ends) / len(ends)


def _axes(facing: str) -> tuple:
    """For each of a picture's own x, y and z: (which axis of what holds it that is, whether it goes the other way, and so does a turn about it)."""
    to = np.array(FACING[facing], float)
    return tuple((int(np.argmax(np.abs(to[:, k]))), float(to[:, k].sum()), float(to[:, k].sum() * np.linalg.det(to))) for k in range(3))


def _quad(share: dict, facing: str, off) -> object:
    """The mesh of a picture: a square, as long as one each way."""
    key = ("quad", facing, tuple(off))
    if key not in share:
        share[key] = _mesh([((x - 0.5 + off[0], y - 0.5 + off[1], off[2]), (x, y)) for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))], [(0, 1, 2, 3)], np.array(FACING[facing], float))
    return share[key]


def _mesh(corners: list, sides: list, to=None) -> object:
    """A mesh from [(where, where in the picture)], with room for a material. to: how its x, y and z go."""
    mesh = bpy.data.meshes.new(say("Particles"))
    at = np.array([c for c, _ in corners], float)
    mesh.from_pydata((at @ to.T if to is not None else at).tolist(), [], sides)
    mesh.uv_layers.new(name=UV).data.foreach_set("uv", [n for side in sides for k in side for n in corners[k][1]])
    mesh.materials.append(None)
    return mesh


def _streak(long: float, wide=None, part: tuple = (0.0, 1.0), solid: bool = False, ahead: float = 0.0) -> object:
    """What goes the way its particle does, and is seen from everywhere: two pictures, one across the other, behind where it is; or a tube, for one
    you can't see through. wide: how wide that is, as an amount from there back; as wide as one, without. part: only from there to there of it.
    ahead: how much of that is ahead of where it is."""
    corners, sides, bits = [], [], max(math.ceil(BITS * (part[1] - part[0])), 2) if any(isinstance(end, list) for end in wide or ()) else 1
    round_ = [(math.cos(n * math.tau / 8), math.sin(n * math.tau / 8), abs(1 - n / 4)) for n in range(9)]
    for strip in [round_] if solid else [((-1.0, 0.0, 0.0), (1.0, 0.0, 1.0)), ((0.0, -1.0, 0.0), (0.0, 1.0, 1.0))]:
        for n in range(bits + 1):
            back = part[0] + (part[1] - part[0]) * n / bits
            half = (sum(particles.at(end, back) for end in wide) / len(wide) if wide is not None else 1.0) / 2
            corners += [(((ahead - n / bits) * long, half * y, half * z), (1 - back, up)) for y, z, up in strip]
            for k in range(len(corners) - len(strip), len(corners) - 1) if n else ():
                sides.append((k - len(strip), k, k + 1, k + 1 - len(strip)))
    return _mesh(corners, sides)


def _solid(share: dict, ob, facing: str, off) -> object:
    """One of Unity's meshes, for particles that are it."""
    key = ("solid", ob.name, facing, tuple(off))
    if key not in share:
        mesh = share[key] = ob.data.copy()
        to = np.array(FACING[facing], float)
        turned = to @ UNITYS.T
        mesh.transform(Matrix.Translation(Vector(to @ off)) @ Matrix(turned.tolist()).to_4x4())
        if mesh.uv_layers.active:
            mesh.uv_layers.active.name = UV
        mesh.materials.clear()
        mesh.materials.append(None)
    return share[key]


class Pictures:
    """The pictures a system's particles take in turn, in a collection that's in no scene: particle n has picture n % many. each: numbers, one for
    each of them. when: when those that have it come, 0 to 1 through all that the system gives off. life: how long they last, of the longest."""

    def __init__(self, name: str, said: dict, each: Each, born, when, life, share: dict):
        self.name, self.said, self.each, self.share = name, said, each, share
        when_in_round = (born - said["wait"]) / said["long"] % 1.0
        colour = each.colour(said["colour"], when_in_round, "colour")
        self.says = [{WHEN: (float(w), float(l), float(a), float(b)), TINT: tuple(map(float, c))}
                     for w, l, a, b, c in zip(when, life, each.random("tints"), each.random("sheet"), colour)]
        other = np.where(each.random("other way") < said["other way"], -1.0, 1.0)
        self.turn = np.stack([each.amount(end, when_in_round, f"turn {k}") * other for k, end in enumerate(said["turn"])], 1)
        self.spin = np.stack([each.amount([_middle([end]) for end in one], 0.0, f"spins {k}") * other for k, one in enumerate(said["spins"] or [[0.0]] * 3)], 1)
        self.flips = np.stack([np.where(each.random(f"flipped {k}") < f, -1.0, 1.0) for k, f in enumerate(said["drawn"]["flipped"])], 1)
        if said["sheet"]:
            s = said["sheet"]
            row = np.floor(each.random("row", 0.0, s["down"] - 1e-4)) if s["row"] is not None and s["row"] < 0 else np.full(each.many, s["row"] or 0.0)
            for one, first, r in zip(self.says, each.amount(s["first"], 0.0, "sheet first"), row):
                one[SHEET] = (float(first), float(r), 0.0)

    def put(self, mesh, look, facing: str, holder=None, wide=(1.0, 1.0, 1.0), turns: tuple | None = None, grows=None, longer=None, says: list | None = None):
        """All of them as objects. holder: what they're held by (None: by nothing, or by what faces you). turns: (the frame each begins at, how many frames
        until it begins again, frames in a second, how many the longest lasts): turned as they begin, and as they go, when that's given. grows: how
        they grow each way, when that isn't the same. longer: of what goes the way its particle does, how long each is over its life: [(when, much)] each.
        says: what each says of its particles, when that isn't what they all do."""
        pictures = bpy.data.collections.new(say("Particles") + ": " + self.name[:40])
        both = facing in ("you", "upright")
        for camera in (False, True) if both else (None,):
            held = faces(facing == "upright", camera) if both else holder
            for n in range(self.each.many):
                ob = bpy.data.objects.new(f"{self.name[:40]} {n + 1:02}", mesh)
                _hold(ob, held)
                ob.material_slots[0].link = "OBJECT"
                ob.material_slots[0].material = look
                ob.visible_shadow = False
                ob.hide_render, ob.hide_viewport = camera is False, camera is True
                for key, value in (says or self.says)[n].items():
                    ob[key] = value
                if longer is not None:
                    ob.scale = wide
                    self._over_life(ob, 0, n, turns, longer[n])
                elif turns is not None:
                    self._turned(ob, n, facing, wide, turns, grows)
                pictures.objects.link(ob)
        return pictures

    def _turned(self, ob, n: int, facing: str, wide, turns: tuple, grows) -> None:
        """How big one is each way, and how it's turned: as it begins, and more as it goes."""
        axes, scale = _axes(facing), [1.0, 1.0, 1.0]
        for (to, _, _), much, flip in zip(axes, wide, self.flips[n]):
            scale[to] = much * flip
        ob.scale = scale
        ob.rotation_mode = "".join("XYZ"[axes[k][0]] for k in (2, 0, 1))   # (the order Unity turns things in)
        second = turns[2]
        for (to, _, _), run in zip(axes, grows or ()):
            times = sorted({when for end in run if isinstance(end, list) for when, _ in end} | {0.0, 1.0})
            self._over_life(ob, to, n, turns, [(when, scale[to] * sum(particles.at(end, when) for end in run) / len(run)) for when in times])
        flat = self.said["drawn"]["as"] != "mesh"
        for k, (to, _, sign) in enumerate(axes):
            sign = -sign if flat and k == 2 else sign   # (a picture is turned clockwise, as whoever is looking sees it)
            first, more = float(self.turn[n][k]) * sign, float(self.spin[n][k]) * sign / second * max(self.said["speed"], 1e-3)
            ob.rotation_euler[to] = first
            if abs(more) > 1e-7:
                goes = ob.driver_add("rotation_euler", to).driver
                goes.type = "SCRIPTED"
                goes.expression = f"{first:.5f}+{more:.7f}*{_since(turns, n)}".replace("--", "+").replace("+-", "-")

    def _over_life(self, ob, to: int, n: int, turns: tuple, run: list) -> None:
        """How big one is one way over its life: [(when, how big)]. (A driver's curve says it, at each age.)"""
        goes = ob.driver_add("scale", to)
        for m in list(goes.modifiers):
            goes.modifiers.remove(m)
        goes.keyframe_points.clear()
        goes.driver.type, goes.driver.expression = "SCRIPTED", f"{_since(turns, n)}/{max(turns[3] * self.says[n][WHEN][1], 1e-3):.4f}".replace("--", "+")
        for when, much in run:
            goes.keyframe_points.insert(when, much).interpolation = "LINEAR"


def _since(turns: tuple, n: int) -> str:
    """How many frames ago the particles that have a picture came, as a driver says it (Pictures.put()'s turns)."""
    begins, again, *_ = turns
    return f"(frame-{begins[n]:.4f})" if math.isinf(again) else f"fmod(frame-{begins[n]:.4f},{again:.4f})"


# ----------------------------------------------------------------------------- systems as objects

def make(name: str, said: dict, look=None, behind=None, mesh=None, source=None):
    """A system as an object, that fill() gives its particles once it's where it goes. look, behind: its material, and its trails'. mesh: (an object
    with the mesh its particles are, or None). source: the object they come from, when that's a mesh."""
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    ob.show_instancer_for_render = ob.show_instancer_for_viewport = ob.visible_shadow = False
    ob[MARK], ob[SAID] = "loops" if said["loops"] else "once", json.dumps(said, separators=(",", ":"))
    for key, given in (("look", look), ("behind", behind), ("mesh", mesh), ("source", source)):
        if given is not None:
            ob[GIVEN[key]] = given
    return ob


def fill(context, objects) -> None:
    """Give systems their particles, for where each is, and for as long as the scene is: as they came in, or to have them again."""
    those = [ob for ob in objects if MARK in ob and SAID in ob]
    if not those:
        return
    hidden = [ob for ob in {*those, *(ob.get(GIVEN["source"]) for ob in those)} if ob is not None and ob.name in context.view_layer.objects and ob.hide_get()]
    for ob in hidden:   # (Blender doesn't say where something hidden is)
        ob.hide_set(False)
    context.view_layer.update()
    places, share = {ob: ob.matrix_world.copy() for ob in those}, {}
    for ob in those:
        _fill(context.scene, ob, places[ob], share)
    see(context.scene)
    for ob in hidden:
        ob.hide_set(True)
    woken(context, those)


def woken(context, objects) -> None:
    """Have some, those that show, be where they should at every frame of the scene. (What takes longer than a moment is done bit by bit: keep().)"""
    those = _to_work_out(context.view_layer, objects)
    if those:
        _Kept.going = None
        _work_out(context, those, math.inf if bpy.app.background else 1.0)
    context.view_layer.update()


# ----------------------------------------------------------------------------- where they are at every frame

class _Kept:
    """What keep() knows: {a system: what it was like once it was worked out}, the same when it last looked, and what's being worked out:
    (the systems, what they were like, the frame that's next)."""
    done: dict = {}
    last: dict = {}
    going = None


def _to_work_out(layer, objects) -> list:
    """Those that show, and that this file can change; with those that have the same settings, as Blender forgets what it knew of them all at once."""
    can = lambda ob: ob.name in layer.objects and ob.library is None and ob.particle_systems and not ob.hide_viewport and not ob.hide_get(view_layer=layer) and \
        all(held.settings.library is None and not held.point_cache.is_baked for held in ob.particle_systems)   # noqa: E731
    those = [ob for ob in objects if can(ob)]
    theirs = {held.settings for ob in those for held in ob.particle_systems}
    return those + [ob for ob in layer.objects if MARK in ob and ob not in those and any(held.settings in theirs for held in ob.particle_systems) and can(ob)] if theirs else []


def _like(ob) -> tuple:
    """What a system is like: where it is, and what Blender says of how much it knows of its particles: at how many frames, and whether that still holds."""
    return tuple(round(v, 4) for row in ob.matrix_world for v in row), tuple(held.point_cache.info for held in ob.particle_systems)


def _frames(scene, those: list) -> tuple:
    """The first frame that some systems are worked out for, and the last."""
    every = [held.settings for ob in those for held in ob.particle_systems]
    first = max(min(int(p.frame_start) for p in every), 1)
    last = min(max(int(p.frame_end + p.lifetime + 1) for p in every), max(scene.frame_end, scene.frame_current))
    there = sum(p.count * min(p.lifetime / max(p.frame_end - p.frame_start, 1.0), 1.0) for p in every)   # (of each, at once)
    return first, min(last, first + int(min(LONG, WORK / max(sum(p.count for p in every), 1), HELD / 60 / max(there, 1.0))))


def _work_out(context, those: list, time_: float) -> None:
    """Have Blender go through the scene's frames one at a time for some systems, so that their particles are right at each, whichever you go to: it has
    those of a frame it hasn't been near fly on from where they were, as if nothing pulled at them or held them back. It's done in a scene with nothing
    else in it, so it's quick. time_: the most seconds to go on for: keep() does the rest."""
    scene, began = context.scene, time.perf_counter()
    first, last = _frames(scene, those)
    if _Kept.going is None and scene.frame_current <= first:   # (Blender goes by what it made of the first by itself, when that's the frame you're on)
        with animated.staying(context):
            scene.frame_set(first + 1)
            _go_through(context, those, first, last, began + time_)
    else:
        _go_through(context, those, first, last, began + time_)
    if _Kept.going is None:
        with animated.staying(context):
            scene.frame_set(scene.frame_current, subframe=scene.frame_subframe)
    context.view_layer.update()
    for ob in those:
        _Kept.done[ob.name] = _like(ob)
    if _Kept.going is not None:
        _Kept.going = (those, {ob.name: _Kept.done[ob.name] for ob in those}, _Kept.going[2])


def _go_through(context, those: list, first: int, last: int, until: float) -> None:
    """Go through the frames from the first to the last, or from where that was left off, in a scene with only those systems in it, until a time."""
    scene, going, own = context.scene, _Kept.going, bpy.data.scenes.new(OWN)
    try:
        own.render.fps, own.render.fps_base, own.frame_start, own.frame_end = scene.render.fps, scene.render.fps_base, scene.frame_start, scene.frame_end
        own.gravity, own.use_gravity = scene.gravity, scene.use_gravity
        for ob in those:
            own.collection.objects.link(ob)
        frame = going[2] if going else first
        own.frame_set(frame - 1)
        if not going:
            for p in {held.settings for ob in those for held in ob.particle_systems}:
                p.subframes = p.subframes   # (so that Blender forgets what it knew)
            for ob in those:
                ob.update_tag()             # (and, as this one begins, what it now makes of the frame you're on)
            context.view_layer.update()     # (it forgets it now, not once this is done)
        while frame <= last and time.perf_counter() < until:
            own.frame_set(frame)
            frame += 1
    finally:
        bpy.data.scenes.remove(own)
    _Kept.going = (those, None, frame) if frame <= last else None


def keep() -> float:
    """When what some particles are on has been moved or posed, or a setting of theirs changed, have them be right at every frame again, once it's been
    left alone for a moment. Called again and again while Blender is open. Returns how soon it wants to be."""
    window = next(iter(bpy.context.window_manager.windows), None)
    if window is None or not bpy.data.particles or bpy.app.is_job_running("RENDER") or any(w.screen.is_animation_playing for w in bpy.context.window_manager.windows):
        return 0.5
    scene, layer = window.scene, window.view_layer
    those = _to_work_out(layer, [ob for ob in layer.objects if MARK in ob])
    if not those or scene.frame_current > _frames(scene, those)[1]:
        return 0.5
    like = {ob.name: _like(ob) for ob in those}
    was, _Kept.last = _Kept.last, {"": scene.frame_current, **like}
    try:
        if _Kept.going is not None:
            if any(like.get(name) != one for name, one in _Kept.going[1].items()):   # (something has changed meanwhile: all over again, once it's still)
                _Kept.going = None
                return 0.25
        elif was != _Kept.last or not any(_Kept.done.get(name) != one for name, one in like.items()):
            if was.get("") != scene.frame_current:   # (at another frame, what moves is elsewhere)
                _Kept.done.update({name: one for name, one in like.items() if name in _Kept.done and one[1] == _Kept.done[name][1]})
            return 0.25
        with bpy.context.temp_override(window=window, scene=scene, view_layer=layer):
            _work_out(bpy.context, _Kept.going[0] if _Kept.going else _to_work_out(layer, [ob for ob in those if _Kept.done.get(ob.name) != like[ob.name]]), 0.1)
        return 0.02 if _Kept.going else 0.25
    except (ReferenceError, RuntimeError):   # (one of them is gone)
        _Kept.going = None
        return 0.5


def _emptied(ob) -> None:
    """Without the particles it had."""
    kept = [system.settings for system in ob.particle_systems]
    for m in [m for m in ob.modifiers if m.type == "PARTICLE_SYSTEM"]:
        ob.modifiers.remove(m)
    for settings in kept:
        if settings.users == 0 or settings.users == 1 and settings.use_fake_user:
            pictures, ramps = settings.instance_collection, [slot.texture for slot in settings.texture_slots if slot is not None and slot.texture is not None]
            bpy.data.particles.remove(settings)
            shapes = {o.data for o in pictures.objects if o.data is not None} if pictures is not None and pictures.users == 0 else set()
            if shapes:
                bpy.data.batch_remove([*pictures.objects, pictures])
            bpy.data.batch_remove([held for held in {*shapes, *ramps} if held.users == 0])


def _fill(scene, ob, place: Matrix, share: dict) -> None:
    """One of them. share: what's the same for those that are alike."""
    said, second = json.loads(ob[SAID]), fps(scene)
    given = {key: ob.get(held) for key, held in GIVEN.items()}
    _emptied(ob)
    ob[FITS] = (scene.frame_start, scene.frame_end, second)
    own = said["drawn"]["faces"] == "own" and said["drawn"]["as"] in ("picture", "mesh")
    moved = said["from"].get("of") and given["source"] is not None
    key = ("system", ob[SAID], *((v.name if v is not None else "") for v in given.values()), *(round(v, 5) for row in place.to_3x3() for v in row), ob.name if own or moved else "")
    if key not in share:
        share[key] = System(scene, ob.name, said, given, np.array(place), share, ob if own else None)
    system = share[key]
    was, ob.data = ob.data, system.mesh
    if was is not system.mesh and was.users == 0:
        bpy.data.meshes.remove(was)
    for settings in system.settings:
        ob.modifiers.new(say("Particles"), "PARTICLE_SYSTEM")
        held = ob.particle_systems[-1]
        blank, held.settings = held.settings, settings
        if blank.users == 0:
            bpy.data.particles.remove(blank)
        held.name = settings.name


class System:
    """What one of Unity's systems comes to in a scene: mesh, the emitter; and settings, those of its particles and, when they have them, of their
    trails."""

    def __init__(self, scene, name: str, said: dict, given: dict, place, share: dict, holder=None):
        self.scene, self.name, self.said, self.given, self.share, self.holder = scene, name, said, given, share, holder
        self.second, self.fast, self.settings = fps(scene), max(said["speed"], 1e-3), []
        self.turned = place[:3, :3]
        self.wide = np.linalg.norm(self.turned, axis=0)
        self.mesh = bpy.data.meshes.new(name)
        when, again = comes(said)
        if not len(when) or min(self.wide) < 1e-9 or particles.most_of(said["life"]) <= 0:
            return
        self.come(when + said["wait"], again)
        self.go(place)
        self.look()

    def come(self, when, again: float) -> None:
        """Which particles there are, when each comes, and which picture it has: those that come one after another, in as few pictures as say when they
        did nearly enough."""
        said, scene = self.said, self.scene
        # (Blender has what began before the scene as it should be only from its frame 1: in a scene that starts later, they begin with it)
        self.first = scene.frame_start - (start_of(said) * self.second if said["loops"] and scene.frame_start < 2 else 0.0)
        seconds = (scene.frame_end + 1 - self.first) / self.second * self.fast   # (in the system's own time)
        rounds = min(max(math.ceil((seconds - when[0]) / again), 1), IN_ALL) if said["loops"] else 1
        if rounds * len(when) > IN_ALL:
            when = when[np.linspace(0, len(when) - 1, IN_ALL // rounds).astype(int)]
        grows = said["grows"][:3 if said["drawn"]["as"] == "mesh" else 2]
        self.uneven = said["grows"] if len(said["grows"]) == 3 and any(g != grows[0] for g in grows) and said["drawn"]["as"] != "stretched" else None
        aged = self.uneven or said["tints"] or said["sheet"] or any(not particles.nothing(s) for s in said["spins"]) or said["trail"]
        varied = len(said["colour"]["ends"]) > 1 or isinstance(said["colour"]["ends"][0][0], (list, tuple)) or any(said["drawn"]["flipped"]) or \
            any(len(t) > 1 or isinstance(t[0], list) for t in said["turn"])
        many = min(len(when), SHOWN) if aged or varied else 1
        which = np.arange(len(when)) * many // len(when) if aged else np.arange(len(when)) % many
        row = np.arange(len(when)) - np.searchsorted(which, which) if aged else np.arange(len(when)) // many
        rows = int(row.max()) + 1
        self.many = rounds * rows * many
        if self.many > EXACT:   # (of so many, Blender's sums give some the next one's face, unless they're a power of two)
            self.many = 1 << (self.many - 1).bit_length()
        apart = np.diff(when)
        self.apart = float(np.median(apart[apart > 1e-6])) if (apart > 1e-6).any() else 0.0
        slot, born = row * many + which, np.full(self.many, np.nan)
        for n in range(rounds):
            born[n * rows * many + slot] = when + (n * again if n else 0.0)
        self.picture = np.arange(self.many) % many
        self.there = born <= max(seconds, float(when[-1]) if not said["loops"] else 0.0)   # (the rest never come)
        self.born = np.where(self.there, born, 0.0)
        begins = np.array([when[which == k][0] if (which == k).any() else 0.0 for k in range(many)])   # (when the first of those that have each picture comes)
        self.last = self.first + max(float(self.born.max()) / self.fast * self.second, 1e-3)
        self.shown, self.each = Each(many, 11), Each(self.many, 5)
        self.begins, self.again, self.aged = begins, again, bool(aged)
        life_when = (begins - said["wait"]) / said["long"] % 1.0
        lasts = self.shown.amount(said["life"], life_when, "life") if aged else None
        self.life = lasts[self.picture] if aged else self.each.amount(said["life"], (self.born - said["wait"]) / said["long"] % 1.0, "life")
        self.life = np.clip(self.life, 0.0, None)
        self.longest = max(float(self.life.max()), 1e-6)
        whole = (self.last - self.first) / self.second * self.fast
        self.round = again / whole if math.isfinite(again) else 1e6
        self.pictures = Pictures(self.name, said, self.shown, begins, begins / whole, (lasts if aged else np.full(many, self.longest)) / self.longest, self.share)

    def go(self, place) -> None:
        """Where each begins and how it goes, as Blender's particles do; and the emitter's mesh, that says so."""
        said, each, whole = self.said, self.each, np.array(place)
        local = whole[:3, :3] @ UNITYS                       # the system's own space, as Unity has it, to the scene
        back = np.linalg.inv(local)
        own = np.eye(4)
        own[:3, :3], own[:3, 3] = back, -back @ whole[:3, 3]
        when = (self.born - said["wait"]) / said["long"] % 1.0
        spot, forward = begins(said, each, self.born, self.given["source"], own)
        speed = forward * each.amount(said["fast"], when, "fast")[:, None]
        self.sizes = [each.amount(s, when, f"size {k}") for k, s in enumerate(said["size"])]
        life = np.maximum(self.life, 1e-3)
        way = ways(said, each, spot, speed, np.abs(self.sizes[0]), life, back @ UNITYS) @ local.T
        there = np.where(self.there & (self.life > 0))[0]
        (self.speed, out), pull, drag = np.zeros((2, self.many, 3)), 0.0, 0.0
        if len(there):
            out[there], self.speed[there], pull, drag = fitted(way[:, there], life[there] / self.fast, self.second)
        down = self.scene.gravity.z if self.scene.use_gravity else 0.0
        self.pull = pull / down if down else 0.0
        self.drag = min((1 - math.exp(-drag / self.second)) * self.second / 25, 1.0)
        fast = np.linalg.norm(self.speed, axis=1)
        self.fastest, self.still = float(fast.max()), False
        goes = (way[-1] - way[0])                            # (one that only falls faces the way it will)
        aim = unit(np.where((fast > 1e-3 * max(self.fastest, 1e-3))[:, None], self.speed, np.where((np.linalg.norm(goes, axis=1) > 1e-6)[:, None], goes, forward @ local.T)))
        if self.fastest < STILL:   # (one that's turned the way it goes has to go somewhere, or Blender can't say which way that is)
            turned = said["trail"] or said["drawn"]["as"] == "stretched" or said["drawn"]["faces"] == "way" or said["from"].get("facing")
            self.fastest = STILL if turned else 0.0
            fast = np.full(self.many, self.fastest)
            self.still = not self.pull
            self.drag = 1.0 if self.still else self.drag
        come = np.zeros((STEPS + 1, len(there)))             # (how far each has come by each step of its life)
        come[1:] = np.linalg.norm(np.diff(way[:, there], axis=0), axis=-1).cumsum(0)
        self.mean = float(come[-1].mean() / life[there].mean()) * self.fast if len(there) else 0.0
        held = np.stack([np.bincount(self.picture[there], step, len(self.begins)) for step in come]) if len(there) else np.zeros((STEPS + 1, len(self.begins)))
        those = np.bincount(self.picture[there], minlength=len(self.begins))
        self.come = np.where(those > 0, held / np.maximum(those, 1), come.mean(1, keepdims=True) if len(there) else 0.0)   # (and those that have each picture, all in all)
        self.pieces = self.bent(way[:, there], come) if said["trail"] and len(there) else 1
        size = np.abs(self.sizes[self.main_axis()])
        self.largest = max(float(size.max()), 1e-9)
        self.table(spot @ UNITYS.T + out @ np.linalg.inv(whole[:3, :3]).T, unit(aim @ whole[:3, :3]), fast / max(self.fastest, STILL), size / self.largest)

    def bent(self, way, come) -> int:
        """How many pieces a trail needs, to go where its particle has been: one, when that's straight on."""
        t = self.said["trail"]
        steps = min(max(round(min(_middle(t["life"]), 1.0) * STEPS), 1), STEPS) if not t["joined"] else 0
        if not steps:
            return 1
        straight = way[steps:] - unit(way[steps:] - way[steps - 1:-1]) * (come[steps:] - come[:-steps])[..., None]
        off = float(np.linalg.norm(straight - way[:-steps], axis=-1).mean()) / max(float((come[steps:] - come[:-steps]).mean()), 1e-9)
        return 1 if off < 0.03 else min(max(math.ceil(math.sqrt(off / 0.04)), 2), PIECES, max(4 * MANY // self.many, 1))

    def longer(self, back: float, ahead: float) -> list:
        """How long what goes with each picture's particles is, over their life: as far as they've come in that much of it before, and come in that
        much after. [[(when, how far)]]"""
        at = np.linspace(0, 1, STEPS + 1)
        when = np.unique(np.concatenate((at, [min(max(back, 1e-4), 1.0)])))
        return [list(zip(when.tolist(), (np.interp(np.minimum(when + ahead, 1), at, run) - np.interp(np.maximum(when - back, 0), at, run)).tolist())) for run in self.come.T]

    def main_axis(self) -> int:
        """Which of its sizes is the most, when it has three."""
        return int(np.argmax([float(np.abs(s).mean()) for s in self.sizes[:3 if self.said["drawn"]["as"] == "mesh" else 2]]))

    def table(self, spot, facing, fast, size) -> None:
        """The emitter: a small face for each particle, where it begins and turned the way it goes; and what its two UV maps say."""
        side = unit(np.cross(facing, np.where(np.abs(facing[:, :1]) < 0.9, (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))))
        up, speck = np.cross(facing, side), SPECK / max(float(self.wide.max()), 1e-9)
        corners = np.stack([spot + (side * math.cos(a) + up * math.sin(a)) * speck for a in (0.0, math.tau / 3, 2 * math.tau / 3)], 1).reshape(-1, 3)
        self.mesh.from_pydata(corners.tolist(), [], np.arange(len(corners)).reshape(-1, 3).tolist())
        whole = (self.last - self.first) / self.second * self.fast
        self.tables = {"When": (np.where(self.there, self.born / whole, 1.0), np.where(self.there, self.life / self.longest, 0.0)), "How": (fast, np.where(self.there, size, 0.0))}
        if self.said["trail"]:   # (one ribbon joins them all; or only some leave a trail, and the others' is of no size)
            leaves = self.there & (self.said["trail"]["joined"] | (self.each.random("trails") < self.said["trail"]["of"]))
            self.tables["Trails"] = np.zeros(self.many), leaves.astype(float)
        for name, (across, up) in self.tables.items():
            self.mesh.uv_layers.new(name=name).data.foreach_set("uv", np.repeat(np.stack((across, up), 1), 3, axis=0).ravel().astype(np.float32))

    # ------------------------------------------------------------------ Blender's settings

    def particles(self, name: str):
        """Blender's settings for them, but for what they look like."""
        p = bpy.data.particles.new(name)
        p.count, p.frame_start, p.frame_end = self.many, self.first, self.last
        p.lifetime = max(self.longest / self.fast * self.second, 1.0)
        p.emit_from, p.distribution, p.use_emit_random, p.use_even_distribution = "FACE", "RAND", False, False   # (each from its own face)
        quick = max(self.fastest / 1000, 1.0)   # (Blender has none that are faster: time goes faster for them instead)
        p.physics_type, p.time_tweak = "NEWTON", 25 / self.second * quick   # (so that speeds are in metres a second, whatever the scene's is)
        p.normal_factor, p.effector_weights.gravity, p.damping = self.fastest / quick, self.pull / quick ** 2, self.drag / quick
        if self.said["stirred"] and not (self.said["trail"] and not self.said["trail"]["joined"]):   # (what's behind one couldn't wander as it does)
            strong = max(particles.most_of(b) for b in self.said["stirred"]["by"]) * float(self.wide.max()) * self.fast
            p.brownian_factor = min(WANDERS * 3 * strong * math.sqrt(self.second / max(self.longest / self.fast, 0.1)), 200.0)
        p.display_method, p[ROUND] = "RENDER", self.round
        for what, uv, way in (("time", "When", 0), ("life", "When", 1), ("velocity", "How", 0), ("size", "How", 1)):
            if np.ptp(self.tables[uv][way]) > 1e-6 or what == "time":
                self.slot(p, _gradient(way), what, "UV").uv_layer = uv
        return p

    @staticmethod
    def slot(p, texture, what: str, where: str):
        """One of an emitter's textures: what it says of its particles."""
        slot = p.texture_slots.add()
        slot.texture, slot.texture_coords, slot.use_map_time, slot.blend_type = texture, where, False, "MULTIPLY"
        setattr(slot, "use_map_" + what, True)
        setattr(slot, what + "_factor", 1.0)
        return slot

    def grown(self, p, wide: float) -> float:
        """How big they are, as they begin and over their life. Returns how much smaller than Blender lets a particle be they are."""
        grows, most = self.said["grows"] if not self.uneven else [], 1.0
        if grows:
            held = grows[min(self.main_axis(), len(grows) - 1)]
            times = sorted({t for end in held if isinstance(end, list) for t, _ in end} | {0.0, 1.0})
            times = times if len(times) <= 32 else np.linspace(0, 1, 32).tolist()
            much = [abs(sum(particles.at(end, t) for end in held) / len(held)) for t in times]
            most = max(*much, 1e-9)
            if max(much) - min(much) > 1e-4 * most:
                ramp = bpy.data.textures.new(say("Size over life"), "BLEND")
                ramp.use_color_ramp = True
                _stops(ramp.color_ramp, [(t, m / most, m / most, m / most, 1.0) for t, m in zip(times, much)])
                self.slot(p, ramp, "size", "STRAND")
        size = self.largest * most * wide
        p.particle_size = max(size, 1e-3)
        return min(size / 1e-3, 1.0)

    def look(self) -> None:
        """What they look like: their pictures, or their mesh; and their trails."""
        said, given, how = self.said, self.given, self.said["drawn"]
        what, facing = how["as"], how["faces"]
        turns = ((self.first + self.begins / self.fast * self.second).tolist(), self.again / self.fast * self.second, self.second, self.longest / self.fast * self.second)
        if what in ("flat", "upright"):
            facing = what
        elif what == "stretched" or facing in ("own", "world") and said["from"].get("facing"):
            facing = "way"
        if what != "nothing" and (what != "mesh" or given["mesh"] is not None):
            p = self.particles(self.name)
            wide = self.wide[[0, 2, 1]] if facing == "own" else np.full(3, self.wide[0])   # (Unity's x, y and z)
            means = np.array([float(np.abs(s).mean()) for s in (self.sizes if len(self.sizes) == 3 else self.sizes * 3)]) * wide
            main = self.main_axis()
            less = self.grown(p, float(wide[main]))
            shape = means / max(means[main], 1e-9) * less
            if what == "stretched":
                size = max(float(self.largest * np.mean(self.tables["How"][1][self.there]) * wide[0]), 1e-6)
                held = self.stretched(given["look"], turns, how["longer"], how["faster"] / size, less)
            else:
                mesh = _solid(self.share, given["mesh"], facing, how["off"]) if what == "mesh" else _quad(self.share, facing, how["off"])
                held = self.pictures.put(mesh, given["look"], facing, _beside(self.name, self.holder) if facing == "own" else None, shape, turns, self.uneven)
            self.show(p, held, facing == "way", moving=what == "stretched" or how["faces"] == "way")
        t = said["trail"]
        if t and given["behind"] is not None and (self.apart or not t["joined"]):
            for n in range(self.pieces):
                self.trail(n, turns)

    def stretched(self, look, turns: tuple, longer: float, faster: float, less: float):
        """Pictures as long as Unity stretches them: so many times as long as they're wide, and more the faster they go."""
        pace = np.gradient(self.come, axis=0) * STEPS / max(float(self.life[self.there].mean()), 1e-6) * self.fast if self.there.any() else self.come
        runs = np.maximum(longer + faster * pace, 0.01)
        long, at = float(runs.max()), np.linspace(0, 1, STEPS + 1).tolist()
        even = np.ptp(runs) < 0.1 * long
        return self.pictures.put(_streak(float(runs.mean()) if even else long), look, "way", wide=(less,) * 3, turns=None if even else turns,
                                 longer=None if even else [list(zip(at, (run / long * less).tolist())) for run in runs.T])

    def trail(self, piece: int, turns: tuple) -> None:
        """What each leaves behind it, or a piece of that: what gives it off is the same all over again, that much later, so that it goes where they
        went; or, of a ribbon, what goes from each to the one that came before it."""
        t, said = self.said["trail"], self.said
        lives = float(self.life[self.there].mean())
        back = min(self.apart / lives if t["joined"] else min(_middle(t["life"]), 1.0) / self.pieces, 1.0)   # (as much of a particle's life)
        ahead = 0.5 if self.pieces > 1 else 0.0              # (halfway along a piece is where it goes the way it's turned)
        later = (piece + ahead) * back * lives / self.fast * self.second
        p = self.particles(" ".join((self.name, say("(trails)"), *([str(piece + 1)] if self.pieces > 1 else []))))
        whole, lasts, says = p.frame_end - p.frame_start, p.lifetime, self.pictures.says
        p.frame_end, p.frame_start = p.frame_end + later, p.frame_start + later
        if later and t["dies"]:   # (it goes when its particle does, and is as old as that)
            p.lifetime = max(lasts - later, 1.0)
            says = [{**one, WHEN: (one[WHEN][0] - later / whole, one[WHEN][1] * lasts / p.lifetime, *one[WHEN][2:])} for one in says]
        runs = self.longer(back * (1 - ahead), back * ahead)
        long = max(max(much for run in runs for _, much in run), 1e-3)
        wide = float(self.wide[0]) * narrows(said)[1] * (float(np.abs(self.sizes[0][self.there]).mean()) if t["sized"] else 1.0)
        mesh = _streak(long, [wide] if t["joined"] else [particles.product([end], [wide])[0] for end in t["wide"]], (piece / self.pieces, (piece + 1) / self.pieces),
                       bool(self.given["behind"].get(SOLID)), ahead)
        p.particle_size = 1.0
        for n, slot in enumerate(p.texture_slots):
            if slot is not None and slot.use_map_size:
                p.texture_slots.clear(n)
        if not self.tables["Trails"][1].all():
            self.slot(p, _gradient(1), "size", "UV").uv_layer = "Trails"
        begins = ([when + later for when in turns[0]], *turns[1:])
        self.show(p, self.pictures.put(mesh, self.given["behind"], "way", turns=begins, longer=[[(when, much / long) for when, much in run] for run in runs], says=says), True, moving=True)

    def show(self, p, pictures, turns: bool, moving: bool) -> None:
        """Show some of its particles as those pictures. turns: each is turned the way it goes: as it begins, or, moving, all the way."""
        p.render_type, p.instance_collection, p.use_whole_collection, p.use_collection_pick_random = "COLLECTION", pictures, False, False
        p.use_rotation_instance = p.use_scale_instance = True
        if turns:
            p.use_rotations, p.rotation_mode, p.rotation_factor_random = True, "VEL", 0.0
            moving = moving and not self.still
            p.use_dynamic_rotation, p.angular_velocity_mode, p.angular_velocity_factor = moving, "VELOCITY" if moving else "NONE", 1e-5 if moving else 0.0   # (without any, it isn't turned in its first step)
        self.settings.append(p)


def _gradient(way: int):
    """The texture that says how far across a UV map something is, or how far up it."""
    name = ("Hoard: across", "Hoard: up")[way]
    held = bpy.data.textures.get((name, None))
    if held is None:
        held = bpy.data.textures.new(name, "BLEND")
        held.use_flip_axis = ("HORIZONTAL", "VERTICAL")[way]
    return held


def _stops(ramp, stops: list) -> None:
    """A run of colours: [(when, r, g, b, a)]."""
    stops = stops if len(stops) <= 32 else stops[::math.ceil(len(stops) / 31)] + stops[-1:]
    for n, (t, *rgba) in enumerate(stops):
        stop = ramp.elements[n] if n < 2 else ramp.elements.new(min(t, 1.0))
        stop.position, stop.color = min(t, 1.0), rgba


def outgrown(scene, ob) -> bool:
    """Does a scene begin or end elsewhere than the one that a system was made for, or are there more or fewer frames in a second of it?"""
    first, last, second = ob.get(FITS) or (0, math.inf, fps(scene))
    return SAID in ob and (abs(second - fps(scene)) > 1e-3 or ob[MARK] == "loops" and (scene.frame_end > last or scene.frame_start != first))


def fps(scene) -> float:
    """How many frames a scene has in a second."""
    return scene.render.fps / scene.render.fps_base


def either(ob) -> bool:
    """Is an object a particle system, or a picture that one's particles have?"""
    return MARK in ob or WHEN in ob


def of(ob) -> list:
    """The particle systems on what an object's part of (an avatar, say), or all that are in the scene when there are none on it."""
    top = ob
    while top is not None and top.parent is not None:
        top = top.parent
    every = [o for o in bpy.context.view_layer.objects if MARK in o]
    mine = [o for o in every if top is not None and _inside(o, top)]
    return sorted(mine or every, key=lambda o: o.name.casefold())


def _inside(ob, top) -> bool:
    """Is an object somewhere in another?"""
    while ob.parent is not None:
        ob = ob.parent
        if ob == top:
            return True
    return False


def show(objects, on: bool) -> None:
    """Show some, or hide them, in the viewport and in renders."""
    for ob in objects:
        ob.hide_render = not on
        ob.hide_set(not on)
    if on:
        woken(bpy.context, objects)


def _later(p, by: float) -> None:
    """Have the pictures that some particles have begin to turn, and to grow, so many frames later."""
    if p.instance_collection is None or not any(ob.animation_data and ob.animation_data.drivers for ob in p.instance_collection.objects):
        return
    if p.instance_collection.users > 1:   # (not those of another that's like it)
        own = bpy.data.collections.new(p.instance_collection.name)
        for ob in p.instance_collection.objects:
            own.objects.link(ob.copy())
        p.instance_collection = own
    for ob in p.instance_collection.objects:
        for goes in ob.animation_data.drivers if ob.animation_data else ():
            goes.driver.expression = BEGAN.sub(lambda began: f"frame{float(began[1]) - by:+.4f}", goes.driver.expression)


def play(context, ob) -> None:
    """Begin a system again, from the frame you're on."""
    now = context.scene.frame_current
    first = min((held.settings.frame_start for held in ob.particle_systems), default=now)
    for held in ob.particle_systems:
        if held.point_cache.is_baked:   # (or they'd stay where they were)
            with context.temp_override(point_cache=held.point_cache):
                bpy.ops.ptcache.free_bake()
        if held.settings.users > 1:   # (not those of another that's like it)
            held.settings = held.settings.copy()
        p, by = held.settings, now - first   # (a trail's pieces come after its particles)
        _later(p, by)
        begins, ends = p.frame_start + by, p.frame_end + by
        p.frame_end = max(ends, begins, p.frame_start)   # (Blender keeps the end after the beginning)
        p.frame_start, p.frame_end = begins, max(begins + 1e-3, ends)
    nodes = next((m for m in ob.modifiers if m.type == "NODES" and m.node_group), None)   # (from before Hoard for Blender 0.12)
    if nodes is not None and START in nodes.node_group:
        called, begins = nodes.node_group[START], now / fps(context.scene)
        if hasattr(nodes, "properties"):   # (Blender 5 keeps them somewhere of their own)
            getattr(nodes.properties.inputs, called).value = begins
        else:
            nodes[called] = begins
        ob.update_tag()
