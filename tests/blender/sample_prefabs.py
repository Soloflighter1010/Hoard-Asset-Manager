"""An avatar set up in Unity, made here: prefabs in prefabs, an outfit VRCFury joins to the avatar, an animator that turns
things off, and the models they're made of. What each has in it is said beside it. Used by the tests of Hoard's own
readers (tests/test_prefabs.py, with tiny models this writes) and by those run in Blender (with models Blender wrote).
"""
from __future__ import annotations

import struct
import zlib

from hoard import animators, fbxparts

# What Lively.prefab's menu does: {an animation: (what it sets, as clip() has it, and what it moves)}
ARM = "Armature/Hips/Spine/Chest/Shoulder_L/Upper Arm_L"
SILK, SKIN = ("Jacket/Jacket", 137), ("Body", 137)
LIVELY = {"Arm 1": ([], [(ARM, "Scale", (1, 1, 1))]), "Arm 2": ([], [(ARM, "Scale", (2, 1.5, 2))]), "Arm up": ([], [(ARM, "Euler", (0, 20, 60))]),
          "Ribbon left": ([], [("Jacket/Armature/Hips/Spine/Chest/Ribbon", "Euler", (30, 0, 175))]), "Ribbon right": ([], [("Jacket/Armature/Hips/Spine/Chest/Ribbon", "Euler", (30, 0, -165))]),
          "Hat off": ([], [("Hat", "Position", (0.25, 2.5, 0)), ("Hat", "Scale", (0.5, 0.5, 0.5))]),
          "Blue": ([(*SKIN, f"material._Color.{c}", v) for c, v in zip("rgba", (0, 0, 1, 1))], []),
          "Dark": ([], []), "Glowing": ([(*SILK, "material._EmissionStrength", 3)], []),
          "Shine": ([(*SILK, "material._MatcapEnable", 1)], []), "There": ([(*SILK, "material._DissolveAlpha", 0)], []), "Gone": ([(*SILK, "material._DissolveAlpha", 1)], []),
          "Heard": ([("Hat", 82, "m_Volume", 1)], []), "Wink": ([("Body", 137, "blendShape.Smile", 100)], []), "Patched": ([("Patch", 23, "material._UDIMDiscardRow0_0", 0)], []),
          "Blown up": ([], [("Balloon", "Scale", (0.2, 0.2, 0.2))]), "Lifted": ([], [("Star", "Position", (0, 1.5, 0))])}

GUID = {n: f"{k:032x}" for k, n in enumerate((
    "Kitsu.fbx", "Jacket.fbx", "Kitsu.prefab", "Mine.prefab", "Mine again.prefab", "Jacket.prefab", "Hat.prefab", "Fish.prefab", "Skin.mat", "Cloth.mat",
    "Red.mat", "FX.controller", "Values.asset", "Scarf on.anim", "Scarf off.anim", "Badge off.anim", "skin.png", "cloth.png", "Bare.prefab", "Broken.prefab", "Plain.prefab",
    "Unpacked.prefab", "Twins.prefab", "Brooch.prefab", "Single.fbx", "Single.prefab", "Old jacket.fbx", "Old jacket.prefab",
    "Cape.fbx", "All unpacked.prefab", "Cape alone.prefab", "Odd.fbx", "Odd.prefab", "Held.prefab", "Moved.prefab", "Shiny.mat", "matcap.png", "mask.png", "Held jacket.prefab",
    "Showroom.unity", "Lamp.prefab", "Lamps.unity", "Fitted.prefab", "Crowd.unity", "Sparks.prefab", "Spark.mat", "Camp.unity", "Breath.prefab",
    "Lit.unity", "Baked.unity", "Lost.unity", "House.fbx", "LightingData.asset", "Lost lighting.asset", "Light 0.hdr", "Light 1.hdr", "Apart.unity", "Apart lighting.asset",
    "Posts.unity", "Posts lighting.asset", "Posts.fbx", "Menu.asset", "Clothes menu.asset", "Lively.prefab", "Posed.prefab", "Silk.mat", "Lively.controller", "Lively menu.asset",
    "Patch.mat", "Red skin.anim", "Wand.prefab", "Wand.controller", "Wand menu.asset",
    *(f"{n}.anim" for n in LIVELY), "Busy.prefab", "Scales.anim", "Scales.mat", "Layers.mat", "Swinging jacket.prefab"), 0xE00)}
CUBE = "{fileID: 10202, guid: 0000000000000000e000000000000000, type: 0}"
NONE = "{fileID: 0}"
DESCRIPTOR = "{fileID: 542108242, guid: 67cc4cb7839cd3741b63733d5adf0442, type: 3}"
FURY = "{fileID: 11500000, guid: d9e94e501a2d4c95bff3d5601013d923, type: 3}"
HELD_BY = "{fileID: 1, guid: 58e2f01a24261a14cb82e6d3399e8b16, type: 3}"   # VRChat's constraints: which one it is, its fields say
SWINGS = "{fileID: 1661641543, guid: 2a2c05204084d904aa4945ccff20d8e5, type: 3}"   # VRChat's PhysBone
SCRIPT = "{fileID: 11500000, guid: 0000000000000000000000000000e5c1, type: 3}"   # Modular Avatar's: Hoard knows them by their fields
BIG = 0x7FFFFFFFFFFFFFFF
KITSU, COAT, WORN_ONE, HAT, FISH, MINE, AGAIN, HELD = (1 << n for n in range(40, 48))   # one prefab's use of another: what's in it gets this in its number


# ----------------------------------------------------------------------------- Unity's text

def _said(value, pad: str) -> str:
    """A field's value, as Unity writes it: a dict or a list on lines of its own."""
    if isinstance(value, dict):
        return "\n" + "".join(f"{pad}{k}:{_said(v, pad + '  ')}" for k, v in value.items())
    if isinstance(value, list):
        if not value:
            return " []\n"
        out = "\n"
        for item in value:
            if isinstance(item, dict):
                inner = "".join(f"{pad}{k}:{_said(v, pad + '  ')}" for k, v in item.items())
                out += pad[:-2] + "- " + inner[len(pad):]
            else:
                out += f"{pad[:-2]}- {item}\n"
        return out
    return f" {value}\n"


def text(*things) -> bytes:
    """A file of these: (Unity's number for what it is, its number, its kind's name, its fields)."""
    out = "%YAML 1.1\n%TAG !u! tag:unity3d.com,2011:\n"
    for kind, number, name, fields in things:
        out += f"--- !u!{kind} &{number}{' stripped' if 'm_CorrespondingSourceObject' in fields and 'm_PrefabInstance' in fields else ''}\n{name}:" + _said(fields, "  ")
    return out.encode()


def ref(name: str, number: int = 0, kind: int = 3) -> str:
    """How a field names a part of another file."""
    return f"{{fileID: {number}, guid: {GUID[name]}, type: {kind}}}"


def here(number: int) -> str:
    """How a field names something in its own file."""
    return f"{{fileID: {number}}}"


def xyz(*v) -> str:
    """A position, or with four a rotation."""
    return "{" + ", ".join(f"{k}: {n}" for k, n in zip("xyzw", v)) + "}"


def thing(number: int, name: str, parent: int = 0, at=(0, 0, 0), more=(), on: int = 1):
    """A GameObject with its Transform (number + 1), and more on it."""
    return [(1, number, "GameObject", {"m_Name": name, "m_TagString": "Untagged", "m_IsActive": on}),
            (4, number + 1, "Transform", {"m_GameObject": here(number), "m_LocalRotation": xyz(0, 0, 0, 1), "m_LocalPosition": xyz(*at),
                                          "m_LocalScale": xyz(1, 1, 1), "m_Father": here(parent)}), *more]


def cube(number: int, material: str) -> list:
    """What makes a GameObject one of Unity's own cubes."""
    return [(33, number + 2, "MeshFilter", {"m_GameObject": here(number), "m_Mesh": CUBE}),
            (23, number + 3, "MeshRenderer", {"m_GameObject": here(number), "m_Enabled": 1, "m_Materials": [ref(material, 2100000, 2)]})]


def fury(number: int, on: int, *features) -> tuple:
    """VRCFury's component: its features, and their actions, by number. features: [(its class, its data)]; the first is the one it's
    for, and the others are its actions."""
    return (114, number, "MonoBehaviour", {"m_GameObject": here(on), "m_Enabled": 1, "m_Script": FURY, "m_Name": "", "content": {"rid": 1000}, "references": {
        "version": 2, "RefIds": [{"rid": 1000 + n, "type": f"{{class: {kind}, ns: VF.Model, asm: VRCFury}}", "data": data} for n, (kind, data) in enumerate(features)]}})


def does(count: int) -> dict:
    """A feature's actions: those after it."""
    return {"actions": [{"rid": 1001 + n} for n in range(count)]}


def used(number: int, source: str, changes=(), parent: int = 0, gone=()) -> tuple:
    """A prefab, or a model, in another. changes: [(the number of what's changed, the field, its value, or what it names)]."""
    kinds = []
    for target, path, value in changes:
        names = isinstance(value, str) and value.startswith("{")
        kinds.append({"target": ref(source, target), "propertyPath": path, "value": "" if names else value, "objectReference": value if names else NONE})
    return (1001, number, "PrefabInstance", {"serializedVersion": 2, "m_Modification": {
        "m_TransformParent": here(parent), "m_Modifications": kinds, "m_RemovedComponents": [],
        "m_RemovedGameObjects": [ref(source, n) for n in gone]}, "m_SourcePrefab": ref(source, 100100000)})


