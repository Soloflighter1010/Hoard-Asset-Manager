"""Issue #479: Local's folders, as Projects' are: made, renamed and taken away; one or several products put in one and
taken out again. A folder is only a name a product keeps: its files, copied in or listed where they are, never move,
taking a folder away leaves what's in it in Local, and it all lasts across restarts and is found by search."""
from __future__ import annotations

import base64
import http.client
import json
import os
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, downloader, local, server
from hoard.safety import ACCESS_HEADER

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False


class Folders(IsolatedTestCase):
    """local.set_group and local.rename_group, and the catalog that shows them."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = self.base / "Hoard"
        self.root.mkdir()
        mine = self.base / "Work" / "Skins"
        mine.mkdir(parents=True)
        (mine / "skin.png").write_bytes(b"png!")
        (self.base / "Hat.unitypackage").write_bytes(b"hat")
        self.cfg = {**config.load_config(), "root": str(self.root)}
        self.linked = local.add(self.cfg, self.root, str(mine), copy=False)          # (listed where it is)
        self.copied = local.add(self.cfg, self.root, str(self.base / "Hat.unitypackage"), copy=True)
        self.folders = ["Local/" + self.linked["folder"], "Local/" + self.copied["folder"]]

    def catalog(self) -> dict:
        return {e["name"]: e for e in downloader.collect_catalog(self.cfg, self.root)[0]}

    def index(self) -> dict:
        """The page's list (downloads.build_index), by name."""
        from hoard import downloads
        return {a["name"]: a for a in downloads.build_index(self.root, downloader.collect_catalog(self.cfg, self.root)[0])["assets"]}

    def records(self) -> dict:
        return {r["name"]: r for r in downloader.Manifest(self.root / "Local").assets.values()}

    def test_put_in_taken_out_renamed_and_taken_away(self):
        where = {n: (r.get("location"), r["folder"]) for n, r in self.records().items()}
        self.assertEqual(local.set_group(self.root, self.folders, "  Textures  "), 2)
        self.assertEqual({n: r.get("group") for n, r in self.records().items()}, {"Skins": "Textures", "Hat": "Textures"},
                         "kept on its record: it lasts")
        self.assertEqual({n: a["group"] for n, a in self.index().items()}, {"Skins": "Textures", "Hat": "Textures"}, "on the page")
        self.assertEqual([e.get("group") for e in self.catalog().values()], [None, None],
                         "never in catalog.json (Hoard for Unity reads it, to its schema): each still listed there")
        self.assertEqual(local.set_group(self.root, self.folders, "Textures"), 0, "already in it")
        self.assertEqual(local.set_group(self.root, self.folders[1:], ""), 1, "one taken out again")
        self.assertNotIn("group", self.records()["Hat"])
        self.assertEqual(local.rename_group(self.root, "Textures", "Materials"), 1)
        self.assertEqual(self.records()["Skins"]["group"], "Materials")
        self.assertEqual(local.rename_group(self.root, "Materials", ""), 1, "taken away")
        self.assertEqual([r.get("group") for r in self.records().values()], [None, None], "what was in it stays in Local")
        self.assertEqual({n: (r.get("location"), r["folder"]) for n, r in self.records().items()}, where,
                         "its files, copied or listed where they are, never moved")
        self.assertTrue((self.base / "Work" / "Skins" / "skin.png").is_file())

    def test_the_sync_folders_mark_reaches_the_page(self):
        """Issue #388's mark (taken out of the Local sync folder) is kept on Local's record alone, as a folder is: it
        reaches the page from there (catalog.json never carried it, so its badge never showed)."""
        manifest = downloader.Manifest(self.root / "Local")
        next(r for r in manifest.assets.values() if r["name"] == "Hat")["sync_gone"] = True
        manifest.save()
        self.assertEqual({n: a["sync_gone"] for n, a in self.index().items()}, {"Skins": False, "Hat": True})

    def test_names_and_what_isnt_locals(self):
        self.assertEqual(local.group_name("x" * 100), "x" * local.MAX_GROUP)
        self.assertEqual(local.group_name("a\nb"), "a b")
        self.assertEqual(local.group_name(None), "")
        self.assertEqual(local.set_group(self.root, ["Booth/Kitsu/Rusk", 42, "Local/nope"], "Textures"), 0)
        self.assertEqual(local.rename_group(self.root, "", "Anything"), 0)


