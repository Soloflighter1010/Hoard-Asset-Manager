"""Unity's prefabs, without Unity: what's in one, how its outfits go on its avatar, and what shows as it begins (Hoard's own
readers, that Hoard for Blender shares). On an avatar made here (tests/blender/sample_prefabs.py)."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from unittest import mock

from hoard import animators, constraints, dressing, fbxparts, prefabs, swinging, toggles, unitymaterials, unityyaml
from tests.blender import sample_prefabs as sample
from tests.blender.sample_prefabs import GUID, clip, here, ref, text
from tests.isolation import IsolatedTestCase


class Files(prefabs.Files):
    """The sample package, by GUID."""

    def __init__(self, more: dict | None = None):
        self.files, self.metas = sample.package(*sample.tiny_models())
        self.files.update({GUID.get(name, name): (f"Assets/{name}", data) for name, data in (more or {}).items()})

    def path(self, guid):
        return self.files.get(guid, ("",))[0]

    def data(self, guid, limit):
        found = self.files.get(guid)
        return found[1] if found and len(found[1]) <= limit else None

    def meta(self, guid):
        return self.metas.get(guid, b"").decode()


def opened(name: str, files: Files | None = None):
    """(a prefab, how it's dressed), as it begins."""
    files = files or Files()
    prefab = prefabs.open_prefab(files, GUID[name])
    dressed = dressing.dress(prefab, files)
    toggles.begin(dressed, prefab, files)
    return prefab, dressed


def node(prefab, name: str):
    """The first node of this name."""
    return next(n for n in prefab.nodes if n.name == name)


def path(n) -> str:
    """Where a node is."""
    out = []
    while n is not None:
        out.append(n.name)
        n = n.parent
    return "/".join(reversed(out))


class WhatsInOne(IsolatedTestCase):
    def test_the_avatar_with_all_it_uses(self):
        prefab, _ = opened("Kitsu.prefab")
        self.assertEqual(sorted(path(n) for n in prefab.nodes if n.mesh), ["Kitsu/Body", "Kitsu/Fish", "Kitsu/Hat", "Kitsu/Jacket/Jacket", "Kitsu/Scarf"])
        self.assertEqual(path(node(prefab, "Hand_L")), "Kitsu/Armature/Hips/Spine/Chest/Shoulder_L/Upper Arm_L/Lower Arm_L/Hand_L")
        self.assertEqual((prefab.missing, prefab.odd), ({}, []))
        self.assertEqual(prefab.models, [GUID["Kitsu.fbx"], GUID["Jacket.fbx"]])
        self.assertEqual(node(prefab, "Body").materials, [(GUID["Skin.mat"], 2100000)], "its model's settings say which of Unity's its own is")

    def test_what_a_prefab_changes(self):
        prefab, _ = opened("Mine.prefab")
        self.assertEqual(node(prefab, "Body").materials, [(GUID["Red.mat"], 2100000)])
        self.assertEqual(node(prefab, "Body").shapes, {1: 40.0})
        ribbon = node(prefab, "Ribbon")
        self.assertAlmostEqual(ribbon.turn[0], 0.2588)
        self.assertNotEqual(ribbon.turn, ribbon.own[1], "what the model has is kept beside it")
        self.assertEqual(node(opened("Mine again.prefab")[0], "Kitsu").at, [0.0, 0.5, 0.0])

    def test_whats_taken_out_stays_out(self):
        """The fish is taken out in Mine.prefab. A prefab that uses that one used to have it back."""
        for name in ("Mine.prefab", "Mine again.prefab"):
            prefab, _ = opened(name)
            self.assertNotIn("Fish", [n.name for n in prefab.nodes], name)
            self.assertNotIn("Fish", [n.name for n in prefab.by_number.values()], name)

    def test_whats_in_what_was_taken_out_goes_too(self):
        """And a model only it used isn't brought in for nothing."""
        files = Files({"Bare.prefab": text(sample.used(sample.AGAIN, "Plain.prefab"))})
        for name in ("Plain.prefab", "Bare.prefab"):
            prefab = prefabs.open_prefab(files, GUID[name])
            self.assertFalse({"Jacket", "Ribbon", "Ribbon end"} & {n.name for n in prefab.nodes})
            self.assertEqual(prefab.models, [GUID["Kitsu.fbx"]])

    def test_a_model_that_isnt_here(self):
        prefab, _ = opened("Broken.prefab")
        self.assertEqual(prefab.missing, {"ab" * 16: "a prefab or a model"})
        self.assertEqual([n.name for n in prefab.nodes if n.mesh], ["Broken"])

    def test_an_older_unitys_model(self):
        """Its settings list a number of its own for each part, by the part's name, and a prefab uses those."""
        files, old = Files(), "0a" * 16
        files.files[old] = ("Assets/Old.fbx", sample.tiny_models()[0])
        for listed in ("  fileIDToRecycleName:\n    100000: Hand_L\n    100002: //RootNode\n    100004: Body\n    400002: Head\n    400004: //RootNode\n    13700000: Body\n    4300000: Body\n",
                       "  internalIDToNameTable:\n" + "".join(f"  - first:\n      {kind}: {n}\n    second: {name}\n" for kind, n, name in (
                           (1, 100000, "Hand_L"), (1, 100002, "//RootNode"), (1, 100004, "Body"), (4, 400002, "Head"), (4, 400004, "//RootNode"), (137, 13700000, "Body"), (43, 4300000, "Body")))):
            files.metas[old] = ("ModelImporter:\n" + listed).encode()
            files.files[GUID["Bare.prefab"]] = ("Assets/Bare.prefab", text(
                sample.used(sample.KITSU, "Kitsu.fbx", [(100000, "m_IsActive", 0), (100002, "m_Name", "Older"), (13700000, "m_BlendShapeWeights.Array.data[0]", 60)]),
                sample.stand_in(30, 4, "Transform", "Kitsu.fbx", 400002, sample.KITSU), *sample.thing(10, "Bow", 30)).replace(GUID["Kitsu.fbx"].encode(), old.encode()))
            prefab = prefabs.open_prefab(files, GUID["Bare.prefab"])
            self.assertEqual([n.name for n in prefab.roots], ["Older"])
            self.assertFalse(node(prefab, "Hand_L").shows)
            self.assertEqual(node(prefab, "Body").shapes, {0: 60.0})
            self.assertEqual(path(node(prefab, "Bow")), "Older/Armature/Hips/Spine/Chest/Neck/Head/Bow")

    def test_an_outfits_own_shape_key(self):
        """The jacket's smile, that Fitted.prefab sets, though VRCFury links the jacket's to the body's."""
        prefab, dressed = opened("Fitted.prefab")
        jacket = next(n for n in prefab.nodes if n.name == "Jacket" and n.mesh)
        self.assertEqual((node(prefab, "Body").shapes, jacket.shapes, prefab.unfound), ({1: 40.0}, {0: 70.0}, []))
        self.assertEqual([(a.name, b.name, given) for a, b, given in dressed.follow], [("Jacket", "Body", None)])

    def test_a_shape_key_set_on_a_part_numbered_otherwise(self):
        """A shape key a prefab sets on a model's part whose number Hoard didn't work out as that Unity did: with one skinned mesh in it,
        it's for that one. With more, it's said, rather than left out without a word."""
        files = Files({"Bare.prefab": text(sample.used(sample.KITSU, "Kitsu.fbx", [(12345, "m_BlendShapeWeights.Array.data[1]", 70)])),
                       "Brooch.prefab": text(sample.used(sample.MINE, "Kitsu.prefab", [(12345, "m_BlendShapeWeights.Array.data[1]", 70)]))})
        prefab = prefabs.open_prefab(files, GUID["Bare.prefab"])
        self.assertEqual((node(prefab, "Body").shapes, prefab.unfound), ({1: 70.0}, []))
        prefab = prefabs.open_prefab(files, GUID["Brooch.prefab"])
        self.assertEqual((node(prefab, "Body").shapes, prefab.unfound), ({}, [("Kitsu.prefab", "m_BlendShapeWeights.Array.data[1]")]))
        self.assertEqual(prefabs.open_prefab(files, GUID["Mine.prefab"]).unfound, [], "one it finds isn't said")

    def test_its_only_top_node_is_the_model(self):
        prefab, _ = opened("Single.prefab")
        self.assertEqual([path(n) for n in prefab.nodes], ["Holder", "Holder/Single", "Holder/Single/Tail", "Holder/Single/Fur"])
        self.assertEqual(prefab.rest[GUID["Single.fbx"]][("", False)], [([-0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0], [1.0, 1.0, 1.0])])

    def test_shape_keys_as_the_models_file_has_them(self):
        """Only when its settings in Unity say so."""
        files = Files()
        self.assertEqual(opened("Kitsu.prefab", files)[0].set_keys, set())
        files.metas[GUID["Jacket.fbx"]] += b"    importBlendShapeDeformPercent: 1\n"
        self.assertEqual(opened("Kitsu.prefab", files)[0].set_keys, {GUID["Jacket.fbx"]})

    def test_a_bone_and_a_mesh_of_one_name(self):
        model = sample.tiny([("Skirt", None, (0, 0, 5), {"mesh": "Skirt", "bones": True}), ("Hips", None, (0, 1, 0), {}), ("Skirt", "Hips", (0, 0, 1), {})])
        prefab = prefabs.open_prefab(Files({"Jacket.fbx": model, "Bare.prefab": text(sample.used(1, "Jacket.fbx"))}), GUID["Bare.prefab"])
        rest = prefab.rest[GUID["Jacket.fbx"]]
        self.assertEqual((len(rest[("Skirt", True)]), len(rest[("Skirt", False)])), (1, 2))

    def test_what_shows_at_several_levels_of_detail(self):
        files = Files({"Bare.prefab": text(*sample.thing(10, "Bare"), (205, 5, "LODGroup", {"m_GameObject": here(10), "m_LODs": [
            {"renderers": [{"renderer": here(23)}, {"renderer": here(33)}]}, {"renderers": [{"renderer": here(33)}, {"renderer": here(43)}]}]}),
            *(t for n, name in ((20, "Body"), (30, "Hair"), (40, "Body low")) for t in sample.thing(n, name, 11, more=sample.cube(n, "Red.mat"))))})
        self.assertEqual({n.name: n.lod for n in opened("Bare.prefab", files)[0].nodes if n.mesh}, {"Body": 0, "Hair": 0, "Body low": 1})

    def test_a_meshs_materials_as_unity_numbers_them(self):
        """By which its faces use first: a slot none use has no number."""
        cape = next(n for n in fbxparts.read(sample.tiny_models()[3]).nodes if n.mesh)
        self.assertEqual((cape.materials, cape.drawn), (["Lining", "Unused", "Cloak", "Trim"], [2, 0, 3]))
        files = Files({"Bare.prefab": text(sample.used(sample.AGAIN, "Cape.fbx"))})
        files.metas[GUID["Cape.fbx"]] = sample.meta("Cape.fbx", {"Lining": "Cloth.mat", "Cloak": "Red.mat", "Trim": "Skin.mat"})
        [mesh] = [n for n in opened("Bare.prefab", files)[0].nodes if n.mesh]
        self.assertEqual([guid for guid, _ in mesh.materials], [GUID["Red.mat"], GUID["Cloth.mat"], GUID["Skin.mat"]])

    def test_where_its_bones_were_as_its_mesh_was_put_on_them(self):
        """That's where Unity measures a mesh from, wherever the bones rest in the file."""
        prefab, _ = opened("Cape alone.prefab")
        binds = prefab.binds[GUID["Cape.fbx"]]
        sleeve, below = binds["Cape", "Upper Arm_L"]
        self.assertEqual(([[round(v, 6) for v in row] for row in sleeve], below), ([[-1, 0, 0, 0.15], [0, 1, 0, 1.5], [0, 0, -1, 0], [0, 0, 0, 1]], 0), "in metres, and facing as Unity has it")
        self.assertEqual({name: held[1] for (mesh, name), held in binds.items() if not mesh},
                         {"Hips": 0, "Spine": 1, "Chest": 2, "Shoulder_L": 3, "Upper Arm_L": 0, "Shoulder_R": 3, "Upper Arm_R": 4}, "one that wasn't goes by the nearest above it that was")
        self.assertEqual(opened("Kitsu.prefab")[0].binds[GUID["Kitsu.fbx"]], {}, "or its file doesn't say")

    def test_a_bone_a_prefab_puts_a_mesh_on_instead(self):
        prefab, _ = opened("Moved.prefab")
        cape = next(n for n in prefab.nodes if n.mesh)
        self.assertEqual({name: path(bone) for name, bone in cape.moved.items()}, {"Upper Arm_L": "Cape/Armature/Hips/Spine"})
        again = Files({"Bare.prefab": text(sample.used(sample.AGAIN, "Moved.prefab"))})
        cape = next(n for n in opened("Bare.prefab", again)[0].nodes if n.mesh)
        self.assertEqual({name: path(bone) for name, bone in cape.moved.items()}, {"Upper Arm_L": "Cape/Armature/Hips/Spine"}, "in a prefab that uses it")
        self.assertEqual(next(n for n in opened("Cape alone.prefab")[0].nodes if n.mesh).moved, {})

    def test_a_model_saved_another_way_round(self):
        kitsu, _, _, cape, _ = map(fbxparts.read, sample.tiny_models())
        self.assertIsNone(fbxparts.axes(kitsu))
        back = fbxparts.axes(cape)
        self.assertEqual(back, [[-1, 0, 0], [0, 1, 0], [0, 0, -1]])
        cape.settings.update(UpAxis=[2], FrontAxis=[1], FrontAxisSign=[-1], CoordAxisSign=[1])
        up = fbxparts.axes(cape)
        at, turn, size = fbxparts.turned(([-1.0, 2.0, 3.0], [0.0, 0.0, 0.0, 1.0], [1.0, 2.0, 3.0]), up)
        self.assertEqual((at, [round(v, 6) for v in turn], size), ([-1, 3, -2], [-0.707107, 0, 0, 0.707107], [1, 2, 3]), "Z up, as Blender has it: laid on its back")
        at, turn, size = fbxparts.turned(([-1.0, 2.0, 3.0], [0.0, 0.0, 0.0, 1.0], [1.0, 2.0, 3.0]), up, baked=True)
        self.assertEqual((at, [round(v, 6) for v in turn], size), ([-1, 3, -2], [0, 0, 0, 1], [1, 3, 2]), "or with that baked into all of it")
        self.assertEqual(fbxparts.turned(([0, 0, 0], [0, 0, 0, 1], [-1, 2, 3]), up, baked=True)[2], [-1, 3, 2], "a mirrored one stays so")
        for damaged in ({"UpAxis": [7]}, {"UpAxis": [1]}, {"FrontAxisSign": [1]}, {"UpAxis": []}):
            cape.settings.update(UpAxis=[2], FrontAxis=[1], FrontAxisSign=[-1], CoordAxis=[0], CoordAxisSign=[1])
            cape.settings.update(damaged)
            self.assertIsNone(fbxparts.axes(cape), damaged)
        files = Files({"Bare.prefab": text(sample.used(sample.AGAIN, "Cape.fbx"))})
        for baked, turns in ((0, (1, 1)), (1, (0, 0))):
            files.metas[GUID["Cape.fbx"]] = sample.meta("Cape.fbx", {}) + f"  meshes:\n    bakeAxisConversion: {baked}\n".encode()
            prefab, _ = opened("Bare.prefab", files)
            [mesh] = [n for n in prefab.nodes if n.mesh]
            self.assertEqual(tuple(round(abs(n.turn[1]), 6) for n in (node(prefab, "Armature"), mesh, node(prefab, "Hips"))), (*turns, 0), "only what's at the top of it")

    def test_a_damaged_array(self):
        good = fbxparts.zlib.compress(fbxparts.struct.pack("<3i", 2, 0, 3))
        said = lambda kind, count, packed, size, held: kind + fbxparts.struct.pack("<III", count, packed, size) + held   # noqa: E731
        read = lambda data, most=9: list(fbxparts._array(data, 0, len(data), b"i", most))   # noqa: E731
        self.assertEqual(read(said(b"i", 3, 1, len(good), good)), [2, 0, 3])
        self.assertEqual(read(said(b"i", 1, 0, 4, b"\5\0\0\0")), [5], "one that isn't packed")
        for bad in (b"", b"i\0", said(b"d", 3, 1, len(good), good), said(b"i", 4, 1, len(good), good), said(b"i", 2, 1, len(good), good), said(b"i", 3, 1, 9000, good),
                    said(b"i", 3, 1, 6, good[:6]), said(b"i", 3, 1, 5, b"never"), said(b"i", 3, 1, len(good) * 9, good), said(b"i", 0xFFFFFFFF, 1, len(good), good)):
            self.assertEqual(read(bad), [], bad)
        self.assertEqual(read(said(b"i", 3, 1, len(good), good), 2), [], "more than it's to have")
        with mock.patch.object(fbxparts, "MAX_FACES", 5):
            self.assertEqual([n.drawn for n in fbxparts.read(sample.tiny_models()[3]).nodes if n.mesh], [[]])

    def test_a_prefab_in_it_thats_too_large(self):
        class Short(Files):
            """One it can't have all of."""
            def data(self, guid, limit):
                return None if guid == GUID["Jacket.prefab"] else super().data(guid, limit)
        prefab, _ = opened("Kitsu.prefab", Short())
        self.assertEqual(prefab.odd, [("Jacket.prefab", "it's too large")])
        self.assertIn("Hat", [n.name for n in prefab.nodes])

    def test_one_in_itself_ends(self):
        prefab = prefabs.open_prefab(Files({"Bare.prefab": text(sample.used(1, "Bare.prefab"))}), GUID["Bare.prefab"])
        self.assertLess(len(prefab.nodes), 3)

    def test_what_isnt_one(self):
        for data, why in ((b"\0\1\2binary", "binary form"), (None, "isn't there")):
            files = Files({"Bare.prefab": data} if data else None)
            files.files.pop(GUID["Bare.prefab"]) if data is None else None
            with self.assertRaisesRegex(prefabs.CantOpen, why):
                prefabs.open_prefab(files, GUID["Bare.prefab"])


class AScene(IsolatedTestCase):
    """A whole scene, read as a prefab is: its top objects are each one of its roots (sample.scene())."""

    def setUp(self):
        self.files = Files()
        self.files.files.update(sample.scene())

    def test_its_top_objects_in_unitys_order(self):
        prefab = prefabs.open_prefab(self.files, GUID["Showroom.unity"])
        self.assertEqual([r.name for r in prefab.roots], ["Floor", "Kitsu", "Rocks", "Hat", "Sun", "Main Camera", "Lamp"],
                         "as the scene lists them, by a Transform or by the prefab it uses, not as the file has them")
        self.assertEqual((prefab.missing, prefab.odd), ({}, []))
        self.assertEqual(sorted(path(n) for n in prefab.nodes if n.mesh), ["Floor", "Hat", "Kitsu/Body", "Kitsu/Fish", "Kitsu/Hat", "Kitsu/Jacket/Jacket",
                                                                            "Kitsu/Scarf", "Rocks/Rock 1", "Rocks/Rock 2", "Rocks/Rock 3"])
        self.assertEqual(node(prefab, "Kitsu").at, [2.0, 0.0, 0.0], "where the scene puts the avatar")
        self.assertEqual(node(prefab, "Floor").size, [10.0, 0.1, 10.0])
        self.assertEqual(node(prefab, "Rock 3").materials, [(GUID["Skin.mat"], 2100000)])

    def test_what_isnt_brought_in_is_counted(self):
        self.assertEqual(prefabs.open_prefab(self.files, GUID["Showroom.unity"]).left, {"light": 2, "camera": 1}, "one switched off is there all the same")
        lamp = text(*sample.thing(10, "Lamp", 0, (0, 0, 0), [*sample.cube(10, "Red.mat"), sample.light(14, 10)]),
                    *sample.thing(20, "Bulb", 11, (0, 1, 0), [sample.light(24, 20)]))
        lamps = text(sample.used(1 << 50, "Lamp.prefab", gone=[20]), sample.used(1 << 51, "Lamp.prefab", parent=0))
        files = Files({"Lamp.prefab": lamp, "Lamps.unity": lamps})
        made = prefabs.open_prefab(files, GUID["Lamps.unity"])
        self.assertEqual((made.left, [r.name for r in made.roots]), ({"light": 3}, ["Lamp", "Lamp"]), "in the prefabs it uses too, but not on what's taken out")
        self.assertEqual(prefabs.open_prefab(files, GUID["Lamp.prefab"]).left, {"light": 2})

    def test_each_top_object_is_dressed_by_itself(self):
        """An avatar in a scene keeps its outfits, and nothing beside it becomes one of them."""
        prefab = prefabs.open_prefab(self.files, GUID["Showroom.unity"])
        shown = {}
        for root in prefab.roots:
            part = prefabs.Prefab()
            part.__dict__.update(prefab.__dict__)
            part.roots = [root]
            dressed = dressing.dress(part, self.files)
            toggles.begin(dressed, part, self.files)
            shown[root.name] = (dressed.avatar.name if dressed.avatar else None, sorted(n.name for n in dressed.onto))
        self.assertEqual(shown["Kitsu"][0], "Kitsu")
        self.assertIn("Hips", shown["Kitsu"][1], "its jacket goes on its hips")
        self.assertEqual({k: v for k, v in shown.items() if k != "Kitsu"}, dict.fromkeys(["Floor", "Rocks", "Hat", "Sun", "Main Camera", "Lamp"], (None, [])))

    def test_a_worlds_scripts_are_passed_by(self):
        """VRChat's world scripts (Udon) are most of a world scene, and nothing here reads them: they're left unread."""
        udon = (114, 30, "MonoBehaviour", {"m_GameObject": here(20), "m_Enabled": 1, "m_Script": "{fileID: 11500000, guid: " + "4" * 32 + ", type: 3}",
                                           "serializedProgramAsset": "{fileID: 11400000, guid: " + "5" * 32 + ", type: 2}", "publicVariablesBytes": "x" * 5000})
        world = text(*sample.thing(20, "Door", 0, (0, 0, 0), [*sample.cube(20, "Red.mat"), udon, sample.fury(31, 20, ("Toggle", {"name": "Door"}))]))
        made = prefabs.open_prefab(self.files, text=world.decode())
        self.assertEqual([guid for (guid, _), _ in node(made, "Door").scripts], ["d9e94e501a2d4c95bff3d5601013d923"], "VRCFury's is read")

    def test_an_older_scene_without_its_list(self):
        """Before Unity 2022 a scene has no list of its top objects: they're as the file has them."""
        data = sample.scene()[GUID["Showroom.unity"]][1]
        older = data[:data.index(b"--- !u!1660057539")]
        self.assertEqual([r.name for r in prefabs.open_prefab(self.files, text=older.decode()).roots][:3], ["Lamp", "Main Camera", "Sun"])


class OnTheAvatar(IsolatedTestCase):
    def test_the_jackets_bones_are_the_avatars(self):
        prefab, dressed = opened("Kitsu.prefab")
        self.assertIs(dressed.avatar, node(prefab, "Kitsu"))
        onto = {path(a): path(b) for a, b in dressed.onto.items()}
        self.assertEqual(onto["Kitsu/Jacket/Armature/Hips/Spine/Chest/Upper Arm_L".replace("Chest/", "Chest/Shoulder_L/")],
                         "Kitsu/Armature/Hips/Spine/Chest/Shoulder_L/Upper Arm_L")
        self.assertNotIn(node(prefab, "Ribbon"), dressed.onto, "the avatar has no such bone")
        self.assertEqual(path(dressed.bone(node(prefab, "Ribbon end"))), "Kitsu/Armature/Hips/Spine/Chest", "it goes in the nearest that is")
        self.assertEqual(path(dressed.bone(node(prefab, "Hat"))), "Kitsu/Armature/Hips/Spine/Chest/Neck/Head")
        self.assertEqual([(a.name, b.name, how) for a, b, how in dressed.follow], [("Jacket", "Body", None)])

    def test_an_outfit_on_its_own_says_what_its_for(self):
        prefab, dressed = opened("Jacket.prefab")
        self.assertIsNone(dressed.avatar)
        self.assertEqual({n.name: bone for n, bone in dressed.wants.items()}, {"Hips": "Hips"})
        self.assertEqual([(n.name, base, how) for n, base, how in dressed.after], [("Jacket", "Body", None)])
        self.assertEqual({n.name: bone for n, bone in opened("Hat.prefab")[1].wants.items()}, {"Hat": "Head"})

    def test_an_avatar_whose_model_was_unpacked(self):
        prefab, dressed = opened("Unpacked.prefab")
        self.assertIs(dressed.body, node(prefab, "Unpacked"))
        self.assertEqual(path(dressed.bone(node(prefab, "Ribbon"))), "Unpacked/Armature/Hips/Spine/Chest", "not the jacket, that's still a model with a skeleton")
        self.assertEqual(sum(n.whose is dressed.body for n in prefab.nodes), len(sample.SKELETON))

    def test_what_vrcfury_shows_in_first_person_is_in_the_head(self):
        """The one that's in its skeleton, not something else called that beside it."""
        prefab, dressed = opened("Breath.prefab")
        breath = node(prefab, "Breath")
        self.assertEqual(path(dressed.human["Head"]), "Unpacked/Armature/Hips/Spine/Chest/Neck/Head")
        self.assertEqual((path(breath), path(dressed.bone(breath))), ("Unpacked/Head/Breath", "Unpacked/Armature/Hips/Spine/Chest/Neck/Head"))
        self.assertFalse(dressed.visible(breath), "its toggle begins off")

    def test_what_a_part_alone_wants_to_be_in(self):
        alone = Files({"Bare.prefab": text(*sample.thing(10, "Breath", more=[*sample.particles(12, 10, rate=10), sample.fury(15, 10, ("ShowInFirstPerson", {}))]))})
        _, dressed = opened("Bare.prefab", alone)
        self.assertEqual({n.name: bone for n, bone in dressed.wants.items()}, {"Breath": "Head"})

    def test_how_big_what_vrcfury_joins_is(self):
        prefab, dressed = opened("All unpacked.prefab")
        first, bone, how = dressed.snapped[next(n for n in dressed.snapped if n.name == "Upper Arm_L")]
        self.assertEqual((path(first), path(bone), how), ("Unpacked/Cape set/Armature/Hips", "Unpacked/Armature/Hips", "tens"), "by the bone it's joined at")
        self.assertEqual(len(dressed.snapped), 7)
        for how, said in (("tens", {}), ("auto", {"scalingFactorPowersOf10Only": "0"}), (1.0, {"autoScaleFactor": "0"}), (100.0, {"autoScaleFactor": "0", "skinRewriteScalingFactor": "100"}),
                          (1.0, {"autoScaleFactor": "0", "skinRewriteScalingFactor": "0"}), ("own", {"alignScale": "0"})):
            self.assertEqual(dressing.sized(said), how, said)
        self.assertEqual(opened("Kitsu.prefab")[1].snapped, {}, "nothing there is moved to its bone")

    def test_an_avatar_whose_bones_are_in_japanese(self):
        meta = "".join(f'    - boneName: "\\u{ord(c):04X}"\n      humanName: {human}\n' for c, human in zip("\u8170\u80f8\u9996\u982d", ("Hips", "Chest", "Neck", "Head")))
        self.assertEqual(dressing.humans_in(meta), {"Hips": "\u8170", "Chest": "\u80f8", "Neck": "\u9996", "Head": "\u982d"})

    def test_bones_names(self):
        for name, human in (("Left arm", "LeftUpperArm"), ("mixamorig:LeftForeArm", "LeftLowerArm"), ("Bip01 L Thigh", "LeftUpperLeg"), ("J_Bip_R_UpperArm", "RightUpperArm"), ("J_Bip_C_Head", "Head"), ("J_Bip_C_UpperChest", "UpperChest"), ("Bip001 R Hand", "RightHand"),
                            ("Hips", "Hips"), ("UpperLeg.R", "RightUpperLeg"), ("Chest_L", ""), ("Tail", ""), ("Hand", "")):
            self.assertEqual(dressing.human_name(name), human, name)


class WhatHoldsItsParts(IsolatedTestCase):
    """VRChat's constraints, and Unity's own."""

    def test_the_ones_that_do_something(self):
        prefab, _ = opened("Held.prefab")
        said = {c.node.name: (c.kind, [(n.name, share) for n, share in c.sources], c.how_much, c.moves, c.turns, c.sizes) for c in constraints.read(prefab)}
        every, none = (True,) * 3, (False,) * 3
        self.assertEqual(said, {
            "Ball": ("parent", [("Hand_L", 1)], 1, every, every, none), "Eye": ("look", [("Hand_L", 1)], 1, none, every, none),
            "Pin": ("position", [("Hand_L", 0.5), ("Hand_R", 0.5)], 1, (True, False, False), none, none),
            "Dial": ("rotation", [("Hand_L", 1)], 1, none, (True, False, True), none), "Lower Arm_R": ("rotation", [("Hand_L", 1)], 1, none, every, none),
            "Upper Arm_R": ("rotation", [("Upper Arm_L", 1)], 0.5, none, every, none), "Head": ("aim", [("Hand_R", 1)], 1, none, every, none)})
        self.assertEqual({c.node.name: c.aim for c in constraints.read(prefab) if c.kind == "aim"}, {"Head": (1, 0, 0)})
        self.assertEqual([c.node.name for c in constraints.read(prefab) if c.local], ["Lower Arm_R"])
        self.assertEqual(constraints.read(opened("Kitsu.prefab")[0]), [])

    @staticmethod
    def one(made) -> list:
        """What's read of one on a thing, beside three others."""
        things = [part for n, name in enumerate(("On", "A", "B", "C")) for part in sample.thing(10 + 10 * n, name, 0 if not n else 11)]
        return constraints.read(opened("Bare.prefab", Files({"Bare.prefab": text(*things, made)}))[0])

    def test_each_kind(self):
        for kind in sample.KINDS:
            [found] = self.one(sample.held(99, 10, kind, (21, 1)))
            self.assertEqual((found.kind, any(found.moves), any(found.turns), any(found.sizes)),
                             (kind, kind in ("parent", "position"), kind in ("parent", "rotation", "aim", "look"), kind == "scale"))
        for number, kind in prefabs.CONSTRAINTS.items():
            [found] = self.one(sample.unitys(99, 10, number, "Constraint", (21, 1)))
            self.assertEqual((found.kind, any(found.moves), any(found.turns), any(found.sizes)),
                             (kind, kind in ("parent", "position"), kind in ("parent", "rotation", "aim", "look"), kind == "scale"))

    def test_how_much_each_source_counts(self):
        shares = lambda made: [(n.name, round(share, 3)) for c in self.one(made) for n, share in c.sources]   # noqa: E731
        self.assertEqual(shares(sample.held(99, 10, "parent", (21, 0.2), (31, 0.2))), [("A", 0.5), ("B", 0.5)], "VRChat's always come to all of it")
        self.assertEqual(shares(sample.unitys(99, 10, 1773428102, "ParentConstraint", (21, 0.2), (31, 0.2))), [("A", 0.2), ("B", 0.2)], "Unity's leave the rest as it was")
        self.assertEqual(shares(sample.unitys(99, 10, 1773428102, "ParentConstraint", (21, 3), (31, 1))), [("A", 0.75), ("B", 0.25)])
        self.assertEqual(shares(sample.held(99, 10, "parent", (21, 0), (77, 1), (31, 1))), [("B", 1)], "one that isn't there, or doesn't count")
        many = self.one(sample.held(99, 10, "parent", *[(21, 1)] * 16, (31, 1), (41, 1)))[0]
        self.assertEqual([n.name for n, _ in many.sources[15:]], ["A", "B", "C"], "more than sixteen")

    def test_one_that_holds_something_else(self):
        [found] = self.one(sample.held(99, 20, "position", (31, 1), TargetTransform=here(41), AffectsPositionY=0))
        self.assertEqual((found.node.name, found.moves), ("C", (True, False, True)))

    def test_ones_that_do_nothing(self):
        for off in ({"m_Enabled": 0}, {"IsActive": 0}, {"FreezeToWorld": 1}, {"GlobalWeight": 0}, {"Sources": "{}"}, {"Sources": 4}):
            self.assertEqual(self.one(sample.held(99, 10, "rotation", (21, 1), **off)), [], off)
        for off in ({"m_Enabled": 0}, {"m_Active": 0}, {"m_Weight": 0}):
            self.assertEqual(self.one(sample.unitys(99, 10, 1818360609, "RotationConstraint", (21, 1), **off)), [], off)


class WhatSwings(IsolatedTestCase):
    """VRChat's PhysBones: which bones of hair, ears or a skirt go together, from where they begin to their tips."""
    # Hair: two strands that begin in one bone, each with a bone at its end that only says where the last one points
    HAIR = {"Head": 0, "Hair": "Head", "Left 1": "Hair", "Left 2": "Left 1", "Left end": "Left 2", "Right 1": "Hair", "Right 2": "Right 1", "Right end": "Right 2", "Hat": "Right 1"}

    def strands(self, *made) -> list[str]:
        """What's read of these, on the hair: each strand's bones, one after the other."""
        number = {name: 10 + 10 * n for n, name in enumerate(self.HAIR)}
        things = [part for name, above in self.HAIR.items() for part in sample.thing(number[name], name, number[above] + 1 if above else 0)]
        made = [sample.swings(900 + n, number[on], *(number[one] + 1 if one else 0 for one in some), **more) for n, (on, some, more) in enumerate(made)]
        prefab, _ = opened("Bare.prefab", Files({"Bare.prefab": text(*things, *made)}))
        return [", ".join(node.name for node in way) for way in swinging.strands(prefab)]

    def test_one_that_divides(self):
        self.assertEqual(self.strands(("Hair", [], {})), ["Left 1, Left 2", "Right 2"], "one with several in it doesn't swing, nor one that's only an end")
        self.assertEqual(self.strands(("Hair", [0, "Hat"], {})), ["Left 1, Left 2", "Right 1, Right 2"], "without what it leaves alone")
        self.assertEqual(self.strands(("Hair", [0, "Hat"], {"several": 1})), ["Hair, Left 1, Left 2", "Right 1, Right 2"])
        self.assertEqual(self.strands(("Hair", [0, "Hat"], {"several": 2, "past": 0.1})), ["Hair, Left 1, Left 2, Left end", "Right 1, Right 2, Right end"])

    def test_where_it_begins(self):
        self.assertEqual(self.strands(("Head", ["Left 1"], {})), ["Left 1, Left 2"], "not where it is, but what it says")
        for two in ([("Hair", [0, "Hat"], {}), ("Head", ["Right 1", "Hat"], {})], [("Right 1", [0, "Hat"], {}), ("Hair", [], {})]):
            self.assertEqual(sorted(self.strands(*two)), ["Left 1, Left 2", "Right 1, Right 2"], "each in one strand")
        self.assertEqual(self.strands(("Left 1", [], {}), ("Left 1", [], {})), ["Left 1, Left 2"])
        self.assertEqual(self.strands(("Left end", [], {"past": 0.1})), ["Left end"], "one bone, that goes on")

    def test_a_damaged_one(self):
        """Bones that are in each other are gone through once, and what can't be a list isn't read as one."""
        self.HAIR = {**self.HAIR, "One": "Two", "Two": "One", "Three": "One", "Four": "Two"}
        number = {name: 10 + 10 * n for n, name in enumerate(self.HAIR)}
        for several, past, out in ((0, 0, ["Two"]), (0, 0.1, ["Two, Four", "Three"]), (1, 0.1, ["One, Two, Four", "Three"]), (2, 0, ["One, Two"])):
            self.assertEqual(self.strands(("Hat", [], {"rootTransform": here(number["One"] + 1), "several": several, "past": past})), out, (several, past))
        for wrong in ("{}", 4, "no", "{y: no}", "[1, {x: 2}]"):
            self.assertEqual(self.strands(("Left 1", [], {"ignoreTransforms": wrong, "rootTransform": wrong, "endpointPosition": wrong})), ["Left 1, Left 2"], wrong)

    def test_an_outfits(self):
        prefab, _ = opened("Swinging jacket.prefab")
        self.assertEqual([[node.name for node in way] for way in swinging.strands(prefab)], [["Ribbon", "Ribbon end"]], "the ones in its model")

    def test_ones_that_swing_nothing(self):
        for on, some, more in (("Left 1", [], {"m_Enabled": 0}), ("Left end", [], {}), ("Left 1", [0, "Left 1"], {}), ("Left 1", [], {"m_Script": sample.HELD_BY})):
            self.assertEqual(self.strands((on, some, more)), [], (on, some, more))


class AsItBegins(IsolatedTestCase):
    def shown(self, name, files=None):
        """What shows of a prefab."""
        prefab, dressed = opened(name, files)
        return [n.name for n in prefab.nodes if n.mesh and dressed.visible(n)]

    def test_whats_switched_off_is_hidden(self):
        """The fish by VRCFury as the avatar's built, the scarf only by the animator."""
        self.assertEqual(self.shown("Kitsu.prefab"), ["Body", "Jacket", "Hat"])

    def test_by_what_the_avatars_settings_begin_as(self):
        self.assertIn("Scarf", self.shown("Kitsu.prefab", Files({"Values.asset": sample.values(Clothes_Scarf=1)})))

    def test_a_toggle_that_begins_off(self):
        files = Files()
        where, data = files.files[GUID["Jacket.prefab"]]
        files.files[GUID["Jacket.prefab"]] = (where, data.replace(b"defaultOn: 1", b"defaultOn: 0"))
        self.assertEqual(self.shown("Kitsu.prefab", files), ["Body", "Hat"])
        self.assertEqual(opened("Kitsu.prefab", files)[1].keys, [], "and the chest it hides shows")

    def test_a_toggle_changed_by_a_prefab_above(self):
        """Unity writes that by the number VRCFury keeps it under."""
        files = Files({"Bare.prefab": text(sample.used(sample.AGAIN, "Kitsu.prefab", [(sample.WORN_ONE ^ 212, "managedReferences[1000].defaultOn", 0)]))})
        self.assertEqual(self.shown("Bare.prefab", files), ["Body", "Hat"])
        self.assertEqual(opened("Kitsu.prefab", files)[1].keys, [(None, "Hide chest", 100.0)], "the one it's made from is as it was")

    def test_whats_only_for_the_editor(self):
        files = Files()
        where, data = files.files[GUID["Jacket.prefab"]]
        jacket = fbxparts.numbers(fbxparts.read(sample.tiny_models()[1]))
        top = next(n for n, held in jacket.items() if held == ("GameObject", ""))
        files.files[GUID["Jacket.prefab"]] = (where, data.replace(b"      propertyPath: m_Name\n      value: Jacket", b"      propertyPath: m_TagString\n      value: EditorOnly"))
        self.assertIn(str(top).encode(), data)
        self.assertEqual((self.shown("Kitsu.prefab", files), opened("Kitsu.prefab", files)[1].keys), (["Body", "Hat"], []), "nor does its toggle do anything")

    def test_what_a_toggle_that_begins_on_sets(self):
        self.assertEqual(opened("Kitsu.prefab")[1].keys, [(None, "Hide chest", 100.0)])

    def test_its_toggles_to_switch(self):
        prefab, dressed = opened("All unpacked.prefab")
        said = lambda d: [(s.name, s.on, [(n.name, on) for n, on in s.shows], s.keys) for s in d.switches]   # noqa: E731
        cape, smile = ("Clothes/Cape", False, [("Cape", True)], [(None, "Hide chest", 100.0)]), ("Face/Smile", True, [], [(None, "Smile", 40.0)])
        self.assertEqual(said(dressed), [cape, smile])
        self.assertEqual(({n.name: on for n, on in dressed.rest.items()}, dressed.keys, dressed.from_switches), ({"Cape": False}, [(None, "Smile", 40.0)], 0))
        self.assertEqual(self.shown("All unpacked.prefab"), ["Body"])
        prefab, alone = opened("Cape alone.prefab")
        self.assertEqual(said(alone), [(cape[0], True, *cape[2:]), smile], "clothes by themselves are there to be seen")
        self.assertEqual((self.shown("Cape alone.prefab"), alone.rest[node(prefab, "Cape")]), (["Cape"], False))

    def test_whats_for_hiding_stays_off(self):
        """Clothes by themselves begin on: not a toggle that takes a part of them off."""
        files = Files()
        where, data = files.files[GUID["Cape alone.prefab"]]
        files.files[GUID["Cape alone.prefab"]] = (where, data.replace(b"mode: 0", b"mode: 1"))
        self.assertIn(b"mode: 1", files.files[GUID["Cape alone.prefab"]][1])
        self.assertEqual(self.shown("Cape alone.prefab", files), ["Cape"])
        self.assertEqual([s.on for s in opened("Cape alone.prefab", files)[1].switches], [False, True])

    def test_a_toggle_that_does_the_other_way(self):
        """Off when it's on (1), or whatever it isn't (2)."""
        for mode, start, on in ((1, 1, False), (1, 0, False), (2, 1, False), (2, 0, True)):
            files = Files({"Brooch.prefab": text(*sample.thing(1, "Kitsu"), (114, 5, "MonoBehaviour", {"m_GameObject": here(1), "m_Enabled": 1, "m_Script": sample.DESCRIPTOR, "m_Name": ""}),
                sample.fury(6, 1, ("Toggle", {"name": "/Pin/", "state": sample.does(1), "defaultOn": 0, "slider": 0}), ("ObjectToggleAction", {"obj": here(20), "mode": mode})),
                *sample.thing(20, "Brooch", 2, on=start, more=sample.cube(20, "Red.mat")))})
            _, dressed = opened("Brooch.prefab", files)
            self.assertEqual([(s.name, s.on, s.shows[0][1]) for s in dressed.switches], [("Pin", False, on)], (mode, start))

    def test_the_tiles_its_shader_leaves_out(self):
        prefab, dressed = opened("Kitsu.prefab")
        self.assertEqual({n.name: cut for n, cut in dressed.cut.items()}, {"Jacket": [(0, 0, {(1, 0)})]})
        files = Files({"Cloth.mat": sample.material("Cloth", "cloth.png", {"_EnableUDIMDiscardOptions": 0, "_UDIMDiscardRow0_1": 1})})
        self.assertEqual(opened("Kitsu.prefab", files)[1].cut, {}, "its shader isn't told to leave any out")

    def test_a_name_with_the_materials_own_after_it(self):
        """Poiyomi can call a setting by its material's name too, so that two on one mesh can be told apart."""
        files = Files({"Badge off.anim": clip("Badge", ("Jacket/Jacket", 137, "material._UDIMDiscardRow2_3_My_Cloth", 1), ("Jacket/Jacket", 137, "material._UDIMDiscardRow0_0_Other", 1),
                                              ("Jacket/Jacket", 137, "material._UDIMDiscardRow0_1", 1)),
                       "Cloth.mat": sample.material("Cloth", None, {"_EnableUDIMDiscardOptions": 1}, {"thry_rename_suffix": "My Cloth", "_UDIMDiscardRow0_1Animated": 2})})
        self.assertEqual(list(opened("Kitsu.prefab", files)[1].cut.values()), [[(0, 0, {(3, 2)})]])

    def test_a_shape_key_the_prefab_sets_is_kept_over_its_animator(self):
        """The scarf's layer begins off, and its animation sets the smile to nothing. Mine.prefab sets it to 40: that's kept, as Unity
        shows it, and said. One the prefab doesn't set is as the animator has it."""
        files = Files({"Scarf off.anim": clip("Scarf off", ("Scarf", 1, "m_IsActive", 0), ("Body", 137, "blendShape.Smile", 0), ("Body", 137, "blendShape.Hide chest", 30))})
        _, dressed = opened("Mine.prefab", files)
        self.assertEqual([(n and n.name, k, v) for n, k, v in dressed.keys], [("Body", "Hide chest", 30.0)] * 2 + [(None, "Hide chest", 100.0)],
                         "with its toggles off, and as it begins: the scarf's toggle puts it back")
        self.assertEqual([(n.name, k, own, then) for n, k, own, then in dressed.kept], [("Body", "Smile", 40.0, 0.0)])
        _, dressed = opened("Kitsu.prefab", files)
        self.assertEqual(([(n and n.name, k, v) for n, k, v in dressed.keys][:2], dressed.kept), ([("Body", "Smile", 0.0), ("Body", "Hide chest", 30.0)], []))
        files = Files({"Scarf off.anim": clip("Scarf off", ("Scarf", 1, "m_IsActive", 0), ("Body", 137, "blendShape.Smile", 40))})
        self.assertEqual(opened("Mine.prefab", files)[1].kept, [], "nor is one it sets the same")

    def test_a_damaged_toggle_changes_nothing(self):
        path, data = Files().files[GUID["Jacket.prefab"]]
        files = Files()
        files.files[GUID["Jacket.prefab"]] = (path, data.replace(b"{class: Toggle, ns: VF.Model, asm: VRCFury}", b"lost"))
        self.assertIn("Jacket", self.shown("Kitsu.prefab", files))

    def test_a_damaged_animator_changes_nothing(self):
        for data in (b"", b"%YAML 1.1\n--- !u!91 &9100000\nAnimatorController:\n  m_AnimatorLayers:\n  - m_StateMachine: {fileID: 9}\n", b"\0" * 50):
            self.assertIn("Scarf", self.shown("Kitsu.prefab", Files({"FX.controller": data})))


class Animators(IsolatedTestCase):
    """How a controller settles, on small ones of its own."""

    def begins(self, *things, clips=None, given=None):
        """What a controller sets."""
        files = {"aa" * 16: text(*things), **{k * 16: v for k, v in (clips or {}).items()}}
        return animators.Reader(lambda guid, limit: files.get(guid)).begins("aa" * 16, given or {})

    def tree(self, kind, values, children, **more):
        """A controller with one state that plays a blend tree."""
        return [(91, 1, "AnimatorController", {"m_AnimatorParameters": [{"m_Name": k, "m_Type": 1, "m_DefaultFloat": v} for k, v in values.items()],
                                               "m_AnimatorLayers": [{"m_StateMachine": here(2), "m_DefaultWeight": 0, "m_SyncedLayerIndex": -1}]}),
                (1107, 2, "AnimatorStateMachine", {"m_DefaultState": here(3)}), (1102, 3, "AnimatorState", {"m_Motion": here(4), "m_WriteDefaultValues": 1}),
                (206, 4, "BlendTree", {"m_BlendType": kind, "m_BlendParameter": "x", "m_BlendParameterY": "y", **more, "m_Childs": [
                    {"m_Motion": "{fileID: 7400000, guid: " + g * 16 + ", type: 2}", **held} for g, held in children]})]

    def test_between_two_animations(self):
        clips = {"01": clip("a", ("Body", 137, "blendShape.A", 0)), "02": clip("b", ("Body", 137, "blendShape.A", 100))}
        for x, value in ((-1, 0), (0, 0), (0.25, 25), (1, 100), (7, 100)):
            said = self.begins(*self.tree(0, {"x": x}, [("02", {"m_Threshold": 1}), ("01", {"m_Threshold": 0})]), clips=clips)
            self.assertAlmostEqual(said.floats[("Body", 137, "blendShape.A")][0], value)

    def test_each_by_its_own_value(self):
        clips = {"01": clip("a", ("Hat", 1, "m_IsActive", 1)), "02": clip("b", ("Coat", 1, "m_IsActive", 1))}
        said = self.begins(*self.tree(4, {"x": 0, "p": 1, "q": 0}, [("01", {"m_DirectBlendParameter": "p"}), ("02", {"m_DirectBlendParameter": "q"})]), clips=clips)
        self.assertEqual(said.floats, {("Hat", 1, "m_IsActive"): (1.0, 1.0)})

    def test_by_two_values(self):
        clips = {"01": clip("a", ("Hat", 1, "m_IsActive", 1)), "02": clip("b", ("Hat", 1, "m_IsActive", 0))}
        said = self.begins(*self.tree(1, {"x": 0, "y": 1}, [("01", {"m_Position": "{x: 0, y: 0}"}), ("02", {"m_Position": "{x: 0, y: 1}"})]), clips=clips)
        self.assertEqual(said.floats[("Hat", 1, "m_IsActive")], (0.0, 1.0))

    def test_one_layer_works_a_value_out_for_another(self):
        """An animation can set one of the animator's own values: they're gone over until none changes."""
        clips = {"01": clip("a", ("", 95, "y", 1)), "02": clip("b", ("Hat", 1, "m_IsActive", 1))}
        said = self.begins(*self.tree(4, {"x": 1, "y": 0}, [("02", {"m_DirectBlendParameter": "y"}), ("01", {"m_DirectBlendParameter": "x"})]), clips=clips)
        self.assertEqual(said.floats[("Hat", 1, "m_IsActive")], (1.0, 1.0))

    def test_round_and_round_ends_where_it_began(self):
        step = lambda to: {"m_Conditions": [], "m_DstState": here(to), "m_HasExitTime": 1}   # noqa: E731
        things = [(91, 1, "AnimatorController", {"m_AnimatorParameters": [], "m_AnimatorLayers": [{"m_StateMachine": here(2), "m_DefaultWeight": 1, "m_SyncedLayerIndex": -1}]}),
                  (1107, 2, "AnimatorStateMachine", {"m_DefaultState": here(3)}),
                  (1102, 3, "AnimatorState", {"m_Motion": "{fileID: 7400000, guid: " + "01" * 16 + "}", "m_Transitions": [here(5)]}),
                  (1102, 4, "AnimatorState", {"m_Motion": "{fileID: 7400000, guid: " + "02" * 16 + "}", "m_Transitions": [here(6)]}),
                  (1101, 5, "AnimatorStateTransition", step(4)), (1101, 6, "AnimatorStateTransition", step(3))]
        clips = {"01": clip("open", ("Body", 137, "blendShape.Blink", 0)), "02": clip("shut", ("Body", 137, "blendShape.Blink", 100))}
        self.assertEqual(self.begins(*things, clips=clips).floats[("Body", 137, "blendShape.Blink")][0], 0.0)

    def test_one_with_some_animations_changed(self):
        """An override controller: what it has nothing in the place of plays as it was."""
        clips = {"01": clip("off", ("Hat", 1, "m_IsActive", 0)), "02": clip("on", ("Hat", 1, "m_IsActive", 1))}
        for instead, value in (("{fileID: 0}", 0.0), ("{fileID: 7400000, guid: " + "02" * 16 + ", type: 2}", 1.0)):
            files = {"aa" * 16: text(*self.tree(0, {"x": 0}, [("01", {"m_Threshold": 0})])), **{k * 16: v for k, v in clips.items()},
                     "bb" * 16: text((221, 22100000, "AnimatorOverrideController", {"m_Controller": "{fileID: 1, guid: " + "aa" * 16 + ", type: 2}", "m_Clips": [
                         {"m_OriginalClip": "{fileID: 7400000, guid: " + "01" * 16 + ", type: 2}", "m_OverrideClip": instead}]}))}
            said = animators.Reader(lambda guid, limit: files.get(guid)).begins("bb" * 16, {})
            self.assertEqual(said.floats[("Hat", 1, "m_IsActive")][0], value)

    def test_a_long_dance_isnt_read(self):
        reader = animators.Reader(lambda guid, limit: None if limit == animators.MAX_CLIP else b"")
        self.assertIsNone(reader.clip("ee" * 16, 7400000))


class ItsMenu(IsolatedTestCase):
    """The toggles of the avatar's own menu, which its animator follows: switches in Blender too."""

    @staticmethod
    def said(dressed) -> list:
        """Its switches, by name: (on as it begins, [(what it shows, whether)], [(a shape key, to what)], its group)."""
        return [(s.name, s.on, [(n.name, on) for n, on in s.shows], [(k, v) for _, k, v in s.keys], s.group) for s in dressed.switches]

    @staticmethod
    def picker(*states, default: int = 0) -> dict:
        """An animator with one layer that goes to a state for each value of Outfit: states [(its value, an animation's GUID)]."""
        things = [(91, 1, "AnimatorController", {"m_AnimatorParameters": [{"m_Name": "Outfit", "m_Type": 3, "m_DefaultInt": default}],
                                                 "m_AnimatorLayers": [{"m_StateMachine": here(2), "m_DefaultWeight": 1, "m_SyncedLayerIndex": -1}]}),
                  (1107, 2, "AnimatorStateMachine", {"m_DefaultState": here(3), "m_AnyStateTransitions": [here(100 + n) for n in range(len(states))]}),
                  (1102, 3, "AnimatorState", {"m_Motion": "{fileID: 0}", "m_WriteDefaultValues": 1})]
        for n, (value, clip_guid) in enumerate(states):
            things += [(1102, 10 + n, "AnimatorState", {"m_Motion": "{fileID: 7400000, guid: " + clip_guid + ", type: 2}", "m_WriteDefaultValues": 1}),
                       (1101, 100 + n, "AnimatorStateTransition", {"m_Conditions": [{"m_ConditionMode": 6, "m_ConditionEvent": "Outfit", "m_EventTreshold": value}],
                                                                   "m_DstState": here(10 + n), "m_HasExitTime": 0})]
        return {"FX.controller": text(*things)}

    def test_a_toggle_of_its_animator(self):
        prefab, dressed = opened("Kitsu.prefab")
        self.assertIn(("Clothes/Scarf", False, [("Scarf", True)], [], ""), self.said(dressed), "in a menu in its menu, without Unity's bold")
        self.assertEqual(dressed.rest[node(prefab, "Scarf")], False)
        self.assertNotIn("Clothes/Wave", [s.name for s in dressed.switches], "a button that changes nothing that shows")

    def test_one_that_begins_on(self):
        prefab, dressed = opened("Kitsu.prefab", Files({"Values.asset": sample.values(Clothes_Scarf=1)}))
        self.assertIn(("Clothes/Scarf", True, [("Scarf", True)], [], ""), self.said(dressed))
        self.assertEqual((dressed.rest[node(prefab, "Scarf")], dressed.visible(node(prefab, "Scarf"))), (False, True))

    def test_a_picker_and_its_shape_keys(self):
        """An outfit picker: one setting, a toggle for each of its values, only one on at once. A shape key the one that begins on sets is put
        back with it off, and set again after."""
        smile, hat = "51" * 16, "52" * 16
        files = Files({**self.picker((1, smile), (2, hat), default=1), smile: clip("Smile", ("Body", 137, "blendShape.Smile", 100)),
                       hat: clip("No hat", ("Hat", 1, "m_IsActive", 0)), "Values.asset": sample.values(Clothes_Scarf=0),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Smiling", "type": 102, "parameter": "Outfit", "value": 1},
                                                         {"name": "Bare head", "type": 102, "parameter": "Outfit", "value": 2})})
        prefab, dressed = opened("Kitsu.prefab", files)
        found = {s[0]: s for s in self.said(dressed)}
        self.assertEqual(found["Clothes/Smiling"], ("Clothes/Smiling", True, [], [("Smile", 100.0)], "Outfit"))
        self.assertEqual(found["Clothes/Bare head"], ("Clothes/Bare head", False, [("Hat", False)], [], "Outfit"))
        first, body = dressed.from_switches, node(prefab, "Body")
        self.assertEqual([v for n, k, v in dressed.keys[:first] if k == "Smile" and n is body][-1], 0.0, "with all of them off")
        self.assertEqual([v for n, k, v in dressed.keys[first:] if k == "Smile" and n is body], [100.0], "as it begins")
        self.assertTrue(dressed.visible(node(prefab, "Hat")))

    def test_a_shape_key_the_prefab_sets(self):
        """One the prefab itself sets begins as it sets it, whatever the switch that begins on says: the switch still changes it."""
        smile = "51" * 16
        files = Files({**self.picker((1, smile), default=1), smile: clip("Smile", ("Body", 137, "blendShape.Smile", 100)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Smiling", "type": 102, "parameter": "Outfit", "value": 1})})
        prefab, dressed = opened("Mine.prefab", files)
        body = node(prefab, "Body")
        self.assertIn(("Clothes/Smiling", True, [], [("Smile", 100.0)], ""), self.said(dressed))
        self.assertEqual([v for n, k, v in dressed.keys if k == "Smile" and n is body][-1], 40.0, "as Mine.prefab sets it")

    @staticmethod
    def layers(*layers, params=("A", "B")) -> dict:
        """An animator with a layer for each of layers: [([(a Bool setting that has to be on)], an animation's GUID)], tried in order, from
        nothing, or (a Float setting, [(where, an animation's GUID)]) for a blend tree."""
        return {"FX.controller": sample.layered(*layers, params=params)}

    @staticmethod
    def settled(kept, **settings) -> tuple:
        """({what shows: whether}, {a shape key: its value}) by the animators kept with the avatar, with these settings changed."""
        state = {k: dict(v) for k, v in kept.state.items()}
        for name, value in settings.items():
            kept.live.set(state, name, value, 0)
        shows, keys = kept.live.seen(state, lambda n, path: (kept.where.get((n, path)),) * 2)
        return {n.name: on for n, on in shows.items()}, {k: round(v, 3) for (_n, k), v in keys.items()}

    def test_switches_together(self):
        """Its animators are kept with the avatar, so its switches work out together as they do in VRChat: here, with both on, a third
        layer puts the smile back."""
        smile, plain, hat = "51" * 16, "53" * 16, "52" * 16
        files = Files({**self.layers([(["A"], smile)], [(["B"], hat)], [(["A", "B"], plain)]), smile: clip("Smile", ("Body", 137, "blendShape.Smile", 100)),
                       plain: clip("Plain", ("Body", 137, "blendShape.Smile", 0)), hat: clip("No hat", ("Hat", 1, "m_IsActive", 0)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Smile", "type": 102, "parameter": "A"},
                                                         {"name": "Bare head", "type": 102, "parameter": "B"})})
        _, dressed = opened("Kitsu.prefab", files)
        found = {s[0]: s for s in self.said(dressed)}
        self.assertEqual(found["Clothes/Smile"][1:4], (False, [], [("Smile", 100.0)]))
        self.assertEqual(found["Clothes/Bare head"][1:4], (False, [("Hat", False)], []))
        self.assertEqual([s.setting for s in dressed.switches if s.setting], [("A", 1.0, 0), ("B", 1.0, 0)])
        kept = dressed.live
        self.assertEqual(self.settled(kept, A=1)[1], {"Smile": 100.0})
        self.assertEqual(self.settled(kept, A=1, B=1), ({"Hat": False}, {"Smile": 0.0}))
        again = toggles.Kept(animators.Live.unpack(kept.live.pack()), kept.where, kept.state)
        self.assertEqual(self.settled(again, A=1, B=1), ({"Hat": False}, {"Smile": 0.0}), "kept as text, and read back")
        self.assertIsNone(animators.Live.unpack("not what it kept"))

    def test_a_slider(self):
        """A radial puppet: a slider, from 0 to 1, of a blend tree's setting."""
        none, smile = "54" * 16, "51" * 16
        files = Files({**self.layers(("Size", [(0, none), (1, smile)])), smile: clip("Smile", ("Body", 137, "blendShape.Smile", 100)),
                       none: clip("None", ("Body", 137, "blendShape.Smile", 0)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Grin", "type": 203, "subParameters": ["Size"]})})
        _, dressed = opened("Kitsu.prefab", files)
        grin = next(s for s in dressed.switches if s.name == "Clothes/Grin")
        self.assertEqual((grin.slider, grin.on, grin.setting, [(k, v) for _, k, v in grin.keys]), (True, False, ("Size", 0.0, 0), [("Smile", 100.0)]))
        self.assertEqual(self.settled(dressed.live, Size=0.5)[1], {"Smile": 50.0})

    def test_a_slider_that_does_something_on_the_way(self):
        """One whose ends are as the avatar is, that hides the hat halfway, and one that smiles from a third to two thirds of the way: each is
        looked at where its animators ask for it, and between."""
        none, gone, smile = "54" * 16, "52" * 16, "51" * 16
        third = text((91, 1, "AnimatorController", {"m_AnimatorParameters": [{"m_Name": "Mood", "m_Type": 1}], "m_AnimatorLayers": [{"m_StateMachine": here(2), "m_DefaultWeight": 1, "m_SyncedLayerIndex": -1}]}),
                     (1107, 2, "AnimatorStateMachine", {"m_DefaultState": here(3), "m_AnyStateTransitions": [here(5)]}), (1102, 3, "AnimatorState", {"m_Motion": sample.NONE, "m_WriteDefaultValues": 1}),
                     (1102, 4, "AnimatorState", {"m_Motion": "{fileID: 7400000, guid: " + smile + ", type: 2}", "m_WriteDefaultValues": 1}),
                     (1101, 5, "AnimatorStateTransition", {"m_Conditions": [{"m_ConditionMode": m, "m_ConditionEvent": "Mood", "m_EventTreshold": v} for m, v in ((3, 0.33), (4, 0.66))],
                                                           "m_DstState": here(4), "m_HasExitTime": 0}))
        things = {smile: clip("Smile", ("Body", 137, "blendShape.Smile", 100)), none: clip("None", ("Hat", 1, "m_IsActive", 1)), gone: clip("No hat", ("Hat", 1, "m_IsActive", 0))}
        for controller, name, does in ((self.layers(("Size", [(0, none), (0.5, gone), (1, none)])), "Size", ([("Hat", False)], [])),
                                       ({"FX.controller": third}, "Mood", ([], [("Smile", 100.0)]))):
            files = Files({**controller, **things, "Clothes menu.asset": sample.menu("Clothes", {"name": "Slide", "type": 203, "subParameters": [name]})})
            _, dressed = opened("Kitsu.prefab", files)
            self.assertEqual([s[2:4] for s in self.said(dressed) if s[0] == "Clothes/Slide"], [does], name)
            self.assertEqual(self.settled(dressed.live, **{name: 0.5}), (dict(does[0]), dict(does[1])))
        live = dressed.live.live
        self.assertEqual(([round(v, 3) for v in live.between("Mood", 0, 0.0)], live.between("Other", 0, 0.0)), ([0.165, 0.33, 0.495, 0.66, 0.83], []))

    def test_a_part_way_blend_begins_from_the_material(self):
        """Half of an animation that sets a material's glow to 3 is halfway there from what the material has, not from nothing."""
        _, dressed = opened("Lively.prefab")
        kept, state, props = dressed.live, {k: dict(v) for k, v in dressed.live.state.items()}, {}
        kept.live.set(state, "Glow", 0.5, 0)
        kept.live.seen(state, lambda n, path: (kept.where.get((n, path)),) * 2, props=props, setting=lambda node, name: kept.settings.get((node, name), 0.0))
        self.assertEqual({n.name: v for (n, k), v in props.items() if k == "_EmissionStrength"}, {"Jacket": 2.0})

    def test_a_slider_that_hides_a_part(self):
        """One that hides what no toggle does: that part is still one the switches are about, as it begins."""
        none, gone = "54" * 16, "52" * 16
        files = Files({**self.layers(("Size", [(0, none), (1, gone)])), gone: clip("No hat", ("Hat", 1, "m_IsActive", 0)),
                       none: clip("None", ("Body", 137, "blendShape.Smile", 0)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Hat size", "type": 203, "subParameters": ["Size"]})})
        prefab, dressed = opened("Kitsu.prefab", files)
        hat = node(prefab, "Hat")
        slider = next(s for s in dressed.switches if s.name == "Clothes/Hat size")
        self.assertEqual(([(n.name, on) for n, on in slider.shows], dressed.rest.get(hat)), ([("Hat", False)], True))
        self.assertEqual(self.settled(dressed.live, Size=1)[0], {"Hat": False})

    def test_a_toggle_that_leaves_a_tile_out(self):
        """One that only tells a Poiyomi material to leave a tile of its UV map out: a switch, that cuts that tile, as its animators have it."""
        tile = "55" * 16
        files = Files({**self.layers([(["A"], tile)]), tile: clip("No cuff", ("Jacket/Jacket", 137, "material._UDIMDiscardRow1_0", 1)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "No cuff", "type": 102, "parameter": "A"})})
        prefab, dressed = opened("Kitsu.prefab", files)
        jacket = next(n for n in prefab.nodes if n.name == "Jacket" and n.mesh)
        cuff = next(s for s in dressed.switches if s.name == "Clothes/No cuff")
        self.assertEqual((cuff.on, cuff.shows, cuff.keys, cuff.cuts), (False, [], [], [(jacket, 0, [(0, 1)])]))
        self.assertEqual(dressed.cut.get(jacket), None, "it begins off")
        kept = dressed.live
        [tiling] = kept.tilings[jacket]
        state = {k: dict(v) for k, v in kept.state.items()}
        kept.live.set(state, "A", 1, 0)
        props = {}
        kept.live.seen(state, lambda n, path: (kept.where.get((n, path)),) * 2, props=props)
        self.assertEqual(toggles.cut_of(tiling, {**tiling["given"], **{p: v for (n, p), v in props.items() if n is jacket}}), {(0, 1)})
        self.assertEqual(toggles.cut_of(tiling, tiling["given"]), set())

    def test_a_toggle_that_swaps_a_material(self):
        """One that puts another material on a mesh: a switch, and the materials its animators can put on it are kept with them."""
        red = "56" * 16
        files = Files({**self.layers([(["A"], red)]), red: text((74, 7400000, "AnimationClip", {"m_Name": "Red", "m_FloatCurves": [], "m_PPtrCurves": [
                           {"curve": [{"time": 0, "value": ref("Red.mat", 2100000, 2)}], "attribute": "m_Materials.Array.data[0]", "path": "Body", "classID": 137,
                            "script": sample.NONE}], "m_AnimationClipSettings": {"m_LoopTime": 0}})),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Red", "type": 102, "parameter": "A"})})
        prefab, dressed = opened("Kitsu.prefab", files)
        body = node(prefab, "Body")
        swap = next(s for s in dressed.switches if s.name == "Clothes/Red")
        self.assertEqual((swap.on, swap.shows, swap.keys, swap.swaps), (False, [], [], [(body, 0, (GUID["Red.mat"], 2100000))]))
        self.assertNotEqual(body.materials[0][0], GUID["Red.mat"], "it begins off")
        self.assertEqual(dressed.live.worn[body], {0: [tuple(body.materials[0]), (GUID["Red.mat"], 2100000)]})
        state = {k: dict(v) for k, v in dressed.live.state.items()}
        dressed.live.live.set(state, "A", 1, 0)
        swaps = {}
        dressed.live.live.seen(state, lambda n, path: (dressed.live.where.get((n, path)),) * 2, swaps=swaps)
        self.assertEqual(swaps, {(body, 0): (GUID["Red.mat"], 2100000)})

    def test_a_toggle_that_only_works_with_another(self):
        """One that changes nothing by itself, only with another on: a switch too, that changes nothing as it begins."""
        hat, smile = "52" * 16, "51" * 16
        files = Files({**self.layers([(["A"], smile)], [(["A", "B"], hat)]), smile: clip("Smile", ("Body", 137, "blendShape.Smile", 100)),
                       hat: clip("No hat", ("Hat", 1, "m_IsActive", 0)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Smile", "type": 102, "parameter": "A"}, {"name": "And no hat", "type": 102, "parameter": "B"})})
        prefab, dressed = opened("Kitsu.prefab", files)
        found = {s.name: s for s in dressed.switches}
        both = found["Clothes/And no hat"]
        self.assertEqual((both.together, both.on, both.shows, both.keys, both.setting), (True, False, [], [], ("B", 1.0, 0)))
        self.assertEqual(dressed.rest.get(node(prefab, "Hat")), True, "what it shows with the other is one of the switches' parts")
        self.assertTrue(dressed.visible(node(prefab, "Hat")))
        self.assertEqual(self.settled(dressed.live, B=1), ({}, {}))
        self.assertEqual(self.settled(dressed.live, A=1, B=1), ({"Hat": False}, {"Smile": 100.0}))

    def test_a_two_axis_puppet(self):
        """Its two settings, each a slider from -1 to 1: one that only does something one way is one too."""
        none, smile, frown = "54" * 16, "51" * 16, "57" * 16
        files = Files({**self.layers(("Size", [(-1, frown), (0, none), (1, smile)])), smile: clip("Smile", ("Body", 137, "blendShape.Smile", 100)),
                       none: clip("None", ("Body", 137, "blendShape.Smile", 0)), frown: clip("Frown", ("Body", 137, "blendShape.Smile", 50)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Face", "type": 201, "subParameters": ["Size", "Other"]})})
        _, dressed = opened("Kitsu.prefab", files)
        face = {s.name: s for s in dressed.switches if s.name.startswith("Clothes/Face")}
        self.assertEqual(sorted(face), ["Clothes/Face (across)"], "the one way that does something")
        across = face["Clothes/Face (across)"]
        self.assertEqual((across.slider, across.low, across.setting), (True, -1.0, ("Size", 0.0, 0)))
        self.assertEqual(self.settled(dressed.live, Size=-1)[1], {"Smile": 50.0})

    def test_a_tile_a_vrcfury_toggle_brings_back(self):
        """A tile the material leaves out, that one of VRCFury's own toggles, on as it begins, brings back: a press of the menu's switches
        goes by that too, and doesn't cut it again."""
        jacket_text = Files().data(GUID["Jacket.prefab"], 10 ** 7).decode()
        at = jacket_text.index("Clothes/Jacket")
        head, tail = jacket_text[:at], jacket_text[at:]
        tail = tail.replace("          - rid: 1002\n", "          - rid: 1002\n          - rid: 1003\n", 1).replace("        allRenderers: 1\n", (
            "        allRenderers: 1\n    - rid: 1003\n      type: {class: PoiyomiUVTileAction, ns: VF.Model, asm: VRCFury}\n      data:\n"
            "        renderer: {fileID: 204}\n        row: 1\n        column: 0\n"), 1)
        tile = "55" * 16
        files = Files({"Jacket.prefab": (head + tail).encode(), **self.layers([(["A"], tile)]),
                       tile: clip("No cuff", ("Jacket/Jacket", 137, "material._UDIMDiscardRow2_0", 1)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "No cuff", "type": 102, "parameter": "A"})})
        prefab, dressed = opened("Kitsu.prefab", files)
        jacket = next(n for n in prefab.nodes if n.name == "Jacket" and n.mesh)
        self.assertNotIn((0, 1), {t for _slot, _uv, tiles in dressed.cut.get(jacket, []) for t in tiles}, "it comes in with that tile")
        [tiling] = dressed.live.tilings[jacket]
        kept = dressed.live
        told = lambda **settings: self.settings(kept, **settings).get("Jacket", {})   # noqa: E731
        self.assertEqual(toggles.cut_of(tiling, {**tiling["given"], **told()}), set(), "nor does a press cut it")
        self.assertEqual(toggles.cut_of(tiling, {**tiling["given"], **told(A=1)}), {(0, 2)}, "of another tile")
        off = next(s for s in dressed.switches if s.name == "Clothes/Jacket").setting[0]
        self.assertEqual(toggles.cut_of(tiling, {**tiling["given"], **told(**{off: 0})}), {(0, 1)}, "and with that one off, it's left out")

    def test_vrcfurys_own_menu(self):
        """A Full Controller's menu, under its prefix, works its own animator: a setting it doesn't share isn't the avatar's."""
        fc = lambda shared: sample.fury(9, 1, ("FullController", {   # noqa: E731
            "controllers": [{"controller": {"objRef": ref("FX.controller", 9100000, 2), "id": ""}, "type": 5}],
            "menus": [{"menu": {"objRef": ref("Clothes menu.asset", 11400000, 2), "id": ""}, "prefix": "Extra"}],
            "prms": [{"parameters": {"objRef": ref("Values.asset", 11400000, 2), "id": ""}}], "globalParams": shared}))
        for shared in ([], ["Clothes/Scarf"]):
            avatar = text(*sample.thing(1, "Kitsu"), (114, 5, "MonoBehaviour", {"m_GameObject": here(1), "m_Enabled": 1, "m_Script": sample.DESCRIPTOR,
                                                                               "m_Name": "", "customizeAnimationLayers": 0}),
                          fc(shared), *sample.thing(600, "Scarf", 2, (0, 1.4, 0), sample.cube(600, "Red.mat")))
            _, dressed = opened("Bare.prefab", Files({"Bare.prefab": avatar}))
            self.assertEqual([s[:3] for s in self.said(dressed)], [("Extra/Scarf", False, [("Scarf", True)])], shared)
            live = dressed.live.live
            self.assertEqual([live.given({0: {"Clothes/Scarf": 1.0, "Always": 0.0}}, own, whose) for _, own, whose in live.fx],
                             [{**own, **({"Clothes/Scarf": 1.0} if shared else {})} for _, own, _ in live.fx], "the avatar's settings, of the same names")

    def test_a_setting_two_of_them_share(self):
        """Two Full Controllers that share one setting, which only the first one's list begins on: it's one setting, so the other's animator
        begins with it on too."""
        hat = "52" * 16
        fc = lambda number, controller, prms, menus: sample.fury(number, 1, ("FullController", {   # noqa: E731
            "controllers": [{"controller": {"objRef": ref(controller, 9100000, 2), "id": ""}, "type": 5}], "prms": prms, "menus": menus, "globalParams": ["*"]}))
        avatar = text(*sample.thing(1, "Kitsu"), (114, 5, "MonoBehaviour", {"m_GameObject": here(1), "m_Enabled": 1, "m_Script": sample.DESCRIPTOR, "m_Name": "", "customizeAnimationLayers": 0}),
                      fc(9, "Wand.controller", [{"parameters": {"objRef": ref("Values.asset", 11400000, 2), "id": ""}}], [{"menu": {"objRef": ref("Clothes menu.asset", 11400000, 2), "id": ""}, "prefix": ""}]),
                      fc(19, "FX.controller", [], []), *sample.thing(600, "Hat", 2, (0, 1.4, 0), sample.cube(600, "Red.mat")))
        files = Files({"Bare.prefab": avatar, "Values.asset": sample.values(A=1), **self.layers([(["A"], hat)]), hat: clip("No hat", ("Hat", 1, "m_IsActive", 0)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "Bare head", "type": 102, "parameter": "A"})})
        prefab, dressed = opened("Bare.prefab", files)
        self.assertEqual(self.said(dressed), [("Bare head", True, [("Hat", False)], [], "")])
        self.assertEqual((dressed.visible(node(prefab, "Hat")), dressed.live.state[0]["A"]), (False, 1.0))

    def test_one_that_makes_a_part_nothing(self):
        """Some avatars hide a part by sizing it to nothing, not by turning it off."""
        gone = "53" * 16
        shrunk = text((74, 7400000, "AnimationClip", {"m_Name": "No hat", "m_FloatCurves": [], "m_PPtrCurves": [], "m_AnimationClipSettings": {"m_LoopTime": 0},
                                                      "m_ScaleCurves": [{"curve": {"serializedVersion": 2, "m_Curve": [{"time": 0, "value": "{x: 0, y: 0, z: 0}"}]},
                                                                         "path": "Hat"}]}))
        for default, on in ((0, False), (1, True)):
            files = Files({**self.picker((1, gone), default=default), gone: shrunk,
                           "Clothes menu.asset": sample.menu("Clothes", {"name": "Bare head", "type": 102, "parameter": "Outfit", "value": 1})})
            prefab, dressed = opened("Kitsu.prefab", files)
            self.assertEqual(self.said(dressed), [("Clothes/Bare head", on, [("Hat", False)], [], ""), ("Clothes/Jacket", True, [("Jacket", True)], [("Hide chest", 100.0)], "")])
            self.assertEqual(dressed.visible(node(prefab, "Hat")), not on)

    def test_what_a_menu_does_to_bones_and_materials(self):
        """A menu whose toggles and sliders resize, turn and lift, and change how materials look: each is a switch that says so, and what does
        nothing you'd see in Blender is counted."""
        prefab, dressed = opened("Lively.prefab")
        found = {s.name: ([n.name for n in s.moves], [(n.name, slot) for n, slot in s.tints]) for s in dressed.switches if s.setting}
        self.assertEqual(found, {"Hat off": (["Hat"], []), "Blue": ([], [("Body", 0)]), "Shine": ([], [("Jacket", 0)]), "Arm size": (["Upper Arm_L"], []),
                                 "Ribbon": (["Ribbon"], []), "Glow": ([], [("Jacket", 0)]), "Fade": ([], [("Jacket", 0)]),
                                 "Glow fully": ([], [("Jacket", 0)]), "Wink": ([], []), "Red skin": ([], []), "Scales": ([], []), "Patch": ([], []), "Balloon": (["Balloon"], [])})
        self.assertEqual([(s.name, s.together) for s in dressed.switches if s.name in ("Wink", "Patch")], [("Patch", False), ("Wink", True)])
        self.assertEqual([(n.name, key) for n, key in dressed.watched], [("Body", "Smile")], "what a toggle only does with another on")
        self.assertEqual(dressed.beyond, ["Arm up", "Purr"], "one that only turns an arm, which an avatar's walking does, and a sound")
        kept = dressed.live
        self.assertEqual({n.name: sized for n, sized in kept.moved.items()}, {"Hat": False, "Balloon": False, "Ribbon": False, "Upper Arm_L": True})
        self.assertEqual(({n.name: slots for n, slots in kept.tinted.items()}, sorted(kept.materials)), ({"Body": [0], "Jacket": [0]}, sorted(GUID[f"{m}.mat"] for m in ("Skin", "Silk", "Red", "Scales"))))
        self.assertEqual({(n.name, k): v for (n, k), v in kept.settings.items()}, {("Body", "_Color.r"): 1.0, ("Body", "_Color.g"): 0.5, ("Body", "_Color.b"): 0.25, ("Body", "_Color.a"): 1.0,
                                                                                   ("Jacket", "_EmissionStrength"): 1.0, ("Patch", "_UDIMDiscardRow0_0"): 1.0})
        self.assertEqual({n.name for n in kept.tilings}, {"Patch"}, "only what an animation tells a tile")
        self.assertIn((GUID["matcap.png"], False), kept.pictures, "a picture that only shows with one of them on")
        self.assertIn((GUID["cloth.png"], False), kept.pictures)
        files = Files({GUID["Scales.mat"]: sample.material("Scales", "mask.png", {"_ShaderOptimizerEnabled": 0, "_EnableEmission": 1, "_EmissionStrength": 1}, more={"_EmissionMap": "matcap.png"})})
        self.assertLessEqual({(GUID["mask.png"], False), (GUID["matcap.png"], False)}, set(opened("Lively.prefab", files)[1].live.pictures), "of a material that's only on with another toggle")

    @staticmethod
    def settings(kept, **settings) -> dict:
        """{a mesh: {a setting of its materials: its value}} by the animators kept with the avatar, with these settings changed."""
        state = {k: dict(v) for k, v in kept.state.items()}
        for name, value in settings.items():
            kept.live.set(state, name, value, 0)
        props, out = {}, {}
        kept.live.seen(state, lambda n, path: (kept.where.get((n, path)),) * 2, props=props, setting=lambda node, name: kept.settings.get((node, name), 0.0))
        for (n, name), value in props.items():
            out.setdefault(n.name, {})[name] = value
        return out

    def test_every_kind_of_toggle_vrcfury_has(self):
        """Sliders, materials, animations, settings they share with the avatar's menu, tags and pages: each is a switch that does what it does in VRChat."""
        prefab, dressed = opened("Busy.prefab")
        found = {s.name: s for s in dressed.switches}
        self.assertEqual(sorted(found), ["Clothes/Jacket", "Clothes/Scarf", "Face/Smile", "Hats/Flat", "Hats/None", "Hats/Tall", "Looks/Glow", "Looks/Hat off", "Looks/Pages", "Looks/Red skin",
                                         "Looks/Scarf and sign", "Wardrobe/Cap", "Wardrobe/Cheeks", "Wardrobe/More/Scarf again", "Wardrobe/Paint"])
        self.assertEqual(sorted(s.name for s in dressed.switches if s.on), ["Clothes/Jacket", "Face/Smile", "Hats/Tall", "Wardrobe/Cap"], "on as it begins")
        self.assertEqual({name: s.slider for name, s in found.items() if s.slider}, dict.fromkeys(["Face/Smile", "Looks/Glow", "Looks/Pages"], True))
        self.assertEqual(found["Face/Smile"].setting[1], 0.25)
        self.assertEqual([(found[f"Hats/{n}"].tags, found[f"Hats/{n}"].last) for n in ("Tall", "Flat", "None")], [(("hat",), False), (("hat", "head"), False), (("hat",), True)])
        self.assertEqual([found[n].setting[0] for n in ("Clothes/Scarf", "Looks/Scarf and sign", "Wardrobe/More/Scarf again")], ["Clothes/Scarf"] * 3, "one setting")
        shown = {n: dressed.visible(node(prefab, n)) for n in ("Sign", "Tall hat", "Flat hat", "Page 1", "Page 2", "Page 3", "Cap thing", "Helper")}
        self.assertEqual({n for n, on in shown.items() if on}, {"Tall hat", "Page 1", "Cap thing"})
        body = node(prefab, "Body")
        self.assertEqual({k: round(v, 3) for n, k, v in dressed.keys if n in (body, None)}, {"Hide chest": 100.0, "Smile": 20.0})
        at = lambda name, value=1.0: self.settled(dressed.live, **{found[name].setting[0]: value})   # noqa: E731
        self.assertEqual(at("Face/Smile")[1]["Smile"], 80.0)
        self.assertEqual(at("Clothes/Scarf")[0]["Sign"], True, "the menu's own toggle works it too")
        for value, page in ((0, "Page 1"), (0.4, "Page 2"), (0.6, "Page 2"), (0.7, "Page 3"), (1, "Page 3")):
            shows = at("Looks/Pages", value)[0]
            self.assertEqual([n for n in ("Page 1", "Page 2", "Page 3") if shows.get(n)], [page], value)
        glow = found["Looks/Glow"].setting[0]
        self.assertEqual([self.settings(dressed.live, **{glow: v}).get("Jacket", {}).get("_EmissionStrength") for v in (0, 0.5, 1)], [None, 2.0, 3.0], "bit by bit, from what its material has")
        self.assertEqual([(n.name, slot, to[0]) for n, slot, to in found["Looks/Red skin"].swaps], [("Body", 0, GUID["Red.mat"])])
        self.assertEqual([n.name for n in found["Looks/Hat off"].moves], ["Hat"], "what its animation does")

    def test_modular_avatars_menu(self):
        """Its items, by where they are among each other, and what the components on them do; one that only works by way of another."""
        prefab, dressed = opened("Busy.prefab")
        found = {s.name: s for s in dressed.switches}
        at = lambda name, value: self.settled(dressed.live, **{found[name].setting[0]: value})   # noqa: E731
        self.assertEqual([at("Wardrobe/Cap", v)[0].get("Cap thing", False) for v in (0, 1)], [False, True])
        self.assertEqual([at("Wardrobe/Cheeks", v)[1].get("Hide chest") for v in (0, 1)], [None, 60.0], "while what it shows is on")
        self.assertEqual([(n.name, slot, to[0]) for n, slot, to in found["Wardrobe/Paint"].swaps], [("Body", 0, GUID["Red.mat"])])
        self.assertEqual(found["Wardrobe/Paint"].shows, [], "one for its material doesn't hide it")

    def test_a_menu_that_is_in_itself(self):
        """One of Modular Avatar's that shows what's in the menu it's in: that once, and not itself again and again."""
        said = Files().data(GUID["Busy.prefab"], 1 << 30)
        at = said.index(b"&1342")
        files = Files({"Busy.prefab": said[:at] + said[at:].replace(b"menuSource_otherObjectChildren: {fileID: 0}", b"menuSource_otherObjectChildren: {fileID: 1300}", 1)})
        _, dressed = opened("Busy.prefab", files)
        self.assertEqual(sorted(s.name for s in dressed.switches if s.name.startswith("Wardrobe")),
                         ["Wardrobe/Cap", "Wardrobe/Cheeks", "Wardrobe/More/Cap", "Wardrobe/More/Cheeks", "Wardrobe/More/Paint", "Wardrobe/Paint"])

    def test_a_menu_with_two_of_one_name(self):
        """Both are there, and each can be told from the other."""
        smile = "51" * 16
        files = Files({**self.layers([(["A"], smile)], [(["B"], "52" * 16)]), smile: clip("Smile", ("Body", 137, "blendShape.Smile", 100)), "52" * 16: clip("No hat", ("Hat", 1, "m_IsActive", 0)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "On", "type": 102, "parameter": "A"}, {"name": "On", "type": 102, "parameter": "B"},
                                                         {"name": "Sound", "type": 102, "parameter": "Sound"})})
        _, dressed = opened("Kitsu.prefab", files)
        self.assertEqual([s.name for s in dressed.switches if s.setting], ["Clothes/On", "Clothes/On (2)"])
        self.assertEqual(dressed.beyond, ["Clothes/Sound"])

    def moved(self, dressed, prefab, **settings) -> dict:
        """{a part: [where, turned how, how big]} by the animators kept with the avatar, with these settings changed."""
        kept, state = dressed.live, {k: dict(v) for k, v in dressed.live.state.items()}
        for name, value in settings.items():
            kept.live.set(state, name.replace("_", " "), value, 0)
        which = lambda n, path, kind: kept.where.get((n, path)) if kept.where.get((n, path)) in kept.moved else None   # noqa: E731
        return {n.name: v for n, v in kept.live.moved(state, which, lambda n: (n.at, n.turn, n.size)).items()}

    def test_where_a_menu_puts_things(self):
        """Halfway between two turns is the short way from one to the other, not through nothing; what one says nothing of stays as the prefab has it."""
        prefab, dressed = opened("Lively.prefab")
        begins, half = self.moved(dressed, prefab), self.moved(dressed, prefab, Arm_size=0.5, Ribbon=0.5, Hat_off=1)
        self.assertEqual((begins["Upper Arm_L"][2], half["Upper Arm_L"][2]), ([1.0, 1.0, 1.0], [1.5, 1.25, 1.5]))
        self.assertEqual((half["Hat"][0], half["Hat"][2]), ([0.25, 2.5, 0.0], [0.5, 0.5, 0.5]))
        self.assertNotIn("Hat", begins)
        turn = half["Ribbon"][1]
        wanted = animators.turned(30, 0, -175)
        self.assertGreater(abs(sum(a * b for a, b in zip(turn, wanted))), 0.99999, "between 175 and -165 degrees, that are 20 apart")
        self.assertEqual(half["Ribbon"][0], list(node(prefab, "Ribbon").at))

    def test_a_turn_in_unitys_order(self):
        """By z first, then x, then y: Quaternion.Euler(90, 90, 0) turns what's along z down, and what's up to the right."""
        def turn(q, v):
            """A direction, turned."""
            x, y, z, w = q
            cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])   # noqa: E731
            t = [2 * c for c in cross((x, y, z), v)]
            return tuple(round(a + w * b + c, 6) + 0 for a, b, c in zip(v, t, cross((x, y, z), t)))
        q = animators.turned(90, 90, 0)
        self.assertEqual((turn(q, (0, 0, 1)), turn(q, (0, 1, 0))), ((0, -1, 0), (1, 0, 0)))
        self.assertEqual(turn(animators.turned(0, 0, 90), (1, 0, 0)), (0, 1, 0))

    def test_what_a_menu_tells_a_material(self):
        """How each looks with a toggle on is worked out as it would be with those settings in the material itself."""
        _, dressed = opened("Lively.prefab")
        silk = dressed.live.materials[GUID["Silk.mat"]]
        look = lambda **props: unitymaterials.look(unitymaterials.told(silk, {k.replace("__", "."): v for k, v in props.items()}))   # noqa: E731
        plain = look()
        self.assertEqual((plain["left"], plain["strength"], plain["matcaps"]), (1.0, 1.0, []))
        self.assertEqual((look(_DissolveAlpha=1)["left"], look(_DissolveAlpha=0.25)["left"], look(_EmissionStrength=3)["strength"]), (0.0, 0.75, 3.0))
        self.assertEqual(look(_MatcapEnable=1)["matcaps"][0]["picture"]["guid"], GUID["matcap.png"])
        self.assertEqual(look(_Color__r=0, _Color__b=1)["colour"], [0.0, unitymaterials.as_light([0.5])[0], 1.0, 1.0], "the ones it isn't told stay")
        self.assertEqual(look(_MainTex_ST__x=2, _MainTex_ST__w=0.5)["main"], {**plain["main"], "scale": [2, 1.0], "offset": [0.0, 0.5]})
        self.assertEqual(look(_MatcapEnable_silk=1), look(_MatcapEnable=1), "one with this material's name after it")
        self.assertEqual((look(_MatcapEnable_wool=1), look(_Glitter=1), look()), (plain, plain, plain), "another's, and one that doesn't show")
        self.assertEqual(unitymaterials.look(silk), plain, "the material itself is as it was")
        again = unitymaterials.from_kept(json.loads(json.dumps(unitymaterials.kept(silk))))
        self.assertEqual((unitymaterials.look(again), unitymaterials.look(unitymaterials.told(again, {"_MatcapEnable": 1.0}))), (plain, look(_MatcapEnable=1)), "kept as text, and read back")
        for bad in ({}, {**unitymaterials.kept(silk), "colours": {"_Color": [1]}}, {**unitymaterials.kept(silk), "pictures": {"_MainTex": 7}}, []):
            with self.assertRaises((KeyError, TypeError, ValueError, AttributeError)):
                unitymaterials.from_kept(bad)

    def test_one_only_a_named_material_listens_to(self):
        """Poiyomi's Renamed settings: the plain name isn't this material's any more, only the one with its name after it."""
        m = unitymaterials.read(sample.material("Blue Fur", None, {"_ShaderOptimizerEnabled": 0, "_EnableEmission": 1, "_EmissionStrength": 1},
                                                {"_EmissionStrengthAnimated": 2, "thry_rename_suffix": "Fur 1"}, colours={"_EmissionColor": (1, 1, 1, 1)}))
        look = lambda name: unitymaterials.look(unitymaterials.told(m, {name: 5}))["strength"]   # noqa: E731
        self.assertEqual((look("_EmissionStrength"), look("_EmissionStrength_Fur1"), look("_EmissionStrength_BlueFur")), (1.0, 5.0, 1.0))
        self.assertEqual(unitymaterials.look(unitymaterials.told(unitymaterials.from_kept(unitymaterials.kept(m)), {"_EmissionStrength_Fur1": 5}))["strength"], 5.0)

    def test_every_setting_a_look_goes_by_is_kept(self):
        """COUNTS says which of a material's settings are kept with an avatar: each that look() asks for has to be one."""
        asked = set()

        class Asked(dict):
            """What a material has, that notes each it's asked for, and has everything switched on."""
            def __init__(self, value):
                super().__init__()
                self.value = value

            def get(self, name, otherwise=None):
                asked.add(name)
                return self.value

            def __getitem__(self, name):
                return self.get(name)

            def __contains__(self, name):
                asked.add(name)
                return False
        for marks in ((), ("_WorkflowMode",), ("_ShaderOptimizerEnabled",), ("_lilToonVersion",)):
            m = unitymaterials.read(sample.material("Any", None))
            m.floats, m.words = dict.fromkeys(marks, 1.0), {"_EMISSION"}
            kind = unitymaterials.shader_of(m)
            m.floats, m.pictures, m.colours = Asked(1.0), Asked({"guid": "ab", "scale": [1.0, 1.0], "offset": [0.0, 0.0]}), Asked([1.0] * 4)
            with mock.patch.object(unitymaterials, "shader_of", lambda m, kind=kind: kind):
                unitymaterials.look(m)
            asked.add(kind)
        self.assertLessEqual({"poiyomi", "liltoon", "urp"}, asked, "one of each kind")
        asked -= {"poiyomi", "liltoon", "urp", ""}
        names = {n for n in asked if n.startswith("_")} | {"_DissolveAlpha", "_DissolveAlpha0", "_MainTex_ST"}
        self.assertGreater(len(names), 100)
        self.assertEqual({n for n in names if not unitymaterials.COUNTS.fullmatch(n)}, set())

    def test_a_tile_that_vanishes_bit_by_bit(self):
        """Poiyomi's other way to leave a tile out: a dissolve for each. It's left out once it's all gone."""
        gone = "55" * 16
        cloth = sample.material("Cloth", "cloth.png", {"_ShaderOptimizerEnabled": 0, "_EnableDissolve": 1, "_UVTileDissolveEnabled": 1, "_UVTileDissolveUV": 0})
        files = Files({**self.layers([(["A"], gone)]), "Cloth.mat": cloth, gone: clip("No cuff", ("Jacket/Jacket", 137, "material._UVTileDissolveAlpha_Row1_0", 1)),
                       "Clothes menu.asset": sample.menu("Clothes", {"name": "No cuff", "type": 102, "parameter": "A"})})
        prefab, dressed = opened("Kitsu.prefab", files)
        jacket = next(n for n in prefab.nodes if n.name == "Jacket" and n.mesh)
        self.assertEqual(next(s for s in dressed.switches if s.name == "Clothes/No cuff").cuts, [(jacket, 0, [(0, 1)])])
        [tiling] = dressed.live.tilings[jacket]
        self.assertEqual((toggles.cut_of(tiling, {"_UVTileDissolveAlpha_Row1_0": 0.8}), toggles.cut_of(tiling, {"_UDIMDiscardRow1_0": 1})), (set(), set()))

    def test_a_menu_in_itself(self):
        files = Files({"Clothes menu.asset": sample.menu("Clothes", {"name": "Again", "type": 103, "subMenu": ref("Menu.asset", 11400000, 2)},
                                                         {"name": "Scarf", "type": 102, "parameter": "Clothes/Scarf"})})
        self.assertEqual([s.name for s in opened("Kitsu.prefab", files)[1].switches].count("Clothes/Scarf"), 1)

    def test_a_damaged_menu_changes_nothing(self):
        for data in (b"", b"%YAML 1.1\n--- !u!114 &11400000\nMonoBehaviour:\n  controls: 7\n", b"\0" * 50):
            prefab, dressed = opened("Kitsu.prefab", Files({"Menu.asset": data}))
            self.assertNotIn("Scarf", [n.name for n in prefab.nodes if n.mesh and dressed.visible(n)])


class ReadingItsFiles(IsolatedTestCase):
    def test_unitys_text(self):
        [one] = unityyaml.objects("%YAML 1.1\n--- !u!114 &-5 stripped\nMonoBehaviour:\n  a: 'it''s'\n  b: \"\\u9AEA\"\n  c: {x: 1, y: {fileID: -7}}\n  d:\n  - e: 1\n    f: two words\n"
                                  "  - 3\n  g: a line that\n    goes on\n")
        self.assertEqual((one.kind, one.id, one.stripped), (114, -5, True))
        self.assertEqual(one.fields, {"a": "it's", "b": "\u9aea", "c": {"x": "1", "y": {"fileID": "-7"}}, "d": [{"e": "1", "f": "two words"}, "3"], "g": "a line that goes on"})
        with self.assertRaises(unityyaml.Unreadable):
            unityyaml.objects("not yaml")

    def test_unitys_numbers(self):
        """The xxHash64 of a part's place, as Unity makes them (these two are on every model there is)."""
        self.assertEqual(fbxparts.xxh64(b""), -1205034819632174695)
        numbers = fbxparts.numbers(fbxparts.read(sample.tiny_models()[0]))
        self.assertEqual(numbers[919132149155446097], ("GameObject", ""))
        self.assertEqual(numbers[-8679921383154817045], ("Transform", ""))

    def test_an_older_unitys_numbers(self):
        model = fbxparts.read(sample.tiny_models()[0])
        for meta in ("  fileIDToRecycleName:\n    100002: Hips\n    4300000: Body\n",
                     "  internalIDToNameTable:\n  - first:\n      1: 100002\n    second: Hips\n  - first:\n      43: 4300000\n    second: Body\n"):
            numbers = fbxparts.numbers(model, meta)
            self.assertEqual((numbers[100002], numbers[4300000]), (("GameObject", "Armature/Hips"), ("Mesh", "Body")))

    def test_a_damaged_model(self):
        good = sample.tiny_models()[0]
        for bad in (good[:60], good[:27] + b"\xff" * 40, b"; FBX 7.4.0 project file", b"", good[:200] + b"\0" * 9):
            try:
                fbxparts.read(bad)
            except fbxparts.NotAModel:
                continue
            self.assertLess(len(fbxparts.read(bad).nodes), 30)
        with self.assertRaises(fbxparts.NotAModel):
            fbxparts.read(good[:27] + b"\xff" * 40)

    def test_shape_keys(self):
        """Each by its channel's name, with all it moves, and how far on it all shows."""
        [(name, places, shapes)] = fbxparts.shape_keys(sample.tiny_models()[4])
        self.assertEqual((name, len(places)), ("Ball", 12))
        self.assertEqual([(s.name, s.full, s.steps, s.percent) for s in shapes],
                         [("Plain", 100, 1, 50), ("Renamed", 100, 1, 0), ("Tenfold", 1000, 1, 100), ("Between", 100, 2, 0), ("Last", 100, 1, 0)])
        moved = {s.name: dict(zip(s.moves()[0], zip(*[iter(s.moves()[1])] * 3))) for s in shapes}
        self.assertEqual(moved, {"Plain": {0: (0, 1, 0), 2: (0, 1, 0)}, "Renamed": {1: (0, 0, 1)}, "Tenfold": {0: (0, 10, 0)},
                                 "Between": {0: (6, 0, 0), 1: (6, 0, 0)}, "Last": {2: (0, 0, 3), 3: (0, 0, 3)}})
        self.assertEqual([(name, [s.name for s in shapes]) for name, _, shapes in fbxparts.shape_keys(sample.tiny_models()[0])], [("Body", ["Hide chest", "Smile"])])
        self.assertEqual(fbxparts.shape_keys(sample.tiny_models()[2]), [])

    def test_a_copy_without_the_ones_an_older_blender_stops_at(self):
        whole = sample.tiny_models()[4]
        copy = fbxparts.without_odd_shapes(whole)
        self.assertEqual((len(copy), sum(a != b for a, b in zip(copy, whole)) <= 16), (len(whole), True), "only what says whose its two shapes are")
        self.assertEqual([(s.name, s.steps) for s in fbxparts.shape_keys(copy)[0][2]], [("Plain", 1), ("Renamed", 1), ("Tenfold", 1), ("Between", 0), ("Last", 1)])
        self.assertIsNone(fbxparts.without_odd_shapes(copy))
        self.assertIsNone(fbxparts.without_odd_shapes(sample.tiny_models()[0]), "most have none")

    def test_damaged_shape_keys(self):
        """Read as far as they can be, or not at all: never an error of another kind."""
        whole = sample.tiny_models()[4]
        for bad in (b"", b"Kaydara FBX Binary", b"; FBX 7.4.0 project file"):
            with self.assertRaises(fbxparts.NotAModel):
                fbxparts.shape_keys(bad)
        for at in range(27, len(whole), 7):
            for bad in (whole[:at], whole[:at] + b"\xff\xff\xff\xff" + whole[at + 4:]):
                try:
                    for _name, _points, shapes in fbxparts.shape_keys(bad):
                        for shape in shapes:
                            shape.moves()
                    fbxparts.without_odd_shapes(bad)
                except fbxparts.NotAModel:
                    pass

    def test_what_a_material_looks_like(self):
        look = unitymaterials.look(unitymaterials.read(sample.material("Skin", "skin.png")))
        self.assertEqual((look["name"], look["main"]["guid"], look["colour"], look["alpha"], look["toon"]),
                         ("Skin", GUID["skin.png"], [1.0, *unitymaterials.as_light([0.5, 0.25]), 1.0], "SOLID", False))
        self.assertEqual([round(v, 4) for v in unitymaterials.as_light([0, 0.04, 0.5, 1])], [0, 0.0031, 0.214, 1])
        poiyomi = unitymaterials.look(unitymaterials.read(sample.material("Cloth", None, {"_ShaderOptimizerEnabled": 0, "_Mode": 1, "_Cutoff": 0.3, "_Cull": 0})))
        self.assertEqual((poiyomi["alpha"], poiyomi["cutoff"], poiyomi["two_sided"], poiyomi["toon"]), ("CUT", 0.3, True, True))
        lil = unitymaterials.look(unitymaterials.read(sample.material("Hair", None, {"_lilToonVersion": 34, "_TransparentMode": 2})))
        self.assertEqual((lil["alpha"], lil["toon"]), ("BLEND", True))
        self.assertIsNone(unitymaterials.read(b"not one"))

    def test_what_a_material_keeps_unused(self):
        """Unity leaves another shader's settings, and those of what's switched off, in the file."""
        urp = unitymaterials.look(unitymaterials.read(sample.material("Metal", None, {"_WorkflowMode": 1, "_Smoothness": 0.9, "_Glossiness": 0, "_GlossMapScale": 0})))
        self.assertEqual(urp["smooth"], 0.9)
        self.assertEqual(unitymaterials.look(unitymaterials.read(sample.material("Old", None, {"_Glossiness": 0.2, "_Smoothness": 0.9})))["smooth"], 0.2)
        glowed = sample.material("Lamp", None).replace(b"    - _MainTex:", b"    - _EmissionMap:\n        m_Texture: " + ref("skin.png", 2800000).encode() + b"\n    - _MainTex:").replace(
            b"    m_Colors:\n", b"    m_Colors:\n    - _EmissionColor: {r: 1, g: 1, b: 1, a: 1}\n")
        self.assertEqual(unitymaterials.look(unitymaterials.read(glowed))["strength"], 0.0, "it was switched off")
        self.assertEqual(unitymaterials.look(unitymaterials.read(glowed.replace(b"  stringTagMap", b"  m_ValidKeywords:\n  - _EMISSION\n  stringTagMap")))["strength"], 1.0)
        self.assertEqual(unitymaterials.look(unitymaterials.read(glowed.replace(b"0000000000000000f000000000000000", b"ab" * 16)))["strength"], 1.0, "another shader's: it may well")

    def test_poiyomis_four_glows(self):
        """The first that's on, and lit. One on what's see-through can glow where nothing else of it shows."""
        lamp = lambda **floats: unitymaterials.look(unitymaterials.read(sample.material("Lamp", None, {"_ShaderOptimizerEnabled": 0, **floats}).replace(   # noqa: E731
            b"    m_Colors:\n", b"    m_Colors:\n    - _EmissionColor: {r: 1, g: 0, b: 0, a: 1}\n    - _EmissionColor2: {r: 0, g: 0.5, b: 2, a: 1}\n")))
        first = lamp(_EnableEmission=1, _EmissionStrength=3, _EnableEmission2=1, _EmissionStrength2=1)
        self.assertEqual((first["glow"], first["strength"], first["glow_over"]), ([1, 0, 0], 3, False))
        for unlit in ({"_EnableEmission": 0, "_EmissionStrength": 3}, {"_EnableEmission": 1, "_EmissionStrength": 0}):
            third = lamp(**unlit, _EnableEmission2=1, _EmissionStrength2=1.5)
            self.assertEqual((third["glow"], third["strength"]), ([0, 0.25, 1], 3), "as light already, and never over 1")
        self.assertEqual(lamp(_EnableEmission3=0, _EmissionStrength3=4)["strength"], 0)
        clear = {"_EnableEmission": 1, "_EmissionStrength": 1, "_Mode": 3, "_SrcBlend": 1, "_AlphaPremultiply": 1}
        self.assertTrue(lamp(**clear)["glow_over"])
        for unlike in ({"_Mode": 0}, {"_SrcBlend": 5}, {"_AlphaPremultiply": 0}):
            self.assertFalse(lamp(**{**clear, **unlike})["glow_over"], unlike)

    def test_matcaps(self):
        """Poiyomi's four and lilToon's two: each with its masks, and how it's laid on."""
        caps = lambda more, floats, **colours: unitymaterials.look(unitymaterials.read(sample.material("Shiny", None, floats, more=more, colours=colours)))["matcaps"]   # noqa: E731
        guid = lambda cap: (cap["picture"]["guid"], [(m["guid"], which, dark) for m, which, dark in cap["masks"]])   # noqa: E731
        laid = lambda cap: {k: cap[k] for k in unitymaterials.MIXES if cap[k]}   # noqa: E731
        poi = {"_ShaderOptimizerEnabled": 0, "_MatcapEnable": 1}
        [one] = caps({"_Matcap": "matcap.png", "_MatcapMask": "mask.png"}, {**poi, "_MatcapIntensity": 2, "_MatcapMaskChannel": 2, "_MatcapNormal": 0.25, "_MatcapRotation": 0.5},
                     _MatcapColor=(1, 0.5, 0, 0.5))
        self.assertEqual((guid(one), laid(one), one["strength"], one["border"], one["bumps"], one["turn"]),
                         ((GUID["matcap.png"], [(GUID["mask.png"], "B", False)]), {"replace": 1}, 1, 0.43, 0.25, 0.5), "as Poiyomi lays it when nothing says")
        self.assertEqual([round(c, 3) for c in one["colour"]], [1, 0.214, 0])
        second = {"_ShaderOptimizerEnabled": 0, "_Matcap2Enable": 1, "_Matcap2Replace": 0, "_Matcap2Screen": 0.5, "_Matcap2MaskGlobalMask": 7}
        shared = {"_Matcap2": "cloth.png", "_Matcap2Mask": "mask.png", "_GlobalMaskTexture1": "skin.png"}
        [two] = caps(shared, {**second, "_GlobalMaskTexturesEnable": 1})
        self.assertEqual((guid(two), laid(two)), ((GUID["cloth.png"], [(GUID["mask.png"], "R", False), (GUID["skin.png"], "B", False)]), {"screen": 0.5}), "the seventh of sixteen")
        self.assertEqual(len(caps(shared, second)[0]["masks"]), 1, "those it shares are off")
        self.assertEqual(guid(caps(shared, {**second, "_GlobalMaskTexturesEnable": 1, "_Matcap2MaskGlobalMaskBlendType": 0})[0])[1], [(GUID["skin.png"], "B", False)], "in place of its own")
        lil = {"_lilToonVersion": 34, "_UseMatCap": 1, "_UseMatCap2nd": 1, "_MatCapBlendMode": 3, "_MatCapBlend": 0.5}
        first, other = caps({"_MatCapTex": "matcap.png", "_MatCap2ndTex": "cloth.png", "_MatCap2ndBlendMask": "mask.png"}, lil)
        self.assertEqual((guid(first), laid(first), first["strength"], guid(other), laid(other)),
                         ((GUID["matcap.png"], []), {"multiply": 1}, 0.5, (GUID["cloth.png"], [(GUID["mask.png"], "R", False)]), {"add": 1}))
        for none in (({}, poi), ({"_Matcap": "matcap.png"}, {**poi, "_MatcapEnable": 0}), ({"_Matcap": "matcap.png"}, {**poi, "_MatcapIntensity": 0}),
                     ({"_Matcap": "matcap.png"}, {**poi, "_MatcapReplace": 0}), ({"_Matcap": "matcap.png"}, {"_MatcapEnable": 1, "_Smoothness": 1})):
            self.assertEqual(caps(*none), [], none)

    def test_layers(self):
        """Poiyomi's four decals, and lilToon's second and third colours: which are there, how each is laid, and what an animation changes."""
        read = lambda more, floats, **colours: unitymaterials.read(sample.material("Coat", None, floats, more=more, colours=colours))   # noqa: E731
        layers = lambda m, **props: unitymaterials.look(unitymaterials.told(m, props))["layers"]   # noqa: E731
        poi = {"_ShaderOptimizerEnabled": 0, "_DecalEnabled": 1, "_DecalBlendAlpha": 1, "_DecalBlendType": 2, "_DecalRotation": 90, "_DecalEnabled2": 1, "_DecalBlendAlpha2": 0}
        coat = read({"_DecalTexture": "cloth.png", "_DecalMask": "mask.png", "_DecalTexture2": "skin.png"}, poi, _DecalPosition=(0.25, 0.5, 0, 0), _DecalScale=(0.5, 0.2, 1, 0), _DecalColor=(1, 1, 1, 0.5))
        [one] = layers(coat)
        self.assertEqual((one["picture"]["guid"], one["lays"], one["alpha"], one["share"], one["clip"], one["cuts"], one["glow"], one["uv"], [round(v, 3) for v in (*one["at"], *one["size"])],
                          [(mask["guid"], which, dark) for mask, which, dark in one["masks"]]),
                         (GUID["cloth.png"], "MULTIPLY", 0.5, 1.0, True, 0, 0.0, 0, [0.15, 0.75, 0.5, 0.2], [(GUID["mask.png"], "R", False)]), "turned a quarter, its corner is on the other side")
        _, two = layers(coat, _DecalBlendAlpha2=0.75)
        self.assertEqual((two["picture"]["guid"], two["share"], two["masks"][0][1]), (GUID["skin.png"], 0.75, "B"), "one a toggle brings out, where its own channel of the mask says")
        self.assertEqual(len(layers(coat, _DecalBlendAlpha2_coat=0.75)), 2, "by its material's own name for it")
        self.assertEqual(unitymaterials.shown(unitymaterials.look(coat)), [(GUID["cloth.png"], False), (GUID["mask.png"], True)])
        again = unitymaterials.from_kept(json.loads(json.dumps(unitymaterials.kept(coat))))
        self.assertEqual(layers(again, _DecalBlendAlpha2=0.75), layers(coat, _DecalBlendAlpha2=0.75), "kept as text, and read back")
        for off in ({"_DecalEnabled": 0}, {"_DecalBlendAlpha": 0}, {"_DecalTextureUV": 5}, {"_DecalScale.r": 0}, {"_DecalColor.a": 0}):
            self.assertEqual(layers(coat, **off), [], off)
        self.assertEqual([c["glow"] for c in layers(coat, _DecalBlendAlpha=0, _DecalEmissionStrength=3)], [3.0], "one that only glows")
        themed = read({}, {**poi, "_DecalColorThemeIndex": 2, "_DecalHueShiftEnabled": 1, "_DecalHueShift": 1.25}, _GlobalThemeColor1=(0, 1, 0, 1), _DecalColor=(1, 0, 0, 1))
        self.assertEqual([(c["colour"], c["picture"], c["hue"]) for c in layers(themed)], [([0.0, 1.0, 0.0], None, 0.25)], "in the colour the material shares")
        lil = {"_lilToonVersion": 34, "_UseMain2ndTex": 1, "_Main2ndTexBlendMode": 3, "_Main2ndTexAngle": 3.14159265, "_Main2ndTexIsDecal": 1, "_UseMain3rdTex": 1, "_Main3rdTex_UVMode": 1, "_Main3rdTexAlphaMode": 2}
        coat = read({"_Main2ndTex": "cloth.png", "_Main2ndBlendMask": "mask.png"}, lil, _Color3rd=(1, 0, 0, 0.25))
        coat.pictures["_Main2ndTex"].update(scale=[2.0, 4.0], offset=[-0.5, 0.0])
        first, other = layers(coat)
        self.assertEqual((first["lays"], first["clip"], first["size"], [round(v, 3) for v in first["at"]], first["masks"][0][1]), ("MULTIPLY", True, [2.0, 4.0], [1.5, 1.0], "R"))
        self.assertEqual((other["picture"], other["lays"], other["alpha"], other["uv"], other["cuts"], other["clip"]), (None, "MIX", 0.25, 1, 2, False))
        self.assertEqual(layers(coat, _UseMain2ndTex=0, _Main3rdTex_UVMode=4), [], "nor one that goes by which way it faces")

    def test_a_shader_hoard_doesnt_know(self):
        """Its picture is the likeliest by its name, and one made of layers has each that's on: it doesn't come out blank."""
        def read(more, floats=None, **colours):
            """What one comes to, the same as when it's been kept as text with an avatar's toggles."""
            m = unitymaterials.read(sample.material("Odd", None, floats, shader="ab" * 16, more=more, colours=colours))
            m.colours = {n: c for n, c in m.colours.items() if n in colours}
            seen = unitymaterials.look(m)
            self.assertEqual(unitymaterials.look(unitymaterials.from_kept(json.loads(json.dumps(unitymaterials.kept(m))))), seen)
            return seen
        guid = lambda seen: seen["main"] and seen["main"]["guid"]   # noqa: E731
        self.assertEqual(guid(read({"_NoiseTex": "mask.png", "_Sheet": "cloth.png", "_SurfaceTex": "skin.png"})), GUID["skin.png"])
        self.assertEqual(guid(read({"_NoiseTex": "mask.png", "_Sheet": "cloth.png"})), GUID["cloth.png"])
        self.assertEqual(guid(read({"_NoiseTex": "mask.png", "_Sheet": "cloth.png", "_MainTex": "skin.png"})), GUID["skin.png"], "one it says itself")
        plain = read({"_NoiseTex": "mask.png"}, _OutlineColor=(1, 0, 0, 1), _SkinColor=(0, 1, 0, 1), _Tint2=(0, 0, 1, 1))
        self.assertEqual((guid(plain), plain["colour"]), (None, [0.0, 1.0, 0.0, 1.0]))
        self.assertEqual(read({})["colour"], [1.0] * 4)
        on = lambda *names, **more: {**{f"_{n}_Enabled": 1 for n in names}, **more}   # noqa: E731
        layers = read({"_Ring_1_Texture": "skin.png", "_Ring_1_Noise_Texture": "matcap.png", "_Ring_2_Texture": "cloth.png", "_Fan_1_Texture": "matcap.png", "_Decal_1_Texture": "mask.png", "_Flat_2_Texture": "cloth.png"},
                      on("Ring_1", "Decal_1", "Flat_2", "Fan_1", "Gone_1", _Ring_2_Enabled=0, _Ring_1_SpiralCount=-1.5, _Ring_1_Size=2, _Fan_1_PolarAngle_Multiply=2, _Decal_1_Blend=20, _Decal_1_Opacity=0.5, _Decal_1_Rotation=90),
                      _Decal_1_Scale=(0.5, 0.2, 0, 0), _Decal_1_Position=(-0.25, 0, 0, 0), _Decal_1_Color=(0, 1, 0, 1), _Background_Color=(0, 0, 1, 0))
        self.assertEqual((guid(layers), layers["colour"], layers["alpha"]), (None, [0.0, 0.0, 1.0, 1.0], "SOLID"))
        self.assertEqual([(c["picture"]["guid"], c["round"], c["clip"]) for c in layers["layers"]],
                         [(GUID["matcap.png"], [2.0, 0.0, 1 / 9], False), (GUID["skin.png"], [-2.0, 2.0, 0.0], False), (GUID["cloth.png"], None, True), (GUID["mask.png"], None, True)],
                         "its first ones, its second, and its decals")
        last = layers["layers"][-1]
        self.assertEqual((last["lays"], last["share"], last["colour"], [round(v, 3) for v in (*last["at"], *last["size"])]), ("SUBTRACT", 0.5, [0.0, 1.0, 0.0], [0.15, 0.75, 0.5, 0.2]), "where a Poiyomi one would be")

    def test_one_that_was_another_shaders(self):
        """It has the settings of both: its shader says which counts."""
        both = {"_lilToonVersion": 34, "_ShaderOptimizerEnabled": 1, "_UseMain2ndTex": 1, "_DecalEnabled": 1, "_DecalBlendType": 8, "_DecalBlendAlpha": 1}
        m = unitymaterials.read(sample.material("Turned", None, both))
        for shader, kind, lays in (("ab" * 16, "poiyomi", "ADD"), (next(iter(unitymaterials._LILTOONS)) + "0" * 24, "liltoon", "MIX")):
            m.shader = shader
            self.assertEqual((unitymaterials.shader_of(m), [c["lays"] for c in unitymaterials.look(m)["layers"]]), (kind, [lays]))
        del m.floats["_ShaderOptimizerEnabled"]
        m.shader = "ab" * 16
        self.assertEqual(unitymaterials.shader_of(m), "liltoon", "a lilToon Hoard doesn't know the number of")

    def test_the_pictures_a_look_needs(self):
        seen = unitymaterials.look(unitymaterials.read(sample.material("Shiny", "skin.png", {"_ShaderOptimizerEnabled": 0, "_MatcapEnable": 1}, more={
            "_Matcap": "matcap.png", "_MatcapMask": "mask.png", "_DetailTex": "cloth.png"})))
        self.assertEqual(unitymaterials.needed(seen), [GUID["skin.png"], GUID["matcap.png"], GUID["mask.png"]], "not one nothing here shows")

    def test_a_variant_takes_the_rest_from_its_parent(self):
        parent = unitymaterials.read(sample.material("Skin", "skin.png", {"_Cutoff": 0.7}))
        child = unitymaterials.read(sample.material("Child", None).replace(b"  m_Name: Child", b"  m_Name: Child\n  m_Parent: " + ref("Skin.mat", 2100000, 2).encode()))
        whole = unitymaterials.whole_of(child, {GUID["Skin.mat"]: parent}.get)
        self.assertEqual((whole.name, whole.pictures["_MainTex"]["guid"], whole.floats["_Cutoff"]), ("Child", GUID["skin.png"], 0.7))
        child.parent = GUID["Skin.mat"]
        parent.parent = GUID["Skin.mat"]
        self.assertEqual(unitymaterials.whole_of(child, {GUID["Skin.mat"]: parent}.get).name, "Child", "one that's its own parent ends")


if __name__ == "__main__":
    unittest.main()
