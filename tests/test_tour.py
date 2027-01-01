"""The tour: offered once in the Library, then walked through on your own items, from the Library on to Downloads,
each step that asks you to try something going on once you have; and from Settings, any time."""
import os
import re
import tempfile
import threading
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path
from unittest import mock


from hoard import config, downloader, library, server  # noqa: E402
from tests.browsing import menu  # noqa: E402

try:
    from tests.test_packages import BROWSER
except ImportError:
    BROWSER = False

NAMES = (("1", "Boots"), ("2", "Hoodie"), ("3", "Rusk"), ("4", "Skirt"))


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Tour(IsolatedTestCase):
    def setUp(self):
        from playwright.sync_api import sync_playwright
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(Path(self.tmp.name) / "data")})
        env.start()
        self.addCleanup(env.stop)
        self.root = Path(self.tmp.name) / "dl"
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        self.browser = self.pw.chromium.launch()
        self.addCleanup(self.browser.close)

    def serve(self, downloaded=True, features=None):
        root = self.root
        for key, name in NAMES if downloaded else ():
            folder = root / "Booth" / "Kitsu" / name
            folder.mkdir(parents=True)
            (folder / f"{name}.unitypackage").write_bytes(b"x")
            man = downloader.Manifest(root / "Booth")
            rec = man.record(key, "Kitsu", name)
            rec.update(name=name, creator="Kitsu")
            rec["files"]["f"] = {"path": f"{name}.unitypackage", "size": 1}
            man.save()
        root.mkdir(parents=True, exist_ok=True)
        ui = {"features": features} if features else {}   # (features: the parts of Hoard turned off)
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True, "ui": ui}, lan=False)
        with self.srv.lib.lock:   # in memory only
            self.srv.lib.data["items"] = [library.item("booth", k, name=n, creator="Kitsu", url=f"https://booth.pm/ja/items/{k}")
                                          for k, n in NAMES]
            self.srv.lib.data["stores"]["booth"] = {"count": 4, "error": None}
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def open(self):
        page = self.browser.new_page(viewport={"width": 1280, "height": 860})
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.goto(self.srv.entry_url())
        page.wait_for_function("() => localStorage.getItem('hoard-key')")
        page.locator("#grid .slot").first.wait_for()
        return page

    def title(self, page, text):
        page.locator(".tour-card #tourTitle", has_text=text).wait_for(timeout=5000)

    def nxt(self, page):
        page.click('.tour-card [data-tour="next"]')

    def picked(self, page):
        return page.locator(".tour-card #tourBody strong").inner_text()

    def test_offered_then_walked_through(self):
        self.serve()
        page = self.open()
        note = page.locator("#tourNote")
        note.wait_for()
        note.get_by_role("button", name="Take the tour").click()
        self.title(page, "A quick tour of Hoard")
        self.assertIn("4 items from Booth", page.locator("#tourBody").inner_text(), "your own library")
        self.assertFalse(note.is_visible())
        self.nxt(page)
        self.title(page, "Your stores")
        page.wait_for_function("""() => {   // the ring round the store tabs (once it's moved there)
            const r = document.querySelector(".tour-ring").getBoundingClientRect(), t = $("#storeSeg").getBoundingClientRect();
            return Math.abs(r.left + 6 - t.left) < 2 && Math.abs(r.width - 12 - t.width) < 2; }""", timeout=3000)
        self.nxt(page)
        self.title(page, "Search")
        page.fill("#q", self.picked(page))
        self.title(page, "Open one")   # typing went on by itself
        self.assertEqual(page.input_value("#q"), "", "and the search is cleared for the next step")
        name = self.picked(page)
        page.locator("#grid .slot", has_text=name).click()
        self.title(page, "Its details")
        self.nxt(page)
        self.title(page, "Choose several")
        page.locator("#grid .slot").nth(0).click(modifiers=["Control"])
        page.locator("#grid .slot").nth(1).click(modifiers=["Control"])
        self.title(page, "Do it to all of them")
        self.nxt(page)
        self.assertFalse(page.locator("#bulk").is_visible(), "let go of them")
        self.title(page, "Archive, Removed and Hidden")
        self.nxt(page)
        self.title(page, "Sync")
        self.nxt(page)
        self.title(page, "On to your downloads")
        page.click('.apptabs a[href="/downloads"]')   # on to the other page: the tour carries on there
        self.title(page, "Your downloads")
        self.assertIn("4 products", page.locator("#tourBody").inner_text())
        self.assertFalse(page.locator('.tour-card [data-tour="back"]').is_visible(), "no Back to the other page")
        self.nxt(page)
        self.title(page, "Open one")
        name = self.picked(page)
        page.locator("#grid .slot", has_text=name).click()
        self.title(page, "Look inside")
        page.locator('#detail [data-act="inside"]').click()
        self.title(page, "Search inside")
        self.nxt(page)
        self.assertTrue(page.locator("#insideWin").is_hidden(), "closed on the way out")
        self.title(page, "What it needs")   # (the sample's packages aren't read yet: it says Hoard reads them)
        page.screenshot(path=os.environ.get("TOUR_SHOT", os.devnull + ".png") if os.environ.get("TOUR_SHOT") else None) if os.environ.get("TOUR_SHOT") else None
        self.nxt(page)
        self.title(page, "Tags")
        page.fill("#tagInput", "tour-tag")
        page.locator('#detail [data-act="addtyped"]').click()
        self.title(page, "Sets and Wishlists")
        page.click('#storeSeg [data-store="Sets"]')   # opened: its wishlists and Mix and match are shown there
        self.title(page, re.compile(r"^Wishlists$"))   # (not "Sets and Wishlists", which has_text would match too)
        self.nxt(page)
        self.title(page, "Mix and match")
        self.nxt(page)
        page.wait_for_function("() => !inSets()")   # back to every store on the way out
        self.title(page, "Asset updates")
        self.nxt(page)
        self.title(page, "Disk space")
        page.click('#views [data-view="space"]')
        self.title(page, "Free some room")
        self.nxt(page)
        page.wait_for_function("() => state.view === 'downloads'")
        for step in ("Local", "Projects", "Tasks", "Menu"):   # (the Menu: Tags, Rescan and Settings)
            self.title(page, step)
            self.nxt(page)
        self.title(page, "That's the tour")
        self.nxt(page)
        page.get_by_text("Take the tour again any time, from Settings.").wait_for()
        self.assertEqual(page.locator(".tour-card").count(), 0)
        self.assertTrue(self.srv.cfg["ui"]["toured"], "offered no more")
        self.assertEqual(self.errors, [])
        page.close()
        page = self.open()
        page.wait_for_timeout(500)
        self.assertFalse(page.locator("#tourNote").is_visible(), "not offered again")
        page.close()

    def test_the_mascot_teaches_each_step(self):
        """6.0 beta 3's notes (issue #634): the mascot is the tour's teacher, beside each step's words in a pose for what
        it's about (it pops out to say hello, reads beside Your stores, and cheers at the end), a picture only, and
        still with Reduce motion. The setup assistant has it too, a pose for each step."""
        self.serve()
        page = self.open()
        page.evaluate("tourStart()")
        teacher = page.locator(".tour-card .hm-teacher")
        pose = lambda: teacher.locator(".hm").get_attribute("data-pose")   # noqa: E731
        self.title(page, "A quick tour of Hoard")
        self.assertEqual((pose(), teacher.get_attribute("aria-hidden")), ("new", "true"), "hello, and a picture only")
        box, card = teacher.bounding_box(), page.locator(".tour-card").bounding_box()
        self.assertTrue(card["x"] <= box["x"] and box["x"] + box["width"] <= card["x"] + card["width"] + 1, "in the card")
        shots = os.environ.get("HOARD_SHOTS")
        if shots:   # (once the splash has gone, and the card has come to rest)
            page.wait_for_function("() => { const s = document.getElementById('splash'); return !s || s.hidden || !s.isConnected; }")
            page.wait_for_timeout(900)
            page.screenshot(path=f"{shots}/tour-teacher-welcome.png")
        self.nxt(page)
        self.title(page, "Your stores")
        self.assertEqual(pose(), "reading")
        page.evaluate("() => { TOUR.i = TOUR.steps.length - 1; tourDraw(); }")
        page.locator(".tour-card .hm-teacher .hm[data-pose='success']").wait_for()
        if shots:
            page.wait_for_timeout(900)
            page.screenshot(path=f"{shots}/tour-teacher-end.png")
        page.evaluate("() => document.body.classList.add('less-motion')")
        moving = page.evaluate("() => document.querySelector('.tour-card .hm-teacher .hm').getAnimations({ subtree: true }).length")
        self.assertEqual(moving, 0, "still with Reduce motion")
        page.evaluate("() => { document.body.classList.remove('less-motion'); tourEnd && tourEnd(); }")
        for step, want in (("welcome", "new"), ("stores", "reading"), ("folder", "catch"), ("done", "success")):
            with self.subTest(step=step):
                page.evaluate("s => openSetup().then(() => { SETUP.step = setupSteps().indexOf(s); renderSetup(); })", step)
                page.locator(f"#setupBody .hm-teacher .hm[data-pose='{want}']").wait_for(timeout=5000)
                if shots and step == "welcome":
                    page.screenshot(path=f"{shots}/setup-teacher-welcome.png")
        self.assertEqual(self.errors, [])

    def test_not_now_and_from_settings(self):
        self.serve()
        page = self.open()
        page.locator("#tourNote").get_by_role("button", name="Not now").click()
        self.assertFalse(page.locator("#tourNote").is_visible())
        for _ in range(100):   # (kept once Hoard has it: the page has nothing waiting from the moment it's sent)
            if self.srv.cfg["ui"].get("toured"):
                break
            page.wait_for_timeout(50)
        self.assertTrue(self.srv.cfg["ui"].get("toured"))
        menu(page, "#settingsBtn")
        page.click("#tourAgain")
        self.title(page, "A quick tour of Hoard")
        self.assertTrue(page.locator("#settingsPanel").is_hidden())
        self.nxt(page)
        self.title(page, "Your stores")
        page.click('.tour-card [data-tour="back"]')
        self.title(page, "A quick tour of Hoard")
        page.click('.tour-card [data-tour="end"]')
        self.assertEqual(page.locator(".tour-card").count(), 0)
        self.assertEqual(page.locator(".tour-ring").count(), 0)
        page.goto(self.srv.entry_url().replace("/#", "/downloads#", 1))   # and from Downloads' Settings: in the Library
        page.locator("#grid .slot").first.wait_for()
        menu(page, "#settingsBtn")
        page.click("#tourAgain")
        self.title(page, "A quick tour of Hoard")
        self.assertEqual(self.errors, [])
        page.close()

    def test_trying_it_says_so_before_going_on(self):
        """The first-time tester: a step that asks you to try something went on by itself a moment after you had,
        with nothing said in between. It says it's done, then goes on."""
        self.serve()
        page = self.open()
        page.locator("#tourNote").get_by_role("button", name="Take the tour").click()
        self.title(page, "A quick tour of Hoard")
        self.nxt(page)
        self.nxt(page)
        self.title(page, "Search")
        self.assertEqual(page.locator("#tourTry").inner_text(), "Try it, and the tour goes on by itself.")
        page.fill("#q", self.picked(page))
        page.locator("#tourTry.done", has_text="Done: on to the next step.").wait_for(timeout=3000)
        self.title(page, "Open one")
        self.assertFalse(page.locator("#tourTry").evaluate("p => p.classList.contains('done')"), "not on the next step")
        self.assertEqual(self.errors, [])
        page.close()

    def test_skip_on_sets_shows_its_steps_and_back_comes_back_to_them(self):
        """The first-time tester: Wishlists and Mix and match were never shown. Skip on Sets and Wishlists passed them
        both by, and Back from Asset updates went past them to Sets and Wishlists. Skip opens Sets and Wishlists to
        show them, Back comes back to each, and Back to Sets and Wishlists closes it again (or it would go on by
        itself)."""
        self.serve()
        page = self.open()
        page.locator("#tourNote").get_by_role("button", name="Take the tour").click()
        self.title(page, "A quick tour of Hoard")
        page.evaluate("tourShow(TOUR.steps.findIndex(s => s.id === 'to-downloads'), 1)")
        self.nxt(page)
        self.title(page, "Your downloads")
        page.evaluate("tourShow(TOUR.steps.findIndex(s => s.id === 'sets'), 1)")
        self.title(page, "Sets and Wishlists")
        self.assertEqual(page.locator('.tour-card [data-tour="next"]').inner_text(), "Skip")
        self.nxt(page)
        self.title(page, re.compile(r"^Wishlists$"))
        self.assertTrue(page.evaluate("inSets()"), "opened for you")
        self.nxt(page)
        self.title(page, "Mix and match")
        self.nxt(page)
        self.title(page, "Asset updates")
        page.wait_for_function("() => !inSets()")
        back = '.tour-card [data-tour="back"]'
        page.click(back)
        self.title(page, "Mix and match")
        self.assertTrue(page.evaluate("inSets()"))
        page.click(back)
        self.title(page, re.compile(r"^Wishlists$"))
        page.click(back)
        self.title(page, "Sets and Wishlists")
        page.wait_for_function("() => !inSets()")
        page.wait_for_timeout(1500)
        self.assertEqual(page.locator(".tour-card #tourTitle").inner_text(), "Sets and Wishlists", "still there: not gone on")
        self.assertEqual(self.errors, [])
        page.close()

    def test_nothing_downloaded_yet(self):
        """Steps about what you don't have yet are passed by, and the tour says what Downloads will hold."""
        self.serve(downloaded=False)
        page = self.open()
        page.locator("#tourNote").get_by_role("button", name="Take the tour").click()
        self.title(page, "A quick tour of Hoard")
        page.evaluate("tourShow(TOUR.steps.findIndex(s => s.id === 'to-downloads'), 1)")
        self.nxt(page)
        self.title(page, "Your downloads")
        self.assertIn("Nothing's downloaded yet", page.locator("#tourBody").inner_text())
        self.assertTrue(page.locator(".tour-card").evaluate("c => c.classList.contains('middle')"), "nothing to point at")
        self.nxt(page)
        self.title(page, "Sets")   # no item to open, look inside or tag
        self.assertEqual(self.errors, [])
        page.close()

    def test_parts_turned_off_are_left_out(self):
        """With Sets and Wishlists, Local and Projects turned off in Features, the tour has no steps for them (their tabs
        aren't there to point at), and its count of steps doesn't count them."""
        self.serve(downloaded=False, features={"sets": False, "local": False, "projects": False})
        page = self.open()
        page.locator("#tourNote").get_by_role("button", name="Take the tour").click()
        self.title(page, "A quick tour of Hoard")
        ids = page.evaluate("TOUR.steps.map(s => s.id)")
        for gone in ("sets", "wishlists", "mix", "local", "projects"):
            self.assertNotIn(gone, ids)
        self.assertIn("tasks", ids)
        self.assertEqual(page.locator(".tour-card #tourN").inner_text(), f"1 of {len(ids)}")
        page.evaluate("tourShow(TOUR.steps.findIndex(s => s.id === 'to-downloads'), 1)")
        self.nxt(page)
        self.title(page, "Your downloads")
        self.nxt(page)
        self.title(page, "Asset updates")   # straight on: no Sets and Wishlists step
        self.assertEqual(self.errors, [])
        page.close()

    def test_slow_enough_to_follow(self):
        """Issue #265: between steps the ring moves to what's next (slowly enough to follow) and the card shows a moment
        later, once it's there; with Reduce motion, at once."""
        self.serve()
        page = self.open()
        page.evaluate("tourStart(TOUR.steps.findIndex(s => s.id === 'stores'))")
        self.title(page, "")
        self.assertFalse(page.evaluate("document.querySelector('.tour-card').classList.contains('tour-wait')"), "the first: at once")
        self.assertGreaterEqual(page.evaluate("parseFloat(getComputedStyle(document.querySelector('.tour-ring')).transitionDuration)"), .5)
        self.nxt(page)
        self.assertTrue(page.evaluate("document.querySelector('.tour-card').classList.contains('tour-wait')"), "the card waits")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.tour-card')).opacity"), "0")
        page.wait_for_function("() => !document.querySelector('.tour-card.tour-wait')", timeout=3000)
        page.evaluate("document.body.classList.add('less-motion')")   # (Settings' Reduce motion)
        self.nxt(page)
        self.assertFalse(page.evaluate("document.querySelector('.tour-card').classList.contains('tour-wait')"), "Reduce motion: at once")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.tour-ring')).transitionDuration"), "0s")
        self.assertEqual(self.errors, [])
        page.close()

    def test_on_a_phone_each_part_shows_above_the_card(self):
        """The card's along a phone's foot. It covered Tags' box to type in, Wishlists' buttons were looked for before they
        were drawn, and Archive, Asset updates and Disk space were behind Filters, with nothing to try."""
        self.serve()
        page = self.open()
        page.emulate_media(reduced_motion="reduce")   # (each step shown at once)
        page.set_viewport_size({"width": 390, "height": 844})
        page.evaluate("() => tourStart(0)")
        seen, whole = [], {"choose", "downloads"}   # (the grid: too tall for any screen)
        for _ in range(40):
            page.wait_for_function("""whole => { if (TOUR.i < 0) return true;
                const s = TOUR.steps[TOUR.i], card = TOUR.card.getBoundingClientRect(), r = TOUR.ring.getBoundingClientRect();
                if (!s.at) return TOUR.ring.classList.contains('none');
                return !TOUR.ring.classList.contains('none') && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.height > 12 &&
                    (whole.includes(s.id) || r.bottom <= card.top); }""", arg=[*whole])
            step = page.evaluate("() => TOUR.i < 0 ? null : TOUR.steps[TOUR.i].id")
            if step is None:
                break
            seen.append(step)
            page.evaluate("() => tourMove('next')")   # (On to your downloads goes to the other page)
            page.wait_for_function("was => typeof TOUR === 'object' && (TOUR.i < 0 || TOUR.steps[TOUR.i].id !== was)", arg=step)
        for step in ("views", "tags", "wishlists", "mix", "updates", "space", "projects", "end"):
            self.assertIn(step, seen)
        self.assertFalse(page.evaluate("() => $('#filters').classList.contains('open')"), "Filters are put away again")
        self.assertEqual(self.errors, [])

    def test_on_screen_at_the_largest_text_size(self):
        """Text size zooms the whole page: the card and its ring were placed by the window's pixels, so at 130% and up
        they landed past the target, the card off the window's edge."""
        inside = """sel => { const r = document.querySelector(sel).getBoundingClientRect();
            return r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1; }"""
        self.serve()
        page = self.open()
        page.evaluate("applyDisplay({ ...DATA.display, text_size: 150 })")
        for step in ("stores", "search", "sync", "views"):
            page.evaluate("id => TOUR.i < 0 ? tourStart(TOUR.steps.findIndex(s => s.id === id)) : tourShow(TOUR.steps.findIndex(s => s.id === id), 1)", step)
            page.wait_for_function("() => !document.querySelector('.tour-card.tour-wait')")   # (the ring moves there,
            page.wait_for_timeout(800)                                                         # then the card: #265)
            self.assertTrue(page.evaluate(inside, ".tour-card"), f"{step}: the card on screen")
            ring, target = page.evaluate("""id => [document.querySelector('.tour-ring').getBoundingClientRect(),
                tourTarget(TOUR.steps.find(s => s.id === id))[0].getBoundingClientRect()].map(r => [r.left, r.top])""", step)
            self.assertLess(abs(ring[0] + 6 - target[0]), 3, f"{step}: the ring round its part")
            self.assertLess(abs(ring[1] + 6 - target[1]), 4, step)
        page.close()