class TheServer(IsolatedTestCase):
    """POST /api/local/group and /api/local/group-rename, and /api/assets after."""

    def setUp(self):
        Folders.setUp(self)
        self.srv = server.AppServer(("127.0.0.1", 0), {**self.cfg, "setup_done": True}, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=30)
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    def groups(self) -> dict:
        return {a["name"]: a["group"] for a in self.call("GET", "/api/assets")[1]["assets"] if a["store"] == "Local"}

    def test_through_the_server(self):
        self.assertEqual(self.call("POST", "/api/local/group", {"folders": self.folders, "group": "Textures"}), (200, {"ok": True, "changed": 2}))
        self.assertEqual(self.groups(), {"Skins": "Textures", "Hat": "Textures"})
        self.assertEqual(self.call("POST", "/api/local/group-rename", {"from": "Textures", "to": "Mats"})[1]["changed"], 2)
        self.assertEqual(self.groups(), {"Skins": "Mats", "Hat": "Mats"})
        self.assertEqual(self.call("POST", "/api/local/group-rename", {"from": "Mats", "to": ""})[1]["changed"], 2)
        self.assertEqual(self.groups(), {"Skins": "", "Hat": ""})
        for body in ({"folders": [], "group": "x"}, {"folders": "x"}):
            self.assertEqual(self.call("POST", "/api/local/group", body)[0], 400)
        self.assertEqual(self.call("POST", "/api/local/group-rename", {"from": "", "to": "x"})[0], 400)
        with mock.patch.dict(self.srv.side_jobs.state, {"running": True, "task": "add-local"}):
            self.assertEqual(self.call("POST", "/api/local/group", {"folders": self.folders, "group": "x"})[0], 409,
                             "never while Local's changing")


