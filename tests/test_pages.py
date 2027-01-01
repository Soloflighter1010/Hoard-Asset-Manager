"""Hoard's two pages in a real browser: they reach the server only with this run's access key. Skipped when
Playwright's Chromium isn't installed (python -m playwright install chromium); GitHub Actions installs it, so
these run on every change.
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import struct
import sys
import shutil
import tempfile
import threading
import time
import unittest
from tests.isolation import IsolatedTestCase
from tests.installed import needs
from hoard import storage
from unittest import mock
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hoard import config, downloader, library, server, tags, themes  # noqa: E402
from tests.browsing import menu  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _p:
        _p.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False

THUMB = "https://booth.pximg.net/c/test/rusk.png"
NEEDS_KEY = "Hoard didn't recognise this page"
LOADED = "kind => [...document.images].some(i => i.src.includes(kind) && i.complete && i.naturalWidth === 1)"


def goto(page, url):
    """Open a page, and again (twice at most) if the computer ran short of network buffers for a moment: Windows
    runners in CI did, hundreds of pages into the tests (net::ERR_NO_BUFFER_SPACE), failing a test before it began."""
    for wait in (1, 3, None):
        try:
            return page.goto(url)
        except Exception as e:   # (playwright's Error)
            if wait is None or "ERR_NO_BUFFER_SPACE" not in str(e):
                raise
            time.sleep(wait)


def png() -> bytes:
    """A 1x1 PNG, so an image that loaded can be told from one that was refused."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00" * 5)) + chunk(b"IEND", b""))


