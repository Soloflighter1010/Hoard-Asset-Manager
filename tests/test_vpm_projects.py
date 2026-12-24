"""Projects (hoard/vpm): placing .unitypackage files, templates, the shared project list, your library in a project,
backups and Unity editors. Every test uses its own Creator Companion folder (HOARD_VCC_DIR), never a real one."""
import gzip
import io
import json
import os
import shutil
import sys
import tarfile
import tempfile
import unittest
from tests.isolation import IsolatedTestCase
import zipfile
from pathlib import Path
from unittest import mock


from hoard.vpm import backup, listing, preload, templates, unity, unity6, unitypackage
from hoard.vpm.project import UnityProject
from hoard.vpm.version import UnityVersion, VersionRange

G1, G2, G3, G4 = "a" * 32, "b" * 32, "c" * 32, "d" * 32


def make_unitypackage(assets: dict, raw_paths: dict | None = None) -> bytes:
    """{guid: (path, bytes or None for a folder)}; raw_paths: {guid: pathname bytes as written}."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        def add(name, data):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
        for guid, (path, data) in assets.items():
            add(f"{guid}/pathname", (raw_paths or {}).get(guid, path.encode()))
            add(f"{guid}/asset.meta", b"fileFormatVersion: 2\nguid: " + guid.encode() + b"\n")
            if data is not None:
                add(f"{guid}/asset", data)
            add(f"{guid}/preview.png", b"\x89PNG not really")
    return gzip.compress(buf.getvalue())


SAMPLE = {G1: ("Assets/Creator", None), G2: ("Assets/Creator/Hoodie.prefab", b"%YAML 1.1\nprefab"),
          G3: ("Assets/Creator/Textures/hoodie.png", b"\x89PNGpicture")}


class Temp(IsolatedTestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.vcc = self.tmp / "VRChatCreatorCompanion"
        patch = mock.patch.dict(os.environ, {"HOARD_VCC_DIR": str(self.vcc), "HOARD_DATA_DIR": str(self.tmp / "Hoard")})
        patch.start()
        self.addCleanup(patch.stop)

    def project(self, name="Project") -> Path:
        p = self.tmp / name
        for sub in ("Assets", "Packages", "ProjectSettings"):
            (p / sub).mkdir(parents=True)
        (p / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.22f1\n")
        return p


class Placing(Temp):
    def test_into_a_new_project(self):
        p = self.project()
        r = unitypackage.place(p, io.BytesIO(make_unitypackage(SAMPLE)))
        self.assertEqual(r.placed, 3)
        self.assertEqual((p / "Assets/Creator/Hoodie.prefab").read_bytes(), b"%YAML 1.1\nprefab")
        self.assertIn(G3, (p / "Assets/Creator/Textures/hoodie.png.meta").read_text())
        self.assertTrue((p / "Assets/Creator.meta").is_file())
        self.assertEqual([x.name for x in (p / "Library").iterdir()], [], "nothing left in Library")

    def test_nothing_already_there_is_replaced(self):
        p = self.project()
        (p / "Assets/Creator").mkdir()
        (p / "Assets/Creator/Hoodie.prefab").write_text("my edited prefab")
        (p / "Assets/Creator/Hoodie.prefab.meta").write_text(f"guid: {G2}\n")
        (p / "Assets/Moved.png").write_text("moved by me")
        (p / "Assets/Moved.png.meta").write_text(f"guid: {G3}\n")
        (p / "Assets/Taken.cs").write_text("mine")
        (p / "Assets/Taken.cs.meta").write_text(f"guid: {'e' * 32}\n")
        pkg = dict(SAMPLE, **{G4: ("Assets/Taken.cs", b"theirs")})
        r = unitypackage.place(p, io.BytesIO(make_unitypackage(pkg)), unitypackage.project_guids(p))
        self.assertEqual((r.placed, r.skipped_same, r.skipped_taken), (1, 2, 1))
        self.assertEqual((p / "Assets/Creator/Hoodie.prefab").read_text(), "my edited prefab")
        self.assertEqual((p / "Assets/Taken.cs").read_text(), "mine")
        self.assertFalse((p / "Assets/Creator/Textures/hoodie.png").exists(), "its GUID is already in the project")

    def test_managed_baseline_detects_local_asset_and_meta_edits(self):
        from hoard.vpm import managed
        p = self.project()
        result = unitypackage.place(p, io.BytesIO(make_unitypackage(SAMPLE)))
        managed.record(p, result.baselines)
        record = managed.load(p)[G2]
        self.assertTrue(managed.unchanged(p, record))
        asset = p / record["path"]
        original = asset.read_bytes()
        asset.write_bytes(b"my edited prefab")
        self.assertFalse(managed.unchanged(p, record))
        asset.write_bytes(original)
        Path(str(asset) + ".meta").write_text("edited metadata")
        self.assertFalse(managed.unchanged(p, record))
        self.assertIsNone(managed.safe_file(p, "Assets/../outside.txt"))
        self.assertIsNone(managed.safe_file(p, "Packages/asset.txt"))

    def test_managed_update_preserves_local_edits_and_rolls_back_on_failure(self):
        from hoard.vpm import managed
        p = self.project()
        initial = unitypackage.place(p, io.BytesIO(make_unitypackage(SAMPLE)))
        managed.record(p, initial.baselines, "booth:product")
        staging = self.tmp / "incoming"
        staging.mkdir()
        raw = make_unitypackage({G2: (SAMPLE[G2][0], b"new prefab"), G3: (SAMPLE[G3][0], b"new texture")})
        entries = unitypackage._entries(io.BytesIO(raw), staging)
        texture = p / SAMPLE[G3][0]
        texture.write_bytes(b"my edited texture")
        real_replace = os.replace
        failed = False
        def fail_metadata(src, dest):
            nonlocal failed
            if str(src).endswith(".newmeta") and not failed:
                failed = True
                raise OSError("simulated interrupted replacement")
            return real_replace(src, dest)
        with mock.patch.object(os, "replace", fail_metadata), self.assertRaises(OSError):
            managed.replace_unchanged(p, entries, "booth:product")
        self.assertEqual((p / SAMPLE[G2][0]).read_bytes(), SAMPLE[G2][1])
        self.assertEqual(texture.read_bytes(), b"my edited texture")
        result = managed.replace_unchanged(p, entries, "booth:product")
        self.assertEqual(result, {"updated": 1, "skipped": 1})
        self.assertEqual((p / SAMPLE[G2][0]).read_bytes(), b"new prefab")
        self.assertEqual(texture.read_bytes(), b"my edited texture")
        self.assertTrue(managed.unchanged(p, managed.load(p)[G2]))
        self.assertEqual(managed.replace_unchanged(p, entries, "booth:other"), {"updated": 0, "skipped": 2})

    def test_managed_recovery_refuses_edits_made_after_interruption(self):
        from hoard.vpm import managed
        p = self.project()
        initial = unitypackage.place(p, io.BytesIO(make_unitypackage(SAMPLE)))
        managed.record(p, initial.baselines, "booth:product")
        staging = self.tmp / "incoming"
        staging.mkdir()
        entries = unitypackage._entries(io.BytesIO(make_unitypackage({G2: (SAMPLE[G2][0], b"new prefab")})), staging)
        real_replace = os.replace
        def fail_metadata(src, dest):
            if str(src).endswith(".newmeta"):
                raise OSError("simulated interruption")
            return real_replace(src, dest)
        with mock.patch.object(os, "replace", fail_metadata), mock.patch.object(managed, "recover", side_effect=[False, RuntimeError("recovery interrupted")]), self.assertRaises(RuntimeError):
            managed.replace_unchanged(p, entries, "booth:product")
        target = p / SAMPLE[G2][0]
        target.write_bytes(b"edited after crash")
        with self.assertRaisesRegex(ValueError, "left it untouched"):
            managed.recover(p)
        self.assertEqual(target.read_bytes(), b"edited after crash")
        target.write_bytes(b"new prefab")
        self.assertTrue(managed.recover(p))
        self.assertEqual(target.read_bytes(), SAMPLE[G2][1])
        self.assertTrue(managed.unchanged(p, managed.load(p)[G2]))

    def test_managed_package_update_waits_for_unity_and_rejects_wrong_guid(self):
        from hoard.vpm import managed
        p = self.project()
        initial = unitypackage.place(p, io.BytesIO(make_unitypackage(SAMPLE)))
        managed.record(p, initial.baselines, "booth:product")
        package = self.tmp / "new.unitypackage"
        package.write_bytes(make_unitypackage({G2: (SAMPLE[G2][0], b"updated")}))
        with mock.patch.object(UnityProject, "unity_running", return_value=True), self.assertRaisesRegex(ValueError, "Close Unity"):
            managed.update_file(p, package, "booth:product")
        self.assertEqual((p / SAMPLE[G2][0]).read_bytes(), SAMPLE[G2][1])
        with mock.patch.object(UnityProject, "unity_running", return_value=False):
            self.assertEqual(managed.update_file(p, package, "booth:product"), {"updated": 1, "skipped": 0})
        self.assertEqual((p / SAMPLE[G2][0]).read_bytes(), b"updated")
        wrong = {G2: {"path": SAMPLE[G2][0], "file": package, "meta": b"guid: " + G1.encode() + b"\n"}}
        with self.assertRaisesRegex(ValueError, "different GUID"):
            managed.replace_unchanged(p, wrong, "booth:product")
        self.assertEqual((p / SAMPLE[G2][0]).read_bytes(), b"updated")

    def test_managed_update_with_new_assets_requires_review_before_any_replacement(self):
        from hoard.vpm import managed
        p = self.project()
        initial = unitypackage.place(p, io.BytesIO(make_unitypackage(SAMPLE)))
        managed.record(p, initial.baselines, "booth:product")
        package = self.tmp / "new.unitypackage"
        package.write_bytes(make_unitypackage({G2: (SAMPLE[G2][0], b"new prefab"), G4: ("Assets/New.txt", b"new dependency")}))
        with mock.patch.object(UnityProject, "unity_running", return_value=False), self.assertRaisesRegex(ValueError, "review the new assets"):
            managed.update_file(p, package, "booth:product")
        self.assertEqual((p / SAMPLE[G2][0]).read_bytes(), SAMPLE[G2][1])
        self.assertFalse((p / "Assets/New.txt").exists())

    def test_legacy_import_is_adopted_only_when_content_and_metadata_match_package(self):
        from hoard.vpm import managed
        p = self.project()
        unitypackage.place(p, io.BytesIO(make_unitypackage(SAMPLE)))
        package = self.tmp / "old.unitypackage"
        package.write_bytes(make_unitypackage(SAMPLE))
        edited = p / SAMPLE[G3][0]
        edited.write_bytes(b"my modified texture")
        with mock.patch.object(UnityProject, "unity_running", return_value=False):
            managed.update_file(p, package, "booth:product")
        records = managed.load(p)
        self.assertIn(G2, records)
        self.assertNotIn(G3, records)
        self.assertEqual(records[G2]["source"], "booth:product")
        package.write_bytes(make_unitypackage({G2: (SAMPLE[G2][0], b"next version")}))
        with mock.patch.object(UnityProject, "unity_running", return_value=False):
            self.assertEqual(managed.update_file(p, package, "booth:product")["updated"], 1)
        self.assertEqual((p / SAMPLE[G2][0]).read_bytes(), b"next version")
        self.assertEqual(edited.read_bytes(), b"my modified texture")

    def test_existing_file_without_meta_is_never_overwritten_or_adopted(self):
        p = self.project()
        target = p / "Assets/Existing.txt"
        target.write_bytes(b"my file without a meta")
        result = unitypackage.place(p, io.BytesIO(make_unitypackage({G1: ("Assets/Existing.txt", b"replacement")})), {})
        self.assertEqual(result.skipped_taken, 1)
        self.assertEqual(target.read_bytes(), b"my file without a meta")
        self.assertEqual(result.baselines, {})

    def test_bad_packages_place_nothing(self):
        for name, raw in (("traversal", b"Assets/../../evil.txt"), ("absolute", b"/etc/evil"),
                          ("banned", b"Assets/a:b.txt"), ("dot", b"Assets/./x")):
            with self.subTest(name):
                p = self.project(name)
                with self.assertRaises(unitypackage.NotAPackage):
                    unitypackage.place(p, io.BytesIO(make_unitypackage({G1: ("x", b"evil")}, {G1: raw})))
                self.assertFalse(any((p / "Assets").iterdir()))
                self.assertFalse((self.tmp / "evil.txt").exists())
        p = self.project("other")
        r = unitypackage.place(p, io.BytesIO(make_unitypackage({G1: ("ProjectSettings/x.asset", b"x")})))
        self.assertEqual(r.placed, 0, "only Assets and Packages")
        with self.assertRaises(unitypackage.NotAPackage):
            unitypackage.place(p, io.BytesIO(b"not gzip at all"))

    def test_a_pathname_cut_at_its_line_break(self):
        p = self.project()
        unitypackage.place(p, io.BytesIO(make_unitypackage({G1: ("x", b"1")}, {G1: b"Assets/A.txt\n00"})))
        self.assertEqual((p / "Assets/A.txt").read_bytes(), b"1")

    def test_from_inside_a_zip(self):
        p = self.project()
        z = self.tmp / "product.zip"
        with zipfile.ZipFile(z, "w") as zf:
            zf.writestr("Hoodie/Hoodie.unitypackage", make_unitypackage(SAMPLE))
        self.assertEqual(unitypackage.place_file(p, z, "Hoodie/Hoodie.unitypackage").placed, 3)


class Templates(Temp):
    def test_builtin_templates_are_all_there(self):
        for kind in ("avatars", "worlds"):
            for u in templates.VRCHAT_UNITY:
                self.assertTrue((templates.BUILTIN / f"{kind}-{u}.tar.gz").is_file(), (kind, u))
        self.assertTrue((templates.BUILTIN / "LICENSE-vrc-get.txt").is_file())

    def test_create_from_avatars(self):
        p = templates.create(self.vcc, ["2022.3.22f1"], templates.AVATARS, self.tmp / "Projects", "My Avatar",
                             UnityVersion.parse("2022.3.22f1"), {"nadena.dev.modular-avatar": VersionRange.parse("^1.10.0")})
        self.assertEqual(str(p.unity), "2022.3.22f1")
        self.assertEqual(set(p.dependencies), {"com.vrchat.avatars", "nadena.dev.modular-avatar"})
        settings = (p.folder / "ProjectSettings" / "ProjectSettings.asset").read_text()
        self.assertIn('productName: "My Avatar"', settings)
        self.assertNotIn("productGUID: 00000000000000000000000000000000", settings)
        self.assertTrue((p.folder / "Packages" / "manifest.json").is_file())

    def test_blank_and_names(self):
        p = templates.create(self.vcc, ["6000.0.23f1"], templates.BLANK, self.tmp, "Blank One", UnityVersion.parse("6000.0.23f1"))
        self.assertEqual((p.folder / "ProjectSettings" / "ProjectVersion.txt").read_text(), "m_EditorVersion: 6000.0.23f1\n")
        for bad in ("", "CON", "a/b", "a:b", "..", "x" * 300, "name."):
            self.assertIsNotNone(templates.check_name(self.tmp, bad)[0], bad)
        self.assertEqual(templates.check_name(self.tmp, "Blank One")[0], "A folder with that name is already there.")
        with self.assertRaises(templates.TemplateError):
            templates.create(self.vcc, [], templates.AVATARS, self.tmp, "Wrong Unity", UnityVersion.parse("6000.0.23f1"))
        self.assertFalse((self.tmp / "Wrong Unity").exists(), "nothing is left of a project that couldn't be made")

    def test_alcom_templates(self):
        pkg = self.tmp / "Extra.unitypackage"
        pkg.write_bytes(make_unitypackage(SAMPLE))
        folder = self.vcc / "vrc-get" / "templates"
        folder.mkdir(parents=True)
        data = templates.write_alcomtemplate("With MA", templates.AVATARS, {"nadena.dev.modular-avatar": VersionRange.parse("1.x")},
                                             [str(pkg)], unity="2022.x.x")
        (folder / "with-ma.alcomtemplate").write_bytes(data)
        listed = {t["name"]: t for t in templates.templates(self.vcc, [])}
        mine = listed["With MA"]
        self.assertEqual((mine["kind"], mine["available"]), ("alcom", True))
        self.assertEqual(mine["unity"], ["2022.3.22f1", "2022.3.6f1"], "only the base's 2022 versions")
        p = templates.create(self.vcc, [], mine["id"], self.tmp, "From ALCOM", UnityVersion.parse("2022.3.22f1"))
        self.assertEqual(set(p.dependencies), {"com.vrchat.avatars", "nadena.dev.modular-avatar"})
        self.assertTrue((p.folder / "Assets/Creator/Hoodie.prefab").is_file())
        for bad in (b"{}", b'{"$type": "other"}', json.dumps({"$type": templates.MAGIC, "formatVersion": "2.0", "base": "x"}).encode()):
            with self.assertRaises(templates.TemplateError):
                templates.parse_alcomtemplate(bad)


    def test_a_templates_packages_never_overwrite_each_other(self):
        first, second = self.tmp / "First.unitypackage", self.tmp / "Second.unitypackage"
        first.write_bytes(make_unitypackage({G1: ("Assets/Shared/a.mat", b"first")}))
        second.write_bytes(make_unitypackage({G2: ("Assets/Shared/a.mat", b"second")}))
        folder = self.vcc / "vrc-get" / "templates"
        folder.mkdir(parents=True)
        (folder / "two.alcomtemplate").write_bytes(templates.write_alcomtemplate(
            "Two", templates.AVATARS, {}, [str(first), str(second)], unity="2022.x.x"))
        two = {t["name"]: t for t in templates.templates(self.vcc, [])}["Two"]
        p = templates.create(self.vcc, [], two["id"], self.tmp, "Two Packages", UnityVersion.parse("2022.3.22f1"))
        self.assertEqual((p.folder / "Assets/Shared/a.mat").read_bytes(), b"first")
        self.assertIn(G1, (p.folder / "Assets/Shared/a.mat.meta").read_text())


class Unity6(Temp):
    """Issue #442: which Unity a project is for once it's been moved to Unity 6, and the parts of the move."""

    def note(self, project, **changes):
        (project / "Library").mkdir(exist_ok=True)
        (project / "Library" / "VRCProjectUpgradeMarker.json").write_text(json.dumps(
            {"upgradedFrom": {"full": "2022.3.22f1", "major": 2022, "minor": 3, "patch": 22}, "wizardCompleted": False,
             "sceneList": [], "upgradedScenes": None, **changes}))
        self.sdk(project, "6000.0")

    def sdk(self, project, for_unity):
        base = project / "Packages" / "com.vrchat.base"
        base.mkdir(parents=True, exist_ok=True)
        (base / "package.json").write_text(json.dumps({"name": "com.vrchat.base", "version": "3.0.0", "unity": for_unity}))

    def test_a_project_moved_and_not_opened_yet_is_unity_6s(self):
        from hoard.vpm.project import read_unity_version, summary
        p = self.project()
        version = p / "ProjectSettings" / "ProjectVersion.txt"
        version.write_text("m_EditorVersion: 2022.3.22f1\n")
        self.assertEqual(str(read_unity_version(p)[0]), "2022.3.22f1")
        self.note(p)
        self.assertEqual([str(x) for x in read_unity_version(p)], [unity6.VERSION, unity6.REVISION])
        self.assertEqual(summary(p)["unity"], unity6.VERSION, "in the list too")
        self.sdk(p, "2022.3")   # (its backup from before the move, unpacked over it: the note is still in Library)
        self.assertEqual(str(read_unity_version(p)[0]), "2022.3.22f1", "Unity 2022's again")
        self.sdk(p, "6000.0")
        version.write_text("m_EditorVersion: 6000.0.70f1\n")   # (Unity has opened it, a newer one: it says which)
        self.assertEqual(str(read_unity_version(p)[0]), "6000.0.70f1")
        version.write_text("m_EditorVersion: 2022.3.22f1\n")
        for other in ({"wizardCompleted": True}, {"upgradedFrom": {"full": "2022.3.6f1"}}, {"upgradedFrom": None}):
            self.note(p, **other)
            self.assertEqual(str(read_unity_version(p)[0]), "2022.3.22f1", other)
        (p / "Library" / "VRCProjectUpgradeMarker.json").write_text("{")
        self.assertEqual(str(read_unity_version(p)[0]), "2022.3.22f1", "a note that can't be read is none")

    def test_the_note_names_every_scene(self):
        p = self.project()
        (p / "Assets" / "Scenes").mkdir(parents=True)
        for name, guid in (("Main.unity", G1), ("Scenes/Club.UNITY", G2), ("Scenes/Gone.unity", "f" * 32), ("a.mat", "e" * 32)):
            (p / "Assets" / (name + ".meta")).write_text(f"fileFormatVersion: 2\nguid: {guid}\n")
            if "Gone" not in name:   # (a scene deleted outside Unity leaves its .meta: not a scene any more)
                (p / "Assets" / name).write_text("x")
        unity6.mark(p, UnityVersion.parse("2022.3.22f1"))
        note = json.loads((p / "Library" / "VRCProjectUpgradeMarker.json").read_text("utf-8"))
        self.assertEqual(note, {"upgradedFrom": {"full": "2022.3.22f1", "major": 2022, "minor": 3, "patch": 22},
                                "wizardCompleted": False, "sceneList": [G1, G2], "upgradedScenes": None})

    def test_unitys_own_packages(self):
        p = self.project()
        path = p / "Packages" / "manifest.json"
        path.write_text(json.dumps({"dependencies": {"com.unity.ide.vscode": "1.2.5", "com.unity.ugui": "1.0.0", "z.mine": "file:../z"},
                                    "scopedRegistries": [1]}))
        self.assertEqual(unity6.tidy(p), ["com.unity.ide.vscode"])
        self.assertEqual(json.loads(path.read_text("utf-8")),
                         {"dependencies": {"com.unity.ugui": "1.0.0", "z.mine": "file:../z"}, "scopedRegistries": [1]}, "the rest is kept")
        self.assertEqual(unity6.tidy(p), [], "nothing left to take out")

    def test_a_new_project_for_it(self):
        for kind, sdk in ((templates.AVATARS, "com.vrchat.avatars"), (templates.WORLDS, "com.vrchat.worlds")):
            p = templates.create(self.vcc, [], kind, self.tmp, sdk, unity6.UNITY)
            self.assertEqual((str(p.unity), p.revision, set(p.dependencies)), (unity6.VERSION, unity6.REVISION, {sdk}))
            self.assertEqual((p.upm["com.unity.ugui"], "com.unity.textmeshpro" in p.upm), ("2.0.0", False))
            self.assertIn("com.unity.modules.physics", p.upm, "what both have stays")
        listed = {t["id"]: t["unity"] for t in templates.templates(self.vcc, [])}
        self.assertEqual((listed[templates.AVATARS][0], listed[templates.AVATARS][-1]), ("2022.3.22f1", unity6.VERSION),
                         "offered, and never what a new project starts with")

    def test_a_copy_of_a_project(self):
        p = self.project("Rusk")
        for name in ("Assets/a.txt", "Library/cache.bin", "Temp/x", ".git/HEAD", "Packages/own/package.json"):
            (p / name).parent.mkdir(parents=True, exist_ok=True)
            (p / name).write_text(name)
        shared = self.tmp / "Shared"
        shared.mkdir()
        try:
            (p / "Assets" / "Shared").symlink_to(shared, target_is_directory=True)
            self.assertEqual(unity6.links(p), ["Assets/Shared"], "said, as the copy leaves it out")
        except OSError:   # (Windows without the right to make links)
            self.assertEqual(unity6.links(p), [])
        dest = self.tmp / "Rusk Unity 6"
        self.assertGreaterEqual(unity6.copy(p, dest), 2)
        self.assertEqual(sorted(x.name for x in dest.iterdir() if x.name in ("Assets", "Library", "Temp", ".git", "Packages")), ["Assets", "Packages"])
        self.assertEqual((dest / "Assets" / "a.txt").read_text(), "Assets/a.txt")
        self.assertFalse((dest / "Assets" / "Shared").exists())
        with self.assertRaises(FileExistsError):
            unity6.copy(p, dest)
        self.assertTrue((dest / "Assets" / "a.txt").is_file(), "a folder that's there is never touched")
        with mock.patch.object(unity6.shutil, "copy2", side_effect=PermissionError(13, "in use")), self.assertRaises(OSError):
            unity6.copy(p, self.tmp / "Half")
        self.assertFalse((self.tmp / "Half").exists(), "nothing is left of one that couldn't be made")


