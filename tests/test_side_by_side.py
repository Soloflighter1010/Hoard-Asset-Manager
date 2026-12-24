"""Issue #403: tasks side by side, when they don't get in each other's way. Each kind of task says what it uses
(jobs.claims); a small one (a product's list of files, Local's tasks, deleting files, checking downloads) runs in the
side lane beside what the main lane runs when they share nothing, and waits its turn when they do. Reading a store, or
signing in to it, runs in the store lane beside a download from another one. A settings change waits only for a task
that uses what it changes."""
from __future__ import annotations

import json
import shutil
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, jobs, server


def wait_for(test, what, seconds=10.0):
    """Wait until what() is true (a task in another thread getting there)."""
    deadline = time.monotonic() + seconds
    while not what():
        if time.monotonic() > deadline:
            return False
        time.sleep(0.02)
    return True


class Claims(IsolatedTestCase):
    def test_what_each_task_uses(self):
        c = lambda task, stores=("booth",): jobs.claims({"task": task, "stores": list(stores)})  # noqa: E731
        self.assertEqual(c("list-files"), {"store:booth"})
        self.assertEqual(c("add-local", []), {"local"})
        self.assertEqual(c("download"), {"store:booth", "downloads"})
        self.assertEqual(c("refresh", ["all"]), {jobs.EVERY_STORE, "library"})
        self.assertEqual(c("verify", []), {"downloads", "local"})
        self.assertTrue({"downloads", "local", "library", "browser"} <= c("sync"), "a sync uses everything")
        self.assertTrue({"downloads", "local", "library"} <= c("something new"), "one not known uses everything")

    def test_what_clashes(self):
        clash = jobs.clash
        self.assertFalse(clash(frozenset({"store:booth", "downloads"}), frozenset({"store:gumroad"})))
        self.assertTrue(clash(frozenset({"store:booth", "downloads"}), frozenset({"store:booth"})))
        self.assertTrue(clash(frozenset({jobs.EVERY_STORE}), frozenset({"store:jinxxy"})), "every store takes in each")
        self.assertTrue(clash(frozenset({"store:jinxxy"}), frozenset({jobs.EVERY_STORE})))
        self.assertFalse(clash(frozenset({jobs.EVERY_STORE}), frozenset({"local"})))
        self.assertFalse(clash(frozenset(), frozenset({"downloads"})))


