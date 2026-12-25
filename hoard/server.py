"""The local server behind Hoard's window: the Library and Downloads pages and everything they ask for.

It only answers this computer unless started with --host (then other devices need HTTPS), refuses requests
that name another host, and takes actions only from this computer, sent as JSON. Every request for data,
images or an action needs this run's access key, from this computer too (check_access): Hoard opens its
page with a one-time link that the page trades for the key. Every page is sent with a strict
Content-Security-Policy; everything else is sandboxed.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import secrets
import sys
import threading
import time
import traceback
import webbrowser
from shutil import rmtree
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

from . import __version__, alerts, backup, credits, diagnostics, i18n, itch, libraries, loading, needs, packages, places, previous, projects, sets, shortlinks, space, storage, themes, updater, usage, vault, wishlists
from .changelog import whats_new
from .asset_updates import AssetUpdates
from .browser import (SigninsUnprotected, browser_name, custom_program, forget_retired_signins, not_chromium, signin_protection,
                      signins_root, use_channel)
from .stores.policy import RETIRED
from .config import DEFAULT_CONFIG, FEATURES, apply_store_sites, clean_payhip_shop, deep_merge, feature_on, payhip_shops, root_dir, save_config
from .downloader import (build_catalog, catalog_seal, collect_catalog, delete_downloaded_files, download_retries, integrity_summary,
                         restore_previous, file_rules, remembered_files, ruled_out, MAX_REMEMBERED, MAX_PROBLEMS, STORE_DIRS,
                         edits_root, last_integrity, make_editable_copy, reseal_catalog, resolve_problem)
from .downloads import build_index, library_status, reveal, with_tags
from .jobs import MAX_SKIP, PROJECTS, ROUTINE_CHOICES, SIDE, STORE, Jobs, claims, clash, Schedule, download_skip, forget_deleted_signins, routine_hours, routine_record, save_routine
from .net import blocked_here, blocked_message, is_network_error
from .wishlists import read_store_page   # (Add products by link: tests stand in for it here)
from .library import (DOWNLOADABLE, IMPORTABLE, STORES, Library, cache_images, common_words, enrich, fetch_picture, fetch_thumbnail, import_saved_pages,
                      save_picture_looks, stack_by_picture)
from .paths import LIBRARY_FILE, STORE_PYTHON_NOTE, WEB, default_downloads, store_python
from .safety import (LOOPBACK, SECURITY_HEADERS, TLSServerMixin, check_access, contained_rel, content_security_policy,
                     fetch_public, header_safe, network_tls, open_under, rel_to_path, safe_join, safe_name, store_sites, UnsafePath)
from .app import token_matches
from .marks import MarkStore, PinError, is_archived
from .setup import browser_problem, migrate_from, setup_status, signed_in
from .tags import TagStore, key_resolver, product_type, tag_key, tag_overview
from .vpm import api as vpm_api, logbook as vpm_log

PAGES = {"/": "library.html", "/index.html": "library.html", "/downloads": "downloads.html"}
FONT_FILES = ("DelaGothicOne-Regular.woff2", "ZenMaruGothic-Medium.woff2", "ZenMaruGothic-Bold.woff2",
              "OpenDyslexic-Regular.woff2", "OpenDyslexic-Bold.woff2")
# Actions that prove themselves another way than the access key: the one-time link a page is opened with,
# and a second copy of Hoard with the token in the running copy's private file.
MAX_UNWRAPPED = 5000   # gifts remembered as opened (issue #263): the last ones opened, past that
UNLOCK_MINUTES = 15   # how long unlocking the hidden library lasts in one browser, extended while it's in use
ENTRY_SECONDS = 300   # how long a one-time link to open Hoard's page stays usable, if it's never used
BROWSER_CHOICES = ("", "msedge", "chrome", "brave", "vivaldi", "opera", "opera_gx", "custom", "chromium")
TEXT_SIZES = (100, 115, 130, 150)   # percent
FONTS = ("standard", "dyslexic")    # Settings, Accessibility: the pages' own, or OpenDyslexic
JOB_SETTINGS = ("root", "browser_channel", "browser_path", "stores", "payhip_shops", "library_folders")   # read by a running job: not changed during one


def setting_uses(body: dict) -> frozenset:
    """What a change to the settings a running task reads (JOB_SETTINGS) would change under it, as jobs.claims names
    what a task uses (issue #403): only a task that uses one of those makes the change wait. A store's own settings
    are that store's; Payhip's shops, Payhip's; the store browser, every store's; the downloads and library folders,
    the downloads'."""
    from .jobs import EVERY_STORE
    uses: set = set()
    if "root" in body or "library_folders" in body:
        uses |= {"downloads", "local"}
    if "browser_channel" in body or "browser_path" in body:
        uses |= {EVERY_STORE, "browser"}
    if "payhip_shops" in body:
        uses.add("store:payhip")
    if "stores" in body:
        given = body["stores"]
        uses |= {f"store:{s}" for s in given if isinstance(s, str)} if isinstance(given, dict) and given else {EVERY_STORE}
    return frozenset(uses)
NEW_DAYS = (0, 1, 3, 7, 14, 30)     # how long something new in the library is marked New (0: never)


def new_cutoff(cfg: dict) -> str | None:
    """Items added since this time are New (issue #18); None when New is switched off."""
    days = cfg.get("new_days", 7)
    if days not in NEW_DAYS or not days or isinstance(days, bool):
        return None
    from datetime import datetime, timedelta, timezone
    return (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="seconds")
MAX_IMPORT_FILES = 50   # saved pages in one request; the page sends more as several requests


def font_path(name: str) -> Path | None:
    """One of the bundled font files, or None. The path is built from Hoard's own list of names, never from the
    name asked for, so no request can name any other file."""
    for known in FONT_FILES:
        if known == name:
            path = WEB / "fonts" / known
            return path if path.is_file() else None
    return None


COLOUR_SCHEMES = ("standard", "colourblind", "custom")   # store colours (issue #112)
COLOURED = ("booth", "gumroad", "jinxxy", "payhip", "itch", "local")   # what has a colour of its own
HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{6}")


def custom_colours(given) -> dict:
    """Your own store colours, as #rrggbb, for the stores that have one; anything else is left out."""
    given = given if isinstance(given, dict) else {}
    return {k: given[k].lower() for k in COLOURED if isinstance(given.get(k), str) and HEX_COLOUR.fullmatch(given[k])}


def display_settings(cfg: dict) -> dict:
    """Text size, motion, the glow, the store colours and the theme, as the pages apply them."""
    d = cfg.get("display") if isinstance(cfg.get("display"), dict) else {}
    mine = themes.mine(d.get("my_themes"))   # your own themes (Settings, Appearance, Import a theme), checked again
    return {"text_size": d.get("text_size") if d.get("text_size") in TEXT_SIZES else 100,
            "pause_animations": bool(d.get("pause_animations")), "reduce_motion": bool(d.get("reduce_motion")),
            "glow": d.get("glow") is not False,
            "seasonal": d.get("seasonal") is not False,   # Seasonal Secrets (issue #260): on unless you turn it off
            # easier reading: OpenDyslexic for Latin letters, and more space between letters, words and lines
            "font": d.get("font") if d.get("font") in FONTS else "standard", "spacing": bool(d.get("spacing")),
            "card_outlines": bool(d.get("card_outlines")),   # each card outlined, on a background of its own (#222)
            "blur_adult": d.get("blur_adult") is not False,   # adult products' pictures blurred, unless you turn it off (#311)
            "colours": d.get("colours") if d.get("colours") in COLOUR_SCHEMES else "standard",
            "custom_colours": custom_colours(d.get("custom_colours")),
            # the theme and Light or Dark (Settings, Appearance), with its colours for the page to put in place
            "theme": themes.theme_id(d.get("theme"), mine), "mode": themes.mode_id(d.get("mode")),
            "look": themes.look_id(d.get("theme"), mine=mine),   # (today's: Spooky Hoard is Fall Hoard outside October, #441)
            "shaped": themes.shaped(d.get("theme"), mine=mine),   # (its own shapes too: data-look, and which: data-shape)
            "shape": themes.shape(d.get("theme"), mine=mine),
            "theme_css": themes.css(d.get("theme"), d.get("mode"), mine=mine), "themes": themes.choices(mine=mine),
            "theme_groups": themes.groups(mine),   # (Settings' tabs of them: ui/ThemePicker.svelte)
            "my_themes": mine,   # (your own, imported: kept in a backup, and put back from one)
            "style": themes.style_id(d.get("style")),
            "language": i18n.setting(d.get("language"))}


def public_job(job: dict, hidden_names: list[str] | None = None) -> dict:
    """Job state safe for the browser: raw exception diagnostics stay inside the Hoard process, and while the hidden
    library is locked, hidden products' names are taken out of its messages and log."""
    out = {k: v for k, v in (job or {}).items() if k != "diagnostic"}
    if hidden_names:
        for k in ("message", "error", "job_label", "label"):
            if isinstance(out.get(k), str):
                out[k] = mask_names(out[k], hidden_names)
        if isinstance(out.get("log"), list):
            out["log"] = [mask_names(str(x), hidden_names) for x in out["log"]]
        if isinstance(out.get("transfer"), dict):
            out["transfer"] = {**out["transfer"], "file": mask_names(str(out["transfer"].get("file") or ""), hidden_names)}
        if isinstance(out.get("report"), dict):
            out["report"] = {k: [mask_names(str(x), hidden_names) for x in v] if isinstance(v, list) else v
                             for k, v in out["report"].items()}
    return out


def pic_for(key: str) -> str:
    """Which product a set's picture address is for (/setpic/<set>/<place>?p=...): a place in a list is another
    product's once one before it is taken out, so the address names the product too, and a picture kept by the
    browser for that place is never shown for the next one."""
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


def mask_names(text: str, names: list[str]) -> str:
    """text with each of these names (hidden products) replaced by "a hidden item"."""
    for name in names:
        if name and name in text:
            text = text.replace(name, "a hidden item")
    return text


UI_WINDOWS = ("tagPanel", "stores", "settingsPanel", "tasksWin")
UI_SORTS = ("name", "creator", "store", "added", "season", "size")   # the Library's and Downloads' Sort (size: Downloads only)


def ui_settings(cfg: dict) -> dict:
    """How you left the pages (kept in config.json, since the pages' own storage goes with the server's address, which
    is new each time Hoard starts): each window's place and size, the sidebar and its sections folded, the tile size,
    the sort, one for both pages, the sets you added to last, the gifts you've opened, and the notes on what's new
    you've seen."""
    ui = cfg.get("ui") if isinstance(cfg.get("ui"), dict) else {}
    out: dict = {"windows": {}, "sections": {}}
    for wid, place in (ui.get("windows") or {}).items() if isinstance(ui.get("windows"), dict) else ():
        if wid in UI_WINDOWS and isinstance(place, dict):
            out["windows"][wid] = {k: v for k, v in place.items() if k in ("x", "y", "w", "h")
                                   and isinstance(v, (int, float)) and not isinstance(v, bool) and -20000 <= v <= 20000}
    for name, open_ in list((ui.get("sections") or {}).items())[:30] if isinstance(ui.get("sections"), dict) else ():
        if isinstance(name, str) and len(name) <= 40 and isinstance(open_, bool):
            out["sections"][name] = open_
    # the sidebar folded; copies stacked (issue #111); the tour offered; the last PyInstaller build's note read (5.2.0b5);
    # Show product tags, in an open set (issue #469); Disk space's At a glance shown or hidden (issue #447);
    # whether to share anonymous counts asked, once (hoard/usage.py)
    for k in ("side_folded", "stack", "toured", "moving_seen", "set_tags", "space_glance", "counts_asked"):
        if isinstance(ui.get(k), bool):
            out[k] = ui[k]
    for k in ("tile_size", "dl_tile_size"):   # the Library's and the Downloads page's
        if isinstance(ui.get(k), int) and not isinstance(ui.get(k), bool) and 100 <= ui[k] <= 400:
            out[k] = ui[k]
    if ui.get("sort") in UI_SORTS:
        out["sort"] = ui["sort"]
    if ui.get("pj_layout") in ("list", "tiles"):   # Projects as a list or as tiles (issue #250)
        out["pj_layout"] = ui["pj_layout"]
    if isinstance(ui.get("recent_sets"), list):   # the sets you added to last, first in the right-click menu (issue #228)
        out["recent_sets"] = [s for s in ui["recent_sets"] if isinstance(s, str) and re.fullmatch(r"[0-9A-Za-z]{1,16}", s)][:10]
    if isinstance(ui.get("spots_seen"), list):   # the "new here" notes you've seen (issue #244), by their names
        out["spots_seen"] = [k for k in ui["spots_seen"] if isinstance(k, str) and re.fullmatch(r"[a-z0-9-]{1,40}", k)][:100]
    if isinstance(ui.get("features"), dict):   # the parts turned off in Settings, Features (issue #422)
        off = {k: False for k, on in ui["features"].items() if k in FEATURES and on is False}
        if off:
            out["features"] = off
    if isinstance(ui.get("unwrapped"), list):   # the gifts you've opened (issue #263): their keys, never their names
        out["unwrapped"] = [k for k in ui["unwrapped"] if isinstance(k, str) and re.fullmatch(r"[a-z]{2,12}:[\w.:-]{1,120}", k)][-MAX_UNWRAPPED:]
    return out


def open_target(cfg: dict, rel: str) -> Path | None:
    """What Open folder or Show in folder means: a path inside the downloads folder, inside another library folder
    ("@1/Booth/...", hoard/libraries.py), or inside a Local item listed where it is (issue #80), named by its place in
    the catalog ("Local/_linked/<key>/...")."""
    rel = rel.replace("\\", "/")
    if rel.startswith("@"):
        found = libraries.resolve(cfg, rel)
        if found and not found[1].strip("/"):   # "@1/": the library folder itself
            return found[0] if libraries.available(found[0]) else None
        rest = contained_rel(found[0], found[1]) if found else None   # plain, and inside that library folder
        return safe_join(found[0], rest) if rest else None
    root = root_dir(cfg)
    parts = rel.split("/")
    if len(parts) >= 3 and parts[0] == "Local" and parts[1] == "_linked":
        from . import local
        found = local.by_folder(root, "/".join(parts[:3]))
        if not found or not found[1].get("location"):
            return None
        from . import reach
        if reach.is_away(found[1]["location"]):   # (its drive isn't connected now: asking it would wait on the drive)
            return None
        from .downloader import record_folder
        try:
            folder = record_folder(local.local_dir(root), found[1])
        except UnsafePath:
            return None
        return safe_join(folder, "/".join(parts[3:])) if len(parts) > 3 else folder
    return safe_join(root, rel)


def integrity_view(cfg: dict) -> dict:
    """The last check of the downloads (issue #83), for the Downloads page: when, and how many files were fine,
    changed or missing. Counts only: which files is in the check's log in Tasks, where hidden names are masked."""
    last = last_integrity()
    view = {"every_hours": routine_hours(cfg), "checked": None}   # (checked by the routine check: issue #113)
    if last:
        view.update(checked=last["checked"], files=last["files"], fine=last["fine"], changed=len(last["changed"]),
                    missing=len(last["missing"]), data_changed=len(last["data_changed"]), complete=last["complete"],
                    summary=integrity_summary(last), listed=len(last["problems"]))   # (to deal with: issue #231)
    return view


def digest_waiting() -> int:
    """How many pieces of news wait for the daily digest (issue #457), for Settings: 0 when that can't be read."""
    from . import digest
    try:
        return digest.waiting()
    except Exception:  # noqa: BLE001 - a count Settings shows, never a reason it doesn't open
        return 0


def public_settings(cfg: dict) -> dict:
    """The settings the page can show and change, with the downloads folder spelled out."""
    return {
        "root": str(root_dir(cfg)), "default_root": str(default_downloads()), "libraries": libraries.view(cfg),
        "browser_channel": cfg.get("browser_channel", ""), "browser_path": str(cfg.get("browser_path") or ""),
        "offline_images": bool(cfg.get("offline_images", True)),
        "store_tags": bool(cfg.get("store_tags", True)), "file_rules": file_rules(cfg), "ask_files": bool(cfg.get("ask_files", True)),
        "request_delay": cfg.get("request_delay", 1.0), "payhip_shops": payhip_shops(cfg),
        "check_for_updates": bool(cfg.get("check_for_updates")),
        "beta_updates": bool(cfg.get("beta_updates")),
        "share_counts": usage.on(cfg), "counts_sent_by_build": usage.official(),   # (hoard/usage.py)
        "close_to_taskbar": bool(cfg.get("close_to_taskbar", True)),
        "notify_found": cfg.get("notify_found", True) is not False,
        # issue #457: what this device shows as the system's own notifications, and whether they all say counts alone
        "device_events": [e for e in alerts.EVENTS if e in alerts.device_chosen(cfg)], "notify_counts_only": alerts.counts_only(cfg),
        # and when each place has the news (right away, in the daily digest, or not), the digest's time, how much news
        # is waiting for it, and which of a wishlist's price drops are news
        "notify_delivery": {place: alerts.delivery(cfg, place)
                            for place in [alerts.DEVICE] + [a["id"] for a in alerts.described(cfg)]},
        "notify_digest_at": alerts.digest_at(cfg), "digest_waiting": digest_waiting(),
        "price_rule": alerts.price_rule(cfg)[0], "price_min_pct": alerts.price_rule(cfg)[1],
        # notifications through Apprise (issue #230): how many addresses are kept (never the addresses), and what's sent
        "apprise": {"available": alerts.available(), "kept": alerts.kept(cfg), "addresses": alerts.described(cfg),
                    "events": sorted(alerts.chosen(cfg))},
        "routine_hours": routine_hours(cfg),
        "new_days": cfg.get("new_days") if cfg.get("new_days") in NEW_DAYS and not isinstance(cfg.get("new_days"), bool) else 7,
        "download_retries": download_retries(cfg),
        "keep_previous": keep_previous(cfg),
        "local_copy": cfg.get("local_copy", True) is not False,
        "local_sync": str(cfg.get("local_sync") or ""),   # (issue #388)
        "display": display_settings(cfg),
        # the browser each choice would really start on this computer (a chosen one that isn't installed is stood in
        # for by Hoard's own), so Settings can say so rather than leave it to a surprise at sign-in (issue #20)
        "browsers": {choice: use_channel({**cfg, "browser_channel": choice}) for choice in BROWSER_CHOICES},
        "browser_name": browser_name("custom", cfg) if custom_program(cfg.get("browser_path")) else "",
        "stores": {s: {"enabled": bool(cfg[s].get("enabled", True)), "retired": RETIRED.get(s, ""),
                       **({"include_gifts": bool(cfg[s].get("include_gifts", True)),
                           "include_free": bool(cfg[s].get("include_free", True))} if s == "booth" else {}),
                       **({"include_archived": bool(cfg[s].get("include_archived", True))} if s == "gumroad" else {}),
                       **({"skip_game_builds": bool(cfg[s].get("skip_game_builds", True))} if s == "itch" else {})}
                   for s in STORES},
    }


KEEP_PREVIOUS = (0, 1, 2, 3, 5)


def keep_previous(cfg: dict) -> int:
    """How many previous versions of a replaced file to keep (Settings, Previous versions)."""
    n = cfg.get("keep_previous", 1)
    return n if n in KEEP_PREVIOUS and not isinstance(n, bool) else 1


def apply_settings(cfg: dict, body: dict) -> dict:
    """Check changed settings from the page and return them as a config change. Raises ValueError when invalid."""
    change: dict = {}
    if "root" in body:
        value = str(body["root"] or "").strip()
        if value:
            folder = Path(value).expanduser()
            if not folder.is_absolute():
                raise ValueError("Choose the downloads folder as a full path, such as D:\\VRChat\\Hoard.")
            if folder.exists() and not folder.is_dir():
                raise ValueError("That's a file, not a folder.")
        change["root"] = value
    if "browser_channel" in body:
        if body["browser_channel"] not in BROWSER_CHOICES:
            raise ValueError("Unknown browser.")
        change["browser_channel"] = body["browser_channel"]
    if "browser_path" in body:   # another Chromium browser, by its program (Settings' Another Chromium browser...)
        value = str(body["browser_path"] or "").strip().strip('"')
        if value and len(value) > 1000:
            raise ValueError("That path is too long.")
        if value and not_chromium(value):
            raise ValueError("The browser for store sign-ins has to be built on Chromium (Edge, Chrome, Brave, "
                             "Vivaldi, Opera, Arc...), not Firefox or Safari.")
        if value and not custom_program(value):
            raise ValueError("That isn't a browser program on this computer. Choose the program itself (its .exe, "
                             "or a Mac's .app).")
        change["browser_path"] = value
    if "offline_images" in body:
        change["offline_images"] = bool(body["offline_images"])
    if "store_tags" in body:
        change["store_tags"] = bool(body["store_tags"])
    if "ask_files" in body:   # ask which of a product's files to download, before downloading it (issue #225)
        change["ask_files"] = bool(body["ask_files"])
    if "file_rules" in body:   # files to leave out of every download (issue #225), checked as downloads read them
        change["file_rules"] = file_rules({"file_rules": body["file_rules"]})
    if "check_for_updates" in body:
        change["check_for_updates"] = bool(body["check_for_updates"])
    if "beta_updates" in body:
        change["beta_updates"] = bool(body["beta_updates"])
    if "share_counts" in body:   # anonymous counts (hoard/usage.py): only ever turned on by you, in Settings
        change["share_counts"] = body["share_counts"] is True
    if "close_to_taskbar" in body:
        change["close_to_taskbar"] = bool(body["close_to_taskbar"])
    if "notify_found" in body:
        change["notify_found"] = bool(body["notify_found"])
    if "device_events" in body:   # issue #457: what this device shows (notify_found kept as it says, for older versions)
        events = body["device_events"] if isinstance(body["device_events"], list) else []
        change["device_events"] = [e for e in alerts.EVENTS if e in events]
        change["notify_found"] = bool({"new", "updates"} & set(change["device_events"]))
    if "notify_counts_only" in body:
        change["notify_counts_only"] = body["notify_counts_only"] is True
    if "notify_delivery" in body:   # issue #457: this device's, and each address's (by its id: never the address)
        change["notify_delivery"] = alerts.clean_delivery(body["notify_delivery"],
                                                          [alerts.DEVICE] + [a["id"] for a in alerts.described(cfg)])
    if "notify_digest_at" in body:
        if not isinstance(body["notify_digest_at"], str) or not alerts.DIGEST_AT.fullmatch(body["notify_digest_at"]):
            raise ValueError("Choose a time for the digest, such as 09:00.")
        change["notify_digest_at"] = body["notify_digest_at"]
    if "price_rule" in body:
        if body["price_rule"] not in alerts.PRICE_RULES:
            raise ValueError("Choose which price drops you hear about: every drop, drops of a certain percentage, or a target price reached.")
        change["price_rule"] = body["price_rule"]
    if "price_min_pct" in body:
        pct = body["price_min_pct"]
        if isinstance(pct, bool) or not isinstance(pct, int) or not alerts.MIN_PCT[0] <= pct <= alerts.MIN_PCT[1]:
            raise ValueError("Choose a percentage from 1% to 90%.")   # (alerts.MIN_PCT, said as it's translated)
        change["price_min_pct"] = pct
    if "apprise_events" in body:   # issue #230: what's sent through Apprise (the addresses go to /api/apprise)
        events = body["apprise_events"] if isinstance(body["apprise_events"], list) else []
        change["apprise_events"] = [e for e in alerts.EVENTS if e in events]
    if "routine_hours" in body:   # issue #113
        if body["routine_hours"] not in ROUTINE_CHOICES or isinstance(body["routine_hours"], bool):
            raise ValueError("Choose how often to run the routine check from the list.")
        change["routine_hours"] = body["routine_hours"]
    if "download_retries" in body:
        if body["download_retries"] not in (0, 1, 2, 3) or isinstance(body["download_retries"], bool):
            raise ValueError("Choose how many times to try a failed download again from the list.")
        change["download_retries"] = body["download_retries"]
    if "keep_previous" in body:   # previous versions (hoard/previous.py)
        if body["keep_previous"] not in KEEP_PREVIOUS or isinstance(body["keep_previous"], bool):
            raise ValueError("Choose how many previous versions to keep from the list.")
        change["keep_previous"] = body["keep_previous"]
    if "new_days" in body:
        if body["new_days"] not in NEW_DAYS or isinstance(body["new_days"], bool):
            raise ValueError("Choose how long things are marked New from the list.")
        change["new_days"] = body["new_days"]
    if "ui" in body:   # checked the same way as it's read back (ui_settings), and only what's valid is kept
        change["ui"] = ui_settings({"ui": body["ui"]})
        change["ui"] = {k: v for k, v in change["ui"].items() if v != {}}
        given = body["ui"].get("features") if isinstance(body["ui"], dict) else None
        if isinstance(given, dict):   # (a part turned on again, too: it's kept as on, over the off it was)
            flips = {k: v for k, v in given.items() if k in FEATURES and isinstance(v, bool)}
            change["ui"].pop("features", None)
            if flips:
                change["ui"]["features"] = flips
    if "display" in body:
        given = body["display"] if isinstance(body["display"], dict) else {}
        display = {}
        if "text_size" in given:
            if given["text_size"] not in TEXT_SIZES or isinstance(given["text_size"], bool):
                raise ValueError("Choose a text size from the list.")
            display["text_size"] = given["text_size"]
        display.update({k: bool(given[k]) for k in ("pause_animations", "reduce_motion", "glow", "spacing", "card_outlines",
                                                    "seasonal", "blur_adult") if k in given})
        if "font" in given:
            if given["font"] not in FONTS:
                raise ValueError("Choose a font from the list.")
            display["font"] = given["font"]
        if "colours" in given:
            if given["colours"] not in COLOUR_SCHEMES:
                raise ValueError("Choose store colours from the list.")
            display["colours"] = given["colours"]
        if "my_themes" in given:   # (a backup's, put back: each checked as an imported one is, and kept with yours)
            if not isinstance(given["my_themes"], dict) or len(themes.mine(given["my_themes"])) != len(given["my_themes"]):
                raise ValueError("One of your own themes isn't a theme Hoard can use.")
            kept = themes.mine(((cfg.get("display") or {}) if isinstance(cfg.get("display"), dict) else {}).get("my_themes"))
            if len({**kept, **given["my_themes"]}) > themes.MAX_MINE:
                raise ValueError(f"Hoard keeps up to {themes.MAX_MINE} of your own themes. Remove some first.")
            display["my_themes"] = themes.mine(given["my_themes"])
        if "theme" in given:
            had = ((cfg.get("display") or {}) if isinstance(cfg.get("display"), dict) else {}).get("my_themes")
            mine = {**themes.mine(had), **display.get("my_themes", {})}
            if given["theme"] not in themes.THEMES and given["theme"] not in mine:
                raise ValueError("Choose a theme from the list.")
            display["theme"] = given["theme"]
        if "language" in given:
            if given["language"] not in i18n.SETTINGS:
                raise ValueError("Choose a language from the list.")
            display["language"] = given["language"]
        if "mode" in given:
            if given["mode"] not in themes.MODES:
                raise ValueError("Choose Match my computer, Light or Dark.")
            display["mode"] = given["mode"]
        if "style" in given:
            if given["style"] not in themes.STYLES:
                raise ValueError("Choose Standard, Treasure or Workbench.")
            display["style"] = given["style"]
        if "custom_colours" in given:
            colours = custom_colours(given["custom_colours"])
            if not isinstance(given["custom_colours"], dict) or len(colours) != len(given["custom_colours"]):
                raise ValueError("Each store's colour needs to be a colour such as #FF6259.")
            display["custom_colours"] = colours
        change["display"] = display
    if "request_delay" in body:
        try:
            delay = float(body["request_delay"])
        except (TypeError, ValueError):
            raise ValueError("The delay between page loads must be a number of seconds.") from None
        if not 0.3 <= delay <= 10:
            raise ValueError("Keep the delay between page loads between 0.3 and 10 seconds.")
        change["request_delay"] = delay
    if "payhip_shops" in body:
        given = body["payhip_shops"] if isinstance(body["payhip_shops"], list) else []
        shops, bad = [], []
        for value in given[:200]:
            if str(value or "").strip():
                shop = clean_payhip_shop(value)
                (shops.append(shop) if shop else bad.append(str(value)[:80]))
        if bad:
            raise ValueError("These aren't Payhip shop addresses: " + ", ".join(bad) +
                             ". Use the shop's own address, such as myshop.store or payhip.com/MyShop.")
        change.setdefault("payhip", {})["shops"] = list(dict.fromkeys(shops))
    given_stores = body.get("stores") or {}
    if not isinstance(given_stores, dict):
        raise ValueError("Unknown store.")
    for store, opts in given_stores.items():
        if store not in STORES or not isinstance(opts, dict):
            raise ValueError("Unknown store.")
        allowed = {"enabled"} | ({"include_gifts", "include_free"} if store == "booth" else set()) | \
                  ({"include_archived"} if store == "gumroad" else set()) | ({"skip_game_builds"} if store == "itch" else set())
        change.setdefault(store, {}).update({k: bool(v) for k, v in opts.items() if k in allowed})
    return change


MAX_SERVED_IMAGE = 30 * 1024 * 1024
# The type each image in the downloads folder is served as: from this fixed list, never worked out from the request
SERVED_IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp",
                      ".gif": "image/gif", ".avif": "image/avif"}   # (AVIF: a store's picture can be one, issue #406)
