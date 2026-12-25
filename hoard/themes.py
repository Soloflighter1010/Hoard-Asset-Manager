"""The app's themes (Settings, Appearance): each a set of the pages' colours, dark and light, and the mode that picks
between them (Match my computer, Light, Dark). The pages are built on these colours by name (--cave, --gold and so
on), so a theme is just their values; the server puts the chosen one into each page as it serves it (no flash of
another theme first), and Settings swaps it in place.

Every theme keeps to the same promises as the default (tests/test_themes.py checks them): text 4.5:1 or more on its
backgrounds, the accent as text 4.5:1, text on the accent 4.5:1, and each store's colour 3:1 on the background and
far enough from the accent not to be taken for it. Standard library only.
"""
from __future__ import annotations

import datetime
import hashlib
import json
import math
import re

MODES = ("system", "light", "dark")
DEFAULT = "hoard"
# How the pages are laid out (Settings, Appearance, issue #159), apart from their colours: Standard, as Hoard has
# always looked; Treasure, big pictures in frames of their store's colour; Workbench, close-set lists and tables. The
# server marks the page with it (data-style), and web/looks.css lays it out.
STYLES = ("standard", "treasure", "workbench")
# The looks with shapes of their own as well as colours, and which (SHAPES): Neon Circuit's and Redline's cut corners,
# their tabs' capitals and their screens' faint lines (web/looks.css); Catacomb's drips and skulls, and Paws and Bows'
# lace, ears and paw prints (web/finery.css). The page is marked with the look (data-look) and its shapes (data-shape)
# only while one is shown.
SHAPED = {"neon": "cut", "redline": "cut", "catacomb": "drips", "paws": "paws"}
# The themes' groups, as Settings shows them (ui/ThemePicker.svelte): a tab each, in this order, so the themes aren't
# one long list. Every theme is in one (its "group").
GROUPS = (("classic", "Classic", "Hoard's own gold, true black for OLED screens, and the most contrast there can be."),
          ("nature", "Nature", "Fire, ice, crystal, moss and blossom."),
          ("neon", "Neon", "Cities after dark, in neon light."),
          ("opposites", "Opposites", "Goth and pink: gloom, drips and skulls, or cats, dogs and bows."),
          ("seasonal", "Seasonal", "The seasons of the year, each with its Seasonal Secrets."))

# What each colour is for: cave (the page), ledge (panels, tiles' ground), stone (hover), seam (lines), bone (text),
# dust (quieter text), gold (the accent: "yours" or "do this"), gold-ink (text on the accent), gold-text (the accent as
# text), warn (problems), then each store's colour, and the stand-in pictures' lightness and saturation.
KEYS = ("cave", "ledge", "stone", "seam", "bone", "dust", "gold", "gold-ink", "gold-text", "warn",
        "booth", "gumroad", "jinxxy", "payhip", "itch", "local", "ph-l", "ph-s")
STORES = ("booth", "gumroad", "jinxxy", "payhip", "itch", "local")

_STORES_DARK = {"booth": "#FF6259", "gumroad": "#FF8AD8", "jinxxy": "#56D1DC", "payhip": "#95A0FF", "itch": "#7ED67A", "local": "#E8C26A"}
_STORES_LIGHT = {"booth": "#D8332B", "gumroad": "#C8339A", "jinxxy": "#07808B", "payhip": "#5360D6", "itch": "#2B7F35", "local": "#8A6410"}
_BASE_DARK = {"warn": "#FF9F6B", "ph-l": "30%", "ph-s": "28%", **_STORES_DARK}
_BASE_LIGHT = {"warn": "#A34818", "ph-l": "82%", "ph-s": "30%", **_STORES_LIGHT}


def _mode(cave, ledge, stone, seam, bone, dust, gold, ink, gold_text, base, **more) -> dict:
    """One theme's colours in dark or light: the nine it picks, over the shared ones (warnings, the stores' colours)."""
    return {**base, "cave": cave, "ledge": ledge, "stone": stone, "seam": seam, "bone": bone, "dust": dust,
            "gold": gold, "gold-ink": ink, "gold-text": gold_text, **more}


def _theme(name, tag, mood, dark, light, dark_more=None, light_more=None, *, group="classic") -> dict:
    """A theme: its name, tag line and mood, the group Settings shows it in (GROUPS), and its colours in dark and in
    light."""
    return {"name": name, "tag": tag, "mood": mood, "group": group,
            "dark": _mode(*dark, _BASE_DARK, **(dark_more or {})), "light": _mode(*light, _BASE_LIGHT, **(light_more or {}))}