def picture(seed: int, noise: int = 0, size: int = 48, height: int | None = None) -> bytes:
    """A PNG of 8 by 8 squares of random greys (the same for a seed); noise changes every pixel a little, as a store
    saving the picture again does."""
    import random
    cells, jitter = random.Random(seed), random.Random(seed * 1000 + noise)
    grid = [[cells.randrange(256) for _ in range(8)] for _ in range(8)]
    rows, height = b"", height or size
    for y in range(height):
        row = bytearray([0])
        for x in range(size):
            v = max(0, min(255, grid[y * 8 // height][x * 8 // size] + (jitter.randint(-noise, noise) if noise else 0)))
            row += bytes([v, v, v])
        rows += bytes(row)
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


# Issue #239: what Build an address makes of each service's fields (tests/test_alerts.py checks Apprise takes each one)
APPRISE_BUILT = [
    ("discord", {"hook": "https://discord.com/api/webhooks/123456789012345678/AbC-dEf_123"}, "discord://123456789012345678/AbC-dEf_123"),
    ("telegram", {"token": "123456:ABC-def_ghi", "chat": "-1001234567890"}, "tgram://123456:ABC-def_ghi/-1001234567890"),
    ("ntfy", {"topic": "my-hoard"}, "ntfy://my-hoard"),
    ("ntfy", {"topic": "my-hoard", "server": "https://ntfy.example.com:8443"}, "ntfys://ntfy.example.com:8443/my-hoard"),
    ("email", {"from": "you@gmail.com", "password": "app pass", "to": "me@example.org"}, "mailtos://you:app%20pass@gmail.com?to=me%40example.org"),
    ("pushover", {"user": "fakeuserkey", "token": "fakeapptoken"}, "pover://fakeuserkey@fakeapptoken"),
    ("slack", {"hook": "https://hooks.slack.com/services/TFAKE/BFAKE/notarealtoken"}, "slack://TFAKE/BFAKE/notarealtoken"),
    ("matrix", {"server": "matrix.org", "user": "bot", "password": "pw", "room": "#hoard:matrix.org"},
     "matrixs://bot:pw@matrix.org/%23hoard%3Amatrix.org"),
    ("gotify", {"server": "https://gotify.example.com", "token": "AbCdEf123"}, "gotifys://gotify.example.com/AbCdEf123"),
    ("webhook", {"url": "https://example.com/hook?token=abc/d"}, "jsons://example.com/hook?-token=abc%2Fd"),
    ("webhook", {"url": "https://bot:s3cret@hooks.example.com/hoard"}, "jsons://bot:s3cret@hooks.example.com/hoard"),   # (its sign-in kept)
]


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class AccessKey(IsolatedTestCase):
    """S-01: Hoard opens its page with a one-time link, which the page trades for the access key; from then on
    every request carries the key, the pictures included. A page without it gets nothing and says what to do."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        folder = root / "Booth" / "Kitsu Studio" / "Rusk"
        folder.mkdir(parents=True)
        (folder / "rusk.zip").write_bytes(b"zip")
        (folder / "_thumbnail.png").write_bytes(png())
        man = downloader.Manifest(root / "Booth")
        rec = man.record("111", "Kitsu Studio", "Rusk")
        rec.update(name="Rusk", creator="Kitsu Studio", url="https://booth.pm/ja/items/111")
        rec["files"]["f1"] = {"path": "rusk.zip", "size": 3}
        man.save()
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True},
                                   lan=False)
        with cls.srv.lib.lock:   # in memory only: the test never writes your library
            cls.srv.lib.data["items"] = [library.item("booth", "111", name="Rusk", creator="Kitsu Studio", thumbnail=THUMB)]
        library.THUMB_DIR.mkdir(parents=True, exist_ok=True)
        cls.cached = library.THUMB_DIR / (hashlib.sha1(THUMB.encode()).hexdigest() + ".png")
        cls.cached.write_bytes(png())   # already cached, so nothing is fetched from the internet
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        storage.remove(cls.cached, missing_ok=True)
        cls.tmp.cleanup()

    def open(self, url):
        """url in a browser of its own (nothing kept from another test), noting every refused request. Its one-time
        link is traded for the key by the time this returns: a test that went on to another address sooner, on a slow
        computer, left the key behind and waited on a page that had none."""
        page = self.browser.new_page()
        refused = []
        page.on("response", lambda r: refused.append(r.url) if r.status == 401 else None)
        goto(page, url)
        page.evaluate("() => entered")
        return page, refused

    def test_a_one_time_link_lets_both_pages_in(self):
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        page.wait_for_function(LOADED, arg="/thumb/")
        self.assertNotIn("enter=", page.url, "the link leaves the address straight away")
        self.assertEqual(page.evaluate("localStorage.getItem('hoard-key')"), self.srv.key)
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Rusk").first.wait_for()
        page.wait_for_function(LOADED, arg="/files/")
        self.assertEqual(refused, [])
        page.close()

    def test_tabs_keep_the_shell_data_and_history(self):
        """Issue #321: tabs and Back/Forward reuse the document, windows and fetched products."""
        page = self.browser.new_page()
        self.addCleanup(page.close)
        reads, errors = [], []
        page.on("request", lambda request: reads.append(request.url) if request.url.endswith(("/api/library", "/api/assets")) else None)
        page.on("pageerror", lambda error: errors.append(str(error)))
        goto(page, self.srv.entry_url())
        page.wait_for_selector("#grid .slot[data-key]")
        page.evaluate("window.shellNodes = ['detail', 'settingsPanel', 'tasksWin', 'projectsWin'].map(id => document.getElementById(id)); window.shellTime = performance.timeOrigin")
        for _ in range(3):
            page.click("nav.apptabs a[href='/downloads']")
            page.wait_for_selector("#grid .slot[data-id]")
            page.go_back()
            page.wait_for_selector("#grid .slot[data-key]")
            page.go_forward()
            page.wait_for_selector("#grid .slot[data-id]")
            page.click("nav.apptabs a[href='/']")
            page.wait_for_selector("#grid .slot[data-key]")
        self.assertTrue(page.evaluate("shellNodes.every(node => node === document.getElementById(node.id)) && shellTime === performance.timeOrigin"))
        self.assertEqual(len(reads), 2, "one Library projection and one Downloads projection for the app lifetime")
        self.assertEqual(errors, [])

    def test_a_note_change_updates_both_cached_views(self):
        """A change in one projection invalidates the shared snapshot before the other view is shown."""
        page, _ = self.open(self.srv.entry_url())
        self.addCleanup(page.close)
        page.wait_for_selector("#grid .slot[data-key]")
        try:
            page.evaluate("async () => { await apiPost('/api/tags', {action: 'note', keys: [DATA.items[0].tag_key], note: 'Shared shell note'}); await load(); }")
            page.click("nav.apptabs a[href='/downloads']")
            page.wait_for_selector("#grid .slot[data-id] .note-mark")
            self.assertEqual(page.evaluate("DATA.assets[0].your_note"), "Shared shell note")
            page.locator("#grid .slot").click()
            self.assertEqual(page.locator("#detail .pnote").inner_text(), "Shared shell note")
        finally:
            page.evaluate("apiPost('/api/tags', {action: 'note', keys: [APP.views.library.DATA.items[0].tag_key], note: ''})")

    def test_the_address_hoard_serve_prints(self):
        page, refused = self.open(f"{self.srv.url}#key={self.srv.key}")
        page.get_by_text("Rusk").first.wait_for()
        self.assertNotIn("key=", page.url, "the key leaves the address straight away")
        self.assertEqual(refused, [])
        page.close()

    def test_without_the_key_nothing_is_shown(self):
        for url in (self.srv.url, f"{self.srv.url}downloads", f"{self.srv.url}#key=guess"):
            page, refused = self.open(url)
            page.locator("#empty:not([hidden])").wait_for()   # what the page says, whatever it is (not a wait for one text)
            self.assertIn(NEEDS_KEY, page.locator("#empty").inner_text(), url)
            self.assertEqual(page.get_by_text("Rusk").count(), 0, url)
            self.assertTrue(refused, url)
            page.close()

    def test_an_update_is_offered(self):
        """A newer version from the last check shows in the bar and in Settings; this copy (not the installed app)
        links to the release instead of offering to install it. With Hoard's links in the Menu (no room for them in
        the bar), the Menu has it."""
        self.srv.updates.state["latest"] = {"version": "99.0.0", "url": "https://github.com/Soloflighter1010/"
                                            "Hoard-Asset-Manager/releases/tag/v99.0.0", "notes": "", "published": "",
                                            "has_installer": True}
        self.addCleanup(self.srv.updates.state.update, latest=None)
        self.addCleanup(self.srv.cfg.update, check_for_updates=bool(self.srv.cfg.get("check_for_updates")))
        self.srv.cfg["check_for_updates"] = True   # (not whatever another test's settings left in the shared folder)
        page, refused = self.open(self.srv.entry_url())
        page.set_viewport_size({"width": 1900, "height": 900})   # (room for Hoard's links in the bar, beside the mascot)
        page.locator("#updateNote", has_text="Update to 99.0.0").wait_for()
        page.click("#updateNote")
        page.get_by_text("Hoard 99.0.0 is available").wait_for()
        self.assertTrue(page.locator("#updInstall").is_hidden(), "only the installed app installs it")
        self.assertTrue(page.locator("#updLink").is_visible())
        self.assertTrue(page.locator("#setUpdates").is_checked(), "Settings shows automatic checks as they are")
        page.evaluate("closeSettings()")
        page.set_viewport_size({"width": 1000, "height": 900})
        page.wait_for_function("() => document.querySelector('.bar').dataset.links === 'menu'")
        page.click("#menuBtn")
        page.locator("#barMenu [data-update-note]", has_text="Update to 99.0.0").click()
        page.get_by_text("Hoard 99.0.0 is available").wait_for()
        self.assertEqual(refused, [])
        page.close()

    def test_settings_say_which_browser_signs_in(self):
        """Issue #20: Settings says which browser Hoard really signs in with. A chosen browser that isn't installed
        is stood in for by Hoard's own, and that used to happen without a word."""
        from hoard import browser as hb
        self.addCleanup(self.srv.cfg.update, browser_channel=self.srv.cfg.get("browser_channel", ""))
        with mock.patch.object(server, "save_config"), \
                mock.patch.object(hb, "channel_installed", lambda channel, cfg=None: channel == "msedge"):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            for url in (None, f"{self.srv.url}downloads"):
                if url:
                    goto(page, url)
                    page.get_by_text("Rusk").first.wait_for()
                menu(page, "#settingsBtn")
                page.locator("#settingsPanel:not([hidden])").wait_for()
                page.select_option("#setBrowser", "chrome")
                self.assertEqual(page.locator("#browserInUse").inner_text(),
                                 "Google Chrome isn't installed on this computer, so Hoard signs in with its own browser.")
                page.select_option("#setBrowser", "msedge")
                self.assertEqual(page.locator("#browserInUse").inner_text(), "Hoard signs in with Microsoft Edge.")
                page.select_option("#setBrowser", "chromium")
                self.assertEqual(page.locator("#browserInUse").inner_text(), "Hoard signs in with Hoard's own browser.")
                page.locator("#settingsPanel .win-extra", has_text="Saved").wait_for()   # saved as it's chosen
                for _ in range(50):
                    if self.srv.cfg["browser_channel"] == "chromium":
                        break
                    page.wait_for_timeout(100)
                self.assertEqual(self.srv.cfg["browser_channel"], "chromium", "the choice is saved")
                page.locator("#settingsPanel .win-x").click()
                self.srv.cfg["browser_channel"] = ""
    def test_a_newer_choice_isnt_undone_by_an_older_save(self):
        """Settings saves one change at a time, in order. An older change's answer used to fill the browser list in
        again from what it saved: just after Hoard's own browser was chosen, Microsoft Edge (chosen before it) came back
        until the newer choice was saved too, and on a busy Windows runner that was what Settings said."""
        from hoard import browser as hb
        self.addCleanup(self.srv.cfg.update, browser_channel=self.srv.cfg.get("browser_channel", ""))
        with mock.patch.object(server, "save_config"), \
                mock.patch.object(hb, "channel_installed", lambda channel, cfg=None: channel == "msedge"):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            page.locator("#settingsPanel:not([hidden])").wait_for()
            # each answer to a save held until it's let go (__answer), so the newer choice is made before the older is saved
            page.evaluate("""() => { window.__held = []; const was = apiPost;
                apiPost = (url, body) => url !== '/api/settings' ? was(url, body)
                  : was(url, body).then(r => new Promise(go => __held.push(() => go(r)))); }""")
            shown = "() => [document.querySelector('#setBrowser').value, document.querySelector('#browserInUse').textContent]"
            page.select_option("#setBrowser", "msedge")
            page.wait_for_function("() => __held.length === 1")
            page.select_option("#setBrowser", "chromium")
            page.evaluate("() => __held.shift()()")   # Microsoft Edge's save answered; Hoard's own browser's is sent
            page.wait_for_function("() => __held.length === 1")
            self.assertEqual(page.evaluate(shown), ["chromium", "Hoard signs in with Hoard's own browser."],
                             "the newer choice stays shown")
            self.assertEqual(page.locator("#settingsPanel .win-extra").inner_text(), "Saving…")
            page.evaluate("() => __held.shift()()")
            page.locator("#settingsPanel .win-extra", has_text="Saved").wait_for()
            self.assertEqual(page.evaluate(shown), ["chromium", "Hoard signs in with Hoard's own browser."])
            self.assertEqual(self.srv.cfg["browser_channel"], "chromium", "and it's what's saved")
            self.assertEqual(refused, [])
            page.close()

    @unittest.skipIf(os.name == "nt", "the program chosen is a file that can be run")
    def test_settings_offer_more_browsers(self):
        """Brave, Vivaldi and Opera are offered where they're installed; another Chromium browser by its program,
        saved once it's one (Firefox isn't), and named by it."""
        from hoard import browser as hb
        tmp = Path(tempfile.mkdtemp())
        thorium, firefox = tmp / "thorium", tmp / "firefox"
        for prog in (thorium, firefox):
            prog.write_text("#!/bin/sh\n")
            prog.chmod(0o755)
        self.addCleanup(self.srv.cfg.update, browser_channel=self.srv.cfg.get("browser_channel", ""),
                        browser_path=self.srv.cfg.get("browser_path", ""))
        here = lambda channel, cfg=None: channel in ("msedge", "brave") or (  # noqa: E731
            channel == "custom" and bool(hb.custom_program((cfg or {}).get("browser_path"))))
        with mock.patch.object(server, "save_config"), mock.patch.object(hb, "channel_installed", here):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            page.locator("#settingsPanel:not([hidden])").wait_for()
            offered = page.evaluate("[...document.querySelectorAll('#setBrowser option')].filter(o => !o.hidden).map(o => o.value)")
            self.assertEqual(offered, ["", "msedge", "chrome", "brave", "custom", "chromium"], "Brave, installed; not the others")
            page.select_option("#setBrowser", "brave")
            self.assertEqual(page.locator("#browserInUse").inner_text(), "Hoard signs in with Brave.")
            self.assertTrue(page.locator("#browserPathRow").is_hidden())
            page.select_option("#setBrowser", "custom")
            self.assertTrue(page.locator("#browserPathRow").is_visible(), "its program, to choose")
            self.assertIn("Choose its program", page.locator("#browserInUse").inner_text())
            page.fill("#setBrowserPath", str(firefox))
            page.locator("#setBrowserPath").dispatch_event("change")
            page.locator(".toast", has_text="built on Chromium").wait_for()
            self.assertNotEqual(self.srv.cfg.get("browser_path"), str(firefox), "not saved")
            page.fill("#setBrowserPath", str(thorium))
            page.locator("#setBrowserPath").dispatch_event("change")
            page.wait_for_function("() => document.querySelector('#browserInUse').textContent === 'Hoard signs in with Thorium.'")
            self.assertEqual((self.srv.cfg["browser_channel"], self.srv.cfg["browser_path"]), ("custom", str(thorium)))
            self.assertEqual(refused, [])
            page.close()

    def test_the_downloads_page_has_the_librarys_views(self):
        """Issue #29: archiving an item in the Library moves its download to the Downloads page's Archive view,
        as in the Library, instead of leaving no way to tell it apart."""
        from hoard import marks, tags
        st, rusk = marks.MarkStore(), tags.tag_key("booth", "Rusk")
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        st.change("archived", {rusk}, True)   # as the Library's Archive button does
        self.addCleanup(st.change, "archived", {rusk}, False)
        goto(page, f"{self.srv.url}downloads")
        page.locator("#views [data-view='archive']").wait_for()
        self.assertEqual(page.locator("#views [data-view]").all_inner_texts(), ["Downloads\n0", "Asset updates", "Archive\n1", "Disk space\n3 bytes"],
                         "Disk space counts what's archived too: it's still on disk; Asset updates has no count until checked")
        self.assertEqual(page.locator("#grid .slot").count(), 0, "not among the other downloads")
        self.assertEqual(page.locator("#creators li").count(), 0, "nor counted under its creator here")
        self.assertIn("1 thing, ", page.locator("#totals").inner_text())
        self.assertIn("archived, removed or hidden", page.locator("#empty").inner_text())
        page.click("#views [data-view='archive']")
        page.locator("#grid .slot").first.wait_for()
        self.assertIn("Rusk", page.locator("#grid .slot").first.get_attribute("aria-label"))
        self.assertEqual(page.locator("#count").inner_text(), "1 thing archived")
        self.assertIn("view=archive", page.evaluate("location.hash"))
        page.reload()
        page.locator("#grid .slot").first.wait_for()
        self.assertEqual(page.locator("#views [aria-checked='true']").inner_text(), "Archive\n1", "kept on reload")
        self.assertEqual(refused, [])

    def test_updates_view_and_updating_one(self):
        """Issue #26: what a check for updates found shows in the Downloads page's Updates view, on the card and in
        the details, with Update (just that product) and Check for updates; the Library's details link to it."""
        from hoard import tags
        from hoard.asset_updates import AssetUpdates
        rusk = tags.tag_key("booth", "Rusk")
        store = AssetUpdates()
        store.record_check(["booth"], None, [{"store": "booth", "key": rusk, "name": "Rusk", "creator": "Kitsu Studio",
                                              "file": "Rusk_v2.zip", "kind": "new"}])
        self.addCleanup(storage.remove, store.path, missing_ok=True)
        started = []

        def start(task, stores, skip_imported=False, only=None, scheduled=False, keys=None, **_kw):
            started.append((task, stores, keys))
            return True
        with mock.patch.object(self.srv.jobs, "start", side_effect=start):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.click()
            page.get_by_role("link", name="See the update").wait_for()   # issue #108: beside Show in Downloads
            goto(page, f"{self.srv.url}downloads")
            page.locator("#views [data-view='updates']").wait_for()
            self.assertEqual(page.locator("#views [data-view='updates']").inner_text(), "Asset updates\n1")
            page.click("#views [data-view='updates']")
            self.assertIn("1 download has newer files", page.locator("#viewBar").inner_text())
            self.assertIn("Last checked", page.locator("#viewBar").inner_text())
            page.locator("#grid .slot .badge.upd").wait_for()
            page.click("#grid .slot")
            self.assertIn("Rusk_v2.zip", page.locator("#detail .update").inner_text())
            page.click("#detail [data-act='update-one']")
            asked = page.locator("#filesDialog[open]")   # which of its files (issue #225): the update's
            self.assertIn("It contains 1 compressed file.", asked.inner_text())
            asked.locator("#filesAll").click()
            page.wait_for_function("() => !document.querySelector('#dlPanel').hidden")
            page.click("#detail [data-act='check-one']")
            for _ in range(50):
                if len(started) >= 2:
                    break
                page.wait_for_timeout(100)
            page.click("#viewBar [data-upd='check']")
            for _ in range(50):
                if len(started) >= 3:
                    break
                page.wait_for_timeout(100)
        self.assertEqual(started, [("download", ["booth"], [rusk]), ("check-updates", ["booth"], [rusk]),
                                   ("check-updates", [s for s in server.STORES if s != "jinxxy"], None)])   # (5.2.1)
        self.assertEqual(refused, [])
        page.close()   # (left open, it carried on beside the tests after it)

    def test_the_update_mark_leaves_the_selection_box_clear(self):
        """Issue #418: Downloads' Update mark sat in a tile's top-right corner, where its selection box shows, so the
        box couldn't be seen or clicked. It's in the tile's column of marks, as the Library's are: in every style and
        tile size, the mark and the box don't overlap, and a click on the box reaches it."""
        from hoard import tags
        from hoard.asset_updates import AssetUpdates
        store = AssetUpdates()
        store.record_check(["booth"], None, [{"store": "booth", "key": tags.tag_key("booth", "Rusk"), "name": "Rusk",
                                              "creator": "Kitsu Studio", "file": "Rusk_v2.zip", "kind": "new"}])
        self.addCleanup(storage.remove, store.path, missing_ok=True)
        page, refused = self.open(self.srv.entry_url())
        goto(page, f"{self.srv.url}downloads")
        tile = page.locator("#grid .slot", has=page.locator(".badge.upd"))
        tile.wait_for()
        rects = """s => { const r = e => e && e.getBoundingClientRect(), b = r(s.querySelector('.badge.upd')), t = r(s.querySelector('.tick'));
                         const x = t.left + t.width / 2, y = t.top + t.height / 2;
                         return {badge: b && b.width ? [b.left, b.top, b.right, b.bottom] : null, tick: [t.left, t.top, t.right, t.bottom],
                                 hit: document.elementFromPoint(x, y) === s.querySelector('.tick')}; }"""
        for style in ("", "treasure", "workbench"):
            page.evaluate("s => s ? document.documentElement.dataset.style = s : delete document.documentElement.dataset.style", style)
            for size in (120, 300):
                page.evaluate("v => setZoom(v)", size)
                tile.hover()
                got = tile.evaluate(rects)
                self.assertGreater(got["tick"][2] - got["tick"][0], 0, (style, size, "the box shows"))
                self.assertTrue(got["hit"], (style, size, "a click on the box reaches it"))
                if style == "workbench":
                    self.assertIsNone(got["badge"], "Workbench says it in the tile's row")
                    # Issue #434: its picture large enough to tell products apart, sized by the tile slider (shown)
                    art = tile.locator(".art").bounding_box()
                    self.assertEqual(round(art["width"]), {120: 48, 300: 120}[size], (size, art))
                    # Chromium's bounding boxes can differ by tiny fractions of a CSS pixel (on Windows,
                    # 48px was reported as 48.000015px). Keep the padding check without failing on that noise.
                    self.assertGreaterEqual(tile.bounding_box()["height"] + .01, art["height"] + 12, "the row fits it")
                    self.assertTrue(page.locator(".zoom input:visible").count(), "the slider shows")
                    continue
                b, t = got["badge"], got["tick"]
                self.assertIsNotNone(b, (style, size))
                self.assertTrue(b[2] <= t[0] or t[2] <= b[0] or b[3] <= t[1] or t[3] <= b[1], (style, size, b, t))
        # a product for adults: its 18+ mark has the bottom-left corner, where Treasure puts the column
        page.evaluate("() => { DATA.assets.find(a => a.name === 'Rusk').adult = true; T.render(); }")
        tile.locator(".adult-mark").wait_for()
        for style in ("", "treasure"):
            page.evaluate("s => s ? document.documentElement.dataset.style = s : delete document.documentElement.dataset.style", style)
            b, m = [tile.locator(c).bounding_box() for c in (".badge.upd", ".adult-mark")]
            self.assertTrue(b["x"] + b["width"] <= m["x"] or m["x"] + m["width"] <= b["x"] or b["y"] + b["height"] <= m["y"]
                            or m["y"] + m["height"] <= b["y"], (style or "standard", "Update and 18+ apart", b, m))
        page.evaluate("delete document.documentElement.dataset.style")
        tile.hover()   # (the box shows as the tile is pointed at)
        tile.locator(".tick").click()
        page.wait_for_function("() => document.body.classList.contains('selecting')")
        self.assertEqual(tile.get_attribute("aria-pressed"), "true", "the box chose its tile")
        self.assertEqual(refused, [])
        page.close()

    def test_download_more_of_it(self):
        """Issue #225: a product downloaded with some of its files left out: Download more of it asks again, with
        just the files that aren't on disk, read from its store first."""
        from hoard import tags
        rusk = tags.tag_key("booth", "Rusk")
        started = []
        self.addCleanup(self.srv.jobs.listed.clear)
        self.addCleanup(self.srv.cfg.update, {"file_skip": {}})
        with mock.patch.object(self.srv.jobs, "start", lambda task, stores, **kw: started.append((task, stores, kw)) or "started"), \
                mock.patch.object(server, "save_config"):
            page, refused = self.open(f"{self.srv.entry_url()}")
            page.get_by_text("Rusk").first.wait_for()
            goto(page, f"{self.srv.url}downloads")
            page.locator("#grid .slot", has_text="Rusk").click()
            page.click("#detail [data-act='more']")
            asked = page.locator("#filesDialog[open]")
            asked.get_by_text("Looking at what it contains...").wait_for()
            for _ in range(50):
                if started:
                    break
                page.wait_for_timeout(100)
            self.assertEqual(started, [("list-files", ["booth"], {"keys": [rusk]})])
            self.srv.jobs.listed[rusk] = {"files": ["Rusk (Quest).zip", "Rusk.psd"], "at": time.monotonic(), "read": True}
            self.assertTrue(asked.locator("#filesAll").is_disabled(), "nothing downloads until its whole list is in (#401)")
            asked.get_by_text("Not downloaded yet: 1 layered image and 1 compressed file.").wait_for()
            self.assertTrue(asked.locator("#filesList").is_visible(), "its list, open (#401)")
            asked.locator("#filesList label", has_text="Rusk.psd").locator("input").uncheck()
            self.assertEqual(asked.locator("#filesAll").inner_text(), "Download this one")
            asked.locator("#filesAll").click()
            for _ in range(50):
                if len(started) == 2:
                    break
                page.wait_for_timeout(100)
        self.assertEqual(started[-1][:2], ("download", ["booth"]))
        self.assertEqual(started[-1][2]["keys"], [rusk])
        self.assertEqual(started[-1][2]["chosen"], {rusk: {"shown": ["Rusk (Quest).zip", "Rusk.psd"], "chosen": ["Rusk (Quest).zip"]}})
        self.assertEqual(refused, [])
        page.close()

    def test_quick_refresh_in_stores(self):
        """Issue #300: Stores' Quick refresh starts a quick refresh of every store you use (the start of each library
        and list), as Refresh all stores starts a full one."""
        started = []
        with mock.patch.object(self.srv.jobs, "start", lambda task, stores, **kw: started.append((task, stores, kw)) or "started"):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#storesBtn")
            page.click("#quickRefresh")
            for _ in range(50):
                if started:
                    break
                page.wait_for_timeout(100)
            page.click("#refreshAll")
            for _ in range(50):
                if len(started) == 2:
                    break
                page.wait_for_timeout(100)
        self.assertEqual([t for t, _s, _k in started], ["quick-refresh", "refresh"])
        self.assertIn("booth", started[0][1])
        self.assertEqual(started[0][1], started[1][1], "the same stores")
        # one store's own (issue #331), beside its Refresh
        started.clear()
        with mock.patch.object(self.srv.jobs, "start", lambda task, stores, **kw: started.append((task, stores, kw)) or "started"):
            row = page.locator(".store-row", has=page.locator(".nm", has_text="Booth"))
            self.assertEqual(row.locator(".btns button").all_inner_texts()[:2] if not row.locator("[data-login]").count()
                             else row.locator(".btns button").all_inner_texts()[1:3], ["Refresh", "Quick refresh"])
            row.locator("[data-quick]").click()
            for _ in range(50):
                if started:
                    break
                page.wait_for_timeout(100)
        self.assertEqual([(t, s) for t, s, _k in started], [("quick-refresh", ["booth"])])
        self.assertEqual(refused, [])

    def test_one_name_for_each_action(self):
        """UI-10: Stores says in one line what its buttons do, its download for every store has the name Downloads
        gives it (Download new), and the setup assistant's last step names Sync, the main button."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        menu(page, "#storesBtn")
        self.assertIn("Refresh reads what you own. Quick refresh reads only what's new. Download fetches files.",
                      page.locator("#stores").inner_text())
        self.assertEqual(page.locator("#downloadAll").inner_text(), "Download new")
        self.assertNotIn("Download everything new", page.locator("#stores").inner_text())
        page.keyboard.press("Escape")
        page.evaluate("openSetup().then(() => { SETUP.step = setupSteps().indexOf('done'); renderSetup(); })")
        page.locator("#setupTitle", has_text="Hoard's ready").wait_for()
        said = page.locator("#setupBody").inner_text()
        self.assertIn("choose Sync to read your stores and download what's new", said)
        self.assertNotIn("Download everything new", said)
        self.assertEqual(refused, [])
        page.close()
        page.close()

    def test_building_an_apprise_address(self):
        """Issues #239, #287: Add an address makes a service's Apprise address from its fields and keeps it on its own;
        Settings then lists it by its service and what tells it apart, never its token, and the page is never sent
        one. Each service links its own page in Apprise's documentation (issue #286)."""
        from hoard import alerts, vault
        self.srv.cfg["allow_unprotected_signins"] = True
        self.addCleanup(self.srv.cfg.pop, "allow_unprotected_signins", None)
        self.addCleanup(vault.forget_key, self.srv.cfg, alerts.SECRET)
        secrets = ["AbC-dEf_123", "ABC-def_ghi", "app%20pass", "you:app", "fakeapptoken", "notarealtoken", "AbCdEf123", "abc%2Fd"]
        with mock.patch.object(alerts, "available", lambda: True), mock.patch.object(alerts, "_kept", None), \
                mock.patch.object(alerts, "_described", None), mock.patch.object(server, "save_config"):
            page, refused = self.open(self.srv.entry_url())
            seen = []
            page.on("response", lambda r: seen.append(r) if "/api/" in r.url else None)
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            page.locator("#settingsPanel:not([hidden])").wait_for()
            page.locator("#appriseBuild > summary").click()
            for n, (service, fields, want) in enumerate(APPRISE_BUILT, 1):
                page.select_option("#appriseService", service)
                # issue #286: each service's own page in Apprise's documentation
                doc = page.locator("#appriseFields a")
                slug = "json" if service == "webhook" else service
                self.assertEqual(doc.get_attribute("href"), f"https://appriseit.com/services/{slug}/", service)
                for k, v in fields.items():
                    page.fill(f'[data-apprise-field="{k}"]', v)
                page.click("#appriseAdd")
                page.wait_for_function("n => document.querySelectorAll('#appriseList li').length === n", arg=min(n, len({w for _, _, w in APPRISE_BUILT[:n]})))
                self.assertIn(want, alerts.urls(self.srv.cfg), service)
            self.assertEqual(alerts.urls(self.srv.cfg), [w for _, _, w in APPRISE_BUILT], "each kept, in order")
            listed = page.locator("#appriseList li b").all_inner_texts()
            self.assertEqual(listed[:3], ["Discord", "Telegram", "ntfy"])
            page.select_option("#appriseService", "discord")
            page.fill('[data-apprise-field="hook"]', "https://example.com/not-discord")
            page.click("#appriseAdd")
            self.assertIn("isn't an address yet", page.locator("#appriseBuilt").inner_text())
            page.select_option("#appriseService", "ntfy")   # (a server under a path: Apprise would read it as topics)
            page.fill('[data-apprise-field="topic"]', "my-hoard")
            page.fill('[data-apprise-field="server"]', "https://example.com/ntfy")
            page.click("#appriseAdd")
            self.assertIn("isn't an address yet", page.locator("#appriseBuilt").inner_text())
            text = page.content()
            bodies = " ".join(r.text() for r in seen if r.status == 200 and "json" in (r.headers.get("content-type") or ""))
            for secret in secrets:
                self.assertFalse(secret in text, f"{secret} never on the page")
                self.assertFalse(secret in bodies, f"{secret} never sent to it")
            page.close()
        self.assertEqual(refused, [])

    def test_notifications_through_apprise(self):
        """Issues #230, #287: addresses pasted are kept (and never shown again), each listed on its own with Send a
        test, Change... and Remove; what's sent is ticked."""
        from hoard import alerts, vault
        self.srv.cfg["allow_unprotected_signins"] = True
        self.addCleanup(self.srv.cfg.pop, "allow_unprotected_signins", None)
        self.addCleanup(vault.forget_key, self.srv.cfg, alerts.SECRET)
        self.addCleanup(self.srv.cfg.update, {"apprise_events": []})
        sent = []
        with mock.patch.object(alerts, "available", lambda: True), mock.patch.object(alerts, "_kept", None), \
                mock.patch.object(alerts, "_described", None), mock.patch.object(server, "save_config"), \
                mock.patch.object(alerts, "deliver", lambda addresses, *a, **k: sent.append(addresses)):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            page.locator("#settingsPanel:not([hidden])").wait_for()
            self.assertEqual(page.locator("#appriseKept").inner_text(), "No addresses yet, so nothing is sent.")
            self.assertTrue(page.locator("#appriseTest").is_disabled())
            page.locator("#appriseBuild > summary").click()
            page.locator(".apprise-paste > summary").click()
            page.fill("#setApprise", "json://example.com/hook?token=SECRET1\nntfys://ntfy.example/hoard")
            page.click("#appriseSave")
            page.locator("#appriseKept", has_text="2 addresses are kept").wait_for()
            self.assertEqual(page.input_value("#setApprise"), "", "never shown again")
            self.assertEqual(alerts.urls(self.srv.cfg), ["json://example.com/hook?token=SECRET1", "ntfys://ntfy.example/hoard"])
            rows = page.locator("#appriseList li")
            self.assertEqual([" ".join(t.split()) for t in rows.locator("b").all_inner_texts()], ["Webhook", "ntfy"])
            self.assertEqual(rows.nth(0).locator(".muted").inner_text(), "example.com")
            self.assertFalse("SECRET1" in page.content(), "its token never on the page")
            # one tested on its own, one changed, one removed
            rows.nth(1).locator("[data-apprise-do=test]").click()
            page.locator(".toast", has_text="Sent. Check that it arrived.").wait_for()
            self.assertEqual(sent, [["ntfys://ntfy.example/hoard"]])
            rows.nth(0).locator("[data-apprise-do=replace]").click()
            self.assertIn("A new address for Webhook (example.com)", page.locator("#appriseReplacing").inner_text())
            self.assertEqual(page.locator("#appriseAdd").inner_text(), "Put it in its place")
            page.select_option("#appriseService", "ntfy")
            page.fill('[data-apprise-field="topic"]', "hoard-two")
            page.click("#appriseAdd")
            page.locator(".toast", has_text="Changed.").wait_for()
            self.assertEqual(alerts.urls(self.srv.cfg), ["ntfy://hoard-two", "ntfys://ntfy.example/hoard"], "in its place")
            self.assertEqual(page.locator("#appriseAdd").inner_text(), "Add it")
            with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST"):
                page.check("[data-apprise-event='tasks']")
            self.assertEqual(self.srv.cfg["apprise_events"], ["tasks"])
            page.reload()
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            page.locator("#appriseKept", has_text="2 addresses are kept").wait_for()   # (Settings, filled in)
            self.assertTrue(page.is_checked("[data-apprise-event='tasks']"), "kept")
            page.locator("#appriseList li", has_text="hoard-two").locator("[data-apprise-do=remove]").count()
            page.locator("#appriseList li").first.locator("[data-apprise-do=remove]").click()
            page.locator("#askDialog .primary").click()
            page.locator("#appriseKept", has_text="1 address is kept").wait_for()
            self.assertEqual(alerts.urls(self.srv.cfg), ["ntfys://ntfy.example/hoard"])
            self.assertEqual(page.evaluate("api('/api/apprise', { method: 'POST', headers: { 'Content-Type': 'application/json' }, "
                                           "body: JSON.stringify({ urls: '' }) }).then(r => r.status)"), 400)
            page.click("#appriseForget")
            page.locator("#askDialog .primary").click()
            page.locator("#appriseKept", has_text="No addresses yet").wait_for()
        self.assertEqual(refused, [])
        page.close()

    def test_notifications_on_this_device(self):
        """Issue #457: Settings' Notifications on this device (ui/DeviceAlerts.svelte): in Hoard's app, each kind of news
        ticked on its own and saved at once, with samples to show; in a browser, where they come from; Counts only
        either way. Send a sample to Apprise's addresses is beside Send a test."""
        from hoard import alerts
        self.addCleanup(self.srv.cfg.update, {"device_events": None, "notify_counts_only": False, "notify_found": True})
        self.addCleanup(setattr, self.srv, "can_notify", False)
        asked = []
        with mock.patch.object(server, "save_config"), mock.patch.object(alerts, "deliver", lambda *a, **k: None), \
                mock.patch("hoard.notify.show", lambda text, title="Hoard", answer=False: asked.append((title, text)) or True):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            box = page.locator("#deviceAlerts")
            box.get_by_text("Your system's own notifications come from Hoard's app").wait_for()
            self.assertEqual(box.locator("[data-device-event]").count(), 0, "a browser: nothing to tick here")
            with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST"):
                page.check("#notifyCountsOnly")
            self.assertIs(self.srv.cfg["notify_counts_only"], True)
            page.close()
            self.srv.can_notify = True
            page, refused2 = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            box = page.locator("#deviceAlerts")
            box.locator("[data-device-event]").first.wait_for()
            self.assertEqual([box.locator("[data-device-event]").nth(i).get_attribute("data-device-event") for i in range(6)],
                             ["new", "updates", "prices", "tasks", "routine", "other"])
            self.assertEqual([box.locator("[data-device-event]").nth(i).is_checked() for i in range(6)],
                             [True, True, False, False, False, False], "as before: the routine check's finds")
            self.assertTrue(page.is_checked("#notifyCountsOnly"), "kept")
            with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST"):
                box.locator("[data-device-event='tasks']").check()
            self.assertEqual(self.srv.cfg["device_events"], ["new", "updates", "tasks"])
            with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST"):
                box.locator("[data-device-event='new']").uncheck()
            self.assertEqual(self.srv.cfg["device_events"], ["updates", "tasks"])
            box.locator("[data-device-test='partial']").click()
            page.locator(".toast", has_text="Shown. Check that it appeared.").wait_for()
            self.assertEqual(asked, [("Test: Download partly done", "3 new, 1 updated, 1 couldn't be downloaded. "
                                      "Open Tasks in Hoard to try again what couldn't be downloaded.")])
            self.assertTrue(page.locator("[data-apprise-sample]").first.is_hidden(), "no address: no sample to send")
        self.assertEqual(refused + refused2, [])
        page.close()

    def test_notifications_off_in_windows(self):
        """Windows takes a notification and shows nothing while its Notifications are off, for every app: Settings says so,
        with a button to where they're turned on, and so does a sample, not "Shown". Once they're on, it's gone."""
        self.addCleanup(setattr, self.srv, "can_notify", False)
        off, sent, opened = [True], [], []
        with mock.patch("hoard.notify.blocked", lambda: off[0]), \
                mock.patch("hoard.notify.show", lambda text, title="Hoard", answer=False: sent.append(title) or len(sent) > 1), \
                mock.patch("hoard.notify.open_system", lambda: opened.append(1) or True):
            self.srv.can_notify = True
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            box = page.locator("#deviceAlerts")
            box.get_by_text("Notifications are off in Windows").wait_for()
            box.locator("[data-device-test='prices']").click()
            page.locator(".toast", has_text="Notifications are off in Windows").wait_for()
            self.assertEqual(sent, [], "none sent that wouldn't show")
            with page.expect_response(lambda r: r.url.endswith("/api/notify/system")):
                box.locator("[data-device-system]").click()
            self.assertEqual(opened, [1])
            off[0] = False
            box.locator("[data-device-test='prices']").click()
            page.locator(".toast", has_text="Your system didn't take the notification").wait_for()   # (refused this once)
            box.get_by_text("Notifications are off in Windows").wait_for(state="detached")
            box.locator("[data-device-test='prices']").click()
            page.locator(".toast", has_text="Shown. Check that it appeared.").wait_for()
        self.assertEqual(refused, [])
        page.close()

    def test_when_the_news_comes(self):
        """Issue #457: Settings' When the news comes (ui/NotifyWhen.svelte): this device and each address, right away,
        in the daily digest or not at all, each saved at once; the digest's time, once one has it; and which of the
        wishlists' price drops are news."""
        from hoard import alerts
        hook = "json://example.com/hook"
        self.addCleanup(self.srv.cfg.update, {"notify_delivery": {}, "notify_digest_at": "09:00", "price_rule": "any", "price_min_pct": 10})
        self.addCleanup(setattr, self.srv, "can_notify", False)
        saved = lambda: page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST")  # noqa: E731
        kept = [alerts.describe(hook)]   # (an address kept, as Settings knows it: no keyring needed)
        with mock.patch.object(server, "save_config"), mock.patch.object(alerts, "available", lambda: True), \
                mock.patch.object(alerts, "described", lambda cfg: kept):
            self.srv.can_notify = True
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            box = page.locator("#notifyWhen")
            box.locator("[data-notify-when]").first.wait_for()
            hook_id = alerts.address_id(hook)
            self.assertEqual(box.locator("[data-notify-when]").evaluate_all("s => s.map(x => [x.dataset.notifyWhen, x.value])"),
                             [["device", "immediate"], [hook_id, "immediate"]], "this device, then each address")
            self.assertEqual(box.locator("#notifyDigestAt").count(), 0, "none has the digest: no time to choose")
            with saved():
                box.locator(f"[data-notify-when='{hook_id}']").select_option("digest")
            self.assertEqual(self.srv.cfg["notify_delivery"], {"device": "immediate", hook_id: "digest"})
            box.get_by_text("Nothing is waiting for it.").wait_for()
            with saved():
                box.locator("#notifyDigestAt").fill("18:30")
            self.assertEqual(self.srv.cfg["notify_digest_at"], "18:30")
            with saved():
                box.locator("input[name=priceRule][value=target]").check()
            self.assertEqual(self.srv.cfg["price_rule"], "target")
            with saved():
                box.locator("#priceMinPct").fill("25")
                box.locator("#priceMinPct").press("Tab")
            self.assertEqual((self.srv.cfg["price_rule"], self.srv.cfg["price_min_pct"]), ("min", 25), "a share typed: that rule")
            self.assertTrue(box.locator("input[name=priceRule][value=min]").is_checked())
            page.evaluate("drawNotifyWhen()")   # (drawn again, as Settings is each time it opens: from what's kept)
            self.assertEqual(box.locator(f"[data-notify-when='{hook_id}']").input_value(), "digest")
            self.assertEqual((box.locator("#notifyDigestAt").input_value(), box.locator("#priceMinPct").input_value()), ("18:30", "25"))
            self.assertTrue(box.locator("input[name=priceRule][value=min]").is_checked())
        self.assertEqual(refused, [])
        page.close()

    def test_each_view_has_its_icon(self):
        """Issue #448: the filters' views (Library, Archive...; Downloads, Asset updates, Disk space...) were words only:
        each has its icon before it, from Hoard's own set, on both pages, and is chosen as before."""
        page, refused = self.open(self.srv.entry_url())
        page.locator("#grid .slot").first.wait_for()
        views = lambda: page.locator("#views [data-view]").evaluate_all(  # noqa: E731
            "bs => bs.map(b => [b.dataset.view, !!b.querySelector('.vi svg'), b.getAttribute('aria-checked')])")
        self.assertTrue(views() and all(icon for _, icon, _ in views()), views())
        self.assertEqual([v for v, _, on in views() if on == "true"], ["library"])
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_function("() => APP.active === 'downloads' && document.querySelector('#views [data-view=downloads]')")
        got = views()
        self.assertIn("updates", [v for v, _, _ in got])
        self.assertTrue(all(icon for _, icon, _ in got), got)
        page.click('#views [data-view="updates"]')
        page.wait_for_function("() => document.querySelector('#views [data-view=updates]').getAttribute('aria-checked') === 'true'")
        self.assertEqual(refused, [])
        page.close()

    def test_acknowledgements(self):
        """Issue #227: Settings lists everything Hoard uses or ships, with its license, and shows a license's text."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        menu(page, "#settingsBtn")
        page.locator("#settingsPanel:not([hidden])").wait_for()
        page.click("#acks summary")
        page.locator("#acksList li", has_text="Apprise").wait_for()
        self.assertIn("BSD-2-Clause", page.locator("#acksList li", has_text="Apprise").inner_text())
        self.assertGreater(page.locator("#acksList li").count(), 40)
        self.assertEqual(page.locator("#acksList h4").first.inner_text(), "What Hoard runs on")
        # issue #438: the tools Hoard works with, each with what Hoard does with it (none of them is in Hoard)
        kono = page.locator("#acksList li", has_text="KonoAsset")
        self.assertIn("Hoard can bring in its library", kono.inner_text())
        self.assertEqual(kono.locator("a").get_attribute("href"), "https://github.com/siloneco/KonoAsset")
        self.assertEqual(page.locator("#acksList li", has_text="BB's Library Manager").locator("a").get_attribute("href"),
                         "https://github.com/BunBnnuy/BBLM")
        self.assertEqual(kono.get_by_role("button", name="License").count(), 0)
        page.locator("#acksList li", has_text="Zen Maru Gothic").get_by_role("button", name="License").click()
        dialog = page.locator("dialog.hd[open]")
        dialog.locator(".ack-text").wait_for()
        self.assertIn("SIL OPEN FONT LICENSE", dialog.locator(".ack-text").inner_text().upper())
        dialog.locator("footer button", has_text="Close").click()   # (the one under it; the close button at its top does the same)
        self.assertEqual(refused, [])
        page.close()

    def test_what_the_check_found(self):
        """Issue #231: what the check of the downloads found, each file with what can be done about it, from the
        Downloads page's summary (it said "Which files is in Tasks")."""
        from hoard import downloader
        where = downloader.integrity_file()
        self.addCleanup(storage.remove, where, missing_ok=True)
        root = str(self.srv.cfg["root"])
        where.parent.mkdir(parents=True, exist_ok=True)
        storage.write_document(where, json.dumps({"checked": "2026-10-28T10:00:00+00:00", "products": 1, "files": 1, "fine": 0,
                                     "changed": ["Rusk (Booth): rusk.zip"], "missing": ["Rusk (Booth): rusk.psd"], "data_changed": [], "complete": True,
                                     "problems": [{"kind": "changed", "base": root, "store": "booth", "folder": "Kitsu Studio/Rusk",
                                                   "path": "rusk.zip", "name": "Rusk"},
                                                  {"kind": "missing", "base": root, "store": "booth", "folder": "Kitsu Studio/Rusk",
                                                   "path": "rusk.psd", "name": "Rusk"}]}))
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        goto(page, f"{self.srv.url}downloads")
        page.locator("#integrity [data-check-open]").click()
        dialog = page.locator("#checkDialog")
        dialog.wait_for()
        gone = dialog.locator(".check-list li", has_text="rusk.psd")
        self.assertEqual(gone.locator("button").all_inner_texts(), ["Download again", "Forget it"],
                         "missing: nothing there to show in its folder (issue #259)")
        row = dialog.locator(".check-list li", has_text="rusk.zip")
        self.assertIn("Changed after Hoard downloaded it", row.inner_text())
        self.assertEqual(row.locator("button").all_inner_texts(), ["Download again", "Keep it as it is", "Show in folder"])
        self.assertIn("Rusk", dialog.locator(".check-list h3").inner_text())
        row.get_by_role("button", name="Keep it as it is").click()
        dialog.locator(".check-list li", has_text="rusk.zip").wait_for(state="detached")
        gone.get_by_role("button", name="Forget it").click()
        page.locator("#askDialog .primary").click()
        dialog.get_by_text("Nothing left to deal with.").wait_for()
        self.assertEqual(downloader.last_integrity()["changed"], [])
        dialog.locator("[data-check-close]").click()
        self.assertEqual(refused, [])
        page.close()

    def test_store_health_links_only_include_safe_categories(self):
        from hoard.stores import health
        from hoard.paths import data_dir
        self.addCleanup(storage.remove, data_dir() / "store-health.json", missing_ok=True)
        health.record("booth", "library")
        health.record("booth", "library", "layout")
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        page.evaluate("openStores(true)")
        report = page.locator(".store-health a", has_text="Report a problem")
        report.wait_for()
        self.assertIn("Failure%3A+layout", report.get_attribute("href"))
        self.assertNotIn("Rusk", report.get_attribute("href"))
        self.assertIn("Last read successfully", page.locator("#storeRows").inner_text())
        self.assertEqual(refused, [])
        page.close()

    def test_background_reader_controls_in_tasks(self):
        self.srv.scheduler.add("package-reader", "Reading packages", lambda context: None, delay=3600)
        self.srv.scheduler.action("package-reader", "pause")
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        page.evaluate("openTasks(true)")
        row = page.locator('.background-task[data-background-id="package-reader"]')
        row.get_by_role("button", name="Resume", exact=True).click()
        row.get_by_role("button", name="Pause", exact=True).click()
        row.get_by_role("button", name="Resume", exact=True).wait_for()
        self.assertEqual(refused, [])
        page.close()

    def test_downloaded_or_not_yet(self):
        """Issue #17: in the Library, what's on disk is marked on its card and in its label, and Downloaded / Not
        downloaded yet filter the library, with counts, kept in the address like the other filters."""
        with self.srv.lib.lock:
            before = list(self.srv.lib.data["items"])
            self.srv.lib.data["items"] = before + [library.item("gumroad", "zz", name="Mochi", creator="Kitsu Studio")]
        self.addCleanup(lambda: self.srv.lib.data.update(items=before))
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Mochi").first.wait_for()
        rusk, mochi = page.locator(".slot", has_text="Rusk"), page.locator(".slot", has_text="Mochi")
        self.assertEqual(rusk.locator(".ondisk-mark").count(), 1)
        self.assertEqual(mochi.locator(".ondisk-mark").count(), 0)
        self.assertIn(", downloaded", rusk.get_attribute("aria-label"))
        self.assertNotIn("downloaded", mochi.get_attribute("aria-label"))
        self.assertEqual(page.locator("#disk [data-disk]").all_inner_texts(), ["Downloaded1", "Not downloaded yet1"])

        page.click("#disk [data-disk='no']")
        self.assertEqual(page.locator("#grid .slot .nm-t").all_inner_texts(), ["Mochi"])
        self.assertEqual(page.locator("#disk [data-disk='no']").get_attribute("aria-pressed"), "true")
        self.assertIn("Not downloaded yet", page.locator("#status").inner_text())
        self.assertIn("downloaded=no", page.url)
        page.reload()
        page.get_by_text("Mochi").first.wait_for()
        self.assertEqual(page.locator("#grid .slot .nm-t").all_inner_texts(), ["Mochi"], "kept in the address")
        page.click("#disk [data-disk='yes']")
        self.assertEqual(page.locator("#grid .slot .nm-t").all_inner_texts(), ["Rusk"])
        page.click("#status [data-clear='disk']")
        self.assertEqual(sorted(page.locator("#grid .slot .nm-t").all_inner_texts()), ["Mochi", "Rusk"])
        self.assertEqual(refused, [])

    def test_the_downloads_page_has_the_update_setting(self):
        """Issue #28: Check for updates is in the Downloads page's Settings too, and saving it there keeps it."""
        from playwright.sync_api import expect
        self.addCleanup(self.srv.cfg.update, check_for_updates=bool(self.srv.cfg.get("check_for_updates")))
        self.srv.cfg["check_for_updates"] = False
        with mock.patch.object(server, "save_config"):   # the test never writes your settings
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            goto(page, f"{self.srv.url}downloads")
            page.get_by_text("Rusk").first.wait_for()
            menu(page, "#settingsBtn")
            page.locator("#setUpdates").wait_for()
            page.get_by_text("You have Hoard").wait_for()   # its status, as on the Library page
            expect(page.locator("#setUpdates")).not_to_be_checked()
            page.locator("#setUpdates").check()
            page.locator("#settingsPanel .win-extra", has_text="Saved").wait_for()   # saved as it's changed
            self.assertTrue(self.srv.cfg["check_for_updates"])
            self.assertEqual(refused, [])
            page.close()

    def test_a_link_to_setup_opens_it(self):
        """Downloads' "Set up Hoard again" goes to /#setup: the Library rewrote the address before reading it."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        self.assertTrue(page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--local').trim()"),
                        "the Library has Local's colour too (custom colours started it grey)")
        goto(page, f"{self.srv.url}#setup")
        page.reload()
        page.locator("#setup").wait_for(state="visible")
        page.close()

    def test_the_store_tabs_count_the_view_youre_in(self):
        """The store tabs went to 0 for good: drawn only as the library loaded, a load while another view was showing
        (a routine check finishing, say) left them counting that view after you came back to the Library."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        count = "() => document.querySelector('#storeSeg [data-store=\"\"] .n').textContent"
        self.assertEqual(page.evaluate(count), "1")
        page.evaluate("async () => { state.view = 'removed'; render(); await load(); }")   # a load in another view
        self.assertEqual(page.evaluate(count), "0", "Removed has nothing in it")
        page.evaluate("() => showView('library')")
        page.wait_for_function(count + " === '1'")
        page.close()

    def test_downloads_shows_only_stores_with_something(self):
        """Downloads' store tabs: only stores with something in the view you're in, and the one you chose."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Rusk").first.wait_for()
        shown = "() => [...document.querySelectorAll('#storeSeg [data-store]')].filter(b => !b.hidden).map(b => b.dataset.store)"
        self.assertEqual(page.evaluate(shown), ["", "Booth", "Sets"], "Everything, the one store with a download, and Sets")
        page.click("nav.apptabs a[href='/downloads#store=Local']")   # Local, with nothing in it yet
        page.wait_for_function(shown + ".includes('Local')")
        self.assertEqual(page.evaluate(shown), ["", "Booth", "Local", "Sets"])
        counts = "() => [...document.querySelectorAll('#storeSeg [data-store]')].filter(b => !b.hidden).map(b => b.querySelector('.n').textContent)"
        self.assertEqual(page.evaluate(counts), ["1", "1", "0", "0"], "counted, as the Library's tabs are (Sets: how many sets)")
        page.close()

    def test_downloads_unlocks_hidden_with_the_pin(self):
        """Downloads' Hidden tab asks for the PIN itself, as the Library's does, and can lock again."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Rusk").first.wait_for()
        post = "([u, b]) => apiPost(u, b).then(r => r.ok)"
        key = page.evaluate("DATA.assets[0].tag_key")
        try:
            self.assertTrue(page.evaluate(post, ["/api/pin", {"pin": "4821"}]))
            self.assertTrue(page.evaluate(post, ["/api/marks", {"keys": [key], "kind": "hidden", "on": True}]))
            page.evaluate("load()")
            page.wait_for_function("() => !document.querySelector('.slot')")
            page.click('#views [data-view="hidden"]')
            page.wait_for_function("() => document.querySelector('#pinDialog').open")
            page.fill("#pinInput", "0000")
            page.click("#pinOk")
            page.wait_for_function("() => document.querySelector('#pinNote').textContent !== ''")
            self.assertTrue(page.evaluate("document.querySelector('#pinDialog').open"), "a wrong PIN keeps it locked")
            page.fill("#pinInput", "4821")
            page.click("#pinOk")
            page.get_by_text("Rusk").first.wait_for()
            self.assertFalse(page.evaluate("document.querySelector('#pinDialog').open"))
            self.assertEqual(page.evaluate("state.view"), "hidden")
            page.click('#viewBar [data-privacy="lock"]')
            page.wait_for_function("() => state.view === 'downloads' && !DATA.privacy.unlocked")
        finally:   # as it was: nothing hidden, no PIN
            page.evaluate(post, ["/api/unlock", {"pin": "4821"}])
            page.evaluate(post, ["/api/marks", {"keys": [key], "kind": "hidden", "on": False}])
            page.evaluate(post, ["/api/hidden/forget", {"confirm": True}])
            page.close()

    def test_hidden_locks_itself_again_when_left_alone(self):
        """Issue #248: using the page keeps Hidden unlocked (a key or a click tells Hoard, a minute apart at most);
        left alone, it locks itself again and the page shows it locked, its details closed, in both pages."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        post = "([u, b]) => apiPost(u, b).then(r => r.ok)"
        key = page.evaluate("DATA.items[0].tag_key")
        touches = []
        page.on("request", lambda r: touches.append(r.post_data_json) if r.url.endswith("/api/unlock/touch") else None)
        # (a second and a half left: the page's look at the time finds it still open, then locked)
        run_out = lambda: [self.srv.unlocks.__setitem__(t, time.time() + 1.5) for t in list(self.srv.unlocks)]
        try:
            self.assertTrue(page.evaluate(post, ["/api/pin", {"pin": "4821"}]))
            self.assertTrue(page.evaluate(post, ["/api/marks", {"keys": [key], "kind": "hidden", "on": True}]))
            self.assertTrue(page.evaluate(post, ["/api/unlock", {"pin": "4821"}]))
            page.evaluate("load().then(() => showView('hidden'))")
            page.wait_for_function("() => state.view === 'hidden' && DATA.privacy.unlocked && byKey.size === 1")
            page.evaluate("showDetail(DATA.items[0])")
            page.keyboard.press("Shift")
            page.mouse.wheel(0, 10)
            page.wait_for_function("() => lastTouch > 0")
            page.wait_for_timeout(300)
            self.assertEqual(touches, [{"used": True}], "using the page tells Hoard, once a minute at most")
            run_out()
            page.evaluate("load()")
            held = []   # (a slow answer: it's out of view, and said, before the library is read again)
            page.route("**/api/library*", lambda route: held.append(route))
            page.wait_for_function("() => state.view === 'library' && !DATA.privacy.unlocked", timeout=10000)
            self.assertIn("locked again", page.locator("#toast").text_content())
            page.unroute("**/api/library*")   # (which lets what it held go on)
            page.wait_for_function("() => DATA.items.length === 0")
            self.assertIsNone(page.evaluate("openKey"), "the hidden item's details close")
            self.assertEqual(page.evaluate("$('#detail').innerHTML"), "")
            self.assertEqual(touches[-1], {"used": False}, "the page only asked how long was left")
            # Downloads, the same
            self.assertTrue(page.evaluate(post, ["/api/unlock", {"pin": "4821"}]))
            page.click("nav.apptabs a[href='/downloads']")
            page.wait_for_url("**/downloads**")
            page.wait_for_function("() => (DATA.privacy || {}).unlocked")   # (Rusk, hidden, is only in Hidden)
            page.evaluate("showView('hidden')")
            page.wait_for_function("() => state.view === 'hidden' && DATA.assets.some(a => a.mark === 'hidden')")
            run_out()
            page.evaluate("load()")
            page.wait_for_function("() => state.view === 'downloads' && !DATA.privacy.unlocked", timeout=10000)
            self.assertEqual(page.evaluate("DATA.assets.filter(a => a.mark === 'hidden').length"), 0)
        finally:   # as it was: nothing hidden, no PIN
            page.evaluate(post, ["/api/unlock", {"pin": "4821"}])
            page.evaluate(post, ["/api/marks", {"keys": [key], "kind": "hidden", "on": False}])
            page.evaluate(post, ["/api/hidden/forget", {"confirm": True}])
            page.close()

    def test_a_gift_is_wrapped_until_its_opened(self):
        """Issue #263: a gift is wrapped in its store's colours until you first open it; then the paper comes off, and
        it's remembered (Hoard's config, by its key: never its name)."""
        from unittest import mock
        item = self.srv.lib.data["items"][0]
        item["gift"], item["gift_from"] = True, "Puzzle Cat"
        self.addCleanup(item.update, gift=False)
        self.addCleanup(item.pop, "gift_from", None)
        self.addCleanup(lambda: self.srv.cfg.get("ui", {}).pop("unwrapped", None))
        with mock.patch.object(server, "save_config"):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            tile = page.locator(".slot", has_text="Rusk")
            self.assertIn("wrapped", tile.get_attribute("class"))
            self.assertIn("a gift, not opened yet", tile.get_attribute("aria-label"))
            paper = tile.locator(".art").evaluate("e => getComputedStyle(e, '::before').backgroundImage")
            self.assertIn("repeating-linear-gradient", paper)
            tile.click()
            page.locator("#detail.open").wait_for()
            self.assertIn("a gift from Puzzle Cat", page.locator("#detail").inner_text(), "issue #276: who sent it")
            self.assertNotIn(" wrapped", tile.get_attribute("class"))
            page.evaluate("uiFlush()")
            page.wait_for_function("() => !uiPending")
            page.wait_for_timeout(300)
            self.assertEqual(self.srv.cfg["ui"]["unwrapped"], ["booth:111"])
            page.reload()
            page.get_by_text("Rusk").first.wait_for()
            self.assertNotIn("wrapped", page.locator(".slot", has_text="Rusk").get_attribute("class"), "remembered")
            page.close()
        self.assertEqual(server.ui_settings({"ui": {"unwrapped": ["booth:111", "Rusk the fox", 3, "gumroad:ab-c"]}})["unwrapped"],
                         ["booth:111", "gumroad:ab-c"], "keys only")

    def test_every_dropdown_in_the_themes_colours(self):
        """Issues #241, #243: every dropdown, on both pages, in each place the app makes one (Projects', Settings', a
        set's, a product's type, the dialogs'), is drawn in the theme's colours with Sort's arrow and room for
        it, never the system's grey; and its open list is in the theme's colours too."""
        places = ['<div class="projects"><div class="pj-field"><select><option>2022</option></select></div></div>',
                  '<div class="projects"><div class="proj"><div class="row"><select data-proj-style><option>A</option></select></div></div></div>',
                  '<div class="settings"><div class="field"><select><option>English</option></select></div></div>',
                  '<div class="tagadd"><select><option>Add it to a set</option></select></div>',
                  '<div class="typepick"><select><option>Avatar</option></select></div>',
                  '<div class="wish-price"><select><option>USD</option></select></div>',
                  '<dialog class="ask" open><select><option>One</option></select></dialog>',
                  '<div class="movefield"><select><option>D:</option></select></div>',
                  '<div class="bulkmove"><select><option>D:</option></select></div>',
                  '<div class="dupes"><select><option>Booth</option></select></div>',
                  '<select><option>Anywhere else</option></select>']
        check = """places => places.map(html => {
          const box = document.createElement('div'); box.innerHTML = html; document.body.append(box);
          const s = box.querySelector('select'), c = getComputedStyle(s), o = getComputedStyle(s.options[0]);
          const token = n => { const p = document.createElement('i'); p.style.color = `var(--${n})`; document.body.append(p);
                               const v = getComputedStyle(p).color; p.remove(); return v; };
          const ground = ['cave', 'ledge', 'stone'].map(token);
          const said = [c.appearance, c.backgroundImage.includes('gradient'), parseFloat(c.paddingRight) >= 24,
                        ground.includes(c.backgroundColor), c.color === token('bone'), o.backgroundColor === token('stone'),
                        o.color === token('bone')];
          box.remove();
          return said;
        })"""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        for where in ("library", "downloads"):
            if where == "downloads":
                page.click("nav.apptabs a[href='/downloads']")
                page.wait_for_url("**/downloads**")
                page.locator("#sort").wait_for(state="attached")
            for scheme in ("dark", "light"):
                page.emulate_media(color_scheme=scheme)
                for html, said in zip(places, page.evaluate(check, places)):
                    self.assertEqual(said, ["none", True, True, True, True, True, True], f"{where}, {scheme}: {html}")
        page.close()

    def test_the_store_link_the_web_views_menu_and_konoasset_in_settings(self):
        """Issue #345: a product's details, on both pages, open its store page and copy its link. Issue #344: in
        Hoard's own window a right-click that isn't Hoard's own does nothing (the web view's Back, Save as and Print
        had come up), but in a box you type in; in your browser, its menu is yours. Issue #340: Bring in from
        KonoAsset... is in Settings (only there: not in the Menu). Issue #341: a suggested tag, chosen, reads as a chosen one."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        asked = """sel => { const e = new MouseEvent('contextmenu', { bubbles: true, cancelable: true });
          document.querySelector(sel).dispatchEvent(e); return e.defaultPrevented; }"""
        self.assertFalse(page.evaluate(asked, "body"), "in a browser, the browser's own menu")
        page.evaluate("DATA.can_quit = true")
        self.assertTrue(page.evaluate(asked, "body"), "in Hoard's window, nothing")
        self.assertTrue(page.evaluate(asked, "#grid"), "nor between the tiles")
        self.assertFalse(page.evaluate(asked, "#q"), "a box you type in keeps cut, copy and paste")
        page.evaluate("DATA.can_quit = false")
        colours = page.evaluate("""() => { const box = document.querySelector('#filters') || document.body, made = [];
          for (const cls of ['chip', 'chip sugg']) { const b = document.createElement('button'); b.className = cls;
            b.setAttribute('aria-pressed', 'true'); b.textContent = 'x'; box.appendChild(b); made.push(b); }
          const got = made.map(b => getComputedStyle(b).color); made.forEach(b => b.remove()); return got; }""")
        self.assertEqual(colours[0], colours[1], "a suggested tag that's chosen, in a chosen tag's ink")
        for path in ("", "downloads"):
            if path:
                page.click("nav.apptabs a[href='/downloads']")
                page.wait_for_url("**/downloads**")
            page.locator("#grid .slot", has_text="Rusk").first.click()
            page.locator("#detail.open .d-store").wait_for()
            link = page.locator("#detail [data-store-link]")
            if not path:   # (this library's Rusk has no store page to its name: nothing to copy; one with a page has it)
                self.assertEqual(link.count(), 0)
                # a purchase's own link (a Gumroad one is its download page, which opens its files) is never copied
                page.evaluate("""() => { const a = DATA.items.find(i => i.name === 'Rusk'); a.url = 'https://app.gumroad.com/d/0123abcd'; showDetail(a); }""")
                self.assertEqual(link.count(), 0, "only its public page, as Hoard checked it")
                page.evaluate("""() => { const a = DATA.items.find(i => i.name === 'Rusk'); a.url = a.public = 'https://booth.pm/ja/items/111'; showDetail(a); }""")
            link.wait_for()
            self.assertEqual(link.inner_text(), "Copy store link")
            self.assertEqual(link.get_attribute("data-store-link"), "https://booth.pm/ja/items/111")
            if path:   # (the Library's own buttons open the store's pages)
                self.assertEqual(page.locator("#detail .d-store a").get_attribute("href"), "https://booth.pm/ja/items/111")
            page.keyboard.press("Escape")
        menu(page, "#settingsBtn")
        page.locator("#settingsPanel [data-konoasset]").click()
        page.locator("dialog[open]", has_text="KonoAsset's data folder").wait_for()
        self.assertEqual(refused, [])
        page.close()

    def test_add_a_folder_leaves_room_beside_it(self):
        """In Hoard's window (a folder picker), Add a folder... sits beside the path box and Add, all in the panel:
        a gold button in a row of fields isn't the full width of the panel."""
        for path in ("", "downloads"):
            page, refused = self.open(self.srv.entry_url())
            page.get_by_text("Rusk").first.wait_for()
            if path:
                page.click("nav.apptabs a[href='/downloads']")
                page.wait_for_url("**/downloads**")
                page.get_by_text("Rusk").first.wait_for()
            page.evaluate("DATA.can_pick = true; syncBrowse()")
            menu(page, "#settingsBtn")
            page.locator("#libAdd").wait_for()
            box = lambda sel: page.locator(sel).bounding_box()
            panel, pick, field, add = box("#settingsPanel"), box("#libPick"), box("#libPath"), box("#libAdd")
            self.assertLess(pick["width"], panel["width"] / 2, path or "library")
            self.assertGreater(field["width"], 100, path or "library")
            self.assertLessEqual(add["x"] + add["width"], panel["x"] + panel["width"], path or "library")
            page.close()

    def test_each_page_ends_its_header_with_its_one_thing_to_press(self):
        """The gold button is the last in the header, as the one thing to press: Sync in the Library, and Download new
        in Downloads, which has no Sync (issue #216). Tags, Stores or Rescan, and Settings are in the Menu (#219);
        Bring in from KonoAsset... (#305) is in Settings, not the Menu. Make an asset manifest... is in the Menu on both."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        shown = "() => [...document.querySelectorAll('header .tools button')].filter(b => b.offsetParent).map(b => b.id)"
        self.assertEqual(page.evaluate(shown), ["menuBtn", "syncBtn"])
        page.click("#menuBtn")
        self.assertEqual(page.locator("#barMenu > button:visible").all_inner_texts(),
                         ["Tags", "Stores", "Make an asset manifest…", "Settings", "Take the tour"])
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Rusk").first.wait_for()
        self.assertEqual(page.evaluate(shown), ["menuBtn", "downloadNew"])
        self.assertTrue(page.locator("#syncBtn").is_hidden())
        page.click("#menuBtn")
        self.assertEqual(page.locator("#barMenu > button:visible").all_inner_texts(),
                         ["Tags", "Stores", "Rescan", "Make an asset manifest…", "Settings", "Take the tour"])
        page.close()

    def test_search_prefixes_in_downloads(self):
        """Issue #220 in Downloads: type: is a kind of file there too, and store: and by: filter as in the Library."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Rusk").first.wait_for()
        q = page.locator("#q")
        q.fill("type:")
        page.locator("#qMenu .qopt", has_text=".zip").wait_for()
        for text, count in (("type:zip", 1), ("type:unitypackage", 0), ("store:booth by:kitsu", 1), ("store:gumroad", 0)):
            with self.subTest(text):
                q.fill(text)
                page.wait_for_function(f"() => document.querySelectorAll('#grid .slot').length === {count}")
        page.close()

    def test_a_link_to_a_download_opens_its_details(self):
        """Projects link to a download as /downloads#open=N: on the page already, that opens its details too."""
        page, refused = self.open(self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Rusk").first.wait_for()
        n = page.evaluate("DATA.assets[0].id")
        page.evaluate(f"location.hash = 'open={n}'")
        page.wait_for_function("document.querySelector('#detail').classList.contains('open')")
        page.close()

    def test_a_used_link_doesnt_work_again(self):
        link = self.srv.entry_url()
        first, _ = self.open(link)
        first.get_by_text("Rusk").first.wait_for()
        first.close()
        again, _ = self.open(link)
        again.get_by_text(NEEDS_KEY).wait_for()
        again.close()


@needs("playwright")
class DiskSpace(IsolatedTestCase):
    """Downloads, Disk space: the biggest downloads first, the same file kept twice (from the integrity check's
    fingerprints), what no Unity project uses, and Select to archive or delete several."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        big = b"\x00" * (2 * 1024 * 1024)
        items = []
        for store, key, name, files in (("Booth", "1", "Rusk", {"rusk.unitypackage": big}),
                                         ("Gumroad", "g", "Rusk Bundle", {"bundle.unitypackage": big, "extra.zip": b"e" * 9}),
                                         ("Booth", "2", "Tiny Hat", {"hat.zip": b"hat"})):
            man = downloader.Manifest(root / store)
            rec = man.record(key, "Kitsu Studio", name)
            rec.update(name=name, creator="Kitsu Studio")
            folder = root / store / rec["folder"]
            folder.mkdir(parents=True)
            for n, (path, data) in enumerate(files.items()):
                (folder / path).write_bytes(data)
                rec["files"][f"f{n}"] = {"path": path, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(),
                                         "mtime_ns": os.stat(folder / path).st_mtime_ns}
            man.save()
            items.append(library.item(store.lower(), key, name=name, creator="Kitsu Studio"))
        self.root = root
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True},
                                   lan=False)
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

    def open(self):
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.get_by_text("Tiny Hat").first.wait_for()
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Tiny Hat").first.wait_for()
        page.click('#views [data-view="space"]')
        page.wait_for_function("() => SPACE && document.querySelector('[data-space=copies]')")
        return page

    def names(self, page):
        return page.eval_on_selector_all(".slot .nm", "els => els.map(e => e.textContent)")

    def test_biggest_first_and_the_copies(self):
        page = self.open()
        self.assertIn("4.0 MB", page.locator('#views [data-view="space"]').inner_text(), "its count is the size on disk")
        self.assertEqual(self.names(page)[-1], "Tiny Hat", "biggest first")
        self.assertIn("2.0 MB", page.locator(".slot", has_text="Rusk Bundle").inner_text())
        self.assertIn("2.0 MB to free", page.locator("[data-space=copies]").inner_text())
        page.click("[data-space=copies]")
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 2")
        self.assertEqual(sorted(self.names(page)), ["Rusk", "Rusk Bundle"])
        self.assertIn("view=space", page.url)
        self.assertIn("space=copies", page.url)
        page.locator(".slot", has_text="Rusk Bundle").click()
        self.assertIn("1 file is kept elsewhere too", page.locator("#detail").inner_text())
        page.locator("#detail [data-act=goto]").click()
        page.wait_for_function("() => document.querySelector('#detail .d-name').textContent === 'Rusk'")
        page.click("[data-space=unused]")   # no Unity project found: everything, and a note saying why
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 3")
        self.assertIn("hasn't found any Unity projects", page.locator("#viewBar").inner_text())
        page.click('#views [data-view="downloads"]')
        self.assertEqual(page.evaluate("state.sort"), "name", "biggest first only while looking at disk space")
        page.close()

    def test_a_note_in_downloads(self):
        """Issue #304: a download's details have the same note as its product's in the Library, and its tile the mark."""
        page = self.open()
        page.click('#views [data-view="downloads"]')
        page.locator(".slot", has_text="Tiny Hat").click()
        page.click("#detail [data-act=noteedit]")
        page.locator("#detail textarea[data-pnote]").fill("Goes with the winter set")
        try:
            with page.expect_response(lambda r: r.url.endswith("/api/tags") and r.request.method == "POST"):
                page.click("#detail [data-act=notesave]")
            page.wait_for_selector("#detail .pnote")
            self.assertEqual(page.locator("#detail .pnote").inner_text(), "Goes with the winter set")
            self.assertEqual(page.locator(".slot", has_text="Tiny Hat").locator(".note-mark").count(), 1)
            entry = next(e for e in downloader.collect_catalog(self.srv.cfg, self.root)[0] if e["name"] == "Tiny Hat")
            self.assertEqual(entry.get("your_note"), "Goes with the winter set", "in the catalog, for Hoard for Unity")
        finally:
            tags.TagStore().change({"action": "note", "keys": [tags.tag_key("booth", "Tiny Hat")], "note": ""})
        page.close()

    def test_select_and_delete_frees_the_space(self):
        page = self.open()
        page.click("[data-space=copies]")
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 2")
        page.click("#selectBtn")
        page.locator(".slot", has_text="Rusk Bundle").click()
        page.click("#bulkActs [data-group='More']")
        page.locator(".selmenu [role=menuitem]", has_text="Delete downloaded files").click()
        page.wait_for_function("() => document.querySelector('#askDialog').open")
        self.assertIn("Rusk Bundle (2.0 MB)", page.locator("#askText").inner_text())
        page.click("#askDialog button.danger")
        page.wait_for_function("() => SPACE && SPACE.files === 0 && document.querySelectorAll('.slot').length === 0")
        self.assertFalse((self.root / "Gumroad" / "Kitsu Studio" / "Rusk Bundle" / "bundle.unitypackage").exists())
        self.assertTrue((self.root / "Booth" / "Kitsu Studio" / "Rusk" / "rusk.unitypackage").exists())
        page.close()

    def test_one_file_deleted_and_downloaded_again(self):
        """Issue #445: one of a download's files, deleted by itself from its details: the rest stays downloaded, and
        the file is listed under Left out, from where Download asks for just it."""
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.get_by_text("Tiny Hat").first.wait_for()
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.locator(".slot", has_text="Rusk Bundle").click()
        row = page.locator("#detail ul.files:not(.left-out) li", has_text="extra.zip")
        row.locator('[data-act="delete-file"]').click()
        page.wait_for_function("() => document.querySelector('#askDialog').open")
        self.assertIn("Delete extra.zip?", page.locator("#askDialog").inner_text())
        page.click("#askDialog button.danger")
        page.locator(".toast", has_text="Deleted extra.zip").wait_for()
        folder = self.root / "Gumroad" / "Kitsu Studio" / "Rusk Bundle"
        self.assertFalse((folder / "extra.zip").exists())
        self.assertTrue((folder / "bundle.unitypackage").exists(), "the rest stays")
        left = page.locator("#detail ul.left-out li")
        left.first.wait_for()
        self.assertEqual(left.all_inner_texts()[0].split("\n")[0], "extra.zip")
        self.assertEqual(page.locator("#detail ul.files:not(.left-out) li").count(), 1, "one file downloaded")
        key = page.evaluate("() => DATA.assets.find(a => a.name === 'Rusk Bundle').tag_key")
        self.assertEqual(downloader.remembered_files(self.srv.cfg).get(key), {"extra.zip"}, "left out from now on")
        asked = []
        page.route("**/api/download", lambda route: (asked.append(route.request.post_data_json),
                                                     route.fulfill(status=400, content_type="application/json", body='{"error": "Not now."}')))
        left.first.locator('[data-act="get-file"]').click()
        page.locator(".toast", has_text="Not now.").wait_for()
        self.assertEqual(asked[0]["keys"], [key])
        self.assertEqual(asked[0]["files"], {key: {"shown": ["extra.zip"], "chosen": ["extra.zip"]}}, "just it, chosen")
        page.close()


@needs("playwright")
class StackingAcrossStores(IsolatedTestCase):
    """One product bought on two stores is one tile, in the Library and in Downloads: by the same name and creator,
    or, from one shop under two names, by the same name and a picture that looks the same, though each store saved
    it differently (the page works out how it looks). Two creators' products with one name and different pictures
    stay apart."""

    ROWS = [("gumroad", "Gumroad", "m1", "Fluffy Mane For Nardoragon", "Sesilaso", picture(1, height=120)),   # (portrait)
            ("jinxxy", "Jinxxy", "m2", "Fluffy Mane For Nardoragon", "Sesilaso", picture(2)),
            ("gumroad", "Gumroad", "a1", "Face Tracking - Ashbeast DLC", "Han's Creations", picture(3)),
            ("jinxxy", "Jinxxy", "a2", "Face Tracking - Ashbeast DLC", "hantnor", picture(3, noise=6)),
            ("gumroad", "Gumroad", "h1", "Hoodie", "Kitsu Studio", picture(4)),
            ("jinxxy", "Jinxxy", "h2", "Hoodie", "Someone Else", picture(5))]

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        library.THUMB_DIR.mkdir(parents=True, exist_ok=True)
        cls.pictures, items = [], []
        for store, folder, key, name, creator, data in cls.ROWS:
            url = f"https://example.{store}.com/{key}.png"
            cached = library.THUMB_DIR / (hashlib.sha1(url.encode()).hexdigest() + ".png")
            cached.write_bytes(data)
            cls.pictures.append(cached)
            items.append(library.item(store, key, name=name, creator=creator, thumbnail=url))
            man = downloader.Manifest(root / folder)
            rec = man.record(key, creator, name)
            rec.update(name=name, creator=creator)
            (root / folder / rec["folder"]).mkdir(parents=True)
            (root / folder / rec["folder"] / "pack.zip").write_bytes(b"zip")
            rec["files"]["f1"] = {"path": "pack.zip", "size": 3}
            man.save()
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True,
                                                       "ui": {}}, lan=False)   # (stacking on, whatever a test before chose)
        with cls.srv.lib.lock:   # in memory only
            cls.srv.lib.data["items"] = items
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        for p in cls.pictures:
            storage.remove(p, missing_ok=True)
        cls.tmp.cleanup()

    def tiles(self, page):
        return sorted(page.eval_on_selector_all(".slot", "els => els.map(e => e.getAttribute('aria-label'))"))

    def test_both_pages_stack_them(self):
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.get_by_text("Hoodie").first.wait_for()
        # the Ashbeast pictures aren't the same bytes: once the page has worked out how they look, they stack too
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 4")
        tiles = self.tiles(page)
        self.assertEqual(sum("2 copies" in t for t in tiles), 2, tiles)
        self.assertEqual(sum(t.startswith("Hoodie") for t in tiles), 2, "two creators' hoodies stay apart")
        stack = page.locator(".slot.stacked", has_text="Ashbeast")
        self.assertIn("×2", stack.inner_text())
        page.wait_for_function("() => [...document.querySelectorAll('.slot.stacked .art img')].every(i => i.complete && i.naturalWidth)")
        for box in (page.locator(".slot.stacked", has_text=t).locator(".art").bounding_box() for t in ("Fluffy Mane", "Ashbeast")):
            self.assertAlmostEqual(box["height"], box["width"], delta=1, msg="square, though its picture is a portrait")
        stack.click()   # every copy, from both stores
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 2")
        self.assertEqual(sorted(page.eval_on_selector_all(".slot .cr", "els => els.map(e => e.textContent)")),
                         ["Han's Creations", "hantnor"])

        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.get_by_text("Hoodie").first.wait_for()
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 4")
        mane = page.locator(".slot.stacked", has_text="Fluffy Mane")
        self.assertIn("×2", mane.inner_text())
        self.assertEqual(mane.locator(".notch.dup").count(), 1, "striped: on both stores")
        page.locator(".slot.stacked", has_text="Ashbeast").click()
        self.assertIn("You also have this from", page.locator("#detail").inner_text())
        self.assertIn("(by ", page.locator("#detail").inner_text(), "the other copy's creator name, as that store has it")
        page.click("#detail .x")
        with mock.patch.object(server, "save_config"):   # (the choice is kept with the Library's: not in your config)
            page.click("#stackCopies")   # every copy, as before
            page.wait_for_function("() => document.querySelectorAll('.slot').length === 6")
            self.assertEqual(page.get_attribute("#stackCopies", "aria-pressed"), "false", "a button, not pressed while off (#215)")
            page.click("#stackCopies")
            page.wait_for_function("() => document.querySelectorAll('.slot').length === 4")
            self.assertEqual(page.get_attribute("#stackCopies", "aria-pressed"), "true")
            page.evaluate("uiFlush()")
            page.wait_for_timeout(300)
        page.close()

    def test_a_stack_whatever_the_filters(self):
        """Issue #247: a stack is every copy in the view, whatever the filters, so on one store's tab its tile still
        stands for its copy on another; a copy archived isn't in it, and then its details don't say it's shown with it."""
        from hoard.marks import MarkStore
        self.addCleanup(lambda: storage.remove(MarkStore().path, missing_ok=True))
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 4")
        page.evaluate("state.store = 'jinxxy'; render()")
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 3")
        mane = page.locator(".slot", has_text="Fluffy Mane")
        self.assertIn("×2", mane.inner_text())
        self.assertIn("2 copies", mane.get_attribute("aria-label"))
        mane.click()   # every copy, from both stores
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 2")
        page.evaluate("state.copies = null; state.store = ''; render()")
        gumroad = page.evaluate("DATA.items.find(a => a.store === 'gumroad' && a.name.startsWith('Fluffy')).tag_key")
        page.evaluate("([k]) => apiPost('/api/marks', { keys: [k], kind: 'archived', on: true }).then(load)", [gumroad])
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 4 && !document.querySelector('.slot.stacked[data-key*=\"m2\"]')")
        alone = page.locator(".slot", has_text="Fluffy Mane")
        self.assertEqual(alone.count(), 1, "its archived copy is in Archived")
        self.assertNotIn("×2", alone.inner_text())
        alone.click()
        page.locator("#detail.open").wait_for()
        self.assertEqual(page.locator("#detail .note", has_text="Shown with its copies").count(), 0,
                         "its details don't say it's shown with a copy that isn't here")
        page.evaluate("([k]) => apiPost('/api/marks', { keys: [k], kind: 'archived', on: false })", [gumroad])
        page.close()

    def test_a_tile_names_its_stores_when_pointed_at(self):
        """Issue #251: a stack's count is small in every style (the Treasure style's page count no longer makes it
        big), and pointing at a tile, or focusing it, names every store its product is owned on."""
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 4")
        mane = page.locator(".slot.stacked", has_text="Fluffy Mane")
        tag = lambda: mane.locator(".notch").evaluate("e => getComputedStyle(e, '::before').content")  # noqa: E731
        for style in ("", "treasure"):
            page.evaluate("s => s ? document.documentElement.dataset.style = s : delete document.documentElement.dataset.style", style)
            self.assertLessEqual(float(mane.locator(".badge.count").evaluate("e => parseFloat(getComputedStyle(e).fontSize)")), 13,
                                 style or "standard")
            page.mouse.move(0, 0)
            self.assertIn(tag(), ("none", '"Gumroad"'), "not until it's pointed at (Treasure: its own store's tag)")
            mane.hover()
            self.assertEqual(tag(), '"Gumroad · Jinxxy"', style or "standard")
        page.mouse.move(0, 0)
        mane.focus()
        page.keyboard.press("Shift")   # (focused from the keyboard)
        self.assertEqual(tag(), '"Gumroad · Jinxxy"', "focused")
        page.close()

    def test_a_copy_that_isnt_one(self):
        """Issue #217: a copy's details say why it's shown with its copies; Not a copy takes it out of its stack (for
        good, kept in marks.json), and Show it with its copies again puts it back."""
        from hoard.marks import MarkStore
        self.addCleanup(lambda: storage.remove(MarkStore().path, missing_ok=True))
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 4")
        page.locator(".slot.stacked", has_text="Fluffy Mane").click()
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 2")
        page.locator(".slot").first.click()
        note = page.locator("#detail .note", has_text="Shown with its copies")
        self.assertIn("the same name and creator", note.inner_text())
        note.get_by_role("button", name="Not a copy").click()
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 5")   # back in the library, apart
        self.assertEqual(sum("Fluffy Mane" in t and "copies" not in t for t in self.tiles(page)), 2)
        apart = page.evaluate("() => DATA.items.find(a => a.apart).key")
        page.locator(f'.slot[data-key="{apart}"]').click()
        again = page.locator("#detail .note", has_text="isn't a copy of anything")
        again.get_by_role("button", name="Show it with its copies again").click()
        page.wait_for_function("() => document.querySelectorAll('.slot').length === 4")
        self.assertEqual(MarkStore().load()["apart"], set())
        page.close()

    def test_jinxxy_is_managed_by_hand(self):
        """5.2.1: Hoard no longer reaches Jinxxy (hoard/stores/policy.py). Its products and downloads stay, shown as
        ever; Stores says why, with nothing to sign in to, read or download, only Jinxxy's own site to open in your
        browser; a Jinxxy product's details offer no Download, and its download no Check for updates."""
        page = self.browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        goto(page, self.srv.entry_url())
        page.get_by_text("Hoodie").first.wait_for()
        menu(page, "#storesBtn")
        row = page.locator('#storeRows [data-retired="jinxxy"]')
        row.wait_for()
        self.assertIn("Managed by hand", row.inner_text())
        self.assertIn("Jinxxy doesn't allow apps", row.inner_text())
        self.assertEqual(row.locator("button:not([data-bring-back])").count(), 0, "nothing to sign in to, read or download")
        self.assertEqual(row.locator("button[data-bring-back]").count(), 1, "only its list, from a backup (5.2.2)")
        self.assertEqual(row.locator("a").get_attribute("href"), "https://jinxxy.com/my/inventory")
        self.assertEqual(row.locator("a").get_attribute("target"), "_blank", "in your own browser")
        gumroad = page.locator("#storeRows .store-row", has_text="Gumroad")
        self.assertEqual(gumroad.locator("[data-refresh]").count(), 1, "the others as before")
        page.keyboard.press("Escape")
        page.locator(".slot", has_text="Someone Else").click()   # (Jinxxy's own hoodie: downloaded before)
        detail = page.locator("#detail")
        detail.get_by_text("Show in Downloads").wait_for()
        self.assertEqual(detail.locator('[data-act="download"]').count(), 0)
        page.click("#detail .x")
        page.click("nav.apptabs a[href='/downloads']")
        page.wait_for_url("**/downloads**")
        page.locator(".slot", has_text="Someone Else").click()
        detail.get_by_text("Hoard no longer checks Jinxxy for updates").wait_for()
        self.assertEqual(detail.locator('[data-act="check-one"], [data-act="more"]').count(), 0)
        self.assertEqual(errors, [])
        page.close()

    def test_the_sort_stays(self):
        """The sort you choose stays when you go to the other page, and next time Hoard starts (kept in config.json,
        one for both pages). One the page doesn't have (Largest, in the Library) shows by name there, and comes back on
        the page that has it. A link with its own sort keeps it."""
        self.addCleanup(lambda: self.srv.cfg.get("ui", {}).pop("sort", None))
        page = self.browser.new_page()
        sort = lambda: page.eval_on_selector("#sort", "s => s.value")
        names = lambda: page.eval_on_selector_all(".slot", "els => els.map(e => e.getAttribute('aria-label'))")
        with mock.patch.object(server, "save_config"):   # (kept in memory: not in your config)
            goto(page, self.srv.entry_url())
            page.get_by_text("Hoodie").first.wait_for()
            self.assertEqual(sort(), "name")
            page.select_option("#sort", "creator")
            page.evaluate("uiFlush()")
            page.wait_for_timeout(300)
            self.assertEqual(self.srv.cfg["ui"]["sort"], "creator")
            page.click("nav.apptabs a[href='/downloads']")
            page.wait_for_url("**/downloads**")
            page.get_by_text("Hoodie").first.wait_for()
            self.assertEqual(sort(), "creator", "the same sort on Downloads")
            self.assertTrue(names()[0].startswith("Face Tracking - Ashbeast DLC"), "by creator: Han's Creations first")
            page.select_option("#sort", "size")
            page.evaluate("uiFlush()")
            page.wait_for_timeout(300)
            self.assertEqual(self.srv.cfg["ui"]["sort"], "size")
            page.click("nav.apptabs a[href='/']")
            page.get_by_text("Hoodie").first.wait_for()
            self.assertEqual(sort(), "name", "the Library has no Largest")
            page.click("nav.apptabs a[href='/downloads']")
            page.get_by_text("Hoodie").first.wait_for()
            self.assertEqual(sort(), "size", "back on the page that has it")
            # next launch: the page reads it from config.json (here, as if chosen before)
            self.srv.cfg["ui"]["sort"] = "store"
            goto(page, self.srv.entry_url())
            page.get_by_text("Hoodie").first.wait_for()
            self.assertEqual(sort(), "store")
            # a link's own sort wins; Downloads' old name for Recently added still works
            goto(page, self.srv.entry_url().split("/#")[0] + "/downloads#sort=newest")
            page.get_by_text("Hoodie").first.wait_for()
            self.assertEqual(sort(), "added")
            self.assertEqual(self.srv.cfg["ui"]["sort"], "store", "only choosing a sort keeps it")
        page.close()


