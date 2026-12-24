"""Which stores Hoard may reach online.

A store whose terms don't allow apps to sign in to, read from or download from its customers' accounts is retired
here, and Hoard never reaches it: not to sign in or out, read your library, gifts or wishlists, check or download
files, read a product's page, its picture or its tags, nor from the command line, a task left waiting from before,
the routine check, a link or a shared set. It's refused at every layer that could reach it:

- the store's adapter (stores/base.py), which every reading, listing, checking and downloading goes through;
- the job runner (jobs.py), which leaves the store out of every online task, and doesn't start again one that was
  waiting for it when Hoard closed;
- the network itself: every https connection Hoard makes (safety._connect_public) refuses the store's hosts, and the
  store browser can't look them up (browser.HOST_RULES; not behind a proxy, which looks names up itself, where the
  adapter's refusal to open its browser for the store is what holds).

Official builds also obey a signed capability policy (capability_policy.py), through the same check (why_not): it
can switch a store's capabilities off one by one, never on, and RETIRED always wins over it.

What Hoard has of the store already stays yours, as it was: its products in your library, their downloaded files,
tags, sets, projects and pictures Hoard saved. They're managed by hand from now on: you download a purchase on the
store's own site, in your own browser, and add its files to Local.

Jinxxy (December 2026): asked for permission for Hoard's integration and to list Hoard, Jinxxy said that automated
access to customer accounts, including inventory reads, scheduled checks and automated downloads, isn't allowed on
Jinxxy, and that it wouldn't make an exception. Hoard 5.2.1 retires it.
"""
from __future__ import annotations

from urllib.parse import urlparse

# The retired stores: what Hoard says when one is asked for.
RETIRED = {
    "jinxxy": "Jinxxy doesn't allow apps to sign in to, read or download from its customers' accounts, so Hoard no "
              "longer does (5.2.1). What you have from Jinxxy stays in your library. Download new purchases on "
              "jinxxy.com in your own browser, and add their files to Local.",
}
# Each retired store's sites: the domain and every host under it.
HOSTS = {
    "jinxxy": ("jinxxy.com", "jinxxy-cdn.com"),
}


def online(store) -> bool:
    """Whether Hoard may reach a store online (sign in, read, check or download). Local and stores Hoard has never
    heard of aren't retired: what they may do is up to their own code."""
    return str(store or "").lower() not in RETIRED


def why(store) -> str:
    """What Hoard says when a retired store is asked for ("" for one that isn't)."""
    return RETIRED.get(str(store or "").lower(), "")


# What each task asks of a store, as the capability policy names it (capability_policy.py). A task of several steps
# names each step's: it starts for a store while any of them is on, and each step checks its own as it comes (a Sync
# reads the library, then downloads; the routine check reads it, then checks for updates), so a step that's off is
# left out, saying why, rather than failing.
TASK_CAPABILITIES = {"refresh": ("inventory_sync",), "quick-refresh": ("inventory_sync",),
                     "sync": ("inventory_sync", "downloads"), "download": ("downloads",), "check-updates": ("downloads",),
                     "list-files": ("downloads",), "login": ("authentication",), "wishlists": ("wishlist_sync",),
                     "quick-wishlist": ("wishlist_sync",), "links": ("metadata_fetch",),
                     "free": ("downloads", "inventory_sync"),
                     "routine": ("inventory_sync", "downloads")}


def why_not(store, capability=None) -> str:
    """Why Hoard may not do this with a store now, or "" when it may: the single check every store operation goes
    through (the adapters, the tasks, the network). First what this build does (RETIRED: never, whatever else
    says); then, for a capability, the signed policy (capability_policy.py), which can only take more away."""
    if not online(store):
        return why(store)
    if capability is None:
        return ""
    from ..capability_policy import restriction
    return restriction(str(store or "").lower(), capability)


def allowed(store, capability=None) -> bool:
    """Whether Hoard may do this with a store now (why_not says why not)."""
    return not why_not(store, capability)


def task_why_not(task: str, store) -> str:
    """Why a task may not start for a store now, or "" when it may: one of its steps' capabilities is on
    (TASK_CAPABILITIES; a task that names none needs only the store to be online)."""
    reasons = [why_not(store, c) for c in TASK_CAPABILITIES.get(task) or (None,)]
    return "" if any(not r for r in reasons) else reasons[0]


def stores_for(task: str, stores) -> list:
    """The stores of a list a task may reach now: online ones, where one of its steps' capabilities is on."""
    return [s for s in stores or [] if s == "all" or not task_why_not(task, s)]


def store_of_url(url) -> str:
    """The store whose site (or image host) an address is on, or "": what a page or picture fetch is for."""
    try:
        host = (urlparse(str(url or "")).hostname or "").rstrip(".").lower()
    except ValueError:
        return ""
    if not host:
        return ""
    from ..safety import store_sites   # (and a store's sites you added: a Payhip shop on its own domain)
    from ..sets import STORE_IMAGE_HOSTS
    for store, sites in store_sites().items():
        if any(host == s or host.endswith("." + s) for s in (*sites, *STORE_IMAGE_HOSTS.get(store, ()))):
            return store
    return retired_host(host)


def online_stores(stores) -> list:
    """The stores of a list Hoard may reach ("all" stays: each store in it is checked as it's reached)."""
    return [s for s in stores or [] if online(s)]


def retired_host(host) -> str:
    """The retired store whose site host is ("" for none): jinxxy.com, www.jinxxy.com, jinxxy-c.jinxxy-cdn.com..."""
    h = str(host or "").strip().lower().rstrip(".")
    if h.startswith("[") or not h:
        return ""
    h = h.split(":")[0] if h.count(":") == 1 else h   # (a port given with it)
    for store, domains in HOSTS.items():
        if any(h == d or h.endswith("." + d) for d in domains):
            return store
    return ""


def retired_url(url) -> str:
    """The retired store whose site an address is on ("" for none, and for anything that isn't an address)."""
    try:
        return retired_host(urlparse(str(url or "")).hostname or "")
    except ValueError:
        return ""


class Retired(ValueError):
    """Something asked to reach a retired store: refused, with what Hoard says about it."""

    def __init__(self, store: str):
        super().__init__(why(store) or f"Hoard no longer reaches {store}.")
        self.store = store