MAX_CONNECTIONS = 64      # at once; more are closed straight away, so held-open connections can't pile up


# Projects' requests, as Projects' log names one it couldn't do (hoard/vpm/logbook.py); those not here (a name checked
# as it's typed, a product's contents, the log itself) aren't logged
VPM_ACTIONS = {"/api/vpm": "Reading your projects", "/api/vpm/project": "Reading a project", "/api/vpm/about": "Reading a project",
               "/api/vpm/packages": "Reading the packages", "/api/vpm/versions": "Reading a package's versions",
               "/api/vpm/preview": "Working out the changes", "/api/vpm/apply": "Changing packages",
               "/api/vpm/create": "New project", "/api/vpm/preload": "Putting products in", "/api/vpm/backup": "Back up",
               "/api/vpm/refresh": "Refreshing the repositories", "/api/vpm/open": "Open in Unity",
               "/api/vpm/open-folder": "Open folder", "/api/vpm/add-project": "Add a project",
               "/api/vpm/unity-6": "Move a project to Unity 6", "/api/vpm/remove-project": "Take off the list", "/api/vpm/delete-project": "Delete from this computer",
               "/api/vpm/favorite": "Favourite", "/api/vpm/picture": "A project's picture", "/api/vpm/organize": "Folders and tags", "/api/vpm/rename": "Rename a project",
               "/api/vpm/git": "Source control", "/api/vpm/git/plan": "Set up Git", "/api/vpm/git/init": "Set up Git",
               "/api/vpm/git/ignore": "Git's ignore rules", "/api/vpm/git/stage": "Stage", "/api/vpm/git/unstage": "Unstage",
               "/api/vpm/git/commit": "Commit", "/api/vpm/git/identity": "Who commits", "/api/vpm/git/diff": "A file's changes",
               "/api/vpm/git/history": "History", "/api/vpm/git/files": "A commit's files", "/api/vpm/git/remote": "Remotes",
               "/api/vpm/git/branch": "Branches", "/api/vpm/git/abort": "Abort the merge", "/api/vpm/git/open-app": "Open in your Git app",
               "/api/vpm/git/app": "Your Git app", "/api/vpm/git/trust": "Trust its Git settings", "/api/vpm/git/sync": "Fetch, pull or push", "/api/vpm/git/clone": "A project from a Git address", "/api/vpm/repos/add": "Add a repository",
               "/api/vpm/repos/remove": "Remove a repository", "/api/vpm/settings": "Unity and folders",
               "/api/vpm/presets": "Presets", "/api/vpm/backups": "Backups", "/api/vpm/backups/settings": "Backups",
               "/api/vpm/backups/show": "Backups", "/api/vpm/backups/delete": "Delete backups",
               "/api/vpm/backups/move": "Move backups"}


