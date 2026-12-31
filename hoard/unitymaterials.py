"""What a Unity material looks like, whichever shader it's for: its pictures, colours and settings in one set of words.

The usual shaders (Unity's Standard and URP's Lit, lilToon, Poiyomi) name the same things differently, and switch parts of
themselves on and off. read() is what a .mat says; look() is what that comes to: the main picture and its colour, whether
its see-through parts matter, its normal map, how metallic and smooth it is, and what glows. Hoard for Blender makes
Blender's material from it, and Look inside finds a material's pictures with it. Plain Python; nothing is run.
"""
from __future__ import annotations

import re

from . import unityyaml
from .unityyaml import num, whole

MAX_READ = 4 << 20               # a material larger than this isn't one
MAIN = ("_MainTex", "_BaseMap", "_BaseColorMap", "_MainTexture", "_Albedo", "_BaseTex", "_Texture", "_DiffuseMap")   # best first
NORMAL = ("_BumpMap", "_NormalMap", "_NormalTex")
_KNOWN = {"0000000000000000f000000000000000", "933532a4fcc9baf4fa0491de14d08ed7"}   # Unity's Standard, and URP's Lit
# Every setting look() goes by, and only a few more: a shader has thousands, and an avatar's are kept with it for its toggles (told())
COUNTS = re.compile(r"_(Main|Base)?Color|_MainTex(HSVG|_ST)?|_(Base|BaseColor|Diffuse|Bump|Normal)Map(_ST)?|_(MainTexture|Albedo|BaseTex|Texture|NormalTex)(_ST)?|_BumpScale|"
                    r"_Cutoff|_Cull(Mode)?|_Mode|_Surface|_AlphaClip|_AlphaToMask|_AlphaMod|_AlphaPremultiply|_SrcBlend|_TransparentMode|_Invisible|_lilToonVersion|_WorkflowMode|"
                    r"_Use(Shadow|BumpMap|Emission|Reflection|MatCap(2nd)?)|_(Enable)?Emission(Map|Mask|Color|Strength|Blend|BaseColorAsMap|HueShift(Enabled)?)?[1-3]?(_ST)?|"
                    r"_Metallic(GlossMap(_ST)?)?|_Smoothness|_Gloss(iness|MapScale)|_Mochie(BRDF|Metallic\w*|Roughness\w*)|_MainColorAdjustToggle|_MainHueShift(Toggle)?|_Saturation|"
                    r"_MainBrightness|_MatCap\w*|_Matcap[2-4]?(Mask\w*|Color|Intensity|Border|Normal|Rotation|BaseColorMix|EmissionStrength|Enable|Replace|Multiply|Add|Screen|Mixed|_ST)?|"
                    r"_GlobalMaskTexture\w*|_EnableDissolve|_DissolveAlpha[0-9]?|_DissolveTextureColor|_ShaderOptimizerEnabled|shader_is_using_thry_editor|_LightingMode|"
                    r"_ForgotToLockMaterial|_LightingRampType")
# lilToon's plain shaders that draw everything (with an outline, or without): its others cut out or fade by the alpha
_LIL_SOLID = {"df12117ecd77c31469c224178886498e", "efa77a80ca0344749b4f19fdd5891cbe"}


class Material:
    """What a .mat says: name, shader (its GUID), number (which of that file's it is: for Unity's own), parent (the GUID of the material it's a variant of, or ""), pictures ({a
    property: {"guid", "scale", "offset"}}), floats, colours ({a property: [r, g, b, a]}), queue, words (keywords that are on), and
    tags (what its shader's own tools note on it)."""
    __slots__ = ("name", "shader", "number", "parent", "pictures", "floats", "colours", "queue", "words", "tags")

    def __init__(self):
        self.name, self.shader, self.number, self.parent, self.pictures, self.floats, self.colours = "", "", 0, "", {}, {}, {}
        self.queue, self.words, self.tags = -1, set(), {}


def _pairs(value):
    """[(name, value)] of a list of one-field dicts, as Unity saves them, or of first and second, as it used to."""
    for item in value if isinstance(value, list) else []:
        if not isinstance(item, dict):
            continue
        if "first" in item and "second" in item:
            first = item["first"]
            yield str(first.get("name", "") if isinstance(first, dict) else first), item["second"]
        else:
            yield from item.items()


