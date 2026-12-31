"""Issues #311, #337 and #338: which products are for adults (as their store, their tags or you say), their 18+ mark
and blurred pictures, Adult sets, and the set viewer's question to whoever opens one."""
from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase
from tests.installed import needs
from hoard import adult, config, library, server, sets, storage, wishlists
from hoard.marks import MarkStore
from hoard.tags import TagStore, tag_key

REPO = Path(__file__).resolve().parent.parent

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False

PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")
BODY, HAT, MINE = tag_key("booth", "Night Body"), tag_key("booth", "Straw Hat"), tag_key("local", "My Edit")


def jinxxy_page(own, others=(), name="Lace Set") -> str:
    """A Jinxxy product page as Jinxxy writes it: its data streamed in JSON strings (Next.js's self.__next_f), the
    products it shows beside this one (more from its creator) first, each with content warnings of its own."""
    stream = ('2:["$","$L2a",null,{"more":' + json.dumps([{"__typename": "ProductPreview", "name": "Other", "restrictions": o}
                                                         for o in others]) + "}]\n"
              + '3a:["$","$L3b",null,{"product":' + json.dumps({"__typename": "PublicProduct", "id": "4023", "name": name,
                                                                "tags": ["lace"], "restrictions": own}) + "}]\n")
    half = len(stream) // 2   # (in two chunks, as a long page comes)
    return f'<meta property="og:title" content="{name}">' + "".join(
        f"<script>self.__next_f.push([1,{json.dumps(part)}])</script>" for part in (stream[:half], stream[half:]))


class WhoSaysSo(IsolatedTestCase):
    def test_your_word_then_the_stores_then_its_tags_and_name(self):
        marks = {"adult": {"booth:hat"}, "not_adult": {"booth:body"}}
        self.assertEqual(adult.why("booth:hat", marks=marks), "you")
        self.assertIsNone(adult.why("booth:body", flagged=True, tags=["r18"], name="Body (NSFW)", marks=marks), "your word wins")
        self.assertEqual(adult.why("booth:x", flagged=True, tags=["r18"]), "store")
        self.assertEqual(adult.why("booth:x", tags=["avatar", "r-18"]), "tags")
        self.assertEqual(adult.why("booth:x", name="[R-18] Night Body"), "tags")
        self.assertIsNone(adult.why("booth:x", name="Straw Hat", tags=["hat", "summer"]))

    def test_tags_and_names_that_say_so(self):
        for tag in ("r18", "r-18", "r-18g", "nsfw", "adult only", "成人向け", "アダルト", "18禁", "19금"):
            self.assertTrue(adult.by_tags([tag]), tag)
        for tag in ("18", "adult", "r180", "nsfwish", "sfw", "", None, 18):
            self.assertFalse(adult.by_tags([tag]), repr(tag))
        for name in ("Body (NSFW)", "[R-18] Outfit", "R18 version", "Outfit 18+", "衣装 18禁", "r-18g pack"):
            self.assertTrue(adult.by_name(name), name)
        for name in ("Straw Hat", "Model R180", "Route 18", "Unsfw", "18 colours", "PBR18K textures"):
            self.assertFalse(adult.by_name(name), name)

    def test_the_words_creators_use_in_each_language(self):
        """Issue #449: the words creators commonly use for adult products, in English, Japanese and Korean, in a tag or
        a name, so Hoard marks a product as it's read; and words that only look adult (in another sense) are left out,
        as is a name that says it isn't ("NSFW非対応")."""
        from hoard.tags import clean_tag
        for tag in ("Uncensored", "NSFW Version", "18+ only", "成年向け", "成人指定", "18歳未満禁止", "無修正", "エッチ",
                    "ｴｯﾁ", "NSFW対応", "성인전용", "19세 이상", "청소년 이용불가", "청불"):
            self.assertTrue(adult.by_tags([clean_tag(tag)]), tag)
        for tag in ("mature", "sexy", "セクシー", "大人", "大人っぽい", "성인", "섹시", "nude", "lingerie", "下着", "水着",
                    "swimsuit", "r15", "r-15", "15禁", "15세", "body", "素体", "nsfw非対応", "no nsfw"):
            self.assertFalse(adult.by_tags([clean_tag(tag)]), tag)
        self.assertEqual({t for t in adult.TAGS if clean_tag(t) != t}, set(), "each as Hoard keeps a tag")
        for name in ("Body [Adults Only]", "Outfit (uncensored)", "衣装 成年向け", "素体 18歳以上", "テクスチャ 無修正",
                     "アバター NSFW対応", "ＮＳＦＷ 衣装", "의상 성인 전용", "바디 19세 이상", "청소년 이용불가 의상", "Roupa sem censura", "Vestido para maiores de 18", "Pack [+18]",
                     "의상 미성년자 구매불가"):
            self.assertTrue(adult.by_name(name), name)
        for name in ("Mature Look Hair", "Sexy Dress", "Nude Heels", "Lingerie Set", "大人っぽい服", "セクシーな衣装",
                     "水着セット", "R-15 Outfit", "15禁 衣装", "Avatar (NSFW非対応)", "No NSFW Body", "Body non-R18",
                     "NSFW-free outfit", "非R18版", "의상 NSFW 미지원", "성인 남성 아바타", "섹시 드레스", "Adult Body Base", "Lobo adulto", "Pack +18 poses"):
            self.assertFalse(adult.by_name(name), name)

    def test_what_a_stores_page_says(self):
        self.assertIs(adult.on_a_page("booth", {"is_adult": True}), True)
        self.assertIs(adult.on_a_page("booth", {"is_adult": False}), False)
        # Jinxxy: the product's own content warnings, Suggestive or Explicit; not General Mature Themes alone, nor
        # the warnings of the other products its page shows
        for own, said in (([], False), (["CONTENT_SUGGESTIVE"], True), (["CONTENT_EXPLICIT", "CONTENT_MATURE"], True),
                          (["CONTENT_MATURE"], False)):
            self.assertIs(adult.on_a_page("jinxxy", jinxxy_page(own, others=[["CONTENT_EXPLICIT"]])), said, own)
        self.assertIsNone(adult.on_a_page("jinxxy", "<html>its data isn't here</html>"), "a page that doesn't say")
        self.assertIs(adult.on_a_page("jinxxy", 'x\\"nsfw\\":true,y'), True, "a flag, on a page without its data")
        self.assertIsNone(adult.on_a_page("jinxxy", '{"nsfw": false, "name": "nsfw"}'))
        self.assertIsNone(adult.on_a_page("gumroad", "<html>"), "a store that doesn't say")

    def test_one_or_the_other(self):
        store = MarkStore()
        store.change("adult", {BODY}, True)
        store.change("not_adult", {BODY}, True)
        self.assertEqual((store.keys("adult"), store.keys("not_adult")), (frozenset(), frozenset({BODY})))
        store.change("adult", {BODY}, True)
        self.assertEqual((store.keys("adult"), store.keys("not_adult")), (frozenset({BODY}), frozenset()))