def stand_in(number: int, kind: int, name: str, source: str, target: int, instance: int) -> tuple:
    """Something in a prefab this one uses, for what's added to it to name."""
    return (kind, number, name, {"m_CorrespondingSourceObject": ref(source, target), "m_PrefabInstance": here(instance), "m_PrefabAsset": NONE})


KINDS = {"parent": ("PositionAtRest", "RotationAtRest"), "position": ("PositionAtRest",), "rotation": ("RotationAtRest", "RotationOffset"), "scale": ("ScaleAtRest",),
         "aim": ("RotationAtRest", "RotationOffset", "AimAxis", "UseUpTransform"), "look": ("RotationAtRest", "RotationOffset", "Roll", "UseUpTransform")}


def held(number: int, on: int, kind: str, *sources, **more) -> tuple:
    """One of VRChat's constraints. sources: [(the number of a Transform, how much it counts)]."""
    return (114, number, "MonoBehaviour", {"m_GameObject": here(on), "m_Enabled": 1, "m_Script": HELD_BY, "m_Name": "", "IsActive": 1, "GlobalWeight": 1, "TargetTransform": NONE,
        "SolveInLocalSpace": 0, "FreezeToWorld": 0, "Locked": 1, **dict.fromkeys(KINDS[kind], xyz(0, 0, 0)), "Sources": {
            **{f"source{n}": {"SourceTransform": here(source), "Weight": share, "ParentPositionOffset": xyz(0, 0, 0)} for n, (source, share) in enumerate(sources[:16])},
            "totalLength": len(sources), "overflowList": [{"SourceTransform": here(source), "Weight": share} for source, share in sources[16:]]}, **more})


def unitys(number: int, on: int, kind: int, name: str, *sources, **more) -> tuple:
    """One of Unity's own. kind: Unity's number for it."""
    return (kind, number, name, {"m_GameObject": here(on), "m_Enabled": 1, "m_Active": 1, "m_Weight": 1, "m_IsLocked": 1, **more,
                                 "m_Sources": [{"sourceTransform": here(source), "weight": share} for source, share in sources]})


def swings(number: int, on: int, begins: int = 0, *left: int, several: int = 0, past: float = 0, **more) -> tuple:
    """A PhysBone. begins: the number of the Transform it begins with (none: what it's on), left: those it leaves alone, several: what it does with a
    bone that has several in it (0 to 2), past: how far it goes on after its last bone."""
    return (114, number, "MonoBehaviour", {"m_GameObject": here(on), "m_Enabled": 1, "m_Script": SWINGS, "m_Name": "", "version": 1, "rootTransform": here(begins),
        "ignoreTransforms": [here(one) for one in left], "endpointPosition": xyz(0, past, 0), "multiChildType": several, "pull": 0.2, "pullCurve": {"serializedVersion": 2, "m_Curve": []}, **more})


def ways(*value) -> dict:
    """A number that a particle system has: always the same (one is given), anywhere between two, or a curve ([(when, how much)], straight from
    each to the next)."""
    if isinstance(value[0], list):
        keys = value[0]
        slope = lambda a, b: (b[1] - a[1]) / (b[0] - a[0])   # noqa: E731
        return {"serializedVersion": 2, "minMaxState": 1, "scalar": 1, "minScalar": 1, "maxCurve": {"serializedVersion": 2, "m_Curve": [
            {"serializedVersion": 3, "time": t, "value": v, "inSlope": slope(*keys[max(n - 1, 0):][:2]), "outSlope": slope(*keys[min(n, len(keys) - 2):][:2])}
            for n, (t, v) in enumerate(keys)]}}
    return {"serializedVersion": 2, "minMaxState": 3 * (len(value) > 1), "scalar": value[-1], "minScalar": value[0]}


def rgba(*c) -> str:
    """A colour."""
    return "{" + ", ".join(f"{n}: {v}" for n, v in zip("rgba", c)) + "}"


def particles(number: int, on: int, look: str = "Spark.mat", drawn: dict | None = None, first: dict | None = None, rate: float = 0, bursts=(), shape: dict | None = None,
              more: dict | None = None, **system) -> list:
    """A particle system, and what draws it (number + 1): ones that go 2 metres a second for a second along the way their part faces, a tenth of a
    metre across, unless it's said. first: how each begins. bursts: [(when, how many)]. more: its other parts, by Unity's names for them."""
    return [(198, number, "ParticleSystem", {"m_GameObject": here(on), "serializedVersion": 8, "lengthInSec": 2, "simulationSpeed": 1, "looping": 1, "playOnAwake": 1,
        "moveWithTransform": 0, "scalingMode": 1, "startDelay": ways(0), **system,
        "InitialModule": {"serializedVersion": 3, "enabled": 1, "startLifetime": ways(1), "startSpeed": ways(2), "startColor": {"minMaxState": 0, "maxColor": rgba(1, 1, 1, 1)},
                          "startSize": ways(0.1), "maxNumParticles": 1000, **(first or {})},
        "EmissionModule": {"enabled": 1, "serializedVersion": 4, "rateOverTime": ways(rate), "rateOverDistance": ways(0), "m_BurstCount": len(bursts), "m_Bursts": [
            {"serializedVersion": 2, "time": when, "countCurve": ways(many), "cycleCount": 1, "repeatInterval": 0.01, "probability": 1} for when, many in bursts]},
        "ShapeModule": {"serializedVersion": 6, "enabled": 1, "type": 4, "angle": 0, "radius": {"value": 0.0001}, "m_Scale": xyz(1, 1, 1), **(shape or {})}, **(more or {})}),
        (199, number + 1, "ParticleSystemRenderer", {"m_GameObject": here(on), "m_Enabled": 1, "m_Materials": [ref(look, 2100000, 2)] if look else [NONE], "m_RenderMode": 0,
                                                     "m_Mesh": NONE, **(drawn or {})})]


# ----------------------------------------------------------------------------- the package

def material(name: str, picture: str | None, floats: dict | None = None, tags: dict | None = None, shader: str = "0000000000000000f000000000000000",
             more: dict | None = None, colours: dict | None = None, number: int = 46) -> bytes:
    """A material. more: its other pictures, and colours: its other colours, by what the shader calls them. number: which of Unity's own it is."""
    return text((21, 2100000, "Material", {"serializedVersion": 8, "m_Name": name, "m_Shader": f"{{fileID: {number}, guid: {shader}, type: 0}}",
        "m_CustomRenderQueue": -1, "stringTagMap": tags or "{}", "m_SavedProperties": {"serializedVersion": 3, "m_TexEnvs": [
            {"_MainTex": {"m_Texture": ref(picture, 2800000) if picture else NONE, "m_Scale": "{x: 1, y: 1}", "m_Offset": "{x: 0, y: 0}"}},
            *({k: {"m_Texture": ref(v, 2800000), "m_Scale": "{x: 1, y: 1}", "m_Offset": "{x: 0, y: 0}"}} for k, v in (more or {}).items())],
            "m_Floats": [{k: v} for k, v in (floats or {}).items()], "m_Colors": [{"_Color": "{r: 1, g: 0.5, b: 0.25, a: 1}"}, *(
                {k: "{" + ", ".join(f"{c}: {n}" for c, n in zip("rgba", v)) + "}"} for k, v in (colours or {}).items())]}}))


def clip(name: str, *curves, moves=(), wears=()) -> bytes:
    """An animation that sets [(a path, what kind of thing, its field, a value)], moves [(a path, "Position", "Euler" (its angles) or "Scale", to
    what)], and puts materials on: [(a path, what kind of thing, which of its materials, one of these)]."""
    ways = {f"m_{kind}Curves": [{"curve": {"serializedVersion": 2, "m_Curve": [{"serializedVersion": 3, "time": 0, "value": xyz(*to)}]}, "path": path} for path, k, to in moves if k == kind]
            for kind in dict.fromkeys(kind for _, kind, _ in moves)}
    return text((74, 7400000, "AnimationClip", {"m_Name": name, "m_FloatCurves": [
        {"curve": {"serializedVersion": 2, "m_Curve": [{"serializedVersion": 3, "time": 0, "value": value}]}, "attribute": field, "path": path, "classID": kind,
         "script": NONE} for path, kind, field, value in curves], "m_PPtrCurves": [
            {"curve": [{"time": 0, "value": ref(it, 2100000, 2)}], "attribute": f"m_Materials.Array.data[{slot}]", "path": path, "classID": kind, "script": NONE} for path, kind, slot, it in wears], **ways, "m_AnimationClipSettings": {"m_LoopTime": 0}}))


def layered(*layers, params=("A", "B")) -> bytes:
    """An animator with a layer for each of layers: [([(a Bool setting that has to be on)], an animation's GUID)], tried in order, from
    nothing, or (a Float setting, [(where, an animation's GUID)]) for a blend tree. params: the Bool ones."""
    things = [(91, 1, "AnimatorController", {"m_AnimatorParameters": [{"m_Name": p, "m_Type": 4} for p in params] + [{"m_Name": s, "m_Type": 1} for s in dict.fromkeys(["Size", *(steps[0] for steps in layers if isinstance(steps[0], str))])],
                                             "m_AnimatorLayers": [{"m_StateMachine": here(1000 * n + 2), "m_DefaultWeight": 1, "m_SyncedLayerIndex": -1}
                                                                  for n in range(1, len(layers) + 1)]})]
    for n, steps in enumerate(layers, 1):
        at = 1000 * n
        if isinstance(steps[0], str):
            things += [(1107, at + 2, "AnimatorStateMachine", {"m_DefaultState": here(at + 3), "m_AnyStateTransitions": []}),
                       (1102, at + 3, "AnimatorState", {"m_Motion": here(at + 4), "m_WriteDefaultValues": 1}),
                       (206, at + 4, "BlendTree", {"m_BlendType": 0, "m_BlendParameter": steps[0], "m_Childs": [
                           {"m_Motion": "{fileID: 7400000, guid: " + g + ", type: 2}", "m_Threshold": t} for t, g in steps[1]]})]
            continue
        things += [(1107, at + 2, "AnimatorStateMachine", {"m_DefaultState": here(at + 3), "m_AnyStateTransitions": [here(at + 100 + k) for k in range(len(steps))]}),
                   (1102, at + 3, "AnimatorState", {"m_Motion": "{fileID: 0}", "m_WriteDefaultValues": 1})]
        for k, (needs, clip_guid) in enumerate(steps):
            things += [(1102, at + 10 + k, "AnimatorState", {"m_Motion": "{fileID: 7400000, guid: " + clip_guid + ", type: 2}", "m_WriteDefaultValues": 1}),
                       (1101, at + 100 + k, "AnimatorStateTransition", {"m_Conditions": [{"m_ConditionMode": 1, "m_ConditionEvent": p, "m_EventTreshold": 0}
                                                                                        for p in needs], "m_DstState": here(at + 10 + k), "m_HasExitTime": 0})]
    return text(*things)


