"""Sets (the Sets tab, Downloads, and Hoard for Unity's Import set): products you group to use together, such as an
avatar, its outfits and hair, and the shaders they need: downloaded or not, and yours or not yet (a set someone
shared with you lists what to buy, and where).

Kept in sets.json in Hoard's app-data folder: {"sets": [{"id", "name", "items": [product key, ...], "note"?,
"photos"?: [address, ...], "picture"?: "<version>.<png|jpg|webp>", "products"?: {product key: {"store", "id", "name",
"creator", "url", "thumbnail"}}, "marks"?: {photo address: [[product key, x, y], ...]},
"short"?: {"id", "key", "token", "expires", "made"}}]}. "marks" are where each product is on a photo (issue #346): x
and y from 0 to 1000, of the photo's width and height, so they line up at whatever size it's shown. A set's picture, if you chose one for its tile, is beside it in set-pictures/, as
"<set id>-<picture>" (a new name each time, so a page never shows the one it replaced). A
product is known by the same key your tags use (tags.tag_key), so a set keeps its products whichever store or library
folder they're in; "products" remembers what each was when it was added (its store page and picture), so a set can be
shown and shared whether or not it's in your library. catalog.json lists each set by its downloaded products' folders,
for Hoard for Unity. Every change re-reads the file under a lock.

A set is shared as a code (share_code): the set itself, packed into a link to the set viewer on Hoard's website
(VIEWER), after its "#", which a browser never sends anywhere. Nothing is uploaded: the viewer reads the code in the
page, and shows each product's picture from its store's own image host, and the sharer's photos from the photo sites
in PHOTO_HOSTS (links they made there). The same code, pasted into Hoard, adds the set (from_code).

A set can also have a short link (shortlinks.py): its code kept on Hoard's share server for 14 days, locked with a
key that's only in the link. "short" is that link's id and key, the token that lets this Hoard update or delete it,
when it runs out, and "made", which code it holds (code_mark), so the page can say when the set has changed since.
A short link that has run out is dropped when the file is read, leaving when it did ("short_ended") for the set to
say so until it has a new one.
"""
from __future__ import annotations

from . import storage

import base64
import copy
import hashlib
import html
import json
import re
import secrets
import threading
import time
import zlib
from pathlib import Path
from urllib.parse import quote, urlparse, urlsplit, urlunparse

from .paths import data_dir
from .safety import STORE_LINK_SITES, DataFileError, chosen_picture, clean_text
from .storage import read_document as read_json_file, write_document as write_file_safely
from .shortlinks import CODE as SHORT_CODE, ID as SHORT_ID, KEY as SHORT_KEY, PREFIX as SHORT_PREFIX, TOKEN as SHORT_TOKEN
from .shortlinks import fits as fits_short_link
from .tags import TAG_KEY_RX, tag_key

MAX_SETS = 200
MAX_ITEMS = 500
MAX_WISH_ITEMS = 5000             # a wishlist read from a store holds what the store's list does (Booth's can be long)
NAME_LENGTH = 60
NOTE_LENGTH = 1000
MAX_PHOTOS = 8
MAX_MARKS = 30                    # products marked on one photo (issue #346)
MAX_URL = 600
VIEWER = "https://hoard.furryup.link/set.html"
CODE_PREFIX = "H1."
MAX_CODE = 256 * 1024             # characters of a code (a set of 500 products is well under it)
MAX_CODE_JSON = 1024 * 1024       # what a code may unpack to: a bomb stops here
STORES = tuple(STORE_LINK_SITES)  # the stores a shared product can be from (not Local: your own files stay yours)
STORE_LABELS = {"booth": "Booth", "gumroad": "Gumroad", "jinxxy": "Jinxxy", "payhip": "Payhip", "itch": "itch.io"}
# where store pictures come from: a shared product's picture is shown only from its store's own image host. One of a
# store Hoard no longer reaches (stores/policy.py) is kept as it was, and shown only as Hoard saved it before
# (library.fetch_picture never fetches it); a set shared with one of its products carries no picture of it
# (share_rows), and the website's viewer loads none
STORE_IMAGE_HOSTS = {"booth": ("booth.pximg.net",), "gumroad": ("public-files.gumroad.com",),
                     "jinxxy": ("jinxxy-c.jinxxy-cdn.com",), "payhip": ("images.payhip.com",), "itch": ("img.itch.zone",)}
# the photo sites a sharer's own photos can be on (Hoard hosts nothing): links to pictures, https only
PHOTO_HOSTS = ("i.imgur.com", "i.gyazo.com", "pbs.twimg.com", "cdn.bsky.app", "i.redd.it", "i.postimg.cc", "i.ibb.co",
               "cdn.discordapp.com", "media.discordapp.net", "booth.pximg.net", "img.itch.zone",
               "public-files.gumroad.com")

# photo sites' own pages for a picture (imgur.com/<id>, a Bluesky post...), as people copy them: Hoard reads the page
# for the picture it shows (photo_from_page), from that site only
PHOTO_PAGES = ("imgur.com", "gyazo.com", "ibb.co", "postimg.cc", "postimages.org", "bsky.app", "reddit.com", "x.com",
               "twitter.com")
PAGE_HOSTS = tuple(p for site in PHOTO_PAGES for p in (site, "www." + site, "old." + site, "m." + site))
_URL_SAFE = "/%:@!$&'()*+,;=-._~"   # what stays as it is in a page link's path and query; anything else is %-escaped
MAX_PHOTO_PAGE = 2 * 1024 * 1024
PICTURE_NAME = re.compile(r"[0-9a-f]{8}\.(?:png|jpg|webp)")   # a set's "picture"
CODE_MARK = re.compile(r"[0-9a-f]{16}")                        # a short link's "made"
_lock = storage.metadata_lock
# sets.json as last read and checked, by path: (its stamp, what SetStore.view returns), read again when it changes
_read: dict[str, tuple] = {}
_read_lock = threading.Lock()


def clean_dependencies(value) -> list[str]:
    """At most 30 set-wide requirements, kept as plain text."""
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(clean_text(x, 120) for x in value[:30] if isinstance(x, str) and clean_text(x, 120)))


def sets_file() -> Path:
    """Where your sets and wishlists are kept."""
    return data_dir() / "sets.json"


def pictures_dir() -> Path:
    """Where the pictures you choose for your sets are kept."""
    return data_dir() / "set-pictures"


def picture_file(s: dict) -> Path | None:
    """Where a set's own picture is, if it has one and it's there (a backup brings the set, not its picture)."""
    name = s.get("picture")
    if not (isinstance(name, str) and PICTURE_NAME.fullmatch(name)):
        return None
    f = pictures_dir() / f"{s['id']}-{name}"
    return f if f.is_file() and not f.is_symlink() else None


def own_picture_file(s: dict, name) -> Path | None:
    """Where the picture you chose for one of a wishlist's products is (its "own_picture", Fill in), if one of its
    products has that one and it's there."""
    if not (isinstance(name, str) and PICTURE_NAME.fullmatch(name)) or not any(
            isinstance(p, dict) and p.get("own_picture") == name for p in (s.get("products") or {}).values()):
        return None
    f = pictures_dir() / f"{s['id']}-{name}"
    return f if f.is_file() and not f.is_symlink() else None


def _tidy_pictures(sets: list[dict]) -> None:
    """Delete the pictures no set has any more (replaced, taken off, or their set deleted), a set's own or one you
    chose for one of its products."""
    keep = {f"{s['id']}-{s['picture']}" for s in sets if s.get("picture")} | {
        f"{s['id']}-{p['own_picture']}" for s in sets for p in (s.get("products") or {}).values()
        if isinstance(p, dict) and p.get("own_picture")}
    try:
        found = list(pictures_dir().iterdir()) if pictures_dir().is_dir() else []
    except OSError:
        return
    for f in found:
        if f.name not in keep and re.fullmatch(r"[0-9A-Za-z]{1,16}-" + PICTURE_NAME.pattern, f.name) and f.is_file():
            f.unlink(missing_ok=True)


def clean_name(value) -> str:
    """A set's name, cleaned and cut short."""
    return clean_text(value, NAME_LENGTH) if isinstance(value, str) else ""


def _https_on(value, hosts) -> str | None:
    """value if it's a plain https address (no user name, no other port) on one of these hosts, else None."""
    if not isinstance(value, str) or len(value) > MAX_URL:
        return None
    try:
        u = urlparse(value.strip())
        port = u.port
    except ValueError:
        return None
    host = (u.hostname or "").rstrip(".").lower()
    if u.scheme != "https" or u.username or u.password or port not in (None, 443) or not host.isascii():
        return None
    return value.strip() if host in hosts else None


