"""Wishlists (issue #158; hoard/wishlists.py, kept as sets of the kind "wishlist" in hoard/sets.py): read from the
stores' own lists, or from pages saved from your own browser, each product with its price, and a price that changed
shown with what it was. The saved pages in tests/data/stores are made up, shaped like each store's."""
import contextlib
import json
import os
import tempfile
import threading
import time
import unittest
from tests.isolation import IsolatedTestCase
from tests.installed import needs
from pathlib import Path
from unittest import mock
from hoard import library, safety, sets, wishlists

from hoard import library, sets, wishlists
from hoard.tags import tag_key

try:
    from tests.test_packages import BROWSER
except ImportError:
    BROWSER = False

PAGES = Path(__file__).parent / "data" / "stores"


def saved(*names):
    return [(n, (PAGES / n.split("-")[0].split(".")[0] / ("wishlist" + n[len(n.split("-")[0].split(".")[0]):])).read_text("utf-8")) for n in names]


class Prices(IsolatedTestCase):
    def test_as_the_stores_show_them(self):
        for text, amount, currency in (("1,000 JPY", 1000, "JPY"), ("15.00 - 50.00 USD", 15, "USD"), ("$22.46+", 22.46, "USD"),
                                       ("¥1,200", 1200, "JPY"), ("〜 800円", 800, "JPY"), ("€9.99", 9.99, "EUR"), ("Free", 0, ""),
                                       ("1,234.56 USD", 1234.56, "USD"), ("US$ 5", 5, "USD"), ("1,00,000 INR", 100000, "INR"),
                                       # as Europe, Brazil and others show them: "," for the decimal point, "." or a space
                                       # between thousands, the symbol after the amount, and the dollars that aren't USD
                                       ("€12,50", 12.5, "EUR"), ("12,50 EUR", 12.5, "EUR"), ("€1.234,56", 1234.56, "EUR"),
                                       ("12,50 €", 12.5, "EUR"), ("1.234.567 KRW", 1234567, "KRW"), ("1 000 JPY", 1000, "JPY"),
                                       ("1\u00a0234,50 €", 1234.5, "EUR"), ("12.99 usd", 12.99, "USD"), ("CA$15", 15, "CAD"),
                                       ("A$20", 20, "AUD"), ("AU$20", 20, "AUD"), ("NZ$9", 9, "NZD"), ("HK$100", 100, "HKD"),
                                       ("R$ 25,90", 25.9, "BRL"), ("MX$250", 250, "MXN")):
            with self.subTest(text=text):
                p = wishlists.parse_price(text)
                self.assertEqual((p["amount"], p["currency"], p["text"]), (amount, currency, " ".join(text.split())))
        for text in ("", "Sold out", None, 7, "5 pcs"):
            self.assertIsNone(wishlists.parse_price(text))

    def test_gumroads_cents(self):
        self.assertEqual(wishlists.cents_price(1250, "usd"), {"text": "12.50 USD", "amount": 12.5, "currency": "USD"})
        self.assertEqual(wishlists.cents_price(1500, "jpy")["text"], "1,500 JPY", "yen have no cents")
        self.assertEqual(wishlists.cents_price(2000, "eur", True)["text"], "20.00 EUR+", "pay what you want, from")
        self.assertIsNone(wishlists.cents_price(True, "usd"))


def product(name, price, store="booth", **more):
    return {"store": store, "name": name, "creator": "Kitsu", "url": f"https://booth.pm/items/{abs(hash(name)) % 10000}",
            "price": wishlists.parse_price(price), **more}


class Kept(IsolatedTestCase):
    def setUp(self):
        self.store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")

    def test_read_again_and_again(self):
        first = self.store.put_wishlists([{"store": "booth", "list": "Loved items", "products": [
            product("Fox Hoodie", "1,500 JPY"), product("Mochi Boots", "800 JPY"), product("Fox Hoodie", "1,500 JPY")]}],
            when="2026-10-01T10:00:00Z")
        (w,) = first["sets"]
        self.assertEqual((w["name"], w["kind"], w["source"], w["read"]),
                         ("Booth: Loved items", "wishlist", {"store": "booth", "list": "Loved items"}, "2026-10-01T10:00:00Z"))
        self.assertEqual(w["items"], [tag_key("booth", "Fox Hoodie"), tag_key("booth", "Mochi Boots")], "once each, in order")
        self.assertEqual(w["products"][tag_key("booth", "Fox Hoodie")]["price"]["amount"], 1500)
        self.store.change({"action": "rename", "id": w["id"], "name": "Booth wants"})
        again = self.store.put_wishlists([{"store": "booth", "list": "Loved items", "products": [
            product("Fox Hoodie", "1,200 JPY"), product("Rusk", "3,000 JPY")]}])
        (w,) = again["sets"]
        self.assertEqual(w["name"], "Booth wants", "a name you gave it stays")
        self.assertEqual(w["items"], [tag_key("booth", "Fox Hoodie"), tag_key("booth", "Rusk")], "as the store's list is now")
        hoodie = w["products"][tag_key("booth", "Fox Hoodie")]
        self.assertEqual((hoodie["price"]["text"], hoodie["was"]["text"]), ("1,200 JPY", "1,500 JPY"))
        self.assertEqual(again["cheaper"], [("Booth wants", "Fox Hoodie", "1,500 JPY", "1,200 JPY")])
        w = self.store.put_wishlists([{"store": "booth", "list": "Loved items", "products": [product("Fox Hoodie", "1,200 JPY")]}])["sets"][0]
        self.assertEqual(w["products"][tag_key("booth", "Fox Hoodie")]["was"]["text"], "1,500 JPY", "kept until it changes again")

    def test_each_list_its_own(self):
        done = self.store.put_wishlists([
            {"store": "jinxxy", "list": "Likes", "products": [product("Fox Ears", "10.00 USD", "jinxxy"),
                                                              product("Snowflakes", "5.00 USD", "gumroad")]},
            {"store": "gumroad", "list": "Winter", "products": [product("Snow Cap", "12.50 USD", "gumroad")]},
            {"store": "nowhere", "list": "x", "products": []}])
        self.assertEqual([s["name"] for s in done["sets"]], ["Jinxxy: Likes", "Gumroad: Winter"])
        self.assertIn(tag_key("gumroad", "Snowflakes"), done["sets"][0]["items"], "a product Jinxxy lists from another store")

    def test_not_in_hoard_for_unitys_sets(self):
        self.store.put_wishlists([{"store": "booth", "list": "Loved items", "products": [product("Rusk", "3,000 JPY")]}])
        made = self.store.change({"action": "create", "name": "Rusk", "items": [tag_key("booth", "Rusk")]})["made"]
        self.assertTrue(made)
        catalog = [{"store": "Booth", "name": "Rusk", "folder": "Booth/Kitsu/Rusk"}]
        self.assertEqual(sets.for_catalog(catalog, self.store.load()), [{"name": "Rusk", "items": ["Booth/Kitsu/Rusk"]}])

    def test_a_damaged_price_is_dropped(self):
        self.store.path.write_text(json.dumps({"sets": [{"id": "ab", "name": "W", "kind": "wishlist", "items": ["booth:rusk"],
            "source": {"store": "booth", "list": "<b>x</b>" * 30, "evil": 1}, "read": "yesterday",
            "products": {"booth:rusk": {"store": "booth", "name": "Rusk", "price": {"text": "1 JPY", "amount": "1"},
                                        "was": {"text": "2 JPY", "amount": 2, "currency": "JPY"}}}}]}), "utf-8")
        (w,) = self.store.load()["sets"]
        self.assertNotIn("read", w)
        self.assertNotIn("price", w["products"]["booth:rusk"])
        self.assertEqual(w["products"]["booth:rusk"]["was"]["amount"], 2.0)
        self.assertEqual(set(w["source"]), {"store", "list"})
        self.assertLessEqual(len(w["source"]["list"]), 60)

    def test_your_own(self):
        made = self.store.change({"action": "create", "name": "Birthday", "kind": "wishlist", "items": []})["made"]
        self.assertEqual(self.store.load()["sets"][0], {"id": made, "name": "Birthday", "items": [], "kind": "wishlist"})


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class NewDeals(IsolatedTestCase):
    """Issue #472: a read that finds a product cheaper (in its own currency) says when; the same sale read again keeps
    that, so it isn't a new deal again; dearer, or in another currency, is no deal. A set's prices too."""

    def setUp(self):
        self.store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")

    def read(self, when, *prices):
        """The list read at when, with Fox Hoodie and Tail Bow at these prices; its products, and what was cheaper."""
        got = self.store.put_wishlists([{"store": "booth", "list": "Loved items", "products": [
            product("Fox Hoodie", prices[0]), product("Tail Bow", prices[1])]}], when)
        w = got["sets"][0]
        return {p["name"]: p for p in w["products"].values()}, [c[1] for c in got["cheaper"]]

    def test_when_it_was_found_cheaper(self):
        self.read("2026-12-01T10:00:00Z", "1,200 JPY", "800 JPY")
        now, cheaper = self.read("2026-12-02T10:00:00Z", "900 JPY", "800 JPY")
        self.assertEqual(cheaper, ["Fox Hoodie"])
        self.assertEqual(now["Fox Hoodie"]["dropped"], "2026-12-02T10:00:00Z")
        self.assertNotIn("dropped", now["Tail Bow"], "an item with no change")
        now, cheaper = self.read("2026-12-03T10:00:00Z", "900 JPY", "800 JPY")
        self.assertEqual((cheaper, now["Fox Hoodie"]["dropped"]), ([], "2026-12-02T10:00:00Z"), "the same sale: not found again")
        now, _ = self.read("2026-12-04T10:00:00Z", "1,000 JPY", "8 USD")
        self.assertNotIn("dropped", now["Fox Hoodie"], "dearer since: no deal")
        self.assertNotIn("dropped", now["Tail Bow"], "another currency: no deal")

    def test_a_sets_prices_too(self):
        made = self.store.change({"action": "create", "name": "Outfit", "items": ["booth:hat"]},
                                 lambda key: {"store": "booth", "name": "Hat", "url": "https://booth.pm/ja/items/9"})["made"]
        self.store.put_prices(made, {"booth:hat": {"text": "¥500", "amount": 500, "currency": "JPY"}}, "2026-12-01T10:00:00Z")
        self.store.put_prices(made, {"booth:hat": {"text": "¥300", "amount": 300, "currency": "JPY"}}, "2026-12-02T10:00:00Z")
        hat = self.store.load()["sets"][0]["products"]["booth:hat"]
        self.assertEqual((hat["was"]["amount"], hat["price"]["amount"], hat["dropped"]), (500.0, 300.0, "2026-12-02T10:00:00Z"))