class SideBySide(IsolatedTestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.tmp / "dl"), "setup_done": True},
                                    lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.download_gate = threading.Event()
        self.addCleanup(self.download_gate.set)
        self.ran = []

        def download(stores, *a, **k):
            self.ran.append(("download", tuple(stores)))
            self.download_gate.wait(20)
        self.local_gate = threading.Event()
        self.addCleanup(self.local_gate.set)

        def add_local(what):
            self.ran.append(("add-local", what.get("name")))
            self.local_gate.wait(20)
        self.store_gate = threading.Event()
        self.addCleanup(self.store_gate.set)

        def reads(what):
            """A stand-in for reading or signing in to a store: noted, then held until store_gate."""
            def read(stores, *a, **k):
                self.ran.append((what, tuple(stores)))
                self.store_gate.wait(20)
            return read
        for lane in (self.srv.jobs, self.srv.side_jobs, self.srv.store_jobs):   # (patched by hand: enterContext is 3.11's, CI runs 3.10)
            for name, stand_in in (("_download", download), ("_add_local", add_local), ("_refresh", reads("refresh")),
                                   ("_login_then_refresh", reads("login")),
                                   ("_verify", lambda *a, **k: self.ran.append(("verify",)))):
                patch = mock.patch.object(lane, name, stand_in)
                patch.start()
                self.addCleanup(patch.stop)
        # (first of all, so none starts as the rest is let go: what's still waiting is kept for Hoard's next start,
        # which here would be the next test's)
        self.addCleanup(lambda: [lane.clear_queue() for lane in (self.srv.jobs, self.srv.side_jobs, self.srv.store_jobs)])

    def post(self, path, body):
        req = urllib.request.Request(f"http://127.0.0.1:{self.srv.server_address[1]}{path}", json.dumps(body).encode(),
                                     {"X-Hoard-Key": self.srv.key, "Content-Type": "application/json",
                                      "Origin": f"http://127.0.0.1:{self.srv.server_address[1]}"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_a_small_task_runs_beside_a_download(self):
        self.assertEqual(self.srv.jobs.start("download", ["booth"]), "started")
        self.assertTrue(wait_for(self, lambda: ("download", ("booth",)) in self.ran))
        self.assertEqual(self.srv.jobs.start("add-local", [], local={"name": "Mine"}), "started", "Local: nothing it shares")
        self.assertTrue(wait_for(self, lambda: ("add-local", "Mine") in self.ran))
        self.assertTrue(self.srv.side_jobs.state["running"] and self.srv.jobs.state["running"], "both at once")
        self.assertEqual(self.srv.jobs.start("konoasset", [], local={"path": "/x"}), "queued", "the side lane does one at a time")
        self.assertEqual(self.srv.side_jobs.clear_queue(), 1)
        self.assertEqual(self.srv.jobs.start("list-files", ["gumroad"], keys=["gumroad:x"]), "started",
                         "but a product's list of files never waits behind it")
        self.local_gate.set()
        self.assertTrue(wait_for(self, lambda: ("download", ("gumroad",)) in self.ran), "beside them both")
        self.assertTrue(self.srv.jobs.state["running"], "the download is still running")
        # each in Tasks and /api/status, the side lane's with ids of its own
        tasks = self.srv.tasks()
        self.assertEqual(tasks["current"]["task"], "download")
        self.assertTrue(all(h["id"].startswith("s") for h in self.srv.side_jobs.history))
        self.assertIn("side_job", self.get_status())

    def get_status(self):
        req = urllib.request.Request(f"http://127.0.0.1:{self.srv.server_address[1]}/api/status", headers={"X-Hoard-Key": self.srv.key})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read())

    def test_a_task_waiting_since_hoard_closed_is_whole(self):
        """Hoard closed with a task waiting: it came back without all start() gives one, so starting anything else
        while it waited failed (KeyError: 'then_refresh')."""
        self.assertEqual(self.srv.jobs.start("download", ["booth"]), "started")
        self.assertTrue(wait_for(self, lambda: self.ran))
        self.assertEqual(self.srv.jobs.start("refresh", ["booth"]), "queued")
        again = server.AppServer(("127.0.0.1", 0), dict(self.srv.cfg), lan=False)   # (Hoard opened again...)
        self.addCleanup(again.server_close)
        self.assertTrue(again.jobs.busy.acquire(blocking=False))   # (...with none of its tasks begun yet)
        self.addCleanup(again.jobs.busy.release)
        self.addCleanup(again.jobs.clear_queue)
        self.assertEqual([set(q) - {"id", "lane", "label", "queued"} for q in again.jobs._queue],
                         [set(q) - {"id", "lane", "label", "queued"} for q in self.srv.jobs._queue])
        self.assertIsNone(again.jobs.start("refresh", ["booth"]), "the same one is waiting already")
        self.assertEqual(again.jobs.start("refresh", ["gumroad"]), "queued", "and another waits behind it")
        self.assertEqual(len(again.jobs._queue), 2)

    def test_a_waiting_task_is_never_nowhere(self):
        """As its turn came, a task was off the waiting ones before it was running (for as long as that took to write
        down), and as it ended it was no longer running before it was in the history. A page that looked just then took
        it for done, found no word of it, and never said how it went (Take out of Local, on a busy Windows runner)."""
        runner, looks = self.srv.jobs, []
        runner.clear_history()   # (another test's here may have finished one: it would be found in its place)

        def look(*_):
            """Where Tasks has the task now."""
            t = runner.tasks()
            looks.append([where for where, jobs_there in (("waiting", t["queue"]), ("running", [t["current"]] if t["current"] else []),
                                                          ("finished", t["history"])) if any(j["task"] == "verify" for j in jobs_there)])
        write, now = jobs.storage.write_document, jobs.now_iso
        runner._verify = look
        self.assertTrue(runner.busy.acquire(timeout=5))
        self.assertEqual(runner.start("verify", []), "queued")
        look()
        with mock.patch.object(jobs.storage, "write_document", lambda path, *a, **k: (look(), write(path, *a, **k))[1]), \
                mock.patch.object(jobs, "now_iso", lambda: (look(), now())[1]):
            runner.busy.release()
            runner.kick()
            self.assertTrue(wait_for(self, lambda: not runner.state["running"] and not runner.state["queue"]))
        look()
        self.assertEqual((looks[0], looks[-1]), (["waiting"], ["finished"]))
        self.assertIn(["running"], looks)
        self.assertNotIn([], looks, "somewhere at every look")
        self.assertGreater(len(looks), 5)

    def test_two_that_use_the_same_wait_for_each_other(self):
        self.assertEqual(self.srv.jobs.start("download", ["booth"]), "started")
        self.assertTrue(wait_for(self, lambda: self.ran))
        self.assertEqual(self.srv.jobs.start("list-files", ["booth"], keys=["booth:1"]), "queued", "the same store")
        self.assertEqual(self.srv.jobs.start("verify", []), "queued", "the downloads it's writing")
        self.assertEqual([q["task"] for q in self.srv.jobs.state["queue"]], ["list-files", "verify"],
                         "waiting in the main lane, as before, behind the download")
        self.assertFalse(self.srv.side_jobs.state["running"])
        self.download_gate.set()
        self.assertTrue(wait_for(self, lambda: ("verify",) in self.ran))
        self.assertEqual([r[0] for r in self.ran], ["download", "download", "verify"], "in turn, after it")

    def test_a_store_is_read_beside_a_download_from_another(self):
        """Refreshing a store, or signing in to it, waited for a whole download to end though it was from another one."""
        self.assertEqual(self.srv.jobs.start("download", ["booth"]), "started")
        self.assertTrue(wait_for(self, lambda: self.ran))
        self.assertEqual(self.get_status()["stores_busy"], ["booth"], "only its own store's buttons wait")
        self.assertEqual(self.post("/api/login", {"stores": ["gumroad"]})[1].get("queued"), False)
        self.assertTrue(wait_for(self, lambda: ("login", ("gumroad",)) in self.ran), "beside it")
        said = self.get_status()
        self.assertTrue(said["store_job"]["running"] and said["job"]["running"])
        self.assertEqual((said["store_job"]["nth"], said["stores_busy"]), (1, ["booth", "gumroad"]))
        self.assertEqual(self.srv.tasks()["store"]["task"], "login")
        self.assertTrue(self.srv.tasks()["store"]["id"].startswith("t"))
        self.assertIs(self.srv.lane_of("tj1"), self.srv.store_jobs)
        # a sign-in link from an email goes to the window that's open, whichever lane it's in
        with mock.patch.object(self.srv.store_jobs, "open_link", lambda url: None), \
                mock.patch.object(self.srv.jobs, "open_link", lambda url: "not this one"):
            self.srv.store_jobs.state["task"] = "login"
            self.assertEqual(self.post("/api/signin-link", {"url": "https://gumroad.com/x"})[0], 200)
        self.assertEqual(self.srv.jobs.start("refresh", ["itch"]), "queued", "one reads the library list at a time")
        self.assertEqual(self.srv.jobs.start("refresh", ["booth"]), "queued", "the store it's downloading from")
        self.assertEqual([q["task"] for q in self.srv.jobs.state["queue"]], ["refresh", "refresh"], "in the main lane, as before")
        self.store_gate.set()
        self.assertTrue(wait_for(self, lambda: not self.srv.store_jobs.state["running"]))
        self.assertEqual(self.srv.store_jobs.history[-1]["task"], "login")
        self.assertTrue(self.srv.jobs.state["running"], "the download carried on")

    def test_a_store_is_read_in_the_main_lane_with_nothing_running(self):
        self.assertEqual(self.srv.jobs.start("refresh", ["booth"]), "started")
        self.assertTrue(wait_for(self, lambda: self.srv.jobs.state["running"]))
        self.assertFalse(self.srv.store_jobs.state["running"])
        self.assertEqual(self.srv.store_jobs.state["nth"], 0)

    def test_force_stop_leaves_another_lanes_browser(self):
        ended = []
        with mock.patch.object(jobs, "end_browsers", lambda only=None: ended.append(only) or 1), \
                mock.patch.object(jobs, "stop_install", lambda: ended.append("install")):
            self.srv.jobs.start("download", ["booth"])
            self.srv.jobs.start("refresh", ["gumroad"])
            self.assertTrue(wait_for(self, lambda: ("refresh", ("gumroad",)) in self.ran))
            self.assertTrue(self.srv.store_jobs.force_stop())
            self.assertEqual(ended, [{str(jobs.profile_dir(self.srv.cfg, "gumroad"))}], "only the browser it reads with")
            self.assertTrue(self.srv.jobs.force_stop())
            self.assertEqual(ended[1:], [{str(jobs.profile_dir(self.srv.cfg, "booth"))}])

    def test_the_background_reader_leaves_every_lanes_stores(self):
        self.srv.jobs.start("download", ["booth"])
        self.srv.jobs.start("refresh", ["gumroad"])
        self.assertTrue(wait_for(self, lambda: ("refresh", ("gumroad",)) in self.ran))
        self.assertEqual(self.srv.jobs._stores_in_use(), {"booth", "gumroad"})

    def test_a_task_waits_for_the_side_lanes_when_they_clash(self):
        self.assertEqual(self.srv.jobs.start("add-local", [], local={"name": "Mine"}), "started")
        self.assertTrue(wait_for(self, lambda: self.srv.side_jobs.state["running"]), "beside an empty main lane")
        self.assertEqual(self.srv.jobs.start("verify", []), "queued", "it reads Local, which the side lane is changing")
        time.sleep(0.3)
        self.assertNotIn(("verify",), self.ran)
        self.assertEqual([q["task"] for q in self.srv.side_jobs.state["queue"]], ["verify"], "behind it, in the side lane")
        self.assertEqual(self.srv.jobs.start("download", ["booth"]), "started", "a download shares nothing with Local")
        self.local_gate.set()
        time.sleep(0.3)
        self.assertNotIn(("verify",), self.ran, "and the check waits for the download too: it reads what that writes")
        self.download_gate.set()
        self.assertTrue(wait_for(self, lambda: ("verify",) in self.ran), "then it runs")

    def test_a_setting_waits_only_for_a_task_that_uses_it(self):
        with mock.patch.object(server, "save_config"):
            self.assertEqual(self.srv.jobs.start("download", ["booth"]), "started")
            self.assertTrue(wait_for(self, lambda: self.ran))
            status, got = self.post("/api/settings", {"stores": {"gumroad": {"enabled": False}}})
            self.assertEqual(status, 200, got)
            self.assertFalse(self.srv.cfg["gumroad"]["enabled"], "a store the download isn't from")
            self.assertEqual(self.post("/api/settings", {"stores": {"booth": {"include_free": False}}})[0], 409,
                             "the store it's downloading from")
            self.assertEqual(self.post("/api/settings", {"browser_channel": "chromium"})[0], 409, "the store browser")
            self.assertEqual(self.post("/api/settings", {"root": str(self.tmp / "elsewhere")})[0], 409, "where it downloads to")
            self.assertEqual(self.post("/api/settings", {"payhip_shops": []})[0], 200, "Payhip's, which it isn't using")
            self.download_gate.set()
            self.assertTrue(wait_for(self, lambda: not self.srv.jobs.state["running"]))
            self.assertEqual(self.post("/api/settings", {"stores": {"booth": {"include_free": False}}})[0], 200, "after it")

    def test_a_setting_changes_while_the_catalog_is_written(self):
        """The catalog being written holds the main lane's runner without a task: a setting doesn't wait for it."""
        with mock.patch.object(server, "save_config"):
            self.assertTrue(self.srv.jobs.busy.acquire(timeout=5))
            try:
                self.assertEqual(self.post("/api/settings", {"stores": {"gumroad": {"enabled": False}}})[0], 200)
                self.assertEqual(self.srv.jobs.start("add-local", [], local={"name": "Mine"}), "queued",
                                 "but a task waits for it: it doesn't say what it uses")
            finally:
                self.srv.jobs.busy.release()
                self.srv.jobs.kick()
            self.assertTrue(wait_for(self, lambda: ("add-local", "Mine") in self.ran), "and starts once it's done")

    def test_what_isnt_a_task_holds_up_only_what_uses_the_same(self):
        """The catalog written again, or a look at the Local sync folder, held every new task up while it lasted, even one
        that uses none of it."""
        side = self.srv.side_jobs
        with side.held(frozenset({"local"})) as free:
            self.assertTrue(free)
            self.assertEqual(self.srv.jobs.start("download", ["booth"]), "started", "it uses nothing of Local's")
            self.assertEqual(self.srv.jobs.start("add-local", [], local={"name": "Mine"}), "queued")
            time.sleep(0.2)
            self.assertNotIn(("add-local", "Mine"), self.ran)
        self.assertTrue(wait_for(self, lambda: ("add-local", "Mine") in self.ran), "started as soon as it was let go")
        with side.held(frozenset({"local"})) as free:
            self.assertFalse(free, "the lane's own task")
        self.local_gate.set()
        self.assertTrue(wait_for(self, lambda: not side.state["running"]))
        with side.held(server.DISK) as free:
            self.assertFalse(free, "the download writes what it would")
        self.assertFalse(side.busy.locked())
        with mock.patch.object(server, "build_catalog", side_effect=lambda *a: self.fail("never beside a download")):
            self.assertFalse(server.rebuild_catalog_quietly(self.srv))

    def test_the_local_sync_folder_waits_for_a_local_task_beside(self):
        from hoard import localsync
        self.srv.cfg["local_sync"] = str(self.tmp / "sync")
        self.assertEqual(self.srv.jobs.start("add-local", [], local={"name": "Mine"}), "started")
        self.assertTrue(wait_for(self, lambda: self.srv.side_jobs.state["running"]))
        with mock.patch.object(localsync, "scan", lambda *a: self.fail("never while Local's task runs beside")):
            self.assertIsNone(localsync.tick(self.srv))
        self.assertFalse(self.srv.jobs.busy.locked(), "the main lane's runner let go again")
        self.local_gate.set()
        self.assertTrue(wait_for(self, lambda: not self.srv.side_jobs.state["running"]))
        with mock.patch.object(localsync, "scan", lambda *a: {"added": [], "gone": []}):
            self.assertEqual(localsync.tick(self.srv), {"added": [], "gone": []})
