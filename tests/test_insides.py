"""Look inside, further in (hoard/insides.py, issues #765, #766 and #768): pictures of a download's images, the images a material
uses, and what a prefab is made of. On the avatar made for the prefab tests (tests/blender/sample_prefabs.py)."""
from __future__ import annotations

import base64
import http.client
import json
import os
import shutil
import struct
import tempfile
import threading
import unittest
import zipfile
import zlib
from pathlib import Path
from unittest import mock

from hoard import config, downloader, insides, packages, server, targa
from hoard.safety import ACCESS_HEADER
from tests.blender import sample_library, sample_prefabs as sample
from tests.blender.sample_prefabs import GUID
from tests.isolation import IsolatedTestCase

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        BROWSER = Path(pw.chromium.executable_path).exists()
except Exception:
    BROWSER = False

HAT, BROKEN, HUGE, DAMAGED, BINARY = "f" * 32, "e" * 32, "d" * 32, "c" * 32, "b" * 32
RED, GREEN, BLUE, CLEAR = b"\xff\0\0\xff", b"\0\xff\0\xff", b"\0\0\xff\xff", b"\0\0\0\0"


def png(wide: int, tall: int, colour: bytes = RED) -> bytes:
    """A picture of one colour."""
    return targa.png(wide, [colour * wide] * tall, 4)


def says_its_huge() -> bytes:
    """A small file of a picture 60,000 pixels a side."""
    small = png(1, 1)
    return small[:16] + struct.pack(">II", 60_000, 60_000) + small[24:]


def tga(wide: int, rows: list[bytes], how: int = 0, packed: bool = False) -> bytes:
    """A .tga of these rows (RGBA), the bottom one first unless how says otherwise."""
    pixels = [bytes((p[2], p[1], p[0], p[3])) for row in (rows if how & 0x20 else rows[::-1])
              for p in ([row[n:n + 4] for n in range(0, len(row), 4)][::-1 if how & 0x10 else 1])]
    body = b"".join(b"\x81" + a if a == b else b"\x01" + a + b for a, b in zip(pixels[::2], pixels[1::2])) if packed else b"".join(pixels)
    return struct.pack("<BBB5xHHHHBB", 3, 0, 10 if packed else 2, 0, 0, wide, len(rows), 32, how | 8) + b"abc" + body


def psd(wide: int, rows: list[bytes], packed: bool) -> bytes:
    """A .psd whose whole picture is these rows (RGBA)."""
    planes = [[row[c::4] for row in rows] for c in range(3)]
    lines = [bytes([len(line) - 1]) + line if n % 2 else bytes([257 - len(line)]) + line[:1] if len(set(line)) == 1 else bytes([128, len(line) - 1]) + line
             for plane in planes for n, line in enumerate(plane)]
    body = (struct.pack(f">{len(lines)}H", *map(len, lines)) + b"".join(lines)) if packed else b"".join(b"".join(plane) for plane in planes)
    return b"8BPS" + struct.pack(">H6xHIIHH", 1, 3, len(rows), wide, 8, 3) + struct.pack(">I2xI3sI", 2, 3, b"xyz", 0) + struct.pack(">H", packed) + body


def pixels(data: bytes) -> tuple[int, int, list[bytes]]:
    """(wide, tall, the rows) of a .png that targa.png made."""
    wide, tall, _, kind = struct.unpack_from(">IIBB", data, 16)
    each = {0: 1, 2: 3, 6: 4}[kind]
    size = struct.unpack_from(">I", data, 33)[0]
    raw = zlib.decompress(data[41:41 + size])
    return wide, tall, [raw[y * (wide * each + 1) + 1:(y + 1) * (wide * each + 1)] for y in range(tall)]