THEMES = {
    "hoard": _theme("Hoard", "", "The cave and its gold.",
                    ("#211C18", "#2B2520", "#372F28", "#4A4037", "#F4EDE3", "#B3A695", "#F0B429", "#2A1D00", "#F0B429"),
                    ("#EEECE8", "#FFFFFF", "#E3DFD8", "#D2CCC3", "#211C18", "#6B6157", "#B07A00", "#1F1500", "#7A5100")),
    "dragonfire": _theme("Dragonfire", "", "Embers and molten metal.",
                         ("#1A1210", "#261A16", "#33231D", "#4D342A", "#F7E9E1", "#C2A497", "#FF7A3D", "#2B0E00", "#FF8A52"),
                         ("#F3ECE8", "#FFFFFF", "#E8DDD7", "#D8C8BF", "#23140F", "#735D53", "#C2410C", "#FFFFFF", "#9A3412"),
                         {"booth": "#FF4F7E"}, {"booth": "#C81E4A"}, group="nature"),
    "frost": _theme("Frost Cave", "", "Ice and cold blue light.",
                    ("#11171F", "#19222D", "#222E3B", "#34475A", "#EAF2F8", "#9DB0C2", "#8AD4FF", "#05263A", "#8AD4FF"),
                    ("#EDF2F6", "#FFFFFF", "#DFE7EE", "#C9D5E0", "#13202C", "#566878", "#0B6FA4", "#FFFFFF", "#08557F"),
                    {"jinxxy": "#46E0C2"}, {"jinxxy": "#08806E"}, group="nature"),
    "geode": _theme("Geode", "", "Amethyst crystals.",
                    ("#16121E", "#211A2B", "#2C2338", "#433653", "#F1EBF8", "#B0A3C2", "#B98CFF", "#1E0A3D", "#C3A0FF"),
                    ("#F1EDF6", "#FFFFFF", "#E5DEEE", "#D3C9E0", "#1E1628", "#665A75", "#6D3FC4", "#FFFFFF", "#5B2FB0"),
                    {"payhip": "#7FA8FF"}, {"payhip": "#1F6BC9"}, group="nature"),
    "moss": _theme("Mossy Ruins", "", "An overgrown temple: green stone and jade.",
                   ("#121814", "#1A231D", "#233027", "#37483B", "#ECF2EC", "#A3B3A5", "#4ADE9A", "#052814", "#5FE3A5"),
                   ("#ECF1EB", "#FFFFFF", "#DDE6DC", "#C6D3C5", "#142018", "#56665A", "#1F7A4D", "#FFFFFF", "#186640"),
                   {"itch": "#C9E05A"}, {"itch": "#6B7F00"}, group="nature"),
    "synthwave": _theme("Synthwave", "", "A club at night: deep indigo and neon pink.",
                        ("#110E1D", "#1B1730", "#262043", "#3C3363", "#F3EEFF", "#A99FCC", "#FF4FD8", "#2B0026", "#FF6FE0"),
                        ("#F5F1FA", "#FFFFFF", "#E9E2F3", "#D6CBE8", "#1A1430", "#625880", "#B0158F", "#FFFFFF", "#960D79"),
                        {"gumroad": "#FF8F70"}, {"gumroad": "#C2512E"}, group="neon"),
    # (a city's neon after dark, of Hoard's own making: its look in shapes too, as SHAPED says)
    "neon": _theme("Neon Circuit", "", "A city after dark: electric yellow on black, cyan lines and cut corners.",
                   ("#0B0D12", "#141821", "#1E2430", "#2B4650", "#EDF6F7", "#8FA9B0", "#F2E600", "#141400", "#F5EA3C"),
                   ("#F6F2CC", "#FFFDEB", "#ECE6B6", "#CFC78E", "#14140F", "#5C5836", "#00707A", "#FFFFFF", "#005F68"),
                   {"local": "#D6DEE6", "warn": "#FF7A6B"}, {"jinxxy": "#A63AB5"}, group="neon"),
    # (red type and lines on blue-black, cyan for what you can press: Neon Circuit's shapes, in colours of its own.
    # Hoard's own palette, as the other themes are; jinxxy and payhip moved where theirs met the accent)
    "redline": _theme("Redline", "", "A city on the night shift: red type and lines on blue-black, cyan for what you can press, and cut corners.",
                      ("#0A0E14", "#111821", "#19232E", "#6B2B2E", "#FF6F61", "#D9776E", "#2FE0F2", "#00191D", "#5CE6F5"),
                      ("#EDF0F5", "#FFFFFF", "#DFE5EE", "#E0A9A5", "#5A0E14", "#7A3A3F", "#0B5FCB", "#FFFFFF", "#0A52AE"),
                      {"jinxxy": "#D98CFF", "warn": "#FFC24D"}, {"payhip": "#7446C9"}, group="neon"),
    # (each the other's opposite, with art of their own as well as colours, all of it Hoard's own: web/finery.css)
    "catacomb": _theme("Catacomb", "Goth", "Black lines that drip like run eyeliner, cold greys, a hollow skull and the rain. It isn't a phase.",
                       ("#1B191F", "#0D0C10", "#28252E", "#47434F", "#DAD7DE", "#A29DAA", "#C23C58", "#FFFFFF", "#E57F90"),
                       ("#DAD8DD", "#FCFBFD", "#C9C6CE", "#A19CA9", "#121014", "#4A4651", "#6E1A2C", "#FFFFFF", "#6E1A2C"),
                       {"booth": "#E88B52", "gumroad": "#D690C8", "jinxxy": "#6FB4BC", "payhip": "#929AD6", "itch": "#86B583", "local": "#C2BBAC",
                        "warn": "#E8A27C", "ph-l": "22%", "ph-s": "8%"},
                       {"booth": "#9C4310", "gumroad": "#8E3A7A", "jinxxy": "#2A666D", "payhip": "#4A529E", "itch": "#356339", "local": "#6B5A33",
                        "warn": "#7E3A17", "ph-l": "78%", "ph-s": "7%"}, group="opposites"),
    "paws": _theme("Paws and Bows", "Pink", "Pink on pink on pink, with lace, ribbons, cats and dogs.",
                   ("#2B0A1D", "#3D122B", "#521B3B", "#84305F", "#FFEAF5", "#E8AECB", "#FF62B0", "#3A001C", "#FF8FC7"),
                   ("#FFE1EF", "#FFFCFE", "#FFCDE3", "#FFA9CF", "#45082A", "#8A2F60", "#D3126F", "#FFFFFF", "#B30B5B"),
                   {"booth": "#FFA24F", "gumroad": "#D3A6FF", "payhip": "#7FB4FF", "ph-l": "38%", "ph-s": "42%"},
                   {"booth": "#B34600", "gumroad": "#7E3FC2", "payhip": "#2F62C9", "warn": "#8F3A0C", "ph-l": "87%", "ph-s": "42%"}, group="opposites"),
    "sakura": _theme("Sakura", "", "Cherry blossom.",
                     ("#1D1418", "#291C22", "#35252C", "#4E3741", "#F9EDF1", "#C3A5B0", "#FF8FB5", "#3A0718", "#FF9FC0"),
                     ("#FAF0F3", "#FFFFFF", "#F0E1E7", "#E2CCD5", "#2A1820", "#7A5A66", "#B4245A", "#FFFFFF", "#9C1D4C"),
                     {"gumroad": "#D98BFF"}, {"gumroad": "#9B2FC2"}, group="nature"),
    "midnight": _theme("Midnight & Paper", "OLED", "True black (it saves battery on OLED screens), and white paper by day.",
                       ("#000000", "#0D0D0D", "#1A1A1A", "#2E2E2E", "#F2F2F2", "#A0A0A0", "#F0B429", "#1F1500", "#F0B429"),
                       ("#FFFFFF", "#FFFFFF", "#F2F2F2", "#DADADA", "#111111", "#5E5E5E", "#8A5A00", "#FFFFFF", "#7A4F00"),
                       {"ph-l": "24%"}),
    "contrast": _theme("High contrast", "Accessibility", "As much contrast as there can be, with lines around everything.",
                       ("#000000", "#000000", "#1F1F1F", "#FFFFFF", "#FFFFFF", "#E0E0E0", "#FFD000", "#000000", "#FFD000"),
                       ("#FFFFFF", "#FFFFFF", "#EAEAEA", "#000000", "#000000", "#2B2B2B", "#7A4F00", "#FFFFFF", "#6B4400"),
                       {"booth": "#FF7A70", "gumroad": "#FF9EE0", "jinxxy": "#6FE6F0", "payhip": "#AEB6FF", "itch": "#94EC90",
                        "local": "#FFFFFF", "warn": "#FFB38A"},
                       {"booth": "#B01E17", "gumroad": "#A11F7A", "jinxxy": "#006670", "payhip": "#3A46B8", "itch": "#1E6428",
                        "local": "#000000", "warn": "#9A3F0C"}),
    "spooky": _theme("Spooky Hoard", "Seasonal", "Pumpkin orange on a dusk purple, for Halloween: Fall Hoard the rest of the year.",
                     ("#140F1C", "#1F1729", "#2A2037", "#43345A", "#F5EEDF", "#B5A8C4", "#FF8A1F", "#2B1300", "#FF9A3C"),
                     ("#F4EFE6", "#FFFDF8", "#E9E1D2", "#D6CAB4", "#241A2E", "#6B5E75", "#B5520A", "#FFFFFF", "#9A4508"),
                     {"booth": "#FF4F7A"}, {"booth": "#C41E50"}, group="seasonal"),
    "winter": _theme("Winter Hoard", "Seasonal", "Snow and night skies, with holly red.",   # (issue #191)
                     ("#0F161D", "#17212B", "#202C38", "#33465A", "#F2F7FA", "#A9B8C6", "#FF6F7E", "#2E0008", "#FF8794"),
                     ("#EEF3F6", "#FFFFFF", "#E0E8EE", "#C8D4DE", "#13202B", "#566573", "#B3243A", "#FFFFFF", "#9E1D31"),
                     {"booth": "#FFA552", "gumroad": "#D9A0FF"}, {"booth": "#A85300", "gumroad": "#8A3FC4"}, group="seasonal"),
    "spring": _theme("Spring Hoard", "Seasonal", "New leaves and daffodils.",   # (issue #441)
                     ("#131A14", "#1B241C", "#243026", "#384A3A", "#F0F6EE", "#A6B8A6", "#F5D85A", "#2A2200", "#F5D85A"),
                     ("#F0F5EE", "#FFFFFF", "#E1EADF", "#C9D7C6", "#15201A", "#56685A", "#8A6F00", "#FFFFFF", "#6B5600"), group="seasonal"),
    "summer": _theme("Summer Hoard", "Seasonal", "A deep blue sea under a coral sun.",   # (issue #441)
                     ("#0D1820", "#13222C", "#1B2E3A", "#2C4555", "#EEF6FA", "#9DB4C2", "#FF8A65", "#2E0D00", "#FF9A7A"),
                     ("#EDF4F7", "#FFFFFF", "#DCE8EE", "#C3D5DF", "#0F202B", "#536877", "#B83E1F", "#FFFFFF", "#9E3518"),
                     {"booth": "#FF5C9A"}, {"booth": "#C21E6A"}, group="seasonal"),
}
# Spooky Hoard is Fall Hoard until October (issue #441): one choice in Settings, "spooky" as before, that shows autumn
# leaves (these colours) the rest of the year and turns Spooky for Halloween in October. Kept out of THEMES, so it
# isn't a choice of its own; it keeps the same promises (tests/test_themes.py checks it with the rest).
FALL = _theme("Fall Hoard", "Seasonal", "Autumn leaves, until October: then Spooky Hoard, for Halloween.",
              ("#17150F", "#211E16", "#2C281E", "#443D2E", "#F5EFE3", "#B9AE98", "#EE6A3A", "#2A0B00", "#F27D50"),
              ("#F4F0E6", "#FFFDF8", "#E8E2D3", "#D5CCB7", "#231D12", "#6C6350", "#B23C12", "#FFFFFF", "#9A3410"),
              {"booth": "#FF5C93"}, {"booth": "#C21E5C"}, group="seasonal")

