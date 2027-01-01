"""Tests for Hoard as one app: settings, downloading with progress and Stop, and moving over from 1.x.

Run from the repository root:  python -m unittest discover -s tests -v
"""
from __future__ import annotations

import errno
import http.client
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from tests.isolation import IsolatedTestCase
from tests.installed import needs, require
from hoard import storage
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hoard import cli, common, config, downloader, jobs, library, paths, server, tags  # noqa: E402
downloader.RETRY_WAITS = (0.0, 0.0, 0.0)   # failed downloads are still tried again, without the wait
from hoard.safety import ACCESS_HEADER, header_safe  # noqa: E402


class Settings(IsolatedTestCase):
    """What the Settings panel may change, and how."""

    def test_valid_changes(self):
        cfg = config.load_config()
        folder = tempfile.mkdtemp()
        change = server.apply_settings(cfg, {"root": folder, "offline_images": False, "browser_channel": "msedge",
                                             "request_delay": 2, "stores": {"booth": {"enabled": False, "include_gifts": False}}})
        self.assertEqual(change["root"], folder)
        self.assertEqual(change["booth"], {"enabled": False, "include_gifts": False})
        self.assertEqual(server.apply_settings(cfg, {"root": ""})["root"], "")  # back to the default folder

    def test_refusals(self):
        cfg = config.load_config()
        for bad in ({"root": "relative/folder"}, {"root": __file__}, {"browser_channel": "firefox"},
                    {"request_delay": 0}, {"request_delay": "fast"}, {"stores": {"evilstore": {"enabled": True}}}):
            with self.assertRaises(ValueError, msg=bad):
                server.apply_settings(cfg, bad)
        # options that don't belong to a store are ignored rather than written
        self.assertEqual(server.apply_settings(cfg, {"stores": {"payhip": {"include_gifts": True, "enabled": True}}}),
                         {"payhip": {"enabled": True}})

    def test_itch_game_builds(self):
        cfg = config.load_config()
        self.assertTrue(server.public_settings(cfg)["stores"]["itch"]["skip_game_builds"], "skipped unless you want them")
        self.assertEqual(server.apply_settings(cfg, {"stores": {"itch": {"skip_game_builds": False}}}),
                         {"itch": {"skip_game_builds": False}})
        self.assertEqual(server.apply_settings(cfg, {"stores": {"booth": {"skip_game_builds": False}}}), {"booth": {}})

    def test_a_new_store_waits_to_be_turned_on(self):
        """itch.io came in 2.5.0: an install set up before then keeps the stores it chose; a new one starts with all."""
        folder = Path(tempfile.mkdtemp())
        (folder / "config.json").write_text(json.dumps({"setup_done": True, "booth": {"enabled": True}}), "utf-8")
        self.assertFalse(config.load_config(folder / "config.json")["itch"]["enabled"])
        (folder / "config.json").write_text(json.dumps({"setup_done": True, "itch": {"enabled": True}}), "utf-8")
        self.assertTrue(config.load_config(folder / "config.json")["itch"]["enabled"], "once you've chosen, your choice")
        (folder / "config.json").write_text(json.dumps({"setup_done": False}), "utf-8")
        self.assertTrue(config.load_config(folder / "config.json")["itch"]["enabled"], "setting up, it's offered like the rest")
        self.assertTrue(config.load_config(folder / "missing.json")["itch"]["enabled"])

    def test_default_downloads_folder(self):
        self.assertEqual(config.root_dir({"root": ""}), paths.default_downloads())
        self.assertTrue(str(paths.default_downloads()).endswith("Hoard"))

    def test_actions_only_from_this_computer_as_json(self):
        srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
            c.request("POST", "/api/settings", body="root=C:/x", headers={"Content-Type": "application/x-www-form-urlencoded"})
            r = c.getresponse(); r.read(); c.close()
            self.assertEqual(r.status, 403)
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
            c.request("GET", "/api/settings", headers={"Host": "evil.example"})
            r = c.getresponse(); r.read(); c.close()
            self.assertEqual(r.status, 403)
        finally:
            srv.shutdown()
            srv.server_close()


class EmptyLibrary(IsolatedTestCase):
    """B-01 (2.3.1 review): once nothing is downloaded any more, catalog.json and tags.json say so, instead of going
    on listing what's gone (the Unity window shows what catalog.json lists)."""

    def test_the_catalog_empties_with_the_downloads(self):
        from hoard import safety
        root = Path(tempfile.mkdtemp())
        folder = root / "Booth" / "Kitsu Studio" / "Rusk"
        folder.mkdir(parents=True)
        (folder / "rusk.zip").write_bytes(b"zip")
        man = downloader.Manifest(root / "Booth")
        rec = man.record("111", "Kitsu Studio", "Rusk")
        rec.update(name="Rusk", creator="Kitsu Studio", url="https://booth.pm/ja/items/111")
        rec["files"]["f1"] = {"path": "rusk.zip", "size": 3}
        man.save()
        cfg = config.load_config()
        downloader.build_catalog(cfg, root)
        self.assertEqual(len(json.loads((root / "catalog.json").read_text("utf-8"))["assets"]), 1)
        shutil.rmtree(root / "Booth")   # every download deleted by hand
        downloader.build_catalog(cfg, root)
        catalog = json.loads((root / "catalog.json").read_text("utf-8"))
        tag_index = json.loads((root / "tags.json").read_text("utf-8"))
        self.assertEqual((catalog["assets"], tag_index["total_assets"], tag_index["tags"]), ([], 0, {}))
        self.assertEqual(safety.check_seal(catalog, root / "catalog.json"), "sealed")

    def test_a_new_folder_is_left_as_it_is(self):
        root = Path(tempfile.mkdtemp())
        downloader.build_catalog(config.load_config(), root)
        self.assertEqual(list(root.iterdir()), [])