def read(data: bytes) -> Material | None:
    """A .mat, or None for anything else."""
    if len(data) > MAX_READ or b"Material:" not in data:
        return None
    try:
        thing = next((t for t in unityyaml.objects(data.decode("utf-8", "replace")) if t.kind == 21), None)
        fields = thing.fields if thing else None
    except unityyaml.Unreadable:
        return None
    if not fields:
        return None
    out = Material()
    out.name = str(fields.get("m_Name", ""))
    guid = lambda v: str(v.get("guid") or "") if isinstance(v, dict) else ""   # noqa: E731
    out.shader, out.parent = guid(fields.get("m_Shader")), guid(fields.get("m_Parent"))
    out.number = whole(fields["m_Shader"].get("fileID")) if isinstance(fields.get("m_Shader"), dict) else 0
    out.queue = whole(fields.get("m_CustomRenderQueue"), -1)
    words = fields.get("m_ValidKeywords")
    out.words = {str(w) for w in words} if isinstance(words, list) else set(str(fields.get("m_ShaderKeywords") or "").split())
    out.tags = {str(k): str(v) for k, v in fields["stringTagMap"].items()} if isinstance(fields.get("stringTagMap"), dict) else {}
    saved = fields.get("m_SavedProperties")
    saved = saved if isinstance(saved, dict) else {}
    two = lambda v, o: [num(v.get("x"), o), num(v.get("y"), o)] if isinstance(v, dict) else [o, o]   # noqa: E731
    for name, held in _pairs(saved.get("m_TexEnvs")):
        found = guid(held.get("m_Texture")) if isinstance(held, dict) else ""
        if found:
            out.pictures.setdefault(name, {"guid": found, "scale": two(held.get("m_Scale"), 1.0), "offset": two(held.get("m_Offset"), 0.0)})
    for kind in ("m_Floats", "m_Ints"):
        for name, value in _pairs(saved.get(kind)):
            out.floats.setdefault(name, num(value))
    for name, value in _pairs(saved.get("m_Colors")):
        if isinstance(value, dict):
            out.colours.setdefault(name, [num(value.get(k), 1.0 if k == "a" else 0.0) for k in "rgba"])
    return out


def whole_of(material: Material, parent_of) -> Material:
    """A material with what it takes from the one it's a variant of, and that from its own. parent_of(a GUID) reads one, or None."""
    chain, seen = [material], {id(material)}
    while chain[-1].parent and len(chain) < 12:
        above = parent_of(chain[-1].parent)
        if above is None or id(above) in seen:
            break
        seen.add(id(above))
        chain.append(above)
    if len(chain) == 1:
        return material
    out = Material()
    out.name = material.name
    for m in chain[::-1]:
        if m.shader:
            out.shader, out.number = m.shader, m.number
        out.queue = m.queue if m.queue != -1 else out.queue
        out.words |= m.words
        out.tags.update(m.tags)
        for k in ("pictures", "floats", "colours"):
            getattr(out, k).update(getattr(m, k))
    return out


def shader_of(m: Material) -> str:
    """Whose shader a material is for, by the settings only it has: "liltoon", "poiyomi", "urp" or "standard"."""
    if "_lilToonVersion" in m.floats or "_TransparentMode" in m.floats and "_UseShadow" in m.floats:
        return "liltoon"
    if any(k in m.floats for k in ("_ShaderOptimizerEnabled", "shader_is_using_thry_editor", "_LightingMode", "_ForgotToLockMaterial")) or \
            "_LightingRampType" in m.floats:
        return "poiyomi"
    return "urp" if "_Surface" in m.floats or "_BaseMap" in m.pictures or "_WorkflowMode" in m.floats else "standard"


def plain(name: str) -> str:
    """A material's name as its shader's tools write it in a setting's: letters and numbers."""
    return re.sub(r"[^0-9a-z]", "", name.lower())


def _own_name(m: Material) -> str:
    """What the settings that are only this material's end with, for a mesh with several (Poiyomi's Renamed ones), as plain() has it."""
    return plain(m.tags.get("thry_rename_suffix") or m.name)


def setting_of(m: Material, name: str) -> tuple[str, str]:
    """(which of a material's settings a name in an animation is, which part of it: "" or one of r g b a x y z w), or ("", "") for none that
    says how it looks here: one with another material's name after it, say."""
    name, _, part = name.partition(".")
    if COUNTS.fullmatch(name):
        return (name, part) if m.tags.get(name + "Animated") != "2" else ("", "")
    own = _own_name(m)
    for at in [n for n, c in enumerate(name) if c == "_" and n > 1] if own else ():
        if COUNTS.fullmatch(name[:at]) and plain(name[at:]) == own:
            return name[:at], part
    return "", ""


