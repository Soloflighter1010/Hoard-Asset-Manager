"""Hoard 5.2.1: a store that doesn't allow apps to reach its customers' accounts is retired (hoard/stores/policy.py),
and nothing in Hoard reaches it: not its adapter, the job runner, the API or the command line, a task left waiting from
before, the routine check, a link, a picture or a public page, nor any connection Hoard or its store browser makes.
What Hoard has of it stays. Jinxxy is the one retired (December 2026)."""
from __future__ import annotations

import http.client
import json
import socket
import tempfile
import threading
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import browser, cli, config, jobs, library, net, safety, server, sets, storage, wishlists
from hoard.paths import data_dir
from hoard.safety import ACCESS_HEADER
from hoard.scheduler import Scheduler
from hoard.stores import adapters, policy
from hoard.stores.base import RetiredStore


def never(*args, **kwargs):
    """Stands in for anything that would reach the network: a test fails if it's called."""
    raise AssertionError(f"reached the network: {args!r}")


class ThePolicy(IsolatedTestCase):
    def test_jinxxy_is_retired_and_the_others_arent(self):
        self.assertFalse(policy.online("jinxxy"))
        self.assertFalse(policy.online("Jinxxy"))
        for store in ("booth", "gumroad", "payhip", "itch", "local"):
            self.assertTrue(policy.online(store), store)
        self.assertIn("Jinxxy doesn't allow apps", policy.why("jinxxy"))
        self.assertEqual(policy.why("booth"), "")
        self.assertEqual(policy.online_stores(["booth", "jinxxy", "all"]), ["booth", "all"])

    def test_its_hosts_and_only_its_hosts(self):
        for host in ("jinxxy.com", "www.jinxxy.com", "api.jinxxy.com", "cdn.jinxxy.com", "jinxxy-c.jinxxy-cdn.com",
                     "JINXXY.COM.", "jinxxy.com:443"):
            self.assertEqual(policy.retired_host(host), "jinxxy", host)
        for host in ("notjinxxy.com", "jinxxy.com.evil.example", "booth.pm", "jinxxy", "", "[::1]"):
            self.assertEqual(policy.retired_host(host), "", host)
        self.assertEqual(policy.retired_url("https://jinxxy.com/kitsu/Tail"), "jinxxy")
        self.assertEqual(policy.retired_url("https://jinxxy-c.jinxxy-cdn.com/a/1.png"), "jinxxy")
        self.assertEqual(policy.retired_url("https://[broken"), "")
        self.assertEqual(policy.retired_url(None), "")


class TheAdapter(IsolatedTestCase):
    def test_every_operation_is_refused_before_anything_is_opened(self):
        """Library, quick refresh, wishlists, saved pages, sign-in pages, and the file engine's download, check and
        list: each refused, saying why, before the store's own code runs."""
        jx = adapters()["jinxxy"]
        self.assertFalse(jx.online)
        self.assertEqual(set(jx.capabilities.values()), {False})
        args = mock.Mock(dry_run=False, listing=False)
        with mock.patch.object(library, "fetch_jinxxy", never), mock.patch.object(wishlists, "read_jinxxy", never):
            for name, run in (("library", lambda: jx.read_library(None, {}, print)),
                              ("quick", lambda: jx.read_library(None, {}, print, quick=True)),
                              ("wishlists", lambda: jx.read_wishlists(None, {}, print)),
                              ("saved library page", lambda: jx.read_saved(None, {}, {})),
                              ("saved wishlist", lambda: jx.saved_wishlist(None, "jinxxy-likes", "", "", "")),
                              ("sign-in pages", lambda: jx.login_pages(config.load_config())),
                              ("download", lambda: jx.download_file({}, Path("."), args, None)),
                              ("check", lambda: jx.check_updates({}, Path("."), args, None)),
                              ("list", lambda: jx.list_files({}, Path("."), args, None))):
                with self.subTest(name), self.assertRaises(RetiredStore) as said:
                    run()
                self.assertIn("Jinxxy doesn't allow apps", str(said.exception))
        self.assertTrue(adapters()["booth"].online, "the others as before")
        self.assertTrue(adapters()["booth"].capabilities["download_file"])