class DeletingRemovedDownloads(IsolatedTestCase):
    """Issue #81: removing something from the Library left its download in Downloads. Its downloaded files can now be
    deleted too, after you confirm: only a removed product's, only the files Hoard downloaded, never through a link."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        folder = self.root / "Booth" / "Kitsu Studio" / "Rusk"
        (folder / "Textures").mkdir(parents=True)
        (folder / "rusk.unitypackage").write_bytes(b"pkg")
        (folder / "Textures" / "body.png").write_bytes(b"png!")
        (folder / "_thumbnail.png").write_bytes(b"t")
        man = downloader.Manifest(self.root / "Booth")
        rec = man.record("111", "Kitsu Studio", "Rusk")
        rec["files"] = {"f1": {"path": "rusk.unitypackage", "size": 3}, "f2": {"path": "Textures/body.png", "size": 4}}
        other = man.record("222", "Kitsu Studio", "Anko")
        (self.root / "Booth" / "Kitsu Studio" / "Anko").mkdir()
        (self.root / "Booth" / "Kitsu Studio" / "Anko" / "anko.zip").write_bytes(b"zip")
        other["files"] = {"f1": {"path": "anko.zip", "size": 3}}
        man.save()
        self.folder = folder
        from hoard import tags
        self.key = tags.tag_key("Booth", "Rusk")

    def test_only_its_downloaded_files_go(self):
        mine = self.folder / "Textures" / "body-edited.png"   # something of your own, in the same folder
        mine.write_bytes(b"mine")
        from hoard.asset_updates import AssetUpdates
        AssetUpdates().after_download(set(), ["x"], set(), {self.key: {"store": "booth", "why": "rusk.zip: timed out"}})
        done = downloader.delete_downloaded_files(config.load_config(), self.root, {self.key})
        self.assertEqual((done["products"], done["files"], done["bytes"]), (1, 3, 8))
        self.assertEqual(AssetUpdates().load()["failed"], {}, "a download of it that didn't finish isn't wrong any more (#334)")
        self.assertTrue(mine.exists(), "your own files stay")
        self.assertFalse((self.folder / "rusk.unitypackage").exists())
        self.assertEqual(done["kept"], ["Booth/Kitsu Studio/Rusk"])
        self.assertTrue((self.root / "Booth" / "Kitsu Studio" / "Anko" / "anko.zip").exists(), "other products stay")
        records = downloader.Manifest(self.root / "Booth").assets
        self.assertEqual(records["111"]["files"], {}, "the record no longer lists them")
        self.assertEqual(records["111"]["folder"], "Kitsu Studio/Rusk")
        catalog = json.loads((self.root / "catalog.json").read_text("utf-8"))
        self.assertEqual([a["name"] for a in catalog["assets"]], ["Anko"])

    def test_one_file_alone(self):
        """Issue #445: one of a product's files, deleted by itself (and its previous versions): the product stays
        downloaded with the rest, its picture and asset.json with it. The file is left out of its downloads from now
        on, so a check doesn't call it an update (#446) and an update the last check found to it goes; the others
        stay. All of a product's files, chosen so, are its whole download."""
        from hoard.asset_updates import AssetUpdates
        from types import SimpleNamespace
        (self.folder / "asset.json").write_text("{}", "utf-8")
        AssetUpdates().record_check(["booth"], None, [{"store": "booth", "key": self.key, "name": "Rusk", "creator": "Kitsu Studio",
                                                       "file": n, "kind": "changed"} for n in ("Textures/body.png", "rusk.unitypackage")])
        done = downloader.delete_downloaded_files(config.load_config(), self.root, {self.key}, {self.key: {"Textures/body.png"}})
        self.assertEqual((done["products"], done["files"], done["bytes"]), (1, 1, 4))
        self.assertEqual(done["left_out"], {self.key: ["Textures/body.png"]}, "by the name it's left out by")
        self.assertFalse((self.folder / "Textures" / "body.png").exists())
        for kept in ("rusk.unitypackage", "_thumbnail.png", "asset.json"):
            self.assertTrue((self.folder / kept).exists(), kept)
        self.assertEqual(downloader.Manifest(self.root / "Booth").assets["111"]["files"],
                         {"f1": {"path": "rusk.unitypackage", "size": 3}}, "the record lists the rest")
        catalog = json.loads((self.root / "catalog.json").read_text("utf-8"))
        self.assertEqual({a["name"]: a["files"] for a in catalog["assets"]}["Rusk"], ["rusk.unitypackage"], "still downloaded")
        self.assertEqual([f["file"] for f in AssetUpdates().load()["items"][self.key]["files"]], ["rusk.unitypackage"],
                         "its update goes; the other file's stays")
        # a check for updates, with it left out as the server keeps it: not an update, new or changed
        report = downloader.Report()
        args = SimpleNamespace(dry_run=True, remembered={self.key: set(done["left_out"][self.key])})
        rec = downloader.Manifest(self.root / "Booth").assets["111"]
        with common.capture_log(lambda line: None):
            downloader.would_get(args, report, "booth", rec, "Rusk", "Kitsu Studio", "Textures/body.png", False)
            downloader.would_get(args, report, "booth", rec, "Rusk", "Kitsu Studio", "Textures/body.png", True)
        self.assertEqual(report.available, [])
        # a path that isn't one of its files: nothing
        self.assertEqual(downloader.delete_downloaded_files(config.load_config(), self.root, {self.key}, {self.key: {"../Anko/anko.zip"}})["files"], 0)
        self.assertTrue((self.root / "Booth" / "Kitsu Studio" / "Anko" / "anko.zip").exists())
        # the last one: its whole download, picture and all (and the asset manifest Hoard wrote for it), nothing left out
        from hoard.asset_manifest import NAME, hoards_own
        own = int((self.folder / NAME).is_file() and hoards_own(self.folder))
        done = downloader.delete_downloaded_files(config.load_config(), self.root, {self.key}, {self.key: {"rusk.unitypackage"}})
        self.assertEqual((done["files"], done["left_out"]), (3 + own, {}))
        self.assertFalse(self.folder.exists())

    def test_an_emptied_folder_goes(self):
        downloader.delete_downloaded_files(config.load_config(), self.root, {self.key})
        self.assertFalse(self.folder.exists())
        self.assertTrue((self.root / "Booth" / "Kitsu Studio").is_dir(), "the creator's folder still has Anko")

    @unittest.skipIf(sys.platform == "win32", "symlinks need extra rights on Windows")
    def test_never_through_a_link(self):
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, outside, True)
        (outside / "precious.txt").write_bytes(b"keep")
        storage.remove(self.folder / "rusk.unitypackage")
        os.symlink(outside / "precious.txt", self.folder / "rusk.unitypackage")
        shutil.rmtree(self.folder / "Textures")
        os.symlink(outside, self.folder / "Textures")
        (outside / "body.png").write_bytes(b"also")
        downloader.delete_downloaded_files(config.load_config(), self.root, {self.key})
        self.assertEqual(sorted(p.name for p in outside.iterdir()), ["body.png", "precious.txt"])

    def test_the_server_deletes_only_when_confirmed(self):
        """Any download's files can be deleted, removed from your library or not (it stays in your library, to
        download again), but only when confirmed, never a hidden one while the hidden library is locked, and not
        while a job runs (it waits its turn)."""
        from hoard import marks
        cfg = {**config.load_config(), "root": str(self.root)}
        srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(storage.remove, marks.MarkStore().path, missing_ok=True)
        try:
            def call(body):
                c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
                c.request("POST", "/api/delete-files", body=json.dumps(body),
                          headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
                r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
                return r.status, data
            self.assertEqual(call({"keys": [self.key]})[0], 400, "not confirmed")
            self.assertEqual(call({"keys": [], "confirm": True})[0], 400, "nothing chosen")
            marks.MarkStore().set_pin("4821")
            marks.MarkStore().change("hidden", {self.key}, True)
            self.assertEqual(call({"keys": [self.key], "confirm": True})[0], 403, "hidden, while it's locked")
            marks.MarkStore().change("hidden", {self.key}, False)
            self.assertTrue((self.folder / "rusk.unitypackage").exists(), "nothing deleted so far")
            self.assertTrue(srv.jobs.busy.acquire(timeout=5))   # a job is running...
            try:
                status, done = call({"keys": [self.key], "confirm": True})
                self.assertEqual((status, done.get("queued")), (200, True), "...so it waits its turn")
                self.assertEqual(call({"keys": [self.key], "confirm": True})[0], 409, "once")
                self.assertTrue((self.folder / "rusk.unitypackage").exists(), "nothing deleted while that job runs")
            finally:
                srv.jobs.busy.release()
                srv.jobs.kick()
            for _ in range(600):   # until the job has ended and freed the runner (its state says so a moment before)
                if not srv.jobs.state["running"] and not srv.jobs.state["queue"] and srv.jobs.busy.acquire(blocking=False):
                    srv.jobs.busy.release()
                    break
                time.sleep(0.05)
            self.assertFalse(self.folder.exists())
            self.assertEqual((srv.jobs.history[-1]["task"], srv.jobs.history[-1]["outcome"]), ("delete-files", "done"))
            self.assertNotIn(self.key, MarkStore_removed(), "it's still in your library, not removed")
            self.assertIn("Deleted 3 files of Rusk", srv.jobs.history[-1]["message"])
            (self.folder).mkdir(parents=True)
            (self.folder / "rusk.unitypackage").write_bytes(b"pkg")
            status, done = call({"keys": [self.key], "confirm": True})
            self.assertEqual((status, done["files"]), (200, 0), "at once when nothing runs")
            # issue #445: one file by itself, left out of the product's downloads from now on
            (self.folder / "Textures").mkdir()
            (self.folder / "Textures" / "body.png").write_bytes(b"png!")
            man = downloader.Manifest(self.root / "Booth")
            man.assets["111"]["files"] = {"f1": {"path": "rusk.unitypackage", "size": 3}, "f2": {"path": "Textures/body.png", "size": 4}}
            man.save()
            self.assertEqual(call({"files": {self.key: ["Textures/body.png"]}})[0], 400, "not confirmed")
            self.assertTrue(srv.jobs.busy.acquire(timeout=5))   # a job is running: refused, never queued as all its files
            try:
                self.assertEqual(call({"files": {self.key: ["Textures/body.png"]}, "confirm": True})[0], 409)
            finally:
                srv.jobs.busy.release()
            self.assertTrue((self.folder / "rusk.unitypackage").exists() and (self.folder / "Textures" / "body.png").exists())
            status, done = call({"files": {self.key: ["Textures/body.png"]}, "confirm": True})
            self.assertEqual((status, done["files"], done["left_out"]), (200, 1, {self.key: ["Textures/body.png"]}))
            self.assertTrue((self.folder / "rusk.unitypackage").exists())
            self.assertEqual(srv.cfg["file_skip"].get(self.key), ["Textures/body.png"], "left out from now on")
            self.assertEqual(downloader.remembered_files(srv.cfg).get(self.key), {"Textures/body.png"})
        finally:
            srv.shutdown()
            srv.server_close()


def MarkStore_removed():
    from hoard import marks
    return marks.MarkStore().load()["removed"]


class EditableCopies(IsolatedTestCase):
    """Issue #82: files changed in the downloads folder are replaced by the next sync, and an edited file can't be
    told from a tampered one. An editable copy goes to a folder of its own that Hoard never checks or replaces;
    only files still as Hoard downloaded them are copied, so a changed one isn't passed on as the store's."""

    def test_the_pages_warn_where_people_would_change_a_file(self):
        """T-DL-1: a product's details in Downloads (beside Open folder), Settings' Downloads folder and the setup
        assistant's folder step say plainly not to change the files there, and point to Make an editable copy. The
        details said "puts back any that were changed" in small print, which nobody took for a warning."""
        web = REPO / "hoard" / "web"
        details = (REPO / "ui" / "DownloadDetail.svelte").read_text("utf-8")   # (Downloads' details, issue #444)
        self.assertFalse("puts back any that were changed" in details, "the old small print is gone")
        warning = re.search(r'<p class="edit-warn">(.*?)</p>', details, re.S)
        self.assertIsNotNone(warning, "a warning of its own, not the faint small print")
        self.assertIn("Don't change the files here.", warning.group(1))
        self.assertIn("<b>Make an editable copy</b>", warning.group(1))
        self.assertIn(".detail .edit-warn", (web / "downloads.html").read_text("utf-8"))
        self.assertIn("To change one, make an editable copy", (web / "shared.js").read_text("utf-8"))
        self.assertIn("choose <strong>Make an editable copy</strong>", (REPO / "ui" / "SetupStep.svelte").read_text("utf-8"))
        key = re.sub(r"\s+", " ", re.sub(r"<(strong|b)>(.*?)</\1>", "", warning.group(1))).strip()
        for lang in ("ja", "ko", "pt-BR"):   # (translated as one sentence, its two marked parts in it)
            catalog = json.loads((web / "i18n" / f"{lang}.json").read_text("utf-8"))
            sentence = next((k for k in catalog if k.startswith("<0>Don't change the files here.</0>")), None)
            self.assertIsNotNone(sentence, lang)
            self.assertEqual(re.sub(r"\s+", " ", re.sub(r"<(\d)>(.*?)</\1>", "", sentence)).strip(), key, lang)

    def setUp(self):
        from hoard import tags
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = self.base / "Hoard"
        folder = self.root / "Booth" / "Kitsu Studio" / "Rusk"
        (folder / "Textures").mkdir(parents=True)
        (folder / "rusk.unitypackage").write_bytes(b"pkg")
        (folder / "Textures" / "body.png").write_bytes(b"png!")
        man = downloader.Manifest(self.root / "Booth")
        rec = man.record("111", "Kitsu Studio", "Rusk")
        rec["files"] = {"f1": {"path": "rusk.unitypackage", "size": 3}, "f2": {"path": "Textures/body.png", "size": 4}}
        man.save()
        self.folder, self.key = folder, tags.tag_key("Booth", "Rusk")
        self.cfg = {**config.load_config(), "root": str(self.root)}

    def test_a_copy_beside_the_downloads(self):
        done = downloader.make_editable_copy(self.cfg, self.root, self.key)
        copy = self.base / "Hoard Edits" / "Booth" / "Kitsu Studio" / "Rusk"
        self.assertEqual((Path(done["folder"]), done["files"], done["bytes"], done["skipped"]), (copy, 2, 7, []))
        self.assertEqual((copy / "Textures" / "body.png").read_bytes(), b"png!")
        self.assertIn("never checks, updates or replaces", (copy / "_EDITABLE COPY - read me.txt").read_text("utf-8"))
        (copy / "Textures" / "body.png").write_bytes(b"edited")   # yours to change; the original stays
        self.assertEqual((self.folder / "Textures" / "body.png").read_bytes(), b"png!")
        again = downloader.make_editable_copy(self.cfg, self.root, self.key)
        self.assertEqual(Path(again["folder"]).name, "Rusk (2)", "an earlier copy is never written over")
        self.assertEqual((copy / "Textures" / "body.png").read_bytes(), b"edited")

    def test_a_changed_file_is_left_out(self):
        (self.folder / "Textures" / "body.png").write_bytes(b"something else")
        done = downloader.make_editable_copy(self.cfg, self.root, self.key)
        self.assertEqual(done["skipped"], [("Textures/body.png", "changed since Hoard downloaded it")])
        self.assertFalse((Path(done["folder"]) / "Textures" / "body.png").exists())
        self.assertIn("Textures/body.png", (Path(done["folder"]) / "_EDITABLE COPY - read me.txt").read_text("utf-8"))

    @unittest.skipIf(sys.platform == "win32", "symlinks need extra rights on Windows")
    def test_never_through_a_link(self):
        secret = self.base / "secret.txt"
        secret.write_bytes(b"pkg")   # the same size as the file it stands in for
        storage.remove(self.folder / "rusk.unitypackage")
        os.symlink(secret, self.folder / "rusk.unitypackage")
        done = downloader.make_editable_copy(self.cfg, self.root, self.key)   # a record leading outside isn't read
        self.assertFalse((Path(done["folder"]) / "rusk.unitypackage").exists())
        inside = self.folder / "inside.bin"   # and a link to somewhere inside isn't followed either
        inside.write_bytes(b"png!")
        storage.remove(self.folder / "Textures" / "body.png")
        os.symlink(inside, self.folder / "Textures" / "body.png")
        done = downloader.make_editable_copy(self.cfg, self.root, self.key)
        self.assertEqual(done["skipped"], [("Textures/body.png", "missing, or not a plain file")])

    def test_never_inside_the_downloads(self):
        with self.assertRaises(ValueError):
            downloader.make_editable_copy({**self.cfg, "edits_root": str(self.root / "Edits")}, self.root, self.key)
        with self.assertRaises(ValueError):
            downloader.make_editable_copy(self.cfg, self.root, "booth:nothing")
        chosen = self.base / "Mine"
        done = downloader.make_editable_copy({**self.cfg, "edits_root": str(chosen)}, self.root, self.key)
        self.assertEqual(Path(done["folder"]), chosen / "Booth" / "Kitsu Studio" / "Rusk")

    def test_the_server_makes_one(self):
        srv = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", "/api/edit-copy", body=json.dumps({"key": self.key}),
                      headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse(); data = json.loads(r.read()); c.close()
            self.assertEqual((r.status, data["files"], data["skipped"]), (200, 2, []))
            self.assertTrue(Path(data["folder"]).is_dir())
            # issue #328: the copy is listed in Local, where it is, so it's found in Hoard afterwards
            self.assertTrue(data["local"])
            for _ in range(200):
                if not srv.jobs.state["running"] and srv.jobs.history:
                    break
                time.sleep(0.05)
            from hoard import local
            (rec,) = downloader.Manifest(local.local_dir(self.root)).assets.values()
            self.assertEqual((rec["name"], rec["creator"], rec["location"]), ("Rusk (editable copy)", "Kitsu Studio", data["folder"]))
            self.assertIn("editable copy of your download from Booth", rec["note"])
            self.assertEqual(len(rec["files"]), 3, "its two files and the read-me, listed where they are")
            self.assertEqual([p.name for p in local.local_dir(self.root).rglob("*") if p.is_file() and not p.name.startswith("_") and p.name != "asset.json"], [],
                             "nothing copied again: only Hoard's own records are in Local's folder")
            (shown,) = [a for a in srv.index(rescan=True)["assets"] if a["store"] == "Local"]
            self.assertEqual(shown["abs_folder"], data["folder"], "the page finds its tile by its folder")
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", "/api/edit-copy", body=json.dumps({"key": self.key, "local": False}),
                      headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse(); again = json.loads(r.read()); c.close()
            self.assertEqual((again["local"], len(downloader.Manifest(local.local_dir(self.root)).assets)), (False, 1), "only when asked")
        finally:
            srv.shutdown()
            srv.server_close()


class RoutineChecks(IsolatedTestCase):
    """Issue #83: you couldn't tell when (or whether) Hoard checked your downloads. A check now runs on a schedule (a
    week by default) or when you ask: every recorded file is there, the size it was downloaded at, and has the same
    SHA-256 as when first checked; Downloads says when it last ran and what it found."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.folder = self.root / "Booth" / "Kitsu Studio" / "Rusk"
        self.folder.mkdir(parents=True)
        (self.folder / "rusk.unitypackage").write_bytes(b"pkg")
        (self.folder / "body.png").write_bytes(b"png!")
        man = downloader.Manifest(self.root / "Booth")
        rec = man.record("111", "Kitsu Studio", "Rusk")
        rec["files"] = {"f1": {"path": "rusk.unitypackage", "size": 3}, "f2": {"path": "body.png", "size": 4},
                        "f3": {"path": "gone.zip", "size": 9}}
        man.save()
        self.addCleanup(storage.remove, downloader.integrity_file(), missing_ok=True)

    def test_it_finds_changed_and_missing_files(self):
        first = downloader.check_integrity(self.root)
        self.assertEqual((first["files"], first["fine"], first["changed"]), (3, 2, []))
        self.assertEqual(first["missing"], ["Rusk (Booth): gone.zip"])
        rec = downloader.Manifest(self.root / "Booth").assets["111"]["files"]
        self.assertEqual(len(rec["f2"]["sha256"]), 64, "the fingerprint is kept in the record")
        png = self.folder / "body.png"
        png.write_bytes(b"evil")   # the same size, different content
        os.utime(png, ns=(png.stat().st_atime_ns, png.stat().st_mtime_ns + 5_000_000_000))
        again = downloader.check_integrity(self.root)
        self.assertEqual(again["changed"], ["Rusk (Booth): body.png"])
        self.assertIn("1 changed since Hoard downloaded it. 1 is missing.", downloader.integrity_summary(again))
        self.assertEqual(downloader.last_integrity()["changed"], ["Rusk (Booth): body.png"])

    def test_a_removed_product_isnt_checked(self):
        """Issue #259: a product you removed isn't checked, nor listed in what the check found."""
        downloader.check_integrity(self.root)
        (self.folder / "body.png").write_bytes(b"mine")
        rusk = tags.tag_key("booth", "Rusk")
        got = downloader.check_integrity(self.root, leave_out=frozenset({rusk}))
        self.assertEqual((got["products"], got["changed"], got["missing"], got["problems"]), (0, [], [], []))
        self.assertTrue(downloader.check_integrity(self.root)["problems"], "checked again once it's back")

    def test_dealing_with_what_it_found(self):
        """Issue #231: each file a check finds changed or missing can be dealt with from its results: a change kept as
        it is, a missing file forgotten, or either downloaded again (a changed one kept aside first)."""
        png = self.folder / "body.png"
        downloader.check_integrity(self.root)
        png.write_bytes(b"mine")
        os.utime(png, ns=(png.stat().st_atime_ns, png.stat().st_mtime_ns + 5_000_000_000))
        found = downloader.check_integrity(self.root)
        problems = downloader.last_integrity()["problems"]
        self.assertEqual([(x["kind"], x["store"], x["path"], x["name"]) for x in problems],
                         [("changed", "booth", "body.png", "Rusk"), ("missing", "booth", "gone.zip", "Rusk")])
        self.assertEqual(problems, found["problems"])
        changed, missing = problems
        with self.assertRaises(ValueError):
            downloader.resolve_problem(self.root, [], missing, "keep")   # (nothing there to keep)
        with self.assertRaises(ValueError):
            downloader.resolve_problem(self.root, [], {**changed, "base": "/elsewhere"}, "keep")
        got = downloader.resolve_problem(self.root, [], changed, "keep")
        self.assertEqual(got, {"key": tags.tag_key("booth", "Rusk"), "store": "booth", "name": "Rusk", "file": "body.png"})
        self.assertEqual(downloader.last_integrity()["changed"], [], "off the results")
        self.assertEqual(len(downloader.last_integrity()["problems"]), 1)
        self.assertEqual(downloader.check_integrity(self.root)["changed"], [], "kept as it is: fine from now on")
        downloader.resolve_problem(self.root, [], missing, "forget")
        files = downloader.Manifest(self.root / "Booth").assets["111"]["files"]
        self.assertNotIn("gone.zip", [f["path"] for f in files.values()])
        self.assertEqual(downloader.check_integrity(self.root)["missing"], [])
        # changed again: downloaded again, what's there kept aside first
        png.write_bytes(b"also")
        os.utime(png, ns=(png.stat().st_atime_ns, png.stat().st_mtime_ns + 9_000_000_000))
        (again,) = downloader.check_integrity(self.root)["problems"]
        downloader.resolve_problem(self.root, [], again, "again")
        self.assertFalse(png.exists(), "for the download to bring back")
        self.assertEqual([p.read_bytes() for p in (self.folder / "_Previous versions").rglob("body.png")], [b"also"])
        with self.assertRaises(ValueError):
            downloader.resolve_problem(self.root, [], again, "keep")

    def test_the_results_in_the_page(self):
        """Issue #231: the page lists what the check found and deals with it: a change kept, a missing file forgotten
        (and left out of its product's downloads from now on), files downloaded again as one task; a hidden
        product's files stay out of the list while the hidden library is locked."""
        from unittest import mock
        from hoard.marks import MarkStore
        png = self.folder / "body.png"
        downloader.check_integrity(self.root)
        png.write_bytes(b"mine")
        os.utime(png, ns=(png.stat().st_atime_ns, png.stat().st_mtime_ns + 5_000_000_000))
        downloader.check_integrity(self.root)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.root), "file_skip": {}}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        started = []
        for patch in (mock.patch.object(server, "save_config"),
                      mock.patch.object(srv.jobs, "start", lambda task, stores, **kw: started.append((task, stores, kw)) or "started")):
            patch.start()
            self.addCleanup(patch.stop)

        def call(method, path, body=None):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request(method, path, body=json.dumps(body) if body is not None else None,
                      headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
            return r.status, data
        status, got = call("GET", "/api/integrity")
        self.assertEqual(status, 200)
        changed, missing = got["problems"]
        self.assertEqual((changed["kind"], changed["path"], changed["key"]), ("changed", "body.png", tags.tag_key("booth", "Rusk")))
        self.assertEqual(call("GET", "/api/library")[0], 200)
        self.assertEqual(call("GET", "/api/assets")[1]["integrity"]["listed"], 2)
        srv.jobs.state["running"] = True   # a sync or check under way: its copy of the records would be saved over these
        for action in ("keep", "forget", "again"):
            self.assertEqual(call("POST", "/api/integrity/resolve", {"action": action, "problems": [missing, changed]})[0], 409)
        srv.jobs.state["running"] = False
        self.assertEqual((srv.cfg["file_skip"], started, len(call("GET", "/api/integrity")[1]["problems"])), ({}, [], 2))
        self.assertEqual(call("POST", "/api/integrity/resolve", {"action": "keep", "problems": [missing]})[1]["ok"], False,
                         "nothing there to keep")
        self.assertEqual(call("POST", "/api/integrity/resolve", {"action": "forget", "problems": [missing]})[1],
                         {"ok": True, "done": 1, "failed": [], "started": None})
        self.assertEqual(srv.cfg["file_skip"], {tags.tag_key("booth", "Rusk"): ["gone.zip"]}, "and left out from now on")
        self.assertEqual(call("POST", "/api/integrity/resolve", {"action": "again", "problems": [changed]})[1]["started"], "started")
        self.assertEqual(started, [("download", ["booth"], {"keys": [tags.tag_key("booth", "Rusk")],
                                    "chosen": {tags.tag_key("booth", "Rusk"): {"shown": ["body.png"], "chosen": ["body.png"]}}})])
        self.assertEqual(call("GET", "/api/integrity")[1]["problems"], [], "dealt with")
        self.assertEqual(call("POST", "/api/integrity/resolve", {"action": "delete", "problems": [changed]})[0], 400)
        # a hidden product's: left out of the list, and nothing done to it, while it's locked
        png.write_bytes(b"more")
        os.utime(png, ns=(png.stat().st_atime_ns, png.stat().st_mtime_ns + 9_000_000_000))
        downloader.check_integrity(self.root)
        with mock.patch.object(MarkStore, "keys", lambda self, kind: {tags.tag_key("booth", "Rusk")} if kind == "hidden" else set()):
            got = call("GET", "/api/integrity")[1]
            self.assertEqual((got["problems"], got["hidden_left_out"]), ([], 1))
            hidden = downloader.last_integrity()["problems"][0]
            self.assertEqual(call("POST", "/api/integrity/resolve", {"action": "keep", "problems": [hidden]})[0], 403)

    def test_a_forgotten_file_is_left_out_by_the_name_its_store_gives_it(self):
        """Issue #231: Forget (and Download again) name a file as its store's download leaves it out (left_out's file),
        not by where it was saved: a Jinxxy button's label, itch.io's name for it, a Gumroad page picture's name."""
        name = downloader.chosen_name
        self.assertEqual(name("jinxxy", "k1", {"path": "Product_v1.2.unitypackage", "label": "Main package"}), "Main package")
        self.assertEqual(name("jinxxy", "file #2", {"path": "Product.zip", "label": ""}), "file #2")
        self.assertEqual(name("itch", "1234", {"path": "tail.zip", "label": "Tail (PC)", "shown": True}), "Tail (PC)")
        self.assertEqual(name("booth", "5678", {"path": "Rusk.zip", "label": "Rusk_v1.zip"}), "Rusk_v1.zip")
        self.assertEqual(name("booth", "5678", {"path": "Rusk.zip", "label": ""}), "Rusk.zip")
        self.assertEqual(name("gumroad", "page-image:abc", {"path": "Page images/01 abc.png"}), "Page images/01 abc")
        self.assertEqual(name("gumroad", "f1", {"path": "Rusk/Rusk.unitypackage"}), "Rusk/Rusk.unitypackage")

    def test_an_unchanged_file_isnt_read_again(self):
        downloader.check_integrity(self.root)
        from unittest import mock
        with mock.patch.object(downloader, "open_under", side_effect=AssertionError("read again")):
            r = downloader.check_integrity(self.root)
        self.assertEqual(r["fine"], 2)

    def test_stop_ends_it(self):
        stop = threading.Event(); stop.set()
        r = downloader.check_integrity(self.root, stop=stop)
        self.assertFalse(r["complete"])
        self.assertTrue(downloader.integrity_summary(r).startswith("Stopped"))

    def test_a_new_file_waits_for_the_next_check(self):
        """Issue #113: a file downloaded since the last check counts as fine without being read; the next check
        takes its fingerprint."""
        from unittest import mock
        man = downloader.Manifest(self.root / "Booth")
        for f in man.assets["111"]["files"].values():
            f["downloaded_at"] = "2026-10-04T12:00:00+00:00"
        man.save()
        with mock.patch.object(downloader, "open_under", side_effect=AssertionError("read")):
            r = downloader.check_integrity(self.root, fresh_since="2026-10-01T00:00:00+00:00")
        self.assertEqual(r["fine"], 2, "both files there were downloaded since then")
        r = downloader.check_integrity(self.root)   # and the next one reads them
        self.assertEqual(r["fine"], 2)

    def test_the_setting_and_the_page(self):
        cfg = {**config.load_config(), "root": str(self.root)}
        self.assertEqual(server.public_settings(cfg)["routine_hours"], 0, "off until you choose: it reads your stores")
        self.assertEqual(server.apply_settings(cfg, {"routine_hours": 720}), {"routine_hours": 720})
        for bad in (2, True, "24", 30):
            with self.assertRaises(ValueError):
                server.apply_settings(cfg, {"routine_hours": bad})
        self.assertEqual(server.integrity_view(cfg), {"every_hours": 0, "checked": None})
        downloader.check_integrity(self.root)
        view = server.integrity_view(cfg)
        self.assertEqual((view["files"], view["fine"], view["missing"], view["changed"]), (3, 2, 1, 0))
        self.assertNotIn("Rusk", json.dumps(view), "names stay in Tasks, where hidden ones are masked")


class RealJobs(IsolatedTestCase):
    """The tasks added in 3.0, run by the real job runner, not a stand-in. ("Check now" once failed to start at all:
    its function had lost its name, and the runner it had taken was never let go, so every task after it waited.)"""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(storage.remove, downloader.integrity_file(), missing_ok=True)
        self.cfg = {**config.load_config(), "root": str(self.root)}
        self.jobs = jobs.Jobs(self.cfg, library.Library(self.root / "library.json"))
        self.addCleanup(mock_tasks_file(self.root).stop)

    def run_job(self, task, **kw):
        self.assertEqual(self.jobs.start(task, [], **kw), "started")
        for _ in range(200):
            if not self.jobs.state["running"]:
                break
            time.sleep(0.05)
        self.assertTrue(self.jobs.busy.acquire(timeout=5), "the runner is let go after the job")
        self.jobs.busy.release()
        return self.jobs.history[-1]

    def test_check_downloads(self):
        done = self.run_job("verify")
        self.assertEqual(done["outcome"], "done", done["message"])
        self.assertIsNotNone(downloader.last_integrity())

    def test_add_to_local(self):
        own = self.root.parent / (self.root.name + "-own")
        own.mkdir()
        self.addCleanup(shutil.rmtree, own, True)
        (own / "pack.unitypackage").write_bytes(b"pkg")
        done = self.run_job("add-local", local={"path": str(own), "copy": False})
        self.assertEqual(done["outcome"], "done", done["message"])
        self.assertIn("Added", done["message"])

    def sync_with(self, fetchers, online=True):
        """A Sync of Booth and Gumroad through the real runner, each store read by fetchers[store]. Returns the
        finished job and whether downloading was tried."""
        import contextlib
        import types
        from unittest import mock
        from hoard.common import NotLoggedIn

        def not_signed_in(ctx, cfg, say):
            raise NotLoggedIn("not signed in")
        window = types.SimpleNamespace(close=lambda: None)
        tried = []
        with mock.patch.object(jobs, "reachable", lambda store: online), \
                mock.patch.object(jobs, "cache_images", return_value=0), \
                mock.patch.object(library, "store_tags_from_pages", return_value=0), \
                mock.patch.object(jobs, "_playwright", lambda: (lambda: contextlib.nullcontext(None))), \
                mock.patch.object(jobs, "launch", lambda *a: window), \
                mock.patch.dict(jobs.FETCHERS, {s: fetchers.get(s, not_signed_in) for s in ("booth", "gumroad")}), \
                mock.patch.object(self.jobs, "_download", lambda *a, **k: tried.append(a) or self.jobs._set(message="Done: 0 new, 0 updated.")):
            self.assertEqual(self.jobs.start("sync", ["booth", "gumroad"]), "started")
            for _ in range(200):
                if not self.jobs.state["running"]:
                    break
                time.sleep(0.05)
        return self.jobs.history[-1], bool(tried)

    def test_a_store_whose_check_wont_let_hoard_in_says_to_sign_in(self):
        """A support report: Payhip's row said "Couldn't read the library: wait_for_timeout: Target page, context or
        browser has been closed". Its check's window closed: sign in again (a window nothing drives), and Hoard reads it
        straight after; its window closed while reading: refresh again, leaving it open."""
        import contextlib
        import types
        from unittest import mock
        from hoard import browser

        def check_closed(ctx, cfg, say):
            raise browser.CheckWindowClosed("its window was closed before the check let Hoard in")

        def window_closed(ctx, cfg, say):
            raise type("TargetClosedError", (Exception,), {})("wait_for_timeout: Target page, context or browser has been closed")
        window = types.SimpleNamespace(close=lambda: None, pages=[])
        self.cfg.setdefault("payhip", {})["shops"] = ["https://payhip.com/Shop"]
        for fetch, words in ((check_closed, "Choose Sign in on its row in Stores"),
                             (window_closed, "Payhip's window was closed before Hoard finished reading it")):
            with self.subTest(words), mock.patch.object(jobs, "reachable", lambda store: True), \
                    mock.patch.object(jobs, "cache_images", return_value=0), \
                    mock.patch.object(library, "store_tags_from_pages", return_value=0), \
                    mock.patch.object(jobs, "_playwright", lambda: (lambda: contextlib.nullcontext(None))), \
                    mock.patch.object(jobs, "launch", lambda *a, **k: window), \
                    mock.patch.dict(jobs.FETCHERS, {"payhip": fetch}):
                self.assertEqual(self.jobs.start("refresh", ["payhip"]), "started")
                for _ in range(200):
                    if not self.jobs.state["running"]:
                        break
                    time.sleep(0.05)
                said = self.jobs.lib.data["stores"]["payhip"]["error"]
                self.assertIn(words, said)
                self.assertNotIn("Target page", said)

    def test_a_sync_that_read_no_store_failed(self):
        """A Sync where every store failed said Done, in green. Now it fails, says which stores, and doesn't try to
        download from them."""
        done, downloaded = self.sync_with({})
        self.assertEqual(done["outcome"], "failed")
        self.assertIn("Couldn't read Booth and Gumroad", done["message"])
        self.assertFalse(downloaded)

    def test_a_sync_that_read_some_stores_is_partly_done(self):
        item = {"key": "booth:1", "store": "booth", "name": "Hat", "creator": "Someone", "url": "https://booth.pm/en/items/1"}
        done, downloaded = self.sync_with({"booth": lambda ctx, cfg, say: [item]})
        self.assertTrue(downloaded, "what could be read is still downloaded")
        self.assertEqual(done["outcome"], "partial")
        self.assertIn("Couldn't read Gumroad", done["message"])
        self.assertNotIn("Booth", done["message"].split("Couldn't read")[1])

    def test_a_refresh_writes_the_catalog_again(self):
        """The public pages a refresh finds (Jinxxy's, from 4.3.1) reach catalog.json straight away, for Hoard for
        Unity's credits lists, not only after the next download."""
        from unittest import mock
        item = {"key": "booth:1", "store": "booth", "name": "Hat", "creator": "Someone", "url": "https://booth.pm/en/items/1"}
        built = []
        with mock.patch.object(downloader, "build_catalog", lambda cfg, root: built.append(root)):
            self.sync_with({"booth": lambda ctx, cfg, say: [item]})
            self.assertEqual(len(built), 1)
            built.clear()
            self.sync_with({})
        self.assertEqual(built, [], "nothing read, nothing changed")

    def test_a_sync_offline_failed(self):
        done, downloaded = self.sync_with({}, online=False)
        self.assertEqual(done["outcome"], "failed")
        self.assertIn("offline", done["message"])
        self.assertFalse(downloaded)

    def test_a_job_that_cant_start_lets_the_runner_go(self):
        from unittest import mock
        with mock.patch.object(self.jobs, "_start", side_effect=RuntimeError("broken")):
            with self.assertRaises(RuntimeError):
                self.jobs.start("verify", [])
        self.assertFalse(self.jobs.state["running"])
        self.assertTrue(self.jobs.busy.acquire(blocking=False), "not held by the job that never started")
        self.jobs.busy.release()


def mock_tasks_file(root):
    from unittest import mock
    patch = mock.patch.object(jobs, "tasks_file", lambda: root / "tasks.json")
    patch.start()
    return patch


class ManifestSaves(IsolatedTestCase):
    """P-08 (2.3.1 review): while downloading, a store's manifest is written at most every SAVE_EVERY seconds, not
    after every file and every product; each sync still ends by saving everything, however it ends."""

    def test_checkpoints_are_spaced_out(self):
        man = downloader.Manifest(Path(tempfile.mkdtemp()) / "Booth")
        on_disk = lambda: set(json.loads(man.path.read_text("utf-8"))["assets"])  # noqa: E731
        man.record("1", "Kitsu", "One")
        man.checkpoint()
        self.assertEqual(on_disk(), {"1"}, "the first change is saved straight away")
        man.record("2", "Kitsu", "Two")
        man.checkpoint()
        self.assertEqual(on_disk(), {"1"}, "not again within SAVE_EVERY seconds")
        man._saved_at -= downloader.SAVE_EVERY   # as if that long had passed
        man.checkpoint()
        self.assertEqual(on_disk(), {"1", "2"})

    def test_an_unused_store_gets_no_manifest(self):
        """A manifest is how a sync tells a store you use from one you don't (see cmd_sync)."""
        man = downloader.Manifest(Path(tempfile.mkdtemp()) / "Jinxxy")
        man.checkpoint()
        man.save_changes()
        self.assertFalse(man.path.exists())


class LibraryLookups(IsolatedTestCase):
    """P-05/P-06 (2.3.1 review): a picture is found without going through the whole library, and a page's copy of
    the library is a snapshot, not a JSON round trip of all of it."""

    def test_pictures_are_found_and_follow_changes(self):
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        with lib.lock:
            lib.data["items"] = [library.item("booth", str(n), name=f"Item {n}", thumbnail=f"https://img.example/{n}.png")
                                 for n in range(3)] + [library.item("booth", "plain", name="No Picture")]
        self.assertEqual(lib.thumbnail_for("booth:2"), ("https://img.example/2.png", library.STORES["booth"]["referer"]))
        self.assertIsNone(lib.thumbnail_for("booth:plain"))
        self.assertIsNone(lib.thumbnail_for("booth:nothing"))
        lib.merge_store("booth", [library.item("booth", "2", name="Item 2", thumbnail="https://img.example/new.png")])
        self.assertEqual(lib.thumbnail_for("booth:2")[0], "https://img.example/new.png", "a change is seen straight away")
        lib.forget_products({library.tag_key("booth", "Item 2")})
        self.assertIsNone(lib.thumbnail_for("booth:2"))

    def test_a_snapshot_stays_as_it_was(self):
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("booth", [library.item("booth", "1", name="One")])
        items, stores = lib.snapshot()
        lib.replace_store("booth", [])
        lib.set_error("booth", "changed since")
        self.assertEqual([i["key"] for i in items], ["booth:1"])
        self.assertIsNone(stores["booth"]["error"])


class Downloading(IsolatedTestCase):
    """A download job reports progress, stops cleanly, and still rebuilds the catalog."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.cfg = {**config.load_config(), "root": str(self.root)}
        self.saved = downloader.sync_booth, downloader.reachable, downloader.build_catalog
        self.catalog_built = threading.Event()
        downloader.reachable = lambda store, timeout=5.0: True
        downloader.build_catalog = lambda cfg, root: self.catalog_built.set()

    def tearDown(self):
        downloader.sync_booth, downloader.reachable, downloader.build_catalog = self.saved

    def run_job(self, job, stop_after=None, timeout=20):
        done = threading.Event()
        job.on_download_done = done.set
        self.assertTrue(job.start("download", ["booth"]))
        if stop_after:
            time.sleep(stop_after)
            self.assertTrue(job.cancel())
        self.assertTrue(done.wait(timeout))
        for _ in range(600):   # the runner frees itself just after the callback
            if not job.state["running"]:
                break
            time.sleep(0.05)

    def test_progress_and_summary(self):
        def pretend(cfg, root, args, report):
            for i in range(3):
                common.log(f"Booth: file {i}")
            report.new_assets.append("Booth: Thing")
        downloader.sync_booth = pretend
        job = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        self.run_job(job)
        self.assertIn("Booth: file 2", job.state["log"])
        self.assertEqual(job.state["report"]["new_assets"], 1)
        self.assertTrue(self.catalog_built.is_set())

    def test_stop(self):
        def slow(cfg, root, args, report):
            for i in range(200):
                common.log(f"Booth: file {i}")
                time.sleep(0.05)
        downloader.sync_booth = slow
        job = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        self.run_job(job, stop_after=0.5)
        self.assertTrue(job.state["message"].startswith("Stopped"))
        self.assertLess(len(job.state["log"]), 60, "it stopped early")
        self.assertTrue(self.catalog_built.is_set(), "what did download is still catalogued")
        self.assertFalse(job.state["running"])
        self.assertFalse(job.cancel(), "nothing left to stop")

    def test_stop_reaches_the_job_whoever_else_is_logging(self):
        """Log messages reach every listener, from any thread. Stop has to end the job itself, not whichever
        thread happened to log next (on Windows CI, another test's leftover thread took the Stop, and the job ran on
        to 'Done')."""
        def slow(cfg, root, args, report):
            for i in range(200):
                common.log(f"Booth: file {i}")
                time.sleep(0.05)
        downloader.sync_booth = slow
        chatter_on, stolen = threading.Event(), []

        def chatter():
            while not chatter_on.is_set():
                try:
                    common.log("elsewhere")
                except BaseException as e:   # noqa: B036 - what the job's Stop would raise in the wrong thread
                    stolen.append(type(e).__name__)
                time.sleep(0.002)
        other = threading.Thread(target=chatter, daemon=True)
        other.start()
        self.addCleanup(chatter_on.set)
        job = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        self.run_job(job, stop_after=0.5)
        chatter_on.set()
        other.join(5)
        self.assertEqual(stolen, [], "Stop was raised in another thread")
        self.assertTrue(job.state["message"].startswith("Stopped"), job.state["message"])
        self.assertLess(len([line for line in job.state["log"] if line.startswith("Booth")]), 60, "it stopped early")

    def test_stopped_is_never_overwritten_by_stopping(self):
        """Stop said "Stopping" after telling the job to stop: a job that stopped in between ended up saying
        "Stopping", and Tasks listed it as done instead of stopped."""
        job = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        job.state.update(running=True, task="download")
        seen = []

        class Watched(threading.Event):
            def set(self):
                seen.append(job.state["message"])
                super().set()
        job.stop = Watched()
        self.assertTrue(job.cancel())
        self.assertEqual(seen, ["Stopping"], "said before the job can see it")

    def test_one_job_at_a_time(self):
        """A second job waits its turn (issue #49): it's queued, and runs once the first has finished."""
        started = threading.Event()
        release = threading.Event()

        def waits(cfg, root, args, report):
            started.set()
            release.wait(10)
        downloader.sync_booth = waits
        job = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        done = threading.Semaphore(0)
        job.on_download_done = done.release
        self.assertEqual(job.start("download", ["booth"]), "started")
        started.wait(5)
        self.assertEqual(job.start("download", ["booth"], only="Rusk"), "queued", "a second job waits its turn")
        self.assertEqual([q["label"] for q in job.state["queue"]], ['Download: Booth ("Rusk")'])
        release.set()
        # both, the queued one too: left to run after the test, it ran the real Booth sync (tearDown puts it back),
        # whose browser kept the class's folder in use on Windows (tearDownClass: WinError 32)
        for which in ("the first", "the queued one"):
            self.assertTrue(done.acquire(timeout=10), f"{which} finished")
        for _ in range(600):   # (the runner frees itself just after the callback)
            if not job.state["running"] and not job.state["queue"]:
                break
            time.sleep(0.05)
        self.assertFalse(job.state["running"] or job.state["queue"], "nothing left to run after the test")


class JobQueue(IsolatedTestCase):
    """Issue #49: jobs started while another runs wait in a queue, in order, and can be taken off it; finished
    jobs are kept for the Tasks tab."""

    def setUp(self):
        from unittest import mock
        self.job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        self.job.history = []
        self.ran, self.gates = [], {}

        def fake(stores, only, keys=None, check=False, **_kw):
            self.ran.append(only)
            self.job._set(message=f"working on {only}")
            gate = self.gates.get(only)
            if gate:
                gate.wait(10)
            if only == "boom":
                raise RuntimeError("the store went away")
        patch = mock.patch.object(self.job, "_download", fake)
        patch.start()
        self.addCleanup(patch.stop)
        where = Path(tempfile.mkdtemp()) / "tasks.json"
        saving = mock.patch.object(jobs, "tasks_file", lambda: where)
        saving.start()
        self.addCleanup(saving.stop)

    def wait_idle(self):
        for _ in range(1500):
            if not self.job.state["running"] and not self.job.state["queue"]:
                return
            time.sleep(0.02)
        self.fail("the queue never finished")

    def test_in_order_and_removable(self):
        self.gates["a"] = threading.Event()
        self.assertEqual(self.job.start("download", ["booth"], only="a"), "started")
        self.assertEqual(self.job.start("download", ["booth"], only="b"), "queued")
        self.assertEqual(self.job.start("download", ["booth"], only="c"), "queued")
        self.assertEqual(self.job.start("download", ["gumroad"], only="d"), "queued")
        self.assertIsNone(self.job.start("download", ["booth"], only="c"), "the same job isn't queued twice")
        self.assertIsNone(self.job.start("download", ["booth"], only="e", queue=False), "not queued when asked not to")
        waiting = self.job.state["queue"]
        self.assertEqual([q["label"] for q in waiting], ['Download: Booth ("b")', 'Download: Booth ("c")',
                                                         'Download: Gumroad ("d")'])
        self.assertTrue(self.job.remove(waiting[1]["id"]))
        self.assertFalse(self.job.remove(waiting[1]["id"]), "already gone")
        self.gates["a"].set()
        self.wait_idle()
        self.assertEqual(self.ran, ["a", "b", "d"])

    def test_the_task_log(self):
        self.job.start("download", ["booth"], only="ok")
        self.job.start("download", ["booth"], only="boom")
        self.wait_idle()
        newest, oldest = self.job.tasks()["history"]
        self.assertEqual((oldest["outcome"], newest["outcome"]), ("done", "failed"))
        self.assertIn("working on ok", oldest["log"])
        self.assertIn("the store went away", newest["message"])
        self.assertTrue(newest["started"] <= newest["ended"])
        again = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        self.assertEqual([h["outcome"] for h in again.history], ["done", "failed"], "kept in tasks.json")

    def test_a_scheduled_sync_never_queues(self):
        self.gates["a"] = threading.Event()
        self.job.start("download", ["booth"], only="a")
        self.assertIsNone(self.job.start("sync", ["booth"], scheduled=True, queue=False))
        self.gates["a"].set()
        self.wait_idle()

    def test_the_runner_let_go_by_something_else(self):
        """Something that holds the runner without being a job (resealing the catalog at startup) starts what
        queued meanwhile when it lets go."""
        self.job.busy.acquire()
        self.assertEqual(self.job.start("download", ["booth"], only="x"), "queued")
        self.job.busy.release()
        self.job.kick()
        self.wait_idle()
        self.assertEqual(self.ran, ["x"])


class ForceStop(IsolatedTestCase):
    """Issue #201: Stop and Force stop end a task at once, not after a wait it was in the middle of (between a store's
    pages, before trying a download again), nor when a quiet store's connection times out."""

    def setUp(self):
        from unittest import mock
        self.job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        self.job.history = []
        self.waiting = threading.Event()

        def fake(stores, only, keys=None, check=False, **_kw):   # a download waiting to try again, saying nothing
            self.job._set(task="download", message="Booth: trying again in 30 s")   # (as _download says)
            self.waiting.set()
            common.pause(30)
            self.job._set(message="it carried on after the wait")
        for patch in (mock.patch.object(self.job, "_download", fake),
                      mock.patch.object(jobs, "tasks_file", lambda: Path(tempfile.mkdtemp()) / "tasks.json"),
                      mock.patch.object(jobs, "end_browsers", lambda: False), mock.patch.object(jobs, "stop_install", lambda: None)):
            patch.start()
            self.addCleanup(patch.stop)

    def ends_within(self, seconds):
        started = time.monotonic()
        while self.job.state["running"]:
            if time.monotonic() - started > seconds:
                self.fail(f"still running {seconds} s later")
            time.sleep(0.02)
        return self.job.history[-1]

    def test_force_stop_ends_a_wait(self):
        self.assertEqual(self.job.start("download", ["booth"], only="x"), "started")
        self.assertTrue(self.waiting.wait(5))
        self.assertTrue(self.job.force_stop())
        done = self.ends_within(2)
        self.assertEqual(done["outcome"], "stopped")
        self.assertTrue(done["message"].startswith("Force stopped"), done["message"])
        self.assertNotIn("carried on", done["message"])

    def test_stop_ends_a_wait_too(self):
        self.assertEqual(self.job.start("download", ["booth"], only="x"), "started")
        self.assertTrue(self.waiting.wait(5))
        self.assertTrue(self.job.cancel())
        self.assertEqual(self.ends_within(2)["outcome"], "stopped")

    def test_outside_a_job_a_pause_is_a_wait(self):
        started = time.monotonic()
        common.pause(0.05)
        self.assertGreaterEqual(time.monotonic() - started, 0.04)


class Retries(IsolatedTestCase):
    """Issue #19: a file download that fails is tried again (download_retries more times) before it counts as
    failed, unless trying again can't help."""

    def report(self, retries=2):
        return downloader.Report(retries=retries)

    def test_tried_again_until_it_works(self):
        calls, waits = [], []

        def flaky():
            calls.append(1)
            if len(calls) < 3:
                raise ConnectionError("connection reset")
            return "got it"
        self.assertEqual(downloader.with_retries(self.report(), "a.zip", flaky, sleep=waits.append), "got it")
        self.assertEqual(len(calls), 3)
        self.assertEqual(len(waits), 2)

    def test_gives_up_after_the_last_try(self):
        calls = []

        def broken():
            calls.append(1)
            raise TimeoutError("timed out")
        with self.assertRaises(TimeoutError):
            downloader.with_retries(self.report(1), "a.zip", broken, sleep=lambda s: None)
        self.assertEqual(len(calls), 2)
        calls.clear()
        with self.assertRaises(TimeoutError):
            downloader.with_retries(self.report(0), "a.zip", broken, sleep=lambda s: None)
        self.assertEqual(len(calls), 1, "0: not tried again")

    def test_not_when_trying_again_cant_help(self):
        import requests
        from hoard import egress
        gone = requests.HTTPError("404 Not Found", response=mock_response(404))
        busy = requests.HTTPError("503", response=mock_response(503))
        for e, again in ((gone, False), (common.NotLoggedIn("signed out"), False),
                         (egress.UnsafeRequest("refused"), False), (busy, True), (ConnectionError(), True),
                         (OSError(errno.ENAMETOOLONG, "File name too long"), False), (OSError(errno.EIO, "I/O"), True)):
            calls = []

            def fails(e=e):
                calls.append(1)
                raise e
            with self.assertRaises(type(e)):
                downloader.with_retries(self.report(), "a.zip", fails, sleep=lambda s: None)
            self.assertEqual(len(calls), 3 if again else 1, repr(e))

    def test_the_setting(self):
        self.assertEqual(config.DEFAULT_CONFIG["download_retries"], 2)
        for value, n in ((0, 0), (5, 5), (9, 2), ("3", 2), (True, 2)):
            self.assertEqual(downloader.download_retries({"download_retries": value}), n)

    def test_a_file_host_having_a_bad_moment(self):
        """itch.io's file host answers 503 once: the file is fetched on the next try, and nothing failed."""
        from unittest import mock
        _ItchStandIn.start()
        self.addCleanup(_ItchStandIn.stop)
        cfg = _ItchStandIn.use(self)
        root = Path(tempfile.mkdtemp())
        _ItchStandIn.fail_next = 1
        import types
        report = downloader.Report(retries=2)
        with mock.patch.object(downloader, "save_thumbnail", lambda *a, **k: None):
            downloader.sync_itch(cfg, root, types.SimpleNamespace(headed=False, only=None, dry_run=False), report)
        self.assertEqual(report.failed, [])
        self.assertEqual(_ItchStandIn.fail_next, 0)
        self.assertTrue((root / "Itch" / "Kitsu Studio" / "Paw Suit" / "PawSuit_v1.2.unitypackage").is_file())


def mock_response(status):
    from unittest import mock
    return mock.Mock(status_code=status)


class RecentlyAdded(IsolatedTestCase):
    """Issue #18: when each item first appeared in the library, for Recently added and the New badge."""

    def setUp(self):
        self.lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")

    def test_a_stores_first_read_isnt_new(self):
        self.lib.replace_store("booth", [library.item("booth", "1", name="Rusk")])
        (rusk,) = self.lib.data["items"]
        first = self.lib.data["stores"]["booth"]["first_read"]
        self.assertEqual(rusk["added"], first, "dated, but not after the first read: not new")
        time.sleep(1.1)
        self.lib.replace_store("booth", [library.item("booth", "1", name="Rusk"), library.item("booth", "2", name="Mochi")])
        rusk, mochi = self.lib.data["items"]
        self.assertEqual(rusk["added"], first, "an item seen before keeps its time")
        self.assertGreater(mochi["added"], self.lib.data["stores"]["booth"]["first_read"])
        again = library.Library(self.lib.path)
        self.assertEqual([i["added"] for i in again.data["items"]], [rusk["added"], mochi["added"]], "kept in library.json")
        self.assertEqual(again.data["stores"]["booth"]["first_read"], first)

    def test_a_library_from_before_times_were_kept(self):
        """Items listed before this version have no time; anything that appears from then on is new."""
        self.lib.data["items"] = [library.item("booth", "1", name="Rusk")]
        self.lib.data["stores"]["booth"] = {"count": 1, "error": None, "source": "refresh"}
        self.lib.replace_store("booth", [library.item("booth", "1", name="Rusk"), library.item("booth", "2", name="Mochi")])
        rusk, mochi = self.lib.data["items"]
        self.assertIsNone(rusk["added"])
        self.assertEqual(self.lib.data["stores"]["booth"]["first_read"], "")
        self.assertTrue(mochi["added"])

    def test_bad_times_are_dropped(self):
        for bad in ("yesterday", "2026-01-01", "<script>", 12345):
            self.assertIsNone(library.item("booth", "1", name="Rusk", added=bad)["added"])
        self.assertEqual(library.item("booth", "1", added="2026-09-30T10:00:00+00:00")["added"], "2026-09-30T10:00:00+00:00")

    def test_new_in_the_library_page(self):
        cfg = {**config.load_config(), "new_days": 7}
        srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            old = "2020-01-01T00:00:00+00:00"
            with srv.lib.lock:
                srv.lib.data["stores"]["booth"] = {"count": 3, "error": None, "source": "refresh", "first_read": old}
                srv.lib.data["items"] = [library.item("booth", "1", name="Old", added=old),
                                         library.item("booth", "2", name="Fresh", added=common.now_iso()),
                                         library.item("booth", "3", name="Undated")]

            def library_page():
                c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
                c.request("GET", "/api/library", headers={ACCESS_HEADER: srv.key})
                data = json.loads(c.getresponse().read()); c.close()
                return {i["name"]: i["new"] for i in data["items"]}
            self.assertEqual(library_page(), {"Old": False, "Fresh": True, "Undated": False})
            srv.cfg["new_days"] = 0
            self.assertEqual(library_page(), {"Old": False, "Fresh": False, "Undated": False}, "0: nothing is marked")
        finally:
            srv.shutdown()
            srv.server_close()

    def test_the_setting(self):
        cfg = config.load_config()
        self.assertEqual(server.apply_settings(cfg, {"new_days": 14}), {"new_days": 14})
        for bad in (2, "7", True):
            with self.assertRaises(ValueError):
                server.apply_settings(cfg, {"new_days": bad})


class SigningOut(IsolatedTestCase):
    """Signing out of a store forgets what that account owns, so the next account never sees it."""

    def test_clear_store(self):
        tmp = Path(tempfile.mkdtemp())
        lib = library.Library(tmp / "library.json")
        lib.data["items"] = [library.item("jinxxy", "a", name="Paw Suit", thumbnail="https://cdn.jinxxy.com/a.png"),
                             library.item("booth", "1", name="Rusk")]
        lib.data["stores"] = {"jinxxy": {"count": 1}, "booth": {"count": 1}}
        lib.save()
        import hashlib
        library.THUMB_DIR.mkdir(parents=True, exist_ok=True)
        cached = library.THUMB_DIR / (hashlib.sha1(b"https://cdn.jinxxy.com/a.png").hexdigest() + ".png")
        cached.write_bytes(b"png")
        self.assertEqual(lib.clear_store("jinxxy", "Signed out."), 1)
        self.assertEqual([i["store"] for i in library.Library(tmp / "library.json").data["items"]], ["booth"])
        self.assertFalse(cached.exists(), "the cached picture shows what was bought, so it goes too")
        self.assertEqual(lib.data["stores"]["jinxxy"]["count"], 0)

    def test_sign_out_job_clears_the_list(self):
        tmp = Path(tempfile.mkdtemp())
        lib = library.Library(tmp / "library.json")
        lib.data["items"] = [library.item("gumroad", "x", name="Hoodie")]
        lib.data["stores"] = {"gumroad": {"count": 1}}
        job = jobs.Jobs(config.load_config(), lib)
        saved = jobs.sign_out, jobs._playwright
        jobs.sign_out = lambda p, cfg, store: "Gumroad: deleted the saved sign-in (3 cookies, plus the store's site data)."

        class NoBrowser:
            def __enter__(self): return None
            def __exit__(self, *a): return False
        jobs._playwright = lambda: NoBrowser
        try:
            job._logout(["gumroad"])
        finally:
            jobs.sign_out, jobs._playwright = saved
        self.assertEqual(lib.data["items"], [])
        self.assertIn("Removed 1 items", lib.data["stores"]["gumroad"]["error"])
        self.assertIn("downloaded files are still on disk", lib.data["stores"]["gumroad"]["error"])
        self.assertNotIn("backup", lib.data["stores"]["gumroad"]["error"], "none was made: none is named")

    def test_a_store_signed_out_of_names_the_backup_made_before(self):
        """6.0 beta 4: a tester signed out of Payhip to change browsers, and its list of 540 went. The row says where
        a backup from just before has them."""
        tmp = Path(tempfile.mkdtemp())
        lib = library.Library(tmp / "library.json")
        lib.data["items"] = [library.item("payhip", "x", name="Hoodie")]
        lib.data["stores"] = {"payhip": {"count": 1}}
        job = jobs.Jobs(config.load_config(), lib)

        class NoBrowser:
            def __enter__(self): return None
            def __exit__(self, *a): return False
        with mock.patch.object(jobs, "sign_out", lambda p, cfg, store: "Payhip: deleted the saved sign-in."), \
                mock.patch.object(jobs, "_playwright", lambda: NoBrowser):
            job._logout(["payhip"], backup={"name": "Hoard backup 2026-12-23 2015 (before signing out).json", "hidden": 0})
        error = lib.data["stores"]["payhip"]["error"]
        self.assertIn("Removed 1 items", error)
        # (sign in first: a list read from a store whose sign-in is gone is removed when Hoard starts)
        self.assertIn("A backup from just before has them: sign in to Payhip again, then Settings, Backup, Restore a "
                      "backup (Hoard backup 2026-12-23 2015 (before signing out).json).", error)
        lib.data["items"] = [library.item("payhip", "y", name="Scarf")]
        with mock.patch.object(jobs, "sign_out", lambda p, cfg, store: "Payhip: deleted the saved sign-in."), \
                mock.patch.object(jobs, "_playwright", lambda: NoBrowser):
            job._logout(["payhip"], backup={"name": "b.json", "hidden": 2})
        self.assertIn("A backup from just before has them, but not the 2 hidden ones (your hidden library was "
                      "locked): sign in to Payhip again", lib.data["stores"]["payhip"]["error"])

    def test_sign_out_keeps_a_backup_first_when_it_takes_products_out(self):
        """POST /api/logout: a backup of everything first when the store signed out of has products in the list (they
        leave it), handed to the job, with how many hidden ones it leaves out while the hidden library is locked; none
        for a store with none, for one Hoard no longer reads (its products stay), or for every store at once (how
        you take everything off this computer: a backup in Documents would keep it there)."""
        from hoard import backup
        kept_in = Path(tempfile.mkdtemp())   # (not the Documents folder of whoever runs the tests)
        self.addCleanup(shutil.rmtree, kept_in, True)
        patch = mock.patch.object(backup, "backups_dir", lambda: kept_in)
        patch.start()
        self.addCleanup(patch.stop)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tempfile.mkdtemp(), "setup_done": True},
                               lan=False)
        with srv.lib.lock:   # (in memory only)
            srv.lib.data["items"] = [library.item("payhip", "1", name="Hoodie"), library.item("payhip", "2", name="Scarf"),
                                     library.item("jinxxy", "3", name="Paw Suit")]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def sign_out(store):
            """POST /api/logout for store, the job itself not run: what it was started with."""
            with mock.patch.object(srv.jobs, "start", return_value="started") as start:
                c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
                c.request("POST", "/api/logout", json.dumps({"stores": [store]}),
                          {ACCESS_HEADER: srv.key, "Content-Type": "application/json"})
                self.assertEqual(c.getresponse().status, 202)
                c.close()
            return start.call_args
        from hoard import marks
        from hoard.tags import tag_key
        hidden = frozenset({tag_key("payhip", "Scarf", "2")})
        with mock.patch.object(marks.MarkStore, "keys", lambda self, kind: hidden if kind == "hidden" else frozenset()):
            made = sign_out("payhip")
        self.assertEqual(made.args[:2], ("logout", ["payhip"]))
        self.assertEqual(made.kwargs["backup"]["hidden"], 1, "locked: the hidden one isn't in it, and the row says so")
        name = made.kwargs["backup"]["name"]
        self.assertRegex(name, r"^Hoard backup .+ \(before signing out\)\.json$")
        kept = backup.read((backup.backups_dir() / name).read_bytes())
        self.assertEqual(sorted(i["name"] for i in kept["library"]["items"]), ["Hoodie", "Paw Suit", "Scarf"])
        self.assertIsNone(sign_out("booth").kwargs["backup"], "nothing from Booth: no backup")
        self.assertIsNone(sign_out("jinxxy").kwargs["backup"], "Jinxxy's products stay: no backup")
        self.assertIsNone(sign_out("all").kwargs["backup"], "every store: nothing of yours left behind in Documents")
        self.assertEqual(sum(1 for _ in backup.backups_dir().glob("*(before signing out)*.json")), 1)


class JinxxyBanners(IsolatedTestCase):
    """Copies of Jinxxy's default banner saved as product pictures by older versions are removed."""

    def setUp(self):
        from hoard.paths import data_dir
        self.marker = data_dir() / "jinxxy-banners-checked"
        storage.remove(self.marker, missing_ok=True)
        self.addCleanup(storage.remove, self.marker, missing_ok=True)

    def test_repeated_pictures_are_forgotten(self):
        store = Path(tempfile.mkdtemp()) / "Jinxxy"
        for creator, product, data in (("A", "One", b"BANNER"), ("B", "Two", b"BANNER"), ("C", "Three", b"REAL"),
                                       ("C", "Three v2", b"REAL")):   # one creator's two copies: a real picture
            (store / creator / product).mkdir(parents=True)
            (store / creator / product / "_thumbnail.png").write_bytes(data)
        self.assertEqual(downloader.forget_repeated_thumbnails(store), 2)
        self.assertEqual(sorted(p.parent.name for p in store.rglob("_thumbnail.png")), ["Three", "Three v2"])
        for creator in ("D", "E"):   # done once: not every sync (it deleted pictures each time, then saved them again)
            (store / creator / "X").mkdir(parents=True)
            (store / creator / "X" / "_thumbnail.png").write_bytes(b"SAME")
        self.assertEqual(downloader.forget_repeated_thumbnails(store), 0)


