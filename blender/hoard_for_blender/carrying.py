"""What's seen while a material is dragged onto a part (dragging.py): a card with its picture and name, that goes along with the pointer from
the Hoard tab into the 3D View, and the faces it would go on, lit up.
"""
from __future__ import annotations

from contextlib import contextmanager

import blf
import bpy
import gpu
import numpy
from gpu_extras.batch import batch_for_shader

from . import seeing, session
from .words import say

LIGHT = (0.30, 0.86, 1.0)        # (not the orange that Blender shows what's selected in)
QUIET = (0.62, 0.62, 0.62)
REGIONS = ("WINDOW", "UI", "TOOLS", "HEADER", "TOOL_HEADER")   # what a 3D View is made of: the card is drawn in each, and so runs across them
MOST = 2_000_000                 # triangles lit up: a part of more has a box round it instead
AWAY, PAD, PICTURE, WORDS = 16, 8, 44, 280   # of the card: from the pointer, inside its edge, its picture's side, and its words' widest


class Carried:
    """A material on its way from its line to a part."""

    def __init__(self, context, item):
        """Show it, until it's put down."""
        self.item, self.window, self.at, self.over, self.lit, self.batches, self.picture = item, context.window.as_pointer(), None, None, None, None, None
        self.room, self.does = (0, 0, 0, 0), _said(None)
        add = bpy.types.SpaceView3D.draw_handler_add
        self.drawn = [(add(self.part, (), "WINDOW", "POST_VIEW"), "WINDOW"), *((add(self.card, (), r, "POST_PIXEL"), r) for r in REGIONS)]

    def put_down(self) -> None:
        """It's been let go of."""
        for held, region in self.drawn:
            bpy.types.SpaceView3D.draw_handler_remove(held, region)
        self.drawn = []

    def moved(self, context, x: int, y: int, over) -> None:
        """Where the pointer is now, and what's under it: (the object, which of its slots, where it stands), or None."""
        for area in context.window.screen.areas:   # (outside every 3D View, the card stays at the edge of the last)
            if area.type == "VIEW_3D" and (self.at is None or area.x <= x < area.x + area.width and area.y <= y < area.y + area.height):
                self.room = (area.x, area.y, area.x + area.width, area.y + area.height)
        self.at = (x, y)
        if (over and over[:2]) != (self.over and self.over[:2]) or over and over[2] != self.over[2]:
            self.lit, self.batches = over and (faces(context, *over) or (None, _box(over[0], over[2]))), None
            self.does = _said(over)
        self.over = over

    # ---- drawn in the 3D View
    def part(self) -> None:
        """The faces it would go on; or a box round the object, when there are none to show."""
        if self.over is None or bpy.context.window.as_pointer() != self.window:
            return
        if self.batches is None:
            triangles, lines = self.lit
            self.batches = (batch_for_shader(gpu.shader.from_builtin("UNIFORM_COLOR"), "TRIS", {"pos": triangles}) if triangles is not None else None,
                            batch_for_shader(gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR"), "LINES", {"pos": lines}) if len(lines) else None)
        fill, edge = self.batches
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("LESS_EQUAL")
        if fill is not None:
            with _nearer(0.003):
                _coloured("UNIFORM_COLOR", (*LIGHT, 0.45), fill)
        if edge is not None:
            big = bpy.context.preferences.system.ui_scale or 1.0
            for near, wide, colour in ((0.006, 4.5, (0.02, 0.05, 0.08, 1.0)), (0.007, 2.2, (*LIGHT, 1.0))):   # (dark round it: it's seen on any colour)
                with _nearer(near):
                    _coloured("POLYLINE_UNIFORM_COLOR", colour, edge, viewportSize=gpu.state.viewport_get()[2:], lineWidth=wide * big)
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")

    def card(self) -> None:
        """Its picture and name, and where it would go, beside the pointer."""
        context = bpy.context
        if self.at is None or context.window.as_pointer() != self.window:
            return
        big, over = context.preferences.system.ui_scale or 1.0, self.over is not None
        words = []
        for text, size in ((self.item.name.removesuffix(".mat"), 13), (self.does, 11)):
            blf.size(0, size * big)
            words.append((size, shortened(text, WORDS * big, lambda t: blf.dimensions(0, t)[0])))
        wide = max(_measured(text, size * big) for size, text in words) + (PAD * 3.5 + PICTURE) * big
        tall = (PAD * 2 + PICTURE) * big
        x, y = beside(self.at, (wide, tall), self.room, AWAY * big)
        x, y = round(x) - context.region.x, round(y) - context.region.y
        gpu.state.blend_set("ALPHA")
        edge = 2 * big if over else big
        _rounded(x - edge, y - edge, wide + 2 * edge, tall + 2 * edge, 7 * big + edge, (*(LIGHT if over else (0.40, 0.40, 0.40)), 1.0))
        _rounded(x, y, wide, tall, 7 * big, (0.10, 0.10, 0.11, 1.0))
        self._picture(x + PAD * big, y + PAD * big, PICTURE * big)
        left = x + (PAD * 2 + PICTURE) * big
        for (size, text), up, colour in zip(words, (0.58, 0.20), ((1.0, 1.0, 1.0), LIGHT if over else QUIET)):
            blf.size(0, size * big)
            blf.color(0, *colour, 1.0)
            blf.position(0, left, y + tall * up, 0)
            blf.draw(0, text)
        gpu.state.blend_set("NONE")

    def _picture(self, x: float, y: float, side: float) -> None:
        """The picture its line has; a plain ball when there's none."""
        if self.picture is None:
            made = dotted(self.item, round(side))
            self.picture = made is not None and batch_for_shader(gpu.shader.from_builtin("SMOOTH_COLOR"), "TRIS", {"pos": made[0], "color": made[1]}, indices=made[2])
        if not self.picture:
            _rounded(x + side * 0.1, y + side * 0.1, side * 0.8, side * 0.8, side * 0.4, (0.55, 0.55, 0.57, 1.0))
            _rounded(x + side * 0.26, y + side * 0.52, side * 0.26, side * 0.22, side * 0.11, (0.85, 0.85, 0.87, 1.0))
            return
        with gpu.matrix.push_pop():
            gpu.matrix.translate((x, y))
            self.picture.draw(gpu.shader.from_builtin("SMOOTH_COLOR"))


# ----------------------------------------------------------------------------- what's worked out

def faces(context, ob, slot: int, place):
    """The faces of a part that a material would go on: (their triangles' corners, the lines round them), in the world. None
    when it isn't made of faces, or of too many."""
    seen = ob.evaluated_get(context.evaluated_depsgraph_get()).data if ob.type == "MESH" else None
    if seen is None or not len(seen.polygons):
        return None

    def read(many, what: str, each: int = 1, kind=numpy.int32):
        """One thing of every one of these."""
        out = numpy.empty(len(many) * each, kind)
        many.foreach_get(what, out)
        return out.reshape(-1, each) if each > 1 else out

    seen.calc_loop_triangles()
    if len(seen.loop_triangles) > MOST:
        return None
    mine = read(seen.polygons, "material_index") == slot
    stands = numpy.array(place, numpy.float32)
    points = read(seen.vertices, "co", 3, numpy.float32) @ stands[:3, :3].T + stands[:3, 3]
    corners = read(seen.loop_triangles, "vertices", 3)[mine[read(seen.loop_triangles, "polygon_index")]]
    if not len(corners):
        return None
    around, times = numpy.unique(read(seen.loops, "edge_index")[numpy.repeat(mine, read(seen.polygons, "loop_total"))], return_counts=True)
    lines = read(seen.edges, "vertices", 2)[around[times == 1]]   # (an edge of one of them only is where they end)
    return points[corners].reshape(-1, 3), points[lines].reshape(-1, 3)


def _said(over) -> str:
    """What letting go there would do."""
    if over is None:
        return say("Drag it onto something in the 3D View")
    ob, slot = over[:2]
    held = ob.material_slots[min(slot, len(ob.material_slots) - 1)].material if len(ob.material_slots) > 1 else None
    return say("Let go to put it on {}").format(f"{ob.name} \u00b7 {held.name}" if held else ob.name)


def _box(ob, place) -> list[tuple]:
    """The lines of a box round an object."""
    corners = [tuple(place @ type(ob.location)(c)) for c in ob.bound_box]
    return [corners[n] for edge in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)) for n in edge]


