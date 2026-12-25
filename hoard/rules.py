"""Hoard's rules for what it reads and writes: clean text, names safe on every system, plain paths, a store's own links
and public pages, and what a seal covers.

Plain rules, with nothing of Hoard's own in them: no settings, files or network. Hoard for Blender carries this file
as it is (scripts/build_blender.py), so both hold a catalog to the same promises (docs/DATA-FORMATS.md). Python 3.10
and newer, the standard library only, and nothing imported from the rest of Hoard."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import unicodedata
from urllib.parse import urlparse


def clean_text(value, limit: int = 300) -> str:
    """Text from a store or a data file, made safe to show and to store.

    Control characters and invisible formatting characters (such as right-to-left overrides and
    zero-width spaces, which can make a name look like something else) are removed, runs of
    whitespace become single spaces, and the result is at most `limit` characters.
    """
    s = unicodedata.normalize("NFC", value if isinstance(value, str) else "" if value is None else str(value))
    s = "".join(" " if unicodedata.category(c) == "Cc" else "" if unicodedata.category(c)[0] == "C" else c for c in s)
    return re.sub(r"\s+", " ", s).strip()[:limit].strip()


# Every link to a store must lead to that store's own website (or a subdomain of it, such as a Booth
# shop's <shop>.booth.pm), over HTTPS. Hoard never downloads from a stored link; they're only for you to
# open, so this is what stops an edited record turning "Open on Booth" into a lookalike sign-in page.
STORE_LINK_SITES = {"booth": ("booth.pm",), "gumroad": ("gumroad.com",), "jinxxy": ("jinxxy.com",), "payhip": ("payhip.com",),
                    "itch": ("itch.io",)}


# Sites you've added for a store (Payhip shops on their own domains), on top of the store's own website.
_EXTRA_SITES: dict[str, tuple] = {}


def set_extra_sites(store: str, hosts) -> None:
    """Also count these hosts as the store's own website (the Payhip shops listed in your settings)."""
    _EXTRA_SITES[store] = tuple(sorted({h.lower() for h in hosts}))


def store_sites() -> dict:
    """Every store's own sites, including any you've added, for the pages' link check."""
    return {s: list(sites) + list(_EXTRA_SITES.get(s, ())) for s, sites in STORE_LINK_SITES.items()}


def store_link(store, url) -> str | None:
    """url if it's an https address on the given store's own website (or a site you added for it), otherwise None."""
    if not isinstance(url, str) or not isinstance(store, str):
        return None
    url = url.strip()
    try:
        u = urlparse(url)
        port = u.port
    except ValueError:
        return None
    host = (u.hostname or "").rstrip(".")
    if u.scheme != "https" or u.username or u.password or port not in (None, 443) or not host.isascii():
        return None
    sites = STORE_LINK_SITES.get(store.lower(), ()) + _EXTRA_SITES.get(store.lower(), ())
    return url if any(host == s or host.endswith("." + s) for s in sites) else None


MAX_URL = 600                    # characters in a link to a product's page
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


WIN_RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$",
                *(f"COM{i}" for i in (*range(1, 10), "\u00b9", "\u00b2", "\u00b3")),
                *(f"LPT{i}" for i in (*range(1, 10), "\u00b9", "\u00b2", "\u00b3"))}   # (¹ ² ³ are reserved too)

# Most file systems take a name of at most 255 bytes (ext4, APFS: in UTF-8) or 255 characters (NTFS: in UTF-16).
# A name is kept 10 shorter, so the ".part-info" a download keeps beside it while it's under way fits too.
NAME_ROOM = 245
NAME_IN_UTF16 = os.name == "nt"


def name_size(s: str) -> int:
    """How long a name is as this system's file systems count it: UTF-16 code units on Windows, UTF-8 bytes
    elsewhere (where a Japanese or Korean character takes 3)."""
    return len(s.encode("utf-16-le")) // 2 if NAME_IN_UTF16 else len(s.encode("utf-8"))


def _reserved(s: str) -> bool:
    """Is s a name Windows keeps for a device (CON, NUL.txt, "CON .txt": Windows ignores the space)?"""
    return s.split(".")[0].rstrip(" ").upper() in WIN_RESERVED


def _shorten(s: str, maxlen: int) -> str:
    """s cut to at most maxlen characters and NAME_ROOM in name_size, keeping a short extension."""
    def cut(text: str, chars: int, room: int) -> str:
        """text's first chars characters, without as many more from its end as it takes to fit room in name_size."""
        text = text[:chars]
        while text and name_size(text) > room:
            text = text[:-1]
        return text.rstrip(" .")
    if len(s) <= maxlen and name_size(s) <= NAME_ROOM:
        return s   # (every name that fits stays as it was: a name already downloaded is found again by it)
    stem, dot, ext = s.rpartition(".")
    if dot and stem and 0 < len(ext) <= 16:
        return cut(stem, maxlen - len(ext) - 1, NAME_ROOM - name_size(ext) - 1) + "." + ext
    return cut(s, maxlen, NAME_ROOM)


def safe_name(value, maxlen: int = 80) -> str:
    """Make a string safe as a single Windows/Linux path component: no more than maxlen characters, and short
    enough for the file system however many bytes its characters take."""
    s = unicodedata.normalize("NFC", str(value or ""))
    # Invisible formatting characters go entirely: a right-to-left override could make "photo\u202egpj.exe"
    # show as "photoexe.jpg". Control characters and characters Windows forbids become "_".
    s = "".join(c for c in s if unicodedata.category(c) == "Cc" or unicodedata.category(c)[0] != "C")
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f-\x9f]', "_", s)
    s = re.sub(r"\s+", " ", s).strip().strip(".").strip()
    if not s:
        s = "_"
    if _reserved(s):
        s = "_" + s
    s = _shorten(s, maxlen)
    if _reserved(s):   # shortening can leave one ("CON something.txt" cut to "CON.txt")
        s = _shorten("_" + s, maxlen)
    return s


class UnsafePath(ValueError):
    """A path from a data file that isn't a plain relative path inside its folder."""


def valid_rel(rel) -> bool:
    """True for a relative path written with /, made only of plain names: no "..", drives, streams or hidden characters."""
    if not isinstance(rel, str) or not rel or len(rel) > 1000 or rel.startswith("/"):
        return False
    for part in rel.split("/"):
        if (part in ("", ".", "..") or part != part.strip() or re.search(r'[<>:"\\|?*\x00-\x1f\x7f-\x9f]', part)
                or any(unicodedata.category(c)[0] == "C" for c in part)):
            return False
    return True


def _canonical(obj) -> bytes:
    """The exact bytes a seal covers: JSON with sorted keys, no spaces, UTF-8."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _key_id(key: bytes) -> str:
    """A short id for a sealing key (the start of its SHA-256), so a record says which key sealed it without giving it
    away."""
    return hashlib.sha256(key).hexdigest()[:16]


def seal_mac(obj: dict, key: bytes) -> str:
    """The seal of everything in obj but its "integrity" field, with this key."""
    return hmac.new(key, _canonical({k: v for k, v in obj.items() if k != "integrity"}), hashlib.sha256).hexdigest()


def seal_is(obj: dict, key: bytes) -> str:
    """What a document's seal says to whoever has this key: "sealed" (made with it, and nothing changed since),
    "foreign" (made with another key) or "changed"."""
    info = obj["integrity"]
    if info.get("key_id") != _key_id(key):
        return "foreign"
    return "sealed" if hmac.compare_digest(seal_mac(obj, key), str(info.get("mac"))) else "changed"