def clean_marks(value, photos: list[str], items: list[str]) -> dict:
    """A set's marks on its photos (issue #346), checked: only on photos it has, only for products in it, each once a
    photo, at most MAX_MARKS a photo, and each place a whole number from 0 to 1000 (of the photo's width, then its
    height)."""
    if not isinstance(value, dict):
        return {}
    inside, out = set(items), {}
    for url in photos:
        seen, kept = set(), []
        for m in (value.get(url) if isinstance(value.get(url), list) else [])[:MAX_MARKS * 2]:
            if not (isinstance(m, list) and len(m) == 3 and m[0] in inside and m[0] not in seen and
                    all(isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 1000 for v in m[1:])):
                continue
            seen.add(m[0])
            kept.append([m[0], m[1], m[2]])
        if kept:
            out[url] = kept[:MAX_MARKS]
    return out


def photo_url(value) -> str | None:
    """A sharer's photo: an https link on one of the photo sites (PHOTO_HOSTS), or None."""
    return _https_on(value, PHOTO_HOSTS)


def photo_page(value) -> str | None:
    """A page on one of the photo sites (PHOTO_PAGES, or www., old., m. of one) rather than a picture, or None. Its
    address is put back together from Hoard's own list of those sites (the host) and the link's path and query, so
    reading the page only ever asks one of those sites, whatever was pasted."""
    u = _https_on(value, PAGE_HOSTS)
    if not u or photo_url(u):
        return None
    parts = urlsplit(u)   # (not urlparse: that takes a last ;part off the path)
    host = next(h for h in PAGE_HOSTS if h == (parts.hostname or "").rstrip(".").lower())
    query = quote(parts.query, safe=_URL_SAFE + "?")
    return f"https://{host}{quote(parts.path or '/', safe=_URL_SAFE)}" + (f"?{query}" if query else "")


def _tidy_picture(value: str) -> str:
    """A page's picture as the photo site serves it in full: Imgur's "?fb" is a crop of it for link previews, and
    Reddit's preview.redd.it is i.redd.it's picture, resized."""
    u = urlparse(value)
    if u.hostname == "i.imgur.com":
        return f"https://i.imgur.com{u.path}"
    if u.hostname == "preview.redd.it" and re.fullmatch(r"/[\w-]+\.(?:jpe?g|png|gif|webp)", u.path, re.I):
        return f"https://i.redd.it{u.path}"
    return value


_META = re.compile(r"<meta\b[^>]*>", re.I)
_CONTENT = re.compile(r"""\bcontent\s*=\s*(["'])(.*?)\1""", re.I | re.S)


def picture_on_page(text: str) -> str | None:
    """The picture a photo site's page shows (its og:image, else twitter:image), as a photo link Hoard takes."""
    tags = _META.findall(text[:MAX_PHOTO_PAGE]) if isinstance(text, str) else []
    for name in ("og:image", "og:image:url", "og:image:secure_url", "twitter:image", "twitter:image:src"):
        said = re.compile(r"""\b(?:property|name)\s*=\s*["']""" + re.escape(name) + r"""["']""", re.I)
        for tag in tags:
            m = _CONTENT.search(tag) if said.search(tag) else None
            found = photo_url(_tidy_picture(html.unescape(m.group(2)).strip())) if m else None
            if found:
                return found
    return None


def photo_from_page(value, fetch) -> str:
    """The picture behind a photo site's page link (photo_page), read from the page: fetch(url) gives the page's
    text, or None. An Imgur picture's page that can't be read is still Imgur's picture. Raises ValueError, saying
    what to paste instead."""
    page = photo_page(value)
    if not page:
        raise ValueError("Paste a link to a picture on a photo site Hoard knows, or to its page there.")
    found = picture_on_page(fetch(page))
    single = re.fullmatch(r"https://(?:www\.|m\.)?imgur\.com/([A-Za-z0-9]{5,8})/?", page)
    if not found and single:
        found = f"https://i.imgur.com/{single.group(1)}.jpeg"
    if not found:
        raise ValueError("Hoard couldn't find a picture on that page. Open the picture itself, then copy its own "
                         "link (right-click it, Copy image address).")
    return found


def holds_adult(s: dict, adult_keys: set, not_adult) -> bool:
    """Whether a set holds a product for adults, as /api/sets works it out (an Adult set, issue #337), for the views'
    lists of sets: one of its products for adults in your library (adult_keys), or one its store or whoever shared it
    said is (what's known of it), unless you said it isn't (not_adult). Settings' Products for adults, turned off,
    leaves such a set out everywhere (issue #422)."""
    known = s.get("products") if isinstance(s.get("products"), dict) else {}
    return any(k in adult_keys or (isinstance(known.get(k), dict) and known[k].get("adult") is True and k not in not_adult)
               for k in s.get("items") or [])


def product_picture(store, value) -> str | None:
    """A product's picture: an https address on its store's own image host, or None."""
    return _https_on(value, STORE_IMAGE_HOSTS.get(store, ())) if isinstance(store, str) else None


def cache_pictures(ids=None, progress=lambda line: None, stop=lambda: False) -> dict:
    """Issue #471: the pictures of the products in these sets and wishlists (by id; every one, without ids), yours or
    not, fetched now and kept, so they show without a connection, and in a list you've never opened. Each is fetched
    from its store's own image host and kept on disk by library.fetch_picture (once, whichever lists it's in: the
    same picture is never fetched twice), which reads one it has kept before asking again. One that can't be had
    now (offline, gone) is left for the next time: nothing is kept for it. A store Hoard no longer reaches is only
    read from disk. Returns {"pictures", "saved"}: how many there are, and how many are kept now."""
    from concurrent.futures import ThreadPoolExecutor
    from .library import STORES, fetch_picture, picture_saved
    wanted = None if ids is None else set(ids)
    urls: dict[str, str] = {}   # (each picture once, by its address: its store's)
    for s in SetStore().load()["sets"]:
        if wanted is not None and s.get("id") not in wanted:
            continue
        for key in s.get("items") or []:
            p = (s.get("products") or {}).get(key)
            store = p.get("store") if isinstance(p, dict) else None
            url = product_picture(store, p.get("thumbnail")) if store in STORES else None
            if url:
                urls.setdefault(url, store)
    done = saved = 0

    def one(url: str, store: str):
        """One picture, from its store's image host (redirects too), or None (stopped, or it couldn't be had)."""
        if stop():
            return None
        if picture_saved(url):   # (kept already: not read again, every list's pictures each run)
            return True
        return fetch_picture(url, STORES[store]["referer"], hosts=STORE_IMAGE_HOSTS[store])
    with ThreadPoolExecutor(max_workers=4) as pool:
        for got in pool.map(lambda item: one(*item), urls.items()):
            done += 1
            saved += bool(got)
            if done % 10 == 0 or done == len(urls):
                progress(f"Saving the pictures of sets and wishlists for offline use: {done} of {len(urls)}")
    return {"pictures": len(urls), "saved": saved}


def clean_note(value) -> str:
    """A set's note: its lines, each made safe as a name is, at most 20 of them and NOTE_LENGTH characters."""
    if not isinstance(value, str):
        return ""
    lines = [clean_text(line, NOTE_LENGTH) for line in value.replace("\r\n", "\n").split("\n")[:20]]
    return "\n".join(lines).strip()[:NOTE_LENGTH].strip()


# Store sites' own parts, never a creator's: a library, an account, a checkout (Booth's accounts.booth.pm, Gumroad's
# app.gumroad.com, where your purchases are) and the like
_NOT_A_SHOP = {"www", "app", "accounts", "manage", "api", "assets", "help", "support", "checkout", "auth", "login"}
_JINXXY_NOT_A_CREATOR = {"my", "market", "api", "auth", "cart", "checkout", "about", "login", "signup", "settings",
                         "search", "help", "support", "feedback", "terms-of-service", "privacy-policy", "refund-policy",
                         "_next", "static", "admin"}
_SEGMENT = re.compile(r"[A-Za-z0-9_.~-]{1,120}")
_BOOTH_ITEM = re.compile(r"/(?:[a-z]{2}(?:-[a-z]+)?/)?items/\d{1,12}")