class TheNetwork(IsolatedTestCase):
    def test_no_connection_to_its_hosts_is_ever_made(self):
        """Every https connection Hoard makes goes through safety's public connection: a retired store's host is
        refused before it's even looked up."""
        with mock.patch.object(socket, "getaddrinfo", never), mock.patch.object(socket, "socket", never):
            for host in ("jinxxy.com", "www.jinxxy.com", "jinxxy-c.jinxxy-cdn.com"):
                with self.subTest(host), self.assertRaises(OSError) as said:
                    safety._connect_public(host, 443, 5)
                self.assertIn("Hoard doesn't connect to", str(said.exception))
            # (the public fetcher for pictures and pages: nothing, never a connection)
            self.assertIsNone(safety.fetch_public("https://jinxxy-c.jinxxy-cdn.com/a/1.png", {}, 1000))

    def test_reachable_never_tries_it(self):
        with mock.patch.object(socket, "create_connection", never):
            self.assertFalse(net.reachable("jinxxy"))

    def test_its_pictures_and_pages_arent_fetched(self):
        """A Jinxxy picture is only ever read from disk (saved before, it still shows); its public page isn't read."""
        url = "https://jinxxy-c.jinxxy-cdn.com/a/1.png"
        with mock.patch.object(library, "fetch_public", never):
            self.assertIsNone(library.fetch_picture(url, "https://jinxxy.com/"))
            import hashlib
            library.THUMB_DIR.mkdir(parents=True, exist_ok=True)
            saved = library.THUMB_DIR / (hashlib.sha1(url.encode(), usedforsecurity=False).hexdigest() + ".png")
            saved.write_bytes(b"\x89PNG\r\n\x1a\nsaved")
            self.addCleanup(saved.unlink, True)
            self.assertEqual(library.fetch_picture(url, "https://jinxxy.com/"), (b"\x89PNG\r\n\x1a\nsaved", "image/png"))
        with mock.patch.object(wishlists, "PublicPages", never):
            self.assertIsNone(wishlists.read_store_page("https://jinxxy.com/kitsu/Tail", ("jinxxy.com",)))
        with self.assertRaisesRegex(wishlists.LinkError, "no longer reads Jinxxy's pages"):
            wishlists.from_product_page("https://jinxxy.com/kitsu/Tail", never)

    def test_the_store_browser_cant_look_its_hosts_up(self):
        """Every store browser Hoard starts (driven, or a plain sign-in window) is told its hosts don't exist, so no
        page, nor anything a page loads, reaches them; and none is ever opened for the store itself."""
        self.assertIn("MAP jinxxy.com ~NOTFOUND", browser.HOST_RULES)
        self.assertIn("MAP *.jinxxy-cdn.com ~NOTFOUND", browser.HOST_RULES)
        started = {}

        class Chromium:
            def launch_persistent_context(self, **kwargs):
                started.update(kwargs)
                raise RuntimeError("stop here")
        p = mock.Mock(chromium=Chromium())
        with self.assertRaises(RuntimeError):
            browser._launch(p, {**config.load_config(), "allow_unprotected_signins": True}, Path(tempfile.mkdtemp()), headless=True)
        self.assertIn(browser.HOST_RULES, started["args"])
        with mock.patch.object(browser, "_launch", never), self.assertRaises(policy.Retired):
            browser.launch_context(p, config.load_config(), True, "jinxxy")
        with self.assertRaises(policy.Retired):
            browser.SignInWindow(p, config.load_config(), "jinxxy", ["https://jinxxy.com/"], popen=never)

    def test_its_saved_sign_in_is_deleted_here_and_the_store_never_asked(self):
        cfg = config.load_config()
        profile = browser.profile_dir(cfg, "jinxxy")
        (profile / "Default").mkdir(parents=True, exist_ok=True)
        (profile / "Default" / "Cookies").write_bytes(b"cookies")
        booth = browser.profile_dir(cfg, "booth")
        booth.mkdir(parents=True, exist_ok=True)
        with mock.patch.object(browser, "_launch", never), mock.patch.object(browser, "_end_store_session", never):
            self.assertEqual(browser.forget_retired_signins(cfg), ["jinxxy"])
            self.assertEqual(browser.forget_retired_signins(cfg), [], "once")
        self.assertFalse(profile.exists())
        self.assertTrue(booth.exists(), "the other stores' stay")
        with mock.patch.object(browser, "_launch", never):
            self.assertFalse(browser._end_store_session(None, cfg, profile, "jinxxy"))


    def test_its_list_stays_when_hoard_starts_again(self):
        """5.2.1: the first start deleted Jinxxy's sign-in, and the next start took that for a sign-out (issue #31's
        check, jobs.forget_deleted_signins) and removed every Jinxxy product from the library. As server.py starts,
        start after start: the check, then deleting the sign-in. The list stays; another store's goes as before."""
        cfg = config.load_config()
        lib = library.Library(data_dir() / "library.json")
        lib.replace_store("jinxxy", [library.item("jinxxy", "2", name="Hat")])
        lib.replace_store("booth", [library.item("booth", "3", name="Coat")])
        lib.replace_store("gumroad", [library.item("gumroad", "4", name="Suit")])
        for store in ("jinxxy", "booth", "gumroad"):
            browser.profile_dir(cfg, store).mkdir(parents=True, exist_ok=True)
        for start in range(3):
            with self.subTest(start=start):
                self.assertEqual(jobs.forget_deleted_signins(cfg, lib), [])
                with mock.patch.object(browser, "_launch", never), mock.patch.object(browser, "_end_store_session", never):
                    browser.forget_retired_signins(cfg)
                self.assertFalse(browser.profile_dir(cfg, "jinxxy").exists())
                self.assertEqual(sorted(i["name"] for i in library.Library(lib.path).data["items"]), ["Coat", "Hat", "Suit"])
        browser._remove_signin(browser.profile_dir(cfg, "gumroad"))   # (deleted by hand: a sign-out, issue #31)
        self.assertEqual(jobs.forget_deleted_signins(cfg, lib), ["gumroad"])
        self.assertEqual(sorted(i["name"] for i in library.Library(lib.path).data["items"]), ["Coat", "Hat"])

    def test_a_sign_in_held_by_another_hoard_program_is_left_for_next_time(self):
        cfg = config.load_config()
        profile = browser.profile_dir(cfg, "jinxxy")
        profile.mkdir(parents=True, exist_ok=True)
        held = browser.ProfileLock(profile)
        held.acquire()
        try:
            with mock.patch.object(browser, "_launch", never):
                self.assertEqual(browser.forget_retired_signins(cfg), [])
            self.assertTrue(profile.exists(), "not deleted from under the program that has it")
        finally:
            held.release()
        self.assertEqual(browser.forget_retired_signins(cfg), ["jinxxy"])

    def test_signing_out_of_another_store_deletes_a_leftover_sign_in_holding_its_cookies(self):
        cfg = config.load_config()
        jinxxy, booth = browser.profile_dir(cfg, "jinxxy"), browser.profile_dir(cfg, "booth")
        for d in (jinxxy, booth):
            d.mkdir(parents=True, exist_ok=True)
        hosts = lambda d: {".booth.pm"} if d == jinxxy else set()   # noqa: E731  (Booth's cookies in Jinxxy's folder)
        with mock.patch.object(browser, "_cookie_hosts", hosts), mock.patch.object(browser, "_cookie_rows", lambda *a: [(0,)]), \
                mock.patch.object(browser, "_launch", never), mock.patch.object(browser, "_end_store_session", lambda *a: None):
            said = browser.sign_out(None, cfg, "booth", online=False)
        self.assertIn("Booth: deleted the saved sign-in", said)
        self.assertFalse(booth.exists())
        self.assertFalse(jinxxy.exists(), "deleted, never opened")


