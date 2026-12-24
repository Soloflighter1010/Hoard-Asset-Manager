"""Get the free ones: a Booth wishlist's free products, each one's free files downloaded from its own page (which is
what puts a free item in your Booth library), never a file you have already, only one that's missing."""
from __future__ import annotations

import contextlib
import json
import http.client
import os
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, downloader, jobs, library, server
from hoard.safety import ACCESS_HEADER

try:
    from tests.test_packages import BROWSER
except Exception:   # (no Playwright here)
    BROWSER = False

FREE = {"id": "7666744", "name": "Deluxe Getaway Emote", "creator": "Dgabage Warehouse",
        "url": "https://booth.pm/en/items/7666744", "thumbnail": ""}


class Downloads(IsolatedTestCase):
    """The Booth download, given Get the free ones' products: those alone (the library isn't read), each one's files
    from its own page; a file already on disk isn't downloaded again, and one that's gone missing is."""

    def run_sync(self, root: Path, opened: list, fetched: list) -> downloader.Report:
        """One Get the free ones download of FREE into root: the pages it read (opened) and the files it fetched."""
        cfg = {**config.load_config(), "root": str(root), "request_delay": 0}
        cfg["booth"] = {**cfg["booth"], "save_thumbnails": False}

        def item_files(page, url):
            """The free item's page: one file."""
            opened.append(url)
            return [{"name": "Getaway.zip", "url": "https://booth.pm/downloadables/5503"}]

        def fetch(page, sess, f, folder, fid, route, timeout_s, name_for=lambda n: n):
            """Booth's file, saved where it goes."""
            fetched.append(fid)
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "Getaway.zip").write_bytes(b"zip")
            return "Getaway.zip", 3

        def no_library(page, cfg):
            """Get the free ones never reads the library: only the products it was given."""
            raise AssertionError("the library was read")
        ctx = mock.MagicMock()
        ctx.pages = [mock.MagicMock()]
        report = downloader.Report()
        args = SimpleNamespace(dry_run=False, headed=False, only=None, keys=None, store="booth", targets={}, free=[FREE])
        with mock.patch.object(downloader, "_playwright", lambda: (lambda: contextlib.nullcontext(None))), \
                mock.patch.object(downloader, "launch_context", lambda *a, **k: ctx), \
                mock.patch.object(downloader, "booth_library", no_library), \
                mock.patch.object(downloader, "session_from_context", lambda *a: mock.MagicMock()), \
                mock.patch.object(downloader, "booth_item_files", item_files), \
                mock.patch.object(downloader, "booth_fetch", fetch):
            downloader.sync_booth(cfg, root, args, report)
        return report

    def test_once_then_never_again_unless_missing(self):
        root = Path(tempfile.mkdtemp())
        opened, fetched = [], []
        report = self.run_sync(root, opened, fetched)
        self.assertEqual(opened, [FREE["url"]], "its own page, for its free files")
        self.assertEqual(fetched, ["5503"])
        self.assertEqual(report.new_assets, ["Booth: Dgabage Warehouse / Deluxe Getaway Emote"])
        saved = next(root.rglob("Getaway.zip"))

        fetched.clear()
        report = self.run_sync(root, opened, fetched)   # asked again: the file is there
        self.assertEqual(fetched, [], "a file already on disk isn't downloaded again")
        self.assertEqual((report.new_assets, report.new_files), ([], []))

        saved.unlink()   # gone missing: it's downloaded again
        report = self.run_sync(root, opened, fetched)
        self.assertEqual(fetched, ["5503"])
        self.assertTrue(saved.exists())