class ProjectList(Temp):
    def test_add_and_remove_keep_one_list(self):
        self.vcc.mkdir()
        (self.vcc / "settings.json").write_text(json.dumps({"userProjects": ["/a/One"], "other": True}))
        p = self.project("Two")
        listing.add(str(p))
        saved = json.loads((self.vcc / "settings.json").read_text())
        self.assertEqual(saved["userProjects"], [str(p), "/a/One"])
        self.assertTrue(saved["other"])
        shown = listing.projects()
        two = next(x for x in shown if x["path"] == str(p))
        self.assertEqual((two["name"], two["exists"], two["unity"]), ("Two", True, "2022.3.22f1"))
        self.assertFalse(next(x for x in shown if x["path"] == "/a/One")["exists"])
        self.assertTrue(listing.remove("/a/One"))
        self.assertEqual(json.loads((self.vcc / "settings.json").read_text())["userProjects"], [str(p)])

    def test_with_no_list_in_settings_the_database_is_kept_whole(self):
        self.vcc.mkdir()
        (self.vcc / "settings.json").write_text("{}")
        (self.vcc / "vcc.liteDb").write_bytes(gzip.decompress((Path(__file__).parent / "data" / "vcc-sample.liteDb.gz").read_bytes()))
        self.assertEqual(len(listing.projects()), 41)
        listing.add(str(self.project("New")))
        saved = json.loads((self.vcc / "settings.json").read_text())["userProjects"]
        self.assertEqual(len(saved), 42, "every project the database had, and the new one")
        self.assertEqual(saved[0], str(self.tmp / "New"))

    def test_notes(self):
        listing.note("/x/P", favorite=True)
        listing.add_preloaded("/x/P", [{"tag_key": "booth/hoodie", "file": "Hoodie.unitypackage", "name": "Hoodie"}])
        listing.add_preloaded("/x/P", [{"tag_key": "booth/hoodie", "file": "Hoodie.unitypackage", "name": "Hoodie"}])
        state = listing.load_state()["projects"][listing._key("/x/P")]
        self.assertTrue(state["favorite"])
        self.assertEqual(len(state["preloaded"]), 1)

    def test_folders_and_tags(self):
        """Issue #190: a project's folder and tags on Hoard's list, as you name them; its favourite stays."""
        self.vcc.mkdir()
        project = str(self.project("Rusk"))
        (self.vcc / "settings.json").write_text(json.dumps({"userProjects": [project]}))
        listing.note(project, favorite=True)
        listing.organize(project, folder="  Avatars <b>", tags=["Quest", "PC", "quest", "#", 5])
        (got,) = listing.projects()
        self.assertEqual((got["folder"], got["tags"], got["favorite"]), ("Avatars <b>", ["quest", "pc"], True))
        self.assertEqual(got["packages"], [], "no vpm-manifest: none")
        (Path(project) / "Packages" / "vpm-manifest.json").write_text(json.dumps({"dependencies": {
            "com.vrchat.avatars": {"version": "3.7.0"}, "jp.lilxyzw.liltoon": {"version": "1.8.5"}},
            "locked": {"com.vrchat.base": {"version": "3.7.0"}}}))
        self.assertEqual(listing.projects()[0]["packages"], ["com.vrchat.avatars", "jp.lilxyzw.liltoon"],
                         "issue #375: what it asks for itself, not what comes with them")
        listing.organize(project, tags=["winter"])
        self.assertEqual(listing.projects()[0]["folder"], "Avatars <b>", "the folder stays as it was")
        listing.organize(project, folder="", tags=[])
        self.assertEqual((listing.projects()[0]["folder"], listing.projects()[0]["tags"]), (None, []))
        listing.organize(project, tags=[f"t{n}" for n in range(30)])
        self.assertEqual(len(listing.projects()[0]["tags"]), listing.MAX_PROJECT_TAGS)
        counted = []   # issue #200: each project counted as it's read, for Projects' splash
        listing.projects(progress=lambda total: counted.append(total) or counted.append)
        self.assertEqual(counted, [1, 1])


