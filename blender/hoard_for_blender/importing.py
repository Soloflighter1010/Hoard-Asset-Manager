"""Bringing a file from your library into Blender, and remembering which product it came from.

Each model or .blend file goes in a collection named after its product (and several models brought in together, each in one
of its own inside that). Blender's own importers do the reading; this finds the files (taking them out of their archive if
they're in one), and gives a model from a Unity package the textures its Unity materials use. A Unity prefab is put together from
its models (assembling.py), and an outfit's goes on the avatar that's here (wearing.py). A Unity scene is put together the same way, each of
its top objects as a prefab of its own. Nothing here ever turns on Blender's Auto Run: scripts in a .blend file aren't run.
"""
# (no "from __future__ import annotations" here: Blender reads the properties from the annotations themselves)
import contextlib
import json
import os
import shutil
import tempfile
import threading
import time
from collections import Counter
from pathlib import Path

import bpy
from bpy.props import BoolProperty, CollectionProperty, IntProperty, StringProperty
from mathutils import Matrix

from . import assembling, clearing, constraining, contents, library, lighting, loading, materials, memory, moving, particles, posing, preparing, progressing, session, shaping, switching, unpacking, wearing
from .shared import fbxparts
from .words import say

TAG = "hoard"                    # the custom property that says which product something came from
FEW = 5                          # shape keys an import names, of those it says it kept or couldn't put on
# Blender's importers for each kind of model: the first that this Blender has is used, with whichever of these settings
# it knows. (Blender 4.5 has a faster FBX importer beside the old one; 4.0's STL importer is an add-on.)
IMPORTERS = {
    ".fbx": (("wm.fbx_import", {}), ("import_scene.fbx", {})),
    ".obj": (("wm.obj_import", {}),),
    ".glb": (("import_scene.gltf", {"import_scene_as_collection": False}),),
    ".gltf": (("import_scene.gltf", {"import_scene_as_collection": False}),),
    ".vrm": (("import_scene.vrm", {}), ("import_scene.gltf", {"import_scene_as_collection": False})),
    ".stl": (("import_mesh.stl", {}), ("wm.stl_import", {})),
    ".ply": (("wm.ply_import", {}),),
    ".usd": (("wm.usd_import", {}),), ".usda": (("wm.usd_import", {}),), ".usdc": (("wm.usd_import", {}),), ".usdz": (("wm.usd_import", {}),),
    ".abc": (("wm.alembic_import", {"as_background_job": False}),),
    ".dae": (("wm.collada_import", {}),),
}
MADE = ("objects", "collections", "materials", "images")   # what an import can add, that's marked with its product


class Failed(Exception):
    """Why nothing was brought in, in words for you."""


# ----------------------------------------------------------------------------- what came from where

def mark(thing, product, item) -> None:
    """Note on something in this file which product it came from: enough for the credits list, and nothing of yours (no
    order page, note or folder on your computer)."""
    if getattr(thing, "library", None) is None and isinstance(product, library.Project):
        # (one of your own Unity projects: only what finds its collection again, and nothing about it)
        thing[TAG] = {"store": product.store, "name": "", "creator": "", "page": "", "folder": product.folder, "file": "", "when": library.now()}
    elif getattr(thing, "library", None) is None:
        thing[TAG] = {"store": product.store, "name": product.name, "creator": product.creator, "page": product.page or "",
                      "folder": product.folder, "file": " > ".join((item.source, *item.inside)), "when": library.now()}


def marked(thing) -> dict | None:
    """What mark noted, or None."""
    try:
        held = thing.get(TAG)
        held = held.to_dict() if hasattr(held, "to_dict") else held
    except (AttributeError, TypeError):
        return None
    return held if isinstance(held, dict) and all(isinstance(held.get(k), str) for k in ("store", "name", "creator", "folder", "when")) else None


def _in_use():
    """Everything in this file that's in use: the objects in its scenes, their materials, and those materials' pictures;
    and a material or picture kept on its own. (What you've deleted stays in Blender until the file is saved and opened
    again: it isn't in use.)"""
    materials = {m for m in bpy.data.materials if m.use_fake_user}
    images = {i for i in bpy.data.images if i.use_fake_user}
    # (what's linked can't be marked itself: the collection it was put in is)
    yield from (c for c in bpy.data.collections if c.library is None and c.users and any(o.library for o in c.all_objects))
    for ob in bpy.data.objects:
        if ob.users_collection:
            yield ob
            materials.update(slot.material for slot in ob.material_slots if slot.material)
    for m in materials:
        yield m
        images.update(n.image for n in (m.node_tree.nodes if m.node_tree else ()) if n.type == "TEX_IMAGE" and n.image)
    yield from images


def used_here() -> list[dict]:
    """The products this file uses, each once: what mark noted (the latest import's), and how many objects are from it."""
    if session.recent(1.5):
        return session.state.used_cache[2]
    out: dict[str, dict] = {}
    for thing in _in_use():
        held = marked(thing)
        if held and held["store"] != "Unity":   # (your own projects have nobody to credit)
            was = out.setdefault(held["folder"], {**held, "objects": 0})
            was["objects"] += isinstance(thing, bpy.types.Object)
            if held["when"] > was["when"]:
                was.update(when=held["when"])
    rows = sorted(out.values(), key=lambda u: u["name"].casefold())
    lib = session.state.lib
    for u in rows:
        p = lib.by_key.get(u["folder"]) if lib else None
        u["newer"] = bool(p) and library.newer_files(lib, p, u["when"], contents.might_hold)
        u["waiting"] = session.state.updates.get((u["store"].lower(), u["name"].strip()), 0)
    session.state.used_cache = (time.monotonic(), None, rows)
    return rows


# ----------------------------------------------------------------------------- importing

def operator(name: str):
    """One of Blender's operators, or None when this Blender hasn't got it."""
    group, _, op = name.partition(".")
    found = getattr(getattr(bpy.ops, group), op)
    try:
        found.get_rna_type()
        return found
    except (KeyError, AttributeError, RuntimeError):
        return None


def importers(name: str) -> list:
    """The importers this Blender has for a model, best first: [(operator, settings it knows)]."""
    out = []
    for op_name, wanted in IMPORTERS.get(os.path.splitext(name)[1].lower(), ()):
        op = operator(op_name)
        if op:
            known = op.get_rna_type().properties.keys()
            out.append((op, {k: v for k, v in wanted.items() if k in known}))
    return out


def _held() -> dict:
    """What's in this file now, by kind."""
    return {kind: {t.as_pointer() for t in getattr(bpy.data, kind)} for kind in MADE}


def _new(before: dict) -> dict:
    """What's been added since."""
    return {kind: [t for t in getattr(bpy.data, kind) if t.as_pointer() not in before[kind]] for kind in MADE}


def _layers(top, collection) -> list:
    """A collection's place in the view layer, which is what's made active, after each it's in."""
    if top.collection == collection:
        return [top]
    return next(([top, *found] for child in top.children if (found := _layers(child, collection))), [])


def _own_collection(context, product):
    """The product's collection in this scene: one made for it before, or a new one."""
    for c in context.scene.collection.children_recursive:
        held = marked(c)
        if held and held["folder"] == product.folder and c.library is None:
            return c
    c = bpy.data.collections.new(product.name[:60])
    context.scene.collection.children.link(c)
    return c


class _OwnNames:
    """While it's open, nothing in this file has a material's name (or an object's), so a model's materials keep theirs: Blender
    would call its Body Body.001 when there's a Body already, and a model can have a Body.001 of its own. Then names has what
    each new one is called in the model, and what was here is called what it was."""

    def __init__(self, kind: str = "materials"):
        self.names, self.all = {}, getattr(bpy.data, kind)

    def __enter__(self):
        self.was = []
        for m in list(self.all):   # (a list of its own: Blender's is in order of name, which this changes)
            if m.library is None:
                name = m.name
                try:
                    m.name = f"hoard {len(self.was)}"
                except (AttributeError, RuntimeError):
                    continue   # (one that can't be renamed keeps its name)
                self.was.append((m, name))
        self.before = {m.as_pointer() for m in self.all}
        return self

    def __exit__(self, *exc):
        self.names = {m: m.name for m in self.all if m.as_pointer() not in self.before}
        for n, m in enumerate(self.names):
            m.name = f"hoard new {n}"
        for m, name in self.was:
            m.name = name
        for m, name in self.names.items():   # (one that's taken gets a number: Blender 4.0 would rename the other instead)
            m.name = assembling.free_name(self.all, name)
        return False


def _own_words(e: Exception, path: Path) -> str:
    """What one of Blender's importers said was wrong, without the whole path of a temporary file."""
    return str(e).strip().splitlines()[-1].removeprefix("Error: ").replace(str(path), path.name)


def _gather(scene, collection, made: dict) -> None:
    """Put in the collection whatever an importer put straight in the scene (Blender's glTF importer does)."""
    inside = {collection, *collection.children_recursive}
    for c in made["collections"]:
        if c in set(scene.collection.children) and c not in inside:
            scene.collection.children.unlink(c)
            collection.children.link(c)
    inside = {collection, *collection.children_recursive}
    for ob in made["objects"]:
        if ob.name in scene.collection.objects:
            scene.collection.objects.unlink(ob)
        if not inside & set(ob.users_collection):
            collection.objects.link(ob)


class _Into:
    """While it's open, what's imported goes in a collection; then the one that was active is again."""

    def __init__(self, context, collection):
        self.view, self.collection = context.view_layer, collection

    def __enter__(self):
        self.was = self.view.active_layer_collection
        layers = _layers(self.view.layer_collection, self.collection)
        for layer in layers[1:]:   # (nothing can be set up in one that's hidden: it's shown, with what's new in it)
            layer.exclude = layer.hide_viewport = layer.collection.hide_viewport = False
        if layers:
            self.view.active_layer_collection = layers[-1]

    def __exit__(self, *exc):
        try:
            self.view.active_layer_collection = self.was
        except (ReferenceError, TypeError, RuntimeError):
            pass
        return False


