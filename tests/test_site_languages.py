"""The website in Japanese, Korean and Brazilian Portuguese (scripts/site_translations.py): every page's words have a
translation and none is left over, each page's links lead to the pages in its language, what the pages' scripts draw is in
it too, and the page in every other language is a click away from the same place. The docs in them are in test_site.py, and
Try Hoard in test_site_demo.py."""
from __future__ import annotations

import html
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from tests.isolation import IsolatedTestCase
from tests.serving import not_come, serve

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site"
sys.path.insert(0, str(REPO / "scripts"))
import site_translations  # noqa: E402
from hoard import i18n  # noqa: E402

LANGS = {code: lang["folder"] for code, lang in site_translations.LANGS.items()}   # each language's folder: {"ja": "ja/", ...}
# the site's scripts a page loads that aren't built from site-ui/
WRITTEN = ("site-theme.js", "manifest-rules.js", "manifest-zip.js", "theme-core.js", "theme-link.js", "theme-presets.js", "demo/demo.js")


def translated(page: str, lang: str = "pt-BR") -> str:
    """One of the site's pages, in another language."""
    return site_translations.translated(page, lang, site_translations.words(lang), site_translations.scripts_words(lang))


class ThePages(IsolatedTestCase):
    """The pages as they're made, read without a browser."""

    def test_it_is_in_the_apps_languages(self):
        """The website, its docs and Try Hoard come in each language Hoard itself does."""
        self.assertEqual(set(LANGS) | {"en"}, set(i18n.LANGUAGES) - {"auto"})
        self.assertEqual(set(LANGS), {p.name.removesuffix(".json") for p in (SITE / "i18n").glob("*.json") if not p.name.endswith(".scripts.json")})

    def test_every_page_is_whole_in_each(self):
        """Each piece of a page's words has a translation, and no translation is of words that are gone."""
        for lang in LANGS:
            with self.subTest(lang):
                none, over = site_translations.missing(lang)
                self.assertEqual(none, {}, f"words with no translation in site/i18n/{lang}.json: python3 scripts/site_translations.py --list")
                self.assertEqual(over, [], "translations of words no page has")

    def test_what_the_scripts_say_is_in_each(self):
        """What the scripts say is translated in every language, or in none, with the same places ({0}, <0>) in it."""
        first, *others = (site_translations.scripts_words(lang) for lang in LANGS)
        for lang, words in zip(list(LANGS)[1:], others):
            self.assertEqual({s: set(c) for s, c in words.items()}, {s: set(c) for s, c in first.items()}, lang)
        places = lambda text: sorted(re.findall(r"</?\d+/?>|\{\d+\}", text))   # noqa: E731
        for lang in LANGS:
            self.assertEqual([(lang, english) for c in site_translations.scripts_words(lang).values() for english, to in c.items()
                              if places(english) != places(to)], [])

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
        for script, catalog in site_translations.scripts_words("pt-BR").items():   # (the others have the same: above)
            for english in catalog:
                one = plain(re.sub(r"</?\d+/?>|\{\d+\}", " ", english))
                two = list(zip(one, one[1:]))
                if not set(one) <= words or len(two) > 2 and sum(pair in pairs for pair in two) < len(two) / 2:
                    gone.append((script, english))
        self.assertEqual(gone, [])

    def test_each_page_links_it_in_every_other_language(self):
        """The list in the bar and the links at the foot lead to the same page in each language there is, and search engines
        are told of them all."""
        for name in sorted(site_translations.pages()):
            here = "" if name == "index.html" else name
            for lang, folder in {"en": "", **LANGS}.items():
                with self.subTest(f"{folder}{name}"):
                    page = translated(name, lang) if folder else (SITE / name).read_text("utf-8")
                    self.assertIn(f'<html lang="{lang}"' + (f' data-folder="{folder}"' if folder else ""), page)
                    others = {code: ("../" if folder else "") + there + here or "./" for code, there in {"en": "", **LANGS}.items() if code != lang}
                    links = [(code, to) for to, code in re.findall(r'<a class="lang-link" href="([^"]*)" lang="([^"]*)"', page)]
                    self.assertEqual(links, [*others.items()] * 2, "the bar's, and the footer's")
                    self.assertIn(f'<b lang="{lang}" translate="no" aria-current="true">', page)
                    for code, there in {"en": "", "x-default": "", **LANGS}.items():
                        self.assertIn(f'<link rel="alternate" hreflang="{code}" href="{site_translations.ADDRESS}{there}{here}">', page)
                    if folder:
                        self.assertIn(f'<meta property="og:url" content="{site_translations.ADDRESS}{folder}{here}">', page)

    def test_a_languages_folder_is_its_code(self):
        """Try Hoard works a language's folder out from its code (demo.js's folderOf), so that's what each folder is."""
        self.assertEqual({code: lang["folder"] for code, lang in site_translations.LANGS.items()},
                         {code: f"{code.lower()}/" for code in site_translations.LANGS})
        demo = (SITE / "demo" / "demo.js").read_text("utf-8")
        self.assertIn('const folderOf = code => code === "en" ? "" : `${code.toLowerCase()}/`;', demo)

    def test_links_stay_in_the_language(self):
        """A link leads to the page in the language where there is one (a docs heading by its own anchor there), and the rest
        (styles, scripts, What's new) to the English site's."""
        to = lambda target: site_translations.in_language(target, "pt-BR")   # noqa: E731
        self.assertEqual(to("trust.html"), "pt-br/trust.html")
        self.assertEqual(to("./#download"), "pt-br/#download")
        self.assertEqual(to("demo/downloads#store=Local"), "demo/pt-br/downloads#store=Local")
        self.assertEqual(to("docs/store-jinxxy.html"), "docs/pt-br/store-jinxxy.html")
        self.assertEqual(to("docs/moving-to-the-new-hoard.html#coming-from-hoard-1x"),
                         "docs/pt-br/moving-to-the-new-hoard.html#quem-vem-do-hoard-1x")
        self.assertEqual(to("changelog.html"), "changelog.html" if "changelog.html" not in site_translations.pages() else "pt-br/changelog.html")
        self.assertEqual(to("docs/Development.html"), "docs/Development.html", "only in English")
        with self.assertRaises(ValueError):
            to("docs/store-jinxxy.html#no-such-heading")
        for lang, folder in LANGS.items():
            page = translated("index.html", lang)
            self.assertIn('href="../styles.css"', page)
            self.assertNotRegex(page, rf'<a [^>]*href="(?:\.\./)*docs/(?!{folder}|Development|Releasing)', f"{lang}: every docs link is to the docs in it")
            self.assertEqual(site_translations.in_language("trust.html", lang), f"{folder}trust.html")

    def test_hoards_own_links_to_the_website_are_in_its_language(self):
        """Help, the theme builder and the rest open on the website in the language Hoard is in, and each of those pages is
        there in every language."""
        node = shutil.which("node")
        if not node:
            self.skipTest("needs Node.js")
        web = REPO / "hoard" / "web"
        links = re.findall(r'href="https://hoard\.furryup\.link/([^"#]*)', (web / "library.html").read_text("utf-8"))
        self.assertIn("docs/", links)
        self.assertIn("theme-builder.html", links)
        code = re.search(r"^const SITE = .*?^}$", (web / "shared.js").read_text("utf-8"), re.S | re.M).group(0)
        script = ('const document = { documentElement: { lang: "en" } };\n' + code +
                  f"\nconst out = {{}};\nfor (const l of {json.dumps(['en', *LANGS])}) out[l] = {json.dumps(links)}.map(p => sitePage(SITE + p, l));\n"
                  'console.log(JSON.stringify([out, sitePage("https://example.com/docs/", "ja")]));')
        out, other = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(other, "https://example.com/docs/", "another site's address stays")
        self.assertEqual(out["en"], [f"https://hoard.furryup.link/{link}" for link in links])
        for lang, folder in LANGS.items():
            for link, to in zip(links, out[lang]):
                self.assertEqual(to, "https://hoard.furryup.link/" + site_translations.in_language(link, lang))

    def test_its_pictures_are_in_the_language(self):
        """The screenshots of Hoard are of it in the page's language, at every size the page asks for, and so is the card a
        link to the page shows; a picture there's none of in the language is the English site's."""
        for lang, folder in LANGS.items():
            with self.subTest(lang):
                page = translated("index.html", lang)
                shown = set(re.findall(r'(?:src=|srcset=|, )"?(\.\./img/[\w./-]+?)-(?:dark|light)(?:-\d+)?\.webp', page))
                self.assertTrue(shown)
                for shot in shown - {"../img/blender"}:
                    self.assertTrue(shot.startswith(f"../img/{folder}"), shot)
                for file in set(re.findall(r"\.\./(img/[\w./-]+)", page)):
                    self.assertTrue((SITE / file).is_file(), file)
                for name in sorted(site_translations.pages()):
                    card = re.search(r'<meta property="og:image" content="https://hoard\.furryup\.link/([^"]+)">', translated(name, lang))
                    if card:
                        self.assertRegex(card.group(1), rf"^img/{folder}social", name)
                        self.assertTrue((SITE / card.group(1)).is_file(), name)
                self.assertEqual(site_translations.picture("img/mark.svg", lang), "img/mark.svg")

    def test_a_sentence_keeps_what_is_in_it(self):
        """A paragraph is translated whole, its links and code put where the translation has them; a name (translate="no"), code
        to copy and words in a language of their own stay, and a translation that loses one stops the build."""
        page = ('<html lang="en"><body><p>Open <a href="x.html">the <b>list</b></a>, or run <code>hoard</code>.<br> Then wait.</p>'
                '<p lang="ja">日本語</p><button title="Close it">Close</button><pre>sudo rm</pre></body></html>')
        english = "Open <0>the <1>list</1></0>, or run <2>hoard</2>.<3/> Then wait."
        # (a link's own label, in a sentence that's translated: it's the translation's too)
        linked = site_translations.Reader('<p>Read <a href="x.html" title="The code">it</a> all.</p>').root
        site_translations._translate(linked, site_translations.Words({"Read <0>it</0> all.": "Leia <0>tudo</0>.", "The code": "O código"}), "x")
        self.assertEqual(linked.write(), '<p>Leia <a href="x.html" title="O código">tudo</a>.</p>')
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
        for words in (translated(name, lang) for name in ("set.html", "index.html") for lang in LANGS):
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


