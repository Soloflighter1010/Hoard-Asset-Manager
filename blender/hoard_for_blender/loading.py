"""Pictures by the armful: an avatar with a lot of materials, or big ones, brought in without freezing Blender or having it run out of memory.

A picture takes many times its file's size once Blender looks at it, in its own memory and on the graphics card, and it looks at every one a 3D
View shows in one go: Blender's frozen meanwhile, and closed by the system when there's no room for them. So those there's no room for are left
out: their materials are plain, with everything in them still there, until you say to load them (Hoard's tab lists them, and a toggle that brings
one out loads it when there's room). And where there's a lot to look at, it's done a material at a time, with a bar and a way to stop it: those it
hasn't got to stay plain.
"""
from __future__ import annotations

import time
from functools import lru_cache, wraps

import bpy
import gpu

from . import contents, memory, particles, session
from .words import say

HELD = "hoard_plain"             # on a material that's left plain: which of a node's sockets its look comes from, and that node ("0 Principled BSDF")
PLAIN = "Hoard: plain"           # the node it shows meanwhile
WEIGHS = "hoard_weighs"          # on a picture: the megabytes it takes in Blender, and on the graphics card (memory.picture)
MANY = 512.0                     # megabytes of pictures nothing has looked at yet: more, and they're looked at one at a time
SMALL, UNSURE = 2048.0, 4096.0   # megabytes on the graphics card: always allowed, and when Hoard can't tell how much it has
STEP = 0.2                       # seconds of looking at them, at most, between looks at Esc and the bar


def weigh(image, path: str) -> None:
    """Note what a picture takes, while its file's there to say."""
    image[WEIGHS] = [n / (1 << 20) for n in memory.picture(path)]


def _new(those) -> set:
    """The pictures of materials that Blender hasn't looked at yet."""
    return {i for m in those for i in _pictures(m) if WEIGHS in i and not i.has_data}


def _weight(images) -> tuple[float, float]:
    """What pictures take together: megabytes (in Blender, on the graphics card)."""
    said = [tuple(i[WEIGHS]) for i in images if WEIGHS in i]
    return sum(s[0] for s in said), sum(s[1] for s in said)


def _pictures(m) -> set:
    """Those a material uses."""
    return {n.image for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image is not None} if m.node_tree is not None else set()


@lru_cache(maxsize=1)
def _card() -> float:
    """Megabytes there's room for on the graphics card."""
    has = memory.graphics(gpu.platform.renderer_get()) if not bpy.app.background else None
    return max(has * 0.6 / (1 << 20), SMALL) if has else UNSURE


def room(there=()) -> tuple[float, float]:
    """How much of them there's room for: megabytes (in Blender, on the graphics card), with those that are there already."""
    free = memory.available()
    return (free / 2 / (1 << 20) if free is not None else 8192.0) + _weight(i for i in there if i.has_data)[0], _card()


def _within(images, most: tuple) -> bool:
    """Is there room for these together?"""
    return all(a <= b for a, b in zip(_weight(images), most))


def is_plain(m) -> bool:
    """Has it been left so?"""
    return m is not None and HELD in m


def plain(context) -> list:
    """Those in this file that have been, those on parts you can see first."""
    those = [m for m in bpy.data.materials if HELD in m]
    seen = set(_worn(context.scene.objects)[0]) if those else ()
    return sorted(those, key=lambda m: m not in seen)


def bring(those: list):
    """Load materials, one at a time. What to say of it, once it's over. A generator, as importing.bring_models is."""
    done = yield from look(those, (0.0, 1.0), True)
    left = sum(map(is_plain, those))
    if done or not left:
        return say("Loaded {} materials.").format(len(those) - left)
    return say("Loaded {} materials, and left {} plain.").format(len(those) - left, left), "INFO"