def values(**given) -> bytes:
    """The avatar's settings, and what each is to begin with (VRChat's Expression Parameters)."""
    return text((114, 11400000, "MonoBehaviour", {"m_Script": "{fileID: -1506855854, guid: 67cc4cb7839cd3741b63733d5adf0442, type: 3}", "m_Name": "Values",
                                                  "parameters": [{"name": k.replace("_", "/"), "valueType": 2, "defaultValue": v} for k, v in given.items()]}))


def menu(name: str, *controls: dict) -> bytes:
    """One of VRChat's Expressions Menus: controls [{"name", "type" (101 a button, 102 a toggle, 103 a menu in it, 203 a radial puppet),
    "parameter", "value", "subMenu", "subParameters": a radial puppet's setting}]."""
    return text((114, 11400000, "MonoBehaviour", {"m_Script": "{fileID: -340790334, guid: 67cc4cb7839cd3741b63733d5adf0442, type: 3}", "m_Name": name, "controls": [
        {"name": c["name"], "icon": NONE, "type": c["type"], "parameter": {"name": c.get("parameter", "")}, "value": c.get("value", 1), "style": 0,
         "subMenu": c.get("subMenu", NONE), "subParameters": [{"name": n} for n in c.get("subParameters", ())], "labels": []} for c in controls]}))


def controller() -> bytes:
    """An animator with two layers. Scarf: off, until its setting is on. Badge: a blend tree with its animation all the way on, that
    tells the jacket's shader to leave out the tile the badge is in."""
    state = lambda name, motion, steps=(): {"m_Name": name, "m_Transitions": [here(n) for n in steps], "m_StateMachineBehaviours": [],   # noqa: E731
                                            "m_WriteDefaultValues": 1, "m_TimeParameterActive": 0, "m_Motion": motion}
    machine = lambda name, first, states: {"m_Name": name, "m_ChildStates": [{"m_State": here(n)} for n in states], "m_AnyStateTransitions": [],   # noqa: E731
                                           "m_EntryTransitions": [], "m_DefaultState": here(first)}
    step = lambda to, mode: {"m_Conditions": [{"m_ConditionMode": mode, "m_ConditionEvent": "Clothes/Scarf", "m_EventTreshold": 0}],   # noqa: E731
                             "m_DstStateMachine": NONE, "m_DstState": here(to), "m_IsExit": 0, "m_Mute": 0, "m_HasExitTime": 0}
    layer = lambda name, machine: {"serializedVersion": 5, "m_Name": name, "m_StateMachine": here(machine), "m_SyncedLayerIndex": -1, "m_DefaultWeight": 1}   # noqa: E731
    value = lambda name, kind, on=0: {"m_Name": name, "m_Type": kind, "m_DefaultFloat": on, "m_DefaultInt": 0, "m_DefaultBool": 0}   # noqa: E731
    return text(
        (91, 9100000, "AnimatorController", {"m_Name": "FX", "m_AnimatorParameters": [value("Clothes/Scarf", 4), value("Always", 1, 1)],
                                             "m_AnimatorLayers": [layer("Scarf", 10), layer("Badge", 20)]}),
        (1107, 10, "AnimatorStateMachine", machine("Scarf", 11, (11, 12))),
        (1102, 11, "AnimatorState", state("On", ref("Scarf on.anim", 7400000, 2), (13,))), (1102, 12, "AnimatorState", state("Off", ref("Scarf off.anim", 7400000, 2), (14,))),
        (1101, 13, "AnimatorStateTransition", step(12, 2)), (1101, 14, "AnimatorStateTransition", step(11, 1)),
        (1107, 20, "AnimatorStateMachine", machine("Badge", 21, (21,))), (1102, 21, "AnimatorState", state("Badge", here(22))),
        (206, 22, "BlendTree", {"m_Name": "Badge", "m_Childs": [{"m_Motion": ref("Badge off.anim", 7400000, 2), "m_Threshold": 0, "m_Position": "{x: 0, y: 0}",
                                                                 "m_DirectBlendParameter": "Always"}],
                                "m_BlendParameter": "Always", "m_BlendParameterY": "Always", "m_NormalizedBlendValues": 0, "m_BlendType": 4}))


def meta(name: str, materials: dict) -> bytes:
    """A model's settings: which Unity material each of its own is."""
    return ("fileFormatVersion: 2\nguid: " + GUID[name] + "\nModelImporter:\n  serializedVersion: 22200\n  externalObjects:\n" + "".join(
        f"  - first:\n      type: UnityEngine:Material\n      assembly: UnityEngine.CoreModule\n      name: {own}\n"
        f"    second: {{fileID: 2100000, guid: {GUID[theirs]}, type: 2}}\n" for own, theirs in materials.items())
        + "  meshes:\n    globalScale: 1\n    useFileScale: 1\n").encode()


def placed(number: int, name: str, parent: int, place, more=(), on: int = 1):
    """A GameObject with its Transform where a model has it: (position, rotation, scale)."""
    at, turn, size = place
    return [(1, number, "GameObject", {"m_Name": name, "m_TagString": "Untagged", "m_IsActive": on}),
            (4, number + 1, "Transform", {"m_GameObject": here(number), "m_LocalRotation": xyz(*turn), "m_LocalPosition": xyz(*at), "m_LocalScale": xyz(*size),
                                          "m_Father": here(parent)}), *more]


def unpacked(data: bytes, source: str, name: str = "Unpacked", first: int = 1000, within: int = 0, at=(2, 0, 0), materials=("Skin.mat",)) -> list:
    """A model as Unity leaves it once it's unpacked: each of its nodes an object of the prefab's own. The top one is numbered first, its
    Transform one more, and the model's nodes 10 more each, in their order."""
    model = fbxparts.read(data)
    metres, axes, numbers = fbxparts.metres(model), fbxparts.axes(model), {n: first + 10 + k * 10 for k, n in enumerate(model.nodes)}
    of = {held: n for n, held in fbxparts.numbers(model).items()}
    stands = lambda n: fbxparts.turned(fbxparts.place(n, metres), axes) if axes and n.parent is None else fbxparts.place(n, metres)   # noqa: E731
    out = thing(first, name, within, at)
    for n in model.nodes:
        more = []
        if n.mesh is not None:
            bones = [b for b in model.nodes if b.mesh is None and b.parent is not None]
            more = [(137, numbers[n] + 2, "SkinnedMeshRenderer", {"m_GameObject": here(numbers[n]), "m_Enabled": 1, "m_Materials": [ref(m, 2100000, 2) for m in materials],
                "m_Mesh": ref(source, of[("Mesh", n.name)]), "m_Bones": [here(numbers[b] + 1) for b in bones], "m_BlendShapeWeights": [0, 0],
                "m_RootBone": here(numbers[bones[0]] + 1)})]
        out += placed(numbers[n], n.name, numbers[n.parent] + 1 if n.parent else first + 1, stands(n), more)
    return out


def numbered(data: bytes, name: str, first: int) -> int:
    """The number unpacked() gives a node's object."""
    return first + 10 + 10 * [n.name for n in fbxparts.read(data).nodes].index(name)


