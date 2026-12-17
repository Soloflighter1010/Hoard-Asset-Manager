"""Notifications through Apprise (issue #230): the news you choose, sent to the services you give Hoard Apprise
addresses for (Discord, Telegram, ntfy, email and many more: https://appriseit.com/services/).

What can be sent (EVENTS), each only when you tick it in Settings:
- new: the routine check found new products to download
- updates: the routine check found updates to products you've downloaded
- prices: products on your wishlists got cheaper
- tasks: a task finished or failed
- routine: the routine check finished (what it found, or that nothing was new)
- other: other news: a new version of Hoard, or files the check of your downloads found changed or missing

- The addresses have each service's token in them, so they're kept as API keys are (hoard/vault.py), never in
  config.json, and never sent back to the page: it only learns each one's service and what tells it apart, never a
  token, password or webhook key (describe, issue #287), and names one by an id made from it.
- What's sent says how many, never the name of a product in your library (a hidden one stays hidden there too), as
  the system's own notifications do (hoard/notify.py). A wishlist's products that got cheaper (on a store, not in
  your library) are named, with their picture and a link (issue #285).
- It's sent as a rich message where a service can show one (issue #285): a Discord embed in Hoard's colour, with its
  title, what happened in a few lines and a link; Markdown or HTML where a service takes it; plain text elsewhere.
- Sending happens in the background, one notification at a time, and never holds up what Hoard is doing. Hoard's
  log notes each one sent (what it was for, and whether each service took it) and why one wasn't, in what the service
  said, with every address and anything from one taken out (issue #238). Apprise's own log goes nowhere else.
- Apprise reaches each service directly, wherever you said it is (your own ntfy on your network, say): these requests
  don't go through egress.py's rules, which are for stores.
- Issue #457: each says what happened in its title ("Galaxy Fit dropped to $20.13", "Download partly done"). A
  wishlist's cheaper products reach Discord as an embed each, its picture large under its old and new prices and how
  much less; a service that shows only text gets the same as text; a JSON, form or XML webhook gets the event and its
  count as fields of their own. The same news can be shown on this device by the system itself (device_chosen,
  hoard/notify.py), with no address kept at all, and Counts only (counts_only) leaves out every name, price, link and
  picture, for a lock screen or a shared channel.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import logging
import queue
import re
import tempfile
import threading
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from . import vault
from .common import log
from .config import feature_on

EVENTS = ("new", "updates", "prices", "tasks", "routine", "other")
SECRET = "apprise"   # (the name the addresses are kept under)
MAX_URLS, MAX_URL = 20, 1000
URL = re.compile(r"[a-z][a-z0-9+.-]{0,30}://[^\s]+", re.I)
TITLE = "Hoard"


# What Settings says when Apprise isn't there (a copy of Hoard run from its source, before Setup has run again): what
# Apprise is for, and what to do, in plain words ("Run Setup again" read as Settings' own Set up Hoard again).
NOT_INSTALLED = ("Apprise, which sends Hoard's news to Discord, Telegram, email and more, isn't part of this copy of "
                 "Hoard. The Hoard app comes with it. Running Hoard from its source? Run Setup.bat (on Windows) or "
                 "setup.sh again in Hoard's folder to install it.")


def available() -> bool:
    """Is Apprise installed? (Hoard's apps include it; a source install has it once Setup has run again.)"""
    return importlib.util.find_spec("apprise") is not None


def clean_urls(raw) -> list[str]:
    """Apprise addresses as typed or pasted (one a line, or a list), each like discord://... or ntfys://...: anything
    else is dropped. Raises ValueError for more than MAX_URLS, or one longer than MAX_URL characters."""
    lines = raw.splitlines() if isinstance(raw, str) else [x for x in raw if isinstance(x, str)] if isinstance(raw, list) else []
    out = []
    for line in (x.strip() for x in lines):
        if not line:
            continue
        if len(line) > MAX_URL:
            raise ValueError(f"An address is longer than {MAX_URL:,} characters.")
        if not URL.fullmatch(line):
            raise ValueError("Each line needs to be an Apprise address, such as discord://... or ntfys://...")
        if line not in out:
            out.append(line)
    if len(out) > MAX_URLS:
        raise ValueError(f"Hoard keeps up to {MAX_URLS} addresses.")
    return out


def urls(cfg: dict) -> list[str]:
    """The addresses kept, or [] (none, or the protected storage can't be read)."""
    kept = vault.load_secret(cfg, SECRET)
    try:
        return clean_urls(kept or "")
    except ValueError:
        return []


_kept: int | None = None
_described: list[dict] | None = None


def kept(cfg: dict) -> int:
    """How many addresses are kept, for Settings: read once, then remembered (reading the Keychain or the keyring
    starts a program, and Settings asks every time it opens)."""
    return len(described(cfg))


# Each service's name, by the start of its address (Apprise's own: https://appriseit.com/services/)
SERVICES = {"discord": "Discord", "tgram": "Telegram", "ntfy": "ntfy", "ntfys": "ntfy", "mailto": "Email", "mailtos": "Email",
            "pover": "Pushover", "slack": "Slack", "matrix": "Matrix", "matrixs": "Matrix", "gotify": "Gotify",
            "gotifys": "Gotify", "json": "Webhook", "jsons": "Webhook", "xml": "Webhook", "xmls": "Webhook",
            "form": "Webhook", "forms": "Webhook", "msteams": "Microsoft Teams", "pbul": "Pushbullet", "signal": "Signal",
            "signals": "Signal", "line": "LINE", "mastodon": "Mastodon", "toot": "Mastodon", "bark": "Bark", "barks": "Bark"}


def address_id(url: str) -> str:
    """The name the page knows an address by: made from it, but never giving it away."""
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


def _tail(text: str, n: int = 4) -> str:
    """The last few letters of something that tells two apart, never all of it."""
    text = str(text or "")
    return "…" + text[-n:] if len(text) > n * 2 else "…"


def _host(part: str) -> str:
    """A server's name from an address's first part (anything before an @ left out: it can be a name and password)."""
    host = part.rsplit("@", 1)[-1]
    name, colon, port = host.partition(":")
    if colon and not re.fullmatch(r"\d{1,5}", port):
        return ""
    head, dot, last = name.rpartition(".")   # (a name: its last part letters only, as example.com)
    named = dot and head and re.fullmatch(r"[A-Za-z0-9.-]+", head) and re.fullmatch(r"[A-Za-z]{2,}", last)
    return host if name == "localhost" or re.fullmatch(r"[\d.]+", name) or named else ""


def describe(url: str) -> dict:
    """An address as Settings shows it (issue #287): {"id", "service", "label"}, the label only what tells two of a
    service apart (a server's name, the end of a chat's or a webhook's number), never a token, password or key."""
    native = re.match(r"https://(?:\w+\.)?discord(?:app)?\.com/api/webhooks/(\d+)/", url, re.I)
    if native:   # (a Discord webhook's own address, pasted as it is: Apprise takes it)
        return {"id": address_id(url), "service": "Discord", "label": f"webhook {_tail(native.group(1))}"}
    scheme, _, rest = url.partition("://")
    s = scheme.lower()
    path, _, query = rest.partition("?")
    parts = [x for x in path.split("/") if x]
    label = ""
    if s == "discord":
        label = f"webhook {_tail(parts[0])}" if parts else ""
    elif s == "tgram":
        label = f"chat {_tail(parts[1])}" if len(parts) > 1 else ""
    elif s in ("ntfy", "ntfys"):
        host = _host(parts[0]) if len(parts) > 1 else "ntfy.sh"
        label = ", ".join(x for x in (host, f"topic {_tail(parts[-1], 3)}" if parts else "") if x)
    elif s in ("mailto", "mailtos"):
        to = (parse_qs(query).get("to") or [""])[0]
        if "@" in to:
            name, _, domain = to.partition("@")
            label = f"to {name[:1]}•••@{domain}"
        else:
            label = _host(parts[0]) if parts else ""
    elif s == "pover":
        label = f"user {_tail(parts[0].split('@')[0])}" if parts else ""
    elif s == "slack":
        label = f"workspace {_tail(parts[0])}" if parts else ""
    elif s in ("matrix", "matrixs"):
        label = ", ".join(x for x in (_host(parts[0]) if parts else "", f"room {_tail(parts[-1], 3)}" if len(parts) > 1 else "") if x)
    elif parts:
        label = _host(parts[0])
    return {"id": address_id(url), "service": SERVICES.get(s, scheme), "label": label}


def described(cfg: dict) -> list[dict]:
    """Each address kept, as Settings shows it (describe): read once, then remembered (see kept)."""
    global _described, _kept
    if _described is None:
        _described = [describe(u) for u in urls(cfg)]
        _kept = len(_described)
    return _described


def save_urls(cfg: dict, addresses: list[str]) -> None:
    """Keep these addresses (protected, as API keys are); none forgets them."""
    global _kept, _described
    if addresses:
        vault.save_secret(cfg, SECRET, "\n".join(addresses))
    else:
        vault.forget_key(cfg, SECRET)
    _kept, _described = len(addresses), [describe(u) for u in addresses]


def change(cfg: dict, action: str, address_id_: str = "", raw=None) -> list[dict]:
    """Change the addresses one at a time (issue #287): "add" these (one a line), "replace" the one with this id by
    another, or "remove" it. Returns them as Settings shows them. ValueError says what's wrong."""
    have = urls(cfg)
    ids = [address_id(u) for u in have]
    if action == "add":
        new = clean_urls(raw)
        if not new:
            raise ValueError("Type an address first, or build one.")
        merged = have + [u for u in new if u not in have]
        if len(merged) > MAX_URLS:
            raise ValueError(f"Hoard keeps up to {MAX_URLS} addresses.")
        save_urls(cfg, merged)
    elif action in ("replace", "remove"):
        if address_id_ not in ids:
            raise ValueError("That address isn't kept any more. Look again.")
        at = ids.index(address_id_)
        if action == "remove":
            save_urls(cfg, have[:at] + have[at + 1:])
        else:
            new = clean_urls(raw)
            if len(new) != 1:
                raise ValueError("Type or build the one address to put in its place.")
            save_urls(cfg, [u for u in have[:at] if u != new[0]] + new + [u for u in have[at + 1:] if u != new[0]])
    else:
        raise ValueError("Hoard doesn't know that.")
    return described(cfg)


def by_id(cfg: dict, address_id_: str) -> list[str]:
    """The address kept with this id, as a list of one (none when there's no such address)."""
    return [u for u in urls(cfg) if address_id(u) == address_id_]


def chosen(cfg: dict) -> set[str]:
    """What you chose to be sent (config.json's "apprise_events": names only, nothing secret)."""
    raw = cfg.get("apprise_events")
    return {e for e in raw if e in EVENTS} if isinstance(raw, list) else set()


def device_chosen(cfg: dict) -> set[str]:
    """What this device shows, as the system's own notifications, while Hoard runs (issue #457): config.json's
    "device_events"; until they're chosen, the routine check's finds (new products and updates), as before, unless
    "notify_found" was turned off."""
    raw = cfg.get("device_events")
    if isinstance(raw, list):
        return {e for e in raw if e in EVENTS}
    return {"new", "updates"} if cfg.get("notify_found", True) is not False else set()


def counts_only(cfg: dict) -> bool:
    """Whether notifications say how many alone (issue #457): no product's name, price, link or picture, for a lock
    screen or a channel others read. Off unless you turn it on."""
    return cfg.get("notify_counts_only") is True


DELIVERY = ("immediate", "digest", "off")
DEVICE = "device"   # this device's own notifications, as a place the news goes (beside each address's id)


def delivery(cfg: dict, place: str) -> str:
    """When a place gets the news (issue #457): "immediate" (as it happens), "digest" (in one message a day, at
    digest_at: hoard/digest.py) or "off". place: DEVICE, or an address's id. One not chosen: right away, as before."""
    raw = cfg.get("notify_delivery")
    got = raw.get(place) if isinstance(raw, dict) else None
    return got if got in DELIVERY else "immediate"


def clean_delivery(raw, places) -> dict:
    """notify_delivery as Settings sends it, checked: only these places (DEVICE, and the addresses' ids), each with a
    choice Hoard knows. Right away is kept as it's said too: a change is merged into what's kept (deep_merge), and a
    place set back to it must lose its digest or off."""
    if not isinstance(raw, dict):
        return {}
    return {p: raw[p] for p in places if raw.get(p) in DELIVERY}


DIGEST_AT = re.compile(r"([01]\d|2[0-3]):[0-5]\d")


def digest_at(cfg: dict) -> str:
    """The daily digest's time, "HH:MM" on this computer's clock: 09:00 until it's chosen."""
    at = cfg.get("notify_digest_at")
    return at if isinstance(at, str) and DIGEST_AT.fullmatch(at) else "09:00"


PRICE_RULES = ("any", "min", "target")
MIN_PCT = (1, 90)   # the least and most a price drop can be asked to be, in percent


def price_rule(cfg: dict) -> tuple[str, int]:
    """Which of a wishlist's price drops are news (issue #457): ("any", _), every one; ("min", percent), those that
    take percent or more off; ("target", _), only those that reach the target price you set on a product."""
    rule, pct = cfg.get("price_rule"), cfg.get("price_min_pct")
    ok = isinstance(pct, int) and not isinstance(pct, bool) and MIN_PCT[0] <= pct <= MIN_PCT[1]
    return (rule if rule in PRICE_RULES else "any", pct if ok else 10)


def newsworthy(cfg: dict, items: list) -> list[dict]:
    """The cheaper products (put_wishlists' cheaper_items) that are news by your rule (price_rule). One that reached
    the target price you set on it ("reached") always is."""
    rule, pct = price_rule(cfg)
    out = []
    for i in items:
        if not isinstance(i, dict):
            continue
        a, b = i.get("was_amount"), i.get("now_amount")
        numbers = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b))
        if i.get("reached") is True or rule == "any" or \
                (rule == "min" and numbers and a > b >= 0 and (a - b) / a * 100 >= pct - 1e-9):
            out.append(i)
    return out