def _object_mode(context) -> None:
    """Leave Edit or Sculpt Mode, which Blender's importers won't work in."""
    if context.mode != "OBJECT" and context.active_object and bpy.ops.object.mode_set.poll():
        bpy.ops.object.mode_set(mode="OBJECT")


def temporary() -> Path:
    """A new folder of Blender's own temporary files, which Blender empties as it closes."""
    return Path(tempfile.mkdtemp(prefix="hoard-", dir=bpy.app.tempdir or None))


@contextlib.contextmanager
def _for_the_older(data: bytes | None, path: Path):
    """While it's open, Blender's older importer reads an .fbx without the shape keys it would stop at (they're put back: shaping.mend). It's
    still given the file itself, since it looks for the textures beside that."""
    try:
        fit = fbxparts.without_odd_shapes(data) if data else None
        from io_scene_fbx import parse_fbx
    except (fbxparts.NotAModel, ImportError):
        fit = None
    if fit is None:
        yield
        return
    folder, real = temporary(), parse_fbx.parse

    def parse(filepath, *more, **how):
        """The copy, for this file."""
        return real(str(folder / path.name) if str(filepath) == str(path) else filepath, *more, **how)
    try:
        (folder / path.name).write_bytes(fit)
        parse_fbx.parse = parse
        yield
    finally:
        parse_fbx.parse = real
        shutil.rmtree(folder, ignore_errors=True)


def _bring_in(context, item, path: Path, tools: list, collection, within: bool = True) -> tuple[dict, dict]:
    """Have one of Blender's importers read a model into a collection. within: its shape keys are kept within what Unity shows. Returns
    what it added, and {each of its materials: what it's called in the model}."""
    before, said, fbx = _held(), None, path.read_bytes() if item.name.lower().endswith(".fbx") else None
    # (an .abc has no materials of its own: Blender gives it this file's, by their names)
    with _Into(context, collection), contextlib.nullcontext() if item.name.lower().endswith(".abc") else _OwnNames() as own:
        for op, settings in tools:
            try:
                with _for_the_older(fbx if op.idname_py() == "import_scene.fbx" else None, path):
                    done = "FINISHED" in op(filepath=str(path), **settings)
                if done and _new(before)["objects"]:
                    break
            except RuntimeError as e:   # (the importer's own words)
                said = said or _own_words(e, path)
        else:
            raise Failed(say("Blender couldn't import {}.").format(item.name) + (f" {said}" if said else ""))
        if fbx:
            new = _new(before)["objects"]
            shaping.mend(fbx, new)
            shaping.begin(new, within)
    made = _new(before)
    _gather(context.scene, collection, made)
    return made, own.names if own else {}


def place(context, objects: list, how: preparing.Settings) -> None:
    """Make what came in as big as how.scale says, from the middle of the scene, and put it at the 3D cursor when how.at_cursor:
    those of its objects that are in nothing else, so the rest go with them. Something put on what was here already (an outfit, on an
    avatar's bones) is left where that has it."""
    if how.scale == 1.0 and not how.at_cursor:
        return
    mine = set(objects)
    if any(ob.parent is not None and ob.parent not in mine for ob in objects):
        return
    move = (Matrix.Translation(context.scene.cursor.location) if how.at_cursor else Matrix()) @ Matrix.Scale(how.scale, 4)
    for ob in objects:
        if ob.parent is None:
            ob.matrix_world = move @ ob.matrix_world
            moving.placed_by(ob, move)


def shown_all(work, dressed) -> None:
    """Show the parts that Unity has switched off (preparing.Settings.hide, off). work: the Assembler that put them together. What's
    never drawn in Unity stays hidden: a lower level of detail, and what's cut away whole."""
    for node, ob in work.made.items():
        if node.lod or dressed.visible(node) or not ob.hide_get():
            continue
        ob.hide_render = False
        try:
            ob.hide_set(False)
        except RuntimeError:   # (it isn't in this scene)
            pass


def _unless_empty(collection) -> None:
    """Take away a collection that was made for something that didn't come in."""
    if not collection.all_objects and not marked(collection):
        bpy.data.collections.remove(collection)


def _taken_out(lib, product, todo: list, early: list, folder: Path, tell, stop) -> tuple[dict, dict]:
    """Take these models out of their downloads, with the pictures already known to be theirs and the files they name: all in
    one reading. When one of several can't be, each on its own, so it doesn't stop the others. Returns ({a file: where it is},
    {a model that couldn't be: why})."""
    where, wrong = {}, {}
    try:
        where = contents.take_out(lib, product, [*todo, *early], folder, tell, stop)
    except contents.CantOpen:
        if len(todo) == 1 and not early:
            raise
        shutil.rmtree(folder, ignore_errors=True)
        for n, item in enumerate(todo):
            (folder / f"m{n}").mkdir(parents=True)
            try:
                where.update(contents.take_out(lib, product, [item], folder / f"m{n}", lambda part, n=n: tell((n + part) / len(todo)), stop))
            except contents.CantOpen as e:
                wrong[item] = str(e)   # (its pictures are tried again once the models are in: _dress)
    for item in todo:
        if item.inside and item in where:
            try:
                contents.take_named(lib, product, item, where[item], folder, stop)
            except contents.CantOpen as e:
                wrong[item] = str(e)
    if len(wrong) == len(todo):
        raise contents.CantOpen(next(iter(wrong.values())))
    return where, wrong


def bring_models(context, lib, product, items: list, held, textures: bool, within: bool = True, how: preparing.Settings | None = None):
    """Import models. within: their shape keys are kept within what Unity shows. how: how big, and where (preparing.py's other
    settings). A generator: it yields the slow work (reading
    archives, once for all of them) for its operator to do beside Blender, is sent the answer, and does what touches Blender itself in
    between. Its last answer is what to say, and how: as a WARNING when some didn't come in. Stopped between two models, those that are
    in stay."""
    many, came, wrong, stopped = len(items) > 1, [], [], False
    tools = {item: importers(item.name) for item in items}
    todo = [item for item in items if tools[item]]
    for ending in sorted({os.path.splitext(item.name)[1].lower() for item in items if not tools[item]}):
        wrong.append(say("This Blender can't open {} files.").format(ending))
    if not todo:
        raise Failed(wrong[0])
    folder = temporary()
    try:
        # (the textures their settings name come out in the same reading of the package as the models)
        given = {item: list(contents.looks_for(held, item, list(held.looks.get(item.archive, {}).get("models", {}).get(item.guid, {}))).values())
                 for item in todo if textures and item.guid}
        early = dict.fromkeys(i for item, looks in given.items() for i in contents.pictures_for(held, item, looks).values())
        where, left = yield lambda tell, stop: _taken_out(lib, product, todo, list(early), folder, tell, stop)
        wrong += [f"{item.name}: {say(why)}" for item, why in left.items()]
        todo = [item for item in todo if item not in left]
        _object_mode(context)
        before, top = _held(), _own_collection(context, product)
        for n, item in enumerate(todo):
            own = top
            try:
                if many:   # (between two of them, Blender shows how far it's got, and hears Esc)
                    yield holding(lambda tell, stop: stop(), say("Models: {} of {}").format(n + 1, len(todo)), spread(0.4, 0.9, n, len(todo)))
                    own = bpy.data.collections.new(Path(item.name).stem[:60])
                    top.children.link(own)
                came.append((item, *_bring_in(context, item, where[item], tools[item], own, within)))
            except contents.Stopped:
                stopped = True
                break
            except Failed as e:
                wrong.append(str(e))
                if many:
                    _unless_empty(own)
        if not came:
            _unless_empty(top)
            raise contents.Stopped if stopped else Failed(wrong[0])
        if many and not stopped:
            try:   # (Esc while Blender read the last one: they're all in, so there's nothing left to stop but their pictures)
                yield holding(lambda tell, stop: stop(), say("Models: {} of {}").format(len(todo), len(todo)), (0.9, 0.9))
            except contents.Stopped:
                pass
        missing = (yield from _dress(lib, product, held, came, folder, where)) if textures else 0
        pictures = _new(before)["images"]
        _pack(pictures)
        for item, made, _names in came:
            for thing in (*made["objects"], *made["collections"], *made["materials"]):
                mark(thing, product, item)
        place(context, [ob for _item, made, _names in came for ob in made["objects"]], how or preparing.Settings())
        for image in pictures:
            mark(image, product, _whose(image, came))
        mark(top, product, came[0][0])
        plain = yield from loading.settle(context, [ob for _item, made, _names in came for ob in made["objects"]])
        session.state.ticked.difference_update(item for item, *_ in came)
        if not many:
            text = say("Imported {}.").format(came[0][0].name)
        elif stopped:
            text = say("Stopped after {} of {} models.").format(len(came), len(items))
        elif len(came) == len(items):
            text = say("Imported {} models.").format(len(came))
        else:
            text = say("Imported {} of {} models.").format(len(came), len(items))
        if any(c.users and os.path.realpath(bpy.path.abspath(c.filepath)).startswith(os.path.realpath(folder) + os.sep) for c in bpy.data.cache_files):
            folder = None   # (Blender reads an .abc's or .usd's animation from the file as it plays: it stays until Blender closes)
            text += " " + say("Its animation is read from the file as it plays, so it's gone once Blender closes: to keep it, unpack the download "
                              "and import it from there.")
        text += " " + plain if plain else ""
        if missing:
            text += " " + (say("{} of their textures couldn't be found.") if many else say("{} of its textures couldn't be found.")).format(missing)
        return (" ".join([text, *wrong[:3]]), "WARNING") if wrong else text
    finally:
        if folder:
            shutil.rmtree(folder, ignore_errors=True)