class AppServer(TLSServerMixin, ThreadingHTTPServer):
    """Holds everything the pages work with: settings, your library, the downloads index and the job runner."""
    daemon_threads = True
    request_queue_size = 32

    def process_request(self, request, client_address):
        """Serve each connection on its own thread, but never more than MAX_CONNECTIONS at once."""
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        """Serve the connection, then give its slot back."""
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._slots.release()

    def __init__(self, addr, cfg: dict, lan: bool, config_path: Path | None = None):
        """Start listening, with a new access key: every request for data, images or an action needs it."""
        super().__init__(addr, Handler)
        self._slots = threading.BoundedSemaphore(MAX_CONNECTIONS)
        self._background_stop = threading.Event()
        from .scheduler import Scheduler
        self.scheduler = Scheduler()
        self.unlocks: dict[str, float] = {}   # hidden-library unlock tokens, in memory only: a restart locks it
        self.unlocks_lock = threading.Lock()   # (requests are answered on threads of their own)
        # The desktop app (app.py) fills these in: bring its window to the front, quit, and the token a second
        # copy of Hoard proves itself with. last_seen: when a page last asked for anything.
        self.show_window = None
        self.can_notify = False   # Hoard's app (window or browser) tells you what the routine check found (hoard/notify.py)
        self.accept_language = None   # the language the window last asked a page in: Match my computer's, for a notification
        self.hide_window = None   # the window only: minimized to the taskbar, and Hoard carries on
        self.pick_path = None     # Hoard's own window: the system's folder or file picker (kind, start) -> path or None
        self.picking = threading.Lock()   # a system picker is open (see /api/pick)
        from .linkdrop import Drops
        self.window_drops = Drops()   # where what was dropped on the window's page is, as the window says (linkdrop)
        # one change to the settings file at a time (the always-skip list's read and change too, issue #107);
        # re-entrant, as that change saves the settings while holding it
        self.cfg_lock = threading.RLock()
        self.quit_app = None
        self.show_token = None
        self._link, self._link_lock = None, threading.Lock()   # a hoard:// link for the page, once (ask_open)
        self._set_pictures_kept, self._set_pictures_lock = False, threading.Lock()   # (keep_set_pictures_once: #471)
        self.explorer_exe = None   # (issue #410) the program Explorer's right-click menu runs: the shell's, from its hello
        self.explorer_state = {"icon": False, "menu": False}   # what's in File Explorer, or Finder or Linux's file
        #   managers (#411): explorer.apply
        self._explorer_lock = threading.Lock()   # (one change to it at a time: as Hoard starts, and from Settings)
        self.last_seen = time.time()
        self.cfg, self.lan, self.config_path = cfg, lan, config_path
        self.key = secrets.token_urlsafe(32)   # new on every start, in memory only
        self.url = f"http://127.0.0.1:{self.server_port}/"   # serve() makes it https when there's a certificate
        self._entries: dict[str, float] = {}   # one-time links: token -> until when it can be used
        self._entries_lock = threading.Lock()
        self.lib = Library(LIBRARY_FILE)
        forget_deleted_signins(cfg, self.lib)   # a sign-in folder deleted while Hoard was closed (issue #31)
        self.jobs = Jobs(cfg, self.lib, on_download_done=self.forget_index, scheduler=self.scheduler)
        self.project_jobs = Jobs(cfg, self.lib, lane=PROJECTS, scheduler=self.scheduler)
        # issue #403: the small tasks that don't get in the way of what the main lane runs, beside it
        self.side_jobs = Jobs(cfg, self.lib, on_download_done=self.forget_index, lane=SIDE, scheduler=self.scheduler)
        # reading a store, or signing in to it, beside a download from another one
        self.store_jobs = Jobs(cfg, self.lib, on_download_done=self.forget_index, lane=STORE, scheduler=self.scheduler)
        self.jobs.sides = [self.side_jobs, self.store_jobs]
        beside = (self.jobs, *self.jobs.sides)
        for lane in beside:
            lane.peers = [other for other in beside if other is not lane]
            lane.gate = self.jobs.gate
            lane.listed = self.jobs.listed   # (a product's files, read in any lane, are one list)
        # The downloads index: rebuilt outside the lock, one rebuild at a time (review finding P-07). _wanted counts
        # "the downloads changed"; _built_for is the count the current index was built for.
        self._index, self._index_lock = None, threading.Lock()
        self._wanted, self._built_for, self._rebuild = 0, -1, None
        # what each product's folder had when it was last looked at, and the ones to look at again (None: every one)
        self._looks, self._changed = {}, None
        self._numbers = {}   # (the number each download goes by: build_index)
        self._names = 0      # (storage.names_changed, as it was when the records were last read)
        self._catalog_asked = -60.0   # (when catalog.json was last asked to be written again: catalog_soon)
        self.updates = updater.Updates(cfg)
        self.updates.scheduler = self.scheduler
        # news, sent through Apprise as you chose (issue #230): counts, never a product's name
        self.jobs.on_news = self.project_jobs.on_news = self.side_jobs.on_news = self.store_jobs.on_news = self._news
        self.updates.on_available = self._new_version
        self.schedule = Schedule(cfg, self.jobs)
        previous.set_keep(keep_previous(cfg))
        # What it needs (hoard/needs.py): every downloaded package read once, in the background (started by serve())
        self.needs_index = needs.NeedsIndex()
        self.needs_reader = needs.NeedsReader(self.needs_index, lambda: self.index(stale_ok=True).get("assets", []),
                                              lambda: self.task_running())
        self.needs_reader.on_read = lambda: rebuild_catalog_quietly(self)
        self._needs = (None, None, None)   # (the index and the read packages' time it was worked out from, {product id: ...})
        self.jobs.find_choices = lambda: {k: len(v) for k, v in self.download_choices(False).items() if k in ("new", "updates")}
        self._by_key = (None, {})       # (asset_by_key's map, and the index it was made from)
        self.vpm = vpm_api.Service()   # Projects (hoard/vpm): the repositories, loaded once
        self.project_jobs.project_runner = lambda what: self.vpm.run(what, self.asset_by_key)

    def lane(self, name) -> Jobs:
        """The jobs of a lane: Projects' (PROJECTS), the side lane's (SIDE), the store lane's (STORE), else the main one."""
        return {PROJECTS: self.project_jobs, SIDE: self.side_jobs, STORE: self.store_jobs}.get(name, self.jobs)

    def lane_of(self, job_id: str) -> Jobs:
        """The lane a task's id is from: Projects' start with p, the side lane's with s, the store lane's with t."""
        return self.lane({"p": PROJECTS, "s": SIDE, "t": STORE}.get(job_id[:1]))

    def lanes(self) -> tuple[Jobs, ...]:
        """Every lane's jobs: the main one's, Projects', the side lane's and the store lane's."""
        return self.jobs, self.project_jobs, self.side_jobs, self.store_jobs

    def own_lanes(self) -> tuple[Jobs, ...]:
        """Every lane but Projects': the main one, and the two beside it."""
        return self.jobs, self.side_jobs, self.store_jobs

    def task_running(self, waiting: bool = False) -> bool:
        """Whether a task of the main lane or a lane beside it (issue #403) is running (or, with waiting, waiting its
        turn): what a change that a task would trip over waits for. Projects' lane isn't counted, as before."""
        return any(j.state.get("running") or (waiting and j.state.get("queue")) for j in self.own_lanes())

    def in_use(self, uses: frozenset) -> bool:
        """Whether a running task of the main lane or one beside it uses any of these (jobs.claims), as a change to them
        would trip it up (issue #403: the rest can change while it runs). The catalog being written, which holds the main
        lane's runner without a task, isn't one."""
        return any(j.state.get("running") and clash(uses, claims(j._spec)) for j in self.own_lanes())

    def stores_in_use(self) -> list[str]:
        """The stores a running task reads or signs in to: the rest can be read, or signed in to, beside it."""
        return [s for s in STORES if self.in_use(frozenset({f"store:{s}"}))]

    def working(self) -> bool:
        """Is a task running, or waiting its turn, in either lane? (Closing Hoard asks first.)"""
        return any(jobs.state.get("running") or jobs.state.get("queue") for jobs in self.lanes())

    def tasks(self) -> dict:
        """The Tasks tab, every lane: what's running in each, what's waiting, and what finished, newest first."""
        main, pj, side, store = (lane.tasks() for lane in self.lanes())
        history = sorted(main["history"] + pj["history"] + side["history"] + store["history"],
                         key=lambda h: h.get("ended") or "", reverse=True)
        return {"current": main["current"], "project": pj["current"], "side": side["current"], "store": store["current"],
                "queue": main["queue"] + side["queue"] + store["queue"] + pj["queue"], "history": history,
                "background": self.scheduler.snapshot()}

    def asset_by_key(self, key) -> dict | None:
        """A downloaded product, by its tag key (Projects: your library in a project). The keys are looked up in a
        map made once for each index, not by going through every download for each product."""
        if not isinstance(key, str):
            return None
        index = self.index(stale_ok=True)
        made_for, by_key = self._by_key
        if made_for is not index:
            by_key = {}
            for a in index.get("assets", []):
                by_key.setdefault(a.get("tag_key"), a)   # (the first, as before)
            self._by_key = (index, by_key)
        return by_key.get(key)

    def start_schedule(self) -> threading.Event:
        """Automatic syncs, while this server runs (the desktop app starts it). Set the returned event to stop."""
        self.schedule.register(self.scheduler, self._background_stop)
        from .vpm import autoupdate
        from .scheduler import PACKAGES
        self.scheduler.add("project-auto-updates", "Keep projects up to date", lambda context: autoupdate.tick(self),
                           delay=60, every=60, priority=PACKAGES)
        from . import capability_policy   # (official builds: its signed policy, fetched again every REFRESH)
        if capability_policy.enforced():
            self.scheduler.add("capability-policy", "Check which store tasks Hoard may do",
                               lambda context: capability_policy.refresh(), delay=capability_policy.REFRESH,
                               every=capability_policy.REFRESH)
        from . import usage   # anonymous counts, once a day, only if you turned them on (looked at each hour)
        self.scheduler.add("share-counts", "Share anonymous counts", lambda context: usage.tick(self),
                           delay=120, every=usage.EVERY, priority=PACKAGES, visible=False)
        from . import localsync   # (issue #388: the Local sync folder, as Hoard starts and every few minutes)
        self.scheduler.add("local-sync", "Look at the Local sync folder", lambda context: localsync.tick(self),
                           delay=20, every=localsync.EVERY, priority=PACKAGES)
        from . import linkdrop   # Local's folders listed where they are, read again by themselves
        self.scheduler.add("local-linked", "Read Local's linked folders again", lambda context: linkdrop.tick(self),
                           delay=90, every=linkdrop.EVERY, priority=PACKAGES)
        # issue #457: the daily digest, looked at each minute (sent when its time has come, or soon after Hoard opens)
        self.scheduler.add("notify-digest", "The daily digest", lambda context: self.send_digest(),
                           delay=30, every=60, priority=PACKAGES, visible=False)
        return self._background_stop

    def start_worker(self, name: str, target, *args) -> None:
        """Submit maintenance through the server's single worker owner."""
        self.scheduler.call(name, lambda: target(*args), priority=20, foreground=False, visible=True)

    def catalog_soon(self) -> None:
        """Your sets changed: catalog.json is written again in the background, for Hoard for Unity's Import set, once
        for all the changes made before it starts. Only the catalog: what's beside each product hasn't changed."""
        now = time.monotonic()
        with self._entries_lock:
            if now - self._catalog_asked < 10:   # (one's waiting to start already, or it was stopped in Tasks)
                return
            self._catalog_asked = now
        self.start_worker("Updating Unity catalog", self._write_catalog)

    def _write_catalog(self) -> None:
        """catalog_soon's write, once its turn comes."""
        self._catalog_asked = -60.0   # (a change made from now on asks for another)
        if not rebuild_catalog_quietly(self, beside=False):
            # (something has the lane: again in a moment, or in a while for a task that uses the downloads. A download
            # writes the catalog as it ends, but a check of them doesn't, and what changed would never have reached Unity)
            self.scheduler.call("Updating Unity catalog", self._write_catalog, priority=20, delay=30 if self.in_use(DISK) else 5,
                                foreground=False, visible=True)

    def keep_set_pictures(self, ids=None) -> None:
        """Issue #471: the pictures of these sets' and wishlists' products (every one's, without ids) fetched and kept
        for offline use, in the background (sets.cache_pictures), while Save images for offline use is on. It stops
        with this server: once it's closed, no more are fetched (the rest are left for the next run)."""
        if self.cfg.get("offline_images", True):
            self.start_worker("Saving the pictures of sets and wishlists for offline use", sets.cache_pictures, ids,
                              lambda line: None, self._background_stop.is_set)   # (no progress said: it says its own)

    def keep_set_pictures_once(self) -> None:
        """Every list's pictures kept, once a run, when the Sets tab is first read: those of lists from before, and any
        that couldn't be had last time (only those not kept already are fetched)."""
        with self._set_pictures_lock:
            if self._set_pictures_kept:
                return
            self._set_pictures_kept = True
        self.keep_set_pictures()

    def start_beside(self, name: str, target, *args) -> None:
        """Something you asked for that runs beside your tasks at once, rather than as maintenance, which waits for
        them to end (issue #403: a set's prices, read from public pages, while a download runs). Shown in Tasks."""
        from .scheduler import ROUTINE
        self.scheduler.call(name, lambda: target(*args), priority=ROUTINE, foreground=True, visible=True)

    def server_close(self) -> None:
        """Wake and join readers before releasing this server's data and listening socket."""
        self._background_stop.set()
        self.needs_reader.wake.set()
        self.scheduler.close()
        super().server_close()

    def can_update(self) -> bool:
        """Can Hoard install an update itself? The Tauri and Nuitka build, whose window installs it once Hoard has quit
        (not the Flatpak)."""
        return self.quit_app is not None and updater.can_update_itself()

    def handle_error(self, request, client_address):
        """A page that closes mid-reply (a closed window, a cancelled image) isn't a problem; anything else is shown."""
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            return
        super().handle_error(request, client_address)

    def ask_open(self, url) -> None:
        """A hoard:// link (issue #396), from a second start of Hoard or the shell: Hoard comes to the front, and its
        page is given what the link asks for (hoard/links.py checks it), or why it can't be opened. Only the latest
        is kept, in memory, until the page takes it (take_open), and it's never written down."""
        from . import links
        try:
            asked = links.parse(url)
        except links.Refused as e:
            asked = {"do": "error", "error": str(e)}
        except Exception as e:   # (never one that stops Hoard: it's only a link someone else made)
            print(f"A hoard:// link couldn't be read: {type(e).__name__}", flush=True)
            asked = {"do": "error", "error": "That Hoard link couldn't be opened."}
        if asked["do"] != "show":
            with self._link_lock:
                self._link = asked
        if self.show_window:
            try:
                self.show_window()
            except Exception:   # (a window that's gone: the page still takes it when it's back)
                pass

    def apply_explorer(self, was: str | None = None) -> dict:
        """Issue #410: make File Explorer (or Finder, or Linux's file managers: #411) show what Settings says (the sync
        folder's icon, Hoard in its right-click menu), taking the icon off the folder that was the sync folder (was).
        Never stops what asked for it."""
        from . import explorer
        with self._explorer_lock:
            try:
                self.explorer_state = explorer.apply(self.cfg, self.explorer_exe, was)
            except Exception as e:   # (the system refused: Hoard carries on without them)
                print(f"The file manager's icon and menu couldn't be set: {type(e).__name__}: {e}", flush=True)
                self.explorer_state = {"icon": False, "menu": False}
            return self.explorer_state

    def explorer_do(self, actions: list) -> None:
        """Issue #410: what File Explorer's right-click menu asked for (explorer.actions has checked it: from the shell's
        hello, or a second start over /api/show), done in the background, since copying a file takes a while. Then
        Hoard comes to the front at Local, and its page says what was done (take_open gives it, as a link's is)."""
        from . import explorer
        if not actions:
            return

        def run():
            """Each request in turn, then what they did for the page."""
            said = []
            for action in actions:
                try:
                    one = explorer.do(self, action)
                except Exception as e:   # (a file that couldn't be copied, say: said, and the rest carry on)
                    print(f"Hoard in File Explorer: {action['do']} failed: {type(e).__name__}: {e}", flush=True)
                    one = {"said": "failed", "name": Path(action.get("path") or "").name}
                if one:
                    said.append(one)
            with self._link_lock:   # (Explorer starts Hoard once for each file chosen: what they did adds up)
                if isinstance(self._link, dict) and self._link.get("do") == "local":
                    said = self._link["said"] + said
                self._link = {"do": "local", "said": said[-100:]}
            if self.show_window:
                try:
                    self.show_window()
                except Exception:   # (a window that's gone: the page still takes it when it's back)
                    pass
        threading.Thread(target=run, daemon=True, name="explorer").start()

    def link_waiting(self) -> bool:
        """Whether there's a link for the page to take (/api/status says so; only /api/link gives it)."""
        return self._link is not None

    def take_open(self) -> dict | None:
        """The link the page is to open (ask_open), once: it's gone as soon as it's given."""
        with self._link_lock:
            asked, self._link = self._link, None
        return asked

    def entry_url(self) -> str:
        """A one-time link to Hoard's page, for opening its window or a browser. The page trades the token in it for
        the access key, so the key itself never appears where other programs can see it (a browser's command
        line, which other accounts can read on some systems). Usable once, within ENTRY_SECONDS."""
        token = secrets.token_urlsafe(32)
        now = time.time()
        with self._entries_lock:
            self._entries = {t: until for t, until in self._entries.items() if until > now}
            self._entries[token] = now + ENTRY_SECONDS
        return f"{self.url}#enter={token}"

    def use_entry(self, token) -> bool:
        """Is token a one-time link that hasn't been used or run out? Using it ends it."""
        if not isinstance(token, str) or not token:
            return False
        with self._entries_lock:
            until = self._entries.pop(token, None)
        return until is not None and until > time.time()

    def forget_index(self, only=None) -> None:
        """The downloads changed: rebuild the index next time it's asked for. Never waits for a rebuild in progress.
        only: the products whose files changed (their folders, as catalog.json names them), when it's known: just
        those are looked at on disk, the rest being as they were; an empty one is a change to the records alone."""
        with self._index_lock:
            self._wanted += 1
            if only is None or self._changed is None:
                self._changed = None
            else:
                self._changed |= set(only)
        if only is None or only:
            self.needs_reader.poke()   # (it waits for the job to finish before reading anything new)

    def folders_of(self, which) -> set[str]:
        """The folders (as catalog.json names them) of the downloads which(product) says yes to, as last listed."""
        return {a["catalog_folder"] for a in self.index(stale_ok=True)["assets"] if a.get("catalog_folder") and which(a)}

    def files_with_code(self, a: dict) -> list[dict]:
        """A download's files, each package (.unitypackage or .zip) that holds scripts or plugins with what they are
        ("code": needs.file_code), as far as the background reader has got."""
        out = []
        for f in a.get("files") or []:
            code = None
            if not f.get("missing") and packages.can_look_inside(f.get("path") or ""):
                code = needs.file_code(self.needs_index.get(os.path.join(a["abs_folder"], *f["path"].split("/"))))
            out.append({**f, "code": code} if code else f)
        return out

    def tags_now(self) -> dict:
        """Your tags (tags.json), the kinds tags had before issue #440 carried over to their products' types first
        whenever there are any (the first start since, or a backup from before restored): each product as the Library
        and Downloads name it, so a tag's word finds the ones it matched."""
        store = TagStore()
        data = store.load()
        if not any(info.get("type") for info in data["tags"].values()):
            return data
        resolve = key_resolver()
        names = {resolve(i["store"], i["name"], i.get("id")): i["name"] for i in self.lib.snapshot()[0]}
        names.update({a["tag_key"]: a["name"] for a in self.index(stale_ok=True)["assets"] if a.get("tag_key")})
        store.carry_kinds(names)
        return store.load()

    def needs_view(self, index: dict) -> dict:
        """What each product in the downloads index needs (hoard/needs.py), worked out again only when the index or
        what's been read changes."""
        # the index itself is kept (not its id): a rebuilt index can be given a freed one's id, and take its answer
        known, at, found = self._needs
        if known is not index or at != self.needs_index.changed_at:
            found = needs.work_out(index.get("assets", []), self.needs_index)
            self._needs = (index, self.needs_index.changed_at, found)
        return found

    def save_settings(self) -> None:
        """Write the settings to config.json (the ones it keeps), one writer at a time."""
        with self.cfg_lock:
            save_config({k: self.cfg[k] for k in DEFAULT_CONFIG if k in self.cfg}, self.config_path)

    def download_choices(self, unlocked: bool) -> dict:
        """What Download new and Update all would get, for you to choose from (issue #107), each product once by its
        tag key: new, things in your library on a store Hoard downloads from with nothing on disk yet; updates, what
        the last check for updates found; and skipped, what you chose to always skip. Removed products are left
        out, as downloading leaves them out, and hidden ones too while the hidden library is locked."""
        srv = self
        on_disk = {a["tag_key"] for a in srv.index(stale_ok=True)["assets"]}
        marks = MarkStore().view()
        updates, skip = AssetUpdates().load()["items"], download_skip(srv.cfg)
        # (never a store Hoard no longer reaches: it can't download from one, stores/policy.py; what's on disk stays)
        enabled = {s for s in DOWNLOADABLE if srv.cfg[s].get("enabled", True) and s not in RETIRED}
        out_of_view = lambda k: k in marks["removed"] or (k in marks["hidden"] and not unlocked)  # noqa: E731
        known, new = {}, {}
        rules, kept = file_rules(srv.cfg), remembered_files(srv.cfg)   # what's left out, unticked to begin with (#225)
        out = lambda store, key, names: sorted({n for n in names if n in kept.get(key, ()) or ruled_out(rules, store, n)})  # noqa: E731
        key_of = key_resolver()
        for i in srv.lib.snapshot()[0]:
            key = key_of(i["store"], i["name"], i.get("id"))
            if i["store"] not in DOWNLOADABLE or out_of_view(key):
                continue
            known.setdefault(key, {"key": key, "store": i["store"], "name": i["name"], "creator": i.get("creator") or "",
                                   "names": [f["name"] for f in i.get("files") or [] if isinstance(f, dict) and f.get("name")][:500]})
            if i["store"] in enabled and key not in on_disk and key not in skip:
                new.setdefault(key, {**known[key], "out": out(i["store"], key, known[key]["names"])})
        ups = [{"key": k, "store": e["store"], "name": e["name"], "creator": e["creator"], "files": len(e["files"]),
                "names": [f["file"] for f in e["files"]][:500], "out": out(e["store"], k, [f["file"] for f in e["files"]][:500])}
               for k, e in updates.items() if k in on_disk and k not in skip and e["store"] in enabled and not out_of_view(k)]
        skipped = [known.get(k) or {"key": k, "store": k.split(":", 1)[0], "name": k.split(":", 1)[-1], "creator": ""}
                   for k in sorted(skip) if not out_of_view(k)]
        order = lambda e: (e["store"], e["name"].lower())  # noqa: E731
        return {"new": sorted(new.values(), key=order), "updates": sorted(ups, key=order),
                "skipped": sorted(skipped, key=order)}

    def library_view(self) -> list[dict]:
        """The library folders (libraries.view), each with how many downloads it holds, for Settings and the tabs.
        Hidden products aren't counted, so a count never gives them away while the hidden library is locked."""
        counts: dict[int, int] = {}
        try:
            hidden = MarkStore().keys("hidden")
            for a in self.index(stale_ok=True)["assets"]:
                if a.get("tag_key") in hidden:
                    continue
                counts[a.get("library") or 0] = counts.get(a.get("library") or 0, 0) + 1
        except Exception:  # noqa: BLE001 - counts are a nicety; the folders still show
            pass
        return [{**f, "products": counts.get(f["n"], 0)} for f in libraries.view(self.cfg)]

    def _device(self, event: str, title: str, text: str) -> bool:
        """Issue #457: news shown on this device by the system itself (hoard/notify.py), while Hoard runs as its app,
        for what you chose to see here (alerts.device_chosen): no Apprise address needed. As you chose for this device
        (alerts.delivery): shown now, kept for the daily digest (hoard/digest.py), or not at all. True when it was
        shown or kept."""
        if not self.can_notify or event not in alerts.device_chosen(self.cfg) or not feature_on(self.cfg, "notifications"):
            return False
        if event == "prices" and not feature_on(self.cfg, "prices"):
            return False
        how = alerts.delivery(self.cfg, alerts.DEVICE)
        if how == "off":
            return False
        if how == "digest":
            from . import digest
            digest.keep(event, title, "", [alerts.DEVICE], device=(title, text))
            return True
        from . import notify
        return notify.show(text, title)

    def send_digest(self, now: float | None = None, force: bool = False) -> bool:
        """Issue #457: the daily digest, once its time has come (alerts.digest_at, on this computer's clock), or now
        (force: Settings' Send it now): what's waiting, sent to each address that has it once a day (in the
        background) and shown on this device. True when one was sent."""
        from . import digest
        if not feature_on(self.cfg, "notifications") or (not force and not digest.due(alerts.digest_at(self.cfg), now)):
            return False   # (turned off in Settings, Features: what's waiting stays, for when it's on again)
        news = digest.take(now)
        if not news:
            return False
        sent = True
        away = [n for n in news if any(t != alerts.DEVICE for t in n["to"])]
        if away and not alerts.send_digest(self.cfg, away):   # (Apprise not there, or its queue full: kept for the next)
            digest.put_back([{**n, "to": [t for t in n["to"] if t != alerts.DEVICE]} for n in away])
            sent = False
        mine = digest.for_place(news, alerts.DEVICE)
        if mine:
            from . import notify
            title, text = digest.device_message(mine, i18n.language(self.cfg, self.accept_language), alerts.counts_only(self.cfg))
            if not self.can_notify or not notify.show(text, title):   # (not Hoard's app now, or not shown: kept)
                digest.put_back(mine, alerts.DEVICE)
                sent = False
        return sent

    def _news(self, kind: str, what) -> None:
        """Issues #230, #457: news from the tasks, as you chose: sent through Apprise (hoard/alerts.py), and shown on
        this device by the system. Each says what happened in its title; how many, never a library product's name
        (a wishlist's cheaper products are a store's, named unless you chose Counts only)."""
        lang, private = i18n.language(self.cfg, self.accept_language), alerts.counts_only(self.cfg)
        if kind == "found":
            for event, title in (("new", "New products to download"), ("updates", "Updates to download")):
                text = alerts.found_text(what, event)
                if text:
                    alerts.send(self.cfg, event, text, title=title, fields={"event": event, "count": what.get(event)})
            told = {e: (what.get(e) or 0) if e in alerts.device_chosen(self.cfg) else 0 for e in ("new", "updates")}
            if any(told.values()):   # (one notification for both, as the routine check's always was)
                from . import notify
                if self._device("new" if told["new"] else "updates", notify.TITLE, notify.found_text(told, lang)):
                    self._found_shown = (what.get("new") or 0, what.get("updates") or 0)   # (the routine check's, said)
        elif kind == "cheaper":   # (issue #285: a wishlist's products, which are a store's, with their picture and link)
            count, items = (what.get("count", 0), what.get("items") or []) if isinstance(what, dict) else (what, [])
            news = alerts.newsworthy(self.cfg, items)   # (issue #457: the drops you chose to hear about)
            count, items = max(0, count - (len(items) - len(news))), news
            if not count:
                return
            marks = MarkStore().view()
            items = [i for i in items if isinstance(i, dict) and i.get("key") not in marks["hidden"]]
            if not feature_on(self.cfg, "adult"):   # (Products for adults turned off, issue #422: none named, nor counted)
                from . import adult
                kept = [i for i in items if not adult.why(i.get("key") or "", name=i.get("name") or "",
                                                          flagged=i.get("adult") is True, marks=marks)]
                count, items = max(0, count - (len(items) - len(kept))), kept
                if not count:
                    return
            items = [{**i, "picture_url": sets.product_picture(i["store"], i["thumbnail"])
                      if i.get("thumbnail") and i.get("store") in STORES else None} for i in items[:10]]
            msg = alerts.cheaper_message(count, items, private, lang)
            first = next((i for i in items if i.get("picture_url")), None) if not private else None
            picture = (lambda: fetch_picture(first["picture_url"], STORES[first["store"]]["referer"])) if first else None   # (fetched as it's sent)
            alerts.send(self.cfg, "prices", msg["body"], title=msg["title"], link=msg["link"], picture=picture,
                        picture_url=msg["picture_url"], discord=msg["discord"],   # (Discord: an embed for each, issue #457)
                        fields={"event": "prices", "count": count})
            self._device("prices", *msg["device"])
        elif kind == "checked":
            parts = [alerts.plural(what[k], f"file {k}", f"files {k}") for k in ("changed", "missing") if what.get(k)]
            alerts.send(self.cfg, "other", f"The check of your downloads found **{' and '.join(parts)}**. "
                                           "Open Hoard to see what it found.", title="The check of your downloads",
                        fields={"event": "checked", "changed": what.get("changed") or 0, "missing": what.get("missing") or 0})
            self._device("other", i18n.say(lang, "The check of your downloads"),
                         i18n.say(lang, "{0} files changed and {1} missing. Open Hoard to see what it found.",
                                  f"{what.get('changed') or 0:,}", f"{what.get('missing') or 0:,}"))
        elif kind == "finished" and what.get("task") == "routine":
            counts = (what.get("report") or {}).get("routine") or {}
            failed = what.get("outcome") == "failed"
            found = [alerts.plural(counts[k], one) for k, one in (("new", "new product"), ("updates", "update")) if counts.get(k)]
            alerts.send(self.cfg, "routine", "The routine check **failed**." if failed else
                        f"The routine check found **{' and '.join(found)}**." if found else "The routine check found nothing new.",
                        title="The routine check failed" if failed else "The routine check found something" if found
                        else "The routine check found nothing new",
                        fields={"event": "routine", "outcome": what.get("outcome"), "new": counts.get("new") or 0,
                                "updates": counts.get("updates") or 0})
            told = bool(found) and getattr(self, "_found_shown", None) == (counts.get("new") or 0, counts.get("updates") or 0)
            self._found_shown = None
            if not told:   # (what it found was shown already, as its own news: one notification, not two)
                from . import notify
                self._device("routine", i18n.say(lang, "The routine check"),
                             i18n.say(lang, "The routine check failed.") if failed else
                             notify.found_text(counts, lang) if found else i18n.say(lang, "The routine check found nothing new."))
        elif kind == "finished" and what.get("task") not in ("list-files",):
            alerts.send(self.cfg, "tasks", alerts.task_text(what), title=alerts.task_title(what),
                        fields={"event": "task", "task": what.get("task"), "outcome": what.get("outcome") or "done"})
            self._device("tasks", *alerts.task_device(what, lang))

    def _new_version(self, version: str) -> None:
        """A new version of Hoard is out: news, as you chose (issue #230), through Apprise and on this device (#457)."""
        alerts.send(self.cfg, "other", f"**Hoard {version}** is available. Open Hoard to update.", title=f"Hoard {version} is available",
                    link=f"{alerts.HOARD_URL}/releases", fields={"event": "version", "version": version})
        lang = i18n.language(self.cfg, self.accept_language)
        self._device("other", i18n.say(lang, "Hoard {0} is available", version), i18n.say(lang, "Open Hoard to update."))

    def index(self, rescan: bool = False, stale_ok: bool = False) -> dict:
        """What's on disk, rebuilt from the records on the first call, after a download, and on every rescan.

        The rebuild runs without holding the lock, one at a time: others who need it fresh wait for that rebuild,
        and with stale_ok a caller gets the index as it was straight away. If the downloads change during a rebuild, the next request rebuilds again."""
        root = str(root_dir(self.cfg))
        names = storage.names_changed()   # (asked before the lock: it has one of its own)
        with self._index_lock:
            if names != self._names:   # a refresh gave products keys of their own ("Hair Pack 1", now there's a 2): the
                self._names = names    # records are read again, nothing on disk looked at, or a download went by its old
                self._wanted += 1      # key, and the Library, by its new one, said it wasn't downloaded
            back = self._drives_back()
            if rescan or back:
                self._wanted, self._changed = self._wanted + 1, None
            target = self._wanted
            if back and stale_ok and self._rebuild is None:   # (the library page takes it as it is: built again behind it)
                threading.Thread(target=self.index, daemon=True, name="hoard-index").start()
        while True:
            with self._index_lock:
                current = self._index if self._index is not None and self._index.get("root") == root else None
                if current is not None and (self._built_for >= target or stale_ok):
                    return current
                if self._rebuild is None:
                    self._rebuild, building, goal = threading.Event(), True, self._wanted
                    # (another folder, or none read yet: every one of its products is looked at)
                    changed, self._changed = self._changed if current is not None else None, set()
                else:
                    building, waiting = False, self._rebuild
            if not building:
                waiting.wait(300)
                continue
            fresh = None
            try:
                try:
                    known = {}
                    catalog = collect_catalog(self.cfg, Path(root), known=known)[0]
                    fresh = build_index(Path(root), catalog, libraries.roots(self.cfg, Path(root)),
                                        # (how far it's got, for the splash: #200)
                                        progress=loading.counter("library", "downloads", len(catalog)), known=known,
                                        looks=self._looks, changed=changed, numbers=self._numbers)
                except Exception as e:  # show the problem in the page instead of a blank grid
                    with self._index_lock:   # (and the next one looks at everything)
                        self._changed = None
                    fresh = {"root": root, "assets": [], "status": library_status(Path(root)),
                             "error": f"Couldn't read the downloads: {e}"}
            finally:   # whatever happened, the next caller isn't left waiting for this rebuild
                with self._index_lock:
                    if fresh is not None:
                        self._index, self._built_for = fresh, goal
                    done, self._rebuild = self._rebuild, None
                done.set()


    def _drives_back(self) -> bool:
        """Is a drive that wasn't connected when the index was built (hoard/reach.py) connected now? Asked without
        waiting: what isn't known yet is known the next time, so a page is never kept waiting on a drive."""
        from . import reach
        gone = {a["abs_folder"] for a in (self._index or {}).get("assets", ()) if a.get("away")}
        return bool(gone) and len(reach.away(gone, wait=0)) < len(gone)


