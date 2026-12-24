"""A Unity project as VPM sees it: its Unity version, its packages and its two manifests.

- Packages/vpm-manifest.json: "dependencies" (what you asked for, by range) and "locked" (exactly what's installed,
  with each one's own dependencies). The Creator Companion and ALCOM keep it; so does Hoard, the same way.
- Packages/manifest.json: Unity's own package list. Read only, to tell what kind of project it is.
- Packages/<name>/package.json: what's really there. A package folder that's in "locked" is installed; one that
  isn't is the project's own (copied in by hand, or by Hoard from your library): left alone, but its dependencies
  still count.
- ProjectSettings/ProjectVersion.txt: the Unity version it was last opened in (unity6.py: or was just moved to).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from ..safety import DataFileError
from . import environment, unity6
from .manifest import Package, valid_name
from .version import DependencyRange, UnityVersion, Version, VersionError, VersionRange

VPM_MANIFEST = "Packages/vpm-manifest.json"
UPM_MANIFEST = "Packages/manifest.json"
PROJECT_VERSION = "ProjectSettings/ProjectVersion.txt"

# What kind of project it is, numbered as vcc.liteDb numbers them
UNKNOWN, LEGACY_SDK2, LEGACY_WORLDS, LEGACY_AVATARS, UPM_WORLDS, UPM_AVATARS, UPM_STARTER, WORLDS, AVATARS, \
    VPM_STARTER = range(10)
TYPE_NAMES = {UNKNOWN: "Unknown", LEGACY_SDK2: "Legacy SDK2", LEGACY_WORLDS: "Legacy Worlds",
              LEGACY_AVATARS: "Legacy Avatars", UPM_WORLDS: "UPM Worlds", UPM_AVATARS: "UPM Avatars",
              UPM_STARTER: "UPM Starter", WORLDS: "Worlds", AVATARS: "Avatars", VPM_STARTER: "VPM Starter"}


class ProjectError(Exception):
    """A folder that isn't a Unity project this can work with, in words to show."""


def is_project(folder: Path) -> bool:
    """Is this folder a Unity project (its ProjectVersion.txt, or Assets and ProjectSettings)?"""
    return (folder / PROJECT_VERSION).is_file() or ((folder / "Assets").is_dir() and (folder / "ProjectSettings").is_dir())


def read_unity_version(folder: Path) -> tuple[UnityVersion | None, str | None]:
    """The Unity version in ProjectVersion.txt, and its revision (the hash in "2022.3.22f1 (887be4894c44)"). A project
    moved to Unity 6 but not opened in it yet is Unity 6's already (unity6.py): its packages are."""
    try:
        with open(folder / PROJECT_VERSION, "r", encoding="utf-8", errors="replace") as f:
            text = f.read(64 * 1024)
    except OSError:
        return None, None
    version = revision = None
    for line in text.splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "m_EditorVersion":
            version = UnityVersion.parse(value.strip())
        elif key.strip() == "m_EditorVersionWithRevision":
            _, _, rest = value.partition("(")
            revision = rest.partition(")")[0].strip() or None
    if unity6.waiting(folder, version):
        return unity6.UNITY, unity6.REVISION
    return version, revision