class _Heard(logging.Handler):
    """What Apprise's services say went wrong (its warnings and errors), kept for the thread sending, so a failure
    can say why. Apprise's log goes only here: it can hold an address."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.here = threading.local()

    def emit(self, record: logging.LogRecord) -> None:
        """Keep what's said while this thread is sending (and nothing at other times)."""
        lines = getattr(self.here, "lines", None)
        if lines is not None and len(lines) < 10:
            try:
                lines.append(record.getMessage())
            except Exception:  # noqa: BLE001 - a message that can't be put together is one less reason, nothing more
                pass


_heard = _Heard()
_apprise_log = logging.getLogger("apprise")
_apprise_log.addHandler(_heard)
_apprise_log.propagate = False   # (not on to the launch log as it is: what it says can hold an address)


def scrub(text: str, addresses: list[str]) -> str:
    """What a service said, with every address and anything from one (a token, a host, a name) taken out."""
    text = URL.sub("…", str(text))
    for address in addresses:
        for part in re.split(r"[/:@?&=#,;+]+", address.split("://", 1)[-1]):
            if len(part) >= 4:
                text = text.replace(part, "…")
    return re.sub(r"\s+", " ", text).strip()[:300]


GOLD = "#F0B429"   # Hoard's colour, on a Discord embed's edge
HOARD_URL = "https://github.com/Soloflighter1010/Hoard-Asset-Manager"
HOARD_ICON = "https://raw.githubusercontent.com/Soloflighter1010/Hoard-Asset-Manager/main/packaging/icons/hoard-256.png"