class TargetPrices(IsolatedTestCase):
    """Issue #457: a target price you set on a product on a wishlist, kept in its price's own currency, for products on
    a wishlist only, never in a set you share; a read that takes it from above its target to it or under says so."""

    def setUp(self):
        self.store = sets.SetStore(Path(tempfile.mkdtemp()) / "sets.json")

    def read(self, *prices, names=("Fox Hoodie", "Tail Bow")):
        """The list read with these products at these prices: what was cheaper, by name."""
        got = self.store.put_wishlists([{"store": "booth", "list": "Loved items",
                                         "products": [product(n, p) for n, p in zip(names, prices)]}])
        return {i["name"]: i for i in got["cheaper_items"]}

    def key(self, name):
        w = self.store.load()["sets"][0]
        return next(k for k, p in w["products"].items() if p["name"] == name)

    def test_reached_from_above(self):
        self.read("1,200 JPY", "800 JPY")
        fox = self.key("Fox Hoodie")
        for bad in (0, -5, float("nan"), float("inf")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.store.set_target(fox, bad)
        with self.assertRaises(ValueError):
            self.store.set_target("booth:not on it", 500)
        self.store.set_target(fox, 1000)
        self.assertEqual(self.store.load()["targets"], {fox: {"amount": 1000.0, "currency": "JPY"}}, "in its price's currency")
        got = self.read("1,100 JPY", "700 JPY")
        self.assertEqual((got["Fox Hoodie"]["target"], got["Fox Hoodie"]["reached"]), (1000.0, False), "cheaper, not there yet")
        self.assertNotIn("target", got["Tail Bow"], "none set on it")
        self.assertTrue(self.read("950 JPY", "700 JPY")["Fox Hoodie"]["reached"])
        self.assertFalse(self.read("900 JPY", "700 JPY")["Fox Hoodie"]["reached"], "under it already: not reached again")
        self.assertEqual(self.read("1,000 JPY", "700 JPY"), {}, "dearer: no drop at all")
        w = self.store.load()["sets"][0]
        code, _ = sets.share_code(w)
        self.assertNotIn("target", json.dumps(sets.from_code(code)), "never in a set you share")
        self.store.set_target(fox, None)
        self.assertNotIn("targets", self.store.load(), "taken off")

    def test_only_while_its_on_a_wishlist(self):
        self.read("1,200 JPY", "800 JPY")
        self.store.set_target(self.key("Tail Bow"), 500)
        self.read("1,200 JPY", names=("Fox Hoodie",))
        self.assertNotIn("targets", self.store.load(), "off the wishlist: its target goes too")
        self.store.put_wishlists([{"store": "booth", "list": "Loved items", "products": [product("Hat", "Sold out")]}])
        with self.assertRaises(ValueError):   # (no price to set one in)
            self.store.set_target(self.key("Hat"), 100)
        self.store.path.write_text(json.dumps({"sets": self.store.load()["sets"], "targets": {
            self.key("Hat"): {"amount": "cheap", "currency": "JPY"}, "booth:elsewhere": {"amount": 5, "currency": "JPY"}}}), "utf-8")
        self.assertNotIn("targets", self.store.load(), "a damaged one, or one for a product on no wishlist, is dropped")


class JinxxyElsewhere(IsolatedTestCase):
    """A Jinxxy list can send you to a product on a site that isn't one of the stores: it keeps that page as its link,
    instead of showing No store link; one on a store Hoard knows is that store's, as before."""

    def test_kept_as_its_link(self):
        got = wishlists.jinxxy_products([
            {"url": "https://ko-fi.com/s/abc123?ref=jinxxy#top", "name": "Fox Tail", "creator": "Kitsu", "price": "5.00 USD"},
            {"url": "https://snowy.gumroad.com/l/flakes?ref=jinxxy", "name": "Flakes", "creator": "Snowy"},
            {"url": "https://jinxxy.com/kitsu/FoxEars", "name": "Fox Ears", "creator": "Kitsu"}])
        tail, flakes, ears = got
        self.assertEqual((tail["store"], tail.get("url"), tail["elsewhere"]), ("jinxxy", None, "https://ko-fi.com/s/abc123?ref=jinxxy"))
        self.assertEqual((flakes["store"], flakes["url"], flakes.get("elsewhere")), ("gumroad", "https://snowy.gumroad.com/l/flakes", None))
        self.assertEqual((ears["store"], ears["url"], ears.get("elsewhere")), ("jinxxy", "https://jinxxy.com/kitsu/FoxEars", None))
        kept = sets.clean_product(tail)
        self.assertEqual(kept["elsewhere"], "https://ko-fi.com/s/abc123?ref=jinxxy")

    def test_only_a_public_https_page(self):
        for bad in ("http://ko-fi.com/s/abc", "https://user:pw@ko-fi.com/s/abc", "https://ko-fi.com:8443/s/abc",
                    "https://127.0.0.1/s/abc", "https://localhost/s/abc", "https://printer.local/x", "https://[::1]/x",
                    "javascript:alert(1)", "https://" + "a" * 700 + ".com/"):
            with self.subTest(bad=bad):
                self.assertIsNone(sets.outside_link(bad))
                self.assertNotIn("elsewhere", sets.clean_product({"store": "jinxxy", "name": "X", "elsewhere": bad}))

    def test_never_shared(self):
        """A shared set's viewer opens only the stores' own pages: a page elsewhere stays in Hoard."""
        s = {"name": "Likes", "items": ["jinxxy:fox tail"],
             "products": {"jinxxy:fox tail": {"store": "jinxxy", "name": "Fox Tail", "elsewhere": "https://ko-fi.com/s/abc123"}}}
        code, count = sets.share_code(s)
        self.assertEqual(count, 1)
        self.assertNotIn("ko-fi", json.dumps(sets.from_code(code)))


class SavedPages(IsolatedTestCase):
    @needs("playwright")
    def test_each_stores_page(self):
        got = {r["filename"]: r for r in wishlists.from_saved_pages(saved("booth.html", "gumroad.html", "jinxxy-likes.html", "payhip.html"))}
        (booth,) = got["booth.html"]["lists"]
        self.assertEqual((booth["store"], booth["list"]), ("booth", "Loved items"))
        self.assertEqual([(p["name"], p["creator"], p["price"]["text"], p["url"]) for p in booth["products"]],
                         [("Fox Hoodie【5 avatars】", "Kitsu Studio", "1,500 JPY", "https://booth.pm/en/items/1001"),
                          ("Mochi Boots", "Mochi Works", "800 JPY", "https://booth.pm/en/items/1002")],
                         "not the recently viewed items above them, nor a picture's Loading...")
        self.assertTrue(booth["products"][0]["thumbnail"].endswith("/one_base_resized.jpg"), "the picture shown")
        (gum,) = got["gumroad.html"]["lists"]
        self.assertEqual(gum["list"], "Winter")
        self.assertEqual([(p["name"], p["url"], p["price"]["text"]) for p in gum["products"]],
                         [("Snow Cap", "https://mochi.gumroad.com/l/snowcap", "12.50 USD"),
                          ("Mittens", "https://kitsu.gumroad.com/l/mittens", "20.00 EUR+"),
                          ("Yuki Hair", "https://shiro.gumroad.com/l/yuki", "1,500 JPY")])
        # 5.2.1: a Jinxxy page, even saved, isn't read (whether Jinxxy allows that hasn't been said: stores/policy.py)
        self.assertNotIn("lists", got["jinxxy-likes.html"])
        self.assertIn("Jinxxy doesn't allow apps", got["jinxxy-likes.html"]["error"])
        (pay,) = got["payhip.html"]["lists"]
        self.assertEqual((pay["list"], pay["products"][0]["name"], pay["products"][0]["price"]["amount"]), ("citrus.example: Summer", "Citrus Hat", 5.0))

    def test_a_product_shown_by_a_video_gets_its_pages_picture(self):
        """Issue #212: a product whose first picture is a video had no picture, so its tile showed its initials and its
        wishlist's cover a gap. Its public page gives one (Open Graph), which Hoard takes instead. A Jinxxy product's
        page isn't read for one (5.2.1: stores/policy.py)."""
        page = ('<meta property="og:title" content="Tail Wag"><meta property="og:image" '
                'content="https://public-files.gumroad.com/aaa/tailwag.png">'
                '<video src="https://public-files.gumroad.com/aaa/tailwag.mp4"></video>')
        asked = []

        def fetch(url, hosts):
            asked.append(url)
            return (page, "text/html") if url.endswith("/tailwag") else None
        items = [{"store": "gumroad", "name": "Tail Wag", "url": "https://kitsu.gumroad.com/l/tailwag"},
                 {"store": "gumroad", "name": "Video Only", "url": "https://kitsu.gumroad.com/l/gone", "thumbnail": "https://public-files.gumroad.com/a/b.mp4"},
                 {"store": "gumroad", "name": "Has One", "url": "https://kitsu.gumroad.com/l/has", "thumbnail": "https://public-files.gumroad.com/a/has.png"},
                 {"store": "gumroad", "name": "Elsewhere", "elsewhere": "https://ko-fi.com/s/x"},
                 {"store": "jinxxy", "name": "Jinxxy's", "url": "https://jinxxy.com/kitsu/TailWag"}]
        self.assertEqual(wishlists.pictures_from_pages(items, fetch), 1)
        self.assertEqual(items[0]["thumbnail"], "https://public-files.gumroad.com/aaa/tailwag.png")
        self.assertTrue(sets.product_picture("gumroad", items[0]["thumbnail"]), "from Gumroad's own picture host, so it shows")
        self.assertEqual(items[1]["thumbnail"], "https://public-files.gumroad.com/a/b.mp4", "a page that can't be read: left as it was")
        self.assertEqual(asked, ["https://kitsu.gumroad.com/l/tailwag", "https://kitsu.gumroad.com/l/gone"],
                         "only those without a picture, and never Jinxxy's")
        self.assertNotIn("thumbnail", items[4])
        with mock.patch.object(safety, "_connect_public", lambda *a: self.fail("fetched")):   # (one saved before is shown)
            self.assertIsNone(library.fetch_picture("https://jinxxy-c.jinxxy-cdn.com/a/has.png", "https://jinxxy.com/"),
                              "nor a picture of Jinxxy's fetched")
        self.assertEqual(wishlists.pictures_from_pages([dict(items[0], thumbnail=None)] * 3, fetch, limit=2), 2)
        self.assertIsNone(wishlists.product("jinxxy", "Clip", thumbnail="https://jinxxy-c.jinxxy-cdn.com/a/clip.MP4?x=1").get("thumbnail"))
        self.assertIsNone(library.item("jinxxy", "9", name="Clip", thumbnail="https://jinxxy-c.jinxxy-cdn.com/a/clip.webm")["thumbnail"])

    def test_the_tags_creators_give_their_products(self):
        """Issue #206: the tags a product's creator gave it on its store's page: Booth's item JSON (and its category)
        and itch.io's Tags row, kept as Hoard keeps tags. Gumroad's and Payhip's pages show none. Jinxxy's page isn't
        read at all (5.2.1: stores/policy.py), though its reader still knows its page data's tags."""
        booth = {"name": "Fox Tail", "price": "¥ 600", "shop": {"name": "Kitsu"}, "images": [],
                 "tags": [{"name": "VRChat"}, {"name": "しっぽ"}, {"name": "VRChat"}, {"name": "#Fox, Tail"}],
                 "category": {"name": "3D Accessories", "parent": {"name": "3D Models"}}}
        jinxxy = ('<meta property="og:title" content="Fox Ears"><script>self.__next_f.push([1,"{\\"product\\":'
                  '{\\"name\\":\\"Fox Ears\\",\\"tags\\":[\\"furry\\",\\"face_tracking\\",\\"Quest\\"]}}"])</script>')
        itch = ('<meta property="og:title" content="Tail Pack"><table><tr><td>Category</td><td><a href="/x">Assets</a></td></tr>'
                '<tr><td>Tags</td><td><a href="https://itch.io/game-assets/tag-3d">3D</a>, <a href="/t">Low-poly</a>, '
                '<a href="/t">Tails &amp; Ears</a></td></tr></table>')
        pages = {"https://booth.pm/en/items/77.json": (json.dumps(booth), "application/json"),
                 "https://jinxxy.com/kitsu/FoxEars": (jinxxy, "text/html"),
                 "https://kitsu.itch.io/tail-pack": (itch, "text/html"),
                 "https://kitsu.gumroad.com/l/hat": ('<meta property="og:title" content="Hat">', "text/html")}
        asked = []
        fetch = lambda url, hosts: asked.append(url) or pages.get(url)   # noqa: E731
        got = {link: wishlists.from_product_page(link, fetch)["store_tags"] for link in
               ("https://booth.pm/en/items/77", "https://kitsu.itch.io/tail-pack", "https://kitsu.gumroad.com/l/hat")}
        self.assertEqual(got, {"https://booth.pm/en/items/77": ["vrchat", "しっぽ", "fox tail", "3d accessories", "3d models"],
                               "https://kitsu.itch.io/tail-pack": ["3d", "low-poly", "tails & ears"],
                               "https://kitsu.gumroad.com/l/hat": []})
        with self.assertRaisesRegex(wishlists.LinkError, "no longer reads Jinxxy's pages"):
            wishlists.from_product_page("https://jinxxy.com/kitsu/FoxEars", fetch)
        self.assertNotIn("https://jinxxy.com/kitsu/FoxEars", asked, "never asked for")
        self.assertEqual(wishlists.store_tags_in("jinxxy", jinxxy), ["furry", "face_tracking", "quest"])
        self.assertEqual(len(wishlists.store_tags_in("booth", {"tags": [{"name": f"t{n}"} for n in range(80)]})), 30, "30 at most")
        self.assertEqual(wishlists.store_tags_in("jinxxy", '"tags":[not json]'), [])

    def test_what_isnt_a_wishlist(self):
        (r,) = wishlists.from_saved_pages([("library.html", "<!-- saved from url=(0035)https://accounts.booth.pm/library -->"
                                                            "<html><body>Library</body></html>")])
        self.assertIn("isn't a wishlist page", r["error"])

    def test_a_page_saved_as_html_only_names_its_address(self):
        """An HTML-only save has no "saved from" line, so its <link rel="canonical"> says where it's from; a page full
        of half-made <link tags is read as quickly (CodeQL: a pattern for it that could take quadratic time)."""
        self.assertEqual(wishlists._canonical('<link rel="icon" href="https://x/i.png"><link rel="canonical" '
                                              'href="https://jinxxy.com/my/likes?page=2">'), "https://jinxxy.com/my/likes?page=2")
        self.assertEqual(wishlists._canonical('<link href="https://gumroad.com/wishlists/abc" rel="canonical">'),
                         "https://gumroad.com/wishlists/abc")
        self.assertEqual(wishlists._canonical('<link rel="canonical" href="http://x">'), "", "https only")
        start = time.monotonic()
        wishlists._canonical("<link" * 100_000)
        wishlists._canonical('<link=rel="canonical"' * 50_000)
        self.assertLess(time.monotonic() - start, 1.0)

    def test_a_long_list_saved_a_page_at_a_time(self):
        one = {"store": "booth", "list": "Loved items", "url": "u", "products": [product("A", "1 JPY"), product("B", "2 JPY")]}
        two = {"store": "booth", "list": "Loved items", "url": "u", "products": [product("B", "2 JPY"), product("C", "3 JPY")]}
        (both,) = wishlists.merge_lists([one, two])
        self.assertEqual([p["name"] for p in both["products"]], ["A", "B", "C"])


class BoothLinks(IsolatedTestCase):
    def test_an_items_english_page(self):
        """A Booth item's link that names no language (booth.pm/items/<id>, as 4.4.0 and the 5.0 betas kept a loved
        item's) doesn't open the item for everyone: it's its English page, kept, shared and shown. One that names
        a language, or is on its shop's own address, stays as it is."""
        for given, kept in (("https://booth.pm/items/7", "https://booth.pm/en/items/7"),
                            ("https://booth.pm/ja/items/7", "https://booth.pm/ja/items/7"),
                            ("https://booth.pm/en/items/7", "https://booth.pm/en/items/7"),
                            ("https://kitsu.booth.pm/items/7", "https://kitsu.booth.pm/items/7")):
            self.assertEqual(sets.product_link("booth", given), kept, given)
        stored = sets.SetStore.sanitize({"sets": [{"id": "ab", "name": "W", "kind": "wishlist", "items": ["booth:rusk"],
                                                   "source": {"store": "booth", "list": "Loved items"},
                                                   "products": {"booth:rusk": {"store": "booth", "name": "Rusk",
                                                                               "url": "https://booth.pm/items/7"}}}]})
        self.assertEqual(stored["sets"][0]["products"]["booth:rusk"]["url"], "https://booth.pm/en/items/7", "one kept from before")


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class PayhipInTheBrowser(IsolatedTestCase):
    """Issue #387: Payhip's pages read in Hoard's own browser, where its plain request is refused."""
    PRODUCT = '<html><head><title>Willow</title><meta property="og:title" content="Willow"></head><body>Willow</body></html>'
    CHECK = '<html><head><title>Attention Required! | Cloudflare</title></head><body><div id="cf-wrapper"></div></body></html>'

    def browse(self, pages: dict, fn):
        """fn(page) with each address answered from pages ({url: (status, html, where it sends you)}), nothing else."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context()

            def route(r):
                status, body, to = pages.get(r.request.url.split("?")[0], (404, "", None))
                if to:   # (sent on by the page itself: a redirect the route answers isn't routed again here)
                    r.fulfill(status=200, content_type="text/html", body=f'<script>location.replace("{to}")</script>')
                elif status:
                    r.fulfill(status=status, content_type="text/html; charset=utf-8", body=body)
                else:
                    r.abort()
            ctx.route("**/*", route)
            try:
                return fn(ctx)
            finally:
                browser.close()

    def test_only_the_stores_own_https_pages(self):
        from hoard.browser import Blocked, browser_page
        hosts = ("payhip.com", "www.payhip.com")
        pages = {"https://payhip.com/b/ADn4p": (200, self.PRODUCT, None),
                 "https://payhip.com/b/Away": (0, "", "https://elsewhere.example/b/Away"),
                 "https://elsewhere.example/b/Away": (200, self.PRODUCT, None),
                 "https://payhip.com/b/Check": (403, self.CHECK, None)}

        def run(ctx):
            page = ctx.new_page()
            got = browser_page(page, "https://payhip.com/b/ADn4p", hosts, 0)
            self.assertEqual(got[1], "text/html")
            self.assertIn('content="Willow"', got[0])
            self.assertIsNone(browser_page(page, "http://payhip.com/b/ADn4p", hosts, 0), "https only")
            self.assertIsNone(browser_page(page, "https://elsewhere.example/b/x", hosts, 0), "the store's own hosts only")
            self.assertIsNone(browser_page(page, "https://payhip.com/b/Away", hosts, 0), "nor where it sends you off them")
            with self.assertRaises(Blocked):
                browser_page(page, "https://payhip.com/b/Check", hosts, 0)
        self.browse(pages, run)

    def test_a_shops_sign_in_page_is_said_not_read_as_an_empty_wishlist(self):
        from hoard.stores import payhip
        cfg = {"payhip": {"shops": ["myshop.store"], "check_wait": 0}}
        pages = {"https://myshop.store/b-account/wishlists": (0, "", "https://myshop.store/auth/login"),
                 "https://myshop.store/auth/login": (200, "<html><body><form>Sign in</form></body></html>", None)}
        with self.assertRaisesRegex(payhip.WishlistsUnread, "sign-in page, not your wishlist, for myshop.store.*Import saved pages"):
            self.browse(pages, lambda ctx: wishlists.read_payhip(ctx, cfg, lambda m: None))


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class BoothPages(IsolatedTestCase):
    """Booth's loved items, 20 to a page: its page numbers are drawn by its script (an address with ?page=2 shows the
    first page again, so Hoard read only the first 20), and Hoard turns the pages with Booth's own arrow."""
    PAGE = """<html><body><main>
<div><button class="charcoal-tag-item" data-state="default"><span>all</span></button>
<button class="charcoal-tag-item" data-state="inactive"><span>uncategorized</span></button></div>
<div class="grid" id="grid"></div><div id="pager"></div>
<script>
const TOTAL = 45, PER = 20; let cur = 1;
function draw() {
  let h = '';
  for (let i = (cur - 1) * PER + 1; i <= Math.min(TOTAL, cur * PER); i++)
    h += `<div class="item-card-wrapper"><div class="pt-8"><a href="https://booth.pm/en/items/${5000 + i}"><span class="break-all">Item ${i}</span></a>` +
         `<a href="https://kitsu.booth.pm/"><div>Kitsu</div></a><div class="flex"><div>${i * 100} JPY</div></div></div></div>`;
  document.getElementById('grid').innerHTML = h;
  const pages = Math.ceil(TOTAL / PER);
  document.getElementById('pager').innerHTML = [...Array(pages).keys()].map(k =>
    `<div class="${k + 1 === cur ? 'text-primary400' : 'cursor-pointer'}">${k + 1}</div>`).join('') +
    (cur < pages ? '<div class="cursor-pointer flex"><pixiv-icon name="24/ArrowOpenRight">&gt;</pixiv-icon></div>' : '');
}
document.addEventListener('click', e => {   // a page is read a moment after it's chosen, and the address stays the same
  const a = e.target.closest('.cursor-pointer');
  if (a) setTimeout(() => { cur = a.querySelector('pixiv-icon') ? cur + 1 : +a.textContent; draw(); }, 300);
});
draw();
</script></main></body></html>"""

    def test_every_page_is_read(self):
        import re
        from playwright.sync_api import sync_playwright
        asked, said = [], []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            ctx = browser.new_context()

            def route(r):
                if r.request.url.startswith(wishlists.BOOTH_WISHES):
                    asked.append(r.request.url)
                    r.fulfill(status=200, content_type="text/html; charset=utf-8", body=self.PAGE)
                else:
                    r.abort()
            ctx.route("**/*", route)
            lists = wishlists.read_booth(ctx, {"request_delay": 0}, said.append)
            browser.close()
        (loved,) = lists
        self.assertEqual(loved["list"], "Loved items")
        self.assertEqual([x["name"] for x in loved["products"]], [f"Item {i}" for i in range(1, 46)], "all three pages, in order")
        self.assertTrue(all(re.fullmatch(r"https://booth\.pm/en/items/50\d\d", x["url"]) for x in loved["products"]))
        self.assertEqual(loved["products"][44]["price"]["amount"], 4500)
        self.assertIn("page 3: 45 items", said[-1])
        self.assertNotIn("page=", " ".join(asked), "the pages are turned, not asked for by address")


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class InHoard(IsolatedTestCase):
    def setUp(self):
        from hoard import config, library, server
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, tmp, True)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(tmp / "data")})
        env.start()
        self.addCleanup(env.stop)
        offline = mock.patch.object(wishlists, "read_store_page", lambda url, hosts: None)   # (no store's page is read)
        offline.start()
        self.addCleanup(offline.stop)
        (tmp / "dl").mkdir()
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(tmp / "dl"), "setup_done": True,
                                                      "ui": {"toured": True}}, lan=False)
        with self.srv.lib.lock:   # Mochi Boots is yours already
            self.srv.lib.data["items"] = [library.item("booth", "1002", name="Mochi Boots", creator="Mochi Works",
                                                       url="https://booth.pm/ja/items/1002")]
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

    def test_new_deals_first(self):
        """Issue #472: a wishlist's new deals (found cheaper this week) first, the latest first, each said to be one; the
        rest as they were, in the page's sort: an older sale, one with no earlier price, one unchanged. With a word to find
        typed, the same order of what's left."""
        import datetime
        from playwright.sync_api import sync_playwright
        days = lambda n: (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%SZ")  # noqa: E731
        store = sets.SetStore()
        names = ["Plain Scarf", "Old Sale Hat", "Fresh Deal Tail", "No Price Before", "Newest Deal Ears"]
        before = [product(n, "1,000 JPY") for n in names[:4]] + [product(names[4], "1,000 JPY")]
        store.put_wishlists([{"store": "booth", "list": "Deals", "products": before}], days(20))
        store.put_wishlists([{"store": "booth", "list": "Deals", "products": [
            product("Plain Scarf", "1,000 JPY"), product("Old Sale Hat", "700 JPY"), product("Fresh Deal Tail", "1,000 JPY"),
            product("No Price Before", "500 JPY"), product("Newest Deal Ears", "1,000 JPY")]}], days(10))
        store.put_wishlists([{"store": "booth", "list": "Deals", "products": [
            product("Plain Scarf", "1,000 JPY"), product("Old Sale Hat", "700 JPY"), product("Fresh Deal Tail", "800 JPY"),
            product("No Price Before", "500 JPY"), product("Newest Deal Ears", "1,000 JPY")]}], days(3))
        made = store.put_wishlists([{"store": "booth", "list": "Deals", "products": [
            product("Plain Scarf", "1,000 JPY"), product("Old Sale Hat", "700 JPY"), product("Fresh Deal Tail", "800 JPY"),
            product("No Price Before", "500 JPY"), product("Newest Deal Ears", "600 JPY")]}], days(1))["sets"][0]["id"]
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.entry_url().split("/#")[0] + f"/#store=Sets&set={made}")
            page.locator(".wishgroup .slot.ext").first.wait_for()
            order = lambda: [t.split("\n")[0] for t in page.locator('.wishgroup[data-fold="wish-buy"] .slot.ext .nm-t').all_inner_texts()]  # noqa: E731
            self.assertEqual(order(), ["Newest Deal Ears", "Fresh Deal Tail", "No Price Before", "Old Sale Hat", "Plain Scarf"],
                             "the deals, then the rest in the page's sort (by name)")
            self.assertEqual(page.locator(".deal-new").count(), 2)
            page.fill("#q", "deal")   # (a word to find: what's left, in the same order)
            page.wait_for_function("() => document.querySelectorAll('.wishgroup[data-fold=\"wish-buy\"] .slot.ext').length === 2")
            self.assertEqual(order(), ["Newest Deal Ears", "Fresh Deal Tail"])
            browser.close()
        self.assertEqual(errors, [])
        w = store.load()["sets"][0]
        self.assertEqual([w["products"][k]["name"] for k in w["items"]], names, "the list's own order is kept")

    def test_a_target_price(self):
        """Issue #457: Target on a wishlist product's tile: a target price, kept in its price's own currency and shown
        on the button (in gold once it costs that or less), and taken off by leaving it empty."""
        from playwright.sync_api import sync_playwright
        store = sets.SetStore()
        made = store.put_wishlists([{"store": "booth", "list": "Aims", "products": [product("Fox Hoodie", "1,200 JPY")]}])["sets"][0]["id"]
        key = next(iter(store.load()["sets"][0]["products"]))
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.entry_url().split("/#")[0] + f"/#store=Sets&set={made}")
            aim = page.locator(".slot.ext", has_text="Fox Hoodie").locator("[data-setx=target]")
            aim.wait_for()
            self.assertEqual(aim.inner_text(), "Target")

            def keep(typed, asked=False):
                aim.click()
                dlg = page.locator("dialog[open]")
                dlg.locator("input").fill(typed)
                with page.expect_response(lambda r: r.url.endswith("/api/sets") and r.request.method == "POST"):
                    dlg.locator("footer .primary").click()
                    if asked:   # (at what it costs now or more: asked first, as a slip like 12.345 for 12,345 would be)
                        page.locator("dialog[open]", has_text="is already met").locator("footer .primary").click()
                page.locator("dialog[open]").wait_for(state="detached")
            keep("1,000")
            self.assertEqual(store.load()["targets"], {key: {"amount": 1000.0, "currency": "JPY"}}, "in its price's currency")
            page.locator(".ext-target.set").wait_for()
            self.assertIn("1,000", aim.inner_text())
            self.assertEqual(page.locator(".ext-target.met").count(), 0, "it costs more than that")
            keep("1500", asked=True)
            page.locator(".ext-target.met").wait_for()   # (it costs that or less now)
            keep("")
            page.locator(".ext-target:not(.set)").wait_for()
            self.assertNotIn("targets", store.load(), "empty: taken off")
            browser.close()
        self.assertEqual(errors, [])

    def test_import_and_show(self):
        got = self.api("/api/wishlists/import", {"files": [{"filename": n, "content": c} for n, c in saved("booth.html", "gumroad.html")]
                                                 + [{"filename": "notes.html", "content": "<p>hello</p>"}]})
        self.assertEqual(got["lists"], 2)
        self.assertIn("isn't a wishlist page", got["pages"][2]["error"])
        wish = next(s for s in got["sets"] if s["name"] == "Booth: Loved items")
        self.assertEqual((wish["kind"], wish["source"]), ("wishlist", {"store": "booth", "list": "Loved items"}))
        boots = next(i for i in wish["items"] if i["name"] == "Mochi Boots")
        self.assertTrue(boots["owned"], "yours already: in your library")
        # read again, cheaper: what it was shows
        page = saved("booth.html")[0][1].replace("1,500 JPY", "1,200 JPY")
        self.api("/api/wishlists/import", {"files": [{"filename": "booth.html", "content": page}]})
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.entry_url().split("/#")[0] + "/#store=Sets")
            page.locator(".wish-h").wait_for()
            tile = page.locator(".settile", has_text="Booth: Loved items")
            self.assertIn("1 yours already", tile.inner_text())
            self.assertIn("1 cheaper than before", tile.inner_text())
            self.assertEqual(page.locator(".settile", has_text="Gumroad: Winter").count(), 1)
            tile.click()
            page.locator(".sethead").wait_for()
            self.assertIn("Your wishlist from Booth (Loved items)", page.locator(".sethead").inner_text())
            hoodie = page.locator(".slot.ext", has_text="Fox Hoodie")
            self.assertEqual(hoodie.locator(".price.down").inner_text(), "1,200 JPY")
            self.assertEqual(" ".join(hoodie.locator(".was").inner_text().split()), "was 1,500 JPY", "struck through, read as was")
            # Issue #451: converted to your currency, that's the badge you read first, the store's price beside it, smaller
            page.route("**/api/wishlists/rates*", lambda route: route.fulfill(
                status=200, content_type="application/json", body=json.dumps({"base": "USD", "rates": {"USD": 1, "JPY": 150}})))
            page.locator("[data-wishconvert]").select_option("USD")
            page.locator(".slot.ext", has_text="Fox Hoodie").locator(".store-price").wait_for()
            hoodie = page.locator(".slot.ext", has_text="Fox Hoodie")
            self.assertEqual(hoodie.locator(".price.down").inner_text(), "≈ $8")
            self.assertEqual(hoodie.locator(".store-price").inner_text(), "1,200 JPY")
            size = lambda sel: float(hoodie.locator(sel).evaluate("e => parseFloat(getComputedStyle(e).fontSize) * (getComputedStyle(e).fontWeight / 400)"))  # noqa: E731
            self.assertGreater(size(".price"), size(".store-price"), "yours larger and bolder than the store's")
            self.assertEqual(page.locator('details[data-fold="wish-yours"] .nm-t').all_inner_texts(), ["Mochi Boots"],
                             "yours: under Yours already")
            self.assertEqual(page.locator(".slot.wanted", has_text="Mochi Boots").count(), 0, "not one to buy")
            browser.close()
        self.assertEqual(errors, [])

    def test_groups_tags_prices_and_links(self):
        """A wishlist open: what isn't yours yet and what is, in two groups that fold away (and stay folded), in the
        page's sort; the filters beside it are its own: its suggested tags, from the words its names share, your tags
        on what you have, and its creators; a price range above it narrows it down too, in one currency; and
        products are added by their links."""
        from hoard import server
        from hoard.tags import tag_key
        sets.SetStore().put_wishlists([{"store": "booth", "list": "Loved items", "url": "u", "products": [
            product("Fox Hoodie", "1,200 JPY"), product("Fox Ears", "800 JPY", creator="Ash Atelier"),
            product("Wolf Hoodie", "3,000 JPY"), product("Mochi Boots", "500 JPY", id_="1002"),
            product("Snow Cap", "12.50 USD", "gumroad", creator="")]}])
        self.api("/api/tags", {"action": "assign", "keys": [tag_key("booth", "Mochi Boots")], "add": ["boots"]})
        page_json = json.dumps({"name": "Fox Tail", "price": "¥ 600", "shop": {"name": "Mochi Works"}, "images": []})
        from playwright.sync_api import sync_playwright
        with mock.patch.object(server, "read_store_page", lambda url, hosts: (page_json, "application/json")), sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.entry_url().split("/#")[0] + "/#store=Sets")
            self.assertIn("Sets and Wishlists", page.locator('#storeSeg [data-store="Sets"]').inner_text())
            page.locator(".settile", has_text="Booth: Loved items").wait_for()
            self.assertEqual(page.locator("#count").inner_text(), "0 sets and 1 wishlist", "as the tab counts them")
            page.locator(".settile", has_text="Booth: Loved items").click()
            buy, yours = page.locator('details[data-fold="wish-buy"]'), page.locator('details[data-fold="wish-yours"]')
            buy.wait_for()
            self.assertEqual(buy.locator(".slot.ext").count(), 4)
            self.assertEqual(yours.locator(".nm-t").all_inner_texts(), ["Mochi Boots"], "yours already: in its own group")
            self.assertEqual(page.locator("#grid .slot").count(), 0, "a wishlist's products are all in its groups")
            # the page's sort: Recently added keeps the list's own order; Creator, those with none last
            page.select_option("#sort", "added")
            self.assertEqual(buy.locator(".nm-t").all_inner_texts(), ["Fox Hoodie", "Fox Ears", "Wolf Hoodie", "Snow Cap"])
            page.select_option("#sort", "creator")
            self.assertEqual(buy.locator(".nm-t").all_inner_texts(), ["Fox Ears", "Fox Hoodie", "Wolf Hoodie", "Snow Cap"])
            page.select_option("#sort", "name")
            self.assertEqual(buy.locator(".nm-t").all_inner_texts(), ["Fox Ears", "Fox Hoodie", "Snow Cap", "Wolf Hoodie"])
            # its creators, beside it
            self.assertEqual(page.locator("#creators button").evaluate_all("l => l.map(b => b.dataset.creator + ' ' + b.querySelector('.n').textContent)"),
                             ["Ash Atelier 1", "Kitsu 2", "Mochi Works 1"], "its own, with how many (none for one without)")
            page.click('#creators [data-creator="Kitsu"]')
            self.assertEqual(buy.locator(".nm-t").all_inner_texts(), ["Fox Hoodie", "Wolf Hoodie"])
            self.assertEqual(yours.locator(".nm-t").count(), 0, "Mochi Works' boots aren't Kitsu's")
            page.click('#status [data-clear="creator"]')
            self.assertEqual(buy.locator(".slot.ext").count(), 4)
            self.assertEqual(page.locator(".wish-tags").count(), 0, "no tags above it: they're beside it")
            # your tags on what you have
            page.click('#myTags [data-tag="boots"]')
            self.assertEqual(yours.locator(".nm-t").all_inner_texts(), ["Mochi Boots"])
            self.assertEqual(buy.locator(".slot.ext").count(), 0)
            page.click('#myTags [data-tag="boots"]')
            yours.locator("summary").click()
            page.wait_for_function("() => !document.querySelector('details[data-fold=\"wish-yours\"]').open")
            # its suggested tags: words several names share
            tags = page.locator("#tags .chip")
            self.assertIn("hoodie2", tags.evaluate_all("l => l.map(b => b.textContent)"))
            page.click('#tags [data-tag="fox"]')
            self.assertEqual(sorted(buy.locator(".nm-t").all_inner_texts()), ["Fox Ears", "Fox Hoodie"])
            self.assertEqual(page.locator("#creators button").evaluate_all("l => l.map(b => b.dataset.creator + ' ' + b.querySelector('.n').textContent)"),
                             ["Ash Atelier 1", "Kitsu 1"], "the creators of what the tag leaves")
            # a price range, in one of its currencies (the one most of its prices are in, to begin with)
            page.fill('[data-wish="min"]', "1000")
            self.assertEqual(buy.locator(".nm-t").all_inner_texts(), ["Fox Hoodie"])
            self.assertEqual(page.locator("#creators button").evaluate_all("l => l.map(b => b.dataset.creator)"), ["Kitsu"],
                             "beside it, too")
            page.click('[data-setx="wclear"]')
            self.assertEqual(sorted(buy.locator(".nm-t").all_inner_texts()), ["Fox Ears", "Fox Hoodie"], "Clear: the price range")
            page.click('#tags [data-tag="fox"]')
            self.assertEqual(buy.locator(".slot.ext").count(), 4)
            page.select_option('[data-wish="cur"]', "USD")
            page.fill('[data-wish="max"]', "20")
            self.assertEqual(buy.locator(".nm-t").all_inner_texts(), ["Snow Cap"])
            page.click('[data-setx="wclear"]')
            # back to every set: the wishlist goes with it (its groups stayed below the sets, after a filter), and so do
            # the tags chosen in it
            page.click('[data-setx="back"]')
            page.locator(".settile", has_text="Booth: Loved items").wait_for()
            self.assertEqual(page.locator("#setMore .wishgroup, #setMore .wishbar").count(), 0, "nothing of the wishlist left")
            self.assertEqual(page.locator('#status [data-clear="tag"]').count(), 0, "its tag isn't a filter anymore")
            page.locator(".settile", has_text="Booth: Loved items").click()
            buy.wait_for()
            # more to add, found in the browser (issue #187): Nexyy or a store's own search, with your words, in one
            # slim row: where to search them, chosen, and Search (how to add what's found folded away under it)
            page.fill("[data-wishfind]", "fox tail")
            where = page.locator("[data-wishfindon] option").all_inner_texts()
            self.assertEqual(where, ["Every store, on Nexyy", "Booth", "Gumroad", "Jinxxy", "itch.io"])
            search = page.locator("#setView a[data-findon]")
            self.assertEqual(search.count(), 1, "one Search, not a button for each site")
            self.assertEqual([search.get_attribute("href"), search.get_attribute("target")],
                             ["https://nexyy.com/browse?q=fox%20tail", "_blank"])
            page.select_option("[data-wishfindon]", "jinxxy")
            self.assertEqual(search.get_attribute("href"), "https://jinxxy.com/market/browse?search_query=fox%20tail",
                             "#245: search_query, which Jinxxy reads")
            self.assertTrue(page.locator("details.wish-help").is_visible())
            self.assertFalse(page.locator("details.wish-help p").first.is_visible(), "how to add what's found: folded away")
            # added by its link: the one Nexyy gave (its ?ref=nexyy left off)
            page.click('[data-setx="addlinks"]')
            page.fill("#addLinks", "https://booth.pm/en/items/4242?ref=nexyy")
            page.locator("dialog.hd button[value=yes]").click()
            buy.locator(".slot.ext", has_text="Fox Tail").wait_for()
            self.assertEqual(buy.locator(".slot.ext", has_text="Fox Tail").locator(".ext-price .price").inner_text(), "¥ 600",
                             "its price, as a badge")
            # taken off again: a button that says so, and asked first (issue #213)
            tail = buy.locator(".slot.ext", has_text="Fox Tail")
            self.assertEqual(tail.locator(".ext-out").get_attribute("aria-label"), "Take Fox Tail off this wishlist")
            tail.locator(".ext-out").click()
            sure = page.locator("#askDialog[open]")
            self.assertIn("Take Fox Tail off this wishlist?", sure.inner_text())
            sure.locator('button[value="no"]').click()
            self.assertEqual(tail.count(), 1, "Cancel: still on it")
            tail.locator(".ext-out").click()
            sure.locator('button[value="yes"]').click()
            tail.wait_for(state="detached")
            # folded stays folded, next time too
            page.reload()
            page.locator('details[data-fold="wish-buy"]').wait_for()
            self.assertFalse(page.locator('details[data-fold="wish-yours"]').evaluate("d => d.open"))
            browser.close()
        self.assertEqual(errors, [])

    def test_a_wishlists_filters_are_its_own(self):
        """The filters beside a wishlist count its products under its own price range, never the last one's; and a
        tag chosen elsewhere doesn't carry into it, even coming back to it after a reload on a set (issue #180)."""
        sets.SetStore().put_wishlists([
            {"store": "booth", "list": "Loved items", "url": "u", "products": [
                product("Fox Hoodie", "1,200 JPY"), product("Fox Ears", "800 JPY", creator="Ash Atelier"),
                product("Wolf Hoodie", "3,000 JPY"), product("Snow Cap", "500 JPY")]},
            {"store": "gumroad", "list": "Winter", "url": "w", "products": [
                product("Scarf", "12.00 USD", "gumroad", creator="Snow Co"), product("Mittens", "8.00 USD", "gumroad", creator="Snow Co")]}])
        made = sets.SetStore().change({"action": "create", "name": "Rusk, winter", "items": ["booth:rusk"]},
                                      lambda key: {"store": "booth", "name": "Rusk", "creator": "Kitsu", "url": "https://booth.pm/ja/items/1"})["made"]
        ids = {s["name"]: s["id"] for s in sets.SetStore().load()["sets"]}
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            base = self.srv.entry_url().split("/#")[0]
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(base + "/#store=Sets")
            page.locator(".settile", has_text="Booth: Loved items").click()
            page.locator('details[data-fold="wish-buy"]').wait_for()
            page.fill('[data-wish="min"]', "1000")
            page.click('[data-setx="back"]')
            page.locator(".settile", has_text="Gumroad: Winter").click()
            page.locator('details[data-fold="wish-buy"] .nm-t', has_text="Scarf").wait_for()
            self.assertEqual(page.locator("#creators button").evaluate_all("l => l.map(b => b.dataset.creator + ' ' + b.querySelector('.n').textContent)"),
                             ["Snow Co 2"], "its own creators, not none for the last one's price range")
            # a tag chosen on a set, the page reloaded there, then Back to a wishlist: the tag stays with the set
            page.goto(base + f"/#store=Sets&set={ids['Booth: Loved items']}")
            page.locator('details[data-fold="wish-buy"]').wait_for()
            page.goto(base + f"/#store=Sets&set={made}&tags=fox")
            page.reload()
            page.locator(".sethead h2", has_text="Rusk, winter").wait_for()
            page.go_back()
            page.locator(".sethead h2", has_text="Booth: Loved items").wait_for()
            buy = page.locator('details[data-fold="wish-buy"]')
            buy.locator(".nm-t", has_text="Wolf Hoodie").wait_for()
            self.assertEqual(buy.locator(".slot.ext").count(), 4)
            self.assertEqual(page.locator('#status [data-clear="tag"]').count(), 0)
            browser.close()
        self.assertEqual(errors, [])

    def test_a_product_on_another_site_links_there(self):
        """A Jinxxy list's product on a site that isn't one of the stores: Buy on that site, to its page, not No
        store link."""
        sets.SetStore().put_wishlists([{"store": "jinxxy", "list": "Likes", "url": "u", "products": wishlists.jinxxy_products([
            {"url": "https://ko-fi.com/s/abc123", "name": "Fox Tail", "creator": "Kitsu", "price": "5.00 USD"},
            {"url": "https://jinxxy.com/kitsu/FoxEars", "name": "Fox Ears", "creator": "Kitsu", "price": "3.00 USD"}])}])
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.entry_url().split("/#")[0] + "/#store=Sets")
            page.locator(".settile", has_text="Jinxxy: Likes").click()
            tail = page.locator(".slot.ext", has_text="Fox Tail")
            tail.wait_for()
            self.assertEqual(tail.locator(".ext-main").get_attribute("href"), "https://ko-fi.com/s/abc123")
            self.assertIn("Buy on ko-fi.com", tail.locator(".ext-what").inner_text())
            self.assertIn("ko-fi.com", tail.locator(".cr").inner_text())
            self.assertIn("Buy on Jinxxy", page.locator(".slot.ext", has_text="Fox Ears").locator(".ext-what").inner_text())
            self.assertEqual(page.locator(".ext-what", has_text="No store link").count(), 0)
            browser.close()
        self.assertEqual(errors, [])

    def test_a_list_read_again_shows_without_opening_it_again(self):
        """Read it again brought a wishlist up to date, but the page kept showing it as it was, until something else
        (making a new list) made it read the sets again. When the read ends, the page reads them again."""
        from hoard import jobs
        first = [{"store": "gumroad", "list": "Winter", "url": "u", "products": [product("Snow Cap", "12.50 USD", "gumroad")]}]
        sets.SetStore().put_wishlists(first)
        again = [{**first[0], "products": first[0]["products"] + [product("Snow Boots", "20 USD", "gumroad")]}]

        class Ctx:
            def close(self):
                pass
        from playwright.sync_api import sync_playwright
        with mock.patch.object(jobs, "reachable", lambda s: True), mock.patch.object(jobs, "launch", lambda *a: Ctx()), \
                mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.dict(wishlists.READERS, {"gumroad": lambda ctx, cfg, progress: time.sleep(1) or again}), \
                sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.entry_url().split("/#")[0] + "/#store=Sets")
            page.locator(".settile", has_text="Gumroad: Winter").click()
            page.locator(".slot.ext", has_text="Snow Cap").wait_for()
            self.assertEqual(page.locator(".slot.ext", has_text="Snow Boots").count(), 0)
            page.click("[data-setx=reread]")
            page.locator(".slot.ext", has_text="Snow Boots").wait_for(timeout=15000)   # (no reload, no new list)
            self.assertIn("2 products", page.locator(".sethead").inner_text())
            browser.close()
        self.assertEqual(errors, [])

    def test_read_from_the_stores(self):
        self.assertEqual(self.api("/api/wishlists/read", {"stores": []})["status"], 400)
        lists = [{"store": "gumroad", "list": "Winter", "url": "u", "products": [product("Snow Cap", "12.50 USD", "gumroad")]}]
        from hoard import jobs

        class Ctx:
            def close(self):
                pass
        with mock.patch.object(jobs, "reachable", lambda s: True), mock.patch.object(jobs, "launch", lambda *a: Ctx()), \
                mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.dict(wishlists.READERS, {"gumroad": lambda ctx, cfg, progress: lists,
                                                    "booth": mock.Mock(side_effect=jobs.NotLoggedIn())}):
            self.assertIn(self.api("/api/wishlists/read", {"stores": ["gumroad", "booth"]})["started"], ("started", "queued"))
            for _ in range(200):
                if not self.srv.jobs.state["running"] and self.srv.jobs.history:
                    break
                time.sleep(0.05)
        done = self.srv.jobs.history[0]
        self.assertEqual(done["task"], "wishlists")
        self.assertIn("1 wishlist read, except Booth's", done["message"])
        self.assertIn("Not signed in to Booth", done["message"])
        self.assertEqual([s["name"] for s in sets.SetStore().load()["sets"]], ["Gumroad: Winter"])

    def test_a_payhip_page_cloudflare_refuses_is_read_in_hoards_browser(self):
        """Issue #387: Payhip's pages are behind Cloudflare, which answers Hoard's plain request with its own page
        (HTTP 403). The link is read in Hoard's browser for Payhip instead, as a task, and added from there."""
        from hoard import jobs, server
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})["made"]
        cloudflare = ("<!DOCTYPE html><html><head><title>Attention Required! | Cloudflare</title></head>"
                      "<body><div id=\"cf-wrapper\">Sorry, you have been blocked</div></body></html>", "text/html")
        product = ('<html><head><meta property="og:title" content="Willow - A Wickerbeast Halloween Edit">'
                   '<meta property="og:image" content="https://payhip.com/cdn-cgi/image/willow.png">'
                   '<meta property="og:site_name" content="Tor-Tal Chaos">'
                   '<meta property="product:price:amount" content="15.00">'
                   '<meta property="product:price:currency" content="USD"></head></html>', "text/html")
        read = []

        class Ctx:
            def new_page(self):
                return object()

            def close(self):
                pass

        def in_browser(page, url, hosts, wait, said):
            read.append((url, hosts))
            return product
        with mock.patch.object(server, "read_store_page", lambda url, hosts: cloudflare), \
                mock.patch.object(jobs, "launch", lambda *a: Ctx()), mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.object(jobs, "browser_page", in_browser):
            got = self.api("/api/sets", {"action": "add-links", "id": made, "links": ["https://payhip.com/b/ADn4p"]})
            self.assertEqual(got["links"], [{"link": "https://payhip.com/b/ADn4p", "browser": True}])
            self.assertIn(got["job"], ("started", "queued"))
            for _ in range(200):
                if not self.srv.jobs.state["running"] and self.srv.jobs.history:
                    break
                time.sleep(0.05)
        done = self.srv.jobs.history[0]
        self.assertEqual((done["task"], done["message"]), ("links", "Added 1 product."))
        self.assertEqual(read, [("https://payhip.com/b/ADn4p", ("payhip.com", "www.payhip.com"))], "from Payhip's own site only")
        view = next(s for s in self.api("/api/sets")["sets"] if s["id"] == made)
        (added,) = view["items"]
        self.assertEqual((added["name"], added["creator"], added["price"]["amount"]),
                         ("Willow - A Wickerbeast Halloween Edit", "Tor-Tal Chaos", 15.0))
        self.assertTrue(wishlists.refused_page(cloudflare[0]))
        self.assertFalse(wishlists.refused_page(product[0]))

    def test_a_long_list_of_links_at_each_stores_pace(self):
        """Beta testers: a long list of Gumroad links pasted at once met Cloudflare's check. Each store's pages are
        read at its own pace (Hoard's request delay apart, a second at least; another store's in between don't wait)."""
        waits = []
        with mock.patch.object(wishlists, "pause", lambda s: waits.append(round(s, 1))):
            wishlists._LAST_READ.clear()
            for link in ("https://kitsu.gumroad.com/l/a", "https://kitsu.gumroad.com/l/b", "https://booth.pm/en/items/1",
                         "https://kitsu.gumroad.com/l/c", "not a link"):
                wishlists.pace_store(link, 1.0)
        self.assertEqual(waits, [1.0, 2.0], "the second Gumroad page a second after the first, the third a second after that")

    def test_refused_pages_of_two_stores_are_read_in_their_browsers_at_the_end(self):
        """A page Gumroad's Cloudflare refuses is read in Hoard's browser for Gumroad, as Payhip's is (#387), in a window
        you can see (a check there waits for you). Add products by link's turns only say which were refused (later),
        and the page asks for them all at once at the end: a task for each store."""
        from hoard import jobs, server
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})["made"]
        cloudflare = ("<html><head><title>Just a moment...</title></head><body><div id=\"cf-wrapper\"></div></body></html>", "text/html")
        launched = []

        class Ctx:
            def new_page(self):
                return object()

            def close(self):
                pass

        def launch(p, cfg, headless, store):
            launched.append((store, headless))
            return Ctx()

        def in_browser(page, url, hosts, wait, said):
            return (f'<html><head><meta property="og:title" content="{url.rsplit("/", 1)[1]}">'
                    '<meta property="og:site_name" content="Kitsu"></head></html>', "text/html")
        links = ["https://kitsu.gumroad.com/l/FoxTail", "https://payhip.com/b/AbC12?from=" + "x" * 300]   # (one long: whole)
        with mock.patch.object(server, "read_store_page", lambda url, hosts: cloudflare), mock.patch.object(wishlists, "pause", lambda s: None), \
                mock.patch.object(jobs, "launch", launch), mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.object(jobs, "browser_page", in_browser), mock.patch.object(jobs, "pause", lambda s: None):
            got = self.api("/api/sets", {"action": "add-links", "id": made, "links": links, "later": True})
            self.assertEqual(got["links"], [{"link": x, "refused": True} for x in links], "said, not read yet")
            self.assertNotIn("job", got)
            got = self.api("/api/sets", {"action": "read-in-browser", "id": made, "links": links})
            self.assertEqual([x.get("browser") for x in got["links"]], [True, True])
            for _ in range(300):
                if not self.srv.jobs.state["running"] and len(self.srv.jobs.history) >= 2:
                    break
                time.sleep(0.05)
        self.assertEqual(sorted(launched), [("gumroad", False), ("payhip", False)], "each store's browser, in a window you can see")
        view = next(s for s in self.api("/api/sets")["sets"] if s["id"] == made)
        self.assertEqual(sorted(x["name"] for x in view["items"]), ["AbC12", "FoxTail"])

    def test_a_jinxxy_link_is_kept_as_a_link_for_you_to_fill_in(self):
        """Beta testers: a Jinxxy link pasted into Add products by link was refused. It's kept now, as a link named from
        its address, with no price or picture: Hoard never asks Jinxxy for its page. Fill in takes its name, creator,
        price and a picture from your disk, as its page shows them in your browser. Only such a product is filled in
        by hand."""
        import base64
        import urllib.request
        from hoard import server, sets
        from tests.test_sets import PNG_4x3

        def never(*a, **k):
            raise AssertionError("Jinxxy's page was asked for")
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})["made"]
        with mock.patch.object(server, "read_store_page", never), mock.patch.object(wishlists, "read_store_page", never), \
                mock.patch("hoard.safety.PublicPages._get", never):
            got = self.api("/api/sets", {"action": "add-links", "id": made, "links": ["jinxxy.com/MochiWorks/fox-tail-v2"]})
        link = "https://jinxxy.com/MochiWorks/fox-tail-v2"
        self.assertEqual(got["links"], [{"link": link, "added": "Fox tail v2", "bookmark": True}])
        view = lambda: next(s for s in self.api("/api/sets")["sets"] if s["id"] == made)["items"]   # noqa: E731
        it = view()[0]
        self.assertEqual((it["name"], it["creator"], it["url"], it.get("price"), it["pic"], it.get("bookmark")),
                         ("Fox tail v2", "MochiWorks", link, None, None, True))
        picture = "data:image/png;base64," + base64.b64encode(PNG_4x3).decode()
        done = self.api("/api/sets", {"action": "details", "id": made, "key": it["key"], "name": "Fox Tail",
                                      "creator": "Mochi Works", "price": "1,200 JPY", "image": picture})
        self.assertNotIn("status", done)
        it = view()[0]
        self.assertEqual((it["name"], it["creator"], it["url"], it["price"]["amount"], it["price"]["currency"]),
                         ("Fox Tail", "Mochi Works", link, 1200.0, "JPY"))
        self.assertRegex(it["pic"], r"^/setcover/[0-9a-f]+/[0-9a-f]{8}\.png$")
        with urllib.request.urlopen(self.srv.entry_url().split("/#")[0] + it["pic"] + "?k=" + self.srv.key) as r:
            self.assertEqual((r.status, r.headers["Content-Type"]), (200, "image/png"))
        first = sets.pictures_dir() / f"{made}-{it['pic'].rsplit('/', 1)[1]}"
        self.assertTrue(first.is_file())
        self.api("/api/sets", {"action": "details", "id": made, "key": it["key"], "image": None, "price": ""})
        it = view()[0]
        self.assertEqual((it["name"], it["pic"], it.get("price")), ("Fox Tail", None, None), "taken off; the rest stays")
        self.assertFalse(first.exists(), "a picture taken off is deleted")
        self.assertEqual(self.api("/api/sets", {"action": "details", "id": made, "key": it["key"], "price": "soon"})["status"], 400)
        sets.SetStore().add_products(made, [wishlists.product("booth", "Snow Cap", id_="77", url="https://booth.pm/en/items/77")])
        cap = next(x["key"] for x in view() if x["name"] == "Snow Cap")
        self.assertEqual(self.api("/api/sets", {"action": "details", "id": made, "key": cap, "name": "Mine"})["status"], 400,
                         "a product whose page Hoard reads isn't filled in by hand")

    def test_a_filled_in_link_keeps_what_you_gave_it(self):
        """A product kept as its link: renamed by Fill in, its target price, your 18+ mark and your tags go with it to
        its new name; pasting its link again leaves what you filled in as it is; and two creators' products of the
        same name are both kept, the second named with its creator."""
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})["made"]
        got = self.api("/api/sets", {"action": "add-links", "id": made,
                                     "links": ["https://jinxxy.com/Mochi/fox-tail", "https://jinxxy.com/Kitsu/fox-tail"]})
        self.assertEqual([x["added"] for x in got["links"]], ["Fox tail", "Fox tail by Kitsu"], "both kept")
        view = lambda: {x["url"]: x for x in next(s for s in self.api("/api/sets")["sets"] if s["id"] == made)["items"]}   # noqa: E731
        mochi = view()["https://jinxxy.com/Mochi/fox-tail"]
        self.api("/api/sets", {"action": "details", "id": made, "key": mochi["key"], "price": "1,200 JPY"})
        self.api("/api/sets", {"action": "price-target", "key": mochi["key"], "amount": 900})
        self.api("/api/marks", {"kind": "adult", "keys": [mochi["key"]], "on": True})
        self.api("/api/tags", {"action": "assign", "keys": [mochi["key"]], "add": ["tail"]})
        self.api("/api/sets", {"action": "details", "id": made, "key": mochi["key"], "name": "Fox Tail Deluxe"})
        it = view()["https://jinxxy.com/Mochi/fox-tail"]
        self.assertNotEqual(it["key"], mochi["key"])
        self.assertEqual((it["name"], it["price"]["amount"], it["target"]["amount"], it["adult"]), ("Fox Tail Deluxe", 1200.0, 900.0, True))
        from hoard.tags import TagStore
        self.assertEqual(TagStore().load()["items"].get(it["key"]), ["tail"], "your tags of it, under its new name")
        self.assertNotIn(mochi["key"], TagStore().load()["items"])
        again = self.api("/api/sets", {"action": "add-links", "id": made, "links": ["https://jinxxy.com/Mochi/fox-tail"]})
        self.assertEqual(again["links"][0]["added"], "Fox Tail Deluxe")
        it = view()["https://jinxxy.com/Mochi/fox-tail"]
        self.assertEqual((it["name"], it["price"]["amount"], len(view())), ("Fox Tail Deluxe", 1200.0, 2), "as you filled it in")

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_fill_in_and_18_on_a_wishlists_tile(self):
        """On the wishlist, a product kept as its link says Hoard knows only its link, with Fill in...; and any product
        on a wishlist you don't own can be marked 18+ (and back), as in the library (beta testers asked for it)."""
        from playwright.sync_api import sync_playwright
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})["made"]
        self.api("/api/sets", {"action": "add-links", "id": made, "links": ["https://jinxxy.com/MochiWorks/fox-tail"]})
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.locator("#grid .slot").first.wait_for()
            page.evaluate("id => showSet(id)", made)
            tile = page.locator(".slot.ext", has_text="Fox tail")
            tile.locator(".ext-fill", has_text="Hoard knows only its link.").wait_for()
            tile.locator("[data-setx=fill]").click()
            page.fill("#fillName", "Fox Tail")
            page.fill("#fillPrice", "$5")
            page.locator("dialog.hd button[value=yes]").click()
            tile = page.locator(".slot.ext", has_text="Fox Tail")
            tile.locator(".ext-price", has_text="5").wait_for()
            mark = tile.locator("[data-setx=adult]")
            self.assertEqual(mark.get_attribute("aria-pressed"), "false")
            mark.click()
            page.locator(".slot.ext.adult", has_text="Fox Tail").wait_for()
            self.assertEqual(tile.locator("[data-setx=adult]").get_attribute("aria-pressed"), "true")
            tile.locator("[data-setx=adult]").click()
            page.wait_for_function("() => !document.querySelector('.slot.ext.adult')")
            browser.close()
        self.assertEqual(errors, [])
    def test_only_cloudflares_check_sends_a_gumroad_page_to_hoards_browser(self):
        """Gumroad's page is read in Hoard's browser only when Cloudflare's check answered for it (HTTP 403 marked
        cf-mitigated: challenge, which PublicPages gives to the readers that ask): one that's gone (404) says its page
        couldn't be read, as it did. Payhip's refusal is no page at all, as before. A store whose pages the signed
        policy has Hoard leave alone isn't read in Hoard's browser either."""
        from hoard.safety import PublicPages
        from hoard.stores import policy

        class Answer:
            def __init__(self, status, said):
                self.status, self.said = status, said

            def getheader(self, name, default=None):
                return self.said.get(name.lower(), default)
        check = (b"<html><head><title>Just a moment...</title></head></html>", "text/html")
        for asks, status, said, want in ((True, 403, {"cf-mitigated": "challenge"}, check), (True, 404, {}, None),
                                         (True, 403, {}, None), (False, 403, {"cf-mitigated": "challenge"}, None)):
            with self.subTest(asks=asks, status=status, said=said):
                pages = PublicPages({}, 100000, checks=asks)
                with mock.patch.object(pages, "_ask", lambda host, path, headers: (None, Answer(status, said))), \
                        mock.patch.object(pages, "_body", lambda host, conn, r: check), mock.patch.object(pages, "_finish", lambda *a: None):
                    self.assertEqual(pages("https://gumroad.com/l/FoxTail", ("gumroad.com",)), want)
        page = lambda got: lambda url, hosts: got   # noqa: E731
        challenge = ("<html><head><title>Just a moment...</title></head></html>", "text/html")
        with self.assertRaises(wishlists.PageRefused):
            wishlists.from_product_page("https://kitsu.gumroad.com/l/FoxTail", page(challenge))
        with self.assertRaises(wishlists.LinkError) as said:
            wishlists.from_product_page("https://kitsu.gumroad.com/l/FoxTail", page(None))
        self.assertNotIsInstance(said.exception, wishlists.PageRefused)
        self.assertEqual(str(said.exception), "its page couldn't be read")
        with self.assertRaises(wishlists.PageRefused):
            wishlists.from_product_page("https://payhip.com/b/AbC12", page(None))
        for link in ("https://kitsu.itch.io/fox-hat", "https://booth.pm/en/items/1234"):   # (a check on a store whose
            with self.subTest(link=link), self.assertRaises(wishlists.LinkError) as said:   # pages aren't read in
                wishlists.from_product_page(link, page(challenge))                         # Hoard's browser)
            self.assertNotIsInstance(said.exception, wishlists.PageRefused)
            self.assertEqual(str(said.exception), "its page couldn't be read", "not read as its page")
        with mock.patch.object(policy, "allowed", lambda store, what: what != "metadata_fetch"), self.assertRaises(wishlists.LinkError) as said:
            wishlists.from_product_page("https://payhip.com/b/AbC12", page(challenge))
        self.assertNotIsInstance(said.exception, wishlists.PageRefused)

    def test_stop_while_hoards_browser_waits_between_pages_keeps_what_was_read(self):
        """Hoard's browser waits the store's pace between pages; Stop chosen while it waits ends the task there, and the
        products read before it are still added to the wishlist."""
        from hoard import jobs
        from hoard.common import Cancelled
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})["made"]
        waits = []

        class Ctx:
            def new_page(self):
                return object()

            def close(self):
                pass

        def stop_on_the_second(seconds):
            waits.append(seconds)
            if len(waits) == 2:
                raise Cancelled()

        def in_browser(page, url, hosts, wait, said):
            return (f'<html><head><meta property="og:title" content="{url.rsplit("/", 1)[1]}">'
                    '<meta property="og:site_name" content="TorWorks"></head></html>', "text/html")
        links = ["https://payhip.com/b/Willow", "https://payhip.com/b/Aspen", "https://payhip.com/b/Cedar"]
        with mock.patch.object(jobs, "launch", lambda *a: Ctx()), mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.object(jobs, "browser_page", in_browser), mock.patch.object(jobs, "pause", stop_on_the_second):
            self.assertTrue(self.srv.jobs.start("links", ["payhip"], local={"set": made, "links": links}))
            for _ in range(300):
                if not self.srv.jobs.state["running"] and self.srv.jobs.history:
                    break
                time.sleep(0.05)
        self.assertEqual(len(waits), 2, "a wait before each page after the first, until Stop")
        view = next(s for s in self.api("/api/sets")["sets"] if s["id"] == made)
        self.assertEqual(sorted(x["name"] for x in view["items"]), ["Aspen", "Willow"])

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_adding_by_link_says_how_far_it_has_got(self):
        """Beta testers: Add products by link said nothing while a long list was read, and read only its first 30. It's
        read a few at a time now, in a card that says how far it's got, with Stop; all of it, however long."""
        from playwright.sync_api import sync_playwright
        from hoard import server
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})["made"]

        def booth(url, hosts):
            time.sleep(0.15)   # (each page a moment, as a store's are)
            item = url.rsplit("/", 1)[1].split(".")[0]   # (its name in letters: a name's numbers aren't part of its key)
            name = {"32": "Tail", "40": "Ears"}[item[:2]] + " " + "".join("abcdefghij"[int(d)] for d in item[2:])
            return (json.dumps({"name": name, "shop": {"name": "Kitsu"}, "price": "¥ 600", "images": []}), "application/json")
        with mock.patch.object(server, "read_store_page", booth), mock.patch.object(wishlists, "pace_store", lambda link, delay: None), \
                sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(self.srv.entry_url())
            page.locator("#grid .slot").first.wait_for()
            for count, stop in ((32, False), (40, True)):
                with self.subTest(count=count, stop=stop):
                    page.evaluate("id => { addByLinks({ id, kind: 'wishlist' }); }", made)   # (not awaited: it waits for the dialog)
                    start = 1000 * count
                    page.fill("#addLinks", "\n".join(f"https://booth.pm/en/items/{start + n}" for n in range(count)))
                    page.locator("dialog.hd button[value=yes]").click()
                    card = page.locator(".hp", has_text="Adding products by link").last
                    card.locator(".hp-n", has_text=f"of {count}").wait_for()
                    if stop:
                        card.locator("[data-progress-stop]").click()
                        card.locator(".hp-text", has_text="Stopped:").wait_for(timeout=20000)
                    else:
                        card.locator(".hp-text", has_text=f"Added {count} products.").wait_for(timeout=40000)
                    card.locator(".hp-x").click()
            turns = []

            def gone_after_one(route):   # (the wishlist deleted in another tab after the first turn)
                if json.loads(route.request.post_data or "{}").get("action") != "add-links":
                    return route.continue_()
                turns.append(1)
                if len(turns) == 1:
                    return route.continue_()
                route.fulfill(status=404, content_type="application/json", body=json.dumps({"error": "That set isn't there anymore."}))
            page.route("**/api/sets", gone_after_one)
            page.evaluate("id => { addByLinks({ id, kind: 'wishlist' }); }", made)
            page.fill("#addLinks", "\n".join(f"https://booth.pm/en/items/32{900 + n}" for n in range(12)))
            page.locator("dialog.hd button[value=yes]").click()
            card = page.locator(".hp", has_text="Adding products by link").last
            card.locator(".hp-text", has_text="Added 5 products.").wait_for(timeout=20000)
            self.assertEqual(card.locator(".hp-lines li").count(), 7, "the rest are said not to be added, not left out")
            browser.close()
        names = [x["name"] for x in next(s for s in self.api("/api/sets")["sets"] if s["id"] == made)["items"]]
        self.assertEqual(sum(1 for x in names if x.startswith("Tail ")), 32 + 5, "all 32, not only the first 30 (and 5 later)")
        self.assertLess(sum(1 for x in names if x.startswith("Ears ")), 40, "Stop: the rest aren't read")
        self.assertEqual(errors, [])

    def test_a_payhip_page_that_wont_load_leaves_the_others_added(self):
        """Issue #478: a link whose page the browser couldn't load (Payhip's 404 for a listing taken down, a page that
        timed out) used to end the whole task, so the links read before it weren't added either. Now it's named in
        the log, and the rest are read and added."""
        from hoard import jobs, server
        made = self.api("/api/sets", {"action": "create", "name": "Want", "items": [], "kind": "wishlist"})["made"]
        cloudflare = ("<html><head><title>Attention Required! | Cloudflare</title></head><body></body></html>", "text/html")

        def product(name):
            return (f'<html><head><meta property="og:title" content="{name}">'
                    '<meta property="og:site_name" content="TorWorks"></head></html>', "text/html")

        class Ctx:
            def new_page(self):
                return object()

            def close(self):
                pass

        def in_browser(page, url, hosts, wait, said):
            if url.endswith("/Gone1"):
                raise RuntimeError("payhip.com answered HTTP 404")
            if url.endswith("/Slow1"):
                raise TimeoutError("Timeout 30000ms exceeded.\nCall log: ...")
            return product(url.rsplit("/", 1)[1])
        links = ["payhip.com/b/Willow", "https://payhip.com/b/Gone1", "http://payhip.com/b/Slow1", "https://payhip.com/b/Tail"]
        with mock.patch.object(server, "read_store_page", lambda url, hosts: cloudflare), \
                mock.patch.object(jobs, "launch", lambda *a: Ctx()), mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.object(jobs, "browser_page", in_browser):
            got = self.api("/api/sets", {"action": "add-links", "id": made, "links": links})
            self.assertEqual([x.get("browser") for x in got["links"]], [True] * 4, "pasted without https:// too")
            for _ in range(200):
                if not self.srv.jobs.state["running"] and self.srv.jobs.history:
                    break
                time.sleep(0.05)
        done = self.srv.jobs.history[0]
        self.assertEqual(done["message"], "Added 2 products; 2 couldn't be read (see the log)")
        self.assertIn("https://payhip.com/b/Gone1: the store says it isn't there (it may have been taken down)", done["log"])
        self.assertIn("https://payhip.com/b/Slow1: Timeout 30000ms exceeded.", done["log"], "(read as https)")
        view = next(s for s in self.api("/api/sets")["sets"] if s["id"] == made)
        self.assertEqual(sorted(x["name"] for x in view["items"]), ["Tail", "Willow"])

    def test_a_payhip_page_that_shows_another_page_isnt_added(self):
        """Issue #478: when Payhip shows another page for a product's link (one taken down), that page isn't added as
        the product."""
        from hoard import browser
        page = mock.Mock(url="https://payhip.com/TorWorks")
        page.title.return_value = "TorWorks - Payhip"
        page.content.return_value = "<html></html>"
        with mock.patch.object(browser, "goto_past_check", lambda *a: None), mock.patch.object(browser, "settle", lambda *a: None), \
                mock.patch.object(browser, "still_checking", lambda p: False):
            with self.assertRaises(browser.PageLoadError) as said:
                browser.browser_page(page, "https://payhip.com/b/ADn4p", ("payhip.com",), 0)
            self.assertIn("the product may have been taken down", str(said.exception))
            page.url = "https://payhip.com/b/ADn4p/"
            self.assertEqual(browser.browser_page(page, "https://payhip.com/b/ADn4p", ("payhip.com",), 0), ("<html></html>", "text/html"))

    def test_quick_refresh_of_one_wishlist(self):
        """Issue #331: Quick refresh on a wishlist's page reads the start of that list alone (the reader is told which,
        and that it's quick), keeps what it didn't reach, and leaves the store's other lists as they were; a list
        that isn't on the store any more says so."""
        from hoard import jobs
        sets.SetStore().put_wishlists([
            {"store": "gumroad", "list": "Winter", "url": "u", "products": [product("Snow Cap", "12.50 USD", "gumroad"),
                                                                         product("Scarf", "8 USD", "gumroad")]},
            {"store": "gumroad", "list": "Summer", "url": "v", "products": [product("Sun Hat", "9 USD", "gumroad")]}])
        told = []

        def reader(ctx, cfg, progress):
            told.append({k: cfg.get(k) for k in ("_quick", "_only_list")})
            got = [{"store": "gumroad", "list": "Winter", "url": "u", "partial": True,
                    "products": [product("Snow Boots", "20 USD", "gumroad")]},
                   {"store": "gumroad", "list": "Summer", "url": "v", "products": []}]
            return [x for x in got if wishlists.wanted(cfg, x["list"])]

        class Ctx:
            def close(self):
                pass

        def run(body):
            n = len(self.srv.jobs.history)
            answer = self.api("/api/wishlists/read", body)
            if answer.get("status", 200) >= 400:
                return answer
            for _ in range(200):
                if not self.srv.jobs.state["running"] and len(self.srv.jobs.history) > n:
                    break
                time.sleep(0.05)
            return self.srv.jobs.history[-1]   # (the newest)
        self.assertEqual(run({"stores": ["gumroad", "booth"], "list": "Winter"})["status"], 400, "one store's list")
        self.assertEqual(run({"stores": ["gumroad"], "list": 5})["status"], 400)
        with mock.patch.object(jobs, "reachable", lambda s: True), mock.patch.object(jobs, "launch", lambda *a: Ctx()), \
                mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.dict(wishlists.READERS, {"gumroad": reader}):
            done = run({"stores": ["gumroad"], "list": "Winter"})
            self.assertEqual((done["task"], done["outcome"]), ("quick-wishlist", "done"))
            self.assertEqual(done["label"], 'Quick refresh: Gumroad ("Winter")')
            self.assertEqual(told, [{"_quick": True, "_only_list": "Winter"}])
            lists = {s["name"]: [s["products"][k]["name"] for k in s["items"]] for s in sets.SetStore().load()["sets"]}
            self.assertEqual(lists, {"Gumroad: Winter": ["Snow Boots", "Snow Cap", "Scarf"], "Gumroad: Summer": ["Sun Hat"]},
                             "the start read, the rest kept; the other list as it was")
            gone = run({"stores": ["gumroad"], "list": "Autumn"})
            self.assertEqual(gone["outcome"], "failed")
            self.assertIn("\u201cAutumn\u201d wasn't found among your Gumroad wishlists", gone["message"])

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_quick_refresh_on_a_wishlists_page(self):
        """Issue #331: a wishlist's page offers Quick refresh beside Read it again: that one list, from its store."""
        sets.SetStore().put_wishlists([{"store": "gumroad", "list": "Winter", "url": "u",
                                        "products": [product("Snow Cap", "12.50 USD", "gumroad")]}])
        started = []
        from playwright.sync_api import sync_playwright
        with mock.patch.object(self.srv.jobs, "start", lambda task, stores, **kw: started.append((task, stores, kw)) or "started"), \
                sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(self.srv.entry_url())
            page.wait_for_function("() => localStorage.getItem('hoard-key')")
            page.goto(self.srv.entry_url().split("/#")[0] + "/#store=Sets")
            page.locator(".settile", has_text="Gumroad: Winter").click()
            page.click("[data-setx=quickwish]")
            page.locator(".toast", has_text="Refreshing the start of this wishlist").wait_for()
            browser.close()
        self.assertEqual(started, [("quick-wishlist", ["gumroad"], {"only": "Winter"})])

    def test_stopped_part_way_keeps_the_lists_read(self):
        """Stop or Force stop while a store's lists were being read (their pictures, say, which wait between pages)
        ended the task as stopped, but the lists already read from the stores before it were thrown away."""
        lists = [{"store": "gumroad", "list": "Winter", "url": "u", "products": [product("Snow Cap", "12.50 USD", "gumroad")]}]
        from hoard import common, jobs

        class Ctx:
            def close(self):
                pass
        with mock.patch.object(jobs, "reachable", lambda s: True), mock.patch.object(jobs, "launch", lambda *a: Ctx()), \
                mock.patch.object(jobs, "_playwright", lambda: contextlib.nullcontext), \
                mock.patch.dict(wishlists.READERS, {"gumroad": lambda ctx, cfg, progress: lists,
                                                    "booth": mock.Mock(side_effect=common.Cancelled())}):
            self.api("/api/wishlists/read", {"stores": ["gumroad", "booth"]})
            for _ in range(200):
                if not self.srv.jobs.state["running"] and self.srv.jobs.history:
                    break
                time.sleep(0.05)
        done = self.srv.jobs.history[0]
        self.assertEqual(done["task"], "wishlists")
        self.assertTrue(done["message"].startswith("Stopped"), done["message"])
        self.assertEqual([s["name"] for s in sets.SetStore().load()["sets"]], ["Gumroad: Winter"], "Gumroad's, kept")


if __name__ == "__main__":
    unittest.main()
