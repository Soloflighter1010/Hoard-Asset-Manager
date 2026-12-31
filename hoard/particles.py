"""A Unity particle system, as what it comes to: how many particles it gives off and from where, how they move, and how each one looks
over its life.

Unity saves some five thousand lines for each system, most of them curves nothing uses. lean() keeps what matters of them while a prefab
is worked out (prefabs.py), and read() says what's left in a few plain numbers and curves, which Hoard for Blender makes Blender's
particles from. Everything stays in Unity's own space. Plain Python; nothing is run.
"""
from __future__ import annotations

import math

from .unitymaterials import MAIN, Material, as_light
from .unityyaml import num, whole

SYSTEM, RENDERER = 198, 199      # Unity's numbers for the two
_OWN = ("lengthInSec", "simulationSpeed", "looping", "prewarm", "playOnAwake", "startDelay", "scalingMode")
_PARTS = ("InitialModule", "ShapeModule", "EmissionModule", "SizeModule", "RotationModule", "ColorModule", "UVModule", "VelocityModule",
          "ForceModule", "ClampVelocityModule", "NoiseModule", "TrailModule")
# What a system can do that isn't brought in: only whether it's on is kept, to say so (read()'s left)
_LEFT = {"SubModule": "sub emitters", "CollisionModule": "collisions", "LightsModule": "lights", "InheritVelocityModule": "", "SizeBySpeedModule": "",
         "RotationBySpeedModule": "", "ColorBySpeedModule": "", "ExternalForcesModule": "", "TriggerModule": "", "CustomDataModule": ""}
_AS_IT_MOVES = "particles it leaves as it moves"
_DRAWN = ("m_Enabled", "m_Materials", "m_RenderMode", "m_RenderAlignment", "m_LengthScale", "m_VelocityScale", "m_Pivot", "m_Flip", "m_Mesh", "m_Mesh1",
          "m_Mesh2", "m_Mesh3")
CUTS = 8                         # how many straight pieces a bend between two of a curve's keys becomes
BURSTS = 50                      # of one system, at most

Curve = list                     # [(when, 0 to 1), how much]: straight from each to the next
Amount = list                    # [a number or a Curve], or [the least, the most]: each particle's is somewhere between


def lean(kind: int, fields: dict) -> dict:
    """What's kept of a system, or of what draws it, while its prefab is worked out: in Unity's own words, so that a prefab's changes to
    it still find what they're about."""
    if kind == RENDERER:
        return {k: fields[k] for k in _DRAWN if k in fields}
    return {**{k: _less(fields[k]) for k in (*_OWN, *_PARTS) if k in fields},
            **{k: {n: fields[k][n] for n in ("enabled", "subEmitters") if n in fields[k]} for k in _LEFT if isinstance(fields.get(k), dict)}}


def _less(value):
    """A setting without the curves and the runs of colour that its own state says it doesn't use."""
    if isinstance(value, list):
        return [_less(v) for v in value]
    if not isinstance(value, dict):
        return value
    state = str(value.get("minMaxState", ""))
    past = {"0": ("maxCurve", "minCurve", "maxGradient", "minGradient"), "1": ("minCurve", "minGradient"), "4": ("minGradient",)}.get(state, ())
    if "maxGradient" in value and state == "2" or "maxCurve" in value and state == "3":
        past = ("maxCurve", "minCurve", "maxGradient", "minGradient")
    return {k: _less(v) for k, v in value.items() if k not in past}


# ----------------------------------------------------------------------------- numbers, curves and colours

def amount(value, otherwise: float = 0.0) -> Amount:
    """A number that may be a curve, or anything between two of them."""
    if not isinstance(value, dict):
        return [num(value, otherwise)]
    state, most = whole(value.get("minMaxState")), num(value.get("scalar"), otherwise)
    if state == 1:
        return [curve(value.get("maxCurve"), most)]
    if state == 2:
        return _ends(curve(value.get("minCurve"), most), curve(value.get("maxCurve"), most))
    return _ends(num(value.get("minScalar"), most), most) if state == 3 else [most]


