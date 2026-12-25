"""Sets (hoard/sets.py): products you group to use together, listed in catalog.json for Hoard for Unity."""
import json
import os
import tempfile
import threading
import time
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path
from unittest import mock


from hoard import downloader, sets, storage
from hoard.tags import tag_key

RUSK, HOODIE = tag_key("Booth", "Rusk"), tag_key("Booth", "Hoodie for Rusk")


class Store(IsolatedTestCase):
    def setUp(self):
        self.store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")

    def test_make_change_and_delete(self):
        made = self.store.change({"action": "create", "name": "Rusk, winter", "items": [RUSK, HOODIE, RUSK]})["made"]
        self.assertEqual(self.store.load()["sets"], [{"id": made, "name": "Rusk, winter", "items": [RUSK, HOODIE]}])
        self.store.change({"action": "rename", "id": made, "name": "Rusk winter"})
        self.store.change({"action": "remove", "id": made, "items": [RUSK]})
        self.store.change({"action": "add", "id": made, "items": [RUSK, "not a key!", HOODIE]})
        self.assertEqual(self.store.load()["sets"][0], {"id": made, "name": "Rusk winter", "items": [HOODIE, RUSK]})
        self.store.change({"action": "delete", "id": made})
        self.assertEqual(self.store.load()["sets"], [])

    def test_read_and_checked_once_until_it_changes(self):
        """sets.json is checked once and kept until it changes: a wishlist's pictures each looked it up, and checking
        every set's products each time made a long wishlist's pictures take seconds."""
        made = self.store.change({"action": "create", "name": "Rusk", "items": [RUSK]})["made"]
        with mock.patch.object(sets.SetStore, "sanitize", wraps=sets.SetStore.sanitize) as checked:
            first = self.store.view()
            self.assertIs(self.store.view(), first, "read again though nothing changed")
            self.assertIs(sets.SetStore(self.store.path).view(), first, "another SetStore of the same file reads it too")
            self.assertEqual(checked.call_count, 1)
            mine = self.store.load()   # (a copy, yours to change: the one kept isn't)
            mine["sets"][0]["items"].append(HOODIE)
            self.assertEqual(self.store.view()["sets"][0]["items"], [RUSK])
            self.store.change({"action": "add", "id": made, "items": [HOODIE]})
            self.assertEqual(self.store.view()["sets"][0]["items"], [RUSK, HOODIE], "a change is seen at once")
            raw = json.loads(self.store.path.read_text("utf-8"))   # changed outside Hoard: read again
            raw["sets"][0]["name"] = "Rusk, edited"
            self.store.path.write_text(json.dumps(raw), "utf-8")
            self.assertEqual(self.store.view()["sets"][0]["name"], "Rusk, edited")

    def test_kept_in_the_database_read_once_until_it_changes(self):
        store = sets.SetStore()   # (Hoard's own sets.json: kept in SQLite, its revision says when it changed)
        self.assertTrue(storage.managed(store.path))
        made = store.change({"action": "create", "name": "Rusk", "items": [RUSK]})["made"]
        first = store.view()
        self.assertIs(store.view(), first)
        store.change({"action": "rename", "id": made, "name": "Rusk winter"})
        self.assertEqual(store.view()["sets"][0]["name"], "Rusk winter")

    def test_json_round_trip_and_hidden_products(self):
        local = tag_key("Local", "My asset")
        for kind in (None, "wishlist"):
            made = self.store.change({"action": "create", "name": "Portable", "items": [RUSK, HOODIE, local],
                                      "note": "My note", "kind": kind})["made"]
            exported = self.store.export_json(made)
            imported = self.store.import_json(json.loads(json.dumps(exported)))
            original, restored = [x for x in imported["sets"] if x["id"] in (made, imported["made"])]
            self.assertNotEqual(original["id"], restored["id"])
            self.assertEqual({k: v for k, v in original.items() if k != "id"},
                             {k: v for k, v in restored.items() if k != "id"})
            self.assertEqual(self.store.export_json(made, {HOODIE})["set"]["items"], [RUSK, local])

    def test_json_cover_picture_round_trip(self):
        import base64
        made = self.store.change({"action": "create", "name": "Cover", "items": []})["made"]
        self.store.change({"action": "picture", "id": made, "image": base64.b64encode(PNG_4x3).decode()})
        raw = self.store.export_json(made)
        imported = self.store.import_json(raw)
        one = next(x for x in imported["sets"] if x["id"] == imported["made"])
        self.assertEqual(sets.picture_file(one).read_bytes(), PNG_4x3)

    def test_json_import_rejects_invalid_data_without_changes(self):
        before = self.store.load()
        for raw in (None, {}, {"format": "hoard-set", "version": 2},
                    {"format": "hoard-set", "version": 1, "set": {"name": "Broken", "items": [42]}},
                    {"format": "hoard-set", "version": 1, "set": {"name": "Broken", "items": [], "photos": 42}}):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.store.import_json(raw)
            self.assertEqual(self.store.load(), before)

    def test_json_import_drops_machine_ids_and_short_credentials(self):
        raw = {"format": "hoard-set", "version": 1, "set": {"id": "existing", "name": "Imported", "items": [],
               "picture": "12345678.png", "short": {"token": "secret"}}}
        made = self.store.import_json(raw)
        one = made["sets"][0]
        self.assertNotEqual(one["id"], "existing")
        self.assertNotIn("short", one)
        self.assertNotIn("picture", one)

    def test_set_dependencies_persist_and_travel_with_the_set(self):
        made = self.store.change({"action": "create", "name": "Requirements", "items": SHARED["items"]},
                                 SHARED["products"].get)["made"]
        self.store.change({"action": "dependencies", "id": made, "dependencies": ["lilToon", "VRCFury", "lilToon", ""]})
        one = self.store.load()["sets"][0]
        self.assertEqual(one["dependencies"], ["lilToon", "VRCFury"])
        restored = self.store.import_json(self.store.export_json(made))
        self.assertEqual(restored["sets"][-1]["dependencies"], one["dependencies"])
        code, count = sets.share_code(one)
        self.assertGreater(count, 0)
        shared = sets.from_code(code)
        self.assertEqual(shared["dependencies"], one["dependencies"])
        imported = self.store.change({"action": "import", "code": code})
        self.assertEqual(imported["sets"][-1]["dependencies"], one["dependencies"])
        parts = self.store.split(made, [[RUSK], [HOODIE]])
        self.assertTrue(all(x["dependencies"] == one["dependencies"] for x in parts["sets"] if x["id"] in parts["made"]))
        self.store.change({"action": "dependencies", "id": made, "dependencies": []})
        self.assertNotIn("dependencies", self.store.load()["sets"][0])

    def test_placeholder_json_round_trip_and_resolution_keeps_position(self):
        made = self.store.change({"action": "create", "name": "Planned", "items": [RUSK]})["made"]
        self.store.change({"action": "placeholder-add", "id": made, "name": "Hair to make"})
        original = self.store.load()["sets"][0]
        key = next(iter(original["placeholders"]))
        restored = self.store.import_json(self.store.export_json(made))["sets"][-1]
        self.assertEqual(restored["placeholders"], {key: "Hair to make"})
        self.store.change({"action": "add", "id": made, "items": [HOODIE]})
        resolved = self.store.change({"action": "placeholder-resolve", "id": made, "key": key, "target": HOODIE})["sets"][0]
        self.assertEqual(resolved["items"], [RUSK, HOODIE])
        self.assertNotIn("placeholders", resolved)
        with self.assertRaises(ValueError):
            self.store.change({"action": "placeholder-resolve", "id": made, "key": key, "target": "missing"})

    def test_what_cant_be_done(self):
        for body in ({"action": "create", "name": "  "}, {"action": "rename", "id": "nope", "name": "x"},
                     {"action": "explode", "id": "x"}, {"action": "create", "name": 7}):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.store.change(body)

    def test_a_damaged_file(self):
        self.store.path.write_text('{"sets": [{"id": "ab", "name": "\\u202eevil", "items": ["booth:rusk", 4]}, '
                                   '{"id": "../x", "name": "y"}, "nope"]}', "utf-8")
        self.assertEqual(self.store.load()["sets"], [{"id": "ab", "name": "evil", "items": ["booth:rusk"]}])
        self.store.path.write_text("{not json", "utf-8")
        self.assertEqual(self.store.load(), {"sets": []})


BOOTH_PIC = "https://booth.pximg.net/c/300x300_a2_g5/11d082f4/i/1/03e2fc69_base_resized.jpg"


def _png(w: int, h: int) -> bytes:
    import struct
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + b"\xc8\x78\x3c" * w for _ in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


PNG_4x3 = _png(40, 30)
SHARED = {"name": "Rusk, winter", "note": "For snowy worlds.\nHair: the short one.", "photos": ["https://i.imgur.com/abc.png"],
          "items": [RUSK, HOODIE, "local:mypants"],
          "products": {RUSK: {"store": "booth", "id": "1", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1",
                              "thumbnail": BOOTH_PIC},
                       HOODIE: {"store": "booth", "name": "Hoodie for Rusk", "creator": "Mochi"},
                       "local:mypants": {"store": "local", "name": "My Pants"}}}


def packed(doc: dict) -> str:
    """A code, packed by hand: what someone could make without Hoard."""
    import base64
    import zlib
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    raw = c.compress(json.dumps(doc).encode()) + c.flush()
    return sets.CODE_PREFIX + base64.urlsafe_b64encode(raw).decode().rstrip("=")


class Pictures(IsolatedTestCase):
    """A picture you choose for a set's tile: checked by what it is, a new file each time, gone with its set."""

    def setUp(self):
        self.store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")
        __import__("shutil").rmtree(sets.pictures_dir(), True)

    def test_choose_change_and_take_off(self):
        import base64
        png = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 30).decode()
        made = self.store.change({"action": "create", "name": "Rusk"})["made"]
        self.store.change({"action": "picture", "id": made, "image": png})
        first = sets.picture_file(self.store.load()["sets"][0])
        self.assertEqual((first.parent, first.suffix), (sets.pictures_dir(), ".png"))
        self.store.change({"action": "picture", "id": made, "image": png})
        second = sets.picture_file(self.store.load()["sets"][0])
        self.assertNotEqual(first, second, "a new name, so a page never shows the old one")
        self.assertEqual(list(sets.pictures_dir().iterdir()), [second], "the one it replaced is gone")
        for bad in ("data:image/svg+xml;base64," + base64.b64encode(b"<svg onload=alert(1)>").decode(),
                    "data:image/png;base64,!!!", "x" * (800 * 1024), 12):
            with self.assertRaises(ValueError):
                self.store.change({"action": "picture", "id": made, "image": bad})
        self.assertEqual(sets.picture_file(self.store.load()["sets"][0]), second, "a picture refused changes nothing")
        self.store.change({"action": "picture", "id": made, "image": None})
        self.assertNotIn("picture", self.store.load()["sets"][0])
        self.assertEqual(list(sets.pictures_dir().iterdir()), [])
        self.store.change({"action": "picture", "id": made, "image": png})
        self.store.change({"action": "delete", "id": made})
        self.assertEqual(list(sets.pictures_dir().iterdir()), [], "deleting a set deletes its picture")

    def test_a_picture_name_from_a_file_is_checked(self):
        raw = {"sets": [{"id": "a1", "name": "x", "items": [], "picture": "../../etc/passwd"},
                        {"id": "b2", "name": "y", "items": [], "picture": "0123abcd.png"}]}
        clean = sets.SetStore.sanitize(raw)["sets"]
        self.assertNotIn("picture", clean[0])
        self.assertEqual(clean[1]["picture"], "0123abcd.png")
        self.assertIsNone(sets.picture_file(clean[1]), "named, but not there: none (a backup brings the set, not its picture)")


def long_wishlist(count: int) -> list[dict]:
    """A store's wishlist of made-up products, as a long Booth list reads: names, creators, pages, pictures, prices."""
    import random
    r = random.Random(7)
    word = lambda: "".join(r.choice("abcdefghijklmnopqrstuvwxyzアバターモデル衣装") for _ in range(r.randint(4, 9)))  # noqa: E731
    return [{"store": "booth", "id": str(1000 + n), "name": f"【VRChat】{word()} {word()} {word()} #{n}",
             "creator": f"{word()} studio", "url": f"https://booth.pm/ja/items/{1000 + n}",
             "thumbnail": f"https://booth.pximg.net/c/300x300_a2_g5/{r.getrandbits(64):016x}/i/{1000 + n}/"
                          f"{r.getrandbits(128):032x}_base_resized.jpg",
             "price": {"text": "¥500", "amount": 500, "currency": "JPY"}} for n in range(count)]


