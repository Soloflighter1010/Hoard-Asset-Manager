"""Issue #475: about how long a sync or refresh has left, from its own count ("Booth: item 7 of 40"), as Hoard's
pages show a download's: worked out whenever the page asks, started again for each new count, never said before
there's enough to go on, nor while the task waits, and gone when the task ends."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, jobs, library

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False


class Clock:
    """time.monotonic, moved by hand."""

    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class Pace(IsolatedTestCase):
    """Jobs.pace: the count, how fast it's gone, and what's said about how long is left."""

    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        self.lane = jobs.Jobs(config.load_config(), library.Library(tmp / "library.json"))
        self.lane.state.update(running=True, message="Starting")
        self.lane._current = {"id": "j1"}
        self.clock = Clock()
        patch = mock.patch.object(jobs.time, "monotonic", self.clock)
        patch.start()
        self.addCleanup(patch.stop)

    def say(self, message, after=0.0):
        """The task says message, after seconds; then the page asks how it's going."""
        self.clock.now += after
        self.lane.state["message"] = message
        return self.lane.pace()

    def test_said_once_theres_enough_to_go_on(self):
        self.assertIsNone(self.say("Reading your library"), "no count: nothing to say")
        self.assertEqual(self.say("Booth: item 1 of 40"), {"done": 1, "total": 40, "left": None, "waiting": False})
        self.assertIsNone(self.say("Booth: item 2 of 40", 1)["left"], "one step, a second in: not yet")
        self.assertIsNone(self.say("Booth: item 3 of 40", 1)["left"])
        got = self.say("Booth: item 4 of 40", 1)   # three steps in three seconds: 36 left, a second each
        self.assertEqual((got["done"], got["left"]), (4, 36))
        self.assertEqual(self.say("Booth: Rusk - saved rusk.zip", 1.4)["left"], 35,
                         "what's said between steps keeps the count, and time goes on")
        self.assertEqual(self.lane.state["pace"]["done"], 4, "kept in the state the page reads")

    def test_a_new_count_starts_again(self):
        for n in range(1, 6):
            self.say(f"Booth: item {n} of 5", 2)
        self.assertIsNone(self.say("Gumroad: reading your library", 1), "that count is done: what's next is said")
        self.assertIsNone(self.say("Gumroad: purchase 1 of 100", 1)["left"], "another store's count, from its start")
        for n in range(2, 5):
            got = self.say(f"Gumroad: purchase {n} of 100", 10)
        self.assertEqual(got["left"], 96 * 10)
        self.assertIsNone(self.say("Gumroad: purchase 5 of 120", 10)["left"], "the work changed: counted again")

    def test_waiting_says_nothing_about_time(self):
        for n in range(1, 5):
            self.say(f"Booth: item {n} of 40", 1)
        got = self.say("Booth asked Hoard to slow down: waiting 60 seconds", jobs.PACE_STILL + 1)
        self.assertEqual((got["waiting"], got["left"]), (True, None), "what it's waiting for is its message")
        got = self.say("Booth: item 5 of 40", 1)
        self.assertFalse(got["waiting"])
        self.assertIsNotNone(got["left"], "counting again")

    def test_gone_when_the_task_ends(self):
        for n in range(1, 5):
            self.say(f"Booth: item {n} of 40", 1)
        self.lane.state["running"] = False
        self.assertIsNone(self.lane.pace())
        self.assertIsNone(self.lane.state["pace"])
        self.lane.state["running"] = True
        self.lane._current = {"id": "j2"}
        self.assertIsNone(self.say("Booth: item 5 of 40")["left"], "the next task's count is its own")

    def test_tasks_and_status_carry_it(self):
        for n in range(1, 5):
            self.say(f"Product pages, {n} of 12", 2)
        self.assertEqual(self.lane.tasks()["current"]["pace"]["left"], 16)


@unittest.skipUnless(BROWSER, "needs a Playwright browser")
class OnThePage(IsolatedTestCase):
    """The bar's pill, Tasks and the download panel say it."""

    def test_the_pill_tasks_and_the_panel(self):
        from hoard import server
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        (tmp / "dl").mkdir()
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(tmp / "dl"), "setup_done": True,
                                                 "ui": {"toured": True}}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        pace = {"done": 7, "total": 40, "left": 200, "waiting": False}
        lane = srv.jobs
        lane.state.update(running=True, task="download", sync=True, message="Booth: item 7 of 40", pace=pace)
        lane._current = {"id": "j9", "task": "download", "stores": ["booth"], "lane": "main", "label": "Sync Booth",
                         "started": "2026-12-03T10:00:00+00:00"}
        self.addCleanup(lambda: lane.state.update(running=False, pace=None))
        with mock.patch.object(jobs.Jobs, "pace", lambda self: self.state.get("pace")), sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url())
            page.locator("#job", has_text="about 3 min left").wait_for(timeout=15000)
            self.assertEqual(page.locator("#job").inner_text(), "Booth: item 7 of 40 · about 3 min left")
            page.locator("#dlPace .xfer-stats", has_text="7 of 40").wait_for(timeout=15000)
            self.assertIn("about 3 min left", page.locator("#dlPace").inner_text())
            self.assertEqual(page.locator("#dlPace [role=progressbar]").get_attribute("aria-valuenow"), "7")
            page.click("#job")
            page.locator("#tasksBody .task.run .pace", has_text="about 3 min left").wait_for()
            # waiting: the message says what for; no time is said, and the bar is dimmed
            pace.update(left=None, waiting=True)
            lane.state["message"] = "Booth asked Hoard to slow down: waiting 60 seconds"
            page.locator("#job", has_text="waiting 60 seconds").wait_for(timeout=15000)
            self.assertNotIn("left", page.locator("#job").inner_text())
            page.locator("#dlPace .xfer.pace.waiting").wait_for(timeout=15000)
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
