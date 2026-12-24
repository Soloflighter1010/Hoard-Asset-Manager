"""Unity 6 for VRChat's projects (issue #442): the Unity version VRChat's SDK for Unity 6 is made for, a new project for
it, and a Unity 2022 project moved to it.

The move does what VRChat's upgrade guide asks for before Unity 6 opens a project: the VRChat SDK's packages at their
newest version for Unity 6, Unity's old Visual Studio Code package taken out, and a note in the project's Library
folder, which the SDK's own Upgrade Wizard reads to know what it has to go through. Unity 6 upgrades the rest as it
opens the project for the first time, and only then writes its version in ProjectVersion.txt: until it has, the note
is how Hoard knows which Unity the project is for (project.read_unity_version).

It can't be undone: Unity 2022 can't open what Unity 6 has upgraded, and VRChat won't take an upload from Unity 2022
once one was made with Unity 6. So it's made to a copy, unless you say otherwise, and then the project is backed up
first (api.Service).
"""
from __future__ import annotations

import os
import re
import shutil
import time
from pathlib import Path

from ..common import tick
from ..safety import DataFileError
from . import environment
from .version import UnityVersion, partial_unity

VERSION, REVISION = "6000.0.67f1", "78a1c2bbeb6a"
UNITY = UnityVersion.parse(VERSION)
# where that version is got from: its page in Unity's download archive, with its button for Unity Hub
DOWNLOAD = f"https://unity.com/releases/editor/whats-new/{VERSION}"
AVATARS, WORLDS, BASE, RESOLVER = "com.vrchat.avatars", "com.vrchat.worlds", "com.vrchat.base", "com.vrchat.core.vpm-resolver"
SDK = (AVATARS, WORLDS, BASE)
MARKER = "Library/VRCProjectUpgradeMarker.json"
GONE = ("com.unity.ide.vscode",)   # Unity's own packages that aren't in Unity 6
MAX_SCENES = 5000
GUID = re.compile(r"(?m)^guid: ([0-9a-f]{32})\s*$")
# Unity's own packages in a new project, where Unity 6 has others than the 2022 templates ask for: None is one that's
# gone (TextMesh Pro is part of Unity's UI package now)
UPM_CHANGES = {"com.unity.textmeshpro": None, "com.unity.ugui": "2.0.0", "com.unity.timeline": "1.8.10",
               "com.unity.collab-proxy": "2.11.3", "com.unity.feature.development": "1.0.2",
               "com.unity.modules.accessibility": "1.0.0"}


def waiting(folder: Path, version: UnityVersion | None) -> bool:
    """Has this project been moved to Unity 6 (by Hoard, or the Creator Companion or ALCOM, which leave the same note),
    but not opened in it yet? version: what its ProjectVersion.txt says. The VRChat SDK in it has to be one for Unity 6
    too: a backup from before the move, unpacked over the project, is Unity 2022's again, note or no note."""
    if version is None or version.major != 2022:
        return False
    try:
        note = environment.read_json(Path(folder) / MARKER, 1 << 20)
        sdk = environment.read_json(Path(folder) / "Packages" / BASE / "package.json", 4 << 20) if note is not None else None
    except (DataFileError, OSError):
        return False
    came = note.get("upgradedFrom") if isinstance(note, dict) else None
    needs = partial_unity(sdk.get("unity")) if isinstance(sdk, dict) else None
    return (isinstance(came, dict) and came.get("full") == str(version) and note.get("wizardCompleted") is not True
            and needs is not None and needs[0] == UNITY.major)


def newest(coll, name: str):
    """The newest version of one of the SDK's packages for Unity 6 (a repos.Info): a finished one, or, while there's
    none, the newest of VRChat's open beta. None when no repository has one."""
    from .repos import Selector
    return coll.find(name, Selector.latest(UNITY, False)) or coll.find(name, Selector.latest(UNITY, True))


def beta(coll) -> bool:
    """Is VRChat's SDK for Unity 6 still an open beta (as far as the repositories read here say)?"""
    found = newest(coll, BASE)
    return found is None or found.version.is_pre


