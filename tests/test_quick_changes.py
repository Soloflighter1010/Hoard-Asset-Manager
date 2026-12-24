"""What you change is quick: it shows the moment you make it, Hoard keeps it behind that, and only what changed on disk is
looked at again. Every tag, mark and setting used to make Hoard read every downloaded file again, and the page said nothing
until it had (3 to 14 seconds in a library of a few thousand)."""
from __future__ import annotations

import contextlib
import http.client
import io
import json
import os
import shutil
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, downloader, downloads, library, paths, safety, server, sets
from hoard.safety import ACCESS_HEADER
from hoard.tags import tag_key

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False


def a_library(test, names: list[str], listed: list[str] | None = None):
    """A server with these downloaded from Booth (their ids 1, 2, ...), listed: the ones its library lists (all, unless
    said). test gets root, cfg and srv."""
    test.base = Path(tempfile.mkdtemp()).resolve()
    test.addCleanup(shutil.rmtree, test.base, True)
    (test.base / "data").mkdir()   # (its own, so nothing one test tags or hides is there for the next)
    env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(test.base / "data")})
    env.start()
    test.addCleanup(env.stop)
    for where in (server, paths):   # (its library beside its records, as Hoard's own are: that's what gives each product its key)
        lib = mock.patch.object(where, "LIBRARY_FILE", test.base / "data" / "library.json")
        lib.start()
        test.addCleanup(lib.stop)
    test.root = test.base / "Hoard"
    store, assets = test.root / "Booth", {}
    for n, name in enumerate(names, 1):
        folder = store / "Maker" / name
        folder.mkdir(parents=True)
        (folder / "a.zip").write_bytes(b"x" * n)
        (folder / "b.png").write_bytes(b"y")
        assets[str(n)] = {"key": str(n), "name": name, "creator": "Maker", "folder": f"Maker/{name}",
                          "url": f"https://booth.pm/en/items/{n}",
                          "files": {str(n): {"path": "a.zip", "size": n}, f"{n}b": {"path": "b.png", "size": 1}}}
    (store / "_manifest.json").write_text(json.dumps({"assets": assets}))
    test.cfg = {**config.load_config(), "root": str(test.root), "setup_done": True, "ui": {"toured": True}}
    test.srv = server.AppServer(("127.0.0.1", 0), test.cfg, lan=False)
    test.srv.lib.replace_store("booth", [library.item("booth", str(n), name=name, creator="Maker", url=f"https://booth.pm/en/items/{n}")
                                         for n, name in enumerate(names, 1) if listed is None or name in listed])
    threading.Thread(target=test.srv.serve_forever, daemon=True).start()
    test.addCleanup(test.srv.server_close)
    test.addCleanup(test.srv.shutdown)


