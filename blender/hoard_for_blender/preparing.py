"""The settings an import is made with, and the dialog that shows them before it starts.

They're kept in the add-on's preferences, so each import starts with the ones you chose last, in every file you open. Pressing Import
shows the ones for that kind of file first (a model, a prefab, a scene or a Unity material), with Import to go on; untick "Ask before
each import" there, and Import goes straight on with them. Shift-click Import for the other: the dialog when it isn't asked, none when
it is. The gear beside Import shows them without importing. A script, or Blender with no window, is never asked.
"""
# (no "from __future__ import annotations" here: Blender reads the properties from the annotations themselves)
from dataclasses import dataclass, fields

import bpy
from bpy.props import BoolProperty, FloatProperty, IntProperty, StringProperty

from . import contents, session
from .words import OWN, say

# The import operators that ask, and which kind of file each brings in. (A .blend file has its own dialog, of what's in it: HOARD_OT_choose;
# a picture is one of two buttons, and nothing more.)
KIND_OF = {"hoard.import_model": contents.MODEL, "hoard.import_models": contents.MODEL, "hoard.import_prefab": contents.PREFAB,
           "hoard.import_scene": contents.SCENE, "hoard.import_material": contents.MATERIAL}
# What each kind is asked, in these groups and this order. within only matters for an .fbx (shaping.py): a model of another kind isn't asked it.
GROUPS = (("together", ("merge", "on_avatar", "held_so", "within", "hide", "toggles", "particles")),
          ("materials", ("textures", "unity_looks", "matcaps", "glow", "baked")),
          ("where", ("scale", "at_cursor")))
SHOWN = {contents.MODEL: ("textures", "within", "scale", "at_cursor"),
         **dict.fromkeys(contents.PREFABS, ("merge", "on_avatar", "held_so", "within", "hide", "toggles", "particles", "unity_looks", "matcaps", "glow", "scale", "at_cursor")),
         contents.SCENE: ("held_so", "within", "hide", "toggles", "particles", "unity_looks", "matcaps", "glow", "baked", "scale", "at_cursor"),
         contents.MATERIAL: ("matcaps", "glow")}


@dataclass(frozen=True)
class Settings:
    """What an import is made with, as they were when it started (the dialog can't change them halfway): each as the preference of that
    name says (HoardHow). These are the defaults: what a script gets when it doesn't say."""
    textures: bool = True
    within: bool = True
    on_avatar: bool = True
    merge: bool = True
    held_so: bool = True
    hide: bool = True
    toggles: bool = True
    particles: bool = True
    unity_looks: bool = True
    matcaps: bool = True
    glow: bool = True
    baked: bool = True
    scale: float = 1.0
    at_cursor: bool = False


class HoardHow(bpy.types.PropertyGroup):
    """The settings imports are made with (Settings), kept in the add-on's preferences."""
    textures: BoolProperty(name="With its textures", default=True,
                           description="Give a model the textures in its download: the ones it names, and for a Unity package, "
                                       "the ones its Unity materials use")
    within: BoolProperty(name="Keep shape keys in range", default=True,
                         description="No shape key is set further than Unity shows it, whatever its file says. Off, they can go past it")
    on_avatar: BoolProperty(name="Put it on the avatar", default=True,
                            description="An outfit goes on the avatar you've selected, or the only one in this file: on its own bones, so it "
                                        "moves with it")
    merge: BoolProperty(name="Merge armatures", default=True,
                        description="An outfit's bones become the avatar's own, as they do when the avatar is built in Unity. Off, each keeps "
                                    "its own armature")
    held_so: BoolProperty(name="With its constraints", default=True,
                          description="VRChat's constraints, and Unity's own, become Blender's on the same bones and parts")
    hide: BoolProperty(name="Hide what Unity hides", default=True,
                       description="Parts that are switched off in Unity are hidden here too, in the viewport and in renders. Off, they're shown")
    toggles: BoolProperty(name="Set up its toggles", default=True,
                          description="Its menu's toggles go in Hoard's tab, under Toggles, to show and hide its parts as they do in VRChat")
    particles: BoolProperty(name="With its particle systems", default=True,
                            description="Unity's particle systems become Blender's: they play with the timeline, and Hoard's tab lists them, "
                                        "under Particles, to show or hide")
    unity_looks: BoolProperty(name="With Unity's materials", default=True,
                              description="Each part gets the materials it has in Unity, made into Blender's. Off, each keeps the ones its model "
                                          "came with, and their main textures")
    matcaps: BoolProperty(name="With matcaps", default=True,
                          description="A Unity material's matcaps, the shine a toon shader lays over it, are added to Blender's")
    glow: BoolProperty(name="With glow", default=True,
                       description="A Unity material's emission (the parts that glow) is added to Blender's")
    baked: BoolProperty(name="With its baked lighting", default=True,
                        description="The light Unity baked into a scene goes on its parts, from its lightmaps. Hoard's tab can turn it off "
                                    "again, under Baked Lighting")
    scale: FloatProperty(name="Scale", translation_context=OWN, default=1.0, min=0.001, max=1000.0, soft_min=0.01, soft_max=100.0, precision=3,
                         description="How big it comes in, from Unity's size. An outfit put on an avatar that's here stays the avatar's size")
    at_cursor: BoolProperty(name="At the 3D cursor", default=False,
                            description="It comes in where the 3D cursor is, rather than where it is in its file. An outfit put on an avatar "
                                        "that's here stays on it")


