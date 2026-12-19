"""Issue #456: files dropped on Hoard's window from a file manager, added to Local. The page sends each in, a part at a
time; Hoard keeps them in its staging folder until you say to add them, then each becomes a product of its own in
Local, with its name and, if you gave one, its page on a store. What you don't add is deleted; the files you dropped
are never touched."""
from __future__ import annotations

import base64
import hashlib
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
from hoard import config, downloader, dropped, local, server
from hoard.safety import ACCESS_HEADER

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False

ZIP = b"PK\x03\x04" + bytes(range(256)) * 40


def b64(data: bytes) -> str:
    """Bytes as the page sends them."""
    return base64.b64encode(data).decode("ascii")


class Staging(IsolatedTestCase):
    """hoard/dropped.py: a file taken in a part at a time, then taken for adding, or cancelled."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(lambda: dropped.cancel(list(dropped._SENT)))

    def test_parts_in_order_and_the_same_part_again(self):
        token = dropped.start(self.root, "Fox Kit.zip", len(ZIP))
        self.assertEqual(dropped.part(token, 0, b64(ZIP[:6000])), 6000)
        self.assertEqual(dropped.part(token, 0, b64(ZIP[:6000])), 6000, "the same part sent again is fine")
        self.assertEqual(dropped.part(token, 3000, b64(ZIP[3000:7000])), 7000, "one that overlaps adds what's new")
        with self.assertRaises(ValueError):
            dropped.part(token, 9000, b64(ZIP[9000:]))   # (a gap)
        with self.assertRaises(ValueError):
            dropped.taken([token])   # (not all in yet)
        self.assertEqual(dropped.part(token, 7000, b64(ZIP[7000:])), len(ZIP))
        with self.assertRaises(ValueError):
            dropped.part(token, len(ZIP), b64(b"more"))   # (past its size)
        [got] = dropped.taken([token])
        self.assertEqual((got["name"], got["path"].read_bytes()), ("Fox Kit.zip", ZIP))
        self.assertTrue(dropped.is_staged(self.root, got["path"]))
        with self.assertRaises(ValueError):
            dropped.part(token, 0, b64(ZIP[:10]))   # (taken: no longer being sent)

    def test_taken_all_or_none_and_cancel_deletes(self):
        whole, part_way = dropped.start(self.root, "a.zip", 3), dropped.start(self.root, "b.zip", 3)
        dropped.part(whole, 0, b64(b"abc"))
        dropped.part(part_way, 0, b64(b"a"))
        with self.assertRaises(ValueError):
            dropped.taken([whole, part_way])
        with self.assertRaises(ValueError):
            dropped.taken([whole, whole])
        self.assertEqual(len(list(dropped.staging(self.root).iterdir())), 2, "nothing was taken")
        self.assertEqual(dropped.cancel([whole, part_way, "not-one"]), 2)
        self.assertEqual(list(dropped.staging(self.root).iterdir()), [])

    def test_names_sizes_and_room(self):
        self.assertEqual(dropped.file_name("C:\\Users\\me\\Downloads\\Fox Kit.zip"), "Fox Kit.zip")
        self.assertEqual(dropped.file_name("../../evil.zip"), "evil.zip")
        self.assertEqual(dropped.file_name("CON.zip"), "_CON.zip")
        self.assertEqual(dropped.file_name('a<b>:"c".zip'), "a_b___c_.zip")
        for bad in ("", "..", "/", "  "):
            with self.assertRaises(ValueError):
                dropped.file_name(bad)
        for size in (-1, "3", True, None, dropped.MOST + 1):
            with self.assertRaises(ValueError):
                dropped.start(self.root, "a.zip", size)
        with mock.patch.object(dropped.shutil, "disk_usage", lambda p: mock.Mock(free=dropped.ROOM + 10)):
            with self.assertRaises(ValueError) as said:
                dropped.start(self.root, "big.zip", 100)
        self.assertIn("isn't room for big.zip", str(said.exception))
        token = dropped.start(self.root, "empty.txt", 0)
        self.assertEqual(dropped.taken([token])[0]["size"], 0, "an empty file is a file")

    def test_bad_parts_are_refused(self):
        token = dropped.start(self.root, "a.zip", 10)
        for at, data in ((0, "not base64!"), (-1, b64(b"a")), (True, b64(b"a")), ("0", b64(b"a")), (0, 42), (0, "")):
            with self.subTest(at=at, data=data), self.assertRaises(ValueError):
                dropped.part(token, at, data)
        with self.assertRaises(ValueError):
            dropped.part("nope", 0, b64(b"a"))

    def test_left_from_an_earlier_run_is_tidied(self):
        folder = dropped.staging(self.root)
        folder.mkdir()
        old, fresh = folder / ("a" * 32 + ".part"), folder / ("b" * 32 + ".part")
        old.write_bytes(b"x")
        fresh.write_bytes(b"x")
        os.utime(old, (time.time() - dropped.STALE - 60,) * 2)
        token = dropped.start(self.root, "c.zip", 1)
        self.assertFalse(old.exists(), "a send that never finished, long ago")
        self.assertTrue(fresh.exists(), "one that may still be added (a task waiting its turn) is kept")
        dropped.cancel([token])

    def test_only_its_own_files_are_staged(self):
        folder = dropped.staging(self.root)
        folder.mkdir()
        mine = folder / ("0" * 32 + ".part")
        mine.write_bytes(b"x")
        self.assertTrue(dropped.is_staged(self.root, mine))
        other = self.root / "Booth" / ("0" * 32 + ".part")
        other.parent.mkdir()
        other.write_bytes(b"x")
        for path in (other, folder / "notes.part", folder / ("0" * 32 + ".zip"), folder / ("f" * 32 + ".part"), "", None):
            with self.subTest(path=path):
                self.assertFalse(dropped.is_staged(self.root, path))
        if hasattr(os, "symlink"):
            link = folder / ("1" * 32 + ".part")
            os.symlink(other, link)
            self.assertFalse(dropped.is_staged(self.root, link), "never a link to a file elsewhere")

    @unittest.skipUnless(hasattr(os, "symlink") and os.name != "nt", "needs symlinks")
    def test_a_staging_folder_that_is_a_link_is_never_used(self):
        elsewhere = self.root / "elsewhere"
        elsewhere.mkdir()
        old = elsewhere / "old.txt"
        old.write_bytes(b"keep")
        os.utime(old, (time.time() - dropped.STALE - 60,) * 2)
        os.symlink(elsewhere, dropped.staging(self.root))
        with self.assertRaises(ValueError):
            dropped.start(self.root, "a.zip", 1)
        self.assertEqual(old.read_bytes(), b"keep", "nothing tidied through the link")
        planted = elsewhere / ("2" * 32 + ".part")
        planted.write_bytes(b"x")
        self.assertFalse(dropped.is_staged(self.root, dropped.staging(self.root) / planted.name))


class AddDropped(IsolatedTestCase):
    """local.add_dropped: a staged file moved into Local, as a product of its own."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.cfg = {**config.load_config(), "root": str(self.root)}

    def staged(self, data: bytes) -> Path:
        token = dropped.start(self.root, "x.zip", len(data))
        dropped.part(token, 0, b64(data))
        return dropped.taken([token])[0]["path"]

    def test_moved_in_with_its_name_and_page(self):
        path = self.staged(ZIP)
        rec = local.add_dropped(self.cfg, self.root, path, "Fox Kit v2.zip", page=("booth", "https://booth.pm/ja/items/123"))
        self.assertFalse(path.exists(), "moved, not copied")
        self.assertEqual((rec["name"], rec["creator"], rec["page_store"], rec["page"]),
                         ("Fox Kit v2", "You", "booth", "https://booth.pm/ja/items/123"))
        [f] = rec["files"].values()
        self.assertEqual((f["path"], f["size"], f["sha256"]), ("Fox Kit v2.zip", len(ZIP), hashlib.sha256(ZIP).hexdigest()))
        there = downloader.rel_to_path(local.local_dir(self.root), rec["folder"]) / "Fox Kit v2.zip"
        self.assertEqual(there.read_bytes(), ZIP)
        self.assertIn(rec["key"], downloader.Manifest(local.local_dir(self.root)).assets, "saved")
        rec2 = local.add_dropped(self.cfg, self.root, self.staged(b"two"), "Fox Kit v2.zip", "Second", "Kitsu", "mine")
        self.assertEqual((rec2["name"], rec2["creator"], rec2["note"]), ("Second", "Kitsu", "mine"))
        self.assertNotEqual(rec2["folder"], rec["folder"])

    def test_a_name_that_cant_be_used_leaves_nothing(self):
        path = self.staged(b"abc")
        with self.assertRaises(ValueError):
            local.add_dropped(self.cfg, self.root, path, "../out.zip")
        self.assertFalse(path.exists(), "the staged copy is deleted either way")
        self.assertEqual(downloader.Manifest(local.local_dir(self.root)).assets, {}, "no record")
        self.assertFalse((self.root / "out.zip").exists())


