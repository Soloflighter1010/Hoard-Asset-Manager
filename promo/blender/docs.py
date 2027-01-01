"""Run in Blender's window (scripts/docs_pictures_blender.py): goes through Hoard for Blender as you'd use it, with Hoard's
mascot as an avatar, and photographs what the docs show.

    blender --python promo/blender/docs.py -- OUT_FOLDER en,ja,ko,pt-BR [toggles,pose]

Each picture is photographed plain (<name>-<language>-0.png), and again for each thing that's marked, with that alone turned
red (-1, -2...): that's how the script finds where things are. said.json has what's marked in each, and what each is of."""
import importlib
import inspect
import json
import math
import os
import subprocess
import sys
import traceback
from pathlib import Path

import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Euler, Matrix, Vector

OUT, LANGS, ONLY = (sys.argv[sys.argv.index("--") + 1:] + ["", ""])[:3]
OUT, LANGS, ONLY = Path(OUT), LANGS.split(","), set(filter(None, ONLY.split(",")))
NAME = next(a.module for a in bpy.context.preferences.addons if a.module.endswith("hoard_for_blender"))
session, panel, preparing, posing, particles, importing, progressing, keeping = (
    importlib.import_module(f"{NAME}.{m}") for m in ("session", "panel", "preparing", "posing", "particles", "importing", "progressing", "keeping"))
LANGUAGES = {"en": "en_US", "ja": "ja_JP", "ko": "ko_KR", "pt-BR": "pt_BR"}
PRODUCT, AVATAR, ROOM, TAIL, PROJECT = "Hoard mascot", "Hoard Mascot", "Cosy Room", "Fluffy Tail", "My Avatar"
TABS = [c for c in panel.classes if issubclass(c, bpy.types.Panel)]
LATER, THROWN = 130, 22   # frames: when the confetti is gone, and while it's in the air
HIGH = 1290   # of a picture of the whole 3D View, whose lower part has nothing in it
SCALE = 1.9   # of Blender's buttons and words, so that they're as big in the docs as they are on a screen
said: dict = {}


# ----------------------------------------------------------------------------- finding what's marked

class Layout:
    """Blender's layout, that draws what's marked in red, or pale, and is otherwise the same."""
    MAKES = {"row", "column", "column_flow", "grid_flow", "box", "split", "menu_pie"}
    NAMED_BY = {"prop": 1, "prop_enum": 1, "operator": 0, "template_list": 1, "prop_search": 1}   # which argument says what a button is
    red = None          # what's to stand out: (a kind of button, its name, which of them: all, one's text, or a number), several of those, or a panel's class for all of it
    counted: dict = {}

    def __init__(self, real, of):
        object.__setattr__(self, "real", real)
        object.__setattr__(self, "of", of)

    def __setattr__(self, name, value):
        setattr(self.real, name, value)

    def __getattr__(self, name):
        got = getattr(self.real, name)
        if not callable(got):
            return got

        def call(*args, **more):
            """The layout's own, with what it makes watched too, or in red."""
            if name in self.MAKES:
                return Layout(got(*args, **more), self.of)
            if not self.wanted(name, args, more):
                return got(*args, **more)
            if name.startswith("prop"):   # (red doesn't show on all of these, and pale does)
                pale = self.real.row(align=True)
                pale.enabled = False
                return getattr(pale, name)(*args, **more)
            self.real.alert = True
            try:
                return got(*args, **more)
            finally:
                self.real.alert = False
        return call

    def wanted(self, kind: str, args: tuple, more: dict) -> bool:
        """Is this what's to be red now?"""
        if isinstance(Layout.red, type):
            return Layout.red is self.of
        return any([self.matches(want, kind, args, more) for want in ([Layout.red] if isinstance(Layout.red, tuple) else Layout.red or [])])

    def matches(self, want: tuple, kind: str, args: tuple, more: dict) -> bool:
        """Is it this one?"""
        at = self.NAMED_BY.get(kind)
        if at is None or len(args) <= at or (kind, args[at]) != want[:2]:
            return False
        if len(want) < 3:
            return True
        if isinstance(want[2], str):
            return want[2] in (more.get("text"), *args[at + 1:])
        n = Layout.counted[want] = Layout.counted.get(want, -1) + 1
        return n == want[2]


