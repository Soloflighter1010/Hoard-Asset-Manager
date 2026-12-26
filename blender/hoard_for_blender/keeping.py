"""What you've imported, in Blender's own Asset Browser: a product kept there can be dragged into any file.

Each is a .blend file in a folder of the add-on's, which Blender has as an asset library called Hoard: the product's collection,
with its materials and pictures, the picture its store has of it, and who made it. It's a copy: what's in your file stays as it
is, and so does your library. What's noted of where it came from goes with it, so a file you drag it into lists it too.
"""
from __future__ import annotations

import hashlib
import os
import uuid
from pathlib import Path

import bpy
import numpy

from . import importing, library, session
from .shared import rules

NAME = "Hoard"                   # the asset library's
_OURS = uuid.UUID("5b0c6a0e-3f0a-5d5c-9a51-6f61726400ad")   # (what a catalog's own id is made from, with its name)
_HEAD = "# This is an Asset Catalog Definition file for Blender.\n#\n# Hoard for Blender keeps it.\n\nVERSION 1\n\n"


class Cant(Exception):
    """Why it isn't kept, in words for you, and what goes in their gap."""


def folder() -> Path:
    """Where they're kept."""
    return Path(bpy.utils.user_resource("DATAFILES", path="hoard_assets", create=True))


def file_of(product_folder: str, name: str) -> Path:
    """The .blend file a product is kept in: one each, so keeping it again replaces it."""
    return folder() / f"{rules.safe_name(name, 60)} {_mark(product_folder)}.blend"


def _mark(product_folder: str) -> str:
    """What a product's file ends with, whatever it's called."""
    return hashlib.sha256(product_folder.encode("utf-8", "surrogatepass")).hexdigest()[:8]


def is_kept(product_folder: str, name: str) -> bool:
    """Is it in the Asset Browser already?"""
    return file_of(product_folder, name).is_file()


def _its_own(context, product_folder: str):
    """The product's collection in this scene: the one its imports went in."""
    todo = [context.scene.collection]
    while todo:
        for c in todo.pop(0).children:
            held = importing.marked(c)
            if held and held["folder"] == product_folder:
                return c
            todo.append(c)
    return None


def _catalog(path: str) -> str:
    """A catalog's id, by its place in the tree; it's added to the library's list of them when it isn't there."""
    made, at = str(uuid.uuid5(_OURS, path)), folder() / "blender_assets.cats.txt"
    try:
        said = at.read_text("utf-8")
    except (OSError, UnicodeDecodeError):
        said = _HEAD
    if made not in said:
        part = at.with_suffix(".part")
        part.write_text(said.rstrip("\n") + f"\n{made}:{path}:{path.replace('/', '-')}\n", "utf-8")
        os.replace(part, at)
    return made


def _picture(collection, product) -> None:
    """Give it the product's own picture, as the panel shows it."""
    if product is None:
        return
    session.state.spent = 0.0
    session.picture(product)   # (read, if it hasn't been)
    held = session.state.pictures.get("p:" + product.key)
    if held is None or not all(held.image_size):
        return
    wide, tall = held.image_size
    dots = numpy.empty(wide * tall, numpy.int32)
    held.image_pixels.foreach_get(dots)
    shown = collection.preview_ensure()
    shown.image_size = (wide, tall)
    shown.image_pixels.foreach_set(dots)


def _library(context) -> None:
    """Have Blender list the folder as an asset library, once."""
    at, held = str(folder()), context.preferences.filepaths.asset_libraries
    same = lambda a: os.path.normcase(os.path.normpath(bpy.path.abspath(a))) == os.path.normcase(os.path.normpath(at))   # noqa: E731
    if any(same(one.path) for one in held if one.path):
        return
    before = len(held)
    bpy.ops.preferences.asset_library_add(directory=at)
    if len(held) > before:
        held[-1].name, held[-1].path = NAME, at
        context.preferences.is_dirty = True   # (Blender saves it with the rest of your preferences)


def keep(context, product_folder: str) -> str:
    """Keep a product of this file in the Asset Browser; returns its name."""
    c = _its_own(context, product_folder)
    if c is None or c.library is not None:
        raise Cant("Its collection isn't in this scene any more, so there's nothing to keep. Import it again first.")
    if not c.all_objects:
        raise Cant("Its collection is empty.")
    held, lib = importing.marked(c), session.state.lib
    file = file_of(product_folder, held["name"])
    part = file.with_name(file.stem + ".part")
    mine, pictured = c.asset_data is not None, c.preview is not None   # (mine: you'd marked it as an asset of this file's own)
    # What's hidden by the eye in the Outliner is hidden in this file's view only: in the copy it's hidden by the screen.
    hidden = [ob for ob in c.all_objects if ob.name in context.view_layer.objects and ob.hide_get() and not ob.hide_viewport and ob.library is None]
    try:
        if not mine:
            c.asset_mark()
            data = c.asset_data
            data.author, data.description = held["creator"], f"{held['name']}, from {library.label(held['store'])}"
            data.catalog_id = _catalog(f"{library.label(held['store'])}/{rules.safe_name(held['creator'] or 'Unknown creator', 60)}")
            data.tags.new(library.label(held["store"]), skip_if_exists=True)
            _picture(c, lib.by_key.get(product_folder) if lib else None)
        for ob in hidden:
            ob.hide_viewport = True
        bpy.data.libraries.write(str(part), {c}, fake_user=True, compress=True)
        os.replace(part, file)
        for old in folder().glob(f"* {_mark(product_folder)}.blend"):
            if old != file:
                old.unlink()   # (the same product, under the name it had)
        _library(context)
    except (OSError, RuntimeError) as e:
        raise Cant("It couldn't be kept: {}", (str(e).strip() or type(e).__name__).splitlines()[0]) from None
    finally:
        for ob in hidden:
            ob.hide_viewport = False
        if not mine and c.asset_data is not None:
            c.asset_clear()
            if c.preview is not None and not pictured:
                c.preview.image_size = c.preview.icon_size = (0, 0)
        try:
            part.unlink(missing_ok=True)
        except OSError:
            pass
    return held["name"]
