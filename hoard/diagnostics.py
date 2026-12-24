"""Local, privacy-first diagnostics and support-report export.

Support reports are built entirely on the user's computer. The raw diagnostic data never leaves Hoard;
only the sanitized files written into a report ZIP are intended to be shared.
"""
from __future__ import annotations

import json
import os
import platform
import re
import secrets
import shutil
import sys
import tempfile
import threading
import time
import traceback as traceback_module
import zipfile
from pathlib import Path
from typing import Iterable

from . import __version__
from . import i18n, paths, storage, themes
from .paths import data_dir, documents_dir, log_files
from .safety import scrub, write_file_safely


_HOOKS_INSTALLED = False
_HOOK_LOCK = threading.Lock()
_INCIDENT_LOCK = threading.Lock()
STARTED = time.time()   # (this run of Hoard: the problems since then are the ones the bar's mascot lists)
_RECORDED = 0           # (how many it has recorded since: /api/status says, so the page asks for them only when one's new)


MAX_LOG_BYTES = 350 * 1024
MAX_OLD_LOG_BYTES = 175 * 1024
MAX_INCIDENTS = 40
MAX_EXPORTED_INCIDENTS = 10
MAX_PREVIEW_CHARS = 20_000
MAX_ANON_TERMS = 60_000   # names a report hides (products, creators, file names): a big library's, with room


def install_exception_hooks() -> None:
    """Record uncaught main-thread and worker-thread exceptions locally before Python handles them normally."""
    global _HOOKS_INSTALLED
    with _HOOK_LOCK:
        if _HOOKS_INSTALLED:
            return
        previous_main = sys.excepthook
        previous_thread = getattr(threading, "excepthook", None)

        def main_hook(exc_type, exc_value, exc_tb):
            """Record a crash of the program itself, then let Python report it as usual."""
            if isinstance(exc_value, BaseException):
                record_exception(exc_value, area="uncaught", task="application", include_traceback=True)
            previous_main(exc_type, exc_value, exc_tb)

        sys.excepthook = main_hook
        if previous_thread is not None:
            def thread_hook(args):
                """Record a crash of one of Hoard's threads, then let Python report it as usual."""
                exc = args.exc_value
                if isinstance(exc, BaseException):
                    record_exception(exc, area="uncaught-thread", task=args.thread.name, include_traceback=True)
                previous_thread(args)
            threading.excepthook = thread_hook
        _HOOKS_INSTALLED = True


def support_report_dir() -> Path:
    """A user-visible local folder for reports. Reports are exported outside Hoard's private app-data.

    This is still entirely local: Hoard never uploads the file. Keeping the export in the user's
    Documents/Hoard folder makes the result easy to find and attach to a bug report.
    """
    from .paths import placed
    return placed("reports") or documents_dir() / "Hoard" / "Support Reports"   # (or where you moved it: #385)


def incidents_file() -> Path:
    """The local incident history. It never leaves Hoard except through this module's sanitizer."""
    return data_dir() / "diagnostics" / "incidents.jsonl"


def _clip(text: object, limit: int = 6000) -> str:
    """Text cut to limit characters, saying so where it was cut."""
    value = str(text or "")
    return value if len(value) <= limit else value[:limit] + "\n[truncated]"


def _path_text(path: Path | None) -> tuple[str, str]:
    """A path as it resolves, and as it was given (both blank for none), to recognise either in a report."""
    try:
        resolved = str(path.resolve()) if path is not None else ""
        return resolved, str(path) if path is not None else ""
    except (OSError, RuntimeError, ValueError):
        return str(path or ""), str(path or "")


def _replace_paths(text: str, cfg: dict | None = None) -> str:
    """Replace known local paths and generic user-path prefixes with stable placeholders."""
    replacements: list[tuple[str, str]] = []
    for path, label in ((data_dir(), "<HOARD_DATA>"), (support_report_dir(), "<SUPPORT_REPORTS>"),
                        (Path.home(), "<HOME>")):
        resolved, literal = _path_text(path)
        for value in {resolved, literal}:
            if value:
                replacements.append((value, label))
    if cfg is not None:
        try:
            from .config import root_dir
            resolved, literal = _path_text(root_dir(cfg))
            for value in {resolved, literal}:
                if value:
                    replacements.append((value, "<DOWNLOADS>"))
        except Exception:
            pass
        try:   # the other library folders (hoard/libraries.py): "D:\\Avatars\\Hoard" names a drive and a folder of yours
            from .libraries import other_folders
            for n, folder in enumerate(other_folders(cfg), 1):
                resolved, literal = _path_text(folder)
                for value in {resolved, literal}:
                    if value:
                        replacements.append((value, f"<LIBRARY_{n}>"))
        except Exception:
            pass

    # Longest first so a parent such as <HOME> doesn't win before a more specific Hoard path.
    for old, new in sorted(replacements, key=lambda pair: len(pair[0]), reverse=True):
        text = text.replace(old, new).replace(old.replace("\\", "/"), new)
        if "\\" in old:
            # any run of separators: a path in an error message is often written with doubled backslashes
            # (C:\\Users\\name, as Python shows a path inside quotes), and in 2.8.4 those got through
            text = re.sub(re.escape(old).replace(r"\\", r"[\\\\/]+"), new, text, flags=re.I)
    # Catch conventional absolute user-profile paths that weren't discoverable above, doubled backslashes included.
    text = re.sub(r"(?i)(?:[A-Z]:[\\/]+Users[\\/]+)[^\\/'\"\r\n]+", r"<WINDOWS_USER>", text)
    text = re.sub(r"(?i)(?:/home/|/Users/)[^/'\"\r\n]+", r"<USER>", text)
    return text