# What's the same in every language: the names of files, addresses, sizes, stores and products (and a name's first letters,
# in place of its picture)
NAMES = re.compile(r"[\w.-]+\.(?:json|png|txt|unitypackage|zip|hoardtheme)|https?://\S+|(?:Booth|Gumroad): \S+|[\d.,]+ [KMG]B|[a-z-]+\.[a-z-]+|[A-Z]{2}|Novabeast Rexouium|Poiyomi Toon Shader|Tail Physics")

# A stats server's answer (made up), for the page that shows it
STATS = {"schema": 1, "updated": "2026-12-30T12:00:00Z",
         "days": [{"day": f"2026-{m:02d}-{d:02d}", "hoards": 90 + m + d, "assets": 9000 + d, "verified": {"hoards": 80 + d, "assets": 8000}}
                  for m in (11, 12) for d in range(1, 31)],
         "latest": {"day": "2026-12-30", "hoards": 132, "assets": 9030, "versions": [["5.3.5", 70], ["Other", 4]],
                    "since": [["2026-11", 60], ["2026-12", 44]], "sizes": [["0-49", 80], ["2500+", 10]],
                    "verified": {"hoards": 110, "assets": 8000, "versions": [["5.3.5", 70]], "since": [["2026-12", 90]], "sizes": [["0-49", 80]]}},
         "downloads": {"total": 12345, "releases": [{"version": "5.3.5", "downloads": 900}]}}


