"""The open asset manifest (docs/ASSET-MANIFEST.md): what a creator says of an asset, checked, read from a folder or a
zip without extracting it, used by Local, and never a reason to reach a store."""
from __future__ import annotations

import io
import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from tests.installed import needs
from hoard import asset_manifest as am, cli, config, downloader, local, safety
from hoard.downloader import Manifest

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
REPO = Path(__file__).resolve().parent.parent


def manifest(**changes) -> dict:
    """The docs' example, with changes (a value of None takes that field out)."""
    m = {**am.example(), **changes}
    return {k: v for k, v in m.items() if v is not None}


def problems(m) -> list[str]:
    """What's wrong with a manifest ([] when it checks out)."""
    try:
        am.parse(m if isinstance(m, (str, bytes)) else json.dumps(m))
        return []
    except am.ManifestError as e:
        return e.problems


def folder(m=None, files=("CyberpunkJacket.unitypackage", "preview.png")) -> Path:
    """An asset's folder with its files (and its manifest, when given)."""
    d = Path(tempfile.mkdtemp()) / "Cyberpunk Jacket"
    d.mkdir()
    for f in files:
        (d / f).parent.mkdir(parents=True, exist_ok=True)
        (d / f).write_bytes(PNG if f.endswith(".png") else b"package")
    if m is not None:
        (d / am.NAME).write_text(m if isinstance(m, str) else json.dumps(m), "utf-8")
    return d


def never(*a, **k):
    """A stand-in for anything that would reach the network."""
    raise AssertionError("a manifest is never a reason to reach a store")


class TheFormat(IsolatedTestCase):
    def test_the_example_checks_out_and_its_link_is_kept_as_a_public_page(self):
        self.assertEqual(problems(manifest()), [])
        got = am.parse(json.dumps(manifest(store_links={"booth": "https://booth.pm/en/items/1234567?ref=x#pics"})))
        self.assertEqual(got["store_links"], {"booth": "https://booth.pm/en/items/1234567"})
        self.assertEqual(am.parse(b"\xef\xbb\xbf" + json.dumps(manifest()).encode())["name"], "Cyberpunk Jacket",
                         "a byte-order mark, as some editors write")

    def test_the_docs_example_is_the_readers(self):
        doc = (REPO / "docs" / "ASSET-MANIFEST.md").read_text("utf-8")
        shown = json.loads(doc.split("```json", 1)[1].split("```", 1)[0])
        self.assertEqual(shown, am.example())

    def test_what_is_refused(self):
        for name, m in [
            ("not JSON", "{"), ("not UTF-8", b"\xff\xfe{}"), ("too large", b" " * (am.MAX_BYTES + 1)),
            ("a member twice", '{"name": "A", "name": "B"}'),
            ("a later version", manifest(schema_version=2)), ("a field of its own", manifest(price="10")),
            ("no files", manifest(files=[])), ("no version", manifest(version=None)),
            ("an ID with capitals", manifest(asset_id="Example.Jacket")), ("an ID in one part", manifest(asset_id="jacket")),
            ("a version with spaces", manifest(version="2 4")), ("an unknown kind", manifest(category="Hat")),
            ("a hidden character", manifest(name="Cyberpunk\u202eJacket")), ("spaces in a run", manifest(creator="A  B")),
            ("an avatar twice", manifest(compatible_avatars=["Rusk", "rusk"])),
            ("a path up", manifest(files=["../x.unitypackage"])), ("an absolute path", manifest(files=["/x"])),
            ("a backslash", manifest(files=["a\\b"])), ("a drive", manifest(files=["C:/x"])),
            ("a file twice", manifest(files=["A.zip", "a.zip"])), ("the manifest itself", manifest(files=["asset-manifest.json"])),
            ("a picture that isn't one", manifest(thumbnail="readme.txt")),
            ("a Gumroad download page", manifest(store_links={"gumroad": "https://gumroad.com/d/0123456789abcdef"})),
            ("Jinxxy's inventory", manifest(store_links={"jinxxy": "https://jinxxy.com/my/inventory"})),
            ("a Jinxxy page as Booth", manifest(store_links={"booth": "https://jinxxy.com/kitsu/Tail"})),
            ("an itch.io download page", manifest(store_links={"itch": "https://kitsu.itch.io/paw/download/abc"})),
            ("another site as Booth", manifest(store_links={"booth": "https://example.com/items/1"})),
            ("plain http", manifest(store_links={"booth": "http://booth.pm/en/items/1"})),
            ("a store Hoard doesn't know", manifest(store_links={"steam": "https://store.steampowered.com/app/1"})),
        ]:
            with self.subTest(name):
                self.assertTrue(problems(m), name)

    def test_hoards_own_goes_without_what_a_manifest_cant_name(self):
        entry = {"store": "Booth", "name": "Cyber Jacket", "creator": "Kitsu", "files": ["a.unitypackage"],
                 "page": "https://booth.pm/en/items/1234567"}
        m = am.from_catalog(entry, "1234567", None, "1.0", "_thumbnail.avif")
        self.assertNotIn("thumbnail", m, "an AVIF picture isn't one a manifest names")
        self.assertEqual(m["store_links"], {"booth": "https://booth.pm/en/items/1234567"}, "the rest is kept")
        m = am.from_catalog({**entry, "page": "https://booth.pm/en/search/jacket"}, "1234567", None, "1.0", "_thumbnail.avif")
        self.assertEqual((m.get("store_links"), m.get("thumbnail"), m["files"]), (None, None, ["a.unitypackage"]))
        m = am.from_catalog({**entry, "page": "https://booth.pm/en/search/jacket"}, "1234567", None, "1.0", "_thumbnail.png")
        self.assertEqual((m.get("store_links"), m["thumbnail"]), (None, "_thumbnail.png"))
        self.assertIsNone(am.from_catalog({**entry, "files": []}, "1", None, "1.0", None), "never without its files")

    def test_its_shape_is_a_published_schema(self):
        published = json.loads((REPO / "docs" / "schemas" / am.SCHEMA).read_text("utf-8"))
        self.assertEqual(published["$id"], f"https://hoard.furryup.link/schemas/{am.SCHEMA}")
        self.assertEqual(sorted(published["properties"]["category"]["enum"]), sorted(am.CATEGORIES))
        self.assertEqual(sorted(published["properties"]["store_links"]["properties"]), sorted(am.STORES))


class ReadingIt(IsolatedTestCase):
    def test_a_folder_and_what_it_lists(self):
        self.assertEqual(am.find(folder(manifest()))["version"], "2.4.0")
        self.assertIsNone(am.find(folder()), "none there")
        with self.assertRaises(am.ManifestError) as said:
            am.find(folder(manifest(), files=["preview.png"]))
        self.assertIn("CyberpunkJacket.unitypackage", str(said.exception))
        with self.assertRaises(am.ManifestError):
            am.find(folder(manifest(), files=["CyberpunkJacket.unitypackage"]))   # (its thumbnail isn't there)
        self.assertTrue(am.find(folder(manifest(files=["cyberpunkjacket.UNITYPACKAGE"]))), "letter case aside")
        self.assertEqual(am.missing(manifest(files=["CyberpunkJacket.unitypackage", "preview.png"]), ["CyberpunkJacket.unitypackage"]),
                         ["preview.png"], "its picture, one of its files, said once")

    def test_a_link_out_of_the_folder_isnt_followed(self):
        outside = Path(tempfile.mkdtemp()) / "elsewhere.json"
        outside.write_text(json.dumps(manifest()), "utf-8")
        d = folder()
        try:
            os.symlink(outside, d / am.NAME)
        except (OSError, NotImplementedError):
            self.skipTest("no symbolic links here")
        with self.assertRaises(am.ManifestError):
            am.find(d)

    def test_a_zip_read_without_extracting_it(self):
        for base in ("", "Cyberpunk Jacket/"):
            with self.subTest(base=base or "at its top"):
                path = Path(tempfile.mkdtemp()) / "jacket.zip"
                with zipfile.ZipFile(path, "w") as z:
                    z.writestr(base + am.NAME, json.dumps(manifest()))
                    z.writestr(base + "CyberpunkJacket.unitypackage", b"package")
                    z.writestr(base + "preview.png", PNG)
                before = set(path.parent.iterdir())
                self.assertEqual(am.find(path)["asset_id"], "example-creator.cyberpunk-jacket")
                self.assertEqual(am.picture_of(path, "preview.png", 1024), (PNG, "png"))
                self.assertEqual(set(path.parent.iterdir()), before, "nothing extracted")
        path = Path(tempfile.mkdtemp()) / "big.zip"
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(am.NAME, " " * (am.MAX_BYTES * 50))
        with self.assertRaises(am.ManifestError):
            am.find(path)

    def test_a_zip_made_in_finder(self):
        """macOS Finder's zips carry __MACOSX/ beside the asset's one top folder, and .DS_Store inside it: neither
        is the asset's, so its manifest is found and checks out, and its picture is read."""
        path = Path(tempfile.mkdtemp()) / "jacket.zip"
        with zipfile.ZipFile(path, "w") as z:
            for name, data in (("Cyberpunk Jacket/" + am.NAME, json.dumps(manifest()).encode()),
                               ("Cyberpunk Jacket/CyberpunkJacket.unitypackage", b"package"),
                               ("Cyberpunk Jacket/preview.png", PNG), ("Cyberpunk Jacket/.DS_Store", b"x"),
                               ("__MACOSX/Cyberpunk Jacket/._preview.png", b"x"), ("__MACOSX/._Cyberpunk Jacket", b"x")):
                z.writestr(name, data)
        self.assertEqual(am.find(path)["version"], "2.4.0")
        self.assertEqual(am.picture_of(path, "preview.png", 1024), (PNG, "png"))

    def test_the_command_line_says_what_is_wrong(self):
        good, bad = folder(manifest()), folder(manifest(), files=["preview.png"])
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out, self.assertRaises(SystemExit) as code:
            cli.main(["manifest", str(good), str(good / am.NAME)])
        self.assertEqual(code.exception.code, 0)
        self.assertIn("OK (Cyberpunk Jacket 2.4.0 by Example Creator", out.getvalue())
        with mock.patch("sys.stdout", new_callable=io.StringIO) as out, self.assertRaises(SystemExit) as code:
            cli.main(["manifest", str(bad)])
        self.assertEqual(code.exception.code, 2)
        self.assertIn("not in the asset: CyberpunkJacket.unitypackage", out.getvalue())


