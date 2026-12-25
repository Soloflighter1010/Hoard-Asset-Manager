"""Issue #230: notifications through Apprise, for the news you choose: the addresses kept as API keys are (never in
config.json), what's sent saying how many and never a product's name, and nothing sent unless chosen."""
from __future__ import annotations

import http.server
import importlib.util
import json
import logging
import os
import sys
import tempfile
import threading
import time
import types
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from hoard import alerts, config, jobs, library, vault  # noqa: E402


class FakeService:
    """One service an address is for, as Apprise has it: what it's sent, and what it answers (a refusal, as Apprise's
    services do, said in Apprise's log with the address in it)."""

    def __init__(self, url):
        self.url, self.service_name = url, url.split("://")[0].title()

    attachment_support = True

    def notify(self, body, title, body_format=None, attach=None):
        FakeApprise.sent.append(([self.url], title, body))
        FakeApprise.files.append((self.url, attach, getattr(getattr(self, "asset", None), "image_url_mask", None)))
        if not FakeApprise.accept:
            logging.getLogger("apprise").warning(f"Failed to send {self.service_name} notification to {self.url}: "
                                                 "Unauthorized - error=401.")
        return FakeApprise.accept


class FakeApprise:
    """A stand-in for the apprise package: what was added and sent, and what it answers."""
    sent: list = []
    files: list = []   # (each message's address, the file sent with it, and the picture its service shows)
    accept = True

    def __init__(self, asset=None):
        self.added, self.asset = [], asset

    def add(self, url, asset=None):
        ok = "://" in url and not url.startswith("nope://")
        if ok:
            self.added.append(FakeService(url))
            self.added[-1].asset = asset or self.asset
        return ok

    def __iter__(self):
        return iter(self.added)


class FakeAsset:
    """Apprise's AppriseAsset, as Hoard sets it: its name, colours and icon."""

    def __init__(self, **kw):
        self.__dict__.update(kw, html_notify_map={"info": "#3AA3E3"})


def fake_apprise() -> types.ModuleType:
    """A stand-in apprise module."""
    fake = types.ModuleType("apprise")
    fake.Apprise, fake.AppriseAsset, fake.AppriseAttachment = FakeApprise, FakeAsset, lambda path: path
    fake.NotifyFormat = types.SimpleNamespace(MARKDOWN="markdown", TEXT="text")
    return fake