class TheServer(IsolatedTestCase):
    """POST /api/local/drop, and the add-local task that adds them."""

    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.root = tmp / "dl"
        self.root.mkdir()
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.root), "setup_done": True},
                                    lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, body):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request("POST", "/api/local/drop", body=json.dumps(body),
                  headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    def send(self, name, data):
        status, got = self.call({"action": "start", "name": name, "size": len(data)})
        self.assertEqual(status, 200, got)
        for at in range(0, len(data), 5000):
            self.assertEqual(self.call({"action": "part", "token": got["token"], "at": at, "data": b64(data[at:at + 5000])})[0], 200)
        return got["token"]

    def added(self, count):
        """Local's records once its task has added count of them."""
        for _ in range(200):
            assets = downloader.Manifest(local.local_dir(self.root)).assets
            idle = not any(lane.state["running"] or lane.state["queue"] for lane in (self.srv.jobs, self.srv.side_jobs))
            if len(assets) >= count and idle:
                return assets
            time.sleep(0.05)
        self.fail(f"Local has {len(assets)}")

    def test_sent_then_added_each_with_its_page(self):
        fox, hat = self.send("Fox Kit.zip", ZIP), self.send("Hat.unitypackage", b"hat")
        status, said = self.call({"action": "add", "files": [
            {"token": fox, "name": "", "link": "booth.pm/ja/items/42", "creator": "Kitsu"},
            {"token": hat, "name": "Hat for Fox", "link": "", "creator": "Kitsu", "note": "the blue one"}]})
        self.assertEqual((status, said.get("ok")), (200, True), said)
        assets = sorted(self.added(2).values(), key=lambda r: r["name"])
        self.assertEqual([(r["name"], r["creator"], r.get("page"), r.get("note")) for r in assets],
                         [("Fox Kit", "Kitsu", "https://booth.pm/ja/items/42", None), ("Hat for Fox", "Kitsu", None, "the blue one")])
        self.assertEqual(list(dropped.staging(self.root).iterdir()), [], "nothing left waiting")
        done = next(h for h in reversed(self.srv.side_jobs.history + self.srv.jobs.history) if h["task"] == "add-local")
        self.assertEqual(done["message"], "Added 2 files to Local.")

    def test_a_link_that_isnt_a_stores_is_said_and_nothing_is_added(self):
        fox = self.send("Fox Kit.zip", ZIP)
        status, said = self.call({"action": "add", "files": [{"token": fox, "link": "https://example.com/fox"}]})
        self.assertEqual(status, 400)
        self.assertEqual(said["link"], "https://example.com/fox")
        self.assertIn("isn't a product's page", said["error"])
        # nor a Jinxxy page, while Hoard waits for Jinxxy to say whether it may keep links to its pages
        status, said = self.call({"action": "add", "files": [{"token": fox, "link": "https://jinxxy.com/kitsu/fox"}]})
        self.assertEqual((status, said["link"]), (400, "https://jinxxy.com/kitsu/fox"))
        self.assertIn("waits for Jinxxy", said["error"])
        # put right, the same file (still sent in) is added
        self.assertEqual(self.call({"action": "add", "files": [{"token": fox, "link": "https://kitsu.booth.pm/items/42"}]})[0], 200)
        [rec] = self.added(1).values()
        self.assertEqual(rec["page"], "https://kitsu.booth.pm/items/42")

    def test_cancel_and_bad_requests(self):
        fox = self.send("Fox Kit.zip", ZIP)
        self.assertEqual(self.call({"action": "cancel", "tokens": [fox]}), (200, {"ok": True, "gone": 1}))
        self.assertEqual(list(dropped.staging(self.root).iterdir()), [])
        self.assertEqual(self.call({"action": "add", "files": [{"token": fox}]})[0], 400, "cancelled: gone")
        for body in ({"action": "nope"}, {"action": "add", "files": []}, {"action": "add", "files": "x"},
                     {"action": "add", "files": [1]}, {"action": "start", "name": "", "size": 1}):
            with self.subTest(body=body):
                self.assertEqual(self.call(body)[0], 400)

    def test_a_task_only_moves_a_staged_file(self):
        """A task read back from the queue file names only Hoard's own staging folder's files: anything else is left."""
        mine = self.root / "mine.zip"
        mine.write_bytes(b"keep")
        with mock.patch.object(self.srv.side_jobs, "_set"), mock.patch.object(self.srv.side_jobs, "on_download_done"):
            self.srv.side_jobs._add_dropped([{"path": str(mine), "file": "mine.zip"}, "nonsense"])
        self.assertEqual(mine.read_bytes(), b"keep")
        self.assertEqual(downloader.Manifest(local.local_dir(self.root)).assets, {})


@unittest.skipUnless(BROWSER, "needs a Playwright browser")
class InTheWindow(IsolatedTestCase):
    """A .zip dropped on the Library, and on Local: Add to Local's window, its name and page, and Local after."""

    DROP = """([files, where]) => {
        const dt = new DataTransfer();
        for (const [name, bytes] of files) dt.items.add(new File([new Uint8Array(bytes)], name));
        const at = document.querySelector(where);
        for (const kind of ["dragenter", "dragover", "drop"])
            at.dispatchEvent(new DragEvent(kind, {bubbles: true, cancelable: true, dataTransfer: dt}));
    }"""

    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        self.root = tmp / "dl"
        self.root.mkdir()
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.root), "setup_done": True,
                                                      "ui": {"toured": True}}, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def local(self):
        return downloader.Manifest(local.local_dir(self.root)).assets

    def test_dropped_on_the_library_then_on_local(self):
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => document.title.startsWith('Hoard')")
            page.locator("main").wait_for()
            page.evaluate(self.DROP, [[["Fox Kit.zip", list(ZIP)], ["Hat.unitypackage", [1, 2, 3]]], "main"])
            dlg = page.locator("dialog.localdrop")
            dlg.wait_for()
            self.assertIn("Add these 2 files to Local?", dlg.inner_text())
            self.assertEqual(dlg.locator(".ld-name").evaluate_all("els => els.map(e => e.value)"), ["Fox Kit", "Hat"],
                             "each named after its file")
            dlg.locator(".ld-file[data-file='Hat.unitypackage'] .ld-x").click()   # (left out)
            dlg.locator(".ld-link").fill("https://example.com/not-a-store")
            dlg.locator("[data-localdrop=go]").click()
            dlg.locator(".ld-said", has_text="isn't a product's page").wait_for()
            self.assertEqual(dlg.locator(".ld-link").get_attribute("aria-invalid"), "true")
            self.assertEqual(self.local(), {}, "nothing added while a link is wrong")
            dlg.locator(".ld-link").fill("https://booth.pm/en/items/4242")
            dlg.locator(".ld-creator").fill("Kitsu")
            dlg.locator("[data-localdrop=go]").click()
            dlg.wait_for(state="detached")
            page.locator("#toast", has_text="Added Fox Kit to Local.").wait_for(timeout=20000)
            [rec] = self.local().values()
            self.assertEqual((rec["name"], rec["creator"], rec["page"]), ("Fox Kit", "Kitsu", "https://booth.pm/en/items/4242"))
            # on Local: a second file, then Cancel adds nothing and leaves nothing behind
            page.click("nav.apptabs a[href='/downloads']")
            page.wait_for_function("() => document.title.startsWith('Hoard: Downloads')")
            page.evaluate(self.DROP, [[["Second.zip", [9, 9, 9]]], "main"])
            dlg.wait_for()
            self.assertIn("Add this file to Local?", dlg.inner_text())
            dlg.locator("footer button.ghost", has_text="Cancel").click()
            dlg.wait_for(state="detached")
            for _ in range(50):
                if not list(dropped.staging(self.root).glob("*.part")):
                    break
                time.sleep(0.05)
            self.assertEqual(len(self.local()), 1)
            page.evaluate(self.DROP, [[["Second.zip", [9, 9, 9]]], "main"])
            dlg.wait_for()
            dlg.locator(".ld-name").press("Enter")   # (Enter adds them, as the button does)
            page.locator("#toast", has_text="Added Second to Local.").wait_for(timeout=20000)
            self.assertEqual(sorted(r["name"] for r in self.local().values()), ["Fox Kit", "Second"])
            page.locator(".slot", has_text="Second").first.wait_for()
            self.assertEqual(errors, [])
            browser.close()


    def test_waiting_for_a_task_in_the_side_lane(self):
        """Local's small tasks run in the side lane, beside the main one (issue #403). Waiting for one (a dropped file's
        Add to Local, a removal) missed that lane: it was taken for done at the first look, the page was read again
        before it was added, and the last add's message was shown ("Added Fox Kit to Local." for Second, on a slow
        Windows runner)."""
        old = {"task": "add-local", "ended": "2026-01-01T00:00:00", "outcome": "done", "message": "Added Fox Kit to Local."}
        new = {"task": "add-local", "ended": "2026-01-01T00:01:00", "outcome": "done", "message": "Added Second to Local."}
        looks = []

        def tasks(route):
            looks.append(1)
            running = len(looks) <= 2   # (still adding at the first two looks)
            body = {"current": None, "project": None, "side": {"task": "add-local", "running": True} if running else None,
                    "queue": [], "history": [old] if running else [new, old], "background": {}}
            route.fulfill(status=200, content_type="application/json", body=json.dumps(body))

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(self.srv.entry_url())
            page.locator("main").wait_for()
            page.route("**/api/tasks*", tasks)
            done = page.evaluate("() => whenTaskEnds('add-local', 20)")
            self.assertEqual(done["message"], "Added Second to Local.", "how the add that was waited for went")
            self.assertEqual(len(looks), 3, "waited while it was in the side lane")
            looks.clear()
            page.evaluate("() => afterQueuedJob({ ok: true, data: { started: 'started' } }, 'add-local', async () => {})")
            page.locator("#toast", has_text="Added Second to Local.").wait_for(timeout=15000)
            self.assertEqual(len(looks), 3)
            browser.close()

if __name__ == "__main__":
    unittest.main()