class TheListedWords(IsolatedTestCase):
    """The List of Dirty, Naughty, Obscene, and Otherwise Bad Words (LDNOOBW, CC BY 4.0), as Hoard takes it: its entries
    that say a product is for adults, in names and tags, and not those with an everyday meaning in a product's name."""

    def test_the_table_is_what_the_lists_and_the_script_say(self):
        import sys
        sys.path.insert(0, str(REPO / "scripts"))
        import build_adult_words as build
        self.assertEqual(build.main([]), 0, "run python3 scripts/build_adult_words.py --write")
        for lang, left_out in build.NOT_ADULT.items():   # (each one left out is one of the list's: no misspelling)
            self.assertEqual(left_out - set(build.entries(lang)), set(), lang)
        self.assertEqual(len(build.languages()), 28)
        self.assertIn("Attribution 4.0 International", (REPO / "hoard" / "ldnoobw-LICENSE.txt").read_text("utf-8"))
        self.assertEqual((REPO / "hoard" / "ldnoobw-LICENSE.txt").read_bytes(), (REPO / "third_party" / "ldnoobw" / "LICENSE").read_bytes())

    def test_names_that_say_so(self):
        for name in ("Hentai Pose Pack", "BDSM Harness", "Shibari Rope Set", "Big  Tits body edit", "ふたなり化パッチ",
                     "巨根 Body", "중년 섹스 의상", "色情 衣服", "Gangbang poses", "Ｈｅｎｔａｉ"):
            with self.subTest(name=name):
                self.assertTrue(adult.by_name(name))

    def test_names_that_dont(self):
        """Words the lists have that a product's name uses for something else, or inside other words."""
        for name in ("Display Plate ディスプレイプレート", "Etching エッチング texture", "Size S & M Hoodie", "Big Black Boots",
                     "Nude Lipstick", "Gothic Lolita Dress", "Sexy Bunny Suit", "Turtle 乌龟头 hat", "Unisex Hoodie",
                     "Fan Edition", "Trio Pack", "Cocktail Glass", "Analog Watch", "Tied Up Hair", "Escort Uniform",
                     "Hair 스와핑 pack", "おっぱい Edit", "Kinky Curls hair", "Shota avatar base", "女の子 Outfit", "グロー glow",
                     "裸足 Barefoot", "Butt physics", "Grape グレイプ"):
            with self.subTest(name=name):
                self.assertFalse(adult.by_name(name))

    def test_tags(self):
        """Every language's words as a whole tag (a creator's or yours), but everyday ones."""
        for tag in ("hentai", "muschi", "Bondage", "ポルノ", "섹스"):
            with self.subTest(tag=tag):
                self.assertTrue(adult.by_tags([tag]))
        for tag in ("satan", "fan", "trio", "poot", "muts", "pesce", "lolita", "nude", "sexy", "sm", "xx"):
            with self.subTest(tag=tag):
                self.assertFalse(adult.by_tags([tag]))


