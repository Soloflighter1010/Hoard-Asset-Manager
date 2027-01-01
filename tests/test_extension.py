"""The browser extension (extension/, scripts/build_extension.py): an asset-manifest.json made from a product's store
page, step by step, in your own browser. What it may do (only the tab you click on), its words in four languages,
what it reads from each store's page, and its guide, from the page to a manifest Hoard reads."""
from __future__ import annotations

import io
import json
import os
import re
import struct
import tempfile
import zipfile
from pathlib import Path

from tests.isolation import IsolatedTestCase
from hoard import asset_manifest as am

REPO = Path(__file__).resolve().parent.parent
SOURCE = REPO / "extension"
LANGS = ("en", "ja", "ko", "pt_BR")   # (as a browser names its folders)


def built() -> Path:
    """Both browsers' builds, in a new folder."""
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import build_extension
    out = Path(tempfile.mkdtemp())
    build_extension.build(out)
    return out


def messages(lang: str) -> dict:
    return json.loads((SOURCE / "_locales" / lang / "messages.json").read_text("utf-8"))


def browser_or_skip(test):
    """Playwright's Chromium, or the test is skipped."""
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            pw.chromium.launch().close()
    except Exception:
        test.skipTest("no Playwright browser here")


class WhatItMayDo(IsolatedTestCase):
    def test_only_the_tab_you_click_on(self):
        out = built()
        for browser in ("chrome", "firefox"):
            with self.subTest(browser):
                m = json.loads((out / browser / "manifest.json").read_text("utf-8"))
                self.assertEqual(m["manifest_version"], 3)
                self.assertEqual(m["permissions"], ["activeTab", "scripting"], "the tab you click on, only then")
                for never in ("host_permissions", "optional_permissions", "content_scripts", "web_accessible_resources",
                              "externally_connectable", "content_security_policy"):
                    self.assertNotIn(never, m)
                self.assertEqual((out / browser / "manifest-rules.js").read_bytes(), (REPO / "site/manifest-rules.js").read_bytes(),
                                 "the website maker's rules, as they are")
                for size, rel in m["icons"].items():
                    png = (out / browser / rel).read_bytes()
                    self.assertEqual(struct.unpack(">II", png[16:24]), (int(size), int(size)))
                for js in (out / browser).glob("*.js"):
                    text = js.read_text("utf-8")
                    self.assertNotRegex(text, r"\b(fetch|XMLHttpRequest|WebSocket|sendBeacon|eval)\s*\(", f"{js.name}: nothing sent, nothing run from text")
                    self.assertNotIn("innerHTML", text, f"{js.name}: nothing read becomes markup")
                self.assertEqual(len(zipfile.ZipFile(out / f"hoard-asset-manifest-{browser}-{m['version']}.zip").namelist()),
                                 len([p for p in (out / browser).rglob("*") if p.is_file()]))
        firefox = json.loads((out / "firefox" / "manifest.json").read_text("utf-8"))
        self.assertEqual(firefox["background"], {"scripts": ["read-page.js", "background.js"]})
        self.assertEqual(firefox["browser_specific_settings"]["gecko"]["data_collection_permissions"], {"required": ["none"]})
        self.assertEqual(json.loads((out / "chrome" / "manifest.json").read_text("utf-8"))["background"], {"service_worker": "background.js"})


class GettingIt(IsolatedTestCase):
    def test_the_websites_downloads(self):
        """The website's downloads are the same files as the builds, named without a version so their link never changes,
        and the maker's page says how to add each one."""
        out = built()   # (which finds scripts/ too)
        import build_extension
        site = Path(tempfile.mkdtemp())
        self.assertEqual([p.name for p in build_extension.for_site(site)],
                         ["hoard-asset-manifest-chrome.zip", "hoard-asset-manifest-firefox.zip"])
        page = (REPO / "site" / "manifest.html").read_text("utf-8")
        for browser in ("chrome", "firefox"):
            with self.subTest(browser), zipfile.ZipFile(site / "extension" / f"hoard-asset-manifest-{browser}.zip") as z:
                self.assertEqual({n: z.read(n) for n in z.namelist()},
                                 {f.relative_to(out / browser).as_posix(): f.read_bytes()
                                  for f in (out / browser).rglob("*") if f.is_file()})
                self.assertIn(f'href="extension/hoard-asset-manifest-{browser}.zip"', page)
        for step in ("chrome://extensions", "Developer mode", "Load unpacked", "about:debugging#/runtime/this-firefox",
                     "Load Temporary Add-on"):
            self.assertIn(step, page)


