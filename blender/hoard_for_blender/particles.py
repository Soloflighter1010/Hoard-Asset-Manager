"""Unity's particle systems in Blender: an object for each, whose particles are worked out by geometry nodes as you play the timeline.

What a system does is said by Hoard's own reader (shared/particles.py). Here that becomes a node group: where each particle is follows
from the time alone, so any frame can be looked at or rendered on its own, with nothing to bake and nothing left running. Its nodes work
in Unity's space, as the settings do, and turn to Blender's at the very end.

A particle in Unity is a picture that faces whoever is looking. In a render, that's the scene's camera; in the viewport it's you, which
nodes can't know: follow() tells them, as you turn the view.
"""
from __future__ import annotations

import json
import math
import time

import bpy
from mathutils import Matrix, Vector

from .shared import particles, prefabs
from .words import say

START = "hoard_start"            # on a system's nodes: which of their inputs says when it began
MARK = "hoard_particles"         # on an object that's a particle system: how it plays ("loops" or "once")
FACES = "Hoard: what particles face"
MANY = 5000                      # particles of one system at once, at most
AGAIN = 4 * MANY                 # and of one that comes again and again in a round, in all of it
HEAVY = 2_000_000                # points of the mesh they are, in all of them together
STEPS = 20                       # how many steps a particle's way is worked out in, when something bends or slows it
BITS = 16                        # how many pieces a trail is made of
DOWN = 9.81
COLOUR, UV = "Hoard Colour", "UVMap"
STAYS = 60.0                     # seconds of a system that has been going since before the scene began, at most

_SUMS = {"ADD": lambda a, b: a + b, "SUBTRACT": lambda a, b: a - b, "MULTIPLY": lambda a, b: a * b, "DIVIDE": lambda a, b: a / b if b else 0.0,
         "MINIMUM": min, "MAXIMUM": max, "POWER": lambda a, b: a ** b}


class Nodes:
    """A node group as it's written. Anything a node is given can be a number (or three), or another node's output; what's only
    numbers is worked out here, and needs no node."""

    def __init__(self, name: str):
        self.tree = bpy.data.node_groups.new(name[:60], "GeometryNodeTree")
        self.tree.is_modifier = True
        self.seeds: dict[str, int] = {}
        self.held: dict = {}
        self.seed = None             # the group's own Random, that every other is added to

    def node(self, kind: str, *given, **how):
        """A new node: its settings, then what goes in, in order (None: as it is)."""
        node = self.tree.nodes.new(kind)
        for name, value in how.items():
            setattr(node, name, value)
        for socket, value in zip([s for s in node.inputs if s.enabled], given):
            self.give(socket, value)
        return node

    def give(self, socket, value) -> None:
        """What goes in a socket."""
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        elif value is not None:
            socket.default_value = value

    def out(self, kind: str, *given, **how):
        """A new node's first output."""
        return next(s for s in self.node(kind, *given, **how).outputs if s.enabled)

    # ------------------------------------------------------------------ numbers

    def sum(self, kind: str, a, b=0.0):
        """a + b, a * b..."""
        if not is_node(a) and not is_node(b) and kind in _SUMS:
            return _SUMS[kind](a, b)
        if kind == "MULTIPLY" and (same(a, 0) or same(b, 0)):
            return 0.0
        for x, y in ((a, b), (b, a)):
            if same(y, 0) and (kind == "ADD" or kind == "SUBTRACT" and y is b) or same(y, 1) and (kind == "MULTIPLY" or kind == "DIVIDE" and y is b):
                return x
        return self.out("ShaderNodeMath", a, b, operation=kind)

    def between(self, least, most, part):
        """From one to the other, part of the way."""
        return self.sum("ADD", least, self.sum("MULTIPLY", self.sum("SUBTRACT", most, least), part))

    def three(self, kind: str, a, b=None):
        """Sums on three numbers at once."""
        if kind == "SCALE" and not is_node(a) and not is_node(b):
            return tuple(x * b for x in a)
        if kind == "ADD" and (same3(a) or same3(b)):
            return b if same3(a) else a
        return self.out("ShaderNodeVectorMath", a, b, operation=kind)

    def join(self, x, y, z):
        """Three numbers as one."""
        return self.out("ShaderNodeCombineXYZ", x, y, z) if any(map(is_node, (x, y, z))) else (x, y, z)

    def split(self, v) -> tuple:
        """One as three."""
        return tuple(self.node("ShaderNodeSeparateXYZ", v).outputs) if is_node(v) else tuple(v)

    def turn(self, v, axis: str, by):
        """Turned about one of x, y and z, or about any (axis: a node's output)."""
        if same(by, 0):
            return v
        about = axis if is_node(axis) else None
        node = self.node("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE" if about else f"{axis}_AXIS")
        self.give(node.inputs["Vector"], v)
        self.give(node.inputs["Angle"], by)
        if about is not None:
            self.give(node.inputs["Axis"], about)
        return node.outputs[0]

    def random(self, what: str, least=0.0, most=1.0, who=None):
        """A number of each particle's own: the same one whenever it's asked what it is. who: what has its own, when that isn't the particle."""
        key = (what, least, most) if who is None and not is_node(least) and not is_node(most) else None
        if key not in self.held or key is None:
            at = self.seeds.setdefault(what, len(self.seeds) * 7 + 1)
            self.held[key] = self.out("FunctionNodeRandomValue", least, most, self.read("who", "INT") if who is None else who, self.sum("ADD", self.seed, at),
                                      data_type="FLOAT")
        return self.held[key]

    def curve(self, held, when):
        """What a curve is at a time (or the number, when it's only that)."""
        if not isinstance(held, list):
            return held
        least, most = min(v for _, v in held), max(v for _, v in held)
        if most - least < 1e-9:
            return most
        node = self.node("ShaderNodeFloatCurve", 1.0, when)
        line, last = node.mapping.curves[0], -1.0
        kept = held if len(held) <= 60 else held[::math.ceil(len(held) / 60)] + held[-1:]
        for n, (t, v) in enumerate(kept):
            t = last + 1e-4 if t <= last else t   # (two at one time: a jump)
            last, spot = t, (min(t, 1.0), (v - least) / (most - least))
            point = line.points[n] if n < 2 else line.points.new(*spot)
            point.location, point.handle_type = spot, "VECTOR"
        node.mapping.update()
        return self.between(least, most, node.outputs[0])

    def amount(self, ends: list, when, what: str):
        """An amount: each particle's own, between its ends."""
        if len(ends) == 1:
            return self.curve(ends[0], when)
        if not any(isinstance(end, list) for end in ends):
            return self.random(what, *ends)
        return self.between(self.curve(ends[0], when), self.curve(ends[1], when), self.random(what))

    def colour(self, held: dict, when, what: str) -> tuple:
        """A colour, and how much of it there is."""
        said, when = [], self.random(what) if held["any"] else when
        for end in held["ends"]:
            if not isinstance(end[0], (list, tuple)):
                said.append((tuple(end[:3]), end[3]))
                continue
            ramp = self.node("ShaderNodeValToRGB", when)
            stops = end if len(end) <= 32 else end[::math.ceil(len(end) / 31)] + end[-1:]
            line = ramp.color_ramp.elements
            for n, (t, *rgba) in enumerate(stops):
                stop = line[n] if n < 2 else line.new(min(t, 1.0))
                stop.position, stop.color = min(t, 1.0), rgba
            said.append((ramp.outputs["Color"], ramp.outputs["Alpha"]))
        if len(said) == 1:
            return said[0]
        part, (one, a), (other, b) = self.random(what), *said
        return (self.three("ADD", self.three("SCALE", one, self.sum("SUBTRACT", 1.0, part)), self.three("SCALE", other, part)), self.between(a, b, part))

    # ------------------------------------------------------------------ what each particle has

    def write(self, geometry, name: str, value, kind: str = "FLOAT", domain: str = "POINT"):
        """Something each particle keeps, by its name."""
        return self.out("GeometryNodeStoreNamedAttribute", geometry, None, name, value, data_type=kind, domain=domain)

    def read(self, name: str, kind: str = "FLOAT"):
        """What it kept."""
        if (name, kind) not in self.held:
            self.held[name, kind] = self.out("GeometryNodeInputNamedAttribute", name, data_type=kind)
        return self.held[name, kind]

    def neat(self) -> None:
        """Its nodes set out from left to right, each after those it's given by, for whoever opens it."""
        deep: dict = {}
        links: dict = {}
        for link in self.tree.links:
            links.setdefault(link.to_node, []).append(link.from_node)
        for node in self.tree.nodes:
            waiting = [node]
            while waiting:
                at = waiting[-1]
                more = [n for n in links.get(at, ()) if n not in deep]
                if more:
                    waiting += more
                    if len(waiting) > 10_000:
                        return
                    continue
                deep[at] = 1 + max((deep[n] for n in links.get(at, ())), default=-1)
                waiting.pop()
        rows: dict = {}
        for node, d in deep.items():
            rows[d] = rows.get(d, 0) + 1
            node.location, node.hide = (d * 190, -rows[d] * 60), True


