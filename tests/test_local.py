"""Issue #80: Local, your own packages beside what you bought: copied into Hoard, or listed where they are."""
from __future__ import annotations

import http.client
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from tests.isolation import IsolatedTestCase
from tests.installed import needs
from hoard import storage
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hoard import config, downloader, downloads, jobs, library, local, server  # noqa: E402
from hoard.downloader import Manifest  # noqa: E402
from hoard.safety import ACCESS_HEADER  # noqa: E402
from tests.browsing import menu  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False


def tree(folder: Path) -> dict:
    """Every file under folder, with its contents: to show nothing in it changed."""
    return {str(p.relative_to(folder)): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def _png(w: int, h: int) -> bytes:
    import struct
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + b"\x3c\x78\xc8" * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def http_get(srv, path: str) -> bytes:
    c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
    c.request("GET", path, headers={ACCESS_HEADER: srv.key})
    data = c.getresponse().read()
    c.close()
    return data


class LocalItems(IsolatedTestCase):

    def setUp(self):
        self.base = Path(tempfile.mkdtemp()).resolve()   # (Windows: the long form, as Hoard resolves it, not RUNNER~1)
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = self.base / "Hoard"
        self.root.mkdir()
        self.src = self.base / "My Textures"
        (self.src / "Skins").mkdir(parents=True)
        (self.src / "Textures.unitypackage").write_bytes(b"pkg")
        (self.src / "Skins" / "skin.png").write_bytes(b"png!")
        (self.src / "Thumbs.db").write_bytes(b"clutter")
        self.cfg = {**config.load_config(), "root": str(self.root)}
        self.addCleanup(storage.remove, downloader.integrity_file(), missing_ok=True)

    def catalog(self):
        return downloader.collect_catalog(self.cfg, self.root)[0]

    def test_a_copy_is_hoards(self):
        rec = local.add(self.cfg, self.root, str(self.src), note="A commission", copy=True)
        copy = self.root / "Local" / "You" / "My Textures"
        self.assertEqual(sorted(f["path"] for f in rec["files"].values()), ["Skins/skin.png", "Textures.unitypackage"])
        self.assertEqual((copy / "Skins" / "skin.png").read_bytes(), b"png!")
        self.assertTrue(all(len(f["sha256"]) == 64 for f in rec["files"].values()), "checked like a download")
        [entry] = self.catalog()
        self.assertEqual((entry["store"], entry["folder"], entry["note"]), ("Local", "Local/You/My Textures", "A commission"))
        self.assertNotIn("location", entry)
        (self.src / "Textures.unitypackage").write_bytes(b"changed")   # the original, changed later
        self.assertEqual((copy / "Textures.unitypackage").read_bytes(), b"pkg")
        (copy / "Skins" / "skin.png").write_bytes(b"evil")
        os.utime(copy / "Skins" / "skin.png", ns=(0, 1))
        self.assertEqual(len(downloader.check_integrity(self.root)["changed"]), 1, "a changed copy is noticed")
        done = local.remove(self.cfg, self.root, next(iter(downloader.Manifest(self.root / "Local").assets)))
        self.assertEqual(done, {"deleted": 2, "listed": False})
        self.assertFalse((self.root / "Local" / "You").exists())
        self.assertTrue((self.src / "Skins" / "skin.png").exists(), "your original is never touched")

    def test_listed_where_it_is_is_never_written(self):
        before = tree(self.src)
        rec = local.add(self.cfg, self.root, str(self.src), name="Working Folder", copy=False)
        self.assertEqual(rec["location"], str(self.src))
        [entry] = self.catalog()
        self.assertEqual((entry["store"], entry["location"]), ("Local", str(self.src)))
        downloader.build_catalog(self.cfg, self.root)
        index = downloads.build_index(self.root, self.catalog())
        [a] = index["assets"]
        self.assertEqual((a["linked"], a["missing"], len(a["files"])), (True, 0, 2))
        # its picture: a copy in Hoard's own folder, since only pictures in the downloads folder are shown
        self.assertEqual(a["thumb"], a["folder"] + "/_thumbnail.png")
        self.assertEqual((self.root / a["thumb"]).read_bytes(), b"png!")
        self.assertEqual(server.open_target(self.cfg, a["folder"]), self.src)
        self.assertEqual(server.open_target(self.cfg, a["folder"] + "/Skins/skin.png"), self.src / "Skins" / "skin.png")
        self.assertEqual(downloader.check_integrity(self.root)["files"], 0, "the routine checks leave it alone")
        self.assertEqual(downloader.delete_downloaded_files(self.cfg, self.root, {a["tag_key"]})["files"], 0)
        downloader.make_editable_copy({**self.cfg, "edits_root": str(self.base / "Edits")}, self.root, a["tag_key"])
        self.assertEqual(tree(self.src), before, "nothing in your folder was written, moved or deleted")
        (self.src / "new.txt").write_text("added later")
        key = next(iter(downloader.Manifest(self.root / "Local").assets))
        self.assertEqual(len(local.rescan(self.cfg, self.root, key)["files"]), 3)
        self.assertEqual(local.remove(self.cfg, self.root, key), {"deleted": 0, "listed": True})
        self.assertEqual(sorted(tree(self.src)), sorted(before) + ["new.txt"])
        self.assertFalse((self.root / "Local" / "_linked").exists(), "its picture goes with it")
        self.assertEqual(self.catalog(), [])

    def test_a_preview_picture_comes_first_and_a_rescan_follows_it(self):
        (self.src / "Preview.jpg").write_bytes(b"jpg!")
        local.add(self.cfg, self.root, str(self.src), copy=False)
        key = next(iter(downloader.Manifest(self.root / "Local").assets))
        own = self.root / "Local" / "_linked" / key
        self.assertEqual([p.name for p in own.glob("_thumbnail.*")], ["_thumbnail.jpg"])
        storage.remove(self.src / "Preview.jpg")
        local.rescan(self.cfg, self.root, key)
        self.assertEqual([p.name for p in own.glob("_thumbnail.*")], ["_thumbnail.png"], "the picture it had is gone, so another")

    def test_a_picture_hoard_for_blender_drew_stays(self):
        """Issue #773: it's in Hoard's folder for the item, where a rescan puts one of the item's own pictures. This one says what
        made it, so it's kept; and it goes with the item."""
        from hoard import targa
        said = b"tEXtSoftware\0Hoard for Blender"
        png = targa.png(2, [b"\1\2\3" * 2] * 2, 3)
        drawn = png[:33] + (len(said) - 4).to_bytes(4, "big") + said + b"\0\0\0\0" + png[33:]
        for copy in (False, True):
            with self.subTest(copy=copy):
                local.add(self.cfg, self.root, str(self.src), name="Working Folder", copy=copy)
                key, rec = next(iter(downloader.Manifest(self.root / "Local").assets.items()))
                own = self.root / "Local" / rec["folder"]
                for old in own.glob("_thumbnail.*"):
                    old.unlink()
                own.mkdir(parents=True, exist_ok=True)
                (own / "_thumbnail.png").write_bytes(drawn)
                if not copy:
                    local.rescan(self.cfg, self.root, key)
                self.assertEqual((own / "_thumbnail.png").read_bytes(), drawn)
                downloader.build_catalog(self.cfg, self.root)
                [a] = downloads.build_index(self.root, self.catalog())["assets"]
                self.assertEqual(a["thumb"], a["folder"] + "/_thumbnail.png", "it's its tile's")
                found = downloader.check_integrity(self.root)
                self.assertEqual((found["changed"], found["missing"]), ([], []))
                local.remove(self.cfg, self.root, key)
                self.assertFalse(own.exists())

    def test_a_picture_of_your_choosing(self):
        """Your own picture for an item's tile: kept in Hoard's own folder for it, never in yours; a rescan keeps it,
        taking it off brings back one of its own, and it goes with the item."""
        import base64
        self.addCleanup(shutil.rmtree, local.pictures_dir(), True)
        jpeg = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0" + b"0" * 40).decode()
        before = tree(self.src)
        listed = local.add(self.cfg, self.root, str(self.src), name="Working Folder", copy=False)
        key = next(iter(downloader.Manifest(self.root / "Local").assets))
        own = self.root / "Local" / listed["folder"]
        self.assertEqual([p.name for p in own.glob("_thumbnail.*")], ["_thumbnail.png"], "one of its own, to begin with")
        local.choose_picture(self.cfg, self.root, key, jpeg)
        self.assertEqual([p.name for p in own.glob("_thumbnail.*")], ["_thumbnail.jpg"])
        local.rescan(self.cfg, self.root, key)
        self.assertEqual([p.name for p in own.glob("_thumbnail.*")], ["_thumbnail.jpg"], "a rescan keeps the one you chose")
        self.assertEqual(local.chosen_folders(self.root), {"Local/" + listed["folder"]})
        [a] = downloads.build_index(self.root, self.catalog())["assets"]
        self.assertTrue(a["thumb"].endswith("/_thumbnail.jpg") and a["thumb_v"], "a new picture is a new address")
        local.choose_picture(self.cfg, self.root, key, None)
        self.assertEqual([p.name for p in own.glob("_thumbnail.*")], ["_thumbnail.png"], "one of its own again")
        self.assertEqual(local.chosen_folders(self.root), set())
        self.assertEqual(tree(self.src), before, "nothing of yours is written")
        # a copy in Hoard: the picture beside it, never taken for a changed file, and gone with it
        copy = local.add(self.cfg, self.root, str(self.src), copy=True)
        key = next(k for k in downloader.Manifest(self.root / "Local").assets if k != own.name)
        for bad, why in (("data:image/webp;base64," + base64.b64encode(b"RIFF0000WEBPVP8 ").decode(), "PNG or JPEG"),
                         ("data:image/svg+xml;base64," + base64.b64encode(b"<svg/>").decode(), "PNG, JPEG or WebP"),
                         ("not a picture", "isn't a picture")):
            with self.assertRaises(ValueError) as e:
                local.choose_picture(self.cfg, self.root, key, bad)
            self.assertIn(why, str(e.exception))
        local.choose_picture(self.cfg, self.root, key, jpeg)
        folder = self.root / "Local" / copy["folder"]
        self.assertTrue((folder / "_thumbnail.jpg").is_file())
        self.assertEqual(downloader.check_integrity(self.root)["changed"], [])
        local.remove(self.cfg, self.root, key)
        self.assertFalse(folder.exists(), "its picture went with it")
        self.assertEqual(list(local.pictures_dir().glob(key + ".*")), [])

    def test_only_a_manifest_hoard_sealed_names_a_folder(self):
        local.add(self.cfg, self.root, str(self.src), copy=False)
        mpath = self.root / "Local" / "_manifest.json"
        raw = json.loads(mpath.read_text("utf-8"))
        for rec in raw["assets"].values():
            rec["location"] = str(self.base)   # somewhere else, written by something other than Hoard
        mpath.write_text(json.dumps(raw), "utf-8")
        self.assertTrue(all("location" not in e for e in self.catalog()))
        booth = self.root / "Booth"
        booth.mkdir()
        (booth / "_manifest.json").write_text(json.dumps({"assets": {"1": {"name": "X", "creator": "Y", "folder": "Y/X",
                                                          "location": str(self.src), "files": {}}}}), "utf-8")
        self.assertNotIn("location", downloader.Manifest(booth).assets["1"], "only Local items have a place of their own")

    def test_what_can_be_added(self):
        for path, copy, why in (("", True, "Enter"), ("relative/path", True, "full path"), (str(self.base / "nope"), True, "Nothing"),
                                (str(self.root), True, "already inside"), (str(self.src / "Textures.unitypackage"), False, "choose its folder")):
            with self.assertRaises(ValueError) as e:
                local.add(self.cfg, self.root, path, copy=copy)
            self.assertIn(why, str(e.exception), path)
        rec = local.add(self.cfg, self.root, str(self.src / "Textures.unitypackage"), copy=True)
        self.assertEqual((rec["name"], [f["path"] for f in rec["files"].values()]), ("Textures", ["Textures.unitypackage"]))

    @unittest.skipIf(sys.platform == "win32", "symlinks need extra rights on Windows")
    def test_links_are_left_out(self):
        secret = self.base / "secret"
        secret.mkdir()
        (secret / "key.txt").write_text("secret")
        os.symlink(secret, self.src / "Linked Folder")
        os.symlink(secret / "key.txt", self.src / "key.txt")
        rec = local.add(self.cfg, self.root, str(self.src), copy=True)
        self.assertEqual(sorted(f["path"] for f in rec["files"].values()), ["Skins/skin.png", "Textures.unitypackage"])
        os.symlink(self.src, self.base / "Shortcut")
        with self.assertRaises(ValueError):
            local.add(self.cfg, self.root, str(self.base / "Shortcut"), copy=False)

    def copy_with(self, broken: str, error: OSError):
        """Add a three-file kit by copying it in, with writing broken (whose name it is) failing as error does."""
        import builtins
        src = self.base / "Kit"
        src.mkdir()
        for n in ("a.unitypackage", "b.unitypackage", "c.unitypackage"):
            (src / n).write_bytes(b"x" * 10)
        real = builtins.open

        class Failing:
            """A file being written that fails part way, as a full disk does."""
            def __init__(self, f):
                self.f = f

            def __enter__(self):
                return self

            def __exit__(self, *a):
                self.f.close()

            def write(self, data):
                raise error

        def opening(path, mode="r", *a, **k):
            f = real(path, mode, *a, **k)
            return Failing(f) if "x" in mode and Path(path).name == broken else f
        with mock.patch.object(local, "open", opening, create=True), mock.patch.object(local, "build_catalog", lambda *a: None):
            return local.add(self.cfg, self.root, str(src), copy=True)

    def test_a_full_disk_adds_nothing_rather_than_part_of_it(self):
        """With no room for its second file, the product was added (and said to be) with the files that fit: delete
        the original then, and the rest were gone."""
        import errno
        with self.assertRaises(local.CopyFailed) as said:
            self.copy_with("b.unitypackage", OSError(errno.ENOSPC, "No space left on device"))
        self.assertIn("There isn't room to copy Kit into Hoard's Local folder, so nothing was added.", str(said.exception))
        self.assertIsInstance(said.exception, ValueError, "said as any other reason it can't be added")
        local_folder = self.root / "Local"
        self.assertEqual([p for p in local_folder.rglob("*") if p.is_file() and p.name != "_manifest.json"], [],
                         "what was copied is taken back")
        self.assertFalse((local_folder / "You").exists(), "with the folders made for it")
        self.assertFalse((local_folder / "_manifest.json").exists() and Manifest(local_folder).assets, "nor recorded")
        self.assertEqual(len(list((self.base / "Kit").iterdir())), 3, "the original is as it was")

    def test_a_file_that_cant_be_written_adds_nothing_and_says_which(self):
        import errno
        with self.assertRaises(local.CopyFailed) as said:
            self.copy_with("a.unitypackage", OSError(errno.EIO, "Input/output error"))
        self.assertEqual(str(said.exception), "a.unitypackage couldn't be copied (Input/output error), so nothing was added.")
        self.assertFalse((self.root / "Local" / "You").exists(), "the first file: its empty folder is taken back too")

    def test_a_name_the_drive_cant_take_still_leaves_out_that_file_only(self):
        import errno
        rec = self.copy_with("b.unitypackage", OSError(errno.ENAMETOOLONG, "File name too long"))
        self.assertEqual(sorted(f["path"] for f in rec["files"].values()), ["a.unitypackage", "c.unitypackage"])
        self.assertFalse((self.root / "Local" / "You" / "Kit" / "b.unitypackage").exists())

    def test_the_server(self):
        srv = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def call(path, body):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse(); data = json.loads(r.read() or b"{}"); c.close()
            return r.status, data
        self.assertEqual(call("/api/local/add", {"path": "nope"})[0], 400, "a path that can't be used is said straight away")
        status, data = call("/api/local/add", {"path": str(self.src), "copy": False})
        self.assertEqual((status, data.get("queued")), (200, False))

        def idle():
            """Nothing running or waiting in either lane: Add to Local runs in the side lane (issue #403) when the main
            lane has nothing it clashes with, and the catalog can list what it added before it has ended."""
            return not any(lane.state["running"] or lane.state["queue"] for lane in (srv.jobs, srv.side_jobs))
        for _ in range(100):
            if idle() and self.catalog():
                break
            time.sleep(0.1)
        [entry] = self.catalog()
        self.assertIs(srv.cfg["local_copy"], False, "the choice is offered next time")
        self.addCleanup(shutil.rmtree, local.pictures_dir(), True)
        jpeg = "data:image/jpeg;base64,/9j/4AAQ"   # (its first bytes are all that's checked)
        self.assertEqual(call("/api/local/picture", {"folder": entry["folder"], "image": jpeg}), (200, {"ok": True}))
        [a] = [a for a in json.loads(http_get(srv, "/api/assets"))["assets"] if a["store"] == "Local"]
        self.assertTrue(a["own_picture"] and a["thumb"].endswith("_thumbnail.jpg"))
        self.assertEqual(call("/api/local/picture", {"folder": "Local/nope", "image": jpeg})[0], 404)
        self.assertEqual(call("/api/local/picture", {"folder": entry["folder"], "image": "<svg/>"})[0], 400)
        # issue #382: a Unity package of it, in Unity packages in the folder for editable copies; never in its own folder
        from hoard import downloader
        with mock.patch.object(server, "reveal", lambda p: str(p)):
            status, made = call("/api/local/unitypackage", {"folder": entry["folder"]})
            self.assertEqual(status, 200, made)
            again = call("/api/local/unitypackage", {"folder": entry["folder"]})[1]
        out = downloader.edits_root(srv.cfg, self.root) / "Unity packages"
        self.assertEqual(Path(made["path"]).parent, out)
        self.assertTrue(Path(made["path"]).is_file())
        self.assertTrue(again["path"].endswith(" (2).unitypackage"), "never over one that's there")
        self.assertGreaterEqual(made["assets"], 1)
        self.assertFalse(any(p.suffix == ".unitypackage" and "Unity packages" in str(p) for p in self.src.rglob("*")),
                         "nothing written into the item's own folder")
        self.assertEqual(call("/api/local/unitypackage", {"folder": "Local/nope"})[0], 404)
        self.assertEqual(call("/api/local/remove", {"folder": entry["folder"]})[0], 400, "not without confirming")
        self.assertEqual(call("/api/local/remove", {"folder": "Booth/x", "confirm": True})[0], 404)
        self.assertTrue(srv.jobs.busy.acquire(timeout=5))   # a job is running: these wait their turn
        try:
            self.assertEqual(call("/api/local/rescan", {"folder": entry["folder"]}), (200, {"ok": True, "queued": True, "job": True}))
            self.assertEqual(call("/api/local/remove", {"folder": entry["folder"], "confirm": True})[1].get("queued"), True)
            self.assertEqual([q["task"] for q in srv.jobs.state["queue"]], ["rescan-local", "remove-local"])
            self.assertTrue(self.catalog(), "still there while that job runs")
        finally:
            srv.jobs.busy.release()
            srv.jobs.kick()
        # until both have ended (not only until nothing's running: between the two, the second's been taken off the
        # queue before it's marked as running, and a slow runner can be looked at just then)
        for _ in range(600):
            if [h["task"] for h in srv.jobs.history[-2:]] == ["rescan-local", "remove-local"] and not srv.jobs.state["running"]:
                break
            time.sleep(0.05)
        self.assertEqual([(h["task"], h["outcome"]) for h in srv.jobs.history[-2:]], [("rescan-local", "done"), ("remove-local", "done")])
        self.assertEqual(self.catalog(), [], "taken out of Local")
        self.assertTrue(self.src.exists(), "your own folder isn't touched")
        status, data = call("/api/local/add", {"path": str(self.src), "copy": False})
        for _ in range(100):
            if idle() and self.catalog():
                break
            time.sleep(0.1)
        [entry] = self.catalog()
        self.assertEqual(call("/api/local/remove", {"folder": entry["folder"], "confirm": True}), (200, {"ok": True, "deleted": 0, "listed": True}),
                         "at once when nothing runs")
        self.assertTrue(self.src.exists())


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class FolderOfFolders(IsolatedTestCase):
    """Issue #109: what you already keep in folders (one per creator, a folder per product inside) added to Local
    in one go, each folder some levels down a package of its own."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = self.base / "Hoard"
        self.root.mkdir()
        self.src = self.base / "My Stuff"
        for creator, product in (("Kitsu Studio", "Rusk"), ("Kitsu Studio", "Mochi"), ("Someone", "Fox Base")):
            (self.src / creator / product).mkdir(parents=True)
            (self.src / creator / product / f"{product}.unitypackage").write_bytes(b"pkg")
        (self.src / "readme.txt").write_bytes(b"loose")
        (self.src / "Someone" / "notes.txt").write_bytes(b"loose")
        self.cfg = {**config.load_config(), "root": str(self.root)}
        self.addCleanup(storage.remove, downloader.integrity_file(), missing_ok=True)

    def test_split(self):
        two = local.split(self.root, str(self.src), 2, True)
        self.assertEqual([(p["name"], p["creator"], p["rel"]) for p in two["packages"]],
                         [("Mochi", "Kitsu Studio", "Kitsu Studio/Mochi"), ("Rusk", "Kitsu Studio", "Kitsu Studio/Rusk"),
                          ("Fox Base", "Someone", "Someone/Fox Base")])
        self.assertEqual(two["loose"], 2, "files in the folders above are left out, and counted")
        one = local.split(self.root, str(self.src), 1, True)
        self.assertEqual([(p["name"], p["creator"]) for p in one["packages"]], [("Kitsu Studio", ""), ("Someone", "")])
        for depth, path, why in ((3, self.src, "nothing three levels down"), (4, self.src, "not a choice"),
                                 (1, self.src / "readme.txt", "a file"), (1, self.base / "nowhere", "not there")):
            with self.subTest(why), self.assertRaises(ValueError):
                local.split(self.root, str(path), depth, True)

    def many(self, n: int) -> Path:
        """A folder with n folders in it, a file in each."""
        many = self.base / "Many"
        for i in range(n):
            (many / f"Pack {i:03}").mkdir(parents=True)
            (many / f"Pack {i:03}" / "a.fbx").write_bytes(b"x")
        return many

    def listed(self) -> list[str]:
        """The folders Local's records list where they are."""
        return sorted(Path(p).name for p in local.linked_ones(self.root))

    def test_any_number_can_be_listed_where_they_are(self):
        """Past 500 folders it was refused, listed where they are too; and Local's records were saved once for each, so a
        thousand would have taken minutes. To copy them in, 500 is still the most."""
        many = self.many(230)
        runner = jobs.Jobs(self.cfg, library.Library(self.base / "library.json"))
        saves, real = [], local.Manifest.save
        with mock.patch.object(local, "MAX_SPLIT", 5), \
                mock.patch.object(local.Manifest, "save", lambda self, *a, **k: (saves.append(1), real(self, *a, **k))[1]):
            for look in (local.split, local.check_split):
                with self.assertRaises(ValueError) as said:
                    look(self.root, str(many), 1, True)
                self.assertIn("List them where they are instead", str(said.exception))
            local.check_split(self.root, str(many), 1, False)
            some = local.split(self.root, str(many), 1, False, name=10)
            self.assertEqual((len(some["packages"]), some["count"]), (10, 230), "for the page: the first, and how many")
            runner._add_local_folders({"path": str(many), "depth": 1, "copy": False, "creator": "Me"})
        self.assertIn("Added 230 packages to Local", runner.state["message"])
        self.assertLess(len(saves), 4, "saved now and then, not for each")
        self.assertEqual(len(self.listed()), 230)
        self.assertTrue(all(p["added"] for p in local.split(self.root, str(many), 1, False)["packages"]))
        # linked again (dropped on the window): read again, none twice; one with nothing in it leaves out only itself
        (many / "New one").mkdir()
        (many / "New one" / "a.fbx").write_bytes(b"x")
        (many / "Empty").mkdir()
        done = local.link(self.cfg, self.root, str(many), 1, group="Packs")
        self.assertEqual((done["added"], done["checked"], done["left"]), (1, 230, ["Empty: There are no files in that folder."]))

    def test_nothing_to_add_is_said_at_once(self):
        (self.base / "Bare").mkdir()
        for depth, path in ((1, self.base / "Bare"), (3, self.src), (4, self.src)):
            with self.subTest(depth), self.assertRaises(ValueError):
                local.check_split(self.root, str(path), depth, False)
        local.check_split(self.root, str(self.src), 2, False)

    def each(self, packages, stop=None, **more):
        """list_each, with what it did."""
        out = {"added": 0, "left": []}
        try:
            local.list_each(self.cfg, self.root, packages, lambda pkg: {}, out, stop=stop, **more)
        finally:
            self.out = out
        return out["added"], out["left"]

    def test_however_it_ends_what_was_listed_stays(self):
        """Stopped, or something went wrong: what had been added is in the records, and counted."""
        packages, stop = local.split(self.root, str(self.many(20)), 1, False)["packages"], threading.Event()
        self.assertEqual(self.each(packages, stop, say=lambda n, pkg: n == 7 and stop.set()), (7, []))
        self.assertEqual(len(self.listed()), 7)
        real = local.add

        def breaks(cfg, root, path, **k):
            if path.endswith("012"):
                raise RuntimeError("something unexpected")
            return real(cfg, root, path, **k)
        with mock.patch.object(local, "add", breaks), self.assertRaises(RuntimeError):
            self.each(packages[7:])
        self.assertEqual((self.out["added"], len(self.listed())), (5, 12))

    def test_one_that_fails_isnt_left_in_the_records(self):
        packages = local.split(self.root, str(self.many(3)), 1, False)["packages"]
        real = local._listing

        def denied(source, files):
            if source.name == "Pack 001":
                raise PermissionError(13, "Permission denied")
            return real(source, files)
        with mock.patch.object(local, "_listing", denied):
            self.assertEqual(self.each(packages), (2, ["Pack 001: Permission denied"]))
        self.assertEqual(self.listed(), ["Pack 000", "Pack 002"])
        with mock.patch.object(local, "keep_picture", side_effect=OSError(28, "No space left on device")):
            self.assertEqual(self.each(packages[1:2]), (1, []), "only its picture couldn't be kept")

    def test_a_drive_that_goes_away_ends_it(self):
        """Each of the thousands left would have been waited for in turn."""
        many = self.many(9)
        packages = local.split(self.root, str(many), 1, False)["packages"]

        def unplugged(n, pkg):
            if n == 4:
                shutil.rmtree(many)
        added, left = self.each(packages, say=unplugged, top=str(many))
        self.assertEqual((added, len(left)), (3, 1))
        self.assertIn("The last 6: Many can't be reached any more.", left[0])

    def test_local_never_grows_past_what_can_be_read(self):
        """Records past the size Hoard reads were taken for a damaged file, and Local started again with none."""
        packages = local.split(self.root, str(self.many(9)), 1, False)["packages"]
        with mock.patch.object(local, "MOST_FILES", 4):
            added, left = self.each(packages)
            self.assertEqual((added, len(left)), (4, 1))
            self.assertIn("The last 5: Local has 4 files in it now, the most Hoard can keep track of.", left[0])
            with self.assertRaises(ValueError):
                local.add(self.cfg, self.root, packages[-1]["path"], copy=False)
        self.assertGreater(downloader.MAX_RECORDS, local.MOST_FILES * 400)

    def test_a_copy_can_be_stopped(self):
        stop = threading.Event()
        with self.assertRaises(local.Stopped):
            local.add(self.cfg, self.root, str(self.many(3)), copy=True, stop=stop, progress=lambda line: "2 of 3" in line and stop.set())
        self.assertEqual(local.added_sources(self.root), set())
        self.assertFalse(list(self.root.rglob("a.fbx")), "what was copied is deleted")
        runner = jobs.Jobs(self.cfg, library.Library(self.base / "library.json"))
        runner.state.update(running=True, task="add-local")
        with mock.patch.object(runner.scheduler, "call"):
            self.assertTrue(runner.cancel(), "Stop in Tasks, and quitting Hoard")

    def test_read_again_a_while_at_a_time(self):
        """With thousands of folders, Hoard's own read of them every few minutes would never have ended."""
        many = self.many(6)
        self.each(local.split(self.root, str(many), 1, False)["packages"])
        for n in range(6):
            (many / f"Pack {n:03}" / "b.png").write_bytes(b"y")
        seen, after, clock = [], "", iter(range(1000))
        with mock.patch.object(local.time, "monotonic", lambda: next(clock)):   # (each look at the clock is a second later)
            for _ in range(5):
                done = local.check_linked(self.cfg, self.root, after=after, longest=2, catalog=False)
                seen += done["changed"]
                after = done["next"]
        self.assertEqual(sorted(seen), [f"Pack {n:03}" for n in range(6)], "each in its turn")
        self.assertEqual(local.check_linked(self.cfg, self.root, after="gone", longest=60)["next"], "")

    def test_a_folder_around_hoards_own_isnt_added_whole(self):
        """Adding a folder with Hoard's downloads folder inside it (Documents, say) copied every download, Local too,
        into Local. Added whole it's refused; as a folder of folders, Hoard's own is left out as before."""
        around = self.root.parent
        with self.assertRaises(ValueError) as said:
            local.check_source(self.root, str(around), True)
        self.assertIn("downloads folder is inside that folder", str(said.exception))
        self.assertTrue(local.check_source(self.root, str(around), True, around_ok=True))

    def test_one_name_hoard_wont_use_leaves_out_that_file_only(self):
        from unittest import mock
        src = self.base / "Kit"
        src.mkdir()
        for n in ("a.png", "bad.png", "c.png"):
            (src / n).write_bytes(b"x")
        real = local.rel_to_path

        def picky(base, rel):
            if rel == "bad.png":
                raise local.UnsafePath("refused the path")
            return real(base, rel)
        with mock.patch.object(local, "rel_to_path", picky), mock.patch.object(local, "build_catalog", lambda *a: None):
            rec = local.add(self.cfg, self.root, str(src), copy=True)
        self.assertEqual(sorted(f["path"] for f in rec["files"].values()), ["a.png", "c.png"], "the rest copied and recorded")

    def test_a_link_is_never_followed(self):
        try:
            os.symlink(self.base, self.src / "Someone" / "Loop", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this system can't make links")
        self.assertNotIn("Loop", [p["name"] for p in local.split(self.root, str(self.src), 2, True)["packages"]])

    def test_each_added_as_its_own(self):
        runner = jobs.Jobs(self.cfg, library.Library(self.base / "library.json"))
        runner.start("add-local", [], local={"path": str(self.src), "depth": 2, "copy": True, "creator": "", "note": "Old stuff"})
        for _ in range(1500):
            if not runner.state["running"] and runner.busy.acquire(blocking=False):
                runner.busy.release()
                break
            time.sleep(0.02)
        self.assertIn("Added 3 packages to Local", runner.history[-1]["message"])
        entries = sorted((e["name"], e["creator"], e["note"]) for e in downloader.collect_catalog(self.cfg, self.root)[0])
        self.assertEqual(entries, [("Fox Base", "Someone", "Old stuff"), ("Mochi", "Kitsu Studio", "Old stuff"),
                                   ("Rusk", "Kitsu Studio", "Old stuff")])
        self.assertTrue((self.root / "Local" / "Kitsu Studio" / "Rusk" / "Rusk.unitypackage").is_file())

        # Again, after adding a folder: only what's new comes in. In 3.0.0-beta.4 every package came in twice.
        (self.src / "Someone" / "Tail").mkdir()
        (self.src / "Someone" / "Tail" / "Tail.unitypackage").write_bytes(b"pkg")
        preview = local.split(self.root, str(self.src), 2, True)["packages"]
        self.assertEqual([p["name"] for p in preview if not p["added"]], ["Tail"])
        runner.start("add-local", [], local={"path": str(self.src), "depth": 2, "copy": True, "creator": "", "note": ""})
        for _ in range(1500):
            if not runner.state["running"] and runner.busy.acquire(blocking=False):
                runner.busy.release()
                break
            time.sleep(0.02)
        self.assertIn("Added 1 package to Local. 3 were already in Local", runner.history[-1]["message"])
        self.assertEqual(len(downloader.collect_catalog(self.cfg, self.root)[0]), 4, "no copies of the first three")


class LocalPage(IsolatedTestCase):

    @needs("playwright")
    def test_add_your_own(self):
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        root, src = base / "Hoard", base / "Commission Kit"
        root.mkdir()
        src.mkdir()
        (src / "Kit.unitypackage").write_bytes(b"pkg")
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1300, "height": 860})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url())
            page.click("nav.apptabs a[href='/downloads#store=Local']")
            page.wait_for_url("**/downloads#store=Local")
            page.locator("#storeSeg [data-store='Local'][aria-checked='true']").wait_for()
            # nothing in Local yet: its page says what it's for, with the buttons, in place of Downloads' own
            page.locator("#empty h2", has_text="Nothing in Local yet").wait_for()
            self.assertTrue(page.locator("#downloadNew").is_hidden(), "Download new is for the stores")
            self.assertTrue(page.locator("#localAdd").is_hidden(), "Downloads' small button, with a bigger one here")
            page.click("#empty [data-local-do='add']")
            dlg = page.locator("dialog.localadd[open]")
            dlg.wait_for()
            self.assertTrue(dlg.locator("[data-localadd=go]").is_disabled(), "nothing chosen yet")
            # a folder that holds folders (issue #109: each a package of its own), Hoard's downloads folder among them
            page.fill("#localPath", str(base))
            page.keyboard.press("Enter")
            dlg.locator("#localPreview li", has_text="Commission Kit").wait_for()
            self.assertEqual(dlg.locator("#localPreview li").count(), 1, "never Hoard's own folder")
            self.assertTrue(dlg.locator("input[name=laWay][value='0']").is_disabled(), "not whole, with the downloads folder inside it")
            self.assertTrue(dlg.locator("#localLink").is_checked(), "left where they are, unless you say")
            self.assertEqual(dlg.locator("#localName").count(), 0, "each is named for its folder")
            dlg.locator("[data-la=other]").click()
            # one with a package in it: one product
            page.fill("#localPath", str(src))
            dlg.locator("[data-la=look]").click()
            dlg.locator(".la-found", has_text="Commission Kit").wait_for()
            self.assertEqual(dlg.locator("#localPreview").count(), 0)
            dlg.locator(".la-more summary").click()
            page.fill("#localNote", "A commission")
            dlg.locator("[data-localadd=go]").click()
            page.locator("#grid .slot", has_text="Commission Kit").wait_for(timeout=20000)
            dlg.wait_for(state="detached")
            self.assertTrue(page.locator("#viewBar [data-local-do='add']").is_visible(), "and above what's in Local")
            page.locator("#grid .slot", has_text="Commission Kit").click()
            page.locator(".sub", has_text="Listed where it is").wait_for()   # (Settings' sync folder says it too)
            page.get_by_text("For A commission.").wait_for()
            # a picture of your choosing for its tile (in Hoard's own folder for it: nothing of yours is written)
            self.addCleanup(shutil.rmtree, local.pictures_dir(), True)
            with page.expect_file_chooser() as chosen:
                page.click("[data-act='local-picture']")
            chosen.value.set_files(files=[{"name": "kit.png", "mimeType": "image/png", "buffer": _png(48, 32)}])
            page.get_by_text("Its tile shows that picture now.").wait_for()
            page.wait_for_function("() => (document.querySelector('#grid .slot img') || {}).naturalWidth === 48")
            self.assertRegex(page.locator("#grid .slot img").get_attribute("src"), r"/_thumbnail\.(png|jpg)\?v=\d+&k=")
            self.assertEqual(sorted(p.name for p in src.iterdir()), ["Kit.unitypackage"])
            page.locator("[data-act='local-unpicture']").click()
            page.get_by_text("Took the picture off.").wait_for()
            page.locator("#grid .slot .ph").wait_for()   # (it has no picture of its own)
            self.assertTrue(srv.jobs.busy.acquire(timeout=5))   # something is running: taking it out waits its turn
            try:
                page.locator("[data-act='local-remove']").click()
                page.click("#askDialog[open] button[value=yes]")   # Hoard's own question, not the browser's
                page.get_by_text("Queued. It'll start once what's running now is done").wait_for()
                self.assertEqual([q["task"] for q in srv.jobs.state["queue"]], ["remove-local"])
            finally:
                srv.jobs.busy.release()
                srv.jobs.kick()
            # (in the toast: the task button, hidden once the task is done, can say the same)
            page.locator("#toast", has_text="Took Commission Kit out of Local").wait_for(timeout=20000)
            page.locator("#grid .slot", has_text="Commission Kit").wait_for(state="detached")
            self.assertTrue((src / "Kit.unitypackage").exists())
            self.assertEqual(errors, [])
            browser.close()


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Browse(IsolatedTestCase):
    """Typing a full path to a folder was the hardest part of setting Hoard up. In Hoard's own window, Browse opens
    the system's folder (or file) picker; in a web browser, where there's no way to ask for one, it isn't shown."""

    def setUp(self):
        base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, base, True)
        (base / "Hoard").mkdir()
        self.src = base / "Commission Kit"
        self.src.mkdir()
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(base / "Hoard"), "setup_done": True},
                                    lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def test_browse(self):
        asked = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1300, "height": 860})
            page.goto(self.srv.entry_url())
            # (the entry address trades its one-time token for the key: leaving before that's kept, the next page has
            # no key, and asks for nothing it can get, as a slow runner showed)
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.url + "downloads")
            page.click("#localAdd")
            dlg = page.locator("dialog.localadd[open]")
            dlg.wait_for()
            self.assertEqual(dlg.locator("[data-la=folder]").count(), 0, "a web browser has no picker to offer for a folder")
            with page.expect_file_chooser() as chosen:   # (files, it has: they're sent, as when they're dropped)
                dlg.locator("[data-la=files]").click()
            chosen.value.set_files(files=[{"name": "hat.unitypackage", "mimeType": "application/octet-stream", "buffer": b"x"}])
            page.locator("dialog[open]", has_text="hat").wait_for()
            page.keyboard.press("Escape")
            file = self.src / "hat.unitypackage"
            file.write_bytes(b"x")
            self.srv.pick_path = lambda kind, start: asked.append(kind) or str(file if kind == "file" else self.src)   # as Hoard's window does
            held = []
            page.route("**/api/assets*", lambda route: held.append(route))
            page.reload()
            page.click("#localAdd")
            # Opening Local before its projection arrives must still reveal the native picker when loading ends.
            # (The reloaded page asks for it as it starts: given 30 seconds, as a busy runner can take more than 5.)
            for _ in range(600):
                if held:
                    break
                page.wait_for_timeout(50)
            self.assertTrue(held, "the page asked for its downloads")
            held.pop().continue_()
            page.unroute("**/api/assets*")
            dlg.locator("[data-la=folder]").click()
            dlg.locator(".la-found .la-where", has_text=str(self.src)).wait_for()
            self.assertEqual(dlg.locator("input[name=laKeep]").count(), 2)
            dlg.locator("[data-la=other]").click()
            dlg.locator("[data-la=file]").click()
            dlg.locator(".la-found .la-where", has_text="hat.unitypackage").wait_for()
            self.assertEqual(dlg.locator("input[name=laKeep]").count(), 0, "a single file is copied in")
            dlg.get_by_text("Hoard copies this file into its own folder.").wait_for()
            self.assertEqual(asked, ["folder", "file"])
            page.keyboard.press("Escape")
            menu(page, "#settingsBtn")
            page.locator("#setRootBrowse").wait_for()
            self.assertTrue(page.locator("#setRootBrowse").is_visible())
            browser.close()

    def test_local_is_a_place_of_its_own(self):
        """Local, in the bar, opened Downloads with Downloads still highlighted. Now the bar, the heading and the
        window's title say Local, and go back to Downloads with it."""
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1300, "height": 860})
            page.goto(self.srv.entry_url())
            # (the entry address trades its one-time token for the key: leaving before that's kept, the next page has
            # no key, and asks for nothing it can get, as a slow runner showed)
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.url + "downloads")
            page.click('.apptabs a[href="/downloads#store=Local"]')
            page.wait_for_function("() => document.title === 'Hoard: Local'")
            self.assertEqual(page.get_attribute('.apptabs a[href="/downloads#store=Local"]', "aria-current"), "page")
            self.assertIsNone(page.get_attribute('.apptabs a[href="/downloads"]', "aria-current"))
            page.click('#storeSeg [data-store=""]')
            page.wait_for_function("() => document.title === 'Hoard: Downloads'")
            self.assertEqual(page.get_attribute('.apptabs a[href="/downloads"]', "aria-current"), "page")
            browser.close()

    def test_the_bar_marks_one_tab(self):
        """Issue #420: tabs visited before kept their mark (Sets and Wishlists and Downloads with Projects open). One
        tab is marked, what's in front: the page, or Projects' or Tasks' window open over it, however it was reached:
        a click, the keyboard, Back and Forward, or a hoard:// link."""
        # the tabs that look marked (a box or a ground of their own), by their words
        marked = ("() => [...document.querySelectorAll('.apptabs a, .apptabs button')].filter(e => {"
                  " const s = getComputedStyle(e); return s.boxShadow !== 'none' || s.backgroundColor !== 'rgba(0, 0, 0, 0)'; })"
                  ".map(e => e.firstChild.textContent.trim())")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1300, "height": 860})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())

            def only(words, title=None):
                if title:
                    page.wait_for_function("t => document.title === t", arg=title)
                page.mouse.move(650, 700)   # (off the bar: a tab under the pointer has a ground while it's there)
                page.wait_for_function(f"w => JSON.stringify(({marked})()) === JSON.stringify(w)", arg=[words], timeout=5000)
                self.assertEqual(page.locator('.apptabs [aria-current="page"]').count(), 1)

            only("Library", "Hoard")
            page.click('.apptabs a[href="/#store=Sets"]')
            only("Sets and Wishlists", "Hoard: Sets")
            page.click('.apptabs a[href="/downloads"]')
            only("Downloads", "Hoard: Downloads")   # (Sets and Wishlists stayed marked here)
            page.click('.apptabs a[href="/downloads#store=Local"]')
            only("Local", "Hoard: Local")
            page.go_back()
            only("Downloads", "Hoard: Downloads")
            page.go_back()
            only("Sets and Wishlists", "Hoard: Sets")
            page.go_forward()
            only("Downloads", "Hoard: Downloads")
            page.click("#projectsTab")
            page.locator("#projectsWin:not([hidden])").wait_for()
            only("Projects")
            self.assertEqual(page.get_attribute('.apptabs a[href="/downloads"]', "aria-current"), "page", "the page under it")
            page.click("#tasksTab")   # (one window at a time: Projects closes)
            page.locator("#tasksWin:not([hidden])").wait_for()
            only("Tasks")
            page.click("#projectsTab")
            page.locator("#projectsWin:not([hidden])").wait_for()
            only("Projects")
            page.click("#projectsTab")
            page.locator("#projectsWin").wait_for(state="hidden")
            only("Downloads")
            page.click("#tasksTab")
            page.locator("#tasksWin:not([hidden])").wait_for()
            page.keyboard.press("Escape")
            page.locator("#tasksWin").wait_for(state="hidden")
            only("Downloads")
            # from the keyboard: the tab chosen is marked, and one only focused has its ring and no mark
            page.focus('.apptabs a[href="/"]')
            page.keyboard.press("Enter")
            only("Library", "Hoard")
            page.keyboard.press("Tab")
            self.assertEqual(page.evaluate("document.activeElement.getAttribute('href')"), "/downloads")
            self.assertNotEqual(page.evaluate("getComputedStyle(document.activeElement).outlineStyle"), "none")
            only("Library")
            # a hoard:// link to a product goes to the library from wherever you are
            page.click('.apptabs a[href="/#store=Sets"]')
            only("Sets and Wishlists", "Hoard: Sets")
            page.evaluate("openLink({do: 'product', key: 'booth:none'})")
            only("Library", "Hoard")
            self.assertEqual(errors, [])
            browser.close()

    def test_no_picker_says_so(self):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request("POST", "/api/pick", body=json.dumps({"kind": "folder"}),
                  headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        self.assertEqual(r.status, 409)
        self.assertIn("Type the path", json.loads(r.read())["error"])
        c.close()

if __name__ == "__main__":
    unittest.main()
