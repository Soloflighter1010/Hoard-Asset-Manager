"""Store readers against stand-in pages, in a real browser. Skipped when Playwright's Chromium isn't installed
(python -m playwright install chromium); GitHub Actions installs it, so these run on every change.

Each page copies the layout that broke a real reader, so the same mistake can't come back.
"""
from __future__ import annotations

import os
import sys
import tempfile
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hoard import config, downloader, library  # noqa: E402
downloader.RETRY_WAITS = (0.0, 0.0, 0.0)   # failed downloads are still tried again, without the wait

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _p:
        _p.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False

# Jinxxy, as a new account sees it (September 2026): a sidebar headed "Navigation" whose "Profile" link points
# at your own account, and product pages whose share image is Jinxxy's default banner.
HEAD = ('<head><meta charset="utf-8"><title>Jinxxy</title><meta property="og:image" content="https://jinxxy.com/og-default.png">'
        '<meta property="og:title" content="Jinxxy"></head>')
TOP = ('<header><a href="/"><img src="https://jinxxy.com/logo.png" width="100" height="40" alt="Jinxxy"></a>'
       '<button aria-label="Account menu"><img src="https://cdn.jinxxy.com/me.png" width="32" height="32"></button></header>')
SIDE = ('<aside><h2>Navigation</h2><nav><a href="/buyer123">Profile</a><a href="/my/likes">Likes</a><a href="/my/lists">Lists</a>'
        '<a href="/my/inventory">Inventory</a><a href="/market">Marketplace</a><a href="/leaderboard">Leaderboard</a></nav></aside>')


def card(i, name, creator):
    return (f'<div class="card"><a href="/my/inventory/item{i}"><img src="https://cdn.jinxxy.com/p{i}.png" width="220" height="220"></a>'
            f'<h3>{name}</h3><a href="/{creator.lower().replace(" ", "")}">{creator}</a></div>')


def inventory(cards):
    return f'<html>{HEAD}<body>{TOP}<div>{SIDE}<main><h1>Inventory</h1><div class="grid">{"".join(cards)}</div></main></div></body></html>'


ITEM = f'''<html>{HEAD}<body>{TOP}<div>{SIDE}<main>
  <h2><button aria-label="Back">&larr;</button> Product Details</h2>
  <section><img src="https://cdn.jinxxy.com/paw.png" width="300" height="300">
    <div><h2>Paw Suit - Furality Ultra</h2><a href="/hyroe"><img src="https://cdn.jinxxy.com/avatar.png" width="36" height="36"> Hyroe</a>
      <h3>Support Info</h3></div></section>
  <section><h2>My Review</h2></section>
  <section><h2>Instructions from the creator...</h2><img src="https://cdn.jinxxy.com/thank-you.png" width="900" height="400"></section>
</main></div></body></html>'''


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Jinxxy(IsolatedTestCase):

    def page(self, html, at=None):
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        browser = self.pw.chromium.launch()
        self.addCleanup(browser.close)
        pg = browser.new_page(viewport={"width": 1400, "height": 950})
        pg.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
                 if "cdn." not in r.request.url and not r.request.url.endswith(".png")
                 else r.fulfill(status=200, content_type="image/png", body=b"\x89PNG\r\n\x1a\n"))
        pg.goto(at or ("https://jinxxy.com/my/inventory/item1" if html is ITEM else "https://jinxxy.com/my/inventory"))
        return pg

    def cards(self, cards):
        return self.page(inventory(cards)).evaluate(library.JX_CARDS_JS, config.DEFAULT_CONFIG["jinxxy"]["item_link_pattern"])

    def test_a_single_item_is_read_right(self):
        """With one item, the old reader took the whole page as its card: name "Navigation", creator your own profile."""
        (c,) = self.cards([card(1, "Paw Suit - Furality Ultra", "Hyroe")])
        self.assertEqual((c["name"], c["creator"]), ("Paw Suit - Furality Ultra", "Hyroe"))
        self.assertTrue(c["thumbnail"].endswith("/p1.png"))

    def test_several_items_are_read_right(self):
        got = self.cards([card(1, "Paw Suit", "Hyroe"), card(2, "Protogen Visor", "Kitsu Studio"), card(3, "Cozy Hoodie", "Nova")])
        self.assertEqual([(c["name"], c["creator"]) for c in got],
                         [("Paw Suit", "Hyroe"), ("Protogen Visor", "Kitsu Studio"), ("Cozy Hoodie", "Nova")])

    def test_a_cards_link_to_its_products_page(self):
        """Where an inventory card links the product's public page, a set links that, not the creator's shop."""
        linked = card(1, "Paw Suit", "Hyroe").replace("</div>", '<a href="/hyroe/PawSuit">View product</a></div>')
        got = self.cards([linked, card(2, "Protogen Visor", "Kitsu Studio")])
        self.assertEqual([(c["name"], c["page"]) for c in got],
                         [("Paw Suit", "https://jinxxy.com/hyroe/PawSuit"), ("Protogen Visor", "")])

    def test_the_products_page_from_its_item_page(self):
        """Jinxxy's item page (October 2026) links the product's public page around its title; its review link, the
        sidebar's /my/ pages and another creator's product aren't it."""
        html = ITEM.replace('<div><h2>Paw Suit - Furality Ultra</h2>',
                            '<div><a href="/hyroe/PawSuit"><h1>Paw Suit - Furality Ultra</h1></a>'
                            '<a href="/hyroe/PawSuit/review/new">Write a review</a><a href="/other/Thing">Also by</a>')
        hrefs = self.page(html, "https://jinxxy.com/my/inventory/item1").evaluate(library.JX_PRODUCT_JS)
        self.assertEqual(hrefs[0], "https://jinxxy.com/hyroe/PawSuit")
        self.assertEqual(library.jinxxy_product_page(hrefs, "https://jinxxy.com/hyroe"), "https://jinxxy.com/hyroe/PawSuit")
        self.assertEqual(library.jinxxy_product_page(hrefs[1:], "https://jinxxy.com/hyroe"), None, "only its creator's")
        self.assertEqual(library.jinxxy_product_page(["https://jinxxy.com/my/likes", "https://evil.example/a/b"]), None)

    def test_product_page(self):
        """The downloader's reader: the product's own title, creator and picture, not the page's share banner."""
        info = self.page(ITEM).evaluate(downloader.JX_INFO_JS)
        self.assertEqual((info["name"], info["creator"]), ("Paw Suit - Furality Ultra", "Hyroe"))
        self.assertTrue(info["thumbnail"].endswith("/paw.png"), info["thumbnail"])