def product_link(store, value) -> str | None:
    """A product's public page on its store, or its creator's (https, without its query or anything after #), or
    None. Never a page of the buyer's own: a Gumroad purchase's link is its download page (gumroad.com/d/...),
    which opens its files for whoever has it; Jinxxy's is the buyer's inventory; an itch.io download page carries
    its key. Only the stores' own websites (not a site added on one computer), so a shared link is the same
    everywhere. A Booth item's page that names no language is its English one. site/set.js checks the same way."""
    if not isinstance(store, str) or store not in STORE_LINK_SITES or not isinstance(value, str) or len(value) > MAX_URL:
        return None
    try:
        u = urlparse(value.strip())
        port = u.port
    except ValueError:
        return None
    host = (u.hostname or "").rstrip(".").lower()
    if u.scheme != "https" or u.username or u.password or port not in (None, 443) or not host.isascii():
        return None
    path = u.path.rstrip("/")

    def shop(site: str) -> bool:   # <creator>.site, one level down, not one of the site's own
        name, _, rest = host.partition(".")
        return rest == site and re.fullmatch(r"[a-z0-9-]{1,63}", name) is not None and name not in _NOT_A_SHOP
    on = lambda site: host in (site, "www." + site)   # noqa: E731
    segs = path.split("/")[1:] if path else []
    if store == "booth":
        ok = (on("booth.pm") and _BOOTH_ITEM.fullmatch(path)) or (shop("booth.pm") and (not path or _BOOTH_ITEM.fullmatch(path)))
    elif store == "gumroad":
        ok = (on("gumroad.com") or shop("gumroad.com")) and re.fullmatch(r"/l/[A-Za-z0-9_-]{1,80}", path) or (shop("gumroad.com") and not path)
    elif store == "jinxxy":
        ok = (on("jinxxy.com") and 1 <= len(segs) <= 2 and all(_SEGMENT.fullmatch(x) for x in segs)
              and segs[0].lower() not in _JINXXY_NOT_A_CREATOR and (len(segs) == 1 or segs[1].lower() not in ("products", "lists", "posts")))
    elif store == "payhip":
        ok = on("payhip.com") and re.fullmatch(r"/b/[A-Za-z0-9]{1,20}", path)
    else:   # itch.io: a project's page, or its creator's
        ok = shop("itch.io") and (not path or re.fullmatch(r"/[A-Za-z0-9_-]{1,120}", path))
    if ok and store == "booth" and on("booth.pm") and path.startswith("/items/"):
        path = "/en" + path   # booth.pm/items/<id> doesn't open the item for everyone: its English page does
    return f"https://{host}{path}" if ok else None


def public_page(store, *links) -> str | None:
    """The first of links that's a public page on the store (product_link), or None: what's shared or copied for a
    product (its public page, else its store link when that's a public one), never a page of the buyer's own."""
    return next((u for u in (product_link(store, x) for x in links) if u), None)


def clean_price(value) -> dict | None:
    """A price as a wishlist keeps it (wishlists.parse_price's shape): {"text", "amount", "currency"}, checked."""
    if not isinstance(value, dict):
        return None
    text, amount, cur = value.get("text"), value.get("amount"), value.get("currency")
    if not isinstance(text, str) or not text.strip() or isinstance(amount, bool) or not isinstance(amount, (int, float)) \
            or not 0 <= amount < 10 ** 9 or not isinstance(cur, str) or not re.fullmatch(r"[A-Z]{3}|", cur):
        return None
    return {"text": clean_text(text, 40), "amount": float(amount), "currency": cur}


MAX_TARGETS = 2000   # target prices kept (issue #457): one for each product on your wishlists, at most


def clean_target(value) -> dict | None:
    """A target price you set on a product on a wishlist (issue #457): {"amount", "currency"}, in its price's own
    currency ("" where its store's price names none), checked."""
    if not isinstance(value, dict):
        return None
    amount, cur = value.get("amount"), value.get("currency")
    if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount != amount or not 0 < amount < 10 ** 9 \
            or not isinstance(cur, str) or not re.fullmatch(r"[A-Z]{3}|", cur):
        return None
    return {"amount": round(float(amount), 4), "currency": cur}


def outside_link(value) -> str | None:
    """A product's page on a site that isn't one of the stores (one a Jinxxy list sends you to): a plain https
    address on a public name (not a number address, nor this computer's), without anything after #; else None. Shown
    in Hoard only: a shared set leaves it out, as its viewer opens only the stores' own pages."""
    if not isinstance(value, str) or len(value) > MAX_URL:
        return None
    try:
        u = urlparse(value.strip())
        port = u.port
    except ValueError:
        return None
    host = (u.hostname or "").rstrip(".").lower()
    if u.scheme != "https" or u.username or u.password or port not in (None, 443) or not host.isascii() \
            or "." not in host or ":" in host or re.fullmatch(r"[\d.]+", host) or host.endswith((".localhost", ".local")):
        return None
    return urlunparse(("https", host, u.path or "/", "", u.query, ""))


MAX_SHARED_TAGS = 8   # a product's own tags (its creator's, from its store) a set keeps and shares, at most (#469)


def shared_tags(value) -> list[str]:
    """A product's tags as a set keeps and shares them (issue #469): its creator's own, from its store, never yours;
    each one's words at most 30 characters, each once, MAX_SHARED_TAGS at most."""
    out: list[str] = []
    for t in value if isinstance(value, list) else []:
        t = clean_text(t, 30).strip() if isinstance(t, str) else ""
        if t and t not in out:
            out.append(t)
        if len(out) >= MAX_SHARED_TAGS:
            break
    return out


_WHEN = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?")


def note_price(new: dict, old: dict, when: str) -> bool:
    """A product read again (a wishlist's, or a set's prices: issue #472): what it cost before a change is kept as
    "was", and a drop in its own currency found by this read as "dropped" (when). The same price read again keeps
    both as they were, so a sale isn't found again; a dearer price, or one in another currency, is no drop. Returns
    whether this read found it cheaper."""
    price, before = new.get("price"), old.get("price")
    if before and price and (before["amount"], before["currency"]) != (price["amount"], price["currency"]):
        new["was"] = before
        new.pop("dropped", None)
        if price["currency"] == before["currency"] and price["amount"] < before["amount"]:
            new["dropped"] = when
            return True
        return False
    if old.get("was") and price:
        new["was"] = old["was"]
        if old.get("dropped"):
            new["dropped"] = old["dropped"]
    return False


def clean_product(p) -> dict | None:
    """What a set remembers of one product, checked: its store, id, name, creator, store page and picture, and its
    page elsewhere when it has none on its store (outside_link)."""
    if not isinstance(p, dict) or not isinstance(p.get("store"), str):
        return None
    store = p["store"].lower()
    if store not in STORES and store != "local":
        return None
    name = clean_text(p.get("name"), 300) if isinstance(p.get("name"), str) else ""
    if not name:
        return None
    out = {"store": store, "name": name}
    creator = clean_text(p.get("creator"), 200) if isinstance(p.get("creator"), str) else ""
    if creator:
        out["creator"] = creator
    if isinstance(p.get("id"), (str, int)) and re.fullmatch(r"[\w.-]{1,80}", str(p["id"])):
        out["id"] = str(p["id"])
    url, picture = product_link(store, p.get("url")), product_picture(store, p.get("thumbnail"))
    if url:
        out["url"] = url
    elif outside_link(p.get("elsewhere")):
        out["elsewhere"] = outside_link(p.get("elsewhere"))
    if picture:
        out["thumbnail"] = picture
    for k in ("price", "was"):   # on a wishlist: what it costs, and what it cost before a change
        price = clean_price(p.get(k))
        if price:
            out[k] = price
    if out.get("was") and isinstance(p.get("dropped"), str) and _WHEN.fullmatch(p["dropped"]):
        out["dropped"] = p["dropped"]   # (when a read found it cheaper: issue #472)
    if p.get("adult") is True:   # its store, or whoever shared it, says it's for adults (hoard/adult.py)
        out["adult"] = True
    if p.get("bookmark") is True:   # a link whose page Hoard doesn't read (wishlists.bookmark_of): you fill it in
        out["bookmark"] = True
    if isinstance(p.get("own_picture"), str) and PICTURE_NAME.fullmatch(p["own_picture"]):
        out["own_picture"] = p["own_picture"]   # (the picture you chose for it: own_picture_file)
    if shared_tags(p.get("store_tags")):   # its creator's tags, as its store has them (issue #469)
        out["store_tags"] = shared_tags(p["store_tags"])
    return out