# The mascot's own touches in each theme (issue #635: a look per theme), over what it takes from the theme's colours
# (web/mascot.css's --mascot-*): Neon Circuit's in a neon sign's cyan outline, Redline's in red, High contrast's in white;
# cheeks, its sparkle, its hats' and headlamp's colours to suit the rest. Decoration, beside text that says the same, so
# the promises above (about text and the stores' colours) aren't asked of them. A colour a theme leaves out is Hoard's.
MASCOT = {
    "dragonfire": {"dark": {"mascot-cheek": "#FF7A3D", "mascot-spark": "#FFE2B8", "mascot-lamp": "#FFC27A"},
                   "light": {"mascot-cheek": "#E2552A"}},
    "frost": {"dark": {"mascot-cheek": "#8ED3FF", "mascot-spark": "#E8F8FF", "mascot-lamp": "#D6F3FF"},
              "light": {"mascot-cheek": "#5DB5EA"}},
    "geode": {"dark": {"mascot-cheek": "#D58CFF", "mascot-spark": "#F4E8FF"}, "light": {"mascot-cheek": "#B565E8"}},
    "moss": {"dark": {"mascot-cheek": "#F2A27A", "mascot-spark": "#EAF6D8"}, "light": {"mascot-cheek": "#E08A62"}},
    "synthwave": {"dark": {"mascot-cheek": "#B30C8F", "mascot-spark": "#FFE3FA", "mascot-party": "#5CF2FF"},
                  "light": {"mascot-cheek": "#D62AAE"}},
    "neon": {"dark": {"mascot-line": "#00E5FF", "mascot-cheek": "#FF3FA4", "mascot-spark": "#F5FFC2"},
             "light": {"mascot-line-light": "#005F68", "mascot-cheek": "#E0218A"}},
    "redline": {"dark": {"mascot-line": "#FF4A3D", "mascot-cheek": "#FF1F4B"},
                "light": {"mascot-line-light": "#5A0E14", "mascot-cheek": "#E0414F"}},
    "catacomb": {"dark": {"mascot-body": "#A8A3B0", "mascot-line": "#050406", "mascot-face": "#131116", "mascot-cheek": "#6F6878", "mascot-spark": "#DAD7DE"},
                 "light": {"mascot-body-light": "#A8A3B0", "mascot-line-light": "#121014", "mascot-face-light": "#131116", "mascot-cheek": "#6F6878"}},
    "paws": {"dark": {"mascot-body": "#FF9ED0", "mascot-line": "#5A0F38", "mascot-face": "#4A0A2C", "mascot-cheek": "#FF2F8E", "mascot-spark": "#FFFFFF"},
             "light": {"mascot-body-light": "#FF9ED0", "mascot-line-light": "#7A1450", "mascot-face-light": "#4A0A2C", "mascot-cheek": "#E3207B"}},
    "sakura": {"dark": {"mascot-cheek": "#FF5C8A", "mascot-spark": "#FFE8F0", "mascot-flower": "#FFB7CF"},
               "light": {"mascot-cheek": "#F04C82", "mascot-flower": "#FF8FB5"}},
    "contrast": {"dark": {"mascot-line": "#FFFFFF"}, "light": {"mascot-line-light": "#000000", "mascot-face-light": "#000000"}},
    "spooky": {"dark": {"mascot-cheek": "#FF4F7A", "mascot-spark": "#FFE6C2", "mascot-lamp": "#C6FF7A"},
               "light": {"mascot-cheek": "#D83A63"}},
    "fall": {"dark": {"mascot-cheek": "#FF8A5C", "mascot-spark": "#FFF0D6"}, "light": {"mascot-cheek": "#E06A3A"}},
    "winter": {"dark": {"mascot-cheek": "#FFB3C0", "mascot-spark": "#FFFFFF", "mascot-limb": "#FFFFFF", "mascot-hat": "#C8102E"},
               "light": {"mascot-cheek": "#E8798C", "mascot-hat": "#B3243A"}},
    "spring": {"dark": {"mascot-cheek": "#FF9EC7", "mascot-flower": "#FFFFFF", "mascot-flower-heart": "#F5D85A"},
               "light": {"mascot-cheek": "#F07AAE", "mascot-flower": "#FFFFFF"}},
    "summer": {"dark": {"mascot-cheek": "#FF5C9A", "mascot-straw": "#F6DFA4", "mascot-hat": "#3FA7D6"},
               "light": {"mascot-cheek": "#E8457F", "mascot-hat": "#1F7FAF"}},
}
for _key, _mascot in MASCOT.items():
    (FALL if _key == "fall" else THEMES[_key])["mascot"] = _mascot

