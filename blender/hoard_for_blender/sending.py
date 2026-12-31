"""Sending what you've made to one of your Unity projects: the selected objects, as an .fbx in its Assets folder.

Only when you press the button, and only that one file: nothing else in the project is written, moved or deleted, and one of
the same name is replaced only once you've said so. Unity keeps what it knows of a file beside it (its .meta), which stays as it
is, so whatever uses the model has the new one. Unity takes it in the next time you go back to it.
"""
from __future__ import annotations

import os
from pathlib import Path

from . import importing, library, lighting, particles, session, tinting
from .constraining import HELPER
from .shared import rules

FOLDER = "Assets/From Blender"   # where it goes, unless you say
SENT = ("MESH", "ARMATURE", "EMPTY", "CURVE", "SURFACE", "META", "FONT")
# As Unity takes a model best: its size and way up in the file itself, no bones Blender added, and nothing of this file but
# the objects (no animation, and none of what's noted on them).
SETTINGS = {"use_selection": True, "object_types": {"ARMATURE", "MESH", "EMPTY", "OTHER"}, "apply_unit_scale": True, "apply_scale_options": "FBX_SCALE_ALL",
            "use_space_transform": True, "bake_space_transform": False, "axis_forward": "-Z", "axis_up": "Y", "use_mesh_modifiers": True,
            "add_leaf_bones": False, "bake_anim": False, "use_custom_props": False, "use_metadata": False, "check_existing": False}


class Cant(Exception):
    """Why it isn't sent, in words for you, and what goes in their gap."""


def chosen(context) -> list:
    """What's sent: the selected objects, and the armatures that move them (without which a mesh loses its weights). Not particle systems:
    Unity has its own."""
    out = [ob for ob in context.selected_objects if ob.type in SENT and particles.MARK not in ob]
    for ob in list(out):
        for rig in (ob.find_armature(), ob.parent if ob.parent and ob.parent.type == "ARMATURE" else None):
            if rig is not None and rig not in out and rig.name in context.view_layer.objects:
                out.append(rig)
    return out


def name_for(context) -> str:
    """What it's called, unless you say: as the armature is, or the object you chose last."""
    objects = chosen(context)
    rig = next((ob for ob in objects if ob.type == "ARMATURE"), None)
    active = context.view_layer.objects.active
    of = rig or (active if active in objects else next(iter(objects), None))
    return rules.safe_name(of.name, 80) if of else ""


def place(project, folder: str, name: str) -> Path:
    """Where it goes in the project: in Assets, in folders with plain names, and through no link."""
    said = [part.strip() for part in folder.replace("\\", "/").split("/") if part.strip()]
    if not said or said[0].casefold() != "assets":
        said = ["Assets", *said]
    said[0] = "Assets"
    if any(part in (".", "..") or part.startswith(".") or part.endswith("~") or rules.safe_name(part) != part for part in said):
        raise Cant("That isn't a folder Unity can use. Give it one in Assets, such as Assets/From Blender.")
    name = rules.safe_name(name.strip().removesuffix(".fbx"), 80) if name.strip() else ""
    if not name or name.startswith("."):
        raise Cant("Give it a name first.")
    at = Path(project.location)
    try:
        for n, part in enumerate(("", *said)):
            at = at / part if part else at
            if n > 1 and not at.exists() and not at.is_symlink():
                continue   # (a folder that's to be made)
            if library.leads_elsewhere(os.lstat(at)) or not at.is_dir():
                raise Cant("That folder leads somewhere else, or is a file, so nothing is put there.")
        file = at / (name + ".fbx")
        if (file.exists() or file.is_symlink()) and (library.leads_elsewhere(os.lstat(file)) or not file.is_file()):
            raise Cant("That folder leads somewhere else, or is a file, so nothing is put there.")
    except OSError:
        raise Cant("The project isn't there any more. Choose Reload.") from None
    return file


def send(context, project, folder: str, name: str, textures: bool, replace: bool) -> Path:
    """Write it, whole before it has its name, so Unity never sees half of one."""
    objects = chosen(context)
    if not any(ob.type != "EMPTY" for ob in objects):
        raise Cant("Select what to send first.")
    write = importing.operator("export_scene.fbx")
    if write is None:
        raise Cant("Blender's own FBX add-on is switched off. Turn it on in Blender's preferences, under Add-ons.")
    file = place(project, folder, name)
    if file.exists() and not replace:
        raise Cant("There's one of that name in the project.")
    known = write.get_rna_type().properties.keys()
    # (its pictures inside it, or only their names: never where they are on this computer)
    how = {**SETTINGS, "path_mode": "COPY" if textures else "STRIP", "embed_textures": textures}
    rigs = {ob.data: ob.data.pose_position for ob in objects if ob.type == "ARMATURE" and ob.data.library is None}   # (a linked one can't be changed)
    helped = [rig for rig in rigs if any(HELPER in b for b in rig.bones)]
    deforms = {b: b.use_deform for rig in helped for b in rig.bones}
    if helped:   # (its constraints' bones are Blender's own business: all but those are said to move a mesh, and only such are written)
        how["use_armature_deform_only"] = True
    active = context.view_layer.objects.active
    part = file.with_name(f".{file.stem}.tmp")   # (a name Unity passes over)
    try:
        file.parent.mkdir(parents=True, exist_ok=True)
        for rig in rigs:
            rig.pose_position = "REST"   # (as it was made: a pose it was left in would be Unity's idea of its shape)
        for bone in deforms:
            bone.use_deform = HELPER not in bone
        context.view_layer.update()
        with tinting.as_they_are(objects), lighting.unlit(objects), context.temp_override(selected_objects=objects, active_object=active if active in objects else objects[0]):
            write(filepath=str(part), **{k: v for k, v in how.items() if k in known})
        _forget_where(part)
        os.replace(part, file)
    except (OSError, RuntimeError) as e:
        raise Cant("It couldn't be written in the project: {}", str(e).replace("Error: ", "").strip().split("\n")[0].replace(str(part), file.name)) from None
    finally:
        for rig, was in rigs.items():
            rig.pose_position = was
        for bone, was in deforms.items():
            bone.use_deform = was
        try:
            part.unlink(missing_ok=True)
        except OSError:
            pass
    return file


def _forget_where(part: Path) -> None:
    """Blender writes the whole path of the folder beside each picture's name: where the project is on your computer, for
    whoever you give the model to. Something of the same length goes there (the file says how long each of its names is)."""
    held, where = part.read_bytes(), str(part.parent).encode("utf-8", "surrogatepass")
    if where in held:
        part.write_bytes(held.replace(where, b"." + b"/" * (len(where) - 1)))


def projects() -> list:
    """Those it can be sent to: the ones Hoard has that are there."""
    lib = session.state.lib
    return lib.projects if lib else []


