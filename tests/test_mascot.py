"""Hoard's mascot (hoard/web/mascot.js and mascot.css): the heap's gold box, alive, in the bar as what Hoard is doing.
A pose for each kind of work, red with a "!" when something went wrong until its list is looked at (with a support
report to make), a few running about the splash, and all of it still with Reduce motion."""
import http.client
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from tests.installed import needs
from tests.isolation import IsolatedTestCase

from hoard import config, diagnostics, safety, server

try:
    from tests.test_packages import BROWSER
except ImportError:
    BROWSER = False

REPO = Path(__file__).resolve().parent.parent


class ThePage(IsolatedTestCase):
    def test_served_with_the_page(self):
        """Its script and styles are in the one page Hoard serves, its button beside the logo."""
        page = server.page_source("library.html", {"display": {}})
        self.assertIn(b"function mascotStatus(st)", page)
        self.assertIn(b'.hm[data-pose="error"]', page)
        self.assertIn(b'<button id="mascot" class="mascot" type="button">', page)
        self.assertLess(page.index(b'class="brand"'), page.index(b'id="mascot"'), "beside the logo, after it")
        self.assertNotIn(b'data-motion="less"', page)

    def test_still_from_the_first_moment_with_reduce_motion(self):
        """Reduce motion is on the page before its settings are read, so none run about the splash even briefly."""
        self.assertIn(b'data-motion="less"', server.page_source("library.html", {"display": {"reduce_motion": True}}))

    def test_every_pose_holds_still(self):
        """Each moving rule has a still one: Reduce motion (the system's, or Hoard's body.less-motion) stops them all."""
        css = (REPO / "hoard" / "web" / "mascot.css").read_text("utf-8")
        self.assertIn("@media (prefers-reduced-motion: reduce) { .hm, .hm * { animation: none !important; } }", css)
        js = (REPO / "hoard" / "web" / "mascot.js").read_text("utf-8")
        for pose in json.loads(js.split("const MASCOT_POSES = ")[1].split(";")[0]):
            if pose != "idle":
                self.assertIn(f'.hm[data-pose="{pose}"]', css, pose)