def _ends(least, most) -> Amount:
    """Between two of them: only the one, when they're the same."""
    return [least] if least == most else [least, most]


def curve(held, by: float = 1.0):
    """One of Unity's curves, times by, as straight pieces from 0 to 1; a number, when it's flat."""
    slope = lambda v: math.inf if "inf" in str(v).lower() else num(v) * by   # noqa: E731
    keys = [(num(k.get("time")), num(k.get("value")) * by, slope(k.get("inSlope")), slope(k.get("outSlope")))
            for k in (held.get("m_Curve") or [] if isinstance(held, dict) else []) if isinstance(k, dict)]
    keys.sort(key=lambda k: k[0])
    if not keys:
        return by
    out = [(0.0, keys[0][1])] if keys[0][0] > 0 else []
    for (t0, v0, _, leaves), (t1, v1, comes, _) in zip(keys, keys[1:]):
        out.append((t0, v0))
        wide = t1 - t0
        if wide <= 1e-6:
            continue
        if not math.isfinite(leaves) or not math.isfinite(comes):   # (it holds, then jumps)
            out.append((t1 - min(wide / 2, 1e-4), v0))
            continue
        flat = (v1 - v0) / wide
        if abs(leaves - flat) + abs(comes - flat) > 1e-3 * max(abs(flat), abs(v0), abs(v1), 1e-3):
            for n in range(1, CUTS):
                s = n / CUTS
                out.append((t0 + wide * s, (2 * s**3 - 3 * s**2 + 1) * v0 + (s**3 - 2 * s**2 + s) * wide * leaves
                            + (3 * s**2 - 2 * s**3) * v1 + (s**3 - s**2) * wide * comes))
    out.append(keys[-1][:2])
    out = [(min(max(t, 0.0), 1.0), v) for t, v in out]
    if out[-1][0] < 1:
        out.append((1.0, out[-1][1]))
    least, most = min(v for _, v in out), max(v for _, v in out)
    return most if most - least <= 1e-6 * max(abs(least), abs(most), 1e-6) else out


def at(held, when: float) -> float:
    """What a curve (or a number) is at a time, 0 to 1."""
    if not isinstance(held, list):
        return held
    for (t0, v0), (t1, v1) in zip(held, held[1:]):
        if when <= t1:
            return v0 if when <= t0 or t1 <= t0 else v0 + (v1 - v0) * (when - t0) / (t1 - t0)
    return held[-1][1]


def summed(held, times: int = 1):
    """How much a curve has come to by each time (times: 2, for how much that has): what a speed over a life comes to in distance."""
    points = [(n / 32, at(held, n / 32)) for n in range(33)]
    for _ in range(times):
        out, total = [(0.0, 0.0)], 0.0
        for (t0, v0), (t1, v1) in zip(points, points[1:]):
            total += (v0 + v1) / 2 * (t1 - t0)
            out.append((t1, total))
        points = out
    return points


def product(a: Amount, b: Amount) -> Amount:
    """One amount times another, end by end."""
    def both(x, y):
        """Two ends' product."""
        if not isinstance(x, list) and not isinstance(y, list):
            return x * y
        when = sorted({t for held in (x, y) if isinstance(held, list) for t, _ in held} | {n / 16 for n in range(17)})
        return [(t, at(x, t) * at(y, t)) for t in when]
    return [both(a[0], b[0])] if len(a) == len(b) == 1 else [both(a[0], b[0]), both(a[-1], b[-1])]


def most_of(held: Amount) -> float:
    """The most an amount can be."""
    return max(max(v for _, v in end) if isinstance(end, list) else end for end in held)


def nothing(held: Amount) -> bool:
    """Is an amount always nothing?"""
    return all(not isinstance(end, list) and end == 0 for end in held)


