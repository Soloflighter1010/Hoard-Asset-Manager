"""Hoard for Blender (blender/hoard_for_blender, issue #673): the parts that need no Blender, checked against a library
sealed by Hoard's own code, and how it's built. scripts/try_blender.py tries all of it in real Blenders
(.github/workflows/blender.yml)."""
import ast
import importlib
import json
import os
import re
import shutil
import sys
import tempfile
import types
import unittest
import zipfile
from tests.isolation import IsolatedTestCase
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import build_blender  # noqa: E402
from hoard import particles, safety  # noqa: E402
from hoard.unitymaterials import as_light  # noqa: E402
from tests.blender import sample_library as sample  # noqa: E402
from tests.blender import sample_pictures as pics  # noqa: E402

SOURCE = build_blender.SOURCE
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40


class Built(IsolatedTestCase):
    """The add-on as it's released, unpacked, with its Blender-free parts imported."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        top = Path(cls.tmp.name)
        cls.zip = build_blender.build(top / "out")
        with zipfile.ZipFile(cls.zip) as zf:
            zf.extractall(top / "installed")
        package = types.ModuleType("hoard_blender_test")
        package.__path__ = [str(top / "installed" / build_blender.NAME)]
        with mock.patch.dict(sys.modules, {"hoard_blender_test": package}):
            for name in ("library", "contents", "pictures", "unity", "credits", "unpacking", "memory", "fitters"):
                setattr(cls, name, importlib.import_module(f"hoard_blender_test.{name}"))
        models = top / "models"
        (models / "textures").mkdir(parents=True)
        for f in ("avatar.fbx", "hoodie.fbx", "hat.obj", "hat.mtl", "hat.gltf", "hat.bin", "hat.stl", "hat.ply", "hat.usdc", "hat.abc", "hat.glb", "hat.blend",
                  "body.png", "hair.png", "body_n.png", "cloth.png", "textures/felt.png"):
            (models / f).write_bytes(PNG + f.encode() if f.endswith("png") else b"mtllib hat.mtl\nf 1 2 3\n" if f.endswith("obj") else f.encode() * 9)
        cls.models = models

    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())) if hasattr(self, "enterContext") else Path(self._folder())
        self._env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(self.home / "data")})
        self._env.start()
        self.addCleanup(self._env.stop)
        self._key = mock.patch.object(safety, "_integrity_key", None)
        self._key.start()
        self.addCleanup(self._key.stop)
        (self.home / "data").mkdir()
        # (Hoard's own code keeps its folder from when it was imported: sealing needs this one)
        with mock.patch.object(safety, "data_dir", lambda: self.home / "data"):
            self.root = sample.make(self.models, self.home)

    def _folder(self) -> str:
        """A folder of the test's own (Python 3.10, which has no enterContext)."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return tmp.name

    def reseal(self, change):
        """The catalog with something changed, sealed again by Hoard."""
        doc = json.loads((self.root / "catalog.json").read_text("utf-8"))
        doc.pop("integrity")
        change(doc)
        with mock.patch.object(safety, "data_dir", lambda: self.home / "data"):
            (self.root / "catalog.json").write_text(json.dumps(safety.seal(doc)), "utf-8")
        return self.library.load()


def everything(folder: Path) -> dict:
    """What's in a folder, and when each was changed."""
    return {p.relative_to(folder).as_posix(): (p.stat().st_mtime_ns, p.stat().st_size) for p in folder.rglob("*")}


AVATARS = [f"{name}.prefab" for name in ("All unpacked", "Breath", "Busy", "Fitted", "Held", "Kitsu", "Lively", "Mine again", "Mine", "Plain", "Posed", "Unpacked")]   # of the sample's


class WhichPrefabsAreAvatars(Built):
    """What a prefab says of being one (unity.avatar)."""

    def setUp(self):
        super().setUp()
        self.unity = self.contents.unity

    def test_what_each_says(self):
        head, a, b = b"%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n", "a" * 32, "b" * 32
        script = b"--- !u!114 &5\nMonoBehaviour:\n  m_Script: {fileID: 542108242, guid: 67cc4cb7839cd3741b63733d5adf0442, type: 3}\n"
        inside = "--- !u!1001 &{}\nPrefabInstance:\n  m_Modification:\n    m_TransformParent: {{fileID: {}}}\n  m_SourcePrefab: {{fileID: 100100000, guid: {}, type: 3}}\n"
        self.assertIs(self.unity.avatar(head + script), True)
        self.assertEqual(self.unity.avatar(head + inside.format(1, 77, a).encode() + inside.format(2, 0, b).encode()), b, "a variant: the one at its top")
        self.assertIs(self.unity.avatar(head + inside.format(1, 77, a).encode()), False, "one that only has another in it")
        other = script.replace(b"542108242", b"-340790334")   # (its menu's, in the same file of VRChat's)
        self.assertIs(self.unity.avatar(head + other), False)
        self.assertIs(self.unity.avatar(b"\x00" + script), False, "one that isn't kept as text")

    def test_variants_of_variants(self):
        self.assertEqual(self.unity.avatars({"base": True, "one": "base", "two": "one", "hat": "cube", "round": "again", "again": "round"}), {"base", "one", "two"})