def _redact_credentials(text: str) -> str:
    """Remove credential-shaped values from logs and exception text."""
    patterns = (
        (re.compile(r"(?i)(authorization\s*[:=]\s*(?:bearer|basic)\s+)[^\s,]+"), r"\1[credential]"),
        (re.compile(r"(?i)(cookie\s*[:=]\s*)[^\r\n]+"), r"\1[credential]"),
        (re.compile(r"(?i)(x-api-key\s*[:=]\s*)[^\s,]+"), r"\1[credential]"),
        (re.compile(r"(?i)\b(api[_ -]?key|access[_ -]?token|refresh[_ -]?token|token|secret|password|passwd|credential)\b\s*[:=]\s*[^\s,;&]+"),
         r"\1=[credential]"),
        # "token abc123..." without a colon: only a value that looks like one (long, no spaces), so a name such as
        # "Secret Fox Avatar" keeps its words
        (re.compile(r"(?i)\b(token|secret)\b\s+[A-Za-z0-9._~+/=-]{16,}"), r"\1 [credential]"),
        # a Gumroad purchase's download link opens it for anyone (a receipt's: receipts.py)
        (re.compile(r"(?i)(gumroad\.com/(?:d|r|s|read|zip)/)[A-Za-z0-9]{16,64}"), r"\1[link]"),
    )
    for pattern, replacement in patterns:
        text = pattern.sub(replacement, text)
    return text


_STORE_TAGS = ("[Booth]", "[Gumroad]", "[Jinxxy]", "[Payhip]", "[itch.io]")
_STORE_LABELS = ("Booth", "Gumroad", "Jinxxy", "Payhip", "itch.io")
_ASSET_PREFIXES = ("would update", "would download", "updated:", "saved:", "downloaded:", "downloading:", "failed:")


def _store_line(line: str) -> tuple[str, str, str] | None:
    """A "[Store] creator / asset" log line split into (lead, creator, asset), or None when it isn't one.
    Read with string operations, not a pattern: a pattern for this can take very long on a line with a long run of
    spaces, and support reports read whatever the logs hold."""
    rest = line.lstrip()
    tag = next((t for t in _STORE_TAGS if rest.startswith(t)), None)
    if tag is None:
        return None
    after = rest[len(tag):]
    body = after.lstrip()
    if body == after or not body:   # the tag needs space after it, then something
        return None
    lead = line[:len(line) - len(body)]
    slash = body.find("/", 1)   # the creator is at least one character
    while slash >= 0:
        asset = _after_slash(body[slash + 1:])
        if asset:
            return lead, body[:slash].rstrip(), asset
        slash = body.find("/", slash + 1)
    gap = len(after) - len(body)
    if body.startswith("/") and gap >= 2 and _after_slash(body[1:]):   # no creator: "[Booth]  / asset"
        return lead[:-1], lead[-1], _after_slash(body[1:])
    return None


def _summary_line(line: str) -> tuple[str, str] | None:
    """A line of the summary a sync ends with ("  - Booth: creator / product / file - why") split into (lead, the
    rest after the store's name), or None. These name products and creators too, in their own format."""
    rest = line.lstrip()
    if not rest.startswith("- "):
        return None
    body = rest[2:]
    label = next((x for x in _STORE_LABELS if body.startswith(x + ": ")), None)
    if label is None:
        return None
    item = body[len(label) + 2:]
    return line[:len(line) - len(item)], item


def _anon_summary(item: str, anon) -> str:
    """Hide the names in a summary line's item: "creator / product / file - why" (and the shorter "product /
    file - why" and "creator / product - why"). The reason after " - " stays, for what went wrong. An item without
    " / " is left to the library's own names (see _ReportSanitizer.text)."""
    parts = item.split(" / ")
    if len(parts) < 2:
        return item
    last, reason = (parts[-1].split(" - ", 1) + [None])[:2]
    first = parts[0]
    names = [anon(first, "CREATOR" if len(parts) >= 3 else None)] + [anon(p, "ASSET") for p in parts[1:-1]]
    names.append(anon(last, "ASSET"))
    return " / ".join(names) + (f" - {reason}" if reason is not None else "")


def _after_slash(text: str) -> str:
    """The asset part after a store line's slash: trimmed, or its last space if it's only spaces; "" if empty."""
    return text.strip() or text[-1:]


def _asset_line(line: str) -> tuple[str, str] | None:
    """A "saved: asset" (downloaded:, failed:, would update ...) log line split into (lead, asset), or None."""
    rest = line.lstrip()
    low = rest.lower()
    prefix = next((p for p in _ASSET_PREFIXES if low.startswith(p)), None)
    if prefix is None:
        return None
    after = rest[len(prefix):]
    body = after.strip()
    if not after or not after[0].isspace():
        return None
    if not body:   # only spaces after it: nothing to hide
        return line, ""
    lead = line[:len(line) - len(after.lstrip())]
    return lead, body


def _local_line(line: str) -> tuple[str, str, str] | None:
    """Local's "Local: added <name> (3 files, ...)" and "Local: left out <path in your folder> (why)" split into
    (lead, the name or path, the rest from its last " ("), or None."""
    rest = line.lstrip()
    prefix = next((p for p in ("Local: added ", "Local: left out ") if rest.startswith(p)), None)
    if prefix is None:
        return None
    body = rest[len(prefix):]
    cut = body.rfind(" (")
    name, tail = (body[:cut], body[cut:]) if cut > 0 else (body, "")
    return line[:len(line) - len(body)], name, tail


def _progress_line(line: str) -> tuple[str, str] | None:
    """A download progress bar ("name.unitypackage:  82%|####  | 1.00M/1.22M ...") split into (name, the rest), or
    None. Found with string operations (see _store_line): the file name is whatever comes before ": " and a
    percentage followed by "|"."""
    at = line.find("%|")
    if at < 0:
        return None
    colon = line.rfind(": ", 0, at)
    if colon < 0 or not line[colon + 2:at].strip().isdigit():
        return None
    return line[:colon], line[colon:]


