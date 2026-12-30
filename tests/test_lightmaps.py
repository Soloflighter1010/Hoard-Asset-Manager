"""A Unity scene's baked lighting, read without Unity: the binary file Unity keeps it in, and Bakery's script. On scenes made here
(tests/blender/sample_lighting.py)."""
from __future__ import annotations

import random
import unittest
from unittest import mock

from hoard import lightmaps, prefabs, unitybinary
from tests.blender import sample_lighting as sample
from tests.blender.sample_prefabs import GUID, scene
from tests.isolation import IsolatedTestCase
from tests.test_prefabs import Files

LOW, HIGH, WHOLE = (0.5, 0.5, 0.0, 0.0), (0.5, 0.5, 0.5, 0.5), (1.0, 1.0, 0.0, 0.0)


class ABinaryFile(IsolatedTestCase):
    def test_what_one_holds(self):
        for form in (17, 18, 19, 20, 21, 22):
            with self.subTest(form=form):
                file = unitybinary.File(sample.lighting([GUID["Light 0.hdr"], GUID["Light 1.hdr"]], [(-5, 1 << 62, 1, (0.5, 0.25, 0.125, 0))], form))
                self.assertEqual((file.form, file.unity, file.objects, file.outside), (form, "2022.3.22f1", {112000000: 1120}, [GUID["Light 0.hdr"], GUID["Light 1.hdr"]]))
                held = file.read(112000000)
                self.assertEqual((held["m_Name"], held["m_EnlightenSceneMapping"], held["m_LightmapsMode"]), ("LightingData", True, 0))
                self.assertEqual([m["m_Lightmap"] for m in held["m_Lightmaps"]], [{"m_FileID": 1, "m_PathID": 2800000}, {"m_FileID": 2, "m_PathID": 2800000}])
                self.assertEqual(held["m_LightmappedRendererDataIDs"], [{"targetObject": -5, "targetPrefab": 1 << 62}])
                self.assertEqual(held["m_LightmappedRendererData"][0]["lightmapST"], {"x": 0.5, "y": 0.25, "z": 0.125, "w": 0})
                self.assertEqual(file.read(112000000, ("m_LightmapsMode",)), {"m_LightmapsMode": 0}, "or only what's asked for")

    def test_unitys_own_names_are_where_unity_has_them(self):
        """A file names a field by its place in this list: one letter out, and every name after it is wrong."""
        for at, name in ((0, "AABB"), (49, "Array"), (55, "Base"), (76, "bool"), (81, "char"), (106, "data"), (161, "float"), (222, "int")):
            self.assertEqual(unitybinary.COMMON[at:unitybinary.COMMON.index(b"\0", at)].decode(), name)

    def test_one_thats_cut_short_or_wrong_is_refused(self):
        """Never anything but Unreadable, however it's broken, and never long about it."""
        whole = sample.lighting([GUID["Light 0.hdr"]], [(n, 0, 0, LOW) for n in range(1, 9)])

        def read(data):
            """All of it, or that it can't be."""
            try:
                file = unitybinary.File(data)
                return [file.read(n) for n in file.objects]
            except unitybinary.Unreadable:
                return None
        self.assertTrue(read(whole))
        for end in range(0, len(whole), 7):
            self.assertIsNone(read(whole[:end]))
        chance = random.Random(821)
        for _ in range(1500):
            broken = bytearray(whole)
            for _ in range(chance.choice((1, 1, 2, 8))):
                broken[chance.randrange(len(broken))] = chance.choice((0, 1, 127, 128, 255, chance.randrange(256)))
            read(bytes(broken))
        self.assertIsNone(read(b""))
        self.assertIsNone(read(b"%YAML 1.1\n" * 20))

    def test_a_great_many_bytes_dont_count_as_so_many_values(self):
        """What Unity keeps there of its realtime lighting can be tens of megabytes: it's passed by, and what's after what was asked for isn't read."""
        field = sample.field
        shape = field("LightingDataAsset", "Base", field("vector", "m_SystemData", field("Array", "Array", field("int", "size"), field("UInt8", "data"), array=True, aligned=True)),
                      field("int", "m_LightmapsMode"), field("vector", "m_Weights", field("Array", "Array", field("int", "size"), field("float", "data"), array=True)))
        file = unitybinary.File(sample.binary(1120, shape, {"m_SystemData": b"\5" * 3001, "m_LightmapsMode": 7, "m_Weights": [0.5] * 3000}, []))
        with mock.patch.object(unitybinary, "MAX_VALUES", 1000):
            self.assertEqual(file.read(112000000, ("m_LightmapsMode",)), {"m_LightmapsMode": 7})
            self.assertRaises(unitybinary.Unreadable, file.read, 112000000)
        self.assertEqual(file.read(112000000)["m_SystemData"], b"\5" * 3001)


