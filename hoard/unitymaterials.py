"""What a Unity material looks like, whichever shader it's for: its pictures, colours and settings in one set of words.

The usual shaders (Unity's Standard and URP's Lit, lilToon, Poiyomi) name the same things differently, and switch parts of
themselves on and off. read() is what a .mat says; look() is what that comes to: the main picture and its colour, whether
its see-through parts matter, its normal map, how metallic and smooth it is, and what glows. Hoard for Blender makes
Blender's material from it, and Look inside finds a material's pictures with it. Plain Python; nothing is run.
"""
from __future__ import annotations

import math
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
                    r"_ForgotToLockMaterial|_LightingRampType|"
                    r"_Decal(Enabled|Texture|Position|Scale|SideOffset|Rotation|Tiled|Blend(Type|Alpha)|EmissionStrength|OverrideAlpha|HueShift(Enabled)?|SymmetryMode|Color)[1-3]?|"
                    r"_DecalTexture[1-3]?UV|_DecalColor[1-3]?ThemeIndex|_DecalMask(UV|_ST)?|_Decal[0-3](MaskChannel|FaceMask|GlobalMask\w*)|_GlobalThemeColor[0-3]|"
                    r"_UseMain(2nd|3rd)Tex|_Color(2nd|3rd)|_Main(2nd|3rd)(Tex(_UVMode|_ST|Angle|IsDecal|ShouldCopy|BlendMode|AlphaMode)?|BlendMask(_ST)?)|"
                    r"_Background_Color|_[A-Za-z]+_[0-9]_(Enabled|Texture|Color|Opacity|Blend|Position|Scale|Rotation|IsRepeating|SpiralCount|Size|Polar(Angle|Length)_Multiply)")
# For a shader Hoard doesn't know: a picture or a colour that isn't the colour of the thing itself, by what it's called, and one that likely is
_NOT_ITS_PICTURE = re.compile(r"bump|norm|mask|noise|ramp|lut|distort|matcap|emis|metal|smooth|gloss|rough|spec|occlu|shad|flow|height|parallax|cube|refl|shake|caust|foam|alpha|pos|depth|grab|"
                              r"dissolve|outline|detail|thick|curve|audio", re.I)
