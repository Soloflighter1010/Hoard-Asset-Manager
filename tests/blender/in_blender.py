"""Run in Blender (tests/test_blender.py), with the add-on installed and HOARD_DATA_DIR naming the sample library's data:
everything the add-on does to a file, checked in the file. Prints what failed, and ends with 1 when anything did."""
import base64
import dataclasses
import importlib
import json
import math
import os
import shutil
import sys
import tempfile
import traceback
import zlib
from math import degrees, pi, radians
from pathlib import Path
from types import SimpleNamespace

import addon_utils
import bpy
import bpy.utils.previews
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

NAME = next(a.module for a in bpy.context.preferences.addons if a.module.endswith("hoard_for_blender"))
session, importing, contents, panel, words, seeing, picturing, sending, keeping, switching, assembling, sketching, preparing, tinting = (
    importlib.import_module(f"{NAME}.{m}") for m in ("session", "importing", "contents", "panel", "words", "seeing", "picturing", "sending", "keeping", "switching", "assembling",
                                                     "sketching", "preparing", "tinting"))
failed = []


def test(fn):
    """Run it in a new file, noting what went wrong."""
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
    session.load()
    try:
        fn()
        print("ok  ", fn.__name__)
    except Exception:
        failed.append(fn.__name__)
        print("FAIL", fn.__name__)
        traceback.print_exc(file=sys.stdout)


def same(a, b, what=""):
    """a is b, or say what they are."""
    assert a == b, f"{what}: {a!r} isn't {b!r}"


def choose(name, kind=None):
    """Choose a product as a click on its row does, and show one kind of its files."""
    ask = bpy.context.window_manager.hoard
    ask.search = ""
    ask.row = [p.name for p in session.state.shown].index(name)
    same(session.product().name, name)
    if kind:
        ask.kind = kind
    return ask


def found(product, kind, path):
    """Where one of a product's files is in the list, with its folder open."""
    choose(product, kind)
    item = next(i for k in dict.fromkeys((kind, "AVATAR" if kind == "PREFAB" else kind)) for i in session.state.contents.of(k) if (i.source, *i.inside)[-1] == path)
    choose(product, item.kind)   # (an avatar is a prefab, in a list of its own)
    if session.state.tree:
        session.open_folder(item.folder)
    return session.state.files.index(item)


def bring(product, kind, path, **how):
    """Import one of a product's files; returns the objects it added."""
    at = found(product, kind, path)
    before = set(bpy.data.objects)
    op = {"PREFAB": bpy.ops.hoard.import_prefab, "SCENE": bpy.ops.hoard.import_scene, "MATERIAL": bpy.ops.hoard.import_material, "MODEL": bpy.ops.hoard.import_model, "BLEND": bpy.ops.hoard.import_blend, "IMAGE": bpy.ops.hoard.import_picture}[kind]
    same(op(at=at, **how), {"FINISHED"}, path)
    return [o for o in bpy.data.objects if o not in before]


def refused(op, **how):
    """What it says when it won't."""
    try:
        op(**how)
    except RuntimeError as e:
        return str(e)
    raise AssertionError("it wasn't refused")


def picture_on(material, socket="Base Color"):
    """The picture that ends up on a material's surface: (its image, the nodes on the way)."""
    shader = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    node, way = shader.inputs[socket], []
    while node.is_linked:
        at = node.links[0].from_node
        way.append(at.type)
        if at.type == "TEX_IMAGE":
            return at.image, way
        node = next(i for i in at.inputs if i.is_linked)
    return None, way


def look_of(image):
    """A picture's first pixel, to one decimal place: which of the sample's pictures it is."""
    return [round(v, 1) for v in image.pixels[:3]]


def the_library():
    ask = bpy.context.window_manager.hoard
    names = [p.name for p in session.state.shown]
    same(session.state.lib.seal, "sealed")
    assert "Painting Guide" not in names and "Rusk Avatar" in names, names
    ask.only_blender = False
    assert "Painting Guide" in [p.name for p in session.state.shown]
    ask.search = "kitsu clothing"
    same([p.name for p in session.state.shown], ["\u30ad\u30c4\u30cd\u306e\u30d1\u30fc\u30ab\u30fc"])
    same(len(ask.rows), 1)
    ask.search, ask.store = "", "Gumroad"
    same([p.name for p in session.state.shown], ["Felt Hat"])
    ask.store, ask.in_set = "ALL", "s:Winter"
    same(len(session.state.shown), 2)
    ask.in_set, ask.only_blender = "ALL", True


def choosing_a_product():
    ask = choose("Felt Hat")
    same(ask.kind, "MODEL")
    same(len(ask.files), 10 if bpy.app.version < (5, 0, 0) else 9)
    ask.kind = "IMAGE"
    same(len(ask.files), 3)
    choose("Locked Box")
    same(len(ask.files), 0)
    assert "password" in session.state.contents.unread[0][1]
    choose("Broken Pack")
    assert "damaged" in session.state.contents.unread[0][1]


def a_unity_avatar_with_its_textures():
    made = bring("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")
    same([o.type for o in made], ["MESH"])
    ob = made[0]
    same([c.name for c in ob.users_collection], ["Rusk Avatar"], "its collection")
    body, hair = (ob.data.materials[n] for n in ("Body", "\u9aea Hair"))
    image, way = picture_on(body)
    same(look_of(image), [0.9, 0.7, 0.6], "the body's picture")
    assert "MIX" in way, f"its colour is mixed in: {way}"
    mapping = next(n for n in body.node_tree.nodes if n.type == "MAPPING")
    same(tuple(mapping.inputs["Scale"].default_value)[:2], (2.0, 1.0))
    normal, way = picture_on(body, "Normal")
    same(way, ["NORMAL_MAP", "TEX_IMAGE"])
    same(normal.colorspace_settings.name, "Non-Color")
    image, _way = picture_on(ob.data.materials["Body.001"])
    same(look_of(image), [0.3, 0.1, 0.1], "its own Body.001 isn't Body")
    image, _way = picture_on(hair)
    same(look_of(image), [0.3, 0.1, 0.1], "the hair's picture, by its material's name")
    same(picture_on(hair, "Alpha")[1], ["TEX_IMAGE"], "it's see-through")
    same(picture_on(body, "Alpha")[1], [], "the body isn't")
    for i in bpy.data.images:
        assert i.packed_file or i.source != "FILE", f"{i.name} is kept in the file"
        assert "hoard-" not in i.filepath, i.filepath
    assert "Setup.cs" not in str([t.name for t in bpy.data.texts])


def saved_and_opened_again():
    bring("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")
    bring("Rusk Avatar", "IMAGE", "Assets/Kitsu/Rusk/Textures/hair.png")
    path = os.path.join(tempfile.mkdtemp(), "mine.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    raw = Path(path).read_bytes()
    for words_ in ("Felt Hat", "Locked Box", "Painting Guide", "Winter", "My hat"):
        assert words_.encode() not in raw, f"the rest of your library isn't in the file: {words_}"
    bpy.ops.wm.read_homefile(use_empty=True)
    bring("Felt Hat", "IMAGE", "textures/felt.png", material=True)
    bring("My hat", "MODEL", "mine.glb")
    beside = os.path.join(os.path.dirname(path), "other.blend")
    bpy.ops.wm.save_as_mainfile(filepath=beside, compress=False)
    for data in (raw, Path(beside).read_bytes()):
        for folder in (session.state.lib.root.name, "my models", os.path.basename(os.path.normpath(bpy.app.tempdir))):   # (your library, and Blender's own files)
            for mark in ("/", "\\"):
                assert (mark + folder).encode() not in data, f"no folder of your computer is in the file: {folder} {data[data.find((mark + folder).encode()) - 80:][:260]}"
    bpy.ops.wm.open_mainfile(filepath=path)
    image, _way = picture_on(bpy.data.materials["Body"])
    same(look_of(image), [0.9, 0.7, 0.6], "after opening it again")
    session.state.used_cache = (0.0, None, [])
    same([(u["name"], u["creator"], u["objects"]) for u in importing.used_here()], [("Rusk Avatar", "Kitsu Studio", 1)])


def twice_goes_in_the_same_collection():
    a = bring("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")[0]
    b = bring("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")[0]
    same(a.users_collection[0], b.users_collection[0])
    same([m.name for m in a.data.materials], ["Body", "\u9aea Hair", "Body.001"], "the first one's keep their names")
    for ob in (a, b):
        same([look_of(picture_on(m)[0]) for m in ob.data.materials], [[0.9, 0.7, 0.6], [0.3, 0.1, 0.1], [0.3, 0.1, 0.1]], "each its own")
    assert bpy.context.view_layer.active_layer_collection.collection != a.users_collection[0], "what was active is again"


def ticking(*names):
    """Tick these models of the winter outfits, as the boxes beside them do; the panel's own rows."""
    ask = choose("Winter Outfits", "MODEL")
    for row, f in zip(ask.files, session.state.files):
        row.ticked = f.name.rpartition(".")[0] in names
    same({f.name.rpartition(".")[0] for f in session.state.ticked}, set(names), "what's ticked")
    return ask


def several_models_at_once():
    """Each in a collection of its own, inside the product's; the package read once, and what they share loaded once."""
    ask = ticking("Coat", "Boots", "Hood", "Scarf")
    same([r.ticked for r in ask.files], [True, False, True, False, True, True], "Boots, Broken, Coat, extra, Hood, Scarf")
    same([list(r.keys()) for r in ask.files], [[]] * 6, "nothing of it is kept in your file")
    real, read = contents.take_out, []
    contents.take_out = lambda lib, product, items, *more: read.append(len(items)) or real(lib, product, items, *more)
    try:
        same(bpy.ops.hoard.import_models(), {"FINISHED"})
    finally:
        contents.take_out = real
    same(read, [4, 2], "the models, then every picture they turned out to need")
    top = bpy.data.collections["Winter Outfits"]
    same([c.name for c in top.children], ["Boots", "Coat", "Hood", "Scarf"])
    same([[o.type for o in c.objects] for c in top.children], [["MESH"]] * 4)
    same(len(top.objects), 0)
    coat, boots, hood, scarf = (next(iter(c.objects)) for c in top.children)
    pictures = [picture_on(ob.data.materials[0])[0] for ob in (coat, boots, hood, scarf)]
    same([look_of(i) for i in pictures], [[0.9, 0.7, 0.6]] * 2 + [[0.1, 0.2, 0.8]] * 2)
    assert pictures[0] == pictures[1] and pictures[2] == pictures[3], "loaded once for both"
    same(sorted(i.name for i in bpy.data.images if i.source == "FILE"), ["body.png", "cloth.png"])
    assert all(i.packed_file for i in pictures)
    same(importing.marked(hood)["file"], "Winter.unitypackage > Assets/Kitsu/Winter/Hood.fbx")
    same(session.state.ticked, set(), "and none is ticked any more")
    session.state.used_cache = (0.0, None, [])
    same([(u["name"], u["objects"]) for u in importing.used_here()], [("Winter Outfits", 4)])
    more = bring("Winter Outfits", "MODEL", "Assets/Kitsu/Winter/Coat.fbx")
    same([c.name for c in more[0].users_collection], ["Winter Outfits"], "one on its own goes in the product's")


def ticks_go_with_their_product():
    ask = ticking("Coat")
    ask.kind = "IMAGE"
    ask.kind = "MODEL"
    same(len(session.state.ticked), 1, "looking at its images keeps them")
    same(bpy.ops.hoard.tick(on=True), {"FINISHED"})
    same(len(session.state.ticked), 6)
    same(bpy.ops.hoard.tick(on=False), {"FINISHED"})
    same(len(session.state.ticked), 0)
    assert "Choose a product" in refused(bpy.ops.hoard.import_models), "with none ticked"
    ticking("Coat")
    choose("Rusk Avatar", "MODEL")
    same(len(session.state.ticked), 0)
    ticking("Coat")
    session.state.lib.seal = "changed"
    assert "Something other than Hoard" in refused(bpy.ops.hoard.import_models)


def models_in(*names, stop_at=None):
    """What importing these says, and what's in then. stop_at: Esc, just before that one."""
    ticking(*names)
    lib, product, items, held = importing.chosen()
    work, at, answer = importing.bring_models(bpy.context, lib, product, items, held, True), 0, None
    try:
        while True:
            todo = work.send(answer)
            at += bool(getattr(todo, "said", None))
            answer = work.throw(contents.Stopped()) if stop_at and at == stop_at else None
            answer = (answer or todo)(lambda part: None, lambda: None)
            stop_at = None if stop_at and at == stop_at else stop_at
    except StopIteration as end:
        top = bpy.data.collections.get("Winter Outfits")
        return end.value, [c.name for c in top.children] if top else None


def one_that_wont_open_doesnt_stop_the_rest():
    said, inside = models_in("Broken", "Coat", "Hood")   # (it's the first)
    same(inside, ["Coat", "Hood"])
    same(said[1], "WARNING")
    assert said[0].startswith("Imported 2 of 3 models. Blender couldn't import Broken.fbx."), said
    same([f.name for f in session.state.ticked], ["Broken.fbx"], "it's still ticked")
    bpy.ops.wm.read_homefile(use_empty=True)
    try:
        models_in("Broken")
        raise AssertionError("it wasn't refused")
    except importing.Failed as e:
        assert "Broken.fbx" in str(e)
    same(len(bpy.data.collections), 0, "nothing is left behind")


def one_that_wont_come_out_doesnt_stop_the_rest():
    real = contents.take_out

    def take_out(lib, product, items, *more):
        """As when one of a .zip's files is damaged."""
        if any(i.name == "Coat.fbx" for i in items):
            raise contents.CantOpen("It couldn't be read. It may be damaged.")
        return real(lib, product, items, *more)
    contents.take_out = take_out
    try:
        said, inside = models_in("Boots", "Coat", "Hood")
        same((said, inside), (("Imported 2 of 3 models. Coat.fbx: It couldn't be read. It may be damaged.", "WARNING"), ["Boots", "Hood"]))
        same(look_of(picture_on(bpy.data.collections["Hood"].objects[0].data.materials[0])[0]), [0.1, 0.2, 0.8], "with its picture")
        bpy.ops.wm.read_homefile(use_empty=True)
        choose("Winter Outfits", "MODEL")
        assert "may be damaged" in refused(bpy.ops.hoard.import_model, at=[f.name for f in session.state.files].index("Coat.fbx"))
        same(len(bpy.data.collections), 0, "nothing is left behind")
    finally:
        contents.take_out = real


def the_next_goes_in_the_products_own():
    models_in("Boots", "Coat")
    bpy.data.collections.remove(bpy.data.collections["Winter Outfits"])   # (as the Outliner does, leaving what was in it)
    for name in ("Boots", "Coat"):
        bpy.context.scene.collection.children.link(bpy.data.collections[name])
    hood = bring("Winter Outfits", "MODEL", "Assets/Kitsu/Winter/Hood.fbx")[0]
    same([c.name for c in hood.users_collection], ["Winter Outfits"], "not in the boots'")


def esc_between_two():
    said, inside = models_in("Boots", "Coat", "Hood", stop_at=3)
    same((said, inside), ("Stopped after 2 of 3 models.", ["Boots", "Coat"]))
    same(look_of(picture_on(bpy.data.collections["Coat"].objects[0].data.materials[0])[0]), [0.9, 0.7, 0.6], "with their textures")
    same([f.name for f in session.state.ticked], ["Hood.fbx"], "the one that isn't in is still ticked")
    bpy.ops.wm.read_homefile(use_empty=True)
    said, inside = models_in("Coat", "Hood", stop_at=3)
    same((said, inside), ("Imported 2 models.", ["Coat", "Hood"]), "Esc as the last was read")
    same(look_of(picture_on(bpy.data.collections["Hood"].objects[0].data.materials[0])[0]), [0.1, 0.2, 0.8], "it still has its picture")
    bpy.ops.wm.read_homefile(use_empty=True)
    try:
        models_in("Boots", "Coat", stop_at=1)
        raise AssertionError("it wasn't stopped")
    except contents.Stopped:
        same(len(bpy.data.collections), 0, "nothing is left behind")


def without_textures():
    preparing.held().textures = False
    ob = bring("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")[0]
    preparing.held().textures = True
    same(picture_on(ob.data.materials[0]), (None, []))


def a_zip_with_its_textures_beside_it():
    ob = bring("\u30ad\u30c4\u30cd\u306e\u30d1\u30fc\u30ab\u30fc", "MODEL", "Hoodie/FBX/hoodie.fbx")[0]
    image, _way = picture_on(ob.data.materials[0])
    assert image and image.packed_file, "found by its name, and kept"
    same(look_of(image), [0.1, 0.2, 0.8], "the one in Textures, not the one in Old")


def a_package_in_a_zip():
    ob = bring("\u30ad\u30c4\u30cd\u306e\u30d1\u30fc\u30ab\u30fc", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")[0]
    same(look_of(picture_on(ob.data.materials[0])[0]), [0.9, 0.7, 0.6])


def every_kind_of_model():
    for ending in ("glb", "gltf", "obj", "stl", "ply", "usdc", "abc", "vrm", *(["dae"] if bpy.app.version < (5, 0, 0) else [])):
        made = [o for o in bring("Felt Hat", "MODEL", f"Hat/hat.{ending}") if o.type == "MESH"]
        same(len(made), 1, ending)
        same([c.name for c in made[0].users_collection], ["Felt Hat"], ending)
        if ending in ("glb", "gltf", "obj", "vrm"):
            same(look_of(picture_on(made[0].data.materials[0])[0]), [0.2, 0.6, 0.3], ending)
        assert importing.marked(made[0])["file"] == f"Hat.zip > Hat/hat.{ending}"
    same(len([o for o in bring("My hat", "MODEL", "mine.glb") if o.type == "MESH"]), 1)


def a_blend_file():
    made = bring("Felt Hat", "BLEND", "Hat/hat.blend", every=True)
    same(sorted(o.name for o in made), ["Buckle", "Hat", "Pin"], "one that's in no collection too")
    top = bpy.data.collections["Felt Hat"]
    same(sorted(c.name for c in top.children), ["Hats", "Spare parts"])
    image, _way = picture_on(bpy.data.objects["Hat"].data.materials[0])
    assert image.packed_file, "its picture is found in the .zip"
    same(look_of(image), [0.2, 0.6, 0.3])
    assert "hoard_ran" not in bpy.app.driver_namespace, "its script never ran"
    assert not bpy.context.preferences.filepaths.use_scripts_auto_execute


def a_blend_file_asks():
    choose("Felt Hat", "BLEND")
    product, item = session.product(), session.state.files[0]
    path = session.state.lib.path(product, item.source)
    same(item.inside, ())
    holds = importing.blend_holds(path)
    same((sorted(holds["collections"]), holds["objects"], holds["scripts"]), (["Hats", "Spare parts"], ["Pin"], 1), "the empty one isn't offered")
    same((len(bpy.data.objects), len(bpy.data.libraries)), (0, 0), "nothing is brought in to look")

    def link(name):
        """Link one thing from it."""
        work = importing.bring_blend(bpy.context, session.state.lib, product, item, session.state.contents, path, [name], True, Path(tempfile.mkdtemp()))
        try:
            while True:
                next(work)
        except StopIteration as end:
            assert "hat.blend" in end.value
    link("Object/Pin")
    assert bpy.data.objects["Pin"].library
    session.state.used_cache = (0.0, None, [])
    same([u["name"] for u in importing.used_here()], ["Felt Hat"], "what's linked is credited too")
    bpy.ops.wm.read_homefile(use_empty=True)
    link("Collection/Hats")
    linked = [c for c in bpy.data.collections if c.library]
    same([c.name for c in linked], ["Hats"], "linked, and only what was ticked")
    same([u["name"] for u in importing.used_here()], ["Felt Hat"])


def pictures():
    bring("Rusk Avatar", "IMAGE", "Assets/Kitsu/Rusk/Textures/body.png")
    image = bpy.data.images["body.png"]
    assert image.packed_file and image.use_fake_user
    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.active_object
    bring("Felt Hat", "IMAGE", "textures/felt.png", material=True)
    same(ob.data.materials[0].name, "felt")
    same(look_of(picture_on(ob.data.materials[0])[0]), [0.2, 0.6, 0.3])
    assert picture_on(ob.data.materials[0])[0].packed_file, "one that's a file of your library is kept in this one too"


def from_edit_mode():
    bpy.ops.mesh.primitive_cube_add()
    bpy.ops.object.mode_set(mode="EDIT")
    same(len(bring("My hat", "MODEL", "mine.glb")) > 0, True)


def what_wont_open():
    choose("Broken Pack", "MODEL")
    collections = len(bpy.data.collections)
    said = refused(bpy.ops.hoard.import_model, at=0)
    assert "bad.fbx" in said, said
    same(len(bpy.data.collections), collections, "nothing is left behind")
    assert "Choose a product" in refused(bpy.ops.hoard.import_model, at=99)


def a_catalog_something_else_changed():
    choose("My hat", "MODEL")
    session.state.lib.seal = "changed"
    assert "Something other than Hoard" in refused(bpy.ops.hoard.import_model, at=0)
    ask = bpy.context.window_manager.hoard   # (your Unity projects aren't in it)
    try:
        ask.where = "PROJECTS"
        assert bring("My Avatar", "MODEL", "Assets/Kitsu/Models/Jacket.fbx")
    finally:
        ask.where = "PRODUCTS"


def the_credits():
    bring("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")
    bring("Felt Hat", "MODEL", "hat.glb")
    session.state.used_cache = (0.0, None, [])
    used = importing.used_here()
    same([(u["name"], u["waiting"], u["newer"]) for u in used], [("Felt Hat", 1, False), ("Rusk Avatar", 0, False)])
    from importlib import import_module
    text = import_module(f"{NAME}.credits").write(used)
    same(text, "Assets used\n- Rusk Avatar by Kitsu Studio (Booth) https://booth.pm/en/items/4242\n"
               "- Felt Hat by Maker (Gumroad) https://maker.gumroad.com/l/hat\n")
    assert "app.gumroad.com" not in str([importing.marked(o) for o in bpy.data.objects]), "never the buyer's own page"
    rusk = next(o for o in bpy.data.objects if importing.marked(o)["name"] == "Rusk Avatar")
    bpy.ops.hoard.select_product(folder=importing.marked(rusk)["folder"])
    same([o for o in bpy.context.view_layer.objects if o.select_get()], [rusk])
    bpy.data.objects.remove(rusk)
    session.state.used_cache = (0.0, None, [])
    same([u["name"] for u in importing.used_here()], ["Felt Hat"], "one taken out isn't credited")


def a_search_while_it_reloads():
    choose("My hat", "MODEL")
    session.state.busy, turn = session.LOADING, session.state.turn
    bpy.context.window_manager.hoard.search = "nothing like this"
    same((session.state.busy, session.state.turn), (session.LOADING, turn), "the reload goes on")
    bpy.context.window_manager.hoard.search = ""
    bpy.context.window_manager.hoard.row = 0
    same((session.state.busy, session.state.turn), (session.LOADING, turn), "and choosing a product waits for it")
    session.load()
    assert session.state.contents is not None, "then it's looked in"


def a_folder_chosen_from_an_open_file():
    root = session.state.lib.root
    beside = tempfile.mkdtemp(dir=root.parent)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(beside, "a.blend"))
    session.preferences().folder = "//../" + root.name
    same(session.preferences().folder, os.path.normpath(str(root)), "its whole path is kept")
    bpy.ops.wm.read_homefile(use_empty=True)
    session.load()
    same(session.state.lib.problem, None)
    session.preferences().folder = ""


def a_newer_download():
    bring("My hat", "MODEL", "mine.glb")
    path = session.state.lib.path(session.product(), "mine.glb")
    was = path.stat().st_mtime
    os.utime(path, (was + 86400 * 30, was + 86400 * 30))
    session.state.used_cache = (0.0, None, [])
    same([u["newer"] for u in importing.used_here()], [True])
    os.utime(path, (was, was))


def its_icons_and_words():
    icons = bpy.types.UILayout.bl_rna.functions["label"].parameters["icon"].enum_items.keys()
    import re
    for f in Path(panel.__file__).parent.glob("*.py"):
        for name in re.findall(r'icon(?:=|"\] = |": )"([A-Z0-9_]+)"', f.read_text("utf-8")):
            assert name in icons, f"{f.name}: this Blender has no icon {name}"
    view = bpy.context.preferences.view
    was, view.use_translate_interface = view.language, True
    for language, said in (("ja_JP", "\u30b9\u30c8\u30a2"), ("ko_KR", "\uc2a4\ud1a0\uc5b4"), ("pt_BR", "Todas as lojas")):
        view.language = language
        assert said in words.say("All stores"), words.say("All stores")
    view.language = was


def its_own_words_and_not_blenders():
    """Blender has its own Japanese, Korean and Portuguese for some of the add-on's words, and uses those first: "Project" would be a
    projection. Everything it says, and every button, setting and choice, reads as its words.json has it."""
    import ast
    import json
    from typing import get_type_hints
    held = json.loads((Path(words.__file__).parent / "words.json").read_text("utf-8"))
    asked = []   # (its English, what Blender looks it up under, where it is)
    for module in [m for n, m in sorted(sys.modules.items()) if n.startswith(f"{NAME}.")]:
        for cls in [c for c in vars(module).values() if isinstance(c, type) and c.__module__ == module.__name__ and issubclass(c, bpy.types.bpy_struct)]:
            if hasattr(cls, "bl_label"):
                asked.append((cls.bl_label, getattr(cls, "bl_translation_context", "") or ("Operator" if issubclass(cls, bpy.types.Operator) else "*"), cls.__name__))
            for name in get_type_hints(cls):
                prop = getattr(cls, "bl_rna", None) and cls.bl_rna.properties.get(name)
                if prop:
                    asked += [(said, prop.translation_context or "*", f"{cls.__name__}.{name}")
                              for said in (prop.name, *(i.name for i in getattr(prop, "enum_items_static", ()))) if said != name]   # (one that's never shown has no name)
        for n in ast.walk(ast.parse(Path(module.__file__).read_text("utf-8"))):   # what's drawn as it is
            if isinstance(n, ast.Call) and getattr(n.func, "attr", "") in ("label", "prop", "menu", "popover", "operator") and not any(k.arg == "translate" for k in n.keywords):
                asked += [(k.value.value, "Operator" if n.func.attr == "operator" else "*", f"{module.__name__}:{n.lineno}")
                          for k in n.keywords if k.arg == "text" and isinstance(k.value, ast.Constant)]
    assert len(asked) > 120 and any("." in where for _, _, where in asked), len(asked)   # (settings among them)
    view, wrong = bpy.context.preferences.view, []
    was, view.use_translate_interface = view.language, True
    for lang, language in words.LANGUAGES.items():
        view.language = language
        wrong += [(lang, said, words.say(said)) for said, there in held[lang].items() if words.say(said) != there]
        for said, context, where in asked:
            there = bpy.app.translations.pgettext_iface(said, context)
            if there != held[lang].get(said, said):
                wrong.append((lang, said, there, where))
    view.language = was
    same(wrong, [], "Blender's words in place of its own")


def a_name_keeps_its_room():
    """A row gives a long creator's name a third at most, a short one what it needs, and a narrow sidebar none."""
    from types import SimpleNamespace as Some

    class Row:
        """What a row is asked for."""
        def __init__(self, said): self.said = said
        def label(self, text, **_): self.said.append(text)
        def row(self): return Row(self.said)
        def split(self, factor, align): self.said.append(round(factor, 2)); return Row(self.said)

    def drawn(wide, aside, scale=1.0):
        said = []
        panel._named(Row(said), Some(region=Some(width=wide), preferences=Some(system=Some(ui_scale=scale))), "A Long Product Name", aside, icon="PACKAGE")
        return said
    same(drawn(300, "PACIFIA Virtual Shop and Friends"), [0.66, "A Long Product Name", "PACIFIA Virtual Shop and Friends"])
    same(drawn(600, "PACIFIA Virtual Shop and Friends", 2.0), [0.66, "A Long Product Name", "PACIFIA Virtual Shop and Friends"])
    assert drawn(300, "Kit")[0] > 0.75, drawn(300, "Kit")
    same(drawn(240, "Kit"), ["A Long Product Name"])
    same(drawn(300, None), ["A Long Product Name"])


def big_pictures():
    """Your products as pictures: as many across as fit near the size asked for, a page at a time, and one chosen by its name."""
    from types import SimpleNamespace as Some

    def fits(wide, tall, size, count=100, first=0, scale=1.0):
        across, big, each, start = panel._page(Some(region=Some(width=wide, height=tall), preferences=Some(system=Some(ui_scale=scale))), size, count, first)
        return across, round(big, 1), each, start
    same(fits(280, 900, 6), (2, 5.8, 4, 0))
    same(fits(560, 1800, 6, scale=2.0), (2, 5.8, 4, 0), "the same on a screen with everything twice as big")
    same(fits(280, 1400, 6)[:3], (2, 5.8, 10), "more rows, where there's room for them and the rest")
    same(fits(280, 900, 16)[:3], (1, 11.6, 2), "as wide as the sidebar, and no wider")
    same(fits(280, 900, 3)[0], 4)
    same(fits(280, 500, 16)[:3], (1, 11.6, 1), "one row, where two are too tall")
    same(fits(1, 1, 3)[:3], (1, 4, 1), "a sidebar being closed")
    same([fits(280, 900, 6, 17, n)[3] for n in (0, 3, 4, 16, 17, 99)], [0, 0, 4, 16, 16, 16], "the page with that product on it")
    same(fits(280, 900, 6, 0, 3)[3], 0, "nothing to show")
    ask, shown = choose("Rusk Avatar"), session.state.shown
    other = next(i for i, p in enumerate(shown) if p.name != "Rusk Avatar")
    same(bpy.ops.hoard.choose_product(at=other), {"FINISHED"})
    same((session.product().name, ask.row), (shown[other].name, other))
    same(bpy.ops.hoard.choose_product(at=len(shown)), {"CANCELLED"}, "one that isn't there")
    same(bpy.ops.hoard.turn_to(to=2), {"FINISHED"})
    same(session.state.first, 2)
    ask.search = "rusk"
    same(session.state.first, 0, "a search starts at its beginning")
    ask.search = ""
    held = session.preferences()
    same((held.view, held.wide), ("PICTURES", 6))


def every_press_makes_them_bigger():
    """A slider set their size, and from 8 to 16 changed nothing: one was as wide as the sidebar already. Bigger and Smaller
    change it at every press, and say why when they can't."""
    from types import SimpleNamespace as Some
    held, state = session.preferences(), session.state
    real, state.shown = state.shown, [Some(key=str(n)) for n in range(40)]
    context = Some(region=Some(width=280, height=900), window_manager=Some(hoard=Some(row=-1)),
                   preferences=Some(system=Some(ui_scale=1.0)))

    def press(by):
        """Press Bigger (-1) or Smaller (1): how many are side by side then, or None when it can't be pressed."""
        to = panel._resized(context, by)
        if to is None:
            return None
        same(bpy.ops.hoard.resize(wide=to[0], first=to[1]), {"FINISHED"})
        return panel._beside(context, held.wide)
    try:
        for wide in (200, 280, 420, 733, 1500):
            context.region.width, held.wide = wide, panel.SMALLEST
            most = panel._beside(context, held.wide)
            same([press(-1) for _ in range(most)], [*range(most - 1, 0, -1), None], f"{wide} wide: one fewer each time")
            same([press(1) for _ in range(most)], [*range(2, most + 1), None], f"{wide} wide: and back")
        context.region.width = 280
        while press(-1):
            pass
        context.region.width = 700
        same(panel._beside(context, held.wide), 1, "as wide as the sidebar, however wide it's made")
        context.region.width, held.wide, state.first, context.window_manager.hoard.row = 280, 6.0, 4, 7
        same(press(-1), 1)
        same(panel._page(context, held.wide, 40, state.first)[2:], (2, 6), "the page the chosen one is on")
        same(bpy.ops.hoard.resize(), {"CANCELLED"}, "nothing to change to")
    finally:
        state.shown, held.wide = real, 6.0


def the_files_in_a_product_are_pictures_too():
    """As your products are: as big as you like, a page at a time, each chosen by its name. Their size is their own."""
    from types import SimpleNamespace as Some
    held, state = session.preferences(), session.state
    ask = choose("Rusk Avatar", "IMAGE")
    same((held.view_files, held.wide_files, state.pictured), ("PICTURES", 6, True))
    context = Some(region=Some(width=280, height=900), window_manager=Some(hoard=Some(row=-1, file=0)), preferences=Some(system=Some(ui_scale=1.0)))
    real, state.files = state.files, [Some(kind="IMAGE")] * 40
    try:
        for by, across in ((-1, 1), (-1, None), (1, 2), (1, 3), (1, 4), (1, None)):
            to = panel._resized(context, by, files=True)
            same(to and bpy.ops.hoard.resize(wide=to[0], first=to[1], files=True), across and {"FINISHED"})
            same(panel._beside(context, held.wide_files), across or panel._beside(context, held.wide_files))
        same((held.wide, state.first), (6, 0), "your products' stay as they were")
        same(bpy.ops.hoard.turn_to(to=8, files=True), {"FINISHED"})
        same((state.first_file, state.first), (8, 0))
    finally:
        state.files, held.wide_files = real, 6.0
    ask.kind = "MATERIAL"
    same(state.first_file, 0, "another kind starts at its beginning")
    ask.kind = "IMAGE"
    last = len(state.files) - 1
    assert last > 0
    same((bpy.ops.hoard.choose_file(at=last), ask.file), ({"FINISHED"}, last))
    same((bpy.ops.hoard.choose_file(at=last + 1), ask.file), ({"CANCELLED"}, last), "one that isn't there")
    same(panel.HOARD_OT_choose_file.description(None, Some(at=last)), f"{state.files[last].name}\n{state.files[last].where}")
    choose("My hat", "MODEL")
    same(state.pictured, False, "a list, for files there's no picture of")


def an_image_drawn_big_is_sharp():
    """Unity's picture of an image is small: drawn bigger than that, one is made from the image, and Unity's shows until then."""
    state = session.state
    choose("Rusk Avatar", "IMAGE")
    hair = next(f for f in state.files if f.name == "hair.png")
    small, big = seeing.key(hair), seeing.key(hair) + seeing.SHARP
    state.spent = 0.0
    seeing.picture(hair)
    same((small in state.pictures, big in state.pictures), (True, False), "small, Unity's will do")
    state.spent = 0.0   # (reading the small one can take a slow computer all of the time that one drawing has)
    back, session.take_asides = session.take_asides, lambda: None
    try:
        seeing.picture(hair, sharp=True)
        same((list(state.coming), big in state.pictures, small in state.pictures), ([big], False, True), "it's being made")
    finally:
        session.take_asides = back
    session.take_asides()
    while state.steps:
        state.steps.pop(0)()
    same((big in state.pictures, state.coming), (True, {}))
    seeing._kept(hair).unlink()   # (its small copy, kept for the next time: the tests after this begin without it)
    choose("Rusk Avatar", "MODEL")
    model = state.files[0]
    seeing.picture(model, sharp=True)
    assert seeing.key(model) + seeing.SHARP not in {*state.pictures, *state.wanted, *state.coming, *state.no_picture}, "only an image has one of its own"
    same([panel._sharp(type("C", (), {"preferences": type("P", (), {"system": type("S", (), {"ui_scale": s})})}), b) for s, b in ((1.0, 6), (1.0, 7), (2.0, 4))],
         [False, True, True])


def pictures_are_read_a_few_at_a_time():
    """Blender 4.2 left most of them blank: each is read when it's first drawn. One that's broken is as one that isn't there."""
    from types import SimpleNamespace as Some
    folder = Path(tempfile.mkdtemp())
    (folder / "broken.png").write_bytes(b"not a picture")
    logo = Path(session.__file__).with_name("logo.png")
    paths, state = {"good": logo, "later": logo, "broken": folder / "broken.png", "none": None}, session.state
    lib, state.lib, state.spent = state.lib, Some(picture=lambda p: paths[p.key]), 0.0
    def read(key):
        """Ask for its picture. (A Blender with no window has no icons to give: what's been read is looked at instead.)"""
        session.picture(Some(key=key))
        return "p:" + key in state.pictures and key not in state.no_picture
    try:
        same(read("good"), True)
        assert min(state.pictures["p:good"].image_size) > 0, "read, as big as it's drawn"
        state.spent = 0.0
        same((read("broken"), read("none")), (False, False))
        same({"broken", "none"} <= state.no_picture, True)
        state.spent = 1.0
        same((read("later"), "later" in state.no_picture), (False, False), "the panel has waited long enough for now")
        same(read("good"), True, "those it has are still drawn")
        session._more()
        same(read("later"), True, "and the next few are read")
    finally:
        state.lib = lib
    bpy.ops.hoard.reload()
    same(("broken" in state.no_picture, "none" in state.no_picture), (True, False), "one may have a picture now")


def seen(name):
    """The colour of a file's picture, to one decimal place, by its name in the list; None when it has none."""
    state = session.state
    item = next(f for f in state.files if f.name == name)
    state.spent = 0.0
    seeing.picture(item)
    held = state.pictures.get(seeing.key(item))
    if held is None or seeing.key(item) in state.no_picture:
        return None
    first = held.image_pixels[0] & 0xFFFFFFFF
    return [round((first >> n & 255) / 255, 1) for n in (0, 8, 16)]


def each_file_has_a_picture():
    """Unity's own of it; else, of an image, one made from the image, which is read once."""
    state = session.state
    taken, real = [], contents.take_out

    def take_out(lib, product, items, *more, **how):
        """Note what's taken out."""
        taken.append(sorted(i.name for i in items))
        return real(lib, product, items, *more, **how)
    contents.take_out = take_out
    try:
        choose("Rusk Avatar", "MODEL")
        same(seen("Rusk.fbx"), [0.1, 0.2, 0.8], "Unity's")
        choose("Rusk Avatar", "IMAGE")
        same(seen("hair.png"), [0.1, 0.1, 0.1], "Unity's (as Blender has one that's half see-through)")
        same(taken, [], "and nothing is taken out for those")
        same((seen("body.png"), taken), ([0.9, 0.7, 0.6], [["body.png"]]), "Unity kept none of this one")
        choose("Rusk Avatar", "MATERIAL")
        same(seen("M_Rusk_Body.mat"), None)
        choose("Felt Hat", "IMAGE")
        for f in state.files:
            state.spent = 0.0
            seeing.picture(f)
        same([seeing.key(f) in state.pictures for f in state.files], [True] * len(state.files), "in a .zip, and beside it")
        session.load()
        for name in [n for n in state.pictures if n.startswith("f:")]:
            del state.pictures[name]
        taken.clear()
        choose("Rusk Avatar", "IMAGE")
        same((seen("body.png"), taken), ([0.9, 0.7, 0.6], []), "its small copy was kept")
        same((state.coming, state.wanted, state.steps, state.asides), ({}, {}, [], 0))
        for _ in range(2):   # one that's half see-through, from the image and then from its small copy: no darker
            hair = next(f for f in state.files if f.name == "hair.png")
            hair.picture = None
            if seeing.key(hair) in state.pictures:
                del state.pictures[seeing.key(hair)]
            same(seen("hair.png"), [0.1, 0.1, 0.1])
        same(taken, [["hair.png"]])
    finally:
        contents.take_out = real


def one_damaged_image_doesnt_stop_the_others():
    """They're taken out together: when one can't be, each is by itself."""
    state, real = session.state, contents.take_out

    def take_out(lib, product, items, *more, **how):
        """As if one of them were damaged."""
        if any(i.name == "hat.png" for i in items):
            raise contents.CantOpen("It couldn't be read. It may be damaged.")
        return real(lib, product, items, *more, **how)
    choose("Whole Avatar", "IMAGE")
    names = sorted(f.name for f in state.files)
    same(names, ["Light 0.hdr", "Light 1.hdr", "cloth.png", "mask.png", "matcap.png", "skin.png"])
    first = state.files[0]
    lost = contents.Item("IMAGE", first.source, ("Assets/hat.png",), 40, "f" * 32)
    contents.take_out = take_out
    try:
        state.wanted = {seeing.key(i): i for i in (*state.files, lost)}
        seeing._fetch()
    finally:
        contents.take_out = real
    same([f.name for f in state.files if seeing.key(f) not in state.pictures], [])
    assert seeing.key(lost) in state.no_picture and seeing.key(lost) not in state.pictures
    # another product chosen before they're made: nothing comes of them, and nothing is left waiting
    choose("Felt Hat", "IMAGE")
    item = next(f for f in state.files if f.inside)
    path = seeing._kept(item)
    path.unlink(missing_ok=True)
    state.pictures.pop(seeing.key(item), None) if hasattr(state.pictures, "pop") else None
    back = session.take_asides
    session.take_asides = lambda: None
    try:
        state.wanted = {seeing.key(item): item}
        seeing._fetch()
        choose("Whole Avatar", "IMAGE")
    finally:
        session.take_asides = back
    session.take_asides()
    while state.steps:
        state.steps.pop(0)()
    same((state.coming, state.asides, path.exists()), ({}, 0, False))


def whats_in_a_prefab():
    """Listed without importing it."""
    state = session.state
    choose("Whole Avatar", "AVATAR")
    at = lambda name: next(i for i, f in enumerate(state.files) if f.name == name)   # noqa: E731
    objects = len(bpy.data.objects)
    same(bpy.ops.hoard.whats_in_it(at=at("Kitsu.prefab")), {"FINISHED"})
    item = state.files[at("Kitsu.prefab")]
    same(state.open_parts, seeing.key(item))
    made = seeing.parts(item)
    same((made["avatar"], made["needs"], made["odd"]), (True, {}, []))
    parts = {(p["name"], p["part"]): p for p in made["parts"]}
    same((parts["Fish", True]["hidden"], parts["Body", True]["hidden"], [m["name"] for m in parts["Body", True]["materials"]]), (True, False, ["Skin"]))
    said = panel._said(made)
    same(said, [("It's a whole avatar. It has 5 parts. 2 are hidden at first.", "NONE")])
    same((len(bpy.data.objects), len(bpy.data.images)), (objects, 0), "nothing is brought in")
    bpy.ops.hoard.whats_in_it(at=at("Kitsu.prefab"))
    same(state.open_parts, None, "and put away again")
    choose("Whole Avatar", "PREFAB")
    bpy.ops.hoard.whats_in_it(at=at("Bare.prefab"))
    assert panel._said(seeing.parts(state.files[at("Bare.prefab")]))[0][0].startswith("There's nothing to see in it.")
    bpy.ops.hoard.whats_in_it(at=at("Broken.prefab"))
    same([icon for _t, icon in panel._said(seeing.parts(state.files[at("Broken.prefab")]))], ["NONE", "ERROR"], "it says what it hasn't got")
    choose("Rusk Avatar", "IMAGE")
    same(bpy.ops.hoard.whats_in_it(at=0), {"CANCELLED"}, "an image isn't one")
    same(state.parts, {}, "another product's are let go")


def from_a_unity_project():
    """Read where it is, with nothing in it changed; the same as from a package; and nothing about it goes in your file."""
    folder = Path(os.environ["HOARD_DATA_DIR"]).parent / "Unity" / "My Avatar"
    all_of_it = lambda: {p.as_posix(): (p.stat().st_mtime_ns, p.stat().st_size) for p in folder.rglob("*")}   # noqa: E731
    before, state, ask = all_of_it(), session.state, bpy.context.window_manager.hoard
    was = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab")
    parts = {o.name: ([round(v, 4) for row in o.matrix_world for v in row], o.hide_get(), [s.material.name for s in o.material_slots if s.material]) for o in was}
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
    session.load()
    ask = bpy.context.window_manager.hoard
    try:
        ask.where = "PROJECTS"
        same([p.name for p in state.shown], ["My Avatar"])
        made = bring("My Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab")
        same({o.name: ([round(v, 4) for row in o.matrix_world for v in row], o.hide_get(), [s.material.name for s in o.material_slots if s.material]) for o in made}, parts)
        body = next(o for o in made if o.name == "Body")
        same(look_of(picture_on(body.data.materials[0])[0]), [0.9, 0.7, 0.6], "with its picture")
        coat = bring("My Avatar", "MODEL", "Assets/Kitsu/Models/Jacket.fbx")
        assert any(picture_on(s.material)[0] for o in coat for s in o.material_slots if s.material), "a model of it has its Unity materials' pictures"
        ask.kind = "IMAGE"
        same((seen("skin.png"), seen("cloth.png")), ([0.9, 0.7, 0.6], [0.1, 0.2, 0.8]))
        same(importing.used_here(), [], "it isn't a product to credit")
        same(len(bpy.context.scene.collection.children), 1, "one collection for it")
        saved = Path(tempfile.mkdtemp()) / "mine.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(saved), compress=False)
        assert str(folder).encode() not in saved.read_bytes(), "nor where it is on your computer"
        same(all_of_it(), before, "nothing in it was touched")
        ask.where = "PRODUCTS"
        same((state.product_key, "Rusk Avatar" in [p.name for p in state.shown]), (None, True))
    finally:
        bpy.context.window_manager.hoard.where = "PRODUCTS"


def a_model_of_yours_goes_to_a_unity_project():
    """One .fbx in its Assets folder, as Unity takes a model best, and nothing else in the project touched."""
    project = Path(os.environ["HOARD_DATA_DIR"]).parent / "Unity" / "My Avatar"
    all_of_it = lambda: {p.relative_to(project).as_posix(): (p.stat().st_mtime_ns, p.stat().st_size) for p in project.rglob("*") if p.is_file()}   # noqa: E731
    before, ask = all_of_it(), bpy.context.window_manager.hoard
    # a tail on a rig: weights, a shape key, a picture kept in the file, something noted on it, and a pose it was left in
    rig = bpy.data.objects.new("My Tail", bpy.data.armatures.new("Bones"))
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for n in range(2):
        bone = rig.data.edit_bones.new(f"Tail{n}")
        bone.head, bone.tail = (0, 0, n), (0, 0, n + 1)
        bone.parent = rig.data.edit_bones.get("Tail0") if n else None
    bpy.ops.object.mode_set(mode="OBJECT")
    mesh = bpy.data.meshes.new("Fur")
    mesh.from_pydata([(0, 0, 0), (0.5, 0, 0), (0, 0, 2), (0.5, 0, 2)], [], [(0, 1, 3, 2)])
    fur = bpy.data.objects.new("Fur", mesh)
    bpy.context.collection.objects.link(fur)
    fur.parent = rig
    fur.modifiers.new("Armature", "ARMATURE").object = rig
    for n in range(2):
        fur.vertex_groups.new(name=f"Tail{n}").add([2 * n, 2 * n + 1], 1.0, "REPLACE")
    fur.shape_key_add(name="Basis")
    fur.shape_key_add(name="Fluffy").data[0].co.x = -1
    fur["hoard"], rig["secret"] = {"folder": "Booth/Somebody/Something"}, "a note of mine"
    picture = bpy.data.images.load(str(Path(session.__file__).with_name("logo.png")))
    importing._pack([picture])
    mesh.materials.append(bpy.data.materials.new("Fur"))
    if not mesh.materials[0].node_tree:
        mesh.materials[0].use_nodes = True
    tree = mesh.materials[0].node_tree
    texture = tree.nodes.new("ShaderNodeTexImage")
    texture.image = picture
    tree.links.new(texture.outputs["Color"], next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
    rig.pose.bones["Tail1"].rotation_mode, rig.pose.bones["Tail1"].rotation_euler = "XYZ", (1.2, 0, 0)
    bpy.ops.object.select_all(action="DESELECT")
    same(sending.chosen(bpy.context), [])
    ask.send_to = next(p.key for p in sending.projects() if p.name == "My Avatar")
    assert "Select what to send" in refused(bpy.ops.hoard.send)
    fur.select_set(True)
    bpy.context.view_layer.objects.active = fur
    same([o.name for o in sending.chosen(bpy.context)], ["Fur", "My Tail"], "the rig that moves it goes too")
    same(sending.name_for(bpy.context), "My Tail")
    made = project / "Assets" / "From Blender" / "My Tail.fbx"
    try:
        same(bpy.ops.hoard.send(), {"FINISHED"})
        same(sorted(set(all_of_it()) - set(before)), ["Assets/From Blender/My Tail.fbx"])
        same({k: v for k, v in all_of_it().items() if k in before}, before, "nothing else was touched")
        said = made.read_bytes()
        for never in (b"a note of mine", b"Somebody", str(project).encode(), bpy.app.tempdir.encode()):
            assert never not in said, never
        same((rig.data.pose_position, [o.name for o in bpy.context.selected_objects], bpy.context.view_layer.objects.active.name), ("POSE", ["Fur"], "Fur"), "this file is as it was")
        # one of that name is replaced only when you say so, and what Unity knows of it stays
        meta = made.with_name("My Tail.fbx.meta")
        meta.write_text("guid: 1")
        assert "There's one of that name in the project." in refused(bpy.ops.hoard.send)
        same(made.read_bytes(), said)
        ask.send_textures = True
        same(bpy.ops.hoard.send(replace=True), {"FINISHED"})
        assert picture.packed_file.data in made.read_bytes(), "with its picture inside"
        assert str(project).encode() not in made.read_bytes(), "and still not where the project is"
        same((meta.read_text(), sorted(p.name for p in made.parent.iterdir())), ("guid: 1", ["My Tail.fbx", "My Tail.fbx.meta"]))
        # as another Blender (or Unity) reads it: the same size and way up, its bones and only those, weights and shape keys
        bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
        op, how = importing.importers("a.fbx")[-1]
        op(filepath=str(made), **how)
        came = {o.type: o for o in bpy.data.objects}
        same(sorted(came["ARMATURE"].data.bones.keys()), ["Tail0", "Tail1"])
        corners = sorted(tuple(round(v, 3) for v in came["MESH"].matrix_world @ v.co) for v in came["MESH"].data.vertices)
        same(corners, [(0, 0, 0), (0, 0, 2), (0.5, 0, 0), (0.5, 0, 2)])
        same(came["MESH"].data.shape_keys.key_blocks.keys(), ["Basis", "Fluffy"])
        same(sorted(came["MESH"].vertex_groups.keys()), ["Tail0", "Tail1"])
        same([a.name for a in bpy.data.actions], [])
        tail = came["ARMATURE"].pose.bones["Tail1"]
        same([round(v, 3) for v in came["ARMATURE"].matrix_world @ tail.tail], [0, 0, 2], "in the shape it was made, not the pose it was left in")
    finally:
        import shutil
        shutil.rmtree(made.parent, ignore_errors=True)


def only_in_the_projects_own_assets():
    """Never outside them, through a link, or in a name Unity can't use."""
    [project] = sending.projects()
    root = Path(project.location)
    place = lambda folder, name="Tail": sending.place(project, folder, name).relative_to(root).as_posix()   # noqa: E731
    same([place(f) for f in ("Assets/From Blender", "From Blender", "assets\\Mine\\", "", "Assets")],
         ["Assets/From Blender/Tail.fbx", "Assets/From Blender/Tail.fbx", "Assets/Mine/Tail.fbx", "Assets/Tail.fbx", "Assets/Tail.fbx"])
    same((place("", "Tail.fbx"), place("", "../../Tail")[:7]), ("Assets/Tail.fbx", "Assets/"))

    def wont(folder, name="Tail"):
        """Why it isn't."""
        try:
            return f"it would go to {sending.place(project, folder, name)}"
        except sending.Cant as e:
            return e.args[0]
    for folder in ("../Elsewhere", "Assets/../..", "Assets/.hidden", "Assets/old~", "Assets/a:b", "Assets/CON"):
        assert wont(folder).startswith("That isn't a folder Unity can use."), (folder, wont(folder))
    same(wont("Assets", " "), "Give it a name first.")
    if os.name != "nt":
        elsewhere = Path(tempfile.mkdtemp())
        (root / "Assets" / "Shared").symlink_to(elsewhere, target_is_directory=True)
        (root / "Assets" / "Linked.fbx").symlink_to(elsewhere / "a.fbx")
        try:
            for how in (("Assets/Shared",), ("Assets/Shared/In it",), ("Assets", "Linked")):
                assert wont(*how).startswith("That folder leads somewhere else"), (how, wont(*how))
        finally:
            (root / "Assets" / "Shared").unlink()
            (root / "Assets" / "Linked.fbx").unlink()


def kept_in_the_asset_browser():
    """A copy of what's in this file, with who made it and its picture; and what's here stays as it is."""
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Mine again.prefab")}
    [used] = importing.used_here()
    store = session.state.lib.folder(session.product()) / "_thumbnail.png"
    store.write_bytes(Path(session.__file__).with_name("logo.png").read_bytes())
    session.state.no_picture.discard(used["folder"])
    try:
        same(bpy.ops.hoard.keep_asset(folder=used["folder"]), {"FINISHED"})
        same(bpy.data.collections["Whole Avatar"].preview is None or not any(bpy.data.collections["Whole Avatar"].preview.image_size), True, "no picture left on the one in this file")
    finally:
        store.unlink()
    own = bpy.data.collections["Whole Avatar"]
    same((own.asset_data, made["Scarf"].hide_get(), made["Scarf"].hide_viewport), (None, True, False), "as it was")
    same(keeping.is_kept(used["folder"], used["name"]), True)
    keeping.file_of(used["folder"], "What it was called").write_bytes(b"")
    same(bpy.ops.hoard.keep_asset(folder=used["folder"]), {"FINISHED"}, "again")
    [file] = keeping.folder().glob("*.blend")
    same((keeping.is_kept(used["folder"], used["name"]), sorted(p.suffix for p in keeping.folder().iterdir())), (True, [".blend", ".txt"]), "one of it, and the catalogs")
    libraries = [one for one in bpy.context.preferences.filepaths.asset_libraries if one.name == "Hoard"]
    same([os.path.normpath(one.path) for one in libraries], [os.path.normpath(keeping.folder())], "one library, however many are kept")
    with bpy.data.libraries.load(str(file), assets_only=True) as (there, _here):
        same(list(there.collections), ["Whole Avatar"])
        same((list(there.objects), list(there.materials)), ([], []), "nothing in it is an asset by itself")
    # in another file: whole, its hidden part still hidden, and still known to be from that product
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
    session.state.used_cache = (0.0, None, [])
    with bpy.data.libraries.load(str(file), link=False) as (there, here):
        here.collections = there.collections[:]
    [top] = [c for c in here.collections if c.name == "Whole Avatar"]
    bpy.context.scene.collection.children.link(top)
    came = {o.name: o for o in top.all_objects}
    same(sorted(came), ["Body", "Hat", "Jacket", "Kitsu", "Scarf"])
    same([n for n in came if came[n].hide_viewport], ["Scarf"])
    same(look_of(picture_on(came["Jacket"].data.materials["Cloth"])[0]), [0.1, 0.2, 0.8], "with its pictures")
    data = top.asset_data
    same((data.author, data.description, [t.name for t in data.tags]), ("Prefab Maker", "Whole Avatar, from Booth", ["Booth"]))
    assert min(top.preview.image_size) >= 128 and any(top.preview.image_pixels), "with the picture its store has of it"
    assert data.catalog_id in (keeping.folder() / "blender_assets.cats.txt").read_text("utf-8")
    assert "Booth/Prefab Maker" in (keeping.folder() / "blender_assets.cats.txt").read_text("utf-8")
    same([(u["name"], u["creator"]) for u in importing.used_here()], [("Whole Avatar", "Prefab Maker")], "to credit here too")
    assert "isn't in this scene any more" in refused(bpy.ops.hoard.keep_asset, folder="Booth/Nobody/Nothing")


def a_picture_of_something_of_your_own():
    """Drawn by another Blender, from what was imported and nothing else; kept in Hoard's folder for it, never in yours."""
    root, home = session.state.lib.root, Path(os.environ["HOARD_DATA_DIR"]).parent
    (root / "Local").mkdir(exist_ok=True)   # (where Hoard keeps what it knows of your own files)
    kept, own = root / "Local" / "_linked" / "abc", home / "my models"
    state = session.state
    choose("My hat", "MODEL")
    p = session.product()
    same((p.store, state.lib.picture(p)), ("Local", None))
    same(bpy.ops.hoard.make_picture(), {"CANCELLED"})
    same(kept.exists(), False)
    bpy.ops.mesh.primitive_cube_add(size=50)
    bring("My hat", "MODEL", "mine.glb")
    p = session.product()
    seen_before = [(o.name, o.hide_render, len(o.users_collection)) for o in bpy.data.objects]
    before, scenes = {f.name: f.stat().st_mtime_ns for f in own.iterdir()}, [s.name for s in bpy.data.scenes]
    same(bpy.ops.hoard.make_picture(), {"FINISHED"})
    same(bpy.ops.hoard.make_picture(), {"CANCELLED"})   # (one at a time)
    work = state.drawing["work"]
    same(state.drawing["run"].wait(200), 0, "it was drawn")
    same((picturing.finish(), state.drawing, work.exists()), (True, None, False))
    made = kept / "_thumbnail.png"
    same(state.lib.picture(p), made)
    assert b"Hoard for Blender" in made.read_bytes()[:100]
    image = bpy.data.images.load(str(made))
    wide, tall = image.size
    at = lambda x, y: [round(v, 2) for v in image.pixels[(int(y * tall) * wide + int(x * wide)) * 4:][:3]]   # noqa: E731
    corners = [at(x, y) for x in (0.01, 0.98) for y in (0.01, 0.98)]
    assert all(max(abs(a - b) for a, b in zip(c, corners[0])) < 0.03 for c in corners), f"the background is round it: {corners}"
    assert max(abs(a - b) for a, b in zip(at(0.5, 0.5), corners[0])) > 0.05, "and it's in the middle"
    bpy.data.images.remove(image)
    same([(o.name, o.hide_render, len(o.users_collection)) for o in bpy.data.objects], seen_before, "your scene is as it was")
    same(([s.name for s in bpy.data.scenes], {f.name: f.stat().st_mtime_ns for f in own.iterdir()}), (scenes, before), "and so is your folder")
    # a texture that's gone isn't drawn in Blender's pink
    made.unlink()
    for m in {s.material for o in bpy.data.objects for s in o.material_slots if s.material and s.material.node_tree and importing.marked(o)}:
        lost, shader = m.node_tree.nodes.new("ShaderNodeTexImage"), next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        lost.image = bpy.data.images.new("lost", 4, 4)
        lost.image.source, lost.image.filepath = "FILE", "/not/there.png"
        m.node_tree.links.new(lost.outputs["Color"], shader.inputs["Base Color"])
    same(bpy.ops.hoard.make_picture(), {"FINISHED"})
    state.drawing["run"].wait(200)
    same(picturing.finish(), True)
    image = bpy.data.images.load(str(made))
    grey = at(0.5, 0.5)
    assert max(grey) - min(grey) < 0.15, f"pink: {grey}"
    bpy.data.images.remove(image)
    # one you chose in Hoard is never replaced
    chosen = home / "data" / "local-pictures"
    chosen.mkdir()
    made.write_bytes(b"your own picture")
    (chosen / "local-0123456789ab.png").write_bytes(b"your own picture")
    same(bpy.ops.hoard.make_picture(), {"CANCELLED"})
    same(made.read_bytes(), b"your own picture")
    for f in (made, chosen / "local-0123456789ab.png"):
        f.unlink()
    chosen.rmdir()
    # and nothing comes of one that can't be drawn
    same(bpy.ops.hoard.make_picture(), {"FINISHED"})
    state.drawing["run"].kill()
    state.drawing["run"].wait(20)
    same((picturing.finish(), made.exists()), (False, False))
    choose("Rusk Avatar", "MODEL")
    same(bpy.ops.hoard.make_picture(), {"CANCELLED"}, "a store's product has its own")


def a_pictures_edge_is_mended():
    """Blender's small copy of some JPEGs ends in a line of wrong colours, which shows once a picture is big."""
    import numpy
    kept = bpy.utils.previews.new()

    def mended(name, spoil):
        """A plain grey picture, with some of it spoiled, as it is once it's been mended: where it isn't grey."""
        held, flat = kept.new(name), numpy.full(40 * 32, 0x7F808080, numpy.int32)
        held.image_size = (40, 32)
        spoil(flat.view(numpy.uint8).reshape(32, 40, 4)[:, :, :3])
        held.image_pixels.foreach_set(flat)
        session._mend(held)
        held.image_pixels.foreach_get(flat)
        rows, across = numpy.nonzero((flat.view(numpy.uint8).reshape(32, 40, 4)[:, :, :3] != 0x80).any(axis=2))
        return sorted(set(rows.tolist())), sorted(set(across.tolist()))

    def right(seen):
        """Its last line, and a little of the one before."""
        seen[:, -1], seen[:, -2] = (10, 200, 10), (150, 120, 150)

    def bottom(seen):
        """Its lowest line."""
        seen[0] = (250, 10, 250)

    def something_in_it(seen):
        """A thing in the picture, that reaches its edge."""
        seen[10:20, 25:] = (90, 100, 110)
    try:
        same(mended("right", right), ([], []))
        same(mended("bottom", bottom), ([], []))
        same(mended("both", lambda seen: (right(seen), bottom(seen))), ([], []))
        same(mended("picture", something_in_it), (list(range(10, 20)), list(range(25, 40))), "what's in the picture is left as it is")
    finally:
        bpy.utils.previews.remove(kept)


def animated_pictures():
    """Many of Gumroad's are, and had no picture: each shows its first frame, or one further in when that's empty."""
    from types import SimpleNamespace as Some
    sys.path.insert(0, str(Path(__file__).parent))
    import sample_pictures as pics
    folder, state = Path(tempfile.mkdtemp()), session.state
    one, two, empty = (pics.RED, pics.BLUE), (pics.GREEN, pics.BLACK), (pics.BLACK, pics.BLACK)
    made = {"animated.gif": pics.gif(one, two), "still.gif": pics.gif(one), "animated.webp": pics.WEBP, "empty first.gif": pics.gif(empty, *[one] * 9),
            "damaged.gif": pics.gif(one)[:200], "damaged.webp": pics.WEBP[:60], "日本語 고양이.gif": pics.gif(one, two)}
    for name, data in made.items():
        (folder / name).write_bytes(data)
    lib, state.lib = state.lib, Some(picture=lambda p: folder / p.key)

    def halves(name):
        """The colours of its left half and its right, or None when it has no picture."""
        state.spent = 0.0
        session.picture(Some(key=name))
        if name in state.no_picture:
            return None
        held = state.pictures["p:" + name]
        (wide, tall), at = held.image_size, list(held.image_pixels_float)
        return [tuple(round(v, 1) for v in at[(tall // 2 * wide + x) * 4:][:3]) for x in (wide // 4, wide * 3 // 4)]
    try:
        for name in made:
            same(halves(name), None if "damaged" in name else [(0.8, 0.2, 0.2), (0.2, 0.2, 0.8)], name)
        same(len(list(session.keep_folder("pictures").glob("*.*"))), 5, "their first frames are kept: read at once the next time")
    finally:
        state.lib = lib


# ----------------------------------------------------------------------------- Unity's prefabs

def points(ob, masked=False):
    """Where a mesh's points show, in the scene. masked: without those a Mask leaves out."""
    for m in ob.modifiers:
        m.show_viewport = m.type != "MASK" or masked
    bpy.context.view_layer.update()
    held = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = [held.matrix_world @ v.co for v in held.to_mesh().vertices]
    for m in ob.modifiers:
        m.show_viewport = True
    return out


def together(a, b, what=""):
    """These points are where those are."""
    same(len(a), len(b), what)
    apart = max((p - q).length for p, q in zip(a, b))
    assert apart < 1e-4, f"{what}: {apart * 1000:.2f} mm apart"


def boxes(ob, *bones):
    """The middle of the box on each of these bones."""
    middle = {}
    for v, at in zip(ob.data.vertices, points(ob)):
        name = ob.vertex_groups[max(v.groups, key=lambda g: g.weight).group].name
        middle.setdefault(name, []).append(at)
    return [sum(middle[b][1:], middle[b][0].copy()) / len(middle[b]) for b in bones]


def an_avatar_as_unity_has_it():
    session.state.kind = session.Session().kind   # (as before you've chosen any)
    choose("Whole Avatar")
    same(bpy.context.window_manager.hoard.kind, "AVATAR", "avatars first, for a product with any")
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Mine again.prefab")}
    same(sorted(made), ["Body", "Hat", "Jacket", "Kitsu", "Scarf"], "not the fish, that was taken out of it")
    same([n for n in made if made[n].hide_get()], ["Scarf"], "its animator turns it off")
    rig = made["Kitsu"]
    assert any(k.startswith(switching.LIVE) for k in rig.data.keys()), "its animators are kept with it, for its menu's toggles"
    scarf = next((n, i) for n, i, name, _ in switching.listed(rig[switching.HELD]) if name == "Clothes/Scarf")
    bpy.context.view_layer.objects.active = rig
    for on in (True, False):
        same(bpy.ops.hoard.toggle(prefab=scarf[0], toggle=scarf[1], on=on), {"FINISHED"})
        same((made["Scarf"].hide_get(), made["Jacket"].hide_get()), (not on, False), "its menu's toggle, by its animator")
    same([c.name for c in bpy.data.collections["Whole Avatar"].children], ["Mine again"])
    same({o.users_collection[0].name for o in made.values()}, {"Mine again"})
    rig = made["Kitsu"]
    same({o.parent for n, o in made.items() if n != "Kitsu"}, {rig}, "all on the one skeleton")
    same([rig.data.bones[b].parent.name for b in ("Ribbon", "Ribbon end")], ["Chest", "Ribbon"], "with the bones only the jacket has")
    same([m.name for m in made["Body"].data.materials], ["Red"], "the material this prefab gives it")
    same(look_of(picture_on(made["Jacket"].data.materials["Cloth"])[0]), [0.1, 0.2, 0.8])
    (arm, ribbon), [chest] = boxes(made["Jacket"], "Upper Arm_L", "Ribbon end"), boxes(made["Body"], "Chest")
    together([arm], boxes(made["Body"], "Upper Arm_L"), "the jacket's sleeve is round the arm")
    assert 0.02 < abs(ribbon.y - (chest.y - 0.1)) < 0.12, f"its ribbon is turned, as in the prefab: {ribbon} {chest}"
    same([round(v, 3) for v in made["Hat"].matrix_world.translation], [0, 0, 2.25], "where Unity has it, and the avatar half a metre up")
    same((made["Hat"].parent_type, made["Hat"].parent_bone), ("BONE", "Head"))
    keys = made["Body"].data.shape_keys.key_blocks
    same((round(keys["Hide chest"].value, 3), round(keys["Smile"].value, 3)), (1.0, 0.4), "its toggle hides the chest; its smile is as set")
    bpy.context.view_layer.update()
    same(round(made["Jacket"].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks["Smile"].value, 3), 0.4, "the jacket's smile goes with it")
    same(len(points(made["Jacket"], masked=True)), len(made["Jacket"].data.vertices) - 8, "without the badge its shader doesn't draw")
    rig.pose.bones["Upper Arm_L"].matrix_basis = Euler((0.5, 0.2, 0.9)).to_matrix().to_4x4()
    rig.location.x += 3
    bpy.context.view_layer.update()
    together(boxes(made["Jacket"], "Upper Arm_L"), boxes(made["Body"], "Upper Arm_L"), "and it moves with the arm")
    same((len(bpy.data.meshes), len(bpy.data.armatures), len(bpy.data.actions), sorted(m.name for m in bpy.data.materials)), (4, 1, 0, ["Cloth", "Red"]),
         "nothing's left of what came with the models")
    same(importing.used_here()[0]["objects"], 5)


def lively():
    """The avatar whose menu moves bones and changes materials: (its objects by name, press(a toggle's name, on, value))."""
    _, made = put_together("Assets/Kitsu/More/Lively.prefab")
    rig = made["Kitsu"]

    def press(name, on=True, value=None):
        """Press one of its toggles, or put a slider somewhere, as the panel does."""
        [(prefab, toggle)] = [(n, i) for n, i, called, _ in switching.listed(rig[switching.HELD]) if called == name]
        bpy.context.view_layer.objects.active = rig
        same(bpy.ops.hoard.toggle(prefab=prefab, toggle=toggle, on=on, **({} if value is None else {"value": value})), {"FINISHED"})
        bpy.context.view_layer.update()
    return made, press


def a_menu_that_moves_bones_and_parts():
    wanted = put_together("Assets/Kitsu/More/Posed.prefab")[1]
    look = lambda made: {"Body": points(made["Body"]), "Hat": points(made["Hat"]), "Jacket": boxes(made["Jacket"], "Chest", "Ribbon", "Ribbon end")}   # noqa: E731
    wanted = look(wanted)
    bpy.ops.wm.read_homefile(use_empty=True)
    made, press = lively()
    rig = made["Kitsu"]
    same(sorted(name for _, _, name, _ in switching.listed(rig[switching.HELD])), ["Arm size", "Balloon", "Blue", "Clothes/Jacket", "Fade", "Glow", "Glow fully", "Hat off", "Patch", "Red skin", "Ribbon", "Scales", "Shine", "Wink"])
    same(switching.beyond(rig[switching.HELD]), 2, "one that turns the arm its walking does, and a sound")
    begins, sleeve = look(made), lambda: [a - b for a, b in zip(boxes(made["Jacket"], "Upper Arm_L"), boxes(made["Body"], "Upper Arm_L"))]
    apart = sleeve()
    press("Arm size", value=1.0)
    press("Ribbon", value=1.0)
    press("Hat off")
    for name, at in look(made).items():
        together(at, wanted[name], f"{name}, as if the prefab had it so")
    assert (sleeve()[0] - apart[0]).length < 0.05, "the jacket's sleeve is round the bigger arm"
    size = rig.pose.bones["Upper Arm_L"].scale
    same([round(v, 3) for v in sorted(size)], [1.5, 2.0, 2.0])
    press("Arm size", value=0.5)
    same([round(v, 3) for v in sorted(size)], [1.25, 1.5, 1.5], "halfway")
    press("Arm size", value=0.0)
    press("Ribbon", value=0.0)
    press("Hat off", False)
    for name, at in look(made).items():
        together(at, begins[name], f"{name}, back as it began")
    # what you've posed since stays, and a pose you've cleared begins again
    ribbon = rig.pose.bones["Ribbon"]
    mine = Euler((0.3, 0, 0.2)).to_matrix().to_4x4()
    ribbon.matrix_basis = ribbon.matrix_basis @ mine
    before = ribbon.matrix_basis.copy()
    for _ in range(3):
        press("Ribbon", value=1.0)
        assert max(abs(a - b) for r, s in zip(ribbon.matrix_basis, before) for a, b in zip(r, s)) > 0.05, "it turns, as you've posed it"
        press("Ribbon", value=0.0)
    same([[round(v, 3) for v in row] for row in ribbon.matrix_basis], [[round(v, 3) for v in row] for row in before], "and yours is there after, however often")
    press("Ribbon", value=1.0)
    turned = [round(v, 3) for v in ribbon.matrix_basis.to_quaternion() @ mine.to_quaternion().inverted()]
    ribbon.matrix_basis = Matrix()
    press("Ribbon", value=0.0)
    press("Ribbon", value=1.0)
    same([abs(v) for v in turned], [abs(round(v, 3)) for v in ribbon.matrix_basis.to_quaternion()], "without yours, once it's cleared")
    # with its pose controls, that turn the arm: it's still resized
    posing = importlib.import_module(f"{NAME}.posing")
    press("Ribbon", value=0.0)
    assert posing.add(bpy.context, rig), "it gets controls"
    plain = points(made["Body"])
    press("Arm size", value=1.0)
    grown = max((a - b).length for a, b in zip(points(made["Body"]), plain))
    assert grown > 0.02, f"the arm's bigger with its controls on too: {grown}"
    press("Arm size", value=0.0)
    together(points(made["Body"]), plain, "and back")
    # an avatar that's been moved, and one of two
    rig.location.x += 2
    second = {o.name for o in put_together("Assets/Kitsu/More/Lively.prefab")[1].values()}
    other = next(o for o in bpy.data.objects if o.name in second and o.type == "ARMATURE")
    was = [b.matrix_basis.copy() for b in other.pose.bones]
    press("Arm size", value=1.0)
    same(was, [b.matrix_basis for b in other.pose.bones], "only the one you pressed it on")


def a_menu_that_changes_materials():
    made, press = lively()
    rig, body, jacket = made["Kitsu"], made["Body"], made["Jacket"]
    skin, silk = body.material_slots[0].material, jacket.material_slots[0].material
    shader = lambda ob: next(n for n in ob.material_slots[0].material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")   # noqa: E731
    same((skin.name, silk.name), ("Skin", "Silk"), "as they are, with none of it on")
    shader(body).inputs["Roughness"].default_value = 0.125   # (yours)
    press("Blue")
    blue = body.material_slots[0].material
    assert blue != skin and blue.name.startswith("Skin"), blue.name
    same([round(v, 2) for v in blue.diffuse_color], [0, 0, 1, 1])
    same(look_of(picture_on(blue)[0]), [0.9, 0.7, 0.6], "with its picture still")
    same(skin.diffuse_color[2] < 0.5, True, "its own is as it was")
    press("Blue", False)
    same((body.material_slots[0].material, round(shader(body).inputs["Roughness"].default_value, 3)), (skin, 0.125), "its own again, as you've changed it")
    same([m.name for m in bpy.data.materials if tinting.OF in m], [], "and the copy's gone")
    press("Glow", value=1.0)
    same((round(shader(jacket).inputs["Emission Strength"].default_value, 2), [round(v, 2) for v in shader(jacket).inputs["Emission Color"].default_value[:3]]), (3.0, [0, 1, 0]))
    press("Shine")
    kept = {i.name for n in jacket.material_slots[0].material.node_tree.nodes if n.type == "TEX_IMAGE" for i in [n.image]}
    assert any(name.startswith("matcap") for name in kept), kept
    same(round(shader(jacket).inputs["Emission Strength"].default_value, 2), 3.0, "both at once")
    press("Fade", value=0.75)
    alpha = shader(jacket).inputs["Alpha"].links[0].from_node
    same((alpha.operation, round(alpha.inputs[1].default_value, 2)), ("MULTIPLY", 0.25), "it's fading away")
    # a material one toggle puts on, coloured by another, has its own picture still
    press("Scales")
    scales = body.material_slots[0].material
    press("Blue")
    both = body.material_slots[0].material
    same((both.name, look_of(picture_on(both)[0]), [round(v, 2) for v in both.diffuse_color]), ("Scales (toggled)", look_of(picture_on(scales)[0]), [0, 0, 1, 1]))
    keeper = switching._keeper(rig)   # (as a file from before 0.15 has it: without that picture, the material is as it is, not blank)
    name = next(k for k in keeper.keys() if k.startswith(switching.LIVE))
    whole = keeper[name]
    said = json.loads(zlib.decompress(base64.b64decode(whole)))
    looks = said["more"]["looks"]
    looks["pictures"], held = [p for p in looks["pictures"] if keeper[p[2]] != picture_on(scales)[0]], len(looks["pictures"])
    same((looks.pop("lost"), held - len(looks["pictures"])), ([], 1))
    keeper[name] = base64.b64encode(zlib.compress(json.dumps(said).encode())).decode()
    switching._lives.clear()
    press("Shine")
    same(body.material_slots[0].material, scales)
    keeper[name] = whole
    switching._lives.clear()
    press("Scales", False)
    press("Blue", False)
    # saved and opened again, with the download gone: its pictures are in the file
    path = os.path.join(tempfile.mkdtemp(), "mine.blend")
    press("Fade", value=0.0)
    press("Shine", False)
    press("Glow", value=0.0)
    same([m.name for m in bpy.data.materials if tinting.OF in m], [])
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    switching._lives.clear()
    rig, jacket = bpy.data.objects["Kitsu"], bpy.data.objects["Jacket"]
    shine = next((n, i) for n, i, called, _ in switching.listed(rig[switching.HELD]) if called == "Shine")
    bpy.context.view_layer.objects.active = rig
    bpy.ops.hoard.toggle(prefab=shine[0], toggle=shine[1], on=True)
    image = next(n.image for n in jacket.material_slots[0].material.node_tree.nodes if n.type == "TEX_IMAGE" and n.image.name.startswith("matcap"))
    assert image.packed_file and image.size[0], "a picture nothing used when it was saved is in the file"
    # one you've put on yourself is left alone
    own = bpy.data.materials.new("Mine")
    jacket.material_slots[0].material = own
    bpy.ops.hoard.toggle(prefab=shine[0], toggle=shine[1], on=False)
    bpy.ops.hoard.toggle(prefab=shine[0], toggle=shine[1], on=True)
    same(jacket.material_slots[0].material, own)
    # kept text that isn't what it was: the toggle still does the rest
    keeper = switching._keeper(rig)
    name = next(k for k in keeper.keys() if k.startswith(switching.LIVE))
    live = switching.animators.Live.unpack(keeper[name])
    for bad in ({"moves": {"nodes": [], "of": [[0, "Hat", 7, False]], "movers": [[[], [3], []]]}, "looks": {"materials": [], "tints": [[0, 0]], "told": {}, "pictures": [[1, 2, 3]], "with": []}},
                {"moves": 3, "looks": [1]}, {"moves": {"nodes": "x"}, "looks": {"materials": 4}}):
        live.more = bad
        keeper[name] = live.pack()
        switching._lives.clear()
        same(bpy.ops.hoard.toggle(prefab=shine[0], toggle=shine[1], on=True), {"FINISHED"})


def what_a_menu_sets_is_one_thing():
    """A slider and a toggle of one setting go together, what only happens with two on does, and a file from before that was kept opens as it was."""
    made, press = lively()
    rig, body, jacket = made["Kitsu"], made["Body"], made["Jacket"]
    glow = lambda: round(next(n for n in jacket.material_slots[0].material.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value, 2)   # noqa: E731
    now = lambda name: next((on, round(switching.sliders(rig[switching.HELD]).get((n, i), -1), 2)) for n, i, called, on in switching.listed(rig[switching.HELD]) if called == name)   # noqa: E731
    same((glow(), now("Glow"), now("Glow fully")), (1.0, (False, 0.0), (False, -1)))
    press("Glow", value=0.5)
    same((glow(), now("Glow"), now("Glow fully")), (2.0, (True, 0.5), (False, -1)), "halfway from what the material has")
    press("Glow fully")
    same((glow(), now("Glow"), now("Glow fully")), (3.0, (True, 1.0), (True, -1)), "the toggle moves the slider")
    press("Glow", value=0.25)
    same((glow(), now("Glow fully")), (1.5, (False, -1)), "and the slider the toggle")
    press("Glow fully")
    press("Glow fully", False)
    same((glow(), now("Glow")), (1.0, (False, 0.0)))
    press("Wink")
    same(keys_of(body)["Smile"], 0.0)
    press("Shine")
    same(keys_of(body)["Smile"], 100.0, "only with both on")
    # a file from before 0.13: what's on is in its toggles, and its settings are as the avatar begins
    every = json.loads(rig[switching.HELD])
    state = every[0]["live"]["state"]
    begun = {k: {p: 0.0 if p in ("Wink", "Shine") else v for p, v in d.items()} for k, d in state.items()}
    assert begun != state and every[0]["live"].pop("now")
    every[0]["live"]["state"] = begun
    rig[switching.HELD] = json.dumps(every)
    press("Blue")
    same((keys_of(body)["Smile"], now("Wink")[0], now("Shine")[0]), (100.0, True, True))
    press("Shine", False)
    same((keys_of(body)["Smile"], now("Wink")[0], now("Blue")[0]), (0.0, True, True))


def an_avatar_with_a_busy_menu():
    """The avatar whose menu VRCFury's toggles and Modular Avatar's items make: (its objects by name, the one that has its toggles, press(), now(): whether
    each is on)."""
    _, made = put_together("Assets/Kitsu/More/Busy.prefab")
    rig = made["Kitsu"]
    bpy.context.view_layer.objects.active = rig

    def press(name, on=True, value=None):
        """Press one of them, or put a slider somewhere, as the panel does."""
        [(prefab, toggle)] = [(n, i) for n, i, called, _ in switching.listed(rig[switching.HELD]) if called == name]
        same(bpy.ops.hoard.toggle(prefab=prefab, toggle=toggle, on=on, **({} if value is None else {"value": value})), {"FINISHED"})
        bpy.context.view_layer.update()
    return made, rig, press, lambda: {name for *_, name, on in switching.listed(rig[switching.HELD]) if on}


def every_kind_of_toggle():
    """Those of VRCFury and Modular Avatar that Unity only makes as the avatar's built: sliders, materials, animations, tags, pages, and a menu in a menu."""
    made, rig, press, now = an_avatar_with_a_busy_menu()
    begun = {"Clothes/Jacket", "Face/Smile", "Hats/Tall", "Wardrobe/Cap"}
    seen = lambda *names: {n for n in names or ("Sign", "Tall hat", "Flat hat", "Page 1", "Page 2", "Page 3", "Cap thing", "Scarf") if not made[n].hide_get()}   # noqa: E731
    look = lambda: (now(), seen(), keys_of(made["Body"]), [s.material.name for n in ("Body", "Jacket") for s in made[n].material_slots], [round(v, 4) for v in made["Hat"].matrix_world.translation])   # noqa: E731
    first = look()
    same((first[0], first[1], first[2]), (begun, {"Tall hat", "Page 1", "Cap thing"}, {"Hide chest": 100.0, "Smile": 20.0}))
    text = rig[switching.HELD]
    same({name: switching.begins(text)[(n, i)] for n, i, name, _ in switching.listed(text) if switching.begins(text)[(n, i)]}, {**dict.fromkeys(begun, 1.0), "Face/Smile": 0.25}, "what's on by default")
    press("Face/Smile", value=1.0)
    same(keys_of(made["Body"])["Smile"], 80.0)
    press("Looks/Glow", value=0.5)
    glow = lambda: round(next(n for n in made["Jacket"].material_slots[0].material.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value, 2)   # noqa: E731
    same(glow(), 2.0)
    press("Looks/Red skin")
    same(made["Body"].material_slots[0].material.name, "Red")
    press("Looks/Hat off")
    same([round(v, 2) for v in made["Hat"].matrix_world.translation][2] > 2, True, "its animation lifts the hat")
    press("Hats/Flat")
    same((seen("Tall hat", "Flat hat"), now() & {"Hats/Tall", "Hats/Flat", "Hats/None"}), ({"Flat hat"}, {"Hats/Flat"}), "one hat at a time")
    press("Hats/Flat", False)
    same((seen("Tall hat", "Flat hat"), now() & {"Hats/Tall", "Hats/Flat", "Hats/None"}, keys_of(made["Body"])["Smile"]), (set(), {"Hats/None"}, 100.0), "none of them on is one of its own")
    press("Hats/Tall")
    same((seen("Tall hat", "Flat hat"), now() & {"Hats/Tall", "Hats/Flat", "Hats/None"}, keys_of(made["Body"])["Smile"]), ({"Tall hat"}, {"Hats/Tall"}, 80.0))
    press("Looks/Pages", value=0.5)
    same(seen("Page 1", "Page 2", "Page 3"), {"Page 2"})
    press("Wardrobe/More/Scarf again")
    same((seen("Sign", "Scarf"), now() & {"Clothes/Scarf", "Looks/Scarf and sign"}), ({"Sign", "Scarf"}, {"Clothes/Scarf", "Looks/Scarf and sign"}), "three of them set one setting")
    press("Wardrobe/Cap", False)
    press("Clothes/Jacket", False)
    press("Wardrobe/Cheeks")
    same((seen("Cap thing"), made["Jacket"].hide_get(), keys_of(made["Body"])["Hide chest"]), (set(), True, 60.0))
    same(bpy.ops.hoard.reset_toggles(), {"FINISHED"})
    same((look(), glow()), (first, 1.0), "all back as they begin")
    bpy.context.view_layer.objects.active = None
    assert not bpy.ops.hoard.reset_toggles.poll()


class Written:
    """A layout that only notes what's put in it: [(what: "label", "prop" or an operator's name, its text, its icon, the operator's settings)]."""

    def __init__(self, said=None):
        self.said = [] if said is None else said

    def __getattr__(self, name):
        """A row, a column or a box in it."""
        return lambda *a, **k: Written(self.said)

    def label(self, text="", icon="NONE", **_):
        """A line of text."""
        self.said.append(("label", text, icon, None))

    def prop(self, _data, name, icon="NONE", **_):
        """A setting."""
        self.said.append(("prop", name, icon, None))

    def operator(self, name, text=None, icon="NONE", **_):
        """A button."""
        self.said.append((name, text, icon, SimpleNamespace()))
        return self.said[-1][3]


def an_avatars_menus_open_and_close():
    """The panel has them as VRChat does, closed when there are many; you can search them, and see those that do nothing here."""
    made, rig, press, _ = an_avatar_with_a_busy_menu()
    ask = bpy.context.window_manager.hoard
    panel = importlib.import_module(f"{NAME}.panel")
    context = SimpleNamespace(active_object=made["Body"], window_manager=bpy.context.window_manager, region=SimpleNamespace(width=300), preferences=bpy.context.preferences)

    def shown():
        """What the panel says now: (its menus: [(name, open)], [(a toggle, its icon)], everything)."""
        fake = type("Panel", (), {k: v for k, v in vars(panel.HOARD_PT_toggles).items() if callable(v)})()
        fake.layout = Written()
        fake.draw(context)
        said = fake.layout.said
        return ([(text, icon == "TRIA_DOWN") for what, text, icon, _ in said if what == "hoard.open_menu"],
                [text for what, text, *_ in said if what == "hoard.toggle" and not text.lstrip("-").isdigit()], said)
    many = panel.FEW_TOGGLES
    menus, toggles, said = shown()
    same((menus, toggles), ([(n, False) for n in ("Clothes", "Face", "Looks", "Hats", "Wardrobe")], []), "closed, when there are more than a few")
    assert ("prop", "toggle", "VIEWZOOM", None) in said and ("prop", "unseen", "GHOST_ENABLED", None) in said and ("label", "1 / 4", "NONE", None) in said, said
    same(bpy.ops.hoard.open_menu(prefab=0, place="Wardrobe", open=True), {"FINISHED"})
    menus, toggles, said = shown()
    same((menus[-2:], toggles), ([("Wardrobe", True), ("More", False)], ["Cap", "Cheeks", "Paint"]))
    stars = [said[n - 1][1] for n, one in enumerate(said) if one[2] == "SOLO_ON" and one[1] == ""]
    same(stars, ["Cap"], "the one that's on by default has a star")
    press("Wardrobe/Cap", False)
    assert ("label", "0 / 4", "NONE", None) in shown()[2]
    same(bpy.ops.hoard.open_menu(prefab=0, place="Wardrobe", open=False), {"FINISHED"})
    same(bpy.ops.hoard.open_menu(prefab=0, place="Wardrobe", open=True, all=True), {"FINISHED"})
    same(shown()[0][-2:], [("Wardrobe", True), ("More", True)], "with those in it")
    ask.toggle = "scarf"
    same((shown()[0], shown()[1]), ([], ["Scarf", "Scarf and sign", "Scarf again"]), "wherever they are")
    ask.toggle = "wave"
    assert ("label", "Nothing found.", "NONE", None) in shown()[2]
    ask.unseen = True
    assert ("label", "Wave", "GHOST_DISABLED", None) in shown()[2], "one that only does something in VRChat"
    ask.toggle, ask.unseen = "", False
    try:
        panel.FEW_TOGGLES, panel.MOST_TOGGLES = 100, 3
        session.state.menus_open.clear()
        menus, toggles, said = shown()
        same((all(on for _, on in menus), [text for what, text, *_ in said if what == "label" and text.startswith("And ")]), (True, ["And 12 more. Search for one to see it."]), "the first few, when there are too many to list")
        ask.toggle = "wardrobe paint"
        same(shown()[1], ["Paint"], "and a search finds any")
    finally:
        panel.FEW_TOGGLES, panel.MOST_TOGGLES, ask.toggle = many, 120, ""


def the_tab_is_in_sections():
    """Each part of the tab is a panel by itself, that folds: the library open and the others closed, the pose controls above the toggles; what belongs together is in one."""
    panels = [c for c in panel.classes if issubclass(c, bpy.types.Panel)]
    there = {c.__name__: ([one.bl_label for one in panels if getattr(one, "bl_parent_id", "") == c.__name__]) for c in panels}
    top = sorted((c for c in panels if not getattr(c, "bl_parent_id", "")), key=lambda c: c.bl_order)
    same([(c.bl_label, "DEFAULT_CLOSED" in getattr(c, "bl_options", ()), there[c.__name__]) for c in top], [
        ("Library", False, ["Chosen Product"]), ("Pose Controls", True, ["Selected Control", "Hands"]), ("Toggles", True, []),
        ("Materials and Effects", True, ["Materials Left Plain", "Particles", "Baked Lighting"]), ("Refit Clothing", True, []), ("Send to Unity", True, []),
        ("In This File", True, [])])
    same([c.bl_order for c in top], list(range(7)))

    # the header is drawn while the library is folded, and the other sections need what's in it
    was, load, asked = session.state.lib, session.load, []
    session.state.lib, session.load = None, lambda: asked.append(True)
    try:
        header = type("Panel", (), {"layout": Written(), "draw_header": panel.HOARD_PT_library.draw_header})()
        header.draw_header(bpy.context)
        session.state.lib = was
        header.draw_header(bpy.context)
    finally:
        session.state.lib, session.load = was, load
    same(asked, [True])


def what_the_pose_panels_say():
    """The ways for each part, then the few buttons for all of it; and only while there's something to set, the control that's selected."""
    posing, rig, _ = one_with_controls()
    fake = lambda which, bone=None: (lambda one: (setattr(one, "layout", Written()), one.draw(SimpleNamespace(   # noqa: E731
        active_object=rig, active_pose_bone=bone, window_manager=bpy.context.window_manager, region=SimpleNamespace(width=300), preferences=bpy.context.preferences, mode="POSE")), one.layout.said)[2])(
        type("Panel", (), {k: v for k, v in vars(which).items() if callable(v) or isinstance(v, staticmethod)})())
    said = fake(panel.HOARD_PT_posing)
    names = [what for what, *_ in said]
    same([names.count(one) for one in ("hoard.turn_body", "hoard.turn_limb", "hoard.add_controls", "hoard.other_bones", "hoard.remove_controls")], [2, 2 * 2 + 3 * 4, 0, 1, 1])
    same([(icon, op.on) for what, _, icon, op in said if what == "hoard.other_bones"], [("HIDE_ON", True)])
    bpy.ops.hoard.other_bones(on=True)
    same([(icon, op.on) for what, _, icon, op in fake(panel.HOARD_PT_posing) if what == "hoard.other_bones"], [("HIDE_OFF", False)])
    hand, line = (rig.pose.bones[name] for name in (posing.kept(rig)["Left arm"]["hold"], posing.body(rig)["lines"][0]))
    polled = lambda bone: panel.HOARD_PT_selected.poll(SimpleNamespace(active_object=rig, active_pose_bone=bone))   # noqa: E731
    same([polled(bone) for bone in (hand, line, rig.pose.bones["Head"], None)], [True, False, False, False])
    said = fake(panel.HOARD_PT_selected, hand)
    same((said[0][1], sum(what == "hoard.go_with" for what, *_ in said), [name for what, name, *_ in said if what == "prop"]), (hand.name, 5, [f'["{posing.TWIST}"]', *(f'["{one}"]' for one in posing.shares_of(hand) if one != posing.TWIST)]))


def parts_a_menu_brings_out():
    """One its shader leaves all of out, and one that's nothing, until its toggle's on."""
    made, press = lively()
    patch, balloon = made["Patch"], made["Balloon"]
    drawn = lambda ob: len(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)   # noqa: E731
    size = lambda: [round(v, 3) + 0.0 for v in (bpy.context.view_layer.update(), balloon.matrix_world.to_scale())[1]]   # noqa: E731
    same((drawn(patch), size()), (0, [0.0] * 3))
    press("Patch")
    press("Balloon")
    same((patch.hide_get(), drawn(patch), balloon.hide_get(), balloon.hide_render), (False, 6, False, False))
    same(size(), [0.2] * 3)
    press("Patch", False)
    press("Balloon", False)
    same((drawn(patch), size()), (0, [0.0] * 3))
    press("Balloon")
    same(size(), [0.2] * 3, "and again")


def a_mask_you_remove_stays_away():
    """A toggle doesn't put back a Mask you've removed to work on the mesh. Nor one of any mesh of the avatar's once you've turned them off; and you can have them all back."""
    made, press = lively()
    rig, patch = made["Kitsu"], made["Patch"]
    masks = lambda: [m.name for m in patch.modifiers if m.type == "MASK"]   # noqa: E731
    drawn = lambda: len(patch.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons)   # noqa: E731
    left_out = lambda: sum(any(g.group == patch.vertex_groups["Hidden in Unity"].index for g in v.groups) for v in patch.data.vertices)   # noqa: E731
    same((masks(), drawn(), switching.cuts(rig[switching.HELD]), rig.get(switching.UNMASKED)), (["Hidden in Unity"], 0, True, None))
    patch.modifiers.remove(patch.modifiers["Hidden in Unity"])
    for on, left in ((True, 0), (False, len(patch.data.vertices))):
        press("Patch", on)
        same((masks(), drawn(), left_out(), rig[switching.UNMASKED]), ([], 6, left, switching.SOME), "it's all there to work on, and what would be left out is known")
    same((bpy.ops.hoard.mask_meshes(on=True), masks(), drawn(), rig.get(switching.UNMASKED)), ({"FINISHED"}, ["Hidden in Unity"], 0, None))

    # all of them off, whatever's pressed; one with its vertex group gone as well, or from before this was noted, or an outfit's that comes later
    same((bpy.ops.hoard.mask_meshes(on=False), masks()), ({"FINISHED"}, []))
    press("Patch")
    press("Patch", False)
    same((masks(), drawn(), rig[switching.UNMASKED]), ([], 6, switching.ALL))
    patch.vertex_groups.remove(patch.vertex_groups["Hidden in Unity"])
    press("Patch")
    press("Patch", False)
    same((masks(), "Hidden in Unity" in patch.vertex_groups), ([], False))
    same((bpy.ops.hoard.mask_meshes(on=True), masks(), drawn()), ({"FINISHED"}, ["Hidden in Unity"], 0), "worked out again")
    press("Patch")
    same((masks(), drawn()), (["Hidden in Unity"], 6))
    patch.modifiers.remove(patch.modifiers["Hidden in Unity"])
    del patch["hoard_cut"]
    press("Patch", False)
    same((masks(), drawn()), ([], 6), "one from 0.19")
    same(bpy.ops.hoard.mask_meshes(on=False), {"FINISHED"})
    before = set(bpy.data.objects)
    bpy.context.view_layer.objects.active = rig
    put_together("Assets/Kitsu/More/Lively.prefab")
    others = [m.name for ob in set(bpy.data.objects) - before for m in ob.modifiers if m.type == "MASK"]
    same(others, ["Hidden in Unity"], "another avatar has its own")

    # one you've taken off the avatar, which its toggles still go for, as the others are; and an outfit with no toggles of its own to go by
    patch.parent = None
    bpy.context.view_layer.objects.active = rig
    same((bpy.ops.hoard.mask_meshes(on=True), masks()), ({"FINISHED"}, ["Hidden in Unity"]))
    same((bpy.ops.hoard.mask_meshes(on=False), masks()), ({"FINISHED"}, []))
    coat = patch.copy()   # (it has just been put on)
    bpy.context.collection.objects.link(coat)
    for name in [k for k in coat.keys() if k.startswith("hoard_")]:
        del coat[name]
    coat.parent = rig
    coat.vertex_groups.new(name="Hidden in Unity")
    assembling = importlib.import_module(f"{NAME}.assembling")
    assembling.mask(coat)
    switching.still_unmasked(rig)
    same(([m.type for m in coat.modifiers if m.type == "MASK"], assembling.masked(coat)), ([], False))


def a_menu_leaves_whats_yours():
    """A material you've put on stays, though its menu can put another there; and another object of the same mesh keeps its own look."""
    made, press = lively()
    body, patch = made["Body"], made["Patch"]
    worn, twin, patched = (lambda ob: ob.material_slots[0].material.name), body.copy(), patch.copy()
    for ob, was in ((twin, body), (patched, patch)):
        for name in [k for k in ob.keys() if k.startswith("hoard_")]:
            del ob[name]
        ob.parent = None
        bpy.context.collection.objects.link(ob)
        same(ob.data == was.data, True)
    press("Blue")
    press("Patch")
    same((worn(body), worn(twin)), ("Skin (toggled)", "Skin"))
    hidden = lambda ob: {v.index for v in ob.data.vertices if v.groups}   # noqa: E731
    same((len(hidden(patch)), len(hidden(patched)), patch.data == patched.data), (0, len(patched.data.vertices), False))
    press("Red skin")
    same((worn(body).split(" (")[0], worn(twin)), ("Red", "Skin"))
    press("Red skin", False)
    press("Blue", False)
    same((worn(body), worn(twin)), ("Skin", "Skin"))
    body.material_slots[0].material = bpy.data.materials.new("Mine")
    press("Red skin")
    press("Red skin", False)
    same(worn(body), "Mine")


def a_toggled_material_goes_to_unity_by_its_name():
    made, press = lively()
    press("Blue")
    press("Glow", value=1.0)
    project = next(p for p in sending.projects() if p.name == "My Avatar")
    file = sending.send(bpy.context, project, "Assets/From Blender", "Lively", False, False)
    try:
        same([made[n].material_slots[0].material.name for n in ("Body", "Jacket")], ["Skin (toggled)", "Silk (toggled)"], "they're as they were")
        names = file.read_bytes()
        same((b"Skin" in names, b"Silk" in names, b"toggled" in names), (True, True, False))
    finally:
        import shutil
        shutil.rmtree(file.parent, ignore_errors=True)


def a_props_own_menu():
    """Something with no bones, whose menu lifts one of its parts: as far as it's been made bigger, from where it was put."""
    for scale, at in ((1.0, None), (2.0, Vector((3, 1, 0.5)))):
        bpy.ops.wm.read_homefile(use_empty=True)
        if at:
            bpy.context.scene.cursor.location = at
        _, made = put_together("Assets/Kitsu/More/Wand.prefab", how=importing.preparing.Settings(scale=scale, at_cursor=bool(at)))
        holder = next(o for o in made.values() if switching.HELD in o)
        [(n, i, _, _)] = [t for t in switching.listed(holder[switching.HELD]) if t[2] == "Lifted"]
        bpy.context.view_layer.objects.active = holder
        begins, middle = {o: made[o].matrix_world.copy() for o in ("Handle", "Star")}, at or Vector()
        together([begins["Star"].translation], [middle + Vector((0, 0, 0.5 * scale))], "where it was put")
        for on, high in ((True, 1.5), (False, 0.5), (True, 1.5)):
            bpy.ops.hoard.toggle(prefab=n, toggle=i, on=on)
            bpy.context.view_layer.update()
            together([made["Star"].matrix_world.translation], [middle + Vector((0, 0, high * scale))], f"{scale} {on}")
            same([round(v, 3) for v in made["Star"].matrix_world.to_scale()], [round(v, 3) for v in begins["Star"].to_scale()])
            together([made["Handle"].matrix_world.translation], [begins["Handle"].translation], "the handle stays")


def a_menu_too_big_to_keep():
    """Without its animators, what's left are the toggles that show, hide and set shape keys by themselves; the rest are counted."""
    limit = switching.animators.MAX_KEPT
    switching.animators.MAX_KEPT = 10
    try:
        _, made = put_together("Assets/Kitsu/More/Lively.prefab")
    finally:
        switching.animators.MAX_KEPT = limit
    held = made["Kitsu"][switching.HELD]
    same((sorted(name for _, _, name, _ in switching.listed(held)), switching.sliders(held), switching.beyond(held)), (["Clothes/Jacket"], {}, 15))
    bpy.context.view_layer.objects.active = made["Kitsu"]
    for on in (True, False):
        [(n, i, _, _)] = [t for t in switching.listed(held) if t[2] == "Clothes/Jacket"]
        bpy.ops.hoard.toggle(prefab=n, toggle=i, on=on)
        same(made["Jacket"].hide_get(), not on)


def moved_and_posed(name):
    """An avatar that's been moved, turned, made bigger and posed since it came in: its objects, by name."""
    first = {o.name: o for o in bring("Whole Avatar", "PREFAB", f"Assets/Kitsu/{name}.prefab")}
    rig = first["Kitsu"]
    rig.matrix_world = Matrix.Translation((1, 2, 0.5)) @ Euler((0.1, 0.2, 1.1)).to_matrix().to_4x4() @ Matrix.Scale(1.7, 4) @ rig.matrix_world
    rig.pose.bones["Upper Arm_L"].matrix_basis = Euler((0.5, 0, 0.6)).to_matrix().to_4x4()
    bpy.context.view_layer.update()
    return first


def an_outfit_goes_on_the_avatar_thats_here():
    wanted = points(moved_and_posed("Kitsu")["Jacket"])
    bpy.ops.wm.read_homefile(use_empty=True)
    first = moved_and_posed("Plain")
    rig, bones = first["Kitsu"], len(first["Kitsu"].data.bones)
    made = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
    same([o.type for o in made], ["MESH"], "its own skeleton has gone")
    same((made[0].parent, len(rig.data.bones)), (rig, bones + 2), "and its ribbon's bones are the avatar's now")
    bpy.context.view_layer.update()
    together(points(made[0]), wanted, "where the jacket the avatar comes with is")
    same(bpy.context.view_layer.objects.active, rig, "ready for the next")
    again = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
    bpy.context.view_layer.update()
    same(len(rig.data.bones), bones + 2, "another has its bones there already")
    together(points(again[0]), wanted)
    keys = first["Body"].data.shape_keys.key_blocks
    keys["Smile"].value = 0.7
    bpy.context.view_layer.update()
    same(round(made[0].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks["Smile"].value, 3), 0.7)
    hat = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Hat.prefab")[0]
    same((hat.parent, hat.parent_bone), (rig, "Head"))
    bpy.context.view_layer.update()
    together([hat.matrix_world.translation], [first["Hat"].matrix_world.translation], "a hat with no skeleton, on the head")
    preparing.held().on_avatar = False
    try:
        made = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
    finally:
        preparing.held().on_avatar = True
    same(sorted(o.type for o in made), ["ARMATURE", "MESH"], "or not, when you'd rather")


# A stand-in for Vulpes Tailoring, written for this test: only the names of its add-on, its tab's settings and its buttons, which is all
# Hoard uses. Each button does something simple that can be checked. (Hoard has nothing of the add-on itself.)
STAND_IN = """
import bpy
from bpy.props import EnumProperty, PointerProperty

bl_info = {"name": "Vulpes Tailoring (stand-in)", "blender": (4, 0, 0), "category": "Development"}
BASES = [("Kit_x1", "Kitsune", "By someone"), ("Wolf_x1", "Northwolf", "By someone"), ("Custom_Variant", "Custom_Variant", "By You")]
pressed = []


class Settings(bpy.types.PropertyGroup):
    ORIGINAL_AVATAR: EnumProperty(items=BASES)
    TRANSFER_AVATAR: EnumProperty(items=BASES)


def _scene():
    return bpy.context.scene


class Rest(bpy.types.Operator):
    bl_idname = "mesh.apply_scale_and_rest_pose"
    bl_label = "Rest"

    def execute(self, context):
        pressed.append("rest")
        ob = _scene().select_clothes
        ob.data.transform(__import__("mathutils").Matrix.Diagonal((*ob.scale, 1)))
        ob.scale = (1, 1, 1)
        return {"FINISHED"}


class Transfer(bpy.types.Operator):
    bl_idname = "mesh.transfer_clothes"
    bl_label = "Transfer"

    def execute(self, context):
        s = _scene()
        pressed.append(("transfer", s.VULPES_CONSTANTS.ORIGINAL_AVATAR, s.VULPES_CONSTANTS.TRANSFER_AVATAR))
        was = s.select_clothes
        if was.name.startswith("Broken"):
            raise Exception("No Clothes Selected")
        new = was.copy()
        new.data = was.data.copy()
        new.name = was.name + s.VULPES_CONSTANTS.TRANSFER_AVATAR
        new.modifiers.clear()
        new.vertex_groups.clear()
        context.collection.objects.link(new)
        held = was.matrix_world.copy()
        new.parent = None
        new.matrix_world = held
        new.data.transform(__import__("mathutils").Matrix.Scale(1.1, 4))
        return {"FINISHED"}


class Weights(bpy.types.Operator):
    bl_idname = "mesh.transfer_weightpaints"
    bl_label = "Weights"

    def execute(self, context):
        s = _scene()
        pressed.append("weights")
        ob, body = s.select_clothes_bind, s.select_avatar_bind
        for g in body.vertex_groups:
            ob.vertex_groups.new(name=g.name).add(list(range(len(ob.data.vertices))), 0.5, "REPLACE")
        for m in body.modifiers:
            if m.type == "ARMATURE":
                ob.modifiers.new("Armature", "ARMATURE").object = m.object
        return {"FINISHED"}


class ShapeKeys(bpy.types.Operator):
    bl_idname = "mesh.transfer_blendshapes"
    bl_label = "Shape keys"

    def execute(self, context):
        s = _scene()
        pressed.append("shape keys")
        ob, body = s.select_clothes_bind, s.select_avatar_bind
        if not ob.data.shape_keys:
            ob.shape_key_add(name="Basis")
        for k in body.data.shape_keys.key_blocks[1:]:
            if k.name not in ob.data.shape_keys.key_blocks:
                ob.shape_key_add(name=k.name)
        return {"FINISHED"}


classes = (Settings, Rest, Transfer, Weights, ShapeKeys)


def register():
    for c in classes:
        bpy.utils.register_class(c)
    for name in ("select_clothes", "select_clothes_bind", "select_avatar_bind"):
        setattr(bpy.types.Scene, name, PointerProperty(type=bpy.types.Object))
    bpy.types.Scene.VULPES_CONSTANTS = PointerProperty(type=Settings)


def unregister():
    del bpy.types.Scene.VULPES_CONSTANTS
    for name in ("select_clothes", "select_clothes_bind", "select_avatar_bind"):
        delattr(bpy.types.Scene, name)
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
"""


def with_a_stand_in_for_vulpes_tailoring(fn):
    """Run fn with the stand-in installed and switched on, as you would the add-on; afterwards it's switched off and gone."""
    folder = Path(bpy.utils.user_resource("SCRIPTS", path="addons", create=True))
    (folder / "vulpes_tailoring.py").write_text(STAND_IN, "utf-8")
    added = str(folder) not in sys.path   # (a folder made after Blender started isn't where Python looks yet)
    if added:
        sys.path.append(str(folder))
    importlib.invalidate_caches()
    addon_utils.modules(refresh=True)
    addon_utils.enable("vulpes_tailoring", default_set=True)
    try:
        assert "vulpes_tailoring" in sys.modules, "the stand-in didn't switch on"
        fn(sys.modules["vulpes_tailoring"])
    finally:
        addon_utils.disable("vulpes_tailoring", default_set=True)
        sys.modules.pop("vulpes_tailoring", None)
        (folder / "vulpes_tailoring.py").unlink()
        if added:
            sys.path.remove(str(folder))
        addon_utils.modules(refresh=True)


def only_with_a_tool_of_yours_to_refit_clothes():
    """The Refit Clothing section is there only while Vulpes Tailoring is switched on, or Kisetter is in one of your Unity projects."""
    refitting = importlib.import_module(f"{NAME}.refitting")
    same((refitting.vulpes(bpy.context), refitting.kisetter_projects(), panel.HOARD_PT_refit.poll(bpy.context)), (False, [], False), "neither")
    same(bpy.ops.hoard.refit.poll(), False, "nor its button")

    def on(tool):
        same((refitting.vulpes(bpy.context), panel.HOARD_PT_refit.poll(bpy.context)), (True, True))
        same(refitting.vulpes_bases(bpy.context), [("Kit_x1", "Kitsune"), ("Wolf_x1", "Northwolf")], "as it lists them, but those of your own making")
    with_a_stand_in_for_vulpes_tailoring(on)
    same((refitting.vulpes(bpy.context), panel.HOARD_PT_refit.poll(bpy.context)), (False, False), "switched off again")

    project = Path(os.environ["HOARD_DATA_DIR"]).parent / "Unity" / "My Avatar"
    dll = project / "Assets" / "@Eden_Tools" / "Kisetter" / "Editor" / "Kisetter_Editor.dll"
    dll.parent.mkdir(parents=True)
    dll.write_bytes(b"MZ")
    try:
        refitting._looked.clear()
        same([p.name for p in refitting.kisetter_projects()], ["My Avatar"])
        same((panel.HOARD_PT_refit.poll(bpy.context), refitting.vulpes(bpy.context)), (True, False), "the section, for Kisetter alone")
    finally:
        shutil.rmtree(project / "Assets" / "@Eden_Tools")
        refitting._looked.clear()
    same(refitting.kisetter_projects(), [])


def an_outfit_refitted_with_vulpes_tailoring():
    """Each of the outfit's meshes goes to the add-on in turn: what it makes goes on the avatar's bones, weighted and with shape keys as
    the body's, named as the mesh was and saying the same product; the outfit as it was is hidden, and the add-on's tab is as it was."""
    avatar = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab")}
    rig, body = avatar["Kitsu"], avatar["Body"]
    preparing.held().on_avatar = False
    try:
        outfit = {o.type: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")}
    finally:
        preparing.held().on_avatar = True
    jacket, its_rig = outfit["MESH"], outfit["ARMATURE"]
    posed, refitting = rig.data.pose_position, importlib.import_module(f"{NAME}.refitting")

    def refit(tool):
        ask, scene = bpy.context.window_manager.hoard, bpy.context.scene
        scene.VULPES_CONSTANTS.ORIGINAL_AVATAR = "Wolf_x1"
        bpy.ops.object.select_all(action="DESELECT")
        assert "Select the outfit" in refused(bpy.ops.hoard.refit)
        jacket.select_set(True)
        bpy.context.view_layer.objects.active = jacket
        assert "Choose the base the outfit is made for." in refused(bpy.ops.hoard.refit), "nothing of its product's name says"
        ask.refit_from = ask.refit_to = "Kit_x1"
        assert "made for this base already" in refused(bpy.ops.hoard.refit)
        ask.refit_to = "Wolf_x1"
        tool.pressed.clear()
        before = set(bpy.data.objects)
        same(bpy.ops.hoard.refit(), {"FINISHED"})
        same([p for p in tool.pressed if p != "rest"], [("transfer", "Kit_x1", "Wolf_x1"), "weights", "shape keys"])
        [made] = [o for o in bpy.data.objects if o not in before]
        same((made.name, made.parent, made.type), (f"{jacket.name} (refitted)", rig, "MESH"))
        same([m.object for m in made.modifiers if m.type == "ARMATURE"], [rig], "on the avatar's bones")
        assert {g.name for g in body.vertex_groups} <= {g.name for g in made.vertex_groups}, "the body's weights"
        assert {k.name for k in body.data.shape_keys.key_blocks[1:]} <= {k.name for k in made.data.shape_keys.key_blocks}, "the body's shape keys"
        same(importing.marked(made), importing.marked(jacket), "the product it came from, for the credits")
        same(set(made.users_collection), set(jacket.users_collection))
        same((jacket.hide_get(), made.select_get(), bpy.context.view_layer.objects.active), (True, True, made), "the outfit as it was is hidden")
        same((scene.select_clothes, scene.select_clothes_bind, scene.select_avatar_bind), (None, None, None), "the add-on's tab is as it was")
        same((scene.VULPES_CONSTANTS.ORIGINAL_AVATAR, rig.data.pose_position, its_rig.data.pose_position), ("Wolf_x1", posed, "POSE"))

        # a Vulpes Tailoring of another version, without the button for shape keys: the rest works as it did
        bpy.utils.unregister_class(tool.ShapeKeys)
        try:
            same((refitting.vulpes(bpy.context), refitting.shape_keys_there()), (True, False))
            jacket.hide_set(False)
            bpy.ops.object.select_all(action="DESELECT")
            jacket.select_set(True)
            tool.pressed.clear()
            before = set(bpy.data.objects)
            same(bpy.ops.hoard.refit(), {"FINISHED"})
            same([p for p in tool.pressed if p != "rest"], [("transfer", "Kit_x1", "Wolf_x1"), "weights"])
            [again] = [o for o in bpy.data.objects if o not in before]
            keys = lambda ob: {k.name for k in ob.data.shape_keys.key_blocks} if ob.data.shape_keys else set()   # noqa: E731
            same((again.parent, (keys(body) - keys(jacket)) & keys(again)), (rig, set()), "none of the body's own shape keys")
        finally:
            bpy.utils.register_class(tool.ShapeKeys)

        # what the add-on says when it can't, and nothing left of what it had made
        jacket.hide_set(False)
        jacket.name = "Broken jacket"
        bpy.ops.object.select_all(action="DESELECT")
        jacket.select_set(True)
        before = set(bpy.data.objects)
        said = refused(bpy.ops.hoard.refit)
        assert "Vulpes Tailoring stopped at Broken jacket: No Clothes Selected" in said, said
        same([o for o in bpy.data.objects if o not in before], [])
        same(jacket.hide_get(), False)
    with_a_stand_in_for_vulpes_tailoring(refit)


def an_outfit_with_no_avatar_to_go_on():
    made = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
    same(sorted(o.type for o in made), ["ARMATURE", "MESH"])
    bpy.ops.wm.read_homefile(use_empty=True)
    for _ in range(2):
        bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = None
    made = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
    same(sorted(o.type for o in made), ["ARMATURE", "MESH"], "two avatars, and no telling which")
    bpy.ops.object.select_all(action="DESELECT")
    body = bpy.data.objects["Body.001"]
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    made = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
    same([o.parent for o in made], [body.parent], "the one whose body is selected")


def into_a_collection_thats_hidden():
    bring("Whole Avatar", "MODEL", "Assets/Kitsu/Models/Jacket.fbx")
    layer = bpy.context.view_layer.layer_collection.children["Whole Avatar"]
    for hidden in ("exclude", "hide_viewport"):
        for name, kind in (("Kitsu", "ARMATURE"), ("Hat", "MESH")):   # (the hat has no model to import)
            setattr(layer, hidden, True)
            bpy.ops.object.select_all(action="DESELECT")
            made = bring("Whole Avatar", "PREFAB", f"Assets/Kitsu/{name}.prefab")
            assert next(o for o in made if o.type == kind).visible_get(), f"{name}, {hidden}"


def an_avatar_whose_model_was_unpacked():
    wanted = {n: points(o) for n, o in {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab")}.items() if n in ("Body", "Jacket")}
    bpy.ops.wm.read_homefile(use_empty=True)
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Unpacked.prefab")}
    same(sorted(made), ["Body", "Jacket", "Unpacked"], "one skeleton, for it and its jacket")
    same({made[n].parent for n in ("Body", "Jacket")}, {made["Unpacked"]})
    for name, at in wanted.items():
        for o in made.values():
            if o.type == "MESH":
                for key in o.data.shape_keys.key_blocks[1:]:
                    key.value = 0
        moved = [p + Matrix.Translation((-2, 0, 0)).translation for p in at]
        apart = sorted((p - q).length for p, q in zip(points(made[name]), moved))
        assert apart[len(apart) // 2] < 1e-4, f"{name} is two metres to the side: {apart[len(apart) // 2]}"
    made["Unpacked"].pose.bones["Hips"].matrix_basis = Matrix.Translation((0, 0.5, 0))
    bpy.context.view_layer.update()
    together(boxes(made["Jacket"], "Upper Arm_L"), boxes(made["Body"], "Upper Arm_L"), "the jacket goes with it")


CAPED = ("Hips", "Spine", "Chest", "Shoulder_L", "Shoulder_R", "Upper Arm_L", "Upper Arm_R")   # the bones the cape is on


def round_it(made, what=""):
    """The cape's box is round the body's on every bone, the same way up and 7 to its 5."""
    for bone in CAPED:
        near = []
        for ob, size in ((made["Cape"], 7), (made["Body"], 5)):
            group, middle = ob.vertex_groups[bone].index, boxes(ob, bone)[0]
            near.append([middle + (p - middle) / size for v, p in zip(ob.data.vertices, points(ob)) if max(v.groups, key=lambda g: g.weight).group == group])
        together(*near, f"{bone} {what}")


def keys_of(ob):
    """Its shape keys, 0 to 100."""
    bpy.context.view_layer.update()
    return {k.name: round(k.value * 100, 1) for k in ob.data.shape_keys.key_blocks[1:]}


def an_outfit_thats_unusual_in_every_way():
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/All unpacked.prefab")}
    same((sorted(made), len([b for b in made["Unpacked"].data.bones])), (["Body", "Cape", "Unpacked"], len(made["Body"].vertex_groups)), "one skeleton")
    same(keys_of(made["Cape"]), {"Smile": 40.0})
    for ob in (made["Body"], made["Cape"]):
        for key in ob.data.shape_keys.key_blocks[1:]:
            key.value = 0
    round_it(made, "as it comes in")
    mesh = made["Cape"].data
    same([m.name for m in mesh.materials], ["Red", "Skin", "Cloth"], "as Unity numbers them, without the one no face uses")
    same([mesh.materials[f.material_index].name for f in (mesh.polygons[0], mesh.polygons[6], mesh.polygons[-1])], ["Red", "Skin", "Cloth"])
    rig = made["Unpacked"]
    for bone in ("Upper Arm_L", "Spine"):
        rig.pose.bones[bone].matrix_basis = Euler((0.5, 0.2, 0.9)).to_matrix().to_4x4()
    round_it(made, "and moved")


def how_big_an_outfits_bones_become():
    class Some:   # (one that can be looked up by)
        def __init__(self, **what):
            self.__dict__.update(what)
    stands = lambda size: Some(at=(0, 0, 0), turn=(0, 0, 0, 1), size=(size,) * 3, parent=None)   # noqa: E731
    for how, prop, avatar, wanted in (("tens", 1, 1, 1), ("tens", 0.9, 1, 1), ("tens", 100, 1, 100), ("tens", 1, 100, 0.01), ("tens", 0.3, 1, 0.1), ("tens", 7, 1, 10), ("auto", 3, 2, 1.5), (0.5, 9, 1, 0.5),
                                      ("own", 9, 1, 4.5)):
        node, bone = stands(prop), stands(avatar)
        work = assembling.Assembler(None, None, Some(snapped={node: (node, bone, how)}), {}, None, None)
        same([round(v, 5) for v in work.size_of(node, assembling.Vector((2, 2, 2)))], [round(wanted * 2, 5)] * 3, f"{how} {prop} {avatar}")


def an_avatars_toggles():
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/All unpacked.prefab")}
    body, cape, rig = made["Body"], made["Cape"], made["Unpacked"]
    poll = bpy.types.HOARD_PT_toggles.poll
    bpy.context.view_layer.objects.active = body
    assert poll(bpy.context), "they're there for a part of it"
    same([t[2:] for t in switching.listed(rig[switching.HELD])], [("Clothes/Cape", False), ("Face/Smile", True)])
    same((cape.hide_get(), cape.hide_render, keys_of(body)), (True, True, {"Hide chest": 0.0, "Smile": 40.0}))
    cape.name = "My coat"
    same(bpy.ops.hoard.toggle(prefab=0, toggle=0, on=True), {"FINISHED"})
    same((cape.hide_get(), cape.hide_render, keys_of(body), keys_of(cape)), (False, False, {"Hide chest": 100.0, "Smile": 40.0}, {"Smile": 40.0}), "whatever it's called now")
    same(bpy.ops.hoard.toggle(prefab=0, toggle=1, on=False), {"FINISHED"})
    same((cape.hide_get(), keys_of(body), keys_of(cape)), (False, {"Hide chest": 100.0, "Smile": 0.0}, {"Smile": 0.0}), "only what it's about")
    same([t[3] for t in switching.listed(rig[switching.HELD])], [True, False])
    for wrong in ({"prefab": 0, "toggle": 2}, {"prefab": 1, "toggle": 0}, {"prefab": -1, "toggle": 0}):
        same(bpy.ops.hoard.toggle(**wrong, on=True), {"CANCELLED"})
    kept = rig[switching.HELD]
    picker = json.loads(kept)
    for t in picker[0]["toggles"]:
        t["group"] = "Outfit"   # (as an outfit picker's are: one setting of the avatar's, one value each)
    rig[switching.HELD] = json.dumps(picker)
    same(bpy.ops.hoard.toggle(prefab=0, toggle=1, on=True), {"FINISHED"})
    same(([t[3] for t in switching.listed(rig[switching.HELD])], cape.hide_get(), keys_of(body)), ([False, True], True, {"Hide chest": 0.0, "Smile": 40.0}),
         "one of a group turns the others off")
    same(bpy.ops.hoard.toggle(prefab=0, toggle=0, on=True), {"FINISHED"})
    same([t[3] for t in switching.listed(rig[switching.HELD])], [True, False])
    rig[switching.HELD] = kept
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.duplicate()
    twin = next(o for o in bpy.context.selected_objects if o.type == "ARMATURE")
    bpy.context.view_layer.objects.active = twin
    bpy.ops.hoard.toggle(prefab=0, toggle=0, on=False)
    same(([o.hide_get() for o in twin.children if o.name.startswith("My coat")], cape.hide_get(), keys_of(body)["Hide chest"]), ([True], False, 100.0), "a copy has its own")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = cape
    cape.select_set(True)
    bpy.ops.object.duplicate()
    second = bpy.context.active_object
    for on in (False, True):
        bpy.ops.hoard.toggle(prefab=0, toggle=0, on=on)
        same((cape.hide_get(), second.hide_get()), (not on, not on), "one you've duplicated goes with it")
    path = os.path.join(tempfile.mkdtemp(), "mine.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    bpy.context.view_layer.objects.active = bpy.data.objects["Body"]
    bpy.ops.hoard.toggle(prefab=0, toggle=0, on=False)
    same((bpy.data.objects["My coat"].hide_get(), keys_of(bpy.data.objects["Body"])["Hide chest"]), (True, 0.0), "in the file, once it's opened again")
    bpy.context.view_layer.objects.active = None
    assert not poll(bpy.context)
    for damaged in ("", "[", "{}", "[3]", '[{"of": 1, "rest": [], "parts": [], "keys": [], "toggles": [{}]}]', '[{"of": 1, "rest": [], "parts": [], "keys": [], "toggles": 4}]'):
        same(switching.listed(damaged), [], damaged)


def toggles_of_what_an_avatar_is_given():
    first = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}
    rig, body = first["Kitsu"], first["Body"]
    before = keys_of(body)
    same(before["Hide chest"], 0.0)
    cape = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Cape alone.prefab")[0]
    bpy.context.view_layer.objects.active = cape
    same((cape.parent, cape.hide_get(), keys_of(body)["Hide chest"]), (rig, False, 100.0), "clothes on their own are there to be seen, and hide what's under them")
    names = [t[2] for t in switching.listed(rig[switching.HELD])]
    last = max(t[0] for t in switching.listed(rig[switching.HELD]))
    same(names[-2:], ["Clothes/Cape", "Face/Smile"])
    again = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Cape alone.prefab")[0]
    bpy.context.view_layer.objects.active = again
    same(bpy.ops.hoard.toggle(prefab=last, toggle=0, on=False), {"FINISHED"})
    same((cape.hide_get(), again.hide_get(), keys_of(body)["Hide chest"]), (True, False, 100.0), "the other one still hides it")
    same(bpy.ops.hoard.toggle(prefab=last + 1, toggle=0, on=False), {"FINISHED"})
    same((again.hide_get(), keys_of(body)["Hide chest"]), (True, 0.0), "as it was before either")


def one_model_used_twice():
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Twins.prefab")}
    first, second = (next(o for o in made.values() if o.type == "MESH" and o.parent.name == n) for n in ("First", "Second"))
    same(([m.name for m in first.data.materials], [m.name for m in second.data.materials]), (["Red"], ["Cloth"]))
    same([round(o.data.shape_keys.key_blocks["Smile"].value, 2) for o in (first, second)], [1.0, 0.0])
    turned = [o.parent.pose.bones["Upper Arm_L"].matrix_basis.to_quaternion().angle for o in (first, second)]
    assert turned[0] > 0.5 and turned[1] < 1e-3, f"only the first's arm is turned: {turned}"
    alone = next(o for o in bring("Whole Avatar", "MODEL", "Assets/Kitsu/Models/Jacket.fbx") if o.type == "MESH")
    alone.data.shape_keys.key_blocks["Smile"].value = 0   # (Blender 5 saves a new one switched on)
    together(boxes(second, "Upper Arm_L", "Chest"), [p - Matrix.Translation((1, 0, 0)).translation for p in boxes(alone, "Upper Arm_L", "Chest")],
             "the second is as the model has it, a metre to the side")


def a_hard_part_on_an_outfits_own_bone():
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Brooch.prefab")}
    same((made["Pin"].parent, made["Pin"].parent_bone), (made["Brooch"], "Chest"))
    chest = boxes(made["Jacket"], "Chest")[0]
    bpy.context.view_layer.update()
    together([made["Pin"].matrix_world.translation], [chest], "where the bone is")
    bpy.ops.wm.read_homefile(use_empty=True)
    rig = moved_and_posed("Plain")["Kitsu"]
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Brooch.prefab")}
    same((made["Pin"].parent, made["Pin"].parent_bone), (rig, "Chest"), "and on the avatar, with the jacket")
    bpy.context.view_layer.update()
    together([made["Pin"].matrix_world.translation], boxes(made["Jacket"], "Chest"))


def a_model_with_one_top_node():
    plain = next(o for o in bring("Whole Avatar", "MODEL", "Assets/Kitsu/Models/Single.fbx") if o.type == "ARMATURE")
    bpy.context.view_layer.update()
    stands, preparing.held().on_avatar = plain.matrix_world.copy(), True
    made = {o.type: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Single.prefab")}
    rig = made["ARMATURE"]
    bpy.context.view_layer.update()
    lifted = Matrix.Translation((0, 0, 0.5)) @ stands
    assert max(abs(a - b) for r, s in zip(rig.matrix_world, lifted) for a, b in zip(r, s)) < 1e-4, f"{rig.matrix_world} isn't {lifted}"
    for bone in rig.pose.bones:
        assert max(abs(a - b) for r, s in zip(bone.matrix_basis, Matrix()) for a, b in zip(r, s)) < 1e-3, f"{bone.name} is at rest"
    fur = next(o for o in bpy.data.objects if o.type == "MESH" and o.parent == plain)
    together(points(made["MESH"]), [p + Matrix.Translation((0, 0, 0.5)).translation for p in points(fur)], "half a metre up")


def a_models_own_materials():
    """Its settings give it none of Unity's, though the package has one of its material's name: as importing the model does."""
    made = {o.type: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Old jacket.prefab")}
    [m] = made["MESH"].data.materials
    same((m.name, look_of(picture_on(m)[0])), ("Cloth", [0.1, 0.2, 0.8]))
    assert picture_on(m)[0].packed_file


def two_groups_of_one_bone():
    """Put together, as an outfit's can have to be: every point keeps all its weight."""
    assembling = importlib.import_module(f"{NAME}.assembling")
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60)
    ob = bpy.context.active_object
    every = [v.index for v in ob.data.vertices]
    for n, name in enumerate(("Hips_Jacket", "Hips", "Spine", "Extra")):
        ob.vertex_groups.new(name=name).add(every[n * 7:] if n else every[::2], 0.25, "REPLACE")
    assembling.rename_groups(ob, {"Hips_Jacket": "Hips", "Extra": "Hips"})
    same(sorted(g.name for g in ob.vertex_groups), ["Hips", "Spine"])
    hips = ob.vertex_groups["Hips"].index
    held = [round(sum(g.weight for g in v.groups if g.group == hips), 2) for v in ob.data.vertices]
    same(held, [round(0.25 * ((n % 2 == 0) + (n >= 7) + (n >= 21)), 2) for n in every])



def a_bone_scaled_to_nothing():
    """A big prefab's outfit on a bone that's scaled to nothing (a part switched off that way): its points are fitted as near
    as can be, and the rest of it goes in, where Blender couldn't solve for them and the whole import stopped."""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=10)
    ob = bpy.context.active_object
    every = [v.index for v in ob.data.vertices]
    half = len(every) // 2
    for name, held in (("Gone", every[:half + 10]), ("Kept", every[half - 10:])):
        ob.vertex_groups.new(name=name).add(held, 1.0, "REPLACE")
    groups = assembling.weighted(ob)
    ob2 = bpy.data.objects.new("Again", ob.data.copy())
    nothing, twice = Matrix.Diagonal((0, 0, 0, 1)), Matrix.Diagonal((2, 2, 2, 1))
    given = {"Gone": Matrix.Translation((1, 0, 0)), "Kept": Matrix.Translation((0, 2, 0))}
    out = assembling.settle(ob, groups, given, {"Gone": nothing, "Kept": twice})
    same(out, half - 10, "only the points on nothing else but the bone that's scaled to nothing")
    assert all(all(math.isfinite(c) for c in v.co) for v in ob.data.vertices), "every point is somewhere"
    kept = [ob.data.vertices[n].co.copy() for n in every[half + 10:]]
    same(assembling.settle(ob2, groups, given, {"Gone": twice, "Kept": twice}), 0, "nothing to say when every bone can be undone")
    together([ob2.data.vertices[n].co for n in every[half + 10:]], kept, "those on a bone that's there go where they did")
    nan = Matrix.Diagonal((float("nan"),) * 4)
    same(assembling.settle(ob2, groups, given, {"Gone": nan, "Kept": nothing}), len(every), "nor stopped by a bone that isn't a number")
    assert all(all(math.isfinite(c) for c in v.co) for v in ob2.data.vertices)
    same(assembling.settle(ob2, {"Gone": groups["Gone"]}, {"Gone": given["Gone"]}, {"Gone": nothing}), len(every), "all on one bone, scaled to nothing")

def the_list_after_a_new_file():
    session.state.kind = session.Session().kind
    choose("Winter Outfits")
    count = len(bpy.context.window_manager.hoard.files)
    assert count, "its models"
    bpy.ops.wm.read_homefile(use_empty=True)
    ask = bpy.context.window_manager.hoard
    same((ask.kind, len(ask.files)), ("MODEL", count), "still shown in a new file")


def put_together(path, **how):
    """Import a prefab of the whole avatar's: (what Hoard says of it, its objects by name)."""
    lib, product, item, held = importing.chosen(found("Whole Avatar", "PREFAB", path))
    before = set(bpy.data.objects)
    work, answer = importing.bring_prefab(bpy.context, lib, product, item, held, True, **how), None
    try:
        while True:
            answer = work.send(answer)(lambda part: None, lambda: None)
    except StopIteration as end:
        bpy.context.view_layer.update()
        return end.value if isinstance(end.value, str) else end.value[0], {o.name: o for o in bpy.data.objects if o not in before}


def moves(ob, key):
    """How far a shape key, all the way on, moves each point it does, in the scene: {the point: (x, y, z)}."""
    rest, way = ob.data.shape_keys.key_blocks[0].data, ob.matrix_world.to_3x3()
    out = {n: tuple(round(v, 3) + 0.0 for v in way @ (p.co - r.co)) for n, (p, r) in enumerate(zip(key.data, rest))}
    return {n: far for n, far in out.items() if any(far)}


def shape_keys_blender_never_writes():
    """All of them, by the names and as strong as Unity has them: whichever of Blender's importers read the model."""
    [ob] = bring("Whole Avatar", "MODEL", "Assets/Kitsu/Models/Odd.fbx")
    keys = ob.data.shape_keys.key_blocks
    bpy.context.view_layer.update()
    same([k.name for k in keys], ["Basis", "Plain", "Renamed", "Tenfold", "Between", "Last"])
    same({k.name: moves(ob, k) for k in keys[1:]}, {
        "Plain": {0: (0, 1, 0), 2: (0, 1, 0)}, "Renamed": {1: (0, 0, 1)}, "Tenfold": {0: (0, 1, 0)}, "Between": {0: (6, 0, 0), 1: (6, 0, 0)}, "Last": {2: (0, 0, 3), 3: (0, 0, 3)}},
        "Tenfold's all there at 1000, so at 100 it's a tenth")
    same([round(k.value, 3) for k in keys[1:]], [0.5, 0, 1, 0, 0], "as far on as its file has them")
    bpy.ops.wm.read_homefile(use_empty=True)
    said, made = put_together("Assets/Kitsu/More/Odd.prefab")
    [ob] = made.values()
    same([round(k.value, 3) for k in ob.data.shape_keys.key_blocks[1:]], [0.5, 0, 1, 0, 0], "its settings say to keep its file's, too")
    assert "Shape keys" not in said, said
    # made again, they keep their animation
    shaping = importlib.import_module(f"{NAME}.shaping")
    keys = ob.data.shape_keys
    for frame, value in ((1, 0.0), (11, 1.0)):
        keys.key_blocks["Last"].value = value
        keys.key_blocks["Last"].keyframe_insert("value", frame=frame)
    action, points_of = keys.animation_data.action, shaping._points(ob)
    shaping._made_again(ob, points_of, shaping.np.eye(3), [])
    assert ob.data.shape_keys.animation_data.action == action
    ob.shape_key_add(name="Last", from_mix=False)
    bpy.context.scene.frame_set(11)
    same(round(ob.data.shape_keys.key_blocks["Last"].value, 3), 1.0)


def shape_keys_an_outfits_prefab_sets():
    """Fitted.prefab sets the body's smile to 40 and the jacket's own to 70. VRCFury links the jacket's to the body's, but the jacket keeps
    its own, and the import says so; its other shape keys still go with the body's."""
    said, made = put_together("Assets/Kitsu/More/Fitted.prefab")
    assert "Shape keys an outfit keeps as its prefab sets them, rather than following the body's: 1 (Jacket: Smile)." in said, said
    same((keys_of(made["Body"])["Smile"], keys_of(made["Jacket"])["Smile"]), (40.0, 70.0))
    held = made["Jacket"].data.shape_keys.animation_data
    same([d.data_path for d in held.drivers] if held else [], [], "nothing drives it")
    made["Body"].data.shape_keys.key_blocks["Smile"].value = 0.9
    bpy.context.view_layer.update()
    same(round(made["Jacket"].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.shape_keys.key_blocks["Smile"].value, 3), 0.7)
    bpy.ops.wm.read_homefile(use_empty=True)
    said, made = put_together("Assets/Kitsu/Mine again.prefab")
    assert "Shape keys" not in said, said
    same(keys_of(made["Jacket"])["Smile"], 40.0, "one it doesn't set goes with the body's")


def shape_keys_set_past_what_unity_shows():
    said, made = put_together("Assets/Kitsu/More/Held.prefab")
    assert "Shape keys kept at what Unity shows, that were set to more: 1." in said, said
    same(keys_of(made["Body"])["Smile"], 100.0)
    bpy.ops.wm.read_homefile(use_empty=True)
    said, made = put_together("Assets/Kitsu/More/Held.prefab", within=False)
    assert "Shape keys set to more than Unity shows: 1." in said, said
    same(keys_of(made["Body"])["Smile"], 400.0)
    same(round(made["Body"].data.shape_keys.key_blocks["Smile"].slider_max, 3), 4.0, "as far as its slider goes")


def bones_in_collections():
    """An armature's bones in a collection for each it's made of, by its name in Unity."""
    made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab")}
    held = {c.name: sorted(b.name for b in c.bones) for c in made["Kitsu"].data.collections}
    same(sorted(held), ["Jacket", "Kitsu"])
    assert "Ribbon" in held["Jacket"] and "Chest" in held["Jacket"] and "Head" not in held["Jacket"], held["Jacket"]
    assert "Ribbon" not in held["Kitsu"] and {"Chest", "Head"} <= set(held["Kitsu"]), held["Kitsu"]
    bpy.ops.wm.read_homefile(use_empty=True)
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    same([c.name for c in rig.data.collections], ["Kitsu"])
    bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
    same(sorted(b.name for b in rig.data.collections["Jacket"].bones), held["Jacket"], "one it's given later too")


def bones_that_are_added():
    """Long names are cut as Blender cuts a bone's, and an armature that's hidden stays so."""
    constraining = importlib.import_module(f"{NAME}.constraining")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    holder = constraining.Holder(bpy.context, None, {}, set(), rig, Matrix())
    first, second = (holder.helper((rig, "Head"), Matrix(), "\u5de6" * 40) for _ in range(2))
    rig.hide_set(True)
    holder.run([])
    same([len(name.encode()) <= 63 and name in rig.data.bones for _ob, name in (first, second)], [True, True])
    assert first != second and rig.hide_get()


def constraints_bones_arent_sent_to_unity():
    _said, made = put_together("Assets/Kitsu/More/Held.prefab")
    project = next(p for p in sending.projects() if p.name == "My Avatar")
    rig = made["Kitsu"]
    before = {b.name: b.use_deform for b in rig.data.bones}
    file = sending.send(bpy.context, project, "Assets/From Blender", "Held", False, False)
    try:
        bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
        op, how = importing.importers("a.fbx")[-1]
        op(filepath=str(file), **how)
        came = {b.name for o in bpy.data.objects if o.type == "ARMATURE" for b in o.data.bones}
        same(sorted(came), sorted(n for n in before if " on " not in n and "(" not in n), "its own bones, and only those")
        assert any(" on " in n for n in before) and {"Hips", "Hand_L", "Ribbon end"} <= came
    finally:
        import shutil
        shutil.rmtree(file.parent, ignore_errors=True)


def an_avatars_pose(rig, own):
    """Where each of its own bones is, in its armature."""
    bpy.context.view_layer.update()
    return {n: rig.pose.bones[n].matrix.copy() for n in own}


def still(rig, was, what, near=2e-3):
    """Its own bones are where they were."""
    now = an_avatars_pose(rig, was)
    size = max(rig.dimensions) / max(abs(v) for v in rig.scale)
    off = {n: round(max(abs(a - b) for r, s in zip(now[n].normalized().to_3x3(), m.normalized().to_3x3()) for a, b in zip(r, s)), 4) for n, m in was.items()}
    same({n: v for n, v in off.items() if v > 0.06}, {}, what + " (turned)")   # (a limb that's quite straight is within a degree or two)
    same({n: round((now[n].translation - m.translation).length / size, 6) for n, m in was.items() if (now[n].translation - m.translation).length > near * size}, {}, what)


def controls_to_pose_an_avatar():
    """Issue #822: a hand's or a foot's control takes its limb with it; back to its own bones and again in the pose it's in; and nothing's left."""
    posing = importlib.import_module(f"{NAME}.posing")
    _said, made = put_together("Assets/Kitsu/Kitsu.prefab")
    rig, body = made["Kitsu"], made["Body"]
    own = [b.name for b in rig.data.bones]
    limbs = posing.limbs_of(rig)
    same((list(limbs), limbs["Left arm"], limbs["Right leg"]),
         (["Left arm", "Right arm", "Left leg", "Right leg"], ("Upper Arm_L", "Lower Arm_L", "Hand_L"), ("Upper Leg_R", "Lower Leg_R", "Foot_R")))
    del rig[posing.HUMANS]
    same(posing.limbs_of(rig), limbs, "by their names, when Unity's settings aren't there")
    held, parts = {n: [c.name for c in rig.pose.bones[n].constraints] for n in own}, {o.name for o in bpy.data.objects}
    before = an_avatars_pose(rig, own)
    bpy.context.view_layer.objects.active = body   # (a part of it will do)
    assert panel.HOARD_PT_posing.poll(bpy.context)
    same((bpy.ops.hoard.add_controls(), bpy.context.mode, bpy.context.view_layer.objects.active), ({"FINISHED"}, "POSE", rig))
    still(rig, before, "nothing moves as they're added")
    kept, pose = posing.kept(rig), rig.pose.bones
    same((list(kept), [posing.follows(rig, k) for k in kept.values()]), (list(limbs), [1.0] * 4))
    same(bpy.ops.hoard.add_controls(), {"CANCELLED"}, "it has them")
    reach = {}
    for limb, k in kept.items():
        root, hold = pose[k["bones"][0]].matrix.translation, pose[k["hold"]]
        at = hold.matrix.copy()
        turn = Euler((0.3, 0.2, 0.4)).to_matrix().to_4x4()
        reach[limb] = Matrix.Translation(root.lerp(at.translation, 0.75)) @ turn @ at.to_3x3().normalized().to_4x4()
        hold.matrix = reach[limb]
    posed = an_avatars_pose(rig, own)
    forward = posing._forward(rig, limbs)
    for limb, k in kept.items():
        upper, lower, end = (posed[b] for b in k["bones"])
        long = k["far"]
        assert (end.translation - reach[limb].translation).length < 0.005 * long, f"{limb}: its end goes with its control"
        assert end.to_quaternion().rotation_difference(reach[limb].to_quaternion()).angle < 1e-2, f"{limb}: turned as it is"
        points = (lower.translation - (upper.translation + end.translation) / 2).dot(forward)
        assert points * (-1 if limb.endswith("arm") else 1) > 0.05 * long, f"{limb}: an elbow points back, and a knee forward"
    for limb in kept:
        same(bpy.ops.hoard.turn_limb(limb=limb, ik=False), {"FINISHED"})
    same([posing.follows(rig, k) for k in kept.values()], [0.0] * 4)
    still(rig, posed, "the pose it's in is kept")
    away = pose[kept["Left arm"]["hold"]]
    away.location.x += 0.3 / rig.scale.x
    still(rig, posed, "its control takes nothing with it now")
    pose["Upper Arm_L"].rotation_quaternion = Euler((0.2, 0.1, 0.3)).to_quaternion() @ pose["Upper Arm_L"].rotation_quaternion
    posed = an_avatars_pose(rig, own)
    bpy.context.scene.tool_settings.use_keyframe_insert_auto = True
    try:
        bpy.ops.hoard.turn_limb(limb="Left arm", ik=True)
    finally:
        bpy.context.scene.tool_settings.use_keyframe_insert_auto = False
    still(rig, posed, "and again")
    bpy.context.scene.frame_set(20)
    still(rig, posed, "keyframed, when Blender does that by itself")
    rig.animation_data.action = None
    same(bpy.ops.hoard.turn_limb(limb="Tail", ik=True), {"CANCELLED"})
    project = next(p for p in sending.projects() if p.name == "My Avatar")
    file = sending.send(bpy.context, project, "Assets/From Blender", "Posed", False, False)
    try:
        assert b"Hand_L" in file.read_bytes() and b"Hand IK" not in file.read_bytes(), "they aren't sent to Unity"
    finally:
        import shutil
        shutil.rmtree(file.parent, ignore_errors=True)
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "it stays in its pose once they're gone")
    same(([b.name for b in rig.data.bones], {n: [c.name for c in pose[n].constraints] for n in own}), (own, held), "and has only what it had")
    same((posing.KEPT in rig, [c.name for c in rig.data.collections if "Pose" in c.name], len(rig.animation_data.drivers), {o.name for o in bpy.data.objects} - parts), (False, [], 0, set()))
    same(bpy.ops.hoard.remove_controls(), {"CANCELLED"})
    bpy.context.view_layer.objects.active = None
    assert not panel.HOARD_PT_posing.poll(bpy.context) and not bpy.ops.hoard.add_controls.poll()


def one_with_controls():
    """A made-up avatar that has controls, one of its hands moved, in Object Mode. Its armature, and where its limbs' own bones are."""
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active = rig
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    bpy.ops.object.mode_set(mode="OBJECT")
    posing = importlib.import_module(f"{NAME}.posing")
    k = posing.kept(rig)["Left arm"]
    reach_up(rig, k, 0.5)
    return posing, rig, k["bones"]


def reach_up(rig, k, far):
    """Move a limb's control up, by this much of how long the limb is."""
    hold = rig.pose.bones[k["hold"]]
    hold.location += hold.bone.matrix_local.to_3x3().inverted() @ (Vector((0, 0, 1)) * k["far"] * far)
    bpy.context.view_layer.update()


def controls_of_one_thats_renamed_shared_or_at_rest():
    """Whatever's been done to it since, its controls work, and taking them away leaves it in its pose, and any other as it is."""
    posing, rig, own = one_with_controls()
    posed = an_avatars_pose(rig, own)
    for old, new in ((own[0], "Arm of mine"), ("Hand IK.L", "Paw"), ("Elbow aim.L", "Elbow")):
        rig.data.bones[old].name = new
    own[0] = "Arm of mine"
    posed = {own[0] if name not in own else name: at for name, at in posed.items()}
    k = posing.kept(rig)
    same((list(k), k["Left arm"]["bones"], k["Left arm"]["hold"], k["Left arm"]["aim"]), (["Left arm", "Right arm", "Left leg", "Right leg"], own, "Paw", "Elbow"))
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.ops.object.duplicate(linked=True)
    other = bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active = rig
    assert other != rig and other.data == rig.data
    still(other, posed, "it's in the same pose")
    for ik in (False, True, False):
        rig.data.pose_position = "REST"
        same(bpy.ops.hoard.turn_limb(limb="Left arm", ik=ik), {"FINISHED"})
        same(rig.data.pose_position, "POSE")
        still(rig, posed, "at rest, it still has its pose")
    same(bpy.ops.hoard.turn_limb(limb="Left arm", ik=True), {"FINISHED"})
    rig.data.pose_position = "REST"
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "without them")
    same([b.name for b in rig.data.bones if "hoard_control" in b], [])
    assert rig.data != other.data and len(posing.kept(other)) == 4, "the other has its own still"
    other.data.pose_position = "POSE"   # (it was left at rest, as you had it)
    still(other, posed, "in its pose")


def controls_of_one_thats_hidden():
    """Nothing's done by halves: it says so first, and it works once it's shown."""
    posing, rig, own = one_with_controls()
    posed = an_avatars_pose(rig, own)
    bones, constraints = [b.name for b in rig.data.bones], sum(len(b.constraints) for b in rig.pose.bones)
    layers, todo = [], [bpy.context.view_layer.layer_collection]
    while todo:
        layer = todo.pop()
        todo += layer.children
        layers += [layer] * (rig.name in layer.collection.objects)
    for hidden in ("hide_viewport", "exclude"):
        for layer in layers:
            setattr(layer, hidden, True)
        assert not posing.reachable(rig), hidden
        with bpy.context.temp_override(active_object=rig):
            for op, how in ((bpy.ops.hoard.turn_limb, {"limb": "Left arm", "ik": False}), (bpy.ops.hoard.remove_controls, {}), (bpy.ops.hoard.add_controls, {})):
                try:
                    said = op(**how)
                except RuntimeError as e:
                    said = {"CANCELLED"} if "while it's hidden" in str(e) else e
                same(said, {"CANCELLED"}, hidden)
        same(([b.name for b in rig.data.bones], sum(len(b.constraints) for b in rig.pose.bones), posing.follows(rig, posing.kept(rig)["Left arm"])), (bones, constraints, 1.0))
        for layer in layers:
            setattr(layer, hidden, False)
    bpy.context.view_layer.objects.active = rig
    rig.hide_set(True)
    assert posing.reachable(rig) and rig.hide_get(), "hidden by itself, it can be"
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "without them")


def controls_that_are_keyframed():
    """Turning a limb from one to the other, keyframed by itself, changes nothing on the frames before; and an animated limb goes on as it is."""
    posing, rig, own = one_with_controls()
    scene, k = bpy.context.scene, posing.kept(rig)["Left arm"]
    scene.frame_start, hold = 1, rig.pose.bones[k["hold"]]
    for frame, far in ((1, 0.0), (12, 0.3)):   # (its control is animated, and how far it follows that isn't)
        scene.frame_set(frame)
        reach_up(rig, k, -far)
        hold.keyframe_insert("location", frame=frame)

    def each():
        """Its pose on each frame."""
        out = {}
        for frame in range(1, 41):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            out[frame] = an_avatars_pose(rig, own)
        return out

    def unchanged(before, now, those, what):
        """These frames are as they were."""
        for frame in those:
            for name in own:
                a, b = before[frame][name], now[frame][name]
                assert (a.translation - b.translation).length < 1e-3 and a.to_quaternion().rotation_difference(b.to_quaternion()).angle < 2e-2, (what, frame, name)
    first = each()
    assert (first[1][own[2]].translation - first[12][own[2]].translation).length > 0.05, "it moves"
    scene.tool_settings.use_keyframe_insert_auto = True
    try:
        for frame, ik in ((20, False), (30, True), (35, False)):
            scene.frame_set(frame)
            same(bpy.ops.hoard.turn_limb(limb="Left arm", ik=ik), {"FINISHED"})
        scene.frame_set(1)
    finally:
        scene.tool_settings.use_keyframe_insert_auto = False
    unchanged(first, each(), range(1, 41), "in the same pose all through")
    follows = []
    for frame in (1, 19, 20, 29, 30, 34, 35, 40):
        scene.frame_set(frame)
        follows.append(posing.follows(rig, k))
    same(follows, [1.0, 1.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0], "all at once")
    scene.frame_set(25)
    was = an_avatars_pose(rig, own)
    for ik in (True, False, True):
        same(bpy.ops.hoard.turn_limb(limb="Left arm", ik=ik), {"FINISHED"})
        same(posing.follows(rig, k), float(ik), "it can be turned when it isn't keyframed by itself, until the frame changes")
        still(rig, was, "in its pose")
    scene.frame_set(26)
    same(posing.follows(rig, k), 0.0)
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    rig.animation_data_clear()
    for frame, angle in ((1, 0.0), (12, 0.6)):
        rig.pose.bones[own[0]].rotation_mode = "XYZ"
        rig.pose.bones[own[0]].rotation_euler = (angle, 0, 0)
        rig.pose.bones[own[0]].keyframe_insert("rotation_euler", frame=frame)
    first = each()
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    same([posing.follows(rig, k) for k in posing.kept(rig).values()], [0.0, 1.0, 1.0, 1.0], "the animated one goes on as it is")
    unchanged(first, each(), range(1, 41), "its own animation")


def every_control_keyframed_by_blenders_own_keying_set():
    """As the guide says: all that show selected, Blender's own set for a character's selected bones, and Auto Keying on to go from IK to FK. The arm changes at that
    frame and no sooner, nothing's keyframed on the bones that are put away but that arm's, by the change, and the pose of the rest stays when the controls go."""
    posing, rig, _ = one_with_controls()
    scene, pose, own = bpy.context.scene, rig.pose.bones, [b.name for b in rig.data.bones if posing.PART not in b]
    bpy.ops.object.mode_set(mode="POSE")
    window = bpy.context.window_manager.windows[0]
    area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
    hold = pose[posing.kept(rig)["Left arm"]["hold"]]

    def keyed(frame: int) -> None:
        """Everything that shows, on a frame."""
        scene.frame_set(frame)
        hold.location.z += 0.05
        bpy.context.view_layer.update()
        with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
            same(bpy.ops.pose.select_all(action="SELECT"), {"FINISHED"})
            same(bpy.ops.anim.keyframe_insert_by_name(type="WholeCharacterSelected"), {"FINISHED"})

    keyed(1)
    scene.frame_set(20)
    scene.tool_settings.use_keyframe_insert_auto = True
    try:
        same(bpy.ops.hoard.turn_limb(limb="Left arm", ik=False), {"FINISHED"})
    finally:
        scene.tool_settings.use_keyframe_insert_auto = False
    keyed(20)
    on = []
    for frame in (1, 10, 19, 20, 25):
        scene.frame_set(frame)
        on.append(hold[posing.IK])
    same(on, [1.0, 1.0, 1.0, 0.0, 0.0])
    keys = {curve.data_path for curve in importlib.import_module(f"{NAME}.animated").curves(rig)}
    assert len(keys) > 20 and any(path.endswith(f'["{importlib.import_module(f"{NAME}.riding").WITH}"]') for path in keys), keys
    arm = posing.kept(rig)["Left arm"]["bones"]
    same([name for name in own if any(f'"{name}"' in path for path in keys)], [name for name in own if name in arm])
    rest = [name for name in own if name not in {*arm, *(b.name for b in rig.data.bones[arm[0]].children_recursive)}]
    scene.frame_set(1)
    was = an_avatars_pose(rig, rest)
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    for frame in (20, 1):
        scene.frame_set(frame)
    still(rig, was, "the pose it was in")


def an_outfit_on_an_avatar_with_controls():
    """It goes on the avatar's own bones as ever, and moves as a control takes them."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active = rig
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    controls = {b.name for b in rig.data.bones if "hoard_helper" in b}
    k = posing.kept(rig)["Left arm"]
    hold = rig.pose.bones[k["hold"]]

    def sleeve(ob):
        """Where the corners of the part of the jacket on the upper arm show, in the armature."""
        bpy.context.view_layer.update()
        group, mesh = ob.vertex_groups["Upper Arm_L"].index, ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        those = [v.co for v, own in zip(mesh.data.vertices, ob.data.vertices) if any(g.group == group and g.weight > 0.5 for g in own.groups)]
        return [rig.matrix_world.inverted() @ ob.matrix_world @ v for v in those]
    jacket = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")}["Jacket"]
    same((jacket.find_armature(), {b.name for b in rig.data.bones} >= controls), (rig, True))
    same(sorted(g.name for g in jacket.vertex_groups if g.name in controls), [], "on the avatar's own bones")
    bone = rig.pose.bones["Upper Arm_L"]
    before, was = sleeve(jacket), bone.matrix.copy()
    hold.location += hold.bone.matrix_local.to_3x3().inverted() @ (Vector((0, 0, 1)) * k["far"] * 0.5)
    after = sleeve(jacket)
    assert max((b - a).length for a, b in zip(before, after)) > 0.02, (before, after)
    together(after, [bone.matrix @ was.inverted() @ v for v in before], "the sleeve goes with its arm")


def controls_for_the_body():
    """Its hips, spine, chest, neck and head get one chain of bones, each from its joint to the next, with a line to each shoulder and leg; its own
    bones there turn as those do, and are hidden. Move its hips, and its feet stay where they are."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active = rig
    own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
    whole = posing.body_of(rig)
    same(list(whole), ["Hips", "Spine", "Chest", "Neck", "Head", "LeftShoulder", "RightShoulder"])
    rig.show_in_front = False
    posing._hide(rig, "Neck", True)   # (hidden by you: it stays so)
    before = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    still(rig, before, "nothing moves as they're added")
    k, pose, bones = posing.body(rig), rig.pose.bones, rig.data.bones
    parts, hidden = k["parts"], lambda names: [posing._hidden(rig, n) for n in names]   # noqa: E731
    same(({part: own_ for part, (*_, own_) in parts.items()}, posing.follows(rig, k), rig.show_in_front), (whole, 1.0, True))
    for part, (control, _, its) in parts.items():
        assert (pose[control].head - pose[its].head).length < 1e-4 * size, f"{part}: its control begins at its joint"
    for first, then in zip(posing.TRUNK, ("Spine", "Chest", "Chest", "Neck", "Head")):
        first, then = bones[parts.get(first, parts["Chest"])[0]], bones[parts[then][0]]
        if first != then:
            # (with a joint between them, where the back can bend: Blender's Auto IK goes from bone to bone as far as they join)
            joint = then.parent if "joint" in str(then.parent.get(posing.PART)) else None
            same((then.use_connect, (first.tail_local - then.head_local).length < 1e-3 * size, first in (then.parent, *then.parent_recursive)), (True, True, True), "each joins the next")
            assert joint is None or joint.length < 0.01 * first.length, f"{joint} isn't seen"
    ends = sorted([round(v, 3) for v in bones[line].tail_local] for line in k["lines"])
    joints = sorted([round(v, 3) for v in bones[b].head_local] for b in ("Shoulder_L", "Shoulder_R", "Upper Leg_L", "Upper Leg_R"))
    assert len(ends) == 4 and all((Vector(a) - Vector(b)).length < 5e-3 * size for a, b in zip(ends, joints)), (ends, joints)
    same(bpy.ops.hoard.turn_limb(limb="Head", ik=False), {"FINISHED"})   # (its neck and head are turned by those too, and not by its ring)
    still(rig, before, "still")
    same((hidden(whole.values()), hidden(c for c, *_ in parts.values()), all(bones[line].hide_select for line in k["lines"])), ([True] * 7, [False] * 7, True))
    # its hips down, bent forward, and its head to one side
    feet = {n: pose[n].matrix.copy() for n in ("Foot_L", "Foot_R")}
    hips = pose[k["hold"]]
    hips.location += hips.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, -0.1 * size))
    for part, angles in {"Spine": (0.3, 0, 0), "Chest": (0.2, 0.3, 0), "Head": (0, 0.4, 0.2), "LeftShoulder": (0.2, 0, 0)}.items():
        pose[parts[part][0]].rotation_quaternion = Euler(angles).to_quaternion()
    posed = an_avatars_pose(rig, own)
    assert posed["Hips"].translation.z < before["Hips"].translation.z - 0.09 * size and posed["Head"].to_quaternion().rotation_difference(before["Head"].to_quaternion()).angle > 0.3
    for n, was in feet.items():
        assert (posed[n].translation - was.translation).length < 1e-2 * size, f"{n} stays where it is"
    for part, (control, _, its) in parts.items():
        assert (pose[control].head - pose[its].head).length < 1e-3 * size, f"{part}: its joint still meets its control's"
    # to its own bones and back
    same((bpy.ops.hoard.turn_body(on=False), posing.follows(rig, k)), ({"FINISHED"}, 0.0))
    still(rig, posed, "the pose it's in is kept")
    same((hidden(whole.values()), hidden(c for c, *_ in parts.values())), ([n == "Neck" for n in whole.values()], [True] * 7), "its own are shown, and not the controls")
    hips.location.x += size
    still(rig, posed, "its controls take nothing with them now")
    pose["Spine"].rotation_quaternion = Euler((0.1, 0.2, 0.1)).to_quaternion() @ pose["Spine"].rotation_quaternion
    pose["Hips"].location.x += 0.05 * size
    posed = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.turn_body(on=True), {"FINISHED"})
    still(rig, posed, "and again")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "it stays in its pose once they're gone")
    same(([b.name for b in rig.data.bones], [n for n in own if posing._hidden(rig, n)], rig.show_in_front, posing.body(rig)), (own, ["Neck"], False, {}))
    same(bpy.ops.hoard.turn_body(on=True), {"CANCELLED"})


def a_back_of_one_bone():
    """An avatar with one bone between its hips and its neck: it still gets the ring, that turns it."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    bones = rig.data.edit_bones
    for bone in [b for b in bones if b.parent and b.parent.name == "Chest"]:
        bone.use_connect, bone.parent = False, bones["Spine"]
    bones.remove(bones["Chest"])
    bpy.ops.object.mode_set(mode="OBJECT")
    own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
    before = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    still(rig, before, "nothing moves as they're added")
    k, pose = posing.body(rig), rig.pose.bones
    same("Chest" in k["parts"], False)
    ring = pose[k["reach"]]
    ring.matrix = Matrix.Translation(Vector((0.3, 0, -0.1)) * (pose["Neck"].head - pose["Spine"].head).length) @ ring.matrix
    now = an_avatars_pose(rig, own)
    assert now["Neck"].to_quaternion().rotation_difference(before["Neck"].to_quaternion()).angle > 0.1, "it turns to the ring"
    assert (now["Hips"].translation - before["Hips"].translation).length < 1e-3 * size


def a_held_bone_goes_as_far_as_what_holds_it():
    """However it's turned and sized by hand: moved a tenth, it moves a tenth, the same way."""
    constraining = importlib.import_module(f"{NAME}.constraining")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    pose, name = rig.pose.bones, "Upper Arm_L"
    pose["Chest"].rotation_mode = pose[name].rotation_mode = "XYZ"
    pose["Chest"].rotation_euler = (0.2, 0.1, 0.3)
    bpy.context.view_layer.update()
    holder = constraining.Holder(bpy.context, None, {}, set(), rig, Matrix())
    owner = (rig, name)
    _, beside = holder.instead(owner, rig.matrix_world @ pose[name].matrix)
    holder.ways[owner] = {"moves", "turns", "sizes"}
    holder.run([])
    where = lambda n: (bpy.context.view_layer.update(), pose[n].matrix.copy())[1]   # noqa: E731
    first = where(name)
    pose[name].scale, pose[name].rotation_euler = (1.5, 1.5, 1.5), (0.4, 1.1, -0.6)
    mine, other = where(name), where(beside)
    assert mine.to_quaternion().rotation_difference(first.to_quaternion()).angle > 0.5 and abs(mine.to_scale().x - 1.5 * first.to_scale().x) < 1e-4
    way = Vector((0.1, 0.05, -0.02))
    pose[beside].matrix = Matrix.Translation(way) @ other
    now = where(name)
    assert (now.translation - mine.translation - way).length < 1e-4, f"{now.translation - mine.translation} for {way}"
    assert now.to_quaternion().rotation_difference(mine.to_quaternion()).angle < 1e-3
    pose[beside].matrix = other @ Matrix.Rotation(0.5, 4, "Y") @ Matrix.Scale(2, 4)
    now = where(name)
    assert (now.translation - mine.translation).length < 1e-4 and abs(now.to_scale().x - 2 * mine.to_scale().x) < 1e-3, f"{now.to_scale()} {mine.to_scale()}"
    assert abs(now.to_quaternion().rotation_difference(mine.to_quaternion()).angle - 0.5) < 1e-3


def a_back_that_bends():
    """The ring at its chest: move it, and its back bends from its hips up, its head and shoulders with it. Its back's bones still turn on top."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active = rig
    own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
    before = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    still(rig, before, "nothing moves as they're added")
    k, pose = posing.body(rig), rig.pose.bones
    parts, ring = k["parts"], pose[k["reach"]]
    chest, neck = pose[parts["Chest"][0]], pose["Neck"]
    same((ring.name, ring.custom_shape_transform.name, posing._hidden(rig, ring.name)), ("Chest IK", "Chest IK (shown)", False))   # (drawn round the chest, and on with your mouse past that)
    assert (ring.head - neck.head).length < 1e-4 * size, "it's where its chest ends"

    def to(way):
        """Move the ring this far, in the armature."""
        ring.matrix = Matrix.Translation(way) @ ring.matrix
        bpy.context.view_layer.update()
    whole = (neck.head - pose["Spine"].head).length
    for way in (Vector((0.3, 0, -0.15)), Vector((-0.5, 0.3, -0.3)), Vector((0, -0.4, -0.2))):
        to(way * whole)
        assert (neck.head - ring.head).length < 0.01 * whole, f"its back bends to it: {(neck.head - ring.head).length / whole}"
        now = an_avatars_pose(rig, own)
        for n in ("Hips", "Foot_L", "Foot_R"):
            assert (now[n].translation - before[n].translation).length < 1e-2 * size, f"{n} stays where it is"
        for n in ("Head", "Shoulder_L", "Shoulder_R"):
            [there] = [now["Chest"] @ before["Chest"].inverted() @ before[n].translation]
            assert (now[n].translation - there).length < 2e-3 * size and (now[n].translation - before[n].translation).length > 0.1 * whole, f"{n} goes with its chest"
        for part, (control, _, its) in parts.items():
            assert (pose[control].head - pose[its].head).length < 1e-3 * size, f"{part}: its joint still meets its control's"
        ring.location = (0, 0, 0)
        still(rig, before, "back where it was")
    # bent, and its back's own controls turned on top: that much, whichever way it's bent
    to(Vector((0.3, 0, -0.15)) * whole)
    bent = pose["Chest"].matrix.to_quaternion()
    mine = Euler((0.1, 0.5, 0.2)).to_quaternion()
    chest.rotation_quaternion = mine
    posed = an_avatars_pose(rig, own)
    turned = posed["Chest"].to_quaternion() @ bent.inverted()
    assert abs(turned.angle - mine.angle) < 1e-3, (turned.angle, mine.angle)
    pose[parts["Spine"][0]].rotation_quaternion = Euler((0.2, 0, 0.1)).to_quaternion()
    posed = an_avatars_pose(rig, own)
    # its hips take all of it with them
    hips = pose[k["hold"]]
    hips.location.x += 0.1 * size
    now = an_avatars_pose(rig, own)
    together([now["Neck"].translation - now["Hips"].translation], [posed["Neck"].translation - posed["Hips"].translation], "it goes with its hips")
    hips.location.x -= 0.1 * size
    # to its own bones, keyframed by itself, and back
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_set(10)
    scene.tool_settings.use_keyframe_insert_auto = True
    try:
        for frame, on in ((10, False), (20, True)):
            scene.frame_set(frame)
            same(bpy.ops.hoard.turn_body(on=on), {"FINISHED"})
            still(rig, posed, "the pose it's in is kept")
            same(posing._hidden(rig, ring.name), not on)
    finally:
        scene.tool_settings.use_keyframe_insert_auto = False
    for frame in (1, 9, 10, 15, 19, 20, 30):
        scene.frame_set(frame)
        still(rig, posed, f"and on frame {frame}")
    assert (ring.head - neck.head).length < 1e-3 * whole, "it's where its chest ends now"
    same([round(pose[parts[part][0]].matrix_basis.to_quaternion().angle, 3) for part in ("Spine", "Chest")], [0, 0], "and it's the ring that bends its back")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "without them")
    same([b.name for b in rig.data.bones], own)


def controls_for_the_body_that_are_keyframed():
    """From its controls to its own bones, keyframed by itself: nothing changes on the frames before. And one that's animated goes on as it is."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active, scene = rig, bpy.context.scene
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    k, own, scene.frame_start = posing.body(rig), ["Hips", "Spine", "Chest", "Head", "Hand_L", "Foot_L"], 1
    hips = rig.pose.bones[k["hold"]]
    for frame, down in ((1, 0.0), (12, 0.15)):
        hips.location.y = -down
        hips.keyframe_insert("location", frame=frame)

    def each():
        """Its pose on each frame."""
        out = {}
        for frame in range(1, 31):
            scene.frame_set(frame)
            out[frame] = an_avatars_pose(rig, own)
        return out

    def unchanged(before, now):
        """On every frame."""
        for frame, poses in before.items():
            for name, a in poses.items():
                b = now[frame][name]
                assert (a.translation - b.translation).length < 2e-3 and a.to_quaternion().rotation_difference(b.to_quaternion()).angle < 2e-2, (frame, name)
    first = each()
    assert (first[1]["Hips"].translation - first[12]["Hips"].translation).length > 0.1, "it moves"
    scene.tool_settings.use_keyframe_insert_auto = True
    try:
        for frame, on in ((15, False), (22, True)):
            scene.frame_set(frame)
            same(bpy.ops.hoard.turn_body(on=on), {"FINISHED"})
    finally:
        scene.tool_settings.use_keyframe_insert_auto = False
    unchanged(first, each())
    follows = []
    for frame in (1, 14, 15, 21, 22, 30):
        scene.frame_set(frame)
        follows.append(posing.follows(rig, k))
    same(follows, [1.0, 1.0, 0.0, 0.0, 1.0, 1.0], "all at once")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    rig.animation_data_clear()
    for frame, angle in ((1, 0.0), (12, 0.6)):
        rig.pose.bones["Chest"].rotation_mode = "XYZ"
        rig.pose.bones["Chest"].rotation_euler = (angle, 0, 0)
        rig.pose.bones["Chest"].keyframe_insert("rotation_euler", frame=frame)
    first = each()
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    same((posing.follows(rig, posing.body(rig)), posing._hidden(rig, "Chest")), (0.0, False), "the animated one goes on as it is")
    unchanged(first, each())


def with_a_tail(rig, many=5, behind="Hips", called="Tail {}"):
    """Give an avatar a tail that's quite straight, back and a little down, its own bones short and pointing up. Their names, first to last."""
    size, rest = max(rig.dimensions) / max(abs(v) for v in rig.scale), rig.data.bones[behind].matrix_local.translation.copy()
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    above, names = rig.data.edit_bones[behind], []
    for n in range(many):
        bone = rig.data.edit_bones.new(called.format(n + 1))
        bone.head = rest + Vector((0, 0.1, -0.02)) * size * (n + 1)
        bone.tail, bone.parent = bone.head + (Vector((0, 0, 0.02)) if n < many - 1 else Vector((0, 0.1, -0.02))) * size, above
        above = bone
        names.append(bone.name)
    bpy.ops.object.mode_set(mode="OBJECT")
    return names


def controls_for_a_tail():
    """Issue #834: its tip's control takes the tail with it, and goes where the hips do; bone by bone and again in the pose it's in; nothing's left."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    its = with_a_tail(rig)
    own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
    same(posing.tails_of(rig), [(its[0], its)])
    before = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    still(rig, before, "nothing moves as they're added")
    (tail, k), = posing.tails(rig).items()
    pose, bones = rig.pose.bones, rig.data.bones
    same((tail, k["bones"], posing.follows(rig, k), pose[k["hold"]]["Goes With"], len(posing.body(rig)["lines"])), ("Tail", its, 1.0, 2, 5))
    for first, then in zip(k["bend"], k["bend"][1:]):
        same((bones[then].parent.name, bones[then].use_connect), (first, True), "each joins the next")
    hold, tip = pose[k["hold"]], lambda: pose[k["bend"][-1]].tail
    joints = lambda: [pose[b].head.copy() for b in its]   # noqa: E731

    def to(place):
        """Its control there."""
        hold.matrix = Matrix.Translation(place)
        bpy.context.view_layer.update()
    root, end = joints()[0], hold.head.copy()
    assert (tip() - end).length < 1e-3 * size
    to(root.lerp(end, 0.6))   # (straight towards where it begins)
    middle = joints()[len(its) // 2]
    assert (tip() - hold.head).length < 5e-3 * size and middle.z > root.lerp(end, 0.3).z + 0.05 * size, (tip(), hold.head, middle)
    to(root + Vector((0.2, 0.2, 0.15)) * size)
    assert (tip() - hold.head).length < 5e-3 * size, (tip(), hold.head)
    for bone, bent in zip(its, k["bend"]):
        assert (pose[bone].head - pose[bent].head).length < 1e-3 * size, f"{bone} goes with it"
    still(rig, {n: m for n, m in before.items() if n not in its}, "and nothing else")
    hips, there, was = pose[posing.body(rig)["hold"]], hold.head - pose[its[0]].head, pose["Hips"].head.copy()
    hips.location.x += 0.2 * size
    bpy.context.view_layer.update()
    assert (pose["Hips"].head - was).length > 0.1 * size and (hold.head - pose[its[0]].head - there).length < 1e-3 * size, "the hips take it with them"
    # bone by bone, and back
    posed = an_avatars_pose(rig, own)
    same((bpy.ops.hoard.turn_limb(limb=tail, ik=False), posing.follows(rig, k)), ({"FINISHED"}, 0.0))
    still(rig, posed, "the pose it's in is kept")
    to(root)
    still(rig, posed, "its control takes nothing with it now")
    for bone, angles in ((its[1], (0.3, 0.2, 0.1)), (its[3], (-0.2, 0.4, 0.3))):
        pose[bone].rotation_mode = "QUATERNION"
        pose[bone].rotation_quaternion = pose[bone].rotation_quaternion @ Euler(angles).to_quaternion()
    posed = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.turn_limb(limb=tail, ik=True), {"FINISHED"})
    still(rig, posed, "and again")
    same(bpy.ops.hoard.turn_limb(limb="Tail 2", ik=True), {"CANCELLED"})
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "it stays in its pose once they're gone")
    same(([b.name for b in rig.data.bones], posing.tails(rig)), (own, {}))


def a_tail_that_curls():
    """One control at its base curls it, its bones are turned on top of that, and Blender's Auto IK pulls them so; its tip and its bones go with the hips as
    far as you say."""
    posing, riding = (importlib.import_module(f"{NAME}.{n}") for n in ("posing", "riding"))
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    its = with_a_tail(rig)
    own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
    before = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    still(rig, before, "nothing moves as it's added")
    pose, k = rig.pose.bones, posing.tails(rig)["Tail"]
    curl, links = pose[k["curl"]], [control for control, _ in k["fk"]]
    same((curl.name, posing.lacking(rig), posing._hidden(rig, curl.name)), ("Tail curl", False, True), "it's for its joined bones")
    same(bpy.ops.hoard.turn_limb(limb="Tail", ik=False), {"FINISHED"})
    still(rig, before, "on FK")
    same(posing._hidden(rig, curl.name), False)
    before = an_avatars_pose(rig, own)
    curl.rotation_euler = (radians(25), 0, 0)
    bpy.context.view_layer.update()
    turned = [degrees(turn_of(pose[bone].matrix, before[bone])) for bone in its]
    for n, far in enumerate(turned, 1):
        assert abs(far - 50 * n / len(its)) < 1, f"each turns by its part, and the last twice as far as the curl: {turned}"
    assert pose[its[-1]].head.z > before[its[-1]].translation.z + 0.05 * size, "it goes up"
    still(rig, {n: m for n, m in before.items() if n not in its}, "and nothing else", 1e-5)
    pose[links[2]].rotation_quaternion = Euler((0, 0, 0.3)).to_quaternion()
    picked(rig, links[-1])
    rig.pose.use_auto_ik = True
    off, far = pulled(rig, links[-1], Vector((0.03, -0.05, 0.04)) * size)
    assert off < 0.05 * far, f"it goes where it's pulled: {off / far}"
    assert abs(degrees(curl.rotation_euler.x) - 25) < 1e-3, "and its curl stays"
    rig.pose.use_auto_ik = False
    # on to its tip's ball and back, curled; and whatever it goes with
    now = an_avatars_pose(rig, own)
    for ik in (True, False, True):
        same(bpy.ops.hoard.turn_limb(limb="Tail", ik=ik), {"FINISHED"})
        still(rig, now, f"in its pose: {ik}")
    hold, move = pose[k["hold"]], pose[posing.body(rig)["move"]]
    same((list(riding.controls(rig)[hold.name]), hold[riding.WITH]), ([riding.NOTHING, riding.FLOOR, riding.HIPS], riding.HIPS))
    picked(rig, hold.name)
    now, was = an_avatars_pose(rig, own), hold.head.copy()
    same(bpy.ops.hoard.go_with(to=riding.FLOOR), {"FINISHED"})
    still(rig, now, "nothing moves", 1e-4)
    move.location.x += 0.03 * size
    bpy.context.view_layer.update()
    assert (hold.head - was).length < 1e-5 * size < (pose[its[0]].head - now[its[0]].translation).length, "its tip stays as the hips go"
    move.location.x -= 0.03 * size
    same(bpy.ops.hoard.turn_limb(limb="Tail", ik=False), {"FINISHED"})
    now = an_avatars_pose(rig, own)
    same(round(pose[links[0]][posing.ALONG], 3), 1.0)
    move.rotation_mode = "XYZ"
    for along, want in ((1.0, 20), (0.5, 10), (0.0, 0)):
        pose[links[0]][posing.ALONG] = along
        move.rotation_euler = (0, 0, 0.0)
        turn_ring(move, 20)
        rig.update_tag()
        bpy.context.view_layer.update()
        turned = degrees(turn_of(pose[its[-1]].matrix, now[its[-1]]))
        assert abs(turned - want) < 0.5, f"it turns with the hips by {along}: {turned}"
    move.rotation_euler = (0, 0, 0)
    now = an_avatars_pose(rig, own)
    # what's deleted comes back
    bpy.ops.object.mode_set(mode="EDIT")
    rig.data.edit_bones.remove(rig.data.edit_bones["Tail FK 3 (turn)"])
    bpy.ops.object.mode_set(mode="OBJECT")
    same((posing.lacking(rig), bpy.ops.hoard.add_controls(), posing.lacking(rig)), (True, {"FINISHED"}, False))
    same([rig.data.bones[bone].use_connect for bone in links], [True] * 5, "they still join up")
    now = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, now, "it stays so", 1e-4)
    same([b.name for b in rig.data.bones], own)


def controls_for_a_tail_that_are_keyframed():
    """From its control to its own bones, keyframed by itself: nothing changes on any frame. And one that's animated goes on as it is."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig, scene = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"], bpy.context.scene
    its, scene.frame_start, size = with_a_tail(rig), 1, max(rig.dimensions) / max(rig.scale)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    k = posing.tails(rig)["Tail"]
    hold = rig.pose.bones[k["hold"]]
    begins = hold.location.copy()
    for frame, by in ((1, (0, 0, 0)), (12, (0.15, -0.2, 0.2))):
        hold.location = begins + Vector(by) * size
        hold.keyframe_insert("location", frame=frame)

    def each():
        """Where its joints are on each frame."""
        out = []
        for frame in range(1, 31):
            scene.frame_set(frame)
            out.append([rig.pose.bones[b].head.copy() for b in its])
        return out

    def furthest(before, now):
        """How far one is from where it was."""
        return max((a - b).length for x, y in zip(before, now) for a, b in zip(x, y)) / size
    first = each()
    assert furthest(first[:1], first[11:12]) > 0.05, "it moves"
    scene.tool_settings.use_keyframe_insert_auto = True
    try:
        for frame, ik in ((15, False), (22, True)):
            scene.frame_set(frame)
            same(bpy.ops.hoard.turn_limb(limb="Tail", ik=ik), {"FINISHED"})
    finally:
        scene.tool_settings.use_keyframe_insert_auto = False
    assert furthest(first, each()) < 5e-3, furthest(first, each())
    follows = []
    for frame in (1, 14, 15, 21, 22, 30):
        scene.frame_set(frame)
        follows.append(posing.follows(rig, k))
    same(follows, [1.0, 1.0, 0.0, 0.0, 1.0, 1.0], "all at once")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    rig.animation_data_clear()
    for frame, angle in ((1, 0.0), (12, 0.6)):
        rig.pose.bones[its[1]].rotation_mode = "XYZ"
        rig.pose.bones[its[1]].rotation_euler = (angle, 0, 0)
        rig.pose.bones[its[1]].keyframe_insert("rotation_euler", frame=frame)
    first = each()
    same((bpy.ops.hoard.add_controls(), posing.follows(rig, posing.tails(rig)["Tail"])), ({"FINISHED"}, 0.0), "the animated one goes on as it is")
    assert furthest(first, each()) < 1e-4


def whose_tail_it_is():
    """What's on the hips and called a tail, and what goes on from it; never a ponytail, or a coat's; and each of several. One has its own control."""
    posing = importlib.import_module(f"{NAME}.posing")
    body = (("Hips", ""), ("Spine", "Hips"), ("Head", "Spine"), ("Left leg", "Hips"), ("Left knee", "Left leg"), ("Left foot", "Left knee"))
    row = lambda above, *names: tuple(zip(names, (above, *names)))   # noqa: E731
    tails = lambda *more: posing._tails(body + tuple(b for one in more for b in one), "{}")   # noqa: E731
    same(tails(row("Hips", "TailRoot", "Tail.001", "Tail.002"), row("Tail.001", "Tail ring"), row("Head", "Tail_hair_1", "Tail_hair_2"), row("Spine", "Tail tie", "Tail tie 2"),
               row("Hips", "Coat tail 1", "Coat tail 2"), row("Hips", "Tailored belt", "Buckle")), (("TailRoot", "Tail.001", "Tail.002"),))
    same(tails(row("Hips", "しっぽ", "Bone", "Bone.001"), row("Bone", "Fluff")), (("しっぽ", "Bone", "Bone.001"),), "what goes on from it, whatever it's called")
    same(tails(row("Hips", "Tails", "Tail A1", "Tail A2", "Tail A3"), row("Tails", "Tail B1", "Tail B2", "Tail B3")),
         (("Tail A1", "Tail A2", "Tail A3"), ("Tail B1", "Tail B2", "Tail B3")), "each of them")
    same((posing._tails(row("", "Tail", "Tail 2", "Tail 3"), "{}"), tails(row("", "Tail", "Tail 2"))), ((), ()), "only an avatar's own")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    both = [with_a_tail(rig, 3), with_a_tail(rig, 4, "Upper Leg_L", "Tail b{}")]
    same((bpy.ops.hoard.add_controls(), list(posing.tails(rig)), sorted(k["bones"] for k in posing.tails(rig).values())), ({"FINISHED"}, ["Tail", "Tail 2"], both))
    same(sorted(b.name for b in rig.data.bones if b.name.startswith("Tail IK") and "(" not in b.name), ["Tail IK", "Tail IK.001"])
    same((bpy.ops.hoard.turn_limb(limb="Tail 2", ik=False), [posing.follows(rig, k) for k in posing.tails(rig).values()]), ({"FINISHED"}, [1.0, 0.0]))
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})


def controls_from_before_there_were_any_for_the_body():
    """One given its controls by an older Hoard for Blender can have the body's and the tail's too, and keeps those it has."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    with_a_tail(rig)
    whole, posing.body_of = (posing.body_of, posing.tails_of), lambda rig: {}
    more, posing._complete = posing._complete, lambda *_: None
    posing.tails_of = lambda rig: []
    try:
        same((posing.lacking(rig), bpy.ops.hoard.add_controls(), bpy.ops.hoard.add_controls(), posing.body(rig), len(posing.kept(rig))), (False, {"FINISHED"}, {"FINISHED"}, {}, 4))
    finally:
        posing.body_of, posing.tails_of = whole
    assert posing.lacking(rig)
    k = posing.kept(rig)
    same([posing.way_of(rig, one) for one in k.values()], ["IK"] * 4)
    reach_up(rig, k["Left arm"], 0.4)
    own = [b.name for b in rig.data.bones if "hoard_helper" not in b]
    posed = an_avatars_pose(rig, own)
    same((bpy.ops.hoard.add_controls(), posing.kept(rig), len(posing.body(rig)["parts"]), list(posing.tails(rig)), posing.lacking(rig)), ({"FINISHED"}, k, 7, ["Tail"], True))
    still(rig, posed, "in its pose")
    posing._complete = more
    pose = rig.pose.bones
    pose[posing.body(rig)["parts"]["Spine"][0]].rotation_quaternion = Euler((0.3, 0.1, 0)).to_quaternion()
    posed = an_avatars_pose(rig, own)
    same((posing.body(rig)["reach"], posing.lacking(rig), bpy.ops.hoard.add_controls(), posing.body(rig)["reach"], posing.lacking(rig)), (None, True, {"FINISHED"}, "Chest IK", False), "one from 0.12")
    same((posing.body(rig)["move"], posing.head(rig)["hold"], [len(one["fk"]) for one in (*posing.kept(rig).values(), *posing.tails(rig).values())]), ("Hips IK", "Head IK", [3, 3, 3, 3, 5]))
    still(rig, posed, "in its pose, though its back's turned")
    same(bpy.ops.hoard.add_controls(), {"CANCELLED"}, "it has them all")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "without them")


def picked(rig, name):
    """One bone selected in Pose Mode, and no other."""
    if bpy.context.mode != "POSE":
        bpy.ops.object.mode_set(mode="POSE")
    for bone in rig.pose.bones:
        on = bone if hasattr(bone, "select") else bone.bone   # (its own in Blender 5)
        on.select = bone.name == name
    rig.data.bones.active = rig.data.bones[name]


def pulled(rig, name, way):
    """Move a bone as G does, in the armature's own axes. How far from there its end is then, and how far that was to go."""
    picked(rig, name)
    bpy.context.view_layer.update()
    bone, way = rig.pose.bones[name], rig.matrix_world.to_3x3() @ way
    was = rig.matrix_world @ bone.tail
    same(bpy.ops.transform.translate(value=way), {"FINISHED"})
    bpy.context.view_layer.update()
    return (rig.matrix_world @ bone.tail - was - way).length, way.length


def with_hair_from_0_19(rig):
    """Give an avatar three bones of hair, and the controls 0.19 gave hair, as it did: a pin at its base that curls it, and a circle round each to turn. (the
    pin, the circles, its own bones)."""
    assembling, posing = (importlib.import_module(f"{NAME}.{n}") for n in ("assembling", "posing"))
    at, along, own = rig.data.bones["Head"].matrix_local, Matrix.Translation((0, 0.1, 0)), []
    for n in range(3):
        at = at @ along
        own.append((f"Hair {n + 1}", own[-1][0] if own else "Head", at.copy(), 0.1, False))
    assembling.grow(bpy.context, rig, own)
    own, rest = [name for name, *_ in own], [place for _, _, place, *_ in own]
    new, marks, inside = [("Hair 1 curl", "Head", rest[0], 0.1, False), ("Hair 1 curl (bend)", "Head", rest[0], 0.05, False)], {"Hair 1 curl": "curl", "Hair 1 curl (bend)": "bend"}, "Head"
    for n, (name, place) in enumerate(zip(own, rest)):
        new += [(f"{name} FK (turn)", inside, place, 0.01, False), (f"{name} FK", f"{name} FK (turn)", place, 0.09, False)]
        marks |= {f"{name} FK (turn)": f"turn {n}", f"{name} FK": f"fk {n}"}
        inside = f"{name} FK"
    assembling.grow(bpy.context, rig, new)
    if posing.KEPT not in rig:
        rig[posing.KEPT] = '{"front": false}'
    links = [f"{name} FK" for name in own]
    posing._marked(rig, {f"{posing.CONTROLS}: Strands": ["Hair 1 curl", *links], posing.WORKINGS: [name for name in marks if name not in ("Hair 1 curl", *links)]}, {name: f"Strand 1|{what}" for name, what in marks.items()})

    def copies(bone, other, name, mix="REPLACE"):
        """One bone turns as another."""
        made = rig.pose.bones[bone].constraints.new("COPY_ROTATION")
        made.name, made.target, made.subtarget, made.mix_mode, made.owner_space, made.target_space = name, rig, other, mix, "LOCAL", "LOCAL_OWNER_ORIENT"
    copies("Hair 1 curl (bend)", "Hair 1 curl", posing.TAKES)
    for name in own:
        copies(f"{name} FK (turn)", "Hair 1 curl (bend)", posing.TAKES)
        copies(name, f"{name} FK (turn)", posing.MARK + " (curl)")
        copies(name, f"{name} FK", posing.MARK + " (turn)", "AFTER")
        posing._stand_in(rig, name, f"{name} FK", True)
    rig.pose.bones["Hair 1 curl"].rotation_mode = "XYZ"
    bpy.context.view_layer.update()
    return "Hair 1 curl", links, own


def controls_for_hair_from_0_19():
    """Hoard gives hair none any more. One that has them from 0.19 goes on moving by them, can have the rest of its own, and loses them all together."""
    for first in (False, True):   # (the hair's first, or the body's)
        bpy.ops.wm.read_homefile(use_empty=True)
        posing = importlib.import_module(f"{NAME}.posing")
        rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
        bpy.context.view_layer.objects.active = rig
        if first:
            same(bpy.ops.hoard.add_controls(), {"FINISHED"})
        pin, links, hair = with_hair_from_0_19(rig)
        own, sets = [b.name for b in rig.data.bones if posing.PART not in b], {c.name for c in rig.data.collections if "Pose Controls" not in c.name}
        straight = an_avatars_pose(rig, own)
        rig.pose.bones[pin].rotation_euler.x, rig.pose.bones[links[1]].rotation_quaternion = 0.4, Euler((0, 0.3, 0.1)).to_quaternion()
        posed = an_avatars_pose(rig, own)
        assert degrees(turn_of(posed[hair[-1]], straight[hair[-1]])) > 40, "it curls"
        if not first:
            same((posing.lacking(rig), bpy.ops.hoard.add_controls(), len(posing.kept(rig))), (True, {"FINISHED"}, 4))
            still(rig, posed, "with the rest of its controls")
        same((posing.lacking(rig), len(rig.data.collections["Pose Controls: Strands"].bones), [posing._hidden(rig, name) for name in hair]), (False, 4, [True] * 3))
        same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
        still(rig, posed, "without them")
        same(([b.name for b in rig.data.bones], {c.name for c in rig.data.collections}, [b.name for b in rig.pose.bones if b.constraints], [posing._hidden(rig, name) for name in hair]), (own, sets, [], [False] * 3))


def those_that_show(rig, own):
    """Which of these bones of an armature show in the view."""
    posing = importlib.import_module(f"{NAME}.posing")
    shows = lambda there: getattr(there, "is_visible_effectively", there.is_visible)   # noqa: E731
    return {name for name in own if not posing._hidden(rig, name) and (not rig.data.bones[name].collections or any(shows(there) for there in rig.data.bones[name].collections))}


def an_avatars_other_bones_are_put_away():
    """Once it has controls only those show, and its own bones in a part whose controls are off. All that showed before shows again when you ask for it, and
    when the controls go; what was hidden stays so."""
    posing, clearing = (importlib.import_module(f"{NAME}.{n}") for n in ("posing", "clearing"))
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    with_hands_and_feet(rig, 1)
    importlib.import_module(f"{NAME}.assembling").grow(bpy.context, rig, [(name, "Head", rig.data.bones["Head"].matrix_local, 0.1, False) for name in ("Fringe", "Hat", "Pin")])
    for name, bones, shows in (("Hats", ["Hat"], True), ("Pins", ["Pin"], False)):   # (and the fringe is in none)
        there = rig.data.collections.new(name)
        there.is_visible = shows
        for bone in bones:
            there.assign(rig.data.bones[bone])
    own = [b.name for b in rig.data.bones]
    before, sets = those_that_show(rig, own), {c.name: c.is_visible for c in rig.data.collections}
    assert {"Fringe", "Hat", "Hips"} <= before and "Pin" not in before
    bpy.context.view_layer.objects.active = rig
    same((bpy.ops.hoard.add_controls(), those_that_show(rig, own)), ({"FINISHED"}, set()))
    controls = [b.name for b in rig.data.bones if posing.PART in b]
    assert len(those_that_show(rig, controls)) > 20, "and its controls do"
    limb = lambda whose: {*posing.kept(rig)[whose]["bones"], *(["Toes_R"] if whose == "Right leg" else [])}   # noqa: E731
    for turn, back, those in (((lambda: bpy.ops.hoard.turn_limb(limb="Left arm", off=True)), (lambda: bpy.ops.hoard.turn_limb(limb="Left arm", ik=True)), limb("Left arm")),
                              ((lambda: bpy.ops.hoard.turn_body(on=False)), (lambda: bpy.ops.hoard.turn_body(on=True)), {k for *_, k in posing.body(rig)["parts"].values()}),
                              ((lambda: bpy.ops.hoard.turn_fingers(limb="Left arm", on=False)), (lambda: bpy.ops.hoard.turn_fingers(limb="Left arm", on=True)),
                               {bone for one in importlib.import_module(f"{NAME}.gripping").hands(rig)["Left arm"]["fingers"].values() for bone in one["bones"]})):
        same((turn(), those_that_show(rig, own)), ({"FINISHED"}, those), "its own, to turn by themselves")
        same((back(), those_that_show(rig, own), clearing.OWN in rig.data.collections), ({"FINISHED"}, set(), False))
    same((bpy.ops.hoard.turn_limb(limb="Right leg", off=True), bpy.ops.hoard.other_bones(on=True)), ({"FINISHED"}, {"FINISHED"}))
    shown = {"Fringe", "Hat"} | limb("Right leg")
    assert shown <= those_that_show(rig, own) and not those_that_show(rig, own) & (limb("Left arm") | {"Pin", "Hips"}), those_that_show(rig, own)
    same({c.name: c.is_visible for c in rig.data.collections if c.name in sets}, sets)
    bpy.ops.object.mode_set(mode="EDIT")
    same((bpy.ops.hoard.other_bones(on=False), bpy.context.mode), ({"FINISHED"}, "EDIT_ARMATURE"))
    bpy.ops.object.mode_set(mode="OBJECT")
    same(those_that_show(rig, own), limb("Right leg"), "put away again, but for those you turn")
    bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
    worn = [b.name for b in rig.data.bones if b.name not in own and posing.PART not in b]
    assert worn and not those_that_show(rig, worn), "an outfit's too"

    # asked to see them, you still do once it's given what it lacks; and a linked duplicate that keeps its controls is left as it is
    bpy.context.view_layer.objects.active = rig
    same(bpy.ops.hoard.other_bones(on=True), {"FINISHED"})
    bpy.ops.object.mode_set(mode="OBJECT")
    posing._cut(bpy.context, rig, {posing.kept(rig)["Left leg"]["hold"]})
    same((bpy.ops.hoard.add_controls(), {"Fringe", "Hat"} <= those_that_show(rig, own)), ({"FINISHED"}, True))
    same(bpy.ops.hoard.other_bones(on=False), {"FINISHED"})
    twin = rig.copy()
    bpy.context.collection.objects.link(twin)
    bpy.context.view_layer.objects.active = rig
    same((bpy.ops.hoard.remove_controls(), those_that_show(rig, own + worn)), ({"FINISHED"}, before | set(worn)))
    same({c.name: c.is_visible for c in rig.data.collections}, {**sets, "Jacket": True})
    same((clearing.AWAY in rig, [c.name for c in rig.data.collections if clearing.AWAY in c]), (False, []))
    same((those_that_show(twin, own), len(those_that_show(twin, controls)) > 20), ({"Upper Leg_R", "Lower Leg_R", "Foot_R", "Toes_R"}, True))
    bpy.data.objects.remove(twin)


def one_with_eyes(*names, above="Head"):
    """A made-up avatar with eyes that point up, as VRChat has them, one of them turned a little: its armature, and all its own bones."""
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    edit = rig.data.edit_bones
    for name, x in zip(names, (0.03, -0.03, 0.05, -0.05)):
        bone = edit.new(name)
        bone.head = edit["Head"].head + Vector((x, -0.06, 0.08))
        bone.tail, bone.parent, bone.roll = bone.head + Vector((0, 0, 0.02)), edit[above], x * 9
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.pose.bones[names[0]].rotation_quaternion = Euler((0.05, 0, 0)).to_quaternion()
    bpy.context.view_layer.update()
    return rig, [b.name for b in rig.data.bones]


def eyes_look_at_a_ball():
    """Both eyes go on looking where they do as it's added, and then at the ball, as far as an eye turns; the head too when you say so."""
    rig, own = one_with_eyes("LeftEye", "RightEye")
    posing, gazing, riding = (importlib.import_module(f"{NAME}.{n}") for n in ("posing", "gazing", "riding"))
    before = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    still(rig, before, "nothing moves as it's added")
    there, pose, size = posing.added(rig)[0][gazing.WHOSE], rig.pose.bones, max(rig.dimensions) / max(rig.scale)
    ball, same_way = pose[there["hold"]], ball_way(rig)
    same((ball.name, posing.lacking(rig), ball[riding.WITH], ball[posing.SEES], ball[posing.GLANCES]), ("Look at", False, riding.FACE, 1.0, 0.0))
    assert (ball.head - pose["LeftEye"].head).y < -0.2 * size, "it's in front of the face"
    shift = lambda *by: setattr(ball, "location", ball.bone.matrix_local.to_3x3().inverted() @ (Vector(by) * size))   # noqa: E731
    for by in ((0.08, 0, 0.03), (-0.1, 0.05, -0.05)):
        shift(*by)
        bpy.context.view_layer.update()
        same_way(before, 1.0)
    shift(2, 0, 2)
    bpy.context.view_layer.update()
    for eye in ("LeftEye", "RightEye"):
        turned = degrees(turn_of(pose[eye].matrix, before[eye]))
        assert 25 < turned < 30, f"no further than an eye turns: {turned}"
    shift(0.08, 0, 0.03)
    # With the head: it turns, and they look the same way from it. With nothing: it turns, and they still look at the ball
    top = pose[posing.head(rig)["hold"]]
    top.rotation_mode = "XYZ"
    bpy.context.view_layer.update()
    was = an_avatars_pose(rig, own)
    was_ball = ball.head.copy()
    turn_ring(top, 20)
    bpy.context.view_layer.update()
    for eye in ("LeftEye", "RightEye"):
        a, b = (m["Head"].inverted() @ m[eye] for m in (was, {n: pose[n].matrix for n in ("Head", eye)}))
        assert turn_of(a, b) < 0.01, "the same way from the head"
    assert (ball.head - was_ball).length > 0.05 * size, "the ball goes with the head"
    now = an_avatars_pose(rig, own)
    picked(rig, ball.name)
    for to in (riding.CHEST, riding.HIPS, riding.NOTHING, riding.FLOOR):
        same((bpy.ops.hoard.go_with(to=to), ball[riding.WITH]), ({"FINISHED"}, to))
        still(rig, now, f"nothing moves as it goes with {to}", 1e-4)
    was_ball = ball.head.copy()
    turn_ring(top, 8)
    bpy.context.view_layer.update()
    same((ball.head - was_ball).length < 1e-5 * size, True, "the ball stays")
    same_way(before, 2.0)
    # The head turns to it as far as you say, on its ring, on its joined bones, and from one to the other
    turn_ring(top, 0)
    shift(0.3, 0, 0.1)
    bpy.context.view_layer.update()
    was = an_avatars_pose(rig, own)
    whole = head_way(rig, ball, before)
    for much in (0.5, 1.0):
        ball[posing.GLANCES] = much
        rig.update_tag()
        bpy.context.view_layer.update()
        left = head_way(rig, ball, before)
        assert abs(left - whole * (1 - much)) < max(3, 0.1 * whole), f"at {much} the head has {left} left of {whole}"
        now = an_avatars_pose(rig, own)
        for ik in (False, True):
            posing.turn(bpy.context, rig, posing.HEAD, ik)
            still(rig, now, f"the head, {ik}, looking {much}")
    same(was["Neck"].to_quaternion().rotation_difference(pose["Neck"].matrix.to_quaternion()).angle < 0.02, True, "its neck doesn't")
    now = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, now, "and it stays so when they go", 1e-4)
    same([b.name for b in rig.data.bones], own, "nothing's left of it")


def turn_ring(bone, far):
    """Turn a control by so many degrees about what's up for the avatar."""
    up = bone.bone.matrix_local.to_3x3().inverted() @ Vector((0, 0, 1))
    bone.rotation_euler = Quaternion(up, radians(far)).to_euler()


def turn_of(a, b):
    """How far one is turned from another, whatever they're called."""
    angle = (a.to_quaternion() @ b.to_quaternion().inverted()).angle
    return min(angle, 2 * pi - angle)


def ball_way(rig):
    """What says that both eyes look at the ball: each is turned, from where it looked, by what the ball's way from it has."""
    ball = rig.pose.bones["Look at"].bone.head_local.copy()

    def looks(before, near):
        """Within so many degrees."""
        bpy.context.view_layer.update()
        pose = rig.pose.bones
        for eye in ("LeftEye", "RightEye"):
            was = (before[eye].to_3x3().inverted() @ (ball - before[eye].translation)).normalized()
            now = (pose[eye].matrix.to_3x3() @ was).angle(pose["Look at"].head - pose[eye].head)
            assert degrees(now) < near, f"{eye} looks at it: {degrees(now)}"
    return looks


def head_way(rig, ball, before):
    """How many degrees the head still is from facing the ball."""
    pose, rest = rig.pose.bones, ball.bone.head_local
    was = before["Head"].to_3x3().inverted() @ (rest - before["Head"].translation)
    return degrees((pose["Head"].matrix.to_3x3() @ was).angle(ball.head - pose["Head"].head))


def whose_eyes_they_are():
    """An avatar's eyes are found by what Unity says or by their names, in its head; one that's animated goes on as it is; and what's deleted comes back."""
    gazing, posing = (importlib.import_module(f"{NAME}.{n}") for n in ("gazing", "posing"))
    for names, want in ((("Eye_L", "eye.R", "EyeBrow_L", "Eyelid_R"), ("Eye_L", "eye.R")), (("J_Adj_L_FaceEye", "J_Adj_R_FaceEye"), ("J_Adj_L_FaceEye", "J_Adj_R_FaceEye")),
                        (("Left Eye", "Glasses", "Left Eyeball"), ("Left Eye",))):
        rig, _ = one_with_eyes(*names)
        same(tuple(gazing.eyes_of(rig).values()), want)
    rig, _ = one_with_eyes("Eye_L", "Eye_R", above="Chest")
    same((gazing.eyes_of(rig), bpy.ops.hoard.add_controls(), gazing.WHOSE in posing.added(rig)[0]), ({}, {"FINISHED"}, False), "not in its head")
    rig, own = one_with_eyes("LeftEye", "RightEye")
    rig[posing.HUMANS] = json.dumps({**posing._read(rig.get(posing.HUMANS, "{}")), "LeftEye": "RightEye", "RightEye": "LeftEye"})
    same(gazing.eyes_of(rig), {"LeftEye": "RightEye", "RightEye": "LeftEye"}, "as Unity has it")
    rig.pose.bones["RightEye"].constraints.new("COPY_ROTATION")
    same(gazing.eyes_of(rig), {"RightEye": "LeftEye"}, "one that something turns already is left alone")
    rig, own = one_with_eyes("LeftEye", "RightEye")
    for frame, turn in ((1, 0.0), (10, 0.3)):
        rig.pose.bones["LeftEye"].rotation_quaternion = Euler((turn, 0, 0)).to_quaternion()
        rig.pose.bones["LeftEye"].keyframe_insert("rotation_quaternion", frame=frame)
    bpy.context.scene.frame_set(10)
    before = an_avatars_pose(rig, own)
    bpy.ops.hoard.add_controls()
    bpy.context.scene.frame_set(10)
    still(rig, before, "its animation goes on")
    same(rig.pose.bones["Look at"][posing.SEES], 0.0)
    bpy.ops.object.mode_set(mode="EDIT")
    rig.data.edit_bones.remove(rig.data.edit_bones["Look at (LeftEye as)"])
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.pose.bones["Look at"].location.x = 0.1
    same(gazing.lacking(rig, posing.added(rig), {}), True)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    same((gazing.lacking(rig, posing.added(rig), {}), round(rig.pose.bones["Look at"].location.x, 3)), (False, 0.1), "what's deleted comes back, and the ball stays")


def other_side(name):
    """What's called so on the other side; itself, if it's on neither."""
    return name[:-1] + {"L": "R", "R": "L"}[name[-1]] if name[-2:] in ("_L", "_R", ".L", ".R") else {"LeftEye": "RightEye", "RightEye": "LeftEye"}.get(name, name)


def pasted_flipped(rig, own, moves, moved, what, loose=()):
    """Move controls ({one's name: how far it goes, how it turns}), copy the pose, and paste it flipped, all with Blender's own: each bone is where the
    other side's was, as in a mirror. moved: those of its bones they move. loose: those that aren't the same on both sides to begin with."""
    pose, size = rig.pose.bones, max(rig.dimensions) / max(rig.scale)
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    rest = an_avatars_pose(rig, own)
    for name, (way, *angles) in moves.items():
        bone = pose[name]
        if way:
            bone.location = bone.bone.matrix_local.to_3x3().inverted() @ (Vector(way) * size)
        if angles and bone.rotation_mode == "QUATERNION":
            bone.rotation_quaternion = Euler(angles[0]).to_quaternion()
        elif angles:
            bone.rotation_euler = angles[0]
    was = an_avatars_pose(rig, own)
    same((bpy.ops.pose.copy(), bpy.ops.pose.paste(flipped=True)), ({"FINISHED"}, {"FINISHED"}))
    now, mirror = an_avatars_pose(rig, own), Matrix.Diagonal((-1, 1, 1, 1))
    turned = lambda there, name: there[name] @ rest[name].inverted()   # noqa: E731
    for name in (name for name in own if name not in loose):
        there, far = mirror @ was[name].translation, now[other_side(name)].translation
        assert (there - far).length < 2e-3 * size, f"{what}: {other_side(name)} isn't where {name} was, in a mirror, by {(there - far).length / size:.4f}"
        askew = degrees(turn_of(mirror @ turned(was, name) @ mirror, turned(now, other_side(name))))
        assert askew < 1, f"{what}: {other_side(name)} isn't turned as {name} was, in a mirror, by {askew:.1f} degrees"
    for name in moved:   # (so that it says something)
        assert (was[name].translation - rest[name].translation).length > 0.03 * size or degrees(turn_of(was[name], rest[name])) > 10, f"{what}: {name} hardly moved"
    bpy.ops.pose.transforms_clear()
    bpy.ops.object.mode_set(mode="OBJECT")


def a_pose_pasted_flipped():
    """What one side did, the other does, whatever it's posed by: hands and feet, fingers, the back, the head, a tail, each by IK and by FK."""
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    with_hands_and_feet(rig, 1)
    its = with_a_tail(rig)
    own = [b.name for b in rig.data.bones]
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    posing = importlib.import_module(f"{NAME}.posing")
    k, limbs, top, (tail,), found = posing.body(rig), posing.kept(rig), posing.head(rig), posing.tails(rig).values(), posing.added(rig)[0]
    body = {limbs["Left arm"]["hold"]: ((-0.1, -0.1, 0.12), (0.3, 0.5, 0.2)), limbs["Left arm"]["aim"]: ((0.02, 0.05, 0.1),), limbs["Right leg"]["hold"]: ((-0.03, -0.1, 0.05), (0.3, 0.1, 0.2)),
            k["move"]: ((0.02, 0.01, -0.03), (0.1, 0.2, 0.1)), k["reach"]: ((0.03, -0.03, 0.0), (0.1, 0.2, 0.1)), top["hold"]: ((0.01, -0.02, 0.01), (0.1, 0.4, 0.1)),
            k["parts"]["Spine"][0]: (None, (0.1, 0.1, 0.05)), found["Left foot"]["roll"]: (None, (0.4, 0, 0)), found["Left Index"]["curl"]: (None, (0.8, 0, 0.1)), tail["hold"]: ((0.1, -0.05, 0.1),)}
    pasted_flipped(rig, own, body, ("Hand_L", "Foot_R", "Index Distal_L", "Foot_L", "Head", "Chest", "Tail 5"), "IK")
    for part in (*limbs, posing.SPINE, posing.HEAD, "Tail"):
        same((part, bpy.ops.hoard.turn_limb(limb=part, ik=False)), (part, {"FINISHED"}))
    turned = {limbs["Left arm"]["fk"][0][0]: (None, (0.3, 0.5, 0.2)), limbs["Left arm"]["fk"][1][0]: (None, (0.3, 0.2, 0.2)), limbs["Right leg"]["fk"][0][0]: (None, (0.3, 0.1, 0.2)),
              k["parts"]["Chest"][0]: (None, (0.1, 0.2, 0.1)), k["parts"]["Neck"][0]: (None, (0.1, 0.2, 0.1)), k["parts"]["Head"][0]: (None, (0.1, 0.2, 0.1)),
              tail["fk"][0][0]: (None, (0.2, 0.1, 0.3)), tail["fk"][2][0]: (None, (0.3, 0.2, 0.1)), tail["curl"]: (None, (0.4, 0.1, 0.2))}
    pasted_flipped(rig, own, turned, ("Hand_L", "Foot_R", "Head", "Tail 5"), "FK")


def eyes_pasted_flipped():
    """They look to the other side."""
    rig, own = one_with_eyes("LeftEye", "RightEye")
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    ball = importlib.import_module(f"{NAME}.posing").added(rig)[0]["Eyes"]["hold"]
    pasted_flipped(rig, own, {ball: ((0.3, 0, 0.2),)}, ("LeftEye", "RightEye"), "eyes")


def the_hips_turn_round_the_middle():
    """The hips' control turns the body round its middle when you say so: nothing moves as that's chosen, on this frame or on any that's keyframed."""
    posing, rig, _ = one_with_controls()
    own = [b.name for b in rig.data.bones if posing.PART not in b]
    pivoting, scene, pose = importlib.import_module(f"{NAME}.pivoting"), bpy.context.scene, rig.pose.bones
    k, size = posing.body(rig), max(rig.dimensions) / max(rig.scale)
    there, move = posing.added(rig)[0][posing.BODY], pose[k["move"]]
    same((move[pivoting.ROUND], posing.lacking(rig)), (pivoting.AT_HIPS, False))
    middle = pose[there["middle"]].bone.head_local.copy()
    assert pose["Hips"].head.z < middle.z < pose["Head"].head.z, "it's in the body"
    move.rotation_mode = "XYZ"
    inside = lambda: pose["Hips"].matrix @ before["Hips"].inverted() @ middle   # (where its middle is now)   # noqa: E731
    before = an_avatars_pose(rig, own)
    turn = lambda *angles: (setattr(move, "rotation_euler", angles), bpy.context.view_layer.update())   # noqa: E731
    turn(1.2, 0.3, 0)
    assert (pose["Hips"].head - before["Hips"].translation).length < 1e-5 * size < 0.05 * size < (inside() - middle).length, "round its hips"
    now = an_avatars_pose(rig, own)
    picked(rig, move.name)
    same((bpy.ops.hoard.turn_round(to=1), move[pivoting.ROUND]), ({"FINISHED"}, 1))
    still(rig, now, "nothing moves as it's chosen", 5e-4)   # (Blender's IK, that the back is bent by, is worked out again)
    at = inside()
    turn(-0.4, 0.9, 0.5)
    assert (inside() - at).length < 1e-5 * size < 0.05 * size < (pose["Hips"].head - now["Hips"].translation).length, "round its middle"
    for on in (False, True):
        now = an_avatars_pose(rig, own)
        same(bpy.ops.hoard.turn_body(on=on), {"FINISHED"})
        still(rig, now, f"the body {on}", 5e-4)
    picked(rig, move.name)
    now = an_avatars_pose(rig, own)
    same((bpy.ops.hoard.turn_round(to=0), bpy.ops.hoard.turn_round(to=0)), ({"FINISHED"}, {"CANCELLED"}))
    still(rig, now, "and back", 5e-4)
    for frame, angle in ((1, 0.0), (10, 1.0), (20, 2.0), (30, 3.0)):
        move.rotation_euler, move.location = (angle, 0, 0), (0, 0.01 * frame * size, 0)
        move.keyframe_insert("rotation_euler", frame=frame)
        move.keyframe_insert("location", frame=frame)
    frames = (1, 5, 9, 10, 20, 30)
    was = posed_over_frames(rig, own, frames)
    scene.frame_set(10)
    same(bpy.ops.hoard.turn_round(to=1), {"FINISHED"})
    the_same_poses(rig, was, posed_over_frames(rig, own, frames), frames, "where it was on each")
    there = [(scene.frame_set(frame), move[pivoting.ROUND])[1] for frame in (1, 9, 10, 30)]
    same(there, [0, 0, 1, 1])
    now = an_avatars_pose(rig, own)
    bpy.ops.object.mode_set(mode="EDIT")
    rig.data.edit_bones.remove(rig.data.edit_bones["Hips IK (goes)"])
    bpy.ops.object.mode_set(mode="OBJECT")
    same((posing.lacking(rig), bpy.ops.hoard.add_controls(), posing.lacking(rig)), (True, {"FINISHED"}, False))
    still(rig, now, "what's deleted comes back", 5e-4)
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, now, "it stays so", 5e-4)
    same([b.name for b in rig.data.bones], own)


def posed_over_frames(rig, own, frames):
    """Its pose on each of these."""
    out = {}
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        out[frame] = an_avatars_pose(rig, own)
    return out


def the_same_poses(rig, before, now, frames, what, near=1.5e-3):
    """These frames are as they were."""
    size = max(rig.dimensions) / max(rig.scale)
    for frame in frames:
        for name, was in before[frame].items():
            far, turned = (was.translation - now[frame][name].translation).length / size, turn_of(was, now[frame][name])
            assert far < near and turned < 0.03, (what, frame, name, round(far, 5), round(turned, 4))


def controls_for_the_hips_and_the_head():
    """The hips' control takes the body with it, but not hands and feet that are on IK. The head's turns it, and its neck points to it."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active = rig
    own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
    before = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    still(rig, before, "nothing moves as they're added")
    k, top, pose, shown = posing.body(rig), posing.head(rig), rig.pose.bones, lambda *names: [not posing._hidden(rig, n) for n in names]
    move, look = pose[k["move"]], pose[top["hold"]]
    neck, head = (k["parts"][part][0] for part in ("Neck", "Head"))
    same((move.name, look.name, posing.follows(rig, top), top["bones"]), ("Hips IK", "Head IK", 1.0, ["Neck", "Head"]))
    same((shown(move.name, look.name, *top["bend"], neck, head, "Neck", "Head"), rig.data.bones[top["bend"][0]].hide_select), ([True] * 3 + [False] * 4, True),
         "only what can be moved is seen")
    there = lambda bone, way: bone.bone.matrix_local.to_3x3().inverted() @ way   # noqa: E731
    for limb in ("Left arm", "Right arm"):   # (they're straight out: nearer, so that they needn't come along)
        hand = pose[posing.kept(rig)[limb]["hold"]]
        hand.matrix = Matrix.Translation(hand.matrix.translation.lerp(pose["Chest"].head, 0.4)) @ hand.matrix.to_3x3().to_4x4()
    before = an_avatars_pose(rig, own)
    move.location += there(move, Vector((0.05, 0.02, -0.08)) * size)
    move.rotation_quaternion = Euler((0.1, 0.3, 0.1)).to_quaternion()
    now = an_avatars_pose(rig, own)
    for n in ("Hand_L", "Hand_R", "Foot_L", "Foot_R"):
        assert (now[n].translation - before[n].translation).length < 1e-2 * size, f"{n} stays where it is"
    goes = now["Hips"] @ before["Hips"].inverted()
    for n in ("Hips", "Chest", "Head"):
        assert (now[n].translation - goes @ before[n].translation).length < 2e-3 * size and (now[n].translation - before[n].translation).length > 0.05 * size, f"{n} goes with it"
    # the head's ring: turned, then moved
    look[posing.NECK] = look[posing.LEAN] = 0.0   # (what takes a share of it: hands_necks_and_chests_take_a_share)
    look.rotation_quaternion = Euler((0.2, 0.5, 0.1)).to_quaternion()
    turned = an_avatars_pose(rig, own)
    assert turned["Head"].to_quaternion().rotation_difference(look.matrix.to_quaternion()).angle < 1e-2 and turned["Head"].to_quaternion().rotation_difference(now["Head"].to_quaternion()).angle > 0.4
    same({n for n in ("Neck", "Chest") if turned[n].to_quaternion().rotation_difference(now[n].to_quaternion()).angle > 1e-2}, set(), "only the head turns")
    long = (now["Head"].translation - now["Neck"].translation).length
    look.location += there(look, Vector((0.6, -0.2, 0)) * long)
    bent = an_avatars_pose(rig, own)
    way = look.matrix.translation - bent["Neck"].translation
    assert (bent["Head"].translation - bent["Neck"].translation).angle(way) < 1e-2 and (bent["Head"].translation - turned["Head"].translation).length > 0.3 * long, "its neck points to it"
    assert bent["Head"].to_quaternion().rotation_difference(turned["Head"].to_quaternion()).angle < 1e-2, "and it still looks the same way"
    # FK and back, by itself keyframed; and with the body off
    scene, scene.frame_start = bpy.context.scene, 1
    scene.frame_set(10)
    scene.tool_settings.use_keyframe_insert_auto = True
    try:
        for frame, ik in ((10, False), (20, True)):
            scene.frame_set(frame)
            for limb in ("Head", "Back"):
                same(bpy.ops.hoard.turn_limb(limb=limb, ik=ik), {"FINISHED"})
            still(rig, bent, "the pose it's in is kept")
            same((shown(look.name, k["reach"], neck, head), posing.follows(rig, top), posing.bends(rig, k)), ([ik, ik, not ik, not ik], float(ik), float(ik)))
    finally:
        scene.tool_settings.use_keyframe_insert_auto = False
    for frame in (1, 9, 10, 15, 19, 20, 30):
        scene.frame_set(frame)
        still(rig, bent, f"and on frame {frame}")
    rig.animation_data.action = None
    pose[k["reach"]].location += there(pose[k["reach"]], Vector((0.1, 0, -0.05)) * size)
    bent = an_avatars_pose(rig, own)
    for limb, ik in (("Back", False), ("Head", False), ("Back", True), ("Head", True)):
        same(bpy.ops.hoard.turn_limb(limb=limb, ik=ik), {"FINISHED"})
        still(rig, bent, f"{limb}, {ik}")
    same(bpy.ops.hoard.turn_body(on=False), {"FINISHED"})
    still(rig, bent, "its own bones instead")
    same(shown(move.name, k["reach"], look.name, "Head", "Chest"), [False, False, False, True, True], "its neck and head too")
    same(bpy.ops.hoard.turn_limb(limb="Head", ik=False), {"FINISHED"})
    still(rig, bent, "and its own neck and head")
    same(shown(look.name, head, "Neck", "Head"), [False, False, True, True])
    same((bpy.ops.hoard.turn_limb(limb="Head", ik=True), bpy.ops.hoard.turn_body(on=True)), ({"FINISHED"}, {"FINISHED"}))
    still(rig, bent, "and all of them again")
    same([round(v, 5) for v in pose[k["hold"]].location], [0, 0, 0], "its hips' lies in the one it all goes with")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, bent, "without them")
    same(([b.name for b in rig.data.bones], [n for n in own if posing._hidden(rig, n)], posing.head(rig)), (own, [], {}))
    same(bpy.ops.hoard.turn_limb(limb="Head", ik=True), {"CANCELLED"})


def angle(a, b):
    """How far one thing is turned from another, in degrees."""
    return math.degrees(a.to_quaternion().rotation_difference(b.to_quaternion()).angle)


def turned_about(bone, axis, much):
    """Turn a control by this many degrees, about an axis of its armature's."""
    rest = bone.bone.matrix_local.to_quaternion()
    bone.rotation_quaternion = rest.inverted() @ Quaternion(axis, math.radians(much)) @ rest @ bone.rotation_quaternion
    bpy.context.view_layer.update()


def hands_necks_and_chests_take_a_share():
    """A forearm takes half of its hand's twist and a shin a quarter of its foot's, a neck half of its head's turn, and a chest leans to where the head
    goes: each as much as a number on the control says. However it's then turned to FK and back, the pose stays."""
    posing, rig, _ = one_with_controls()
    own, pose, size = [b.name for b in rig.data.bones if "hoard_helper" not in b], rig.pose.bones, max(rig.dimensions) / max(rig.scale)
    for limb, usual in (("Left arm", 0.5), ("Right leg", 0.25)):
        k = posing.kept(rig)[limb]
        hold, (_, lower, end) = pose[k["hold"]], k["bones"]
        same((round(hold[posing.TWIST], 3), posing.shares_of(hold)), (usual, [posing.TWIST, posing.SHRUG][:1 + limb.endswith("arm")]), limb)
        for share in (0.0, 1.0, usual):
            hold[posing.TWIST], hold.rotation_quaternion = share, (1, 0, 0, 0)
            before = an_avatars_pose(rig, own)
            along = (before[end].translation - before[lower].translation).normalized()
            for much in (80, -60):
                hold.rotation_quaternion = (1, 0, 0, 0)
                rest = hold.bone.matrix_local.to_quaternion()
                hold.rotation_quaternion = rest.inverted() @ Quaternion(along, math.radians(much)) @ rest
                now = an_avatars_pose(rig, own)
                assert abs(angle(now[lower], before[lower]) - abs(much) * share) < 2, f"{limb}: {angle(now[lower], before[lower])} of {much} at {share}"
                assert abs(angle(now[end], before[end]) - abs(much)) < 0.5 and (now[end].translation - before[end].translation).length < 5e-3 * size, f"{limb}: its end's where it was"
        posed = an_avatars_pose(rig, own)
        for way in ({"ik": False}, {"ik": True}, {"off": True}, {"ik": True}):
            same(bpy.ops.hoard.turn_limb(limb=limb, **way), {"FINISHED"})
            still(rig, posed, f"{limb}, twisted: {way}")
    k, top = posing.body(rig), posing.head(rig)
    look, chest = pose[top["hold"]], pose[k["parts"]["Chest"][0]]
    same((posing.shares_of(look), [look[name] for name in posing.shares_of(look)], posing.shares_of(chest), posing.shares_of(None)),
         ([posing.NECK, posing.LEAN, posing.AHEAD], [0.5, 0.25, 1.0], [], []))
    before, up = an_avatars_pose(rig, own), pose[k["root"]].matrix.to_3x3().col[2].normalized()
    for share in (0.0, 1.0, 0.5):
        look[posing.NECK], look.rotation_quaternion = share, (1, 0, 0, 0)
        turned_about(look, up, 60)
        now = an_avatars_pose(rig, own)
        same((round(angle(now["Head"], before["Head"])), round(angle(now["Neck"], before["Neck"]) / 60, 1)), (60, share), "its neck takes its share")
        same(posing.too_far(rig, top), share != 0.5, "60 degrees are too many for one of them")
    way = Vector((0.5, 0, 0)) * (before["Head"].translation - before["Chest"].translation).length
    look.location += look.bone.matrix_local.to_3x3().inverted() @ way
    leans = []
    for share in (0.0, 0.25, 0.5):
        look[posing.LEAN] = share
        rig.update_tag()   # (as its slider does)
        now = an_avatars_pose(rig, own)
        leans.append(angle(now["Chest"], before["Chest"]))
        assert (pose["Spine"].matrix.translation - before["Spine"].translation).length < 1e-4 * size
        reach = look.matrix.translation - now["Neck"].translation
        assert angle(now["Shoulder_L"], before["Shoulder_L"]) - leans[-1] < 1e-2 and reach.length > 0, "its shoulders go with it"
    assert leans[0] < 0.1 and 2 < leans[1] < leans[2] < 45, leans
    look[posing.LEAN] = 0.25
    rig.update_tag()
    posed = an_avatars_pose(rig, own)
    for limb, ik in (("Head", False), ("Back", False), ("Head", True), ("Back", True), ("Head", False), ("Head", True)):
        same(bpy.ops.hoard.turn_limb(limb=limb, ik=ik), {"FINISHED"})
        still(rig, posed, f"{limb}, {ik}")
    for on in (False, True):
        same(bpy.ops.hoard.turn_body(on=on), {"FINISHED"})
        still(rig, posed, f"its body {on}")
    # its head goes on facing where it did, whichever way its body turns
    for ahead, much in ((1.0, 40), (0.0, 0)):
        look[posing.AHEAD] = ahead
        rig.update_tag()
        was = an_avatars_pose(rig, own)
        turned_about(chest, up, 40)
        now = an_avatars_pose(rig, own)
        assert abs(angle(now["Head"], was["Head"]) - much) < 1, (ahead, angle(now["Head"], was["Head"]))
        turned_about(chest, up, -40)
    posed = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "without them")
    same(len(rig.animation_data.drivers) if rig.animation_data else 0, 0)


def a_circle_on_the_floor():
    """Root takes all of it along, the hands and feet that are on IK as well, and it's on the floor the avatar stands on, pointing where that faces."""
    posing, rig, _ = one_with_controls()
    own, pose, size = [b.name for b in rig.data.bones if "hoard_helper" not in b], rig.pose.bones, max(rig.dimensions) / max(rig.scale)
    k = posing.body(rig)
    root, soles = pose[k["root"]], [pose[posing.kept(rig)[f"{side} leg"]["hold"]].matrix.translation for side in ("Left", "Right")]
    facing = root.matrix.to_3x3()
    assert facing.col[1].angle(posing._forward(rig, posing.limbs_of(rig))) < 0.05 and abs(facing.col[2].normalized().z) > 0.99, "it lies flat, and points forward"
    assert root.matrix.translation.z <= min(sole.z for sole in soles) + 1e-4 * size, "under its feet"
    riding, ends = importlib.import_module(f"{NAME}.riding"), [one[part] for one in posing.kept(rig).values() for part in ("hold", "aim")]
    same((rig.data.bones[k["move"]].parent.name, [pose[name][riding.WITH] for name in ends]), (root.name, [riding.FLOOR] * 8))
    before, there = an_avatars_pose(rig, own), root.matrix.copy()
    root.location = Vector((0.3, 0.2, 0.1)) * size
    turned_about(root, facing.col[2], 70)
    goes, now = root.matrix @ there.inverted(), an_avatars_pose(rig, own)
    still(rig, {n: goes @ m for n, m in before.items()}, "all of it goes along")
    for on in (False, True):
        same((bpy.ops.hoard.turn_body(on=on), posing._hidden(rig, root.name)), ({"FINISHED"}, False))
        still(rig, now, f"its body {on}")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, now, "without them")


def controls_for_blenders_auto_ik():
    """With Blender's Auto IK on, whichever joined bone you pull goes there, those before it bend, and it stays there once you let go."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    with_a_tail(rig)
    bpy.context.view_layer.objects.active = rig
    own, size = [b.name for b in rig.data.bones if "hoard_helper" not in b], max(rig.dimensions) / max(rig.scale)
    same(any(rig.data.bones[n].use_connect for n in ("Lower Arm_L", "Hand_L")), False, "its own arm's bones don't join up")
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    k, pose = posing.body(rig), rig.pose.bones
    part = {name: control for name, (control, *_) in k["parts"].items()}
    rig.pose.use_auto_ik = True
    before = an_avatars_pose(rig, own)
    for name in (k["move"], k["hold"]):   # (what holds the body is only moved: nothing bends for it but the legs)
        off, _ = pulled(rig, name, Vector((0.05, 0, -0.05)) * size)
        now = an_avatars_pose(rig, own)
        same((off < 1e-3 * size, {n for n in ("Hips", "Chest", "Head") if now[n].to_quaternion().rotation_difference(before[n].to_quaternion()).angle > 1e-2}), (True, set()), name)
        pose[name].location = (0, 0, 0)
    pose[k["reach"]].location += pose[k["reach"]].bone.matrix_local.to_3x3().inverted() @ (Vector((0.08, 0.03, -0.03)) * size)
    before = an_avatars_pose(rig, own)
    off, far = pulled(rig, part["Chest"], Vector((-0.06, 0.04, -0.03)) * size)
    assert off < 0.15 * far, f"its back's bent by the ring, and it still goes where it's pulled: {off / far}"
    now = an_avatars_pose(rig, own)
    same(max((now[n].translation - before[n].translation).length for n in ("Hips", "Foot_L", "Foot_R")) < 1e-3 * size, True, "its hips aren't turned with it")
    for limb in ("Head", "Back", "Left arm", "Right leg", "Tail"):
        same(bpy.ops.hoard.turn_limb(limb=limb, ik=False), {"FINISHED"})
    still(rig, now, "on FK")
    limbs = {**posing.kept(rig), **posing.tails(rig)}
    for name, way in ((part["Head"], (0.05, 0, -0.04)), (part["Neck"], (0, -0.05, -0.02)), (limbs["Left arm"]["fk"][2][0], (-0.08, -0.05, 0.1)),
                      (limbs["Right leg"]["fk"][1][0], (0.03, -0.08, 0.06)), (limbs["Tail"]["fk"][3][0], (0.05, -0.05, 0.06))):
        off, far = pulled(rig, name, Vector(way) * size)
        assert off < 0.05 * far, f"{name} goes where it's pulled: {off / far}"
    was = an_avatars_pose(rig, own)
    pulled(rig, limbs["Left arm"]["fk"][0][0], Vector((0, 0, 0.1)) * size)   # (one that begins a chain turns, and stays where it is)
    now = an_avatars_pose(rig, own)
    same(((now["Upper Arm_L"].translation - was["Upper Arm_L"].translation).length < 1e-3 * size, (now["Hand_L"].translation - was["Hand_L"].translation).length > 0.03 * size), (True, True))
    for limb in ("Left arm", "Right leg", "Tail", "Back", "Head"):
        same(bpy.ops.hoard.turn_limb(limb=limb, ik=True), {"FINISHED"})
    still(rig, now, "and on IK again")
    bpy.ops.object.mode_set(mode="OBJECT")


def controls_that_are_off():
    """A limb on FK is turned by bones that join up, and off by its own; what can't be moved then doesn't show, and a forearm keeps its own twist."""
    posing, rig, own = one_with_controls()
    k, pose, bones = posing.kept(rig)["Left arm"], rig.pose.bones, rig.data.bones
    links, size = [control for control, _ in k["fk"]], max(rig.dimensions) / max(rig.scale)
    shown = lambda: [{not posing._hidden(rig, n) for n in names} for names in ((k["hold"], k["aim"], *k["bend"]), links, k["bones"])]   # noqa: E731
    same((links, [bones[link].use_connect for link in links], all(bones[line].hide_select for line in k["bend"])), (["Upper arm FK.L", "Lower arm FK.L", "Hand FK.L"], [True] * 3, True))
    for first, then in zip(links, links[1:]):
        same(bones[then].parent.name, first)
    posed = an_avatars_pose(rig, own)
    same((posing.way_of(rig, k), shown()), ("IK", [{True}, {False}, {False}]))
    same(bpy.ops.hoard.turn_limb(limb="Left arm", ik=False), {"FINISHED"})
    still(rig, posed, "on FK")
    same((posing.way_of(rig, k), shown()), ("FK", [{False}, {True}, {False}]))
    for link, name in zip(links, k["bones"]):
        assert (pose[link].head - pose[name].head).length < 1e-3 * size, f"{link} begins at its joint"
    pose[links[1]].rotation_quaternion = Euler((0.1, 0.9, 0.2)).to_quaternion() @ pose[links[1]].rotation_quaternion   # (most of it round itself)
    posed = an_avatars_pose(rig, own)
    for way in ({"off": True}, {"ik": False}, {"ik": True}, {"off": True}, {"ik": True}, {"ik": False}):
        same(bpy.ops.hoard.turn_limb(limb="Left arm", **way), {"FINISHED"})
        still(rig, posed, f"{way}")
        same(shown(), {"off": [{False}, {False}, {True}]}.get(next(iter(way)), [{way.get("ik")}, {not way.get("ik")}, {False}]))
    twist = lambda pose: (pose["Lower Arm_L"].to_quaternion().rotation_difference(posed["Lower Arm_L"].to_quaternion())).angle   # noqa: E731
    assert twist(an_avatars_pose(rig, own)) < 1e-2, "its twist too"
    same((bpy.ops.hoard.turn_limb(limb="Left arm", off=True), bpy.ops.hoard.remove_controls()), ({"FINISHED"}, {"FINISHED"}))
    still(rig, posed, "without them")
    same([n for n in own if posing._hidden(rig, n)], [])


def as_they_were_in_0_15(posing, rig):
    """Turn the controls an avatar was just given into what Hoard for Blender 0.15 gave it: no circle on the floor, and nothing that takes a share."""
    as_they_were_in_0_16(posing, rig)
    k, top, limbs, pose = posing.body(rig), posing.head(rig), posing.kept(rig), rig.pose.bones
    those = {bone.name for bone in rig.data.bones if str(bone.get(posing.PART) or "").split("|")[-1] in ("root", "goes", "lean", "roll", "roll as")}
    for bone in pose:
        for c in [c for c in bone.constraints if c.name.startswith(posing.TAKES)]:
            c.driver_remove("influence")
            bone.constraints.remove(c)
        for c in [c for c in bone.constraints if c.type == "IK"]:
            c.iterations = 500
        for name in posing.shares_of(bone):
            del bone[name]
    for curve in rig.animation_data.drivers:   # (its head was on IK with its body off as well)
        for var in [v for v in curve.driver.variables if len(curve.driver.variables) > 1 and posing.FOLLOW in v.targets[0].data_path]:
            curve.driver.variables.remove(var)
    above = rig.data.bones[k["root"]].parent
    parents = {k["move"]: above and above.name, top["hold"]: rig.data.bones["Neck"].parent.name}
    parents |= {bone.name: top["top"][0] for bone in rig.data.bones[top["lean"]].children}
    posing._cut(bpy.context, rig, those)
    bpy.ops.object.mode_set(mode="EDIT")
    edit = rig.data.edit_bones
    for bone, inside in parents.items():
        edit[bone].parent = edit[inside] if inside else None
    bpy.ops.object.mode_set(mode="OBJECT")
    pose[k["reach"]].custom_shape_transform = pose[k["parts"]["Chest"][0]]
    bpy.context.view_layer.update()


def controls_from_0_15():
    """One given its controls by 0.15, and posed: it gets its circle on the floor and what takes a share, and nothing moves. An animated control has
    none of it taken, until you say so."""
    posing = importlib.import_module(f"{NAME}.posing")
    for case in ("posed", "on FK", "off", "animated"):
        rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
        with_a_tail(rig)
        bpy.context.view_layer.objects.active = rig
        own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
        same(bpy.ops.hoard.add_controls(), {"FINISHED"})
        as_they_were_in_0_15(posing, rig)
        k, top, limbs, pose = posing.body(rig), posing.head(rig), posing.kept(rig), rig.pose.bones
        same((posing.lacking(rig), k["root"], top["goes"], top["lean"], [one["roll"] for one in limbs.values()]), (True, None, None, None, [None] * 4))
        for name, way, angles in ((k["move"], (0.02, 0.03, -0.06), (0.1, 0.2, 0.1)), (k["reach"], (0.08, 0.03, -0.03), None), (top["hold"], (0.03, 0.02, 0), (0.2, 0.6, 0.1)),
                                  (limbs["Left arm"]["hold"], (-0.08, -0.05, 0.05), (0.2, 0.9, 0.1)), (limbs["Right leg"]["hold"], (0, 0.03, 0.08), (0.3, 0.2, 0.5))):
            pose[name].location += pose[name].bone.matrix_local.to_3x3().inverted() @ (Vector(way) * size)
            if angles:
                pose[name].rotation_quaternion = Euler(angles).to_quaternion()
        bpy.context.view_layer.update()
        if case in ("on FK", "off"):
            for limb in ("Left arm", "Right leg", "Tail"):
                same(bpy.ops.hoard.turn_limb(limb=limb, ik=False, off=case == "off"), {"FINISHED"})
            for limb in ("Head", "Back"):
                same(bpy.ops.hoard.turn_limb(limb=limb, ik=False), {"FINISHED"})
        each, scene = {}, bpy.context.scene
        if case == "animated":
            for frame, much in ((1, 0.2), (20, 0.9)):
                for name in (top["hold"], limbs["Left arm"]["hold"]):
                    pose[name].rotation_quaternion = Euler((0.1, much, 0.2)).to_quaternion()
                    pose[name].keyframe_insert("rotation_quaternion", frame=frame)
            for frame in (1, 8, 20):
                scene.frame_set(frame)
                each[frame] = an_avatars_pose(rig, own)
        posed = an_avatars_pose(rig, own)
        same((bpy.ops.hoard.add_controls(), posing.lacking(rig), posing.body(rig)["root"], all(one["roll"] for one in posing.kept(rig).values())), ({"FINISHED"}, False, "Root", True), case)
        still(rig, posed, f"{case}: in its pose")
        hand, look = pose[limbs["Left arm"]["hold"]], pose[top["hold"]]
        same((hand[posing.TWIST], look[posing.NECK], look[posing.LEAN], look[posing.AHEAD]), (0.0, 0.0, 0.0, 1.0) if case == "animated" else (0.5, 0.5, 0.25, 1.0), case)
        same((pose[k["reach"]].custom_shape_transform.name, {c.iterations for bone in pose for c in bone.constraints if c.type == "IK"}), ("Chest IK (shown)", {posing.TRIES}))
        for frame, there in each.items():
            scene.frame_set(frame)
            still(rig, there, f"and on frame {frame}")
        posed = an_avatars_pose(rig, own)
        for limb, ik in (("Left arm", False), ("Head", False), ("Back", False), ("Left arm", True), ("Head", True), ("Back", True)) if not each else ():
            same(bpy.ops.hoard.turn_limb(limb=limb, ik=ik), {"FINISHED"})
            still(rig, posed, f"{case}: {limb}, {ik}")
        same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones]), ({"FINISHED"}, own))
        bpy.data.objects.remove(rig)


def a_head_from_0_15_with_its_body_off():
    """In 0.15 a head went by its ring with the body off too. It still does, and what's animated stays so once it's given the rest."""
    posing = importlib.import_module(f"{NAME}.posing")
    for animated in (False, True):
        rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
        bpy.context.view_layer.objects.active = rig
        own, size, scene = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale), bpy.context.scene
        same(bpy.ops.hoard.add_controls(), {"FINISHED"})
        as_they_were_in_0_15(posing, rig)
        top, pose = posing.head(rig), rig.pose.bones
        ring = pose[top["hold"]]
        same((bpy.ops.hoard.turn_body(on=False), posing.alone(top), posing._hidden(rig, ring.name), posing._hidden(rig, "Head")), ({"FINISHED"}, True, False, True))
        ring.rotation_quaternion = Euler((0.1, 0.6, 0.2)).to_quaternion()
        ring.location += ring.bone.matrix_local.to_3x3().inverted() @ Vector((0.03 * size, 0, 0))
        posed = an_avatars_pose(rig, own)
        for ik in (False, True):
            same(bpy.ops.hoard.turn_limb(limb="Head", ik=ik), {"FINISHED"})
            still(rig, posed, f"its head, {ik}")
            same((posing._hidden(rig, ring.name), posing._hidden(rig, "Head")), (not ik, ik))
        each = {}
        for frame, much in ((1, 0.2), (20, 0.9)) if animated else ():
            ring.rotation_quaternion = Euler((0.1, much, 0.2)).to_quaternion()
            ring.keyframe_insert("rotation_quaternion", frame=frame)
        for frame in (1, 8, 20):
            scene.frame_set(frame)
            each[frame] = an_avatars_pose(rig, own)
        assert posing.lacks(rig, posing.added(rig))
        same((bpy.ops.hoard.add_controls(), posing.lacks(rig, posing.added(rig)), posing.alone(posing.head(rig))), ({"FINISHED"}, False, animated), "the button's gone at once")
        for frame, there in each.items():
            scene.frame_set(frame)
            still(rig, there, f"animated: {animated}, on frame {frame}")
        # with its body on, it can have the rest as well
        same((bpy.ops.hoard.turn_body(on=True), posing.lacking(rig), bpy.ops.hoard.add_controls(), posing.lacking(rig)), ({"FINISHED"}, animated, {"FINISHED"} if animated else {"CANCELLED"}, False))
        for frame, there in each.items():
            scene.frame_set(frame)
            still(rig, there, f"animated: {animated}, its body on, on frame {frame}")
        same((posing.alone(posing.head(rig)), bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones]), (False, {"FINISHED"}, own))
        bpy.data.objects.remove(rig)


def as_they_were_in_0_14(posing, rig):
    """Turn the controls an avatar was just given into what Hoard for Blender 0.14 gave it: no joined limbs, no control for the hips or the head, and
    what the ring does taken by the back's controls themselves."""
    as_they_were_in_0_15(posing, rig)
    k, pose = posing.body(rig), rig.pose.bones
    those = {bone.name for bone in rig.data.bones for whose, part in [str(bone.get(posing.PART) or "|").split("|")]
             if part.startswith("fk") or whose == "Head" or part.startswith(("joint", "turn")) or part == "move"}
    for bone in pose:
        for c in [c for c in bone.constraints if getattr(c, "subtarget", "") in those or c.name.startswith(posing.BENDS)]:
            c.driver_remove("influence")
            bone.constraints.remove(c)
    parents = {k["parts"][part][0]: k["parts"][before][0] for part, before in (("Spine", "Hips"), ("Chest", "Spine"))}
    posing._cut(bpy.context, rig, those)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, before in parents.items():
        rig.data.edit_bones[before].tail = rig.data.edit_bones[bone].head
        rig.data.edit_bones[bone].parent, rig.data.edit_bones[bone].use_connect = rig.data.edit_bones[before], True
    bpy.ops.object.mode_set(mode="OBJECT")
    for n, part in enumerate(("Spine", "Chest")):
        bends = pose[k["parts"][part][0]].constraints.new("COPY_ROTATION")
        bends.name, bends.target, bends.subtarget, bends.mix_mode = posing.BENDS, rig, f"Chest IK (bend {n + 1})", "BEFORE"
        bends.owner_space = bends.target_space = "LOCAL"
    del pose[k["reach"]][posing.IK]
    for one in (*posing.kept(rig).values(), *posing.tails(rig).values()):
        del pose[one["hold"]][posing.FOLLOW]
    for part, (control, _, its) in k["parts"].items():
        pose[control].lock_location = (part != "Hips",) * 3
        posing._hide(rig, control, False)
    for one in posing.kept(rig).values():
        for name in one["bones"]:
            posing._hide(rig, name, False)


def controls_from_0_14():
    """One given its controls by 0.14, posed, one arm turned by its own bones and another animated: the rest are added, and nothing moves."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    with_a_tail(rig)
    bpy.context.view_layer.objects.active = rig
    own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    as_they_were_in_0_14(posing, rig)
    k, pose, kept = posing.body(rig), rig.pose.bones, posing.kept(rig)
    same((posing.lacking(rig), k["move"], posing.head(rig), [one["fk"] for one in kept.values()], posing.bends(rig, k)), (True, None, {}, [[]] * 4, 1.0))
    ring = pose[k["reach"]]
    ring.location += ring.bone.matrix_local.to_3x3().inverted() @ (Vector((0.08, 0.03, -0.03)) * size)
    pose[k["hold"]].location += pose[k["hold"]].bone.matrix_local.to_3x3().inverted() @ (Vector((0.02, 0.03, -0.06)) * size)
    for part, angles in {"Spine": (0.1, 0.2, 0), "Chest": (0.2, 0.3, 0), "Neck": (0.1, 0.3, 0.1), "Head": (0, 0.4, 0.2)}.items():
        pose[k["parts"][part][0]].rotation_quaternion = Euler(angles).to_quaternion()
    for limb in ("Left arm", "Right arm"):
        same(bpy.ops.hoard.turn_limb(limb=limb, ik=False), {"FINISHED"})
        same(posing.way_of(rig, posing.kept(rig)[limb]), "FK")
    lower = pose["Lower Arm_R"]
    for frame, angle in ((1, 0.2), (20, 0.9)):
        lower.rotation_quaternion = Euler((angle, 0, 0)).to_quaternion()
        lower.keyframe_insert("rotation_quaternion", frame=frame)
    bpy.context.scene.frame_set(5)
    posed = an_avatars_pose(rig, own)
    same((bpy.ops.hoard.add_controls(), posing.lacking(rig)), ({"FINISHED"}, False))
    still(rig, posed, "in its pose")
    same({limb: posing.way_of(rig, one) for limb, one in {**posing.kept(rig), **posing.tails(rig)}.items()},
         {"Left arm": "FK", "Right arm": "OFF", "Left leg": "IK", "Right leg": "IK", "Tail": "IK"}, "the animated one goes on as it is")
    same([posing.BENDS in [c.name for c in pose[k["parts"][part][0]].constraints] for part in ("Spine", "Chest")], [False, False])
    ring.location += ring.bone.matrix_local.to_3x3().inverted() @ (Vector((-0.12, 0, 0)) * size)
    moved = an_avatars_pose(rig, own)
    assert (moved["Neck"].translation - posed["Neck"].translation).length > 0.05 * size, "its ring still bends its back"
    ring.location -= ring.bone.matrix_local.to_3x3().inverted() @ (Vector((-0.12, 0, 0)) * size)
    bpy.context.scene.frame_set(15)
    assert an_avatars_pose(rig, own)["Hand_R"].to_quaternion().rotation_difference(posed["Hand_R"].to_quaternion()).angle > 0.2, "and it's still animated"
    bpy.context.scene.frame_set(5)
    for limb in ("Right arm", "Back", "Head", "Tail"):
        same(bpy.ops.hoard.turn_limb(limb=limb, ik=False), {"FINISHED"})
        still(rig, posed, f"{limb} on FK")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    same([b.name for b in rig.data.bones], own)


def controls_you_deleted_some_of():
    """Its own bones all show again once its controls are taken away, though you've deleted some of those yourself."""
    posing = importlib.import_module(f"{NAME}.posing")
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    bpy.context.view_layer.objects.active = rig
    own, rig.show_in_front = [b.name for b in rig.data.bones], False
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    parts = posing.body(rig)["parts"]
    assert all(posing._hidden(rig, its) for *_, its in parts.values()) and rig.show_in_front
    posing._cut(bpy.context, rig, {parts["Hips"][0], parts["Chest"][0]})
    same((posing.body(rig), bpy.ops.hoard.remove_controls()), ({}, {"FINISHED"}))
    same(([b.name for b in rig.data.bones], [n for n in own if posing._hidden(rig, n)], rig.show_in_front), (own, [], False))


def with_hands_and_feet(rig, toes=1):
    """Give the made-up avatar hands with fingers, and feet with this many toes, each with a mesh. {an arm or a leg: the bones it got}."""
    names, boxes = {}, []
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    edit = rig.data.edit_bones

    def chain(above, called, begins, way, longs, wide):
        """Bones in a row, each with a box round it."""
        at, way = Vector(begins), Vector(way).normalized()
        for name, long in zip(called, longs):
            bone = edit.new(name)
            bone.head, bone.tail, bone.parent = at, at + way * long, edit[above]
            boxes.append((name, at, at + way * long, wide))
            at, above = bone.tail.copy(), name
    for side, left in (("L", 1), ("R", -1)):
        hand, foot, arm = f"Hand_{side}", f"Foot_{side}", "Left" if left > 0 else "Right"
        boxes.append((hand, Vector((left * 0.66, 0, 1.5)), Vector((left * 0.74, 0, 1.5)), (0.045, 0.012)))
        names[f"{arm} arm"] = []
        for finger, begins, way, longs in (("Thumb", (0.675, -0.045, 1.495), (0.6, -0.8, -0.1), (0.025, 0.022, 0.02)), ("Index", (0.74, -0.033, 1.5), (1, -0.1, 0), (0.03, 0.022, 0.018)),
                                           ("Middle", (0.74, -0.011, 1.5), (1, 0, 0), (0.033, 0.024, 0.02)), ("Ring", (0.74, 0.011, 1.5), (1, 0, 0), (0.03, 0.022, 0.018)),
                                           ("Little", (0.74, 0.033, 1.5), (1, 0.15, 0), (0.024, 0.018, 0.015))):
            called = [f"{finger} {joint}_{side}" for joint in ("Proximal", "Intermediate", "Distal")]
            chain(hand, called, (left * begins[0], *begins[1:]), (left * way[0], *way[1:]), longs, (0.008, 0.008))
            names[f"{arm} arm"] += called
        boxes.append((foot, Vector((left * 0.1, 0.05, 0.04)), Vector((left * 0.1, -0.07, 0.04)), (0.04, 0.04)))
        called = [f"Toes_{side}"] if toes == 1 else [f"Claw {n}_{side}" for n in range(toes)]
        for n, name in enumerate(called):
            chain(foot, [name], (left * (0.1 + 0.025 * (n - (toes - 1) / 2)), -0.07, 0.03), (0, -1, 0), (0.06,), (0.04 / max(toes, 1), 0.03))
        names[f"{arm} leg"] = called
    bpy.ops.object.mode_set(mode="OBJECT")
    points, faces, on = [], [], {}
    for name, begins, ends, (wide, thick) in boxes:
        along = (ends - begins).normalized()
        aside = along.cross(Vector((0, 0, 1))).normalized()
        up, first = aside.cross(along), len(points)
        for t in (0.0, 0.5, 1.0):
            points += [begins.lerp(ends, t) + aside * a * wide + up * b * thick for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        faces += [(first, first + 1, first + 2, first + 3), (first + 11, first + 10, first + 9, first + 8)]
        faces += [(first + 4 * ring + n, first + 4 * ring + 4 + n, first + 4 * ring + 4 + (n + 1) % 4, first + 4 * ring + (n + 1) % 4) for ring in (0, 1) for n in range(4)]
        on[name] = range(first, first + 12)
    mesh = bpy.data.meshes.new("Paws")
    mesh.from_pydata(points, [], faces)
    skin = bpy.data.objects.new("Paws", mesh)
    bpy.context.scene.collection.objects.link(skin)
    skin.parent = rig
    for name, those in on.items():
        skin.vertex_groups.new(name=name).add(list(those), 1.0, "REPLACE")
    skin.modifiers.new("Armature", "ARMATURE").object = rig
    bpy.context.view_layer.update()
    return names


def one_with_paws(toes=1, **how):
    """A made-up avatar with fingers and toes, with its controls: posing.py, its armature, the bones it got, and all it had."""
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    names = with_hands_and_feet(rig, toes)
    own = [b.name for b in rig.data.bones]
    was = an_avatars_pose(rig, own)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    bpy.ops.object.mode_set(mode="OBJECT")
    still(rig, was, "nothing moves as they're added")
    return importlib.import_module(f"{NAME}.posing"), rig, names, own


def skin_of(rig, *names):
    """Where the points of its paws' mesh are that are on these bones."""
    skin = next(o for o in rig.children if o.name.startswith("Paws"))
    bpy.context.view_layer.update()
    shown, groups = skin.evaluated_get(bpy.context.evaluated_depsgraph_get()), {skin.vertex_groups[name].index for name in names}
    return [shown.matrix_world @ shown.data.vertices[v.index].co for v in skin.data.vertices if v.groups[0].group in groups]


def controls_for_the_fingers():
    """A slider closes a hand until its fingertips are at its palm, and not in it; a finger's own control curls it, and each joint turns on top."""
    posing, rig, names, own = one_with_paws()
    gripping, pose = importlib.import_module(f"{NAME}.gripping"), rig.pose.bones
    hands = gripping.hands(rig)
    same(({limb: list(k["fingers"]) for limb, k in hands.items()}, posing.lacking(rig)), ({"Left arm": list(gripping.FINGERS), "Right arm": list(gripping.FINGERS)}, False))
    same([posing._hidden(rig, name) for limb in hands for name in names[limb]], [True] * 30, "its own bones there are hidden")
    rest = an_avatars_pose(rig, own)

    def slide(limb, **to):
        """Move a hand's sliders."""
        for name, value in to.items():
            pose[hands[limb]["hold"]][name] = value
        rig.update_tag()
        bpy.context.view_layer.update()
    for limb, side, left in (("Left arm", "L", 1), ("Right arm", "R", -1)):
        slide(limb, Fist=1.0)
        for finger in gripping.FINGERS[1:]:
            tip = skin_of(rig, f"{finger} Distal_{side}")
            under = [p for p in tip if 0.66 < left * p.x < 0.74]
            highest = max(p.z for p in under)
            assert under and 1.455 < highest < 1.489, (limb, finger, round(highest, 4))   # (its palm's at 1.488)
        folded = an_avatars_pose(rig, own)
        slide(limb, Thumb=1.0)
        thumb = [p for p in skin_of(rig, f"Thumb Distal_{side}", f"Thumb Intermediate_{side}")]
        assert min(p.z for p in thumb) < 1.475 and max(p.y for p in thumb) > -0.045, (limb, "its thumb lies over them")
        same([n for n, m in an_avatars_pose(rig, own).items() if (m.translation - folded[n].translation).length > 1e-5 and not n.startswith("Thumb")], [], "and only that")
        wide = lambda: abs((pose[f"Index Distal_{side}"].tail - pose[f"Little Distal_{side}"].tail).y)   # noqa: B023, E731
        slide(limb, Fist=0.0, Thumb=0.0)
        before = wide()
        slide(limb, Spread=1.0)
        assert wide() > before + 0.03, (before, wide())
        slide(limb, Spread=-1.0)
        assert abs(wide() - 0.066) < 1e-3, ("side by side", before, wide())
        slide(limb, Spread=0.0)
        still(rig, rest, "as it was")
    # a finger's own control, and its joints
    curl, fk = (hands["Left arm"]["fingers"]["Index"][part] for part in ("curl", "fk"))
    pose[curl].rotation_euler.x = radians(45)
    bpy.context.view_layer.update()
    half = (pose["Index Distal_L"].tail - rest["Index Distal_L"].translation).length
    slide("Left arm", Fist=0.5)
    pose[fk[1][0]].rotation_euler.x = radians(20)
    both = an_avatars_pose(rig, own)
    assert half > 0.02 and (both["Index Distal_L"].translation - rest["Index Distal_L"].translation).length > 0.02
    pose[fk[1][0]].rotation_euler.x = 0.0
    slide("Left arm", Fist=1.0)
    full = an_avatars_pose(rig, own)
    pose[curl].rotation_euler.x = radians(90)
    bpy.context.view_layer.update()
    still(rig, full, "no more than all the way", 1e-5)
    # Blender's Auto IK, whatever its slider and its control do
    pose[curl].rotation_euler.x = radians(20)
    rig.pose.use_auto_ik = True
    for much in (0.0, 0.5):
        slide("Left arm", Fist=much)
        before = an_avatars_pose(rig, own)
        for aside in (0.003, -0.004):
            tip = pose[fk[2][0]]
            off, far = pulled(rig, tip.name, (pose[fk[0][0]].head - tip.tail) * 0.25 + Vector((0, aside, 0)))   # (towards its knuckle, where any finger gets to)
            assert off < 0.03 * far, (much, aside, off / far)
        same([n for n, m in an_avatars_pose(rig, own).items() if (m.translation - before[n].translation).length > 1e-5 and not n.startswith("Index")], [], "only that finger")
        for link, _ in fk:
            pose[link].rotation_euler = (0, 0, 0)
        still(rig, before, "and nothing's left of it")
    rig.pose.use_auto_ik = False
    # off, and on again, in the pose it's in
    pose[curl].rotation_euler = (radians(30), 0, radians(12))
    pose[fk[2][0]].rotation_euler.z = 0.3
    slide("Left arm", Fist=0.4, Spread=0.5)
    posed = an_avatars_pose(rig, own)
    for on in (False, True, False, True):
        same((bpy.ops.hoard.turn_fingers(limb="Left arm", on=on), gripping.follows(rig, hands["Left arm"])), ({"FINISHED"}, on))
        still(rig, posed, f"on: {on}")
        same(([posing._hidden(rig, n) for n in names["Left arm"]], posing._hidden(rig, curl)), ([on] * 15, not on))
    same(bpy.ops.hoard.turn_limb(limb="Left arm", ik=False), {"FINISHED"})
    still(rig, posed, "its arm goes from one to the other, and its fingers stay")
    bpy.ops.hoard.turn_fingers(limb="Right arm", on=False)
    pose["Ring Proximal_R"].rotation_mode = "XYZ"
    pose["Ring Proximal_R"].rotation_euler.x = 0.5
    posed = an_avatars_pose(rig, own)
    bpy.ops.hoard.turn_fingers(limb="Right arm", on=True)
    still(rig, posed, "turned by its own bone, then by its controls")
    same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones], [n for n in own if posing._hidden(rig, n)], [c.name for b in pose for c in b.constraints]), ({"FINISHED"}, own, [], []))
    still(rig, posed, "without them")


def hand_poses():
    """Hoard's own: on the hands you choose, keyframed when Blender does that by itself, and as pose assets that go when the controls do."""
    posing, rig, names, own = one_with_paws()
    gripping, pose, scene, ask = importlib.import_module(f"{NAME}.gripping"), rig.pose.bones, bpy.context.scene, bpy.context.window_manager.hoard
    hands, rest = gripping.hands(rig), an_avatars_pose(rig, own)
    bent = lambda finger, side: round(degrees((pose[f"{finger} Distal_{side}"].y_axis).angle(rest[f"{finger} Distal_{side}"].to_3x3() @ Vector((0, 1, 0)))))   # noqa: E731
    ask.hands = "LEFT"
    same(bpy.ops.hoard.strike_pose(pose="POINT"), {"FINISHED"})
    bpy.context.view_layer.update()
    assert bent("Middle", "L") > 100 and bent("Index", "L") < 1 and bent("Middle", "R") < 1, (bent("Middle", "L"), bent("Index", "L"), bent("Middle", "R"))
    ask.hands = "BOTH"
    for name in gripping.POSES:
        same(bpy.ops.hoard.strike_pose(pose=name), {"FINISHED"})
        bpy.context.view_layer.update()
        for finger in gripping.FINGERS:   # (one hand is the other's mirror)
            a, b = (pose[f"{finger} Distal_{side}"].tail for side in "LR")
            assert (Vector((-a.x, a.y, a.z)) - b).length < 1e-4, (name, finger, a[:], b[:])
    same((bpy.ops.hoard.strike_pose(pose="NONE"), bool(rig.animation_data and rig.animation_data.action)), ({"CANCELLED"}, False))
    # keyframed, when Blender does that
    scene.tool_settings.use_keyframe_insert_auto = True
    for frame, name in ((1, "OPEN"), (20, "FIST")):
        scene.frame_set(frame)
        bpy.ops.hoard.strike_pose(pose=name)
    scene.tool_settings.use_keyframe_insert_auto = False
    far = []
    for frame in (1, 10, 20):
        scene.frame_set(frame)
        far.append(bent("Index", "R"))
    assert far[0] < 10 < far[1] < far[2], far
    rig.animation_data.action = None
    # in the pose library
    before = set(bpy.data.actions)
    same([bpy.ops.hoard.keep_poses() for _ in range(2)], [{"FINISHED"}] * 2)
    kept = set(bpy.data.actions) - before
    same((len(kept), {a.asset_data is not None and tuple(a.preview.image_size) for a in kept}), (6, {(gripping.PICTURE,) * 2}), "one of each, with its picture")
    for action in kept:
        name = action[gripping.POSED].partition("|")[0]
        for limb in hands:
            gripping.strike(bpy.context, rig, limb, name)
        want = an_avatars_pose(rig, own)
        for limb in hands:
            gripping.strike(bpy.context, rig, limb, "FIST" if name != "FIST" else "OPEN")
            pose[hands[limb]["hold"]]["Fist"] = 0.5
        rig.pose.apply_pose_from_action(action)
        rig.update_tag()
        still(rig, want, name)
    held = next(a for a in kept if a[gripping.POSED].startswith("PEACE"))
    other = bpy.data.objects.new("Else", None)
    other.animation_data_create().nla_tracks.new().strips.new("Peace", 1, held)
    for limb in hands:
        bpy.ops.hoard.turn_fingers(limb=limb, on=False)
    same(bpy.ops.hoard.strike_pose(pose="FIST"), {"CANCELLED"}, "its fingers don't follow their controls")
    same((bpy.ops.hoard.remove_controls(), set(bpy.data.actions) - before), ({"FINISHED"}, {held}), "one you use stays")


def controls_for_the_feet():
    """Turn a heel's control, and the foot rolls: back on its heel, over its ball with its toes flat, then over their tips, and its ring stays."""
    for toes in (1, 3, 0):
        posing, rig, names, own = one_with_paws(toes)
        stepping, pose, limbs = importlib.import_module(f"{NAME}.stepping"), rig.pose.bones, posing.kept(rig)
        k = stepping.feet(rig)
        same(({limb: [its for *_, its in foot["each"]] for limb, foot in k.items()}, posing.lacking(rig)), ({limb: names[limb] for limb in ("Left leg", "Right leg")}, False))
        foot, hold, roll = limbs["Left leg"]["bones"][2], pose[limbs["Left leg"]["hold"]], pose[k["Left leg"]["roll"]]
        rest, ring = an_avatars_pose(rig, own), hold.matrix.copy()
        ball = [name for name in names["Left leg"]]
        low = lambda *of: min(p.z for p in skin_of(rig, *of))   # noqa: B023, E731
        turned = lambda name: round(degrees(pose[name].matrix.to_quaternion().rotation_difference(rest[name].to_quaternion()).angle))   # noqa: B023, E731
        for angle, its, tips, lowest in ((20, 20, 0, 0), (40, 40, 0, 0), (-20, 20, 20, 0), (-45, 45, 45, 0), (70, 70, 25, None)):
            roll.rotation_euler.x = radians(angle)
            bpy.context.view_layer.update()
            if not toes and angle > 0:
                tips = its   # (with no toes, all of it goes over its tip)
            same((turned(foot), {turned(name) for name in ball}), (its, {tips} if ball else set()), (toes, angle))
            floor = low(foot, *ball)
            assert lowest is None or abs(floor) < 0.012, (toes, angle, floor)
            if angle > 0:
                assert pose[foot].head.z > rest[foot].translation.z + 0.01, "its heel's up"
            same([round(v, 4) for row in hold.matrix for v in row], [round(v, 4) for row in ring for v in row], "its ring's where it was")
        # as its leg goes from one to the other
        roll.rotation_euler.x = radians(30)
        reach_up(rig, limbs["Left leg"], 0.2)
        if toes:
            pose[k["Left leg"]["toes"]].rotation_quaternion = Euler((-0.4, 0, 0)).to_quaternion()
            bpy.context.view_layer.update()
            for control, *_ in k["Left leg"]["each"][:1]:
                pose[control].rotation_mode = "XYZ"
                pose[control].rotation_euler.x = -0.5
        posed = an_avatars_pose(rig, own)
        for how in ({"ik": False}, {"ik": True}, {"ik": False, "off": True}, {"ik": True}, {"ik": False, "off": True}, {"ik": False}, {"ik": True}):
            same(bpy.ops.hoard.turn_limb(limb="Left leg", **how), {"FINISHED"})
            still(rig, posed, f"{toes} toes: {how}")
            off = bool(how.get("off"))
            same((posing._hidden(rig, roll.name), [posing._hidden(rig, n) for n in names["Left leg"]]), (not how["ik"], [not off] * toes))
        assert abs(degrees(roll.rotation_euler.x) - 30) < 0.01, "it's rolled as it was"
        pose[k["Right leg"]["roll"]].rotation_euler.x = radians(50)
        posed = an_avatars_pose(rig, own)
        same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones], [n for n in own if posing._hidden(rig, n)], [c.name for b in pose for c in b.constraints]), ({"FINISHED"}, own, [], []))
        still(rig, posed, f"{toes} toes: without them")
        bpy.data.objects.remove(rig)


def a_foot_whose_toes_are_animated():
    """It keeps its animation, and its leg the controls it has always had."""
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    posing, stepping = (importlib.import_module(f"{NAME}.{name}") for name in ("posing", "stepping"))
    with_hands_and_feet(rig)
    toe = rig.pose.bones["Toes_L"]
    toe.rotation_mode = "XYZ"
    for frame, much in ((1, 0.0), (10, 0.6)):
        toe.rotation_euler.x = much
        toe.keyframe_insert("rotation_euler", frame=frame)
    bpy.context.scene.frame_set(10)
    was = an_avatars_pose(rig, [b.name for b in rig.data.bones])
    same((bpy.ops.hoard.add_controls(), list(stepping.feet(rig)), posing.lacking(rig), len(posing.kept(rig))), ({"FINISHED"}, ["Right leg"], False, 4))
    still(rig, was, "its toes are where its animation has them")
    same(those_that_show(rig, ["Toes_L", "Toes_R", "Foot_L", "Head"]), {"Toes_L"}, "no control turns those, so they show")


def shoulders_go_with_their_hands():
    """Raise a hand, and its shoulder goes up a little way with it; lower it, and it's back. Its own control still turns it, and its arm on FK doesn't."""
    posing, rig, names, own = one_with_paws()
    pose, limbs = rig.pose.bones, posing.kept(rig)
    size, rest = max(rig.dimensions) / max(rig.scale), an_avatars_pose(rig, own)
    for limb, side, left in (("Left arm", "L", 1), ("Right arm", "R", -1)):
        hold, upper = pose[limbs[limb]["hold"]], f"Upper Arm_{side}"

        def goes(*way):   # (to somewhere, as far from its shoulder as this)
            """How far up, ahead and out the arm begins, with its hand there."""
            hold.matrix = Matrix.Translation(rest[upper].translation + Vector(way)) @ hold.bone.matrix_local.to_3x3().to_4x4()   # noqa: B023
            bpy.context.view_layer.update()
            far = (pose[upper].matrix.translation - rest[upper].translation) / size   # noqa: B023
            return [round(v, 3) for v in (far.z, -far.y, left * far.x)]   # noqa: B023
        up, ahead, down, rests = goes(0, 0, 0.45), goes(0, -0.45, 0), goes(0, 0, -0.45), goes(left * 0.5, 0, 0)
        assert up[0] > 0.015 and abs(up[1]) < 0.004, (limb, "up", up)
        assert ahead[1] > 0.008 and abs(ahead[0]) < 0.004, (limb, "ahead", ahead)
        assert -0.012 < down[0] < -0.001, (limb, "down", down)
        same(rests, [0, 0, 0], "and it's back")
        hold[posing.SHRUG] = 0.0
        rig.update_tag()
        same(goes(0, 0, 0.45), [0, 0, 0], "none of it")
        hold[posing.SHRUG] = 0.5
        rig.update_tag()
        goes(left * 0.1, -0.1, 0.4)
        control = pose[posing.body(rig)["parts"][f"{limb.split()[0]}Shoulder"][0]]
        before = pose[upper].matrix.translation.copy()
        control.rotation_mode = "XYZ"
        control.rotation_euler = (0.1, 0.0, 0.2)
        bpy.context.view_layer.update()
        assert (pose[upper].matrix.translation - before).length > 0.005 * size, "its own control turns it as well"
        posed = an_avatars_pose(rig, own)
        for how in ({"ik": False}, {"ik": True}, {"ik": False, "off": True}, {"ik": True}):
            same(bpy.ops.hoard.turn_limb(limb=limb, **how), {"FINISHED"})
            still(rig, posed, f"{limb}: {how}")
    bpy.ops.hoard.turn_body(on=False)
    still(rig, posed, "its body off")
    same(bpy.ops.hoard.turn_limb(limb="Left arm", ik=False), {"FINISHED"})
    still(rig, posed, "and its arm on FK")
    bpy.ops.hoard.turn_body(on=True)
    still(rig, posed, "its body on")
    same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones]), ({"FINISHED"}, own))
    still(rig, posed, "without them")


def as_they_were_in_0_18(posing, rig):
    """Turn the controls an avatar was just given into what Hoard for Blender 0.18 gave it: its hips turn round themselves, and its tail has nothing that
    curls it, goes with its hips as they turn, and its tip with them."""
    pivoting, riding = (importlib.import_module(f"{NAME}.{name}") for name in ("pivoting", "riding"))
    bones, pose, k = rig.data.bones, rig.pose.bones, posing.body(rig)
    marks = {bone.name: str(bone.get(posing.PART) or "").partition("|") for bone in bones}
    those = {name for name, (whose, _, part) in marks.items() if (whose, part) in ((posing.BODY, "middle"), (posing.BODY, "goes"))
             or whose.startswith(posing.TAIL) and (part in ("curl", "bend", "fk still") or part.startswith("turn ") or whose.endswith(" space"))}
    parents = {}
    for bone in bones:
        above = bone.parent
        while above and above.name in those:
            above = None if marks[above.name][2] == "goes" else above.parent
        if bone.parent and bone.parent != above and bone.name not in those:
            parents[bone.name] = above.name if above else k["move"]
    for one in posing.tails(rig).values():
        parents[one["hold"]] = rig.data.bones[one["bones"][0]].parent.name
    for bone in pose:
        for c in [c for c in bone.constraints if getattr(c, "subtarget", "") in those]:
            c.driver_remove("influence")
            bone.constraints.remove(c)
    posing._cut(bpy.context, rig, those)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, inside in parents.items():
        rig.data.edit_bones[bone].parent = rig.data.edit_bones[inside]
    bpy.ops.object.mode_set(mode="OBJECT")
    del pose[posing.body(rig)["move"]][pivoting.ROUND]
    for one in posing.tails(rig).values():
        for bone, name in ((one["hold"], riding.WITH), (one["fk"][0][0], posing.ALONG)):
            if name in pose[bone]:
                del pose[bone][name]
    bpy.context.view_layer.update()


def controls_from_0_18():
    """One given its controls by 0.18, and posed: its tail gets what curls it, and its hips what they can turn round, and nothing moves on any frame."""
    posing, pivoting, riding = (importlib.import_module(f"{NAME}.{name}") for name in ("posing", "pivoting", "riding"))
    for case in ("posed", "on FK", "off", "animated", "animated on FK"):
        rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
        with_a_tail(rig)
        bpy.context.view_layer.objects.active = rig
        own, size = [b.name for b in rig.data.bones], max(rig.dimensions) / max(rig.scale)
        same(bpy.ops.hoard.add_controls(), {"FINISHED"})
        as_they_were_in_0_18(posing, rig)
        pose, k, (tail, one) = rig.pose.bones, posing.body(rig), *posing.tails(rig).items()
        same((posing.lacking(rig), pivoting.ROUND in pose[k["move"]], one["curl"], riding.WITH in pose[one["hold"]]), (True, False, None, False))
        if "FK" in case or case == "off":
            same(bpy.ops.hoard.turn_limb(limb=tail, ik=False, off=case == "off"), {"FINISHED"})
        move, tip, link = pose[k["move"]], pose[one["hold"]], pose[one["fk"][1][0]]
        scene, each = bpy.context.scene, {}
        for frame, much in ((1, 0.2), (20, 0.9)) if "animated" in case else ((1, 0.6),):
            move.rotation_quaternion = Euler((much, 0.1, 0.5 * much)).to_quaternion()
            tip.location = Vector((0.06, 0.04, 0.05)) * size * much
            link.rotation_quaternion = Euler((0.3 * much, 0, 0.5 * much)).to_quaternion()
            pose[one["bones"][2]].rotation_quaternion = Euler((0.2, 0.3 * much, 0)).to_quaternion()
            for bone, what in ((move, "rotation_quaternion"), (tip, "location"), (link, "rotation_quaternion")) if "animated" in case else ():
                bone.keyframe_insert(what, frame=frame)
        bpy.context.view_layer.update()
        for frame in (1, 8, 20) if "animated" in case else ():
            scene.frame_set(frame)
            each[frame] = an_avatars_pose(rig, own)
        posed = an_avatars_pose(rig, own)
        same((bpy.ops.hoard.add_controls(), posing.lacking(rig)), ({"FINISHED"}, False), case)
        still(rig, posed, f"{case}: in its pose", 5e-4)
        one = posing.tails(rig)[tail]
        same((move[pivoting.ROUND], tip[riding.WITH], one["curl"], posing._hidden(rig, one["curl"])), (0, riding.HIPS, "Tail curl", "FK" not in case), case)
        for frame, there in each.items():
            scene.frame_set(frame)
            still(rig, there, f"{case}: and on frame {frame}", 5e-4)
        same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones]), ({"FINISHED"}, own))
        bpy.data.objects.remove(rig)


def as_they_were_in_0_17(posing, rig):
    """Turn the controls an avatar was just given into what Hoard for Blender 0.17 gave it: its hands and feet only go with the circle on the floor, and its
    chest's ring can't be turned."""
    as_they_were_in_0_18(posing, rig)
    turning = importlib.import_module(f"{NAME}.turning")
    riding, bones = importlib.import_module(f"{NAME}.riding"), rig.data.bones
    k, top = posing.body(rig), posing.head(rig)
    those = {bone.name for bone in bones if str(bone.get(posing.PART) or "").partition("|")[0].endswith(" space") or bone.get(posing.PART) in ("Head|space", "Head|seen")
             or str(bone.get(posing.PART) or "").endswith(("|fk still", "|shown", "|beyond"))}
    parents = {kid.name: k["root"] if " space" in bones[name][posing.PART] else top["top"][0] if bones[name][posing.PART] == "Head|space" else bones[name].parent.name
               for name in those for kid in bones[name].children}
    for c in rig.pose.bones[top["bend"][0]].constraints:
        if getattr(c, "subtarget", "") == top["seen"]:
            c.subtarget = top["hold"]
    for bone in rig.pose.bones:
        for c in [c for c in bone.constraints if c.name.startswith(turning.TURNED)]:
            c.driver_remove("influence")
            bone.constraints.remove(c)
    ring = rig.pose.bones[k["reach"]]
    ring.lock_rotation, ring.lock_rotation_w, ring.custom_shape_transform = (True, True, True), True, None
    posing._cut(bpy.context, rig, those)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, inside in parents.items():
        rig.data.edit_bones[bone].parent = rig.data.edit_bones[inside]
    bpy.ops.object.mode_set(mode="OBJECT")
    for bone in rig.pose.bones:
        for name in (riding.WITH, posing.ALONG):
            if name in bone:
                del bone[name]
    bpy.context.view_layer.update()


def as_they_were_in_0_16(posing, rig):
    """Turn the controls an avatar was just given into what Hoard for Blender 0.16 gave it: none for its fingers, heels and toes, and shoulders that stay."""
    as_they_were_in_0_17(posing, rig)
    beside = [importlib.import_module(f"{NAME}.{name}") for name in ("gripping", "stepping", "shrugging")]
    limbs, whose = posing.kept(rig), lambda bone: str(bone.get(posing.PART) or "").partition("|")[0]
    those = {bone.name for bone in rig.data.bones if any(whose(bone).startswith(f"{side} ") and whose(bone) not in posing.LIMBS for side in ("Left", "Right"))}
    parents = {}
    for bone in rig.data.bones:
        above = bone.parent
        while above and above.name in those:
            above = above.parent
        if bone.parent and bone.parent != above and bone.name not in those:
            parents[bone.name] = above.name
    for limb, k in limbs.items():
        if k["ankle"]:
            beside[1]._reaches(rig, k, k["ankle"], k["hold"])
        for name in (beside[0].FIST, beside[0].THUMB, beside[0].SPREAD, beside[0].HELD, posing.SHRUG):
            if name in rig.pose.bones[k["hold"]]:
                del rig.pose.bones[k["hold"]][name]
    for bone in rig.pose.bones:
        for c in [c for c in bone.constraints if getattr(c, "subtarget", "") in those]:
            c.driver_remove("influence")
            bone.constraints.remove(c)
        if posing._hidden(rig, bone.name) and bone.name.split("_")[0].split()[-1] in ("Proximal", "Intermediate", "Distal", "Toes"):
            posing._hide(rig, bone.name, False)
    posing._cut(bpy.context, rig, those)
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, inside in parents.items():
        rig.data.edit_bones[bone].parent = rig.data.edit_bones[inside]
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()


def controls_from_0_16():
    """One given its controls by 0.16, and posed: it gets those for its fingers, its feet and its shoulders, and nothing moves, whatever it's on. Where
    an arm or the body's animated, the shoulder stays as it is until you say so."""
    for case in ("posed", "on FK", "off", "animated", "its body animated"):
        posing, rig, names, own = one_with_paws()
        as_they_were_in_0_16(posing, rig)
        beside, pose, limbs = [importlib.import_module(f"{NAME}.{name}") for name in ("gripping", "stepping")], rig.pose.bones, posing.kept(rig)
        same((posing.lacking(rig), beside[0].hands(rig), beside[1].feet(rig), posing.SHRUG in pose[limbs["Left arm"]["hold"]], len(limbs)), (True, {}, {}, False, 4))
        left, foot = pose[limbs["Left arm"]["hold"]], pose[limbs["Right leg"]["hold"]]
        reach_up(rig, limbs["Left arm"], 0.6)
        left.rotation_quaternion = Euler((0.3, 0.8, 0.2)).to_quaternion()
        foot.rotation_quaternion = Euler((0.4, 0.2, 0.3)).to_quaternion()
        reach_up(rig, limbs["Right leg"], 0.2)
        for name, turn in (("Index Proximal_L", 0.7), ("Thumb Distal_R", 0.4), ("Toes_L", 0.3), ("Toes_R", -0.3)):
            pose[name].rotation_quaternion = Euler((turn, 0.1, 0.1)).to_quaternion()
        if case in ("on FK", "off"):
            for limb in ("Left arm", "Right leg"):
                same(bpy.ops.hoard.turn_limb(limb=limb, ik=False, off=case == "off"), {"FINISHED"})
        each, scene = {}, bpy.context.scene
        for frame, far in ((1, 0.0), (20, -0.25)) if "animated" in case else ():
            if case == "animated":
                reach_up(rig, limbs["Left arm"], far)
                left.keyframe_insert("location", frame=frame)
            else:
                spine = pose[posing.body(rig)["parts"]["Spine"][0]]
                spine.rotation_mode, spine.rotation_euler = "XYZ", (far, 0, 2 * far)
                spine.keyframe_insert("rotation_euler", frame=frame)
        for frame in (1, 8, 20) if "animated" in case else ():
            scene.frame_set(frame)
            each[frame] = an_avatars_pose(rig, own)
        posed = an_avatars_pose(rig, own)
        same((bpy.ops.hoard.add_controls(), posing.lacking(rig), len(beside[0].hands(rig)), len(beside[1].feet(rig))), ({"FINISHED"}, False, 2, 2), case)
        still(rig, posed, f"{case}: in its pose")
        same(left[posing.SHRUG], 0.0 if "animated" in case else 0.5, case)
        for frame, there in each.items():
            scene.frame_set(frame)
            still(rig, there, f"and on frame {frame}")
        posed = an_avatars_pose(rig, own)
        for limb, ik in (("Left arm", True), ("Right leg", True), ("Left arm", False), ("Right leg", False)) if not each else ():
            same(bpy.ops.hoard.turn_limb(limb=limb, ik=ik), {"FINISHED"})
            still(rig, posed, f"{case}: {limb}, {ik}")
        same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones]), ({"FINISHED"}, own))
        still(rig, posed, f"{case}: without them")
        bpy.data.objects.remove(rig)


def hands_go_with_what_you_choose():
    """A hand goes with the hips, the chest, the head, the circle on the floor or nothing, a foot with what it can, an elbow with its hand too, and the head
    with the circle: each stays where it is as you choose, and from then on goes along with that, and with nothing else."""
    posing, rig, names, own = one_with_paws()
    riding = importlib.import_module(f"{NAME}.riding")
    pose, limbs, k = rig.pose.bones, posing.kept(rig), posing.body(rig)
    left, foot, elbow, ring = pose[limbs["Left arm"]["hold"]], pose[limbs["Right leg"]["hold"]], pose[limbs["Left arm"]["aim"]], pose[posing.head(rig)["hold"]]
    can = riding.controls(rig)
    same([sorted(can[bone.name]) for bone in (left, foot, elbow, ring)], [[0, 1, 2, 3, 4], [0, 1, 2], [0, 1, 2, 3, 5], [1, 3]])
    same(([bone[riding.WITH] for bone in (left, foot, elbow, ring)], len(can), posing.lacking(rig)), ([1, 1, 1, 3], 9, False), "what each did before")
    reach_up(rig, limbs["Left arm"], 0.5)
    left.rotation_quaternion = Euler((0.3, 0.4, 0.2)).to_quaternion()
    root, move, chest = pose[k["root"]], pose[k["move"]], pose[k["parts"]["UpperChest" if "UpperChest" in k["parts"] else "Chest"][0]]
    root.location, root.rotation_quaternion = (0.2, 0.1, 0.0), Euler((0, 0, 0.4)).to_quaternion()
    move.rotation_quaternion = Euler((0.2, 0.1, 0.1)).to_quaternion()
    chest.rotation_quaternion = Euler((0.2, 0.3, 0.1)).to_quaternion()
    movers = {riding.FLOOR: root, riding.HIPS: move, riding.CHEST: chest, riding.FACE: ring, riding.END: left}

    def goes(control, to):
        """Choose what a control goes with, and say which of those that are moved take it along as far as they're moved themselves."""
        posed, was = an_avatars_pose(rig, own), control.matrix.copy()
        said = riding.go(bpy.context, rig, {control.name}, to)
        still(rig, posed, f"{control.name} goes with {to}: nothing moves", 1e-4)
        assert (control.matrix.translation - was.translation).length < 1e-4, (control.name, to)
        out = []
        for what, mover in movers.items():
            if mover == control:
                continue
            before, at = control.matrix.translation.copy(), mover.location.copy()
            turned = mover.rotation_quaternion.copy()
            mover.rotation_quaternion = turned @ Euler((0.0, 0.0, 0.5)).to_quaternion()
            if not any(mover.lock_location):
                mover.location = at + Vector((0.1, 0.05, 0.07))
            bpy.context.view_layer.update()
            if (control.matrix.translation - before).length > 1e-4:
                out.append(what)
            mover.location, mover.rotation_quaternion = at, turned
            bpy.context.view_layer.update()
        return said, out
    same([goes(left, to) for to in (0, 2, 3, 4, 1)], [(1, []), (1, [1, 2]), (1, [1, 2, 3, 4]), (1, [1, 2, 3, 4]), (1, [1])], "the chest leans a little to the head")
    same([goes(foot, to) for to in (2, 0, 1, 3)], [(1, [1, 2]), (1, []), (1, [1]), (0, [1])], "a foot doesn't go with the chest")
    same([goes(elbow, to) for to in (5, 3, 0, 1)], [(1, [1, 5]), (1, [1, 2, 3, 4]), (1, []), (1, [1])])
    same(goes(ring, 1), (1, [1]))
    # with its elbow on its hand, and its hand on its chest, it's turned from one to the other and back
    riding.go(bpy.context, rig, {left.name}, riding.CHEST)
    riding.go(bpy.context, rig, {elbow.name}, riding.END)
    posed = an_avatars_pose(rig, own)
    for how in ({"ik": False}, {"ik": True}, {"ik": False, "off": True}, {"ik": True}):
        same(bpy.ops.hoard.turn_limb(limb="Left arm", **how), {"FINISHED"})
        still(rig, posed, f"{how}")
    for on in (False, True):
        bpy.ops.hoard.turn_body(on=on)
        still(rig, posed, f"its body {on}")
    # its name's changed, or the circle is gone: it goes with what it did, once that's back
    left.name = "My hand"
    chest.rotation_quaternion = Euler((0.5, 0.0, 0.1)).to_quaternion() @ chest.rotation_quaternion
    bpy.context.view_layer.update()
    same(riding.controls(rig)["My hand"][riding.CHEST], k["parts"]["UpperChest" if "UpperChest" in k["parts"] else "Chest"][2])
    posed = an_avatars_pose(rig, own)
    same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones], len(rig.animation_data.drivers)), ({"FINISHED"}, own, 0))
    still(rig, posed, "without them")


def the_chests_ring_turns():
    """Turn the ring at the chest, and the chest turns as far, each bone of the back an equal part of it; moved as well, the back still bends to it. The ring's
    drawn round the chest, and goes on with your mouse past where the back reaches. Its pose is kept from IK to FK and back."""
    posing, rig, names, own = one_with_paws()
    pose, k = rig.pose.bones, posing.body(rig)
    back = [k["parts"][part][2] for part in posing.BACK if part in k["parts"]]
    ring, rest, size = pose[k["reach"]], an_avatars_pose(rig, own), max(rig.dimensions) / max(rig.scale)
    same((tuple(ring.lock_rotation), len(back) > 1), ((False, False, False), True))
    facing = lambda there, name: there[name].to_quaternion() @ rest[name].to_quaternion().inverted()   # noqa: E731
    for around, much in (((0, 0, 1), 0.9), ((1, 0, 0), 0.6), ((0, 1, 0), 0.5)):   # (in its armature: round, over and aside)
        turn = Matrix.Rotation(much, 3, Vector(around))
        to = ring.bone.matrix_local.to_3x3()
        ring.rotation_quaternion = (to.inverted() @ turn @ to).to_quaternion()
        there = an_avatars_pose(rig, own)
        for n, name in enumerate(back, 1):
            axis, angle = facing(there, name).to_axis_angle()
            assert abs(angle - much * n / len(back)) < 0.02 and axis.dot(Vector(around)) > 0.99, (around, name, angle, axis)
        drawn = ring.custom_shape_transform.matrix
        assert drawn.to_quaternion().rotation_difference((turn.to_4x4() @ ring.bone.matrix_local).to_quaternion()).angle < 0.02, "drawn as it's turned"
        top = pose[k["parts"][next(part for part in reversed(posing.BACK) if part in k["parts"])][0]]
        assert (drawn.translation - top.tail).length < 1e-3 * size, "round the chest"
    ring.location += ring.bone.matrix_local.to_3x3().inverted() @ Vector((0.05 * size, 0, -0.03 * size))
    k["parts"] and setattr(pose[k["parts"]["Spine"][0]], "rotation_quaternion", Euler((0.1, 0.1, 0.2)).to_quaternion())
    posed = an_avatars_pose(rig, own)
    for limb, ik in (("Back", False), ("Back", True)):
        same(bpy.ops.hoard.turn_limb(limb=limb, ik=ik), {"FINISHED"})
        still(rig, posed, f"its back, {ik}")
    assert ring.matrix_basis.to_quaternion().angle < 1e-4, "its controls have what it was turned by"
    for on in (False, True):
        bpy.ops.hoard.turn_body(on=on)
        still(rig, posed, f"its body {on}")
    # far past where the back reaches
    before = ring.custom_shape_transform.matrix.translation.copy()
    for far in (0.5, 1.0):
        ring.location += Vector((0.5 * size, 0, 0))
        bpy.context.view_layer.update()
    went = ring.custom_shape_transform.matrix.translation - before
    assert went.length > 0.8 * size, ("it's drawn where it goes", went.length / size)
    ring.keyframe_insert("rotation_quaternion", frame=1)
    posed = an_avatars_pose(rig, own)
    same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones], len(rig.animation_data.drivers)), ({"FINISHED"}, own, 0))
    still(rig, posed, "without them")


def controls_are_sorted():
    """An avatar's controls are in a collection for each part, to show or hide; each joined bone is a circle round what's on it, but for one you gave a shape of
    your own. Choosing what those selected go with is a button."""
    posing, rig, names, own = one_with_paws()
    sorting, riding = (importlib.import_module(f"{NAME}.{name}") for name in ("sorting", "riding"))
    pose, limbs, k = rig.pose.bones, posing.kept(rig), posing.body(rig)
    parts = sorting.parts(rig)
    same((list(parts), rig.data.collections.get(posing.CONTROLS)), (["Body", "Arms", "Legs", "Fingers"], None))
    there = {part: {bone.name for bone in one.bones} for part, one in parts.items()}
    for part, bone in (("Body", k["reach"]), ("Body", k["root"]), ("Body", k["parts"]["LeftShoulder"][0]), ("Arms", limbs["Left arm"]["hold"]), ("Arms", limbs["Right arm"]["fk"][1][0]),
                       ("Legs", limbs["Left leg"]["aim"])):
        same([one for one in there if bone in there[one]], [part], bone)
    assert all(posing.PART in rig.data.bones[bone] for its in there.values() for bone in its) and len(there["Fingers"]) > 20
    for control in (k["hold"], *(control for control, _ in limbs["Left arm"]["fk"])):
        bone = pose[control]
        same((bone.custom_shape[posing.SHAPE], bone.use_custom_shape_bone_size), ("link", False), control)
        wide, long, other = bone.custom_shape_scale_xyz
        assert abs(long - bone.bone.length) < 1e-5 * long and wide == other and 0 < wide < 2 * long, (control, wide, long)
    left, right, leg = limbs["Left arm"]["hold"], limbs["Right arm"]["hold"], limbs["Left leg"]["hold"]
    picked(rig, left)
    (pose[right] if hasattr(pose[right], "select") else rig.data.bones[right]).select = True
    same((bpy.ops.hoard.go_with(to=riding.HIPS), [pose[bone][riding.WITH] for bone in (left, right, leg)]), ({"FINISHED"}, [riding.HIPS] * 2 + [riding.FLOOR]))
    same(bpy.ops.hoard.go_with(to=riding.HIPS), {"CANCELLED"}, "there's nothing to do")
    # one you've given a shape of your own, and a collection you've renamed, stay yours as some of it's added again
    mine = bpy.data.objects.new("Mine", None)
    link = limbs["Left leg"]["fk"][0][0]
    pose[link].custom_shape, sorting.parts(rig)["Body"].name = mine, "My body"
    roll = next(bone.name for bone in rig.data.bones if bone.get(posing.PART) == "Left foot|roll")
    bpy.ops.object.mode_set(mode="OBJECT")
    posing._cut(bpy.context, rig, {roll})
    same((bpy.ops.hoard.add_controls(), pose[link].custom_shape, [c.name for c in rig.data.collections if c.name == "My body"], rig.data.collections.get(posing.CONTROLS)), ({"FINISHED"}, mine, ["My body"], None))
    same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones]), ({"FINISHED"}, own))
    same([c.name for c in rig.data.collections if posing.CONTROLS in c.name], [])


def controls_from_0_17():
    """One given its controls by 0.17, posed or animated: each goes with what it did, and can go with something else from then on."""
    for case in ("posed", "on FK", "off", "animated"):
        posing, rig, names, own = one_with_paws()
        riding = importlib.import_module(f"{NAME}.riding")
        as_they_were_in_0_17(posing, rig)
        pose, limbs, k, scene = rig.pose.bones, posing.kept(rig), posing.body(rig), bpy.context.scene
        same((posing.lacking(rig), riding.controls(rig), len(limbs)), (True, {}, 4))
        left, root = pose[limbs["Left arm"]["hold"]], pose[k["root"]]
        root.location, root.rotation_quaternion = (0.1, 0.2, 0.0), Euler((0, 0, 0.5)).to_quaternion()
        pose[k["move"]].rotation_quaternion = Euler((0.2, 0.1, 0.1)).to_quaternion()
        pose[posing.head(rig)["hold"]].rotation_quaternion = Euler((0.1, 0.4, 0.1)).to_quaternion()
        reach_up(rig, limbs["Left arm"], 0.5)
        reach_up(rig, limbs["Right leg"], 0.2)
        for limb in ("Left arm", "Right leg") if case in ("on FK", "off") else ():
            same(bpy.ops.hoard.turn_limb(limb=limb, ik=False, off=case == "off"), {"FINISHED"})
        each = {}
        for frame, far in ((1, 0.0), (20, -0.25), (30, 0.2), (40, 0.1)) if case == "animated" else ():
            reach_up(rig, limbs["Left arm"], far)
            left.keyframe_insert("location", frame=frame)
            root.rotation_quaternion = Euler((0, 0, far)).to_quaternion()
            root.keyframe_insert("rotation_quaternion", frame=frame)
        for frame in (1, 8, 19, 30, 40, 20) if case == "animated" else ():
            scene.frame_set(frame)
            each[frame] = an_avatars_pose(rig, own)
        posed = an_avatars_pose(rig, own)
        same((bpy.ops.hoard.add_controls(), posing.lacking(rig), len(riding.controls(rig))), ({"FINISHED"}, False, 9), case)
        still(rig, posed, f"{case}: in its pose", 5e-4)   # (Blender works the back's IK out again)
        for frame, there in each.items():
            scene.frame_set(frame)
            still(rig, there, f"and on frame {frame}", 5e-4)
        if each:   # (from here on it goes with something else: what came before is as it was, though Blender isn't keyframing by itself)
            scene.frame_set(20)
            same(riding.go(bpy.context, rig, {left.name}, riding.CHEST), 1)
            for frame, there in each.items():
                scene.frame_set(frame)
                still(rig, there, f"on frame {frame}, and its hand goes with its chest from 20", 5e-4)
            same([left[riding.WITH] for frame in (19, 20) if scene.frame_set(frame) is None], [riding.FLOOR, riding.CHEST])
            for to in (riding.HIPS, riding.NOTHING, riding.FLOOR):   # (and with another before that, up to there)
                scene.frame_set(8)
                same(riding.go(bpy.context, rig, {left.name}, to), 1)
                for frame, there in each.items():
                    scene.frame_set(frame)
                    still(rig, there, f"on frame {frame}, and its hand goes with {to} from 8", 5e-4)
                same([left[riding.WITH] for frame in (7, 8, 19, 20, 40) if scene.frame_set(frame) is None], [riding.FLOOR, to, to, riding.CHEST, riding.CHEST])
        posed = an_avatars_pose(rig, own)
        same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones]), ({"FINISHED"}, own))
        still(rig, posed, f"{case}: without them")
        bpy.data.objects.remove(rig)


def fingers_feet_and_shoulders_you_deleted_some_of():
    """Whatever's gone, it's offered again, comes back, and the avatar stays in its pose."""
    for part in ("Left hand|grip", "Left Index|curl", "Left Index|fk 2", "Left foot|roll", "Left foot|flat", "Left foot|toes", "Left shoulder|goes", "Left shoulder|reach",
                 "Left leg|hold", "Left leg|low", "Left leg|as_up", "Left arm|hold", "Left arm|low", "Left arm|aim", "Body|Hips", "Body|as Hips",
                 "Body|joint LeftShoulder", "Body|root", "Left arm space|hold", "Left leg space|aim", "Head|space", "Head|seen", "Left arm|fk still", "Body|shown", "Body|reach"):
        posing, rig, names, own = one_with_paws()
        pose, limbs = rig.pose.bones, posing.kept(rig)
        reach_up(rig, limbs["Left arm"], 0.4)
        pose[importlib.import_module(f"{NAME}.stepping").feet(rig)["Left leg"]["roll"]].rotation_euler.x = 0.3
        pose[limbs["Left arm"]["hold"]]["Fist"] = 0.6
        rig.update_tag()
        gone = next(b.name for b in rig.data.bones if b.get(posing.PART) == part)
        posing._cut(bpy.context, rig, {gone})
        bpy.context.view_layer.update()
        posed = an_avatars_pose(rig, own)
        same((posing.lacking(rig), bpy.ops.hoard.add_controls(), posing.lacking(rig)), (True, {"FINISHED"}, False), part)
        if part == "Body|as Hips":   # (Blender puts hips that follow nothing any more on the floor)
            high, posed = posed["Hips"].translation.z, an_avatars_pose(rig, own)
            assert high < 0.1 < 0.9 < posed["Hips"].translation.z, (high, posed["Hips"].translation)
        still(rig, posed, f"{part}: in its pose")
        same([b.name for b in rig.data.bones if b.get(posing.PART) == part and b.name != gone], [], part)
        every = [b[posing.PART] for b in rig.data.bones if posing.PART in b]
        same(len(every), len(set(every)), f"{part}: one of each")
        pose, limbs = rig.pose.bones, posing.kept(rig)
        roll, ring = pose[importlib.import_module(f"{NAME}.stepping").feet(rig)["Left leg"]["roll"]], pose[limbs["Left arm"]["hold"]]
        finger = importlib.import_module(f"{NAME}.gripping").hands(rig)["Left arm"]["fingers"]["Index"]["bones"][1]
        for bone, what, now, goes in ((roll, "rotation_euler", (0.6, 0, 0), limbs["Left leg"]["bones"][2]), (ring, "location", (0, 0.2, 0.2), "Lower Arm_L"),
                                      (ring, "location", (0, 0.2, 0.2), "Shoulder_L"), (ring, '["Fist"]', 1.0 - ring["Fist"], finger)):
            was, before = bone.path_resolve(what), an_avatars_pose(rig, own)[goes]
            was = was if what == '["Fist"]' else tuple(was)
            for to in (now if what == '["Fist"]' else tuple(a + b for a, b in zip(was, now)), was):
                if what == '["Fist"]':
                    bone["Fist"] = to
                else:
                    setattr(bone, what, to)
                rig.update_tag()
                bpy.context.view_layer.update()
                turned = an_avatars_pose(rig, own)[goes].to_quaternion().rotation_difference(before.to_quaternion()).angle
                assert (turned > 0.02) == (to != was), f"{part}: {bone.name} moves {goes}"
        same((bpy.ops.hoard.remove_controls(), [b.name for b in rig.data.bones], [n for n in own if posing._hidden(rig, n)], [c.name for b in rig.pose.bones for c in b.constraints]), ({"FINISHED"}, own, [], []), part)
        still(rig, posed, f"{part}: without them")
        bpy.data.objects.remove(rig)
    # what its leg reaches for
    posing, rig, names, own = one_with_paws()
    gone, limbs, rest = next(b.name for b in rig.data.bones if b.get(posing.PART) == "Left foot|ankle"), posing.kept(rig), an_avatars_pose(rig, own)
    posing._cut(bpy.context, rig, {gone})
    same((posing.kept(rig)["Left leg"]["bones"], posing.lacking(rig), bpy.ops.hoard.add_controls(), posing.lacking(rig)), (limbs["Left leg"]["bones"], True, {"FINISHED"}, False))
    still(rig, rest, "it's back at its ring")
    reach_up(rig, posing.kept(rig)["Left leg"], 0.3)
    foot = limbs["Left leg"]["bones"][2]
    assert (rig.pose.bones[foot].head - rest[foot].translation).z > 0.1, "and goes with it"


def whose_fingers_they_are():
    """As Unity has them, or by what the names say: in English or Japanese, or as 3ds Max has them, and not what isn't a finger."""
    gripping = importlib.import_module(f"{NAME}.gripping")
    hand = (("Hips", ""), ("Spine", "Hips"), ("Head", "Spine"), ("Left arm", "Spine"), ("Left elbow", "Left arm"), ("Left wrist", "Left elbow"))

    def found(*more, human="{}"):
        """The fingers of a hand with these bones more."""
        return gripping._fingers((*hand, *more), human).get("Left arm", {})
    row = lambda *names: tuple(zip(names, ("Left wrist", *names)))   # noqa: E731
    same(found(*row("Index finger 1", "Index finger 2", "Index finger 3"), ("Ring", "Left wrist"), ("Spring bone", "Left wrist")), {"Index": ("Index finger 1", "Index finger 2", "Index finger 3")})
    same(found(*row("左親指1", "左親指2"), *row("左小指1", "左小指2", "左小指3")), {"Thumb": ("左親指1", "左親指2"), "Little": ("左小指1", "左小指2", "左小指3")})
    same(list(found(*row("Bip01 L Finger0", "Bip01 L Finger01", "Bip01 L Finger02"), *row("Bip01 L Finger1", "Bip01 L Finger11"))), ["Thumb", "Index"])
    same(found(*row("a", "b", "c"), human='{"Left Index Proximal": "a", "Left Index Intermediate": "b", "Left Index Distal": "c"}').get("Index"), ("a", "b", "c"))
    same(found(("Sleeve", "Left wrist"), ("Watch", "Left wrist")), {})


def whose_body_it_is():
    """As Unity has them, or by their names; never one that isn't in the one before, and nothing from hips by themselves."""
    posing = importlib.import_module(f"{NAME}.posing")
    bones = (("Armature", ""), ("Hips", "Armature"), ("spine", "Hips"), ("spine twist", "spine"), ("Upper Chest", "spine twist"), ("Neck", "Hips"),
             ("Left shoulder", "Upper Chest"), ("Head", "Upper Chest"), ("Right shoulder", "Armature"))
    same(posing._body(bones, "{}"), {"Hips": "Hips", "Spine": "spine", "UpperChest": "Upper Chest", "Head": "Head", "LeftShoulder": "Left shoulder"})
    odd = (("a", ""), ("b", "a"), ("c", "b"))
    same(posing._body(odd, '{"Hips": "a", "Chest": "b", "Head": "c"}'), {"Hips": "a", "Chest": "b", "Head": "c"}, "as Unity has them")
    same((posing._body(odd, "not that"), posing._body((("Hips", ""), ("Left leg", "Hips")), "{}")), ({}, {}))


def controls_of_a_body_with_joints_in_one_place():
    """Its spine begins where its hips do, and it has no head: it's still given controls that can be turned, and it doesn't move."""
    posing = importlib.import_module(f"{NAME}.posing")
    data = bpy.data.armatures.new("Odd")
    rig = bpy.data.objects.new("Odd", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    above = None
    for name, head, tail in (("Hips", (0, 0, 1), (0, 0.1, 1)), ("Spine", (0, 0, 1), (0.1, 0, 1)), ("Chest", (0, 0, 1.4), (0, 0, 1.3))):
        bone = data.edit_bones.new(name)
        bone.head, bone.tail, bone.parent = head, tail, above
        above = bone
    bpy.ops.object.mode_set(mode="OBJECT")
    own = ["Hips", "Spine", "Chest"]
    before = an_avatars_pose(rig, own)
    assert panel.HOARD_PT_posing.poll(bpy.context)
    same(bpy.ops.hoard.add_controls(), {"FINISHED"})
    still(rig, before, "nothing moves")
    parts = posing.body(rig)["parts"]
    assert all(rig.data.bones[c].length > 0.01 for c, *_ in parts.values()), [rig.data.bones[c].length for c, *_ in parts.values()]
    for control, *_ in parts.values():
        rig.pose.bones[control].rotation_quaternion = Euler((0.2, 0.1, 0)).to_quaternion()
    posed = an_avatars_pose(rig, own)
    for control, _, its in parts.values():
        assert (rig.pose.bones[control].head - rig.pose.bones[its].head).length < 1e-4
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "in its pose")


def controls_of_a_head_without_a_neck():
    """Its ring turns it, and can't be moved, as there's nothing to bend. Its back is one bone, and it has no arms or legs."""
    posing = importlib.import_module(f"{NAME}.posing")
    data = bpy.data.armatures.new("Odd")
    rig = bpy.data.objects.new("Odd", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    above = None
    for name, head, tail in (("Hips", (0, 0, 1), (0, 0, 1.1)), ("Spine", (0, 0, 1.1), (0, 0, 1.5)), ("Head", (0, 0, 1.6), (0, 0, 1.9))):
        bone = data.edit_bones.new(name)
        bone.head, bone.tail, bone.parent = head, tail, above
        above = bone
    bpy.ops.object.mode_set(mode="OBJECT")
    own = ["Hips", "Spine", "Head"]
    before = an_avatars_pose(rig, own)
    same((bpy.ops.hoard.add_controls(), posing.lacking(rig)), ({"FINISHED"}, False))
    still(rig, before, "nothing moves")
    top = posing.head(rig)
    ring = rig.pose.bones[top["hold"]]
    same((top["bones"], top["bend"], tuple(ring.lock_location)), (["Head"], [], (True,) * 3))
    ring.rotation_quaternion = Euler((0.2, 0.5, 0.1)).to_quaternion()
    posed = an_avatars_pose(rig, own)
    assert posed["Head"].to_quaternion().rotation_difference(before["Head"].to_quaternion()).angle > 0.4
    for ik in (False, True):
        same(bpy.ops.hoard.turn_limb(limb="Head", ik=ik), {"FINISHED"})
        still(rig, posed, f"{ik}")
    same(bpy.ops.hoard.remove_controls(), {"FINISHED"})
    still(rig, posed, "without them")


def whose_limbs_they_are():
    """As those who name bones otherwise have them: Left leg is a thigh, when what's in it is Left knee."""
    posing = importlib.import_module(f"{NAME}.posing")
    bones = (("Hips", ""), ("Left leg", "Hips"), ("Left knee", "Left leg"), ("Left ankle", "Left knee"), ("Left toe", "Left ankle"),
             ("Chest", "Hips"), ("Right arm", "Chest"), ("Right arm twist", "Right arm"), ("Right elbow", "Right arm twist"), ("Right wrist", "Right elbow"),
             ("Left wrist", "Chest"), ("Left elbow", "Chest"), ("Left arm", "Chest"))   # (that arm's bones aren't in each other)
    same(posing._limbs(bones, "{}"), {"Right arm": ("Right arm", "Right elbow", "Right wrist"), "Left leg": ("Left leg", "Left knee", "Left ankle")})
    odd = (("a", ""), ("b", "a"), ("c", "b"))
    same(posing._limbs(odd, '{"LeftUpperArm": "a", "LeftLowerArm": "b", "LeftHand": "c"}'), {"Left arm": ("a", "b", "c")}, "as Unity has them")
    same((posing._limbs(odd, "not that"), posing._limbs(odd, "[]")), ({}, {}))


def ticks_in_other_folders_and_searches():
    ask = ticking("Coat")
    ask.find = "boots"
    same([f.name for f in session.state.files], ["Boots.fbx"])
    ask.files[0].ticked = True
    same([f.name for f in session.ticked()], [f.name for f in session.state.contents.of("MODEL") if f.name in ("Boots.fbx", "Coat.fbx")])
    ask.find = "scarf"
    same(bpy.ops.hoard.tick(on=True), {"FINISHED"})
    same(sorted(f.name for f in session.state.ticked), ["Boots.fbx", "Coat.fbx", "Scarf.fbx"], "with those ticked before")
    same(bpy.ops.hoard.import_models(), {"FINISHED"})
    same(sorted(c.name for c in bpy.data.collections["Winter Outfits"].children), ["Boots", "Coat", "Scarf"])


def a_drop_thats_refused():
    """It says why, and nothing's left half done."""
    dragging, said = importlib.import_module(f"{NAME}.dragging"), []
    at = found("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Skin.mat")
    bpy.ops.mesh.primitive_cube_add()

    class Dropped:   # (as the operator is when it's let go)
        over, item = (bpy.context.active_object, 0), session.state.files[at]
        report = staticmethod(lambda kind, text: said.append((kind, text)))
    Dropped.at = at
    seal, session.state.lib.seal = session.state.lib.seal, "changed"
    try:
        dragging.HOARD_OT_drag_material.drop(Dropped)
    finally:
        session.state.lib.seal = seal
    session.state.importing = True
    try:
        dragging.HOARD_OT_drag_material.drop(Dropped)
    finally:
        session.state.importing = False
    same([(kind, text[:23]) for kind, text in said], [({"ERROR"}, "Something other than Ho"), ({"INFO"}, "Another import is under")])
    dragging.HOARD_OT_drag_material.drop(Dropped)
    same([m.name for m in Dropped.over[0].data.materials], ["Skin"])


def armatures_that_arent_merged():
    wanted = {o.name: points(o) for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab") if o.type == "MESH"}
    bpy.ops.wm.read_homefile(use_empty=True)
    preparing.held().merge = False
    try:
        made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab")}
        rigs = {n for n, o in made.items() if o.type == "ARMATURE"}
        coat = next(o for o in made.values() if o.type == "MESH" and o.name.startswith("Jacket"))
        same((len(rigs), coat.parent.type, coat.parent.parent), (2, "ARMATURE", made["Kitsu"]), "each has its own")
        assert "Ribbon" in coat.parent.data.bones and "Ribbon" not in made["Kitsu"].data.bones
        same((made["Hat"].parent, made["Hat"].parent_bone), (made["Kitsu"], "Head"), "what has no armature is still on the avatar's")
        bpy.context.view_layer.update()
        for name, at in wanted.items():
            together(points(next(o for o in made.values() if o.type == "MESH" and o.name.startswith(name))), at, f"{name} is where it is with them merged")
        made["Kitsu"].location.x += 2
        bpy.context.view_layer.update()
        together(points(coat), [p + Vector((2, 0, 0)) for p in wanted["Jacket"]], "it goes where the avatar goes")
        more = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Jacket.prefab")
        same(sorted(o.type for o in more), ["ARMATURE", "MESH"], "nor is one that comes later")
    finally:
        preparing.held().merge = True


def a_bone_a_prefab_puts_a_mesh_on_instead():
    made = {o.type: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/More/Moved.prefab")}
    bpy.context.view_layer.update()
    rig = made["ARMATURE"]
    together(boxes(made["MESH"], "Upper Arm_L"), [rig.matrix_world @ rig.pose.bones["Spine"].head], "the sleeve's part is at the spine")
    rig.pose.bones["Spine"].matrix_basis = Matrix.Translation((0, 0.4, 0))
    bpy.context.view_layer.update()
    together(boxes(made["MESH"], "Upper Arm_L"), [rig.matrix_world @ rig.pose.bones["Spine"].head], "and goes with it")


def an_avatars_constraints():
    """VRChat's and Unity's own, as Blender's: nothing moves as they're set, and then each does what it does in Unity."""
    said, made = put_together("Assets/Kitsu/More/Held.prefab", held_so=False)
    assert "constraints" not in said, said
    rig = made["Kitsu"]
    stood = lambda things: {**{n: things[n].matrix_world.copy() for n in ("Ball", "Eye", "Pin", "Stand", "Dial")}, **{   # noqa: E731
        b: things["Kitsu"].matrix_world @ things["Kitsu"].pose.bones[b].matrix for b in ("Upper Arm_L", "Upper Arm_R", "Hand_L", "Hand_R", "Head", "Foot_L", "Foot_R", "Lower Arm_R")}}
    wanted = stood(made)
    for moved in (False, True):   # (the avatar's own place in the scene doesn't count)
        bpy.ops.wm.read_homefile(use_empty=True)
        said, made = put_together("Assets/Kitsu/More/Held.prefab")
        assert "With its constraints: 6. Constraints that couldn't be set: 1." in said, said
        rig, was = made["Kitsu"], stood(made)
        for name, at in wanted.items():
            assert max(abs(a - b) for r, s in zip(at, was[name]) for a, b in zip(r, s)) < 1e-3, f"{name} moved as its constraints were set"
        assert not rig.data.collections["Constraints"].is_visible, "what they copy is out of the way"
        same(sorted(o.name for o in bpy.context.selected_objects), sorted(o.name for o in made.values() if o.name in ("Kitsu", "Body", "Jacket", "Hat", "Ball", "Eye", "Pin", "Stand", "Dial")))
        whole = Matrix()
        if moved:
            whole = Matrix.Translation((1, 2, 0)) @ Euler((0, 0, 0.7)).to_matrix().to_4x4()
            rig.matrix_world = whole @ rig.matrix_world
            bpy.context.view_layer.update()
            for name, at in stood(made).items():
                together([at.translation], [whole @ was[name].translation], f"{name} goes where the avatar does")
        rig.pose.bones["Upper Arm_L"].matrix_basis = Euler((0.3, 0.8, 0.5)).to_matrix().to_4x4()
        rig.pose.bones["Hand_L"].matrix_basis = Euler((0, 1.2, 0)).to_matrix().to_4x4()
        bpy.context.view_layer.update()
        now = {n: whole.inverted() @ m for n, m in stood(made).items()}
        turned = {n: now[n].to_quaternion() @ was[n].to_quaternion().inverted() for n in now}
        shift = {n: now[n].translation - was[n].translation for n in now}
        together([now["Ball"].translation], [now["Hand_L"] @ was["Hand_L"].inverted() @ was["Ball"].translation], "the ball goes with the hand")
        assert turned["Ball"].rotation_difference(turned["Hand_L"]).angle < 1e-2
        assert abs(turned["Upper Arm_R"].angle - turned["Upper Arm_L"].angle / 2) < 1e-2, f"half as far: {turned['Upper Arm_R'].angle} {turned['Upper Arm_L'].angle}"
        assert abs(shift["Pin"].x - (shift["Hand_L"].x + shift["Hand_R"].x) / 2) < 1e-3 and abs(shift["Pin"].y) + abs(shift["Pin"].z) < 1e-3, f"sideways only: {shift}"
        assert shift["Hand_L"].length > 0.1 and turned["Pin"].angle < 1e-3
        for name, target in (("Eye", "Hand_L"), ("Head", "Hand_R")):
            before, after = was[target].translation - was[name].translation, now[target].translation - now[name].translation
            assert (turned[name] @ before).angle(after) < 1e-2, f"{name} still faces {target}"
        # the dial, as Unity works it out: turned by z, then x, then y, in what it's in, and not by y
        way = assembling.TURN.to_3x3()
        local = lambda m: (way.inverted() @ (was["Stand"].to_3x3().inverted() @ m.to_3x3()) @ way).to_quaternion()   # noqa: E731
        rested, wanted_so = local(was["Dial"]).to_euler("ZXY"), local(turned["Hand_L"].to_matrix() @ was["Dial"].to_3x3()).to_euler("ZXY")
        wanted_so.y = rested.y
        assert wanted_so.to_quaternion().rotation_difference(local(now["Dial"])).angle < 1e-2 < turned["Dial"].angle, f"{wanted_so} {local(now['Dial']).to_euler('ZXY')}"
        for name in ("Foot_L", "Foot_R", "Lower Arm_R"):
            if name == "Lower Arm_R":   # (it's in one that's held)
                assert turned[name].rotation_difference(turned["Upper Arm_R"]).angle < 1e-3
                continue
            assert turned[name].angle < 1e-3 and shift[name].length < 1e-4, f"{name}'s do nothing"
        # one that's held is still yours to pose: how you turn, move and size it by hand goes on top, and it goes on as its constraint has it
        held, by = rig.pose.bones["Upper Arm_R"], rig.pose.bones["Upper Arm_L"]
        rests = held.parent.matrix @ held.parent.bone.matrix_local.inverted() @ held.bone.matrix_local
        begins, at = held.matrix_basis.copy(), held.matrix.copy()
        yours = Matrix.Translation(at.translation + Vector((0.05, 0, 0))) @ Euler((0.2, 0.9, 0.1)).to_matrix().to_4x4() @ Matrix.Scale(1.2, 4) @ Matrix.Translation(at.translation).inverted()
        goes = []
        for turn in ((0.3, 0.8, 0.5), (0, 0, 0), (0.6, -0.4, 0)):
            by.matrix_basis, held.matrix_basis = Euler(turn).to_matrix().to_4x4(), begins
            bpy.context.view_layer.update()
            without = held.matrix.copy()
            held.matrix_basis = rests.inverted() @ yours @ rests @ begins
            bpy.context.view_layer.update()
            assert max(abs(a - b) for r, s in zip(held.matrix, yours @ without) for a, b in zip(r, s)) < 1e-3, f"yours goes on top: {held.matrix} {yours @ without}"
            goes.append(without.to_quaternion())
        assert all(a.rotation_difference(b).angle > 0.1 for a, b in zip(goes, goes[1:])), "and it's still held"


def an_outfits_constraints_on_the_avatar_thats_here():
    """Set between its own bones and the avatar's, that some of its own became, wherever the avatar is and however it's posed."""
    rig = moved_and_posed("Plain")["Kitsu"]
    said, made = put_together("Assets/Kitsu/More/Held jacket.prefab", held_so=False)
    stood = lambda tag: {"Tag": tag.matrix_world.copy(), **{b: rig.matrix_world @ rig.pose.bones[b].matrix for b in ("Ribbon", "Upper Arm_L")}}   # noqa: E731
    wanted = stood(made["Tag"])
    bpy.ops.wm.read_homefile(use_empty=True)
    rig = moved_and_posed("Plain")["Kitsu"]
    said, made = put_together("Assets/Kitsu/More/Held jacket.prefab")
    assert "With its constraints: 2." in said and "couldn't" not in said, said
    was = stood(made["Tag"])
    for name, at in wanted.items():
        assert max(abs(a - b) for r, s in zip(at, was[name]) for a, b in zip(r, s)) < 1e-3, f"{name} moved as its constraints were set"
    same([o for o in made.values() if o.type == "ARMATURE"], [])
    bone = rig.pose.bones["Upper Arm_L"]
    bone.matrix_basis = bone.matrix_basis @ Euler((0.4, 0.2, 0.6)).to_matrix().to_4x4()
    rig.pose.bones["Spine"].location.y += 0.2
    bpy.context.view_layer.update()
    now = stood(made["Tag"])
    turned = {n: now[n].to_quaternion() @ was[n].to_quaternion().inverted() for n in now}
    assert turned["Upper Arm_L"].angle > 0.3 and abs(turned["Ribbon"].angle - turned["Upper Arm_L"].angle / 2) < 1e-2, turned
    together([now["Tag"].translation - was["Tag"].translation], [now["Upper Arm_L"].translation - was["Upper Arm_L"].translation], "it stays by the sleeve")


def a_matcap():
    """Laid over the colour under it where its mask says, by which way the surface faces the camera: from any side."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32)
    ball, scene = bpy.context.active_object, bpy.context.scene
    bpy.ops.object.shade_smooth()
    bring("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Shiny.mat")
    [m] = ball.data.materials
    tree = m.node_tree
    picture = next(n.image for n in tree.nodes if n.type == "TEX_IMAGE" and n.image.name.startswith("matcap"))
    assert picture.packed_file and [n.label for n in tree.nodes if n.type == "FRAME"][0].startswith("Matcap: matcap"), "named, for you to find"
    # how it's lit is another matter: only its colour is drawn, with a picture that says where on it each point looks
    ways = bpy.data.images.new("ways", 64, 64, float_buffer=True, is_data=True)
    ways.pixels = [v for y in range(64) for x in range(64) for v in ((x + 0.5) / 64, (y + 0.5) / 64, 0.0, 1.0)]
    next(n for n in tree.nodes if n.type == "TEX_IMAGE" and n.image == picture).image = ways
    bare = tree.nodes.new("ShaderNodeEmission")
    tree.links.new(next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].links[0].from_socket, bare.inputs[0])
    tree.links.new(bare.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera, camera.data.type, camera.data.ortho_scale = camera, "ORTHO", 2.0
    scene.render.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", "CPU", 4, False
    scene.render.resolution_x = scene.render.resolution_y = 33
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "32"
    scene.render.filepath = os.path.join(tempfile.mkdtemp(), "ball.exr")
    for turn in ((1.5708, 0, 0), (1.5708, 0, 1.2), (0.6, 0, -2)):
        camera.rotation_euler = turn
        camera.location = Euler(turn).to_matrix() @ Vector((0, 0, 5))
        bpy.ops.render.render(write_still=True)
        drawn = bpy.data.images.load(scene.render.filepath)
        pixels = drawn.pixels[:]
        there = lambda x, y: pixels[(y * 33 + x) * 4:][:3]   # noqa: E731
        # half of it added, where the mask's green, 0.5, is turned round: a quarter of what the picture has there
        same([round(v, 2) for v in there(16, 16)], [1.12, 0.34, 0.05], f"the middle, from {turn}")
        side, up = there(28, 16), there(16, 28)
        for got, base in ((side[0], 1.0), (up[1], 0.214)):
            assert abs(got - base - 0.25 * (0.5 + 0.43 * 12 / 16.5)) < 0.012, f"its right and its top, from {turn}: {side} {up}"
        assert abs(side[1] - there(16, 16)[1]) < 0.012 and abs(up[0] - there(16, 16)[0]) < 0.012, f"{side} {up}"
        bpy.data.images.remove(drawn)


def decals():
    """Each is where Poiyomi draws it, as big and turned as far, over the colour under it: a square seen from above, against its shader's own sums."""
    unitys, materials = importlib.import_module(f"{NAME}.shared.unitymaterials"), importlib.import_module(f"{NAME}.materials")
    many = 48
    bpy.ops.mesh.primitive_plane_add(size=1)   # (its UV map goes from corner to corner; and a second, the other way round)
    square, scene = bpy.context.active_object, bpy.context.scene
    first = square.data.uv_layers[0]
    second = square.data.uv_layers.new(name="Other way")
    for a, b in zip(first.data, second.data):
        b.uv = (1 - a.uv[0], a.uv[1])
    ways = bpy.data.images.new("ways", 64, 64, alpha=True, float_buffer=True, is_data=True)
    ways.pixels = [v for y in range(64) for x in range(64) for v in ((x + 0.5) / 64, (y + 0.5) / 64, 0.25, 1.0)]
    halves = bpy.data.images.new("halves", 64, 64, float_buffer=True, is_data=True)
    halves.pixels = [v for y in range(64) for x in range(64) for v in (1.0, float(x < 32), 0.5, 1.0)]
    camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(camera)
    scene.camera, camera.data.type, camera.data.ortho_scale, camera.location = camera, "ORTHO", 1.0, (0, 0, 2)
    scene.render.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.pixel_filter_type = "CYCLES", "CPU", 1, False, "BOX"
    scene.render.resolution_x = scene.render.resolution_y = many
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "32"
    scene.render.filepath = os.path.join(tempfile.mkdtemp(), "square.exr")

    def drawn(floats: dict, colours: dict, poiyomis: bool = True, **pictures):
        """A material's colour as it's drawn: [row from the bottom, column, r g b]; its glow, when it has one of its decals'; and it."""
        m = unitys.Material()
        m.name, m.floats, m.colours = "Square", {**({"_ShaderOptimizerEnabled": 0.0} if poiyomis else {}), **floats}, {"_Color": [0.5, 0.5, 0.5, 1.0], **colours}
        m.pictures = {k: {"guid": v, "scale": [1.0, 1.0], "offset": [0.0, 0.0]} for k, v in pictures.items()}
        maker = materials.Maker(lambda guid: None)
        maker.images.update({("ways", False): ways, ("halves", True): halves})
        made = maker.make(unitys.look(m))
        square.data.materials.clear()
        square.data.materials.append(made)
        materials.fit(square)
        tree, out = made.node_tree, []
        shader, bare = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED"), tree.nodes.new("ShaderNodeEmission")
        tree.links.new(bare.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
        lit = shader.inputs.get("Emission Color") or shader.inputs["Emission"]
        for socket, strength in ((shader.inputs["Base Color"], 1.0), *(((lit, shader.inputs["Emission Strength"].default_value),) if lit.is_linked else ())):
            tree.links.new(socket.links[0].from_socket, bare.inputs[0])
            bare.inputs[1].default_value = strength
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(scene.render.filepath)
            out.append(np.array(image.pixels[:], dtype=np.float64).reshape(many, many, 4)[:, :, :3])
            bpy.data.images.remove(image)
        return (*out, None)[:2]

    def by_poiyomi(at=(0.5, 0.5), size=(1, 1), sides=(0, 0, 0, 0), turn=0.0, other=False, mirror=0):
        """Where on a decal each of those is, by its shader's sums: (across, up)."""
        v, u = np.mgrid[0:many, 0:many] / many + 0.5 / many
        u = 1 - u if other else u
        u = np.abs(u - 0.5) + 0.5 if mirror == 1 else np.where(u < 0.5, u + 0.5, u) if mirror == 2 else u
        left, right, down, up = -sides[0], sides[1], -sides[2], sides[3]
        cx, cy, c, s = at[0] + (left + right) / 2, at[1] + (down + up) / 2, math.cos(math.radians(turn)), math.sin(math.radians(turn))
        x, y = (u - cx) * c - (v - cy) * s + cx, (u - cx) * s + (v - cy) * c + cy
        low, high = (at[0] - size[0] / 2 + left, at[1] - size[1] / 2 + down), (at[0] + size[0] / 2 + right, at[1] + size[1] / 2 + up)
        return (x - low[0]) / (high[0] - low[0]), (y - low[1]) / (high[1] - low[1])

    def alike(got, x, y, over, there, what: str):
        """What's drawn is over(its colour) where it's there, and what's under it elsewhere; but for a pixel at its edges."""
        under = unitys.as_light([0.5] * 3)
        colour = np.stack([x % 1, y % 1, np.full_like(x, 0.25)], axis=-1)
        wanted = np.where(there[..., None], over(colour, np.array(under)), under)
        edge = np.zeros_like(there)
        for n in (0, 1):
            edge |= (there != np.roll(there, 1, n)) | (there != np.roll(there, -1, n))
        near = (np.minimum(x % 1, 1 - x % 1) < 0.08) | (np.minimum(y % 1, 1 - y % 1) < 0.08)
        off = np.abs(got - wanted).max(axis=-1)[~edge & ~near]
        assert len(off) > many * many / 8 and off.max() < 0.09, f"{what}: {off.max():.3f} off, of {len(off)}"
    inside = lambda x, y: (x > 0) & (x < 1) & (y > 0) & (y < 1)   # noqa: E731
    lays = lambda n, **more: {f"_DecalEnabled{n}": 1.0, f"_DecalBlendAlpha{n}": 1.0, **more}   # noqa: E731
    mix = lambda share: lambda colour, under: under + (colour - under) * share   # noqa: E731
    # in a corner, turned, with more on two sides, half of it
    x, y = by_poiyomi((0.4, 0.55), (0.6, 0.4), (0.1, 0, 0.05, 0.1), 30)
    got, _ = drawn(lays("", _DecalBlendAlpha=0.5, _DecalRotation=30.0), {"_DecalPosition": [0.4, 0.55, 0, 0], "_DecalScale": [0.6, 0.4, 0, 0], "_DecalSideOffset": [0.1, 0, 0.05, 0.1]}, _DecalTexture="ways")
    alike(got, x, y, mix(0.5), inside(x, y), "one that's turned")
    # the second, repeated all over, multiplied, where the mask's green says: that's its channel when it says none
    x, y = by_poiyomi((0.5, 0.5), (0.5, 0.5), turn=90)
    _, u = np.mgrid[0:many, 0:many] / many
    got, _ = drawn(lays("1", _DecalTiled1=1.0, _DecalBlendType1=2.0, _DecalRotation1=90.0), {"_DecalScale1": [0.5, 0.5, 0, 0]}, _DecalTexture1="ways", _DecalMask="halves")
    alike(got, x, y, lambda colour, under: colour * under, u < 0.5, "one that's repeated")
    # by the mesh's second UV map, as in a mirror
    x, y = by_poiyomi((0.7, 0.5), (0.6, 0.8), other=True, mirror=1)
    got, _ = drawn(lays("2", _DecalTexture2UV=1.0, _DecalSymmetryMode2=1.0, _Decal2MaskChannel=0.0), {"_DecalPosition2": [0.7, 0.5, 0, 0], "_DecalScale2": [0.6, 0.8, 0, 0]}, _DecalTexture2="ways", _DecalMask="halves")
    alike(got, x, y, mix(1.0), inside(x, y), "one by another UV map")
    # with no picture it's a square of its colour; and one that only glows
    x, y = by_poiyomi((0.25, 0.25), (0.5, 0.5))
    got, glow = drawn({**lays("", _DecalBlendType=8.0), **lays("3", _DecalBlendAlpha3=0.0, _DecalEmissionStrength3=2.0)},
                      {"_DecalPosition": [0.25, 0.25, 0, 0], "_DecalScale": [0.5, 0.5, 0, 0], "_DecalColor": [1, 0, 0, 0.5], "_DecalPosition3": [0.25, 0.25, 0, 0], "_DecalScale3": [0.5, 0.5, 0, 0]}, _DecalTexture3="ways")
    there = inside(x, y)
    alike(got, x, y, lambda colour, under: under + np.array([0.5, 0, 0]), there, "one with no picture")
    assert np.abs(glow - np.where(there[..., None], 2 * np.stack([x, y, np.full_like(x, 0.25)], axis=-1), 0))[6:-6, 6:-6][(np.abs(x - 1) > 0.08)[6:-6, 6:-6] & (np.abs(y - 1) > 0.08)[6:-6, 6:-6]].max() < 0.09, "and one that glows"
    # one whose picture isn't here isn't all over it
    m = drawn({}, {}, _MainTex="ways")[0]
    got, _ = drawn(lays(""), {}, _MainTex="ways", _DecalTexture="gone")
    assert np.abs(got - m).max() < 0.05
    # another shader's layer, that goes round the middle: twice along the picture, and up it as far from the middle as it is
    v, u = np.mgrid[0:many, 0:many] / many + 0.5 / many - 0.5
    got, _ = drawn({"_Ring_1_Enabled": 1.0, "_Ring_1_PolarAngle_Multiply": 1.5, "_Ring_1_PolarLength_Multiply": 9.0}, {"_Background_Color": [0.5, 0.5, 0.5, 0]}, poiyomis=False, _Ring_1_Texture="ways")
    alike(got, np.arctan2(v, u) / math.pi, np.log2(np.hypot(u, v)), mix(1.0), np.ones_like(u, dtype=bool), "one that goes round the middle")
    # one that's as see-through as it's dark
    ways[materials.GREY] = True
    x, y = by_poiyomi()
    got, _ = drawn({"_Decal_1_Enabled": 1.0}, {"_Background_Color": [0.5, 0.5, 0.5, 0]}, poiyomis=False, _Decal_1_Texture="ways")
    light = (0.2126 * x + 0.7152 * y + 0.0722 * 0.25)[..., None]
    alike(got, x, y, lambda colour, under: under + (colour - under) * light, inside(x, y), "one by how light it is")


def a_decal_cuts_what_shows():
    """One that says how see-through a material is, by itself or with what it has; and a toggle that brings a decal out."""
    unitys, materials = importlib.import_module(f"{NAME}.shared.unitymaterials"), importlib.import_module(f"{NAME}.materials")
    picture = bpy.data.images.new("round", 8, 8, alpha=True)
    for how, mode, kind in ((1, 1, None), (2, 2, "MULTIPLY"), (4, 2, "SUBTRACT"), (2, 0, None)):
        m = unitys.Material()
        m.name, m.floats = "Cut", {"_ShaderOptimizerEnabled": 0.0, "_Mode": float(mode), "_DecalEnabled": 1.0, "_DecalOverrideAlpha": float(how), "_DecalBlendAlpha": 0.0}
        m.pictures = {k: {"guid": "round", "scale": [1.0, 1.0], "offset": [0.0, 0.0]} for k in ("_MainTex", "_DecalTexture")}
        maker = materials.Maker(lambda guid: None)
        maker.images[("round", False)] = picture
        made = maker.make(unitys.look(m))
        alpha = next(n for n in made.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Alpha"]
        if mode == 0:
            assert not alpha.is_linked, "a solid one stays so"
            continue
        node = alpha.links[0].from_node
        node = node.inputs[0].links[0].from_node if mode == 1 else node   # (cut off, at so much)
        same((node.type, getattr(node, "operation", None)), ("MATH", kind) if kind else ("TEX_IMAGE", None), how)


def pictures_there_is_no_room_for():
    """An avatar's materials are left plain past what there's room for, those of hidden parts first; a toggle, or you, can load them; and what's stopped stays plain."""
    loading = importlib.import_module(f"{NAME}.loading")
    room, looked = loading.room, loading.looked_at
    lit = lambda m: next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"].links[0].from_node.name   # noqa: E731
    is_plain = lambda ob: any(loading.is_plain(m) for m in ob.data.materials)   # noqa: E731
    of = lambda ob: set().union(*map(loading.pictured, ob.data.materials))   # noqa: E731
    looks = lambda: {m.name: (lit(m), len(m.node_tree.nodes), len(m.node_tree.links)) for m in bpy.data.materials}   # noqa: E731

    def brought(most, seen=False):
        """The avatar, with room for so many megabytes."""
        bpy.ops.wm.read_homefile(use_empty=True)
        loading.room, loading.looked_at = lambda there=(): (most, most), lambda context: seen
        return {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/All unpacked.prefab")}
    try:
        made = brought(1e6)
        same((loading.plain(bpy.context), bpy.types.HOARD_PT_plain.poll(bpy.context)), ([], False), "there's room for all")
        as_made, every = looks(), {i.name: tuple(i[loading.WEIGHS]) for i in bpy.data.images if loading.WEIGHS in i}
        assert every and all(0 < a < 1 and 0 < b < 1 for a, b in every.values()), every
        with_pictures = [m for m in bpy.data.materials if loading.pictured(m)]
        body, cape = made["Body"], made["Cape"]
        assert of(body) and of(cape) - of(body), f"each has one of its own: {of(body)}, {of(cape)}"
        theirs = [m for m in body.data.materials if loading.pictured(m)][0].name
        shown = max(loading._weight(set().union(*(loading.pictured(m) for m in loading._worn(bpy.context.scene.objects)[0]))))
        # no room at all
        made = brought(0.0)
        same(len(loading.plain(bpy.context)), len(with_pictures))
        assert is_plain(made["Body"]) and lit(bpy.data.materials[theirs]) == loading.PLAIN and bpy.types.HOARD_PT_plain.poll(bpy.context)
        loading.leave(bpy.data.materials[theirs])   # (once is enough)
        bpy.ops.object.select_all(action="DESELECT")
        assert "Select an object" in refused(bpy.ops.hoard.load_materials, which="CHOSEN")
        made["Body"].select_set(True)
        same(bpy.ops.hoard.load_materials(which="CHOSEN"), {"FINISHED"})
        same((is_plain(made["Body"]), is_plain(made["Cape"])), (False, True), "only what's selected")
        same(bpy.ops.hoard.load_materials(), {"FINISHED"})
        same((looks(), loading.plain(bpy.context)), (as_made, []), "each has the look it had")
        # room for what you can see, and not for the rest: until a toggle brings it out, and there is
        for later, left in ((shown + 1e-4, True), (1e6, False)):
            made = brought(shown + 1e-4)
            same((is_plain(made["Body"]), is_plain(made["Cape"])), (False, True), "what's hidden first")
            bpy.context.view_layer.objects.active = made["Body"]
            loading.room = lambda there=(), later=later: (later, later)
            same(bpy.ops.hoard.toggle(prefab=0, toggle=0, on=True), {"FINISHED"})
            same((made["Cape"].hide_get(), is_plain(made["Cape"])), (False, left))
        # looked at one at a time, and stopped: the others stay plain
        made, was, step = brought(1e6, seen=True), loading.MANY, loading.STEP
        assert not loading.plain(bpy.context), "there's little to look at"
        loading.STEP = -1.0
        work = loading.look([m for m in bpy.data.materials if loading.pictured(m)], always=True)
        for m in bpy.data.materials:
            loading.leave(m) if loading.pictured(m) else None
        next(work)
        assert len(loading.plain(bpy.context)) == len(with_pictures) > 1
        next(work)
        same(len(loading.plain(bpy.context)), len(with_pictures) - 1)
        try:
            work.throw(contents.Stopped())
        except StopIteration as end:
            same(end.value, False)
        same(len(loading.plain(bpy.context)), len(with_pictures) - 1)
        loading.STEP, loading.MANY = step, 0.0
        made = brought(1e6, seen=True)
        same((looks(), all(i.has_data for i in bpy.data.images if loading.WEIGHS in i and any(i in loading.pictured(s.material) for s in made["Body"].material_slots))), (as_made, True), "all looked at")
        # and one you've given another look yourself keeps that
        m = bpy.data.materials[theirs]
        loading.leave(m)
        mine = m.node_tree.nodes.new("ShaderNodeEmission")
        m.node_tree.links.new(mine.outputs[0], next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
        loading.give(m)
        same((lit(m), loading.is_plain(m), loading.PLAIN in m.node_tree.nodes), (mine.name, False, False))
        loading.MANY = was
    finally:
        loading.room, loading.looked_at = room, looked


def a_material_onto_a_part():
    """As dragging one there does: the slot of the face it's let go over, whatever's selected."""
    bpy.ops.mesh.primitive_cube_add()
    part = bpy.context.active_object
    for n in range(3):
        part.data.materials.append(bpy.data.materials.new(f"Mine {n}"))
    bpy.ops.mesh.primitive_cube_add()
    other = bpy.context.active_object
    bring("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Skin.mat", onto=part.name, slot=2)
    same(([m.name for m in part.data.materials], len(other.data.materials)), (["Mine 0", "Mine 1", "Skin"], 0))
    bare = bpy.data.objects.new("Bare", bpy.data.meshes.new("Bare"))
    bpy.context.scene.collection.objects.link(bare)
    bring("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Red.mat", onto="Bare", slot=0)
    same([m.name for m in bare.data.materials], ["Red"], "and one with no slots gets one")
    same([importing.takes_materials(ob) for ob in (part, bpy.data.objects.new("Empty", None), None)], [True, False, False])


def what_dragging_a_material_lights_up():
    """The faces it would go on, where they are, and the lines round them; a box when there are none to show."""
    from mathutils import Matrix, Vector
    carrying = importlib.import_module(f"{NAME}.carrying")
    bpy.ops.mesh.primitive_cube_add()
    part = bpy.context.active_object
    for f in part.data.polygons:
        f.material_index = int(f.normal.z > 0.5)
    part.data.materials.append(bpy.data.materials.new("Side"))
    part.data.materials.append(bpy.data.materials.new("Top"))
    stands = Matrix.LocRotScale(Vector((5, 0, 0)), None, Vector((2, 2, 2)))
    bpy.context.view_layer.update()
    for slot, triangles, high in ((1, 2, {2.0}), (0, 10, {-2.0, 2.0})):
        lit, lines = carrying.faces(bpy.context, part, slot, stands)
        same((lit.shape, lines.shape), ((triangles * 3, 3), (8, 3)), "each has the top's four edges round it")
        same({round(float(z), 4) for z in lit[:, 2]}, high)
        same({round(float(z), 4) for z in lines[:, 2]}, {2.0})
        same((round(float(lit[:, 0].min()), 4), round(float(lit[:, 0].max()), 4)), (3.0, 7.0))
    same(carrying.faces(bpy.context, part, 7, stands), None, "no face has that")
    most, carrying.MOST = carrying.MOST, 11
    try:
        same(carrying.faces(bpy.context, part, 0, stands), None, "too many")
    finally:
        carrying.MOST = most
    bpy.ops.object.text_add()
    same(carrying.faces(bpy.context, bpy.context.active_object, 0, Matrix()), None)
    same(len(carrying._box(part, stands)), 24)


def a_card_goes_with_the_pointer():
    """Where it's put, what fits on it, and its picture."""
    carrying = importlib.import_module(f"{NAME}.carrying")
    room = (100, 50, 900, 650)
    for at, corner in (((300, 400), (316, 324)), ((850, 400), (634, 324)), ((300, 90), (316, 106)), ((2000, 2000), (700, 590)), ((-50, -50), (100, 50))):
        same(carrying.beside(at, (200, 60), room, 16), corner, at)
    long_ = "A very long name for a material"
    same([carrying.shortened(t, 12, len) for t in ("Skin", "exactly 12 !", long_)], ["Skin", "exactly 12 !", "A very long\u2026"])
    choose("Rusk Avatar", "IMAGE")
    item = next(f for f in session.state.files if f.name == "hair.png")
    if seeing.key(item) in session.state.pictures:   # (by a test before this one)
        del session.state.pictures[seeing.key(item)]
    same(carrying.dotted(item, 10), None, "it hasn't been read")
    session.state.spent = 0.0
    seeing.picture(item)
    where, colours, triangles = carrying.dotted(item, 10)
    same((where.shape, colours.shape, triangles.shape, int(triangles.max())), ((100, 2), (100, 4), (162, 3), 99))
    dots = list(session.state.pictures[seeing.key(item)].image_pixels_float)
    middle = (sum(c[0] * c[3] for c in colours) / 100, sum(dots[0::4]) / (len(dots) // 4))   # (what's see-through is darker in Blender's)
    assert abs(middle[0] - middle[1]) < 0.05, f"as it is in the list: {middle}"


def a_drag_begins_once_blender_is_done_with_the_press():
    """Begun while the name under a picture is still being set, it crashed Blender (0.7.0)."""
    at, ask, begun = found("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Skin.mat"), bpy.context.window_manager.hoard, []
    ask.file = other = 0 if at else 1
    back, panel._drag = panel._drag, lambda n: begun.append((n, ask.file))
    try:
        panel._choose(ask.files[at], 1)
        same((ask.file, begun, session.state.quiet), (at, [], False), "chosen, and no more")
        ask.file = other
        begun.clear()
        ask.files[at].chosen = "YES"
        same((ask.file, begun), (at, [(at, at)]), "then once")
        ask.files[at].chosen = "YES"
        same(begun, [(at, at)] * 2, "and again when it's chosen already")
        ask.file = other
        same(begun[2:], [(other, other)], "as a line in the list")
    finally:
        panel._drag = back


class Laid:
    """A layout that keeps what's put in it, for a tile drawn with no window: each thing as (what, its words, how it's set)."""

    def __init__(self, what="tile", **how):
        self.what, self.how, self.inside = what, how, []

    def __setattr__(self, name, value):
        if name in ("what", "how", "inside"):
            return super().__setattr__(name, value)
        self.how[name] = value

    def _sub(self, what, **how):
        sub = Laid(what, **how)
        self.inside.append(sub)
        return sub

    def column(self, align=False):
        return self._sub("column", align=align)

    def row(self, align=False):
        return self._sub("row", align=align)

    def box(self):
        return self._sub("box")

    def template_icon(self, icon_value, scale):
        return self._sub("picture", icon_value=icon_value, scale=scale)

    def prop_enum(self, data, prop, value, **how):
        return self._sub("press", prop=prop, value=value, at=data.path_from_id(), **how)

    def label(self, **how):
        return self._sub("label", **how)

    def prop(self, data, prop, **how):
        return self._sub("prop", prop=prop, **how)

    def operator(self, name, **how):
        return self._sub(name, **how)

    def shape(self):
        """What's in it, and how each is set."""
        return [(i.what, {k: v for k, v in i.how.items() if k != "icon_value"}, i.shape()) for i in self.inside]


def a_material_can_be_dragged_by_its_picture():
    """Its picture is pressed as its name is (users asked for it): a button as big as the picture is over it, and starts the same drag."""
    from types import SimpleNamespace as Some
    s = session.state
    at = found("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Skin.mat")
    context = Some(window_manager=bpy.context.window_manager, preferences=Some(system=Some(ui_scale=1.0)))
    name = s.files[at].name
    for dragging, over in ((False, ("press", {"prop": "chosen", "value": "YES", "at": f"hoard.files[{at}]", "text": ""}, [])),
                           (True, ("label", {"text": ""}, []))):
        s.dragging, tile = dragging, Laid()
        try:
            panel._file_tile(context, tile, at, 5.0)
        finally:
            s.dragging = False
        laid = tile.shape()
        same(laid[0], ("column", {"align": True, "ui_units_y": panel.BARELY}, [("box", {}, [("picture", {"scale": 5.0}, [])])]),
             "the picture, which takes no room")
        same(laid[1], ("column", {"align": False, "scale_y": 5.0 + panel.EDGES, "emboss": "NONE"}, [over]),
             "over it, as big as it is: a button with nothing drawn on it, or while it's being dragged, nothing to press")
        same([i[0] for i in laid[2][2]], ["hoard.choose_file" if dragging else "press", "hoard.import_material"], "its name, and its button")
        if not dragging:
            same(laid[2][2][0][1]["text"], name)
    choose("Whole Avatar", "MODEL")
    first = s.contents.of("MODEL")[0]
    model = found("Whole Avatar", "MODEL", (first.source, *first.inside)[-1])
    tile = Laid()
    panel._file_tile(context, tile, model, 5.0)
    same(tile.shape()[0][0], "box", "a model's picture is as it was: nothing comes of a press on it")
    # (and a press on that button is a press on the name: a_drag_begins_once_blender_is_done_with_the_press)


def a_product_in_its_folders():
    """More than a few files are shown as they're kept, a folder at a time; and a search looks in them all."""
    from types import SimpleNamespace as Some
    state, ask = session.state, choose("Whole Avatar", "PREFAB")
    kitsu = ("Whole.unitypackage", "Assets", "Kitsu")
    names = lambda: [f.name for f in state.files]   # noqa: E731
    same((state.place, state.folders, len(names())), (kitsu, [("More", (*kitsu, "More"), 5)], 10), "straight to where there's a choice")
    same([contents.sort_of(kitsu, n) for n in range(3)], [contents.PACKAGE, contents.ROOT, None], "the package it came in, and its Assets")
    same([icon for icon in panel.FOLDER_ICONS.values() if icon not in panel._drawn], [], "icons Blender has")
    same([panel.HOARD_OT_open_in.description(None, Some(sort=s)) for s in ("PACKAGE", "")],
         [words.say("A Unity package. Show what's in it"), words.say("Show what's in this folder")])
    same(bpy.ops.hoard.open_in(to="/".join((*kitsu, "More"))), {"FINISHED"})
    same((sorted(names()), state.folders, len(ask.files)), (["Held jacket.prefab", "Moved.prefab", "Odd.prefab", "Sparks.prefab", "Wand.prefab"], [], 5))
    same((state.tree.outward(state.place), state.tree.outward(kitsu)), (kitsu, None))
    ask.kind = "MATERIAL"
    same((state.tree, len(names()) > 1), (None, True), "a few are shown together")
    ask.kind = "PREFAB"
    same(state.place, (*kitsu, "More"), "where you were")
    ask.find = "kitsu JACKET"
    same((sorted(names()), state.folders), (["Held jacket.prefab", "Jacket.prefab", "Old jacket.prefab"], []), "every word, in its name or its folders'")
    same((state.matches["AVATAR"], state.matches["PREFAB"], state.matches["MODEL"], state.matches["IMAGE"]), (0, 3, 2, 0))
    ask.find = "more/held"
    same((names(), state.matches["AVATAR"]), (["Held jacket.prefab"], 1), "the avatar's in its own list")
    ask.kind = "AVATAR"
    same(names(), ["Held.prefab"])
    ask.kind = "PREFAB"
    ask.find = "nothing like it"
    same((names(), ask.file), ([], -1))
    ask.find = ""
    same(len(names()), 5)
    session.preferences().folders = False
    try:
        same((state.tree, len(names())), (None, 15), "or all of them together")
    finally:
        session.preferences().folders = True
    bpy.ops.hoard.open_in(to="not/here/now")
    same(state.place, kitsu)
    ask.find = "jacket"
    choose("Winter Outfits")
    same((ask.find, state.place), ("", ()), "a search is for one product")


def drawings_of_whats_in_a_unity_project():
    """A project keeps no pictures: another Blender draws them, each once, and says which can't be."""
    folder = Path(os.environ["HOARD_DATA_DIR"]).parent / "Unity" / "My Avatar"
    all_of_it = lambda: {p.as_posix(): (p.stat().st_mtime_ns, p.stat().st_size) for p in folder.rglob("*")}   # noqa: E731
    before, state, ask, able = all_of_it(), session.state, bpy.context.window_manager.hoard, sketching.able
    ask.where = "PROJECTS"
    choose("My Avatar", "PREFAB")
    try:
        same([able(f) for f in state.files], [False] * len(state.files), "a Blender with no window never asks")
        sketching.able = lambda item: True
        wanted = {f.name: f for f in state.files if f.name in ("Jacket.prefab", "Bare.prefab", "Broken.prefab")}
        ask.kind = "MATERIAL"
        wanted.update({f.name: f for f in state.files if f.name == "Red.mat"})
        same([seeing.picture(f) for f in wanted.values()], [0] * 4)
        assert all(map(seeing.is_to_come, wanted.values()))
        began = importing.time.monotonic()
        while (state.to_draw or state.sketching) and importing.time.monotonic() - began < 100:
            sketching._look()
            importing.time.sleep(0.05)
        state.spent = 0.0
        there = lambda f: seeing.key(f) in state.pictures   # noqa: E731  (with no window, no picture has an icon)
        same({n: (there(f), seeing.has_none(f), seeing.is_to_come(f)) for n, f in wanted.items()},
             {"Jacket.prefab": (True, False, False), "Red.mat": (True, False, False), "Broken.prefab": (True, False, False), "Bare.prefab": (False, True, False)})
        drawn = bpy.data.images.load(str(sketching.kept(wanted["Red.mat"])))
        same(tuple(drawn.size), (sketching.WIDE,) * 2)
        middle = drawn.pixels[(128 * 256 + 128) * 4:][:3]
        assert middle[0] > 2 * middle[2], f"in its own colour: {middle}"
        same(all_of_it(), before, "nothing in the project was touched")
        for f in wanted.values():   # (and after a new start, they're there at once)
            state.pictures.pop(seeing.key(f), None)
        state.spent = 0.0
        seeing.picture(wanted["Jacket.prefab"])
        assert there(wanted["Jacket.prefab"]) and not state.to_draw
        assert state.pictured
        session.preferences().draw_projects = False
        same(state.pictured, False)
        session.preferences().draw_projects = True
        same((state.pictured, any(k.startswith("f:") for k in state.no_picture)), (True, False), "at once, for the project that's open")
        # one it was drawing as you went to another product is let go
        state.no_picture.clear()
        sketching.kept(wanted["Red.mat"]).unlink()
        state.pictures.pop(seeing.key(wanted["Red.mat"]), None)
        state.spent = 0.0
        seeing.picture(wanted["Red.mat"])
        assert sketching._begin()
        run, work = state.sketching["run"], state.sketching["work"]
        ask.where = "PRODUCTS"
        choose("Rusk Avatar")
        sketching._look()
        same((state.sketching, run.poll() is None, work.exists()), (None, False, False))
    finally:
        sketching.able = able
        sketching.stop()
        ask.where = "PRODUCTS"


def how_far_an_import_has_got():
    """Issue #816: one bar for all of an import, that never goes back, and goes when it's over."""
    progressing = importlib.import_module(f"{NAME}.progressing")
    choose("Whole Avatar", "AVATAR")
    lib, product, item, held = importing.chosen([f.name for f in session.state.files].index("Kitsu.prefab"))
    same(session.state.coming_in, "Kitsu.prefab")
    bar = session.state.bar = progressing.Bar(session.state.coming_in)
    same((bpy.ops.hoard.stop.poll(), bar.said, bar.percent), (True, words.say("Reading it"), 0))
    work, answer, seen = importing.bring_prefab(bpy.context, lib, product, item, held, True), None, []
    try:
        while True:
            job = importing._Job.__new__(importing._Job)   # (without its thread: here it's done in this one)
            job.todo = work.send(answer)
            job.holding, job.said, job.of, job.part = (getattr(job.todo, name, given) for name, given in (("holding", False), ("said", None), ("of", (0.0, 0.4)), ("part", 0.0)))
            job.stopped = False
            for part in (0.0, 1.0):
                job.tell(part)
                bar.at(job.said, job.done, job.holding)
                seen.append((bar.said, bar.part, bar.waits))
            answer = job.todo(job.tell, job.stop)
    except StopIteration:
        pass
    parts = [part for _, part, _ in seen]
    same((parts, parts[0]), (sorted(parts), 0.0), "it never goes back")
    assert 0.85 <= parts[-1] <= 1.0, parts   # (its textures come last, when a model's own need any)
    same([said for said, _, _ in dict.fromkeys(seen)][:3:2], [words.say("Reading it"), words.say("Models: {} of {}").format(1, 2)])
    same((seen[0][2], seen[-1][2]), (False, True), "nothing else can be done once some of it's in")
    same(bpy.ops.hoard.stop(), {"FINISHED"})
    same(bar.stopped, True)
    bar.at("", 0.2)
    same(bar.part, parts[-1])
    held = session.state.pictures[progressing.KEPT]   # (the tab's picture of it)
    same((tuple(held.image_size), progressing.icon()), ((progressing.SIDE,) * 2, held.icon_id))
    drawn = np.empty(progressing.SIDE ** 2 * 4, np.float32)
    held.image_pixels_float.foreach_get(drawn)
    built = importlib.import_module(f"{NAME}.mascot").picture(bar.part, progressing.SIDE, behind=progressing.CARD)
    assert np.abs(drawn - built.ravel()).max() < 0.01, "as it's built by now"
    session.opened()   # (another file: whatever became of the import, its bar goes)
    same((session.state.bar, bar.drawn, bpy.ops.hoard.stop.poll()), (None, None, False))


def a_mascot_is_built_and_comes_to_life():
    """Instead of a bar: hollow and grey, its armature, its colours from its feet up, and, once it's all in, it opens its eyes, hops and waves; and goes."""
    mascot, progressing = (importlib.import_module(f"{NAME}.{n}") for n in ("mascot", "progressing"))
    side = 160

    def of(colour, *how):
        """How much of its picture is nearly that colour, and which rows that's in."""
        dots = mascot.picture(how[0], side, *how[1:])
        same((dots.shape, bool(np.isfinite(dots).all()), dots.min() >= 0, dots.max() <= 1.0001), ((side, side, 4), True, True, True))
        there = (dots[..., 3] > 0.9) & (np.abs(dots[..., :3] - np.array(colour) / 255).max(axis=-1) < 0.06)
        return int(there.sum()), np.where(there.any(axis=1))[0]
    same([of(c, 0.0)[0] for c in (mascot.GOLD, mascot.DARK, mascot.BONE, mascot.PALE, mascot.NEW)], [0] * 5, "hollow and grey")
    assert of(mascot.GREY, 0.0)[0] > 300
    bones = [of(mascot.PALE, p)[0] + of(mascot.NEW, p)[0] for p in (0.05, 0.12, 0.2, 0.3, 0.4)]
    same(bones, sorted(bones), "bone by bone")
    assert bones[0] > 0 and of(mascot.GOLD, mascot.ARMATURE)[0] == 0, "it's all there before any colour is"
    gold = [of(mascot.GOLD, p) for p in (0.55, 0.65, 0.75, 0.85, 0.95, 1.0)]
    much, tops = [g[0] for g in gold], [g[1].max() for g in gold]
    same((much, tops), (sorted(much), sorted(tops)), "higher and higher")
    assert much[0] > 0 and much[-1] > side * side / 6
    same([of(c, 1.0)[0] for c in (mascot.PALE, mascot.GREY)], [0, 0], "nothing of what's inside is seen")
    # its eyes shut, then open; off the ground; and at rest again with its hand up
    ink = [of(mascot.INK, 1.0, t)[0] for t in (0.0, 0.46, 1.6)]
    assert ink[1] > 1.4 * ink[0] and of(mascot.DARK, 1.0, 0.46)[1].min() > of(mascot.DARK, 1.0, 1.6)[1].min() + 5, ink
    hand = [mascot._wave(t)[1] for t in (-1.0, 0.0, 1.0, mascot.LASTS)]
    assert abs(hand[0] - 15) < 0.1 and abs(hand[1] - 15) < 0.1 and hand[2] < 0 and abs(hand[3] - 15) < 0.1, hand
    assert (mascot.picture(0.0, side, None, (0.2, 0.2, 0.2))[..., 3] > 0.999).all(), "on a card"
    # its card's gold edge is only that: what's under the card would show through as it goes
    size = lambda points, those: sum(abs((b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])) / 2 for a, b, c in ([points[i] for i in t] for t in those))   # noqa: E731
    whole = lambda points: size([(100.0, 60.0), *points], [(0, n + 1, (n + 1) % len(points) + 1) for n in range(len(points))])   # noqa: E731
    carrying = importlib.import_module(f"{NAME}.carrying")
    near(size(*carrying._edging(0, 0, 200, 120, 8, 2)), whole(carrying._around(-2, -2, 204, 124, 10)) - whole(carrying._around(0, 0, 200, 120, 8)))
    # with no window, or when it's stopped, it's gone at once; and another import doesn't wait for the last one's to go
    bar = progressing.Bar("Kitsu.prefab")
    bar.over(True)
    same((bar.drawn, session.state.alive), (None, None))
    bar = session.state.alive = progressing.Bar("Kitsu.prefab")
    bar.asked = 1.0   # (as if it had been seen for long enough)
    same((progressing._living(), bar.drawn, session.state.alive, progressing._living()), (None, None, None, None))
    bar = session.state.alive = progressing.Bar("Kitsu.prefab")
    other = progressing.Bar("Rusk.prefab")
    same((bar.drawn, session.state.alive, other.drawn is not None), (None, None, True))
    other.over()
    bar = session.state.alive = progressing.Bar("Kitsu.prefab")
    session.opened()
    same((bar.drawn, session.state.alive), (None, None))


def a_prefab_thats_stopped_leaves_nothing():
    bpy.ops.mesh.primitive_cube_add()
    mine = bpy.context.active_object
    mine.name = "Body"
    choose("Whole Avatar", "AVATAR")
    before = {k: {t.as_pointer() for t in getattr(bpy.data, k)} for k in importing.ALL_KINDS}
    lib, product, item, held = importing.chosen([f.name for f in session.state.files].index("Kitsu.prefab"))
    work, answer, asked = importing.bring_prefab(bpy.context, lib, product, item, held, True), None, 0
    try:
        while True:
            todo = work.send(answer)
            asked += 1
            if asked == 3:   # (the avatar's model is in, and the jacket's is next)
                assert len(bpy.data.objects) > 1
                work.throw(contents.Stopped())
            answer = todo(lambda part: None, lambda: None)
    except contents.Stopped:
        pass
    same({k: {t.as_pointer() for t in getattr(bpy.data, k)} for k in importing.ALL_KINDS}, before)
    same(mine.name, "Body")
    made = bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Kitsu.prefab")
    same(sorted(o.name for o in made if o.type == "MESH"), ["Body.001", "Fish", "Hat", "Jacket", "Scarf"], "one of yours has its name: yours keeps it")
    same(len(next(o for o in made if o.name == "Body.001").data.shape_keys.key_blocks), 3, "and the right mesh got it")


def prefabs_with_something_missing():
    choose("Whole Avatar", "PREFAB")
    at = [f.name for f in session.state.files].index
    assert "nothing to see in Bare.prefab" in refused(bpy.ops.hoard.import_prefab, at=at("Bare.prefab"))
    same((len(bpy.data.objects), len(bpy.data.collections)), (0, 0), "nothing is left behind")
    lib, product, item, held = importing.chosen(at("Broken.prefab"))
    work, answer = importing.bring_prefab(bpy.context, lib, product, item, held, True), None
    try:
        while True:
            answer = work.send(answer)(lambda part: None, lambda: None)
    except StopIteration as end:
        same(end.value, ("Imported Broken.prefab. Files it uses that Hoard couldn't find: 1.", "WARNING"))
    same([o.name for o in bpy.data.objects], ["Broken"])


def played(frame):
    """The scene at a frame: played there, when that's further on (Blender's particles go a frame at a time)."""
    scene = bpy.context.scene
    for f in range(min(scene.frame_current + 1, frame), frame + 1):
        scene.frame_set(f)
    return bpy.context.evaluated_depsgraph_get()


def pieces(ob, frame, corners=4):
    """What a particle system shows at a frame, as each particle's corners in the scene: an array of (particles, corners, 3)."""
    out = []
    for one in played(frame).object_instances:
        if one.is_instance and one.parent.original == ob:
            mesh = one.object.data
            flat = np.empty(len(mesh.vertices) * 3, np.float32)
            mesh.vertices.foreach_get("co", flat)
            place = np.array(one.matrix_world)
            out.append(flat.reshape(-1, 3) @ place[:3, :3].T + place[:3, 3])
    return np.array(out).reshape(-1, corners, 3)


def middles(ob, frame, corners=4):
    """Where each of its particles is, the lowest first."""
    each = pieces(ob, frame, corners).mean(axis=1)
    return each[np.argsort(each[:, 2])]


def near(got, wanted, what=""):
    """Two lots of numbers, to a millimetre or so."""
    got, wanted = np.asarray(got, float), np.asarray(wanted, float)
    assert got.shape == wanted.shape and np.abs(got - wanted).max(initial=0) < 2e-3, f"{what}: {got.round(4).tolist()} isn't {wanted.round(4).tolist()}"


def a_prefabs_particle_systems():
    """They're Blender's own, and go where Unity's go; what only another gives off isn't there, and what's off is hidden."""
    said, made = put_together("Assets/Kitsu/More/Sparks.prefab")
    particles = importlib.import_module(f"{NAME}.particles")
    those = {n: o for n, o in made.items() if particles.MARK in o}
    same(sorted(those), ["Big", "Cubes", "Jet", "Later", "Off", "Pages", "Pop", "Rain", "Ribbons", "Slow", "Small", "Streaks"])
    assert "Its particle systems are in Hoard's tab, under Particles: 12." in said and "as other particles give them off: 1." in said, said
    same(sorted(n for n, o in those.items() if o.hide_get()), ["Later", "Off"])
    assert all(m.type == "PARTICLE_SYSTEM" for o in those.values() for m in o.modifiers) and all(o.particle_systems for o in those.values())
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base, scene.frame_start = 24, 1.0, 1
    jet = {f: middles(made["Jet"], f) for f in (1, 2, 40, 41)}
    near(jet[1][:, :2], np.zeros((10, 2)), "straight up")
    near(np.diff(jet[1][:, 2]), [0.2] * 9, "one each tenth of a second, at 2 metres a second")
    assert 1 <= jet[1][0, 2] < 1.2 and len(jet[40]) == 10, jet[1]
    near(jet[41][1:, 2] - jet[40][:-1, 2] if jet[41][0, 2] < jet[40][0, 2] else jet[41][:, 2] - jet[40][:, 2], [2 / 24] * (9 if jet[41][0, 2] < jet[40][0, 2] else 10), "a frame later")
    near(middles(made["Jet"], 2), jet[2], "the same, once you're back at a frame")
    ages = lambda heights: np.sqrt((1 - heights) / 4.905)   # noqa: E731
    near(np.diff(ages(middles(made["Rain"], 30)[::-1][:, 2])), [0.2] * 4, "falling")
    slow = -np.log(1 - (middles(made["Slow"], 30)[:, 2] - 1)) / 2
    near(np.diff(slow), [0.1] * 9, "held back by the air")
    same([len(pieces(made["Pop"], f)) for f in (1, 12, 14, 24, 26, 60)], [0, 0, 8, 8, 0, 0], "once: half a second in, for half a second")
    near(middles(made["Pop"], 14)[:, 2], [1 + 2 * (13 / 24 - 0.5)] * 8)
    cubes = pieces(made["Cubes"], 30, 8)
    where, wide = cubes.mean(axis=1), np.ptp(cubes, axis=1)
    order = np.argsort(-where[:, 0])
    near(np.diff(where[order][:, 0]), [-0.25] * 3, "Unity's x is the other way here")
    near(wide[order], [[0.1 * (1 - 2 * x)] * 3 for x in where[order][:, 0]], "three times the size by the end")
    near(np.diff(middles(made["Big"], 30)[:, 2]), [0.4] * 9, "as big as what it's in")
    near(np.diff(middles(made["Small"], 30)[:, 2]), [0.2] * 9, "only as big as it is itself")
    long = pieces(made["Streaks"], 30, 8)[:, :4]   # (one of the two pictures across each other)
    near(np.sort(np.linalg.norm(long - long[:, :1], axis=2), axis=1)[:, 1:3], [[0.1, 0.4]] * 10, "twice as long as it's wide, and a tenth of its speed")
    behind = pieces(made["Ribbons"], 30, 8)
    near(np.ptp(behind, axis=1).max(axis=1), [1.0, 0.1167], "what's behind each: as far as it goes in half its life, or as it has come")
    # one that plays once can be begun again from here; and they're shown and hidden
    scene.frame_set(100)
    bpy.context.view_layer.objects.active = made["Jet"]
    same([o.name for o in particles.of(made["Jet"])], sorted(those, key=str.casefold))
    bpy.ops.hoard.play_particles(name="Pop")
    same([len(pieces(made["Pop"], f)) for f in (100, 113, 126)], [0, 8, 0])
    bpy.ops.hoard.show_particles(name="", on=False)
    assert all(o.hide_get() and o.hide_render for o in those.values())
    bpy.ops.hoard.show_particles(name="Off", on=True)
    same([n for n, o in those.items() if not o.hide_get()], ["Off"])


def an_avatars_particles():
    """They go with the bone they're on, and the avatar's own toggle shows them."""
    said, made = put_together("Assets/Kitsu/More/Breath.prefab")
    particles = importlib.import_module(f"{NAME}.particles")
    breath = next(o for o in made.values() if particles.MARK in o)
    rig = next(o for o in made.values() if o.type == "ARMATURE" and "Hips" in o.data.bones)
    assert "under Particles: 1." in said and "under Toggles." in said, said
    same((breath.parent, breath.parent_type, breath.parent_bone), (rig, "BONE", "Head"))
    assert breath.hide_get() and breath.hide_render
    [toggle] = switching.listed(rig[switching.HELD])
    same(toggle[2:], ("Effects/Breath", False))
    bpy.context.view_layer.objects.active = rig
    same(bpy.ops.hoard.toggle(prefab=toggle[0], toggle=toggle[1], on=True), {"FINISHED"})
    assert not breath.hide_get() and not breath.hide_render
    before = middles(breath, 30)
    near(np.sort(before[:, 1]), np.sort(before[:, 1])[0] + np.arange(10) * 0.2, "forwards, in Blender's way round")
    near(before[:, 2], [1.5] * 10)
    hips = rig.pose.bones["Hips"]
    hips.matrix = Matrix.Translation((0, 0, 0.5)) @ hips.matrix
    bpy.context.scene.frame_set(1)   # (what's in the air already stays where it is)
    near(middles(breath, 30)[:, 2] - before[:, 2], [0.5] * 10, "with the avatar")
    same([o.name for o in particles.of(rig)], [breath.name])


def emitted(said, drawn=None, place=None, look=None, name="Made up"):
    """A particle system by itself, from what Unity says of it: (its object, what Hoard says it comes to)."""
    particles, reader = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "shared.particles"))
    said = reader.read(said, drawn or {})
    ob = particles.make(name, said, look)
    bpy.context.scene.collection.objects.link(ob)
    ob.matrix_world = place or Matrix()
    bpy.context.scene.frame_set(1)
    particles.fill(bpy.context, [ob])
    return ob, said


def particles_that_hardly_come():
    """One that never comes to a whole particle, or whose particles have no life, is made like any other, and shows none."""
    particles, reader = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "shared.particles"))
    few = {"minMaxState": "1", "scalar": "1", "maxCurve": {"m_Curve": [{"time": "0", "value": "0"}, {"time": "1", "value": "0.1"}]}}
    for rate, life in ((few, "1"), ("10", "0"), ("0.01", "1")):
        ob, said = emitted({"lengthInSec": "2", "InitialModule": {"startLifetime": life}, "EmissionModule": {"enabled": "1", "rateOverTime": rate}})
        assert reader.seen(said)
        same(len(pieces(ob, 30)), 0, f"{life} {rate}")
    # and one with far too many is made with fewer: bursts that come again and again
    burst = {"time": "0", "countCurve": "4000", "cycleCount": "0", "repeatInterval": "0.01"}
    ob, said = emitted({"lengthInSec": "5", "InitialModule": {"startLifetime": "5", "maxNumParticles": "100000"}, "EmissionModule": {"enabled": "1", "m_Bursts": [burst]}})
    there = len(pieces(ob, 30))
    assert 0 < there <= particles.MANY and ob.particle_systems[0].settings.count <= 2 * particles.AGAIN, (there, ob.particle_systems[0].settings.count)
    # no more at once than Unity lets there be
    ob, said = emitted({"InitialModule": {"startLifetime": "1", "maxNumParticles": "6"}, "EmissionModule": {"enabled": "1", "rateOverTime": "10"}})
    assert {len(pieces(ob, f)) for f in range(2, 60)} <= set(range(7)), "six, then none until they've gone"


def particles_go_as_unity_says():
    """What pushes, slows, turns and stirs them, on an emitter that's turned and scaled, at other frame rates: near to where Unity's go."""
    particles = importlib.import_module(f"{NAME}.particles")
    number = lambda n: {"minMaxState": "0", "scalar": str(n)}   # noqa: E731
    curve = lambda *v: {"minMaxState": "1", "scalar": "1", "maxCurve": {"m_Curve": [{"time": str(t), "value": str(y), "inSlope": str(v[-1][1] - v[0][1]), "outSlope": str(v[-1][1] - v[0][1])} for t, y in v]}}   # noqa: E731
    base = {"InitialModule": {"startLifetime": "2", "startSpeed": "3", "startSize": "0.2"}, "EmissionModule": {"enabled": "1", "rateOverTime": "10"},
            "ShapeModule": {"enabled": "1", "type": "4", "angle": "25", "radius": {"value": "0.5"}}}
    with_ = {
        "nothing else": ({}, 0.002), "falling": ({"InitialModule": {**base["InitialModule"], "gravityModifier": "0.5"}}, 0.002),
        "held back": ({"ClampVelocityModule": {"enabled": "1", "dampen": "0", "magnitude": number(1), "drag": number(1.5)}}, 0.03),
        "pushed": ({"ForceModule": {"enabled": "1", "x": number(1), "y": number(2), "z": number(0), "inWorldSpace": "1"}}, 0.6),
        "carried": ({"VelocityModule": {"enabled": "1", "x": number(0.5), "y": number(0), "z": number(-1), "speedModifier": number(1)}}, 0.002),
        "slowing down": ({"VelocityModule": {"enabled": "1", "x": number(0), "y": number(0), "z": number(0), "speedModifier": curve((0, 1), (1, 0))}}, 0.35),
        "faster": ({"simulationSpeed": "2"}, 0.002),
        "held to a speed": ({"InitialModule": {**base["InitialModule"], "startSpeed": "30"}, "ShapeModule": {**base["ShapeModule"], "radius": {"value": "0"}},
                             "ClampVelocityModule": {"enabled": "1", "dampen": "0.6", "magnitude": number(1)}}, 0.1),
    }
    scene = bpy.context.scene
    place = Matrix.LocRotScale(Vector((1, 2, 3)), Matrix.Rotation(0.7, 3, "X") @ Matrix.Rotation(0.4, 3, "Z"), Vector((1.5, 1.5, 1.5)))
    for second in (24, 60):
        scene.render.fps, scene.frame_start = second, 1
        for what, (more, off) in with_.items():
            ob, said = emitted({**base, **more}, place=place)
            for m in ob.particle_systems[0].settings.texture_slots:   # (all at once from one place: only how they go is asked)
                assert m is None or m.texture_coords in ("UV", "STRAND")
            holder = ob.evaluated_get(played(second)).particle_systems[0].particles
            local = np.array(place.to_3x3()) @ particles.UNITYS
            own = np.linalg.inv(local) @ particles.UNITYS
            each = particles.Each(1, 1)
            alive = [p for p in holder if p.alive_state == "ALIVE"]
            assert len(alive) >= 9, (what, len(alive))
            began = [np.array(ob.matrix_world @ ob.data.polygons[n].center)
                     for n, p in enumerate(holder) if p.alive_state == "ALIVE"]
            faces = [np.array(ob.data.polygons[n].normal) for n, p in enumerate(holder) if p.alive_state == "ALIVE"]
            worst = 0.0
            for p, start, face in zip(alive, began, faces):
                part = (scene.frame_current - p.birth_time) / p.lifetime
                if what in ("nothing else", "falling", "held back", "slowing down", "faster", "held to a speed"):   # (they set out as they do in Unity)
                    fast = 30 if what == "held to a speed" else 3
                    start = start if fast == 3 else np.array(place.translation)   # (it shoots out: in a frame it's further on)
                    out = np.array(place.to_3x3().inverted().transposed()) @ face
                    speed = np.linalg.inv(local) @ out
                    speed = speed / np.linalg.norm(speed) * fast
                    way = particles.ways(said, each, np.zeros((1, 3)), speed[None], np.array([0.2]), np.array([2.0]), own)[:, 0] @ local.T
                    there = np.array([np.interp(part * particles.STEPS, np.arange(particles.STEPS + 1), way[:, k]) for k in range(3)])
                    if fast == 3 or part > 0.05:
                        worst = max(worst, float(np.linalg.norm(np.array(p.location) - start - there)))
            assert worst < off + 0.02, f"{what} at {second} frames a second: {worst:.3f} m off"
            same(round(holder[0].lifetime * scene.render.fps ** -1, 3), 1.0 if what == "faster" else 2.0, what)
            bpy.data.objects.remove(ob)


def particles_that_grow_one_way():
    """Those that get longer as they live, and not wider, do; and one that's faster than Blender lets a particle be is as fast as it is."""
    curve = lambda a, b: {"minMaxState": "1", "scalar": "1", "maxCurve": {"m_Curve": [{"time": str(t), "value": str(v), "inSlope": str(b - a), "outSlope": str(b - a)} for t, v in ((0, a), (1, b))]}}   # noqa: E731
    said = {"InitialModule": {"startLifetime": "2", "startSpeed": "1", "startSize": "0.2"}, "EmissionModule": {"enabled": "1", "rateOverTime": "5"},
            "SizeModule": {"enabled": "1", "separateAxes": "1", "x": curve(1, 1), "curve": curve(1, 1), "y": curve(0, 1), "z": curve(1, 1)}}
    ob, _ = emitted(said, {"m_RenderMode": "0"}, Matrix.Rotation(-math.pi / 2, 4, "X"))   # (they go up a metre a second)
    each = pieces(ob, 30)
    age, sides = each.mean(axis=1)[:, 2] / 2, np.sort(np.linalg.norm(each[:, 1:3] - each[:, 0:2], axis=2), axis=1)
    assert len(each) >= 9 and np.ptp(age) > 0.7, age
    near(sides, np.sort(np.stack((np.full(len(age), 0.2), 0.2 * age), 1), axis=1), "as wide as it was, and longer the older it is")
    ob, _ = emitted({"looping": "0", "InitialModule": {"startLifetime": "5", "startSpeed": "3000", "startSize": "1"}, "EmissionModule": {
        "enabled": "1", "m_Bursts": [{"time": "0", "countCurve": "1", "cycleCount": "1", "repeatInterval": "1"}]}}, {"m_RenderMode": "0"}, Matrix.Rotation(-math.pi / 2, 4, "X"))
    [[a], [b]] = middles(ob, 13), middles(ob, 25)
    assert abs((b - a)[2] - 1500) < 1, (a, b)


def particles_joined_by_a_ribbon():
    """Unity's ribbons go from each to the one before it: here a streak behind each is as long as that, as wide as they are."""
    particles = importlib.import_module(f"{NAME}.particles")
    ribbon = {"enabled": "1", "mode": "1", "sizeAffectsWidth": "1", "widthOverTrail": {"minMaxState": "0", "scalar": "0.5"}}
    said = {"InitialModule": {"startLifetime": "2", "startSpeed": "3", "startSize": "0.2"}, "EmissionModule": {"enabled": "1", "rateOverTime": "10"}, "TrailModule": ribbon}
    ob = particles.make("Ribbon", importlib.import_module(f"{NAME}.shared.particles").read(said, {"m_RenderMode": "5"}), None, bpy.data.materials.new("Ribbon"))
    bpy.context.scene.collection.objects.link(ob)
    particles.fill(bpy.context, [ob])
    same(len(ob.particle_systems), 1)
    each = pieces(ob, 30, 8)
    near(np.sort(np.ptp(each, axis=1).max(axis=1))[1:], [0.3] * (len(each) - 1), "ten a second, at three metres a second; and behind the last, only as far as it has come")
    sizes = np.ptp(each, axis=1)
    near(np.sort(np.delete(sizes, sizes[:, 1].argmin(), axis=0), axis=1)[:, :2], [[0.1, 0.1]] * (len(each) - 1), "half as wide as a particle")
    ends = np.sort(np.stack((each[:, :, 1].min(axis=1), each[:, :, 1].max(axis=1)), 1) * -1, axis=None)   # (they go one way)
    assert len(each) >= 19 and abs(np.diff(ends)[1::2]).max() < 0.01 and abs(ends[0]) < 0.01, "with nothing between them, from where they begin"
    said["EmissionModule"] = {"enabled": "1", "m_Bursts": [{"time": "0", "countCurve": "8", "cycleCount": "1", "repeatInterval": "1", "probability": "0"}]}
    ob, _ = emitted({**said, "looping": "0"}, {"m_RenderMode": "0"})
    same(len(pieces(ob, 5)), 8, "one that hardly ever comes does this time")
    assert "ribbons that join them" in particles.beyond(importlib.import_module(f"{NAME}.shared.particles").read(said, {}))
    # having them again leaves nothing behind of those it had
    before = {what: len(getattr(bpy.data, what)) for what in ("objects", "meshes", "particles", "textures", "collections")}
    particles.fill(bpy.context, [ob])
    same({what: len(getattr(bpy.data, what)) for what in before}, before)


def particles_are_as_old_as_they_look():
    """Their colour and their picture go with how old each is, in a render, where they face its camera whichever way you look."""
    particles, reader, materials = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "shared.particles", "materials"))
    folder = Path(tempfile.mkdtemp())
    four = bpy.data.images.new("Four", 8, 8)
    colours = np.zeros((8, 8, 4), np.float32)
    colours[4:, :4], colours[4:, 4:], colours[:4, :4], colours[:4, 4:] = (1, 0, 0, 1), (0, 1, 0, 1), (0, 0, 1, 1), (1, 1, 1, 1)   # (the top row's first)
    four.pixels.foreach_set(colours.ravel())
    four.filepath_raw, four.file_format = str(folder / "four.png"), "PNG"
    four.save()
    run = {"minMaxState": "1", "maxGradient": {"key0": {"r": "1", "g": "0", "b": "0", "a": "1"}, "key1": {"r": "0", "g": "0", "b": "1", "a": "1"}, "ctime0": "0", "ctime1": "65535",
                                               "atime0": "0", "atime1": "65535", "m_NumColorKeys": "2", "m_NumAlphaKeys": "2"}}
    pages = {"enabled": "1", "tilesX": "2", "tilesY": "2", "frameOverTime": {"minMaxState": "1", "scalar": "1", "maxCurve": {"m_Curve": [
        {"time": "0", "value": "0", "inSlope": "1", "outSlope": "1"}, {"time": "1", "value": "1", "inSlope": "1", "outSlope": "1"}]}}}
    base = {"InitialModule": {"startLifetime": "2", "startSpeed": "1", "startSize": "0.08"}, "EmissionModule": {"enabled": "1", "rateOverTime": "5"}}
    up = Matrix.Rotation(-math.pi / 2, 4, "X")
    scene, maker = bpy.context.scene, materials.Maker(lambda guid: str(folder / "four.png"))
    those = []
    for n, more in enumerate(({"ColorModule": {"enabled": "1", "gradient": run}}, {"UVModule": pages})):
        said = reader.read({**base, **more}, {})
        look = maker.particle({**reader.dotted(), "dot": False, "main": {"guid": "x", "scale": [1.0, 1.0], "offset": [0.0, 0.0]} if n else None}, None, particles.over(said)[0])
        those.append((emitted({**base, **more}, place=Matrix.Translation((n * 0.5 - 0.25, 0, 0)) @ up, look=look)[0], said))
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    scene.camera, camera.data.type, camera.data.ortho_scale = camera, "ORTHO", 2.2
    camera.location, camera.rotation_euler = (0, -5, 1), (math.pi / 2, 0, 0)
    particles.see(scene, Matrix.Rotation(math.pi / 2, 4, "Z").to_quaternion())   # (you look down at them: they're edge on to the camera)
    scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.pixel_filter_type = "CYCLES", 1, False, "BOX"
    scene.render.resolution_x, scene.render.resolution_y, scene.view_settings.view_transform, scene.render.film_transparent = 110, 220, "Raw", True
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "32"
    scene.render.filepath = str(folder / "seen.exr")
    particles.woken(bpy.context, [ob for ob, _ in those])   # (Blender has forgotten them, as there's more in the scene now: keep() does this while it's open)
    scene.frame_set(40)
    spots = [[tuple(p.location) for p in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).particle_systems[0].particles if p.alive_state == "ALIVE"] for ob, _ in those]
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(scene.render.filepath)
    seen = np.array(image.pixels[:]).reshape(220, 110, 4)
    shutil.rmtree(folder, ignore_errors=True)
    at_ = lambda spot, dx, dz: seen[int((spot[2] - 1 + dz) * 100 + 110), int((spot[0] + dx) * 100 + 55)]   # noqa: E731  (a hundred to a metre)
    same([len(s) for s in spots], [10, 10])
    for spot in spots[0]:
        age = spot[2] / 2   # (they go up a metre a second, for two)
        if 0.04 < age < 0.96:
            r, g, b, a = at_(spot, 0, 0)
            wanted = np.interp(age, [0, 0.5, 1], [1, 0.214, 0])   # (as Unity goes from the one to the other)
            assert a > 0.99 and abs(r - wanted) < 0.03 and abs(b - np.interp(age, [0, 0.5, 1], [0, 0.214, 1])) < 0.03 and g < 0.01, (age, r, g, b, a)
    page = {0: (1, 0, 0), 1: (0, 1, 0), 2: (0, 0, 1), 3: (1, 1, 1)}
    for spot in spots[1]:
        age = spot[2] / 2 * 4
        if 0.1 < age % 1 < 0.9:
            near(at_(spot, 0.01, 0.01)[:3], page[int(age)], f"the picture at {age / 4:.2f} of its life")


def particles_looks_and_settings():
    """Each particle's picture, colour and light, as Unity's shader has them; and none of them at all when they aren't wanted."""
    particles, preparing = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "preparing"))
    _, made = put_together("Assets/Kitsu/More/Sparks.prefab")
    settings = lambda ob: ob.particle_systems[0].settings   # noqa: E731
    look = lambda ob: settings(ob).instance_collection.objects[0].material_slots[0].material   # noqa: E731
    spark = look(made["Jet"])
    same(spark.name, "Spark")
    kinds = sorted(n.type for n in spark.node_tree.nodes)
    assert "ADD_SHADER" in kinds and "BSDF_TRANSPARENT" in kinds and "GROUP" in kinds, kinds
    same([n.image.name for n in spark.node_tree.nodes if n.type == "TEX_IMAGE"], ["skin.png"])
    same([n.uv_map for n in spark.node_tree.nodes if n.type == "UVMAP"], ["UVMap"])
    same(len({look(made[n]).name for n in ("Jet", "Rain", "Big")}), 1, "made once")
    assert any(n.type == "BSDF_PRINCIPLED" for n in look(made["Cubes"]).node_tree.nodes), "lit, as the rest of the scene is"
    assert settings(made["Jet"]) == settings(made["Small"]) != settings(made["Big"]), "those that are alike share their settings"
    same((settings(made["Jet"]).lifetime, round(settings(made["Jet"]).normal_factor, 4), round(settings(made["Rain"]).effector_weights.gravity, 4)), (24.0, 2.0, 1.0), "as you'd set them")
    # the scene is longer, or has more frames in a second: they're worked out again when you say
    scene, before, those = bpy.context.scene, settings(made["Jet"]).count, [o for o in made.values() if particles.MARK in o]
    assert not any(particles.outgrown(scene, o) for o in those)
    scene.frame_end, scene.render.fps = 500, 30
    bpy.context.view_layer.objects.active = made["Jet"]
    same(bpy.ops.hoard.fit_particles(), {"FINISHED"})
    assert settings(made["Jet"]).frame_end >= 499 and settings(made["Jet"]).count > before and not any(particles.outgrown(scene, o) for o in those)
    same(bpy.ops.hoard.fit_particles(), {"CANCELLED"})
    scene.frame_set(1)
    near(np.diff(middles(made["Jet"], 35)[:, 2]), [0.2] * 9, "as they went")
    scene.frame_end, scene.render.fps = 250, 24
    how = preparing.Settings(particles=False)
    count = len(bpy.data.objects)
    try:
        put_together("Assets/Kitsu/More/Sparks.prefab", how=how)
    except importing.Failed as e:
        assert "There's nothing to see in Sparks.prefab" in str(e), e
    else:
        raise AssertionError("there's nothing else in it")
    same(len(bpy.data.objects), count)
    # and a scene, with them twice
    bpy.ops.wm.read_homefile(use_empty=True)
    said, made = scene_put_together(path="Assets/Kitsu/Scenes/Camp.unity")
    those = [o for o in made.values() if particles.MARK in o]
    same((len(those), len({o.data for o in those})), (24, 10), "two of each, and those that are alike, share their particles")
    assert "Its particle systems are in Hoard's tab, under Particles: 24." in said and "as other particles give them off: 2." in said, said
    near(sorted(round(middles(o, 5)[0, 0], 3) for o in those if o.name.startswith("Jet")), [-3, 0], "each where the scene has it")
    said, made = scene_put_together(path="Assets/Kitsu/Scenes/Camp.unity", how=how)
    assert not any(particles.MARK in o for o in made.values()) and "Particles" not in said, said


def a_camera_or_you_they_face():
    """In a render they face its camera, and in the viewport you, wherever that is."""
    particles = importlib.import_module(f"{NAME}.particles")
    _, made = put_together("Assets/Kitsu/More/Sparks.prefab")
    scene = bpy.context.scene
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    for at_, turned in (((5, 0, 1), (math.pi / 2, 0, math.pi / 2)), ((0, 0, 9), (0, 0, 0))):
        camera.location, camera.rotation_euler = at_, turned
        bpy.context.view_layer.update()
        particles.see(scene, None)
        bpy.context.view_layer.update()
        each = pieces(made["Jet"], 10)
        way = np.cross(each[:, 1] - each[:, 0], each[:, 2] - each[:, 0])
        way /= np.linalg.norm(way, axis=1)[:, None]
        near(way @ np.array(camera.matrix_world.col[2][:3]), [1] * 10, "flat to it")
    [goes] = particles.faces(False, True).constraints
    same(goes.target, camera, "in a render, whatever that is by then")
    # what came with something added from another file says it for its own; and so do the nodes of those from before
    theirs, before = particles.faces(False, False).copy(), bpy.data.node_groups.new(particles.FACES, "GeometryNodeTree")
    for name in ("Right", "Up"):
        before.nodes.new("FunctionNodeInputVector").name = name
    camera.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    same(particles.see(scene, None), True)
    for ob in (theirs, particles.faces(False, False)):
        near(ob.rotation_euler, (math.pi / 2, 0, 0))
    same([tuple(round(v, 3) for v in before.nodes[n].vector) for n in ("Right", "Up")], [(1.0, 0.0, 0.0), (0.0, 0.0, 1.0)])
    same(particles.see(scene, None), False, "nothing has turned")


def particles_that_play_again():
    """One that plays once can be begun anywhere, past where the scene ended when it came in too, and after they're baked: each of its particles
    turns and grows as it did the first time, and another that's like it stays as it is."""
    particles, reader = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "shared.particles"))
    number = lambda n: {"minMaxState": "0", "scalar": str(n)}   # noqa: E731
    line = lambda a, b: {"minMaxState": "1", "scalar": "1", "maxCurve": {"m_Curve": [{"time": str(t), "value": str(v), "inSlope": str(b - a), "outSlope": str(b - a)} for t, v in ((0, a), (1, b))]}}   # noqa: E731
    said = reader.read({"looping": "0", "InitialModule": {"startLifetime": "2", "startSpeed": "1", "startSize": "0.2"},
                        "EmissionModule": {"enabled": "1", "m_Bursts": [{"time": "0.25", "countCurve": "4", "cycleCount": "1", "repeatInterval": "1"}]},
                        "RotationModule": {"enabled": "1", "curve": number(1.5)}, "SizeModule": {"enabled": "1", "separateAxes": "1", "x": line(1, 1), "curve": line(1, 1), "y": line(0, 1), "z": line(1, 1)}},
                       {"m_RenderMode": "0"})
    scene = bpy.context.scene
    scene.frame_set(1)
    two = [particles.make(name, said) for name in ("Pop", "Pop too")]
    for ob in two:
        scene.collection.objects.link(ob)
    particles.fill(bpy.context, two)
    same(len({ob.particle_systems[0].settings for ob in two}), 1, "those that are alike share")
    sides = lambda ob, frame: (lambda each: each - each.mean(axis=1, keepdims=True))(pieces(ob, frame))   # noqa: E731
    first = {frame: [sides(ob, frame) for ob in two] for frame in (12, 24, 40)}
    assert len(first[12][0]) == 4 and np.abs(first[40][0] - first[12][0]).max() > 0.02, "they turn, and grow"
    how = lambda ob: [goes.driver.expression for o in ob.particle_systems[0].settings.instance_collection.objects for goes in o.animation_data.drivers]   # noqa: E731
    before = how(two[1])
    bpy.ops.ptcache.bake_all(bake=True)
    scene.frame_end = 600
    for begin in (300, 420):   # (and once more)
        scene.frame_set(begin)
        same(bpy.ops.hoard.play_particles(name="Pop"), {"FINISHED"})
        bpy.context.view_layer.update()
        assert not two[0].particle_systems[0].point_cache.is_baked and two[1].particle_systems[0].point_cache.is_baked, "only the other's are baked still"
        for frame, (was, _) in first.items():
            near(sides(two[0], begin - 1 + frame), was, f"{frame} frames in, from {begin}")
    same((how(two[1]), len({ob.particle_systems[0].settings for ob in two})), (before, 2))


def particles_whichever_frame_youre_on():
    """They come in as they are at the frame you're on, and as you'd have them when you play from the first; what you've posed and haven't
    keyframed stays so. A scene that starts later than Blender's own first frame begins with them."""
    particles = importlib.import_module(f"{NAME}.particles")
    scene, up = bpy.context.scene, Matrix.Rotation(-math.pi / 2, 4, "X")
    said = {"InitialModule": {"startLifetime": "1", "startSpeed": "2"}, "EmissionModule": {"enabled": "1", "rateOverTime": "10"}}
    scene.render.fps, scene.render.fps_base = 24, 1.0

    def filled(first, now):
        """Those of a scene that starts at one frame, made at another."""
        scene.frame_start, scene.frame_end = first, first + 249
        if scene.frame_current != now:
            scene.frame_set(now)
        ob = particles.make("Jet", importlib.import_module(f"{NAME}.shared.particles").read(said, {}))
        scene.collection.objects.link(ob)
        ob.matrix_world = up
        particles.fill(bpy.context, [ob])
        same(scene.frame_current, now)
        return ob
    # an arm that's animated, and a thing with a property of its own: both have been changed since
    rig = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Plain.prefab")}["Kitsu"]
    arm = rig.pose.bones["Upper Arm_L"]
    arm.rotation_mode, arm["how \"far\""] = "QUATERNION", 0.5
    for path in ("rotation_quaternion", "location", '["how \\"far\\""]'):
        arm.keyframe_insert(path, frame=1)
    scene.frame_set(60)
    turn = Euler((0.5, 0.2, 0.1)).to_quaternion()
    arm.rotation_quaternion, arm.location, arm["how \"far\""] = turn, (0, 0.1, 0), 0.75
    ob = filled(1, 60)
    assert arm.rotation_quaternion.rotation_difference(turn).angle < 1e-4 and abs(arm.location.y - 0.1) < 1e-6 and arm["how \"far\""] == 0.75, "in your pose"
    near(np.diff(middles(ob, 60)[:, 2]), [0.2] * 9, "in the air already")
    scene.frame_set(1)
    for frame in (1, 2, 20, 59, 60):
        near(np.diff(middles(ob, frame)[:, 2]), [0.2] * 9, f"played from the first: {frame}")
    # shown again somewhere else, and by an avatar's own toggle
    particles.show([ob], False)
    scene.frame_set(150)
    particles.show([ob], True)
    near(np.diff(middles(ob, 150)[:, 2]), [0.2] * 9, "shown again")
    _, made = put_together("Assets/Kitsu/More/Breath.prefab")
    breath, rig = next(o for o in made.values() if particles.MARK in o), next(o for o in made.values() if o.type == "ARMATURE" and "Hips" in o.data.bones)
    [toggle] = switching.listed(rig[switching.HELD])
    bpy.context.view_layer.objects.active = rig
    same((breath.hide_get(), bpy.ops.hoard.toggle(prefab=toggle[0], toggle=toggle[1], on=True), scene.frame_current), (True, {"FINISHED"}, 150))
    near(np.diff(np.sort(middles(breath, 150)[:, 1])), [0.2] * 9, "by its toggle")
    # a scene from frame 101
    assert not particles.outgrown(scene, ob)
    scene.frame_start = 101
    assert particles.outgrown(scene, ob), "it was made for one that starts sooner"
    for now in (101, 160):
        ob = filled(101, now)
        scene.frame_set(101)
        same([len(pieces(ob, frame)) for frame in (101, 113, 125, 160, 161)], [1, 6, 10, 10, 10], "one after another, from its first frame")
        near(np.diff(middles(ob, 170)[:, 2]), [0.2] * 9)


def particles_are_right_at_any_frame():
    """Whichever frame you go to, without playing there: as they'd be by then, by the sums; wherever they were worked out from, all at once or bit by
    bit; and again once what they're on has been moved, or a setting changed."""
    particles, scene = importlib.import_module(f"{NAME}.particles"), bpy.context.scene
    scene.render.fps, scene.render.fps_base, scene.frame_end = 24, 1.0, 120
    thrown = {"InitialModule": {"startLifetime": "2", "startSpeed": "1", "gravityModifier": "0.5"}, "EmissionModule": {"enabled": "1", "rateOverTime": "5"}}
    on = bpy.data.objects.new("On", None)
    scene.collection.objects.link(on)
    ob, _ = emitted(thrown)
    ob.parent = on

    def there(frame):
        """Where they are at a frame, gone to as you would: the oldest first."""
        scene.frame_set(frame)
        those = [p.location[:] for p in ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).particle_systems[0].particles if p.alive_state == "ALIVE"]
        return np.array(sorted(those, key=lambda at: at[1]))

    def right(what, at=0.0, falls=0.5):
        """Is each where it should be, at frames here and there?"""
        for frame in (100, 1, 37, 2, 119, 60):
            got = there(frame)
            ages = -got[:, 1]   # (a metre a second)
            assert 9 <= len(got) <= 11 and abs(np.diff(ages) + 0.2).max() < 2e-3, (what, frame, ages)
            near(got[:, 2], -9.81 * falls * ages ** 2 / 2, f"{what}: how far they've fallen at {frame}")
            near(got[:, 0], [at] * len(got), f"{what}: at {frame}")
    particles.woken(bpy.context, [ob])   # (it was put in something since)
    right("as it came in")
    for now in (1, 2, 60, 120):
        scene.frame_set(now)
        particles.woken(bpy.context, [ob])
        same(scene.frame_current, now)
        right(f"worked out at {now}")
    held = particles._Kept
    particles._work_out(bpy.context, [ob], 0.0)
    assert held.going is not None, "there was no time for all of it"
    while held.going is not None:
        particles._work_out(bpy.context, held.going[0], 0.01)
    right("bit by bit")

    def kept(what, least=1):
        """Leave it alone, and have it put right: how often it was worked out."""
        real, often = particles._work_out, []
        particles._work_out = lambda *a: (often.append(1), real(*a))
        try:
            for _ in range(60):
                particles.keep()
        finally:
            particles._work_out = real
        assert held.going is None and least <= len(often) < 25, (what, len(often))
        for _ in range(5):
            assert particles.keep() >= 0.25, f"{what}: and then no more"
    scene.frame_set(40)
    kept("as it is", 0)
    on.location.x = 3.0
    bpy.context.view_layer.update()
    kept("moved")
    right("moved", 3.0)
    ob.particle_systems[0].settings.effector_weights.gravity *= 0.5
    bpy.context.view_layer.update()
    kept("a setting")
    right("a setting", 3.0, 0.25)
    same([s.name for s in bpy.data.scenes], [scene.name], "the scene they're worked out in is gone")


def trails_go_where_their_particles_went():
    """What's behind one that's thrown bends as its way did, begins where it did, and goes with it, or catches up with where it ended."""
    particles, reader = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "shared.particles"))
    scene = bpy.context.scene
    scene.render.fps, scene.render.fps_base = 24, 1.0

    def thrown(dies):
        """One particle, thrown along and pulled down, with a trail that's half its life long."""
        said = {"looping": "0", "lengthInSec": "1", "InitialModule": {"startLifetime": "1", "startSpeed": "4", "startSize": "0.02", "gravityModifier": "1"},
                "EmissionModule": {"enabled": "1", "m_Bursts": [{"time": "0", "countCurve": "1", "cycleCount": "1", "repeatInterval": "1", "probability": "1"}]},
                "TrailModule": {"enabled": "1", "mode": "0", "lifetime": {"minMaxState": "0", "scalar": "0.5"}, "dieWithParticles": dies}}
        ob = particles.make("Thrown", reader.read(said, {"m_RenderMode": "5"}), None, bpy.data.materials.new("Tail"))
        scene.collection.objects.link(ob)
        particles.fill(bpy.context, [ob])
        return ob
    ob = thrown("1")
    assert 3 <= len(ob.particle_systems) <= particles.PIECES, len(ob.particle_systems)
    for frame, since, until in ((4, 0.0, 3 / 24), (19, 0.25, 0.75), (24, 11 / 24, 23 / 24)):
        scene.frame_set(frame)
        spots = pieces(ob, frame, 8).reshape(-1, 3)
        spots = spots[np.abs(spots[:, 1]).argsort()]
        along = -spots[:, 1] / 4   # (when it was there)
        assert np.abs(spots[:, 2] + 9.81 * along ** 2 / 2).max() < 0.06, (frame, spots.round(3).tolist(), "it bends as the way does")
        assert abs(along.min() - since) < 0.06 and abs(along.max() - until) < 0.06, (frame, along.min(), along.max())
    same(len(pieces(ob, 27, 8)), 0, "it's gone when its particle is")
    ob = thrown("0")
    scene.frame_set(31)
    left = pieces(ob, 31, 8).reshape(-1, 3)
    assert len(left) and -left[:, 1].min() / 4 > 0.7, "this one's is still there, and catches up"
    # straight on, one piece will do; and Hoard's button has them all begin again, each as much later as it was
    ob = particles.make("Straight", reader.read({"InitialModule": {"startLifetime": "1", "startSpeed": "2"}, "EmissionModule": {"enabled": "1", "rateOverTime": "5"},
                                                 "TrailModule": {"enabled": "1", "mode": "0"}}, {"m_RenderMode": "5"}), None, bpy.data.materials.new("Tail"))
    scene.collection.objects.link(ob)
    particles.fill(bpy.context, [ob])
    same(len(ob.particle_systems), 1)
    ob = thrown("1")
    apart = np.diff([s.settings.frame_start for s in ob.particle_systems])
    scene.frame_set(50)
    particles.play(bpy.context, ob)
    particles.woken(bpy.context, [ob])
    near(np.diff([s.settings.frame_start for s in ob.particle_systems]), apart, "each as much later")
    spots = pieces(ob, 50 + 18, 8).reshape(-1, 3)
    assert np.abs(spots[:, 2] + 9.81 * (spots[:, 1] / 4) ** 2 / 2).max() < 0.06 and spots[:, 1].min() < -2.8, spots.round(3).tolist()


def what_plays_once_plays_when_switched_on():
    """An effect that's over in a moment begins when its toggle switches it on, as it does in Unity, and not at the scene's first frame."""
    particles, scene = importlib.import_module(f"{NAME}.particles"), bpy.context.scene
    _, made = put_together("Assets/Kitsu/More/Breath.prefab")
    breath, rig = next(o for o in made.values() if particles.MARK in o), next(o for o in made.values() if o.type == "ARMATURE" and "Hips" in o.data.bones)
    said = {**json.loads(breath[particles.SAID]), "loops": False, "rate": [0.0], "bursts": [[0.0, 6, 6, 1.0, 1, 1.0]], "life": [0.5]}
    breath[particles.SAID], breath[particles.MARK] = json.dumps(said), "once"
    particles.fill(bpy.context, [breath])
    [toggle] = switching.listed(rig[switching.HELD])
    bpy.context.view_layer.objects.active = rig
    scene.frame_set(80)
    same(bpy.ops.hoard.toggle(prefab=toggle[0], toggle=toggle[1], on=True), {"FINISHED"})
    same([len(pieces(breath, frame)) for frame in (84, 90, 95)], [6, 0, 0] if scene.render.fps == 12 else [6, 6, 0], "all at once, for half a second")


def a_particle_whose_picture_isnt_here():
    """A soft dot, whichever way its material is drawn, and the whole of one where there'd be a sheet of pictures; a mesh is just its colour."""
    particles, reader, materials = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "shared.particles", "materials"))
    maker = materials.Maker(lambda guid: None)
    sheet = {"UVModule": {"enabled": "1", "tilesX": "2", "tilesY": "2"}, "InitialModule": {}, "EmissionModule": {"enabled": "1", "rateOverTime": "5"}}
    main = {"guid": "x", "scale": [1.0, 1.0], "offset": [0.0, 0.0]}
    for how in ("cut", "solid", "over", "add"):
        look = maker.particle({**reader.dotted(), "dot": False, "main": main, "how": how}, None, particles.over(reader.read(sheet, {}))[0])
        away = next(n for n in look.node_tree.nodes if n.type == "VECT_MATH" and n.operation == "LENGTH")
        near_it = away.inputs[0].links[0].from_node.inputs[0].links[0].from_node
        same((near_it.type, any(n.type == "MATH" and n.operation == "GREATER_THAN" for n in look.node_tree.nodes)), ("UVMAP", False), how)
        assert look.surface_render_method == "BLENDED" if bpy.app.version >= (4, 2, 0) else look.blend_method == "BLEND", how
    cube = maker.particle({**reader.dotted(), "dot": False, "main": main, "how": "solid"}, None, particles.over(reader.read({}, {"m_RenderMode": "4"}))[0])
    assert not any(n.type == "VECT_MATH" for n in cube.node_tree.nodes), "a dot would be nothing on a mesh"


def saved_particles_still_face_you():
    """What turns their pictures to whoever is looking is saved with them; and what an earlier Hoard for Blender's file came without is there again."""
    particles, scene = importlib.import_module(f"{NAME}.particles"), bpy.context.scene
    given = {"InitialModule": {"startLifetime": "1", "startSpeed": "1"}, "EmissionModule": {"enabled": "1", "rateOverTime": "10"}}
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    scene.camera, camera.rotation_euler = camera, (1.2, 0.0, 0.7)
    names = {"You": {}, "Upright": {"m_RenderMode": "3"}, "Own": {"m_RenderAlignment": "2"}, "Way": {"m_RenderAlignment": "4"}}
    for name, drawn in names.items():
        emitted(given, drawn, Matrix.Rotation(0.5, 4, "X"), name=name)

    def held():
        """What each one's pictures are held by, and how a picture is turned in a render."""
        bpy.context.view_layer.update()
        out = {}
        for name in names:
            pictures = [p for s in bpy.data.objects[name].particle_systems for p in s.settings.instance_collection.objects]
            out[name] = sorted((p.hide_render, p.hide_viewport, p.parent.name if p.parent else "", [round(v, 3) for row in p.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world for v in row]
                                if p.hide_viewport else []) for p in pictures)
        return out
    before = held()
    assert all(one[2] for name in ("You", "Upright", "Own") for one in before[name]) and not any(one[2] for one in before["Way"]), before
    with tempfile.TemporaryDirectory() as at_:
        path = os.path.join(at_, "a.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        same(held(), before, "as it was saved")
        for ob in bpy.data.objects:   # (as they were in 0.12 and 0.13)
            if particles.HOLDS in ob:
                del ob[particles.HOLDS]
        damaged = bpy.data.objects.new("A damaged one", None)   # (it comes before the others, and none of them is worse for it)
        damaged[particles.MARK], damaged[particles.SAID] = "loops", "[]"
        bpy.context.scene.collection.objects.link(damaged)
        real, bpy.app.handlers.load_post[:] = list(bpy.app.handlers.load_post), []
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        bpy.app.handlers.load_post[:] = real
        assert not any(one[2] for name in names for one in held()[name]), "Blender leaves out what nothing uses"
        bpy.ops.wm.open_mainfile(filepath=path)
        same({name: [one[:2] for one in those] for name, those in held().items()}, {name: [one[:2] for one in those] for name, those in before.items()})
        same(held(), before, "it's put right as it's opened")


def many_particles_in_a_long_scene():
    """More than there can be in all: fewer come, and they last as long as the scene does."""
    particles, scene = importlib.import_module(f"{NAME}.particles"), bpy.context.scene
    scene.frame_end = 5000
    ob, _ = emitted({"InitialModule": {"startLifetime": "1", "startSpeed": "2", "maxNumParticles": "5000"}, "EmissionModule": {"enabled": "1", "rateOverTime": "1000"}})
    assert ob.particle_systems[0].settings.count <= 1 << particles.IN_ALL.bit_length(), ob.particle_systems[0].settings.count
    scene.frame_set(4990)
    there = np.sort(middles(ob, 5000)[:, 1])
    assert len(there) > 300 and np.diff(there).max() < 0.02, (len(there), "as thick all of the way")


def only_some_particles_leave_a_trail():
    """As many as Unity says; and one whose own look is left out, as it only changes how the screen looks, shows its trails and no more."""
    particles, reader, materials = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "shared.particles", "materials"))
    said = {"InitialModule": {"startLifetime": "2", "startSpeed": "3", "startSize": "0.2", "maxNumParticles": "1000"}, "EmissionModule": {"enabled": "1", "rateOverTime": "200"}}
    for share, least, most in ((0.25, 0.15, 0.35), (0.0, 0.0, 0.0), (1.0, 1.0, 1.0)):
        ob = particles.make("Tails", reader.read({**said, "TrailModule": {"enabled": "1", "mode": "0", "ratio": str(share)}}, {"m_RenderMode": "0"}), None, bpy.data.materials.new("Tail"))
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.scene.frame_set(1)
        particles.fill(bpy.context, [ob])
        each = ob.evaluated_get(played(30)).particle_systems
        own, tails = ([p for p in s.particles if p.alive_state == "ALIVE" and p.size > 0] for s in each)
        assert len(own) >= 390 and least <= len(tails) / len(own) <= most, (share, len(own), len(tails))
        bpy.data.objects.remove(ob)
    read, draws = reader.read, materials.Maker.particle
    reader.read = lambda said, drawn, *more: read(said, {**drawn, "m_RenderMode": "0"} if str(drawn.get("m_RenderMode")) == "5" else drawn, *more)
    materials.Maker.particle = lambda self, said, look, how: draws(self, said, look, how) if how["along"] else None
    try:
        _, made = put_together("Assets/Kitsu/More/Sparks.prefab")
    finally:
        reader.read, materials.Maker.particle = read, draws
    [ob] = [o for o in made.values() if particles.MARK in o]
    same((ob.name, len(ob.particle_systems)), ("Ribbons", 1), "nothing's drawn grey in its place")
    assert "(trails)" in ob.particle_systems[0].name, ob.particle_systems[0].name


def particles_arent_what_a_material_goes_on():
    """One dragged over them goes past, to what's behind."""
    dragging = importlib.import_module(f"{NAME}.dragging")
    ob, _ = emitted({"InitialModule": {"startLifetime": "1", "startSpeed": "2", "startSize": "1"}, "EmissionModule": {"enabled": "1", "rateOverTime": "10"}}, {"m_RenderMode": "0"},
                    Matrix.Rotation(-math.pi / 2, 4, "X"))
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 5, 0), rotation=(math.pi / 2, 0, 0))
    wall = bpy.context.active_object
    importlib.import_module(f"{NAME}.particles").see(bpy.context.scene, Matrix.Rotation(math.pi / 2, 4, "X").to_quaternion())
    graph = played(30)
    start, way = Vector((0, -5, 1)), Vector((0, 1, 0))
    hit = bpy.context.scene.ray_cast(graph, start, way)
    assert hit[0] and hit[4] != wall and not importing.takes_materials(hit[4]), "there's one in the way"
    same(dragging._along(bpy.context, start, way)[0], wall)
    bpy.data.objects.remove(wall)
    same(dragging._along(bpy.context, start, way), None)


def a_picture_of_particles():
    """Something of your own that's only particles: they're in its picture, as they are once they've come."""
    root = session.state.lib.root
    (root / "Local").mkdir(exist_ok=True)
    drawing = importlib.import_module(f"{NAME}.drawing")
    particles, materials, reader = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "materials", "shared.particles"))
    same((drawing.SYSTEM, drawing.PICTURE, drawing.FITS, drawing.FACES), (particles.MARK, particles.WHEN, particles.FITS, particles.FACES))
    choose("My hat", "MODEL")
    p = session.product()
    # none of them there at first, and none at the end
    said = {"looping": "0", "InitialModule": {"startLifetime": "0.5", "startSpeed": "0.5", "startSize": "1"}, "ShapeModule": {"enabled": "1", "type": "5", "m_Scale": {"x": "4", "y": "4", "z": "0.1"}},
            "EmissionModule": {"enabled": "1", "m_Bursts": [{"time": "1", "countCurve": "80", "cycleCount": "1", "repeatInterval": "1"}]}}
    look = materials.Maker(lambda guid: None).particle({**reader.dotted(), "dot": False, "how": "solid", "colour": [0.0, 1.0, 0.0, 1.0]}, None, particles.over(reader.read(said, {}))[0])
    ob, _ = emitted(said, look=look)
    importing.mark(ob, p, SimpleNamespace(source="mine.glb", inside=()))
    same(bpy.ops.hoard.make_picture(), {"FINISHED"})
    same(session.state.drawing["run"].wait(200), 0, "it was drawn")
    same(picturing.finish(), True)
    image = bpy.data.images.load(str(root / "Local" / "_linked" / "abc" / "_thumbnail.png"))
    seen = np.array(image.pixels[:]).reshape(image.size[1], image.size[0], 4)[:, :, :3]
    green = seen[:, :, 1] - np.maximum(seen[:, :, 0], seen[:, :, 2]) > 0.3
    down, across = np.nonzero(green)
    assert green.mean() > 0.1 and np.ptp(down) > 0.6 * image.size[1] and np.ptp(across) > 0.6 * image.size[0], (green.mean(), np.ptp(down), np.ptp(across), image.size[:])


def particles_with_a_matcap():
    """One that's lit has its matcap by which way it faces, however many pictures its sheet has."""
    particles, materials, reader = (importlib.import_module(f"{NAME}.{n}") for n in ("particles", "materials", "shared.particles"))
    seen, make = [], materials.Maker.make
    materials.Maker.make = lambda self, look: seen.append((self, look)) or make(self, look)
    try:
        bring("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Shiny.mat")
    finally:
        materials.Maker.make = make
    [(maker, look)] = seen
    sheet = {"UVModule": {"enabled": "1", "tilesX": "2", "tilesY": "2", "frameOverTime": {"minMaxState": "0", "scalar": "0.5"}}}
    m = maker.particle({**reader.dotted(), "lit": True}, look, particles.over(reader.read({"EmissionModule": {"enabled": "1", "rateOverTime": "5"}, **sheet}, {}))[0])

    def by(picture):
        """What kind of node says where a picture is."""
        node = picture.inputs["Vector"].links[0].from_node
        return node.inputs["Vector"].links[0].from_node.type if node.type == "MAPPING" else node.type
    kinds = {n.image.name.split(".")[0]: by(n) for n in m.node_tree.nodes if n.type == "TEX_IMAGE"}
    same((kinds.pop("matcap"), set(kinds.values())), ("VECT_TRANSFORM", {"COMBXYZ"}))


def particles_from_before():
    """Those that an earlier Hoard for Blender made of geometry nodes are still listed, and played from here."""
    particles = importlib.import_module(f"{NAME}.particles")
    ob = bpy.data.objects.new("Pop", bpy.data.meshes.new("Pop"))
    bpy.context.scene.collection.objects.link(ob)
    tree = bpy.data.node_groups.new("Pop", "GeometryNodeTree")
    tree.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    tree[particles.START] = tree.interface.new_socket("Start", in_out="INPUT", socket_type="NodeSocketFloat").identifier
    how = ob.modifiers.new("Particles", "NODES")
    how.node_group, ob[particles.MARK] = tree, "once"
    bpy.context.scene.frame_set(49)
    same((particles.of(None), particles.outgrown(bpy.context.scene, ob), bpy.ops.hoard.play_particles(name="Pop")), ([ob], False, {"FINISHED"}))
    began = getattr(how.properties.inputs, tree[particles.START]).value if hasattr(how, "properties") else how[tree[particles.START]]
    near([began], [49 / 24])


def scene_put_together(product="Whole Avatar", path="Assets/Kitsu/Scenes/Showroom.unity", **how):
    """Import one of the sample's scenes: (what Hoard says of it, its objects by name)."""
    lib, product, item, held = importing.chosen(found(product, "SCENE", path))
    before = set(bpy.data.objects)
    work, answer = importing.bring_scene(bpy.context, lib, product, item, held, **how), None
    try:
        while True:
            answer = work.send(answer)(lambda part: None, lambda: None)
    except StopIteration as end:
        bpy.context.view_layer.update()
        return end.value if isinstance(end.value, str) else end.value[0], {o.name: o for o in bpy.data.objects if o not in before}


def at(ob):
    """Where something is, to a millimetre."""
    return [round(v, 3) + 0.0 for v in ob.matrix_world.translation]


def a_whole_unity_scene():
    """Every model and prefab in it, where the scene has it, in collections; what isn't a model is said, and not brought in."""
    said, made = scene_put_together()
    assert said.startswith("Imported Showroom.unity: 11 objects."), said
    assert "Not brought in: lights (2), cameras (1)." in said, said
    same([c.name for c in bpy.data.collections["Whole Avatar"].children], ["Showroom"])
    scene, kitsu, rocks = (bpy.data.collections[n] for n in ("Showroom", "Kitsu", "Rocks"))
    same([c.name for c in scene.children], ["Kitsu", "Rocks"], "a collection for each top object of more than one part, in Unity's order")
    same(sorted(o.name.split(".")[0] for o in scene.objects), ["Floor", "Hat"], "one of a single part goes in the scene's")
    same(sorted(o.name for o in rocks.objects), ["Rock 1", "Rock 2", "Rock 3"])
    same(sorted(o.name.split(".")[0] for o in kitsu.objects), ["Body", "Fish", "Hat", "Jacket", "Kitsu", "Scarf"])
    assert "Sun" not in made and "Main Camera" not in made and not bpy.data.lights and not bpy.data.cameras
    floor, hat = scene.objects["Floor"], next(o for o in scene.objects if o.name.startswith("Hat"))
    same(([round(v, 3) for v in floor.dimensions], at(hat)), ([10, 10, 0.1], [0, 0, 1.75]))
    same((at(made["Rock 1"]), at(made["Rock 3"])), ([1, -3, 0], [-1, -3, 0]), "where the scene has them, in Blender's way round")
    same((made["Rock 1"].data is made["Rock 2"].data is floor.data, made["Rock 3"].data is floor.data), (True, False),
         "one mesh for Unity's cube in red, another for it in skin")
    rig, worn = kitsu.objects["Kitsu"], next(o for o in kitsu.objects if o.name.startswith("Hat"))
    same({o.parent for o in kitsu.objects if o.type == "MESH"}, {rig}, "the avatar is put together as its prefab is")
    same((at(worn), worn.parent_bone), ([-2, 0, 1.75], "Head"), "two metres to the side, its hat on its head")
    same(sorted(o.name.split(".")[0] for o in kitsu.objects if o.hide_get()), ["Fish", "Scarf"])
    same([m.name for m in made["Rock 3"].data.materials], ["Skin"])
    same((len(bpy.data.meshes), len(bpy.data.armatures)), (4, 1), "nothing's left of what came with the models")
    same(importing.used_here()[0]["objects"], 11)


def drawn(ob, way) -> np.ndarray:
    """How an object looks by itself, 8 by 8, from the side a camera turned so sees: its colours as light, the lowest row first."""
    scene = bpy.context.scene
    camera = bpy.data.objects.get("Looking") or bpy.data.objects.new("Looking", bpy.data.cameras.new("Looking"))
    if camera.name not in scene.collection.objects:
        scene.collection.objects.link(camera)
    scene.camera, camera.data.type, camera.data.ortho_scale, camera.rotation_euler = camera, "ORTHO", 1.0, way
    camera.location = ob.matrix_world.translation + Euler(way).to_matrix() @ Vector((0, 0, 5))
    scene.render.engine, scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", "CPU", 1, False
    scene.render.resolution_x = scene.render.resolution_y = 8
    scene.render.image_settings.file_format, scene.render.image_settings.color_depth = "OPEN_EXR", "32"
    scene.render.filepath = os.path.join(tempfile.mkdtemp(), "drawn.exr")
    was = {o: o.hide_render for o in scene.objects}
    for o in was:
        o.hide_render = o not in (ob, camera)
    bpy.ops.render.render(write_still=True)
    for o, hidden in was.items():
        o.hide_render = hidden
    image = bpy.data.images.load(scene.render.filepath)
    out = np.array(image.pixels[:]).reshape(8, 8, 4)[:, :, :3]
    bpy.data.images.remove(image)
    return out


FRONT, ABOVE = (math.pi / 2, 0, math.pi), (0, 0, 0)   # (from Unity's front, where its quads face, and from over it)


def a_scenes_baked_lighting():
    """Each part is as bright as its lightmap has it, with no light here at all; and it can be turned down, or off."""
    lighting = importlib.import_module(f"{NAME}.lighting")
    assert not panel.HOARD_PT_lighting.poll(bpy.context), "nothing to turn off yet"
    said, made = scene_put_together(path="Assets/Kitsu/Scenes/Lit.unity")
    assert "Parts lit by its baked lighting: 7. It's in Hoard's tab, under Baked Lighting. Of those, lit evenly, as only Unity has the UV map for their lightmap: 1." in said, said
    same({n for n, o in made.items() if lighting.PIECE in o}, {"Wall", "Gate", "Post", "House", "Roof", "Shelf", "Barn"})
    base = np.array(next(n for n in made["Stone"].data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value[:3])
    red, green, blue = (base * c for c in ((2, 0, 0), (0, 1, 0), (0, 0, 0.5)))
    parts = {"Wall": (FRONT, (slice(1, 5), slice(1, 5)), red), "Gate": (FRONT, ..., blue), "Post": (FRONT, ..., green), "Stone": (FRONT, ..., (0, 0, 0)),
             "House": (ABOVE, (slice(0, 2), slice(0, 5)), red), "Roof": (ABOVE, ..., blue)}
    for name, (way, where, colour) in parts.items():
        near(np.abs(drawn(made[name], way)[where] - np.array(colour)).max(), 0, name)
    near(np.abs(drawn(made["House"], ABOVE)[6:]).max(), 0, "laid by the model's second UV map, not its first")
    [other] = [o for n, o in made.items() if n.startswith("Roof.")]
    same((lighting.PIECE in other, [m.name.split(".")[0] for m in other.data.materials]), (False, ["Brick"]), "a model's second copy is as the model has it, not as the first was made to look")
    # one with its model's own material, and one with Unity's plain one, which nothing here has
    for name, way in (("Barn", ABOVE), ("Shelf", FRONT)):
        [m] = made[name].data.materials
        own = np.array(next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value[:3])
        assert own.min() > 0.1 and m.name.startswith({"Barn": "Brick", "Shelf": "Default-Material"}[name]), (own, m.name)
        near(np.abs(drawn(made[name], way) - own * (0, 0, 0.5)).max(), 0, name)
    # one switch for all of it, and one strength
    assert panel.HOARD_PT_lighting.poll(bpy.context) and lighting.is_on()
    [group] = lighting.groups()
    group.nodes[lighting.STRENGTH].outputs[0].default_value = 0.5
    near(np.abs(drawn(made["Gate"], FRONT) - blue / 2).max(), 0, "half as strong")
    bpy.ops.hoard.switch_lighting(on=False)
    same((lighting.is_on(), round(float(np.abs(drawn(made["Gate"], FRONT)).max()), 4)), (False, 0.0))
    bpy.context.scene.world = world = bpy.data.worlds.new("White")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    near(drawn(made["Gate"], FRONT)[4, 4], drawn(made["Stone"], FRONT)[4, 4], "lit by what's here, as what never had any is")
    bpy.ops.hoard.switch_lighting(on=True)
    lit = drawn(made["Gate"], FRONT)[4, 4]
    assert lit.max() < 0.06 and drawn(made["Stone"], FRONT)[4, 4].max() > 0.9, f"{lit}: only its shine is from the light here"
    # a material for each lightmap and UV map it's laid by, two that aren't lit, and none that nothing uses
    same((len(bpy.data.materials), {m.users for m in bpy.data.materials}), (9, {1}))
    said, more = scene_put_together(path="Assets/Kitsu/Scenes/Baked.unity")
    assert "Parts lit by its baked lighting: 3." in said, said
    same((len(lighting.groups()), [n for n, o in more.items() if lighting.PIECE in o and not o.name.startswith(("Wall", "Shed", "House"))]), (1, []), "one switch for both scenes")
    # Unity's cube has all of a texture on each of its sides
    layer = made["Stone"].data.uv_layers[0].data
    same({frozenset(tuple(round(v, 3) for v in layer[k].uv) for k in p.loop_indices) for p in made["Stone"].data.polygons}, {frozenset({(0, 0), (0, 1), (1, 0), (1, 1)})})
    # and from a project, as from a package
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
    session.load()
    ask = bpy.context.window_manager.hoard
    try:
        ask.where = "PROJECTS"
        said, made = scene_put_together("My Avatar", "Assets/Kitsu/Scenes/Lit.unity")
        assert "Parts lit by its baked lighting: 7." in said, said
        near(np.abs(drawn(made["Gate"], FRONT) - blue).max(), 0)
    finally:
        ask.where = "PRODUCTS"


def two_parts_of_one_mesh_each_have_their_own_light():
    said, made = scene_put_together(path="Assets/Kitsu/Scenes/Posts.unity")
    assert "Parts lit by its baked lighting: 2." in said, said
    left, right = (drawn(made[n], ABOVE)[:2, :5].reshape(-1, 3).mean(axis=0) for n in ("Left post", "Right post"))
    assert left[0] > 1 and left[2] < 1e-3 and right[2] > 0.001 and right[0] < 1e-3, (left, right)
    assert made["Left post"].data != made["Right post"].data
    same([m.name for m in bpy.data.meshes if not m.users], [])


def lighting_in_another_package():
    """A scene's baked lighting that's in a package of its own, of the same product."""
    said, made = scene_put_together(path="Assets/Kitsu/Scenes/Apart.unity")
    assert "Parts lit by its baked lighting: 1." in said and "couldn't find or read" not in said, said
    assert drawn(made["Wall"], FRONT)[2, 2, 0] > 0.5


def a_lit_part_goes_to_unity_as_it_was():
    """Without Hoard's light, which Unity would take for a glow, and with its picture, which it would miss; and here it stays lit."""
    lighting = importlib.import_module(f"{NAME}.lighting")
    said, made = scene_put_together(path="Assets/Kitsu/Scenes/Lit.unity")
    gate = made["Gate"]
    [m] = gate.data.materials
    picture = bpy.data.images.load(str(Path(session.__file__).with_name("logo.png")))
    importing._pack([picture])
    nodes, links = m.node_tree.nodes, m.node_tree.links
    texture, shader = nodes.new("ShaderNodeTexImage"), next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    texture.image, group = picture, next(n for n in nodes if n.type == "GROUP" and n.node_tree.name == lighting.GROUP)
    links.new(texture.outputs["Color"], group.inputs["Base Color"])
    how = lambda: [(s.name, s.default_value if s.type == "VALUE" else tuple(s.default_value), [k.from_node.type for k in s.links]) for s in shader.inputs if s.type in ("VALUE", "RGBA")]   # noqa: E731
    before = how()
    same(tuple(shader.inputs["Emission Color"].default_value)[:3], (0, 0, 0), "nor does a program that can't follow the nodes take it for one")
    with lighting.unlit([gate]):
        same([k.from_node for k in shader.inputs["Base Color"].links], [texture])
        same((len(shader.inputs["Emission Color"].links), shader.inputs["Emission Strength"].default_value), (0, 0.0))
    same(how(), before)
    # what you've changed since on the shader itself goes as you have it
    links.remove(shader.inputs["Base Color"].links[0])
    shader.inputs["Base Color"].default_value, shader.inputs["Metallic"].default_value = (0, 1, 0, 1), 1.0
    with lighting.unlit([gate]):
        same((len(shader.inputs["Base Color"].links), tuple(shader.inputs["Base Color"].default_value), shader.inputs["Metallic"].default_value), (0, (0, 1, 0, 1), 1.0))
    links.new(group.outputs["Base Color"], shader.inputs["Base Color"])
    before = how()
    bpy.ops.object.select_all(action="DESELECT")
    gate.select_set(True)
    project = next(p for p in sending.projects() if p.name == "My Avatar")
    file = sending.send(bpy.context, project, "Assets/From Blender", "Gate", True, False)
    try:
        assert picture.packed_file.data in file.read_bytes(), "with its picture"
        same(how(), before)
        bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
        op, given = importing.importers("a.fbx")[-1]
        op(filepath=str(file), **given)
        shader = next(n for n in bpy.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        dark = shader.inputs["Emission Strength"].default_value * max(shader.inputs["Emission Color"].default_value[:3])
        same((shader.inputs["Base Color"].links[0].from_node.type, dark), ("TEX_IMAGE", 0.0))
    finally:
        file.unlink()
        file.parent.rmdir()


def baked_lighting_left_out():
    """Unticked, or with materials unticked, a scene's as it was; and one whose lighting isn't there says so."""
    lighting = importlib.import_module(f"{NAME}.lighting")
    for how in (dict(baked=False), dict(unity_looks=False)):
        said, made = scene_put_together(path="Assets/Kitsu/Scenes/Lit.unity", how=preparing.Settings(**how))
        same((any(lighting.PIECE in o for o in made.values()), "lighting" in said, lighting.groups()), (False, False, []), str(how))
    said, made = scene_put_together(path="Assets/Kitsu/Scenes/Lost.unity")
    assert "Hoard couldn't find or read its baked lighting." in said and len(made) == 4, said


def a_scene_from_a_unity_project():
    """The same as from a package, and nothing in the project touched."""
    folder = Path(os.environ["HOARD_DATA_DIR"]).parent / "Unity" / "My Avatar"
    all_of_it = lambda: {p.as_posix(): (p.stat().st_mtime_ns, p.stat().st_size) for p in folder.rglob("*")}   # noqa: E731
    before = all_of_it()
    _, there = scene_put_together()
    places = {n: (at(o), o.hide_get()) for n, o in there.items()}
    bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=False)
    session.load()
    ask = bpy.context.window_manager.hoard
    try:
        ask.where = "PROJECTS"
        _, here = scene_put_together("My Avatar")
        same({n: (at(o), o.hide_get()) for n, o in here.items()}, places)
        same(all_of_it(), before, "nothing in it was touched")
    finally:
        ask.where = "PRODUCTS"


def a_scene_thats_stopped_leaves_nothing():
    choose("Whole Avatar", "SCENE")
    before = {k: {t.as_pointer() for t in getattr(bpy.data, k)} for k in importing.ALL_KINDS}
    lib, product, item, held = importing.chosen(found("Whole Avatar", "SCENE", "Assets/Kitsu/Scenes/Showroom.unity"))
    work, answer, asked = importing.bring_scene(bpy.context, lib, product, item, held), None, 0
    try:
        while True:
            todo = work.send(answer)
            asked += 1
            if asked == 3:   # (a model is in, and the next is to come)
                assert len(bpy.data.objects) > 1
                work.throw(contents.Stopped())
            answer = todo(lambda part: None, lambda: None)
    except contents.Stopped:
        pass
    same({k: {t.as_pointer() for t in getattr(bpy.data, k)} for k in importing.ALL_KINDS}, before)
    same(len(bring("Whole Avatar", "SCENE", "Assets/Kitsu/Scenes/Showroom.unity")), 11, "and then the button brings it all in")


def a_crowded_scene():
    """More parts in one top object than are put together at once, in its one collection; the same avatar twice, each on a skeleton of its own."""
    said, made = scene_put_together(path="Assets/Kitsu/Scenes/Crowd.unity")
    assert said.startswith("Imported Crowd.unity: 57 objects."), said
    scene = bpy.data.collections["Crowd"]
    same([c.name for c in scene.children], ["Field", "Kitsu", "Kitsu.001"])
    same(sorted(o.name for o in bpy.data.collections["Field"].objects), sorted(f"Stone {k}" for k in range(45)))
    same(len({o.data for o in bpy.data.collections["Field"].objects}), 1, "one mesh for them all")
    rigs = [next(o for o in c.objects if o.type == "ARMATURE") for c in scene.children[1:]]
    same((len(bpy.data.armatures), rigs[0] is rigs[1], rigs[0].data is rigs[1].data), (2, False, False))
    for c, rig, x in zip(scene.children[1:], rigs, (2, -2)):
        same({o.parent for o in c.objects if o.type == "MESH"}, {rig}, c.name)
        hat = next(o for o in c.objects if o.name.startswith("Hat"))
        same(at(hat), [x, 0, 1.75], f"{c.name}'s hat on its own head")
    # and each is the skeleton as the model has it, whatever was done with the other's
    same(*([(b.name, b.parent.name if b.parent else "", [round(v, 4) for v in (*b.head_local, *b.tail_local)]) for b in rig.data.bones] for rig in rigs))
    same(*([(p.name, [round(v, 4) for row in p.matrix for v in row]) for p in rig.pose.bones] for rig in rigs))
    same([o.name for o in bpy.data.objects if not o.users_collection], [], "nothing of the original is left")
    same(at(made["Stone 10"]), [-1, -1, 0])


def a_scene_short_of_memory_stops_and_leaves_nothing():
    choose("Whole Avatar", "SCENE")
    before = {k: {t.as_pointer() for t in getattr(bpy.data, k)} for k in importing.ALL_KINDS}
    was = importing.memory.available
    importing.memory.available = lambda: importing.memory.FLOOR - 1
    try:
        said = refused(bpy.ops.hoard.import_scene, at=found("Whole Avatar", "SCENE", "Assets/Kitsu/Scenes/Crowd.unity"))
    finally:
        importing.memory.available = was
    assert "running out of memory" in said and "took it back" in said, said
    same({k: {t.as_pointer() for t in getattr(bpy.data, k)} for k in importing.ALL_KINDS}, before)


def a_unity_material():
    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.active_object
    bring("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Skin.mat")
    m = ob.data.materials[0]
    same(m.name, "Skin")
    image, way = picture_on(m)
    same((look_of(image), "MIX" in way, bool(image.packed_file)), ([0.9, 0.7, 0.6], True, True), "its picture, times its colour, kept in the file")
    ob.select_set(False)
    bring("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Red.mat")
    same((ob.data.materials[0], bpy.data.materials["Red"].use_fake_user), (m, True), "nothing selected: it's kept for you")
    same([round(v, 2) for v in bpy.data.materials["Red"].diffuse_color[:3]], [1.0, 0.21, 0.05], "as light, that Unity keeps as a screen shows it")
    # one whose shader Hoard doesn't know, made of layers: each that's on, over the colour behind them, instead of blank
    bring("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Layers.mat")
    m = bpy.data.materials["Layers"]
    drawn = {n.image.name.split(".")[0]: n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"}
    same((sorted(drawn), [round(v, 2) for v in m.diffuse_color]), (["mask", "skin"], [0, 0, 1, 1]))
    same([[link.to_node.type for link in drawn[name].outputs["Alpha"].links] for name in ("skin", "mask")], [["MIX"], []], "one that's see-through where it's dark, by its settings in Unity")
    assert any(link.to_node.type == "RGBTOBW" for link in drawn["mask"].outputs["Color"].links)


def switched_off_and_on():
    addon_utils.disable(NAME)
    assert not hasattr(bpy.types.WindowManager, "hoard"), "nothing is left behind"
    addon_utils.enable(NAME)
    assert hasattr(bpy.types.WindowManager, "hoard")


def settings_before_an_import():
    """Kept in the add-on's preferences, one for each of Settings, and shown before an import that has them: once, and the other way with Shift."""
    how = preparing.held()
    same(preparing.now(), preparing.Settings(), "as they begin")
    same(sorted(f.name for f in dataclasses.fields(preparing.Settings)), sorted(k for k in how.bl_rna.properties.keys() if k not in ("rna_type", "name")),
         "one preference for each")
    for name in ("hoard.import_model", "hoard.import_models", "hoard.import_prefab", "hoard.import_scene", "hoard.import_material"):
        same(preparing.wanted(SimpleNamespace(bl_idname=name, asked=False), SimpleNamespace(shift=False)), True, name)
        same(preparing.wanted(SimpleNamespace(bl_idname=name, asked=False), SimpleNamespace(shift=True)), False, "Shift-click goes straight on")
        same(preparing.wanted(SimpleNamespace(bl_idname=name, asked=True), None), False, "once they've been shown")
    same(preparing.wanted(SimpleNamespace(bl_idname="hoard.import_blend", asked=False), None), False, "a .blend file asks what's in it instead")
    session.preferences().ask_first = False
    try:
        same(preparing.wanted(SimpleNamespace(bl_idname="hoard.import_prefab", asked=False), None), False, "not asked")
        same(preparing.wanted(SimpleNamespace(bl_idname="hoard.import_prefab", asked=False), SimpleNamespace(shift=True)), True, "Shift-click asks once")
    finally:
        session.preferences().ask_first = True
    how.textures = False
    try:
        same(preparing.now().textures, False, "as you chose them")
        at = found("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")
        same(bpy.ops.hoard.import_settings(then="hoard.import_model", at=at), {"FINISHED"})
        ob = next(o for o in bpy.data.objects if o.type == "MESH")
        same(picture_on(ob.data.materials[0]), (None, []), "Import there brings it in with them")
    finally:
        how.textures = True
    same(bpy.ops.hoard.import_settings(then="hoard.import_blend"), {"CANCELLED"}, "only an import that has them")


def a_model_bigger_and_at_the_cursor():
    """Twice the size, from the middle of the scene, then where the 3D cursor is: what's in something else goes with it."""
    was = {o.name: o.matrix_world.copy() for o in bring("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")}
    how = preparing.held()
    bpy.context.scene.cursor.location = (1, 2, 3)
    how.scale, how.at_cursor = 2.0, True
    try:
        made = {o.name.rpartition(".")[0]: o for o in bring("Rusk Avatar", "MODEL", "Assets/Kitsu/Rusk/FBX/Rusk.fbx")}
    finally:
        how.scale, how.at_cursor = 1.0, False
    bpy.context.view_layer.update()
    same(sorted(made), sorted(was))
    move = Matrix.Translation((1, 2, 3)) @ Matrix.Scale(2.0, 4)
    for name, ob in made.items():
        same([round(v, 3) for row in ob.matrix_world for v in row], [round(v, 3) for row in move @ was[name] for v in row], name)


def a_prefab_as_you_choose():
    """Without Unity's materials, what Unity hides, or toggles: the model's own materials, everything shown, and nothing in Toggles."""
    how = preparing.held()
    how.unity_looks = how.hide = how.toggles = False
    try:
        made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/Mine again.prefab")}
        same(made["Scarf"].hide_get(), False, "though its animator turns it off")
        assert "Red" not in [m.name for m in made["Body"].data.materials], "the model's own, not the prefab's"
        made = {o.name: o for o in bring("Whole Avatar", "PREFAB", "Assets/Kitsu/All unpacked.prefab")}
        same(switching.HELD in made["Unpacked"], False, "no toggles")
        same((made["Cape"].hide_get(), made["Cape"].hide_render), (False, False))
    finally:
        how.unity_looks = how.hide = how.toggles = True


def a_material_without_its_matcaps():
    """Its colour, without the matcap laid over it."""
    bpy.ops.mesh.primitive_uv_sphere_add()
    ball = bpy.context.active_object
    preparing.held().matcaps = False
    try:
        bring("Whole Avatar", "MATERIAL", "Assets/Kitsu/Materials/Shiny.mat")
    finally:
        preparing.held().matcaps = True
    tree = ball.data.materials[0].node_tree
    same([n.label for n in tree.nodes if n.type == "FRAME" and n.label.startswith("Matcap")], [], "no matcap")
    same([n.image.name for n in tree.nodes if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("matcap")], [])


def a_scene_bigger_and_at_the_cursor():
    """The whole scene moves together, and what Unity hides is shown."""
    bpy.context.scene.cursor.location = (1, 2, 3)
    said, made = scene_put_together(how=preparing.Settings(scale=2.0, at_cursor=True, hide=False))
    assert said.startswith("Imported Showroom.unity: 11 objects."), said
    scene = bpy.data.collections["Showroom"]
    floor, hat = scene.objects["Floor"], next(o for o in scene.objects if o.name.startswith("Hat"))
    same(([round(v, 3) for v in floor.dimensions], at(hat), at(made["Rock 1"])), ([20, 20, 0.2], [1, 2, 6.5], [3, -4, 3]))
    kitsu = bpy.data.collections["Kitsu"]
    worn = next(o for o in kitsu.objects if o.name.startswith("Hat"))
    same(at(worn), [-3, 2, 6.5], "a hat on its avatar's head goes with it")
    same([o.name.split(".")[0] for o in kitsu.objects if o.name.startswith("Scarf") and o.hide_get()], [], "shown, though Unity has it off")


for t in [the_library, choosing_a_product, a_unity_avatar_with_its_textures, saved_and_opened_again, twice_goes_in_the_same_collection,
          several_models_at_once, ticks_go_with_their_product, one_that_wont_open_doesnt_stop_the_rest,
          one_that_wont_come_out_doesnt_stop_the_rest, the_next_goes_in_the_products_own, esc_between_two, without_textures, a_zip_with_its_textures_beside_it, a_package_in_a_zip, every_kind_of_model, a_blend_file, a_blend_file_asks,
          pictures, from_edit_mode, what_wont_open, a_catalog_something_else_changed, the_credits, a_search_while_it_reloads,
          a_folder_chosen_from_an_open_file, a_newer_download, its_icons_and_words, its_own_words_and_not_blenders, a_name_keeps_its_room, big_pictures, every_press_makes_them_bigger, the_files_in_a_product_are_pictures_too, an_image_drawn_big_is_sharp, pictures_are_read_a_few_at_a_time,
          each_file_has_a_picture, one_damaged_image_doesnt_stop_the_others, whats_in_a_prefab, from_a_unity_project, a_model_of_yours_goes_to_a_unity_project, only_in_the_projects_own_assets, kept_in_the_asset_browser, a_picture_of_something_of_your_own, a_pictures_edge_is_mended, animated_pictures, an_avatar_as_unity_has_it, a_menu_that_moves_bones_and_parts, a_menu_that_changes_materials, what_a_menu_sets_is_one_thing, parts_a_menu_brings_out, a_mask_you_remove_stays_away,
          a_menu_leaves_whats_yours, every_kind_of_toggle, an_avatars_menus_open_and_close, the_tab_is_in_sections, what_the_pose_panels_say, a_toggled_material_goes_to_unity_by_its_name, a_props_own_menu, a_menu_too_big_to_keep, a_back_of_one_bone, a_held_bone_goes_as_far_as_what_holds_it, an_outfit_goes_on_the_avatar_thats_here, an_outfit_with_no_avatar_to_go_on,
          only_with_a_tool_of_yours_to_refit_clothes, an_outfit_refitted_with_vulpes_tailoring,
          into_a_collection_thats_hidden, an_avatar_whose_model_was_unpacked, an_outfit_thats_unusual_in_every_way, how_big_an_outfits_bones_become, an_avatars_toggles, toggles_of_what_an_avatar_is_given, one_model_used_twice, a_hard_part_on_an_outfits_own_bone, a_model_with_one_top_node,
          a_models_own_materials, two_groups_of_one_bone, a_bone_scaled_to_nothing, the_list_after_a_new_file, how_far_an_import_has_got, a_mascot_is_built_and_comes_to_life, a_prefab_thats_stopped_leaves_nothing, prefabs_with_something_missing, a_unity_material,
          a_prefabs_particle_systems, an_avatars_particles, particles_that_hardly_come, particles_go_as_unity_says, particles_that_grow_one_way, particles_joined_by_a_ribbon, particles_are_as_old_as_they_look, particles_looks_and_settings, a_camera_or_you_they_face, particles_that_play_again, particles_whichever_frame_youre_on, particles_are_right_at_any_frame, trails_go_where_their_particles_went, what_plays_once_plays_when_switched_on, a_particle_whose_picture_isnt_here, saved_particles_still_face_you, many_particles_in_a_long_scene, only_some_particles_leave_a_trail, particles_arent_what_a_material_goes_on, a_picture_of_particles, particles_with_a_matcap, particles_from_before, a_whole_unity_scene, a_scenes_baked_lighting, two_parts_of_one_mesh_each_have_their_own_light, lighting_in_another_package, a_lit_part_goes_to_unity_as_it_was, baked_lighting_left_out, a_scene_from_a_unity_project, a_scene_thats_stopped_leaves_nothing, a_crowded_scene,
          a_scene_short_of_memory_stops_and_leaves_nothing,
          shape_keys_blender_never_writes, shape_keys_an_outfits_prefab_sets, shape_keys_set_past_what_unity_shows, bones_in_collections, bones_that_are_added, constraints_bones_arent_sent_to_unity, controls_to_pose_an_avatar, controls_of_one_thats_renamed_shared_or_at_rest, controls_of_one_thats_hidden, controls_that_are_keyframed, every_control_keyframed_by_blenders_own_keying_set, an_outfit_on_an_avatar_with_controls, controls_for_the_body, a_back_that_bends, controls_for_the_body_that_are_keyframed, controls_for_a_tail, a_tail_that_curls, controls_for_a_tail_that_are_keyframed, whose_tail_it_is, controls_from_before_there_were_any_for_the_body, controls_for_hair_from_0_19, an_avatars_other_bones_are_put_away, eyes_look_at_a_ball, whose_eyes_they_are, a_pose_pasted_flipped, eyes_pasted_flipped, the_hips_turn_round_the_middle, controls_for_the_hips_and_the_head, hands_necks_and_chests_take_a_share, a_circle_on_the_floor, controls_for_blenders_auto_ik, controls_that_are_off, controls_from_0_15, a_head_from_0_15_with_its_body_off, controls_from_0_14, controls_you_deleted_some_of, controls_for_the_fingers, hand_poses, controls_for_the_feet, a_foot_whose_toes_are_animated, shoulders_go_with_their_hands, controls_from_0_16, fingers_feet_and_shoulders_you_deleted_some_of, hands_go_with_what_you_choose, controls_from_0_18, controls_from_0_17, the_chests_ring_turns, controls_are_sorted, whose_fingers_they_are, whose_body_it_is, controls_of_a_body_with_joints_in_one_place, controls_of_a_head_without_a_neck, whose_limbs_they_are, ticks_in_other_folders_and_searches, a_drop_thats_refused, armatures_that_arent_merged, a_bone_a_prefab_puts_a_mesh_on_instead,
          an_avatars_constraints, an_outfits_constraints_on_the_avatar_thats_here, a_matcap, decals, a_decal_cuts_what_shows, pictures_there_is_no_room_for, a_material_onto_a_part, what_dragging_a_material_lights_up, a_card_goes_with_the_pointer,
          a_drag_begins_once_blender_is_done_with_the_press, a_material_can_be_dragged_by_its_picture, a_product_in_its_folders, drawings_of_whats_in_a_unity_project, switched_off_and_on,
          settings_before_an_import, a_model_bigger_and_at_the_cursor, a_prefab_as_you_choose, a_material_without_its_matcaps, a_scene_bigger_and_at_the_cursor]:
    if os.environ.get("HOARD_TRY", t.__name__) == t.__name__:   # (one by its name, while you're working on it)
        test(t)
print(f"BLENDER {bpy.app.version_string}: {len(failed)} failed {failed}")
sys.stdout.flush()
os._exit(1 if failed else 0)   # (some Blenders fall over as they close with no window: what was checked is what counts)
