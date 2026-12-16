"""Downloads, Disk space, At a glance (issue #447, and #465's pilot of ui/kit: Hoard's charts, Bits UI's tabs): what takes the room by
file type, store and creator, each drive, what could be freed and how it grew, adding up to what the tiles say."""
from __future__ import annotations

import hashlib
import os
import tempfile
import threading
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase

try:
    from playwright.sync_api import sync_playwright
    BROWSER = True
except ImportError:   # pragma: no cover
    BROWSER = False

from hoard import config, downloader, library, server  # noqa: E402
from tests.test_pages import goto  # noqa: E402

MB = 1024 * 1024
# (store folder, its id, key, name, creator, first seen, {file: bytes}); Rusk Bundle's package is Rusk's, kept twice
ROWS = [("Booth", "booth", "1", "Rusk", "Kitsu Studio", "2026-01-10T09:00:00Z",
         {"rusk.unitypackage": b"r" * (2 * MB), "preview.png": b"p" * (MB // 4)}),
        ("Gumroad", "gumroad", "g", "Rusk Bundle", "Kitsu Studio", "2026-03-02T09:00:00Z",
         {"bundle.unitypackage": b"r" * (2 * MB), "extra.zip": b"e" * 9}),
        ("Booth", "booth", "2", "Tiny Hat", "Kitsu Studio", "2026-05-20T09:00:00Z", {"hat.zip": b"hat"}),
        ("Jinxxy", "jinxxy", "j", "Mochi Base", "Mochi Works", "2026-07-04T09:00:00Z",
         {"mochi.fbx": b"m" * (3 * MB // 2), "body.psd": b"s" * MB, "readme.txt": b"hello"}),
        ("Payhip", "payhip", "p", "Old Wings", "Anko Atelier", None, {"wings.blend": b"w" * (MB // 2)})]


@unittest.skipUnless(BROWSER, "Playwright's Chromium isn't installed")
class Glance(IsolatedTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        items = []
        for store, sid, key, name, creator, seen, files in ROWS:
            man = downloader.Manifest(root / store)
            rec = man.record(key, creator, name)
            rec.update(name=name, creator=creator)
            if seen:
                rec["first_seen"] = seen
            else:
                rec.pop("first_seen", None)   # (from before Hoard noted the date)
            folder = root / store / rec["folder"]
            folder.mkdir(parents=True)
            for n, (path, data) in enumerate(files.items()):
                (folder / path).write_bytes(data)
                rec["files"][f"f{n}"] = {"path": path, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                                         "mtime_ns": os.stat(folder / path).st_mtime_ns}
            man.save()
            items.append(library.item(sid, key, name=name, creator=creator))
        self.root = root
        cfg = config.load_config()
        if isinstance(cfg.get("ui"), dict):
            cfg["ui"].pop("space_glance", None)   # (shown, whatever an earlier test left saved)
        self.srv = server.AppServer(("127.0.0.1", 0), {**cfg, "root": str(root), "setup_done": True}, lan=False)
        with self.srv.lib.lock:   # in memory only
            self.srv.lib.data["items"] = items
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch()

    def tearDown(self):
        self.browser.close()
        self.pw.stop()
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def open(self, page=None, **viewport):
        page = page or self.browser.new_page(viewport=viewport or {"width": 1400, "height": 1000})
        goto(page, self.srv.entry_url())
        page.get_by_text("Tiny Hat").first.wait_for()
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Tiny Hat").first.wait_for()
        if page.locator('#views [data-view="space"]').is_visible():
            page.click('#views [data-view="space"]')
        else:   # (narrow: the filters are folded away)
            page.evaluate("showView('space')")
        page.wait_for_function("() => SPACE && document.querySelector('#spaceGlance [data-so-drive]')")
        return page

    def model(self, page):
        """The overview's figures, as ui/space.js works them out from what the page gives it."""
        return page.evaluate("""() => { const here = DATA.assets.filter(takesSpace);
          const f = HoardUI.space.figures({ downloads: here.map(glanceFigures), kinds: CONTENT_KINDS.map(([k]) => [k, k]),
            libraries: (DATA.libraries || []).map(l => ({ n: l.n, name: libText(l) })), drives: SPACE.drives });
          const sum = rows => rows.reduce((t, r) => t + r.bytes, 0);
          return { tiles: here.reduce((t, a) => t + a.size, 0), kind: sum(f.kind.rows) + f.kind.more.bytes,
                   store: sum(f.store.rows) + f.store.more.bytes, creator: sum(f.creator.rows) + f.creator.more.bytes,
                   kinds: f.kind.rows.map(r => [r.key, r.bytes]), stores: f.store.rows.map(r => [r.name, r.bytes, r.count]),
                   grew: f.growth.points.map(p => p.bytes), undated: f.growth.undated, drives: f.drives }; }""")

    def test_the_charts_add_up_as_the_tiles(self):
        page = self.open()
        m = self.model(page)
        self.assertEqual(m["tiles"], sum(len(d) for *_, files in ROWS for d in files.values()))
        self.assertEqual((m["kind"], m["store"], m["creator"]), (m["tiles"],) * 3, "every chart counts what the tiles do")
        self.assertEqual(m["kinds"][:3], [["unitypackage", 4 * MB], ["model", 3 * MB // 2], ["layered", MB]], "biggest first")
        self.assertEqual(m["stores"][:2], [["Jinxxy", 3 * MB // 2 + MB + 5, 1], ["Booth", 2 * MB + MB // 4 + 3, 2]])
        self.assertEqual(m["undated"], {"count": 1, "bytes": MB // 2}, "Old Wings has no date")
        self.assertEqual(m["grew"][-1] + m["undated"]["bytes"], m["tiles"], "the line ends at the dated downloads' total")
        self.assertEqual(m["grew"], sorted(m["grew"]), "it only grows")
        glance = page.locator("#spaceGlance")
        self.assertIn("4.0 MB", glance.locator("[data-so-chart=kind]").inner_text(), "each bar says its size")
        glance.locator(".so-what summary").click()
        rows = glance.locator(".so-what tbody tr").all_inner_texts()
        self.assertEqual(rows[0].split("\t"), ["Unity packages", "2", "4.0 MB"], "and the table under it, every value")
        self.assertIn("1 download (512.0 KB) is from before Hoard started noting dates", glance.inner_text())
        page.close()

    def test_the_tabs_by_keyboard(self):
        """Hoard's tabs (ui/kit/tabs, on Bits UI): the arrow keys choose, and the chosen one's panel shows its chart."""
        page = self.open()
        tabs = page.locator("#spaceGlance [role=tab]")
        self.assertEqual(tabs.all_inner_texts(), ["File type", "Store", "Creator"])
        self.assertEqual(tabs.first.get_attribute("aria-selected"), "true")
        tabs.first.focus()
        page.keyboard.press("ArrowRight")
        page.wait_for_function("() => document.querySelector('[data-so-chart=store]')")
        self.assertEqual(page.evaluate("document.activeElement.dataset.soBy"), "store")
        self.assertEqual(tabs.nth(1).get_attribute("aria-selected"), "true")
        panel = page.locator("#spaceGlance [role=tabpanel]:not([hidden])")
        self.assertEqual(panel.count(), 1, "one panel at a time")
        self.assertEqual(page.locator("#spaceGlance [data-so-chart]:not([data-so-chart=growth])").count(), 1,
                         "and only its chart is drawn")
        self.assertEqual(panel.get_attribute("aria-labelledby"), tabs.nth(1).get_attribute("id"), "labelled by its tab")
        self.assertIn("Booth", panel.inner_text())
        self.assertTrue(page.evaluate("() => { const p = document.createElement('i'); p.style.color = 'var(--gold)'; document.body.append(p);"
                                      " const gold = getComputedStyle(p).color; p.remove(); return [...document.querySelectorAll("
                                      "'[data-so-chart=store] .hk-bar')].every(b => getComputedStyle(b).backgroundColor === gold); }"),
                        "by store, every bar is the accent: only kinds of file have colours of their own")
        page.keyboard.press("End")
        page.wait_for_function("() => document.querySelector('[data-so-chart=creator]')")
        self.assertIn("Kitsu Studio", page.locator("[data-so-chart=creator]").inner_text())
        self.assertEqual(page.evaluate("getComputedStyle(document.activeElement).outlineStyle"), "solid", "a focus ring")
        page.close()

    def test_what_could_be_freed_shows_those(self):
        page = self.open()
        copies = page.locator("[data-so-free=copies]")
        self.assertIn("2.0 MB", copies.inner_text())
        copies.locator("button").click()
        page.wait_for_function("() => state.space === 'copies' && document.querySelectorAll('.slot').length === 2")
        self.assertEqual(copies.locator("button").get_attribute("aria-pressed"), "true")
        self.assertEqual(page.locator("[data-space=copies]").get_attribute("aria-pressed"), "true", "the chip says so too")
        copies.locator("button").click()
        page.wait_for_function("() => state.space === '' && document.querySelectorAll('.slot').length === 5")
        self.assertTrue(page.locator("[data-so-free=archived] button").is_disabled(), "nothing archived")
        page.close()

    def test_each_drive(self):
        """/api/space's drives: the downloads folder's, with Hoard's share of it (hoard/space.py's drives)."""
        page = self.open()
        m = self.model(page)
        self.assertEqual(len(m["drives"]["shown"]), 1)
        d = m["drives"]["shown"][0]
        self.assertEqual(d["hoard"], m["tiles"])
        self.assertGreater(d["total"], d["free"])
        self.assertEqual(d["hoard"] + d["other"] + d["free"], d["total"])
        meter = page.locator("[data-so-drive] [role=img]")
        self.assertIn("Hoard's downloads 7.3 MB", meter.get_attribute("aria-label"))
        page.close()

    def test_when_disk_space_cant_be_read(self):
        """A /api/space that fails says so in the overview, never that there's nothing: no copies, no projects."""
        page = self.browser.new_page(viewport={"width": 1400, "height": 1000})
        page.route("**/api/space", lambda route: route.fulfill(status=500, body="no"))
        goto(page, self.srv.entry_url())
        page.get_by_text("Tiny Hat").first.wait_for()
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Tiny Hat").first.wait_for()
        page.click('#views [data-view="space"]')
        page.wait_for_function("() => SPACE && SPACE.failed && document.querySelector('#spaceGlance [data-so-free]')")
        glance = page.locator("#spaceGlance")
        self.assertIn("Couldn't look at the drives just now.", glance.inner_text())
        self.assertIn("Couldn't look for copies just now.", page.locator("[data-so-free=copies]").inner_text())
        self.assertIn("Couldn't look for Unity projects just now.", page.locator("[data-so-free=unused]").inner_text())
        self.assertNotIn("None here", page.locator("[data-so-free=copies]").inner_text())
        page.close()

    def test_only_in_disk_space(self):
        """It goes with Disk space: not on the Library's page after it, and From more than one store, chosen from
        it, is kept in the page's address."""
        page = self.open()
        page.click("[data-space=dupes]")   # (none here: the chip, which the overview's Show them does the same as)
        page.wait_for_function("() => state.space === 'dupes' && location.href.includes('space=dupes')")
        page.reload()
        page.wait_for_function("() => state.view === 'space' && state.space === 'dupes'")
        page.click("nav.apptabs a[href='/']")
        page.wait_for_function("() => document.documentElement.dataset.appView === 'library'")
        self.assertTrue(page.locator("#spaceGlance").is_hidden(), "not on the Library's page")
        page.close()

    def test_hidden_until_shown_again(self):
        page = self.open()
        with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST"):   # (saved)
            page.click("[data-so-open]")
        self.assertEqual(page.evaluate("() => [!document.querySelector('#soBody'), UI.space_glance]"), [True, False])
        page.reload()
        page.locator("[data-so-open]").wait_for()
        self.assertEqual(page.locator("#soBody").count(), 0, "still hidden")
        self.assertEqual(page.locator("[data-so-open]").get_attribute("aria-expanded"), "false")
        with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST"):   # (shown again)
            page.click("[data-so-open]")
        page.locator("#soBody").wait_for()
        page.click('#views [data-view="downloads"]')
        self.assertTrue(page.locator("#spaceGlance").is_hidden(), "only in Disk space")
        page.close()

    def test_in_every_theme_mode_and_style(self):
        """The charts take the theme's colours (ui/kit/README.md): by file type each bar in its kind's colour, and by
        store in the accent, as the line is; values in the text colour, names in the quieter one; in every theme, light
        and dark, and every style, nothing spills out."""
        from hoard import themes
        page = self.open()
        page.click('[data-so-by="kind"]')
        check = """() => { const token = n => { const p = document.createElement('i'); p.style.color = `var(--${n})`;
            document.body.append(p); const v = getComputedStyle(p).color; p.remove(); return v; };
          const css = (s, p) => getComputedStyle(document.querySelector('#spaceGlance ' + s))[p];
          const cards = [...document.querySelectorAll('#spaceGlance .so-card')];
          const bars = [...document.querySelectorAll('#spaceGlance [data-so-chart=kind] [data-bar]')];
          return [bars.length > 2 && bars.every(b => css(`[data-bar="${b.dataset.bar}"] .hk-bar`, 'backgroundColor') === token('kind-' + b.dataset.bar)),
                  css('.hk-bar-value', 'color') === token('bone'),
                  css('.hk-bar-name', 'color') === token('dust'), css('.hk-step-line', 'stroke') === token('gold'),
                  css('.hk-step-tick', 'fill') === token('dust'), css('.hk-step-grid', 'stroke') === token('seam'),
                  cards.every(c => c.scrollWidth <= c.clientWidth + 1)]; }"""
        for theme in themes.THEMES:
            for mode in ("dark", "light"):
                with self.subTest(theme=theme, mode=mode):
                    page.evaluate("css => { document.querySelector('#theme').textContent = css; }", themes.css(theme, mode))
                    self.assertEqual(page.evaluate(check), [True] * 7)
        for look in themes.STYLES:
            with self.subTest(style=look):
                page.evaluate("look => { if (look === 'standard') delete document.documentElement.dataset.style; "
                              "else document.documentElement.dataset.style = look; }", look)
                self.assertEqual(page.evaluate(check), [True] * 7)
        page.close()

    def test_narrow(self):
        """At a phone's width the cards stack and nothing scrolls sideways."""
        page = self.open(width=420, height=900)
        self.assertEqual(page.evaluate("() => [...document.querySelectorAll('#spaceGlance .so-card')].map(c => c.scrollWidth <= c.clientWidth + 1)"),
                         [True] * 4)
        page.close()


class Remembered(IsolatedTestCase):
    def test_shown_or_hidden_is_kept(self):
        """At a glance hidden is remembered with the pages' other choices (config.json's ui), and only as true or false."""
        cfg = config.load_config()
        self.assertEqual(server.apply_settings(cfg, {"ui": {"space_glance": False}})["ui"], {"space_glance": False})
        self.assertEqual(server.apply_settings(cfg, {"ui": {"space_glance": "no"}})["ui"], {})
        self.assertEqual(server.ui_settings({"ui": {"space_glance": False}})["space_glance"], False)


if __name__ == "__main__":
    unittest.main()
