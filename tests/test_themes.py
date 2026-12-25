"""The app's themes (hoard/themes.py): every one keeps the promises the default makes, in both modes, and reaches
the pages."""
import itertools
import json
import math
import os
import re
import shutil
import tempfile
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path


from hoard import server, themes

REPO = Path(__file__).resolve().parent.parent

# Every set of colours a theme can show: the themes, and Fall Hoard, Spooky Hoard's look outside October (issue #441)
LOOKS = {**themes.THEMES, "fall": themes.FALL}


def _rgb(h):
    n = int(h[1:], 16)
    return [(n >> 16) & 255, (n >> 8) & 255, n & 255]


def _lum(h):
    c = [v / 255 for v in _rgb(h)]
    c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    """WCAG's contrast ratio of two colours."""
    x, y = _lum(a), _lum(b)
    return (max(x, y) + 0.05) / (min(x, y) + 0.05)


def distance(a, b):
    """How far apart two colours look (CIE76: under about 20, easily taken for each other)."""
    def lab(h):
        r, g, b = [(v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in _rgb(h)]
        f = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116  # noqa: E731
        x, y, z = f((r * .4124 + g * .3576 + b * .1805) / .95047), f(r * .2126 + g * .7152 + b * .0722), f((r * .0193 + g * .1192 + b * .9505) / 1.08883)
        return 116 * y - 16, 500 * (x - y), 200 * (y - z)
    return math.dist(lab(a), lab(b))


class EveryTheme(IsolatedTestCase):

    def test_complete(self):
        self.assertIn(themes.DEFAULT, themes.THEMES)
        self.assertEqual(len(themes.THEMES), 17)
        for name, t in LOOKS.items():
            for mode in ("dark", "light"):
                self.assertEqual(set(t[mode]), set(themes.KEYS), f"{name} {mode}")
                for k, v in t[mode].items():
                    self.assertRegex(v, r"^(#[0-9A-F]{6}|\d+%)$", f"{name} {mode} {k}")

    def test_readable(self):
        """Text 4.5:1 on every background it's set on; the accent as text 4.5:1; text on the accent 4.5:1; the accent
        3:1 on the page and its panels, as a control's edge."""
        for name, t in LOOKS.items():
            for mode in ("dark", "light"):
                c = t[mode]
                at = f"{name} ({mode})"
                for fg, grounds in (("bone", ("cave", "ledge", "stone")), ("dust", ("cave", "ledge")),
                                    ("gold-text", ("cave", "ledge")), ("warn", ("cave", "ledge"))):
                    for ground in grounds:
                        self.assertGreaterEqual(contrast(c[fg], c[ground]), 4.5, f"{at}: {fg} on {ground}")
                self.assertGreaterEqual(contrast(c["gold-ink"], c["gold"]), 4.5, f"{at}: text on the accent")
                for ground in ("cave", "ledge"):   # (issue #240: a control's edge, as the focus ring and gold buttons are)
                    self.assertGreaterEqual(contrast(c["gold"], c[ground]), 3, f"{at}: the accent on {ground}")

    def test_readable_over_the_glow(self):
        """Issues #240, #257: the glow rises behind the page in the stores' colours (shared.js's setGlow), brightest at
        the bottom of the window, where the sidebar's foot, the footer and tiles' names are. What's written there sits
        on the page's colour over the glow (web/looks.css), and reads at 4.5:1 over the brightest glow: one store's,
        or two stores' where Everything's colours meet; in every theme, with its own store colours and Settings'
        colour-blind ones."""
        root = Path(__file__).resolve().parent.parent / "hoard" / "web"
        dark, light = map(int, re.search(r"const strength = light \? (\d+) : (\d+);", (root / "shared.js").read_text("utf-8")).groups()[::-1])
        looks = (root / "looks.css").read_text("utf-8")
        backdrop = int(re.search(r"\.side, \.foot, [^{]+\{\s*background-color: color-mix\(in srgb, var\(--cave\) (\d+)%", looks).group(1)) / 100
        tiles = looks.split(":is(.slot, .lf-tile) :is(.nm-t, .nm, .cr)")[1].split("}")[0]   # (a product's tile, and a Local folder's)
        self.assertIn(f"var(--cave) {round(backdrop * 100)}%", tiles, "tiles' names on the same")
        self.assertIn("text-shadow", tiles, "issue #284: a drop shadow, not a box")
        self.assertNotIn("background", tiles)

        def mix(base, top, a):
            return "#" + "".join(f"{round(b * (1 - a) + t * a):02X}" for b, t in zip(_rgb(base), _rgb(top)))
        # at the bottom of the window: 79% of the glow's strength under one store's spot, 59% of each where two meet
        for name, t in LOOKS.items():
            for mode, strength in (("dark", dark / 100), ("light", light / 100)):
                for colours in (t[mode], {**t[mode], **themes.COLOURBLIND[mode]}):
                    c, stores = colours, [s for s in themes.STORES if s != "local"]
                    glows = [mix(c["cave"], c[s], strength * .79) for s in stores]
                    glows += [mix(mix(c["cave"], c[a], strength * .59), c[b], strength * .59) for a in stores for b in stores if a != b]
                    for ground in (mix(g, c["cave"], backdrop) for g in glows):
                        for fg in ("bone", "dust", "gold-text", "warn"):
                            self.assertGreaterEqual(contrast(c[fg], ground), 4.5, f"{name} ({mode}): {fg} over the glow")

    def test_a_theme_with_shapes_of_its_own(self):
        """Neon Circuit and Redline, Catacomb, and Paws and Bows (themes.SHAPED) have shapes of their own as well as
        colours (looks.css's and finery.css's [data-shape]): the page is marked with one and its shapes while it's the
        theme, from its first moment, and told so when it changes; any other theme's page isn't marked."""
        self.assertEqual(themes.SHAPED, {"neon": "cut", "redline": "cut", "catacomb": "drips", "paws": "paws"})
        self.assertLessEqual(set(themes.SHAPED.values()), set(themes.SHAPES))
        def html_tag(theme):
            page = server.page_source("library.html", {"display": {"theme": theme}}).decode("utf-8")
            return re.search(r"<html[^>]*>", page).group(0)
        self.assertIn('data-look="neon"', html_tag("neon"))
        self.assertIn('data-look="redline" data-shape="cut"', html_tag("redline"))
        self.assertIn('data-look="catacomb" data-shape="drips"', html_tag("catacomb"))
        self.assertIn('data-look="paws" data-shape="paws"', html_tag("paws"))
        for theme, shape in (*themes.SHAPED.items(), ("hoard", "")):
            self.assertEqual(server.display_settings({"display": {"theme": theme}})["shape"], shape, theme)
            guide = server.guide_source({"theme": [theme]}).decode("utf-8")
            self.assertEqual(f'data-shape="{shape}"' in guide.split(">", 2)[1], bool(shape), f"{theme}: the style guide too")
        for other in ("hoard", "synthwave", "contrast"):
            self.assertNotRegex(html_tag(other), "data-(look|shape)")
        self.assertTrue(server.display_settings({"display": {"theme": "neon"}})["shaped"])
        self.assertTrue(server.display_settings({"display": {"theme": "redline"}})["shaped"])
        self.assertFalse(server.display_settings({"display": {"theme": "synthwave"}})["shaped"])
        looks = (REPO / "hoard" / "web" / "looks.css").read_text("utf-8")
        shapes = looks.split("/* ---- Neon Circuit and Redline", 1)[1]
        self.assertIn(':root[data-shape="cut"] ', shapes, "the same shapes for every theme that has them")
        self.assertNotRegex(shapes, r"animation|transition", "nothing moves")
        # (only a shaped theme's page is marked, so [data-shape] alone is theirs)
        self.assertNotRegex(looks.split("/* ---- Neon Circuit and Redline", 1)[0], r"data-(look|shape)")

    def test_the_art_stays_out_of_the_way(self):
        """Catacomb's and Paws and Bows' art (finery.css, issue #674): only on their own pages; it takes no clicks; the
        pattern behind the page is too faint to change how a word reads; nothing moves by itself but what stands for
        something working; it goes in forced colours, for more contrast and on paper; and it's all drawn in the file
        itself, with no address in it."""
        css = re.sub(r"/\*.*?\*/", "", (REPO / "hoard" / "web" / "finery.css").read_text("utf-8"), flags=re.S)
        self.assertNotRegex(css, r"url\((?!\"data:image/svg\+xml,)", "drawn here, never fetched")
        self.assertNotRegex(css, r"%3C(script|image|foreignObject)", "shapes alone")
        plain = re.sub(r'url\("[^"]*"\)', "url()", css)
        for rule in re.findall(r"([^{}]+)\{([^{}]*)\}", plain):
            where, what = rule[0].strip(), rule[1]
            if "data-shape" not in where and not where.startswith((".hm", "@", "0%", "50%", "85%")):
                self.fail(f"on every theme's page: {where}")
            if 'content: ""' in what and "position: absolute" in what or "position: fixed" in what:
                self.assertIn("pointer-events: none", what, where)
        moves = [w.strip() for w, r in re.findall(r"([^{}]+)\{([^{}]*)\}", plain) if re.search(r"animation: (?!none)", r)]
        self.assertEqual(len(moves), 2, moves)
        self.assertTrue(any(".spin" in m for m in moves) and any(".bar:hover" in m for m in moves), moves)
        self.assertIn("@media print, (prefers-contrast: more), (forced-colors: active)", plain)
        faint = float(re.search(r"body:not\(\.no-glow\)::before \{[^}]*opacity: ([.\d]+)", plain).group(1))
        self.assertLessEqual(faint, .06)
        for name in ("catacomb", "paws"):
            for mode in ("dark", "light"):
                c = themes.THEMES[name][mode]
                ground = "#" + "".join(f"{round(b * (1 - faint) + t * faint):02X}" for b, t in zip(_rgb(c["cave"]), _rgb(c["gold-text"])))
                for fg in ("bone", "dust", "gold-text", "warn"):
                    self.assertGreaterEqual(contrast(c[fg], ground), 4.5, f"{name} ({mode}): {fg} over the pattern")

    def test_the_mascot_is_dressed_only_for_them(self):
        """What the mascot wears in Catacomb and in Paws and Bows is hidden everywhere else (the website, the press kit
        and the videos draw it from the same file), and none of it is a toy brand's or a game's."""
        css = (REPO / "hoard" / "web" / "finery.css").read_text("utf-8")
        js = (REPO / "hoard" / "web" / "mascot.js").read_text("utf-8")
        worn = set(re.findall(r"hm-wear-(\w+)", js))
        self.assertEqual(worn, {"bow", "ears", "fringe", "tears"})
        hidden = (REPO / "hoard" / "web" / "mascot.css").read_text("utf-8")
        self.assertRegex(hidden, r"\.hm-wear[^{]*\) \{ display: none; \}", "hidden by the mascot's own styles")
        for piece in worn:
            self.assertRegex(css, rf':root\[data-shape="(drips|paws)"\] \.hm[^,{{]*\.hm-wear-{piece}\b', piece)

    def test_stores_stay_stores(self):
        """Each store's colour shows on the page (3:1, as a line or a dot) and isn't taken for the accent."""
        for name, t in LOOKS.items():
            for mode in ("dark", "light"):
                c = t[mode]
                for s in themes.STORES:
                    self.assertGreaterEqual(contrast(c[s], c["cave"]), 3, f"{name} ({mode}): {s}")
                    if s != "local":   # (Local is your own: gold-like on purpose)
                        self.assertGreaterEqual(distance(c[s], c["gold"]), 20, f"{name} ({mode}): {s} looks like the accent")

    def test_kinds_of_file_set_apart(self):
        """Each kind of file has its colour in both modes, for every kind the pages name (downloads.js's kindNames).
        Every two different colours differ by at least 15 (OKLab ΔE × 100), as any two kinds can sit side by side on
        a chart; each shows on every theme's panels at 2.3:1, as a bar named beside it (ui/kit/README.md)."""
        names = re.search(r"const kindNames = \(\) => \(\{(.*?)\}\);", (REPO / "hoard/web/downloads.js").read_text("utf-8"), re.S)
        self.assertEqual(sorted(re.findall(r"(\w+): tr\(", names.group(1))), sorted(themes.KINDS))

        def oklab(h):
            r, g, b = [(v / 255) / 12.92 if v / 255 <= 0.04045 else ((v / 255 + 0.055) / 1.055) ** 2.4 for v in _rgb(h)]
            lms = [(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3),
                   (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3),
                   (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)]
            return [sum(k * v for k, v in zip(row, lms)) for row in ((0.2104542553, 0.7936177850, -0.0040720468),
                    (1.9779984951, -2.4285922050, 0.4505937099), (0.0259040371, 0.7827717662, -0.8086757660))]
        for mode in ("dark", "light"):
            colours = themes.KIND_COLOURS[mode]
            self.assertEqual(set(colours), set(themes.KINDS), mode)
            self.assertEqual(colours["document"], colours["other"], "Documents share Other files' grey")
            for a, b in itertools.combinations(sorted(set(colours.values())), 2):
                self.assertGreaterEqual(100 * math.dist(oklab(a), oklab(b)), 15, f"{mode}: {a} and {b}")
            for name, t in LOOKS.items():
                for kind, colour in colours.items():
                    self.assertGreaterEqual(contrast(colour, t[mode]["ledge"]), 2.3, f"{name} ({mode}): {kind}")
            self.assertIn(f"--kind-model: {colours['model']}", themes.css("hoard", mode))

    def test_the_seasons(self):
        """Issue #441: Spring Hoard and Summer Hoard are themes of their own; Spooky Hoard shows Fall Hoard's autumn
        leaves until October, when it turns Spooky for Halloween, and Fall Hoard again from November. It's one choice
        in Settings, named for how it looks that day, and Seasonal Secrets go by the same look."""
        from datetime import date
        days = [date(2026, 9, 30), date(2026, 10, 1), date(2026, 10, 31), date(2026, 11, 1), date(2027, 3, 1)]
        self.assertEqual([themes.look_id("spooky", d) for d in days], ["fall", "spooky", "spooky", "fall", "fall"])
        self.assertIn("--cave: #17150F", themes.css("spooky", "dark", date(2026, 9, 30)), "Fall's colours")
        self.assertIn("--cave: #140F1C", themes.css("spooky", "dark", date(2026, 10, 1)), "Spooky's")
        self.assertEqual([themes.look_id(t, date(2026, 10, 1)) for t in ("spring", "summer", "winter", "fall", "<b>")],
                         ["spring", "summer", "winter", "hoard", "hoard"], "Fall isn't a choice of its own")
        self.assertEqual(themes.look("spooky", date(2026, 9, 1)), themes.FALL)
        for day, spooky in ((date(2026, 9, 1), "Fall Hoard"), (date(2026, 10, 1), "Spooky Hoard")):
            named = {c["id"]: (c["name"], c["tag"]) for c in themes.choices(day)}
            self.assertEqual([named[k] for k in ("spring", "summer", "spooky", "winter")],
                             [("Spring Hoard", "Seasonal"), ("Summer Hoard", "Seasonal"), (spooky, "Seasonal"), ("Winter Hoard", "Seasonal")])
        swatch = {c["id"]: c["dark"] for c in themes.choices(date(2026, 9, 1))}["spooky"]
        self.assertEqual(swatch, {k: themes.FALL["dark"][k] for k in themes.PREVIEW}, "its picture shows it as it looks")
        d = server.display_settings({"display": {"theme": "spooky"}})
        self.assertEqual(d["look"], themes.look_id("spooky"), "the page is told today's look, for Seasonal Secrets")
        self.assertEqual(server.display_settings({"display": {"theme": "summer"}})["look"], "summer")

    def test_css(self):
        css = themes.css("frost", "dark")
        self.assertIn("--cave: #11171F", css)
        self.assertIn("color-scheme: dark", css)
        self.assertNotIn("prefers-color-scheme", css, "Dark is dark whatever the computer says")
        both = themes.css("frost", "system")
        self.assertIn("@media (prefers-color-scheme: light)", both)
        self.assertIn("--cave: #EDF2F6", both)
        self.assertIn(':root[data-colours="colourblind"]', both, "colour blindness's colours, in the mode shown")
        self.assertEqual(themes.css("nonsense", "nonsense"), themes.css("hoard", "system"))
        self.assertNotRegex(themes.css("hoard", "light"), r"[<>{]\s*/?style", "nothing that could end the page's style")

    def test_the_mascots_own_look_in_each_theme(self):
        """Issue #635: a theme gives the mascot touches of its own (--mascot-*, mascot.css), each a colour; one given in
        only one mode is Hoard's own in the other, so Match my computer's light never keeps the dark one's."""
        for key, modes in themes.MASCOT.items():
            self.assertTrue(key in themes.THEMES or key == "fall", key)
            for mode, given in modes.items():
                for k, v in given.items():
                    self.assertRegex(k, r"^mascot-[a-z-]+$", key)
                    self.assertRegex(v, r"^#[0-9A-F]{6}$", f"{key} {mode} {k}")
        self.assertIn("--mascot-line: #00E5FF", themes.css("neon", "dark"), "Neon Circuit's in a neon sign's outline")
        both = themes.css("winter", "system")
        dark, light = both.split("@media (prefers-color-scheme: light)")
        self.assertIn("--mascot-limb: #FFFFFF", dark)
        self.assertIn("--mascot-limb: initial", light, "white arms only on the dark")
        self.assertNotIn("--mascot", themes.css("hoard", "system"), "Hoard's own has nothing to add")
        from datetime import date
        self.assertIn("--mascot-cheek: #FF8A5C", themes.css("spooky", "dark", date(2026, 9, 30)), "Fall's, before October")


    def test_settings_shows_them_by_kind(self):
        """Settings shows the themes in groups, a tab each (ui/ThemePicker.svelte), not one long list: every theme is
        in one of them, each group has some, and each theme comes with what its card's picture is drawn in."""
        ids = [g["id"] for g in themes.groups()]
        self.assertEqual(ids, [g[0] for g in themes.GROUPS])
        self.assertEqual(len(set(ids)), len(ids))
        for g in themes.groups():
            self.assertTrue(g["name"] and g["about"], g)
        for name, t in LOOKS.items():
            self.assertIn(t["group"], ids, name)
        self.assertEqual(themes.FALL["group"], themes.THEMES["spooky"]["group"], "Fall is Spooky's, outside October")
        self.assertTrue(all(any(t["group"] == g for t in themes.THEMES.values()) for g in ids), "no empty tab")
        self.assertEqual({t: themes.THEMES[t]["group"] for t in ("hoard", "neon", "redline", "summer")},
                         {"hoard": "classic", "neon": "neon", "redline": "neon", "summer": "seasonal"})
        for c in themes.choices():
            self.assertEqual(c["shaped"], c["id"] in themes.SHAPED, c["id"])
            for mode in ("dark", "light"):
                self.assertEqual(set(c[mode]), set(themes.PREVIEW), c["id"])
                self.assertTrue(all(re.fullmatch(r"#[0-9A-F]{6}", v) for v in c[mode].values()), c["id"])
        self.assertEqual(server.display_settings({})["theme_groups"], themes.groups())


class ThePages(IsolatedTestCase):

    def test_served_with_the_chosen_theme(self):
        cfg = {"display": {"theme": "geode", "mode": "light"}}
        for page in server.PAGES.values():
            html = server.page_source(page, cfg).decode("utf-8")
            style = re.search(r'<style id="theme">(.*?)</style>', html, re.S)
            self.assertIsNotNone(style, page)
            self.assertIn("--cave: #F1EDF6", style.group(1))
            self.assertLess(html.index('<style id="theme">'), html.index("</head>"))
            self.assertGreater(html.index('<style id="theme">'), html.rindex("--cave: #211C18"),
                               "after each view's own colours: Downloads' came after it, and the theme was gone there")
            for own in ('<style id="libraryStyles"', '<style id="downloadsStyles"'):   # (one page for both views)
                self.assertLess(html.index(own), html.index('<style id="looks">'), own)

    def test_seasonal_secrets_is_with_the_looks_not_accessibility(self):
        """Seasonal Secrets changes how Hoard looks, so it's under Appearance, not Accessibility."""
        html = (Path(server.__file__).parent / "web" / "library.html").read_text(encoding="utf-8")
        look, access, seasonal = html.index('id="part-look"'), html.index('id="set-access"'), html.index('id="setSeasonal"')
        self.assertLess(look, seasonal)
        self.assertLess(seasonal, access)

    def test_settings(self):
        d = server.display_settings({"display": {"theme": "sakura", "mode": "dark"}})
        self.assertEqual((d["theme"], d["mode"]), ("sakura", "dark"))
        self.assertIn("--cave: #1D1418", d["theme_css"])
        self.assertEqual([c["id"] for c in d["themes"]], list(themes.THEMES))
        d = server.display_settings({"display": {"theme": "<b>", "mode": 3}})
        self.assertEqual((d["theme"], d["mode"]), ("hoard", "system"))


def a_theme_file(**over) -> dict:
    """A theme file as the website's theme builder saves one: Frost Cave's colours, under a name of its own."""
    t = themes.THEMES["frost"]
    return {"format": "hoard-theme", "version": 1, "name": "Lagoon", "mood": "Warm water and coral.", "author": "Sam",
            "shapes": "rounded", "dark": dict(t["dark"]), "light": dict(t["light"]), **over}


class YourOwnThemes(IsolatedTestCase):
    """Themes you make (the website's theme builder, site/theme-builder.html) and import in Settings: a file of
    colours, checked before it's kept and again as it's read back, so a page is only ever given colours from it."""

    def test_a_builders_file_is_read(self):
        theme, unknown = themes.read(json.dumps(a_theme_file()))
        self.assertEqual((theme["name"], theme["mood"], theme["author"], theme["shapes"], unknown),
                         ("Lagoon", "Warm water and coral.", "Sam", "rounded", []))
        for mode in ("dark", "light"):
            self.assertEqual(set(theme[mode]), set(themes.KEYS), mode)

    def test_it_fills_in_what_it_leaves_out_and_tidies_colours(self):
        nine = {k: "#abc" for k in themes.PICKED}
        theme, unknown = themes.read(a_theme_file(dark=nine, light={**nine, "booth": "#ff0000", "ph-l": 70, "wobble": "#000000"}))
        self.assertEqual(theme["dark"]["cave"], "#AABBCC", "#abc is #AABBCC")
        self.assertEqual(theme["dark"]["booth"], themes.THEMES["hoard"]["dark"]["booth"], "Hoard's own, where it has none")
        self.assertEqual((theme["light"]["booth"], theme["light"]["ph-l"]), ("#FF0000", "70%"))
        self.assertEqual(unknown, ["wobble"], "said, and left out")
        self.assertNotIn("wobble", theme["light"])

    def test_what_it_refuses(self):
        bad = [b"", "not json", "[]", json.dumps({"format": "something else"}), "{" * 100000,
               json.dumps(a_theme_file(version=2)), json.dumps(a_theme_file(version="1")),
               json.dumps(a_theme_file(name="")), json.dumps(a_theme_file(name=" \u200b ")), json.dumps(a_theme_file(name=12)),
               json.dumps(a_theme_file(shapes="star")), json.dumps(a_theme_file(light=None)),
               json.dumps(a_theme_file(dark={k: v for k, v in a_theme_file()["dark"].items() if k != "gold"})),
               json.dumps({**a_theme_file(), "mood": ["a"]}), " " * (themes.MAX_FILE + 1)]
        for value in ("red", "#12345g", "#1234", "url(https://example.com/x.png)", "#000000; } body { display: none",
                      "#000000</style><script>alert(1)</script>", "var(--gold)", 0xFFFFFF, None, ["#000000"]):
            bad.append(json.dumps(a_theme_file(dark={**a_theme_file()["dark"], "cave": value})))
        for value in (True, -1, 101, "50.5%", "calc(1%)"):
            bad.append(json.dumps(a_theme_file(dark={**a_theme_file()["dark"], "ph-l": value})))
        for number in ("Infinity", "-Infinity", "NaN", "1e999"):   # (what JSON readers take besides numbers)
            bad.append(json.dumps(a_theme_file(dark={**a_theme_file()["dark"], "ph-l": "@"})).replace('"@"', number))
        for text in bad:
            with self.subTest(text=str(text)[:80]):
                with self.assertRaises(themes.ThemeError):
                    themes.read(text)

    def test_its_words_are_one_short_line_of_text(self):
        theme, _ = themes.read(a_theme_file(name="  <b>Lagoon</b>\n\u202eevil\x00 " + "x" * 100, mood="a\tb\n\nc"))
        self.assertEqual(theme["name"], ("<b>Lagoon</b> evil " + "x" * 100)[:themes.NAME_LENGTH].strip())
        self.assertEqual(theme["mood"], "a b c")
        css = themes.css("my-x", "system", mine={"my-x": theme})
        self.assertNotIn("Lagoon", css, "a page's colours never carry the file's words")
        self.assertNotRegex(css, r"<|url\(|@import|expression")

    def test_a_page_is_only_ever_given_colours(self):
        theme, _ = themes.read(a_theme_file())
        css = themes.css("my-lagoon", "system", mine={"my-lagoon": theme})
        for value in re.findall(r"--[a-z-]+: ([^;]+);", css):
            self.assertRegex(value, r"^(#[0-9A-F]{6}|\d{1,3}%)$")

    def test_kept_ones_are_checked_again_as_theyre_read_back(self):
        good, _ = themes.read(a_theme_file())
        changed_by_hand = {**good, "dark": {**good["dark"], "cave": "</style>"}}
        kept = themes.mine({"my-lagoon": good, "my-broken": changed_by_hand, "hoard": good, "my-<b>": good,
                            "my-" + "x" * 41: good, "my-list": ["a"]})
        self.assertEqual(list(kept), ["my-lagoon"])
        self.assertEqual(themes.mine("nonsense"), {})
        many = {f"my-t{i}": good for i in range(themes.MAX_MINE + 5)}
        self.assertEqual(len(themes.mine(many)), themes.MAX_MINE)

    def test_the_same_name_is_the_same_theme(self):
        self.assertEqual(themes.mine_id("Lagoon"), "my-lagoon")
        self.assertEqual(themes.mine_id("  Deep Sea! v2 "), "my-deep-sea-v2")
        self.assertRegex(themes.mine_id("夜桜"), r"^my-theme-[0-9a-f]{8}$", "a name in other letters still has an id")
        self.assertNotEqual(themes.mine_id("夜桜"), themes.mine_id("朝顔"))
        for name in ("Lagoon", "夜桜", "x" * 40, "--"):
            self.assertEqual(list(themes.mine({themes.mine_id(name): themes.read(a_theme_file(name=name))[0]})),
                             [themes.mine_id(name)], name)

    def test_another_name_never_takes_a_themes_place(self):
        """An id is a name's letters and numbers alone, so importing "うみ 2" replaced "さくら 2"."""
        kept = {}
        for name in ("さくら 2", "うみ 2", "Lagoon", "Lagoon!", "x" * 40, "x" * 39 + "!"):
            kept[themes.mine_id(name, kept)] = themes.read(a_theme_file(name=name))[0]
        self.assertEqual([t["name"] for t in themes.mine(kept).values()], ["さくら 2", "うみ 2", "Lagoon", "Lagoon!", "x" * 40, "x" * 39 + "!"])
        self.assertEqual(list(kept)[0], "my-2", "the one that was there keeps its id, which Settings names it by")
        for name in ("うみ 2", "LAGOON"):
            self.assertIn(themes.mine_id(name, kept), kept, "made again and imported again, it's updated")

    def test_a_theme_saves_under_a_name_windows_keeps_for_itself(self):
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        saved = themes.save_file(themes.read(a_theme_file(name="CON"))[0], folder)
        self.assertNotEqual(saved.stem.casefold(), "con")
        self.assertEqual(themes.read(saved.read_text("utf-8"))[0]["name"], "CON")

    def test_every_hoard_theme_saves_as_a_file_that_reads_back(self):
        """Save this theme as a file works for Hoard's own themes too, to start one of your own from: each reads back
        as itself, with its shapes, and with nothing to warn about."""
        for key in themes.THEMES:
            theme, unknown = themes.read(themes.file_text(themes.as_file(key)))
            self.assertEqual(unknown, [], key)
            self.assertEqual(theme["name"], themes.THEMES[key]["name"])
            self.assertEqual(theme["shapes"], themes.SHAPED.get(key, "rounded"), key)
            for mode in ("dark", "light"):
                self.assertEqual(theme[mode], themes.THEMES[key][mode], f"{key} {mode}")
            self.assertEqual(themes.problems(theme), [], f"{key}: Hoard's own keep their promises")

    def test_what_may_be_hard_to_read_is_found(self):
        theme, _ = themes.read(a_theme_file())
        self.assertEqual(themes.problems(theme), [])
        theme["dark"] = {**theme["dark"], "dust": theme["dark"]["ledge"], "booth": theme["dark"]["gold"]}
        found = themes.problems(theme)
        self.assertIn({"mode": "dark", "colour": "dust", "on": "cave", "ratio": round(themes.contrast(theme["dark"]["dust"], theme["dark"]["cave"]), 2), "needs": 4.5}, found)
        self.assertIn({"mode": "dark", "colour": "booth", "like": "gold"}, found)
        self.assertTrue(all(p["mode"] == "dark" for p in found))

    def test_settings_shows_yours_in_a_tab_of_their_own(self):
        theme, _ = themes.read(a_theme_file(shapes="cut"))
        cfg = {"display": {"theme": "my-lagoon", "mode": "dark", "my_themes": {"my-lagoon": theme}}}
        d = server.display_settings(cfg)
        self.assertEqual((d["theme"], d["look"], d["shaped"]), ("my-lagoon", "my-lagoon", True))
        self.assertIn(f"--cave: {theme['dark']['cave']}", d["theme_css"])
        mine = [c for c in d["themes"] if c.get("mine")]
        self.assertEqual([(c["id"], c["name"], c["group"], c["mood"]) for c in mine],
                         [("my-lagoon", "Lagoon", "mine", "Warm water and coral. Made by Sam.")])
        self.assertEqual(d["theme_groups"][-1]["id"], "mine")
        self.assertEqual(d["my_themes"], {"my-lagoon": theme}, "kept in a backup")
        self.assertNotIn("mine", [g["id"] for g in server.display_settings({})["theme_groups"]], "no empty tab")
        page = server.page_source("library.html", cfg).decode("utf-8")
        self.assertIn(f"--cave: {theme['dark']['cave']}", re.search(r'<style id="theme">(.*?)</style>', page, re.S).group(1))
        self.assertIn('data-look="my-lagoon"', re.search(r"<html[^>]*>", page).group(0), "its cut corners")
        gone = server.display_settings({"display": {"theme": "my-lagoon"}})
        self.assertEqual(gone["theme"], "hoard", "one that isn't kept any more is Hoard's own")

    def test_choosing_one_and_putting_them_back_from_a_backup(self):
        theme, _ = themes.read(a_theme_file())
        cfg = {"display": {"my_themes": {"my-lagoon": theme}}}
        self.assertEqual(server.apply_settings(cfg, {"display": {"theme": "my-lagoon"}})["display"]["theme"], "my-lagoon")
        with self.assertRaises(ValueError):
            server.apply_settings({}, {"display": {"theme": "my-lagoon"}})
        restored = server.apply_settings({}, {"display": {"my_themes": {"my-lagoon": theme}, "theme": "my-lagoon"}})
        self.assertEqual(restored["display"]["my_themes"], {"my-lagoon": theme})
        for bad in ({"my-lagoon": {**theme, "dark": {**theme["dark"], "cave": "url(x)"}}}, {"hoard": theme}, ["x"]):
            with self.assertRaises(ValueError):
                server.apply_settings({}, {"display": {"my_themes": bad}})


class ImportingInSettings(IsolatedTestCase):
    """Settings, Appearance: Import a theme..., Save this theme as a file, and Remove this theme, through Hoard's own
    server as the page asks it."""

    def setUp(self):
        import http.client
        import threading
        from unittest import mock
        from hoard import config
        from hoard.safety import ACCESS_HEADER
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, tmp, True)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        self.folder = tmp / "Documents" / "Hoard themes"
        for patch in (mock.patch.object(themes, "themes_dir", return_value=self.folder),
                      mock.patch.object(server, "reveal", return_value="Explorer"),
                      mock.patch.object(server, "save_config")):   # (nothing kept for the class's next test)
            patch.start()
            self.addCleanup(patch.stop)
        cfg = {**config.load_config(), "root": str(tmp / "root")}
        cfg["display"] = {}   # (each test starts with none of your own themes, whatever ran before it)
        srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.srv = srv

        def post(path, body):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse()
            data = json.loads(r.read() or b"{}")
            c.close()
            return r.status, data
        self.post = post

    def test_import_choose_update_save_and_remove(self):
        status, data = self.post("/api/themes/import", {"text": json.dumps(a_theme_file())})
        self.assertEqual((status, data["id"], data["replaced"], data["problems"]), (200, "my-lagoon", False, []), data)
        self.assertEqual(data["settings"]["display"]["theme"], "my-lagoon", "chosen as it's imported")
        self.assertEqual(self.srv.cfg["display"]["theme"], "my-lagoon")
        hard = a_theme_file(dark={**a_theme_file()["dark"], "dust": a_theme_file()["dark"]["ledge"]})
        status, data = self.post("/api/themes/import", {"text": json.dumps(hard)})
        self.assertEqual((status, data["replaced"]), (200, True), "the same name: updated, not added twice")
        self.assertTrue(data["problems"], "what's hard to read is said, not refused")
        self.assertEqual(len([t for t in data["settings"]["display"]["themes"] if t.get("mine")]), 1)

        status, data = self.post("/api/themes/export", {"id": "my-lagoon"})
        self.assertEqual(status, 200, data)
        saved = Path(data["path"])
        self.assertEqual((saved.parent, saved.name), (self.folder, "Lagoon.hoardtheme"))
        self.assertEqual(themes.read(saved.read_text("utf-8"))[0]["dark"]["dust"], hard["dark"]["dust"].upper())
        status, data = self.post("/api/themes/export", {"id": "neon"})
        self.assertEqual(Path(data["path"]).name, "Neon Circuit.hoardtheme", "Hoard's own, to start from")
        self.assertEqual(json.loads(Path(data["path"]).read_text("utf-8"))["shapes"], "cut")
        self.assertEqual(self.post("/api/themes/export", {"id": "../../nope"})[0], 404)

        self.assertEqual(self.post("/api/themes/remove", {"id": "neon"})[0], 404, "Hoard's own stay")
        status, data = self.post("/api/themes/remove", {"id": "my-lagoon"})
        self.assertEqual((status, data["settings"]["display"]["theme"]), (200, "hoard"))
        self.assertEqual(themes.mine(self.srv.cfg["display"].get("my_themes")), {})

    def test_a_file_that_isnt_a_theme_changes_nothing(self):
        before = json.dumps(self.srv.cfg.get("display"), sort_keys=True)
        for body in ({"text": "not json"}, {"text": json.dumps(a_theme_file(name=""))}, {"text": 3}, {}):
            status, data = self.post("/api/themes/import", body)
            self.assertEqual(status, 400, body)
            self.assertTrue(data["error"])
        self.assertEqual(json.dumps(self.srv.cfg.get("display"), sort_keys=True), before)

    def test_up_to_so_many_of_your_own(self):
        for i in range(themes.MAX_MINE):
            self.assertEqual(self.post("/api/themes/import", {"text": json.dumps(a_theme_file(name=f"T{i}"))})[0], 200)
        status, data = self.post("/api/themes/import", {"text": json.dumps(a_theme_file(name="One more"))})
        self.assertEqual(status, 409, data)
        self.assertEqual(self.post("/api/themes/import", {"text": json.dumps(a_theme_file(name="T3"))})[0], 200, "an update still is")


if __name__ == "__main__":
    unittest.main()