def clean_short(rec) -> dict | None:
    """A set's short link as sets.json keeps it, every part checked; None for one that's damaged or has run out."""
    if not isinstance(rec, dict):
        return None
    sid, key, token, made, expires = (rec.get(k) for k in ("id", "key", "token", "made", "expires"))
    if not (isinstance(sid, str) and SHORT_ID.fullmatch(sid) and isinstance(key, str) and SHORT_KEY.fullmatch(key)
            and isinstance(token, str) and SHORT_TOKEN.fullmatch(token) and isinstance(made, str)
            and CODE_MARK.fullmatch(made) and isinstance(expires, int) and not isinstance(expires, bool)):
        return None
    return {"id": sid, "key": key, "token": token, "expires": expires, "made": made} if expires > time.time() else None


def code_mark(code: str) -> str:
    """Which code a short link holds, to tell whether the set has changed since (not the code itself)."""
    return hashlib.sha256(code.encode()).hexdigest()[:16]


class SetStore:
    """Your sets and wishlists (sets.json): read checked, changed under a lock, and written safely."""
    def __init__(self, path: Path | None = None):
        self.path = path or sets_file()

    @staticmethod
    def sanitize(raw) -> dict:
        """sets.json as read, checked: each set and its products kept only as Hoard writes them, at most MAX_SETS."""
        out = {"sets": []}
        seen = set()
        for s in (raw.get("sets") if isinstance(raw, dict) and isinstance(raw.get("sets"), list) else [])[:MAX_SETS]:
            if not isinstance(s, dict) or not isinstance(s.get("id"), str) or not s["id"].isalnum() or len(s["id"]) > 16:
                continue
            name = clean_name(s.get("name"))
            if not name or s["id"] in seen:
                continue
            seen.add(s["id"])
            items = []
            for k in s.get("items") if isinstance(s.get("items"), list) else []:
                if isinstance(k, str) and TAG_KEY_RX.match(k) and k not in items:
                    items.append(k)
            placeholders = s.get("placeholders") if isinstance(s.get("placeholders"), dict) else {}
            wish = s.get("kind") == "wishlist"
            one = {"id": s["id"], "name": name, "items": items[:MAX_WISH_ITEMS if wish else MAX_ITEMS]}
            planned = {k: clean_name(v) for k, v in placeholders.items()
                       if k in one["items"] and k.startswith("local:planned") and clean_name(v)}
            if planned:
                one["placeholders"] = planned
            if wish:   # a wishlist (issue #158); read from a store's list ("source"), when it was read last
                one["kind"] = "wishlist"
                src = s.get("source") if isinstance(s.get("source"), dict) else {}
                if src.get("store") in STORES and isinstance(src.get("list"), str) and clean_text(src["list"], 60):
                    one["source"] = {"store": src["store"], "list": clean_text(src["list"], 60)}
                if isinstance(s.get("read"), str) and re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:]{8}Z", s["read"]):
                    one["read"] = s["read"]
            if clean_dependencies(s.get("dependencies")):
                one["dependencies"] = clean_dependencies(s["dependencies"])
            note = clean_note(s.get("note"))
            if note:
                one["note"] = note
            photos = list(dict.fromkeys(u for u in (photo_url(x) for x in (s.get("photos") or [])[:MAX_PHOTOS]
                                                    if isinstance(s.get("photos"), list)) if u))
            if photos:
                one["photos"] = photos
                marked = clean_marks(s.get("marks"), photos, one["items"])
                if marked:
                    one["marks"] = marked
            if isinstance(s.get("picture"), str) and PICTURE_NAME.fullmatch(s["picture"]):
                one["picture"] = s["picture"]
            given = s.get("products") if isinstance(s.get("products"), dict) else {}
            products = {k: p for k, p in ((k, clean_product(given.get(k))) for k in one["items"]) if p}
            if products:
                one["products"] = products
            short = clean_short(s.get("short"))
            if short:
                one["short"] = short
            else:   # a link that has run out: when it did, so the set says so until it has a new one (issue #333)
                ended = (s.get("short") or {}).get("expires") if isinstance(s.get("short"), dict) else s.get("short_ended")
                if isinstance(ended, int) and not isinstance(ended, bool) and 0 < ended <= time.time():
                    one["short_ended"] = ended
            if s.get("from_link") is True:   # added from someone's link (issue #258): shown apart from your own
                one["from_link"] = True
            if not wish and isinstance(s.get("priced"), str) and re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:]{8}Z", s["priced"]):
                one["priced"] = s["priced"]   # when its products' prices were read from their pages last (issue #384)
            out["sets"].append(one)
        # the target prices you set (issue #457): only for products on a wishlist now, never part of a set shared
        wished = {k for one in out["sets"] if one.get("kind") == "wishlist" for k in one["items"]}
        given = raw.get("targets") if isinstance(raw, dict) and isinstance(raw.get("targets"), dict) else {}
        targets = {k: t for k, t in ((k, clean_target(v)) for k, v in list(given.items())[:MAX_TARGETS]) if k in wished and t}
        if targets:
            out["targets"] = targets
        return out

    def load(self) -> dict:
        """Your sets, as kept (none when there's no file, or it can't be read). Yours to change: a copy."""
        return copy.deepcopy(self.view())

    def view(self) -> dict:
        """As load, to look in, not change: no copy is made. sets.json is read and checked again only when it has
        changed (each save writes a new one, or a new revision of it): checking every set's products took about a
        tenth of a second on a library of 1,000 products and 27 sets, and was done for each picture a wishlist shows."""
        try:
            st = storage.stat(self.path)
            stamp = (st.st_mtime_ns, st.st_size, st.st_ino)
        except OSError:
            stamp = None
        with _read_lock:
            had = _read.get(str(self.path))
        if had and stamp is not None and had[0] == stamp:
            return had[1]
        try:
            raw = read_json_file(self.path) if storage.is_file(self.path) else {}
        except (DataFileError, OSError):
            raw = {}
        data = self.sanitize(raw)
        with _read_lock:
            _read[str(self.path)] = (stamp, data)
        return data

    def _save(self, data: dict) -> None:
        """Write your sets."""
        try:
            write_file_safely(self.path, json.dumps({"version": 1, **data}, ensure_ascii=False, indent=1))
        finally:   # (read again next time, whatever the file's times say)
            with _read_lock:
                _read.pop(str(self.path), None)

    def export_json(self, sid: str, hidden=frozenset()) -> dict:
        """Portable local backup, without short-link credentials or machine-specific picture names."""
        one = next((x for x in self.load()["sets"] if x["id"] == sid), None)
        if one is None:
            raise ValueError("That set isn't there anymore.")
        one = dict(one)
        one["items"] = [k for k in one["items"] if k not in hidden]
        one = self.sanitize({"sets": [one]})["sets"][0]
        cover = picture_file(one)
        image = base64.b64encode(cover.read_bytes()).decode("ascii") if cover else None
        for key in ("id", "short", "short_ended", "picture"):
            one.pop(key, None)
        return {"format": "hoard-set", "version": 1, "set": one, "image": image}

    def import_json(self, raw) -> dict:
        """Import as a new set; never overwrite an existing set or trust link credentials."""
        if not isinstance(raw, dict) or raw.get("format") != "hoard-set" or type(raw.get("version")) is not int or raw["version"] != 1:
            raise ValueError("Choose a Hoard set JSON file (version 1).")
        given = raw.get("set")
        if not isinstance(given, dict) or not isinstance(given.get("items"), list) or not clean_name(given.get("name")):
            raise ValueError("That JSON file doesn't contain a named set and product list.")
        limit = MAX_WISH_ITEMS if given.get("kind") == "wishlist" else MAX_ITEMS
        if len(given["items"]) > limit or any(not isinstance(k, str) or not TAG_KEY_RX.fullmatch(k) for k in given["items"]):
            raise ValueError("That JSON file contains too many products or invalid product keys.")
        image = chosen_picture(raw["image"]) if raw.get("image") is not None else None
        with _lock:
            data = self.load()
            if len(data["sets"]) >= MAX_SETS:
                raise ValueError(f"Hoard keeps up to {MAX_SETS} sets.")
            sid = secrets.token_hex(4)
            one = {k: v for k, v in given.items() if k not in ("id", "short", "short_ended", "picture")}
            one["id"] = sid
            try:
                one = self.sanitize({"sets": [one]})["sets"][0]
            except (TypeError, ValueError, IndexError, AttributeError):
                raise ValueError("That JSON file contains invalid set details.") from None
            if image:
                picture, kind = image
                one["picture"] = f"{secrets.token_hex(4)}.{kind}"
                pictures_dir().mkdir(parents=True, exist_ok=True)
                write_file_safely(pictures_dir() / f"{sid}-{one['picture']}", picture)
            data["sets"].append(one)
            self._save(data)
            return {**data, "made": sid}

    def change(self, body: dict, details=None, kept: set | frozenset = frozenset()) -> dict:
        """One change, from the page: {"action": "create", "name", "items"?, "note"?, "photos"?},
        {"action": "rename", "id", "name"}, {"action": "delete", "id"}, {"action": "add" or "remove", "id", "items"},
        {"action": "note", "id", "note"}, {"action": "photos", "id", "photos"},
        {"action": "marks", "id", "photo", "marks": [[product key, x, y], ...]} (where its products are on one of its
        photos, issue #346: all of that photo's, replaced), {"action": "picture", "id", "image"}
        (a picture for its tile, as safety.chosen_picture takes it, or null to go back to its products' pictures),
        {"action": "import", "code"} (a set someone shared). details(key) gives what Hoard knows of a product added (clean_product's shape, or None), to
        keep with it. kept: products whose marks on a photo stay as they are whatever "marks" says (the hidden ones,
        while the hidden library is locked: the page never had them). Returns the sets after it, and the new set's id
        for "create" and "import" (and for "import", what came in: {"name", "items", "left_out"}, issue #470). Raises
        ValueError for one that can't be made."""
        action = body.get("action")
        details = details or (lambda key: None)
        with _lock:
            data = self.load()
            sets = data["sets"]
            items = [k for k in body.get("items", []) if isinstance(k, str) and TAG_KEY_RX.match(k)] \
                if isinstance(body.get("items"), list) else []
            made, imported, renamed = None, None, None

            def remember(s: dict, keys) -> None:   # what each product added is, for showing and sharing the set
                known = s.setdefault("products", {})
                for k in keys:
                    p = clean_product(details(k))
                    if p:
                        known[k] = p
            if action in ("create", "import"):
                given = from_code(body.get("code")) if action == "import" else None
                name = clean_name(given["name"] if given else body.get("name"))
                if not name:
                    raise ValueError("Give the set a name.")
                if len(sets) >= MAX_SETS:
                    raise ValueError(f"Hoard keeps up to {MAX_SETS} sets.")
                if given:   # a name of yours stays yours: "Rusk, winter (2)"
                    taken, base, n = {x["name"] for x in sets}, name, 2
                    while name in taken:
                        name, n = clean_name(f"{base} ({n})"), n + 1
                made = secrets.token_hex(4)
                one = {"id": made, "name": name,
                       "items": list(dict.fromkeys(given["items"] if given else items))[:MAX_ITEMS]}
                if given:
                    one.update({k: given[k] for k in ("note", "photos", "products", "marks", "dependencies") if given.get(k)}, from_link=True)
                    imported = {"name": name, "items": len(one["items"]), "left_out": given["left_out"]}
                else:
                    one.update(note=clean_note(body.get("note")), photos=body.get("photos") or [])
                    if body.get("kind") == "wishlist":   # one of your own, product by product (issue #158)
                        one["kind"] = "wishlist"
                    remember(one, one["items"])
                sets.append(one)
            else:
                s = next((s for s in sets if s["id"] == body.get("id")), None)
                if s is None:
                    raise ValueError("That set isn't there anymore.")
                if action == "rename":
                    name = clean_name(body.get("name"))
                    if not name:
                        raise ValueError("Give the set a name.")
                    s["name"] = name
                elif action == "delete":
                    sets.remove(s)
                elif action == "add":
                    s["items"] = list(dict.fromkeys(s["items"] + items))
                    most = MAX_WISH_ITEMS if s.get("kind") == "wishlist" else MAX_ITEMS
                    if len(s["items"]) > most:
                        raise ValueError(f"A set holds up to {most} products.")
                    remember(s, items)
                elif action == "remove":
                    s["items"] = [k for k in s["items"] if k not in items]
                elif action == "placeholder-add":
                    name = clean_name(body.get("name"))
                    if not name:
                        raise ValueError("Say what the placeholder is for.")
                    if len(s["items"]) >= MAX_ITEMS:
                        raise ValueError(f"A set holds up to {MAX_ITEMS} products.")
                    key = "local:planned" + secrets.token_hex(8)
                    s["items"].append(key)
                    s.setdefault("placeholders", {})[key] = name
                elif action == "placeholder-resolve":
                    key, target = body.get("key"), body.get("target")
                    if key not in s.get("placeholders", {}) or target not in s["items"] or target in s.get("placeholders", {}):
                        raise ValueError("Choose a product already added to this set.")
                    s["items"] = [target if k == key else k for k in s["items"] if k != target]
                    s["placeholders"].pop(key)
                elif action == "dependencies":
                    s["dependencies"] = clean_dependencies(body.get("dependencies"))
                elif action == "note":
                    s["note"] = clean_note(body.get("note"))
                elif action == "photos":
                    given = body.get("photos") if isinstance(body.get("photos"), list) else []
                    if len(given) > MAX_PHOTOS:
                        raise ValueError(f"A set has up to {MAX_PHOTOS} photos.")
                    bad = [str(u)[:80] for u in given if not photo_url(u)]
                    if bad:
                        raise ValueError(f"{bad[0]} isn't a link to a picture on a photo site Hoard knows "
                                         f"({', '.join(PHOTO_HOSTS[:6])} and others).")
                    s["photos"] = given
                elif action == "marks":
                    photo = body.get("photo")
                    if photo not in (s.get("photos") or []):
                        raise ValueError("That photo isn't in this set anymore.")
                    given = body.get("marks") if isinstance(body.get("marks"), list) else []
                    if kept:   # (what the page never had stays: never taken off by a page that couldn't see it)
                        given = [m for m in (s.get("marks") or {}).get(photo) or [] if m[0] in kept] + \
                                [m for m in given if not (isinstance(m, list) and m and m[0] in kept)]
                    if len(given) > MAX_MARKS:
                        raise ValueError(f"A photo has up to {MAX_MARKS} products marked on it.")
                    marks = {**(s.get("marks") or {}), photo: given}
                    s["marks"] = clean_marks(marks, s["photos"], s["items"])
                elif action == "details":
                    renamed = self._fill_in(s, body, data)
                elif action == "picture":
                    s.pop("picture", None)
                    if body.get("image") is not None:
                        picture, kind = chosen_picture(body.get("image"))
                        s["picture"] = f"{secrets.token_hex(4)}.{kind}"
                        pictures_dir().mkdir(parents=True, exist_ok=True)
                        write_file_safely(pictures_dir() / f"{s['id']}-{s['picture']}", picture)
                else:
                    raise ValueError("Unknown change.")
            data = self.sanitize(data)   # (what was added, checked as a file read is: products of other keys go)
            self._save(data)
            if action in ("picture", "delete", "details"):
                _tidy_pictures(data["sets"])
        return {**data, **({"made": made} if made else {}), **({"imported": imported} if imported else {}),
                **({"renamed": renamed} if renamed else {})}

    @staticmethod
    def _fill_in(s: dict, body: dict, data: dict) -> list | None:
        """{"action": "details", "id", "key", "name"?, "creator"?, "price"?, "image"?}: a wishlist's bookmark (a
        product whose page Hoard doesn't read: wishlists.bookmark_of), as you fill it in from its page. Each part
        given is changed (an empty creator or price, or a null image, takes it off); the rest stay. A new name is a
        new product key, in its place in the list, with its target price and its marks on the set's photos: [old,
        new] then, for your tags and marks of it to follow (api/sets.py), else None."""
        from .wishlists import parse_price
        key, known = body.get("key"), s.get("products") or {}
        p = known.get(key) if isinstance(key, str) and key in s["items"] else None
        if s.get("kind") != "wishlist" or not isinstance(p, dict) or not p.get("bookmark"):
            raise ValueError("Only a product whose page Hoard doesn't read is filled in by hand.")
        new = dict(p)
        if "name" in body:
            new["name"] = clean_text(body["name"], 300) if isinstance(body["name"], str) else ""
            if not new["name"]:
                raise ValueError("Give it a name.")
        if "creator" in body:
            new["creator"] = clean_text(body["creator"], 200) if isinstance(body["creator"], str) else ""
        if "price" in body:
            for k in ("price", "was", "dropped"):
                new.pop(k, None)
            typed = clean_text(body["price"], 60) if isinstance(body["price"], str) else ""
            if typed:
                new["price"] = parse_price(typed)
                if not new["price"]:
                    raise ValueError("Type its price as its page shows it, such as 1,200 JPY or $5.")
        if "image" in body:
            new.pop("own_picture", None)
            if body["image"] is not None:
                picture, kind = chosen_picture(body["image"])
                new["own_picture"] = f"{secrets.token_hex(4)}.{kind}"
                pictures_dir().mkdir(parents=True, exist_ok=True)
                write_file_safely(pictures_dir() / f"{s['id']}-{new['own_picture']}", picture)
        new = clean_product(new)
        new_key = tag_key(new["store"], new["name"], new.get("id"))
        if new_key != key and new_key in s["items"]:
            raise ValueError("This wishlist already has a product of that name.")
        known.pop(key)
        known[new_key] = new
        s["products"] = known
        s["items"] = [new_key if k == key else k for k in s["items"]]
        if new_key == key:
            return None
        if key in (data.get("targets") or {}):   # (its target price, issue #457)
            data["targets"] = {**{k: v for k, v in data["targets"].items() if k != key}, new_key: data["targets"][key]}
        for url, marks in (s.get("marks") or {}).items():   # (where it is on the wishlist's photos, issue #346)
            s["marks"][url] = [[new_key, *m[1:]] if m[0] == key else m for m in marks]
        return [key, new_key]

    def rekey(self, old: str, new: str, keep: bool = False) -> bool:
        """A product renamed in Hoard (a Local product, issue #416): each set that has it keeps it under its new name,
        with what's known of it and its marks on the set's photos. keep: the old name stays in them too (another
        product has it; the marks stay on it). Returns whether any set had it."""
        if old == new or not TAG_KEY_RX.match(old) or not TAG_KEY_RX.match(new):
            return False
        with _lock:
            data = self.load()
            changed = False
            for s in data["sets"]:
                if old not in s.get("items", []):
                    continue
                changed = True
                if keep:   # (a set already holding all it can is left as it is)
                    if len(s["items"]) < (MAX_WISH_ITEMS if s.get("kind") == "wishlist" else MAX_ITEMS):
                        s["items"] = list(dict.fromkeys([*s["items"], new]))
                    if old in (s.get("products") or {}):
                        s["products"].setdefault(new, dict(s["products"][old]))
                    continue
                s["items"] = list(dict.fromkeys(new if k == old else k for k in s["items"]))
                known = s.get("products") or {}
                if old in known:
                    known.setdefault(new, known.pop(old))
                for url, marks in (s.get("marks") or {}).items():
                    taken = {m[0] for m in marks}
                    s["marks"][url] = [[new, m[1], m[2]] if m[0] == old and new not in taken else m
                                       for m in marks if not (m[0] == old and new in taken)]
            if changed:
                self._save(data)
            return changed

    def add_products(self, sid: str, products: list[dict]) -> dict:
        """Products added to a set or wishlist by their links (wishlists.from_product_page's shape), each with what's
        known of it, as a wishlist read from a store holds them. Returns the sets after it."""
        with _lock:
            data = self.load()
            s = next((x for x in data["sets"] if x["id"] == sid), None)
            if s is None:
                raise ValueError("That set isn't there anymore.")
            known = s.setdefault("products", {})
            for p in products:
                clean = clean_product(p)
                if clean:
                    key = tag_key(clean["store"], clean["name"], clean.get("id"))
                    known[key] = clean
                    s["items"] = list(dict.fromkeys(s["items"] + [key]))
            most = MAX_WISH_ITEMS if s.get("kind") == "wishlist" else MAX_ITEMS
            if len(s["items"]) > most:
                raise ValueError(f"A set holds up to {most} products.")
            data = self.sanitize(data)
            self._save(data)
        return data

    def put_prices(self, sid: str, prices: dict, when: str, details: dict | None = None) -> None:
        """Issue #384: the prices read for a set's products from their public pages ({product key: price}, each as
        clean_price keeps it; None where none was found), and when they were read. A product the set no longer
        holds is left out; one with no price found keeps the one it had. details ({product key: {"thumbnail",
        "creator"}}, read from the same pages) fill in what a product came without (a set made on the website, from
        its links alone: issue #379); what it had is kept."""
        with _lock:
            data = self.load()
            s = next((x for x in data["sets"] if x["id"] == sid), None)
            if s is None or s.get("kind") == "wishlist":
                return
            known = s.get("products") or {}
            for key, price in prices.items():
                clean = clean_price(price)
                if key in s["items"] and key in known and clean:
                    was = dict(known[key])
                    known[key]["price"] = clean
                    note_price(known[key], was, when)   # (what it cost before, and a drop: issue #472)
            for key, got in (details or {}).items():
                if key in s["items"] and key in known and isinstance(got, dict):
                    for field in ("thumbnail", "creator"):
                        if not known[key].get(field) and isinstance(got.get(field), str) and got[field]:
                            known[key][field] = got[field]   # (sanitize() checks it, as any product's)
            s["priced"] = when
            self._save(self.sanitize(data))

    def set_short(self, sid: str, rec: dict | None) -> None:
        """Keep a set's short link (clean_short's shape), or forget it (None). Not one of change()'s: only Hoard's
        server, which made the link, sets it."""
        with _lock:
            data = self.load()
            s = next((x for x in data["sets"] if x["id"] == sid), None)
            if s is None:
                raise ValueError("That set isn't there anymore.")
            s.pop("short", None)
            s.pop("short_ended", None)   # (a new link, or one you deleted: nothing has run out any more)
            if rec is not None:
                s["short"] = clean_short(rec)
                if not s["short"]:
                    raise ValueError("That short link can't be kept.")
            self._save(data)

    def set_target(self, key: str, amount=None) -> dict:
        """The target price of a product on your wishlists (issue #457), in its price's own currency: a read that
        finds it at or below it, from above it, is news whatever price drops you chose to hear about. amount None
        takes it off. Returns the sets after it; ValueError says why it can't be set."""
        with _lock:
            data = self.load()
            product = next(((s.get("products") or {}).get(key) for s in data["sets"]
                            if s.get("kind") == "wishlist" and key in s["items"] and key in (s.get("products") or {})), None)
            if product is None:
                raise ValueError("That product isn't on a wishlist any more.")
            targets = dict(data.get("targets") or {})
            if amount is None:
                targets.pop(key, None)
            else:
                if not product.get("price"):
                    raise ValueError("That product has no price yet. Read its wishlist again, then set one.")
                target = clean_target({"amount": amount, "currency": product["price"]["currency"]})
                if target is None:
                    raise ValueError("Type a price above 0.")
                if key not in targets and len(targets) >= MAX_TARGETS:
                    raise ValueError(f"Hoard keeps up to {MAX_TARGETS:,} target prices.")
                targets[key] = target
            data["targets"] = targets
            data = self.sanitize(data)
            self._save(data)
        return data

    def put_wishlists(self, lists: list[dict], when: str | None = None) -> dict:
        """Wishlists read from the stores (wishlists.py's shape): each store list becomes, or updates, the wishlist
        read from it, holding what the list does now, in its order. A product whose price changed since the last
        read keeps the old one as "was". A name, note, photos or picture you gave a wishlist stay. A list read only
        partly ("partial": a quick refresh, issue #300) keeps the products it didn't reach, after the ones it did. Returns
        {"lists", "added", "cheaper": [(wishlist name, product name, was, now)], "cheaper_items": each of those as
        {"key", "store", "name", "url", "thumbnail", "was", "now", "was_amount", "now_amount", "currency"} (for the
        news: issues #285, #457), with "target" and "reached" (whether this read took it from above its target price
        to it or below) for one you set a target price on} and the sets after it."""
        when = when or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        added, cheaper, cheaper_items = 0, [], []
        with _lock:
            data = self.load()
            sets, targets = data["sets"], data.get("targets") or {}
            for got in lists:
                store, name = got.get("store"), clean_text(got.get("list") if isinstance(got.get("list"), str) else "", 60)
                if store not in STORES or not name:
                    continue
                s = next((x for x in sets if x.get("kind") == "wishlist" and x.get("source") == {"store": store, "list": name}), None)
                if s is None:
                    if len(sets) >= MAX_SETS:
                        raise ValueError(f"Hoard keeps up to {MAX_SETS} sets and wishlists.")
                    taken, base, n = {x["name"] for x in sets}, clean_name(f"{STORE_LABELS.get(store, store)}: {name}"), 2
                    label = base
                    while label in taken:
                        label, n = clean_name(f"{base} ({n})"), n + 1
                    s = {"id": secrets.token_hex(4), "name": label, "items": [], "kind": "wishlist",
                         "source": {"store": store, "list": name}}
                    sets.append(s)
                before = s.get("products") or {}
                keys, products = [], {}
                for p in got.get("products") or []:
                    clean = clean_product(p)
                    if not clean:
                        continue
                    k = tag_key(clean["store"], clean["name"], clean.get("id"))
                    if k in products:
                        continue
                    old = before.get(k) or {}
                    if note_price(clean, old, when):   # (cheaper since the last read: for the news, issue #285)
                        cheaper.append((s["name"], clean["name"], old["price"]["text"], clean["price"]["text"]))
                        item = {"key": k, "store": clean["store"], "name": clean["name"], "url": clean.get("url"),
                                "thumbnail": clean.get("thumbnail"), "was": old["price"]["text"],
                                "now": clean["price"]["text"], "adult": clean.get("adult") is True,
                                # (how much less, said in the news: issue #457)
                                "was_amount": old["price"]["amount"], "now_amount": clean["price"]["amount"],
                                "currency": clean["price"]["currency"]}
                        target = targets.get(k)
                        if target and target["currency"] == clean["price"]["currency"]:   # (its target price: #457)
                            item["target"] = target["amount"]
                            item["reached"] = old["price"]["amount"] > target["amount"] >= clean["price"]["amount"]
                        cheaper_items.append(item)
                    added += k not in s["items"]
                    keys.append(k)
                    products[k] = clean
                if got.get("partial") is True:   # (only its start was read: the rest is as it was)
                    for k in s["items"]:
                        if k not in products and k in before:
                            keys.append(k)
                            products[k] = before[k]
                s["items"], s["products"], s["read"] = keys[:MAX_WISH_ITEMS], products, when
            data = self.sanitize(data)
            self._save(data)
        return {**data, "lists": len(lists), "added": added, "cheaper": cheaper, "cheaper_items": cheaper_items}


    def split(self, sid: str, parts) -> dict:
        """New sets from a set's products, a part each, for a set too big for one short link: "<name> (1 of 2)" and
        so on (part_name), each with the set's note and photos, and what's known of its products. parts is
        share_parts' parts, or better a function giving them for the set (parts(s)), which is called here, under the
        lock, so they're always of what the set holds now, never of what it held a moment ago (issue #179). A
        wishlist's parts are wishlists of your own (reading the store's list again changes only the wishlist itself).
        The set stays as it is. Returns the sets after it, and the new sets' ids as "made"."""
        with _lock:
            data = self.load()
            sets = data["sets"]
            s = next((x for x in sets if x["id"] == sid), None)
            if s is None:
                raise ValueError("That set isn't there anymore.")
            parts = [p for p in (parts(s) if callable(parts) else parts) if p]
            if len(parts) < 2:
                raise ValueError("That set fits in one short link, so it doesn't need splitting.")
            if len(sets) + len(parts) > MAX_SETS:
                raise ValueError(f"Hoard keeps up to {MAX_SETS} sets and wishlists, so this one can't be split into "
                                 f"{len(parts)} more. Delete some first.")
            known, made, inside = s.get("products") or {}, [], set(s["items"])
            for n, keys in enumerate(parts, 1):
                one = {"id": secrets.token_hex(4), "name": part_name(s["name"], n, len(parts)),
                       "items": [k for k in keys if k in inside], **{k: s[k] for k in ("note", "photos", "marks", "dependencies", "placeholders") if s.get(k)},
                       "products": {k: known[k] for k in keys if k in known}}
                if s.get("kind") == "wishlist":
                    one["kind"] = "wishlist"
                sets.append(one)
                made.append(one["id"])
            data = self.sanitize(data)
            self._save(data)
        return {**data, "made": made}