def _whose(image, came: list):
    """The model a picture came with: the first that shows it."""
    for item, made, _names in came:
        if any(n.type == "TEX_IMAGE" and n.image == image for m in made["materials"] if m.node_tree for n in m.node_tree.nodes):
            return item
    return came[0][0]


def _dress(lib, product, held, came: list, folder: Path, where: dict):
    """Give what was imported its textures: the pictures it names and Blender didn't find, then what its Unity materials
    use. came: [(a file, what it added, {a material: its name in the model})]. What they all need is taken out at once, and
    a picture two of them use is loaded once. Returns how many couldn't be found."""
    needs = []
    for item, made, own in came:
        # (by whether the file is there, not whether there's a picture: the .obj importer stands a magenta one in for it)
        lost = [i for i in made["images"] if i.source == "FILE" and not i.packed_file and not os.path.isfile(bpy.path.abspath(i.filepath))]
        looks = contents.looks_for(held, item, list(own.values())) if item.guid else {}
        needs.append((own, {i: contents.by_name(held, item, i.filepath or i.name) for i in lost}, looks, contents.pictures_for(held, item, looks.values())))
    wanted = [i for i in dict.fromkeys(i for _own, named, _looks, pictures in needs for i in (*filter(None, named.values()), *pictures.values()))
              if i not in where]
    if wanted:
        try:
            more = yield holding(lambda tell, stop: contents.take_out(lib, product, wanted, folder / "textures", tell, stop), say("Textures"), (0.92, 1.0))
            where.update(more)
        except (contents.Stopped, contents.CantOpen):   # (the models are in already: they stay, without them)
            pass
    missing, loaded = set(), {}
    for own, named, looks, pictures in needs:
        for image, found in named.items():
            if found in where:
                _swap(image, where[found], loaded)
            else:
                missing.add(os.path.basename((image.filepath or image.name).replace("\\", "/")).casefold())
        missing.update(i for i in pictures.values() if i not in where)
        for m, name in own.items():
            look = looks.get(name)
            if look:
                _wear(m, look, {g: where[i] for g, i in pictures.items() if i in where}, loaded)
    for (path, *_), image in loaded.items():   # (one numbered for a stand-in of the same name, that's gone now)
        name = os.path.basename(path)
        if image.name[:-4] == name and name not in bpy.data.images:
            image.name = name
    return len(missing)


def _swap(lost, path: Path, loaded: dict) -> None:
    """Put the real picture everywhere a lost one is used (it can't always be loaded again itself: Blender 4's .obj
    importer makes its stand-in another kind of image). One that's in already, read the same way, is used again."""
    key, name = (str(path), lost.alpha_mode, lost.colorspace_settings.name), lost.name
    image = loaded.get(key)
    fresh = image is None
    if fresh:
        image = loaded[key] = bpy.data.images.load(str(path), check_existing=False)
        image.alpha_mode = lost.alpha_mode
        try:
            image.colorspace_settings.name = lost.colorspace_settings.name
        except TypeError:
            pass   # (none was set)
    lost.user_remap(image)
    bpy.data.images.remove(lost)
    if fresh:
        image.name = name


def _picture(path: Path, loaded: dict, data: bool = False):
    """A picture as Blender's image, each loaded once an import. data: it's numbers (a normal map), not colours."""
    key = (str(path), data)
    if key not in loaded:
        image = bpy.data.images.load(str(path), check_existing=False)
        if data:
            image.colorspace_settings.name = "Non-Color"
        loaded[key] = image
    return loaded[key]


def _surface(material):
    """A material's Principled BSDF, made when it hasn't one; None when it has nodes of another kind."""
    if material.node_tree is None or not material.use_nodes:
        material.use_nodes = True
    nodes = material.node_tree.nodes
    return next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)


def _wear(material, look: dict, pictures: dict, loaded: dict) -> None:
    """A Unity material's main picture, colour and normal map, on a Blender material. What the model brought itself is
    left alone."""
    shader = _surface(material)
    if shader is None:
        return
    tree = material.node_tree
    base, main, colour = shader.inputs["Base Color"], look["main"], look["colour"]
    if main and main["guid"] in pictures and not _shows(base):
        node = _texture(tree, _picture(pictures[main["guid"]], loaded), main, shader, 0)
        out = node.outputs["Color"]
        if colour and any(c < 0.999 for c in colour[:3]):
            tint = tree.nodes.new("ShaderNodeMix")
            tint.data_type, tint.blend_type = "RGBA", "MULTIPLY"
            tint.location = (shader.location.x - 200, shader.location.y)
            tint.inputs[0].default_value = 1.0
            tree.links.new(out, tint.inputs[6])
            tint.inputs[7].default_value = (*colour[:3], 1.0)
            out = tint.outputs[2]
        tree.links.new(out, base)
        if look["see_through"] and not _shows(shader.inputs["Alpha"]):
            tree.links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
            if hasattr(material, "blend_method") and bpy.app.version < (4, 2, 0):
                material.blend_method = "HASHED"
    elif colour and not main and not _shows(base):
        base.default_value = (*colour[:3], 1.0)
    normal = look["normal"]
    if normal and normal["guid"] in pictures and not _shows(shader.inputs["Normal"]):
        node = _texture(tree, _picture(pictures[normal["guid"]], loaded, data=True), normal, shader, -300)
        bump = tree.nodes.new("ShaderNodeNormalMap")
        bump.location = (shader.location.x - 200, shader.location.y - 300)
        tree.links.new(node.outputs["Color"], bump.inputs["Color"])
        tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])


def _shows(socket, deep: int = 8) -> bool:
    """Does a picture that's really there reach this already? (Blender's older FBX importer leaves an empty normal map on
    every material: that's nothing.)"""
    for link in socket.links:
        node = link.from_node
        if node.type == "TEX_IMAGE":
            if node.image and node.image.has_data:
                return True
        elif deep and any(_shows(i, deep - 1) for i in node.inputs if i.is_linked):
            return True
    return False


def _texture(tree, image, look: dict, shader, down: int):
    """A picture's node, repeated and moved as the Unity material says."""
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    node.location = (shader.location.x - 500, shader.location.y + down)
    if look["scale"] != [1.0, 1.0] or look["offset"] != [0.0, 0.0]:
        place = tree.nodes.new("ShaderNodeMapping")
        place.location = (node.location.x - 200, node.location.y)
        place.inputs["Scale"].default_value = (*look["scale"], 1.0)
        place.inputs["Location"].default_value = (*look["offset"], 0.0)
        where = tree.nodes.new("ShaderNodeTexCoord")
        where.location = (place.location.x - 200, place.location.y)
        tree.links.new(where.outputs["UV"], place.inputs["Vector"])
        tree.links.new(place.outputs["Vector"], node.inputs["Vector"])
    return node


def _size_of(image) -> int:
    """How large a picture's file is, that keeping it in the .blend file reads in: 0 when it isn't there."""
    try:
        return os.path.getsize(bpy.path.abspath(image.filepath)) if image.source == "FILE" and image.filepath else 0
    except OSError:
        return 0


def _pack(images) -> None:
    """Keep pictures in the .blend file: what was taken out of an archive is about to go, and a file you share would name
    the folder on your computer the others are in, and be without them."""
    for image in images:
        if image.source != "FILE" or not image.filepath:
            continue
        path = bpy.path.abspath(image.filepath)
        name = "//" + os.path.basename(path.replace("\\", "/"))
        if not image.packed_file and os.path.isfile(path):
            loading.weigh(image, path)
        try:
            if not image.packed_file:
                image.pack()
        except RuntimeError:
            continue   # (one that isn't there, or Blender can't read: left as it is, and shown as missing)
        _forget(image, "filepath_raw", name)
        for held in image.packed_files:
            _forget(held, "filepath", name)


def _forget(thing, at: str, name: str) -> None:
    """Put a name where a path was. (Blender saves all the room it keeps for a path, with whatever was there before a
    shorter one: it's written over first.)"""
    setattr(thing, at, "/" * 1000)
    setattr(thing, at, name)


# ----------------------------------------------------------------------------- .blend files

def blend_holds(path: Path) -> dict:
    """What's in a .blend file: {"collections": the names of those with something in them, "objects": of the objects that
    are in none of them, "scripts": how many}. Nothing stays in this file, and nothing in that one is run."""
    before = set(bpy.data.libraries)
    try:
        # (which object is in which collection is only known once they're linked. bpy.data.temp_data, made for looking, makes
        # Blender 4 crash)
        with bpy.data.libraries.load(str(path), link=True) as (there, here):
            here.collections = list(there.collections)
            objects = list(there.objects)
            scripts = sum(1 for t in there.texts if t.lower().endswith(".py")) or len(there.texts)
        full = {c.name: {o.name for o in c.all_objects} for c in here.collections if c}
        inside = set().union(*full.values())
        return {"collections": [name for name, held in full.items() if held], "objects": [o for o in objects if o not in inside],
                "scripts": scripts}
    except (OSError, RuntimeError, UnicodeDecodeError) as e:
        raise Failed(say("Blender couldn't open {}. It may be from a newer Blender, or damaged.").format(path.name)) from e
    finally:
        for linked in set(bpy.data.libraries) - before:
            bpy.data.libraries.remove(linked)


