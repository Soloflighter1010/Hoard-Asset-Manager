"""Your Hoard library: catalog.json, read and checked before anything in it is shown or opened.

Hoard for Blender only reads. Everything here holds the catalog to what Hoard promises about it (Hoard's
docs/DATA-FORMATS.md): the seal says Hoard wrote it and nothing has changed it since; each product's text is clean, its
paths are plain and stay inside your library, and its links lead to its own store. An entry that breaks a promise is
left out. No Blender in this file, so it's tested without one.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
from datetime import datetime, timezone
from pathlib import Path

from .shared import litedb, paths, rules

STORES = ("Booth", "Gumroad", "Jinxxy", "Payhip", "Itch", "Local")   # by their folders' names
LABELS = {"Itch": "itch.io", "Local": "Local"}
NEWEST = 4                       # the newest catalog.json this reads
MAX_CATALOG = 64 * 1024 * 1024
MAX_SETS, MAX_IN_SET = 200, 500
PICTURES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif")   # what Hoard saves a store's picture as (pictures.py reads them)
PROJECT_PICTURE = re.compile(r"[0-9a-f]{16}\.(?:png|jpg|webp)")   # what Hoard calls the picture you chose for a project
PROJECT_SCENE = re.compile(r"([0-9a-f]{16})-[0-9a-f]{1,16}\.jpg")   # and one of its scene, which Hoard for Unity takes
UNITY_VERSION = re.compile(r"m_EditorVersion:[ \t]*(\S+)")   # what a project's ProjectSettings/ProjectVersion.txt says
VCC = "VRChatCreatorCompanion"   # the Creator Companion's folder, which ALCOM shares: its list of projects is the one Hoard shows
PREVIEW_HINT = re.compile(r"preview|thumb|cover|icon|promo|banner", re.I)
_REPARSE, _STANDS_FOR_ANOTHER = 0x400, 0x20000000   # Windows: a link or junction, but not a OneDrive file


def label(store: str) -> str:
    """A store's name as people write it."""
    return LABELS.get(store, store)


class Product:
    """One product Hoard has downloaded."""
    __slots__ = ("store", "name", "creator", "folder", "url", "page", "variants", "added", "files", "tags", "note",
                 "your_note", "location", "library", "find")

    @property
    def key(self) -> str:
        """What tells it from every other product: its folder in the library, which has its store in it."""
        return self.folder


class Project(Product):
    """A Unity project Hoard has (its Projects page). Its folder here is only a name for it: where it is, in location, is never put
    in your files."""
    __slots__ = ("picture",)


class Library:
    """Everything the catalog lists, or why it couldn't be read (problem, in words for the panel)."""

    def __init__(self, root: Path | None = None):
        self.root = root
        self.products: list[Product] = []
        self.sets: list[tuple[str, list[str]]] = []   # (its name, its products' folders)
        self.seal = "unsealed"    # or "sealed", "foreign" (another computer's), "changed", "nokey" (Hoard's key isn't there)
        self.problem: str | None = None
        self.left_out = 0
        self.by_key: dict[str, Product] = {}
        self.projects: list[Project] = []

    @property
    def trusted(self) -> bool:
        """Can it be imported from? Not when something other than Hoard has changed the catalog."""
        return self.seal != "changed"

    def path(self, product: Product, rel: str) -> Path | None:
        """One of a product's files, only when it's really there, inside its folder, with no link on the way."""
        return _inside(self, product, rel)

    def folder(self, product: Product) -> Path | None:
        """A product's own folder, on the same terms."""
        return _inside(self, product, None)

    def picture(self, product: Product) -> Path | None:
        """The product's picture, chosen as Hoard's own pages do: the one Hoard saved, else a file that looks like a
        preview, else any picture among its files. A project's is the one you chose for it, or its scene's."""
        if isinstance(product, Project):
            return product.picture
        if product.location:   # (Hoard keeps one for it in Local: its own folder is yours, and never written in)
            kept = Product()
            kept.folder, kept.location, kept.library = product.folder, None, None
            for ext in PICTURES:
                found = _inside(self, kept, "_thumbnail" + ext)
                if found:
                    return found
        for ext in PICTURES:
            found = self.path(product, "_thumbnail" + ext)
            if found:
                return found
        pictures = [f for f in product.files if f.lower().endswith(PICTURES)]
        pictures.sort(key=lambda f: not PREVIEW_HINT.search(Path(f).stem))
        return next((p for p in (self.path(product, f) for f in pictures[:5]) if p), None)


# ----------------------------------------------------------------------------- where Hoard keeps things