def _anon_assets(text: str, creators: dict[str, str] | None = None, assets: dict[str, str] | None = None) -> str:
    """Hide likely purchased asset names in common Hoard log lines while keeping repeated references stable."""
    creators = creators if creators is not None else {}
    assets = assets if assets is not None else {}

    def anon(mapping: dict[str, str], value: str, label: str) -> str:
        """A name from a log line, as its placeholder (<ASSET_001>), the same one each time it's seen."""
        clean = value.strip()
        if not clean or len(clean) > 240 or _placeholders_only(clean):   # (one the report already gave it)
            return value
        key = clean.casefold()
        if key not in mapping:
            mapping[key] = f"<{label}_{len(mapping) + 1:03d}>"
        return mapping[key]

    def anon_either(value: str, label: str | None) -> str:
        """A name the summary doesn't label: a creator if it's already known as one, else a product."""
        if label is None:
            label = "CREATOR" if value.strip().casefold() in creators else "ASSET"
        return anon(creators if label == "CREATOR" else assets, value, label)

    lines: list[str] = []
    for line in text.splitlines():
        summary = _summary_line(line)
        if summary:
            lines.append(summary[0] + _anon_summary(summary[1], anon_either))
            continue
        local = _local_line(line)
        if local:
            lines.append(local[0] + (anon(assets, local[1], "ASSET") if local[1].strip() else local[1]) + local[2])
            continue
        bar = _progress_line(line)
        if bar:   # a download's progress bar starts with the file's name
            lines.append(f"{anon(assets, bar[0], 'ASSET') if bar[0].strip() else bar[0]}{bar[1]}")
            continue
        store = _store_line(line)
        if store:
            lead, creator, asset = store
            line = f"{lead}{anon(creators, creator, 'CREATOR')} / {anon(assets, asset, 'ASSET')}"
        else:
            saved = _asset_line(line)
            if saved and not saved[1].startswith("["):
                line = saved[0] + anon(assets, saved[1], "ASSET")
        lines.append(line)
    return "\n".join(lines)


_LETTER = re.compile(r"[A-Za-z]")
_PLACEHOLDER = re.compile(r"(?:<[A-Z]+(?:_\d+)?>)+")


def _placeholders_only(text: str) -> bool:
    """Is this only the report's own placeholders ("<CREATOR_001>", "<ASSET_002> / <FILE_003>")?"""
    words = [w for w in re.split(r"[\s/\\]+", text) if w]
    return bool(words) and all(_PLACEHOLDER.fullmatch(w) for w in words)
# what a path in the downloads folder or a library folder may say as it is: the store folders, Hoard's own files and
# folders, and the report's placeholders; any other part of it (a creator, a product, a file) is hidden
_STORE_FOLDERS = ("Booth", "Gumroad", "Jinxxy", "Payhip", "Itch", "Local")
_PATH_KEEP = re.compile(r"(?:<[A-Z]+(?:_\d+)?>)+|_Previous versions|_manifest\.json|_manifest\.changed-[\w.-]+|"
                        r"catalog\.json|asset\.json|_thumbnail\.\w+|_linked|\d{4}-\d{2}-\d{2} \d{6}(?:-\d+)?|" +
                        "|".join(_STORE_FOLDERS))
_IN_LIBRARY = re.compile(r"(?m)(<DOWNLOADS>|<LIBRARY_\d+>|(?<![\w<>/\\.-])(?:" + "|".join(_STORE_FOLDERS) + r")(?=[\\/]))"
                         r"([\\/][^'\"\r\n]*?)(?=:\s|:$|['\"]|\s(?:in|to|from)\s|$)")


def _anon_paths(text: str) -> str:
    """Paths in the downloads folder and the other library folders (and the same paths written from a store's folder,
    "Booth/creator/product/file"), with every part that isn't a store folder, one of Hoard's own or a placeholder
    hidden: a product, file or creator the report doesn't know by name (deleted since, say) still isn't shown."""
    def path(m: re.Match) -> str:
        """A path in a log line, with every folder and file name but Hoard's own replaced by <NAME>."""
        parts = re.split(r"([\\/]+)", m.group(2))
        return m.group(1) + "".join(p if not p or p[0] in "\\/" or _PATH_KEEP.fullmatch(p) else "<NAME>" for p in parts)
    return _IN_LIBRARY.sub(path, text)


def _trie_pattern(words: Iterable[str]) -> str:
    """One expression matching any of these words, longest first, as a tree of their letters: one pass over a log
    whatever the number of words (an expression of thousands of alternatives tries each at every character)."""
    root: dict = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
        node[""] = True

    def build(node: dict) -> str:
        """The pattern for the names under this node of the trie, longest first."""
        end = node.get("") is True
        branches = [re.escape(ch) + build(child) for ch, child in sorted((k, v) for k, v in node.items() if k)]
        if not branches:
            return ""
        body = branches[0] if len(branches) == 1 else "(?:" + "|".join(branches) + ")"
        return f"(?:{body})?" if end else body
    import sys as _sys
    limit = _sys.getrecursionlimit()
    _sys.setrecursionlimit(max(limit, 2000))   # (a name is at most 240 characters: two frames each)
    try:
        return build(root)
    finally:
        _sys.setrecursionlimit(limit)