def bring_blend(context, lib, product, item, held, path: Path, names: list[str], link: bool, folder: Path):
    """Append (or link) what's named from a .blend file: ["Collection/Hats", "Object/Hat"]. A generator, as bring_models is."""
    _object_mode(context)
    before = _held()
    collection = _own_collection(context, product)
    with _Into(context, collection):
        try:
            op = bpy.ops.wm.link if link else bpy.ops.wm.append
            op(filepath=os.path.join(str(path), names[0]), directory=str(path) + os.sep, filename=names[0], files=[{"name": n} for n in names])
        except RuntimeError as e:
            raise Failed(say("Blender couldn't import {}.").format(item.name) + " " + _own_words(e, path)) from e
    made = _new(before)
    if not made["objects"] and not made["collections"]:
        raise Failed(say("Blender couldn't import {}.").format(item.name))
    missing = 0
    if not link:
        missing = yield from _dress(lib, product, held, [(item, made, {})], folder, {item: path})
        made = _new(before)   # (a lost picture has been changed for the real one)
        _pack(made["images"])
    for things in made.values():
        for thing in things:
            mark(thing, product, item)
    mark(collection, product, item)
    text = (say("Linked {}.") if link else say("Imported {}.")).format(item.name)
    return text + (" " + say("{} of its textures couldn't be found.").format(missing) if missing else "")


# ----------------------------------------------------------------------------- pictures

def bring_picture(context, lib, product, item, material: bool):
    """Add a picture to this file, or a new material that shows it, on the chosen object. A generator, as bring_models is."""
    folder = temporary()
    try:
        where = yield reading(lambda tell, stop: contents.take_out(lib, product, [item], folder, tell, stop))
        try:
            image = bpy.data.images.load(str(where[item]), check_existing=False)
        except RuntimeError as e:
            raise Failed(say("Blender couldn't import {}.").format(item.name)) from e
        mark(image, product, item)
        _pack([image])
        if not material:
            image.use_fake_user = True   # (nothing uses it yet: Blender would leave it out when you save)
            return say("Added {}. Find it wherever Blender asks for an image.").format(item.name)
        m = bpy.data.materials.new(Path(item.name).stem)
        shader = _surface(m)
        node = _texture(m.node_tree, image, {"scale": [1.0, 1.0], "offset": [0.0, 0.0]}, shader, 0)
        m.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
        mark(m, product, item)
        return _on_the_chosen(context, m)
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def takes_materials(ob) -> bool:
    """Can a material be put on this object? (Particles have one of their own, and what they're made from is shared.)"""
    return ob is not None and not particles.either(ob) and hasattr(ob.data, "materials") and ob.library is None and ob.data.library is None


def _on_the_chosen(context, m, onto: tuple | None = None) -> str:
    """Put a material on the selected object, in the slot chosen there; or onto: (an object, which of its slots). Returns what to say."""
    ob, slot = onto or (context.active_object, None)
    if takes_materials(ob) and (onto or ob.select_get()):
        if ob.material_slots:
            ob.material_slots[min(slot, len(ob.material_slots) - 1) if slot is not None else ob.active_material_index].material = m
        else:
            ob.data.materials.append(m)
        if ob.type == "MESH":
            materials.fit(ob)
        return say("{} is on {}.").format(m.name, ob.name)
    m.use_fake_user = True
    return say("Made the material {}. Select an object first to put it on.").format(m.name)


# ----------------------------------------------------------------------------- Unity's prefabs and materials

def bring_material(context, lib, product, item, held, onto: str = "", slot: int = 0, how: preparing.Settings | None = None):
    """A Unity material as Blender's, with its pictures, on the chosen object, or on the one called onto, in that slot of its. how: with its
    matcaps and glow, or not (preparing.py). A generator, as bring_models is."""
    how = how or preparing.Settings()
    folder = temporary()
    try:
        look, package = yield reading(lambda tell, stop: unpacking.material(lib, product, item, held, folder, tell, stop))
        before, maker = _held(), materials.Maker(package.picture, how.matcaps, how.glow, package.grey)
        m = maker.make(look)
        made = _new(before)
        _pack(made["images"])
        for thing in (*made["materials"], *made["images"]):
            mark(thing, product, item)
        text = _on_the_chosen(context, m, (bpy.data.objects[onto], slot) if onto in bpy.data.objects else None)
        return (text + " " + say("{} of its textures couldn't be found.").format(len(maker.lost)), "WARNING") if maker.lost else text
    finally:
        shutil.rmtree(folder, ignore_errors=True)


ALL_KINDS = ("objects", "collections", "meshes", "armatures", "materials", "images", "actions", "cameras", "lights", "node_groups", "particles", "textures")


def _all_held() -> dict:
    """Everything an importer can add to this file, by kind."""
    return {kind: {t.as_pointer() for t in getattr(bpy.data, kind)} for kind in ALL_KINDS}


def _take_back(before: dict) -> None:
    """Leave this file as it was: what's been added since goes."""
    for kind in ALL_KINDS:
        bpy.data.batch_remove([t for t in getattr(bpy.data, kind) if t.as_pointer() not in before[kind]])


def bring_prefab(context, lib, product, item, held, on_avatar: bool, merge: bool = True, within: bool = True, held_so: bool = True,
                 how: preparing.Settings | None = None):
    """Put a Unity prefab together, in a collection of its own; an outfit goes on the avatar that's here (on_avatar), its armature merged with
    the avatar's (merge: when it isn't, each stays its own). within: shape keys are kept within what Unity shows. held_so: with its
    constraints. how: preparing.py's other settings (its materials, what's hidden, its toggles, how big and where). A generator, as
    bring_models is: stopped partway, or when a model in it won't open, nothing of it stays."""
    how = how or preparing.Settings()
    folder = temporary()
    try:
        u = yield lambda tell, stop: unpacking.prefab(lib, product, item, held, folder, tell, stop)
        tools = importers("a.fbx")
        if not tools and u.prefab.models:
            raise Failed(say("This Blender can't open {} files.").format(".fbx"))
        if not any(n.mesh or n.particles and how.particles for n in u.prefab.nodes):
            raise Failed(say("There's nothing to see in {}: it's only settings, or Hoard couldn't find what it uses.").format(item.name))
        _object_mode(context)
        before, was, top = _held(), _all_held(), _own_collection(context, product)
        avatar = wearing.avatar_here(context) if on_avatar and merge and u.dressed.avatar is None else None
        try:
            own = bpy.data.collections.new(Path(item.name).stem[:60])
            top.children.link(own)
            watch = memory.Watch()
            kits, wrong, called, whose = yield from _models_of(context, u, tools, own, within, watch, 0.7)
            yield holding(lambda tell, stop: stop(), say("Putting it together"), (0.7, 0.7))
            with _Into(context, own):
                text, maker, left_out = yield from _assemble(context, u, item, kits, own, avatar, merge, within, held_so, how)
            yield holding(lambda tell, stop: stop(), say("Putting it together"), (0.88, 0.88))
            if watch.short(sum(_size_of(i) for i in bpy.data.images if i.as_pointer() not in was["images"] and not i.packed_file)):   # (they're kept in the file next)
                raise Short(9, 10)
            missing = yield from _their_own(lib, product, held, u, called, whose, folder)
        except BaseException:
            _take_back(was)
            raise
        bpy.data.batch_remove([a for a in bpy.data.actions if a.as_pointer() not in was["actions"]])
        made = _new(before)
        _pack(made["images"])
        for things in made.values():
            for thing in things:
                mark(thing, product, item)
        mark(top, product, item)
        place(context, made["objects"], how)
        particles.fill(context, made["objects"])
        text = " ".join(filter(None, (text, (yield from loading.settle(context, made["objects"], made["materials"])))))
        if u.missing:
            wrong.append(say("Files it uses that Hoard couldn't find: {}.").format(sum(u.missing.values())))
        if u.prefab.odd:
            wrong.append(say("Couldn't be read: {}.").format(", ".join(dict.fromkeys(name for name, _ in u.prefab.odd))))
        if left_out:
            wrong.append(say("Parts that couldn't be put in: {}.").format(", ".join(dict.fromkeys(left_out))))
        if maker.lost or missing:
            wrong.append(say("{} of its textures couldn't be found.").format(len(maker.lost) + missing))
        return (" ".join([text, *wrong[:4]]), "WARNING") if wrong else text
    finally:
        shutil.rmtree(folder, ignore_errors=True)


class _Aside:
    """While it's open, the objects that were in this file are called something no model's are, so each model's keep their names, and
    then they're called what they were. (_OwnNames does that for each model, and for what came in before it, which takes too long when a
    scene brings in hundreds.)"""

    def __enter__(self):
        self.was = []
        for ob in list(bpy.data.objects):
            if ob.library is None:
                name = ob.name
                try:
                    ob.name = f"hoard was {len(self.was)}"
                except (AttributeError, RuntimeError):
                    continue
                self.was.append((ob, name))
        return self

    def __exit__(self, *exc):
        for ob, name in self.was:
            try:
                ob.name = name
            except ReferenceError:   # (one an importer took away)
                continue
        return False