def leave(m) -> None:
    """Leave a material plain: nothing looks at its pictures."""
    end = m.node_tree.get_output_node("ALL") if m.node_tree is not None and HELD not in m else None
    if end is None or not end.inputs["Surface"].is_linked:
        return
    now = end.inputs["Surface"].links[0]
    m[HELD] = f"{list(now.from_node.outputs).index(now.from_socket)} {now.from_node.name}"
    node = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    node.name = node.label = PLAIN
    node.location = (end.location.x, end.location.y + 250)
    node.inputs["Base Color"].default_value, node.inputs["Roughness"].default_value = (*m.diffuse_color[:3], 1.0), 0.85
    m.node_tree.links.new(node.outputs[0], end.inputs["Surface"])


def give(m) -> None:
    """Give one its look back."""
    if HELD not in m:
        return
    tree, (which, _, name) = m.node_tree, str(m[HELD]).partition(" ")
    del m[HELD]
    end, node, mine = tree.get_output_node("ALL"), tree.nodes.get(name), tree.nodes.get(PLAIN)
    if mine is not None:
        if end is not None and node is not None and which.isdigit() and int(which) < len(node.outputs) and any(link.from_node == mine for link in end.inputs["Surface"].links):   # (else you've given it another yourself)
            tree.links.new(node.outputs[int(which)], end.inputs["Surface"])
        tree.nodes.remove(mine)


def _worn(objects) -> tuple[list, list]:
    """The materials with pictures of Hoard's on objects: ([those you can see], [those on parts that are hidden])."""
    seen, hidden = {}, {}
    for ob in objects:
        if ob.type == "MESH" and not particles.either(ob):
            into = seen if ob.visible_get() else hidden
            for slot in ob.material_slots:
                if slot.material is not None and any(WEIGHS in i for i in _pictures(slot.material)):
                    into[slot.material] = True
    return list(seen), [m for m in hidden if m not in seen]


def _shown_now(context, but=()) -> set:
    """The pictures of materials you can see in this scene, but for these materials'."""
    return set().union(*(_pictures(m) for m in _worn(context.scene.objects)[0] if m not in but and not is_plain(m)))


def looked_at(context) -> bool:
    """Is there a 3D View that shows materials as they are?"""
    return any(space.shading.type in ("MATERIAL", "RENDERED") for window in context.window_manager.windows for area in window.screen.areas if area.type == "VIEW_3D"
               for space in area.spaces if space.type == "VIEW_3D")


def _fit(those: list, have: set, most: tuple) -> tuple[list, list]:
    """(those there's room for, and those there isn't), of materials, beside pictures that are there. have: gets those of the first."""
    fits, over = [], []
    for m in those:
        both = have | _pictures(m)
        if _within(both, most):
            have |= both
            fits.append(m)
        else:
            over.append(m)
    return fits, over


def settle(context, objects, others=(), of: tuple = (0.9, 1.0)):
    """The pictures of what's just come in: leave plain the materials there's no room for, those of hidden parts first, and look at the others one
    at a time when a 3D View is about to show them. others: materials no part wears yet, for a toggle. Returns what to say of it. A
    generator, as importing.bring_models is; stopped, those it hasn't got to stay plain."""
    for m in dict.fromkeys((*(slot.material for ob in objects for slot in ob.material_slots), *others)):
        if is_plain(m) and not any(WEIGHS in i for i in _pictures(m)):   # (nothing to wait for)
            give(m)
    shown, hidden = _worn(objects)
    of_particles = {slot.material for ob in objects if particles.either(ob) for slot in ob.material_slots}
    hidden += [m for m in others if m not in of_particles and m not in shown and m not in hidden and any(WEIGHS in i for i in _pictures(m))]
    there = _shown_now(context, shown)
    most, fits, over = room(there), shown, []
    if not _within(there.union(*map(_pictures, (*shown, *hidden))), most):
        fits, over = _fit(shown, there, most)
        over += hidden
    for m in over:
        leave(m)
    for m in hidden if not over else ():
        give(m)
    if looked_at(context):
        yield from look(fits, of)
    else:
        for m in fits:
            give(m)
    left = sum(map(is_plain, (*shown, *hidden)))
    return say("Materials left plain, so that Blender stays usable: {}. Hoard's tab can load them, under Materials Left Plain.").format(left) if left else ""


