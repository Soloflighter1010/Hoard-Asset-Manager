"""The daily digest (issue #457): the news for the places you chose to have it once a day (alerts.delivery is
"digest" for them), kept until then and sent to each as one message, what happened in the order it happened.

- Kept in notify-digest.json, one of Hoard's private documents (hoard/storage.py): each piece of news as it would
  have been sent then (its title and words, as Counts only had them), when it came, and which places it's for: an
  Apprise address's id, or "device" with this device's own words for it. Never an address: those stay where API
  keys are kept (alerts.urls).
- Sent once a day at notify_digest_at, on this computer's clock, while Hoard is open; one whose time went by while
  Hoard was closed is sent soon after it opens. At most MAX_KEPT pieces wait: the oldest go first.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timedelta

from . import storage
from .paths import data_dir
from .safety import DataFileError

MAX_KEPT = 200     # pieces of news waiting for the digest, at most
SHOWN = 20         # pieces a digest message lists; the rest are counted
MAX_BODY = 3600    # characters of a digest message's words (Discord shows 4,096 in an embed)
DEVICE = "device"  # this device's own notifications, as a place news goes (alerts.DEVICE)


def _path():
    """Where what waits for the digest is kept: one of Hoard's private documents (hoard/storage.py)."""
    return data_dir() / "notify-digest.json"


def _load() -> dict:
    """notify-digest.json as {"last": when the last digest was sent, "news": [...]}, each piece checked; a damaged
    file is read as nothing waiting (never an error for what's being sent)."""
    try:
        raw = storage.read_document(_path()) if storage.exists(_path()) else {}
    except (DataFileError, OSError, ValueError):
        raw = {}
    raw = raw if isinstance(raw, dict) else {}
    last = raw.get("last")
    news = []
    for n in raw.get("news") if isinstance(raw.get("news"), list) else []:
        if not isinstance(n, dict) or not isinstance(n.get("title"), str):
            continue
        to = [t for t in n.get("to") or [] if isinstance(t, str) and len(t) <= 32] if isinstance(n.get("to"), list) else []
        device = n.get("device")
        device = [str(device[0])[:250], str(device[1])[:500]] if isinstance(device, list) and len(device) == 2 else None
        if not to:
            continue
        news.append({"at": n["at"] if isinstance(n.get("at"), (int, float)) and not isinstance(n.get("at"), bool) else 0,
                     "event": str(n.get("event") or "")[:20], "title": n["title"][:250],
                     "body": n["body"][:4000] if isinstance(n.get("body"), str) else "", "to": to, "device": device})
    return {"last": last if isinstance(last, (int, float)) and not isinstance(last, bool) else 0, "news": news[-MAX_KEPT:]}


def _save(data: dict) -> None:
    """Keep what waits for the digest (the newest MAX_KEPT pieces), and when the last one was sent."""
    storage.write_document(_path(), json.dumps({"last": data["last"], "news": data["news"][-MAX_KEPT:]}, ensure_ascii=False))


def keep(event: str, title: str, body: str, to: list[str], device: tuple[str, str] | None = None) -> None:
    """Keep a piece of news for the next digest of each place in to (addresses' ids, or DEVICE with device: this
    device's (title, text) for it)."""
    to = [t for t in to if isinstance(t, str) and t]
    if not to:
        return
    with storage.metadata_lock:
        data = _load()
        data["news"].append({"at": time.time(), "event": event, "title": str(title or "")[:250], "body": str(body or "")[:4000],
                             "to": to, "device": [str(device[0])[:250], str(device[1])[:500]] if device else None})
        _save(data)


def waiting(place: str | None = None) -> int:
    """How many pieces of news are waiting for the digest (for one place, or any)."""
    return sum(1 for n in _load()["news"] if place is None or place in n["to"])


def slot(at: str, now: float) -> float:
    """The digest's last time to come (at: "HH:MM", on this computer's clock), at or before now: today's, once it has
    come, else yesterday's; as a time.time()."""
    hour, minute = (int(x) for x in at.split(":"))
    today = datetime.fromtimestamp(now)
    when = today.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if when > today:
        when = (today - timedelta(days=1)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    return when.timestamp()


def due(at: str, now: float | None = None) -> bool:
    """Is the digest due: none has been sent since its last time came (today's, or yesterday's when Hoard wasn't open
    then: it's sent soon after Hoard opens)?"""
    now = time.time() if now is None else now
    return _load()["last"] < slot(at, now)


def take(now: float | None = None) -> list[dict]:
    """The news waiting (each {"at", "event", "title", "body", "to", "device"}), oldest first, taken: none waits
    any more, and the digest is noted as sent now."""
    with storage.metadata_lock:
        data = _load()
        news = data["news"]
        _save({"last": time.time() if now is None else now, "news": []})
    return news


def put_back(news: list[dict], place: str | None = None) -> None:
    """News taken that couldn't be sent (to one place, or to any), waiting again for the next digest, before what came
    since; when it came and what it says stay as they were."""
    again = [{**n, "to": [place] if place else n["to"]} for n in news if place is None or place in n["to"]]
    if not again:
        return
    with storage.metadata_lock:
        data = _load()
        data["news"] = again + data["news"]
        _save(data)


def for_place(news: list[dict], place: str) -> list[dict]:
    """The pieces of news for one place."""
    return [n for n in news if place in n["to"]]


def counted(news: list[dict], lang: str | None = None) -> list[dict]:
    """The news as Counts only says it, when it's on as the digest is sent (it may have been turned on since): a
    wishlist's price drops name no product, nor its price (lang: this device's words, in the pages' language)."""
    out = []
    for n in news:
        if n.get("event") == "prices":
            from .i18n import say
            n = {**n, "title": "Cheaper on your wishlists", "body": ""}
            if n.get("device"):
                n["device"] = [say(lang or "en", "Cheaper on your wishlists"), ""]
        out.append(n)
    return out


def message(news: list[dict], private: bool = False) -> tuple[str, str]:
    """A digest for an Apprise address: its title, and its words (Markdown): each piece's title in bold and its
    words under it, oldest first, the first SHOWN of them (and no more than MAX_BODY characters), then how many more.
    private: Counts only, as it is now (counted)."""
    from .alerts import md
    news = counted(news) if private else news
    count = len(news)
    title = "Hoard's digest: 1 notification" if count == 1 else f"Hoard's digest: {count:,} notifications"
    parts, size = [], 0
    for n in news[:SHOWN]:
        part = f"**{md(n['title'])}**" + (f"\n{n['body']}" if n["body"] else "")
        if parts and size + len(part) > MAX_BODY:
            break
        parts.append(part[:MAX_BODY])
        size += len(part) + 2
    more = count - len(parts)
    if more > 0:
        parts.append(f"And {more:,} more: open Hoard to see what happened.")
    return title, "\n\n".join(parts)


def device_message(news: list[dict], lang: str = "en", private: bool = False) -> tuple[str, str]:
    """A digest for this device's own notification, in the pages' language: how many, then the first few titles.
    private: Counts only, as it is now (counted)."""
    from .i18n import say
    news = counted(news, lang) if private else news
    count = len(news)
    title = say(lang, "Hoard's digest: 1 notification") if count == 1 else \
        say(lang, "Hoard's digest: {0} notifications", f"{count:,}")
    titles = [n["device"][0] for n in news if n.get("device")][:3]
    text = " · ".join(titles)
    if count > len(titles):
        text = (text + " · " if text else "") + say(lang, "and {0} more", f"{count - len(titles):,}")
    return title, text[:500]
