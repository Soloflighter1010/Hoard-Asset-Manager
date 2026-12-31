"""How a Unity animator leaves an avatar as it begins, before anyone has touched its menu.

Avatars switch their clothes in an animator: a layer for each, whose states play an animation that turns an object on or
off, moves a shape key, or tells the shader not to draw part of a mesh. What a prefab shows in Blender should be what the
avatar shows in the game, so this reads a controller and its animations, follows each layer from where it begins with
every setting at its default, and says what they set. Nothing is run: a controller is only a list of conditions. Plain
Python, shared with Hoard for Blender.
"""
from __future__ import annotations

import base64
import json
import math
import re
import zlib

from .unityyaml import Thing, Unreadable, num, objects, whole

MAX_CONTROLLER = 32 << 20
MAX_CLIP = 1 << 20               # one longer than this is a dance, not a switch
MAX_STEPS = 60                   # states one layer goes through as it settles
MAX_PASSES = 40                  # of all its layers: some work a value out for others, a little nearer each time
MAX_TREES = 40                   # blend trees inside each other
MAX_PARTS = 200_000              # animations blended for one avatar
_SLOT = re.compile(r"m_Materials\.Array\.data\[(\d{1,3})\]")   # a field of a renderer that names one of its materials
MAX_BETWEEN = 24                 # places along a slider that are looked at, but for its ends
MAX_KEPT = 24 << 20              # of an avatar's animators kept with it, packed: past this they aren't, and its switches are as they were worked out
WRONG = (TypeError, ValueError, AttributeError, KeyError, Unreadable, RecursionError)
CLIP, CONTROLLER, SCRIPT, TREE, STEP, STATE, MACHINE = 74, 91, 114, 206, 1101, 1102, 1107
ENTRY = 1109                     # (the way into a layer, or a part of one)
ANIMATOR = 95                    # (an animation that sets one of the animator's own values)
TRANSFORM = 4                    # (one that moves, turns or sizes a part)
AT, TURN, SIZE, ANGLES = "m_LocalPosition", "m_LocalRotation", "m_LocalScale", "localEulerAnglesRaw"   # what it sets of it, as Unity calls them
PLACES = (("m_PositionCurves", AT, "xyz"), ("m_RotationCurves", TURN, "xyzw"), ("m_ScaleCurves", SIZE, "xyz"), ("m_EulerCurves", ANGLES, "xyz"))
# What VRChat gives an animator of someone standing still, seen by someone else
STILL = {"IsLocal": 0.0, "Upright": 1.0, "Grounded": 1.0, "TrackingType": 3.0, "AvatarVersion": 3.0, "ScaleFactor": 1.0, "ScaleFactorInverse": 1.0,
         "EyeHeightAsMeters": 1.5, "EyeHeightAsPercent": 0.5}


def pointer(value) -> tuple[str, int]:
    """(GUID, number) of what a field names."""
    return (str(value.get("guid") or ""), whole(value.get("fileID"))) if isinstance(value, dict) else ("", 0)


def dicts(value) -> list[dict]:
    """The dicts of a list."""
    return [v for v in value if isinstance(v, dict)] if isinstance(value, list) else []


def turned(x: float, y: float, z: float) -> tuple[float, float, float, float]:
    """Unity's three angles (in degrees: turned by z first, then x, then y) as one turn: a quaternion, x y z w."""
    (sx, cx), (sy, cy), (sz, cz) = ((math.sin(math.radians(a) / 2), math.cos(math.radians(a) / 2)) for a in (x, y, z))
    return cy * sx * cz + sy * cx * sz, sy * cx * cz - cy * sx * sz, cy * cx * sz - sy * sx * cz, cy * cx * cz + sy * sx * sz