class Drawn:
    """A panel or a dialog being drawn, whose layout is a Layout."""
    def __init__(self, real, of):
        self.real, self.layout = real, Layout(real.layout, of)

    def __getattr__(self, name):
        own = inspect.getattr_static(type(self.real), name, None)
        return own.__get__(self) if inspect.isfunction(own) else getattr(self.real, name)   # (what one of its functions keeps, the others see)


def watched(cls) -> None:
    """Have a panel or a dialog draw with a Layout."""
    own = cls.draw

    def draw(self, context):   # (with a third argument, even one it needn't be given, Blender crashes)
        """As it draws itself."""
        Layout.counted.clear()
        own(Drawn(self, cls), context)
    cls.draw = draw


HIDDEN: set = set()


def can_hide(cls) -> None:
    """Have a panel stay away while it's in HIDDEN, as one that you've closed is only a line."""
    own = cls.poll.__func__
    cls.poll = classmethod(lambda c, context: c.__name__.removeprefix("HOARD_PT_") not in HIDDEN and own(c, context))


# ----------------------------------------------------------------------------- the window

def view():
    """The 3D View: its area, space and main region."""
    area = next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == "VIEW_3D")
    return area, area.spaces.active, next(r for r in area.regions if r.type == "WINDOW")


def there(region_=None):
    """As if the pointer were in the 3D View, or in another region of it."""
    area, _, region = view()
    return bpy.context.temp_override(window=bpy.context.window_manager.windows[0], area=area, region=region_ or region)


def side():
    """The sidebar."""
    return next(r for r in view()[0].regions if r.type == "UI")


def box_of(region) -> tuple:
    """Where a region is in the window, counted from the top."""
    high = bpy.context.window_manager.windows[0].height
    return region.x, high - region.y - region.height, region.x + region.width, high - region.y


def redraw() -> None:
    """Draw all of it again."""
    for area in bpy.context.window_manager.windows[0].screen.areas:
        for region in area.regions:
            if region.type != "WINDOW":
                region.tag_redraw()


def shoot(to: Path) -> bytes:
    """A photograph of the whole screen (Blender's own screenshot is black here)."""
    subprocess.run(["import", "-window", "root", "-define", "png:compression-level=1", "-define", "png:exclude-chunks=date,time", str(to)], check=True)
    return to.read_bytes()


def on_screen(places: list, room: float) -> tuple:
    """Where these places in the scene are in the window: the box round them."""
    _, space, region = view()
    left, top, _, _ = box_of(region)
    seen = [location_3d_to_region_2d(region, space.region_3d, p) for p in places]
    xs, ys = [left + p.x for p in seen], [top + region.height - p.y for p in seen]
    return min(xs) - room, min(ys) - room, max(xs) + room, max(ys) + room


def settled(name: str):
    """Until two photographs in a row are the same: Blender draws a scene better and better for a while, and nothing of what it has no shaders for yet."""
    was, same = None, 0
    for _ in range(120):
        yield 2
        if bpy.app.is_job_running("SHADER_COMPILATION"):
            continue
        now = shoot(OUT / f"{name}-wait.png")
        same = same + 1 if now == was else 0
        if same == 2:
            return
        was = now


def snap(name: str, marks: list, shows=None, dialog=None, frame: int = LATER, down: int = 0, high: int = 0):
    """Photograph this, in each language. marks: what has a number, in their order: a button (Layout.red's), or places in the scene (a dict: at, room).
    shows: what the picture is of: a panel's class, or nothing for the whole 3D View. dialog: opens the one it's of, again for each photograph. frame: when in
    the scene. down: how far to scroll the tab. high: how much of the 3D View it shows, from its top, when that isn't HIGH."""
    if ONLY and name not in ONLY:
        return
    if bpy.context.scene.frame_current != frame:
        bpy.context.scene.frame_set(frame)
    redraw()
    yield .6
    yield from settled(name)
    if down:   # (once all of it's drawn: it scrolls no further than what's there)
        with there(region_=side()):
            bpy.ops.view2d.pan(deltax=0, deltay=-down)
        yield from settled(name)

    def photograph(n):
        """One, with Layout.red as it is."""
        redraw()
        if dialog:
            dialog()
        yield .5
        shoot(OUT / f"{name}-{lang}-{n}.png")
        if dialog:
            yield from closed()
    for lang in LANGS:
        bpy.context.preferences.view.language = LANGUAGES[lang]
        redraw()
        yield .6
        yield from photograph(0)
        notes = []
        for n, mark in enumerate(marks, 1):
            if isinstance(mark, dict):
                notes.append({"of": name, "box": on_screen([Vector(p) for p in mark["at"]], mark["room"])})
                continue
            Layout.red = mark
            yield from photograph(n)
            notes.append({"of": str(mark)})
        within = None
        if shows or dialog:   # (one more, to find where that is)
            within, Layout.red = len(marks) + 1, shows
            if dialog:
                redraw()
                yield .5
                shoot(OUT / f"{name}-{lang}-{within}.png")
            else:
                yield from photograph(within)
        Layout.red = None
        whole, tab = box_of(view()[2]), box_of(side())
        said[f"{name}-{lang}"] = {"marks": notes, "within": within, "tab": tab, "shows": [whole[0], whole[1], tab[2], whole[1] + (high or HIGH)], "dialog": bool(dialog)}
    if down:
        with there(region_=side()):
            bpy.ops.view2d.pan(deltax=0, deltay=down)