class _ReportSanitizer:
    """Sanitizer used for one report, keeping the same anonymization mapping across all exported files."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.creators: dict[str, str] = {}
        self.assets: dict[str, str] = {}
        self.files: dict[str, str] = {}
        self._known: dict[str, str] = {}   # every name it hides -> its placeholder
        # two expressions: the names known before reading anything (the library's and the downloads': built once,
        # which takes a moment for a big library), and those the logs' own lines turn up (few, built again as found)
        self._groups: dict[str, set[str]] = {"seeded": set(), "found": set()}
        self._patterns: dict[str, re.Pattern | None] = {"seeded": None, "found": None}
        self._dirty: set[str] = set()

    def _add(self, value: object, label: str) -> None:
        """Note a name from the library (a creator, a product or a file), to hide wherever it shows in the report."""
        clean = str(value or "").strip()
        if len(clean) < 3 or len(clean) > 240 or len(self._known) >= MAX_ANON_TERMS:
            return
        # Hoard's own words, not yours: "You" is Local's creator when a product names none (hoard/local.py), and hiding it
        # hid every "you" in the report's own lines
        if clean.casefold() in {"unknown creator", "unknown", "asset", "product", "untitled", "you"}:
            return
        key = clean.casefold()
        mapping = {"CREATOR": self.creators, "FILE": self.files}.get(label, self.assets)
        if key not in mapping and key not in self._known:
            placeholder = f"<{label}_{len(mapping) + 1:03d}>"
            mapping[key] = placeholder
            self._remember(key, placeholder, "seeded")

    def _remember(self, key: str, placeholder: str, group: str) -> None:
        """Note a name's placeholder, in its group (seeded from the library, or found in the report)."""
        self._known[key] = placeholder
        self._groups[group].add(key)
        self._dirty.add(group)

    def seed_library(self, lib) -> None:
        """Note every creator and product name in the library, to hide them in the report."""
        try:
            items, _stores = lib.snapshot()
        except Exception:
            return
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            self._add(item.get("creator"), "CREATOR")
            self._add(item.get("name"), "ASSET")

    def seed_downloads(self) -> None:
        """Every downloaded product's name, creator, folder and file names, from catalog.json (which lists every
        library folder's): your own products in Local, and products the library list doesn't have, are named in
        logs too, and so is each file."""
        try:
            from .config import root_dir
            data = json.loads((root_dir(self.cfg) / "catalog.json").read_text("utf-8"))
            entries = data.get("assets") if isinstance(data, dict) else None
        except (OSError, ValueError, TypeError, AttributeError):
            return
        for e in entries if isinstance(entries, list) else []:
            if not isinstance(e, dict):
                continue
            self._add(e.get("creator"), "CREATOR")
            self._add(e.get("name"), "ASSET")
            parts = str(e.get("folder") or "").split("/")   # "Booth/creator/product": as saved, which may differ
            if len(parts) >= 3:
                self._add(parts[1], "CREATOR")
            if len(parts) >= 2:
                self._add(parts[-1], "ASSET")
            if isinstance(e.get("location"), str):   # a folder of your own, listed where it is
                self._add(e["location"], "FOLDER")
        for e in entries if isinstance(entries, list) else []:   # (after every name: those matter most)
            for f in e.get("files") if isinstance(e, dict) and isinstance(e.get("files"), list) else []:
                self._add(str(f).replace("\\", "/").rsplit("/", 1)[-1], "FILE")

    def _replace_known(self, text: str) -> str:
        """The text with each name the report knows replaced by its placeholder."""
        for group in ("seeded", "found"):
            if group in self._dirty:
                keys = self._groups[group]
                self._patterns[group] = re.compile(_trie_pattern(keys), re.I) if keys else None
                self._dirty.discard(group)

        def name(m: re.Match) -> str:
            """A name found in the text, as its placeholder, only where it stands as a word of its own."""
            found, a, b = m.group(0), m.start(), m.end()
            # a name is hidden where it stands as a name: "Hair" in "Hair_v2.zip", not in "chair"
            if (_LETTER.match(found[0]) and a and _LETTER.match(text[a - 1])) or \
                    (_LETTER.match(found[-1]) and b < len(text) and _LETTER.match(text[b])):
                return found
            return self._known.get(found.casefold(), "<NAME>")
        for pattern in self._patterns.values():
            if pattern is not None:
                text = pattern.sub(name, text)
        return text

    def text(self, value: object, *, asset_names: bool = False, limit: int | None = None) -> str:
        """Text made safe for a report: credentials, paths and addresses hidden, and with asset_names, every product,
        creator and file name too."""
        clean = sanitize_text(value, self.cfg, asset_names=False, limit=limit)
        if not asset_names:
            return clean
        # every name the report knows, wherever it is; then Hoard's structured log lines (they name products it may
        # not know, such as one since deleted: each such name gets its own placeholder, here and everywhere after);
        # then what's left in paths.
        clean = self._replace_known(clean)
        clean = _anon_assets(clean, self.creators, self.assets)
        for mapping in (self.creators, self.assets):
            for key, placeholder in mapping.items():
                if key not in self._known:
                    self._remember(key, placeholder, "found")
        clean = self._replace_known(clean)
        return _anon_paths(_sanitize_urls(clean, asset_names=True))


def _sanitize_urls(text: str, *, asset_names: bool = False) -> str:
    """Keep public store hosts useful for debugging while hiding URL paths that commonly identify purchases."""
    if not asset_names:
        return text
    known_hosts = {"booth.pm", "gumroad.com", "jinxxy.com", "payhip.com", "itch.io"}
    seen_hosts: dict[str, str] = {}

    def replace(match):
        """A web address in a log line, as the report shows it: a store's host kept, any other host as a placeholder,
        never its path."""
        scheme = match.group(1)
        host = match.group(2).lower()
        # Never preserve an arbitrary hostname from a user's log. A stable placeholder still lets repeated
        # references be recognized without disclosing a private/custom storefront domain.
        if host in known_hosts or any(host.endswith("." + suffix) for suffix in known_hosts):
            return f"{scheme}{host}/<path>"
        if host not in seen_hosts:
            seen_hosts[host] = f"<URL_HOST_{len(seen_hosts) + 1:03d}>"
        return f"{scheme}{seen_hosts[host]}/<path>"

    return re.sub(r"(?i)\b(https?://)([a-z0-9.-]+)(?::\d+)?(?:/[^\s<>'\"]*)?", replace, text)


