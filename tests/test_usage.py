"""Anonymous counts (hoard/usage.py): off unless you turn them on, exactly three things, once a day at most, from
Hoard's own builds only, and only to Hoard's counter. The counter itself and the website's page are tested in
tests/test_stats_page.py (they arrive with that page)."""
from __future__ import annotations

import json
import subprocess
import os
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hoard import __version__, backup, config, egress, server, shell, usage  # noqa: E402
from hoard.api import settings as settings_api  # noqa: E402
from hoard.paths import data_dir  # noqa: E402

NOW = 1798027200.0          # 2026-12-23 12:00 UTC
TOMORROW = NOW + 86400


class _Answer:
    def __init__(self, status):
        self.status_code = status
        self.content = b""


def _forget():
    try:
        os.remove(data_dir() / "usage.json")
    except OSError:
        pass
    from hoard import storage
    if storage.is_file(data_dir() / "usage.json"):
        storage.write_document(data_dir() / "usage.json", "{}")


class Setting(IsolatedTestCase):
    def test_off_unless_you_turn_it_on(self):
        self.assertIs(config.DEFAULT_CONFIG["share_counts"], False)
        cfg = json.loads(json.dumps(config.DEFAULT_CONFIG))
        self.assertFalse(usage.on(cfg))
        self.assertEqual(server.public_settings(cfg)["share_counts"], False)
        for odd in (1, "yes", "true", [True], {"on": True}, None):
            self.assertEqual(server.apply_settings(cfg, {"share_counts": odd}), {"share_counts": False}, odd)
        self.assertEqual(server.apply_settings(cfg, {"share_counts": True}), {"share_counts": True})
        self.assertNotIn("share_counts", backup.SETTINGS, "a backup never turns it on on another computer")

    def test_settings_say_whether_this_build_sends_them(self):
        cfg = json.loads(json.dumps(config.DEFAULT_CONFIG))
        with mock.patch.object(shell, "BUILD", False):
            self.assertIs(server.public_settings(cfg)["counts_sent_by_build"], False)
        with mock.patch.object(shell, "BUILD", True):
            self.assertIs(server.public_settings(cfg)["counts_sent_by_build"], True)

    def test_settings_show_it_and_what_is_sent(self):
        page = (REPO / "hoard" / "web" / "library.html").read_text("utf-8")
        self.assertIn('<input type="checkbox" id="setCounts"> Share anonymous counts</label>', page)
        self.assertIn('id="countsShow"', page)
        self.assertIn('<pre class="counts-ping" id="countsPing" translate="no"></pre>', page)
        js = (REPO / "hoard" / "web" / "shared.js").read_text("utf-8")
        self.assertIn('case "setCounts": uiSave({ counts_asked: true }); return { share_counts: el.checked };', js)
        self.assertIn('$("#countsPing").textContent = JSON.stringify(d.ping, null, 2);', js, "shown as text, word for word")
        self.assertIn("'part-counts'", (REPO / "ui" / "settings.js").read_text("utf-8"))


class Ping(IsolatedTestCase):
    def setUp(self):
        _forget()

    def test_exactly_three_things(self):
        p = usage.ping(1234, NOW)
        self.assertEqual(set(p), {"v", "since", "assets"})
        self.assertEqual(p["v"], __version__)
        self.assertRegex(p["since"], r"^20\d\d-(0[1-9]|1[0-2])$")
        self.assertEqual(p["assets"], 1230)

    def test_counts_are_rounded_to_ten(self):
        self.assertEqual([usage.rounded(n) for n in (0, 4, 5, 14, 15, 123, 99999, 10 ** 7, -3)],
                         [0, 0, 10, 10, 20, 120, 100000, 100000, 0])

    def test_the_install_month_is_worked_out_once_then_kept(self):
        with mock.patch.object(usage, "_first_seen", return_value=NOW - 400 * 86400):
            self.assertEqual(usage.installed_month(NOW), "2025-11")
        with mock.patch.object(usage, "_first_seen", return_value=NOW):
            self.assertEqual(usage.installed_month(NOW), "2025-11", "kept, not worked out again")
        _forget()
        with mock.patch.object(usage, "_first_seen", return_value=0.0):
            self.assertEqual(usage.installed_month(NOW), usage.FIRST_MONTH, "never older than the counter takes")
        _forget()
        with mock.patch.object(usage, "_first_seen", return_value=NOW + 90 * 86400):
            self.assertEqual(usage.installed_month(NOW), "2026-12", "never in the future")

    def test_what_is_counted(self):
        items = [{"store": "booth", "name": "Rusk", "id": 1, "tag_key": "booth:rusk"},
                 {"store": "gumroad", "name": "Tail", "id": 2, "tag_key": "gumroad:tail"},
                 {"store": "booth", "name": "Secret", "id": 3, "tag_key": "booth:secret"}]
        downloaded = [{"tag_key": "booth:rusk"}, {"tag_key": "local:my-shader"}, {"tag_key": ""}]
        self.assertEqual(usage.count(items, downloaded, {"booth:secret"}), 3, "each once, Local's too, not hidden ones")
        self.assertEqual(usage.count([], [], set()), 0)