class WhatItReads(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "downloads"
        root.mkdir()
        cfg = {**config.load_config(), "root": str(root), "setup_done": True}
        self.srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False, config_path=Path(tmp.name) / "config.json")
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def get(self, path):
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=30)
        conn.request("GET", path, headers={safety.ACCESS_HEADER: self.srv.key})
        response = conn.getresponse()
        data = json.loads(response.read().decode("utf-8"))
        conn.close()
        self.assertEqual(response.status, 200, path)
        return data

    def test_status_says_how_many_problems_and_what_runs_in_the_background(self):
        before = self.get("/api/status")
        self.assertIsInstance(before["background"], list)
        self.assertIsInstance(before["incidents"], int)
        diagnostics.record_note(area="test", message="something broke")
        self.assertEqual(self.get("/api/status")["incidents"], before["incidents"] + 1)

    def test_the_problems_since_it_opened_sanitized_with_no_traceback(self):
        secret = str(Path.home() / "My Private Folder" / "avatar.unitypackage")
        try:
            raise OSError(f"couldn't write {secret}")
        except OSError as e:
            recorded = diagnostics.record_exception(e, area="job", task="download", store="booth")
        problems = self.get("/api/diagnostics/problems")["problems"]
        got = next(p for p in problems if p["id"] == recorded["id"])
        self.assertEqual((got["task"], got["store"], got["type"]), ("download", "booth", "OSError"))
        self.assertNotIn("traceback", got)
        self.assertNotIn(str(Path.home()), got["message"])
        self.assertIn("couldn't write", got["message"])

    def test_not_the_problems_from_before_it_opened(self):
        with mock.patch.object(diagnostics, "STARTED", 10 ** 12):   # (as if Hoard opened after every one of them)
            diagnostics.record_note(area="test", message="an old one")
            self.assertEqual(self.get("/api/diagnostics/problems")["problems"], [])


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class InTheBar(IsolatedTestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        sys.path.insert(0, str(REPO / "scripts"))
        import i18n_strings
        from playwright.sync_api import sync_playwright
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(Path(cls.tmp.name) / "data")})
        cls.env.start()
        cls.save = mock.patch.object(server, "save_config")
        cls.save.start()
        cls.srv = i18n_strings.sample_server(Path(cls.tmp.name) / "library", "en")
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.save.stop()
        cls.env.stop()
        cls.tmp.cleanup()

    def open(self):
        page = self.browser.new_page(viewport={"width": 1300, "height": 800})
        page.goto(self.srv.entry_url())
        page.wait_for_function("() => DATA && DATA.version && document.querySelector('#mascot .hm')")
        self.addCleanup(page.close)
        return page

    # Its pose and words once Hoard has said this (a look at /api/status, or several in a row), from nothing running.
    SAY = """sts => { MASCOT.lanes = [{}, {}, {}]; MASCOT.flashUntil = 0;
                     for (const st of [].concat(sts)) mascotStatus({ job: {}, project_job: {}, side_job: {}, background: [], incidents: 0, ...st });
                     const b = document.querySelector('#mascot');
                     return [b.querySelector('.hm').dataset.pose, b.querySelector('.mascot-said').textContent]; }"""

    def test_a_pose_for_what_hoard_is_doing(self):
        page = self.open()
        self.assertEqual(page.evaluate(self.SAY, {})[0], "idle")
        reading = page.evaluate(self.SAY, {"job": {"running": True, "task": "sync", "sync": True, "message": "Reading BOOTH"}})
        self.assertEqual(reading, ["reading", "Reading BOOTH"], "and its words, for screen readers")
        self.assertEqual(page.evaluate(self.SAY, {"job": {"running": True, "task": "download", "sync": True, "message": "1 of 4"}})[0], "downloading")
        self.assertEqual(page.evaluate(self.SAY, {"side_job": {"running": True, "task": "move", "message": "Moving"}})[0], "working")
        self.assertEqual(page.evaluate(self.SAY, {"job": {"queue": [{"id": 1}, {"id": 2}]}}),
                         ["waiting", "2 waiting their turn"])
        self.assertEqual(page.evaluate(self.SAY, {"background": [{"id": "picture-matching", "label": "Matching pictures", "status": "running"}]})[0], "working")
        self.assertEqual(page.evaluate(self.SAY, [{"job": {"running": True, "task": "refresh", "message": "Reading", "job_id": 7}},
                                                  {"job": {"running": False, "task": "refresh", "message": "Library updated", "job_id": 7}}])[0],
                         "success", "a task that ended well: done, for a moment")
        self.assertEqual(page.evaluate(self.SAY, [{"job": {"running": True, "task": "refresh", "message": "Reading", "job_id": 8}},
                                                  {"job": {"running": False, "task": "refresh", "message": "Updated", "job_id": 8, "partial": True}}]),
                         ["problems", "Finished, with problems"])

    def test_red_until_its_list_is_looked_at_then_a_support_report(self):
        page = self.open()
        pose = page.evaluate(self.SAY, [{"job": {"running": True, "task": "download", "message": "Downloading", "job_id": 9}},
                                        {"job": {"running": False, "task": "download", "job_id": 9, "job_label": "Download",
                                                 "message": "Couldn't finish", "error": "BOOTH didn't answer"}}])
        self.assertEqual(pose[0], "error")
        self.assertTrue(page.evaluate("() => document.querySelector('#mascot').classList.contains('wrong')"))
        fill = "() => getComputedStyle(document.querySelector('#mascot .hm-fill')).animationName"
        self.assertEqual(page.evaluate(fill), "hm-red", "it blinks")
        page.focus("#mascot")
        page.keyboard.press("Enter")   # (from the keyboard as well as a click)
        log = page.locator("#mascotLog")
        log.get_by_text("Download: BOOTH didn't answer").wait_for()
        self.assertTrue(page.evaluate("() => document.querySelector('#mascotLog').open"))
        self.assertNotEqual(page.evaluate(self.SAY, {})[0], "error", "looked at: it stops")
        log.get_by_role("button", name="Create a support report").click()
        page.locator("#supportDialog").wait_for()
        self.assertTrue(page.evaluate("() => document.querySelector('#supportDialog').open"))
        self.assertEqual(page.evaluate("() => SUPPORT_CONTEXT"), {"source": "mascot", "store": "", "error": "Download: BOOTH didn't answer"})

    def test_still_with_reduce_motion_and_red_stays_red(self):
        page = self.open()
        anim = "() => getComputedStyle(document.querySelector('#mascot .hm-all')).animationName"
        page.evaluate(self.SAY, {})
        self.assertEqual(page.evaluate(anim), "hm-bob")
        page.evaluate("() => document.body.classList.add('less-motion')")
        self.assertEqual(page.evaluate(anim), "none")
        page.evaluate("() => mascotWrong('A task couldn\\'t finish', 'Something')")
        page.evaluate(self.SAY, {})
        colour = page.evaluate("() => getComputedStyle(document.querySelector('#mascot .hm-fill')).fill")
        self.assertEqual(colour, "rgb(229, 72, 77)", "red, still")
        page.evaluate("() => document.body.classList.remove('less-motion')")

    def test_yellow_in_a_light_theme_never_bronze(self):
        """A light theme's gold is darker (for text): the mascot keeps the logo's yellow, with its dark outline."""
        page = self.open()
        fill = "() => getComputedStyle(document.querySelector('#mascot .hm-fill')).fill"
        page.evaluate(self.SAY, {})
        page.evaluate("""() => { document.getElementById('theme').textContent += ':root { color-scheme: light; --gold: #B07A00; --cave: #EEECE8; }';
                                mascotPaint(); }""")
        self.assertEqual(page.evaluate(fill), "rgb(245, 189, 42)")
        self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('#mascot .hm-line')).stroke"), "rgb(33, 28, 24)")

    def test_the_cat_comes_by_when_nothing_runs(self):
        page = self.open()
        cat = "() => getComputedStyle(document.querySelector('#mascot .hm-cat')).display"
        page.evaluate(self.SAY, {})
        self.assertEqual(page.evaluate(cat), "none", "not to begin with")
        page.evaluate("() => mascotCat(true, true)")
        self.assertNotEqual(page.evaluate(cat), "none")
        self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('#mascot .hm-cat-tail')).animationName"), "hm-cat-tail")
        page.evaluate(self.SAY, {"job": {"running": True, "task": "download", "message": "Downloading"}})
        self.assertEqual(page.evaluate(cat), "none", "not while Hoard is busy")
        page.evaluate(self.SAY, {})
        page.evaluate("() => document.body.classList.add('less-motion')")
        self.assertNotEqual(page.evaluate(cat), "none", "with Reduce motion it's there all the same")
        self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('#mascot .hm-cat-tail')).animationName"), "none", "and still")
        page.evaluate("() => document.body.classList.remove('less-motion')")

    def test_it_opens_its_lid_for_files_dragged_over_hoard(self):
        page = self.open()
        page.evaluate(self.SAY, {})
        page.evaluate("""() => { const dt = new DataTransfer(); dt.items.add(new File(['x'], 'a.zip'));
                                document.body.dispatchEvent(new DragEvent('dragover', { dataTransfer: dt, bubbles: true })); }""")
        self.assertEqual(page.evaluate("() => document.querySelector('#mascot .hm').dataset.pose"), "catch")
        page.wait_for_function("() => document.querySelector('#mascot .hm').dataset.pose === 'idle'", timeout=3000)

    def test_its_moments_while_nothing_runs(self):
        """6.0 beta 3's notes, new animations and actions: on top of the idle pose, a moment at a time (a wave, a look
        about, a stretch, a polish, a spin when petted three times quickly), each for a second or two; none while
        Hoard is busy or something's wrong, nor with Reduce motion; a peek from under its lid at the pointer."""
        page = self.open()
        page.evaluate(self.SAY, {})
        act = "() => document.querySelector('#mascot .hm').dataset.act || ''"
        acts = page.evaluate("Object.keys(MASCOT_ACT_MS)")
        self.assertEqual(acts, ["wave", "look", "stretch", "polish", "spin"])
        css = (REPO / "hoard" / "web" / "mascot.css").read_text("utf-8")
        for name in acts:
            with self.subTest(act=name):
                self.assertIn(f'[data-act="{name}"]', css, "drawn")
                self.assertTrue(page.evaluate("a => mascotAct(a)", name))
                self.assertEqual(page.evaluate(act), name)
        page.wait_for_function(act.replace("|| ''", "=== undefined"), timeout=5000)   # (over by itself)
        self.assertFalse(page.evaluate("() => mascotAct('dance')"), "only its own")
        for _ in range(3):   # (petted three times quickly: a spin)
            page.click("#mascot")
        self.assertEqual(page.evaluate(act), "spin")
        page.wait_for_function(act.replace("|| ''", "=== undefined"), timeout=5000)
        page.evaluate(self.SAY, {"job": {"running": True, "task": "download", "message": "Downloading"}})
        self.assertFalse(page.evaluate("() => mascotAct('wave')"), "not while Hoard is busy")
        page.evaluate(self.SAY, {})
        page.evaluate("() => document.body.classList.add('less-motion')")
        self.assertFalse(page.evaluate("() => mascotAct('wave')"), "not with Reduce motion")
        page.evaluate("() => document.body.classList.remove('less-motion')")
        # back after its window was out of sight a while (it dozed off meanwhile): it wakes, and waves hello
        page.evaluate("() => { MASCOT.hiddenAt = Date.now() - 11 * 60 * 1000; MASCOT.lastActive = 0; mascotPaint(); "
                      "document.dispatchEvent(new Event('visibilitychange')); }")
        page.wait_for_function("() => document.querySelector('#mascot .hm').dataset.act === 'wave'", timeout=3000)
        page.wait_for_function(act.replace("|| ''", "=== undefined"), timeout=5000)
        self.assertIn('#mascot:hover .hm[data-pose="idle"]:not([data-act]):not([data-pet]) .hm-lid', css, "a peek at the pointer")
        page.hover("#mascot")
        page.wait_for_timeout(600)
        lid = page.evaluate("() => getComputedStyle(document.querySelector('#mascot .hm-lid')).transform")
        self.assertNotIn(lid, ("none", ""), "its lid lifted")

    def test_it_dozes_off_and_wakes(self):
        page = self.open()
        self.assertEqual(page.evaluate("() => { MASCOT.lastActive = 0; return (" + self.SAY + ")({}); }")[0], "sleep")
        page.mouse.move(200, 300)
        page.mouse.move(220, 310)
        self.assertEqual(page.evaluate("() => document.querySelector('#mascot .hm').dataset.pose"), "idle")

    def test_a_hat_for_the_season(self):
        page = self.open()
        # (the hat it wears that day, and the hats shown: only that one)
        hat = """d => { const svg = document.querySelector('#mascot .hm'); mascotHat(svg, new Date(d));
                        return [svg.dataset.hat || '', [...svg.querySelectorAll('.hm-hat')]
                                  .filter(h => getComputedStyle(h).display !== 'none').map(h => h.getAttribute('class'))]; }"""
        for day, worn in (("2026-12-19", "santa"), ("2026-10-31", "pumpkin"), ("2027-03-01", "flower"), ("2027-05-31", "flower"),
                          ("2027-06-01", "straw"), ("2027-08-31", "straw"), ("2027-09-23", "party"), ("2027-09-22", ""),
                          ("2027-01-15", ""), ("2026-11-15", "")):
            self.assertEqual(page.evaluate(hat, day + "T12:00:00"), [worn, [f"hm-hat hm-hat-{worn}"] if worn else []], day)
        page.evaluate(self.SAY, {"incidents": 0})
        page.evaluate("() => mascotWrong('Test', 'Something broke', { key: 'hat test' })")
        page.evaluate(self.SAY, {})
        self.assertEqual(page.evaluate(hat, "2027-06-01T12:00:00"), ["straw", []], "no hat while it's red")

    def test_its_faces_glasses_and_headlamp(self):
        page = self.open()
        # Hoard says st (then, aged, says it again a minute on), and what then shows of its face and what it wears: the
        # eyes, the mouth, the glasses and the headlamp. Each in one go, so the page's own look at what's running can't
        # come in between and paint it idle.
        shown = """([st, aged]) => { (%s)(st); if (aged) { MASCOT.poseSince -= MASCOT_LONG_MS; (%s)(st); }
                     const svg = document.querySelector('#mascot .hm'), on = c => getComputedStyle(svg.querySelector(c)).display !== 'none';
                     return { pose: svg.dataset.pose, eyes: ['open', 'happy', 'wink', 'star'].filter(e => on('.hm-eyes-' + e)),
                              tongue: on('.hm-m-tongue'), glasses: on('.hm-glasses'), lamp: on('.hm-lamp') }; }""" % (self.SAY, self.SAY)
        wears = lambda pose, eyes="open", tongue=False, glasses=False, lamp=False: {
            "pose": pose, "eyes": [eyes], "tongue": tongue, "glasses": glasses, "lamp": lamp}
        reading = {"job": {"running": True, "task": "refresh", "message": "Reading Booth"}}
        self.assertEqual(page.evaluate(shown, [reading, False]), wears("reading", glasses=True), "its reading glasses on while it reads")
        download = {"job": {"running": True, "task": "download", "message": "Downloading"}}
        self.assertEqual(page.evaluate(shown, [download, False]), wears("downloading"), "no headlamp for a download just started")
        self.assertEqual(page.evaluate(shown, [download, True]), wears("downloading", lamp=True), "a headlamp once it has gone on a while")
        work = {"job": {"running": True, "task": "move", "message": "Moving files"}}
        self.assertEqual(page.evaluate(shown, [work, False]), wears("working"), "a new pose starts the clock again")
        self.assertEqual(page.evaluate(shown, [work, True]), wears("working", tongue=True), "its tongue out at a long job")
        # a milestone: stars for eyes, then its own face again; every third pet: a wink
        got = page.evaluate("""shown => { localStorage.setItem('hoard-mascot-milestones', JSON.stringify({ items: 100, sets: [] }));
                                          const real = DATA.items; DATA.items = Array(250).fill(real[0]);
                                          const at = shown([{}, false]); DATA.items = real;
                                          MASCOT.flashUntil = 0; mascotPaint();
                                          return [at, document.querySelector('#mascot .hm').dataset.face || null]; }""".replace(
            "shown => {", "() => { const shown = %s;" % shown))
        self.assertEqual(got, [wears("success", eyes="star"), None], "stars at a milestone, then its own face")
        winks = page.evaluate("""() => { (%s)({}); const svg = document.querySelector('#mascot .hm'), got = []; MASCOT.petted = 0;
                                         for (let i = 0; i < 3; i++) { MASCOT.pets = []; mascotPet(); got.push(svg.dataset.pet); }
                                         got.push(getComputedStyle(svg.querySelector('.hm-eyes-wink')).display); return got; }""" % self.SAY)
        self.assertEqual(winks, ["on", "on", "wink", "inline"], "a wink every third pet")

    def test_petted_when_nothing_runs_tasks_when_something_does(self):
        page = self.open()
        page.evaluate(self.SAY, {})
        page.click("#mascot")
        self.assertEqual(page.evaluate("() => document.querySelector('#mascot .hm').dataset.pet"), "on")
        self.assertTrue(page.locator("#tasksWin").is_hidden(), "a pet, not Tasks")
        page.evaluate(self.SAY, {"job": {"running": True, "task": "download", "message": "Downloading"}})
        page.evaluate("() => document.querySelector('#mascot').click()")
        self.assertTrue(page.locator("#tasksWin").is_visible(), "busy: what it's doing, in Tasks")

    def test_a_hop_at_a_milestone_not_for_what_was_already_there(self):
        page = self.open()
        said = """n => { const real = DATA.items; DATA.items = Array(n).fill(real[0]); mascotMilestones(); DATA.items = real;
                         return [mascotNow().pose, mascotNow().said]; }"""
        # (one go, so the page's own repaint can't take the first look with the sample's few products in between)
        first = """n => { localStorage.removeItem('hoard-mascot-milestones'); MASCOT.flashUntil = 0; return (%s)(n); }""" % said
        self.assertEqual(page.evaluate(first, 1200)[0], "idle", "the first look only notes what's there")
        self.assertEqual(page.evaluate(said, 1300)[0], "idle", "no new milestone")
        self.assertEqual(page.evaluate(said, 2500), ["success", "2,500 products in your hoard!"])

    def test_hoard_in_your_hoard(self):
        """Hoard's own page on Booth or Gumroad, in your library: the mascot peeks over its picture, hops once, and in its
        details each box has a smaller one in it."""
        page = self.open()
        self.assertEqual(page.evaluate("""() => ["https://booth.pm/en/items/8963398", "https://booth.pm/ja/items/8963398", "https://booth.pm/items/8963398?x=1",
            "https://soloflighter.booth.pm/items/8963398", "https://soloflighter.gumroad.com/l/hoardvrc", "https://gumroad.com/l/knkwuq",
            "https://booth.pm/en/items/89633981", "https://booth.pm/en/items/1", "https://evil.example/l/hoardvrc",
            "https://someone.gumroad.com/l/hoardvrc", null].map(u => itsHoard(u))"""), [True] * 6 + [False] * 5)
        self.assertEqual(page.locator(".itself-peek").count(), 0, "not on anything else")
        hop = """() => { DATA.items[0].page = "https://soloflighter.gumroad.com/l/hoardvrc"; MASCOT.itself = false; MASCOT.flashUntil = 0; mascotItself();
                        return [mascotNow().pose, mascotNow().said]; }"""
        self.assertEqual(page.evaluate(hop), ["success", "Hoard is in your hoard!"])
        self.assertEqual(page.evaluate(hop)[0], "idle", "once")
        page.evaluate("render()")
        tile = page.locator("#grid .slot:has(.itself-peek)")
        self.assertEqual(tile.count(), 1)
        tile.click()
        box = page.locator("#detail .itself")
        box.wait_for()
        words = box.locator("p")
        self.assertEqual(words.inner_text(), "Oh! That's me. I'm in my own hoard.")
        for n in range(2, 6):
            box.get_by_role("button").click()
            self.assertEqual(box.locator(".itself-one").count(), n)
        self.assertIn("very small", words.inner_text())
        wide = page.evaluate("""() => { const d = document.querySelector('#detail'), last = [...document.querySelectorAll('.itself-one')].pop();
            return [last.getBoundingClientRect().right <= d.getBoundingClientRect().right, last.querySelector('.hm').dataset.face]; }""")
        self.assertEqual(wide, [True, "stars"])
        box.get_by_role("button", name="Everyone back in").click()
        self.assertEqual(box.locator(".itself-one").count(), 1)

    def test_a_few_run_about_and_none_with_reduce_motion(self):
        page = self.open()
        got = page.evaluate("""() => { const host = document.createElement('div'); host.style.cssText = 'position:fixed;inset:0';
                                       document.body.append(host); const stop = mascotRunners(host, 3);
                                       const layer = host.querySelector('.hm-runners');
                                       const out = [host.querySelectorAll('.hm-runner').length, layer.getAttribute('aria-hidden'),
                                                    getComputedStyle(layer).pointerEvents];
                                       stop(); out.push(host.querySelectorAll('.hm-runner').length); host.remove(); return out; }""")
        self.assertEqual(got, [3, "true", "none", 0], "three, hidden from screen readers, never in the way, and gone after")
        page.evaluate("() => document.body.classList.add('less-motion')")
        self.assertEqual(page.evaluate("""() => { const host = document.createElement('div'); document.body.append(host);
                                                 mascotRunners(host, 3); const n = host.querySelectorAll('.hm-runner').length;
                                                 host.remove(); return n; }"""), 0)
        page.evaluate("() => document.body.classList.remove('less-motion')")

    # ---------- Hoard run: ten quick pets (mascot.js's mascotSecret, ui/Runner.svelte)
    RUN_OPEN = "dialog.hr-win[open]"

    def pets(self, page, n):
        """Pet it n times, quickly, by its button."""
        page.evaluate("() => { MASCOT.taps = []; MASCOT.flashUntil = 0; MASCOT.lastActive = Date.now(); mascotPaint(); }")
        for _ in range(n):
            page.click("#mascot")

    def test_ten_quick_pets_open_hoard_run_and_the_library_comes_back(self):
        page = self.open()
        page.evaluate(self.SAY, {})
        tiles = page.locator("#grid > *")
        self.assertGreater(tiles.count(), 0)
        had = page.evaluate("() => JSON.stringify(DATA.items)")
        self.assertEqual(page.locator(".hr-win").count(), 0, "nothing of the game on the page until it's opened")
        self.pets(page, 9)
        page.wait_for_timeout(400)
        self.assertEqual(page.locator(".hr-win").count(), 0, "nine aren't enough")
        self.assertIsNone(page.get_attribute("#mascot", "data-secret"))
        self.pets(page, 10)
        self.assertEqual(page.get_attribute("#mascot", "data-secret"), "shake", "it shakes")
        self.assertGreater(page.locator("#grid > .hm-fall").count(), 0, "the tiles in sight fall")
        page.locator(self.RUN_OPEN).wait_for(timeout=5000)
        self.assertIsNone(page.get_attribute("#mascot", "data-secret"), "done shaking")
        self.assertTrue(page.evaluate("() => document.body.classList.contains('hm-secret')"))
        self.assertEqual(page.evaluate("() => getComputedStyle(document.querySelector('#grid > .hm-fall')).animationName"), "hm-tile-fall")
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('#grid > :not(.hm-fall)')].filter(t => getComputedStyle(t).visibility !== 'hidden').length"),
                         0, "and the rest stay out of sight")
        win = page.locator(self.RUN_OPEN)
        self.assertEqual(win.locator("[data-runscore]").inner_text(), "Score 0")
        self.assertEqual(win.locator("[data-runplace]").inner_text(), "The heap")
        self.assertEqual(win.locator(".hr-me .hm").get_attribute("data-pose"), "idle", "the gold box itself, not the cat")
        self.assertEqual(win.locator(".hr-me .hm-cat").evaluate("c => getComputedStyle(c).display"), "none")
        self.assertGreater(win.locator("canvas").evaluate("c => c.width"), 0)
        # Space starts it: it runs, the score climbs, and Space jumps
        page.keyboard.press("Space")
        page.wait_for_function("() => MASCOT.run.game().state === 'running' && MASCOT.run.game().score > 5", timeout=5000)
        self.assertEqual(win.locator(".hr-me .hm").get_attribute("data-pose"), "run")
        page.evaluate("() => { const g = MASCOT.run.game(); g.things = []; g.nextAt = 99999; }")   # (nothing in the way while it jumps)
        page.keyboard.down("Space")
        page.wait_for_function("() => MASCOT.run.game().y > 20", timeout=3000)
        page.keyboard.up("Space")
        page.wait_for_function("() => MASCOT.run.game().y === 0", timeout=3000)
        heard = page.evaluate("() => [...HoardUI.runner.heard]")
        self.assertEqual(heard[0], "start")
        self.assertIn("jump", heard)
        self.assertTrue(any(h.startswith("ambient:heap") for h in heard), "the heap's own sound")
        # a box in its way: a crash, and its best kept in this browser
        page.evaluate("() => { const g = MASCOT.run.game(); g.distance = 900; g.things.push({ kind: 'crates', x: 80, w: 22, h: 22, wide: 1, stores: [0] }); }")
        page.wait_for_function("() => MASCOT.run.game().state === 'over'", timeout=3000)
        self.assertEqual(win.locator(".hr-me .hm").get_attribute("data-pose"), "error")
        best = page.evaluate("() => MASCOT.run.game().best")
        self.assertGreaterEqual(best, 90)
        self.assertEqual(page.evaluate("() => localStorage.getItem('hoard-run-best')"), str(best))
        self.assertIn("A new best", win.locator(".hr-msg").inner_text())
        self.assertIn("crash", page.evaluate("() => [...HoardUI.runner.heard]"))
        # muted: remembered
        win.locator("[data-runsound]").click()
        self.assertEqual(win.locator("[data-runsound]").get_attribute("aria-pressed"), "true")
        self.assertEqual(page.evaluate("() => localStorage.getItem('hoard-run-sound')"), "off")
        win.locator("[data-runsound]").click()
        # Esc: the game goes, and the library is as it was
        win.locator(".hr-stage").focus()
        page.keyboard.press("Escape")
        page.wait_for_function("() => !document.querySelector('.hr-win') && !MASCOT.run", timeout=3000)
        self.assertFalse(page.evaluate("() => document.body.classList.contains('hm-secret')"))
        self.assertEqual(page.locator("#grid > .hm-fall").count(), 0)
        page.wait_for_timeout(1300)
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('#grid > *')].filter(t => getComputedStyle(t).visibility !== 'visible' || t.style.getPropertyValue('--fall-r')).length"),
                         0, "every tile back")
        self.assertEqual(page.evaluate("() => JSON.stringify(DATA.items)"), had, "nothing in the library changed")
        self.assertEqual(page.evaluate("() => document.activeElement && document.activeElement.id"), "mascot")
        self.pets(page, 10)   # (and it opens again)
        page.locator(self.RUN_OPEN).wait_for(timeout=5000)
        self.assertEqual(page.locator(".hr-win").count(), 1, "one game at a time")
        page.locator(self.RUN_OPEN).locator("[data-runclose]").click()
        page.wait_for_function("() => !document.querySelector('.hr-win')", timeout=3000)

    def test_hoard_run_with_reduce_motion_shakes_nothing_and_drops_nothing(self):
        page = self.open()
        page.evaluate(self.SAY, {})
        page.evaluate("() => document.body.classList.add('less-motion')")
        self.pets(page, 10)
        self.assertIsNone(page.get_attribute("#mascot", "data-secret"), "no shake")
        page.locator(self.RUN_OPEN).wait_for(timeout=3000)
        self.assertEqual(page.locator("#grid > .hm-fall").count(), 0, "no fall")
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('#grid > *')].filter(t => getComputedStyle(t).visibility !== 'hidden').length"),
                         0, "the tiles are out of sight all the same")
        page.locator(self.RUN_OPEN).locator("[data-runclose]").click()
        page.wait_for_function("() => !document.querySelector('.hr-win')", timeout=3000)
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('#grid > *')].filter(t => getComputedStyle(t).visibility !== 'visible').length"), 0)
        self.assertEqual(page.locator("#grid > .hm-back").count(), 0, "back without dropping in")
        page.evaluate("() => document.body.classList.remove('less-motion')")

    def test_hoard_run_is_in_the_theme_light_or_dark(self):
        """Its colours are the theme's, read as it opens: the page's own, a dark theme's in a dark one and a light theme's
        in a light one (one of your own as well: it's the same colours), and the mascot the logo's yellow in a light one."""
        page = self.open()
        page.evaluate(self.SAY, {})
        cave = page.evaluate("""() => { const x = document.createElement('canvas').getContext('2d');
                                       x.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--cave').trim(); return x.fillStyle; }""")
        self.pets(page, 10)
        page.locator(self.RUN_OPEN).wait_for(timeout=5000)
        self.assertEqual("#%02x%02x%02x" % tuple(page.evaluate("() => MASCOT.run.palette().cave")), cave.lower(), "the page's own")
        self.assertGreaterEqual(page.locator(self.RUN_OPEN).evaluate("d => { const r = d.getBoundingClientRect(), g = document.querySelector('#grid').getBoundingClientRect(); "
                                                                   "return d.classList.contains('hr-placed') ? Math.round(r.left - g.left) : -1; }"), 0,
                                "over the library it emptied")
        page.locator(self.RUN_OPEN).locator("[data-runclose]").click()
        page.wait_for_function("() => !document.querySelector('.hr-win')", timeout=3000)
        for scheme, colours, light in (("dark", "--cave: #1A1613; --bone: #F4EDE3;", False),
                                       ("light", "--gold: #B07A00; --cave: #EEECE8; --bone: #2B2620;", True)):
            with self.subTest(scheme=scheme):
                page.evaluate("css => { document.getElementById('theme').textContent += css; }", f":root {{ color-scheme: {scheme}; {colours} }}")
                self.pets(page, 10)
                page.locator(self.RUN_OPEN).wait_for(timeout=5000)
                got = page.evaluate("() => { const p = MASCOT.run.palette(); return [p.light, p.cave, p.bone, p.body]; }")
                if light:
                    self.assertEqual(got, [True, [238, 236, 232], [43, 38, 32], [245, 189, 42]])
                    self.assertIn("hm-light", page.locator(self.RUN_OPEN).locator(".hr-me .hm").get_attribute("class"))
                else:
                    self.assertEqual(got[:3], [False, [26, 22, 19], [244, 237, 227]])
                page.keyboard.press("Escape")
                page.wait_for_function("() => !document.querySelector('.hr-win')", timeout=3000)