class Handler(BaseHTTPRequestHandler):
    """Answers the pages' requests."""
    timeout = 30   # seconds a connection may sit idle or trickle a request before it's closed
    # HTTP/1.1, so a page's requests share their connections (keep-alive) instead of opening one each. On Windows each
    # closed connection holds on to its port for minutes, and a page that asks often (Projects' news every second and
    # a half, a large library's pictures) ran out of them: its next request failed (ERR_NO_BUFFER_SPACE), a change
    # it saved with it lost. Every reply says its length (_send), and one sent before its request's body was read
    # closes the connection (_send: the body would be read as the next request).
    protocol_version = "HTTP/1.1"
    # A reply's headers and body go out as two writes; on a connection kept open, Nagle's algorithm held the second
    # until the first was acknowledged, which the browser delays (about 40 ms a reply on Linux, 200 on Windows).
    disable_nagle_algorithm = True
    server: AppServer

    def log_message(self, *args):
        """Keep the console quiet: individual requests aren't logged."""

    def _send(self, status, body: bytes, ctype: str, headers: dict | None = None, page: bytes | None = None):
        """Send a reply with the security headers; pages get their own policy, everything else is sandboxed. A page sent
        compressed gives its own bytes as page, for its policy's script hashes."""
        ctype = header_safe(ctype)   # every header is checked for line breaks before anything is sent
        extra = [(header_safe(k), header_safe(v)) for k, v in (headers or {}).items()]
        try:
            unread = int(self.headers.get("Content-Length") or 0) != 0 and not getattr(self, "_body_read", False)
        except ValueError:
            unread = True
        if unread or self.headers.get("Transfer-Encoding"):   # (left on the connection: never read as a request)
            self.close_connection = True
            extra.append(("Connection", "close"))
        self._answered = True   # (from here on, a problem can't be answered with another reply: _answer)
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in SECURITY_HEADERS.items():
            self.send_header(k, v)
        if ctype.startswith("text/html"):
            self.send_header("Content-Security-Policy", content_security_policy(body if page is None else page))
        else:
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _unlocked(self) -> bool:
        """Has this browser unlocked the hidden library (and used it within the last UNLOCK_MINUTES)?"""
        return self._lock_in() > 0

    def _lock_in(self, touch: bool = False) -> int:
        """Seconds until this browser's hidden library locks itself again (0: it's locked). Only touching it starts
        the time again, as someone uses the page (issue #248): the page asking for news every few seconds would
        otherwise keep it unlocked for as long as it's open."""
        srv = self.server
        cookie = self.headers.get("Cookie") or ""
        token = next((c.split("=", 1)[1] for c in (x.strip() for x in cookie.split(";")) if c.startswith("hoard_unlock=")), "")
        now = time.time()
        with srv.unlocks_lock:
            for t in [t for t, until in srv.unlocks.items() if until < now]:
                srv.unlocks.pop(t, None)
            if not token or token not in srv.unlocks:
                return 0
            if touch:
                srv.unlocks[token] = now + UNLOCK_MINUTES * 60
            return max(1, int(srv.unlocks[token] - now))


    def _hidden_names(self) -> list[str]:
        """The names of hidden products, longest first, while this browser hasn't unlocked the hidden library (so
        they can be taken out of job logs); [] when it has, or nothing is hidden."""
        hidden = MarkStore().keys("hidden")
        if not hidden or self._unlocked():
            return []
        key_of = key_resolver()
        names = {i["name"] for i in self.server.lib.snapshot()[0] if key_of(i["store"], i["name"], i.get("id")) in hidden}
        return sorted((n for n in names if len(n) >= 3), key=len, reverse=True)

    def _json(self, obj, status=200, compress: bool = False):
        """Send obj as JSON that the browser won't cache. With compress, a large reply is gzipped for a browser that
        accepts it (the library and downloads lists: 5 MB for 10,000 items becomes about 0.2 MB, which matters when
        Hoard is opened from another device). Only for replies that carry no secrets."""
        doing = getattr(self, "_vpm_doing", None)   # (a Projects request: what it couldn't do goes in its log too)
        if doing and status >= 400 and isinstance(obj, dict) and obj.get("error"):
            (vpm_log.warning if status == 409 else vpm_log.error)(f"{doing}: {obj['error']}")
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        headers = {"Cache-Control": "no-store"}
        if compress and len(body) > 64 * 1024 and "gzip" in (self.headers.get("Accept-Encoding") or "").lower():
            body = gzip.compress(body, compresslevel=5)
            headers.update({"Content-Encoding": "gzip", "Vary": "Accept-Encoding"})
        self._send(status, body, "application/json; charset=utf-8", headers)

    def _host_ok(self) -> bool:
        """False when a request names a host other than this computer (a DNS-rebinding attempt)."""
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]").lower()
        return self.server.lan or host in LOOPBACK

    def _drop_body(self) -> None:
        """Read a small request body that won't be used, before answering without it: Windows resets a connection
        closed with bytes it hasn't read, and the answer can be lost on the way (WinError 10053 for the page)."""
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return
        if 0 < length <= 64 * 1024:   # (a larger one is closed on: not worth reading for a refusal)
            try:
                self._body_read = len(self.rfile.read(length)) == length
            except OSError:
                pass

    def _refused(self):
        """The request didn't carry this run's access key (see check_access)."""
        return self._json({"error": "Hoard didn't recognise this page. Open Hoard again, or the address it printed."}, 401)

    # ---- reading
    def do_GET(self):
        """Authenticate and dispatch a registered read endpoint, including static pages."""
        self._body_read = False   # (each request on a kept-alive connection starts afresh)
        if not self._host_ok():
            return self._send(403, b"Forbidden", "text/plain")
        u = urlparse(self.path)
        route = api_routes.find("GET", u.path)
        if route is None:
            return self._send(404, b"Not found", "text/plain")
        if route.auth != "public" and not check_access(self, self.server.key, in_address=route.image_key):
            return self._refused()
        self.server.last_seen = time.time()
        return self._answer(route, u.path, None, parse_qs(u.query))


    # ---- Projects (hoard/vpm): the Creator Companion's and ALCOM's projects, with your library in them


    # ---- acting
    def do_POST(self):
        """Check method, origin, key and body size from the route before calling its handler."""
        path, srv = urlparse(self.path).path, self.server
        self._body_read = False   # (each request on a kept-alive connection starts afresh)
        route = api_routes.find("POST", path)
        if route is None:
            self._drop_body()
            return self._send(404, b"Not found", "text/plain")
        if (not self._host_ok() or self.client_address[0] not in LOOPBACK
                or not (self.headers.get("Content-Type") or "").startswith("application/json")):
            self._drop_body()
            return self._json({"error": "That only works on the computer running Hoard."}, 403)
        if route.auth == "key" and not check_access(self, srv.key):
            self._drop_body()
            return self._refused()
        srv.last_seen = time.time()
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self._json({"error": "Bad request."}, 400)
        if length < 0:
            return self._json({"error": "Bad request."}, 400)
        if length > route.max_body:
            message = ("That's too large to be saved pages. Import fewer at a time."
                       if route.path in ("/api/import", "/api/wishlists/import") else "That's too large.")
            return self._json({"error": message}, 413)
        raw = self.rfile.read(length)
        self._body_read = len(raw) == length
        try:
            body = json.loads(raw or b"{}")
        except (ValueError, RecursionError):
            return self._json({"error": "Bad request."}, 400)
        if not isinstance(body, dict):
            return self._json({"error": "Bad request."}, 400)
        return self._answer(route, path, body, {})

    def _answer(self, route, path: str, body: dict | None, query: dict):
        """The route's answer. When something goes wrong in Hoard as it makes one, that's what the page is told, and
        it's kept for a support report: with no answer at all the page took it that Hoard wasn't running, and said to
        open it again."""
        self._answered = False
        try:
            return route.handler(self, path, body, query)
        except Exception as e:
            cut = isinstance(e, (ConnectionError, TimeoutError))   # (the page went away or stopped sending, or a store did)
            if cut and self._answered:
                raise
            print(f"{route.path}: {type(e).__name__}: {e}\n{'' if cut else traceback.format_exc()}", flush=True)
            if not cut:
                diagnostics.record_exception(e, area="request", task=route.path, include_traceback=True)
            if self._answered:   # (part of it has gone already: nothing more can be said on it)
                self.close_connection = True
                return None
            return self._json({"error": WENT_WRONG}, 500)