def data_dir() -> Path:
    """Hoard's own folder, wherever you moved it to (paths.py is Hoard's own; what it noted is read again each time)."""
    paths._moved = None
    paths._fixed.clear()
    return paths.data_dir()


def downloads_folder() -> Path:
    """The library folder chosen in Hoard's Settings, or Hoard's default."""
    data = data_dir()
    try:
        root = _read_json(data / "config.json", 1024 * 1024).get("root")
        if isinstance(root, str) and root.strip():
            chosen = Path(os.path.expandvars(root.strip())).expanduser()
            return Path(os.path.abspath(chosen if chosen.is_absolute() else data / chosen))
    except (OSError, ValueError, AttributeError):
        pass   # (no settings, or damaged ones: the default, as Hoard does)
    return paths.default_downloads()


def seal_keys() -> list[bytes]:
    """Every key this account's Hoard may have sealed with: its own, and on Windows the one Windows keeps apart for a
    Hoard run with Microsoft Store Python."""
    files = [data_dir() / "integrity.key", paths.base_dir() / "integrity.key"]
    local = os.environ.get("LOCALAPPDATA")
    if sys.platform == "win32" and local:
        try:
            files += (Path(local) / "Packages").glob("PythonSoftwareFoundation.Python.*/LocalCache/Local/Hoard/integrity.key")
        except OSError:
            pass
    keys: list[bytes] = []
    for file in files:
        try:
            if file.stat().st_size > 256:
                continue
            key = bytes.fromhex(file.read_text("ascii").strip())
        except (OSError, ValueError):
            continue
        if len(key) == 32 and key not in keys:
            keys.append(key)
    return keys


def _read_json(path: Path, limit: int):
    """A JSON file no bigger than limit. ValueError when it's bigger or isn't JSON."""
    if path.stat().st_size > limit:
        raise ValueError("too large")
    try:
        return json.loads(path.read_text("utf-8"))
    except RecursionError:
        raise ValueError("nested too deep") from None


# ----------------------------------------------------------------------------- reading the catalog

def load(root: Path | None = None) -> Library:
    """Read the library in this folder (or the one Hoard uses). It never raises: what went wrong is in problem."""
    lib = Library(Path(root) if root else downloads_folder())
    lib.projects = projects()
    lib.by_key.update({p.key: p for p in lib.projects})
    file = lib.root / "catalog.json"
    try:
        doc = _read_json(file, MAX_CATALOG)
    except FileNotFoundError:
        lib.problem = "Nothing here yet. Download something with Hoard first, or choose your Hoard downloads folder."
        return lib
    except (OSError, ValueError):
        lib.problem = "Hoard's catalog couldn't be read. Choose Sync in Hoard to write it again."
        return lib
    version = doc.get("version") if isinstance(doc, dict) else None
    if not isinstance(doc, dict) or doc.get("format") != "hoard-catalog" or not isinstance(version, int) \
            or not isinstance(doc.get("assets"), list):
        lib.problem = "The catalog.json in that folder isn't Hoard's."
        return lib
    if version > NEWEST:
        lib.problem = "Your library is from a newer Hoard. Update Hoard for Blender to read it."
        return lib
    lib.seal = _seal(doc)
    for entry in doc["assets"]:
        product = _product(entry, lib.seal)
        if product is None or product.key in lib.by_key:
            lib.left_out += 1
            continue
        lib.products.append(product)
        lib.by_key[product.key] = product
    lib.products.sort(key=lambda p: (p.name.casefold(), p.creator.casefold()))
    lib.sets = _sets(doc.get("sets"), lib.by_key)
    return lib


def projects() -> list[Project]:
    """The Unity projects Hoard has, the last opened first: as Hoard lists them (unity-projects.json, only when this computer's
    Hoard sealed it), or from a Hoard that doesn't yet (before 6.0 beta 10, such as the latest release), the ones its Projects
    page shows and those Hoard for Unity has reported on (_from_older_hoard)."""
    data, found = data_dir(), None
    try:
        doc = _read_json(data / "unity-projects.json", 8 * 1024 * 1024)
        if doc["format"] == "hoard-unity-projects" and doc["version"] == 1 and _seal(doc) == "sealed":
            found = [e for e in doc["projects"] if isinstance(e, dict)]
    except (OSError, ValueError, TypeError, KeyError):
        pass
    if found is None:
        found = _from_older_hoard(data)
    out: dict[str, Project] = {}
    for e in found[:500]:
        p = _project(e, data)
        if p is not None:
            out.setdefault(p.key, p)
    return list(out.values())