def another(name: str, kind: str, ready=None, tall: float = 1):
    """Photograph another of Blender's editors, in each language, in the 3D View's place for a moment. ready(its space): makes it show what it's to.
    tall: how much of it is shown, from its top."""
    if ONLY and name not in ONLY:
        return
    area, _, _ = view()
    area.ui_type = kind
    yield 1.5
    if ready:
        ready(area.spaces.active)
    yield 1.5
    for lang in LANGS:
        bpy.context.preferences.view.language = LANGUAGES[lang]
        for region in area.regions:
            region.tag_redraw()
        yield 1.5
        shoot(OUT / f"{name}-{lang}-0.png")
        high = bpy.context.window_manager.windows[0].height
        said[f"{name}-{lang}"] = {"marks": [], "within": None, "tab": [0, 0, 1, 1], "dialog": False, "shows": [area.x, high - area.y - area.height, area.x + area.width, high - area.y - area.height * (1 - tall)]}
    area.ui_type = "VIEW_3D"
    yield 2


# ----------------------------------------------------------------------------- what's done

def until(done, most: int = 120):
    """Wait until something's so."""
    for _ in range(most * 5):
        if done():
            return
        yield .2
    raise TimeoutError(done.__code__.co_consts)


def closed():
    """Close the dialog that's open."""
    window = bpy.context.window_manager.windows[0]
    window.event_simulate("ESC", "PRESS", x=10, y=10)
    window.event_simulate("ESC", "RELEASE", x=10, y=10)
    yield .5


def begin():
    """An empty scene in the 3D View alone, its sidebar open at Hoard's tab. (A little at a time: Blender crashes when more is changed at once.)"""
    prefs = bpy.context.preferences
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    yield 1
    prefs.view.ui_scale = SCALE
    yield 1
    prefs.view.use_translate_interface = prefs.view.use_translate_tooltips = True
    session.preferences().pictures = False
    yield 1
    with there():
        bpy.ops.screen.screen_full_area()
    yield 1.5
    _, space, _ = view()
    for what, shown in (("show_region_ui", True), ("show_region_toolbar", False), ("show_region_tool_header", False), ("show_gizmo_navigate", False)):
        setattr(space, what, shown)
        yield 1
    space.overlay.show_cursor = space.overlay.show_text = space.overlay.show_stats = False
    space.overlay.show_relationship_lines = space.overlay.show_object_origins = False
    yield 1
    session.load()
    yield from until(lambda: session.state.lib is not None)
    yield 1
    side().active_panel_category = "Hoard"
    yield 1


def choose(name: str):
    """Choose a product, or a project, and wait until what's in it has been read."""
    ask, s = bpy.context.window_manager.hoard, session.state
    ask.row = next(n for n, p in enumerate(s.shown) if p.name == name)
    s.first = ask.row
    yield from until(lambda: s.contents is not None)
    yield .5


def file(kind: str, name: str):
    """Choose a file in it."""
    ask, s = bpy.context.window_manager.hoard, session.state
    ask.kind = kind
    yield .3
    ask.file = next(n for n, f in enumerate(s.files) if f.name == name)
    yield .3


