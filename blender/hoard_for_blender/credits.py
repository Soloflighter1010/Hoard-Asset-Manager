"""The credits list: the creators of what a .blend file uses, ready to paste where you share it. The same list Hoard for
Unity makes for a project. No Blender in this file.
"""
from __future__ import annotations

import re

from .library import label
from .shared import rules

STYLES = ("LIST", "MARKDOWN", "CREATOR")


def _link(store: str, url) -> str | None:
    """A link worth printing: the product's public page on its store, never a page of the buyer's own, and nothing in it
    that could end it early in what's pasted."""
    if not isinstance(url, str) or re.search(r"[\s()<>]", url):
        return None
    stores = rules.STORE_LINK_SITES if store == "Local" else (store.lower(),)
    return next((u for u in (rules.product_link(s, url) for s in stores) if u), None)


def _md(text: str) -> str:
    """Text as itself in Markdown."""
    return re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~])", r"\\\1", text)


def write(used: list[dict], style: str = "LIST", title: str = "Assets used", nobody: str = "Unknown creator", none: str = "None yet.") -> str:
    """The list. used: [{"store", "name", "creator", "page"}], each product once (the first of a store and name wins),
    in order of creator, then name. The words it needs are given in the reader's language."""
    seen, rows = set(), []
    for u in used:
        name, creator = rules.clean_text(u.get("name"), 300), rules.clean_text(u.get("creator"), 200) or nobody
        store = rules.clean_text(u.get("store"), 40)
        if name and (store, name.casefold()) not in seen:
            seen.add((store, name.casefold()))
            rows.append((creator, name, label(store), _link(store, u.get("page"))))
    rows.sort(key=lambda r: (r[0].casefold(), r[1].casefold()))
    if style == "MARKDOWN":
        lines = ["## " + _md(title), ""] + [
            f"- {f'[{_md(n)}]({u})' if u else _md(n)} by {_md(c)}" + (f" ({_md(s)})" if s and s != "Local" else "") for c, n, s, u in rows]
        return "\n".join(lines if rows else [*lines, f"_{_md(none)}_"]) + "\n"
    if style == "CREATOR":
        by: dict[str, tuple[str, list[str]]] = {}
        for c, n, _s, _u in rows:
            by.setdefault(c.casefold(), (c, []))[1].append(n)
        body = [f"{c}: {', '.join(names)}" for c, names in by.values()]
    else:
        body = [f"- {n} by {c}" + (f" ({s})" if s and s != "Local" else "") + (f" {u}" if u else "") for c, n, s, u in rows]
    return "\n".join([title, *(body or [none])]) + "\n"