def _light(colour) -> list[float]:
    """One of Unity's colours, as light, with how much of it there is."""
    colour = colour if isinstance(colour, dict) else {}
    held = [min(max(num(colour.get(k), 1.0), 0.0), 1.0) for k in "rgba"]
    return [*(round(c, 5) for c in as_light(held[:3])), round(held[3], 5)]


def colours(value) -> dict:
    """A colour that may be a run of them, or anything between two: {"ends": [it] or [one, the other], "any": each particle has one
    from somewhere along the run}. Each end is [r, g, b, a], or [(when, r, g, b, a)]: straight from each to the next."""
    if not isinstance(value, dict):
        return {"ends": [[1.0, 1.0, 1.0, 1.0]], "any": False}
    state = whole(value.get("minMaxState"))
    if state in (1, 4):
        return {"ends": [run(value.get("maxGradient"))], "any": state == 4}
    ends = [run(value.get("minGradient")), run(value.get("maxGradient"))] if state == 3 else \
        [_light(value.get("minColor")), _light(value.get("maxColor"))] if state == 2 else [_light(value.get("maxColor"))]
    return {"ends": ends[:1] if ends[0] == ends[-1] else ends, "any": False}


def run(held) -> list:
    """One of Unity's gradients: its colours and how see-through they are have keys of their own, put together here. (Unity goes from one to
    the next as a screen shows them, Blender as light: so there's one more halfway.)"""
    held = held if isinstance(held, dict) else {}
    keys = [held.get(f"key{n}") if isinstance(held.get(f"key{n}"), dict) else {} for n in range(8)]
    many = lambda name: min(max(whole(held.get(name), 2), 1), 8)   # noqa: E731
    shown = [(num(held.get(f"ctime{n}")) / 65535, *(num(keys[n].get(k), 1.0) for k in "rgb")) for n in range(many("m_NumColorKeys"))]
    seen = [(num(held.get(f"atime{n}")) / 65535, num(keys[n].get("a"), 1.0)) for n in range(many("m_NumAlphaKeys"))]
    shown.sort(key=lambda k: k[0])
    seen.sort(key=lambda k: k[0])
    steps = whole(held.get("m_Mode")) == 1

    def there(keys: list, when: float) -> tuple:
        """What some keys say at a time."""
        for a, b in zip(keys, keys[1:]):
            if when <= b[0]:
                if when <= a[0]:
                    return a[1:]
                if steps:
                    return b[1:]
                part = (when - a[0]) / (b[0] - a[0])
                return tuple(x + (y - x) * part for x, y in zip(a[1:], b[1:]))
        return keys[-1][1:]
    when = sorted({0.0, 1.0, *(k[0] for k in shown), *(k[0] for k in seen)})
    if steps:   # (each colour is up to its key: just after one, the next has begun)
        when = sorted({min(t + d, 1.0) for t in when for d in (0.0, 1e-3)})
    elif len(shown) > 1:
        when = sorted({*when, *((a[0] + b[0]) / 2 for a, b in zip(shown, shown[1:]))})
    out = [(round(t, 5), *_light(dict(zip("rgba", (*there(shown, t), *there(seen, t)))))) for t in when]
    return list(out[0][1:]) if all(k[1:] == out[0][1:] for k in out) else out


# ----------------------------------------------------------------------------- the whole system

def _ref(value) -> tuple[str, int]:
    """{fileID: n, guid: g} as (g, n)."""
    return (str(value.get("guid") or ""), whole(value.get("fileID"))) if isinstance(value, dict) else ("", 0)


def _three(value, otherwise: float = 0.0) -> list[float]:
    """x, y and z."""
    return [num(value.get(k), otherwise) for k in "xyz"] if isinstance(value, dict) else [otherwise] * 3


def _part(system: dict, name: str) -> dict:
    """A part of a system that's switched on: nothing, when it isn't."""
    held = system.get(name)
    return held if isinstance(held, dict) and (name == "InitialModule" or str(held.get("enabled", "0")) == "1") else {}