@needs("playwright")
class Delights(IsolatedTestCase):
    """The logo glows and shakes while an update to Hoard is waiting, and opens Updates when chosen; and a few
    things for people to find."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": cls.tmp.name, "setup_done": True},
                                   lan=False)
        with cls.srv.lib.lock:   # in memory only
            cls.srv.lib.data["items"] = [library.item("booth", "1", name="Rusk", creator="Kitsu Studio")]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()

    def open(self, path=""):
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        if path:
            page.click(f"nav.apptabs a[href='/{path}']")
            page.wait_for_url(f"**/{path}**")
        return page

    def test_the_logo_says_an_update_is_waiting(self):
        latest = self.srv.updates.state.get("latest")
        self.srv.updates.state["latest"] = {"version": "99.0.0", "url": "https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/tag/v99.0.0",
                                            "has_installer": False}
        try:
            for path in ("", "downloads"):
                page = self.open(path)
                page.wait_for_function("() => document.querySelector('.brand').classList.contains('has-update')")
                self.assertIn("99.0.0", page.locator(".brand").get_attribute("title"), path or "library")
                self.assertNotEqual(page.evaluate("getComputedStyle(document.querySelector('.brand svg')).animationName"), "none")
                page.click(".brand")
                page.locator("#settingsPanel:not([hidden])").wait_for()
                self.assertIn("/" + path, page.url, "Updates opens, rather than going anywhere")
                page.close()
        finally:
            self.srv.updates.state["latest"] = latest
        page = self.open()
        page.wait_for_function("() => UPDATE")
        self.assertFalse(page.evaluate("document.querySelector('.brand').classList.contains('has-update')"), "nothing waiting")
        page.close()

    def test_things_to_find(self):
        page = self.open()
        page.locator("body").focus()
        for key in ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"]:
            page.keyboard.press(key)
        page.locator(".confetti i").first.wait_for(state="attached")
        page.get_by_text("A fine hoard.").wait_for()
        for _ in range(5):
            page.click(".brand")
        page.get_by_text("somebody's treasure").wait_for()
        self.assertIn("tumble", page.locator(".brand").get_attribute("class"))
        self.assertEqual(page.url.split("#")[0], self.srv.url, "still here")
        page.fill("#q", "hoard")
        page.get_by_text("You're looking at it.").wait_for()
        page.close()


def shop_page(*codes):
    """A Payhip shop's own library page (testshop.store/b-account)."""
    return ('<html><head><meta charset="utf-8"><title>Dashboard - Test Shop</title></head><body><header>'
            '<a class="logo-link" href="https://testshop.store/b-account">Test Shop</a></header><div class="grid-list">'
            + "".join(f'<div class="grid-item"><img src="https://images.payhip.com/{c}.gif" width="200" height="200">'
                      f'<h4 class="product-name"><a href="https://testshop.store/b-account/digital/{c}">Product {c}</a></h4></div>'
                      for c in codes) + '</div></body></html>')


def mhtml(page_html: str, url: str) -> bytes:
    """A page saved as "Webpage, Single File"."""
    return ("From: <Saved by Blink>\r\nSnapshot-Content-Location: " + url + "\r\nMIME-Version: 1.0\r\n"
            'Content-Type: multipart/related; type="text/html"; boundary="B"\r\n\r\n--B\r\nContent-Type: text/html\r\n'
            "Content-Location: " + url + "\r\n\r\n" + page_html + "\r\n--B--\r\n").encode()


ITCH_SAVED = ('<!-- saved from url=(0028)https://itch.io/my-purchases -->\n<html><body><div class="game_grid_widget">'
              '<div class="game_cell" data-game_id="1001"><a class="title game_link" href="https://kitsu.itch.io/paw-suit">Paw Suit</a>'
              '<div class="game_author"><a href="https://kitsu.itch.io">Kitsu</a></div>'
              '<a class="button" href="https://kitsu.itch.io/paw-suit/download/AbCdEf1234567890">Download</a></div></div></body></html>')