class ProductPages(IsolatedTestCase):
    """Each product's public page, which a shared set links to (never a page of the buyer's own)."""

    def test_gumroad(self):
        self.assertEqual(library.gumroad_page("https://kitsu.gumroad.com", "rusk"), "https://kitsu.gumroad.com/l/rusk")
        self.assertEqual(library.gumroad_page("https://shop.kitsu.example", "rusk"), "https://gumroad.com/l/rusk",
                         "a creator on a domain of their own: Gumroad's own address for it")
        self.assertEqual(library.gumroad_page(None, "rusk"), "https://gumroad.com/l/rusk")
        self.assertIsNone(library.gumroad_page("https://kitsu.gumroad.com", "../d/abc"))
        for prod, want in (({"permalink": "rusk"}, "rusk"), ({"custom_permalink": "rusk"}, "rusk"),
                           ({"unique_permalink": "abc"}, "abc"), ({"url": "https://kitsu.gumroad.com/l/rusk"}, "rusk"),
                           ({"url": "https://app.gumroad.com/d/abc"}, None), ({}, None)):
            self.assertEqual(library.gumroad_permalink(prod), want, prod)

    def test_jinxxy_reads_each_items_page_once(self):
        """A page a refresh found before isn't read again; at most JX_PAGE_VISITS are read in one refresh; one that
        won't open is passed by."""
        found = {f"/my/inventory/{n}": {"key": f"/my/inventory/{n}", "url": f"https://jinxxy.com/my/inventory/{n}",
                                        "name": f"Item {n}", "creator_url": "https://jinxxy.com/kitsu"} for n in range(1, 6)}
        found["/my/inventory/1"]["page"] = "https://jinxxy.com/kitsu/one"   # (its card linked it)
        visited = []

        class Page:
            def evaluate(self, js):
                n = visited[-1].rsplit("/", 1)[-1]
                if n == "3":
                    raise RuntimeError("page crashed")
                return [f"https://jinxxy.com/kitsu/item-{n}"]
        cfg = {"request_delay": 0, "_known_pages": {"jinxxy:2": "https://jinxxy.com/kitsu/two"}}
        with mock.patch.object(library, "goto", lambda page, url: visited.append(url)), \
                mock.patch.object(library, "settle", lambda page, ms=0: None), mock.patch.object(library, "JX_PAGE_VISITS", 2):
            library.jinxxy_product_pages(Page(), found, cfg, lambda m: None)
        self.assertEqual(visited, ["https://jinxxy.com/my/inventory/3", "https://jinxxy.com/my/inventory/4"], "2 at most")
        self.assertEqual([c.get("page") for c in found.values()],
                         ["https://jinxxy.com/kitsu/one", "https://jinxxy.com/kitsu/two", None, "https://jinxxy.com/kitsu/item-4", None])
        self.assertNotIn("_known_pages", cfg)
        items = [library.jinxxy_item({**c, "creator": "Kitsu", "thumbnail": None}) for c in found.values()]
        self.assertEqual(items[3]["page"], "https://jinxxy.com/kitsu/item-4")

    def test_a_product_shown_by_its_video_gets_a_picture(self):
        """Issue #212: an inventory card showing a video (no picture) got the picture its public page gives. From 5.2.1
        no Jinxxy page is read at all (stores/policy.py), even by Jinxxy's own reader: one a refresh found before is
        still kept."""
        found = {f"/my/inventory/{n}": {"key": f"/my/inventory/{n}", "url": f"https://jinxxy.com/my/inventory/{n}", "name": f"Item {n}",
                                        "creator_url": "https://jinxxy.com/kitsu", "page": f"https://jinxxy.com/kitsu/Item{n}"}
                 for n in range(1, 4)}
        found["/my/inventory/1"]["video"] = found["/my/inventory/2"]["video"] = True
        asked = []

        def fetch(url, hosts):
            asked.append(url)
            return ('<meta property="og:title" content="Item 1"><meta property="og:image" '
                    'content="https://jinxxy-c.jinxxy-cdn.com/a/1/still.webp">', "text/html")
        cfg = {"request_delay": 0, "_known_pictures": {"jinxxy:2": "https://jinxxy-c.jinxxy-cdn.com/a/2/before.png"}}
        from hoard import wishlists
        with mock.patch.object(wishlists, "read_store_page", fetch), mock.patch.object(library, "goto", lambda page, url: self.fail(url)):
            library.jinxxy_product_pages(object(), found, cfg, lambda m: None)
        self.assertEqual(asked, [], "no Jinxxy page read")
        self.assertEqual([c.get("thumbnail") for c in found.values()], [None, "https://jinxxy-c.jinxxy-cdn.com/a/2/before.png", None])
        self.assertNotIn("_known_pictures", cfg)

    def test_a_page_found_once_is_kept(self):
        lib = library.Library(Path(tempfile.mkdtemp()) / "library.json")
        lib.replace_store("jinxxy", [library.item("jinxxy", "1", name="Paw", page="https://jinxxy.com/kitsu/paw")])
        lib.replace_store("jinxxy", [library.item("jinxxy", "1", name="Paw"), library.item("jinxxy", "2", name="New")])
        self.assertEqual([i["page"] for i in lib.data["items"]], ["https://jinxxy.com/kitsu/paw", None])


# Booth's library, as served in September 2026: each file's buttons are drawn from placeholders with the address in
# data-href. "Download" is the file; "Open in Browser" (?browse=1) and "Other Downloads" (the Library Manager app)
# are other routes to the same file.
def booth_item(item_id, files):
    rows = "".join(
        f'<div class="mt-16"><div class="min-w-0"><div class="text-14">{name}</div></div><div class="flex gap-8">'
        + (f'<div class="js-download-button" data-href="https://booth.pm/downloadables/{fid}?browse=1" data-label="Open in Browser" data-test="browsable"></div>' if browse else "")
        + f'<div class="js-download-button" data-href="https://booth.pm/downloadables/{fid}" data-label="Download" data-test="downloadable"></div>'
        f'<div class="js-download-button" data-label="Other Downloads" data-test="other-downloads-button" data-dropdown-items=\'[{{"deeplinkDownloadableUrl":"https://booth.pm/downloadables/{fid}/deeplink?client=booth-library-manager"}}]\'></div>'
        '</div></div>' for fid, name, browse in files)
    return (f'<div class="bg-white p-16"><div class="flex"><a href="https://booth.pm/en/items/{item_id}"><img src="https://booth.pximg.net/{item_id}.jpg" width="80" height="80"></a>'
            f'<div><a href="https://booth.pm/en/items/{item_id}"><div class="font-bold">Item {item_id}</div></a>'
            f'<a href="https://shop{item_id}.booth.pm/"><div class="text-14 text-text-gray600">Shop {item_id}</div></a></div></div>{rows}</div>')


BOOTH_2026 = ('<html><head><meta charset="utf-8"></head><body><main>'
              + booth_item(111, [(501, "Avatar.unitypackage", False), (502, "Manual.pdf", True)])
              + booth_item(222, [(601, "Textures.zip", False)]) + '</main></body></html>')

# A Payhip shop's own library page (September 2026), on the shop's own domain.
PAYHIP_SHOP = ('<html><head><meta charset="utf-8"><title>Dashboard - Test Shop</title></head><body>'
               '<header><a class="logo-link" href="https://testshop.store/b-account">Test Shop</a>'
               '<a href="https://testshop.store/b-account/settings">Settings</a></header><h1>Your Products</h1><div class="grid-list">'
               + "".join(f'<div class="grid-item"><div class="product-card-wrapper"><div class="card__media"><img src="https://images.payhip.com/{c}.gif" width="200" height="200"></div>'
                         f'<h4 class="card__heading product-name"><a href="https://testshop.store/b-account/digital/{c}">Product {c}</a></h4>'
                         f'<div class="card-meta">September 11, 2026</div></div></div>' for c in ("aB1", "cD2"))
               + '</div></body></html>')

