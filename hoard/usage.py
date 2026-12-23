"""Anonymous counts: off unless you turn on Share anonymous counts in Settings.

With it on, Hoard sends Hoard's counter (stats/worker.mjs, at hoard-stats.furryup.link) one short ping a day, for the
numbers on the website's "Hoard in numbers" page (site/stats.html). The ping is exactly three things:

    {"v": "6.0.0-beta.4", "since": "2026-11", "assets": 120}

- v: this copy's version.
- since: the month Hoard was first set up on this computer (kept in usage.json from then on).
- assets: how many products it looks after (your stores' and Local's, hidden and removed ones left out), rounded to
  the nearest 10.

Nothing else: no ID (so two days' pings can't be told to come from the same Hoard), no name, store, product, setting,
folder or computer name. The counter adds each field to that day's totals on its own and keeps no ping and no IP
address. Settings' Show what's sent shows the ping as it would go now (preview()).

Only Hoard's own builds send it (the Tauri and Nuitka build: shell.BUILD), so a copy run from source never adds to the
numbers, whatever its settings say. A ping is tried once a UTC day at most: one that gets no answer (offline, or the
counter isn't there) isn't tried again until the next day. Each goes through egress (https, public addresses only,
no system proxies or cookies), to the counter's address and nowhere else.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .paths import data_dir
from .safety import DataFileError
from .storage import read_document, write_document
from . import storage

SERVER = "https://hoard-stats.furryup.link"
PING = SERVER + "/v1/ping"
SETTING = "share_counts"
FIRST_MONTH = "2024-01"   # the oldest install month the counter takes (Hoard is younger)
MOST_ASSETS = 100000      # the counter takes no more
EVERY = 60 * 60           # seconds between looks at whether today's ping is due (it's sent once a day at most)


def _file() -> Path:
    """Where Hoard keeps the month it was set up and the last day it tried a ping (on this computer only)."""
    return data_dir() / "usage.json"


def _state() -> dict:
    """What usage.json holds: {} when it's missing, damaged or not a dictionary."""
    try:
        saved = read_document(_file(), 64 * 1024) if storage.is_file(_file()) else {}
    except (DataFileError, OSError, ValueError):
        saved = {}
    return saved if isinstance(saved, dict) else {}


def _save(state: dict) -> None:
    """Keep usage.json as given; a disk that won't take it only means asking again next time."""
    try:
        write_document(_file(), json.dumps(state))
    except OSError:
        pass


def _month(ts: float) -> str:
    """A time as its month in UTC, "2026-12", as the ping's since says it."""
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m")


def today(now: float | None = None) -> str:
    """Today in UTC, as the counter counts days."""
    return datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).strftime("%Y-%m-%d")


def _first_seen(folder: Path) -> float | None:
    """When Hoard's folder was made, as near as this computer can say: its creation time where the system keeps one
    (Windows, macOS), else the oldest change to anything in it."""
    try:
        st = folder.stat()
    except OSError:
        return None
    if getattr(st, "st_birthtime", None):
        return st.st_birthtime
    if sys.platform == "win32":
        return st.st_ctime   # (on Windows, the creation time)
    times = [st.st_mtime]
    try:
        with os.scandir(folder) as entries:
            for e in entries:
                try:
                    times.append(e.stat(follow_symlinks=False).st_mtime)
                except OSError:
                    pass
    except OSError:
        pass
    return min(times)


def installed_month(now: float | None = None) -> str:
    """The month Hoard was set up here (YYYY-MM): worked out once, from when its folder was made, then kept."""
    now = time.time() if now is None else now
    state = _state()
    kept = state.get("installed")
    if isinstance(kept, str) and len(kept) == 7 and FIRST_MONTH <= kept <= _month(now):
        return kept
    seen = _first_seen(data_dir())
    month = min(max(_month(seen) if seen is not None else _month(now), FIRST_MONTH), _month(now))
    _save({**state, "installed": month})
    return month


def rounded(n: int) -> int:
    """A count to the nearest 10 (5 up), at most MOST_ASSETS."""
    n = max(0, int(n))
    return min(MOST_ASSETS, (n + 5) // 10 * 10)


def count(items, downloaded, left_out) -> int:
    """How many products Hoard looks after: those in your stores' library (items) and those on disk (downloaded: the
    downloads index's, Local's among them), each once, except those in left_out (hidden and removed ones)."""
    from .tags import tag_key
    keys = set()
    for i in items or []:
        key = i.get("tag_key") or tag_key(str(i.get("store") or ""), str(i.get("name") or ""), i.get("id"))
        keys.add(key)
    for a in downloaded or []:
        if a.get("tag_key"):
            keys.add(a["tag_key"])
    return len(keys - set(left_out or ()))


def assets_of(srv) -> int:
    """count() for a running Hoard."""
    from .marks import MarkStore
    items, _ = srv.lib.snapshot()
    marks = MarkStore()
    return count(items, srv.index(stale_ok=True).get("assets", []), marks.keys("hidden") | marks.keys("removed"))


def ping(assets: int, now: float | None = None) -> dict:
    """The ping, exactly as it's sent."""
    return {"v": __version__, "since": installed_month(now), "assets": rounded(assets)}


def official() -> bool:
    """Is this one of Hoard's own builds (the only ones that send counts)?"""
    from . import shell
    return bool(shell.BUILD)


def on(cfg: dict) -> bool:
    """Is Share anonymous counts on (it's off unless you turn it on)?"""
    return cfg.get(SETTING) is True


def due(cfg: dict, now: float | None = None) -> bool:
    """Is a ping to be tried now: counts on, one of Hoard's own builds, and none tried yet today?"""
    return on(cfg) and official() and _state().get("tried") != today(now)


def preview(cfg: dict, assets: int, now: float | None = None) -> dict:
    """What Settings' Show what's sent shows: the ping as it would go now, where it goes, and when one last went."""
    state = _state()
    return {"on": on(cfg), "official": official(), "to": PING, "ping": ping(assets, now),
            "sent": state.get("sent") if isinstance(state.get("sent"), str) else ""}


def send(cfg: dict, assets: int, now: float | None = None) -> bool:
    """Today's ping, if it's due: tried once (an answer or none), so the next try is tomorrow. True when the counter
    took it."""
    if not due(cfg, now):
        return False
    from . import egress
    import requests
    body = ping(assets, now)
    state = {**_state(), "tried": today(now)}
    _save(state)
    try:
        r = egress.send("POST", PING, "Hoard", json=body, timeout=20, headers={"Accept": "application/json"})
    except (requests.RequestException, egress.UnsafeRequest, OSError):
        return False
    if r.status_code == 204:
        _save({**state, "sent": today(now)})
        return True
    return False


def tick(srv) -> None:
    """The scheduler's hourly look (server.py's start_schedule): today's ping, if it's due."""
    if due(srv.cfg):
        send(srv.cfg, assets_of(srv))