class PayhipShops(IsolatedTestCase):
    """Payhip keeps purchases per shop; the shops you list are the only extra sites Hoard trusts for Payhip."""

    def tearDown(self):
        config.apply_store_sites(config.load_config())

    def test_addresses(self):
        good = {"myshop.store": "https://myshop.store", "https://myshop.store/b-account": "https://myshop.store",
                "payhip.com/MyShop": "https://payhip.com/MyShop", "https://payhip.com/MyShop/b-account": "https://payhip.com/MyShop"}
        for given, kept in good.items():
            self.assertEqual(config.clean_payhip_shop(given), kept, given)
        for bad in ("http://localhost", "https://127.0.0.1", "https://[::1]/", "https://user@shop.example", "payhip.com",
                    "https://payhip.com/a/b", "shop", "javascript:alert(1)", "https://shop.example:8443", ""):
            self.assertIsNone(config.clean_payhip_shop(bad), bad)

    def test_only_listed_shops_count_as_payhip(self):
        from hoard import safety
        cfg = config.load_config()
        cfg["payhip"]["shops"] = ["myshop.store"]
        config.apply_store_sites(cfg)
        self.assertTrue(safety.store_link("payhip", "https://myshop.store/b-account/digital/x"))
        self.assertIsNone(safety.store_link("payhip", "https://myshop.store.evil.example/"))
        self.assertIsNone(safety.store_link("booth", "https://myshop.store/"), "a Payhip shop never counts for another store")
        cfg["payhip"]["shops"] = []
        config.apply_store_sites(cfg)
        self.assertIsNone(safety.store_link("payhip", "https://myshop.store/b-account/digital/x"), "removed means removed")

    def test_settings(self):
        cfg = config.load_config()
        change = server.apply_settings(cfg, {"payhip_shops": ["myshop.store", "https://myshop.store/b-account", "payhip.com/Two"]})
        self.assertEqual(change["payhip"]["shops"], ["https://myshop.store", "https://payhip.com/Two"])
        with self.assertRaises(ValueError):
            server.apply_settings(cfg, {"payhip_shops": ["http://192.168.1.5"]})
        both = server.apply_settings(cfg, {"payhip_shops": ["a.store"], "stores": {"payhip": {"enabled": False}}})
        self.assertEqual(both["payhip"], {"shops": ["https://a.store"], "enabled": False})


class ArchiveHideRemove(IsolatedTestCase):
    """Your archive, hidden and removed choices, and the hidden library's PIN."""

    def store(self):
        from hoard import marks
        return marks.MarkStore(Path(tempfile.mkdtemp()) / "marks.json")

    def test_choices_persist_and_validate(self):
        st = self.store()
        st.change("archived", {"booth:rusk", "bad key!"}, True)
        st.change("removed", {"payhip:pollution"}, True)
        again = type(st)(st.path).load()
        self.assertEqual((again["archived"], again["removed"]), ({"booth:rusk"}, {"payhip:pollution"}))
        st.change("unarchived", {"booth:rusk"}, True)
        self.assertEqual(st.load()["archived"], set(), "moving back out of the archive undoes archiving")
        with self.assertRaises(Exception):
            st.change("hidden", {"booth:rusk"}, True)   # no PIN yet

    def test_a_renamed_product_keeps_its_choice(self):
        """Issue #224: a choice is kept by the product's name (as tags are), so a store renaming it, or a newer Hoard
        reading its name differently, brought a removed product back into view. Each choice also remembers the
        store's own key of what it was made for, and follows it to its new name."""
        st = self.store()
        st.change("removed", {"booth:oldsuit"}, True, {"booth:1": "booth:oldsuit", "booth:9": "booth:other", "bad": "booth:oldsuit"})
        self.assertEqual(st.load()["ids"]["removed"], {"booth:1": "booth:oldsuit"}, "only the products marked, with good keys")
        renamed = [{"key": "booth:1", "tag_key": "booth:newsuit"}, {"key": "booth:2", "tag_key": "booth:hat"}]
        self.assertTrue(st.follow(renamed))
        again = type(st)(st.path).load()
        self.assertEqual(again["removed"], {"booth:oldsuit", "booth:newsuit"})
        self.assertEqual(again["ids"]["removed"], {"booth:1": "booth:newsuit"})
        self.assertFalse(st.follow(renamed), "nothing more to change, so nothing is written")
        st.change("removed", {"booth:newsuit"}, False)   # restored under its new name: it stays restored
        self.assertFalse(st.follow(renamed))
        self.assertNotIn("booth:newsuit", st.load()["removed"])
        st.change("removed", {"booth:hat"}, True)   # marked before Hoard kept store keys: they're learned
        self.assertTrue(st.follow(renamed))
        self.assertEqual(st.load()["ids"]["removed"]["booth:2"], "booth:hat")
        self.assertTrue(st.follow([{"key": "booth:2", "tag_key": "booth:tophat"}]))
        self.assertIn("booth:tophat", st.load()["removed"])

    def test_the_library_follows_a_renamed_product(self):
        from hoard import marks, tags
        srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        lib = srv.lib
        with lib.lock:
            lib.data["items"] = [library.item("booth", "701", name="Fox Suit"), library.item("booth", "702", name="Plain Hat")]
            lib.save()
        self.addCleanup(lambda: storage.remove(marks.MarkStore().path, missing_ok=True))   # (the data folder is every test's)

        def call(method, path, body=None):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request(method, path, body=json.dumps(body) if body is not None else None,
                      headers={**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: srv.key})
            r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
            return data
        self.assertTrue(call("POST", "/api/marks", {"kind": "removed", "keys": [tags.tag_key("booth", "Fox Suit")], "on": True}).get("ok"))
        with lib.lock:   # the store renamed it
            lib.data["items"] = [library.item("booth", "701", name="Fox Suit Deluxe Edition"), library.item("booth", "702", name="Plain Hat")]
            lib.save()
        got = {i["name"]: i["mark"] for i in call("GET", "/api/library")["items"]}
        self.assertEqual(got, {"Fox Suit Deluxe Edition": "removed", "Plain Hat": None})
        self.assertIn(tags.tag_key("booth", "Fox Suit Deluxe Edition"), marks.MarkStore().load()["removed"])

    def test_pin(self):
        from hoard import marks
        st = self.store()
        st.set_pin("4821")
        raw = st.path.read_text()
        # the PIN isn't kept as any value in the file (a hash or salt can hold "4821" by chance: checking the raw
        # text for it failed a few times in every 1,000 runs, as in CI on PR #38)
        def values(x):
            return [v for y in x.values() for v in values(y)] if isinstance(x, dict) else \
                   [v for y in x for v in values(y)] if isinstance(x, list) else [str(x)]
        self.assertNotIn("4821", values(json.loads(raw)))
        self.assertNotIn('"4821"', raw)
        self.assertIn("scrypt" if "scrypt" in raw else '"n"', raw)
        st.check_pin("4821")
        for _ in range(marks.FREE_TRIES):
            with self.assertRaises(marks.PinError):
                st.check_pin("0000")
        with self.assertRaises(marks.PinError) as waiting:
            type(st)(st.path).check_pin("4821")   # the wait survives a restart, and applies to the right PIN too
        self.assertIn("Try again in", str(waiting.exception))
        with self.assertRaises(marks.PinError):
            st.set_pin("9999", current="0000")

    def test_forgotten_pin_deletes_never_reveals(self):
        st = self.store()
        st.set_pin("4821")
        st.change("hidden", {"booth:secret"}, True)
        self.assertEqual(st.forget_hidden(), {"booth:secret"})
        data = st.load()
        self.assertEqual((data["hidden"], data["pin"]), (set(), None))

    def test_editing_the_file_drops_the_pin(self):
        st = self.store()
        st.set_pin("4821")
        raw = json.loads(st.path.read_text())
        raw["hidden"] = ["booth:x"]
        st.path.write_text(json.dumps(raw))
        self.assertIsNone(st.load()["pin"], "an edited file can't keep a PIN someone else chose")

    def test_the_server_keeps_hidden_items_private(self):
        from hoard import marks, tags
        srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        lib = srv.lib
        with lib.lock:
            lib.data["items"] = [library.item("booth", "1", name="Secret Suit"), library.item("booth", "2", name="Plain Hat")]
            lib.save()
        secret = tags.tag_key("booth", "Secret Suit")
        st = marks.MarkStore()
        st.set_pin("4821")
        st.change("hidden", {secret}, True)
        try:
            def call(method, path, body=None, cookie=None):
                c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
                headers = {**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: srv.key}
                if cookie:
                    headers["Cookie"] = cookie
                c.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
                r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
                return r.status, data, r.getheader("Set-Cookie")
            _, locked, _ = call("GET", "/api/library")
            self.assertEqual([i["name"] for i in locked["items"]], ["Plain Hat"])
            self.assertEqual(call("POST", "/api/marks", {"kind": "hidden", "keys": [secret], "on": False})[0], 403)
            self.assertEqual(call("POST", "/api/unlock", {"pin": "0000"})[0], 403)
            status, _, cookie = call("POST", "/api/unlock", {"pin": "4821"})
            self.assertEqual(status, 200)
            self.assertIn("HttpOnly", cookie)
            self.assertIn("SameSite=Strict", cookie)
            _, unlocked, _ = call("GET", "/api/library", cookie=cookie.split(";")[0])
            self.assertEqual(sorted(i["name"] for i in unlocked["items"]), ["Plain Hat", "Secret Suit"])
            self.assertEqual(len(call("GET", "/api/library")[1]["items"]), 1, "other browsers stay locked")
            call("POST", "/api/lock", {})
            self.assertEqual(len(call("GET", "/api/library", cookie=cookie.split(";")[0])[1]["items"]), 1, "Lock now locks")
            self.assertEqual(call("POST", "/api/purge", {"keys": [secret]})[1].get("deleted"), 0, "only removed items can be purged")
            # hidden and removed too: still hidden (it was labelled removed, and let out while locked)
            st.change("removed", {secret}, True)
            self.assertEqual([i["name"] for i in call("GET", "/api/library")[1]["items"]], ["Plain Hat"])
            self.assertNotIn("Secret Suit", json.dumps(call("GET", "/api/assets")[1]))
            # the setup assistant's view of the job is the browser-safe one: no diagnostics, hidden names masked
            srv.jobs.state.update(message="Read Secret Suit", diagnostic={"traceback": "C:\\Users\\x\\hoard\\jobs.py"})
            job = call("GET", "/api/setup")[1]["job"]
            self.assertNotIn("diagnostic", job)
            self.assertNotIn("Secret Suit", job["message"])
            srv.jobs.state.update(message="", diagnostic=None)
        finally:
            storage.remove(marks.MarkStore().path, missing_ok=True)
            srv.shutdown()
            srv.server_close()

    def test_hidden_locks_itself_again_when_left_alone(self):
        """Issue #248: the page asking for news doesn't keep Hidden unlocked; only someone using the page does, and
        left alone it locks itself again, the page told how long it has."""
        from hoard import marks, tags
        srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        with srv.lib.lock:
            srv.lib.data["items"] = [library.item("booth", "1", name="Secret Suit"), library.item("booth", "2", name="Plain Hat")]
            srv.lib.save()
        st = marks.MarkStore()
        st.set_pin("4821")
        st.change("hidden", {tags.tag_key("booth", "Secret Suit")}, True)
        try:
            def call(method, path, body=None, cookie=None):
                c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
                headers = {**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: srv.key}
                if cookie:
                    headers["Cookie"] = cookie
                c.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
                r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
                return r.status, data, r.getheader("Set-Cookie")
            cookie = call("POST", "/api/unlock", {"pin": "4821"})[2].split(";")[0]
            token = cookie.split("=", 1)[1]
            privacy = call("GET", "/api/library", cookie=cookie)[1]["privacy"]
            self.assertTrue(privacy["unlocked"])
            self.assertGreater(privacy["lock_in"], server.UNLOCK_MINUTES * 60 - 30)
            srv.unlocks[token] = time.time() + 20   # (fourteen minutes and more later)
            for path in ("/api/library", "/api/assets", "/api/status", "/api/tasks"):
                call("GET", path, cookie=cookie)
            self.assertLessEqual(call("GET", "/api/library", cookie=cookie)[1]["privacy"]["lock_in"], 20,
                                 "the page asking for news doesn't keep it unlocked")
            self.assertLessEqual(call("GET", "/api/assets", cookie=cookie)[1]["privacy"]["lock_in"], 20)
            self.assertLessEqual(call("POST", "/api/unlock/touch", {}, cookie=cookie)[1]["lock_in"], 20,
                                 "only asking how long is left")
            touched = call("POST", "/api/unlock/touch", {"used": True}, cookie=cookie)[1]
            self.assertTrue(touched["unlocked"])
            self.assertGreater(touched["lock_in"], server.UNLOCK_MINUTES * 60 - 30, "someone's using it: a while longer")
            srv.unlocks[token] = time.time() - 1   # left alone
            _, now, _ = call("GET", "/api/library", cookie=cookie)
            self.assertEqual([i["name"] for i in now["items"]], ["Plain Hat"])
            self.assertEqual((now["privacy"]["unlocked"], now["privacy"]["lock_in"]), (False, 0))
            self.assertEqual(call("POST", "/api/unlock/touch", {"used": True}, cookie=cookie)[1],
                             {"ok": True, "unlocked": False, "lock_in": 0}, "using the page doesn't unlock it again")
            self.assertEqual(call("POST", "/api/unlock/touch", {"used": True})[1]["unlocked"], False)
        finally:
            storage.remove(marks.MarkStore().path, missing_ok=True)
            srv.shutdown()
            srv.server_close()

    def test_downloads_carry_the_librarys_marks(self):
        """Issue #29: the Downloads page gets each download's mark from the Library (archived by you or by the
        store, removed, hidden), and a hidden one's download only while this browser is unlocked."""
        from unittest import mock
        from hoard import marks, tags
        srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        with srv.lib.lock:
            srv.lib.data["items"] = [library.item("gumroad", "g1", name="Store Archived", archived=True),
                                     library.item("gumroad", "g2", name="Moved Back", archived=True)]
        names = ["Secret Suit", "Old Hat", "Store Archived", "Moved Back", "Gone Pack", "Plain Hat"]
        key = {n: tags.tag_key("gumroad" if n in ("Store Archived", "Moved Back") else "booth", n) for n in names}
        index = {"root": "x", "assets": [{"id": i, "name": n, "store": "gumroad" if n in ("Store Archived", "Moved Back") else "booth",
                                          "tag_key": key[n], "suggested": [], "also_in": []} for i, n in enumerate(names)]}
        st = marks.MarkStore()
        st.set_pin("4821")
        st.change("hidden", {key["Secret Suit"]}, True)
        st.change("archived", {key["Old Hat"]}, True)
        st.change("unarchived", {key["Moved Back"]}, True)
        st.change("removed", {key["Gone Pack"]}, True)
        try:
            def call(method, path, body=None, cookie=None):
                c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
                headers = {**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: srv.key,
                           **({"Cookie": cookie} if cookie else {})}
                c.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
                r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
                return data, r.getheader("Set-Cookie")
            with mock.patch.object(srv, "index", lambda rescan=False, stale_ok=False: index), \
                    mock.patch.object(srv.lib, "save"):
                locked = call("GET", "/api/assets")[0]
                self.assertEqual({a["name"]: a["mark"] for a in locked["assets"]},
                                 {"Old Hat": "archived", "Store Archived": "archived", "Moved Back": None,
                                  "Gone Pack": "removed", "Plain Hat": None})
                self.assertEqual(locked["privacy"], {"pin_set": True, "unlocked": False, "lock_in": 0})
                cookie = call("POST", "/api/unlock", {"pin": "4821"})[1].split(";")[0]
                unlocked = call("GET", "/api/assets", cookie=cookie)[0]
                self.assertEqual({a["name"]: a["mark"] for a in unlocked["assets"]}["Secret Suit"], "hidden")
                self.assertTrue(unlocked["privacy"]["unlocked"])
        finally:
            storage.remove(marks.MarkStore().path, missing_ok=True)
            srv.shutdown()
            srv.server_close()

    def test_removed_products_arent_downloaded(self):
        from hoard import marks, tags
        st = marks.MarkStore()
        st.change("removed", {tags.tag_key("payhip", "Someone Else's Pack")}, True)
        try:
            report = downloader.Report()
            self.assertTrue(downloader.removed_product("payhip", "Someone Else's Pack", report))
            self.assertFalse(downloader.removed_product("payhip", "My Pack", report))
            self.assertIn("removed from your library", report.skipped[0])
        finally:
            storage.remove(st.path, missing_ok=True)

    def test_found_payhip_shops_survive_only_if_valid(self):
        p = Path(tempfile.mkdtemp()) / "library.json"
        lib = library.Library(p)
        lib.data["stores"]["payhip"] = {"count": 0, "found_shops": ["https://good.store", "http://10.0.0.1", "https://xn--pypal-4ve.store"]}
        lib.save()
        self.assertEqual(library.Library(p).data["stores"]["payhip"]["found_shops"], ["https://good.store"])


class RecoveryPhrase(IsolatedTestCase):
    """A forgotten PIN is reset with 6 recovery words, and hidden items stay hidden."""

    def store(self):
        from hoard import marks
        return marks.MarkStore(Path(tempfile.mkdtemp()) / "marks.json")

    def test_the_word_list_is_the_bip39_list(self):
        import hashlib
        from hoard import marks
        text = (REPO / "hoard" / "recovery_words.txt").read_bytes().replace(b"\r\n", b"\n")   # as on any checkout
        self.assertEqual(hashlib.sha256(text).hexdigest(), "2f5eed53a4727b4bf8880d8f3f199efc90e58503646d9ff8eff3a2ed3b24dbda")
        self.assertEqual(len(set(marks.WORDS)), 2048)
        self.assertEqual(len({w[:4] for w in marks.WORDS}), 2048, "every word is unique in its first four letters")

    def test_phrases(self):
        from hoard import marks
        st = self.store()
        phrase = st.set_pin("4821")
        words = phrase.split()
        self.assertEqual(len(words), 6)
        self.assertTrue(all(w in marks.WORDS for w in words))
        on_disk = st.path.read_text()
        self.assertNotIn(phrase, on_disk)
        self.assertIsNone(st.set_pin("1111", current="4821"), "changing the PIN never shows the phrase again")
        self.assertNotEqual(self.store().set_pin("4821"), phrase, "each phrase is new")

    def test_reading_what_people_type(self):
        from hoard import marks
        words = ["abandon", "zoo", "legal", "winner", "thank", "year"]
        for typed in ("abandon zoo legal winner thank year", "1. Abandon, 2. ZOO, 3. lega 4 winn 5 thank 6 year\n",
                      "  abandon\tzoo legal\nwinner thank year  "):
            self.assertEqual(marks.read_phrase(typed), words, typed)
        with self.assertRaises(marks.PinError) as typo:
            marks.read_phrase("abandon zoo legal winner thank yaer")
        self.assertIn("Word 6 (yaer)", str(typo.exception))
        with self.assertRaises(marks.PinError) as short:
            marks.read_phrase("abandon zoo legal")
        self.assertIn("all 6", str(short.exception))

    def test_recover(self):
        from hoard import marks
        st = self.store()
        phrase = st.set_pin("4821")
        st.change("hidden", {"booth:secret"}, True)
        wrong = "abandon ability able about above absent"
        if wrong.split() == phrase.split():   # (a 1 in 2048^6 chance)
            wrong = "zoo zoo zoo zoo zoo zoo"
        with self.assertRaises(marks.PinError):
            st.recover(wrong, "7777")
        self.assertEqual(st.load()["failures"], 1, "wrong phrases count toward the lockout")
        with self.assertRaises(marks.PinError):
            st.recover("abandon zoo legal winner thank yaer", "7777")
        self.assertEqual(st.load()["failures"], 1, "a typo is pointed out without counting as a wrong try")
        st.recover(phrase.upper(), "7777")
        st.check_pin("7777")
        self.assertEqual(st.load()["hidden"], {"booth:secret"}, "hidden products stay hidden")
        self.assertEqual(st.load()["failures"], 0)

    def test_lockout_covers_phrases(self):
        from hoard import marks
        st = self.store()
        phrase = st.set_pin("4821")
        for _ in range(marks.FREE_TRIES):
            with self.assertRaises(marks.PinError):
                st.check_pin("0000")
        with self.assertRaises(marks.PinError) as waiting:
            st.recover(phrase, "7777")
        self.assertIn("Try again in", str(waiting.exception), "the phrase can't be used to get around the wait")

    def test_edited_or_forgotten(self):
        st = self.store()
        st.set_pin("4821")
        raw = json.loads(st.path.read_text())
        raw["hidden"] = ["booth:x"]
        st.path.write_text(json.dumps(raw))
        self.assertIsNone(st.load()["recovery"], "an edited file keeps no phrase")
        st2 = self.store()
        st2.set_pin("4821")
        st2.forget_hidden()
        self.assertIsNone(st2.load()["recovery"])

    def test_endpoints(self):
        from hoard import marks
        srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            def call(path, body, cookie=None):
                c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=30)
                headers = {"Content-Type": "application/json", ACCESS_HEADER: srv.key, **({"Cookie": cookie} if cookie else {})}
                c.request("POST", path, body=json.dumps(body), headers=headers)
                r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
                return r.status, data, (r.getheader("Set-Cookie") or "").split(";")[0]
            status, first, _ = call("/api/pin", {"pin": "4821"})
            self.assertEqual(len(first["recovery"].split()), 6)
            self.assertNotIn("recovery", call("/api/pin", {"pin": "1234", "current": "4821"})[1])
            self.assertEqual(call("/api/pin/phrase", {})[0], 403, "a new phrase needs unlocking")
            _, _, cookie = call("/api/unlock", {"pin": "1234"})
            status, newer, _ = call("/api/pin/phrase", {}, cookie)
            self.assertEqual((status, len(newer["recovery"].split())), (200, 6))
            self.assertEqual(call("/api/pin/recover", {"phrase": first["recovery"], "pin": "5555"})[0], 403, "the old phrase stopped working")
            self.assertEqual(call("/api/pin/recover", {"phrase": newer["recovery"], "pin": "5555"})[0], 200)
            self.assertFalse(srv.unlocks, "recovering locks every browser")
        finally:
            storage.remove(marks.MarkStore().path, missing_ok=True)
            srv.shutdown()
            srv.server_close()


class Sync(IsolatedTestCase):
    """Sync reads what you own, then downloads anything new, as one job that Stop can end."""

    def test_reads_then_downloads(self):
        order = []
        job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        job._refresh = lambda stores, skip_imported=False: order.append(("read", tuple(stores), skip_imported))
        job._download = lambda stores, only: order.append(("download", tuple(stores)))
        done = threading.Event()
        job.on_download_done = done.set
        self.assertTrue(job.start("sync", ["booth", "jinxxy"]))
        for _ in range(600):
            if not job.state["running"]:
                break
            time.sleep(0.05)
        self.assertEqual(order, [("read", ("booth",), True), ("download", ("booth",))],
                         "pages you imported by hand aren't overwritten (and Jinxxy, which Hoard no longer reaches, left out)")
        self.assertFalse(job.state["sync"])

    def test_stop_between_reading_and_downloading(self):
        job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        downloaded = []
        job._refresh = lambda stores, skip_imported=False: (job.state.update(running=True, task="refresh"), job.cancel())
        job._download = lambda stores, only: downloaded.append(stores)
        job._sync(["booth"])
        self.assertEqual(downloaded, [])
        self.assertTrue(job.state["message"].startswith("Stopped"))


