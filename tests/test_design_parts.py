"""design/parts-*.svg and design/parts.pdf (issue #466): the Settings switch and a product tile, in their states, in
light and dark, drawn from the pages for Figma (SVG) and Canva (PDF). Their words are text in Hoard's fonts, the
switch is in the theme's own colours, each sheet says the Hoard version and commit it was drawn in, and they're what
the pages draw now (scripts/export_design_parts.py)."""
from __future__ import annotations

import importlib.util
import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from tests.isolation import IsolatedTestCase

try:
    from tests.test_packages import BROWSER
except ImportError:
    BROWSER = False

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("export_design_parts", REPO / "scripts" / "export_design_parts.py")
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)
SVG = "{http://www.w3.org/2000/svg}"


def layer(name: str) -> str:
    """A state's layer id, as scripts/design_parts.js writes it."""
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", name).strip("-")


class Parts(IsolatedTestCase):
    def sheet(self, mode):
        return ET.fromstring(export.SVG[mode].read_text("utf-8"))

    def test_each_state_in_each_mode(self):
        """Both sheets have every state of the switch and of the tile, and say what drew them."""
        for mode in export.MODES:
            root = self.sheet(mode)
            ids = {g.get("id") for g in root.iter(f"{SVG}g")}
            for _, what in export.SWITCHES:
                self.assertIn(layer(f"Settings switch / {what}"), ids, (mode, what))
            for _, what in export.TILES:
                self.assertIn(layer(f"Product tile / {what}"), ids, (mode, what))
            meta = json.loads(root.find(f"{SVG}metadata").text)
            self.assertEqual((meta["mode"], meta["theme"], meta["made_by"]), (mode, "hoard", "scripts/export_design_parts.py"))
            self.assertRegex(meta["hoard"], r"^\d+\.\d+\.\d+")
            self.assertIn(f"Hoard {meta['hoard']}", root.find(f"{SVG}title").text)
            self.assertIn("commit", meta)

    def test_words_are_text_in_hoards_fonts(self):
        """Every word is a text element (so Figma and Canva can change it), in one of Hoard's two fonts."""
        for mode in export.MODES:
            texts = list(self.sheet(mode).iter(f"{SVG}text"))
            said = {t.text for t in texts}
            for words in ("Local", "Wishlists", "Turn on Wishlists first.", "Projects", "Rusk", "Winter Hoodie", "Gift", "New"):
                self.assertIn(words, said, mode)
            self.assertEqual({t.get("font-family") for t in texts}, {"Zen Maru Gothic", "Dela Gothic One"})

    def test_the_switch_is_in_the_themes_colours(self):
        """Every colour in the switch's states is one of the Hoard theme's (design/tokens.json), in its mode."""
        tokens = json.loads((REPO / "design" / "tokens.json").read_text("utf-8"))
        for mode in export.MODES:
            theme = {t["$value"].upper() for t in tokens["color"]["hoard"][mode].values() if isinstance(t, dict)}
            for g in self.sheet(mode).iter(f"{SVG}g"):
                if (g.get("id") or "").startswith("Settings-switch-"):
                    used = {el.get(a) for el in g.iter() for a in ("fill", "stroke")} - {None, "none"}
                    self.assertLessEqual(used, theme, (mode, g.get("id")))

    def test_the_pdf_has_both(self):
        """The PDF for Canva: a page for each mode, its words as text in Hoard's fonts."""
        pdf = export.PDF.read_bytes()
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertEqual(len(re.findall(rb"/Type\s*/Page\b", pdf)), 2)
        for font in (b"ZenMaruGothic-Medium", b"ZenMaruGothic-Bold", b"DelaGothicOne-Regular"):
            self.assertIn(font, pdf)

    def test_a_new_version_alone_isnt_a_change(self):
        """Only the parts, words, fonts and colours make them out of date, not the version they were drawn in."""
        svg = export.SVG["dark"].read_text("utf-8")
        older = re.sub(r"Hoard \d+\.\d+\.\d+", "Hoard 1.0.0", svg).replace('"commit": "', '"commit": "0')
        self.assertTrue(export.current({"dark": svg, "light": svg}, {"dark": older, "light": older}))
        rewrapped = svg.replace(">Your own packages, textures and materials, and<", ">Your own packages, textures and materials,<") \
                       .replace(">the Local sync folder.<", ">and the Local sync folder.<")
        self.assertNotEqual(rewrapped, svg)   # (a browser breaking a line a word sooner isn't a change either)
        self.assertTrue(export.current({"dark": svg, "light": svg}, {"dark": rewrapped, "light": svg}))
        self.assertFalse(export.current({"dark": svg, "light": svg}, {"dark": svg.replace(">Local<", ">Nearby<"), "light": svg}))
        self.assertFalse(export.current({"dark": svg, "light": svg}, {"dark": svg.replace("#F0B429", "#000000"), "light": svg}))

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_current(self):
        """They're what the pages draw now (run scripts/export_design_parts.py after changing the switch or a tile)."""
        svgs, _ = export.render()
        kept = export.kept()
        self.maxDiff = None
        for mode in export.MODES:
            with self.subTest(mode):   # (what differs, part by part, word by word and colour by colour)
                self.assertEqual(export.essence(kept[mode]), export.essence(svgs[mode]))
        self.assertTrue(export.PDF.is_file())


if __name__ == "__main__":
    unittest.main()