class Splitting(IsolatedTestCase):
    """A set too big for one short link (Booth's Loved items of 808 products, say) is split into sets that each fit,
    in its order, each as full as it can be; the set stays as it is."""

    def setUp(self):
        patch = mock.patch.dict(sets._parts_kept, {}, clear=True)
        patch.start()
        self.addCleanup(patch.stop)
        self.store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")
        self.store.put_wishlists([{"store": "booth", "list": "Loved items", "products": long_wishlist(900)}])
        wish = self.store.load()["sets"][0]
        self.store.change({"action": "note", "id": wish["id"], "note": "For later"})
        self.wish = self.store.load()["sets"][0]

    def test_in_parts_that_each_fit_a_short_link(self):
        from hoard import shortlinks
        self.assertFalse(shortlinks.fits(sets.share_code(self.wish)[0]), "too big for one")
        parts = sets.share_parts(self.wish)
        self.assertGreaterEqual(len(parts), 2)
        self.assertEqual([k for part in parts for k in part], self.wish["items"], "every product, once, in order")
        for n, part in enumerate(parts):
            named = {**self.wish, "name": sets.part_name(self.wish["name"], n + 1, len(parts)), "items": part}
            self.assertEqual(named["name"], f"{self.wish['name']} ({n + 1} of {len(parts)})")
            self.assertTrue(shortlinks.fits(sets.share_code(named)[0]), f"part {n + 1} fits")
            if n < len(parts) - 1:   # as full as it can be: one more wouldn't fit, under the name it's sized by
                more = {**named, "name": sets.part_name(self.wish["name"], 1, 1), "items": part + [parts[n + 1][0]]}
                self.assertFalse(shortlinks.fits(sets.share_code(more)[0]))
        # hidden products aren't shared, so they take no room: with a hundred or so a part, hiding a third of three
        # hundred saves one (issue #183)
        few = {**self.wish, "items": self.wish["items"][:300]}
        room = len(sets.share_code({**few, "items": few["items"][:100]})[0]) + 64
        small = lambda code: len(code) <= room   # noqa: E731
        whole = sets.share_parts(few, fits=small)
        self.assertGreaterEqual(len(whole), 3)
        self.assertLess(len(sets.share_parts(few, leave_out=set(few["items"][:100]), fits=small)), len(whole))
        self.assertEqual(sets.share_parts({**self.wish, "items": self.wish["items"][:20]}), [self.wish["items"][:20]], "one that fits: one part")

    def test_split_into_new_sets(self):
        parts = sets.share_parts(self.wish)
        made = self.store.split(self.wish["id"], parts)["made"]
        after = {s["id"]: s for s in self.store.load()["sets"]}
        self.assertEqual(after[self.wish["id"]], self.wish, "the set stays as it is")
        for n, (sid, part) in enumerate(zip(made, parts), 1):
            s = after[sid]
            self.assertEqual(s["name"], f"Booth: Loved items ({n} of {len(parts)})")
            self.assertEqual((s["items"], s["note"], s["kind"]), (part, "For later", "wishlist"))
            self.assertNotIn("source", s, "a wishlist of your own: reading Booth's list again changes only the list itself")
            self.assertEqual(s["products"][part[0]]["price"]["amount"], 500, "with what's known of its products")
        self.store.put_wishlists([{"store": "booth", "list": "Loved items", "products": long_wishlist(3)}])
        self.assertEqual(len(self.store.load()["sets"]), 1 + len(parts), "read again: no new wishlist, the parts left alone")
        with self.assertRaises(ValueError):
            self.store.split(self.wish["id"], [self.wish["items"]])   # (one part: nothing to split)

    def test_a_long_name_in_any_script(self):
        """Parts are sized under the longest name, in bytes, any of them can have, not a shorter one: with a name of
        60 characters of three bytes each, every part fits under its real name; and a set too big only for its own
        name splits in two, never into one part (issue #179)."""
        import random
        r = random.Random(7)
        name = "".join(chr(r.randint(0x4E00, 0x9FFF)) for _ in range(60))   # (no two alike: they don't pack)
        s = {**self.wish, "name": name}
        parts = sets.share_parts(s)
        from hoard import shortlinks
        for n, part in enumerate(parts, 1):
            self.assertTrue(shortlinks.fits(sets.share_code({**s, "name": sets.part_name(name, n, len(parts)), "items": part})[0]))
        for n, total in ((1, 1), (1, 9), (9, 9), (1, 10), (10, 10), (100, 100)):   # (never longer than the sizing name)
            self.assertLessEqual(len(sets.part_name(name, n, total).encode()), len(sets.part_name(name, 1, 1).encode()))
        few = {**s, "items": s["items"][:40]}
        own = len(sets.share_code(few)[0])
        sized = len(sets.share_code({**few, "name": sets.part_name(name, 1, 1)})[0])
        self.assertLess(sized, own, "under a part's name it's smaller")
        halves = sets.share_parts(few, fits=lambda code: len(code) < own)   # (too big under its own name alone)
        self.assertEqual(halves, [few["items"][:20], few["items"][20:]])

    def test_split_takes_the_set_as_it_is_then(self):
        """Split works out its parts as it splits, under the lock, so a product added since Share... is in one
        (issue #179)."""
        sid = self.wish["id"]
        stale = sets.share_parts(self.wish)
        self.store.change({"action": "add", "id": sid, "items": [RUSK]},
                          lambda key: {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1"})
        made = self.store.split(sid, lambda s: sets.share_parts(s))["made"]
        after = {s["id"]: s for s in self.store.load()["sets"]}
        self.assertIn(RUSK, after[sid]["items"])
        self.assertEqual([k for m in made for k in after[m]["items"]], after[sid]["items"], "every product, the new one too")
        self.assertNotIn(RUSK, [k for p in stale for k in p], "(as the parts worked out before it was added didn't have it)")

    def test_the_same_parts_are_kept(self):
        """Share... on the same set again: its parts are kept, not worked out again (issue #181)."""
        tries = []

        def counted(code):
            tries.append(code)
            return len(code) < 9000
        first = sets.share_parts(self.wish, fits=counted)
        n = len(tries)
        self.assertEqual(sets.share_parts(self.wish, fits=counted), first)
        self.assertLessEqual(len(tries) - n, 1, "at most whether the whole set fits is asked again")
        changed = {**self.wish, "note": "Changed"}
        sets.share_parts(changed, fits=counted)
        self.assertGreater(len(tries), n + 2, "a changed set is worked out again")

    def test_a_long_name_keeps_its_part_number(self):
        made = self.store.change({"action": "create", "name": "A" * 60, "items": [RUSK, HOODIE]})["made"]
        parts = self.store.split(made, [[RUSK], [HOODIE]])["made"]
        names = [s["name"] for s in self.store.load()["sets"] if s["id"] in parts]
        self.assertEqual([len(n) <= 60 and n.endswith(f"({i} of 2)") for i, n in enumerate(names, 1)], [True, True])


class Sharing(IsolatedTestCase):
    """A set shared as a code: the set itself, in a link to the viewer on Hoard's website, never uploaded."""

    def test_there_and_back(self):
        code, n = sets.share_code(SHARED)
        self.assertEqual(n, 2, "your own (Local) products aren't shared")
        self.assertNotIn("pants", json.dumps(sets.from_code(code)).lower())
        for given in (code, sets.share_link(code), f"  {code[:20]}\n{code[20:]} ", "Look: " + sets.share_link(code)):
            got = sets.from_code(given)
            self.assertEqual((got["name"], got["note"], got["photos"], got["items"]),
                             ("Rusk, winter", SHARED["note"], SHARED["photos"], [RUSK, HOODIE]))
            self.assertEqual(got["products"][RUSK]["thumbnail"], BOOTH_PIC)
            self.assertEqual(got["products"][RUSK]["url"], "https://booth.pm/ja/items/1")
        self.assertTrue(sets.share_link(code).startswith("https://hoard.furryup.link/set.html#H1."))

    def test_what_a_code_cant_bring(self):
        """A code is from anyone: every part is checked as Hoard's own file is."""
        got = sets.from_code(packed({"v": 1, "n": "\u202eevil", "p": ["https://evil.example/x.png", "http://i.imgur.com/a.png",
                                                                       "https://i.imgur.com/ok.png"], "i": [
            ["booth", "1", "Rusk", "Kitsu", "javascript:alert(1)", "https://evil.example/pic.jpg"],
            ["booth", "2", "Hoodie", "Mochi", "https://booth.pm.evil.example/items/2", "https://public-files.gumroad.com/x"],
            ["local", "", "Mine"], ["nowhere", "", "Thing"], ["booth", "3", ""], "not a row", [7, 8]]}))
        self.assertEqual(got["name"], "evil")
        self.assertEqual(got["photos"], ["https://i.imgur.com/ok.png"], "photos only from the photo sites, https only")
        self.assertEqual(got["items"], [tag_key("booth", "Rusk"), tag_key("booth", "Hoodie")])
        for p in got["products"].values():
            self.assertNotIn("url", p, "a store page only on the store's own site")
            self.assertNotIn("thumbnail", p, "a picture only from the store's own image host")
        for bad in ("", "nonsense", "H1.", "H1.!!!!", "H1." + "A" * 400, packed({"v": 2, "i": []}), packed({"v": 1, "i": []}),
                    sets.CODE_PREFIX + "x" * (sets.MAX_CODE + 1), None, 7):
            with self.subTest(bad=str(bad)[:30]), self.assertRaises(ValueError):
                sets.from_code(bad)

    def test_a_code_that_unpacks_to_too_much(self):
        """A small code that unpacks to gigabytes (a "zip bomb") is refused before it's all unpacked."""
        import base64
        import zlib
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        raw = c.compress(b'{"v":1,"i":[],"n":"' + b"a" * (64 << 20)) + c.flush()
        code = sets.CODE_PREFIX + base64.urlsafe_b64encode(raw).decode().rstrip("=")
        self.assertLess(len(code), 200_000)
        with self.assertRaises(ValueError):
            sets.from_code(code)

    def test_added_with_its_products(self):
        store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")
        made = store.change({"action": "import", "code": sets.share_code(SHARED)[0]})["made"]
        again = store.change({"action": "import", "code": sets.share_code(SHARED)[0]})["made"]
        mine = {s["id"]: s for s in store.load()["sets"]}
        self.assertEqual(mine[made]["name"], "Rusk, winter")
        self.assertEqual(mine[again]["name"], "Rusk, winter (2)", "a set of yours keeps its name")
        self.assertEqual(mine[made]["products"][RUSK]["creator"], "Kitsu")
        self.assertEqual(mine[made]["photos"], ["https://i.imgur.com/abc.png"])
        self.assertTrue(mine[made]["from_link"], "added from a link: shown apart from your own (issue #258)")
        own = store.change({"action": "create", "name": "Mine", "items": []})["made"]
        self.assertNotIn("from_link", {s["id"]: s for s in store.load()["sets"]}[own])

    def test_note_and_photos(self):
        store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")
        made = store.change({"action": "create", "name": "x", "items": [RUSK]},
                            details=lambda k: {"store": "booth", "name": "Rusk", "url": "https://booth.pm/ja/items/1"})["made"]
        self.assertEqual(store.load()["sets"][0]["products"][RUSK]["url"], "https://booth.pm/ja/items/1", "what it is, kept")
        store.change({"action": "note", "id": made, "note": "line one\r\n\u202eline two"})
        self.assertEqual(store.load()["sets"][0]["note"], "line one\nline two")
        store.change({"action": "photos", "id": made, "photos": ["https://i.gyazo.com/a.png"]})
        for bad in (["https://evil.example/a.png"], ["https://i.imgur.com/a.png"] * 9, ["javascript:alert(1)"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                store.change({"action": "photos", "id": made, "photos": bad})
        self.assertEqual(store.load()["sets"][0]["photos"], ["https://i.gyazo.com/a.png"])

    def test_the_viewer_checks_as_hoard_does(self):
        """The viewer (site-ui/set-core.js, built into site/set.js) and its page's Content-Security-Policy allow the same
        hosts Hoard does (but a store's Hoard no longer reaches: Hoard keeps the pictures it saved of one, and shares
        none, stores/policy.py)."""
        import re
        from hoard.stores import policy
        shown = {h for s, hs in sets.STORE_IMAGE_HOSTS.items() if policy.online(s) for h in hs}
        site = Path(__file__).resolve().parent.parent / "site"
        js = (site.parent / "site-ui" / "set-core.js").read_text("utf-8")
        def js_list(name):
            return set(re.findall(r'"([a-z0-9.-]+\.[a-z]+)"', re.search(name + r" = (.*?);", js, re.S).group(1)))
        self.assertEqual(js_list("PHOTO_HOSTS"), set(sets.PHOTO_HOSTS))
        self.assertEqual(js_list("STORE_IMAGE_HOSTS"), shown)
        self.assertIn('"H1."', js)
        for part in [site.parent / "site-ui" / "set-core.js", *(site.parent / "site-ui").glob("Set*.svelte"),
                     site.parent / "site-ui" / "Picture.svelte"]:   # (each value drawn as text: no {@html} anywhere)
            source = part.read_text("utf-8")
            self.assertNotIn("innerHTML", source, "nothing from a code becomes page markup")
            self.assertNotIn("{@html", source, "nothing from a code becomes page markup")
        html = (site / "set.html").read_text("utf-8")
        csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)
        img = re.search(r"img-src ([^;]+)", csp).group(1).split()
        self.assertEqual(set(img) - {"'self'"}, {"https://" + h for h in set(sets.PHOTO_HOSTS) | shown})
        self.assertIn("script-src 'self'", csp)
        self.assertIn("default-src 'none'", csp)


# Links a product in a set can have: its public page, or its creator's. Never one of the buyer's own (a Gumroad
# purchase's download page opens its files for whoever has the link). Hoard 4.2.0 shared those: here, none is kept.
LINKS = [("gumroad", "https://gumroad.com/d/38f42c7471ed9fd07cfad9261e7fce75", None),
         ("gumroad", "https://app.gumroad.com/d/abc", None), ("gumroad", "https://app.gumroad.com/library", None),
         ("gumroad", "https://kitsu.gumroad.com/l/rusk?ref=1#x", "https://kitsu.gumroad.com/l/rusk"),
         ("gumroad", "https://gumroad.com/l/rusk", "https://gumroad.com/l/rusk"),
         ("gumroad", "https://kitsu.gumroad.com/", "https://kitsu.gumroad.com"), ("gumroad", "https://kitsu.gumroad.com/p/x", None),
         ("jinxxy", "https://jinxxy.com/my/inventory/3973499687230506857", None),
         ("jinxxy", "https://jinxxy.com/Kitsu/rusk", "https://jinxxy.com/Kitsu/rusk"),
         ("jinxxy", "https://jinxxy.com/Kitsu", "https://jinxxy.com/Kitsu"), ("jinxxy", "https://jinxxy.com/Kitsu/products", None),
         ("jinxxy", "https://jinxxy.com/market/browse", None), ("jinxxy", "https://jinxxy.com/a/b/c", None),
         ("booth", "https://booth.pm/ja/items/12345", "https://booth.pm/ja/items/12345"),
         ("booth", "https://kitsu.booth.pm/items/12345", "https://kitsu.booth.pm/items/12345"),
         ("booth", "https://kitsu.booth.pm/", "https://kitsu.booth.pm"),
         ("booth", "https://accounts.booth.pm/library", None), ("booth", "https://accounts.booth.pm/orders/1", None),
         ("payhip", "https://payhip.com/b/AbC12", "https://payhip.com/b/AbC12"), ("payhip", "https://payhip.com/b-account", None),
         ("itch", "https://kitsu.itch.io/rusk", "https://kitsu.itch.io/rusk"),
         ("itch", "https://kitsu.itch.io/rusk/download/SECRETKEY", None), ("itch", "https://itch.io/my-purchases", None),
         ("booth", "https://booth.pm.evil.example/items/1", None), ("gumroad", "http://kitsu.gumroad.com/l/a", None),
         ("gumroad", "https://user@kitsu.gumroad.com/l/a", None), ("local", "https://kitsu.gumroad.com/l/a", None)]


class PublicPagesOnly(IsolatedTestCase):
    def test_only_a_public_page(self):
        for store, url, want in LINKS:
            with self.subTest(url=url):
                self.assertEqual(sets.product_link(store, url), want)

    def test_the_first_public_one(self):
        """What a product's details copy (Copy store link) and a set shares: its public page, else its store link only
        when that's a public page too; a Gumroad purchase's own link (its download page) never."""
        purchase = "https://app.gumroad.com/d/0123abcd"
        self.assertIsNone(sets.public_page("gumroad", None, purchase))
        self.assertEqual(sets.public_page("gumroad", "https://kitsu.gumroad.com/l/rusk", purchase), "https://kitsu.gumroad.com/l/rusk")
        self.assertEqual(sets.public_page("booth", None, "https://booth.pm/ja/items/111"), "https://booth.pm/ja/items/111")

    def test_the_viewer_agrees(self):
        """The viewer (site-ui/set-core.js) checks a link as product_link does, so a link shared from 4.2.0 doesn't show
        one of the sharer's own pages."""
        import re
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("needs Node.js")
        core = (Path(__file__).resolve().parent.parent / "site-ui" / "set-core.js").as_uri()
        script = f"const {{ storePage }} = await import({json.dumps(core)});\nconst cases = " + json.dumps([[s, u] for s, u, _ in LINKS]) + \
            ";\nprocess.stdout.write(JSON.stringify(cases.map(([s, u]) => storePage(s, u) || null)));"
        got = json.loads(subprocess.run([node, "--input-type=module", "-e", script], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(got, [want for _, _, want in LINKS])

    def test_a_set_never_shares_your_own_pages(self):
        """What a set remembers from 4.2.0 is checked again: a Gumroad download page goes, and what Hoard knows of the
        product now (its public page, else its creator's) is shared instead."""
        store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")
        store.path.write_text(json.dumps({"sets": [{"id": "a1", "name": "Rusk", "items": [RUSK, "gumroad:ears", "jinxxy:tail"],
            "products": {"gumroad:ears": {"store": "gumroad", "name": "Ears", "url": "https://gumroad.com/d/38f42c7471ed9fd07cfad9261e7fce75"},
                         "jinxxy:tail": {"store": "jinxxy", "name": "Tail", "url": "https://jinxxy.com/my/inventory/123",
                                         "thumbnail": "https://jinxxy-c.jinxxy-cdn.com/cdn-cgi/image/width=512/a/1.png"}}}]}))
        s = store.load()["sets"][0]
        self.assertNotIn("url", s["products"]["gumroad:ears"])
        self.assertNotIn("url", s["products"]["jinxxy:tail"])
        self.assertTrue(s["products"]["jinxxy:tail"]["thumbnail"].startswith("https://jinxxy-c.jinxxy-cdn.com/"),
                        "Jinxxy's pictures are kept, shown as Hoard saved them (5.2.1)")
        now = {"gumroad:ears": {"store": "gumroad", "name": "Ears", "url": "https://kitsu.gumroad.com/l/ears"}}
        code, n = sets.share_code(s, now.get)
        self.assertEqual(n, 2, "(Rusk: nothing known of it, so it isn't in it)")
        self.assertNotIn("/d/", json.dumps(sets.from_code(code)))
        self.assertEqual(sets.from_code(code)["products"]["gumroad:ears"]["url"], "https://kitsu.gumroad.com/l/ears")
        self.assertNotIn("thumbnail", sets.from_code(code)["products"]["jinxxy:tail"],
                         "a Jinxxy picture isn't shared: Hoard no longer reaches Jinxxy (5.2.1)")

    def test_its_own_page_once_known(self):
        """A product added before a refresh found its own page is remembered with its creator's; shared after it,
        it has its own."""
        s = {"name": "s", "items": ["gumroad:ears"], "products": {"gumroad:ears": {
            "store": "gumroad", "name": "Ears", "creator": "Kitsu", "url": "https://kitsu.gumroad.com"}}}
        code = sets.share_code(s)[0]
        self.assertEqual(sets.from_code(code)["products"]["gumroad:ears"]["url"], "https://kitsu.gumroad.com")
        now = {"gumroad:ears": {"store": "gumroad", "name": "Ears", "url": "https://kitsu.gumroad.com/l/ears"}}
        code = sets.share_code(s, now.get)[0]
        got = sets.from_code(code)["products"]["gumroad:ears"]
        self.assertEqual((got["url"], got["creator"]), ("https://kitsu.gumroad.com/l/ears", "Kitsu"))


class PhotoPages(IsolatedTestCase):
    """A photo's page on a photo site (imgur.com/<id>, as people copy it) is read for the picture it shows."""

    def test_the_picture_a_page_shows(self):
        page = ('<head><meta name="twitter:image" content="https://i.imgur.com/fOJAk3Lh.jpg">'
                '<meta property="og:image:width" content="600">'
                '<meta data-react-helmet="true" property="og:image" content="https://i.imgur.com/fOJAk3L.jpeg?fb"></head>')
        self.assertEqual(sets.picture_on_page(page), "https://i.imgur.com/fOJAk3L.jpeg", "og:image, in full: not ?fb's crop")
        self.assertEqual(sets.picture_on_page(page.replace('property="og:image"', 'property="og:title"')),
                         "https://i.imgur.com/fOJAk3Lh.jpg", "else twitter:image")
        self.assertEqual(sets.picture_on_page("<meta content='https://preview.redd.it/abc123.jpeg?width=640&amp;s=x' "
                                              "property='og:image'>"), "https://i.redd.it/abc123.jpeg", "Reddit's own picture")
        self.assertIsNone(sets.picture_on_page('<meta property="og:image" content="https://evil.example/a.png">'),
                          "only from the photo sites the viewer shows")
        self.assertIsNone(sets.picture_on_page("<p>no picture</p>"))
        self.assertIsNone(sets.picture_on_page(None))

    def test_which_links_are_pages(self):
        for url, want in (("https://imgur.com/fOJAk3L", True), ("https://www.reddit.com/r/vrchat/comments/x/y/", True),
                          ("https://bsky.app/profile/a.bsky.social/post/3k", True), ("https://gyazo.com/abc", True),
                          ("https://i.imgur.com/fOJAk3L.jpeg", False), ("https://evil.example/a", False),
                          ("http://imgur.com/fOJAk3L", False), ("https://imgur.com.evil.example/x", False)):
            self.assertEqual(bool(sets.photo_page(url)), want, url)

    def test_a_page_link_is_read_only_from_its_photo_site(self):
        """A page's address is put back together from Hoard's own list of photo sites (code scanning: a request whose
        whole address came from what was pasted), so its host is always one of those, whatever the link said."""
        for url, want in (("https://imgur.com/fOJAk3L", "https://imgur.com/fOJAk3L"),
                          ("https://WWW.Reddit.com./r/vrchat/comments/x/y/?utm=a b#top", "https://www.reddit.com/r/vrchat/comments/x/y/?utm=a%20b"),
                          ("https://gyazo.com", "https://gyazo.com/"), ("https://x.com/a/status/1;x=1", "https://x.com/a/status/1;x=1"),
                          ("https://bsky.app/profile/a.bsky.social/post/3k\\@evil.example", "https://bsky.app/profile/a.bsky.social/post/3k%5C@evil.example")):
            self.assertEqual(sets.photo_page(url), want, url)
        for url in ("https://user@imgur.com/x", "https://imgur.com:8443/x", "https://imgur.com@evil.example/x",
                    "https://evil.example/imgur.com/x", "https://imgur.com%2eevil.example/x"):
            self.assertIsNone(sets.photo_page(url), url)
        from hoard import server
        with mock.patch.object(server, "fetch_public", return_value=None) as fetch:
            server.read_photo_page("https://imgur.com/fOJAk3L")
        self.assertEqual(fetch.call_args.kwargs.get("hosts"), sets.PAGE_HOSTS, "nor anywhere else after a redirect")

    def test_from_a_page(self):
        asked = []

        def fetch(url):
            asked.append(url)
            return {"https://gyazo.com/abc": '<meta property="og:image" content="https://i.gyazo.com/abc.png">'}.get(url)
        self.assertEqual(sets.photo_from_page("https://gyazo.com/abc", fetch), "https://i.gyazo.com/abc.png")
        self.assertEqual(sets.photo_from_page("https://imgur.com/fOJAk3L", fetch), "https://i.imgur.com/fOJAk3L.jpeg",
                         "an Imgur picture's page that can't be read is still its picture")
        with self.assertRaisesRegex(ValueError, "couldn't find a picture"):
            sets.photo_from_page("https://imgur.com/a/album", fetch)
        with self.assertRaisesRegex(ValueError, "photo site Hoard knows"):
            sets.photo_from_page("https://evil.example/a", fetch)
        self.assertEqual(asked, ["https://gyazo.com/abc", "https://imgur.com/fOJAk3L", "https://imgur.com/a/album"],
                         "only the photo site's own page is asked for")


class InTheCatalog(IsolatedTestCase):
    def test_sets_by_their_products_folders(self):
        tmp = Path(tempfile.mkdtemp())
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        root = tmp / "dl"
        for key, creator, name in (("1", "Kitsu", "Rusk"), ("2", "Mochi", "Hoodie for Rusk")):
            folder = root / "Booth" / creator / name
            folder.mkdir(parents=True)
            (folder / "p.unitypackage").write_bytes(b"x")
            man = downloader.Manifest(root / "Booth")
            rec = man.record(key, creator, name)
            rec.update(name=name, creator=creator)
            rec["files"]["f"] = {"path": "p.unitypackage", "size": 1}
            man.save()
        sets.SetStore().change({"action": "create", "name": "Rusk, winter", "items": [HOODIE, RUSK, tag_key("Booth", "Gone")]})
        sets.SetStore().change({"action": "create", "name": "Empty", "items": []})
        downloader.build_catalog({"root": str(root), "tags": {}}, root)
        cat = json.loads((root / "catalog.json").read_text("utf-8"))
        self.assertEqual(cat["sets"], [{"name": "Rusk, winter", "items": ["Booth/Mochi/Hoodie for Rusk", "Booth/Kitsu/Rusk"]}],
                         "products it doesn't have, and sets with none, are left out")


try:
    from tests.test_packages import BROWSER
except ImportError:
    BROWSER = False


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Page(IsolatedTestCase):
    def test_make_a_set_and_show_it(self):
        import threading
        from playwright.sync_api import sync_playwright
        from hoard import config, server
        tmp = Path(tempfile.mkdtemp())
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        root = tmp / "dl"
        for key, creator, name in (("1", "Kitsu", "Rusk"), ("2", "Mochi", "Hoodie for Rusk"), ("3", "Mochi", "Skirt")):
            folder = root / "Booth" / creator / name
            folder.mkdir(parents=True)
            (folder / "p.unitypackage").write_bytes(b"x")
            man = downloader.Manifest(root / "Booth")
            rec = man.record(key, creator, name)
            rec.update(name=name, creator=creator)
            rec["files"]["f"] = {"path": "p.unitypackage", "size": 1}
            man.save()
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.click("nav.apptabs a[href='/downloads']")
            page.click("#selectBtn")
            page.locator('#grid .slot[aria-label^="Rusk"]').click()
            page.locator('#grid .slot[aria-label^="Hoodie for Rusk"]').click()
            page.click("#bulkActs [data-group='Sets']")
            self.assertEqual(page.locator(".selmenu [role=menuitem]").all_inner_texts(), ["New set from these..."],
                             "no sets yet: nothing to add to")
            page.locator(".selmenu [role=menuitem]").first.click()   # a set made of what's selected
            page.fill("dialog[open] #askName", "Rusk, winter")
            page.locator("dialog[open] button", has_text="OK").click()
            page.get_by_text("Created the set Rusk, winter with 2 products in it.").wait_for()
            page.click("#bulkActs [data-group='Sets']")
            self.assertEqual(page.locator(".selmenu [role=menuitem]").all_inner_texts(),
                             ["New set from these...", "Add to another set...", "Rusk, winter"])
            self.assertEqual(page.locator(".selmenu [role=menuitem].minor").get_attribute("aria-label"), "Add to Rusk, winter")
            page.keyboard.press("Escape")
            page.click("#bulkDone")
            page.click('#storeSeg [data-store="Sets"]')
            page.locator("#setView .settile", has_text="Rusk, winter").click()
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 2")
            self.assertIn("set=", page.url)
            page.locator('#grid .slot[aria-label^="Hoodie for Rusk"]').click()
            self.assertIn("Rusk, winter", page.locator("#detail .chips", has_text="Rusk, winter").inner_text())
            page.locator("#detail .untag[data-act='unset']").click()
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 1")
            browser.close()
        [s] = sets.SetStore().load()["sets"]
        self.assertEqual((s["name"], s["items"]), ("Rusk, winter", [RUSK]))

    def test_a_product_too_big_for_a_short_link_on_its_own(self):
        """Share... on a set with a product no short link could hold, whatever the split: it says so, and offers no
        split, rather than getting no answer at all (issue #178)."""
        import threading
        from playwright.sync_api import sync_playwright
        from hoard import config, server, shortlinks
        tmp = Path(tempfile.mkdtemp())
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        (tmp / "dl").mkdir()
        sets.SetStore().change({"action": "create", "name": "Rusk, winter", "items": [RUSK]},
                               lambda key: {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1"})
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(tmp / "dl"), "setup_done": True,
                                                  "ui": {"toured": True}}, lan=False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        too_big = ValueError("A product in this set is too big for a short link on its own.")
        with mock.patch.object(shortlinks, "fits", lambda code: False), \
                mock.patch.object(sets, "share_parts", mock.Mock(side_effect=too_big)), sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.click('#storeSeg [data-store="Sets"]')
            page.locator("#setView .settile", has_text="Rusk, winter").click()
            page.click('#setView [data-setx="share"]')
            dialog = page.locator("dialog.share")
            self.assertIn("A product in this set is too big for a short link on its own.", dialog.locator(".shortlink").inner_text())
            self.assertEqual(dialog.locator('[data-short="split"], [data-short="make"]').count(), 0)
            browser.close()
        self.assertEqual(errors, [])



@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class OpeningSplash(IsolatedTestCase):
    """Sets and Wishlists' splash (ui/SetsSplash.svelte, 6.0 beta 4's notes): over the sets area while the sets are
    read and their pictures in view come in, so the tiles show whole; with how many are in; never longer than its
    limit, whatever doesn't come; the tabs above it still work; and none at all when the pictures are there already."""

    PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                        "1f15c4890000000d49444154789c63f8cfc0f01f0005000201a5f0a4f40000000049454e44ae426082")

    def setUp(self):
        from hoard import config, library, server
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, tmp, True)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        (tmp / "dl").mkdir()
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(tmp / "dl"), "setup_done": True,
                                                      "ui": {"toured": True}}, lan=False)
        with self.srv.lib.lock:   # (in memory only)
            self.srv.lib.data["items"] = [library.item("booth", str(n), name=f"Thing {n}", creator="Kitsu",
                                                       url=f"https://booth.pm/ja/items/{n}") for n in range(1, 4)]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)
        products = {f"booth:x{n}": {"store": "booth", "name": f"Wanted {n}", "creator": "Mochi", "url": f"https://booth.pm/ja/items/{100 + n}",
                                    "thumbnail": f"https://booth.pximg.net/c/x/{n}.jpg"} for n in range(1, 9)}
        code, _ = sets.share_code({"name": "Party night", "items": list(products), "products": products})
        self.made = Tab.api(self, "/api/sets", {"action": "import", "code": code})["made"]
        self.held = []   # (the pictures asked for, while they're held back)

    def page(self, browser):
        """The Library in a browser, each picture it asks for held back until release() (self.held: those waiting)."""
        page = browser.new_page(viewport={"width": 1400, "height": 900})
        self.errors = []
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.route(lambda url: "pximg" in url or "/setpic" in url or "/api/set-picture" in url or url.endswith((".jpg", ".png")),
                   lambda route: self.held.append(route))
        return page

    def release(self, page):
        """Give the page every picture it has asked for, and any it asks for from now on."""
        for route in self.held:
            route.fulfill(status=200, content_type="image/png", body=self.PNG)
        self.held.clear()
        page.unroute_all(behavior="wait")   # (any asked for meanwhile: held, then given too)
        for route in self.held:
            route.fulfill(status=200, content_type="image/png", body=self.PNG)
        self.held.clear()

    def test_it_waits_for_the_pictures_in_view(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = self.page(browser)
            page.goto(self.srv.entry_url())
            page.locator(".slot").first.wait_for()
            page.locator('#storeSeg [data-store="Sets"]').click()
            splash = page.locator("#setSplash .sets-splash")
            splash.wait_for(state="visible", timeout=5000)
            self.assertIn("Opening your sets and wishlists", splash.inner_text())
            count = page.locator("#setSplash .splash-count .n")
            count.wait_for(state="visible")
            self.assertRegex(count.inner_text(), r"^Pictures: 0 of [1-9]\d*$", "waiting for the pictures in view")
            page.wait_for_timeout(800)
            self.assertTrue(splash.is_visible(), "still up while they're held back")
            # meanwhile each tile shows its letters under its picture, with a throbber (ui/SetArt.svelte)
            self.assertGreater(page.locator("#setView .art > .ph.under").count(), 0)
            self.assertGreater(page.locator("#setView .art > .pic-throbber").count(), 0)
            self.assertGreater(page.locator("#setView .art img.coming").count(), 0)
            self.release(page)
            splash.wait_for(state="detached", timeout=5000)
            self.assertTrue(page.evaluate("[...document.querySelectorAll('#setView img')].every(i => i.complete)"),
                            "its pictures are in once it's gone")
            self.assertEqual(page.locator("#setView .pic-throbber, #setView img.coming").count(), 0, "no throbber once they're in")
            # a set opened: its own splash, by its name, until its pictures are in
            page.route(lambda url: "pximg" in url or "/setpic" in url or url.endswith((".jpg", ".png")), lambda route: self.held.append(route))
            page.locator("[data-setopen]", has_text="Party night").click()
            splash.wait_for(state="visible", timeout=5000)
            self.assertIn("Opening Party night", splash.inner_text())
            self.release(page)
            splash.wait_for(state="detached", timeout=5000)
            shown = page.evaluate("[...document.querySelectorAll('#setView img, #grid img, #setMore img')]"
                                  ".filter(i => i.getBoundingClientRect().top < innerHeight).map(i => i.complete)")
            self.assertTrue(shown and all(shown), shown)
            # back to every set: the pictures are in already, so it goes before it shows
            page.locator("[data-setx=back]").first.click()
            page.locator("[data-setopen]").first.wait_for()
            page.wait_for_timeout(600)
            self.assertEqual(page.locator("#setSplash .sets-splash").count(), 0)
            browser.close()
        self.assertEqual(self.errors, [])

    def test_a_picture_that_is_in_has_no_letters_showing_through_it(self):
        """A product that isn't yours yet is drawn a little faded (.slot.ext.wanted), so the letters under its picture
        showed through it for good. They show while it loads, and go once it's in; one that never comes keeps its own."""
        from playwright.sync_api import sync_playwright
        products = {f"booth:{n}": {"store": "booth", "name": name, "creator": "Mochi", "url": f"https://booth.pm/ja/items/{n}",
                                   "thumbnail": f"https://booth.pximg.net/c/x/{n}.jpg"} for n, name in ((501, "Jacket"), (502, "Boots"), (503, "Hat"))}
        made = Tab.api(self, "/api/sets", {"action": "import", "code": sets.share_code({"name": "Jackets", "items": list(products),
                                                                                       "products": products})[0]})["made"]
        letters = "[...document.querySelectorAll('.slot.wanted .art > .ph.under')].map(e => getComputedStyle(e).opacity)"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = self.page(browser)
            page.goto(self.srv.entry_url().replace("/#", f"/#store=Sets&set={made}&"))
            page.wait_for_function("() => document.querySelectorAll('.slot.wanted .art img.coming').length === 3")
            self.assertEqual(page.evaluate(letters), ["1", "1", "1"], "while their pictures come")
            src = page.locator(".slot.wanted", has_text="Hat").locator("img").evaluate("i => i.src")   # (it isn't there any more)
            for _ in range(40):
                if any(r.request.url == src for r in self.held):
                    break
                page.wait_for_timeout(100)
            gone = [r for r in self.held if r.request.url == src]
            self.assertTrue(gone)
            for route in gone:
                self.held.remove(route)
                route.fulfill(status=404)
            self.release(page)
            page.wait_for_function("() => !document.querySelector('img.coming')")
            page.wait_for_function(f"() => {letters.replace('.slot.wanted', '.slot.wanted:not(:has(.ph:not(.under)))')}.join() === '0,0'", timeout=3000)   # (gone as the pictures fade in)
            self.assertEqual(page.locator(".slot.wanted .art > .ph:not(.under) b").all_inner_texts(), ["H"], "the one with no picture")
            browser.close()
        self.assertEqual(self.errors, [])

    # Every element of the sets area, by what it is and how it looks: where it is in the area, its size, how it's laid out
    LOOKS = """() => { const area = document.querySelector('#setView'), at = area.getBoundingClientRect();
        return [...area.querySelectorAll('*')].filter(e => !e.closest('svg') && e.tagName !== 'OPTION').map(e => {
          const r = e.getBoundingClientRect(), s = getComputedStyle(e);
          return [e.tagName + '.' + e.className, Math.round(r.left - at.left), Math.round(r.top - at.top), Math.round(r.width), Math.round(r.height),
                  s.position, s.display, s.opacity, s.fontSize, s.borderRadius].join(' '); }); }"""
    # Each set's tile with a picture: does the picture cover it, does it show, and are its letters what's on top?
    PICTURES = """() => [...document.querySelectorAll('#setView .settile .art')].filter(a => a.querySelector('img')).map(a => {
        const r = a.getBoundingClientRect(), i = a.querySelector('img'), q = (i.closest('.collage') || i).getBoundingClientRect();
        const top = document.elementFromPoint(r.left + r.width / 4, r.top + r.height / 2);
        return { covers: Math.abs(q.top - r.top) < 2 && Math.abs(q.height - r.height) < 2, shows: getComputedStyle(i).opacity,
                 letters: !!(top && top.closest('.ph')) }; })"""

    def test_the_same_from_the_library_and_downloads(self):
        """Sets and Wishlists opened from either: the same splash, tiles, pictures over their letters, and set opened.
        From Downloads, whose styles had fallen behind, it showed only letters, and a mascot as wide as it could be."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            seen = {}
            for view, address in (("library", "/"), ("downloads", "/downloads")):
                page = self.page(browser)
                page.goto(self.srv.entry_url())
                page.locator(".slot").first.wait_for()
                if view == "downloads":
                    page.locator('.apptabs a[href="/downloads"]').first.click()
                page.wait_for_function("v => document.querySelector(`#${v}Styles`).media !== 'not all'", arg=view)
                self.assertEqual(page.evaluate("location.pathname"), address)
                page.locator('#storeSeg [data-store="Sets"]').click()
                splash = page.locator("#setSplash .sets-splash")
                splash.wait_for(state="visible", timeout=5000)
                mascot = page.locator("#setSplash .hm-teacher").bounding_box()
                self.assertEqual((round(mascot["width"]), round(mascot["height"])), (96, 96), (view, "the mascot's size"))
                self.release(page)
                splash.wait_for(state="detached", timeout=8000)
                page.wait_for_timeout(400)   # (the pictures fade in over their letters)
                pictures = page.evaluate(self.PICTURES)
                self.assertTrue(pictures, "a set with pictures")
                self.assertEqual(pictures, [{"covers": True, "shows": "1", "letters": False}] * len(pictures), view)
                tiles = page.evaluate(self.LOOKS)
                page.locator("[data-setopen]", has_text="Party night").click()
                page.locator("#setView .sethead").wait_for()
                page.wait_for_timeout(1200)
                self.assertEqual(splash.count(), 0)
                seen[view] = (tiles, page.evaluate(self.LOOKS))
                page.close()
            browser.close()
        for part, what in enumerate(("every set", "a set opened")):
            self.assertEqual(seen["downloads"][part], seen["library"][part], what)
        self.assertEqual(self.errors, [])

    def test_it_covers_the_sets_at_every_text_size(self):
        """The splash lies over the sets' column, below the tabs, at each text size (Settings), a zoom on the whole page:
        placed where it's measured, it sat to the right and too low at 115%, with the sets showing beside it."""
        from hoard.server import TEXT_SIZES
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            for size in TEXT_SIZES:
                with self.subTest(size=size):
                    self.srv.cfg["display"] = {"text_size": size, "pause_animations": False, "reduce_motion": False}
                    page = self.page(browser)
                    page.goto(self.srv.entry_url())
                    page.locator(".slot").first.wait_for()
                    page.locator('#storeSeg [data-store="Sets"]').click()
                    page.locator("#setSplash .sets-splash").wait_for(state="visible", timeout=5000)
                    page.locator("#setView .art img.coming").first.wait_for(state="attached")
                    at = page.evaluate("""() => { const box = e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
                        return { zoom: document.documentElement.style.zoom, splash: box(document.querySelector('#setSplash .sets-splash')),
                                 sets: box(document.querySelector('#setView')), column: box(document.querySelector('#setView').parentElement),
                                 tabs: box(document.querySelector('#storeSeg')), window: [innerWidth, innerHeight] }; }""")
                    self.assertEqual(at["zoom"], "" if size == 100 else str(size / 100).rstrip("0"), "this text size is on")
                    for side, (got, want) in enumerate(zip(at["splash"], (at["column"][0], at["sets"][1], at["column"][2], at["window"][1]))):
                        self.assertAlmostEqual(got, want, delta=1.5, msg=f"{('left', 'top', 'right', 'bottom')[side]}: {at}")
                    self.assertGreaterEqual(at["splash"][1], at["tabs"][3] - 1.5, "the tabs still show")
                    self.release(page)
                    page.close()
            browser.close()
        self.assertEqual(self.errors, [])

    def test_never_longer_than_its_limit_and_the_tabs_still_work(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = self.page(browser)   # (the pictures never come)
            page.goto(self.srv.entry_url().replace("/#", f"/#store=Sets&set={self.made}&"))
            splash = page.locator("#setSplash .sets-splash")
            splash.wait_for(state="visible", timeout=5000)
            started = time.monotonic()
            splash.wait_for(state="detached", timeout=12000)
            self.assertLess(time.monotonic() - started, 8, "it goes after its limit, whatever hasn't come")
            self.assertTrue(page.locator("[data-setx=back]").first.is_visible(), "the set, as it is")
            # up again, then another tab chosen while it's up: it goes, and that tab opens
            page.locator("[data-setx=back]").first.click()
            splash.wait_for(state="visible", timeout=5000)
            page.locator('#storeSeg [data-store=""]').first.click()
            splash.wait_for(state="detached", timeout=3000)
            self.assertTrue(page.locator("#setView").is_hidden())
            for route in self.held:   # (let go before the browser closes)
                route.abort()
            self.held.clear()
            browser.close()
        self.assertEqual(self.errors, [])

    def test_not_put_up_again_when_the_page_is_drawn_again(self):
        """Once it has gone, the set you're in is drawn again often (a filter, a sort, the library read again): no
        splash comes back over it, even with a picture in view still coming."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = self.page(browser)
            page.goto(self.srv.entry_url())
            page.locator(".slot").first.wait_for()
            page.locator('#storeSeg [data-store="Sets"]').click()
            splash = page.locator("#setSplash .sets-splash")
            splash.wait_for(state="visible", timeout=5000)
            self.release(page)
            splash.wait_for(state="detached", timeout=5000)
            page.evaluate("""() => { window.putUp = 0; new MutationObserver(m => m.forEach(r => r.addedNodes.forEach(n => {
                if (n.classList && n.classList.contains('sets-splash')) window.putUp++; })))
                .observe(document.querySelector('#setSplash'), { childList: true }); }""")
            page.evaluate("""() => { const img = new Image(); img.src = 'https://booth.pximg.net/c/x/coming.jpg';
                img.style.cssText = 'width:20px;height:20px'; document.querySelector('#setView').prepend(img); }""")
            for _ in range(3):
                page.evaluate("render()")
                page.wait_for_timeout(150)
            page.wait_for_timeout(500)
            self.assertEqual(page.evaluate("window.putUp"), 0)
            for route in self.held:
                route.abort()
            self.held.clear()
            browser.close()
        self.assertEqual(self.errors, [])

    def test_never_longer_than_its_limit_when_the_sets_cant_be_read(self):
        """A set opened while Hoard can't read the sets: the splash goes after its limit all the same."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = self.page(browser)
            page.route("**/api/sets", lambda route: route.fulfill(status=500, body="")
                       if route.request.method == "GET" else route.fallback())
            page.goto(self.srv.entry_url().replace("/#", f"/#store=Sets&set={self.made}&"))
            splash = page.locator("#setSplash .sets-splash")
            splash.wait_for(state="visible", timeout=5000)
            splash.wait_for(state="detached", timeout=14000)
            for route in self.held:
                route.abort()
            self.held.clear()
            browser.close()
        self.assertEqual(self.errors, [])

    def test_with_reduce_motion_it_shows_only_when_it_takes_a_moment(self):
        """Hoard's own Reduce motion turns off the .splash style's delay with its fade: Sets opened again, the sets
        read and their pictures there at once, the splash still never shows."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            self.errors = []
            page.on("pageerror", lambda e: self.errors.append(str(e)))
            page.route(lambda url: "pximg" in url or "/setpic" in url or "/api/set-picture" in url or url.endswith((".jpg", ".png")),
                       lambda route: route.fulfill(status=200, content_type="image/png", body=self.PNG))
            page.goto(self.srv.entry_url())
            page.locator(".slot").first.wait_for()
            page.locator('#storeSeg [data-store="Sets"]').click()   # (once, so the sets are read and their pictures in)
            page.locator("[data-setopen]").first.wait_for()
            page.locator("#setSplash .sets-splash").wait_for(state="detached", timeout=8000)
            page.locator('#storeSeg [data-store=""]').first.click()
            page.locator("#setView").wait_for(state="hidden")
            page.evaluate("document.body.classList.add('less-motion')")
            page.evaluate("""() => { window.splashSeen = 0; const look = () => { const s = document.querySelector('#setSplash .sets-splash');
                if (s && getComputedStyle(s).visibility === 'visible' && +getComputedStyle(s).opacity > 0) window.splashSeen++;
                requestAnimationFrame(look); }; requestAnimationFrame(look); }""")
            page.locator('#storeSeg [data-store="Sets"]').click()
            page.locator("[data-setopen]").first.wait_for()
            page.wait_for_timeout(1200)
            self.assertEqual(page.locator("#setSplash .sets-splash").count(), 0)
            self.assertEqual(page.evaluate("window.splashSeen"), 0, "the splash flashed up with the pictures already there")
            browser.close()
        self.assertEqual(self.errors, [])


class Tab(IsolatedTestCase):
    """The Sets tab: sets of any products, downloaded or not, yours or not yet; shared, and added from a share."""

    def setUp(self):
        import threading
        from hoard import config, library, server
        from hoard.marks import MarkStore
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, tmp, True)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        root = tmp / "dl"
        folder = root / "Booth" / "Kitsu" / "Rusk"   # Rusk is downloaded; the hoodie only owned
        folder.mkdir(parents=True)
        (folder / "p.unitypackage").write_bytes(b"x")
        man = downloader.Manifest(root / "Booth")
        rec = man.record("1", "Kitsu", "Rusk")
        rec.update(name="Rusk", creator="Kitsu")
        rec["files"]["f"] = {"path": "p.unitypackage", "size": 1}
        man.save()
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True,
                                                      "ui": {"toured": True}}, lan=False)
        with self.srv.lib.lock:   # (in memory only)
            self.srv.lib.data["items"] = [
                library.item("booth", "1", name="Rusk", creator="Kitsu", url="https://booth.pm/ja/items/1"),
                library.item("booth", "2", name="Hoodie for Rusk", creator="Mochi", url="https://booth.pm/ja/items/2"),
                library.item("booth", "3", name="Secret Thing", creator="Shy", url="https://booth.pm/ja/items/3")]
        MarkStore().set_pin("2468")
        MarkStore().change("hidden", [tag_key("booth", "Secret Thing")], True)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def api(self, path, body=None):
        import urllib.error
        import urllib.request
        from hoard.safety import ACCESS_HEADER
        req = urllib.request.Request(self.srv.entry_url().split("/#")[0] + path, method="POST" if body is not None else "GET",
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json", ACCESS_HEADER: self.srv.key})
        try:
            with urllib.request.urlopen(req) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            return {"status": e.code, **json.loads(e.read() or b"{}")}

    def test_show_product_tags(self):
        """Issue #469: Show product tags, in an open set: each tile with its tags (yours and its creator's; a product
        you don't have, the creator's the set remembers), kept as you leave it; off, the tiles as they were."""
        from playwright.sync_api import sync_playwright
        with self.srv.lib.lock:
            self.srv.lib.data["items"][0]["store_tags"] = ["fox", "avatar"]
        made = self.api("/api/sets", {"action": "import", "code": sets.share_code({"name": "Tagged", "items": [RUSK, "booth:hat"], "products": {
            RUSK: {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1"},
            "booth:hat": {"store": "booth", "name": "Big Hat", "creator": "Mochi", "url": "https://booth.pm/ja/items/9",
                          "store_tags": ["hat", "winter"]}}})[0]})["made"]
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url().replace("/#", f"/#store=Sets&set={made}&"))
            box = page.locator("#setView [data-settags]")
            box.wait_for()
            self.assertEqual(page.locator(".tile-tags").count(), 0, "off to begin with")
            box.check()
            page.locator(".slot .tile-tags").first.wait_for()
            tags = lambda name: page.locator(".slot", has_text=name).locator(".tile-tags span").all_inner_texts()  # noqa: E731
            self.assertEqual(tags("Rusk"), ["fox", "avatar"])
            self.assertEqual(tags("Big Hat"), ["hat", "winter"])
            page.wait_for_timeout(600)   # (kept a moment after, with the pages' other choices)
            page.reload()
            page.locator(".slot .tile-tags").first.wait_for()
            self.assertTrue(page.locator("#setView [data-settags]").is_checked(), "kept")
            page.locator("#setView [data-settags]").uncheck()
            page.wait_for_function("() => !document.querySelector('.tile-tags')")
            browser.close()
        self.assertEqual(errors, [])

    def test_json_file_api_round_trip(self):
        from hoard import server
        made = self.api("/api/sets", {"action": "create", "name": "From file", "items": [RUSK]})["made"]
        shown = []
        with mock.patch.object(server, "reveal", shown.append):
            exported = self.api("/api/sets", {"action": "export-json", "id": made})
            again = self.api("/api/sets", {"action": "export-json", "id": made})
        self.assertTrue(exported["ok"])
        # issue #405: Hoard writes the file itself (its window turns a page's downloads away), shows it, and never
        # writes over one
        from hoard.downloader import edits_root
        where = edits_root(self.srv.cfg, Path(self.srv.cfg["root"])) / "Exported sets"
        self.assertEqual((exported["saved"], again["saved"], exported["where"]), ("From file.json", "From file (2).json", str(where)))
        self.assertEqual(json.loads((where / "From file.json").read_text("utf-8")), exported["file"])
        self.assertEqual(shown, [where / "From file.json", where / "From file (2).json"])
        from_disk = self.api("/api/sets", {"action": "import-json", "file": json.loads((where / "From file (2).json").read_text("utf-8"))})
        self.assertTrue(from_disk["ok"])
        imported = self.api("/api/sets", {"action": "import-json", "file": exported["file"]})
        self.assertTrue(imported["ok"])
        self.assertEqual(imported["imported"], {"name": "From file", "items": 1, "left_out": 0}, "what came in (#470)")
        self.assertNotEqual(imported["made"], made)
        self.assertEqual(self.api("/api/sets", {"action": "import-json", "file": {}})["status"], 400)
        # with every name taken, it's refused, and nothing is written over
        for n in range(3, 1000):
            (where / f"From file ({n}).json").write_text("mine", "utf-8")
        with mock.patch.object(server, "reveal", shown.append):
            full = self.api("/api/sets", {"action": "export-json", "id": made})
        self.assertEqual(full["status"], 400)
        self.assertIn("too many exports", full["error"])
        self.assertEqual((where / "From file (999).json").read_text("utf-8"), "mine")
        # a set named like a Windows device is exported under a name Windows can use
        con = self.api("/api/sets", {"action": "create", "name": "CON", "items": [RUSK]})["made"]
        with mock.patch.object(server, "reveal", shown.append):
            self.assertEqual(self.api("/api/sets", {"action": "export-json", "id": con})["saved"], "_CON.json")

    def test_set_files_dropped_on_the_window(self):
        """Issue #417: a set's or wishlist's JSON file dropped anywhere on Hoard's window comes in as Import JSON...
        brings one, several at once each, and the last is opened. A .json that isn't one, and a saved page, go on to
        what a drop did before: the Library imports saved pages; Downloads says where they go."""
        from playwright.sync_api import sync_playwright
        made = self.api("/api/sets", {"action": "create", "name": "Fox outfit", "items": [RUSK]})["made"]
        with mock.patch("hoard.server.reveal"):
            fox = self.api("/api/sets", {"action": "export-json", "id": made})["file"]
        wish = {"format": "hoard-set", "version": 1, "image": None,
                "set": {"name": "Wanted", "kind": "wishlist", "items": [HOODIE]}}
        drop = """([files, where]) => {
            const dt = new DataTransfer();
            for (const [name, text, type] of files) dt.items.add(new File([text], name, {type}));
            const at = document.querySelector(where);
            for (const kind of ["dragenter", "dragover", "drop"])
                at.dispatchEvent(new DragEvent(kind, {bubbles: true, cancelable: true, dataTransfer: dt}));
        }"""
        imported = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("request", lambda r: imported.append(r.post_data_json) if r.url.endswith("/api/import") else None)
            page.goto(self.srv.entry_url())
            page.locator("#grid .slot").first.wait_for()
            page.evaluate(drop, [[["Fox outfit.json", json.dumps(fox), "application/json"],
                                  ["Wanted.json", json.dumps(wish), "application/json"],
                                  ["settings.json", json.dumps({"format": "lilToon", "version": 1}), "application/json"],
                                  ["Broken.json", json.dumps({"format": "hoard-set", "version": 1, "set": {"name": "B", "items": [42]}}),
                                   "application/json"],
                                  ["Booth.html", "<html><body>not a library</body></html>", "text/html"]], "#grid"])
            # what came in and what was refused, said together in how it went (one never hides the other: #470)
            card = page.locator(".hoard-progress section", has_text="Imported 2 sets and wishlists.")
            card.wait_for()
            self.assertIn("Broken.json: That JSON file contains too many products or invalid product keys.", card.inner_text())
            self.assertIn("warn", card.get_attribute("class"), "with one left out, it stays until it's closed")
            page.wait_for_function("() => document.title === 'Hoard: Sets'")
            names = [s["name"] for s in self.api("/api/sets")["sets"]]
            self.assertEqual(sorted(names), ["Fox outfit", "Fox outfit", "Wanted"], "both came in, as new ones")
            self.assertIn("Wanted", page.locator("main").inner_text(), "the one imported last is open")
            page.locator("#impProblems", has_text="1 file isn't a saved page").wait_for()   # (settings.json, left alone)
            self.assertEqual([f["filename"] for f in imported[0]["files"]], ["Booth.html"], "only the page went to be imported")
            page.click("#impClose")
            # in Downloads: the set comes in; a saved page is left alone, and it says where saved pages go (files of
            # your own, with no saved page among them, are offered to Local: tests/test_dropped.py)
            page.click("nav.apptabs a[href='/downloads']")
            page.wait_for_function("() => document.title === 'Hoard: Downloads'")
            page.evaluate(drop, [[["Fox outfit.json", json.dumps(fox), "application/json"],
                                  ["Booth.html", "<html></html>", "text/html"]], "main"])
            card = page.locator(".hoard-progress section", has_text="Imported Fox outfit.")
            card.wait_for()
            self.assertIn("Saved store pages are imported in the Library", card.inner_text(), "with what came in")
            self.assertEqual(len(self.api("/api/sets")["sets"]), 4)
            self.assertEqual(len(imported), 1, "Downloads imports no pages")
            self.assertEqual(errors, [])
            browser.close()

    def test_how_adding_a_shared_set_is_going(self):
        """Issue #470: adding a shared set shows at once in a card: what it's doing, then how it went (how many came
        in, any left out because they couldn't be read), or why it couldn't be, and the card always ends."""
        from playwright.sync_api import sync_playwright
        mixed = packed({"v": 1, "n": "Mixed bag", "i": [
            ["booth", "1", "Rusk", "Kitsu", "https://booth.pm/ja/items/1", "", 0],
            ["booth", "9", "Tail", "Kitsu", "https://booth.pm/ja/items/9", "", 0],
            ["nowhere", "2", "Mystery", "Who", "https://example.com/2", "", 0], "not a row"]})
        self.assertEqual(sets.from_code(mixed)["left_out"], 2)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.click('#storeSeg [data-store="Sets"]')
            page.locator('#setView [data-setx="import"]').wait_for()
            # the server's answer held back: the card is there before it, saying what it's doing
            held = []
            page.route("**/api/sets", lambda route: held.append(route) if route.request.method == "POST" else route.continue_())
            page.click('#setView [data-setx="import"]')
            page.fill("dialog[open] #askName", mixed)
            page.keyboard.press("Enter")
            card = page.locator(".hoard-progress section").last
            card.locator("progress").wait_for()
            while not held:
                page.wait_for_timeout(50)
            self.assertIn("Reading the set, and adding its products...", card.inner_text())
            held[0].continue_()
            page.unroute("**/api/sets")
            card.filter(has_text="Added the shared set.").wait_for()
            said = card.inner_text()
            self.assertIn("Mixed bag: 2 products.", said)
            self.assertIn("2 products couldn't be read, so they were left out.", said)
            self.assertIn("warn", card.get_attribute("class"))
            self.assertEqual(card.locator("progress").count(), 0, "it ended")
            page.locator("#setView h2", has_text="Mixed bag").wait_for()
            card.locator(".hp-x").click()
            card.wait_for(state="detached")
            # one that can't be added says why, and ends
            page.click('#setView [data-setx="back"]')
            page.click('#setView [data-setx="import"]')
            page.fill("dialog[open] #askName", "H1.not-a-real-code")
            page.keyboard.press("Enter")
            failed = page.locator(".hoard-progress section.error")
            failed.wait_for()
            self.assertIn("That set code is damaged or cut short", failed.inner_text())
            self.assertEqual(failed.get_attribute("role"), "alert")
            self.assertEqual(errors, [])
            browser.close()

    def test_a_picture_follows_its_product_when_one_is_taken_out(self):
        """A wishlist's products that aren't yours had their pictures at /setpic/<set>/<place>. Taking one out moved
        every product after it up a place, so the browser, which keeps those pictures, showed each of them with the
        picture of the one that had been there. The address names the product too, and an old one shows nothing."""
        from hoard import server
        pic = "https://booth.pximg.net/{}.jpg".format
        made = sets.SetStore().put_wishlists([{"store": "booth", "list": "Loved items", "products": [
            {"store": "booth", "name": f"Hat {n}", "url": f"https://booth.pm/en/items/{n}", "thumbnail": pic(n)}
            for n in (1, 2, 3)]}])
        sid = made["sets"][0]["id"]
        self.addCleanup(mock.patch.stopall)
        mock.patch.object(server, "fetch_picture", lambda url, referer=None: (url.encode(), "image/jpeg")).start()

        def pictures():
            return {i["name"]: i["pic"] for i in next(s for s in self.api("/api/sets")["sets"] if s["id"] == sid)["items"]}

        def served(address):
            import urllib.error
            import urllib.request
            try:
                with urllib.request.urlopen(self.srv.entry_url().split("/#")[0] + address + f"&k={self.srv.key}") as r:
                    return r.read().decode()
            except urllib.error.HTTPError as e:
                return e.code
        before = pictures()
        self.assertEqual(len(set(before.values())), 3)
        self.assertEqual(served(before["Hat 2"]), pic(2))
        self.api("/api/sets", {"action": "remove", "id": sid, "items": [tag_key("booth", "Hat 1")]})
        after = pictures()
        self.assertNotEqual(after["Hat 2"], before["Hat 2"], "Hat 2's picture has an address of its own")
        self.assertNotEqual(after["Hat 2"], before["Hat 1"], "never the address Hat 1's picture was kept under")
        self.assertEqual(served(after["Hat 2"]), pic(2))
        self.assertEqual(served(after["Hat 3"]), pic(3))
        self.assertEqual(served(before["Hat 1"]), 404, "Hat 1's old address: Hat 2 is in its place now, not shown for it")

    def test_add_products_by_link(self):
        """A list of your own can hold what you don't own yet: each product's link, read from its public page (Booth's
        item JSON; JSON-LD, or Open Graph tags, on the others), from the store's own site only."""
        from hoard import server
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})
        pages = {
            "https://booth.pm/en/items/4242.json": (json.dumps({"name": "Fox Hoodie", "price": "¥ 1,200", "shop": {"name": "Mochi Works"},
                                                                "images": [{"original": "https://booth.pximg.net/c/fox.jpg"}]}), "application/json"),
            "https://mochi.gumroad.com/l/snowcap": ('<html><head><script type="application/ld+json">{"@type": "Product", "name": "Snow Cap", '
                                                    '"image": "https://public-files.gumroad.com/cap.png", "brand": {"name": "Mochi"}, '
                                                    '"offers": {"price": "12.50", "priceCurrency": "USD"}}</script></head></html>', "text/html"),
            "https://kitsu.itch.io/tail-pack": ('<meta property="og:title" content="Tail Pack &amp; More">'
                                                '<meta content="https://img.itch.zone/tail.png" property="og:image">', "text/html"),
        }
        asked = []

        def read(url, hosts):
            asked.append((url, hosts))
            return pages.get(url)
        with mock.patch.object(server, "read_store_page", read):
            got = self.api("/api/sets", {"action": "add-links", "id": made["made"], "links": [
                "https://booth.pm/ja/items/4242", "https://mochi.gumroad.com/l/snowcap", "https://kitsu.itch.io/tail-pack",
                "https://example.com/items/1", "https://booth.pm/en/items/999"]})
        self.assertEqual([x.get("added") for x in got["links"]], ["Fox Hoodie", "Snow Cap", "Tail Pack & More", None, None])
        self.assertIn("not a product's page", got["links"][3]["error"])
        self.assertIn("Booth didn't show that item", got["links"][4]["error"])
        self.assertEqual(asked[0], ("https://booth.pm/en/items/4242.json", ("booth.pm",)), "from the store's own site only")
        self.assertEqual(asked[1][1], ("mochi.gumroad.com", "gumroad.com"))
        wish = next(s for s in self.api("/api/sets")["sets"] if s["id"] == made["made"])
        items = {i["name"]: i for i in wish["items"]}
        self.assertEqual((items["Fox Hoodie"]["price"]["amount"], items["Fox Hoodie"]["price"]["currency"]), (1200, "JPY"))
        self.assertEqual((items["Fox Hoodie"]["creator"], items["Fox Hoodie"]["url"]), ("Mochi Works", "https://booth.pm/ja/items/4242"), "(a link naming its language keeps it)")
        self.assertEqual((items["Snow Cap"]["price"]["amount"], items["Snow Cap"]["creator"]), (12.5, "Mochi"))
        self.assertEqual(items["Tail Pack & More"]["creator"], "kitsu")
        self.assertTrue(all(i["pic"] for i in items.values()), "each with its picture, from its store's own image host")
        # a set is made from your library: it isn't added to by link (issue #208)
        own = self.api("/api/sets", {"action": "create", "name": "Mine", "items": [RUSK]})["made"]
        refused = self.api("/api/sets", {"action": "add-links", "id": own, "links": ["https://booth.pm/en/items/4242"]})
        self.assertIn("added by link to wishlists", refused.get("error", ""))

    def test_hidden_products_stay_out_while_locked(self):
        secret = tag_key("booth", "Secret Thing")
        made = sets.SetStore().change({"action": "create", "name": "s", "items": [RUSK, secret]})["made"]
        view = self.api("/api/sets")
        self.assertEqual([i["key"] for i in view["sets"][0]["items"]], [RUSK])
        self.assertTrue(view["hidden_left_out"])
        self.assertNotIn("Secret", json.dumps(view))
        shared = self.api("/api/sets", {"action": "share", "id": made})
        self.assertEqual((shared["count"], shared["left_out"]), (1, 1))
        self.assertNotIn("link", shared, "a set is shared only by a short link (issue #162): its code is for locking")
        self.assertNotIn("Secret", json.dumps(sets.from_code(shared["code"])), "never in a code, locked or not")
        self.assertNotIn(secret, self.api("/api/library")["sets"][0]["items"])
        self.assertEqual(self.api("/api/sets", {"action": "add", "id": made, "items": [secret]}).get("ok"), True)
        self.assertEqual(sets.SetStore().load()["sets"][0]["items"], [RUSK, secret], "nor taken out, while locked")

    def test_a_photo_from_its_page(self):
        made = self.api("/api/sets", {"action": "create", "name": "Rusk", "items": [RUSK]})["made"]
        page = '<meta property="og:image" content="https://i.imgur.com/fOJAk3L.jpeg?fb">'
        from hoard import server
        with mock.patch.object(server, "read_photo_page", lambda url: page if url == "https://imgur.com/fOJAk3L" else None):
            self.assertEqual(self.api("/api/sets", {"action": "photos", "id": made, "photos": ["https://imgur.com/fOJAk3L"]}).get("ok"), True)
            self.assertEqual(sets.SetStore().load()["sets"][0]["photos"], ["https://i.imgur.com/fOJAk3L.jpeg"], "its picture")
            bad = self.api("/api/sets", {"action": "photos", "id": made, "photos": ["https://i.imgur.com/fOJAk3L.jpeg",
                                                                                   "https://gyazo.com/nothing"]})
        self.assertEqual(bad["status"], 400)
        self.assertIn("couldn't find a picture", bad["error"])
        self.assertEqual(sets.SetStore().load()["sets"][0]["photos"], ["https://i.imgur.com/fOJAk3L.jpeg"], "unchanged")

    def mix_library(self):
        """Mix and match's products: two avatars, three clothes, hair and an accessory, by type, and four tagged
        "rusk" (Rusk and what's for it). Returns each one's key, by name."""
        from hoard import library
        names = {"4": "Rusk Cap", "5": "Rusk Cap and Tee", "6": "Plain Tee", "7": "Other Avatar", "8": "Fluffy Hair"}
        with self.srv.lib.lock:
            self.srv.lib.data["items"] += [library.item("booth", k, name=n, creator="Mochi", url=f"https://booth.pm/ja/items/{k}")
                                           for k, n in names.items()]
        key = {n: tag_key("Booth", n) for n in ["Rusk", "Hoodie for Rusk", *names.values()]}
        for kind, these in (("avatar", ["Rusk", "Other Avatar"]), ("clothing", ["Hoodie for Rusk", "Rusk Cap and Tee", "Plain Tee"]),
                            ("accessory", ["Rusk Cap"]), ("hair", ["Fluffy Hair"])):
            self.assertEqual(self.api("/api/tags", {"action": "set-type", "keys": [key[n] for n in these], "type": kind}).get("ok"), True)
        rusk = [key[n] for n in ("Rusk", "Hoodie for Rusk", "Rusk Cap", "Rusk Cap and Tee")]
        self.assertEqual(self.api("/api/tags", {"action": "assign", "keys": rusk, "add": ["rusk"]}).get("ok"), True)
        return key

    def test_mix_and_match(self):
        """Issues #156, #440: by each product's type, an avatar, then a pick of clothing, hair and an accessory; only
        what shares a tag with the avatar when asked (all of a kind, when none of it does); a kept pick stays, and the
        picks make a set."""
        from playwright.sync_api import sync_playwright
        key = self.mix_library()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.locator("#grid .slot").first.wait_for()
            rules = page.evaluate("""() => {   // the rules, with the dice fixed
                const pools = HoardUI.mix.pools(T.all().filter(a => a.tag_key)), named = n => T.all().find(a => a.name === n);
                const names = r => r.picks.map(p => [p.slot, p.item.name]);
                const fit = HoardUI.mix.roll(pools, { picks: [{ slot: 'avatar', item: named('Rusk') }], held: ['avatar'] }, () => 0.99);
                const kept = HoardUI.mix.roll(pools, { picks: fit.picks, held: ['avatar', 'clothing'] }, () => 0);
                const loose = HoardUI.mix.roll(pools, { picks: fit.picks, held: ['avatar'], fit: false }, () => 0.99);
                return { avatars: pools.avatars.map(a => a.name).sort(), slots: pools.slots.map(s => s.type),
                         fit: names(fit), unfit: fit.unfit, kept: names(kept), loose: names(loose), none: HoardUI.mix.pools([]) };
            }""")
            self.assertEqual(rules["avatars"], ["Other Avatar", "Rusk"], "by type: what's tagged avatar says nothing")
            self.assertEqual(rules["slots"], ["clothing", "hair", "accessory"])
            fit = dict(rules["fit"])
            self.assertEqual(list(fit), ["avatar", "clothing", "hair", "accessory"])
            self.assertIn(fit["clothing"], ("Hoodie for Rusk", "Rusk Cap and Tee"), "only clothes that share a tag with Rusk")
            self.assertEqual((fit["accessory"], fit["hair"], rules["unfit"]), ("Rusk Cap", "Fluffy Hair", ["hair"]),
                             "no hair shares one: from all of it, and said")
            self.assertEqual(dict(rules["kept"])["clothing"], fit["clothing"], "a kept pick stays")
            self.assertEqual(dict(rules["loose"])["clothing"], "Plain Tee", "from all of them")
            self.assertEqual(rules["none"], {"avatars": [], "slots": []})
            # on the page: the Sets tab's Mix and match, a pick kept, the rest picked again, a set made of them
            page.click('#storeSeg [data-store="Sets"]')
            page.locator("[data-setx=mix]").click()
            dlg = page.locator("dialog.mixdlg[open]")
            dlg.wait_for()
            self.assertEqual(dlg.locator(".mixlist small").all_inner_texts(), ["Avatar", "Clothing", "Hair", "Accessory"])
            avatar = dlg.locator(".mixlist .mixtext b").first.inner_text()
            self.assertIn(avatar, ("Rusk", "Other Avatar"))
            dlg.locator('[data-mixhold="avatar"]').check()
            for _ in range(4):
                dlg.locator("[data-mix=again]").click()
                self.assertEqual(dlg.locator(".mixlist .mixtext b").first.inner_text(), avatar, "the kept avatar stays")
            dlg.locator("#mixFit").uncheck()
            self.assertEqual(dlg.locator(".hint").count(), 0, "everything to pick from")
            chosen = dlg.locator(".mixlist .mixtext b").all_inner_texts()
            self.assertEqual(len(set(chosen)), 4, "four different products")
            dlg.locator("button[value=yes]").click()
            page.fill("dialog[open] #askName", "Mixed")
            page.keyboard.press("Enter")
            page.get_by_text("Created the set Mixed with 4 products in it.").wait_for()
            self.assertEqual(errors, [])
            browser.close()
        [s] = sets.SetStore().load()["sets"]
        self.assertEqual((s["name"], sorted(s["items"])), ("Mixed", sorted(key[n] for n in chosen)))

    def test_the_slot_machine_fits_the_window(self):
        """Beta testers: the slot machine was too small on a large screen, and OpenDyslexic cut its names short. Its
        pop-up takes the room a large window has and its reels grow with it (never taller than the window lets them,
        and as before in a small one); in OpenDyslexic a name gets three lines. Screenshots: HOARD_SHOTS=folder."""
        import os
        from playwright.sync_api import sync_playwright
        self.mix_library()
        shots = os.environ.get("HOARD_SHOTS")
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            sizes = {}
            for width, height, font in ((2560, 1440, ""), (1920, 1080, ""), (1024, 700, ""), (1920, 1080, "dyslexic")):
                with self.subTest(width=width, font=font):
                    page = browser.new_page(viewport={"width": width, "height": height})
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(self.srv.entry_url())
                    page.wait_for_function("() => localStorage.getItem('hoard-key')")
                    page.locator("#grid .slot").first.wait_for()
                    if font:
                        page.evaluate("f => document.documentElement.dataset.font = f", font)
                    page.click('#storeSeg [data-store="Sets"]')
                    page.locator("[data-setx=mix]").click()
                    dlg = page.locator("dialog.mixdlg[open]")
                    dlg.wait_for()
                    list_width = dlg.bounding_box()["width"]
                    dlg.locator('[data-mixmode="slots"]').click()
                    dlg.locator("[data-slotstate]").wait_for()
                    box, cell = dlg.bounding_box(), dlg.locator(".sm-cell").first.bounding_box()
                    plate = float(page.evaluate("() => getComputedStyle(document.querySelector('.sm-plate')).fontSize").rstrip("px"))
                    sizes[(width, font)] = (box["width"], cell["height"], plate)
                    self.assertLessEqual(box["width"], width - 32, "it fits the window")
                    self.assertLessEqual(box["height"], height - 32 + 1)
                    self.assertGreaterEqual(cell["height"], 78 - .5, "never smaller than it was")
                    if font:
                        clamp = page.evaluate("() => getComputedStyle(document.querySelector('.sm-plate b')).webkitLineClamp")
                        self.assertEqual(clamp, "3", "three lines for a name in OpenDyslexic")
                    else:
                        self.assertGreater(box["width"], list_width, "wider than the list's pop-up") if width > 1100 else None
                    if shots:
                        page.screenshot(path=f"{shots}/slots-{width}x{height}{'-' + font if font else ''}.png")
                    self.assertEqual(errors, [])
                    page.close()
            browser.close()
        self.assertGreater(sizes[(2560, "")][1], sizes[(1024, "")][1] + 40, "the reels grow with a large window")
        self.assertGreater(sizes[(2560, "")][2], 12, "and the names under them (12 px where the reels are smallest)")
        self.assertGreater(sizes[(1920, "")][0], 1000, "the pop-up takes the room")
        self.assertLess(sizes[(1024, "")][0], 1000)

    def test_mix_and_match_slot_machine(self):
        """Mix and match's slot machine: a reel for each kind, spun by the lever, Spin or Pick again, that lands on what's
        picked (the plates and Make a set of them agree); Hold (or keys 1 to 4) keeps a reel still; the lights and the
        words say what it won; its sounds play, and not once muted; with less motion the reels don't run; and it's
        remembered as the way to show the picks."""
        from playwright.sync_api import sync_playwright
        key = self.mix_library()
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.locator("#grid .slot").first.wait_for()
            rules = page.evaluate("""() => {   // the prizes and the strips, with the dice fixed
                const m = HoardUI.mix, one = (creator, tags = []) => ({ name: creator, creator, tags, tag_key: Math.random() });
                const picks = list => list.map((item, n) => ({ slot: ['avatar', 'clothing', 'hair', 'accessory'][n], item }));
                const rusk = one('A', ['rusk']);
                const prizes = {
                  jackpot: m.prize(picks([one('A'), one('A'), one('A'), one('A')])),
                  three: m.prize(picks([one('A'), one('B'), one('A'), one('A')])),
                  pair: m.prize(picks([one('A'), one('B'), one('C'), one('A')])),
                  none: m.prize(picks([one('A'), one('B'), one('C'), one('D')])),
                  fitOn: m.prize(picks([rusk, one('B', ['rusk']), one('C', ['rusk'])])),
                  fitOff: m.prize(picks([rusk, one('B', ['rusk']), one('C', ['rusk'])]), { fit: false }),
                  alone: m.prize(picks([one('A')])),
                };
                const pool = ['a', 'b', 'c'], cycle = (() => { let n = 0; return () => (n++ % 3) / 3; })();
                const s = m.strip(pool, 'a', 'c', 12, cycle), lone = m.strip(['a'], 'a', null, 5);
                return { prizes, strip: s, lone, nextTo: s.some((x, i) => i && x === s[i - 1]) };
            }""")
            p = rules["prizes"]
            self.assertEqual((p["jackpot"]["kind"], p["jackpot"]["creator"]), ("jackpot", "A"))
            self.assertEqual((p["three"]["kind"], p["three"]["count"]), ("three", 3))
            self.assertEqual((p["pair"]["kind"], p["pair"]["creator"]), ("pair", "A"))
            self.assertEqual(p["none"]["kind"], "")
            self.assertEqual(p["fitOn"]["kind"], "", "sharing a tag is no prize when only those are picked")
            self.assertEqual(p["fitOff"]["kind"], "fit", "but lucky when they're picked from everything")
            self.assertEqual(p["alone"]["kind"], "")
            self.assertEqual((len(rules["strip"]), rules["strip"][0], rules["strip"][-1]), (12, "a", "c"))
            self.assertFalse(rules["nextTo"], "no product next to itself on a reel")
            self.assertEqual(rules["lone"], ["a", "a", "a", "a", None], "one product in a pool: it, then nothing to land on")

            page.click('#storeSeg [data-store="Sets"]')
            page.locator("[data-setx=mix]").click()
            dlg = page.locator("dialog.mixdlg[open]")
            dlg.wait_for()
            self.assertEqual(dlg.locator('[data-mixmode="list"]').get_attribute("aria-pressed"), "true", "a list to begin with")
            dlg.locator('[data-mixmode="slots"]').click()
            cab = dlg.locator("[data-slotstate]")
            cab.wait_for()
            self.assertEqual(dlg.locator(".mixlist").count(), 0)
            self.assertEqual(cab.locator(".sm-plate small").all_inner_texts(), ["Avatar", "Clothing", "Hair", "Accessory"])
            self.assertEqual(cab.locator(".sm-window").count(), 4)
            self.assertEqual(cab.locator("[data-slotsay]").inner_text(), "Pull the lever, or press Spin.")
            plates = lambda: cab.locator(".sm-plate b").all_inner_texts()
            idle = lambda: page.wait_for_function("() => document.querySelector('[data-slotstate]').dataset.slotstate === 'idle'", timeout=10000)

            # Spin: the reels run (a strip of products past the line), stop one after another, and land on the picks
            page.evaluate("() => { HoardUI.mix.heard.length = 0; }")
            cab.locator("[data-slotspin]").click()
            self.assertEqual(cab.get_attribute("data-slotstate"), "spinning")
            self.assertTrue(cab.locator("[data-slotspin]").is_disabled(), "one spin at a time")
            self.assertGreater(cab.locator(".sm-window").first.locator(".sm-cell").count(), 10, "a strip to run past")
            idle()
            self.assertEqual(cab.locator(".sm-window").first.locator(".sm-cell").count(), 3, "back to what's above, on and below the line")
            said = cab.locator("[data-slotsay]").inner_text()
            prize = cab.get_attribute("data-prize")
            self.assertIn(prize, ("", "pair", "three", "jackpot", "fit"))
            if prize:
                self.assertRegex(said, r"^(A pair by|Three by|Jackpot! Everything is by) .+[.!]$")
            else:
                self.assertEqual(said, "Here's your outfit.")
            self.assertEqual(cab.locator(".sm-count").inner_text(), f"Spins: 1 · Wins: {1 if prize else 0}")
            heard = page.evaluate("() => [...HoardUI.mix.heard]")
            self.assertEqual(heard[0], "lever")
            self.assertEqual(heard.count("stop"), 4, "a clunk as each reel stops")
            self.assertEqual(heard[-1], "win:" + (prize or "none"))
            self.assertIn(plates()[0], cab.locator(".sm-sr").inner_text(), "what it landed on is said")

            # Hold: by its button, or key 1 for the first reel; a held reel stays where it is
            cab.locator("[data-slotspin]").focus()
            page.keyboard.press("1")
            self.assertEqual(cab.locator('[data-slothold="avatar"]').get_attribute("aria-pressed"), "true")
            avatar = plates()[0]
            for _ in range(2):
                cab.locator("[data-slotspin]").click()
                idle()
                self.assertEqual(plates()[0], avatar, "the held avatar stays")
            # Pick again (the window's button) spins it too
            dlg.locator("[data-mix=again]").click()
            self.assertEqual(cab.get_attribute("data-slotstate"), "spinning")
            idle()

            # Muted: nothing plays, and it's remembered
            cab.locator("[data-slotsound]").click()
            self.assertEqual(cab.locator("[data-slotsound]").get_attribute("aria-pressed"), "true")
            page.evaluate("() => { HoardUI.mix.heard.length = 0; }")
            cab.locator("[data-slotspin]").click()
            idle()
            self.assertEqual(page.evaluate("() => [HoardUI.mix.heard.length, localStorage.getItem('hoard-mix-sound')]"), [0, "off"])
            cab.locator("[data-slotsound]").click()

            # Less motion: the reels show where they landed, without running
            page.emulate_media(reduced_motion="reduce")
            cab.locator('[data-slothold="avatar"]').click()
            self.assertEqual(cab.locator('[data-slothold="avatar"]').get_attribute("aria-pressed"), "false")
            cab.locator("[data-slotspin]").click()
            self.assertEqual(cab.locator(".sm-window").first.locator(".sm-cell").count(), 3, "no strip to run")
            idle()
            page.emulate_media(reduced_motion="no-preference")

            # opened again, it's the slot machine; what it shows makes the set
            dlg.locator("button[value=no]").click()
            page.locator("dialog.mixdlg[open]").wait_for(state="detached")
            page.locator("[data-setx=mix]").click()
            cab = page.locator("dialog.mixdlg[open] [data-slotstate]")
            cab.wait_for()
            chosen = plates()
            self.assertEqual(len(set(chosen)), 4)
            page.locator("dialog.mixdlg[open] button[value=yes]").click()
            page.fill("dialog[open] #askName", "Spun")
            page.keyboard.press("Enter")
            page.get_by_text("Created the set Spun with 4 products in it.").wait_for()
            self.assertEqual(errors, [])
            browser.close()
        spun = next(s for s in sets.SetStore().load()["sets"] if s["name"] == "Spun")
        self.assertEqual(sorted(spun["items"]), sorted(key[n] for n in chosen))

    def test_tag_kinds_from_before_become_types(self):
        """Issue #440: the first time the Library's read, each kind your tags had becomes the type of the products
        that have them (by hand or by a tag's word), where you hadn't set one; the kinds are gone from the tag manager."""
        from hoard import storage, tags as tagmod
        rusk, hoodie = tag_key("Booth", "Rusk"), tag_key("Booth", "Hoodie for Rusk")
        storage.write_document(tagmod.tags_file(), json.dumps({"version": 1, "items": {rusk: ["bases"]}, "types": {},
            "tags": {"bases": {"match": None, "type": "avatar"}, "tops": {"match": "hoodie", "type": "clothing"}}}))
        listed = {i["name"]: (i["type"], i["type_from"]) for i in self.api("/api/library")["items"]}
        self.assertEqual((listed["Rusk"], listed["Hoodie for Rusk"]), (("avatar", "yours"), ("clothing", "yours")))
        data = tagmod.TagStore().load()
        self.assertEqual(data["types"], {rusk: "avatar", hoodie: "clothing"})
        self.assertEqual(data["tags"], {"bases": {"match": None}, "tops": {"match": "hoodie"}})
        self.assertNotIn("type", self.api("/api/assets")["tagset"]["tags"][0])

    def test_make_share_and_add_a_set(self):
        from playwright.sync_api import sync_playwright
        code = sets.share_code({"name": "Fox outfit", "items": ["jinxxy:foxears", RUSK], "products": {
            "jinxxy:foxears": {"store": "jinxxy", "name": "Fox Ears", "creator": "Tails", "url": "https://jinxxy.com/tails/foxears"},
            RUSK: {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1"}}})[0]
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.locator("#grid .slot").first.wait_for()
            # in the Library: one downloaded and one not, made a set of, from the right-click menu; Enter names it
            page.locator('#grid .slot[aria-label^="Rusk"]').click(modifiers=["Control"])
            page.locator('#grid .slot[aria-label^="Hoodie for Rusk"]').click(modifiers=["Control"])
            page.locator('#grid .slot[aria-label^="Rusk"]').click(button="right")
            page.get_by_role("menuitem", name="New set from these...").click()
            page.fill("dialog[open] #askName", "Rusk, winter")
            page.keyboard.press("Enter")
            page.get_by_text("Created the set Rusk, winter with 2 products in it.").wait_for()
            page.keyboard.press("Escape")
            # the Sets tab, beside the stores: each set a big tile; opened, a folder of its products
            page.click('#storeSeg [data-store="Sets"]')
            tile = page.locator("#setView .settile", has_text="Rusk, winter")
            self.assertIn("2 products, 1 downloaded, 1 to download", tile.inner_text())
            self.assertEqual(page.locator("#grid .slot").count(), 0, "every set's tile, and nothing else")
            tile.click()
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 2")   # both are yours
            self.assertIn("store=Sets&set=", page.url)
            self.assertEqual(page.locator("#setMore .slot").count(), 0)
            # shared: only by a short link (issue #162), made when it's asked for (tests/test_shortlinks.py), and
            # never the long link that holds the set itself
            page.click('#setView [data-setx="share"]')
            dialog = page.locator("dialog.share")
            dialog.get_by_role("button", name="Make a short link").wait_for()
            self.assertEqual(dialog.locator("input").count(), 0)
            self.assertNotIn("H1.", dialog.inner_html())
            self.assertIn("14 days", dialog.inner_text())
            page.locator("dialog.share button", has_text="Close").click()
            # its own picture, on its tile and in its folder
            with page.expect_file_chooser() as chosen:
                page.click('#setView [data-setx="picture"]')
            chosen.value.set_files(files=[{"name": "fox.png", "mimeType": "image/png", "buffer": PNG_4x3}])
            page.get_by_text("Its tile shows that picture now.").wait_for()
            cover = page.locator("#setView .sethead .art img")
            self.assertRegex(cover.get_attribute("src"), r"^/setcover/[0-9a-f]+/[0-9a-f]{8}\.(png|jpg)\?k=")
            page.wait_for_function("() => document.querySelector('#setView .sethead .art img').naturalWidth === 40")
            # added from someone else's: it opens, and what isn't yours says where to buy it
            page.click('#setView [data-setx="back"]')
            page.click('#setView [data-setx="import"]')
            page.fill("dialog[open] #askName", sets.share_link(code))
            page.keyboard.press("Enter")
            page.get_by_text("Added the shared set.").wait_for()
            page.locator("#setView h2", has_text="Fox outfit").wait_for()
            self.assertIn("1 to buy", page.locator("#setView .sethead").inner_text())
            ears = page.locator("#setMore .slot", has_text="Fox Ears")
            self.assertIn("Not yours yet", page.locator("#setMore").inner_text())
            self.assertEqual(ears.locator("a").get_attribute("href"), "https://jinxxy.com/tails/foxears")
            self.assertIn("Buy on Jinxxy", ears.inner_text())
            # issue #272: one main button (Share), the rest quieter, together
            head = page.locator("#setView .sethead")
            self.assertEqual(head.locator(".set-main button").all_inner_texts(), ["Share...", "Add products..."])
            self.assertEqual(head.locator(".set-quiet button").all_inner_texts()[-2:], ["Rename", "Delete"])
            # a note and a photo, kept with the set and shared with it: a card of their own, folded away while
            # there's nothing in them (issue #272)
            extra = page.locator("#setView details.setextra")
            self.assertIsNone(extra.get_attribute("open"), "nothing in it yet: folded away")
            self.assertIn("none yet", extra.locator("summary").inner_text())
            extra.locator("summary").click()
            page.fill("#setView [data-setnote]", "Cozy fox look")
            page.click('#setView [data-setx="save"]')
            page.get_by_text("Saved the note and photos.").wait_for()
            self.assertNotIn("none yet", extra.locator("summary").inner_text())
            # saved: shown as it's shared, and changed only after Edit (issue #256)
            self.assertEqual(page.locator("#setView [data-setnote]").count(), 0)
            self.assertEqual(page.locator("#setView .setnote-full").inner_text(), "Cozy fox look")
            page.click('#setView [data-setx="edit"]')
            page.fill("#setView [data-setnote]", "Changed my mind")
            page.click('#setView [data-setx="cancel"]')
            self.assertEqual(page.locator("#setView .setnote-full").inner_text(), "Cozy fox look", "Cancel keeps it")
            page.click('#setView [data-setx="edit"]')
            page.click('#setView [data-setx="photo"]')
            page.fill("dialog[open] #askName", "https://evil.example/a.png")
            page.keyboard.press("Enter")
            page.locator("#setView .setphotos li").wait_for()
            self.assertEqual(page.evaluate("SETS.sets.find(s => s.name === 'Fox outfit').photos"), [], "not sent until Save")
            page.click('#setView [data-setx="save"]')
            page.get_by_text("isn't a link to a picture on a photo site").wait_for()
            self.assertEqual(page.locator("#setView [data-setnote]").count(), 1, "still open, to fix it")
            page.click('#setView [data-setx="unphoto"]')
            page.click('#setView [data-setx="cancel"]')
            # in Downloads, the same set: what's downloaded as its tiles, the rest after them
            page.click("nav.apptabs a[href='/downloads']")
            page.click('#storeSeg [data-store="Sets"]')
            page.locator("#setView .settile", has_text="Rusk, winter").click()
            page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 1")
            hoodie = page.locator("#setMore .slot", has_text="Hoodie for Rusk")
            self.assertIn("In your library, not downloaded", page.locator("#setMore").inner_text())
            hoodie.locator("a").click()   # to it in the Library
            page.wait_for_url("**/#store=Sets&set=*&open=booth%3A2")
            try:
                page.locator("#detail.open", has_text="Hoodie for Rusk").wait_for()
            except Exception:   # (seen once, on Windows only: what the Library had, to say why)
                had = page.evaluate("() => typeof DATA === 'undefined' ? null : [DATA.error, openKey, DATA.items.length]")
                self.fail(f"the Library had {had}; the pages' errors: {errors}")
            # sets are chosen and right-clicked as products are: Select, Ctrl, and what can be done to them
            page.click('#storeSeg [data-store="Sets"]')
            page.locator("#setView .settile", has_text="Rusk, winter").click(button="right")
            self.assertEqual(page.locator(".selmenu [role=menuitem]").all_inner_texts(),
                             ["Open", "Share...", "Download the 1 not yet downloaded", "New project with this set...", "Choose a picture...", "Rename", "Delete"])
            page.keyboard.press("Escape")
            page.locator("#setView .settile", has_text="Fox outfit").click(modifiers=["Control"])
            self.assertEqual(page.locator("#bulkCount").inner_text(), "2 selected")
            self.assertEqual(page.locator("#grid .slot").count(), 0, "still every set's tile: none opened")
            page.click("#bulkActs [data-group='Sets']")
            page.get_by_role("menuitem", name="Delete these sets").click()
            page.click("#askDialog[open] button[value=yes]")
            page.locator("#setView .settile").first.wait_for(state="detached")
            self.assertEqual(errors, [])
            browser.close()
        self.assertEqual(sets.SetStore().load()["sets"], [], "both deleted, from the menu")

    def test_prices_and_tags_shared(self):
        """Issues #468 and #469: a shared set carries each product's price when it was shared and its creator's own tags
        (never yours, at most 8, each once); the set viewer shows the price as that, Free for a free one and nothing for
        one without, and the tags only when Show product tags is on (and the box only when there are any). A code
        from before them reads as it did."""
        from playwright.sync_api import sync_playwright
        from hoard.tags import TagStore
        TagStore().change({"action": "assign", "keys": [RUSK], "add": ["my-private-tag"]})   # (yours: never shared)
        site = Path(__file__).resolve().parent.parent / "site"
        code = sets.share_code({"name": "Wants", "items": [RUSK, "booth:hat", "gumroad:tail"], "products": {
            RUSK: {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1",
                   "price": {"text": "¥2,500", "amount": 2500, "currency": "JPY"},
                   "store_tags": ["avatar", "fox", "avatar", *[f"tag{n}" for n in range(12)]]},
            "booth:hat": {"store": "booth", "name": "Hat", "price": {"text": "Free", "amount": 0, "currency": ""}},
            "gumroad:tail": {"store": "gumroad", "name": "Tail", "creator": "Fox", "url": "https://fox.gumroad.com/l/tail"}}})[0]
        got = sets.from_code(code)["products"]
        self.assertEqual(got[RUSK]["store_tags"], ["avatar", "fox", "tag0", "tag1", "tag2", "tag3", "tag4", "tag5"])
        self.assertEqual((got[RUSK]["price"]["amount"], got["booth:hat"]["price"]["amount"]), (2500.0, 0.0))
        self.assertNotIn("price", got["gumroad:tail"])
        self.assertNotIn("my-private-tag", json.dumps(got))
        old = sets.share_code({"name": "Old", "items": ["booth:hat"], "products": {"booth:hat": {"store": "booth", "name": "Hat"}}})[0]

        def serve(route):
            """The website, served from site/; no picture is asked for here."""
            url = route.request.url
            name = url.split("hoard.furryup.link/", 1)[-1].split("#")[0].split("?")[0]
            kind = {"html": "text/html", "js": "text/javascript", "css": "text/css"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
            return route.fulfill(path=str(site / name), content_type=kind) if (site / name).is_file() else route.fulfill(status=404)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.route("**/*", serve)
            page.goto(sets.share_link(code))
            page.locator("#setView").wait_for()
            self.assertEqual(page.locator(".sv-item .sv-price").all_inner_texts(), ["¥2,500 when shared", "Free when shared"])
            self.assertIn("when the set was shared", page.locator(".sv-item .sv-price").first.get_attribute("title"))
            box = page.locator("#setTagsShow")
            self.assertTrue(box.is_visible())
            self.assertFalse(page.locator(".sv-tags").first.is_visible(), "a compact list to begin with")
            box.check()
            self.assertEqual(page.locator(".sv-tags").first.locator("li").all_inner_texts()[:2], ["avatar", "fox"])
            self.assertEqual(page.locator(".sv-tags").count(), 1, "only a product with tags has them")
            page.goto("https://hoard.furryup.link/blank.html")
            page.goto(sets.share_link(old))
            page.locator("#setView").wait_for()
            self.assertTrue(page.locator(".sv-tagsshow").is_hidden(), "no tags in the set: no box")
            self.assertEqual(page.locator(".sv-price").count(), 0, "an older link: no prices")
            browser.close()

    def test_the_viewer(self):
        """The set viewer (site/set.html), with its pictures served here: no network, no Hoard."""
        from playwright.sync_api import sync_playwright
        site = Path(__file__).resolve().parent.parent / "site"
        png = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                            "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")
        code = sets.share_code({"name": "Rusk, winter", "note": "Snowy worlds", "photos": ["https://i.imgur.com/a.png"],
                                "items": [RUSK, "booth:x"], "products": {
            RUSK: {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1", "thumbnail": BOOTH_PIC},
            "booth:x": {"store": "booth", "name": "<b>x</b>", "creator": "Mochi"}}})[0]
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            asked = []

            def serve(route):
                url = route.request.url
                asked.append(url)
                if url.startswith("https://hoard.furryup.link/"):
                    name = url.split("hoard.furryup.link/", 1)[1].split("#")[0].split("?")[0]
                    kind = {"html": "text/html", "js": "text/javascript", "css": "text/css"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
                    return route.fulfill(path=str(site / name), content_type=kind) if (site / name).is_file() else route.fulfill(status=404)
                return route.fulfill(body=png, content_type="image/png")
            page.route("**/*", serve)
            page.goto(sets.share_link(code))
            page.locator("#setView").wait_for()
            self.assertEqual(page.locator("#setName").inner_text(), "Rusk, winter")
            self.assertEqual(page.locator(".sv-text b").all_inner_texts(), ["Rusk", "<b>x</b>"], "names as text")
            self.assertEqual(page.locator(".sv-item .ph:not(.under) b").all_inner_texts(), ["BX"], "no picture: its initials, as Hoard's tiles")
            self.assertEqual(page.locator(".sv-item .ph.under b").all_inner_texts(), ["R"], "a picture: its initial under it while it loads")
            self.assertEqual(page.locator(".sv-item .notch.booth").count(), 2, "and each its store's spine")
            self.assertEqual(page.locator(".sv-item a").get_attribute("href"), "https://booth.pm/ja/items/1")
            self.assertIn("Snowy worlds", page.locator("#setNote").inner_text())
            page.wait_for_function("() => [...document.querySelectorAll('.sv-item img, #setPhotos img')].every(i => i.complete && i.naturalWidth)")
            page.wait_for_function("() => !document.querySelector('img.coming')", timeout=5000)   # (each shown once it's whole)
            pictures = sorted(u for u in asked if not u.startswith("https://hoard.furryup.link/"))
            self.assertEqual(pictures, sorted([BOOTH_PIC, "https://i.imgur.com/a.png"]), "only the store's and the photo site's")
            self.assertFalse(any("#" in u or "H1." in u for u in asked), "the set never leaves the page")
            page.goto("https://hoard.furryup.link/set.html#H1.broken")   # (a new code: the viewer reads it again)
            page.locator("#setProblem").wait_for()
            self.assertIn("damaged", page.locator("#setProblemWhy").inner_text())
            browser.close()

    def test_the_viewer_shows_no_picture_half_loaded(self):
        """A slow connection: each picture on a shared set or wishlist stays hidden until it has loaded whole, with its
        tile's letters and a throbber showing meanwhile (site-ui/Picture.svelte), so nobody sees half of one."""
        from playwright.sync_api import sync_playwright
        site = Path(__file__).resolve().parent.parent / "site"
        png = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                            "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")
        code = sets.share_code({"name": "Slow", "photos": ["https://i.imgur.com/a.png"], "items": [RUSK], "products": {
            RUSK: {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1", "thumbnail": BOOTH_PIC}}})[0]
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            held = []

            def serve(route):
                """The site's own files at once; every picture held back (held) until let go."""
                url = route.request.url
                if url.startswith("https://hoard.furryup.link/"):
                    name = url.split("hoard.furryup.link/", 1)[1].split("#")[0].split("?")[0]
                    kind = {"html": "text/html", "js": "text/javascript", "css": "text/css"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
                    return route.fulfill(path=str(site / name), content_type=kind) if (site / name).is_file() else route.fulfill(status=404)
                held.append(route)
            page.route("**/*", serve)
            page.goto(sets.share_link(code))
            page.locator("#setView").wait_for()
            page.wait_for_function("() => document.querySelectorAll('img.coming').length === 2")
            tile = page.locator(".sv-item .art")
            self.assertEqual(tile.locator(".ph.under b").inner_text(), "R")
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.sv-item img')).opacity"), "0")
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.sv-item .art'), '::after').content"), '""',
                             "the throbber, while it comes")
            for route in held:
                route.fulfill(body=png, content_type="image/png")
            page.wait_for_function("() => !document.querySelector('img.coming')", timeout=5000)
            self.assertEqual(page.evaluate("getComputedStyle(document.querySelector('.sv-item .art'), '::after').content"), "none",
                             "no throbber once it's in")
            page.wait_for_function("() => getComputedStyle(document.querySelector('.sv-item .ph.under')).opacity === '0'", timeout=3000)   # (nor its letters)
            browser.close()

    def test_making_a_set_on_the_website(self):
        """Issue #379: the set page makes a set without Hoard: products by their links (what each link says, the
        name and creator typed), packed into the link as Hoard packs one; the viewer and Hoard both open it, and
        nothing is sent anywhere."""
        from playwright.sync_api import sync_playwright
        site = Path(__file__).resolve().parent.parent / "site"
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            asked, errors = [], []
            page.on("pageerror", lambda e: errors.append(str(e)))

            def serve(route):
                url = route.request.url
                asked.append(url)
                if url.startswith("https://hoard.furryup.link/"):
                    name = url.split("hoard.furryup.link/", 1)[1].split("#")[0].split("?")[0]
                    kind = {"html": "text/html", "js": "text/javascript", "css": "text/css"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
                    return route.fulfill(path=str(site / name), content_type=kind) if (site / name).is_file() else route.fulfill(status=404)
                return route.fulfill(status=404)
            page.route("**/*", serve)
            page.goto("https://hoard.furryup.link/set.html#new")
            page.locator("#new").wait_for()
            self.assertTrue(page.locator("#makeShare").is_disabled(), "nothing to share yet")
            self.assertEqual(page.locator("#makeWithHoard a.primary").get_attribute("href"), "./#download",
                             "what a web page can't do, and Hoard can, with its download")
            page.fill("#makeName", "Winter <outfit>")
            page.fill("#makeNote", "For snowy worlds")
            page.fill("#makeLinks", "https://booth.pm/ja/items/4242\nhttps://mochi.gumroad.com/l/snow-cap?ref=x\n"
                                    "https://kitsu.itch.io/tail-pack\nhttps://payhip.com/b/ADn4p\nhttps://jinxxy.com/Kitsu/fluffy-tail\n"
                                    "https://example.com/items/1\nhttps://booth.pm/ja/items/4242")
            page.click("#makeAdd")
            self.assertEqual(page.locator("#makeItems li").count(), 5, "each product once; the link that isn't one stays in the box")
            self.assertEqual(page.input_value("#makeLinks"), "https://example.com/items/1")
            self.assertIn("1 link isn't a product's page", page.inner_text("#makeSaid"))
            names = [page.input_value(f"#makeItems li:nth-child({n}) input[aria-label^=Name]") for n in range(1, 6)]
            self.assertEqual(names, ["Booth item 4242", "snow cap", "tail pack", "Payhip product ADn4p", "fluffy tail"])
            page.fill("#makeItems li:nth-child(1) input[aria-label^=Name]", "Fox Hoodie")
            page.fill("#makeItems li:nth-child(1) input[aria-label^=Creator]", "Mochi Works")
            page.check("#makeItems li:nth-child(5) input[type=checkbox]")
            page.locator("#makeItems li:nth-child(3) button").click()   # (Take out: tail pack)
            page.click("#makeShare")
            page.locator("#makeShared").wait_for()
            link = page.input_value("#makeLink")
            self.assertTrue(link.startswith("https://hoard.furryup.link/set.html#H1."))
            got = sets.from_code(link)   # (Hoard opens it as it opens any shared set)
            self.assertEqual(page.get_attribute("#makeHoard", "href"), "hoard://set/" + link.split("#", 1)[1],
                             "Open in Hoard (issue #396), with the same code")
            self.assertTrue(page.locator("#makeHoardNote").is_hidden())
            self.assertEqual((got["name"], got["note"]), ("Winter <outfit>", "For snowy worlds"))
            products = [got["products"][k] for k in got["items"]]
            self.assertEqual([(p["store"], p["name"], p.get("creator", ""), p["url"]) for p in products], [
                ("booth", "Fox Hoodie", "Mochi Works", "https://booth.pm/ja/items/4242"),   # (its language kept, as Hoard keeps it)
                ("gumroad", "snow cap", "mochi", "https://mochi.gumroad.com/l/snow-cap"),
                ("payhip", "Payhip product ADn4p", "", "https://payhip.com/b/ADn4p"),
                ("jinxxy", "fluffy tail", "Kitsu", "https://jinxxy.com/Kitsu/fluffy-tail")])
            self.assertEqual([p.get("adult", False) for p in products], [False, False, False, True], "18+ where ticked")
            self.assertEqual((products[0].get("id"), products[2].get("id")), ("4242", "ADn4p"))
            page.click("#makeOpen")   # the viewer shows it
            page.locator("#setAge").wait_for()   # (an Adult set asks first)
            page.click("#ageYes")
            page.locator("#setView").wait_for()
            self.assertEqual(page.inner_text("#setName"), "Winter <outfit>")
            self.assertEqual(page.locator(".sv-item").count(), 4)
            self.assertEqual(page.get_attribute("#setHoard", "href"), "hoard://set/" + link.split("#", 1)[1])
            self.assertFalse(any(not u.startswith("https://hoard.furryup.link/") for u in asked), "nothing asked of any other site")
            self.assertFalse(any("H1." in u.split("#")[0] for u in asked), "the set never leaves the page")
            self.assertEqual(errors, [])
            browser.close()

class PricesOfASet(IsolatedTestCase):
    """Issue #384: a set brought in from someone's link (a share code carries no prices) has the prices of the products
    you don't own read from their public pages, in the background, at most once a day."""

    def setUp(self):
        import threading
        from hoard import config, server
        self.srv = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, method, path, body=None):
        import http.client
        from hoard.safety import ACCESS_HEADER
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=20)
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={**({"Content-Type": "application/json"} if body is not None else {}), ACCESS_HEADER: self.srv.key})
        r = c.getresponse()
        data = json.loads(r.read() or b"{}")
        c.close()
        return r.status, data

    def test_read_once_a_day_and_shown(self):
        store = sets.SetStore()
        store.path.parent.mkdir(parents=True, exist_ok=True)
        storage.write_document(store.path, json.dumps({"sets": [
            {"id": "a1", "name": "Rusk", "items": [RUSK, HOODIE], "from_link": True,
             "products": {RUSK: {"store": "booth", "name": "Rusk", "url": "https://booth.pm/ja/items/111"},
                          HOODIE: {"store": "booth", "name": "Hoodie for Rusk", "url": "https://booth.pm/ja/items/222"}}},
            {"id": "w1", "name": "Wanted", "kind": "wishlist", "items": [RUSK],
             "products": {RUSK: {"store": "booth", "name": "Rusk", "url": "https://booth.pm/ja/items/111"}}}]}))
        read = []

        def page(link, fetch):
            read.append(link)
            if link.endswith("/222"):
                raise ValueError("no such page")
            return {"price": {"text": "¥500", "amount": 500, "currency": "JPY"}}

        with mock.patch("hoard.wishlists.from_product_page", page), mock.patch("hoard.common.pause", lambda s: None), \
                mock.patch.object(self.srv, "start_beside", lambda name, target, *a: target(*a)):
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "a1"}), (200, {"started": True}))
            self.assertEqual(read, ["https://booth.pm/ja/items/111", "https://booth.pm/ja/items/222"])
            shown = next(s for s in self.call("GET", "/api/sets")[1]["sets"] if s["id"] == "a1")
            self.assertRegex(shown["priced"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
            rows = {r["key"]: r for r in shown["items"]}
            self.assertEqual(rows[RUSK]["price"], {"text": "¥500", "amount": 500.0, "currency": "JPY"})
            self.assertNotIn("price", rows[HOODIE], "a page that couldn't be read leaves it without one")
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "a1"}), (200, {"started": False}), "once a day")
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "w1"}), (200, {"started": False}),
                             "a wishlist's prices come from reading the wishlist")
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "nope"}), (200, {"started": False}))
            self.assertEqual(len(read), 2)
        # shared, each read price goes with it, as what it cost when it was shared (issue #468: the set's page says so)
        shared = sets.from_code(sets.share_code(store.load()["sets"][0])[0])["products"]
        self.assertEqual({k: p.get("price") for k, p in shared.items()},
                         {"booth:rusk": {"text": "¥500", "amount": 500.0, "currency": "JPY"}, "booth:hoodieforrusk": None})

    def test_a_jinxxy_product_keeps_its_link_and_its_price_is_never_read(self):
        """Jinxxy doesn't allow Hoard (stores/policy.py): a product of it in a set keeps its link, a bookmark, but isn't
        put in line for a price read, so it takes none of a day's PRICE_PAGES; a set of Jinxxy's alone reads nothing."""
        jx = "jinxxy:tail"
        store = sets.SetStore()
        store.path.parent.mkdir(parents=True, exist_ok=True)
        storage.write_document(store.path, json.dumps({"sets": [
            {"id": "a1", "name": "Mixed", "items": [jx, RUSK],
             "products": {jx: {"store": "jinxxy", "name": "Tail", "url": "https://jinxxy.com/kitsu/Tail"},
                          RUSK: {"store": "booth", "name": "Rusk", "url": "https://booth.pm/ja/items/111"}}},
            {"id": "j1", "name": "Jinxxy's alone", "items": [jx],
             "products": {jx: {"store": "jinxxy", "name": "Tail", "url": "https://jinxxy.com/kitsu/Tail"}}}]}))
        read = []
        with mock.patch("hoard.wishlists.from_product_page", lambda link, fetch: read.append(link) or {}), \
                mock.patch("hoard.common.pause", lambda s: None), \
                mock.patch.object(self.srv, "start_beside", lambda name, target, *a: target(*a)):
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "a1"}), (200, {"started": True}))
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "j1"}), (200, {"started": False}))
        self.assertEqual(read, ["https://booth.pm/ja/items/111"], "never Jinxxy's page")
        kept = store.load()["sets"][0]["products"][jx]
        self.assertEqual(kept["url"], "https://jinxxy.com/kitsu/Tail", "its link stays")

    def test_what_a_set_made_on_the_website_lacks_is_filled_in(self):
        """Issue #379: a set made on the website has only what its links say. Reading its prices fills in a product's
        picture and creator from its page too, where it has none; what it has (typed by its maker) is kept."""
        store = sets.SetStore()
        store.path.parent.mkdir(parents=True, exist_ok=True)
        storage.write_document(store.path, json.dumps({"sets": [{"id": "a1", "name": "Made on the website", "items": [RUSK, HOODIE],
            "products": {RUSK: {"store": "booth", "name": "Rusk", "url": "https://booth.pm/ja/items/111"},
                         HOODIE: {"store": "booth", "name": "Hoodie for Rusk", "creator": "Typed by its maker",
                                  "url": "https://booth.pm/ja/items/222"}}}]}))
        found = {"price": {"text": "¥500", "amount": 500, "currency": "JPY"}, "thumbnail": BOOTH_PIC, "creator": "Kitsu"}
        kept = []
        # (the picture its page gave is kept for offline use, issue #471: fetched here by a stand-in, never from the
        # store's image host, which a test mustn't wait on)
        with mock.patch("hoard.wishlists.from_product_page", lambda link, fetch: found), mock.patch("hoard.common.pause", lambda s: None), \
                mock.patch.object(self.srv, "start_beside", lambda name, target, *a: target(*a)), \
                mock.patch("hoard.library.fetch_picture", lambda url, *a, **k: kept.append(url)):
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "a1"}), (200, {"started": True}))
        self.assertIn(BOOTH_PIC, kept, "its picture, kept for offline use")
        products = store.load()["sets"][0]["products"]
        self.assertEqual((products[RUSK]["creator"], products[RUSK]["thumbnail"]), ("Kitsu", BOOTH_PIC))
        self.assertEqual(products[HOODIE]["creator"], "Typed by its maker", "what it had is kept")

    def test_prices_are_read_while_a_download_runs(self):
        """Issue #403: a set's prices are read from their public pages beside a download, not after it."""
        store = sets.SetStore()
        store.path.parent.mkdir(parents=True, exist_ok=True)
        storage.write_document(store.path, json.dumps({"sets": [{"id": "a1", "name": "Rusk", "items": [RUSK],
            "products": {RUSK: {"store": "booth", "name": "Rusk", "url": "https://booth.pm/ja/items/111"}}}]}))
        gate, read = threading.Event(), threading.Event()
        self.addCleanup(gate.set)
        with mock.patch.object(self.srv.jobs, "_download", lambda *a, **k: gate.wait(20)), \
                mock.patch("hoard.wishlists.from_product_page", lambda link, fetch: read.set() or {}):
            self.assertEqual(self.srv.jobs.start("download", ["booth"]), "started")
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "a1"}), (200, {"started": True}))
            self.assertTrue(read.wait(10), "read while the download runs")
            self.assertTrue(self.srv.jobs.state["running"])
            gate.set()

    def test_a_date_that_isnt_one(self):
        store = sets.SetStore()
        store.path.parent.mkdir(parents=True, exist_ok=True)
        storage.write_document(store.path, json.dumps({"sets": [{"id": "a1", "name": "Rusk", "items": [RUSK], "priced": "2026-99-99T99:99:99Z",
            "products": {RUSK: {"store": "booth", "name": "Rusk", "url": "https://booth.pm/ja/items/111"}}}]}))
        with mock.patch("hoard.wishlists.from_product_page", lambda link, fetch: {}), \
                mock.patch.object(self.srv, "start_beside", lambda name, target, *a: target(*a)):
            self.assertEqual(self.call("POST", "/api/sets/prices", {"id": "a1"}), (200, {"started": True}), "read again")