class Alerts(IsolatedTestCase):

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(self.tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        self.cfg = {**config.load_config(), "allow_unprotected_signins": True, "apprise_events": ["new", "tasks"]}
        FakeApprise.sent, FakeApprise.accept = [], True
        fake = fake_apprise()
        for patch in (mock.patch.dict(sys.modules, {"apprise": fake}), mock.patch.object(alerts, "available", lambda: True)):
            patch.start()
            self.addCleanup(patch.stop)
        self.addCleanup(vault.forget_key, self.cfg, alerts.SECRET)

    def wait_sent(self, n):
        for _ in range(100):
            if len(FakeApprise.sent) >= n:
                return
            time.sleep(0.02)

    def test_the_addresses_are_kept_protected(self):
        self.assertEqual(alerts.clean_urls(" discord://123/abc \n\nntfys://ntfy.example/hoard\ndiscord://123/abc"),
                         ["discord://123/abc", "ntfys://ntfy.example/hoard"])
        for bad in ("not an address", "discord://" + "x" * 1001, "\n".join(f"json://h/{n}" for n in range(21))):
            with self.assertRaises(ValueError):
                alerts.clean_urls(bad)
        urls = ["tgram://bottoken/ChatID", "mailtos://user:pass@example.com?to=me@example.com"]
        alerts.save_urls(self.cfg, urls)
        self.assertEqual(alerts.urls(self.cfg), urls)
        self.assertNotIn("bottoken", json.dumps(self.cfg), "never in config.json")
        keys = self.tmp / "data" / "keys"
        if sys.platform == "win32":   # encrypted for this Windows account
            self.assertNotIn(b"bottoken", (keys / "apprise.dpapi").read_bytes(), "not as typed, either")
        elif vault._where(self.cfg) == "file":   # (no keyring here: a file only you can read)
            kept = keys / "apprise.key"
            self.assertEqual(kept.stat().st_mode & 0o777, 0o600)
            self.assertNotIn("bottoken", kept.read_text(), "not as typed, either")
        alerts.save_urls(self.cfg, [])
        self.assertEqual(alerts.urls(self.cfg), [])

    def test_only_whats_chosen_is_sent(self):
        alerts.save_urls(self.cfg, ["json://example.com/hook"])
        self.assertTrue(alerts.send(self.cfg, "new", alerts.found_text({"new": 3, "updates": 0}, "new")))
        self.assertFalse(alerts.send(self.cfg, "prices", "cheaper"), "not chosen")
        self.assertIsNone(alerts.found_text({"new": 3, "updates": 0}, "updates"), "nothing to say")
        self.wait_sent(1)
        self.assertEqual(FakeApprise.sent, [(["json://example.com/hook"], "Hoard",
                                             "The routine check found **3 new products**. Open Hoard to choose what to download.")])
        alerts.save_urls(self.cfg, [])
        self.assertFalse(alerts.send(self.cfg, "new", "x"), "no addresses: nothing sent")

    def test_the_addresses_are_read_in_the_background(self):
        """Reading them starts a program (the Keychain's, the keyring's), so a task sending news as it finishes would
        wait on it: the worker reads them, never the task."""
        alerts.save_urls(self.cfg, ["json://example.com/hook"])
        read_by, real = [], alerts.urls
        with mock.patch.object(alerts, "urls", lambda cfg: read_by.append(threading.current_thread().name) or real(cfg)):
            self.assertTrue(alerts.send(self.cfg, "tasks", "A task finished."))
            self.wait_sent(1)
        self.assertEqual(read_by, ["apprise"])
        alerts.save_urls(self.cfg, [])

    def test_what_a_service_answers(self):
        """What each service answered is said, and noted in Hoard's log (issue #238), with its address taken out."""
        logged = []
        with mock.patch.object(alerts, "log", logged.append):
            self.assertIsNone(alerts.deliver(["json://example.com/hook"], "hi"))
            self.assertEqual(logged, ["A notification through Apprise (test) was sent: Json took it."])
            FakeApprise.accept = False
            said = alerts.deliver(["json://hooks.example.com/hook?token=SECRET1234"], "hi", event="new")
            self.assertIn("Json didn't take it: Failed to send Json notification to … Unauthorized - error=401.", said)
            self.assertIn("A notification through Apprise (new) wasn't sent: Json didn't take it", logged[-1])
            FakeApprise.accept = True
            self.assertEqual(alerts.deliver(["nope://x"], "hi"), "None of the addresses is one Apprise knows.")
            said = alerts.deliver(["nope://secret-token", "json://example.com/hook"], "hi")
            self.assertIn("1 of the addresses", said)
        for line in [said, *logged]:
            for secret in ("secret-token", "SECRET1234", "hooks.example.com"):
                self.assertNotIn(secret, line, "an address is never said: it holds a token")

    def test_a_service_that_breaks_doesnt_stop_the_rest(self):
        """A service that raises, or Apprise itself failing to start (as when the app didn't ship its services: issue
        #237), is said in Hoard's words; the background worker carries on with the next notification."""
        logged = []

        def broken(self, body, title, **kw):
            raise ConnectionError("https://example.com/hook?token=SECRET1234 refused")
        with mock.patch.object(alerts, "log", logged.append):
            with mock.patch.object(FakeService, "notify", broken):
                said = alerts.deliver(["json://example.com/hook?token=SECRET1234"], "hi")
            self.assertIn("Json didn't take it: ConnectionError.", said)
            with mock.patch.object(FakeApprise, "add", side_effect=FileNotFoundError("apprise/plugins")):
                self.assertIn("Apprise couldn't start (FileNotFoundError)", alerts.deliver(["json://example.com/hook"], "hi"))
                alerts.save_urls(self.cfg, ["json://example.com/hook"])
                self.assertTrue(alerts.send(self.cfg, "tasks", "A task finished."))
                for _ in range(100):
                    if any("(tasks)" in line for line in logged):
                        break
                    time.sleep(0.02)
            self.assertTrue(alerts.send(self.cfg, "new", "Found some."))
            self.wait_sent(1)
        self.assertEqual(FakeApprise.sent[-1][2], "Found some.", "the worker carried on")
        self.assertNotIn("SECRET1234", " ".join(logged + [said]))
        alerts.save_urls(self.cfg, [])


    def test_a_finished_task_says_how_it_went_in_counts(self):
        record = {"task": "download", "outcome": "partial", "label": "Download Secret Product",
                  "report": {"new_assets": 2, "updated": 1, "failed": 1, "problems": ["Secret Product: gone"]}}
        text = alerts.task_text(record)
        self.assertEqual(text, "**Download**: partly done (2 new, 1 updated, 1 couldn't be downloaded). "
                               "Open Tasks in Hoard to try again what couldn't be downloaded.", "issue #457: what to do next")
        self.assertEqual(alerts.task_title(record), "Download partly done", "issue #457: how it went, in its title")
        self.assertEqual(alerts.task_device(record), ("Download partly done", "2 new, 1 updated, 1 couldn't be downloaded. "
                                                      "Open Tasks in Hoard to try again what couldn't be downloaded."))
        self.assertEqual([alerts.task_title({"task": "refresh", "outcome": o}) for o in ("done", "failed", "stopped")],
                         ["Refresh finished", "Refresh failed", "Refresh stopped"])
        self.assertNotIn("Secret", text, "never a product's name")
        self.assertEqual(alerts.task_text({"task": "check-updates", "outcome": "done", "report": {"updates": 1}}),
                         "**Check for updates**: done (1 product with updates).")

    def test_every_task_says_how_many(self):
        """Issue #342: "Add to Local: done." didn't say how many. Each task's news has its counts, and never a name."""
        said = lambda task, report, outcome="done": alerts.task_text({"task": task, "outcome": outcome, "report": report})  # noqa: E731
        self.assertEqual(said("add-local", {"counts": {"added": 7, "already": 1, "left_out": 0}}),
                         "**Add to Local**: done (7 added, 1 already there).")
        self.assertEqual(said("add-local", {"counts": {"added": 1, "files": 38}}), "**Add to Local**: done (1 added, 38 files).")
        self.assertEqual(said("remove-local", {"counts": {"taken_out": 1}}), "**Take out of Local**: done (1 taken out).")
        self.assertEqual(said("delete-files", {"counts": {"deleted": 12}}), "**Delete downloaded files**: done (12 files deleted).")
        self.assertEqual(said("refresh", {"counts": {"read": 120, "new": 0}}), "**Refresh**: done (120 products read, 0 new).")
        self.assertEqual(said("wishlists", {"counts": {"lists": 3, "cheaper": 2}}),
                         "**Read wishlists**: done (3 wishlists read, 2 cheaper than before).")
        self.assertEqual(said("konoasset", {"counts": {"matched": 4, "local": 9, "notes": 2, "left_out": 1}}),
                         "**Bring in from KonoAsset**: done (4 matched to your library, 9 Local products, 2 notes, 1 left out).")
        self.assertEqual(said("download", {"new_assets": 0, "updated": 0, "failed": 0}), "**Download**: done (nothing new).")
        self.assertEqual(said("sync", {"new_assets": 2, "updated": 0, "failed": 0, "counts": {"read": 50, "new": 2}}),
                         "**Sync**: done (50 products read, 2 new).", "what a sync read, then what it downloaded: new, once")
        self.assertEqual(said("add-local", {"counts": {"added": True, "files": "many", "moved": -1}}), "**Add to Local**: done.",
                         "only numbers")
        self.assertEqual(said("login", None), "**Sign in**: done.", "nothing to count: as it was")

    def test_a_tasks_counts_are_kept_with_its_report(self):
        job = jobs.Jobs(self.cfg, library.Library(self.tmp / "library.json"))
        job._counted(added=7, already=1)
        job._counted(left_out=2, name="Secret Product")
        self.assertEqual(job.state["report"], {"counts": {"added": 7, "already": 1, "left_out": 2}})

    def test_a_discord_embed_shows_the_picture_itself(self):
        """Issue #330: on Discord a product's picture was posted as a file under the embed. The embed shows it itself,
        from the store, and is sent no file; a service that takes files still gets the file."""
        FakeApprise.files.clear()
        fetched = []
        picture = lambda: (fetched.append(1), (b"png", "image/png"))[1]   # noqa: E731
        where = "https://booth.pximg.net/c/300x300/fox.jpg"
        with mock.patch.dict(sys.modules, {"apprise": fake_apprise()}), mock.patch.object(alerts, "log"):
            alerts.deliver(["discord://1234/token"], "hi", picture=picture, picture_url=where)
            self.assertEqual(FakeApprise.files, [("discord://1234/token?format=markdown&footer=yes&image=yes", None, where)])
            self.assertEqual(fetched, [], "not fetched for nothing")
            FakeApprise.files.clear()
            alerts.deliver(["discord://1234/token", "tgram://bot/chat"], "hi", picture=picture, picture_url=where)
            (_, to_discord, shown), (_, to_telegram, icon) = FakeApprise.files
            self.assertIsNone(to_discord)
            self.assertEqual(shown, where)
            self.assertTrue(str(to_telegram).endswith(".png"), "a service that takes a file gets the file")
            self.assertEqual(icon, alerts.HOARD_ICON)
            FakeApprise.files.clear()
            alerts.deliver(["discord://1234/token"], "hi", picture=picture, picture_url="http://example.com/{TYPE}.png")
            self.assertEqual(FakeApprise.files[0][2], alerts.HOARD_ICON, "only an https address, as it is")

    def test_tasks_pass_their_news_on(self):
        job = jobs.Jobs(self.cfg, library.Library(self.tmp / "library.json"))
        news = []
        job.on_news = lambda kind, what: news.append((kind, what.get("task"), what.get("outcome")))
        gate = threading.Event()
        with mock.patch.object(job, "_refresh", lambda *a, **k: gate.wait(5) and []):
            self.assertEqual(job.start("refresh", ["booth"]), "started")
            gate.set()
            for _ in range(200):
                if news:
                    break
                time.sleep(0.02)
        self.assertEqual(news, [("finished", "refresh", "done")])
        job.on_news = lambda kind, what: 1 / 0   # a notification that fails never stops a task
        job._news("finished", {})


    def test_the_checks_news_is_sent_once(self):
        """The routine check runs every few hours: what it found missing is news once, not every time it's found
        missing again; what's new since then is news again."""
        job = jobs.Jobs(self.cfg, library.Library(self.tmp / "library.json"))
        news = []
        job.on_news = lambda kind, what: news.append((kind, what))
        found = [{"changed": ["a.zip"], "missing": ["b.zip", "c.zip"]}, {"changed": ["a.zip"], "missing": ["b.zip", "c.zip"]},
                 {"changed": ["a.zip"], "missing": ["b.zip", "c.zip", "d.zip"]}]
        last = [None]

        def check(*a, **k):
            last[0] = {"complete": True, "data_changed": [], "checked": "now", **found.pop(0)}
            return last[0]
        with mock.patch("hoard.downloader.check_integrity", check), \
                mock.patch("hoard.downloader.last_integrity", lambda: last[0]), \
                mock.patch("hoard.downloader.integrity_summary", lambda r: "summary"):
            for _ in range(3):
                job._verify(["booth"])
        self.assertEqual(news, [("checked", {"changed": 1, "missing": 2}), ("checked", {"changed": 0, "missing": 1})])


class AlertsInHoard(IsolatedTestCase):
    """The server's side: the addresses kept through /api/apprise (and never sent back), a test sent to them, what's
    sent chosen in Settings, and the tasks' news turned into what's sent."""

    def setUp(self):
        import http.client
        from hoard import server
        from hoard.safety import ACCESS_HEADER
        self.tmp = Path(tempfile.mkdtemp())
        for patch in (mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(self.tmp / "data")}),
                      mock.patch.object(server, "save_config"), mock.patch.object(alerts, "available", lambda: True),
                      mock.patch.object(alerts, "_kept", None), mock.patch.object(alerts, "_described", None)):
            patch.start()
            self.addCleanup(patch.stop)
        fake = fake_apprise()
        patch = mock.patch.dict(sys.modules, {"apprise": fake})
        patch.start()
        self.addCleanup(patch.stop)
        FakeApprise.sent, FakeApprise.accept = [], True
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.tmp / "dl"),
                                                       "allow_unprotected_signins": True}, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.addCleanup(vault.forget_key, self.srv.cfg, alerts.SECRET)

        def call(method, path, body=None):
            c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
            c.request(method, path, body=json.dumps(body) if body is not None else None,
                      headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key})
            r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
            return r.status, data
        self.call = call

    def test_without_apprise_hoard_says_what_it_is_and_how_to_get_it(self):
        """ "Apprise isn't installed. Run Setup again" didn't say what Apprise is for, and read as Settings' own Set up
        Hoard again, which doesn't install it. Now the test button and Settings say what it does and what to run."""
        with mock.patch.object(alerts, "available", lambda: False):
            status, answer = self.call("POST", "/api/apprise/test", {})
        self.assertEqual((status, answer["error"]), (400, alerts.NOT_INSTALLED))
        for words in ("Discord", "Setup.bat", "setup.sh"):
            self.assertIn(words, alerts.NOT_INSTALLED)
        page = (Path(alerts.__file__).parent / "web" / "shared.js").read_text(encoding="utf-8")
        self.assertIn(alerts.NOT_INSTALLED, page, "Settings says the same")
        self.assertNotIn("Run Setup again to install it", page)

    def test_addresses_kept_and_tested(self):
        """Issue #287: added, tested, changed and removed one at a time; the page only ever sees each one's service and
        what tells it apart, never a token."""
        self.assertEqual(self.call("GET", "/api/settings")[1]["apprise"], {"available": True, "kept": 0, "addresses": [], "events": []})
        self.assertEqual(self.call("POST", "/api/apprise/test", {})[0], 400, "nothing kept yet")
        self.assertEqual(self.call("POST", "/api/apprise", {"urls": "not an address"})[0], 400)
        hook, chat = "json://example.com/hook?token=SECRET123", "tgram://123456:BOTSECRET99/-1001234567890"
        status, answer = self.call("POST", "/api/apprise", {"action": "add", "urls": hook})
        self.assertEqual((status, answer["kept"]), (200, 1))
        status, answer = self.call("POST", "/api/apprise", {"action": "add", "urls": chat + "\n" + hook})
        self.assertEqual([(a["service"], a["label"]) for a in answer["addresses"]], [("Webhook", "example.com"), ("Telegram", "chat …7890")])
        status, settings = self.call("GET", "/api/settings")
        for secret in ("SECRET123", "BOTSECRET99", "123456:"):
            self.assertNotIn(secret, json.dumps(settings), "never sent back")
            self.assertNotIn(secret, json.dumps(answer))
            self.assertNotIn(secret, json.dumps(self.srv.cfg), "never in config.json")
        hook_id, chat_id = (a["id"] for a in answer["addresses"])
        self.assertEqual(self.call("POST", "/api/apprise/test", {"id": chat_id}), (200, {"ok": True, "error": None}))
        self.assertEqual(FakeApprise.sent[-1][0], [chat], "only that one")
        self.assertEqual(FakeApprise.sent[-1][2], "This is a test from **Hoard**: notifications through Apprise work.")
        self.assertEqual(self.call("POST", "/api/apprise/test", {"id": "nonsense"})[0], 400)
        status, answer = self.call("POST", "/api/apprise", {"action": "replace", "id": hook_id, "urls": "ntfys://ntfy.example.com/hoard-news"})
        self.assertEqual([a["service"] for a in answer["addresses"]], ["ntfy", "Telegram"], "in its place")
        self.assertEqual(self.call("POST", "/api/apprise", {"action": "remove", "id": hook_id})[0], 400, "gone already")
        status, answer = self.call("POST", "/api/apprise", {"action": "remove", "id": chat_id})
        self.assertEqual(alerts.urls(self.srv.cfg), ["ntfys://ntfy.example.com/hoard-news"])
        self.assertEqual(self.call("POST", "/api/apprise/test", {}), (200, {"ok": True, "error": None}))
        self.assertEqual(self.call("POST", "/api/settings", {"apprise_events": ["tasks", "nonsense", "new"]})[0], 200)
        self.assertEqual(self.srv.cfg["apprise_events"], ["new", "tasks"], "known ones only, in order")
        self.assertEqual(self.call("POST", "/api/apprise", {"forget": True}), (200, {"ok": True, "kept": 0, "addresses": []}))
        self.assertEqual(alerts.urls(self.srv.cfg), [])

    def test_the_tasks_news(self):
        """What each kind of news says, sent only for what's ticked: counts, never names."""
        alerts.save_urls(self.srv.cfg, ["json://example.com/hook"])
        self.srv.cfg["apprise_events"] = list(alerts.EVENTS)
        self.srv._news("found", {"new": 2, "updates": 1})
        self.srv._news("cheaper", 1)
        self.srv._news("checked", {"changed": 1, "missing": 3})
        self.srv._news("finished", {"task": "routine", "outcome": "done", "report": {"routine": {"new": 2, "updates": 0}}})
        self.srv._news("finished", {"task": "download", "outcome": "done", "report": {"new_assets": 1}})
        self.srv._news("finished", {"task": "list-files", "outcome": "done"})   # (a look, not news)
        self.srv.updates.on_available("5.2.0")
        for _ in range(100):
            if len(FakeApprise.sent) >= 7:
                break
            time.sleep(0.02)
        self.assertEqual([body for _, _, body in FakeApprise.sent], [
            "The routine check found **2 new products**. Open Hoard to choose what to download.",
            "The routine check found **1 update**. Open Hoard to choose what to download.",
            "**1 product** on your wishlists is cheaper than before.",
            "The check of your downloads found **1 file changed and 3 files missing**. Open Hoard to see what it found.",
            "The routine check found **2 new products**.",
            "**Download**: done (1 new).",
            "**Hoard 5.2.0** is available. Open Hoard to update."])
        self.assertEqual([title for _, title, _ in FakeApprise.sent][:3], ["New products to download", "Updates to download",
                                                                            "Cheaper on your wishlists"], "each its title")
        FakeApprise.sent.clear()
        self.srv.cfg["apprise_events"] = ["prices"]
        self.srv._news("finished", {"task": "download", "outcome": "failed", "report": {}})
        time.sleep(0.1)
        self.assertEqual(FakeApprise.sent, [], "tasks aren't ticked: nothing sent")


    def test_this_devices_news(self):
        """Issue #457: news shown on this device by the system itself, while Hoard runs as its app: what's chosen for
        it, with no Apprise address at all, in the pages' language; each saying in its title what happened; Counts only
        naming nothing; one notification where the routine check's finds were told already. Chosen in Settings, with
        a sample of each to see; Send a test sends a sample too."""
        from hoard import notify
        shown = []
        patch = mock.patch.object(notify, "show", lambda text, title=notify.TITLE, answer=False: shown.append((title, text)) or True)
        patch.start()
        self.addCleanup(patch.stop)
        self.srv._news("found", {"new": 2, "updates": 1})
        self.assertEqual(shown, [], "not Hoard's app: the system shows nothing")
        self.srv.can_notify = True
        self.srv._news("found", {"new": 2, "updates": 1})
        self.assertEqual(shown, [("Hoard", "Found 2 new products and 1 update. Open Hoard to choose what to download.")],
                         "as before: the routine check's finds, unless turned off, with no address kept")
        shown.clear()
        status, _ = self.call("POST", "/api/settings", {"device_events": ["tasks", "prices", "nonsense", "routine"]})
        self.assertEqual((status, self.srv.cfg["device_events"], self.srv.cfg["notify_found"]), (200, ["prices", "tasks", "routine"], False))
        self.assertEqual(self.call("GET", "/api/settings")[1]["device_events"], ["prices", "tasks", "routine"])
        self.srv._news("found", {"new": 2, "updates": 0})
        self.srv._news("finished", {"task": "download", "outcome": "partial", "report": {"new_assets": 2, "failed": 1}})
        fox = {"key": "booth:foxears", "store": "booth", "name": "Fox Ears", "url": "https://booth.pm/en/items/1", "was": "¥1,500",
               "now": "¥1,200", "was_amount": 1500, "now_amount": 1200, "currency": "JPY"}
        self.srv._news("cheaper", {"count": 1, "items": [fox]})
        self.srv._news("finished", {"task": "routine", "outcome": "done", "report": {"routine": {"new": 2, "updates": 0}}})
        self.assertEqual(shown, [("Download partly done", "2 new, 1 couldn't be downloaded. Open Tasks in Hoard to try again what couldn't be downloaded."),
                                 ("Fox Ears dropped to ¥1,200", "Was ¥1,500 JPY. Down ¥300 (20%)."),
                                 ("The routine check", "Found 2 new products. Open Hoard to choose what to download.")],
                         "what's chosen, each saying what happened (new products aren't chosen: the routine check says them)")
        shown.clear()
        self.srv.cfg["device_events"] = ["new", "routine"]
        self.srv._news("found", {"new": 2, "updates": 0})
        self.srv._news("finished", {"task": "routine", "outcome": "done", "report": {"routine": {"new": 2, "updates": 0}}})
        self.assertEqual(len(shown), 1, "told once, not twice")
        shown.clear()
        self.assertEqual(self.call("POST", "/api/settings", {"notify_counts_only": True, "device_events": ["prices", "tasks"]})[0], 200)
        self.srv._news("cheaper", {"count": 1, "items": [fox]})
        self.assertEqual(shown, [("A product on your wishlists got cheaper", "Open Hoard to see it.")], "Counts only: no name")
        shown.clear()
        self.srv.cfg["notify_counts_only"] = False
        self.srv.cfg["display"] = {**self.srv.cfg.get("display", {}), "language": "ja"}
        self.srv._news("finished", {"task": "download", "outcome": "failed", "report": {}})
        self.assertEqual(shown[-1][0], "ダウンロードが失敗しました", "in the pages' language")
        self.srv.cfg["display"]["language"] = "en"
        self.assertEqual(self.call("POST", "/api/notify/test", {"sample": "prices"}), (200, {"ok": True, "error": None}))
        self.assertEqual(shown[-1], ("Test: Galaxy Fit dropped to $20.13", "Was $20.15 USD. Down $0.02 (0.10%)."))
        self.srv.can_notify = False
        self.assertEqual(self.call("POST", "/api/notify/test", {"sample": "partial"})[0], 400, "only Hoard's app")
        # Send a test, with a sample of a kind of news
        self.assertEqual(self.call("POST", "/api/apprise", {"urls": "json://example.com/hook"})[0], 200)
        self.assertEqual(self.call("POST", "/api/apprise/test", {"sample": "partial"}), (200, {"ok": True, "error": None}))
        self.assertEqual(FakeApprise.sent[-1][1:], ("Test: Download partly done",
                                                    "**Download**: partly done (3 new, 1 updated, 1 couldn't be downloaded). "
                                                    "Open Tasks in Hoard to try again what couldn't be downloaded."))


    def until(self, check, what="it"):
        """Wait for the background worker (at most 5 s)."""
        for _ in range(250):
            if check():
                return
            time.sleep(0.02)
        self.fail(f"{what} didn't happen")

    def test_when_each_place_has_the_news(self):
        """Issue #457: each place (this device, each address) has the news right away, in the daily digest, or not at
        all; the digest comes once a day at its time, or when Settings sends it, each place its own."""
        from datetime import datetime
        from hoard import digest, notify
        shown = []
        patch = mock.patch.object(notify, "show", lambda text, title=notify.TITLE, answer=False: shown.append((title, text)) or True)
        patch.start()
        self.addCleanup(patch.stop)
        self.srv.can_notify = True
        nine = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0).timestamp()
        digest.take(nine - 86400 + 60)   # (yesterday's digest, sent just after its time)
        now_hook, later_hook = "json://example.com/now", "json://example.com/later"
        self.assertEqual(self.call("POST", "/api/apprise", {"action": "add", "urls": now_hook + "\n" + later_hook})[0], 200)
        now_id, later_id = alerts.address_id(now_hook), alerts.address_id(later_hook)
        got = self.call("GET", "/api/settings")[1]
        self.assertEqual((got["notify_delivery"], got["notify_digest_at"], got["digest_waiting"]),
                         ({"device": "immediate", now_id: "immediate", later_id: "immediate"}, "09:00", 0), "right away, until chosen")
        status, _ = self.call("POST", "/api/settings", {"apprise_events": ["tasks"], "device_events": ["tasks"], "notify_delivery": {
            later_id: "digest", "device": "digest", "nonsense": "off", now_id: "sometimes"}})
        self.assertEqual((status, self.srv.cfg["notify_delivery"]), (200, {"device": "digest", later_id: "digest"}),
                         "known places and choices only")
        self.srv._news("finished", {"task": "download", "outcome": "done", "report": {"new_assets": 1}})
        self.until(lambda: FakeApprise.sent and digest.waiting(later_id) == 1, "sending")
        where = lambda: [[u.split("?")[0] for u in to] for to, _, _ in FakeApprise.sent]   # noqa: E731 (a webhook's fields after ?)
        self.assertEqual(where(), [[now_hook]], "right away: only that one")
        self.assertEqual((shown, digest.waiting("device")), ([], 1), "this device's: kept for the digest")
        self.assertEqual(self.call("GET", "/api/settings")[1]["digest_waiting"], 2)
        self.assertFalse(self.srv.send_digest(nine - 60), "not its time yet")
        self.assertTrue(self.srv.send_digest(nine + 60))
        self.until(lambda: len(FakeApprise.sent) == 2, "the digest")
        self.assertEqual((where()[-1], *FakeApprise.sent[-1][1:]), ([later_hook], "Hoard's digest: 1 notification",
                                                                    "**Download finished**\n**Download**: done (1 new)."))
        self.assertEqual(shown, [("Hoard's digest: 1 notification", "Download finished")], "this device's, as one")
        self.assertEqual(digest.waiting(), 0)
        self.assertFalse(self.srv.send_digest(nine + 3600), "once a day")
        # Off, and back to right away (a choice set back is kept, not merged away)
        self.call("POST", "/api/settings", {"notify_delivery": {now_id: "off", later_id: "immediate", "device": "immediate"}})
        FakeApprise.sent.clear(), shown.clear()
        self.srv._news("finished", {"task": "download", "outcome": "failed", "report": {}})
        self.until(lambda: FakeApprise.sent, "sending")
        time.sleep(0.1)
        self.assertEqual(where(), [[later_hook]], "off: nothing; back to right away: sent")
        self.assertEqual([title for title, _ in shown], ["Download failed"])
        # Settings' checks, and Send it now
        for bad in ({"notify_digest_at": "25:00"}, {"notify_digest_at": 9}, {"price_rule": "sometimes"}, {"price_min_pct": 0},
                    {"price_min_pct": True}, {"price_min_pct": 91}):
            self.assertEqual(self.call("POST", "/api/settings", bad)[0], 400, bad)
        self.assertEqual(self.call("POST", "/api/notify/digest", {})[0], 400, "nothing waiting")
        self.call("POST", "/api/settings", {"notify_delivery": {later_id: "digest"}, "notify_digest_at": "18:30"})
        self.assertEqual(alerts.digest_at(self.srv.cfg), "18:30")
        self.srv._news("finished", {"task": "download", "outcome": "done", "report": {"new_assets": 2}})
        self.until(lambda: digest.waiting(later_id) == 1, "keeping it")
        self.assertEqual(self.call("POST", "/api/notify/digest", {}), (200, {"ok": True, "waiting": 0}))
        self.until(lambda: where()[-1] == [later_hook] and "digest" in FakeApprise.sent[-1][1], "the digest")

    def test_a_missed_digest_and_nothing_lost(self):
        """Issue #457: a digest whose time went by while Hoard was closed comes soon after it opens; and what's waiting
        is never lost: with notifications turned off, Apprise missing or the system not showing it, it stays for the
        next digest, as an address's news does when that address doesn't take it."""
        from datetime import datetime, timedelta
        from hoard import digest, notify
        at = lambda days, h, m=0: (datetime.now().replace(hour=h, minute=m, second=0, microsecond=0)  # noqa: E731
                                   + timedelta(days=days)).timestamp()
        digest.take(at(-2, 9, 1))   # (the last digest: the day before yesterday)
        digest.keep("tasks", "Download finished", "**Download**: done.", ["abc"])
        self.assertTrue(digest.due("09:00", at(0, 8, 30)), "yesterday's went by: it's due now, before today's time")
        self.assertFalse(digest.due("09:00", at(-2, 9, 30)), "sent today already")
        # what can't be sent stays
        self.srv.cfg["ui"] = {**self.srv.cfg.get("ui", {}), "features": {"notifications": False}}
        self.assertFalse(self.srv.send_digest(force=True))
        self.assertEqual(digest.waiting(), 1, "notifications turned off: it waits")
        self.srv.cfg["ui"]["features"] = {}
        with mock.patch.object(alerts, "available", lambda: False):
            self.assertFalse(self.srv.send_digest(force=True))
        self.assertEqual(digest.waiting("abc"), 1, "no Apprise: it waits")
        digest.keep("tasks", "Download failed", "", ["device"], device=("Download failed", "Open Tasks."))
        self.srv.can_notify = False
        with mock.patch.object(alerts, "send_digest", lambda cfg, news: True):
            self.assertFalse(self.srv.send_digest(force=True))
        self.assertEqual((digest.waiting("device"), digest.waiting("abc")), (1, 0), "not Hoard's app now: this device's waits")
        # an address that doesn't take it keeps its own news, and the next address still has its digest
        good, bad = "json://example.com/good", "json://example.com/bad"
        alerts.save_urls(self.srv.cfg, [bad, good])
        digest.keep("tasks", "Sync finished", "**Sync**: done.", [alerts.address_id(bad), alerts.address_id(good)])
        real = alerts.deliver
        with mock.patch.object(alerts, "deliver", lambda urls, *a, **k: "It didn't answer." if urls == [bad] else real(urls, *a, **k)):
            alerts.send_digest(self.srv.cfg, digest.take())
            self.until(lambda: digest.waiting(alerts.address_id(bad)) == 1, "keeping the one not taken")
        self.assertEqual(digest.waiting(alerts.address_id(good)), 0)
        self.assertTrue(any(to and to[0].startswith(good) for to, _, _ in FakeApprise.sent), "the next one still sent")

    def test_which_price_drops_are_news(self):
        """Issue #457: every drop, those that take off at least a share of the price, or only those that reach the
        target price you set on them; one that reaches its target is always news."""
        alerts.save_urls(self.srv.cfg, ["json://example.com/hook"])
        self.srv.cfg["apprise_events"] = ["prices"]
        fox = {"key": "booth:fox", "store": "booth", "name": "Fox Ears", "was": "¥1,500", "now": "¥1,200", "was_amount": 1500,
               "now_amount": 1200, "currency": "JPY"}   # (20% off)
        hat = {"key": "booth:hat", "store": "booth", "name": "Hat", "was": "$20.15", "now": "$20.13", "was_amount": 20.15,
               "now_amount": 20.13, "currency": "USD"}   # (0.1% off)
        bow = {"key": "booth:bow", "store": "booth", "name": "Tail Bow", "was": "¥900", "now": "¥850", "was_amount": 900,
               "now_amount": 850, "currency": "JPY", "target": 860, "reached": True}   # (5.6% off, to its target)

        def heard(**rule):
            self.assertEqual(self.call("POST", "/api/settings", rule)[0], 200)
            FakeApprise.sent.clear()
            self.srv._news("cheaper", {"count": 3, "items": [fox, hat, bow]})
            time.sleep(0.2)
            return [title for _, title, _ in FakeApprise.sent]
        self.assertEqual(heard(price_rule="any"), ["3 products on your wishlists are cheaper"])
        self.assertEqual(heard(price_rule="min", price_min_pct=10), ["2 products on your wishlists are cheaper"], "Fox Ears, Tail Bow")
        self.assertEqual(heard(price_rule="target"), ["Tail Bow dropped to ¥850"])
        self.assertIn("At or below your target of ¥860", FakeApprise.sent[-1][2])
        self.assertEqual(alerts.newsworthy({"price_rule": "min", "price_min_pct": 50}, [fox, hat, bow]), [bow], "its target: always")
        self.assertEqual(alerts.newsworthy({"price_rule": "target"}, [fox, hat]), [])
        FakeApprise.sent.clear()
        self.srv._news("cheaper", {"count": 2, "items": [fox, hat]})
        time.sleep(0.2)
        self.assertEqual(FakeApprise.sent, [], "none of them news: nothing sent")
        self.assertEqual(alerts.price_rule({"price_rule": "nonsense", "price_min_pct": 500}), ("any", 10))