# Each kind of file's colour (the kinds downloads.js's kindOfFile names), for the charts that set them apart: Disk
# space's What takes up space, by file type (issue #447). The same in every theme, in the mode shown. Ten hues on two
# lightness rings, and one grey for Documents and Other files, chosen so that every two of them differ by at least 15
# (OKLab ΔE × 100) in both modes: no more than ten hues can be, and any two kinds can sit side by side, as the bars
# are ranked by size. Some still look alike with colour blindness, so a chart names every bar beside it, and its
# figures are in a table too (ui/kit/README.md).
KINDS = ("unitypackage", "substance", "pawpaint", "blender", "model", "layered", "picture", "archive", "audio",
         "video", "document", "other")
KIND_COLOURS = {
    "dark": {"unitypackage": "#15A8F8", "substance": "#B53C80", "pawpaint": "#BC7EEF", "blender": "#E88008",
             "model": "#AF5408", "layered": "#7C56C8", "picture": "#38BB61", "archive": "#47840A", "audio": "#F16A93",
             "video": "#057CA6", "document": "#9A928A", "other": "#9A928A"},
    "light": {"unitypackage": "#09ABFE", "substance": "#AB3377", "pawpaint": "#BF81F2", "blender": "#EB8312",
              "model": "#A34D00", "layered": "#734DBE", "picture": "#3CBE65", "archive": "#407A01", "audio": "#F56D96",
              "video": "#01739A", "document": "#8C857D", "other": "#8C857D"}}