@unittest.skipUnless(BROWSER, "needs a Playwright browser")
class OnThePage(IsolatedTestCase):
    """Local's folders in its filters: made from a selection, chosen, found by search, renamed and taken away."""

    def test_folders_in_local(self):
        Folders.setUp(self)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(self.base / "data")})
        env.start()
        self.addCleanup(env.stop)
        srv = server.AppServer(("127.0.0.1", 0), {**self.cfg, "setup_done": True, "ui": {"toured": True}}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url().replace("/#", "/downloads#store=Local&"))
            page.locator("#grid .slot", has_text="Skins").wait_for()
            self.assertTrue(page.locator("#localFolders").is_hidden(), "no folders yet: nothing shown")
            # both chosen, then a new folder for them, from the right-click menu
            page.locator("#grid .slot", has_text="Skins").click(modifiers=["Control"])
            page.locator("#grid .slot", has_text="Hat").click(modifiers=["Control"])
            page.locator("#grid .slot", has_text="Hat").click(button="right")
            page.locator(".selmenu, [role=menu]").get_by_text("New folder...").click()
            page.fill("dialog[open] #askName", "Textures")
            page.keyboard.press("Enter")
            side = page.locator("#localFolders")
            side.locator("[data-lgroup='Textures']").wait_for()
            self.assertIn("2", side.locator("[data-lgroup='Textures'] .n").inner_text())
            # search finds them by the folder's name
            page.fill("#q", "textures")
            page.locator("#grid .slot", has_text="Skins").wait_for()
            self.assertEqual(page.locator("#grid .slot").count(), 2)
            page.fill("#q", "")
            # renamed, from its right-click; chosen, it shows only what's in it
            side.locator("[data-lgroup='Textures']").click(button="right")
            page.get_by_text("Rename folder...").click()
            page.fill("dialog[open] #askName", "Materials")
            page.keyboard.press("Enter")
            side.locator("[data-lgroup='Materials']").click()
            page.wait_for_function("() => location.hash.includes('folder=Materials')")
            self.assertEqual(page.locator("#grid .slot").count(), 2)
            self.assertEqual({r.get("group") for r in Folders.records(self).values()}, {"Materials"}, "kept, for a restart")
            # taken away: what was in it stays in Local
            side.locator("[data-lgroup='Materials']").click(button="right")
            page.get_by_text("Take what's in it out").click()
            side.wait_for(state="hidden")
            self.assertEqual(page.locator("#grid .slot").count(), 2)
            self.assertEqual({r.get("group") for r in Folders.records(self).values()}, {None})
            self.assertEqual(errors, [])
            browser.close()

    def test_folder_tiles_in_all_of_local(self):
        """All of Local shown, each folder is a tile at the start of the grid, as Projects' are, with what's in it inside it
        and only the rest loose beside it: chosen, it opens; a product dropped on it goes in it; its right-click is the
        folder's; Select all takes only the products shown; a search shows the products again."""
        Folders.setUp(self)
        (self.root / Folders.index(self)["Skins"]["thumb"]).write_bytes(base64.b64decode(   # (its picture, one that draws)
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="))
        (self.base / "Bag.unitypackage").write_bytes(b"bag")
        local.add(self.cfg, self.root, str(self.base / "Bag.unitypackage"), copy=True)
        self.assertEqual(local.set_group(self.root, self.folders, "Textures"), 2)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(self.base / "data")})
        env.start()
        self.addCleanup(env.stop)
        srv = server.AppServer(("127.0.0.1", 0), {**self.cfg, "setup_done": True, "ui": {"toured": True}}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url().replace("/#", "/downloads#store=Local&"))
            tile = page.locator("#grid .lf-tile[data-lgroup='Textures']")
            tile.wait_for()
            self.assertEqual(tile.get_attribute("aria-label"), "Folder Textures, 2 products")
            self.assertIn("2", tile.locator(".cr").inner_text())
            self.assertEqual(tile.locator(".papers i").count(), 2, "what's in it tucked into it")
            self.assertEqual(page.locator("#grid .slot").count(), 1, "only what's in no folder is loose")
            self.assertTrue(page.locator("#grid .slot", has_text="Bag").is_visible())
            self.assertTrue(page.evaluate("""() => !!(document.querySelector('#grid .lf-tile').compareDocumentPosition(
                document.querySelector('#grid .slot')) & Node.DOCUMENT_POSITION_FOLLOWING)"""), "the folders come first")
            self.assertTrue(page.locator("#empty").is_hidden())
            # Select all: the products shown, not what's in the folder's tile
            page.locator("#grid .slot", has_text="Bag").click(modifiers=["Control"])
            page.keyboard.press("Control+a")
            self.assertEqual(page.evaluate("() => sel.ids.size"), 1)
            page.evaluate("() => clearSelection()")
            # its right-click is the folder's, not a product's
            tile.click(button="right")
            page.get_by_text("Rename folder...").wait_for()
            self.assertEqual(page.get_by_text("Take what's in it out").count(), 1)
            page.keyboard.press("Escape")
            # a product dropped on it goes in it, and is no longer chosen (it's out of sight)
            page.locator("#grid .slot", has_text="Bag").click(modifiers=["Control"])
            page.locator("#grid .slot", has_text="Bag").drag_to(tile)
            page.wait_for_function("() => !document.querySelector('#grid .slot')")
            self.assertEqual(tile.get_attribute("aria-label"), "Folder Textures, 3 products")
            self.assertEqual({r.get("group") for r in Folders.records(self).values()}, {"Textures"})
            self.assertEqual(page.evaluate("() => sel.ids.size"), 0)
            # a product chosen that's in a folder is shown, so the folders aren't tiles while it is
            page.fill("#q", "skins")
            page.locator("#grid .slot", has_text="Skins").click(modifiers=["Control"])
            page.fill("#q", "")
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 3")
            self.assertEqual(page.locator("#grid .lf-tile").count(), 0)
            page.click("#bulkDone")
            tile.wait_for()
            # an 18+ picture in it is blurred as on its own tile, a still of it too (Pause animations); what's wrong
            # with what's in it is said on it
            page.evaluate("""() => { for (const a of DATA.assets) if (a.name === 'Skins') { a.adult = true; a.problems = [{ kind: 'folder' }]; }
                                     render(); }""")
            picture = tile.locator(".pic.adult img")
            picture.wait_for()
            self.assertIn("blur", picture.evaluate("img => getComputedStyle(img).filter"))
            self.assertEqual(tile.get_attribute("aria-label"), "Folder Textures, 3 products, problems inside")
            self.assertIn("problems inside", tile.locator(".cr").inner_text())
            page.evaluate("() => applyDisplay({ pause_animations: true })")
            still = tile.locator(".pic.adult canvas.still")
            still.wait_for()
            self.assertIn("blur", still.evaluate("c => getComputedStyle(c).filter"))
            page.evaluate("() => applyDisplay({ pause_animations: false })")
            # a search shows the products themselves, wherever they are
            page.fill("#q", "bag")
            page.locator("#grid .slot", has_text="Bag").wait_for()
            self.assertEqual(page.locator("#grid .lf-tile").count(), 0)
            page.fill("#q", "")
            tile.wait_for()
            # chosen, it shows only what's in it, as its place in the filters does
            tile.click()
            page.wait_for_function("() => location.hash.includes('folder=Textures')")
            self.assertEqual(page.locator("#grid .slot").count(), 3)
            self.assertEqual(page.locator("#grid .lf-tile").count(), 0)
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