def bring_in(kind: str, name: str):
    """Import a file, as its button does."""
    yield from file(kind, name)
    ask = bpy.context.window_manager.hoard
    with there():
        getattr(bpy.ops.hoard, {"AVATAR": "import_prefab", "PREFAB": "import_prefab", "SCENE": "import_scene"}[kind])("INVOKE_DEFAULT", at=ask.file, asked=True)
    yield .6
    yield from until(lambda: not session.state.importing and len(bpy.data.objects) > 1)
    yield 1


def look_at(where: tuple, how_far: float, turn: tuple = (1.42, 0, .42)) -> None:
    """Seen with its materials, from there."""
    _, space, _ = view()
    space.shading.type = "MATERIAL"
    space.shading.use_scene_lights = space.shading.use_scene_world = False
    space.shading.studiolight_background_alpha = 0
    scene = bpy.context.scene
    scene.view_settings.view_transform = "Standard"   # (Hoard's gold as it is; the usual one pales it)
    scene.eevee.taa_samples = 16
    r3d = space.region_3d
    r3d.view_perspective, r3d.view_rotation = "PERSP", Euler(turn).to_quaternion()
    r3d.view_location, r3d.view_distance = where, how_far


def only(ob=None) -> None:
    """Select this alone."""
    for other in bpy.context.view_layer.objects:
        other.select_set(False)
    if ob is not None:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


def rig():
    """The avatar's armature."""
    return next(ob for ob in bpy.data.objects if ob.type == "ARMATURE")


def empty() -> None:
    """An empty scene again."""
    if bpy.context.object and bpy.context.object.mode != "OBJECT":
        with there():
            bpy.ops.object.mode_set(mode="OBJECT")
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)


OTHERS = {"product", "toggles", "particles", "lighting", "posing", "send", "used"}   # the panels in the tab, but for the first


def at_home(own=panel._wrapped):
    """Say where a project is as you'd have it: in your own folder, not in the one made for this."""
    def wrapped(layout, context, text, *args, **more):
        """The panel's own, with that said."""
        own(layout, context, text.replace(os.environ["HOME"], "~"), *args, **more)
    return wrapped


def beside(*shown: str) -> None:
    """The panels that are open, below the library's."""
    HIDDEN.clear()
    HIDDEN.update(OTHERS - set(shown))


def folded(shown: bool) -> None:
    """The other sections of the tab below the library's as they are at first, closed: each by its name alone. Or not."""
    for name in ("posing", "toggles", "effects", "send", "used"):
        its, called = getattr(panel, f"HOARD_PT_{name}"), f"HOARD_PT_closed_{name}"
        if shown:
            bpy.utils.register_class(type(called, (bpy.types.Panel,), {
                **{k: getattr(its, k) for k in ("bl_space_type", "bl_region_type", "bl_category", "bl_label", "bl_order")}, "bl_translation_context": getattr(its, "bl_translation_context", "*"),
                "bl_idname": called, "bl_options": {"DEFAULT_CLOSED"}, "draw": lambda self, context: None}))
        else:
            bpy.utils.unregister_class(getattr(bpy.types, called))


def select_bone(rig, name: str) -> None:
    """Select one of its bones alone, in Pose Mode."""
    for bone in rig.pose.bones:
        (bone if hasattr(bone, "select") else bone.bone).select = bone.name == name   # (the pose's own since Blender 5.0)
    rig.data.bones.active = rig.data.bones[name]


def settings() -> None:
    """The dialog that Import opens."""
    bpy.context.window_manager.windows[0].event_simulate("MOUSEMOVE", "NOTHING", x=560, y=900)
    with there():
        bpy.ops.hoard.import_settings("INVOKE_DEFAULT", then="hoard.import_prefab", at=0)


def choosing():
    """The dialog that asks what to bring in from a .blend file, with what the room's has."""
    bpy.context.window_manager.windows[0].event_simulate("MOUSEMOVE", "NOTHING", x=560, y=900)
    lib, product, item, held = importing.chosen(bpy.context.window_manager.hoard.file)
    importing.keep_for_asking(lib, product, item, held, "", {
        "collections": ["Walls and floor", "Crates", "Shelf"], "objects": [], "scripts": 1}, None)
    with there():
        bpy.ops.hoard.choose("INVOKE_DEFAULT")


def where(rig, *bones) -> list:
    """Where these bones are in the scene: the middle of each."""
    return [rig.matrix_world @ rig.pose.bones[b].matrix.translation for b in bones]