def _from_older_hoard(data: Path) -> list[dict]:
    """What a Hoard that doesn't write unity-projects.json has: the Creator Companion's and ALCOM's list, which its Projects page
    shows (a project you add or make there goes on it), with what Hoard noted of each (when you opened it from Hoard, the picture
    you chose), and the projects Hoard for Unity has reported on. Never a picture of a project's scene: only Hoard can tell
    whether one may show a product of your hidden library."""
    reports: dict[str, dict] = {}
    try:
        files = sorted((data / "projects").glob("*.json"))[:400]
    except OSError:
        files = []
    for file in files:
        try:
            doc = _read_json(file, 4 * 1024 * 1024)
            at = _plain(doc["path"]) if doc["format"] == "hoard-project" else None
        except (OSError, ValueError, TypeError, KeyError):
            continue
        if at is not None:
            reports.setdefault(os.path.normcase(at), {**doc, "path": at})
    notes = _hoard_notes(data)
    listed, records = creator_companion()
    found, seen = [], set()
    for path in listed[:500]:
        at = _plain(path)
        same = os.path.normcase(at) if at else None
        if same is None or same in seen:
            continue
        seen.add(same)
        report, note, record = reports.get(same, {}), notes.get(same, {}), records.get(same, {})
        unity = report.get("unity") or record.get("UnityVersion")
        found.append({"name": report.get("name") or rules.clean_text(Path(at).name, 200) or at, "path": at,
                      "unity": unity if isinstance(unity, str) and unity else _unity_of(at), "picture": note.get("picture"),
                      "when": max(_ms(record.get("LastModified")), _iso_ms(note.get("opened")), _iso_ms(report.get("updated")))})
    found += [{**r, "picture": None, "scene": None, "when": _iso_ms(r.get("updated"))} for k, r in reports.items() if k not in seen]
    found.sort(key=lambda e: e["when"], reverse=True)
    return found


def vcc_dir() -> Path:
    """The Creator Companion's folder (ALCOM's too), found as Hoard finds it (its vpm/environment.py): where you told Hoard it
    is, else in your local app data (Windows) or data home."""
    if os.environ.get("HOARD_VCC_DIR"):
        return Path(os.environ["HOARD_VCC_DIR"]).expanduser()
    data_dir()   # (what Hoard noted of where things are, read again)
    told = paths.placed("vcc")
    if told:
        return told
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif paths.in_flatpak():
        base = Path(os.environ.get("HOST_XDG_DATA_HOME") or Path.home() / ".local" / "share")
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / VCC


