"""Issue #474: a store that stops answering partway through a sync is stopped once, with one line that says so,
instead of being tried product after product (a 5.2.0 sync spent hours on Jinxxy's ERR_NAME_NOT_RESOLVED, one
inventory item at a time). The other stores still sync, and what came before it stopped is kept."""
from __future__ import annotations

import tempfile
import types
import unittest
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, downloader

GONE = "goto: net::ERR_NAME_NOT_RESOLVED at https://booth.pm/downloadables/1"


class InARow(IsolatedTestCase):
    """Report.network_trouble: when it looks, and what makes it start counting again."""

    def test_looks_after_three_in_a_row_and_stops_when_the_store_is_gone(self):
        looked = []
        report = downloader.Report()
        with mock.patch.object(downloader, "reachable", lambda store, timeout=5.0: looked.append(store) or False):
            report.failed_product("booth", "Rusk", "Booth: Rusk - " + GONE, GONE)
            report.failed_product("booth", "Mochi", "Booth: Mochi - " + GONE, GONE)
            self.assertEqual(looked, [], "two in a row: not yet")
            with self.assertRaises(downloader.StoreUnreachable) as said:
                report.failed_product("booth", "Tail", "Booth: Tail - " + GONE, GONE)
        self.assertEqual((said.exception.store, said.exception.failed), ("booth", 3))
        self.assertEqual(looked, ["booth"])
        self.assertEqual(len(report.failed), 3, "each product's own line is kept, for what went wrong with it")
        self.assertIn(downloader.tag_key("booth", "Tail"), report.failed_keys)

    def test_a_store_that_answers_goes_on(self):
        report = downloader.Report()
        with mock.patch.object(downloader, "reachable", lambda store, timeout=5.0: True):
            for n in range(7):   # (one file of each won't come, but booth.pm is there)
                report.failed_product("booth", f"P{n}", GONE, GONE)
        self.assertEqual(len(report.failed), 7)

    def test_a_file_that_came_or_another_failure_starts_the_count_again(self):
        report = downloader.Report()
        with mock.patch.object(downloader, "reachable", lambda store, timeout=5.0: False):
            for between in (lambda: report.saved("booth", "Got", "a.zip"),
                            lambda: report.failed_product("booth", "Big", "Booth: Big - 404", "404 Not Found")):
                report.failed_product("booth", "A", GONE, GONE)
                report.failed_product("booth", "B", GONE, GONE)
                between()
            report.failed_product("booth", "C", GONE, GONE)
            report.failed_product("gumroad", "D", GONE, GONE)   # (another store's count is its own)
            report.failed_product("booth", "E", GONE, GONE)
            with self.assertRaises(downloader.StoreUnreachable):
                report.failed_product("booth", "F", GONE, GONE)


class TheSync(IsolatedTestCase):
    """cmd_sync: the store stopped, said once and first; the next store synced; what came kept."""

    def test_the_store_is_stopped_and_the_next_one_syncs(self):
        tried, there = [], {"booth": True}
        products = [f"Product {n}" for n in range(40)]

        def booth(cfg, root, args, report):
            report.saved("booth", "Came first", "first.zip")
            there["booth"] = False   # (booth.pm stops answering here)
            for name in products:
                tried.append(name)
                try:
                    raise RuntimeError(GONE)
                except RuntimeError as e:
                    report.failed_product("booth", name, f"Booth: {name} - {e}", str(e))

        def gumroad(cfg, root, args, report):
            report.saved("gumroad", "Hat", "hat.zip")

        cfg = {**config.load_config(), "root": tempfile.mkdtemp()}
        with mock.patch.multiple(downloader, reachable=lambda store, timeout=5.0: there.get(store, True),
                                 build_catalog=lambda cfg, root: None, sync_booth=booth, sync_gumroad=gumroad):
            report = downloader.cmd_sync(cfg, types.SimpleNamespace(store=["booth", "gumroad"], dry_run=False, only=None,
                                                                     headed=False))
        self.assertEqual(len(tried), downloader.UNREACHABLE_AFTER, "not tried product after product")
        self.assertIn("Booth: couldn't reach booth.pm partway through", report.failed[0])
        self.assertIn("the next sync tries the rest again", report.failed[0])
        self.assertEqual(sum("couldn't reach" in line for line in report.failed), 1, "said once")
        self.assertEqual(len(report.failed), 1 + downloader.UNREACHABLE_AFTER)
        self.assertEqual(report.stores_done, ["gumroad"], "Booth wasn't read to the end")
        self.assertIn((downloader.tag_key("booth", "Came first"), "first.zip"), report.got_files, "what came is kept")
        self.assertIn((downloader.tag_key("gumroad", "Hat"), "hat.zip"), report.got_files)

    def test_itch_io_is_stopped_through_its_own_handler(self):
        """itch.io's sync catches each project's failure: the stop goes through it, never taken as one more."""
        from hoard.stores import itch
        projects = [{"id": n, "title": f"Game {n}", "creator": "Kit"} for n in range(10)]
        tried = []

        def project(sess, k, g, name, creator, man, store_dir, icfg, args, report):
            tried.append(name)
            report.failed_product("itch", name, f"itch.io: {name} - {GONE}", GONE)

        cfg = {**config.load_config(), "root": tempfile.mkdtemp()}
        sess = types.SimpleNamespace(headers={}, close=lambda: None)
        fake = types.SimpleNamespace(session=lambda key: sess, owned_keys=lambda sess, delay: projects, game_of=lambda k: k)
        with mock.patch.multiple(downloader, reachable=lambda store, timeout=5.0: False, _itch_project=project,
                                 itch=fake, removed_product=lambda *a, **k: False, pause=lambda d: None), \
                mock.patch.object(downloader.vault, "load_key", lambda cfg, store: "key"):
            with self.assertRaises(downloader.StoreUnreachable):
                itch.dl_sync_itch(cfg, downloader.Path(cfg["root"]), types.SimpleNamespace(dry_run=False, only=None), downloader.Report())
        self.assertEqual(len(tried), downloader.UNREACHABLE_AFTER)


if __name__ == "__main__":
    unittest.main()