def _set_upm(folder: Path, changes: dict) -> list[str]:
    """Change Unity's own package list (Packages/manifest.json): each name's new version, or None to take it out. A
    package that isn't asked for is only added when it has a version here. Returns the names that changed."""
    path = Path(folder) / "Packages" / "manifest.json"
    raw = environment.read_json(path, 8 << 20)
    deps = raw.get("dependencies") if isinstance(raw, dict) else None
    if not isinstance(deps, dict):
        return []
    changed = [n for n, v in changes.items() if (n in deps if v is None else deps.get(n) != v)]
    if changed:
        raw["dependencies"] = dict(sorted({**{n: v for n, v in deps.items() if n not in changes},
                                           **{n: v for n, v in changes.items() if v is not None}}.items()))
        environment.write_json(path, raw)
    return changed


def new_project(folder: Path) -> None:
    """A new project just unpacked from a template for Unity 2022, made one for Unity 6: its Unity version, and Unity's
    own packages as Unity 6 has them. Its settings are the same: Unity 6 reads the ones 2022 wrote."""
    (Path(folder) / "ProjectSettings" / "ProjectVersion.txt").write_text(
        f"m_EditorVersion: {VERSION}\nm_EditorVersionWithRevision: {VERSION} ({REVISION})\n", "utf-8")
    _set_upm(folder, UPM_CHANGES)


def scenes(folder: Path) -> list[str]:
    """The GUID of every scene in a project's Assets, from its .meta file: what the Upgrade Wizard goes through."""
    out = []
    for root, dirs, names in os.walk(Path(folder) / "Assets"):
        dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(root, d)))
        for n in sorted(names):
            if not n.lower().endswith(".unity.meta") or not os.path.isfile(os.path.join(root, n[:-len(".meta")])):
                continue
            try:
                with open(os.path.join(root, n), "r", encoding="utf-8", errors="replace") as f:
                    found = GUID.search(f.read(64 * 1024))
            except OSError:
                continue
            if found:
                out.append(found.group(1))
                if len(out) >= MAX_SCENES:
                    return out
    return out


def mark(folder: Path, came_from: UnityVersion) -> None:
    """Leave the note the SDK's Upgrade Wizard reads: the Unity the project comes from, and its scenes."""
    path = Path(folder) / MARKER
    path.parent.mkdir(exist_ok=True)
    environment.write_json(path, {"upgradedFrom": {"full": str(came_from), "major": came_from.major, "minor": came_from.minor,
                                                   "patch": came_from.revision},
                                  "wizardCompleted": False, "sceneList": scenes(folder), "upgradedScenes": None})


def tidy(folder: Path) -> list[str]:
    """Take out Unity's own packages that Unity 6 doesn't have. Returns those it had."""
    return _set_upm(folder, {n: None for n in GONE})


def links(project: Path) -> list[str]:
    """What in a project is a link to somewhere else (its path in the project): a copy leaves those out."""
    from .backup import SKIPPED_TOP
    out, top = [], os.fspath(project)
    for root, dirs, names in os.walk(top):
        if root == top:
            dirs[:] = [d for d in dirs if d.lower() not in SKIPPED_TOP and not d.lower().startswith("library")]
        found = [n for n in (*dirs, *names) if os.path.islink(os.path.join(root, n))]
        out += [os.path.relpath(os.path.join(root, n), top).replace(os.sep, "/") for n in found]
        dirs[:] = [d for d in dirs if d not in found]
    return sorted(out)


def copy(project: Path, dest: Path) -> int:
    """Copy a project to a new folder, without what Unity makes again by itself, its .git and links to other folders
    (backup.files): how many files. One that can't be read stops it (a copy with files missing is no copy), as Stop
    does; what was copied is then deleted."""
    from . import backup
    project, dest, count, said = Path(project), Path(dest), 0, 0.0
    dest.mkdir()   # (fails if it's there: never copied into a folder of yours)
    try:
        for full, name in backup.files(project):
            to = dest.joinpath(*name.split("/"))
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(full, to)
            count += 1
            if time.monotonic() - said > 0.5:
                said = time.monotonic()
                tick(f"Copying {project.name}: {count} files")
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    return count