def creator_companion() -> tuple[list[str], dict[str, dict]]:
    """(the projects on the Creator Companion's and ALCOM's list, in its order; vcc.liteDb's record of each, by its folder as
    compared): settings.json's "userProjects", or vcc.liteDb's own list when a newer Creator Companion has dropped that key,
    as Hoard reads them. Only ever read."""
    folder, listed, records = vcc_dir(), None, {}
    try:
        db = litedb.read(folder / "vcc.liteDb", ("projects",))["projects"]
    except (OSError, ValueError):
        db = []
    for d in db:
        at = _plain(d.get("Path"))
        if at is not None:
            records.setdefault(os.path.normcase(at), d)
    try:
        file = folder / "settings.json"
        if file.stat().st_size > 16 * 1024 * 1024:
            raise ValueError("too large")
        raw = json.loads(file.read_bytes().removeprefix(b"\xef\xbb\xbf").decode("utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("userProjects"), list):
            listed = [p for p in raw["userProjects"] if isinstance(p, str) and p]
    except (OSError, ValueError, RecursionError):
        pass
    if listed is None:
        listed = [d["Path"] for d in db if isinstance(d.get("Path"), str)]
    return listed, records


def _hoard_notes(data: Path) -> dict[str, dict]:
    """What Hoard notes of each project (vpm-projects.json), by its folder as compared."""
    try:
        noted = _read_json(data / "vpm-projects.json", 16 * 1024 * 1024)["projects"]
    except (OSError, ValueError, TypeError, KeyError):
        return {}
    out = {}
    for k, e in noted.items() if isinstance(noted, dict) else ():
        at = _plain(e.get("path") if isinstance(e, dict) else None) or _plain(k)
        if at is not None and isinstance(e, dict):
            out.setdefault(os.path.normcase(at), e)
    return out


def _unity_of(at: str) -> str | None:
    """The Unity a project was last opened in, as its ProjectSettings/ProjectVersion.txt says."""
    try:
        with open(Path(at) / "ProjectSettings" / "ProjectVersion.txt", "rb") as f:
            found = UNITY_VERSION.search(f.read(4096).decode("utf-8", "replace"))
    except OSError:
        return None
    return found[1] if found else None


def _ms(value) -> int:
    """A time in milliseconds, from vcc.liteDb (0 when there's none)."""
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 0


def _iso_ms(value) -> int:
    """A time Hoard or Hoard for Unity wrote (ISO 8601: the computer's own time when it says no zone), in milliseconds (0
    when it can't be read)."""
    if not isinstance(value, str) or len(value) > 40:
        return 0
    try:
        return max(0, int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000))
    except (ValueError, OverflowError, OSError):
        return 0


def _project(e: dict, data: Path) -> Project | None:
    """One of them, when it's still a Unity project."""
    at = _plain(e.get("path"))
    if at is None or not _text(e.get("name"), 200):
        return None
    try:
        if not (Path(at) / "Assets").is_dir() or not (Path(at) / "ProjectSettings").is_dir():
            return None
    except OSError:
        return None
    p = Project()
    p.store, p.name, p.location, p.library = "Unity", e["name"], at, None
    p.creator = f"Unity {e['unity']}" if _text(e.get("unity"), 40) else "Unity"
    p.folder = "Unity/" + hashlib.sha256(os.path.normcase(at).encode("utf-8", "surrogatepass")).hexdigest()[:16]
    p.url = p.page = p.variants = p.added = p.note = p.your_note = None
    p.files, p.tags = [], []
    chosen, scene = (rx.fullmatch(e[k]) if isinstance(e.get(k), str) else None for k, rx in (("picture", PROJECT_PICTURE), ("scene", PROJECT_SCENE)))
    pictures = ([data / "project-pictures" / chosen[0]] if chosen else []) + ([data / "project-scenes" / f"{scene[1]}.jpg"] if scene else [])
    p.picture = next((f for f in pictures if f.is_file()), None)
    p.find = f"{p.name} {p.creator}".casefold()
    return p


def _seal(doc: dict) -> str:
    """How far the catalog can be trusted (Library.seal), checked with whichever of this account's keys it names."""
    if not isinstance(doc.get("integrity"), dict):
        return "unsealed"
    said = [rules.seal_is(doc, key) for key in seal_keys()]
    if not said:
        return "nokey"
    return next((s for s in said if s != "foreign"), "foreign")


def _text(value, limit: int) -> bool:
    """Is it clean text, as Hoard writes it?"""
    return isinstance(value, str) and bool(value) and value == rules.clean_text(value, limit)


def _place(value) -> bool:
    """Is it a folder's full path, plainly written?"""
    return isinstance(value, str) and len(value) <= 4096 and os.path.isabs(value) and os.path.normpath(value) == value \
        and value == rules.clean_text(value, 4096)


def _plain(value) -> str | None:
    """A folder's full path, tidied as Hoard compares them (separators, one at the end: the Creator Companion, ALCOM and the
    folder you chose may each write them their own way), or None when it isn't one, or goes up a folder (..) on the way."""
    if not isinstance(value, str) or not value or len(value) > 4096 or value != rules.clean_text(value, 4096) \
            or not os.path.isabs(value):
        return None
    if any(part in (".", "..") for part in re.split(r"[\\/]" if os.sep == "\\" else "/", value)):
        return None
    return os.path.normpath(value)


def _product(e, seal: str) -> Product | None:
    """One catalog entry, or None when it breaks a promise. Links are believed unless the catalog was changed; a folder
    outside the library, only when this computer's Hoard sealed it."""
    if not isinstance(e, dict) or e.get("store") not in STORES or not _text(e.get("name"), 300) \
            or not _text(e.get("creator"), 200) or not rules.valid_rel(e.get("folder")):
        return None
    lists = [e.get(k, []) for k in ("files", "tags", "suggested_tags")]
    if any(not isinstance(v, list) or any(not isinstance(x, str) for x in v) for v in lists):
        return None
    p = Product()
    p.store, p.name, p.creator, p.folder = e["store"], e["name"], e["creator"], e["folder"]
    p.files = [f for f in lists[0] if rules.valid_rel(f)]
    p.tags = [t for t in lists[1] if _text(t, 40)]
    p.variants = e["variants"] if _text(e.get("variants"), 300) else None
    p.added = e["added"] if isinstance(e.get("added"), str) else None
    p.note = e["note"] if p.store == "Local" and _text(e.get("note"), 300) else None
    note = e.get("your_note")
    p.your_note = note if isinstance(note, str) and len(note) <= 2000 and note.count("\n") < 40 \
        and all(line == rules.clean_text(line, 2000) for line in note.split("\n")) else None
    links = seal != "changed"
    p.url = rules.store_link(p.store, e.get("url")) if links else None
    stores = [s.lower() for s in STORES[:-1]] if p.store == "Local" else [p.store.lower()]
    p.page = next((x for x in (rules.product_link(s, e.get("page")) for s in stores) if x), None) if links else None
    p.location, p.library = e.get("location"), e.get("library")
    if p.location is not None and (p.store != "Local" or seal != "sealed" or not _place(p.location)):
        return None
    if p.library is not None and (p.location is not None or seal != "sealed" or not _place(p.library)):
        return None
    p.find = " ".join([p.name, p.creator, label(p.store), *p.tags, p.variants or ""]).casefold()
    return p


def _sets(raw, by_key: dict) -> list[tuple[str, list[str]]]:
    """Your sets, each with only the products the catalog lists."""
    out = []
    for s in raw[:MAX_SETS] if isinstance(raw, list) else []:
        if isinstance(s, dict) and _text(s.get("name"), 60) and isinstance(s.get("items"), list):
            items = [f for f in dict.fromkeys(x for x in s["items"][:MAX_IN_SET] if isinstance(x, str)) if f in by_key]
            if items:
                out.append((s["name"], items))
    return out


# ----------------------------------------------------------------------------- finding a file, never through a link

def leads_elsewhere(st: os.stat_result) -> bool:
    """Is this a link, or on Windows a junction? (A OneDrive file, kept in the cloud, is neither.)"""
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & _REPARSE
                                            and getattr(st, "st_reparse_tag", 0) & _STANDS_FOR_ANOTHER)