def payhip_saver() -> str:
    """The Save for Hoard bookmark's script, as the Library page keeps it."""
    return re.search(r"const PAYHIP_SAVER = String\.raw`(.*?)`;", (Path(__file__).resolve().parent.parent / "hoard" / "web" / "library.js").read_text("utf-8"), re.S).group(1)


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class SaveForHoard(IsolatedTestCase):
    """Saving a Payhip library page by page was tedious. The Save for Hoard bookmark, run on a shop's library page in
    your usual browser, reads every page of it and saves them as one file, which Import pages reads like any other."""

    def shop(self, route):
        path = route.request.url.split("testshop.store", 1)[1]
        if path == "/b-account":
            body = shop_page("aB1", "cD2").replace("</div></body>",
                                                   '</div><div class="pagination"><a href="/b-account?page=2">Next \u203a</a></div></body>')
        elif path == "/b-account?page=2":   # the last page, with a picture that loads lazily
            body = shop_page("eF3").replace('<img src="https://images.payhip.com/eF3.gif"',
                                            '<img src="data:," data-src="https://images.payhip.com/eF3.gif"')
        else:
            body = "<html><body><h1>Test Shop</h1></body></html>"
        self.asked.append(path)
        route.fulfill(status=200, content_type="text/html", body=body)

    def test_every_page_in_one_file(self):
        self.asked = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(accept_downloads=True)
            page.route("https://testshop.store/**", self.shop)
            page.route("https://images.payhip.com/**", lambda r: r.fulfill(status=404, body=""))
            alerts = []
            page.on("dialog", lambda d: (alerts.append(d.message), d.dismiss()))
            goto(page, "https://testshop.store/")
            page.evaluate(payhip_saver())
            self.assertIn("/b-account", alerts[0], "anywhere else, it says where to run it")
            goto(page, "https://testshop.store/b-account?page=2")   # from any page of it: it starts at the first
            with page.expect_download() as got:
                page.evaluate(payhip_saver())
            download = got.value
            self.assertEqual(download.suggested_filename, "Payhip library - testshop.store.html")
            text = Path(download.path()).read_text("utf-8")
            self.assertIn("saved 3 products from 2 pages", page.locator("body").inner_text())
            browser.close()
        self.assertTrue(text.startswith("<!-- saved from url=(0032)https://testshop.store/b-account -->"), text[:80])
        self.assertNotIn("<script", text.lower())
        self.assertEqual([p for p in self.asked if p.startswith("/b-account")][-2:], ["/b-account", "/b-account?page=2"],
                         "only that shop's library pages")
        cfg = {**config.load_config(), "offline_images": False}
        cfg["payhip"] = {**cfg["payhip"], "shops": []}
        (result,) = library.import_saved_pages(cfg, [(download.suggested_filename, text)], trust_shops=["https://testshop.store"])
        self.assertEqual(result.get("store"), "payhip", result)
        items = {i["name"]: i for i in result["items"]}
        self.assertEqual(sorted(items), ["Product aB1", "Product cD2", "Product eF3"])
        self.assertEqual(items["Product eF3"]["thumbnail"], "https://images.payhip.com/eF3.gif", "the lazy picture's real address")


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class ImportingFromTheLibrary(IsolatedTestCase):
    """Import pages, in the Stores panel: several saved pages at once, a new Payhip shop's pages confirmed with one
    question, and what came of every page shown at the end."""

    def test_several_pages_at_once(self):
        tmp = Path(tempfile.mkdtemp())
        cfg = {**config.load_config(), "root": str(tmp / "downloads"), "setup_done": True, "offline_images": False}
        cfg["payhip"] = {**cfg["payhip"], "shops": []}
        srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False, config_path=tmp / "config.json")
        srv.lib = library.Library(tmp / "library.json")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(lambda: config.apply_store_sites(config.load_config()))
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        page = browser.new_page()
        asked = []
        page.on("dialog", lambda d: (asked.append(d.message), d.accept()))   # (there should be none: Hoard asks itself)
        goto(page, srv.entry_url())
        menu(page, "#storesBtn")
        page.locator("#importPages").wait_for()
        page.set_input_files("#importFile", [
            {"name": "Dashboard - Test Shop.mhtml", "mimeType": "multipart/related",
             "buffer": mhtml(shop_page("aB1", "cD2"), "https://testshop.store/b-account")},
            {"name": "Dashboard - Test Shop (2).mhtml", "mimeType": "multipart/related",
             "buffer": mhtml(shop_page("eF3"), "https://testshop.store/b-account?page=2")},
            {"name": "My purchases - itch.io.html", "mimeType": "text/html", "buffer": ITCH_SAVED.encode()},
            {"name": "notes.html", "mimeType": "text/html", "buffer": b"<html><body>notes</body></html>"},
            {"name": "readme.txt", "mimeType": "text/plain", "buffer": b"not a page"},
        ])
        page.locator("#askDialog[open]").wait_for(timeout=90000)
        asked.append(page.locator("#askText").inner_text())
        page.click("#askDialog button[value=yes]")
        page.locator("#impClose").wait_for(state="visible", timeout=90000)
        said, problems = page.locator("#impMessage").inner_text(), page.locator("#impProblems").inner_text()
        self.assertEqual(len(asked), 1, "one question for the new shop, for both its pages")
        self.assertIn("2 pages are from a Payhip shop", asked[0])
        self.assertIn("testshop.store", asked[0])
        for part in ("3 Payhip items", "1 itch.io item", "from 3 pages", "Added testshop.store to your Payhip shops"):
            self.assertIn(part, said)
        self.assertIn("notes.html: couldn't tell which store", problems)
        self.assertIn("1 file isn't a saved page", problems)
        self.assertEqual(json.loads((tmp / "config.json").read_text("utf-8"))["payhip"]["shops"], ["https://testshop.store"])
        page.get_by_text("Product eF3").first.wait_for()   # in the library straight away
        self.assertEqual(sorted(i["key"] for i in srv.lib.data["items"]),
                         ["itch:1001", "payhip:testshop.store:aB1", "payhip:testshop.store:cD2", "payhip:testshop.store:eF3"])


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class LargeLibrary(IsolatedTestCase):
    """Only the cards near the screen are drawn (review finding P-02), and nothing else notices."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": cls.tmp.name, "setup_done": True},
                                   lan=False)
        with cls.srv.lib.lock:   # in memory only
            cls.srv.lib.data["items"] = [library.item("booth", str(n), name=f"Item {n:04d}", creator=f"Creator {n % 40}")
                                         for n in range(1000)]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()

    def open(self):
        page = self.browser.new_page(viewport={"width": 1280, "height": 800})
        goto(page, self.srv.entry_url())
        page.locator(".slot").first.wait_for()
        return page

    @staticmethod
    def drawn(page) -> int:
        return page.locator("#grid .slot").count()

    def scroll_until(self, page, at_least: int):
        for _ in range(100):
            if self.drawn(page) >= at_least:
                return
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_timeout(50)
        self.fail(f"only {self.drawn(page)} cards drawn after scrolling")

    def wait_for(self, page, ok):
        for _ in range(100):
            if ok(self.drawn(page)):
                return
            page.wait_for_timeout(50)
        self.fail(f"{self.drawn(page)} cards drawn")

    def test_only_what_is_near_the_screen_is_drawn(self):
        page = self.open()
        page.wait_for_timeout(300)
        self.assertLessEqual(self.drawn(page), 240, "a batch or two, not all 1,000")
        self.scroll_until(page, 1000)
        self.assertEqual(self.drawn(page), 1000, "scrolling draws them all")
        page.close()

    def test_the_last_tab_clicked_wins(self):
        """Issue #435: clicking tabs one after another faster than a view is drawn, a switch still under way finished
        after a later one, and Hoard jumped back. The tab clicked shows as chosen at once, a switch overtaken by
        another stops, and the page ends on the last one clicked."""
        page = self.open()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.evaluate("const go = goToAddress; window.finished = 0; window.goToAddress = () => { finished++; go(); }; 0")
        tabs = ["/downloads", "/#store=Sets", "/downloads#store=Local", "/"]
        marked = page.evaluate("""tabs => tabs.map(h => { document.querySelector(`.apptabs a[href="${h}"]`).click();
            return document.querySelector('.apptabs a[aria-current]').getAttribute('href'); })""", tabs)
        self.assertEqual(marked, tabs, "each tab is marked the moment it's clicked")
        page.wait_for_function("() => APP.active === 'library' && !document.querySelector('#grid .slot:not([data-key])') && finished > 0")
        page.wait_for_timeout(500)
        self.assertEqual(page.evaluate("finished"), 1, "only the last switch finished")
        self.assertEqual(page.evaluate("location.pathname + location.hash"), "/")
        self.assertEqual(page.evaluate("document.querySelector('.apptabs a[aria-current]').getAttribute('href')"), "/")
        self.assertGreater(self.drawn(page), 0, "the library's own tiles")
        # a switch overtaken by another isn't done until that one is: what waits on it carries on where the page ends up
        got = page.evaluate("""async () => { const before = finished, first = navigateApp('/downloads'); navigateApp('/#store=Sets');
            await first; return [APP.active, location.pathname + location.hash, finished - before]; }""")
        self.assertEqual(got, ["library", "/#store=Sets", 1], "the later switch done when the first one says it is")
        # and by the pointer, as fast as it goes, each way round
        for last in ("/downloads", "/#store=Sets", "/"):
            for h in [x for x in tabs if x != last] + [last]:
                page.click(f'.apptabs a[href="{h}"]', no_wait_after=True)
            page.wait_for_timeout(600)
            self.assertEqual(page.evaluate("location.pathname + location.hash"), last)
            self.assertEqual(page.evaluate("APP.active"), "downloads" if last == "/downloads" else "library")
            self.assertEqual(page.evaluate("document.querySelector('.apptabs a[aria-current]').getAttribute('href')"), last)
        self.assertEqual(errors, [])
        page.close()

    def test_a_tile_stays_where_it_was_clicked(self):
        """Issue #329: a product's details opening leaves fewer tiles to a row, and its tile went rows away, out of
        sight. It stays where it was on screen: opened, closed, and by Back and Forward."""
        page = self.open()
        page.evaluate("window.scrollTo(0, 2600)")
        page.wait_for_timeout(500)
        where = """() => { const t = window.probe ? document.querySelector('#grid .slot[data-key="' + probe + '"]')
            : [...document.querySelectorAll('#grid .slot')].filter(s => { const r = s.getBoundingClientRect(); return r.top > 150 && r.top < 500; }).pop();
          window.probe = t.dataset.key; return Math.round(t.getBoundingClientRect().top); }"""
        top = page.evaluate(where)
        press = "() => document.querySelector('#grid .slot[data-key=\"' + probe + '\"]').click()"   # (not Playwright's click, which scrolls)
        page.evaluate(press)
        page.locator("#detail.open").wait_for()
        page.wait_for_timeout(300)
        self.assertLess(page.evaluate("getComputedStyle(document.querySelector('#grid')).gridTemplateColumns.split(' ').length"), 5,
                        "fewer to a row beside the details")
        self.assertAlmostEqual(page.evaluate(where), top, delta=2, msg="opened: where it was")
        # ...and it glows, so it's found again at once though the grid moved (a pulse as they open)
        art = "() => getComputedStyle(document.querySelector('#grid .slot[data-key=\"' + probe + '\"] .art'))"
        self.assertIn("found-pulse", page.evaluate(art + ".animationName"))
        gold = page.evaluate("() => { const e = document.createElement('i'); e.style.color = 'var(--gold)'; document.body.append(e); "
                             "const c = getComputedStyle(e).color; e.remove(); return c; }")
        self.assertIn(gold, page.evaluate(art + ".boxShadow"), "in gold")
        page.keyboard.press("Escape")
        page.wait_for_timeout(400)
        self.assertAlmostEqual(page.evaluate(where), top, delta=2, msg="closed: where it was")
        self.assertEqual(page.evaluate("[...document.querySelectorAll('#grid .slot.glow-back')].map(s => s.dataset.key)"),
                         [page.evaluate("probe")], "closed: it pulses once more where it is again (Back draws the grid anew)")
        page.wait_for_timeout(1800)
        self.assertFalse(page.locator("#grid .slot.glow-back").count(), "and then it's done")
        page.evaluate(press)
        page.locator("#detail.open").wait_for()
        page.go_back()
        page.wait_for_timeout(400)
        self.assertFalse(page.locator("#detail.open").count())
        self.assertAlmostEqual(page.evaluate(where), top, delta=2, msg="Back: where it was")
        page.go_forward()
        page.locator("#detail.open").wait_for()
        page.wait_for_timeout(300)
        self.assertAlmostEqual(page.evaluate(where), top, delta=2, msg="Forward: where it was")
        page.close()

    def test_search_and_a_redraw(self):
        page = self.open()
        page.fill("#q", "Item 0999")   # (waited for from here: Hoard's policy won't let a page evaluate strings)
        self.wait_for(page, lambda n: n == 1)
        page.fill("#q", "")
        self.wait_for(page, lambda n: n >= 120)
        self.scroll_until(page, 480)
        before = self.drawn(page)
        page.evaluate("render()")   # what a tag change or a finished job does
        self.assertGreaterEqual(self.drawn(page), before, "a redraw doesn't jump back to the top")
        page.close()

    def test_the_downloads_page_too(self):
        from unittest import mock
        catalog = [{"store": "Booth", "name": f"Item {n:04d}", "creator": f"Creator {n % 40}",
                    "folder": f"Creator {n % 40}/Item {n:04d}", "files": []} for n in range(1000)]
        with mock.patch.object(server, "collect_catalog", lambda cfg, root, **_known: (catalog, None)):
            self.srv.forget_index()
            page = self.open()
            goto(page, self.srv.url + "downloads")
            page.locator("#grid .slot").first.wait_for()
            page.wait_for_timeout(300)
            self.assertLessEqual(self.drawn(page), 240)
            self.scroll_until(page, 1000)
            self.assertEqual(self.drawn(page), 1000)
            page.close()

    def test_select_all_marks_cards_drawn_later(self):
        page = self.open()
        page.click("#selectBtn")
        page.click("#bulkAll")
        self.assertEqual(page.locator("#bulkCount").inner_text(), "1,000 selected")
        self.scroll_until(page, 600)
        self.assertEqual(page.locator('#grid .slot:not([aria-pressed="true"])').count(), 0)
        page.close()

    # How long the big pages take, as a library of 1,000 and more products is used: printed for each run (to compare
    # one with another), with budgets far above them, for a change that makes one many times slower.
    FRAME = "await new Promise(r => requestAnimationFrame(() => setTimeout(r)));"   # (the next frame drawn)
    SORT = "async v => { const s = document.querySelector('#sort'), t = performance.now(); s.value = v; " \
           "s.dispatchEvent(new Event('change', { bubbles: true })); " + FRAME + " return performance.now() - t; }"

    def report(self, what: str, ms: list) -> None:
        sys.stderr.write(f"\n[timings] {self.id().rsplit('.', 1)[-1]}: {what} {', '.join(f'{m:.0f}' for m in ms)} ms\n")

    def test_every_tile_drawn_then_sorted_and_drawn_again(self):
        """Scrolled to the end, all 1,000 tiles are drawn, and each sort or redraw after it draws them all again."""
        page = self.open()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        self.scroll_until(page, 1000)
        sorts = [page.evaluate(self.SORT, v) for v in ("creator", "added", "store", "name")]
        self.report("sort", sorts)
        redraw = [page.evaluate("async () => { const t = performance.now(); render(); " + self.FRAME + " return performance.now() - t; }")
                  for _ in range(3)]
        self.report("redraw", redraw)
        self.assertEqual(self.drawn(page), 1000)
        self.assertLess(max(sorts + redraw), 8000, "a sort or redraw of 1,000 tiles takes seconds, not tens of them")
        self.assertEqual(errors, [])
        page.close()

    def test_a_long_wishlist(self):
        """A wishlist of 800 products not yours yet (Loved items, say): its tiles drawn a batch at a time as you
        scroll, as the library's are (a set or wishlist drew all of them each time it was opened, sorted or filtered),
        and how far they were drawn kept when it's drawn again."""
        from hoard import sets
        from tests.test_sets import long_wishlist   # (here, not at the top: its tests aren't this file's)
        made = sets.SetStore().put_wishlists([{"store": "booth", "list": "Loved items", "products": [
            {k: v for k, v in p.items() if k != "thumbnail"} for p in long_wishlist(800)]}])["sets"][0]["id"]
        self.addCleanup(lambda: sets.SetStore().change({"action": "delete", "id": made}))
        page = self.open()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        tiles = "document.querySelectorAll('#setMore .slot').length"
        opened = page.evaluate("async id => { const t = performance.now(); location.hash = '#store=Sets&set=' + id; "
                               "while (" + tiles + " < 120 && performance.now() - t < 60000) " + self.FRAME +
                               " return performance.now() - t; }", made)
        page.wait_for_timeout(300)
        self.assertLessEqual(page.evaluate(tiles), 240, "a batch or two, not all 800")
        self.report("open", [opened])
        sorts = [page.evaluate(self.SORT, v) for v in ("creator", "name")]
        self.report("sort", sorts)
        for _ in range(100):   # scrolling draws them all
            if page.evaluate(tiles) >= 800:
                break
            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
            page.wait_for_timeout(50)
        self.assertEqual(page.evaluate(tiles), 800, "scrolling draws every product on it")
        drawn = [page.evaluate(self.SORT, v) for v in ("creator", "name")]
        self.report("sort, all drawn", drawn)
        self.assertEqual(page.evaluate(tiles), 800, "a sort doesn't jump back to the first batch")
        page.fill("#q", "#799")
        page.wait_for_function("() => " + tiles + " === 1")
        page.fill("#q", "")
        page.wait_for_function("() => " + tiles + " === 800")
        self.assertLess(max([opened] + sorts + drawn), 8000, "opening or sorting a long wishlist takes seconds, not tens of them")
        self.assertEqual(errors, [])
        page.close()

