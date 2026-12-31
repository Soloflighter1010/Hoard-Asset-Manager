"""Work Hoard does in the background, one job at a time: refreshing, signing in and out, and downloading."""
from __future__ import annotations

from . import storage

import contextlib
import json
import re
import sys
import threading
import time
import traceback
from pathlib import Path

from .browser import (Blocked, CheckWindowClosed, StoreBlocked, LEGACY_PROFILE, PageLoadError, ProfileBusy, SigninsUnprotected, SignInWindow, _playwright, _remove_tree,
                      browser_name, browser_page, check_saved_signin, chosen_channel, for_signin, launch, made_with_another,
                      note_signin_browser, sign_out, signin_browser, signins_root, start_afresh, use_channel)
from .safety import store_link
from . import kept_pages
from .tags import tag_key
from .setup import browser_problem, install_browser, install_reason, own_browser_installed, stop_install
from .common import QUICK_ITEMS, Cancelled, NotLoggedIn, Progress, capture_log, pause, set_lane, stoppable
from . import diagnostics
from .config import feature_on, payhip_shops
from .library import DOWNLOADABLE, FETCHERS, IMPORTABLE, PAYHIP_NO_SHOPS, PAYHIP_SIGNED_IN_NO_SHOPS, Library, STORES, cache_images, open_sign_in_pages, payhip_unread_note, sign_in_urls, unreachable_message
from .net import is_network_error, plain_error, reachable
from .paths import data_dir
from .browser import end_browsers, old_signins_waiting, profile_dir   # (issue #31)
from .safety import DataFileError, cut_connections
from .storage import read_document as read_json_file, write_document as write_file_safely
from .common import now_iso
from .scheduler import Again, Scheduler, ROUTINE, USER
from .stores import policy
from .stores.base import RetiredStore


NO_BROWSER = ("itch",)   # read through an API with a key, rather than with a sign-in in a browser


def forget_deleted_signins(cfg: dict, lib: Library) -> list[str]:
    """A store whose sign-in folder was deleted (by hand, from Hoard's app data) is signed out, so its list goes
    too, as when you choose Sign out: whoever signs in next never sees what that account owned (issue #31).
    Downloaded files stay. Only lists read from a signed-in store count: imported pages don't need a sign-in, and
    neither does itch.io (an API key). A store Hoard no longer reaches (stores/policy.py) is never one: Hoard
    deletes its sign-in itself (browser.forget_retired_signins), and what you have from it stays, as Sign out
    leaves it (5.2.1 removed Jinxxy's list here, on the start after). Returns the stores whose lists were removed."""
    try:
        if old_signins_waiting(cfg):   # an older version's shared sign-in, not split up yet: they may be in there
            return []
        # Sign-ins kept somewhere of your choosing (advanced_signin_location) may be on a drive that isn't plugged
        # in: with no sign-ins folder there at all, nothing is known about them, so no list is removed.
        if cfg.get("advanced_signin_location") and (cfg.get("profile_dir") or "").strip() \
                and not signins_root(cfg).is_dir():
            print(f"The sign-ins folder ({signins_root(cfg)}) isn't there (a drive not plugged in?), so Hoard left "
                  "your stores' lists as they are.", flush=True)
            return []
        folders = {store: profile_dir(cfg, store) for store in STORES if store not in NO_BROWSER and policy.online(store)}
    except (SigninsUnprotected, OSError):
        return []
    forgot = []
    with lib.lock:
        listed = {i["store"] for i in lib.data["items"]}
        read = {s for s, info in lib.data["stores"].items() if isinstance(info, dict) and info.get("source") == "refresh"}
    for store, folder in folders.items():
        if store in listed and store in read and not folder.exists():
            label = STORES[store]["label"]
            with lib.lock:
                n = sum(1 for i in lib.data["items"] if i["store"] == store)
            lib.clear_store(store, f"Signed out: Hoard's sign-in for {label} was deleted, so its list of {n} items was "
                                   "removed too. Your downloaded files are still on disk. Sign in to see them again.")
            print(f"{label}: its sign-in folder is gone, so its list of {n} items was removed", flush=True)
            forgot.append(store)
    return forgot
SYNC_CHOICES = (0, 6, 12, 24, 168)   # hours between automatic syncs; 0 = off
UNATTENDED = ("payhip",)   # never synced automatically: Payhip needs a visible window, for its bot check
OFFLINE_RETRY = 15 * 60    # an automatic sync that found no connection tries again this much later
FIRST_WAIT = 2 * 60        # after Hoard starts, before an automatic sync that's due
# issue #113: one routine check instead of both: hours between them (0 = off). It reads your stores, checks your
# downloads and checks for updates, then asks you which of what it found to download.
ROUTINE_CHOICES = (0, 6, 12, 24, 168, 720)


def routine_hours(cfg: dict) -> int:
    """How often the routine check runs: off until you choose, since it reads your stores. Before beta 4 there was
    Sync automatically: if you'd turned that on, the routine check keeps its hours."""
    hours = cfg.get("routine_hours")
    if hours in ROUTINE_CHOICES and not isinstance(hours, bool):
        return hours
    sync = cfg.get("auto_sync_hours")
    return sync if sync in SYNC_CHOICES and not isinstance(sync, bool) else 0


def _routine_file():
    """Where the routine check notes when it last ran and what it found."""
    return data_dir() / "routine.json"


def routine_record() -> dict:
    """When the routine check last ran ("last", seconds), and what it found that you haven't looked at yet ("found":
    when, and how many new products and updates), or None."""
    try:
        raw = read_json_file(_routine_file()) if storage.is_file(_routine_file()) else {}
    except (DataFileError, OSError):
        raw = {}
    raw = raw if isinstance(raw, dict) else {}
    last = raw.get("last") if isinstance(raw.get("last"), (int, float)) and not isinstance(raw.get("last"), bool) else 0.0
    found = raw.get("found") if isinstance(raw.get("found"), dict) else None
    if found:
        count = lambda k: found[k] if isinstance(found.get(k), int) and not isinstance(found.get(k), bool) and found[k] >= 0 else 0  # noqa: E731
        found = {"at": str(found.get("at") or "")[:40], "new": count("new"), "updates": count("updates")}
        found = found if found["new"] or found["updates"] else None
    return {"last": float(last), "found": found}


def save_routine(**change) -> None:
    """Change the routine check's record: last (when it ran) or found (None once you've looked)."""
    rec = routine_record()
    rec.update(change)
    try:
        write_file_safely(_routine_file(), json.dumps(rec))
    except OSError as e:
        print(f"Couldn't save the routine check's record: {e}", flush=True)


def _sync_file():
    """Where the last sync's time is kept (for a schedule carried over from Sync automatically)."""
    return data_dir() / "sync.json"


def last_sync() -> float:
    """When the last sync started (yours or an automatic one), or 0."""
    try:
        data = read_json_file(_sync_file()) if storage.is_file(_sync_file()) else {}
    except (DataFileError, OSError):
        return 0.0
    last = data.get("last") if isinstance(data, dict) else None
    return float(last) if isinstance(last, (int, float)) and last > 0 else 0.0


def _when(stamp: str) -> float:
    """An ISO time (as now_iso writes it) as seconds, or 0."""
    from datetime import datetime
    try:
        return datetime.fromisoformat(stamp).timestamp()
    except (TypeError, ValueError):
        return 0.0


def _record_sync() -> None:
    """Note that a sync ran now."""
    try:
        write_file_safely(_sync_file(), json.dumps({"last": time.time()}))
    except OSError:
        pass


class Schedule:
    """The routine check (issue #113), while Hoard is open: every routine_hours after the last one. It reads the
    stores that can be read without you (Payhip is left out), checks your downloads and checks for updates, then
    asks you which of what it found to download. Only once setup is done, never while another job runs, and not
    while offline (it tries again later, without marking your stores as unreachable)."""

    def __init__(self, cfg: dict, jobs: "Jobs"):
        self.cfg, self.jobs = cfg, jobs
        self.not_before = time.time() + FIRST_WAIT

    def stores(self) -> list[str]:
        """The stores the routine check reads: those switched on, but Payhip (which needs you there for its bot
        check)."""
        return [s for s in STORES if self.cfg[s].get("enabled", True) and s not in UNATTENDED and policy.online(s)]

    def _downloaded(self) -> bool:
        """Has anything been downloaded yet (a store's records in the downloads folder)?"""
        from .config import root_dir
        from .downloader import STORE_DIRS
        root = root_dir(self.cfg)
        return any((root / d / "_manifest.json").is_file() for d in STORE_DIRS.values())

    def due(self, now: float | None = None) -> bool:
        """Is the routine check due: on, set up, nothing running, and long enough since it last ran, with something to
        check?"""
        now = time.time() if now is None else now
        hours = routine_hours(self.cfg)
        return bool(hours and self.cfg.get("setup_done") and now >= self.not_before and not self.jobs.state["running"]
                    and now - routine_record()["last"] >= hours * 3600 and (self.stores() or self._downloaded()))

    def tick(self, now: float | None = None) -> bool:
        """Start the routine check if it's due. True when it started."""
        now = time.time() if now is None else now
        if not self.due(now):
            return False
        stores = self.stores()
        if stores and not any(reachable(s) for s in stores):
            self.not_before = now + OFFLINE_RETRY
            return False
        started = self.jobs.start("routine", stores, scheduled=True, queue=False) == "started"
        if started:
            print(f"Routine check ({', '.join(STORES[s]['label'] for s in stores) or 'your downloads'})", flush=True)
        return started

    def register(self, scheduler: Scheduler, stop: threading.Event | None = None) -> None:
        """Let the shared scheduler decide when to check this routine's due time."""
        scheduler.add("routine-check", "Routine check", lambda context: None if stop is not None and stop.is_set() else self.tick(),
                      priority=ROUTINE, delay=60, every=60)


MAX_SKIP = 5000   # products you chose to always skip


def download_skip(cfg: dict) -> set[str]:
    """The products you chose to always skip when downloading (issue #107), by tag key. A download of products you
    choose by name still gets them."""
    keys = storage.current_references("config.json", cfg).get("download_skip")
    return {k for k in keys[:MAX_SKIP] if isinstance(k, str) and 0 < len(k) <= 400} if isinstance(keys, list) else set()


# ----------------------------------------------------------------------------- background jobs

TASK_NAMES = {"refresh": "Refresh", "quick-refresh": "Quick refresh", "sync": "Sync", "download": "Download", "check-updates": "Check for updates",
              "login": "Sign in", "logout": "Sign out", "install-browser": "Install Hoard's browser",
              "verify": "Check downloads", "add-local": "Add to Local", "move": "Move to another library folder",
              "rescan-local": "Rescan in Local", "remove-local": "Take out of Local",
              "delete-files": "Delete downloaded files", "routine": "Routine check", "project": "Projects",
              "wishlists": "Read wishlists", "quick-wishlist": "Quick refresh", "links": "Add products by link", "free": "Get the free ones", "list-files": "See what's in it", "konoasset": "Bring in from KonoAsset", "bblm": "Bring in from BB's Library Manager"}
MAX_QUEUE = 50       # jobs waiting at once
FREE_MOST = 100      # products Get the free ones takes at once (api/sets.py, _free)
MAX_HISTORY = 60     # finished jobs kept in the Tasks tab (tasks.json)
MAX_TRAIL = 400      # lines kept of each job's progress
# Issue #475: a task's own count, in what it says ("Booth: item 7 of 40", "Product pages, 3 of 12"), and how long
# it's gone at before it's said how long is left (PACE_AFTER seconds, PACE_SEEN steps of it). With nothing counted for
# PACE_STILL seconds (or four steps' time), it's waiting (a store slowing Hoard down, a big file): its message says why.
COUNTED = re.compile(r"(\d[\d,]*) of (\d[\d,]*)")
PACE_AFTER, PACE_SEEN, PACE_STILL = 3.0, 2, 30.0
FORCE_AFTER = 20.0   # seconds after Stop before a store browser that stopped answering is ended
WATCH_INTERVAL = 15.0  # scheduler cadence; one cheap progress check, never a polling thread
STUCK_AFTER = 300.0  # seconds without any progress before a job's whereabouts are written to Hoard's log
WATCHED = ("download", "check-updates", "sync", "refresh", "quick-refresh", "verify", "routine")   # jobs that never wait on you (sign-ins do)
# What's still waiting when Hoard closed is started again when it opens: what reads, downloads or adds. What deletes or
# takes out (files, Local's products, a project), signs in or out, moves your library or changes a project (its
# packages, Git's pull and push) was confirmed then, not now: it isn't started again, and Tasks says so.
RESUMED = {"refresh", "quick-refresh", "sync", "download", "check-updates", "verify", "routine", "wishlists",
           "quick-wishlist", "list-files", "add-local", "rescan-local"}
RESUMED_PROJECT = {"backup", "refresh", "git-fetch"}   # (a Projects task's "op")
# The tasks that reach a store online: a store Hoard no longer reaches (stores/policy.py) is left out of each of them,
# however it was asked for (the pages, the command line, the routine check, one waiting from before). Not logout: for
# such a store it only deletes Hoard's saved sign-in on this computer, never asking the store (browser.sign_out).
ONLINE_TASKS = {"refresh", "quick-refresh", "sync", "download", "check-updates", "login", "wishlists",
                "quick-wishlist", "links", "free", "list-files", "routine"}


def closed_message(label: str) -> str:
    """What's said when the store's window was closed (or its browser went away) while Hoard was reading it, rather
    than Playwright's "Target page, context or browser has been closed"."""
    return (f"{label}'s window was closed before Hoard finished reading it. Choose Refresh to read it again, and leave "
            f"the window open until Hoard says it's done.")


def blocked_message(store: str, label: str, error: Exception, wishlists: bool = False) -> str:
    """What's said when a store's bot check (Payhip's is Cloudflare's) didn't let Hoard's browser in. First, signing in
    again: its window is the browser's own, which nothing drives, so you pass the check there yourself, and Hoard reads
    the store straight after you close it. Then your own browser for sign-ins, and the pages saved in your browser."""
    why = ("its window was closed before the check let Hoard in" if isinstance(error, CheckWindowClosed)
           else str(error) or "a bot check")
    importing = (" Or import your library: open it in your usual browser, scroll to the bottom, press Ctrl+S and save "
                 "it as \"Webpage, Single File\" (each page of it, and for Payhip each shop's), then choose Import pages "
                 "here.") if store in IMPORTABLE and not wishlists else ""
    if isinstance(error, StoreBlocked):   # Cloudflare's "Sorry, you have been blocked": nothing to pass, nor to wait for
        said = ", ".join(x for x in (f"Cloudflare error {error.code}" if error.code else "Cloudflare",
                                     f"Ray ID {error.ray}" if error.ray else "") if x)
        if error.code == "1015":   # (too many requests: for a while)
            return f"{label} is limiting how often its website is read ({said}). Try again in an hour or so." + importing
        own = (" or save your wishlist pages from your own browser and choose Import saved pages in Wishlists."
               if wishlists else "")
        return (f"{label}'s website blocked Hoard's browser ({said}). There's no check to pass: the block is set on "
                f"{label}'s side, and Hoard won't try to get round it." + (own or importing or
                f" Open {label} in your usual browser instead."))
    if not getattr(error, "check", True):   # (refused for now, with no check to pass: busy, or down)
        return f"{label} refused Hoard's browser for now ({why}). Try again later." + importing
    first = (f"{label}'s check didn't let Hoard's browser in ({why}). Choose Sign in on its row in Stores: pass the "
             f"check in the window that opens, sign in if it asks, then close the window, and Hoard reads {label} "
             f"straight away. If the check still won't let you through, choose a browser you use (Microsoft Edge, "
             f"Chrome...) in Settings, under Browser for store sign-ins, and sign in again")
    if wishlists:
        return first + ", or save your wishlist pages from your own browser and choose Import saved pages in Wishlists."
    return first + "." + importing