class Opened:
    """The website with its pages in every language, served and opened in a browser."""

    LANG = "en"

    @classmethod
    def setUpClass(cls):
        """The site, as it's built on deploy (but for the docs and Try Hoard), served."""
        from playwright.sync_api import sync_playwright
        super().setUpClass()
        cls.root = Path(tempfile.mkdtemp(prefix="hoard-site-langs-"))
        shutil.copytree(SITE, cls.root / "site", ignore=shutil.ignore_patterns("docs", "credits"))
        site_translations.build(cls.root / "site")
        (cls.root / "site" / "latest.json").write_text('{"tag_name": "v5.3.5", "assets": []}')
        cls.srv = serve(cls.root / "site")
        cls.base = f"http://127.0.0.1:{cls.srv.server_port}/"
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()
        cls.folder = LANGS.get(cls.LANG, "")
        # (a sentence whole, and each of its pieces: a headline's, between its boxes)
        words = json.loads((SITE / "i18n" / f"{cls.LANG}.json").read_text("utf-8")) if cls.folder else {}
        cls.page_words = {_flat(piece) for v in words.values() for piece in (v, *re.split(r"</?\d+/?>", v))}

    @classmethod
    def tearDownClass(cls):
        """Close the browser and the server, and take the site away."""
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        shutil.rmtree(cls.root, ignore_errors=True)
        super().tearDownClass()

    def setUp(self):
        """A page as someone who reads the language opens it, with nothing asked for outside the site but the made-up stats."""
        super().setUp()
        self.errors: list[str] = []
        self.page = self.reader(self.LANG)
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.missing = not_come(self.page)

    def reader(self, locale: str):
        """A new page, in a browser in that language."""
        context = self.browser.new_context(viewport={"width": 1280, "height": 900}, locale=locale, reduced_motion="reduce")
        self.addCleanup(context.close)
        context.route(re.compile("^https://"), lambda route: route.abort())
        context.route("https://hoard-stats.furryup.link/**", lambda route: route.fulfill(
            body=json.dumps(STATS), headers={"access-control-allow-origin": "*", "content-type": "application/json"}))
        return context.new_page()

    def open(self, address: str, wait: str) -> None:
        """Open a page, once its script has drawn it."""
        self.page.goto("about:blank")
        self.page.goto(self.base + self.folder + address)
        self.page.locator(wait).first.wait_for(timeout=10000)

    def check(self, where: str) -> None:
        """No error so far, and nothing the scripts drew that has no translation."""
        self.page.wait_for_timeout(60)
        left = [t for t in self.page.evaluate("() => HOARD_I18N.untranslated()") if _flat(t) not in self.page_words and not NAMES.fullmatch(t)]
        self.assertEqual((left, self.errors, self.missing), ([], [], []), where)