def sanitize_text(text: object, cfg: dict | None = None, *, asset_names: bool = False, limit: int | None = None) -> str:
    """Sanitize text for export. Raw content is never written to the support-report ZIP."""
    value = _clip(text, limit or 100_000)
    value = _replace_paths(value, cfg)
    value = _redact_credentials(value)
    value = scrub(value)
    value = _sanitize_urls(value, asset_names=asset_names)
    if asset_names:
        value = _anon_assets(value)
    return value


def sanitize_json(obj, cfg: dict | None = None) -> object:
    """Recursively sanitize a JSON-compatible value without changing its shape."""
    if isinstance(obj, dict):
        return {str(k): sanitize_json(v, cfg) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_json(v, cfg) for v in obj]
    if isinstance(obj, str):
        return sanitize_text(obj, cfg, asset_names=False, limit=10_000)
    return obj


def _read_tail(path: Path, max_bytes: int) -> str:
    """The end of a log file, at most max_bytes of it, saying where earlier lines were left out."""
    try:
        with path.open("rb") as fh:
            size = path.stat().st_size
            if size > max_bytes:
                fh.seek(-max_bytes, os.SEEK_END)
            data = fh.read(max_bytes)
        text = data.decode("utf-8", "replace")
        if size > max_bytes:
            text = "[earlier log lines omitted]\n" + text
        return text
    except (OSError, ValueError):
        return "[log unavailable]"


def _recent_incidents() -> list[dict]:
    """The last problems Hoard recorded (incidents.jsonl), newest last; what can't be read is skipped."""
    path = incidents_file()
    try:
        lines = path.read_text("utf-8", errors="replace").splitlines()[-MAX_INCIDENTS:]
    except OSError:
        return []
    incidents = []
    for line in lines:
        try:
            value = json.loads(line)
        except (ValueError, TypeError):
            continue
        if isinstance(value, dict):
            incidents.append(value)
    return incidents


def _write_incidents(incidents: Iterable[dict]) -> None:
    """Keep these problems as the incidents file, the last MAX_INCIDENTS of them."""
    path = incidents_file()
    payload = "".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) + "\n" for x in list(incidents)[-MAX_INCIDENTS:])
    write_file_safely(path, payload)


def record_exception(exc: BaseException, *, area: str = "unknown", task: str | None = None,
                     store: str | None = None, include_traceback: bool = True) -> dict:
    """Record one local incident and return its diagnostic fields for the current job state."""
    incident = {
        "id": "H-" + time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3).upper(),
        "time": time.time(),
        "area": str(area or "unknown")[:120],
        "task": str(task or "")[:80],
        "store": str(store or "")[:80],
        "type": type(exc).__name__[:120],
        "message": _clip(str(exc), 4000),
    }
    if include_traceback:
        frames = traceback_module.extract_tb(exc.__traceback__)
        lines = ["Traceback (most recent call last):"]
        for frame in frames:
            lines.append(f'  File "{frame.filename}", line {frame.lineno}, in {frame.name}')
        lines.append(f"{type(exc).__name__}: {str(exc)}")
        incident["traceback"] = _clip("\n".join(lines), 24_000)
    global _RECORDED
    try:
        with _INCIDENT_LOCK:   # read, added to and written as one step: two at once would each drop the other's
            history = _recent_incidents()
            history.append(incident)
            _write_incidents(history)
    except Exception:
        pass
    _RECORDED += 1
    return incident


def recorded_this_run() -> int:
    """How many problems Hoard has recorded since it opened (its /api/status: the page reads them when one's new)."""
    return _RECORDED


def problems_this_run(cfg: dict | None = None) -> list[dict]:
    """The problems Hoard recorded since it opened, oldest first, as the bar's mascot lists them (GET
    /api/diagnostics/problems): what happened, in what and when, sanitized as a support report is, and never the
    traceback (that stays for the report)."""
    keep = ("id", "time", "area", "task", "store", "type")
    return [{**{k: incident.get(k) for k in keep}, "message": sanitize_text(incident.get("message") or "", cfg, limit=600)}
            for incident in _recent_incidents() if isinstance(incident.get("time"), (int, float)) and incident["time"] >= STARTED]


def record_note(*, area: str, message: str, task: str | None = None, store: str | None = None) -> dict:
    """Record a non-exception problem locally, for failures that are intentionally handled by Hoard."""
    return record_exception(RuntimeError(message), area=area, task=task, store=store, include_traceback=False)


