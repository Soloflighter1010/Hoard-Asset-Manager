"""What you chose to add to Local, looked at before anything is added (/api/local/look, for the Add your own window:
ui/LocalAdd.svelte): whether it's a folder or a file, what's directly in it, how it could be added (as one product, or
each of its folders as a product of its own, so many levels down) with how many products each way makes, and which way
it looks like. Folders' and files' names are read, for LOOK_FOR seconds at most, and nothing in them is changed.

How it guesses the way (suggest), which you can always change:
- a folder with product files directly in it (a .unitypackage, a model, an image...), or that says what it is in an
  asset-manifest.json, or whose folders are the parts of one product (Textures, Materials, Prefabs...): one product;
- a folder of folders, each with files in it: each of them is a product;
- a folder of folders that hold only more folders (one for each creator, with a folder for each product inside): each
  folder two levels down is a product, and the folder above it is who made it.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

from . import local

LOOK_FOR = 3.0      # seconds spent counting folders, at most: with thousands of them, or a slow drive, the count is "at least"
LOOK_MOST = 50000   # entries read, at most
SAMPLE = 60         # folders inside it looked into, to tell a folder of products from a folder of creators
PACKAGES = (".unitypackage", ".zip", ".7z", ".rar")   # a file that's usually a whole product by itself
PLAIN = (".txt", ".md", ".url", ".webloc", ".lnk", ".pdf", ".html", ".htm", ".rtf", ".json", ".ini", ".db")   # beside products
PARTS = {"animation", "animations", "anim", "anims", "asset", "assets", "audio", "blend", "blender", "blend files", "controller",
         "controllers", "documentation", "docs", "editor", "expressions", "expression", "fbx", "fbxs", "fx", "icon", "icons",
         "image", "images", "license", "licenses", "licence", "mat", "mats", "material", "materials", "mesh", "meshes", "menu",
         "menus", "model", "models", "obj", "packages", "parameters", "params", "particles", "physbones", "plugins", "png", "pngs",
         "poiyomi", "prefab", "prefabs", "psd", "psds", "readme", "resources", "runtime", "scene", "scenes", "screenshots",
         "script", "scripts", "shader", "shaders", "sound", "sounds", "source", "sources", "sprites", "substance", "tex",
         "texture", "textures", "tga", "thirdparty", "udonsharp", "uv", "uvs", "unity", "unitypackage", "unity package", "vfx"}


class _Look:
    """Folders listed one after another until the time or the entries run out (over: they have)."""

    def __init__(self, inside: Path, clock=time.monotonic):
        """inside: Hoard's downloads folder, never counted; clock: for tests."""
        self.inside, self.clock, self.end = inside, clock, clock() + LOOK_FOR
        self.left, self.over = LOOK_MOST, False

    def list(self, folder) -> tuple[list[str], list[str]]:
        """(the folders, the files) directly in this one: no links, none of the system's own files, never Hoard's
        downloads folder. Empty when it can't be read, or there's no more time."""
        folders: list[str] = []
        files: list[str] = []
        if self.over:
            return folders, files
        try:
            with os.scandir(folder) as entries:
                for e in entries:
                    self.left -= 1
                    if self.left < 0 or self.clock() > self.end:
                        self.over = True
                        break
                    if e.is_symlink() or e.name.lower() in local.SKIP:
                        continue
                    if e.is_dir(follow_symlinks=False):
                        if not local._own(e.path, self.inside):
                            folders.append(e.path)
                    elif e.is_file(follow_symlinks=False):
                        files.append(e.name)
        except OSError:
            pass
        return folders, files


def _parts(folders: list[str]) -> bool:
    """Whether these folders are the parts of one product (Textures, Materials, Prefabs...), by their names: most of
    them are."""
    named = sum(os.path.basename(f).strip().lower() in PARTS for f in folders)
    return bool(folders) and named * 2 >= len(folders)


def suggest(folders: list[str], files: list[str], look: _Look) -> int:
    """How a folder with these folders and files directly in it looks like it should be added: 0 as one product, 1 each
    folder in it as a product, 2 each folder two levels down (one folder for each creator)."""
    if len(folders) < 2 or _parts(folders) or any(not f.lower().endswith((*PLAIN, *PACKAGES)) for f in files):
        return 0
    creators = products = 0
    for f in sorted(folders, key=str.lower)[:SAMPLE]:
        below, here = look.list(f)
        if below and not [n for n in here if not n.lower().endswith(PLAIN)] and not _parts(below):
            creators += 1
        elif below or here:
            products += 1
    return 2 if creators > products else 1


def look(root: Path, path: str, clock=time.monotonic) -> dict:
    """What's at the path you chose: {"kind" ("folder" or "file"), "path", "name", "one" (what it would be as one product:
    local.package's name, creator, ready, note), "suggest" (0 to 3)}; and of a folder "folders" and "files" (how many
    directly in it), "packages" (how many of those files are usually a whole product each), "ways" ([{"depth", "count"}]:
    each depth there are folders at, with how many), "more" (it stopped counting: there are at least so many), "whole"
    (it can be added as one product: not with Hoard's downloads folder inside it), "linked" (it's in Local already,
    listed where it is) and "inside_linked" (how many folders inside it are); of a file "size". Raises ValueError with
    what's wrong with it, as local.check_source."""
    source = local.check_source(root, path, copy=True, around_ok=True)
    out = {"path": str(source), "name": source.name or str(source), "one": local.package(source), "suggest": 0}
    if source.is_file():
        return {**out, "kind": "file", "size": source.stat().st_size}
    inside = root.resolve()
    seen = _Look(inside, clock)
    try:
        os.scandir(source).close()
    except OSError as e:
        raise ValueError(f"That folder couldn't be read ({e.strerror or e}).") from None
    folders, files = seen.list(source)
    ways, level = [], folders
    for depth in local.DEPTHS:
        if not level:
            break
        ways.append({"depth": depth, "count": len(level)})
        if depth < local.DEPTHS[-1]:
            level = [below for f in level for below in seen.list(f)[0]]
    whole = not local._own(source, inside)
    guess = 0 if out["one"]["ready"] else suggest(folders, files, _Look(inside, clock))
    if not whole and ways and not guess:
        guess = 1
    found = local.linked_at(root, source)
    return {**out, "kind": "folder", "folders": len(folders), "files": len(files),
            "packages": sum(f.lower().endswith(PACKAGES) for f in files), "ways": ways, "more": seen.over, "whole": whole,
            "suggest": guess if any(w["depth"] == guess for w in ways) else 0,
            "linked": f"{local.LOCAL}/{found[1]['folder']}" if found else "", "inside_linked": len(local.linked_inside(root, source))}
