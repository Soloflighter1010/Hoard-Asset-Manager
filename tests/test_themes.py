"""The app's themes (hoard/themes.py): every one keeps the promises the default makes, in both modes, and reaches
the pages."""
import itertools
import math
import os
import re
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
        self.assertEqual(len(themes.THEMES), 15)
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
        """Neon Circuit and Redline (themes.SHAPED) have shapes of their own as well as colours (looks.css's
        [data-look]): the page is marked with one while it's the theme, from its first moment, and told so when it
        changes; any other theme's page isn't marked."""
        self.assertEqual(themes.SHAPED, {"neon", "redline"})
        def html_tag(theme):
            page = server.page_source("library.html", {"display": {"theme": theme}}).decode("utf-8")
            return re.search(r"<html[^>]*>", page).group(0)
        self.assertIn('data-look="neon"', html_tag("neon"))
        self.assertIn('data-look="redline"', html_tag("redline"))
        for other in ("hoard", "synthwave", "contrast"):
            self.assertNotIn("data-look", html_tag(other))
        self.assertTrue(server.display_settings({"display": {"theme": "neon"}})["shaped"])
        self.assertTrue(server.display_settings({"display": {"theme": "redline"}})["shaped"])
        self.assertFalse(server.display_settings({"display": {"theme": "synthwave"}})["shaped"])
        looks = (REPO / "hoard" / "web" / "looks.css").read_text("utf-8")
        shapes = looks.split("/* ---- Neon Circuit and Redline", 1)[1]
        self.assertIn(":root[data-look] ", shapes, "the same shapes for every theme that has them")
        self.assertNotRegex(shapes, r"animation|transition", "nothing moves")
        # (only a shaped theme's page is marked, so [data-look] alone is theirs)
        self.assertNotRegex(looks.split("/* ---- Neon Circuit and Redline", 1)[0], r"data-look")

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


if __name__ == "__main__":
    unittest.main()
