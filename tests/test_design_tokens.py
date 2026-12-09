"""design/tokens.json (issue #466): Hoard's colours and fonts for Figma and Canva, current with hoard/themes.py, in the
Design Tokens format: every theme in light and dark with each of its colours, the kinds of file's and the fonts."""
from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("export_design_tokens", REPO / "scripts" / "export_design_tokens.py")
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


class Tokens(IsolatedTestCase):
    def test_current(self):
        """The file is what hoard/themes.py has (run scripts/export_design_tokens.py after changing a colour)."""
        self.assertEqual(export.main(["--check"]), 0)

    def test_every_theme_and_kind(self):
        """Each look (the themes and Fall Hoard), in dark and light, has each of its colours as a colour token; the
        kinds of file and the fonts are there; and it says the Hoard version and where it comes from."""
        from hoard import themes
        t = json.loads((REPO / "design" / "tokens.json").read_text("utf-8"))
        for look in [*themes.THEMES, "fall"]:
            for mode in ("dark", "light"):
                group = t["color"][look][mode]
                for key in ("cave", "ledge", "stone", "seam", "bone", "dust", "gold", "gold-ink", "gold-text", "warn"):
                    self.assertEqual(group[key]["$type"], "color", (look, mode, key))
                    self.assertRegex(group[key]["$value"], r"^#[0-9A-Fa-f]{6}$")
        self.assertEqual(t["color"]["hoard"]["dark"]["gold"]["$value"], themes.THEMES["hoard"]["dark"]["gold"])
        self.assertEqual(t["color"]["kind"]["light"]["model"]["$value"], themes.KIND_COLOURS["light"]["model"])
        self.assertEqual({f["$value"] for f in t["font"].values()}, {"Dela Gothic One", "Zen Maru Gothic"})
        self.assertEqual(t["$extensions"]["hoard"]["source"], "hoard/themes.py")
        self.assertRegex(t["$extensions"]["hoard"]["version"], r"^\d+\.\d+\.\d+")

    def test_a_new_version_alone_isnt_a_change(self):
        """Only the colours and fonts make it out of date: the version it was made in is left out of the check."""
        t = export.tokens()
        older = json.loads(json.dumps(t))
        older["$extensions"]["hoard"]["version"] = "1.0.0"
        older["$description"] = "Hoard 1.0.0's colours"
        self.assertTrue(export.same(older, t))
        older["color"]["hoard"]["dark"]["gold"]["$value"] = "#000000"
        self.assertFalse(export.same(older, t))


if __name__ == "__main__":
    unittest.main()