def sparks() -> bytes:
    """Sparks.prefab: a metre up, and turned so that what faces forwards in it faces up. What's in it:

    - Jet: ten a second, always. Rain: five a second, that fall. Slow: ten a second, that air holds back.
    - Pop: eight at once, half a second after it begins, that play once and are gone in half a second; each gives off Given off's.
    - Cubes: four of Unity's cubes a second, that go sideways, and grow. Big, in something twice the size, is as big as that is; Small, in the same, isn't.
    - Streaks: stretched the way they go. Ribbons: what's behind each is all that's seen. Pages: a picture that's four in one.
    - Off: switched off. Later: only begins when something tells it to. Nothing: gives off nothing.
    """
    up = (0.7071068, 0, 0, -0.7071068)   # (a quarter of a turn, that takes Unity's forwards to up)
    one = lambda number, name, on=1, within=11, **how: thing(number, name, within, (0, 0, 0), particles(number + 2, number, **how), on)   # noqa: E731
    slow = {"ClampVelocityModule": {"enabled": 1, "dampen": 0, "magnitude": ways(1), "drag": ways(2)}}
    page = {"UVModule": {"enabled": 1, "mode": 0, "timeMode": 0, "tilesX": 2, "tilesY": 2, "animationType": 0, "cycles": 1, "frameOverTime": ways([(0, 0), (1, 1)]), "startFrame": ways(0)}}
    behind = {"TrailModule": {"enabled": 1, "mode": 0, "ratio": 1, "lifetime": ways(0.5), "widthOverTrail": ways(1), "colorOverTrail": {"minMaxState": 0, "maxColor": rgba(1, 1, 1, 1)},
                              "colorOverLifetime": {"minMaxState": 0, "maxColor": rgba(1, 1, 1, 1)}}}
    return text(
        *placed(10, "Sparks", 0, ((0, 1, 0), up, (1, 1, 1))), *one(20, "Jet", rate=10), *one(30, "Rain", rate=5, first={"startSpeed": ways(0), "gravityModifier": ways(1)}),
        *one(40, "Slow", rate=10, more=slow),
        *one(50, "Pop", bursts=[(0.5, 8)], looping=0, lengthInSec=1, first={"startLifetime": ways(0.5)}, more={
            "SubModule": {"enabled": 1, "subEmitters": [{"serializedVersion": 3, "emitter": here(62), "type": 2, "properties": 0, "emitProbability": 1}]}}),
        *one(60, "Given off", bursts=[(0, 5)], looping=0),
        *one(70, "Cubes", look="Red.mat", rate=4, drawn={"m_RenderMode": 4, "m_Mesh": CUBE}, first={"startSpeed": ways(0)}, more={
            "VelocityModule": {"enabled": 1, "x": ways(1), "y": ways(0), "z": ways(0), "inWorldSpace": 0, "speedModifier": ways(1)},
            "SizeModule": {"enabled": 1, "curve": ways([(0, 1), (1, 3)])}}),
        *placed(80, "Twice", 11, ((0, 0, 0), (0, 0, 0, 1), (2, 2, 2))), *one(90, "Big", within=81, rate=10, scalingMode=0), *one(100, "Small", within=81, rate=10),
        *one(110, "Streaks", rate=10, drawn={"m_RenderMode": 1, "m_LengthScale": 2, "m_VelocityScale": 0.1}), *one(120, "Ribbons", rate=2, drawn={"m_RenderMode": 5}, more=behind),
        *one(130, "Pages", rate=10, more=page), *one(140, "Off", on=0, rate=10), *one(150, "Later", rate=10, playOnAwake=0), *one(160, "Nothing"))


def item(number: int, on: int, kind: int, more: dict | None = None, **control) -> tuple:
    """One of Modular Avatar's menu items: kind as menu() has it; more: its own fields; control: the control's."""
    return (114, number, "MonoBehaviour", {"m_GameObject": here(on), "m_Enabled": 1, "m_Script": SCRIPT, "m_Name": "", "Control": {
        "name": "", "icon": NONE, "type": kind, "parameter": {"name": ""}, "value": 1, "style": 0, "subMenu": NONE, "subParameters": [], "labels": [], **control},
        "MenuSource": 1, "menuSource_otherObjectChildren": NONE, "isSynced": 1, "isSaved": 1, "isDefault": 0, "automaticValue": 1, "label": "", **(more or {})})


def reacts(number: int, on: int, **fields) -> tuple:
    """One of Modular Avatar's components that do something while their object is on."""
    return (114, number, "MonoBehaviour", {"m_GameObject": here(on), "m_Enabled": 1, "m_Script": SCRIPT, "m_Name": "", "m_inverted": 0, **fields})


def busy() -> list:
    """What Busy.prefab puts on its avatar (300: its Transform; 301 and 302: the meshes of its body and its jacket; 303 and 304: their objects):

    - Eight of VRCFury's toggles on one object: a slider for the smile, that begins a quarter of the way; a slider for the jacket's glow; one that
      puts the body in red; one that plays an animation; one that goes with the menu's own Scarf; two hats and none, of which only one is on (the
      tall one, to begin with); and a slider with three pages, each showing a sign.
    - A menu of Modular Avatar's, Wardrobe: Cap (on to begin with) shows a cap, Cheeks sets a shape key while an object it shows is on, Paint puts
      the body in red, and More is a menu in it, with a radial puppet of the avatar's own.
    """
    toggle = lambda name, count=1, **more: ("Toggle", {"name": name, "state": does(count), "defaultOn": 0, "slider": 0, **more})   # noqa: E731
    shows = lambda number, mode=0: ("ObjectToggleAction", {"obj": here(number), "mode": mode})   # noqa: E731
    at = lambda path, number: {"referencePath": path, "targetObject": here(number)}   # noqa: E731
    hats = {"enableExclusiveTag": 1}
    pages = [{"state": {"actions": [{"rid": 1002 + n}]}} for n in range(3)]
    return [
        *thing(1000, "Extras", 300, more=[
            fury(1010, 1000, toggle("Face/Smile", slider=1, defaultSliderValue=0.25), ("BlendShapeAction", {"blendShape": "Smile", "blendShapeValue": 80, "allRenderers": 0, "renderer": here(301)})),
            fury(1011, 1000, toggle("Looks/Glow", slider=1), ("MaterialPropertyAction", {"renderer2": here(303), "affectAllMeshes": 0, "propertyName": "_EmissionStrength", "propertyType": 0, "value": 3})),
            fury(1012, 1000, toggle("Looks/Red skin"), ("MaterialAction", {"renderer": here(301), "materialIndex": 0, "mat": {"objRef": ref("Red.mat", 2100000, 2), "id": ""}})),
            fury(1013, 1000, toggle("Looks/Hat off"), ("AnimationClipAction", {"clip": {"objRef": ref("Hat off.anim", 7400000, 2), "id": ""}})),
            fury(1014, 1000, toggle("Looks/Scarf and sign", useGlobalParam=1, globalParam="Clothes/Scarf"), shows(1200)),
            fury(1015, 1000, toggle("Hats/Tall", defaultOn=1, exclusiveTag="hat", **hats), shows(1210)),
            fury(1016, 1000, toggle("Hats/Flat", 2, exclusiveTag="hat, head", **hats), shows(1220), ("ScaleAction", {"obj": here(1220), "scale": 2})),
            fury(1017, 1000, toggle("Hats/None", 1, exclusiveTag="hat", exclusiveOffState=1, **hats), ("BlendShapeAction", {"blendShape": "Smile", "blendShapeValue": 100, "allRenderers": 1})),
            fury(1018, 1000, toggle("Looks/Pages"), ("FlipBookBuilderAction", {"pages": pages}), shows(1230), shows(1240), shows(1250))]),
        *(o for n, (name, number, on) in enumerate((("Sign", 1200, 0), ("Tall hat", 1210, 0), ("Flat hat", 1220, 0), ("Page 1", 1230, 0), ("Page 2", 1240, 0), ("Page 3", 1250, 0),
                                                    ("Cap thing", 1260, 0), ("Helper", 1270, 0))) for o in thing(number, name, 300, (2 + n, 1, 0), cube(number, "Red.mat"), on=on)),
        *thing(1300, "Wardrobe", 300, more=[item(1302, 1300, 103), (114, 1303, "MonoBehaviour", {"m_GameObject": here(1300), "m_Enabled": 1, "m_Script": SCRIPT, "m_Name": "",
                                                                                              "menuToAppend": NONE, "installTargetMenu": NONE})]),
        *thing(1310, "Cap", 1301, more=[item(1312, 1310, 102, {"isDefault": 1}), reacts(1313, 1310, m_objects=[{"Object": at("Cap thing", 1260), "Active": 1}])]),
        *thing(1320, "Cheeks", 1301, more=[item(1322, 1320, 102, {"label": "<b>Cheeks</b>"}), reacts(1323, 1320, m_objects=[{"Object": at("Helper", 1270), "Active": 1}])]),
        reacts(1273, 1270, m_shapes=[{"Object": at("Body", 304), "ShapeName": "Hide chest", "ChangeType": 1, "Value": 60}]),
        *thing(1330, "Paint", 1301, more=[item(1332, 1330, 102), reacts(1333, 1330, m_objects=[{"Object": at("Body", 304), "Material": ref("Red.mat", 2100000, 2), "MaterialIndex": 0}])]),
        *thing(1340, "More", 1301, more=[item(1342, 1340, 103)]), *thing(1350, "Scarf again", 1341, more=[item(1352, 1350, 102, {"automaticValue": 0}, parameter={"name": "Clothes/Scarf"})])]