if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class CopiesAndActions(IsolatedTestCase):
    """Issue #111: copies of one product (bought three times, say) stack into one tile, which opens to show them all.
    Issue #108: an item's details have one thing to do in gold, and the store's own pages named for the store."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": cls.tmp.name, "setup_done": True},
                                   lan=False)
        ghost = dict(name="Ghost Follower [VRChat]", creator="Pointless Creations")
        library.THUMB_DIR.mkdir(parents=True, exist_ok=True)   # the copies' picture, saved from three addresses
        pics = [f"https://public-files.gumroad.com/ghost{n}.png" for n in range(4)]
        for n, url in enumerate(pics):
            (library.THUMB_DIR / (hashlib.sha1(url.encode()).hexdigest() + ".png")).write_bytes(
                png() + (b"another picture" if n == 3 else b""))
        with cls.srv.lib.lock:   # in memory only
            cls.srv.lib.data["items"] = [
                library.item("gumroad", f"g{n}", **ghost, url=f"https://pointless.gumroad.com/l/ghost{n}", thumbnail=pics[n],
                             download_url=f"https://app.gumroad.com/d/{n}abc") for n in range(3)] + [
                library.item("gumroad", "other", name="Ghost Follower [VRChat]", creator="Someone Else", thumbnail=pics[3]),
                library.item("payhip", "p1", name="Mochi", creator="Kitsu Studio",
                             download_url="https://payhip.com/d/xyz")]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()

    def setUp(self):
        self.srv.cfg.setdefault("ui", {})["stack"] = True

    def tearDown(self):
        for context in self.browser.contexts:
            context.close()

    def open(self):
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.get_by_text("Mochi").first.wait_for()
        return page

    def test_copies_stack_and_open(self):
        from unittest import mock
        with mock.patch.object(server, "save_config"):
            page = self.open()
            ghosts = page.locator(".slot", has_text="Ghost Follower")
            self.assertEqual(ghosts.count(), 2, "three copies by one creator as one tile; another creator's apart")
            stack = page.locator(".slot.stacked")
            self.assertEqual(stack.count(), 1)
            self.assertIn("×3", stack.inner_text())
            self.assertIn("3 copies", stack.get_attribute("aria-label"))
            stack.click()   # every copy, as Copies of: the other creator's has its own picture
            page.wait_for_function("() => document.querySelectorAll('.slot').length === 3")
            self.assertEqual(page.locator(".slot.stacked").count(), 0)
            page.locator("[data-clear='copies']").first.click()
            page.wait_for_function("() => document.querySelectorAll('.slot.stacked').length === 1")
            page.click("#selectBtn")   # selecting: each copy can be chosen
            self.assertEqual(page.locator(".slot", has_text="Ghost Follower").count(), 4)
            page.click("#selectBtn")
            with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST"):
                page.click("#stackCopies")   # turned off, and kept (saved here, not a later test's config)
            page.wait_for_function("() => document.querySelectorAll('.slot.stacked').length === 0")
            self.assertEqual(page.locator(".slot", has_text="Ghost Follower").count(), 4)
            page.close()
        self.assertFalse(self.srv.cfg.get("ui", {}).get("stack", True), "kept with the other layout choices")
        self.srv.cfg.setdefault("ui", {})["stack"] = True

    def test_one_thing_to_do_in_gold(self):
        page = self.open()
        page.locator(".slot", has_text="Someone Else").click()
        actions = page.locator("#detail .actions").first
        self.assertEqual(actions.locator(".primary").inner_text(), "Download", "Hoard downloads it")
        self.assertIn("Not downloaded yet", page.locator("#detail .copy").inner_text())
        self.assertEqual(page.locator("#detail h3", has_text="Organise").count(), 1)
        page.click("#detail .x")
        page.locator(".slot", has_text="Mochi").click()
        primary = page.locator("#detail .actions .primary")
        self.assertIn("Open on Payhip", primary.inner_text(), "Payhip: its own page, where you download it")
        self.assertEqual(primary.get_attribute("href"), "https://payhip.com/d/xyz")
        self.assertIn("doesn't download it", page.locator("#detail .copy").inner_text())
        page.close()


    def after(self, page, seen, before, dialog="#pickDialog"):
        """The job the page started once its dialog closed (asked for just after it closes, so waited for: up to 30
        seconds, as long as Playwright waits for anything else; the server notes the files chosen before it starts
        the job, which took more than the 5 seconds this used to allow on a busy Windows runner)."""
        page.wait_for_function(f"() => !document.querySelector('{dialog}').open")
        for _ in range(600):
            if len(seen) > before:
                return seen[-1]
            page.wait_for_timeout(50)
        self.fail("nothing was started")

    def started(self):
        """Jobs started from the page, kept instead of run."""
        from unittest import mock
        seen = []
        patch = mock.patch.object(self.srv.jobs, "start", lambda task, stores, **kw: seen.append((task, sorted(stores), kw)) or "started")
        patch.start()
        self.addCleanup(patch.stop)
        return seen

    def test_choose_what_downloads(self):
        """Issue #107: Download everything new lists what it would get; unticked, it gets just what's ticked; Always
        skip leaves a product out until you stop skipping it."""
        from unittest import mock
        seen = self.started()
        with mock.patch.object(server, "save_config"):
            self.srv.cfg["download_skip"] = []
            page = self.open()
            menu(page, "#storesBtn")
            page.click("#downloadAll")
            dialog = page.locator("#pickDialog")
            dialog.wait_for()
            self.assertEqual(dialog.locator("#pickList input[type=checkbox]").count(), 1, "Ghost Follower, once; Payhip isn't downloaded")
            self.assertEqual(page.locator("#pickGo").inner_text(), "Download all")
            dialog.get_by_role("button", name="Always skip").click()
            page.wait_for_function("() => document.querySelector('#pickSkipN').textContent === '1'")
            self.assertEqual(self.srv.cfg["download_skip"], ["gumroad:ghostfollower"])
            dialog.locator("#pickSkipped summary").click()   # folded away until you look
            dialog.get_by_role("button", name="Stop skipping").click()
            page.wait_for_function("() => document.querySelectorAll('#pickList input').length === 1")
            self.assertEqual(self.srv.cfg["download_skip"], [])
            before = len(seen)
            page.click("#pickGo")   # everything ticked: still the products listed, each gone to straight away (#202)
            self.after(page, seen, before)
            self.assertEqual(seen[-1][0], "download")
            self.assertEqual(seen[-1][1], ["gumroad"], "the stores of what's chosen")
            self.assertEqual(seen[-1][2].get("keys"), ["gumroad:ghostfollower"], "not a walk through every product")
            page.close()

    def test_which_files_to_save(self):
        """Issue #225: before a product downloads, Hoard asks which of its files to save: what it contains, then
        Download everything, or Choose files to tick just those. What you leave out comes unticked the next time it
        asks; ticked again, all of it comes. Turned off in Settings, it downloads straight away."""
        from hoard import tags
        seen = self.started()
        key = tags.tag_key("gumroad", "Ghost Follower [VRChat]")
        files = ["Ghost.unitypackage", "Ghost (Quest).unitypackage", "Ghost.spp", "Textures.zip"]
        self.srv.cfg.update(file_skip={}, file_rules=[])   # (what an earlier test left out of this product)
        self.addCleanup(self.srv.jobs.listed.clear)
        self.addCleanup(self.srv.cfg.update, {"file_skip": {}, "ask_files": True})
        with mock.patch.object(server, "save_config"):
            page = self.open()
            page.locator(".slot", has_text="Someone Else").click()
            page.click("#detail .actions .primary")
            asked = page.locator("#filesDialog[open]")
            self.assertIn("What files do you want to save?", asked.inner_text())
            self.assertIn("Looking at what it contains...", asked.inner_text())
            self.assertIn("You can download once its whole list is in.", asked.inner_text())
            self.assertTrue(asked.locator("#filesAll").is_disabled(), "nothing downloads until its whole list is in (#401)")
            for _ in range(50):   # its store's page is read first (no file downloaded), as a task of its own
                if seen:
                    break
                page.wait_for_timeout(100)
            self.assertEqual(seen, [("list-files", ["gumroad"], {"keys": [key]})])
            self.srv.jobs.listed[key] = {"files": files, "at": time.monotonic(), "read": True}
            asked.get_by_text("It contains 2 Unity packages, 1 Substance Painter project, and 1 compressed file.").wait_for()
            self.assertTrue(asked.locator("#filesList").is_visible(), "its whole list, open (#401)")
            self.assertEqual(asked.locator("#filesList input:checked").count(), 4, "all ticked to begin with")
            self.assertEqual(asked.locator("#filesAll").inner_text(), "Download everything")
            self.assertFalse(asked.locator("#filesAll").is_disabled())
            asked.locator("#filesList label", has_text="Ghost (Quest).unitypackage").locator("input").uncheck()
            self.assertEqual(asked.locator("#filesAll").inner_text(), "Download these 3")
            asked.locator("#filesAll").click()
            page.wait_for_function("() => !document.querySelector('#filesDialog').open")
            for _ in range(50):
                if seen[-1][0] == "download":
                    break
                page.wait_for_timeout(100)
            self.assertEqual(seen[-1][0], "download")
            self.assertEqual(seen[-1][2]["chosen"], {key: {"shown": files, "chosen": [f for f in files if "Quest" not in f]}})
            self.assertEqual(self.srv.cfg["file_skip"], {key: ["Ghost (Quest).unitypackage"]}, "remembered for next time")
            # asked again: what you left out comes unticked; ticked again, it's everything
            page.click("#detail .actions .primary")
            asked.locator("#filesList input").first.wait_for()
            self.assertEqual(asked.locator("#filesList input:not(:checked)").count(), 1)
            self.assertEqual(asked.locator("#filesAll").inner_text(), "Download these 3")
            asked.locator("#filesList label", has_text="Ghost (Quest).unitypackage").locator("input").check()
            asked.locator("#filesAll").click()
            for _ in range(50):
                if len(seen) == 3:
                    break
                page.wait_for_timeout(100)
            self.assertEqual(seen[-1][2]["chosen"], {key: {"shown": files, "chosen": files}})
            self.assertEqual(self.srv.cfg["file_skip"], {}, "nothing of it left out from now on")
            # Cancel downloads nothing
            page.click("#detail .actions .primary")
            asked.locator("[data-files='cancel']").click()
            page.wait_for_function("() => !document.querySelector('#filesDialog').open")
            # turned off: straight away, everything new
            menu(page, "#settingsBtn")
            page.locator("#settingsPanel:not([hidden])").wait_for()
            with page.expect_response(lambda r: r.url.endswith("/api/settings") and r.request.method == "POST"):
                page.uncheck("#setAskFiles")
            self.assertIs(self.srv.cfg["ask_files"], False)
            page.locator("#settingsPanel .win-x").click()
            page.click("#detail .actions .primary")
            for _ in range(50):
                if len(seen) == 4:
                    break
                page.wait_for_timeout(100)
            self.assertFalse(page.locator("#filesDialog").evaluate("d => d.open"))
            self.assertEqual(seen[-1][0], "download")
            self.assertIsNone(seen[-1][2].get("chosen"))
            page.close()

    def test_the_routine_checks_downloads_go_straight_to_each(self):
        """Issue #202: what the routine check found, downloaded with Choose what to download and Download all, was
        downloaded as a sync does: every product on every store looked through. It's the products listed now."""
        from unittest import mock
        seen = self.started()
        found = {"at": "2026-10-28T08:00:00+00:00", "new": 1, "updates": 0}
        with mock.patch.object(server, "save_config"), mock.patch.object(server, "routine_record", lambda: {"last": 0, "found": found}):
            self.srv.cfg["download_skip"] = []
            page = self.open()
            page.locator("#routineNote:not([hidden])").wait_for()
            page.click("#routineChoose")
            page.locator("#pickDialog").wait_for()
            before = len(seen)
            page.click("#pickGo")
            self.after(page, seen, before)
            self.assertEqual((seen[-1][0], seen[-1][2].get("keys")), ("download", ["gumroad:ghostfollower"]))
            page.close()

    def test_choose_each_file(self):
        """Choosing what to download, file by file: a product's files, where Hoard knows them first, can be unticked
        one at a time, and only the ones left ticked are asked for."""
        from unittest import mock
        seen = self.started()
        names = ["Ghost.unitypackage", "Ghost (Quest).unitypackage", "Textures.zip"]
        choices = {"new": [], "skipped": [], "updates": [{"key": "gumroad:ghostfollower", "store": "gumroad",
                   "name": "Ghost Follower [VRChat]", "creator": "Pointless Creations", "files": 3, "names": names}]}
        with mock.patch.object(self.srv, "download_choices", lambda unlocked: choices):
            page = self.open()
            menu(page, "#storesBtn")
            page.click("#downloadAll")
            dialog = page.locator("#pickDialog")
            dialog.wait_for()
            dialog.locator(".pk-files summary").click()
            self.assertIn("Choose files (3 of 3)", dialog.locator(".pk-files summary").inner_text())
            dialog.locator(f"input[data-file='{names[1]}']").uncheck()
            self.assertIn("2 of 3", dialog.locator(".pk-files summary").inner_text())
            self.assertTrue(dialog.locator(f"input[data-file='{names[0]}']").is_visible(), "the list stays open")
            before = len(seen)
            page.click("#pickGo")
            self.after(page, seen, before)
            self.assertEqual(seen[-1][0], "download")
            self.assertEqual(seen[-1][2].get("chosen"), {"gumroad:ghostfollower": {"shown": names, "chosen": [names[0], names[2]]}})
            # every file unticked: the product itself is unticked
            if not page.locator("#downloadAll").is_visible():   # (Stores stays open after a download starts)
                menu(page, "#storesBtn")
            page.click("#downloadAll")
            dialog.wait_for()
            dialog.locator(".pk-files summary").click()
            for n in names:   # (clicked: the last one takes its list away with it)
                dialog.locator(f"input[data-file='{n}']").click()
            self.assertFalse(dialog.locator("input[data-pick='gumroad:ghostfollower']").is_checked())
            self.assertEqual(dialog.locator("details.pk-files").count(), 0)
            self.assertEqual(dialog.locator(".pk-files").inner_text(), "It contains 2 Unity packages and 1 compressed file.",
                             "what it has, said instead (issue #225)")
            page.click("[data-pick-go='cancel']")
            page.close()

    def test_files_left_out_come_unticked(self):
        """Issue #225: the files your rules, or an earlier choice, leave out come unticked in Download new's list; ticked
        again, they go with the download, so Hoard forgets having left them out."""
        from unittest import mock
        seen = self.started()
        names = ["Avatar.unitypackage", "Avatar.psd", "Read me.txt"]
        choices = {"new": [], "skipped": [], "updates": [{"key": "gumroad:ghostfollower", "store": "gumroad",
                   "name": "Ghost Follower [VRChat]", "creator": "Pointless Creations", "files": 3, "names": names,
                   "out": ["Avatar.psd"]}]}
        with mock.patch.object(self.srv, "download_choices", lambda unlocked: choices):
            page = self.open()
            menu(page, "#storesBtn")
            page.click("#downloadAll")
            dialog = page.locator("#pickDialog")
            dialog.wait_for()
            self.assertIn("Choose files (2 of 3)", dialog.locator(".pk-files summary").inner_text())
            dialog.locator(".pk-files summary").click()
            self.assertFalse(dialog.locator("input[data-file='Avatar.psd']").is_checked())
            dialog.locator("input[data-file='Avatar.psd']").check()
            before = len(seen)
            page.click("#pickGo")
            self.after(page, seen, before)
            self.assertEqual(seen[-1][2].get("chosen"), {"gumroad:ghostfollower": {"shown": names, "chosen": names}},
                             "all ticked, said so: no longer left out")
            page.close()

    def test_a_product_whose_only_file_is_left_out(self):
        """A product with one file, which a rule leaves out: it comes unticked (there's nothing of it to download), and
        ticked, its file goes, whatever the rule says; it isn't remembered as left out either way."""
        from unittest import mock
        seen = self.started()
        choices = {"new": [{"key": "gumroad:fox model", "store": "gumroad", "name": "Fox Model", "creator": "Kitsu",
                            "files": 1, "names": ["model.psd"], "out": ["model.psd"]}], "skipped": [], "updates": []}
        with mock.patch.object(self.srv, "download_choices", lambda unlocked: choices):
            page = self.open()
            menu(page, "#storesBtn")
            page.click("#downloadAll")
            dialog = page.locator("#pickDialog")
            dialog.wait_for()
            box = dialog.locator("input[data-pick='gumroad:fox model']")
            self.assertFalse(box.is_checked(), "all of it left out: the product unticked")
            box.check()
            before = len(seen)
            page.click("#pickGo")
            self.after(page, seen, before)
            self.assertEqual(seen[-1][2].get("chosen"), {"gumroad:fox model": {"shown": ["model.psd"], "chosen": ["model.psd"]}})
            page.close()

    def test_rules_for_files_to_leave_out(self):
        """Issue #225: Settings' Files to leave out: a kind of file, or words in a file's name, from every store or one."""
        from unittest import mock
        with mock.patch.object(server, "save_config"):
            page = self.open()
            menu(page, "#settingsBtn")
            rules = page.locator("#fileRules")
            rules.locator("li.none").wait_for()
            page.select_option("#ruleWhat", "kind:layered")
            page.click("#ruleAdd")
            rules.locator("li", has_text="Layered images").wait_for()
            self.assertIn("from every store", rules.inner_text())
            page.select_option("#ruleWhat", "words")
            page.fill("#ruleWords", "Quest, android")
            page.select_option("#ruleStore", "booth")
            page.click("#ruleAdd")
            rules.locator("li", has_text="quest android").wait_for()

            def saved(want):   # (the rules are drawn at once and saved after, so what's saved may come a moment later)
                for _ in range(50):
                    if self.srv.cfg["file_rules"] == want:
                        break
                    page.wait_for_timeout(100)
                self.assertEqual(self.srv.cfg["file_rules"], want)
            saved([{"store": "all", "kind": "layered"}, {"store": "booth", "words": "quest android"}])
            rules.locator("li", has_text="Layered images").locator("[data-rule-out]").click()
            page.wait_for_function("() => document.querySelectorAll('#fileRules li').length === 1 && !document.querySelector('#fileRules').textContent.includes('Layered')")
            saved([{"store": "booth", "words": "quest android"}])
            # two changes before the first is saved: the second builds on the first, not on what was last saved
            slow = self.srv.save_settings
            with mock.patch.object(self.srv, "save_settings", lambda: time.sleep(0.4) or slow()):
                page.select_option("#ruleWhat", "kind:archive")
                page.click("#ruleAdd")
                page.select_option("#ruleWhat", "kind:blender")
                page.click("#ruleAdd")
                page.wait_for_function("() => document.querySelectorAll('#fileRules li').length === 3")
                for _ in range(40):
                    if len(self.srv.cfg["file_rules"]) == 3:
                        break
                    page.wait_for_timeout(100)
            self.assertEqual([r.get("kind") for r in self.srv.cfg["file_rules"]], [None, "archive", "blender"])
            self.srv.cfg["file_rules"] = []
            page.close()

    def test_files_with_one_name_are_one_choice(self):
        """Two files a store names alike can't be told apart when downloading, so they're one choice, said so."""
        from unittest import mock
        seen = self.started()
        choices = {"new": [], "skipped": [], "updates": [{"key": "gumroad:ghostfollower", "store": "gumroad",
                   "name": "Ghost Follower [VRChat]", "creator": "Pointless Creations", "files": 3,
                   "names": ["Avatar.zip", "Avatar.zip", "Read me.txt"]}]}
        with mock.patch.object(self.srv, "download_choices", lambda unlocked: choices):
            page = self.open()
            menu(page, "#storesBtn")
            page.click("#downloadAll")
            dialog = page.locator("#pickDialog")
            dialog.wait_for()
            dialog.locator(".pk-files summary").click()
            self.assertEqual(dialog.locator("input[data-file]").count(), 2)
            self.assertIn("(2 files)", dialog.locator(".pk-files").inner_text())
            dialog.locator("input[data-file='Avatar.zip']").uncheck()
            before = len(seen)
            page.click("#pickGo")
            self.after(page, seen, before)
            self.assertEqual(seen[-1][2].get("chosen"), {"gumroad:ghostfollower": {"shown": ["Avatar.zip", "Read me.txt"],
                                                                                    "chosen": ["Read me.txt"]}})
            page.close()

    def test_the_routine_check_asks(self):
        """Issue #113: what the routine check found, and a way to choose what to download from it, or put it off."""
        from hoard import jobs
        jobs.save_routine(found={"at": "2026-10-04T12:00:00+00:00", "new": 1, "updates": 0})
        self.addCleanup(storage.remove, jobs._routine_file(), missing_ok=True)
        page = self.open()
        note = page.locator("#routineNote")
        note.wait_for()
        self.assertIn("found 1 new product to download", note.inner_text())
        page.click("#routineChoose")
        page.locator("#pickDialog").wait_for()
        self.assertEqual(page.locator("#pickList input[type=checkbox]").count(), 1)
        page.click("[data-pick-go='cancel']")
        self.assertTrue(note.is_hidden())
        for _ in range(50):
            if jobs.routine_record()["found"] is None:
                break
            page.wait_for_timeout(100)
        self.assertIsNone(jobs.routine_record()["found"], "you've looked: it doesn't ask again")
        page.close()

    def test_download_several(self):
        """Issue #106: the selected products, downloaded as one job."""
        seen = self.started()
        page = self.open()
        if page.get_attribute("#stackCopies", "aria-pressed") == "true":
            page.click("#stackCopies")
        page.click("#selectBtn")
        page.locator(".slot", has_text="Someone Else").click()
        page.locator(".slot", has_text="Mochi").click()   # Payhip's: listed, not downloaded
        page.click("#bulkActs [data-main='0']")   # Download, the bar's main button here
        page.wait_for_function("() => true")
        for _ in range(50):
            if seen:
                break
            page.wait_for_timeout(100)
        self.assertEqual(seen[-1][0], "download")
        self.assertEqual(seen[-1][1], ["gumroad"])
        self.assertEqual(seen[-1][2].get("keys"), ["gumroad:ghostfollower"])
        page.close()


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class HighlightsAndAccessibility(IsolatedTestCase):
    """The open item stays marked, things you own twice have striped spines, and the Accessibility settings
    apply to the page: text size, reduced motion, and animated pictures paused as stills."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        # Stack copies off: Rusk, owned on two stores, shows as two striped tiles (StackingAcrossStores stacks them)
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": cls.tmp.name, "setup_done": True,
                                                       "ui": {"stack": False}}, lan=False)
        with cls.srv.lib.lock:   # in memory only
            cls.srv.lib.data["items"] = [
                library.item("booth", "111", name="Rusk", creator="Kitsu Studio", thumbnail=THUMB),
                library.item("gumroad", "abc", name="Rusk", creator="Kitsu Studio"),
                library.item("booth", "222", name="Mochi", creator="Kitsu Studio")]
        library.THUMB_DIR.mkdir(parents=True, exist_ok=True)
        cls.cached = library.THUMB_DIR / (hashlib.sha1(THUMB.encode()).hexdigest() + ".png")
        cls.cached.write_bytes(png())
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        storage.remove(cls.cached, missing_ok=True)
        cls.tmp.cleanup()

    def setUp(self):
        self.srv.cfg["display"] = {"text_size": 100, "pause_animations": False, "reduce_motion": False}

    def open(self):
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.get_by_text("Mochi").first.wait_for()
        return page

    SAMPLE_SPLASH = """window.__splash = 0;   // how visible the splash got, sampled as the page loads
        setInterval(() => { const e = document.getElementById("splash");
                            if (e) window.__splash = Math.max(window.__splash, +getComputedStyle(e).opacity); }, 25);"""

    def test_counts_and_times_read_naturally(self):
        """One thing from one store isn't "1 things from 1 stores.", one owned twice isn't "1 are owned", and a time left
        just under an hour or two is "1 h 0 min" or "2 h 0 min", never "60 min" or "1 h 60 min"."""
        page = self.open()
        totals = page.locator("#totals")
        self.assertEqual(page.evaluate("[59, 100, 3569, 3590, 7170, 5460].map(timeLeft)"),
                         ["59 s", "2 min", "59 min", "1 h 0 min", "2 h 0 min", "1 h 31 min"])
        page.evaluate("""() => { const L = APP.views.library;
            L.DATA.stores = { booth: { count: 2 }, gumroad: { count: 1 } }; L.render(); }""")
        self.assertEqual(totals.inner_text(), "3 things from 2 stores. 2 are owned on more than one store.")
        page.evaluate("""() => { const L = APP.views.library;
            L.DATA.stores = { booth: { count: 1 } };
            L.DATA.items = L.DATA.items.filter(a => a.name === "Mochi" || a.store === "gumroad"); L.render(); }""")
        self.assertEqual(totals.inner_text(), "2 things from 1 store. 1 is owned on more than one store.")
        page.evaluate("""() => { const L = APP.views.library;
            L.DATA.items = L.DATA.items.filter(a => a.name === "Mochi"); L.render(); }""")
        self.assertEqual(totals.inner_text(), "1 thing from 1 store.")
        page.close()

    def test_the_splash_screen(self):
        """Issue #50: the logo shows while the window's first page reads your library, for at least a moment, then
        goes; later pages only show it when reading takes a while; and it goes even when reading fails."""
        import time
        page = self.browser.new_page()
        page.add_init_script(self.SAMPLE_SPLASH)
        began = time.monotonic()
        goto(page, self.srv.entry_url())
        self.assertIn("first", page.locator("#splash").get_attribute("class") or "")
        page.get_by_text("Mochi").first.wait_for(state="attached")
        page.locator("#splash").wait_for(state="detached")
        self.assertGreater(time.monotonic() - began, 1.1, "on screen for a moment, not a flicker")
        self.assertEqual(page.evaluate("window.__splash"), 1)
        page.get_by_text("Mochi").first.click()   # nothing in the way once it's gone

        # a later page (the same window): not straight away; only once reading takes a while
        goto(page, f"{self.srv.url}downloads")
        self.assertNotIn("first", page.locator("#splash").get_attribute("class") or "")
        page.locator("#splash").wait_for(state="detached")

        def slow(route):
            time.sleep(1.0)
            route.continue_()
        page.route("**/api/library*", slow)
        goto(page, f"{self.srv.url}")
        page.locator("#splash").wait_for(state="detached", timeout=10000)
        self.assertEqual(page.evaluate("window.__splash"), 1, "shown while reading took a while")
        page.close()

        page = self.browser.new_page()   # a new window whose library can't be read
        page.route("**/api/library*", lambda route: route.abort())
        goto(page, self.srv.entry_url())
        page.locator("#splash").wait_for(state="detached", timeout=10000)
        page.close()

    def test_the_splash_talks_and_counts(self):
        """Issue #200: while the page reads, a few friendly words that change, and how far Hoard has got (the
        products read of all of them, then what's downloaded), from the server's own count."""
        from hoard import loading
        page = self.browser.new_page()
        held = []
        page.route("**/api/library*", lambda route: held.append(route))   # (reading takes a while)
        loading.step("library", "products", 40, 100)
        self.addCleanup(loading.finished, "library")
        goto(page, self.srv.entry_url())
        count = page.locator("#splash .splash-count .n")
        count.wait_for()
        self.assertEqual(count.inner_text(), "Reading your library: 40 of 100")
        self.assertEqual(page.locator("#splash .splash-bar").get_attribute("aria-valuenow"), "40")
        self.assertRegex(page.locator("#splash .splash-quote").inner_text(), r"\w.*\.\.\.$")
        loading.step("library", "downloads", 3, 4)
        page.wait_for_function("() => document.querySelector('#splash .splash-count .n').textContent"
                               " === \"Looking at what's downloaded: 3 of 4\"")
        for _ in range(100):
            if held:
                break
            page.wait_for_timeout(50)
        held[0].continue_()
        page.locator("#splash").wait_for(state="detached", timeout=10000)
        page.get_by_text("Mochi").first.wait_for()
        page.close()

    def test_the_open_item_is_marked(self):
        page = self.open()
        mochi = page.locator(".slot", has_text="Mochi")
        mochi.click()
        page.locator("#detail.open").wait_for()
        self.assertEqual(mochi.get_attribute("aria-current"), "true")
        self.assertEqual(page.locator('.slot[aria-current="true"]').count(), 1)
        page.locator(".slot", has_text="Rusk").first.click()
        self.assertIsNone(mochi.get_attribute("aria-current"), "only the one that's open")
        page.keyboard.press("Escape")
        page.wait_for_function("() => !document.querySelector('.slot[aria-current]')")
        page.close()

    def test_locking_closes_a_hidden_items_details(self):
        """Issue #23: locking the hidden library closes the open hidden item's details and empties them."""
        from hoard import marks
        store = marks.MarkStore()
        self.addCleanup(storage.remove, store.path, missing_ok=True)
        store.set_pin("2468")
        mochi = next(i for i in self.srv.lib.data["items"] if i["name"] == "Mochi")
        store.change("hidden", {library.tag_key(mochi["store"], mochi["name"])}, True)
        page = self.browser.new_page()
        goto(page, self.srv.entry_url())
        page.get_by_text("Rusk").first.wait_for()
        page.click('#views [data-view="hidden"]')
        page.fill("#pinInput", "2468")
        page.click("#pinOk")
        page.locator(".slot", has_text="Mochi").click()
        page.locator("#detail.open").wait_for()
        page.click('#viewBar [data-privacy="lock"]')
        page.get_by_text("Hidden products locked.").wait_for()
        self.assertEqual(page.locator("#detail.open").count(), 0, "the details closed with the lock")
        self.assertNotIn("Mochi", page.locator("#detail").inner_html(), "and nothing of the item is left in them")
        self.assertEqual(page.get_by_text("Mochi").count(), 0)
        page.close()

    def test_owned_twice_is_striped(self):
        page = self.open()
        rusk = page.locator(".slot", has_text="Rusk")
        self.assertEqual(rusk.count(), 2)
        for i in range(2):
            self.assertIn("dup", rusk.nth(i).locator(".notch").get_attribute("class"))
            self.assertIn("also on", rusk.nth(i).get_attribute("aria-label"))
        self.assertNotIn("dup", page.locator(".slot", has_text="Mochi").locator(".notch").get_attribute("class"))
        page.close()

    def test_display_settings(self):
        self.srv.cfg["display"] = {"text_size": 130, "pause_animations": True, "reduce_motion": True}
        page = self.open()
        self.assertEqual(page.evaluate("document.documentElement.style.zoom"), "1.3")
        self.assertTrue(page.evaluate("document.body.classList.contains('less-motion')"))
        page.wait_for_function("() => !!document.querySelector('.slot canvas.still')")
        self.assertEqual(page.locator(".slot img").count(), 0, "every picture is a still")
        # turned off from Settings: the pictures move again, straight away
        from playwright.sync_api import expect
        menu(page, "#settingsBtn")
        # uncheck() reads the box straight away, so wait for Settings to have filled it in first
        expect(page.locator("#setPause")).to_be_checked()
        page.locator("#setPause").uncheck()
        page.locator("#setMotion").uncheck()
        page.select_option("#setTextSize", "100")   # each saved as it's changed
        page.wait_for_function("() => !document.querySelector('canvas.still')")
        page.wait_for_function("() => document.documentElement.style.zoom === ''")
        self.assertEqual(page.evaluate("document.documentElement.style.zoom"), "")
        self.assertFalse(page.evaluate("document.body.classList.contains('less-motion')"))
        self.assertEqual(self.srv.cfg["display"], {"text_size": 100, "pause_animations": False, "reduce_motion": False})
        page.close()


    def test_a_request_that_couldnt_be_sent_is_sent_again(self):
        """A connection refused for a moment (a computer short of network buffers, as Windows CI was) doesn't leave
        the page saying Hoard isn't running: a request that only reads is sent again. The sign-in exchange too."""
        page = self.browser.new_page()
        dropped = []

        def once(route):
            if route.request.url.split("?")[0].rsplit("/", 1)[-1] not in dropped:
                dropped.append(route.request.url.split("?")[0].rsplit("/", 1)[-1])
                return route.abort("connectionrefused")
            return route.continue_()
        page.route("**/api/enter", once)
        page.route("**/api/library", once)
        goto(page, self.srv.entry_url())
        page.get_by_text("Mochi").first.wait_for(timeout=10000)
        self.assertEqual(sorted(dropped), ["enter", "library"], "each was refused once, then sent again")
        self.assertNotIn("isn't running", page.inner_text("body"))
        page.close()

    def test_glow_and_store_colours(self):
        """Issue #112: the glow can be turned off, and store colours changed for colour blindness or to your own."""
        from unittest import mock
        from playwright.sync_api import expect
        colour = "() => getComputedStyle(document.documentElement).getPropertyValue('--booth').trim().toLowerCase()"
        with mock.patch.object(server, "save_config"):
            page = self.open()
            standard = page.evaluate(colour)
            menu(page, "#settingsBtn")
            expect(page.locator("#setGlowOn")).to_be_checked()
            page.locator("#setGlowOn").uncheck()
            page.wait_for_function("() => document.body.classList.contains('no-glow')")
            self.assertFalse(page.locator("#glow").is_visible())
            page.select_option("#setColours", "colourblind")
            page.wait_for_function(f"() => ({colour})() !== '{standard}'")
            self.assertIn(page.evaluate(colour), ("#e69f00", "#a86a00"))
            page.select_option("#setColours", "custom")
            expect(page.locator("#customColours input[data-colour='booth']")).to_be_visible()
            page.locator("#customColours input[data-colour='booth']").fill("#123456")
            page.wait_for_function(f"() => ({colour})() === '#123456'")
            self.assertEqual(self.srv.cfg["display"]["custom_colours"]["booth"], "#123456")
            self.assertEqual(len(self.srv.cfg["display"]["custom_colours"]), 6, "every store's colour, as shown")
            page.select_option("#setColours", "standard")
            page.wait_for_function(f"() => ({colour})() === '{standard}'")
            self.assertTrue(page.locator("#customColours").is_hidden())
            self.assertFalse(self.srv.cfg["display"]["glow"])
            page.close()

    def test_your_own_themes(self):
        """Settings, Appearance: Import a theme... adds a theme file you made (the website's theme builder) to a Yours
        tab, opened, and chooses it, the page in its colours and shapes at once; Remove this theme takes it away again,
        Hoard's own theme in its place; a file that isn't a theme changes nothing."""
        import json as _json
        import shutil
        from unittest import mock
        from playwright.sync_api import expect
        cave = "() => getComputedStyle(document.documentElement).getPropertyValue('--cave').trim().toUpperCase()"
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, True)
        good, bad = folder / "Lagoon.hoardtheme", folder / "Nope.hoardtheme"
        good.write_text(_json.dumps({"format": "hoard-theme", "version": 1, "name": "Lagoon", "shapes": "cut",
                                     "dark": {**themes.THEMES["frost"]["dark"], "cave": "#0A2030"},
                                     "light": themes.THEMES["frost"]["light"]}), "utf-8")
        bad.write_text(_json.dumps({"format": "hoard-theme", "name": "Nope", "dark": {"cave": "url(x)"}}), "utf-8")
        with mock.patch.object(server, "save_config"):
            page = self.open()
            menu(page, "#settingsBtn")
            page.check("#setModeDark")
            page.wait_for_function(f"() => ({cave})() === '#211C18'")
            expect(page.locator("#themeRemove")).to_be_hidden()
            expect(page.locator('[data-tp-group="mine"]')).to_have_count(0)
            page.set_input_files("#themeFile", str(bad))
            page.wait_for_timeout(600)
            self.assertEqual(page.evaluate(cave), "#211C18")
            self.assertFalse(self.srv.cfg["display"].get("my_themes"))
            page.set_input_files("#themeFile", str(good))
            page.wait_for_function(f"() => ({cave})() === '#0A2030'")
            page.wait_for_function("() => document.documentElement.dataset.look === 'my-lagoon'")
            expect(page.locator('[data-tp-group="mine"]')).to_have_attribute("data-state", "active")
            expect(page.locator('.tp-card.chosen')).to_have_attribute("data-theme", "my-lagoon")
            expect(page.locator('.tp-card.chosen .tp-name')).to_have_text("Lagoon")
            self.assertEqual(self.srv.cfg["display"]["theme"], "my-lagoon")
            expect(page.locator("#themeRemove")).to_be_visible()
            page.click("#themeRemove")
            page.locator("dialog[open] button", has_text="Remove").click()
            page.wait_for_function(f"() => ({cave})() === '#211C18'")
            expect(page.locator('[data-tp-group="mine"]')).to_have_count(0)
            expect(page.locator("#themeRemove")).to_be_hidden()
            self.assertEqual(self.srv.cfg["display"]["theme"], "hoard")
            page.close()

    def test_themes_and_light_or_dark(self):
        """Settings, Appearance: a theme and Light or Dark change the page at once, and the page is served in them. The
        themes are in tabs by kind (ui/ThemePicker.svelte): the chosen one's tab is open, and marked, and its card is
        ticked; each card's picture is in the mode you'll see."""
        from unittest import mock
        from playwright.sync_api import expect
        cave = "() => getComputedStyle(document.documentElement).getPropertyValue('--cave').trim().toUpperCase()"
        with mock.patch.object(server, "save_config"):
            page = self.open()
            menu(page, "#settingsBtn")
            expect(page.locator('input[name="setTheme"][value="hoard"]')).to_be_checked()
            self.assertEqual(page.locator('input[name="setTheme"]').count(), len(themes.THEMES), "one for each, in every tab")
            expect(page.locator('[data-tp-group="classic"]')).to_have_attribute("data-state", "active")
            expect(page.locator('[data-tp-group="classic"] .tp-here')).to_be_visible()
            expect(page.locator('.tp-card.chosen')).to_have_attribute("data-theme", "hoard")
            self.assertIn("Dragonfire", page.locator('[data-tp-group="nature"]').get_attribute("title"), "its themes, named")
            expect(page.locator("#setModeSystem")).to_be_checked()
            page.check("#setModeDark")
            page.wait_for_function(f"() => ({cave})() === '#211C18'")
            picture = "t => getComputedStyle(document.querySelector(`.tp-card[data-theme=\"${t}\"] .tp-shot`)).getPropertyValue('--p-cave').trim().toUpperCase()"
            self.assertEqual(page.evaluate(picture, "dragonfire"), "#1A1210", "in the mode you'll see")
            page.click('[data-tp-group="nature"]')
            page.check('input[name="setTheme"][value="dragonfire"]')
            page.wait_for_function(f"() => ({cave})() === '#1A1210'")
            expect(page.locator('.tp-card.chosen')).to_have_attribute("data-theme", "dragonfire")
            expect(page.locator('[data-tp-group="nature"] .tp-here')).to_be_visible()
            # a theme whose save is refused: Settings, filled again as the settings are (the server's answer has them),
            # unchecks it
            import json as _json
            refused = _json.dumps({"ok": False, "error": "Not saved", "settings": page.evaluate("SETTINGS")})
            page.route("**/api/settings", lambda route: route.fulfill(status=400, content_type="application/json", body=refused)
                       if route.request.method == "POST" else route.continue_())
            # (a click, not check(): check() wants it still checked after, and the refusal can uncheck it before that)
            page.click('input[name="setTheme"][value="geode"]')
            expect(page.locator('input[name="setTheme"][value="dragonfire"]')).to_be_checked()
            expect(page.locator('input[name="setTheme"][value="geode"]')).not_to_be_checked()
            page.unroute("**/api/settings")
            expect(page.locator('[data-tp-group="classic"] .tp-here')).to_have_count(0)
            self.assertEqual((self.srv.cfg["display"]["theme"], self.srv.cfg["display"]["mode"]), ("dragonfire", "dark"))
            page.check("#setModeLight")
            page.wait_for_function(f"() => ({cave})() === '#F3ECE8'")
            self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).colorScheme"), "light")
            page.wait_for_function(f"() => ({picture})('dragonfire') === '#F3ECE8'")
            # Neon Circuit: its shapes too (data-look) as soon as it's chosen, and gone with another theme; its
            # screen's lines go with the coloured glow
            lines = "() => getComputedStyle(document.body, '::after').backgroundImage"
            self.assertIsNone(page.evaluate("document.documentElement.dataset.look || null"))
            page.click('[data-tp-group="neon"]')
            self.assertTrue(page.locator('.tp-card[data-theme="redline"] .tp-shot').evaluate("e => e.classList.contains('shaped')"))
            box = page.locator('.tp-card[data-theme="redline"] .tp-shot').bounding_box()   # (its picture, clicked: a
            page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)      # shaped one's cut corners lifted it over its button)
            page.wait_for_function("() => document.documentElement.dataset.look === 'redline'")
            self.assertIn("repeating-linear-gradient", page.evaluate(lines), "Redline's shapes are Neon Circuit's")
            page.check('input[name="setTheme"][value="neon"]')
            page.wait_for_function("() => document.documentElement.dataset.look === 'neon'")
            self.assertIn("repeating-linear-gradient", page.evaluate(lines))
            page.uncheck("#setGlowOn")
            page.wait_for_function(f"() => !({lines})().includes('gradient')")
            page.check("#setGlowOn")
            page.wait_for_function(f"() => ({lines})().includes('gradient')")
            page.click('[data-tp-group="nature"]')
            page.check('input[name="setTheme"][value="dragonfire"]')
            page.wait_for_function("() => !('look' in document.documentElement.dataset)")
            self.assertNotIn("gradient", page.evaluate(lines))
            page.close()
            page = self.browser.new_page()   # opened again: in the theme from the first moment
            goto(page, self.srv.entry_url())
            self.assertEqual(page.evaluate(cave), "#F3ECE8")
            page.close()

    def test_the_largest_text_still_fits_the_window(self):
        """Issue #48: at the Largest text size, Settings (and everything else sized to the window) grew taller and
        wider than the window, so you couldn't scroll to Save to make the text smaller again."""
        from unittest import mock
        fits = """() => {
          const out = [];
          for (const el of document.querySelectorAll("#settingsPanel, .side")) {
            if (el.hidden || getComputedStyle(el).display === "none") continue;
            el.scrollTop = el.scrollHeight;   // as far down as it goes
            const r = el.getBoundingClientRect();
            if (r.bottom > innerHeight + 1 || r.right > innerWidth + 1) out.push(`${el.id || el.className}: ${Math.round(r.right)}x${Math.round(r.bottom)}`);
          }
          const x = document.querySelector("#settingsPanel .win-x").getBoundingClientRect();   // it can be closed
          if (x.bottom > innerHeight + 1 || x.right > innerWidth + 1) out.push(`close at ${Math.round(x.right)}x${Math.round(x.bottom)}`);
          const body = document.querySelector("#settingsPanel .win-body");
          body.scrollTop = body.scrollHeight;   // and scrolled to the end, its last line shows
          const end = document.querySelector("#setupAgain").getBoundingClientRect();
          if (end.bottom > innerHeight + 1) out.push(`the end of Settings at ${Math.round(end.bottom)}`);
          return out;
        }"""
        with mock.patch.object(server, "save_config"):
            page = self.open()
            page.set_viewport_size({"width": 1000, "height": 640})
            menu(page, "#settingsBtn")
            page.wait_for_function("() => document.querySelector('#setTextSize').value === '100'")
            page.select_option("#setTextSize", "150")   # saved and applied as it's chosen
            page.wait_for_function("() => document.documentElement.style.zoom === '1.5'")
            for where in ("library", "downloads"):
                if where == "downloads":
                    goto(page, f"{self.srv.url}downloads")
                    page.wait_for_function("() => document.documentElement.style.zoom === '1.5'")
                if page.locator("#settingsPanel").is_hidden():
                    menu(page, "#settingsBtn")
                page.locator("#setTextSize").wait_for()
                self.assertEqual(page.evaluate(fits), [], where)
            page.select_option("#setTextSize", "100")   # and the text size can be put back from there
            page.wait_for_function("() => document.documentElement.style.zoom === ''")
            page.close()

@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class SetupAssistant(IsolatedTestCase):
    """Issue #34: a sign-in started from the setup assistant keeps going if the assistant is closed, and the
    library page has to pick it up; before, nothing watched it any more and the item counts stayed at 0."""

    def test_closing_the_assistant_during_a_sign_in(self):
        """Run again from Settings (the first time through, it can't be closed: see the next test)."""
        import time
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp.name, "setup_done": True},
                               lan=False)
        done = threading.Event()

        def sign_in(task, stores, **_kw):   # stands in for the sign-in window and the reading after it
            def run():
                srv.jobs.state.update(running=True, task="login", store=stores[0], message="Waiting for you to sign in")
                done.wait(20)
                srv.lib.replace_store(stores[0], [library.item(stores[0], f"k{i}", name=f"Thing {i}", creator="Kitsu")
                                                  for i in range(4)])
                srv.jobs.state.update(running=False, task=None, message="Library updated")
            threading.Thread(target=run, daemon=True).start()
            return True

        with srv.lib.lock:
            srv.lib.data["items"], srv.lib.data["stores"] = [], {}
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as p, mock.patch.object(srv.jobs, "start", side_effect=sign_in), \
                mock.patch.object(srv.lib, "save"):   # in memory only, as elsewhere here
            browser = p.chromium.launch()
            page = browser.new_page()
            goto(page, srv.entry_url())
            page.wait_for_function("() => typeof openSetup === 'function' && document.readyState === 'complete'")
            page.evaluate("openSetup()")   # Set up Hoard, from Settings
            page.locator("#setup:not([hidden])").wait_for()
            for _ in range(9):   # each step saves on the way out: wait for the next one before going on
                if page.locator('#setupBody [data-signin="gumroad"]').count():
                    break
                title = page.locator("#setupTitle").inner_text()
                page.click("#setupNext")
                page.wait_for_function("t => document.querySelector('#setupTitle').textContent !== t", arg=title)
            page.click('#setupBody [data-signin="gumroad"]')
            page.wait_for_function("() => /sign in/i.test(document.querySelector('#signinProgress').textContent)")
            page.keyboard.press("Escape")   # closed while the sign-in is still going
            self.assertTrue(page.locator("#setup").is_hidden())
            time.sleep(1.5)
            done.set()
            page.locator("#storeSeg", has_text="Gumroad").wait_for(timeout=10000)
            self.assertIn("4", page.locator('#storeSeg [data-store="gumroad"]').inner_text())
            self.assertEqual(page.locator(".slot").count(), 4)
            browser.close()


    def test_the_first_time_it_goes_through_to_the_end(self):
        """Issue #21: the first time Hoard starts, the assistant can't be skipped or closed, and going on from a step
        that isn't done (no browser, no store picked, no sign-in) asks first, so nobody is kept out of Hoard."""
        from hoard import setup
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp.name, "setup_done": False},
                               lan=False)
        with srv.lib.lock:   # a first start: nothing in the library yet, so the assistant opens by itself
            srv.lib.data["items"], srv.lib.data["stores"] = [], {}
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        ready = {"value": False}
        status = lambda cfg: {"channel": "chromium", "name": "Hoard's browser", "ready": ready["value"],  # noqa: E731
                              "can_install": not ready["value"], "note": ""}
        with sync_playwright() as p, mock.patch.object(setup, "browser_status", status), \
                mock.patch.object(server, "save_config"), mock.patch.object(setup, "signed_in", lambda cfg, s: False):
            browser = p.chromium.launch()
            page = browser.new_page()
            page.on("dialog", lambda d: self.fail(f"the browser's own dialog: {d.message}"))
            goto(page, srv.entry_url())
            page.locator("#setup:not([hidden])").wait_for()
            self.assertTrue(page.locator("#setupSkip").is_hidden(), "no Skip the first time")
            page.keyboard.press("Escape")
            self.assertTrue(page.locator("#setup").is_visible(), "and Escape doesn't close it")
            page.locator("#setupTitle", has_text="Choose your language").wait_for()
            page.click("#setupNext")   # the language, as it is: on without reloading
            page.locator("#setupTitle", has_text="Make Hoard easier to use").wait_for()
            page.click("#setupNext")   # nothing changed there
            page.locator("#setupTitle", has_text="Choose a style").wait_for()
            page.click("#setupNext")   # Standard, as it is
            page.locator("#setupTitle", has_text="Welcome to Hoard").wait_for()
            page.click("#setupNext")   # welcome
            page.locator("#setupTitle", has_text="Which stores").wait_for()   # (no step for Hoard 1.x any more: #339)
            boxes = page.locator("#setupBody [data-pick]").all()
            self.assertFalse(any(b.is_checked() for b in boxes), "the first time, nothing you haven't used is ticked")
            page.check('#setupBody [data-pick="payhip"]')   # a choice made, then changed
            for box in boxes:
                box.uncheck()
            page.click("#setupNext")   # no store: asked too, and "no" stays
            page.locator("#askDialog[open]").wait_for()
            self.assertIn("Go on without a store?", page.locator("#askText").inner_text())
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            self.assertIn("Which stores", page.locator("#setupTitle").inner_text())
            page.click("#setupNext")
            page.click("#askDialog[open] button[value=yes]")   # only your own files: no browser, and nothing to sign in to
            page.locator("#setupTitle", has_text="Where should downloads go?").wait_for()
            self.assertEqual([s for s in page.evaluate("setupSteps()") if s in ("browser", "signin", "payhip")], [])
            page.evaluate("() => { SETUP.step = setupSteps().length - 1; renderSetup(); }")
            self.assertIn("Hoard opens Local", page.locator("#setupBody").inner_text())
            page.evaluate("() => { SETUP.step = setupSteps().indexOf('stores'); renderSetup(); }")
            page.check('#setupBody [data-pick="gumroad"]')
            page.click("#setupNext")
            page.locator("#setupTitle", has_text="The browser Hoard signs in with").wait_for()
            page.click("#setupNext")   # no browser: asked, and "no" stays on the step
            page.locator("#askDialog[open]").wait_for()
            self.assertIn("browser isn't installed", page.locator("#askText").inner_text())
            self.assertIn("Set up Hoard again", page.locator("#askText").inner_text(), "and where to do it later")
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            self.assertIn("browser", page.locator("#setupTitle").inner_text(), "held on the step")
            page.click("#setupNext")
            page.click("#askDialog[open] button[value=yes]")   # "yes" goes on without it (an install that failed)
            page.locator("#setupTitle", has_text="Sign in to your stores").wait_for()
            page.click("#setupNext")   # nobody signed in: asked, in Hoard's own dialog, and "no" stays
            page.locator("#askDialog[open]").wait_for()
            self.assertIn("haven't signed in to any store", page.locator("#askText").inner_text())
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            self.assertIn("Sign in to your stores", page.locator("#setupTitle").inner_text())
            page.click("#setupNext")
            page.click("#askDialog[open] button[value=yes]")   # "yes" goes on
            page.locator("#setupTitle", has_text="Where should downloads go?").wait_for()
            browser.close()

    def test_choosing_what_closing_the_window_does(self):
        """In Hoard's own window, the assistant asks whether closing the window keeps Hoard running (minimized to
        the taskbar) or quits it, as Settings' Closing Hoard does. In a browser, closing is the browser's: not asked."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp.name, "setup_done": True,
                                                   "close_to_taskbar": True}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as p, mock.patch.object(server, "save_config"):
            browser = p.chromium.launch()
            page = browser.new_page()
            goto(page, srv.entry_url())
            page.wait_for_function("() => DATA && DATA.version")
            page.evaluate("openSetup()")
            page.locator("#setup:not([hidden])").wait_for()
            self.assertNotIn("closing", page.evaluate("setupSteps()"), "Hoard in a browser: nothing to minimize")
            page.evaluate("closeSetup()")
            srv.hide_window = lambda: None   # Hoard's own window
            page.evaluate("load()")
            page.wait_for_function("() => DATA.can_background")
            page.evaluate("openSetup().then(() => { SETUP.step = setupSteps().indexOf('closing'); renderSetup(); })")
            page.locator("#setupTitle", has_text="When you close Hoard's window").wait_for()
            self.assertTrue(page.locator('input[name="setupClose"][value="background"]').is_checked(), "as it's set now")
            page.check('input[name="setupClose"][value="quit"]')
            page.click("#setupNext")
            page.locator("#setupTitle", has_text="Hoard's ready").wait_for()
            self.assertIs(srv.cfg["close_to_taskbar"], False)
            page.click("#setupBack")
            page.locator("#setupTitle", has_text="When you close Hoard's window").wait_for()
            self.assertTrue(page.locator('input[name="setupClose"][value="quit"]').is_checked(), "and shown as chosen")
            browser.close()

    def test_the_parts_of_hoard_you_use(self):
        """Issue #439: a step chooses the parts of Hoard you'll use: a preset (Avatar creator, World creator, Just my
        library, Everything) that says what it turns on, or each part's switch; Products for adults is its own choice,
        which no preset changes. Going on saves them, and Settings' Features shows the same."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp.name, "setup_done": True}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as p, mock.patch.object(server, "save_config"):
            browser = p.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            goto(page, srv.entry_url())
            page.wait_for_function("() => DATA && DATA.version")
            page.evaluate("openSetup().then(() => { SETUP.step = setupSteps().indexOf('features'); renderSetup(); })")
            page.locator("#setupTitle", has_text="What will you use Hoard for?").wait_for()
            presets = page.locator("[data-preset]")
            self.assertIn("Avatar creator", presets.first.inner_text())
            self.assertIn("your Unity projects", presets.first.inner_text(), "each says what it turns on")
            self.assertEqual([x.get_attribute("data-preset") for x in presets.all()], ["avatar", "world", "library", "everything"])
            self.assertTrue(page.is_checked('[data-preset="everything"] input'), "everything's on, to start with")
            switch = lambda key: page.locator(f'[data-setup-feature="{key}"] input')   # noqa: E731
            page.check('[data-preset="world"] input')
            got = {k: switch(k).is_checked() for k in ("local", "sets", "wishlists", "prices", "projects", "notifications", "adult")}
            self.assertEqual(got, {"local": True, "sets": True, "wishlists": False, "prices": False, "projects": True,
                                   "notifications": True, "adult": True}, "Products for adults: as it was")
            self.assertTrue(switch("prices").is_disabled(), "Prices needs Wishlists")
            switch("adult").uncheck()
            self.assertTrue(page.is_checked('[data-preset="world"] input'), "Products for adults isn't a preset's")
            switch("projects").uncheck()   # by hand: no preset is quite it now
            self.assertEqual(page.locator("[data-preset] input:checked").count(), 0)
            self.assertEqual(page.evaluate("() => UI.features && UI.features.projects"), None, "nothing saved yet")
            page.click("#setupNext")
            page.wait_for_function("() => UI.features && UI.features.projects === false")
            want = {"local": True, "sets": True, "wishlists": False, "prices": False, "projects": False, "notifications": True, "adult": False}
            for _ in range(50):
                if (srv.cfg.get("ui") or {}).get("features") == want:
                    break
                page.wait_for_timeout(100)
            self.assertEqual(srv.cfg["ui"]["features"], want, "saved")
            self.assertEqual(page.evaluate("() => document.documentElement.dataset.off"), "wishlists prices projects adult")
            page.evaluate("closeSetup()")
            menu(page, "#settingsBtn")
            shown = page.evaluate("() => Object.fromEntries([...document.querySelectorAll('[data-feature-switch]')]"
                                  ".map(l => [l.dataset.featureSwitch, l.querySelector('input').checked]))")
            self.assertEqual(shown, want, "Settings' Features shows the same")
            self.assertEqual(errors, [])
            browser.close()

    def test_choosing_the_browser_in_the_setup_assistant(self):
        """The assistant's browser step offers the browsers on this computer Hoard can sign in with (Edge, Brave...)
        and its own, and saves the one chosen at once."""
        from hoard import browser as hb, setup as hs
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp.name, "setup_done": True,
                                                   "browser_channel": "msedge"}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        here = lambda channel, cfg=None: channel in ("msedge", "brave")  # noqa: E731
        with sync_playwright() as p, mock.patch.object(server, "save_config"), \
                mock.patch.object(hb, "channel_installed", here), mock.patch.object(hs, "channel_installed", here), \
                mock.patch.object(hs, "own_browser_installed", lambda: True):
            browser = p.chromium.launch()
            page = browser.new_page()
            goto(page, srv.entry_url())
            page.wait_for_function("() => DATA && DATA.version")
            page.evaluate("openSetup().then(() => { SETUP.step = setupSteps().indexOf('browser'); renderSetup(); })")
            page.locator("#setupTitle", has_text="The browser Hoard signs in with").wait_for()
            self.assertEqual(page.evaluate("[...document.querySelectorAll('#setupBrowser option')].map(o => [o.value, o.textContent])"),
                             [["msedge", "Microsoft Edge"], ["brave", "Brave"], ["chromium", "Hoard's own browser"]])
            self.assertEqual(page.locator("#setupBrowser").input_value(), "msedge", "as it's set now")
            page.select_option("#setupBrowser", "brave")
            page.locator("#setupBody .status", has_text="Brave is ready.").wait_for()
            self.assertEqual(srv.cfg["browser_channel"], "brave")
            browser.close()

    def test_notifications_in_the_setup_assistant(self):
        """Issue #288: where Apprise is installed, the assistant has a notifications step: a service, its fields made
        into an address and added, a test sent to it, and what's sent ticked. Skipped (Next with nothing added), it
        changes nothing; without Apprise, there's no step."""
        from hoard import alerts, vault
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp.name, "setup_done": True,
                                                   "allow_unprotected_signins": True, "apprise_events": []}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        self.addCleanup(vault.forget_key, srv.cfg, alerts.SECRET)
        sent = []
        with sync_playwright() as p, mock.patch.object(server, "save_config"), \
                mock.patch.object(alerts, "_kept", None), mock.patch.object(alerts, "_described", None), \
                mock.patch.object(alerts, "deliver", lambda addresses, *a, **k: sent.append(addresses)):
            browser = p.chromium.launch()
            page = browser.new_page()
            goto(page, srv.entry_url())
            page.wait_for_function("() => DATA && DATA.version")
            with mock.patch.object(alerts, "available", lambda: False):
                page.evaluate("openSetup()")
                page.locator("#setup:not([hidden])").wait_for()
                self.assertNotIn("notifications", page.evaluate("setupSteps()"), "no Apprise: no step")
                page.evaluate("closeSetup()")
            with mock.patch.object(alerts, "available", lambda: True):
                page.evaluate("openSetup().then(() => { SETUP.step = setupSteps().indexOf('notifications'); renderSetup(); })")
                page.locator("#setupTitle", has_text="Get Hoard's news where you are").wait_for()
                self.assertEqual(page.locator("#setupNotifyList li").count(), 0)
                self.assertTrue(page.is_checked("[data-setup-event='new']"), "the routine check's finds, to start with")
                self.assertFalse(page.is_checked("[data-setup-event='tasks']"))
                page.click("#setupNext")   # skipped: nothing added, nothing chosen
                page.locator("#setupTitle", has_text="Hoard's ready").wait_for()
                self.assertEqual(srv.cfg["apprise_events"], [])
                self.assertEqual(alerts.urls(srv.cfg), [])
                page.click("#setupBack")
                page.locator("#setupTitle", has_text="Get Hoard's news where you are").wait_for()
                page.select_option("#setupNotifyService", "discord")
                self.assertEqual(page.locator("#setupNotifyFields a").get_attribute("href"), "https://appriseit.com/services/discord/")
                page.fill('#setupNotifyFields [data-apprise-field="hook"]', "https://example.com/not-discord")
                page.click("#setupNotifyAdd")
                self.assertIn("isn't an address yet", page.locator("#setupNotifyNote").inner_text())
                page.fill('#setupNotifyFields [data-apprise-field="hook"]', "https://discord.com/api/webhooks/123/AbC-dEf_123")
                page.click("#setupNotifyAdd")
                page.locator("#setupNotifyList li", has_text="Discord").wait_for()
                self.assertNotIn("AbC-dEf_123", page.content(), "its token is never shown")
                self.assertEqual(alerts.urls(srv.cfg), ["discord://123/AbC-dEf_123"])
                page.click("#setupNotifyList [data-setup-test]")
                page.locator("#setupNotifyNote", has_text="Sent. Check that it arrived.").wait_for()
                self.assertEqual(sent, [["discord://123/AbC-dEf_123"]])
                page.check("[data-setup-event='tasks']")
                page.uncheck("[data-setup-event='prices']")
                page.click("#setupNext")
                page.locator("#setupTitle", has_text="Hoard's ready").wait_for()
                self.assertEqual(sorted(srv.cfg["apprise_events"]), ["new", "tasks", "updates"])
            browser.close()



