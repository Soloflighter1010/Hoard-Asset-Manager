"""The website in Brazilian Portuguese (scripts/site_translations.py): every page's words have a translation and none is
left over, each page's links lead to the pages in it, what the pages' scripts draw is in it too, and the English page is
a click away from the same place. The docs in it are in test_site.py, and Try Hoard in test_site_demo.py."""
from __future__ import annotations

import functools
import html
import http.server
import io
import json
import re
import shutil
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

from tests.isolation import IsolatedTestCase

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site"
sys.path.insert(0, str(REPO / "scripts"))
import site_translations  # noqa: E402

LANG, FOLDER = "pt-BR", "pt-br/"
# the site's scripts a page loads that aren't built from site-ui/
WRITTEN = ("site-theme.js", "manifest-rules.js", "manifest-zip.js", "theme-core.js", "theme-link.js", "theme-presets.js", "demo/demo.js")


def translated(page: str) -> str:
    """One of the site's pages, in Portuguese."""
    return site_translations.translated(page, LANG, site_translations.words(LANG), site_translations.scripts_words(LANG))


class ThePages(IsolatedTestCase):
    """The pages as they're made, read without a browser."""

    def test_every_page_is_whole_in_portuguese(self):
        """Each piece of a page's words has a translation, and no translation is of words that are gone."""
        none, over = site_translations.missing(LANG)
        self.assertEqual(none, {}, "words with no translation in site/i18n/pt-BR.json: python3 scripts/site_translations.py --list")
        self.assertEqual(over, [], "translations of words no page has")

    def test_no_words_are_left_over_from_what_a_script_said(self):
        """Each translation of a script's words is of words the scripts still say. They put many together as they go (one file,
        or several), so it's their words, two by two, that are looked for: most of a sentence's, or it's gone."""
        sources = [*(REPO / "site-ui").glob("*.svelte"), *(REPO / "site-ui").glob("*.js"), *(SITE / name for name in WRITTEN),
                   REPO / "scripts" / "build_site_demo.py"]
        plain = lambda text: re.findall(r"[\w']+", html.unescape(text).lower())   # noqa: E731
        texts = [p.read_text("utf-8") for p in sources]   # (as they are, for what's in a label, and without their elements)
        said = [w for text in texts for one in (text, re.sub(r"<[^<>]*>", " ", text)) for w in plain(one)]
        words, pairs = set(said), set(zip(said, said[1:]))
        gone = []
        for script, catalog in site_translations.scripts_words(LANG).items():
            for english in catalog:
                one = plain(re.sub(r"</?\d+/?>|\{\d+\}", " ", english))
                two = list(zip(one, one[1:]))
                if not set(one) <= words or len(two) > 2 and sum(pair in pairs for pair in two) < len(two) / 2:
                    gone.append((script, english))
        self.assertEqual(gone, [])

    def test_each_page_and_its_english_one_link_each_other(self):
        for name in sorted(site_translations.pages()):
            here = "" if name == "index.html" else name
            english, ours = (SITE / name).read_text("utf-8"), translated(name)
            with self.subTest(name):
                self.assertIn(f'<html lang="{LANG}" data-folder="{FOLDER}"', ours)
                self.assertIn(f'href="{FOLDER}{here}"', english, "the English page's way to it")
                self.assertRegex(ours, rf'<a class="[^"]*lang-link" href="\.\./{re.escape(here)}"[^>]* lang="en"')
                for page in (english, ours):   # (search engines show each in its language)
                    self.assertIn(f'<link rel="alternate" hreflang="{LANG}" href="{site_translations.ADDRESS}{FOLDER}{here}">', page)
                    self.assertIn(f'<link rel="alternate" hreflang="en" href="{site_translations.ADDRESS}{here}">', page)
                self.assertIn(f'<meta property="og:url" content="{site_translations.ADDRESS}{FOLDER}{here}">', ours)

    def test_a_languages_folder_is_its_code(self):
        """Try Hoard works a language's folder out from its code (demo.js's folderOf), so that's what each folder is."""
        self.assertEqual({code: lang["folder"] for code, lang in site_translations.LANGS.items()},
                         {code: f"{code.lower()}/" for code in site_translations.LANGS})
        demo = (SITE / "demo" / "demo.js").read_text("utf-8")
        self.assertIn('const folderOf = code => code === "en" ? "" : `${code.toLowerCase()}/`;', demo)

    def test_links_stay_in_the_language(self):
        """A link leads to the page in Portuguese where there is one (a docs heading by its own anchor there), and the rest
        (styles, scripts, What's new) to the English site's."""
        to = lambda target: site_translations.in_language(target, LANG)   # noqa: E731
        self.assertEqual(to("trust.html"), "pt-br/trust.html")
        self.assertEqual(to("./#download"), "pt-br/#download")
        self.assertEqual(to("demo/downloads#store=Local"), "demo/pt-br/downloads#store=Local")
        self.assertEqual(to("docs/Stores.html#jinxxy"), "docs/pt-br/Stores.html#jinxxy")
        self.assertEqual(to("docs/Installing-Hoard.html#moving-to-the-new-hoard"),
                         "docs/pt-br/Installing-Hoard.html#como-passar-para-o-novo-hoard")
        self.assertEqual(to("changelog.html"), "changelog.html" if "changelog.html" not in site_translations.pages() else "pt-br/changelog.html")
        self.assertEqual(to("docs/Development.html"), "docs/Development.html", "only in English")
        with self.assertRaises(ValueError):
            to("docs/Stores.html#no-such-heading")
        page = translated("index.html")
        self.assertIn('href="../styles.css"', page)
        self.assertNotRegex(page, r'<a [^>]*href="(?:\.\./)*docs/(?!pt-br/|ja/|ko/|Development|Releasing)', "every docs link is to the Portuguese docs")

    def test_its_pictures_are_in_the_language(self):
        """The screenshots of Hoard are of it in Portuguese, at every size the page asks for, and so is the card a link to
        the page shows; a picture there's no Portuguese one of is the English site's."""
        page = translated("index.html")
        shown = set(re.findall(r'(?:src=|srcset=|, )"?(\.\./img/[\w./-]+?)-(?:dark|light)(?:-\d+)?\.webp', page))
        self.assertTrue(shown)
        for shot in shown - {"../img/blender"}:
            self.assertTrue(shot.startswith("../img/pt-br/"), shot)
        for file in set(re.findall(r"\.\./(img/[\w./-]+)", page)):
            self.assertTrue((SITE / file).is_file(), file)
        for name in sorted(site_translations.pages()):
            card = re.search(r'<meta property="og:image" content="https://hoard\.furryup\.link/([^"]+)">', translated(name))
            if card:
                self.assertRegex(card.group(1), r"^img/pt-br/social", name)
                self.assertTrue((SITE / card.group(1)).is_file(), name)
        self.assertEqual(site_translations.picture("img/mark.svg", LANG), "img/mark.svg")

    def test_a_sentence_keeps_what_is_in_it(self):
        """A paragraph is translated whole, its links and code put where the translation has them; a name (translate="no"), code
        to copy and words in a language of their own stay, and a translation that loses one stops the build."""
        page = ('<html lang="en"><body><p>Open <a href="x.html">the <b>list</b></a>, or run <code>hoard</code>.<br> Then wait.</p>'
                '<p lang="ja">日本語</p><button title="Close it">Close</button><pre>sudo rm</pre></body></html>')
        english = "Open <0>the <1>list</1></0>, or run <2>hoard</2>.<3/> Then wait."
        self.assertEqual(site_translations.keys(page), ["Close it", english, "Close"])

        def said(words: str) -> str:
            """The page, with that translation of its paragraph."""
            root = site_translations.Reader(page).root
            site_translations._translate(root, site_translations.Words(
                {english: words, "Close": "Fechar", "Close it": "Fechar \"isto\" & pronto"}), "x")
            return root.write()
        out = said("Rode <2>hoard</2> ou abra <0>a <1>lista</1></0>.<3/> Depois espere.")
        self.assertIn('<p>Rode <code>hoard</code> ou abra <a href="x.html">a <b>lista</b></a>.<br> Depois espere.</p>', out)
        self.assertIn('<button title="Fechar &quot;isto&quot; &amp; pronto">Fechar</button><pre>sudo rm</pre>', out)
        self.assertIn('<p lang="ja">日本語</p>', out)
        for wrong in ("Sem nada", "Rode <2>hoard</2> <0>a <1>lista</0></1>.<3/>", "<0>a <1>b</1></0><2>c</2><3/><4/>"):
            with self.assertRaises(ValueError, msg=wrong):
                said(wrong)

    def test_the_translator_is_the_apps(self):
        """words.js is the app's own translator, and one every browser reads: older Safari reads no lookbehind."""
        made = site_translations.translator()
        self.assertIn("window.HOARD_TR = I18N.t;", made)
        self.assertNotRegex(made, r"\(\?<[=!]")
        for script in SITE.glob("*.js"):
            self.assertNotRegex(script.read_text("utf-8"), r"\(\?<[=!]", script.name)
        for words in (translated("set.html"), translated("index.html")):
            self.assertLess(words.index('id="i18n"'), words.index('src="../words.js"'))
            self.assertLess(words.index('src="../words.js"'), re.search(r'src="\.\./(site|set)\.js"', words).start(),
                            "the words come before what draws them")