if __name__ == "__main__":
    unittest.main()


class WhatSetsSays(IsolatedTestCase):
    """What Sets and Wishlists says of itself (shared.js), run in Node where it can be."""

    def page(self) -> str:
        """shared.js, where Sets and Wishlists is drawn."""
        return (Path(sets.__file__).parent / "web" / "shared.js").read_text(encoding="utf-8")

    def test_the_heading_counts_what_the_tab_does(self):
        """The tab said 2 (a set and a wishlist) over a heading that said "1 set". Now the heading counts both."""
        import re
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("needs Node.js")
        page = self.page()
        count = re.search(r"^(?:const setsCountText = .*?;|function setsCountText\(\) \{.*?^\})$", page, re.S | re.M).group(0)
        cases = [[], ["set"], ["set", "wish"], ["set", "set", "wish"], ["set", "wish", "wish"], ["wish"]]
        script = ("const isWish = s => s.kind === 'wishlist', tr = (k, ...v) => k.replace(/\\{(\\d)\\}/g, (_, i) => v[i]);\n"
                  f"let DATA;\n{count}\nconsole.log(JSON.stringify({json.dumps(cases)}.map(c => {{\n"
                  "  DATA = { sets: c.map(k => ({ kind: k === 'wish' ? 'wishlist' : '' })) }; return setsCountText(); })));")
        said = json.loads(subprocess.run([node, "-e", script], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(said, ["0 sets", "1 set", "1 set and 1 wishlist", "2 sets and 1 wishlist", "1 set and 2 wishlists",
                                "0 sets and 1 wishlist"])

    def test_the_buttons_and_sharing_say_what_they_do(self):
        """Import JSON, Add a shared set and Mix and match had no word on what they do, and sharing didn't say up front
        that the set goes to Hoard's share server for 14 days. Now each says so, beside it."""
        page = self.page()
        ui = Path(sets.__file__).parent.parent / "ui"
        root = (ui / "SetsRoot.svelte").read_text(encoding="utf-8")   # (drawn in Svelte since issue #444)
        for key in ("importjson", "import", "mix"):
            self.assertIn(f'data-setx="{key}" title={{how.{key}}}', root, key)
        self.assertIn('<p class="hint sets-how">{how.importjson}', root, "said under the buttons, not only as tooltips")
        self.assertIn("how: Object.fromEntries(Object.entries(SETS_HOW).map(([k, v]) => [k, tr(v)]))", page)
        self.assertIn("Import JSON brings back a set or wishlist saved with Export JSON.", page)
        self.assertIn("Add a shared set adds one from a short link someone sent you.", page)
        self.assertIn("Mix and match picks an outfit at random from what you own.", page)
        self.assertIn('data-setx="share" title={shareHow}', (ui / "SetHead.svelte").read_text(encoding="utf-8"))
        self.assertIn("shareHow: tr(SHARE_HOW)", page)
        self.assertRegex(page, r'const SHARE_HOW = "[^"]*share server for 14 days')
        self.assertIn("Until then, a locked copy of the set is kept on Hoard's share server",
                      (ui / "ShareLink.svelte").read_text(encoding="utf-8"), "said beside a link already made, too")