def _asset(apprise, picture_url: str | None = None):
    """Hoard as Apprise names it on a rich message: its name, a line about it, its address, its icon and its colour.
    With picture_url, the picture a rich message shows is that one (a product's, on its store's image host) and not
    Hoard's icon, which stays in the footer."""
    asset = apprise.AppriseAsset(app_id="Hoard", app_desc="Hoard Asset Manager", app_url=HOARD_URL)
    try:
        asset.image_url_mask = picture_url or HOARD_ICON
        asset.image_url_logo = HOARD_ICON
        asset.html_notify_map = {k: GOLD for k in list(asset.html_notify_map)}
        asset.default_html_color = GOLD
    except Exception:  # noqa: BLE001 - an Apprise without these: its own look, the message all the same
        pass
    return asset


def embeds(url: str) -> bool:
    """Whether an address is a Discord webhook's, which shows a message as an embed."""
    return url.split("://", 1)[0].lower() == "discord" or \
        bool(re.match(r"https://(?:\w+\.)?discord(?:app)?\.com/api/webhooks/", url, re.I))


def rich(url: str, link: str | None = None) -> str:
    """An address as it's sent to (issue #285): a Discord webhook's asks for an embed (Markdown, Hoard's footer and icon,
    and the link, when there is one); others are as you gave them. Nothing you set on an address is changed."""
    if not embeds(url):
        return url
    have = {k.lower() for k in parse_qs(urlsplit(url).query, keep_blank_values=True)}
    add = [f"{k}={v}" for k, v in (("format", "markdown"), ("footer", "yes"), ("image", "yes")) if k not in have]
    if link and "href" not in have and re.fullmatch(r"https://[^\s?#]+(?:\?[^\s#]*)?", link):
        from urllib.parse import quote
        add.append("href=" + quote(link, safe=""))
    return url + ("&" if "?" in url else "?") + "&".join(add) if add else url


