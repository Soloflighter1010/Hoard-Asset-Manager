"""New users who went through setup without signing in to a store (a report, 25 December 2026): every store said it was
signed in, so there was no Sign in to choose, and the Menu's Stores did nothing in Downloads and Local."""
from __future__ import annotations

import contextlib
import io
import json
import sqlite3
import threading
import types
import unittest
import urllib.request
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import browser, config, jobs, library, server
from hoard.common import NotLoggedIn

try:
    from tests.test_packages import BROWSER
    from playwright.sync_api import sync_playwright
except ImportError:
    BROWSER = False


class SomeoneNew(IsolatedTestCase):
    def setUp(self):
        home = self.fresh_home()
        cfg = {**config.load_config(), "root": str(home / "dl"), "setup_done": True}
        for s in ("payhip", "itch"):
            cfg[s] = {**cfg[s], "enabled": False}
        self.srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def cookies(self, store, site):
        """A store's page has been opened in Hoard's window: it gave it a cookie, as it gives everyone."""
        db = browser.profile_dir(self.srv.cfg, store) / "Default" / "Network" / "Cookies"
        db.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE cookies (host_key TEXT, encrypted_value BLOB, value TEXT)")
        con.execute("INSERT INTO cookies VALUES (?, x'7631', '')", (site,))
        con.commit()
        con.close()

    def read(self, store, got):
        """Hoard reads a store, which answers with these products, or asks it to sign in (None)."""
        def fetch(ctx, cfg, say):
            if got is None:
                raise NotLoggedIn("not signed in")
            return got
        window = types.SimpleNamespace(close=lambda: None)
        with mock.patch.object(jobs, "reachable", lambda s: True), mock.patch.object(jobs, "cache_images", return_value=0), \
                mock.patch.object(library, "store_tags_from_pages", return_value=0), mock.patch.object(jobs, "launch", lambda *a, **k: window), \
                mock.patch.object(jobs, "_playwright", lambda: (lambda: contextlib.nullcontext(None))), \
                mock.patch.dict(jobs.FETCHERS, {store: fetch}), contextlib.redirect_stdout(io.StringIO()):
            self.srv.jobs._refresh([store])

    def ask(self, path):
        request = urllib.request.Request(f"http://127.0.0.1:{self.srv.server_address[1]}{path}", headers={"X-Hoard-Key": self.srv.key})
        with urllib.request.urlopen(request, timeout=20) as r:
            return json.loads(r.read())

    def signed_in(self, store="gumroad"):
        """What the Library's and the setup assistant's answers say."""
        a = self.ask("/api/library")["signed_in"][store]
        self.assertEqual(self.ask("/api/setup")["stores"][store]["signed_in"], a)
        return a

    def test_a_store_that_asks_hoard_to_sign_in_isnt_signed_in(self):
        self.assertFalse(self.signed_in())
        self.cookies("gumroad", ".gumroad.com")
        self.assertTrue(self.signed_in(), "not asked yet: its cookies are all there is to go by")
        self.read("gumroad", None)
        self.assertFalse(self.signed_in(), "it said so")
        self.srv.lib.set_error("gumroad", "Couldn't reach Gumroad.")
        self.assertFalse(self.signed_in(), "and still hasn't been signed in to")
        self.assertFalse(library.Library(self.srv.lib.path).signed_out("booth"))
        self.assertTrue(library.Library(self.srv.lib.path).signed_out("gumroad"), "kept, for when Hoard opens again")
        self.srv.lib.merge_store("gumroad", [library.item("gumroad", "1", name="Hat", creator="Maker")])
        self.assertFalse(self.signed_in(), "importing its saved pages isn't signing in")
        self.srv.lib.signing_in("gumroad")
        self.assertTrue(self.signed_in(), "once you've been through its sign-in")
        self.read("gumroad", None)
        self.read("gumroad", [library.item("gumroad", "1", name="Hat", creator="Maker")])
        self.assertTrue(self.signed_in(), "and once it's been read")

    def test_what_an_older_hoard_kept(self):
        self.cookies("gumroad", ".gumroad.com")
        self.srv.lib.set_error("gumroad", "Not signed in. Choose Sign in, then close the browser window when you're done.")
        self.assertFalse(self.signed_in())
        self.srv.lib.signing_in("gumroad")
        self.assertIsNone(self.srv.lib.data["stores"]["gumroad"]["error"])

    def test_a_sign_in_that_ended_can_still_be_signed_out_of(self):
        """What it read is still listed and its cookies kept: Stores has both Sign in and Sign out."""
        self.cookies("gumroad", ".gumroad.com")
        out = lambda: self.ask("/api/library")["sign_out"]   # noqa: E731
        self.assertEqual(out(), ["gumroad"])
        self.read("gumroad", None)
        self.assertEqual(out(), [], "never signed in to: nothing of yours")
        self.read("gumroad", [library.item("gumroad", "1", name="Hat", creator="Maker")])
        self.read("gumroad", None)
        self.assertEqual((self.signed_in(), out()), (False, ["gumroad"]))

    def test_signing_in_from_the_command_line(self):
        from hoard import cli
        self.srv.lib.set_error("gumroad", "Not signed in.", signed_out=True)
        window = types.SimpleNamespace(close=lambda: None)
        with mock.patch.object(cli, "_playwright", lambda: (lambda: contextlib.nullcontext(None))), mock.patch.object(cli, "launch", lambda *a: window), \
                mock.patch.object(cli, "start_afresh", lambda *a: ""), mock.patch.object(cli, "open_sign_in_pages", lambda *a: None), \
                mock.patch.object(cli, "check_saved_signin", lambda *a: None), mock.patch.object(cli, "LIBRARY_FILE", self.srv.lib.path), \
                mock.patch("builtins.input", return_value=""), contextlib.redirect_stdout(io.StringIO()):
            cli.cmd_login(self.srv.cfg, "gumroad")
        self.assertFalse(library.Library(self.srv.lib.path).signed_out("gumroad"))

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium")
    def test_stores_over_downloads_follows_what_it_does(self):
        """Signed out of over Downloads, a store's row says so once it's done, and its buttons work again; and setup run
        again reads no store because you'd signed in to it before."""
        self.cookies("gumroad", ".gumroad.com")
        with sync_playwright() as pw:
            window = pw.chromium.launch()
            page = window.new_page(viewport={"width": 1280, "height": 860})
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => DATA && DATA.version")
            page.click('.apptabs a[href="/downloads"]')
            page.wait_for_function("() => APP.active === 'downloads'")
            page.click("#menuBtn")
            page.click("#storesBtn")
            page.locator('#storeRows [data-logout="gumroad"]').wait_for()
            self.srv.lib.set_error("gumroad", "Not signed in.", signed_out=True)
            page.evaluate("load()")
            page.locator('#storeRows [data-login="gumroad"]:not([disabled])').wait_for(timeout=5000)
            self.assertEqual(page.locator('#storeRows [data-logout="gumroad"]').count(), 0)
            page.evaluate("() => { SETUP.asked.add('gumroad'); return openSetup(); }")
            self.assertEqual(page.evaluate("SETUP.asked.size"), 0)
            window.close()

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium")
    def test_the_menus_stores_opens_on_every_page(self):
        """It answered in the Library only. Chosen while Stores is open already (Hoard opens it when a store can't be
        read), it closed it."""
        with sync_playwright() as pw:
            window = pw.chromium.launch()
            page, errors, asked = window.new_page(viewport={"width": 1280, "height": 860}), [], []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/api/login", lambda r: (asked.append(json.loads(r.request.post_data)["stores"]), r.fulfill(json={"ok": True})))

            def stores():
                page.click("#menuBtn")
                page.click("#storesBtn")
                page.locator("#stores:not([hidden])").wait_for(timeout=5000)
                self.assertEqual(page.locator("#storeRows [data-refresh]").count(), 2, page.url)
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => DATA && DATA.version")
            stores()
            stores()   # (again, with it open)
            page.keyboard.press("Escape")
            page.locator("#stores").wait_for(state="hidden")
            for link in page.locator(".apptabs a").all():
                link.click()
                stores()
                page.keyboard.press("Escape")
                page.locator("#stores").wait_for(state="hidden")
            page.click('.apptabs a[href="/downloads"]')
            page.wait_for_function("() => APP.active === 'downloads'")
            page.reload()   # (Hoard opened on Downloads: the Library hasn't been shown)
            page.wait_for_function("() => APP.active === 'downloads' && DATA && DATA.version")
            stores()
            page.click('#storeRows [data-login="gumroad"]')
            for _ in range(40):
                if asked:
                    break
                page.wait_for_timeout(50)
            self.assertEqual((asked, errors), ([["gumroad"]], []))
            window.close()

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium")
    def test_setup_reads_only_the_stores_you_signed_in_to(self):
        with sync_playwright() as pw:
            window = pw.chromium.launch()
            for opened, read in ((None, []), ("gumroad", [["gumroad"]])):
                page, asked = window.new_page(), []
                page.route("**/api/login", lambda r: r.fulfill(json={"ok": True}))
                page.route("**/api/refresh", lambda r, _request, asked=asked: (asked.append(json.loads(r.request.post_data)["stores"]), r.fulfill(json={"ok": True})))
                page.goto(self.srv.entry_url())
                page.wait_for_function("() => DATA && DATA.version")
                page.evaluate("openSetup().then(() => { SETUP.step = setupSteps().indexOf('signin'); renderSetup(); })")
                page.locator("#setupTitle", has_text="Sign in to your stores").wait_for()
                if opened:   # (its window may still be open when setup ends: it's read once that's closed)
                    page.click(f'[data-signin="{opened}"]')
                    page.locator(f'[data-signin="{opened}"][disabled]').wait_for()
                page.evaluate("() => { SETUP.step = setupSteps().length - 1; renderSetup(); }")
                page.click("#setupNext")
                page.locator("#setup").wait_for(state="hidden")
                for _ in range(40 if read else 8):   # (it's asked once the library has been read again)
                    if asked:
                        break
                    page.wait_for_timeout(100)
                self.assertEqual(asked, read, opened)
                page.close()
            window.close()


if __name__ == "__main__":
    unittest.main()
