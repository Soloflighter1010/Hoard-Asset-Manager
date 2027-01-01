"""Try Hoard on the website (issue #394, scripts/build_site_demo.py and site/demo/demo.js): the demo built from the
app's pages, run in a browser. It starts by saying what Hoard is (no sign-in form); then the library, a product's
details and a set show; changes (a tag, a mark, a set) last until the tab is closed; sets come in by their code, their
short link and their file, and from the website's set viewer; what needs Hoard on your computer says so; and no request
goes anywhere but the website, the stores' image hosts and (for a short link's set) Hoard's share server."""
from __future__ import annotations

import base64
import functools
import http.server
import json
import re
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))
import site_translations  # noqa: E402
SHARE = "https://hoard-share.furryup.link"
IMAGE_HOSTS = ("https://public-files.gumroad.com/", "https://booth.pximg.net/",
               "https://images.payhip.com/", "https://img.itch.zone/")
# A tour step's words as one text: its body gives parts (ui/TourCard.svelte), each a string or {text, cls}.
WORDS = "(step => [].concat(step.body()).map(p => typeof p === 'string' ? p : p.text).join(' '))"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")


class Quiet(http.server.SimpleHTTPRequestHandler):
    """The website's files, served without a line for each: what was asked for is kept in served."""
    served: list[str] = []

    def do_GET(self):
        self.served.append(self.path)
        super().do_GET()

    def log_message(self, *args):
        pass