WENT_WRONG = ("Something went wrong in Hoard. Try again. If it keeps happening, choose Report a problem in the Menu: what "
              "happened is in the report.")
SHARED_MARK = b"//@include shared.js\n"
BOTH_MARK = b"/* @include both.css */\n"


def _with_both(styles: bytes) -> bytes:
    """A view's styles with what both views draw alike (web/both.css: Sets and Wishlists, pictures loading) where they
    ask for it, so there's one copy and Downloads' never falls behind the Library's."""
    return styles.replace(BOTH_MARK, (WEB / "both.css").read_bytes().replace(b"\r\n", b"\n"))


def page_source(name: str, cfg: dict | None = None, accept_language: str | None = None) -> bytes:
    """Serve one app shell at both public addresses, with its view modules and compiled Look inside trial.

    All code remains in one inline script allowed by the Content-Security-Policy's hash. Shared styles and the
    chosen theme follow the view styles, and the translation catalog precedes the script. Translated pages stay
    hidden until their first translation, avoiding an English flash during startup.
    """
    # Both public addresses share the same shell and load their view code once.
    page = _with_both((WEB / ("library.html" if name == "downloads.html" else name)).read_bytes().replace(b"\r\n", b"\n"))
    # Downloads' own styles go in the head beside the Library's, before looks.css and the theme (below), as each page's
    # did when they were two pages: in the body, after them, its own colours won, and the theme and style you chose
    # were gone on Downloads. The rest of downloads.html (its windows and templates) is the body's.
    downloads = _with_both((WEB / "downloads.html").read_bytes().replace(b"\r\n", b"\n"))
    own = re.search(rb'<style id="downloadsStyles"[^>]*>.*?</style>\n?', downloads, re.S)
    downloads_style = own.group(0) if own else b""
    page = page.replace(b"<!-- @include downloads.html -->", downloads[:own.start()] + downloads[own.end():] if own else downloads)
    if SHARED_MARK in page:
        page = page.replace(SHARED_MARK, b"\n".join((WEB / part).read_bytes().replace(b"\r\n", b"\n") for part in ("shared.js", "products.js", "ui.generated.js", "view-common.js", "mascot.js", "library.js", "downloads.js", "app.js")) + b"\n", 1)
    d = (cfg or {}).get("display") if isinstance((cfg or {}).get("display"), dict) else {}
    # the styles' layouts (web/looks.css, both pages alike), then the theme's colours
    looks = '<style id="looks">\n' + "".join((WEB / f).read_text("utf-8").replace("\r\n", "\n") for f in ("looks.css", "mascot.css", "finery.css")) + "</style>\n"
    mine = themes.mine(d.get("my_themes"))   # (your own themes: their colours, checked again)
    style = '<style id="theme">\n' + themes.css(d.get("theme"), d.get("mode"), mine=mine) + "\n</style>\n"
    page = page.replace(b"</head>", downloads_style + looks.encode() + style.encode() + b"</head>", 1)
    # the font, spacing, card outlines (Settings, Accessibility) and style (Appearance) you chose, on the page from its
    # first moment
    marks = (' data-font="dyslexic"' if d.get("font") == "dyslexic" else "") + (' data-spacing="wide"' if d.get("spacing") is True else "")
    marks += ' data-cards="outlined"' if d.get("card_outlines") is True else ""
    marks += ' data-adult="show"' if d.get("blur_adult") is False else ""   # (adult pictures blurred unless you say: #311)
    marks += ' data-motion="less"' if d.get("reduce_motion") else ""   # (Reduce motion: before the page has read it, mascot.js)
    if themes.style_id(d.get("style")) != "standard":
        marks += f' data-style="{themes.style_id(d.get("style"))}"'
    if themes.shaped(d.get("theme"), mine=mine):   # (a theme with shapes of its own: Neon Circuit's, or one of yours)
        marks += f' data-look="{themes.look_id(d.get("theme"), mine=mine)}" data-shape="{themes.shape(d.get("theme"), mine=mine)}"'
    if marks:
        page = page.replace(b'<html lang="en">', f'<html lang="en"{marks}>'.encode(), 1)
    lang = i18n.language(cfg, accept_language)
    if lang != "en":
        page = page.replace(f'<html lang="en"{marks}>'.encode(), f'<html lang="{lang}"{marks} data-i18n>'.encode(), 1)
        page = page.replace(b"\n<script>\n", b"\n" + i18n.page_script(lang).encode() + b"<script>\n", 1)
    return page


