"""Unity's particle systems, without Unity or Blender: what a system comes to, in plain numbers and curves (hoard/particles.py). On
systems made here (tests/blender/sample_prefabs.py); what Blender makes of them is tried in Blender (tests/blender/in_blender.py)."""
from __future__ import annotations

import math
import random
import unittest

from hoard import particles, unitymaterials, unityyaml
from tests.blender import sample_prefabs as sample
from tests.blender.sample_prefabs import rgba, ways
from tests.isolation import IsolatedTestCase


def held(**how) -> tuple[dict, dict]:
    """A system and what draws it, as a prefab's file has them and Hoard keeps them (lean())."""
    data = sample.text(*sample.thing(10, "One", more=sample.particles(12, 10, **how)))
    of = {t.kind: t.fields for t in unityyaml.objects(data.decode())}
    return tuple(particles.lean(kind, of[kind]) for kind in (particles.SYSTEM, particles.RENDERER))


def said(**how) -> dict:
    """What a system comes to."""
    return particles.read(*held(**how))


def key(when, much, comes=0.0, leaves=None) -> dict:
    """A key of one of Unity's curves."""
    return {"time": when, "value": much, "inSlope": comes, "outSlope": comes if leaves is None else leaves}


class Numbers(IsolatedTestCase):
    def test_an_amount(self):
        self.assertEqual(particles.amount(ways(3)), [3])
        self.assertEqual(particles.amount(ways(1, 2)), [1, 2], "between two")
        self.assertEqual(particles.amount(ways(2, 2)), [2], "which are the same")
        self.assertEqual(particles.amount(ways([(0, 0), (1, 4)])), [[(0.0, 0.0), (1.0, 4.0)]])
        self.assertEqual(particles.amount("1.5"), [1.5], "as older ones are written")
        self.assertEqual(particles.amount(None, 7), [7])

    def test_a_curves_bends(self):
        """Straight pieces, as near to Unity's bend as can't be seen; a step stays a step; and what's before the first key and after the last."""
        bend = particles.curve({"m_Curve": [key(0, 0), key(1, 1)]})
        self.assertEqual(len(bend), particles.CUTS + 1)
        for when in (0.1, 0.25, 0.5, 0.8):
            self.assertAlmostEqual(particles.at(bend, when), 3 * when**2 - 2 * when**3, delta=0.02)
        step = particles.curve({"m_Curve": [key(0, 1, 0, "Infinity"), key(0.5, 3)]})
        self.assertEqual([particles.at(step, t) for t in (0, 0.49, 0.51, 1)], [1, 1, 3, 3])
        late = particles.curve({"m_Curve": [key(0.25, 2, 4), key(0.75, 4, 4)]})
        self.assertEqual([particles.at(late, t) for t in (0, 0.25, 0.5, 0.75, 1)], [2, 2, 3, 4, 4])
        self.assertEqual(particles.curve({"m_Curve": [key(0, 2), key(1, 2)]}, 3), 6, "one that's flat is a number")
        self.assertEqual(particles.curve({}, 5), 5, "with no keys")

    def test_what_a_speed_comes_to(self):
        self.assertAlmostEqual(particles.summed(2.0)[-1][1], 2.0)
        self.assertAlmostEqual(particles.at(particles.summed(2.0, 2), 0.5), 0.25, places=3, msg="half of what it is, times the time twice")
        self.assertAlmostEqual(particles.summed([(0.0, 0.0), (1.0, 4.0)])[-1][1], 2.0)

    def test_one_times_another(self):
        self.assertEqual(particles.product([2], [3]), [6])
        self.assertEqual(particles.product([1, 2], [3]), [3, 6])
        both = particles.product([[(0.0, 0.0), (1.0, 1.0)]], [[(0.0, 0.0), (1.0, 1.0)]])[0]
        self.assertAlmostEqual(particles.at(both, 0.5), 0.25)
        self.assertEqual((particles.most_of([1, [(0, 2), (1, 9)]]), particles.nothing([0.0]), particles.nothing([0, 1])), (9, True, False))