@needs("acorn")
class HoardRunsWorld(IsolatedTestCase):
    """Hoard run's world (ui/runnergame.js), stepped on its own, with no page: how it jumps, ducks, crashes and scores,
    its places, and that it can be played for minutes on end (a simple player that only looks ahead survives)."""
    SCRIPT = r"""
import * as w from %s;
const out = {};
const run = (g, s) => { for (let i = 0; i < s * 60 && g.state === 'running'; i++) w.step(g, 1 / 60); return g; };
out.places = [0, 499, 500, 1199, 1200, 1999, 2000, 2999, 3000, 3700, 4400, 5100, 5800].map(s => w.envAt(s).id);
out.speeds = [0, 1000, 100000].map(w.speedAt);
let g = w.newGame({ seed: 3 }); w.start(g); g.nextAt = 1e9;
w.jump(g); let top = 0; for (let i = 0; i < 120; i++) { w.step(g, 1 / 60); top = Math.max(top, g.y); }
out.jump = [Math.round(top), g.y];
g = w.newGame({ seed: 3 }); w.start(g); g.nextAt = 1e9;
w.jump(g); w.step(g, 1 / 60); w.release(g); let hop = 0; for (let i = 0; i < 120; i++) { w.step(g, 1 / 60); hop = Math.max(hop, g.y); }
out.hop = Math.round(hop);
const stand = w.body(g); w.duck(g, true); const low = w.body(g);
out.duck = [stand.b - stand.t, low.b - low.t];
const alertAt = y => ({ kind: 'alert', x: w.RUNNER.x + 36, y, r: 12, wobble: 0 });
out.mid = [w.hits(stand, w.box(alertAt(w.FLOOR - 47))), w.hits(low, w.box(alertAt(w.FLOOR - 47)))];
out.high = w.hits(stand, w.box(alertAt(w.FLOOR - 92)));
g = w.newGame({ seed: 4, best: 30 }); w.start(g); g.nextAt = 1e9; run(g, 1); w.events(g);
g.things.push({ kind: 'crates', x: w.RUNNER.x + 30, w: 22, h: 22, wide: 1, stores: [0] }); w.step(g, 1 / 60);
out.crash = [g.state, g.best === g.score && g.newBest, w.events(g)];
g = w.newGame({ seed: 5 }); w.start(g); g.nextAt = 1e9; run(g, .5); const before = g.score;
g.things.push({ kind: 'spark', x: w.RUNNER.x + 36, y: w.FLOOR - 30, r: 9, got: false }); w.step(g, 1 / 60);
out.spark = [g.score - before >= w.SPARK_POINTS, w.events(g).includes('spark'), g.things.length];
const a = w.newGame({ seed: 9 }), b = w.newGame({ seed: 9 }); w.start(a); w.start(b); run(a, 20); run(b, 20);
out.same = JSON.stringify(a.things) === JSON.stringify(b.things) && a.score === b.score;
out.lived = [];
for (let seed = 1; seed <= 12; seed++) {
  const p = w.newGame({ seed, width: 900 }); w.start(p);
  for (let i = 0; i < 60 * 150 && p.state === 'running'; i++) {
    const me = w.body(p), sp = w.speedAt(p.score);
    const next = p.things.filter(t => t.kind !== 'spark' && w.box(t).r > me.l).sort((x, y) => x.x - y.x)[0];
    let down = false;
    if (next) {
      const gap = w.box(next).l - me.r, mid = next.kind === 'alert' && next.y > w.FLOOR - 70 && next.y < w.FLOOR - 30;
      const high = next.kind === 'alert' && next.y <= w.FLOOR - 70;
      if (mid) down = gap < sp * .25; else if (!high && gap > 0 && gap < sp * .16 && p.y === 0) w.jump(p);
    }
    w.duck(p, down); w.step(p, 1 / 60); w.events(p);
  }
  out.lived.push(p.state === 'running' ? p.score : -p.score);
}
let idle = w.newGame({ seed: 1 }); w.start(idle); run(idle, 60);
out.idle = idle.state;
console.log(JSON.stringify(out));
"""

    @classmethod
    def setUpClass(cls):
        import subprocess
        src = cls.SCRIPT % json.dumps((REPO / "ui" / "runnergame.js").as_uri())
        done = subprocess.run(["node", "--input-type=module", "-e", src], capture_output=True, text=True, timeout=120)
        if done.returncode:
            raise AssertionError(done.stderr)
        cls.out = json.loads(done.stdout)

    def test_its_places_and_how_fast_it_goes(self):
        self.assertEqual(self.out["places"], ["heap", "heap", "lane", "lane", "night", "night", "vault", "vault",
                                              "heap", "lane", "night", "vault", "heap"], "four places, then round again")
        self.assertEqual(self.out["speeds"][0], 380)
        self.assertGreater(self.out["speeds"][1], self.out["speeds"][0], "faster as the score climbs")
        self.assertEqual(self.out["speeds"][2], 920, "up to a point")

    def test_a_jump_a_short_hop_and_a_duck(self):
        top, landed = self.out["jump"]
        self.assertGreater(top, 120, "over a stack of three boxes")
        self.assertEqual(landed, 0, "and down again")
        self.assertLess(self.out["hop"], top - 50, "let go early: a short hop")
        stand, low = self.out["duck"]
        self.assertLess(low, stand)
        self.assertEqual(self.out["mid"], [True, False], "a \"!\" at head height: ducked under")
        self.assertFalse(self.out["high"], "a high one: run under it")

    def test_a_crash_ends_it_and_keeps_a_best(self):
        state, best, happened = self.out["crash"]
        self.assertEqual(state, "over")
        self.assertTrue(best)
        self.assertIn("crash", happened)

    def test_a_spark_is_points(self):
        self.assertEqual(self.out["spark"], [True, True, 0])

    def test_the_same_seed_the_same_run(self):
        self.assertTrue(self.out["same"])

    def test_it_can_be_played_and_lost(self):
        """A player who only looks ahead runs two and a half minutes every time, through every place; one who does
        nothing doesn't last a minute."""
        self.assertTrue(all(s > 3000 for s in self.out["lived"]), self.out["lived"])
        self.assertEqual(self.out["idle"], "over")


if __name__ == "__main__":
    unittest.main()