class Library(Temp):
    def asset(self, files: dict, **extra) -> dict:
        folder = self.tmp / "downloads" / "Booth" / "Product"
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            (folder / name).write_bytes(data)
        return {"abs_folder": str(folder), "name": "Product", "store": "Booth", "tag_key": "booth/product",
                "files": [{"path": n, "size": len(d)} for n, d in files.items()], **extra}

    def zipped(self, members: dict) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            for name, data in members.items():
                zf.writestr(name, data)
        return buf.getvalue()

    def test_what_a_product_holds(self):
        vpm = self.zipped({"package.json": json.dumps({"name": "com.creator.tool", "version": "1.2.0", "displayName": "Tool"}),
                           "Editor/Tool.cs": "//"})
        a = self.asset({"Avatar.unitypackage": make_unitypackage(SAMPLE),
                        "Outfits.zip": self.zipped({"Outfits/PC.unitypackage": make_unitypackage(SAMPLE),
                                                    "Outfits/Quest.unitypackage": make_unitypackage(SAMPLE),
                                                    "Outfits/tool-1.2.0.zip": vpm, "readme.txt": "hi"}),
                        "Wrapped.zip": self.zipped({"com.creator.tool/package.json": json.dumps({"name": "com.creator.tool", "version": "1.3.0"})})})
        found = preload.contents(a)
        kinds = [(c["kind"], c["file"], c["member"], c.get("package")) for c in found]
        self.assertIn(("unitypackage", "Avatar.unitypackage", None, None), kinds)
        self.assertIn(("unitypackage", "Outfits.zip", "Outfits/Quest.unitypackage", None), kinds)
        self.assertIn(("vpm", "Outfits.zip", "Outfits/tool-1.2.0.zip", "com.creator.tool"), kinds)
        self.assertIn(("vpm", "Wrapped.zip", None, "com.creator.tool"), kinds)
        sizes = {(c["file"], c["member"]): c["size"] for c in found}   # each one's size, as packed (issue #199)
        self.assertEqual(sizes[("Avatar.unitypackage", None)], len(make_unitypackage(SAMPLE)))
        self.assertEqual(sizes[("Outfits.zip", "Outfits/tool-1.2.0.zip")], len(vpm))
        self.assertGreater(sizes[("Wrapped.zip", None)], 0)

    def test_putting_it_in(self):
        vpm = self.zipped({"tool/package.json": json.dumps({"name": "com.creator.tool", "version": "1.2.0",
                                                            "vpmDependencies": {"nadena.dev.ndmf": "^1.0.0"}}),
                           "tool/Editor/Tool.cs": "//", "tool/../../escape.txt": "x"})
        a = self.asset({"Avatar.unitypackage": make_unitypackage(SAMPLE), "Tool.zip": vpm})
        p = self.project()
        picks = [(a, c) for c in preload.contents(a)]
        done = preload.apply(p, picks)
        self.assertEqual(done["placed"], 3)
        from hoard.vpm import managed
        self.assertTrue(managed.unchanged(p, managed.load(p)[G2]))
        self.assertEqual(done["failed"][0]["what"], "Product: com.creator.tool", "the package with an escaping file isn't added")
        self.assertFalse((p / "Packages" / "com.creator.tool").exists())
        good = self.zipped({"tool/package.json": json.dumps({"name": "com.creator.tool", "version": "1.2.0",
                                                             "vpmDependencies": {"nadena.dev.ndmf": "^1.0.0"}}),
                            "tool/Editor/Tool.cs": "//"})
        a = self.asset({"Tool.zip": good})
        done = preload.apply(p, [(a, c) for c in preload.contents(a)])
        self.assertEqual(done["packages"], [{"name": "com.creator.tool", "label": "com.creator.tool", "result": "added"}])
        self.assertEqual((p / "Packages/com.creator.tool/Editor/Tool.cs").read_text(), "//")
        project = UnityProject.load(p)
        self.assertEqual([(n, x.name) for n, x in project.unlocked], [("com.creator.tool", "com.creator.tool")])
        again = preload.apply(p, [(a, c) for c in preload.contents(a)])
        self.assertEqual(again["packages"][0]["result"], "already-there")

    def test_products_in_a_new_project_never_overwrite_each_other_or_its_packages(self):
        p = self.project()
        (p / "Packages/com.vrchat.base").mkdir()
        (p / "Packages/com.vrchat.base/package.json").write_text('{"name": "com.vrchat.base"}')
        (p / "Packages/com.vrchat.base/package.json.meta").write_text(f"guid: {'f' * 32}\n")
        first = self.asset({"First.unitypackage": make_unitypackage({G1: ("Assets/Shared/a.mat", b"first")})})
        second = self.asset({"Second.unitypackage": make_unitypackage(
            {G2: ("Assets/Shared/a.mat", b"second"), G3: ("Packages/com.vrchat.base/package.json", b"{}")})})
        done = preload.apply(p, [(first, c) for c in preload.contents(first) if c["file"] == "First.unitypackage"]
                             + [(second, c) for c in preload.contents(second) if c["file"] == "Second.unitypackage"])
        self.assertEqual((done["placed"], done["in_the_way"]), (1, 2))
        self.assertEqual((p / "Assets/Shared/a.mat").read_bytes(), b"first")
        self.assertIn(G1, (p / "Assets/Shared/a.mat.meta").read_text())
        self.assertEqual((p / "Packages/com.vrchat.base/package.json").read_text(), '{"name": "com.vrchat.base"}')

    def test_tools_as_packages(self):
        from hoard import needs
        for key in needs.known()["tools"]:
            self.assertIn(key, preload.TOOL_PACKAGES, f"{key}: which VPM package provides it?")
        self.assertEqual(preload.suggested_packages(["modular-avatar"])[0]["package"], "nadena.dev.modular-avatar")


