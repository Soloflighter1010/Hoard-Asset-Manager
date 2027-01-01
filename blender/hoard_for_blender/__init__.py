"""Hoard for Blender: the assets you've downloaded with Hoard, inside Blender 4.0 and newer.

https://github.com/Soloflighter1010/Hoard-Asset-Manager. MIT licensed. One download works in all of them: as an add-on
in Blender 4.0 and 4.1 (bl_info, below), and as an extension from 4.2 (blender_manifest.toml).

It only reads your Hoard library, contacts nobody, and never turns on Blender's Auto Run. In a Unity project of yours it writes only
a model you send there.
"""
import bpy

from . import dragging, importing, loading, panel, particles, picturing, preparing, session, sketching, snapping, words

bl_info = {
    "name": "Hoard",
    "author": "SoloFlighter",
    "version": (0, 18, 0),
    "blender": (4, 0, 0),
    "location": "3D View > Sidebar > Hoard",
    "description": "Import the assets you've downloaded with the Hoard app",
    "doc_url": "https://github.com/Soloflighter1010/Hoard-Asset-Manager/wiki/Hoard-for-Blender",
    "tracker_url": "https://github.com/Soloflighter1010/Hoard-Asset-Manager/issues",
    "category": "Import-Export",
}

classes = (*preparing.classes, *importing.classes, *dragging.classes, *panel.classes, snapping.HOARD_KSI_controls)


def register():
    """Switched on."""
    words.start()
    session.start()
    for c in classes:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.hoard = bpy.props.PointerProperty(type=panel.HoardAsk, options={"SKIP_SAVE"})
    particles.start()
    loading.start()


def unregister():
    """Switched off: whatever it was reading stops, and nothing of it is left behind."""
    loading.stop()
    particles.stop()
    picturing.stop()
    sketching.end()
    session.end()
    del bpy.types.WindowManager.hoard
    for c in reversed(classes):
        bpy.utils.unregister_class(c)
    words.end()