class Server(IsolatedTestCase):
    def setUp(self):
        a_library(self, ["Rusk", "Anko", "Hat"])
        self.looked = []
        real = downloads._look

        def look(folder, *a, **k):
            self.looked.append(folder.name)
            return real(folder, *a, **k)
        patch = mock.patch.object(downloads, "_look", look)
        patch.start()
        self.addCleanup(patch.stop)
        self.srv.index()
        self.assertEqual(sorted(self.looked), ["Anko", "Hat", "Rusk"], "every one, the first time")
        self.looked.clear()

    def call(self, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=30)
        c.request("GET" if body is None else "POST", path, None if body is None else json.dumps(body),
                  {ACCESS_HEADER: self.srv.key, "Content-Type": "application/json"})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    def assets(self):
        status, got = self.call("/api/assets")
        self.assertEqual(status, 200)
        self.assertNotIn("error", got)
        return {a["name"]: a for a in got["assets"]}

    def test_your_own_changes_never_read_the_disk(self):
        """A tag, a type, a note, a mark, a PIN, a theme, a setting: none of them changes a download, and each showed only
        once Hoard had read every one again."""
        rusk = tag_key("Booth", "Rusk", "1")
        built = self.srv._built_for
        for path, body in (("/api/tags", {"action": "assign", "keys": [rusk], "add": ["blue"]}),
                           ("/api/tags", {"action": "set-type", "keys": [rusk], "type": "avatar"}),
                           ("/api/tags", {"action": "note", "keys": [rusk], "note": "for Quest"}),
                           ("/api/tags", {"action": "hide", "name": "hat"}),
                           ("/api/marks", {"kind": "archived", "keys": [rusk], "on": True}),
                           ("/api/pin", {"pin": "1234"}), ("/api/unlock", {"pin": "1234"}), ("/api/lock", {}),
                           ("/api/settings", {"display": {"mode": "light"}}),
                           ("/api/settings", {"new_days": 3})):
            status, got = self.call(path, body)
            self.assertEqual(status, 200, (path, got))
        a = self.assets()["Rusk"]
        self.assertEqual((a["tags"], a["type"], a["your_note"], a["mark"]), (["blue"], "avatar", "for Quest", "archived"))
        self.assertEqual((self.looked, self.srv._built_for), ([], built), "nothing on disk was looked at, nor the list made again")
        # a word that may be suggested again: worked out from the records, the files left alone
        self.assertEqual(self.call("/api/tags", {"action": "unhide", "name": "hat"})[0], 200)
        self.assets()
        self.assertEqual(self.looked, [])
        # where the downloads are, and what they're tagged by, does change what's listed
        self.assertEqual(self.call("/api/settings", {"root": str(self.base / "elsewhere")})[0], 200)
        self.assertEqual(self.assets(), {})

    def test_only_what_changed_is_looked_at(self):
        was = self.assets()
        (self.root / "Booth" / "Maker" / "Anko" / "a.zip").write_bytes(b"a longer file")
        (self.root / "Booth" / "Maker" / "Hat" / "a.zip").write_bytes(b"a longer one still")
        self.srv.forget_index({"Booth/Maker/Anko"})
        now = self.assets()
        self.assertEqual(self.looked, ["Anko"])
        self.assertEqual((now["Anko"]["size"], now["Hat"]["size"]), (14, was["Hat"]["size"]))
        now["Rusk"]["files"][0]["size"] = 99999   # (what's handed out is never what's kept)
        self.srv.forget_index(())
        self.srv.index()["assets"][0]["files"].clear()
        self.srv.forget_index(())
        self.assertEqual({len(a["files"]) for a in self.assets().values()}, {2})
        self.assertEqual(self.looked, ["Anko"])
        self.srv.forget_index()   # (nothing said: every one)
        self.assertEqual(self.assets()["Hat"]["size"], 19)
        self.assertEqual(sorted(self.looked[1:]), ["Anko", "Hat", "Rusk"])

    def test_one_that_failed_looks_at_everything_again(self):
        self.srv.forget_index({"Booth/Maker/Anko"})
        with mock.patch.object(server, "build_index", side_effect=OSError("the disk went away")):
            self.assertIn("error", self.srv.index())
        self.assertEqual(len(self.srv.index(rescan=False)["assets"]), 0, "kept as it was until something asks again")
        self.srv.forget_index(())
        self.assertEqual(len(self.srv.index()["assets"]), 3)
        self.assertEqual(sorted(self.looked), ["Anko", "Hat", "Rusk"], "not only the one that was asked for")

    def test_what_a_look_finds(self):
        """The same as each file asked about on its own: sizes, one that's gone, one in a folder, a link left out."""
        folder = self.root / "Booth" / "Maker" / "Rusk"
        (folder / "Textures").mkdir()
        (folder / "Textures" / "body.png").write_bytes(b"12345")
        (self.base / "outside.zip").write_bytes(b"not yours to list")
        try:
            (folder / "link.zip").symlink_to(self.base / "outside.zip")
        except OSError:
            self.skipTest("no links here")
        got = downloads._look(folder, ["a.zip", "Textures/body.png", "gone.zip", "link.zip", "../Anko/a.zip"], folder,
                              False, False, False, None)
        self.assertEqual([(f["path"], f["size"], f.get("missing", False)) for f in got["files"]],
                         [("a.zip", 1, False), ("Textures/body.png", 5, False), ("gone.zip", None, True), ("../Anko/a.zip", None, True)],
                         "a link out of the folder isn't listed; .. never climbs out of it")
        self.assertEqual((got["size"], got["missing"], got["thumb"]), (6, 2, "Textures/body.png"))

    def test_a_path_is_checked_the_same_the_short_way(self):
        """safe_join and rel_to_path, told the folder resolved already, look at each name in it rather than at every
        folder from the drive down: with the same answers."""
        folder = (self.root / "Booth" / "Maker").resolve()
        (folder / "Rusk" / "deep").mkdir()
        try:
            (folder / "Rusk" / "out").symlink_to(self.base, target_is_directory=True)
            (folder / "Rusk" / "in").symlink_to(folder / "Anko", target_is_directory=True)
        except OSError:
            self.skipTest("no links here")
        for rel in ("Rusk/a.zip", "Rusk/deep/new.zip", "Rusk/none/new.zip", "Rusk/out/x.zip", "Rusk/out", "Rusk/in/a.zip",
                    "../../x", "..", "Rusk/./a.zip", "Rusk//a.zip", "Rusk/a.zip/x", "a\x00b", "Rusk/dots.. ", "C:/x", ""):
            self.assertEqual(safety.safe_join(folder, rel, folder), safety.safe_join(folder, rel), rel)
            answers = []
            for inside in (folder, None):
                try:
                    answers.append(safety.rel_to_path(folder, rel, inside))
                except safety.UnsafePath:
                    answers.append("refused")
            self.assertEqual(*answers, rel)

    def test_deleting_one_downloads_files_is_quick_too(self):
        self.assertEqual(self.call("/api/delete-files", {"keys": [tag_key("Booth", "Anko", "2")], "confirm": True})[0], 200)
        self.assertEqual(sorted(self.assets()), ["Hat", "Rusk"])
        self.assertEqual(self.looked, [], "the others are as they were")

    def test_the_catalog_is_written_once_for_several_changes_to_sets(self):
        started = []
        with mock.patch.object(self.srv, "start_worker", lambda name, target, *a: started.append((name, target, a))):
            for n in range(4):
                self.assertEqual(self.call("/api/sets", {"action": "create", "name": f"Set {n}",
                                                         "items": [tag_key("Booth", "Rusk", "1")]})[0], 200)
            writes = [s for s in started if s[0] == "Updating Unity catalog"]
            self.assertEqual(len(writes), 1)
            writes[0][1](*writes[0][2])   # (it runs: with all of them in it)
            catalog = json.loads((self.root / "catalog.json").read_text("utf-8"))
            self.assertEqual([s["name"] for s in catalog["sets"]], ["Set 0", "Set 1", "Set 2", "Set 3"])
            self.assertFalse((self.root / "Booth" / "Maker" / "Rusk" / "asset.json").exists(), "only the catalog: no product changed")
            self.call("/api/sets", {"action": "create", "name": "Later", "items": []})
            self.assertEqual(len([s for s in started if s[0] == "Updating Unity catalog"]), 2, "a change after it asks again")