STRUCTURED = ("json", "jsons", "form", "forms", "xml", "xmls")   # webhooks Apprise sends fields of their own to


def structured(url: str, fields: dict | None = None) -> str:
    """An address as it's sent to (issue #457): a JSON, form or XML webhook's is given the news's fields as fields of
    their own beside Apprise's title and message (Apprise's ":name=value"), so what reads it needn't read the words:
    the event, how many, and how a task went. A field you set on the address yourself stays as you set it."""
    if not fields or url.split("://", 1)[0].lower() not in STRUCTURED:
        return url
    from urllib.parse import quote
    have = {k.lower() for k in parse_qs(urlsplit(url).query, keep_blank_values=True)}
    add = [f":{k}={quote(str(v), safe='')}" for k, v in fields.items()
           if re.fullmatch(r"[a-z_]{1,20}", k) and f":{k}" not in have and v not in (None, "")]
    return url + ("&" if "?" in url else "?") + "&".join(add) if add else url


def templated(url: str, path: str) -> str:
    """A Discord address that sends the payload in the file at path as it is (Apprise's template), not an embed it
    makes itself: the cheaper products' embeds, each with its own picture (issue #457)."""
    from urllib.parse import quote
    return url + ("&" if "?" in url else "?") + "template=" + quote(path, safe="")