def is_node(value) -> bool:
    """Is this another node's output, rather than a number?"""
    return isinstance(value, bpy.types.NodeSocket)


def same(value, number: float) -> bool:
    """Is it this very number?"""
    return not is_node(value) and value == number


def same3(value) -> bool:
    """Is it nothing at all, three times?"""
    return not is_node(value) and not any(value)


# ----------------------------------------------------------------------------- one system

def start_of(said: dict) -> float:
    """How long before the scene begins a system began, in seconds: one that loops has been going for long enough that there's something to see."""
    if not said["loops"]:
        return 0.0
    life, rate = min(particles.most_of(said["life"]), STAYS), particles.most_of(said["rate"])
    whole_of_it = min(said["most"] / rate, STAYS) if rate else 0.0
    rounds = math.ceil(max(min(life, whole_of_it) if rate else life, said["long"] if said["bursts"] else 0.0) / said["long"])
    return (rounds * said["long"] + 0.35 * min(life, said["long"]) + said["wait"]) / max(said["speed"], 1e-3)


class System(Nodes):
    """The node group of one system. said: what particles.read() says of it. mesh: (an object with the mesh its particles are, or None).
    source: the object they come from, when that's a mesh. dot: its material is a picture with nothing round its edge."""

    def __init__(self, name: str, said: dict, mesh=None, source=None):
        super().__init__(say("Particles") + ": " + name)
        self.said, self.mesh, self.source = said, mesh, source
        self.most = min(said["most"], MANY, max(HEAVY // max(len(mesh.data.vertices), 1), 1) if mesh is not None else MANY)
        face = self.tree.interface
        face.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        self.inputs = {}
        for key, called, kind, value, least in (("amount", say("Amount"), "Float", 1.0, 0.0), ("size", say("Size"), "Float", 1.0, 0.0), ("speed", say("Speed"), "Float", 1.0, 0.0),
                                                ("loop", say("Loop"), "Bool", said["loops"], None), ("start", say("Start (seconds)"), "Float", 0.0, None),
                                                ("random", say("Random"), "Int", 0, 0), ("look", say("Material"), "Material", None, None)):
            held = face.new_socket(called, in_out="INPUT", socket_type="NodeSocket" + kind)
            if value is not None:
                held.default_value = value
            if least is not None:
                held.min_value = least
            self.inputs[key] = held.identifier
        self.tree[START] = self.inputs["start"]                          # (its name is in whichever language made it)
        given = self.tree.nodes.new("NodeGroupInput")
        self.given = {key: next(s for s in given.outputs if s.identifier == at) for key, at in self.inputs.items()}
        self.seed = self.given["random"]
        me = self.node("GeometryNodeObjectInfo", self.out("GeometryNodeSelfObject"), transform_space="ORIGINAL")
        self.me = me.outputs["Rotation"], me.outputs["Scale"]
        self.build()
        self.neat()

    def build(self) -> None:
        """All of it."""
        said, seconds = self.said, self.node("GeometryNodeInputSceneTime").outputs["Seconds"]
        self.now = self.sum("SUBTRACT", self.sum("MULTIPLY", self.sum("MULTIPLY", self.sum("SUBTRACT", seconds, self.given["start"]), self.given["speed"]), said["speed"]), said["wait"])
        some = [*self.steady(), *self.bursts()] or [self.out("GeometryNodePoints", 0)]   # (it never comes to one whole particle)
        points = some[0]
        if len(some) > 1:
            both = self.tree.nodes.new("GeometryNodeJoinGeometry")
            for one in some[::-1]:
                self.tree.links.new(one, both.inputs[0])
            points = both.outputs[0]
        points = self.move(self.begin(points))
        drawn = [d for d in (self.drawn(points), self.trails(points)) if d is not None]
        end = self.tree.nodes.new("NodeGroupOutput")
        if len(drawn) > 1:
            both = self.tree.nodes.new("GeometryNodeJoinGeometry")
            for one in drawn[::-1]:
                self.tree.links.new(one, both.inputs[0])
            drawn = [both.outputs[0]]
        if drawn:
            self.give(end.inputs[0], drawn[0])

    # ------------------------------------------------------------------ when each particle begins

    def points(self, many, who, born, there):
        """Some particles: which each is, when it began, and whether it did."""
        out = self.write(self.out("GeometryNodePoints", many), "who", who, "INT")
        out = self.write(out, "born", born)
        ends = self.out("ShaderNodeMath", born, self.said["long"], operation="LESS_THAN")
        there = self.sum("MULTIPLY", there, self.sum("MAXIMUM", self.given["loop"], ends))
        dead = self.out("FunctionNodeCompare", there, 0.5, data_type="FLOAT", operation="LESS_THAN")
        return self.out("GeometryNodeDeleteGeometry", out, dead, domain="POINT", mode="ALL")

    def steady(self) -> list:
        """Those it gives off all the time: each place in the row is used again and again, once whoever had it has gone."""
        rate, life = particles.most_of(self.said["rate"]), max(particles.most_of(self.said["life"]), 1e-3)
        if rate <= 0 or any(isinstance(end, list) for end in self.said["rate"]):   # (one that's more at some times than at others: bursts())
            return []
        row = min(max(math.ceil(rate * life), 1), self.most)
        many = self.out("ShaderNodeMath", self.sum("MULTIPLY", self.given["amount"], row), operation="CEIL")
        gap, at = self.sum("DIVIDE", 1.0 / rate, self.given["amount"]), self.out("GeometryNodeInputIndex")
        first, again = self.sum("MULTIPLY", at, gap), self.sum("MAXIMUM", self.sum("MULTIPLY", many, gap), life)
        times = self.out("ShaderNodeMath", self.sum("DIVIDE", self.sum("SUBTRACT", self.now, first), again), operation="FLOOR")
        born = self.sum("ADD", first, self.sum("MULTIPLY", times, again))
        who = self.sum("ADD", at, self.sum("MULTIPLY", times, many))
        there = self.sum("SUBTRACT", 1.0, self.out("ShaderNodeMath", times, 0.0, operation="LESS_THAN"))
        return [self.points(many, who, born, there)]

    def bursts(self) -> list:
        """Those it gives off all at once, and those that come more at some times of its round than at others: as many rounds of them as are ever
        there together."""
        out, long, life, some = [], self.said["long"], particles.most_of(self.said["life"]), [(*b, None) for b in self.said["bursts"]]
        if any(isinstance(end, list) for end in self.said["rate"]):
            come = [particles.summed(end) for end in self.said["rate"]]
            come = [(t, (a + b) / 2) for (t, a), (_, b) in zip(come[0], come[-1])]
            if come[-1][1] * long >= 0.5:   # (when each comes: how many have, by each time, the other way round)
                many = max(round(come[-1][1] * long), 1)
                some.append((0.0, many, many, 1.0, 1, 0.0, [(v / come[-1][1], t) for t, v in come]))
        for n, (when, least, most, likely, again_in, gap, spread) in enumerate(some):
            in_one = min(math.ceil(most), self.most)
            again_in = min(again_in, max(AGAIN // in_one, 1))
            most, least = in_one * again_in, min(least, in_one)
            rounds = min(max(math.ceil(min(life, 1e4) / long), 1), max(self.most // most, 1))
            again = long * max(rounds, math.ceil(min(life, 1e4) / long))
            each = self.out("ShaderNodeMath", self.sum("MULTIPLY", self.given["amount"], in_one), operation="CEIL")
            many, at = self.sum("MULTIPLY", each, again_in), self.out("GeometryNodeInputIndex")
            which = self.out("ShaderNodeMath", self.sum("DIVIDE", at, many), operation="FLOOR")
            first, place = self.sum("ADD", when, self.sum("MULTIPLY", which, long)), self.out("ShaderNodeMath", at, many, operation="MODULO")
            if again_in > 1:
                time_of = self.out("ShaderNodeMath", self.sum("DIVIDE", place, each), operation="FLOOR")
                first = self.sum("ADD", first, self.sum("MULTIPLY", time_of, gap))
            if spread:
                first = self.sum("ADD", first, self.sum("MULTIPLY", self.curve(spread, self.sum("DIVIDE", self.sum("ADD", place, 0.5), many)), long))
            times = self.out("ShaderNodeMath", self.sum("DIVIDE", self.sum("SUBTRACT", self.now, first), again), operation="FLOOR")
            born = self.sum("ADD", first, self.sum("MULTIPLY", times, again))
            there = self.sum("SUBTRACT", 1.0, self.out("ShaderNodeMath", times, 0.0, operation="LESS_THAN"))
            round_of = self.out("ShaderNodeMath", self.sum("DIVIDE", born, long), operation="FLOOR")
            burst = self.sum("ADD", self.sum("MULTIPLY", round_of, again_in), time_of if again_in > 1 else 0.0)
            if least < in_one:
                room = self.sum("MULTIPLY", self.random(f"burst {n}", least, float(in_one), burst), self.given["amount"])
                there = self.sum("MULTIPLY", there, self.out("ShaderNodeMath", self.out("ShaderNodeMath", place, each, operation="MODULO"), room, operation="LESS_THAN"))
            if likely < 1:
                there = self.sum("MULTIPLY", there, self.out("ShaderNodeMath", self.random(f"likely {n}", 0.0, 1.0, burst), likely, operation="LESS_THAN"))
            who = self.sum("ADD", self.sum("ADD", place, 1_000_000 * (n + 1)), self.sum("MULTIPLY", round_of, many))
            out.append(self.points(self.sum("MULTIPLY", many, rounds), who, born, there))
        return out

    def part_of_round(self, when):
        """How far through a system's round a time is, 0 to 1."""
        return self.out("ShaderNodeMath", self.sum("DIVIDE", when, self.said["long"]), operation="FRACT")

    # ------------------------------------------------------------------ how each begins

    def begin(self, points):
        """Each particle's life, and where it begins, which way, how big and what colour: those whose life is over go."""
        said, born = self.said, self.read("born")
        when = self.part_of_round(born)
        points = self.write(points, "life", self.sum("MAXIMUM", self.amount(said["life"], when, "life"), 1e-3))
        points = self.write(points, "age", self.sum("SUBTRACT", self.now, born))
        over = self.out("FunctionNodeCompare", self.read("age"), self.read("life"), data_type="FLOAT", operation="GREATER_EQUAL")
        points = self.out("GeometryNodeDeleteGeometry", points, over, domain="POINT", mode="ALL")
        place, way = self.shape(when)
        points = self.write(points, "place", place, "FLOAT_VECTOR")
        points = self.write(points, "way", way, "FLOAT_VECTOR")
        points = self.write(points, "speed", self.three("SCALE", self.read("way", "FLOAT_VECTOR"), self.amount(said["fast"], when, "fast")), "FLOAT_VECTOR")
        size = [self.sum("MULTIPLY", self.amount(s, when, "size" if len(said["size"]) == 1 else f"size {k}"), self.given["size"]) for k, s in enumerate(said["size"])]
        points = self.write(points, "size", self.join(*(size if len(size) == 3 else size * 3)), "FLOAT_VECTOR")
        turns = [self.amount(s, when, f"turn {k}") for k, s in enumerate(said["turn"])]
        if said["other way"] > 0:
            turned = self.between(1.0, -1.0, self.out("ShaderNodeMath", self.random("other way"), said["other way"], operation="LESS_THAN"))
            turns = [self.sum("MULTIPLY", t, turned) for t in turns]
        points = self.write(points, "turn", self.join(*turns), "FLOAT_VECTOR")
        rgb, a = self.colour(said["colour"], when, "colour")
        points = self.write(points, "colour", rgb, "FLOAT_VECTOR")
        return self.write(points, "clear", a)

    def unit(self, what: str):
        """Any way at all."""
        up = self.between(-1.0, 1.0, self.random(what + " up"))
        out = self.out("ShaderNodeMath", self.sum("MAXIMUM", self.sum("SUBTRACT", 1.0, self.sum("MULTIPLY", up, up)), 0.0), operation="SQRT")
        x, y = self.round(self.sum("MULTIPLY", self.random(what), math.tau))
        return self.join(self.sum("MULTIPLY", x, out), self.sum("MULTIPLY", y, out), up)

    def round(self, angle) -> tuple:
        """Across and up, at an angle."""
        return self.out("ShaderNodeMath", angle, operation="COSINE"), self.out("ShaderNodeMath", angle, operation="SINE")

    def shape(self, when) -> tuple:
        """(where a particle begins, which way it goes), from the shape it comes from."""
        s = self.said["from"]
        if s["kind"] == "point":
            return (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        arc, part = s["arc"], self.random("round")
        if s["goes round"] in ("on", "back"):
            part = self.sum("MULTIPLY", self.read("born"), s["round speed"])
            part = self.out("ShaderNodeMath", part, operation="FRACT") if s["goes round"] == "on" else self.out("ShaderNodeMath", part, 1.0, operation="PINGPONG")
        elif s["goes round"] == "spread":
            many = max([b[2] for b in self.said["bursts"]] or [min(particles.most_of(self.said["rate"]) * particles.most_of(self.said["life"]), self.most)])
            part = self.out("ShaderNodeMath", self.sum("DIVIDE", self.read("who", "INT"), max(many, 1.0)), operation="FRACT")
        across, up = self.round(self.sum("MULTIPLY", part, arc)) if s["kind"] in ("ball", "half ball", "cone", "circle", "ring") else (0.0, 0.0)
        inner = 1.0 - s["thick"]

        def deep(power: float):
            """How far out in it, so that it's as full everywhere."""
            return self.sum("POWER", self.random("deep", inner ** power, 1.0), 1.0 / power) if s["thick"] > 1e-4 else 1.0
        any_of = lambda what: self.random(what, -0.5, 0.5)   # noqa: E731
        ahead, forward = (0.0, 0.0, 1.0), None
        if s["kind"] in ("ball", "half ball"):
            z = self.random("up", 0.0 if s["kind"] == "half ball" else -1.0, 1.0)
            out = self.out("ShaderNodeMath", self.sum("MAXIMUM", self.sum("SUBTRACT", 1.0, self.sum("MULTIPLY", z, z)), 0.0), operation="SQRT")
            forward = self.join(self.sum("MULTIPLY", across, out), self.sum("MULTIPLY", up, out), z)
            place = self.three("SCALE", forward, self.sum("MULTIPLY", deep(3.0), s["radius"]))
        elif s["kind"] == "cone":
            out = deep(2.0)
            leans = self.sum("MULTIPLY", out, s["angle"])
            sine, along = self.out("ShaderNodeMath", leans, operation="SINE") if is_node(leans) else math.sin(leans), \
                self.out("ShaderNodeMath", leans, operation="COSINE") if is_node(leans) else math.cos(leans)
            forward = self.join(self.sum("MULTIPLY", across, sine), self.sum("MULTIPLY", up, sine), along)
            wide = self.sum("MULTIPLY", out, s["radius"])
            place = self.join(self.sum("MULTIPLY", across, wide), self.sum("MULTIPLY", up, wide), 0.0)
            if s["long"]:
                place = self.three("ADD", place, self.three("SCALE", forward, self.random("along", 0.0, s["long"])))
        elif s["kind"] == "circle":
            forward = self.join(across, up, 0.0)
            place = self.three("SCALE", forward, self.sum("MULTIPLY", deep(2.0), s["radius"]))
        elif s["kind"] == "ring":
            x, z = self.round(self.random("about", 0.0, math.tau))
            forward = self.join(self.sum("MULTIPLY", across, x), self.sum("MULTIPLY", up, x), z)
            place = self.three("ADD", self.three("SCALE", self.join(across, up, 0.0), s["radius"]), self.three("SCALE", forward, self.sum("MULTIPLY", deep(2.0), s["ring"])))
        elif s["kind"] == "line":
            forward, place = (0.0, 1.0, 0.0), self.join(self.random("along", -s["radius"], s["radius"]), 0.0, 0.0)
        elif s["kind"] == "mesh":
            place, forward = self.surface(s)
        else:
            sides = [any_of("x"), any_of("y"), 0.0 if s["kind"] == "sheet" else any_of("z")]
            if s["kind"] in ("box faces", "box edges"):   # (each one is moved out to a face; or to two, which meet at an edge)
                which = self.out("ShaderNodeMath", self.random("side", 0.0, 2.9999), operation="FLOOR")
                for k in range(3):
                    here = self.out("ShaderNodeMath", which, float(k), operation="COMPARE") if s["kind"] == "box faces" else \
                        self.sum("SUBTRACT", 1.0, self.out("ShaderNodeMath", which, float(k), operation="COMPARE"))
                    face = self.sum("SUBTRACT", self.out("ShaderNodeMath", self.random(f"face {k}"), 0.5, operation="LESS_THAN"), 0.5)
                    sides[k] = self.between(sides[k], face, here)
            forward, place = ahead, self.join(*sides)
        place = self.out("ShaderNodeVectorMath", place, tuple(s["size"]), operation="MULTIPLY") if s["size"] != [1.0, 1.0, 1.0] else place
        for how_much, to in ((s["any way"], lambda: self.unit("any way")), (s["outward"], lambda: self.three("NORMALIZE", place))):
            if how_much > 0:
                forward = self.three("NORMALIZE", self.three("ADD", self.three("SCALE", forward, 1.0 - how_much), self.three("SCALE", to(), how_much)))
        if s["loose"] > 0:
            place = self.three("ADD", place, self.three("SCALE", self.unit("loose"), self.random("how loose", 0.0, s["loose"])))
        if any(s["turn"]):
            place, forward = (self.turned(v, [math.radians(a) for a in s["turn"]]) for v in (place, forward))
        return self.three("ADD", place, tuple(s["at"])), forward

    def turned(self, v, by):
        """Turned by three angles, in the order Unity does."""
        if not is_node(v) and not any(map(is_node, by)):
            v = Vector(v)
            for k in (2, 0, 1):
                v = Matrix.Rotation(by[k], 3, "XYZ"[k]) @ v
            return tuple(v)
        for k in (2, 0, 1):
            v = self.turn(v, "XYZ"[k], by[k])
        return v

    def surface(self, s: dict) -> tuple:
        """A place on the mesh they come from, and which way that faces."""
        if self.source is None:
            return (0.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        info = self.node("GeometryNodeObjectInfo", self.source, transform_space="RELATIVE" if s["of"] else "ORIGINAL")
        mesh, domain = info.outputs["Geometry"], "POINT" if s["points"] else "FACE"
        size = self.node("GeometryNodeAttributeDomainSize", mesh, component="MESH")
        many = size.outputs["Point Count" if s["points"] else "Face Count"]
        at = self.out("ShaderNodeMath", self.sum("MULTIPLY", self.random("on it", 0.0, 0.99999), many), operation="FLOOR")
        spot, facing = (self.back(self.out("GeometryNodeSampleIndex", mesh, value, at, data_type="FLOAT_VECTOR", domain=domain))
                        for value in (self.out("GeometryNodeInputPosition"), self.out("GeometryNodeInputNormal")))
        return (self.three("ADD", spot, self.three("SCALE", facing, s["out"])) if s["out"] else spot), facing

    # ------------------------------------------------------------------ from one space to the other

    def back(self, v):
        """Something in Blender's space, in Unity's."""
        x, y, z = self.split(v)
        return self.join(self.sum("MULTIPLY", x, -1.0), z, self.sum("MULTIPLY", y, -1.0))

    def there(self, v):
        """Something in Unity's space, in Blender's."""
        x, y, z = self.split(v)
        return self.join(self.sum("MULTIPLY", x, -1.0), self.sum("MULTIPLY", z, -1.0), y)

    def own(self, v):
        """A way in the world (as Blender has it), in the system's own space as Unity has that, however it's been turned."""
        key = ("own", v if is_node(v) else tuple(v))
        if key not in self.held:
            node = self.node("ShaderNodeVectorRotate", rotation_type="EULER_XYZ", invert=True)
            self.give(node.inputs["Vector"], v)
            self.give(node.inputs["Rotation"], self.me[0])
            self.held[key] = self.back(self.out("ShaderNodeVectorMath", node.outputs[0], self.me[1], operation="DIVIDE"))
        return self.held[key]

    def worlds(self, v):
        """A way in the world, as Unity has it, in the system's own space."""
        key = ("worlds", v if is_node(v) else tuple(v))
        if key not in self.held:
            self.held[key] = self.own(self.there(v))
        return self.held[key]

    # ------------------------------------------------------------------ how they move

    def far(self, ends: list, times: int, age, life, what: str):
        """How far a speed that's an amount over a life has come by an age (times: 2, for a push)."""
        said = []
        for end in ends:
            by = life if times == 1 else self.sum("MULTIPLY", life, life)
            if isinstance(end, list):
                said.append(self.sum("MULTIPLY", self.curve(particles.summed(end, times), self.sum("DIVIDE", age, life)), by))
            else:
                said.append(self.sum("MULTIPLY", age if times == 1 else self.sum("MULTIPLY", self.sum("MULTIPLY", age, age), 0.5), end))
        return said[0] if len(said) == 1 else self.between(*said, self.random(what))

    def pushes(self, of) -> tuple:
        """What pushes a particle, each of its three numbers as of says (of(an amount, what it is))."""
        said, out = self.said, (0.0, 0.0, 0.0)
        if said["pushed"] and not all(map(particles.nothing, said["pushed"]["by"])):
            by = self.join(*(of(end, f"pushed {k}") for k, end in enumerate(said["pushed"]["by"])))
            out = self.worlds(by) if said["pushed"]["world"] else by
        if not particles.nothing(said["falls"]):
            down = self.worlds((0.0, -DOWN, 0.0))
            out = self.three("ADD", out, self.three("SCALE", down, of(said["falls"], "falls")))
        return out

    def move(self, points):
        """Each particle where it is at its age, with which way it's going then: its place and its speed, as they were as it began, become those."""
        said, moves = self.said, self.said["moves"]
        times = moves["times"] if moves else [1.0]
        bends = moves and not (all(map(particles.nothing, moves["round"])) and particles.nothing(moves["out"]))
        falls = said["pushed"] or not particles.nothing(said["falls"])
        if said["held back"] or said["stirred"] or bends or falls and times != [1.0]:
            return self.wander(points)
        age, life = self.read("age"), self.read("life")
        x = self.sum("DIVIDE", age, life)
        speed = self.read("speed", "FLOAT_VECTOR")
        way = self.three("SCALE", speed, self.far(times, 1, age, life, "times"))
        now = speed if times == [1.0] else self.three("SCALE", speed, self.amount(times, x, "times"))
        if moves and not all(map(particles.nothing, moves["by"])):
            by = [particles.product(b, times) for b in moves["by"]]
            gone, going = (self.join(*(self.far(b, 1, age, life, f"by {k}") for k, b in enumerate(by))), self.join(*(self.amount(b, x, f"by {k}") for k, b in enumerate(by))))
            way = self.three("ADD", way, self.worlds(gone) if moves["world"] else gone)
            now = self.three("ADD", now, self.worlds(going) if moves["world"] else going)
        if falls:
            way = self.three("ADD", way, self.pushes(lambda ends, what: self.far(ends, 2, age, life, what)))
            now = self.three("ADD", now, self.pushes(lambda ends, what: self.far(ends, 1, age, life, what)))
        points = self.write(points, "place", self.three("ADD", self.read("place", "FLOAT_VECTOR"), way), "FLOAT_VECTOR")
        return self.write(points, "speed", now, "FLOAT_VECTOR")

    def wander(self, points):
        """The same, a step at a time, for what no sum says: held back by the air, stirred, or going round."""
        said, moves, back = self.said, self.said["moves"], self.said["held back"]
        first, last = self.tree.nodes.new("GeometryNodeRepeatInput"), self.tree.nodes.new("GeometryNodeRepeatOutput")
        first.pair_with_output(last)
        last.repeat_items.new("FLOAT", "Step")
        self.give(first.inputs["Iterations"], STEPS)
        self.give(first.inputs["Geometry"], points)
        points, step = first.outputs["Geometry"], first.outputs["Step"]
        place, speed, life = self.read("place", "FLOAT_VECTOR"), self.read("speed", "FLOAT_VECTOR"), self.read("life")
        each = self.sum("DIVIDE", self.read("age"), STEPS)
        x = self.sum("DIVIDE", self.sum("MULTIPLY", self.sum("ADD", step, 0.5), each), life)
        push = self.pushes(lambda ends, what: self.amount(ends, x, what))
        now = speed if same3(push) else self.three("ADD", speed, self.three("SCALE", push, each))
        if back:
            fast = self.sum("MAXIMUM", self.out("ShaderNodeVectorMath", now, operation="LENGTH"), 1e-6)
            slower = fast
            if back["how much"] > 0:
                keeps = self.sum("SUBTRACT", 1.0, self.sum("POWER", max(1.0 - back["how much"], 1e-4), self.sum("MULTIPLY", each, 30.0)))
                over = self.sum("MAXIMUM", self.sum("SUBTRACT", fast, self.amount(back["speed"], x, "held to")), 0.0)
                slower = self.sum("SUBTRACT", fast, self.sum("MULTIPLY", over, keeps))
            if not particles.nothing(back["drag"]):
                drag = self.amount(back["drag"], x, "drag")
                if back["by size"]:
                    wide = self.split(self.read("size", "FLOAT_VECTOR"))[0]
                    drag = self.sum("MULTIPLY", drag, self.sum("MULTIPLY", self.sum("MULTIPLY", wide, wide), math.pi / 4))
                if back["by speed"]:
                    slower = self.sum("DIVIDE", slower, self.sum("ADD", 1.0, self.sum("MULTIPLY", self.sum("MULTIPLY", drag, slower), each)))
                else:
                    slower = self.sum("MULTIPLY", slower, self.out("ShaderNodeMath", self.sum("MULTIPLY", self.sum("MULTIPLY", drag, each), -1.0), operation="EXPONENT"))
            now = self.three("SCALE", now, self.sum("DIVIDE", slower, fast))
        half = self.write(points, "half", self.three("SCALE", self.three("ADD", speed, now), 0.5), "FLOAT_VECTOR")   # (as fast as it is halfway, or near it)
        points = self.write(half, "speed", now, "FLOAT_VECTOR")
        flow, spun = self.read("half", "FLOAT_VECTOR"), place
        if moves:
            if not all(map(particles.nothing, moves["by"])):
                by = self.join(*(self.amount(b, x, f"by {k}") for k, b in enumerate(moves["by"])))
                flow = self.three("ADD", flow, self.worlds(by) if moves["world"] else by)
            middle = tuple(moves["about"])
            if not particles.nothing(moves["out"]):
                out = self.three("NORMALIZE", self.three("SUBTRACT", place, middle))
                flow = self.three("ADD", flow, self.three("SCALE", out, self.amount(moves["out"], x, "out")))
            if not all(map(particles.nothing, moves["round"])):
                axis = self.join(*(self.amount(r, x, f"round {k}") for k, r in enumerate(moves["round"])))
                about = axis if is_node(axis) else self.three("ADD", self.join(self.sum("MULTIPLY", each, 0.0), 0.0, 0.0), axis)
                turn = self.node("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE")
                for name, value in (("Vector", place), ("Center", middle), ("Axis", about)):
                    self.give(turn.inputs[name], value)
                self.give(turn.inputs["Angle"], self.sum("MULTIPLY", self.out("ShaderNodeVectorMath", about, operation="LENGTH"), each))
                spun = turn.outputs[0]
        if said["stirred"]:
            flow = self.three("ADD", flow, self.stirred(place, x))
        if moves and moves["times"] != [1.0]:
            flow = self.three("SCALE", flow, self.amount(moves["times"], x, "times"))
        points = self.write(points, "place", self.three("ADD", spun, self.three("SCALE", flow, each)), "FLOAT_VECTOR")
        self.give(last.inputs["Geometry"], points)
        self.give(last.inputs["Step"], self.sum("ADD", step, 1.0))
        return last.outputs["Geometry"]

    def stirred(self, place, x):
        """What the air stirs a particle by, where it is."""
        s = self.said["stirred"]
        at = self.three("SCALE", place, s["fine"])
        if s["drifts"]:
            at = self.three("ADD", at, self.join(0.0, 0.0, self.sum("MULTIPLY", self.now, s["drifts"])))
        node = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        for name, value in (("Vector", at), ("Scale", 1.0), ("Detail", 0.0)):
            self.give(node.inputs[name], value)
        found = self.three("SUBTRACT", node.outputs["Color"], (0.5, 0.5, 0.5))
        strong = [self.sum("MULTIPLY", self.amount(b, x, f"stirred {k}"), 3.0) for k, b in enumerate(s["by"])]
        return self.three("MULTIPLY", found, self.join(*(strong if len(strong) == 3 else strong * 3)))

    # ------------------------------------------------------------------ how they look

    def aged(self) -> tuple:
        """A particle's three sizes, how it's turned, its colour and how much of that there is, at its age."""
        said, x = self.said, self.sum("DIVIDE", self.read("age"), self.read("life"))
        size = self.read("size", "FLOAT_VECTOR")
        if said["grows"]:
            grown = [self.amount(g, x, "grows" if len(said["grows"]) == 1 else f"grows {k}") for k, g in enumerate(said["grows"])]
            size = self.three("SCALE", size, grown[0]) if len(grown) == 1 else self.three("MULTIPLY", size, self.join(*grown))
        turn = self.read("turn", "FLOAT_VECTOR")
        if said["spins"] and not all(map(particles.nothing, said["spins"])):
            spun = self.join(*(self.far(s, 1, self.read("age"), self.read("life"), f"spins {k}") for k, s in enumerate(said["spins"])))
            turned = self.between(1.0, -1.0, self.out("ShaderNodeMath", self.random("other way"), said["other way"], operation="LESS_THAN")) if said["other way"] > 0 else 1.0
            turn = self.three("ADD", turn, self.three("SCALE", spun, turned))
        rgb, a = self.read("colour", "FLOAT_VECTOR"), self.read("clear")
        if said["tints"]:
            over, clear = self.colour(said["tints"], x, "tints")
            rgb, a = self.three("MULTIPLY", rgb, over), self.sum("MULTIPLY", a, clear)
        return size, turn, rgb, a

    def looks(self) -> dict:
        """Which way is right, up and away for whoever is looking, in the system's own space, as long as its size there makes them."""
        if "looks" not in self.held:
            seen = self.tree.nodes.new("GeometryNodeGroup")
            seen.node_tree = faces()
            wide = self.split(self.me[1])[0]
            self.held["looks"] = {name: self.three("SCALE", self.own(seen.outputs[name]), wide) for name in ("Right", "Up", "Away")}
        return self.held["looks"]

    def axes(self) -> tuple:
        """A particle's own right, up and forward, before it's turned."""
        how, going = self.said["drawn"], self.read("speed", "FLOAT_VECTOR")
        unit = ((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))

        def along(ahead) -> tuple:
            """Facing a way, as upright as it can be."""
            ahead = self.three("NORMALIZE", ahead)
            right = self.three("NORMALIZE", self.three("CROSS_PRODUCT", (0.0, 1.0, 1e-3), ahead))
            return right, self.three("CROSS_PRODUCT", ahead, right), ahead
        if how["as"] == "flat":
            return self.worlds(unit[0]), self.worlds(unit[2]), self.worlds((0.0, -1.0, 0.0))
        if how["as"] == "upright":
            x, y, _ = self.split(self.seen("Right"))   # (level, whichever way you look)
            right = self.own(self.three("NORMALIZE", self.join(x, y, 0.0)))
            return right, self.worlds(unit[1]), self.looks()["Away"]
        if how["faces"] == "way":
            return along(going)
        if how["faces"] in ("own", "world"):
            if self.said["from"].get("facing"):
                return along(self.read("way", "FLOAT_VECTOR"))
            return unit if how["faces"] == "own" else tuple(map(self.worlds, unit))
        return tuple(self.looks().values())

    def seen(self, name: str):
        """One of those ways, in the world."""
        self.looks()
        return next(n for n in self.tree.nodes if n.type == "GROUP").outputs[name]

    def drawn(self, points):
        """The particles themselves, as pictures or as meshes."""
        how, said = self.said["drawn"], self.said
        if how["as"] == "nothing" or how["as"] == "mesh" and self.mesh is None:
            return None
        size, turn, rgb, a = self.aged()
        for name, value, kind in (("size", size, "FLOAT_VECTOR"), ("turn", turn, "FLOAT_VECTOR"), ("colour", rgb, "FLOAT_VECTOR"), ("clear", a, "FLOAT")):
            points = self.write(points, name, value, kind)
        if self.mesh is not None:
            one = self.node("GeometryNodeObjectInfo", self.mesh, transform_space="ORIGINAL").outputs["Geometry"]
            one = self.write(one, "corner", self.back(self.out("GeometryNodeInputPosition")), "FLOAT_VECTOR")
            uv = self.mesh.data.uv_layers.active
            one = self.write(one, UV, self.read(uv.name, "FLOAT_VECTOR") if uv else (0.5, 0.5, 0.0), "FLOAT2", "CORNER")
        else:
            one = self.node("GeometryNodeMeshGrid", 1.0, 1.0, 2, 2).outputs["Mesh"]
            one = self.write(one, "corner", self.out("GeometryNodeInputPosition"), "FLOAT_VECTOR")
            one = self.write(one, UV, self.three("ADD", self.read("corner", "FLOAT_VECTOR"), (0.5, 0.5, 0.0)), "FLOAT2", "CORNER")
        all_of = self.out("GeometryNodeRealizeInstances", self.out("GeometryNodeInstanceOnPoints", points, None, one))
        corner, size, turn = self.read("corner", "FLOAT_VECTOR"), self.read("size", "FLOAT_VECTOR"), self.read("turn", "FLOAT_VECTOR")
        if any(how["flipped"]):
            corner = self.three("MULTIPLY", corner, self.join(*(self.between(1.0, -1.0, self.out("ShaderNodeMath", self.random(f"flipped {k}"), f, operation="LESS_THAN"))
                                                                if f > 0 else 1.0 for k, f in enumerate(how["flipped"]))))
        if how["as"] == "stretched":
            offset = self.stretched(corner, size)
        else:
            corner = self.three("MULTIPLY", self.three("ADD", corner, tuple(how["off"])), size)
            x, y, z = self.split(turn)
            if self.mesh is None:   # (a picture is turned clockwise, as whoever is looking sees it)
                z = self.sum("MULTIPLY", z, -1.0)
            flat = all(s == [0.0] for s in said["turn"]) and not said["spins"]
            sides = self.split(corner if flat else self.turned(corner, [0.0 if said["turn"][k] == [0.0] and not (said["spins"] and said["spins"][k] != [0.0]) else v
                                                                        for k, v in enumerate((x, y, z))]))
            offset = (0.0, 0.0, 0.0)
            for way, by in zip(self.axes(), sides):
                offset = self.three("ADD", offset, self.three("SCALE", way, by))
        all_of = self.out("GeometryNodeSetPosition", all_of, None, self.there(self.three("ADD", self.read("place", "FLOAT_VECTOR"), offset)))
        if said["sheet"]:
            all_of = self.write(all_of, UV, self.picture_of(self.read(UV, "FLOAT_VECTOR")), "FLOAT2", "CORNER")
        return self.finish(all_of, self.read("colour", "FLOAT_VECTOR"), self.read("clear"))

    def stretched(self, corner, size):
        """A picture as long as it's fast, behind where it is."""
        how, going = self.said["drawn"], self.read("speed", "FLOAT_VECTOR")
        along, across, _ = self.split(corner)
        wide = self.split(size)[0]
        long = self.sum("ADD", self.sum("MULTIPLY", wide, how["longer"]), self.sum("MULTIPLY", self.out("ShaderNodeVectorMath", going, operation="LENGTH"), how["faster"]))
        ahead = self.three("NORMALIZE", going)
        side = self.three("NORMALIZE", self.three("CROSS_PRODUCT", self.looks()["Away"], ahead))
        return self.three("ADD", self.three("SCALE", ahead, self.sum("MULTIPLY", self.sum("SUBTRACT", along, 0.5), long)), self.three("SCALE", side, self.sum("MULTIPLY", across, wide)))

    def picture_of(self, uv):
        """Which of the pictures in a sheet a particle shows at its age."""
        s, x = self.said["sheet"], self.sum("DIVIDE", self.read("age"), self.read("life"))
        many = s["across"] if s["row"] is not None else s["across"] * s["down"]
        done = self.sum("MULTIPLY", self.read("age"), s["fps"] / many) if s["fps"] else self.sum("MULTIPLY", self.amount(s["over"], x, "sheet"), s["times"])
        at = self.sum("ADD", done, self.amount(s["first"], 0.0, "sheet first"))
        at = self.out("ShaderNodeMath", self.sum("MULTIPLY", self.out("ShaderNodeMath", at, operation="FRACT"), many), operation="FLOOR")
        across = self.out("ShaderNodeMath", at, float(s["across"]), operation="MODULO")
        if s["row"] is None:
            down = self.out("ShaderNodeMath", self.sum("DIVIDE", at, float(s["across"])), operation="FLOOR")
        else:
            down = float(s["row"]) if s["row"] >= 0 else self.out("ShaderNodeMath", self.random("row", 0.0, s["down"] - 1e-4), operation="FLOOR")
        u, v, _ = self.split(uv)
        return self.join(self.sum("DIVIDE", self.sum("ADD", u, across), float(s["across"])), self.sum("DIVIDE", self.sum("ADD", v, self.sum("SUBTRACT", s["down"] - 1.0, down)), float(s["down"])), 0.0)

    def finish(self, geometry, rgb, a):
        """The colour each is, for its material, and that material."""
        mixed = self.node("FunctionNodeCombineColor", *self.split(rgb), a, mode="RGB")
        geometry = self.write(geometry, COLOUR, mixed.outputs[0], "FLOAT_COLOR")
        return self.out("GeometryNodeSetMaterial", geometry, None, self.given["look"])

    # ------------------------------------------------------------------ what they leave behind

    def trails(self, points):
        """The way each has come, as a ribbon behind it; or one ribbon through them all."""
        t = self.said["trail"]
        if not t:
            return None
        size, _, rgb, a = self.aged()
        for name, value, kind in (("size", size, "FLOAT_VECTOR"), ("tint", rgb if t["tinted"] else (1.0, 1.0, 1.0), "FLOAT_VECTOR"), ("clear", a if t["tinted"] else 1.0, "FLOAT")):
            points = self.write(points, name, value, kind)
        if t["of"] < 1:
            without = self.out("FunctionNodeCompare", self.random("trail"), t["of"], data_type="FLOAT", operation="GREATER_EQUAL")
            points = self.out("GeometryNodeDeleteGeometry", points, without, domain="POINT", mode="ALL")
        u, v, _ = self.split(self.read("corner", "FLOAT_VECTOR"))
        if t["joined"]:
            line = self.out("GeometryNodePointsToCurves", self.out("GeometryNodeSetPosition", points, None, self.read("place", "FLOAT_VECTOR")), 0, self.sum("MULTIPLY", self.read("born"), -1.0))
            line = self.write(line, "along", self.node("GeometryNodeSplineParameter").outputs["Factor"])
            line = self.write(line, "speed", self.out("GeometryNodeInputTangent"), "FLOAT_VECTOR")
            side = self.out("GeometryNodeCurvePrimitiveLine", (0.0, 0.0, 0.0), (0.0, 1.0, 0.0), mode="POINTS")
            side = self.write(side, "corner", self.out("GeometryNodeInputPosition"), "FLOAT_VECTOR")
            band, u, behind = self.out("GeometryNodeCurveToMesh", line, side), self.read("along"), self.read("place", "FLOAT_VECTOR")
        else:
            strip = self.node("GeometryNodeMeshGrid", 1.0, 1.0, BITS + 1, 2).outputs["Mesh"]
            strip = self.write(strip, "corner", self.three("ADD", self.out("GeometryNodeInputPosition"), (0.5, 0.5, 0.0)), "FLOAT_VECTOR")
            began = self.write(points, "place", self.shape(self.part_of_round(self.read("born")))[0], "FLOAT_VECTOR")
            began = self.write(began, "speed", self.three("SCALE", self.read("way", "FLOAT_VECTOR"),
                                                         self.amount(self.said["fast"], self.part_of_round(self.read("born")), "fast")), "FLOAT_VECTOR")
            band = self.out("GeometryNodeRealizeInstances", self.out("GeometryNodeInstanceOnPoints", began, None, strip))
            lasts = self.sum("MULTIPLY", self.amount(t["life"], 0.0, "trail life"), self.read("life"))
            band = self.move(self.write(band, "age", self.sum("MAXIMUM", self.sum("SUBTRACT", self.read("age"), self.sum("MULTIPLY", u, lasts)), 0.0)))
            behind = self.read("place", "FLOAT_VECTOR")
        wide = self.amount(t["wide"], u, "trail wide")
        if t["sized"]:
            wide = self.sum("MULTIPLY", wide, self.split(self.read("size", "FLOAT_VECTOR"))[0])
        across = self.three("NORMALIZE", self.three("CROSS_PRODUCT", self.looks()["Away"], self.read("speed", "FLOAT_VECTOR")))
        shift = self.three("SCALE", across, self.sum("MULTIPLY", self.sum("SUBTRACT", v, 0.5), wide))
        band = self.out("GeometryNodeSetPosition", band, None, self.there(self.three("ADD", behind, shift)))
        band = self.write(band, UV, self.join(self.sum("SUBTRACT", 1.0, u), v, 0.0), "FLOAT2", "CORNER")
        (over, clear), tint = self.colour(t["colour"], u, "trail colour"), self.read("tint", "FLOAT_VECTOR")
        return self.finish(band, self.three("MULTIPLY", tint, over), self.sum("MULTIPLY", self.read("clear"), clear))


# ----------------------------------------------------------------------------- what they face

def faces():
    """The one group that says which way is right, up and away for whoever is looking: the camera in a render, and you in the viewport
    (follow())."""
    tree = next((tree for tree in those_facing() if tree.library is None), None)
    if tree is not None:
        return tree
    n = Nodes(FACES)
    tree, n.tree.is_modifier = n.tree, False
    for name in ("Right", "Up", "Away"):
        tree.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketVector")
    sees = n.node("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    sees.name = "Camera"
    if hasattr(bpy.types, "GeometryNodeInputActiveCamera"):
        n.give(sees.inputs["Object"], n.out("GeometryNodeInputActiveCamera"))
    here, found = n.out("GeometryNodeIsViewport"), []
    for name, axis in (("Right", (1.0, 0.0, 0.0)), ("Up", (0.0, 1.0, 0.0))):
        yours, theirs = n.node("FunctionNodeInputVector"), n.node("ShaderNodeVectorRotate", rotation_type="EULER_XYZ")
        yours.name = yours.label = name
        n.give(theirs.inputs["Vector"], axis)
        n.give(theirs.inputs["Rotation"], sees.outputs["Rotation"])
        found.append(n.out("GeometryNodeSwitch", here, theirs.outputs[0], yours.outputs[0], input_type="VECTOR"))
    n.node("NodeGroupOutput", *found, n.three("CROSS_PRODUCT", found[1], found[0]))
    n.neat()
    see(bpy.context.scene)
    return tree


def see(scene, turned=None) -> bool:
    """Say which way whoever is looking faces: turned (their view's own turn), or the scene's camera's. Returns whether that's another way than before."""
    camera, changed = scene.camera if scene is not None else None, False
    turned = turned or (camera.matrix_world.to_quaternion() if camera is not None else Matrix.Rotation(math.pi / 2, 4, "X").to_quaternion())
    for tree in those_facing():
        sees = tree.nodes.get("Camera")
        if sees is not None and not sees.inputs["Object"].is_linked and sees.inputs["Object"].default_value != camera:
            sees.inputs["Object"].default_value = camera
        for name, axis in (("Right", (1.0, 0.0, 0.0)), ("Up", (0.0, 1.0, 0.0))):
            node, way = tree.nodes.get(name), turned.to_matrix() @ Vector(axis)
            if node is not None and (Vector(node.vector) - way).length > 1e-4:
                node.vector, changed = way, True
    return changed


def those_facing() -> list:
    """The groups that say which way that is: this file's, and those that came with what was added from another."""
    return [tree for tree in bpy.data.node_groups if tree.name.startswith(FACES)]


class _Watch:
    """What follow() knew the last time: each 3D view's turn, which of them was turned last, and how long the particles took."""
    seen: dict = {}
    last = 0
    slow = False


def follow() -> float:
    """Particles face you as you turn the view: called again and again while Blender is open. Returns how soon it wants to be."""
    if not any(tree.users for tree in those_facing()) or bpy.app.is_job_running("RENDER"):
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


def start() -> None:
    """The add-on is switched on."""
    if not bpy.app.background:
        bpy.app.timers.register(follow, first_interval=1.0, persistent=True)


def stop() -> None:
    """And off."""
    if bpy.app.timers.is_registered(follow):
        bpy.app.timers.unregister(follow)


# ----------------------------------------------------------------------------- systems as objects

def make(name: str, said: dict, look, mesh=None, source=None, share: dict | None = None):
    """A system as an object: one that shows nothing itself, with a modifier whose nodes give off its particles. look: their material. share: {what a
    system is: its node group}, for a prefab or a scene, where many are alike."""
    share = share if share is not None else {}
    key = json.dumps([said, mesh.name if mesh else "", source.name if source else ""], sort_keys=True)
    if key not in share:
        share[key] = System(name, said, mesh, source)
    system = share[key]
    empty = share.get("")
    if empty is None:
        empty = share[""] = bpy.data.meshes.new(say("Particles"))
    ob = bpy.data.objects.new(name, empty)
    how = ob.modifiers.new(say("Particles"), "NODES")
    how.node_group = system.tree
    scene = bpy.context.scene
    put(how, system.inputs["start"], scene.frame_start / fps(scene) - start_of(said))
    put(how, system.inputs["look"], look)
    ob.visible_shadow = False
    ob[MARK] = "loops" if said["loops"] else "once"
    return ob


def put(how, called: str, value) -> None:
    """What a modifier gives one of its nodes' inputs. (Blender 5 keeps them somewhere of their own.)"""
    if hasattr(how, "properties"):
        getattr(how.properties.inputs, called).value = value
    else:
        how[called] = value


def fps(scene) -> float:
    """How many frames a scene has in a second."""
    return scene.render.fps / scene.render.fps_base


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


def play(ob) -> None:
    """Begin a system again, from the frame you're on."""
    how = next((m for m in ob.modifiers if m.type == "NODES" and m.node_group), None)
    scene = bpy.context.scene
    if how is not None and START in how.node_group:
        put(how, how.node_group[START], scene.frame_current / fps(scene))
        ob.update_tag()