class Clip:
    """An animation: curves {(a path, what kind of thing, its field): [(when, what)]}, swaps {(a path, a field): (GUID, number)}, length
    and loops; and turns, the paths of what it turns, and angles, those it turns by angles."""

    def __init__(self, fields: dict):
        self.curves: dict[tuple[str, int, str], list[tuple[float, float]]] = {}
        self.swaps: dict[tuple[str, str], tuple[str, int]] = {}
        for c in dicts(fields.get("m_FloatCurves")):
            held = c.get("curve")
            keys = [(num(k.get("time")), num(k.get("value"))) for k in dicts(held.get("m_Curve") if isinstance(held, dict) else None)]
            if keys:
                self.curves[(text(c.get("path")), whole(c.get("classID")), text(c.get("attribute")))] = keys
        for held_in, field, axes in PLACES:   # (some avatars hide a part by making it nothing; a slider sizes the bones of a body)
            for c in dicts(fields.get(held_in)):
                held = c.get("curve")
                keys = [(num(k.get("time")), k.get("value")) for k in dicts(held.get("m_Curve") if isinstance(held, dict) else None)]
                for axis in axes if keys and all(isinstance(v, dict) for _, v in keys) else "":
                    self.curves.setdefault((text(c.get("path")), TRANSFORM, f"{field}.{axis}"), [(t, num(v.get(axis), 1.0 if held_in == "m_ScaleCurves" else 0.0)) for t, v in keys])
        for c in dicts(fields.get("m_PPtrCurves")):
            keys = dicts(c.get("curve"))
            if keys:
                self.swaps[(text(c.get("path")), text(c.get("attribute")))] = pointer(keys[-1].get("value"))
        self.angles = {path for path, what, field in self.curves if what == TRANSFORM and field.startswith(ANGLES)}
        self.turns = self.angles | {path for path, what, field in self.curves if what == TRANSFORM and field.startswith(TURN)}
        said = fields.get("m_AnimationClipSettings")
        self.loops = isinstance(said, dict) and str(said.get("m_LoopTime")) == "1"
        self.length = max((keys[-1][0] for keys in self.curves.values()), default=0.0)

    def at(self, share: float | None = None) -> dict[tuple[str, int, str], float]:
        """What it sets, that far through it: once it's over, when share is None (or as it begins, for one that goes round). How something's
        turned is always a quaternion's four, TURN, also where the animation has its angles."""
        if share is None:
            return self.quaternions({k: keys[0][1] if self.loops else keys[-1][1] for k, keys in self.curves.items()})
        when, out = min(max(share, 0.0), 1.0) * self.length, {}
        for k, keys in self.curves.items():
            after = next((n for n, (t, _) in enumerate(keys) if t >= when), len(keys) - 1)
            (t0, v0), (t1, v1) = keys[max(after - 1, 0)], keys[after]
            out[k] = v1 if t1 <= t0 or when >= t1 else v0 if when <= t0 else v0 + (v1 - v0) * (when - t0) / (t1 - t0)
        return self.quaternions(out)

    def quaternions(self, out: dict) -> dict:
        """What it sets, with angles as the turn they are: 175 and -170 degrees are near each other, and between them isn't 2."""
        for path in self.angles:
            three = [out.pop((path, TRANSFORM, f"{ANGLES}.{axis}"), 0.0) for axis in "xyz"]
            out.update({(path, TRANSFORM, f"{TURN}.{axis}"): v for axis, v in zip("xyzw", turned(*three))})
        return out


def text(value) -> str:
    """A field's words: an empty one is no words, not None."""
    return "" if value is None or isinstance(value, (dict, list)) else str(value)


class Said:
    """What an animator sets: floats {(a path, what kind of thing, its field): (what it sets, how much of it: 0 to 1, the rest being as
    it was)}, and swaps {(a path, a field): (GUID, number)}."""

    def __init__(self):
        self.floats: dict[tuple[str, int, str], tuple[float, float]] = {}
        self.swaps: dict[tuple[str, str], tuple[str, int]] = {}