# Store colours easier to tell apart with colour blindness (Okabe and Ito's palette), as Settings offers them: the
# same in every theme, for the mode shown.
COLOURBLIND = {"dark": {"booth": "#E69F00", "gumroad": "#CC79A7", "jinxxy": "#56B4E9", "payhip": "#F0E442", "itch": "#2BB58C", "local": "#D8D8D8"},
               "light": {"booth": "#A86A00", "gumroad": "#A84D86", "jinxxy": "#1F72AE", "payhip": "#7D7300", "itch": "#00775A", "local": "#5E5E5E"}}


def theme_id(value, mine: dict | None = None) -> str:
    """The theme a setting names (one of Hoard's, or one of your own that's kept: mine, as mine() gives them), or the
    default theme for anything that isn't one."""
    return value if isinstance(value, str) and (value in THEMES or value in (mine or {})) else DEFAULT


def look_id(theme, day: datetime.date | None = None, *, mine: dict | None = None) -> str:
    """Which colours a theme shows on a day (today's, unless given): Spooky Hoard's are Fall Hoard's outside October
    (issue #441), and every other theme's are its own. Seasonal Secrets go by it too (shared.js)."""
    theme = theme_id(theme, mine)
    return "fall" if theme == "spooky" and (day or datetime.date.today()).month != 10 else theme


def look(theme, day: datetime.date | None = None, *, mine: dict | None = None) -> dict:
    """A theme's colours, name and mood on a day (look_id): one of your own's as Hoard's own are shaped."""
    key = look_id(theme, day, mine=mine)
    return FALL if key == "fall" else THEMES[key] if key in THEMES else _as_choice(mine[key])


def shaped(theme, day: datetime.date | None = None, *, mine: dict | None = None) -> bool:
    """Whether a theme has shapes of its own (SHAPED), or is one of your own made with them."""
    return bool(shape(theme, day, mine=mine))


def shape(theme, day: datetime.date | None = None, *, mine: dict | None = None) -> str:
    """Which shapes a theme has (SHAPES), as the page is marked with them (data-shape: looks.css, finery.css), one of
    your own's as its file says; "" for corners rounded as ever."""
    key = look_id(theme, day, mine=mine)
    own = SHAPED.get(key) or ((mine or {}).get(key) or {}).get("shapes") or ""
    return "" if own == "rounded" else own


def mode_id(value) -> str:
    """Dark, light or system, as a setting says; system for anything else."""
    return value if isinstance(value, str) and value in MODES else "system"


def style_id(value) -> str:
    """The look a setting names (standard and the others in STYLES); standard for anything else."""
    return value if isinstance(value, str) and value in STYLES else "standard"


def _block(selector: str, values: dict, scheme: str | None = None) -> str:
    """One CSS rule setting each value as a custom property, with its colour scheme when it has one."""
    body = "; ".join(f"--{k}: {v}" for k, v in values.items())
    return f"{selector} {{ {body}{'; color-scheme: ' + scheme if scheme else ''}; }}"


def _mascot(t: dict, mode: str) -> dict:
    """The mascot's own colours in a theme's dark or light (MASCOT): one it gives only in the other mode is reset here
    (initial: Hoard's own), so Match my computer's light never keeps the dark one's."""
    m = t.get("mascot", {})
    return {**{k: "initial" for side in m.values() for k in side}, **m.get(mode, {})}


