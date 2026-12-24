"""What the Library and Downloads both draw looks the same in both: its styles are in one place (hoard/web/both.css),
which each view's own styles take in. Downloads kept a copy of its own, which fell behind the Library's: Sets and
Wishlists, opened there, showed its sets' letters instead of their pictures, and a splash with a huge mascot. (How they
look in a browser, from each: tests/test_sets.py, OpeningSplash.)"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase

REPO = Path(__file__).resolve().parent.parent
# Svelte parts only one of the views draws (library.js's or downloads.js's), so only its styles have theirs
ONE_VIEWS = {"LibraryDetail", "ProductTile", "SyncSkipped", "StoreRows", "SetupFeatures", "SetupStep",
             "DownloadDetail", "LocalDrop", "LocalFolders", "LocalFolderTile", "SpaceBar", "SpaceOverview"}
# ...and rules one view has for something of its own, inside a class both draw
OWN = {".ph small",    # Downloads: a file type, under a tile's letters
       ".empty ul"}    # Downloads: what to try, when there's nothing to show


def rules(css: str) -> set[tuple[str, str]]:
    """Each rule of a stylesheet as (the @media it's in, its selector), one for each selector of a list."""
    found, stack, text = set(), [], ""
    for ch in re.sub(r"/\*.*?\*/", "", css, flags=re.S):
        if ch == "{":
            stack.append(" ".join(text.split()))
            text = ""
        elif ch == "}":
            if stack:
                selector = stack.pop()
                if text.strip() and not selector.startswith("@"):
                    media = " ".join(s for s in stack if s.startswith("@"))
                    found.update((media, one.strip()) for one in re.split(r",(?![^(]*\))", selector))
            text = ""
        else:
            text += ch
    return found


class Styles(IsolatedTestCase):

    def setUp(self):
        from hoard import server
        page = server.page_source("library.html").decode("utf-8")
        self.views = {name: re.search(rf'<style id="{name}Styles"[^>]*>(.*?)</style>', page, re.S)[1] for name in ("library", "downloads")}

    def test_both_take_in_what_they_share(self):
        """Each view's styles have both.css's, once, where they ask for it, and the style guide's do too."""
        from hoard import server
        both = (REPO / "hoard" / "web" / "both.css").read_text("utf-8")
        for name, css in self.views.items():
            self.assertEqual(css.count(both), 1, name)
        for view in ("library", "downloads"):
            guide = server.guide_source({"page": [view]}).decode("utf-8")
            self.assertEqual(guide.count(both), 1, view)
            self.assertNotIn("/* @include both.css */", guide)

    def test_neither_view_lacks_a_style_the_other_has(self):
        """A rule in one view's styles for classes drawn by a Svelte part both show (Sets and Wishlists', Projects', the
        pop-ups') is in the other's too. One that isn't belongs in both.css, or its part in ONE_VIEWS."""
        drawn = set()
        for part in sorted((REPO / "ui").glob("*.svelte")):
            if part.stem in ONE_VIEWS:
                continue
            markup = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", part.read_text("utf-8"), flags=re.S)
            for value in re.findall(r'class="([^"]*)"', markup):
                drawn.update(re.findall(r"[A-Za-z][\w-]*", re.sub(r"\{[^}]*\}", " ", value)))
        self.assertEqual(ONE_VIEWS - {p.stem for p in (REPO / "ui").glob("*.svelte")}, set(), "parts that are there")
        self.assertTrue({"collage", "settile", "set-tools", "splash", "pic-throbber"} <= drawn, "it reads the parts")
        library, downloads = (rules(css) for css in self.views.values())
        for here, there, lacking in ((library, downloads, "Downloads"), (downloads, library, "the Library")):
            alone = sorted(f"{media} {selector}".strip() for media, selector in here - there
                           if selector not in OWN and (names := re.findall(r"\.([A-Za-z][\w-]*)", selector)) and all(n in drawn for n in names))
            self.assertEqual(alone, [], f"{lacking} has none of these")


if __name__ == "__main__":
    unittest.main()