class Colours(IsolatedTestCase):
    def test_one_and_two(self):
        one = particles.colours({"minMaxState": 0, "maxColor": {"r": 1, "g": 0.5, "b": 0, "a": 0.25}})
        self.assertEqual(one, {"ends": [[1.0, 0.21404, 0.0, 0.25]], "any": False}, "as light: half as a screen shows it is about a fifth")
        two = particles.colours({"minMaxState": 2, "minColor": {"r": 0, "g": 0, "b": 0, "a": 1}, "maxColor": {"r": 1, "g": 1, "b": 1, "a": 1}})
        self.assertEqual(two["ends"], [[0.0, 0.0, 0.0, 1.0], [1.0, 1.0, 1.0, 1.0]])
        self.assertEqual(particles.colours(None)["ends"], [[1.0] * 4])

    def test_a_run_of_them(self):
        """Its colours and how see-through they are have keys at times of their own."""
        run = {"key0": {"r": 1, "g": 0, "b": 0, "a": 0}, "key1": {"r": 0, "g": 0, "b": 1, "a": 1}, "ctime0": 0, "ctime1": 65535, "atime0": 0, "atime1": 32768,
               "m_NumColorKeys": 2, "m_NumAlphaKeys": 2, "m_Mode": 0}
        got = {k[0]: k[1:] for k in particles.colours({"minMaxState": 1, "maxGradient": run})["ends"][0]}
        self.assertEqual((got[0.0], got[1.0]), ((1.0, 0.0, 0.0, 0.0), (0.0, 0.0, 1.0, 1.0)))
        middle = next(v for t, v in got.items() if abs(t - 0.5) < 1e-3)
        self.assertAlmostEqual(middle[0], 0.21404, delta=0.001, msg="halfway as a screen shows it")
        self.assertAlmostEqual(middle[3], 1.0, delta=0.001)
        steps = particles.colours({"minMaxState": 1, "maxGradient": {**run, "m_Mode": 1}})["ends"][0]
        self.assertEqual({k[1:4] for k in steps}, {(1.0, 0.0, 0.0), (0.0, 0.0, 1.0)}, "nothing between, in one that goes in steps")
        self.assertTrue(particles.colours({"minMaxState": 4, "maxGradient": run})["any"], "each has one from somewhere along it")