def _models_of(context, u, tools, own, within: bool, watch: memory.Watch | None = None, done: float = 0.85):
    """Each model a prefab or a scene uses, brought in once, in own: (kits ({its GUID: an assembling.Kit}), what went wrong, called ({a name each
    object and material is given for now: what it's called in its model}), whose ({that name: its model's GUID})). watch: a scene's, which
    stops it (Short) when memory runs low. done: how much of the import is, once they're in. A generator, as bring_models is."""
    kits, wrong, called, whose = {}, [], {}, {}
    with _Aside() if watch is not None else contextlib.nullcontext():
        for n, guid in enumerate(u.prefab.models):
            yield holding(lambda tell, stop: stop(), say("Models: {} of {}").format(n + 1, len(u.prefab.models)), spread(0.4, done, n, len(u.prefab.models)))
            if watch is not None and watch.short():
                raise Short(n, len(u.prefab.models))
            path = u.package.picture(guid)
            if path is None or path.suffix.lower() != ".fbx":   # (said, with what else it couldn't read)
                continue
            try:
                with _OwnNames("objects") if watch is None else contextlib.nullcontext() as names:
                    made, _ = _bring_in(context, u.package.items[guid], path, tools, own, within)
            except Failed as e:
                wrong.append(str(e))
                continue
            kits[guid] = assembling.Kit(made["objects"], list(u.prefab.shapes.get(guid, {})), names.names if names else {ob: ob.name for ob in made["objects"]})
            for k, thing in enumerate((*made["objects"], *made["materials"])):   # (so that a part can be called what it is in Unity)
                called[f"hoard {n} {k}"], thing.name = thing.name, f"hoard {n} {k}"
                whose[f"hoard {n} {k}"] = guid
    return kits, wrong, called, whose


def _their_own(lib, product, held, u, called: dict, whose: dict, folder: Path):
    """A model's own materials, where the prefab gives it none of Unity's: as for a model on its own, with their textures. How many of those
    couldn't be found. A generator, as bring_models is."""
    plain: dict[str, dict] = {}
    for m in [m for m in bpy.data.materials if m.name in called]:
        name = called[m.name]
        plain.setdefault(whose[m.name], {})[m] = name
        m.name = assembling.free_name(bpy.data.materials, name)
    pictures = {n.image: m for held_by in plain.values() for m in held_by if m.node_tree for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image}
    if not plain:
        return 0
    return (yield from _dress(lib, product, held, [(u.package.items[guid], {"images": [i for i, m in pictures.items() if m in names]}, names)
                                                   for guid, names in plain.items()], folder, dict(u.package.where)))


def _painters(u, how: preparing.Settings, plain: bool = False) -> tuple:
    """What makes a prefab's (or a scene's) materials, and two that ask it for one, by Unity's number for that: each is made once. The first gives
    a part's (None, and the model's own stays, when they aren't wanted), and the second a particle's (it's None when those aren't). plain: a part's
    are plain until loading.settle(), as a 3D View shows them meanwhile."""
    maker, looks, painted = materials.Maker(u.package.picture, how.matcaps, how.glow, u.package.grey), {}, {}

    def material(ref):
        """A Unity material as Blender's."""
        if not how.unity_looks:
            return None
        if ref not in looks:
            look = u.package.look(ref[0]) if ref[0] else None
            looks[ref] = maker.make(look) if look else None
            if plain and look and look["main"]:
                loading.leave(looks[ref])
        return looks[ref]

    def paint(ref, over: dict):
        """One of a particle's; None for one that only changes how the whole screen looks. over: what changes over its life (particles.over())."""
        key = (ref, json.dumps(over, sort_keys=True))
        if key not in painted:
            said, look = u.package.painted(ref[0])
            painted[key] = maker.particle(said, look, over) if said["how"] != "screen" else None
        return painted[key]
    return maker, material, paint if how.particles else None


def _assemble(context, u, item, kits: dict, own, avatar, merge: bool, within: bool, held_so: bool, how: preparing.Settings | None = None, of: tuple = (0.7, 0.88)):
    """Put a prefab together from its models, in its collection, and on the avatar when it's for one (bring_prefab says how). Returns what to say, what
    made its materials, and the names of the parts that aren't in its models. A generator, as bring_models is."""
    how = how or preparing.Settings()
    maker, material, paint = _painters(u, how, loading.looked_at(context))
    work = assembling.Assembler(context, u.prefab, u.dressed, kits, own, material, merge, paint=paint)
    began = time.monotonic()
    for part in work.steps():
        if time.monotonic() - began > STEP:
            yield holding(lambda tell, stop: stop(), say("Putting it together"), (of[0] + (of[1] - of[0]) * part * 0.8,) * 2)
            began = time.monotonic()
    yield holding(lambda tell, stop: stop(), say("Putting it together"), (of[0] + (of[1] - of[0]) * 0.8,) * 2)
    assembling.clear(kits)
    objects, worn = [o for o in work.made.values()], False
    if not objects:
        raise Failed(say("There's nothing to see in {}: it's only settings, or Hoard couldn't find what it uses.").format(item.name))
    meshes = [o for o in objects if o.type == "MESH"]

    def wanted(node) -> str | None:
        """The avatar's bone that an outfit's node, or the nearest thing it's in that says, is to go on."""
        while node is not None and node not in u.dressed.wants:
            node = node.parent
        return wearing.bone_for(avatar, u.dressed.wants[node]) if node is not None else None
    joined: set = set()   # those that became one of the avatar's own bones
    gone: dict = {}   # {a node of an outfit's skeleton: the avatar's armature, and the bone it is there}
    over = assembling.Matrix()   # how far it was moved to go on that
    if avatar is not None and not any(wearing.is_someone(rig.ob, meshes) for rig in work.rigs):
        context.view_layer.update()
        for rig in list(work.rigs):
            wants = {bone: u.dressed.wants[node] for bone, node in rig.nodes.items() if node in u.dressed.wants}
            pairs = wearing.goes_on(rig.ob, avatar, wants)
            onto = None if pairs else next(filter(None, map(wanted, rig.nodes.values())), None)
            if pairs or onto:
                names, over = wearing.wear(context, rig.ob, avatar, pairs, objects, onto)
                assembling.gather(avatar, {rig.called: names.values()} if avatar.data.collections else {
                    avatar.name: [b.name for b in avatar.data.bones if b.name not in names.values() or b.name in pairs.values()], rig.called: names.values()})
                gone.update({node: (avatar, names[bone]) for bone, node in rig.nodes.items() if bone in names})
                joined.update(node for bone, node in rig.nodes.items() if bone in pairs)
                data, worn = rig.ob.data, True
                bpy.data.objects.remove(rig.ob)
                bpy.data.armatures.remove(data)
                work.rigs.remove(rig)
        for node, ob in work.made.items():
            onto = wanted(node) if ob.parent is None else None
            if onto:
                wearing.hang_on(ob, avatar, onto)
                worn = True
    body = wearing.meshes_of(avatar, objects) if worn else []
    if worn:
        for node, base, given in u.dressed.after:
            if node in work.made:
                ob = work.made[node]
                work.unlinked += [(ob, name) for name in wearing.follow(ob, avatar, base, given, objects, work.set_here.get(ob))]
        if body:
            work.begin(body)
    how_many, left = constraining.hold(context, work, u.prefab, gone, joined, avatar if worn else work.rigs[0].ob if work.rigs else None, over) if held_so else (0, 0)
    for ob in context.selected_objects:
        ob.select_set(False)
    for ob in (*objects, *(rig.ob for rig in work.rigs)):
        ob.select_set(True)   # (what's hidden can't be)
    context.view_layer.objects.active = avatar if worn else work.rigs[0].ob if work.rigs else objects[0]
    text = say("Put {} on {}.").format(item.name, avatar.name) if worn else say("Imported {}.").format(item.name)
    toggles = switching.keep(work, u.dressed, avatar if worn else work.rigs[0].ob if work.rigs else objects[0], body, maker if how.unity_looks else None) if how.toggles else 0
    for rig in () if worn else work.rigs:
        posing.remember(rig.ob, u.dressed.human, rig.nodes)
    if worn:   # (an outfit's bones, on an avatar that has controls)
        clearing.again(avatar)
        switching.still_unmasked(avatar)
    if not how.hide:
        shown_all(work, u.dressed)
    hidden = sum(1 for ob in objects if ob.hide_get())
    text += " " + say("Parts that are hidden, as they are in Unity: {}.").format(hidden) if hidden else ""
    if how_many:
        text += " " + say("With its constraints: {}.").format(how_many)
    if left:
        text += " " + say("Constraints that couldn't be set: {}.").format(left)
    if work.unsettled:
        text += " " + say("Parts fitted to their bones as near as Hoard could, as a bone they're on is scaled to nothing: {}.").format(
            ", ".join(dict.fromkeys(work.unsettled)))
    if work.past:
        text += " " + (say("Shape keys kept at what Unity shows, that were set to more: {}.") if within else
                       say("Shape keys set to more than Unity shows: {}.")).format(len(work.past))
    text += "".join(" " + t for t in [particles_said(objects, work.given_off, work.beyond)] if t)
    text += shape_keys_said(work, u.dressed, u.prefab)
    return text + (" " + say("Its toggles are in Hoard's tab, under Toggles.") if toggles else ""), maker, work.left_out


# ----------------------------------------------------------------------------- Unity's scenes

STEP = 0.25                      # seconds of putting a scene together, at most, between looks at Esc and the status bar