def beside(at: tuple, size: tuple, room: tuple, away: float) -> tuple[float, float]:
    """Where a card of this size goes (its lower left corner): under the pointer and to its right; on its other side where there isn't room for
    that; and never out of the room there is: (left, bottom, right, top)."""
    x = at[0] + away if at[0] + away + size[0] <= room[2] else at[0] - away - size[0]
    y = at[1] - away - size[1] if at[1] - away - size[1] >= room[1] else at[1] + away
    return max(min(x, room[2] - size[0]), room[0]), max(min(y, room[3] - size[1]), room[1])


def shortened(text: str, room: float, measured) -> str:
    """This text, cut short with an ellipsis where it's wider than the room for it."""
    if measured(text) <= room:
        return text
    fits, over = 0, len(text)
    while over - fits > 1:
        half = (fits + over) // 2
        fits, over = (half, over) if measured(text[:half].rstrip() + "\u2026") <= room else (fits, half)
    return text[:fits].rstrip() + "\u2026"


def dotted(item, side: int):
    """The picture its line has, as points of colour this many across and up: (where they are, their colours, the triangles between them); None
    when it has none. (Drawn as the rest of the card is: what Blender does with an image's colours isn't the same in each version.)"""
    held = session.state.pictures.get(seeing.key(item)) if session.state.pictures is not None else None
    wide, tall = held.image_size if held is not None else (0, 0)
    if not wide * tall:
        return None
    dots = numpy.empty(wide * tall * 4, numpy.float32)
    held.image_pixels_float.foreach_get(dots)
    across, up = (((numpy.arange(side * 3) + 0.5) * n / (side * 3)).astype(numpy.int32) for n in (wide, tall))   # (nine of its own to each)
    seen = dots.reshape(tall, wide, 4)[up][:, across].reshape(side, 3, side, 3, 4).mean((1, 3)).reshape(-1, 4)
    seen[:, :3] /= numpy.maximum(seen[:, 3:], 1e-6)   # (what's see-through is darker in it)
    y, x = numpy.divmod(numpy.arange(side * side, dtype=numpy.int32), side)
    first = numpy.arange(side * side, dtype=numpy.int32).reshape(side, side)[:-1, :-1].reshape(-1)
    return numpy.stack((x + 0.5, y + 0.5), 1).astype(numpy.float32), seen.clip(0, 1), \
        numpy.concatenate((numpy.stack((first, first + 1, first + side + 1), 1), numpy.stack((first, first + side + 1, first + side), 1)))


