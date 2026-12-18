"""Downloads, Disk space: the same file kept more than once (hoard/space.py), and /api/space."""
import hashlib
import os
import tempfile
import unittest
import unittest.mock
from tests.isolation import IsolatedTestCase
from pathlib import Path


from hoard import downloader, space
from hoard.tags import tag_key

BIG = b"\x00" * (space.MIN_SIZE + 10)


def put(base: Path, store_dir: str, key: str, creator: str, name: str, files: dict, check=True, **extra) -> Path:
    """A product downloaded into base, its files fingerprinted as the integrity check leaves them (or not)."""
    man = downloader.Manifest(base / store_dir)
    rec = man.record(key, creator, name)
    rec.update(name=name, creator=creator, **extra)
    folder = base / store_dir / rec["folder"]
    folder.mkdir(parents=True, exist_ok=True)
    for n, (path, data) in enumerate(files.items()):
        (folder / path).write_bytes(data)
        f = {"path": path, "size": len(data)}
        if check:
            f.update(sha256=hashlib.sha256(data).hexdigest(), mtime_ns=os.stat(folder / path).st_mtime_ns)
        rec["files"][f"f{n}"] = f
    man.save()
    return folder


class Copies(IsolatedTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.main, self.other = Path(self.tmp.name) / "main", Path(self.tmp.name) / "other"
        self.main.mkdir(), self.other.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_same_file_in_two_products_and_two_folders(self):
        put(self.main, "Booth", "1", "Kitsu", "Rusk", {"base.unitypackage": BIG, "readme.txt": b"small"})
        put(self.main, "Gumroad", "g", "Kitsu", "Rusk Bundle", {"rusk.unitypackage": BIG, "own.zip": BIG + b"x"})
        put(self.other, "Booth", "2", "Kitsu", "Rusk Again", {"base.unitypackage": BIG})
        found = space.copies([self.main, self.other])
        self.assertEqual(found["unchecked"], 0)
        self.assertEqual(len(found["groups"]), 1, "a small file, and a file kept once, aren't listed")
        g = found["groups"][0]
        self.assertEqual(g["size"], len(BIG))
        self.assertEqual(sorted((c["library"], c["folder"], c["file"]) for c in g["copies"]),
                         [(0, "Booth/Kitsu/Rusk", "base.unitypackage"), (0, "Gumroad/Kitsu/Rusk Bundle", "rusk.unitypackage"),
                          (1, "Booth/Kitsu/Rusk Again", "base.unitypackage")])

    def test_biggest_saving_first(self):
        twice, thrice = BIG + b"a" * 100, BIG
        put(self.main, "Booth", "1", "K", "A", {"a": twice, "b": thrice})
        put(self.main, "Booth", "2", "K", "B", {"a": twice, "b": thrice})
        put(self.main, "Booth", "3", "K", "C", {"b": thrice})
        sizes = [len(g["copies"]) for g in space.copies([self.main])["groups"]]
        self.assertEqual(sizes, [3, 2], "two copies to free beat one, though each is a little smaller")

    def test_unchecked_or_changed_files_are_only_counted(self):
        put(self.main, "Booth", "1", "K", "A", {"a.zip": BIG})
        put(self.main, "Booth", "2", "K", "B", {"a.zip": BIG}, check=False)
        folder = put(self.main, "Booth", "3", "K", "C", {"a.zip": BIG})
        os.utime(folder / "a.zip", ns=(1, 1))   # changed since its fingerprint: it might not be the same any more
        found = space.copies([self.main])
        self.assertEqual(found, {"groups": [], "unchecked": 2})

    def test_hidden_and_listed_in_place_are_left_out(self):
        put(self.main, "Booth", "1", "K", "A", {"a.zip": BIG})
        put(self.main, "Booth", "2", "K", "Secret", {"a.zip": BIG})
        mine = os.path.normpath(os.path.abspath(Path(self.tmp.name) / "mine"))   # (absolute as each system writes it)
        put(self.main, "Local", "l", "Me", "Mine", {"a.zip": BIG}, location=mine)
        self.assertEqual(downloader.Manifest(self.main / "Local").assets["l"].get("location"), mine)
        self.assertEqual(space.copies([self.main], hidden={tag_key("Booth", "Secret")})["groups"], [])
        self.assertEqual(len(space.copies([self.main])["groups"][0]["copies"]), 2, "your own folder isn't Hoard's to free")

    def test_a_missing_folder_or_a_planted_link_is_skipped(self):
        put(self.main, "Booth", "1", "K", "A", {"a.zip": BIG})
        folder = put(self.main, "Booth", "2", "K", "B", {"a.zip": BIG})
        (folder / "a.zip").unlink()
        (folder / "a.zip").symlink_to(self.main / "Booth" / "K" / "A" / "a.zip")
        found = space.copies([self.main, Path(self.tmp.name) / "unplugged"])
        self.assertEqual(found, {"groups": [], "unchecked": 0})



class Drives(IsolatedTestCase):
    """Issue #447: each library folder's drive, for Disk space's At a glance: its size and the room left, once per
    drive; a folder whose drive isn't connected says so, and nothing is listed or measured inside any folder."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.main, self.other = Path(self.tmp.name) / "main", Path(self.tmp.name) / "other"
        self.main.mkdir(), self.other.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_two_folders_on_one_drive_and_one_away(self):
        import collections
        usage = collections.namedtuple("usage", "total used free")(1000, 300, 700)
        # (the drive's figures as Hoard reads them, fixed: read live again here, a write in between could change them)
        with unittest.mock.patch.object(space.shutil, "disk_usage", return_value=usage) as read:
            found = space.drives([self.main, Path(self.tmp.name) / "unplugged", self.other])
        self.assertEqual(found[1], {"library": 1, "away": True})
        self.assertEqual((found[0]["library"], found[0]["drive"]), (0, 0))
        self.assertEqual((found[2]["library"], found[2]["drive"]), (2, 0), "the same drive as the first, named by it")
        self.assertEqual((found[0]["total"], found[0]["used"], found[0]["free"]), (1000, 300, 700))
        self.assertTrue(read.called, "from the drive itself")
        self.assertEqual(set(found[0]), {"library", "drive", "total", "used", "free"}, "only the drive's figures")

    def test_another_drive_and_a_link(self):
        real_stat = os.stat
        def stat(path, *a, **k):   # (the second folder on a drive of its own)
            st = real_stat(path, *a, **k)
            if Path(path) == self.other:
                return os.stat_result((st.st_mode, st.st_ino, st.st_dev + 1) + tuple(st)[3:])
            return st
        link = Path(self.tmp.name) / "link"
        link.symlink_to(self.main)
        with unittest.mock.patch.object(space.os, "stat", stat):
            found = space.drives([self.main, self.other, link])
        self.assertEqual([f.get("drive") for f in found], [0, 1, None])
        self.assertTrue(found[2]["away"], "a link in place of a library folder isn't read, as copies doesn't")

    def test_a_drive_is_known_by_its_number_and_size(self):
        """Windows' device number is the volume's serial: two drives can share it (0 on some virtual and network
        drives, the same on a cloned disk), so a drive is known by its number and its size, and 0 by neither."""
        import collections
        usage = collections.namedtuple("usage", "total used free")
        sizes = {self.main: usage(500, 100, 400), self.other: usage(900, 100, 800)}
        real_stat = os.stat
        for serial in (7, 0):
            def stat(path, *a, **k):   # (both folders on drives with this serial)
                st = real_stat(path, *a, **k)
                return os.stat_result((st.st_mode, st.st_ino, serial) + tuple(st)[3:]) if Path(path) in sizes else st
            with self.subTest(serial=serial), unittest.mock.patch.object(space.os, "stat", stat), \
                    unittest.mock.patch.object(space.shutil, "disk_usage", lambda p: sizes[Path(p)]):
                found = space.drives([self.main, self.other])
                self.assertEqual([f["drive"] for f in found], [0, 1], "two drives, each with its own size and room")
                self.assertEqual([f["total"] for f in found], [500, 900])
        same = {self.main: usage(500, 100, 400), self.other: usage(500, 100, 400)}
        with unittest.mock.patch.object(space.os, "stat", lambda p, *a, **k: os.stat_result((0o40755, 1, 0) + (0,) * 7)), \
                unittest.mock.patch.object(space.shutil, "disk_usage", lambda p: same[Path(p)]):
            self.assertEqual([f["drive"] for f in space.drives([self.main, self.other])], [0, 1], "0 is never trusted")

    def test_from_the_server(self):
        from hoard import config, server
        import threading, json, urllib.request
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.main), "setup_done": True},
                               lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/api/space",
                                         headers={"X-Hoard-Key": srv.key, "Origin": f"http://127.0.0.1:{srv.server_address[1]}"})
            with urllib.request.urlopen(req) as r:
                body = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    body = __import__("gzip").decompress(body)
            got = json.loads(body)
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual(got["drives"][0]["library"], 0)
        self.assertGreater(got["drives"][0]["total"], 0)


if __name__ == "__main__":
    unittest.main()


class WhatDiskSpaceShows(IsolatedTestCase):
    """The Disk space view in Downloads (downloads.js), run in Node with what it needs from the page stood in."""

    def run_page(self, script: str):
        """Run script after Downloads' own sort, view and address functions, with the page around them stood in;
        it prints what it found, as JSON."""
        import json
        import re
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("needs Node.js")
        web = Path(space.__file__).parent / "web"
        page = (web / "downloads.js").read_text(encoding="utf-8")
        shared = (web / "shared.js").read_text(encoding="utf-8")
        whole = lambda src, name: re.search(rf"^(?:async )?function {name}\(.*?^\}}$", src, re.S | re.M).group(0)  # noqa: E731
        parts = [whole(shared, "sortFrom"), whole(page, "showView"), whole(page, "readHash"), whole(page, "saveHash"),
                 whole(page, "spaceBar"), whole(page, "renderIntegrity"), whole(page, "glanceFreeable")]
        shown = re.search(r"^const sortShown = .*$", page, re.M)
        stand_ins = """
const UI = { sort: "added" }, VIEWS = { downloads: 1, updates: 1, space: 1 }, PRODUCT_TYPES = {}, LOCAL_SOURCES = {};
const SORTS = { name: 1, creator: 1, store: 1, added: 1, season: 1, size: 1 };
const state = { view: "downloads", space: "", q: "", store: "", lib: "", source: "", group: null, tags: new Set(),
                types: new Set(), creator: "", sort: "added", spaceSort: "size", set: "", ptype: "" };
let SPACE = null, openId = null, DATA = { privacy: {}, assets: [], integrity: {} }, address = "";
const sel = { ids: new Set() }, location = { hash: "" }, tr = (k, ...v) => k.replace(/\\{(\\d)\\}/g, (_, i) => v[i]);
const esc = s => String(s), sizeText = n => n + " B", ago = () => "", dupeGroups = () => [], dupeIds = () => new Set();
const takesSpace = () => true, isLocal = () => false, dupesPanel = () => "", featureOn = () => true;
const setSearch = () => {}, closeDetail = () => {}, render = () => {}, loadSpace = () => {}, setAddress = p => { address = p.toString(); };
const el = { innerHTML: "", drawn: null }, $ = () => el;
const HoardUI = { lists: { show: (box, part, m) => { box.drawn = m; } } };   // (what's drawn: the model ui/lists.js is given)
const shownSort = () => typeof sortShown === "function" ? sortShown() : state.sort;
"""
        script = stand_ins + "\n".join(parts) + "\n" + (shown.group(0) if shown else "") + "\n(async () => {\n" + script + "\n})();"
        out = subprocess.run([node, "-e", script], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        return json.loads(out.stdout)

    def test_disk_space_never_changes_the_sort_you_chose(self):
        """Opening Disk space switched Sort to Largest, and it could stay Largest after leaving. Now Disk space shows
        biggest first in a sort of its own, and the one you chose is there as you leave, however you leave."""
        seen = self.run_page("""
const out = [];
await showView("space"); out.push([shownSort(), state.sort]);
saveHash(); out.push(address);
await showView("downloads"); out.push([shownSort(), state.sort]);
location.hash = "#view=space&sort=size"; readHash(); out.push([shownSort(), state.sort]);   // (Back, a reload, a link)
location.hash = "#store=Booth"; readHash(); out.push([shownSort(), state.sort]);   // (left by a link)
location.hash = "#view=space&sort=creator"; readHash(); out.push([shownSort(), state.sort]);
console.log(JSON.stringify(out));
""")
        self.assertEqual(seen, [["size", "added"], "view=space", ["added", "added"], ["size", "added"], ["added", "added"],
                                ["creator", "added"]])

    def test_files_not_checked_yet_arent_called_none(self):
        """With files not fingerprinted yet, Same file kept twice said "None here." Now it says none were found so far,
        and the sidebar's Check now isn't shown a second time beside Disk space's own."""
        seen = self.run_page("""
state.view = "space"; SPACE = { of: new Map(), saving: 0, unchecked: 3, projects: 1, files: new Map() };
const copies = glanceFreeable([]).find(f => f.key === "copies").detail;
DATA.assets = [{ size: 1 }]; renderIntegrity(); const side = el.drawn.check ? 1 : 0;   // (the sidebar's Check now)
const bar = spaceBar().notes.filter(n => n.check).length;   // (Disk space's own)
SPACE.unchecked = 0; const none = glanceFreeable([]).find(f => f.key === "copies").detail;
console.log(JSON.stringify([copies, none, side + bar]));
""")
        self.assertEqual(seen, ["None found so far. Some files haven't been checked yet.", "None here.", 1])