# The same page when it's your own shop's (issue #25): a Payhip creator's purchases from every shop are listed there,
# and its menu has the Creator/Customer switch, the Customer side leading back to this page.
PAYHIP_OWN_SHOP = PAYHIP_SHOP.replace(
    '</header>', '<ul class="dropdown-menu"><div class="account-type-switcher-wrapper"><div class="account-type-switcher-links-wrapper">'
    '<a href="https://payhip.com/dashboard" class="account-type-switcher-link"><span class="text">Creator</span></a>'
    '<a href="https://testshop.store/b-account" class="account-type-switcher-link"><span class="text">Customer</span></a>'
    '</div></div></ul></header>')


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class PageThatNeverLoads(IsolatedTestCase):
    """A tester's report (4.3.6): a Payhip shop on its own address sends every visit to Payhip's sign-in check on
    payhip.com and back; when that never ends, the browser gives up. Hoard says why, from the browser itself, with
    the addresses it went through, instead of "Navigation ... is interrupted by another navigation to
    chrome-error://chromewebdata/". The shop and payhip.com are played by two addresses of this computer."""

    def test_a_loop_between_two_sites(self):
        import http.server
        import threading
        from urllib.parse import quote
        from hoard import browser

        class Loop(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                port = self.server.server_port
                if self.path.startswith("/global-identity"):   # "payhip.com": back to the shop
                    to = f"http://localhost:{port}/b-account"
                else:                                          # "the shop": to Payhip's sign-in check
                    to = f"http://127.0.0.1:{port}/global-identity?redirect=" + quote(f"http://localhost:{port}/b-account", safe="")
                self.send_response(307)
                self.send_header("Location", to)
                self.end_headers()

            def log_message(self, *a):
                pass

        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Loop)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as p:
            b = p.chromium.launch()
            try:
                page = b.new_page()
                with self.assertRaises(browser.PageLoadError) as got:
                    browser.goto(page, f"http://localhost:{srv.server_port}/b-account")
            finally:
                b.close()
        e = got.exception
        self.assertEqual(e.code, "ERR_TOO_MANY_REDIRECTS")
        self.assertGreater(len(e.hops), 10)
        self.assertTrue(any("/global-identity" in u for _s, u in e.hops))
        self.assertIn("127.0.0.1/global-identity", browser.hops_text(e.hops))
        self.assertNotIn("redirect=", browser.hops_text(e.hops))
        from hoard import net
        self.assertIn("redirecting in a loop", net.plain_error(e))


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class BoothAndPayhip(IsolatedTestCase):

    def page_at(self, url, html):
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        pg = browser.new_page()
        pg.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
                 if r.request.url.split("?")[0].rstrip("/") == url else r.abort())
        pg.goto(url)
        return pg

    def test_booth_files_come_from_the_download_placeholders(self):
        """With Booth's 2026 markup the old reader found every item but no files, so nothing could download."""
        pg = self.page_at("https://accounts.booth.pm/library", BOOTH_2026)
        for js in (library.BOOTH_JS,):   # (the downloader reads the library with library.booth_cards)
            items = {i["id"]: i for i in pg.evaluate(js)}
            self.assertEqual(sorted(items), ["111", "222"])
            self.assertEqual([(f["name"], f["url"]) for f in items["111"]["files"]],
                             [("Avatar.unitypackage", "https://booth.pm/downloadables/501"),
                              ("Manual.pdf", "https://booth.pm/downloadables/502")])  # no preview or app duplicates
            self.assertEqual(len(items["222"]["files"]), 1)

    def test_booth_library_with_its_buttons_renamed(self):
        """Issue #267: Booth renaming its file buttons (it has before) left every card without files, so there was
        nothing to choose from and nothing to download. Any file button counts, but the other routes to the same file."""
        pg = self.page_at("https://accounts.booth.pm/library", BOOTH_2026)
        for renamed in (BOOTH_2026.replace('data-test="downloadable"', 'data-test="download-file-button"'),
                        BOOTH_2026.replace(' data-test="downloadable"', "")):
            pg.set_content(renamed)
            items = {i["id"]: i for i in pg.evaluate(library.BOOTH_JS)}
            self.assertEqual([(f["name"], f["url"]) for f in items["111"]["files"]],
                             [("Avatar.unitypackage", "https://booth.pm/downloadables/501"),
                              ("Manual.pdf", "https://booth.pm/downloadables/502")], "not Open in Browser or the app's")

    def test_payhip_shop_library(self):
        pg = self.page_at("https://testshop.store/b-account", PAYHIP_SHOP)
        cards = pg.evaluate(library.PAYHIP_SHOP_JS)["cards"]
        self.assertEqual([(c["name"], c["creator"], c["url"]) for c in cards],
                         [("Product aB1", "Test Shop", "https://testshop.store/b-account/digital/aB1"),
                          ("Product cD2", "Test Shop", "https://testshop.store/b-account/digital/cD2")])
        self.assertEqual(cards[0]["creator_url"], "https://testshop.store")

    def test_your_own_payhip_shop_doesnt_credit_you(self):
        """Your own shop's library lists what you bought from other creators without naming them: those were all
        credited to you, the shop's owner (issue #25). Now they're Unknown creator."""
        pg = self.page_at("https://testshop.store/b-account", PAYHIP_OWN_SHOP)
        result = pg.evaluate(library.PAYHIP_SHOP_JS)
        self.assertTrue(result["own"])
        self.assertEqual([(c["name"], c["creator"], c["creator_url"], c["url"]) for c in result["cards"]],
                         [("Product aB1", "", "", "https://testshop.store/b-account/digital/aB1"),
                          ("Product cD2", "", "", "https://testshop.store/b-account/digital/cD2")])
        items = [library.payhip_item(c) for c in result["cards"]]
        self.assertEqual({(i["creator"], i["creator_url"]) for i in items}, {("Unknown creator", None)})
        # Someone else's shop, seen while you're signed in as a creator: its Customer link leads to your own shop,
        # so its products are still that shop's.
        other = PAYHIP_OWN_SHOP.replace('href="https://testshop.store/b-account" class="account-type-switcher-link"',
                                        'href="https://myown.store/b-account" class="account-type-switcher-link"')
        pg.set_content(other)
        cards = pg.evaluate(library.PAYHIP_SHOP_JS)["cards"]
        self.assertEqual({(c["creator"], c["creator_url"]) for c in cards}, {("Test Shop", "https://testshop.store")})

    def test_a_shop_at_payhip_com_is_still_its_creators(self):
        """Shops at payhip.com/<name> all share payhip.com. Signed in as a creator whose own shop is there too, every
        payhip.com shop was taken for your own, and its products showed as Unknown creator."""
        page = (PAYHIP_OWN_SHOP.replace("https://testshop.store/b-account/digital/", "https://payhip.com/Some%20Maker/b-account/digital/")
                .replace('<a class="logo-link" href="https://testshop.store/b-account">Test Shop</a>',
                         '<a class="logo-link" href="https://payhip.com/Some%20Maker/b-account">Some Maker</a>'))
        pg = self.page_at("https://payhip.com/Some%20Maker/b-account", page)

        def cards_with_own_shop(own):
            pg.set_content(page.replace('href="https://testshop.store/b-account" class="account-type-switcher-link"',
                                        f'href="{own}" class="account-type-switcher-link"'))
            return pg.evaluate(library.PAYHIP_SHOP_JS)["cards"]
        for own in ("https://payhip.com/My%20Shop/b-account", "https://payhip.com/b-account"):
            self.assertEqual({(c["creator"], c["creator_url"]) for c in cards_with_own_shop(own)},
                             {("Some Maker", "https://payhip.com/Some%20Maker")}, own)
        # ...and your own shop at payhip.com is still yours
        self.assertEqual({c["creator"] for c in cards_with_own_shop("https://payhip.com/Some%20Maker/b-account")}, {""})

    def test_a_payhip_card_from_another_shop_is_credited_to_that_shop(self):
        """A shop's library can list products from other shops, each linking into its own shop: those were credited
        to the shop whose page it was (issue #25)."""
        page = PAYHIP_SHOP.replace("https://testshop.store/b-account/digital/cD2", "https://othershop.store/b-account/digital/cD2")
        page = page.replace("https://testshop.store/b-account/digital/aB1", "https://payhip.com/Some%20Maker/b-account/digital/aB1")
        cards = self.page_at("https://testshop.store/b-account", page).evaluate(library.PAYHIP_SHOP_JS)["cards"]
        self.assertEqual([(c["creator"], c["creator_url"]) for c in cards],
                         [("Some Maker", "https://payhip.com/Some%20Maker"), ("othershop.store", "https://othershop.store")])

    def test_importing_a_shop_page_needs_your_say_so(self):
        """A shop named inside an imported file is only trusted once you confirm its exact address (audit H-07)."""
        mhtml = ("From: <Saved by Blink>\r\nSnapshot-Content-Location: https://testshop.store/b-account\r\nSubject: Dashboard\r\n"
                 "MIME-Version: 1.0\r\nContent-Type: multipart/related; type=\"text/html\"; boundary=\"B\"\r\n\r\n--B\r\n"
                 "Content-Type: text/html\r\nContent-Location: https://testshop.store/b-account\r\n\r\n" + PAYHIP_SHOP + "\r\n--B--\r\n")
        cfg = config.load_config()
        cfg["payhip"]["shops"] = []
        config.apply_store_sites(cfg)
        with self.assertRaises(config.NewShop) as asked:
            library.import_saved_page(cfg, "auto", "Dashboard.mhtml", mhtml)
        self.assertEqual(asked.exception.shop, "https://testshop.store")
        self.assertEqual(cfg["payhip"]["shops"], [], "nothing is trusted before you confirm")
        with self.assertRaises(config.NewShop):
            library.import_saved_page(cfg, "auto", "Dashboard.mhtml", mhtml, trust_shop="https://other.store")
        store, items = library.import_saved_page(cfg, "auto", "Dashboard.mhtml", mhtml, trust_shop="https://testshop.store")
        self.assertEqual((store, cfg["payhip"]["shops"]), ("payhip", ["https://testshop.store"]))
        self.assertEqual(len(items), 2)
        config.apply_store_sites(config.load_config())

    def test_imported_pages_run_nothing(self):
        """Event handlers in an imported page never run (audit H-06): scripts are off and handlers are stripped."""
        hostile = ('<html><head><title>untouched</title></head><body><img src="x" onerror="document.title=\'ran\'">'
                   '<svg><animate onbegin="document.title=\'ran\'" attributeName="x" dur="1s"/></svg>'
                   '<a href="javascript:document.title=\'ran\'">x</a><iframe srcdoc="<script>parent.document.title=1</script>"></iframe></body></html>')
        from hoard import safety
        self.assertNotIn("onerror", safety.inert_html(hostile))
        self.assertNotIn("javascript:", safety.inert_html(hostile))
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        for html_text in (hostile, safety.inert_html(hostile)):   # scripts off even for the unstripped page
            page = safety.offline_page(browser)
            page.set_content(html_text, wait_until="domcontentloaded")
            page.wait_for_timeout(600)
            self.assertEqual(page.title(), "untouched")