def started_server(test: unittest.TestCase, items: list[dict], wished: list[dict], features: dict | None = None):
    """Hoard's server with these library items and a Booth wishlist of these products (wished), serving; and the
    wishlist's id."""
    from hoard import sets
    tmp = Path(tempfile.mkdtemp())
    env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
    env.start()
    test.addCleanup(env.stop)
    (tmp / "dl").mkdir()
    cfg = {**config.load_config(), "root": str(tmp / "dl"), "setup_done": True,
           "ui": {"toured": True, **({"features": features} if features else {})}}
    srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False)
    with srv.lib.lock:   # (in memory only)
        srv.lib.data["items"] = items
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    test.addCleanup(srv.server_close)
    test.addCleanup(srv.shutdown)
    made = sets.SetStore().put_wishlists([{"store": "booth", "list": "Loved items", "products": wished}])["sets"]
    return srv, next(s["id"] for s in made if s.get("kind") == "wishlist")


def product(n: str, name: str, price: str, **more) -> dict:
    """A product on a Booth wishlist."""
    from hoard import wishlists
    return wishlists.product("booth", name, id_=n, creator="Kitsu", url=f"https://booth.pm/ja/items/{n}", price=price, **more)


class Choosing(IsolatedTestCase):
    """POST /api/wishlists/free: only a wishlist's products on Booth that cost nothing, aren't yours yet and have
    nothing downloaded; those for adults only while they're shown; and only the ones asked for."""

    def ask(self, srv, body: dict):
        """POST /api/wishlists/free, the task itself not run: (its answer, what the task was started with or None)."""
        with mock.patch.object(srv.jobs, "start", return_value="started") as start:
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", "/api/wishlists/free", json.dumps(body), {ACCESS_HEADER: srv.key, "Content-Type": "application/json"})
            r = c.getresponse()
            got = (r.status, json.loads(r.read()))
            c.close()
        return got, start.call_args

    def test_which(self):
        wished = [product("1", "Free hat", "¥ 0"), product("2", "Paid hat", "¥ 500"), product("3", "Free and owned", "¥ 0"),
                  product("4", "Free for adults", "¥ 0", adult=True), product("5", "From free", "¥ 0〜")]
        items = [library.item("booth", "3", name="Free and owned", creator="Kitsu", url="https://booth.pm/ja/items/3")]
        srv, sid = started_server(self, items, wished, {"adult": False})
        (status, said), call = self.ask(srv, {"id": sid})
        self.assertEqual(status, 200, said)
        self.assertEqual((call.args[0], call.args[1]), ("free", ["booth"]))
        got = call.kwargs["local"]["products"]
        self.assertEqual([p["name"] for p in got], ["Free hat", "From free"],
                         "not a paid one, nor one you own, nor one for adults while they're hidden")
        self.assertEqual(got[0], {"id": "1", "name": "Free hat", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1",
                                  "thumbnail": ""})
        self.assertEqual(said["count"], 2)
        (status, said), call = self.ask(srv, {"id": sid, "keys": [self.key(sid, "Free hat"), self.key(sid, "Paid hat")]})
        self.assertEqual([p["name"] for p in call.kwargs["local"]["products"]], ["Free hat"],
                         "those asked for that are free to get, and only them")

    def key(self, sid: str, name: str) -> str:
        """A wishlist's product's key, by its name."""
        from hoard import sets
        kept = next(s for s in sets.SetStore().load()["sets"] if s["id"] == sid)
        return next(k for k in kept["items"] if (kept.get("products") or {}).get(k, {}).get("name") == name)

    def test_for_adults_while_shown_and_none_left(self):
        wished = [product("4", "Free for adults", "¥ 0", adult=True), product("2", "Paid hat", "¥ 500")]
        srv, sid = started_server(self, [], wished)
        (status, said), call = self.ask(srv, {"id": sid})
        self.assertEqual([p["name"] for p in call.kwargs["local"]["products"]], ["Free for adults"], "shown: taken")
        srv2, sid2 = started_server(self, [], [product("2", "Paid hat", "¥ 500")])
        (status, said), call = self.ask(srv2, {"id": sid2})
        self.assertEqual(status, 400)
        self.assertIn("Nothing on this wishlist is free to get", said["error"])
        self.assertIsNone(call, "no task for nothing")
        (status, said), _ = self.ask(srv2, {"id": "not-a-set"})
        self.assertEqual(status, 404)