class StillKnown(IsolatedTestCase):
    """What the pages say of your downloads is worked out again when something they went by has changed, now that not every
    tag and setting makes Hoard read them all again."""

    def setUp(self):
        a_library(self, ["Hair Pack 1", "Hat"])

    call = Server.call

    def wait(self, ready):
        for _ in range(200):
            if ready():
                return True
            time.sleep(0.05)
        return False

    def test_another_product_with_nearly_the_same_name(self):
        """Once your library has "Hair Pack 2" as well, each goes by a key of its own; the downloads kept the old one, so
        Hair Pack 1 was "Not downloaded yet"."""
        was = {a["name"]: a["tag_key"] for a in self.call("/api/assets")[1]["assets"]}
        self.srv.lib.merge_store("booth", [library.item("booth", "7", name="Hair Pack 2", creator="Maker")])
        got = {i["name"]: i for i in self.call("/api/library")[1]["items"]}
        self.assertNotEqual(got["Hair Pack 1"]["tag_key"], was["Hair Pack 1"], "it has a key of its own now")
        self.assertIsNotNone(got["Hair Pack 1"]["on_disk"])
        self.assertIsNone(got["Hair Pack 2"]["on_disk"])
        self.assertEqual({a["name"]: a["tag_key"] for a in self.call("/api/assets")[1]["assets"]}["Hair Pack 1"], got["Hair Pack 1"]["tag_key"])
        with mock.patch.object(server, "build_index", side_effect=AssertionError("nothing changed")):
            self.srv.lib.replace_store("gumroad", [])
            self.assertEqual(len(self.call("/api/assets")[1]["assets"]), 2, "read again only when a key did")

    def test_a_check_shows_whats_gone_since(self):
        self.assertEqual(len(self.call("/api/assets")[1]["assets"]), 2)
        (self.root / "Booth" / "Maker" / "Hat" / "a.zip").unlink()
        self.assertIn(self.call("/api/verify", {})[0], (200, 202))
        self.assertTrue(self.wait(lambda: not self.srv.working() and self.srv.side_jobs.history))
        hat = next(a for a in self.call("/api/assets")[1]["assets"] if a["name"] == "Hat")
        self.assertEqual(hat["missing"], 1)

    def test_a_payhip_shop_added_or_removed(self):
        self.call("/api/assets")
        with mock.patch.object(self.srv, "forget_index", side_effect=self.srv.forget_index) as forgot:
            self.assertEqual(self.call("/api/settings", {"payhip_shops": ["https://shop.example"]})[0], 200)
            self.assertEqual(forgot.call_count, 1)
            self.assertEqual(self.call("/api/settings", {"request_delay": 1.2})[0], 200)
            self.assertEqual(forgot.call_count, 1, "how long Hoard waits between pages changes nothing of them")

    def test_a_products_files_being_read_in_any_lane(self):
        key = "booth:x"
        for lane in self.srv.own_lanes():
            with self.subTest(lane.lane), mock.patch.object(lane, "_spec", {"task": "list-files", "keys": [key]}):
                lane.state["running"] = True
                try:
                    got = self.call("/api/product-files", {"keys": [key]})[1]
                finally:
                    lane.state["running"] = False
                self.assertTrue(got["reading"], got)

    def test_a_set_made_during_a_check_reaches_unity_after_it(self):
        later = []
        with mock.patch.object(self.srv.scheduler, "call", lambda label, run, **how: later.append((run, how))):
            self.srv.side_jobs._spec = {"task": "verify", "stores": []}
            self.srv.side_jobs.busy.acquire()
            self.srv.side_jobs.state["running"] = True
            self.srv._write_catalog()
            self.assertEqual([how["delay"] for _run, how in later], [30], "tried again, but not every moment")
            self.srv.side_jobs.state["running"] = False
            self.srv._write_catalog()
            self.assertEqual(later[-1][1]["delay"], 5)
            self.srv.side_jobs.busy.release()
            tag = self.call("/api/library")[1]["items"][0]["tag_key"]
            sets.SetStore().change({"action": "create", "name": "Outfit", "items": [tag]})
            later[-1][0]()
            self.assertEqual(len(later), 2)
        self.assertEqual([s["name"] for s in json.loads((self.root / "catalog.json").read_text("utf-8"))["sets"]], ["Outfit"])

    def test_the_catalog_is_from_the_last_to_begin(self):
        """Two tasks side by side: the one that read the records first finished writing last, and what the other had just
        downloaded wasn't in the catalog."""
        real, held = downloader.collect_catalog, []

        def slow(*a, **k):
            got = real(*a, **k)
            if not held:
                held.append(True)
                book = self.root / "Booth" / "_manifest.json"
                data = json.loads(book.read_text("utf-8"))
                data["assets"]["9"] = {**data["assets"]["2"], "key": "9", "name": "New", "folder": "Maker/New"}
                book.write_text(json.dumps(data), "utf-8")
                downloader.build_catalog(self.srv.cfg, self.root)   # (the other task's, begun and done meanwhile)
            return got
        with mock.patch.object(downloader, "collect_catalog", slow):
            downloader.build_catalog(self.srv.cfg, self.root)
        self.assertIn("New", [a["name"] for a in json.loads((self.root / "catalog.json").read_text("utf-8"))["assets"]])

    def test_a_report_is_about_the_lane_that_went_wrong(self):
        from hoard import diagnostics
        self.srv.jobs.state.update(message="Downloading 3 of 9", store="booth")
        wrong = diagnostics.record_exception(ValueError("the page made no sense"), area="job", task="refresh", store="payhip", include_traceback=True)
        self.srv.store_jobs.state.update(message="Stopped: the page made no sense", error="Stopped: the page made no sense", diagnostic=wrong)
        self.srv.project_jobs.state.update(message="Adding Rusk to My Secret Avatar", diagnostic=diagnostics.record_exception(
            ValueError("no"), area="job", task="project", include_traceback=False))
        with mock.patch.object(server, "reveal", lambda p: "x"):
            status, got = self.call("/api/diagnostics/report", {"context": {"source": "store", "store": "payhip"}})
        self.assertEqual(status, 200, got)
        with zipfile.ZipFile(got["path"]) as z:
            report = json.loads(z.read("report.json"))
            self.assertIn("traceback.txt", z.namelist())
        self.assertEqual((report["job"]["store"], report["job"]["incident_id"]), ("payhip", wrong["id"]))
        self.assertIn("Downloading 3 of 9", [j["message"] for j in report["other_jobs"]])
        self.assertIn("Beside it:", got["preview"])
        self.assertNotIn("Secret Avatar", json.dumps(report), "a project's name is never in one")


