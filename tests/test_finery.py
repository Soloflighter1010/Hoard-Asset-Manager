"""The themes with art of their own (hoard/web/finery.css, issue #674: Catacomb, and Paws and Bows), on the real page:
drawn where they should be, over nothing you read or press, and gone when your computer asks for plainer pages."""
from __future__ import annotations

import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, library, server

try:
    from tests.test_packages import BROWSER
except Exception:   # (no Playwright here)
    BROWSER = False

NAMES = ["Moonlit Hoodie", "Rusk Avatar", "Cosy Cabin", "Glitter Eyes", "Star Earrings", "Winter Coat"]


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class OnThePage(IsolatedTestCase):
    """Both themes on the Library, wide and on a phone."""

    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        super().setUpClass()
        tmp = Path(tempfile.mkdtemp())
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        cls.addClassCleanup(env.stop)
        (tmp / "dl").mkdir()
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(tmp / "dl"), "setup_done": True,
                                                      "ui": {"toured": True}}, lan=False)
        cls.srv.lib.replace_store("booth", [library.item("booth", str(n), name=name, creator="Kitsu") for n, name in enumerate(NAMES)])
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.srv.server_close)
        cls.addClassCleanup(cls.srv.shutdown)
        pw = sync_playwright().start()
        cls.addClassCleanup(pw.stop)
        cls.browser = pw.chromium.launch()
        cls.addClassCleanup(cls.browser.close)

    def open(self, theme: str, width: int = 1360, mode: str = "dark", **more):
        """The Library in a theme, its products drawn; and what its script complained of (to be nothing)."""
        self.srv.cfg["display"] = {"theme": theme, "mode": mode, "seasonal": False}
        page = self.browser.new_page(viewport={"width": width, "height": 860}, **more)
        self.addCleanup(page.close)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(self.srv.entry_url())
        page.locator(".grid .slot").nth(len(NAMES) - 1).wait_for()
        return page, errors

    def test_drawn_clear_of_what_you_read_and_press(self):
        """What hangs from the bar ends above the first thing under it, the page isn't made wider, and a click where
        the footer's picture is goes to the page behind it."""
        for theme, shape in (("catacomb", "drips"), ("paws", "paws")):
            for width in (1360, 700, 420):
                page, errors = self.open(theme, width)
                got = page.evaluate("""() => {
                  const bar = document.querySelector('.bar'), after = getComputedStyle(bar, '::after');
                  const under = [...document.querySelectorAll('.shelf :is(button, select, input, label)')].filter(e => e.offsetParent)
                    .map(e => e.getBoundingClientRect().top);
                  const foot = document.querySelector('.foot'), pic = getComputedStyle(foot, '::before');
                  foot.scrollIntoView({block: 'center'});
                  const f = foot.getBoundingClientRect(), hit = document.elementFromPoint(f.right - 60, f.top - 30);
                  const last = Math.max(...[...document.querySelectorAll('.grid .slot')].map(e => e.getBoundingClientRect().bottom));
                  return { shape: document.documentElement.dataset.shape, drawn: after.maskImage.startsWith('url("data:image/svg+xml'),
                           ends: bar.getBoundingClientRect().bottom + parseFloat(after.height), under: Math.min(...under),
                           sideways: document.documentElement.scrollWidth - innerWidth, picture: pic.backgroundImage.startsWith('url("data:image/svg+xml'),
                           hit: !!hit && !foot.contains(hit), room: f.top - parseFloat(pic.height) - last };
                }""")
                at = f"{theme} at {width}"
                self.assertEqual((got["shape"], got["drawn"], got["picture"], got["hit"]), (shape, True, True, True), at)
                self.assertLessEqual(got["ends"], got["under"] + 1, f"{at}: the edge runs over what's under the bar")
                self.assertLessEqual(got["sideways"], 0, f"{at}: wider than the window")
                self.assertGreaterEqual(got["room"], 0, f"{at}: the footer's picture is over the products")
                self.assertEqual(errors, [], at)

    def test_an_empty_page_has_the_picture_once(self):
        """With nothing to show, the picture is over the words that say so, and not on the footer too."""
        for theme in ("catacomb", "paws"):
            page, _ = self.open(theme)
            page.fill(".bar .search input", "nothing is called this")
            page.locator("#empty h2").wait_for()
            drawn = page.evaluate("""() => ['#empty', '.foot'].map(w => { const s = getComputedStyle(document.querySelector(w), '::before');
                                       return s.display !== 'none' && s.backgroundImage.startsWith('url'); })""")
            self.assertEqual(drawn, [True, False], theme)

    def test_ticks_are_boxes_still(self):
        """A tick is a skull or a paw print, in a box that's still one: it's as big as it was, ticks with a click and
        with the space bar, and is the system's own in forced colours."""
        for theme in ("catacomb", "paws"):
            page, _ = self.open(theme)
            page.evaluate("""() => { const l = document.createElement('label'); l.innerHTML = '<input type="checkbox" id="probe"> Probe';
                                     document.querySelector('main').prepend(l); }""")
            box = page.locator("#probe")
            tick = "() => getComputedStyle(document.getElementById('probe'), '::before').maskImage.startsWith('url')"
            self.assertFalse(page.evaluate(tick))
            box.click()
            self.assertTrue(box.is_checked())
            self.assertTrue(page.evaluate(tick), theme)
            self.assertGreaterEqual(box.bounding_box()["width"], 13)
            box.press("Space")
            self.assertFalse(box.is_checked())
            page.emulate_media(forced_colors="active")
            self.assertEqual(box.evaluate("e => getComputedStyle(e).appearance"), "auto")
            for where in (".bar", "body"):
                self.assertEqual(page.evaluate(f"getComputedStyle(document.querySelector('{where}'), '{'::after' if where == '.bar' else '::before'}').display"),
                                 "none", f"{theme}: forced colours, {where}")

    def test_switches_stay_switches_and_windows_stay_square(self):
        """Settings' and setup's on/off switches aren't ticks; a tick box that can't be changed looks it; and Projects,
        as wide as Hoard, has square corners."""
        looks = """() => { const add = h => { const d = document.createElement('div'); d.innerHTML = h; document.body.append(d); return d.querySelector('input, section'); };
          const css = (e, p) => getComputedStyle(e, p), r = {};
          for (const [k, h] of [['role', '<input type="checkbox" role="switch" checked>'], ['toggle', '<label class="set-toggle"><input type="checkbox" checked></label>'],
                                ['tick', '<input type="checkbox" checked>']]) { const e = add(h); r[k] = css(e, '::before').maskImage || css(e, '::before').webkitMaskImage; }
          r.disabled = css(add('<input type="checkbox" disabled>')).opacity;
          r.projects = css(add('<section class="projects win"></section>')).borderRadius; return r; }"""
        for theme in ("catacomb", "paws"):
            page, _ = self.open(theme)
            got = page.evaluate(looks)
            self.assertEqual((got["role"], got["toggle"]), ("none", "none"), f"{theme}: a switch has a tick in it")
            self.assertTrue(got["tick"].startswith("url"), theme)
            self.assertEqual((got["disabled"], got["projects"]), ("0.5", "0px"), theme)

    def test_still_with_reduce_motion(self):
        """Point at the bar and ink drops from it, but not with Reduce motion, in Hoard's settings or the system's."""
        falls = "() => getComputedStyle(document.querySelector('.bar'), '::before').animationName"
        page, _ = self.open("catacomb")
        page.locator(".bar .brand").hover()
        self.assertEqual(page.evaluate(falls), "fine-drop")
        page.evaluate("document.body.classList.add('less-motion')")
        self.assertEqual(page.evaluate(falls), "none")
        page, _ = self.open("catacomb", reduced_motion="reduce")
        page.locator(".bar .brand").hover()
        self.assertEqual(page.evaluate(falls), "none")

    def test_the_mascot_dresses_up_and_changes_back(self):
        """Its fringe in Catacomb, its bow in Paws and Bows, and neither in Hoard's own theme."""
        worn = """() => Object.fromEntries(['fringe', 'tears', 'bow'].map(p => [p,
          getComputedStyle(document.querySelector('.bar .hm .hm-wear-' + p)).display !== 'none']))"""
        for theme, has in (("catacomb", {"fringe": True, "tears": True, "bow": False}), ("paws", {"fringe": False, "tears": False, "bow": True}),
                           ("hoard", {"fringe": False, "tears": False, "bow": False})):
            page, _ = self.open(theme)
            page.locator(".bar .hm").wait_for()
            self.assertEqual(page.evaluate(worn), has, theme)


if __name__ == "__main__":
    unittest.main()