class Reader:
    """Reads controllers and animations, each once. data(a GUID, how much at most) is its file, or None."""

    def __init__(self, data, stop=lambda: None):
        self.data, self.stop = data, stop
        self.files: dict[str, dict[int, Thing] | None] = {}
        self.clips: dict[tuple[str, int], Clip | None] = {}

    def things(self, guid: str, limit: int = MAX_CONTROLLER) -> dict[int, Thing]:
        """The objects in a file, by number; none, when it isn't here or isn't text."""
        if guid not in self.files:
            self.stop()
            data = self.data(guid, limit) if guid else None
            try:
                self.files[guid] = {t.id: t for t in objects(data.decode("utf-8", "replace"))} if data and len(data) <= limit else {}
            except Unreadable:
                self.files[guid] = {}
        return self.files[guid]

    def thing(self, guid: str, number: int, kind: int) -> Thing | None:
        """One object of a file, if it's of that kind."""
        found = self.things(guid).get(number)
        return found if found is not None and found.kind == kind else None

    def clip(self, guid: str, number: int) -> Clip | None:
        """An animation."""
        key = (guid, number)
        if key not in self.clips:
            data = self.files.get(guid)
            if data is None:
                self.things(guid, MAX_CLIP)
            thing = self.thing(guid, number, CLIP)
            self.clips[key] = Clip(thing.fields) if thing is not None else None
        return self.clips[key]

    def values(self, guid: str) -> dict[str, float]:
        """{a setting: what it is to begin with}, from an avatar's list of them (VRChat's Expression Parameters)."""
        out = {}
        for thing in self.things(guid).values():
            if thing.kind == SCRIPT:
                out.update({text(p.get("name")): num(p.get("defaultValue")) for p in dicts(thing.fields.get("parameters")) if p.get("name")})
        return out

    def defaults(self, guid: str) -> dict[str, float]:
        """{one of a controller's own values: what it is to begin with}."""
        return dict(_Animator(self, guid, {}).values)

    def begins(self, guid: str, given: dict[str, float]) -> Said:
        """What a controller sets as it begins. given: what its values are, where that isn't what it says itself."""
        return _Animator(self, guid, given).settle()