@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class WindowsTabsAndTasks(IsolatedTestCase):
    """The layout: Tags, Stores, Settings and Tasks in one panel over the page (issue #84), Settings
    saved as they change, a sidebar that folds, store folder tabs, the Tasks window (issue #49's queue included),
    and New with Recently added (issue #18)."""

    @classmethod
    def setUpClass(cls):
        from hoard import common, jobs
        cls.tmp = tempfile.TemporaryDirectory()
        cls.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": cls.tmp.name, "setup_done": True},
                                   lan=False)
        old = "2025-01-01T00:00:00+00:00"
        with cls.srv.lib.lock:   # in memory only
            cls.srv.lib.data["items"] = [
                library.item("booth", "1", name="Rusk", creator="Kitsu Studio", added=old),
                library.item("gumroad", "2", name="Mochi", creator="Mochi Works", added=common.now_iso()),
                library.item("booth", "3", name="Anko", creator="Kitsu Studio", added=old)]
            for s in ("booth", "gumroad"):
                cls.srv.lib.data["stores"][s] = {"count": 1, "error": None, "source": "refresh", "first_read": "2024-01-01T00:00:00+00:00",
                                                 "updated": common.now_iso()}
        cls.srv.jobs.history = [{"id": "j1", "task": "sync", "label": "Sync: Booth", "stores": ["booth"],
                                 "started": "2026-09-30T09:00:00+00:00", "ended": "2026-09-30T09:02:00+00:00",
                                 "outcome": "failed", "message": "Stopped: Booth went away", "report": None,
                                 "log": ["Reading Booth", "Booth went away"]}]
        cls.jobs_file = mock_patch(jobs, "tasks_file", lambda: Path(cls.tmp.name) / "tasks.json")
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.jobs_file.stop()
        cls.tmp.cleanup()

    def tearDown(self):
        for context in self.browser.contexts:
            context.close()

    def setUp(self):
        # The last test's job may still be finishing after its page has moved on; one of these tests' jobs would
        # then wait behind it. Start each test with nothing running and nothing waiting.
        jobs = self.srv.jobs
        self.assertTrue(jobs.busy.acquire(timeout=30), "the last test's job didn't finish")
        jobs.busy.release()
        self.assertEqual(jobs.state["queue"], [])

    def open(self, ctx=None):
        page = ctx.new_page() if ctx else self.browser.new_page(viewport={"width": 1400, "height": 860})
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        goto(page, self.srv.entry_url())
        page.locator(".slot", has_text="Mochi").wait_for()
        return page

    def test_drag_products_into_a_set(self):
        """Issue #281: a product dropped on another makes a set of them, named as it's made (and those chosen with it
        go too); dropped on Sets and Wishlists, it's added to a set you choose. What a drop will do shows as you drag."""
        page = self.open()
        post = "([u, b]) => api(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) }).then(r => r.json())"
        made = []
        tile = lambda name: page.locator("#grid .slot", has_text=name)  # noqa: E731
        self.assertEqual(tile("Rusk").get_attribute("draggable"), "true")
        # what it'll do, under the pointer as you drag
        page.evaluate("""() => { const dt = new DataTransfer(), from = [...document.querySelectorAll('#grid .slot')].find(s => s.textContent.includes('Rusk'));
          const to = [...document.querySelectorAll('#grid .slot')].find(s => s.textContent.includes('Anko'));
          from.dispatchEvent(new DragEvent('dragstart', { bubbles: true, dataTransfer: dt }));
          to.dispatchEvent(new DragEvent('dragover', { bubbles: true, cancelable: true, dataTransfer: dt })); }""")
        self.assertEqual(tile("Anko").get_attribute("data-drop-hint"), "Make a set with these")
        self.assertIn("drop-on", tile("Anko").get_attribute("class"))
        # a product dragged is never taken for saved pages to import (issue #313: on Windows a picture carries a file)
        page.evaluate("""() => { const dt = new DataTransfer(); dt.items.add(new File(["x"], "rusk.png", { type: "image/png" }));
          document.querySelector('#grid .slot').dispatchEvent(new DragEvent('dragenter', { bubbles: true, dataTransfer: dt })); }""")
        self.assertTrue(page.locator("#drop").is_hidden(), "Drop saved store pages isn't shown")
        page.evaluate("() => document.dispatchEvent(new DragEvent('dragend', { bubbles: true }))")
        self.assertIsNone(tile("Anko").get_attribute("data-drop-hint"), "let go: nothing marked")
        # dropped: a set of both, named now; taken by its picture, it's the tile that's dragged, never the picture
        page.evaluate("""src => { const art = [...document.querySelectorAll('#grid .slot')].find(s => s.textContent.includes('Rusk')).querySelector('.art');
          art.insertAdjacentHTML('afterbegin', `<img alt="" src="${src}" style="position:absolute;inset:0;width:100%;height:100%;z-index:5">`);
          window.dragged = []; document.addEventListener('dragstart', e => dragged.push(e.target.tagName), true); }""",
                      "data:image/png;base64," + base64.b64encode(png()).decode())
        tile("Rusk").locator("img").drag_to(tile("Anko"))
        page.locator("dialog[open] #askName").wait_for()
        page.fill("dialog[open] #askName", "Kitsu pair")
        page.keyboard.press("Enter")
        page.locator(".toast", has_text="Created the set Kitsu pair with 2 products in it.").wait_for()
        self.assertEqual(page.evaluate("dragged"), ["BUTTON"], "the tile, not its picture")
        sets = page.evaluate("DATA.sets")
        pair = next(x for x in sets if x["name"] == "Kitsu pair")
        made.append(pair["id"])
        keys = page.evaluate("DATA.items.filter(a => a.name === 'Rusk' || a.name === 'Anko').map(a => a.tag_key).sort()")
        self.assertEqual(sorted(pair["items"]), keys)
        # A desktop shell may take the browser's own drags for itself (#313): dragging still works from the pointer alone
        page.evaluate("document.addEventListener('dragstart', e => { e.preventDefault(); e.stopImmediatePropagation(); }, true)")
        # on Sets and Wishlists: which set, then yes
        tile("Mochi").drag_to(page.locator('#storeSeg [data-store="Sets"]'))
        which = page.locator("dialog.hd-pick")
        which.wait_for()
        which.locator(".hd-row", has_text="Kitsu pair").click()
        page.locator("#askDialog .primary", has_text="Add").click()
        page.locator(".toast", has_text="Added it to Kitsu pair.").wait_for()
        self.assertEqual(len(next(x for x in page.evaluate("DATA.sets") if x["id"] == pair["id"])["items"]), 3)
        for i in made:   # (the next test starts with no sets)
            page.evaluate(post, ["/api/sets", {"action": "delete", "id": i}])
        made.clear()
        self.assertEqual(self.errors, [])
        page.close()

    def test_what_is_dragged_follows_the_pointer(self):
        """Issue #419: only an outline on what's under the pointer showed a drag. A small copy of what's dragged
        (its picture and name, and how many more go with it) follows the pointer, without hiding what a drop will
        do; Escape or letting go ends it."""
        page = self.open()
        tile = lambda name: page.locator("#grid .slot", has_text=name)  # noqa: E731
        ghost = page.locator("[data-drag-ghost]")

        def drag(name, to, steps=8):
            tile(name).hover(position={"x": 30, "y": 30})   # (once it's what's under the pointer: the splash has gone)
            b = tile(to).bounding_box()
            page.mouse.down()
            x, y = b["x"] + b["width"] / 2, b["y"] + b["height"] / 3
            page.mouse.move(x, y, steps=steps)
            return x, y
        x, y = drag("Rusk", "Anko")
        ghost.wait_for()
        self.assertIn("Rusk", ghost.inner_text())
        box = ghost.bounding_box()
        self.assertTrue(x < box["x"] < x + 40 and y < box["y"] < y + 40, ("beside the pointer", x, y, box))
        self.assertIn("drop-on", tile("Anko").get_attribute("class"), "what a drop will do still shows under it")
        self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('[data-drag-ghost]')).pointerEvents"), "none")
        page.mouse.move(x + 30, y + 20)
        self.assertAlmostEqual(ghost.bounding_box()["x"], box["x"] + 30, delta=2, msg="it follows the pointer")
        page.keyboard.press("Escape")
        ghost.wait_for(state="detached")
        page.mouse.up()
        self.assertEqual(page.locator("dialog[open]").count(), 0, "Escape: nothing done")
        # several chosen: the one taken, and how many more
        tile("Rusk").click(modifiers=["Control"])
        tile("Mochi").click(modifiers=["Control"])
        drag("Rusk", "Anko")
        ghost.wait_for()
        self.assertIn("+1", ghost.inner_text())
        page.mouse.move(5, 5, steps=3)   # let go where nothing takes it
        page.mouse.up()
        ghost.wait_for(state="detached")
        self.assertEqual(page.locator("dialog[open]").count(), 0)
        # the window let go of mid-drag (another program taken up): it ends, and nothing stays on the page
        drag("Rusk", "Anko")
        ghost.wait_for()
        page.evaluate("dispatchEvent(new Event('blur'))")
        ghost.wait_for(state="detached")
        self.assertNotIn("drop-on", tile("Anko").get_attribute("class") or "")
        page.mouse.up()
        self.assertEqual(page.locator("dialog[open]").count(), 0)
        page.keyboard.press("Escape")
        # issue #436: with a larger text size (the page zoomed), it's still beside the pointer, and follows it
        for size in (130, 150):
            page.evaluate(f"document.documentElement.style.zoom = '{size / 100}'")
            x, y = drag("Rusk", "Anko")
            ghost.wait_for()
            box = ghost.bounding_box()
            self.assertTrue(x < box["x"] < x + 40 and y < box["y"] < y + 40, (size, "beside the pointer", x, y, box))
            page.mouse.move(x + 30, y + 20)
            self.assertAlmostEqual(ghost.bounding_box()["x"], box["x"] + 30, delta=2, msg=(size, "it follows the pointer"))
            page.keyboard.press("Escape")
            ghost.wait_for(state="detached")
            page.mouse.up()
        page.evaluate("document.documentElement.style.zoom = ''")
        self.assertEqual(self.errors, [])
        page.close()

    def test_one_panel_at_a_time(self):
        """Issue #84: Tags, Stores, Settings and Tasks open in one panel over the page, one at a time, instead of
        floating windows that pile up; Escape, the × or a click around it closes it."""
        page = self.open()
        shade = page.locator("#winShade")
        for button, win in (("#settingsBtn", "#settingsPanel"), ("#storesBtn", "#stores"), ("#tagsBtn", "#tagPanel"),
                            ("#tasksTab", "#tasksWin")):
            # the title bar stays above the dimmed page, so its buttons (and its Menu's) swap the panel
            page.click(button) if button == "#tasksTab" else menu(page, button)
            page.locator(win + ".win:not([hidden])").wait_for()
            self.assertEqual(page.locator(".win:not([hidden])").count(), 1, f"{win}: only it is open")
            self.assertTrue(shade.is_visible(), win)
            box, view = page.locator(win).bounding_box(), page.viewport_size
            self.assertLess(abs(box["x"] + box["width"] / 2 - view["width"] / 2), 2, f"{win}: over the middle of the page")
            self.assertLessEqual(box["y"] + box["height"], view["height"], win)
        page.keyboard.press("Escape")
        self.assertEqual(page.locator(".win:not([hidden])").count(), 0)
        self.assertTrue(shade.is_hidden())
        menu(page, "#tagsBtn")
        page.locator("#tagPanel.win:not([hidden])").wait_for()
        page.mouse.click(30, 700)   # around it
        self.assertTrue(page.locator("#tagPanel").is_hidden())
        self.assertTrue(shade.is_hidden())
        menu(page, "#settingsBtn")
        page.locator("#settingsPanel .win-x").click()
        self.assertTrue(page.locator("#settingsPanel").is_hidden())
        self.assertEqual(self.errors, [])
        page.close()

    def test_the_download_panel_sits_beside_the_details(self):
        """Issue #85: the download panel was drawn over an asset's details, so you couldn't use them while it showed."""
        overlap = """() => {
          const a = document.querySelector("#detail").getBoundingClientRect(), b = document.querySelector("#dlPanel").getBoundingClientRect();
          return Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) * Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
        }"""
        for width in (1400, 1000, 800):
            page = self.browser.new_page(viewport={"width": width, "height": 860})
            self.errors = []
            page.on("pageerror", lambda e: self.errors.append(str(e)))
            goto(page, self.srv.entry_url())
            page.locator(".slot", has_text="Mochi").click()
            page.wait_for_function("() => document.querySelector('#detail').classList.contains('open')")
            page.evaluate("document.querySelector('#dlPanel').hidden = false")
            page.wait_for_function("() => document.body.classList.contains('dl-showing')")
            page.wait_for_timeout(300)   # the details slide in
            self.assertEqual(page.evaluate(overlap), 0, f"{width}px wide")
            self.assertTrue(page.locator("#dlPanel").is_visible(), width)
            self.assertEqual(self.errors, [])
            page.close()

    def test_sign_in_or_sign_out_not_both(self):
        """Stores showed Sign in and Sign out for every store at once. Now each store offers the one that applies, and
        the panels are wider."""
        from unittest import mock
        with mock.patch.object(server, "signed_in", lambda cfg, s: s == "booth"):
            page = self.open()
            menu(page, "#storesBtn")
            page.locator("#storeRows [data-logout='booth']").wait_for()
            self.assertEqual(page.locator("#storeRows [data-login='booth']").count(), 0, "signed in: no Sign in")
            self.assertEqual(page.locator("#storeRows [data-logout='gumroad']").count(), 0, "signed out: no Sign out")
            self.assertEqual(page.locator("#storeRows [data-login='gumroad']").count(), 1)
            self.assertGreater(page.locator("#stores").bounding_box()["width"], 800, "the panel uses the room it has")
            page.close()

    def test_sign_out_asks_first_and_says_what_goes(self):
        """6.0 beta 4: a tester signed out of Payhip to read it with another browser, and its list of 540 went without
        a word. Sign out on a store's row asks first: how many products leave the list, that a backup from just before
        is kept, and that Sign in again alone changes the browser. Cancel leaves everything as it was."""
        from unittest import mock
        from hoard import backup
        kept_in = Path(tempfile.mkdtemp())   # (not the Documents folder of whoever runs the tests)
        self.addCleanup(shutil.rmtree, kept_in, True)
        with mock.patch.object(server, "signed_in", lambda cfg, s: s == "booth"), \
                mock.patch.object(backup, "backups_dir", lambda: kept_in), \
                mock.patch.object(self.srv.jobs, "start", return_value="started") as start:
            page = self.open()
            menu(page, "#storesBtn")
            page.locator("#storeRows [data-logout='booth']").click()
            dialog = page.locator("#askDialog")
            dialog.wait_for()
            text = " ".join(dialog.inner_text().split())
            self.assertIn("Sign out of Booth?", text)
            self.assertIn("2 products leave your library list.", text)
            self.assertIn("Hoard keeps a backup from just before", text)
            self.assertIn("To read Booth with another browser, choose Sign in again instead", text)
            dialog.get_by_role("button", name="Cancel").click()
            dialog.wait_for(state="hidden")
            page.wait_for_timeout(300)
            start.assert_not_called()
            page.locator("#storeRows [data-logout='booth']").click()
            dialog.wait_for()
            dialog.get_by_role("button", name="Sign out").click()
            for _ in range(100):
                if start.called:
                    break
                time.sleep(0.05)
            self.assertEqual(start.call_args.args[:2], ("logout", ["booth"]))
            self.assertRegex(start.call_args.kwargs["backup"]["name"], r"\(before signing out\)\.json$")
            self.assertTrue((kept_in / start.call_args.kwargs["backup"]["name"]).is_file())
            if not page.locator("#signOutAll").is_visible():   # (Stores, if signing out closed it)
                menu(page, "#storesBtn")
            page.locator("#signOutAll").click()
            dialog.wait_for()
            text = " ".join(dialog.inner_text().split())
            self.assertNotIn("Your library list stays", text, "it doesn't: every store's products leave it")
            self.assertIn("3 products leave your library list.", text)
            self.assertNotIn("backup", text, "none for every store: it's how you take everything off this computer")
            dialog.get_by_role("button", name="Cancel").click()
            self.assertEqual(self.errors, [])
            page.close()

    def test_stores_from_the_menu_on_downloads(self):
        """The first-time tester: Menu > Stores did nothing on the Downloads page (its button answered in the Library
        only). It opens Stores there too, with each store's row."""
        page = self.open()
        page.click('.apptabs a[href="/downloads"]')
        page.wait_for_function("() => APP.active === 'downloads'")
        menu(page, "#storesBtn")
        page.locator("#stores:not([hidden])").wait_for(timeout=5000)
        self.assertGreater(page.locator("#storeRows .store-row").count(), 0)
        self.assertEqual(page.locator("#storesBtn").get_attribute("aria-expanded"), "true")
        page.keyboard.press("Escape")
        page.locator("#stores").wait_for(state="hidden", timeout=5000)
        self.assertEqual(self.errors, [])
        page.close()

    def test_what_the_keyboard_can_reach_stays_as_settings_fills_in(self):
        """test_the_keyboard_goes_into_the_panel failed now and then on CI (Settings: "Tab left the panel"). Settings
        showed the sync folder's Turn off until Hoard said there was no sync folder, then hid it: when Hoard answered
        late, the keyboard on it fell out of the panel to the dimmed page. Settings' answers held make that moment
        certain: what the keyboard can reach as it opens is all still there once they come, and so is the keyboard."""
        page = self.open()
        held = []
        page.route("**/api/local/sync", lambda route: held.append(route))
        page.route("**/api/folders", lambda route: held.append(route))
        page.evaluate("""() => { window.__answered = 0; const was = showSyncFolder;
            showSyncFolder = v => { was(v); __answered++; }; openSettings(true); }""")
        page.wait_for_function("() => !document.getElementById('settingsPanel').hidden")
        for _ in range(200):
            if len(held) >= 2:
                break
            page.wait_for_timeout(25)
        self.assertEqual(sorted(r.request.url.split("/api/")[1] for r in held), ["folders", "local/sync"])
        # the keyboard on the last control of the sync folder's row, as Tab leaves it on its way through
        page.evaluate("""() => { const panel = document.getElementById('settingsPanel');
            window.__reach = winFocusables(panel);
            const row = winFocusables(document.getElementById('syncPath').closest('.field'));
            row[row.length - 1].focus(); }""")
        for route in held:
            route.continue_()
        page.wait_for_function("() => __answered > 0 && PLACES_SEEN.length > 0")
        page.wait_for_timeout(100)   # (Svelte's redraw of the places)
        gone = page.evaluate("""() => { const now = winFocusables(document.getElementById('settingsPanel'));
            return __reach.filter(n => !now.includes(n)).map(n => n.id || n.outerHTML.slice(0, 80)); }""")
        self.assertEqual(gone, [], "nothing the keyboard could reach went away")
        self.assertTrue(page.evaluate("() => document.getElementById('settingsPanel').contains(document.activeElement)"),
                        "the keyboard is still in Settings")
        page.close()

    def test_the_keyboard_goes_into_the_panel(self):
        """Opening a panel left the keyboard on the button behind it, so Tab wandered through the dimmed page. Now
        the panel takes it, Tab goes round inside it, and closing it hands the keyboard back."""
        page = self.open()
        inside = "id => document.getElementById(id).contains(document.activeElement)"
        for button, win in (("#settingsBtn", "settingsPanel"), ("#storesBtn", "stores")):
            with self.subTest(win):
                page.focus("#menuBtn")
                page.keyboard.press("Enter")   # the Menu opens, with the keyboard in it
                page.wait_for_function("() => document.querySelector('#barMenu').contains(document.activeElement)")
                while page.evaluate("document.activeElement.id") != button[1:]:
                    page.keyboard.press("ArrowDown")
                page.keyboard.press("Enter")
                page.wait_for_function(inside, arg=win)
                for _ in range(60):   # more than the panel has: round and round, never out
                    page.keyboard.press("Tab")
                    self.assertTrue(page.evaluate(inside, win), "Tab left the panel")
                page.keyboard.press("Shift+Tab")
                self.assertTrue(page.evaluate(inside, win))
                self.assertEqual(page.get_attribute(f"#{win}", "aria-modal"), "true")
                page.keyboard.press("Escape")
                page.wait_for_function("() => document.activeElement === document.querySelector('#menuBtn')")   # (its item is out of sight)
        self.assertEqual(self.errors, [])
        page.close()

    def test_store_tabs_stay_in_sight(self):
        """In a window about 900px wide, or at the largest text size, the store tabs slid under Sort and the tile
        size, with nothing to say more were there. Now the tools go up a row and every tab can be seen."""
        page = self.open()
        tabs_fit = """() => { const seg = document.querySelector('.shelf .seg'), box = seg.getBoundingClientRect();
          return [...seg.children].every(t => t.getBoundingClientRect().right <= box.right + 1); }"""
        for width, zoom in ((900, 1), (1200, 1.5)):
            with self.subTest(width=width, zoom=zoom):
                page.set_viewport_size({"width": width, "height": 800})
                page.evaluate(f"document.documentElement.style.zoom = '{zoom}'")
                page.wait_for_timeout(100)
                self.assertTrue(page.evaluate(tabs_fit))
                self.assertTrue(page.locator("#sort").is_visible())
        page.set_viewport_size({"width": 330, "height": 800})   # a phone: they scroll, and a fade shows there are more
        page.evaluate("document.documentElement.style.zoom = '1.5'")
        page.wait_for_function("() => document.querySelector('.shelf .seg').classList.contains('more-right')")
        page.close()

    def test_a_redraw_never_puts_back_a_search_being_typed(self):
        """What's typed in the search box waits a moment before it's searched for. A redraw in that moment (a finished
        task, a refresh, a folder renamed) put the search before back in the box, so a search just cleared came back
        (Local's test_folders_in_local, on a slow runner) and letters typed were lost. In the Library and Downloads."""
        for where in ("library", "downloads"):
            with self.subTest(where):
                page = self.open()
                if where == "downloads":
                    goto(page, self.srv.url + "downloads")
                    page.wait_for_function("() => document.documentElement.dataset.appView === 'downloads'")
                q = page.locator("#q")
                q.fill("mochi")
                page.wait_for_function("() => state.q === 'mochi'")
                q.fill("")
                page.evaluate("render()")   # (before the box's pause is over)
                self.assertEqual(q.input_value(), "", "the clear stays")
                page.wait_for_function("() => !qTimer")
                self.assertEqual(page.evaluate("state.q"), "", "and is what's searched for")
                q.press_sequentially("kit")
                page.evaluate("render()")
                self.assertEqual(q.input_value(), "kit", "what's typed stays")
                page.wait_for_function("() => state.q === 'kit'")
                page.close()

    def test_search_prefixes(self):
        """Issues #220 and #221: the empty search box shows the prefixes, each with an example, and choosing one puts
        it in the box; then what it could be is offered. creator:, by:, store:, # and set: filter the products; a
        set or a setting is a place to go."""
        page = self.open()
        self.assertEqual(page.evaluate("parseSearch('by:\"Kitsu Studio\" #Hoodie https://booth.pm/x set: hello')"),
                         {"words": ["https://booth.pm/x", "hello"], "creator": ["kitsu studio"], "tag": ["hoodie"], "store": [],
                          "type": [], "note": [], "set": [], "project": [], "settings": []}, "an address's https: isn't a prefix")
        q, guide = page.locator("#q"), page.locator("#qMenu")
        q.focus()
        guide.wait_for()
        self.assertEqual(guide.locator(".qopt code").first.inner_text(), "creator:")
        self.assertEqual(guide.locator(".qopt").count(), 13, "every prefix (note: too, issue #304), and each other site's")
        self.assertEqual(guide.locator(".qmenu-h").all_inner_texts(), ["Search for one kind of thing", "Search another site, in your browser"])
        self.assertEqual(q.get_attribute("aria-expanded"), "true")
        page.keyboard.press("ArrowDown")
        page.evaluate("document.activeElement.blur()")   # (left with an offer marked, and come back to: beta 2)
        guide.wait_for(state="hidden")   # (closed just after the box is left)
        q.focus()
        guide.wait_for()
        self.assertEqual(guide.locator('.qopt[aria-selected="true"]').count(), 0, "nothing's marked again until you move")
        self.assertIsNone(q.get_attribute("aria-activedescendant"))
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")   # creator:, and then the creators
        self.assertEqual(q.input_value(), "creator:")
        guide.locator(".qopt", has_text="Kitsu Studio").wait_for()
        page.keyboard.type("kit")
        self.assertEqual(guide.locator(".qopt").all_inner_texts()[0].split("\n")[0], "Kitsu Studio")
        guide.locator(".qopt", has_text="Kitsu Studio").click()
        self.assertEqual(q.input_value(), 'creator:"Kitsu Studio" ')
        self.assertTrue(guide.is_hidden(), "a space after it: nothing more to offer")
        page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 2")
        self.assertEqual(page.locator("#grid .slot", has_text="Mochi").count(), 0)
        for text, count in (("by:mochi", 1), ("store:gumroad", 1), ("store:booth anko", 1), ("#nothing-tagged", 0), ("https://", 0)):
            with self.subTest(text):
                q.fill(text)
                page.wait_for_function(f"() => document.querySelectorAll('#grid .slot').length === {count}")
        post = "([u, b]) => api(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) }).then(r => r.json())"
        key = page.evaluate("DATA.items.find(a => a.name === 'Rusk').tag_key")
        made = page.evaluate(post, ["/api/sets", {"action": "create", "name": "Winter", "items": [key]}])["made"]
        try:
            page.evaluate("load()")
            page.wait_for_function("() => (DATA.sets || []).length === 1")
            q.fill("set:win")
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 1")
            guide.locator(".qopt", has_text="Go to this set").wait_for()
            page.keyboard.press("ArrowDown")
            page.keyboard.press("Enter")
            page.wait_for_function("id => state.store === 'Sets' && state.set === id", arg=made)
            self.assertEqual(q.input_value(), "", "gone there: the box is empty again")
        finally:
            page.evaluate(post, ["/api/sets", {"action": "delete", "id": made}])
        # issue #271: another site's own search, for everything after its prefix, opened in your browser (a new
        # window: the app hands those to your browser), never filtering your products
        opened = []
        page.context.on("page", lambda p: opened.append(p.url if p.url != "about:blank" else (p.wait_for_event("framenavigated").url)))
        page.context.route(__import__("re").compile(r"^https://(nexyy\.com|booth\.pm|gumroad\.com|jinxxy\.com|itch\.io)/"),
                           lambda route: (opened.append(route.request.url), route.fulfill(status=200, body="ok"))[1])
        for text, want in (('nexyy:soft hoodie', "https://nexyy.com/browse?q=soft%20hoodie"),
                           ('booth:"ケモノ 衣装"', "https://booth.pm/en/search/%E3%82%B1%E3%83%A2%E3%83%8E%20%E8%A1%A3%E8%A3%85"),
                           ("gumroad:shader", "https://gumroad.com/discover?query=shader"),
                           ("Jinxxy:visor", "https://jinxxy.com/market/browse?search_query=visor"),
                           ("itch:", "https://itch.io/game-assets")):
            with self.subTest(text):
                opened.clear()
                q.focus()
                q.fill(text)
                guide.locator(".qopt", has_text="Opens in your browser").wait_for()
                self.assertEqual(guide.locator(".qopt").count(), 1)
                self.assertEqual(page.evaluate("t => Object.values(parseSearch(t)).flat()", text), [], "your products aren't filtered by it")
                page.keyboard.press("Enter")
                for _ in range(50):
                    if want in opened:
                        break
                    page.wait_for_timeout(100)
                self.assertIn(want, opened)
                self.assertTrue(page.url.startswith(self.srv.url), "Hoard stays where it was")
        for extra in page.context.pages[1:]:
            extra.close()
        q.focus()
        q.fill("settings:langu")
        guide.locator(".qopt", has_text="Language").first.wait_for()
        page.keyboard.press("ArrowDown")
        page.keyboard.press("Enter")
        page.locator("#settingsPanel:not([hidden])").wait_for()
        page.wait_for_function("() => document.activeElement && document.activeElement.id === 'setLanguage'")
        self.assertEqual(self.errors, [])
        page.close()

    def test_whats_new_is_pointed_out_once(self):
        """Issue #244: after an update, Product type has a note beside it, once: Got it puts it away for good. A new
        install never has one (the tour shows everything, and answering its offer counts every note as seen)."""
        from unittest import mock
        ui = self.srv.cfg.setdefault("ui", {})
        self.addCleanup(lambda: [ui.pop(k, None) for k in ("toured", "spots_seen")])
        with mock.patch.object(server, "save_config"):
            ui.update(toured=True)   # (someone who's used Hoard before, updated)
            ui.pop("spots_seen", None)
            page = self.open()
            note = page.locator('.new-spot[data-spot="product-type"]')
            note.wait_for()
            self.assertEqual(note.evaluate("n => n.previousElementSibling.dataset.sec"), "product-type", "beside it")
            self.assertIn("Product type", note.inner_text())
            note.get_by_role("button", name="Got it").click()
            self.assertEqual(note.count(), 0)
            page.evaluate("uiFlush()")
            page.wait_for_function("() => !uiPending")
            page.wait_for_timeout(300)
            self.assertEqual(ui.get("spots_seen"), ["product-type"])
            page.reload()
            page.locator(".slot", has_text="Mochi").wait_for()
            page.wait_for_timeout(300)
            self.assertEqual(page.locator('.new-spot[data-spot="product-type"]').count(), 0, "once")
            page.close()
            ui.pop("toured", None)   # a new install: the tour's offer, no notes
            ui.pop("spots_seen", None)
            page = self.open()
            page.wait_for_timeout(500)
            self.assertEqual(page.locator(".new-spot").count(), 0, "a new install: the tour")
            self.assertEqual(page.evaluate("spotsAllSeen()"),
                             {"spots_seen": ["product-type", "problems", "adult", "photo-marks", "quick-store"]})
            page.close()
            # 5.2.0 beta 5's: each where it is, as that's drawn (a product's details, here)
            ui.update(toured=True, spots_seen=["product-type", "problems"])
            page = self.open()
            page.locator(".slot", has_text="Mochi").first.click()
            adult = page.locator('#detail .new-spot[data-spot="adult"]')
            adult.wait_for()
            self.assertEqual(adult.evaluate("n => n.previousElementSibling.className"), "d-adult", "beside it")
            adult.get_by_role("button", name="Got it").click()
            page.evaluate("uiFlush()")
            page.wait_for_function("() => !uiPending")
            page.locator(".slot", has_text="Mochi").first.click()
            page.wait_for_timeout(300)
            self.assertEqual(page.locator('#detail .new-spot[data-spot="adult"]').count(), 0, "once")
            page.close()
        self.assertEqual(server.ui_settings({"ui": {"spots_seen": ["product-type", "<b>", 4]}})["spots_seen"], ["product-type"])

    def test_the_last_hoard_built_this_way_says_so(self):
        """5.2.0 beta 5 is the last Hoard built with PyInstaller: a note under the bar says the next versions install as
        a new app, and how to uninstall this one first (for this copy: Windows, a Mac, the Flatpak), until Got it; once
        a newer one is out, it says so for good, with a link to it. Pip or source: nothing to uninstall, no note."""
        from unittest import mock
        ui = self.srv.cfg.setdefault("ui", {})
        self.addCleanup(lambda: ui.pop("moving_seen", None))
        with mock.patch.object(server, "save_config"):
            ui.pop("moving_seen", None)
            page = self.open()
            note = page.locator("#movingNote")
            self.assertTrue(note.is_hidden(), "running from source")
            page.evaluate("showMoving({ moving_kind: 'windows', moving: false })")
            self.assertIn("This is the last Hoard built this way.", note.inner_text())
            self.assertIn("in Windows Settings, go to Apps, then Installed apps", note.inner_text())
            self.assertIn("Your library, settings, sign-ins and downloads stay", note.inner_text())
            self.assertTrue(page.get_attribute("#movingHow", "href").endswith("/docs/moving-to-the-new-hoard.html"))
            page.click("#movingOk")
            self.assertTrue(note.is_hidden())
            page.evaluate("uiFlush()")
            page.wait_for_function("() => !uiPending")
            page.wait_for_timeout(300)
            self.assertIs(ui.get("moving_seen"), True)
            page.evaluate("showMoving({ moving_kind: 'windows', moving: false })")
            self.assertTrue(note.is_hidden(), "once, until a newer one is out")
            page.evaluate("""showMoving({ moving_kind: 'flatpak', moving: true,
              latest: { version: '5.2.0-beta.6', url: 'https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/tag/v5.2.0-beta.6' } })""")
            self.assertTrue(note.is_visible(), "out: said again, for good")
            self.assertIn("Hoard 5.2.0 beta 6 is out", note.inner_text())
            self.assertIn("flatpak uninstall io.github.soloflighter1010.Hoard", note.inner_text())
            self.assertTrue(page.locator("#movingOk").is_hidden())
            self.assertTrue(page.get_attribute("#movingHow", "href").endswith("/v5.2.0-beta.6"))
            page.evaluate("showMoving({ moving_kind: '', moving: true, latest: { version: '5.2.0-beta.6', url: '' } })")
            self.assertTrue(note.is_hidden(), "pip or source")
            self.assertEqual(self.errors, [])
            page.close()
        self.assertEqual(server.ui_settings({"ui": {"moving_seen": "yes"}}).get("moving_seen"), None)

    def test_the_seasonal_sort(self):
        """Issue #261: Seasonal puts the season's products first (by their names and tags: Halloween's in the autumn,
        Christmas's and winter's from November until early January), then the rest as Recently added; its name says
        which. It's remembered as the other sorts are."""
        page = self.browser.new_page(viewport={"width": 1400, "height": 860})
        page.clock.set_fixed_time("2026-10-20T12:00:00")
        goto(page, self.srv.entry_url())
        page.locator(".slot", has_text="Mochi").wait_for()
        self.assertEqual(page.evaluate("""[[2026, 1, 28], [2026, 2, 1], [2026, 4, 31], [2026, 5, 1], [2026, 7, 31], [2026, 8, 1],
            [2026, 8, 30], [2026, 9, 1], [2026, 9, 31], [2026, 10, 1], [2027, 0, 6], [2027, 0, 7]].map(([y, m, d]) => seasonNow(new Date(y, m, d)))"""),
                         ["winter", "spring", "spring", "summer", "summer", "autumn", "autumn", "halloween", "halloween",
                          "christmas", "christmas", "winter"], "issue #441: each season's dates")
        self.assertEqual(page.locator('#sort option[value="season"]').inner_text(), "Seasonal: Halloween first")
        # each season's words, in English, Japanese and Korean, and its sort's name
        seasons = {"spring": (["Sakura Dress", "花柄ワンピース", "벚꽃 머리핀"], "Seasonal: Spring first"),
                   "summer": (["Beach Shorts", "浴衣セット", "여름 수영복"], "Seasonal: Summer first"),
                   "autumn": (["Maple Leaf Hairpin", "紅葉の髪飾り", "가을 코트"], "Seasonal: Autumn first"),
                   "halloween": (["Witch Hat", "ハロウィン衣装", "할로윈 망토"], "Seasonal: Halloween first"),
                   "christmas": (["Santa Coat", "クリスマスツリー", "크리스마스 니트"], "Seasonal: Christmas and winter first"),
                   "winter": (["Snow Boots", "冬のコート", "겨울 장갑"], "Seasonal: Winter first")}
        for season, (names, label) in seasons.items():
            got = page.evaluate("""([season, names]) => { seasonLabel(season);
              return [names.filter(n => inSeason({ name: n }, season)), inSeason({ name: 'Plain Hat' }, season),
                      document.querySelector('#sort option[value="season"]').textContent]; }""", [season, names])
            self.assertEqual(got, [names, False, label], season)
        page.evaluate("seasonLabel()")
        order = page.evaluate("""() => {
          const a = [{ name: 'Plain Hat', added: '2026-10-09' }, { name: 'Pumpkin Hat', added: '2026-01-02' },
                     { name: 'Winter Coat', added: '2026-10-08' }, { name: 'Cape', added: '2026-03-01', hay: 'cape kitsu ハロウィン' }];
          return a.sort(SORTS.season).map(x => x.name); }""")
        self.assertEqual(order, ["Cape", "Pumpkin Hat", "Plain Hat", "Winter Coat"], "Halloween's first (a tag too), then the newest")
        from unittest import mock
        self.addCleanup(lambda: self.srv.cfg.get("ui", {}).pop("sort", None))
        with mock.patch.object(server, "save_config"):
            page.select_option("#sort", "season")
            page.wait_for_function("() => state.sort === 'season'")
            page.evaluate("uiFlush()")
            page.wait_for_timeout(300)
        self.assertEqual(self.srv.cfg["ui"]["sort"], "season", "remembered")
        page.close()

    def test_seasonal_secrets(self):
        """Issue #260: while Hoard's window is in the background, Spooky Hoard gathers dust and cobwebs round the edges
        (Winter Hoard snow and ice; issue #441: Spring Hoard blossoms, Summer Hoard sand, Fall Hoard leaves); moving the mouse about clears it a little at a time, switching tabs at once. Never
        in the way (nothing in it can be pointed at or read out), and off with Reduce motion or Seasonal Secrets off."""
        page = self.open()
        secrets = page.locator("#secrets")
        away = """kind => { applyDisplay({ ...DATA.display, theme: kind === 'fall' ? 'spooky' : kind, look: kind, seasonal: true });
            window.dispatchEvent(new Event('blur')); SECRETS.since = Date.now() - SECRET_WAIT - SECRET_GROW * .8; secretsGrow();
            window.dispatchEvent(new Event('focus')); return SECRETS.level; }"""
        self.assertAlmostEqual(page.evaluate(away, "spooky"), .8, delta=.02)
        self.assertTrue(secrets.is_visible())
        self.assertEqual((secrets.get_attribute("data-kind"), secrets.get_attribute("aria-hidden")), ("spooky", "true"))
        self.assertEqual(secrets.locator(".sec-web").count(), 4)
        self.assertEqual(secrets.evaluate("e => getComputedStyle(e).pointerEvents"), "none")
        page.mouse.move(700, 400)
        for x in range(10):   # (back and forth across the window)
            page.mouse.move(200 if x % 2 else 1200, 400, steps=8)
        level = page.evaluate("SECRETS.level")
        self.assertLess(level, .8, "moving the mouse clears it")
        for x in range(30):
            page.mouse.move(200 if x % 2 else 1200, 300 + x, steps=4)
        page.wait_for_function("() => SECRETS.level === 0")
        secrets.wait_for(state="hidden")
        page.evaluate(away, "winter")
        self.assertEqual(secrets.get_attribute("data-kind"), "winter")
        self.assertEqual(secrets.locator(".sec-snow").count(), 1)
        for kind, art in (("spring", ".sec-bloom"), ("summer", ".sec-sand"), ("fall", ".sec-pile")):   # (issue #441)
            page.evaluate("SECRETS.level = 0")
            page.evaluate(away, kind)
            self.assertEqual((secrets.get_attribute("data-kind"), secrets.locator(art).count()), (kind, 1 if kind == "summer" else 2), kind)
            self.assertTrue(secrets.is_visible(), kind)
        page.locator("#storeSeg button[aria-checked=\"false\"]").first.click()   # a tab: cleared at once
        page.wait_for_function("() => SECRETS.level === 0")
        secrets.wait_for(state="hidden")
        page.evaluate("DATA.display.reduce_motion = true")   # (Settings' Reduce motion)
        page.evaluate(away, "winter")
        self.assertFalse(secrets.is_visible(), "Reduce motion: none")
        page.evaluate("DATA.display.reduce_motion = false; SECRETS.level = 0")
        self.assertEqual(page.evaluate("""() => { applyDisplay({ ...DATA.display, theme: 'winter', seasonal: false });
            window.dispatchEvent(new Event('blur')); return SECRETS.kind; }"""), "", "turned off")
        page.evaluate("applyDisplay({ ...DATA.display, theme: 'hoard' })")
        self.assertEqual(page.evaluate("SECRETS.kind"), "", "only the seasonal themes")
        self.assertEqual(self.errors, [])
        self.assertTrue(server.display_settings({"display": {}})["seasonal"], "on unless you turn it off")
        self.assertFalse(server.display_settings({"display": {"seasonal": False}})["seasonal"])

    def test_a_search_shows_its_results(self):
        """Issue #249: typing a search while Settings or Projects fills the window left them over the results."""
        page = self.open()
        menu(page, "#settingsBtn")
        page.locator("#settingsPanel:not([hidden])").wait_for()
        page.locator("#q").fill("Mochi")
        page.locator("#settingsPanel").wait_for(state="hidden")
        page.locator("#q").fill("")
        page.click("#projectsTab")
        page.locator("#projectsWin:not([hidden])").wait_for()
        page.locator("#q").fill("creator:Kitsu")
        page.locator("#projectsWin").wait_for(state="hidden")
        page.wait_for_function("() => state.q === 'creator:Kitsu'")
        self.assertEqual(self.errors, [])
        page.close()

    def test_settings_scroll_only_settings(self):
        """Issue #264: scrolled to its end, Settings carried on scrolling the Library behind it."""
        page = self.open()
        page.set_viewport_size({"width": 1400, "height": 420})
        page.evaluate("() => { document.body.style.minHeight = '3000px'; }")   # (a library long enough to scroll)
        menu(page, "#settingsBtn")
        page.locator("#settingsPanel:not([hidden])").wait_for()
        body = page.locator("#settingsPanel .win-body")
        self.assertEqual(body.evaluate("b => getComputedStyle(b).overscrollBehaviorY"), "contain")
        # Opening/focusing the panel may scroll the document to its top edge.
        # The wheel must leave that position unchanged while Settings is open.
        behind = page.evaluate("() => scrollY")
        box = body.bounding_box()
        page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        for _ in range(40):   # past the end of Settings
            page.mouse.wheel(0, 600)
        page.wait_for_timeout(300)
        self.assertGreater(body.evaluate("b => b.scrollTop"), 0, "Settings scrolled")
        self.assertEqual(page.evaluate("() => scrollY"), behind, "the page behind didn't")
        page.locator("#settingsPanel .win-x").click()
        page.mouse.wheel(0, 600)
        page.wait_for_function("() => scrollY > 0")   # (closed: the page scrolls again)
        page.close()

    def test_back_and_forward(self):
        """Issue #211: each place is a step in the page's history (a set, a product's details, Settings...), so Back
        and Forward (the mouse's buttons, Alt+Left and Alt+Right) go through them, and Back closes a panel first."""
        page = self.open()
        post = "([u, b]) => api(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) }).then(r => r.json())"
        key = page.evaluate("DATA.items.find(a => a.name === 'Rusk').tag_key")
        made = page.evaluate(post, ["/api/sets", {"action": "create", "name": "Spring", "items": [key]}])["made"]
        try:
            page.evaluate("load()")
            page.wait_for_function("() => (DATA.sets || []).length === 1")
            page.click("nav.apptabs a[href='/#store=Sets']")
            page.locator("#setView .settile", has_text="Spring").click()
            page.wait_for_function("id => state.set === id", arg=made)
            page.go_back()   # the list of sets
            page.wait_for_function("() => state.store === 'Sets' && state.set === ''")
            page.go_forward()   # the set again
            page.wait_for_function("id => state.set === id", arg=made)
            page.go_back()
            page.go_back()   # the tab before Sets
            page.wait_for_function("() => state.store === ''")
            page.locator(".slot", has_text="Mochi").click()   # a product's details, then Settings over them
            page.wait_for_function("() => document.querySelector('#detail').classList.contains('open')")
            menu(page, "#settingsBtn")
            page.locator("#settingsPanel:not([hidden])").wait_for()
            page.go_back()   # Settings closes, the details stay
            page.locator("#settingsPanel").wait_for(state="hidden")
            self.assertTrue(page.evaluate("document.querySelector('#detail').classList.contains('open')"))
            page.mouse.move(400, 400)
            page.evaluate("dispatchEvent(new MouseEvent('mouseup', { button: 3, bubbles: true }))")   # the mouse's back button
            page.wait_for_function("() => !document.querySelector('#detail').classList.contains('open')")
            page.keyboard.press("Alt+ArrowRight")   # forward: the details again
            page.wait_for_function("() => document.querySelector('#detail').classList.contains('open')")
            page.locator("#detail .x").click()   # closed by its ×: a step back, not a new one
            page.wait_for_function("() => !document.querySelector('#detail').classList.contains('open')")
            page.go_forward()
            page.wait_for_function("() => document.querySelector('#detail').classList.contains('open')")
            for name in ("constructor", "__defineGetter__", "__proto__"):   # an address naming no window opens nothing
                page.evaluate("n => { location.hash = 'win=' + n; }", name)
                page.wait_for_timeout(200)
            self.assertTrue(page.locator("#settingsPanel").is_hidden())
            self.assertEqual(self.errors, [])
        finally:
            page.evaluate(post, ["/api/sets", {"action": "delete", "id": made}])
        page.close()

    def test_both_pages_draw_the_menu_and_mix_and_match_alike(self):
        """The Downloads page has its own copy of the page's styles: the Sets menu's main actions (their pictures 17 px,
        not as wide as the menu) and Mix and match's letters under a picture are drawn there as in the Library. And a
        picture's letters are hidden once it has loaded (none through a picture with a clear background), shown when
        it doesn't load (ui/mix.js's pictureOrLetters)."""
        page = self.open()
        clear = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
        try:
            for where in ("", "downloads"):
                if where:
                    goto(page, self.srv.url + where)
                    page.wait_for_function("() => typeof T === 'object' && T.letters && window.HoardUI && HoardUI.mix")
                drawn = page.evaluate("""clear => new Promise(done => {
                  const menu = document.createElement('div');
                  menu.className = 'selmenu';
                  menu.innerHTML = '<button class="main"><svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="6"/></svg>'
                    + '<span class="selmenu-l">New set from these...</span></button>';
                  const list = document.createElement('div');
                  const item = { name: 'Rusk', creator: 'Kitsu', types: [] }, letters = a => T.letters(a);
                  list.innerHTML = ['<span class="mixart" id="ok">', HoardUI.mix.withLetters(`<img src="${clear}" alt="">`, item, letters),
                    '</span><span class="mixart" id="bad">', HoardUI.mix.withLetters('<img src="/nothing-here.png" alt="">', item, letters), '</span>'].join('');
                  document.body.append(menu, list);
                  const action = HoardUI.mix.pictureOrLetters(list);
                  setTimeout(() => {
                    const svg = menu.querySelector('svg').getBoundingClientRect(), ph = id => list.querySelector(`#${id} .ph`);
                    const out = { svg: [Math.round(svg.width), Math.round(svg.height)],
                                  under: getComputedStyle(ph('ok')).position,
                                  ok: getComputedStyle(ph('ok')).visibility, bad: getComputedStyle(ph('bad')).visibility,
                                  badImg: list.querySelector('#bad img').hidden, okImg: list.querySelector('#ok img').hidden };
                    action.destroy(); menu.remove(); list.remove(); done(out);
                  }, 600);
                })""", clear)
                self.assertEqual(drawn["svg"], [17, 17], where or "library")
                self.assertEqual(drawn["under"], "absolute", where or "library")
                self.assertEqual((drawn["ok"], drawn["okImg"]), ("hidden", False), "loaded: its letters hidden")
                self.assertEqual((drawn["bad"], drawn["badImg"]), ("visible", True), "not loaded: its letters instead")
            self.assertEqual(self.errors, [])
        finally:
            page.close()

    def test_the_right_click_menu_names_a_few_sets(self):
        """Issue #228: the right-click menu named every set, taller than the window with 16 of them. Now it names the
        five you added to last (the newest, before you have), and Add to another set... shows every set's tile to choose
        from, with a box to find one, then asks before adding (issue #242); sets added from a link are apart (#258)."""
        page = self.open()
        post = "([u, b]) => api(u, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(b) }).then(r => r.json())"
        made = [page.evaluate(post, ["/api/sets", {"action": "create", "name": f"Set {n:02}", "items": []}])["made"] for n in range(16)]
        try:
            page.evaluate("load()")
            page.wait_for_function("() => (DATA.sets || []).length === 16")
            page.locator(".slot", has_text="Anko").click(button="right")
            # (the sets you added to last, quieter, under their heading: named in full to a screen reader)
            adds = lambda: page.locator(".selmenu [role=menuitem].minor").evaluate_all("l => l.map(b => b.getAttribute('aria-label'))")
            page.locator(".selmenu").wait_for()
            self.assertEqual(page.locator(".selmenu [role=menuitem].main .selmenu-l").all_inner_texts(),
                             ["New set from these...", "Add to another set..."], "what's done most first, easy to see")
            self.assertEqual(page.locator(".selmenu .selmenu-sub").all_text_contents(), ["Add to a recent set"])
            self.assertEqual(adds(), ["Add to Set 15", "Add to Set 14", "Add to Set 13", "Add to Set 12", "Add to Set 11"],
                             "the newest five, then the rest by name, in Add to another set")
            page.locator(".selmenu [role=menuitem]", has_text="Add to another set...").click()
            picker = page.locator("dialog.hd-pick")
            picker.wait_for()
            self.assertEqual(picker.locator(".hd-row").count(), 16, "every set")
            self.assertEqual(picker.locator("h4").all_inner_texts(), ["Your sets"])
            picker.locator("input[type=search]").fill("set 03")
            self.assertEqual(picker.locator(".hd-row .hd-name").all_inner_texts(), ["Set 03"])
            picker.locator(".hd-row", has_text="Set 03").click()
            page.locator("#askDialog[open]").wait_for()
            self.assertIn("Add it to Set 03?", page.locator("#askText").inner_text())
            page.wait_for_timeout(200)
            self.assertEqual(page.evaluate("id => DATA.sets.find(s => s.id === id).items.length", made[3]), 0, "not before it's confirmed")
            page.click("#askDialog button.primary")
            page.wait_for_function("id => (DATA.sets.find(s => s.id === id) || {}).items.length === 1", arg=made[3])
            page.locator(".slot", has_text="Anko").click(button="right")
            page.locator(".selmenu").wait_for()
            self.assertEqual(adds()[:2], ["Add to Set 03", "Add to Set 15"], "the one you added to last, first")
            page.keyboard.press("Escape")
            self.assertEqual(self.errors, [])
        finally:
            for sid in made:
                page.evaluate(post, ["/api/sets", {"action": "delete", "id": sid}])
            self.srv.cfg.get("ui", {}).pop("recent_sets", None)
        page.close()

    def test_the_creators_tags_on_a_product(self):
        """Issue #206: the tags Rusk's creator gave it on Booth show in its details, apart from the suggestions from its
        name, to add as yours; and you can filter and search by them."""
        with self.srv.lib.lock:
            rusk = next(i for i in self.srv.lib.data["items"] if i["name"] == "Rusk")
            rusk["store_tags"] = ["fox", "vrchat"]
        try:
            page = self.open()
            page.locator(".slot", has_text="Rusk").click()
            theirs = page.locator("#detail p.sub", has_text="Its creator's tags on Booth")
            theirs.wait_for()
            self.assertEqual(page.locator("#detail p.sub:has-text(\"Its creator's tags\") + .chips .chip").all_inner_texts(), ["fox", "vrchat"])
            page.click("#detail .x")
            page.click('#tags [data-tag="vrchat"]')   # beside the grid, with the suggested tags
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 1")
            page.click('#tags [data-tag="vrchat"]')
            page.fill("#q", "tag:fox")
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 1")
            self.assertEqual(self.errors, [])
            page.close()
        finally:
            with self.srv.lib.lock:
                rusk.pop("store_tags", None)

    def test_a_products_type(self):
        """Issue #223: what a product is, set in its details without a tag (Hoard guesses until you do), and a filter
        beside the grid; the search's type: finds it too."""
        page = self.open()
        page.locator(".slot", has_text="Rusk").click()
        pick = page.locator("#detail select[data-ptypeset]")
        self.assertEqual(pick.locator("option").first.inner_text(), "Not known yet", "nothing in its name says")
        with page.expect_response(lambda r: r.url.endswith("/api/tags") and r.request.method == "POST"):
            pick.select_option("avatar")
        page.wait_for_function("() => (DATA.items.find(a => a.name === 'Rusk') || {}).type === 'avatar'")
        try:
            self.assertEqual(page.evaluate("DATA.items.find(a => a.name === 'Rusk').tags"), [], "no tag added")
            chip = page.locator('#ptypes [data-ptype="avatar"]')
            self.assertIn("1", chip.inner_text())
            chip.focus()
            page.keyboard.press("Enter")   # (from the keyboard: it stays on the chip, drawn again, beta 2)
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 1")
            self.assertIn("Product type", page.locator("#status").inner_text())
            self.assertEqual(page.evaluate("[document.activeElement.dataset.ptype, document.activeElement.getAttribute('aria-pressed')]"),
                             ["avatar", "true"], "the keyboard is still on the chip it pressed")
            chip.click()
            page.fill("#q", "type:avatar")
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 1")
            page.fill("#q", "")
            self.assertEqual(self.errors, [])
        finally:   # (Hoard's guess again, for the other tests)
            page.evaluate("api('/api/tags', { method: 'POST', headers: { 'Content-Type': 'application/json' }, "
                          "body: JSON.stringify({ action: 'set-type', keys: [DATA.items.find(a => a.name === 'Rusk').tag_key], type: '' }) })")
        page.close()

    def test_a_note_on_a_product(self):
        """Issue #304: a note in a product's details, folded away while there's none and kept only on Save; a mark on
        its tile; the search finds its words, and note: searches notes alone."""
        page = self.open()
        page.locator(".slot", has_text="Rusk").click()
        self.assertEqual(page.locator("#detail textarea[data-pnote]").count(), 0, "folded away while there's none")
        page.click("#detail [data-act=noteedit]")
        box = page.locator("#detail textarea[data-pnote]")
        self.assertTrue(box.evaluate("el => el === document.activeElement"), "the box takes the focus")
        box.fill("For my avatar\nHue shifted to teal")
        page.click("#detail [data-act=notecancel]")
        self.assertEqual(page.evaluate("DATA.items.find(a => a.name === 'Rusk').your_note"), "", "nothing kept until Save")
        page.click("#detail [data-act=noteedit]")
        page.locator("#detail textarea[data-pnote]").fill("For my avatar\nHue shifted to teal")
        try:
            with page.expect_response(lambda r: r.url.endswith("/api/tags") and r.request.method == "POST"):
                page.click("#detail [data-act=notesave]")
            page.wait_for_function("() => (DATA.items.find(a => a.name === 'Rusk') || {}).your_note === 'For my avatar\\nHue shifted to teal'")
            page.wait_for_selector("#detail .pnote")
            self.assertEqual(page.locator("#detail .pnote").inner_text(), "For my avatar\nHue shifted to teal")
            self.assertEqual(page.locator(".slot", has_text="Rusk").locator(".note-mark").count(), 1, "a mark on its tile")
            self.assertIn("has a note", page.locator(".slot", has_text="Rusk").get_attribute("aria-label"))
            self.assertEqual(page.locator(".slot .note-mark").count(), 1, "only on the product with a note")
            for q in ("teal", "note:teal", 'note:"hue shifted"'):
                page.fill("#q", q)
                page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 1")
            page.fill("#q", "note:rusk")   # (its name isn't in its note)
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 0")
            page.fill("#q", "")
            self.assertEqual(self.errors, [])
        finally:   # (taken off again, for the other tests)
            page.evaluate("api('/api/tags', { method: 'POST', headers: { 'Content-Type': 'application/json' }, "
                          "body: JSON.stringify({ action: 'note', keys: [DATA.items.find(a => a.name === 'Rusk').tag_key], note: '' }) })")
        page.close()

    def test_bring_in_from_konoasset(self):
        """Issue #305: Bring in from KonoAsset... in the Menu asks for its data folder, says what bringing it in would do
        (changing nothing), and brings it in only after Bring in."""
        sys.path.insert(0, str(Path(__file__).parent))
        from test_konoasset import make_folder
        folder = make_folder(Path(tempfile.mkdtemp()))
        page = self.open()
        sent = []
        page.route("**/api/konoasset/bring-in", lambda route: (sent.append(json.loads(route.request.post_data)),
                                                               route.fulfill(status=200, json={"ok": True, "queued": False})))
        menu(page, "#settingsBtn")
        page.click("#settingsPanel [data-konoasset]")
        box = page.locator("dialog.hd-folder input")
        box.fill(str(folder.parent / "nowhere"))
        page.click("dialog.hd-folder button[value=yes]")
        page.locator("#toast", has_text="no folder there").wait_for()
        page.locator("dialog.hd-folder input").fill(str(folder))   # (asked again, with what was typed)
        page.click("dialog.hd-folder button[value=yes]")
        page.wait_for_function("() => document.querySelector('#askDialog') && document.querySelector('#askDialog').open")
        said = page.locator("#askText").inner_text()
        for words in ("In KonoAsset: 5 products.", "New Local products: 3.",   # (its Rusk isn't this library's: BOOTH item 1)
                      "Left out, with no files and not in your library: 2 (Rusk, Lost Thing).",
                      "Nothing in KonoAsset's folder is changed."):
            self.assertIn(words, said)
        self.assertEqual(sent, [], "nothing until Bring in")
        page.click("#askDialog button[value=yes]")
        page.locator("#toast", has_text="Bringing in from KonoAsset").wait_for()
        self.assertEqual(sent, [{"path": str(folder), "confirm": True}])
        self.assertEqual(self.errors, [])
        page.close()

    def test_sync_asks_first(self):
        """Issue #214: Sync says what it does, and on which stores, and starts only after Start."""
        page = self.open()
        asked = []
        page.route("**/api/sync", lambda route: (asked.append(route.request.post_data),
                                                  route.fulfill(status=400, json={"error": "Not in this test."})))
        page.click("#syncBtn")
        dialog = page.locator("#askDialog[open]")
        dialog.wait_for()
        self.assertRegex(dialog.inner_text(),   # (the list in the language's own way: Intl.ListFormat)
                         r"Sync reads what you own on Booth, Gumroad, Payhip,? and itch\.io, then downloads anything new\.")
        dialog.locator('button[value="no"]').click()
        page.wait_for_timeout(200)
        self.assertEqual(asked, [], "Cancel: no sync")
        page.click("#syncBtn")
        dialog.wait_for()
        dialog.locator('button[value="yes"]', has_text="Start").click()
        page.locator(".toast", has_text="Not in this test.").wait_for()
        self.assertEqual(len(asked), 1, "Start: it starts")
        self.assertEqual(self.errors, [])
        page.close()

    def test_the_bar_reads_logo_and_pages_search_then_hoards_links_and_the_buttons(self):
        """Issues #203, #236, #270: the bar reads the logo and the pages beside it (Library, Downloads, Local, Sets and
        Wishlists, Tasks, Projects), the search, then Hoard's own links (its version, GitHub, Discord, Hoard updates,
        Report a problem), Menu and Sync, at every width, text size and style; in a wide window the search is in the
        middle of it; when there isn't room, Hoard's links go in the Menu, then the search goes under the rest, and
        nothing else hides or overlaps (on a phone the logo and the pages are one row that scrolls). The footer keeps
        the rest."""
        page = self.open()
        check = """() => {
          const bar = document.querySelector('.bar').getBoundingClientRect(), search = document.querySelector('.bar .search').getBoundingClientRect();
          const shown = el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden';
          // (on a phone the logo and the pages are one row that scrolls sideways: a page past its edge is scrolled to,
          // and the row itself is inside the bar)
          const row = document.querySelector('.bar > .bar-side'), scrolls = getComputedStyle(row).overflowX === 'auto';
          const parts = [...document.querySelectorAll('.bar .brand, .bar .apptabs > *, .bar .search, .bar .bar-links > *, .bar .tools > *')]
            .filter(shown).map(el => [el.id || el.className || el.textContent, el.getBoundingClientRect(), scrolls && row.contains(el)]);
          const over = [];
          if (scrolls) { const rr = row.getBoundingClientRect(); if (rr.left < bar.left - 1 || rr.right > bar.right + 1) over.push('the row of pages is out of the bar'); }
          for (const [i, [a, ra, inRow]] of parts.entries()) {
            if (!inRow && (ra.left < bar.left - 1 || ra.right > bar.right + 1)) over.push(a + ' is out of the bar');
            for (const [b, rb] of parts.slice(i + 1))
              if (Math.min(ra.right, rb.right) - Math.max(ra.left, rb.left) > 1 && Math.min(ra.bottom, rb.bottom) - Math.max(ra.top, rb.top) > 1) over.push(a + ' over ' + b);
          }
          const r = sel => [...document.querySelectorAll(sel)].filter(shown).map(el => el.getBoundingClientRect());
          const fit = document.querySelector('.bar').dataset.fit || 'one', one = fit === 'one' || fit === 'centre';
          const before = r('.bar .brand, .bar .apptabs > *'), after = r('.bar .bar-links > *, .bar .tools > *');
          const first = document.querySelector('.bar > .bar-side'), end = document.querySelector('.bar > .bar-end');
          const sides = { pages: [...first.querySelectorAll('.apptabs > *')].map(e => e.textContent.trim().replace(/\\d+$/, '')),
                          links: [...end.querySelectorAll('.bar-links > *')].filter(shown).map(e => e.id === 'version' ? 'version' : e.textContent.trim()),
                          menu: getComputedStyle(document.querySelector('.barmenu-links')).display !== 'none'
                            ? [...document.querySelectorAll('.barmenu-links > *')].filter(e => !e.hidden).map(e => e.textContent.trim()) : [],
                          tools: [...end.querySelectorAll('.tools button, .tools a')].filter(e => e.getClientRects().length && !e.closest('.barmenu')).map(e => e.id) };
          const order = one ? before.every(p => p.right <= search.left + 1) && after.every(p => p.left >= search.right - 1)
                            : before.concat(after).every(p => p.bottom <= search.top + 1 || p.top >= search.bottom - 1);
          const middle = Math.abs((search.left + search.right) / 2 - (bar.left + bar.right) / 2);
          return { order, wide: search.width, over, sides, fit, middle, folded: document.querySelector('.bar').dataset.links === 'menu' };
        }"""
        links = ["Star on GitHub", "Discord", "Hoard updates", "Report a problem"]   # (issue #380: Star us on GitHub)
        seen, folded = set(), set()
        for path in ("", "downloads"):
            if path:
                goto(page, self.srv.url + path)
                page.locator("#menuBtn").wait_for()   # (nothing downloaded here)
                page.wait_for_load_state("networkidle")
            version = page.evaluate("DATA.version")
            foot = page.locator(".foot-links a").all_inner_texts()
            self.assertEqual(foot, ["Privacy", "Terms", "Made with AI"], "the footer keeps the rest")
            for style in ("", "treasure", "workbench"):
                for width, zoom in ((2600, 1), (1800, 1), (1350, 1), (1000, 1), (700, 1), (420, 1), (1800, 1.5), (1000, 1.5)):
                    with self.subTest(path=path or "library", style=style or "standard", width=width, zoom=zoom):
                        page.set_viewport_size({"width": width, "height": 800})
                        page.evaluate(f"""() => {{ document.documentElement.style.zoom = '{zoom}';
                          if ('{style}') document.documentElement.dataset.style = '{style}'; else delete document.documentElement.dataset.style; }}""")
                        # Wait for ResizeObserver and the fonts to settle under
                        # parallel CI load, rather than assuming a 120 ms frame.
                        page.evaluate("document.fonts.ready")
                        page.wait_for_function("() => { const got = (" + check + ")(); return got.order && !got.over.length; }")
                        if width == 2600 and zoom == 1:
                            page.wait_for_function("() => document.querySelector('.bar').dataset.links !== 'menu'")
                        got = page.evaluate(check)
                        seen.add(got["fit"])
                        folded.add(got["folded"])
                        self.assertTrue(got["order"], got)
                        self.assertEqual(got["sides"]["pages"], ["Library", "Downloads", "Local", "Sets and Wishlists", "Tasks", "Projects"])
                        if got["folded"]:   # (no room for them: in the Menu, with the version)
                            self.assertEqual(got["sides"]["links"], [])
                            self.assertEqual(got["sides"]["menu"], [f"Hoard {version}", "Star us on GitHub", *links[1:]])
                        else:
                            self.assertEqual(got["sides"]["links"], ["version", *links])
                            self.assertEqual(got["sides"]["menu"], [])
                        if width == 2600 and zoom == 1:
                            self.assertFalse(got["folded"], "a wide window has room for them")
                        self.assertEqual([b for b in got["sides"]["tools"] if b != "filtersToggle"], ["menuBtn", "syncBtn"] if not path else ["menuBtn", "downloadNew"])
                        self.assertGreater(got["wide"], 150, got)
                        self.assertEqual(got["over"], [], got)
                        if got["fit"] == "centre":   # (a wide window: the search in the middle of it, its whole width)
                            self.assertLess(got["middle"], 3, got)
                            self.assertGreater(got["wide"], 400, got)
        self.assertEqual(seen, {"centre", "one", "rows", "stack"}, "each way the bar fits was tried")
        self.assertEqual(folded, {True, False})
        # Hoard updates, and the Menu's links: one Report a problem as the other
        page.set_viewport_size({"width": 2600, "height": 800})
        page.evaluate("document.documentElement.style.zoom = '1'")
        self.assertIn("Updates to your assets are in Downloads", page.locator(".bar-links a", has_text="Hoard updates").get_attribute("title"))
        page.set_viewport_size({"width": 1000, "height": 800})
        page.wait_for_function("() => document.querySelector('.bar').dataset.links === 'menu'")
        page.focus("#menuBtn")
        page.keyboard.press("ArrowDown")
        self.assertEqual(page.evaluate("document.activeElement.textContent"), "Tags")
        page.keyboard.press("End")
        self.assertEqual(page.evaluate("document.activeElement.textContent"), "Report a problem", "the keys reach them")
        page.keyboard.press("Enter")
        page.locator("#supportDialog[open]").wait_for()
        self.assertEqual(self.errors, [])
        page.close()

    def test_the_top_bar_shrinks_back(self):
        """The bar's least height was the height measured from the bar itself, so once it had gone to two rows (a
        narrow window, a moment while loading) it stayed that tall, and Library and Downloads differed."""
        page = self.open()
        height = "() => document.querySelector('.bar').offsetHeight"
        page.set_viewport_size({"width": 1600, "height": 800})
        page.wait_for_timeout(100)
        one_row = page.evaluate(height)
        page.set_viewport_size({"width": 1000, "height": 800})
        page.wait_for_timeout(100)
        self.assertGreater(page.evaluate(height), one_row, "two rows")
        page.set_viewport_size({"width": 1600, "height": 800})
        page.wait_for_function(f"() => document.querySelector('.bar').offsetHeight === {one_row}")
        goto(page, self.srv.url + "downloads")
        page.wait_for_timeout(500)
        self.assertEqual(page.evaluate(height), one_row, "the same on Downloads")
        page.close()

    def test_gold_text_is_readable_in_the_light_theme(self):
        """Gold links and buttons were about 3.2:1 against the light theme's background; small text needs 4.5:1."""
        ctx = self.browser.new_context(color_scheme="light", viewport={"width": 1400, "height": 860})
        page = self.open(ctx)
        ratio = page.evaluate("""() => {
          const lum = c => { const [r, g, b] = c.match(/[\\d.]+/g).slice(0, 3).map(v => { v /= 255;
            return v <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4; }); return .2126 * r + .7152 * g + .0722 * b; };
          const probe = document.createElement("a"); probe.href = "#"; probe.textContent = "x";
          document.body.appendChild(probe);
          const css = getComputedStyle(document.documentElement);
          return ["--cave", "--ledge", "--stone"].map(v => { const bg = document.createElement("div");
            bg.style.color = css.getPropertyValue(v); document.body.appendChild(bg);
            const [a, b] = [lum(getComputedStyle(probe).color), lum(getComputedStyle(bg).color)];
            return (Math.max(a, b) + .05) / (Math.min(a, b) + .05); });
        }""")
        self.assertEqual(len(ratio), 3)
        for r in ratio:
            self.assertGreaterEqual(r, 4.5)
        ctx.close()

    def test_the_finished_panel_keeps_out_of_the_way(self):
        """The download panel, once finished, sat over the last tiles. Now the page has room to scroll them clear of
        it, and a job that went well lets it go after a moment; one with problems keeps it until you close it."""
        page = self.browser.new_page(viewport={"width": 1100, "height": 700})
        page.clock.install()
        goto(page, self.srv.entry_url())
        page.locator(".slot", has_text="Mochi").wait_for()
        pad = "() => parseFloat(getComputedStyle(document.querySelector('main')).paddingBottom)"
        before = page.evaluate(pad)
        page.evaluate("showDownload({ running: false, message: 'Done: 1 new, 0 updated.', log: [] })")
        page.wait_for_function(f"() => parseFloat(getComputedStyle(document.querySelector('main')).paddingBottom) > {before}")
        self.assertGreater(page.evaluate(pad), page.locator("#dlPanel").bounding_box()["height"])
        page.clock.run_for(9000)
        page.locator("#dlPanel").wait_for(state="hidden")
        page.evaluate("showDownload({ running: false, partial: true, message: 'Done. Couldn\\'t read Gumroad: see Stores.', log: [] })")
        page.clock.run_for(20000)
        self.assertTrue(page.locator("#dlPanel").is_visible(), "something went wrong: it stays")
        self.assertEqual(page.locator("#dlTitle").inner_text(), "Finished, with problems")
        page.close()

    def test_a_running_download_tucks_itself_away(self):
        """Issue #402: a running download's panel tucks itself away after 10 seconds, so its Stop isn't always under
        your hand; the bar's note brings it back, and so does a problem when it ends. One that ends well while tucked
        away stays so."""
        page = self.browser.new_page(viewport={"width": 1100, "height": 700})
        page.clock.install()
        goto(page, self.srv.entry_url())
        page.locator(".slot", has_text="Mochi").wait_for()
        page.evaluate("dlActive = true")   # (as a download Hoard started)
        running = "showDownload({ running: true, message: 'Downloading', log: [] })"
        page.evaluate(running)
        self.assertTrue(page.locator("#dlPanel").is_visible(), "shown as it starts")
        page.clock.run_for(5000)
        page.evaluate(running)
        self.assertTrue(page.locator("#dlPanel").is_visible())
        page.clock.run_for(6000)
        page.evaluate(running)
        self.assertTrue(page.locator("#dlPanel").is_hidden(), "tucked away after 10 seconds")
        page.evaluate(running)
        self.assertTrue(page.locator("#dlPanel").is_hidden(), "and it stays so while it runs")
        page.evaluate("document.querySelector('#job').hidden = false")
        page.click("#job")
        self.assertTrue(page.locator("#dlPanel").is_visible(), "the bar brings it back")
        self.assertTrue(page.locator("#tasksWin").is_hidden(), "not Tasks")
        page.clock.run_for(11000)
        page.evaluate(running)
        self.assertTrue(page.locator("#dlPanel").is_hidden(), "and it tucks away again")
        page.evaluate("showDownload({ running: false, error: 'The store refused', message: 'Couldn\\'t finish', log: [] })")
        self.assertTrue(page.locator("#dlPanel").is_visible(), "a problem is always said")
        self.assertEqual(page.locator("#dlTitle").inner_text(), "Couldn't finish")
        page.close()

    def test_the_save_for_hoard_bookmark_is_offered(self):
        """Stores offers the bookmark: its page on the website, opened in your usual browser (a link can't be dragged
        out of Hoard's window into another browser), or copied from here, as Hoard makes it."""
        from urllib.parse import unquote
        page = self.open()
        menu(page, "#storesBtn")
        link = page.locator("#payhipSaver")
        link.wait_for()
        self.assertEqual(link.get_attribute("href"), "https://hoard.furryup.link/save-for-hoard.html")
        self.assertEqual(link.get_attribute("target"), "_blank", "in your usual browser, not Hoard's window")
        href = page.evaluate("payhipSaverUrl()")   # what copy it copies
        self.assertTrue(href.startswith("javascript:void "))
        self.assertEqual(unquote(href[len("javascript:void "):]), payhip_saver())
        self.assertTrue(page.url.startswith(self.srv.url), "nothing ran in Hoard's page")
        self.assertEqual(self.errors, [])
        page.close()

    def test_settings_is_a_page_with_hoards_folders(self):
        """Settings is a page of its own, the whole window below the bar, its parts listed down the side (along the
        top in a narrow window); and Hoard's folders lists every folder Hoard uses, each opened by its name: Hoard's own
        made as it opens, never a path the page sends."""
        from unittest import mock
        from hoard.paths import logs_dir
        opened = []
        with mock.patch.object(server, "reveal", lambda p: opened.append(p) or "your file manager"):
            page = self.open()
            page.set_viewport_size({"width": 1280, "height": 800})
            menu(page, "#settingsBtn")
            page.locator("#settingsPanel").wait_for()
            box = page.locator("#settingsPanel").bounding_box()
            bar = page.evaluate("() => document.querySelector('header').getBoundingClientRect().bottom")
            self.assertEqual((box["x"], box["width"]), (0, 1280), "the whole width")
            self.assertLessEqual(abs(box["y"] - bar), 2, "from the bar down")
            nav, body = page.locator(".setjump").bounding_box(), page.locator(".set-body").bounding_box()
            self.assertLess(nav["x"] + nav["width"], body["x"], "its parts down the side")
            self.assertGreater(page.locator(".setjump button").nth(1).bounding_box()["y"], nav["y"] + 10, "one under another")
            rows = page.locator("#setPlaces .librow")
            rows.first.wait_for()
            ids = rows.evaluate_all("l => l.map(r => r.dataset.placeRow)")
            for pid in ("downloads", "edits", "data", "logs", "backups", "reports", "signins"):
                self.assertIn(pid, ids)
            self.assertIn("Where downloaded files are saved, as the stores sent them.", rows.first.inner_text())
            self.assertIn(self.tmp.name, rows.first.inner_text())
            # Hoard's own: made as it opens
            shutil.rmtree(logs_dir(), ignore_errors=True)
            page.locator("#setPlaces [data-place=logs]").click()
            page.wait_for_function("() => document.querySelector('#toast').textContent.includes('Opened in')")
            self.assertEqual(opened[-1], logs_dir())
            self.assertTrue(logs_dir().is_dir())
            # by its name only
            got = page.evaluate("apiPost('/api/folders/open', {id: '/etc'})")
            self.assertEqual(got["data"]["error"], "That isn't one of Hoard's folders.")
            self.assertEqual(len(opened), 1)
            # Issue #433: a wide window's room used: the cards in two columns, each whole, and Settings centred
            page.set_viewport_size({"width": 1920, "height": 1000})
            page.wait_for_timeout(200)
            nav, body = page.locator(".setjump").bounding_box(), page.locator(".set-body").bounding_box()
            self.assertGreater(body["width"], 1000, "wider than one column")
            self.assertLess(abs(nav["x"] - (1920 - (body["x"] + body["width"]))), 60, "centred: as much room either side")
            cards = page.locator(".set-card:not([hidden])").evaluate_all(
                "cs => cs.map(c => { const r = c.getClientRects(); return [Math.round(r[0].left), r.length]; })")
            self.assertEqual(len({left for left, _ in cards}), 2, ("two columns", cards))
            self.assertEqual({n for _, n in cards}, {1}, "each card whole in one column")
            # at a larger text size (the page zoomed), by Settings' own width: one column where two have no room
            page.set_viewport_size({"width": 1600, "height": 1000})
            page.evaluate("() => { document.documentElement.style.zoom = '1.5'; }")
            page.wait_for_timeout(200)
            lefts = page.locator(".set-card:not([hidden])").evaluate_all("cs => cs.map(c => Math.round(c.getBoundingClientRect().left))")
            self.assertEqual(len(set(lefts)), 1, ("one column at 150%", lefts))
            page.evaluate("() => { document.documentElement.style.zoom = ''; }")
            # a narrow window: its parts along the top again
            page.set_viewport_size({"width": 700, "height": 800})
            nav, body = page.locator(".setjump").bounding_box(), page.locator(".set-body").bounding_box()
            self.assertGreater(nav["width"], 600, "across the top")
            self.assertLess(abs(nav["x"] - body["x"]), 20, "not beside it")
            self.assertEqual(self.errors, [])
            page.close()

    def test_settings_save_as_they_change(self):
        from unittest import mock
        self.addCleanup(self.srv.cfg.update, new_days=self.srv.cfg.get("new_days", 7), download_retries=self.srv.cfg.get("download_retries", 2),
                        root=self.srv.cfg.get("root"))   # (the downloads folder too: a failure here never leaves it changed)
        with mock.patch.object(server, "save_config"):
            page = self.open()
            menu(page, "#settingsBtn")
            page.wait_for_function("() => document.querySelector('#setNewDays').value === '7'")
            self.assertEqual(page.locator("#setSave").count(), 0, "there's nothing to save")
            page.select_option("#setNewDays", "14")
            page.select_option("#setRetries", "0")
            page.locator("#settingsPanel .win-extra", has_text="Saved").wait_for()
            for _ in range(50):
                if self.srv.cfg.get("download_retries") == 0:
                    break
                page.wait_for_timeout(100)
            self.assertEqual((self.srv.cfg["new_days"], self.srv.cfg["download_retries"]), (14, 0))
            # a setting a running job reads is put back while it runs, and the others still save. Since #403 only a task
            # that uses the setting holds it, so the running job is a download (which uses the downloads folder), not
            # whatever task an earlier test in this class happened to leave behind
            was = self.srv.jobs._spec
            self.srv.jobs._spec = {"task": "download", "stores": ["booth"]}
            self.srv.jobs.state["running"] = True
            try:
                page.fill("#setRoot", "/somewhere/else")
                page.locator("#setRoot").press("Tab")
                page.get_by_text("can't change while Hoard is refreshing").wait_for()
                page.wait_for_function("() => document.querySelector('#setRoot').value !== '/somewhere/else'")
                page.select_option("#setNewDays", "3")
                for _ in range(50):
                    if self.srv.cfg.get("new_days") == 3:
                        break
                    page.wait_for_timeout(100)
                self.assertEqual(self.srv.cfg["new_days"], 3)
            finally:
                self.srv.jobs.state["running"] = False
                self.srv.jobs._spec = was
            page.close()

    def test_on_or_off_settings_are_switches(self):
        """Issue #480: each setting that's one thing on or off is a switch, as Features' are (its words first, the switch
        at the end of the line, said to be a switch), and saves as it did; a list of boxes to tick (what notifications
        send) stays boxes. In the dark and in the light."""
        from unittest import mock
        self.addCleanup(self.srv.cfg.update, offline_images=self.srv.cfg.get("offline_images", True))
        with mock.patch.object(server, "save_config"):
            for scheme in ("dark", "light"):
                ctx = self.browser.new_context(viewport={"width": 1400, "height": 900}, color_scheme=scheme)
                page = self.open(ctx)
                menu(page, "#settingsBtn")
                box = page.locator("#setOffline")
                box.wait_for(state="attached")
                for one in ("#setOffline", "#setStoreTags", "#setAskFiles", "#setMotion", "#setGlowOn", "#setUpdates"):
                    self.assertEqual(page.get_attribute(one, "role"), "switch", one)
                self.assertEqual(page.locator('[data-apprise-event][role="switch"]').count(), 0, "a list to tick stays boxes")
                box.scroll_into_view_if_needed()
                label = page.locator("label.set-toggle", has=box)
                words, switch = label.bounding_box(), box.bounding_box()
                self.assertGreater(switch["x"], words["x"] + words["width"] - switch["width"] - 2, "the switch at the line's end")
                self.assertEqual((round(switch["width"]), round(switch["height"])), (42, 24), "Features' switch")
                on = box.is_checked()
                label.click()
                for _ in range(50):
                    if self.srv.cfg.get("offline_images") is (not on):
                        break
                    page.wait_for_timeout(100)
                self.assertIs(self.srv.cfg.get("offline_images"), not on, "saved as it was")
                page.wait_for_timeout(400)   # (its colour's change, done)
                rgb = "c => { const d = document.createElement('i'); d.style.color = `var(${c})`; document.body.append(d); const v = getComputedStyle(d).color; d.remove(); return v; }"
                lit = page.locator("#settingsPanel .set-toggle > input:checked").first
                self.assertEqual(lit.evaluate("b => getComputedStyle(b).backgroundColor"), page.evaluate(rgb, "--gold"), f"on: gold ({scheme})")
                unlit = page.locator("#settingsPanel .set-toggle > input:not(:checked)").first
                self.assertEqual(unlit.evaluate("b => getComputedStyle(b).backgroundColor"), page.evaluate(rgb, "--seam"), f"off ({scheme})")
                page.reload()
                menu(page, "#settingsBtn")
                page.locator("#setOffline").wait_for(state="attached")
                self.assertIs(page.locator("#setOffline").is_checked(), not on, "as it was saved")
                label = page.locator("label.set-toggle", has=page.locator("#setOffline"))
                label.click()   # (back as it was)
                for _ in range(50):
                    if self.srv.cfg.get("offline_images") is on:
                        break
                    page.wait_for_timeout(100)
                ctx.close()

    def test_the_sidebar_folds(self):
        ctx = self.browser.new_context(viewport={"width": 1400, "height": 860})
        page = self.open(ctx)
        page.click("#sideFold")
        self.assertTrue(page.evaluate("document.body.classList.contains('side-folded')"))
        self.assertTrue(page.locator("#creatorFind").is_hidden())
        creators = page.locator(".sec-toggle", has_text="Creators")
        page.click("#sideFold")
        creators.click()
        self.assertTrue(page.locator("#creatorFind").is_hidden(), "a section folds on its own")
        page.reload()   # straight away: what just changed is sent as the page is left
        page.locator(".slot", has_text="Mochi").wait_for()
        self.assertTrue(page.locator("#creatorFind").is_hidden(), "and stays folded")
        self.assertFalse(page.evaluate("document.body.classList.contains('side-folded')"))
        ctx.close()

    def test_folder_tabs(self):
        page = self.open()
        tab = lambda s: page.locator(f'#storeSeg [data-store="{s}"]').bounding_box()
        self.assertGreater(tab("")["height"], tab("booth")["height"], "the tab shown is raised")
        page.click('#storeSeg [data-store="booth"]')
        page.wait_for_timeout(250)
        self.assertGreater(tab("booth")["height"], tab("")["height"])
        page.close()

    def test_hovering_a_tab_moves_nothing_else(self):
        """A tab rises a little when the pointer's on it, but only the tab: in 2.9.0 the whole row grew with it, and
        the page under it bounced up and down as the pointer went along the tabs."""
        page = self.open()
        where = lambda: page.evaluate("() => [document.querySelector('.shelf').offsetHeight, "   # noqa: E731
                                      "Math.round(document.querySelector('.slot').getBoundingClientRect().top)]")
        page.mouse.move(700, 700)
        page.wait_for_timeout(300)
        still = where()
        for s in ("booth", "gumroad", ""):
            before = page.locator(f'#storeSeg [data-store="{s}"]').bounding_box()
            page.hover(f'#storeSeg [data-store="{s}"]')
            page.wait_for_timeout(300)   # the rise has finished
            self.assertEqual(where(), still, f"hovering {s or 'Everything'}")
            if s:
                self.assertGreater(page.locator(f'#storeSeg [data-store="{s}"]').bounding_box()["height"], before["height"],
                                   "the tab itself still rises")
        page.close()

    def test_the_glow_follows_the_store(self):
        """No colour bar on the selected tab: the page glows from the bottom in the store's colour instead, and for
        Everything the stores you're signed in to drift through it."""
        page = self.open()
        glow = lambda: page.evaluate("() => [document.querySelector('#glow').classList.contains('flow'), "
                                     "document.querySelector('#glow .glow-in').style.backgroundImage]")
        flowing, image = glow()
        self.assertTrue(flowing, "Everything: the stores' colours drift")
        self.assertIn("--booth", image)
        self.assertIn("--gumroad", image)
        page.click('#storeSeg [data-store="gumroad"]')
        flowing, image = glow()
        self.assertFalse(flowing)
        self.assertIn("--gumroad", image)
        self.assertNotIn("--booth", image)
        self.assertEqual(page.evaluate("""() => getComputedStyle(document.querySelector('#storeSeg [aria-checked="true"]'), '::after').display"""),
                         "none", "no bar on the tab")
        page.close()

    def test_new_and_recently_added(self):
        page = self.open()
        mochi = page.locator(".slot", has_text="Mochi")
        self.assertEqual(mochi.locator(".badge.new").count(), 1)
        self.assertEqual(page.locator(".slot", has_text="Rusk").locator(".badge.new").count(), 0)
        self.addCleanup(lambda: self.srv.cfg.get("ui", {}).pop("sort", None))
        with mock.patch.object(server, "save_config"):   # (the sort is kept: not in the config other tests read)
            page.select_option("#sort", "added")
            self.assertEqual(page.locator(".slot .nm-t").first.inner_text(), "Mochi", "the newest first")
            page.click("[data-fresh]")
            self.assertEqual(page.locator(".slot").count(), 1)
            page.evaluate("uiFlush()")
            page.wait_for_timeout(300)
        page.close()

    def test_the_tasks_window(self):
        from unittest import mock
        gate = threading.Event()
        self.addCleanup(gate.set)

        def fake(stores, only, keys=None, check=False, **_kw):
            self.srv.jobs._set(message=f"working on {only}")
            gate.wait(20)
        with mock.patch.object(self.srv.jobs, "_download", fake):
            self.srv.jobs.start("download", ["booth"], only="first")
            self.srv.jobs.start("download", ["booth"], only="second")
            self.srv.jobs.start("download", ["gumroad"], only="third")
            page = self.open()
            page.click("#tasksTab")
            page.get_by_text('Download: Booth ("first")').wait_for()
            page.locator("#tasksBody .task-msg", has_text="working on first").wait_for()
            waiting = page.locator("#tasksBody .tasklist .task")
            self.assertEqual(waiting.count(), 2)
            self.assertEqual(page.locator("#tasksCount").inner_text(), "3")
            waiting.nth(1).locator("[data-task=remove]").click()
            page.wait_for_function("() => document.querySelectorAll('#tasksBody .tasklist .task').length === 1")
            page.get_by_text("Stopped: Booth went away").wait_for(state="attached")   # a finished one, from before
            self.assertTrue(page.locator("#job").is_visible(), "what's running shows on the shelf")
            gate.set()
            page.get_by_text("Nothing is running.").wait_for(timeout=15000)
            page.close()

    def test_progress_carries_on_after_a_status_read_fails(self):
        """A status read that fails now and then (Hoard busy or restarting, the computer waking) doesn't stop the
        progress for good: it's read again the next second, and carries on. Only several failing in a row stop it."""
        page = self.open()
        stores = page.evaluate("APP.views.library.DATA.stores")
        failing = {"left": 2}

        def status(route):   # two that fail, then a task running
            if failing["left"]:
                failing["left"] -= 1
                route.abort()
                return
            route.fulfill(content_type="application/json",
                          body=json.dumps({"job": {"running": True, "message": "Reading Booth"}, "stores": stores}))
        page.route("**/api/status", status)
        page.evaluate("APP.views.library.startPolling()")
        page.locator("#job", has_text="Reading Booth").wait_for(timeout=10000)
        self.assertEqual(failing["left"], 0)
        self.assertTrue(page.evaluate("APP.views.library.polling !== null"), "still following it")
        page.unroute("**/api/status")
        page.route("**/api/status", lambda route: route.abort())   # now every one fails: it stops, after a few
        page.wait_for_function("() => APP.views.library.polling === null", timeout=15000)
        self.assertTrue(page.locator("#job").is_hidden())
        page.close()

    def test_a_file_downloading_shows_its_progress_speed_and_time_left(self):
        from unittest import mock
        gate = threading.Event()
        self.addCleanup(gate.set)
        mb = 1024 * 1024

        def fake(stores, only, keys=None, check=False, **_kw):
            self.srv.jobs._set(task="download", message="    downloading Rusk.unitypackage: 20.0 MB of 80.0 MB (25%)",
                               transfer={"file": "Rusk.unitypackage", "got": 20 * mb, "total": 80 * mb,
                                         "speed": 2 * mb, "eta": 30})
            gate.wait(20)
        with mock.patch.object(self.srv.jobs, "_download", fake):
            self.srv.jobs.start("download", ["booth"], only="Rusk")
            page = self.open()
            bar = page.locator("#dlXfer .xfer-bar")
            bar.wait_for(timeout=10000)
            self.assertEqual(bar.get_attribute("aria-valuenow"), "25")
            self.assertEqual(page.locator("#dlXfer .xfer-file").inner_text(), "Rusk.unitypackage")
            self.assertEqual(page.locator("#dlXfer .xfer-stats").inner_text().split(),
                             "25% 20.0 MB of 80.0 MB · 2.0 MB/s · 30 s left".split())
            self.assertTrue(page.locator("#dlMessage").is_hidden(), "the bar says it all")
            self.srv.jobs.state["transfer"] = {"file": "Rusk.unitypackage", "got": 60 * mb, "total": 80 * mb,
                                               "speed": 4 * mb, "eta": 5}
            page.wait_for_function("() => document.querySelector('#dlXfer .xfer-bar').getAttribute('aria-valuenow') === '75'")
            page.locator("#dlXfer .xfer-stats", has_text="5 s left").wait_for()
            page.click("#tasksTab")
            page.locator("#tasksBody .xfer .xfer-stats", has_text="4.0 MB/s").wait_for()
            # a browser download: no size known, so the bar just says it's going
            self.srv.jobs.state["transfer"] = {"file": "Anko.zip", "got": 3 * mb, "total": None, "speed": mb, "eta": None}
            page.locator("#dlXfer .xfer-bar.unknown").wait_for()
            page.locator("#dlXfer .xfer-stats", has_text="3.0 MB so far · 1.0 MB/s").wait_for()
            gate.set()
            page.locator("#dlXfer").wait_for(state="hidden", timeout=15000)
            self.assertEqual(self.errors, [])
            page.close()

    def test_closing_while_working_asks_first(self):
        """2.9.2: closing Hoard's window while something runs asks: stop it first, carry on in the background (only
        in Hoard's own window), or close at once; Keep Hoard running is a setting, there too."""
        from unittest import mock
        gate = threading.Event()
        self.addCleanup(gate.set)
        hidden, closed = [], []
        self.addCleanup(setattr, self.srv, "hide_window", None)
        self.addCleanup(setattr, self.srv, "quit_app", None)
        self.addCleanup(self.srv.cfg.update, close_to_taskbar=self.srv.cfg.get("close_to_taskbar", True))
        self.srv.hide_window, self.srv.quit_app = (lambda: hidden.append(1)), (lambda: closed.append(1))
        with mock.patch.object(self.srv.jobs, "_download", lambda *a, **k: gate.wait(20)), \
                mock.patch.object(server, "save_config"):
            self.srv.jobs.start("download", ["booth"], only="Rusk")
            self.srv.jobs.start("download", ["gumroad"])
            page = self.open()
            page.evaluate("() => window.dispatchEvent(new Event('hoard-close'))")   # what the window's close button does
            dialog = page.locator("#closeDialog")
            dialog.wait_for()
            self.assertIn('Download: Booth ("Rusk") is running, and 1 more is waiting', page.locator("#closeWhat").inner_text())
            dialog.locator("[data-close='cancel']").click()
            self.assertTrue(dialog.is_hidden())
            page.evaluate("() => window.dispatchEvent(new Event('hoard-close'))")
            dialog.locator("[data-close='background']").click()
            for _ in range(40):
                if hidden:
                    break
                page.wait_for_timeout(100)
            self.assertEqual(hidden, [1], "the window went to the taskbar; Hoard carries on")
            self.assertEqual(closed, [])
            # Quit Hoard in Settings asks the same, while it's working
            menu(page, "#settingsBtn")
            page.locator("#backgroundRow").wait_for(state="visible")   # the setting, in Hoard's own window
            self.assertTrue(page.is_checked("#setBackground"), "on unless you turn it off")
            page.uncheck("#setBackground")
            for _ in range(40):
                if self.srv.cfg.get("close_to_taskbar") is False:
                    break
                page.wait_for_timeout(100)
            self.assertIs(self.srv.cfg.get("close_to_taskbar"), False, "saved as it changed")
            page.click("#quitHoard")
            dialog.wait_for()
            self.srv.jobs.clear_queue()
            gate.set()
            page.close()
        self.assertEqual(self.errors, [])

    def test_a_job_started_while_another_runs_waits(self):
        from unittest import mock
        gate = threading.Event()
        self.addCleanup(gate.set)
        with mock.patch.object(self.srv.jobs, "_download", lambda *a, **k: gate.wait(20)):
            self.srv.jobs.start("download", ["booth"], only="busy")
            page = self.open()
            page.locator('.slot', has_text="Rusk").click()
            page.click("#detail [data-act=download]")
            page.locator("#filesDialog[open] #filesAll").click()   # (Download everything: issue #225)
            page.get_by_text("Queued. It'll start once what's running now is done").wait_for()
            gate.set()
            page.close()
            # the queued download runs too, still the stand-in: left to run once the stand-in was gone, it was a
            # real Booth download, which on a slow runner outlasted the next tests' wait for nothing to be running
            jobs = self.srv.jobs
            for _ in range(200):
                if not jobs.state["running"] and not jobs.state["queue"]:
                    break
                time.sleep(0.05)
            self.assertTrue(jobs.busy.acquire(timeout=20), "the queued download finished")
            jobs.busy.release()


def mock_patch(target, name, value):
    from unittest import mock
    patcher = mock.patch.object(target, name, value)
    patcher.start()
    return patcher