def held():
    """The settings, as the preferences keep them (HoardHow)."""
    return session.preferences().how


def now() -> Settings:
    """The settings as they are now, for an import that's starting."""
    how = held()
    return Settings(**{f.name: getattr(how, f.name) for f in fields(Settings)})


def wanted(op, event) -> bool:
    """Is an import operator to show the settings before it starts? Not when the dialog has already been shown for it, and
    the other way round to the preference when Shift is held."""
    return op.bl_idname in KIND_OF and not op.asked and session.preferences().ask_first != bool(event and event.shift)


def ask(op) -> set:
    """Show the settings for an import operator; Import there starts it."""
    bpy.ops.hoard.import_settings("INVOKE_DEFAULT", then=op.bl_idname, at=getattr(op, "at", -1), part=getattr(op, "part", ""))
    return {"CANCELLED"}   # (the import is the dialog's to start, once you've seen them)


_was: dict = {}   # the settings as they were when the dialog opened, put back when it's closed without Import


def _keep() -> None:
    """Note the settings as they are, to put them back."""
    how = held()
    _was.clear()
    _was.update({f.name: getattr(how, f.name) for f in fields(Settings)}, ask_first=session.preferences().ask_first)


class HOARD_OT_import_settings(bpy.types.Operator):
    """The settings an import is made with, before it starts."""
    bl_idname = "hoard.import_settings"
    bl_label = "Import Settings"
    bl_description = "Choose how this kind of file is imported. Each import starts with what you chose last"
    bl_options = {"INTERNAL"}
    then: StringProperty(options={"HIDDEN", "SKIP_SAVE"})       # the import to start: none, for the gear beside Import
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)  # which file in the list it's for: -1, those ticked
    kind: StringProperty(options={"HIDDEN", "SKIP_SAVE"})       # for the gear: the kind of file whose settings they are
    part: StringProperty(options={"HIDDEN", "SKIP_SAVE"})       # of a scene: the one object of it that's imported, if it's only that

    def invoke(self, context, event):
        """Show them."""
        if self.then and self.then not in KIND_OF:
            return {"CANCELLED"}
        self.kind = KIND_OF.get(self.then, self.kind)
        if self.kind not in SHOWN:
            return {"CANCELLED"}
        _keep()
        words = {"confirm_text": "Import" if self.then else "OK"} if bpy.app.version >= (4, 1, 0) else {}
        return context.window_manager.invoke_props_dialog(self, width=380, **words)

    def files(self) -> list:
        """The files it's for: the one chosen in the list, or those ticked."""
        s = session.state
        if self.at >= 0:
            return [s.files[self.at]] if self.at < len(s.files) else []
        return session.ticked() if self.then else []

    def draw(self, context):
        """The settings for this kind of file."""
        layout, how, files = self.layout, held(), self.files()
        if len(files) == 1:
            layout.label(text=files[0].name, icon="IMPORT", translate=False)
        elif files:
            layout.label(text=say("{} models").format(len(files)), icon="IMPORT", translate=False)
        shown = list(SHOWN[self.kind])
        if self.kind == contents.MODEL and files and not any(f.name.lower().endswith(".fbx") for f in files):
            shown.remove("within")
        titles = {"together": say("Putting it together"), "materials": say("Materials"), "where": say("Where it goes")}
        for group, names in GROUPS:
            here = [n for n in names if n in shown]
            if not here:
                continue
            box = layout.box().column(align=True)
            box.label(text=titles[group], translate=False)
            for name in here:
                row = box.row()
                row.active = not ((name == "on_avatar" and not how.merge) or (name in ("matcaps", "glow", "baked") and self.kind != contents.MATERIAL
                                                                              and not how.unity_looks))
                row.prop(how, name)
        layout.prop(session.preferences(), "ask_first")
        sub = layout.column(align=True)
        sub.active = False
        sub.scale_y = 0.85
        sub.label(text="Shift-click Import to skip this, once.")

    def execute(self, context):
        """Keep them, and start the import."""
        if self.then and self.then not in KIND_OF:
            return {"CANCELLED"}
        _was.clear()
        context.preferences.is_dirty = True   # (so Blender saves them with its preferences, as it closes)
        if self.then:
            op = getattr(bpy.ops.hoard, self.then.partition(".")[2])
            op("INVOKE_DEFAULT", asked=True, **({"at": self.at} if self.at >= 0 else {}), **({"part": self.part} if self.part else {}))
        return {"FINISHED"}

    def cancel(self, context):
        """Closed without Import: they're as they were."""
        if _was:
            how = held()
            for name, value in _was.items():
                setattr(session.preferences() if name == "ask_first" else how, name, value)
            _was.clear()


classes = (HoardHow, HOARD_OT_import_settings)