def told(m: Material, props: dict[str, float]) -> Material:
    """A material with some of its settings changed, as an animation does: props {a setting, as the animation names it: its value}."""
    out = Material()
    for k in Material.__slots__:
        held = getattr(m, k)
        setattr(out, k, {n: list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v for n, v in held.items()} if isinstance(held, dict) else held)
    for given, value in props.items():
        name, part = setting_of(m, given)
        if not name:
            continue
        if not part:
            out.floats[name] = value
        elif name.endswith("_ST") and name not in out.colours:
            picture, at = out.pictures.get(name[:-3]), "xyzw".find(part)
            if picture and at >= 0:   # (how often a picture is repeated, then how far it's moved)
                picture["scale" if at < 2 else "offset"] = [value if n == at % 2 else v for n, v in enumerate(picture["scale" if at < 2 else "offset"])]
        else:
            at = max("rgba".find(part), "xyzw".find(part))
            if at >= 0:
                out.colours.setdefault(name, [1.0, 1.0, 1.0, 1.0])[at] = value
    return out


def value_of(m: Material, given: str) -> float | None:
    """What a material has a setting at, as an animation names it (told()), or None when it doesn't say."""
    name, part = setting_of(m, given)
    if not name:
        name, _, part = given.partition(".")
    if not part:
        return m.floats.get(name)
    at = max("rgba".find(part), "xyzw".find(part))
    if name in m.colours:
        return m.colours[name][at] if at >= 0 else None
    picture = m.pictures.get(name[:-3]) if name.endswith("_ST") else None
    return [*picture["scale"], *picture["offset"]][at] if picture and at >= 0 else None


def kept(m: Material) -> dict:
    """What look() and told() need of a material, to keep as text: from_kept() is the way back."""
    only = {n: v for n, v in m.tags.items() if n == "thry_rename_suffix" or v == "2" and n.endswith("Animated") and COUNTS.fullmatch(n[:-8])}
    held = lambda d: {n: v for n, v in d.items() if COUNTS.fullmatch(n)}   # noqa: E731
    return {"name": m.name, "shader": m.shader, "queue": m.queue, "words": sorted(w for w in m.words if w == "_EMISSION"), "tags": only,
            "pictures": held(m.pictures), "floats": held(m.floats), "colours": held(m.colours)}


def from_kept(said: dict) -> Material:
    """A material from what kept() says of it. Raises ValueError, TypeError, KeyError or AttributeError for what it never said."""
    out = Material()
    out.name, out.shader, out.queue, out.words = str(said["name"]), str(said["shader"]), int(said["queue"]), {str(w) for w in said["words"]}
    out.tags = {str(n): str(v) for n, v in said["tags"].items()}
    out.pictures = {str(n): {"guid": str(p["guid"]), "scale": [float(v) for v in p["scale"]][:2], "offset": [float(v) for v in p["offset"]][:2]} for n, p in said["pictures"].items()}
    out.floats = {str(n): float(v) for n, v in said["floats"].items()}
    out.colours = {str(n): [float(v) for v in c][:4] for n, c in said["colours"].items()}
    if any(len(c) != 4 for c in out.colours.values()) or any(len(p[k]) != 2 for p in out.pictures.values() for k in ("scale", "offset")):
        raise ValueError(said["name"])
    return out


def as_light(colour) -> list[float]:
    """A colour as a screen shows it (sRGB), as Unity keeps one that isn't a glow's, as the light it is (linear), as Blender takes it."""
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in colour]