class UpdatingOverAnOldInstall(IsolatedTestCase):
    """Python reuses compiled copies whose file date and size haven't changed; an update copied over an old
    install (with its old dates) must still run the new code."""

    def test_new_version_runs(self):
        import re
        import shutil
        import subprocess
        tmp = Path(tempfile.mkdtemp())
        shutil.copytree(REPO / "hoard", tmp / "hoard", ignore=shutil.ignore_patterns("__pycache__"))
        init = tmp / "hoard" / "__init__.py"
        text = init.read_text("utf-8")
        fixed = 1767225600

        def install(version):
            init.write_text(re.sub(r'__version__ = "[^"]+"', f'__version__ = "{version}"', text), "utf-8")
            os.utime(init, (fixed, fixed))
            return subprocess.run([sys.executable, "-m", "hoard", "--version"], cwd=tmp, capture_output=True,
                                  text=True, timeout=60, env={**os.environ, "PYTHONDONTWRITEBYTECODE": ""}).stdout.strip()
        self.assertEqual(install("9.8.7"), "Hoard 9.8.7")
        self.assertEqual(install("9.8.8"), "Hoard 9.8.8", "the old compiled copy was noticed and cleared")

    def test_compiled_copies_checked_by_hash(self):
        """hoard/bytecode.py: the next start runs from compiled copies, each checked against its file's hash on import,
        so a file changed with its date and size kept is never run from an old copy, even with the version check off."""
        import re
        import shutil
        import subprocess
        from hoard import bytecode
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copytree(REPO / "hoard", tmp / "hoard", ignore=shutil.ignore_patterns("__pycache__"))
        init = tmp / "hoard" / "__init__.py"
        text = init.read_text("utf-8")
        fixed = 1767225600

        def install(version):
            init.write_text(re.sub(r'__version__ = "[^"]+"', f'__version__ = "{version}"', text), "utf-8")
            os.utime(init, (fixed, fixed))

        def run():
            env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "HOARD_RESTARTED": "1"}   # (as Hoard.bat runs it)
            return subprocess.run([sys.executable, "-m", "hoard", "--version"], cwd=tmp, capture_output=True,
                                  text=True, timeout=60, env=env).stdout.strip()
        install("9.8.7")
        made = bytecode.refresh(tmp / "hoard")
        self.assertGreater(made, 50)
        self.assertEqual(bytecode.refresh(tmp / "hoard"), 0, "nothing changed: nothing compiled again")
        self.assertFalse(bytecode.stale(init))
        self.assertEqual(run(), "Hoard 9.8.7")
        install("9.8.8")   # (the same size and date: only its hash tells)
        self.assertTrue(bytecode.stale(init))
        self.assertEqual(run(), "Hoard 9.8.8", "a changed file is never run from its old compiled copy")
        self.assertEqual(bytecode.refresh(tmp / "hoard"), 1)

    def test_zip_dates_come_from_the_release(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("build_release", REPO / "scripts" / "build_release.py")
        build = importlib.util.module_from_spec(spec)
        saved = os.environ.get("SOURCE_DATE_EPOCH")
        os.environ["SOURCE_DATE_EPOCH"] = "1800000000"
        try:
            spec.loader.exec_module(build)
            self.assertEqual(build.build_date()[:3], (2027, 1, 15))
        finally:
            if saved is None:
                os.environ.pop("SOURCE_DATE_EPOCH", None)
            else:
                os.environ["SOURCE_DATE_EPOCH"] = saved
        self.assertNotIn("date_time=(2026, 1, 1", (REPO / "scripts" / "build_release.py").read_text())
        for launcher in ("Hoard.bat", "run.sh"):
            self.assertIn("PYTHONDONTWRITEBYTECODE", (REPO / launcher).read_text(), launcher)


class PayhipBotCheck(IsolatedTestCase):
    """A Payhip refresh in a visible window waits while you complete the store's check, instead of giving up."""

    def test_waits_then_carries_on(self):
        from hoard import browser

        class Page:
            url, waits = "https://payhip.com/Shop/b-account", 0
            def wait_for_timeout(self, ms): Page.waits += 1
        saved = browser.goto, browser.still_checking
        calls = []

        def goto(page, url):
            calls.append(url)
            if len(calls) == 1:
                raise browser.Blocked("bot check")
        browser.goto = goto
        browser.still_checking = lambda page: Page.waits < 3
        try:
            said = []
            browser.goto_past_check(Page(), "https://payhip.com/Shop/b-account", 30, said.append)
            self.assertIn("Complete the check", said[0])
            self.assertEqual(Page.waits, 3)
            browser.still_checking = lambda page: True
            calls.clear()
            with self.assertRaises(browser.Blocked):   # never completed: gives up after the wait
                browser.goto_past_check(Page(), "https://payhip.com/Shop/b-account", 0.01)
            calls.clear()
            with self.assertRaises(browser.Blocked):   # invisible browser: nobody to complete it, so no waiting
                browser.goto_past_check(Page(), "https://payhip.com/Shop/b-account", 0)
        finally:
            browser.goto, browser.still_checking = saved


    def test_a_window_closed_on_the_check_says_so(self):
        """A support report: Payhip's Cloudflare check showed, its window was closed while Hoard waited for it, and
        Payhip's row said only "Couldn't read the library: wait_for_timeout: Target page, context or browser has been
        closed". Now it's a check that didn't let Hoard in, and the row says what to do."""
        from unittest import mock
        from hoard import browser, jobs
        from hoard.stores import health

        class TargetClosedError(Exception):
            pass

        class Page:
            url, closed = "https://payhip.com/Shop/b-account", False

            def wait_for_timeout(self, ms):
                Page.closed = True
                raise TargetClosedError("Page.wait_for_timeout: Target page, context or browser has been closed")

            def is_closed(self):
                return Page.closed

        def goto(page, url):
            raise browser.Blocked("bot check")
        with mock.patch.object(browser, "goto", goto), mock.patch.object(browser, "still_checking", lambda page: True):
            with self.assertRaises(browser.CheckWindowClosed) as said:
                browser.goto_past_check(Page(), "https://payhip.com/Shop/b-account", 30)
        self.assertEqual(health.classify(said.exception), "blocked")
        message = jobs.blocked_message("payhip", "Payhip", said.exception)
        for words in ("its window was closed before the check let Hoard in", "Choose Sign in on its row in Stores",
                      "Hoard reads Payhip straight away", "Browser for store sign-ins", "choose Import pages here"):
            self.assertIn(words, message)
        self.assertIn("Import saved pages in Wishlists", jobs.blocked_message("payhip", "Payhip", said.exception, wishlists=True))
        # refused for now, with no check to pass (busy, or down): no sign-in to do, only later
        busy = jobs.blocked_message("booth", "Booth", browser.Blocked("booth.pm answered HTTP 503", check=False))
        self.assertIn("Booth refused Hoard's browser for now (booth.pm answered HTTP 503). Try again later.", busy)
        self.assertNotIn("Sign in", busy)
        self.assertNotIn("Sign in", jobs.blocked_message("gumroad", "Gumroad", browser.Blocked("x", check=False)))
        self.assertEqual(health.classify(TargetClosedError("closed")), "closed", "a closed window isn't the page's layout")


    BLOCKED = ("<!DOCTYPE html><html><head><title>Attention Required! | Cloudflare</title></head><body>"
               "<div id='cf-wrapper'><div id='cf-error-details' class='cf-error-details-wrapper'>"
               "<h1 data-translate='block_headline'>Sorry, you have been blocked</h1>"
               "<h2 class='cf-subheadline'><span data-translate='unable_to_access'>You are unable to access</span> "
               "payhip.com</h2><p>This website is using a security service to protect itself from online attacks. The "
               "action you just performed triggered the security solution.</p><div class='cf-error-footer'><p>Cloudflare "
               "Ray ID: <strong class='font-semibold'>8f1a2b3c4d5e6f70</strong></p></div></div></div></body></html>")
    SIGNATURE = ("<!DOCTYPE html><html><head><title>Access denied | payhip.com used Cloudflare to restrict access</title>"
                 "</head><body><div id='cf-wrapper'><div id='cf-error-details'><h1><span class='cf-error-type'>Error"
                 "</span> <span class='cf-error-code'>1010</span></h1><h2>Access denied</h2><p>The owner of this website "
                 "(payhip.com) has banned your access based on your browser's signature.</p><p>Cloudflare Ray ID: "
                 "<strong>8f1a2b3c4d5e6f71</strong></p></div></div></body></html>")
    CHALLENGE = ("<!DOCTYPE html><html><head><title>Just a moment...</title></head><body><div id='cf-wrapper'>"
                 "<div id='challenge-stage'></div><iframe src='https://challenges.cloudflare.com/cdn-cgi/challenge-"
                 "platform/x'></iframe></div></body></html>")

    def test_blocked_outright_is_no_check_to_wait_for(self):
        """Beta 4: Payhip showed Cloudflare's "Sorry, you have been blocked" in Hoard's window. Hoard took it for a check
        (its title, and #cf-wrapper), waited three minutes for one that wasn't there, and once the tester closed the
        window said to pass the check. A block page is now said to be one at once, with Cloudflare's error number and
        Ray ID, and a real check is still waited for."""
        from tests.installed import require
        require(self, "playwright")
        from playwright.sync_api import sync_playwright
        from hoard import browser, jobs
        from hoard.stores import health
        with sync_playwright() as pw:
            try:
                chromium = pw.chromium.launch()
            except Exception as e:   # (Playwright without its browser)
                self.skipTest(f"no Chromium: {e}")
            page = chromium.new_page()
            served = {}
            page.route("https://payhip.com/**", lambda route: route.fulfill(status=403, content_type="text/html",
                                                                              body=served["html"]))
            served["html"] = self.BLOCKED
            started = time.monotonic()
            with self.assertRaises(browser.StoreBlocked) as said:
                browser.goto_past_check(page, "https://payhip.com/Shop/b-account", 180)
            self.assertLess(time.monotonic() - started, 20, "no waiting for a check that isn't there")
            self.assertEqual((said.exception.code, said.exception.ray, said.exception.check), ("", "8f1a2b3c4d5e6f70", False))
            self.assertFalse(browser.still_checking(page))
            self.assertEqual(health.classify(said.exception), "blocked")
            message = jobs.blocked_message("payhip", "Payhip", said.exception)
            self.assertIn("Payhip's website blocked Hoard's browser (Cloudflare, Ray ID 8f1a2b3c4d5e6f70). There's no "
                          "check to pass", message)
            self.assertIn("choose Import pages here", message)
            for wrong in ("pass the check", "Choose Sign in"):
                self.assertNotIn(wrong, message)
            self.assertIn("Import saved pages in Wishlists", jobs.blocked_message("payhip", "Payhip", said.exception, wishlists=True))

            served["html"] = self.SIGNATURE   # (a ban on the browser's signature: its error number too)
            with self.assertRaises(browser.StoreBlocked) as said:
                browser.goto(page, "https://payhip.com/Shop/b-account")
            self.assertEqual((said.exception.code, said.exception.ray), ("1010", "8f1a2b3c4d5e6f71"))
            self.assertIn("(Cloudflare error 1010, Ray ID 8f1a2b3c4d5e6f71)", jobs.blocked_message("payhip", "Payhip", said.exception))

            # a check that ends on the block page (Cloudflare reloads it to that): not let in, rather than read as
            # the shop's page (it came out empty, and that shop's products left the list)
            served["html"] = self.CHALLENGE.replace("</body>", "<script>setTimeout(() => location.reload(), 1200)</script></body>")
            page.route("https://payhip.com/**", lambda route: route.fulfill(status=403, content_type="text/html", body=served["html"]))
            page.once("load", lambda: served.update(html=self.BLOCKED))
            started = time.monotonic()
            with self.assertRaises(browser.StoreBlocked):
                browser.goto_past_check(page, "https://payhip.com/Shop/b-account", 60)
            self.assertLess(time.monotonic() - started, 20)

            served["html"] = self.CHALLENGE   # a check you can pass: still one, and waited for
            with self.assertRaises(browser.Blocked) as said:
                browser.goto(page, "https://payhip.com/Shop/b-account")
            self.assertNotIsInstance(said.exception, browser.StoreBlocked)
            self.assertTrue(said.exception.check)
            self.assertTrue(browser.still_checking(page))
            chromium.close()

    def test_a_check_or_only_refused(self):
        """A store's answer of HTTP 503 or 429 with no check on its page is the store refusing for now (busy, or down),
        not a check to pass: its row says try again later, not sign in."""
        from hoard import browser

        def page_of(status, title, challenge=0):
            """A stand-in for a browser page that answered status, with that title, and a challenge on it or not."""
            class Response:
                pass
            r = Response()
            r.status = status

            class Locator:
                def count(self):
                    return challenge

            class Page:
                main_frame = None

                def on(self, *a):
                    pass

                def remove_listener(self, *a):
                    pass

                def goto(self, url, **k):
                    return r

                def title(self):
                    return title

                def locator(self, selector):
                    return Locator()
            return Page()
        for status, title, challenge, check in ((503, "Booth", 0, False), (429, "Gumroad", 0, False),
                                                (403, "Attention Required! | Cloudflare", 0, True),
                                                (403, "Payhip", 1, True), (200, "Just a moment...", 0, True)):
            with self.subTest(status=status, title=title):
                with self.assertRaises(browser.Blocked) as said:
                    browser.goto(page_of(status, title, challenge), "https://booth.pm/en/items/1")
                self.assertEqual(said.exception.check, check)


class ComingFrom1x(IsolatedTestCase):
    """Bringing over a 1.x library list and downloads folder, without overwriting anything."""

    def test_migrate(self):
        from hoard import setup
        old = Path(tempfile.mkdtemp())
        (old / "Hoard").mkdir()
        (old / "HoardDownloader" / "downloads").mkdir(parents=True)
        (old / "HoardDownloader" / "asset_dl.py").write_text("# 1.x")
        (old / "HoardDownloader" / "config.json").write_text(json.dumps({"root": "downloads", "booth": {"enabled": False}}))
        (old / "Hoard" / "library.json").write_text(json.dumps({"items": [
            {"store": "booth", "id": "1", "name": "Rusk", "url": "https://booth.pm/ja/items/1"}], "stores": {}}))
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        config_file = Path(tempfile.mkdtemp()) / "config.json"
        cfg = config.load_config(config_file)
        said = setup.migrate_from(cfg, old / "Hoard", config_file, lib)
        self.assertIn("1 item)", said)
        self.assertEqual([i["name"] for i in lib.data["items"]], ["Rusk"])
        moved = config.load_config(config_file)
        self.assertEqual(Path(moved["root"]), (old / "HoardDownloader" / "downloads").resolve())
        self.assertFalse(moved["booth"]["enabled"])
        self.assertIn("already has a library list", setup.migrate_from(cfg, old, config_file, lib), "nothing is overwritten")
        self.assertIn("no folder", setup.migrate_from(cfg, old / "missing", config_file, lib))


class DeletedSignIns(IsolatedTestCase):
    """Issue #31: a store's sign-in folder deleted while Hoard was closed counts as signing out of it: its list
    goes, as with Sign out, and the downloaded files stay. Imported lists, itch.io's (an API key) and sign-ins an
    older version kept in one shared profile are left alone."""

    def setUp(self):
        from unittest import mock
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cfg = {**config.load_config(), "root": str(self.tmp / "downloads")}
        self.signins = self.tmp / "sign-ins"
        for patch in (mock.patch.object(jobs, "signins_root", lambda cfg: self.signins),
                      mock.patch.object(jobs, "profile_dir", lambda cfg, store: self.signins / store),
                      mock.patch.object(jobs, "old_signins_waiting", lambda cfg: self.waiting)):
            patch.start()
            self.addCleanup(patch.stop)
        self.waiting = False
        self.lib = library.Library(self.tmp / "library.json")
        self.lib.replace_store("gumroad", [library.item("gumroad", "1", name="Suit")])
        self.lib.replace_store("jinxxy", [library.item("jinxxy", "2", name="Hat")])
        self.lib.merge_store("booth", [library.item("booth", "3", name="Imported")])
        self.lib.replace_store("itch", [library.item("itch", "4", name="Tool")])
        (self.signins / "jinxxy").mkdir(parents=True)   # still signed in to Jinxxy

    def names(self):
        return sorted(i["name"] for i in library.Library(self.lib.path).data["items"])

    def test_a_deleted_sign_in_is_a_sign_out(self):
        self.assertEqual(jobs.forget_deleted_signins(self.cfg, self.lib), ["gumroad"])
        self.assertEqual(self.names(), ["Hat", "Imported", "Tool"])
        note = self.lib.data["stores"]["gumroad"]
        self.assertEqual(note["count"], 0)
        self.assertIn("sign-in for Gumroad was deleted", note["error"])
        self.assertIn("1 items", note["error"])
        self.assertEqual(jobs.forget_deleted_signins(self.cfg, self.lib), [], "once")

    def test_every_sign_in_deleted(self):
        """Every sign-in folder gone: each store's list goes, but never Jinxxy's, which Hoard no longer reaches
        (5.2.1 deletes its sign-in itself, and what you have from it stays)."""
        shutil.rmtree(self.signins)
        self.assertEqual(sorted(jobs.forget_deleted_signins(self.cfg, self.lib)), ["gumroad"])
        self.assertEqual(self.names(), ["Hat", "Imported", "Tool"])

    def test_sign_ins_on_a_drive_thats_not_plugged_in(self):
        """Sign-ins kept elsewhere (advanced_signin_location) with that whole folder missing: the drive may just be
        unplugged, so nothing is removed. A store's own folder missing there still counts as signing out."""
        cfg = {**self.cfg, "advanced_signin_location": True, "profile_dir": str(self.signins)}
        shutil.rmtree(self.signins)
        self.assertEqual(jobs.forget_deleted_signins(cfg, self.lib), [])
        self.assertEqual(self.names(), ["Hat", "Imported", "Suit", "Tool"])
        (self.signins / "jinxxy").mkdir(parents=True)   # plugged in again: Gumroad's sign-in isn't on it
        self.assertEqual(jobs.forget_deleted_signins(cfg, self.lib), ["gumroad"])

    def test_what_counts_as_old_sign_ins(self):
        from unittest import mock
        from hoard import browser
        root = self.tmp / "real" / "sign-ins"
        with mock.patch.object(browser, "signins_root", lambda cfg: root), \
                mock.patch.object(browser, "LEGACY_PROFILE", self.tmp / "none" / ".browser-profile"):
            self.assertFalse(browser.old_signins_waiting(self.cfg), "no sign-ins at all")
            (root / "gumroad").mkdir(parents=True)
            self.assertFalse(browser.old_signins_waiting(self.cfg), "one folder per store: nothing to split")
            (root / "Local State").write_text("{}")
            self.assertTrue(browser.old_signins_waiting(self.cfg), "1.2 to 1.5: one shared profile")
            storage.remove(root / "Local State")
            (root.parent / "sign-ins.old").mkdir()
            self.assertTrue(browser.old_signins_waiting(self.cfg), "a move that stopped part-way")

    def test_old_shared_sign_ins_still_to_split(self):
        self.waiting = True
        self.assertEqual(jobs.forget_deleted_signins(self.cfg, self.lib), [])
        self.assertEqual(self.names(), ["Hat", "Imported", "Suit", "Tool"])


class SetupAssistant(IsolatedTestCase):
    """What the onboarding assistant relies on."""

    def test_links_from_emails(self):
        job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        self.assertIn("Start signing in", job.open_link("https://accounts.booth.pm/confirm"))
        job.state.update(running=True, task="login", store="booth")
        self.assertIn("isn't on Booth's own site", job.open_link("https://booth.pm.login-check.example/"))
        self.assertIn("isn't on Booth's own site", job.open_link("http://accounts.booth.pm/confirm"))
        self.assertIn("isn't on Booth's own site", job.open_link("https://app.gumroad.com/confirm"))
        self.assertIsNone(job.open_link("https://accounts.booth.pm/users/confirmation?token=x"))
        self.assertEqual(job.pending_link, "https://accounts.booth.pm/users/confirmation?token=x")

    def test_signing_in_starts_the_chosen_browser_and_names_it(self):
        """Issue #20: the browser chosen in Settings is the one a sign-in starts. The job says which one, and says
        when Hoard's own stands in for a chosen browser that isn't installed."""
        import contextlib
        import io
        from unittest import mock
        started = []

        class Window:
            pages = []

            def close(self):
                pass

        def launch(p, cfg, headless, store):
            from hoard.browser import use_channel
            started.append(use_channel(cfg))
            return Window()

        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        for installed, choice, used, name in (({"chrome", "msedge"}, "chrome", "chrome", "Google Chrome"),
                                              ({"chrome", "msedge"}, "msedge", "msedge", "Microsoft Edge"),
                                              ({"msedge"}, "chrome", "chromium", "Hoard's own browser")):
            with self.subTest(choice=choice, installed=sorted(installed)):
                if used == "chromium":   # (installing Hoard's own browser is Playwright's)
                    require(self, "playwright")
                job = jobs.Jobs({**config.load_config(), "browser_channel": choice, "automated_sign_in": True}, lib)
                said, out = [], io.StringIO()
                with mock.patch("hoard.browser.channel_installed", lambda channel, cfg=None: channel in installed), \
                        mock.patch.object(jobs, "reachable", lambda store: True), \
                        mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                        mock.patch.object(jobs, "launch", launch), \
                        mock.patch.object(jobs, "open_sign_in_pages", lambda ctx, cfg, store: None), \
                        mock.patch.object(jobs, "check_saved_signin", lambda cfg, store: None), \
                        mock.patch.object(job, "_refresh", lambda stores: None), \
                        mock.patch.object(job, "_set", lambda **kw: said.append(kw.get("message", ""))), \
                        contextlib.redirect_stdout(out):
                    job._login_then_refresh(["gumroad"])
                self.assertEqual(started[-1], used)
                self.assertIn(f"in the {name} window", " ".join(said))
                self.assertIn(f"Signing in to Gumroad with {name}", out.getvalue())
                self.assertEqual("isn't installed" in out.getvalue(), used != choice)

    def plain_sign_in(self, store="gumroad", cfg_extra=None, after_exit_in_use=0, link=None, installed=True, installs=None,
                      forced=False, refresh=True):
        """Sign in with the browser's own window (issue #21), against a stand-in for starting programs. Returns what
        was started, the messages, and whether the store was refreshed."""
        import contextlib
        import io
        import types
        from unittest import mock
        from hoard import browser
        tmp = Path(tempfile.mkdtemp())
        program = tmp / "chromium"
        program.write_text("")
        cfg = {**config.load_config(), "browser_channel": "chromium", "allow_unprotected_signins": True,
               **(cfg_extra or {})}
        started, said, refreshed = [], [], []
        state = {"polls": 0, "in_use": after_exit_in_use}

        class Proc:
            def poll(self):
                state["polls"] += 1
                if state["polls"] == 2 and link:
                    job.pending_link = link   # pasted while the window is open
                return None if state["polls"] < 4 else 0

        def popen(args, **kw):
            started.append(args)
            return Proc()

        def in_use(profile):
            if state["in_use"] > 0:
                state["in_use"] -= 1
                return True
            return False

        p = types.SimpleNamespace(chromium=types.SimpleNamespace(executable_path=str(program)))
        lib = library.Library(tmp / "library.json")
        job = jobs.Jobs(cfg, lib)
        job._forced = forced
        with mock.patch.object(jobs, "reachable", lambda store: True), \
                mock.patch.object(jobs, "_playwright", lambda: (lambda: contextlib.nullcontext(p))), \
                mock.patch.object(jobs, "SignInWindow", lambda *a, **k: browser.SignInWindow(*a, popen=popen, **k)), \
                mock.patch.object(browser, "_profile_in_use", in_use), \
                mock.patch.object(browser, "profile_dir", lambda cfg, store: tmp / "sign-ins" / store), \
                mock.patch.object(browser, "_migrate_old_signins", lambda p, cfg: None), \
                mock.patch.object(jobs, "check_saved_signin", lambda cfg, store: None), \
                mock.patch.object(jobs, "own_browser_installed", lambda: installed), \
                mock.patch.object(job, "_install_browser", installs or (lambda stores: None)), \
                mock.patch.object(jobs.time, "sleep", lambda s: None), \
                mock.patch.object(job, "_refresh", lambda stores: refreshed.append(stores)), \
                mock.patch.object(job, "_set", lambda **kw: said.append(kw.get("message", ""))), \
                contextlib.redirect_stdout(io.StringIO()):
            job._login_then_refresh([store], refresh=refresh)
        return started, said, refreshed, tmp / "sign-ins" / store, str(program)

    def test_a_sign_in_from_setup_reads_the_store_at_finish(self):
        """Issue #373: a sign-in from the setup assistant doesn't read the store once its window closes (that held
        setup up until the whole store was read); Finish reads every store. From Stores, it's read straight after."""
        _, said, refreshed, _, _ = self.plain_sign_in(refresh=False)
        self.assertEqual(refreshed, [])
        self.assertIn("Signed in to Gumroad. Hoard reads it when setup is finished.", said)
        self.assertEqual(self.plain_sign_in()[2], [["gumroad"]])

    def test_signing_in_in_the_browsers_own_window(self):
        """Issue #21: Google, Discord and X refuse to sign in from a browser another program drives. So a sign-in
        opens the browser as itself, on the store's own profile (so its sign-in is saved where Hoard reads it, with
        the same protection), and nothing else: no automation, no remote control."""
        from hoard.browser import ProfileLock
        started, said, refreshed, profile, program = self.plain_sign_in()
        first = started[0]
        self.assertEqual(first[0], program, "the chosen browser's own program")
        self.assertIn(f"--user-data-dir={profile}", first, "the store's own profile")
        self.assertIn(library.STORES["gumroad"]["login"], first, "at the store's sign-in page")
        for flag in first:
            self.assertFalse(re.search(r"automation|remote-debugging|headless|webdriver", flag), flag)
        if sys.platform.startswith("linux"):   # (Windows and macOS always use their own keyring)
            self.assertIn("--password-store=basic", first, "the same protection Hoard's own window uses (here, as chosen)")
        self.assertTrue(any("Sign in to Gumroad in the" in m for m in said))
        self.assertEqual(refreshed, [["gumroad"]], "then the store is read, as before")
        lock = ProfileLock(profile)
        lock.acquire()   # (raises ProfileBusy if the sign-in was never let go)
        lock.release()

    def test_hoards_browser_is_installed_on_the_way(self):
        """A tester's report: signing in with Hoard's own browser before it was downloaded failed twice ("Open
        Settings, choose Set up Hoard again"). Now the sign-in downloads it first, then carries on."""
        installed = []
        started, said, refreshed, profile, program = self.plain_sign_in(
            installed=False, installs=lambda stores: installed.append(stores))
        self.assertEqual(installed, [["gumroad"]])
        self.assertTrue(started, "then the sign-in window opens")
        self.assertEqual(refreshed, [["gumroad"]])
        installed.clear()
        self.plain_sign_in(installs=lambda stores: installed.append(stores))
        self.assertEqual(installed, [], "not when it's there already")

    @unittest.skipIf(os.name == "nt", "the SingletonLock is how macOS and Linux name the browser")
    def test_force_stop_ends_the_browser_holding_the_sign_in(self):
        """Force stop of a sign-in: the browser holding the store's profile is ended, even when the program Hoard
        started handed the window to it and ended (so ending that program alone closed nothing)."""
        import socket
        import subprocess
        from hoard import browser
        profile = Path(tempfile.mkdtemp())
        # (started on the profile, as the browser is: a process the lock names that wasn't is never ended for it)
        held = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", f"--user-data-dir={profile}"])
        self.addCleanup(held.kill)
        os.symlink(f"{socket.gethostname()}-{held.pid}", profile / "SingletonLock")
        self.assertTrue(browser._profile_in_use(profile))
        # (Popen returns as the process begins, a moment before its command line can be read on a busy computer; a
        # browser whose window is open has been running far longer)
        deadline = time.monotonic() + 10
        while not browser._started_on(held.pid, profile) and time.monotonic() < deadline:
            time.sleep(0.01)
        browser.end_profile_browser(profile)
        self.assertIsNotNone(held.wait(10), "ended")
        browser.end_profile_browser(Path(tempfile.mkdtemp()))   # nothing on it: nothing to do

    def test_force_stop_as_the_sign_in_opens(self):
        """Force stop that comes while the sign-in window is still opening: it's closed, nothing is read."""
        from unittest import mock
        from hoard import browser
        ended = []
        with mock.patch.object(browser.SignInWindow, "end", lambda self: ended.append(True)):
            def installs(stores):   # (stands in for the moment between the button and the window)
                pass
            started, said, refreshed, profile, program = self.plain_sign_in(installs=installs, forced=True)
        self.assertEqual(ended, [True])
        self.assertEqual(refreshed, [], "nothing is read after a Force stop")

    def test_payhip_without_shops_says_what_next_rather_than_failing(self):
        """A tester's report, "Payhip wouldn't login": the sign-in worked, but reading Payhip straight after, with no
        shops added, failed with "add your shops", so it looked like the sign-in had failed."""
        started, said, refreshed, profile, program = self.plain_sign_in(
            "payhip", {"payhip": {**config.load_config()["payhip"], "shops": []}})
        self.assertEqual(refreshed, [], "nothing to read yet")
        self.assertIn(library.PAYHIP_SIGNED_IN_NO_SHOPS, said)
        self.assertTrue(library.PAYHIP_SIGNED_IN_NO_SHOPS.startswith("Signed in to Payhip."))

    def test_waiting_while_the_browser_still_has_the_profile(self):
        """The program Hoard started can end while the window stays open: another window already had the profile and
        took over, or (on a Mac) the window closed but the browser didn't quit. Hoard waits for the profile itself."""
        started, said, refreshed, profile, program = self.plain_sign_in(after_exit_in_use=3)
        self.assertEqual(refreshed, [["gumroad"]])

    def test_a_link_from_an_email_opens_in_the_sign_in_window(self):
        link = "https://app.gumroad.com/confirm?token=x"
        started, said, refreshed, profile, program = self.plain_sign_in(link=link)
        self.assertEqual(len(started), 2)
        self.assertEqual(started[1][-1], link)
        self.assertIn(f"--user-data-dir={profile}", started[1], "the same profile, so the open window takes it")
        self.assertTrue(any("Opened the link from your email" in m for m in said))

    def test_payhip_opens_every_shop(self):
        shops = ["https://shop-one.store", "https://payhip.com/ShopTwo"]
        started, said, refreshed, profile, program = self.plain_sign_in(
            "payhip", {"payhip": {**config.load_config()["payhip"], "shops": shops}})
        self.assertEqual(started[0][-3:], ["https://payhip.com/auth/login", *[s + "/b-account" for s in shops]],
                         "payhip.com's own sign-in first: a shop on its own address asks payhip.com if you're signed in")
        self.assertTrue(any("payhip.com first, then one tab per shop" in m for m in said))

    def test_without_chromiums_own_sandbox_only_where_it_cant_start(self):
        """Hoard's window always runs without Chromium's own sandbox (Playwright's default). A plain window keeps it,
        except on Linux where it can't start: in the Flatpak, as root, or for Playwright's Chromium on a system that
        stops programs without an AppArmor profile using it (Ubuntu 23.10 and later)."""
        from unittest import mock
        from hoard import browser
        restricted = {"on": False}
        real_read = Path.read_text

        def read_text(self, *a, **k):
            if self.as_posix() == "/proc/sys/kernel/apparmor_restrict_unprivileged_userns":   # (on Windows too)
                return "1\n" if restricted["on"] else "0\n"
            return real_read(self, *a, **k)
        with mock.patch.object(browser.sys, "platform", "linux"), mock.patch.object(Path, "read_text", read_text), \
                mock.patch("hoard.paths.in_flatpak", lambda: False), mock.patch.object(browser.os, "geteuid", lambda: 1000, create=True):
            self.assertFalse(browser._without_sandbox("chromium"))
            restricted["on"] = True
            self.assertTrue(browser._without_sandbox("chromium"))
            self.assertFalse(browser._without_sandbox("chrome"), "an installed browser brings its own profile")
            with mock.patch.object(browser.os, "geteuid", lambda: 0, create=True):
                self.assertTrue(browser._without_sandbox("chrome"), "as root")
            with mock.patch("hoard.paths.in_flatpak", lambda: True):
                self.assertTrue(browser._without_sandbox("chrome"), "in the Flatpak")
        for other in ("win32", "darwin"):
            with mock.patch.object(browser.sys, "platform", other):
                self.assertFalse(browser._without_sandbox("chromium"), other)

    def test_on_windows_the_sandbox_may_read_hoards_browser(self):
        """Chromium's own log on Windows: "Sandbox cannot access executable" (Playwright's Chromium, downloaded into
        AppData, doesn't let the sandbox's groups read it), and its network service died: nothing loaded. A plain
        window of Hoard's own browser first lets them read its folder, as an installer does; if that fails, it
        starts without the sandbox rather than not work."""
        from unittest import mock
        from hoard import browser
        ran = []

        def icacls(ok):
            def run(args, **kw):
                ran.append(args)
                return mock.Mock(returncode=0 if ok else 5)
            return run
        program = str(Path(tempfile.mkdtemp()) / "chrome-win64" / "chrome.exe")
        with mock.patch.object(browser.os, "name", "nt"), mock.patch.object(browser.subprocess, "run", icacls(True)):
            self.assertTrue(browser._let_sandbox_read(program))
        self.assertEqual([a[0] for a in ran], ["icacls", "icacls"])
        self.assertEqual({a[1] for a in ran}, {os.path.dirname(program)}, "the browser's own folder, nothing else")
        self.assertEqual(sorted(a[3] for a in ran), ["*S-1-15-2-1:(OI)(CI)(RX)", "*S-1-15-2-2:(OI)(CI)(RX)"],
                         "read and run only, for the sandbox's two groups")
        with mock.patch.object(browser.os, "name", "nt"), mock.patch.object(browser.subprocess, "run", icacls(False)):
            self.assertFalse(browser._let_sandbox_read(program))
        with mock.patch.object(browser.os, "name", "posix"):
            self.assertTrue(browser._let_sandbox_read(program), "nothing to do elsewhere")

    def test_a_profile_in_use(self):
        """How Hoard tells the browser still has a profile open: Chromium's own lock in it."""
        import os as _os
        from hoard import browser
        d = Path(tempfile.mkdtemp())
        self.assertFalse(browser._profile_in_use(d))
        if _os.name == "nt":
            (d / "lockfile").write_text("")
            self.assertFalse(browser._profile_in_use(d), "left behind by a browser that has ended")
        else:
            _os.symlink("host-1234", d / "SingletonLock")
            self.assertTrue(browser._profile_in_use(d))

    def test_a_chosen_browser_thats_missing(self):
        """Settings named Edge or Chrome, which isn't installed: setup offers Hoard's own browser, and once it's
        installed that's the one used and shown as ready (it kept saying the chosen one "isn't installed")."""
        from unittest import mock
        from hoard import browser, setup
        cfg = {**config.load_config(), "browser_channel": "chrome"}
        with mock.patch.object(browser, "channel_installed", lambda channel, cfg=None: False), \
                mock.patch.object(setup, "channel_installed", lambda channel, cfg=None: False):
            self.assertEqual(browser.use_channel(cfg), "chromium")
            with mock.patch.object(setup, "own_browser_installed", lambda: False):
                st = setup.browser_status(cfg)
                self.assertEqual((st["ready"], st["can_install"]), (False, True))
                self.assertIn("Google Chrome isn't installed", st["note"])
            with mock.patch.object(setup, "own_browser_installed", lambda: True):
                st = setup.browser_status(cfg)
                self.assertEqual((st["ready"], st["name"]), (True, "Hoard's own browser"))
        with mock.patch.object(browser, "channel_installed", lambda channel, cfg=None: channel != "custom"), \
                mock.patch.object(setup, "channel_installed", lambda channel, cfg=None: channel != "custom"):
            self.assertEqual(browser.use_channel(cfg), "chrome", "installed: the one you chose")
            self.assertEqual(setup.browser_status(cfg)["name"], "Google Chrome")

    def test_one_browser_folder(self):
        """Installing and launching use the same folder, one outside Hoard's program folder: packaged as an app,
        Playwright looked in the program folder when launching, so an installed browser was never found."""
        from unittest import mock
        from hoard import browser
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("PLAYWRIGHT_BROWSERS_PATH", None)
            browser.use_browsers_folder()
            self.assertEqual(os.environ["PLAYWRIGHT_BROWSERS_PATH"], str(browser.browsers_folder()))
            self.assertEqual(browser.browsers_folder().name, "ms-playwright")
            os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/somewhere/you/chose"
            browser.use_browsers_folder()
            self.assertEqual(os.environ["PLAYWRIGHT_BROWSERS_PATH"], "/somewhere/you/chose", "yours is kept")

    def test_missing_browser_is_explained(self):
        from hoard import setup
        self.assertIn("Set up Hoard", setup.browser_problem(RuntimeError(
            "BrowserType.launch: Executable doesn't exist at /x/chrome\nPlease run: playwright install")))
        self.assertIn("isn't installed", setup.browser_problem(RuntimeError('Chromium distribution "msedge" is not found at /x')))
        self.assertIsNone(setup.browser_problem(RuntimeError("net::ERR_TIMED_OUT")))

    def test_status(self):
        from unittest import mock
        from hoard import browser, setup
        cfg = {**config.load_config(), "profile_dir": tempfile.mkdtemp()}
        signins = Path(tempfile.mkdtemp()) / "sign-ins"   # its own, not one another test signed in to
        patch = mock.patch.object(browser, "signins_root", lambda cfg: signins)
        patch.start()
        self.addCleanup(patch.stop)
        st = setup.setup_status(cfg)
        self.assertEqual(set(st), {"done", "browser", "stores", "payhip_shops", "root", "default_root"})
        self.assertFalse(st["stores"]["booth"]["signed_in"])
        db = browser.profile_dir(cfg, "booth") / "Default" / "Network" / "Cookies"
        db.parent.mkdir(parents=True)
        import sqlite3
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE cookies (host_key TEXT, encrypted_value BLOB, value TEXT)")
        con.execute("INSERT INTO cookies VALUES ('.booth.pm', x'7631', '')")
        con.commit(); con.close()
        self.assertTrue(setup.signed_in(cfg, "booth"))

    def test_status_while_a_browser_has_the_sign_in_open(self):
        """Issue #34: on Windows, a browser keeps its cookie database to itself while it's open (signing in, or
        reading the store), so copying it fails with PermissionError. That took /api/setup down with it every
        second of a sign-in. Now the last answer stands until the browser closes."""
        from unittest import mock
        from hoard import browser, setup
        cfg = {**config.load_config(), "advanced_signin_location": True, "profile_dir": tempfile.mkdtemp()}
        db = browser.profile_dir(cfg, "gumroad") / "Default" / "Network" / "Cookies"
        db.parent.mkdir(parents=True)
        import sqlite3
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE cookies (host_key TEXT, encrypted_value BLOB, value TEXT)")
        con.execute("INSERT INTO cookies VALUES ('.gumroad.com', x'7631', '')")
        con.commit(); con.close()
        setup._last_signed_in.pop("gumroad", None)
        denied = PermissionError(13, "Permission denied", str(db))
        with mock.patch.object(browser.shutil, "copyfile", side_effect=denied):
            with self.assertRaises(browser.CookiesInUse):
                browser._cookie_hosts(browser.profile_dir(cfg, "gumroad"))
            self.assertFalse(setup.signed_in(cfg, "gumroad"), "no answer yet: not signed in")
            st = setup.setup_status(cfg)   # no exception: the assistant gets its answer
            self.assertFalse(st["stores"]["gumroad"]["signed_in"])
        self.assertTrue(setup.signed_in(cfg, "gumroad"))
        with mock.patch.object(browser.shutil, "copyfile", side_effect=denied):
            self.assertTrue(setup.signed_in(cfg, "gumroad"), "the last answer stands while the browser is open")

    def test_endpoints(self):
        srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            def call(method, path, body=None):
                c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
                c.request(method, path, body=json.dumps(body) if body is not None else None,
                          headers={**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: srv.key})
                r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
                return r.status, data
            status, st = call("GET", "/api/setup")
            self.assertEqual(status, 200)
            self.assertIn("browser", st)
            self.assertEqual(call("POST", "/api/signin-link", {"url": "https://accounts.booth.pm/x"})[0], 400)
            self.assertEqual(call("POST", "/api/setup/migrate", {"folder": "relative/folder"})[0], 400)
            self.assertEqual(call("POST", "/api/setup/done", {"done": True})[0], 200)
            self.assertTrue(srv.cfg["setup_done"])
        finally:
            srv.shutdown()
            srv.server_close()


class _ItchStandIn:
    """A stand-in api.itch.io and file host, on this computer. It records the Authorization header of every request."""

    KEY = "GoodKey1234567890abcdef"
    DATA = {5550001: b"PAW" * 1000}
    seen: list = []
    uploads: list = []
    fail_next = 0

    @classmethod
    def start(cls):
        import hashlib
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from urllib.parse import parse_qs, urlparse
        stand_in = cls

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send(self, status, body=b"", ctype="application/json", headers=None):
                self.send_response(status)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                for k, v in (headers or {}).items():   # a Location made from the request: checked like Hoard's own
                    self.send_header(header_safe(k), header_safe(v))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                u = urlparse(self.path)
                stand_in.seen.append((self.server.server_port, u.path, self.headers.get("Authorization")))
                if self.server is stand_in.files:
                    if stand_in.fail_next:   # a file host having a bad moment (issue #19)
                        stand_in.fail_next -= 1
                        return self.send(503, b"busy", "text/plain")
                    data = stand_in.DATA.get(int(u.path.rsplit("/", 1)[-1]), b"")
                    return self.send(200, data, "application/octet-stream")
                if self.headers.get("Authorization") != f"Bearer {stand_in.KEY}":
                    return self.send(403, json.dumps({"errors": ["invalid key"]}).encode())
                q = parse_qs(u.query)
                if u.path == "/profile":
                    body = {"user": {"username": "buyer", "display_name": "Buyer"}}
                elif u.path == "/profile/owned-keys":
                    body = {"page": 1, "per_page": 50, "owned_keys": [] if q.get("page") != ["1"] else [
                        {"id": 77, "game_id": 1001, "game": {"id": 1001, "title": "Paw Suit", "url": "https://kitsu.itch.io/paw-suit",
                                                            "cover_url": "https://img.itch.zone/paw.png",
                                                            "user": {"display_name": "Kitsu Studio", "url": "https://kitsu.itch.io"}}}]}
                elif u.path == "/games/1001/uploads" and q.get("download_key_id") == ["77"]:
                    body = {"uploads": [dict(x, md5_hash=hashlib.md5(stand_in.DATA.get(x["id"], b"")).hexdigest()
                                             if x["id"] in stand_in.DATA else None) for x in stand_in.uploads]}
                elif u.path.startswith("/uploads/") and u.path.endswith("/download") and q.get("uuid"):
                    upload = u.path.split("/")[2]
                    return self.send(302, headers={"Location": f"http://localhost:{stand_in.files.server_port}/f/{upload}"})
                else:
                    return self.send(404, b"{}")
                self.send(200, json.dumps(body).encode())

        cls.api, cls.files = ThreadingHTTPServer(("127.0.0.1", 0), Handler), ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        for srv in (cls.api, cls.files):
            threading.Thread(target=srv.serve_forever, daemon=True).start()

    @classmethod
    def stop(cls):
        for srv in (cls.api, cls.files):
            srv.shutdown()
            srv.server_close()

    @classmethod
    def use(cls, test):
        """Point Hoard's itch.io code at the stand-ins for one test, with the key kept."""
        from unittest import mock
        from hoard import egress, itch, vault
        cls.seen.clear()
        cls.uploads = [{"id": 5550001, "filename": "PawSuit_v1.2.unitypackage", "size": 3000, "storage": "hosted", "traits": []},
                       {"id": 5550002, "filename": "PawSuit-Demo-Windows.zip", "size": 9, "storage": "hosted", "traits": ["p_windows"]},
                       {"id": 5550003, "filename": "Textures", "storage": "external"}]
        api = f"http://127.0.0.1:{cls.api.server_port}"
        egress._TEST_ORIGINS.update({api, f"http://localhost:{cls.files.server_port}"})
        test.addCleanup(egress._TEST_ORIGINS.clear)
        patcher = mock.patch.object(itch, "API", api)
        patcher.start()
        test.addCleanup(patcher.stop)
        cfg = {**config.load_config(), "request_delay": 0, "allow_unprotected_signins": True}
        vault.save_key(cfg, "itch", cls.KEY)
        test.addCleanup(lambda: vault.forget_key(cfg, "itch"))
        return cfg


class ItchKeys(IsolatedTestCase):
    """The itch.io API key: kept with the operating system's protection, never in config.json, and deleted on sign-out."""

    def test_kept_and_forgotten(self):
        from hoard import vault
        cfg = {**config.load_config(), "allow_unprotected_signins": True}
        self.assertIsNone(vault.clean_key("not a key!"))
        self.assertEqual(vault.clean_key('  "GoodKey1234567890abcdef"\n'), "GoodKey1234567890abcdef")
        vault.save_key(cfg, "itch", "GoodKey1234567890abcdef")
        self.assertEqual(vault.load_key(cfg, "itch"), "GoodKey1234567890abcdef")
        self.assertNotIn("GoodKey", json.dumps(cfg))
        if os.name == "posix":
            self.assertEqual(os.stat(paths.data_dir() / "keys" / "itch.key").st_mode & 0o777, 0o600)
        else:   # encrypted by the Windows account: the file isn't the key
            self.assertNotIn(b"GoodKey", (paths.data_dir() / "keys" / "itch.dpapi").read_bytes())
        self.assertTrue(vault.forget_key(cfg, "itch"))
        self.assertIsNone(vault.load_key(cfg, "itch"))
        self.assertFalse(vault.forget_key(cfg, "itch"))

    def test_a_connection_this_computer_refuses_says_so(self):
        """Issue #196: saving the key said "itch.io didn't answer as expected: ('Connection aborted.',
        PermissionError(13, 'Permission denied'))": Windows refusing the connection (WSAEACCES), as security software,
        a firewall rule or a VPN's block does. It says that now, and what to do."""
        from unittest import mock
        import requests
        from urllib3.exceptions import ProtocolError
        from hoard import itch, net
        refused = requests.exceptions.ConnectionError(ProtocolError("Connection aborted.", PermissionError(13, "Permission denied")))
        self.assertTrue(net.blocked_here(refused))
        self.assertTrue(net.blocked_here(OSError(10013, "An attempt was made to access a socket")))
        self.assertTrue(net.is_network_error(refused), "a store that can't be reached, not one that failed")
        # a file Hoard couldn't write (an antivirus holding library.json, say) is said as itself, not as a blocked connection
        try:
            try:
                raise PermissionError(13, "Access is denied", "library.json")
            except PermissionError as e:
                raise RuntimeError("Booth couldn't be saved") from e
        except RuntimeError as e:
            not_the_network = e
        for other in (requests.exceptions.ConnectionError(ProtocolError("Connection aborted.", ConnectionResetError(104, "reset"))),
                      ValueError("Permission denied by the store"), RuntimeError("itch.io said: no"), not_the_network,
                      PermissionError(13, "Permission denied"), PermissionError(13, "Access is denied", "C:/Hoard/library.json")):
            self.assertFalse(net.blocked_here(other), other)
            self.assertFalse(net.is_network_error(other), other)
        self.assertIn("Something on this computer stopped Hoard connecting to itch.io", library.unreachable_message("itch", error=refused))
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "allow_unprotected_signins": True}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def failing(sess):
            raise refused
        with mock.patch.object(itch, "profile", failing):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", "/api/itch-key", body=json.dumps({"key": "GoodKey1234567890abcdef"}),
                      headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse()
            said = json.loads(r.read())
            c.close()
        self.assertEqual(r.status, 502)
        self.assertIn("security software", said["error"])
        self.assertNotIn("PermissionError", said["error"])

    @unittest.skipUnless(sys.platform.startswith("linux"), "the Linux keyring rule")
    def test_no_keyring_no_key(self):
        from unittest import mock
        from hoard import browser, vault
        with mock.patch.object(vault, "linux_keyring", lambda: None):
            with self.assertRaises(browser.SigninsUnprotected):
                vault.save_key(config.load_config(), "itch", "GoodKey1234567890abcdef")
            self.assertIsNone(vault.load_key(config.load_config(), "itch"))

    def test_the_library_page_doesnt_ask_the_keyring_every_time(self):
        """The Library page asks whether there's an itch.io key, and how sign-ins are protected, on every load. That
        started secret-tool (or security on a Mac) and gdbus each time, and a locked keyring could ask to be
        unlocked again and again. The answers are remembered, and saving or forgetting the key updates them."""
        from unittest import mock
        from hoard import browser, vault
        reads = []
        with mock.patch.object(vault, "_held", {}), \
                mock.patch.object(vault, "load_key", lambda cfg, name: reads.append(name) or None):
            for _ in range(5):
                self.assertFalse(vault.has_key({}, "itch"))
            self.assertEqual(reads, ["itch"], "read once")
            vault._held["itch"] = True   # (what save_key sets)
            self.assertTrue(vault.has_key({}, "itch"))
        asked = []
        with mock.patch.object(browser.sys, "platform", "linux"), mock.patch.object(browser, "_keyring_seen", None), \
                mock.patch.object(browser, "_dbus_names", lambda: asked.append(1) or {"org.freedesktop.secrets"}):
            for _ in range(5):
                self.assertEqual(browser.linux_keyring(), "gnome-libsecret")
            self.assertEqual(len(asked), 1, "the session bus asked once")
            with mock.patch.object(browser.time, "monotonic", lambda: browser._keyring_seen[0] + 61):
                browser.linux_keyring()
            self.assertEqual(len(asked), 2, "and again after a minute")

    def test_the_keychain_gets_only_a_key(self):
        """On a Mac the key goes to the Keychain as a line of `security -i`'s commands, inside quotes: so nothing but
        a key's own characters ever reaches it (a quote could end the command and start another)."""
        import types
        from unittest import mock
        from hoard import vault
        calls = []

        def run(cmd, stdin=""):
            calls.append((cmd, stdin))
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        with mock.patch.object(vault.sys, "platform", "darwin"), mock.patch.object(vault, "_run", run):
            for bad in ('GoodKey1234567890"\ndelete-keychain', "GoodKey1234567890 abc", "short"):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    vault.save_key(config.load_config(), "itch", bad)
            self.assertEqual(calls, [], "nothing was run")
            vault.save_key(config.load_config(), "itch", "GoodKey1234567890abcdef")
        (cmd, stdin), = calls
        self.assertEqual(cmd, ["security", "-i"])
        self.assertIn('-w "GoodKey1234567890abcdef"', stdin)
        self.assertNotIn("GoodKey", " ".join(cmd), "never on a command line")

    @unittest.skipUnless(sys.platform.startswith("linux"), "the Linux keyring")
    def test_the_keyring_gets_it_on_stdin(self):
        """Through secret-tool, with the key on stdin: never on a command line, which other accounts can read."""
        from unittest import mock
        from hoard import vault
        calls = []

        def run(cmd, stdin=""):
            calls.append((cmd, stdin))
            return types.SimpleNamespace(returncode=0, stdout="GoodKey1234567890abcdef\n", stderr="")
        import types
        with mock.patch.object(vault, "linux_keyring", lambda: "gnome-libsecret"), \
                mock.patch.object(vault.shutil, "which", lambda name: "/usr/bin/" + name), mock.patch.object(vault, "_run", run):
            vault.save_key(config.load_config(), "itch", "GoodKey1234567890abcdef")
            self.assertEqual(vault.load_key(config.load_config(), "itch"), "GoodKey1234567890abcdef")
        self.assertEqual(calls[0][0][:2], ["secret-tool", "store"])
        self.assertEqual(calls[0][1], "GoodKey1234567890abcdef")
        self.assertFalse(any("GoodKey" in " ".join(cmd) for cmd, _stdin in calls))


