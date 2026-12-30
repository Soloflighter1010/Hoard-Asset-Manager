"""Dragging a material from Hoard's tab onto a part of something in the 3D View: press on its name, and let go where it goes.

Blender's own panels can only drag what's in the file already. So this follows the mouse from the press on, shows what's carried and the
part it's over (carrying.py), and once you let go there, imports the material onto that part: the slot of the face you let go over.
"""
import bpy
from bpy.props import IntProperty
from bpy_extras import view3d_utils

from . import carrying, importing, particles, session
from .words import say

PAST = 200                        # particles in front of a part, that a material goes past at most
FAR = 6                          # pixels the mouse moves before a press is a drag
SOON, WAIT = 0.01, 0.05          # seconds: until the panel is drawn again, and for the end of a press that's over already to come
MOST = 50                        # times it's waited for that


def under(context, x: int, y: int):
    """What's at a place in a window: (the object, which of its slots, where it stands), or None. Not through a sidebar that's over the view."""
    for area in context.window.screen.areas:
        if area.type != "VIEW_3D":
            continue
        inside = lambda r: r.width > 1 and r.x <= x < r.x + r.width and r.y <= y < r.y + r.height   # noqa: E731
        if any(inside(r) for r in area.regions if r.type != "WINDOW"):
            continue
        view = next((r for r in area.regions if r.type == "WINDOW" and inside(r)), None)
        if view is not None:
            return _hit(context, view, view.data or area.spaces.active.region_3d, (x - view.x, y - view.y))
    return None


def _hit(context, view, seen_by, at):
    """The nearest part along the line of sight, behind any particles: (the object, which of its slots, where it stands)."""
    return _along(context, view3d_utils.region_2d_to_origin_3d(view, seen_by, at), view3d_utils.region_2d_to_vector_3d(view, seen_by, at))


def _along(context, start, way):
    """The nearest from here, this way."""
    graph = context.evaluated_depsgraph_get()
    for _ in range(PAST):
        hit, where, _facing, face, ob, place = context.scene.ray_cast(graph, start, way)
        if not hit or not particles.either(ob):
            break
        start = where + way * 1e-4
    if not hit or ob is None or not importing.takes_materials(ob):
        return None
    seen = ob.evaluated_get(graph).data
    return ob, seen.polygons[face].material_index if ob.type == "MESH" and 0 <= face < len(seen.polygons) else 0, place.copy()


class HOARD_OT_drag_material(bpy.types.Operator):
    """Follow a material from its line to the part it's let go over. It's begun by the update of what was pressed (panel.py), never while that's
    being set: Blender is still busy with its button then, and would let go of it too soon. From then on this hears of everything before that
    button does. The button would take the mouse for itself at the next thing it hears, even a timer, press others that are passed over, and
    never tell of the end; and it wouldn't hear of that itself, somewhere else. So it hears of nothing: the panel draws another in its place
    (state.dragging), and once it has (state.drawn), Blender is done with it."""
    bl_idname = "hoard.drag_material"
    bl_label = "Drag onto a part"
    bl_options = {"INTERNAL"}
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)

    def invoke(self, context, event):
        """Only for a press of the mouse button: the line can be chosen with the arrow keys too."""
        if event.type != "LEFTMOUSE" or not 0 <= self.at < len(session.state.files):
            return {"CANCELLED"}
        self.item, self.over, self.carried, self.done, self.ticks = session.state.files[self.at], None, None, False, 0
        self.began = self.last = (event.mouse_prev_press_x, event.mouse_prev_press_y)
        # (let go already, by a quick hand or while Blender was busy: its moves and its end are still to come. If they aren't, it wasn't a press.)
        self.timer = context.window_manager.event_timer_add(WAIT, window=context.window) if event.value == "RELEASE" else None
        session.state.dragging, session.state.drawn = True, False
        session.redraw()
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def is_far(self) -> bool:
        """Has the mouse moved enough since the press for this to be a drag?"""
        return max(abs(self.last[0] - self.began[0]), abs(self.last[1] - self.began[1])) >= FAR

    def look(self, context) -> None:
        """Show it on its way, and what it would go on now."""
        if self.carried is None:
            self.carried = carrying.Carried(context, self.item)
        self.over = under(context, *self.last)
        self.carried.moved(context, *self.last, self.over)
        context.window.cursor_modal_set("PAINT_BRUSH" if self.over else "HAND")
        context.workspace.status_text_set(say("Let go to put {} on {}.").format(self.item.name, self.over[0].name) if self.over else
                                          say("Drag {} onto something in the 3D View. Esc to stop.").format(self.item.name))
        session.redraw()

    def modal(self, context, event):
        """Where the mouse is, and whether it's been let go."""
        if event.type == "TIMER" and self.timer is not None:   # (it's over, or it wasn't a press: once the panel has been drawn, if it still is)
            self.ticks += 1
            if session.state.drawn or self.ticks > MOST:
                self.end(context)
                return {"FINISHED"}
            return {"RUNNING_MODAL"}
        if self.done:
            return {"PASS_THROUGH"}
        if event.type in ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE"):   # (in between: those before the last, when several come at once)
            self.last = event.mouse_x, event.mouse_y
            if event.type == "MOUSEMOVE" and (self.carried is not None or self.is_far()):
                self.look(context)
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self.last = event.mouse_x, event.mouse_y
            dragged = self.carried is not None or self.is_far()
            self.put_down(context)
            if dragged:
                self.over = under(context, *self.last)
                self.drop()
            # (it finishes once the panel has been drawn; and a button hears of its own press's end, if it's still there)
            self.done, self.timer = True, self.timer or context.window_manager.event_timer_add(SOON, window=context.window)
            return {"PASS_THROUGH"}
        if event.type in ("ESC", "RIGHTMOUSE", "WINDOW_DEACTIVATE") or event.type == "LEFTMOUSE":
            self.end(context)
            return {"CANCELLED", "PASS_THROUGH"} if event.type == "LEFTMOUSE" else {"CANCELLED"}
        return {"PASS_THROUGH"} if session.state.drawn and (self.carried is None or event.type.startswith("TIMER")) else {"RUNNING_MODAL"}

    def drop(self) -> None:
        """Import it onto what it's over."""
        if self.over is not None and 0 <= self.at < len(session.state.files) and session.state.files[self.at] is self.item:
            if session.state.importing:   # (what it would say of that itself isn't shown, asked from here)
                self.report({"INFO"}, say("Another import is under way. Wait for it, or press Esc to stop it."))
                return
            try:
                bpy.ops.hoard.import_material("INVOKE_DEFAULT", at=self.at, onto=self.over[0].name, slot=self.over[1], asked=True)   # (dropped where you want it: no settings first)
            except RuntimeError as e:   # (it wouldn't, and said why)
                self.report({"ERROR"}, str(e).strip().splitlines()[-1].removeprefix("Error: "))

    def cancel(self, context):
        """Another file was opened, or Blender is closing."""
        self.end(context)

    def end(self, context) -> None:
        """It's over: leave everything as it was."""
        self.put_down(context)
        if self.timer is not None:
            context.window_manager.event_timer_remove(self.timer)
            self.timer = None
        session.state.dragging = False
        session.redraw()

    def put_down(self, context) -> None:
        """Nothing's carried any more: leave the pointer, the status bar and the view as they were."""
        if self.carried is None:
            return
        self.carried.put_down()
        self.carried = None
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)
        session.redraw()


classes = (HOARD_OT_drag_material,)