class Short(Failed):
    """Blender was running out of memory partway through a scene, or a prefab, so it was stopped and taken back: at which step of how many."""

    def __init__(self, at: int, of: int):
        super().__init__(say("Blender was running out of memory, so Hoard stopped the import at {}% and took it back. Close other programs, "
                             "untick With Unity's materials in Import Settings, or, for a scene, import its prefabs one at a time.").format(at * 100 // max(of, 1)))


def not_brought(left: dict) -> str:
    """What a scene holds that isn't brought in, in words: "lights (3), cameras (1)"."""
    names = {"light": say("lights"), "camera": say("cameras"), "terrain": say("terrains"), "reflection probe": say("reflection probes"), "light probe group": say("light probe groups"), "sound": say("sounds"),
             "sprite": say("sprites"), "line": say("lines"), "trail": say("trails"), "3D text": say("3D texts"), "UI canvas": say("UI canvases"),
             "video": say("videos"), "wind zone": say("wind zones")}
    return ", ".join(f"{names.get(what, what)} ({n:,})" for what, n in sorted(left.items(), key=lambda w: -w[1]))


def bring_scene(context, lib, product, item, held, within: bool = True, held_so: bool = True, how: preparing.Settings | None = None, only: str = ""):
    """Put a whole Unity scene together: every model, prefab and part of Unity's own in it, where the scene has them, with their materials and
    shape keys, in a collection of the scene's, and one in that for each of its top objects that comes to more than one. Each is put together as
    a prefab of its own would be, an avatar in it with its outfits; nothing goes on an avatar that's here already. What isn't a model (lights,
    cameras, terrain, scripts) isn't brought in, and is said. how: preparing.py's other settings, as for a prefab. only: one of the scene's
    objects, where What's in It lists it (prefabparts.place_of()): that and what's in it, where the scene has it, and none of the rest, whose
    models aren't brought in at all. A generator, as bring_models is: stopped partway, nothing of it stays."""
    how = how or preparing.Settings()
    folder = temporary()
    try:
        u = yield lambda tell, stop: unpacking.prefab(lib, product, item, held, folder, tell, stop, baked=how.baked and how.unity_looks, only=only)
        tools = importers("a.fbx")
        if not tools and u.prefab.models:
            raise Failed(say("This Blender can't open {} files.").format(".fbx"))
        if not u.rooms:
            raise Failed(say("There's nothing to see in {}: it's only settings, or Hoard couldn't find what it uses.").format(item.name))
        _object_mode(context)
        before, was, top = _held(), _all_held(), _own_collection(context, product)
        try:
            watch = memory.Watch()
            scene = bpy.data.collections.new((f"{Path(item.name).stem} - {u.picked.name}" if u.picked is not None else Path(item.name).stem)[:60])
            top.children.link(scene)
            kits, wrong, called, whose = yield from _models_of(context, u, tools, scene, within, watch, 0.65)
            for (guid, number), count in Counter(node.mesh for node in u.prefab.nodes if node.mesh).items():
                if count > 1 and guid in kits:
                    kits[guid].again.add(u.prefab.parts.get(guid, {}).get(number, ("", ""))[1])
            (maker, material, paint), shared, names, alike = _painters(u, how, loading.looked_at(context)), {}, {}, {}
            objects, rigs, unplaced, past, how_many, left, toggles, given_off, beyond, groups = [], [], [], set(), 0, 0, 0, 0, set(), {}
            light = lighting.Light(u.baked, u.package.meta, maker.image) if u.baked and u.baked.lit else None
            began = time.monotonic()
            with _Into(context, scene):
                for k, (part, dressed) in enumerate(u.rooms):
                    if time.monotonic() - began > STEP:
                        yield holding(lambda tell, stop: stop(), say("Putting it together"), spread(0.65, 0.92, k, len(u.rooms)))
                        began = time.monotonic()
                    if watch.short():
                        raise Short(k, len(u.rooms))
                    own = groups.get(id(part.top))   # (a collection for each of its top objects: its parts go in that)
                    if own is None:
                        own = groups[id(part.top)] = bpy.data.collections.new(
                            assembling.free_name(bpy.data.collections, part.top.name or "GameObject", tried=names.setdefault("collections", {})))
                        scene.children.link(own)
                    work = assembling.Assembler(context, part, dressed, kits, own, material, share=shared, names=names, paint=paint, alike=alike, light=light)
                    work.run()
                    given_off += work.given_off
                    beyond |= work.beyond
                    made = list(work.made.values())
                    unplaced += work.left_out
                    past |= work.past
                    if held_so and made:
                        done, failed = constraining.hold(context, work, part, {}, set(), work.rigs[0].ob if work.rigs else None, assembling.Matrix())
                        how_many, left = how_many + done, left + failed
                    if made and how.toggles:
                        toggles += switching.keep(work, dressed, work.rigs[0].ob if work.rigs else made[0], maker=maker if how.unity_looks else None)
                    for rig in work.rigs:
                        posing.remember(rig.ob, dressed.human, rig.nodes)
                    if not how.hide:
                        shown_all(work, dressed)
                    objects += made
                    rigs += [rig.ob for rig in work.rigs]
                for own in groups.values():
                    here = list(own.objects)
                    if len(here) == 1:   # (one object by itself needs no collection: it goes in the scene's, hidden or not as it was)
                        hidden = here[0].hide_get()
                        scene.objects.link(here[0])
                        own.objects.unlink(here[0])
                        here[0].hide_set(hidden)
                    if len(here) < 2:
                        bpy.data.collections.remove(own)
            assembling.clear(kits)
            if not objects:
                raise Failed(say("There's nothing to see in {}: it's only settings, or Hoard couldn't find what it uses.").format(item.name))
            pictures = sum(_size_of(i) for i in bpy.data.images if i.as_pointer() not in was["images"] and not i.packed_file)
            if watch.short(pictures):   # (they're kept in the file next, as large as they are)
                raise Short(len(u.rooms), len(u.rooms))
            missing = yield from _their_own(lib, product, held, u, called, whose, folder)
            if light:
                light.finish()
        except BaseException:
            _take_back(was)
            raise
        bpy.data.batch_remove([a for a in bpy.data.actions if a.as_pointer() not in was["actions"]])
        for ob in context.selected_objects:
            ob.select_set(False)
        for ob in (*objects, *rigs):
            ob.select_set(True)   # (what's hidden can't be)
        context.view_layer.objects.active = rigs[0] if rigs else objects[0]
        made = _new(before)
        _pack(made["images"])
        for things in made.values():
            for thing in things:
                mark(thing, product, item)
        mark(top, product, item)
        place(context, made["objects"], how)
        particles.fill(context, made["objects"])
        text = say("Imported {}: {} objects.").format(item.name, f"{len(objects) + len(rigs):,}")
        hidden = sum(1 for ob in objects if ob.hide_get())
        said = [say("Parts that are hidden, as they are in Unity: {}.").format(hidden) if hidden else "",
                say("With its constraints: {}.").format(how_many) if how_many else "",
                ((say("Shape keys kept at what Unity shows, that were set to more: {}.") if within else
                  say("Shape keys set to more than Unity shows: {}.")).format(len(past))) if past else "",
                say("Its toggles are in Hoard's tab, under Toggles.") if toggles else "",
                particles_said(made["objects"], given_off, beyond), baked_said(light), (yield from loading.settle(context, made["objects"], made["materials"])),
                say("Not brought in: {}.").format(not_brought(u.prefab.left)) if u.prefab.left else ""]
        text = " ".join(filter(None, [text, *said]))
        if u.missing:
            wrong.append(say("Files it uses that Hoard couldn't find: {}.").format(sum(u.missing.values())))
        if u.baked and u.baked.missing:
            wrong.append(say("Hoard couldn't find or read its baked lighting."))
        if u.prefab.odd:
            wrong.append(say("Couldn't be read: {}.").format(", ".join(dict.fromkeys(name for name, _ in u.prefab.odd))))
        if unplaced:
            names = list(dict.fromkeys(unplaced))
            wrong.append(say("Parts that couldn't be put in: {}.").format(", ".join(names[:8]) + (" " + say("and {} more").format(len(names) - 8) if len(names) > 8 else "")))
        if left:
            wrong.append(say("Constraints that couldn't be set: {}.").format(left))
        if maker.lost or missing:
            wrong.append(say("{} of its textures couldn't be found.").format(len(maker.lost) + missing))
        return (" ".join([text, *wrong[:4]]), "WARNING") if wrong else text
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def particles_said(objects, given_off: int, beyond: set) -> str:
    """What the import says of its particle systems: how many, where to switch them, those that only come from another's particles, and what they do
    in Unity that Blender's don't."""
    count = sum(1 for ob in objects if particles.MARK in ob)
    said = [say("Its particle systems are in Hoard's tab, under Particles: {}.").format(count) if count else "",
            say("Particle systems left out, as other particles give them off: {}.").format(given_off) if given_off else "",
            say("What they do in Unity that Blender's particles don't: {}.").format(", ".join(sorted(beyond))) if beyond else ""]
    return " ".join(filter(None, said))


def baked_said(light) -> str:
    """What the import says of a scene's baked lighting: how many parts have it, where to turn it off, and those lit evenly."""
    if not light or not light.parts:
        return ""
    said = say("Parts lit by its baked lighting: {}. It's in Hoard's tab, under Baked Lighting.").format(f"{light.parts:,}")
    return said + (" " + say("Of those, lit evenly, as only Unity has the UV map for their lightmap: {}.").format(f"{light.even:,}") if light.even else "")


def shape_keys_said(work, dressed, prefab) -> str:
    """What the import says of the shape keys a prefab sets that it kept, though something else would set them otherwise, or that it
    couldn't put on: how many, and the first few, "Body: Smile". Each of them is in the System Console too, with why."""
    def few(names: list[str]) -> str:
        """How many, and the first of them."""
        names = list(dict.fromkeys(names))
        return f"{len(names)} (" + ", ".join(names[:FEW]) + (", …" if len(names) > FEW else "") + ")"
    said, text = [], ""
    for node, name, own, animated in dressed.kept:
        said.append(f"{node.name}: {name} kept at {own:g}, where its animator begins it at {animated:g}")
    for ob, name in work.unlinked:
        said.append(f"{ob.name}: {name} kept as its prefab sets it, rather than following the body's")
    for node, n in work.unmatched:
        said.append(f"{node}: the prefab sets shape key {n}, and its mesh has no shape key {n}")
    for what, field in prefab.unfound:
        said.append(f"{what}: the prefab sets {field} on a part Hoard couldn't find")
    for line in said:
        print("Hoard for Blender:", line)
    if dressed.kept:
        text += " " + say("Shape keys kept as the prefab sets them, though its animator begins them otherwise: {}.").format(
            few([f"{node.name}: {name}" for node, name, _, _ in dressed.kept]))
    if work.unlinked:
        text += " " + say("Shape keys an outfit keeps as its prefab sets them, rather than following the body's: {}.").format(
            few([f"{ob.name}: {name}" for ob, name in work.unlinked]))
    if work.unmatched:
        text += " " + say("Shape keys the prefab sets that its mesh hasn't got: {}.").format(few([f"{node}: {n}" for node, n in work.unmatched]))
    if prefab.unfound:
        text += " " + say("Shape keys the prefab sets on parts Hoard couldn't find: {}.").format(few([what for what, _ in prefab.unfound]))
    return text


# ----------------------------------------------------------------------------- the operators

def holding(work, said: str, of: tuple):
    """Slow work in the middle of an import, with some of it in the file already: nothing else can be done in Blender
    until it's over (undoing it half way, say, would take away what's being worked on). said: what's being done, in words; of: how
    much of the whole import is done as it begins and as it ends, 0 to 1 (progressing.py)."""
    work.holding, work.said, work.of = True, said, of
    return work


def reading(work):
    """Slow work that's nearly all of an import: once it's read, it's in."""
    work.of = (0.0, 0.95)
    return work


def spread(start: float, end: float, n: int, many: int) -> tuple[float, float]:
    """How much of an import is done as the nth of many things begins and ends, when they're all of what's between start and end."""
    return start + (end - start) * n / many, start + (end - start) * (n + 1) / many


class _Job:
    """One piece of slow work beside Blender. Its thread only touches this: Blender throws the operator away when another
    file is opened."""

    def __init__(self, todo):
        self.todo, self.holding, self.said, self.of = todo, getattr(todo, "holding", False), getattr(todo, "said", None), getattr(todo, "of", (0.0, 0.4))
        self.got = None        # (its answer, what went wrong), once it's done
        self.part, self.stopped = 0.0, False
        threading.Thread(target=self.run, name="hoard-import", daemon=True).start()

    def stop(self):
        """Has Esc been pressed, or the operator gone?"""
        if self.stopped or session.state.ended:
            raise contents.Stopped

    def tell(self, part):
        """How far it's got."""
        self.part = part

    @property
    def done(self) -> float:
        """How much of the whole import is done, 0 to 1."""
        return self.of[0] + (self.of[1] - self.of[0]) * min(max(self.part, 0.0), 1.0)

    def run(self):
        """The thread: the work, or what stopped it."""
        try:
            self.got = (self.todo(self.tell, self.stop), None)
        except BaseException as e:
            self.got = (None, e)


class Slow:
    """An operator whose work is a generator: what it yields is done beside Blender, with how far it's got in a bar
    (progressing.py) and Esc to stop it, and the rest in Blender itself. One at a time: each has to tell what it added from what was
    there. An import that has settings shows them first (preparing.py)."""
    asked: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, default=False)   # its settings have been shown: it starts now

    def begin(self, context):
        """The generator that does the work."""
        raise NotImplementedError

    def execute(self, context):
        """All of it now, one thing after another (from a script, or Blender with no window)."""
        try:
            work = self.begin(context)
            answer = wrong = None
            while True:
                todo = work.throw(wrong) if wrong else work.send(answer)
                answer = wrong = None
                try:
                    answer = todo(lambda part: None, lambda: None)
                except Exception as e:
                    wrong = e
        except StopIteration as end:
            return self.over(context, end.value)
        except (Failed, contents.CantOpen) as e:
            self.report({"ERROR"}, say(str(e)))
            return {"CANCELLED"}

    def invoke(self, context, event):
        """Start it, and keep Blender usable while it reads."""
        if bpy.app.background:
            return self.execute(context)
        if session.state.importing:
            self.report({"INFO"}, say("Another import is under way. Wait for it, or press Esc to stop it."))
            return {"CANCELLED"}
        if preparing.wanted(self, event):
            return preparing.ask(self)
        s = session.state
        try:
            self.work, self.job = self.begin(context), None
            s.bar = progressing.Bar(s.coming_in)
            if self.step(context, None, None):
                self.away(True)
                return self.result
        except (Failed, contents.CantOpen) as e:
            self.away()
            self.report({"ERROR"}, say(str(e)))
            return {"CANCELLED"}
        except BaseException:
            self.away()
            raise
        self.timer = context.window_manager.event_timer_add(0.1, window=context.window)
        context.window_manager.modal_handler_add(self)
        session.state.importing = True
        return {"RUNNING_MODAL"}

    def step(self, context, answer, wrong) -> bool:
        """Give the generator its answer, or what went wrong, and go on until there's slow work to do beside Blender
        (False), or it's over (True: self.result)."""
        try:
            todo = self.work.throw(wrong) if wrong is not None else self.work.send(answer)
        except StopIteration as end:
            self.result = self.over(context, end.value)
            return True
        self.job = _Job(todo)
        self.tell()   # (it may be over before the next look at it)
        return False

    def tell(self) -> None:
        """How far it's got, on its bar."""
        bar = session.state.bar
        if bar is not None:
            bar.at(self.job.said, self.job.done, self.job.holding)

    @staticmethod
    def away(done: bool = False) -> None:
        """How far it's got needn't be shown any more. done: it's all in."""
        if session.state.bar is not None:
            session.state.bar.over(done)
            session.state.bar = None

    def modal(self, context, event):
        """While it reads: its bar, Esc, and going on when it's done."""
        if event.type == "ESC" or session.state.bar is not None and session.state.bar.stopped:
            self.job.stopped = True
        if event.type != "TIMER":
            return {"RUNNING_MODAL"} if event.type == "ESC" or self.job.holding else {"PASS_THROUGH"}
        if self.job.got is None:
            self.tell()
            return {"PASS_THROUGH"}
        answer, wrong = self.job.got
        if self.job.stopped and wrong is None:   # (Esc, just as it was done: or while Blender itself was reading a model)
            wrong = contents.Stopped()
        try:
            if not self.step(context, answer, wrong):
                return {"PASS_THROUGH"}
            self.tidy(context, self.result == {"FINISHED"})
            return self.result
        except contents.Stopped:
            self.report({"INFO"}, say("Stopped. Nothing was imported."))
        except (Failed, contents.CantOpen) as e:
            self.report({"ERROR"}, say(str(e)))
        except BaseException:
            self.tidy(context)   # (never leave the timer and the bar behind)
            raise
        self.tidy(context)
        return {"CANCELLED"}

    def cancel(self, context):
        """Another file was opened, or Blender is closing."""
        self.job.stopped, session.state.importing = True, False
        self.away()

    def tidy(self, context, done: bool = False) -> None:
        """Take the timer away, and what says how far it's got. done: it's all in."""
        session.state.importing = False
        context.window_manager.event_timer_remove(self.timer)
        self.away(done)

    def over(self, context, said):
        """It's done: say so. said: the words, or (the words, "WARNING")."""
        session.state.used_cache = (0.0, None, [])
        if session.state.bringing is not None:
            from . import picturing   # (which reads what mark noted, from here)
            picturing.after(session.state.bringing)
        text, how = said if isinstance(said, tuple) else (said, "INFO")
        self.report({how}, text)
        session.redraw()
        return {"FINISHED"}


def chosen(at: int | None = None):
    """The file at a place in the list, or a list of those that are ticked, with its product and all that's in its downloads.
    Fails when there isn't one, or the catalog can't be trusted."""
    s = session.state
    product = session.product()
    ticked = session.ticked() if at is None else []
    if product is None or s.contents is None or not (ticked if at is None else 0 <= at < len(s.files)):
        raise Failed(say("Choose a product and a file first."))
    if not s.lib.trusted and not isinstance(product, library.Project):   # (your projects aren't in the catalog)
        raise Failed(say("Something other than Hoard changed your catalog, so nothing is imported from it. Choose Sync in Hoard, then Reload."))
    s.bringing = product
    s.coming_in = s.files[at].name if at is not None else ticked[0].name if len(ticked) == 1 else say("{} models").format(len(ticked))
    return s.lib, product, ticked if at is None else s.files[at], s.contents


class HOARD_OT_stop(bpy.types.Operator):
    """Stop the import that's under way."""
    bl_idname = "hoard.stop"
    bl_label = "Stop"
    bl_description = "Stop this import, as Esc does. A model that's already in by itself stays"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        """Only while there's one."""
        return session.state.bar is not None

    def execute(self, context):
        """It hears of it at its next look (Slow.modal)."""
        session.state.bar.stopped = True
        return {"FINISHED"}


class HOARD_OT_load_materials(Slow, bpy.types.Operator):
    """Load the pictures of materials that were left plain, one material at a time."""
    bl_idname = "hoard.load_materials"
    bl_label = "Load Materials"
    bl_description = "Load the materials that were left plain, one at a time. Esc stops it: those it hasn't got to stay plain"
    bl_options = {"UNDO"}
    which: StringProperty(options={"HIDDEN", "SKIP_SAVE"})   # "CHOSEN": only those on the selected objects. "WAITING": those a 3D View is about to show

    @classmethod
    def description(cls, context, properties):
        """What pressing it does."""
        if properties.which == "CHOSEN":
            return say("Load the materials on the selected objects, and leave the others plain")
        return say("Load the materials that were left plain, one at a time. Esc stops it: those it hasn't got to stay plain")

    def begin(self, context):
        """Those."""
        if self.which == "WAITING":
            those = loading.waiting()
        elif self.which == "CHOSEN":
            those = list(dict.fromkeys(slot.material for ob in context.selected_objects for slot in ob.material_slots if loading.is_plain(slot.material)))
            if not those:
                raise Failed(say("Select an object with a material that was left plain first."))
        else:
            those = loading.plain(context)
        session.state.bringing, session.state.coming_in = None, say("materials")
        return loading.bring(those)


class HOARD_OT_import_model(Slow, bpy.types.Operator):
    """Import a model."""
    bl_idname = "hoard.import_model"
    bl_label = "Import"
    bl_description = "Import this model into a collection named after its product"
    bl_options = {"UNDO"}
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)

    def begin(self, context):
        """The model at this place in the list."""
        lib, product, item, held = chosen(self.at)
        how = preparing.now()
        return bring_models(context, lib, product, [item], held, how.textures, how.within, how)