GUIDE = "styleguide.html"
GUIDE_PAGES = {"library": "library.html", "downloads": "downloads.html"}
GUIDE_SIZES = (100, 115, 130, 150)
_OWN_STYLE = re.compile(rb"<style[^>]*>(.*?)</style>", re.S)
# what each of a theme's colours is for (hoard/themes.py), for the guide's swatches
TOKEN_USES = {"cave": "the page", "ledge": "panels, and the ground under tiles", "stone": "hover, and boxes in panels",
              "seam": "lines and edges", "bone": "text", "dust": "quieter text", "gold": "the accent: yours, or do this",
              "gold-ink": "text on the accent", "gold-text": "the accent as text", "warn": "problems",
              "booth": "Booth", "gumroad": "Gumroad", "jinxxy": "Jinxxy", "payhip": "Payhip", "itch": "itch.io",
              "local": "Local (your own packages)"}


def guide_source(query: dict) -> bytes:
    """The style guide (/styleguide, web/styleguide.html): every part of the pages, drawn with one page's own
    stylesheet (the Library's or Downloads'), web/looks.css and a theme, as the pages are served, so it never drifts
    from them. What it's shown in (page, style, theme, Light or Dark, font, spacing, colours, text size) is in its
    address, chosen in its own bar (and card outlines). Nothing of yours is in it: every product, project and file in it
    is made up."""
    def one(k):
        """One value from the address (at most 40 characters)."""
        return (query.get(k) or [""])[0][:40]
    page = one("page") if one("page") in GUIDE_PAGES else "library"
    style, theme, mode = themes.style_id(one("style")), themes.theme_id(one("theme")), themes.mode_id(one("mode"))
    size = int(one("size")) if one("size") in {str(s) for s in GUIDE_SIZES} else 100
    font, spacing, colours = one("font") == "dyslexic", one("spacing") == "wide", one("colours") == "colourblind"
    outlined = one("cards") == "outlined"
    own = _OWN_STYLE.search(_with_both((WEB / GUIDE_PAGES[page]).read_bytes().replace(b"\r\n", b"\n")))
    styles = (b'<style id="page">' + (own.group(1) if own else b"") + b"</style>\n" +
              b'<style id="looks">\n' + (WEB / "looks.css").read_bytes() + (WEB / "finery.css").read_bytes() + b"</style>\n" +
              b'<style id="theme">\n' + themes.css(theme, mode).encode() + b"\n</style>\n")
    marks = (f' data-page="{page}"' + (f' data-style="{style}"' if style != "standard" else "") +
             (f' data-look="{themes.look_id(theme)}" data-shape="{themes.shape(theme)}"' if themes.shaped(theme) else "") +
             (' data-font="dyslexic"' if font else "") + (' data-spacing="wide"' if spacing else "") +
             (' data-cards="outlined"' if outlined else "") + (' data-colours="colourblind"' if colours else "") +
             (f' style="zoom: {size / 100}; --zoom: {size / 100}"' if size != 100 else ""))

    def choice(name, label, options, chosen):
        """One of the guide bar's dropdowns."""
        opts = "".join(f'<option value="{v}"{" selected" if v == chosen else ""}>{text}</option>' for v, text in options)
        return f'<label>{label} <select name="{name}">{opts}</select></label>'
    bar = (choice("page", "Page", [("library", "Library"), ("downloads", "Downloads")], page) +
           choice("style", "Style", [(s, s.title()) for s in themes.STYLES], style) +
           choice("theme", "Theme", [(t["id"], t["name"]) for t in themes.choices()], theme) +
           choice("mode", "Light or Dark", [("system", "Match my computer"), ("light", "Light"), ("dark", "Dark")], mode) +
           choice("font", "Font", [("standard", "Standard"), ("dyslexic", "OpenDyslexic")], "dyslexic" if font else "standard") +
           choice("size", "Text size", [(str(s), f"{s}%") for s in GUIDE_SIZES], str(size)) +
           choice("colours", "Store colours", [("standard", "Standard"), ("colourblind", "Easier to tell apart")],
                  "colourblind" if colours else "standard") +
           f'<label class="check"><input type="checkbox" name="spacing" value="wide"{" checked" if spacing else ""}> Wider spacing</label>'
           f'<label class="check"><input type="checkbox" name="cards" value="outlined"{" checked" if outlined else ""}> Card outlines</label>')
    tokens = "".join(f'<li class="sg-tok"><i style="background: var(--{k})"></i><code>--{k}</code><small>{use}</small>'
                     f'<span class="sg-val" data-token="{k}"></span></li>' for k, use in TOKEN_USES.items())
    out = (WEB / GUIDE).read_bytes()
    out = out.replace(b"<!--@styles-->", styles, 1).replace(b"<!--@bar-->", bar.encode(), 1)
    out = out.replace(b"<!--@tokens-->", tokens.encode(), 1)
    # the pages' Svelte parts (ui/), so its pop-ups are the pages' own
    out = out.replace(b"<!--@ui-->", b"<script>\n" + (WEB / "ui.generated.js").read_bytes().replace(b"\r\n", b"\n") + b"\n</script>", 1)
    return out.replace(b'<html lang="en">', f'<html lang="en"{marks}>'.encode(), 1)