class TheJobs(IsolatedTestCase):
    def jobs(self, persistent=False):
        cfg = config.load_config()
        lib = library.Library(self.test_home / "library.json")
        scheduler = Scheduler(path=self.test_home / "schedule.json") if persistent else None
        if scheduler:
            self.addCleanup(scheduler.close)
        return jobs.Jobs(cfg, lib, scheduler=scheduler), scheduler

    def test_an_online_task_for_it_alone_isnt_started_and_others_leave_it_out(self):
        runner, _ = self.jobs()
        started = []
        with mock.patch.object(runner, "_launch", lambda spec: started.append(spec) or runner.busy.release()):
            for task in sorted(jobs.ONLINE_TASKS):
                with self.subTest(task):
                    self.assertIsNone(runner.start(task, ["jinxxy"]))
            self.assertEqual(started, [])
            self.assertEqual(runner.start("download", ["booth", "jinxxy"]), "started")
        self.assertEqual(started[0]["stores"], ["booth"])

    def test_one_waiting_from_before_isnt_started_again(self):
        storage.remove(data_dir() / "job-queue.json", missing_ok=True)
        self.addCleanup(storage.remove, data_dir() / "job-queue.json", missing_ok=True)
        storage.write_document(data_dir() / "job-queue.json", json.dumps({"main": [
            {"task": "download", "stores": ["jinxxy"], "only": "Tail"},
            {"task": "refresh", "stores": ["booth", "jinxxy"]},
            {"task": "check-updates", "stores": ["jinxxy"]}]}))
        runner, _ = self.jobs(persistent=True)
        self.assertEqual([(j["task"], j["stores"]) for j in runner._queue], [("refresh", ["booth"])])

    def test_signing_out_of_every_store_keeps_what_you_have_from_it(self):
        import contextlib
        runner, _ = self.jobs()
        signed_out, cleared = [], []
        with mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.object(jobs, "sign_out", lambda p, cfg, store: signed_out.append(store) or f"{store}: done."), \
                mock.patch.object(runner.lib, "clear_store", lambda store, why: cleared.append(store) or 0):
            runner._logout(["all"])
        self.assertIn("jinxxy", signed_out, "its sign-in is deleted (sign_out never reaches it: TheAdapter)")
        self.assertNotIn("jinxxy", cleared, "its products stay: Hoard can't read them again")
        self.assertIn("booth", cleared)

    def test_its_sign_in_alone_can_be_deleted_here(self):
        runner, _ = self.jobs()
        started = []
        with mock.patch.object(runner, "_launch", lambda spec: started.append(spec) or runner.busy.release()):
            self.assertEqual(runner.start("logout", ["jinxxy"]), "started", "only deleted on this computer")
        self.assertEqual(started[0]["stores"], ["jinxxy"])

    def test_the_routine_check_leaves_it_out(self):
        runner, _ = self.jobs()
        routine = jobs.Schedule(runner.cfg, runner)
        runner.cfg["jinxxy"]["enabled"] = True   # (switched on, as it was before 5.2.1: shown, never read)
        self.assertNotIn("jinxxy", routine.stores())


