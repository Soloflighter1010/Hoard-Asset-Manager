"""The website's mascot (site-ui/mascots.js): it wakes on the heap at the top of the front page, looks at the pointer, does
something about what's pointed at, goes along with you as you scroll, and is never in the way. Its drawing and poses are the
app's (hoard/web/mascot.js and mascot.css: scripts/build_site_ui.mjs takes them, and --check says when they're stale)."""
from __future__ import annotations

import functools
import http.server
import json
import re
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase
from tests.test_site_languages import SITE, Quiet, _browser, site_translations

REPO = Path(__file__).resolve().parent.parent
PARTS = REPO / "site-ui"
NODE = shutil.which("node")
OWN = ("mascot-core.js", "mind.svelte.js", "Mascot.svelte", "HeapMascot.svelte", "Companion.svelte", "MascotSwitch.svelte")
# what the button to pet it says in the site's other languages
PET = {"ja": "Hoardのマスコットをなでる", "ko": "Hoard 마스코트 쓰다듬기", "pt-BR": "Fazer carinho no mascote do Hoard"}
# where the mascot is and what it's doing
IS = """() => { const f = document.querySelector('.follower'), h = document.querySelector('.heap-mascot:not(.gone)'), s = (f || h)?.querySelector('svg');
  const r = f?.getBoundingClientRect();
  return { at: f ? 'along' : h ? 'heap' : null, x: r?.left, bottom: r?.bottom, width: r?.width, ...s?.dataset }; }"""


