"""The Local sync folder (hoard/localsync.py, issue #388): what's put in it is added to Local by itself (folders listed
where they are, files copied in), what's too big is said and not read again, what's taken out is marked, not removed;
and it's never a network drive or inside the library."""
import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
import threading

from tests.isolation import IsolatedTestCase

from hoard import config, jobs, local, localsync
from hoard.downloader import Manifest


class Limits(IsolatedTestCase):
    def test_how_big_what_its_given_can_be(self):
        """A file up to 800 MB; a folder, or a compressed file (an archive, a .unitypackage), up to 8 GB."""
        self.assertEqual((localsync.MAX_FILE, localsync.MAX_FOLDER, localsync.MAX_COMPRESSED), (800 << 20, 8 << 30, 8 << 30))
        for name in ("Outfit.zip", "a.7z", "b.RAR", "c.tar", "d.tar.gz", "e.tgz", "Avatar.unitypackage"):
            self.assertTrue(localsync.compressed(name), name)
        for name in ("movie.mp4", "model.fbx", "zip", "notes.zip.txt"):
            self.assertFalse(localsync.compressed(name), name)
        # what's said of one too big says its limit, as Settings shows it
        self.assertEqual(localsync.OVER_FILE, f"It's over {localsync.MAX_FILE >> 20} MB.")
        self.assertEqual(localsync.OVER_BIG, f"It's over {localsync.MAX_FOLDER >> 30} GB.")
        self.assertEqual(localsync.MAX_COMPRESSED, localsync.MAX_FOLDER, "(OVER_BIG says both)")