class ItchAPI(IsolatedTestCase):
    """itch.io through its API, against a stand-in: the library, the files, and where the key goes."""

    @classmethod
    def setUpClass(cls):
        _ItchStandIn.start()

    @classmethod
    def tearDownClass(cls):
        _ItchStandIn.stop()

    def sync(self, cfg, root):
        import types
        report = downloader.Report()
        downloader.sync_itch(cfg, root, types.SimpleNamespace(headed=False, only=None, dry_run=False), report)
        return report

    def test_the_library(self):
        cfg = _ItchStandIn.use(self)
        (i,) = library.fetch_itch(None, cfg, lambda m: None)
        self.assertEqual((i["key"], i["name"], i["creator"], i["url"], i["download_url"]),
                         ("itch:1001", "Paw Suit", "Kitsu Studio", "https://kitsu.itch.io/paw-suit", None))

    def test_downloads_and_where_the_key_goes(self):
        from unittest import mock
        cfg = _ItchStandIn.use(self)
        root = Path(tempfile.mkdtemp())
        with mock.patch.object(downloader, "save_thumbnail", lambda *a, **k: None):
            report = self.sync(cfg, root)
            self.assertEqual(report.failed, [])
            folder = root / "Itch" / "Kitsu Studio" / "Paw Suit"
            self.assertEqual((folder / "PawSuit_v1.2.unitypackage").read_bytes(), b"PAW" * 1000)
            self.assertFalse((folder / "PawSuit-Demo-Windows.zip").exists(), "a game build, skipped")
            skipped = " ".join(report.skipped)
            self.assertIn("a game build for Windows", skipped)
            self.assertIn("kept on another website", skipped)
            api, files = _ItchStandIn.api.server_port, _ItchStandIn.files.server_port
            self.assertTrue(all(auth == f"Bearer {_ItchStandIn.KEY}" for port, _p, auth in _ItchStandIn.seen if port == api))
            self.assertEqual([auth for port, _p, auth in _ItchStandIn.seen if port == files], [None], "the file host never gets the key")
            _ItchStandIn.seen.clear()
            self.assertEqual(self.sync(cfg, root).new_files, [], "nothing again while itch.io shows the same file")
            _ItchStandIn.DATA[5550001] = b"PAW2" * 1000   # the creator updates it
            _ItchStandIn.uploads[0]["filename"] = "PawSuit_v1.3.unitypackage"
            try:
                report = self.sync(cfg, root)
            finally:
                _ItchStandIn.DATA[5550001] = b"PAW" * 1000
            self.assertEqual(len(report.updated), 1)
            self.assertEqual((folder / "PawSuit_v1.3.unitypackage").read_bytes(), b"PAW2" * 1000)
            cfg["itch"] = {**cfg["itch"], "skip_game_builds": False}
            _ItchStandIn.DATA[5550002] = b"DEMO"
            try:
                self.sync(cfg, root)
            finally:
                del _ItchStandIn.DATA[5550002]
            self.assertTrue((folder / "PawSuit-Demo-Windows.zip").is_file(), "game builds when you want them")
        manifest = (root / "Itch" / "_manifest.json").read_text("utf-8")
        self.assertNotIn(_ItchStandIn.KEY, manifest)
        catalog, _tags = downloader.collect_catalog(config.load_config(), root)
        self.assertEqual(downloader.validate_catalog_entry(catalog[0]), [])

    def test_checking_for_updates_and_updating(self):
        """Issue #26: a check reads itch.io without downloading anything, and lists what the creator changed on
        what you've downloaded; a file deleted here isn't an update; updating downloads just those files, and the
        list is cleared once they're saved."""
        import types
        from unittest import mock
        from hoard import tags
        from hoard.asset_updates import AssetUpdates
        cfg = _ItchStandIn.use(self)
        root = Path(tempfile.mkdtemp())
        updates = AssetUpdates(Path(tempfile.mkdtemp()) / "asset-updates.json")
        key = tags.tag_key("itch", "Paw Suit")
        folder = root / "Itch" / "Kitsu Studio" / "Paw Suit"

        def run(dry_run, keys=None):
            report = downloader.Report()
            args = types.SimpleNamespace(headed=False, only=None, dry_run=dry_run, keys=keys)
            downloader.sync_itch(cfg, root, args, report)
            report.stores_done.append("itch")
            if dry_run:
                updates.record_check(report.stores_done, keys, report.available)
            else:
                updates.after_download(report.got, report.failed, report.got_files)
            return report

        with mock.patch.object(downloader, "save_thumbnail", lambda *a, **k: None):
            self.assertEqual(run(True).available, [], "never downloaded: that's Download new, not an update")
            run(False)
            self.assertEqual(run(True).available, [], "up to date")
            self.assertEqual(updates.load()["items"], {})

            storage.remove(folder / "PawSuit_v1.2.unitypackage")   # deleted here, unchanged on itch.io
            self.assertEqual(run(True).available, [], "deleted here isn't an update")
            run(False)

            _ItchStandIn.DATA[5550001] = b"PAW2" * 1000   # the creator updates it
            _ItchStandIn.uploads[0]["filename"] = "PawSuit_v1.3.unitypackage"
            try:
                found = run(True).available
                self.assertEqual([(a["key"], a["file"], a["kind"]) for a in found],
                                 [(key, "PawSuit_v1.3.unitypackage", "changed")])
                self.assertFalse((folder / "PawSuit_v1.3.unitypackage").exists(), "a check downloads nothing")
                self.assertEqual(updates.load()["items"][key]["files"], [{"file": "PawSuit_v1.3.unitypackage", "kind": "changed"}])
                self.assertIn("itch", updates.load()["checked"])
                self.assertEqual(run(False, keys={"itch:someotherthing"}).got, set(), "only the products asked for")
                self.assertIn(key, updates.load()["items"], "still to update")
                run(False, keys={key})
                self.assertEqual((folder / "PawSuit_v1.3.unitypackage").read_bytes(), b"PAW2" * 1000)
                self.assertEqual(updates.load()["items"], {}, "updated, so off the list")
            finally:
                _ItchStandIn.DATA[5550001] = b"PAW" * 1000

    def test_a_file_that_doesnt_match_its_checksum(self):
        from unittest import mock
        cfg = _ItchStandIn.use(self)
        root = Path(tempfile.mkdtemp())
        with mock.patch.object(downloader, "save_thumbnail", lambda *a, **k: None), \
                mock.patch.object(downloader, "md5_of", lambda path: "0" * 32):
            report = self.sync(cfg, root)
        self.assertIn("didn't match itch.io's checksum", report.failed[0])
        self.assertFalse((root / "Itch" / "Kitsu Studio" / "Paw Suit" / "PawSuit_v1.2.unitypackage").exists())

    def test_an_update_that_doesnt_match_its_checksum_leaves_the_copy_you_have(self):
        from unittest import mock
        cfg = _ItchStandIn.use(self)
        root = Path(tempfile.mkdtemp())
        folder = root / "Itch" / "Kitsu Studio" / "Paw Suit"
        with mock.patch.object(downloader, "save_thumbnail", lambda *a, **k: None):
            self.sync(cfg, root)
            _ItchStandIn.DATA[5550001] = b"PAW2" * 1000   # the creator updates it, under the same name
            try:
                with mock.patch.object(downloader, "md5_of", lambda path: "0" * 32):
                    report = self.sync(cfg, root)
            finally:
                _ItchStandIn.DATA[5550001] = b"PAW" * 1000
        self.assertIn("didn't match itch.io's checksum", report.failed[0])
        self.assertEqual((folder / "PawSuit_v1.2.unitypackage").read_bytes(), b"PAW" * 1000, "the good copy is kept")
        self.assertEqual(sorted(p.name for p in folder.iterdir() if ".part" in p.name), [], "the bad download is gone")
        self.assertFalse(any("PawSuit" in p.name for p in root.rglob("*") if p.is_file() and p.parent != folder),
                         "nothing was moved into previous versions")

    def test_a_refused_key(self):
        from hoard import itch, vault
        cfg = _ItchStandIn.use(self)
        vault.save_key(cfg, "itch", "WrongKey1234567890abcdef")
        with self.assertRaises(itch.KeyRefused):
            library.fetch_itch(None, cfg, lambda m: None)
        vault.forget_key(cfg, "itch")
        with self.assertRaises(common.NotLoggedIn):
            self.sync(cfg, Path(tempfile.mkdtemp()))

    def test_signing_in_and_out(self):
        """The page's key goes to POST /api/itch-key: checked with itch.io, kept, and the library read, no browser."""
        from unittest import mock
        from hoard import vault
        cfg = _ItchStandIn.use(self)
        vault.forget_key(cfg, "itch")
        srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False)
        srv.lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        srv.jobs.lib = srv.lib
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def post(path, body):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse()
            data = json.loads(r.read() or b"{}")
            c.close()
            return r.status, data
        self.assertEqual(post("/api/itch-key", {"key": "short"})[0], 400)
        self.assertEqual(post("/api/itch-key", {"key": "WrongKey1234567890abcdef"})[0], 400)
        self.assertIsNone(vault.load_key(cfg, "itch"), "a refused key isn't kept")
        self.assertEqual(post("/api/login", {"stores": ["itch"]})[0], 400, "no browser sign-in for itch.io")
        with mock.patch.object(jobs, "reachable", lambda store, timeout=5.0: True), \
                mock.patch.object(jobs, "launch", lambda *a, **k: self.fail("a browser was opened")):
            status, said = post("/api/itch-key", {"key": _ItchStandIn.KEY})
            self.assertEqual((status, said["user"]), (200, "Buyer"))
            for _ in range(200):
                if not srv.jobs.state["running"] and srv.lib.data["items"]:
                    break
                time.sleep(0.05)
        self.assertEqual(vault.load_key(cfg, "itch"), _ItchStandIn.KEY)
        self.assertEqual([i["key"] for i in srv.lib.data["items"]], ["itch:1001"])
        from hoard import browser
        said = browser.sign_out(None, cfg, "itch")
        self.assertIn("deleted the saved API key", said)
        self.assertIsNone(vault.load_key(cfg, "itch"))


class PayhipShopByShop(IsolatedTestCase):
    """A tester's report: with a shop on its own address that Payhip sent round in a loop of redirects (an outage at
    Payhip), "Couldn't read the library: Page.goto: net::ERR_TOO_MANY_REDIRECTS at https://kitskennel.com/b-account
    Call log: ..." and nothing from Payhip was read, not even the shops that worked."""

    LOOP = "Page.goto: net::ERR_TOO_MANY_REDIRECTS at https://kitskennel.com/b-account\nCall log:\n  - navigating to \"https://kitskennel.com/b-account\""

    class Page:
        def __init__(self):
            self.closed = False

        def is_closed(self):
            return self.closed

        def close(self):
            self.closed = True

    def ctx(self):
        import types
        return types.SimpleNamespace(new_page=lambda: self.Page())

    def card(self, shop, code, name):
        host = shop.split("://", 1)[1].split("/", 1)[0]
        return {"id": f"{host}:{code}", "name": name, "creator": "Kit", "creator_url": shop, "thumbnail": "",
                "url": f"{shop}/b-account/digital/{code}", "download_url": f"{shop}/b-account/digital/{code}"}

    def read(self, results):
        """read_payhip_shop as each shop answers: a list of cards, or an exception to raise."""
        def read_payhip_shop(page, shop, cfg, progress):
            got = results[shop]
            if isinstance(got, BaseException):
                raise got
            return got
        return read_payhip_shop

    def test_a_shop_that_cant_be_read_leaves_the_others(self):
        from unittest import mock
        shops = ["https://payhip.com/Mochi", "https://kitskennel.com", "https://anko.store"]
        cfg = {**config.load_config(), "payhip": {**config.load_config()["payhip"], "shops": shops}}
        said = []
        results = {shops[0]: [self.card(shops[0], "aaa", "Mochi Hat")], shops[1]: RuntimeError(self.LOOP),
                   shops[2]: common.NotLoggedIn("not signed in")}
        with mock.patch.object(library, "read_payhip_shop", self.read(results)):
            items = library.fetch_payhip(self.ctx(), cfg, said.append)
        self.assertEqual([i["name"] for i in items], ["Mochi Hat"])
        unread = dict(cfg["_unread_payhip_shops"])
        self.assertIn("redirecting in a loop", unread["kitskennel.com"])
        self.assertNotIn("Call log", unread["kitskennel.com"])
        self.assertIn("aren't signed in", unread["anko.store"])
        self.assertTrue(any("Couldn't read kitskennel.com" in m for m in said))

    def test_nothing_read_is_still_a_failure(self):
        from unittest import mock
        shops = ["https://kitskennel.com", "https://anko.store"]
        cfg = {**config.load_config(), "payhip": {**config.load_config()["payhip"], "shops": shops}}
        loop = RuntimeError(self.LOOP)
        with mock.patch.object(library, "read_payhip_shop", self.read({shops[0]: loop, shops[1]: common.NotLoggedIn("x")})):
            with self.assertRaises(RuntimeError) as got:
                library.fetch_payhip(self.ctx(), cfg, lambda m: None)
        self.assertIs(got.exception, loop)
        with mock.patch.object(library, "read_payhip_shop", self.read({s: common.NotLoggedIn("x") for s in shops})):
            with self.assertRaises(common.NotLoggedIn):
                library.fetch_payhip(self.ctx(), cfg, lambda m: None)
        from hoard.browser import Blocked
        with mock.patch.object(library, "read_payhip_shop", self.read({shops[0]: Blocked("bot check"), shops[1]: []})):
            with self.assertRaises(Blocked, msg="Payhip's bot check isn't one shop's problem"):
                library.fetch_payhip(self.ctx(), cfg, lambda m: None)

    def test_a_partial_refresh_keeps_what_it_couldnt_read(self):
        from unittest import mock
        shops = ["https://payhip.com/Mochi", "https://kitskennel.com"]
        cfg = config.load_config()
        cfg["payhip"] = {**cfg["payhip"], "shops": shops}
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        old = [library.payhip_item(self.card(shops[0], "aaa", "Mochi Hat")), library.payhip_item(self.card(shops[1], "kkk", "Kit Tail"))]
        lib.replace_store("payhip", old)
        job = jobs.Jobs(cfg, lib)

        def fetch(ctx, run_cfg, progress):
            run_cfg["_unread_payhip_shops"] = [("kitskennel.com", "the website kept redirecting in a loop")]
            return [library.payhip_item(self.card(shops[0], "aaa", "Mochi Hat")), library.payhip_item(self.card(shops[0], "bbb", "Mochi Scarf"))]

        class NoBrowser:
            def __enter__(self):
                return None

            def __exit__(self, *a):
                return False

        class Window:
            def close(self):
                pass
        with mock.patch.multiple(jobs, reachable=lambda store, timeout=5.0: True, _playwright=lambda: NoBrowser,
                                 launch=lambda *a, **k: Window(), cache_images=lambda *a, **k: 0), \
                mock.patch.dict(jobs.FETCHERS, {"payhip": fetch}), mock.patch("hoard.downloader.build_catalog", lambda *a: None):
            job._refresh(["payhip"])
        names = sorted(i["name"] for i in lib.data["items"] if i["store"] == "payhip")
        self.assertEqual(names, ["Kit Tail", "Mochi Hat", "Mochi Scarf"], "kitskennel.com's purchase is kept")
        note = lib.data["stores"]["payhip"]["error"]
        self.assertIn("Couldn't read the Payhip shop kitskennel.com", note)
        self.assertIn("is kept", note)
        self.assertEqual(lib.data["stores"]["payhip"]["count"], 3)
        self.assertTrue(job.state["partial"])
        self.assertIn("except some Payhip shops", job.state["message"])

    def test_page_errors_in_plain_words(self):
        from hoard import net
        self.assertEqual(net.plain_error(RuntimeError(self.LOOP)),
                         "the website kept redirecting in a loop, which is usually a passing problem on the website's side")
        self.assertEqual(net.plain_error(RuntimeError("Page.goto: Something new at https://x.example\nCall log:\n - a")),
                         "Something new at https://x.example", "else its first line, without the log or Playwright's name")
        # a tester's report: "payhip.com/zy0n7: : Navigation to ... is interrupted by another navigation to
        # chrome-error://chromewebdata/" (Playwright's name for the call left empty, and the browser's error page)
        interrupted = RuntimeError(': Navigation to "https://payhip.com/zy0n7/b-account" is interrupted by another '
                                   'navigation to "chrome-error://chromewebdata/"\nCall log: ...')
        self.assertEqual(net.plain_error(interrupted), "the page didn't load (the browser showed its own error page instead)")
        self.assertEqual(net.plain_error(RuntimeError(": Something odd")), "Something odd")
        timeout = type("TimeoutError", (Exception,), {})("Timeout 30000ms exceeded.\nCall log: ...")
        self.assertEqual(net.plain_error(timeout), "the website didn't answer in time")

    def test_payhips_sign_in_check_going_round_in_a_loop(self):
        """A tester's report (4.3.6): four shops failed every refresh, two on their own addresses ("the website kept
        redirecting in a loop") and two on payhip.com ("Navigation ... is interrupted by another navigation to
        chrome-error://chromewebdata/"). A shop on its own address sends each visit to Payhip's sign-in check on
        payhip.com (global-identity) and back: when that check never says you're signed in, the two go round until
        the browser gives up. It's named as that, with what to do, and where it went is logged."""
        from unittest import mock
        from hoard.browser import PageLoadError
        hops = [(307, "https://kitskennel.com/b-account"),
                (302, "https://payhip.com/global-identity?redirect=https%3A%2F%2Fkitskennel.com%2Fb-account")] * 10
        cfg = config.load_config()
        logged = []

        def looping(page, url, wait, progress):
            raise PageLoadError(f"net::ERR_TOO_MANY_REDIRECTS at {url}", "ERR_TOO_MANY_REDIRECTS", hops)
        with mock.patch.object(library, "goto_past_check", looping), mock.patch.object(library, "log", logged.append):
            with self.assertRaises(library.PayhipSignInLoop) as got:
                library.read_payhip_shop(self.Page(), "https://kitskennel.com", cfg, lambda m: None)
        self.assertIn("sign-in check on payhip.com", str(got.exception))
        self.assertIn("payhip.com/global-identity", logged[0])
        self.assertNotIn("redirect=", logged[0], "no query strings: they can carry sign-in tokens")

        def other_loop(page, url, wait, progress):   # a loop that isn't Payhip's sign-in check stays as it was
            raise PageLoadError(f"net::ERR_TOO_MANY_REDIRECTS at {url}", "ERR_TOO_MANY_REDIRECTS",
                                [(302, "https://anko.store/b-account"), (302, "https://anko.store/x")] * 10)
        with mock.patch.object(library, "goto_past_check", other_loop), mock.patch.object(library, "log", logged.append):
            with self.assertRaises(PageLoadError) as got:
                library.read_payhip_shop(self.Page(), "https://anko.store", cfg, lambda m: None)
        self.assertNotIsInstance(got.exception, library.PayhipSignInLoop)

        shops = ["https://payhip.com/Mochi", "https://kitskennel.com"]
        cfg["payhip"] = {**cfg["payhip"], "shops": shops}
        loop = library.PayhipSignInLoop(library.PAYHIP_SIGN_IN_LOOP, "ERR_TOO_MANY_REDIRECTS", hops)
        with mock.patch.object(library, "read_payhip_shop",
                               self.read({shops[0]: [self.card(shops[0], "aaa", "Mochi Hat")], shops[1]: loop})):
            items = library.fetch_payhip(self.ctx(), cfg, lambda m: None)
        self.assertEqual([i["name"] for i in items], ["Mochi Hat"], "the other shops are still read")
        why = dict(cfg["_unread_payhip_shops"])["kitskennel.com"]
        self.assertIn("Sign in to Payhip itself", why)
        self.assertNotIn("passing problem", why)

    def test_a_purchase_from_a_shop_you_havent_added_says_so(self):
        """Another tester: "It doesn't show the Open on Payhip button for some of the purchases". A shop on its own
        address that you haven't added has no link Hoard opens, so its purchases now say why, and offer to add it."""
        from hoard import safety
        before = safety._EXTRA_SITES.get("payhip", ())
        self.addCleanup(safety.set_extra_sites, "payhip", before)
        safety.set_extra_sites("payhip", [])
        kit = library.payhip_item(self.card("https://kitskennel.com", "kkk", "Kit Tail"))
        mochi = library.payhip_item(self.card("https://payhip.com/Mochi", "aaa", "Mochi Hat"))
        self.assertIsNone(kit["download_url"], "its link isn't kept: the shop isn't one of yours")
        got = {e["name"]: e for e in library.enrich([kit, mochi], {})}
        self.assertEqual((got["Kit Tail"]["payhip_shop"], got["Kit Tail"]["payhip_shop_added"]), ("https://kitskennel.com", False))
        self.assertNotIn("payhip_shop", got["Mochi Hat"], "a shop on payhip.com has its links")
        safety.set_extra_sites("payhip", ["kitskennel.com"])
        got = {e["name"]: e for e in library.enrich([kit], {})}
        self.assertTrue(got["Kit Tail"]["payhip_shop_added"], "added since: a refresh brings its links")
        html_src = (REPO / "ui" / "LibraryDetail.svelte").read_text("utf-8")   # (Library's details, issue #444)
        self.assertIn('data-act="add-shop"', html_src)


class PayhipIsListedOnly(IsolatedTestCase):
    """Hoard reads Payhip and never downloads from it: a sync leaves it out, however it's asked."""

    def test_syncing_leaves_payhip_out(self):
        import types
        from unittest import mock
        synced = []
        pretend = {f"sync_{s}": (lambda s: lambda cfg, root, args, report: synced.append(s))(s) for s in library.DOWNLOADABLE}
        cfg = {**config.load_config(), "root": tempfile.mkdtemp()}
        with mock.patch.multiple(downloader, reachable=lambda store, timeout=5.0: True, build_catalog=lambda cfg, root: None,
                                 **pretend):
            for asked in ("all", ["payhip", "booth"], ["payhip"]):
                downloader.cmd_sync(cfg, types.SimpleNamespace(store=asked, dry_run=False, only=None, headed=False))
        self.assertEqual(synced, ["booth", "gumroad", "itch", "booth"], "(nor Jinxxy, which Hoard no longer reaches: 5.2.1)")
        self.assertFalse(hasattr(downloader, "sync_payhip"))

    def test_refreshing_without_shops_opens_no_window(self):
        """With no shop listed there's nothing to read, so no window opens just to say so; importing is suggested."""
        from unittest import mock
        cfg = config.load_config()
        cfg["payhip"] = {**cfg["payhip"], "shops": []}
        job = jobs.Jobs(cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))

        class NoBrowser:
            def __enter__(self):
                return None

            def __exit__(self, *a):
                return False

        def launch(*a, **k):
            raise AssertionError("a browser window was opened")
        with mock.patch.multiple(jobs, reachable=lambda store, timeout=5.0: True, _playwright=lambda: NoBrowser, launch=launch):
            job._refresh(["payhip"])
        self.assertIn("Import each shop's saved library pages", job.lib.data["stores"]["payhip"]["error"])

    def test_nothing_that_downloads_takes_payhip(self):
        import contextlib
        import io
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            cli.main(["sync", "--store", "payhip"])
        job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        done = []
        job.on_download_done = lambda: done.append(True)
        job._download(["payhip"], None)
        self.assertIn("download it from Payhip yourself", job.state["message"])
        self.assertEqual(done, [True], "the downloads view is still told the job ended")
        srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
            c.request("POST", "/api/download", body=json.dumps({"stores": ["payhip"]}),
                      headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse()
            said = json.loads(r.read())
            c.close()
            self.assertEqual(r.status, 400)
            self.assertIn("doesn't download from it", said["error"])
            self.assertFalse(srv.jobs.state["running"])
        finally:
            srv.shutdown()
            srv.server_close()


class ImportingPages(IsolatedTestCase):
    """The import endpoint: saved pages a batch at a time, each with its own result. A Payhip shop a page names is
    only added once you've confirmed it; test_readers reads real pages, and test_pages goes through the Library."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        cfg = {**config.load_config(), "offline_images": False}
        cfg["payhip"] = {**cfg["payhip"], "shops": []}
        self.srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False, config_path=self.tmp / "config.json")
        self.srv.lib = library.Library(self.tmp / "library.json")
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        config.apply_store_sites(config.load_config())

    def post(self, body):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request("POST", "/api/import", body=json.dumps(body),
                  headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    @staticmethod
    def pretend(cfg, pages, store, trust):
        """import_saved_pages without a browser: shop pages need their shop trusted, itch pages are read, the rest fail."""
        results = []
        for name, text in pages:
            if name.startswith("shop"):
                if "https://testshop.store" not in trust:
                    results.append({"filename": name, "confirm_shop": "https://testshop.store"})
                    continue
                cfg["payhip"]["shops"] = ["https://testshop.store"]
                results.append({"filename": name, "store": "payhip", "items": [library.item("payhip", "testshop.store-" + text, name=text)]})
            elif name.startswith("itch"):
                results.append({"filename": name, "store": "itch", "items": [library.item("itch", "kitsu/" + text, name=text)]})
            else:
                results.append({"filename": name, "error": "couldn't tell which store this page is from"})
        return results

    def test_each_page_gets_its_own_result(self):
        from unittest import mock
        with mock.patch.object(server, "import_saved_pages", self.pretend):
            status, got = self.post({"files": [{"filename": "shop 1.mhtml", "content": "One"},
                                               {"filename": "itch library.html", "content": "paw-suit"},
                                               {"filename": "notes.html", "content": "hello"}]})
            self.assertEqual(status, 200)
            self.assertEqual([r.get("count", r.get("confirm_shop", r.get("error"))) for r in got["results"]],
                             ["https://testshop.store", 1, "couldn't tell which store this page is from"])
            self.assertEqual(got["totals"], {"itch": {"label": "itch.io", "total": 1}})
            self.assertEqual(got["added_shops"], [])
            self.assertFalse((self.tmp / "config.json").exists(), "nothing confirmed, so no shop added")
            status, got = self.post({"files": [{"filename": "shop 1.mhtml", "content": "One"}],
                                     "trust_shops": ["https://testshop.store"]})
        self.assertEqual((got["results"][0]["count"], got["added_shops"]), (1, ["https://testshop.store"]))
        self.assertEqual(json.loads((self.tmp / "config.json").read_text("utf-8"))["payhip"]["shops"], ["https://testshop.store"])
        self.assertEqual(sorted(i["key"] for i in self.srv.lib.data["items"]), ["itch:kitsu/paw-suit", "payhip:testshop.store-One"])
        self.assertEqual(self.srv.lib.data["stores"]["itch"]["source"], "import")

    def test_what_isnt_a_batch_of_pages(self):
        for body in ({}, {"files": []}, {"files": "page"}, {"files": [{"filename": "a.mhtml"}]}, {"files": [{"content": 5}]},
                     {"files": [{"filename": "p.mhtml", "content": ""}] * (server.MAX_IMPORT_FILES + 1)}):
            self.assertEqual(self.post(body)[0], 400, body)


class ImportCommand(IsolatedTestCase):
    """hoard-cli import: files and folders of saved pages, a batch at a time, with a line for each page that wasn't
    imported."""

    def test_files_and_folders(self):
        import contextlib
        import io
        import types
        from unittest import mock
        tmp = Path(tempfile.mkdtemp())
        (tmp / "pages" / "more").mkdir(parents=True)
        for rel in ("pages/a.mhtml", "pages/more/b.html", "pages/notes.txt", "c.mht"):
            (tmp / rel).write_text("page " + rel, "utf-8")
        batches = []

        def pretend(cfg, pages, store, trust, progress):
            batches.append([name for name, _text in pages])
            for n, (name, _text) in enumerate(pages, 1):
                progress(n, len(pages), name)
            return [{"filename": name, "confirm_shop": "https://testshop.store"} if name == "c.mht"
                    else {"filename": name, "store": "booth", "items": [library.item("booth", name, name=name)]}
                    for name, _text in pages]
        out = io.StringIO()
        with mock.patch.object(cli, "import_saved_pages", pretend), mock.patch.object(cli, "LIBRARY_FILE", tmp / "library.json"), \
                contextlib.redirect_stdout(out):
            code = cli.cmd_import(config.load_config(), types.SimpleNamespace(
                paths=[tmp / "pages", tmp / "c.mht"], store=None, trust_shop=None, config=tmp / "config.json"), batch=2)
        self.assertEqual(batches, [["a.mhtml", "b.html"], ["c.mht"]], "folders searched, other files left alone")
        said = out.getvalue()
        self.assertIn("Reading b.html (2 of 3)", said)
        self.assertIn("Imported 2 Booth items", said)
        self.assertIn("--trust-shop testshop.store", said)
        self.assertEqual(code, 1, "a page wasn't imported, and a script can tell")
        self.assertEqual(len(library.Library(tmp / "library.json").data["items"]), 2)

    def test_a_shop_must_be_a_shop(self):
        import types
        with self.assertRaises(SystemExit) as stopped:
            cli.cmd_import(config.load_config(), types.SimpleNamespace(paths=[], store=None, trust_shop=["http://192.168.1.5"],
                                                                        config=None))
        self.assertIn("isn't a Payhip shop", str(stopped.exception))


class StoreTables(IsolatedTestCase):
    """Every list of stores, in the app, its pages and Hoard for Unity, names the same stores, so a store can't be
    half added, or half taken away."""

    def test_the_same_stores_everywhere(self):
        import re
        from hoard import browser, downloads, net, safety, tags
        stores = set(library.STORES)
        for name, table in (("browser.STORE_SITES", browser.STORE_SITES), ("browser.STORE_ORIGINS", browser.STORE_ORIGINS),
                            ("browser.STORE_ACCOUNT_PAGES", browser.STORE_ACCOUNT_PAGES), ("net.STORE_HOSTS", net.STORE_HOSTS),
                            ("safety.STORE_LINK_SITES", safety.STORE_LINK_SITES), ("library.FETCHERS", library.FETCHERS),
                            ("downloader.STORE_DIRS", {s: d for s, d in downloader.STORE_DIRS.items() if s != "local"})):
            self.assertEqual(set(table), stores, name)
        self.assertEqual(downloader.STORE_DIRS["local"], "Local", "your own packages (issue #80): a folder, not a store")
        self.assertTrue(tags.TAG_KEY_RX.match("local:thing"), "and tagged like the rest")
        for s in stores:
            self.assertIn(s, config.DEFAULT_CONFIG)
            self.assertTrue(tags.TAG_KEY_RX.match(f"{s}:thing"), s)
            self.assertEqual(downloader.STORE_DIRS[s].lower(), s, "a store's folder is its name: records find their store by it")
        self.assertEqual(set(downloads.STORES), set(downloader.STORE_DIRS.values()))
        self.assertTrue(set(library.DOWNLOADABLE) <= stores and set(library.IMPORTABLE) <= stores)
        self.assertNotIn("payhip", library.DOWNLOADABLE)
        web = REPO / "hoard" / "web"
        for page in ("library.html", "downloads.html"):
            html = server.page_source(page).decode("utf-8")   # as served: with what both pages share
            html = re.sub(r'<style id="theme">.*?</style>', "", html, flags=re.S)   # (the theme's own: tests/test_themes.py)
            for const in ("STORE_SITES", "STORE_NAMES"):
                keys = set(re.findall(r"(\w+):", re.search(rf"const {const} = \{{(.*?)\}};", html).group(1)))
                self.assertEqual(keys, stores, f"{page}: {const}")
            inactive = "downloadsStyles" if page == "library.html" else "libraryStyles"
            html = re.sub(rf'<style id="{inactive}"[^>]*>.*?</style>', "", html, flags=re.S)
            # the standard colours, in the page's :root (dark) and its light theme; the colour-blind set (issue #112) too
            standard = "\n".join(re.findall(r"^\s*:root \{.*?\n\s*\}", html, re.M | re.S))
            colourblind = "\n".join(re.findall(r':root\[data-colours="colourblind"\] \{[^}]*\}', html))
            for s in stores:
                self.assertEqual(len(re.findall(rf"--{s}: #[0-9A-Fa-f]{{6}};", standard)), 2, f"{page}: {s}'s colour, in both themes")
                self.assertEqual(len(re.findall(rf"--{s}: #[0-9A-Fa-f]{{6}};", colourblind)), 2, f"{page}: {s}'s colour-blind colour, in both themes")
                self.assertIn(f".{s} {{ --c: var(--{s}); }}", html, page)
        order = re.search(r"const STORE_ORDER = \[(.*?)\];", (web / "library.js").read_text("utf-8")).group(1)
        self.assertEqual(re.findall(r'"(\w+)"', order), list(library.STORES))
        tabs = set(re.findall(r'data-store="(\w+)"', (web / "downloads.html").read_text("utf-8")))
        self.assertIn("Sets", tabs, "Sets: a tab beside the stores, not a store")
        self.assertEqual(tabs - {"Sets"}, set(downloader.STORE_DIRS.values()))
        unity = REPO / "Packages" / "soloflighter.hoard" / "Editor"
        catalog = (unity / "Core" / "Catalog.cs").read_text("utf-8")
        self.assertEqual(set(re.findall(r'"(\w+)"', re.search(r"Stores = \{(.*?)\};", catalog).group(1))),
                         set(downloader.STORE_DIRS.values()))
        self.assertEqual(dict(re.findall(r'\{ "(\w+)", "([\w.]+)" \}', catalog)),
                         {downloader.STORE_DIRS[s]: safety.STORE_LINK_SITES[s][0] for s in stores})
        self.assertEqual(re.findall(r'"(\w+)"', re.search(r"Stores = \{(.*?)\};", catalog).group(1)),
                         [downloader.STORE_DIRS[s] for s in library.STORES] + ["Local"])   # your own (issue #80)
        window = (unity / "HoardWindow.cs").read_text("utf-8")
        self.assertIn('Prepend("All stores", HoardCatalog.Stores)', window, "the window's list is the catalog's")


class CommandLine(IsolatedTestCase):
    """Every command still exists."""

    def test_commands(self):
        import contextlib
        import io
        for cmd in ("login", "logout", "refresh", "import", "sync", "tags", "verify", "migrate", "debug"):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
                cli.main([cmd, "--help"])
            self.assertIn("usage", out.getvalue().lower(), cmd)

    def test_a_command_that_changes_the_library_doesnt_run_while_hoard_is_open(self):
        """CORE-5: a command run beside the open app would write over the download records it saves, and it over
        the command's. It says so, before it opens anything."""
        from unittest import mock
        from hoard.app import InstanceLock
        app_lock = InstanceLock(paths.data_dir() / "running.lock")
        self.assertTrue(app_lock.acquire())
        self.addCleanup(app_lock.release)
        for argv in (["tags"], ["sync"], ["sync", "--dry-run"], ["refresh"], ["verify"], ["logout", "all"]):
            with self.subTest(argv=argv), mock.patch.object(cli, "load_config", side_effect=AssertionError("opened")), \
                    self.assertRaises(SystemExit) as said:
                cli.main(argv)
            self.assertEqual(str(said.exception), f"Hoard is open, so {argv[0]} didn't run: the two would change the "
                             "same records at once. Close Hoard (or let its other command finish) and run it again, "
                             "or do it in Hoard's window.")

    def test_a_command_that_only_reads_runs_while_hoard_is_open(self):
        from unittest import mock
        from hoard.app import InstanceLock
        app_lock = InstanceLock(paths.data_dir() / "running.lock")
        self.assertTrue(app_lock.acquire())
        self.addCleanup(app_lock.release)
        with mock.patch.object(cli, "self_test", return_value=0), self.assertRaises(SystemExit) as said:
            cli.main(["self-test"])
        self.assertEqual(said.exception.code, 0)
        with mock.patch.object(cli, "cmd_debug") as debug:
            cli.main(["debug", "booth"])
        debug.assert_called_once()
        # manifest only reads the file it's given: here one that isn't there, so it says it couldn't be read (2)
        with self.assertRaises(SystemExit) as said:
            cli.main(["manifest", str(paths.data_dir() / "no-such-asset-manifest.json")])
        self.assertEqual(said.exception.code, 2)

    def test_hoard_doesnt_open_while_a_command_changes_the_library_and_can_once_it_ends(self):
        from unittest import mock
        from hoard.app import InstanceLock
        app_lock = InstanceLock(paths.data_dir() / "running.lock")
        held = []
        with mock.patch.object(cli, "build_catalog", side_effect=lambda *a: held.append(app_lock.acquire())):
            cli.main(["tags"])
        self.assertEqual(held, [False], "the app's lock was held while the command ran")
        self.assertTrue(app_lock.acquire(), "and let go when it ended")
        app_lock.release()


class CatalogSeal(IsolatedTestCase):
    """The Unity window reads catalog.json: when it isn't sealed with this install's key, Hoard seals it again."""

    def setUp(self):
        from hoard import safety
        self.safety = safety
        self.root = Path(tempfile.mkdtemp())
        self.cfg = {**config.load_config(), "root": str(self.root)}

    def catalog(self, key: bytes | None = None, text: str | None = None) -> Path:
        path = self.root / "catalog.json"
        if text is not None:
            path.write_text(text, "utf-8")
            return path
        saved = self.safety._integrity_key
        if key is not None:
            self.safety._integrity_key = key
        try:
            path.write_text(json.dumps(self.safety.seal({"format": "hoard-catalog", "version": 3, "assets": []})), "utf-8")
        finally:
            self.safety._integrity_key = saved
        return path

    def status(self) -> str:
        return self.safety.check_seal(json.loads((self.root / "catalog.json").read_text("utf-8")))

    def test_sealed_elsewhere_is_sealed_again(self):
        self.catalog(bytes(range(32)))   # another key: another computer, or Hoard on Store Python
        self.assertEqual(self.status(), "foreign")
        self.assertEqual(downloader.reseal_catalog(self.cfg, self.root), "foreign")
        self.assertEqual(self.status(), "sealed")

    def test_already_sealed_is_left_alone(self):
        path = self.catalog()
        before = path.stat().st_mtime_ns
        self.assertIsNone(downloader.reseal_catalog(self.cfg, self.root))
        self.assertEqual(path.stat().st_mtime_ns, before)

    def test_unreadable_or_missing(self):
        self.catalog(text="{not json")
        self.assertEqual(downloader.reseal_catalog(self.cfg, self.root), "unreadable")
        self.assertEqual(self.status(), "sealed")
        storage.remove(self.root / "catalog.json")
        self.assertIsNone(downloader.reseal_catalog(self.cfg, self.root))

    def test_at_startup(self):
        self.catalog(bytes(range(32)))
        ready = threading.Event()
        state = {}
        threading.Thread(target=server.serve, daemon=True, kwargs=dict(
            cfg=self.cfg, port=0, open_browser=False,
            on_ready=lambda url, srv: (state.update(srv=srv), ready.set()))).start()
        self.assertTrue(ready.wait(20))
        try:
            for _ in range(100):
                if self.status() == "sealed":
                    break
                time.sleep(0.1)
            self.assertEqual(self.status(), "sealed", "opening Hoard seals the catalog again")
        finally:
            state["srv"].shutdown()
            state["srv"].server_close()

    def test_not_while_a_job_runs(self):
        self.catalog(bytes(range(32)))
        srv = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False)
        try:
            srv.jobs.busy.acquire()
            server.reseal_in_background(srv, self.cfg)
            self.assertEqual(self.status(), "foreign", "a running job rebuilds the catalog itself")
            srv.jobs.busy.release()
            server.reseal_in_background(srv, self.cfg)
            self.assertEqual(self.status(), "sealed")
        finally:
            srv.server_close()

    def test_a_sealed_catalog_never_holds_up_a_job(self):
        """Starting Hoard with a catalog that's fine doesn't take the job lock at all, so the first thing chosen
        after starting never finds Hoard "busy"."""
        from unittest import mock
        self.catalog(bytes(range(32)))
        first = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False)
        server.reseal_in_background(first, self.cfg)   # sealed with this computer's key now
        first.server_close()
        self.assertEqual(self.status(), "sealed")
        srv = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False)
        try:
            with mock.patch.object(srv.jobs, "busy", mock.Mock(**{"acquire.side_effect": AssertionError("took the job lock")})):
                server.reseal_in_background(srv, self.cfg)
        finally:
            srv.server_close()

    def test_store_python_is_recognised(self):
        from unittest import mock
        store = r"C:\Users\sam\AppData\Local\Microsoft\WindowsApps\PythonSoftwareFoundation.Python.3.12_qbz5n2kfra8p0\python.exe"
        org = r"C:\Users\sam\AppData\Local\Programs\Python\Python312\python.exe"
        with mock.patch.object(paths.sys, "platform", "win32"):
            with mock.patch.object(paths.sys, "executable", store):
                self.assertTrue(paths.store_python())
            with mock.patch.object(paths.sys, "executable", org), mock.patch.object(paths.sys, "prefix", org), \
                 mock.patch.object(paths.sys, "base_prefix", org):
                self.assertFalse(paths.store_python())
        with mock.patch.object(paths.sys, "platform", "linux"), mock.patch.object(paths.sys, "executable", store):
            self.assertFalse(paths.store_python())