def _mode_css(t: dict, mode: str) -> list[str]:
    """The rules for one theme in dark or light: its colours, the mascot's own (MASCOT) and the kinds of file's
    (--kind-unitypackage...), and the colour-blind colours over them when chosen."""
    return [_block(":root", {**{k: t[mode][k] for k in KEYS}, **_mascot(t, mode),
                             **{"kind-" + k: v for k, v in KIND_COLOURS[mode].items()}}, mode),
            _block(':root[data-colours="colourblind"]', COLOURBLIND[mode])]


def css(theme: str, mode: str, day: datetime.date | None = None, *, mine: dict | None = None) -> str:
    """The chosen theme's colours for a page, after its own (which are Hoard's, following the computer): the same
    selectors, so these win by coming later. Match my computer keeps both modes; Light or Dark only the one. A
    seasonal theme's are the day's (look). One of your own's are the colours read() checked: nothing else from its
    file is in what this writes."""
    t, mode = look(theme, day, mine=mine), mode_id(mode)
    if mode != "system":
        return "\n".join(_mode_css(t, mode))
    return "\n".join(_mode_css(t, "dark") + ["@media (prefers-color-scheme: light) {"] + _mode_css(t, "light") + ["}"])


# A theme's colours that Settings' small pictures of it are drawn in (ui/ThemePicker.svelte): the page, its panels,
# lines, text, accent and the stores' colours.
PREVIEW = ("cave", "ledge", "stone", "seam", "bone", "dust", "gold", "gold-ink", "gold-text", *STORES)


def choices(day: datetime.date | None = None, *, mine: dict | None = None) -> list[dict]:
    """The themes as Settings shows them: name, a word about it, its group (GROUPS), whether it has shapes of its own,
    and the colours of a small picture of it in each mode (PREVIEW), each as it looks on the day (Spooky Hoard is Fall
    Hoard outside October); then your own (mine), marked as yours, in the group Yours."""
    return [{"id": k, "name": t["name"], "tag": t["tag"], "mood": t["mood"], "group": t["group"],
             "shaped": shaped(k, day, mine=mine), "shape": shape(k, day, mine=mine), **({"mine": True} if t.get("mine") else {}),
             **{mode: {c: t[mode][c] for c in PREVIEW} for mode in ("dark", "light")}}
            for k, t in ((k, look(k, day, mine=mine)) for k in (*THEMES, *(mine or {})))]


def groups(mine: dict | None = None) -> list[dict]:
    """The themes' groups, as Settings shows them: a tab each (GROUPS), and Yours after them once you have a theme of
    your own."""
    return [{"id": k, "name": name, "about": about} for k, name, about in GROUPS + ((GROUP_MINE,) if mine else ())]


# ---- Your own themes: made on Hoard's website (site/theme-builder.html) or by hand, and imported in Settings,
# Appearance. A theme file is JSON (FORMAT, below, and docs/DATA-FORMATS.md) holding a name, a line about it and the
# colours above in dark and light, and nothing else: no script, no address, no font file, no picture. Every value is
# checked here before it's kept, and again each time it's read back, so a file made by hand, or a settings file
# changed by hand, can only ever give the pages a colour (#RRGGBB) or a percentage: what the pages are given is built
# from those alone, never from the file's own text. Its names (the theme's name, its line and who made it) are shown
# as text, never as markup.
FORMAT = "hoard-theme"   # a theme file's "format"
VERSION = 1   # the newest version of the format this Hoard reads
EXTENSION = ".hoardtheme"   # what the website's theme builder, and Export in Settings, name a theme file
MINE = "my-"   # the start of every one of your own themes' ids: none of Hoard's own starts so
MAX_MINE = 40   # how many of your own Hoard keeps
MAX_FILE = 64 * 1024   # the most a theme file can be (one is about 2 KB)
NAME_LENGTH, MOOD_LENGTH, AUTHOR_LENGTH = 40, 160, 60
# The nine a theme picks in each mode (as _mode's are), and what it may pick besides: warnings, the stores' colours
# and the stand-in pictures' lightness and saturation; Hoard's own fill in any of those it leaves out.
PICKED = ("cave", "ledge", "stone", "seam", "bone", "dust", "gold", "gold-ink", "gold-text")
EXTRAS = ("warn", *STORES, "ph-l", "ph-s")
PERCENTS = ("ph-l", "ph-s")
# What a theme's shapes can be (SHAPED), on your own theme too: rounded, as most; cut, Neon Circuit's and Redline's
# corners; drips, Catacomb's; paws, Paws and Bows'.
SHAPES = ("rounded", "cut", "drips", "paws")
_HEX = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})")
_PERCENT = re.compile(r"(\d{1,3})%?")
_UNPRINTABLE = re.compile(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]")
GROUP_MINE = ("mine", "Yours", "Themes you made or imported: on Hoard's website, in its theme builder.")


class ThemeError(ValueError):
    """A theme file Hoard can't use, with what's wrong in words for Settings to show."""


def _colour(value, what: str) -> str:
    """A colour as #RRGGBB in capitals (from #rrggbb or #rgb), or ThemeError naming what it was for."""
    if isinstance(value, str) and _HEX.fullmatch(value.strip()):
        h = value.strip()[1:]
        return "#" + (h if len(h) == 6 else "".join(c * 2 for c in h)).upper()
    raise ThemeError(f"{what} needs to be a colour such as #F0B429.")