def look(those: list, of: tuple = (0.0, 1.0), always: bool = False):
    """Look at materials' pictures one material at a time, when there's a lot to look at, or always. Returns whether it got to the end. A generator, as
    importing.bring_models is."""
    from . import importing   # (which has this one)
    new = [m for m in those if is_plain(m) or _new([m])]
    if not always and _weight(_new(new))[0] < MANY:
        for m in new:
            give(m)
        return True
    for m in new:
        leave(m)
    began = 0.0
    for n, m in enumerate(new):
        if time.monotonic() - began > STEP:
            try:
                yield importing.holding(lambda tell, stop: stop(), say("Materials: {} of {}").format(n + 1, len(new)), importing.spread(*of, n, len(new)))
            except contents.Stopped:
                return False
            began = time.monotonic()
        free = memory.available()
        if free is not None and free < memory.FLOOR + _weight(_new([m]))[0] * (1 << 20):
            return False
        for image in _pictures(m):
            image.size[0]   # (which has Blender read it)
        give(m)
    return True


def _plain_and_seen() -> set:
    """The materials that have been left plain, on parts you can see."""
    return {m for m in _worn(bpy.context.scene.objects)[0] if is_plain(m)} if any(HELD in m for m in bpy.data.materials) else set()


def brings_out(press):
    """For what presses a toggle: the materials it brings out are loaded, when there's room."""
    @wraps(press)
    def pressed(*args, **more):
        """It, and then that."""
        before = _plain_and_seen()
        press(*args, **more)
        new = _plain_and_seen() - before
        if new:
            there = _shown_now(bpy.context)
            for m in _fit(list(new), there, room(there))[0]:
                give(m)
    return pressed


# ----------------------------------------------------------------------------- a 3D View that's just been set to show materials

_mine = object()   # (what Blender knows this one by)


def _turned(*_args) -> None:
    """A 3D View shows something else now: when that's materials, with a lot of pictures nothing has looked at, look at them one at a time."""
    context = bpy.context
    if session.state.importing or not looked_at(context):
        return
    new = [m for m in _worn(context.scene.objects)[0] if not is_plain(m) and _new([m])]
    if _weight(_new(new))[0] < MANY:
        return
    there = _shown_now(context, new)
    for m in new:
        leave(m)
    _waiting[:] = _fit(new, there, room(there))[0]   # (several avatars can come to more than there's room for, each with its own)
    bpy.app.timers.register(_begin, first_interval=0.0)


_waiting: list = []   # the materials that are to be looked at, for hoard.load_materials


def _begin() -> None:
    """Start on them; or have Blender do it, when that can't be."""
    window = next((w for w in bpy.context.window_manager.windows if any(a.type == "VIEW_3D" for a in w.screen.areas)), None)
    try:
        area = next(a for a in window.screen.areas if a.type == "VIEW_3D")
        with bpy.context.temp_override(window=window, area=area, region=next(r for r in area.regions if r.type == "WINDOW")):
            if "RUNNING_MODAL" in bpy.ops.hoard.load_materials("INVOKE_DEFAULT", which="WAITING"):
                return
    except (AttributeError, RuntimeError, StopIteration):
        pass
    for m in waiting():
        give(m)


def waiting() -> list:
    """The materials that are to be looked at, and are still there."""
    there = set(bpy.data.materials)
    out = [m for m in _waiting if m in there]
    _waiting.clear()
    return out


def listen(*_args) -> None:
    """Hear of it when a 3D View is set to show something else. (Blender forgets who does, with each file that's opened.)"""
    bpy.msgbus.clear_by_owner(_mine)
    bpy.msgbus.subscribe_rna(key=(bpy.types.View3DShading, "type"), owner=_mine, args=(), notify=_turned)


@bpy.app.handlers.persistent
def opened(*_args) -> None:
    """Another file was opened."""
    _waiting.clear()
    listen()


def start() -> None:
    """The add-on was switched on."""
    bpy.app.handlers.load_post.append(opened)
    listen()


def stop() -> None:
    """It was switched off."""
    bpy.msgbus.clear_by_owner(_mine)
    if opened in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(opened)
    if bpy.app.timers.is_registered(_begin):
        bpy.app.timers.unregister(_begin)
