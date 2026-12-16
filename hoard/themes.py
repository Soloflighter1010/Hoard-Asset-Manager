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

MODES = ("system", "light", "dark")
DEFAULT = "hoard"
# How the pages are laid out (Settings, Appearance, issue #159), apart from their colours: Standard, as Hoard has
# always looked; Treasure, big pictures in frames of their store's colour; Workbench, close-set lists and tables. The
# server marks the page with it (data-style), and web/looks.css lays it out.
STYLES = ("standard", "treasure", "workbench")
# The looks with shapes of their own as well as colours (web/looks.css, [data-look]): Neon Circuit's and Redline's
# cut corners, their tabs' capitals and their screens' faint lines. The page is marked with one (data-look) only
# while it's shown.
SHAPED = frozenset({"neon", "redline"})
# The themes' groups, as Settings shows them (ui/ThemePicker.svelte): a tab each, in this order, so the themes aren't
# one long list. Every theme is in one (its "group").
GROUPS = (("classic", "Classic", "Hoard's own gold, true black for OLED screens, and the most contrast there can be."),
          ("nature", "Nature", "Fire, ice, crystal, moss and blossom."),
          ("neon", "Neon", "Cities after dark, in neon light."),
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


def theme_id(value) -> str:
    """The theme a setting names, or the default theme for anything that isn't one."""
    return value if isinstance(value, str) and value in THEMES else DEFAULT


def look_id(theme, day: datetime.date | None = None) -> str:
    """Which colours a theme shows on a day (today's, unless given): Spooky Hoard's are Fall Hoard's outside October
    (issue #441), and every other theme's are its own. Seasonal Secrets go by it too (shared.js)."""
    theme = theme_id(theme)
    return "fall" if theme == "spooky" and (day or datetime.date.today()).month != 10 else theme


def look(theme, day: datetime.date | None = None) -> dict:
    """A theme's colours, name and mood on a day (look_id)."""
    key = look_id(theme, day)
    return FALL if key == "fall" else THEMES[key]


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


def _mode_css(t: dict, mode: str) -> list[str]:
    """The rules for one theme in dark or light: its colours and the kinds of file's (--kind-unitypackage...), and
    the colour-blind colours over them when chosen."""
    return [_block(":root", {**{k: t[mode][k] for k in KEYS}, **{"kind-" + k: v for k, v in KIND_COLOURS[mode].items()}}, mode),
            _block(':root[data-colours="colourblind"]', COLOURBLIND[mode])]


def css(theme: str, mode: str, day: datetime.date | None = None) -> str:
    """The chosen theme's colours for a page, after its own (which are Hoard's, following the computer): the same
    selectors, so these win by coming later. Match my computer keeps both modes; Light or Dark only the one. A
    seasonal theme's are the day's (look)."""
    t, mode = look(theme, day), mode_id(mode)
    if mode != "system":
        return "\n".join(_mode_css(t, mode))
    return "\n".join(_mode_css(t, "dark") + ["@media (prefers-color-scheme: light) {"] + _mode_css(t, "light") + ["}"])


# A theme's colours that Settings' small pictures of it are drawn in (ui/ThemePicker.svelte): the page, its panels,
# lines, text, accent and the stores' colours.
PREVIEW = ("cave", "ledge", "stone", "seam", "bone", "dust", "gold", "gold-ink", "gold-text", *STORES)


def choices(day: datetime.date | None = None) -> list[dict]:
    """The themes as Settings shows them: name, a word about it, its group (GROUPS), whether it has shapes of its own,
    and the colours of a small picture of it in each mode (PREVIEW), each as it looks on the day (Spooky Hoard is Fall
    Hoard outside October)."""
    return [{"id": k, "name": t["name"], "tag": t["tag"], "mood": t["mood"], "group": t["group"],
             "shaped": look_id(k, day) in SHAPED,
             **{mode: {c: t[mode][c] for c in PREVIEW} for mode in ("dark", "light")}}
            for k, t in ((k, look(k, day)) for k in THEMES)]


def groups() -> list[dict]:
    """The themes' groups, as Settings shows them: a tab each (GROUPS)."""
    return [{"id": k, "name": name, "about": about} for k, name, about in GROUPS]
