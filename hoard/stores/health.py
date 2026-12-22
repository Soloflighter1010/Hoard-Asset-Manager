"""Store health with fixed failure codes; account details never enter reports."""
from __future__ import annotations

import json
import re
from urllib.parse import urlencode

from .. import storage
from ..common import now_iso
from ..paths import data_dir
from ..safety import DataFileError

PROBLEMS = {
    "signin": "Sign in again, then retry.",
    "blocked": "The store blocked its automated browser.",
    "network": "The store could not be reached.",
    "layout": "The store page could not be read.",
    "empty": "The store returned no items, so the previous library was kept.",
    "partial": "Some products couldn't be read or downloaded.",
    "closed": "Its window was closed before Hoard finished.",
}
OPERATIONS = ("library", "wishlists", "list_files", "download_file", "check_updates")
# The end of a store problem's prefilled issue (issue #542: a report with only "layout" in it couldn't be acted on).
REPORT_NOTE = ("Support report: in Hoard, choose Create report beside the store's message in Stores, look the ZIP over, "
               "then attach it here. When a store's page couldn't be read, the report has that page's layout with "
               "every word, number and address blanked, which is what a fix needs.\n")


def classify(error: Exception) -> str:
    """Use exception types, never their possibly private message or URL, for a report. An error can say which it is
    (health_problem): Payhip's sign-in check going round in a loop is a sign-in, not a page Hoard couldn't read."""
    from ..common import NotLoggedIn
    from ..browser import Blocked
    from ..net import is_network_error
    if getattr(type(error), "health_problem", "") in PROBLEMS:
        return type(error).health_problem
    if isinstance(error, NotLoggedIn):
        return "signin"
    if isinstance(error, Blocked):
        return "blocked"
    if type(error).__name__ == "TargetClosedError":   # (its window was closed, or the browser went: not the page's layout)
        return "closed"
    return "network" if is_network_error(error) else "layout"


_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,59}", re.A)
_BROWSER_CODE = re.compile(r"(?:net::)?(ERR_[A-Z0-9_]{1,56})", re.A)


def detail(error: BaseException) -> str:
    """What kind of error it was, for a report (issue #542: "layout" alone said nothing of why): its class's name, as
    Hoard or the browser's library wrote it, and the browser's own error code (ERR_TOO_MANY_REDIRECTS), when it has
    one. Never its message, which can name a shop, a product or an address."""
    kind = type(error).__name__
    code = getattr(error, "code", "")
    found = _BROWSER_CODE.fullmatch(code) if isinstance(code, str) else None
    return " ".join([*([kind] if _NAME.fullmatch(kind) else []), *([found.group(1)] if found else [])])


def _clean_detail(value) -> str:
    """A kept detail, only while it's still the shape detail() gives (store-health.json can be edited)."""
    if not isinstance(value, str):
        return ""
    words = value.split(" ")
    return value if len(words) <= 2 and all(_NAME.fullmatch(w) for w in words) else ""


def _load() -> dict:
    """store-health.json as {store: {operation: {...}}}, each part checked; a file that's damaged or of another shape
    (edited, or cut short by a crash) is read as no record, never an error for the Library or a store's read."""
    path = data_dir() / "store-health.json"
    try:
        data = storage.read_document(path) if storage.exists(path) else {}
    except (DataFileError, OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {store: {op: info for op, info in ops.items() if op in OPERATIONS and isinstance(info, dict)}
            for store, ops in data.items() if isinstance(store, str) and isinstance(ops, dict)}


def record(store: str, operation: str, problem: str = "", error: BaseException | None = None) -> None:
    """Save only a known store, operation, timestamp and fixed failure category, and with a failure, what kind of
    error it was (detail: never its message)."""
    from . import adapters
    if store not in adapters() or operation not in OPERATIONS or problem and problem not in PROBLEMS:
        raise ValueError("unknown store health category")
    path = data_dir() / "store-health.json"
    with storage.metadata_lock:
        data = _load()
        item = data.setdefault(store, {})
        previous = item.get(operation, {})
        item[operation] = {"last_attempt": now_iso(), "last_success": previous.get("last_success", ""), "problem": problem}
        if problem and error is not None and detail(error):
            item[operation]["detail"] = detail(error)
        if not problem:
            item[operation]["last_success"] = item[operation]["last_attempt"]
        storage.write_document(path, json.dumps(data))


def snapshot() -> dict:
    """Health shown in Stores, including an account-free, prefilled issue link on failure."""
    from . import adapters
    from .. import __version__
    data = _load()
    result = {}
    for store, adapter in adapters().items():
        operations = {}
        for operation in OPERATIONS:
            info = data.get(store, {}).get(operation)
            if not isinstance(info, dict):
                continue
            problem = info.get("problem") if info.get("problem") in PROBLEMS else ""
            clean = {k: info[k][:40] if isinstance(info.get(k), str) else "" for k in ("last_attempt", "last_success")}
            kind = _clean_detail(info.get("detail")) if problem else ""
            clean.update(problem=problem, message=PROBLEMS.get(problem, ""), detail=kind)
            if problem:
                body = (f"Hoard: {__version__}\nStore: {adapter.label}\nOperation: {operation}\nFailure: {problem}\n"
                        + (f"Error: {kind}\n" if kind else "") + "\nWhat happened:\n\n\n" + REPORT_NOTE)
                clean["report_url"] = "https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues/new?" + urlencode({
                    "title": f"[Store]: {adapter.label} {operation}", "body": body})
            operations[operation] = clean
        result[store] = {"operations": operations, "capabilities": adapter.capabilities}
    return result