class HOARD_OT_import_models(Slow, bpy.types.Operator):
    """Import every model that's ticked."""
    bl_idname = "hoard.import_models"
    bl_label = "Import Ticked"
    bl_description = "Import every model you've ticked, each into a collection of its own inside the product's"
    bl_options = {"UNDO"}

    def begin(self, context):
        """Those that are ticked, in the list's order."""
        lib, product, items, held = chosen()
        how = preparing.now()
        return bring_models(context, lib, product, items, held, how.textures, how.within, how)


class HOARD_OT_import_prefab(Slow, bpy.types.Operator):
    """Import a Unity prefab, as it's set up."""
    bl_idname = "hoard.import_prefab"
    bl_label = "Import"
    bl_description = "Put this prefab together as it is in Unity: its models, materials and shape keys, and its outfits on the avatar's own bones"
    bl_options = {"UNDO"}
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)

    def begin(self, context):
        """The prefab at this place in the list."""
        lib, product, item, held = chosen(self.at)
        how = preparing.now()
        return bring_prefab(context, lib, product, item, held, how.on_avatar, how.merge, how.within, how.held_so, how)


class HOARD_OT_import_scene(Slow, bpy.types.Operator):
    """Import a whole Unity scene, or one of the objects in it."""
    bl_idname = "hoard.import_scene"
    bl_label = "Import"
    bl_description = "Put this scene together as it is in Unity: its models and prefabs where it has them, with their materials and shape keys"
    bl_options = {"UNDO"}
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)
    part: StringProperty(options={"HIDDEN", "SKIP_SAVE"})   # (one of its objects, where What's in It lists it: only that, and what's in it)

    @classmethod
    def description(cls, context, properties):
        """What pressing it does."""
        if properties.part:
            return say("Import only this and what's in it, as it is in the scene, without the rest of the scene")
        return say(cls.bl_description)

    def begin(self, context):
        """The scene at this place in the list."""
        lib, product, item, held = chosen(self.at)
        how = preparing.now()
        return bring_scene(context, lib, product, item, held, how.within, how.held_so, how, only=self.part)