class YourUnityProjects(Built):
    """Hoard's Projects, in Blender (issue #774)."""

    def setUp(self):
        super().setUp()
        self.mine = self.home / "Unity" / "My Avatar"
        self.lib = self.library.load()

    def test_the_ones_hoard_has(self):
        [p] = self.lib.projects
        self.assertEqual((p.name, p.creator, p.location, self.lib.folder(p), self.lib.by_key[p.key]), ("My Avatar", "Unity 2022.3.22f1", str(self.mine), self.mine, p))
        self.assertNotIn(p, self.lib.products, "not among your products")
        self.assertNotIn(str(self.mine), p.key)
        self.assertEqual((self.library.matching_projects(self.lib, "avatar MY"), self.library.matching_projects(self.lib, "hat")), ([p], []))

    def test_the_avatars_among_its_prefabs(self):
        """Issue #819: a prefab with VRChat's avatar descriptor, and one made from such a prefab, in a list of their own."""
        [p] = self.lib.projects
        held = self.contents.look_in_project(self.lib, p)
        mine = sorted(i.name for i in held.of("AVATAR"))
        self.assertEqual(mine, AVATARS)
        self.assertEqual([n for n in ("Jacket.prefab", "Hat.prefab", "Cape alone.prefab") if n in {i.name for i in held.of("PREFAB")}],
                         ["Jacket.prefab", "Hat.prefab", "Cape alone.prefab"], "not what goes on one")
        package = self.contents.look(self.lib, self.lib.by_key["Booth/Prefab Maker/Whole Avatar"])
        self.assertEqual(sorted(i.name for i in package.of("AVATAR")), AVATARS, "nor what's in a package")
        self.assertEqual([i.kind for i in package.items][:len(AVATARS)], ["AVATAR"] * len(AVATARS), "first of all")

    def test_as_hoard_itself_writes_them(self):
        from hoard.vpm import listing
        other, gone = self.home / "Unity" / "World", self.home / "Unity" / "Gone"
        for part in ("Assets", "ProjectSettings"):
            (other / part).mkdir(parents=True)
        (self.home / "data" / "project-pictures").mkdir()
        (self.home / "data" / "project-pictures" / "0123456789abcdef.png").write_bytes(PNG)
        (self.home / "data" / "project-scenes").mkdir()
        scene = self.home / "data" / "project-scenes" / "fedcba9876543210.jpg"
        scene.write_bytes(b"\xff\xd8\xff")
        third = shutil.copytree(self.mine, self.home / "Unity" / "Third")
        fourth = shutil.copytree(self.mine, self.home / "Unity" / "Fourth")
        found = [{"name": p.name, "path": str(p), "unity": "2022.3.22f1", "picture": picture, "opened": 5, "exists": p.is_dir(), "tags": ["mine"],
                  "scene": "fedcba9876543210-17.jpg", "scene_private": p == fourth}
                 for p, picture in ((other, "0123456789abcdef.png"), (gone, None), (self.mine, "../secret.png"), (third, None), (fourth, None))]
        with mock.patch.object(safety, "data_dir", lambda: self.home / "data"):
            listing.share(found)
            file = self.home / "data" / "unity-projects.json"
            first = file.stat().st_mtime_ns
            listing.share(found)
        self.assertEqual(file.stat().st_mtime_ns, first, "written only when it says something new")
        self.assertNotIn("tags", json.loads(file.read_text("utf-8"))["projects"][0], "and only what Blender shows")
        self.assertEqual([(p.name, p.picture) for p in self.library.load().projects],
                         [("World", self.home / "data" / "project-pictures" / "0123456789abcdef.png"), ("My Avatar", None),
                          ("Third", scene), ("Fourth", None)], "the one you chose, or its scene's (never one that may show a hidden product)")

    def test_a_list_something_else_changed_isnt_followed(self):
        file = self.home / "data" / "unity-projects.json"
        doc = json.loads(file.read_text("utf-8"))
        elsewhere = self.home / "Unity" / "Elsewhere"
        shutil.copytree(self.mine, elsewhere)
        doc["projects"][0]["path"] = str(elsewhere)
        for said in (doc, {**doc, "integrity": None}, [], {"format": "hoard-unity-projects"}):
            file.write_text(json.dumps(said), "utf-8")
            self.assertEqual(self.library.load().projects, [])

    def test_from_a_hoard_that_doesnt_list_them_yet(self):
        """Those Hoard for Unity has reported on, the last opened first."""
        (self.home / "data" / "unity-projects.json").unlink()
        reports = self.home / "data" / "projects"
        reports.mkdir()
        second = self.home / "Unity" / "Second"
        shutil.copytree(self.mine, second)
        for n, (name, path, when) in enumerate((("Second", str(second), "2026-12-01"), ("My Avatar", str(self.mine), "2026-12-20"), ("Gone", "/not/there", "2026-12-25"),
                                                ("Sly", "../My Avatar", "2026-12-24"))):
            (reports / f"{n:016x}.json").write_text(json.dumps({"format": "hoard-project", "version": 1, "name": name, "path": path, "unity": "2022.3.22f1", "updated": when}))
        (reports / "broken.json").write_text("{")
        self.assertEqual([p.name for p in self.library.load().projects], ["My Avatar", "Second"])
        from hoard.vpm import listing
        with mock.patch.object(safety, "data_dir", lambda: self.home / "data"):
            listing.share([])
        self.assertEqual(self.library.load().projects, [], "a Hoard that says it has none is believed")

    def _older_hoard(self):
        """As a Hoard before 6.0 beta 10 leaves things (the latest release is one): no unity-projects.json, and no reports
        unless Hoard for Unity is in a project. Its Projects page is the Creator Companion's list, in a folder of the test's."""
        (self.home / "data" / "unity-projects.json").unlink()
        vcc = self.home / "vcc"
        vcc.mkdir()
        env = mock.patch.dict(os.environ, {"HOARD_VCC_DIR": str(vcc)})
        env.start()
        self.addCleanup(env.stop)
        return vcc

    def test_from_the_latest_release_of_hoard(self):
        """A new user's Hoard (issue: projects never showed): the ones on its Projects page, as Hoard itself adds them and notes
        that you opened one, the last opened first, each with the Unity its project says and the picture you chose for it."""
        from hoard.vpm import listing
        self._older_hoard()
        world, gone = self.home / "Unity" / "World", self.home / "Unity" / "Gone"
        shutil.copytree(self.mine, world)
        (world / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.22f1\nm_EditorVersionWithRevision: x\n", "utf-8")
        (self.home / "data" / "project-pictures").mkdir()
        (self.home / "data" / "project-pictures" / "0123456789abcdef.png").write_bytes(PNG)
        self.assertEqual(self.library.load().projects, [], "nothing on the list yet")
        for p in (gone, world, self.mine):
            listing.add(str(p))
        listing.note(str(world), opened="2026-12-26T10:00:00", picture="0123456789abcdef.png")
        listing.note(str(self.mine), opened="2026-12-25T10:00:00")
        got = self.library.load().projects
        self.assertEqual([(p.name, p.creator, p.location, p.picture) for p in got],
                         [("World", "Unity 2022.3.22f1", str(world), self.home / "data" / "project-pictures" / "0123456789abcdef.png"),
                          ("My Avatar", "Unity 2022.3.22f1", str(self.mine), None)])
        self.assertEqual([p.key for p in got], [p.key for p in self.library.load().projects], "each always the same")
        listing.note(str(self.mine), opened="2026-12-27T10:00:00")
        self.assertEqual([p.name for p in self.library.load().projects], ["My Avatar", "World"], "opened again: first")

    def test_from_an_older_hoard_with_hoard_for_unity_too(self):
        """A project on the list that Hoard for Unity reported on is there once, by the name and Unity the report says; one only
        reported on is there too, and the list's own way of writing a folder is followed."""
        vcc = self._older_hoard()
        second = shutil.copytree(self.mine, self.home / "Unity" / "Second")
        reports = self.home / "data" / "projects"
        reports.mkdir()
        for n, (name, path, when) in enumerate((("Avatar (reported)", str(self.mine), "2026-12-20T10:00:00+00:00"), ("Second", str(second), "2026-12-01"))):
            (reports / f"{n:016x}.json").write_text(json.dumps({"format": "hoard-project", "version": 1, "name": name, "path": path, "unity": "2022.3.6f1",
                                                                "updated": when}))
        written = str(self.mine).replace(os.sep, "/") + "/"
        (vcc / "settings.json").write_bytes(b"\xef\xbb\xbf" + json.dumps({"userProjects": [written, str(self.mine), "../Sly", 7, "/not/there"]}).encode())
        got = self.library.load().projects
        self.assertEqual([(p.name, p.creator, p.location) for p in got], [("Avatar (reported)", "Unity 2022.3.6f1", str(self.mine)),
                                                                          ("Second", "Unity 2022.3.6f1", str(second))])

    def test_a_list_only_in_the_creator_companions_database(self):
        """A newer Creator Companion may keep its list only in vcc.liteDb: Hoard reads it there, and so does this."""
        import gzip
        vcc = self._older_hoard()
        (vcc / "vcc.liteDb").write_bytes(gzip.decompress((REPO / "tests" / "data" / "vcc-sample.liteDb.gz").read_bytes()))
        listed, records = self.library.creator_companion()
        self.assertEqual((len(listed), listed[0]), (41, "C:\\Users\\Someone\\ALCOM\\Projects\\Project 00"))
        (vcc / "settings.json").write_text(json.dumps({"userProjects": [str(self.mine)]}), "utf-8")
        self.assertEqual(self.library.creator_companion()[0], [str(self.mine)], "settings.json's list, while it has one")
        self.assertEqual([p.name for p in self.library.load().projects], ["My Avatar"])
        (vcc / "vcc.liteDb").write_bytes(b"not a database")
        (vcc / "settings.json").write_text("{", "utf-8")
        self.assertEqual(self.library.load().projects, [], "damaged: nothing, and nothing breaks")

    def test_hoards_own_list_written_its_own_way(self):
        """Hoard 6.0's list names a folder as the Creator Companion wrote it, which this follows; never one that goes up a folder."""
        from hoard.vpm import listing
        written = str(self.mine).replace(os.sep, "/") + "/"
        found = [{"name": "My Avatar", "path": written, "unity": "2022.3.22f1", "picture": None, "opened": 5, "exists": True},
                 {"name": "Sly", "path": str(self.mine / ".." / "My Avatar"), "unity": None, "picture": None, "opened": 4, "exists": True}]
        with mock.patch.object(safety, "data_dir", lambda: self.home / "data"):
            listing.share(found)
        self.assertEqual([(p.name, p.location) for p in self.library.load().projects], [("My Avatar", str(self.mine))])

    def test_whats_in_one(self):
        [p] = self.lib.projects
        before = everything(self.mine)
        held = self.contents.look_in_project(self.lib, p, self.home / "kept")
        names = {k: sorted(i.name for i in held.of(k)) for k in self.contents.ORDER}
        self.assertEqual(names["MODEL"], ["Cape.fbx", "House.fbx", "Jacket.fbx", "Kitsu.fbx", "Odd.fbx", "Old jacket.fbx", "Posts.fbx", "Single.fbx", "not seen yet.fbx"], "not what Unity passes by, nor its own Library")
        self.assertEqual(names["MATERIAL"], ["Base.mat", "Cloth.mat", "Layers.mat", "Patch.mat", "Red.mat", "Scales.mat", "Shiny.mat", "Silk.mat", "Skin.mat", "Spark.mat"], "with those of packages kept in it")
        self.assertIn("Kitsu.prefab", names["AVATAR"])
        self.assertIn("Jacket.prefab", names["PREFAB"])
        self.assertEqual((names["BLEND"], names["IMAGE"]), ([], ["Light 0.hdr", "Light 1.hdr", "cloth.png", "mask.png", "matcap.png", "skin.png"]))
        self.assertIsNone(next(i for i in held.items if i.name == "not seen yet.fbx").guid)
        reads = mock.Mock(side_effect=self.contents._known)
        with mock.patch.object(self.contents, "_known", reads):
            again = self.contents.look_in_project(self.lib, p, self.home / "kept")
            self.assertEqual(([i.path for i in again.items], again.guids, again.looks), ([i.path for i in held.items], held.guids, held.looks))
            self.assertEqual(reads.call_count, 0, "what its .meta files say is kept")
            os.utime(self.mine / "Assets/Kitsu/Materials/Skin.mat", (5, 5))
            self.contents.look_in_project(self.lib, p, self.home / "kept")
            self.assertEqual(reads.call_count, 1, "and one that's changed is read again")
        os.utime(self.mine / "Assets/Kitsu/Materials/Skin.mat", ns=(before["Assets/Kitsu/Materials/Skin.mat"][0],) * 2)
        self.assertEqual(everything(self.mine), before, "nothing in the project is touched")

    @unittest.skipIf(os.name == "nt", "making a link needs a permission there")
    def test_nothing_through_a_link(self):
        (self.home / "outside").mkdir()
        (self.home / "outside" / "secret.fbx").write_bytes(b"x")
        (self.mine / "Assets" / "in").symlink_to(self.home / "outside")
        (self.mine / "Assets" / "one.fbx").symlink_to(self.home / "outside" / "secret.fbx")
        [p] = self.lib.projects
        self.assertFalse([i for i in self.contents.look_in_project(self.lib, p).items if "secret" in i.path or i.name == "one.fbx"])
        self.assertIsNone(self.lib.path(p, "Assets/in/secret.fbx"))

    def test_one_thats_gone(self):
        [p] = self.lib.projects
        shutil.rmtree(self.mine)
        with self.assertRaises(self.contents.CantOpen):
            self.contents.look_in_project(self.lib, p)

    def test_a_prefab_in_one_is_as_it_is_in_a_package(self):
        [p] = self.lib.projects
        held = self.contents.look_in_project(self.lib, p)
        product = self.lib.by_key["Booth/Prefab Maker/Whole Avatar"]
        package = self.contents.look(self.lib, product)
        for name in ("Kitsu.prefab", "Mine again.prefab", "Broken.prefab"):
            of = lambda c: next(i for i in (*c.of("AVATAR"), *c.of("PREFAB")) if i.name == name)   # noqa: B023, E731
            with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
                here = self.unpacking.parts(self.lib, p, of(held), held, Path(a), lambda: None)
                there = self.unpacking.parts(self.lib, product, of(package), package, Path(b), lambda: None)
                self.assertEqual(here, there)
                self.assertEqual(list(Path(a).iterdir()), [], "nothing is copied")

    def test_a_scene_in_one_is_as_it_is_in_a_package(self):
        """A whole scene, from either: each of its top objects with something to see, to be put together by itself."""
        [p] = self.lib.projects
        before = everything(self.mine)
        held = self.contents.look_in_project(self.lib, p)
        product = self.lib.by_key["Booth/Prefab Maker/Whole Avatar"]
        package = self.contents.look(self.lib, product)
        found = []
        for where, listed in ((p, held), (product, package)):
            [scene] = [i for i in listed.of("SCENE") if i.name == "Showroom.unity"]
            self.assertEqual(scene.path.rsplit("/", 2)[-2:], ["Scenes", "Showroom.unity"])
            with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
                got = self.unpacking.prefab(self.lib, where, scene, listed, Path(a), lambda part: None, lambda: None)
                parts = self.unpacking.parts(self.lib, where, scene, listed, Path(b), lambda: None)
            found.append(parts)
            self.assertEqual([part.roots[0].name for part, _ in got.rooms], ["Floor", "Kitsu", "Rocks", "Hat"], "not the sun, the camera or the lamp")
            self.assertEqual([dressed.avatar.name if dressed.avatar else None for _, dressed in got.rooms], [None, "Kitsu", None, None])
            self.assertEqual({part.roots[0].name: len(part.nodes) < len(got.prefab.nodes) for part, _ in got.rooms}, dict.fromkeys(["Floor", "Kitsu", "Rocks", "Hat"], True))
            self.assertIs(got.rooms[0][0].parts, got.prefab.parts, "what's known of its models is shared")
            self.assertEqual((got.missing, parts["left"]), ({}, {"light": 2, "camera": 1}))
        self.assertEqual(found[0], found[1])
        self.assertEqual(everything(self.mine), before, "nothing in the project is touched")

    def test_a_scenes_baked_lighting_and_its_lightmaps_are_taken_out(self):
        """The file Unity keeps it in is in no list, being nothing to import; it's found all the same, when it's asked for."""
        product = self.lib.by_key["Booth/Prefab Maker/Whole Avatar"]
        package = self.contents.look(self.lib, product)
        for name, lit, lost in (("Lit.unity", 7, False), ("Baked.unity", 3, False), ("Lost.unity", 0, True), ("Apart.unity", 1, False), ("Camp.unity", 0, False)):
            [scene] = [i for i in package.of("SCENE") if i.name == name]
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                got = self.unpacking.prefab(self.lib, product, scene, package, Path(folder), lambda part: None, lambda: None, baked=True)
                self.assertEqual((len(got.baked.lit), got.baked.missing), (lit, lost))
                drawn = {n for part, _ in got.rooms for n in part.nodes}
                self.assertTrue(set(got.baked.lit) <= drawn, "by the nodes that are put together")
                self.assertEqual([Path(got.package.picture(g)).suffix for g in got.baked.maps], [".hdr"] * {0: 0, 1: 1}.get(lit, 2))
                self.assertFalse([g for g, text in got.package.texts.items() if not text.startswith(b"%YAML")], "and isn't kept once it's read")
        with tempfile.TemporaryDirectory() as folder:
            [scene] = [i for i in package.of("SCENE") if i.name == "Lit.unity"]
            got = self.unpacking.prefab(self.lib, product, scene, package, Path(folder), lambda part: None, lambda: None)
            self.assertIsNone(got.baked)
            self.assertFalse([p for p in Path(folder).rglob("*.hdr")], "not when it isn't")

    def test_a_big_scene_is_put_together_a_part_at_a_time(self):
        """A top object of more parts than are put together at once, a child at a time; an avatar whole, each copy by itself; and once it's
        worked out, what it no longer needs let go of."""
        product = self.lib.by_key["Booth/Prefab Maker/Whole Avatar"]
        package = self.contents.look(self.lib, product)
        [crowd] = [i for i in package.of("SCENE") if i.name == "Crowd.unity"]
        with tempfile.TemporaryDirectory() as folder:
            got = self.unpacking.prefab(self.lib, product, crowd, package, Path(folder), lambda part: None, lambda: None)
        tops = [(part.top.name, part.roots[0].name, part.alone) for part, _ in got.rooms]
        self.assertEqual(tops, [("Field", f"Stone {k}", False) for k in range(45)] + [("Kitsu", "Kitsu", False)] * 2)
        self.assertEqual([len(part.nodes) for part, _ in got.rooms[:2]], [1, 1], "each stone by itself")
        self.assertEqual([dressed.avatar is not None for _, dressed in got.rooms[-2:]], [True, True])
        self.assertIsNot(got.rooms[-2][0].roots[0], got.rooms[-1][0].roots[0])
        self.assertEqual([g for g in got.package.texts if got.package.items[g].kind != "MATERIAL"], [], "the scene's text and its prefabs' are let go")
        self.assertEqual([s for n in got.prefab.nodes for s in n.scripts], [], "and its scripts, which aren't constraints")
        self.assertGreater(len(self.unpacking.parts_of(got.prefab.roots[0])), self.unpacking.MOST_IN_ROOM)
        # (one with a mesh of its own, and more than are put together at once inside it: itself, alone, then them)
        field = got.prefab.roots[0]
        field.mesh = ("a", 1)
        self.assertEqual(self.unpacking.parts_of(field)[:2], [(field, True), (field.children[0], False)])

    def test_how_much_memory_is_left(self):
        memory = self.memory
        free, mine = memory.available(), memory.used()
        if sys.platform.startswith("linux") or os.name == "nt":
            self.assertGreater(free, 0)
            self.assertGreater(mine, 0)
        watch = memory.Watch()
        with mock.patch.object(memory, "available", lambda: memory.FLOOR - 1):
            self.assertTrue(watch.short(), "less than Blender needs to go on")
        with mock.patch.object(memory, "available", lambda: memory.FLOOR + (1 << 30)):
            self.assertFalse(watch.short())
            self.assertTrue(watch.short(2 << 30), "nor room for what's to come")
            with mock.patch.object(memory, "used", lambda: (watch.began or 0) + (4 << 30)):
                self.assertTrue(watch.short(), "nor for the undo step of what's come in")
        with mock.patch.object(memory, "available", lambda: None):
            self.assertFalse(watch.short(), "where nothing can be told, nothing is stopped")

    def test_an_archive_listed_before_scenes_is_read_again(self):
        product = self.lib.by_key["Booth/Prefab Maker/Whole Avatar"]
        keep = self.home / "kept"
        self.assertTrue(self.contents.look(self.lib, product, keep).of("SCENE"))
        ours = set(keep.glob("*.json"))
        with mock.patch.object(self.contents, "FORMAT", 3):
            self.contents.look(self.lib, product, keep)
        for kept in set(keep.glob("*.json")) - ours:   # (as an older add-on left it: without them)
            held = json.loads(kept.read_text("utf-8"))
            held["items"] = [i for i in held["items"] if i[0] != "SCENE"]
            kept.write_text(json.dumps(held), "utf-8")
        with mock.patch.object(self.contents, "FORMAT", 3):
            self.assertFalse(self.contents.look(self.lib, product, keep).of("SCENE"))
        self.assertTrue(self.contents.look(self.lib, product, keep).of("SCENE"), "this one's own is kept apart")

    def test_a_material_of_the_same_name_is_the_nearest_ones(self):
        [p] = self.lib.projects
        skin = self.mine / "Assets/Kitsu/Materials/Skin.mat"
        for n, folder in enumerate(("Assets/Kitsu/Models/Materials", "Assets/Another")):
            (self.mine / folder).mkdir()
            (self.mine / folder / "Trim.mat").write_bytes(skin.read_bytes().replace(b"m_Name: Skin", b"m_Name: Trim"))
            (self.mine / folder / "Trim.mat.meta").write_text(f"fileFormatVersion: 2\nguid: {n:031x}a\n")
        held = self.contents.look_in_project(self.lib, p)
        jacket = next(i for i in held.items if i.name == "Jacket.fbx")
        near = [m["name"] for m in self.contents._beside(jacket, held.looks[()])]
        self.assertEqual(near[0], "Trim", "the nearest first")
        self.assertEqual((near.count("Trim"), near.count("Base")), (1, 0), "and none from another product's folder")


class WhatPicturesTake(Built):
    """How much of a computer's memory a picture takes, by its file's head (memory.picture), and what its graphics card has."""

    def test_by_its_head(self):
        import struct
        memory, folder = self.memory, Path(self.enterContext(tempfile.TemporaryDirectory())) if hasattr(self, "enterContext") else Path(self._folder())
        png = lambda bits: b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sIIB", 13, b"IHDR", 4096, 2048, bits) + bytes(20)   # noqa: E731
        jpeg = b"\xff\xd8" + b"\xff\xe1" + struct.pack(">H", 5000) + bytes(4998) + b"\xff\xc4\x00\x04ab" + b"\xff\xc2" + struct.pack(">HBHH", 17, 8, 2048, 4096) + bytes(20)
        tiff = lambda o, mark: mark + struct.pack(o + "IH", 8, 3) + b"".join(struct.pack(o + "HHI", w, k, n) + v for w, k, n, v in (   # noqa: E731
            (256, 3, 1, struct.pack(o + "Hxx", 4096)), (257, 4, 1, struct.pack(o + "I", 2048)), (258, 3, 1, struct.pack(o + "Hxx", 16))))
        small, large = (4096 * 2048 * 4, 4096 * 2048 * 16 // 3), (4096 * 2048 * 16, 4096 * 2048 * 32 // 3)
        for name, data, takes in (("a.png", png(8), small), ("b.png", png(16), large), ("c.jpg", jpeg, small), ("d.psd", b"8BPS" + struct.pack(">H6xHIIHH", 1, 4, 2048, 4096, 8, 3) + bytes(20), small),
                                  ("e.tif", tiff("<", b"II*\0"), large), ("f.tif", tiff(">", b"MM\0*"), large), ("g.bmp", b"BM" + bytes(16) + struct.pack("<ii", 4096, -2048) + bytes(20), small),
                                  ("h.dds", b"DDS " + struct.pack("<IIII", 124, 0, 2048, 4096) + bytes(20), small), ("i.TGA", bytes(12) + struct.pack("<HHBB", 4096, 2048, 32, 0) + bytes(20), small),
                                  ("j.exr", bytes(1000), (8000, 8000)), ("k.png", png(8)[:20], (160, 160)), ("l.jpg", b"\xff\xd8\xff", (24, 24)), ("m.jpg", b"\xff\xd8" + bytes(100), (816, 816))):
            path = folder / name
            path.write_bytes(data)
            self.assertEqual(memory.picture(str(path)), takes, name)
        self.assertEqual(memory.picture(str(folder / "gone.png")), (0, 0))

    def test_a_cards_memory(self):
        memory = self.memory
        two = [("Some Graphics 770", 1 << 27), ("Maker Fast 9000", 8 << 30), ("Maker Fast 9000 Ti", 12 << 30)]
        for called, found, has in (("Maker Fast 9000/PCIe/SSE2", two, 8 << 30), ("Maker Fast 9000 Ti/PCIe/SSE2", two, 12 << 30), ("Some(R) Graphics 770", two, None), ("Other", two, None), ("Other", two[1:2], 8 << 30), ("Other", [], None)):
            self.assertEqual(memory._card(called, found), has, called)
        much = memory.graphics("whatever this computer has")
        self.assertTrue(much is None or much > 0, much)


class ProductsPictures(Built):
    """Hoard keeps a store's picture as it is, and many on Gumroad are animated: those had none in Blender."""

    def picture(self, name: str, data: bytes) -> Path:
        """A picture's file."""
        file = self.home / name
        file.write_bytes(data)
        return file

    def test_every_kind_hoard_saves_is_looked_for(self):
        lib = self.library.load()
        p = next(p for p in lib.products if lib.folder(p) and not p.location and not any(f.startswith("_thumbnail") for f in p.files))
        folder = lib.folder(p)
        for ext in ("avif", "webp", "gif", "jpg", "png"):   # (as Hoard's own pages choose, and Hoard for Unity: any of those two show, first)
            (folder / f"_thumbnail.{ext}").write_bytes(b"x")
            self.assertEqual(lib.picture(p), folder / f"_thumbnail.{ext}")

    def test_which_folders_arent_like_the_others(self):
        """A package, a .zip and the Assets or Packages they and a project keep their files in: each looks like what it is."""
        sort = self.contents.sort_of
        package, archive, root = self.contents.PACKAGE, self.contents.ARCHIVE, self.contents.ROOT
        kitsu = ("Whole.unitypackage", "Assets", "Kitsu", "More")
        self.assertEqual([sort(kitsu, n) for n in range(4)], [package, root, None, None])
        self.assertEqual(sort(kitsu[:2]), root, "the last, unless it's said which")
        self.assertEqual([sort(("Outfit v2.ZIP", "Extras", "Hair.unitypackage", "Packages", "com.kitsu.hair"), n) for n in range(5)],
                         [archive, None, package, root, package], "a package in a .zip, and one it puts in Packages")
        self.assertEqual([sort(("Assets", "Kitsu")), sort(("Packages", "com.vrchat.base")), sort(("Packages",))], [None, package, root],
                         "a project's own")
        self.assertEqual([sort(("Kitsu", "Assets")), sort(("Packages", "com.kitsu", "Packages")), sort(("Assets", "Packages", "x"))],
                         [None, None, None], "a folder of the same name further in is like any other")
        self.assertIsNone(sort(()))

    def test_what_kind_it_is(self):
        kind = lambda data: self.pictures.kind_of(self.picture("a.jpg", data))   # (by what's in it, not its name)
        self.assertEqual(kind(pics.gif((pics.RED, pics.BLUE))), "GIF")
        self.assertEqual(kind(pics.WEBP), "WEBP")
        self.assertEqual(kind(b"RIFF\x24\0\0\0WEBPVP8 \x18\0\0\0"), "IMAGE", "one that isn't animated")
        self.assertEqual([kind(b"\0\0\0\x20ftyp" + x + b"\0" * 20) for x in (b"avif", b"avis", b"isom")], ["MOVIE", "MOVIE", "IMAGE"])
        self.assertEqual([kind(x) for x in (b"", b"\xff\xd8\xff\xe0", b"\x89PNG\r\n\x1a\n")], ["IMAGE"] * 3)

    def test_a_gifs_first_frame(self):
        one, two = (pics.RED, pics.BLUE), (pics.GREEN, pics.BLACK)
        whole = pics.gif(one, two)
        got = self.pictures.first_frame(self.picture("a.gif", whole), "GIF")
        frame = got[13 + 3 * 128:-1]
        self.assertEqual((got[:13 + 3 * 128], got[-1:]), (whole[:13 + 3 * 128], b"\x3b"))
        self.assertEqual(frame[:len(frame) // 2] * 2, frame, "twice: Blender 5 shows nothing of a film with one")
        self.assertIn(frame[:len(frame) // 2], whole)
        self.assertEqual(got.count(b"made by hand"), 0)
        self.assertEqual(self.pictures.first_frame(self.picture("b.gif", pics.gif(one)), "GIF").count(b"\x2c\0\0\0\0"), 2)

    def test_a_webps_first_frame(self):
        got = self.pictures.first_frame(self.picture("a.webp", pics.WEBP), "WEBP")
        self.assertEqual((got[:4], got[8:16], int.from_bytes(got[4:8], "little")), (b"RIFF", b"WEBPVP8L", len(got) - 8))
        self.assertIn(got[12:], pics.WEBP)
        see = pics.WEBP.replace(b"VP8L\x1c\0\0\0", b"ALPH\x02\0\0\0ab" + b"VP8 \x12\0\0\0", 1)   # (its see-through part is one of its own)
        got = self.pictures.first_frame(self.picture("b.webp", see), "WEBP")
        self.assertEqual(got[12:30], b"VP8X\x0a\0\0\0\x10\0\0\0\x1f\0\0\x1f\0\0")
        self.assertEqual((got[30:40], got[40:44]), (b"ALPH\x02\0\0\0ab", b"VP8 "))

    def test_damaged_ones(self):
        """Cut short anywhere, or with a part that says it's enormous: no picture, and never anything worse."""
        for data, kind in ((pics.gif((pics.RED, pics.BLUE)), "GIF"), (pics.WEBP, "WEBP")):
            whole = len(self.pictures.first_frame(self.picture("a", data), kind))
            self.assertTrue(whole)
            for n in range(0, 90):
                with self.assertRaises(self.pictures.NotOne, msg=(kind, n)):
                    self.pictures.first_frame(self.picture("a", data[:n]), kind)
        huge = pics.WEBP.replace(b"VP8L\x1c\0\0\0", b"VP8L\xff\xff\xff\x7f", 1)
        with self.assertRaises(self.pictures.NotOne):
            self.pictures.first_frame(self.picture("a", huge), "WEBP")
        with self.assertRaises(self.pictures.NotOne):
            self.pictures.first_frame(self.picture("a", pics.gif()), "GIF")   # (no frames)

    def test_its_first_frame_is_kept(self):
        file, keep = self.picture("a.gif", pics.gif((pics.RED, pics.BLUE))), self.home / "kept" / "pictures"
        at = self.pictures.kept_frame(file, "GIF", keep)
        made = at.stat().st_mtime_ns
        self.assertEqual((self.pictures.kept_frame(file, "GIF", keep), at.stat().st_mtime_ns, at.suffix), (at, made, ".gif"), "made once")
        file.write_bytes(pics.gif((pics.GREEN, pics.BLACK), comment=b""))
        new = self.pictures.kept_frame(file, "GIF", keep)
        self.assertNotEqual(new, at, "and again when the picture has changed")
        with mock.patch.object(self.pictures, "KEPT", 1):
            os.utime(new, (1, 1))
            os.utime(at, (2, 2))
            file.write_bytes(pics.gif((pics.BLUE, pics.BLACK), comment=b"a third"))
            last = self.pictures.kept_frame(file, "GIF", keep)
        self.assertEqual([f.name for f in keep.iterdir()], [last.name], "the oldest go")
        with mock.patch.object(self.pictures, "KEPT", 0), mock.patch.object(Path, "unlink", side_effect=PermissionError("in use")):
            file.write_bytes(pics.gif((pics.BLUE, pics.RED), comment=b"a fourth"))
            self.assertTrue(self.pictures.kept_frame(file, "GIF", keep).is_file(), "one that can't be tidied away is no bother")
        last.unlink()
        with self.assertRaises(self.pictures.NotOne):
            self.pictures.kept_frame(self.picture("b.gif", b"GIF89a"), "GIF", keep)
        self.assertEqual(len(list(keep.iterdir())), 1, "nothing half made is left")


class ReadingTheLibrary(Built):
    def test_it_finds_and_trusts_hoards_library(self):
        lib = self.library.load()
        self.assertEqual((lib.problem, lib.seal, lib.root, lib.left_out), (None, "sealed", self.root, 0))
        self.assertEqual(len(lib.products), 9)
        self.assertEqual(lib.sets, [("Winter", [f"Booth/Kitsu Studio/\u30ad\u30c4\u30cd\u306e\u30d1\u30fc\u30ab\u30fc", "Gumroad/Maker/Felt Hat"])])
        rusk = lib.by_key["Booth/Kitsu Studio/Rusk Avatar"]
        self.assertEqual((rusk.page, rusk.your_note), (sample.PAGE, "For Rusk\nBlue version"))
        self.assertEqual(lib.picture(rusk).name, "_thumbnail.png")
        self.assertTrue(lib.path(lib.by_key["Local/_linked/abc"], "mine.glb").samefile(self.home / "my models" / "mine.glb"))

    def test_every_promise_is_checked_as_unity_checks_it(self):
        """docs/schemas/examples.json: what Hoard writes and the Unity package reads, so the three agree."""
        examples = json.loads((REPO / "docs/schemas/examples.json").read_text("utf-8"))
        self.assertGreater(len(examples), 5)
        for e in examples:
            with self.subTest(e["name"]):
                lib = self.reseal(lambda doc, e=e: doc.update(assets=[e["entry"]]))
                self.assertEqual(len(lib.products), 1 if e["valid"] else 0)

    def test_a_catalog_something_else_changed(self):
        """Its links aren't believed, nor its folders elsewhere, and nothing is imported from it."""
        file = self.root / "catalog.json"
        file.write_text(file.read_text("utf-8").replace("Felt Hat", "Felt Hot", 1), "utf-8")
        lib = self.library.load()
        self.assertEqual((lib.seal, lib.trusted), ("changed", False))
        self.assertEqual({(p.url, p.page) for p in lib.products}, {(None, None)})
        self.assertNotIn("Local/_linked/abc", lib.by_key)

    def test_another_computers_catalog(self):
        (self.home / "data" / "integrity.key").write_text("ab" * 32, "ascii")
        lib = self.library.load()
        self.assertEqual((lib.seal, lib.trusted), ("foreign", True))
        self.assertNotIn("Local/_linked/abc", lib.by_key, "a folder on another computer")
        (self.home / "data" / "integrity.key").unlink()
        self.assertEqual(self.library.load().seal, "nokey")

    def test_what_isnt_a_catalog(self):
        for text, said in (("{", "couldn't be read"), ("[]", "isn't Hoard's"), ('{"format": "x"}', "isn't Hoard's"),
                           ('{"format": "hoard-catalog", "version": 99, "assets": []}', "newer Hoard"), ("[" * 100000, "couldn't be read")):
            with self.subTest(text[:40]):
                (self.root / "catalog.json").write_text(text, "utf-8")
                self.assertIn(said, self.library.load().problem)
        (self.root / "catalog.json").unlink()
        self.assertIn("Nothing here yet", self.library.load().problem)

    def test_nothing_outside_the_library(self):
        lib = self.library.load()
        p = lib.by_key["Gumroad/Maker/Felt Hat"]
        for rel in ("../Felt Hat/hat.glb", "/etc/passwd", "textures/../hat.glb", "C:/x", "", "nothing.glb", "textures"):
            self.assertIsNone(lib.path(p, rel), rel)
        self.assertIsNotNone(lib.path(p, "hat.glb"))

    @unittest.skipIf(os.name == "nt", "making a link needs a privilege on Windows")
    def test_never_through_a_link(self):
        lib = self.library.load()
        p = lib.by_key["Gumroad/Maker/Felt Hat"]
        folder = lib.folder(p)
        (folder / "hat.glb").unlink()
        (folder / "hat.glb").symlink_to(self.home / "my models" / "mine.glb")
        self.assertIsNone(lib.path(p, "hat.glb"))
        folder.rename(folder.with_name("moved"))
        folder.symlink_to(folder.with_name("moved"), target_is_directory=True)
        self.assertIsNone(lib.path(p, "hat.blend"))
        self.assertIsNone(lib.folder(p))

    def test_the_folder_hoard_was_moved_to(self):
        """Hoard's location.json (issue #385), and a library folder written with ~ or relative to its settings."""
        elsewhere = self.home / "moved"
        (self.home / "data").rename(elsewhere)
        (self.home / "data").mkdir()
        (self.home / "data" / "location.json").write_text(json.dumps({"data": str(elsewhere)}), "utf-8")
        self.assertEqual((self.library.load().root, self.library.load().seal), (self.root, "sealed"))
        (elsewhere / "config.json").write_text(json.dumps({"root": "../library"}), "utf-8")
        self.assertEqual(self.library.load().root, self.root)

    def test_a_picture_of_something_listed_where_it_is(self):
        """Hoard keeps it in Local; the folder itself is yours."""
        lib = self.library.load()
        hat = lib.by_key["Local/_linked/abc"]
        self.assertIsNone(lib.picture(hat))
        kept = self.root / "Local" / "_linked" / "abc"
        kept.mkdir(parents=True)
        (kept / "_thumbnail.png").write_bytes(PNG)
        self.assertEqual(lib.picture(hat), kept / "_thumbnail.png")

    def test_searching(self):
        lib = self.library.load()
        names = lambda **how: [p.name for p in self.library.matching(lib, **how)]   # noqa: E731
        self.assertEqual(names(words="KITSU avatar"), ["Rusk Avatar"])
        self.assertEqual(names(store="Itch"), ["Broken Pack", "Painting Guide"])
        self.assertEqual(names(store="Itch", keep=lambda p: any(map(self.contents.might_hold, p.files))), ["Broken Pack"])
        self.assertEqual(names(in_set="Not a set"), [])

    def test_updates(self):
        self.assertEqual(self.library.waiting_updates(), {("gumroad", "Felt Hat"): 1})
        (self.home / "data" / "asset-updates.json").write_text('{"items": [1]}', "utf-8")
        self.assertEqual(self.library.waiting_updates(), {})


class LookingInside(Built):
    def look(self, key):
        """A product, and what's in it."""
        lib = self.library.load()
        return lib, lib.by_key[key], self.contents.look(lib, lib.by_key[key], self.home / "kept")

    def test_an_archive_is_read_once(self):
        _lib, p, first = self.look("Booth/Kitsu Studio/Rusk Avatar")
        with mock.patch.object(self.contents, "read_archive", side_effect=AssertionError("read again")):
            _lib, p, again = self.look("Booth/Kitsu Studio/Rusk Avatar")
        self.assertEqual([i.path for i in first.items], [i.path for i in again.items])
        self.assertEqual(list(first.looks.values()), list(again.looks.values()))
        os.utime(self.root / p.folder / "Rusk_v1.unitypackage", (1, 1))
        with mock.patch.object(self.contents, "read_archive", side_effect=ValueError("read again")):
            self.assertEqual(len(self.look("Booth/Kitsu Studio/Rusk Avatar")[2].unread), 1, "changed since: read again")

    def test_unitys_own_pictures_are_kept(self):
        png = lambda name: (self.models / name).read_bytes()   # noqa: E731
        lib, p, held = self.look("Booth/Kitsu Studio/Rusk Avatar")

        def picture(item):
            """What's kept of it."""
            file, at, size = item.picture
            return file.read_bytes()[at:at + size]
        of = {i.name: i for i in held.items}
        self.assertEqual((picture(of["Rusk.fbx"]), picture(of["hair.png"])), (png("cloth.png"), png("hair.png")))
        self.assertEqual((of["body.png"].picture, of["M_Rusk_Body.mat"].picture), (None, None))
        inside = {i.name: i for i in self.look("Booth/Kitsu Studio/\u30ad\u30c4\u30cd\u306e\u30d1\u30fc\u30ab\u30fc")[2].items if len(i.inside) == 2}
        self.assertEqual(picture(inside["Rusk.fbx"]), png("cloth.png"), "and of a package in a .zip")
        with mock.patch.object(self.contents, "MAX_PICTURES", len(png("cloth.png")) + 5):
            shutil.rmtree(self.home / "kept")
            of = {i.name: i for i in self.look("Booth/Kitsu Studio/Rusk Avatar")[2].items}
        self.assertEqual((picture(of["Rusk.fbx"]), of["hair.png"].picture), (png("cloth.png"), None), "past what's kept for one, the rest go without")
        self.assertIsNone(self.contents.look(lib, p, None).items[0].picture, "with nowhere to keep them, there are none")

    def test_an_animator_in_another_of_its_packages(self):
        """A creator can sell the avatar's animators in a package of their own, beside the one with its prefab."""
        files, metas = sample.set_up(self.models)
        switches = {g: f for g, f in files.items() if f[0].lower().endswith(self.contents.SWITCHES)}
        self.assertTrue(any(f[0].endswith(".controller") for f in switches.values()))
        folder = self.root / "Booth/Prefab Maker/Whole Avatar"
        (folder / "Whole.unitypackage").write_bytes(sample.package({g: f for g, f in files.items() if g not in switches}, metas))
        (folder / "FX.unitypackage").write_bytes(sample.package(switches))

        def hidden(lib):
            """Which of Kitsu.prefab's parts it begins without."""
            product = lib.by_key["Booth/Prefab Maker/Whole Avatar"]
            held = self.contents.look(lib, product, self.home / "kept")
            item = next(i for i in (*held.of("AVATAR"), *held.of("PREFAB")) if i.name == "Kitsu.prefab")
            with tempfile.TemporaryDirectory() as a:
                return sorted(part["name"] for part in self.unpacking.parts(lib, product, item, held, Path(a), lambda: None)["parts"] if part["hidden"])
        alone = hidden(self.library.load())
        both = hidden(self.reseal(lambda doc: next(a for a in doc["assets"] if a["name"] == "Whole Avatar").update(files=["Whole.unitypackage", "FX.unitypackage"])))
        self.assertNotIn("Scarf", alone, "without the animator, nothing turns the scarf off")
        self.assertIn("Scarf", both, "the animator in the other package does")

    def test_pictures_of_archives_looked_in_longest_ago_go_first(self):
        keep = self.home / "kept"
        keep.mkdir()
        for n in range(4):
            for ending, data in ((".json", b"{}"), (".pictures", b"x" * 10)):
                (keep / f"{n}{ending}").write_bytes(data)
                os.utime(keep / f"{n}{ending}", (n + 1, n + 1))
        with mock.patch.object(self.contents, "MAX_PICTURES_KEPT", 20), mock.patch.object(self.contents, "MAX_KEPT", 3):
            self.contents._tidy(keep)
        self.assertEqual(sorted(f.name for f in keep.iterdir()), ["1.json", "2.json", "2.pictures", "3.json", "3.pictures"])

    def test_a_models_textures(self):
        lib, p, held = self.look("Booth/Kitsu Studio/Rusk Avatar")
        model = held.of("MODEL")[0]
        looks = self.contents.looks_for(held, model, ["Body", "\u9aea Hair", "Nothing"])
        self.assertEqual({k: v["name"] for k, v in looks.items()}, {"Body": "M_Rusk_Body", "\u9aea Hair": "\u9aea Hair"})
        looks = {**looks, **self.contents.looks_for(held, model, ["Body.001", "Body.002"])}
        self.assertEqual([looks[n]["name"] for n in ("Body.001", "Body.002")], ["M_Rusk_Trim", "M_Rusk_Body"], "its own Body.001, and another Body")
        pictures = self.contents.pictures_for(held, model, looks.values())
        self.assertEqual(sorted(i.name for i in pictures.values()), ["body.png", "body_n.png", "hair.png"])
        out = self.contents.take_out(lib, p, [model, *pictures.values()], self.home / "out")
        self.assertEqual(out[model].read_bytes(), (self.models / "avatar.fbx").read_bytes())
        self.assertTrue(str(out[model]).endswith(os.path.join("Assets", "Kitsu", "Rusk", "FBX", "Rusk.fbx")))
        self.assertEqual(len(out), 4)

    def test_a_name_blender_cut_short(self):
        """Blender 4 keeps 63 bytes of a name: 21 Japanese characters."""
        _lib, _p, held = self.look("Booth/Kitsu Studio/Rusk Avatar")
        model = held.of("MODEL")[0]
        looks = held.looks[model.archive]
        long = "\u30ad" * 25
        looks["materials"]["9" * 32] = {**looks["materials"][sample.BODY], "name": long}
        for name in (long, long[:21], long[:19] + ".001"):
            self.assertEqual(self.contents.looks_for(held, model, [name])[name]["name"], long, len(name))
        self.assertEqual(self.contents.looks_for(held, model, [long[:12], "Bod"]), {}, "a short name is never a part of another")

    def test_the_picture_nearest_the_model(self):
        _lib, _p, held = self.look("Booth/Kitsu Studio/\u30ad\u30c4\u30cd\u306e\u30d1\u30fc\u30ab\u30fc")
        model = next(i for i in held.items if i.name == "hoodie.fbx")
        self.assertEqual(self.contents.by_name(held, model, "C:\\work\\CLOTH.png").path, "Hoodie/Textures/cloth.png")
        self.assertIsNone(self.contents.by_name(held, model, "gone.png"))
        self.assertIsNone(self.contents.by_name(held, model, ""))

    def test_what_a_model_names_comes_out_beside_it(self):
        lib, p, held = self.look("Gumroad/Maker/Felt Hat")
        model = next(i for i in held.items if i.path == "Hat/hat.obj")
        folder = self.home / "out"
        out = self.contents.take_out(lib, p, [model], folder)
        self.assertEqual(self.contents.take_named(lib, p, model, out[model], folder), 1)
        self.assertEqual(out[model].with_name("hat.mtl").read_bytes(), (self.models / "hat.mtl").read_bytes())

    def test_a_name_that_leads_outside(self):
        """In a .gltf, an .obj, a .zip and a package: never written outside the folder it's taken out to."""
        evil = {"in/x.gltf": json.dumps({"buffers": [{"uri": "../../../up.bin"}, {"uri": "%2e%2e/%2e%2e/%2e%2e/%2e%2e/up2.bin"},
                                                     {"uri": "/abs.bin"}, {"uri": "C:\\abs.bin"}], "images": []}).encode(),
                "../../../up.bin": b"x", "up.bin": b"x", "in/ok.obj": b"mtllib ../../../../up.bin\n", "../climbs.fbx": b"x", "/abs.bin": b"x"}
        p = self.library.load().by_key["Gumroad/Maker/Felt Hat"]
        (self.root / p.folder / "Hat.zip").write_bytes(sample.zipped(evil))
        lib, p, held = self.look("Gumroad/Maker/Felt Hat")
        folder = self.home / "a" / "b" / "c" / "out"
        before = {f for f in self.home.rglob("*")}
        for item in held.of("MODEL"):
            if item.inside:
                try:
                    out = self.contents.take_out(lib, p, [item], folder / item.name)
                    self.contents.take_named(lib, p, item, out[item], folder / item.name)
                except self.contents.CantOpen as e:
                    self.assertIn("outside", str(e))
        new = [f for f in self.home.rglob("*") if f not in before and f.is_file()]
        self.assertTrue(new)
        for f in new:
            self.assertTrue(f.is_relative_to(folder) or f.is_relative_to(self.home / "kept"), f)

    def test_it_can_be_stopped(self):
        calls = []

        def stop():
            """Stop at the third look."""
            calls.append(1)
            if len(calls) == 3:
                raise self.contents.Stopped
        lib = self.library.load()
        with self.assertRaises(self.contents.Stopped):
            self.contents.look(lib, lib.by_key["Booth/Kitsu Studio/Rusk Avatar"], None, stop=stop)

    def test_a_download_that_changed_since(self):
        lib, p, held = self.look("Gumroad/Maker/Felt Hat")
        (self.root / p.folder / "Hat.zip").write_bytes(sample.zipped({"other.fbx": b"x"}))
        item = next(i for i in held.items if i.path == "Hat/hat.glb")
        with self.assertRaisesRegex(self.contents.CantOpen, "changed since"):
            self.contents.take_out(lib, p, [item], self.home / "out")

    def test_no_room(self):
        lib, p, held = self.look("Gumroad/Maker/Felt Hat")
        item = next(i for i in held.items if i.path == "Hat/hat.glb")
        with mock.patch.object(self.contents.shutil, "disk_usage", lambda f: mock.Mock(free=1000)), \
                self.assertRaisesRegex(self.contents.CantOpen, "room"):
            self.contents.take_out(lib, p, [item], self.home / "out")


class UnitysMaterials(Built):
    def test_names_as_unity_writes_them(self):
        for written, name in (("Body", "Body"), ('"\\u9AEA"', "\u9aea"), ("'it''s: \"x\"'", "it's: \"x\""), ('"a\\"b\\x41"', 'a"bA'), ("", "")):
            self.assertEqual(self.unity.unquoted(written), name)

    def test_what_isnt_a_material(self):
        for data in (b"", b"%YAML 1.1\nPrefab:\n", b"Material:\n", b"\x00" * 100):
            self.assertIsNone(self.unity.material(data))
        self.assertEqual(self.unity.model_materials(b"TextureImporter:\n"), {})

    def test_urps_part_before_the_material(self):
        """URP and HDRP save a part of their own first, with no name."""
        before = b"--- !u!114 &-7\nMonoBehaviour:\n  m_ObjectHideFlags: 11\n  m_Name: \n  m_EditorClassIdentifier: \n  version: 7\n"
        data = sample.material("Skin", {"_BaseMap": "a" * 32}).replace(b"--- !u!21", before + b"--- !u!21")
        self.assertEqual(self.unity.material(data)["name"], "Skin")

    def test_windows_line_endings(self):
        data = sample.material("Skin", {"_BaseMap": "a" * 32}, "{r: 0.5, g: 2, b: -1, a: 1}", {"_Surface": 1}).replace(b"\n", b"\r\n")
        m = self.unity.material(data)
        self.assertEqual((m["name"], m["main"]["guid"], m["colour"], m["see_through"]), ("Skin", "a" * 32, [*as_light([0.5]), 1.0, 0.0, 1.0], True), "its colour as light")


class CreditsList(Built):
    USED = [{"store": "Booth", "name": "Rusk [v2]", "creator": "Kitsu", "page": "https://booth.pm/en/items/1"},
            {"store": "Gumroad", "name": "Hat", "creator": "kitsu", "page": sample.PRIVATE},
            {"store": "Local", "name": "Mine", "creator": "", "page": ""},
            {"store": "Booth", "name": "rusk [V2]", "creator": "Kitsu", "page": ""}]

    def test_each_style(self):
        self.assertEqual(self.credits.write(self.USED), "Assets used\n- Hat by kitsu (Gumroad)\n"
                         "- Rusk [v2] by Kitsu (Booth) https://booth.pm/en/items/1\n- Mine by Unknown creator\n")
        self.assertIn("- [Rusk \\[v2\\]](https://booth.pm/en/items/1) by Kitsu (Booth)", self.credits.write(self.USED, "MARKDOWN"))
        self.assertEqual(self.credits.write(self.USED, "CREATOR"), "Assets used\nkitsu: Hat, Rusk [v2]\nUnknown creator: Mine\n")
        self.assertEqual(self.credits.write([]), "Assets used\nNone yet.\n")

    def test_never_a_page_of_the_buyers_own(self):
        for style in self.credits.STYLES:
            self.assertNotIn("app.gumroad.com", self.credits.write(self.USED, style))


class ToolsThatRefitOutfits(Built):
    """Vulpes Tailoring and Kisetter are found only where you've installed them yourself (fitters.py). The bases here are made up:
    the add-on only ever reads Vulpes Tailoring's own list, in Blender."""
    BASES = [("KIT_x1", "Kitsune"), ("NW_F", "Northwolf_Fem"), ("NW_M", "Northwolf_Masc"), ("RX", "Rex"), ("Custom_Variant", "Custom_Variant"),
             ("Custom_Variant2", "Custom_Variant2")]

    def test_vulpes_tailoring_as_an_add_on_or_an_extension(self):
        self.assertEqual(self.fitters.vulpes_in(["hoard_for_blender", "vulpes_tailoring"]), "vulpes_tailoring")
        self.assertEqual(self.fitters.vulpes_in(["bl_ext.user_default.vulpes_tailoring"]), "bl_ext.user_default.vulpes_tailoring")
        self.assertIsNone(self.fitters.vulpes_in(["hoard_for_blender", "vulpes_tailoring_old", "not_vulpes_tailoring"]))

    def test_its_bases_but_those_of_your_own_making(self):
        self.assertEqual([k for k, _ in self.fitters.bases((k, n, "") for k, n in self.BASES)], ["KIT_x1", "NW_F", "NW_M", "RX"])

    def test_which_base_a_product_is_for(self):
        bases = self.fitters.bases(self.BASES)
        guess = lambda *said: self.fitters.guess(bases, *said)   # noqa: E731
        self.assertEqual(guess("Kitsune hoodie", "Hoodie"), "KIT_x1")
        self.assertEqual(guess("North Wolf (Fem) jacket"), "NW_F", "its name written apart, and the one with the word for it")
        self.assertEqual(guess("Northwolf_Masc"), "NW_M")
        self.assertIsNone(guess("Northwolf jacket"), "two fit as well as each other: you choose")
        self.assertIsNone(guess("Rex boots"), "a name that short is in too many others")
        self.assertIsNone(guess("Jacket", "Body"))
        self.assertIsNone(guess())

    def test_what_vulpes_tailoring_says_when_it_stops(self):
        stopped = ('Error: Python: Traceback (most recent call last):\n  File "x.py", line 3, in execute\n    raise Exception("No Clothes Selected")\n'
                   'Exception: No Clothes Selected\n\nLocation: <unknown location>:-1\n')
        self.assertEqual(self.fitters.reason(stopped), "No Clothes Selected")
        self.assertEqual(self.fitters.reason("Error: It failed to bind. Check mesh topology."), "It failed to bind. Check mesh topology.")
        self.assertEqual(self.fitters.reason("ValueError: Bad count: 3, expected 4"), "Bad count: 3, expected 4")
        self.assertEqual(self.fitters.reason(""), "")

    def test_kisetter_where_its_package_puts_it(self):
        project = Path(self.tmp.name) / "projects" / "Mine"
        (project / "Assets").mkdir(parents=True)
        self.assertFalse(self.fitters.kisetter_in(project))
        editor = project / "Assets" / "@Eden_Tools" / "Kisetter" / "Editor" / "Kisetter_Editor.dll"
        editor.parent.mkdir(parents=True)
        (editor.parent / "Notes.txt").write_text("not its code")
        self.assertFalse(self.fitters.kisetter_in(project), "a folder of its name, with nothing of Kisetter's in it, isn't it")
        editor.write_bytes(b"MZ")
        self.assertTrue(self.fitters.kisetter_in(project))
        self.assertFalse(self.fitters.kisetter_in(Path(self.tmp.name) / "projects" / "Gone"))

    def test_kisetter_whichever_version_it_is(self):
        """By what's there: its code may be named or placed a little differently in another version, or moved to Assets/Kisetter."""
        for n, where in enumerate(("Assets/@Eden_Tools/Kisetter/Script/Kisetter_Script.dll", "Assets/@Eden_Tools/Kisetter/Kisetter.DLL",
                                   "Assets/Kisetter/Editor/Tools/KisetterEditor.dll")):
            project = Path(self.tmp.name) / "versions" / str(n)
            (project / where).parent.mkdir(parents=True)
            (project / where).write_bytes(b"MZ")
            self.assertTrue(self.fitters.kisetter_in(project), where)
        deep = Path(self.tmp.name) / "versions" / "deep" / "Assets/@Eden_Tools/Kisetter/a/b/c/d/Kisetter.dll"
        deep.parent.mkdir(parents=True)
        deep.write_bytes(b"MZ")
        self.assertFalse(self.fitters.kisetter_in(Path(self.tmp.name) / "versions" / "deep"), "only so far down")

    def test_kisetter_through_a_link_isnt_it(self):
        other = Path(self.tmp.name) / "elsewhere"
        (other / "Editor").mkdir(parents=True, exist_ok=True)
        (other / "Editor" / "Kisetter_Editor.dll").write_bytes(b"MZ")
        project = Path(self.tmp.name) / "projects" / "Linked"
        (project / "Assets" / "@Eden_Tools").mkdir(parents=True)
        try:
            (project / "Assets" / "@Eden_Tools" / "Kisetter").symlink_to(other, target_is_directory=True)
        except OSError:
            self.skipTest("this computer can't make links")
        self.assertFalse(self.fitters.kisetter_in(project))
        real = project / "Assets" / "Kisetter"
        real.mkdir()
        (real / "Editor").symlink_to(other / "Editor", target_is_directory=True)
        self.assertFalse(self.fitters.kisetter_in(project), "nor its code through one")


class TheAddOn(Built):
    def test_the_same_files_build_the_same_zip(self):
        again = build_blender.build(Path(self.tmp.name) / "again")
        self.assertEqual(again.read_bytes(), self.zip.read_bytes())
        with zipfile.ZipFile(self.zip) as zf:
            names = zf.namelist()
        self.assertEqual({n.split("/")[0] for n in names}, {"hoard_for_blender"}, "one folder: what Blender 4.0 installs")
        for needed in ("__init__.py", "blender_manifest.toml", "LICENSE", "logo.png", "words.json", "shared/rules.py"):
            self.assertIn(f"hoard_for_blender/{needed}", names)

    def test_its_listing(self):
        out = Path(self.tmp.name) / "listing"
        got = json.loads(build_blender.listing(self.zip, out).read_text("utf-8"))["data"][0]
        self.assertEqual((got["id"], got["version"], got["blender_version_min"]), ("hoard_for_blender", build_blender.version(), "4.2.0"))
        self.assertEqual((got["tags"], sorted(got["permissions"])), (["Import-Export"], ["clipboard", "files"]))
        self.assertEqual((out / got["archive_url"]).stat().st_size, got["archive_size"])
        self.assertRegex(got["archive_hash"], r"^sha256:[0-9a-f]{64}$")

    def test_the_changelog_has_this_version(self):
        self.assertIn("## Installing", build_blender.notes(build_blender.version()))
        with self.assertRaises(SystemExit):
            build_blender.main(["--tag", "blender-v9.9.9"])

    def test_the_notes_cover_every_version_since_the_last_release(self):
        """0.18.0 was never released on its own, so what it brought is in 0.19.0's notes, after 0.19.0's own. The workflow
        says what was released, and for a version that's published it changes the notes only, and keeps their scan results."""
        heads = lambda text: [line for line in text.splitlines() if line.startswith("### ")]   # noqa: E731
        both = build_blender.notes("0.19.0", "0.9.0 0.17.0 0.15.1 0.19.0")
        self.assertEqual(heads(both), ["### 0.19.0", "### 0.18.0"])
        self.assertIn("The ring at the chest turns as well", both)
        self.assertEqual(both.count("## Installing"), 1)
        for released in ("", "0.18.0", "0.18.0 0.20.0"):
            self.assertEqual(heads(build_blender.notes("0.19.0", released)), [], "one version's notes need no headings")
        wf = (REPO / ".github/workflows/blender-release.yml").read_text("utf-8")
        self.assertIn('python scripts/build_blender.py --tag "$TAG" --released "$released"', wf)
        published = wf[wf.index("- name: Make the release, as a draft"):].split('elif [ "$draft" = "true" ]')[0]
        self.assertIn("gh release edit", published)
        self.assertNotIn("upload", published)
        self.assertIn("## VirusTotal scan results", published)

    def test_what_it_shares_with_hoard_stands_alone(self):
        """The files copied in from hoard/ import nothing else of Hoard's as they load, and nothing that isn't Python's."""
        allowed = {Path(f).stem for f in build_blender.SHARED}
        for name in build_blender.SHARED:
            tree = ast.parse((REPO / "hoard" / name).read_text("utf-8"), feature_version=(3, 10))
            for node in tree.body:
                if isinstance(node, ast.ImportFrom) and node.level:
                    for module in [node.module] if node.module else [a.name for a in node.names]:   # (from . import this)
                        self.assertIn(module, allowed, name)
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    for module in [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module]:
                        self.assertIn(module.split(".")[0], sys.stdlib_module_names, name)

    def test_it_never_runs_whats_in_a_file(self):
        """Blender's Auto Run is never turned on, no script is run, and nothing is asked of the internet. The one program it starts is
        Blender itself, with no window, to draw a picture (picturing.py, sketching.py): with the scripts a file may have switched off."""
        for f in SOURCE.glob("*.py"):
            text = f.read_text("utf-8")
            for never in ("use_scripts_auto_execute", "use_scripts=", "exec(", "eval(", "subprocess", "os.system", "Popen", "shell=", "urllib.request", "import requests",
                          "import socket", "--enable-autoexec"):
                if f.name not in ("picturing.py", "sketching.py") or never not in ("subprocess", "Popen"):
                    self.assertNotIn(never, text, f.name)
        for name, script in (("picturing.py", "with_name('drawing.py')"), ("sketching.py", "str(Path(__file__))")):
            tree = ast.parse((SOURCE / name).read_text("utf-8"))
            [started] = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and ast.unparse(n.func).startswith("subprocess.")]
            said = [ast.unparse(x) for x in started.args[0].elts]
            self.assertEqual((ast.unparse(started.func), said[0]), ("subprocess.Popen", "bpy.app.binary_path"))
            for needed in ("'--background'", "'--factory-startup'", "'--disable-autoexec'"):
                self.assertIn(needed, said)
            self.assertIn(script, said[said.index("'--python'") + 1], "a script of the add-on's own")

    def test_blender_can_read_its_properties(self):
        """Annotations that wait to be read (from __future__ import annotations) stop Blender 4 registering them."""
        for f in SOURCE.glob("*.py"):
            text = f.read_text("utf-8")
            if "from bpy.props import" in text:
                self.assertNotIn("\nfrom __future__ import annotations", text, f.name)

    def test_each_button_does_its_own_thing(self):
        """Two operators with one name: Blender quietly keeps the last, and the first one's buttons do the wrong thing."""
        code = "".join(f.read_text("utf-8") for f in SOURCE.glob("*.py"))
        names = re.findall(r'bl_idname = "(hoard\.\w+)"', code)
        self.assertEqual(sorted(names), sorted(set(names)))
        used = set(re.findall(r'operator\("(hoard\.\w+)"', code)) | {f"hoard.{n}" for n in re.findall(r"bpy\.ops\.hoard\.(\w+)", code)}
        self.assertEqual(used - set(names), set())

    def test_every_part_says_what_its_for(self):
        from tests.test_comments import undocumented
        for f in [*SOURCE.glob("*.py"), *(REPO / "tests" / "blender").glob("sample_library.py")]:
            self.assertEqual(undocumented(f), [], f.name)

    @staticmethod
    def words() -> set:
        """Everything the add-on says: say()'s, what's drawn, and why something couldn't be done."""
        out, drawn = set(), {"text", "name", "description"}
        for f in ("library", "contents", "importing", "panel", "credits", "unpacking", "loading", "seeing", "picturing", "sending", "keeping", "carrying", "dragging", "preparing", "progressing", "particles", "posing", "gripping", "stepping", "shrugging", "riding", "turning", "sorting", "clearing", "gazing", "wagging", "pivoting", "refitting", "prefabs"):   # (prefabs: Hoard's own, whose words it says)
            tree = ast.parse(((REPO / "hoard" if f == "prefabs" else SOURCE) / f"{f}.py").read_text("utf-8"))
            for n in ast.walk(tree):
                if isinstance(n, ast.Call):
                    fn = getattr(n.func, "id", getattr(n.func, "attr", ""))
                    if fn in ("say", "CantOpen", "Failed", "Cant") and n.args and isinstance(n.args[0], ast.Constant):
                        out.add(n.args[0].value)
                    if not any(k.arg == "translate" for k in n.keywords) and fn not in ("append", "Thread"):
                        out |= {k.value.value for k in n.keywords if k.arg in drawn and isinstance(k.value, ast.Constant)}
                    if fn == "EnumProperty":
                        for t in (x for k in n.keywords if k.arg == "items" for x in ast.walk(k.value) if isinstance(x, ast.Tuple)):
                            out |= {c.value for c in t.elts[1:3] if isinstance(c, ast.Constant)}   # (its name and what it is; an icon may follow)
                elif isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant):
                    if {getattr(t, "id", getattr(t, "attr", "")) for t in n.targets} & {"bl_label", "bl_description", "problem"}:
                        out.add(n.value.value)
                elif isinstance(n, (ast.Return, ast.List)) and f == "contents":
                    out |= {c.value for c in ast.walk(n) if isinstance(c, ast.Constant) and isinstance(c.value, str) and re.match(r"It('s| couldn't) ", c.value)}
        out |= {w for w in particles._LEFT.values() if w} | {particles._AS_IT_MOVES}   # (what the reader of Unity's particle systems says is left out)
        return {w for w in out if isinstance(w, str) and re.search("[A-Za-z]{2}", w)} - {"Hoard"}

    def test_everything_it_says_is_in_every_language(self):
        held, said = json.loads((SOURCE / "words.json").read_text("utf-8")), self.words()
        self.assertGreater(len(said), 80)
        for lang in ("ja", "ko", "pt-BR"):
            self.assertEqual(sorted(said - set(held[lang])), [], f"not in {lang}")
            self.assertEqual(sorted(set(held[lang]) - said), [], f"in {lang}, and not said any more")
            for english, there in held[lang].items():
                self.assertEqual(english.count("{}"), there.count("{}"), english)


if __name__ == "__main__":
    unittest.main()