def package(kitsu: bytes, jacket: bytes, single: bytes, cape: bytes, odd: bytes) -> tuple[dict, dict]:
    """({a GUID: (its path, its bytes)}, {a GUID: its .meta}) for sample_library.package(). What's in it:

    - Kitsu.prefab: the avatar. Its model with VRChat's descriptor on it; the jacket, a hat and a fish, each a prefab of its own;
      and a scarf that only its animator turns off.
    - Jacket.prefab: its model, that VRCFury joins to the avatar's hips, with a ribbon the avatar hasn't got bones for, turned a
      little. Its toggle begins on, and hides the avatar's chest.
    - Hat.prefab: one of Unity's cubes, for the avatar's head. Fish.prefab: another, that's turned off as the avatar is built.
    - Mine.prefab: Kitsu.prefab without the fish, in red. Mine again.prefab: Mine.prefab, higher up.
    - Unpacked.prefab: the avatar with its model unpacked, two metres to the side, and the jacket on it.
    - All unpacked.prefab: the avatar with its model unpacked, and a cape with its own unpacked too, that VRCFury joins to its hips.
      The cape's model faces the other way (it was saved so); a bone of its sleeve rests turned, at a hundredth of the size it was put on the
      mesh at; and its faces use its materials in another order than its slots', one of which none uses. Its toggle begins off, and hides the
      avatar's chest when it's on; another, that begins on, is a smile. Cape alone.prefab: that cape by itself.
    - Twins.prefab: the jacket's model twice. The first is red, with its smile on and an arm turned; the second is as the model has it.
    - Brooch.prefab: the jacket's model, with one of Unity's cubes on its chest bone.
    - Single.prefab: a model with one top node, that Unity takes for the model itself, half a metre up.
    - Old jacket.prefab: a model whose settings give it none of Unity's materials, though one has its material's name.
    - Plain.prefab: Kitsu.prefab without the jacket.
    - Bare.prefab: nothing to see. Broken.prefab: a model that isn't in the package.
    - Odd.prefab: a model with the shape keys Blender's own never has (make_models.py), its "Tenfold" set to 100.
    - Held.prefab: Kitsu.prefab with its smile set to 400, and constraints: a ball that goes with a hand, an eye that looks at it, a pin that
      goes sideways with both, a dial on a stand that turns with it by two of its ways, an arm that turns half as much as the other, a head that
      faces a hand; and five that do nothing, or that Blender hasn't got.
    - Held jacket.prefab: Jacket.prefab, whose ribbon turns half as much as its sleeve, with a cube on it that stays by the sleeve.
    - Swinging jacket.prefab: Jacket.prefab, whose ribbon has a PhysBone.
    - Moved.prefab: the cape, whose sleeve's part of the mesh this prefab puts on the spine instead.
    - Fitted.prefab: Kitsu.prefab with its smile at 40, and the jacket's own at 70: VRCFury links the jacket's to the body's.
    - Sparks.prefab: particle systems and nothing else (sparks()).
    - Breath.prefab: the avatar with its model unpacked, and beside its skeleton something else called Head. In that is a particle system that
      begins switched off: its toggle switches it on, and VRCFury puts it in the avatar's head.
    - Lively.prefab: Kitsu.prefab, whose jacket is of silk, with a menu that resizes and turns an arm, turns the jacket's ribbon, lifts the hat, and
      changes its materials (LIVELY), a patch whose shader leaves all of it out until its toggle's on, and a balloon that's nothing until its is. Wand.prefab: a handle and a star, and a
      VRCFury menu of its own that lifts the star. Posed.prefab: Kitsu.prefab with those things where that menu puts them, all the way.
    - Busy.prefab: Kitsu.prefab, whose menu is made by VRCFury's toggles and Modular Avatar's items, of every kind (busy()).
    The last twelve are in a folder of their own. Shiny.mat has a matcap, half added to its colour where its mask is dark.
    """
    of = {}
    for name, data in (("Kitsu.fbx", kitsu), ("Jacket.fbx", jacket), ("Single.fbx", single), ("Cape.fbx", cape), ("Odd.fbx", odd)):
        found = fbxparts.numbers(fbxparts.read(data), "")
        of[name] = lambda kind, place, found=found: next(n for n, (k, p) in found.items() if k == kind and p.rsplit("/", 1)[-1] == place)
    body, coat = of["Kitsu.fbx"], of["Jacket.fbx"]
    inside = lambda instance, number: (instance ^ number) & BIG   # noqa: E731
    jacket_top, ribbon = coat("GameObject", ""), coat("Transform", "Ribbon")
    files = {
        "Kitsu.fbx": kitsu, "Jacket.fbx": jacket, "Single.fbx": single, "Cape.fbx": cape, "Odd.fbx": odd, "Old jacket.fbx": jacket, "FX.controller": controller(), "Values.asset": values(Clothes_Scarf=0),
        "Menu.asset": menu("Menu", {"name": "<b>Clothes</b>", "type": 103, "subMenu": ref("Clothes menu.asset", 11400000, 2)}),
        "Clothes menu.asset": menu("Clothes", {"name": "Scarf", "type": 102, "parameter": "Clothes/Scarf"}, {"name": "Wave", "type": 101, "parameter": "Wave"}),
        "Sparks.prefab": sparks(), "Spark.mat": material("Spark", "skin.png", number=200, colours={"_TintColor": (0.5, 0.25, 0.125, 0.5)}),
        "Skin.mat": material("Skin", "skin.png"), "Red.mat": material("Red", None),
        "Cloth.mat": material("Cloth", "cloth.png", {"_ShaderOptimizerEnabled": 0, "_EnableUDIMDiscardOptions": 1, "_UDIMDiscardUV": 0, "_UDIMDiscardRow0_1": 0}),
        "Shiny.mat": material("Shiny", None, {"_ShaderOptimizerEnabled": 0, "_MatcapEnable": 1, "_MatcapReplace": 0, "_MatcapAdd": 0.5, "_MatcapMaskChannel": 1,
                                              "_MatcapMaskInvert": 1}, more={"_Matcap": "matcap.png", "_MatcapMask": "mask.png"}),
        "Scarf on.anim": clip("Scarf on", ("Scarf", 1, "m_IsActive", 1)), "Scarf off.anim": clip("Scarf off", ("Scarf", 1, "m_IsActive", 0)),
        "Badge off.anim": clip("Badge off", ("Jacket/Jacket", 137, "material._UDIMDiscardRow0_1", 1)),
        "Hat.prefab": text(*thing(10, "Hat", 0, (0, 1.75, 0), [*cube(10, "Red.mat"), fury(19, 10, ("ArmatureLink", {
            "propBone": here(10), "linkTo": [{"useBone": 1, "bone": 10, "useObj": 0, "obj": NONE, "offset": ""}], "recursive": 0, "alignPosition": 0, "alignRotation": 0}))])),
        "Fish.prefab": text(*thing(10, "Fish", 0, (1, 1, 0), [*cube(10, "Red.mat"), fury(19, 10, ("ApplyDuringUpload", {"action": does(1)}), (
            "ObjectToggleAction", {"obj": here(10), "mode": 1}))])),
        "Jacket.prefab": text(
            used(COAT, "Jacket.fbx", [(jacket_top, "m_Name", "Jacket"), (ribbon, "m_LocalRotation.x", 0.2588), (ribbon, "m_LocalRotation.w", 0.9659)]),
            stand_in(201, 1, "GameObject", "Jacket.fbx", jacket_top, COAT), stand_in(202, 1, "GameObject", "Jacket.fbx", coat("GameObject", "Hips"), COAT),
            stand_in(203, 1, "GameObject", "Jacket.fbx", coat("GameObject", "Jacket"), COAT), stand_in(204, 137, "SkinnedMeshRenderer", "Jacket.fbx", coat("SkinnedMeshRenderer", "Jacket"), COAT),
            fury(210, 201, ("ArmatureLink", {"propBone": here(202), "linkTo": [{"useBone": 1, "bone": 0, "useObj": 0, "obj": NONE, "offset": ""}], "recursive": 1})),
            fury(211, 201, ("BlendShapeLink", {"linkSkins": [{"renderer": here(204)}], "baseObj": "Body", "includeAll": 1})),
            fury(212, 201, ("Toggle", {"name": "Clothes/Jacket", "state": does(2), "defaultOn": 1, "slider": 0}), ("ObjectToggleAction", {"obj": here(203), "mode": 0}),
                 ("BlendShapeAction", {"blendShape": "Hide chest", "blendShapeValue": 100, "allRenderers": 1}))),
        "Kitsu.prefab": text(
            used(KITSU, "Kitsu.fbx", [(body("GameObject", ""), "m_Name", "Kitsu")]), stand_in(101, 1, "GameObject", "Kitsu.fbx", body("GameObject", ""), KITSU),
            stand_in(102, 4, "Transform", "Kitsu.fbx", body("Transform", ""), KITSU),
            (114, 110, "MonoBehaviour", {"m_GameObject": here(101), "m_Enabled": 1, "m_Script": DESCRIPTOR, "m_Name": "", "customizeAnimationLayers": 1,
                                         "expressionParameters": ref("Values.asset", 11400000, 2), "expressionsMenu": ref("Menu.asset", 11400000, 2), "baseAnimationLayers": [
                                             {"isEnabled": 0, "type": 0, "animatorController": NONE, "isDefault": 1},
                                             {"isEnabled": 0, "type": 5, "animatorController": ref("FX.controller", 9100000, 2), "isDefault": 0}]}),
            used(WORN_ONE, "Jacket.prefab", parent=102), used(HAT, "Hat.prefab", parent=102), used(FISH, "Fish.prefab", parent=102),
            *thing(600, "Scarf", 102, (0, 1.4, 0), cube(600, "Red.mat"))),
    }
    skin = body("SkinnedMeshRenderer", "Body")
    files["Mine.prefab"] = text(used(MINE, "Kitsu.prefab", [(inside(KITSU, skin), "m_Materials.Array.data[0]", ref("Red.mat", 2100000, 2)), (inside(KITSU, skin), "m_BlendShapeWeights.Array.data[1]", 40)],
                                     gone=[inside(FISH, 10)]))
    files["Mine again.prefab"] = text(used(AGAIN, "Mine.prefab", [(inside(MINE, 102), "m_LocalPosition.y", 0.5)]))
    arm, coated = coat("Transform", "Upper Arm_L"), coat("SkinnedMeshRenderer", "Jacket")
    files["Unpacked.prefab"] = text(*unpacked(kitsu, "Kitsu.fbx"), (114, 5, "MonoBehaviour", {"m_GameObject": here(1000), "m_Enabled": 1, "m_Script": DESCRIPTOR, "m_Name": ""}),
                                    used(WORN_ONE, "Jacket.prefab", parent=1001))
    caped = lambda within: [*unpacked(cape, "Cape.fbx", "Cape set", 5000, within, (0, 0, 0), ("Red.mat", "Skin.mat", "Cloth.mat")),   # noqa: E731
        fury(5001 + 5, 5000, ("ArmatureLink", {"propBone": here(numbered(cape, "Hips", 5000)), "linkTo": [{"useBone": 1, "bone": 0, "useObj": 0, "obj": NONE, "offset": ""}],
            "recursive": 1, "alignPosition": 1, "alignRotation": 1, "alignScale": 1, "autoScaleFactor": 1, "scalingFactorPowersOf10Only": 1, "skinRewriteScalingFactor": 1})),
        fury(5001 + 6, 5000, ("Toggle", {"name": "Clothes/Cape", "state": does(2), "defaultOn": 0, "slider": 0}), ("ObjectToggleAction", {
            "obj": here(numbered(cape, "Cape", 5000)), "mode": 0}), ("BlendShapeAction", {"blendShape": "Hide chest", "blendShapeValue": 100, "allRenderers": 1})),
        fury(5001 + 7, 5000, ("Toggle", {"name": "Face/Smile", "state": does(1), "defaultOn": 1, "slider": 0}), ("BlendShapeAction", {
            "blendShape": "Smile", "blendShapeValue": 40, "allRenderers": 1}))]
    files["All unpacked.prefab"] = text(*unpacked(kitsu, "Kitsu.fbx"), (114, 5, "MonoBehaviour", {"m_GameObject": here(1000), "m_Enabled": 1, "m_Script": DESCRIPTOR, "m_Name": ""}),
                                        *caped(1001))
    files["Cape alone.prefab"] = text(*caped(0))
    files["Twins.prefab"] = text(*thing(10, "Twins"),
        used(COAT, "Jacket.fbx", [(jacket_top, "m_Name", "First"), (coated, "m_Materials.Array.data[0]", ref("Red.mat", 2100000, 2)),
                                  (coated, "m_BlendShapeWeights.Array.data[0]", 100), (arm, "m_LocalRotation.x", 0.5), (arm, "m_LocalRotation.w", 0.866)], parent=11),
        used(HAT, "Jacket.fbx", [(jacket_top, "m_Name", "Second"), (coat("Transform", ""), "m_LocalPosition.x", 1)], parent=11))
    files["Brooch.prefab"] = text(used(COAT, "Jacket.fbx", [(jacket_top, "m_Name", "Brooch")]), stand_in(205, 4, "Transform", "Jacket.fbx", coat("Transform", "Chest"), COAT),
                                  *thing(10, "Pin", 205, (0, 0, 0), cube(10, "Red.mat")))
    files["Single.prefab"] = text(*thing(10, "Holder", 0, (0, 0.5, 0)), used(COAT, "Single.fbx", parent=11))
    files["Old jacket.prefab"] = text(used(COAT, "Old jacket.fbx"))
    files["Plain.prefab"] = text(used(MINE, "Kitsu.prefab", gone=[inside(WORN_ONE, 201)]))
    files["Bare.prefab"] = text(*thing(10, "Bare"))
    files["Broken.prefab"] = text(*thing(10, "Broken", 0, (0, 0, 0), cube(10, "Red.mat")), (1001, 20, "PrefabInstance", {
        "m_Modification": {"m_TransformParent": here(11), "m_Modifications": []}, "m_SourcePrefab": "{fileID: 100100000, guid: " + "ab" * 16 + ", type: 3}"}))
    files["Odd.prefab"] = text(used(COAT, "Odd.fbx", [(of["Odd.fbx"]("SkinnedMeshRenderer", ""), "m_BlendShapeWeights.Array.data[2]", 100)]))
    theirs = lambda number, kind, name: stand_in(number, 1 if kind == "GameObject" else 4, kind, "Kitsu.prefab", inside(KITSU, body(kind, name)), HELD)   # noqa: E731
    left, right, arm_l = 301, 302, 303
    files["Held.prefab"] = text(
        used(HELD, "Kitsu.prefab", [(inside(KITSU, skin), "m_BlendShapeWeights.Array.data[1]", 400)]), stand_in(300, 4, "Transform", "Kitsu.prefab", 102, HELD),
        theirs(left, "Transform", "Hand_L"), theirs(right, "Transform", "Hand_R"), theirs(arm_l, "Transform", "Upper Arm_L"),
        *(theirs(310 + n, "GameObject", name) for n, name in enumerate(("Upper Arm_R", "Head", "Lower Arm_R", "Foot_L", "Foot_R"))),
        *thing(700, "Ball", 300, (1, 1.4, 0.2), [*cube(700, "Red.mat"), held(709, 700, "parent", (left, 1))]),
        *thing(720, "Eye", 300, (0, 2.2, 0.1), [*cube(720, "Red.mat"), unitys(729, 720, 1183024399, "LookAtConstraint", (left, 1))]),
        *thing(740, "Pin", 300, (0.1, 1, 0.3), [*cube(740, "Red.mat"), unitys(749, 740, 1818360608, "PositionConstraint", (left, 1), (right, 1), m_AffectTranslationY=0, m_AffectTranslationZ=0)]),
        *placed(760, "Stand", 300, ((-1, 1, 0.5), (0.2, 0.3, 0.1, 0.9274), (1, 1, 1)), cube(760, "Red.mat")),
        *placed(780, "Dial", 761, ((0, 1, 0), (0.1, 0, 0.2, 0.9747), (1, 1, 1)), [*cube(780, "Red.mat"), held(789, 780, "rotation", (left, 1), AffectsRotationY=0)]),
        held(326, 312, "rotation", (left, 1), SolveInLocalSpace=1), held(320, 310, "rotation", (arm_l, 1), GlobalWeight=0.5), held(321, 311, "aim", (right, 0.4), AimAxis=xyz(1, 0, 0)),
        held(322, 312, "rotation", (arm_l, 1), IsActive=0), held(323, 313, "position", (left, 1), FreezeToWorld=1), held(324, 314, "scale"), held(325, 314, "parent", (left, 0)))
    coats = lambda number, kind, name: stand_in(number, 1 if kind == "GameObject" else 4, kind, "Jacket.prefab", inside(COAT, coat(kind, name)), HELD)   # noqa: E731
    files["Held jacket.prefab"] = text(
        used(HELD, "Jacket.prefab"), coats(340, "GameObject", "Ribbon"), coats(341, "Transform", "Ribbon"), coats(342, "Transform", "Upper Arm_L"),
        held(343, 340, "rotation", (342, 1), GlobalWeight=0.5), *thing(800, "Tag", 341, (0.1, 0.2, 0), [*cube(800, "Red.mat"), held(809, 800, "position", (342, 1))]))
    files["Swinging jacket.prefab"] = text(used(HELD, "Jacket.prefab"), coats(340, "GameObject", "Ribbon"), coats(341, "Transform", "Ribbon"), swings(343, 340, past=0.1))
    capes = of["Cape.fbx"]
    sleeve = next([b.name for b in n.binds].index("Upper Arm_L") for n in fbxparts.read(cape).nodes if n.name == "Cape")
    files["Moved.prefab"] = text(used(COAT, "Cape.fbx", [(capes("SkinnedMeshRenderer", "Cape"), f"m_Bones.Array.data[{sleeve}]", here(330))]),
                                 stand_in(330, 4, "Transform", "Cape.fbx", capes("Transform", "Spine"), COAT))
    files["Fitted.prefab"] = text(used(MINE, "Kitsu.prefab", [(inside(KITSU, skin), "m_BlendShapeWeights.Array.data[1]", 40),
                                                               (inside(WORN_ONE, 204), "m_BlendShapeWeights.Array.data[0]", 70)]))
    files["Breath.prefab"] = text(*unpacked(kitsu, "Kitsu.fbx"), (114, 5, "MonoBehaviour", {"m_GameObject": here(1000), "m_Enabled": 1, "m_Script": DESCRIPTOR, "m_Name": ""}),
        *thing(400, "Head", 1001), *thing(410, "Breath", 401, (0, 1.5, 0.25), [*particles(412, 410, rate=10), fury(415, 410, ("ShowInFirstPerson", {})),
            fury(416, 410, ("Toggle", {"name": "Effects/Breath", "state": does(1), "defaultOn": 0, "slider": 0}), ("ObjectToggleAction", {"obj": here(410), "mode": 0}))], on=0))
    motion = lambda name: GUID[f"{name}.anim"]   # noqa: E731
    files.update({f"{name}.anim": clip(name, *sets, moves=moves) for name, (sets, moves) in LIVELY.items()})
    files["Red skin.anim"], files["Scales.anim"] = (clip(name, wears=[("Body", 137, 0, look)]) for name, look in (("Red skin", "Red.mat"), ("Scales", "Scales.mat")))
    files["Scales.mat"] = material("Scales", "cloth.png")
    files["Layers.mat"] = material("Layers", None, {"_Ring_1_Enabled": 1, "_Ring_1_SpiralCount": 1.5, "_Ring_2_Enabled": 0, "_Decal_1_Enabled": 1, "_Decal_1_Blend": 1}, shader="ab" * 16,
                                   more={"_Ring_1_Texture": "skin.png", "_Ring_1_Distortion_Texture": "matcap.png", "_Ring_2_Texture": "cloth.png", "_Decal_1_Texture": "mask.png"},
                                   colours={"_Background_Color": (0, 0, 1, 0), "_Decal_1_Scale": (0.5, 0.5, 0, 0), "_Decal_1_Position": (0.25, 0, 0, 0)})
    files["Lively.controller"] = layered([(["Arm up"], motion("Arm up"))], ("Arm size", [(0, motion("Arm 1")), (1, motion("Arm 2"))]),
                                         ("Ribbon", [(0, motion("Ribbon left")), (1, motion("Ribbon right"))]), [(["Hat off"], motion("Hat off"))], [(["Blue"], motion("Blue"))],
                                         ("Glow", [(0, motion("Dark")), (1, motion("Glowing"))]), [(["Shine"], motion("Shine"))], ("Fade", [(0, motion("There")), (1, motion("Gone"))]),
                                         [(["Purr"], motion("Heard"))], [(["Shine", "Wink"], motion("Wink"))], [(["Red skin"], motion("Red skin")), (["Scales"], motion("Scales"))], [(["Patch"], motion("Patched"))], [(["Balloon"], motion("Blown up"))],
                                         params=("Arm up", "Hat off", "Blue", "Shine", "Purr", "Wink", "Red skin", "Patch", "Balloon", "Scales"))
    files["Lively menu.asset"] = menu("Lively", *({"name": n, "type": 102, "parameter": n} for n in ("Arm up", "Hat off", "Blue", "Shine", "Purr", "Wink", "Red skin", "Patch", "Balloon", "Scales")),
                                      {"name": "Glow fully", "type": 102, "parameter": "Glow"},
                                      *({"name": n, "type": 203, "subParameters": [n]} for n in ("Arm size", "Ribbon", "Glow", "Fade")))
    files["Silk.mat"] = material("Silk", "cloth.png", {"_ShaderOptimizerEnabled": 0, "_Mode": 2, "_EnableEmission": 1, "_EmissionStrength": 1, "_MatcapEnable": 0, "_MatcapReplace": 1,
                                                       "_EnableDissolve": 1, "_DissolveAlpha": 0}, more={"_Matcap": "matcap.png"},
                                 colours={"_EmissionColor": (0, 1, 0, 1), "_DissolveTextureColor": (1, 1, 1, 0)})
    files["Lively.prefab"] = text(used(MINE, "Kitsu.prefab", [
        (110, "baseAnimationLayers.Array.data[1].animatorController", ref("Lively.controller", 9100000, 2)), (110, "expressionsMenu", ref("Lively menu.asset", 11400000, 2)),
        (inside(WORN_ONE, 204), "m_Materials.Array.data[0]", ref("Silk.mat", 2100000, 2))]),
        stand_in(300, 4, "Transform", "Kitsu.prefab", 102, MINE), *thing(900, "Patch", 300, (0, 1, 0.5), cube(900, "Patch.mat")),
        *placed(910, "Balloon", 300, ((0.5, 2, 0), (0, 0, 0, 1), (0, 0, 0)), cube(910, "Red.mat")))
    files["Patch.mat"] = material("Patch", "cloth.png", {"_ShaderOptimizerEnabled": 0, "_EnableUDIMDiscardOptions": 1, "_UDIMDiscardUV": 0, "_UDIMDiscardRow0_0": 1})
    files["Wand.controller"], files["Wand menu.asset"] = layered([(["Lifted"], motion("Lifted"))], params=("Lifted",)), menu("Wand", {"name": "Lifted", "type": 102, "parameter": "Lifted"})
    files["Wand.prefab"] = text(*thing(10, "Wand", 0, (0, 0, 0), [fury(19, 10, ("FullController", {
        "controllers": [{"controller": {"objRef": ref("Wand.controller", 9100000, 2), "id": ""}, "type": 5}],
        "menus": [{"menu": {"objRef": ref("Wand menu.asset", 11400000, 2), "id": ""}, "prefix": ""}], "prms": [], "globalParams": []}))]),
        *thing(20, "Handle", 11, (0, 0.25, 0), cube(20, "Red.mat")), *thing(30, "Star", 11, (0, 0.5, 0), cube(30, "Red.mat")))
    at = lambda number, field, value: [(number, f"{field}.{axis}", v) for axis, v in zip("xyzw", value)]   # noqa: E731
    files["Busy.prefab"] = text(
        used(MINE, "Kitsu.prefab", [(inside(WORN_ONE, 204), "m_Materials.Array.data[0]", ref("Silk.mat", 2100000, 2))]), stand_in(300, 4, "Transform", "Kitsu.prefab", 102, MINE),
        stand_in(301, 137, "SkinnedMeshRenderer", "Kitsu.prefab", inside(KITSU, skin), MINE), stand_in(302, 137, "SkinnedMeshRenderer", "Kitsu.prefab", inside(WORN_ONE, 204), MINE),
        stand_in(303, 1, "GameObject", "Kitsu.prefab", inside(WORN_ONE, 203), MINE), stand_in(304, 1, "GameObject", "Kitsu.prefab", inside(KITSU, body("GameObject", "Body")), MINE), *busy())
    files["Posed.prefab"] = text(used(MINE, "Kitsu.prefab", [
        *at(inside(KITSU, body("Transform", "Upper Arm_L")), "m_LocalScale", (2, 1.5, 2)), *at(inside(WORN_ONE, inside(COAT, ribbon)), "m_LocalRotation", animators.turned(30, 0, -165)),
        *at(inside(HAT, 11), "m_LocalPosition", (0.25, 2.5, 0)), *at(inside(HAT, 11), "m_LocalScale", (0.5, 0.5, 0.5))]))
    folder = lambda name: "More" if name in ("Busy.prefab", "Lively.prefab", "Wand.prefab", "Posed.prefab", "Breath.prefab", "Odd.prefab", "Held.prefab", "Held jacket.prefab", "Swinging jacket.prefab", "Moved.prefab", "Fitted.prefab", "Sparks.prefab") else "Models" if name.endswith(".fbx") else "Animator" if name.endswith((".controller", ".anim", ".asset")) else "Materials" if name.endswith(".mat") else ""   # noqa: E731
    return ({GUID[n]: ("/".join(filter(None, ("Assets/Kitsu", folder(n), n))), data) for n, data in files.items()},
            {GUID["Kitsu.fbx"]: meta("Kitsu.fbx", {"Skin": "Skin.mat"}), GUID["Old jacket.fbx"]: meta("Old jacket.fbx", {}), GUID["Single.fbx"]: meta("Single.fbx", {}),
             GUID["Cape.fbx"]: meta("Cape.fbx", {}), GUID["Odd.fbx"]: meta("Odd.fbx", {}) + b"    importBlendShapeDeformPercent: 1\n",
             GUID["Jacket.fbx"]: meta("Jacket.fbx", {"Cloth": "Cloth.mat"}),
             GUID["mask.png"]: f"fileFormatVersion: 2\nguid: {GUID['mask.png']}\nTextureImporter:\n  alphaUsage: 2\n  alphaIsTransparency: 1\n".encode()})