def look(m: Material) -> dict:
    """What it comes to: {"name", "main", "normal", "emission", "metal" (pictures: {"guid", "scale", "offset"} or None), "colour"
    ([r, g, b, a], as light: Unity keeps it as a screen shows it), "hsv" ([hue moved by, saturation, brightness] or None), "alpha" ("SOLID", "CUT" or "BLEND"), "cutoff", "bump" (the
    normal map's strength), "metallic", "smooth" (0 to 1, times what's in the metal picture), "metal_in" and "smooth_in" (which of the
    metal picture's channels, "R", "G", "B" or "A", each is; "-G" for one that says how rough instead), "glow" ([r, g, b]), "strength"
    (of the glow), "glow_mask" (a picture of where it glows), "glow_over" (whether it glows where it's see-through too), "glow_hue" (its hue
    moved by, 0 to 1), "left" (how much of it is left, 0 to 1, by what makes it vanish), "matcaps" ([matcap()'s],
    the first laid first), "two_sided", "toon"}."""
    f, kind = m.floats, shader_of(m)
    first = lambda names, held, otherwise=None: next((held[n] for n in names if n in held), otherwise)   # noqa: E731
    on = lambda name, otherwise=1.0: f.get(name, otherwise) > 0.5   # noqa: E731
    out = {"name": m.name, "main": first(MAIN, m.pictures), "colour": list(first(("_Color", "_BaseColor", "_MainColor"), m.colours, [1.0, 1.0, 1.0, 1.0])),
           "normal": first(NORMAL, m.pictures), "bump": f.get("_BumpScale", 1.0), "emission": None, "glow": [0.0, 0.0, 0.0], "strength": 0.0,
           "glow_mask": None, "glow_over": False, "glow_hue": 0.0, "left": 1.0, "metal": None, "metallic": 0.0, "smooth": 0.0, "metal_in": "R", "smooth_in": None, "hsv": None, "alpha": "SOLID", "cutoff": f.get("_Cutoff", 0.5),
           "matcaps": [c for c in (poiyomis_matcap(m, n) for n in ("", "2", "3", "4")) if c] if kind == "poiyomi" else
           [c for c in (liltoons_matcap(m, n) for n in ("", "2nd")) if c] if kind == "liltoon" else [],
           "two_sided": f.get("_Cull", 2.0) < 0.5 or f.get("_CullMode", 2.0) < 0.5, "toon": kind in ("liltoon", "poiyomi")}
    if kind == "liltoon":
        mode = whole(f.get("_TransparentMode"), 0)
        if mode == 0 and m.shader and m.shader not in _LIL_SOLID and (m.queue >= 2450 or m.queue == -1 and f.get("_AlphaToMask", 0) > 0.5):
            mode = 1 if m.queue < 3000 else 2
        out["alpha"] = {0: "SOLID", 1: "CUT"}.get(mode, "BLEND")
        out["left"] = 0.0 if on("_Invisible", 0.0) else 1.0
        if not on("_UseBumpMap", 0.0):
            out["normal"] = None
        if on("_UseEmission", 0.0):
            out["emission"], out["glow"] = m.pictures.get("_EmissionMap"), as_light(m.colours.get("_EmissionColor", [1.0, 1.0, 1.0, 1.0])[:3])
            out["strength"] = f.get("_EmissionBlend", 1.0) * m.colours.get("_EmissionColor", [1, 1, 1, 1.0])[3]
        if on("_UseReflection", 0.0):
            out.update(metallic=f.get("_Metallic", 0.0), smooth=f.get("_Smoothness", 1.0), metal=m.pictures.get("_MetallicGlossMap"))
        h, s, v, _ = m.colours.get("_MainTexHSVG", [0.0, 1.0, 1.0, 1.0])
        out["hsv"] = [h, s, v] if abs(h) > 1e-3 or abs(s - 1) > 1e-3 or abs(v - 1) > 1e-3 else None
    elif kind == "poiyomi":
        mode = whole(f.get("_Mode"), 0)
        out["alpha"] = {0: "SOLID", 1: "CUT", 9: "CUT"}.get(mode, "BLEND")
        # (it has four glows, the first with no number: the first that's on and lit)
        n = next((n for n in ("", "1", "2", "3") if (on("_EnableEmission" + n, 0.0) or not n and "_EMISSION" in m.words) and f.get("_EmissionStrength" + n, 0.0) > 0), None)
        if n is not None:
            out["emission"], out["glow"] = m.pictures.get("_EmissionMap" + n), m.colours.get("_EmissionColor" + n, [1.0, 1.0, 1.0, 1.0])[:3]
            out["strength"], out["glow_mask"] = f.get("_EmissionStrength" + n, 0.0), m.pictures.get("_EmissionMask" + n)
            out["glow_over"] = out["alpha"] == "BLEND" and on("_AlphaPremultiply", 0.0) and whole(f.get("_SrcBlend"), 0) == 1
            if on("_EmissionBaseColorAsMap" + n, 0.0) and not out["emission"]:
                out["emission"] = out["main"]
            if on("_EmissionHueShiftEnabled" + n, 0.0):
                out["glow_hue"] = f.get("_EmissionHueShift" + n, 0.0) % 1.0
        if on("_EnableDissolve", 0.0) and out["alpha"] != "SOLID":   # (it goes, bit by bit, or becomes another picture where that has a colour)
            gone = sum(max(v, 0.0) for n, v in f.items() if re.fullmatch(r"_DissolveAlpha[0-9]?", n))
            out["left"] = 1.0 - min(gone, 1.0) * (1.0 - min(max(m.colours.get("_DissolveTextureColor", [1.0] * 4)[3], 0.0), 1.0))
        if on("_MochieBRDF", 0.0):
            maps, which = m.pictures.get("_MochieMetallicMaps"), lambda name, o: "RGBA"[min(max(whole(f.get(name), o), 0), 3)]   # noqa: E731
            # (its smoothness is called roughness in the file, and smoothness to whoever sets it)
            out.update(metal=maps, metallic=f.get("_MochieMetallicMultiplier", 0.0), smooth=f.get("_MochieRoughnessMultiplier", 1.0),
                       metal_in=which("_MochieMetallicMapsMetallicChannel", 0), smooth_in=("-" if on("_MochieRoughnessMapInvert", 0.0) else "")
                       + which("_MochieMetallicMapsRoughnessChannel", 1) if maps else None)
        if f.get("_AlphaMod") and out["alpha"] != "SOLID":
            out["colour"][3] += f["_AlphaMod"]
        if on("_MainColorAdjustToggle", 0.0):
            hue = f.get("_MainHueShift", 0.0) if on("_MainHueShiftToggle", 0.0) else 0.0
            s, v = 1 + f.get("_Saturation", 0.0), 1 + f.get("_MainBrightness", 0.0)
            out["hsv"] = [hue, max(s, 0.0), max(v, 0.0)] if abs(hue) > 1e-3 or abs(s - 1) > 1e-3 or abs(v - 1) > 1e-3 else None
    else:
        if kind == "urp":
            clip = on("_AlphaClip", 0.0)
            out["alpha"] = "BLEND" if on("_Surface", 0.0) else "CUT" if clip else "SOLID"
        else:
            mode = whole(f.get("_Mode"), 0)
            out["alpha"] = {0: "SOLID", 1: "CUT"}.get(mode, "BLEND")
            if mode == 0 and 2450 <= m.queue:
                out["alpha"] = "CUT" if m.queue < 2900 else "BLEND"
        glow = m.colours.get("_EmissionColor", [0.0, 0.0, 0.0, 1.0])[:3]
        # (what glowed once is still in the file when that's switched off: only the keyword says, for the shaders known to have it)
        if "_EMISSION" in m.words or m.shader not in _KNOWN and kind != "urp" and m.pictures.get("_EmissionMap") and any(glow):
            out["emission"], out["glow"], out["strength"] = m.pictures.get("_EmissionMap"), glow, 1.0
        out["metal"] = m.pictures.get("_MetallicGlossMap")
        out["smooth_in"] = "A" if out["metal"] else None
        out["metallic"] = 1.0 if out["metal"] else f.get("_Metallic", 0.0)
        old = "_GlossMapScale" if out["metal"] else "_Glossiness"   # (URP keeps the built-in shader's beside its own, unused)
        names = ("_Smoothness", old) if kind == "urp" else (old, "_Smoothness")
        out["smooth"] = first(names, f, 1.0 if out["metal"] else 0.5)
    # a glow brighter than white is a colour, and how strong it is
    most = max(out["glow"], default=0.0)
    if most > 1:
        out["glow"], out["strength"] = [c / most for c in out["glow"]], out["strength"] * most
    out["colour"] = [*as_light(min(max(c, 0.0), 1.0) for c in out["colour"][:3]), min(max(out["colour"][3], 0.0), 1.0)]
    for k in ("metallic", "smooth", "cutoff", "left"):
        out[k] = min(max(out[k], 0.0), 1.0)
    return out