class InLocal(IsolatedTestCase):
    def setUp(self):
        super().setUp()
        self.root = Path(tempfile.mkdtemp())
        self.cfg = {**config.load_config(), "root": str(self.root)}
        patches = [mock.patch.object(safety, "_connect_public", never), mock.patch.object(safety, "fetch_public", never),
                   mock.patch.object(local, "build_catalog", lambda *a, **k: None)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)

    def test_what_its_creator_says_fills_it_in(self):
        rec = local.add(self.cfg, self.root, str(folder(manifest(name="Cyber Jacket"))))
        self.assertEqual((rec["name"], rec["creator"]), ("Cyber Jacket", "Example Creator"))
        self.assertEqual((rec["page_store"], rec["page"]), ("booth", "https://booth.pm/en/items/1234567"))
        self.assertEqual(rec["suggested_tags"], ["clothing", "novabeast", "rexouium"])
        self.assertEqual(rec["note"], "Novabeast, Rexouium", "the page says: For Novabeast, Rexouium.")
        self.assertEqual(rec["from_manifest"], {"asset_id": "example-creator.cyberpunk-jacket", "version": "2.4.0",
                                                "thumbnail": "preview.png", "dependencies": ["Poiyomi Toon Shader"]})
        dest = local.local_dir(self.root) / rec["folder"]
        self.assertEqual((dest / "_thumbnail.png").read_bytes(), PNG, "its picture, for its tile")
        kept = Manifest(local.local_dir(self.root)).assets[rec["key"]]
        self.assertEqual(kept["from_manifest"]["version"], "2.4.0", "kept with its record")

    def test_a_jinxxy_page_counts_kept_as_a_link_never_read(self):
        """A creator who sells on Jinxxy: their manifest counts, its Jinxxy page kept as the product's link (last of
        the stores: another store's page comes first), and never read, not even by Fill in from its page."""
        jinxxy = {"jinxxy": "https://jinxxy.com/kitsu/Tail?ref=x"}
        self.assertEqual(problems(manifest(store_links=jinxxy)), [])
        rec = local.add(self.cfg, self.root, str(folder(manifest(store_links=jinxxy))))
        self.assertEqual((rec["page_store"], rec["page"]), ("jinxxy", "https://jinxxy.com/kitsu/Tail"))
        self.assertEqual(rec["from_manifest"]["version"], "2.4.0", "it counts: Hoard ready")
        both = am.as_local(am.parse(json.dumps(manifest(store_links={**jinxxy, "booth": "https://booth.pm/en/items/1"}))))
        self.assertEqual(both["page"], ("booth", "https://booth.pm/en/items/1"))
        from hoard import wishlists
        with self.assertRaisesRegex(wishlists.LinkError, "no longer reads Jinxxy's pages"):
            wishlists.from_product_page(rec["page"], never)

    def test_what_you_typed_wins(self):
        rec = local.add(self.cfg, self.root, str(folder(manifest())), name="My jacket", creator="Me", note="Mine")
        self.assertEqual((rec["name"], rec["creator"], rec["note"]), ("My jacket", "Me", "Mine"))
        guessed = local.add(self.cfg, self.root, str(folder(manifest(asset_id="x.y"))), guessed_creator="Some Folder")
        self.assertEqual(guessed["creator"], "Example Creator", "over a folder's name")
        plain = local.add(self.cfg, self.root, str(folder()), guessed_creator="Some Folder")
        self.assertEqual(plain["creator"], "Some Folder")

    def test_one_that_doesnt_check_out_is_left_aside(self):
        rec = local.add(self.cfg, self.root, str(folder(manifest(store_links={"gumroad": "https://gumroad.com/d/abc"}))))
        self.assertEqual((rec["name"], rec["creator"]), ("Cyberpunk Jacket", "You"), "added as if it had none")
        self.assertNotIn("from_manifest", rec)
        self.assertNotIn("page", rec)

    def test_one_that_cant_be_read_is_left_aside(self):
        with mock.patch.object(am, "find", side_effect=OSError(13, "Permission denied")):
            rec = local.add(self.cfg, self.root, str(folder(manifest(name="Cyber Jacket"))))
        self.assertEqual((rec["name"], rec["creator"]), ("Cyberpunk Jacket", "You"), "added as if it had none")
        self.assertNotIn("from_manifest", rec)

    def test_a_picture_that_cant_be_kept(self):
        real = local.write_file_safely

        def full(path, *a, **k):
            if Path(path).name.startswith("_thumbnail."):
                raise OSError(28, "No space left on device")
            return real(path, *a, **k)
        with mock.patch.object(local, "write_file_safely", full):
            rec = local.add(self.cfg, self.root, str(folder(manifest())))
        self.assertEqual(rec["from_manifest"]["version"], "2.4.0", "added all the same")
        dest = local.local_dir(self.root) / rec["folder"]
        self.assertEqual(sorted(p.name for p in dest.iterdir()), ["CyberpunkJacket.unitypackage", am.NAME, "preview.png"],
                         "its files, without the picture for its tile")
        self.assertIn(rec["key"], Manifest(local.local_dir(self.root)).assets)

    def test_listed_where_it_is(self):
        rec = local.add(self.cfg, self.root, str(folder(manifest(thumbnail="art/cover.png"),
                                                       files=["CyberpunkJacket.unitypackage", "preview.png", "art/cover.png"])),
                        copy=False)
        own = local.local_dir(self.root) / rec["folder"]
        self.assertEqual([p.name for p in own.glob("_thumbnail.*")], ["_thumbnail.png"], "the one it names, copied")

    def test_a_dropped_folder_linked_where_it_is(self):
        """A folder dropped on Hoard's window (local.link, issue #479): each folder inside with a manifest is named by
        it, as one added is; one without keeps its folder's name."""
        jacket = folder(manifest(name="Cyber Jacket"))
        (jacket.parent / "Boots").mkdir()
        (jacket.parent / "Boots" / "Boots.unitypackage").write_bytes(b"package")
        done = local.link(self.cfg, self.root, str(jacket.parent), depth=1, group="Clothes")
        self.assertEqual(done["added"], 2)
        recs = {r["name"]: r for r in Manifest(local.local_dir(self.root)).assets.values()}
        self.assertEqual(sorted(recs), ["Boots", "Cyber Jacket"])
        self.assertEqual((recs["Cyber Jacket"]["creator"], recs["Cyber Jacket"]["from_manifest"]["version"]),
                         ("Example Creator", "2.4.0"))
        self.assertEqual(recs["Cyber Jacket"]["location"], str(jacket), "listed where it is")
        self.assertNotIn("from_manifest", recs["Boots"])
        self.assertEqual({r["group"] for r in recs.values()}, {"Clothes"})

    def test_a_zip(self):
        path = Path(tempfile.mkdtemp()) / "jacket.zip"
        with zipfile.ZipFile(path, "w") as z:
            z.writestr(am.NAME, json.dumps(manifest()))
            z.writestr("CyberpunkJacket.unitypackage", b"package")
            z.writestr("preview.png", PNG)
        rec = local.add(self.cfg, self.root, str(path))
        self.assertEqual(rec["name"], "Cyberpunk Jacket")
        self.assertEqual([f["path"] for f in rec["files"].values()], ["jacket.zip"], "the zip, as it is")

    def test_add_to_local_says_what_it_names_it(self):
        """Add to Local's preview names each package as adding it does (its manifest first) and marks it Hoard
        ready: for a folder of folders, and for one folder added whole."""
        import http.client
        import threading
        from hoard import server
        from hoard.safety import ACCESS_HEADER
        parent = Path(tempfile.mkdtemp())
        folder(manifest()).rename(parent / "jacket_v2.4")
        (parent / "Fox Base").mkdir()
        (parent / "Fox Base" / "Fox.unitypackage").write_bytes(b"package")
        (parent / "Broken").mkdir()
        (parent / "Broken" / am.NAME).write_text(json.dumps(manifest()), "utf-8")   # (its files aren't there)
        got = local.split(self.root, str(parent), 1, True)["packages"]
        self.assertEqual([(p["name"], p["creator"], p["ready"]) for p in got],
                         [("Broken", "", False), ("Fox Base", "", False), ("Cyberpunk Jacket", "Example Creator", True)])
        self.assertEqual(got[2]["note"], "Novabeast, Rexouium")
        rec = local.add(self.cfg, self.root, got[2]["path"], guessed_creator=got[2]["creator"])
        self.assertEqual((rec["name"], rec["creator"]), (got[2]["name"], got[2]["creator"]), "what it said is what it adds")

        srv = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)

        def preview(path, depth):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=20)
            c.request("POST", "/api/local/preview", body=json.dumps({"path": str(path), "depth": depth}),
                      headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
            r = c.getresponse()
            data = json.loads(r.read() or b"{}")
            c.close()
            return r.status, data
        status, data = preview(parent / "jacket_v2.4", 0)
        self.assertEqual(status, 200, data)
        self.assertEqual(data["packages"], [{"rel": "", "name": "Cyberpunk Jacket", "creator": "Example Creator",
                                             "added": False, "ready": True, "note": "Novabeast, Rexouium"}])
        status, data = preview(parent / "Fox Base", 0)
        self.assertEqual(data["packages"], [{"rel": "", "name": "Fox Base", "creator": "", "added": False, "ready": False}])
        self.assertEqual(preview(parent / "nowhere", 0)[0], 400)
        self.assertEqual(preview(parent, False)[0], 400, "not a choice")
        status, data = preview(parent, 1)
        self.assertEqual([p["ready"] for p in data["packages"]], [False, False, True])

    def test_its_details_say_hoard_ready(self):
        from hoard import downloads
        with mock.patch.object(local, "build_catalog", downloader.build_catalog):
            ready = local.add(self.cfg, self.root, str(folder(manifest())))
            plain = local.add(self.cfg, self.root, str(folder()), name="Plain")
        self.assertEqual(downloader.local_manifests(self.root)[ready["folder"]]["version"], "2.4.0")
        index = downloads.build_index(self.root, downloader.collect_catalog(self.cfg, self.root)[0])
        by_name = {a["name"]: a for a in index["assets"]}
        self.assertEqual(by_name["Cyberpunk Jacket"]["manifest"]["version"], "2.4.0")
        self.assertIsNone(by_name["Plain"]["manifest"])
        shown = (REPO / "ui" / "ProductFrame.svelte").read_text("utf-8")
        self.assertIn(">Hoard ready</span>", shown, "the details' chip")
        self.assertNotIn("Hoard ready", plain.get("note") or "")

    def test_a_changed_record_is_checked_on_reading(self):
        store_dir = Path(tempfile.mkdtemp()) / "Local"
        good = {"asset_id": "a.b", "version": "1.0"}
        for value, kept in [(good, good), ({**good, "thumbnail": "../x.png"}, None), ({**good, "extra": 1}, None),
                            ({**good, "dependencies": ["Poiyomi"]}, {**good, "dependencies": ["Poiyomi"]}),
                            ({**good, "dependencies": ["a\u202eb"]}, None), ({**good, "dependencies": "Poiyomi"}, None),
                            ({"asset_id": "A B", "version": "1"}, None), ("a.b", None)]:
            with self.subTest(value=value):
                data = {"assets": {"local-0123456789ab": {"name": "x", "creator": "y", "folder": "y/x", "files": {},
                                                          "from_manifest": value}}}
                rec = downloader.clean_manifest(data, store_dir)[0]["assets"]["local-0123456789ab"]
                self.assertEqual(rec.get("from_manifest"), kept)
        data = {"assets": {"1": {"name": "x", "creator": "y", "folder": "y/x", "files": {}, "from_manifest": good}}}
        self.assertNotIn("from_manifest", downloader.clean_manifest(data, Path(tempfile.mkdtemp()) / "Booth")[0]["assets"]["1"],
                         "only Local's")


class OnTheLocalPage(IsolatedTestCase):
    """What a manifest gives in Local's window and a product's details, as main draws them in Svelte (SplitList.svelte,
    DownloadDetail.svelte): Hoard ready's chip in the preview of a folder added whole and of each folder split, the
    details' Hoard ready, and the maker's button."""

    @needs("playwright")
    def test_hoard_ready_in_the_preview_and_the_details(self):
        import shutil
        import threading
        from playwright.sync_api import sync_playwright
        from hoard import server
        src = folder(manifest())
        parent = src.parent
        self.addCleanup(shutil.rmtree, parent, True)
        (parent / "Plain Kit").mkdir()
        (parent / "Plain Kit" / "Kit.unitypackage").write_bytes(b"package")
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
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
            page.locator("#storeSeg [data-store='Local'][aria-checked='true']").wait_for()
            page.click("#localAdd")
            page.locator("#localPanel.win:not([hidden])").wait_for()
            # added whole: the package its manifest names, with the chip, and a note; its fields say what it says
            page.fill("#localPath", str(src))
            page.locator("#localPath").dispatch_event("change")   # (as leaving the field does)
            page.locator("#localPreview .ready-chip").wait_for()
            said = page.locator("#localPreview").inner_text()
            for words in ("Hoard ready", "Cyberpunk Jacket", "by Example Creator", "Leave a field empty to use what it says."):
                self.assertIn(words, said)
            self.assertEqual(page.locator("#localName").get_attribute("placeholder"), "Cyberpunk Jacket")
            self.assertEqual(page.locator("#localCreator").get_attribute("placeholder"), "Example Creator")
            # split: each folder, the chip only on the one with a manifest
            page.fill("#localPath", str(parent))
            page.locator("#localPath").dispatch_event("change")
            page.select_option("#localDepth", "1")
            page.locator("#localPreview li", has_text="Plain Kit").wait_for()
            self.assertEqual(page.locator("#localPreview .ready-chip").count(), 1)
            self.assertEqual(page.locator("#localPreview li", has=page.locator(".ready-chip")).inner_text().split("\n")[0].strip(),
                             "Hoard ready Cyberpunk Jacket by Example Creator")
            # added: its details say Hoard ready, and offer the maker
            page.select_option("#localDepth", "0")
            page.fill("#localPath", str(src))
            page.locator("#localPath").dispatch_event("change")   # (as leaving the field does)
            page.locator("#localPreview .ready-chip").wait_for()
            page.click("#localGo")
            page.locator("#grid .slot", has_text="Cyberpunk Jacket").wait_for(timeout=20000)
            page.locator("#grid .slot", has_text="Cyberpunk Jacket").click()
            page.locator("#detail .d-ready .ready-chip").wait_for()
            self.assertIn("Described by its creator: version 2.4.0.", page.locator("#detail .d-ready").inner_text())
            self.assertEqual(page.locator("#detail .actions [data-act='manifest']").inner_text(), "Asset manifest…")
            self.assertEqual(errors, [])


class BesideTheDownloads(IsolatedTestCase):
    """The asset-manifest.json Hoard writes beside each product downloaded from a store it still reads, so the folder
    says what it is if the store can't be reached one day."""

    def setUp(self):
        super().setUp()
        self.root = Path(tempfile.mkdtemp())
        self.cfg = {**config.load_config(), "root": str(self.root)}
        patches = [mock.patch.object(safety, "_connect_public", never), mock.patch.object(safety, "fetch_public", never)]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)

    def product(self, store, key, name, files, url=None, creator="Kitsu"):
        """A downloaded product: its record in its store's _manifest.json, and its files on disk."""
        m = Manifest(self.root / store)
        rec = m.record(key, creator, name)
        rec.update(url=url, library_id=key, files={f"f{i}": {"path": f, "size": 7} for i, f in enumerate(files)})
        m.save()
        folder = self.root / store / rec["folder"]
        for f in files:
            (folder / f).parent.mkdir(parents=True, exist_ok=True)
            (folder / f).write_bytes(PNG if f.endswith(".png") else b"package")
        return folder

    def written(self, folder):
        return json.loads((folder / am.NAME).read_text("utf-8")) if (folder / am.NAME).exists() else None

    def test_one_from_a_store_hoard_still_reads(self):
        jacket = self.product("Booth", "1234567", "Cyber Jacket", ["Jacket_v2.4.unitypackage", "readme.txt"],
                              url="https://booth.pm/ja/items/1234567")
        (jacket / "_thumbnail.png").write_bytes(PNG)
        downloader.build_catalog(self.cfg, self.root)
        m = self.written(jacket)
        self.assertEqual({k: m[k] for k in ("asset_id", "name", "creator", "version", "thumbnail", "files")},
                         {"asset_id": "booth.1234567", "name": "Cyber Jacket", "creator": "Kitsu", "version": "2.4",
                          "thumbnail": "_thumbnail.png", "files": ["Jacket_v2.4.unitypackage", "readme.txt"]})
        self.assertEqual(m["store_links"], {"booth": "https://booth.pm/ja/items/1234567"})
        self.assertTrue(m["generator"].startswith("Hoard "), "marked as Hoard's, not the creator's")
        self.assertNotIn("category", m, "Hoard's guess from its name isn't said for the creator")
        self.assertEqual(am.in_folder(jacket)["asset_id"], "booth.1234567", "it checks out as any manifest does")
        self.assertTrue(am.hoards_own(jacket))

    def test_its_picture_an_avif_one(self):
        jacket = self.product("Booth", "1234567", "Cyber Jacket", ["Jacket_v2.4.unitypackage"],
                              url="https://booth.pm/ja/items/1234567")
        (jacket / "_thumbnail.avif").write_bytes(b"avif")
        downloader.build_catalog(self.cfg, self.root)
        m = self.written(jacket)
        self.assertIsNotNone(m, "written all the same")
        self.assertNotIn("thumbnail", m, "a manifest names a PNG, JPEG, WebP or GIF picture")
        self.assertEqual(m["store_links"], {"booth": "https://booth.pm/ja/items/1234567"})

    def test_no_version_in_its_names_is_the_day_its_files_came(self):
        pack = self.product("Gumroad", "abc_DEF", "Pack", ["pack.zip"])
        os.utime(pack / "pack.zip", (1767225600, 1767225600))   # 2026-01-01, around midnight UTC
        downloader.build_catalog(self.cfg, self.root)
        m = self.written(pack)
        self.assertEqual(m["asset_id"], "gumroad.abc-def")
        self.assertRegex(m["version"], r"^(2025\.12\.31|2026\.1\.1)$")

    def test_none_for_jinxxy_or_local(self):
        hat = self.product("Jinxxy", "j1", "Hat", ["hat.unitypackage"])
        mine = local.add(self.cfg, self.root, str(folder()))
        downloader.build_catalog(self.cfg, self.root)
        self.assertIsNone(self.written(hat), "a store Hoard no longer reads")
        self.assertFalse((local.local_dir(self.root) / mine["folder"] / am.NAME).exists(), "your own: yours to describe")

    def test_never_over_the_creators_or_yours(self):
        shipped = self.product("Booth", "1", "Shipped", ["a.unitypackage", am.NAME])
        (shipped / am.NAME).write_text(json.dumps(manifest(files=["a.unitypackage"])), "utf-8")
        yours = self.product("Booth", "2", "Yours", ["b.unitypackage"])
        (yours / am.NAME).write_text("{ my notes }", "utf-8")
        before = [(shipped / am.NAME).read_bytes(), (yours / am.NAME).read_bytes()]
        downloader.build_catalog(self.cfg, self.root)
        self.assertEqual([(shipped / am.NAME).read_bytes(), (yours / am.NAME).read_bytes()], before)
        self.assertFalse(am.hoards_own(shipped))

    def test_kept_up_to_date_and_deleted_with_hoards_files(self):
        jacket = self.product("Booth", "1234567", "Cyber Jacket", ["Jacket_v2.4.unitypackage"])
        downloader.build_catalog(self.cfg, self.root)
        stamp = (jacket / am.NAME).stat().st_mtime_ns
        downloader.build_catalog(self.cfg, self.root)
        self.assertEqual((jacket / am.NAME).stat().st_mtime_ns, stamp, "unchanged: not written again")
        m = Manifest(self.root / "Booth")
        m.assets["1234567"]["files"] = {"f0": {"path": "Jacket_v2.5.unitypackage", "size": 7}}
        m.save()
        (jacket / "Jacket_v2.5.unitypackage").write_bytes(b"package")
        downloader.build_catalog(self.cfg, self.root)
        self.assertEqual(self.written(jacket)["version"], "2.5", "a new version's files: its manifest follows")
        from hoard.tags import tag_key
        downloader.delete_downloaded_files(self.cfg, self.root, {tag_key("Booth", "Cyber Jacket", "1234567")})
        self.assertFalse((jacket / am.NAME).exists(), "Hoard's own goes with the files it describes")

    def test_added_to_local_it_says_hoard_described_it(self):
        jacket = self.product("Booth", "1234567", "Cyber Jacket", ["Jacket_v2.4.unitypackage"])
        downloader.build_catalog(self.cfg, self.root)
        elsewhere = Path(tempfile.mkdtemp()) / "Cyber Jacket"
        __import__("shutil").copytree(jacket, elsewhere)
        rec = local.add(self.cfg, self.root, str(elsewhere))
        self.assertEqual(rec["name"], "Cyber Jacket")
        self.assertTrue(rec["from_manifest"]["generator"].startswith("Hoard "))