def _browser() -> bool:
    """Whether Playwright has a browser here."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:
        return False


class Quiet(http.server.SimpleHTTPRequestHandler):
    """The website's files, served without a line for each."""

    def log_message(self, *args):
        pass


# What's the same in every language: the names of files, addresses, sizes, stores and products (and a name's first letters,
# in place of its picture)
NAMES = re.compile(r"[\w.-]+\.(?:json|png|txt|unitypackage|zip|hoardtheme)|https?://\S+|(?:Booth|Gumroad): \S+|[\d.,]+ [KMG]B|[a-z-]+\.[a-z-]+|[A-Z]{2}|Novabeast Rexouium|Poiyomi Toon Shader")

# A stats server's answer (made up), for the page that shows it
STATS = {"schema": 1, "updated": "2026-12-30T12:00:00Z",
         "days": [{"day": f"2026-{m:02d}-{d:02d}", "hoards": 90 + m + d, "assets": 9000 + d, "verified": {"hoards": 80 + d, "assets": 8000}}
                  for m in (11, 12) for d in range(1, 31)],
         "latest": {"day": "2026-12-30", "hoards": 132, "assets": 9030, "versions": [["5.3.5", 70], ["Other", 4]],
                    "since": [["2026-11", 60], ["2026-12", 44]], "sizes": [["0-49", 80], ["2500+", 10]],
                    "verified": {"hoards": 110, "assets": 8000, "versions": [["5.3.5", 70]], "since": [["2026-12", 90]], "sizes": [["0-49", 80]]}},
         "downloads": {"total": 12345, "releases": [{"version": "5.3.5", "downloads": 900}]}}