if __name__ == "__main__":
    unittest.main()


class HelpAtTheEnd(IsolatedTestCase):
    """Where the tour sends you for the rest: Hoard's guides on its website, a link in its last step and Help in the Menu."""

    def test_the_last_step_links_to_the_guides_and_the_menu_has_help(self):
        """The last step said "Hoard's wiki has the rest" with no link, and the Menu had no way to it. Now the Menu has
        Help, which opens the guides on Hoard's website, and the last step's words link to the same page."""
        import json
        import shutil
        import subprocess
        web = Path(server.__file__).parent / "web"
        html = (web / "library.html").read_text(encoding="utf-8")
        menu_html = html[html.index('<div id="barMenu"'):html.index('<div class="barmenu-links"')]
        help_link = re.search(r'<a id="helpLink" href="([^"]+)" target="_blank" rel="noopener noreferrer"[^>]*>Help</a>', menu_html)
        self.assertIsNotNone(help_link, "Help is in the Menu, beside Settings")
        self.assertEqual(help_link.group(1), "https://hoard.furryup.link/docs/")
        node = shutil.which("node")
        if not node:
            self.skipTest("needs Node.js")
        page = (web / "shared.js").read_text(encoding="utf-8")
        end = re.search(r'^  (\{ id: "end",.*?\}),\n\];$', page, re.S | re.M).group(1)
        # (its words as parts, for ui/TourCard.svelte: the link is one of them)
        script = ("const tr = k => k, tourSay = (...said) => [{ text: said.join(' ') }];\n"
                  f"const $ = () => ({{ href: {json.dumps(help_link.group(1))} }});\n"
                  f"const step = {end};\nconsole.log(JSON.stringify(step.body()));")
        body = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)
        self.assertIn({"href": help_link.group(1), "text": "Hoard's guides"}, body)
        self.assertIn("Help, in the Menu", "".join(p["text"] for p in body))
        card = (Path(server.__file__).parent.parent / "ui" / "TourCard.svelte").read_text(encoding="utf-8")
        self.assertIn('<a href={p.href} target="_blank" rel="noopener noreferrer">{p.text}</a>', card)
