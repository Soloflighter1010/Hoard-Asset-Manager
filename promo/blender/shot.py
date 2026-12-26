"""Run in Blender's window (scripts/blender_screenshot.py): imports the mascot with Hoard for Blender's own Import, and
photographs the window.

    blender --python promo/blender/shot.py -- OUT.png PRODUCT"""
import importlib
import os
import subprocess
import sys

import bpy
from mathutils import Euler

OUT, PRODUCT = sys.argv[sys.argv.index("--") + 1:][:2]
NAME = next(a.module for a in bpy.context.preferences.addons if a.module.endswith("hoard_for_blender"))
session, importing = (importlib.import_module(f"{NAME}.{m}") for m in ("session", "importing"))


def view():
    """The 3D View: its area, space and main region."""
    area = next(a for a in bpy.context.window_manager.windows[0].screen.areas if a.type == "VIEW_3D")
    return area, area.spaces.active, next(r for r in area.regions if r.type == "WINDOW")


def there(**more):
    """As if the pointer were in the 3D View."""
    area, _, region = view()
    return bpy.context.temp_override(window=bpy.context.window_manager.windows[0], area=area, region=region, **more)


def clear():
    """An empty scene, and more room: the timeline closed. (On its own: Blender crashes when more is changed at once.)"""
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    window = bpy.context.window_manager.windows[0]
    for area in [a for a in window.screen.areas if a.type == "DOPESHEET_EDITOR"]:
        with bpy.context.temp_override(window=window, area=area):
            bpy.ops.screen.area_close()


def start():
    """The sidebar open, and the library being read."""
    _, space, _ = view()
    space.show_region_ui = True
    space.overlay.show_cursor = False
    session.load()


def choose():
    """Once it's read: the Hoard tab, with the product chosen, as a click on it does, on the page it's on."""
    if session.state.lib is None:
        return False
    area, _, _ = view()
    next(r for r in area.regions if r.type == "UI").active_panel_category = "Hoard"
    bpy.context.window_manager.hoard.row = [p.name for p in session.state.shown].index(PRODUCT)
    session.state.first = bpy.context.window_manager.hoard.row


def bring_in():
    """Once what's in it has been read: Import, as its button does."""
    if session.state.contents is None:
        return False
    with there():
        print("IMPORT", bpy.ops.hoard.import_model("INVOKE_DEFAULT", at=0))


def look():
    """Once it's in: seen with its materials, from the front, a little to one side and from above."""
    if session.state.importing or not bpy.data.meshes:
        return False
    _, space, _ = view()
    space.shading.type = "MATERIAL"
    space.shading.use_scene_lights = space.shading.use_scene_world = False
    space.shading.studiolight_background_alpha = 0
    bpy.context.scene.view_settings.view_transform = "Standard"   # (Hoard's gold as it is; the usual one pales it)
    space.overlay.show_relationship_lines = space.overlay.show_object_origins = False
    r3d = space.region_3d
    r3d.view_perspective = "PERSP"
    r3d.view_rotation = Euler((1.38, 0, .34)).to_quaternion()
    r3d.view_location = (.95, 0, 1.5)
    r3d.view_distance = 6.6
    for ob in bpy.data.objects:
        ob.select_set(False)
    print("IN", [o.name for o in bpy.data.objects], [c.name for c in bpy.data.collections])
    for m in bpy.data.materials:
        print("MAT", m.name, [(n.type, getattr(n, "image", None) and n.image.name) for n in m.node_tree.nodes])


def save():
    """The picture, of the whole screen (Blender's own screenshot is black here)."""
    subprocess.run(["import", "-window", "root", OUT], check=True)


def end():
    """Closed, with everything it said."""
    sys.stdout.flush()
    os._exit(0)


# each step, and how long to wait before it (a step that says False is tried again)
STEPS = [(1.5, clear), (1, start), (1, choose), (1, bring_in), (1, look), (45, save), (.5, end)]


def run():
    """The next step, and how long until the one after."""
    try:
        if STEPS[0][1]() is not False:
            STEPS.pop(0)
        return STEPS[0][0] if STEPS else None
    except Exception:
        import traceback
        traceback.print_exc()
        os._exit(1)


bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(run, first_interval=STEPS[0][0], persistent=True)