def _percent(value, what: str) -> str:
    """A percentage from 0 to 100, as "30%" (from 30, "30" or "30%"), or ThemeError naming what it was for."""
    if isinstance(value, bool):
        raise ThemeError(f"{what} needs to be a percentage from 0 to 100.")
    if isinstance(value, (int, float)) and math.isfinite(value) and value == int(value):   # (JSON's Infinity isn't one)
        value = str(int(value))
    m = _PERCENT.fullmatch(value.strip()) if isinstance(value, str) else None
    if not m or int(m.group(1)) > 100:
        raise ThemeError(f"{what} needs to be a percentage from 0 to 100.")
    return f"{int(m.group(1))}%"


def _words(value, length: int, what: str, needed: bool = False) -> str:
    """A line of text from a theme file: one line, without the characters that don't show, at most length long."""
    if value is None and not needed:
        return ""
    if not isinstance(value, str):
        raise ThemeError(f"The theme's {what} needs to be text.")
    text = re.sub(r" +", " ", _UNPRINTABLE.sub("", re.sub(r"\s+", " ", value))).strip()[:length].strip()
    if needed and not text:
        raise ThemeError(f"The theme needs a {what}.")
    return text


def _mode_colours(given, mode: str) -> tuple[dict, list[str]]:
    """One mode's colours from a theme file, checked, over Hoard's own for what it leaves out; and the names it had
    that Hoard doesn't know (left out)."""
    name = "Dark" if mode == "dark" else "Light"
    if not isinstance(given, dict):
        raise ThemeError(f"The theme needs its {name.lower()} colours.")
    out = dict(_BASE_DARK if mode == "dark" else _BASE_LIGHT)
    for k in PICKED:
        if k not in given:
            raise ThemeError(f"{name}: the theme needs a colour for {k}.")
    for k, v in given.items():
        if k in PERCENTS:
            out[k] = _percent(v, f"{name} {k}")
        elif k in PICKED or k in EXTRAS:
            out[k] = _colour(v, f"{name} {k}")
    return out, sorted(str(k)[:40] for k in given if k not in PICKED and k not in EXTRAS)


def read(text) -> tuple[dict, list[str]]:
    """A theme from a theme file's text (or the dict it holds), checked: {"name", "mood", "author", "shapes", "dark",
    "light"}, every colour as #RRGGBB, and the names in it Hoard doesn't know (left out). ThemeError says what's wrong
    with one Hoard can't use."""
    if isinstance(text, (str, bytes)):
        if len(text) > MAX_FILE:
            raise ThemeError("That's too large to be a theme. A theme file is a few kilobytes.")
        try:
            given = json.loads(text)
        except (ValueError, RecursionError):
            raise ThemeError("That isn't a theme file. Make one with the theme builder on Hoard's website.") from None
    else:
        given = text
    if not isinstance(given, dict) or given.get("format") != FORMAT:
        raise ThemeError("That isn't a theme file. Make one with the theme builder on Hoard's website.")
    version = given.get("version", 1)
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ThemeError("That theme file's version isn't one Hoard knows.")
    if version > VERSION:
        raise ThemeError("That theme was made for a newer Hoard. Update Hoard, then import it again.")
    shapes = given.get("shapes", "rounded")
    if shapes not in SHAPES:
        raise ThemeError("The theme's shapes need to be rounded, cut, drips or paws.")
    dark, unknown_dark = _mode_colours(given.get("dark"), "dark")
    light, unknown_light = _mode_colours(given.get("light"), "light")
    theme = {"name": _words(given.get("name"), NAME_LENGTH, "name", needed=True),
             "mood": _words(given.get("mood"), MOOD_LENGTH, "line about it"),
             "author": _words(given.get("author"), AUTHOR_LENGTH, "maker's name"),
             "shapes": shapes, "dark": dark, "light": light}
    return theme, sorted(set(unknown_dark + unknown_light))


def file_text(theme: dict) -> str:
    """A theme as a theme file, as the website's theme builder writes one: what Export in Settings saves. Hoard's own
    themes too, so one can be the start of your own."""
    out = {"format": FORMAT, "version": VERSION, "name": theme["name"], "mood": theme.get("mood", "")}
    if theme.get("author"):
        out["author"] = theme["author"]
    out["shapes"] = theme.get("shapes", "rounded")
    for mode in ("dark", "light"):
        out[mode] = {k: theme[mode][k] for k in KEYS}
    return json.dumps(out, indent=2, ensure_ascii=False) + "\n"


def mine_id(name: str, taken=()) -> str:
    """The id one of your own themes is kept by: my- and its name in letters and numbers (my-lagoon). taken: the ones
    you have ({id: theme}). A theme with the same name as one of yours takes its place, so a theme made again in the
    builder and imported again is updated, not added twice; one with another name never does, though its letters and
    numbers are the same ("さくら 2" and "うみ 2")."""
    same = next((k for k, t in dict(taken or {}).items() if t.get("name", "").casefold() == name.casefold()), None)
    if same:
        return same
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:32].strip("-")
    mark = hashlib.sha256(name.encode("utf-8")).hexdigest()[:8]
    if not slug:   # (a name in letters these leave out: Japanese, say)
        slug = "theme-" + mark
    return MINE + (f"{slug[:31]}-{mark}" if MINE + slug in (taken or {}) else slug)