@unittest.skipUnless(_browser(), "needs Playwright's Chromium (python -m playwright install chromium)")
class InABrowser(IsolatedTestCase):
    """The Portuguese pages, opened: nothing their scripts draw is in English."""

    @classmethod
    def setUpClass(cls):
        """The site with its Portuguese pages, served."""
        from playwright.sync_api import sync_playwright
        cls.root = Path(tempfile.mkdtemp(prefix="hoard-site-pt-"))
        shutil.copytree(SITE, cls.root / "site", ignore=shutil.ignore_patterns("docs", "credits"))
        site_translations.build(cls.root / "site")
        (cls.root / "site" / "latest.json").write_text('{"tag_name": "v5.3.5", "assets": []}')
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(cls.root / "site")))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}/"
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()
        # (a sentence whole, and each of its pieces: a headline's, between its boxes)
        cls.page_words = {_flat(piece) for v in json.loads((SITE / "i18n" / f"{LANG}.json").read_text("utf-8")).values()
                          for piece in (v, *re.split(r"</?\d+/?>", v))}

    @classmethod
    def tearDownClass(cls):
        """Close the browser and the server, and take the site away."""
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        shutil.rmtree(cls.root, ignore_errors=True)

    def setUp(self):
        """A page as someone in Brazil opens it, with nothing asked for outside the site but the made-up stats."""
        self.errors: list[str] = []
        self.context = self.browser.new_context(viewport={"width": 1280, "height": 900}, locale="pt-BR", reduced_motion="reduce")
        self.addCleanup(self.context.close)
        self.context.route(re.compile("^https://"), lambda route: route.abort())
        self.context.route("https://hoard-stats.furryup.link/**", lambda route: route.fulfill(
            body=json.dumps(STATS), headers={"access-control-allow-origin": "*", "content-type": "application/json"}))
        self.page = self.context.new_page()
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def open(self, address: str, wait: str) -> None:
        """Open a page, once its script has drawn it."""
        self.page.goto("about:blank")
        self.page.goto(self.base + FOLDER + address)
        self.page.locator(wait).first.wait_for(timeout=10000)

    def check(self, where: str) -> None:
        """No error so far, and nothing the scripts drew that has no translation."""
        self.page.wait_for_timeout(60)
        left = [t for t in self.page.evaluate("() => HOARD_I18N.untranslated()") if _flat(t) not in self.page_words and not NAMES.fullmatch(t)]
        self.assertEqual((left, self.errors), ([], []), where)

    def test_the_front_page(self):
        self.open("", "html.js")
        self.assertEqual(self.page.get_attribute("html", "lang"), LANG)
        self.page.locator("button[data-copies]").first.click()
        self.page.locator(".gallery figure img").first.click()
        self.page.locator("dialog[open]").wait_for()
        self.check("a picture opened big")
        self.page.keyboard.press("Escape")
        self.assertFalse(self.page.evaluate("document.documentElement.scrollWidth > innerWidth"))
        self.page.set_viewport_size({"width": 390, "height": 800})
        self.assertFalse(self.page.evaluate("document.documentElement.scrollWidth > innerWidth"), "nor on a phone")
        with self.page.expect_navigation():
            self.page.locator(".foot .lang-link").click()
        self.assertEqual((self.page.url, self.page.get_attribute("html", "lang")), (self.base, "en"))

    def test_the_list_of_languages(self):
        """The bar's button opens the list of them, each by its own name, and the page opens in another at the same place. It
        closes when you go elsewhere, or with Escape."""
        self.page.goto(self.base + "trust.html#source")
        button, listed = self.page.locator(".langs summary"), self.page.locator(".langs-list")
        self.assertEqual(button.get_attribute("aria-label"), "Language")
        self.assertFalse(listed.is_visible())
        button.click()
        self.assertEqual(listed.locator("> *").all_text_contents(), ["English", "Português (Brasil)"])
        self.assertEqual(listed.locator("[aria-current]").text_content(), "English")
        self.page.keyboard.press("Escape")
        self.assertFalse(listed.is_visible())
        self.assertTrue(button.evaluate("e => e === document.activeElement"))
        button.click()
        self.page.mouse.click(20, 700)
        self.assertFalse(listed.is_visible())
        button.click()
        listed.locator("a").click()
        self.page.wait_for_url(f"**/{FOLDER}trust.html#source")
        self.assertEqual(self.page.locator(".langs summary").get_attribute("aria-label"), "Idioma")
        self.page.locator(".langs summary").click()
        self.page.locator(".langs-list a").click()
        self.page.wait_for_url(re.compile(r":\d+/trust\.html#source$"))
        self.assertEqual(self.errors, [])

    def test_the_bar_on_a_phone(self):
        """The logo and the buttons share a row, in both languages, and the list of languages is whole."""
        for width, folder in ((390, ""), (390, FOLDER), (360, ""), (360, FOLDER)):
            with self.subTest(f"{width} {folder}"):
                self.page.set_viewport_size({"width": width, "height": 800})
                self.page.goto(self.base + folder + "trust.html")
                tops = self.page.evaluate("[...document.querySelectorAll('.brand, .bar-tools > *')].map(e => { const r = e.getBoundingClientRect(); return Math.round((r.top + r.bottom) / 2); })")
                self.assertLessEqual(max(tops) - min(tops), 2, tops)
                self.page.locator(".langs summary").click()
                box = self.page.locator(".langs-list").bounding_box()
                self.assertTrue(box["x"] >= 0 and box["x"] + box["width"] <= width, box)

    def test_someone_reading_portuguese_is_offered_it(self):
        """The English page offers the Portuguese one to a browser in Portuguese, with what's after the # (a set's link), until
        it's closed; a browser in another language isn't offered it, and nobody is taken there on their own."""
        self.page.goto(self.base + "set.html#new")
        offer = self.page.locator(".lang-offer")
        offer.wait_for()
        self.assertEqual(offer.locator("a").get_attribute("href"), f"/{FOLDER}set.html#new")
        offer.locator("button").click()
        self.page.goto(self.base)
        self.page.wait_for_function("document.documentElement.classList.contains('js')")
        self.assertEqual((offer.count(), self.page.url), (0, self.base), "closed on every page")
        other = self.browser.new_context(locale="en-US")
        self.addCleanup(other.close)
        other.route(re.compile("^https://"), lambda route: route.abort())
        page = other.new_page()
        page.goto(self.base)
        page.wait_for_function("document.documentElement.classList.contains('js')")
        self.assertEqual(page.locator(".lang-offer").count(), 0)

    def test_the_stats(self):
        self.open("stats.html", "#trendChart svg")
        for at in ("#trendChart .hit", "#versionsChart .row", "#releasesChart .row", "#sizesChart .row"):
            self.page.locator(at).first.hover()
            self.check(at)
        self.page.locator("#verifiedOnly").check()
        self.check("only the verified")

    def test_a_shared_set(self):
        self.open("set.html", "main h1")
        self.check("a link with no set in it")
        self.open("set.html#new", "#makeName")
        self.page.fill("#makeName", "Roupa de inverno")
        self.page.fill("#makeLinks", "https://booth.pm/en/items/1234567\nhttps://nope.example/x")
        self.page.click("#makeAdd")
        self.check("links added")
        self.page.locator(".sv-check input").first.check()
        self.page.click("#makeShare")
        link = self.page.locator("#makeLink")
        link.wait_for()
        self.check("its link")
        code = link.input_value().split("#", 1)[1]
        self.assertTrue(link.input_value().startswith(self.base + "set.html#"), "the page that offers whoever opens it their own language")
        self.open("set.html#" + code, "#ageYes")
        self.check("the question for a set with adult products")
        self.page.click("#ageYes")
        self.page.locator("#setSummary").wait_for()
        self.check("the set")
        self.assertIn("Roupa de inverno", self.page.title())

    def test_the_manifest_maker(self):
        self.open("manifest.html", "#mfName")
        self.page.fill("#mfName", "x" * 301)
        self.page.fill("#mfId", "BAD id")
        self.page.fill("#mfFiles", "../a\n../a\nasset-manifest.json")
        self.page.fill("#mfLinks", "https://example.com/x\nhello\nhttp://booth.pm/items/3")
        self.check("what's wrong with it")
        zipped = io.BytesIO()
        with zipfile.ZipFile(zipped, "w") as z:
            z.writestr("Jaqueta/Jacket_v2.4.unitypackage", "x")
            z.writestr("Jaqueta/preview.png", "x")
        self.page.set_input_files("#mfZipIn", {"name": "Jaqueta.zip", "mimeType": "application/zip", "buffer": zipped.getvalue()})
        self.check("a zip")
        self.page.set_input_files("#mfZipIn", {"name": "x.zip", "mimeType": "application/zip", "buffer": b"nope"})
        self.check("one that isn't a zip")
        self.page.set_input_files("#mfJsonIn", {"name": "x.json", "mimeType": "application/json",
                                                "buffer": b'{"a":1,"store_links":{"x":1,"booth":"y"},"tags":3,"schema_version":2}'})
        self.check("a manifest with everything wrong")
        self.page.click("#mfExample")
        self.check("the example")

    def test_the_theme_builder(self):
        self.open("theme-builder.html", "#tbName")
        for screen in ("details", "downloads", "settings"):
            self.page.locator(f'[data-screen="{screen}"]').first.click()
            self.check(screen)
        self.page.check("#tbBoth")
        self.page.locator(".tb-code").nth(0).fill("#808080")
        self.page.keyboard.press("Tab")
        self.page.locator(".tb-code").nth(4).fill("#808080")
        self.page.keyboard.press("Tab")
        self.check("colours too alike")
        self.page.fill("#tbName", "")
        self.page.click("#tbSave")
        self.check("a theme with no name")


def _flat(text: str) -> str:
    """Words without the places of the elements in them, as they're read."""
    return re.sub(r"\s+", " ", re.sub(r"</?\d+/?>", " ", html.unescape(text))).strip()


if __name__ == "__main__":
    unittest.main()