def part_name(name: str, n: int, total: int) -> str:
    """A part's name, as Split into... names it and share_parts sizes it: "<name> (n of total)", the set's name cut
    to leave room for the rest (issue #179)."""
    tail = f" ({n} of {total})"
    return clean_name(name[:NAME_LENGTH - len(tail)].rstrip() + tail)


_parts_kept: dict[str, list[list[str]]] = {}   # (share_parts' last answers, by what they were worked out from)


def share_parts(s: dict, details=None, leave_out=frozenset(), fits=fits_short_link) -> list[list[str]]:
    """A set's products in parts that each fit a short link (fits(code) says whether one does), in the set's order,
    each as full as it can be: what Split into... makes sets of. Products that aren't shared (leave_out: hidden
    ones; your own and unknown ones aren't in a code anyway) go along with the part they're in. A set that fits is
    one part; one that doesn't is at least two. Each part holds up to MAX_ITEMS products.

    Each part is sized under part_name(name, 1, 1): a longer " (n of N)" leaves fewer of the name's characters, each
    a byte or more, for one more byte a digit, so no part's real name is longer, in bytes, whatever N turns out to
    be (issue #179). Each product is packed once, not at every try, and the search for each part's end starts from
    the last part's length; the answer is kept for the same set, products and details (issue #181)."""
    items = list(s.get("items") or [])
    rows = [None if k in leave_out else r for k, r in zip(items, share_rows(s, details))]
    if len(items) <= MAX_ITEMS and fits(_pack(s, [r for r in rows if r], [k for k, r in zip(items, rows) if r])):
        return [items] if items else []
    sized = {**s, "name": part_name(s.get("name", ""), 1, 1)}
    seen = hashlib.sha256(json.dumps([sized["name"], s.get("note"), s.get("photos"), s.get("marks"), s.get("dependencies"), items, rows,
                                      fits.__module__ + "." + fits.__qualname__], ensure_ascii=False).encode()).hexdigest()
    if seen in _parts_kept:
        return [list(p) for p in _parts_kept[seen]]

    def fit(a: int, b: int) -> bool:
        """Do these rows fit in one short link?"""
        return fits(_pack(sized, [r for r in rows[a:b] if r], [k for k, r in zip(items[a:b], rows[a:b]) if r]))

    def most(start: int, low: int, high: int) -> int:   # the last end in low..high that fits, low's known to
        while low < high:
            mid = (low + high + 1) // 2
            low, high = (mid, high) if fit(start, mid) else (low, mid - 1)
        return low
    parts, start = [], 0
    while start < len(items):
        top = min(len(items), start + MAX_ITEMS)
        guess, step = min(top, start + (len(parts[-1]) if parts else MAX_ITEMS)), 8   # (as long as the last part)
        if fit(start, guess):   # up from it, in growing steps, to the first that doesn't fit; then halving
            low, end = guess, top
            while low < top:
                ahead = min(top, low + step)
                if not fit(start, ahead):
                    end = most(start, low, ahead - 1)
                    break
                low, step = ahead, step * 2
        else:   # down from it, in growing steps, to the first that fits; then halving
            high = guess - 1
            while True:
                back = max(start + 1, high - step)
                if fit(start, back):
                    end = most(start, back, high)
                    break
                if back == start + 1:
                    raise ValueError("A product in this set is too big for a short link on its own.")
                high, step = back - 1, step * 2
        parts.append(items[start:end])
        start = end
    if len(parts) == 1:   # (its own name is longer than a part's: two halves, each smaller, always fit)
        half = (len(items) + 1) // 2
        parts = [items[:half], items[half:]]
    if len(_parts_kept) >= 8:
        _parts_kept.pop(next(iter(_parts_kept)))
    _parts_kept[seen] = parts
    return [list(p) for p in parts]