def deliver(addresses: list[str], body: str, title: str = TITLE, event: str = "test", link: str | None = None,
            picture=None, picture_url: str | None = None, discord: dict | None = None,
            fields: dict | None = None) -> str | None:
    """Send now, to each service in turn, noting in Hoard's log what it was for (event) and how each service took it
    (issue #238). body is Markdown: each service gets it as it shows best (issue #285); link is what a Discord embed
    links to. picture (its bytes and type, or what fetches them) goes with it where a service takes pictures, as a
    file; a Discord embed shows the picture at picture_url itself (its https address on a store's image host), in
    the embed with everything else, and is sent no file: Discord posts a file as a message of its own, under the
    embed (issue #330). discord: the payload a Discord webhook is sent instead, as it is (embeds of Hoard's own, each
    with its picture: issue #457); fields: what a JSON, form or XML webhook is sent as fields of their own
    (structured). None when every service took it, or what went wrong, in what each service said (never an address:
    they hold tokens)."""
    try:
        import apprise
    except ImportError:
        log(f"A notification through Apprise ({event}) wasn't sent: Apprise isn't installed.")
        return "Apprise isn't installed."
    payload_file = None
    if isinstance(discord, dict) and discord.get("embeds") and any(embeds(u) for u in addresses):
        # Apprise reads it from a file of its own, sent as it is (issue #457). It opens the file in the computer's own
        # encoding (Windows': cp1252, where ¥ would come out as Â¥), so the file is plain ASCII, every other letter
        # escaped as JSON does (\u00a5); and it fills in {{placeholders}}, so a name's {{ is escaped too.
        text = json.dumps(discord, ensure_ascii=True).replace("{{", "{\\u007b")
        try:
            with tempfile.NamedTemporaryFile("w", prefix="hoard-discord-", suffix=".json", delete=False, encoding="ascii") as fh:
                fh.write(text)
                payload_file = Path(fh.name)
        except OSError:
            payload_file = None   # (Apprise's own embed, as before)
    try:   # (a service Apprise can't find, as when its services weren't packed with Hoard's app: issue #237)
        sender = apprise.Apprise(asset=_asset(apprise))
        shown = picture_url if isinstance(picture_url, str) and re.fullmatch(r"https://[^\s{}]+", picture_url) else None
        pictured = _asset(apprise, shown) if shown and any(embeds(u) for u in addresses) and payload_file is None else None

        def address(u: str) -> str:
            """One address as it's sent to: Discord's with its embed (or Hoard's own payload), a webhook's with its
            fields, the rest as they are."""
            if embeds(u):
                return templated(rich(u, link), str(payload_file)) if payload_file is not None else rich(u, link)
            return structured(u, fields)
        added = sum(bool(sender.add(address(u), asset=pictured) if pictured is not None and embeds(u)
                         else sender.add(address(u))) for u in addresses)
        services = list(sender)
    except Exception as e:  # noqa: BLE001 - Apprise's own problem, said in Hoard's words
        log(f"A notification through Apprise ({event}) wasn't sent: Apprise couldn't start ({type(e).__name__}).")
        return f"Apprise couldn't start ({type(e).__name__}). Run Setup again, or reinstall Hoard."
    unknown = len(addresses) - added
    if not services:
        log(f"A notification through Apprise ({event}) wasn't sent: none of the addresses is one Apprise knows.")
        return "None of the addresses is one Apprise knows."
    took, problems = [], []
    attach, pic_file = None, None

    def in_embed(service) -> bool:
        """Whether this service's message shows the picture itself (Apprise's embed, or Hoard's own)."""
        return (pictured is not None and getattr(service, "asset", None) is pictured) or \
            (payload_file is not None and bool(getattr(service, "template", None)))
    if picture and any(getattr(s, "attachment_support", False) and not in_embed(s) for s in services):
        try:   # (fetched only now there's a service to send it to as a file)
            picture = picture() if callable(picture) else picture
        except Exception:  # noqa: BLE001 - no picture, the message all the same
            picture = None
    else:
        picture = None
    if picture:   # (the product's picture, as a file Apprise can send)
        ext = {"image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}.get(picture[1], ".jpg")
        with tempfile.NamedTemporaryFile(prefix="hoard-picture-", suffix=ext, delete=False) as fh:
            fh.write(picture[0])
            pic_file = Path(fh.name)
        try:
            attach = apprise.AppriseAttachment(str(pic_file))
        except Exception:  # noqa: BLE001 - no picture, the message all the same
            attach = None
    for service in services:
        name = str(getattr(service, "service_name", "") or type(service).__name__)
        _heard.here.lines = []
        try:
            kwargs = {"attach": attach} if attach is not None and getattr(service, "attachment_support", False) \
                and not in_embed(service) else {}
            # (a service that shows only plain text gets it as text, as Apprise would render it for that service)
            resolve = getattr(service, "resolve_format", None)
            text_only = callable(resolve) and str(getattr(resolve(apprise.NotifyFormat.MARKDOWN), "value", "")) == "text"
            ok = bool(service.notify(body=plain(body) if text_only else body, title=title,
                                     body_format=apprise.NotifyFormat.TEXT if text_only else apprise.NotifyFormat.MARKDOWN, **kwargs))
        except Exception as e:  # noqa: BLE001 - a service's own error: its kind, never its words (they may hold an address)
            ok = False
            _heard.here.lines.append(type(e).__name__)
        finally:
            said, _heard.here.lines = _heard.here.lines, None
        if ok:
            took.append(name)
        else:
            why = scrub(said[-1], addresses) if said else "it didn't answer as it should"
            problems.append(f"{name} didn't take it: {why}")
    for left in (pic_file, payload_file):
        if left is not None:
            try:
                left.unlink()
            except OSError:
                pass
    if took:
        log(f"A notification through Apprise ({event}) was sent: {', '.join(took)} took it.")
    for p in problems:
        log(f"A notification through Apprise ({event}) wasn't sent: {p}")
    if unknown:
        log(f"A notification through Apprise ({event}): {unknown} of the addresses isn't one Apprise knows.")
    if problems:
        return " ".join(p if p.endswith(".") else p + "." for p in problems) + \
            " Check its address, and that it can be reached from this computer."
    if unknown:
        return f"{unknown} of the addresses isn't one Apprise knows; the rest were sent it."
    return None


_out: queue.Queue = queue.Queue(maxsize=50)
_worker: threading.Thread | None = None
_lock = threading.Lock()


def send(cfg: dict, event: str, body: str, title: str = TITLE, link: str | None = None, picture=None,
         picture_url: str | None = None, discord: dict | None = None, fields: dict | None = None) -> bool:
    """Send this news in the background, if it's an event you chose and there may be addresses kept. True when it's
    on its way. picture, picture_url, discord and fields are deliver's. Never raises: notifications never get in the way of what Hoard is doing. The addresses are read by
    the worker, not here: reading the Keychain or the keyring starts a program, and a task that sends news (as it
    finishes) would wait for it. Each address has it as you chose (delivery): right away, in the digest, or not."""
    if event not in chosen(cfg) or not available() or _kept == 0:   # (none kept, as far as Hoard knows)
        return False
    if not feature_on(cfg, "notifications") or (event == "prices" and not feature_on(cfg, "prices")):
        return False   # (turned off in Settings, Features: issue #422)
    return _queue({"cfg": cfg, "event": event, "body": body, "title": title, "link": link, "picture": picture,
                   "picture_url": picture_url, "discord": discord, "fields": fields})


def send_digest(cfg: dict, news: list[dict]) -> bool:
    """Send the daily digest (hoard/digest.py's news, taken) to each address it's for, in the background: one message
    each, of its own news. True when it's on its way."""
    if not news or not available():
        return False
    return _queue({"cfg": cfg, "event": "digest", "news": news})


def _queue(job: dict) -> bool:
    """Put a notification in the worker's queue, starting the worker if it isn't running."""
    global _worker
    with _lock:
        if _worker is None or not _worker.is_alive():
            _worker = threading.Thread(target=_work, name="apprise", daemon=True)
            _worker.start()
    try:
        _out.put_nowait(job)
    except queue.Full:
        return False
    return True


def _work() -> None:
    """The background worker: send each notification waiting to the addresses kept that have it right away
    (deliver notes each in Hoard's log), and keep it for the digest of those that have it once a day (issue #457);
    or send a digest. Nothing stops it: a notification that can't be sent is noted, and the next one is sent."""
    global _kept
    from . import digest
    while True:
        job = _out.get()
        cfg, event = job["cfg"], job["event"]
        try:
            addresses = urls(cfg)
            _kept = len(addresses)
            if event == "digest":   # (each address its own message; one that isn't sent keeps its news for the next)
                for u in addresses:
                    mine = digest.for_place(job["news"], address_id(u))
                    if not mine:
                        continue
                    try:
                        title, body = digest.message(mine, counts_only(cfg))
                        problem = deliver([u], body, title, "digest", fields={"event": "digest", "count": len(mine)})
                    except Exception as e:  # noqa: BLE001 - this address's, never the rest's
                        problem = type(e).__name__
                    if problem:
                        digest.put_back(mine, address_id(u))
                continue
            now = [u for u in addresses if delivery(cfg, address_id(u)) == "immediate"]
            later = [address_id(u) for u in addresses if delivery(cfg, address_id(u)) == "digest"]
            if now:
                deliver(now, job["body"], job["title"], event, job["link"], job["picture"], job["picture_url"],
                        job["discord"], job["fields"])
            if later:
                digest.keep(event, job["title"], job["body"], later)
        except Exception as e:  # noqa: BLE001 - the worker carries on with the next
            log(f"A notification through Apprise ({event}) wasn't sent ({type(e).__name__}).")
            if event == "digest":   # (the addresses couldn't be read: its news waits for the next one)
                try:
                    digest.put_back(job["news"])
                except Exception:  # noqa: BLE001 - nothing more to do
                    pass


# What's sent, in words: counts only, never a product's name.
def plural(n: int, one: str, many: str | None = None) -> str:
    return f"{n:,} {one if n == 1 else many or one + 's'}"


def found_text(counts: dict, event: str) -> str | None:
    """The routine check's news, for "new" or "updates" (None when there's none of that), in Markdown."""
    n = counts.get("new" if event == "new" else "updates") or 0
    if not n:
        return None
    what = plural(n, "new product") if event == "new" else plural(n, "update")
    return f"The routine check found **{what}**. Open Hoard to choose what to download."


def md(text) -> str:
    """Text as Markdown shows it as it is (a product's name with * or [ in it, say)."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|~>])", r"\\\1", str(text or ""))


def plain(text: str) -> str:
    """Markdown as plain text, for a service that shows only that: no ** or ~~, a link's words then its address."""
    text = re.sub(r"\[((?:\\.|[^\]\\])*)\]\((https?://[^)\s]+)\)", r"\1 (\2)", str(text or ""))
    text = re.sub(r"~~(.+?)~~ \*\*(.+?)\*\*", r"\1 → \2", text)   # (a price that went down: was, then now)
    text = re.sub(r"(\*\*|~~)(.+?)\1", r"\2", text)
    return re.sub(r"\\([\\`*_{}\[\]()#+\-.!|~>])", r"\1", text)


GOLD_INT = int(GOLD[1:], 16)   # (Hoard's colour as Discord's embeds take it)
SHOWN_ITEMS = 5   # cheaper products named in a message (Discord: an embed each, up to 9; the rest are counted)


def _say(lang: str, english: str, *values) -> str:
    """Hoard's words in a language (hoard/i18n.py): this device's notifications are in the pages' language."""
    from .i18n import say
    return say(lang, english, *values)


def money(like: str, amount: float) -> str:
    """An amount written as a price was written (like): its currency's sign or code where it had it, its separators and
    as many decimals ("$20.13" makes 0.02 "$0.02"; "¥1,500" makes 300 "¥300"; "20,13 €" makes 0.02 "0,02 €")."""
    like = str(like or "")
    m = re.search(r"\d(?:[\d,.\s]*\d)?", like)
    if not m:
        return f"{amount:,.2f}"
    number = m.group(0)
    dec = re.search(r"[.,](\d{1,2})$", number)
    places = len(dec.group(1)) if dec else 0
    text = f"{amount:,.{places}f}"
    if dec and number[-places - 1] == ",":   # (a comma for decimals: dots, or the price's own spaces, for thousands)
        text = text.replace(",", " " if " " in number else ".").rsplit(".", 1)
        text = ",".join(text) if places else text[0]
    return like[:m.start()] + text + like[m.end():]


def price_change(item: dict) -> dict:
    """A wishlist product that got cheaper (issue #457): its old and new prices as its store wrote them, its currency's
    code where they don't say it, and how much less, in the price's own form and as a share of what it was (only when
    both prices are in one currency); and, when this took it to the target price you set on it, that target ("target")
    and the words that say so ("goal")."""
    was, now = str(item.get("was") or ""), str(item.get("now") or "")
    a, b, code = item.get("was_amount"), item.get("now_amount"), item.get("currency")
    known = isinstance(code, str) and re.fullmatch(r"[A-Z]{3}", code) is not None   # (both in it: sets.put_wishlists)
    out = {"was": was, "now": now, "cur": code if known and code not in now else "", "down": "", "pct": "", "target": "",
           "goal": ""}
    if known and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in (a, b)) and a > b >= 0:
        share = (a - b) / a * 100
        out["down"] = money(now, a - b)
        out["pct"] = f"{share:.{2 if share < 1 else 1 if share < 10 else 0}f}%"
    goal = item.get("target")
    if item.get("reached") is True and isinstance(goal, (int, float)) and not isinstance(goal, bool):
        out["target"] = money(now, goal)   # (it reached the target price you set on it: issue #457)
        out["goal"] = f"At or below your target of {out['target']}."
    return out


