"""Several products taken out of Local at once, from a selection in Downloads (issue #777): what happens to the files,
through the server, and on the page."""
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

from hoard import config, downloader, local, server, storage
from hoard.safety import ACCESS_HEADER
from tests.isolation import IsolatedTestCase

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        BROWSER = Path(pw.chromium.executable_path).exists()
except Exception:
    BROWSER = False


class Several(IsolatedTestCase):
    """Two copied into Hoard, two listed where they are, and one more that's left alone."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = self.base / "Hoard"
        self.root.mkdir()
        self.cfg = {**config.load_config(), "root": str(self.root)}
        self.addCleanup(storage.remove, downloader.integrity_file(), missing_ok=True)
        for name, copy in (("Hat", True), ("Coat", True), ("Boots", False), ("Scarf", False), ("Kept", False)):
            (self.base / "mine" / name).mkdir(parents=True)
            (self.base / "mine" / name / f"{name}.png").write_bytes(b"png of " + name.encode())
            local.add(self.cfg, self.root, str(self.base / "mine" / name), copy=copy)

    def names(self) -> list[str]:
        """What's in Local."""
        return sorted(a["name"] for a in downloader.collect_catalog(self.cfg, self.root)[0])

    def folders(self, *names) -> list[str]:
        """Their folders in the catalog."""
        there = {a["name"]: a["folder"] for a in downloader.collect_catalog(self.cfg, self.root)[0]}
        return [there[n] for n in names]

    def originals(self) -> list[str]:
        """Your own files, wherever they are."""
        return sorted(p.name for p in (self.base / "mine").rglob("*.png"))

    def serve(self):
        """Hoard's server, and a way to ask it."""
        srv = server.AppServer(("127.0.0.1", 0), {**self.cfg, "setup_done": True, "ui": {"toured": True}}, lan=False)
        for lane in (srv.jobs, srv.side_jobs):   # (the tests of a class share a home: what another's tasks said isn't this one's)
            lane.clear_history()
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def call(body):
            """What it answers to a removal."""
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=30)
            c.request("POST", "/api/local/remove", body=json.dumps(body), headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse()
            data = json.loads(r.read() or b"{}")
            c.close()
            return r.status, data
        return srv, call

    def finished(self, srv) -> dict:
        """The last task, once nothing runs or waits."""
        for _ in range(400):
            done = [h for lane in (srv.jobs, srv.side_jobs) for h in lane.history if h["task"] == "remove-local"]
            if done and not any(lane.state["running"] or lane.state["queue"] for lane in (srv.jobs, srv.side_jobs)):
                return done[-1]
            time.sleep(0.05)
        raise AssertionError("it never ended")


class TheRecords(Several):
    def test_copies_go_and_originals_stay(self):
        keys = [local.by_folder(self.root, f)[0] for f in self.folders("Hat", "Boots", "Scarf")]
        with mock.patch.object(local, "build_catalog", wraps=local.build_catalog) as built:
            done = local.remove_some(self.cfg, self.root, [*keys, "local-gone", keys[0]])
        self.assertEqual(done, {"taken_out": 3, "deleted": 1})
        self.assertEqual(built.call_count, 1, "the library's list is written once, not once for each")
        self.assertEqual(self.names(), ["Coat", "Kept"])
        self.assertFalse((self.root / "Local" / "You" / "Hat").exists())
        self.assertTrue((self.root / "Local" / "You" / "Coat" / "Coat.png").exists())
        self.assertEqual(self.originals(), ["Boots.png", "Coat.png", "Hat.png", "Kept.png", "Scarf.png"])

    def test_stopped_partway_whats_out_is_out(self):
        keys, stop = [local.by_folder(self.root, f)[0] for f in self.folders("Hat", "Coat", "Boots")], threading.Event()
        said = []

        def say(line):
            """Stop, once the second begins."""
            said.append(line)
            if len(said) == 2:
                stop.set()
        self.assertEqual(local.remove_some(self.cfg, self.root, keys, say, stop), {"taken_out": 2, "deleted": 2})
        self.assertEqual(self.names(), ["Boots", "Kept", "Scarf"])

    def test_one_that_fails_doesnt_lose_track_of_those_before_it(self):
        keys = [local.by_folder(self.root, f)[0] for f in self.folders("Hat", "Boots", "Coat")]
        with mock.patch.object(local, "_forget_picture", side_effect=OSError("the drive went")), self.assertRaises(OSError):
            local.remove_some(self.cfg, self.root, keys)
        self.assertEqual(self.names(), ["Boots", "Coat", "Kept", "Scarf"])


class ThroughTheServer(Several):
    def test_at_once_and_waiting_its_turn(self):
        srv, call = self.serve()
        some = self.folders("Hat", "Boots")
        self.assertEqual(call({"folders": some})[0], 400, "not without confirming")
        self.assertEqual(call({"folders": ["Booth/x/y", "Local/nope", 3], "confirm": True})[0], 404)
        self.assertEqual(call({"folders": "Local/x", "confirm": True})[0], 404)
        self.assertEqual(len(self.names()), 5)
        self.assertEqual(call({"folders": [*some, "Booth/x/y"], "confirm": True}), (200, {"ok": True, "taken_out": 2, "deleted": 1}))
        self.assertEqual(self.names(), ["Coat", "Kept", "Scarf"])
        with mock.patch.object(local, "_forget_picture", side_effect=OSError("the drive went")):
            self.assertEqual(call({"folders": self.folders("Coat", "Scarf"), "confirm": True})[0], 500)
        self.assertEqual(self.names(), ["Kept", "Scarf"], "what was out before it is out")
        local.add(self.cfg, self.root, str(self.base / "mine" / "Coat"), copy=True)
        self.assertTrue(srv.jobs.busy.acquire(timeout=5))   # (a task is running: these wait for it)
        try:
            self.assertEqual(call({"folders": self.folders("Coat", "Scarf"), "confirm": True}), (200, {"ok": True, "queued": True, "job": True}))
            self.assertEqual(self.names(), ["Coat", "Kept", "Scarf"], "still there while that runs")
        finally:
            srv.jobs.busy.release()
            srv.jobs.kick()
        done = self.finished(srv)
        self.assertEqual((done["outcome"], done["message"]), ("done", "Took 2 products out of Local."))
        self.assertEqual(self.names(), ["Kept"])
        self.assertEqual(len(self.originals()), 5)

    def test_many_are_one_task(self):
        srv, call = self.serve()
        with mock.patch("hoard.api.local.FEW", 2):
            self.assertEqual(call({"folders": self.folders("Hat", "Coat", "Boots"), "confirm": True})[1].get("job"), True)
        self.assertEqual(self.finished(srv)["message"], "Took 3 products out of Local.")
        self.assertEqual(self.names(), ["Kept", "Scarf"])


@unittest.skipUnless(BROWSER, "needs a Playwright browser")
class OnThePage(Several):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(self.base / "data")})
        env.start()
        self.addCleanup(env.stop)

    def test_a_selection_leaves_local(self):
        srv, _ = self.serve()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url().replace("/#", "/downloads#store=Local&"))
            tile = lambda name: page.locator("#grid .slot", has_text=name)   # noqa: E731
            for name in ("Hat", "Boots", "Scarf"):
                tile(name).click(modifiers=["Control"])
            page.click("#bulkActs [data-group='More']")
            offered = page.locator(".selmenu [role=menuitem] .selmenu-l").all_inner_texts()
            self.assertIn("Remove from Local", offered)
            self.assertNotIn("Delete downloaded files", offered, "nothing here was downloaded")
            page.locator(".selmenu [role=menuitem]", has_text="Remove from Local").click()
            said = page.locator("dialog[open]").inner_text()
            self.assertIn("Take 3 products out of Local?", said)
            self.assertIn("Hoard's copies are deleted (1). Those listed where they are (2)", said)
            page.locator("dialog[open]").get_by_role("button", name="Cancel").click()
            self.assertEqual(self.names(), ["Boots", "Coat", "Hat", "Kept", "Scarf"], "nothing until you say so")
            tile("Hat").click(button="right")   # (they're still selected)
            page.locator(".selmenu [role=menuitem]", has_text="Remove from Local").click()
            page.locator("dialog[open]").get_by_role("button", name="Remove from Local").click()
            tile("Hat").wait_for(state="detached")
            page.get_by_text("Took 3 products out of Local.").wait_for()
            self.assertEqual(page.locator("#grid .slot").count(), 2)
            self.assertTrue(page.locator("#bulk").is_hidden(), "nothing is selected any more")
            self.assertEqual(self.names(), ["Coat", "Kept"])
            self.assertEqual(len(self.originals()), 5)
            tile("Coat").click(modifiers=["Control"])   # one on its own asks as its own button does
            page.click("#bulkActs [data-group='More']")
            page.locator(".selmenu [role=menuitem]", has_text="Remove from Local").click()
            self.assertIn("Take Coat out of Local, and delete Hoard's copy of it?", page.locator("dialog[open]").inner_text())
            page.locator("dialog[open]").get_by_role("button", name="Take it out").click()
            tile("Coat").wait_for(state="detached")
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