class Sending(IsolatedTestCase):
    def setUp(self):
        _forget()
        self.cfg = {"share_counts": True}
        patch = mock.patch.object(shell, "BUILD", True)
        patch.start()
        self.addCleanup(patch.stop)
        first = mock.patch.object(usage, "_first_seen", return_value=NOW - 40 * 86400)
        first.start()
        self.addCleanup(first.stop)

    def test_sent_once_a_day_to_the_counter_only(self):
        with mock.patch.object(egress, "send", return_value=_Answer(204)) as sent:
            self.assertTrue(usage.send(self.cfg, 457, NOW))
            self.assertFalse(usage.send(self.cfg, 457, NOW + 3600), "once a day")
            self.assertTrue(usage.send(self.cfg, 461, TOMORROW))
        self.assertEqual(sent.call_count, 2)
        args, kwargs = sent.call_args_list[0]
        self.assertEqual(args, ("POST", "https://hoard-stats.furryup.link/v1/ping", "Hoard"),
                         "no version or computer in the user agent: the version is in the ping")
        self.assertEqual(kwargs["json"], {"v": __version__, "since": "2026-11", "assets": 460})
        self.assertEqual(set(kwargs), {"json", "timeout", "headers"})
        self.assertEqual(kwargs["headers"], {"Accept": "application/json"})
        self.assertEqual(usage.preview(self.cfg, 0, TOMORROW)["sent"], "2026-12-24")

    def test_one_that_gets_no_answer_waits_for_tomorrow(self):
        import requests
        with mock.patch.object(egress, "send", side_effect=requests.ConnectionError("offline")) as sent:
            self.assertFalse(usage.send(self.cfg, 10, NOW))
            self.assertFalse(usage.send(self.cfg, 10, NOW + 3600))
        self.assertEqual(sent.call_count, 1)
        with mock.patch.object(egress, "send", return_value=_Answer(503)):
            self.assertFalse(usage.send(self.cfg, 10, TOMORROW))
        self.assertEqual(usage.preview(self.cfg, 0, TOMORROW)["sent"], "", "none taken yet")

    def test_nothing_is_sent_while_it_is_off_or_from_source(self):
        with mock.patch.object(egress, "send") as sent:
            self.assertFalse(usage.send({"share_counts": False}, 10, NOW))
            self.assertFalse(usage.send({}, 10, NOW))
            with mock.patch.object(shell, "BUILD", False):
                self.assertFalse(usage.send(self.cfg, 10, NOW), "a copy run from source never adds to the numbers")
        sent.assert_not_called()

    def test_the_hourly_look_sends_only_when_due(self):
        srv = mock.Mock()
        srv.cfg = {"share_counts": False}
        with mock.patch.object(usage, "send") as send, mock.patch.object(usage, "assets_of") as assets:
            usage.tick(srv)
            send.assert_not_called()
            assets.assert_not_called()
            srv.cfg = self.cfg
            assets.return_value = 77
            usage.tick(srv)
            send.assert_called_once_with(self.cfg, 77)
        source = (REPO / "hoard" / "server.py").read_text("utf-8")
        self.assertIn('self.scheduler.add("share-counts", "Share anonymous counts", lambda context: usage.tick(self),', source)

    def test_only_to_hoards_own_counter(self):
        self.assertEqual(usage.SERVER, "https://hoard-stats.furryup.link")
        code = (REPO / "hoard" / "usage.py").read_text("utf-8")
        self.assertEqual(code.count("egress.send("), 1, "one request, the ping")
        self.assertNotIn("jinxxy", code.lower())


class ShowWhatsSent(IsolatedTestCase):
    def setUp(self):
        _forget()

    def test_it_shows_the_ping_and_sends_nothing(self):
        handler = mock.Mock()
        handler.server.cfg = {"share_counts": False}
        handler._json = lambda body: body
        with mock.patch.object(usage, "assets_of", return_value=1234), mock.patch.object(egress, "send") as sent, \
             mock.patch.object(shell, "BUILD", True):
            shown = settings_api.get_api_usage(handler, "/api/usage", None, {})
        sent.assert_not_called()
        self.assertEqual(shown["to"], "https://hoard-stats.furryup.link/v1/ping")
        self.assertEqual(shown["ping"]["assets"], 1230)
        self.assertEqual(set(shown["ping"]), {"v", "since", "assets"})
        self.assertEqual((shown["on"], shown["official"], shown["sent"]), (False, True, ""))

    def test_a_library_that_cant_be_read_shows_none(self):
        handler = mock.Mock()
        handler.server.cfg = {}
        handler._json = lambda body: body
        with mock.patch.object(usage, "assets_of", side_effect=OSError("busy")):
            self.assertEqual(settings_api.get_api_usage(handler, "/api/usage", None, {})["ping"]["assets"], 0)


if __name__ == "__main__":
    unittest.main()