class ReadFromTheStores(IsolatedTestCase):
    def test_a_products_page(self):
        def booth(url, hosts):
            return json.dumps({"name": "Night Body", "price": "¥1,000", "shop": {"name": "Kitsu"}, "is_adult": True,
                               "tags": [{"name": "VRChat"}]}), "application/json"
        got = wishlists.from_product_page("https://booth.pm/ja/items/5", booth)
        self.assertIs(got["adult"], True)
        self.assertNotIn("adult", wishlists.from_product_page(
            "https://kitsu.gumroad.com/l/hat", lambda url, hosts: ('<meta property="og:title" content="Hat">', "text/html")),
            "Gumroad's page doesn't say")

    def test_a_jinxxy_page_isnt_read(self):
        """5.2.1: Hoard no longer reaches Jinxxy (stores/policy.py), so its products' pages aren't read for their tags or
        whether they're for adults, and what Hoard read of them before stays as it was."""
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("jinxxy", [library.item("jinxxy", "a1", name="Lace Set", page="https://jinxxy.com/kitsu/lace",
                                                  adult=True, store_tags=["lace"]),
                                     library.item("jinxxy", "a2", name="Straw Hat", page="https://jinxxy.com/kitsu/hat")])
        asked = []
        library._TAG_PAGE_FAILS.clear()
        self.addCleanup(library._TAG_PAGE_FAILS.clear)
        fetch = lambda url, hosts: asked.append(url) or (jinxxy_page([], name="Straw Hat"), "text/html")
        self.assertEqual(library.store_tags_from_pages(lib, "jinxxy", fetch), 0)
        self.assertEqual(asked, [])
        self.assertEqual(library.store_pages_waiting(lib, "jinxxy"), 0, "none waiting: none ever will be read")
        by = {i["id"]: i for i in lib.data["items"]}
        self.assertIs(by["a1"]["adult"], True, "what was said before stays")
        self.assertEqual(by["a1"]["store_tags"], ["lace"])
        self.assertNotIn("adult", by["a2"])

    def test_the_library_keeps_it_and_asks_once(self):
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("booth", [
            library.item("booth", "5", name="Night Body", url="https://booth.pm/ja/items/5"),
            library.item("booth", "6", name="Straw Hat", url="https://booth.pm/ja/items/6", store_tags=["hat"])])
        asked = []

        def fetch(url, hosts):
            asked.append(url)
            return json.dumps({"name": "x", "is_adult": "/5." in url, "tags": []}), "application/json"
        self.assertEqual(library.store_tags_from_pages(lib, "booth", fetch), 2, "one read before Hoard asked is read once more")
        by = {i["id"]: i for i in lib.data["items"]}
        self.assertEqual((by["5"]["adult"], by["6"]["adult"]), (True, False))
        self.assertEqual(library.store_tags_from_pages(lib, "booth", fetch), 0, "and not again")
        lib.replace_store("booth", [library.item("booth", "5", name="Night Body", url="https://booth.pm/ja/items/5")])
        self.assertIs(lib.data["items"][0]["adult"], True, "kept through a refresh")
        again = library.Library(lib.path)
        self.assertIs(again.data["items"][0]["adult"], True, "and in the file")

    def test_the_rest_are_read_in_the_background(self):
        """A refresh reads at most STORE_TAG_PAGES of a store's products' pages; the rest are read in the background
        after it, a few at a time, until each has been read once: a library of hundreds no longer waits a refresh for
        every 40 to know which of them are for adults (so only the first few were blurred). It leaves a store alone
        while a task of yours uses it (and only then), and a page that couldn't be read is left for the next refresh."""
        from unittest import mock
        from hoard import jobs
        from hoard.scheduler import Scheduler
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("booth", [library.item("booth", str(n), name=f"Outfit {n}", url=f"https://booth.pm/ja/items/{n}")
                                    for n in range(1, 31)])
        with lib.lock:   # (read before Hoard asked whether they're for adults, as every product was before 5.2.0 beta 5)
            for i in lib.data["items"]:
                i["store_tags"] = []
        asked = []

        def fetch(url, hosts):
            asked.append(url)
            n = int(url.rstrip("/").rsplit("/", 1)[1].split(".")[0])
            if n == 30:
                raise wishlists.LinkError("That page couldn't be read.")
            return json.dumps({"name": "x", "is_adult": n % 2 == 0, "tags": []}), "application/json"
        scheduler = Scheduler(persistent=False)
        self.addCleanup(scheduler.close)
        lane = jobs.Jobs({**config.load_config(), "request_delay": 0}, lib, scheduler=scheduler)
        lane.state["running"] = True   # a task of yours reading Booth: the reader leaves Booth to it
        lane._current = {"task": "download", "stores": ["booth"]}
        with mock.patch.object(wishlists, "read_store_page", fetch), mock.patch.object(jobs.Jobs, "STORE_PAGES_A_STEP", 4):
            lane.read_store_pages_later()
            threading.Event().wait(1.5)
            self.assertEqual(asked, [], "nothing of Booth's while your task reads Booth")
            lane._current = {"task": "project", "stores": []}   # one that reads no store: it reads beside it
            scheduler.wake("store-pages")
            for _ in range(100):
                if asked:
                    break
                threading.Event().wait(0.05)
            self.assertTrue(asked, "read while that task runs")
            lane.state["running"] = False
            scheduler.wake("store-pages")
            for _ in range(200):
                if library.store_pages_waiting(lib, "booth") == 0 and not any(
                        t["id"] == "store-pages" and t["status"] == "running" for t in scheduler.snapshot()):
                    break
                threading.Event().wait(0.05)
        by = {i["id"]: i for i in lib.data["items"]}
        self.assertEqual({n for n in range(1, 30) if by[str(n)].get("adult")}, set(range(2, 30, 2)), "each one read, once")
        self.assertNotIn("adult", by["30"], "the page that couldn't be read: left for the next refresh")
        self.assertEqual(len(asked), len(set(asked)), "none read twice")
        self.assertEqual(library.store_pages_waiting(lib, "booth"), 0)

    def test_each_page_a_gap_from_the_last_ones_start(self):
        """A store's next page is asked for request_delay after the last one was (from its start: a page that took a
        while leaves less to wait), whoever asked; another store has a gap of its own."""
        from unittest import mock
        clock, waits = [100.0], []

        def pause(seconds):
            waits.append(round(seconds, 2))
            clock[0] += seconds
        library._NEXT_PAGE.clear()
        self.addCleanup(library._NEXT_PAGE.clear)
        with mock.patch("time.monotonic", lambda: clock[0]), mock.patch.object(library, "pause", pause):
            library._wait_for_turn("booth", 1.0)   # the first: at once
            clock[0] += 0.4                         # (its page took 0.4 s to come)
            library._wait_for_turn("booth", 1.0)   # 0.6 s more, not 1
            clock[0] += 1.5                         # (a slow one: longer than the gap)
            library._wait_for_turn("booth", 1.0)   # at once
            library._wait_for_turn("jinxxy", 1.0)  # another store: at once
        self.assertEqual(waits, [0.6])

    def test_your_sets_first(self):
        """The products in your sets are read first, those in a set you've shared (its link works) before the rest:
        what a viewer of that link sees says soonest whether it's for adults."""
        import time
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        names = {1: "Amber Coat", 2: "Birch Hat", 3: "Cedar Boots", 4: "Dune Scarf", 5: "Elm Gloves", 6: "Fern Dress"}
        lib.replace_store("booth", [library.item("booth", str(n), name=names[n], url=f"https://booth.pm/ja/items/{n}")
                                    for n in names])
        store = sets.SetStore()
        self.addCleanup(storage.remove, store.path, missing_ok=True)
        mine = store.change({"action": "create", "name": "Mine", "items": [tag_key("booth", "Dune Scarf")]})["sets"][-1]["id"]
        shared = store.change({"action": "create", "name": "Shared", "items": [tag_key("booth", "Fern Dress")]})["sets"][-1]["id"]
        store.set_short(shared, {"id": "abcDEF0123", "key": "k" * 22, "token": "t" * 43, "made": "0123456789abcdef",
                                 "expires": int(time.time()) + 86400})
        self.assertTrue(store.load()["sets"][-1].get("short"), "(a link that works)")
        self.assertEqual({k: library._in_sets()[k] for k in (tag_key("booth", "Dune Scarf"), tag_key("booth", "Fern Dress"))},
                         {tag_key("booth", "Dune Scarf"): 1, tag_key("booth", "Fern Dress"): 0})
        asked = []

        def fetch(url, hosts):
            asked.append(int(url.rsplit("/", 1)[1].split(".")[0]))
            return json.dumps({"name": "x", "is_adult": False, "tags": []}), "application/json"
        library.store_tags_from_pages(lib, "booth", fetch, limit=3)
        self.assertEqual(asked, [6, 4, 1], "the shared set's, then the other set's, then the library's order")
        del mine

    def test_the_stores_side_by_side(self):
        """Each store's pages are read beside the others' (different sites, each at its own pace), not one store after
        another. (Booth and itch.io: Hoard no longer reads Jinxxy's, 5.2.1.)"""
        import time
        from unittest import mock
        from hoard import jobs
        from hoard.scheduler import Scheduler
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("booth", [library.item("booth", str(n), name=f"Outfit {n}", url=f"https://booth.pm/ja/items/{n}")
                                    for n in range(1, 5)])
        lib.replace_store("itch", [library.item("itch", f"i{n}", name=f"Hat {n}", creator="kitsu",
                                                page=f"https://kitsu.itch.io/hat{n}") for n in range(1, 5)])
        lib.replace_store("jinxxy", [library.item("jinxxy", f"j{n}", name=f"Hat {n}", page=f"https://jinxxy.com/kitsu/hat{n}")
                                     for n in range(1, 5)])
        spans = {"booth": [], "itch": [], "jinxxy": []}

        def fetch(url, hosts):
            start = time.monotonic()
            time.sleep(0.15)
            store = "booth" if "booth" in url else "jinxxy" if "jinxxy" in url else "itch"
            spans[store].append((start, time.monotonic()))
            if store == "booth":
                return json.dumps({"name": "x", "is_adult": False, "tags": []}), "application/json"
            return ('<meta property="og:title" content="Hat"><table><tr><td>Tags</td><td><a href="/t">hat</a></td></tr>'
                    '</table>', "text/html")
        scheduler = Scheduler(persistent=False)
        self.addCleanup(scheduler.close)
        lane = jobs.Jobs({**config.load_config(), "request_delay": 0}, lib, scheduler=scheduler)
        with mock.patch.object(wishlists, "read_store_page", fetch):
            lane.read_store_pages_later()
            scheduler.wake("store-pages")
            for _ in range(200):
                if all(library.store_pages_waiting(lib, s) == 0 for s in spans) and not any(
                        t["id"] == "store-pages" and t["status"] == "running" for t in scheduler.snapshot()):
                    break
                threading.Event().wait(0.05)
        self.assertEqual({s: len(v) for s, v in spans.items()}, {"booth": 4, "itch": 4, "jinxxy": 0})
        overlap = any(a0 < b1 and b0 < a1 for a0, a1 in spans["booth"] for b0, b1 in spans["itch"])
        self.assertTrue(overlap, "a Booth page and an itch.io page at the same time")

    def test_a_wishlists_cards(self):
        from hoard.stores import booth, jinxxy
        got = booth.wish_booth_products([{"id": "5", "name": "Night Body", "url": "https://booth.pm/en/items/5", "adult": True},
                                         {"id": "6", "name": "Straw Hat", "url": "https://booth.pm/en/items/6", "adult": False}])
        self.assertEqual([p.get("adult") for p in got], [True, None])
        self.assertIn("R-?18", booth.wish_BOOTH_JS)
        got = jinxxy.wish_jinxxy_products([{"name": "Night Body", "url": "https://jinxxy.com/Kitsu/body", "adult": True}])
        self.assertIs(got[0]["adult"], True)
        self.assertIs(sets.clean_product({**got[0]})["adult"], True, "a wishlist remembers it")