class StoreTags(IsolatedTestCase):
    """Issue #206: the tags creators give their products on Booth, Jinxxy and itch.io, read from each product's public
    page a few at a time as a store is read, kept with the product, and never read again once read."""

    def setUp(self):
        library._TAG_PAGE_FAILS.clear()   # (the pages that couldn't be read, this run: another test's aren't these)
        self.addCleanup(library._TAG_PAGE_FAILS.clear)

    def test_a_few_at_a_time_kept_and_not_read_again(self):
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("itch", [library.item("itch", str(n), name=f"Paw {n}", creator="kitsu",
                                                page=f"https://kitsu.itch.io/paw{n}") for n in range(5)])
        pages = {"/paw0": ["Fox", "Quest"], "/paw2": [], "/paw3": ["Ears"]}
        asked = []

        def fetch(url, hosts):
            asked.append(url)
            tags = next((v for k, v in pages.items() if url.endswith(k)), None)
            links = ", ".join('<a href="/t">' + tag + '</a>' for tag in tags or [])
            row = "<table><tr><td>Tags</td><td>" + links + "</td></tr></table>" if tags else ""
            return None if tags is None else ('<meta property="og:title" content="Paw">' + row, "text/html")
        self.assertEqual(library.store_tags_from_pages(lib, "itch", fetch, limit=3), 2, "Paw 1 couldn't be reached")
        got = {i["name"]: i.get("store_tags") for i in lib.data["items"]}
        self.assertEqual(got, {"Paw 0": ["fox", "quest"], "Paw 1": None, "Paw 2": [], "Paw 3": None, "Paw 4": None})
        asked.clear()
        library.store_tags_from_pages(lib, "itch", fetch, limit=3)
        self.assertEqual([u.rsplit("/", 1)[1] for u in asked], ["paw3", "paw4", "paw1"],
                         "only those not read yet, and the one that couldn't be read after the others")
        # read again from the store: each keeps its tags, and a reload keeps them too
        lib.replace_store("itch", [library.item("itch", str(n), name=f"Paw {n}", creator="kitsu") for n in range(5)])
        again = library.Library(lib.path)
        self.assertEqual({i["name"]: i.get("store_tags") for i in again.data["items"]}["Paw 3"], ["ears"])
        self.assertEqual(library.store_tags_from_pages(lib, "gumroad", fetch), 0, "Gumroad's pages show none")
        # 5.2.1: none of a Jinxxy product's pages are read (stores/policy.py)
        lib.replace_store("jinxxy", [library.item("jinxxy", "1", name="Tail", creator="kitsu", page="https://jinxxy.com/kitsu/Tail")])
        asked.clear()
        self.assertEqual(library.store_tags_from_pages(lib, "jinxxy", fetch), 0)
        self.assertEqual(library.store_pages_waiting(lib, "jinxxy"), 0)
        self.assertEqual(asked, [])

    def test_only_a_public_page_is_read(self):
        """An itch.io product Hoard knows only by your download page (no public page yet) isn't read, and so isn't marked
        as having no tags: once a refresh finds its page, it's read. A page that can't be read never holds up the rest."""
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("itch", [library.item("itch", "1", name="Paw", creator="kitsu", url="https://kitsu.itch.io/paw/download/abc")]
                          + [library.item("itch", str(n), name=f"Gone {n}", creator="kitsu", page=f"https://kitsu.itch.io/Gone{n}")
                             for n in range(2, 5)]
                          + [library.item("itch", "9", name="Ears", creator="kitsu", page="https://kitsu.itch.io/Ears")])
        asked = []

        def fetch(url, hosts):
            asked.append(url.rsplit("/", 1)[1])
            return ('<meta property="og:title" content="Ears"><table><tr><td>Tags</td><td><a href="/t">ears</a></td></tr></table>',
                    "text/html") if url.endswith("/Ears") else None
        library.store_tags_from_pages(lib, "itch", fetch, limit=3)
        first = list(asked)
        self.assertEqual(len(first), 3)
        self.assertNotIn("abc", first, "never the download page")
        asked.clear()
        library.store_tags_from_pages(lib, "itch", fetch, limit=3)
        untried = ({"Gone2", "Gone3", "Gone4", "Ears"} - set(first)).pop()
        self.assertEqual(asked[0], untried, "the one not tried yet before those that couldn't be read")
        self.assertEqual(next(i for i in lib.data["items"] if i["name"] == "Ears").get("store_tags"), ["ears"])
        self.assertNotIn("store_tags", next(i for i in lib.data["items"] if i["name"] == "Paw"), "read once it has a page")

    def test_they_show_on_the_product_as_suggestions(self):
        items = library.enrich([library.item("booth", "1", name="Fox Tail", creator="Kitsu", store_tags=["VRChat", "fox tail", 3])],
                               {"min_count": 3, "max_share": 0.4})
        self.assertEqual(items[0]["store_tags"], ["vrchat", "fox tail"], "as Hoard keeps tags")
        self.assertEqual(items[0]["suggested"], [], "not the name's words: the page adds them, apart (shared.js)")


class CopiesStack(IsolatedTestCase):
    """Issue #111: copies of one product stack by their picture's hash, byte for byte, not by name: in beta 4's first
    build, "Hair Pack 1" and "Hair Pack 2" by one creator stacked into one tile."""

    def test_the_same_picture_stacks(self):
        import hashlib
        from unittest import mock
        def pic(n):
            return f"https://booth.pximg.net/p{n}.png"
        pictures = {0: b"rusk", 1: b"rusk", 2: b"hair 1", 3: b"hair 2", 4: b"banner", 5: b"banner"}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(library, "THUMB_DIR", Path(tmp)):
            for n, data in pictures.items():
                (Path(tmp) / (hashlib.sha1(pic(n).encode()).hexdigest() + ".png")).write_bytes(data)
            items = [library.item("booth", str(n), name=name, creator=creator, thumbnail=pic(n)) for n, (name, creator) in
                     enumerate([("Rusk v1", "Kitsu"), ("Rusk v2", "Kitsu"), ("Hair Pack 1", "Kitsu"), ("Hair Pack 2", "Kitsu"),
                                ("Fox", "Kitsu"), ("Wolf", "Someone Else"), ("Unsaved", "Kitsu")])]
            keys = [e["stack_key"] for e in library.enrich(items, {})]
            self.assertTrue(keys[0] and keys[0] == keys[1], "two copies, one picture")
            self.assertEqual(keys[2:4], ["", ""], "two products, two pictures, however alike their names")
            self.assertEqual(keys[4:], ["", "", ""], "a picture two creators share is a stand-in; an unsaved one stacks nothing")
            (Path(tmp) / (hashlib.sha1(pic(1).encode()).hexdigest() + ".png")).write_bytes(b"rusk, updated")
            keys = [e["stack_key"] for e in library.enrich(items, {})]
            self.assertEqual(keys[:2], ["", ""], "a picture that changes is read again")

    def test_copies_on_other_stores_stack(self):
        """One product bought on two stores is one tile: by the same creator and name; or, from one shop under two
        names, by the same name and a picture that looks the same (worked out by the page, picture_looks), or the
        same picture and a name alike."""
        import hashlib
        from unittest import mock
        def pic(n):
            return f"https://public-files.gumroad.com/p{n}.png"
        pictures = {0: b"mane", 1: b"mane, saved again", 2: b"ashbeast", 3: b"ashbeast, jinxxy's", 4: b"nova",
                    5: b"nova", 6: b"hoodie", 7: b"another hoodie", 8: b"hair"}
        rows = [("gumroad", "Fluffy Mane For Nardoragon", "Sesilaso"), ("jinxxy", "Fluffy Mane For Nardoragon", "Sesilaso"),
                ("gumroad", "Face Tracking - Ashbeast DLC", "Han's Creations"), ("jinxxy", "Face Tracking - Ashbeast DLC", "hantnor"),
                ("gumroad", "Face Tracking - Novabeast DLC (2026 Update)", "Han's Creations"),
                ("jinxxy", "Face Tracking: Novabeast DLC 2026 Update", "hantnor"),
                ("booth", "Hoodie", "Kitsu"), ("gumroad", "Hoodie", "Someone Else"),
                ("booth", "Hair Pack (Pink)", "Kitsu")]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(library, "THUMB_DIR", Path(tmp)):
            for n, data in pictures.items():
                (Path(tmp) / (hashlib.sha1(pic(n).encode()).hexdigest() + ".png")).write_bytes(data)
            items = [library.item(store, str(n), name=name, creator=creator, thumbnail=pic(n))
                     for n, (store, name, creator) in enumerate(rows)]
            with mock.patch.object(library, "picture_looks", lambda: {}):
                out = library.enrich(items, {})
            keys = [e["stack_key"] for e in out]
            self.assertTrue(keys[0] and keys[0] == keys[1], "the same creator and name, on two stores")
            self.assertTrue(keys[4] and keys[4] == keys[5], "the same picture, and names alike")
            self.assertEqual(keys[2:4], ["", ""], "two creators' names: not until it's known how the pictures look")
            sha = {n: hashlib.sha256(pictures[n]).hexdigest() for n in pictures}
            self.assertEqual({e.get("look_for") for e in out if e.get("look_for")}, {sha[2], sha[3], sha[6], sha[7]},
                             "the page is asked how those pictures look")
            looks = {sha[2]: "f0f0f0f0f0f0f0f0", sha[3]: "f0f0f0f0f0f0f0f1", sha[6]: "0000000000000000",
                     sha[7]: "ffffffffffffffff"}
            with mock.patch.object(library, "picture_looks", lambda: looks):
                out = library.enrich(items, {})
            keys = [e["stack_key"] for e in out]
            self.assertTrue(keys[2] and keys[2] == keys[3], "pictures that look the same")
            self.assertEqual(keys[6:9], ["", "", ""], "two creators' hoodies that look nothing alike stay apart")
            self.assertFalse(any(e.get("look_for") for e in out))
            self.assertEqual(len({keys[0], keys[2], keys[4]}), 3)

    def test_names_alike_by_one_creator_stack(self):
        """Issue #217: one creator's listings of a product on two stores stack when their names are alike once what
        listings add around a name is left out ([Asset], versions, "for VRChat", Free, emoji), not only when they're the
        same. Numbers and bases still tell products apart, a store's own listings aren't compared, each stack says why
        it's together, and a product you said is "Not a copy" never stacks."""
        from unittest import mock
        rows = [("gumroad", "[Asset] Fox Tail v2", "Kitsu"), ("booth", "Fox Tail", "Kitsu"),
                ("gumroad", "Hair Pack 1", "Kitsu"), ("booth", "Hair Pack 2", "Kitsu"),
                ("gumroad", "Hoodie for Rusk", "Kitsu"), ("booth", "Hoodie for Mochi", "Kitsu"),
                ("jinxxy", "🐺 Wolf Ears (Free!)", "Kitsu"), ("booth", "Wolf Ears", "Kitsu"),
                ("booth", "Paw Gloves", "Kitsu"), ("booth", "Paw Gloves v2", "Kitsu"),
                ("gumroad", "Fluffy Mane", "Sesilaso"), ("jinxxy", "Fluffy Mane", "Sesilaso"),
                ("gumroad", "Cat Tail", "Kitsu"), ("booth", "Cat Tail", "Someone Else"),
                ("booth", "【Rusk】 Hoodie Asset", "Kitsu"), ("jinxxy", "[Karin] Hoodie", "Kitsu"),
                ("booth", "【VRChat】Fox Ears [PC/Quest]", "Kitsu"), ("jinxxy", "Fox Ears", "Kitsu")]
        items = [library.item(store, str(n), name=name, creator=creator) for n, (store, name, creator) in enumerate(rows)]
        with mock.patch.object(library, "picture_looks", lambda: {}):
            out = library.enrich(items, {})
            keys = [e["stack_key"] for e in out]
            self.assertTrue(keys[0] and keys[0] == keys[1], "[Asset] ... v2 on one store, the name alone on another")
            self.assertEqual((out[0]["stack_why"], out[1]["stack_why"]), (["alike"], ["alike"]))
            self.assertTrue(keys[6] and keys[6] == keys[7], "emoji and (Free!) left out")
            self.assertEqual(keys[2:6], ["", "", "", ""], "Hair Pack 1 isn't 2; a hoodie for Rusk isn't one for Mochi")
            self.assertEqual(keys[8:10], ["", ""], "one store's two listings: not compared by their names")
            self.assertEqual(out[10]["stack_why"], ["name"])
            self.assertEqual(keys[12:14], ["", ""], "two creators' names alike: not by name alone")
            self.assertEqual(keys[14:16], ["", ""], "a label naming the avatar it's for stays: 【Rusk】 isn't [Karin]")
            self.assertTrue(keys[16] and keys[16] == keys[17], "labels that only say what listings say are left out")
            out = library.enrich(items, {}, apart={tags.tag_key("booth", "Fox Tail")})
        self.assertEqual([e["stack_key"] for e in out[:2]], ["", ""], "Not a copy: never stacked")
        self.assertEqual(out[0]["stack_why"], [])

    def test_items_without_a_name_dont_stack(self):
        """Items whose names are only marks ("!!!", "★") have no name to stack by: by one creator, they're not all
        one product."""
        from unittest import mock
        items = [library.item("booth", str(n), name=name, creator="Kitsu") for n, name in enumerate(("!!!", "★★", "Hoodie"))]
        with mock.patch.object(library, "picture_looks", lambda: {}):
            self.assertEqual([e["stack_key"] for e in library.enrich(items, {})], ["", "", ""])

    def test_how_pictures_look_is_kept(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(library, "_looks_file", lambda: Path(tmp) / "looks.json"):
            self.assertEqual(library.picture_looks(), {})
            self.assertEqual(library.save_picture_looks({"a" * 64: "0123456789abcdef", "nothex": "0123456789abcdef",
                                                         "b" * 64: "short"}), 1)
            self.assertEqual(library.picture_looks(), {"a" * 64: "0123456789abcdef"})


class TagsHaveNoKinds(IsolatedTestCase):
    """Issue #440: tags no longer have kinds (issue #157 gave them one); what a product is is its type. A kind kept
    from before becomes its products' type where you hadn't set one, and then goes: nothing you set is lost."""

    def kept(self, tmp, given, items, types=None):
        """A tags.json from before: these tags ({name: (kind or None, match word or "")}), products' tags and types."""
        Path(tmp, "tags.json").write_text(json.dumps({"version": 1, "items": items, "types": types or {},
            "tags": {n: {"match": m or None, **({"type": k} if k else {})} for n, (k, m) in given.items()}}), "utf-8")
        return tags.TagStore(Path(tmp) / "tags.json")

    def test_a_tag_has_no_kind(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = tags.TagStore(Path(tmp) / "tags.json")
            store.change({"action": "create", "name": "Hoodies"})
            with self.assertRaisesRegex(ValueError, "Unknown tag change"):
                store.change({"action": "type", "name": "hoodies", "type": "clothing"})
            self.assertEqual(store.load()["tags"]["hoodies"], {"match": None})
            over = tags.tag_overview(store.load(), [{"tags": ["hoodies"], "suggested": []}])
            self.assertEqual(over["tags"], [{"name": "hoodies", "match": None, "count": 1}], "no kind to show")

    def test_a_kind_becomes_its_products_type(self):
        rusk, hoodie, cap, tee, mine, gone = (tags.tag_key("booth", n) for n in ("Rusk", "Hoodie", "Cap", "Plain Tee", "Mine", "Gone"))
        with tempfile.TemporaryDirectory() as tmp:
            store = self.kept(tmp, {"bases": ("avatar", ""), "tops": ("clothing", "tee"), "both": ("avatar", ""),
                                    "misc": ("other", ""), "plain": (None, "")},
                              {rusk: ["bases"], hoodie: ["tops", "both"], mine: ["bases"], cap: ["misc", "plain"],
                               gone: ["tops"]},
                              {mine: "hair"})
            self.assertEqual(tags.product_type(store.load(), rusk, "Rusk", ["bases"]), (None, None),
                             "a tag's kind no longer says what a product is: it's carried over")
            names = {rusk: "Rusk", hoodie: "Hoodie", cap: "Cap", tee: "Plain Tee", mine: "Mine"}   # (Gone isn't listed now)
            self.assertEqual(store.carry_kinds(names), 4)
            data = store.load()
            self.assertEqual(data["types"], {rusk: "avatar", hoodie: "avatar", tee: "clothing", mine: "hair", gone: "clothing"},
                             "given it or matched by its word (Plain Tee); avatar before clothing, as the Library took it; "
                             "yours kept; Other says nothing; one no longer listed carried too")
            self.assertEqual(data["tags"], {n: {"match": m} for n, m in (("bases", None), ("tops", "tee"), ("both", None),
                                                                          ("misc", None), ("plain", None))}, "the kinds go")
            self.assertEqual(data["items"][rusk], ["bases"], "the tags stay on their products")
            self.assertEqual(tags.product_type(data, rusk, "Rusk", ["bases"]), ("avatar", "yours"))
            self.assertEqual(store.carry_kinds(names), 0, "once")
            store.change({"action": "set-type", "keys": [rusk], "type": ""})   # (Hoard's guess again: it isn't put back)
            self.assertEqual(store.carry_kinds(names), 0)
            self.assertNotIn(rusk, store.load()["types"])
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(tags.TagStore(Path(tmp) / "tags.json").carry_kinds({rusk: "Rusk"}), 0, "no tags yet")


class ProductTypes(IsolatedTestCase):
    """Issue #223: what a product is, a field of its own: set by you (or carried over from a tag's kind, issue #440), or
    Hoard's guess from its name and its store's tags; never by adding a tag."""

    def test_hoards_guess(self):
        guess = tags.guess_type
        self.assertEqual(guess("Hoodie for Rusk Avatar"), "clothing", "the first that fits: a hoodie, not an avatar")
        self.assertEqual(guess("Rusk Avatar Base"), "avatar")
        self.assertEqual(guess("Fluffy Mane Hair"), "hair")
        self.assertEqual(guess("Fox Ears & Tail"), "accessory")
        self.assertEqual(guess("Earrings"), "accessory")
        self.assertEqual(guess("Gearing Up"), None, "whole words: 'ring' isn't in 'gearing'")
        self.assertEqual(guess("ふわふわ衣装セット"), "clothing", "Japanese, anywhere in the name")
        self.assertEqual(guess("Vestido de verão para Rusk"), "clothing", "Portuguese too")
        self.assertEqual(guess("Óculos redondos"), "accessory")
        self.assertEqual(guess("Quick Lighting", ["shader", "vrchat"]), "shader", "from its store's tags")
        self.assertIsNone(guess("Mochi"))

    def test_yours_first_then_the_guess(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = tags.TagStore(Path(tmp) / "tags.json")
            hoodie, rusk = tags.tag_key("booth", "Hoodie"), tags.tag_key("booth", "Rusk")
            store.change({"action": "create", "name": "bases"})
            data = store.load()
            self.assertEqual(tags.product_type(data, rusk, "Rusk", ["bases"]), (None, None), "a tag says nothing (#440)")
            self.assertEqual(tags.product_type(data, hoodie, "Hoodie", []), ("clothing", "guess"))
            self.assertEqual(tags.product_type(data, rusk, "Rusk", []), (None, None))
            store.change({"action": "set-type", "keys": [hoodie, rusk], "type": "accessory"})
            data = store.load()
            self.assertEqual(tags.product_type(data, hoodie, "Hoodie", []), ("accessory", "yours"))
            self.assertEqual(tags.product_type(data, rusk, "Rusk", ["bases"]), ("accessory", "yours"))
            self.assertEqual(data["tags"], {"bases": {"match": None}}, "no tag added")
            store.change({"action": "set-type", "keys": [hoodie], "type": ""})   # Hoard's guess again
            self.assertEqual(tags.product_type(store.load(), hoodie, "Hoodie", []), ("clothing", "guess"))
            for bad in ({"keys": [hoodie], "type": "vehicle"}, {"keys": [], "type": "hair"}, {"keys": ["x"], "type": "hair"}):
                with self.assertRaises(ValueError):
                    store.change({"action": "set-type", **bad})
            self.assertEqual(tags.TagStore.sanitize({"types": {hoodie: "hair", "bad key": "hair", rusk: "<b>"}})["types"],
                             {hoodie: "hair"})
        items = library.enrich([library.item("booth", "1", name="Winter Coat", creator="Kitsu")], {"min_count": 3, "max_share": 0.4})
        self.assertEqual((items[0]["type"], items[0]["type_from"]), ("clothing", "guess"))


class ProductNotes(IsolatedTestCase):
    """Issue #304: your note on a product, kept with your tags (so a refresh never clears it), on the product and its
    copies; plain text, made safe as names are; never in a shared set."""

    def test_saved_cleaned_and_taken_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = tags.TagStore(Path(tmp) / "tags.json")
            rusk, copy = tags.tag_key("booth", "Rusk"), tags.tag_key("gumroad", "Rusk")
            store.change({"action": "note", "keys": [rusk, copy], "note": "  For my Rusk\r\n\n\n\nHue\u200b shifted\x07 to blue  "})
            self.assertEqual(store.load()["notes"], {rusk: "For my Rusk\n\nHue shifted to blue", copy: "For my Rusk\n\nHue shifted to blue"},
                             "the product and its copy; no invisible or control characters, one blank line at most")
            self.assertEqual(store.load()["tags"], {}, "no tag made")
            store.change({"action": "note", "keys": [copy], "note": "   "})
            self.assertEqual(store.load()["notes"], {rusk: "For my Rusk\n\nHue shifted to blue"}, "an empty note takes it off")
            store.change({"action": "note", "keys": [rusk], "note": "\n".join(["x" * 10] * 60)})
            self.assertEqual(len(store.load()["notes"][rusk].split("\n")), tags.NOTE_LINES)
            for bad in ({"keys": [], "note": "x"}, {"keys": ["not a key"], "note": "x"}, {"keys": [rusk]},
                        {"keys": [rusk], "note": ["x"]}, {"keys": [rusk], "note": "x" * (tags.NOTE_LENGTH * 2 + 1)}):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    store.change({"action": "note", **bad})
            self.assertEqual(tags.TagStore.sanitize({"notes": {rusk: "ok", "bad key": "x", copy: "", tags.tag_key("booth", "Mochi"): 7}})["notes"],
                             {rusk: "ok"})

    def test_a_refresh_keeps_it(self):
        data = tags.TagStore.empty()
        tags.TagStore._apply(data, "note", {"keys": [tags.tag_key("booth", "Winter Coat")], "note": "For Rusk"})
        before = library.enrich([library.item("booth", "1", name="Winter Coat", creator="Kitsu")], {}, data)
        self.assertEqual(before[0]["your_note"], "For Rusk")
        after = library.enrich([library.item("booth", "1", name="Winter Coat", creator="Kitsu", url="https://booth.pm/ja/items/1"),
                                library.item("booth", "2", name="Mochi", creator="Kitsu")], {}, data)
        self.assertEqual([(a["name"], a["your_note"]) for a in after], [("Winter Coat", "For Rusk"), ("Mochi", "")])

    def test_never_in_a_shared_set(self):
        from hoard import sets
        with tempfile.TemporaryDirectory() as tmp:
            store = sets.SetStore(Path(tmp) / "sets.json")
            key = tags.tag_key("booth", "Winter Coat")
            store.change({"action": "create", "name": "Winter", "items": [key], "note": "The set's own note"})
            details = {key: {"store": "booth", "id": "1", "name": "Winter Coat", "creator": "Kitsu",
                             "url": "https://booth.pm/ja/items/1", "your_note": "MY PRIVATE NOTE"}}
            code = sets.share_code(store.load()["sets"][0], details.get)[0]
            shared = json.dumps(sets.from_code(code), ensure_ascii=False)
            self.assertIn("The set's own note", shared)
            self.assertIn("Winter Coat", shared, "the product is in it")
            self.assertNotIn("PRIVATE", shared)

    def test_in_the_catalog_for_hoard_for_unity(self):
        entry = {"store": "Booth", "name": "Rusk", "creator": "Kitsu", "folder": "Booth/Kitsu/Rusk", "url": None,
                 "variants": None, "added": None, "files": [], "tags": [], "suggested_tags": []}
        self.assertEqual(downloader.validate_catalog_entry({**entry, "your_note": "For Rusk\n\nHue shifted"}), [])
        for bad in ("", "a\u202eb", "x\n\n\n\ny", "x" * (tags.NOTE_LENGTH + 1)):
            with self.subTest(bad=bad):
                self.assertTrue(downloader.validate_catalog_entry({**entry, "your_note": bad}))


class TagMatching(IsolatedTestCase):
    """Matching tags go through a word index (review finding P-04), with exactly name_has_word's answers."""

    def test_same_answers(self):
        import random
        from hoard.tags import TagMatcher, name_has_word
        rng = random.Random(7)
        parts = ["fox", "foxes", "foxs", "foxess", "box", "boxes", "Fox", "FoxEars", "fox-ears", "fox ears", "ear",
                 "v-roid", "3d", "3D", "model", "models", "ラスク", "ﾗｽｸ", "Kemonomimi", "cat's", "v2", "_", "-", "【", "】",
                 "x", "xs", "xes", "es", "s"]
        words = ["fox", "box", "ear", "fox ears", "v-roid", "3d model", "3d", "model", "ラスク", "kemono", "fox-", "-x",
                 "Fox", "x", "es", "s", "cat's", "ﾗｽｸ", "fox ear"]
        tags = {f"t{n}": {"match": w} for n, w in enumerate(words)} | {"plain": {"match": None}}
        matcher = TagMatcher(tags)
        names = [" ".join(rng.choice(parts) for _ in range(rng.randint(1, 6))) for _ in range(2000)]
        names += ["".join(rng.choice(parts) for _ in range(rng.randint(1, 4))) for _ in range(1000)]
        for name in names:
            want = {t for t, i in tags.items() if i["match"] and name_has_word(name, i["match"])}
            self.assertEqual(matcher.tags(name), want, name)

    def test_big_library(self):
        import random
        from hoard.tags import TagMatcher, TagStore
        rng = random.Random(3)
        vocab = [f"word{n}" for n in range(3000)]
        data = {"items": {}, "excluded": {}, "hidden": [],
                "tags": {f"tag{n}": {"match": vocab[n * 7 % 3000]} for n in range(300)}}
        names = [" ".join(rng.choice(vocab) for _ in range(5)) for _ in range(20000)]
        start = time.time()
        matcher = TagMatcher(data["tags"])
        for n, name in enumerate(names):
            TagStore.tags_for(data, f"Booth/{n}", name, matcher)
        self.assertLess(time.time() - start, 5, "20,000 names with 300 matching tags (every tag on every name: ~30 s)")


class CheckingForUpdates(IsolatedTestCase):
    """Issue #26: the check-updates job runs the downloader as a dry run, keeps what it found, and says so; a store
    it couldn't read keeps what an earlier check found for it."""

    def test_the_job(self):
        from unittest import mock
        from hoard import asset_updates
        path = Path(tempfile.mkdtemp()) / "asset-updates.json"
        seen = []

        def cmd_sync(cfg, args):
            seen.append((args.dry_run, args.keys))
            report = downloader.Report()
            report.stores_done.append("booth")   # Gumroad couldn't be read
            report.failed.append("Gumroad: not signed in")
            report.available += [{"store": "booth", "key": "booth:rusk", "name": "Rusk", "creator": "K", "file": "v2.zip", "kind": "new"},
                                 {"store": "booth", "key": "booth:rusk", "name": "Rusk", "creator": "K", "file": "tex.zip", "kind": "changed"}]
            return report
        store = asset_updates.AssetUpdates(path)
        store.record_check(["gumroad"], None, [{"store": "gumroad", "key": "gumroad:suit", "name": "Suit", "creator": "M",
                                                 "file": "suit.zip", "kind": "changed"}])
        job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        with mock.patch.object(asset_updates, "updates_file", lambda: path), \
                mock.patch("hoard.downloader.cmd_sync", cmd_sync):
            job._download(["booth", "gumroad", "payhip"], None, check=True)
        self.assertEqual(seen, [(True, None)], "a dry run: nothing is downloaded")
        self.assertEqual(job.state["report"]["updates"], 1)
        self.assertEqual(job.state["message"], "Checked: 1 item has updates (2 in all). Couldn't check Gumroad.")
        items = store.load()["items"]
        self.assertEqual([f["file"] for f in items["booth:rusk"]["files"]], ["v2.zip", "tex.zip"])
        self.assertIn("gumroad:suit", items, "kept: Gumroad couldn't be checked this time")
        self.assertEqual(sorted(store.load()["checked"]), ["booth", "gumroad"])

    def test_what_a_damaged_file_gives(self):
        from hoard.asset_updates import AssetUpdates
        path = Path(tempfile.mkdtemp()) / "asset-updates.json"
        path.write_text('{"items": {"booth:x": {"store": "nowhere", "files": [{"file": "a"}]}, '
                        '"booth:y": {"store": "booth", "files": [{"file": "b", "kind": "odd"}]}}, "checked": [1]}')
        self.assertEqual(AssetUpdates(path).load(), {"checked": {}, "items": {
            "booth:y": {"store": "booth", "name": "", "creator": "", "files": [{"file": "b", "kind": "new"}]}}, "failed": {}})
        path.write_text("{not json")
        self.assertEqual(AssetUpdates(path).load(), AssetUpdates.empty())


class DeletedFromDisk(IsolatedTestCase):
    """Issue #24: a download whose files were all deleted from disk leaves the Downloads page on the next rescan,
    and the library offers it again. One with only some files gone stays, marked as missing them."""

    def test_rescan_after_deleting(self):
        from hoard.downloads import build_index
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        for folder, names in (("booth/Rusk", ["rusk.zip"]), ("booth/Pollution", ["a.unitypackage", "b.zip"])):
            (root / folder).mkdir(parents=True)
            for n in names:
                (root / folder / n).write_bytes(b"x" * 10)
        catalog = [{"store": "booth", "name": "Rusk", "creator": "Maker", "folder": "booth/Rusk", "files": ["rusk.zip"]},
                   {"store": "booth", "name": "Pollution", "creator": "Maker", "folder": "booth/Pollution",
                    "files": ["a.unitypackage", "b.zip"]}]
        before = build_index(root, catalog)
        self.assertEqual([a["name"] for a in before["assets"]], ["Rusk", "Pollution"])
        self.assertEqual(before["gone"], 0)

        shutil.rmtree(root / "booth/Rusk")               # deleted the whole folder
        storage.remove(root / "booth/Pollution" / "b.zip")    # and one file of another
        after = build_index(root, catalog)
        self.assertEqual([a["name"] for a in after["assets"]], ["Pollution"], "Rusk is no longer shown")
        self.assertEqual(after["gone"], 1)
        pollution = after["assets"][0]
        self.assertEqual((pollution["id"], pollution["missing"]), (1, 1), "ids stay the catalog's")

        (root / "booth/Rusk").mkdir()                    # the folder is there, but empty: still gone
        self.assertEqual(build_index(root, catalog)["gone"], 1)


class DownloadsIndex(IsolatedTestCase):
    """The downloads index is rebuilt outside its lock (review finding P-07): downloads never wait for it."""

    def setUp(self):
        from unittest import mock
        self.builds, self.started, self.release = 0, threading.Event(), threading.Event()
        self.release.set()

        def slow_build(root, catalog, libraries=None, progress=None, **_looks):
            self.builds += 1
            self.started.set()
            self.release.wait(10)
            return {"root": str(root), "assets": [{"id": self.builds, "tag_key": f"k{self.builds}"}], "status": {}}
        self.patches = [mock.patch.object(server, "build_index", slow_build),
                        mock.patch.object(server, "collect_catalog", lambda cfg, root, **_known: ([], None))]
        for p in self.patches:
            p.start()
        self.cfg = {**config.load_config(), "root": tempfile.mkdtemp()}
        self.srv = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False)

    def tearDown(self):
        self.release.set()
        self.srv.server_close()
        for p in self.patches:
            p.stop()

    def rebuild_in_background(self):
        self.started.clear()
        self.release.clear()
        t = threading.Thread(target=self.srv.index, daemon=True)
        t.start()
        self.assertTrue(self.started.wait(5))
        return t

    def test_a_download_never_waits_for_a_rebuild(self):
        t = self.rebuild_in_background()
        start = time.time()
        self.srv.forget_index()
        self.assertLess(time.time() - start, 0.2)
        self.release.set()
        t.join(5)

    def test_the_library_page_gets_the_index_as_it_was(self):
        self.srv.index()
        self.srv.forget_index()
        t = self.rebuild_in_background()
        start = time.time()
        self.assertEqual(self.srv.index(stale_ok=True)["assets"][0]["id"], 1)
        self.assertLess(time.time() - start, 0.2)
        self.release.set()
        t.join(5)

    def test_one_rebuild_for_everyone_waiting(self):
        t = self.rebuild_in_background()
        results = []
        others = [threading.Thread(target=lambda: results.append(self.srv.index()["assets"][0]["id"])) for _ in range(5)]
        for o in others:
            o.start()
        time.sleep(0.2)
        self.release.set()
        for o in [t, *others]:
            o.join(5)
        self.assertEqual(self.builds, 1)
        self.assertEqual(results, [1] * 5)

    def test_a_change_during_a_rebuild_is_not_missed(self):
        t = self.rebuild_in_background()
        self.srv.forget_index()   # a download finishes while the index is being rebuilt
        self.release.set()
        t.join(5)
        self.assertEqual(self.srv.index()["assets"][0]["id"], 2, "rebuilt again for the new download")
        self.assertEqual(self.srv.index()["assets"][0]["id"], 2, "and then kept")
        self.assertEqual(self.srv.index(rescan=True)["assets"][0]["id"], 3, "a rescan always rebuilds")

    def test_a_failed_rebuild_never_leaves_anyone_waiting(self):
        from unittest import mock
        with mock.patch.object(server, "build_index", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.srv.index()
        self.assertEqual(self.srv.index()["assets"][0]["id"], 1)


class CompressedLists(IsolatedTestCase):
    """The library and downloads lists are gzipped for a browser that accepts it, when they're large."""

    def setUp(self):
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tempfile.mkdtemp(),
                                                       "setup_done": True}, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def get(self, path, gzip_ok=True):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=30)
        headers = {"X-Hoard-Key": self.srv.key, "Cookie": f"hoard_key={self.srv.key}"}
        if gzip_ok:
            headers["Accept-Encoding"] = "gzip, deflate, br"
        c.request("GET", path, headers=headers)
        r = c.getresponse()
        return r, r.read()

    def test_large_lists(self):
        import gzip
        with self.srv.lib.lock:
            self.srv.lib.data["items"] = [library.item("booth", str(n), name=f"Item {n}", creator="Kitsu")
                                          for n in range(2000)]
        r, body = self.get("/api/library")
        self.assertEqual(r.getheader("Content-Encoding"), "gzip")
        self.assertEqual(len(json.loads(gzip.decompress(body))["items"]), 2000)
        r, body = self.get("/api/library", gzip_ok=False)
        self.assertIsNone(r.getheader("Content-Encoding"), "only when the browser accepts it")
        self.assertEqual(len(json.loads(body)["items"]), 2000)

    def test_small_replies_are_sent_as_they_are(self):
        r, body = self.get("/api/library")
        self.assertIsNone(r.getheader("Content-Encoding"))
        r, body = self.get("/api/status")
        self.assertIsNone(r.getheader("Content-Encoding"))


if __name__ == "__main__":
    unittest.main()


class RoutineCheck(IsolatedTestCase):
    """Issue #113: one routine check, on a schedule, that reads your stores, checks your downloads and checks for
    updates, then asks which of what it found to download. Issue #110: anything you start goes first."""

    def setUp(self):
        from unittest import mock
        self.cfg = {**config.load_config(), "setup_done": True, "routine_hours": 24}
        self.started = []
        self.fake = mock.Mock(state={"running": False})
        self.fake.start = lambda task, stores, **kw: self.started.append((task, stores, kw)) or "started"
        self.schedule = jobs.Schedule(self.cfg, self.fake)
        self.schedule.not_before = 0
        storage.remove(jobs._routine_file(), missing_ok=True)
        self.addCleanup(storage.remove, jobs._routine_file(), missing_ok=True)
        patch = mock.patch.object(jobs, "reachable", lambda store: True)
        patch.start()
        self.addCleanup(patch.stop)

    def test_due_after_the_interval_from_the_last_one(self):
        now = time.time()
        self.assertTrue(self.schedule.tick(now))
        (task, stores, kw), = self.started
        self.assertEqual((task, kw), ("routine", {"scheduled": True, "queue": False}))
        self.assertNotIn("payhip", stores, "Payhip needs you there for its bot check")
        self.assertIn("booth", stores)
        jobs.save_routine(last=time.time())   # what the check itself does as it starts
        self.assertFalse(self.schedule.due(now + 23 * 3600))
        self.assertTrue(self.schedule.due(time.time() + 24 * 3600 + 1))

    def test_when_it_waits(self):
        now = time.time()
        for change, why in (({"routine_hours": 0}, "off"), ({"setup_done": False}, "before setup is done")):
            with self.subTest(why):
                self.assertFalse(jobs.Schedule({**self.cfg, **change}, self.fake).due(now + 3600), why)
        self.fake.state["running"] = True
        self.assertFalse(self.schedule.due(now), "another job is running")
        self.fake.state["running"] = False
        self.assertFalse(jobs.Schedule(self.cfg, self.fake).due(now), "not straight after Hoard starts")

    def test_the_two_old_settings_become_one(self):
        old = {k: v for k, v in self.cfg.items() if k != "routine_hours"}
        self.assertEqual(jobs.routine_hours({**old, "auto_sync_hours": 12}), 12, "a sync you turned on keeps its hours")
        self.assertEqual(jobs.routine_hours({**old, "auto_sync_hours": 0, "integrity_check_days": 30}), 0,
                         "off until you choose: it reads your stores, which the check of your downloads never did")
        self.assertEqual(jobs.routine_hours({**old, "routine_hours": None}), 0)
        self.assertEqual(jobs.routine_hours({**old, "routine_hours": 5}), 0, "not a choice")
        self.assertEqual(jobs.routine_hours({**old, "routine_hours": 168}), 168, "your choice")

    def test_offline_it_tries_again_later(self):
        from unittest import mock
        now = time.time()
        with mock.patch.object(jobs, "reachable", lambda store: False):
            self.assertFalse(self.schedule.tick(now))
        self.assertEqual(self.started, [])
        self.assertEqual(self.schedule.not_before, now + jobs.OFFLINE_RETRY)
        self.assertEqual(jobs.routine_record()["last"], 0, "a check that never started isn't counted")

    def wait_idle(self, runner):
        for _ in range(1500):
            if not runner.state["running"] and runner.busy.acquire(blocking=False):
                runner.busy.release()
                return
            time.sleep(0.02)

    def test_it_reads_checks_and_asks(self):
        """It reads the stores, checks the downloads (new files not read yet), checks for updates, downloads nothing,
        and keeps how much it found for the pages to ask about."""
        from unittest import mock
        runner = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        runner.find_choices = lambda: {"new": 2, "updates": 1}
        steps = []
        with mock.patch.object(runner, "_refresh", lambda stores, **k: steps.append(("refresh", stores)) or []), \
                mock.patch.object(runner, "_verify", lambda stores, fresh=False: steps.append(("verify", fresh)) or "All 3 files are fine."), \
                mock.patch.object(runner, "_download", lambda stores, only, keys=None, check=False, **k: steps.append(("download", check))):
            self.assertEqual(runner.start("routine", ["booth", "gumroad"], scheduled=True), "started")
            self.wait_idle(runner)
        self.assertEqual(steps, [("refresh", ["booth", "gumroad"]), ("verify", True), ("download", True)],
                         "checking for updates only: nothing is downloaded")
        found = jobs.routine_record()["found"]
        self.assertEqual((found["new"], found["updates"]), (2, 1))
        self.assertIn("choose what to download", runner.history[-1]["message"])
        self.assertAlmostEqual(jobs.routine_record()["last"], time.time(), delta=5)
        jobs.save_routine(found=None)   # you looked
        self.assertIsNone(jobs.routine_record()["found"])

    def test_it_tells_you_once_what_it_found(self):
        """With Hoard's app running, a notification says what the routine check found: once, and again only when it
        finds more than you were told about and haven't looked at yet."""
        from unittest import mock
        runner = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        told, found = [], {"new": 2, "updates": 0}
        runner.find_choices = lambda: dict(found)
        runner.on_found = told.append
        jobs.save_routine(found=None)
        with mock.patch.object(runner, "_refresh", lambda stores, **k: []), \
                mock.patch.object(runner, "_verify", lambda stores, fresh=False: "All fine."), \
                mock.patch.object(runner, "_download", lambda *a, **k: None):
            for change in ({}, {}, {"updates": 1}, {"new": 0, "updates": 0}, {"new": 1}):
                found.update(change)
                self.assertEqual(runner.start("routine", ["booth"], scheduled=True), "started")
                self.wait_idle(runner)
        self.assertEqual(told, [{"new": 2, "updates": 0}, {"new": 2, "updates": 1}, {"new": 1, "updates": 0}],
                         "the same again isn't news; after nothing was found, anything is")
        jobs.save_routine(found=None)

    def test_yours_go_first(self):
        """Issue #110: an automatic job running makes way for one you start, and carries on after it."""
        from unittest import mock
        runner = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        runner.history = []
        order, release = [], threading.Event()

        def refresh(stores, **_k):
            order.append("routine")
            for _ in range(200):   # an automatic check, reading the stores; Stop is noticed between steps
                if runner.stop.is_set() or release.is_set():
                    return []
                time.sleep(0.02)
            return []
        with mock.patch.object(runner, "_refresh", refresh), \
                mock.patch.object(runner, "_verify", lambda stores, fresh=False: "fine"), \
                mock.patch.object(runner, "_download", lambda stores, only, keys=None, check=False, **k: order.append(("download", check))):
            self.assertEqual(runner.start("routine", ["booth"], scheduled=True), "started")
            for _ in range(1500):
                if order:
                    break
                time.sleep(0.02)
            self.assertEqual(runner.start("download", ["gumroad"], only="Mochi"), "queued")
            release.set()
            for _ in range(1500):
                if len(order) >= 4 and not runner.state["running"]:
                    break
                time.sleep(0.02)
        self.assertEqual(order[:2], ["routine", ("download", False)], "yours, straight after it made way")
        self.assertEqual(order[2:], ["routine", ("download", True)], "then the automatic check, again")
        made_way = runner.history[0]
        self.assertEqual(made_way["outcome"], "stopped")
        self.assertTrue(made_way["message"].startswith("Made way for your task"), made_way["message"])

    def test_yours_wait_ahead_of_automatic_ones(self):
        from unittest import mock
        runner = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        gate = threading.Event()
        self.addCleanup(gate.set)
        with mock.patch.object(runner, "_download", lambda *a, **k: gate.wait(5)), \
                mock.patch.object(runner, "_refresh", lambda stores, **k: []), \
                mock.patch.object(runner, "_verify", lambda stores, fresh=False: "fine"):   # never the real stores
            runner.start("download", ["booth"], only="A")
            runner._queue.append({"task": "routine", "stores": ["booth"], "scheduled": True, "id": "q99", "label": "x", "queued": ""})
            runner.start("download", ["gumroad"], only="B")
            self.assertEqual([q["task"] for q in runner._queue], ["download", "routine"])
            gate.set()
            self.wait_idle(runner)

    def test_any_sync_counts(self):
        """A sync you start resets the clock too, and the job says whether it started by itself."""
        from unittest import mock
        runner = jobs.Jobs(self.cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        checked = threading.Event()   # the job waits here, so it can be looked at while it runs
        with mock.patch.object(runner, "_refresh", lambda *a, **k: checked.wait(10) and []), \
                mock.patch.object(runner, "_download"):
            self.assertTrue(runner.start("sync", ["booth"], scheduled=True))
            self.assertTrue(runner.state["scheduled"])
            checked.set()
            for _ in range(1500):
                if not runner.state["running"] and runner.busy.acquire(blocking=False):
                    runner.busy.release()
                    break
                time.sleep(0.02)
        self.assertAlmostEqual(jobs.last_sync(), time.time(), delta=5)
        self.assertFalse(runner.state["scheduled"])

    def test_settings(self):
        cfg = config.load_config()
        change = server.apply_settings(cfg, {"display": {"text_size": 130, "pause_animations": 1, "reduce_motion": 0}})
        self.assertEqual(change, {"display": {"text_size": 130, "pause_animations": True, "reduce_motion": False}})
        for bad in (99, "130", True):
            with self.assertRaises(ValueError):
                server.apply_settings(cfg, {"display": {"text_size": bad}})
        # issue #112: the glow, and store colours you can tell apart, or choose
        change = server.apply_settings(cfg, {"display": {"glow": 0, "colours": "custom",
                                                         "custom_colours": {"booth": "#AABBCC", "itch": "#00ff00"}}})
        self.assertEqual(change, {"display": {"glow": False, "colours": "custom",
                                              "custom_colours": {"booth": "#aabbcc", "itch": "#00ff00"}}})
        for bad in ({"colours": "rainbow"}, {"custom_colours": {"booth": "red"}}, {"custom_colours": {"steam": "#000000"}},
                    {"custom_colours": {"booth": "#000000;x"}}, {"custom_colours": ["#000000"]}):
            with self.assertRaises(ValueError, msg=bad):
                server.apply_settings(cfg, {"display": bad})
        self.assertEqual({k: v for k, v in server.display_settings({}).items() if k in ("glow", "colours", "custom_colours")},
                         {"glow": True, "colours": "standard", "custom_colours": {}}, "the glow is on, standard colours")
        odd = server.display_settings({"display": {"glow": "no", "colours": 3, "custom_colours": {"booth": "url(x)", "gumroad": "#123456"}}})
        self.assertEqual((odd["glow"], odd["colours"], odd["custom_colours"]), (True, "standard", {"gumroad": "#123456"}))
        shown = server.public_settings({**cfg, "display": {"text_size": 7}, "routine_hours": 3})
        self.assertEqual((shown["display"]["text_size"], shown["routine_hours"]), (100, 0), "damaged values read as defaults")


class LoadingProgress(IsolatedTestCase):
    """Issue #200: how far Hoard has got reading what a page shows first, for its splash to count."""

    def test_counting(self):
        from hoard import loading
        self.addCleanup(loading.finished, "library")
        tick = loading.counter("library", "products", 60, every=25)
        self.assertEqual(loading.view("library"), {"step": "products", "done": 0, "total": 60})
        for n in range(1, 31):
            tick(n)
        self.assertEqual(loading.view("library")["done"], 25, "noted every so many")
        tick(60)
        self.assertEqual(loading.view("library")["done"], 60, "and the last")
        self.assertEqual(loading.view("projects"), {})
        loading.finished("library")
        self.assertEqual(loading.view("library"), {})

    def test_the_library_page_counts_its_products(self):
        from unittest import mock
        from hoard import loading
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tempfile.mkdtemp()}, lan=False)
        with srv.lib.lock:
            srv.lib.data["items"] = [library.item("booth", str(n), name=f"Product {n}", creator="Kitsu") for n in range(60)]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        steps = []
        real = loading.step
        with mock.patch.object(loading, "step", lambda *a: steps.append(a) or real(*a)):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("GET", "/api/library", headers={ACCESS_HEADER: srv.key})
            self.assertEqual(c.getresponse().status, 200)
            c.close()
        self.assertIn(("library", "products", 60, 60), steps)
        self.assertIn(("library", "downloads", 0, 0), steps, "what's on disk, read for the first time")
        c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
        c.request("GET", "/api/loading?part=library", headers={ACCESS_HEADER: srv.key})
        r = c.getresponse()
        self.assertEqual((r.status, json.loads(r.read())), (200, {}), "done: nothing to count")
        c.close()