# {Unity's number for a shape: (what it is here, only its surface)}
_SHAPES = {0: ("ball", False), 1: ("ball", True), 2: ("half ball", False), 3: ("half ball", True), 4: ("cone", False), 7: ("cone", True), 8: ("cone", False),
           9: ("cone", True), 5: ("box", False), 15: ("box faces", False), 16: ("box edges", False), 6: ("mesh", False), 13: ("mesh", False), 14: ("mesh", False),
           10: ("circle", False), 11: ("circle", True), 12: ("line", False), 17: ("ring", False), 18: ("sheet", False)}


def shape(system: dict) -> dict:
    """Where its particles come from, and which way they go."""
    s = _part(system, "ShapeModule")
    if not s:
        return {"kind": "point"}
    number = whole(s.get("type"))
    kind, shell = _SHAPES.get(number, ("point", False))
    said = lambda name: s[name] if isinstance(s.get(name), dict) else {"value": s.get(name)}   # noqa: E731  (a number by itself, before Unity 2017)
    radius, arc = said("radius"), said("arc")
    out = {"kind": kind, "radius": num(radius.get("value"), 1.0), "thick": 0.0 if shell else min(max(num(s.get("radiusThickness"), 1.0), 0.0), 1.0),
           "angle": math.radians(min(max(num(s.get("angle"), 25.0), 0.0), 90.0)), "long": num(s.get("length"), 5.0) if number in (8, 9) else 0.0,
           "ring": num(s.get("donutRadius"), 0.2), "arc": math.radians(num(arc.get("value"), 360.0)), "goes round": {1: "on", 2: "back", 3: "spread"}.get(whole(arc.get("mode")), ""),
           "round speed": most_of(amount(arc.get("speed"), 1.0)), "at": _three(s.get("m_Position")), "turn": _three(s.get("m_Rotation")),
           "size": _three(s.get("m_Scale"), 1.0), "any way": num(s.get("randomDirectionAmount")), "outward": num(s.get("sphericalDirectionAmount")),
           "loose": num(s.get("randomPositionAmount")), "facing": str(s.get("alignToDirection", "0")) == "1"}
    if kind == "mesh":
        out.update(mesh=list(_ref(s.get("m_Mesh"))) if number == 6 else ["", 0], of=_ref(s.get("m_SkinnedMeshRenderer" if number == 14 else "m_MeshRenderer"))[1] if number != 6 else 0,
                   points=whole(s.get("placementMode")) == 0, out=num(s.get("m_MeshNormalOffset")))
    return out


def bursts(emits: dict, long: float) -> list[list[float]]:
    """What it gives off all at once: [[when in its round, the least, the most, how likely, how many times, how long between them]]."""
    out = []
    held = emits.get("m_Bursts")
    for b in held[:BURSTS] if isinstance(held, list) else []:
        if not isinstance(b, dict):
            continue
        many = amount(b.get("countCurve")) if "countCurve" in b else [num(b.get("minCount")), num(b.get("maxCount"))]
        least, most = (at(end, 0.0) for end in (many[0], many[-1]))
        times, gap, first = whole(b.get("cycleCount"), 1), max(num(b.get("repeatInterval"), 0.01), 0.01), num(b.get("time"))
        room = max(math.ceil((long - first) / gap - 1e-6), 1)   # (those past the end of its round never come)
        if most >= 1 and first < long:
            out.append([first, max(least, 0.0), most, min(num(b.get("probability"), 1.0), 1.0), min(times, room, 1000) if times > 0 else min(room, 1000), gap])
    return out


