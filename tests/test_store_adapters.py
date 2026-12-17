"""The store contract, account-free health reports, and each store's saved page recordings."""
from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests.isolation import IsolatedTestCase
from tests.test_packages import BROWSER
from hoard import config, downloader, library, storage
from hoard.stores.base import RetiredStore
from hoard.common import Cancelled, NotLoggedIn
from hoard.paths import data_dir
from hoard.stores import adapters, health
from hoard.stores.base import UnsupportedOperation

RECORDINGS = Path(__file__).parent / "data" / "stores"


class Contract(IsolatedTestCase):
    def setUp(self):
        storage.remove(data_dir() / "store-health.json", missing_ok=True)

    def test_every_store_declares_operations_and_has_recordings(self):
        self.assertEqual(set(adapters()), set(library.STORES))
        for key, adapter in adapters().items():
            self.assertTrue((RECORDINGS / key / "library.html").is_file(), key)
            self.assertTrue((RECORDINGS / key / "expected.json").is_file(), key)
            self.assertEqual(adapter.downloads, key in library.DOWNLOADABLE)
            if adapter.wishlists:
                self.assertTrue(list((RECORDINGS / key).glob("wishlist*.html")), key)
        self.assertEqual(adapters()["jinxxy"].limits({})["requests_per_minute"], 120)
        self.assertFalse(adapters()["payhip"].capabilities["download_file"])
        with self.assertRaises(UnsupportedOperation):
            adapters()["payhip"].list_files({}, None, SimpleNamespace(), downloader.Report())

    def test_store_policies_preserve_file_selection_and_login_behavior(self):
        self.assertEqual(adapters()["jinxxy"].direct_link({"url": "product", "download_url": "other"}), "product")
        self.assertEqual(adapters()["booth"].direct_link({"url": "product", "download_url": "download"}), "download")
        for store in ("jinxxy", "payhip"):
            self.assertEqual(downloader.chosen_name(store, "file-key", {"label": "", "path": "asset.zip"}), "file-key")
        self.assertEqual(downloader.chosen_name("gumroad", "page-image:cover", {"path": "Cover.jpg"}), "Cover")
        self.assertEqual(downloader.chosen_name("booth", "file-key", {"label": "", "path": "asset.zip"}), "asset.zip")
        with mock.patch.object(library, "payhip_shops", return_value=["https://shop.example"]):
            self.assertEqual(library.sign_in_urls({}, "payhip"), [library.STORES["payhip"]["login"], "https://shop.example/b-account"])
        self.assertEqual(adapters()["booth"].library_state({"found_shops": ["private"]}), {})
        self.assertEqual(adapters()["booth"].saved_data("no scripts"), {})

    def test_gumroad_keeps_distinct_product_ids_with_identical_titles(self):
        cards = [{"product": {"id": str(n), "name": "Same Hoodie", "creator": {"name": "Kitsu"}},
                  "purchase": {"id": f"purchase-{n}", "download_url": f"https://gumroad.com/d/{n}"}} for n in (1, 2)]
        with mock.patch.object(library, "gumroad_cards", return_value=[*cards, cards[0]]):
            items = library.fetch_gumroad(None, {"gumroad": {}}, lambda message: None)
        self.assertEqual([i["id"] for i in items], ["purchase-1", "purchase-2"])

    def test_modes_preserve_selected_files_and_never_download_during_a_check(self):
        args = SimpleNamespace(keys={"booth:rusk"}, files={"booth:rusk": {"chosen": {"a.zip"}}}, dry_run=False)
        seen = []
        with mock.patch.object(downloader, "sync_booth", lambda cfg, root, options, report: seen.append(options)):
            for method in ("list_files", "check_updates", "download_file"):
                getattr(adapters()["booth"], method)({}, None, args, downloader.Report())
        self.assertEqual([(o.dry_run, o.listing) for o in seen], [(True, True), (True, False), (False, False)])
        self.assertTrue(all(o.files is args.files and o.keys is args.keys for o in seen))
        self.assertFalse(hasattr(args, "listing"), "the caller's selection is not changed")

    def test_health_retains_last_success_but_never_exception_details(self):
        adapter = adapters()["booth"]
        with mock.patch.object(library, "fetch_booth", return_value=[{"id": "sample"}]):
            adapter.read_library(None, {}, lambda message: None)
        success = health.snapshot()["booth"]["operations"]["library"]["last_success"]
        private = "customer@example.com https://booth.pm/private?token=SECRET"
        with mock.patch.object(library, "fetch_booth", side_effect=NotLoggedIn(private)):
            with self.assertRaises(NotLoggedIn):
                adapter.read_library(None, {}, lambda message: None)
        state = health.snapshot()["booth"]["operations"]["library"]
        self.assertEqual((state["last_success"], state["problem"]), (success, "signin"))
        self.assertIn("issues/new?", state["report_url"])
        raw = json.dumps(storage.read_document(data_dir() / "store-health.json")) + json.dumps(state)
        for secret in ("customer", "SECRET", "private?", "token="):
            self.assertNotIn(secret, raw)

    def test_a_report_says_what_kind_of_error_and_asks_for_the_support_report(self):
        """Issue #542: a Payhip report said only "layout". It now names the error's kind (its class and the browser's
        own code), never its message, and asks for the support report Create report makes."""
        from urllib.parse import parse_qs, urlsplit
        from hoard.browser import PageLoadError

        class TimeoutError(Exception):   # (as Playwright names its own)
            pass
        private = "Timeout 30000ms exceeded at https://shop.example/b-account?code=SECRET for customer@example.com"
        with mock.patch.object(library, "fetch_payhip", side_effect=TimeoutError(private)):
            with self.assertRaises(TimeoutError):
                adapters()["payhip"].read_library(None, {}, lambda message: None)
        state = health.snapshot()["payhip"]["operations"]["library"]
        self.assertEqual((state["problem"], state["detail"]), ("layout", "TimeoutError"))
        body = parse_qs(urlsplit(state["report_url"]).query)["body"][0]
        self.assertIn("Failure: layout\nError: TimeoutError\n", body)
        self.assertIn("Create report", body)
        raw = json.dumps(storage.read_document(data_dir() / "store-health.json")) + json.dumps(state)
        for secret in ("customer", "SECRET", "shop.example", "30000"):
            self.assertNotIn(secret, raw)

        # a page that didn't load: the browser's own code is kept, its addresses never are
        hops = [(302, "https://shop.example/b-account"), (302, "https://payhip.com/global-identity?r=SECRET")]
        failed = PageLoadError("shop.example: ERR_TOO_MANY_REDIRECTS after shop.example", "net::ERR_TOO_MANY_REDIRECTS", hops)
        with mock.patch.object(library, "fetch_payhip", side_effect=failed):
            with self.assertRaises(PageLoadError):
                adapters()["payhip"].read_library(None, {}, lambda message: None)
        self.assertEqual(health.snapshot()["payhip"]["operations"]["library"]["detail"],
                         "PageLoadError ERR_TOO_MANY_REDIRECTS")
        # a code that's anything else (an address, words) isn't kept
        with mock.patch.object(library, "fetch_payhip", side_effect=PageLoadError("x", "https://shop.example/SECRET")):
            with self.assertRaises(PageLoadError):
                adapters()["payhip"].read_library(None, {}, lambda message: None)
        self.assertEqual(health.snapshot()["payhip"]["operations"]["library"]["detail"], "PageLoadError")

        # Payhip's sign-in check going round in a loop is a sign-in to do, not a page Hoard couldn't read
        loop = library.PayhipSignInLoop(library.PAYHIP_SIGN_IN_LOOP, "ERR_TOO_MANY_REDIRECTS", hops)
        with mock.patch.object(library, "fetch_payhip", side_effect=loop):
            with self.assertRaises(library.PayhipSignInLoop):
                adapters()["payhip"].read_library(None, {}, lambda message: None)
        state = health.snapshot()["payhip"]["operations"]["library"]
        self.assertEqual((state["problem"], state["detail"]), ("signin", "PayhipSignInLoop ERR_TOO_MANY_REDIRECTS"))

        # a success says no kind; and a kind edited into store-health.json is shown only while it's plain names
        with mock.patch.object(library, "fetch_payhip", return_value=[]):
            adapters()["payhip"].read_library(None, {}, lambda message: None)
        self.assertEqual(health.snapshot()["payhip"]["operations"]["library"]["detail"], "")
        for edited, shown in (("TimeoutError", "TimeoutError"), ("customer@example.com", ""), ("a b c", ""),
                              (["TimeoutError"], ""), ("Timeout\nError", "")):
            storage.write_document(data_dir() / "store-health.json", json.dumps(
                {"payhip": {"library": {"last_attempt": "", "last_success": "", "problem": "layout", "detail": edited}}}))
            state = health.snapshot()["payhip"]["operations"]["library"]
            self.assertEqual(state["detail"], shown, edited)
            self.assertEqual("Error: " in parse_qs(urlsplit(state["report_url"]).query)["body"][0], bool(shown), edited)

    def test_stop_is_not_recorded_as_store_failure(self):
        with mock.patch.object(library, "fetch_booth", side_effect=Cancelled):
            with self.assertRaises(Cancelled):
                adapters()["booth"].read_library(None, {}, lambda message: None)
        self.assertEqual(health.snapshot()["booth"]["operations"], {})

    def test_partial_download_does_not_claim_success(self):
        def failed(cfg, root, args, report):
            report.failed.append("private filename")
        with mock.patch.object(downloader, "sync_booth", failed):
            adapters()["booth"].transfer({}, None, SimpleNamespace(dry_run=False), downloader.Report())
        state = health.snapshot()["booth"]["operations"]["download_file"]
        self.assertEqual((state["last_success"], state["problem"]), ("", "partial"))

    def test_an_empty_replacement_does_not_claim_a_successful_read(self):
        with mock.patch.object(library, "fetch_booth", return_value=[]):
            adapters()["booth"].read_library(None, {"_previous_count": 3}, lambda message: None)
        state = health.snapshot()["booth"]["operations"]["library"]
        self.assertEqual((state["last_success"], state["problem"]), ("", "empty"))

    def test_a_damaged_record_is_no_record(self):
        """store-health.json edited, or cut short by a crash: read as no record, so the Library still opens (its
        /api/library carries the record) and a store's next read keeps a new one."""
        path = data_dir() / "store-health.json"
        for damaged in ("[]", '{"booth": []}', '{"booth": {"library": "x"}}', '{"booth": {"library": {"last_success": [1]}}}',
                        '{"booth": {"libr'):
            with self.subTest(damaged=damaged):
                if storage.managed(path):
                    try:
                        json.loads(damaged)
                    except ValueError:
                        before = storage.read_document(path)
                        with self.assertRaises(ValueError):
                            storage.write_document(path, damaged)
                        self.assertEqual(storage.read_document(path), before, "SQLite rejects malformed writes atomically")
                        continue
                storage.write_document(path, damaged)
                self.assertEqual(health.snapshot()["booth"]["operations"].get("library", {}).get("last_success", ""), "")
                with mock.patch.object(library, "fetch_booth", return_value=[{"id": "sample"}]):
                    adapters()["booth"].read_library(None, {}, lambda message: None)
                self.assertTrue(health.snapshot()["booth"]["operations"]["library"]["last_success"])

    def test_a_note_that_cant_be_kept_never_costs_the_read(self):
        """The record is only a note: when it can't be written (a full disk, say), the read keeps its result, and a
        failed read its own error."""
        with mock.patch.object(health, "record", side_effect=OSError("No space left on device")):
            with mock.patch.object(library, "fetch_booth", return_value=[{"id": "sample"}]):
                self.assertEqual(adapters()["booth"].read_library(None, {}, lambda message: None), [{"id": "sample"}])
            with mock.patch.object(library, "fetch_booth", side_effect=NotLoggedIn("sign in")):
                with self.assertRaises(NotLoggedIn):
                    adapters()["booth"].read_library(None, {}, lambda message: None)


