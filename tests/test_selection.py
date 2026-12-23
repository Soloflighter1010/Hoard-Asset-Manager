"""Selecting several items (both pages): a tile's tick box, Ctrl/Cmd-click and Shift-click, Ctrl+A and Esc, Select for
touch screens, and what to do with them: the bar's menus, and the same menu on a right-click."""
import os
import tempfile
import threading
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path
from unittest import mock


from hoard import config, downloader, library, server, storage  # noqa: E402

try:
    from tests.test_packages import BROWSER
except ImportError:
    BROWSER = False


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Selecting(IsolatedTestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(Path(cls.tmp.name) / "data")})
        cls.env.start()
        root = Path(cls.tmp.name) / "dl"
        for key, name in (("1", "Boots"), ("2", "Hoodie"), ("3", "Rusk"), ("4", "Skirt")):
            folder = root / "Booth" / "Kitsu" / name
            folder.mkdir(parents=True)
            (folder / f"{name}.unitypackage").write_bytes(b"x")
            man = downloader.Manifest(root / "Booth")
            rec = man.record(key, "Kitsu", name)
            rec.update(name=name, creator="Kitsu")
            rec["files"]["f"] = {"path": f"{name}.unitypackage", "size": 1}
            man.save()
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True,
                                                       "ui": {}}, lan=False)   # (by name, whatever sort a test before kept)
        with cls.srv.lib.lock:   # the Library page's list (in memory only)
            cls.srv.lib.data["items"] = [library.item("booth", k, name=n, creator="Kitsu", url=f"https://booth.pm/ja/items/{k}")
                                         for k, n in (("1", "Boots"), ("2", "Hoodie"), ("3", "Rusk"), ("4", "Skirt"))]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        storage.close_all()
        cls.env.stop()
        cls.tmp.cleanup()

    def open(self, downloads=True):
        page = self.browser.new_page(viewport={"width": 1280, "height": 820})
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.goto(self.srv.entry_url())
        page.wait_for_function("() => localStorage.getItem('hoard-key')")
        if downloads:
            page.click("nav.apptabs a[href='/downloads']")
        page.locator("#grid .slot").first.wait_for()
        return page

    def chosen(self, page):
        return page.evaluate("chosenItems().map(a => a.name).sort()")

    def tearDown(self):
        self.assertEqual(getattr(self, "errors", []), [])

    def test_ctrl_and_shift_click(self):
        page = self.open()
        slots = page.locator("#grid .slot")
        slots.nth(0).click(modifiers=["Control"])
        self.assertTrue(page.locator("#bulk").is_visible(), "the bar, as soon as something's chosen")
        self.assertFalse(page.locator("#detail").is_visible(), "Ctrl-click chooses: it doesn't open")
        slots.nth(2).click(modifiers=["Shift"])
        self.assertEqual(page.locator("#bulkCount").inner_text(), "3 selected", "Shift-click: everything between")
        slots.nth(1).click(modifiers=["Control"])
        self.assertEqual(page.locator("#bulkCount").inner_text(), "2 selected", "Ctrl-click again: taken out")
        slots.nth(3).locator(".tick").click()
        self.assertEqual(page.locator("#bulkCount").inner_text(), "3 selected", "the tick box too")
        slots.nth(1).click()
        page.locator("#detail .d-name", has_text="Hoodie").wait_for()   # a plain click still opens it
        page.keyboard.press("Escape")   # (closes the details first)
        page.keyboard.press("Escape")
        self.assertFalse(page.locator("#bulk").is_visible(), "Esc: nothing chosen")
        page.close()

    def test_ctrl_a_and_select_all(self):
        page = self.open()
        page.locator("#grid .slot").first.focus()
        page.keyboard.press("Control+a")
        self.assertEqual(page.locator("#bulkCount").inner_text(), "4 selected")
        page.click("#bulkDone")
        self.assertFalse(page.locator("#bulk").is_visible())
        page.click("#selectBtn")   # Select (touch screens): every tap chooses
        page.locator("#grid .slot").nth(1).click()
        self.assertEqual(self.chosen(page), ["Hoodie"])
        page.click("#bulkAll")
        self.assertEqual(page.locator("#bulkCount").inner_text(), "4 selected")
        page.close()

    def test_right_click_menu(self):
        page = self.open()
        slots = page.locator("#grid .slot")
        slots.nth(0).click(modifiers=["Control"])
        slots.nth(1).click(modifiers=["Control"])
        slots.nth(1).click(button="right")   # on a chosen tile: the selection stays
        menu = page.locator(".selmenu")
        self.assertEqual(page.locator("#bulkCount").inner_text(), "2 selected")
        self.assertEqual(menu.locator(".selmenu-h").all_inner_texts(), ["Tags", "Sets", "Projects", "More"], "every group of the bar")
        page.keyboard.press("Escape")
        self.assertEqual(menu.count(), 0)
        slots.nth(3).click(button="right")   # on one not chosen: just that one, as file managers do
        self.assertEqual(self.chosen(page), ["Skirt"])
        page.keyboard.press("Escape")
        slots.nth(2).focus()   # the keyboard's way: the menu key
        page.keyboard.press("Shift+F10")
        self.assertEqual(page.evaluate("document.activeElement.textContent"), "Add a tag...", "the first item has the focus")
        page.keyboard.press("ArrowDown")
        self.assertEqual(page.evaluate("document.activeElement.textContent"), "Remove a tag...")
        page.close()

    def test_tag_from_the_menu(self):
        page = self.open()
        page.locator("#grid .slot").nth(0).click(modifiers=["Control"])
        page.locator("#grid .slot").nth(3).click(modifiers=["Control"])
        page.click("#bulkActs [data-group='Tags']")
        page.locator(".selmenu [role=menuitem]", has_text="Add a tag...").click()
        page.fill("dialog[open] #askName", "boots-and-skirts")
        page.locator("dialog[open] button", has_text="OK").click()
        page.get_by_text("Added #boots-and-skirts to 2 products.").wait_for()
        tagged = page.evaluate("DATA.assets.filter(a => a.tags.includes('boots-and-skirts')).map(a => a.name).sort()")
        self.assertEqual(tagged, ["Boots", "Skirt"])
        page.close()

    def test_the_library_page(self):
        page = self.open(downloads=False)
        page.locator("#grid .slot").first.click(modifiers=["Control"])
        self.assertEqual(page.locator("#bulkActs [data-main]").all_inner_texts(), ["Download"], "its main action")
        page.click("#bulkActs [data-group='More']")
        self.assertEqual(page.locator(".selmenu [role=menuitem] .selmenu-l").all_inner_texts(),
                         ["Archive", "Hide", "Remove from library", "Mark as 18+", "Delete downloaded files"])
        page.close()

    def test_more_says_what_each_does_and_remove_asks(self):
        """Beta testers took Remove for deleting what they'd bought, and were upset: each of More's actions says what
        it does under its name (and to a screen reader), and Remove from library says so and asks before it acts."""
        from hoard.marks import MarkStore
        page = self.open(downloads=False)
        page.locator("#grid .slot").first.click(modifiers=["Control"])
        page.click("#bulkActs [data-group='More']")
        remove = page.locator(".selmenu [role=menuitem]", has_text="Remove from library")
        hint = remove.locator(".selmenu-hint").inner_text()
        self.assertIn("Nothing is deleted", hint)
        self.assertEqual(page.evaluate("id => document.getElementById(id).textContent", remove.get_attribute("aria-describedby")), hint,
                         "said to a screen reader, as its description")
        for item in ("Archive", "Hide", "Mark as 18+", "Delete downloaded files"):
            with self.subTest(item):
                self.assertTrue(page.locator(".selmenu [role=menuitem]", has_text=item).locator(".selmenu-hint").inner_text())
        before = set(MarkStore().keys("removed"))
        remove.click()
        asked = page.locator("dialog[open]")
        self.assertIn("Nothing is deleted from your store or your disk", asked.inner_text())
        asked.locator("button", has_text="Don't remove").click()
        page.wait_for_timeout(300)
        self.assertEqual(set(MarkStore().keys("removed")), before, "kept, when you say so")
        page.close()

    def test_quit_hoard_in_the_menu(self):
        """Users who keep Hoard running when its window closes asked for Quit Hoard in the Menu: there in Hoard's own
        window while closing it keeps Hoard running, and not otherwise (closing the window quits it then)."""
        quit_was, close_was = self.srv.quit_app, self.srv.cfg.get("close_to_taskbar", True)
        self.addCleanup(setattr, self.srv, "quit_app", quit_was)
        self.addCleanup(self.srv.cfg.update, close_to_taskbar=close_was)
        quits = []
        self.srv.quit_app = lambda: quits.append(1)
        for keeps_running, shown in ((True, True), (False, False)):
            with self.subTest(keeps_running=keeps_running):
                self.srv.cfg["close_to_taskbar"] = keeps_running
                page = self.open(downloads=False)
                page.click("#menuBtn")
                self.assertEqual(page.locator("#menuQuit").is_visible(), shown)
                if shown:
                    page.click("#menuQuit")
                    page.get_by_text("Hoard has stopped").wait_for()
                    for _ in range(30):
                        if quits:
                            break
                        page.wait_for_timeout(100)
                    self.assertEqual(quits, [1])
                page.close()

    def test_menus_stay_on_screen_at_the_largest_text_size(self):
        """Text size zooms the whole page: a menu placed by the window's pixels went off it at 130% and up (the
        page's own pixels are bigger). Right-clicking the last tile, and the bar's last menu, at Largest."""
        inside = """sel => { const r = document.querySelector(sel).getBoundingClientRect();
            return r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1; }"""
        page = self.open()
        page.evaluate("applyDisplay({ ...DATA.display, text_size: 150 })")
        page.wait_for_function("() => !document.getElementById('splash')")
        x, y = page.evaluate("""() => { const s = [...document.querySelectorAll('#grid .slot')].pop(); s.scrollIntoView({ block: 'end' });
            const r = s.getBoundingClientRect(); return [r.left + r.width * .8, r.top + r.height * .8]; }""")
        page.mouse.click(x, y, button="right")
        page.locator(".selmenu").wait_for()
        self.assertTrue(page.evaluate(inside, ".selmenu"), "the right-click menu, on screen")
        self.assertLess(abs(page.evaluate("document.querySelector('.selmenu').getBoundingClientRect().left") - x), 2,
                        "at the pointer, as at any size")
        page.keyboard.press("Escape")
        page.evaluate("() => { if (!chosenItems().length) { toggleSelected(T.id(T.shown()[0])); markSelected(); } }")
        page.locator("#bulkActs [data-group]").last.click()
        self.assertTrue(page.evaluate(inside, ".selmenu"), "the bar's menu, on screen")
        page.close()

    def test_the_tick_and_the_downloaded_mark_side_by_side(self):
        """The Library's downloaded mark and the selection tick both live in a tile's top-right corner: the tick
        showed on top of the mark when pointing at a tile, as it does when one's chosen, the mark moves beside it."""
        apart = """() => { const s = document.querySelector('#grid .slot'), a = s.querySelector('.tick').getBoundingClientRect(),
            b = s.querySelector('.ondisk-mark').getBoundingClientRect();
            return getComputedStyle(s.querySelector('.tick')).display !== 'none' && (a.left >= b.right || b.left >= a.right); }"""
        page = self.open(downloads=False)
        page.wait_for_function("() => !document.getElementById('splash')")
        page.locator("#grid .slot").first.hover()
        page.wait_for_function(apart)   # pointing at it
        page.locator("#grid .slot").first.click(modifiers=["Control"])
        page.mouse.move(2, 2)
        page.wait_for_function(apart)   # chosen
        page.close()


if __name__ == "__main__":
    unittest.main()