# ----------------------------------------------------------------------------- sharing a set

def _b64(data: bytes) -> str:
    """Bytes as base64url, without padding (for a share code)."""
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def share_rows(s: dict, details=None) -> list[list | None]:
    """Each of a set's products as its share code holds it ([store, id, name, creator, store page, picture, for adults,
    price when shared, its creator's tags]: the last three only when it has them), in the
    set's order, or None for one that isn't shared: one of your own (Local), or one Hoard knows nothing about.
    details(key) fills in what the set doesn't remember of a product; its "not_adult" (you said It isn't for adults)
    wins over the set's own word that it is."""
    details = details or (lambda key: None)
    known = s.get("products") or {}
    rows = []
    for k in s.get("items", []):
        given = details(k)   # (what Hoard knows of it now)
        remembered, now = clean_product(known.get(k)), clean_product(given)
        said_not = isinstance(given, dict) and given.get("not_adult") is True
        p = {**(now or {}), **(remembered or {})} if remembered or now else None   # (a link remembered from 4.2.0
        if not p or p["store"] not in STORES:                                        # was dropped: Hoard's, now)
            rows.append(None)
            continue
        if now and now.get("url"):   # its page as Hoard knows it now: its own, once a refresh has found it, not
            p["url"] = now["url"]    # the creator's page remembered before then
        from .stores.policy import online   # (no picture of a store Hoard no longer reaches is shared: stores/policy.py)
        price = (remembered or {}).get("price") or (now or {}).get("price")   # (what it cost when it was last read: #468)
        tags = shared_tags((now or {}).get("store_tags")) or shared_tags((remembered or {}).get("store_tags"))
        row = [p["store"], p.get("id", ""), p["name"], p.get("creator", ""), p.get("url", ""),
               p.get("thumbnail", "") if online(p["store"]) else "",
               1 if not said_not and ((now or {}).get("adult") or (remembered or {}).get("adult")) else "",   # (1: for adults, #337)
               [price["text"], price["amount"], price["currency"]] if price else "",   # (its price, then: issue #468)
               tags or ""]   # (its creator's own tags, never yours: issue #469)
        while row and row[-1] == "":   # (what's left out at the end costs nothing)
            row.pop()
        rows.append(row)
    return rows