def cheaper_message(count: int, items: list[dict], private: bool = False, lang: str = "en") -> dict:
    """Wishlist products that got cheaper (issues #285, #457), told so the change shows at a glance:
    - title: the product's new price when it's one ("Galaxy Fit dropped to $20.13"), or how many;
    - body (Markdown, for Apprise): each of the first few, its name linked to its store page, its old price struck out,
      then its new one, and how much less ("↓ Down $0.02 (0.10%)"), and how many more;
    - link: the first one's page; picture_url: its picture;
    - discord: a Discord webhook's payload, an embed for each (up to 9), its picture large under its own prices;
    - device: (title, text) for this device's notification, in the pages' language (lang).
    private (Counts only): how many alone: no names, prices, links or pictures."""
    from .safety import store_link
    shown = [i for i in items if isinstance(i, dict)][:SHOWN_ITEMS]
    first_line = f"**{plural(count, 'product')}** on your wishlists {'is' if count == 1 else 'are'} cheaper than before."
    if private or not shown:
        return {"title": "Cheaper on your wishlists", "body": first_line, "link": None, "picture_url": None, "discord": None,
                "device": (_say(lang, "A product on your wishlists got cheaper") if count == 1 else
                           _say(lang, "{0} products on your wishlists got cheaper", f"{count:,}"),
                           _say(lang, "Open Hoard to see it." if count == 1 else "Open Hoard to see them."))}
    rows, embeds_ = [], []
    for i in shown:
        c, url = price_change(i), (store_link(i.get("store"), i.get("url")) if i.get("store") else None)
        name = str(i.get("name") or "")
        prices = f"~~{md(c['was'])}~~ → **{md(c['now'])}**" + (f" {c['cur']}" if c["cur"] else "")
        down = f"↓ Down {md(c['down'])} ({c['pct']})" if c["down"] else ""
        rows.append((name, url, prices, down.replace("Down", "down", 1), c))
        embed = {"title": f"{name} dropped to {c['now']}"[:256], "color": GOLD_INT,
                 "description": prices + (f"\n**{down}**" if down else "") + (f"\n{md(c['goal'])}" if c["goal"] else "")}
        if url:
            embed["url"] = url
        pic = i.get("picture_url")
        if isinstance(pic, str) and re.fullmatch(r"https://[^\s{}]+", pic):
            embed["image"] = {"url": pic}   # (large, under the prices; none: the text alone)
        embeds_.append(embed)
    name, url, prices, down, c = rows[0]
    more = count - len(rows)
    if count == 1:
        title = f"{name} dropped to {c['now']}"
        body = "\n".join([f"[{md(name)}]({url})" if url else md(name), prices] + ([f"**{down.replace('down', 'Down', 1)}**"] if down else [])
                         + ([md(c["goal"])] if c["goal"] else []))
        device = (_say(lang, "{0} dropped to {1}", name, c["now"]),
                  (_say(lang, "Was {0}. Down {1} ({2}).", (c["was"] + " " + c["cur"]).strip(), c["down"], c["pct"])
                   if c["down"] else _say(lang, "Was {0}.", (c["was"] + " " + c["cur"]).strip()))
                  + (" " + _say(lang, "At or below your target of {0}.", c["target"]) if c["goal"] else ""))
    else:
        title = f"{count:,} products on your wishlists are cheaper"
        body = "\n".join([first_line] + [f"- {f'[{md(n)}]({u})' if u else md(n)}: {pr}" + (f", {d}" if d else "")
                                          + (f". {md(x['goal'])}" if x["goal"] else "")
                                          for n, u, pr, d, x in rows] + ([f"- and {more:,} more"] if more > 0 else []))
        device = (_say(lang, "{0} products on your wishlists got cheaper", f"{count:,}"),
                  _say(lang, "{0} dropped to {1}, and {2} more.", name, c["now"], f"{count - 1:,}"))
    content = (first_line if count > 1 else "") + (f"\nAnd {more:,} more: open Hoard to see them." if more > 0 else "")
    discord = {"username": "Hoard", "avatar_url": HOARD_ICON, "embeds": embeds_}
    if content.strip():
        discord["content"] = content.strip()
    return {"title": title[:250], "body": body, "link": rows[0][1] or next((r[1] for r in rows if r[1]), None),
            "picture_url": next((i.get("picture_url") for i in shown if i.get("picture_url")), None),
            "discord": discord, "device": device}