def _inside(lib: Library, p: Product, rel: str | None) -> Path | None:
    """A product's file (or with rel None, its folder), looked at a name at a time from the folder it belongs in."""
    if p.location:
        base, names = Path(p.location), []
    else:
        base, names = Path(p.library) if p.library else lib.root, p.folder.split("/")
    if rel is not None:
        if not rules.valid_rel(rel):
            return None
        names = names + rel.split("/")
    path = base
    try:
        if (p.location or p.library) and leads_elsewhere(os.lstat(base)):
            return None
        for name in names:
            path = path / name
            st = os.lstat(path)
            if leads_elsewhere(st):
                return None
        st = os.lstat(path)
    except (OSError, ValueError):
        return None
    right = stat.S_ISDIR(st.st_mode) if rel is None else stat.S_ISREG(st.st_mode)
    return path if right else None


# ----------------------------------------------------------------------------- what to show

def matching(lib: Library, words: str = "", store: str = "", in_set: str = "", keep=None) -> list[Product]:
    """The products to list: every word in their name, creator, store or tags, from this store and in this set, and for
    which keep (when given) says yes."""
    wanted = words.casefold().split()
    held = next((set(items) for name, items in lib.sets if name == in_set), set()) if in_set else None
    return [p for p in lib.products if (not store or p.store == store) and (held is None or p.key in held)
            and all(w in p.find for w in wanted) and (keep is None or keep(p))]


def matching_projects(lib: Library, words: str = "") -> list[Project]:
    """The Unity projects to list: every word in their name."""
    wanted = words.casefold().split()
    return [p for p in lib.projects if all(w in p.find for w in wanted)]


def waiting_updates() -> dict[tuple[str, str], int]:
    """What Hoard's last check for updates found: {(store, name): how many files are new or changed}. Only ever a hint,
    so anything unreadable is nothing."""
    out = {}
    try:
        items = _read_json(data_dir() / "asset-updates.json", 32 * 1024 * 1024).get("items")
        for e in items.values():
            files = e.get("files")
            if isinstance(e.get("store"), str) and isinstance(e.get("name"), str) and isinstance(files, list) and files:
                out[(e["store"].lower(), e["name"].strip())] = len(files)
    except (OSError, ValueError, AttributeError):
        return {}
    return out


def now() -> str:
    """The time now, as an import is noted: 2026-12-25T10:00:00Z."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def newer_files(lib: Library, p: Product, when: str, only=lambda name: True) -> bool:
    """Has Hoard downloaded any of this product's files since then? only: which of its files count."""
    try:
        since = datetime.strptime(when, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except (TypeError, ValueError):
        return False
    for f in p.files:
        if only(f):
            path = lib.path(p, f)
            try:
                if path and path.stat().st_mtime > since + 60:
                    return True
            except OSError:
                continue
    return False
