"""Unity's prefabs, without Unity: what's in one, how its outfits go on its avatar, and what shows as it begins (Hoard's own
readers, that Hoard for Blender shares). On an avatar made here (tests/blender/sample_prefabs.py)."""
from __future__ import annotations

import unittest

from hoard import animators, dressing, fbxparts, prefabs, toggles, unitymaterials, unityyaml
from tests.blender import sample_prefabs as sample
from tests.blender.sample_prefabs import GUID, clip, here, ref, text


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


class WhatsInOne(unittest.TestCase):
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
        files = Files()
        mine = text(sample.used(sample.MINE, "Kitsu.prefab", gone=[sample.WORN_ONE ^ 201]))
        files.files[GUID["Mine.prefab"]] = ("Assets/Mine.prefab", mine)
        for name in ("Mine.prefab", "Mine again.prefab"):
            prefab = prefabs.open_prefab(files, GUID[name])
            self.assertFalse({"Jacket", "Ribbon", "Ribbon end"} & {n.name for n in prefab.nodes})
            self.assertEqual(prefab.models, [GUID["Kitsu.fbx"]])

    def test_a_model_that_isnt_here(self):
        prefab, _ = opened("Broken.prefab")
        self.assertEqual(prefab.missing, {"ab" * 16: "a prefab or a model"})
        self.assertEqual([n.name for n in prefab.nodes if n.mesh], ["Broken"])

    def test_one_in_itself_ends(self):
        prefab = prefabs.open_prefab(Files({"Bare.prefab": text(sample.used(1, "Bare.prefab"))}), GUID["Bare.prefab"])
        self.assertLess(len(prefab.nodes), 3)

    def test_what_isnt_one(self):
        for data, why in ((b"\0\1\2binary", "binary form"), (None, "isn't there")):
            files = Files({"Bare.prefab": data} if data else None)
            files.files.pop(GUID["Bare.prefab"]) if data is None else None
            with self.assertRaisesRegex(prefabs.CantOpen, why):
                prefabs.open_prefab(files, GUID["Bare.prefab"])


class OnTheAvatar(unittest.TestCase):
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

    def test_bones_names(self):
        for name, human in (("Left arm", "LeftUpperArm"), ("mixamorig:LeftForeArm", "LeftLowerArm"), ("Bip01 L Thigh", "LeftUpperLeg"), ("J_Bip_R_UpperArm", "RightUpperArm"),
                            ("Hips", "Hips"), ("UpperLeg.R", "RightUpperLeg"), ("Chest_L", ""), ("Tail", ""), ("Hand", "")):
            self.assertEqual(dressing.human_name(name), human, name)


class AsItBegins(unittest.TestCase):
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

    def test_what_a_toggle_that_begins_on_sets(self):
        self.assertEqual(opened("Kitsu.prefab")[1].keys, [(None, "Hide chest", 100.0)])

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

    def test_a_damaged_animator_changes_nothing(self):
        for data in (b"", b"%YAML 1.1\n--- !u!91 &9100000\nAnimatorController:\n  m_AnimatorLayers:\n  - m_StateMachine: {fileID: 9}\n", b"\0" * 50):
            self.assertIn("Scarf", self.shown("Kitsu.prefab", Files({"FX.controller": data})))


class Animators(unittest.TestCase):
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

    def test_a_long_dance_isnt_read(self):
        reader = animators.Reader(lambda guid, limit: None if limit == animators.MAX_CLIP else b"")
        self.assertIsNone(reader.clip("ee" * 16, 7400000))


class ReadingItsFiles(unittest.TestCase):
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
        for meta in ("  fileIDToRecycleName:\n    100002: Armature/Hips\n    4300000: Body\n",
                     "  internalIDToNameTable:\n  - first:\n      1: 100002\n    second: Armature/Hips\n  - first:\n      43: 4300000\n    second: Body\n"):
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

    def test_what_a_material_looks_like(self):
        look = unitymaterials.look(unitymaterials.read(sample.material("Skin", "skin.png")))
        self.assertEqual((look["name"], look["main"]["guid"], look["colour"], look["alpha"], look["toon"]), ("Skin", GUID["skin.png"], [1.0, 0.5, 0.25, 1.0], "SOLID", False))
        poiyomi = unitymaterials.look(unitymaterials.read(sample.material("Cloth", None, {"_ShaderOptimizerEnabled": 0, "_Mode": 1, "_Cutoff": 0.3, "_Cull": 0})))
        self.assertEqual((poiyomi["alpha"], poiyomi["cutoff"], poiyomi["two_sided"], poiyomi["toon"]), ("CUT", 0.3, True, True))
        lil = unitymaterials.look(unitymaterials.read(sample.material("Hair", None, {"_lilToonVersion": 34, "_TransparentMode": 2})))
        self.assertEqual((lil["alpha"], lil["toon"]), ("BLEND", True))
        self.assertIsNone(unitymaterials.read(b"not one"))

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