class WhatASystemComesTo(IsolatedTestCase):
    def test_a_plain_one(self):
        got = said(rate=10)
        self.assertEqual((got["rate"], got["life"], got["fast"], got["size"], got["most"], got["long"]), ([10], [1], [2], [[0.1]], 1000, 2))
        self.assertEqual((got["loops"], got["plays"], got["wait"], got["speed"], got["scaled"]), (True, True, 0, 1, "own"))
        self.assertEqual((got["from"]["kind"], got["from"]["angle"], got["drawn"]["as"], got["drawn"]["faces"]), ("cone", 0, "picture", "you"))
        self.assertEqual((got["tints"], got["moves"], got["pushed"], got["held back"], got["stirred"], got["sheet"], got["trail"], got["left"], got["bursts"]),
                         (None, None, None, None, None, None, None, [], []))
        self.assertTrue(particles.seen(got))

    def test_whats_switched_off_says_nothing(self):
        off = {n: {"enabled": 0, "x": ways(5), "curve": ways(5)} for n in ("SizeModule", "RotationModule", "VelocityModule", "ForceModule", "SubModule", "CollisionModule")}
        got = said(rate=1, more=off)
        self.assertEqual((got["grows"], got["spins"], got["moves"], got["pushed"], got["left"]), ([], [], None, None, []))

    def test_what_isnt_brought_in_is_said(self):
        got = said(rate=1, more={"CollisionModule": {"enabled": 1}, "LightsModule": {"enabled": 1}, "TriggerModule": {"enabled": 1}})
        self.assertEqual(got["left"], ["collisions", "lights"], "what nobody would see isn't")

    def test_all_at_once(self):
        """Its bursts: one that comes again is a single one, with how many times and how far apart; one after its round never comes."""
        two = said(bursts=[(0.5, 8), (3, 8)])["bursts"]
        self.assertEqual(two, [[0.5, 8, 8, 1, 1, 0.01]])
        again = lambda **how: particles.bursts({"m_Bursts": [{"time": 0, "countCurve": ways(2, 5), "repeatInterval": 0.5, "probability": 0.5, **how}]}, 2.0)   # noqa: E731
        self.assertEqual(again(cycleCount=3), [[0, 2, 5, 0.5, 3, 0.5]])
        self.assertEqual((again(cycleCount=0)[0][4], again(cycleCount=9)[0][4]), (4, 4), "as many as there's room for")
        self.assertEqual(again(countCurve=ways(0)), [])
        self.assertEqual(particles.bursts({"m_Bursts": [{"time": 0, "minCount": 1, "maxCount": 4}]}, 1.0), [[0, 1, 4, 1, 1, 0.01]], "as older ones are written")

    def test_where_they_come_from(self):
        kinds = {0: ("ball", 1), 1: ("ball", 0), 3: ("half ball", 0), 5: ("box", 1), 8: ("cone", 1), 10: ("circle", 1), 12: ("line", 1), 17: ("ring", 1), 99: ("point", 1)}
        for number, (kind, thick) in kinds.items():
            got = said(rate=1, shape={"type": number})["from"]
            self.assertEqual((got["kind"], got["thick"]), (kind, thick), number)
        self.assertEqual(said(rate=1, shape={"enabled": 0})["from"], {"kind": "point"})
        mesh = held(rate=1, shape={"type": 6, "m_Mesh": sample.ref("Kitsu.fbx", 4300000)}, drawn={"m_RenderMode": 4, "m_Mesh": sample.CUBE})
        self.assertEqual(particles.meshes(mesh), [("0000000000000000e000000000000000", 10202), (sample.GUID["Kitsu.fbx"], 4300000)])
        self.assertEqual(particles.read(*mesh)["from"]["mesh"], [sample.GUID["Kitsu.fbx"], 4300000])

    def test_how_theyre_drawn(self):
        for mode, kind in enumerate(("picture", "stretched", "flat", "upright", "mesh", "nothing")):
            self.assertEqual(said(rate=1, drawn={"m_RenderMode": mode})["drawn"]["as"], kind)
        unseen = said(rate=1, drawn={"m_RenderMode": 5})
        self.assertFalse(particles.seen(unseen), "nothing of it is drawn")
        self.assertFalse(particles.seen(said()), "it gives off nothing")
        self.assertTrue(particles.seen(said(rate=1, drawn={"m_RenderMode": 5}, more={"TrailModule": {"enabled": 1}})), "only what's behind each is")

    def test_a_sheet_of_pictures(self):
        got = said(rate=1, more={"UVModule": {"enabled": 1, "tilesX": 4, "tilesY": 2, "animationType": 1, "rowMode": 0, "rowIndex": 1, "cycles": 2}})["sheet"]
        self.assertEqual((got["across"], got["down"], got["row"], got["times"], got["fps"]), (4, 2, 1, 2, 0))
        self.assertIsNone(said(rate=1, more={"UVModule": {"enabled": 1, "tilesX": 1, "tilesY": 1}})["sheet"])

    def test_the_ones_others_give_off(self):
        more = {"SubModule": {"enabled": 1, "subEmitters": [{"emitter": sample.here(77), "type": 2}, "", {"emitter": sample.here(78)}]}}
        self.assertEqual(particles.gives_off(held(rate=1, more=more)), [77, 78])
        self.assertEqual(particles.gives_off(held(rate=1, more={"SubModule": {**more["SubModule"], "enabled": 0}})), [])

    def test_only_what_matters_is_kept(self):
        """The curves a number isn't using are most of what Unity writes."""
        unused = {"minMaxState": 0, "scalar": 3, "minScalar": 1, "maxCurve": {"m_Curve": [key(0, 1)]}, "minCurve": {"m_Curve": [key(0, 1)]}}
        kept, drawn = held(rate=1, first={"startSpeed": unused}, more={"CustomDataModule": {"enabled": 1, "mode0": 5}, "autoRandomSeed": 1}, drawn={"m_SortingOrder": 3})
        self.assertEqual(kept["InitialModule"]["startSpeed"], {"minMaxState": "0", "scalar": "3", "minScalar": "1"})
        self.assertEqual((kept["CustomDataModule"], "autoRandomSeed" in kept, "m_SortingOrder" in drawn), ({"enabled": "1"}, False, False))

    def test_a_damaged_one(self):
        """Whatever a file says in place of anything a system has, it's read, and nothing breaks."""
        system, drawn = held(rate=5, bursts=[(0, 3)], first={"startSpeed": ways([(0, 0), (1, 4)])}, more={
            "SizeModule": {"enabled": 1, "curve": ways([(0, 0), (1, 1)])}, "ColorModule": {"enabled": 1, "gradient": {"minMaxState": 1, "maxGradient": {"key0": {"r": 1}}}},
            "NoiseModule": {"enabled": 1, "strength": ways(1)}, "ClampVelocityModule": {"enabled": 1, "drag": ways(1)}, "UVModule": {"enabled": 1, "tilesX": 2, "tilesY": 2},
            "TrailModule": {"enabled": 1, "lifetime": ways(1)}, "VelocityModule": {"enabled": 1, "x": ways(1)}, "SubModule": {"enabled": 1, "subEmitters": [{"emitter": sample.here(5)}]}})
        dice = random.Random(820)

        def spoiled(value):
            """The same, but for one or two things in it."""
            if dice.random() < 0.04:
                return dice.choice(["", "nan", "1e999", "-1e999", "-5", "junk", {}, [], ["1", {}], {"minMaxState": "1"}, {"minMaxState": "4", "maxGradient": {"m_NumColorKeys": "99"}}])
            return {k: spoiled(v) for k, v in value.items()} if isinstance(value, dict) else [spoiled(v) for v in value] if isinstance(value, list) else value

        def finite(value) -> bool:
            """Is every number in it one that can be counted with?"""
            if isinstance(value, dict):
                return all(map(finite, value.values()))
            return all(map(finite, value)) if isinstance(value, (list, tuple)) else not isinstance(value, float) or math.isfinite(value)
        for _ in range(1500):
            one, other = spoiled(system), spoiled(drawn)
            one, other = (v if isinstance(v, dict) else {} for v in (one, other))
            got = particles.read(one, other)
            self.assertTrue(finite(got), got)
            particles.seen(got), particles.gives_off((one, other)), particles.meshes((one, other))