def _environment(cfg: dict, sanitizer: _ReportSanitizer) -> dict:
    """What a report says about this copy of Hoard and the computer: versions, the window, the app or source, how
    sign-ins are protected, and Windows' own protections."""
    import importlib.metadata as metadata
    try:
        playwright_version = metadata.version("playwright")
    except Exception:
        playwright_version = None
    try:
        import webview
        # pywebview has no __version__: its package details give it, and where a packaged app left those out,
        # "installed" still tells it apart from a WebView that's missing (in 2.8.4 both said "not installed")
        try:
            webview_version = metadata.version("pywebview")
        except Exception:
            webview_version = getattr(webview, "__version__", None) or "installed"
    except Exception:
        webview_version = None
    frozen = bool(getattr(__import__("sys"), "frozen", False))
    try:
        from .browser import signin_protection
        signins_note = signin_protection(cfg)
    except Exception:
        signins_note = None
    return {
        "hoard_version": __version__,
        "platform": platform.system(),
        "platform_release": platform.release(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "playwright": playwright_version,
        "webview": webview_version,
        "desktop_app": frozen,
        "store_signin_protection": sanitizer.text(signins_note or "unknown"),
        "downloads_folder_exists": _downloads_exists(cfg),
        "metadata": storage.report_state(),
        **({"windows_security": windows_security()} if platform.system() == "Windows" else {}),
    }


def windows_security() -> dict:
    """Issue #229: whether Smart App Control and Memory integrity (Core isolation) are on, as Windows' registry says,
    for a report about something Windows stopped. ("unknown" when it doesn't say: an older Windows, say.)"""
    try:
        import winreg
    except ImportError:
        return {}

    def read(path: str, name: str):
        """A value from the registry (HKEY_LOCAL_MACHINE), or None when it isn't there."""
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as key:
                return winreg.QueryValueEx(key, name)[0]
        except OSError:
            return None
    sac = read(r"SYSTEM\CurrentControlSet\Control\CI\Policy", "VerifiedAndReputablePolicyState")
    hvci = read(r"SYSTEM\CurrentControlSet\Control\DeviceGuard\Scenarios\HypervisorEnforcedCodeIntegrity", "Enabled")
    return {"smart_app_control": {0: "off", 1: "on", 2: "evaluation"}.get(sac, "unknown"),
            "memory_integrity": {0: "off", 1: "on"}.get(hvci, "unknown")}


def _downloads_exists(cfg: dict) -> bool:
    """Is the downloads folder there?"""
    try:
        from .config import root_dir
        return root_dir(cfg).is_dir()
    except Exception:
        return False


def _stores_summary(cfg: dict, lib, sanitizer: _ReportSanitizer) -> dict:
    """Each store, for a report: switched on or not, how many products, how it was read, and its last error (names
    hidden)."""
    try:
        _items, stores = lib.snapshot()
    except Exception:
        stores = {}
    summary = {}
    for store in ("booth", "gumroad", "jinxxy", "payhip", "itch"):
        info = stores.get(store, {}) if isinstance(stores.get(store, {}), dict) else {}
        option = cfg.get(store, {}) if isinstance(cfg.get(store), dict) else {}
        summary[store] = {
            "enabled": bool(option.get("enabled", True)),
            "library_count": info.get("count") if isinstance(info.get("count"), int) else 0,
            "source": info.get("source") if info.get("source") in ("import", "refresh") else None,
            "has_error": bool(info.get("error")),
            "error": sanitizer.text(info.get("error"), asset_names=True) if info.get("error") else None,
            **({"payhip_shop_count": len(info.get("found_shops", []))} if store == "payhip" and isinstance(info.get("found_shops"), list) else {}),
        }
    return summary


def _export_incident(incident: dict, sanitizer: _ReportSanitizer) -> dict:
    """Export incident history without carrying raw tracebacks or unsanitized exception data in JSON."""
    if not isinstance(incident, dict):
        return {}
    return {
        "id": sanitizer.text(incident.get("id")),
        "time": incident.get("time"),
        "area": sanitizer.text(incident.get("area")),
        "task": sanitizer.text(incident.get("task")),
        "store": sanitizer.text(incident.get("store")),
        "type": sanitizer.text(incident.get("type")),
        "message": sanitizer.text(incident.get("message"), asset_names=True),
        "has_traceback": bool(incident.get("traceback")),
    }


def _job_summary(job: dict, sanitizer: _ReportSanitizer) -> dict:
    """The task running (or last run), for a report: what it was, its store, and its message or error."""
    if not isinstance(job, dict):
        return {}
    keep = {"running", "task", "store", "message", "error", "sync", "scheduled"}
    out = {k: job.get(k) for k in keep if k in job}
    diagnostic = job.get("diagnostic") if isinstance(job.get("diagnostic"), dict) else {}
    if diagnostic:
        out["task"] = out.get("task") or diagnostic.get("task")
        out["store"] = out.get("store") or diagnostic.get("store")
        out["error"] = out.get("error") or diagnostic.get("message")
        out["incident_id"] = diagnostic.get("id")
    if isinstance(job.get("report"), dict):
        report = job["report"]
        out["report"] = {k: report.get(k) for k in ("new_assets", "new_files", "updated", "skipped", "failed") if k in report}
        if isinstance(report.get("problems"), list):
            out["report"]["problem_count"] = len(report["problems"])
    out["message"] = sanitizer.text(out.get("message"), asset_names=True)
    out["error"] = sanitizer.text(out.get("error"), asset_names=True)
    if out.get("store"):
        out["store"] = str(out["store"])[:80]
    return sanitize_json(out, sanitizer.cfg)


def _browser_in_use(cfg: dict) -> str | None:
    """The browser Hoard really starts for sign-ins on this computer (msedge, chrome or chromium)."""
    try:
        from .browser import use_channel
        return use_channel(cfg)
    except Exception:
        return None


def _settings_summary(cfg: dict) -> dict:
    """The settings a report needs to make sense of a problem: which stores are on, the browser, and the choices that
    change what Hoard does (never a path or a key)."""
    from .config import DEFAULT_CONFIG   # the defaults themselves, so this never says other than Hoard does
    from .jobs import routine_hours   # (here: jobs uses this module)
    from .library import STORES
    display = cfg.get("display") if isinstance(cfg.get("display"), dict) else {}
    return {
        "enabled_stores": [s for s in STORES if bool((cfg.get(s) or {}).get("enabled", True))],
        "browser_channel": cfg.get("browser_channel") or "automatic",
        "browser_in_use": _browser_in_use(cfg),
        "offline_images": bool(cfg.get("offline_images", DEFAULT_CONFIG.get("offline_images", True))),
        "check_for_updates": bool(cfg.get("check_for_updates", DEFAULT_CONFIG.get("check_for_updates", False))),
        "routine_hours": routine_hours(cfg),
        "request_delay": cfg.get("request_delay", DEFAULT_CONFIG.get("request_delay", 1.0)),
        "display_text_size": display.get("text_size", 100),
        "reduce_motion": bool(display.get("reduce_motion")),
        "pause_animations": bool(display.get("pause_animations")),
        "glow": display.get("glow") is not False,
        "store_colours": display.get("colours") if display.get("colours") in ("standard", "colourblind", "custom") else "standard",
        # (one of your own themes is "mine": its name, and so its id, is yours, and stays out of a report)
        "theme": "mine" if themes.theme_id(display.get("theme"), themes.mine(display.get("my_themes"))).startswith(themes.MINE)
                 else themes.theme_id(display.get("theme")), "theme_mode": themes.mode_id(display.get("mode")),
        "my_theme_count": len(themes.mine(display.get("my_themes"))),
        "language": i18n.setting(display.get("language")),
        "payhip_shop_count": len((cfg.get("payhip") or {}).get("shops") or []) if isinstance(cfg.get("payhip"), dict) else 0,
        "jinxxy_pattern_customized": ((cfg.get("jinxxy") or {}).get("item_link_pattern") !=
                                      DEFAULT_CONFIG["jinxxy"].get("item_link_pattern")),
    }


def _checks(cfg: dict) -> dict:
    """What a report checks is there: the window toolkit, Playwright's driver and browser, and where Hoard can write."""
    try:
        __import__("webview")
        window = True
    except Exception:
        window = False
    try:
        from playwright._impl._driver import compute_driver_executable
        node, cli = compute_driver_executable()
        playwright_driver = Path(node).is_file() and Path(cli).is_file()
    except Exception:
        playwright_driver = False
    try:
        root = data_dir()
        checks = {
            "app_data_exists": root.is_dir(),
            "logs_directory_exists": (root / "logs").is_dir(),
            "playwright_driver_available": playwright_driver,
            "webview_available": window,
        }
        from .config import root_dir
        checks["downloads_directory_exists"] = root_dir(cfg).is_dir()
        return checks
    except Exception:
        return {"app_data_exists": False, "logs_directory_exists": False, "playwright_driver_available": playwright_driver}


def create_support_report(cfg: dict, lib, job: dict | None = None, notes: str = "", context: dict | None = None,
                          others: list[dict] | None = None) -> dict:
    """Create a sanitized ZIP in the user's Support Reports folder and return its local metadata. job: the task it's
    about; others: what ran beside it, in Hoard's other lanes."""
    report_id = "H-" + time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3).upper()
    target_dir = support_report_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"Hoard-Support-Report-{time.strftime('%Y-%m-%d-%H%M%S')}-{secrets.token_hex(2)}.zip"
    final_path = target_dir / filename
    tmp_dir = Path(tempfile.mkdtemp(prefix=".hoard-report-", dir=str(target_dir)))
    try:
        effective_job = dict(job or {}) if isinstance(job, dict) else {}
        given_context = context if isinstance(context, dict) else {}
        if given_context.get("store") and not effective_job.get("store"):
            effective_job["store"] = str(given_context.get("store"))[:80]
        if given_context.get("error") and not effective_job.get("error"):
            effective_job["error"] = str(given_context.get("error"))[:4000]
        sanitizer = _ReportSanitizer(cfg)
        sanitizer.seed_library(lib)
        sanitizer.seed_downloads()
        # this launch's log (or the newest, when Hoard has a console), and the one before it
        logs = log_files()
        current = paths.current_log if paths.current_log and paths.current_log.exists() else (logs[0] if logs else None)
        previous = next((p for p in logs if p != current), None)
        application_log = (sanitizer.text(_read_tail(current, MAX_LOG_BYTES), asset_names=True)
                           if current else "[no log yet]")
        old_log_text = (sanitizer.text(_read_tail(previous, MAX_OLD_LOG_BYTES), asset_names=True)
                        if previous else None)

        report = {
            "report_id": report_id,
            "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "trigger": sanitizer.text(str(given_context.get("source") or "manual"))[:40],
            "notes": sanitizer.text(notes, asset_names=True, limit=5000),
            "environment": _environment(cfg, sanitizer),
            "settings": _settings_summary(cfg),
            "checks": _checks(cfg),
            "stores": _stores_summary(cfg, lib, sanitizer),
            "job": _job_summary(effective_job, sanitizer),
            "other_jobs": [_job_summary(o, sanitizer) for o in others or [] if o.get("message") or o.get("error")],
        }
        report["recent_incidents"] = [_export_incident(x, sanitizer) for x in _recent_incidents()[-MAX_EXPORTED_INCIDENTS:]]
        # a store page that couldn't be read, as Hoard kept it: its shape only (kept_pages), the report's store's or
        # every store's
        from . import kept_pages
        pages = kept_pages.kept(str(given_context.get("store") or "")[:40] or None)   # (only a store's name is one)
        report["store_pages"] = [{**info, "file": f"store-page-{info.get('store')}.html"} for info, _page in pages]

        files: dict[str, str] = {
            "README.txt": (
                "Hoard support report\n\n"
                "This ZIP was created locally by Hoard. It contains sanitized diagnostic information only.\n"
                "Hoard did not upload or transmit this report. Review the files before attaching them to a public issue.\n"
                "Passwords, cookies, API keys, account emails, local user paths and downloaded asset names are redacted.\n"
            ),
            "report.json": json.dumps(report, ensure_ascii=False, indent=2),
            "report.txt": _human_report(report),
            "application-log.txt": application_log,   # the report's own names (<CREATOR_001>...), as everywhere in it
        }
        if previous:   # the launch before
            files["application-old-log.txt"] = old_log_text or "[log unavailable]"
        # (its shape has no words left; the report's own sanitizer goes over it too, for any name of yours it knows)
        pages = [(info, sanitizer.text(page, asset_names=True, limit=kept_pages.MAX_PAGE + 200)) for info, page in pages]
        for info, page in pages:
            files[f"store-page-{info.get('store')}.html"] = page
        diagnostic = job.get("diagnostic") if isinstance(job, dict) else None
        if isinstance(diagnostic, dict):
            files["incident.txt"] = _incident_text(diagnostic, sanitizer)
            if diagnostic.get("traceback"):
                files["traceback.txt"] = sanitizer.text(diagnostic.get("traceback"), asset_names=True, limit=24_000)

        with zipfile.ZipFile(tmp_dir / "report.zip", "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        os.replace(tmp_dir / "report.zip", final_path)

        preview = files["report.txt"][:MAX_PREVIEW_CHARS]
        for info, page in pages:   # (how each page begins, to look at before sharing it)
            preview += f"\nHow store-page-{info.get('store')}.html begins:\n{page[:1500]}\n"
        preview = preview[:MAX_PREVIEW_CHARS + 1600 * len(pages)]
        return {"ok": True, "id": report_id, "filename": filename, "path": str(final_path),
                "preview": preview, "folder": str(target_dir), "file_count": len(files)}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def _incident_text(incident: dict, sanitizer: _ReportSanitizer) -> str:
    """One recorded problem, as the report's text says it."""
    lines = [
        f"Incident: {sanitizer.text(incident.get('id'))}",
        f"Time: {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime(float(incident.get('time', time.time()))))}",
        f"Area: {sanitizer.text(incident.get('area'))}",
        f"Task: {sanitizer.text(incident.get('task'))}",
        f"Store: {sanitizer.text(incident.get('store'))}",
        f"Type: {sanitizer.text(incident.get('type'))}",
        f"Message: {sanitizer.text(incident.get('message'), asset_names=True)}",
    ]
    return "\n".join(lines) + "\n"


def _human_report(report: dict) -> str:
    """The report's summary, as text for a person to read before sending it."""
    env = report["environment"]
    lines = [
        "Hoard Support Report",
        "====================",
        f"Report ID: {report['report_id']}",
        f"Generated: {report['generated_utc']}",
        "",
        "Environment",
        "-----------",
        f"Hoard: {env.get('hoard_version')}",
        f"Platform: {env.get('platform')} {env.get('platform_release')}",
        f"Architecture: {env.get('architecture')}",
        f"Python: {env.get('python')}",
        f"Playwright: {env.get('playwright') or 'unknown'}",
        f"WebView: {env.get('webview') or 'not installed/available'}",
        f"Desktop app: {'yes' if env.get('desktop_app') else 'no'}",
        f"Metadata: {_metadata_text(env.get('metadata') or {})}",
        "",
        "Problem",
        "-------",
        _human_job(report.get("job") or {}),
        *(f"Beside it: {_human_job(o)}" for o in report.get("other_jobs") or []),
        "",
        "Store status",
        "------------",
    ]
    for store, info in report["stores"].items():
        status = "enabled" if info["enabled"] else "disabled"
        count = info["library_count"]
        error = "; error recorded" if info["has_error"] else ""
        lines.append(f"{store}: {status}, {count} items in library{error}")
        if info.get("error"):
            lines.append(f"  error: {info['error']}")
    for page in report.get("store_pages") or []:
        found = page.get("found") or {}
        said = (f"the reader found {found['items']} items" if "items" in found
                else "the page's data was there" if found.get("page_data") else "the reader found nothing")
        why = "came back empty" if page.get("problem") == "empty" else "failed on the page"
        lines += ["", f"Store page: {page.get('store')}", "-" * (12 + len(str(page.get("store")))),
                  f"Kept {page.get('when')} with Hoard {page.get('hoard')}, after a read that {why}; {said}.",
                  f"Address: {page.get('address')}",
                  f"{page.get('file')} is its layout only: every word, number, address and value in it is replaced "
                  "(letters with x, digits with 0), so it doesn't say what you bought or who you are."]
    if report.get("notes"):
        lines += ["", "User notes", "----------", report["notes"]]
    lines += ["", "Privacy", "-------", "This report was sanitized locally. No report data was uploaded by Hoard."]
    return "\n".join(lines) + "\n"


def _metadata_text(state: dict) -> str:
    """How Hoard keeps its metadata, in a line: "SQLite (version 2, 12.3 MB); 25 originals kept from the move"."""
    if state.get("kept_in") != "sqlite":
        return "JSON files"
    version = state.get("database_version")
    said = [f"version {version}" if version is not None else "no database yet"]   # (0: a move that never finished)
    if state.get("database_mb") is not None:
        said.append(f"{state['database_mb']} MB")
    text = f"SQLite ({', '.join(said)})"
    for key, one, many in (("originals_kept", "original kept from the move", "originals kept from the move"),
                           ("conflict_copies", "conflict copy", "conflict copies"),
                           ("recovery_copies", "database kept aside by a recovery", "databases kept aside by a recovery"),
                           ("damaged_copies", "damaged database kept aside", "damaged databases kept aside")):
        if state.get(key):
            text += f"; {state[key]} {one if state[key] == 1 else many}"
    if state.get("library_trust") in ("changed", "foreign"):
        text += "; its library untrusted until a refresh"
    if state.get("problem"):
        text += f"; couldn't be read ({state['problem']})"
    return text


def _human_job(job: dict) -> str:
    """The task, as the report's summary says it."""
    if not job:
        return "No active or recently completed job was available."
    parts = [f"Task: {job.get('task') or 'none'}"]
    if job.get("store"):
        parts.append(f"Store: {job['store']}")
    if job.get("error"):
        parts.append(f"Error: {job['error']}")
    elif job.get("message"):
        parts.append(f"Message: {job['message']}")
    report = job.get("report") or {}
    if report:
        parts.append("Summary: " + ", ".join(f"{k}={report.get(k)}" for k in ("new_assets", "new_files", "updated", "skipped", "failed") if k in report))
    return "\n".join(parts)