# What a task counted (jobs.Jobs._counted), as its news says each, in this order (issue #342): one, then many (each
# in the pages' language on this device: issue #457). Those in SAID_AT_NONE are said at 0 too: "0 new" is news,
# "0 left out" isn't.
COUNTED = (("read", "1 product read", "{0} products read"), ("new", "{0} new", "{0} new"), ("added", "{0} added", "{0} added"),
           ("already", "{0} already there", "{0} already there"), ("taken_out", "{0} taken out", "{0} taken out"),
           ("moved", "{0} moved", "{0} moved"), ("deleted", "1 file deleted", "{0} files deleted"),
           ("matched", "{0} matched to your library", "{0} matched to your library"),
           ("local", "1 Local product", "{0} Local products"), ("notes", "1 note", "{0} notes"), ("files", "1 file", "{0} files"),
           ("lists", "1 wishlist read", "{0} wishlists read"), ("cheaper", "{0} cheaper than before", "{0} cheaper than before"),
           ("left_out", "{0} left out", "{0} left out"))
SAID_AT_NONE = ("new", "added", "taken_out", "deleted")
DOWNLOADED = (("new_assets", "{0} new"), ("updated", "{0} updated"), ("failed", "{0} couldn't be downloaded"))
OUTCOMES = {"done": "{0} finished", "partial": "{0} partly done", "failed": "{0} failed", "stopped": "{0} stopped"}


