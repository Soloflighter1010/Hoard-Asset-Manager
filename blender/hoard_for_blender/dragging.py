"""Dragging a material from Hoard's tab onto a part of something in the 3D View: press on its name, and let go where it goes.

Blender's own panels can only drag what's in the file already. So this follows the mouse from the press on, shows the part it's over,
and once you let go there, imports the material onto that part: the slot of the face you let go over.
"""
import bpy
import gpu
from bpy.props import BoolProperty, IntProperty, IntVectorProperty
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader

from . import importing, session
from .words import say

FAR = 6                          # pixels the mouse moves before a press is a drag
WAIT = 0.05                      # seconds for the end of a press that's over already to come


def under(context, x: int, y: int):
    """What's at a place in a window: (the object, which of its slots), or None. Not through a sidebar that's over the view."""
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
    """The nearest part along the line of sight: (the object, which of its slots)."""
    graph = context.evaluated_depsgraph_get()
    way, start = view3d_utils.region_2d_to_vector_3d(view, seen_by, at), view3d_utils.region_2d_to_origin_3d(view, seen_by, at)
    hit, _where, _facing, face, ob, _place = context.scene.ray_cast(graph, start, way)
    if not hit or ob is None or not importing.takes_materials(ob):
        return None
    seen = ob.evaluated_get(graph).data
    return ob, seen.polygons[face].material_index if ob.type == "MESH" and 0 <= face < len(seen.polygons) else 0


class HOARD_OT_drag_material(bpy.types.Operator):
    """Follow a material from its line to the part it's let go over. It's two in a row: Blender's own button, that was pressed, begins to
    follow the mouse at its first move, and has to hear of the press's end, or it takes the next press for that. So the first of these lets
    it see that move, and the second, put before it, takes the rest and passes on the end."""
    bl_idname = "hoard.drag_material"
    bl_label = "Drag onto a part"
    bl_options = {"INTERNAL"}
    at: IntProperty(options={"HIDDEN", "SKIP_SAVE"}, default=-1)
    moving: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})
    last: IntVectorProperty(size=2, options={"HIDDEN", "SKIP_SAVE"})   # where the mouse was before that move

    def invoke(self, context, event):
        """Only while the mouse button is held: the line can be chosen with the arrow keys too."""
        held = self.moving or event.type == "LEFTMOUSE" and event.value in ("PRESS", "CLICK_DRAG", "DOUBLE_CLICK")
        if not held or not 0 <= self.at < len(session.state.files):
            return {"CANCELLED"}
        self.item, self.began, self.over, self.lit, self.over_with = session.state.files[self.at], (event.mouse_x, event.mouse_y), None, None, None
        self.moved, self.seen, self.late = 0, (event.mouse_x, event.mouse_y), None
        if self.moving:
            session.state.dragging, self.lit = True, bpy.types.SpaceView3D.draw_handler_add(self.outline, (), "WINDOW", "POST_VIEW")
            if event.type == "LEFTMOUSE" and event.value == "RELEASE":   # (let go already, by a quick hand or while Blender was busy: its end is
                self.late = context.window_manager.event_timer_add(WAIT, window=context.window)   # still to come, or that button has had it)
            self.look(context, event)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def look(self, context, event) -> None:
        """What it would go on now."""
        self.over = under(context, event.mouse_x, event.mouse_y)
        context.window.cursor_modal_set("PAINT_BRUSH" if self.over else "STOP")
        context.workspace.status_text_set(say("Let go to put {} on {}.").format(self.item.name, self.over[0].name) if self.over else
                                          say("Drag {} onto something in the 3D View. Esc to stop.").format(self.item.name))
        session.redraw()

    def modal(self, context, event):
        """Where the mouse is, and whether it's been let go."""
        if self.over_with is not None:
            context.window_manager.event_timer_remove(self.over_with)
            return {"FINISHED"}
        ended = event.type == "LEFTMOUSE" and event.value in ("RELEASE", "PRESS") or event.type in ("ESC", "RIGHTMOUSE", "WINDOW_DEACTIVATE")
        missed = self.late is not None and event.type == "TIMER"
        if not self.moving:
            if ended:
                return {"FINISHED", "PASS_THROUGH"}
            if event.type == "MOUSEMOVE" and max(abs(event.mouse_x - self.began[0]), abs(event.mouse_y - self.began[1])) >= FAR:
                self.moved += 1
                if self.moved > 1:
                    bpy.ops.hoard.drag_material("INVOKE_DEFAULT", at=self.at, moving=True, last=self.seen)
                    return {"FINISHED"}
            self.seen = event.mouse_x, event.mouse_y
            return {"PASS_THROUGH"}
        if event.type == "MOUSEMOVE":
            if self.late is None:
                self.look(context, event)
            return {"RUNNING_MODAL"}
        if not ended and not missed:
            return {"RUNNING_MODAL"}
        self.end(context)
        if not missed and (event.type != "LEFTMOUSE" or event.value != "RELEASE"):
            return {"CANCELLED"}
        self.over = under(context, *(self.last if missed else (event.mouse_x, event.mouse_y)))
        self.drop()
        if missed:
            return {"FINISHED"}
        # (Blender passes nothing on from an operator as it finishes: so it does at the next turn)
        self.over_with = context.window_manager.event_timer_add(0.01, window=context.window)
        return {"PASS_THROUGH"}

    def drop(self) -> None:
        """Import it onto what it's over."""
        if self.over is not None and 0 <= self.at < len(session.state.files) and session.state.files[self.at] is self.item:
            if session.state.importing:   # (what it would say of that itself isn't shown, asked from here)
                self.report({"INFO"}, say("Another import is under way. Wait for it, or press Esc to stop it."))
                return
            try:
                bpy.ops.hoard.import_material("INVOKE_DEFAULT", at=self.at, onto=self.over[0].name, slot=self.over[1])
            except RuntimeError as e:   # (it wouldn't, and said why)
                self.report({"ERROR"}, str(e).strip().splitlines()[-1].removeprefix("Error: "))

    def cancel(self, context):
        """Another file was opened, or Blender is closing."""
        if self.moving:
            self.end(context)

    def end(self, context) -> None:
        """Leave the pointer, the status bar and the view as they were."""
        if self.lit is not None:
            bpy.types.SpaceView3D.draw_handler_remove(self.lit, "WINDOW")
            self.lit = None
        if self.late is not None:
            context.window_manager.event_timer_remove(self.late)
            self.late = None
        session.state.dragging = False
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)
        session.redraw()

    def outline(self) -> None:
        """The box round the part it would go on."""
        if self.over is None:
            return
        try:
            ob = self.over[0]
            corners = [ob.matrix_world @ type(ob.location)(c) for c in ob.bound_box]
        except ReferenceError:
            return
        edges = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
        shader = gpu.shader.from_builtin("UNIFORM_COLOR")
        shader.bind()
        shader.uniform_float("color", (1.0, 0.75, 0.15, 1.0))
        gpu.state.line_width_set(2.0)
        batch_for_shader(shader, "LINES", {"pos": [tuple(corners[n]) for edge in edges for n in edge]}).draw(shader)
        gpu.state.line_width_set(1.0)


classes = (HOARD_OT_drag_material,)