class UnityProject:
    """One project's packages, read from disk; change it through resolve.py, then save()."""

    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.manifest_raw: dict = {}
        self.dependencies: dict[str, DependencyRange] = {}
        self.locked: dict[str, tuple[Version, dict[str, VersionRange]]] = {}
        self.upm: dict[str, str] = {}
        self.installed: dict[str, Package] = {}             # Packages/<name> that's in "locked"
        self.unlocked: list[tuple[str, Package | None]] = []   # other package folders: (folder name, its package)
        self.unity: UnityVersion | None = None
        self.revision: str | None = None
        self._as_read: tuple[dict, dict] = ({}, {})   # the manifest's entries as Hoard read them (see manifest_json)
        self._removed: set[str] = set()

    @classmethod
    def load(cls, folder) -> "UnityProject":
        """A project from its folder: its VPM manifest, its Unity packages and Unity version; raises ProjectError when
        it isn't one."""
        p = cls(Path(folder))
        if not p.folder.is_dir():
            raise ProjectError("That folder isn't there any more.")
        if not is_project(p.folder):
            raise ProjectError("That folder isn't a Unity project.")
        try:
            raw = environment.read_json(p.folder / VPM_MANIFEST, 8 << 20)
            upm = environment.read_json(p.folder / UPM_MANIFEST, 8 << 20)
        except DataFileError as e:
            raise ProjectError(f"The project's package list can't be read: {e}.") from None
        p.manifest_raw = raw if isinstance(raw, dict) else {}
        p._read_manifest()
        p._as_read = p._entries()
        deps = upm.get("dependencies") if isinstance(upm, dict) else None
        p.upm = {k: v for k, v in deps.items() if isinstance(k, str) and isinstance(v, str)} if isinstance(deps, dict) else {}
        p._read_packages()
        p.unity, p.revision = read_unity_version(p.folder)
        return p

    def _read_manifest(self) -> None:
        """The packages vpm-manifest.json asks for and has installed (locked), each checked as it's read."""
        deps = self.manifest_raw.get("dependencies")
        for name, entry in (deps.items() if isinstance(deps, dict) else ()):
            if valid_name(name) and isinstance(entry, dict):
                try:
                    self.dependencies[name] = DependencyRange.parse(entry.get("version"))
                except VersionError:
                    pass
        locked = self.manifest_raw.get("locked")
        for name, entry in (locked.items() if isinstance(locked, dict) else ()):
            if not valid_name(name) or not isinstance(entry, dict):
                continue
            version = Version.maybe(entry.get("version"))
            if version is None:
                continue
            ranges = {}
            for dep, text in (entry.get("dependencies") or {}).items() if isinstance(entry.get("dependencies"), dict) else ():
                r = VersionRange.maybe(text)
                if valid_name(dep) and r is not None:
                    ranges[dep] = r
            self.locked[name] = (version, ranges)

    def _read_packages(self) -> None:
        """The packages in Packages/: each one installed from a repository, or the project's own."""
        packages = self.folder / "Packages"
        try:
            entries = sorted(os.scandir(packages), key=lambda e: e.name)
        except OSError:
            return
        for entry in entries:
            try:
                if not entry.is_dir():
                    continue
            except OSError:
                continue
            try:
                raw = environment.read_json(Path(entry.path) / "package.json", 4 << 20)
            except (DataFileError, OSError):
                raw = None
            pkg = Package.parse(raw, loose=True)
            if pkg is not None and pkg.name == entry.name and entry.name in self.locked:
                self.installed[entry.name] = pkg
            else:
                self.unlocked.append((entry.name, pkg))

    # ---- what kind of project it is

    def project_type(self) -> int:
        """What kind of project it is (VPM avatars or worlds, UPM, legacy), by the VRChat SDK it uses, as the Creator
        Companion decides it."""
        if "com.vrchat.avatars" in self.locked:
            return AVATARS
        if "com.vrchat.worlds" in self.locked:
            return WORLDS
        if self.locked or self.dependencies:
            return VPM_STARTER
        if "com.vrchat.avatars" in self.upm:
            return UPM_AVATARS
        if "com.vrchat.worlds" in self.upm:
            return UPM_WORLDS
        if "com.vrchat.base" in self.upm:
            return UPM_STARTER
        plugins = self.folder / "Assets" / "VRCSDK" / "Plugins"
        if (plugins / "VRCSDK2.dll").is_file():
            return LEGACY_SDK2
        if (plugins / "VRCSDK3.dll").is_file():
            return LEGACY_WORLDS
        if (plugins / "VRCSDK3A.dll").is_file():
            return LEGACY_AVATARS
        return UNKNOWN

    # ---- the packages it has

    def locked_info(self):
        """(name, version, its dependencies) for each locked package."""
        return [(n, v, d) for n, (v, d) in self.locked.items()]

    def all_packages(self):
        """Every package in the project, locked or not, as (name, version, dependencies)."""
        out = self.locked_info()
        out += [(p.name, p.version, p.dependencies) for _, p in self.unlocked if p is not None]
        return out

    def all_installed(self) -> list[Package]:
        """Every package in the project: those installed from repositories, and its own."""
        return list(self.installed.values()) + [p for _, p in self.unlocked if p is not None]

    def unity_running(self) -> bool:
        """Is the project open in Unity right now (its changes wait until it's closed)?"""
        from .unity import project_open_in_unity
        return project_open_in_unity(self.folder)

    # ---- changing the manifest (resolve.py decides what)

    def add_dependency(self, name: str, r: DependencyRange) -> None:
        """Ask for a package in the project's dependencies, with this range."""
        self.dependencies[name] = r

    def add_locked(self, name: str, version: Version, deps: dict) -> None:
        """Note a package as installed, at this version, with its dependencies."""
        self.locked[name] = (version, dict(deps))

    def remove(self, names) -> None:
        """Take these packages out of the project's dependencies and installed packages."""
        for n in names:
            self.locked.pop(n, None)
            self.dependencies.pop(n, None)
            self._removed.add(n)

    def _entries(self) -> tuple[dict, dict]:
        """The dependencies and installed packages as vpm-manifest.json entries, written as Hoard writes them."""
        deps = {n: {"version": str(r)} for n, r in self.dependencies.items()}
        locked = {n: {"version": str(v), "dependencies": {d: str(r) for d, r in ds.items()}}
                  for n, (v, ds) in self.locked.items()}
        return deps, locked

    def manifest_json(self) -> dict:
        """vpm-manifest.json as it would be written: its dependencies and installed packages, anything else kept as it
        was. An entry Hoard didn't change is written back as it was in the file, and one it couldn't read (a version
        it doesn't know, say) exactly as it was, unless that package was taken out: never lost by a save."""
        out = dict(self.manifest_raw)   # anything else in the file stays as it was
        for key, now, before in zip(("dependencies", "locked"), self._entries(), self._as_read):
            raw = self.manifest_raw.get(key)
            merged = {}
            for n, entry in (raw.items() if isinstance(raw, dict) else ()):   # (in the file's own order)
                if n in now:   # (unchanged: the file's own words, with anything Hoard always writes filled in)
                    merged[n] = {**now[n], **entry} if before.get(n) == now[n] else now[n]
                elif n not in before and n not in self._removed:
                    merged[n] = entry
            for n, entry in now.items():
                merged.setdefault(n, entry)
            out[key] = merged
        return out

    def save(self) -> None:
        """Write vpm-manifest.json."""
        written = self.manifest_json()
        environment.write_json(self.folder / VPM_MANIFEST, written)
        self.manifest_raw, self._as_read, self._removed = written, self._entries(), set()