class WhatTheyLookLike(IsolatedTestCase):
    def of(self, called="", **how) -> dict:
        """What a material made here comes to."""
        return particles.painted(unitymaterials.read(sample.material("One", "skin.png", **how)), called)

    def test_how_it_goes_over_whats_behind(self):
        for number, how in ((200, "add"), (202, "add"), (203, "over"), (205, "times"), (10720, "add"), (10723, "times")):
            self.assertEqual(self.of(number=number)["how"], how, number)
        for mode, how in ((0, "solid"), (1, "cut"), (2, "over"), (3, "over"), (4, "add"), (6, "times")):
            self.assertEqual(self.of(number=211, floats={"_Mode": mode, "_SrcBlend": 1, "_DstBlend": 1 if mode == 4 else 10 if mode else 0})["how"], how, mode)
        theirs = "ab" * 16
        for name, how in (("Mine/Particles Additive", "add"), ("Mine/Multiply", "times"), ("Mine/Particle", "over"), ("Mine/Screen Space Shake", "screen")):
            self.assertEqual(self.of(name, shader=theirs)["how"], how, name)
        self.assertEqual(self.of(shader="9200bec112b65ec4fbbbd33fa89c20f4")["how"], "add", "VRChat's own, by its GUID")

    def test_its_colour_and_light(self):
        self.assertEqual(self.of(number=200, colours={"_TintColor": (0.5, 0.25, 0.125, 0.5)})["colour"][3], 1.0, "twice what it says, as Unity's older ones are")
        bright = self.of(number=211, colours={"_EmissionColor": (2, 0, 0, 1)})
        self.assertEqual(bright["glow"], [0.0, 0.0, 0.0], "its glow is off")
        got = self.of()
        self.assertEqual((got["main"]["guid"], got["dot"], got["lit"]), (sample.GUID["skin.png"], False, True))
        self.assertTrue(particles.dotted()["dot"])


if __name__ == "__main__":
    unittest.main()