class TheApiAndCommandLine(IsolatedTestCase):
    def test_the_api_refuses_it_saying_why(self):
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tempfile.mkdtemp()}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def call(path, body):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key,
                                                                     "Origin": f"http://127.0.0.1:{srv.server_port}"})
            r = c.getresponse()
            data = json.loads(r.read() or b"{}")
            c.close()
            return r.status, data
        with mock.patch.object(srv.jobs, "start", never), mock.patch.object(srv.side_jobs, "start", never):
            for path in ("/api/login", "/api/refresh", "/api/download", "/api/sync", "/api/check-updates"):
                with self.subTest(path):
                    status, data = call(path, {"stores": ["jinxxy"]})
                    self.assertEqual(status, 400)
                    self.assertIn("Jinxxy doesn't allow apps", data["error"])
        seen = {}
        with mock.patch.object(srv.jobs, "start", lambda task, stores, **kw: seen.update(task=task, stores=stores) or "started"):
            self.assertIn(call("/api/refresh", {"stores": ["booth", "jinxxy"]})[0], (200, 202))
        self.assertEqual(seen["stores"], ["booth"])
        for kind in ("library", "assets"):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("GET", f"/api/{kind}", headers={ACCESS_HEADER: srv.key})
            got = json.loads(c.getresponse().read())
            c.close()
            self.assertIn("Jinxxy doesn't allow apps", got["retired"]["jinxxy"], kind)

    def test_the_setup_assistant_and_download_new_leave_it_out(self):
        from hoard import setup
        cfg = config.load_config()
        self.assertIn("Jinxxy doesn't allow apps", setup.setup_status(cfg)["stores"]["jinxxy"]["retired"])
        self.assertEqual(setup.setup_status(cfg)["stores"]["booth"]["retired"], "")
        srv = server.AppServer(("127.0.0.1", 0), {**cfg, "root": tempfile.mkdtemp()}, lan=False)
        self.addCleanup(srv.server_close)
        srv.lib.replace_store("jinxxy", [library.item("jinxxy", "j1", name="Tail")])
        srv.lib.replace_store("booth", [library.item("booth", "1", name="Rusk", url="https://booth.pm/ja/items/1")])
        got = srv.download_choices(False)
        self.assertEqual([p["store"] for p in got["new"]], ["booth"], "nothing Hoard would never download")

    def test_the_setup_assistant_explains_it_only_to_someone_with_its_products(self):
        """Someone new to Hoard isn't told about a store Hoard no longer reaches: its note in the stores step is for
        someone whose library has products from it."""
        from hoard import setup
        cfg = config.load_config()
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("booth", [library.item("booth", "1", name="Rusk", url="https://booth.pm/ja/items/1")])
        self.assertEqual(setup.setup_status(cfg, lib)["stores"]["jinxxy"]["kept"], 0, "new to Hoard: nothing to say")
        lib.replace_store("jinxxy", [library.item("jinxxy", "j1", name="Tail"), library.item("jinxxy", "j2", name="Ears")])
        got = setup.setup_status(cfg, lib)["stores"]
        self.assertEqual(got["jinxxy"]["kept"], 2)
        self.assertIn("Jinxxy doesn't allow apps", got["jinxxy"]["retired"])
        self.assertEqual(got["booth"]["kept"], 0, "only a store Hoard no longer reaches is counted")
        srv = server.AppServer(("127.0.0.1", 0), {**cfg, "root": tempfile.mkdtemp()}, lan=False)
        self.addCleanup(srv.server_close)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        srv.lib.replace_store("jinxxy", [library.item("jinxxy", "j1", name="Tail")])
        c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
        c.request("GET", "/api/setup", headers={ACCESS_HEADER: srv.key})
        self.assertEqual(json.loads(c.getresponse().read())["stores"]["jinxxy"]["kept"], 1, "the assistant is told")
        c.close()

    def test_no_rule_for_files_to_leave_out_names_it(self):
        """Nothing is ever downloaded from it, so a rule for its files is dropped (and Settings doesn't offer one)."""
        from hoard import downloader
        rules = downloader.file_rules({"file_rules": [{"store": "jinxxy", "kind": "layered"},
                                                      {"store": "jinxxy", "words": "quest"}, {"store": "booth", "kind": "layered"}]})
        self.assertEqual(rules, [{"store": "booth", "kind": "layered"}])
        shared = (Path(__file__).resolve().parent.parent / "hoard" / "web" / "shared.js").read_text("utf-8")
        self.assertNotIn("jinxxy", next(line for line in shared.splitlines() if line.startswith("const RULE_STORES")))

    def test_a_link_that_isnt_a_products_page_doesnt_offer_it(self):
        """Add products by link and Fill in from its page say which stores' pages they read: not Jinxxy's."""
        with self.assertRaises(wishlists.LinkError) as said:
            wishlists.product_page_link("https://example.com/not-a-store")
        self.assertEqual(str(said.exception), "not a product's page on Booth, Gumroad, Payhip or itch.io")

    def test_the_command_line_refuses_it(self):
        with mock.patch.object(cli, "cmd_login", never), mock.patch.object(cli, "cmd_sync", never), \
                mock.patch.object(cli, "cmd_refresh", never), mock.patch.object(cli, "cmd_debug", never):
            for argv in (["login", "jinxxy"], ["sync", "--store", "jinxxy"], ["refresh", "--store", "jinxxy"], ["debug", "jinxxy"]):
                with self.subTest(argv), self.assertRaises(SystemExit) as said:
                    cli.main(argv)
                self.assertIn("Jinxxy doesn't allow apps", str(said.exception.code))
        with self.assertRaises(SystemExit):   # (the Jinxxy-only probe is gone)
            cli.main(["probe", "jinxxy"])

    def test_a_saved_page_of_it_isnt_imported(self):
        with mock.patch.object(library, "offline_page", never):
            (got,) = library.import_saved_pages(config.load_config(), [("Inventory - Jinxxy.html", "<html></html>")], "jinxxy")
        self.assertIn("Jinxxy doesn't allow apps", got["error"])