@unittest.skipUnless(_browser(), "needs Playwright's Chromium (python -m playwright install chromium)")
class TheLanguages(Opened, IsolatedTestCase):
    """Going from one language to another."""

    def test_the_list_of_languages(self):
        """The bar's button opens the list of them, each by its own name, and the page opens in another at the same place. It
        closes when you go elsewhere, or with Escape."""
        self.page.goto(self.base + "trust.html#source")
        button, listed = self.page.locator(".langs summary"), self.page.locator(".langs-list")
        self.assertEqual(button.get_attribute("aria-label"), "Language")
        self.assertFalse(listed.is_visible())
        button.click()
        self.assertEqual(listed.locator("> *").all_text_contents(), ["English", "日本語", "한국어", "Português (Brasil)"])
        self.assertEqual(listed.locator("[aria-current]").text_content(), "English")
        self.page.keyboard.press("Escape")
        self.assertFalse(listed.is_visible())
        self.assertTrue(button.evaluate("e => e === document.activeElement"))
        button.click()
        self.page.mouse.click(20, 700)
        self.assertFalse(listed.is_visible())
        # (from each to the next, and back to English)
        for lang, label in (("ja", "言語"), ("ko", "언어"), ("pt-BR", "Idioma"), ("en", "Language")):
            button.click()
            listed.locator(f'a[lang="{lang}"]').click()
            self.page.wait_for_url(self.base + LANGS.get(lang, "") + "trust.html#source")
            self.assertEqual(self.page.get_attribute("html", "lang"), lang)
            self.assertEqual(button.get_attribute("aria-label"), label)
            button.click()
            self.assertEqual(listed.locator("> *").all_text_contents(), ["English", "日本語", "한국어", "Português (Brasil)"])
            button.click()
        self.assertEqual(self.errors, [])

    def test_it_fits_the_window(self):
        """Every page is as wide as the window in each language, and on a phone the logo and the buttons share a row and the
        list of languages is whole. On a wide window, the whole bar is one row."""
        for folder in ("", *LANGS.values()):
            for width in (360, 390, 1280):
                with self.subTest(f"{folder} {width}"):
                    self.page.set_viewport_size({"width": width, "height": 800})
                    self.missing.clear()
                    self.page.goto(self.base + folder)
                    self.assertEqual(self.missing, [], "the page isn't whole, so its width says nothing")
                    wide = self.page.evaluate("document.documentElement.scrollWidth")
                    self.assertLessEqual(wide, width, "how wide the page is")
                    row = ".brand, .bar-tools > *" + (", .apptabs > *" if width > 1000 else "")
                    tops = self.page.evaluate("at => [...document.querySelectorAll(at)].map(e => { const r = e.getBoundingClientRect(); return Math.round((r.top + r.bottom) / 2); })", row)
                    self.assertLessEqual(max(tops) - min(tops), 2, tops)
                    self.page.locator(".langs summary").click()
                    box = self.page.locator(".langs-list").bounding_box()
                    self.assertTrue(box["x"] >= 0 and box["x"] + box["width"] <= width, box)

    def test_someone_who_reads_another_is_offered_it(self):
        """The English page offers the one in the browser's language, with what's after the # (a set's link), until it's closed;
        a browser in a language there's none in isn't offered any, and nobody is taken there on their own."""
        for locale, lang in (("ja-JP", "ja"), ("ko", "ko"), ("pt-BR", "pt-BR"), ("pt-PT", "pt-BR")):
            with self.subTest(locale):
                page = self.reader(locale)
                page.goto(self.base + "set.html#new")
                offer = page.locator(".lang-offer")
                offer.wait_for()
                self.assertEqual(offer.get_attribute("lang"), lang)
                self.assertEqual(offer.locator("a").get_attribute("href"), f"/{LANGS[lang]}set.html#new")
                offer.locator("button").click()
                page.goto(self.base)
                page.wait_for_function("document.documentElement.classList.contains('js')")
                self.assertEqual((offer.count(), page.url), (0, self.base), "closed on every page")
        for locale in ("en-US", "fr"):
            page = self.reader(locale)
            page.goto(self.base)
            page.wait_for_function("document.documentElement.classList.contains('js')")
            self.assertEqual(page.locator(".lang-offer").count(), 0, locale)