def to_ours(space) -> None:
    """The preferences, at Hoard for Blender's."""
    bpy.context.preferences.active_section = "ADDONS"
    bpy.context.window_manager.addon_search = "Hoard"
    bpy.ops.preferences.addon_expand(module=NAME)
    session.preferences().pictures = True   # (as it is at first)


def kept_ones(space) -> None:
    """The Asset Browser, at Hoard's library."""
    space.params.asset_library_reference = keeping.NAME
    space.params.display_size = 192


def asset_browser():
    """What's been kept, in Blender's Asset Browser."""
    with there():
        bpy.ops.hoard.keep_asset(folder=session.product().key)
    yield from another("assets", "ASSETS", kept_ones, .36)


def wanted(*names: str) -> bool:
    """Is any of these to be photographed?"""
    return not ONLY or not ONLY.isdisjoint(names)


def looked_into():
    """What the chosen product's list shows for each kind of file."""
    beside("product")
    only()
    yield from file("AVATAR", f"{AVATAR}.prefab")
    with there():
        bpy.ops.hoard.whats_in_it(at=bpy.context.window_manager.hoard.file)
    yield 1
    yield from snap("inside", [("prop_enum", "kind"), ("operator", "hoard.whats_in_it")], panel.HOARD_PT_product, down=720)
    with there():
        bpy.ops.hoard.whats_in_it(at=bpy.context.window_manager.hoard.file)
    yield from file("IMAGE", "Sparkle.png")
    yield from snap("files", [("prop", "find"), ("prop", "folders"), ("prop_enum", "kind"), [("prop", "view_files"), ("operator", "hoard.resize")]], panel.HOARD_PT_product, down=720)
    yield from snap("picture", [("operator", "hoard.make_picture")], panel.HOARD_PT_product, down=720)
    yield from file("MODEL", f"{AVATAR}.fbx")
    session.state.ticked = {one for one in session.state.files if one.name != f"{ROOM}.fbx"}
    yield from snap("models", [("operator", "hoard.tick"), ("operator", "hoard.import_models")], panel.HOARD_PT_product, down=720)
    yield from file("MATERIAL", "Mint.mat")
    yield from snap("materials", [("prop_enum", "kind", "MATERIAL"), ("operator", "hoard.import_material", "Import")], panel.HOARD_PT_product, down=720)
    yield from file("BLEND", f"{ROOM}.blend")
    yield from snap("blend", [("prop", "ticked")], dialog=choosing)


def dressed():
    """A tail put on the avatar, as an outfit is, and posed; then its arms, its feet and its body."""
    avatar, (_, space, _) = rig(), view()
    only(avatar)
    beside("product")
    yield from bring_in("PREFAB", f"{TAIL}.prefab")
    print("IN", [(o.name, o.type) for o in bpy.data.objects], [b.name for b in avatar.data.bones])
    only(avatar)
    yield from snap("outfit", [("prop_enum", "kind"), ("operator", "hoard.import_prefab", "Import"), {"at": [avatar.matrix_world @ avatar.pose.bones[f"Tail {n}"].tail for n in (1, 2, 3, 4, 5)], "room": 34}], down=420)
    yield from snap("outfit-settings", [("prop", "merge"), ("prop", "on_avatar")], dialog=settings)
    yield from snap("shape-settings", [("prop", "within")], dialog=settings)
    beside("posing")
    with there():
        bpy.ops.hoard.add_controls()
    yield 1
    space.overlay.show_bones = True
    limbs, body, tail = posing.kept(avatar), posing.body(avatar), posing.tails(avatar)["Tail"]
    pose, was = avatar.pose.bones, {b.name: b.matrix_basis.copy() for b in avatar.pose.bones}

    def moved(bone: str, by: tuple, turn: float = 0) -> None:
        """A control moved, and turned, as you'd drag it."""
        pose[bone].matrix = Matrix.Translation(by) @ pose[bone].matrix @ Matrix.Rotation(turn, 4, "X")
        bpy.context.view_layer.update()

    def back() -> None:
        """All of them as they were."""
        for bone in pose:
            if bone.name in was:
                bone.matrix_basis = was[bone.name]
    left, right = limbs["Left arm"], limbs["Right arm"]
    with there():
        bpy.ops.hoard.turn_limb(limb="Right arm", ik=False, off=False)
    moved(left["hold"], (.1, -.1, .42))
    select_bone(avatar, left["hold"])
    yield 1
    yield from snap("arms", [{"at": where(avatar, left["hold"]), "room": 56}, {"at": where(avatar, left["aim"]), "room": 30}, {"at": where(avatar, *(turned for turned, _ in right["fk"][:2])), "room": 60},
                             ("prop", f'["{posing.IK}"]', 2), ("operator", "hoard.turn_limb", "FK")], down=500)
    with there():
        bpy.ops.hoard.turn_limb(limb="Right arm", ik=True, off=False)
    back()
    moved(limbs["Left leg"]["hold"], (.06, -.22, .2), .3)
    select_bone(avatar, limbs["Left leg"]["hold"])
    yield 1
    yield from snap("feet", [{"at": where(avatar, limbs["Left leg"]["hold"]), "room": 60}, ("operator", "hoard.go_with"), ("prop", f'["{posing.TWIST}"]')], down=500)
    back()
    moved(body["move"], (0, 0, -.1))
    select_bone(avatar, body["move"])
    yield 1
    yield from snap("body", [{"at": where(avatar, body["move"]), "room": 44}, {"at": where(avatar, body["reach"]), "room": 44}, ("operator", "hoard.turn_body"), ("operator", "hoard.turn_round")], down=500)
    back()
    moved(tail["hold"], (.05, 0, .12))
    select_bone(avatar, tail["hold"])
    yield 1
    yield from snap("tails", [{"at": where(avatar, tail["hold"]), "room": 50}], down=500)
    back()
    space.overlay.show_bones = False
    with there():
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.hoard.remove_controls()


