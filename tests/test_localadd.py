"""Local's Add your own and its sync folder's button (ui/LocalAdd.svelte, ui/LocalSync.svelte): what Hoard makes of a folder
you choose before anything's added (hoard/localadd.py: one product, each folder in it, or each two levels down by who
made it), what's said of a folder that could be the sync folder (localsync.suggest and consider), one made for you, what
Refresh sync folder finds, and the pages' windows for both. Nothing you choose is changed by looking at it."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, explorer, local, localadd, localsync, places, server
from hoard.downloader import Manifest

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False


def make(root: Path, *files: str) -> Path:
    """Files (paths under root) with a byte in each, and their folders."""
    for f in files:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_bytes(b"x")
    return root


class Looking(IsolatedTestCase):
    """What a folder or file you chose is, and how it looks like it should be added."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "Hoard"
        self.root.mkdir()

    def look(self, folder: Path) -> dict:
        return localadd.look(self.root, str(folder))

    def test_how_it_looks_like_it_should_be_added(self):
        said = {}
        for name, files in {
                "a product": ("Hoodie.unitypackage", "Textures/a.png", "Read me.txt"),
                "a product in parts": ("Textures/a.png", "Materials/b.mat", "FBX/c.fbx", "Read me/d.txt"),
                "a product in folders of its own": ("Wings/Textures/a.png",),
                "products": ("Hoodie/h.unitypackage", "Hair/hair.fbx", "Hair/tex.png", "Boots/Textures/a.png", "Boots/Materials/b.mat", "links.url"),
                "products and loose packages": ("Hoodie/h.unitypackage", "Hair/hair.fbx", "Boots.zip"),
                "by who made them": ("Kitsu/Hoodie/h.unitypackage", "Kitsu/Hair/hair.fbx", "Moth/Boots/b.zip", "Moth/Tail/t.zip", "Moth/shop.url")}.items():
            said[name] = self.look(make(self.tmp / name, *files))["suggest"]
        self.assertEqual(said, {"a product": 0, "a product in parts": 0, "a product in folders of its own": 0, "products": 1,
                                "products and loose packages": 1, "by who made them": 2})

    def test_what_it_says_of_a_folder(self):
        folder = make(self.tmp / "VRChat", "Kitsu/Hoodie/h.unitypackage", "Kitsu/Hair/hair.fbx", "Moth/Boots/Deep/b.zip", "one.zip", "two.zip", "desktop.ini")
        before = sorted((str(p), p.stat().st_mtime_ns) for p in folder.rglob("*"))
        got = self.look(folder)
        self.assertEqual({k: got[k] for k in ("kind", "name", "folders", "files", "packages", "more", "whole", "linked", "inside_linked")},
                         {"kind": "folder", "name": "VRChat", "folders": 2, "files": 2, "packages": 2, "more": False, "whole": True, "linked": "", "inside_linked": 0})
        self.assertEqual(got["ways"], [{"depth": 1, "count": 2}, {"depth": 2, "count": 3}, {"depth": 3, "count": 1}])
        self.assertEqual(sorted((str(p), p.stat().st_mtime_ns) for p in folder.rglob("*")), before, "only looked at")
        local.add({**config.load_config(), "root": str(self.root)}, self.root, str(folder / "Kitsu" / "Hair"), copy=False)
        self.assertEqual(self.look(folder)["inside_linked"], 1)
        self.assertRegex(self.look(folder / "Kitsu" / "Hair")["linked"], "^Local/_linked/")
        file = self.look(folder / "one.zip")
        self.assertEqual((file["kind"], file["name"], file["size"], file["suggest"]), ("file", "one.zip", 1, 0))
        with self.assertRaises(ValueError):
            self.look(self.tmp / "nowhere")

    def test_one_with_the_downloads_folder_inside_is_never_added_whole(self):
        make(self.tmp, "Hoodie/h.zip", "Hoard/Booth/Kitsu/Coat/c.zip")
        got = self.look(self.tmp)
        self.assertEqual((got["whole"], got["suggest"], got["ways"][0]), (False, 1, {"depth": 1, "count": 1}), "and Hoard's own isn't counted")

    def test_a_folder_too_big_to_count_says_at_least(self):
        folder = make(self.tmp / "Many", *(f"p{n}/a/b.zip" for n in range(30)))
        with mock.patch.object(localadd, "LOOK_MOST", 40):
            got = self.look(folder)
        self.assertTrue(got["more"])
        self.assertEqual(got["ways"][0]["count"], 30)
        clock = iter(range(1000))
        self.assertTrue(localadd.look(self.root, str(folder), clock=lambda: next(clock))["more"], "nor for more than a few seconds")

    def test_what_you_typed_goes_with_what_is_added(self):
        cfg = {**config.load_config(), "root": str(self.root)}
        make(self.tmp / "Mine", "Hoodie/h.zip", "Hair/x.zip")
        local.link(cfg, self.root, str(self.tmp / "Mine" / "Hoodie"), 0, "Outfits", "Kitsu", name="Red hoodie", note="A commission")
        local.link(cfg, self.root, str(self.tmp / "Mine"), 1, "Mine", note="For Moth")
        recs = {r["name"]: r for r in Manifest(local.local_dir(self.root)).assets.values()}
        self.assertEqual({k: recs["Red hoodie"][k] for k in ("creator", "note", "group")}, {"creator": "Kitsu", "note": "A commission", "group": "Outfits"})
        self.assertEqual({k: recs["Hair"][k] for k in ("note", "group")}, {"note": "For Moth", "group": "Mine"})
        self.assertEqual(len(recs), 2, "the one that was there isn't added twice")


