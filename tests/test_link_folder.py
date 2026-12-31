"""A folder dropped on Hoard's window, linked into Local where it is (hoard/linkdrop.py, local.link): as one product or
each folder inside it, kept together in one of Local's folders (issue #479). Nothing in the folder is ever written,
moved or deleted. Linked folders are read again by themselves (local.check_linked, linkdrop.tick), and dropping one
again checks it now. One whose folder goes away keeps its record, so its tile says it's missing."""
from __future__ import annotations

import http.client
import json
import os
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, downloader, linkdrop, local, server, shell
from hoard.safety import ACCESS_HEADER

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False


def tree(folder: Path) -> dict:
    """Every file and folder under folder, with its bytes and when it last changed: what linking must never touch."""
    out = {}
    for top, dirs, files in os.walk(folder):
        for name in dirs + files:
            p = Path(top) / name
            st = p.stat()
            out[p.relative_to(folder).as_posix()] = (p.read_bytes() if p.is_file() else None, st.st_mtime_ns)
    return out


class Base(IsolatedTestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = self.base / "Hoard"
        self.root.mkdir()
        self.work = self.base / "Avatar stuff"
        for creator, product, files in (("Shop A", "Hoodie", ["Hoodie.unitypackage", "Textures/hoodie.png"]),
                                        ("Shop A", "Boots", ["Boots.unitypackage"]),
                                        ("Shop B", "Hair", ["Hair.unitypackage", "preview.png"])):
            for f in files:
                p = self.work / product / f
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(f"{creator}:{f}".encode())
        self.cfg = {**config.load_config(), "root": str(self.root)}

    def records(self) -> dict:
        return {r["name"]: r for r in downloader.Manifest(self.root / "Local").assets.values()}

    def paths(self, name: str) -> list[str]:
        return sorted(f["path"] for f in self.records()[name]["files"].values())


class Drops(IsolatedTestCase):
    """linkdrop.Drops: what the window noted of a drop, found by the dropped folders' names."""

    def test_found_by_name_from_the_newest_drop(self):
        d = linkdrop.Drops()
        d.note(["/tmp/a/Hoodie", "/tmp/a/Boots", "relative/Nope", 7, ""])
        d.note(["/tmp/b/Hoodie"])
        self.assertEqual(d.find(["Hoodie"], wait=0), {"Hoodie": "/tmp/b/Hoodie"}, "the newest drop")
        self.assertEqual(d.find(["Boots", "Missing"], wait=0), {"Boots": "/tmp/a/Boots"}, "one it doesn't know is left out")
        self.assertEqual(d.find(["Nope"], wait=0), {}, "only full paths are noted")
        self.assertEqual(d.find([], wait=0), {})

    def test_waits_for_the_windows_note(self):
        d = linkdrop.Drops()
        threading.Timer(0.2, d.note, args=(["/tmp/x/Hair"],)).start()
        started = time.monotonic()
        self.assertEqual(d.find(["Hair"], wait=3), {"Hair": "/tmp/x/Hair"})
        self.assertLess(time.monotonic() - started, 2.5, "answered as soon as the note came")

    def test_an_old_drop_isnt_this_one(self):
        now = [100.0]
        d = linkdrop.Drops(clock=lambda: now[0])
        d.note(["/tmp/x/Hair"])
        now[0] += linkdrop.WITHIN + 1
        self.assertEqual(d.find(["Hair"], wait=0), {})

    def test_the_shell_passes_its_drops_on(self):
        s = shell.Shell.__new__(shell.Shell)
        got = []
        s.on_dropped = got.append
        s._handle("dropped", {"event": "dropped", "paths": ["C:\\Users\\me\\Hair"]})
        s._handle("dropped", {"event": "dropped", "paths": "not a list"})
        self.assertEqual(got, [["C:\\Users\\me\\Hair"]])


class Describe(Base):
    def test_what_the_page_is_told(self):
        d = linkdrop.describe(self.root, str(self.work))
        self.assertEqual((d["name"], d["folders"], d["files"], d["linked"], d["inside_linked"]),
                         ("Avatar stuff", 3, 0, "", 0))
        local.link(self.cfg, self.root, str(self.work / "Hair"))
        self.assertEqual(linkdrop.describe(self.root, str(self.work))["inside_linked"], 1)
        self.assertTrue(linkdrop.describe(self.root, str(self.work / "Hair"))["linked"].startswith("Local/_linked/"))

    def test_what_cant_be_linked(self):
        for bad in (str(self.work / "Hair" / "preview.png"), str(self.root), str(self.base / "nothing"), "relative"):
            with self.assertRaises(ValueError, msg=bad):
                linkdrop.describe(self.root, bad)


class Link(Base):
    def test_one_product_kept_in_a_folder_and_never_touched(self):
        before = tree(self.work)
        done = local.link(self.cfg, self.root, str(self.work / "Hoodie"), group="  Clothes ")
        self.assertEqual((done["added"], done["checked"], done["group"]), (1, 0, "Clothes"))
        rec = self.records()["Hoodie"]
        self.assertEqual((rec["location"], rec["group"]), (str(self.work / "Hoodie"), "Clothes"))
        self.assertEqual(self.paths("Hoodie"), ["Hoodie.unitypackage", "Textures/hoodie.png"])
        self.assertEqual(tree(self.work), before, "nothing in the folder written, moved or deleted")
        catalog = {e["name"]: e for e in downloader.collect_catalog(self.cfg, self.root)[0]}
        self.assertIn("Hoodie", catalog, "in catalog.json, for Hoard for Unity")

    def test_dropped_again_it_is_checked_not_added_twice(self):
        local.link(self.cfg, self.root, str(self.work / "Hair"))
        (self.work / "Hair" / "Hair v2.unitypackage").write_bytes(b"v2")
        (self.work / "Hair" / "preview.png").unlink()
        done = local.link(self.cfg, self.root, str(self.work / "Hair"), group="Hair")
        self.assertEqual((done["added"], done["checked"], done["changed"]), (0, 1, 1))
        self.assertEqual(len(self.records()), 1, "not added twice")
        self.assertEqual(self.paths("Hair"), ["Hair v2.unitypackage", "Hair.unitypackage"])
        self.assertEqual(self.records()["Hair"]["group"], "Hair", "put in the folder: it was in none")

    def test_each_folder_inside_as_its_own_product(self):
        before = tree(self.work)
        done = local.link(self.cfg, self.root, str(self.work), depth=1, group="Avatar stuff")
        self.assertEqual(done["added"], 3)
        self.assertEqual({n: (r["group"], bool(r.get("location"))) for n, r in self.records().items()},
                         {n: ("Avatar stuff", True) for n in ("Hoodie", "Boots", "Hair")})
        self.assertEqual(tree(self.work), before)
        local.set_group(self.root, ["Local/" + self.records()["Boots"]["folder"]], "Shoes")   # (moved by you)
        (self.work / "Hat").mkdir()
        (self.work / "Hat" / "Hat.unitypackage").write_bytes(b"hat")
        (self.work / "Hoodie" / "extra.png").write_bytes(b"x")
        again = local.link(self.cfg, self.root, str(self.work), depth=1, group="Avatar stuff")
        self.assertEqual((again["added"], again["checked"], again["changed"]), (1, 3, 1), "only the new one added")
        self.assertEqual(len(self.records()), 4)
        self.assertEqual(self.records()["Boots"]["group"], "Shoes", "one you moved to another folder stays there")
        self.assertIn("extra.png", self.paths("Hoodie"))

    def test_a_copy_in_hoard_isnt_linked_again(self):
        local.add(self.cfg, self.root, str(self.work / "Boots"), copy=True)
        with self.assertRaises(ValueError):
            local.link(self.cfg, self.root, str(self.work / "Boots"))


class ReadAgain(Base):
    """local.check_linked, by itself and as the scheduled read (linkdrop.tick)."""

    def setUp(self):
        super().setUp()
        local.link(self.cfg, self.root, str(self.work), depth=1, group="Stuff")

    def test_added_changed_and_removed_files_show(self):
        (self.work / "Hair" / "new.png").write_bytes(b"new")
        (self.work / "Boots" / "Boots.unitypackage").write_bytes(b"a bigger package than before")
        (self.work / "Hoodie" / "Textures" / "hoodie.png").unlink()
        before = tree(self.work)
        done = local.check_linked(self.cfg, self.root)
        self.assertEqual((done["checked"], sorted(done["changed"])), (3, ["Boots", "Hair", "Hoodie"]))
        self.assertIn("new.png", self.paths("Hair"))
        self.assertEqual(self.paths("Hoodie"), ["Hoodie.unitypackage"])
        size = {f["path"]: f["size"] for f in self.records()["Boots"]["files"].values()}
        self.assertEqual(size["Boots.unitypackage"], len(b"a bigger package than before"))
        self.assertEqual(tree(self.work), before, "only read")
        self.assertEqual(local.check_linked(self.cfg, self.root)["changed"], [], "nothing new the second time")

    def test_a_record_from_before_with_no_change_times_isnt_rewritten(self):
        m = downloader.Manifest(self.root / "Local")
        for rec in m.assets.values():
            for f in rec["files"].values():
                f.pop("mtime_ns", None)
        m.save()
        self.assertEqual(local.check_linked(self.cfg, self.root)["changed"], [])

    def test_a_folder_that_goes_away_shows_as_missing(self):
        shutil.rmtree(self.work / "Boots")
        kept = self.records()["Boots"]["files"]
        done = local.check_linked(self.cfg, self.root)
        self.assertEqual(done["missing"], 1)
        self.assertEqual(self.records()["Boots"]["files"], kept, "its record kept: tags and sets with it")
        from hoard import downloads
        index = downloads.build_index(self.root, downloader.collect_catalog(self.cfg, self.root)[0])["assets"]
        boots = next(a for a in index if a["name"] == "Boots")
        self.assertEqual(downloads.problems([boots])[boots["tag_key"]], [{"kind": "folder"}], "its tile says so")

    def test_a_drive_thats_away_is_left_alone(self):
        with mock.patch.object(local.reach, "away", lambda folders, wait=None: set(folders)):
            done = local.check_linked(self.cfg, self.root)
        self.assertEqual((done["away"], done["checked"]), (3, 0))

    def test_only_the_keys_asked_for(self):
        (self.work / "Hair" / "new.png").write_bytes(b"new")
        (self.work / "Boots" / "new.png").write_bytes(b"new")
        key = next(k for k, r in downloader.Manifest(self.root / "Local").assets.items() if r["name"] == "Hair")
        self.assertEqual(local.check_linked(self.cfg, self.root, keys=[key])["changed"], ["Hair"])

    def test_the_scheduled_read(self):
        from hoard import jobs
        main, side = jobs.Jobs(self.cfg, None), jobs.Jobs(self.cfg, None, lane=jobs.SIDE)
        side.peers, main.peers = [main], [side]
        srv = mock.Mock(cfg=self.cfg, jobs=main, side_jobs=side)
        (self.work / "Hair" / "new.png").write_bytes(b"new")
        with self.jobs_held(srv.jobs):
            self.assertIsNone(linkdrop.tick(srv), "skipped while a task is using Local")
        self.assertNotIn("new.png", self.paths("Hair"))
        done = linkdrop.tick(srv)
        self.assertEqual(done["changed"], ["Hair"])
        srv.forget_index.assert_called_once()
        self.assertFalse(srv.jobs.busy.locked() or srv.side_jobs.busy.locked(), "both lanes let go")
        with mock.patch.dict(srv.cfg, {"features": {"local": False}}), \
                mock.patch("hoard.config.feature_on", return_value=False):
            self.assertIsNone(linkdrop.tick(srv), "not while Local is turned off")

    @staticmethod
    def jobs_held(lane):
        class Held:
            def __enter__(self):
                lane.busy.acquire()

            def __exit__(self, *a):
                lane.busy.release()
        return Held()


class TheServer(Base):
    """POST /api/local/where and /api/local/link."""

    def setUp(self):
        super().setUp()
        self.srv = server.AppServer(("127.0.0.1", 0), {**self.cfg, "setup_done": True}, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, path, body):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=30)
        c.request("POST", path, body=json.dumps(body),
                  headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    def test_where_the_window_said(self):
        self.srv.window_drops.note([str(self.work / "Hair"), str(self.work / "Hoodie")])
        status, data = self.call("/api/local/where", {"names": ["Hair", "Elsewhere"]})
        self.assertEqual(status, 200)
        self.assertEqual([f["path"] for f in data["folders"]], [str(self.work / "Hair")])
        self.assertEqual(data["unknown"], ["Elsewhere"], "the page asks you where that one is")
        status, data = self.call("/api/local/where", {"path": str(self.work)})
        self.assertEqual((data["folders"][0]["name"], data["folders"][0]["folders"]), ("Avatar stuff", 3))
        status, data = self.call("/api/local/where", {"path": str(self.root)})
        self.assertEqual((data["folders"], len(data["errors"])), ([], 1))
        self.assertEqual(self.call("/api/local/where", {})[0], 400)

    def test_link_is_a_task(self):
        self.assertEqual(self.call("/api/local/link", {"path": str(self.base / "nothing")})[0], 400, "said at once")
        status, data = self.call("/api/local/link", {"path": str(self.work), "depth": 1, "group": "Stuff"})
        self.assertEqual((status, data["ok"]), (200, True))
        for _ in range(200):
            if len(self.records() if (self.root / "Local" / "_manifest.json").is_file() else {}) == 3 \
                    and not self.srv.jobs.state.get("running") and not self.srv.side_jobs.state.get("running"):
                break
            time.sleep(0.05)
        self.assertEqual({r["group"] for r in self.records().values()}, {"Stuff"})



@unittest.skipUnless(BROWSER, "needs a Playwright browser")
class OnThePage(Base):
    """The page's side: a folder the window said where it is, linked as each folder inside it, kept in a folder of
    Local's; one it couldn't say, chosen by typing where it is, and linked already, so checked again."""

    def test_so_many_it_could_take_a_while(self):
        """Any number can be listed where they are: past 500, Hoard says first that it could take a while, both in Add to
        Local and for a folder dropped on it."""
        many = self.base / "Many"
        for n in range(502):
            (many / f"Pack {n:03}").mkdir(parents=True)
        srv = server.AppServer(("127.0.0.1", 0), {**self.cfg, "setup_done": True}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page, errors = browser.new_page(viewport={"width": 1200, "height": 900}), []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url())
            page.click('.apptabs a[href="/downloads"]')
            page.wait_for_function("() => APP.active === 'downloads' && DATA && DATA.version")
            page.click("#localAdd")
            dlg = page.locator("dialog.localadd[open]")
            page.fill("#localPath", str(many))
            page.keyboard.press("Enter")
            said = dlg.locator("#localPreview li.warn")   # (each folder in it, as it holds nothing else)
            said.wait_for()
            self.assertTrue(said.inner_text().startswith("That's 502 folders, so it could take a while."))
            self.assertEqual(dlg.locator("#localPreview li").last.inner_text(), "and 302 more")
            dlg.locator("#localCopy").check()
            dlg.locator("[role=alert]", has_text="more than 500 packages to copy").wait_for()
            self.assertTrue(dlg.locator("[data-localadd=go]").is_disabled())
            dlg.locator("input[name=laWay][value='0']").check()
            dlg.locator("[role=alert]").wait_for(state="detached")   # (one product, however many folders)
            self.assertTrue(dlg.locator("[data-localadd=go]").is_enabled())
            self.assertEqual(errors, [])
            browser.close()

    def test_dropped_folders(self):
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(self.base / "data")})
        env.start()
        self.addCleanup(env.stop)
        srv = server.AppServer(("127.0.0.1", 0), {**self.cfg, "setup_done": True, "ui": {"toured": True}}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def until(check, what):
            for _ in range(300):
                if check():
                    return
                time.sleep(0.05)
            self.fail(what)

        def recs():
            return self.records() if (self.root / "Local" / "_manifest.json").is_file() else {}
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url().replace("/#", "/downloads#store=Local&"))
            page.wait_for_function("() => typeof DATA === 'object' && DATA && Array.isArray(DATA.assets)")
            srv.window_drops.note([str(self.work)])   # (as the window says, for the drop)
            page.evaluate("() => { dropFoldersToLocal(['Avatar stuff']); }")
            dlg = page.locator("dialog.localadd[open]")
            dlg.locator(".la-found", has_text="Avatar stuff").wait_for()
            self.assertTrue(dlg.locator("input[name=laWay][value='1']").is_checked(), "only folders in it: each one")
            self.assertTrue(dlg.locator("#localLink").is_checked(), "linked, not copied")
            dlg.locator(".la-more summary").click()
            self.assertEqual(dlg.locator("#localGroup").input_value(), "Avatar stuff")
            dlg.locator("[data-localadd=go]").click()
            until(lambda: len(recs()) == 3, "each folder inside linked")
            dlg.wait_for(state="detached")
            self.assertEqual({r["group"] for r in recs().values()}, {"Avatar stuff"})
            # one the window couldn't say: typed, and linked already, so checked for changes now
            (self.work / "Hair" / "new.png").write_bytes(b"new")
            page.evaluate("() => { dropFoldersToLocal(['Elsewhere']); }")
            dlg.get_by_text("Where is Elsewhere?").wait_for()
            dlg.locator("#localPath").fill(str(self.work / "Hair"))
            page.keyboard.press("Enter")
            dlg.get_by_text("This folder is in Local already.").wait_for()
            self.assertTrue(dlg.locator("[data-localadd=go]").is_disabled())
            dlg.locator("[data-la=again]").click()
            until(lambda: "new.png" in self.paths("Hair"), "checked again")
            self.assertEqual(len(recs()), 3, "not added twice")
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