class WentWrong(IsolatedTestCase):
    """Something going wrong in Hoard as it answers: with no answer at all, the page took it that Hoard wasn't running and
    said to open it again."""

    def setUp(self):
        a_library(self, ["Rusk"])

    call = Server.call

    def test_it_says_so_and_keeps_it_for_a_report(self):
        from hoard import diagnostics
        was = diagnostics.recorded_this_run()
        with mock.patch.object(server, "setup_status", side_effect=KeyError("browser")), contextlib.redirect_stdout(io.StringIO()):
            status, got = self.call("/api/setup")
        self.assertEqual((status, got), (500, {"error": server.WENT_WRONG}))
        self.assertEqual(diagnostics.recorded_this_run(), was + 1)
        with mock.patch.object(server, "TagStore", side_effect=RuntimeError("/home/someone/secret")), contextlib.redirect_stdout(io.StringIO()):
            status, got = self.call("/api/tags", {"action": "create", "name": "x"})
        self.assertEqual((status, got), (500, {"error": server.WENT_WRONG}), "never the error's own words")
        self.assertEqual(self.call("/api/setup")[0], 200, "and the next one is answered as ever")

    def test_a_store_that_never_answered_is_said_too(self):
        for wrong in (TimeoutError("timed out"), ConnectionResetError("reset")):
            with self.subTest(wrong), mock.patch.object(server, "setup_status", side_effect=wrong), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(self.call("/api/setup"), (500, {"error": server.WENT_WRONG}))