class ASyncFolder(IsolatedTestCase):
    """One suggested, said of before it's one, and made for you."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "Hoard"
        self.root.mkdir()
        self.cfg = {**config.load_config(), "root": str(self.root)}

    def test_suggested_and_made(self):
        suggested = localsync.suggest(self.cfg)
        self.assertEqual(Path(suggested), self.tmp / "Hoard Sync", "beside the downloads")
        self.assertFalse(Path(suggested).exists(), "only suggested")
        self.assertEqual(localsync.consider(self.cfg, suggested), {"new": True, "inside": 0})
        with self.assertRaisesRegex(ValueError, "isn't there"):
            localsync.check_folder(self.cfg, suggested)
        self.assertEqual(localsync.check_folder(self.cfg, suggested, make=True), Path(suggested))
        self.assertTrue(Path(suggested).is_dir())
        make(Path(suggested), "Hoodie/h.zip", "a.zip", ".hidden")
        self.assertEqual(localsync.consider(self.cfg, suggested), {"new": False, "inside": 2})

    def test_never_made_where_it_cant_be(self):
        for where, why in ((self.root / "Sync", "inside your downloads"), (self.tmp / "a" / "b", "one that's there"), (Path("Sync"), "full path")):
            with self.assertRaisesRegex(ValueError, why):
                localsync.check_folder(self.cfg, str(where), make=True)
            self.assertFalse(where.exists())
            self.assertIn("error", localsync.consider(self.cfg, str(where)))
        make(self.tmp, "file")
        with self.assertRaises(ValueError):
            localsync.check_folder(self.cfg, str(self.tmp / "file"), make=True)
        with mock.patch.object(localsync, "on_network", lambda p: True):
            self.assertRegex(localsync.consider(self.cfg, str(self.tmp / "New"))["error"], "network share")
            self.assertEqual(localsync.suggest(self.cfg), "", "nowhere to suggest")

    def test_one_of_settings_folders(self):
        self.assertNotIn("sync", [p["id"] for p in places.places(self.cfg)])
        self.cfg["local_sync"] = str(self.tmp / "Sync")
        self.assertIn({"id": "sync", "path": str(self.tmp / "Sync"), "exists": False}, [{k: p[k] for k in ("id", "path", "exists")} for p in places.places(self.cfg)])


class Served(IsolatedTestCase):
    """What the pages ask Hoard, and the pages."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "Hoard"
        self.root.mkdir()
        for name, value in (("here", lambda: True), ("where", lambda: "explorer"), ("apply", lambda *a, **k: {"icon": True, "menu": True})):
            stand = mock.patch.object(explorer, name, value)
            stand.start()
            self.addCleanup(stand.stop)
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.root), "setup_done": True, "ui": {"toured": True}},
                                    lan=False, config_path=self.tmp / "config.json")
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def post(self, path: str, body: dict) -> tuple[int, dict]:
        from hoard.safety import ACCESS_HEADER
        req = urllib.request.Request(self.srv.url + path, data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key, "Origin": self.srv.url.rstrip("/")})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            with e:
                return e.code, json.loads(e.read())

    def settled(self) -> None:
        """Every task done."""
        for _ in range(400):
            if not any(lane.state["running"] or lane.state["queue"] for lane in (self.srv.jobs, self.srv.side_jobs)):
                return
            time.sleep(0.05)
        self.fail("still running")

    def test_what_it_answers(self):
        mine = make(self.tmp / "Mine", "Hoodie/h.zip", "Hair/x.fbx")
        status, got = self.post("api/local/look", {"path": str(mine)})
        self.assertEqual((status, got["suggest"], got["copy"]), (200, 1, False))
        self.assertEqual(self.post("api/local/look", {"path": str(self.tmp / "nowhere")})[0], 400)
        # copied into Hoard, in a folder of Local's: and copying is what's offered next
        self.assertEqual(self.post("api/local/add", {"path": str(mine), "copy": True, "depth": 1, "group": "Mine"})[0], 200)
        self.settled()
        recs = Manifest(local.local_dir(self.root)).assets.values()
        self.assertEqual(sorted((r["name"], r["group"], "location" in r) for r in recs), [("Hair", "Mine", False), ("Hoodie", "Mine", False)])
        self.assertTrue(self.post("api/local/look", {"path": str(mine)})[1]["copy"])
        other = make(self.tmp / "Other", "a.zip")
        self.post("api/local/link", {"path": str(other), "depth": 0, "chosen": True, "name": "Else"})
        self.settled()
        self.assertFalse(self.post("api/local/look", {"path": str(mine)})[1]["copy"])
        self.assertIn("Else", [r["name"] for r in Manifest(local.local_dir(self.root)).assets.values()])
        self.srv.cfg["ui"] = {**self.srv.cfg.get("ui", {}), "features": {"local": False}}
        self.assertEqual(self.post("api/local/look", {"path": str(mine)})[0], 409, "Local turned off")

    def test_the_sync_folder(self):
        said = self.post("api/local/sync", {})[1]
        self.assertEqual((said["folder"], Path(said["suggest"]).name), ("", "Hoard Sync"))
        self.assertEqual(self.post("api/local/sync", {"consider": said["suggest"]})[1]["place"], {"new": True, "inside": 0})
        self.assertEqual(self.srv.cfg.get("local_sync"), "", "asking changes nothing")
        self.assertEqual(self.post("api/local/sync", {"folder": said["suggest"]})[0], 400, "not made unless it's asked for")
        status, got = self.post("api/local/sync", {"folder": said["suggest"], "make": True, "explorer": False})
        self.assertEqual((status, got["folder"], got["explorer"]["on"], got["found"]["count"]), (200, said["suggest"], False, 0))
        sync = make(Path(said["suggest"]), "Old/a.fbx", "New.zip")
        for p in (sync / "Old", sync / "Old" / "a.fbx"):
            os.utime(p, (time.time() - 100,) * 2)
        found = self.post("api/local/sync", {"look": True})[1]["found"]
        self.assertEqual(found, {"added": ["Old"], "count": 1, "waiting": ["New.zip"], "tasks": 0}, "what changed a moment ago may still be copying")

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_the_button_in_local(self):
        """With no sync folder, Local's button says what one is and makes it; then it refreshes it, and says what it did."""
        make(self.tmp / "Mine", "a.zip")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page, errors = browser.new_page(viewport={"width": 1280, "height": 900}), []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url().replace("/#", "/downloads#store=Local&"))
            page.locator("#empty [data-local-do=sync]", has_text="Set up a sync folder").click()
            dlg = page.locator("dialog.localsync[open]")
            dlg.get_by_text("Or right-click anything to send it to Hoard").wait_for()
            self.assertIn("On Windows 11 it's under Show more options.", dlg.inner_text())
            dlg.get_by_text("It isn't there yet, so Hoard makes it.").wait_for()
            page.locator("dialog.localsync[open] footer button", has_text="Not now").click()
            dlg.wait_for(state="detached")
            self.assertEqual((self.srv.cfg.get("local_sync"), (self.tmp / "Hoard Sync").exists()), ("", False), "nothing without your yes")
            page.click("#empty [data-local-do=sync]")
            dlg.locator("#syncNew").fill(str(self.root))
            dlg.get_by_text("The sync folder can't be inside your downloads").wait_for()
            self.assertTrue(dlg.locator("[data-localsync=go]").is_disabled())
            dlg.locator("#syncNew").fill(str(self.tmp / "Mine"))
            dlg.get_by_text("with 1 thing in it. It's added to Local too.").wait_for()
            dlg.locator("#syncNew").fill(str(self.tmp / "Send to Hoard"))
            dlg.get_by_text("It isn't there yet, so Hoard makes it.").wait_for()
            dlg.locator("[data-ls=open]").uncheck()
            dlg.locator("[data-localsync=go]").click()
            dlg.wait_for(state="detached")
            page.get_by_text("Your sync folder is ready.").wait_for()
            sync = self.tmp / "Send to Hoard"
            self.assertEqual((self.srv.cfg["local_sync"], sync.is_dir()), (str(sync), True))
            make(sync, "Hoodie/h.fbx", "Late.zip")
            for p in (sync / "Hoodie", sync / "Hoodie" / "h.fbx"):
                os.utime(p, (time.time() - 100,) * 2)
            page.locator("#empty [data-local-do=sync]", has_text="Refresh sync folder").click()
            page.locator("#toast", has_text="Added Hoodie from your sync folder. Late.zip changed a moment ago").wait_for()
            page.locator("#grid .slot", has_text="Hoodie").wait_for()
            self.assertEqual(page.locator("#viewBar [data-local-do=open]").inner_text(), str(sync))
            os.utime(sync / "Late.zip", (time.time() - 100,) * 2)
            page.click("#viewBar [data-local-do=sync]")
            page.locator("#toast", has_text="Added Late.zip from your sync folder.").wait_for()
            page.click("#viewBar [data-local-do=sync]")
            page.locator("#toast", has_text="Nothing new in your sync folder.").wait_for()
            # what wasn't added is said beside the folder, with why
            with mock.patch.object(localsync, "MAX_FILE", 3):
                (sync / "big.png").write_bytes(b"12345")
                os.utime(sync / "big.png", (time.time() - 100,) * 2)
                page.click("#viewBar [data-local-do=sync]")
                page.locator("#viewBar [data-local-do=skipped]", has_text="1 thing in it wasn't added").click()
            page.locator("dialog[open]", has_text="It's over 800 MB.").wait_for()
            page.keyboard.press("Escape")
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
