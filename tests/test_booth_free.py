"""Get the free ones: a Booth wishlist's free products, each added to your Booth library and listed in Hoard, with nothing
downloaded: you download the ones you want."""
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
from hoard.api import sets as sets_api
from hoard.safety import ACCESS_HEADER

try:
    from tests.test_packages import BROWSER
except Exception:   # (no Playwright here)
    BROWSER = False

FREE = {"id": "7666744", "name": "Deluxe Getaway Emote", "creator": "Dgabage Warehouse",
        "url": "https://booth.pm/en/items/7666744", "thumbnail": ""}


class Adding(IsolatedTestCase):
    """Booth's part, given Get the free ones' products: each added to your Booth library from its own page (the library
    isn't read), and nothing downloaded, not even its folder made."""

    LINK = "https://booth.pm/downloadables/5503?variation_id=12841072"

    def run_sync(self, root: Path, asked: list, answer=None, files: list | None = None, free: list | None = None,
                 library_: list | None = None) -> tuple[downloader.Report, list]:
        """Booth asked for FREE (or free): the links it's asked for go in asked, and it answers with answer (an error
        to raise), if any. files: what each page lists. library_: a sync of a library of these instead. The report, and
        the pages opened."""
        cfg = {**config.load_config(), "root": str(root), "request_delay": 0}
        cfg["booth"] = {**cfg["booth"], "save_thumbnails": False}
        opened = []

        def item_files(page, url):
            """The free item's page: one file."""
            opened.append(url)
            return [{"name": "Getaway.zip", "url": self.LINK}] if files is None else files

        def location(sess, url):
            """Booth's answer to a file's link: its download address, never followed."""
            asked.append(url)
            if answer:
                raise answer
            return "https://booth.pximg.net/x"

        def the_library(page, cfg):
            """Your library: never read by Get the free ones."""
            if library_ is None:
                raise AssertionError("the library was read")
            return library_
        ctx = mock.MagicMock()
        ctx.pages = [mock.MagicMock()]
        report = downloader.Report()
        args = SimpleNamespace(dry_run=False, headed=False, only=None, keys=None, store="booth", targets={},
                               **({} if library_ is not None else {"free": free or [FREE]}))
        with mock.patch.object(downloader, "_playwright", lambda: (lambda: contextlib.nullcontext(None))), \
                mock.patch.object(downloader, "launch_context", lambda *a, **k: ctx), \
                mock.patch.object(downloader, "booth_library", the_library), \
                mock.patch.object(downloader, "session_from_context", lambda *a: mock.MagicMock()), \
                mock.patch.object(downloader, "booth_item_files", item_files), \
                mock.patch.object(downloader, "booth_file_location", location), \
                mock.patch.object(downloader, "booth_fetch", side_effect=AssertionError("a file was downloaded")), \
                mock.patch.object(downloader, "save_thumbnail", side_effect=AssertionError("a picture was saved")):
            downloader.sync_booth(cfg, root, args, report)
        return report, opened

    def test_added_and_nothing_downloaded(self):
        root, asked = Path(tempfile.mkdtemp()), []
        report, opened = self.run_sync(root, asked)
        self.assertEqual((opened, asked, report.asked), ([FREE["url"]], [self.LINK], [FREE["id"]]),
                         "its own page, then its Free Download link, whose address isn't followed")
        self.assertEqual((report.new_assets, report.new_files, report.failed, report.skipped), ([], [], [], []))
        self.assertEqual([x for x in root.rglob("*") if x.is_dir() and "Getaway" in x.name], [], "no folder for it")
        self.assertEqual(list(root.rglob("*.zip")), [])

    def test_one_that_fails_doesnt_stop_the_rest(self):
        """Booth not answering is said, and not counted as asked; a page with no free files is left out."""
        two = [FREE, {**FREE, "id": "2", "name": "Other", "url": "https://booth.pm/en/items/2"}]
        with mock.patch.object(downloader, "booth_browser_download",
                               side_effect=[RuntimeError("Booth didn't start the download"), ("", 0)]):
            report, _ = self.run_sync(Path(tempfile.mkdtemp()), [], RuntimeError("booth.pm answered HTTP 500"), free=two)
        self.assertEqual(report.asked, ["2"])
        self.assertIn("couldn't be added to your Booth library: Booth didn't start the download", report.failed[0])
        report, _ = self.run_sync(Path(tempfile.mkdtemp()), [], files=[])
        self.assertEqual((report.asked, report.failed), ([], []))
        self.assertIn("no free files on its page", report.skipped[0])

    def test_asked_through_the_browser_when_booth_turns_hoard_away(self):
        """The link opened in the signed-in browser, and the download it starts stopped, no file kept."""
        clicked = []
        with mock.patch.object(downloader, "booth_browser_download", lambda page, url, folder, *a, **k: clicked.append((url, folder)) or ("", 0)):
            report, _ = self.run_sync(Path(tempfile.mkdtemp()), [], RuntimeError("booth.pm answered HTTP 403"))
        self.assertEqual(clicked, [(self.LINK, None)])
        self.assertEqual((report.asked, report.failed), ([FREE["id"]], []))
        download, page = mock.MagicMock(), mock.MagicMock()
        page.url = "https://booth.pm/en/items/7666744"
        page.on = lambda _name, heard: heard(download)
        self.assertEqual(downloader.booth_browser_download(page, self.LINK, None, "", "", 5), ("", 0))
        download.cancel.assert_called_once()
        download.save_as.assert_not_called()

    def test_asks_by_the_link_that_says_its_variation(self):
        """A page can list a file without one first: Booth would add nothing for it."""
        asked = []
        self.run_sync(Path(tempfile.mkdtemp()), asked, files=[{"name": "Old.zip", "url": "https://booth.pm/downloadables/5502"},
                                                              {"name": "Getaway.zip", "url": self.LINK}])
        self.assertEqual(asked, [self.LINK])

    def test_a_librarys_own_sync_asks_for_nothing_more(self):
        """A sync of your library (not Get the free ones) never asks Booth for the link of a file you have."""
        root, asked = Path(tempfile.mkdtemp()), []
        folder = root / "Booth" / "Dgabage Warehouse" / "Deluxe Getaway Emote"
        folder.mkdir(parents=True)
        (folder / "Getaway.zip").write_bytes(b"zip")
        self.run_sync(root, asked, library_=[{**FREE, "files": [{"name": "Getaway.zip", "url": self.LINK}], "gift": False}])
        self.assertEqual(asked, [])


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

    def test_one_downloaded_already_is_added_once_your_library_is_known(self):
        """Hoard downloaded free products without putting them in the Booth library (up to beta 7): they're taken
        again, to be added there, once Hoard has read that library; never when it can't tell what's in it."""
        row = {"store": "booth", "owned": False, "download": "a1", "price": {"amount": 0}}
        self.assertFalse(sets_api.free_to_get(row, True), "Booth's library not known")
        self.assertTrue(sets_api.free_to_get(row, True, listed=True))
        self.assertFalse(sets_api.free_to_get({**row, "owned": True}, True, listed=True), "yours there already")
        self.assertFalse(sets_api.free_to_get({**row, "price": {"amount": 500}}, True, listed=True), "not free")
        srv, _sid = started_server(self, [], [product("1", "Free hat", "¥ 0")])
        self.assertFalse(sets_api.booth_listed(srv), "never read")
        srv.lib.replace_store("booth", [library.item("booth", "3", name="Mine", creator="Kitsu")])
        self.assertTrue(sets_api.booth_listed(srv))
        srv.lib.clear_store("booth", "Signed out.")
        for _ in range(2):   # (a quick refresh reads the start of it: not known until it's read whole, saved or not)
            srv.lib.replace_store("booth", [library.item("booth", "3", name="Mine", creator="Kitsu")], keep_others=True)
            self.assertFalse(sets_api.booth_listed(srv), "only its start was read")
        self.assertTrue(library.Library.sanitize(srv.lib.data)["stores"]["booth"]["partial"], "kept, when it's opened again")
        srv.lib.replace_store("booth", [library.item("booth", "3", name="Mine", creator="Kitsu")])
        srv.lib.replace_store("booth", [library.item("booth", "3", name="Mine", creator="Kitsu")], keep_others=True)
        self.assertTrue(sets_api.booth_listed(srv), "read whole once: a quick refresh after it only adds")
        srv.cfg["booth"] = {**srv.cfg["booth"], "include_free": False}
        self.assertFalse(sets_api.booth_listed(srv), "free downloads left out of it in Settings")
        srv.cfg["booth"]["include_free"] = True
        srv.lib.clear_store("booth", "Signed out.")
        self.assertFalse(sets_api.booth_listed(srv), "signed out: forgotten, not empty")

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
    """jobs.py's "free": Booth asked to add those products, then read again, saying what it added, and what it didn't,
    truthfully."""

    def run_free(self, report: dict, refresh=None, listed=(), cfg: dict | None = None, whole=None) -> tuple[jobs.Jobs, list]:
        """_free over FREE (and one without an id), Booth's part ending with this report; refresh: what the quick
        refresh does, if not nothing; listed: the ids of what Booth's library has by then, and whole, once all of it is
        read. (The job, the calls made.)"""
        tmp = Path(tempfile.mkdtemp())
        job = jobs.Jobs(cfg or config.load_config(), library.Library(tmp / "library.json"))
        calls = []

        def download(stores, only, **kw):
            """Booth's part, ending with report."""
            calls.append(("ask", stores, kw.get("free")))
            job.state["report"] = {"new_assets": 0, "new_files": 0, "updated": 0, "skipped": 0, "failed": 0,
                                   "problems": [], "skipped_list": [], "stores_done": ["booth"], **report}

        def lists(ids):
            """Booth's library, with these in it."""
            job.lib.replace_store("booth", [library.item("booth", n, name=f"Free {n}", creator="Kitsu") for n in ids])

        def quick(stores):
            """The quick refresh of Booth."""
            calls.append(("quick refresh", stores))
            lists(listed)
            if refresh:
                refresh(job)

        def refresh_all(stores, skip_imported=False):
            """All of Booth's library, read: never one that was brought in from saved pages."""
            self.assertTrue(skip_imported)
            calls.append(("refresh", stores))
            lists(listed if whole is None else whole)
        with mock.patch.object(job, "_download", download), mock.patch.object(job, "_quick_refresh", quick), \
                mock.patch.object(job, "_refresh", refresh_all):
            job._free(["booth"], {"set": "s1", "products": [FREE, {"name": "no id"}]})
        return job, calls

    def test_says_what_it_added(self):
        job, calls = self.run_free({"asked": ["1"]}, listed=["1"])
        self.assertEqual(calls, [("ask", ["booth"], [FREE]), ("quick refresh", ["booth"])])
        self.assertEqual(job.state["message"], "Added 1 free product to your Booth library. Nothing was downloaded: "
                                               "download it from your library when you want it.")
        self.assertFalse(job.state.get("error") or job.state.get("partial"))
        self.assertNotIn("asked", job.state["report"], "for Hoard alone")
        self.assertEqual(jobs.describe_job("free", ["booth"]), "Get the free ones: Booth")
        job, _ = self.run_free({"asked": ["1", "2"], "failed": 1, "skipped": 1}, listed=["1", "2"])
        self.assertEqual(job.state["message"], "Added 2 free products to your Booth library. Nothing was downloaded: download "
                                               "the ones you want from your library. 1 left out (the log says why). "
                                               "1 couldn't be added (see the log).")
        self.assertTrue(job.state["partial"])

    def test_more_than_a_quick_refresh_looks_at(self):
        """All of Booth's library is read when its start hasn't got them, so they're all listed to choose from."""
        many = [str(n) for n in range(1, 101)]
        job, calls = self.run_free({"asked": many}, listed=many[:20], whole=many)
        self.assertEqual(calls[1:], [("quick refresh", ["booth"]), ("refresh", ["booth"])])
        self.assertIn("Added 100 free products to your Booth library.", job.state["message"])

    def test_says_what_booth_doesnt_list(self):
        """That they're in your Booth library is said only once Hoard has seen them there."""
        job, _ = self.run_free({"asked": ["1", "2", "3"]}, listed=["1", "9"])
        self.assertEqual(job.state["message"], "Asked Booth to add 3 free products to your library. 2 of them aren't there yet, "
                                               "as far as Hoard can see. Refresh Booth to look again.")
        self.assertTrue(job.state["partial"])
        job, _ = self.run_free({"asked": ["1"]})
        self.assertEqual(job.state["message"], "Asked Booth to add 1 free product to your library. It isn't there yet, as far "
                                               "as Hoard can see. Refresh Booth to look again.")
        off = config.load_config()   # (it can't tell: free downloads left out in Settings)
        off["booth"] = {**off["booth"], "include_free": False}
        job, calls = self.run_free({"asked": ["1", "2"]}, cfg=off)
        self.assertEqual(job.state["message"], "Asked Booth to add 2 free products to your library. Hoard doesn't list them, "
                                               "as Include free downloads is off for Booth in Settings.")
        self.assertNotIn(("refresh", ["booth"]), calls)

    def test_never_says_you_have_them_when_you_dont(self):
        # not signed in to Booth: nothing was added, and the library isn't read again for nothing
        job, calls = self.run_free({"stores_done": [], "skipped": 1,
                                    "skipped_list": ["Booth: not signed in, so skipped. Sign in from Stores to include it."]})
        self.assertEqual(calls, [("ask", ["booth"], [FREE])])
        self.assertEqual(job.state["message"], "Nothing was added: you're not signed in to Booth. Sign in to it "
                                               "(Stores, then Sign in), then try again.")
        self.assertTrue(job.state["error"])
        job, _ = self.run_free({"stores_done": [], "failed": 1, "problems": ["Booth: Booth isn't answering"]})
        self.assertEqual(job.state["message"], "Couldn't add them to your Booth library: Booth isn't answering")
        # Booth signing Hoard out part-way: those added by then are said, and listed
        job, calls = self.run_free({"stores_done": [], "failed": 1, "asked": ["1", "2"],
                                    "problems": ["Booth: Booth session expired - sign in to Booth again (Stores, then Sign in)"]}, listed=["1", "2"])
        self.assertEqual(job.state["message"], "Added 2 free products to your Booth library. Nothing was downloaded: download "
                                               "the ones you want from your library. Then it stopped before the rest: Booth "
                                               "session expired - sign in to Booth again (Stores, then Sign in)")
        self.assertTrue(job.state["partial"])
        self.assertIn(("quick refresh", ["booth"]), calls)
        # a page with no free files, and one that failed
        job, calls = self.run_free({"skipped": 1, "failed": 1})
        self.assertEqual(job.state["message"], "Nothing was added. 1 left out (the log says why). 1 couldn't be added (see the log).")
        self.assertTrue(job.state["partial"])
        self.assertEqual(len(calls), 1)

    def test_the_download_says_whether_booth_ran_through(self):
        # (what _free goes by: Booth's part done, signed in and reached, or not)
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
        job, _ = self.run_free({"asked": ["1", "2"]}, fails)
        self.assertEqual(job.state["message"], "Asked Booth to add 2 free products to your library. Booth isn't answering.")
        self.assertTrue(job.state["partial"])
        self.assertFalse(job.state.get("error"), "they were asked for: partly done, not failed")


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
            for words in ("Add these 2 free products to your Booth library?", "Free hat", "Free scarf", "Nothing is downloaded",
                          "download the ones you want from your library", "accept its creator's terms of use"):
                self.assertIn(words, text)
            self.assertNotIn("Paid hat", text)
            dialog.get_by_role("button", name="Cancel").click()
            page.wait_for_timeout(300)
            start.assert_not_called()
            page.locator("#setMore [data-setx=getfree]").first.click()
            dialog.wait_for()
            self.assertRegex(dialog.inner_text(), "Add Free (hat|scarf) to your Booth library[?]")
            # its answer waited for through Playwright, never time.sleep: the page's requests go through page.route's
            # check here, in Python, so one sent while this thread slept waited for it (CI's runners, slower, sent it
            # after the click had returned: the task was never asked for)
            with page.expect_response(lambda r: "/api/wishlists/free" in r.url) as answer:
                dialog.get_by_role("button", name="Add it").click()
            self.assertEqual(answer.value.status, 200)
            self.assertEqual(start.call_args.args[:2], ("free", ["booth"]))
            self.assertEqual(len(start.call_args.kwargs["local"]["products"]), 1, "that one alone")
            self.assertEqual(errors, [])
            browser.close()

    def test_add_on_booth(self):
        """A free product whose files you have, and which your Booth library doesn't list: Add on Booth, its button
        inside its tile, wide and narrow; it asks first, and starts the same task."""
        from playwright.sync_api import sync_playwright
        wished = [product("1", "Free hat", "¥ 0"), product("6", "Free scarf", "0 JPY")]
        srv, sid = started_server(self, [], wished)
        srv.lib.replace_store("booth", [library.item("booth", "9", name="Mine", creator="Kitsu")])
        view = srv.RequestHandlerClass._sets_view

        def downloaded(handler):
            """The sets, Free hat's files here."""
            shown = view(handler)
            for s in shown["sets"]:
                for row in s["items"]:
                    if row["name"] == "Free hat":
                        row["download"] = "a1"
            return shown
        with mock.patch.object(srv.RequestHandlerClass, "_sets_view", downloaded), \
                mock.patch.object(srv.jobs, "start", return_value="started") as start, sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route(lambda url: "pximg" in url, lambda route: route.abort())
            page.goto(srv.entry_url().replace("/#", f"/#store=Sets&set={sid}&"))
            add = page.locator("#setMore [data-setx=getfree]", has_text="Add on Booth")
            add.wait_for()
            self.assertEqual(add.count(), 1)
            self.assertIn("Free hat", page.locator("#setMore .slot.ext", has=page.locator("[data-setx=getfree]", has_text="Add on Booth")).inner_text())
            self.assertEqual(page.locator("#setView [data-setx=getfree]").inner_text(), "Get the free ones (2)")
            for width in (1400, 420):
                page.set_viewport_size({"width": width, "height": 900})
                page.wait_for_timeout(200)
                over = page.evaluate("""() => {
                  const over = [], box = e => e.getBoundingClientRect();
                  for (const tile of document.querySelectorAll('#setMore .slot.ext')) {
                    for (const b of tile.querySelectorAll('.ext-row > *'))
                      if (box(b).left < box(tile).left - 1 || box(b).right > box(tile).right + 1) over.push(b.className);
                    // (Downloaded, its text's own width, ran under the 18+ beside it)
                    const what = tile.querySelector('.ext-what'), text = document.createRange();
                    text.selectNodeContents(what.firstChild);   // (not the words for screen readers after it)
                    for (const b of tile.querySelectorAll('.ext-row > button'))
                      if (box(text).left < box(b).right && box(b).left < box(text).right && box(text).top < box(b).bottom && box(b).top < box(text).bottom)
                        over.push('under ' + b.className);
                  }
                  return over;
                }""")
                self.assertEqual(over, [], width)
            page.set_viewport_size({"width": 1400, "height": 900})
            add.click()
            dialog = page.locator("#askDialog")
            dialog.wait_for()
            text = " ".join(dialog.inner_text().split())
            self.assertIn("Add Free hat to your Booth library?", text)
            self.assertIn("Nothing is downloaded", text)
            with page.expect_response(lambda r: "/api/wishlists/free" in r.url) as answer:
                dialog.get_by_role("button", name="Add it").click()
            self.assertEqual(answer.value.status, 200)
            self.assertEqual([p["name"] for p in start.call_args.kwargs["local"]["products"]], ["Free hat"])
            self.assertEqual(errors, [])
            browser.close()
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