class Backups(Temp):
    def test_backup_leaves_out_what_unity_rebuilds(self):
        p = self.project()
        (p / "Assets" / "a.txt").write_text("a")
        for junk in ("Library/big.bin", "Temp/x", "Logs/l.txt", "obj/o", "Library-Android/x"):
            (p / junk).parent.mkdir(parents=True, exist_ok=True)
            (p / junk).write_text("junk")
        (p / "Packages" / "com.vrchat.base").mkdir()
        (p / "Packages" / "com.vrchat.base" / "package.json").write_text("{}")
        out = backup.back_up(p, self.tmp / "Backups", {"com.vrchat.base"})
        with zipfile.ZipFile(out) as zf:
            names = set(zf.namelist())
        self.assertEqual(names, {"Assets/a.txt", "ProjectSettings/ProjectVersion.txt"})
        self.assertTrue(out.name.startswith("Project-") and out.suffix == ".zip")
        self.assertEqual([b["path"] for b in backup.found(self.tmp / "Backups")], [str(out)], "a new backup is listed")

    def test_git_history_left_out_unless_kept(self):
        """A backup leaves .git out (it can be most of a project), but one made before a delete keeps it: the
        project's history is never lost with it (and a worktree's .git file likewise)."""
        p = self.project()
        (p / ".git" / "refs").mkdir(parents=True)
        (p / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
        out = backup.back_up(p, self.tmp / "Backups")
        with zipfile.ZipFile(out) as zf:
            self.assertFalse([n for n in zf.namelist() if n.startswith(".git")])
        kept = backup.back_up(p, self.tmp / "Kept", keep_git=True)
        with zipfile.ZipFile(kept) as zf:
            self.assertIn(".git/HEAD", zf.namelist())

    def test_files_that_cant_be_read_are_named(self):
        p = self.project()
        (p / "Assets" / "a.txt").write_text("a")
        (p / "Assets" / "locked.png").write_text("held open by Unity")
        real = zipfile.ZipFile.write
        def write(zf, full, name=None, *a, **k):
            if name == "Assets/locked.png":
                raise PermissionError(13, "in use")
            return real(zf, full, name, *a, **k)
        skipped = []
        with mock.patch.object(zipfile.ZipFile, "write", write):
            out = backup.back_up(p, self.tmp / "Backups", skipped=skipped)
        self.assertEqual(skipped, ["Assets/locked.png"])
        with zipfile.ZipFile(out) as zf:
            self.assertNotIn("Assets/locked.png", zf.namelist())

    def test_a_backups_folder_in_the_project_is_left_out(self):
        p = self.project()
        (p / "Assets" / "a.txt").write_text("a")
        self.backups(p / "Backups", "Project-2025-01-01T10-00-00.zip")
        out = backup.back_up(p, p / "Backups")
        with zipfile.ZipFile(out) as zf:
            names = set(zf.namelist())
        self.assertEqual(names, {"Assets/a.txt", "ProjectSettings/ProjectVersion.txt"}, "never itself or the one before")

    def backups(self, folder: Path, *names: str) -> list[Path]:
        folder.mkdir(parents=True, exist_ok=True)
        out = []
        for n in names:
            (folder / n).write_bytes(b"PK\x05\x06" + bytes(18) + n.encode())
            out.append(folder / n)
        return out

    def test_the_panel_lists_backups_and_which_are_old(self):
        """The backup manager: the newest few of each project are kept, the rest are old once they're old enough;
        only zips named as a backup are listed."""
        f = self.tmp / "Backups"
        self.backups(f, *[f"Avatar-2025-0{m}-01T10-00-00.zip" for m in range(1, 6)], "World-2025-01-01T10-00-00.zip",
                     "notes.zip", "Avatar.zip", "Avatar-2025-07-01T10-00-00.zip.part")
        (f / "Sub-2025-01-01T10-00-00.zip").mkdir()
        found = backup.found(f)
        self.assertEqual([b["name"] for b in found][:2], ["Avatar-2025-05-01T10-00-00.zip", "Avatar-2025-04-01T10-00-00.zip"])
        self.assertEqual(len(found), 6, "only zips named <project>-<date>T<time>.zip")
        self.assertEqual((found[0]["project"], found[0]["when"]), ("Avatar", "2025-05-01T10:00:00"))
        now = 1767225600   # 2026-01-01
        old = {b["name"] for b in backup.mark_old(found, keep=3, days=30, now=now) if b["old"]}
        self.assertEqual(old, {"Avatar-2025-01-01T10-00-00.zip", "Avatar-2025-02-01T10-00-00.zip"},
                         "past the newest three of Avatar; World's only one stays")
        self.assertFalse(any(b["old"] for b in backup.mark_old(found, keep=3, days=365, now=now)), "not old enough yet")
        view = backup.overview(f, None, 3, 30)
        self.assertEqual((view["keep"], view["days"], len(view["backups"])), (3, 30, 6))
        self.assertIn("free", view["room"])

    def test_only_backups_can_be_deleted_or_moved(self):
        """What a page asks to delete or move is checked: a backup-named zip, directly in the backups folder or the
        one old ones were moved to, and not a link."""
        f, away = self.tmp / "Backups", self.tmp / "Elsewhere"
        a, b = self.backups(f, "Avatar-2025-01-01T10-00-00.zip", "Avatar-2025-02-01T10-00-00.zip")
        (other,) = self.backups(self.tmp / "Other", "Avatar-2025-03-01T10-00-00.zip")
        self.assertEqual(backup.chosen([str(a)], [f, None]), [a])
        for bad in (str(other), str(f / "notes.zip"), "Avatar-2025-01-01T10-00-00.zip", str(f / ".." / "Other" / other.name)):
            with self.assertRaises(ValueError, msg=bad):
                backup.chosen([bad], [f, None])
        (f / "notes.zip").write_bytes(b"x")
        with self.assertRaises(ValueError):
            backup.chosen([str(f / "notes.zip")], [f])
        if hasattr(os, "symlink"):
            try:
                os.symlink(other, f / "Link-2025-04-01T10-00-00.zip")
            except OSError:
                pass
            else:
                with self.assertRaises(ValueError, msg="a link"):
                    backup.chosen([str(f / "Link-2025-04-01T10-00-00.zip")], [f])
        count, freed, problems = backup.move([a], away)
        self.assertEqual((count, problems), (1, []))
        self.assertFalse(a.exists())
        self.assertTrue((away / a.name).is_file())
        self.assertEqual(freed, (away / a.name).stat().st_size)
        self.assertEqual(backup.chosen([str(away / a.name)], [f, away]), [away / a.name], "a moved one, there")
        (away / b.name).write_bytes(b"already here")
        count, _, problems = backup.move([b], away)
        self.assertEqual(count, 0)
        self.assertTrue(b.exists(), "one already there by that name is left, and this one kept")
        self.assertIn("already", problems[0])
        self.assertEqual(backup.delete([b])[0], 1)
        self.assertFalse(b.exists())
        self.assertFalse(list(away.glob("*.part")), "no half-made copy left")

    def test_a_drive_low_on_room(self):
        with mock.patch("shutil.disk_usage", return_value=mock.Mock(free=5 << 30, total=500 << 30)):
            self.assertTrue(backup.room(self.tmp)["low"], "under 10 GB")
        with mock.patch("shutil.disk_usage", return_value=mock.Mock(free=40 << 30, total=500 << 30)):
            self.assertTrue(backup.room(self.tmp)["low"], "under 10%")
        with mock.patch("shutil.disk_usage", return_value=mock.Mock(free=200 << 30, total=500 << 30)):
            self.assertFalse(backup.room(self.tmp / "not made yet")["low"])

    def test_the_rule_is_kept(self):
        self.assertEqual(listing.backup_prefs(), {"keep": 3, "days": 30, "moved_to": ""})
        listing.set_backup_prefs(keep=5, days=90, moved_to=str(self.tmp / "E"))
        self.assertEqual(listing.backup_prefs(), {"keep": 5, "days": 90, "moved_to": str(self.tmp / "E")})
        listing.set_backup_prefs(keep=4)   # not one of the choices
        self.assertEqual(listing.backup_prefs()["keep"], 3)


class Editors(Temp):
    def test_found_in_hubs_folder_and_located_ones(self):
        hub = self.tmp / "Hub" / "Editor"
        for v in ("2022.3.22f1", "2019.4.31f1", "2022.3.22f1-x86_64", "not-a-version"):
            exe = unity.editor_in(hub / v)
            exe.parent.mkdir(parents=True, exist_ok=True)
            exe.touch() if sys.platform != "darwin" else exe.mkdir(parents=True)
        located = self.tmp / "Elsewhere" / "Unity"
        located.parent.mkdir()
        located.touch()
        data = self.tmp / "hubdata"
        data.mkdir()
        (data / "editors-v2.json").write_text(json.dumps({"data": [{"version": "6000.0.23f1", "location": [str(located)]}]}))
        with mock.patch.object(unity, "_hub_install_folder", return_value=hub), \
                mock.patch.object(unity, "_hub_user_data", return_value=data):
            found = unity.find_editors([{"Version": "2021.3.0f1", "Path": str(self.tmp / "gone")}])
        self.assertEqual([e["version"] for e in found], ["6000.0.23f1", "2022.3.22f1", "2022.3.22f1", "2019.4.31f1"])
        self.assertEqual(unity.editor_for(UnityVersion.parse("2019.4.31f1"), found)["version"], "2019.4.31f1")
        self.assertIsNone(unity.editor_for(UnityVersion.parse("2021.3.0f1"), found))

    @unittest.skipIf(sys.platform == "win32", "Windows locks differently (checked there by opening the file)")
    def test_open_in_unity(self):
        p = self.project()
        self.assertFalse(unity.project_open_in_unity(p))
        (p / "Temp").mkdir()
        lock = p / "Temp" / "UnityLockFile"
        lock.touch()
        self.assertFalse(unity.project_open_in_unity(p), "left behind by a Unity that's closed")
        import subprocess
        holder = subprocess.Popen([sys.executable, "-c", "import fcntl,sys,time; f=open(sys.argv[1],'r+b'); "
                                   "fcntl.lockf(f, fcntl.LOCK_EX); print('locked', flush=True); time.sleep(30)", str(lock)],
                                  stdout=subprocess.PIPE)
        try:
            holder.stdout.readline()
            self.assertTrue(unity.project_open_in_unity(p))
        finally:
            holder.kill()
            holder.wait()
            holder.stdout.close()


if __name__ == "__main__":
    unittest.main()


class TakingOut(Temp):
    """Issue #378: a product taken out of a project again: only the files Hoard put in for it, by its record of them,
    and those you changed since only when you say so."""

    def put_in(self) -> Path:
        from hoard.vpm import imports, listing, managed
        path = self.project()
        (path / "Assets" / "Mine.prefab").write_bytes(b"the project's own")
        placed = unitypackage.place(path, io.BytesIO(make_unitypackage(SAMPLE)))
        managed.record(path, placed.baselines, "booth:hoodie")
        listing.add_preloaded(str(path), [{"tag_key": "booth:hoodie", "name": "Hoodie", "creator": "Kitsu", "file": "h.unitypackage",
                                           "kind": "unitypackage", "added": ["Assets/Creator", "Packages/com.kitsu.shader"]}])
        imports.note(path, [{"store": "Booth", "name": "Hoodie", "creator": "Kitsu", "file": "h.unitypackage", "added": ["Assets/Creator"]},
                            {"store": "Booth", "name": "Hat", "creator": "Kitsu", "file": "hat.unitypackage", "added": ["Assets/Hat"]}])
        return path

    def test_what_would_go_then_it_goes(self):
        from hoard.vpm import managed
        path = self.put_in()
        (path / "Assets/Creator/Textures/hoodie.png").write_bytes(b"painted over")
        self.assertEqual(managed.take_out_plan(path, "booth:hoodie"),
                         {"unchanged": ["Assets/Creator/Hoodie.prefab"], "changed": ["Assets/Creator/Textures/hoodie.png"], "gone": 0})
        self.assertEqual(managed.take_out_plan(path, "booth:hat"), {"unchanged": [], "changed": [], "gone": 0},
                         "nothing recorded for it: nothing named")
        done = managed.take_out(path, "booth:hoodie")
        self.assertEqual((done["removed"], done["kept"]), (1, ["Assets/Creator/Textures/hoodie.png"]))
        self.assertFalse((path / "Assets/Creator/Hoodie.prefab").exists())
        self.assertFalse((path / "Assets/Creator/Hoodie.prefab.meta").exists())
        self.assertTrue((path / "Assets/Creator/Textures/hoodie.png").exists(), "changed since: kept")
        self.assertEqual(list(managed.load(path).values())[0]["path"], "Assets/Creator/Textures/hoodie.png", "and still recorded")
        done = managed.take_out(path, "booth:hoodie", changed_too=True)
        self.assertEqual((done["removed"], done["kept"]), (1, []))
        self.assertFalse((path / "Assets/Creator").exists(), "the folders it leaves empty go too")
        self.assertFalse((path / "Assets/Creator.meta").exists())
        self.assertEqual((path / "Assets/Mine.prefab").read_bytes(), b"the project's own")
        self.assertEqual(managed.load(path), {})

    def test_the_task_and_the_lists(self):
        import json as _json
        from hoard.vpm import api, imports, listing
        path = self.put_in()
        self.vcc.mkdir()
        (self.vcc / "settings.json").write_text(_json.dumps({"userProjects": [str(path)], "projectBackupPath": str(self.tmp / "Backups")}))
        projects = api.Service()
        with mock.patch.object(UnityProject, "unity_running", return_value=True):
            self.assertTrue(projects.take_out_plan(str(path), "booth:hoodie")["open_in_unity"])
            with self.assertRaises(api.ProjectsError):
                projects._take_out(str(path), "booth:hoodie", backup_first=False, changed_too=False)
        self.assertTrue((path / "Assets/Creator/Hoodie.prefab").exists(), "nothing done while Unity has it open")
        with self.assertRaises(api.ProjectsError):
            projects.take_out_plan(str(path), "booth:not-put-in")
        plan = projects.take_out_plan(str(path), "booth:hoodie")
        self.assertEqual((plan["name"], plan["packages"], plan["open_in_unity"]), ("Hoodie", ["com.kitsu.shader"], False))
        with mock.patch.object(UnityProject, "unity_running", return_value=False):
            said = projects._take_out(str(path), "booth:hoodie", backup_first=True, changed_too=False)
        self.assertIn("Took Hoodie out of Project: 2 files deleted.", said)
        self.assertIn("Its packages (com.kitsu.shader) stay.", said)
        self.assertEqual(len(list((self.tmp / "Backups").glob("Project-*.zip"))), 1, "backed up first")
        self.assertEqual(listing.load_state()["projects"][listing._key(str(path))]["preloaded"], [])
        log = _json.loads(path.joinpath(*imports.LOG_FILE).read_text("utf-8"))["imports"]
        self.assertEqual([e["name"] for e in log], ["Hat"], "Hoard for Unity no longer shows it as in the project")
        self.assertIn("**Hoodie**, by Kitsu (Booth): taken out", (path / imports.NOTE_NAME).read_text("utf-8"))


    def test_nothing_is_taken_out_when_the_backup_couldnt_take_every_file(self):
        """UNITY-3: a file the backup couldn't read (held open, say) left out of it without a word, and the product's
        files deleted after. Now nothing is taken out, the incomplete backup isn't kept, and the files are named."""
        import json as _json
        from hoard.vpm import api, managed
        path = self.put_in()
        self.vcc.mkdir()
        (self.vcc / "settings.json").write_text(_json.dumps({"userProjects": [str(path)], "projectBackupPath": str(self.tmp / "Backups")}))
        real = zipfile.ZipFile.write

        def write(zf, full, name=None, *a, **k):
            if name == "Assets/Creator/Hoodie.prefab":
                raise PermissionError(13, "in use")
            return real(zf, full, name, *a, **k)
        with mock.patch.object(UnityProject, "unity_running", return_value=False), \
                mock.patch.object(zipfile.ZipFile, "write", write), self.assertRaises(api.ProjectsError) as said:
            api.Service()._take_out(str(path), "booth:hoodie", backup_first=True, changed_too=False)
        self.assertEqual(str(said.exception), "Hoodie wasn't taken out of Project: 1 of the project's files couldn't be "
                         "backed up (Assets/Creator/Hoodie.prefab). Close anything that has them open, then try again.")
        self.assertTrue((path / "Assets/Creator/Hoodie.prefab").exists(), "nothing taken out")
        self.assertTrue(managed.load(path), "and still recorded")
        self.assertEqual(list((self.tmp / "Backups").glob("*.zip")), [], "the incomplete backup isn't kept")

class FromABackup(Temp):
    """Issue #386: a new project from a backup: unpacked into a new folder (never over one that's there), its Git
    history back, and on the list."""

    def backed_up(self, git_history: bool):
        from hoard.vpm import api, backup, git as vgit
        path = self.project("Rusk")
        (path / "Assets" / "a.txt").write_text("one")
        (path / "Packages" / "vpm-manifest.json").write_text(json.dumps({"dependencies": {}, "locked": {}}))
        self.vcc.mkdir()
        (self.vcc / "settings.json").write_text(json.dumps({"userProjects": [str(path)], "projectBackupPath": str(self.tmp / "Backups")}))
        history = None
        if git_history:
            import subprocess
            def git(*args):
                subprocess.run(["git", "-C", str(path), "-c", "user.name=Test", "-c", "user.email=test@example.invalid", *args],
                               check=True, capture_output=True)
            git("init", "-q", "-b", "work")
            git("add", "-A")
            git("commit", "-q", "-m", "First")
            history = self.tmp / "h.bundle"
            self.assertTrue(vgit.bundle(path, history))
        out = backup.back_up(path, self.tmp / "Backups", history=history)
        return api.Service(), path, out

    @unittest.skipUnless(shutil.which("git"), "needs Git")
    def test_unpacked_with_its_history_and_listed(self):
        import subprocess
        from hoard.vpm import api, listing
        service, path, out = self.backed_up(git_history=True)
        said = service._from_backup({"backup": str(out), "name": "Rusk again", "location": str(self.tmp)})
        dest = self.tmp / "Rusk again"
        self.assertIn("Made Rusk again from", said)
        self.assertIn("Its Git history is back, on work.", said)
        self.assertEqual((dest / "Assets" / "a.txt").read_text(), "one")
        self.assertFalse((dest / "git-history.bundle").exists(), "the bundle isn't left in the project")
        self.assertFalse(any(self.tmp.glob(".Rusk again.bundle")), "nor beside it")
        log = subprocess.run(["git", "-C", str(dest), "log", "--format=%s"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(log.strip(), "First")
        st = subprocess.run(["git", "-C", str(dest), "status", "--porcelain"], capture_output=True, text=True, check=True).stdout
        self.assertEqual(st.strip(), "", "its files as the last commit has them: no changes")
        self.assertIn(str(dest), listing.shared_paths()[0])
        self.assertEqual((path / "Assets" / "a.txt").read_text(), "one", "the original isn't touched")
        with self.assertRaisesRegex(api.ProjectsError, "already"):
            service._from_backup({"backup": str(out), "name": "Rusk", "location": str(self.tmp)})
        with self.assertRaises(api.ProjectsError):   # (only a backup in your backups folder)
            service._from_backup({"backup": str(self.tmp / "elsewhere.zip"), "name": "X", "location": str(self.tmp)})

    def test_only_a_unity_project_and_only_inside_its_folder(self):
        import zipfile
        from hoard.vpm import api, backup
        service, _, out = self.backed_up(git_history=False)
        odd = out.with_name("Odd-2025-01-01T10-00-00.zip")
        with zipfile.ZipFile(odd, "w") as zf:
            zf.writestr("../escaped.txt", "out")
            zf.writestr("C:/drive.txt", "out")
            zf.writestr("notes.txt", "just a file")
        done = backup.unpack(odd, self.tmp / "Odd")
        self.assertEqual((done["files"], done["skipped"]), (1, 2))
        self.assertFalse((self.tmp / "escaped.txt").exists())
        self.assertEqual(sorted(p.name for p in (self.tmp / "Odd").iterdir()), ["notes.txt"])
        with self.assertRaisesRegex(api.ProjectsError, "isn't of a Unity project"):
            service._from_backup({"backup": str(odd), "name": "Odd 2", "location": str(self.tmp)})
        self.assertFalse((self.tmp / "Odd 2").exists(), "nothing left behind")
        self.assertFalse((self.tmp / "Odd 2.part").exists())

    def test_a_git_folder_of_its_own_is_never_run_with_the_bundle(self):
        """A backup with a .git folder in it (one made before a project was deleted) and a bundle: Git isn't run in that
        .git (its settings could run programs), and the bundle isn't left behind."""
        import zipfile
        from hoard.vpm import git as vgit
        service, _, out = self.backed_up(git_history=False)
        both = out.with_name("Both-2025-01-01T10-00-00.zip")
        with zipfile.ZipFile(out) as src, zipfile.ZipFile(both, "w") as zf:
            for info in src.infolist():
                zf.writestr(info, src.read(info))
            zf.writestr(".git/config", "[core]\n\thooksPath = /somewhere/else\n")
            zf.writestr("git-history.bundle", "not run")
        with mock.patch.object(vgit, "restore_bundle", side_effect=AssertionError("Git was run")):
            said = service._from_backup({"backup": str(both), "name": "Both", "location": str(self.tmp)})
        self.assertNotIn("Git history", said)
        self.assertTrue((self.tmp / "Both" / ".git" / "config").is_file())
        self.assertFalse(any(self.tmp.glob(".Both.bundle")))