@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class DownloadButtons(IsolatedTestCase):

    def test_class_names_dont_hide_a_download_button(self):
        """Utility class names can contain any word ("review", "limit"): only what a button says counts."""
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        pg = browser.new_page()
        pg.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html", body=(
            '<main><button class="btn review-card line-limit hover:archive-glow">Download</button>'
            '<button class="btn">Reset download limit</button></main>')))
        pg.goto("https://jinxxy.com/my/inventory/abc")
        found = pg.evaluate(downloader.DOWNLOAD_BUTTONS_JS, {"allowAll": False, "hosts": ["jinxxy\\.com"]})
        self.assertEqual(len(found), 1, "the download button, and not the reset one")
        self.assertEqual(pg.locator(f'[data-adl-idx="{found[0]["idx"]}"]').first.inner_text(), "Download")


# itch.io's library (itch.io/my-purchases), laid out the way itch.io lays out its game grids: a cell per project with
# the project's id, a picture that loads as you scroll (data-lazy_src; older grids use a background picture), the
# title, the creator, and a Download button leading to the project's download page. Around it: your own profile in
# the header, and projects you don't own in the footer and in a recommendation.
def itch_cell(game_id, creator, slug, title, key=None, picture="lazy"):
    thumb = (f'<img class="lazy_loaded" data-lazy_src="https://img.itch.zone/{slug}.png" '
             'src="data:image/gif;base64,R0lGODlhAQABAAAAACw=" width="315" height="250">' if picture == "lazy"
             else f'<div class="game_thumb" data-background_image="https://img.itch.zone/{slug}.jpg"></div>')
    download = f'<a class="button download_btn" href="https://{creator}.itch.io/{slug}/download/{key}">Download</a>' if key else ""
    return (f'<div class="game_cell has_cover lazy_images" data-game_id="{game_id}">'
            f'<a class="thumb_link game_link" href="https://{creator}.itch.io/{slug}">{thumb}</a>'
            f'<div class="game_cell_data"><div class="game_title"><a class="title game_link" href="https://{creator}.itch.io/{slug}">'
            f'{title}</a></div><div class="game_author"><a href="https://{creator}.itch.io">{creator.replace("-", " ").title()}</a>'
            f'</div>{download}</div></div>')