class TryHoard(IsolatedTestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                pw.chromium.launch().close()
        except Exception:
            raise unittest.SkipTest("no Playwright browser here")
        cls.root = Path(tempfile.mkdtemp(prefix="hoard-site-demo-"))
        env = {k: v for k, v in os.environ.items() if k not in ("HOARD_DATA_DIR", "HOARD_VCC_DIR")}
        # the rates Convert prices to uses (issue #462), the same each time: read from Frankfurter on a real build
        rates = cls.root / "rates.json"
        rates.write_text(json.dumps({"base": "EUR", "date": "2026-11-27", "rates": {"USD": 1.05, "JPY": 160.0, "GBP": 0.84}}))
        env["HOARD_DEMO_RATES"] = str(rates)
        done = subprocess.run([sys.executable, str(REPO / "scripts" / "build_site_demo.py"), str(cls.root / "demo")],
                              capture_output=True, text=True, timeout=900, env=env, cwd=str(REPO))
        if done.returncode:
            shutil.rmtree(cls.root, ignore_errors=True)
            raise AssertionError(f"The demo didn't build:\n{done.stdout}\n{done.stderr}")
        shutil.copy2(REPO / "site" / "set.html", cls.root / "set.html")
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(cls.root)))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}"
        cls.data = json.loads(cls.root.joinpath("demo", "index.html").read_text("utf-8")
                              .split('<script type="application/json" id="demo-data">', 1)[1].split("</script>", 1)[0])

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        shutil.rmtree(cls.root, ignore_errors=True)

    def setUp(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        self.browser = self.pw.chromium.launch()
        self.addCleanup(self.browser.close)
        self.page = self.browser.new_page(viewport={"width": 1400, "height": 900})
        self.asked, self.errors, self.locked = [], [], {}
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("console", lambda m: self.errors.append(m.text) if m.type == "error" else None)
        self.page.route("**/*", self.answer)

    def answer(self, route):
        """The network, as the page sees it: the website, the stores' pictures, and the share server's locked sets;
        anything else is noted and refused."""
        url = route.request.url
        self.asked.append(url)
        if url.startswith(self.base):
            return route.continue_()
        if url.startswith(IMAGE_HOSTS):
            return route.fulfill(status=200, content_type="image/png", body=PNG)
        if url.startswith(SHARE + "/v1/sets/") and url.rsplit("/", 1)[1] in self.locked:
            return route.fulfill(status=200, content_type="application/json", headers={"Access-Control-Allow-Origin": "*"},
                                 body=json.dumps({"data": self.locked[url.rsplit("/", 1)[1]], "expires": 1999999999}))
        return route.abort()

    def elsewhere(self) -> list[str]:
        """What the page asked for that isn't the website, a store's picture or the share server."""
        return [u for u in self.asked if not u.startswith((self.base, SHARE + "/v1/sets/") + IMAGE_HOSTS)]

    def signed_in(self, address="/demo/"):
        """The demo, past its pretend sign-in, with the library shown."""
        self.page.goto(self.base + address)
        self.page.locator(".demo-go").click()
        self.page.locator(".slot").first.wait_for(timeout=15000)

    def evaluate(self, script, arg=None):
        """What a script in the page gives back."""
        return self.page.evaluate(script, arg)

    def code(self) -> str:
        """A set's code, as Hoard shares one: a product in the demo's library, and one that isn't."""
        from hoard import sets   # (in this test's own data folder: IsolatedTestCase)
        owned = next(p for p in self.data["products"] if p["place"] == "library")
        got, _ = sets.share_code({"name": "Party night", "note": "Shared with you", "items": ["a", "b"], "products": {
            "a": {"store": owned["store"], "id": owned["id"], "name": owned["name"], "creator": owned["creator"],
                  "url": owned["url"], "thumbnail": owned["thumbnail"]},
            "b": {"store": "booth", "id": "123456", "name": "Someone's Jacket", "creator": "A Shop",
                  "url": "https://booth.pm/en/items/123456", "thumbnail": "https://booth.pximg.net/c/x.jpg"}}})
        return got

    def sets_named(self) -> list[str]:
        """The Sets tab's sets, by name, as the stand-in has them."""
        return self.evaluate("fetch('/api/sets').then(r => r.json()).then(d => d.sets.map(s => s.name))")

    def test_sign_in_library_details_and_a_set(self):
        self.page.goto(self.base + "/demo/")
        self.assertTrue(self.page.locator(".demo-cover").is_visible(), "it starts by saying what Hoard is")
        self.assertEqual(self.page.locator(".demo-store b").all_text_contents(), ["Gumroad"],
                         "the demo's store, signed in (Jinxxy's no longer: 5.2.1)")
        self.page.locator(".demo-go").click()
        self.page.locator(".slot").first.wait_for(timeout=15000)
        owned = [p for p in self.data["products"] if p["place"] == "library"]
        self.assertEqual(self.page.locator(".slot").count(), len(owned), "the library: every product listed")
        self.page.locator(".slot").first.click()
        self.page.locator("#detail").wait_for(timeout=10000)
        self.assertIn(self.page.locator("#detail h2, #detail .d-name").first.text_content().strip(), {p["name"] for p in owned})
        self.page.keyboard.press("Escape")
        self.page.locator('#storeSeg [data-store="Sets"]').click()
        self.page.locator("[data-setopen]").first.click()
        self.page.get_by_text("Spooky night").first.wait_for(timeout=10000)
        self.assertEqual(self.errors, [])
        self.assertEqual(self.elsewhere(), [], "nothing leaves the browser but the stores' pictures")
        self.assertTrue(any(u.startswith(IMAGE_HOSTS) for u in self.asked), "the pictures, from the stores themselves")

    def test_it_opens_on_what_hoard_is_not_a_sign_in_form(self):
        """The first-time tester's T-DEMO-1: the demo opened on what looked like a store's sign-in, an email filled in
        beside a password box, before it said what Hoard is (on a website, that looks like a page fishing for a
        password, and Hoard never asks for one). It opens on what Hoard is, with the demo's stores signed in as a
        picture labelled as one: nothing to type in, and no password box anywhere."""
        self.page.goto(self.base + "/demo/")
        cover = self.page.locator(".demo-cover")
        cover.wait_for(timeout=15000)
        said = cover.inner_text()
        self.assertIn("Hoard keeps what you've bought for VRChat", said)
        self.assertLess(said.index("Hoard keeps what you've bought"), said.index("A picture, not a form"), "what Hoard is, first")
        self.assertIn("Hoard never sees your password", said)
        self.assertEqual(cover.locator("input, textarea, select, [contenteditable]").count(), 0, "nothing to type in")
        self.assertEqual(self.page.locator("input[type=password]:visible").count(), 0, "no password box")
        self.assertEqual(cover.locator("figure.demo-picture").get_attribute("aria-label"), "A picture of the demo's stores, signed in")
        self.assertEqual(self.page.locator(".demo-go").inner_text(), "Look around")
        self.page.locator(".demo-go").click()
        self.page.locator(".slot").first.wait_for(timeout=15000)
        self.assertEqual(self.errors, [])

    def test_in_other_languages(self):
        """Try Hoard in each language the website is in (demo/ja/, ...): its card, the library, a set, Local and Add your own
        with nothing left in English but the products' own names and tags; what needs Hoard says so in the language, and its
        links lead to the website's pages in it."""
        names = json.dumps(self.data, ensure_ascii=False).lower()   # (the products, sets, creators and tags it's filled with)
        plain = lambda text: re.sub(r"^#|[\s\d]+$", "", text).lower()   # noqa: E731
        # (nor are sizes, a program's path, browsers, the examples in a field, and a tile's label: its name, creator and store)
        same = re.compile(r".+\(.+, (?:Gumroad|Local)\)|[\d.,]+ [KMG]B|[A-Z]:\\.+|Google Chrome|Microsoft Edge|discord://\.\.\.|[\w.]+\.(?:store|com)(?:/\w+)?(?: [\w./]+)*")
        for lang, title, its_set, needs_hoard in (("ja", "Hoardを試す", "ハロウィンの夜", "コンピューターのHoardが必要です"),
                                                  ("ko", "Hoard 써 보기", "으스스한 밤", "컴퓨터의 Hoard가 필요해요"),
                                                  ("pt-BR", "Experimente o Hoard", "Noite assombrada", "precisa do Hoard|Hoard no seu computador")):
            with self.subTest(lang):
                folder = site_translations.LANGS[lang]["folder"]
                self.page.goto(self.base + "/demo/")
                self.page.evaluate("sessionStorage.clear()")   # (as someone who's just come, each time)
                self.page.goto(self.base + f"/demo/{folder}")
                self.assertEqual(self.evaluate("document.documentElement.lang"), lang)
                self.page.get_by_role("heading", name=title).wait_for(timeout=15000)
                self.assertEqual(self.page.locator(".demo-language").all_text_contents(),
                                 ["English", *(info["name"] for code, info in site_translations.LANGS.items() if code != lang)])
                left = set(self.evaluate("I18N.untranslated()"))
                self.page.locator(".demo-go").click()
                self.page.locator(".slot").first.wait_for(timeout=15000)
                left.update(self.evaluate("I18N.untranslated()"))
                self.page.locator('#storeSeg [data-store="Sets"]').first.click()
                self.page.locator("[data-setopen]").first.click()
                self.page.get_by_text(its_set).first.wait_for(timeout=10000)   # (its made-up set, named in the language)
                left.update(self.evaluate("I18N.untranslated()"))
                self.page.locator('nav.apptabs a[href*="store=Local"]').click()   # (its tab: no GitHub Pages here for /demo/ja/downloads)
                self.page.locator('#viewBar [data-local-do="add"]').first.click(timeout=15000)
                self.page.locator(".demo-try").wait_for()
                left.update(self.evaluate("I18N.untranslated()"))
                self.assertEqual([t for t in sorted(left) if plain(t) not in names and not same.fullmatch(t)], [])
                self.assertEqual(self.evaluate("[...document.querySelectorAll('.demo-try a')].map(a => new URL(a.href).pathname)"), [f"/{folder}manifest.html"])
                self.evaluate("fetch('/api/refresh', {method: 'POST', body: '{}'})")
                self.assertRegex(self.page.locator(".demo-note").text_content(), needs_hoard)
                self.assertEqual(self.errors, [])
                self.assertEqual(self.elsewhere(), [])

    def test_its_language_goes_there_and_back(self):
        """Settings' language: each is the same demo at another address, opened there with what you've changed; the system's own
        stays."""
        self.signed_in()
        choose = "to => fetch('/api/settings', {method: 'POST', body: JSON.stringify({display: {language: to}})}).then(r => { if (r.ok) location.reload(); return r.status; })"
        for to, path in (("ja", "/demo/ja/"), ("pt-BR", "/demo/pt-br/"), ("ko", "/demo/ko/"), ("en", "/demo/")):
            with self.page.expect_navigation(wait_until="load"):
                self.evaluate(choose, to)
            self.page.wait_for_url(self.base + path)
            self.page.locator(".slot").first.wait_for(timeout=15000)
            self.assertEqual(self.evaluate("document.documentElement.lang"), to)
        self.assertEqual(self.evaluate(choose, "fr"), 409, "a language Hoard isn't in")
        self.assertEqual(self.page.url, self.base + "/demo/")

    def test_changes_last_until_the_tab_is_closed(self):
        self.signed_in()
        key = self.data["answers"]["/api/library"]["items"][0]["tag_key"]
        self.evaluate("""key => Promise.all([
            fetch('/api/tags', {method: 'POST', body: JSON.stringify({action: 'assign', keys: [key], add: ['Favourite']})}),
            fetch('/api/marks', {method: 'POST', body: JSON.stringify({kind: 'archived', on: true, keys: [key]})}),
            fetch('/api/sets', {method: 'POST', body: JSON.stringify({action: 'create', name: 'Mine', items: [key]})})])""", key)
        self.page.reload()
        self.page.locator(".slot").first.wait_for(timeout=15000)
        item = self.evaluate("key => fetch('/api/library').then(r => r.json()).then(d => d.items.find(i => i.tag_key === key))", key)
        self.assertEqual((item["tags"], item["mark"]), (["favourite"], "archived"), "kept for the tab, past a reload")
        self.assertIn("Mine", self.sets_named())
        fresh = self.browser.new_page()   # (another tab: a demo of its own)
        fresh.route("**/*", self.answer)
        fresh.goto(self.base + "/demo/")
        self.assertTrue(fresh.locator(".demo-cover").is_visible(), "a new tab starts afresh")

    def test_a_look_chosen_shows_in_every_view(self):
        """Issue #459: a theme, light or dark, and a style chosen in Settings showed in the Library only: Downloads and
        Local read how Hoard looks from their own answer, which the demo didn't change. Every view, past a reload."""
        self.signed_in()
        themes = sorted(self.data["themes"])
        theme = next(t for t in themes if t != self.data["answers"]["/api/settings"]["display"].get("theme"))
        want = self.data["themes"][theme]["light"]
        self.evaluate("t => { savePart({display: {theme: t, mode: 'light', style: 'workbench'}}); return saving; }", theme)   # (as Settings saves it)
        look = "() => [document.getElementById('theme').textContent.trim(), document.documentElement.dataset.style || '']"
        for n, view in enumerate(("Library", "Downloads", "Local", "Library") * 2):
            if n == 4:
                self.page.reload()
                self.page.locator(".slot").first.wait_for(timeout=15000)
            self.page.locator("nav.apptabs a", has_text=view).first.click()
            self.page.wait_for_timeout(300)
            self.assertEqual(self.evaluate(look), [want.strip(), "workbench"], f"{view} ({'after a reload' if n >= 4 else 'first'})")
        # a theme with shapes of its own (Redline's cut corners) has them in the demo too, and another theme hasn't
        shaped = "() => document.documentElement.dataset.look || ''"
        self.evaluate("t => { savePart({display: {theme: t}}); return saving; }", "redline")
        self.page.wait_for_function(f"() => ({shaped})() === 'redline'")
        self.evaluate("t => { savePart({display: {theme: t}}); return saving; }", "hoard")
        self.page.wait_for_function(f"() => ({shaped})() === ''")
        self.assertEqual(self.errors, [])

    def test_a_shared_set_from_the_set_viewer(self):
        code = self.code()
        self.page.goto(self.base + "/demo/#import=" + code)
        self.assertEqual(self.evaluate("location.hash"), "", "taken out of the address before the app reads it")
        self.page.locator(".demo-go").click()
        box = self.page.locator("dialog[open] input:visible").first
        box.wait_for(timeout=15000)
        self.assertEqual(box.input_value(), code, "offered as Add a shared set does: nothing's added until it's said")
        self.page.keyboard.press("Enter")
        self.page.get_by_text("Added the shared set.").wait_for(timeout=10000)
        party = self.evaluate("fetch('/api/sets').then(r => r.json()).then(d => d.sets.find(s => s.name === 'Party night'))")
        self.assertEqual([i["owned"] for i in party["items"]], [True, False], "what's in the library is yours")
        self.assertTrue(party["from_link"], "kept apart from your own, its photos shown when you ask, as in Hoard")
        self.assertEqual(self.elsewhere(), [])

    def test_a_shared_sets_pictures(self):
        """Issue #460: a set shared from Hoard showed every product it brought as its initials in the demo, even those
        whose picture it carries (from their store's own image host). Each shows its picture now: the library's own
        for one you have, the set's for one you don't, and initials only for one without (Jinxxy's: Hoard loads no
        picture from Jinxxy since 5.2.1). As it is after going to Downloads and back, and after a product's taken out."""
        from hoard import sets
        owned = next(p for p in self.data["products"] if p["place"] == "library")
        code, _ = sets.share_code({"name": "Druffle Fluff", "items": ["a", "b", "c", "d"], "products": {
            "a": {"store": owned["store"], "id": owned["id"], "name": owned["name"], "creator": owned["creator"],
                  "url": owned["url"], "thumbnail": owned["thumbnail"]},
            "b": {"store": "gumroad", "id": "fluff", "name": "Fluff Tail", "creator": "Druffle",
                  "url": "https://druffle.gumroad.com/l/fluff", "thumbnail": "https://public-files.gumroad.com/fluff.png"},
            "c": {"store": "booth", "id": "77", "name": "No Picture Hat", "creator": "A Shop", "url": "https://booth.pm/en/items/77"},
            "d": {"store": "jinxxy", "id": "j1", "name": "Jinxxy Paws", "creator": "Kit", "url": "https://jinxxy.com/kit/paws"}}})
        self.signed_in()
        self.evaluate(f"() => {{ addSharedSet({json.dumps(code)}); }}")
        self.page.locator("dialog[open] input:visible").first.wait_for(timeout=10000)
        self.page.keyboard.press("Enter")
        self.page.get_by_text("Added the shared set.").wait_for(timeout=10000)

        def shown():
            """Each product of the set, as its tile shows it: the picture's address, or its initials."""
            self.page.locator('#storeSeg [data-store="Sets"]').click()
            self.page.locator("[data-setopen]", has_text="Druffle Fluff").first.click()
            self.page.get_by_text("Fluff Tail").first.wait_for(timeout=10000)
            return self.evaluate("""names => Object.fromEntries(names.map(name => {
                const tile = [...document.querySelectorAll('.slot')].find(t => t.offsetParent && t.textContent.includes(name));
                return [name, tile ? (tile.querySelector('.art img') || {}).src || 'initials' : 'not shown']; }))""",
                                 [owned["name"], "Fluff Tail", "No Picture Hat", "Jinxxy Paws"])
        first = shown()
        self.assertEqual(first.get("Fluff Tail"), "https://public-files.gumroad.com/fluff.png", first)
        self.assertEqual(first.get(owned["name"]), owned["thumbnail"], "the library's own picture")
        self.assertEqual((first.get("No Picture Hat"), first.get("Jinxxy Paws")), ("initials", "initials"))
        self.page.locator("nav.apptabs a", has_text="Downloads").click()
        self.page.wait_for_timeout(300)
        self.page.locator("nav.apptabs a", has_text="Library").click()
        self.page.wait_for_timeout(300)
        self.assertEqual(shown(), first, "the same, after going away and back")
        made = next(s for s in self.evaluate("fetch('/api/sets').then(r => r.json()).then(d => d.sets)") if s["name"] == "Druffle Fluff")
        self.evaluate("([id, key]) => apiPost('/api/sets', {action: 'remove', id, items: [key]})", [made["id"], made["items"][0]["key"]])
        self.page.reload()
        self.page.locator(".slot").first.wait_for(timeout=15000)
        self.assertEqual(shown().get("Fluff Tail"), "https://public-files.gumroad.com/fluff.png", "its picture, in its new place")
        self.assertFalse(any("jinxxy" in u for u in self.asked), "nothing asked of Jinxxy")
        self.assertEqual(self.errors, [])

    def test_the_tour_is_offered_and_says_what_needs_hoard(self):
        """Issue #463: a first visit is offered the tour, as Hoard's first start is; its steps that show what only
        Hoard on your computer does say so; taken (or put off), it isn't offered again in that tab, and the page's
        own choices it keeps (the tour taken, a sort) are kept without a word that they need Hoard."""
        self.signed_in()
        self.page.locator("#tourNote:not([hidden])").wait_for(timeout=10000)
        self.page.locator('[data-tour-note="go"]').click()
        body = self.page.locator("#tourBody")
        body.wait_for(timeout=10000)
        for _ in range(40):   # on through the Library's steps, to Sync's
            if self.page.locator("#tourTitle").text_content() == "Sync":
                break
            self.page.locator('[data-tour="next"]').click()
            self.page.wait_for_timeout(150)
        self.assertEqual(self.page.locator("#tourTitle").text_content(), "Sync")
        self.assertIn("In the demo, Sync doesn't read any store", body.text_content())
        self.page.locator('[data-tour="end"]').click()
        self.page.wait_for_timeout(700)   # (the page's choices, saved a moment after)
        self.assertNotIn("needs Hoard", self.page.locator(".demo-note").text_content(), "the tour taken: kept, not refused")
        self.page.reload()
        self.page.locator(".slot").first.wait_for(timeout=15000)
        self.page.wait_for_timeout(1500)
        self.assertTrue(self.page.locator("#tourNote").is_hidden(), "taken: not offered again in this tab")
        self.assertEqual(self.errors, [])

    def test_the_tours_notes_on_disk_space_and_projects_read_plainly(self):
        """The first-time tester: the demo's note on the tour's Disk space step read "Disk space is your own drives':
        here it's the demo's.", and its note on Projects said they need Hoard while a product showed "Used in My
        Avatar". They say plainly what Hoard shows and what the demo does (My Avatar is its made-up project)."""
        self.signed_in()
        said = self.evaluate(f"{WORDS}(TOUR_STEPS.find(s => s.id === 'space'))")
        self.assertIn("In Hoard, Disk space shows what's on your own drives. Here it shows the demo's sample files.", said)
        self.assertNotIn("drives'", said)
        projects = self.evaluate(f"{WORDS}(TOUR_STEPS.find(s => s.id === 'projects'))")
        self.assertIn("a made-up project, My Avatar", projects)
        self.assertNotIn("this needs Hoard", projects)
        self.assertEqual(self.errors, [])

    def test_start_over(self):
        """Issue #461: Start over puts the demo back as a first visit has it (signed out, the sample library's sets and
        look, the tour offered), from the demo's own page, without bringing a set in again; and only the demo's own."""
        self.page.on("dialog", lambda d: d.accept())
        self.page.goto(self.base + "/demo/#import=" + self.code())
        self.page.locator(".demo-go").click()
        self.page.locator("dialog[open] input:visible").first.wait_for(timeout=15000)
        self.page.keyboard.press("Enter")
        self.page.get_by_text("Added the shared set.").wait_for(timeout=10000)
        theme = next(t for t in sorted(self.data["themes"]) if t != self.data["answers"]["/api/settings"]["display"].get("theme"))
        self.evaluate("t => { savePart({display: {theme: t, mode: 'light'}}); return saving; }", theme)
        self.evaluate("() => { localStorage.setItem('hoard-tile-size', '3'); localStorage.setItem('website-own', 'kept'); }")
        self.assertIn("Party night", self.sets_named())
        self.page.locator(".demo-again").click()
        self.page.locator("dialog[open]").get_by_role("button", name="Start over").click()
        self.page.locator(".demo-cover").wait_for(timeout=15000)
        self.assertTrue(self.page.url.endswith("/demo/"), self.page.url)
        self.page.locator(".demo-go").click()
        self.page.locator(".slot").first.wait_for(timeout=15000)
        self.page.wait_for_timeout(1200)
        self.assertEqual(self.page.locator("dialog[open]").count(), 0, "the set isn't offered again")
        self.assertNotIn("Party night", self.sets_named())
        self.assertEqual(self.evaluate("fetch('/api/settings').then(r => r.json()).then(d => d.display.theme)"),
                         self.data["answers"]["/api/settings"]["display"].get("theme"))
        self.assertFalse(self.page.locator("#tourNote").is_hidden(), "the tour, offered again")
        self.assertEqual(self.evaluate("[localStorage.getItem('hoard-tile-size'), localStorage.getItem('website-own')]"),
                         [None, "kept"], "only the demo's own")
        self.assertEqual(self.errors, [])

    def test_convert_prices_to(self):
        """Issue #462: Convert prices to, on a wishlist, gave nothing in the demo (its rates are Hoard's to read). The
        demo has the rates its build read, dated: each price's estimate beside it, and the total's; a currency with
        no rate says so and the prices stay; Original prices puts them back."""
        self.signed_in()
        self.page.locator('#storeSeg [data-store="Sets"]').click()
        self.page.locator("[data-setopen]", has_text="Wishlist").first.click()
        convert = self.page.locator("select[data-wishconvert]")
        convert.wait_for(timeout=10000)
        before = self.page.locator(".ext-price").all_text_contents()
        self.assertTrue(before, "the wishlist's prices")
        currencies = {re.sub(r"[\d.,\s]", "", t) for t in before}
        target = next(c for c in ("GBP", "USD", "JPY") if c not in "".join(currencies) and {"GBP": "£", "USD": "$", "JPY": "¥"}[c] not in "".join(currencies))
        convert.select_option(target)
        self.page.get_by_text("Estimated with Frankfurter's reference rates from 2026-11-27").wait_for(timeout=10000)
        self.assertTrue(any(t.startswith("≈") for t in self.page.locator(".ext-price").all_text_contents()), "the estimates")
        self.page.locator("select[data-wishconvert]").select_option("KRW")
        self.page.get_by_text("There's no rate for this currency, so original prices are shown.").wait_for(timeout=10000)
        self.page.locator("select[data-wishconvert]").select_option("")
        self.page.wait_for_timeout(300)
        self.assertEqual(self.page.locator(".ext-price").all_text_contents(), before, "the original prices again")
        self.assertEqual(self.errors, [])

    def test_suggested_tags_and_look_inside_match_the_demo(self):
        """The first-time tester: the tour talks about Suggested tags, and the demo's were always "No suggestions
        here" (its few products share words in twos, and Hoard suggests at three); and it asked you to try Look inside,
        which the demo can't do. The demo suggests tags, and Look inside's step doesn't wait for you to try it and says
        it works in Hoard."""
        self.signed_in()
        self.assertGreater(self.page.locator("#tags .chip.sugg").count(), 0, "suggestions")
        self.assertNotIn("No suggestions here", self.page.locator("#tags").inner_text())
        inside = self.evaluate(f"(() => {{ const s = TOUR_STEPS.find(s => s.id === 'inside'); return [!!s.done, {WORDS}(s)]; }})()")
        self.assertEqual(inside[0], False, "Next, not Skip: nothing to wait for")
        self.assertIn("In Hoard, it opens your own downloads.", inside[1])
        self.assertEqual(self.errors, [])

    def test_the_demos_note_keeps_out_of_the_way(self):
        """The first-time tester: the demo's note at the corner covered the selection bar and Downloads' Check now, and
        after Look inside it said "that needs Hoard..." in lower case. It moves above the selection bar while that's
        shown, the filters leave room under their last line for it, and it starts with a capital."""
        self.signed_in()
        slots = self.page.locator("#grid .slot")
        slots.nth(0).click(modifiers=["Control"])
        slots.nth(1).click(modifiers=["Control"])
        self.page.locator("#bulk:not([hidden])").wait_for(timeout=5000)
        self.page.wait_for_timeout(200)
        bar = self.page.locator("#bulk").bounding_box()
        note = self.page.locator(".demo-note").bounding_box()
        self.assertLessEqual(note["y"] + note["height"], bar["y"], "the note is above the bar")
        self.page.keyboard.press("Escape")
        self.page.locator("#bulk").wait_for(state="hidden", timeout=5000)
        self.page.wait_for_timeout(200)
        self.assertGreater(self.page.locator(".demo-note").bounding_box()["y"], note["y"], "back at the corner")
        self.evaluate("fetch('/api/look-inside', {method: 'POST', body: JSON.stringify({path: 'x.unitypackage'})})")
        self.assertEqual(self.page.locator(".demo-note > span").inner_text(), "That needs Hoard on your computer.")
        self.page.goto(self.base + "/demo/downloads.html")   # (the file: this test serves the site without GitHub Pages)
        self.page.locator(".slot").first.wait_for(timeout=15000)
        self.assertGreaterEqual(self.page.locator("#filters").evaluate("e => parseFloat(getComputedStyle(e).paddingBottom)"), 72)
        self.assertEqual(self.errors, [])

    def test_a_link_to_it_shows_hoard(self):
        """Issue #458: a link to the demo, shared, shows Hoard's picture and gold and says it's the demo (in the HTML a
        link's preview is made from, before any script), and a first visit's sign-in is in the website's colours."""
        for name, address in (("index.html", "https://hoard.furryup.link/demo/"), ("downloads.html", "https://hoard.furryup.link/demo/downloads")):
            html = self.root.joinpath("demo", name).read_text("utf-8")
            head = html.split("</head>", 1)[0]
            meta = dict(re.findall(r'<meta (?:property|name)="([^"]+)" content="([^"]*)"', head))
            self.assertEqual((meta["og:title"], meta["og:url"], meta["og:image"], meta["twitter:card"], meta["theme-color"]),
                             ("Try Hoard: the demo", address, "https://hoard.furryup.link/img/social.jpg", "summary_large_image", "#F0B429"), name)
            self.assertIn("in your browser", meta["og:description"])
            self.assertEqual(head.count('name="description"'), 1, "one description")
        self.page.emulate_media(color_scheme="dark")
        self.page.goto(self.base + "/demo/")
        go = self.page.locator(".demo-go")
        go.wait_for(timeout=15000)
        self.assertEqual(go.evaluate("b => getComputedStyle(b).backgroundColor"), "rgb(240, 180, 41)", "the website's gold")
        self.assertEqual(self.page.locator(".demo-card").evaluate("c => getComputedStyle(c).backgroundColor"), "rgb(43, 37, 32)")

    def test_a_short_link_and_a_file(self):
        self.signed_in()
        # the set locked as Hoard locks one for a short link (AES-GCM, by its key), here with the browser's own crypto
        key, self.locked["AbCdEf1234"] = self.evaluate("""async code => {
            const b64u = b => btoa(String.fromCharCode(...b)).replace(/\\+/g, '-').replace(/\\//g, '_').replace(/=+$/, '');
            const key = crypto.getRandomValues(new Uint8Array(16)), iv = crypto.getRandomValues(new Uint8Array(12));
            const k = await crypto.subtle.importKey('raw', key, 'AES-GCM', false, ['encrypt']);
            const locked = new Uint8Array(await crypto.subtle.encrypt({ name: 'AES-GCM', iv,
              additionalData: new TextEncoder().encode('Hoard set S1') }, k, new TextEncoder().encode(code)));
            const all = new Uint8Array(12 + locked.length); all.set(iv); all.set(locked, 12);
            return [b64u(key), b64u(all)]; }""", self.code())
        self.evaluate(f"() => {{ addSharedSet({json.dumps(f'{self.base}/set.html#S1.AbCdEf1234.{key}')}); }}")
        self.page.locator("dialog[open] input:visible").first.wait_for(timeout=10000)
        self.page.keyboard.press("Enter")
        self.page.get_by_text("Added the shared set.").wait_for(timeout=10000)
        self.assertIn(SHARE + "/v1/sets/AbCdEf1234", self.asked, "the locked set, from the share server")
        self.assertFalse(any(key in u for u in self.asked), "its key is never sent anywhere")
        doc = {"format": "hoard-set", "version": 1, "set": {"name": "From a file", "kind": "wishlist", "items": ["x"],
               "products": {"x": {"store": "gumroad", "name": "A hat", "creator": "Someone"}}}}
        made = self.evaluate("doc => fetch('/api/sets', {method: 'POST', body: JSON.stringify({action: 'import-json', file: doc})}).then(r => r.json())", doc)
        self.assertTrue(made["ok"])
        self.assertEqual(self.sets_named()[-2:], ["Party night", "From a file"])

    def test_stores_says_sign_ins_are_kept_as_on_windows(self):
        """The first-time tester: the demo (which looks like Hoard on Windows) said in Stores that sign-ins can't be
        saved because the computer has no keyring: the Linux computer that built it hasn't one. Stores says they're
        kept as Hoard on Windows keeps them."""
        self.signed_in()
        self.page.locator("#menuBtn").click()
        self.page.locator("#storesBtn").click()
        self.page.locator("#stores:not([hidden])").wait_for(timeout=10000)
        self.assertTrue(self.page.locator("#signinsMissing").is_hidden(), "no keyring warning")
        self.assertEqual(self.page.locator("#signinsNote").inner_text(), "encrypted by your Windows account")
        self.assertEqual(self.errors, [])

    def test_what_needs_hoard_says_so(self):
        self.signed_in()
        got = self.evaluate("fetch('/api/download', {method: 'POST', body: '{}'}).then(r => r.status)")
        self.assertEqual(got, 409)
        self.assertIn("needs Hoard on your computer", self.page.locator(".demo-note").text_content())
        self.assertEqual(self.page.locator(".demo-note a").get_attribute("href"), "/#download")

    def test_a_set_shows_in_downloads_too(self):
        """Downloads keeps its own list of the sets: one made, renamed or deleted shows there as in the Library."""
        self.signed_in()
        key = self.data["answers"]["/api/assets"]["assets"][0]["tag_key"]
        made = self.evaluate("key => fetch('/api/sets', {method: 'POST', body: JSON.stringify({action: 'create', name: 'Mine', items: [key]})}).then(r => r.json())", key)
        downloads = lambda: {s["id"]: s for s in self.evaluate("fetch('/api/assets').then(r => r.json()).then(d => d.sets)")}  # noqa: E731
        self.assertEqual((downloads()[made["made"]]["name"], downloads()[made["made"]]["items"]), ("Mine", [key]))
        self.evaluate("id => fetch('/api/sets', {method: 'POST', body: JSON.stringify({action: 'rename', id, name: 'Ours'})})", made["made"])
        self.assertEqual(downloads()[made["made"]]["name"], "Ours")
        spooky = next(s["id"] for s in self.data["answers"]["/api/sets"]["sets"] if s["name"] == "Spooky night")
        self.evaluate("id => fetch('/api/sets', {method: 'POST', body: JSON.stringify({action: 'delete', id})})", spooky)
        self.assertNotIn(spooky, downloads())

    def test_a_tab_opened_in_a_new_tab(self):
        """Ctrl+click on a tab opens the demo's own page in a new tab, and the tab goes on working as one here."""
        self.signed_in()
        tab = self.page.locator("nav.apptabs a", has_text="Downloads")
        # Each click as the page's own handlers left it (a listener on the window, after theirs): on CI, once in a while,
        # no tab opened and nothing said why. This says what the click was, what it reached and where the page went.
        self.evaluate("""() => { window.clicksSeen = []; addEventListener('click', e => window.clicksSeen.push({
            ctrl: e.ctrlKey, button: e.button, trusted: e.isTrusted, prevented: e.defaultPrevented,
            target: e.target.outerHTML.slice(0, 160), href: e.target.closest('a') && e.target.closest('a').getAttribute('href')})); }""")
        # The demo's part is the click: the link's address is the demo's own while the browser acts on it, and nothing stops
        # it. Opening the tab is the browser's. Playwright tells of a tab only once its page has begun to load, and on CI, now
        # and then, it told of none, twice in a row, for a click that had all of that. So it's the server that's asked: the
        # new tab is what asks it for the demo's Downloads, as this page stays where it is, and what this page asks for
        # goes by self.asked too. When nothing did, the browser's own list says whether there's a tab.
        browser = self.browser.new_browser_cdp_session()
        tabs = lambda: [t["url"] for t in browser.send("Target.getTargets")["targetInfos"] if t["type"] == "page"]   # noqa: E731
        asked, before, served = len(self.asked), len(tabs()), len(Quiet.served)
        opened = lambda: "/demo/downloads" in Quiet.served[served:]   # noqa: E731
        tab.click(modifiers=["Control"])
        until = time.monotonic() + 30
        while not opened() and time.monotonic() < until:
            self.page.wait_for_timeout(50)
        clicks = self.evaluate("window.clicksSeen")
        if not opened():
            splash = self.evaluate("() => { const s = document.getElementById('splash'); return s ? s.className : 'gone'; }")
            self.fail(f"No tab asked for the demo's Downloads: clicks {clicks}; the page is at {self.page.url}; it asked for {self.asked[asked:]}; "
                      f"the server was asked for {Quiet.served[served:]}; the browser's tabs {tabs()}, {before} before; the splash: {splash!r}")
        self.assertEqual([(c["ctrl"], c["trusted"], c["prevented"], c["href"]) for c in clicks], [(True, True, False, "/demo/downloads")])
        self.assertNotIn(self.base + "/demo/downloads", self.asked[asked:], "asked for by the new tab, not this one")
        self.assertTrue(self.page.url.endswith("/demo/"), self.page.url)
        self.assertGreater(len(tabs()), before)
        for other in self.page.context.pages[1:]:
            other.close()
        self.page.wait_for_timeout(100)
        self.assertEqual(tab.get_attribute("href"), "/downloads", "its own address, back")
        tab.click()
        self.page.wait_for_function("document.querySelector('.apptabs a[aria-current]')?.textContent === 'Downloads'")
        self.assertTrue(self.page.url.endswith("/demo/downloads"))
        self.assertEqual(self.evaluate("performance.getEntriesByType('navigation').length"), 1, "in the page, not loaded again")

    def test_a_damaged_code_says_so(self):
        self.signed_in()
        got = self.evaluate("fetch('/api/sets', {method: 'POST', body: JSON.stringify({action: 'import', code: 'H1.abc$'})}).then(r => r.json())")
        self.assertEqual(got["error"], "That set code is damaged or cut short. Copy all of it and try again.")
        twice = self.code()
        self.evaluate("code => fetch('/api/sets', {method: 'POST', body: JSON.stringify({action: 'import', code})})", twice)
        party = self.evaluate("fetch('/api/sets').then(r => r.json()).then(d => d.sets.find(s => s.name === 'Party night'))")
        self.assertEqual(len(party["items"]), len({i["key"] for i in party["items"]}), "each product once")

    def in_local(self):
        """The demo, past its sign-in, with Local shown (by its tab: this test serves the site without GitHub Pages,
        where /demo/downloads is Downloads)."""
        self.signed_in()
        self.page.locator('nav.apptabs a[href*="store=Local"]').click()
        self.page.locator(".slot", has_text="Hoard Mascot Sticker").wait_for(timeout=15000)

    def tried(self) -> list[dict]:
        """The products tried in Local (Add your own, or handed over by the manifest maker), as the stand-in has them."""
        return self.evaluate("fetch('/api/assets').then(r => r.json()).then(d => d.assets.filter(a => a.tried))")

    def test_the_example_product_in_local(self):
        """Hoard's example product (examples/), in Local as Hoard adds it: Hoard ready, with its own picture."""
        example = next(a for a in self.data["answers"]["/api/assets"]["assets"] if a["store"] == "Local")
        self.assertEqual((example["name"], example["creator"], example["manifest"]["asset_id"]),
                         ("Hoard Mascot Sticker", "Hoard", "hoard.mascot-sticker"))
        self.assertTrue((self.root / "demo" / "example" / "preview.png").is_file(), "its picture, beside the demo")
        self.in_local()
        self.page.locator(".slot", has_text="Hoard Mascot Sticker").click()
        self.page.locator("#detail .d-ready .ready-chip").wait_for(timeout=5000)
        self.assertIn("Described by its creator: version 1.0.0.", self.page.locator("#detail .d-ready").inner_text())
        self.assertEqual(self.errors, [])

    def test_a_product_handed_over_by_the_manifest_maker(self):
        """The website's manifest maker hands what it made to the demo (in localStorage, for a moment): straight to
        Local, past the welcome, shown as Hoard shows a product it added with that manifest (Hoard ready, its picture,
        its Jinxxy page kept as a link and never read). It's read once, taken away, and gone when the page is left;
        an old one isn't used, and one that doesn't check out says why."""
        mine = {"schema_version": 1, "asset_id": "kitsu.fox-jacket", "name": "Fox Jacket", "creator": "Kitsu", "version": "1.2",
                "category": "Clothing", "compatible_avatars": ["Rusk"], "thumbnail": "preview.png",
                "store_links": {"jinxxy": "https://jinxxy.com/kitsu/FoxJacket"}, "files": ["Fox_Jacket.unitypackage", "preview.png"]}
        picture = "data:image/png;base64," + base64.b64encode(PNG).decode()
        hand = "([h, ago]) => localStorage.setItem('hoard-demo-try', JSON.stringify({...h, at: Date.now() - ago}))"
        # (the page opened afresh: a new address that differs only after its # wouldn't load it again)
        fresh = lambda address: (self.page.goto("about:blank"), self.page.goto(self.base + address))  # noqa: E731
        self.page.goto(self.base + "/demo/")
        self.evaluate(hand, [{"text": json.dumps(mine), "names": mine["files"], "name": "Fox Jacket", "picture": picture}, 0])
        fresh("/demo/downloads.html#store=Local&try")
        self.page.locator("#detail .d-ready .ready-chip").wait_for(timeout=15000)
        self.assertIn("Fox Jacket", self.page.locator("#detail").inner_text())
        self.assertIn("Described by its creator: version 1.2.", self.page.locator("#detail .d-ready").inner_text())
        self.assertFalse(self.page.locator(".demo-cover").is_visible(), "past the welcome")
        self.assertNotIn("try", self.page.url.partition("#")[2].split("&"), "out of the address")
        self.assertIsNone(self.evaluate("localStorage.getItem('hoard-demo-try')"), "read once")
        tried = self.tried()
        self.assertEqual([(a["name"], a["creator"], a["page"], a["public"], a["source"], a["manifest"]["asset_id"],
                           sorted(f["path"] for f in a["files"])) for a in tried],
                         [("Fox Jacket", "Kitsu", "https://jinxxy.com/kitsu/FoxJacket", "https://jinxxy.com/kitsu/FoxJacket", "jinxxy",
                           "kitsu.fox-jacket", ["Fox_Jacket.unitypackage", "asset-manifest.json", "preview.png"])],
                         "its page as Hoard keeps it: Local's Jinxxy tab, Open on the store and Copy store link")
        self.assertEqual(self.page.locator(".slot", has_text="Fox Jacket").locator("img").first.get_attribute("src"), picture,
                         "its picture, as handed over, on its tile")
        fresh("/demo/downloads.html")   # (the page left, and opened again in the same tab)
        self.page.locator(".slot").first.wait_for(timeout=15000)
        self.assertEqual(self.tried(), [], "gone when the page is left")
        # an old one: not used
        self.evaluate(hand, [{"text": json.dumps(mine), "names": None, "name": "", "picture": ""}, 11 * 60 * 1000])
        fresh("/demo/downloads.html#try")
        self.page.locator(".slot").first.wait_for(timeout=15000)
        self.page.wait_for_timeout(1200)
        self.assertEqual(self.tried(), [])
        # one that lists a file that isn't beside it: why, and a way to see it as Hoard adds it without one
        self.evaluate(hand, [{"text": json.dumps(mine), "names": ["Fox_Jacket.unitypackage"], "name": "Fox Jacket", "picture": ""}, 0])
        fresh("/demo/downloads.html#store=Local&try")
        said = self.page.locator(".demo-try .demo-try-said")
        said.locator("li").first.wait_for(timeout=15000)
        self.assertEqual(said.locator("li").inner_text(), "files: not in the asset: preview.png.")
        said.get_by_role("button", name="See it as Hoard would, without one").click()
        self.page.locator("#detail", has_text="Fox Jacket").wait_for(timeout=5000)
        self.assertEqual([(a["name"], a["manifest"], [f["path"] for f in a["files"]]) for a in self.tried()],
                         [("Fox Jacket", None, ["Fox_Jacket.unitypackage"])], "without Hoard ready")
        self.assertEqual(self.elsewhere(), [], "nothing asked of Jinxxy, or anywhere else")
        self.assertEqual(self.errors, [])

    def test_add_your_own(self):
        """Add your own, in the demo's Local: a creator's zip (here Hoard's example product's), read in the browser and
        shown as Hoard shows it; one whose manifest doesn't check out says why."""
        import zipfile
        sys.path.insert(0, str(REPO / "scripts"))
        import example_product
        made = self.root / "mine"
        zipped = example_product.build(made)
        broken = made / "fox-jacket.zip"
        with zipfile.ZipFile(broken, "w") as z:
            z.writestr("Fox Jacket/Fox.unitypackage", b"x")
            z.writestr("Fox Jacket/asset-manifest.json", json.dumps({
                "schema_version": 1, "asset_id": "kitsu.fox-jacket", "name": "Fox Jacket", "creator": "Kitsu", "version": "1.0",
                "files": ["Fox.unitypackage", "Missing.txt"]}))
        self.in_local()
        # (the sync folder's button says what one is here too; making one needs Hoard)
        self.page.locator('#viewBar [data-local-do="sync"]').click()
        sync = self.page.locator("dialog.localsync")
        sync.get_by_text("It isn't there yet, so Hoard makes it.").wait_for(timeout=5000)
        sync.locator("[data-localsync=go]").click()
        sync.locator("[role=alert]").wait_for(timeout=5000)
        self.page.keyboard.press("Escape")
        add = self.page.locator('#viewBar [data-local-do="add"]')
        add.click()
        box = self.page.locator("dialog.demo-try")
        box.wait_for(timeout=5000)
        self.assertEqual(self.page.locator("dialog.localadd").count(), 0, "not the window that needs Hoard")
        box.locator("input[accept]").set_input_files(str(zipped))
        self.page.locator("#detail .d-ready .ready-chip").wait_for(timeout=15000)
        self.assertFalse(box.is_visible())
        tried = self.tried()
        self.assertEqual([(a["name"], a["manifest"]["asset_id"], a["thumb"] is not None) for a in tried],
                         [("Hoard Mascot Sticker", "hoard.mascot-sticker", True)])
        self.assertEqual(sorted(f["path"] for f in tried[0]["files"]),
                         ["HoardMascotSticker.unitypackage", "README.txt", "asset-manifest.json", "preview.png"])
        self.assertTrue(all(f["size"] > 0 for f in tried[0]["files"]), "each file's size, from the zip")
        add.click()
        # dropped on the window, as a zip is from a file manager
        self.evaluate("""([b64, name]) => {
            const dt = new DataTransfer();
            dt.items.add(new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], name, { type: "application/zip" }));
            document.querySelector("dialog.demo-try").dispatchEvent(new DragEvent("drop", { dataTransfer: dt, bubbles: true, cancelable: true }));
        }""", [base64.b64encode(zipped.read_bytes()).decode(), zipped.name])
        box.wait_for(state="hidden", timeout=15000)
        self.assertEqual([a["name"] for a in self.tried()], ["Hoard Mascot Sticker"] * 2, "the dropped zip, in Local")
        add.click()
        box.locator("input[accept]").set_input_files(str(broken))
        box.locator(".demo-try-said li").first.wait_for(timeout=5000)
        self.assertEqual(box.locator(".demo-try-said li").inner_text(), "files: not in the asset: Missing.txt.")
        box.get_by_role("button", name="See it as Hoard would, without one").click()
        self.page.locator("#detail", has_text="fox-jacket").wait_for(timeout=5000)
        self.assertEqual([(a["name"], a["manifest"]) for a in self.tried()][2:], [("fox-jacket", None)], "named as its zip is")
        self.assertEqual(self.elsewhere(), [])
        self.assertEqual(self.errors, [])

    def test_on_a_phone(self):
        """Try Hoard is mostly opened on a phone: nothing wider than its screen (the page, a product's details, the
        Menu), on a large phone and the smallest; Settings opens without saying something needs Hoard; the demo's note
        folds away and opens again to say so; and it's light to load (the website's own Latin fonts), with nothing of
        Jinxxy's, which Hoard no longer reaches."""
        for device in ("Pixel 7", "iPhone SE"):
            ctx = self.browser.new_context(**self.pw.devices[device])
            self.addCleanup(ctx.close)
            ctx.route("**/*", self.answer)
            page = ctx.new_page()
            page.on("pageerror", lambda e: self.errors.append(str(e)))
            fonts = {}
            page.on("response", lambda r: fonts.__setitem__(r.url, len(r.body())) if r.url.endswith(".woff2") else None)
            page.goto(self.base + "/demo/")
            page.locator(".demo-go").tap()
            page.locator(".slot").first.wait_for(timeout=15000)
            page.wait_for_timeout(600)
            wide = "() => document.documentElement.scrollWidth - innerWidth"
            self.assertEqual(page.evaluate(wide), 0, f"{device}: the library, no wider than the screen")
            on_screen = "s => { const r = document.querySelector(s).getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1; }"
            page.locator(".slot").first.tap()
            page.locator("#detail.open").wait_for()
            page.wait_for_timeout(400)
            self.assertTrue(page.evaluate(on_screen, "#detail"), f"{device}: a product's details, all on the screen")
            page.keyboard.press("Escape")
            page.locator("#menuBtn").tap()
            page.locator("#barMenu:not([hidden])").wait_for()
            self.assertTrue(page.evaluate(on_screen, "#barMenu"), f"{device}: the Menu, all on the screen")
            page.locator("#settingsBtn").tap()
            page.locator("#settingsPanel:not([hidden])").wait_for()
            page.wait_for_timeout(1500)
            self.assertNotIn("needs Hoard", page.locator(".demo-note").text_content(), f"{device}: Settings, just opened")
            page.keyboard.press("Escape")
            page.locator(".demo-fold").tap()
            self.assertIn("folded", page.locator(".demo-note").get_attribute("class"))
            self.assertTrue(page.locator(".demo-note a", has_text="Download Hoard").is_visible(), "Download Hoard stays")
            page.evaluate("fetch('/api/download', {method: 'POST', body: '{}'})")
            page.wait_for_function("() => !document.querySelector('.demo-note').classList.contains('folded')")
            page.locator('.apptabs a[href="/downloads"]').tap()
            page.wait_for_function("() => APP.active === 'downloads'")
            page.wait_for_timeout(600)
            self.assertEqual(page.evaluate(wide), 0, f"{device}: Downloads, no wider than the screen")
            self.assertTrue(fonts and max(fonts.values()) < 100_000, (device, "the Latin fonts", fonts))
        # 5.2.1: nothing of Jinxxy's, which Hoard no longer reaches (hoard/stores/policy.py): no product, no picture
        self.assertEqual([p for p in self.data["products"] if p["store"] == "jinxxy"], [])
        self.assertNotIn("jinxxy-cdn.com", self.root.joinpath("demo", "index.html").read_text("utf-8"))
        self.assertEqual(self.errors, [])

    def test_the_policy(self):
        html = self.root.joinpath("demo", "index.html").read_text("utf-8")
        policy = html.split('http-equiv="Content-Security-Policy" content="', 1)[1].split('"', 1)[0]
        self.assertIn(f"connect-src {SHARE};", policy, "nothing fetched but a short link's set")
        self.assertNotIn("unsafe-eval", policy)
        self.assertNotIn("hoard-demo-", html, "the build's own folder is never shown")
        self.signed_in()
        self.assertEqual([e for e in self.errors if "Content Security Policy" in e], [], "everything it runs is allowed")


class ShownPaths(IsolatedTestCase):
    """The build's own folder is never in the demo: on Windows, a Mac (whose /var is /private/var) or Linux. Nor is the
    home folder of the computer that built it."""

    def build_script(self):
        """scripts/build_site_demo.py, as a module."""
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_site_demo", REPO / "scripts" / "build_site_demo.py")
        demo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(demo)
        return demo

    def test_the_build_computers_home_folder_isnt_shown(self):
        """The first-time tester: the demo's Settings showed /home/runner/Hoard backups, /home/runner/ALCOM/Backups and
        /home/runner/Hoard/Support Reports (the home folder of the computer that built it) beside C:/Users/You. Those
        are shown as the demo's own folders too, and a whole drive is never taken for one."""
        from unittest import mock
        from hoard import paths
        demo = self.build_script()
        root, home = Path("/tmp/hoard-demo-ab12"), Path("/home/runner")
        with mock.patch.object(Path, "home", lambda: home), mock.patch.object(paths, "documents_dir", lambda: home):
            forms = demo.hidden(root)
        got = demo.homed({"backups": "/home/runner/Hoard backups", "alcom": "/home/runner/ALCOM/Backups",
                          "reports": "/home/runner/Hoard/Support Reports", "root": "/tmp/hoard-demo-ab12/Hoard"}, forms)
        self.assertEqual(got, {"backups": "C:/Users/You/Hoard backups", "alcom": "C:/Users/You/ALCOM/Backups",
                               "reports": "C:/Users/You/Hoard/Support Reports", "root": "C:/Users/You/Hoard"})
        with mock.patch.object(Path, "home", lambda: Path("/")), mock.patch.object(paths, "documents_dir", lambda: Path("/")):
            self.assertNotIn("/", demo.hidden(root), "a whole drive: never")

    def test_every_form_of_it(self):
        demo = self.build_script()
        windows = "C:\\Users\\Someone\\AppData\\Local\\Temp\\hoard-demo-ab12"
        got = demo.homed({"path": windows + "\\Unity\\My Avatar\\Assets", "said": f"Couldn't read {windows}\\x.zip: denied",
                          windows + "\\Hoard": [1, "/var/folders/q/hoard-demo-cd34/Hoard/Jinxxy"]},
                         [windows, "/var/folders/q/hoard-demo-cd34", "/private/var/folders/q/hoard-demo-cd34"])
        self.assertEqual(got, {"path": "C:/Users/You/Unity/My Avatar/Assets", "said": "Couldn't read C:/Users/You/x.zip: denied",
                               "C:/Users/You/Hoard": [1, "C:/Users/You/Hoard/Jinxxy"]})
        self.assertEqual(demo.homed("/private/var/folders/q/hoard-demo-cd34/Hoard", ["/var/folders/q/hoard-demo-cd34",
                                    "/private/var/folders/q/hoard-demo-cd34"]), "C:/Users/You/Hoard")
        self.assertFalse(any("hoard-demo-" in t for t in demo.texts(got)))


if __name__ == "__main__":
    unittest.main()