# How a finished job went, in the Tasks tab. Partly done: it finished, but a store couldn't be read or a file
# couldn't be downloaded.
OUTCOMES = ("done", "partial", "failed", "stopped")


def plural(n: int, word: str) -> str:
    """A count with its word, made plural when it isn't one (3 products)."""
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def _names(stores: list[str]) -> str:
    """Store names for a message: "Booth", "Booth and Gumroad", "Booth, Gumroad and Payhip"."""
    labels = [STORES[s]["label"] for s in stores if s in STORES]
    return " and ".join(labels) if len(labels) < 3 else ", ".join(labels[:-1]) + " and " + labels[-1]


def tasks_file():
    """Where the Tasks window's finished tasks are kept between runs."""
    return data_dir() / "tasks.json"


def project_tasks_file():
    """Projects' finished tasks: their lane's own file (see Jobs)."""
    return data_dir() / "project-tasks.json"


PROJECTS = "projects"   # Projects' lane: its tasks run on a thread of their own, never waiting behind a sync or download
SIDE = "side"           # small tasks, beside the main lane's when they don't get in its way (issue #403)
STORE = "store"         # reading a store or signing in to it, beside a download from another one


def store_tasks_file():
    """The store lane's finished tasks: its own file, as the side lane's are (see Jobs)."""
    return data_dir() / "store-tasks.json"


def side_tasks_file():
    """The side lane's finished tasks: its own file, as Projects' are (see Jobs)."""
    return data_dir() / "side-tasks.json"


# Issue #403: the small tasks that can run beside the main lane's (a download, a store read): reading a product's list
# of files, Local's tasks, deleting downloaded files and checking downloads. Each goes there only while it doesn't
# clash with what the main lane is running (claims), and waits in the main lane's queue as before when it does.
SIDE_TASKS = frozenset({"list-files", "add-local", "konoasset", "bblm", "rescan-local", "remove-local", "delete-files", "verify"})
# Reading a store's library or wishlists, or signing in or out, waited for a whole download to end though it was from
# another store: while the main lane runs one, these run in the store lane beside it when they don't clash with it.
STORE_TASKS = frozenset({"refresh", "quick-refresh", "login", "logout", "wishlists", "quick-wishlist", "links"})
EVERY_STORE = "store:*"


def claims(spec: dict | None) -> frozenset:
    """What a task uses, that another running at the same time mustn't (issue #403): each store it reads from or signs
    in to ("store:<name>", or EVERY_STORE), "downloads" (the store products' download folders and records), "local"
    (Local's), "library" (the library list) and "browser" (the store browser Hoard runs). One that isn't known here
    uses all of them."""
    if not spec:
        return frozenset()
    task = spec.get("task")
    stores = [x for x in (spec.get("stores") or []) if isinstance(x, str)]
    store = {EVERY_STORE} if not stores or "all" in stores else {f"store:{x}" for x in stores}
    if task == "list-files":
        return frozenset(store)
    if task in ("add-local", "konoasset", "bblm", "rescan-local", "remove-local"):
        return frozenset({"local"})
    if task in ("verify", "delete-files"):
        return frozenset({"downloads", "local"})
    if task == "project":
        return frozenset()   # (Projects' own lane, beside every other, as before)
    if task in ("download", "check-updates"):
        return frozenset(store | {"downloads"})
    if task == "free":   # (it asks the store for them, then reads its library again)
        return frozenset(store | {"downloads", "library"})
    if task in ("refresh", "quick-refresh", "login", "logout", "wishlists", "quick-wishlist", "links"):
        return frozenset(store | {"library"})
    if task == "install-browser":
        return frozenset({EVERY_STORE, "browser"})
    return frozenset(store | {"downloads", "local", "library", "browser"})   # (a sync, the routine check, a move...)


def clash(a: frozenset, b: frozenset) -> bool:
    """Whether two tasks' claims get in each other's way: something both use (every store's taking in any store)."""
    if a & b:
        return True
    return (EVERY_STORE in a and any(x.startswith("store:") for x in b)) or \
        (EVERY_STORE in b and any(x.startswith("store:") for x in a))


PROJECT_WORK = {"auto-update": "Keep {0} up to date", "create": "Make {0}", "change": "Change {0}'s packages", "preload": "Put products in {0}",
                "backup": "Back up {0}", "refresh": "Refresh the repositories", "move-backups": "Move {0}",
                "delete": "Delete {0} from this computer", "git-fetch": "Fetch {0}", "git-pull": "Pull {0}",
                "git-push": "Push {0}", "git-clone": "Get {0} from its Git address", "from-backup": "Make {0} from a backup", "unity-6": "Move {0} to Unity 6",
                "take-out": "Take a product out of {0}"}   # (issues #386 and #378)


def describe_job(task: str, stores: list[str], only: str | None = None, keys: list | None = None,
                 scheduled: bool = False, project: dict | None = None) -> str:
    """What a job does, in a few words: "Download: Booth, Gumroad (3 items)"."""
    if task == "project" and project:
        words = PROJECT_WORK.get(project.get("op"), "Projects")
        return "Projects: " + words.replace("{0}", str(project.get("name") or "a project")[:100])
    names = ("every store" if stores == ["all"] else
             ", ".join(STORES[s]["label"] for s in stores if s in STORES)) if stores else ""
    extra = [f"{len(keys)} {'item' if len(keys) == 1 else 'items'}"] if keys else []
    extra += [f'"{only}"'] if only else []
    extra += ["automatic"] if scheduled else []
    return (TASK_NAMES.get(task, task) + (f": {names}" if names else "")
            + (f" ({', '.join(extra)})" if extra else ""))


def _paused_in_hoard() -> str:
    """Where Hoard's own code is paused, waiting on a store's browser. Playwright runs its side in a greenlet, so a job
    waiting on the browser shows only Playwright's event loop as the thread's stack; the call that's waiting is in
    the greenlet the job's code is paused in. Empty when there's none."""
    try:
        import gc
        import greenlet
    except ImportError:
        return ""
    here = str(Path(__file__).resolve().parent)
    out = []
    for g in gc.get_objects():
        try:
            frame = g.gr_frame if isinstance(g, greenlet.greenlet) else None
        except Exception:
            continue
        if frame is None:
            continue
        stack = traceback.extract_stack(frame)
        if any(str(Path(f.filename).resolve().parent) == here for f in stack):
            out.append("".join(traceback.format_list(stack)))
    return "".join(f"Waiting in:\n{s}" for s in out)