class AScenesLighting(IsolatedTestCase):
    def setUp(self):
        self.files = Files()
        files, metas = sample.scenes(sample.tiny_house(), sample.tiny_posts())
        self.files.files.update(files)
        self.files.metas.update(metas)

    def lit(self, name: str) -> tuple[lightmaps.Baked, dict]:
        """(A scene's baked lighting, {a part's name: (which lightmap, which piece)})."""
        made = prefabs.open_prefab(self.files, GUID[name])
        self.assertEqual((made.missing, made.odd), ({}, []))
        out = lightmaps.baked(made, self.files.data(GUID[name], 1 << 30), self.files.data)
        self.assertEqual(len({n.name for n in out.lit}), len(out.lit))
        return out, {n.name: held for n, held in out.lit.items()}

    def test_unitys_own(self):
        """Each part by its number, in the scene or in a model it uses; not one that isn't lit, nor one that isn't there."""
        out, lit = self.lit("Lit.unity")
        self.assertEqual(out.maps, [GUID["Light 0.hdr"], GUID["Light 1.hdr"]])
        self.assertEqual(lit, {"Wall": (0, LOW), "Gate": (1, WHOLE), "Post": (0, HIGH), "House": (0, WHOLE), "Roof": (1, LOW), "Shelf": (1, WHOLE), "Barn": (1, WHOLE)})
        self.assertFalse(out.missing)

    def test_bakerys(self):
        """By its script in the scene, which counts over Unity's own; a part of a model by the scene's stand-in for it."""
        out, lit = self.lit("Baked.unity")
        self.assertEqual((out.maps, lit), ([GUID["Light 0.hdr"], GUID["Light 1.hdr"]], {"Wall": (0, LOW), "Shed": (1, WHOLE), "House": (1, WHOLE)}))
        del self.files.files[GUID["LightingData.asset"]]
        out, again = self.lit("Baked.unity")
        self.assertEqual((again, out.missing), (lit, False), "which it can do without")

    def test_both_part_by_part(self):
        """A scene lit by Unity, with one thing in it that Bakery lit: the others keep Unity's."""
        path, data = self.files.files[GUID["Baked.unity"]]
        script = next(p for p in data.decode().split("--- ") if p.startswith("!u!114 ")).replace(f"{{fileID: {sample.SHED + 3}}}", f"{{fileID: {sample.STONE + 3}}}")
        path, data = self.files.files[GUID["Lit.unity"]]
        _, unitys = self.lit("Lit.unity")
        self.files.files[GUID["Lit.unity"]] = (path, data + f"--- {script}".encode().replace(b"m_GameObject: {fileID: 60}", f"m_GameObject: {{fileID: {sample.STONE}}}".encode()))
        out, lit = self.lit("Lit.unity")
        named = lambda held: {n: (out.maps[which], where) for n, (which, where) in held.items()}   # noqa: E731
        self.assertEqual({n: at for n, at in named(lit).items() if n != "Stone"}, {n: ([GUID["Light 0.hdr"], GUID["Light 1.hdr"]][which], where) for n, (which, where) in unitys.items()})
        self.assertEqual(named(lit)["Stone"], (GUID["Light 1.hdr"], WHOLE))
        del self.files.files[GUID["LightingData.asset"]]
        self.assertEqual(set(self.lit("Lit.unity")[1]), {"Wall", "Stone"})

    def test_bakerys_in_a_prefab_of_its_own(self):
        """Each of its scripts has lightmaps of its own: the second's begin after the first's."""
        path, data = self.files.files[GUID["Baked.unity"]]
        script = next(p for p in data.decode().split("--- ") if p.startswith("!u!114 "))
        more = script.replace("&63", "&64").replace(GUID["Light 0.hdr"], "a" * 32).replace(f"- {{fileID: {sample.WALL + 3}}}", f"- {{fileID: {sample.SHED + 3}}}", 1)
        more = more.replace(f"- {{fileID: {sample.SHED + 3}}}\n  - {{fileID: 70}}", "- {fileID: 0}\n  - {fileID: 0}")
        self.files.files[GUID["Baked.unity"]] = (path, data + f"--- {more}".encode())
        out, lit = self.lit("Baked.unity")
        self.assertEqual((len(out.maps), out.maps[lit["Shed"][0]], lit["Shed"][1], out.maps[lit["House"][0]]), (3, "a" * 32, LOW, GUID["Light 1.hdr"]))

    def test_one_that_isnt_here(self):
        out, lit = self.lit("Lost.unity")
        self.assertEqual((out.missing, lit), (True, {}))
        self.files.files.update(scene())
        path, data = self.files.files[GUID["Camp.unity"]]
        for more in (b"", b"  m_LightingDataAsset: {fileID: 0}\n", b"  m_LightingDataAsset: {fileID: 20201, guid: 0000000000000000f000000000000000, type: 0}\n"):
            self.files.files[GUID["Camp.unity"]] = (path, data.replace(b"LightmapSettings:\n", b"LightmapSettings:\n" + more))
            out, lit = self.lit("Camp.unity")
            self.assertEqual((out.missing, lit), (False, {}), "one that never had any")

    def test_which_file_a_scene_names_for_it(self):
        """So it can be looked for: not Unity's own, which is none."""
        said = {name: lightmaps.named(self.files.data(GUID[name], 1 << 30)) for name in ("Lit.unity", "Lost.unity", "Baked.unity")}
        self.assertEqual(said, {"Lit.unity": GUID["LightingData.asset"], "Lost.unity": GUID["Lost lighting.asset"], "Baked.unity": GUID["LightingData.asset"]})
        self.assertIsNone(lightmaps.named(b"  m_LightingDataAsset: {fileID: 20201, guid: 0000000000000000f000000000000000, type: 0}\n"))

    def test_one_that_cant_be_read(self):
        path, data = self.files.files[GUID["LightingData.asset"]]
        for broken in (data[:-40], b"\0" * 400, data[:60]):
            self.files.files[GUID["LightingData.asset"]] = (path, broken)
            out, lit = self.lit("Lit.unity")
            self.assertEqual((out.maps, lit, out.missing), ([], {}, True))

    def test_pieces_that_make_no_sense_are_passed_by(self):
        path, _ = self.files.files[GUID["LightingData.asset"]]
        self.files.files[GUID["LightingData.asset"]] = (path, sample.lighting([GUID["Light 0.hdr"]], [
            (sample.WALL + 3, 0, 0, (0.0, 0.5, 0, 0)), (sample.GATE + 3, 0, 1, WHOLE), (sample.POST + 3, 0, 0, (float("nan"), 1, 0, 0)), (sample.STONE + 3, 0, 0, (1e30, 1, 0, 0))]))
        self.assertEqual(self.lit("Lit.unity")[1], {}, "nothing across, a lightmap there isn't, and what isn't a number")

    def test_which_uv_map(self):
        """The second, but the first where they're swapped; none where Unity makes one itself."""
        meta = "ModelImporter:\n  meshes:\n    swapUVChannels: {}\n    generateSecondaryUV: {}\n"
        self.assertEqual([lightmaps.uv_map(m) for m in (meta.format(0, 0), meta.format(1, 0), meta.format(0, 1), meta.format(1, 1), "")], [1, 0, None, None, 1])


if __name__ == "__main__":
    unittest.main()