class DownloadChoices(IsolatedTestCase):
    """Issue #107: what Download new and Update all would get, to untick first; products always skipped, left out
    of every download and sync, unless chosen by name. Issue #106: several products chosen at once, as one job."""

    def setUp(self):
        from unittest import mock
        from hoard.asset_updates import AssetUpdates
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "download_skip": []}, lan=False)
        with self.srv.lib.lock:   # in memory only
            self.srv.lib.data["items"] = [
                library.item("booth", "1", name="Rusk", creator="Kitsu Studio",
                             files=[{"name": "Rusk.zip", "url": "https://booth.pm/downloadables/1"},
                                    {"name": "Rusk (Quest).zip", "url": "https://booth.pm/downloadables/2"}]),
                library.item("gumroad", "2", name="Mochi", creator="Kitsu Studio"),
                library.item("gumroad", "3", name="Mochi", creator="Kitsu Studio"),   # a second copy: listed once
                library.item("gumroad", "4", name="Fox Base", creator="Someone"),
                library.item("payhip", "5", name="Paw Pack", creator="Someone")]   # listed, never downloaded
        on_disk = [{"tag_key": tags.tag_key("gumroad", "Fox Base"), "id": 1}]
        for patch in (mock.patch.object(self.srv, "index", lambda **_kw: {"assets": on_disk}),
                      mock.patch.object(server, "save_config")):
            patch.start()
            self.addCleanup(patch.stop)
        where = Path(tempfile.mkdtemp()) / "updates.json"
        AssetUpdates(where).save({"checked": {}, "items": {tags.tag_key("gumroad", "Fox Base"): {
            "store": "gumroad", "name": "Fox Base", "creator": "Someone", "files": [{"file": "Fox 1.1.zip", "kind": "changed"}]}}})
        real = server.AssetUpdates
        patch = mock.patch.object(server, "AssetUpdates", lambda: real(where))
        patch.start()
        self.addCleanup(patch.stop)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: self.srv.key})
        r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
        return r.status, data

    def test_what_would_download(self):
        status, c = self.call("GET", "/api/download-choices")
        self.assertEqual(status, 200)
        self.assertEqual([(e["store"], e["name"]) for e in c["new"]], [("booth", "Rusk"), ("gumroad", "Mochi")],
                         "nothing on disk yet, each product once; Payhip left out")
        self.assertEqual([(e["name"], e["files"]) for e in c["updates"]], [("Fox Base", 1)])
        self.assertEqual(c["skipped"], [])
        # the files each one has, where Hoard knows them first: to choose one by one
        self.assertEqual([e["names"] for e in c["new"]], [["Rusk.zip", "Rusk (Quest).zip"], []])
        self.assertEqual(c["updates"][0]["names"], ["Fox 1.1.zip"])

    def test_files_left_out_by_your_rules_and_before(self):
        """Issue #225: rules leave files out of every download (PSDs, and on Booth those named with Quest); they come
        unticked in Download new's list, as do the files you left out of a product before."""
        rusk = tags.tag_key("booth", "Rusk")
        rules = [{"store": "booth", "words": "Quest, android"}, {"store": "all", "kind": "layered"},
                 {"store": "payhip", "kind": "archive"}, {"store": "all", "kind": "nothing"}]
        self.assertEqual(self.call("POST", "/api/settings", {"file_rules": rules})[0], 200)
        self.assertEqual(self.srv.cfg["file_rules"], [{"store": "booth", "words": "quest android"}, {"store": "all", "kind": "layered"}],
                         "only rules for stores Hoard downloads from, and kinds it knows")
        self.assertEqual(self.call("GET", "/api/settings")[1]["file_rules"], self.srv.cfg["file_rules"])
        c = self.call("GET", "/api/download-choices")[1]
        self.assertEqual(c["new"][0]["out"], ["Rusk (Quest).zip"], "unticked to begin with")
        self.assertEqual(c["updates"][0]["out"], [])
        # what you leave out of a product is remembered; ticked again, it's forgotten
        kept = server.remember_choice({}, {rusk: {"shown": ["Rusk.zip", "Rusk (Quest).zip"], "chosen": ["Rusk (Quest).zip"]}})
        self.assertEqual(kept, {rusk: ["Rusk.zip"]})
        self.srv.cfg["file_skip"], self.srv.cfg["file_rules"] = kept, []
        self.assertEqual(self.call("GET", "/api/download-choices")[1]["new"][0]["out"], ["Rusk.zip"])
        self.assertEqual(server.remember_choice({rusk: {"Rusk.zip", "Old.zip"}}, {rusk: {"shown": ["Rusk.zip"], "chosen": ["Rusk.zip"]}}),
                         {rusk: ["Old.zip"]}, "one not shown this time stays left out")
        self.srv.cfg["file_skip"] = {}

    def test_what_a_product_has_to_choose_from(self):
        """Issue #225: before a product downloads, Hoard asks which of its files to save. The files the page knows
        already are answered at once, each with what your rules or an earlier choice leave out; a product it doesn't
        know is read as a task of its own (See what's in it), and answered from what that found for ten minutes."""
        from unittest import mock
        rusk, mochi = tags.tag_key("booth", "Rusk"), tags.tag_key("gumroad", "Mochi")
        self.srv.cfg["file_rules"], self.srv.cfg["file_skip"] = [{"store": "booth", "words": "quest"}], {mochi: ["Mochi.psd"]}
        self.addCleanup(self.srv.cfg.update, {"file_rules": [], "file_skip": {}})
        started = []
        with mock.patch.object(self.srv.jobs, "start", lambda task, stores, **kw: started.append((task, stores, kw)) or "started"):
            status, got = self.call("POST", "/api/product-files", {"keys": [rusk], "names": {rusk: ["Rusk.zip", "Rusk (Quest).zip", 7]}})
            self.assertEqual(status, 200)
            self.assertEqual(got, {"files": {rusk: {"files": ["Rusk.zip", "Rusk (Quest).zip"], "read": False,
                                                    "out": ["Rusk (Quest).zip"]}}, "reading": False, "waiting": False})
            self.assertEqual(self.call("POST", "/api/product-files", {"keys": [mochi]})[1], {"files": {}, "reading": False, "waiting": False},
                             "not asked to read it")
            self.assertEqual(started, [], "nothing read")
            got = self.call("POST", "/api/product-files", {"keys": [mochi, "no store", 5, "payhip:paw pack"], "read": True})[1]
            self.assertEqual(got, {"files": {}, "reading": True, "waiting": False})
            self.assertEqual(started, [("list-files", ["gumroad"], {"keys": [mochi, "payhip:paw pack"]})], "Payhip isn't read")
            with mock.patch.object(self.srv.jobs, "keys_of", lambda task: {mochi} if task == "list-files" else set()):
                self.assertTrue(self.call("POST", "/api/product-files", {"keys": [mochi], "read": True})[1]["reading"])
                self.assertEqual(len(started), 1, "being read already: not asked for again")
                # another product meanwhile: a read of its own, waiting its turn (it wasn't asked for at all)
                self.assertTrue(self.call("POST", "/api/product-files", {"keys": [rusk], "read": True})[1]["reading"])
                self.assertEqual(started[1], ("list-files", ["booth"], {"keys": [rusk]}))
                self.assertTrue(self.call("POST", "/api/product-files", {"keys": [mochi]})[1]["reading"], "its next look")
                # issue #401: its read waiting its turn behind what's running now is said, so Download everything
                # can wait its turn too
                with mock.patch.object(self.srv.jobs, "waiting_keys_of", lambda task: {mochi} if task == "list-files" else set()):
                    self.assertTrue(self.call("POST", "/api/product-files", {"keys": [mochi]})[1]["waiting"])
            del started[1]
            # read: its files, with the one you left out of it before
            self.srv.jobs.listed[mochi] = {"store": "gumroad", "name": "Mochi", "creator": "Kitsu Studio",
                                           "files": ["Mochi.zip", "Mochi.psd"], "at": time.monotonic(), "read": True}
            got = self.call("POST", "/api/product-files", {"keys": [mochi], "read": True})[1]
            self.assertEqual(got, {"files": {mochi: {"files": ["Mochi.zip", "Mochi.psd"], "read": True, "out": ["Mochi.psd"]}},
                                   "reading": False, "waiting": False})
            self.srv.jobs.listed[mochi]["at"] -= 700
            self.assertEqual(self.call("POST", "/api/product-files", {"keys": [mochi], "read": True})[1]["files"], {},
                             "read again after ten minutes")
            self.assertEqual(len(started), 2)

    def test_always_skip(self):
        mochi = tags.tag_key("gumroad", "Mochi")
        self.assertEqual(self.call("POST", "/api/download-skip", {"keys": [mochi]}), (200, {"ok": True, "skipped": 1}))
        self.assertEqual(self.srv.cfg["download_skip"], [mochi])
        c = self.call("GET", "/api/download-choices")[1]
        self.assertEqual([e["name"] for e in c["new"]], ["Rusk"])
        self.assertEqual([(e["name"], e["creator"]) for e in c["skipped"]], [("Mochi", "Kitsu Studio")])
        self.assertEqual(jobs.download_skip(self.srv.cfg), {mochi})
        self.assertEqual(self.call("POST", "/api/download-skip", {"keys": [mochi], "skip": False})[1]["skipped"], 0)
        self.assertEqual(self.call("POST", "/api/download-skip", {"keys": ["no store"]})[0], 400)
        self.assertEqual(jobs.download_skip({"download_skip": ["booth:a", 7, "", "x" * 500]}), {"booth:a"})

    def test_skipping_in_a_download(self):
        from types import SimpleNamespace
        skip = {tags.tag_key("gumroad", "Mochi")}
        args = SimpleNamespace(only=None, keys=None, skip=skip)
        self.assertTrue(downloader.skip_product(args, "gumroad", "Mochi", "Kitsu Studio"))
        self.assertFalse(downloader.skip_product(args, "gumroad", "Fox Base", "Someone"))
        chosen = SimpleNamespace(only=None, keys=skip, skip=skip)   # chosen by name: downloaded all the same
        self.assertFalse(downloader.skip_product(chosen, "gumroad", "Mochi", "Kitsu Studio"))
        from unittest import mock
        seen = []
        self.srv.cfg["download_skip"] = sorted(skip)
        with mock.patch.object(downloader, "cmd_sync", lambda cfg, a: seen.append(a) or downloader.Report()):
            self.srv.jobs._download(["gumroad"], None)
            self.srv.jobs._download(["gumroad", "booth"], None, keys=["booth:rusk", "gumroad:mochi"])
        self.assertEqual(seen[0].skip, skip, "a download of everything new leaves it out")
        self.assertIsNone(seen[1].skip, "products chosen now are downloaded")
        self.assertEqual(seen[1].keys, {"booth:rusk", "gumroad:mochi"}, "several stores' products, as one job (#106)")


class UpdatesAfterADownload(IsolatedTestCase):

    def test_only_what_came_is_taken_off(self):
        """An update of two files: download one (the other left out, or the run stopped), and the other is still an
        update. Before, the whole update was taken off once any file of it came."""
        from hoard.asset_updates import AssetUpdates
        updates = AssetUpdates(Path(tempfile.mkdtemp()) / "asset-updates.json")
        key = tags.tag_key("booth", "Rusk")
        updates.save({"checked": {}, "items": {key: {"store": "booth", "name": "Rusk", "creator": "Kitsu",
                                                     "files": [{"file": "Rusk.zip", "kind": "changed"},
                                                               {"file": "Rusk (Quest).zip", "kind": "new"}]}}})
        updates.after_download({key}, [], {(key, "Rusk.zip")})
        self.assertEqual([f["file"] for f in updates.load()["items"][key]["files"]], ["Rusk (Quest).zip"])
        updates.after_download({key}, [], {(key, "Rusk (Quest).zip")})
        self.assertEqual(updates.load()["items"], {}, "all of it came: up to date")

    def test_checking_one_product_keeps_the_others(self):
        """A check for updates of one item (from its details) was recorded as a check of its whole store: every
        other product's updates were wiped, and the store stamped as checked."""
        from unittest import mock
        from hoard import asset_updates
        where = Path(tempfile.mkdtemp()) / "asset-updates.json"
        other = tags.tag_key("gumroad", "Fox Base")
        asset_updates.AssetUpdates(where).save({"checked": {}, "items": {other: {"store": "gumroad", "name": "Fox Base",
                                                "creator": "Someone", "files": [{"file": "Fox 1.1.zip", "kind": "changed"}]}}})
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        with lib.lock:
            lib.data["items"] = [library.item("gumroad", "1", name="Mochi", creator="Kitsu"),
                                 library.item("gumroad", "2", name="Fox Base", creator="Someone")]
        job = jobs.Jobs(config.load_config(), lib)
        report = downloader.Report()
        report.stores_done.append("gumroad")
        real = asset_updates.AssetUpdates
        with mock.patch.object(asset_updates, "updates_file", lambda: where), \
                mock.patch("hoard.downloader.cmd_sync", lambda cfg, args: report), \
                mock.patch.object(job, "on_download_done", lambda: None):
            job._download(["gumroad"], None, None, check=True, items=["gumroad:1"])
        data = real(where).load()
        self.assertIn(other, data["items"], "Fox Base's update is still listed")
        self.assertEqual(data["checked"], {}, "and Gumroad doesn't count as checked")


class StopAfterAMove(IsolatedTestCase):

    def test_stop_once_its_moved_lets_it_finish(self):
        """Stop pressed after a move had gone through (while the catalog was rebuilt) said "Nothing was moved",
        with the files already in the other folder and the catalog not rebuilt."""
        from unittest import mock
        from hoard import downloader as dl
        job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        rebuilt = []

        def move(cfg, root, key, to, progress=None, committed=None, places=None):
            common.log("Moving Rusk: 1 of 1")
            committed()
            job.stop.set()               # Stop, as the catalog is rebuilt
            common.log("Rebuilding the catalog")
            rebuilt.append(True)
            return {"name": "Rusk", "files": 1, "bytes": 3, "to": 1}
        job._job_thread = threading.get_ident()
        with mock.patch.object(dl, "move_product", move), mock.patch.object(job, "on_download_done", lambda: None):
            job._move({"key": "booth:rusk", "to": 1, "name": "Rusk"})
        self.assertEqual(rebuilt, [True])
        self.assertNotIn("Nothing was moved", job.state["message"])


class SameButtonAgain(IsolatedTestCase):

    def test_a_relabelled_page_never_saves_another_file_as_this_one(self):
        """A store page that re-renders between listing its buttons and clicking one: a file whose button is gone
        isn't swapped for whichever button is now in its place (that file was saved under this one's record, and
        this one was never downloaded)."""
        from types import SimpleNamespace
        from unittest import mock
        listings = [[{"idx": 0, "label": "Avatar.zip"}, {"idx": 1, "label": "Textures.zip"}],
                    [{"idx": 0, "label": "Something else.zip"}, {"idx": 1, "label": "Textures.zip"}]]
        asked, clicked = [], []

        def evaluate(js, arg=None):   # the first listing, then the page as it is after re-rendering
            asked.append(1)
            return listings[0] if len(asked) == 1 else listings[1]
        page = SimpleNamespace(url="https://jinxxy.com/item", is_closed=lambda: False, evaluate=evaluate)
        folder = Path(tempfile.mkdtemp())

        def click(ctx, page, idx, timeout_s):
            clicked.append(idx)
            return SimpleNamespace(suggested_filename=f"file{idx}.zip", page=page)

        def saved(dl, folder_, fname):
            (folder_ / fname).write_bytes(b"x")
        report = downloader.Report(retries=0)
        rec = {"files": {}}
        man = SimpleNamespace(checkpoint=lambda: None)
        with mock.patch.object(downloader, "click_download", click), \
                mock.patch.object(downloader, "wait_for_browser_download", lambda dl, fname: None), \
                mock.patch.object(downloader, "save_browser_download", saved), \
                mock.patch.object(downloader, "close_if_popup", lambda *a: None), \
                common.capture_log(lambda line: None):
            downloader.download_by_clicking(None, page, "https://jinxxy.com/item", rec, folder, "Jinxxy", ["jinxxy.com"], 5,
                                            "Item", "Kitsu", man, SimpleNamespace(dry_run=False), report)
        self.assertEqual(clicked, [1], "only Textures.zip's own button")
        self.assertEqual([f["path"] for f in rec["files"].values()], ["file1.zip"], "Textures.zip, under its own record")
        self.assertTrue(any("no longer on the page" in f for f in report.failed), report.failed)