class Jobs:
    """Background work, one job at a time: refreshing stores, signing in and out, downloading. A job started while
    another runs waits in a queue and starts when its turn comes (issue #49); finished jobs are kept, with their
    progress, for the Tasks tab.

    Projects' tasks (changing a project's packages, making one, backing one up) have a lane of their own: a second
    Jobs, lane PROJECTS, with its own queue, thread and finished tasks, so they never wait behind a sync or a
    download, and a sync never waits behind them. Its Stop never touches the store browsers, which aren't its own."""

    def __init__(self, cfg: dict, lib: Library, on_download_done=None, lane: str = "main", scheduler=None):
        """No job is running at first. on_download_done is called after every download job."""
        self.cfg, self.lib = cfg, lib
        self.scheduler = scheduler or Scheduler(persistent=False)
        self.lane = lane
        self._prefix = {PROJECTS: "p", SIDE: "s", STORE: "t"}.get(lane, "")   # (its jobs' ids, told apart from the main lane's)
        self.sides: list["Jobs"] = []     # the main lane's side and store lanes, for what can run beside it (#403)
        self.peers: list["Jobs"] = []     # the lanes whose running task one of this lane's mustn't clash with
        self.gate = threading.Lock()      # (shared with the peers: what's running is looked at, and changed, one at a time)
        self.on_download_done = on_download_done or (lambda: None)
        self.find_choices = None   # how many new products and updates there are to download (the server sets it)
        self.project_runner = None   # Projects' work (hoard/vpm/api.py: the server sets it)
        self.on_found = None   # the routine check found more to download than before (told as news: _news("found"), #457)
        self.on_news = None    # (kind, what): news for notifications through Apprise (issue #230: hoard/alerts.py)
        self._spec: dict | None = None   # what the running job was started with, to start an automatic one again
        self._made_way = False   # the running automatic job was stopped for one of yours (issue #110)
        self._forced = False     # Force stop was chosen for the running job
        self._sign_in = None     # the sign-in window open now, for Force stop to close
        self.busy = threading.Lock()
        self._held: frozenset | None = None   # what this lane's runner is held for, when it isn't a task (held)
        self.stop = threading.Event()
        self.pending_link: str | None = None   # a sign-in link from an email, for the open sign-in window
        self.state = {"running": False, "task": None, "store": None, "message": "", "error": None,
                      "log": [], "report": None, "sync": False, "scheduled": False, "diagnostic": None,
                      "queue": [], "job_id": None, "transfer": None, "partial": None, "pace": None,
                      "nth": 0}   # (how many of STORE_TASKS it has started: one that began and ended between looks is seen)
        self._queue: list[dict] = []        # jobs waiting their turn, oldest first
        self._qlock = threading.Lock()      # the queue, and taking the runner from it
        self._current: dict | None = None
        self._trail: list[str] = []         # the running job's progress, line by line
        self._pace: dict | None = None      # the running job's count, as pace() last saw it (issue #475)
        self._pace_lock = threading.Lock()  # (pace() is asked by each page's requests, at once)
        self._job_thread: int | None = None   # the running job's thread, to say where it is when it's stuck
        self._moved = time.monotonic()      # when the running job last said anything
        self._ids = 0
        self.history: list[dict] = self._load_history()
        self.listed: dict[str, dict] = {}   # what products have, read to choose from (issue #225): by tag key
        self._restore_queue()

    def _restore_queue(self) -> None:
        """Restore waiting intents, but let serve() start them after all services are ready."""
        if not self.scheduler.persistent:
            return
        path = data_dir() / "job-queue.json"
        raw = storage.read_document(path) if storage.exists(path) else {}
        entries = raw.get(self.lane, []) if isinstance(raw, dict) else []
        if not isinstance(entries, list):
            return
        left: list[dict] = []   # what isn't started again (RESUMED)
        for entry in entries[:MAX_QUEUE]:
            if not isinstance(entry, dict) or not isinstance(entry.get("task"), str) or entry["task"] not in TASK_NAMES:
                continue
            stores = entry.get("stores")
            if not isinstance(stores, list) or any(not isinstance(store, str) or store not in STORES and store != "all" for store in stores):
                continue
            if entry["task"] in ONLINE_TASKS and stores:   # (a store Hoard no longer reaches: left out, stores/policy.py)
                if not policy.online_stores(stores):
                    continue   # (for it alone: never started again)
                entry = {**entry, "stores": policy.online_stores(stores)}
                stores = entry["stores"]
            if any(entry.get(k) is not None and not isinstance(entry[k], list) for k in ("keys", "items")):
                continue
            if any(entry.get(k) is not None and not isinstance(entry[k], dict) for k in ("local", "move", "files", "chosen", "project", "backup")):
                continue
            if entry.get("only") is not None and not isinstance(entry["only"], str):
                continue
            self._ids += 1
            spec = {k: entry.get(k) for k in ("task", "stores", "skip_imported", "only", "scheduled", "keys", "items",
                                             "local", "move", "files", "chosen", "project", "backup")}
            spec["skip_imported"], spec["scheduled"] = spec.get("skip_imported") is True, spec.get("scheduled") is True
            spec["then_refresh"] = entry.get("then_refresh") is not False   # (all start() gives one, so it's compared as one)
            job = {**spec, "id": f"{self._prefix}q{self._ids}", "lane": self.lane, "queued": entry.get("queued") or now_iso(),
                   "label": describe_job(spec["task"], stores, spec.get("only"), spec.get("keys"),
                                         spec.get("scheduled"), spec.get("project"))}
            if spec["task"] in RESUMED or (spec["task"] == "project" and (spec.get("project") or {}).get("op") in RESUMED_PROJECT):
                self._queue.append(job)
            else:
                left.append(job)
        if left:   # (in Tasks, so it's asked for again, not done unasked)
            for job in left:
                self.history.append({"id": job["id"], "task": job["task"], "label": job["label"], "stores": job["stores"],
                                     "started": "", "ended": now_iso(), "outcome": "stopped", "report": None, "log": [],
                                     "message": "Not started again when Hoard opened: it changes or takes things away, "
                                                "so it's done only when you ask for it again."})
            del self.history[:-MAX_HISTORY]
            try:
                write_file_safely(self._history_file(), json.dumps({"history": self.history}, ensure_ascii=False))
            except OSError as e:
                print(f"Couldn't save the task log: {e}", flush=True)
        self._publish_queue()

    def _history_file(self):
        """Where this lane's finished tasks are kept (Projects' and the side lane's apart from the rest)."""
        return {PROJECTS: project_tasks_file, SIDE: side_tasks_file, STORE: store_tasks_file}.get(self.lane, tasks_file)()

    def _counted(self, **counts: int) -> None:
        """What a task did, in numbers alone, kept with its report for its news (issue #342: "Add to Local: done"
        didn't say how many). Never a product's name: the news is sent to other services (alerts.task_text)."""
        report = self.state.get("report") if isinstance(self.state.get("report"), dict) else {}
        kept = {k: v for k, v in counts.items() if isinstance(v, int) and not isinstance(v, bool) and v >= 0}
        self.state["report"] = {**report, "counts": {**(report.get("counts") or {}), **kept}}

    STORE_PAGES_A_STEP = 8   # products' pages read in each step of the background reader, at each store's own pace
    # tasks that read no store (nor sign in to one): the background reader reads every store's pages beside them
    NO_STORE_TASKS = frozenset({"install-browser", "verify", "add-local", "konoasset", "bblm", "move", "project", "rescan-local",
                                "remove-local", "delete-files"})

    def read_store_pages_later(self) -> None:
        """Issue #311: the products' own pages a refresh didn't reach (their creators' tags, and whether they're for
        adults, which Booth and Jinxxy say only there), read in the background after it: a few at a time at the
        store's own pace, each store beside the others, until each has been read once. A refresh reads at most
        STORE_TAG_PAGES of each store's, so a library of hundreds took as many refreshes again, and until then most of
        its products for adults weren't blurred, nor did their sets' links ask a viewer's age. It carries on while a
        task of yours runs, but not with the stores it uses (they wait for it: _stores_in_use). In Tasks, with Pause
        and Stop; off with the creators' tags (Settings)."""
        from .scheduler import MAINTENANCE
        if not self.cfg.get("store_tags", True):
            return
        self.scheduler.add("store-pages", "Reading products' pages", self._store_pages_step, priority=MAINTENANCE,
                           delay=5, durable=False, beside=True)
        self.scheduler.wake("store-pages")   # (one that had finished, after an earlier refresh)

    def _stores_in_use(self) -> set:
        """The stores the task running now reads from or signs in to (all of them, for one that says none, or all),
        whose pages the background reader leaves until it's done; in the lanes beside this one too."""
        used = set()
        for lane in (self, *self.peers):
            job = lane._current if lane.state.get("running") else None
            if not job or job.get("task") in self.NO_STORE_TASKS:
                continue
            stores = [s for s in (job.get("stores") or []) if isinstance(s, str)]
            used |= set(STORES) if not stores or "all" in stores else set(stores)
        return used

    def _store_pages_step(self, context):
        """A few of each store's products' pages, the stores side by side (each at its own pace: they're different
        sites), then the next step; done once none is waiting (one whose page couldn't be read is tried again with the
        store's next refresh, so a page gone for good never keeps this going)."""
        from concurrent.futures import ThreadPoolExecutor
        from .library import store_pages_waiting, store_tags_from_pages
        from .scheduler import Again
        from .wishlists import TAGGED_STORES, read_store_page, store_pages
        if not self.cfg.get("store_tags", True):
            return None
        waiting = [s for s in TAGGED_STORES if store_pages_waiting(self.lib, s)]
        if not waiting:
            return None
        free = [s for s in waiting if s not in self._stores_in_use()]
        if not free:
            return Again(15)   # (your task is reading those stores: they carry on once it's done)
        delay = float(self.cfg.get("request_delay", 0.8))

        def one(store: str) -> None:
            """This step's pages of one store, over one connection to it."""
            with store_pages():
                store_tags_from_pages(self.lib, store, read_store_page, lambda m: context.checkpoint(), delay=delay,
                                      limit=self.STORE_PAGES_A_STEP, enough=lambda: store in self._stores_in_use())
        if len(free) == 1:
            one(free[0])
        else:
            with ThreadPoolExecutor(max_workers=len(free), thread_name_prefix="hoard-store-pages") as pool:
                for done in [pool.submit(one, s) for s in free]:
                    done.result()   # (Stop, from Tasks: each stops before its next page, and so does this step)
        return Again(0)

    def _set(self, **kw):
        """Update the job state the page polls (and note each new message in the running job's progress)."""
        message = kw.get("message")
        if message:
            self._moved = time.monotonic()
        if message and message != self.state.get("message") and self._current is not None:
            self._trail.append(str(message)[:500])
            del self._trail[:-MAX_TRAIL]
        self.state.update(kw)

    # ---- the queue (issue #49)

    def start(self, task: str, stores: list[str], skip_imported: bool = False, only: str | None = None,
              scheduled: bool = False, keys: list[str] | None = None, queue: bool = True,
              items: list[str] | None = None, local: dict | None = None, move: dict | None = None,
              files: dict | None = None, chosen: dict | None = None, project: dict | None = None,
              then_refresh: bool = True, backup: dict | None = None) -> str | None:
        """Start a job in the background, or when one is running, queue it to start after (and after anything
        already waiting). Returns "started", "queued", or None: not started, because something is running and
        queue is False, the same job is already waiting, or the queue is full. items: the library items (by key) a
        download is for, when it's for chosen ones, so it can go straight to them. files: what a rescan, a take-out
        of Local or a deletion of downloaded files is for, when it waits its turn. chosen: of a download, the files
        chosen of each product ({tag_key: [file names]}) when you left some out. then_refresh: a sign-in reads the
        store once its window is closed (the setup assistant's don't: Finish reads every store, issue #373). backup: of
        a sign-out, the backup made just before it ({"name", "hidden"}: api/stores.py), which the store's row then
        points to. A store
        Hoard no longer reaches (stores/policy.py) is left out of an online task; one that was for it alone isn't
        started (None)."""
        if task in ONLINE_TASKS and stores and not policy.online_stores(stores):
            return None
        stores = policy.online_stores(stores) if task in ONLINE_TASKS else stores
        spec = {"task": task, "stores": list(stores), "skip_imported": skip_imported, "only": only,
                "scheduled": scheduled, "keys": list(keys) if keys else None, "items": list(items) if items else None,
                "local": dict(local) if local else None, "move": dict(move) if move else None,
                "files": dict(files) if files else None, "chosen": dict(chosen) if chosen else None,
                "project": dict(project) if project else None, "then_refresh": bool(then_refresh),
                "backup": dict(backup) if isinstance(backup, dict) else None}
        # a small task, or one with another store, beside what the main lane runs, when it doesn't get in its way (issue
        # #403); one that does waits its turn here, as every task did before
        beside = [lane for lane in self.sides if lane.takes(task, self.state["running"])]
        if beside and not clash(claims(spec), self.running_claims()):
            for lane in beside:
                if lane.free_for(spec) and lane._take(spec, False):
                    return "started"
            if task in SIDE_TASKS:
                return beside[0]._take(spec, queue)
        return self._take(spec, queue)

    def takes(self, task: str, main_busy: bool) -> bool:
        """Whether this lane is one a task can run in beside the main lane's: the side lane, any small one; the store
        lane, reading or signing in to a store while the main lane is busy (with nothing running it's the main lane's,
        as ever), and a product's list of files, so one never waits behind a check of every download."""
        return task in SIDE_TASKS if self.lane == SIDE else (task in STORE_TASKS and main_busy) or task == "list-files"

    def free_for(self, spec: dict) -> bool:
        """Whether this lane could start spec at once: nothing runs or waits in it, and nothing running beside it
        would get in the way."""
        with self.gate:
            return not self._queue and not self.busy.locked() and not self._clashes(spec)

    def running_claims(self) -> frozenset:
        """What this lane's running task uses (claims), or nothing while none runs. Its runner held for something
        that isn't a task uses what it said it does (held), or everything."""
        if self.state.get("running"):
            return claims(self._spec)
        if not self.busy.locked():
            return frozenset()
        return claims({"task": None}) if self._held is None else self._held

    @contextlib.contextmanager
    def held(self, uses: frozenset):
        """This lane's runner held for short work that isn't a task and uses only these (claims): the catalog written
        again, the Local sync folder's look, a download's files deleted there and then. Gives True, or False when
        something here, or a task in a lane beside it, is in the way. Meanwhile a task that uses none of it starts in
        another lane as ever, rather than waiting for this to end, and one that does starts once it has."""
        if not self.busy.acquire(blocking=False):
            yield False
            return
        with self.gate:
            free = not any(clash(uses, peer.running_claims()) for peer in self.peers)
            self._held = uses if free else None
        try:
            yield free
        finally:
            with self.gate:
                self._held = None
            self.busy.release()
            for peer in self.peers:
                peer.kick()
            self.kick()

    def _clashes(self, spec: dict) -> bool:
        """Whether spec would get in the way of a peer lane's running task (call with the gate held)."""
        mine = claims(spec)
        return any(clash(mine, peer.running_claims()) for peer in self.peers)

    def _take(self, spec: dict, queue: bool) -> str | None:
        """start's work in this lane: spec run now, or queued behind what's waiting (or what it would clash with)."""
        task, stores, only, keys, scheduled, project = (spec["task"], spec["stores"], spec["only"], spec["keys"],
                                                         spec["scheduled"], spec["project"])
        with self._qlock:
            if not self._queue and self.busy.acquire(blocking=False):
                with self.gate:
                    if not self._clashes(spec):
                        self._launch(spec)
                        return "started"
                self.busy.release()   # (a peer lane's task uses what this one needs: it waits its turn)
            same = [q for q in self._queue if all(q.get(k) == spec[k] for k in spec)]
            if not queue or same or len(self._queue) >= MAX_QUEUE:
                return None
            self._ids += 1
            entry = {**spec, "id": f"{self._prefix}q{self._ids}", "lane": self.lane, "label": describe_job(task, stores, only, keys, scheduled, project),
                     "queued": now_iso()}
            # issue #110: yours go ahead of automatic ones waiting, and an automatic one running makes way for it
            ahead = next((n for n, q in enumerate(self._queue) if q.get("scheduled")), len(self._queue))
            self._queue.insert(len(self._queue) if scheduled else ahead, entry)
            make_way = not scheduled and self.state.get("scheduled") and self.state.get("running")
            if make_way and self._spec and not any(q.get("scheduled") and q["task"] == self._spec["task"] for q in self._queue):
                self._ids += 1   # it starts again after yours (what it had done is kept; a file part way resumes)
                self._queue.append({**self._spec, "id": f"{self._prefix}q{self._ids}", "lane": self.lane, "queued": now_iso(),
                                    "label": describe_job(self._spec["task"], self._spec["stores"], scheduled=True)})
            self._publish_queue()
        if make_way:
            self.make_way()
        self.kick()   # the running job may have finished meanwhile
        for peer in self.peers:   # (and one of a peer lane's, that waited while this lane's runner was held to look)
            peer.kick()
        return "queued"

    def make_way(self) -> None:
        """Stop the automatic job that's running, safely, so the job you started goes first (issue #110). It says
        so in Tasks, and waits its turn after yours."""
        if not self.state.get("scheduled"):
            return
        self._made_way = True   # first: a quick job can be over as soon as it's stopped
        if self.cancel():
            self._set(message="Making way for your task. This will carry on after it")
        else:
            self._made_way = False

    def kick(self, peers: bool = True) -> None:
        """Start the next waiting job, if nothing is running and it doesn't clash with a peer lane's running one.
        (Called whenever the runner is let go, here or in a peer lane.)"""
        backed_off = False
        with self._qlock:
            if self.scheduler.closed:
                return
            if self._queue and self.busy.acquire(blocking=False):
                with self.gate:
                    if not self._clashes(self._queue[0]):
                        spec = self._queue.pop(0)
                        self._keep_queue()   # (written down without it before it starts, so it's never started twice)
                        try:
                            self._launch(spec)
                        finally:   # (shown as waiting until it's running: a page never finds it in neither, and gives it up)
                            self._show_queue()
                        return
                self.busy.release()   # (it starts when the peer's task that uses the same is done)
                backed_off = True
        if backed_off and peers:   # a peer lane that backed off at the same moment, seeing this one's runner held to
            for peer in self.peers:   # look, tries again now it's let go (once: it never calls back here)
                peer.kick(peers=False)

    def remove(self, job_id: str) -> bool:
        """Take a waiting job off the queue. False when it isn't waiting (it may have started)."""
        with self._qlock:
            before = len(self._queue)
            self._queue = [q for q in self._queue if q["id"] != job_id]
            self._publish_queue()
            return len(self._queue) != before

    def clear_queue(self) -> int:
        """Take every waiting task off the queue; returns how many there were."""
        with self._qlock:
            n, self._queue = len(self._queue), []
            self._publish_queue()
            return n

    def _publish_queue(self) -> None:
        """What's waiting has changed: shown to the pages, and written down for the next time Hoard opens."""
        self._show_queue()
        self._keep_queue()

    def _show_queue(self) -> None:
        """What's waiting, as the pages show it."""
        self.state["queue"] = [{"id": q["id"], "task": q["task"], "label": q["label"], "queued": q["queued"], "lane": self.lane}
                               for q in self._queue]

    def _keep_queue(self) -> None:
        """What's waiting, written down for the next time Hoard opens."""
        if self.scheduler.persistent:
            path = data_dir() / "job-queue.json"
            with storage.metadata_lock:
                data = storage.read_document(path) if storage.exists(path) else {}
                data = data if isinstance(data, dict) else {}
                data[self.lane] = self._queue
                storage.write_document(path, json.dumps(data))

    def _launch(self, spec: dict) -> None:
        """Run spec now (the runner is already taken). If it can't even start, the runner is let go again, so one job
        that fails to start never leaves every later one waiting behind it."""
        try:
            self._start(spec)
        except BaseException:
            self._current = None
            self.state.update(running=False, task=None, job_id=None)
            self.busy.release()
            raise

    def _start(self, spec: dict) -> None:
        """Start spec's job on a thread of its own (see _launch)."""
        task, stores, only, keys = spec["task"], spec["stores"], spec.get("only"), spec.get("keys")
        items = spec.get("items")
        self._spec = dict(spec)
        skip_imported, scheduled = spec.get("skip_imported", False), spec.get("scheduled", False)
        self._ids += 1
        self._current = {"id": f"{self._prefix}j{self._ids}", "task": task, "stores": stores, "lane": self.lane,
                         "label": describe_job(task, stores, only, keys, scheduled, spec.get("project")),
                         "started": now_iso()}
        self._trail = []
        self.stop.clear()
        self._forced = False   # (a Force stop that came as the last job ended isn't this one's)
        self.state["nth"] += task in STORE_TASKS
        self.state.update(error=None, partial=None, log=[], report=None, diagnostic=None, scheduled=scheduled, message="",
                          transfer=None, reason=None,
                          job_id=self._current["id"], job_label=self._current["label"])
        if task == "download":
            target = lambda s: self._download(s, only, keys, items=items, chosen=spec.get("chosen"))  # noqa: E731
        elif task == "check-updates":
            target = lambda s: self._download(s, only, keys, check=True, items=items)  # noqa: E731
        elif task == "list-files":
            target = lambda s: self._download(s, only, keys, check=True, items=items, listing=True)  # noqa: E731
        elif task == "sync":
            target = self._sync
        elif task == "install-browser":
            target = self._install_browser
        elif task == "verify":
            target = self._verify
        elif task == "routine":
            target = self._routine
        elif task == "add-local":
            target = lambda s: self._add_local(spec.get("local") or {})  # noqa: E731
        elif task == "konoasset":
            target = lambda s: self._konoasset(spec.get("local") or {})  # noqa: E731
        elif task == "bblm":
            target = lambda s: self._bblm(spec.get("local") or {})  # noqa: E731
        elif task == "move":
            target = lambda s: self._move(spec.get("move") or {})  # noqa: E731
        elif task == "project":
            target = lambda s: self._project(spec.get("project") or {})  # noqa: E731
        elif task in ("rescan-local", "remove-local", "delete-files"):
            target = lambda s: self._files(task, spec.get("files") or {})  # noqa: E731
        elif task == "login":
            target = lambda s: self._login_then_refresh(s, refresh=spec.get("then_refresh", True))  # noqa: E731
        elif task == "logout":
            target = lambda s: self._logout(s, backup=spec.get("backup"))  # noqa: E731
        elif task == "wishlists":
            target = self._wishlists
        elif task == "quick-refresh":
            target = self._quick_refresh
        elif task == "quick-wishlist":
            target = lambda s: self._quick_wishlist(s, only or "")  # noqa: E731
        elif task == "links":   # (spec's "local": {"set": its id, "links": [...]}, issue #387)
            target = lambda s: self._links(s, spec.get("local") or {})  # noqa: E731
        elif task == "free":   # (spec's "local": {"set": its id, "products": [...]}: api/sets.py's Get the free ones)
            target = lambda s: self._free(s, spec.get("local") or {})  # noqa: E731
        else:
            target = lambda s: self._refresh(s, skip_imported)  # noqa: E731
        self.state["running"] = True   # before the thread starts, so a page asking straight away sees it
        self._moved = time.monotonic()
        job_id = self._current["id"]   # (taken now: a quick job can be over before the next line runs)
        self.scheduler.call(self._current["label"], lambda: self._wrap(target, stores),
                            priority=ROUTINE if scheduled else USER, foreground=not scheduled, cancel=self.stop.is_set)
        if task in WATCHED:
            self.scheduler.add(f"watch-{self.lane}-{job_id}", "Checking task progress", lambda context: self._watch_step(job_id),
                               delay=WATCH_INTERVAL, durable=False, visible=False, foreground=True, control=True)

    def _wrap(self, fn, stores):
        """Run a job, recording any error for the page, and always free the runner afterwards (then start the next
        waiting job)."""
        self._job_thread = threading.get_ident()
        set_lane(self.lane)   # (what this job says goes to its own lane's progress, not the other's)
        try:
            self._set(running=True)
            with stoppable(self.stop):   # (a wait in this job ends at once on Stop and Force stop: common.pause)
                from .scheduler import checkpoint
                checkpoint()
                if (self._spec or {}).get("task") in ONLINE_TASKS and stores:
                    stores = self._allowed_now(self._spec["task"], stores)
                    if stores is None:
                        return
                fn(stores)
        except Cancelled:   # stopped where the job itself doesn't catch it (a wait, say): it says so as it ends
            if not str(self.state.get("message") or "").startswith(("Stopped", "Force stopp")):
                self._set(message="Stopped.")
        except (ProfileBusy, SigninsUnprotected) as e:
            diagnostic = diagnostics.record_exception(e, area="job", task=self.state.get("task"),
                                                       store=self.state.get("store"), include_traceback=False)
            self._set(message=str(e), error=str(e), diagnostic=diagnostic)
        except Exception as e:
            if self._forced:   # (Force stop ended what it waited on: what that says is only its being ended)
                self._set(message="Stopped.")
                return
            why = browser_problem(e) or f"Stopped: {e}"
            diagnostic = diagnostics.record_exception(e, area="job", task=self.state.get("task"),
                                                       store=self.state.get("store"), include_traceback=True)
            self._set(message=why, error=why, diagnostic=diagnostic)
        finally:
            self._finish()
            with self.gate:   # (a peer lane looking at what runs here sees it end at once, not part way)
                self._set(running=False, task=None, store=None, scheduled=False, job_id=None, transfer=None)
            self.busy.release()
            for peer in self.peers:   # a task of a peer lane that waited for this one to end can start now
                peer.kick()
            self.kick()

    def _allowed_now(self, task: str, stores: list) -> list | None:
        """The stores an online task may still reach as it starts: the signed policy fetched first when it's due
        (capability_policy.py), then each store's capability for the task checked (stores/policy.py). Those it may
        not are left out, saying why; None (said too) when none is left."""
        from . import capability_policy
        capability_policy.refresh()
        kept = policy.stores_for(task, stores)
        for store in stores:
            if store not in kept:
                print(f"{STORES.get(store, {}).get('label', store)}: {policy.task_why_not(task, store)}", flush=True)
        if kept:
            return kept
        why = policy.task_why_not(task, stores[0])
        self._set(message=why, error=why)
        return None

    # ---- the Tasks tab: finished jobs

    def _finish(self) -> None:
        """Keep the job that just ended, with how it went and its progress, for the Tasks tab."""
        job = self._current
        if job is None:
            return
        st = self.state
        message = str(st.get("message") or "")
        if self._forced:   # Force stop: whatever it was doing when it ended (a closed browser, say) isn't a failure
            self._forced = self._made_way = False
            message = "Force stopped. " + message.removeprefix("Stopped.").removeprefix("Force stopping").strip()
            st["error"] = None
        if self._made_way:   # not stopped by you: it made way for your task, and carries on after it
            self._made_way = False
            message = "Made way for your task: it carries on after it. " + message.removeprefix("Stopped.").strip()
            st["error"] = None
        outcome = ("failed" if st.get("error") else "stopped" if message.startswith(("Stopped", "Made way", "Force stopped"))
                   else "partial" if st.get("partial") else "done")
        trail = self._trail + [line for line in (st.get("log") or []) if line not in self._trail]
        report = st.get("report") if isinstance(st.get("report"), dict) else None
        self.history.append({**job, "ended": now_iso(), "outcome": outcome, "message": message[:600],
                             "report": report, "log": [str(x)[:500] for x in trail][-MAX_TRAIL:]})
        del self.history[:-MAX_HISTORY]
        self._current = None   # (once it's in the history: a page that looks meanwhile finds it in one or the other)
        try:
            write_file_safely(self._history_file(), json.dumps({"history": self.history}, ensure_ascii=False))
        except OSError as e:
            print(f"Couldn't save the task log: {e}", flush=True)
        self._news("finished", self.history[-1])

    def _news(self, kind: str, what) -> None:
        """Pass news on for notifications (issue #230); whatever happens there never stops a task."""
        if self.on_news:
            try:
                self.on_news(kind, what)
            except Exception as e:  # noqa: BLE001
                print(f"Couldn't pass on a notification: {type(e).__name__}", flush=True)

    def _load_history(self) -> list[dict]:
        """The finished tasks kept from earlier runs, each checked as it's read."""
        try:
            raw = read_json_file(self._history_file()) if storage.is_file(self._history_file()) else {}
        except (DataFileError, OSError):
            return []
        out = []
        for h in (raw.get("history") if isinstance(raw, dict) and isinstance(raw.get("history"), list) else [])[-MAX_HISTORY:]:
            if not isinstance(h, dict) or h.get("task") not in TASK_NAMES:
                continue
            out.append({"id": str(h.get("id") or "")[:20], "task": h["task"], "label": str(h.get("label") or "")[:300],
                        "stores": [s for s in (h.get("stores") or []) if s in STORES or s == "all"] if isinstance(h.get("stores"), list) else [],
                        "started": str(h.get("started") or "")[:40], "ended": str(h.get("ended") or "")[:40],
                        "outcome": h.get("outcome") if h.get("outcome") in OUTCOMES else "done",
                        "message": str(h.get("message") or "")[:600],
                        "report": h.get("report") if isinstance(h.get("report"), dict) else None,
                        "log": [str(x)[:500] for x in h.get("log") or [] if isinstance(x, str)][-MAX_TRAIL:]
                        if isinstance(h.get("log"), list) else [], "lane": self.lane})
        return out

    def keys_of(self, task: str) -> set[str]:
        """The products the running job and the waiting ones of a task are for, by key: what's being read already."""
        with self._qlock:
            specs = [q for q in self._queue if q.get("task") == task]
            if self.state.get("running") and self._spec and self._spec.get("task") == task:
                specs.append(self._spec)
        return {k for s in specs for k in (s.get("keys") or ())}

    def waiting_keys_of(self, task: str) -> set[str]:
        """The products the waiting jobs of a task are for (not the running one's), by key: what's waiting its turn."""
        with self._qlock:
            return {k for q in self._queue if q.get("task") == task for k in (q.get("keys") or ())}

    def pace(self) -> dict | None:
        """Issue #475: how far the running task has got by its own count (its message's "7 of 40"), and about how long
        that count has left, from how fast it has gone since the count began: {"done", "total", "left" (seconds, or
        None: not known yet, or while it waits), "waiting" (nothing counted for a while)}. Worked out whenever the page
        asks how the task is going (and kept in its state as "pace"), so it follows every way a task says how far it
        has got. A new count (another store, another step, another total) starts again; a count that's finished,
        followed by something without one, is over. None with no count, and once the task has ended."""
        with self._pace_lock:
            return self._paced()

    def _paced(self) -> dict | None:
        """pace(), with its lock held."""
        now, said = time.monotonic(), str(self.state.get("message") or "")
        if not self.state.get("running"):
            self._pace = self.state["pace"] = None
            return None
        m, p = COUNTED.search(said), self._pace
        if m:
            n, total = int(m.group(1).replace(",", "")), int(m.group(2).replace(",", ""))
            step = (said[:m.start()].strip(), total, (self._current or {}).get("id"))
            if not p or p["step"] != step or n < p["n"] or n > total:
                p = self._pace = {"step": step, "n0": n, "t0": now, "n": n, "t": now, "total": total}
            elif n != p["n"]:
                p["n"], p["t"] = n, now
        elif p and (p["n"] >= p["total"] or p["step"][2] != (self._current or {}).get("id")):
            p = self._pace = None   # (that count is done: what's said now is the next thing)
        if not p:
            self.state["pace"] = None
            return None
        done, spent, since = p["n"] - p["n0"], p["t"] - p["t0"], now - p["t"]
        per = spent / done if done > 0 else None
        waiting = since > max(PACE_STILL, 4 * (per or 0))
        left = None
        if per is not None and done >= PACE_SEEN and spent >= PACE_AFTER and not waiting:
            left = round(max(0.0, (p["total"] - p["n"]) * per - since))
        self.state["pace"] = {"done": p["n"], "total": p["total"], "left": left, "waiting": waiting}
        return self.state["pace"]

    def tasks(self) -> dict:
        """The Tasks tab: what's running (with its progress so far), what's waiting, and what finished, newest first.
        Read in the order a task goes through them, so one that moves on meanwhile is never in none of them."""
        queue, current = list(self.state["queue"]), None
        job = self._current
        if self.state.get("running") and job:
            queue = [q for q in queue if q["id"] != (self._spec or {}).get("id")]   # (it started as this was read)
            current = {**job, "message": self.state.get("message") or "", "transfer": self.state.get("transfer"),
                       "pace": self.pace(),
                       "log": (self._trail + [x for x in (self.state.get("log") or []) if x not in self._trail])[-MAX_TRAIL:]}
        return {"current": current, "queue": queue, "history": list(reversed(self.history))}

    def clear_history(self) -> None:
        """Forget the finished tasks (Clear in Tasks)."""
        self.history = []
        try:
            self._history_file().unlink(missing_ok=True)
        except OSError:
            pass

    def open_link(self, url: str) -> str | None:
        """Open a link from an email (a sign-in or "is this you?" link) in the sign-in window that's open now.
        Returns None when it will open, or why it won't. Only links on that store's own site are accepted."""
        store = self.state.get("store")
        if not (self.state["running"] and self.state["task"] == "login" and store):
            return "Start signing in to the store first, then paste the link while its window is open."
        if not store_link(store, url):
            return f"That link isn't on {STORES[store]['label']}'s own site, so Hoard won't open it."
        self.pending_link = url
        return None

    def _install_browser(self, stores: list[str]) -> None:
        """Download Hoard's own browser, passing progress to the page."""
        if self._forced:
            return
        self._set(task="install-browser", message="Downloading Hoard's browser")
        lines: list[str] = []

        def progress(line: str) -> None:
            """A line from the browser's installer: shown, in the task's log, and in Hoard's log."""
            lines.append(line)
            del lines[:-40]
            self._set(message=line, log=lines[-20:])
            print(f"Installing the browser: {line}", flush=True)   # in Hoard's log too, for when it goes wrong
        try:
            install_browser(progress, stop=self.stop)
        except RuntimeError as e:   # already a plain explanation
            if self._forced:   # ended by Force stop, not by a failed download
                self._set(message="Stopped before Hoard's browser was installed. The install will start again next time.")
                return
            why = str(e)[:1].upper() + str(e)[1:]
            print(why, flush=True)
            # (and the installer's own words for it, for the setup assistant to show beside it: T-SETUP-1)
            self._set(message=why, error=why, reason=install_reason(lines), diagnostic=diagnostics.record_note(
                area="browser-install", task="install-browser", message=why))
            return
        self._set(message="Hoard's browser is installed.")

    def _quietly(self, line: str) -> None:
        """Progress shown on the page (and counted as moving), but not kept in the job's log."""
        self._moved = time.monotonic()
        self.state["message"] = line

    def _move(self, what: dict) -> None:
        """Move a downloaded product to another library folder (hoard/libraries.py). Stop stops it part way, leaving
        it where it was."""
        from .config import root_dir
        from .downloader import move_product

        moved = []   # set once the move has gone through: a Stop after that can't undo it, so it lets it finish

        def sink(msg):
            """A step of the move: shown; Stop takes effect here, until the files have started to move."""
            self._moved = time.monotonic()
            self.state["message"] = str(msg)
            if self.stop.is_set() and not moved and threading.get_ident() == self._job_thread:
                self.stop.clear()
                raise Cancelled()
        self._set(task="move", message=f"Moving {what.get('name') or 'it'}")
        try:
            with capture_log(sink):
                done = move_product(self.cfg, root_dir(self.cfg), str(what.get("key") or ""), what.get("to"),
                                    committed=lambda: moved.append(True), places=what.get("places"))
        except Cancelled:
            self._set(message="Stopped. Nothing was moved, so everything is where it was.")
            return
        except (ValueError, OSError) as e:
            why = str(e) if isinstance(e, ValueError) else f"Couldn't move it ({e}). Nothing was moved: it's where it was."
            self._set(message=why, error=why)
            return
        finally:
            self.on_download_done()
        self._counted(moved=1, files=done["files"])
        self._set(message=f"Moved {done['name']}: {plural(done['files'], 'file')} to {done['to']}.")

    def _project(self, what: dict) -> None:
        """Projects' work (hoard/vpm): making a project, changing its packages, putting your products in it, backing
        it up, refreshing the repositories. Stop stops it between steps; a change part way is put back as it was."""
        from .vpm import logbook
        from .vpm.api import ProjectsError
        from .vpm.fetch import FetchError
        from .vpm.project import ProjectError
        from .vpm.resolve import ResolveError
        lines: list[str] = []

        def sink(msg):
            """A step of Projects' task: shown, kept in its log and in Projects' Logs; Stop takes effect here."""
            self._moved = time.monotonic()
            if isinstance(msg, Progress):
                self.state["message"] = str(msg)
            else:
                lines.append(str(msg))
                del lines[:-40]
                self._set(message=str(msg), log=lines[-20:])
                logbook.book.add(logbook.level_of(msg), msg)   # (and in Projects' log, as ALCOM's has its work)
            if self.stop.is_set() and threading.get_ident() == self._job_thread:
                self.stop.clear()
                raise Cancelled()
        label = describe_job("project", [], project=what)
        self._set(task="project", message=label)
        logbook.info(label)
        try:
            with capture_log(sink):
                done = self.project_runner(what) if self.project_runner else "Projects aren't available here."
        except Cancelled:
            self._set(message="Stopped. Anything that was being changed has been put back as it was.")
            logbook.warning(f"{label}: stopped. What was being changed was put back as it was.")
            return
        except (ProjectsError, ResolveError, ProjectError, FetchError, ValueError, OSError) as e:
            if self.stop.is_set():   # a download cut by Force stop: stopped, not failed (put back all the same)
                self.stop.clear()
                self._set(message="Stopped. Anything that was being changed has been put back as it was.")
                logbook.warning(f"{label}: stopped. What was being changed was put back as it was.")
                return
            why = str(e) if not isinstance(e, OSError) else f"That couldn't be done ({e.strerror or e})."
            self._set(message=why, error=why)
            logbook.error(f"{label}: {why}")
            return
        except Exception as e:   # (shown in Tasks as any job's is; said here too, so the log has it)
            logbook.error(f"{label}: {type(e).__name__}: {e}")
            raise
        self._set(message=done)
        logbook.info(done)

    def _files(self, task: str, what: dict) -> None:
        """A rescan or take-out of something in Local, or deleting a removed product's downloaded files, that was
        asked for while another job ran, so it waited its turn (the server does them at once when nothing runs)."""
        from .config import root_dir
        from . import local
        from .downloader import delete_downloaded_files
        root, name = root_dir(self.cfg), what.get("name") or "it"
        self._set(task=task, message=f"{TASK_NAMES[task]}: {name}")
        try:
            if task == "delete-files":
                done = delete_downloaded_files(self.cfg, root, set(what.get("keys") or []), places=what.get("places"))
                message = (f"Deleted {done['files']:,} {'file' if done['files'] == 1 else 'files'} of {name}."
                           + (" Its folder still has other files, so it was kept." if done["kept"] else ""))
                self._counted(deleted=done["files"])
            elif what.get("folders"):   # (several chosen in Downloads)
                found = local.by_folders(root, what["folders"])
                done = local.remove_some(self.cfg, root, [key for key, _ in found.values()], say=self._quietly, stop=self.stop)
                message = f"Took {plural(done['taken_out'], 'product')} out of Local."
                self._counted(taken_out=done["taken_out"])
            else:
                found = local.by_folder(root, str(what.get("folder") or ""))
                if not found:
                    raise ValueError(f"{name} isn't in Local any more.")
                if task == "rescan-local":
                    rec = local.rescan(self.cfg, root, found[0])
                    message = f"Rescanned {name}: {plural(len(rec['files']), 'file')}."
                    self._counted(files=len(rec["files"]))
                else:
                    local.remove(self.cfg, root, found[0])
                    message = f"Took {name} out of Local."
                    self._counted(taken_out=1)
        except (ValueError, OSError) as e:
            self._set(message=str(e), error=str(e))
            return
        finally:
            self.on_download_done()
        self._set(message=message)

    def _add_local(self, what: dict) -> None:
        """Add a folder or file of your own to Local (issue #80): copied in, or listed where it is."""
        from .config import root_dir
        from . import local
        self._set(task="add-local", message="Adding to Local")
        if what.get("link"):
            return self._link_local(what)
        if what.get("depth"):
            return self._add_local_folders(what)
        if what.get("dropped"):
            return self._add_dropped(what["dropped"])
        try:
            rec = local.add(self.cfg, root_dir(self.cfg), what.get("path", ""), what.get("name", ""), what.get("creator", ""),
                            what.get("note", ""), bool(what.get("copy", True)), progress=self._quietly, stop=self.stop,
                            group=what.get("group", ""))
        except local.Stopped as e:
            self._set(message=str(e))
            return
        except ValueError as e:
            self._set(message=str(e), error=str(e))
            return
        self._counted(added=1, files=len(rec["files"]))
        self._set(message=f"Added {rec['name']} to Local: {plural(len(rec['files']), 'file')}"
                          + (", copied into Hoard." if not rec.get("location") else ", listed where it is." if len(rec["files"]) == 1 else ", listed where they are."))
        self.on_download_done()

    def _konoasset(self, what: dict) -> None:
        """Bring in a KonoAsset library (issue #305): matched to your library, or as Local products listed where they
        are, with their tags and notes. Stop stops it between products, and puts back what it changed."""
        from .config import root_dir
        from . import konoasset
        self._set(task="konoasset", message="Bringing in from KonoAsset")
        try:
            folder = konoasset.check_folder(what.get("path", ""))
            done = konoasset.bring_in(self.cfg, root_dir(self.cfg), folder, self.lib.snapshot()[0], say=self._quietly,
                                      stop=self.stop)
        except InterruptedError:   # (Stop, between products: the import is put back, so nothing changed)
            self._set(message="Stopped. Nothing was brought in from KonoAsset.")
            return
        except (ValueError, OSError) as e:
            self._set(message=str(e), error=str(e))
            return
        finally:
            self.on_download_done()
        self._counted(matched=done["matched"], local=done["local"], notes=done["notes"], left_out=len(done["left_out"]))
        words = [f"{plural(done['matched'], 'product')} in your library", f"{plural(done['local'], 'Local product')}"]
        message = "Brought in from KonoAsset: " + " and ".join(words) + (
            f", with {plural(done['notes'], 'note')}." if done["notes"] else ".")
        if done["left_out"]:
            message += f" Left out, with no files and not in your library: {', '.join(done['left_out'][:10])}" + (
                f" and {len(done['left_out']) - 10} more." if len(done["left_out"]) > 10 else ".")
        self._set(message=message)

    def _bblm(self, what: dict) -> None:
        """Bring in a BB's Library Manager library (issue #416): matched to your library, or as Local products listed
        where they are, with their tags, pictures, store pages and 18+ marks. Stop stops it between products."""
        from .config import root_dir
        from . import bblm
        self._set(task="bblm", message="Bringing in from BB's Library Manager")
        try:
            folder = bblm.check_folder(what.get("path", ""))
            done = bblm.bring_in(self.cfg, root_dir(self.cfg), folder, self.lib.snapshot()[0], say=self._quietly,
                                 stop=self.stop)
        except InterruptedError:   # (Stop, between products: the import is put back, so nothing changed)
            self._set(message="Stopped. Nothing was brought in from BB's Library Manager.")
            return
        except (ValueError, OSError) as e:
            self._set(message=str(e), error=str(e))
            return
        finally:
            self.on_download_done()
        self._counted(matched=done["matched"], local=done["local"], left_out=len(done["left_out"]))
        message = (f"Brought in from BB's Library Manager: {plural(done['matched'], 'product')} in your library and "
                   f"{plural(done['local'], 'Local product')}.")
        if done["left_out"]:
            message += f" Left out, with no files and not in your library: {', '.join(done['left_out'][:10])}" + (
                f" and {len(done['left_out']) - 10} more." if len(done["left_out"]) > 10 else ".")
        if done["refused"]:   # (with why each couldn't be: its folder inside Hoard's downloads folder, say)
            message += f" Couldn't be brought in: {'; '.join(done['refused'][:5])}" + (
                f" and {len(done['refused']) - 5} more." if len(done["refused"]) > 5 else ".")
        self._set(message=message, partial=bool(done["refused"]) or None)

    def _add_dropped(self, files: list) -> None:
        """Issue #456: files dropped on Hoard's window, as the page sent them in (hoard/dropped.py), each added to Local
        as a product of its own. Only a file in Hoard's staging folder is ever moved (a task read back from the queue
        file names no other). Stop leaves the rest out, and deletes what was sent of them."""
        from pathlib import Path
        from .config import root_dir
        from .downloader import build_catalog
        from . import dropped, local
        root = root_dir(self.cfg)
        files = [f for f in files if isinstance(f, dict)] if isinstance(files, list) else []
        added, left = [], []
        try:
            for n, f in enumerate(files, 1):
                staged, label = Path(str(f.get("path") or "")), str(f.get("file") or "")
                if not dropped.is_staged(root, staged):
                    left.append(f"{label}: it isn't there any more. Drop it again.")
                    continue
                if self.stop.is_set():
                    staged.unlink(missing_ok=True)
                    left.append(f"{label}: stopped before it was added.")
                    continue
                self._set(message=f"Adding {n} of {len(files)} to Local: {label}")
                page = f.get("page")
                page = (str(page[0]), str(page[1])) if isinstance(page, list) and len(page) == 2 else None
                try:
                    rec = local.add_dropped(self.cfg, root, staged, label, str(f.get("name") or ""),
                                            str(f.get("creator") or ""), str(f.get("note") or ""), page=page, catalog=False)
                    added.append(rec["name"])
                except ValueError as e:
                    left.append(str(e))
        finally:
            if added:
                build_catalog(self.cfg, root)
        said = (f"Added {added[0]} to Local." if len(added) == 1 else
                f"Added {plural(len(added), 'file')} to Local." if added else "Nothing was added to Local.")
        if left:
            said += f" Left out {len(left)}: " + " ".join(left[:5]) + ("…" if len(left) > 5 else "")
        self._counted(added=len(added), left_out=len(left))
        self._set(message=said, log=[f"Left out {x}" for x in left][-200:], partial=bool(left) and bool(added) or None,
                  **({"error": said} if left and not added else {}))
        self.on_download_done()

    def _link_local(self, what: dict) -> None:
        """A folder dropped on Hoard's window, linked into Local where it is (local.link): one product, or each folder
        inside it, kept together in one of Local's folders. Dropped again, what's in Local already is read again now."""
        from .config import root_dir
        from . import local
        try:
            done = local.link(self.cfg, root_dir(self.cfg), what.get("path", ""), what.get("depth") or 0,
                              what.get("group", ""), what.get("creator", ""), progress=self._quietly, stop=self.stop,
                              name=what.get("name", ""), note=what.get("note", ""))
        except ValueError as e:
            self._set(message=str(e), error=str(e))
            return
        parts = []
        if done["added"]:
            parts.append(f"Linked {plural(done['added'], 'product')} into Local, where "
                         f"{'it is' if done['added'] == 1 else 'they are'}")
        if done["checked"]:
            parts.append(f"checked {plural(done['checked'], 'linked product')} again"
                         + (f": {done['changed']} had changed" if done["changed"] else ": nothing had changed"))
        said = ("; ".join(parts) or "Nothing new to link") + (" (stopped part way)" if self.stop.is_set() else "") + "."
        said = said[0].upper() + said[1:]
        if done["group"] and done["added"]:
            said += f" They're in the folder {done['group']} in Local." if done["added"] > 1 else \
                f" It's in the folder {done['group']} in Local."
        if done["left"]:
            said += f" Left out {len(done['left'])}: " + "; ".join(done["left"][:5]) + ("…" if len(done["left"]) > 5 else "")
        self._counted(added=done["added"], checked=done["checked"], changed=done["changed"], left_out=len(done["left"]))
        self._set(message=said, log=[f"Left out {x}" for x in done["left"]][-200:], partial=bool(done["left"]))
        self.on_download_done()

    def _add_local_folders(self, what: dict) -> None:
        """Issue #109: each folder some levels down in a folder of folders, added to Local as a package of its own."""
        from .config import root_dir
        from .downloader import build_catalog
        from . import local
        root = root_dir(self.cfg)
        try:
            plan = local.split(root, what.get("path", ""), what.get("depth"), bool(what.get("copy", True)),
                               say=self._quietly, stop=self.stop)
        except ValueError as e:
            self._set(message=str(e), error=str(e))
            return
        added, left, out = 0, [], {"added": 0, "left": []}
        already = [pkg for pkg in plan["packages"] if pkg.get("added")]
        plan["packages"] = [pkg for pkg in plan["packages"] if not pkg.get("added")]   # added before: not twice
        try:
            if not what.get("copy", True):   # (where they are: any number of them)
                every, plan["packages"] = plan["packages"], []
                local.list_each(
                    self.cfg, root, every,
                    lambda pkg: {"creator": what.get("creator") or "", "note": what.get("note", ""), "guessed_creator": pkg["creator"],
                                 "group": what.get("group", "")}, out,
                    lambda n, pkg: self._set(message=f"Adding {n} of {len(every)} to Local: {pkg['name']}"), self.stop, what.get("path", ""))
            for n, pkg in enumerate(plan["packages"], 1):
                if self.stop.is_set():
                    break
                self._set(message=f"Adding {n} of {len(plan['packages'])} to Local: {pkg['name']}")
                try:
                    # (its folder's name is the one it gets, as it would be anyway, unless its asset-manifest.json
                    # names it; the creator you typed, else its manifest's, else its folder's)
                    local.add(self.cfg, root, pkg["path"], "", what.get("creator") or "", what.get("note", ""),
                              progress=self._quietly, catalog=False,
                              guessed_creator=pkg["creator"], group=what.get("group", ""), stop=self.stop)
                    added += 1
                except local.Stopped:
                    break
                except ValueError as e:
                    left.append(f"{pkg['rel']}: {e}")
        finally:
            added, left = added + out["added"], left + out["left"]
            if added:
                build_catalog(self.cfg, root)
        said = f"Added {plural(added, 'package')} to Local" + (" (stopped part way)" if self.stop.is_set() else "") + "."
        if already:
            one = len(already) == 1
            said += (f" {len(already)} {'was' if one else 'were'} already in Local, and "
                     f"{'was left as it was' if one else 'were left as they were'}.")
        if left:
            said += f" Left out {len(left)}: " + "; ".join(left[:5]) + ("…" if len(left) > 5 else "")
        self._counted(added=added, already=len(already), left_out=len(left))
        self._set(message=said, log=[f"Left out {x}" for x in left][-200:], partial=bool(left))
        self.on_download_done()

    def _verify(self, stores: list[str], fresh: bool = False) -> str:
        """Check the downloads are as Hoard downloaded them (issue #83), naming any file that isn't. fresh: files
        downloaded since the last check aren't read yet (issue #113): they were checked as they came in."""
        from .config import root_dir
        from .downloader import check_integrity, integrity_summary, last_integrity
        self._set(task="verify" if not self.state.get("routine") else "routine", message="Checking your downloads")
        from .libraries import other_folders
        before = last_integrity() or {}
        since = before.get("checked") if fresh else None
        from .marks import MarkStore
        result = check_integrity(root_dir(self.cfg), stop=self.stop, progress=self._quietly,
                                 leave_out=frozenset(MarkStore().keys("removed")),
                                 others=other_folders(self.cfg), fresh_since=since)
        lines = ([f"Changed: {p}" for p in result["changed"][:100]] + [f"Missing: {p}" for p in result["missing"][:100]]
                 + [f"Changed outside Hoard: {p}" for p in result["data_changed"]]
                 + [f"Not checked, as its drive isn't connected: {p}" for p in result.get("away", [])])
        summary = integrity_summary(result)
        if not result["complete"]:
            summary = "Stopped. " + summary
        elif result["changed"] or result["missing"]:   # news of what the last check hadn't found already, once
            new = {k: len(set(result[k]) - set(before.get(k) or ())) for k in ("changed", "missing")}
            if any(new.values()):
                self._news("checked", new)
        self._set(message=summary, log=lines[-200:])
        for line in [summary] + lines:
            print(f"Check downloads: {line}", flush=True)
        self.on_download_done()   # (what it found missing or changed outside Hoard: the pages look at the disk again too)
        return summary

    def _routine(self, stores: list[str]) -> None:
        """The routine check (issue #113), as one job: read your stores, check your downloads, check for updates,
        and then, if anything's new or updated, keep how much for the pages, which ask which of it to download.
        Nothing is downloaded here."""
        save_routine(last=time.time())
        self.state["routine"] = True
        try:
            unread = self._refresh(stores, skip_imported=True) if stores else []
            self.state["error"] = None   # a store that couldn't be read doesn't stop the rest
            if self.stop.is_set():
                self._set(message="Stopped.")
                return
            checked = self._verify(stores, fresh=True)
            if self.stop.is_set():
                return
            downloadable = [s for s in stores if s in DOWNLOADABLE and s not in unread
                            and policy.allowed(s, "downloads")]   # (the signed policy: its updates aren't checked)
            if downloadable:
                if self._download(downloadable, None, check=True) is False or self.stop.is_set():
                    return   # stopped while checking for updates: its "Stopped" stands, and nothing found is kept
            counts = self.find_choices() if self.find_choices else {"new": 0, "updates": 0}
            found = {"at": now_iso(), **counts} if counts["new"] or counts["updates"] else None
            before = routine_record()["found"] or {"new": 0, "updates": 0}
            save_routine(found=found)
            if found and (counts["new"] > before["new"] or counts["updates"] > before["updates"]):
                if self.on_found:
                    self.on_found(counts)   # (what you were told already and haven't looked at, only once)
                self._news("found", counts)
            said = (f"Found {plural(counts['new'], 'new product')} and {plural(counts['updates'], 'update')}: "
                    "choose what to download." if found else "Nothing new to download.")
            self._set(message=f"{checked} {said}" + (f" Couldn't read {_names(unread)}: see Stores." if unread else ""),
                      partial=bool(unread), report={"routine": counts})
        finally:
            self.state["routine"] = False

    def _sync(self, stores: list[str]) -> None:
        """Sync: read what you own from each store, then download anything new, as one job."""
        self.state["sync"] = True
        _record_sync()
        try:
            unread = self._refresh(stores, skip_imported=True)
            if self.stop.is_set():
                self._set(message="Stopped. Anything half-downloaded picks up where it left off next time.")
                return
            if self.state.get("error") and any(policy.allowed(s, "inventory_sync") for s in stores):
                return   # no store could be read: downloading would only fail the same way
            fetchable = [s for s in stores if policy.allowed(s, "downloads")]   # (the signed policy's say)
            if not fetchable:
                return
            self.state["error"] = None   # (none may be read now, the signed policy says: what's saved is downloaded)
            self._download(fetchable, None)
            if unread and not self.state.get("error"):
                self._set(message=f"{self.state.get('message') or ''} Couldn't read {_names(unread)}: see Stores.".strip(),
                          partial=True)
        finally:
            self.state["sync"] = False

    def cancel(self) -> bool:
        """Stop the running download (or sync) within a few seconds; a file it was part way through resumes next time
        where it can. False when neither is running. In Projects' lane: stop its task at its next step, which puts
        back what it was changing."""
        if self.lane == PROJECTS:
            return self._stop_project()
        if self.state["running"] and (self.state["task"] in ("download", "check-updates", "verify", "move", "routine",
                                                             "konoasset", "bblm",   # (between products: nothing changed)
                                                             "add-local")   # (between them too: what's added stays)
                                      or self.state.get("sync") or self.state.get("routine")):
            self._set(message="Stopping")   # before the job can see Stop, so its "Stopped" is never overwritten
            self.stop.set()
            job_id = self.state.get("job_id")
            self.scheduler.call("Stopping task", lambda: self._force_stop(job_id), delay=FORCE_AFTER, control=True)
            return True
        return False

    def force_stop(self) -> bool:
        """Force stop: end the running task now, whatever it is, rather than at its next safe point. Hoard's store
        browsers, a sign-in window and a browser download are ended at once, so a task waiting on one ends straight
        away; anything else ends at its next step (a thread can't be ended from outside). What finished is kept, and
        a file part way through resumes next time where it can. False when nothing is running."""
        if self.lane == PROJECTS:   # (the store browsers and a sign-in window are the main lane's: left alone)
            stopped = self._stop_project()
            if stopped:
                cut_connections(self.lane)   # a package download waiting on a quiet server ends now, and is put back
            return stopped
        if not self.state["running"]:
            return False
        self._forced = True
        self._set(message="Force stopping")
        self.stop.set()
        window = self._sign_in
        if window is not None:
            window.end()
        if not self._beside_others() or (self._spec or {}).get("task") == "install-browser":
            stop_install()
        self._end_browsers()
        cut_connections(self.lane)   # a download or a page read that's waiting on a quiet store ends now too
        return True

    def _beside_others(self) -> bool:
        """Whether a task runs in one of the lanes beside this one."""
        return any(peer.state.get("running") for peer in self.peers)

    def _end_browsers(self) -> int:
        """End the store browsers this lane's task may be waiting on: every one, or, while a task runs beside it (issue
        #403), only those signed in to its own stores, so another lane's is never ended with them. How many were."""
        if not self._beside_others():
            return end_browsers()
        stores = [s for s in (self._spec or {}).get("stores") or [] if isinstance(s, str)]
        mine = list(STORES) if "all" in stores else [s for s in stores if s in STORES]
        return end_browsers(only={str(profile_dir(self.cfg, s)) for s in mine}) if mine else 0

    def _stop_project(self) -> bool:
        """Stop Projects' task at its next step, which puts back what it was changing; False when nothing's running."""
        if not self.state["running"]:
            return False
        self._set(message="Stopping. Anything it was changing is put back as it was")
        self.stop.set()
        return True

    # ---- a job that doesn't stop, or doesn't move

    def _still(self, job_id) -> bool:
        """Is this task (by its id) still the one running?"""
        return bool(self.state.get("running")) and self.state.get("job_id") == job_id

    def where(self) -> str:
        """Where the running job is, as a Python stack (Hoard's own code only: no names or addresses)."""
        frame = sys._current_frames().get(self._job_thread or -1)
        return "".join(traceback.format_stack(frame)) + _paused_in_hoard() if frame else "(not running)"

    def _force_stop(self, job_id) -> None:
        """After Stop: a job still running FORCE_AFTER seconds later is waiting on a store browser that stopped
        answering (every other wait Hoard makes has a time limit). End that browser, so the job can finish, and say
        in Hoard's log where it was waiting."""
        if not self._still(job_id):
            return
        print(f"Stop hadn't taken effect after {FORCE_AFTER:.0f} s, so Hoard ended the store's browser. The job was "
              f"at:\n{self.where()}", flush=True)
        if self._end_browsers():
            self._set(message="Stopping: the store's browser had stopped answering, so Hoard closed it")


    def _watch_step(self, job_id):
        """One scheduler-owned progress check, without a private thread or timer."""
        if not self._still(job_id):
            return None
        quiet = time.monotonic() - self._moved
        if quiet >= STUCK_AFTER and not str(self.state.get("message", "")).startswith("No progress for"):
            last = self.state.get("message") or ""
            print(f"No progress for {quiet / 60:.0f} minutes (last: {last!r}). The job is at:\n{self.where()}", flush=True)
            self.state["message"] = (f"No progress for {quiet / 60:.0f} minutes. Stop ends it (closing the store's "
                                     f"browser if it has stopped answering). Last: {last}")[:500]
        return Again(WATCH_INTERVAL)

    def _download(self, stores: list[str], only: str | None, keys: list[str] | None = None, check: bool = False,
                  items: list[str] | None = None, chosen: dict | None = None, listing: bool = False,
                  free: list[dict] | None = None) -> None:
        """Download everything new or changed from these stores (or only the products keys names), passing progress
        to the page as it goes. (Payhip is only read, so it's left out.) With check, download nothing: note what
        each product already downloaded has on its store that isn't on disk, for the Downloads page (issue #26).
        With listing too, note instead every file each product has that isn't on disk, for you to choose from
        before downloading it (issue #225: self.listed). free: Booth products to add to your Booth library (Get the free
        ones, _free), with nothing downloaded."""
        from types import SimpleNamespace
        from .downloader import cmd_sync, direct_targets, file_rules, remembered_files
        from .asset_updates import AssetUpdates
        task = "list-files" if listing else "check-updates" if check else "download"
        stores = [s for s in stores if s in DOWNLOADABLE]
        if not stores:
            self._set(task=task, message="Nothing to download: Hoard lists what you own on Payhip, and you "
                                         "download it from Payhip yourself.")
            self.on_download_done()
            return
        self._set(task=task, store=stores[0] if len(stores) == 1 else None, message="Starting")
        lines: list[str] = []

        def progress(msg):
            """A message from the download: progress shown as it goes, anything else kept in the task's log; Stop takes
            effect here."""
            if isinstance(msg, Progress):   # how far a download has got: shown, not kept in the log or Tasks
                self._moved = time.monotonic()
                self.state.update(message=str(msg), transfer=msg.transfer)
            else:
                lines.extend(line.rstrip() for line in str(msg).splitlines() if line.strip())
                del lines[:-300]
                self._set(message=lines[-1] if lines else "", log=lines[-80:], transfer=None)
            # Stop ends this job, in its own thread: a message can come from any thread that logs (anything else
            # running), and raising there would end that thread instead, and use up the Stop.
            if self.stop.is_set() and threading.get_ident() == self._job_thread:
                self.stop.clear()   # the catalog is still rebuilt on the way out
                raise Cancelled()

        args = SimpleNamespace(store="all" if set(stores) >= set(DOWNLOADABLE) else stores, dry_run=check, only=only,
                               headed=False, keys=set(keys) if keys else None, items=set(items) if items else None,
                               skip=None if keys or items or free else download_skip(self.cfg),   # issue #107: chosen wins
                               targets={} if free else direct_targets(self.lib.snapshot()[0], stores, only, keys, items),
                               free=free or None,
                               files={k: {"shown": set(v["shown"]), "chosen": set(v["chosen"])}
                                      for k, v in (chosen or {}).items()} or None,   # the files you chose
                               rules=file_rules(self.cfg), remembered=remembered_files(self.cfg),   # and leave out (#225)
                               listing=listing)
        try:
            with capture_log(progress):
                report = cmd_sync(self.cfg, args)
            if listing:   # what each one has, to choose from: every product asked about gets an answer, if empty
                now = time.monotonic()
                for k in keys or []:
                    self.listed[k] = {**report.listed.get(k, {"files": []}), "at": now, "read": k in report.listed}
                n = len(keys or [])
                self._set(message=f"Read what {n} {'product has' if n == 1 else 'products have'}, to choose from.")
                return
            if check:
                # a check of chosen products (by key, by library item, or by name) replaces only what an earlier
                # check found for those, and doesn't count as a check of the whole store
                narrowed = args.keys
                if not narrowed and (items or only):
                    snap = self.lib.snapshot()[0]
                    picked = [i for i in snap if (items and i.get("key") in items) or
                              (only and only.lower() in f"{i.get('name', '')} {i.get('creator', '')}".lower())]
                    narrowed = {tag_key(i["store"], i["name"], i.get("id")) for i in picked} or {"(none)"}
                total = AssetUpdates().record_check(report.stores_done, narrowed, report.available)
                found = len({a["key"] for a in report.available})
                missed = [STORES[s]["label"] for s in stores if s not in report.stores_done and self.cfg[s].get("enabled", True)]
                self._set(report={"updates": found, "problems": report.failed[:20], "skipped_list": report.skipped[:20]},
                          message=(f"Checked: {found} {'item has' if found == 1 else 'items have'} updates" if found
                                   else "Checked: no updates") + (f" ({total} in all)" if total != found and not keys else "")
                                  + (f". Couldn't check {', '.join(missed)}." if missed else "."))
                return
            AssetUpdates().after_download(report.got, report.failed, report.got_files, report.failed_keys)
            for k in set(keys or []) | report.got:   # what they have that isn't on disk is read again, next time asked
                self.listed.pop(k, None)
            summary = {k: len(getattr(report, k)) for k in ("new_assets", "new_files", "updated", "skipped", "failed")}
            earlier = self.state.get("report") if isinstance(self.state.get("report"), dict) else {}   # (a sync's refresh)
            self._set(report={**summary, "problems": report.failed[:20], "skipped_list": report.skipped[:20],
                              **({"counts": earlier["counts"]} if isinstance(earlier.get("counts"), dict) else {}),
                              # (Get the free ones: whether Booth's own part ran through, signed in and reached, and
                              # the products it was asked for)
                              **({"stores_done": list(report.stores_done), "asked": list(report.asked)} if free else {})},
                      partial=bool(summary["failed"]) or None,
                      message=(f"Done: {summary['new_assets']} new, {summary['updated']} updated"
                               + (f", {summary['failed']} couldn't be downloaded" if summary["failed"] else "") + "."))
        except Cancelled:
            self._set(message="Stopped checking for updates." if check else "Stopped. Anything half-downloaded picks up where it left off next time.")
            return False   # (Stop was used up raising Cancelled: a caller carrying on after this checks for False)
        finally:
            self.on_download_done()   # a check can record files it finds already on disk, too

    def _free(self, stores: list[str], local: dict) -> None:
        """Get the free ones: a Booth wishlist's free products (local: {"set": its id, "products": [{id, name, creator,
        url, thumbnail}]}, checked by api/sets.py), each one added to your Booth library in its sign-in, as its Free
        Download button does, and nothing downloaded (stores/booth.py): you may not have the room for them all. Then
        Booth is read again, so they're listed in Hoard, to download the ones you want, and what it lists is said."""
        products = [x for x in (local.get("products") or [])[:FREE_MOST]
                    if isinstance(x, dict) and isinstance(x.get("id"), str) and isinstance(x.get("url"), str)]
        self._set(task="free", store="booth", message=f"Adding {plural(len(products), 'free product')} to your Booth library")
        if not products:
            self._set(message="Nothing free to add.")
            return
        if self._download(["booth"], None, free=products) is False or self._forced:
            return
        done = dict(self.state.get("report") or {})
        asked = {str(x) for x in done.pop("asked", None) or []}
        ended = "booth" in (done.get("stores_done") or [])
        lines = [str(x) for x in (*(done.get("problems") or []), *(done.get("skipped_list") or []))]
        if not ended and not asked:   # not signed in to Booth, Booth unreachable...: none added
            if any("not signed in" in x or "sign in to Booth again" in x for x in lines):
                said = "Nothing was added: you're not signed in to Booth. Sign in to it (Stores, then Sign in), then try again."
            else:
                why = lines[0].removeprefix("Booth: ") if lines else ""
                said = "Couldn't add them to your Booth library" + (f": {why}" if why else ".")
            self._set(task="free", report=done, message=said, error=said)
            return
        # (Booth went away, or signed Hoard out, part-way: those it was asked for by then are listed all the same)
        why = next((x for x in lines if "sign in to Booth again" in x or "sync stopped" in x), lines[0] if lines else "see the log")
        left = self._free_left(done) if ended else f" Then it stopped before the rest: {why.removeprefix('Booth: ')}"
        if not asked:
            self._set(task="free", report=done, partial=True, message="Nothing was added." + left)
            return
        self._quick_refresh(["booth"])   # (they're in your Booth library now: listed, and the wishlist read again)
        if not (self._forced or self.stop.is_set() or self.state.get("error")) and self._free_unlisted(asked):
            self._refresh(["booth"], skip_imported=True)   # (more of them than a quick refresh looks at, or not at its
            # start: all of it read, unless it's one you brought in from saved pages, which only you replace)
        if self._forced:
            return
        if self.stop.is_set() or self.state.get("error"):   # (Booth was asked; its library wasn't read again)
            self._set(task="free", report=done, partial=True, error=None,
                      message=f"Asked Booth to add {plural(len(asked), 'free product')} to your library.{left} "
                              f"{self.state.get('error') or self.state.get('message') or ''}".strip())
            return
        missing = self._free_unlisted(asked)
        if missing is None:
            said = (f"Asked Booth to add {plural(len(asked), 'free product')} to your library. Hoard doesn't list them, as "
                    "Include free downloads is off for Booth in Settings.")
        elif missing:   # (said from Booth's library itself, never taken as read)
            said = (f"Asked Booth to add {plural(len(asked), 'free product')} to your library. "
                    f"{'It' if missing == 1 == len(asked) else f'{missing:,} of them'} {'is' if missing == 1 else 'are'}n't there "
                    "yet, as far as Hoard can see. Refresh Booth to look again.")
        else:
            said = (f"Added {plural(len(asked), 'free product')} to your Booth library. Nothing was downloaded: "
                    + ("download it from your library when you want it." if len(asked) == 1
                       else "download the ones you want from your library."))
        self._set(task="free", report=done, partial=bool(not ended or done.get("failed") or done.get("skipped") or missing) or None, message=said + left)

    def _free_unlisted(self, asked: set) -> int | None:
        """How many of the Booth items just asked for (their ids) your Booth library, read again since, doesn't list.
        None when that can't be told: free downloads left out of it in Settings."""
        if not self.cfg["booth"].get("include_free", True):
            return None
        return len(asked - {i["id"] for i in self.lib.snapshot()[0] if i["store"] == "booth"})

    @staticmethod
    def _free_left(done: dict) -> str:
        """What Get the free ones didn't add, from its report (done): what was left out (no free files on its page) and
        what failed, or nothing."""
        skipped, failed = done.get("skipped", 0), done.get("failed", 0)
        return (f" {skipped:,} left out (the log says why)." if skipped else "") \
            + (f" {failed:,} couldn't be added (see the log)." if failed else "")

    def _logout(self, stores: list[str], backup: dict | None = None) -> None:
        """Sign out of one store, or of every store, and mark the affected stores as signed out. backup: the backup
        made just before ({"name": its file's name, "hidden": the hidden products it leaves out, the hidden library
        being locked}), which the store's row points to for its products."""
        chosen = list(STORES) if stores[0] == "all" else [stores[0]]
        with _playwright()() as p:
            for store in chosen:
                label = STORES[store]["label"]
                self._set(task="logout", store=store, message=f"Signing out of {label}")
                done = sign_out(p, self.cfg, store)   # (a page kept for a report goes with it)
                if not policy.online(store):   # (stores/policy.py: what you have from it stays, as Hoard can't read
                    continue                   # it again; its sign-in went, on this computer alone)
                # The list of what that account owns goes too, so whoever signs in next never sees it.
                # Downloaded files stay where they are.
                forgot = self.lib.clear_store(store, "Signed out. " + done.split(": ", 1)[-1])
                if forgot:
                    kept = ""
                    if backup and backup.get("name"):   # (sign in first: a list read from a store whose sign-in is
                        hidden = backup.get("hidden") or 0   # gone is removed when Hoard starts, forget_deleted_signins)
                        kept = (" A backup from just before has them"
                                + (f", but not the {hidden} hidden ones (your hidden library was locked)" if hidden else "")
                                + f": sign in to {label} again, then Settings, Backup, Restore a backup ({backup['name']}).")
                    self.lib.set_error(store, f"Signed out. {done.split(': ', 1)[-1]} Removed {forgot} items from the "
                                              f"library; your downloaded files are still on disk.{kept}")
        if stores[0] == "all":
            root = signins_root(self.cfg)
            for extra in (root.parent / (root.name + ".old"), LEGACY_PROFILE):
                if extra.exists():
                    _remove_tree(extra)
            self._set(message="Signed out of every store. Each store's row in Stores says what was done.")
        else:
            self._set(message="Signed out. " + done.split(": ", 1)[-1])

    def _keep_store_page(self, ctx, store: str, problem: str, error: BaseException | None = None) -> None:
        """A read that failed on the store's page (or found nothing there) keeps that page's shape for a report:
        opened again in the same browser, with every word, number and address blanked (see kept_pages). Not after
        the browser stopped answering (error says)."""
        if ctx is None or self._forced or self.stop.is_set() or kept_pages.browser_trouble(error):
            return
        self._set(message=f"{STORES[store]['label']}: noting how its page is laid out, for a report")
        kept_pages.capture(ctx, self.cfg, store, problem, error)

    def _refresh(self, stores: list[str], skip_imported: bool = False, quick: bool = False) -> list[str]:
        """Read each store's purchases and save them, keeping the old list when a read fails or comes back empty.
        Returns the stores that couldn't be read. When none could, the job has failed: it says which, and why is on
        each store's row in Stores (a Sync used to say Done here). quick: only the start of each (issue #300), so
        what it doesn't reach is kept, and products' pages aren't read for their tags."""
        if skip_imported:
            stores = [s for s in stores if self.lib.data["stores"].get(s, {}).get("source") != "import"]
        self._set(task="quick-refresh" if quick else "refresh", message="Checking your connection")
        online = [s for s in stores if reachable(s)]
        for store in stores:
            if store not in online:
                from .stores import health
                health.record(store, "library", "network")
                self.lib.set_error(store, unreachable_message(store))
        if stores and not online:
            self._set(message="You're offline. Your saved library still works.",
                      error="You're offline. Your saved library still works.")
            return list(stores)
        refused = [s for s in online if not policy.allowed(s, "inventory_sync")]   # (the signed policy: no browser is
        for store in refused:                                                      # opened for it, and it's no fault)
            self.lib.set_error(store, policy.why_not(store, "inventory_sync"))
        online = [s for s in online if s not in refused]
        if stores and not online:   # (each one's row in Stores says why)
            self._set(message=policy.why_not(refused[0], "inventory_sync"), error=policy.why_not(refused[0], "inventory_sync"))
            return list(stores)
        refreshed, unread = [], [s for s in stores if s not in online]
        read = found_new = 0   # (for the task's news: how many products were read, and how many of them are new)
        some_shops = False   # Payhip was read, but not every shop
        # itch.io is read through its API: Playwright isn't started (nor needed) when it's the only store read
        with (_playwright()() if any(s not in NO_BROWSER for s in online) else contextlib.nullcontext()) as p:
            for store in online:
                if self._forced:   # Force stop: the rest are left as they were
                    break
                label = STORES[store]["label"]
                if store == "payhip" and not payhip_shops(self.cfg):   # no shop to read: no window opened for nothing
                    self.lib.set_error(store, PAYHIP_NO_SHOPS)
                    continue
                self._set(task="quick-refresh" if quick else "refresh", store=store, message=f"Reading {label}")
                kept = None if store in NO_BROWSER else made_with_another(self.cfg, store)
                if kept and for_signin(self.cfg, store) is not self.cfg:   # (still installed: read with it)
                    print(f"Reading {label} with {kept}, which its sign-in was made with: choose Sign in again on "
                          f"{label}'s row in Stores to use {browser_name(use_channel(self.cfg), self.cfg)} for it (no "
                          "need to sign out first, which takes its products out of your library list).", flush=True)
                try:
                    # each store has its own sign-in; Payhip checks for automated browsers, so it gets a visible
                    # window you can complete its check in. itch.io is read through its API: no browser at all.
                    ctx = None if store in NO_BROWSER else \
                        launch(p, self.cfg, not (store == "payhip" and self.cfg["payhip"].get("headed", True)), store)
                except (ProfileBusy, SigninsUnprotected) as e:
                    self.lib.set_error(store, str(e))
                    continue
                try:
                    try:
                        # the reader gets its own copy of the settings, with the product pages a refresh found
                        # before (not read again), and hands back what it found besides: none of it is a setting
                        with self.lib.lock:
                            run_cfg = {**self.cfg, "_previous_count": self.lib.data["stores"].get(store, {}).get("count", 0),
                                       "_known_pages": {i["key"]: i["page"] for i in self.lib.data["items"]
                                                                    if i["store"] == store and i.get("page")},
                                       "_known_pictures": {i["key"]: i["thumbnail"] for i in self.lib.data["items"]
                                                           if i["store"] == store and i.get("thumbnail")},
                                       **({"_quick": True} if quick else {})}
                        items = FETCHERS[store](ctx, run_cfg, lambda m, l=label: self._set(message=f"{l}: {m}"))
                        if ctx is not None and signin_browser(self.cfg, store) is None:
                            note_signin_browser(self.cfg, store)   # (one from before they were noted: it works with this)
                        shops_unread = run_cfg.pop("_unread_payhip_shops", None) or []
                        before = self.lib.data["stores"].get(store, {}).get("count", 0)
                        if not items and before:
                            from .stores import health
                            health.record(store, "library", "empty")
                            self._keep_store_page(ctx, store, "empty")
                            self.lib.set_error(store, f"Found no items this time (last time: {before}), so the old list was kept. "
                                                      f"Try again, or run the command: debug {store}")
                        else:
                            # a Payhip shop that couldn't be read keeps what Hoard had from it, as a quick refresh
                            # keeps all it didn't reach
                            with self.lib.lock:   # (its own keys, read where they are: never a copy of the whole library)
                                had = {i["key"] for i in self.lib.data["items"] if i.get("store") == store}
                            self.lib.replace_store(store, items, keep_others=bool(shops_unread) or quick)
                            read += len(items)
                            found_new += len({i["key"] for i in items} - had)
                            if store == "payhip":   # shops on their own domains, found in your library, to review
                                with self.lib.lock:
                                    self.lib.data["stores"]["payhip"]["found_shops"] = run_cfg.pop("_found_payhip_shops", [])[:200]
                                    self.lib.save()
                            if shops_unread:
                                from .stores import health
                                health.record(store, "library", "partial")
                                self.lib.set_error(store, payhip_unread_note(shops_unread))
                                some_shops = True
                            refreshed.append(store)
                            kept_pages.forget(store)   # (it reads fine: a page kept from a failure goes)
                    except NotLoggedIn as e:
                        self.lib.set_error(store, (
                            f"{str(e).rstrip('.')}. Choose Sign in to add an API key from itch.io." if store == "itch"
                            else "Not signed in. Choose Sign in, then close the browser window when you're done."), signed_out=store != "itch")
                    except Blocked as e:
                        if not self._forced:   # (Force stop closing the browser isn't the store's check)
                            self.lib.set_error(store, blocked_message(store, label, e))
                    except RetiredStore as e:   # (refused before anything was read, saying why: never a page fault)
                        self.lib.set_error(store, str(e))
                    except Exception as e:
                        if not self._forced:   # (its browser was closed by Force stop: not the store's fault)
                            self.lib.set_error(store, unreachable_message(store, error=e) if is_network_error(e)
                                               else closed_message(label) if type(e).__name__ == "TargetClosedError"
                                               else f"Couldn't read the library: {plain_error(e)}")
                            from .stores import health
                            if health.classify(e) == "layout":   # (not the network, Payhip's sign-in loop, nor its window gone)
                                self._keep_store_page(ctx, store, "layout", e)
                finally:
                    if ctx:
                        ctx.close()
        unread += [s for s in online if s not in refreshed and not (s == "payhip" and not payhip_shops(self.cfg))]
        if refreshed and self.cfg.get("offline_images", True) and not self._forced:
            with self.lib.lock:
                keys = [i["key"] for i in self.lib.data["items"] if i["store"] in refreshed]
            cache_images(self.lib, keys, lambda m: self._set(message=m), stop=lambda: self._forced)
        if refreshed and self.cfg.get("store_tags", True) and not self._forced and not quick:   # creators' tags (#206)
            from .library import store_tags_from_pages
            from .wishlists import read_store_page, store_pages
            for store in refreshed:
                try:
                    with store_pages():   # (one connection to the store for all of them)
                        store_tags_from_pages(self.lib, store, read_store_page,
                                              lambda m, l=STORES[store]["label"]: self._set(message=f"{l}: {m}"),
                                              float(self.cfg.get("request_delay", 0.8)))
                except Exception as e:   # (never fails the refresh)
                    print(f"Couldn't read {store}'s product tags: {e}", flush=True)
        if refreshed and self.cfg.get("store_tags", True) and not self._forced and self.lane != PROJECTS:
            self.read_store_pages_later()   # (the rest of them, in the background once this is done: #311)
        if refreshed:   # the public pages a refresh finds (Jinxxy's) reach catalog.json, for Hoard for Unity's credits
            from .config import root_dir
            from .downloader import build_catalog
            try:
                build_catalog(self.cfg, root_dir(self.cfg))
            except Exception as e:   # never fails the refresh
                print(f"Couldn't write catalog.json: {e}", flush=True)
        if refreshed:
            self._counted(read=read, new=found_new)
        if unread and not refreshed:
            why = f"Couldn't read {_names(unread)}. Each store's row in Stores says why."
            self._set(message=why, error=why)
        elif unread:
            self._set(message=f"Library updated, except {_names(unread)}. See Stores for details.", partial=True)
        elif some_shops:
            self._set(message="Library updated, except some Payhip shops. See Stores for details.", partial=True)
        else:
            self._set(message="Library updated")
        return unread

    def _wishlists(self, stores: list[str], quick: bool = False, only: str | None = None) -> None:
        """Read your wishlists from each store (issue #158), in its own signed-in browser as a refresh reads your
        library, and keep each list as a wishlist in Sets (sets.SetStore.put_wishlists). quick: only the start of
        each list (issue #300), the rest kept. only: the one list read, by its name (issue #331); the others are
        left as they are."""
        from .sets import SetStore
        from .wishlists import READERS, pictures_from_pages, read_store_page, store_pages
        stores = [s for s in stores if s in READERS]
        if not feature_on(self.cfg, "wishlists"):   # (turned off while it waited its turn, or before Hoard started again)
            self._set(task="wishlists", message="Wishlists are turned off in Settings, under Features, so they weren't read.")
            return
        self._set(task="wishlists", message="Checking your connection")
        online = [s for s in stores if reachable(s)]
        failed = {s: unreachable_message(s, "read") for s in stores if s not in online}
        got: list[dict] = []
        stopped = None   # Stop or Force stop while a store's lists were read: those read so far are kept all the same
        with (_playwright()() if online else contextlib.nullcontext()) as p:
            for store in online:
                if self._forced or self.stop.is_set():
                    break
                label = STORES[store]["label"]
                if store == "payhip" and not payhip_shops(self.cfg):
                    failed[store] = PAYHIP_NO_SHOPS
                    continue
                self._set(task="wishlists", store=store, message=f"Reading {label}'s wishlists")
                try:
                    ctx = launch(p, self.cfg, not (store == "payhip" and self.cfg["payhip"].get("headed", True)), store)
                except (ProfileBusy, SigninsUnprotected) as e:
                    failed[store] = str(e)
                    continue
                try:
                    said = lambda m, l=label: self._set(message=f"{l}: {m}")   # noqa: E731
                    lists = READERS[store](ctx, {**self.cfg, **({"_quick": True} if quick else {}),
                                                 **({"_only_list": only} if only else {})}, said)
                    with store_pages():   # a product with no picture on the list (a video first): its page's (issue #212)
                        for one in lists:
                            pictures_from_pages(one.get("products") or [], read_store_page, said,
                                                float(self.cfg.get("request_delay", 0.8)))
                    got += lists
                except Cancelled as e:
                    stopped = e
                    break
                except NotLoggedIn:
                    failed[store] = f"Not signed in to {label}. Choose Sign in on its row in Stores, then read your wishlists again."
                except Blocked as e:
                    if not self._forced:
                        failed[store] = blocked_message(store, label, e, wishlists=True)
                except Exception as e:
                    if not self._forced:
                        failed[store] = unreachable_message(store, "read", e) if is_network_error(e) \
                            else f"Couldn't read {label}'s wishlists: {plain_error(e)}"
                finally:
                    ctx.close()
        done = SetStore().put_wishlists(got) if got else {"lists": 0, "cheaper": []}
        if stopped is not None:   # (kept: now it ends as stopped)
            raise stopped
        self._keep_set_pictures(got)
        cheaper = done.get("cheaper") or []
        if cheaper:
            self._news("cheaper", {"count": len(cheaper), "items": done.get("cheaper_items") or []})   # (the news names 10)
        lines = [f"{STORES[store]['label']}: {why}" for store, why in failed.items()] + \
            [f"Cheaper on {wishlist}: {name}, {was} -> {now}" for wishlist, name, was, now in cheaper[:50]]
        self._set(log=lines[-200:])
        self._counted(lists=done["lists"], cheaper=len(cheaper))
        read = f"{done['lists']} {'wishlist' if done['lists'] == 1 else 'wishlists'} read" + \
            (f", {len(cheaper)} {'product' if len(cheaper) == 1 else 'products'} cheaper than before" if cheaper else "")
        if failed and not got:
            why = f"Couldn't read {_names(list(failed))}'s wishlists. " + " ".join(failed.values())
            self._set(message=why, error=why)
        elif failed:
            self._set(message=f"{read}, except {_names(list(failed))}'s: " + " ".join(failed.values()), partial=True)
        else:
            self._set(message=read)

    def _links(self, stores: list[str], what: dict) -> None:
        """Issue #387: products added to a wishlist by their links, whose pages the store refused to Hoard's plain
        request (Payhip's are behind Cloudflare, and Gumroad's can be): each read in Hoard's own browser for the store,
        as reading the store does (a check in its window waits for you to complete it), then added as Add products by
        link adds one."""
        from .sets import SetStore
        from .wishlists import LinkError, from_product_page
        store = (stores or ["payhip"])[0]
        label = STORES[store]["label"]
        sid, links = str(what.get("set") or ""), [str(x)[:2000] for x in (what.get("links") or [])[:200]]
        fill = str(what.get("fill") or "")   # (a Local product's folder: Fill in from its page, issue #416)
        target = next((x for x in SetStore().load()["sets"] if x.get("id") == sid), {})
        part = "local" if fill else "wishlists" if target.get("kind") == "wishlist" else "sets"
        if not feature_on(self.cfg, part):   # (turned off since: #422)
            self._set(task="links", message="That's turned off in Settings, under Features, so nothing was added.")
            return
        wait = float(self.cfg.get(store, {}).get("check_wait", 60))
        got, failed = [], []
        self._set(task="links", store=store, message=f"Reading {label}'s pages in Hoard's browser")
        with _playwright()() as p:
            from .wishlists import BROWSER_READ   # (in a window you can see, so a check in it can be completed)
            ctx = launch(p, self.cfg, not (store in BROWSER_READ and self.cfg.get(store, {}).get("headed", True)), store)
            try:
                page = ctx.new_page()
                said = lambda m: self._set(message=f"{label}: {m}")   # noqa: E731
                for n, link in enumerate(links, 1):
                    if self._forced or self.stop.is_set():
                        break
                    if n > 1:   # (one page after another at the store's pace, as a person opens them)
                        try:
                            pause(float(self.cfg.get("request_delay", 1.0) or 0))
                        except Cancelled:   # (Stop meanwhile: the pages read before it are still added)
                            break
                    said(f"page {n} of {len(links)}")
                    try:
                        got.append(from_product_page(link, lambda url, hosts: browser_page(page, url, hosts, wait, said)))
                    except (LinkError, Blocked, PageLoadError) as e:   # (that page: the rest are still read)
                        failed.append(f"{link[:200]}: {e}")
                    except Exception as e:   # (an error page, HTTP 404, or one that never loaded: issue #478. The
                        # pages read before it are still added, and the rest are still read)
                        if self._forced or self.stop.is_set():
                            break
                        gone = re.search(r"answered HTTP (404|410)\b", str(e))
                        failed.append(f"{link[:200]}: " + ("the store says it isn't there (it may have been taken down)"
                                                           if gone else str(e).splitlines()[0][:300] or type(e).__name__))
            finally:
                ctx.close()
        if got and fill:
            self._fill_local(fill, got[0], label)
            return
        if got:
            SetStore().add_products(sid, got)
            self._keep_set_pictures(got, [sid])
        self._set(log=failed[-200:])
        added = f"Added {len(got)} {'product' if len(got) == 1 else 'products'}"
        if failed and not got:
            self._set(message=f"Couldn't read {label}'s pages: " + "; ".join(failed[:3]), error="; ".join(failed[:3]))
        else:
            self._set(message=added + (f"; {len(failed)} couldn't be read (see the log)" if failed else "."),
                      partial=bool(failed) or None)

    def _keep_set_pictures(self, got, ids=None) -> None:
        """Issue #471: once lists or products have come in (got), their pictures kept for offline use (sets.
        cache_pictures), as a refresh keeps the library's, while Save images for offline use is on. Force stop leaves
        the rest for next time."""
        from .sets import cache_pictures
        if got and self.cfg.get("offline_images", True) and not self._forced:
            cache_pictures(ids, progress=lambda line: self._set(message=line), stop=lambda: self._forced)

    def _fill_local(self, folder: str, got: dict, label: str) -> None:
        """A Local product filled in from its page, read in Hoard's browser for its store (issue #416), as Fill in from
        its page fills one in (local.fill_from_page)."""
        from . import local
        from .config import root_dir
        root = root_dir(self.cfg)
        found = local.by_folder(root, folder)
        if not found:
            self._set(message="That isn't in Local any more.", error="That isn't in Local any more.")
            return
        try:
            done = local.fill_from_page(self.cfg, root, found[0], got)
        except ValueError as e:
            self._set(message=str(e), error=str(e))
            return
        finally:
            self.on_download_done()
        self._set(message=f"Filled in {done['name']} from its page on {label}.")

    def _quick_refresh(self, stores: list[str]) -> None:
        """Issue #300: a quick look at each store for what's new: the start of its library (each listing's first
        QUICK_PAGES pages, or its first QUICK_ITEMS products, whichever comes first), then of the wishlists you keep
        from it (a store you've never read wishlists from isn't started on). What it doesn't reach stays as it was:
        only a full refresh drops what's gone."""
        from .sets import SetStore
        from .wishlists import READERS
        unread = self._refresh(stores, skip_imported=True, quick=True)
        if self._forced or self.state.get("error") or not feature_on(self.cfg, "wishlists"):   # (Wishlists turned off: #422)
            return
        try:
            kept = {(s.get("source") or {}).get("store") for s in SetStore().load()["sets"] if s.get("kind") == "wishlist"}
        except Exception as e:   # (the library is read all the same)
            print(f"Couldn't read the wishlists kept: {e}", flush=True)
            return
        imported = {s for s in stores if self.lib.data["stores"].get(s, {}).get("source") == "import"}   # (not read: skipped)
        lists = [s for s in stores if s in kept and s in READERS and s not in unread and s not in imported]
        if not lists:
            return
        said, partial = self.state.get("message") or "Library updated", self.state.get("partial")
        self._wishlists(lists, quick=True)
        wished, failed = self.state.get("message") or "", self.state.get("error")
        self._set(task="quick-refresh", message=f"{said.rstrip('.')}. {wished}".strip(), error=None,
                  partial=bool(partial or failed or self.state.get("partial")) or None)

    def _quick_wishlist(self, stores: list[str], name: str) -> None:
        """Issue #331: a quick refresh of one wishlist, by the list's name on its store: the start of it read, as a
        quick refresh reads each (issue #300), and nothing else. A list that isn't on the store any more says so."""
        self._wishlists(stores[:1], quick=True, only=name)
        failed = self.state.get("error")
        read = (self.state.get("report") or {}).get("counts", {}).get("lists")
        if not failed and not read and not (self._forced or self.stop.is_set()):
            why = (f"\u201c{name}\u201d wasn't found among your {_names(stores[:1])} wishlists: it may have been renamed "
                   f"or deleted there. Read it again reads all of them.")
            self._set(message=why, error=why)
        self._set(task="quick-wishlist")

    def _login_then_refresh(self, stores: list[str], refresh: bool = True) -> None:
        """Open a visible browser at a store's sign-in page, wait for the window to close, then refresh that store
        (unless refresh is False: the setup assistant's sign-ins, which Finish reads, issue #373)."""
        store = stores[0]
        label = STORES[store]["label"]
        if store in NO_BROWSER:   # signs in with an API key, from the page (POST /api/itch-key), not a window
            raise RuntimeError("itch.io signs in with an API key: choose Sign in on its row in Stores")
        if not reachable(store):
            self.lib.set_error(store, unreachable_message(store, "opened for signing in"))
            self._set(message=f"Couldn't reach {label}.", error=unreachable_message(store, "opened for signing in"))
            return
        channel, chosen = use_channel(self.cfg), chosen_channel(self.cfg)
        name = browser_name(channel, self.cfg)
        if channel == "chromium" and not own_browser_installed():
            # Hoard's own browser isn't downloaded yet: download it here, as part of signing in, rather than failing
            # and sending you to Set up Hoard (a tester tried twice before finding it)
            self._install_browser(stores)
            if self.state.get("error") or self._forced:
                return
        # which browser, in the log and on screen: a chosen browser that isn't installed is stood in for by Hoard's
        # own, and that used to happen without a word (issue #20)
        print(f"Signing in to {label} with {name}" + (f" ({browser_name(chosen, self.cfg)} was chosen, and isn't installed)"
                                                     if chosen != channel else ""), flush=True)
        before = made_with_another(self.cfg, store)
        if before:   # a sign-in made with another browser: signed out of with it first, so this one starts afresh
            self._set(task="login", store=store, message=f"Your {label} sign-in was made with {before}: signing out of "
                                                         f"it there first, so {name} starts afresh")
            with _playwright()() as p:
                print(start_afresh(p, self.cfg, store) or "", flush=True)
            if self._forced:
                return
        if not self.cfg.get("automated_sign_in"):
            self._sign_in_plainly(store, label, name)
        else:
            self._sign_in_in_hoards_window(store, label, name)
        if self._forced:   # Force stop while signing in: nothing to read
            return
        try:
            check_saved_signin(self.cfg, store)
        except SigninsUnprotected as e:
            self.lib.set_error(store, str(e))
            raise
        self.lib.signing_in(store)
        if store == "payhip" and not payhip_shops(self.cfg):
            # nothing to read until you've added the shops you bought from: reading Payhip straight after would only
            # fail with "add your shops", which read as the sign-in failing (a tester's report)
            self._set(task="login", store=store, message=PAYHIP_SIGNED_IN_NO_SHOPS)
            return
        if not refresh:
            self._set(task="login", store=store, message=f"Signed in to {label}. Hoard reads it when setup is finished.")
            return
        if not policy.allowed(store, "inventory_sync"):   # (the signed policy: signed in, but not read now)
            self._set(task="login", store=store, message=f"Signed in to {label}. {policy.why_not(store, 'inventory_sync')}")
            return
        self._refresh([store])

    def _sign_in_plainly(self, store: str, label: str, name: str) -> None:
        """Sign in in the browser's own window, which nothing drives, so Google (and "Sign in with Google" on a
        store), Discord and the like accept it (issue #21). Wait until it's closed."""
        with _playwright()() as p:
            window = SignInWindow(p, self.cfg, store, sign_in_urls(self.cfg, store))
        self._sign_in = window
        if self._forced:   # Force stop came while the window was opening: it closes now
            window.end()
        try:
            tabs = " (payhip.com first, then one tab per shop; sign in on each)" if store == "payhip" and len(sign_in_urls(self.cfg, store)) > 1 else ""
            close = "quit it (Command-Q)" if sys.platform == "darwin" else "close that window"
            self._set(task="login", store=store,
                      message=f"Sign in to {label} in the {name} window that opened{tabs}, then {close}.")
            while window.is_open() and not self._forced:
                if self.pending_link:   # a link you pasted from an email: open it in that window
                    link, self.pending_link = self.pending_link, None
                    window.open(link)
                    self._set(message=f"Opened the link from your email in the {label} window. Finish there, "
                                      f"then {close}.")
                time.sleep(0.5)
            if not self._forced:
                window.wait_released()
            else:   # the profile is let go only once its browser has ended, so nothing else opens it meanwhile
                for _ in range(40):
                    if not window.is_open():
                        break
                    time.sleep(0.25)
        finally:
            self._sign_in = None
            window.close()

    def _sign_in_in_hoards_window(self, store: str, label: str, name: str) -> None:
        """Sign in in a window Hoard drives (before 2.11, and with "automated_sign_in": true in config.json). Wait
        until it's closed."""
        with _playwright()() as p:
            ctx = launch(p, self.cfg, False, store)
            open_sign_in_pages(ctx, self.cfg, store)
            tabs = " (payhip.com first, then one tab per shop; sign in on each)" if store == "payhip" and len(ctx.pages) > 1 else ""
            self._set(task="login", store=store,
                      message=f"Sign in to {label} in the {name} window that opened{tabs}, then close that window.")
            while not self._forced:  # wait for the window to be closed
                try:
                    if not ctx.pages:
                        break
                    if self.pending_link:   # a link you pasted from an email: open it in this window
                        link, self.pending_link = self.pending_link, None
                        ctx.pages[0].goto(link)
                        self._set(message=f"Opened the link from your email in the {label} window. Finish there, "
                                          "then close the window.")
                    ctx.pages[0].wait_for_timeout(500)
                except Exception:
                    break
            try:
                ctx.close()
            except Exception:
                pass