class ItsWords(IsolatedTestCase):
    def test_every_word_in_three_languages(self):
        used = set()
        for f in ("guide.js", "guide.html", "background.js"):
            text = (SOURCE / f).read_text("utf-8")
            used |= set(re.findall(r'\bt\("([A-Za-z0-9_]+)"', text)) | set(re.findall(r'data-i18n="([A-Za-z0-9_]+)"', text))
            used |= set(re.findall(r'"(p[A-Z][A-Za-z]+)"', text)) | set(re.findall(r'"(zipTooBig|zipNames|notZip)"', text))
        used |= set(re.findall(r"__MSG_([A-Za-z0-9_]+)__", (SOURCE / "manifest.json").read_text("utf-8")))
        en = messages("en")
        self.assertFalse(used - set(en), "every word the guide uses")
        for lang in LANGS:
            with self.subTest(lang):
                mine = messages(lang)
                self.assertEqual(set(mine), set(en), "the same words in every language")
                for k, v in mine.items():
                    self.assertEqual(set(v.get("placeholders", {})), set(en[k].get("placeholders", {})), k)
                    for name in v.get("placeholders", {}):
                        self.assertIn(f"${name.upper()}$", v["message"], k)


class ReadingThePage(IsolatedTestCase):
    """What Hoard's button reads from each store's product page: made-up pages in the stores' shapes."""

    PAGES = {
        "https://booth.pm/ja/items/1234567": ('<title>Cyber Jacket - Kitsu Shop - BOOTH</title><meta property="og:title" content="Cyber Jacket - Kitsu Shop - BOOTH">'
                                              '<link rel="canonical" href="https://kitsu.booth.pm/items/1234567">', "Cyber Jacket Ver2.4 for Rusk",
                                              {"store": "booth", "isProduct": True, "name": "Cyber Jacket", "creator": "Kitsu Shop", "version": "2.4",
                                               "url": "https://kitsu.booth.pm/items/1234567"}),
        "https://kitsu.itch.io/fox-base": ("<title>Fox Base by Kitsu</title>", "Fox Base v1.0.3",
                                           {"store": "itch", "isProduct": True, "name": "Fox Base", "creator": "Kitsu", "version": "1.0.3"}),
        "https://kitsu.gumroad.com/l/hoodie?ref=x": ('<script type="application/ld+json">{"@type": "Product", "name": "Hoodie", "brand": {"name": "Kitsu"}}</script>', "",
                                                     {"store": "gumroad", "isProduct": True, "name": "Hoodie", "creator": "Kitsu", "url": "https://kitsu.gumroad.com/l/hoodie"}),
        # (Jinxxy's pages aren't read: background.js never runs the reader there, and it reads nothing if it is)
        "https://jinxxy.com/kitsu/cool-hat": ("<title>Cool Hat by Kitsu | Jinxxy</title>", "", {"error": "jinxxy"}),
        "https://payhip.com/b/AbC12": ('<title>Paws</title><meta property="og:site_name" content="Kitsu Shop">', "",
                                       {"store": "payhip", "isProduct": True, "name": "Paws", "creator": "Kitsu Shop"}),
        "https://booth.pm/ja/browse/3D": ("<title>BOOTH</title>", "", {"store": "booth", "isProduct": False}),
        "https://jinxxy.com/my/inventory": ("<title>Inventory</title>", "", {"error": "jinxxy"}),
        "https://example.com/item": ("<title>Something</title>", "", {"store": "", "isProduct": False}),
    }

    @staticmethod
    def serving(html: str):
        """A route handler that answers every request with this page."""
        return lambda route: route.fulfill(content_type="text/html", body=html)

    def test_each_stores_page(self):
        browser_or_skip(self)
        from playwright.sync_api import sync_playwright
        reader = (SOURCE / "read-page.js").read_text("utf-8")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            for url, (head, body, want) in self.PAGES.items():
                with self.subTest(url):
                    page.route("**/*", self.serving(f"<!doctype html><html><head>{head}</head><body><h1>x</h1><p>{body}</p></body></html>"))
                    page.goto(url)
                    page.add_script_tag(content=reader)
                    got = page.evaluate("readProductPage()")
                    self.assertEqual({k: got[k] for k in want}, want, got)
                    page.unroute("**/*")
            browser.close()