def _pack(s: dict, rows: list[list], keys: list[str] | None = None) -> str:
    """A set's name, note and photos, and these rows (share_rows'), as a share code; with keys (each row's product
    key), the marks on its photos of those products too (issue #346), as "m": [[photo, row, x, y], ...], by place in
    "p" and "i"."""
    doc = {"v": 1, "n": s.get("name", ""), "i": rows}
    if any(len(r) > 6 and r[6] for r in rows):   # a set with a product for adults in it: its viewer is asked first
        doc["a"] = 1
    if clean_dependencies(s.get("dependencies")):
        doc["r"] = clean_dependencies(s["dependencies"])
    if s.get("note"):
        doc["d"] = s["note"]
    if s.get("photos"):
        doc["p"] = s["photos"]
        row_of = {k: n for n, k in enumerate(keys or [])}
        marks = [[p, row_of[k], x, y] for p, url in enumerate(s["photos"])
                 for k, x, y in (s.get("marks") or {}).get(url, []) if k in row_of]
        if marks:
            doc["m"] = marks
    raw = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    packer = zlib.compressobj(9, zlib.DEFLATED, -15)   # raw deflate: what a browser's DecompressionStream reads
    return CODE_PREFIX + _b64(packer.compress(raw) + packer.flush())


def share_code(s: dict, details=None) -> tuple[str, int]:
    """A set as a code to share: CODE_PREFIX and its contents (name, note, photos, and each product's store, id,
    name, creator, store page and picture), packed. details(key) fills in what the set doesn't remember of a
    product. Products of your own (Local) aren't shared, and neither is one Hoard knows nothing about. Returns the
    code and how many products are in it."""
    pairs = [(k, r) for k, r in zip(s.get("items", []), share_rows(s, details)) if r]
    return _pack(s, [r for _, r in pairs], [k for k, _ in pairs]), len(pairs)