class SameKey(IsolatedTestCase):
    """Downloads your library doesn't list share a product key when only a number tells their names apart, and deleting,
    moving or copying one took the first, or every one, with that key."""

    def setUp(self):
        a_library(self, ["Hair Pack 1", "Hair Pack 2", "Hair Pack 3"], listed=["Hair Pack 2"])
        self.key = tag_key("Booth", "Hair Pack 1", "1")
        self.assertEqual(self.key, tag_key("Booth", "Hair Pack 2", "2"), "they share one")

    call = Server.call

    def left(self) -> list[str]:
        return sorted(p.parent.name for p in self.root.rglob("a.zip"))

    def test_deleting_the_one_chosen_in_downloads(self):
        status, got = self.call("/api/delete-files", {"keys": [self.key], "folders": ["Booth/Maker/Hair Pack 1"], "confirm": True})
        self.assertEqual((status, got["products"]), (200, 1), got)
        self.assertEqual(self.left(), ["Hair Pack 2", "Hair Pack 3"])

    def test_deleting_one_from_the_library_is_the_one_it_calls_that(self):
        status, got = self.call("/api/delete-files", {"keys": [self.key], "confirm": True})
        self.assertEqual((status, got["products"]), (200, 1), got)
        self.assertEqual(self.left(), ["Hair Pack 1", "Hair Pack 3"])
        # ...and with that one gone, it can't be told which of the others is meant: none is
        status, got = self.call("/api/delete-files", {"keys": [self.key], "confirm": True})
        self.assertEqual(status, 409, got)
        self.assertEqual(self.left(), ["Hair Pack 1", "Hair Pack 3"])

    def test_one_file_of_the_one_chosen(self):
        status, got = self.call("/api/delete-files", {"files": {self.key: ["b.png"]}, "folders": ["Booth/Maker/Hair Pack 3"], "confirm": True})
        self.assertEqual((status, got["files"]), (200, 1), got)
        self.assertEqual(sorted(p.parent.name for p in self.root.rglob("b.png")), ["Hair Pack 1", "Hair Pack 2"])

    def test_one_waiting_its_turn(self):
        self.assertTrue(self.srv.jobs.busy.acquire(timeout=5))
        try:
            status, got = self.call("/api/delete-files", {"keys": [self.key], "folders": ["Booth/Maker/Hair Pack 1"], "confirm": True})
            self.assertTrue(got.get("queued"), got)
        finally:
            self.srv.jobs.busy.release()
            self.srv.jobs.kick()
        for _ in range(200):
            if not self.srv.working() and len(self.left()) < 3:
                break
            time.sleep(0.05)
        self.assertEqual(self.left(), ["Hair Pack 2", "Hair Pack 3"])

    def test_an_editable_copy_is_of_the_one_chosen(self):
        self.srv.cfg["edits_root"] = str(self.base / "Edits")
        status, got = self.call("/api/edit-copy", {"key": self.key, "folder": "Booth/Maker/Hair Pack 3", "open": False, "local": False})
        self.assertEqual((status, got.get("name")), (200, "Hair Pack 3"), got)

    def test_the_one_moved(self):
        drive = self.base / "Drive"
        drive.mkdir()
        cfg = {**self.cfg, "library_folders": [str(drive)]}
        done = downloader.move_product(cfg, self.root, self.key, 1, places=[[str(self.root), "Booth/Maker/Hair Pack 3"]])
        self.assertEqual(done["name"], "Hair Pack 3")
        self.assertTrue((drive / "Booth" / "Maker" / "Hair Pack 3" / "a.zip").is_file())