class Addresses(IsolatedTestCase):
    """Issues #285, #287: what Settings is shown of an address (never a secret), and how one is sent to."""

    def test_described_without_secrets(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_pages import APPRISE_BUILT
        secrets = {"discord": ["AbC-dEf_123"], "telegram": ["ABC-def_ghi", "123456:"], "ntfy": ["my-hoard"],
                   "email": ["app%20pass", "app pass", "you:"], "pushover": ["fakeapptoken", "fakeuserkey"],
                   "slack": ["BFAKE", "notarealtoken"], "matrix": ["pw@", "bot:"], "gotify": ["AbCdEf123"], "webhook": ["abc%2Fd", "token"]}
        for service, _, address in APPRISE_BUILT:
            d = alerts.describe(address)
            self.assertRegex(d["id"], r"^[0-9a-f]{16}$")
            for secret in secrets[service]:
                self.assertNotIn(secret, json.dumps(d), f"{service}: {d}")
        self.assertEqual(alerts.describe("discord://123456789012345678/AbC")["label"], "webhook …5678")
        native = alerts.describe("https://discord.com/api/webhooks/123456789012345678/AbCdEf")   # (pasted as it is)
        self.assertEqual((native["service"], native["label"]), ("Discord", "webhook …5678"))
        self.assertEqual(alerts.describe("mailtos://you:pw@gmail.com?to=me%40example.org")["label"], "to m•••@example.org")
        self.assertEqual(alerts.describe("weird://user:pass@example.com/x")["label"], "example.com", "never its user and password")

    def test_a_discord_address_asks_for_an_embed(self):
        self.assertEqual(alerts.rich("discord://1/abc", "https://booth.pm/en/items/1"),
                         "discord://1/abc?format=markdown&footer=yes&image=yes&href=https%3A%2F%2Fbooth.pm%2Fen%2Fitems%2F1")
        self.assertEqual(alerts.rich("discord://1/abc?format=text&footer=no"), "discord://1/abc?format=text&footer=no&image=yes",
                         "what you set on it stays")
        self.assertEqual(alerts.rich("https://discord.com/api/webhooks/1/abc"), "https://discord.com/api/webhooks/1/abc?format=markdown&footer=yes&image=yes")
        self.assertEqual(alerts.rich("tgram://1:a/2", "https://booth.pm/x"), "tgram://1:a/2", "others as they are")
        self.assertEqual(alerts.rich("discord://1/abc", "javascript:alert(1)"), "discord://1/abc?format=markdown&footer=yes&image=yes")

    def test_a_wishlists_cheaper_products_at_a_glance(self):
        """Issues #285, #457: the title says the new price (or how many), each product its old price struck out, its new
        one and how much less, linked to its store page only; on Discord an embed each with its own picture, large;
        Counts only names none."""
        self.assertEqual(alerts.price_change({"was": "$20.15", "now": "$20.13", "was_amount": 20.15, "now_amount": 20.13, "currency": "USD"}),
                         {"was": "$20.15", "now": "$20.13", "cur": "USD", "down": "$0.02", "pct": "0.10%", "target": "", "goal": ""},
                         "the issue's own example")
        self.assertEqual([alerts.money(like, n) for like, n in (("¥1,500", 300), ("20,13 €", 0.02), ("1.234,56 €", 1000), ("£1,234.50", 1000.5))],
                         ["¥300", "0,02 €", "1.000,00 €", "£1,000.50"])
        self.assertEqual(alerts.price_change({"was": "¥1,500", "now": "$9", "was_amount": 1500, "now_amount": 9})["down"], "",
                         "no amount without one currency")
        fox = {"store": "booth", "name": "Fox [Ears]", "url": "https://booth.pm/en/items/1", "was": "¥1,500", "now": "¥1,200",
               "was_amount": 1500, "now_amount": 1200, "currency": "JPY", "picture_url": "https://booth.pximg.net/c/300x300/fox.jpg"}
        tail = {"store": "booth", "name": "Tail", "url": "https://evil.example/x", "was": "¥900", "now": "¥800",
                "was_amount": 900, "now_amount": 800, "currency": "JPY"}
        one = alerts.cheaper_message(1, [fox])
        self.assertEqual(one["title"], "Fox [Ears] dropped to ¥1,200")
        self.assertEqual(one["body"].splitlines(), ["[Fox \\[Ears\\]](https://booth.pm/en/items/1)", "~~¥1,500~~ → **¥1,200** JPY",
                                                    "**↓ Down ¥300 (20%)**"])
        self.assertEqual(one["device"], ("Fox [Ears] dropped to ¥1,200", "Was ¥1,500 JPY. Down ¥300 (20%)."))
        (embed,) = one["discord"]["embeds"]
        self.assertEqual((embed["title"], embed["url"], embed["image"]["url"], embed["color"]),
                         ("Fox [Ears] dropped to ¥1,200", fox["url"], fox["picture_url"], int("F0B429", 16)))
        self.assertEqual((one["discord"]["username"], one["discord"]["avatar_url"]), ("Hoard", alerts.HOARD_ICON), "Hoard's own avatar")
        many = alerts.cheaper_message(7, [fox, tail])
        self.assertEqual(many["title"], "7 products on your wishlists are cheaper")
        self.assertEqual(many["body"].splitlines(), ["**7 products** on your wishlists are cheaper than before.",
                                                     "- [Fox \\[Ears\\]](https://booth.pm/en/items/1): ~~¥1,500~~ → **¥1,200** JPY, ↓ down ¥300 (20%)",
                                                     "- Tail: ~~¥900~~ → **¥800** JPY, ↓ down ¥100 (11%)", "- and 5 more"])
        self.assertEqual(many["link"], "https://booth.pm/en/items/1", "only a store's own page")
        first, second = many["discord"]["embeds"]
        self.assertEqual((first["image"]["url"], "image" in second, "url" in second), (fox["picture_url"], False, False),
                         "each its own picture (none: the text alone), and no link that isn't a store's")
        self.assertEqual(many["discord"]["content"], "**7 products** on your wishlists are cheaper than before.\nAnd 5 more: open Hoard to see them.")
        private = alerts.cheaper_message(7, [fox, tail], private=True)
        self.assertEqual((private["title"], private["body"], private["link"], private["discord"]),
                         ("Cheaper on your wishlists", "**7 products** on your wishlists are cheaper than before.", None, None))
        self.assertEqual(private["device"], ("7 products on your wishlists got cheaper", "Open Hoard to see them."))
        self.assertNotIn("Fox", json.dumps(private), "Counts only: no names")
        self.assertEqual(alerts.plain(many["body"]).splitlines()[1],
                         "- Fox [Ears] (https://booth.pm/en/items/1): ¥1,500 → ¥1,200 JPY, ↓ down ¥300 (20%)", "plain text")

    def test_the_wiki_says_a_price_drop_names_its_product(self):
        """A wishlist's price drop names the product unless Counts only is ticked, so the FAQ and Security and privacy
        pages (and their translations) don't say that a notification never names one."""
        fox = {"store": "booth", "name": "Fox", "url": "https://booth.pm/en/items/1", "was": "¥1,500", "now": "¥1,200",
               "was_amount": 1500, "now_amount": 1200, "currency": "JPY"}
        self.assertIn("Fox", alerts.cheaper_message(1, [fox])["title"])
        self.assertNotIn("Fox", json.dumps(alerts.cheaper_message(1, [fox], private=True)))
        wiki = Path(__file__).resolve().parent.parent / "wiki"
        for page, said in (("FAQ.md", "unless you tick **Counts only**"), ("Security-and-Privacy.md", "unless you tick **Counts only**"),
                           ("ja/よくある質問.md", "**数だけ**"), ("ja/セキュリティとプライバシー.md", "**数だけ**"),
                           ("ko/자주-묻는-질문.md", "**개수만**"), ("ko/보안과-개인정보.md", "**개수만**")):
            text = " ".join((wiki / page).read_text("utf-8").split())
            self.assertIn(said, text, page)
            for never in ("Only counts are sent, never a product's name", "What's sent says how many (3 new products, a task done), never",
                          "送るのは件数だけ", "送る内容は件数", "보내는 건 개수뿐", "보내는 내용은 개수"):
                self.assertNotIn(never, text, page)

    def test_the_digest_says_it_all_in_one(self):
        """Issue #457: the daily digest, one message: each piece's title in bold and its words, oldest first, the first
        SHOWN of them, then how many more; on this device, how many and the first few titles."""
        from hoard import digest
        news = [{"title": f"News *{n}*", "body": "Its words.", "to": ["x"], "device": [f"T{n}", "x"]} for n in range(25)]
        title, body = digest.message(news)
        self.assertEqual(title, "Hoard's digest: 25 notifications")
        self.assertTrue(body.startswith("**News \\*0\\***\nIts words.\n\n**News \\*1\\***"), body[:60])
        self.assertTrue(body.endswith("\n\nAnd 5 more: open Hoard to see what happened."), body[-60:])
        self.assertEqual(digest.message(news[:1])[0], "Hoard's digest: 1 notification")
        self.assertEqual(digest.device_message(news), ("Hoard's digest: 25 notifications", "T0 · T1 · T2 · and 22 more"))
        drop = {"event": "prices", "title": "Galaxy Fit dropped to $20.13", "body": "~~$20.15~~ → **$20.13**", "to": ["x"],
                "device": ["Galaxy Fit dropped to $20.13", "Was $20.15."]}
        self.assertEqual(digest.message([drop], private=True)[1], "**Cheaper on your wishlists**",
                         "Counts only, turned on since: no name, no price")
        self.assertEqual(digest.device_message([drop], "ja", private=True)[1], "ほしい物リストの値下がり")
        self.assertIn("Galaxy Fit", digest.message([drop])[1])
        long = [{**n, "body": "x" * 1500} for n in news[:5]]
        self.assertLessEqual(len(digest.message(long)[1]), digest.MAX_BODY + 100, "never longer than a message can be")

    def test_a_webhook_gets_fields_of_its_own(self):
        """Issue #457: a JSON, form or XML webhook is sent the event and its counts as fields (Apprise's :name=value);
        one set on the address stays; other services are as they were."""
        self.assertEqual(alerts.structured("json://example.com/hook", {"event": "prices", "count": 3}),
                         "json://example.com/hook?:event=prices&:count=3")
        self.assertEqual(alerts.structured("jsons://example.com/hook?:event=mine", {"event": "prices", "count": 3}),
                         "jsons://example.com/hook?:event=mine&:count=3", "yours stays")
        self.assertEqual(alerts.structured("tgram://1:a/2", {"event": "prices"}), "tgram://1:a/2")
        self.assertEqual(alerts.structured("json://example.com/hook", {"Bad Name": 1, "outcome": None}), "json://example.com/hook")

    def test_this_devices_choices(self):
        """Issue #457: what this device shows: as chosen, or, before that, the routine check's finds unless they were
        turned off; Counts only is off unless turned on."""
        self.assertEqual(alerts.device_chosen({}), {"new", "updates"})
        self.assertEqual(alerts.device_chosen({"notify_found": False}), set())
        self.assertEqual(alerts.device_chosen({"device_events": ["prices", "nonsense", "tasks"]}), {"prices", "tasks"})
        self.assertEqual(alerts.device_chosen({"device_events": [], "notify_found": True}), set())
        self.assertFalse(alerts.counts_only({}))
        self.assertTrue(alerts.counts_only({"notify_counts_only": True}))
        test = alerts.sample("prices")
        self.assertEqual((test["title"], test["device"][0]), ("Test: Galaxy Fit dropped to $20.13", "Test: Galaxy Fit dropped to $20.13"))
        self.assertEqual(test["device"][1], "Was $20.15 USD. Down $0.02 (0.10%).")
        self.assertEqual(alerts.sample("partial")["title"], "Test: Download partly done")
        self.assertIsNone(alerts.sample("nonsense"))


@unittest.skipUnless(importlib.util.find_spec("apprise"), "Apprise isn't installed here")
class RealApprise(IsolatedTestCase):
    """Issue #237: Send a test, through Apprise itself, reaches a service (one on this computer, answering as a webhook
    would), and a service that refuses it says why, its address never in what's said."""

    def test_a_test_reaches_the_service(self):
        heard = []

        class Hook(http.server.BaseHTTPRequestHandler):
            """A webhook: takes what's sent to /ok, refuses the rest."""
            def do_POST(self):
                heard.append((self.path, json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))))
                self.send_response(200 if self.path.startswith("/ok") else 401)
                self.end_headers()

            def log_message(self, *args):
                pass
        hook = http.server.HTTPServer(("127.0.0.1", 0), Hook)
        threading.Thread(target=hook.serve_forever, daemon=True).start()
        self.addCleanup(hook.server_close)
        self.addCleanup(hook.shutdown)
        port = hook.server_port
        with mock.patch.object(alerts, "log"):
            self.assertIsNone(alerts.deliver([f"json://127.0.0.1:{port}/ok"], "This is a test from Hoard."))
            said = alerts.deliver([f"json://127.0.0.1:{port}/SECRET1234"], "hi")
        self.assertEqual(heard[0][0], "/ok")
        self.assertEqual((heard[0][1]["title"], heard[0][1]["message"]), ("Hoard", "This is a test from Hoard."))
        self.assertIn("didn't take it", said)
        self.assertIn("401", said, "what the service answered")
        self.assertNotIn("SECRET1234", said)

    def test_discord_gets_an_embed_and_a_plain_service_text(self):
        """Issues #285, #330, #457: a stand-in Discord webhook is sent an embed in Hoard's colour, with its title, what
        happened and the link, and a plain webhook the same, with the news's fields of its own; cheaper products go to
        Discord as Hoard's own embeds, each with its picture, large; a service that shows only text gets text."""
        posted, heard = [], []

        class Answer:
            status_code, content, text, headers = 204, b"", "", {}

        def post(url, data=None, json=None, headers=None, **kw):
            posted.append((url, json if json is not None else data))
            return Answer()

        class Hook(http.server.BaseHTTPRequestHandler):
            """A plain webhook."""
            def do_POST(self):
                heard.append(json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0))))
                self.send_response(200)
                self.end_headers()

            def log_message(self, *args):
                pass
        hook = http.server.HTTPServer(("127.0.0.1", 0), Hook)
        threading.Thread(target=hook.serve_forever, daemon=True).start()
        self.addCleanup(hook.server_close)
        self.addCleanup(hook.shutdown)
        record = {"task": "download", "outcome": "done", "report": {"new_assets": 2}}
        with mock.patch("requests.post", post), mock.patch.object(alerts, "log"):
            said = alerts.deliver(["discord://123456789012345678/WebhookToken_abc", f"json://127.0.0.1:{hook.server_port}/ok"],
                                  alerts.task_text(record), title=alerts.task_title(record), event="tasks", link=alerts.HOARD_URL,
                                  fields={"event": "task", "task": "download", "outcome": "done"})
        self.assertIsNone(said)
        (url, payload), = [x for x in posted if "discord" in x[0]]
        payload = payload if isinstance(payload, dict) else json.loads(payload)
        (embed,) = payload["embeds"]
        self.assertEqual((embed["title"], embed["color"], embed["url"]), ("Download finished", int("F0B429", 16), alerts.HOARD_URL))
        self.assertIn("2 new", embed["description"])
        self.assertEqual(embed["author"]["name"], "Hoard")
        self.assertIn("hoard-256.png", embed["thumbnail"]["url"])
        self.assertEqual((heard[0]["title"], heard[0]["event"], heard[0]["task"], heard[0]["outcome"]),
                         ("Download finished", "task", "download", "done"), "a webhook's fields of its own (issue #457)")
        # issue #330: with a product's picture, Apprise's embed shows it itself, and no file is posted under the embed
        posted.clear()
        where = "https://booth.pximg.net/c/300x300/fox.jpg"
        with mock.patch("requests.post", post), mock.patch.object(alerts, "log"):
            self.assertIsNone(alerts.deliver(["discord://123456789012345678/WebhookToken_abc"], "**Fox Ears** is cheaper.",
                                             title="Cheaper on your wishlists", event="prices", picture=(b"\x89PNG\r\n", "image/png"),
                                             picture_url=where))
        self.assertEqual(len(posted), 1, "the embed alone: nothing posted beside it")
        payload = posted[0][1] if isinstance(posted[0][1], dict) else json.loads(posted[0][1])
        (embed,) = payload["embeds"]
        self.assertEqual(embed["thumbnail"]["url"], where)
        self.assertIn("hoard-256.png", embed["footer"]["icon_url"], "Hoard's icon stays in the footer")
        # issue #457: cheaper products as Hoard's own embeds (Apprise's template), each with its picture, large
        fox = {"store": "booth", "name": "Fox Ears", "url": "https://booth.pm/en/items/1", "was": "¥1,500", "now": "¥1,200",
               "was_amount": 1500, "now_amount": 1200, "currency": "JPY", "picture_url": where}
        tail = {"store": "booth", "name": "Tail {{app_title}}", "url": "https://booth.pm/en/items/2", "was": "¥900", "now": "¥800",
                "was_amount": 900, "now_amount": 800, "currency": "JPY"}
        msg = alerts.cheaper_message(2, [fox, tail])
        posted.clear()
        heard.clear()
        import apprise.plugins.discord as discord_plugin
        real_open = open

        def windows_open(path, *args, **kw):   # (Apprise opens the payload's file in the computer's own encoding)
            return real_open(path, *args, **{**kw, "encoding": kw.get("encoding") or "cp1252"})
        with mock.patch("requests.post", post), mock.patch.object(alerts, "log"), \
                mock.patch.object(discord_plugin, "open", windows_open, create=True):
            self.assertIsNone(alerts.deliver(["discord://123456789012345678/WebhookToken_abc", f"json://127.0.0.1:{hook.server_port}/ok"],
                                             msg["body"], title=msg["title"], event="prices", link=msg["link"],
                                             picture=(b"\x89PNG\r\n", "image/png"), picture_url=msg["picture_url"],
                                             discord=msg["discord"], fields={"event": "prices", "count": 2}))
        (url, payload), = [x for x in posted if "discord" in x[0]]
        payload = payload if isinstance(payload, dict) else json.loads(payload)
        self.assertEqual(payload["embeds"], msg["discord"]["embeds"], "as Hoard made them, ¥ and all, on Windows too")
        self.assertIn("Tail {{app_title}}", json.dumps(payload["embeds"], ensure_ascii=False), "a name's braces aren't filled in")
        self.assertEqual([e.get("image", {}).get("url") for e in payload["embeds"]], [where, None], "each its own picture")
        self.assertEqual((payload["username"], payload["avatar_url"]), ("Hoard", alerts.HOARD_ICON))
        self.assertEqual(payload["content"], "**2 products** on your wishlists are cheaper than before.")
        self.assertEqual(len([x for x in posted if "discord" in x[0]]), 1, "one message, no file under it")
        self.assertEqual((heard[0]["title"], heard[0]["event"], heard[0]["count"]), ("2 products on your wishlists are cheaper", "prices", "2"))
        self.assertFalse(list(Path(tempfile.gettempdir()).glob("hoard-discord-*.json")), "the payload's file is gone after")
        # a service that shows only plain text gets it as text
        sent = []

        class TextOnly:
            service_name = "Text"

            def resolve_format(self, wanted):
                return types.SimpleNamespace(value="text")

            def notify(self, body, title, body_format=None, **kw):
                sent.append((body, body_format))
                return True
        import apprise
        with mock.patch.object(apprise.Apprise, "__iter__", lambda self: iter([TextOnly()])), \
                mock.patch.object(apprise.Apprise, "add", lambda self, u: True), mock.patch.object(alerts, "log"):
            alerts.deliver(["text://x"], msg["body"], title=msg["title"])
        self.assertEqual(sent[0][0].splitlines()[1], "- Fox Ears (https://booth.pm/en/items/1): ¥1,500 → ¥1,200 JPY, ↓ down ¥300 (20%)")
        self.assertNotIn("**", sent[0][0])

    def test_built_addresses_are_ones_apprise_takes(self):
        """Issue #239: every address Build an address makes (tests/test_pages.py's APPRISE_BUILT) is one Apprise takes."""
        import apprise
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from test_pages import APPRISE_BUILT
        for service, _, address in APPRISE_BUILT:
            self.assertTrue(apprise.Apprise().add(address), f"{service}: {address}")


if __name__ == "__main__":
    unittest.main()
