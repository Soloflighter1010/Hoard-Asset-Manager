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
# Stores whose public pages Hoard holds back links to while it waits for the store to say whether it may: a shared
# set carries its products' names without their pages (and a set shared before isn't taken with them), a Local
# product can't be given one of its pages, and no search opens its site. Its products' pages already in your
# library, sets and Local stay as they were. (Jinxxy: asked on December 18, 2026, with saved inventory pages and
# product-info files. No answer means no.)
LINKS_HELD = {
    "jinxxy": "Hoard doesn't take links to Jinxxy's pages for now, while it waits for Jinxxy to say whether it may.",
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


def links_held(store) -> str:
    """Why Hoard doesn't take links to a store's pages for now (LINKS_HELD), or "" for a store whose it takes."""
    return LINKS_HELD.get(str(store or "").lower(), "")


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