class HOARD_OT_import_material(Slow, bpy.types.Operator):
    """Make a Blender material of a Unity one."""
    bl_idname = "hoard.import_material"
    bl_label = "Import"
    bl_description = "Make a Blender material that looks like this Unity one, with its textures, and put it on the selected object"
    bl_options = {"UNDO"}
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)
    onto: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    slot: IntProperty(options={"HIDDEN", "SKIP_SAVE"})

    def begin(self, context):
        """The material at this place in the list."""
        return bring_material(context, *chosen(self.at), self.onto, self.slot, preparing.now())


class HOARD_OT_import_picture(Slow, bpy.types.Operator):
    """Add a picture, or a material that shows it."""
    bl_idname = "hoard.import_picture"
    bl_label = "Add"
    bl_description = "Add this picture to the file"
    bl_options = {"UNDO"}
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)
    material: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, default=False)

    @classmethod
    def description(cls, context, properties):
        """What each of its two buttons does."""
        return say("Make a material that shows this picture, and put it on the selected object") if properties.material \
            else say("Add this picture to the file")

    def begin(self, context):
        """The picture at this place in the list."""
        lib, product, item, _held = chosen(self.at)
        return bring_picture(context, lib, product, item, self.material)


class HoardName(bpy.types.PropertyGroup):
    """Something in a .blend file that can be brought in, and whether it's ticked."""
    ticked: BoolProperty(default=True)


class HOARD_OT_import_blend(Slow, bpy.types.Operator):
    """Look in a .blend file, then ask what to bring in from it."""
    bl_idname = "hoard.import_blend"
    bl_label = "Import from a .blend file"
    bl_description = "Choose what to bring in from this .blend file"
    bl_options = {"UNDO"}
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)
    link: BoolProperty(name="Link instead", default=False, options={"SKIP_SAVE"},
                       description="Use it from your library without copying it into this file. It can't be edited here, "
                                   "and it's lost if Hoard moves or replaces the download")
    every: BoolProperty(options={"HIDDEN", "SKIP_SAVE"}, default=False)   # from a script: all of it, without asking

    def begin(self, context):
        """Find the file, then ask what to bring in (when there's a window to ask in)."""
        lib, product, item, held = chosen(self.at)
        return self.all_of_it(context, lib, product, item, held)

    def all_of_it(self, context, lib, product, item, held):
        """From taking it out of its archive to bringing it in, everything in it. A generator."""
        folder = temporary()
        try:
            where = yield reading(lambda tell, stop: contents.take_out(lib, product, [item], folder, tell, stop))
            holds = blend_holds(where[item])
            names = whole(holds)
            if not names:
                raise Failed(say("There's nothing in {} to bring in.").format(item.name))
            if self.every or bpy.app.background:
                return (yield from bring_blend(context, lib, product, item, held, where[item], names,
                                               self.link and not item.inside, folder))
            keep_for_asking(lib, product, item, held, where[item], holds, folder)
            folder = None   # (HOARD_OT_choose's to tidy now)
            bpy.ops.hoard.choose("INVOKE_DEFAULT")
            return ""
        finally:
            if folder:
                shutil.rmtree(folder, ignore_errors=True)

    def over(self, context, text):
        """Said by HOARD_OT_choose when it asks."""
        return super().over(context, text) if text else {"FINISHED"}


asking: dict = {}   # the .blend file being asked about, between the two operators


def whole(holds: dict) -> list[str]:
    """Everything blend_holds found, as Blender's own Append names it."""
    return [f"Collection/{n}" for n in holds["collections"]] + [f"Object/{n}" for n in holds["objects"]]


def keep_for_asking(lib, product, item, held, path, holds, folder) -> None:
    """Hold on to a .blend file that's been taken out, while you choose what to bring in from it."""
    if asking.get("folder"):
        shutil.rmtree(asking["folder"], ignore_errors=True)
    asking.clear()
    asking.update(lib=lib, product=product, item=item, held=held, path=path, holds=holds, folder=folder)


class HOARD_OT_choose(Slow, bpy.types.Operator):
    """The dialog that asks what to bring in from a .blend file."""
    bl_idname = "hoard.choose"
    bl_label = "Import from a .blend file"
    bl_description = "Choose what to bring in from this .blend file"
    bl_options = {"UNDO", "INTERNAL"}
    link: BoolProperty(name="Link instead", default=False, options={"SKIP_SAVE"},
                       description="Use it from your library without copying it into this file. It can't be edited here, "
                                   "and it's lost if Hoard moves or replaces the download")
    names: CollectionProperty(type=HoardName, options={"HIDDEN", "SKIP_SAVE"})
    MOST = 40   # names shown to tick; a file with more is brought in whole, or its objects chosen in Blender's own Append

    def invoke(self, context, event):
        """Ask."""
        if not asking:
            return {"CANCELLED"}
        self.names.clear()
        for name in whole(asking["holds"]):
            self.names.add().name = name
        words = {"confirm_text": "Import"} if bpy.app.version >= (4, 1, 0) else {}
        return context.window_manager.invoke_props_dialog(self, width=420, **words)

    def draw(self, context):
        """What's in it, to tick."""
        layout, item, holds = self.layout, asking["item"], asking["holds"]
        layout.label(text=item.name, icon="FILE_BLEND", translate=False)
        box = layout.box().column(align=True)
        for n in list(self.names)[:self.MOST]:
            kind, _, name = n.name.partition("/")
            box.prop(n, "ticked", text=name, translate=False, icon="OUTLINER_COLLECTION" if kind == "Collection" else "OBJECT_DATA")
        if len(self.names) > self.MOST:
            box.label(text=say("and {} more, all brought in").format(len(self.names) - self.MOST))
        if not item.inside:
            layout.prop(self, "link")
        if holds["scripts"]:
            layout.label(text=say("Scripts or notes in it: {}. They won't be run.").format(holds["scripts"]), icon="INFO")

    def execute(self, context):
        """What's ticked."""
        self.chosen_names = [n.name for n in self.names if n.ticked]
        if not self.chosen_names:
            self.forget()
            self.report({"INFO"}, say("Nothing was ticked, so nothing was imported."))
            return {"CANCELLED"}
        try:
            return super().execute(context)
        finally:
            self.forget()

    def begin(self, context):
        """Bring in what was ticked."""
        a = asking
        session.state.coming_in = a["item"].name
        return bring_blend(context, a["lib"], a["product"], a["item"], a["held"], a["path"], self.chosen_names,
                           self.link and not a["item"].inside, a["folder"])

    def cancel(self, context):
        """The dialog was closed."""
        self.forget()

    def forget(self) -> None:
        """Tidy up what was taken out to ask about."""
        if asking.get("folder"):
            shutil.rmtree(asking["folder"], ignore_errors=True)
        asking.clear()


classes = (HoardName, HOARD_OT_stop, HOARD_OT_load_materials, HOARD_OT_import_model, HOARD_OT_import_models, HOARD_OT_import_prefab, HOARD_OT_import_scene, HOARD_OT_import_material, HOARD_OT_import_picture,
           HOARD_OT_import_blend, HOARD_OT_choose)