@needs("playwright")
class ForceStopInstall(IsolatedTestCase):

    def test_a_stop_that_comes_as_the_download_starts(self):
        """Force stop just before the browser download starts (nothing to end yet): it's ended as it starts."""
        import threading as th
        from unittest import mock
        from hoard import setup
        killed = []

        class Proc:
            stdout = mock.Mock(read=lambda n: b"")
            def kill(self):
                killed.append(True)
            def wait(self):
                return -9 if killed else 0
        stop = th.Event()
        stop.set()
        with mock.patch.object(setup.subprocess, "Popen", lambda *a, **k: Proc()), \
                mock.patch("playwright._impl._driver.compute_driver_executable", lambda: ("node", "cli.js")), \
                mock.patch("playwright._impl._driver.get_driver_env", lambda: {}), \
                mock.patch.object(setup, "use_browsers_folder", lambda: None):
            with self.assertRaises(RuntimeError):
                setup.install_browser(lambda line: None, stop=stop)
        self.assertEqual(killed, [True])
        self.assertEqual(setup._installing, [], "let go of")


class BrowserInstallFails(IsolatedTestCase):
    """T-SETUP-1: when Hoard's browser doesn't download, the setup assistant can say why."""

    def test_a_failed_download_keeps_the_installers_own_words_for_why(self):
        """The job carries Hoard's explanation and, beside it, the installer's line that names the error (it was only
        in the log, so the assistant had nothing to show but a toast behind it)."""
        import contextlib
        import io
        from unittest import mock
        from hoard import diagnostics

        def fails(progress, stop=None):
            for line in ("Downloading Chromium 131.0 from https://example.invalid/chromium.zip",
                         "Error: getaddrinfo ENOTFOUND example.invalid", "    at whatever (node:internal)"):
                progress(line)
            raise RuntimeError("the browser download didn't finish. Check your connection and try again.")
        job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        with mock.patch.object(jobs, "install_browser", fails), \
                mock.patch.object(diagnostics, "record_note", lambda **kw: {}), \
                contextlib.redirect_stdout(io.StringIO()):
            job._install_browser([])
        self.assertEqual(job.state["error"], "The browser download didn't finish. Check your connection and try again.")
        self.assertEqual(job.state["reason"], "Error: getaddrinfo ENOTFOUND example.invalid")
        self.assertIn("reason", server.public_job(job.state), "and the page is given it")

    def test_the_reason_is_the_last_line_that_names_an_error(self):
        from hoard import setup
        self.assertEqual(setup.install_reason(["a", "Failed to install browsers", "Error: no space left", "  at x"]),
                         "Error: no space left")
        self.assertEqual(setup.install_reason(["Downloading", "", "  half way  "]), "half way", "or else the last it said")
        self.assertEqual(setup.install_reason([]), "")
        self.assertEqual(len(setup.install_reason(["Error: " + "x" * 1000])), 300)


class ChosenFiles(IsolatedTestCase):
    """Choosing what to download, file by file: what the page sends, and what the downloader leaves out."""

    def test_only_whats_well_formed_is_kept(self):
        self.assertIsNone(server.chosen_files(None))
        self.assertIsNone(server.chosen_files(["gumroad:x"]))
        got = server.chosen_files({"gumroad:x": {"shown": ["a.zip", 5, "", "b.zip"], "chosen": ["a.zip", None]},
                                   7: {"shown": ["c"]}, "booth:y": ["a list"], "booth:z": {"shown": []}, "x" * 401: {"shown": ["d"]}})
        self.assertEqual(got, {"gumroad:x": {"shown": ["a.zip", "b.zip"], "chosen": ["a.zip"]}})
        self.assertIsNone(server.chosen_files({"booth:x": {"all": True}}), "only files named: never all of a product")
        # Download everything: what was listed, all ticked. Those are no longer left out; a file an update didn't
        # list (left out before) still is (issue #225)
        self.assertEqual(server.remember_choice({"booth:x": {"x.psd", "x (Quest).zip"}, "booth:z": {"z.psd"}},
                                                {"booth:x": {"shown": ["x.psd", "x v2.zip"], "chosen": ["x.psd", "x v2.zip"]}}),
                         {"booth:x": ["x (Quest).zip"], "booth:z": ["z.psd"]})
        # one a rule leaves out isn't remembered as your choice: the rule keeps it out (and gives it back if it goes)
        self.assertEqual(server.remember_choice({}, {"booth:x": {"shown": ["x.psd", "x.zip", "x (Quest).zip"], "chosen": ["x.zip"]}},
                                                [{"store": "all", "kind": "layered"}]), {"booth:x": ["x (Quest).zip"]})

    def test_the_downloader_leaves_out_what_wasnt_chosen(self):
        from types import SimpleNamespace
        report = downloader.Report()
        pick = {"shown": {"Rusk.zip", "Rusk (Quest).zip"}, "chosen": {"Rusk.zip"}}
        args = SimpleNamespace(dry_run=False, files={tags.tag_key("booth", "Rusk"): pick})
        with common.capture_log(lambda line: None):
            self.assertFalse(downloader.left_out(args, report, "booth", "Rusk", "Rusk.zip"))
            self.assertTrue(downloader.left_out(args, report, "booth", "Rusk", "Rusk (Quest).zip"))
            self.assertFalse(downloader.left_out(args, report, "booth", "Mochi", "Mochi.zip"), "not narrowed down: all of it")
            # the audit's case: "Rusk (PC)" makes the same key as "Rusk", but its files weren't in the list: all of them
            self.assertEqual(tags.tag_key("booth", "Rusk (PC)"), tags.tag_key("booth", "Rusk"))
            self.assertFalse(downloader.left_out(args, report, "booth", "Rusk (PC)", "Rusk PC.zip"))
            self.assertFalse(downloader.left_out(args, report, "booth", "Rusk", "Rusk 1.1.zip"), "a file added since: downloaded")
            # a chosen Jinxxy item whose page names it differently: matched by its library name too
            jx = SimpleNamespace(dry_run=False, files={tags.tag_key("jinxxy", "Foo Hoodie"): {"shown": {"a"}, "chosen": set()}})
            self.assertTrue(downloader.left_out(jx, report, "jinxxy", "Foo Hoodie [PC/Quest] v2 extra", "a", "Foo Hoodie"))
        self.assertEqual(report.skipped[0], "Booth: Rusk / Rusk (Quest).zip - left out, as you chose")
        check = SimpleNamespace(dry_run=True, files=args.files)
        self.assertFalse(downloader.left_out(check, report, "booth", "Rusk", "Rusk (Quest).zip"), "a check sees every file")
        self.assertFalse(downloader.left_out(SimpleNamespace(dry_run=False), report, "booth", "Rusk", "x"), "the command line")

    def test_the_pages_know_the_kinds_of_file_hoard_does(self):
        """Issue #425: each kind of file Hoard leaves out by a rule is a kind the pages name (what a product contains,
        and Settings' rules), with the same ends to its files' names; PawPaint's projects are one of them."""
        js = (REPO / "hoard" / "web" / "shared.js").read_text(encoding="utf-8")
        table = js[js.index("const CONTENT_KINDS = ["):js.index("// A file's kind")]
        contents = {k: tuple(json.loads("[" + ends + "]")) for k, ends in re.findall(r'\["(\w+)", \[([^\]]*)\]', table)}
        rules = js[js.index("const FILE_KINDS = {"):js.index("const RULE_STORES")]
        for kind, (label, ends) in downloader.FILE_KINDS.items():
            self.assertIn(kind, contents, kind)
            self.assertTrue(set(contents[kind]) <= set(ends), kind)
            self.assertRegex(rules, r"\b%s: \"" % kind, kind)
        self.assertEqual(contents["pawpaint"], (".pawpaint",))
        self.assertEqual(downloader.FILE_KINDS["pawpaint"], ("PawPaint projects", (".pawpaint",)))
        rule = downloader.file_rules({"file_rules": [{"store": "all", "kind": "pawpaint"}]})
        self.assertEqual(downloader.ruled_out(rule, "booth", "Rusk.PawPaint"), "PawPaint projects")
        self.assertIsNone(downloader.ruled_out(rule, "booth", "Rusk.spp"))

    def test_a_rule_leaves_psds_out_of_every_download(self):
        """Issue #225: a rule to leave out layered images (PSDs) keeps them out of every store's downloads; a file you
        ticked for this download wins; a file you left out of a product before stays out; a check sees them all."""
        from types import SimpleNamespace
        rules = downloader.file_rules({"file_rules": [{"store": "all", "kind": "layered"}, {"store": "gumroad", "words": "quest"}]})
        args = SimpleNamespace(dry_run=False, rules=rules, remembered={tags.tag_key("itch", "Tail Pack"): {"Tail.blend"}},
                               files={tags.tag_key("booth", "Rusk"): {"shown": {"Rusk.psd"}, "chosen": {"Rusk.psd"}}})
        report = downloader.Report()
        with common.capture_log(lambda line: None):
            for store in ("booth", "gumroad", "jinxxy", "itch"):
                self.assertTrue(downloader.left_out(args, report, store, "Fox Ears", "textures/Fox Ears.PSD"), store)
                self.assertFalse(downloader.left_out(args, report, store, "Fox Ears", "Fox Ears.unitypackage"), store)
            self.assertTrue(downloader.left_out(args, report, "gumroad", "Fox Ears", "Fox Ears (Quest).zip"))
            self.assertFalse(downloader.left_out(args, report, "booth", "Fox Ears", "Fox Ears (Quest).zip"), "Gumroad's rule")
            self.assertFalse(downloader.left_out(args, report, "booth", "Rusk", "Rusk.psd"), "ticked for this download")
            self.assertTrue(downloader.left_out(args, report, "itch", "Tail Pack", "Tail.blend"), "left out before")
        self.assertEqual(report.skipped[0], "Booth: Fox Ears / textures/Fox Ears.PSD - left out by your rule (Layered images)")
        self.assertIn("Itch.io: Tail Pack / Tail.blend - left out, as you chose before".lower(), [s.lower() for s in report.skipped])
        self.assertFalse(downloader.left_out(SimpleNamespace(dry_run=True, rules=rules), report, "booth", "Fox", "Fox.psd"),
                         "a check for updates sees every file")
        # Download everything for an update: what it listed, all ticked, comes whatever a rule says; what it didn't
        # list (left out before, or by a rule) stays out
        everything = SimpleNamespace(dry_run=False, rules=rules, remembered=args.remembered,
                                     files={tags.tag_key("itch", "Tail Pack"): {"shown": {"Tail v2.psd"}, "chosen": {"Tail v2.psd"}}})
        with common.capture_log(lambda line: None):
            self.assertFalse(downloader.left_out(everything, report, "itch", "Tail Pack", "Tail v2.psd"), "Download everything")
            self.assertTrue(downloader.left_out(everything, report, "itch", "Tail Pack", "Tail.blend"), "not listed: left out before")
            self.assertTrue(downloader.left_out(everything, report, "itch", "Tail Pack", "Tail.psd"), "not listed: the rule")

    def test_a_file_you_left_out_is_not_an_update(self):
        """Issue #446: a check for updates doesn't list a file you left out of a product (chose not to download, or a
        rule leaves out), new or changed; one new on the store that you haven't said no to is, and so is a changed one
        you have."""
        from types import SimpleNamespace
        rules = downloader.file_rules({"file_rules": [{"store": "all", "kind": "layered"}]})
        args = SimpleNamespace(dry_run=True, rules=rules, remembered={tags.tag_key("booth", "Jex"): {"Jex SPP.zip"}})
        report = downloader.Report()
        had = {"files": {"Jex.unitypackage": {}}}
        said = []
        with common.capture_log(said.append):
            downloader.would_get(args, report, "booth", had, "Jex", "Kuda", "Jex SPP.zip", False)   # left out before
            downloader.would_get(args, report, "booth", had, "Jex", "Kuda", "Jex.psd", False)   # a rule
            downloader.would_get(args, report, "booth", had, "Jex", "Kuda", "Jex v2.unitypackage", False)   # new
            downloader.would_get(args, report, "booth", had, "Jex", "Kuda", "Jex.psd", True)   # changed, but a rule's
            downloader.would_get(args, report, "booth", had, "Jex", "Kuda", "Jex.unitypackage", True)   # changed since
        self.assertEqual([(a["file"], a["kind"]) for a in report.available],
                         [("Jex v2.unitypackage", "new"), ("Jex.unitypackage", "changed")],
                         "one left out isn't an update even changed: Update leaves it out as a download does")
        self.assertFalse([s for s in said if "would" in s and ("SPP" in s or ".psd" in s)], "nor said to be one")
        self.assertTrue([s for s in said if "not an update (left out, as you chose before): Jex SPP.zip" in s])
        report = downloader.Report()   # (no choices or rules: every new file is one)
        with common.capture_log(lambda line: None):
            downloader.would_get(SimpleNamespace(dry_run=True), report, "booth", had, "Jex", "Kuda", "Jex SPP.zip", False)
        self.assertEqual([a["file"] for a in report.available], ["Jex SPP.zip"])

    def test_a_listing_is_found_by_the_name_it_was_asked_for(self):
        """Choose files on a Jinxxy item whose page names it differently from your library: what it lists is filed
        under both names, so the page asking by its library name finds it."""
        from types import SimpleNamespace
        report = downloader.Report()
        args = SimpleNamespace(listing=True)
        with common.capture_log(lambda line: None):
            downloader.would_get(args, report, "jinxxy", {}, "Foo Hoodie [PC/Quest] v2", "Kitsu", "Main package", False,
                                 also="Foo Hoodie")
            downloader.would_get(args, report, "jinxxy", {}, "Foo Hoodie [PC/Quest] v2", "Kitsu", "Textures", False,
                                 also="Foo Hoodie")
        self.assertEqual(report.listed[tags.tag_key("jinxxy", "Foo Hoodie")]["files"], ["Main package", "Textures"])
        self.assertIs(report.listed[tags.tag_key("jinxxy", "Foo Hoodie")], report.listed[tags.tag_key("jinxxy", "Foo Hoodie [PC/Quest] v2")])

    def test_reading_what_products_have(self):
        """Issue #225: the task that reads what products have, to choose from: every file not on disk, and no
        update noted; a product it couldn't find on its store is answered all the same, with nothing read."""
        from unittest import mock
        rusk, gone = tags.tag_key("booth", "Rusk"), tags.tag_key("booth", "Gone")
        job = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        seen = []

        def sync(cfg, args):
            seen.append(args)
            report = downloader.Report()
            downloader.would_get(args, report, "booth", {"files": {"Rusk.zip": {}}}, "Rusk", "Kitsu", "Rusk (Quest).zip", False)
            downloader.would_get(args, report, "booth", {"files": {"Rusk.zip": {}}}, "Rusk", "Kitsu", "Rusk.zip", True)
            downloader.would_get(args, report, "booth", {}, "Rusk", "Kitsu", "Rusk.zip", False)
            self.assertEqual(report.available, [], "not an update")
            return report
        with mock.patch("hoard.downloader.cmd_sync", sync), mock.patch.object(job, "on_download_done", lambda: None), \
                mock.patch("hoard.asset_updates.AssetUpdates", side_effect=AssertionError("no check recorded")), \
                common.capture_log(lambda line: None):
            job._download(["booth"], None, [rusk, gone], check=True, listing=True)
        self.assertTrue(seen[0].listing and seen[0].dry_run)
        self.assertEqual(seen[0].keys, {rusk, gone})
        self.assertEqual({k: (v["files"], v["read"]) for k, v in job.listed.items()},
                         {rusk: (["Rusk (Quest).zip", "Rusk.zip"], True), gone: ([], False)})
        self.assertEqual(job.state["message"], "Read what 2 products have, to choose from.")


class TasksAPI(IsolatedTestCase):
    """The Tasks window's server side: GET /api/tasks, taking jobs off the queue, and hidden products' names kept
    out of job logs while the hidden library is locked."""

    def test_background_tasks_can_pause_resume_and_stop(self):
        self.srv.scheduler.add("test-reader", "Reading packages", lambda context: None, delay=3600)
        status, tasks = self.call("GET", "/api/tasks")
        self.assertEqual(status, 200)
        self.assertTrue(any(task["id"] == "test-reader" for task in tasks["background"]))
        for action, expected in (("pause", "paused"), ("stop", "stopped")):
            status, result = self.call("POST", "/api/tasks/background", {"id": "test-reader", "action": action})
            self.assertEqual(status, 200)
            self.assertEqual(next(task for task in result["background"] if task["id"] == "test-reader")["status"], expected)
        self.assertEqual(self.call("POST", "/api/tasks/background", {"id": "missing", "action": "pause"})[0], 400)
        self.assertEqual(self.call("POST", "/api/tasks/background", {"id": "test-reader", "action": "resume"})[0], 200)

    def test_force_stop_ends_any_task_now(self):
        """Force stop, in Tasks: any task (Stop only reaches downloads, syncs and checks), ended at once by closing
        its store browser. It's kept in Tasks as stopped, not failed: the closed browser wasn't the store's fault."""
        from unittest import mock
        ended = []

        def refresh(stores, skip_imported=False):
            self.srv.jobs._set(task="refresh", message="Reading Booth")
            for _ in range(500):   # reading the store, in its browser, until that browser is closed
                if ended:
                    raise RuntimeError("Target page, context or browser has been closed")
                time.sleep(0.01)
        with mock.patch.object(self.srv.jobs, "_refresh", refresh), \
                mock.patch.object(jobs, "end_browsers", lambda: ended.append(True) or 1), \
                mock.patch.object(jobs, "stop_install", lambda: None):
            self.assertEqual(self.srv.jobs.start("refresh", ["booth"]), "started")
            for _ in range(3000):
                if self.srv.jobs.state.get("message") == "Reading Booth":
                    break
                time.sleep(0.01)
            self.assertEqual(self.call("POST", "/api/cancel", {})[1], {"ok": False}, "Stop can't reach a refresh")
            self.assertEqual(self.call("POST", "/api/force-stop", {}), (200, {"ok": True}))
            for _ in range(1500):
                if not self.srv.jobs.state["running"]:
                    break
                time.sleep(0.02)
        self.assertEqual(ended, [True], "its browser closed at once, not after Stop's 20 seconds")
        last = self.call("GET", "/api/tasks")[1]["history"][0]
        self.assertEqual(last["outcome"], "stopped")
        self.assertTrue(last["message"].startswith("Force stopped."), last["message"])
        self.assertNotIn("error", self.srv.lib.data["stores"].get("booth", {}) or {}, "not counted against the store")
        self.assertEqual(self.call("POST", "/api/force-stop", {})[1], {"ok": False}, "nothing running")

    def test_whats_new(self):
        """What's new, in the app: the changelog, betas left out unless asked for."""
        from hoard import __version__, changelog
        released = self.call("GET", "/api/changelog")[1]
        self.assertEqual(released["version"], __version__)
        self.assertTrue(released["releases"], "the changelog is there")
        self.assertFalse(any(r["beta"] for r in released["releases"]))
        with_betas = self.call("GET", "/api/changelog?betas=1")[1]["releases"]   # (betas themselves: the stand-in below)
        self.assertEqual(with_betas[0]["version"], __version__, "newest first: this version's changes on top")
        self.assertNotIn("<script", "".join(r["html"] for r in with_betas))
        from unittest import mock
        with mock.patch.object(changelog, "changelog_file", lambda: Path(tempfile.mkdtemp()) / "missing.md"):
            self.assertEqual(changelog.whats_new(True), [], "no changelog: nothing, not an error")
        fake = Path(tempfile.mkdtemp()) / "CHANGELOG.md"
        fake.write_text("# Changelog\n\n## Unreleased\n\n- Still being developed.\n\n## 1.1.0-beta.1\n\n- <b>Soon</b>\n\n## 1.0.0\n\n- **Out.**\n", "utf-8")
        with mock.patch.object(changelog, "changelog_file", lambda: fake):
            self.assertEqual([r["version"] for r in changelog.whats_new(False)], ["1.0.0"])
            beta = changelog.whats_new(True)[0]
            self.assertTrue(beta["beta"])
            self.assertIn("&lt;b&gt;Soon&lt;/b&gt;", beta["html"], "escaped, never markup of its own")

    def setUp(self):
        from unittest import mock
        self.srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        self.srv.jobs.history = []   # only this test's
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        self.gate = threading.Event()
        self.addCleanup(self.gate.set)

        def fake(stores, only, keys=None, check=False, **_kw):
            self.srv.jobs._set(message=f"[Booth] Kitsu Studio / {only}", log=[f"    saved: {only}.zip"])
            self.gate.wait(10)
        patch = mock.patch.object(self.srv.jobs, "_download", fake)
        patch.start()
        self.addCleanup(patch.stop)
        where = Path(tempfile.mkdtemp()) / "tasks.json"
        saving = mock.patch.object(jobs, "tasks_file", lambda: where)
        saving.start()
        self.addCleanup(saving.stop)

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: self.srv.key})
        r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
        return r.status, data

    def test_queue_and_tasks(self):
        self.assertEqual(self.call("POST", "/api/download", {"stores": ["booth"], "only": "Rusk"}), (202, {"ok": True, "queued": False}))
        status, answer = self.call("POST", "/api/download", {"stores": ["gumroad"], "only": "Mochi"})
        self.assertEqual((status, answer), (202, {"ok": True, "queued": True}))
        self.assertEqual(self.call("POST", "/api/download", {"stores": ["gumroad"], "only": "Mochi"})[0], 409, "already waiting")
        status, tasks = self.call("GET", "/api/tasks")
        self.assertEqual(tasks["current"]["label"], 'Download: Booth ("Rusk")')
        self.assertEqual([q["label"] for q in tasks["queue"]], ['Download: Gumroad ("Mochi")'])
        self.assertEqual(self.call("POST", "/api/queue/remove", {"id": tasks["queue"][0]["id"]}), (200, {"ok": True}))
        self.gate.set()
        for _ in range(600):
            if not self.srv.jobs.state["running"]:
                break
            time.sleep(0.05)
        history = self.call("GET", "/api/tasks")[1]["history"]
        self.assertEqual([h["label"] for h in history], ['Download: Booth ("Rusk")'])
        self.assertEqual(self.call("POST", "/api/tasks/clear", {}), (200, {"ok": True}))
        self.assertEqual(self.call("GET", "/api/tasks")[1]["history"], [])

    def test_hidden_names_stay_out_of_job_logs(self):
        from hoard import marks, tags
        store = marks.MarkStore(Path(tempfile.mkdtemp()) / "marks.json")
        store.set_pin("4821")
        from unittest import mock
        patch = mock.patch.object(server, "MarkStore", lambda: store)
        patch.start()
        self.addCleanup(patch.stop)
        with self.srv.lib.lock:
            self.srv.lib.data["items"] = [library.item("booth", "1", name="Secret Suit", creator="Kitsu Studio")]
        store.change("hidden", {tags.tag_key("booth", "Secret Suit")}, True)
        self.srv.jobs.start("download", ["booth"], only="Secret Suit")
        for _ in range(100):
            if "Secret Suit" in (self.srv.jobs.state.get("message") or ""):
                break
            time.sleep(0.02)
        job = self.call("GET", "/api/status")[1]["job"]
        self.assertNotIn("Secret Suit", json.dumps(job))
        self.assertIn("a hidden item", job["message"])
        current = self.call("GET", "/api/tasks")[1]["current"]
        self.assertNotIn("Secret Suit", json.dumps(current["log"]) + current["message"])


class PageLayout(IsolatedTestCase):
    """How you left the pages (windows' places, the sidebar, tile sizes) is kept in config.json: the pages' own
    storage goes with the server's address, which is new each time Hoard starts."""

    def test_only_what_makes_sense_is_kept(self):
        cfg = config.load_config()
        change = server.apply_settings(cfg, {"ui": {
            "windows": {"tagPanel": {"x": 120, "y": 80.5, "w": 500, "h": True, "z": 9}, "evil": {"x": 1},
                        "stores": {"x": 99999}},
            "sections": {"creators": False, "your-tags": True, "x" * 60: False, "suggested": "no"},
            "side_folded": True, "tile_size": 200, "dl_tile_size": 9000, "other": 1}})
        self.assertEqual(change["ui"], {"windows": {"tagPanel": {"x": 120, "y": 80.5, "w": 500}, "stores": {}},
                                        "sections": {"creators": False, "your-tags": True},
                                        "side_folded": True, "tile_size": 200})
        config.deep_merge(cfg, change)
        config.deep_merge(cfg, server.apply_settings(cfg, {"ui": {"windows": {"stores": {"x": 10, "y": 20}}}}))
        shown = server.ui_settings(cfg)
        self.assertEqual(shown["windows"], {"tagPanel": {"x": 120, "y": 80.5, "w": 500}, "stores": {"x": 10, "y": 20}},
                         "one window's move doesn't forget the others")
        self.assertEqual(server.ui_settings({"ui": "junk"}), {"windows": {}, "sections": {}})
        # the sort, one for both pages: only one of theirs
        self.assertEqual(server.apply_settings(cfg, {"ui": {"sort": "added"}})["ui"], {"sort": "added"})
        self.assertEqual(server.apply_settings(cfg, {"ui": {"sort": "price"}})["ui"], {})
        # the sets you added to last (issue #228): set ids only, ten at most
        self.assertEqual(server.apply_settings(cfg, {"ui": {"recent_sets": ["a1", "../x", 5, "b2"] + ["c"] * 20}})["ui"],
                         {"recent_sets": ["a1", "b2"] + ["c"] * 8})
        self.assertNotIn("ui", [k for k in server.JOB_SETTINGS], "saved even while a job runs")


class WrongBehaviour(IsolatedTestCase):
    """Fixes from the October 2026 audit (section 5): each did something other than what it says it does."""

    def setUp(self):
        self.srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, method, path, body=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: self.srv.key})
        r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
        return r.status, data

    def test_download_new_leaves_out_stores_switched_off(self):
        from unittest import mock
        started = []
        self.srv.cfg["gumroad"] = {**self.srv.cfg["gumroad"], "enabled": False}
        with mock.patch.object(self.srv.jobs, "start", lambda task, stores, **kw: started.append((task, stores, kw)) or "started"):
            self.assertEqual(self.call("POST", "/api/download", {"stores": ["booth", "gumroad", "jinxxy"]})[0], 202)
            self.assertEqual(started[-1][1], ["booth"], "(nor Jinxxy, which Hoard no longer reaches: 5.2.1)")
            self.call("POST", "/api/download", {"stores": ["gumroad"], "keys": ["gumroad:hoodie"]})
            self.assertEqual(started[-1][1], ["gumroad"], "a product you chose is downloaded, wherever it is")
            self.assertEqual(self.call("POST", "/api/check-updates", {"stores": ["gumroad"]}),
                             (400, {"error": "No stores are switched on in Settings."}))

    def test_migrate_waits_for_a_running_job(self):
        self.srv.jobs.state["running"] = True
        try:
            status, data = self.call("POST", "/api/setup/migrate", {"folder": str(Path(tempfile.mkdtemp()))})
        finally:
            self.srv.jobs.state["running"] = False
        self.assertEqual(status, 409, data)

    def test_the_address_it_opens_is_where_it_listens(self):
        self.assertEqual(server._reach("127.0.0.1"), "127.0.0.1")
        self.assertEqual(server._reach("0.0.0.0"), "127.0.0.1")
        self.assertEqual(server._reach("192.168.1.20"), "192.168.1.20")
        self.assertEqual(server._reach("fd00::5"), "[fd00::5]")

    def test_stop_while_the_routine_checks_for_updates(self):
        """Stop in the routine's last step ends it as stopped, keeping nothing it half found."""
        from unittest import mock
        cfg = {**config.load_config(), "setup_done": True}
        runner = jobs.Jobs(cfg, library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        asked = []
        runner.find_choices = lambda: asked.append(True) or {"new": 1, "updates": 0}
        jobs.save_routine(found=None)

        def stopped(stores, only, keys=None, check=False, **k):   # what _download does on Stop: says so, Stop used up
            runner._set(message="Stopped checking for updates.")
            return False
        with mock.patch.object(runner, "_refresh", lambda stores, **k: []), \
                mock.patch.object(runner, "_verify", lambda stores, fresh=False: "All fine."), \
                mock.patch.object(runner, "_download", stopped), \
                mock.patch.object(jobs, "tasks_file", lambda: Path(tempfile.mkdtemp()) / "tasks.json"):
            runner.start("routine", ["booth"], scheduled=True)
            for _ in range(1500):
                if not runner.state["running"]:
                    break
                time.sleep(0.02)
        self.assertEqual(asked, [])
        self.assertIsNone(jobs.routine_record()["found"])
        self.assertEqual(runner.history[-1]["outcome"], "stopped")

    def test_one_projects_revoked_download_key_is_not_a_refused_api_key(self):
        from hoard import itch
        self.assertFalse(itch._refuses_api_key("invalid download key"))
        self.assertFalse(itch._refuses_api_key("this upload's key has been revoked"))
        self.assertTrue(itch._refuses_api_key("invalid key"))
        self.assertTrue(itch._refuses_api_key("Invalid API key"))
        self.assertTrue(itch._refuses_api_key("authentication required"))

    def test_playwright_missing_is_an_error_not_an_exit(self):
        from unittest import mock
        from hoard import browser
        import builtins
        real = builtins.__import__

        def no_playwright(name, *a, **k):
            if name.startswith("playwright"):
                raise ImportError(name)
            return real(name, *a, **k)
        with mock.patch.object(builtins, "__import__", no_playwright):
            with self.assertRaises(browser.PlaywrightMissing):
                browser._playwright()

    def test_reading_itch_alone_starts_no_browser(self):
        from unittest import mock
        runner = jobs.Jobs(config.load_config(), library.Library(Path(tempfile.mkdtemp()) / "library.json"))
        with mock.patch.object(jobs, "_playwright", side_effect=AssertionError("no browser for itch.io")), \
                mock.patch.object(jobs, "reachable", lambda store: True), \
                common.capture_log(lambda line: None):
            try:
                runner._refresh(["itch"])
            except AssertionError:
                raise
            except Exception:  # noqa: BLE001 - reading itch.io itself fails here (no key); only the browser matters
                pass

    def test_projects_find_downloads_in_another_library_folder(self):
        from hoard import projects
        index = {"assets": [{"id": 4, "folder": "@1/Booth/Mochi/Rusk", "catalog_folder": "Booth/Mochi/Rusk",
                             "tag_key": "booth:rusk"}]}
        p = {"name": "World", "assets": [{"folder": "Booth/Mochi/Rusk", "name": "Rusk", "creator": "Mochi", "store": "booth",
                                          "status": "full"}], "credits": {"title": "", "style": "List"}}
        with mock_credits(projects):
            shown = projects.view([p], index, {})
        self.assertEqual(shown[0]["assets"][0]["download"], 4)

    def test_a_picture_another_product_uses_is_kept(self):
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        pic = "https://booth.pximg.net/a.jpg"
        lib.data["items"] = [{"store": "booth", "key": "1", "name": "Rusk", "thumbnail": pic},
                             {"store": "booth", "key": "2", "name": "Rusk (second copy)", "thumbnail": pic}]
        import hashlib
        library.THUMB_DIR.mkdir(parents=True, exist_ok=True)
        cached = library.THUMB_DIR / (hashlib.sha1(pic.encode()).hexdigest() + ".jpg")
        cached.write_bytes(b"jpg")
        lib.forget_products({tags.tag_key("booth", "Rusk (second copy)")} - {tags.tag_key("booth", "Rusk")} or {"booth:x"})
        lib.data["items"] = lib.data["items"][:1] + [{"store": "booth", "key": "2", "name": "Mochi", "thumbnail": pic}]
        lib.forget_products({tags.tag_key("booth", "Mochi")})
        self.assertTrue(cached.exists(), "Rusk still uses it")
        lib.forget_products({tags.tag_key("booth", "Rusk")})
        self.assertFalse(cached.exists())


def mock_credits(projects):
    """projects.view builds each credits list too; not what these tests look at."""
    from unittest import mock
    return mock.patch.object(projects, "credits_text", lambda p, s: "")


class BadInput(IsolatedTestCase):
    """Fixes from the October 2026 audit (section 6): bad input gets a 400, not a dropped connection; and what was
    made faster (section 7) still gives the same answers."""

    setUp = WrongBehaviour.setUp
    call = WrongBehaviour.call

    def raw(self, path, body: bytes, length: str):
        import socket
        with socket.create_connection(("127.0.0.1", self.srv.server_port), timeout=10) as sock:
            sock.sendall(f"POST {path} HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
                         f"{ACCESS_HEADER}: {self.srv.key}\r\nContent-Length: {length}\r\nConnection: close\r\n\r\n".encode() + body)
            return sock.recv(200).split(b" ", 2)[1]

    def test_a_negative_length(self):
        self.assertEqual(self.raw("/api/tags", b"{}", "-1"), b"400")

    def test_stores_that_arent_a_list_of_names(self):
        from unittest import mock
        with mock.patch.object(self.srv.jobs, "start", lambda *a, **k: "started"):
            for stores in ("booth", {"booth": 1}, 7):
                with self.subTest(stores=stores):
                    self.assertEqual(self.call("POST", "/api/download", {"stores": stores})[0], 400)
            self.assertEqual(self.call("POST", "/api/download", {"stores": [["booth"], {"x": 1}, "booth"]})[0], 202,
                             "what isn't a name is left out")
            status, data = self.call("POST", "/api/login", {"stores": ["itch", "booth"]})
            self.assertEqual(status, 400, "itch.io signs in with a key, never a browser window")
        started = []
        with mock.patch.object(self.srv.jobs, "start", lambda task, stores, **kw: started.append(kw) or "queued"):
            self.assertEqual(self.call("POST", "/api/login", {"stores": ["booth"], "refresh": False}), (202, {"ok": True, "queued": True}))
            self.call("POST", "/api/login", {"stores": ["booth"]})
            self.assertEqual([kw["then_refresh"] for kw in started], [False, True], "the setup assistant's sign-ins (#373)")
            self.assertEqual(self.call("POST", "/api/settings", {"stores": ["booth"]})[0], 400)

    def test_a_product_key_ends_where_it_ends(self):
        self.assertTrue(tags.TAG_KEY_RX.match("booth:rusk"))
        self.assertIsNone(tags.TAG_KEY_RX.match("booth:rusk\n"))

    def test_old_settings_that_arent_settings(self):
        from hoard import setup
        old = Path(tempfile.mkdtemp())
        (old / "asset_dl.py").write_text("# 1.x")
        (old / "config.json").write_text("[1, 2]")
        (old / "downloads").mkdir()
        config_file = Path(tempfile.mkdtemp()) / "config.json"
        said = setup.migrate_from(config.load_config(config_file), old, config_file, library.Library(Path(tempfile.mkdtemp()) / "l.json"))
        self.assertIn("downloads folder", said)

    def test_marks_are_read_again_once_changed(self):
        from hoard.marks import MarkStore
        store = MarkStore(Path(tempfile.mkdtemp()) / "marks.json")
        self.assertEqual(store.keys("removed"), frozenset())
        store.change("removed", {"booth:rusk"}, True)
        self.assertEqual(store.keys("removed"), {"booth:rusk"})
        mine = store.load()
        mine["removed"].add("booth:mochi")   # yours to change...
        self.assertEqual(store.keys("removed"), {"booth:rusk"}, "...without changing what was read")
        store.change("removed", {"booth:rusk"}, False)
        self.assertEqual(MarkStore(store.path).keys("removed"), frozenset())

    def test_one_cookie_free_session_for_other_sites(self):
        from hoard import egress
        store_sess = egress.session("Hoard test")
        anon = egress._anon_for(store_sess)
        self.assertIs(egress._anon_for(store_sess), anon, "made once, then reused")
        from http.cookiejar import Cookie
        import urllib.request
        request = urllib.request.Request("https://files.example/x")
        cookie = Cookie(0, "id", "1", None, False, "files.example", False, False, "/", False, True, None, False, None, None, {})
        self.assertFalse(anon.cookies._policy.set_ok(cookie, request), "keeps no cookie")
        self.assertEqual(anon.headers["User-Agent"], "Hoard test")

    def test_both_pages_share_one_script(self):
        shared = (REPO / "hoard" / "web" / "shared.js").read_text("utf-8")
        for page in ("library.html", "downloads.html"):
            served = server.page_source(page).decode("utf-8")
            self.assertNotIn("@include", served)
            self.assertIn("function makeWindow(", served, page)
            self.assertNotIn("function makeWindow(", (REPO / "hoard" / "web" / page).read_text("utf-8"), "only in shared.js")
        self.assertIn("function makeWindow(", shared)