def itch_library(cells, extra=""):
    return ('<html><head><meta charset="utf-8"><title>My purchases - itch.io</title></head><body>'
            '<div class="header_widget"><header><a href="https://itch.io/">itch.io</a><a href="https://itch.io/my-purchases">Library</a>'
            '<a href="https://buyer.itch.io"><img src="https://img.itch.zone/me.png" width="24" height="24">buyer</a></header></div>'
            '<div class="main wrapper"><div class="inner_column"><h2>My purchases</h2>'
            f'<div class="game_grid_widget base_widget user_game_grid">{"".join(cells)}</div>{extra}</div></div>'
            '<footer><a href="https://itch.io/docs">Docs</a><a href="https://featured.itch.io/staff-pick">Staff pick</a></footer>'
            '</body></html>')


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class Itch(IsolatedTestCase):

    def page_at(self, url, html):
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        pg = browser.new_page()
        pg.route("**/*", lambda r: r.fulfill(status=200, content_type="text/html; charset=utf-8", body=html)
                 if r.request.url.split("?")[0].rstrip("/") == url.rstrip("/") else r.abort())
        pg.goto(url)
        return pg

    def read(self, html):
        return self.page_at(library.ITCH_LIBRARY, html).evaluate(library.ITCH_JS)

    def test_the_library(self):
        got = self.read(itch_library([
            itch_cell(1001, "kitsu", "paw-suit", "Paw Suit", key="AbCdEf1234567890"),
            itch_cell(1002, "nova-works", "cozy-hoodie", "Cozy Hoodie", key="Zz9Yy8Xx7", picture="background"),
            itch_cell(1003, "kitsu", "protogen-visor", "Protogen Visor", key="Qq1Ww2Ee3"),
        ], extra=itch_cell(9999, "someone", "recommended-game", "You might like this")))
        cards = {c["id"]: c for c in got["cards"]}
        self.assertEqual(sorted(cards), ["1001", "1002", "1003"],
                         "only projects with a download page, known by itch.io's own number, as its API knows them")
        paw = cards["1001"]
        self.assertEqual((paw["name"], paw["creator"], paw["creator_url"], paw["url"], paw["download_url"]),
                         ("Paw Suit", "Kitsu", "https://kitsu.itch.io", "https://kitsu.itch.io/paw-suit",
                          "https://kitsu.itch.io/paw-suit/download/AbCdEf1234567890"))
        self.assertEqual(paw["thumbnail"], "https://img.itch.zone/paw-suit.png", "the picture waiting to load, not its placeholder")
        hoodie = cards["1002"]
        self.assertEqual((hoodie["creator"], hoodie["thumbnail"]), ("Nova Works", "https://img.itch.zone/cozy-hoodie.jpg"))
        self.assertIsNone(got["next"])
        items = [library.itch_item(c) for c in got["cards"]]
        self.assertTrue(all(i["key"].startswith("itch:") and i["download_url"] and i["url"] for i in items), items)

    def test_a_single_purchase(self):
        """With one project, its card is the whole page: the name, creator and picture are still the project's."""
        (c,) = self.read(itch_library([itch_cell(1001, "kitsu", "paw-suit", "Paw Suit", key="AbCdEf1234567890")]))["cards"]
        self.assertEqual((c["name"], c["creator"], c["thumbnail"]), ("Paw Suit", "Kitsu", "https://img.itch.zone/paw-suit.png"))

    def test_a_layout_without_download_buttons(self):
        """Should the library stop showing Download buttons, the cards itch.io marks with an id still list what you own."""
        got = self.read(itch_library([itch_cell(1001, "kitsu", "paw-suit", "Paw Suit"), itch_cell(1002, "nova", "hoodie", "Hoodie")]))
        self.assertEqual(sorted((c["id"], c["download_url"]) for c in got["cards"]), [("1001", ""), ("1002", "")])

    def test_the_next_page(self):
        got = self.read(itch_library([itch_cell(1001, "kitsu", "paw-suit", "Paw Suit", key="AbCdEf1234567890")],
                                     extra='<div class="pager"><a class="next_page" href="/my-purchases?page=2">Next page</a></div>'))
        self.assertEqual(got["next"], "https://itch.io/my-purchases?page=2")


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class PackagedApp(IsolatedTestCase):

    def test_the_browser_is_found_where_it_was_installed(self):
        """Packaged as an app (sys.frozen), Playwright would look for browsers inside the program folder; Hoard's
        folder, which is where installing puts them, has to win."""
        from hoard import browser
        installed = os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or str(browser.browsers_folder())
        expected = Path(installed)
        with mock.patch.object(sys, "frozen", True, create=True), mock.patch.dict(os.environ, {}), \
                mock.patch.object(browser, "browsers_folder", lambda: expected):
            os.environ.pop("PLAYWRIGHT_BROWSERS_PATH", None)   # as in the app: nobody has set it
            with browser._playwright()() as p:
                path = Path(p.chromium.executable_path)
                p.chromium.launch().close()
        self.assertTrue(str(path).startswith(str(expected)), path)


def mhtml(page_html: str, url: str) -> str:
    """A page saved as "Webpage, Single File", as Chrome and Edge save one."""
    return ("From: <Saved by Blink>\r\nSnapshot-Content-Location: " + url + "\r\nSubject: Saved\r\n"
            "MIME-Version: 1.0\r\nContent-Type: multipart/related; type=\"text/html\"; boundary=\"B\"\r\n\r\n--B\r\n"
            "Content-Type: text/html\r\nContent-Location: " + url + "\r\n\r\n" + page_html + "\r\n--B--\r\n")


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class ImportingSeveralPages(IsolatedTestCase):
    """Bulk import: pages from several stores, and several pages of one shop, read together in one offline browser,
    each with its own result. A page that can't be read doesn't stop the rest."""

    def tearDown(self):
        config.apply_store_sites(config.load_config())

    def test_a_mixed_batch(self):
        cfg = config.load_config()
        cfg["payhip"]["shops"] = ["https://testshop.store"]
        config.apply_store_sites(cfg)
        pages = [("Dashboard - Test Shop.mhtml", mhtml(PAYHIP_SHOP, "https://testshop.store/b-account")),
                 ("Dashboard - Test Shop (2).mhtml", mhtml(PAYHIP_SHOP.replace("aB1", "eF3").replace("cD2", "gH4"),
                                                           "https://testshop.store/b-account?page=2")),
                 ("My purchases - itch.io.html", "<!-- saved from url=(0028)https://itch.io/my-purchases -->\n"
                  + itch_library([itch_cell(1001, "kitsu", "paw-suit", "Paw Suit", key="AbCdEf1234567890")])),
                 ("Other Shop.mhtml", mhtml(PAYHIP_SHOP.replace("testshop.store", "othershop.store"),
                                            "https://othershop.store/b-account")),
                 ("notes.html", "<html><body><p>Just notes</p></body></html>"),
                 ("broken.mhtml", 'Content-Type: multipart/related; boundary="B"\r\n\r\n--B\r\nContent-Type: text/plain\r\n\r\n'
                                  "no page in here\r\n--B--\r\n")]
        launched, real = [], library._playwright

        def counted():
            start = real()
            return lambda: (launched.append(True), start())[1]
        with mock.patch.object(library, "_playwright", counted):
            results = library.import_saved_pages(cfg, pages)
        self.assertEqual(len(launched), 1, "one browser reads every page")
        self.assertEqual([r["filename"] for r in results], [name for name, _text in pages], "a result for every page, in order")
        found = {r["filename"]: r for r in results}
        self.assertEqual([len(found[n]["items"]) for n in ("Dashboard - Test Shop.mhtml", "Dashboard - Test Shop (2).mhtml")], [2, 2])
        self.assertEqual([i["key"] for i in found["My purchases - itch.io.html"]["items"]], ["itch:1001"])
        self.assertEqual(found["Other Shop.mhtml"], {"filename": "Other Shop.mhtml", "confirm_shop": "https://othershop.store"})
        self.assertIn("couldn't tell which store", found["notes.html"]["error"])
        self.assertIn("no web page inside", found["broken.mhtml"]["error"])
        self.assertEqual(cfg["payhip"]["shops"], ["https://testshop.store"], "nothing added before you confirm")
        (again,) = library.import_saved_pages(cfg, [pages[3]], trust_shops=["othershop.store"])
        self.assertEqual((again["store"], len(again["items"])), ("payhip", 2))
        self.assertEqual(cfg["payhip"]["shops"], ["https://testshop.store", "https://othershop.store"])
        self.assertTrue(all(i["url"].startswith("https://othershop.store/b-account/digital/") for i in again["items"]),
                        "its links count once the shop is yours")