def chosen_files(raw) -> dict[str, dict] | None:
    """The files you chose of each product, when choosing what to download: {tag_key: {"shown": the files the list
    showed, "chosen": the ones left ticked}}. Only a file that was shown and unticked is left out, and one shown and
    ticked is downloaded whatever an earlier choice or a rule says (downloader.left_out); a file that wasn't shown is
    left to them. Anything else is ignored."""
    if not isinstance(raw, dict):
        return None
    names = lambda v: [n for n in v[:500] if isinstance(n, str) and 0 < len(n) <= 500] if isinstance(v, list) else []  # noqa: E731
    out = {}
    for key, pick in list(raw.items())[:5000]:
        if not (isinstance(key, str) and 0 < len(key) <= 400 and isinstance(pick, dict)):
            continue
        if names(pick.get("shown")):
            out[key] = {"shown": names(pick.get("shown")), "chosen": names(pick.get("chosen"))}
    return out or None


def remember_choice(kept: dict[str, set], chosen: dict, rules=()) -> dict[str, list]:
    """The files left out of each product from now on (config.json's "file_skip", issue #225), after choosing what
    to download: those of the files shown that weren't ticked, and any left out before that weren't shown. One that
    one of your rules leaves out isn't remembered: the rule keeps it out (and it comes back if you take the rule away)."""
    kept = dict(kept)
    for key, pick in chosen.items():
        shown, store = set(pick["shown"]), key.split(":", 1)[0]
        left = (kept.get(key, set()) - shown) | {n for n in shown - set(pick["chosen"]) if not ruled_out(rules, store, n)}
        if left:
            kept[key] = left
        else:
            kept.pop(key, None)
    return {k: sorted(v) for k, v in list(kept.items())[-MAX_REMEMBERED:]}


