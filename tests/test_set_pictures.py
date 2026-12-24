"""Issue #471: the pictures of the products in sets and wishlists, yours or not, kept for offline use when a list is
imported or read: each fetched once (whichever lists it's in), read from disk afterwards (a restart with no
connection still shows it), one that can't be had left for next time, and only while Save images for offline use
is on."""
from __future__ import annotations

import http.client
import json
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from tests.test_sets import packed
from hoard import config, jobs, library, server, sets
from hoard.safety import ACCESS_HEADER

PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 64
PIC = "https://booth.pximg.net/c/{}.jpg".format


def code(name, *rows):
    """A shared set's code, with these (id, name, picture) rows, all Booth's."""
    return packed({"v": 1, "n": name, "i": [["booth", i, n, "Kitsu", f"https://booth.pm/ja/items/{i}", pic, 0]
                                           for i, n, pic in rows]})


class Network:
    """library.fetch_public, standing in: each address asked for, and whether it answers."""

    def __init__(self):
        self.asked, self.up = [], True

    def __call__(self, url, headers=None, most=None, hosts=None):
        self.asked.append((url, hosts))
        return (PNG, "image/png") if self.up else None


class Kept(IsolatedTestCase):
    """sets.cache_pictures."""

    def setUp(self):
        shutil.rmtree(library.THUMB_DIR, ignore_errors=True)   # (the class's data folder: each test starts with none kept)
        self.net = Network()
        patch = mock.patch.object(library, "fetch_public", self.net)
        patch.start()
        self.addCleanup(patch.stop)
        store = sets.SetStore()
        self.fox = store.change({"action": "import", "code": code("Fox", ("1", "Rusk", PIC(1)), ("2", "Tail", PIC(2)))})["made"]
        self.cat = store.change({"action": "import", "code": code("Cat", ("2", "Tail", PIC(2)), ("3", "Ears", ""))})["made"]

    def test_each_picture_once_then_from_disk(self):
        self.assertEqual(sets.cache_pictures(), {"pictures": 2, "saved": 2}, "Tail's picture is in both: once")
        self.assertEqual(sorted(u for u, _ in self.net.asked), [PIC(1), PIC(2)])
        self.assertEqual({h for _, h in self.net.asked}, {sets.STORE_IMAGE_HOSTS["booth"]}, "only from its store's host")
        self.net.asked.clear()
        self.net.up = False   # (a restart with no connection)
        self.assertEqual(sets.cache_pictures(), {"pictures": 2, "saved": 2})
        self.assertEqual(self.net.asked, [], "kept on disk: not asked for again")
        self.assertEqual(library.fetch_picture(PIC(1), "https://booth.pm/"), (PNG, "image/png"), "shown offline")

    def test_kept_ones_found_by_name_and_not_read_again(self):
        """A picture kept already is found by its own name (never by listing the pictures folder, thousands of files
        for a big library) and isn't read again each run: cache_pictures only looks for it."""
        sets.cache_pictures()
        with mock.patch.object(Path, "glob", side_effect=AssertionError("listed the pictures folder")), \
                mock.patch.object(Path, "read_bytes", side_effect=AssertionError("read a kept picture")):
            self.assertEqual(sets.cache_pictures(), {"pictures": 2, "saved": 2})
        with mock.patch.object(Path, "glob", side_effect=AssertionError("listed the pictures folder")):
            self.assertEqual(library.fetch_picture(PIC(1), "https://booth.pm/"), (PNG, "image/png"))
        self.assertTrue(library.picture_saved(PIC(2)))
        self.assertFalse(library.picture_saved(PIC(9)))

    def test_one_left_by_an_older_version_is_fetched_again(self):
        import hashlib
        library.THUMB_DIR.mkdir(parents=True, exist_ok=True)
        old = library.THUMB_DIR / (hashlib.sha1(PIC(1).encode()).hexdigest() + ".svg")
        old.write_text("<svg/>")
        self.assertFalse(library.picture_saved(PIC(1)), "an SVG isn't a picture Hoard shows")
        self.assertEqual(library.fetch_picture(PIC(1), "https://booth.pm/"), (PNG, "image/png"))
        self.assertFalse(old.exists(), "the old one is deleted as the picture is fetched")

    def test_one_that_cant_be_had_is_tried_next_time(self):
        self.net.up = False
        self.assertEqual(sets.cache_pictures([self.fox]), {"pictures": 2, "saved": 0})
        self.assertEqual(list(library.THUMB_DIR.glob("*")) if library.THUMB_DIR.exists() else [], [], "nothing kept for it")
        self.net.up = True
        self.assertEqual(sets.cache_pictures([self.fox])["saved"], 2)

    def test_only_the_lists_asked_for_and_stop(self):
        self.assertEqual(sets.cache_pictures([self.cat])["pictures"], 1, "Ears has no picture")
        self.net.asked.clear()
        lines = []
        self.assertEqual(sets.cache_pictures([self.fox], progress=lines.append, stop=lambda: True)["saved"], 0)
        self.assertEqual(self.net.asked, [], "stopped: nothing more fetched")
        self.assertTrue(lines and lines[-1].endswith("2 of 2"))