@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class SigningInPlainly(IsolatedTestCase):
    """Issue #21: a sign-in in the browser's own window (not driven by Hoard) is saved in the store's profile so that
    Hoard's window reads it afterwards, encrypted the same way. With the real Chromium: a page sets a cookie in a
    plain window; once it's closed, Hoard reads it. (About 40 seconds: Chromium writes cookies every 30.)"""

    @staticmethod
    def saved(profile, name) -> bool:
        """Is a cookie by this name in the profile's cookie database yet? (Read without disturbing the browser.)"""
        import sqlite3
        db = profile / "Default" / "Cookies"
        if not db.is_file():
            db = profile / "Default" / "Network" / "Cookies"
        if not db.is_file():
            return False
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
            try:
                return bool(con.execute("SELECT 1 FROM cookies WHERE name = ?", (name,)).fetchone())
            finally:
                con.close()
        except sqlite3.Error:
            return False

    def test_a_sign_in_saved_in_the_plain_window_is_read_by_hoard(self):
        import http.server
        import signal
        import subprocess
        import threading
        import time
        from playwright.sync_api import sync_playwright
        from hoard import browser

        served = threading.Event()

        class Store(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                served.set()
                self.send_response(200)
                self.send_header("Set-Cookie", "session=signed-in; Max-Age=86400; Path=/")
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(b"<p>Signed in</p>")

            def log_message(self, *a):
                pass
        server = http.server.HTTPServer(("127.0.0.1", 0), Store)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        profile = Path(tempfile.mkdtemp()) / "gumroad"
        cfg = {**config.load_config(), "browser_channel": "chromium", "allow_unprotected_signins": True}
        started = []

        # The window as the sign-in starts it. On Windows a real one, closed as you would (a forced end there loses
        # what Chromium hasn't written yet); elsewhere without a screen (headless), ended as a system shutting down
        # would (SIGTERM), which Chromium also closes properly for.
        headless = [] if os.name == "nt" else ["--headless=new"]

        log = Path(tempfile.mkdtemp()) / "chromium.log"   # Chromium's own account, for when this fails

        def popen(args, **kw):
            kw.update(stderr=open(log, "ab"))
            proc = subprocess.Popen(args[:-1] + headless + ["--enable-logging=stderr", "--v=0", args[-1]], **kw)
            started.append(proc)
            return proc
        with sync_playwright() as p, mock.patch.object(browser, "profile_dir", lambda cfg, store: profile), \
                mock.patch.object(browser, "_migrate_old_signins", lambda p, cfg: None):
            window = browser.SignInWindow(p, cfg, "gumroad", [f"http://127.0.0.1:{server.server_port}/"], popen=popen)
        try:
            if not served.wait(60):
                said = log.read_text("utf-8", "replace")[-3000:] if log.exists() else "(no log)"
                self.fail(f"the sign-in page was never asked for. Started: {[p.args for p in started]}; still running: "
                          f"{[p.poll() is None for p in started]}; profile: {sorted(x.name for x in profile.iterdir())[:30]}; "
                          f"Chromium said:\n{said}")
            time.sleep(3)
            if os.name != "nt":
                # Headless, SIGTERM may not wait for Chromium's next write (about 30 s after a change): wait for it.
                # (Linux and macOS can read the database while it's open.)
                deadline = time.monotonic() + 60
                while time.monotonic() < deadline and not self.saved(profile, "session"):
                    time.sleep(2)
            self.assertTrue(window.is_open())
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/PID", str(started[0].pid)], capture_output=True)   # close the window
                try:
                    started[0].wait(30)
                except subprocess.TimeoutExpired:
                    subprocess.run(["taskkill", "/F", "/T", "/PID", str(started[0].pid)], capture_output=True)
            else:
                started[0].send_signal(signal.SIGTERM)
            started[0].wait(30)
            for _ in range(50):
                if not window.is_open():
                    break
                time.sleep(0.2)
            self.assertFalse(window.is_open(), "closed: Hoard stops waiting")
            window.wait_released()   # as the sign-in does, before Hoard reads the profile
            try:
                on_disk = [r[0] for r in browser._cookie_rows(profile, "SELECT name FROM cookies")]
            except browser.CookiesInUse as e:
                on_disk = f"still locked: {e}"
        finally:
            window.close()
            for proc in started:
                if proc.poll() is None:
                    proc.kill()
        with sync_playwright() as p:
            ctx = browser._launch(p, cfg, profile, headless=True)
            try:
                got = {c["name"]: c["value"] for c in ctx.cookies()}
            finally:
                ctx.close()
        self.assertEqual(got.get("session"), "signed-in",
                         f"cookies in the database after the window closed: {on_disk}; Hoard's window read: {sorted(got)}")


# Jinxxy's own data about your inventory (issues #275, #276), made up in the shapes its pages use (November 2026):
# getInventoryItems' items (each with its listing, and a gift's sender) and getGiftsReceived's gifts.
def jx_listing(name, user, slug, shown=None, public=True):
    return {"__typename": "ProductListing", "id": "9" + slug, "service": "jinxxy", "name": name, "url": slug,
            "has_public_page": public, "thumbnails": [{"url": "https://jinxxy-c.jinxxy-cdn.com/a/v.mp4", "content_type": "video/mp4"},
                                                       {"url": f"https://jinxxy-c.jinxxy-cdn.com/a/{slug}.webp", "content_type": "image/webp"}],
            "seller_name": shown or user, "user_username": user,
            "user": {"__typename": "User", "id": "7", "name": shown or user, "username": user}}


def jx_item(id_, listing, sender=None, revoked=False):
    gift = {"order_id": "5", "gifted_at": "2026-10-30T04:11:18Z", "sender": {"id": "3", "username": sender},
            "is_revoked": revoked} if sender else None
    return {"__typename": "InventoryItem", "id": id_, "listing": listing, "gift": gift,
            "item": {"id": "9", "name": listing["name"], "url": listing["url"], "user": {"id": "7", "username": listing["user_username"]}}}


def jx_gift(id_, listing, sender, status="ACCEPTED"):
    return {"__typename": "Gift", "id": "g" + id_, "status": status, "product": listing,
            "sender": {"__typename": "GiftUser", "id": "3", "name": sender, "username": sender.replace(" ", "")},
            "inventory_item": {"__typename": "InventoryItem", "id": id_} if status == "ACCEPTED" else None}


def jx_ssr(data):
    """The script a Jinxxy page hands its first data to Apollo with (JavaScript, not JSON: undefined in it)."""
    import json
    return ('<script>(window[Symbol.for("ApolloSSRDataTransport")] ??= []).push({"rehydrate":{"_R_a_":{"data":undefined,'
            '"loading":true}},"events":[{"type":"next","value":' + json.dumps(data).replace("<", "\\u003c") + '}]})</script>')


PAW = jx_listing("Paw Suit", "hyroe", "PawSuit", "Hyroe")
VISOR = jx_listing("Protogen Visor", "kitsustudio", "Visor", "Kitsu Studio")
HOODIE = jx_listing("Cozy Hoodie", "nova", "CozyHoodie", "Nova")
SCARF = jx_listing("Warm Scarf", "nova2", "Scarf", "Nova Two")


class JinxxyData(IsolatedTestCase):
    """What Jinxxy's pages load about your inventory: read as data, and only what's checked."""

    def test_the_data_a_page_came_with(self):
        script = jx_ssr({"data": {"inventory_items": {"payload": [jx_item("1001", PAW)]}}})
        tricky = script.replace('"loading":true', '"note":"a } and undefined, ] in a string","loading":true')
        values = library.jinxxy_ssr([tricky + script.replace("1001", "1002"), "no data here", 3])
        self.assertEqual(len(values), 2)
        self.assertIsNone(values[0]["rehydrate"]["_R_a_"]["data"], "JavaScript's undefined, as nothing")
        self.assertEqual(values[0]["rehydrate"]["_R_a_"]["note"], "a } and undefined, ] in a string")
        self.assertEqual(library.jinxxy_ssr(['(window[Symbol.for("ApolloSSRDataTransport")] ??= []).push(alert(1))']), [],
                         "only data, never anything to run")
        self.assertEqual(library.jinxxy_ssr(['(window[Symbol.for("ApolloSSRDataTransport")] ??= []).push({"a": [1, 2']), [],
                         "nor something cut off")

    def test_what_it_says_about_each_item(self):
        known = library.jinxxy_data([
            {"data": {"inventory_items": {"payload": [
                jx_item("1001", PAW), jx_item("1002", jx_listing("Hidden", "kitsustudio", "Hidden", public=False)),
                jx_item("1003", HOODIE, sender="kitsu"), jx_item("1005", VISOR, sender="kitsu", revoked=True),
                jx_item("1006", jx_listing("Odd", "../evil", "x")), jx_item("1007", jx_listing("Odd", "kitsu", "a/../../b"))]}}},
            {"data": {"auth_user": {"gifts_received": {"payload": [
                jx_gift("1004", SCARF, "Puzzle Cat"), jx_gift("1008", SCARF, "Not Yet", status="PENDING")]}}}}])
        self.assertEqual(known["1001"], {"name": "Paw Suit", "creator": "Hyroe", "creator_url": "https://jinxxy.com/hyroe",
                                         "page": "https://jinxxy.com/hyroe/PawSuit",
                                         "thumbnail": "https://jinxxy-c.jinxxy-cdn.com/a/PawSuit.webp"}, "its picture, not its video")
        self.assertIsNone(known["1002"].get("page"), "a product without a public page has none")
        self.assertEqual((known["1003"]["gift"], known["1003"]["gift_from"]), (True, "kitsu"))
        self.assertNotIn("gift", known["1005"], "a gift taken back isn't one")
        self.assertEqual((known["1004"]["creator"], known["1004"]["page"], known["1004"]["gift_from"]),
                         ("Nova Two", "https://jinxxy.com/nova2/Scarf", "Puzzle Cat"))
        self.assertNotIn("1008", known, "a gift not accepted isn't in your inventory")
        self.assertIsNone(known["1006"].get("creator_url"))
        self.assertIsNone(known["1006"].get("page"), "never an address made from something that isn't a name")
        self.assertIsNone(known["1007"].get("page"))
        self.assertNotIn("adult", known["1001"], "no content warnings in its data: not known from it")

    def test_whether_its_for_adults(self):
        """Where Jinxxy's data has a product's content warnings, they say whether it's for adults (Suggestive or
        Explicit: hoard/adult.py), so it's known with the refresh, without its page."""
        lace = {**jx_listing("Lace Set", "kitsu", "Lace"), "restrictions": ["CONTENT_SUGGESTIVE"]}
        dark = {**jx_listing("Dark Room", "kitsu", "Dark"), "restrictions": ["CONTENT_MATURE"]}
        hat = {**jx_listing("Straw Hat", "kitsu", "Hat"), "restrictions": []}
        known = library.jinxxy_data([{"data": {"inventory_items": {"payload": [
            jx_item("2001", lace), jx_item("2002", dark), jx_item("2003", hat), jx_item("2004", PAW)]}}}])
        self.assertEqual({k: v.get("adult") for k, v in known.items()}, {"2001": True, "2002": False, "2003": False, "2004": None})
        found = {f"/my/inventory/{n}": {"key": f"/my/inventory/{n}", "url": f"https://jinxxy.com/my/inventory/{n}", "name": "x",
                                        "creator": "Kitsu", "creator_url": "https://jinxxy.com/kitsu", "thumbnail": "t", "page": ""}
                 for n in ("2001", "2003", "2004")}
        library.jinxxy_merge(found, {}, known)
        items = {c["key"]: library.jinxxy_item(c) for c in found.values()}
        self.assertIs(items["/my/inventory/2001"]["adult"], True)
        self.assertIs(items["/my/inventory/2003"]["adult"], False)
        self.assertNotIn("adult", items["/my/inventory/2004"], "not known: its page says, later")

    def test_put_into_the_cards(self):
        """A card gets its page, its creator and its gift from the data; a gift only on the Gifts tab is added, and
        a gift card's profile link (who sent it) is never its creator."""
        found = {"/my/inventory/1001": {"key": "/my/inventory/1001", "url": "https://jinxxy.com/my/inventory/1001", "name": "Paw Suit",
                                        "creator": "Hyroe", "creator_url": "https://jinxxy.com/hyroe", "thumbnail": "t1", "page": ""},
                 "/my/inventory/1003": {"key": "/my/inventory/1003", "url": "https://jinxxy.com/my/inventory/1003", "name": "Cozy Hoodie",
                                        "creator": "Nova", "creator_url": "https://jinxxy.com/nova", "thumbnail": "t3", "page": ""}}
        gift_card = lambda n, name: {"key": f"/my/inventory/{n}", "url": f"https://jinxxy.com/my/inventory/{n}", "name": name,  # noqa: E731
                                     "creator": "Puzzle Cat", "creator_url": "https://jinxxy.com/PuzzleCat", "thumbnail": f"t{n}",
                                     "page": "", "gift_from": "Puzzle Cat"}
        gifts = {"/my/inventory/1004": gift_card(1004, "Warm Scarf"), "/my/inventory/1009": gift_card(1009, "Mystery Box")}
        known = library.jinxxy_data([{"payload": [jx_item("1001", PAW), jx_item("1003", HOODIE, sender="kitsu"),
                                                  jx_gift("1004", SCARF, "Puzzle Cat")]}])
        library.jinxxy_merge(found, gifts, known)
        items = {i["id"]: i for i in (library.jinxxy_item(c) for c in found.values())}
        self.assertEqual(sorted(items), ["1001", "1003", "1004", "1009"])
        self.assertEqual((items["1001"]["page"], items["1001"]["gift"]), ("https://jinxxy.com/hyroe/PawSuit", False))
        self.assertNotIn("gift_from", items["1001"])
        self.assertEqual((items["1003"]["creator"], items["1003"]["gift"], items["1003"]["gift_from"]), ("Nova", True, "kitsu"))
        self.assertEqual((items["1004"]["creator"], items["1004"]["creator_url"], items["1004"]["page"], items["1004"]["gift_from"]),
                         ("Nova Two", "https://jinxxy.com/nova2", "https://jinxxy.com/nova2/Scarf", "Puzzle Cat"))
        self.assertEqual((items["1009"]["creator"], items["1009"]["creator_url"], items["1009"]["gift"]), ("Unknown creator", None, True),
                         "without Jinxxy's data, a gift's creator is unknown, never who sent it")
        self.assertNotIn("gift_from", library.item("jinxxy", "1", gift_from="Someone"), "only a gift has a sender")

    def test_who_a_gift_card_is_from(self):
        self.assertEqual(library.jinxxy_gift_sender({"lines": ["Cozy Hoodie", "A gift from Puzzle Cat", "Gifted on", "10/30/2026"]}), "Puzzle Cat")
        self.assertEqual(library.jinxxy_gift_sender({"lines": ["Cozy Hoodie", "A gift from", "Puzzle Cat"]}), "Puzzle Cat")
        self.assertIsNone(library.jinxxy_gift_sender({"lines": ["Cozy Hoodie", "Nova"]}))


def jx_card(n, name, creator=None, sender=None):
    """A card on Jinxxy's inventory: a product's, or (with sender) one on its Gifts tab."""
    by = f'<a href="/{creator.lower().replace(" ", "")}">{creator}</a>' if creator else ""
    gift = f'<p>A gift from <a href="/{sender.replace(" ", "")}">{sender}</a></p><p>Gifted on</p><p>10/30/2026</p>' if sender else ""
    return (f'<div class="card"><a href="/my/inventory/{n}"><img src="https://cdn.jinxxy.com/p{n}.png" width="220" height="220" alt="{name}"></a>'
            f'<a href="/my/inventory/{n}"><h3>{name}</h3></a>{by}{gift}</div>')


def jx_inventory(products, gifts, first_data, more_data, gifts_data):
    """Jinxxy's inventory, as its page behaves: its first items' data in a script, more asked of its API as it loads,
    and a Gifts tab that, chosen, shows the gifts and asks the API for them."""
    import json
    return (f'<html>{HEAD}<body>{TOP}<div>{SIDE}<main><h1>Inventory</h1>'
            '<div role="tablist"><button role="tab" id="radix-_r_1_-trigger-products" aria-selected="true">Products</button>'
            '<button role="tab" id="radix-_r_1_-trigger-gifts" aria-selected="false" onclick="gifts()">Gifts</button></div>'
            f'<div id="panel" role="tabpanel" class="grid">{"".join(products)}</div></main></div>'
            + jx_ssr(first_data) +
            '<script>const ask = q => fetch("https://api.jinxxy.com/graphql", {method: "POST", body: JSON.stringify({query: q})});'
            'ask("getInventoryItems");'
            f'function gifts() {{ document.getElementById("panel").innerHTML = {json.dumps("".join(gifts))}; ask("getGiftsReceived"); }}</script>'
            '</body></html>'), {"getInventoryItems": more_data, "getGiftsReceived": gifts_data}


@unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
class JinxxyGifts(IsolatedTestCase):
    """Issues #275, #276: a refresh reads Jinxxy's own data as its pages load it, so gifts are gifts (and who sent
    them), and each product's page is known without opening its item's page."""

    def test_a_refresh(self):
        import json
        pw = sync_playwright().start()
        self.addCleanup(pw.stop)
        browser = pw.chromium.launch()
        self.addCleanup(browser.close)
        page_html, api = jx_inventory(
            [jx_card(1001, "Paw Suit", "Hyroe"), jx_card(1002, "Protogen Visor", "Kitsu Studio"), jx_card(1003, "Cozy Hoodie", "Nova")],
            [jx_card(1003, "Cozy Hoodie", sender="kitsu"), jx_card(1004, "Warm Scarf", sender="Puzzle Cat")],
            {"data": {"inventory_items": {"payload": [jx_item("1001", PAW), jx_item("1003", HOODIE, sender="kitsu")]}}},
            {"data": {"inventory_items": {"payload": [jx_item("1002", VISOR)]}}},
            {"data": {"auth_user": {"gifts_received": {"payload": [jx_gift("1004", SCARF, "Puzzle Cat")]}}}})
        asked = []

        def answer(route):
            url = route.request.url
            asked.append(url)
            if url.startswith("https://api.jinxxy.com/"):
                q = json.loads(route.request.post_data or "{}").get("query")
                route.fulfill(status=200, content_type="application/graphql-response+json",
                              headers={"access-control-allow-origin": "https://jinxxy.com"}, body=json.dumps(api.get(q, {})))
            elif "cdn." in url or url.endswith(".png"):
                route.fulfill(status=200, content_type="image/png", body=b"\x89PNG\r\n\x1a\n")
            else:
                route.fulfill(status=200, content_type="text/html; charset=utf-8", body=page_html)
        ctx = browser.new_context(viewport={"width": 1400, "height": 950})
        ctx.route("**/*", answer)
        real = library.scroll_inventory
        with mock.patch.object(library, "scroll_inventory", lambda page, read, **kw: real(page, read, settle_ms=50, wait_ms=80, **kw)), \
                mock.patch.object(library, "settle", lambda page, ms=0: page.wait_for_timeout(min(ms, 300))):
            items = {i["id"]: i for i in library.fetch_jinxxy(ctx, {**config.DEFAULT_CONFIG, "request_delay": 0}, lambda m: None)}
        self.assertEqual(sorted(items), ["1001", "1002", "1003", "1004"], "the gift only on the Gifts tab, too")
        self.assertEqual({k: (i["page"], i["gift"]) for k, i in items.items()},
                         {"1001": ("https://jinxxy.com/hyroe/PawSuit", False), "1002": ("https://jinxxy.com/kitsustudio/Visor", False),
                          "1003": ("https://jinxxy.com/nova/CozyHoodie", True), "1004": ("https://jinxxy.com/nova2/Scarf", True)})
        self.assertEqual((items["1003"]["creator"], items["1003"]["gift_from"]), ("Nova", "kitsu"))
        self.assertEqual((items["1004"]["creator"], items["1004"]["gift_from"]), ("Nova Two", "Puzzle Cat"))
        self.assertEqual([u for u in asked if "/my/inventory/" in u], [], "no item's own page opened")

    def test_a_saved_gifts_page(self):
        """A page saved from Jinxxy's Gifts tab (its links left relative, its cards where its scripts would have put
        them, and its data in a script) was read offline, with none of it run. From 5.2.1 it isn't read at all."""
        html = (f'<html>{HEAD}<body>{TOP}<div>{SIDE}<main><h1>Inventory</h1><div id="panel"></div></main></div>'
                f'<div hidden id="S:1">{jx_card(1004, "Warm Scarf", sender="Puzzle Cat")}{jx_card(1010, "Bell Collar", sender="kitsu")}</div>'
                + jx_ssr({"data": {"auth_user": {"gifts_received": {"payload": [jx_gift("1004", SCARF, "Puzzle Cat"),
                                                                                  jx_gift("1010", jx_listing("Bell Collar", "kitsu", "Bell"), "kitsu")]}}}})
                + "</body></html>")
        # 5.2.1: not read, named for Jinxxy or found to be its page (whether Jinxxy allows even that hasn't been said:
        # stores/policy.py); the page's reader is still there, for the day it may be
        saved_from = "<!-- saved from url=(0031)https://jinxxy.com/my/inventory -->"   # (how it's told apart, unnamed)
        for named in ("jinxxy", None):
            (result,) = library.import_saved_pages(config.DEFAULT_CONFIG, [("Inventory - Jinxxy.html", saved_from + html)], named)
            self.assertNotIn("items", result, named)
            self.assertIn("Jinxxy doesn't allow apps", result["error"], named)


class JinxxyPaging(IsolatedTestCase):

    def test_only_jinxxys_own_pages_are_followed(self):
        from hoard import library
        got = library.jinxxy_inventory_pages([
            "https://jinxxy.com/my/inventory?page=2", "https://evil.example/my/inventory?page=3",
            "https://jinxxy.com.evil.example/my/inventory?page=4", "http://jinxxy.com/my/inventory?page=5",
            "https://jinxxy.com/my/inventory", "https://jinxxy.com/other?page=6"])
        self.assertEqual(got, ["https://jinxxy.com/my/inventory?page=2"])


if __name__ == "__main__":
    unittest.main()