# ----------------------------------------------------------------------------- a scene

SHOWN, HATS = 1 << 48, 1 << 49   # the scene's use of the avatar, and of the hat
TOP = 9223372036854775807        # the number Unity gives a scene's own list of its top objects
SETTINGS = ((29, 1, "OcclusionCullingSettings", {"serializedVersion": 2}), (104, 2, "RenderSettings", {"m_Fog": 0}),
            (157, 3, "LightmapSettings", {"serializedVersion": 12}), (196, 4, "NavMeshSettings", {"serializedVersion": 2}))


def light(number: int, on: int) -> tuple:
    """One of Unity's lights."""
    return (108, number, "Light", {"m_GameObject": here(on), "m_Enabled": 1, "serializedVersion": 10, "m_Type": 1, "m_Intensity": 1})


def scene() -> dict:
    """{a GUID: (its path, its bytes)} for Showroom.unity, which uses the package's prefabs (package()). What's in it, its top objects in the
    order Unity lists them (they're written in another):

    - Floor: one of Unity's cubes, ten metres across and a tenth of one high, in red.
    - Kitsu: Kitsu.prefab, as it is, two metres to the side.
    - Rocks: three of Unity's cubes, a metre apart, three metres back; two in red, the third in skin.
    - Hat: Hat.prefab by itself, its top object listed as Unity 2022 lists one: by its Transform.
    - Sun: a light. Main Camera: a camera. Lamp: a light that's switched off.
    And the settings every scene has, which are nothing to see. And Crowd.unity, as a scene saved before Unity 2022 is: Field, 45 of Unity's
    cubes in rows, more than are put together at once; and Kitsu.prefab twice, two metres to either side. Camp.unity: one of Unity's cubes, and
    Sparks.prefab twice, one of them three metres to the side.
    """
    rocks = [*thing(40, "Rocks", 0, (0, 0, 3)), *thing(50, "Rock 1", 41, (-1, 0, 0), cube(50, "Red.mat")), *thing(60, "Rock 2", 41, (0, 0, 0), cube(60, "Red.mat")),
             *thing(70, "Rock 3", 41, (1, 0, 0), cube(70, "Skin.mat"))]
    data = text(*SETTINGS, *thing(100, "Lamp", 0, (1, 2, 1), [light(102, 100)], on=0),
                *thing(90, "Main Camera", 0, (0, 1, -10), [(20, 92, "Camera", {"m_GameObject": here(90), "m_Enabled": 1})]),
                *thing(80, "Sun", 0, (0, 3, 0), [light(82, 80)]), *rocks, *placed(10, "Floor", 0, ((0, 0, 0), (0, 0, 0, 1), (10, 0.1, 10)), cube(10, "Red.mat")),
                used(HATS, "Hat.prefab"), stand_in(31, 4, "Transform", "Hat.prefab", 11, HATS),
                used(SHOWN, "Kitsu.prefab", [(102, "m_LocalPosition.x", 2)]),
                (1660057539, TOP, "SceneRoots", {"m_ObjectHideFlags": 0, "m_Roots": [here(11), here(SHOWN), here(41), here(31), here(81), here(91), here(101)]}))
    crowd = text(*SETTINGS, *thing(10, "Field"), *(o for k in range(45) for o in thing(100 + 10 * k, f"Stone {k}", 11, (k % 9, 0, k // 9), cube(100 + 10 * k, "Red.mat"))),
                 used(1 << 52, "Kitsu.prefab", [(102, "m_LocalPosition.x", -2)]), used(1 << 53, "Kitsu.prefab", [(102, "m_LocalPosition.x", 2)]))
    camp = text(*SETTINGS, *thing(10, "Log", 0, (0, 0, 1), cube(10, "Red.mat")), used(1 << 52, "Sparks.prefab"), used(1 << 53, "Sparks.prefab", [(11, "m_LocalPosition.x", 3)]))
    return {GUID[f"{name}.unity"]: (f"Assets/Kitsu/Scenes/{name}.unity", what) for name, what in (("Showroom", data), ("Crowd", crowd), ("Camp", camp))}


# ----------------------------------------------------------------------------- a tiny model

def _value(v) -> bytes:
    """One value of a record."""
    if isinstance(v, bool):
        return b"C" + struct.pack("<?", v)
    if isinstance(v, int):
        return b"L" + struct.pack("<q", v)
    if isinstance(v, float):
        return b"D" + struct.pack("<d", v)
    if isinstance(v, tuple):   # (an array, packed as Blender packs one)
        kind = "d" if isinstance(v[0], float) else "i"
        data = zlib.compress(struct.pack(f"<{len(v)}{kind}", *v))
        return kind.encode() + struct.pack("<III", len(v), 1, len(data)) + data
    data = v if isinstance(v, bytes) else v.encode()
    return b"S" + struct.pack("<I", len(data)) + data


def _record(name: str, given: list, inside: list, at: int) -> bytes:
    """A record of an .fbx, that begins at a place in the file."""
    data, called = b"".join(map(_value, given)), name.encode()
    out = b""
    begins = at + 13 + len(called) + len(data)
    for child in inside:
        out += _record(*child, begins + len(out))
    if inside:
        out += bytes(13)
    return struct.pack("<IIIB", begins + len(out), len(given), len(data), len(called)) + called + data + out


def tiny(nodes: list, unit: float = 100.0, backwards: bool = False) -> bytes:
    """An .fbx with only what Hoard reads of one: nodes [(its name, the name of the one it's in or None, where, {"mesh": the
    mesh's name, "materials": [...], "shapes": [its name, or {"name", "full": the weights at which each shape on the way is all there, "percent": how
    far on it is, "steps": [(that shape's name, {a point: how far it goes})]}], "points": where they are, "bones": it's on a skeleton, "faces": (the slot each of its faces has), "binds": {a bone:
    where it was as the mesh was put on it}, "size": how big it is})]. backwards: it was saved facing the other way."""
    sort = lambda name, kind: name.encode() + b"\0\1" + kind.encode()   # noqa: E731
    setting = lambda name, *values: ("P", [name, name, "", "A", *values], [])   # noqa: E731
    things, links, numbers = [], [], {}
    for n, (name, parent, at, more) in enumerate(nodes, 1):
        key = numbers[name] = n * 1000
        things.append(("Model", [key, sort(name, "Model"), "Mesh" if "mesh" in more else "LimbNode"], [("Properties70", [], [
            setting("Lcl Translation", *map(float, at)), setting("Lcl Scaling", *[float(more.get("size", 1))] * 3)])]))
        links.append((key, numbers.get(parent, 0)))
        if "mesh" in more:
            things.append(("Geometry", [key + 1, sort(more["mesh"], "Geometry"), "Mesh"], [
                ("LayerElementMaterial", [0], [("MappingInformationType", ["ByPolygon"], []), ("Materials", [more["faces"]], [])])] if more.get("faces") else [
                    ("Vertices", [more["points"]], [])] if more.get("points") else []))
            links.append((key + 1, key))
            if more.get("bones"):
                things.append(("Deformer", [key + 2, sort("", "Deformer"), "Skin"], []))
                links.append((key + 2, key + 1))
                for k, (bone, (x, y, z)) in enumerate((more.get("binds") or {}).items()):
                    things.append(("Deformer", [key + 200 + k, sort("", "SubDeformer"), "Cluster"], [
                        ("TransformLink", [(1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, float(x), float(y), float(z), 1.0)], [])]))
                    links += [(key + 200 + k, key + 2), (numbers[bone], key + 200 + k)]
            if more.get("shapes"):
                things.append(("Deformer", [key + 3, sort("", "Deformer"), "BlendShape"], []))
                links.append((key + 3, key + 1))
                for k, shape in enumerate(more["shapes"]):
                    shape = shape if isinstance(shape, dict) else {"name": shape}
                    things.append(("Deformer", [key + 10 + k, sort(shape["name"], "SubDeformer"), "BlendShapeChannel"], [
                        ("DeformPercent", [float(shape.get("percent", 0))], []), ("FullWeights", [shape["full"]], [])] if "full" in shape else []))
                    links.append((key + 10 + k, key + 3))
                    for j, (called, moves) in enumerate(shape.get("steps", ())):
                        things.append(("Geometry", [key + 700 + 10 * k + j, sort(called, "Geometry"), "Shape"], [
                            ("Indexes", [tuple(moves)], []), ("Vertices", [tuple(float(v) for far in moves.values() for v in far)], [])]))
                        links.append((key + 700 + 10 * k + j, key + 10 + k))
            for k, called in enumerate(more.get("materials", [])):
                things.append(("Material", [key + 500 + k, sort(called, "Material"), ""], []))
                links.append((key + 500 + k, key))
    out = b"Kaydara FBX Binary  \0\x1a\0" + struct.pack("<I", 7400)
    for record in (("GlobalSettings", [], [("Properties70", [], [setting("UnitScaleFactor", unit), *(
            setting(k, v) for k, v in (("UpAxis", 1), ("UpAxisSign", 1), ("FrontAxis", 2), ("FrontAxisSign", -1 if backwards else 1), ("CoordAxis", 0),
                                       ("CoordAxisSign", -1 if backwards else 1)))])]), ("Objects", [], things),
                   ("Connections", [], [("C", ["OO", child, parent], []) for child, parent in links])):
        out += _record(*record, len(out))
    return out + bytes(13)


SKELETON = [("Armature", None, (0, 0, 0)), ("Hips", "Armature", (0, 1, 0)), ("Spine", "Hips", (0, 0.2, 0)), ("Chest", "Spine", (0, 0.2, 0)),
            ("Neck", "Chest", (0, 0.2, 0)), ("Head", "Neck", (0, 0.1, 0))] + [
    (f"{name}_{side}", f"{above}_{side}" if above not in ("Hips", "Chest") else above, (at[0] * way, *at[1:])) for side, way in (("L", 1), ("R", -1)) for name, above, at in (
        ("Upper Leg", "Hips", (0.1, 0, 0)), ("Lower Leg", "Upper Leg", (0, -0.45, 0)), ("Foot", "Lower Leg", (0, -0.45, 0)),
        ("Shoulder", "Chest", (0.05, 0.1, 0)), ("Upper Arm", "Shoulder", (0.1, 0, 0)), ("Lower Arm", "Upper Arm", (0.25, 0, 0)), ("Hand", "Lower Arm", (0.25, 0, 0)))]
WORN = ("Armature", "Hips", "Spine", "Chest", "Shoulder_L", "Shoulder_R", "Upper Arm_L", "Upper Arm_R")   # the jacket's bones


ODD = [   # shape keys an .fbx can have, that Blender's own never does: what each is
    {"name": "Plain", "full": (100.0, 100.0), "percent": 50, "steps": [("Plain", {0: (0, 1, 0), 2: (0, 1, 0)})]},
    {"name": "Renamed", "full": (100.0,), "steps": [("Another name", {1: (0, 0, 1)})]},   # its channel and its shape have names of their own: Unity's is the first
    {"name": "Tenfold", "full": (1000.0,), "percent": 100, "steps": [("Tenfold", {0: (0, 10, 0)})]},   # all of it at 1000
    {"name": "Between", "full": (50.0, 100.0), "steps": [("Half", {0: (5, 0, 0)}), ("Between", {0: (6, 0, 0), 1: (6, 0, 0)})]},   # another on the way to it
    {"name": "Last", "full": (100.0, 100.0), "steps": [("Last", {2: (0, 0, 3), 3: (0, 0, 3)})]}]


def tiny_models() -> tuple[bytes, bytes, bytes, bytes, bytes]:
    """The avatar's model, the jacket's, one with a single top node, the cape's, and one with odd shape keys, small enough to read a test by."""
    bones = [(*b, {}) for b in SKELETON]
    return (tiny([*bones, ("Body", None, (0, 0, 0), {"mesh": "Body", "materials": ["Skin"], "shapes": ["Hide chest", "Smile"], "bones": True})]),
            tiny([*(b for b in bones if b[0] in WORN), ("Ribbon", "Chest", (0, 0, 0.1), {}), ("Ribbon end", "Ribbon", (0, -0.2, 0), {}),
                  ("Jacket", None, (0, 0, 0), {"mesh": "Jacket", "materials": ["Cloth"], "shapes": ["Smile"], "bones": True})]),
            tiny([("Only", None, (0, 1, 0), {}), ("Tail", "Only", (0, 0.5, 0), {}), ("Fur", "Only", (0, 0, 0), {"mesh": "Fur", "materials": ["Fur"], "bones": True})]),
            tiny([*((*b[:3], {"size": 0.01} if b[0] == "Upper Arm_L" else {}) for b in SKELETON if b[0] in WORN),
                  ("Cape", None, (0, 0, 0), {"mesh": "Cape", "materials": ["Lining", "Unused", "Cloak", "Trim"], "shapes": ["Smile"], "bones": True, "faces": (2, 2, 0, 3, 0, 3),
                                             "binds": {"Hips": (0, 1, 0), "Upper Arm_L": (0.15, 1.5, 0)}})], backwards=True),
            tiny([("Ball", None, (0, 0, 0), {"mesh": "Ball", "materials": ["Skin"], "shapes": ODD, "points": (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)})]))