class WhatItsManifestSays(IsolatedTestCase):
    """What the Downloads index makes of manifests: a download's own (its creator's or Hoard's), the same asset on
    two stores by its creator's asset_id, and what each needs, looked for among your downloads."""

    def setUp(self):
        super().setUp()
        self.root = Path(tempfile.mkdtemp())
        self.cfg = {**config.load_config(), "root": str(self.root)}

    def product(self, store, key, name, files, creator="Kitsu"):
        m = Manifest(self.root / store)
        rec = m.record(key, creator, name)
        rec.update(library_id=key, files={f"f{i}": {"path": f, "size": 7} for i, f in enumerate(files)})
        m.save()
        folder = self.root / store / rec["folder"]
        folder.mkdir(parents=True, exist_ok=True)
        for f in files:
            (folder / f).write_bytes(b"package")
        return folder

    def index(self):
        from hoard import downloads
        downloader.build_catalog(self.cfg, self.root)
        catalog = downloader.collect_catalog(self.cfg, self.root)[0]
        return {a["name"]: a for a in downloads.build_index(self.root, catalog)["assets"]}

    def test_the_same_asset_on_two_stores_and_what_it_needs(self):
        theirs = {**manifest(name="Cyber Jacket", files=["a.unitypackage"], dependencies=["Poiyomi Toon Shader", "Some Tool"])}
        booth = self.product("Booth", "1", "サイバージャケット", ["a.unitypackage"])
        (booth / am.NAME).write_text(json.dumps(theirs), "utf-8")
        gum = self.product("Gumroad", "x", "Cyber Jacket (EN)", ["a.unitypackage"], creator="Kitsu Studio")
        (gum / am.NAME).write_text(json.dumps(theirs), "utf-8")
        self.product("Booth", "2", "Poiyomi Toon Shader 9.0", ["poi.unitypackage"], creator="Poiyomi")
        by = self.index()
        jp, en = by["サイバージャケット"], by["Cyber Jacket (EN)"]
        self.assertEqual(jp["also_in"], [{"id": en["id"], "store": "Gumroad"}], "one asset, by its creator's ID, whatever its names")
        self.assertEqual(jp["manifest"]["needs"], [{"name": "Poiyomi Toon Shader", "have": [{"id": by["Poiyomi Toon Shader 9.0"]["id"], "store": "Booth"}]},
                                                   {"name": "Some Tool", "have": []}])
        poi = by["Poiyomi Toon Shader 9.0"]
        self.assertTrue(poi["manifest"]["generator"].startswith("Hoard "), "Hoard's own, beside it")
        self.assertEqual(poi["also_in"], [], "never matched by the IDs Hoard writes")

    def test_one_zip_with_its_creators_inside(self):
        """A download that's one zip with its creator's manifest inside: that's the one, and Hoard writes none."""
        theirs = manifest(files=["a.unitypackage"], thumbnail=None)
        jacket = self.product("Booth", "3", "Jacket Zip", ["jacket.zip"])
        with zipfile.ZipFile(jacket / "jacket.zip", "w") as z:
            z.writestr("Jacket/" + am.NAME, json.dumps(theirs))
            z.writestr("Jacket/a.unitypackage", b"package")
            z.writestr("__MACOSX/Jacket/._a.unitypackage", b"x")
        plain = self.product("Booth", "4", "Plain Zip", ["plain.zip"])
        with zipfile.ZipFile(plain / "plain.zip", "w") as z:
            z.writestr("a.unitypackage", b"package")
        by = self.index()
        self.assertFalse((jacket / am.NAME).exists(), "Hoard writes none beside it")
        said = by["Jacket Zip"]["manifest"]
        self.assertEqual((said["asset_id"], said["version"], said.get("generator")),
                         ("example-creator.cyberpunk-jacket", "2.4.0", None))
        self.assertTrue((plain / am.NAME).exists(), "one without: Hoard's, as for any download")
        self.assertTrue(by["Plain Zip"]["manifest"]["generator"].startswith("Hoard "))
        (jacket / am.NAME).write_text(json.dumps(am.from_catalog({"store": "Booth", "name": "Jacket Zip", "creator": "Kitsu",
                                                                  "files": ["jacket.zip"]}, "3", None, "1.0", None)), "utf-8")
        self.assertEqual(self.index()["Jacket Zip"]["manifest"]["asset_id"], "example-creator.cyberpunk-jacket",
                         "the creator's over one Hoard wrote before")

    def test_the_schema_is_where_its_id_says(self):
        """The schema's $id is its address on Hoard's website, where the website publishes the same file."""
        schema = json.loads((REPO / "docs/schemas" / am.SCHEMA).read_text("utf-8"))
        self.assertEqual(schema["$id"], f"https://hoard.furryup.link/schemas/{am.SCHEMA}")
        self.assertEqual((REPO / "site/schemas" / am.SCHEMA).read_bytes(), (REPO / "docs/schemas" / am.SCHEMA).read_bytes())