class ItsParts(IsolatedTestCase):
    """What needs no browser."""

    def node(self, script: str):
        """What a few lines of JavaScript say about mascot-core.js ($)."""
        if not NODE:
            self.skipTest("needs Node.js")
        core = (PARTS / "mascot-core.js").as_uri()
        run = subprocess.run([NODE, "--input-type=module", "-e", f'import * as $ from {json.dumps(core)};\nconsole.log(JSON.stringify({script}))'],
                             capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        return json.loads(run.stdout)

    def test_it_stands_beside_the_page_or_peeks_where_there_is_no_room(self):
        wide = self.node("$.places(1720, 304, 1416)")
        self.assertEqual((wide["size"], wide["peek"]), (96, False))
        self.assertLessEqual(wide["left"]["to"] + 96, 304, "left of the page, never over it")
        self.assertGreaterEqual(wide["right"]["from"], 1416, "right of it")
        self.assertLessEqual(wide["right"]["to"] + 96, 1720, "and in the window")
        phone = self.node("$.places(390, 16, 374)")
        self.assertEqual((phone["size"], phone["peek"], phone["left"]), (64, True, None))
        self.assertLessEqual(phone["right"]["to"] + 64, 390)
        one = self.node("$.places(1400, 20, 1200)")
        self.assertIsNone(one["left"], "room on one side only")
        self.assertEqual(self.node("$.goal($.places(1400, 20, 1200), 'right', 30, 1400).side"), "right", "so it stays there")

    def test_it_goes_to_the_pointers_side(self):
        there = "$.places(1720, 304, 1416)"
        self.assertEqual(self.node(f"[10, 860, 1700].map(x => $.goal({there}, 'right', x, 1720).side)"), ["left", "right", "right"])
        self.assertEqual(self.node(f"$.goal({there}, 'left', 860, 1720).side"), "left", "it stays while the pointer's about the middle")

    def test_it_looks_the_pointers_way(self):
        self.assertEqual(self.node("$.gaze(0, 0)"), {"x": 0, "y": 0, "lean": 0})
        up_left, right = self.node("$.gaze(-900, -900)"), self.node("$.gaze(5000, 0)")
        self.assertTrue(up_left["x"] < 0 and up_left["y"] < 0)
        self.assertLessEqual(right["x"], 4.5, "its eyes stay in its face however far that is")

    def test_it_does_only_what_the_app_has_drawn(self):
        """Every pose and moment it's asked for is one of the app's, or one of the site's own in mascot.css."""
        css = (SITE / "mascot.css").read_text("utf-8")
        said = "\n".join((PARTS / f).read_text("utf-8") for f in OWN)
        for kind, name in set(re.findall(r'\b(pose|act|face): "([a-z]+)"', said)):
            if (kind, name) != ("pose", "idle"):
                self.assertIn(f'[data-{kind}="{name}"]', css)
        self.assertNotIn("#mascot", css, "nothing for the app's bar")

    def test_its_drawing_is_the_only_markup_a_script_adds(self):
        """{@html} is for Hoard's own drawing of it alone, which takes nothing from the page, a link or an answer."""
        raw = {(f.name, one) for f in PARTS.glob("*.*") if f.suffix in (".js", ".svelte")
               for one in re.findall(r"\{@html[^}]*\}|innerHTML|insertAdjacentHTML", f.read_text("utf-8"))}
        self.assertEqual(raw, {("Mascot.svelte", "{@html drawing}")})
        self.assertIn('const drawing = mascotMarkup("idle");', (PARTS / "Mascot.svelte").read_text("utf-8"))

    def test_everything_it_says_is_in_every_language(self):
        said = "\n".join((PARTS / f).read_text("utf-8") for f in OWN)
        words = set(re.findall(r'\bsay(?:: |\()"([^"]+)"', said)) | set(re.findall(r'(?:aria-label|title)="([A-Z][^"{]+)"', said))
        words |= set(re.findall(r'"((?:Bring|Send) the mascot [a-z]+)"', said))
        self.assertGreater(len(words), 12)
        for lang in site_translations.LANGS:
            self.assertEqual(words, set(site_translations.scripts_words(lang)["mascot"]), lang)
        has = {f"{p.stem}.js" for p in PARTS.glob("*.js") if 'import "./mascots.js"' in p.read_text("utf-8")}
        self.assertEqual(has, site_translations.MASCOT)
        for page in sorted(site_translations.pages()):
            loads = has & set(re.findall(r'<script src="([\w-]+\.js)"', (SITE / page).read_text("utf-8")))
            self.assertLessEqual(len(loads), 1, f"{page} would have two")
            if not loads:   # (a page whose button leads to a page of its own: nothing else on it)
                self.assertIn(page, ("save-for-hoard.html", "send-to-hoard.html"))
                continue
            for lang, petted in PET.items():
                made = site_translations.translated(page, lang, site_translations.words(lang), site_translations.scripts_words(lang))
                self.assertIn(petted, made, f"{lang}: {page}")


@unittest.skipUnless(_browser(), "needs Playwright's Chromium (python -m playwright install chromium)")
class InABrowser(IsolatedTestCase):
    """The website, opened."""

    @classmethod
    def setUpClass(cls):
        """The site with its Portuguese pages, served."""
        from playwright.sync_api import sync_playwright
        cls.root = Path(tempfile.mkdtemp(prefix="hoard-site-mascot-"))
        shutil.copytree(SITE, cls.root / "site", ignore=shutil.ignore_patterns("docs", "credits"))
        site_translations.build(cls.root / "site")
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(cls.root / "site")))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}/"
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        """Close the browser and the server, and take the site away."""
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        shutil.rmtree(cls.root, ignore_errors=True)

    def open(self, address: str = "", **how) -> None:
        """Open a page (in a window of its own), with nothing asked for outside the site."""
        self.errors: list[str] = []
        context = self.browser.new_context(**{"viewport": {"width": 1720, "height": 900}, **how})
        self.addCleanup(context.close)
        context.route(re.compile("^https://"), lambda route: route.abort())
        self.page = context.new_page()
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.goto(self.base + address)

    def until(self, what: str) -> dict:
        """Wait until something's true of it (is: IS), and say how it is then."""
        self.page.wait_for_function(f"() => {{ const is = ({IS})(); return {what}; }}", timeout=8000)
        return self.page.evaluate(IS)

    def test_it_wakes_on_the_heap_and_looks_at_the_pointer(self):
        self.open()
        self.until("is.at === 'heap'")
        gold = self.page.locator('#heroHeap .heap [data-box="gold"]')
        self.assertEqual(gold.evaluate("e => getComputedStyle(e).visibility"), "hidden", "the logo's gold box is it")
        eyes = "parseFloat(document.querySelector('.heap-mascot svg').style.getPropertyValue('--look-x'))"
        self.page.mouse.move(30, 500)
        self.page.wait_for_function(f"{eyes} < -2")
        self.page.mouse.move(1700, 300)
        self.page.wait_for_function(f"{eyes} > 2")
        self.page.hover("#getIt")
        self.until("is.pose === 'catch'")
        self.page.hover(".star-us")
        self.until("is.face === 'stars'")
        self.page.locator(".heap-mascot").click(position={"x": 82, "y": 95})
        self.until("is.pet")
        self.assertEqual(self.errors, [])

    def test_it_goes_along_and_back_up(self):
        self.open()
        self.until("is.at === 'heap'")
        self.page.evaluate("document.querySelector('#features').scrollIntoView()")
        along = self.until("is.at === 'along' && !document.querySelector('.follower.moving')")
        main = self.page.evaluate("(r => [r.left, r.right])(document.getElementById('main').getBoundingClientRect())")
        self.assertTrue(along["x"] >= main[1] or along["x"] + along["width"] <= main[0], "beside the page, not over it")
        self.assertAlmostEqual(along["bottom"], 900, delta=2)
        self.page.mouse.move(1600, 400)
        self.page.mouse.move(20, 400, steps=4)
        self.until("is.x < 300 && !document.querySelector('.follower.moving')")
        self.page.evaluate("scrollTo(0, 0)")
        self.until("is.at === 'heap'")
        self.assertEqual(self.errors, [])

    def test_sent_away_it_stays_away_until_it_is_had_back(self):
        self.open("trust.html")
        self.until("is.at === 'along' && !document.querySelector('.follower.moving')")
        self.page.hover(".follower-body svg")
        self.page.locator(".follower-away").click()
        self.until("is.at === null")
        self.page.goto(self.base + "stores.html")
        button = self.page.locator(".foot-mascot")
        button.wait_for()
        self.assertEqual(button.text_content(), "Bring the mascot back")
        self.page.wait_for_timeout(900)
        self.assertIsNone(self.page.evaluate(IS)["at"], "the next page hasn't got it either")
        button.click()
        self.until("is.at === 'along'")
        self.assertEqual(button.text_content(), "Send the mascot away")
        self.assertEqual(self.errors, [])

    def test_it_is_never_in_the_way(self):
        """On a phone it's small and half under the window's edge, a tap beside it goes to the page, and it's out of the way while
        the page goes by; on a wide window it makes way for what the keyboard is on."""
        self.open("trust.html", viewport={"width": 390, "height": 800}, has_touch=True)
        self.until("is.at === 'along' && is.width === 64")
        self.page.wait_for_timeout(400)
        self.assertIn("peek", self.page.locator(".follower").get_attribute("class"))
        top = self.page.evaluate("document.querySelector('.follower-body').getBoundingClientRect().top")
        self.assertGreater(top, 800 - 50)
        self.assertFalse(self.page.evaluate("!!document.elementFromPoint(330, 760).closest('.follower')"), "beside its box, it's the page")
        self.page.mouse.wheel(0, 400)
        self.page.wait_for_function("document.querySelector('.follower.ducked')")
        self.page.wait_for_function("!document.querySelector('.follower.ducked')")
        self.assertEqual(self.page.evaluate("document.documentElement.scrollWidth"), 390, "nothing to scroll sideways")
        self.assertEqual(self.errors, [])
        self.open("trust.html")
        self.until("is.at === 'along' && !document.querySelector('.follower.moving')")
        over = """() => { const r = document.querySelector('.follower').getBoundingClientRect(), b = document.createElement('button');
          b.style.cssText = `position:fixed;left:${r.left}px;top:${r.top + 20}px;width:60px;height:40px`; document.body.prepend(b); b.focus();
          const now = document.querySelector('.follower'), s = now.getBoundingClientRect(); return new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => {
            const t = now.getBoundingClientRect(); done(t.right < r.left || t.left > r.left + 60 || now.classList.contains('ducked')); }))); }"""
        self.assertTrue(self.page.evaluate(over))

    def test_with_motion_reduced_it_stands_still_on_the_heap(self):
        self.open(reduced_motion="reduce")
        self.until("is.at === 'heap'")
        self.assertEqual(self.page.evaluate("document.querySelector('.heap-mascot svg').getAnimations({subtree: true}).filter(a => a.playState === 'running').length"), 0)
        self.page.evaluate("scrollTo(0, 2500)")
        self.page.wait_for_timeout(900)
        self.assertEqual((self.page.locator(".follower").count(), self.page.locator(".foot-mascot").count()), (0, 0))
        self.assertEqual(self.errors, [])

    def test_the_headline_is_the_same_without_scripts(self):
        """The heap is whole, its gold box on it, and the words are all there."""
        self.open(java_script_enabled=False)
        self.assertEqual(re.sub(r"\s+", " ", self.page.locator("h1").inner_text()).strip(), "Find any avatar asset Run every VRChat project")
        self.assertEqual(self.page.locator("#heroHeap .heap .hb").count(), 6)
        self.assertTrue(self.page.locator('#heroHeap [data-box="gold"]').is_visible())

    def test_every_page_has_it(self):
        """Each of the site's pages with a script, in English and the other languages, whose own rules for what may load let it."""
        for address in ("set.html", "manifest.html", "stats.html", "theme-builder.html", "ja/trust.html", "ko/trust.html", "pt-br/trust.html", "404.html"):
            with self.subTest(address):
                self.open(address)
                self.until("is.at === 'along'")
                said = next((petted for lang, petted in PET.items() if address.startswith(f"{lang.lower()}/")), "Pet Hoard's mascot")
                self.page.locator(f'.follower [aria-label="{said}"]').wait_for(timeout=4000)
                self.assertEqual(self.errors, [])


if __name__ == "__main__":
    unittest.main()