def share_link(code: str) -> str:
    """The website's set viewer, with a set's code after its #."""
    return f"{VIEWER}#{code}"


def from_code(text) -> dict:
    """A shared set, from its code or a link with it: {"name", "note", "photos", "items": [product key, ...],
    "products": {key: product}, "left_out": how many of its rows couldn't be read (a store Hoard doesn't know, say)},
    every part checked as Hoard checks a set it reads from its own file. Raises ValueError for anything that isn't
    one."""
    from .tags import tag_key
    if not isinstance(text, str):
        raise ValueError("Paste a set's code, or its link.")
    text = text.strip()
    if "#" in text:
        text = text.split("#", 1)[1]
    text = re.sub(r"\s+", "", text)
    if text.startswith(SHORT_PREFIX):   # (Hoard's page opens a whole one itself, before it gets here)
        raise ValueError("That's a short link. Open it with Add a shared set, in Hoard 4.3 or later."
                         if SHORT_CODE.fullmatch(text) else
                         "That short link is cut off or has been changed. Copy the whole link and try again.")
    if not text.startswith(CODE_PREFIX) or len(text) > MAX_CODE:
        raise ValueError("That isn't a Hoard set code. A set's code starts with H1.")
    body = text[len(CODE_PREFIX):]
    try:
        packed = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        unpacker = zlib.decompressobj(-15)
        raw = unpacker.decompress(packed, MAX_CODE_JSON + 1)
        if len(raw) > MAX_CODE_JSON or unpacker.unconsumed_tail:
            raise ValueError("too large")
        doc = json.loads(raw.decode("utf-8"))
    except (ValueError, zlib.error, UnicodeDecodeError, RecursionError):
        raise ValueError("That set code is damaged or cut short. Copy all of it and try again.") from None
    if not isinstance(doc, dict) or doc.get("v") != 1 or not isinstance(doc.get("i"), list):
        raise ValueError("That set code was made by a newer Hoard, or isn't one. Update Hoard, then try again.")
    items, products, row_keys = [], {}, {}
    left_out = max(0, len(doc["i"]) - MAX_ITEMS)   # (rows past what a set holds, or that can't be read: issue #470)
    for n, row in enumerate(doc["i"][:MAX_ITEMS]):
        if not isinstance(row, list):
            left_out += 1
            continue
        row = (row + [""] * 9)[:9]
        price = clean_price(dict(zip(("text", "amount", "currency"), row[7]))) if isinstance(row[7], list) and len(row[7]) == 3 else None
        p = clean_product({"store": row[0], "id": row[1] or None, "name": row[2], "creator": row[3], "url": row[4],
                           "thumbnail": row[5], "adult": row[6] in (1, True), "price": price, "store_tags": row[8]})
        if not p or p["store"] not in STORES:
            left_out += 1
            continue
        key = tag_key(p["store"], p["name"], p.get("id"))
        row_keys[n] = key
        if key not in products:
            items.append(key)
            products[key] = p
    name = clean_name(doc.get("n")) or "A shared set"
    if not items:
        raise ValueError("That set code has no products in it.")
    given = [photo_url(x) for x in doc["p"][:MAX_PHOTOS]] if isinstance(doc.get("p"), list) else []
    photos = list(dict.fromkeys(u for u in given if u))
    marks: dict[str, list] = {}   # (issue #346: by the places in "p" and "i" they were packed with)
    for m in (doc.get("m") if isinstance(doc.get("m"), list) else [])[:MAX_PHOTOS * MAX_MARKS]:
        if isinstance(m, list) and len(m) == 4 and all(isinstance(v, int) and not isinstance(v, bool) for v in m) \
                and 0 <= m[0] < len(given) and given[m[0]] and m[1] in row_keys:
            marks.setdefault(given[m[0]], []).append([row_keys[m[1]], m[2], m[3]])
    return {"name": name, "note": clean_note(doc.get("d")), "photos": photos, "items": items, "left_out": left_out,
            "products": products, "marks": clean_marks(marks, photos, items),
            **({"dependencies": clean_dependencies(doc["r"])} if clean_dependencies(doc.get("r")) else {})}


def for_catalog(catalog: list[dict], data: dict | None = None) -> list[dict]:
    """The sets as catalog.json lists them: [{"name", "items": [folder, ...]}], each product by its catalog folder
    (every copy of it, on every store), only products the catalog has, and only sets with any. At most MAX_ITEMS
    folders each, which is all the format holds (docs/schemas): each product's first, then the other copies."""
    from .tags import key_resolver
    key_of = key_resolver()
    data = data if data is not None else SetStore().load()
    folders: dict[str, list[str]] = {}
    for e in catalog:
        folders.setdefault(key_of(e["store"], e["name"], e.get("id")), []).append(e["folder"])
    out = []
    for s in data["sets"]:
        if s.get("kind") == "wishlist":   # what you want, not a set to import together (Hoard for Unity's Import set)
            continue
        items = [f for k in s["items"] for f in folders.get(k, [])]
        if len(items) > MAX_ITEMS:
            first = {f[0] for k in s["items"] if (f := folders.get(k))}
            items = sorted(items, key=lambda f: f not in first)[:MAX_ITEMS]
        if items:
            out.append({"name": s["name"], "items": items})
    return out