class TheButton(IsolatedTestCase):
    """background.js: Hoard's button reads the tab you click on, but never a Jinxxy one (Jinxxy won't support, allow
    or endorse Hoard): nothing runs in it, and the guide opens saying why."""

    def test_a_jinxxy_tab_is_never_read(self):
        browser_or_skip(self)
        from playwright.sync_api import sync_playwright
        stub = """window.calls = { run: [], open: [] };
          window.chrome = {
            action: { onClicked: { addListener: f => { window.clicked = f; } } },
            scripting: { executeScript: async o => { calls.run.push(o.target.tabId); return [{ result: { store: "booth" } }]; } },
            tabs: { create: async o => { calls.open.push(o.url); } },
            runtime: { getURL: p => "ext:/" + p } };"""
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.set_content("<!doctype html><title>x</title>")
            page.add_script_tag(content=stub)
            page.add_script_tag(content=(SOURCE / "read-page.js").read_text("utf-8"))
            page.add_script_tag(content=(SOURCE / "background.js").read_text("utf-8"))
            for n, url in enumerate(("https://jinxxy.com/kitsu/cool-hat", "https://shop.jinxxy.com/x", "https://booth.pm/ja/items/1"), 1):
                page.evaluate("t => window.clicked(t)", {"id": n, "index": 0, "url": url})
            calls = page.evaluate("window.calls")
            browser.close()
        self.assertEqual(calls["run"], [3], "only the Booth tab is read")
        said = [json.loads(__import__("urllib.parse").parse.unquote(u.split("#", 1)[1])) for u in calls["open"]]
        self.assertEqual(said, [{"error": "jinxxy"}, {"error": "jinxxy"}, {"store": "booth"}])