class WhenListsComeIn(IsolatedTestCase):
    """What starts it: a set imported (from a code, or a JSON file), products added by link, wishlists read; never
    with Save images for offline use off."""

    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "dl").mkdir()
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(tmp / "dl"), "setup_done": True},
                                    lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.started = []
        patch = mock.patch.object(self.srv, "start_worker", lambda name, target, *args: self.started.append((name, target, args)))
        patch.start()
        self.addCleanup(patch.stop)

    def call(self, body):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request("POST", "/api/sets", body=json.dumps(body), headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return data

    def kept(self):
        """The lists whose pictures were set to be kept (cache_pictures' ids), each time."""
        return [args[:1] for name, target, args in self.started if target is sets.cache_pictures]

    def test_imported_from_a_code_or_a_file(self):
        made = self.call({"action": "import", "code": code("Fox", ("1", "Rusk", PIC(1)))})["made"]
        self.assertEqual(self.kept(), [([made],)])
        with mock.patch.object(server, "reveal", lambda p: None):
            doc = self.call({"action": "export-json", "id": made})["file"]
        again = self.call({"action": "import-json", "file": doc})["made"]
        self.assertEqual(self.kept()[-1], ([again],))
        self.call({"action": "rename", "id": made, "name": "Fox 2"})
        self.assertEqual(len(self.kept()), 2, "a change that adds nothing keeps nothing")

    def test_every_list_once_a_run_when_sets_are_first_read(self):
        """Lists from before (and pictures that couldn't be had last time): when the Sets tab is first read."""
        for _ in range(3):
            c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
            c.request("GET", "/api/sets", headers={ACCESS_HEADER: self.srv.key})
            c.getresponse().read()
            c.close()
        self.assertEqual(self.kept(), [(None,)])

    def test_it_stops_with_the_server(self):
        """Once the server's closed, its picture keeping fetches no more (another test's, or the next run, has them)."""
        self.call({"action": "import", "code": code("Fox", ("1", "Rusk", PIC(1)))})
        (_, _, args), = [x for x in self.started if x[1] is sets.cache_pictures]
        stop = args[2]
        self.assertFalse(stop())
        self.srv.server_close()
        self.assertTrue(stop(), "closed: stopped")
        net = Network()
        with mock.patch.object(library, "fetch_public", net):
            self.assertEqual(sets.cache_pictures(*args)["saved"], 0)
        self.assertEqual(net.asked, [], "nothing fetched after")

    def test_off_keeps_nothing(self):
        self.srv.cfg["offline_images"] = False
        self.call({"action": "import", "code": code("Fox", ("1", "Rusk", PIC(1)))})
        self.assertEqual(self.kept(), [])

    def test_a_task_that_reads_wishlists_keeps_them(self):
        lane, got = self.srv.jobs, []
        with mock.patch.object(sets, "cache_pictures", lambda ids=None, **kw: got.append(ids)):
            lane._keep_set_pictures([{"list": "Loved"}])
            lane._keep_set_pictures([], ["x"])   # (nothing came in)
            lane._keep_set_pictures([{"name": "Hat"}], ["x"])
            lane.cfg = {**lane.cfg, "offline_images": False}
            lane._keep_set_pictures([{"list": "Loved"}])
        self.assertEqual(got, [None, ["x"]])


if __name__ == "__main__":
    unittest.main()