def coming_in():
    """The card at the bottom of the 3D View while something's imported."""
    bar = progressing.Bar(f"{AVATAR}.prefab")
    beside()
    for lang in LANGS:   # (it keeps its words, in the language they were said in)
        bpy.context.preferences.view.language = LANGUAGES[lang]
        bar.at(bpy.app.translations.pgettext("Putting it together"), .64)
    yield 1
    yield from snap("importing", [], high=1530)
    bar.over()
    yield .5


def story():
    """All of it, in order."""
    yield from begin()
    beside("product")
    yield from choose(PRODUCT)
    yield from bring_in("AVATAR", f"{AVATAR}.prefab")
    print("IN", [(o.name, o.type, o.hide_get()) for o in bpy.data.objects], [c.name for c in bpy.data.collections])
    _, space, _ = view()
    space.overlay.show_bones = False
    avatar = rig()
    only()
    look_at((.55, 0, .62), 3.9)
    beside()
    folded(True)
    yield 1
    yield from snap("tab", [("prop", "where"), ("prop", "search"), [("prop", "view"), ("operator", "hoard.resize")], ("operator", "hoard.choose_product", PRODUCT), ("prop", "only_blender")])
    folded(False)
    beside("product")
    yield from snap("product", [("prop_enum", "kind"), ("operator", "hoard.choose_file"), ("operator", "hoard.import_prefab", "Import"), ("operator", "hoard.import_settings"), ("operator", "hoard.whats_in_it")],
                    panel.HOARD_PT_product, down=720)
    yield from snap("settings", [("prop", "merge"), ("prop", "hide"), ("prop", "toggles"), ("prop", "unity_looks"), ("prop", "scale"), ("prop", "ask_first")], dialog=settings)
    only(avatar)
    beside("toggles")
    yield from snap("toggles", [("operator", "hoard.toggle", 0), ("operator", "hoard.toggle", 2), ("operator", "hoard.toggle", 3)])
    beside("particles")
    yield from snap("particles", [[("operator", "hoard.show_particles", 0), ("operator", "hoard.show_particles", 1)], ("operator", "hoard.show_particles", 3), ("operator", "hoard.play_particles"),
                                  [("operator", "ptcache.bake_all"), ("operator", "ptcache.free_bake_all")]], frame=THROWN)
    beside("posing")
    with there():
        bpy.ops.hoard.add_controls()
    yield 1
    space.overlay.show_bones = True
    limbs = posing.kept(avatar)
    hand = avatar.pose.bones[limbs["Left arm"]["hold"]]
    hand.matrix = Matrix.Translation((.12, -.12, .42)) @ hand.matrix
    yield 1
    ring = lambda limb, room: {"at": [avatar.matrix_world @ avatar.pose.bones[limbs[limb]["hold"]].matrix.translation], "room": room}   # noqa: E731
    trunk = [avatar.pose.bones[posing.body(avatar)["parts"][part][0]] for part in ("Hips", "Head")]
    body = {"at": [avatar.matrix_world @ trunk[0].head, avatar.matrix_world @ trunk[1].tail], "room": 26}
    root = avatar.pose.bones[posing.body(avatar)["root"]]
    floor = {"at": [avatar.matrix_world @ root.matrix @ Vector((0, 1.19 * root.custom_shape_scale_xyz.y, 0))], "room": 24}   # (where the triangle on it is)
    select_bone(avatar, hand.name)   # (what can be set on it shows while it is)
    yield from snap("pose", [ring("Left arm", 62), ring("Left leg", 34), body, floor, ("operator", "hoard.turn_body"), ("prop", f'["{posing.IK}"]'), ("operator", "hoard.turn_limb"),
                             ("prop", "use_auto_ik"), ("operator", "hoard.other_bones"), ("operator", "hoard.remove_controls"), ("operator", "hoard.go_with"),
                             [("prop", f'["{posing.TWIST}"]'), ("prop", f'["{posing.SHRUG}"]')]], down=500)
    space.overlay.show_bones = False
    with there():
        bpy.ops.object.mode_set(mode="OBJECT")
        bpy.ops.hoard.remove_controls()
    for bone in avatar.pose.bones:
        bone.matrix_basis = Matrix()
    yield 1
    beside("send")
    for ob in [avatar, *avatar.children_recursive]:
        if ob.type in ("ARMATURE", "MESH") and particles.MARK not in ob and not ob.hide_get():
            ob.select_set(True)
    yield from snap("send", [("prop", "send_to"), [("prop", "send_in"), ("prop", "send_as")], ("prop", "send_textures"), ("operator", "hoard.send")])
    beside("used")
    only()
    yield from snap("credits", [("operator", "hoard.select_product"), ("operator", "hoard.keep_asset"), ("prop", "style"), ("operator", "hoard.copy_credits")])
    if wanted("inside", "files", "picture", "models", "materials", "blend"):
        yield from looked_into()
    if wanted("assets"):
        yield from asset_browser()
    if wanted("outfit", "outfit-settings", "shape-settings", "arms", "feet", "body", "tails"):
        yield from dressed()
    if wanted("importing"):
        yield from coming_in()
    yield from another("preferences", "PREFERENCES", to_ours, .55)
    empty()
    yield 1
    beside("product")
    yield from bring_in("SCENE", f"{ROOM}.unity")
    print("IN", [(o.name, o.type, o.hide_get()) for o in bpy.data.objects], [c.name for c in bpy.data.collections])
    only()
    look_at((.75, .2, .8), 6, (1.3, 0, .5))
    beside()
    yield from snap("scene", [])
    beside("lighting")
    yield from snap("lighting", [("operator", "hoard.switch_lighting"), ("prop", "default_value")])
    bpy.context.window_manager.hoard.where = "PROJECTS"
    yield 1
    beside("product")
    yield from choose(PROJECT)
    yield from file("AVATAR", f"{AVATAR}.prefab")
    yield 15   # (while another Blender draws what's in it)
    yield from snap("projects", [("prop", "where"), ("operator", "hoard.choose_product", PROJECT), ("prop_enum", "kind"), ("operator", "hoard.import_prefab", "Import")], panel.HOARD_PT_product, down=140)


def run(steps=story()):
    """The next step, and how long until the one after."""
    try:
        return next(steps)
    except StopIteration:
        (OUT / "said.json").write_text(json.dumps(said), "utf-8")
    except Exception:
        traceback.print_exc()
        sys.stdout.flush()
        os._exit(1)
    sys.stdout.flush()
    os._exit(0)


for cls in reversed(TABS):   # (all of them, and in their order again: one whose own panel goes and comes back is no longer in it)
    bpy.utils.unregister_class(cls)
for cls in TABS:
    if "DEFAULT_CLOSED" in getattr(cls, "bl_options", ()):   # (open at first, here)
        cls.bl_options = set()
        if "poll" not in vars(cls):
            cls.poll = classmethod(lambda c, context: True)
    bpy.utils.register_class(cls)
    watched(cls)
    if "poll" in vars(cls):
        can_hide(cls)
watched(preparing.HOARD_OT_import_settings)
watched(importing.HOARD_OT_choose)
panel._wrapped = at_home()
bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(run, first_interval=1.5, persistent=True)