def read_photo_page(url: str) -> str | None:
    """A photo site's page, read once for the picture it shows (sets.photo_from_page), as a browser would ask for
    it: from the photo sites only (sets.PAGE_HOSTS, redirects included), at public addresses, 2 MB at most. Its text,
    or None."""
    got = fetch_public(url, {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, "
                                           "like Gecko) Chrome/140.0 Safari/537.36", "Accept": "text/html"},
                       sets.MAX_PHOTO_PAGE, hosts=sets.PAGE_HOSTS)
    return got[0].decode("utf-8", "replace") if got and got[1] in ("text/html", "application/xhtml+xml") else None


def forget_short_links(records: list[dict]) -> None:
    """Delete short links whose sets are gone (a restore of a backup without them), as well as the share server can
    be reached: one it can't delete runs out by itself."""
    for rec in records:
        try:
            shortlinks.delete(rec["id"], rec["token"])
        except shortlinks.ShortLinkError:
            pass


DISK = frozenset({"downloads", "local"})   # what writing the catalog, or deleting files, uses (jobs.claims)


def rebuild_catalog_quietly(srv, beside: bool = True) -> bool:
    """After packages were read for What it needs: write catalog.json again, so Hoard for Unity knows what each
    product needs (beside: each product's own files too: build_catalog). Skipped while a task that writes the downloads
    runs: it writes the catalog itself when it ends. Returns whether it was its turn."""
    with srv.side_jobs.held(DISK) as free:   # (a store read or signed in to meanwhile doesn't wait for it)
        if not free:
            return False
        try:
            if build_catalog(srv.cfg, root_dir(srv.cfg), beside):   # (their asset-manifest.json files are part of what's shown)
                srv.forget_index()
        except Exception as e:   # never stops Hoard
            print(f"Couldn't write catalog.json: {e}")
        return True


def reseal_in_background(srv, cfg: dict) -> None:
    """At startup: if the downloads folder's catalog.json isn't sealed with this install's key, rebuild and seal it
    (the Unity window reads it). Skipped when a job that writes it is already running. The seal is looked at first,
    without holding a lane: only a rebuild does, so a catalog that's fine never makes the first thing you choose after
    starting Hoard wait."""
    try:
        if catalog_seal(root_dir(cfg)) in (None, "sealed"):
            return
    except Exception as e:
        print(f"Couldn't check catalog.json's seal: {e}")
        return
    with srv.side_jobs.held(DISK) as free:
        if not free:
            return
        try:
            reseal_catalog(cfg, root_dir(cfg))
        except Exception as e:   # never stops Hoard from starting
            print(f"Couldn't check catalog.json's seal: {e}")


def _reach(host: str) -> str:
    """Where this computer reaches a server listening on host: 127.0.0.1 when it listens there (or everywhere), else
    the address it listens on (--host with one network address, where nothing listens on 127.0.0.1)."""
    host = (host or "").strip("[]")
    if host in ("", "0.0.0.0", "::", "localhost", "127.0.0.1"):
        return "127.0.0.1"
    return f"[{host}]" if ":" in host else host


def serve(cfg: dict, host: str = "127.0.0.1", port: int = 0, open_browser: bool = True, tls_cert: str | None = None,
          tls_key: str | None = None, plain_http: bool = False, config_path: Path | None = None,
          on_ready=None) -> None:
    """Start Hoard's server. With port 0 the system picks a free port. Blocks until stopped."""
    tls = network_tls(host, tls_cert, tls_key, plain_http)
    try:
        srv = AppServer((host, port), cfg, lan=host not in LOOPBACK, config_path=config_path)
    except OSError as e:
        sys.exit(f"Couldn't start on port {port} ({e}). Try another one with --port.")
    srv.tls_context, srv.tls = tls, bool(tls)
    scheme = "https" if tls else "http"
    srv.url = url = f"{scheme}://{_reach(host)}:{srv.server_port}/"
    if srv.lan:
        print(f"Other devices on your network: {scheme}://<this computer's address>:{srv.server_port}/#key={srv.key}")
        print("That address includes the access key, new each time Hoard starts. Share it only with devices you trust.")
        if not tls:
            print("This is plain HTTP: only use it where the connection is already encrypted, such as over Tailscale.")
    print(f"Hoard {__version__}: {url}   (library: {len(srv.lib.data['items'])} items; downloads: {root_dir(cfg)})")
    if store_python():
        print(STORE_PYTHON_NOTE)
    srv.start_worker("Checking Unity catalog", reseal_in_background, srv, cfg)
    # a store Hoard no longer reaches (stores/policy.py): its saved sign-in deleted on this computer, the store never asked
    srv.start_worker("Deleting a sign-in Hoard no longer uses", forget_retired_signins, cfg)
    from . import capability_policy   # (official builds: which store tasks Hoard may do, from its website, as it starts)
    if capability_policy.enforced():
        srv.start_worker("Checking which store tasks Hoard may do", capability_policy.refresh)
    srv.needs_reader.register(srv.scheduler)
    srv.jobs.kick()
    srv.project_jobs.kick()
    srv.side_jobs.kick()
    srv.store_jobs.kick()
    if on_ready:   # the desktop app: it opens its window with a one-time link, and never logs the key
        on_ready(url, srv)
    else:
        print(f"Open Hoard at {url}#key={srv.key}   (this address includes the access key: keep it to yourself)")
        if open_browser:
            threading.Timer(0.6, webbrowser.open, (srv.entry_url(),)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        srv.server_close()


__all__ = ["serve", "AppServer", "Handler", "public_settings", "apply_settings", "page_source", "IMPORTABLE"]


# Import only after the HTTP facade is complete; handlers refer to its shared services.
from . import api as api_routes
api_routes.install(Handler)
ACTIONS = tuple(route.path for route in api_routes.ROUTES if route.method == "POST")
KEYLESS_ACTIONS = tuple(route.path for route in api_routes.ROUTES if route.auth in ("entry", "instance"))