def task_counts(record: dict, lang: str = "en") -> list[str]:
    """What a finished task counted (from its report), each as its news says it: how many, never which."""
    report = record.get("report") if isinstance(record.get("report"), dict) else {}
    counted = report.get("counts") if isinstance(report.get("counts"), dict) else {}
    downloaded = [report.get(k) for k, _ in DOWNLOADED]
    out = []
    for key, one, many in COUNTED:
        n = counted.get(key)
        if isinstance(n, int) and not isinstance(n, bool) and (n > 0 or (n == 0 and key in SAID_AT_NONE)) \
                and not (key == "new" and isinstance(downloaded[0], int)):   # (a sync says what it downloaded, below)
            out.append(_say(lang, one if n == 1 else many, f"{n:,}"))
    for key, words in DOWNLOADED:
        if isinstance(report.get(key), int) and report[key]:
            out.append(_say(lang, words, f"{report[key]:,}"))
    if all(isinstance(n, int) for n in downloaded) and not any(downloaded):
        out.append(_say(lang, "nothing new"))
    if isinstance(report.get("updates"), int):
        out.append(_say(lang, "1 product with updates" if report["updates"] == 1 else "{0} products with updates",
                        f"{report['updates']:,}"))
    return out


def task_title(record: dict, lang: str = "en") -> str:
    """A finished task's news's title, saying how it went ("Download partly done"), in a language (issue #457)."""
    from .jobs import TASK_NAMES
    name = _say(lang, TASK_NAMES.get(record.get("task"), "A task"))
    return _say(lang, OUTCOMES.get(record.get("outcome"), OUTCOMES["done"]), name)


def task_next(record: dict, lang: str = "en") -> str:
    """What to do next about a task that didn't all go (issue #457): a download some of whose files didn't come, tried
    again from Tasks. "" when Hoard doesn't know of anything."""
    report = record.get("report") if isinstance(record.get("report"), dict) else {}
    if record.get("outcome") in ("partial", "failed") and record.get("task") in ("download", "sync") and report.get("failed"):
        return _say(lang, "Open Tasks in Hoard to try again what couldn't be downloaded.")
    return ""


def task_text(record: dict) -> str:
    """A finished task, as the news says it: its name, how it went, and its counts (from its report): how many, never
    which; and what to do next, when Hoard knows. A download that found nothing says so."""
    from .jobs import TASK_NAMES
    name = TASK_NAMES.get(record.get("task"), "A task")
    counts, step = task_counts(record), task_next(record)
    said = {"failed": "failed", "partial": "partly done", "stopped": "stopped"}.get(record.get("outcome"), "done")
    return f"**{name}**: {said}" + (f" ({', '.join(counts)})." if counts else ".") + (f" {step}" if step else "")


def task_device(record: dict, lang: str = "en") -> tuple[str, str]:
    """A finished task as this device's notification says it (issue #457): its title saying how it went, then its
    counts and what to do next, in the pages' language."""
    counts, step = task_counts(record, lang), task_next(record, lang)
    text = ", ".join(counts)
    text = (text[:1].upper() + text[1:] + ".") if text else _say(lang, "Open Hoard to see what it did.")
    return task_title(record, lang), (text + (" " + step if step else ""))


SAMPLE_ITEM = {"store": "", "name": "Galaxy Fit", "url": None, "was": "$20.15", "now": "$20.13", "was_amount": 20.15,
               "now_amount": 20.13, "currency": "USD", "picture_url": HOARD_ICON}   # (issue #457's own example)


def sample(kind, private: bool = False, lang: str = "en") -> dict | None:
    """What Send a test sends as a sample of a kind of news (issue #457), as that news would be (Counts only too):
    "prices", a product on a wishlist two cents cheaper (Hoard's icon where its picture would be); "partial", a
    download partly done. Its title says it's a test. None for the plain test."""
    if kind == "prices":
        msg = cheaper_message(1, [SAMPLE_ITEM], private, lang)
        msg["fields"] = {"event": "prices", "count": 1}
    elif kind == "partial":
        record = {"task": "download", "outcome": "partial", "report": {"new_assets": 3, "updated": 1, "failed": 1}}
        msg = {"title": task_title(record), "body": task_text(record), "link": None, "discord": None,
               "device": task_device(record, lang), "fields": {"event": "task", "task": "download", "outcome": "partial"}}
    else:
        return None
    test = _say(lang, "Test: {0}", msg["device"][0])
    msg["title"], msg["device"] = "Test: " + msg["title"], (test, msg["device"][1])
    for embed in (msg.get("discord") or {}).get("embeds") or []:
        embed["title"] = ("Test: " + embed["title"])[:256]
    return msg
