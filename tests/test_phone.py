"""Hoard on a phone (opened from another device), or in a window as narrow: nothing runs off the side, stands outside its
card or is squeezed into a column, and what's opened has most of the screen."""
from __future__ import annotations

import contextlib
import json
import os
import unittest
from unittest import mock

from tests.isolation import IsolatedTestCase
from tests.test_quick_changes import BROWSER, a_library

with contextlib.suppress(ImportError):
    from playwright.sync_api import sync_playwright

# each of these that shows, and how far past the box's sides it goes (0: inside it)
PAST = """([box, each]) => { const b = document.querySelector(box).getBoundingClientRect();
    return [...document.querySelectorAll(each)].filter(e => e.checkVisibility()).map(e => { const r = e.getBoundingClientRect();
        return [e.textContent.trim().slice(0, 40), Math.round(Math.max(0, b.left - r.left, r.right - b.right))]; }); }"""


@unittest.skipUnless(BROWSER, "Playwright's Chromium isn't installed")
class OnAPhone(IsolatedTestCase):

    def setUp(self):
        a_library(self, ["Moe Hoodie", "Moe Boots", "Rusk Boots", *(f"Thing {n}" for n in range(9))])
        self.srv.cfg["display"] = {**self.srv.cfg.get("display", {}), "language": "en"}   # (the settings are the class's)
        vcc = self.base / "vcc"
        project = self.base / "Unity" / "My Avatar"
        for part in ("Assets", "ProjectSettings", "Packages"):
            (project / part).mkdir(parents=True)
        (project / "ProjectSettings" / "ProjectVersion.txt").write_text("m_EditorVersion: 2022.3.22f1\n", "utf-8")
        (project / "Packages" / "vpm-manifest.json").write_text('{"dependencies": {}, "locked": {}}', "utf-8")
        vcc.mkdir()
        (vcc / "settings.json").write_text(json.dumps({"userProjects": [str(project)]}), "utf-8")
        env = mock.patch.dict(os.environ, {"HOARD_VCC_DIR": str(vcc)})
        env.start()
        self.addCleanup(env.stop)
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        self.errors = []
        self.page = browser.new_page(viewport={"width": 390, "height": 844})
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(self.srv.entry_url())
        self.page.locator("#grid .slot").first.wait_for()

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def inside(self, box, each, at_least=1):
        """Every one of these that shows is inside the box, side to side."""
        found = self.page.evaluate(PAST, [box, each])
        self.assertGreaterEqual(len(found), at_least, each)
        self.assertEqual([f for f in found if f[1] > 1], [], f"{each} past the side of {box}")

    def menu(self, button):
        """Open one of the bar's Menu's."""
        self.page.click("#menuBtn")
        self.page.click(button)

    def test_the_bar_for_whats_selected(self):
        """Its buttons were one under another between the count and Done, and Done was half off its side."""
        self.page.click("#selectBtn")
        self.page.locator("#grid .slot").first.click()
        self.page.locator("#bulkActs button").first.wait_for()
        self.inside("#bulk", "#bulk button", 5)
        count, done, first, second = (self.page.locator(x).bounding_box() for x in
                                      ("#bulkCount", "#bulkDone", "#bulkActs button >> nth=0", "#bulkActs button >> nth=1"))
        self.assertLess(abs(count["y"] + count["height"] / 2 - done["y"] - done["height"] / 2), 4, "how many, and Done, on a line")
        self.assertGreaterEqual(first["y"], done["y"] + done["height"], "what to do with them, under it")
        self.assertAlmostEqual(first["y"], second["y"], delta=2, msg="side by side")

    def test_the_stores_buttons_and_the_tags(self):
        """Download new, under the stores, went off the side; a tag's name was broken mid-word beside its buttons."""
        self.menu("#storesBtn")
        self.inside("#stores", ".stores-go > button", 3)
        self.page.keyboard.press("Escape")
        self.menu("#tagsBtn")
        self.page.get_by_placeholder("New tag").fill("mamehinata-texture")
        self.page.keyboard.press("Enter")
        name = self.page.locator(".tagrows .tname", has_text="mamehinata")
        name.wait_for()
        self.assertLess(name.bounding_box()["height"], 30, "on one line")

    def test_a_projects_star_is_in_its_card(self):
        self.page.click("#projectsTab")
        self.page.locator(".pj-row .pj-star").first.wait_for()
        self.inside(".pj-row", ".pj-row .pj-star, .pj-row .pj-open")

    def test_settings_has_most_of_the_screen(self):
        """The search for your library, and three lines of Settings' parts, left it under half; a folder's text had a
        column a word or two wide beside its buttons."""
        self.menu("#settingsBtn")
        self.page.locator("#setStores input").first.wait_for()
        self.assertFalse(self.page.locator("#q").is_visible())
        top = self.page.locator(".set-saved").bounding_box()["y"]
        self.assertLess(top, 844 * 0.4, "what you can set starts in the top two fifths")
        self.page.click("[data-jump='card-help']")   # (off to the side: the row scrolls to it)
        self.page.wait_for_function("() => document.querySelector('#card-help').getBoundingClientRect().top < innerHeight")
        narrow = self.page.evaluate("""() => [...document.querySelectorAll('#settingsPanel .librow .lp')].filter(e => e.checkVisibility())
            .map(e => Math.round(e.getBoundingClientRect().width))""")
        self.assertGreaterEqual(len(narrow), 3)
        self.assertGreater(min(narrow), 200)
        self.page.keyboard.press("Escape")
        self.page.locator("#q").wait_for()   # (closed: your library's search is back)

    def test_each_step_of_setup_fits_and_starts_at_its_top(self):
        """Make Hoard easier to use ran off the side; and Next, at the end of a long step, opened the next one part way
        down, its title out of sight."""
        self.page.set_viewport_size({"width": 390, "height": 600})
        self.page.evaluate("() => openSetup()")
        self.page.locator("#setupNext").wait_for()
        seen = []
        while True:
            seen.append(self.page.evaluate("() => setupSteps()[SETUP.step]"))
            with self.subTest(step=seen[-1]):
                self.assertEqual(self.page.evaluate("() => document.querySelector('.setup-card').scrollTop"), 0)
                self.inside(".setup-card", "#setupBody :is(select, label, input, button, h2)")
            if seen[-1] == "folder":   # (from here on it saves what's chosen, or reads the stores)
                break
            self.page.evaluate("() => { const c = document.querySelector('.setup-card'); c.scrollTop = c.scrollHeight; SETUP.step++; renderSetup(); }")
        self.assertIn("access", seen)
        self.assertGreater(len(seen), 5)

    def test_a_stores_name_is_whole_in_a_products_details(self):
        """Beside Open on Booth and Copy store link, long in Korean, "Booth" was "Boot" and "h"."""
        self.srv.cfg["display"]["language"] = "ko"
        self.page.set_viewport_size({"width": 360, "height": 740})
        self.page.goto(self.srv.url + "downloads")
        self.page.reload()
        self.page.locator("#grid .slot").first.click()
        self.page.locator("#detail .d-store button").wait_for()
        self.inside("#detail", "#detail .d-store > *", 3)
        lines = self.page.evaluate("""() => { const r = document.createRange();
            r.selectNode([...document.querySelector('#detail .d-store').childNodes].find(n => n.nodeType === 3 && n.data.trim()));
            return r.getClientRects().length; }""")
        self.assertEqual(lines, 1, "on one line")

    def test_the_page_is_no_wider_than_the_screen_in_japanese(self):
        """Download new is a long button in Japanese, and Downloads' page scrolled sideways for it."""
        self.srv.cfg["display"]["language"] = "ja"
        for width in (340, 390):
            self.page.set_viewport_size({"width": width, "height": 700})
            for where in ("", "downloads"):
                with self.subTest(width=width, where=where):
                    self.page.goto(self.srv.url + where)
                    self.page.reload()
                    self.page.locator("#menuBtn", has_text="メニュー").wait_for()
                    self.page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")   # (the bar fits itself)
                    self.assertLessEqual(self.page.evaluate("() => document.documentElement.scrollWidth"), width)
                    self.inside("body", ".bar .tools > *", 2)

    def test_the_sets_title_stands_clear_of_its_buttons(self):
        for width in (390, 1280):
            with self.subTest(width=width):
                self.page.set_viewport_size({"width": width, "height": 844})
                self.page.goto(self.srv.url + "#store=Sets")
                self.page.locator("[data-setx=new]").wait_for()
                title, button = (self.page.locator(x).bounding_box() for x in ("#count", "[data-setx=new]"))
                self.assertGreaterEqual(button["y"] - title["y"] - title["height"], 6)


if __name__ == "__main__":
    unittest.main()