class TheAppsMaker(IsolatedTestCase):
    """The maker in Hoard's window (ui/ManifestMaker.svelte, hoard/api/manifest.py): a folder's files and the manifest
    there, a draft checked as any manifest is, saved at the folder's top, never over yours unasked."""

    def setUp(self):
        super().setUp()
        import threading
        from hoard import server
        self.root = Path(tempfile.mkdtemp())
        self.cfg = {**config.load_config(), "root": str(self.root)}
        self.srv = server.AppServer(("127.0.0.1", 0), self.cfg, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def post(self, path, body):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request("POST", path, body=json.dumps(body), headers={"Content-Type": "application/json", safety.ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    def test_a_folder_of_yours(self):
        mine = folder(files=("CyberpunkJacket.unitypackage", "preview.png", "docs/readme.txt"))
        status, data = self.post("/api/manifest/open", {"path": str(mine)})
        self.assertEqual(status, 200, data)
        self.assertEqual((data["files"], data["pictures"], data["existing"]),
                         (["CyberpunkJacket.unitypackage", "preview.png", "docs/readme.txt"], ["preview.png"], None))
        wrong = {**manifest(), "files": ["Nope.unitypackage"]}
        status, data = self.post("/api/manifest/check", {"path": str(mine), "manifest": wrong})
        self.assertIn("not in the asset: Nope.unitypackage", data["problems"][0])
        self.assertEqual(self.post("/api/manifest/save", {"path": str(mine), "manifest": wrong})[0], 400)
        status, data = self.post("/api/manifest/save", {"path": str(mine), "manifest": {**manifest(), "generator": "Hoard 9"}})
        self.assertEqual(status, 200, data)
        saved = json.loads((mine / am.NAME).read_text("utf-8"))
        self.assertEqual(saved["asset_id"], "example-creator.cyberpunk-jacket")
        self.assertNotIn("generator", saved, "one you save is yours")
        status, data = self.post("/api/manifest/save", {"path": str(mine), "manifest": {**manifest(), "version": "2.5.0"}})
        self.assertEqual((status, data.get("exists")), (409, True), "never over yours, unasked")
        status, _ = self.post("/api/manifest/save", {"path": str(mine), "manifest": {**manifest(), "version": "2.5.0"}, "replace": True})
        self.assertEqual(json.loads((mine / am.NAME).read_text("utf-8"))["version"], "2.5.0")
        self.assertEqual(self.post("/api/manifest/open", {"path": str(mine)})[1]["existing"]["problems"], [])

    def test_a_downloaded_products_starts_from_hoards(self):
        m = Manifest(self.root / "Booth")
        rec = m.record("1234567", "Kitsu", "Cyber Jacket")
        rec.update(library_id="1234567", url="https://booth.pm/ja/items/1234567",
                   files={"f0": {"path": "Jacket_v2.4.unitypackage", "size": 7}})
        m.save()
        there = self.root / "Booth" / rec["folder"]
        there.mkdir(parents=True)
        (there / "Jacket_v2.4.unitypackage").write_bytes(b"package")
        downloader.build_catalog(self.cfg, self.root)
        status, data = self.post("/api/manifest/open", {"folder": "Booth/" + rec["folder"]})
        self.assertEqual(status, 200, data)
        self.assertTrue(data["existing"]["hoards"])
        self.assertEqual(data["existing"]["manifest"]["asset_id"], "booth.1234567")
        mine = {**data["existing"]["manifest"], "compatible_avatars": ["Rusk"]}
        self.assertEqual(self.post("/api/manifest/save", {"folder": "Booth/" + rec["folder"], "manifest": mine})[0], 200,
                         "Hoard's own is replaced without asking")
        downloader.build_catalog(self.cfg, self.root)
        self.assertEqual(json.loads((there / am.NAME).read_text("utf-8"))["compatible_avatars"], ["Rusk"],
                         "saved, it's yours: Hoard doesn't write over it")

    def test_a_local_products_is_noted_once_saved(self):
        rec = local.add(self.cfg, self.root, str(folder()), name="Plain")
        self.assertNotIn("from_manifest", rec)
        status, data = self.post("/api/manifest/save", {"folder": "Local/" + rec["folder"], "manifest": manifest(name="Plain")})
        self.assertEqual(status, 200, data)
        kept = Manifest(local.local_dir(self.root)).assets[rec["key"]]
        self.assertEqual(kept["from_manifest"]["version"], "2.4.0", "Hoard ready from now on, as one added with it is")
        from hoard import downloads
        index = downloads.build_index(self.root, downloader.collect_catalog(self.cfg, self.root)[0])
        self.assertEqual({a["name"]: a for a in index["assets"]}["Plain"]["manifest"]["version"], "2.4.0")

    def test_a_local_products_own_is_yours_to_change(self):
        """One a Local product came with is yours: saved again, its record takes the new one's size, so a check of
        your downloads doesn't call it changed."""
        rec = local.add(self.cfg, self.root, str(folder(manifest())))
        self.assertIn(am.NAME, [f["path"] for f in rec["files"].values()], "it came with what you added")
        status, data = self.post("/api/manifest/save", {"folder": "Local/" + rec["folder"], "replace": True,
                                                        "manifest": manifest(version="2.5.0", compatible_avatars=["Rusk"])})
        self.assertEqual(status, 200, data)
        kept = Manifest(local.local_dir(self.root)).assets[rec["key"]]
        self.assertEqual(kept["from_manifest"]["version"], "2.5.0")
        listed = next(f for f in kept["files"].values() if f["path"] == am.NAME)
        self.assertEqual(listed["size"], (local.local_dir(self.root) / rec["folder"] / am.NAME).stat().st_size)
        result = downloader.check_integrity(self.root)
        self.assertEqual(result["changed"], [], result)

    def test_a_folder_listed_where_it_is_is_never_changed(self):
        mine = folder()
        rec = local.add(self.cfg, self.root, str(mine), copy=False)
        for path in ("/api/manifest/open", "/api/manifest/save"):
            with self.subTest(path):
                status, data = self.post(path, {"folder": "Local/" + rec["folder"], "manifest": manifest()})
                self.assertEqual(status, 400, data)
                self.assertIn("listed where it is", data["error"])
        self.assertFalse((mine / am.NAME).exists())
        self.assertEqual(self.post("/api/manifest/open", {"path": str(mine)})[0], 200, "chosen as a folder of yours, it can")

    def test_one_that_came_with_the_product_is_left_as_it_is(self):
        theirs = json.dumps(manifest(files=["a.unitypackage"], thumbnail=None)).encode()
        m = Manifest(self.root / "Booth")
        rec = m.record("7", "Kitsu", "Shipped")
        rec.update(library_id="7", files={"f0": {"path": "a.unitypackage", "size": 7}, "f1": {"path": am.NAME, "size": len(theirs)}})
        m.save()
        there = self.root / "Booth" / rec["folder"]
        there.mkdir(parents=True)
        (there / "a.unitypackage").write_bytes(b"package")
        (there / am.NAME).write_bytes(theirs)
        for rel in ("Booth/" + rec["folder"], "./Booth//" + rec["folder"], "Booth/./" + rec["folder"] + "/",
                    "Booth\\" + rec["folder"].replace("/", "\\")):
            with self.subTest(rel=rel):
                status, data = self.post("/api/manifest/save", {"folder": rel, "replace": True,
                                                                "manifest": manifest(files=["a.unitypackage"], thumbnail=None, version="9.0")})
                self.assertEqual(status, 409, data)
                self.assertIn("came with the product", data["error"])
                self.assertEqual((there / am.NAME).read_bytes(), theirs, "one of its files: a check would call it changed")

    def test_never_a_link_or_hoards_own_folder(self):
        from hoard.paths import data_dir
        data_dir().mkdir(parents=True, exist_ok=True)
        for path, why in ((data_dir(), "Hoard's own folder"), ("relative/path", "not a full path"),
                          (str(self.root / "nowhere"), "not there")):
            with self.subTest(why):
                self.assertEqual(self.post("/api/manifest/open", {"path": str(path)})[0], 400)
        mine = folder()
        link = mine.parent / "link"
        try:
            os.symlink(mine, link, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("this system can't make links")
        self.assertEqual(self.post("/api/manifest/open", {"path": str(link)})[0], 400)
        (mine / am.NAME).symlink_to(mine / "preview.png")
        self.assertEqual(self.post("/api/manifest/save", {"path": str(mine), "manifest": manifest()})[0], 400,
                         "never written through a link")

    def test_in_the_window(self):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                pw.chromium.launch().close()
        except Exception:
            self.skipTest("no Playwright browser here")
        mine = folder(files=("CyberpunkJacket.unitypackage", "preview.png"))
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => window.HoardUI && document.querySelector('#manifestBtn')")
            page.evaluate("() => document.querySelector('#manifestBtn').click()")
            page.fill("#mfmPath", str(mine))
            page.click("#mfmRead")
            page.wait_for_selector("#mfmName")
            self.assertEqual(page.input_value("#mfmName"), "Cyberpunk Jacket", "the folder's name, to start from")
            page.fill("#mfmCreator", "Example Creator")
            page.fill("#mfmVersion", "2.4.0")
            self.assertEqual(page.get_attribute("#mfmId", "placeholder"), "example-creator.cyberpunk-jacket")
            page.wait_for_selector(".mf-ok")
            page.click("#mfmSave")
            page.wait_for_selector("text=Saved:")
            saved = am.in_folder(mine)
            self.assertEqual((saved["asset_id"], saved["version"], saved["thumbnail"]),
                             ("example-creator.cyberpunk-jacket", "2.4.0", "preview.png"), "its picture: the one in it")
            self.assertEqual(sorted(saved["files"]), ["CyberpunkJacket.unitypackage", "preview.png"])
            page.fill("#mfmVersion", "not a version!")
            page.wait_for_selector(".mf-problems li")
            self.assertTrue(page.locator("#mfmSave").is_disabled())
            self.assertEqual(errors, [])
            browser.close()


class TheMaker(IsolatedTestCase):
    """manifest.html makes, in the browser, a manifest Hoard's own reader takes."""

    def test_what_it_makes_checks_out(self):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                pw.chromium.launch().close()
        except Exception:
            self.skipTest("no Playwright browser here")
        site = REPO / "site"

        def serve(route):
            name = route.request.url.split("hoard.furryup.link/", 1)[-1].split("#")[0].split("?")[0]
            kind = {"html": "text/html", "js": "text/javascript", "css": "text/css"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
            if route.request.url.startswith("https://hoard.furryup.link/") and (site / name).is_file():
                return route.fulfill(path=str(site / name), content_type=kind)
            return route.fulfill(status=404)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(permissions=["clipboard-read", "clipboard-write"])
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            requests = []
            page.on("request", lambda r: requests.append(r.url))
            page.route("**/*", serve)
            page.goto("https://hoard.furryup.link/manifest.html")
            self.assertTrue(page.locator("#mfSave").is_disabled(), "nothing typed yet")
            page.fill("#mfName", "Cyberpunk Jacket")
            page.fill("#mfCreator", "Example Creator")
            page.fill("#mfId", "example-creator.cyberpunk-jacket")
            page.fill("#mfVersion", "2.4.0")
            page.select_option("#mfCategory", "Clothing")
            page.fill("#mfAvatars", "Novabeast\nRexouium")
            page.fill("#mfNeeds", "Poiyomi Toon Shader")
            page.fill("#mfFiles", "CyberpunkJacket.unitypackage")
            page.fill("#mfThumb", "preview.png")
            page.fill("#mfLinks", "https://booth.pm/en/items/1234567?ref=x")
            self.assertFalse(page.locator("#mfSave").is_disabled(), page.locator("#mfProblems").inner_text())
            made = page.input_value("#mfOut")
            badge = page.locator("#badge")
            self.assertTrue(badge.is_visible(), "the Hoard Ready badge, once it checks out")
            for href in badge.locator("a[download]").evaluate_all("els => els.map(e => e.getAttribute('href'))"):
                self.assertTrue((site / href).is_file(), href)
            self.assertEqual(page.input_value("#mfEmbed"),
                             "[![Hoard Ready: this asset comes with an asset-manifest.json Hoard reads]"
                             "(https://hoard.furryup.link/img/hoard-ready.svg)](https://hoard.furryup.link/)")
            page.select_option("#mfLook", "hoard-ready-light")
            light = page.input_value("#mfEmbed")
            self.assertIn("(https://hoard.furryup.link/img/hoard-ready-light.svg)", light)
            self.assertTrue((site / "img" / "hoard-ready-light.svg").is_file(), "the Markdown's picture is on the website")
            page.click("#mfEmbedCopy")
            page.wait_for_selector("#mfEmbedSaid:not(:empty)")
            self.assertEqual(page.evaluate("navigator.clipboard.readText()"), light, "Copy the Markdown")
            self.assertEqual(am.parse(made), am.example(), "what Hoard reads is what was typed")
            stores = {"booth.pm": "booth", "gumroad.com": "gumroad", "payhip.com": "payhip", "itch.io": "itch", "jinxxy.com": "jinxxy"}
            for link in ("https://booth.pm/items/1234567", "https://booth.pm/ja/items/1234567", "https://kitsu.booth.pm/",
                         "https://kitsu.booth.pm/items/12", "https://booth.pm/en/search/jacket", "https://booth.pm/",
                         "https://www.booth.pm/en/items/1", "https://accounts.booth.pm/", "https://www.gumroad.com/l/jacket",
                         "https://kitsu.gumroad.com/", "https://kitsu.gumroad.com/l/jacket", "https://app.gumroad.com/l/x",
                         "https://gumroad.com/library", "https://payhip.com/b/AbC12", "https://payhip.com/kitsu",
                         "https://kitsu.itch.io/paw", "https://kitsu.itch.io/", "https://itch.io/games",
                         "https://kitsu.itch.io/paw/download/abc", "https://booth.pm:8443/en/items/1",
                         "https://BOOTH.pm/en/items/9?x=1#y", "https://booth.pm./en/items/1",
                         "https://jinxxy.com/kitsu/Tail", "https://www.jinxxy.com/kitsu", "https://jinxxy.com/my/inventory",
                         "https://jinxxy.com/kitsu/products", "https://jinxxy.com/kitsu/Tail/x", "https://shop.jinxxy.com/x"):
                with self.subTest(link=link):
                    said = page.evaluate("t => HoardManifest.storeLink(t)", link)
                    store = next((s for h, s in stores.items() if link.lower().split("/")[2].split(":")[0].rstrip(".").endswith(h)), "booth")
                    try:
                        hoards = am.parse(json.dumps(manifest(store_links={store: link})))["store_links"][store]
                    except am.ManifestError:
                        hoards = None
                    self.assertEqual(said.get("url"), hoards, said)
            for text in ("Cafe\u0301 Jacket", "Jacket\u200b", " Jacket", "A  B", "A\u00a0B", "Café Jacket"):
                with self.subTest(text=text):
                    self.assertEqual(page.evaluate("t => HoardManifest.untidy(t)", text), bool(problems(manifest(name=text))))
            page.fill("#mfLinks", "https://gumroad.com/d/0123456789abcdef")
            self.assertIn("isn't a product's public page", page.locator("#mfProblems").inner_text())
            self.assertTrue(page.locator("#mfSave").is_disabled())
            self.assertFalse(page.locator("#badge").is_visible(), "not for one that doesn't")
            self.assertEqual(errors, [])
            self.assertEqual({u.split("/", 3)[2] for u in requests}, {"hoard.furryup.link"}, "nothing sent anywhere else")
            browser.close()



def example_product():
    """scripts/example_product.py: Hoard's example product, made as the website's deploy makes it."""
    import sys
    sys.path.insert(0, str(REPO / "scripts"))
    import example_product as made
    return made


class TheExampleProduct(IsolatedTestCase):
    """Hoard's example product (examples/hoard-mascot-sticker, scripts/example_product.py): a zip made as a creator
    sells one, with an asset-manifest.json Hoard reads, a package Hoard's own maker made, and the same manifest the
    website's maker starts from."""

    def test_a_buyers_hoard_reads_its_zip(self):
        import shutil
        from hoard import packages
        made = example_product()
        out = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out, True)
        zipped = made.build(out)
        m = made.manifest()
        self.assertEqual(am.find(zipped), m, "its manifest, from the zip's one folder, checks out")
        self.assertTrue((out / "hoard-mascot-sticker.png").is_file(), "its picture, beside the zip on the website")
        with zipfile.ZipFile(zipped) as z:
            self.assertEqual(sorted(z.namelist()), sorted(f"Hoard Mascot Sticker/{n}" for n in [am.NAME, *m["files"]]))
            package = io.BytesIO(z.read("Hoard Mascot Sticker/HoardMascotSticker.unitypackage"))
        guid = next(line.split(":", 1)[1].strip() for line in (made.SOURCE / "HoardMascotSticker.png.meta").read_text().splitlines()
                    if line.startswith("guid:"))
        held = packages.read_unitypackage(package)
        self.assertEqual({g: a["path"] for g, a in held.items() if a["size"] is not None},
                         {guid: "Assets/Hoard Mascot Sticker/HoardMascotSticker.png"}, "the sticker, with its own GUID")
        rec = local.add({**config.load_config(), "root": str(out / "hoard")}, out / "hoard", str(zipped))
        self.assertEqual((rec["name"], rec["creator"], rec["from_manifest"]),
                         ("Hoard Mascot Sticker", "Hoard", {"asset_id": "hoard.mascot-sticker", "version": "1.0.0", "thumbnail": "preview.png"}))

    def test_the_makers_example_is_this_manifest(self):
        import re
        import subprocess
        import shutil
        if not shutil.which("node"):
            self.skipTest("needs Node.js")
        script = (REPO / "site-ui" / "ManifestPage.svelte").read_text("utf-8")   # (the maker's page: built into site/manifest.js)
        given = re.search(r"^\s*const EXAMPLE = (\{.*?\});$", script, re.M | re.S).group(1)
        shown = subprocess.run(["node", "-e", f"process.stdout.write(JSON.stringify({given}))"], capture_output=True, text=True,
                               timeout=60, check=True).stdout
        self.assertEqual(json.loads(shown), json.loads((example_product().SOURCE / am.NAME).read_text("utf-8")))


class TheGuidedMaker(IsolatedTestCase):
    """manifest.html, step by step: the example to start from, the folder or zip you sell (read here, by name), a manifest
    you have, the check (as Hoard's: what's missing from what you chose too), and Try it in Hoard, which hands what it
    made to the demo. The page's reader agrees with Hoard's."""

    @classmethod
    def setUpClass(cls):
        import shutil
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                pw.chromium.launch().close()
        except Exception:
            raise unittest.SkipTest("no Playwright browser here")
        cls.site = Path(tempfile.mkdtemp()) / "site"
        shutil.copytree(REPO / "site", cls.site)
        cls.zip = example_product().build(cls.site / "examples")

    @classmethod
    def tearDownClass(cls):
        import shutil
        shutil.rmtree(cls.site.parent, ignore_errors=True)

    def setUp(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        browser = self.pw.chromium.launch()
        self.addCleanup(browser.close)
        self.page = browser.new_page()
        self.errors, self.asked = [], []
        self.page.on("pageerror", lambda e: self.errors.append(str(e)))
        self.page.on("request", lambda r: self.asked.append(r.url))
        self.page.route("**/*", self.serve)
        self.page.goto("https://hoard.furryup.link/manifest.html")

    def serve(self, route):
        """The website, as deployed (with the example product), at its own address; the demo's page a stand-in."""
        url = route.request.url
        name = url.split("hoard.furryup.link/", 1)[-1].split("#")[0].split("?")[0]
        if url.startswith("https://hoard.furryup.link/demo/"):
            return route.fulfill(content_type="text/html", body="<!doctype html><title>The demo</title>")
        kind = {"html": "text/html", "js": "text/javascript", "css": "text/css", "png": "image/png", "svg": "image/svg+xml",
                "woff2": "font/woff2", "zip": "application/zip"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
        if url.startswith("https://hoard.furryup.link/") and (self.site / name).is_file():
            return route.fulfill(path=str(self.site / name), content_type=kind)
        return route.fulfill(status=404)

    def handed(self) -> dict:
        """What Try it in Hoard handed to the demo."""
        self.page.wait_for_url("**/demo/downloads#store=Local&try")
        return json.loads(self.page.evaluate("localStorage.getItem('hoard-demo-try')"))

    def tearDown(self):
        self.assertEqual(self.errors, [])
        self.assertEqual({u.split("/", 3)[2] for u in self.asked if not u.startswith(("blob:", "data:"))}, {"hoard.furryup.link"},
                         "nothing sent anywhere else")

    def test_start_from_the_example_and_try_it(self):
        page = self.page
        self.assertTrue(page.locator("#mfTry").is_disabled(), "nothing to try yet")
        self.assertTrue((self.site / page.locator("#example a[download]").get_attribute("href")).is_file(), "its download")
        page.click("#mfExample")
        page.wait_for_function("document.getElementById('mfThumbShown').naturalWidth > 0")
        self.assertEqual(page.locator("#mfProblems li").count(), 0, page.locator("#mfProblems").inner_text())
        self.assertTrue(page.locator("#mfOk").is_visible())
        self.assertEqual(am.parse(page.input_value("#mfOut")), example_product().manifest())
        page.click("#mfTry")
        handed = self.handed()
        self.assertEqual(am.parse(handed["text"]), example_product().manifest())
        self.assertEqual((handed["names"], handed["name"]), (None, "Hoard Mascot Sticker"), "the example's files aren't chosen")
        self.assertTrue(handed["picture"].startswith("data:image/png;base64,"), "its picture, drawn from the page's")

    def test_the_zip_you_sell(self):
        page = self.page
        page.set_input_files("#mfZipIn", str(self.zip))
        page.wait_for_selector("#mfFilesSaid:has-text('checks out')")
        self.assertEqual((page.input_value("#mfName"), page.input_value("#mfId"), page.input_value("#mfVersion")),
                         ("Hoard Mascot Sticker", "hoard.mascot-sticker", "1.0.0"), "what its manifest says")
        self.assertEqual(page.inner_text("#mfWhere"), "Put it in the zip's \u201cHoard Mascot Sticker\u201d folder, beside its files.")
        page.wait_for_function("document.getElementById('mfThumbShown').src.startsWith('blob:') && document.getElementById('mfThumbShown').naturalWidth === 512")
        page.click("#mfTry")
        handed = self.handed()
        self.assertEqual(sorted(handed["names"]), sorted(example_product().manifest()["files"]), "the names of what's beside it")
        self.assertEqual(handed["picture"], "data:image/png;base64," + __import__("base64").b64encode(
            (example_product().SOURCE / "preview.png").read_bytes()).decode(), "its own picture, from the zip")

    def test_a_folder_without_one_yet(self):
        import shutil
        mine = Path(tempfile.mkdtemp()) / "Fox Jacket"
        self.addCleanup(shutil.rmtree, mine.parent, True)
        (mine / "Textures").mkdir(parents=True)
        for rel in ("Fox_Jacket_v1.2.unitypackage", "Fox_Jacket_v1.1.unitypackage", "Textures/fur.png", ".DS_Store"):
            (mine / rel).write_bytes(b"x")
        shutil.copy2(example_product().SOURCE / "preview.png", mine / "preview.png")
        page = self.page
        page.set_input_files("#mfFolderIn", str(mine))
        page.wait_for_selector("#mfFilesSaid:has-text('listed in step 2')")
        self.assertEqual(sorted(page.input_value("#mfFiles").split("\n")),
                         ["Fox_Jacket_v1.1.unitypackage", "Fox_Jacket_v1.2.unitypackage", "Textures/fur.png", "preview.png"],
                         "its files, from inside it, without the system's own")
        self.assertEqual((page.input_value("#mfName"), page.input_value("#mfVersion"), page.input_value("#mfThumb")),
                         ("Fox Jacket", "1.2", "preview.png"), "its name, the newest version in its names, and its picture")
        self.assertEqual(page.inner_text("#mfWhere"), "Put it at the top of your \u201cFox Jacket\u201d folder, beside its files.")
        self.assertIn("It needs", page.inner_text("#mfProblems") + " It needs")   # (no creator yet)
        page.fill("#mfCreator", "Kitsu")
        self.assertFalse(page.locator("#mfSave").is_disabled(), page.inner_text("#mfProblems"))
        made = am.parse(page.input_value("#mfOut"))
        self.assertEqual((made["asset_id"], made["thumbnail"]), ("kitsu.fox-jacket", "preview.png"), "an ID from the names")
        page.fill("#mfFiles", page.input_value("#mfFiles") + "\nMissing.txt")
        page.wait_for_selector("#mfProblems li")
        self.assertEqual(page.inner_text("#mfProblems"), "files: not in the asset: Missing.txt.", "as Hoard would say")
        self.assertTrue(page.locator("#mfTry").is_disabled())
        page.fill("#mfFiles", "\n".join(made["files"]))
        (mine / am.NAME).write_text(page.input_value("#mfOut"), "utf-8")
        self.assertEqual(am.find(mine)["asset_id"], "kitsu.fox-jacket", "Hoard reads what it made, where it said to put it")

    def test_a_manifest_you_have(self):
        import shutil
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / am.NAME).write_text(json.dumps(manifest(price="10", store_links={"jinxxy": "https://jinxxy.com/kitsu/Tail?x=1"})), "utf-8")
        self.page.set_input_files("#mfJsonIn", str(d / am.NAME))
        self.page.wait_for_selector("#mfFilesSaid:not(:empty)")
        self.assertIn('"price" isn\'t a field of the format', self.page.inner_text("#mfFilesSaid"))
        self.assertEqual(self.page.input_value("#mfName"), "Cyberpunk Jacket", "what it says is in the fields, to fix")
        self.assertEqual(am.parse(self.page.input_value("#mfOut"))["store_links"], {"jinxxy": "https://jinxxy.com/kitsu/Tail"},
                         "a Jinxxy page counts, kept as a link")

    def zip_read_here(self, entries: dict, picture: str = "") -> dict:
        """What the page reads of a zip made of entries ({path: bytes}): its manifest (or why it can't take it), its
        files, and whether the picture named is there to read."""
        import base64
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for name, data in entries.items():
                z.writestr(name, data)
        return self.page.evaluate("""async ([b64, picture]) => {
            const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
            const a = await HoardManifest.assetFrom([new File([bytes], "Kit.zip", { type: "application/zip" })]);
            return { manifest: a.manifest, problem: a.manifestProblem, base: a.base,
                     picture: picture ? (await a.read(picture, 1 << 20)) !== null : null };
        }""", [base64.b64encode(buf.getvalue()).decode(), picture]), buf

    def test_a_zip_is_read_as_hoard_reads_one(self):
        """Its manifest and picture by their exact names, as Hoard reads a zip; one too big or not in UTF-8 said so
        (not taken as none); a picture shown only when Hoard keeps it (PNG, JPEG or WebP, by its bytes)."""
        import shutil
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        good = json.dumps(manifest()).encode()
        cases = {"a manifest named in other letters": {"Kit/Asset-Manifest.json": good, "Kit/CyberpunkJacket.unitypackage": b"x",
                                                       "Kit/preview.png": PNG},
                 "a picture named in other letters": {"Kit/asset-manifest.json": good, "Kit/CyberpunkJacket.unitypackage": b"x",
                                                      "Kit/Preview.PNG": PNG},
                 "too big": {"Kit/asset-manifest.json": good[:-1] + b"," + b'"x": "' + b"y" * (am.MAX_BYTES) + b'"}',
                             "Kit/CyberpunkJacket.unitypackage": b"x"},
                 "not UTF-8": {"Kit/asset-manifest.json": json.dumps(manifest(name="ジャケット"), ensure_ascii=False).encode("shift_jis"),
                               "Kit/CyberpunkJacket.unitypackage": b"x", "Kit/preview.png": PNG}}
        said = {}
        for name, entries in cases.items():
            with self.subTest(name):
                said[name], buf = self.zip_read_here(entries, "preview.png")
                (d / f"{len(said)}.zip").write_bytes(buf.getvalue())
                try:
                    hoards = am.in_zip(d / f"{len(said)}.zip")
                except am.ManifestError as e:
                    hoards = e
                if name == "a manifest named in other letters":
                    self.assertIsNone(hoards)
                    self.assertEqual((said[name]["manifest"], said[name]["problem"]), (None, None), "none, as Hoard finds none")
                elif name == "a picture named in other letters":
                    self.assertIsInstance(hoards, dict, "it checks out (its files: letter case aside)")
                    self.assertIsNone(am.picture_of(d / f"{len(said)}.zip", "preview.png", 1 << 20), "but Hoard has no picture for it")
                    self.assertFalse(said[name]["picture"], "nor does the page")
                    self.assertEqual(self.page.evaluate("([t, p]) => HoardManifest.readManifest(t, p).problems", [said[name]["manifest"],
                                     ["CyberpunkJacket.unitypackage", "Preview.PNG"]]), [], "(its files: letter case aside, as Hoard checks them)")
                else:
                    self.assertIsInstance(hoards, am.ManifestError)
                    self.assertIsNone(said[name]["manifest"])
                    self.assertIn("larger than 64 KB" if name == "too big" else "isn't UTF-8", said[name]["problem"])
        kinds = self.page.evaluate("""bs => bs.map(b => HoardManifest.pictureKind(Uint8Array.from(b)))""",
                                   [list(PNG), list(b"GIF89a" + bytes(10)), list(b"RIFF\0\0\0\0WEBPVP8 "), list(b"\xff\xd8\xff" + bytes(10))])
        from hoard import safety
        self.assertEqual(kinds, ["image/png", None, "image/webp", "image/jpeg"])
        self.assertEqual([safety.picture_kind(b) for b in (PNG, b"GIF89a" + bytes(10))], ["png", None], "as Hoard's")

    def test_a_new_choice_shows_its_own_picture(self):
        """The picture shown is the one in what was chosen last (not one of the same name chosen before), and a GIF,
        which Hoard doesn't keep for a tile, isn't shown or handed to the demo."""
        import shutil
        page = self.page
        page.click("#mfExample")
        page.wait_for_function("document.getElementById('mfThumbShown').naturalWidth > 0")
        mine = Path(tempfile.mkdtemp()) / "Fox Jacket"
        self.addCleanup(shutil.rmtree, mine.parent, True)
        mine.mkdir()
        (mine / "preview.png").write_bytes(__import__("base64").b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="))
        (mine / "Fox.unitypackage").write_bytes(b"x")
        page.set_input_files("#mfFolderIn", str(mine))
        page.wait_for_selector("#mfFilesSaid:has-text('listed in step 2')")
        self.assertEqual(page.input_value("#mfThumb"), "preview.png")
        page.wait_for_function("document.getElementById('mfThumbShown').src.startsWith('blob:')")
        self.assertEqual(page.evaluate("document.getElementById('mfThumbShown').naturalWidth"), 1, "the folder's, not the example's")
        (mine / "preview.png").write_bytes(b"GIF89a" + bytes(40))
        page.set_input_files("#mfFolderIn", str(mine))
        page.wait_for_selector("#mfFilesSaid:has-text('listed in step 2')")
        page.wait_for_function("document.getElementById('mfThumbShown').hidden")
        page.fill("#mfCreator", "Kitsu")
        page.click("#mfTry")
        self.assertEqual(self.handed()["picture"], "", "not handed over: Hoard wouldn't show it")

    def test_a_manifest_that_isnt_json_after_another(self):
        """Choosing a manifest that isn't JSON (or isn't UTF-8) after one that checked out leaves nothing of the last to
        save or try."""
        import shutil
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.page.click("#mfExample")
        self.assertFalse(self.page.locator("#mfTry").is_disabled())
        for name, data in (("broken.json", b"{"), ("sjis.json", json.dumps(manifest(name="ジャケット"), ensure_ascii=False).encode("shift_jis"))):
            with self.subTest(name):
                (d / name).write_bytes(data)
                self.page.set_input_files("#mfJsonIn", str(d / name))
                self.page.wait_for_selector("#mfFilesSaid:has-text('isn')")
                self.assertEqual(self.page.input_value("#mfName"), "")
                self.assertTrue(self.page.locator("#mfTry").is_disabled())
                self.assertTrue(self.page.locator("#mfSave").is_disabled())

    def test_a_zip_that_says_less_than_it_holds(self):
        """A file in a zip is unpacked no further than the size the zip's directory gives it: one holding more is
        left unread, as a damaged file is (the manifest here: so it's taken as having none)."""
        import base64
        import struct
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("Kit/asset-manifest.json", json.dumps(manifest()) + " " * 5000)
            z.writestr("Kit/CyberpunkJacket.unitypackage", b"package")
        raw = bytearray(buf.getvalue())
        at = raw.index(b"PK\x01\x02")   # (the directory's first entry: the manifest)
        self.assertEqual(struct.unpack_from("<I", raw, at + 24)[0], len(json.dumps(manifest())) + 5000)
        struct.pack_into("<I", raw, at + 24, 300)
        got = self.page.evaluate("""async b64 => {
            const bytes = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
            const asset = await HoardManifest.assetFrom([new File([bytes], "Kit.zip", { type: "application/zip" })]);
            return { manifest: asset.manifest, names: asset.names, base: asset.base };
        }""", base64.b64encode(bytes(raw)).decode())
        self.assertEqual(got, {"manifest": None, "names": ["CyberpunkJacket.unitypackage"], "base": "Kit/"})

    def test_its_reader_agrees_with_hoards(self):
        cases = [manifest(), manifest(store_links={"jinxxy": "https://jinxxy.com/kitsu/Tail", "booth": "https://booth.pm/en/items/1"}),
                 manifest(category=None, thumbnail=None, compatible_avatars=None, dependencies=None, store_links=None),
                 "\ufeff" + json.dumps(manifest()), "{", " " * (am.MAX_BYTES + 1), '{"name": "A", "name": "B"}', "[]",
                 manifest(schema_version=2), manifest(price="10"), manifest(files=[]), manifest(version=None),
                 manifest(asset_id="Example.Jacket"), manifest(asset_id="jacket"), manifest(version="2 4"), manifest(category="Hat"),
                 manifest(name="Cyberpunk\u202eJacket"), manifest(creator="A  B"), manifest(compatible_avatars=["Rusk", "rusk"]),
                 manifest(files=["../x.unitypackage"]), manifest(files=["/x"]), manifest(files=["a\\b"]), manifest(files=["C:/x"]),
                 manifest(files=["A.zip", "a.zip"]), manifest(files=["asset-manifest.json"]), manifest(thumbnail="readme.txt"),
                 manifest(store_links={"gumroad": "https://gumroad.com/d/0123456789abcdef"}),
                 manifest(store_links={"jinxxy": "https://jinxxy.com/my/inventory"}),
                 manifest(store_links={"booth": "https://jinxxy.com/kitsu/Tail"}),
                 manifest(store_links={"booth": "http://booth.pm/en/items/1"}),
                 manifest(store_links={"steam": "https://store.steampowered.com/app/1"}), manifest(name=""), manifest(dependencies="x"),
                 manifest(files=["Jacket\u200b.unitypackage"]), manifest(files=["Jacket\ufeff.unitypackage"]),
                 manifest(files=[f"{'ジ' * 800}{i}.png" for i in range(30)]),   # (~24 K characters, ~72 KB in UTF-8)
                 manifest(files=[f"{'ジ' * 700}{i}.png" for i in range(30)])]   # (~63 KB in UTF-8: under the limit)
        for case in cases:
            text = case if isinstance(case, str) else json.dumps(case)
            with self.subTest(text=text[:120]):
                said = self.page.evaluate("t => HoardManifest.readManifest(t, null)", text)
                raw = text.encode("utf-8")   # (as Hoard reads a file)
                self.assertEqual(said["problems"] == [], problems(raw) == [], said["problems"])
                if not problems(raw):
                    self.assertEqual(said["m"], am.parse(raw), "kept as Hoard keeps it")
        present = ["CyberpunkJacket.unitypackage", "preview.png"]
        for files in (present, ["cyberpunkjacket.UNITYPACKAGE", "PREVIEW.png"], ["preview.png"], ["CyberpunkJacket.unitypackage"]):
            with self.subTest(present=files):
                said = self.page.evaluate("([t, p]) => HoardManifest.readManifest(t, p)", [json.dumps(manifest()), files])
                try:
                    am.check(am.parse(json.dumps(manifest())), files)
                    hoards = True
                except am.ManifestError:
                    hoards = False
                self.assertEqual(said["problems"] == [], hoards, said["problems"])
        said = self.page.evaluate("([t, p]) => HoardManifest.readManifest(t, p)",
                                  [json.dumps(manifest(files=["CyberpunkJacket.unitypackage", "preview.png"])), ["CyberpunkJacket.unitypackage"]])
        self.assertEqual(said["problems"], ["files: not in the asset: preview.png."], "its picture, one of its files, said once")

class TheBadge(IsolatedTestCase):
    """The Hoard Ready badge: drawn by its script, in both versions, and carrying nothing from elsewhere."""

    def test_its_files_are_the_scripts(self):
        import struct
        import sys
        sys.path.insert(0, str(REPO / "scripts"))
        import make_ready_badge as badge
        self.assertEqual(badge.check(), 0, "python3 scripts/make_ready_badge.py draws them again")
        for name in badge.VARIANTS:
            svg = (REPO / "site" / "img" / f"{name}.svg").read_text("utf-8")
            self.assertIn(f'aria-label="{badge.LABEL}"', svg)
            self.assertIn("SIL Open Font License", svg)
            self.assertNotIn("url(http", svg, "its font is in it")
            self.assertNotIn("href", svg)
            png = (REPO / "site" / "img" / f"{name}.png").read_bytes()
            self.assertEqual(png[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", png[16:24]), (badge.WIDTH * 2, badge.HEIGHT * 2))