class Task(IsolatedTestCase):
    """jobs.py's "free": the download of those products, then a quick refresh of Booth, saying what it got, and what
    it didn't, truthfully."""

    def run_free(self, report: dict, refresh=None) -> tuple[jobs.Jobs, list]:
        """_free over FREE (and one without an id), its download ending with this report; refresh: what the quick
        refresh does, if not nothing. (The job, the calls made.)"""
        tmp = Path(tempfile.mkdtemp())
        job = jobs.Jobs(config.load_config(), library.Library(tmp / "library.json"))
        calls = []

        def download(stores, only, **kw):
            """The download, ending with report."""
            calls.append(("download", stores, kw.get("free")))
            job.state["report"] = {"new_assets": 0, "new_files": 0, "updated": 0, "skipped": 0, "failed": 0,
                                   "problems": [], "skipped_list": [], "stores_done": ["booth"], **report}

        def quick(stores):
            """The quick refresh of Booth."""
            calls.append(("refresh", stores))
            if refresh:
                refresh(job)
        with mock.patch.object(job, "_download", download), mock.patch.object(job, "_quick_refresh", quick):
            job._free(["booth"], {"set": "s1", "products": [FREE, {"name": "no id"}]})
        return job, calls

    def test_says_what_it_got(self):
        job, calls = self.run_free({"new_assets": 1, "new_files": 1})
        self.assertEqual(calls, [("download", ["booth"], [FREE]), ("refresh", ["booth"])])
        self.assertEqual(job.state["message"], "Got 1 free product from Booth: they're in your Booth library now.")
        self.assertFalse(job.state.get("error"))
        self.assertEqual(jobs.describe_job("free", ["booth"]), "Get the free ones: Booth")
        job, _ = self.run_free({})
        self.assertEqual(job.state["message"], "Nothing new to download: you have their files already.")
        job, _ = self.run_free({"updated": 2})   # (files gone missing, downloaded again)
        self.assertEqual(job.state["message"], "Downloaded 2 files you didn't have (missing, or changed) from Booth.")

    def test_never_says_you_have_them_when_you_dont(self):
        # not signed in to Booth: nothing was got, and the library isn't read again for nothing
        job, calls = self.run_free({"stores_done": [], "skipped": 1,
                                    "skipped_list": ["Booth: not signed in, so skipped. Sign in from Stores to include it."]})
        self.assertEqual(calls, [("download", ["booth"], [FREE])])
        self.assertEqual(job.state["message"], "Nothing was got: you're not signed in to Booth. Sign in to it "
                                               "(Stores, then Sign in), then try again.")
        self.assertTrue(job.state["error"])
        job, _ = self.run_free({"stores_done": [], "failed": 1, "problems": ["Booth: Booth isn't answering"]})
        self.assertEqual(job.state["message"], "Couldn't get them from Booth: Booth isn't answering")
        # a page with no files, and a file that failed
        job, _ = self.run_free({"skipped": 1, "failed": 1})
        self.assertEqual(job.state["message"], "Nothing was downloaded. 1 left out (the log says why). "
                                               "1 file couldn't be downloaded (see the log).")
        self.assertTrue(job.state["partial"])

    def test_the_download_says_whether_booth_ran_through(self):
        # (what _free goes by: Booth's part of the download done, signed in and reached, or not)
        tmp = Path(tempfile.mkdtemp())
        job = jobs.Jobs(config.load_config(), library.Library(tmp / "library.json"))
        for done in (["booth"], []):
            report = downloader.Report()
            report.stores_done.extend(done)
            with mock.patch.object(downloader, "cmd_sync", lambda cfg, args: report):
                job._download(["booth"], None, free=[FREE])
            self.assertEqual(job.state["report"]["stores_done"], done)

    def test_a_refresh_that_fails_is_said(self):
        def fails(job):
            """Booth's library couldn't be read again."""
            job.state.update(error="Booth isn't answering.", message="Booth isn't answering.")
        job, _ = self.run_free({"new_assets": 2, "new_files": 2}, fails)
        self.assertEqual(job.state["message"], "Got 2 free products from Booth: they're in your Booth library now. "
                                               "Booth isn't answering.")
        self.assertTrue(job.state["partial"])
        self.assertFalse(job.state.get("error"), "the files came: partly done, not failed")


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Page(IsolatedTestCase):
    """On a Booth wishlist: Get the free ones (N) beside Share, and Get it free on each free product not yours yet;
    each asks first, saying what it does, then starts the task."""

    def test_the_buttons(self):
        from playwright.sync_api import sync_playwright
        wished = [product("1", "Free hat", "¥ 0"), product("2", "Paid hat", "¥ 500"), product("6", "Free scarf", "0 JPY")]
        srv, sid = started_server(self, [library.item("booth", "9", name="Mine", creator="Kitsu")], wished)
        with mock.patch.object(srv.jobs, "start", return_value="started") as start, sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(lambda url: "pximg" in url, lambda route: route.abort())
            page.goto(srv.entry_url().replace("/#", f"/#store=Sets&set={sid}&"))
            head = page.locator("#setView [data-setx=getfree]")
            head.wait_for()
            self.assertEqual(head.inner_text(), "Get the free ones (2)")
            self.assertEqual(page.locator("#setMore [data-setx=getfree]").count(), 2, "on each free one, not the paid one")
            # drawn in their places, wide and narrow: each tile's buttons inside it (they ran over the next tile), and
            # the header's apart (Get the free ones touched Share)
            for width in (1400, 420):
                page.set_viewport_size({"width": width, "height": 900})
                page.wait_for_timeout(200)
                out = page.evaluate("""() => {
                  const over = [], box = e => e.getBoundingClientRect();
                  for (const tile of document.querySelectorAll('#setMore .slot.ext')) for (const b of tile.querySelectorAll('.ext-row > *')) {
                    if (box(b).left < box(tile).left - 1 || box(b).right > box(tile).right + 1) over.push(b.className);
                  }
                  const share = box(document.querySelector('#setView [data-setx=share]')), free = box(document.querySelector('#setView [data-setx=getfree]'));
                  return { over, gap: Math.max(free.left - share.right, free.top - share.bottom),
                           sideways: document.documentElement.scrollWidth - innerWidth };
                }""")
                self.assertEqual((out["over"], out["sideways"]), ([], 0), width)
                self.assertGreaterEqual(out["gap"], 6, width)
            page.set_viewport_size({"width": 1400, "height": 900})
            head.click()
            dialog = page.locator("#askDialog")
            dialog.wait_for()
            text = " ".join(dialog.inner_text().split())
            for words in ("Get these 2 free products from Booth?", "Free hat", "Free scarf",
                          "which adds it to your Booth library", "accept its creator's terms of use",
                          "Files you have already aren't downloaded again"):
                self.assertIn(words, text)
            self.assertNotIn("Paid hat", text)
            dialog.get_by_role("button", name="Cancel").click()
            page.wait_for_timeout(300)
            start.assert_not_called()
            page.locator("#setMore [data-setx=getfree]").first.click()
            dialog.wait_for()
            self.assertIn("free from Booth?", dialog.inner_text())
            # its answer waited for through Playwright, never time.sleep: the page's requests go through page.route's
            # check here, in Python, so one sent while this thread slept waited for it (CI's runners, slower, sent it
            # after the click had returned: the task was never asked for)
            with page.expect_response(lambda r: "/api/wishlists/free" in r.url) as answer:
                dialog.get_by_role("button", name="Get it free").click()
            self.assertEqual(answer.value.status, 200)
            self.assertEqual(start.call_args.args[:2], ("free", ["booth"]))
            self.assertEqual(len(start.call_args.kwargs["local"]["products"]), 1, "that one alone")
            browser.close()
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