class ItsLinksAreHeldBack(IsolatedTestCase):
    """Hoard asked Jinxxy (December 18, 2026) whether it may keep its products' public links: until Jinxxy says yes,
    no shared set carries one, no Local product is given one, and no search opens its site (stores/policy.py)."""
    ROOT = Path(__file__).resolve().parent.parent

    def test_its_links_are_held_and_the_others_arent(self):
        self.assertIn("waits for Jinxxy", policy.links_held("Jinxxy"))
        for store in ("booth", "gumroad", "payhip", "itch", "local", ""):
            self.assertEqual(policy.links_held(store), "", store)

    def test_a_shared_set_carries_its_products_names_without_their_pages(self):
        s = {"name": "Fox outfit", "items": ["jinxxy:foxears", "booth:1"], "products": {
            "jinxxy:foxears": {"store": "jinxxy", "name": "Fox Ears", "creator": "Tails", "url": "https://jinxxy.com/tails/foxears"},
            "booth:1": {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/en/items/1"}}}
        ears, rusk = sets.share_rows(s)
        self.assertEqual(ears, ["jinxxy", "", "Fox Ears", "Tails"], "its page (and all after it, empty) left off")
        self.assertEqual(rusk[4], "https://booth.pm/en/items/1")
        got = sets.from_code(sets.share_code(s)[0])
        self.assertEqual([got["products"][k].get("url") for k in got["items"]], [None, "https://booth.pm/en/items/1"])

    def test_a_set_shared_before_with_its_page_is_taken_without_it(self):
        code = sets._pack({"name": "Old"}, [["jinxxy", "", "Fox Ears", "Tails", "https://jinxxy.com/tails/foxears"]])
        got = sets.from_code(code)
        (ears,) = got["products"].values()
        self.assertEqual((ears["name"], ears.get("url")), ("Fox Ears", None))

    def test_no_search_opens_its_site(self):
        shared = (self.ROOT / "hoard" / "web" / "shared.js").read_text("utf-8")
        for start, end in (("const SITE_KINDS = [", "]];"), ("const STORE_SEARCHES = [", "]];")):
            part = shared[shared.index(start):shared.index(end, shared.index(start))]
            self.assertNotIn("jinxxy", part.lower(), start)

    def test_the_websites_set_maker_and_viewer_hold_them_too(self):
        js = (self.ROOT / "site" / "set.js").read_text("utf-8")
        self.assertIn('const LINKS_HELD = new Set(["jinxxy"]);', js)
        self.assertIn("LINKS_HELD.has(store)) return \"\";", js)