def mine(given) -> dict:
    """Your own themes, as they're kept in the settings ({id: theme}), each checked again as it's read back: one
    that's no longer a theme (the settings file changed by hand) is left out, as is one beyond MAX_MINE."""
    out = {}
    for key, value in (given.items() if isinstance(given, dict) else ()):
        if len(out) >= MAX_MINE or not isinstance(key, str) or not re.fullmatch(MINE + r"[a-z0-9-]{1,40}", key):
            continue
        try:
            theme, _ = read({**value, "format": FORMAT} if isinstance(value, dict) else value)
        except ThemeError:
            continue
        out[key] = theme
    return out


def _as_choice(t: dict) -> dict:
    """One of your own themes, shaped as Hoard's own are (_theme's): in the group Yours, its maker in its line."""
    mood = t["mood"] + (" " if t["mood"] else "") + (f"Made by {t['author']}." if t.get("author") else "")
    return {"name": t["name"], "tag": "", "mood": mood.strip(), "group": GROUP_MINE[0], "dark": t["dark"],
            "light": t["light"], "mine": True, "shapes": t.get("shapes", "rounded")}


# ---- Checking a theme as the tests check Hoard's own (tests/test_themes.py), for your own: what may be hard to read.
# Each is a warning, not a refusal (it's your theme), shown when it's imported; the theme builder shows the same.
READABLE = (("bone", ("cave", "ledge", "stone"), 4.5), ("dust", ("cave", "ledge"), 4.5),
            ("gold-text", ("cave", "ledge"), 4.5), ("warn", ("cave", "ledge"), 4.5), ("gold-ink", ("gold",), 4.5),
            ("gold", ("cave", "ledge"), 3))


def _rgb(h: str) -> list[int]:
    """A #RRGGBB colour's red, green and blue."""
    n = int(h[1:], 16)
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255]


def contrast(a: str, b: str) -> float:
    """WCAG's contrast ratio of two #RRGGBB colours."""
    def lum(h):   # (how bright a colour looks: WCAG's relative luminance)
        c = [v / 255 for v in _rgb(h)]
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    x, y = lum(a), lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def distance(a: str, b: str) -> float:
    """How far apart two colours look (CIE76: under about 20, easily taken for each other)."""
    def lab(h):   # (a colour in CIELAB, where distance is how different two look)
        r, g, b = [(v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in _rgb(h)]
        f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116  # noqa: E731
        x, y, z = (f((r * .4124 + g * .3576 + b * .1805) / .95047), f(r * .2126 + g * .7152 + b * .0722),
                   f((r * .0193 + g * .1192 + b * .9505) / 1.08883))
        return 116 * y - 16, 500 * (x - y), 200 * (y - z)
    return math.dist(lab(a), lab(b))


def problems(theme: dict) -> list[dict]:
    """What may be hard to read or tell apart in a theme, in either mode: each {"mode", "colour", "on", "ratio",
    "needs"} (a pair under its contrast), or {"mode", "colour", "like": "gold"} (a store's colour taken for the
    accent). Hoard's own themes have none (tests/test_themes.py)."""
    out = []
    for mode in ("dark", "light"):
        c = theme[mode]
        for fg, grounds, needs in READABLE:
            for ground in grounds:
                ratio = contrast(c[fg], c[ground])
                if ratio < needs:
                    out.append({"mode": mode, "colour": fg, "on": ground, "ratio": round(ratio, 2), "needs": needs})
        for s in STORES:
            ratio = contrast(c[s], c["cave"])
            if ratio < 3:
                out.append({"mode": mode, "colour": s, "on": "cave", "ratio": round(ratio, 2), "needs": 3})
            if s != "local" and distance(c[s], c["gold"]) < 20:
                out.append({"mode": mode, "colour": s, "like": "gold"})
    return out


def as_file(theme_key: str, mine: dict | None = None) -> dict:
    """A theme to save as a file (file_text): one of your own, or one of Hoard's (Spooky Hoard as it is in October),
    with its shapes. KeyError for one that's neither."""
    if theme_key in (mine or {}):
        return mine[theme_key]
    t = THEMES[theme_key]
    return {"name": t["name"], "mood": t["mood"], "shapes": SHAPED.get(theme_key, "rounded"),
            "dark": t["dark"], "light": t["light"]}


def themes_dir():
    """Where Export in Settings saves themes: a folder in Documents, beside Hoard's backups."""
    from .paths import documents_dir
    return documents_dir() / "Hoard themes"


def save_file(theme: dict, folder=None):
    """Save a theme as a theme file named for it (never over another file) and return where it went."""
    from .safety import safe_name, write_file_safely
    folder = folder or themes_dir()
    folder.mkdir(parents=True, exist_ok=True)
    # (a name Windows keeps for itself too: "CON", "NUL")
    stem = safe_name(re.sub(r'[\\/:*?"<>|.\x00-\x1f]+', " ", theme["name"]).strip()[:NAME_LENGTH] or "Theme", NAME_LENGTH + 5)
    path, n = folder / f"{stem}{EXTENSION}", 2
    while path.exists():
        path, n = folder / f"{stem} ({n}){EXTENSION}", n + 1
    write_file_safely(path, file_text(theme))
    return path