class _Animator:
    """One controller, as it begins."""

    def __init__(self, reader: Reader, guid: str, given: dict[str, float]):
        self.reader, self.guid, self.instead = reader, guid, {}
        things = reader.things(guid)
        over = next((t for t in things.values() if t.kind == 221), None)
        if over is not None:   # (one that's another with some of its animations changed)
            self.guid = pointer(over.fields.get("m_Controller"))[0]
            self.instead = {pointer(c.get("m_OriginalClip")): pointer(c.get("m_OverrideClip")) for c in dicts(over.fields.get("m_Clips"))
                            if pointer(c.get("m_OverrideClip"))[1]}   # (one with none in its place plays as it was)
            things = reader.things(self.guid)
        self.top = next((t.fields for t in things.values() if t.kind == CONTROLLER), {})
        self.values, self.parts, self.trees = {}, 0, {}
        for p in dicts(self.top.get("m_AnimatorParameters")):
            kind = whole(p.get("m_Type"))
            self.values[text(p.get("m_Name"))] = num(p.get({1: "m_DefaultFloat", 3: "m_DefaultInt"}.get(kind, "m_DefaultBool"))) if kind != 9 else 0.0
        self.values.update({k: v for k, v in {**STILL, **given}.items() if k in self.values})

    def settle(self) -> Said:
        """Every layer from where it begins, until none changes what another waits for."""
        out = Said()
        layers = [(n, layer) for n, layer in enumerate(dicts(self.top.get("m_AnimatorLayers")))
                  if (n == 0 or num(layer.get("m_DefaultWeight")) > 0) and whole(layer.get("m_SyncedLayerIndex"), -1) < 0]
        for _ in range(MAX_PASSES):
            self.reader.stop()
            before, out = dict(self.values), Said()
            for _n, layer in layers:
                self.layer(layer, out)
            for (path, kind, field), (value, share) in out.floats.items():
                if kind == ANIMATOR and not path and field in self.values:
                    self.values[field] = value + (1 - share) * before.get(field, 0.0)
            if self.parts > MAX_PARTS or all(abs(before[k] - v) < 1e-3 for k, v in self.values.items()):
                break
        return out

    def find(self, ref, kind: int) -> Thing | None:
        """What a field of the controller names, in its own file."""
        guid, number = pointer(ref)
        return self.reader.thing(guid or self.guid, number, kind) if number else None

    # ------------------------------------------------------------------ one layer

    def layer(self, layer: dict, out: Said) -> None:
        """From its first state to the one it stays in."""
        machine = self.find(layer.get("m_StateMachine"), MACHINE)
        if machine is None:
            return
        anywhere = dicts(machine.fields.get("m_AnyStateTransitions"))
        state, went, kept = self.enter(machine), set(), Said()
        for _ in range(MAX_STEPS):
            if state is None:
                break
            again = state.id in went   # (round and round: a blink, say. It's as where that begins has it)
            went.add(state.id)
            f = state.fields
            if str(f.get("m_WriteDefaultValues", "1")) != "0":
                kept = Said()   # (what the states before it set is put back)
            share = self.values.get(text(f.get("m_TimeParameter"))) if str(f.get("m_TimeParameterActive")) == "1" else None
            said = self.motion(f.get("m_Motion"), share)
            kept.floats.update(said.floats)
            kept.swaps.update(said.swaps)
            if again:
                break
            self.behaves(f.get("m_StateMachineBehaviours"))
            state = self.next(machine, state, anywhere)
        out.floats.update(kept.floats)
        out.swaps.update(kept.swaps)

    def enter(self, machine: Thing, deep: int = 0) -> Thing | None:
        """The state a layer, or a part of one, begins in."""
        for t in dicts(machine.fields.get("m_EntryTransitions")):
            step = self.find(t, ENTRY)
            if step is not None and self.holds(step.fields, True):
                return self.arrive(step.fields, machine, deep)
        return self.find(machine.fields.get("m_DefaultState"), STATE)

    def arrive(self, step: dict, machine: Thing, deep: int = 0) -> Thing | None:
        """The state a transition leads to."""
        state = self.find(step.get("m_DstState"), STATE)
        if state is not None:
            return state
        inner = self.find(step.get("m_DstStateMachine"), MACHINE)
        if inner is not None and deep < 20:
            return self.enter(inner, deep + 1)
        return self.enter(machine, deep + 1) if str(step.get("m_IsExit")) == "1" and deep < 20 else None

    def next(self, machine: Thing, state: Thing, anywhere: list[dict]) -> Thing | None:
        """The state it goes on to, or None when it stays."""
        for t in (*anywhere, *dicts(state.fields.get("m_Transitions"))):
            step = self.find(t, STEP)
            if step is None or str(step.fields.get("m_Mute")) == "1" or not self.holds(step.fields, str(step.fields.get("m_HasExitTime")) == "1"):
                continue
            to = self.arrive(step.fields, machine)
            if to is not None and (to is not state):
                return to
        return None

    def holds(self, step: dict, alone: bool) -> bool:
        """Are all of a transition's conditions so? One with none is taken only in its own time (alone)."""
        conditions = dicts(step.get("m_Conditions"))
        for c in conditions:
            value, than = self.values.get(text(c.get("m_ConditionEvent"))), num(c.get("m_EventTreshold"))
            if value is None:
                return False
            if not {1: value != 0, 2: value == 0, 3: value > than, 4: value < than, 6: value == than, 7: value != than}.get(whole(c.get("m_ConditionMode")), False):
                return False
        return bool(conditions) or alone

    def behaves(self, held) -> None:
        """VRChat's Parameter Driver, on a state: the values it sets as the state begins."""
        for b in dicts(held):
            thing = self.find(b, SCRIPT)
            if thing is None or "localOnly" not in thing.fields:
                continue
            for p in dicts(thing.fields.get("parameters")):
                name = text(p.get("name"))
                if name not in self.values:
                    continue
                if whole(p.get("type")) == 0:
                    self.values[name] = num(p.get("value"))
                elif whole(p.get("type")) == 3 and text(p.get("source")) in self.values:
                    self.values[name] = self.values[text(p.get("source"))]

    # ------------------------------------------------------------------ what a state plays

    def motion(self, ref, share: float | None) -> Said:
        """What an animation, or a tree of them, sets."""
        out = Said()
        sums: dict[tuple, list[float]] = {}
        swaps: dict[tuple, tuple[float, tuple]] = {}
        self.blend(ref, 1.0, share, sums, swaps, 0)
        out.floats = {k: (value, min(max(weight, 0.0), 1.0)) for k, (value, weight) in sums.items()}
        out.swaps = {k: to for k, (weight, to) in swaps.items() if weight >= 0.5}
        return out

    def blend(self, ref, weight: float, share: float | None, sums: dict, swaps: dict, deep: int) -> None:
        """Add what this much of an animation or a tree sets."""
        self.parts += 1
        if weight <= 1e-4 or deep > MAX_TREES or self.parts > MAX_PARTS:
            return
        guid, number = pointer(ref)
        guid, number = self.instead.get((guid, number), (guid, number))
        if not number:
            return
        tree = self.reader.thing(guid or self.guid, number, TREE)
        if tree is not None:
            for child, part in self.shares(tree.fields):
                self.blend({**child, "guid": child.get("guid") or guid}, weight * part, share, sums, swaps, deep + 1)
            return
        clip = self.reader.clip(guid or self.guid, number)
        if clip is None:
            return
        said = clip.at(share)
        for path in clip.turns:   # (a turn is the same one with all its signs changed: as what it's added to has them)
            four = [(path, TRANSFORM, f"{TURN}.{axis}") for axis in "xyzw"]
            if sum(said.get(k, 0.0) * sums.get(k, (0.0,))[0] for k in four) < 0:
                said.update({k: -said[k] for k in four if k in said})
        for k, value in said.items():
            held = sums.setdefault(k, [0.0, 0.0])
            held[0] += value * weight
            held[1] += weight
        for k, to in clip.swaps.items():
            if k not in swaps or swaps[k][0] < weight:
                swaps[k] = (weight, to)

    def shares(self, tree: dict) -> list[tuple[dict, float]]:
        """[(one of a tree's animations, how much of it)]."""
        children = [(c, c.get("m_Motion")) for c in dicts(tree.get("m_Childs"))]
        children = [(c, m) for c, m in children if isinstance(m, dict)]
        if not children:
            return []
        kind = whole(tree.get("m_BlendType"))
        x, y = self.values.get(text(tree.get("m_BlendParameter")), 0.0), self.values.get(text(tree.get("m_BlendParameterY")), 0.0)
        if kind == 4:   # each by a value of its own
            out = [(m, max(self.values.get(text(c.get("m_DirectBlendParameter")), 0.0), 0.0)) for c, m in children]
            total = sum(w for _, w in out)
            return [(m, w / total) for m, w in out] if str(tree.get("m_NormalizedBlendValues")) == "1" and total > 0 else out
        if kind == 0:   # between the two either side of a value
            line = sorted(((num(c.get("m_Threshold")), n) for n, (c, _m) in enumerate(children)))
            if x <= line[0][0]:
                return [(children[line[0][1]][1], 1.0)]
            for (low, a), (high, b) in zip(line, line[1:]):
                if x <= high:
                    part = (x - low) / (high - low) if high > low else 1.0
                    return [(children[a][1], 1 - part), (children[b][1], part)]
            return [(children[line[-1][1]][1], 1.0)]
        # by two values: the one that's there, or those near by, the nearest the most
        spots = []
        for c, m in children:
            at = c.get("m_Position") if isinstance(c.get("m_Position"), dict) else {}
            spots.append(((num(at.get("x")) - x) ** 2 + (num(at.get("y")) - y) ** 2, m))
        near = min(spots, key=lambda s: s[0])
        if near[0] < 1e-6:
            return [(near[1], 1.0)]
        parts = [(m, 1 / d) for d, m in spots]
        total = sum(w for _, w in parts)
        return [(m, w / total) for m, w in parts]