MIXES = ("replace", "multiply", "add", "screen", "mixed")   # how a matcap is laid over what's under it, in the order it's done


def _matcap(picture, colour, strength: float, masks: list, **more) -> dict | None:
    """A matcap (a picture of a ball, that a surface takes its colour from by which way it faces the viewer): {"picture", "colour" ([r, g, b],
    as light), "strength", "masks" (where it is: [(a picture, its channel, whether it's where that is dark)]), "border" (how much of the picture
    is used, 0.5 for all), "bumps" (how much the normal map counts, 0 to 1), "turn" (turns), "tint" (how much it takes the colour under it, 0 to 1), "glow",
    and each of MIXES (0 to 1)}. None when it wouldn't be seen."""
    out = {"picture": picture, "colour": as_light(min(max(c, 0.0), 1.0) for c in colour[:3]), "strength": strength * (colour[3] if len(colour) > 3 else 1.0), "masks": masks,
           "border": 0.5, "bumps": 1.0, "turn": 0.0, "tint": 0.0, "glow": 0.0, **{k: 0.0 for k in MIXES}, **more}
    return out if picture and out["strength"] > 0 and any(out[k] > 0 for k in (*MIXES, "glow")) else None


def poiyomis_matcap(m: Material, n: str) -> dict | None:
    """One of Poiyomi's four (the first has no number)."""
    own = "_Matcap" + n
    f = lambda name, otherwise=0.0: m.floats.get(own + name, otherwise)   # noqa: E731
    if f("Enable") < 0.5:
        return None
    masks, shared = [], whole(f("MaskGlobalMask"))
    mask = m.pictures.get(own + "Mask")
    if mask and not (shared and whole(f("MaskGlobalMaskBlendType", 2.0), 2) == 0):
        masks.append((mask, "RGBA"[min(max(whole(f("MaskChannel")), 0), 3)], f("MaskInvert") > 0.5))
    if 0 < shared <= 16 and m.floats.get("_GlobalMaskTexturesEnable", 0.0) > 0.5:   # (one of four pictures' channels, that all of the material shares)
        held = m.pictures.get(f"_GlobalMaskTexture{(shared - 1) // 4}")
        if held:
            masks.append((held, "RGBA"[(shared - 1) % 4], False))
    said = any(own + name in m.floats for name in ("Replace", "Multiply", "Add", "Screen", "Mixed"))
    return _matcap(m.pictures.get(own), m.colours.get(own + "Color", [1.0, 1.0, 1.0, 1.0]), f("Intensity", 1.0), masks, border=f("Border", 0.43), bumps=min(max(f("Normal", 1.0), 0.0), 1.0),
                   turn=f("Rotation"), tint=f("BaseColorMix"), glow=f("EmissionStrength"), replace=f("Replace", 0.0 if said else 1.0), multiply=f("Multiply"), add=f("Add"), screen=f("Screen"),
                   mixed=f("Mixed"))