def run_page_function(page: str, name: str, cases: list) -> list:
    """Run one of a page's own functions (top-level in hoard/web/<page>, written `function name(...) {...}`) on each
    case's arguments in Node, with tr() filling in {0} and ago() saying the time as it is, and give back what each
    returned. Skips when Node.js isn't installed."""
    import re
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        raise unittest.SkipTest("needs Node.js")
    js = (Path(__file__).resolve().parent.parent / "hoard" / "web" / page).read_text("utf-8")
    fn = re.search(r"^function " + name + r"\(.*?^}\n", js, re.S | re.M).group(0)
    script = ("const tr = (s, ...v) => s.replace(/\\{(\\d)\\}/g, (_, n) => v[n]);\nconst ago = iso => `ago(${iso})`;\n"
              "const sizeText = n => `${n} B`;\n" + fn + "\nconst cases = " + json.dumps(cases) +
              f";\nprocess.stdout.write(JSON.stringify(cases.map(c => {name}(...c))));")
    return json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)


class WhatStoresSays(IsolatedTestCase):
    """Stores and Downloads say one thing about a read or a check, not two that disagree (a tester saw "refreshed 34
    minutes ago" beside "No successful read recorded yet.", and "Asset updates 0" beside "Not checked yet")."""

    def test_a_stores_read_note_agrees_with_its_row(self):
        fine = {"operations": {"library": {"last_success": "2026-12-16T10:00:00+00:00", "problem": ""}}}
        failed = {"operations": {"library": {"last_success": "2026-12-16T10:00:00+00:00", "problem": "layout"}}}
        never = {"operations": {"library": {"last_success": "", "problem": "network"}}}
        refreshed = {"updated": "2026-12-17T09:00:00+00:00", "source": "refresh"}
        imported = {"updated": "2026-12-17T09:00:00+00:00", "source": "import"}
        got = run_page_function("library.js", "storeReadNote", [
            [refreshed, {}],                           # read before store health was kept: the row says it all
            [refreshed, fine],                         # all well: the row says when, so nothing more
            [{}, {}],                                  # never read: the row says "Not refreshed yet"
            [refreshed, never],                        # a failure now: the library's own read counts
            [{"updated": "2026-12-15T09:00:00+00:00", "source": "refresh"}, failed],   # the later of the two
            [imported, never],                         # an import isn't a read
        ])
        self.assertEqual(got, ["", "", "", "Last read successfully: ago(2026-12-17T09:00:00+00:00)",
                               "Last read successfully: ago(2026-12-16T10:00:00+00:00)",
                               "No successful read recorded yet."])

    def test_asset_updates_has_no_count_until_updates_are_checked(self):
        got = run_page_function("downloads.js", "viewCount", [
            ["updates", 0, False, 0], ["updates", 0, True, 0], ["updates", 3, True, 0], ["downloads", 5, False, 0],
            ["space", 9, False, 2048]])
        self.assertEqual(got, ["", 0, 3, 5, "2048 B"])


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium")
class Recordings(IsolatedTestCase):
    def test_each_library_recording_still_reads(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                for key, adapter in adapters().items():
                    with self.subTest(store=key):
                        folder = RECORDINGS / key
                        expected = json.loads((folder / "expected.json").read_text())
                        html = (folder / "library.html").read_text()
                        cfg = copy.deepcopy(config.DEFAULT_CONFIG)
                        if not adapter.online:   # (a store Hoard no longer reaches: its recording isn't read, 5.2.1)
                            with self.assertRaises(RetiredStore):
                                adapter.read_saved(None, cfg, {"base": expected["url"], **expected})
                            continue
                        if key == "gumroad":
                            # Gumroad returns this HTML to its request API; no live account is needed.
                            response = SimpleNamespace(url=expected["url"], ok=True, text=lambda: html)
                            ctx = SimpleNamespace(request=SimpleNamespace(get=lambda *a, **kw: response))
                            cfg["gumroad"]["include_archived"] = False
                            items = adapter.read_library(ctx, cfg, lambda message: None)
                        else:
                            page = library.offline_page(browser)
                            try:
                                page.route(lambda url: url == expected["url"],
                                           lambda route: route.fulfill(content_type="text/html", body=html))
                                page.goto(expected["url"])
                                items = adapter.read_saved(page, cfg, {"base": expected["url"], **expected})
                            finally:
                                page.context.close()
                        self.assertEqual([item["id"] for item in items], expected["ids"])
                        self.assertTrue(all(item["name"] and item["creator"] for item in items))
            finally:
                browser.close()