class TheGuide(IsolatedTestCase):
    """The guide, from what the page said to a manifest Hoard reads: the built extension's own page, with the
    browser's words (chrome.i18n) as the extension has them."""

    def stub(self) -> str:
        """chrome.i18n, as the browser gives it to the extension's pages, in English."""
        return ("window.chrome = { i18n: { getUILanguage: () => 'en', getMessage: (k, subs) => { const m = (%s)[k]; if (!m) return '';"
                " let s = m.message; for (const [n, p] of Object.entries(m.placeholders || {})) s = s.split('$' + n.toUpperCase() + '$').join((subs || [])[+p.content.slice(1) - 1] ?? '');"
                " return s; } } };") % json.dumps(messages("en"))

    def test_from_the_page_to_a_manifest(self):
        browser_or_skip(self)
        from playwright.sync_api import sync_playwright
        out = built() / "chrome"
        sold = io.BytesIO()
        with zipfile.ZipFile(sold, "w") as z:
            for f in ("CyberJacket_v2.4.unitypackage", "preview.png", "Textures/albedo.png", "__MACOSX/._preview.png"):
                z.writestr("Cyber Jacket/" + f, b"x")
        zip_path = Path(tempfile.mkdtemp()) / "CyberJacket.zip"
        zip_path.write_bytes(sold.getvalue())
        read = {"store": "booth", "isProduct": True, "url": "https://kitsu.booth.pm/items/1234567", "name": "Cyber Jacket",
                "creator": "Kitsu", "version": "2.4"}

        def serve(route):
            rel = route.request.url.split("https://ext.test/", 1)[-1].split("#")[0]
            kinds = {"html": "text/html", "js": "text/javascript", "css": "text/css", "png": "image/png"}
            if (out / rel).is_file():
                return route.fulfill(path=str(out / rel), content_type=kinds.get(rel.rsplit(".", 1)[-1], "application/octet-stream"))
            return route.fulfill(status=404)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(accept_downloads=True)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.add_init_script(self.stub())
            page.route("**/*", serve)
            page.goto("https://ext.test/guide.html#" + json.dumps(read))
            self.assertEqual((page.input_value("#fName"), page.input_value("#fCreator"), page.input_value("#fStore")),
                             ("Cyber Jacket", "Kitsu", "Booth"))
            self.assertIn("Read from the page you were on", page.inner_text("#pageSaid"))
            page.click("#next")
            page.set_input_files("#fZip", str(zip_path))
            page.wait_for_selector("#filesList li")
            self.assertEqual(page.locator("#filesList li").all_inner_texts(),
                             ["CyberJacket_v2.4.unitypackage", "preview.png", "Textures/albedo.png"], "its one top folder, and clutter, left out")
            self.assertEqual(page.input_value("#fThumb"), "preview.png")
            page.click("#next")
            self.assertEqual(page.input_value("#fId"), "kitsu.cyber-jacket")
            self.assertEqual(page.input_value("#fVersion"), "2.4")
            page.select_option("#fCategory", "Clothing")
            page.fill("#fAvatars", "Rusk")
            page.click("#next")
            self.assertTrue(page.locator("#checksOut").is_visible(), page.inner_text("#problems"))
            with page.expect_download() as got:
                page.click("#save")
            text = Path(got.value.path()).read_text("utf-8")
            m = am.parse(text)
            am.check(m, ["CyberJacket_v2.4.unitypackage", "preview.png", "Textures/albedo.png"])
            self.assertEqual((m["asset_id"], m["version"], m["category"], m["store_links"]),
                             ("kitsu.cyber-jacket", "2.4", "Clothing", {"booth": "https://kitsu.booth.pm/items/1234567"}))
            page.click('[data-go="2"]')
            page.fill("#fVersion", "")
            page.click('[data-go="3"]')
            self.assertIn("Its version", page.inner_text("#problems"))
            self.assertTrue(page.locator("#save").is_disabled())
            page.goto("about:blank")   # (a new address after #, on the same page, isn't a new page)
            page.goto("https://ext.test/guide.html#" + json.dumps({"store": "booth", "isProduct": False}))
            self.assertIn("isn't a product's own page", page.inner_text("#pageSaid"))
            page.goto("about:blank")
            page.goto("https://ext.test/guide.html#" + json.dumps({"error": "jinxxy"}))
            self.assertIn("Hoard doesn't read Jinxxy's pages", page.inner_text("#pageSaid"))
            self.assertEqual(page.input_value("#fStore"), "")
            self.assertEqual(errors, [])
            browser.close()

    def test_files_as_hoard_reads_them(self):
        """What the guide lists is what Hoard reads: a Finder zip's one folder (its __MACOSX/ aside), with the manifest
        to go in that folder; a folder's files without what Hoard's walk leaves out; never a zip's names Hoard would
        read otherwise; a big zip read only at its end; and its buttons reached from the keyboard."""
        browser_or_skip(self)
        from playwright.sync_api import sync_playwright
        out = built() / "chrome"
        tmp = Path(tempfile.mkdtemp())
        finder = tmp / "Finder.zip"
        with zipfile.ZipFile(finder, "w") as z:
            z.writestr("Cyber Jacket/Jacket.unitypackage", b"x" * (2 * 1024 * 1024))   # (big enough to see what's read)
            z.writestr("Cyber Jacket/preview.png", b"x")
            z.writestr("Cyber Jacket/.DS_Store", b"x")
            z.writestr("__MACOSX/Cyber Jacket/._preview.png", b"x")
        old_names = tmp / "Old.zip"
        with zipfile.ZipFile(old_names, "w") as z:
            z.writestr("FaXade.png", b"x")
        # (its name's bytes in another encoding, without the UTF-8 flag, as old tools write names: Hoard reads cp437)
        old_names.write_bytes(old_names.read_bytes().replace(b"FaXade.png", b"Fa\x87ade.png"))
        with zipfile.ZipFile(old_names) as z:
            self.assertEqual((z.namelist(), z.infolist()[0].flag_bits & 0x800), (["Fa\u00e7ade.png"], 0))
        folder = tmp / "Fox Base"
        mac_icon = () if os.name == "nt" else ("Icon\r",)   # (macOS's custom-icon file: a name Windows can't have)
        for rel in ("Fox.unitypackage", "Textures/fur.png", "asset.json", "_manifest.json", "Textures/.DS_Store") + mac_icon:
            (folder / rel).parent.mkdir(parents=True, exist_ok=True)
            (folder / rel).write_bytes(b"x")

        def serve(route):
            rel = route.request.url.split("https://ext.test/", 1)[-1].split("#")[0]
            kinds = {"html": "text/html", "js": "text/javascript", "css": "text/css", "png": "image/png"}
            if (out / rel).is_file():
                return route.fulfill(path=str(out / rel), content_type=kinds.get(rel.rsplit(".", 1)[-1], "application/octet-stream"))
            return route.fulfill(status=404)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(accept_downloads=True)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.add_init_script(self.stub())
            page.route("**/*", serve)
            page.goto("https://ext.test/guide.html#" + json.dumps({"store": "booth", "isProduct": True, "name": "Cyber Jacket",
                                                                  "creator": "Kitsu", "url": "https://kitsu.booth.pm/items/1"}))
            page.click("#next")
            # the keyboard reaches the pickers, and each opens one: Enter on its button asks its file input for the
            # browser's picker, with the key press's gesture (what a browser needs to open one). What's checked is that
            # ask: Playwright's own file chooser event, waited for here before, was lost about one time in 30 on a busy
            # machine (and on CI's Ubuntu), though the page had asked, with the gesture, every time.
            page.evaluate("""() => { window.__picked = []; window.__click = HTMLInputElement.prototype.click;
                HTMLInputElement.prototype.click = function () {
                  __picked.push([this.id, this.multiple, this.webkitdirectory, navigator.userActivation.isActive]); }; }""")
            page.focus("[data-go='1']")
            for _ in range(10):
                if page.evaluate("document.activeElement.id") == "chooseFolder":
                    break
                page.keyboard.press("Tab")
            self.assertEqual(page.evaluate("document.activeElement.id"), "chooseFolder")
            page.keyboard.press("Enter")
            self.assertEqual(page.evaluate("__picked"), [["fFolder", True, True, True]], "a folder's files, from the key press")
            page.keyboard.press("Tab")
            self.assertEqual(page.evaluate("document.activeElement.id"), "chooseZip")
            page.keyboard.press("Enter")
            self.assertEqual(page.evaluate("__picked")[1:], [["fZip", False, False, True]], "one zip, from the key press")
            page.evaluate("() => { HTMLInputElement.prototype.click = __click; }")
            # a Finder zip: its one folder, read only at its end
            page.evaluate("""() => { window.__reads = []; const was = Blob.prototype.arrayBuffer;
                Blob.prototype.arrayBuffer = function () { __reads.push(this.size); return was.call(this); }; }""")
            page.set_input_files("#fZip", str(finder))
            page.wait_for_selector("#filesList li")
            self.assertEqual(page.locator("#filesList li").all_inner_texts(), ["Jacket.unitypackage", "preview.png"])
            self.assertLess(max(page.evaluate("__reads")), 70000, "its end and its directory, never all of it")
            page.click("#next")
            page.fill("#fVersion", "1.0")
            page.click("#next")
            with page.expect_download() as got:
                page.click("#save")
            self.assertIn("Put it in the zip's “Cyber Jacket” folder", page.inner_text("#saveSaid"))
            made = Path(got.value.path()).read_bytes()
            with zipfile.ZipFile(finder, "a") as z:
                z.writestr("Cyber Jacket/" + am.NAME, made)
            self.assertEqual(am.find(finder)["files"], ["Jacket.unitypackage", "preview.png"], "Hoard reads it as it was listed")
            # names Hoard would read otherwise; a zip that can't be read here
            page.click("[data-go='1']")
            page.set_input_files("#fZip", str(old_names))
            page.wait_for_function("() => document.querySelector('#filesSaid').textContent")
            self.assertIn("aren't saved as UTF-8", page.inner_text("#filesSaid"))
            page.evaluate("() => { Blob.prototype.arrayBuffer = () => Promise.reject(new DOMException('gone', 'NotReadableError')); }")
            page.set_input_files("#fZip", str(finder))
            page.wait_for_function("() => /can't be read here/.test(document.querySelector('#filesSaid').textContent)")
            # a folder: without what Hoard's walk leaves out; the manifest goes at its top
            page.set_input_files("#fFolder", str(folder))
            page.wait_for_function("() => document.querySelectorAll('#filesList li').length === 2")
            self.assertEqual(page.locator("#filesList li").all_inner_texts(), ["Fox.unitypackage", "Textures/fur.png"])
            self.assertEqual(errors, [])
            browser.close()

    def test_it_loads_in_chromium(self):
        """The built extension, loaded in Chromium: its background starts without an error."""
        browser_or_skip(self)
        from playwright.sync_api import sync_playwright
        out = built() / "chrome"
        with sync_playwright() as pw:
            try:
                context = pw.chromium.launch_persistent_context(tempfile.mkdtemp(), headless=True, channel="chromium",
                                                                args=[f"--disable-extensions-except={out}", f"--load-extension={out}"])
            except Exception as e:
                self.skipTest(f"this Chromium won't load extensions here ({e})")
            try:
                worker = context.service_workers[0] if context.service_workers else context.wait_for_event("serviceworker", timeout=15000)
            except Exception:
                context.close()
                self.skipTest("this Chromium doesn't start extensions headless")
            self.assertTrue(worker.url.endswith("/background.js"))
            self.assertEqual(worker.evaluate("typeof readProductPage"), "function", "the page reader, with it")
            context.close()