class AdultSets(IsolatedTestCase):
    def test_a_shared_set_carries_it(self):
        s = {"name": "Night", "items": [BODY, HAT], "products": {
            BODY: {"store": "booth", "id": "5", "name": "Night Body", "adult": True}, HAT: {"store": "booth", "id": "6", "name": "Straw Hat"}}}
        rows = sets.share_rows(s)
        self.assertEqual((rows[0][6], len(rows[1])), (1, 3), "a mark on the adult product; nothing more on the other")
        code, _ = sets.share_code(s)
        back = sets.from_code(code)
        self.assertIs(back["products"][BODY]["adult"], True)
        self.assertNotIn("adult", back["products"][HAT])
        now = lambda key: {"store": "booth", "name": "Straw Hat", "adult": True} if key == HAT else None   # noqa: E731
        self.assertEqual(sets.share_rows(s, now)[1][6], 1, "as Hoard knows it now (you marked it, say)")
        plain = {**s, "items": [HAT]}
        self.assertEqual(len(sets.share_rows(plain)[0]), 3)

    def test_an_older_hoard_reads_the_same_code(self):
        """The mark is a seventh value in a product's row: a Hoard from before it takes the first six."""
        import base64
        import zlib
        code, _ = sets.share_code({"name": "Night", "items": [BODY], "products": {BODY: {"store": "booth", "name": "Night Body", "adult": True}}})
        body = code[len(sets.CODE_PREFIX):]
        doc = json.loads(zlib.decompress(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)), -15))
        self.assertEqual((doc["a"], doc["i"][0][:3], doc["i"][0][6]), (1, ["booth", "", "Night Body"], 1))