def read(system: dict, drawn: dict) -> dict:
    """What a system comes to, from what's kept of it (lean()) and of what draws it: numbers, Amounts and colours() by name, with
    nothing in it that a part that's switched off says. left: what it does that this doesn't say, in words."""
    on = lambda held, name, otherwise="0": str(held.get(name, otherwise)) == "1"   # noqa: E731
    first, emits = _part(system, "InitialModule"), _part(system, "EmissionModule")
    long, scale = max(num(system.get("lengthInSec"), 5.0), 0.05), whole(system.get("scalingMode"))
    solid = lambda held, name, own, otherwise: [amount(held.get(n), otherwise) for n in (name, *own)]   # noqa: E731
    rate = amount(emits.get("rateOverTime")) if "rateOverTime" in emits else amount(emits.get("rate"))
    out = {"loops": on(system, "looping", "1"), "long": long, "speed": max(num(system.get("simulationSpeed"), 1.0), 0.0), "wait": most_of(amount(system.get("startDelay"))),
           "plays": on(system, "playOnAwake", "1"), "scaled": ("whole", "own", "shape")[scale] if 0 <= scale < 3 else "whole",
           "most": max(whole(first.get("maxNumParticles"), 1000), 1), "life": amount(first.get("startLifetime"), 5.0), "fast": amount(first.get("startSpeed"), 5.0),
           "size": solid(first, "startSize", ("startSizeY", "startSizeZ") if on(first, "size3D") else (), 1.0),
           "turn": solid(first, "startRotationX", ("startRotationY", "startRotation"), 0.0) if on(first, "rotation3D") else [[0.0], [0.0], amount(first.get("startRotation"))],
           "other way": min(max(num(first.get("randomizeRotationDirection")), 0.0), 1.0), "colour": colours(first.get("startColor")),
           "falls": amount(first.get("gravityModifier")), "rate": rate if most_of(rate) > 0 else [0.0], "bursts": bursts(emits, long), "from": shape(system)}
    grows = _part(system, "SizeModule")
    out["grows"] = solid(grows, "curve", ("y", "z") if on(grows, "separateAxes") else (), 1.0) if grows else []
    spins = _part(system, "RotationModule")
    out["spins"] = ([amount(spins.get("x")), amount(spins.get("y"))] if on(spins, "separateAxes") else [[0.0], [0.0]]) + [amount(spins.get("curve"))] if spins else []
    tints = _part(system, "ColorModule")
    out["tints"] = colours(tints.get("gradient")) if tints else None
    v = _part(system, "VelocityModule")
    out["moves"] = {"by": [amount(v.get(k)) for k in "xyz"], "world": on(v, "inWorldSpace"), "times": amount(v.get("speedModifier"), 1.0), "out": amount(v.get("radial")),
                    "round": [amount(v.get("orbital" + k)) for k in "XYZ"], "about": [most_of(amount(v.get("orbitalOffset" + k))) for k in "XYZ"]} if v else None
    f = _part(system, "ForceModule")
    out["pushed"] = {"by": [amount(f.get(k)) for k in "xyz"], "world": on(f, "inWorldSpace")} if f else None
    c = _part(system, "ClampVelocityModule")
    own = [amount(c.get(k), 1.0) for k in "xyz"] if on(c, "separateAxis") else [amount(c.get("magnitude"), 1.0)]
    held = {"speed": max(own, key=most_of), "how much": min(max(num(c.get("dampen")), 0.0), 1.0), "drag": amount(c.get("drag")),
            "by size": on(c, "multiplyDragByParticleSize"), "by speed": on(c, "multiplyDragByParticleVelocity")}
    out["held back"] = held if c and (held["how much"] > 0 or not nothing(held["drag"])) else None
    n = _part(system, "NoiseModule")
    strong = [amount(n.get(k), 1.0) for k in (("strength", "strengthY", "strengthZ") if on(n, "separateAxes") else ("strength",))]
    out["stirred"] = {"by": strong, "fine": max(num(n.get("frequency"), 0.5), 1e-4), "drifts": most_of(amount(n.get("scrollSpeed")))} if n and not all(map(nothing, strong)) else None
    out["sheet"], out["trail"], out["drawn"] = sheet(_part(system, "UVModule")), trail(_part(system, "TrailModule")), look(drawn)
    out["left"] = [said for name, said in _LEFT.items() if said and _part(system, name)]
    if num((emits.get("rateOverDistance") or {}).get("scalar") if isinstance(emits.get("rateOverDistance"), dict) else 0) > 0:
        out["left"].append(_AS_IT_MOVES)
    return out