MAX_SUMMARY_PACKAGES = 200   # (a project's own packages the list carries, for Add packages' Used most: issue #375)


def summary(folder) -> dict:
    """What the project list shows for a project, read quickly: name, Unity version, kind, whether it's there, and the
    packages it asks for itself (its vpm-manifest's dependencies, not what they bring with them)."""
    folder = Path(folder)
    if not folder.is_dir():
        return {"exists": False, "unity": None, "type": None, "packages": []}
    unity, _ = read_unity_version(folder)
    try:
        p = UnityProject.load(folder)
        kind, packages = p.project_type(), sorted(p.dependencies)[:MAX_SUMMARY_PACKAGES]
    except ProjectError:
        kind, packages = UNKNOWN, []
    return {"exists": True, "unity": str(unity) if unity else None, "type": kind, "packages": packages}


# What a project's folders hold, for its size on disk: Unity's own cache (made again when the project's opened, and
# left out of a backup) apart from what's yours
DISK_PARTS = {"assets": "assets", "packages": "packages", "library": "cache", "temp": "cache", "logs": "cache", "obj": "cache"}
MAX_COUNTED = 2_000_000   # files: a size counted past this many says it's at least that


def disk_use(folder) -> dict:
    """How much room a project takes on its drive (its details beside Projects' list): {total, assets, packages,
    cache, other, files, complete}. Links and junctions aren't followed (what they lead to isn't the project's)."""
    from ..safety import _is_link
    out = {"total": 0, "assets": 0, "packages": 0, "cache": 0, "other": 0, "files": 0, "complete": True}
    stack = [(Path(folder), "other", True)]
    while stack:
        here, part, top = stack.pop()
        try:
            entries = list(os.scandir(here))
        except OSError:
            continue
        for e in entries:
            try:
                st = e.stat(follow_symlinks=False)
                if _is_link(st):
                    continue
                where = DISK_PARTS.get(e.name.lower(), "other") if top else part
                if e.is_dir(follow_symlinks=False):
                    stack.append((Path(e.path), where, False))
                    continue
            except OSError:
                continue
            out[where] += st.st_size
            out["total"] += st.st_size
            out["files"] += 1
            if out["files"] >= MAX_COUNTED:
                out["complete"] = False
                return out
    return out


def dumps_manifest(project: UnityProject) -> str:
    """The project's vpm-manifest.json, as it would be written now."""
    return json.dumps(project.manifest_json(), indent=2)
