"""What a Unity package says its models look like: which material each part of a model uses, and each material's
pictures and colour. Unity writes both as text beside the model, so a model from a package can come into Blender with
its textures. No Blender in this file, and nothing here is ever run: it only picks out names, numbers and GUIDs.
"""
from __future__ import annotations

import json
import re

from .shared.dressing import AVATAR
from .shared.unitymaterials import as_light

MAIN = ("_MainTex", "_BaseMap", "_BaseColorMap", "_MainTexture", "_Albedo")   # the usual shaders' names, best first
NORMAL = ("_BumpMap", "_NormalMap", "_NormalTex")
COLOUR = ("_Color", "_BaseColor")
SEE_THROUGH = ("_Mode", "_TransparentMode", "_AlphaClip", "_Surface")   # above 0 when alpha matters (Standard, lilToon, URP)
MAX_READ = 1 << 20               # a material or a model's settings larger than this isn't one that's looked through
MAX_PREFAB = 64 << 20            # nor is a prefab larger than this, for whether it's an avatar

_NUMBER = r"(-?[0-9.]+(?:[eE][-+]?[0-9]+)?)"
_TEXTURE = re.compile(
    r"(?:-[ ]+(?:name: )?|name: )(_[A-Za-z0-9_]+):?[ ]*\r?\n(?:[ ]*second:[ ]*\r?\n)?[ ]+m_Texture: \{[^}\n]*?guid: ([0-9a-f]{32})[^}\n]*\}[ ]*\r?\n"
    r"[ ]+m_Scale: \{x: " + _NUMBER + r", y: " + _NUMBER + r"\}[ ]*\r?\n[ ]+m_Offset: \{x: " + _NUMBER + r", y: " + _NUMBER + r"\}")
_FLOAT = re.compile(r"(?:-[ ]+|name: )(_[A-Za-z0-9_]+)(?::[ ]+|[ ]*\r?\n[ ]*second: )" + _NUMBER + r"[ ]*\r?$", re.M)
_COLOUR = re.compile(r"(?:-[ ]+|name: )(_[A-Za-z0-9_]+)(?::[ ]+|[ ]*\r?\n[ ]*second: )\{r: " + _NUMBER + r", g: " + _NUMBER + r", b: "
                     + _NUMBER + r", a: " + _NUMBER + r"\}")
_DESCRIPTOR = f"fileID: {AVATAR[1]}, guid: {AVATAR[0]}".encode()   # VRChat's avatar descriptor, as Unity writes a script
_VARIANT_OF = re.compile(rb"m_SourcePrefab: \{[^}\n]*?guid: ([0-9a-f]{32})")
_NAME = re.compile(r"^  m_Name: ?(.*?)\r?$", re.M)
_QUEUE = re.compile(r"^  m_CustomRenderQueue: (-?[0-9]+)", re.M)
_USES = re.compile(r"type: UnityEngine:Material[ ]*\r?\n[ ]+assembly: [^\n]*\n[ ]+name: ([^\n]*)\n[ ]+second: \{[^}\n]*?guid: ([0-9a-f]{32})")


def unquoted(value: str) -> str:
    """A name as Unity's YAML writes it, as itself: Unity quotes one with a character YAML would misread, and writes
    Japanese and Korean as \\uXXXX."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            return json.loads(re.sub(r"\\x([0-9A-Fa-f]{2})", r"\\u00\1", value))
        except ValueError:
            return value[1:-1]
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def model_materials(meta: bytes) -> dict[str, str]:
    """From a model's settings (its .meta): {the name of a material in the model: the GUID of the Unity material it's
    been given}. Empty when none was given, or this isn't a model's."""
    if b"ModelImporter:" not in meta:
        return {}
    return {unquoted(name): guid for name, guid in _USES.findall(meta.decode("utf-8", "replace"))}


def avatar(data: bytes) -> bool | str:
    """From a Unity prefab: is it an avatar? True when something in it has VRChat's avatar descriptor; or, for a variant, the GUID of the
    prefab it's made from, which says (avatars()). False for anything else."""
    if not data.startswith(b"%YAML"):
        return False
    if _DESCRIPTOR in data:
        return True
    for part in data.split(b"\n--- !u!1001 ")[1:]:   # (the prefabs in it: a variant's own is at the top, in nothing)
        part = part.partition(b"\n--- ")[0]
        if b"\nPrefabInstance:" in part and b"m_TransformParent: {fileID: 0}" in part and (of := _VARIANT_OF.search(part)):
            return of[1].decode()
    return False


def avatars(said: dict) -> set[str]:
    """The GUIDs of the prefabs that are avatars, from what avatar() says of each: {a GUID: that}."""
    made, out, todo = {}, set(), [guid for guid, says in said.items() if says is True]
    for guid, says in said.items():
        if isinstance(says, str):
            made.setdefault(says, []).append(guid)
    while todo:   # (those made from one are, and those made from those)
        guid = todo.pop()
        if guid not in out:
            out.add(guid)
            todo += made.get(guid, [])
    return out


def material(data: bytes) -> dict | None:
    """From a Unity material: {"name", "main", "normal" (each {"guid", "scale", "offset"}, or None), "colour" ([r, g, b, a],
    or None), "see_through" (its alpha matters)}. None for anything else."""
    if not data.startswith(b"%YAML") or b"\nMaterial:" not in data:
        return None
    text = data.decode("utf-8", "replace")
    name = _NAME.search(text, text.index("\nMaterial:"))   # (URP and HDRP put a part of their own before it, with an empty name)
    textures = {}
    for key, guid, sx, sy, ox, oy in _TEXTURE.findall(text):
        try:
            textures.setdefault(key, {"guid": guid, "scale": [float(sx), float(sy)], "offset": [float(ox), float(oy)]})
        except ValueError:
            continue
    colours, floats = {}, {}
    for key, *rgba in _COLOUR.findall(text):
        try:
            colours.setdefault(key, [min(max(float(v), 0.0), 1.0) for v in rgba])
        except ValueError:
            continue
    for key, value in _FLOAT.findall(text):
        try:
            floats.setdefault(key, float(value))
        except ValueError:
            continue
    queue = _QUEUE.search(text)
    first = lambda names, held: next((held[n] for n in names if n in held), None)   # noqa: E731
    return {"name": unquoted(name[1]) if name else "", "main": first(MAIN, textures), "normal": first(NORMAL, textures),
            "colour": [*as_light(c[:3]), *c[3:]] if (c := first(COLOUR, colours)) else c,
            "see_through": any(floats.get(n, 0) > 0 for n in SEE_THROUGH) or bool(queue and int(queue[1]) >= 2450)}