def liltoons_matcap(m: Material, n: str) -> dict | None:
    """One of lilToon's two."""
    f = lambda name, otherwise=0.0: m.floats.get(f"_MatCap{n}{name}", otherwise)   # noqa: E731
    if m.floats.get("_UseMatCap" + n, 0.0) < 0.5:
        return None
    mask = m.pictures.get(f"_MatCap{n}BlendMask")
    how = {0: "replace", 1: "add", 2: "screen", 3: "multiply"}.get(whole(f("BlendMode", 1.0), 1), "add")
    return _matcap(m.pictures.get(f"_MatCap{n}Tex"), m.colours.get(f"_MatCap{n}Color", [1.0, 1.0, 1.0, 1.0]), f("Blend", 1.0), [(mask, "R", False)] if mask else [],
                   bumps=min(max(f("NormalStrength", 1.0), 0.0), 1.0), tint=f("MainStrength"), **{how: 1.0})


def needed(seen: dict) -> list[str]:
    """The GUIDs of the pictures a look needs."""
    return list(dict.fromkeys(guid for guid, _ in shown(seen)))


def shown(seen: dict) -> list[tuple[str, bool]]:
    """[(the GUID of a picture a look needs, whether it's numbers, not colours)]."""
    return list(dict.fromkeys([*((seen[k]["guid"], k in ("normal", "metal", "glow_mask")) for k in ("main", "normal", "emission", "metal", "glow_mask") if seen[k]),
                               *(p for c in seen["matcaps"] for p in ((c["picture"]["guid"], False), *((mask["guid"], True) for mask, _, _ in c["masks"])))]))


def pictures(m: Material) -> list[str]:
    """The GUIDs of every picture it names, the ones its look needs first."""
    return list(dict.fromkeys([*needed(look(m)), *(p["guid"] for p in m.pictures.values())]))