def avatar(more: dict | None = None) -> bytes:
    """The sample avatar's package, with images of its own, and more."""
    files, metas = sample.package(*sample.tiny_models())
    files[GUID["skin.png"]] = ("Assets/Kitsu/skin.png", png(1024, 768))
    files[GUID["cloth.png"]] = ("Assets/Kitsu/cloth.png", png(64, 64, BLUE))
    files[HAT] = ("Assets/Kitsu/hat.tga", tga(4, [RED * 4, GREEN * 4]))
    files[BROKEN] = ("Assets/Kitsu/broken.png", b"\x89PNG\r\n\x1a\nthat's all")
    files[HUGE] = ("Assets/Kitsu/huge.png", says_its_huge())
    files[DAMAGED] = ("Assets/Kitsu/damaged.prefab", b"%YAML 1.1\n--- !u!1 &1\nGameObject:\n  - {: [")
    files[BINARY] = ("Assets/Kitsu/binary.prefab", bytes(range(256)) * 4)
    files.update(more or {})
    return sample_library.package(files, metas)


class Inside(IsolatedTestCase):
    """The avatar in a .unitypackage, and in a .zip beside a picture."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base, True)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(self.base / "data")})
        env.start()
        self.addCleanup(env.stop)
        self.folder = self.base / "lib" / "Booth" / "Kitsu Studio" / "Kitsu"
        self.folder.mkdir(parents=True)
        self.one, self.zip = self.folder / "Kitsu.unitypackage", self.folder / "Kitsu.zip"
        self.one.write_bytes(avatar())
        with zipfile.ZipFile(self.zip, "w") as zf:
            zf.writestr("Kitsu/first.unitypackage", sample_library.package({"1" * 32: ("Assets/note.txt", b"hi")}))
            zf.writestr("Kitsu/Kitsu.unitypackage", self.one.read_bytes())
            zf.writestr("Kitsu/PSD/shirt.png", png(600, 20, GREEN))
            zf.writestr("Kitsu/PSD/shirt.psd", psd(4, [RED * 4, BLUE * 4], packed=True))


class Materials(Inside):
    def test_which_images_each_uses(self):
        used = {"images": [GUID["skin.png"]], "missing": 0}
        self.assertEqual(insides.uses(self.one)["0"][GUID["Skin.mat"]], used)
        self.assertEqual(insides.uses(self.zip)["1"][GUID["Skin.mat"]], used, "the second package in the zip")
        self.assertNotIn("0", insides.uses(self.zip), "the first has no materials")
        with mock.patch.object(packages, "read_unitypackage", side_effect=AssertionError("it's read once")):
            insides.uses(self.one)

    def test_images_that_arent_in_it(self):
        self.one.write_bytes(avatar({GUID["Skin.mat"]: ("Assets/Kitsu/Materials/Skin.mat", sample.material("Skin", "Kitsu.fbx").replace(
            GUID["Kitsu.fbx"].encode(), b"9" * 32))}))
        self.assertEqual(insides.uses(self.one)["0"][GUID["Skin.mat"]], {"images": [], "missing": 1})

    def out(self, path: Path, picks: list[str], **more) -> list[str]:
        """What comes out."""
        dest = Path(tempfile.mkdtemp(dir=self.base))
        with mock.patch.object(packages, "ROOM_TO_SPARE", 0):
            packages.extract(path, dest, picks, **more)
        return sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())

    def test_taken_out_with_them(self):
        items = packages.look_inside(self.one)["items"]
        skin = next(i["path"] for i in items if i["guid"] == GUID["Skin.mat"])
        also = {"also": lambda want, held, n: insides.with_images(self.one, want, held, n)}
        self.assertEqual(self.out(self.one, [f"p:0:{skin}"]), [skin])
        self.assertEqual(self.out(self.one, [f"p:0:{skin}"], **also), [skin, "Assets/Kitsu/skin.png"])
        folder = skin.rsplit("/", 1)[0]
        came = self.out(self.one, [f"d:0:{folder}", "p:0:Assets/Kitsu/cloth.png"], metas=True, **also)
        self.assertEqual([p for p in came if p.endswith(".png")], ["Assets/Kitsu/cloth.png", "Assets/Kitsu/skin.png"], "each once")
        self.assertIn("Assets/Kitsu/skin.png.meta", came)
        with mock.patch.object(insides, "uses", side_effect=AssertionError("no material was chosen")):
            self.assertEqual(self.out(self.one, ["p:0:Assets/Kitsu/cloth.png"], **also), ["Assets/Kitsu/cloth.png"])
            self.out(self.one, ["all"], **also)
        came = self.out(self.zip, [f"p:1:{skin}"], also=lambda want, held, n: insides.with_images(self.zip, want, held, n))
        self.assertEqual(came, [f"Kitsu/Kitsu/{skin}", "Kitsu/Kitsu/Assets/Kitsu/skin.png"])


class Prefabs(Inside):
    def said(self, name: str, **more) -> list[tuple]:
        """Its parts: (how far in, its name, whether it's hidden, the model it's from, its materials)."""
        got = insides.prefab(more.get("path", self.one), more.get("n", 0), GUID[name])
        return [(p["deep"], p["name"], p["hidden"], p["of"], [m["name"] for m in p["materials"]]) for p in got["parts"]]

    def test_what_an_avatar_is_made_of(self):
        parts = self.said("Kitsu.prefab")
        self.assertEqual(parts[0], (0, "Kitsu", False, "Kitsu.fbx", []))
        self.assertEqual(sorted(parts[1:]), [(1, "Body", False, "Kitsu.fbx", ["Skin"]), (1, "Fish", True, "", ["Red"]), (1, "Hat", False, "", ["Red"]),
                                             (1, "Jacket", False, "Jacket.fbx", []), (1, "Scarf", True, "", ["Red"]), (2, "Jacket", False, "Jacket.fbx", ["Cloth"])])
        self.assertEqual(self.said("Kitsu.prefab", path=self.zip, n=1), parts, "the same, in a zip")
        got = insides.prefab(self.one, 0, GUID["Kitsu.prefab"])
        self.assertTrue(got["avatar"])
        self.assertEqual((got["needs"], got["odd"], got["more"]), ({}, [], 0))
        self.assertEqual(next(p for p in got["parts"] if p["name"] == "Body")["materials"], [{"name": "Skin", "guid": GUID["Skin.mat"], "images": [GUID["skin.png"]]}])
        self.assertEqual([p.name for p in (packages.cache_dir()).iterdir() if p.name.startswith(".")], [], "its models don't stay")

    def test_what_isnt_in_the_package(self):
        files, metas = sample.package(*sample.tiny_models())
        for gone in ("Jacket.prefab", "Skin.mat"):
            del files[GUID[gone]]
        self.one.write_bytes(sample_library.package(files, metas))
        got = insides.prefab(self.one, 0, GUID["Kitsu.prefab"])
        self.assertEqual(got["needs"], {"a prefab or a model": 1, "a material": 1})
        self.assertEqual([p["name"] for p in got["parts"] if p["name"] == "Jacket"], [])

    def test_what_cant_be_read_says_why(self):
        for n, guid, why in ((0, GUID["Skin.mat"], "isn't in it any more"), (0, "0" * 32, "isn't in it any more"), (3, GUID["Kitsu.prefab"], "isn't in it any more"),
                             (0, BINARY, "Unity's binary form"), (0, DAMAGED, "may be damaged")):
            with self.subTest(guid=guid, n=n):
                with self.assertRaises(insides.CantRead) as said:
                    insides.prefab(self.one, n, guid)
                self.assertIn(why, str(said.exception))
        with mock.patch.object(insides, "MAX_TEXTS", 10), self.assertRaises(insides.CantRead) as said:
            insides.prefab(self.one, 0, GUID["Fish.prefab"])
        self.assertEqual(str(said.exception), "It's too large to read.")


class Pictures(Inside):
    def test_one_a_browser_shows_until_theres_a_small_one(self):
        key = f"p:0:{GUID['skin.png']}"
        cid = packages.look_inside(self.one)["id"]
        name = insides.pictures(self.one, [key])[key]
        self.assertEqual(name, f"i0-{GUID['skin.png']}.png")
        self.assertEqual(insides.picture(cid, name), (png(1024, 768), "image/png"))
        for bad in (png(1024, 768), b"<svg/>", b"", b"\xff\xd8\xffnot one", png(64, 64) + b" " * insides.MAX_SMALL):
            self.assertIsNone(insides.keep_small(cid, name, bad))
        self.assertIsNone(insides.keep_small(cid, f"i0-{GUID['cloth.png']}.png", png(8, 8)), "never one it wasn't given")
        small = insides.keep_small(cid, name, png(512, 384))
        self.assertEqual(small, f"small-i0-{GUID['skin.png']}.png")
        self.assertIsNone(insides.picture(cid, name), "the whole one goes")
        self.assertEqual(insides.pictures(self.one, [key]), {key: small})
        self.assertIsNone(insides.keep_small(cid, small, png(8, 8)), "a small one stays as it is")

    def test_whole_ones_left_behind_go(self):
        skin, cloth = (f"p:0:{GUID[n]}" for n in ("skin.png", "cloth.png"))
        folder = packages.cache_dir() / packages.look_inside(self.one)["id"]
        left = folder / insides.pictures(self.one, [skin])[skin]
        insides.pictures(self.one, [cloth])
        self.assertTrue(left.exists(), "its small copy may still come")
        os.utime(left, (1, 1))
        small = folder / f"small-i0-{HAT}.png"
        small.write_bytes(png(1, 1))
        os.utime(small, (1, 1))
        insides.pictures(self.one, [cloth])
        self.assertEqual((left.exists(), small.exists()), (False, True))

    def test_how_large_it_says_it_is(self):
        jpeg = b"\xff\xd8\xff\xe0\0\x10" + b"JFIF" + b"\0" * 10 + b"\xff\xff\xc2\0\x11\x08" + struct.pack(">HH", 480, 640) + b"\0" * 20
        for data, kind, size in ((jpeg, "image/jpeg", 480 * 640), (png(3, 2), "image/png", 6), (b"GIF89a" + struct.pack("<HH", 7, 5), "image/gif", 35),
                                 (b"BM" + b"\0" * 16 + struct.pack("<ii", 9, -4), "image/bmp", 36)):
            self.assertEqual(insides._pixels(data, kind), size)
        for data in (b"\xff\xd8" + b"\xff" * 100_000, b"\xff\xd8" + b"\0" * 100_000, jpeg[:22], b"\xff\xd8"):
            self.assertGreater(insides._pixels(data, "image/jpeg"), insides.MOST_PIXELS)

    def test_the_kinds_no_browser_shows(self):
        keys = [f"p:0:{HAT}", "z:Kitsu/PSD/shirt.psd", "z:Kitsu/PSD/shirt.png"]
        got = insides.pictures(self.one, keys)
        self.assertEqual(got, {keys[0]: f"small-i0-{HAT}.png"})
        self.assertEqual(pixels(insides.picture(packages.look_inside(self.one)["id"], got[keys[0]])[0]), (4, 2, [RED * 4, GREEN * 4]))
        got = insides.pictures(self.zip, keys)
        self.assertEqual(sorted(n.split("-")[0] for n in got.values()), ["small", "z2.png"])
        self.assertEqual(pixels(insides.picture(packages.look_inside(self.zip)["id"], got[keys[1]])[0]), (4, 2, [b"\xff\0\0" * 4, b"\0\0\xff" * 4]))

    def test_what_isnt_shown(self):
        asked = [f"p:0:{BROKEN}", f"p:0:{HUGE}", f"p:0:{GUID['Skin.mat']}", f"p:7:{HAT}", "p:x:y", "z:Kitsu/PSD/shirt.png", "", "p", "p:0:../../x"]
        self.assertEqual(insides.pictures(self.one, asked), {})
        with mock.patch.object(insides, "MAX_PICTURE", 100):
            self.assertEqual(insides.pictures(self.one, [f"p:0:{GUID['skin.png']}"]), {})
        cid = packages.look_inside(self.one)["id"]
        (packages.cache_dir() / cid / "z1.png").write_bytes(b"<html>")
        for name in ("inside.json", "../secret.png", "z1.png", "z2.png", f"i0-{HAT}.svg", ""):
            self.assertIsNone(insides.picture(cid, name), name)
        self.assertIsNone(insides.picture("..", "z1.png"))

    def test_targas(self):
        rows = [RED * 2 + BLUE * 2, GREEN * 4, CLEAR * 4]
        for how in (0, 0x20, 0x10, 0x30):
            for packed in (False, True):
                with self.subTest(how=how, packed=packed):
                    self.assertEqual(pixels(targa.small(tga(4, rows, how, packed))), (4, 3, rows))
        big = tga(1500, [RED * 1500] * 700)
        self.assertEqual(pixels(targa.small(big))[:2], (500, 234))
        grey = struct.pack("<BBB5xHHHHBB", 0, 0, 3, 0, 0, 2, 1, 8, 0x20) + b"\x10\x20"
        self.assertEqual(pixels(targa.small(grey)), (2, 1, [b"\x10\x20"]))
        for bad in (b"", big[:-1], big[:10], b"\0" * 40, tga(4, rows, packed=True)[:-3], b"\xff" * 400):
            self.assertIsNone(targa.small(bad))

    def test_photoshops(self):
        rows = [RED * 3, GREEN * 3, BLUE * 3]
        for packed in (False, True):
            self.assertEqual(pixels(targa.small_psd(psd(3, rows, packed))), (3, 3, [r[0:3] * 3 for r in rows]))
        many = b"8BPS" + struct.pack(">H6xHIIHH", 1, 65_535, 32_768, 1, 8, 3) + b"\0" * 14 + b"\0" * 100_000
        self.assertIsNone(targa.small_psd(many), "never a list of 2 billion rows")
        for bad in (b"", b"8BPS", psd(3, rows, False)[:-1], psd(3, rows, True)[:40], b"8BPS" + b"\xff" * 60):
            self.assertIsNone(targa.small_psd(bad))


class OnThePage(Inside):
    """Through the server, and in the window."""

    def setUp(self):
        super().setUp()
        man = downloader.Manifest(self.base / "lib" / "Booth")
        rec = man.record("111", "Kitsu Studio", "Kitsu")
        rec.update(name="Kitsu", creator="Kitsu Studio")
        for n, f in enumerate((self.one, self.zip)):
            rec["files"][f"f{n}"] = {"path": f.name, "size": f.stat().st_size}
        man.save()
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.base / "lib"), "setup_done": True, "ui": {"toured": True}}, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def ask(self, method: str, path: str, body=None, key: bool = True):
        """(what it answers, with what)."""
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=30)
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={"Content-Type": "application/json", **({ACCESS_HEADER: self.srv.key} if key else {})})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, data if r.getheader("Content-Type", "").startswith("image/") else json.loads(data or b"{}") if data[:1] == b"{" else data

    def test_what_the_server_answers(self):
        path = "Booth/Kitsu Studio/Kitsu/Kitsu.unitypackage"
        self.assertEqual(self.ask("POST", "/api/look-inside/uses", {"path": path})[1]["uses"]["0"][GUID["Skin.mat"]]["missing"], 0)
        self.assertEqual(self.ask("POST", "/api/look-inside/prefab", {"path": path, "n": 0, "guid": GUID["Kitsu.prefab"]})[1]["name"], "Kitsu")
        for n, guid in ((0, "x"), (-1, GUID["Kitsu.prefab"]), ("0", GUID["Kitsu.prefab"]), (True, GUID["Kitsu.prefab"]), (None, None)):
            self.assertEqual(self.ask("POST", "/api/look-inside/prefab", {"path": path, "n": n, "guid": guid})[0], 400)
        for want in (None, "p:0:x", [3], ["x" * 3000]):
            self.assertEqual(self.ask("POST", "/api/look-inside/pictures", {"path": path, "want": want})[0], 400)
        key = f"p:0:{GUID['skin.png']}"
        name = self.ask("POST", "/api/look-inside/pictures", {"path": path, "want": [key]})[1]["pictures"][key]
        cid = packages.look_inside(self.one)["id"]
        self.assertEqual(self.ask("GET", f"/inside/{cid}/{name}"), (200, png(1024, 768)))
        self.assertIn(self.ask("GET", f"/inside/{cid}/{name}", key=False)[0], (401, 403))
        data = "data:image/png;base64," + base64.b64encode(png(256, 192)).decode()
        for bad in ("", "data:image/png;base64,%%%", "data:text/html;base64," + data.partition(",")[2], data[:60]):
            self.assertEqual(self.ask("POST", "/api/look-inside/small", {"id": cid, "name": name, "data": bad})[0], 400)
        self.assertEqual(self.ask("POST", "/api/look-inside/small", {"id": cid, "name": name, "data": data}), (200, {"name": f"small-{name}"}))
        self.assertEqual(self.ask("GET", f"/inside/{cid}/small-{name}")[0], 200)
        for route in ("uses", "prefab", "pictures"):   # (only files in your folders, and none in your hidden library)
            self.assertEqual(self.ask("POST", f"/api/look-inside/{route}", {"path": "../data/config.json"})[0], 404)
            with mock.patch.object(self.srv.RequestHandlerClass, "_hidden_file", return_value=True):
                self.assertEqual(self.ask("POST", f"/api/look-inside/{route}", {"path": path, "n": 0, "guid": GUID["Kitsu.prefab"], "want": [key]})[0], 403)

    @unittest.skipUnless(BROWSER, "needs a Playwright browser")
    def test_in_the_window(self):
        with sync_playwright() as pw, mock.patch.object(server, "reveal", lambda p: "your file manager"):
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1200, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.click("nav.apptabs a[href='/downloads']")
            page.click("#grid .slot")
            files, win = page.locator("#detail .files li"), page.locator("#insideWin")
            files.filter(has_text="Kitsu.unitypackage").locator("[data-act='inside']").click()
            row = lambda name: win.locator("li.f", has_text=name)   # noqa: E731
            page.fill("#insideQ", "kitsu/ .")
            for name in ("skin.png", "cloth.png", "hat.tga"):
                row(name).scroll_into_view_if_needed()   # (each is read once it's in view)
                row(name).locator(".pvb img").wait_for()
            row("broken.png").scroll_into_view_if_needed()
            self.assertEqual(row("broken.png").locator("img").count(), 0)
            self.assertEqual(row("skin.png").locator("img").evaluate("i => [i.naturalWidth, i.naturalHeight]"), [512, 384])
            row("skin.png").locator(".pvb").click()
            win.locator(".larger img").wait_for()
            page.fill("#insideQ", "/Kitsu.prefab")
            win.get_by_text("1 file matches.").wait_for()
            win.locator(".partsb").click()
            win.get_by_text("It's a whole avatar. It has 5 parts. 2 are hidden at first.").wait_for()
            parts = win.locator(".parts li")
            self.assertEqual(parts.count(), 7)
            self.assertIn("Hidden", parts.filter(has_text="Fish").inner_text())
            parts.filter(has_text="Body").locator(".mat img").wait_for()
            page.fill("#insideQ", "Skin.mat")
            row("Skin.mat").locator("input.pick").check()
            win.locator(".said", has_text="1 more, ").wait_for()
            for on, came in ((True, ["Skin.mat", "skin.png"]), (False, ["Skin.mat"])):
                win.locator("#insideImages").set_checked(on)
                with page.expect_response("**/api/look-inside/extract") as answer:
                    win.locator("[data-x=extract][data-what=chosen]").click()
                    page.locator(".toast", has_text="out, into").last.wait_for()
                self.assertEqual(answer.value.json()["files"], len(came))
                self.assertEqual(win.locator(".said").count(), int(on))
            page.keyboard.press("Escape")
            files.filter(has_text="Kitsu.zip").locator("[data-act='inside']").click()
            win.locator("summary", has_text="Every file in the zip").click()
            for name in ("shirt.png", "shirt.psd"):
                row(name).locator("img").wait_for()
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