# ----------------------------------------------------------------------------- drawing

def _measured(text: str, size: float) -> float:
    """How wide a text is."""
    blf.size(0, size)
    return blf.dimensions(0, text)[0]


@contextmanager
def _nearer(share: float):
    """What's drawn meanwhile is this share of the way nearer to you, where it's seen: in front of the very faces it's on."""
    seen_by = bpy.context.region_data
    back = seen_by.view_matrix.inverted()
    with gpu.matrix.push_pop():
        if seen_by.is_perspective:
            gpu.matrix.translate(back.translation * share)
            gpu.matrix.scale_uniform(1 - share)
        else:
            gpu.matrix.translate(back.col[2].xyz * seen_by.view_distance * share)
        yield


def _coloured(name: str, colour: tuple, batch, **more) -> None:
    """Draw this in one colour."""
    shader = gpu.shader.from_builtin(name)
    shader.bind()
    shader.uniform_float("color", colour)
    for what, value in more.items():
        shader.uniform_float(what, value)
    batch.draw(shader)


def _around(x: float, y: float, wide: float, tall: float, corner: float) -> list:
    """The points round a rectangle with round corners."""
    corner = min(corner, wide / 2, tall / 2)
    turn = numpy.linspace(0, numpy.pi / 2, 9)
    return [(float(cx + corner * numpy.cos(a + q * numpy.pi / 2)), float(cy + corner * numpy.sin(a + q * numpy.pi / 2)))
            for q, (cx, cy) in enumerate(((x + wide - corner, y + tall - corner), (x + corner, y + tall - corner), (x + corner, y + corner), (x + wide - corner, y + corner)))
            for a in turn]


def _rounded(x: float, y: float, wide: float, tall: float, corner: float, colour: tuple) -> None:
    """A rectangle with round corners."""
    edge = _around(x, y, wide, tall, corner)
    _coloured("UNIFORM_COLOR", colour, batch_for_shader(gpu.shader.from_builtin("UNIFORM_COLOR"), "TRIS", {"pos": [(x + wide / 2, y + tall / 2), *edge]},
                                                        indices=[(0, n + 1, (n + 1) % len(edge) + 1) for n in range(len(edge))]))


def _edging(x: float, y: float, wide: float, tall: float, corner: float, thick: float) -> tuple:
    """(the points, the triangles) of an edge that thick round such a rectangle, with nothing of it under that: it would show through one that fades."""
    inside, outside = _around(x, y, wide, tall, corner), _around(x - thick, y - thick, wide + 2 * thick, tall + 2 * thick, corner + thick)
    many = len(inside)
    return [*inside, *outside], [t for n in range(many) for k in ((n + 1) % many,) for t in ((n, many + n, many + k), (n, many + k, k))]


def _edged(x: float, y: float, wide: float, tall: float, corner: float, thick: float, colour: tuple) -> None:
    """An edge round a rectangle with round corners."""
    points, triangles = _edging(x, y, wide, tall, corner, thick)
    _coloured("UNIFORM_COLOR", colour, batch_for_shader(gpu.shader.from_builtin("UNIFORM_COLOR"), "TRIS", {"pos": points}, indices=triangles))