def sized(node, axis: str, value: float, share: float, sizes: dict, shows: dict, size=(1.0, 1.0, 1.0)) -> None:
    """An animation that sizes a part (sizes: {a part: how big, across, up and along}; size: how big it is to begin with): one made nothing
    is as good as hidden, and one made something again shows."""
    was = sizes.get(node, size)
    held = sizes[node] = list(was)
    held["xyz".index(axis)] = value + (1 - share) * held["xyz".index(axis)]
    nothing = lambda size: all(abs(v) < 1e-4 for v in size)   # noqa: E731
    if nothing(held):
        shows[node] = False
    elif nothing(was):
        shows[node] = True


class Live:
    """An avatar's animators, kept with it so they can settle again with its settings changed: what its menu's toggles and sliders do,
    together, as in VRChat. files ({a GUID: its text}: the controllers and every animation they play), fx ([(a controller's GUID, its own
    settings, whose: 0 for the avatar's, or which VRCFury component's)]) and shared ({whose: the settings it shares with the avatar's own})."""

    def __init__(self, files: dict[str, bytes], fx: list[tuple[str, dict, int]], shared: dict[int, set[str]], data=None, stop=lambda: None):
        """data(a GUID, how much at most), when the files aren't all here yet: what it gives is kept in files."""
        self.files, self.fx, self.shared = files, fx, shared
        self.settled: dict[tuple, Said] = {}   # {(which of them, its settings): what it sets}
        self.known: dict[str, set[str]] = {}    # {a controller's GUID: the settings it has}
        self.asked: dict[str, dict[str, set[float]]] = {}   # {a controller's GUID: what asks() found}
        self.more: dict = {}                    # (what's kept with it: numbers and words only)
        self.plays: list[set[tuple[str, int]]] = []   # for each of fx: the animations everything() found it can play

        def read(guid: str, limit: int) -> bytes | None:
            """A file, read once."""
            if guid not in files and data is not None:
                got = data(guid, limit)
                if got is not None:
                    files[guid] = got
            found = files.get(guid)
            return found if found is not None and len(found) <= limit else None
        self.reader = Reader(read, stop)

    def set(self, state: dict[int, dict[str, float]], param: str, value: float, whose: int) -> None:
        """Change one setting, as the menu of whose does: its own, or the avatar's when it shares it."""
        state.setdefault(self.place(param, whose), {})[param] = value

    def place(self, param: str, whose: int) -> int:
        """Whose a setting of one of them really is: the avatar's (0), when it's one it shares."""
        mine = self.shared.get(whose, set())
        return 0 if not whose or "*" in mine or param in mine else whose

    def given(self, state: dict[int, dict[str, float]], own: dict[str, float], whose: int) -> dict[str, float]:
        """What the settings of one of its animators are: own as it begins, the avatar's where it shares them, and those only it has."""
        return {**own, **{k: v for k, v in state.get(0, {}).items() if not self.place(k, whose)}, **(state.get(whose, {}) if whose else {})}

    def has(self, guid: str, state: dict[int, dict[str, float]], own: dict[str, float], whose: int) -> dict[str, float]:
        """The same, of only those a controller has: one it hasn't can't change what it does, nor make it settle again."""
        if guid not in self.known:
            self.known[guid] = set(self.defaults(guid))
        shared, mine, out = state.get(0, {}), state.get(whose, {}) if whose else {}, {}
        for k in self.known[guid]:
            if k in mine:
                out[k] = mine[k]
            elif k in shared and not self.place(k, whose):
                out[k] = shared[k]
            elif k in own:
                out[k] = own[k]
        return out

    def value(self, state: dict[int, dict[str, float]], param: str, whose: int) -> float:
        """What one setting is."""
        where = self.place(param, whose)
        if param in state.get(where, {}):
            return state[where][param]
        held = [own for _guid, own, w in self.fx if w == whose and param in own]
        if held:
            return held[0][param]
        return next((v for guid, _own, w in self.fx if w == whose for k, v in self.defaults(guid).items() if k == param), 0.0)

    def defaults(self, guid: str) -> dict[str, float]:
        """A controller's own values to begin with."""
        try:
            return self.reader.defaults(guid)
        except WRONG:
            return {}

    def said(self, state: dict[int, dict[str, float]]) -> list[Said]:
        """What each of the animators sets, with the settings as state has them ({whose: {a setting: its value}})."""
        out = []
        for n, (guid, own, whose) in enumerate(self.fx):
            self.reader.stop()
            given = self.has(guid, state, own, whose)
            seen = (n, tuple(sorted(given.items())))
            if seen not in self.settled:   # (one whose settings haven't changed settles as it did)
                if len(self.settled) > 1024:
                    self.settled.clear()
                try:
                    self.settled[seen] = self.reader.begins(guid, given)
                except WRONG:
                    self.settled[seen] = Said()
            out.append(self.settled[seen])
        return out

    def seen(self, state: dict, where, shown=lambda show: True, key=lambda part, name: 0.0, size=lambda show: (1.0, 1.0, 1.0),
             props: dict | None = None, swaps: dict | None = None, setting=lambda part, name: 0.0) -> tuple[dict, dict]:
        """({what's shown: whether}, {(what has a shape key, its name): 0 to 100}), with the settings as state has them. where(which of the
        animators, a path) is (what a path's object is, to show; to set shape keys on), either None. shown, key, size and setting (of its
        materials): how each is with no animator (for what's set by part). props, when given, gets what they tell its materials: {(what has a mesh, a property): value};
        and swaps the materials they put on it: {(what has a mesh, which of its materials): (a GUID, a number)}."""
        seen, keyed, sizes = {}, {}, {}
        for n, said in enumerate(self.said(state)):
            for (path, what, field), (value, share) in said.floats.items():
                show, part = where(n, path)
                if field == "m_IsActive" and show is not None:
                    seen[show] = value + (1 - share) * seen.get(show, shown(show)) >= 0.5
                elif field.startswith("m_LocalScale.") and what == TRANSFORM and show is not None:
                    sized(show, field[-1], value, share, sizes, seen, size(show))
                elif field.startswith("blendShape.") and part is not None:
                    name = field[11:]
                    keyed[(part, name)] = value + (1 - share) * keyed.get((part, name), key(part, name))
                elif field.startswith("material.") and part is not None and props is not None:
                    props[(part, field[9:])] = value + (1 - share) * props.get((part, field[9:]), setting(part, field[9:]))
            for (path, field), to in said.swaps.items() if swaps is not None else ():
                _show, part = where(n, path)
                slot = _SLOT.fullmatch(field)
                if part is not None and slot and to[0]:
                    swaps[(part, int(slot[1]))] = to
        return seen, keyed

    def moved(self, state: dict, which, stands) -> dict:
        """{what they move, turn or size: [where it is, how it's turned (x y z w), how big it is]}, in what it's in, with the settings as state
        has them. which(which of the animators, a path, AT or TURN or SIZE) is what that is, or None when it's not to be; stands(it): the same
        as it is with no animator."""
        out: dict = {}
        for n, said in enumerate(self.said(state)):
            mine: dict[tuple[str, str], dict[str, tuple[float, float]]] = {}
            for (path, what, field), told in said.floats.items():
                kind, _, axis = field.partition(".")
                if what == TRANSFORM and kind in (AT, TURN, SIZE) and axis in tuple("xyzw" if kind == TURN else "xyz"):
                    mine.setdefault((path, kind), {})[axis] = told
            for (path, kind), axes in mine.items():
                it = which(n, path, kind)
                if it is None:
                    continue
                if it not in out:
                    out[it] = [list(v) for v in stands(it)]
                held = out[it][(AT, TURN, SIZE).index(kind)]
                way = -1 if kind == TURN and sum(value * held["xyzw".index(axis)] for axis, (value, _) in axes.items()) < 0 else 1
                for axis, (value, share) in axes.items():
                    held["xyzw".index(axis)] = value * way + (1 - share) * held["xyzw".index(axis)]
        for held in out.values():
            long = math.sqrt(sum(v * v for v in held[1]))
            held[1] = [v / long for v in held[1]] if long > 1e-6 else [0.0, 0.0, 0.0, 1.0]
        return out

    def between(self, param: str, whose: int, low: float) -> list[float]:
        """Where a slider can do something else than at its ends (low and 1): at each value its animators ask it for, and half way from one to
        the next. Nowhere for most of them, that go evenly from one end to the other."""
        at = {v for guid, _own, w in self.fx if self.place(param, w) == self.place(param, whose) for v in self.asks(guid).get(param, ())}
        inside = {round(v, 4) for v in at if low < v < 1 and abs(v) > 1e-4}
        if not inside:
            return []
        line = sorted({low, 0.0, *inside, 1.0})
        out = sorted({*inside, *((a + b) / 2 for a, b in zip(line, line[1:]))})
        return out if len(out) <= MAX_BETWEEN else [out[n * len(out) // MAX_BETWEEN] for n in range(MAX_BETWEEN)]

    def asks(self, guid: str) -> dict[str, set[float]]:
        """{one of a controller's settings: the values at which it does another thing}: read once."""
        if guid in self.asked:
            return self.asked[guid]
        out: dict[str, set[float]] = {}
        self.asked[guid] = out
        self.reader.stop()
        try:
            animator = _Animator(self.reader, guid, {})
        except WRONG:
            return out
        for thing in list(self.reader.things(animator.guid).values()):
            f = thing.fields
            if thing.kind in (STEP, ENTRY):
                for c in dicts(f.get("m_Conditions")):
                    if whole(c.get("m_ConditionMode")) > 2:   # (more or less than, or just that)
                        out.setdefault(text(c.get("m_ConditionEvent")), set()).add(num(c.get("m_EventTreshold")))
            elif thing.kind == TREE and whole(f.get("m_BlendType")) == 0:
                out.setdefault(text(f.get("m_BlendParameter")), set()).update(num(c.get("m_Threshold")) for c in dicts(f.get("m_Childs")))
            elif thing.kind == TREE and whole(f.get("m_BlendType")) != 4:
                spots = [c["m_Position"] for c in dicts(f.get("m_Childs")) if isinstance(c.get("m_Position"), dict)]
                for axis, by in (("x", "m_BlendParameter"), ("y", "m_BlendParameterY")):
                    out.setdefault(text(f.get(by)), set()).update(num(s.get(axis)) for s in spots)
            elif thing.kind == STATE and str(f.get("m_TimeParameterActive")) == "1":   # (as far through an animation as it is)
                g, number = pointer(f.get("m_Motion"))
                g, number = animator.instead.get((g, number), (g, number))
                clip = self.reader.clip(g or animator.guid, number) if number else None
                if clip is not None and clip.length > 0:
                    out.setdefault(text(f.get("m_TimeParameter")), set()).update(t / clip.length for keys in clip.curves.values() for t, _ in keys)
        return out

    def played(self, n: int | None = None) -> list[Clip]:
        """The animations that were read: all of them, or those the nth of its animators can play (once everything() has been)."""
        each = self.reader.clips.items() if n is None else ((k, self.reader.clips.get(k)) for k in self.plays[n])
        return [clip for _, clip in each if clip is not None]

    def worn(self, n: int | None = None) -> set[tuple[str, str, tuple[str, int]]]:
        """Every material those animations put on something: {(its path, the field, (a GUID, a number))}."""
        return {(path, field, to) for clip in self.played(n) for (path, field), to in clip.swaps.items() if to[0]}

    def paths(self, n: int | None = None) -> set[str]:
        """Every path those animations name."""
        return {path for path, _what, _field in self.curves(n)} | {path for path, _field, _to in self.worn(n)}

    def curves(self, n: int | None = None) -> set[tuple[str, int, str]]:
        """Every (path, what kind of thing, field) those animations set."""
        return {curve for clip in self.played(n) for curve in clip.curves}

    def everything(self) -> None:
        """Read every animation the controllers can play, whatever their settings: so all of them are kept."""
        self.plays = [set() for _ in self.fx]
        for (guid, _own, _whose), plays in zip(self.fx, self.plays):
            self.reader.stop()
            try:
                animator = _Animator(self.reader, guid, {})
            except WRONG:
                continue
            found = [ref for ref in animator.instead.values()]
            for thing in list(self.reader.things(animator.guid).values()):
                motions = [thing.fields.get("m_Motion")] if thing.kind == STATE else [c.get("m_Motion") for c in dicts(thing.fields.get("m_Childs"))] \
                    if thing.kind == TREE else []
                for ref in motions:
                    g, number = pointer(ref)
                    g, number = animator.instead.get((g, number), (g, number))
                    if number and self.reader.thing(g or animator.guid, number, TREE) is None:
                        found.append((g or animator.guid, number))
            for ref in found:
                if self.reader.clip(*ref) is not None:
                    plays.add(ref)

    def used(self) -> dict[str, bytes]:
        """The files that were read: all it needs."""
        return {g: self.files[g] for g, held in self.reader.files.items() if held and g in self.files}

    def pack(self) -> str:
        """All of it as text, small, to keep, with more ({anything that goes with it}): or "" when that's more than MAX_KEPT."""
        said = {"files": {g: base64.b64encode(data).decode() for g, data in self.used().items()},
                "fx": [[g, own, whose] for g, own, whose in self.fx], "shared": {str(k): sorted(v) for k, v in self.shared.items()}, "more": self.more}
        held = json.dumps(said).encode()
        if len(held) > MAX_KEPT * 8:   # (unpack() reads no more)
            return ""
        out = base64.b64encode(zlib.compress(held, 9)).decode()
        return out if len(out) <= MAX_KEPT else ""

    @classmethod
    def unpack(cls, text: str) -> Live | None:
        """What pack() kept, or None for what isn't."""
        try:
            unpacker = zlib.decompressobj()
            said = json.loads(unpacker.decompress(base64.b64decode(text.encode()), MAX_KEPT * 8))
            if unpacker.unconsumed_tail:
                return None
            files = {str(g): base64.b64decode(str(data).encode()) for g, data in said["files"].items()}
            fx = [(str(g), {str(k): float(v) for k, v in own.items()}, int(whose)) for g, own, whose in said["fx"]]
            out = cls(files, fx, {int(k): {str(p) for p in v} for k, v in said["shared"].items()})
            out.more = said["more"] if isinstance(said.get("more"), dict) else {}
            return out
        except (ValueError, TypeError, KeyError, AttributeError, zlib.error, RecursionError):
            return None