class InHoard(IsolatedTestCase):
    """The pages' data: each product's adult mark and who says so, and a set's while any product in it is."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        for kept in (MarkStore().path, TagStore().path, sets.SetStore().path):   # (each test from nothing chosen)
            storage.remove(kept, missing_ok=True)
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(self.tmp / "dl"), "setup_done": True,
                                                      "ui": {"toured": True}}, lan=False)
        with self.srv.lib.lock:   # (in memory only)
            self.srv.lib.data["items"] = [
                library.item("booth", "5", name="Night Body", creator="Kitsu", url="https://booth.pm/ja/items/5", adult=True,
                             thumbnail="https://booth.pximg.net/c/72x72/body.png"),
                library.item("booth", "6", name="Straw Hat", creator="Mochi", url="https://booth.pm/ja/items/6", store_tags=["hat"]),
                library.item("booth", "7", name="Lace Set", creator="Mochi", url="https://booth.pm/ja/items/7", store_tags=["r-18"])]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.addCleanup(self.srv.server_close)
        self.addCleanup(self.srv.shutdown)

    def call(self, method, path, body=None):
        import http.client
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=20)
        headers = {"X-Hoard-Key": self.srv.key, "Origin": f"http://127.0.0.1:{self.srv.server_address[1]}"}
        if body is not None:
            headers["Content-Type"] = "application/json"
        conn.request(method, path, json.dumps(body) if body is not None else None, headers)
        r = conn.getresponse()
        data = r.read()
        conn.close()
        return r.status, json.loads(data) if data else None

    def test_each_product_and_who_says_so(self):
        items = {i["name"]: i for i in self.call("GET", "/api/library")[1]["items"]}
        self.assertEqual({n: (i["adult"], i["adult_from"]) for n, i in items.items()},
                         {"Night Body": (True, "store"), "Straw Hat": (False, None), "Lace Set": (True, "tags")})
        hat, body = items["Straw Hat"]["tag_key"], items["Night Body"]["tag_key"]
        self.assertEqual(self.call("POST", "/api/marks", {"kind": "adult", "keys": [hat], "on": True})[0], 200)
        self.assertEqual(self.call("POST", "/api/marks", {"kind": "not_adult", "keys": [body], "on": True})[0], 200)
        items = {i["name"]: i for i in self.call("GET", "/api/library")[1]["items"]}
        self.assertEqual((items["Straw Hat"]["adult_from"], items["Night Body"]["adult"], items["Night Body"]["not_adult"]),
                         ("you", False, True), "your word wins, both ways")
        TagStore().change({"action": "assign", "keys": [hat], "add": ["nsfw"]})
        self.call("POST", "/api/marks", {"kind": "adult", "keys": [hat], "on": False})
        self.assertEqual({i["name"]: i for i in self.call("GET", "/api/library")[1]["items"]}["Straw Hat"]["adult_from"], "tags",
                         "a tag of your own says so too")

    def test_a_set_is_adult_while_a_product_in_it_is(self):
        store = sets.SetStore()
        made = store.change({"action": "create", "name": "Night", "items": [BODY, HAT]})["sets"][-1]["id"]
        shown = lambda: next(s for s in self.call("GET", "/api/sets")[1]["sets"] if s["id"] == made)   # noqa: E731
        self.assertTrue(shown()["adult"])
        self.assertEqual([r["adult"] for r in shown()["items"]], [True, False])
        shared = self.call("POST", "/api/sets", {"action": "share", "id": made})[1]
        self.assertIs(sets.from_code(shared["code"])["products"][BODY]["adult"], True, "its link says so")
        # It isn't for adults wins over what a set remembered of it when it was added, in its link as in Hoard
        kept = self.call("POST", "/api/sets", {"action": "create", "name": "Kept", "items": [BODY]})[1]["made"]
        remembered = next(s for s in store.load()["sets"] if s["id"] == kept)["products"][BODY]
        self.assertIs(remembered.get("adult"), True, "(remembered as it was added)")
        self.call("POST", "/api/marks", {"kind": "not_adult", "keys": [BODY], "on": True})
        self.assertFalse(next(s for s in self.call("GET", "/api/sets")[1]["sets"] if s["id"] == kept)["adult"])
        shared = self.call("POST", "/api/sets", {"action": "share", "id": kept})[1]
        self.assertNotIn("adult", sets.from_code(shared["code"])["products"][BODY], "nor in its link")
        self.call("POST", "/api/marks", {"kind": "not_adult", "keys": [BODY], "on": False})
        store.change({"action": "remove", "id": made, "items": [BODY]})
        self.assertFalse(shown()["adult"], "the last one out: no longer an Adult set")
        self.call("POST", "/api/marks", {"kind": "adult", "keys": [HAT], "on": True})
        self.assertTrue(shown()["adult"], "you marked one in it")

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_a_sets_tile_says_how_long_its_link_works(self):
        """Issue #333: a shared set's tile and page say how long its link still works, and when it has run out."""
        import time
        store = sets.SetStore()
        rec = lambda days: {"id": "abcDEF0123", "key": "k" * 22, "token": "t" * 43, "made": "0123456789abcdef",   # noqa: E731
                            "expires": int(time.time()) + int(days * 86400)}
        long_, soon, over, none = (store.change({"action": "create", "name": n, "items": [HAT]})["sets"][-1]["id"]
                                   for n in ("Long", "Soon", "Over", "None"))
        store.set_short(long_, rec(11.5))
        store.set_short(soon, rec(0.5))
        data = storage.read_document(store.path)
        next(s for s in data["sets"] if s["id"] == over)["short_ended"] = int(time.time()) - 86400
        storage.write_document(store.path, json.dumps(data))
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            page.goto(self.srv.entry_url())
            page.locator("#grid .slot").first.wait_for()
            page.click('#storeSeg [data-store="Sets"]')
            mark = lambda sid: page.locator(f'#setView .settile[data-setopen="{sid}"] .link-mark')   # noqa: E731
            mark(long_).wait_for()
            self.assertEqual((mark(long_).inner_text().strip(), mark(long_).get_attribute("class")), ("12 days", "link-mark"))
            self.assertEqual((mark(soon).inner_text().strip(), mark(soon).get_attribute("class")), ("1 day", "link-mark soon"))
            self.assertEqual((mark(over).inner_text().strip(), mark(over).get_attribute("class")), ("Ran out", "link-mark over"))
            self.assertEqual(mark(none).count(), 0, "a set with no link says nothing")
            self.assertIn("works for 12 more days, until", mark(long_).get_attribute("title"))
            page.locator(f'#setView .settile[data-setopen="{over}"]').click()
            page.locator(".set-linkleft", has_text="Its link ran out on").wait_for()
            self.assertIn("Choose Share... to make a new one.", page.locator(".set-linkleft").inner_text())
            browser.close()

    def test_blurring_is_a_setting(self):
        self.assertTrue(server.display_settings({})["blur_adult"], "on unless you turn it off")
        self.assertFalse(server.display_settings({"display": {"blur_adult": False}})["blur_adult"])
        self.assertEqual(server.apply_settings(self.srv.cfg, {"display": {"blur_adult": False}})["display"]["blur_adult"], False)

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_on_the_pages(self):
        """An adult product's tile says so, carries an 18+ mark, and its picture is blurred until you choose to see
        them; its details say who says so and take your own word; an Adult set is marked as its products are."""
        import hashlib
        library.THUMB_DIR.mkdir(parents=True, exist_ok=True)
        (library.THUMB_DIR / (hashlib.sha1(b"https://booth.pximg.net/c/72x72/body.png").hexdigest() + ".png")).write_bytes(PNG)
        made = sets.SetStore().change({"action": "create", "name": "Night", "items": [BODY, HAT]})["sets"][-1]["id"]
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            tile = lambda name: page.locator("#grid .slot", has_text=name)   # noqa: E731
            tile("Night Body").wait_for()
            self.assertIn("adult", tile("Night Body").get_attribute("class"))
            self.assertIn("for adults (18+)", tile("Night Body").get_attribute("aria-label"))
            self.assertEqual(tile("Night Body").locator(".adult-mark").inner_text(), "18+")
            self.assertEqual(tile("Straw Hat").locator(".adult-mark").count(), 0)
            blurred = "() => getComputedStyle(document.querySelector('#grid .slot.adult .art img')).filter"
            self.assertIn("blur", page.evaluate(blurred))
            # pointed at, its store's name goes above the 18+ mark, which has that corner (it covered the mark)
            label = "e => getComputedStyle(e.querySelector('.notch'), '::before').bottom"
            tile("Night Body").hover()
            self.assertEqual(tile("Night Body").evaluate(label), "37px")
            tile("Straw Hat").hover()
            self.assertEqual(tile("Straw Hat").evaluate(label), "11px", "where it is on any other tile")
            tile("Night Body").click()
            page.locator("#detail .d-adult", has_text="its store says so").wait_for()
            art = page.locator("#detail .d-art.adult")
            self.assertIn("blur", art.locator("img").evaluate("e => getComputedStyle(e).filter"))
            art.click()
            self.assertEqual(art.locator("img").evaluate("e => getComputedStyle(e).filter"), "none", "a click shows it")
            page.evaluate("applyDisplay({ ...DATA.display, blur_adult: false })")
            self.assertEqual(page.evaluate(blurred), "none", "Settings: shown")
            page.evaluate("applyDisplay({ ...DATA.display, blur_adult: true })")
            page.locator("#detail [data-adult-mark]", has_text="It isn't for adults").click()
            page.locator(".toast", has_text="Marked as not for adults.").wait_for()
            self.assertNotIn("adult", tile("Night Body").get_attribute("class"))
            tile("Straw Hat").click()
            page.locator("#detail [data-adult-mark]", has_text="Mark as 18+").click()
            page.locator(".toast", has_text="Marked as 18+.").wait_for()
            page.locator("#detail .d-adult", has_text="you marked it").wait_for()
            self.assertEqual(MarkStore().keys("adult"), frozenset({HAT}))
            page.click('#storeSeg [data-store="Sets"]')
            night = page.locator(f'#setView .settile[data-setopen="{made}"]')
            night.wait_for()
            self.assertIn("adult", night.get_attribute("class"))
            self.assertEqual(night.locator(".adult-mark").inner_text(), "18+")
            night.click()
            page.locator(".sethead.adult .set-adult", has_text="asks its viewer's age first").wait_for()
            self.assertEqual(page.locator("#setView .slot.ext.adult, #grid .slot.adult").count(), 1, "the hat, in the set")
            self.assertEqual(errors, [])
            browser.close()


    @needs("playwright")
    def test_by_a_right_click(self):
        """Mark as 18+, or It isn't for adults, for the products chosen, from a right-click (or the bar's More menu):
        each offered when it would change one of them, both when some are for adults and some aren't."""
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            tile = lambda name: page.locator("#grid .slot", has_text=name)   # noqa: E731
            offered = lambda: page.locator(".selmenu [role=menuitem] .selmenu-l").all_inner_texts()   # noqa: E731
            tile("Straw Hat").wait_for()
            tile("Straw Hat").click(button="right")
            self.assertIn("Mark as 18+", offered())
            self.assertNotIn("It isn't for adults", offered(), "the hat isn't")
            page.keyboard.press("Escape")
            tile("Night Body").click(button="right")
            self.assertEqual([x for x in offered() if "adult" in x or "18+" in x], ["It isn't for adults"])
            page.keyboard.press("Escape")
            tile("Straw Hat").click(modifiers=["Control"])   # (both chosen: one for adults, one not)
            tile("Straw Hat").click(button="right")
            self.assertEqual([x for x in offered() if "adult" in x or "18+" in x], ["Mark as 18+", "It isn't for adults"])
            page.locator(".selmenu [role=menuitem]", has_text="Mark as 18+").click()
            page.locator(".toast", has_text="Marked 2 products as 18+.").wait_for()
            self.assertEqual(MarkStore().keys("adult"), frozenset({HAT, BODY}))
            self.assertIn("adult", tile("Straw Hat").get_attribute("class"))
            tile("Straw Hat").click(button="right")
            page.locator(".selmenu [role=menuitem]", has_text="It isn't for adults").click()
            page.locator(".toast", has_text="Marked as not for adults.").wait_for()
            self.assertEqual(MarkStore().keys("not_adult"), frozenset({HAT}))
            self.assertNotIn("adult", tile("Straw Hat").get_attribute("class"))
            self.assertEqual(errors, [])
            browser.close()


    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_it_shows_at_once(self):
        """Issue #443: after Mark as 18+ (or It isn't for adults) the tile took a few seconds to blur and show its mark,
        as the whole library was read again first. It shows the moment you choose it, in the tile and the details,
        with the library read behind it (here, as slow as a large one's)."""
        import time
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            tile = lambda name: page.locator("#grid .slot", has_text=name)   # noqa: E731
            tile("Straw Hat").wait_for()
            # the library's reads as slow as a large one's, in the page (a route handler that waited would hold up
            # Playwright itself, and this test's own waits with it)
            page.evaluate("""() => { const f = window.fetch;
                window.fetch = (url, ...rest) => /\\/api\\/(?:library|assets)/.test(String(url))
                  ? new Promise(done => setTimeout(done, 3000)).then(() => f(url, ...rest)) : f(url, ...rest); }""")
            tile("Straw Hat").click(button="right")
            page.locator(".selmenu [role=menuitem]", has_text="Mark as 18+").click()
            started = time.monotonic()
            page.wait_for_function("() => [...document.querySelectorAll('#grid .slot.adult')]"
                                   ".some(s => s.querySelector('.adult-mark') && s.textContent.includes('Straw Hat'))",
                                   timeout=2500)
            self.assertLess(time.monotonic() - started, 1.5, "at once, not after the library's read")
            # (the toast says Hoard kept it, once the server has: a round trip, which a busy Windows runner can take
            # longer than 2.5 s over; what shows at once is the tile, above)
            page.locator(".toast", has_text="Marked as 18+.").wait_for(timeout=15000)
            self.assertIn(HAT, MarkStore().keys("adult"))
            # and in the details: It isn't for adults, at once
            read = "() => !APP.pending && !APP.dirty"   # (the read behind it, done: both answers, each slowed)
            page.wait_for_function(read, timeout=15000)
            tile("Straw Hat").click()
            page.locator("#detail .adult-chip").wait_for()
            page.locator("#detail [data-adult-mark]", has_text="It isn't for adults").click()
            started = time.monotonic()
            page.locator("#detail .adult-chip").wait_for(state="detached", timeout=2500)
            self.assertLess(time.monotonic() - started, 1.5)
            self.assertNotIn("adult", tile("Straw Hat").get_attribute("class"))
            page.wait_for_timeout(200)
            page.wait_for_function(read, timeout=15000)
            self.assertIn(HAT, MarkStore().keys("not_adult"))
            self.assertNotIn("adult", tile("Straw Hat").get_attribute("class"), "and so it stays, once read again")
            self.assertEqual(errors, [])
            browser.close()

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_bring_in_all_18_products(self):
        """Issue #450: in Hidden, once it's unlocked, Bring in all 18+ products hides every product marked 18+ (by its
        store, its tags or you) in one step, after saying how many; one you said isn't for adults stays where it is,
        and so does the rest. With none left to bring in, the button goes."""
        lace = tag_key("booth", "Lace Set")
        MarkStore().set_pin("4821")
        MarkStore().change("adult", {HAT}, True, {})   # (yours: the hat is, now)
        MarkStore().change("not_adult", {lace}, True, {})   # (its tags say so, but you said it isn't)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1400, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.locator("#grid .slot", has_text="Straw Hat").wait_for()
            page.click('#views [data-view="hidden"]')
            page.fill("#pinInput", "4821")
            page.click("#pinOk")
            button = page.locator('#viewBar [data-privacy="adult"]')
            button.wait_for()
            self.assertEqual(button.inner_text(), "Bring in all 18+ products")
            button.click()
            self.assertIn("Hide 2 products marked 18+?", page.locator("#askDialog").inner_text())
            self.assertIn("Products you said aren't for adults stay where they are.", page.locator("#askDialog").inner_text())
            page.locator("#askDialog .primary").click()
            page.locator(".toast", has_text="Hid 2 products marked 18+.").wait_for()
            self.assertEqual(MarkStore().keys("hidden"), frozenset({BODY, HAT}), "the store's and yours; not the one you said isn't")
            self.assertEqual(sorted(page.locator("#grid .slot .nm-t, #grid .slot .nm").all_inner_texts()), ["Night Body", "Straw Hat"],
                             "both in Hidden")
            self.assertEqual(button.count(), 0, "none left to bring in")
            # Downloads' Hidden view has it too (nothing to bring in now, so it isn't there)
            page.click("nav.apptabs a[href='/downloads']")
            page.wait_for_function("() => APP.active === 'downloads'")
            page.click('#views [data-view="hidden"]')
            page.locator("#viewBar [data-privacy=lock]").wait_for()
            self.assertEqual(page.locator('#viewBar [data-privacy="adult"]').count(), 0)
            self.assertEqual(errors, [])
            browser.close()


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class TheViewerAsks(IsolatedTestCase):
    """Issue #337: an Adult set's link asks whether its viewer is 18 or older before showing it, and keeps the answer
    (one word, in a cookie for that page) so it isn't asked again. Hoard never asks for ID."""

    def test_the_question_and_its_answers(self):
        site = Path(__file__).resolve().parent.parent / "site"
        adult_set = sets.share_link(sets.share_code({"name": "Night", "photos": ["https://i.imgur.com/a.png"], "items": [BODY, HAT], "products": {
            BODY: {"store": "booth", "name": "Night Body", "url": "https://booth.pm/ja/items/5", "adult": True},
            HAT: {"store": "booth", "name": "Straw Hat", "url": "https://booth.pm/ja/items/6"}}})[0])
        all_adult = sets.share_link(sets.share_code({"name": "Late", "items": [BODY], "products": {
            BODY: {"store": "booth", "name": "Night Body", "adult": True}}})[0])
        plain = sets.share_link(sets.share_code({"name": "Summer", "items": [HAT], "products": {HAT: {"store": "booth", "name": "Straw Hat"}}})[0])
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context()
            page = ctx.new_page()

            def serve(route):
                url = route.request.url
                if url.startswith("https://hoard.furryup.link/"):
                    name = url.split("hoard.furryup.link/", 1)[1].split("#")[0].split("?")[0]
                    kind = {"html": "text/html", "js": "text/javascript", "css": "text/css"}.get(name.rsplit(".", 1)[-1], "application/octet-stream")
                    return route.fulfill(path=str(site / name), content_type=kind) if (site / name).is_file() else route.fulfill(status=404)
                return route.fulfill(body=PNG, content_type="image/png")
            page.route("**/*", serve)
            names = lambda: page.locator(".sv-text b").all_inner_texts()   # noqa: E731
            page.goto(plain)
            page.locator("#setView").wait_for()
            self.assertTrue(page.locator("#setAge").is_hidden(), "a set with nothing for adults asks nothing")
            self.assertEqual(ctx.cookies(), [])
            page.goto(adult_set)   # (another set in the same page: the viewer reads it again by itself)
            page.locator("#setAge").wait_for()
            self.assertTrue(page.locator("#setView").is_hidden(), "nothing shown before the answer")
            self.assertEqual(names(), [])
            page.click("#ageNo")
            page.locator("#setView").wait_for()
            self.assertEqual(names(), ["Straw Hat"], "under 18: without the products for adults")
            self.assertTrue(page.locator("#setPhotos").is_hidden(), "or the sharer's photos")
            self.assertIn("1 product for adults isn't shown", page.locator("#setAgeNote").inner_text())
            self.assertTrue(page.locator("#setAgeNote #ageAgain").is_visible(), "said in a box, with a button to answer again")
            (cookie,) = ctx.cookies()
            self.assertEqual((cookie["name"], cookie["value"], cookie["path"], cookie["secure"]), ("hoard_age", "minor", "/set.html", True))
            self.assertEqual(cookie["expires"], -1, "under 18: only until the browser is closed, then asked again")
            page.goto(all_adult)
            page.locator("#setProblem").wait_for()
            self.assertIn("for adults", page.locator("#setProblemWhy").inner_text())
            page.click("#ageAgain")   # the answer forgotten, and asked again
            page.locator("#setAge").wait_for()
            self.assertEqual(ctx.cookies(), [])
            page.click("#ageYes")
            page.locator("#setView").wait_for()
            self.assertEqual(names(), ["Night Body"])
            page.goto(adult_set)
            page.locator(".sv-text b", has_text="Straw Hat").wait_for()   # (not asked again)
            self.assertEqual(names(), ["Night Body", "Straw Hat"])
            self.assertEqual(page.locator(".sv-item .adult-mark").count(), 1)
            self.assertFalse(page.locator("#setPhotos").is_hidden())
            (cookie,) = ctx.cookies()
            self.assertEqual(cookie["value"], "adult")
            self.assertGreater(cookie["expires"], __import__("time").time() + 300 * 86400, "18 or older: for a year")
            browser.close()

    def test_the_policy_says_what_the_cookie_is(self):
        root = Path(__file__).resolve().parent.parent
        policy = (root / "PRIVACY.md").read_text("utf-8")
        self.assertIn("## The set viewer's age question", policy)
        for said in ("`hoard_age`", "`adult` or `minor`", "one year", "Hoard never asks for ID"):
            self.assertIn(said, policy)
        page = (root / "site-ui" / "SetPage.svelte").read_text("utf-8")   # (the question, as the set page draws it)
        self.assertIn("PRIVACY.md#the-set-viewers-age-question", page)
        self.assertIn("Hoard never asks for ID", page)
        js = (root / "site-ui" / "set-core.js").read_text("utf-8")
        self.assertIn("hoard_age", js)
        self.assertNotIn("fetch(", js.split("An Adult set asks", 1)[1].split("function forAge", 1)[0], "the answer goes nowhere")


if __name__ == "__main__":
    unittest.main()