_NOT_ITS_COLOUR = re.compile(r"emis|outline|shad|spec|rim|refl|fog|light|matcap|glow|edge|border|sss|scatter|dissolve", re.I)
_ITS_OWN = re.compile(r"main|base|albedo|diff|colou?r|surface|skin|body|background|(^|_)bg", re.I)
# lilToon's plain shaders that draw everything (with an outline, or without): its others cut out or fade by the alpha
_LIL_SOLID = {"df12117ecd77c31469c224178886498e", "efa77a80ca0344749b4f19fdd5891cbe"}
# How the GUIDs of lilToon's own shaders begin, to tell its materials from those that were its once, and are Poiyomi's now (or the other way round)
_LILTOONS = set(("00795bf5 0c762f24 0e3ece1b 14006db8 165365ab 1c12a370 1e50f1bc 2683fad6 2bde4bd2 33aad051 33e950d0 34c2907e 381af8ba 3b3957e6 3b4aa199 3c79b10c 3eef4aee "
                 "3fb94a39 51b2dee0 544c75f5 54bc8b41 55706696 583a8800 59b5e58e 5ba51788 61b4f98a 62df797f 67ed0252 69f861c1 6a77405f 701268c0 71716888 7a7ac427 7e398ea5 "
                 "7e61dbad 7ec9f85e 82226adb 85d6126c 8773c83a 8a6ef048 8cf5267d 90f83c35 9294844b 94274b8e 9b0c2630 9cf05406 a8d94439 ad219df2 afa1a194 b269573b b957dce3 "
                 "bbfffd55 bdf24b2e c6d605ee d28e4b78 d6e9e297 d7af54cd dc9ded9f dce3f3e2 df12117e efa77a80 f8d9dfac f96a8982 fba17785 fd68f522").split())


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
    """Whose shader a material is for, by the settings only it has: "liltoon", "poiyomi", "urp" or "standard". (One that's been another shader's keeps the settings of that.)"""
    if ("_lilToonVersion" in m.floats or "_TransparentMode" in m.floats and "_UseShadow" in m.floats) and ("_ShaderOptimizerEnabled" not in m.floats or m.shader[:8] in _LILTOONS):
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
    held = lambda d: {n: v for n, v in d.items() if COUNTS.fullmatch(n) or n in guessed}   # noqa: E731
    guessed = _likeliest(m)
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
    the first laid first), "layers" ([layer()'s], the same: Poiyomi's decals, and lilToon's second and third colours), "two_sided", "toon"}."""
    f, kind = m.floats, shader_of(m)
    first = lambda names, held, otherwise=None: next((held[n] for n in names if n in held), otherwise)   # noqa: E731
    on = lambda name, otherwise=1.0: f.get(name, otherwise) > 0.5   # noqa: E731
    out = {"name": m.name, "main": first(MAIN, m.pictures), "colour": list(first(("_Color", "_BaseColor", "_MainColor"), m.colours, [1.0, 1.0, 1.0, 1.0])),
           "normal": first(NORMAL, m.pictures), "bump": f.get("_BumpScale", 1.0), "emission": None, "glow": [0.0, 0.0, 0.0], "strength": 0.0,
           "glow_mask": None, "glow_over": False, "glow_hue": 0.0, "left": 1.0, "metal": None, "metallic": 0.0, "smooth": 0.0, "metal_in": "R", "smooth_in": None, "hsv": None, "alpha": "SOLID", "cutoff": f.get("_Cutoff", 0.5),
           "matcaps": [c for c in (poiyomis_matcap(m, n) for n in ("", "2", "3", "4")) if c] if kind == "poiyomi" else
           [c for c in (liltoons_matcap(m, n) for n in ("", "2nd")) if c] if kind == "liltoon" else [],
           "layers": [c for c in (poiyomis_decal(m, n) for n in range(4)) if c] if kind == "poiyomi" else
           [c for c in (liltoons_layer(m, n) for n in ("2nd", "3rd")) if c] if kind == "liltoon" else [],
           "two_sided": f.get("_Cull", 2.0) < 0.5 or f.get("_CullMode", 2.0) < 0.5, "toon": kind in ("liltoon", "poiyomi")}
    if kind in ("standard", "urp") and m.shader not in _KNOWN and not out["main"]:   # (it would come out blank)
        out["layers"] = stacked(m)
        picture, colour = _likeliest(m)
        if out["layers"]:
            out["colour"], out["toon"] = [*m.colours.get("_Background_Color", [0.0] * 3)[:3], 1.0], True
        elif picture or colour:
            out["main"], out["colour"] = m.pictures.get(picture), list(m.colours.get(colour, out["colour"]))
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


def _shared_mask(m: Material, which: int) -> list:
    """One of four pictures' channels, that all of a Poiyomi material shares (1 to 16), as a matcap's "masks" have one."""
    held = m.pictures.get(f"_GlobalMaskTexture{(which - 1) // 4}") if 0 < which <= 16 and m.floats.get("_GlobalMaskTexturesEnable", 0.0) > 0.5 else None
    return [(held, "RGBA"[(which - 1) % 4], False)] if held else []


def poiyomis_matcap(m: Material, n: str) -> dict | None:
    """One of Poiyomi's four (the first has no number)."""
    own = "_Matcap" + n
    f = lambda name, otherwise=0.0: m.floats.get(own + name, otherwise)   # noqa: E731
    if f("Enable") < 0.5:
        return None
    masks = []
    shared = whole(f("MaskGlobalMask"))
    mask = m.pictures.get(own + "Mask")
    if mask and not (shared and whole(f("MaskGlobalMaskBlendType", 2.0), 2) == 0):
        masks.append((mask, "RGBA"[min(max(whole(f("MaskChannel")), 0), 3)], f("MaskInvert") > 0.5))
    masks += _shared_mask(m, shared)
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


# How a layer goes over the colour under it, by the number its shader has for that: Blender's word for it, or "MIXED" (half a multiply, half an add)
_POIYOMI_LAYS = {1: "DARKEN", 2: "MULTIPLY", 5: "LIGHTEN", 6: "SCREEN", 7: "SUBTRACT", 8: "ADD", 9: "OVERLAY", 20: "MIXED"}
_LILTOON_LAYS = {1: "ADD", 2: "SCREEN", 3: "MULTIPLY"}


def _layer(picture, colour, share: float, lays: str, **more) -> dict | None:
    """A picture laid over a material's colour, somewhere on it: {"picture" (None: one colour), "colour" ([r, g, b], as light), "alpha" (how much of it there
    is, times the picture's own), "share" (how much of it is laid, 0 to 1), "lays" (how: "MIX", "MULTIPLY"...), "glow" (how strongly it glows), "cuts" (what it
    does to how see-through the material is: 0 nothing, 1 it's that, 2 times it, 3 and it, 4 less it, 5 the least of both, 6 the most), "clip" (whether there's only one
    of it), "uv" (which of the mesh's UV maps it goes by), "mirror" (1: as in a mirror down the middle, 2: again on the other half), "turned" (whether it's turned
    before it's sized), "at", "turn" (radians), "size" (where it is, as Blender's Mapping has them), "masks" (as _matcap()'s), "face" (1: only on the
    front of a face, 2: on the back), "hue" (moved by, 0 to 1), "round" (None, or for a picture that goes round the middle of the UV map: how many times it does,
    how far along it each doubling of the distance is, and how far up it)}. None when it wouldn't be seen."""
    out = {"picture": picture, "colour": as_light(max(c, 0.0) for c in colour[:3]), "alpha": max(colour[3], 0.0), "share": min(max(share, 0.0), 1.0), "lays": lays, "glow": 0.0, "cuts": 0,
           "clip": False, "uv": 0, "mirror": 0, "turned": False, "at": [0.0, 0.0], "turn": 0.0, "size": [1.0, 1.0], "masks": [], "face": 0, "hue": 0.0, "round": None, **more}
    return out if 0 not in out["size"] and out["alpha"] > 0 and (out["share"] > 0 or out["glow"] > 0 or out["cuts"]) else None


def _corner(middle: list, size: list, turn: float) -> list[float]:
    """Where the corner of a picture is that's turned about its middle."""
    dx, dy = size[0] / 2, size[1] / 2
    return [middle[0] - (dx * math.cos(turn) + dy * math.sin(turn)), middle[1] - (dy * math.cos(turn) - dx * math.sin(turn))]


def poiyomis_decal(m: Material, k: int) -> dict | None:
    """One of Poiyomi's four decals (the first has no number in most of its settings): its middle is at a place on the UV map, and it's as big as
    its scale says, with a little more or less on each side of it."""
    n = str(k or "")
    f = lambda name, otherwise=0.0: m.floats.get(f"_Decal{name}{n}", otherwise)   # noqa: E731
    uv = whole(m.floats.get(f"_DecalTexture{n}UV"), 0)
    if f("Enabled") < 0.5 or uv not in (0, 1, 2, 3, 7):   # (7: the first one, that something ripples. The others aren't on the mesh)
        return None
    theme = whole(m.floats.get(f"_DecalColor{n}ThemeIndex"), 0)
    colour = m.colours.get(f"_GlobalThemeColor{theme - 1}") if 1 <= theme <= 4 else None
    colour = colour or m.colours.get("_DecalColor" + n, [1.0, 1.0, 1.0, 1.0])
    (x, y, *_), (wide, high, *_) = m.colours.get("_DecalPosition" + n, [0.5, 0.5]), m.colours.get("_DecalScale" + n, [1.0, 1.0])
    left, right, down, up = m.colours.get("_DecalSideOffset" + n, [0.0] * 4)
    size, turn = [wide + left + right, high + down + up], math.radians(f("Rotation"))
    at = _corner([x + (right - left) / 2, y + (up - down) / 2], size, turn)
    mask, which = m.pictures.get("_DecalMask"), m.floats.get(f"_Decal{k}MaskChannel", float(k))
    return _layer(m.pictures.get("_DecalTexture" + n), colour, f("BlendAlpha", 1.0), _POIYOMI_LAYS.get(whole(f("BlendType"), 0), "MIX"), glow=max(f("EmissionStrength"), 0.0),
                  cuts=min(max(whole(f("OverrideAlpha"), 0), 0), 6), clip=f("Tiled") < 0.5, uv=uv % 7, mirror=min(max(whole(f("SymmetryMode"), 0), 0), 2), turned=True, at=at, turn=-turn, size=size,
                  masks=[*([(mask, "RGBA"[min(max(whole(which, k), 0), 3)], False)] if mask else []), *_shared_mask(m, whole(m.floats.get(f"_Decal{k}GlobalMask"), 0))],
                  face=min(max(whole(m.floats.get(f"_Decal{k}FaceMask"), 0), 0), 2), hue=f("HueShift") % 1.0 if f("HueShiftEnabled") > 0.5 else 0.0)


def liltoons_layer(m: Material, n: str) -> dict | None:
    """lilToon's second or third colour ("2nd", "3rd"): repeated and moved as its main picture is, and then turned."""
    f = lambda name, otherwise=0.0: m.floats.get(f"_Main{n}Tex{name}", otherwise)   # noqa: E731
    uv = whole(f("_UVMode"), 0)
    if m.floats.get(f"_UseMain{n}Tex", 0.0) < 0.5 or uv not in (0, 1, 2, 3):
        return None
    picture, mask, turn = m.pictures.get(f"_Main{n}Tex"), m.pictures.get(f"_Main{n}BlendMask"), f("Angle")
    scale, offset = (picture["scale"], picture["offset"]) if picture else ([1.0, 1.0], [0.0, 0.0])
    x, y = offset[0] - 0.5, offset[1] - 0.5
    at = [x * math.cos(turn) - y * math.sin(turn) + 0.5, x * math.sin(turn) + y * math.cos(turn) + 0.5]
    colour, cuts = m.colours.get("_Color" + n, [1.0, 1.0, 1.0, 1.0]), min(max(whole(f("AlphaMode"), 0), 0), 4)
    return _layer(picture, colour, 1.0, _LILTOON_LAYS.get(whole(f("BlendMode"), 0), "MIX"), cuts=cuts, clip=f("IsDecal") > 0.5, uv=uv, mirror=int(f("ShouldCopy") > 0.5), at=at, turn=turn,
                  size=list(scale), masks=[(mask, "R", False)] if mask else [])


_STACK_LAYS = {1: "ADD", 2: "MULTIPLY", 18: "DIFFERENCE", 20: "SUBTRACT"}


def stacked(m: Material) -> list[dict]:
    """The layers of a shader that's made of them, each with a switch, a picture, a colour and an opacity of its own ("_Decal_1_Enabled", "_Decal_1_Texture"...): all
    its first ones, then its second, with what goes round the middle over what doesn't; and its decals over them all. They move, in Unity: here each is still."""
    out, often = [], lambda v: math.copysign(math.ceil(abs(v) - 0.01), v)   # (round the middle, a whole number of times: any other has a seam)   # noqa: E731
    for own in [n[:-8] for n, v in m.floats.items() if v > 0.5 and re.fullmatch(r"_[A-Za-z]+_[0-9]_Enabled", n)]:
        picture = m.pictures.get(own + "_Texture")
        if picture is None:
            continue
        f = lambda name, otherwise=0.0, own=own: m.floats.get(f"{own}_{name}", otherwise)   # noqa: E731
        (x, y, *_), (wide, high, *_), turn = m.colours.get(own + "_Position", [0.0, 0.0]), m.colours.get(own + "_Scale", [1.0, 1.0]), math.radians(f("Rotation"))
        polar, coil = own + "_PolarAngle_Multiply" in m.floats, own + "_SpiralCount" in m.floats
        spin = [often(f("PolarAngle_Multiply")), 0.0, f("PolarLength_Multiply", 1.0) / 9] if polar else [often(f("SpiralCount")), 4 / max(f("Size", 4.0), 0.01), 0.0] if coil else None
        size = [wide or 1.0, high or 1.0]
        layer = _layer(picture, m.colours.get(own + "_Color", [1.0] * 4), f("Opacity", 1.0), _STACK_LAYS.get(whole(f("Blend"), 0), "MIX"), turned=True, turn=-turn, size=size, round=spin,
                       at=_corner([0.5 + x, 0.5 + y], size, turn), clip=spin is None and f("IsRepeating") < 0.5)
        if layer:
            out.append((("decal" in own.lower(), own[-1], 1 if polar else 2 if coil else 0, own), layer))
    return [layer for _, layer in sorted(out, key=lambda one: one[0])][:12]


def _likeliest(m: Material) -> tuple[str, str]:
    """(the picture, and the colour, that are likeliest to be what a material looks like whose shader Hoard doesn't know: "" for none), by what they're called."""
    best = lambda names: min(names, key=lambda n: (not _ITS_OWN.search(n), len(n)), default="")   # noqa: E731
    if any(n in m.pictures for n in MAIN):
        return "", ""
    return (best([n for n in m.pictures if not _NOT_ITS_PICTURE.search(n)]),
            "" if any(n in m.colours for n in ("_Color", "_BaseColor", "_MainColor")) else best([n for n in m.colours if re.search("colou?r|tint", n, re.I) and not _NOT_ITS_COLOUR.search(n)]))


def needed(seen: dict) -> list[str]:
    """The GUIDs of the pictures a look needs."""
    return list(dict.fromkeys(guid for guid, _ in shown(seen)))


def shown(seen: dict) -> list[tuple[str, bool]]:
    """[(the GUID of a picture a look needs, whether it's numbers, not colours)]."""
    return list(dict.fromkeys([*((seen[k]["guid"], k in ("normal", "metal", "glow_mask")) for k in ("main", "normal", "emission", "metal", "glow_mask") if seen[k]),
                               *(p for c in (*seen["layers"], *seen["matcaps"]) for p in (*([(c["picture"]["guid"], False)] if c["picture"] else []),
                                                                                          *((mask["guid"], True) for mask, _, _ in c["masks"])))]))


def pictures(m: Material) -> list[str]:
    """The GUIDs of every picture it names, the ones its look needs first."""
    return list(dict.fromkeys([*needed(look(m)), *(p["guid"] for p in m.pictures.values())]))