def sheet(uv: dict) -> dict | None:
    """The pictures in its picture, one after another, when it's a sheet of them."""
    across, down = max(whole(uv.get("tilesX"), 1), 1), max(whole(uv.get("tilesY"), 1), 1)
    if not uv or across * down < 2 or whole(uv.get("mode")) == 1:
        return None
    one, how = whole(uv.get("animationType")) == 1, whole(uv.get("rowMode"), 1)
    return {"across": across, "down": down, "row": (-1 if how == 1 else whole(uv.get("rowIndex"))) if one else None, "over": amount(uv.get("frameOverTime")),
            "first": amount(uv.get("startFrame")), "times": num(uv.get("cycles"), 1.0), "fps": num(uv.get("fps"), 30.0) if whole(uv.get("timeMode")) == 2 else 0.0}


def trail(t: dict) -> dict | None:
    """What each particle leaves behind it; or, joined, the ribbon that goes through them all."""
    if not t:
        return None
    return {"joined": whole(t.get("mode")) == 1, "of": min(max(num(t.get("ratio"), 1.0), 0.0), 1.0), "life": amount(t.get("lifetime"), 1.0), "wide": amount(t.get("widthOverTrail"), 1.0),
            "sized": str(t.get("sizeAffectsWidth", "1")) == "1", "tinted": str(t.get("inheritParticleColor", "1")) == "1", "colour": colours(t.get("colorOverTrail")),
            "over": colours(t.get("colorOverLifetime")), "tiled": whole(t.get("textureMode")) == 1,
            "dies": str(t.get("dieWithParticles", "1")) == "1"}


def look(drawn: dict) -> dict:
    """How a particle is drawn: as a picture (towards you, stretched the way it goes, flat on the ground or upright), or as a mesh."""
    mode, faces = whole(drawn.get("m_RenderMode")), whole(drawn.get("m_RenderAlignment"))
    meshes = [list(m) for m in (_ref(drawn.get(k)) for k in ("m_Mesh", "m_Mesh1", "m_Mesh2", "m_Mesh3")) if m[1]]
    return {"as": {0: "picture", 1: "stretched", 2: "flat", 3: "upright", 4: "mesh"}.get(mode, "nothing"), "faces": {1: "world", 2: "own", 4: "way"}.get(faces, "you"),
            "longer": num(drawn.get("m_LengthScale"), 2.0), "faster": num(drawn.get("m_VelocityScale")), "off": _three(drawn.get("m_Pivot")),
            "flipped": _three(drawn.get("m_Flip")), "mesh": meshes[0] if mode == 4 and meshes else None}


def seen(said: dict) -> bool:
    """Is there anything to see of a system (what read() says of it): does it give anything off by itself, and draw it?"""
    return bool(said["bursts"] or most_of(said["rate"]) > 0) and (said["drawn"]["as"] != "nothing" or said["trail"] is not None)


def gives_off(held: tuple) -> list[int]:
    """The systems that a system's own particles give off as they begin or end, by their numbers. held: a node's (system, drawn)."""
    found = _part(held[0], "SubModule").get("subEmitters")
    return [_ref(e.get("emitter"))[1] for e in found if isinstance(e, dict)] if isinstance(found, list) else []


def meshes(held: tuple) -> list[tuple[str, int]]:
    """The models' meshes a system uses, (GUID, number) each: what its particles are, and what they come from. held: a node's (system, drawn)."""
    system, drawn = held
    s = _part(system, "ShapeModule")
    out = [_ref(drawn.get("m_Mesh"))] if whole(drawn.get("m_RenderMode")) == 4 else []
    return [m for m in [*out, *([_ref(s.get("m_Mesh"))] if whole(s.get("type")) == 6 else [])] if m[0] and m[1]]


# ----------------------------------------------------------------------------- what they look like