class SyncFolder(IsolatedTestCase):
    def setUp(self):
        # (smaller limits for the test, so the files over them are small: a sparse file isn't one on every drive)
        for name, size in (("MAX_FILE", 1000), ("MAX_FOLDER", 4000), ("MAX_COMPRESSED", 4000), ("SETTLE", 0)):
            limit = mock.patch.object(localsync, name, size)
            limit.start()
            self.addCleanup(limit.stop)
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "Downloads"
        self.root.mkdir()
        self.cfg = {**config.load_config(), "root": str(self.root)}
        sync = self.sync = self.tmp / "Sync"
        (sync / "Hoodie").mkdir(parents=True)
        (sync / "Hoodie" / "hoodie.unitypackage").write_bytes(b"package")
        (sync / "tex.png").write_bytes(b"\x89PNG")
        with open(sync / "big.bin", "wb") as f:   # (sparse: as big as it says, without the disk it'd take)
            f.truncate(localsync.MAX_FILE + 1)
        (sync / "Huge").mkdir()
        with open(sync / "Huge" / "part.bin", "wb") as f:
            f.truncate(localsync.MAX_FOLDER + 1)
        (sync / ".DS_Store").write_bytes(b"x")
        self.cfg["local_sync"] = str(localsync.check_folder(self.cfg, str(sync)))

    def records(self) -> dict:
        return {rec["name"]: rec for rec in Manifest(local.local_dir(self.root)).assets.values()}

    def test_added_by_themselves_and_not_read_twice(self):
        done = localsync.scan(self.cfg, self.root)
        self.assertEqual(sorted(done["added"]), ["Hoodie", "tex.png"])
        self.assertEqual(sorted((x["name"], x["why"]) for x in done["skipped"]),
                         [("Huge", "It's over 8 GB."), ("big.bin", "It's over 800 MB.")])
        recs = self.records()
        self.assertEqual(recs["Hoodie"]["location"], str(self.sync / "Hoodie"), "a folder: listed where it is")
        self.assertNotIn("location", recs["tex"], "a file: copied in")
        with mock.patch.object(localsync, "_folder_size", side_effect=AssertionError("measured again")):
            again = localsync.scan(self.cfg, self.root)
        self.assertEqual(again["added"], [])
        self.assertEqual(len(again["skipped"]), 2, "still said, without being measured again")
        self.assertEqual(len(self.records()), 2, "nothing added twice")
        self.assertEqual(len(localsync.view(self.cfg)["skipped"]), 2)

    def test_a_compressed_file_may_be_as_big_as_a_folder(self):
        """A compressed file (an archive, a .unitypackage) is added up to a folder's limit, not a file's."""
        for name, size in (("Outfit.zip", localsync.MAX_FILE + 1), ("Avatar.unitypackage", localsync.MAX_FILE + 1),
                           ("Giant.7z", localsync.MAX_COMPRESSED + 1)):
            with open(self.sync / name, "wb") as f:
                f.truncate(size)
        done = localsync.scan(self.cfg, self.root)
        self.assertEqual(sorted(done["added"]), ["Avatar.unitypackage", "Hoodie", "Outfit.zip", "tex.png"])
        self.assertEqual(sorted((x["name"], x["why"]) for x in done["skipped"]),
                         [("Giant.7z", "It's over 8 GB."), ("Huge", "It's over 8 GB."), ("big.bin", "It's over 800 MB.")])

    def test_what_was_too_big_is_measured_again_once_the_limits_are_raised(self):
        """What was too big for the limits then is looked at again once they're raised (as they were from 100 MB and
        1 GB), and added if it fits; with the same limits, it isn't read again."""
        self.assertEqual(len(localsync.scan(self.cfg, self.root)["skipped"]), 2)
        with mock.patch.object(localsync, "MAX_FILE", localsync.MAX_FILE * 2):
            done = localsync.scan(self.cfg, self.root)
        self.assertEqual(done["added"], ["big.bin"])
        self.assertEqual([x["name"] for x in done["skipped"]], ["Huge"])
        # (a look from before the limits were noted: all of it measured again, once)
        state = localsync._load()
        localsync._save({k: v for k, v in state.items() if k != "limits"})
        with mock.patch.object(localsync, "_folder_size", wraps=localsync._folder_size) as measured:
            localsync.scan(self.cfg, self.root)
            localsync.scan(self.cfg, self.root)
        self.assertEqual(measured.call_count, 1, "Huge measured again once, then not")

    def test_what_may_still_be_being_copied_in_waits(self):
        """What changed in the last half minute (a big file can take minutes to copy in) waits for a look after, never
        taken cut short; a browser's download that hasn't finished is left alone, and so is what's still changing in a
        folder."""
        import os
        import time
        (self.sync / "Fresh.zip").write_bytes(b"part of it")
        (self.sync / "movie.mp4.crdownload").write_bytes(b"downloading")
        (self.sync / "Hoodie" / "new.png").write_bytes(b"\x89PNG")
        with mock.patch.object(localsync, "SETTLE", 30):
            old = time.time() - 60
            for p in [self.sync / "tex.png", self.sync / "Hoodie", self.sync / "Hoodie" / "hoodie.unitypackage"]:
                os.utime(p, (old, old))
            done = localsync.scan(self.cfg, self.root)
            self.assertEqual(done["added"], ["tex.png"], "only what's been still")
            self.assertNotIn("Fresh.zip", [x["name"] for x in done["skipped"]], "not said: just not yet")
            for p in [self.sync / "Fresh.zip", self.sync / "Hoodie" / "new.png", self.sync / "Hoodie", self.sync / "movie.mp4.crdownload"]:
                os.utime(p, (old, old))
            self.assertEqual(sorted(localsync.scan(self.cfg, self.root)["added"]), ["Fresh.zip", "Hoodie"])
        self.assertNotIn("movie.mp4.crdownload", [r["name"] for r in self.records().values()])
        self.assertNotIn("movie.mp4", self.records())

    def test_a_big_file_is_copied_by_a_task_of_its_own(self):
        """A file over 100 MB is handed to Add to Local's task (shown in Tasks, beside a download), not copied by the
        look, which holds Hoard's tasks while it looks; handed once, and again only if it hasn't arrived an hour on."""
        import time
        (self.sync / "Outfit.zip").write_bytes(b"x" * 600)
        started = []
        srv = SimpleNamespace(cfg=self.cfg, jobs=SimpleNamespace(start=lambda *a, **k: started.append((a, k)) or "started"),
                              side_jobs=jobs.Jobs(self.cfg, None, lane=jobs.SIDE), forget_index=lambda: None)
        with mock.patch.object(localsync, "TASK_OVER", 500):
            done = localsync.tick(srv)
            self.assertNotIn("Outfit.zip", done["added"])
            self.assertEqual([(a, k["local"]["path"], k["local"]["copy"]) for a, k in started],
                             [(("add-local", []), str(self.sync / "Outfit.zip"), True)])
            self.assertEqual(localsync.tick(srv)["tasks"], [], "handed once")
            self.assertEqual(len(started), 1)
            later = time.time() + localsync.HANDED_AGAIN + 1
            with mock.patch.object(localsync.time, "time", lambda: later):
                self.assertEqual(len(localsync.tick(srv)["tasks"]), 1, "not in Local an hour on: handed again")
            local.add(self.cfg, self.root, str(self.sync / "Outfit.zip"), copy=True)   # (as the task does)
            self.assertEqual(localsync.tick(srv)["tasks"], [], "in Local: done")

    def test_no_room_is_said_and_tried_again(self):
        """A file the downloads' drive has no room for (with 512 MB to spare) isn't copied in: Settings says so, and the
        next look tries again (once there's room, it's added)."""
        with mock.patch.object(localsync, "_room_for", lambda root, size: False):
            done = localsync.scan(self.cfg, self.root)
        self.assertIn(("tex.png", localsync.NO_ROOM), [(x["name"], x["why"]) for x in done["skipped"]])
        self.assertNotIn("tex.png", done["added"])
        self.assertIn("tex.png", localsync.scan(self.cfg, self.root)["added"], "tried again, and there's room")

    def test_a_disk_that_fills_as_it_copies_is_tried_again(self):
        """Room enough at first, then not, part way through the copy: nothing is added, and (as the drive, not the
        file) the next look tries it again, rather than waiting for the file to change."""
        real = local.add

        def full(cfg, root, path, *a, **k):
            if Path(path).name == "tex.png":
                raise local.CopyFailed("There isn't room to copy tex.png into Hoard's Local folder, so nothing was added.")
            return real(cfg, root, path, *a, **k)
        with mock.patch.object(local, "add", full):
            done = localsync.scan(self.cfg, self.root)
        self.assertNotIn("tex.png", done["added"])
        self.assertIn("tex.png", [x["name"] for x in done["skipped"]])
        self.assertIn("tex.png", localsync.scan(self.cfg, self.root)["added"], "tried again, and there's room")

    def test_add_to_hoards_leftover_copy_goes_after_an_hour(self):
        """A half-made copy Add to Hoard left (a Hoard stopped mid-copy: explorer.py) goes once it's an hour old."""
        import os
        import time
        old, new = self.sync / ".hoard-adding-1-big.zip", self.sync / ".hoard-adding-2-now.zip"
        old.write_bytes(b"x")
        new.write_bytes(b"x")
        os.utime(old, (time.time() - 7200, time.time() - 7200))
        localsync.scan(self.cfg, self.root)
        self.assertEqual((old.exists(), new.exists()), (False, True))

    def test_what_was_too_big_for_older_limits_isnt_said(self):
        """Settings doesn't say what was too big for the limits before (100 MB and 1 GB), in words that aren't true
        now, until a look has measured it again."""
        localsync.scan(self.cfg, self.root)
        state = localsync._load()
        localsync._save({**state, "limits": [100 << 20, 1 << 30, 1 << 30]})
        self.assertEqual(localsync.view(self.cfg)["skipped"], [])

    def test_a_listings_stale_times_dont_make_it_measure_again(self):
        """On Windows a folder's listing keeps its entries' times as they were, and NTFS brings them up to date late:
        what was too big is judged by the thing itself, so it isn't measured again for a listing's stale copy."""
        real = localsync.os.scandir
        ticks = iter(range(10 ** 6))

        class Stale:
            """A listing's entry whose stat() is a different, made-up time each time it's asked."""
            def __init__(self, e):
                self._e, self.name, self.path = e, e.name, e.path

            def stat(self, follow_symlinks=True):
                st = self._e.stat(follow_symlinks=follow_symlinks)
                return type("S", (), {"st_mtime_ns": next(ticks), "st_size": st.st_size, "st_mode": st.st_mode})()

            def __getattr__(self, name):
                return getattr(self._e, name)

        def listing(p):
            """The sync folder's own listing, stale; any other (os.walk's, in measuring) as it is."""
            return [Stale(e) for e in real(p)] if str(p) == str(self.sync) else real(p)
        with mock.patch.object(localsync.os, "scandir", listing):
            localsync.scan(self.cfg, self.root)
            with mock.patch.object(localsync, "_folder_size", side_effect=AssertionError("measured again")):
                self.assertEqual(len(localsync.scan(self.cfg, self.root)["skipped"]), 2)

    def test_taken_out_is_marked_not_removed(self):
        localsync.scan(self.cfg, self.root)
        shutil.rmtree(self.sync / "Hoodie")
        done = localsync.scan(self.cfg, self.root)
        self.assertEqual(done["gone"], 1)
        recs = self.records()
        self.assertTrue(recs["Hoodie"].get("sync_gone"), "marked")
        self.assertIn("tex", recs, "the rest as they were")
        (self.sync / "Hoodie").mkdir()
        (self.sync / "Hoodie" / "hoodie.unitypackage").write_bytes(b"package")
        localsync.scan(self.cfg, self.root)
        self.assertNotIn("sync_gone", self.records()["Hoodie"], "back again: the mark goes")

    def test_only_a_folder_on_this_computer_outside_the_library(self):
        with self.assertRaisesRegex(ValueError, "full path"):
            localsync.check_folder(self.cfg, "Sync")
        with mock.patch.object(localsync, "on_network", lambda p: True):
            with self.assertRaisesRegex(ValueError, "network share or a NAS"):
                localsync.check_folder(self.cfg, str(self.sync))
        with mock.patch.object(localsync.reach, "away", lambda folders, wait=0: set(folders)):
            with self.assertRaisesRegex(ValueError, "doesn't answer"):
                localsync.check_folder(self.cfg, str(self.sync))
        with self.assertRaisesRegex(ValueError, "isn't there"):
            localsync.check_folder(self.cfg, str(self.root / "Inside"))
        (self.root / "Inside").mkdir()
        with self.assertRaisesRegex(ValueError, "inside your downloads"):
            localsync.check_folder(self.cfg, str(self.root / "Inside"))
        with self.assertRaisesRegex(ValueError, "inside your downloads"):
            localsync.check_folder(self.cfg, str(self.tmp))   # (holding the downloads folder)
        from hoard.paths import data_dir
        data_dir().mkdir(parents=True, exist_ok=True)
        with self.assertRaisesRegex(ValueError, "Hoard's own folder"):
            localsync.check_folder(self.cfg, str(data_dir()))
        with self.assertRaisesRegex(ValueError, "Hoard's own folder"):
            localsync.check_folder(self.cfg, str(data_dir().parent))

    def test_kept_when_hoard_starts_again(self):
        """It's one of the settings config.json keeps: it was dropped when they were saved, so Hoard forgot it."""
        from hoard import server
        path = self.tmp / "config.json"
        srv = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False, config_path=path)
        self.addCleanup(srv.server_close)
        srv.save_settings()
        self.assertEqual(config.load_config(path)["local_sync"], self.cfg["local_sync"])

    def test_never_while_a_job_uses_local(self):
        main, side = jobs.Jobs(self.cfg, None), jobs.Jobs(self.cfg, None, lane=jobs.SIDE)
        side.peers = [main]
        srv = SimpleNamespace(cfg=self.cfg, jobs=main, side_jobs=side, forget_index=lambda: None)
        main._spec = {"task": "sync", "stores": ["all"]}
        main.state["running"] = True
        self.assertIsNone(localsync.tick(srv))
        self.assertEqual(self.records(), {})
        main._spec = {"task": "download", "stores": ["booth"]}   # (it uses nothing of Local's: looked at beside it)
        self.assertEqual(sorted(localsync.tick(srv)["added"]), ["Hoodie", "tex.png"])