class ItsPages(Opened):
    """The pages in one language, opened: nothing their scripts draw is in English."""

    SET = ""   # (a set's name, as someone who reads the language gives one)

    def test_the_front_page(self):
        self.open("", "html.js")
        self.assertEqual(self.page.get_attribute("html", "lang"), self.LANG)
        self.page.locator("button[data-copies]").first.click()
        self.page.locator(".gallery figure img").first.click()
        self.page.locator("dialog[open]").wait_for()
        self.check("a picture opened big")
        self.page.keyboard.press("Escape")
        with self.page.expect_navigation():
            self.page.locator('.foot .lang-link[lang="en"]').click()
        self.assertEqual((self.page.url, self.page.get_attribute("html", "lang")), (self.base, "en"))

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
        self.page.fill("#makeName", self.SET)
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
        self.assertIn(self.SET, self.page.title())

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


@unittest.skipUnless(_browser(), "needs Playwright's Chromium (python -m playwright install chromium)")
class InJapanese(ItsPages, IsolatedTestCase):
    """The pages in Japanese."""

    LANG, SET = "ja", "冬の服"


@unittest.skipUnless(_browser(), "needs Playwright's Chromium (python -m playwright install chromium)")
class InKorean(ItsPages, IsolatedTestCase):
    """The pages in Korean."""

    LANG, SET = "ko", "겨울 옷"


@unittest.skipUnless(_browser(), "needs Playwright's Chromium (python -m playwright install chromium)")
class InPortuguese(ItsPages, IsolatedTestCase):
    """The pages in Brazilian Portuguese."""

    LANG, SET = "pt-BR", "Roupa de inverno"


def _flat(text: str) -> str:
    """Words without the places of the elements in them, as they're read."""
    return re.sub(r"\s+", " ", re.sub(r"</?\d+/?>", " ", html.unescape(text))).strip()


if __name__ == "__main__":
    unittest.main()