_BUILT_IN = "0000000000000000f000000000000000"
_ADDS, _TIMES = {200, 201, 202, 10720}, {205, 206, 10723}   # its own shaders for them that add to what's behind, and that darken it
# VRChat's own, by their GUIDs: they come with its SDK, so they're seldom in a download with what uses them
_VRCHATS = {"9200bec112b65ec4fbbbd33fa89c20f4": "Particle-Add", "8b39b95ac85682040beff730e0cfc77a": "Particle-Alpha",
            "d5b89f0c74ccf5049ba803c14a090378": "Particle-Multiply"}
_SCREENS = ("screenspace", "screenfx", "cancerspace", "distortion", "grabpass")   # in the names of shaders that change what's behind them
_LIT = {45, 46, 210}             # and those that are lit as the rest of the scene is


def _bright(colour) -> list[float]:
    """A material's colour as light. (One that's brighter than white: as a screen shows it, times how bright.)"""
    most = max(1.0, *colour[:3])
    return [c * most for c in as_light(max(c, 0.0) / most for c in colour[:3])]


def dotted() -> dict:
    """Unity's own material for them; or what's shown of one that isn't here."""
    return {"name": "", "main": None, "dot": True, "how": "over", "cutoff": 0.5, "colour": [1.0, 1.0, 1.0, 1.0],
            "glow": [0.0, 0.0, 0.0], "glows": None, "lit": False}


def painted(m: Material, shader: str = "") -> dict:
    """What a particle's material comes to: {"name", "main" (its picture, or None), "dot" (it's Unity's own soft dot), "colour" ([r, g, b, a], as
    light: more than 1 is brighter), "glow" (light that's added to that: [r, g, b]), "glows" (the picture of where, or None), "how" ("add", "times",
    "over", "cut", "solid", or "screen": it changes the whole screen, and isn't something to see), "cutoff", "lit"}. shader: its shader's name, or its
    file's, when that's known."""
    f, said = m.floats, (shader or _VRCHATS.get(m.shader, "")).lower()
    mode, to = whole(f.get("_Mode")), whole(f.get("_DstBlend"), -1)
    own = m.shader == _BUILT_IN
    if any(word in said.replace(" ", "") for word in _SCREENS):
        how = "screen"
    elif own and m.number in _ADDS or not own and "add" in said:
        how = "add"
    elif own and m.number in _TIMES or not own and ("multiply" in said or "modul" in said):
        how = "times"
    elif to == 1 and (mode in (4, 0) or not own) and whole(f.get("_SrcBlend"), 1) != 0 and (whole(f.get("_ZWrite"), 0) == 0 or mode == 4):
        how = "add"
    elif own and m.number in (*_LIT, 211) or "_Mode" in f and (mode or "particle" not in said):
        how = {0: "solid", 1: "cut", 6: "times"}.get(mode, "over")
        if how == "solid" and m.queue >= 2450:
            how = "cut" if m.queue < 2900 else "over"
    else:
        how = "over"
    tint = m.colours.get("_TintColor") if own and m.number not in (*_LIT, 211) or "_Color" not in m.colours else None
    colour = [c * 2 for c in tint] if tint else m.colours.get("_Color") or m.colours.get("_BaseColor") or [1.0, 1.0, 1.0, 1.0]
    light = _bright(colour)
    glow = next((_bright(c) for c in (m.colours.get(n) for n in ("_EmissionColor", "_EmissiveColor")) if c and any(v > 0 for v in c[:3])), None)
    if "_EMISSION" not in m.words and (own or max(light) > 0.02):   # (another shader's own glow, when there'd be nothing but black without it)
        glow = None
    return {"name": m.name, "main": next((m.pictures[n] for n in MAIN if n in m.pictures), None), "dot": False, "how": how, "cutoff": f.get("_Cutoff", 0.5),
            "colour": [*light, min(max(colour[3], 0.0), 1.0)], "glow": glow or [0.0, 0.0, 0.0], "glows": m.pictures.get("_EmissionMap") if glow else None,
            "lit": how in ("solid", "cut") and (m.number in _LIT or not own and "unlit" not in said and "particle" not in said) or own and m.number in _LIT}