class BigSets(IsolatedTestCase):
    def test_a_set_of_copies_never_stops_the_catalog(self):
        """A set's products can be downloaded more than once, and more folders than the catalog's format holds meant
        catalog.json wasn't written at all: Hoard for Unity went on showing the last one that was."""
        catalog = [{"store": "Booth", "name": f"Thing {chr(97 + n // 26)}{chr(97 + n % 26)}", "folder": f"Booth/M/{n}{c}"}
                   for n in range(400) for c in "xy"]
        keys = [tag_key("Booth", e["name"]) for e in catalog[::2]]
        [got] = sets.for_catalog(catalog, {"sets": [{"name": "All", "items": keys}]})
        self.assertEqual(len(got["items"]), sets.MAX_ITEMS)
        self.assertTrue({f"Booth/M/{n}x" for n in range(400)} <= set(got["items"]), "each product's own first")
        [small] = sets.for_catalog(catalog, {"sets": [{"name": "Two", "items": keys[:2]}]})
        self.assertEqual(small["items"], ["Booth/M/0x", "Booth/M/0y", "Booth/M/1x", "Booth/M/1y"], "in the set's own order")


@__import__("unittest").skipUnless(BROWSER, "no Playwright browser")
class InThePage(IsolatedTestCase):
    """A change shows before Hoard has answered, and goes back as it was when Hoard can't keep it."""

    def setUp(self):
        a_library(self, ["Rusk", "Anko", "Hat"])
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        browser = self.pw.chromium.launch()
        self.addCleanup(browser.close)
        self.page = browser.new_page(viewport={"width": 1280, "height": 900})
        self.errors = []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def open(self, where="/"):
        """Hoard's page, with everything it asks Hoard to keep held until go() (or refused, by refuse())."""
        self.page.goto(self.srv.entry_url().replace("/#", where + "#"))
        self.page.locator("#grid .slot").first.wait_for()
        self.page.evaluate("""() => {
            const real = apiPost; window.sent = []; let open; window.held = new Promise(ok => { open = ok; });
            window.go = () => open(true); window.refuse = () => open(false);
            apiPost = async (url, body) => { sent.push([url, body]);
              return await held ? real(url, body) : { ok: false, status: 400, data: { error: 'Hoard is full.' } }; };
        }""")

    def tags(self):
        return self.page.evaluate("() => Object.fromEntries(T.all().map(a => [a.name, a.tags]))")

    def test_a_tag_on_several_shows_at_once_on_both_pages(self):
        self.open()
        self.page.evaluate("() => { changeTags({ action: 'assign', keys: keysOf(T.all().filter(a => a.name !== 'Hat')), add: ['Blue'] }, 'Tagged them.'); }")
        self.assertEqual(self.tags(), {"Rusk": ["blue"], "Anko": ["blue"], "Hat": []}, "before Hoard has answered")
        self.assertEqual(self.page.locator('#myTags [data-tag="blue"]').count(), 1, "in the filters too")
        self.assertEqual(self.page.evaluate("() => APP.views.downloads.DATA.assets.filter(a => a.tags.includes('blue')).length"), 2)
        self.page.evaluate("() => { window.reading = load(); }")   # (something reads everything meanwhile)
        self.page.wait_for_timeout(300)
        self.assertEqual(self.tags()["Rusk"], ["blue"], "never put back by a read from before it")
        self.page.evaluate("() => go()")
        self.page.locator("#toast", has_text="Tagged them.").wait_for()
        self.page.evaluate("() => reading")
        self.assertEqual(self.tags()["Anko"], ["blue"], "and as Hoard has it")

    def test_one_hoard_cant_keep_goes_back(self):
        self.open("/downloads")
        self.page.evaluate("() => { changeTags({ action: 'assign', keys: keysOf(T.all()), add: ['blue'] }, 'Tagged them.'); }")
        self.assertEqual(self.tags()["Hat"], ["blue"])
        self.page.evaluate("() => refuse()")
        self.page.locator("#toast", has_text="Hoard is full.").wait_for()
        self.assertEqual(self.tags(), {"Rusk": [], "Anko": [], "Hat": []})
        self.assertEqual(self.page.locator('#myTags [data-tag="blue"]').count(), 0)

    def test_archived_and_brought_back(self):
        self.open()
        self.page.evaluate("() => { for (const a of T.all()) if (a.name !== 'Hat') sel.ids.add(T.id(a)); markItems(chosenItems(), 'archived', true); }")
        self.assertEqual(self.page.locator("#grid .slot").count(), 1, "out of the library at once")
        self.assertEqual(self.page.evaluate("() => sel.ids.size"), 0)
        self.page.evaluate("() => refuse()")
        self.page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 3")
        self.assertEqual(self.page.evaluate("() => sel.ids.size"), 2, "still chosen, to try again")

    def test_two_made_quickly_reach_hoard_in_that_order(self):
        self.open()
        self.page.evaluate("""() => { const keys = keysOf(T.all().slice(0, 1));
            changeTags({ action: 'assign', keys, add: ['x'] }); changeTags({ action: 'assign', keys, remove: ['x'] }); }""")
        self.assertEqual(self.page.evaluate("() => sent.length"), 1, "the second waits for the first's answer")
        self.assertFalse(any(self.tags().values()), "though both show")
        self.page.evaluate("() => go()")
        self.page.wait_for_function("() => sent.length === 2 && !KEEPING.waiting")
        self.page.wait_for_function("() => !APP.dirty && !APP.pending")
        self.assertFalse(any(self.tags().values()))

    def test_deleted_files_leave_downloads_at_once(self):
        self.open("/downloads")
        self.page.evaluate("() => { changeDeleted(T.all().filter(a => a.name === 'Anko')); }")
        self.assertEqual(self.page.locator("#grid .slot").count(), 2)
        self.assertEqual(self.page.evaluate("() => sent[0][1].folders"), ["Booth/Maker/Anko"], "which download it is")
        self.assertIsNone(self.page.evaluate("() => APP.views.library.DATA.items.find(a => a.name === 'Anko').on_disk"))
        self.page.evaluate("() => go()")
        self.page.wait_for_function("() => !KEEPING.waiting && !APP.dirty && !APP.pending")
        self.assertEqual(self.page.locator("#grid .slot").count(), 2)

    def test_a_deletion_that_waits_its_turn_stays_until_then(self):
        self.open("/downloads")
        self.assertTrue(self.srv.jobs.busy.acquire(timeout=5))
        try:
            self.page.evaluate("() => { go(); return changeDeleted(T.all().filter(a => a.name === 'Anko')).then(r => { window.answer = r; }); }")
            self.assertTrue(self.page.evaluate("() => !!answer.data.job"))
            self.assertEqual(self.page.locator("#grid .slot").count(), 3, "still there: nothing's deleted yet")
        finally:
            self.srv.jobs.busy.release()

    def test_a_set_is_read_without_everything_else(self):
        self.open()
        asked = []
        self.page.on("request", lambda r: asked.append(r.url.split("/")[-1]) if "/api/" in r.url and r.method == "GET" else None)
        self.page.evaluate("() => { go(); return changeSets({ action: 'create', name: 'Mine', items: T.all().map(a => a.tag_key) }); }")
        self.assertEqual(self.page.evaluate("() => DATA.sets.map(s => [s.name, s.items.length, s.owned])"), [["Mine", 3, 3]])
        self.assertEqual(self.page.evaluate("() => APP.views.downloads.DATA.sets.map(s => s.items.length)"), [3])
        self.page.wait_for_timeout(1000)
        self.assertNotIn("library", asked, "your products are as they were")

    def test_closing_says_what_runs_in_every_lane(self):
        """Asked before Hoard closes: a small task running beside the others, or a store being read, was left out, so it
        said "Nothing is running" and asked all the same."""
        self.open()
        for lane, label in ((self.srv.side_jobs, "Add to Local"), (self.srv.store_jobs, "Refresh Gumroad")):
            with mock.patch.dict(lane.state, {"running": True, "job_label": label}):
                self.page.evaluate("() => askClose()")
                self.assertEqual(self.page.locator("#closeWhat").inner_text(), f"{label} is running.")
                self.page.locator('#closeDialog [data-close="cancel"]').click()

    def test_a_store_read_beside_a_download_is_followed_to_its_end(self):
        """Stores: only the buttons of a store in use wait, and a refresh beside a download from another store is said to be
        done when it is, not when the download ends."""
        self.open()
        self.page.evaluate("() => go()")
        hold, done = threading.Event(), threading.Event()
        self.addCleanup(hold.set)
        self.addCleanup(done.set)
        with mock.patch.object(self.srv.jobs, "_download", lambda *a, **k: hold.wait(30)), \
                mock.patch.object(self.srv.store_jobs, "_refresh", lambda *a, **k: done.wait(30)):
            self.srv.jobs.start("download", ["booth"])
            self.page.evaluate("() => { openStores(true); return load(); }")
            refresh = self.page.locator("#storeRows [data-refresh]")
            self.page.wait_for_function("() => document.querySelector('#storeRows [data-refresh=booth]').disabled")
            self.assertTrue(self.page.locator("#storeRows [data-refresh=gumroad]").is_enabled(), "nothing uses it")
            self.page.locator("#storeRows [data-refresh=gumroad]").click()
            self.page.wait_for_function("() => document.querySelector('#storeRows [data-refresh=gumroad]').disabled")
            self.assertEqual(self.srv.store_jobs.state["task"] or "refresh", "refresh")
            self.assertGreater(refresh.count(), 1)
            done.set()
            self.page.locator("#toast", has_text="Hoard updated").wait_for(timeout=8000)
            self.assertTrue(self.srv.jobs.state["running"], "the download's still going")
            self.page.wait_for_function("() => !document.querySelector('#storeRows [data-refresh=gumroad]').disabled")
            hold.set()
            for _ in range(100):
                if not self.srv.working():
                    break
                time.sleep(0.05)

    def test_hidden_products_go_as_soon_as_its_locked(self):
        self.call = lambda *a: Server.call(self, *a)
        self.call("/api/pin", {"pin": "1234"})
        self.call("/api/marks", {"kind": "hidden", "keys": [tag_key("Booth", "Hat", "3")], "on": True})
        self.open()
        self.page.evaluate("() => { go(); }")
        self.assertEqual(self.page.evaluate("async () => { await apiPost('/api/unlock', { pin: '1234' }); await load(); return T.all().length; }"), 3)
        self.page.evaluate("() => { window.never = new Promise(() => {}); apiPost = () => never; state.view = 'hidden'; render(); }")
        self.page.locator("#grid .slot", has_text="Hat").wait_for()
        self.page.locator('#viewBar [data-privacy="lock"]').click()
        self.assertEqual(self.page.evaluate("() => [T.all().length, state.view]"), [2, "library"], "whatever Hoard answers, or when")
