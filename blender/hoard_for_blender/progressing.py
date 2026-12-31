"""How far an import has got, where it can't be missed: Hoard's mascot being built as an avatar (mascot.py) over every 3D View and at the top of the
Hoard tab (panel.py), and the status bar's words. One for the whole import, from reading it to its last texture, that never goes back; and it comes to
life when it's all there.
"""
from __future__ import annotations

import time

import blf
import bpy
import gpu
import numpy
from gpu_extras.batch import batch_for_shader

from . import mascot, session
from .carrying import _measured, _rounded, shortened
from .words import say

WIDE, TALL, PAD, BUILT = 440, 138, 14, 122   # of its card, the room inside its edge, and the mascot's side, before Blender's own scale
GOLD, CARD, QUIET = (0.95, 0.70, 0.18), (0.17, 0.17, 0.18), (0.78, 0.78, 0.78)
FADES = 0.35                                 # seconds that it takes to go
KEPT, SIDE = "built", 192                    # the tab's picture of it, and how many dots across


class Bar:
    """One import's: name (what's coming in), said (what's being done now), part (how much of all of it is done, 0 to 1), waits (Blender is
    held until it's over, but for Esc), and stopped (Stop has been pressed)."""

    def __init__(self, name: str):
        """Show it, until over()."""
        leave()   # (the one before may still be waving)
        self.name, self.said, self.part, self.waits, self.stopped, self.told = name, say("Reading it"), 0.0, False, False, False
        self.lives, self.asked, self.held = None, 0.0, {}   # since when it's been alive, when it was to be, and its picture (_picture())
        self.lighter = None                                 # does this Blender show a picture's colours lighter than they are? (_made_lighter())
        self.drawn = bpy.types.SpaceView3D.draw_handler_add(self.draw, (), "WINDOW", "POST_PIXEL")
        self.at(self.said, 0.0)

    def at(self, said: str | None, part: float, waits: bool = False) -> None:
        """Where it's got to now. said: None leaves what it says."""
        shown = self.said, self.percent, self.waits
        self.said, self.part, self.waits = said or self.said, min(max(part, self.part), 1.0), waits
        if shown == (self.said, self.percent, self.waits) and self.told:   # (drawing a big scene again takes a while)
            return
        if shown[1] != self.percent or not self.told:
            _keep(self.part)
        self.told = True
        bpy.context.workspace.status_text_set(f"Hoard: {self.said} ({self.percent}%). " + say("Esc to stop."))
        session.redraw()

    @property
    def percent(self) -> int:
        """How much of it is done, in words."""
        return int(self.part * 100)

    def over(self, done: bool = False) -> None:
        """It's all there (done), so it comes to life, for a moment; or it's been stopped: take it away."""
        if self.drawn is None or self.asked:
            return
        for workspace in bpy.data.workspaces:   # (you can have gone to another since it began)
            workspace.status_text_set(None)
        if not done or bpy.app.background:
            self.gone()
            return
        self.part, self.asked, session.state.alive = 1.0, time.monotonic(), self
        bpy.app.timers.register(_living, first_interval=0.0, persistent=True)

    def gone(self) -> None:
        """Take it away."""
        if self.drawn is not None:
            bpy.types.SpaceView3D.draw_handler_remove(self.drawn, "WINDOW")
            self.drawn = None
            self.held.clear()
            session.redraw()

    def draw(self) -> None:
        """In one 3D View: a card near its bottom, in the middle."""
        region, big = bpy.context.region, bpy.context.preferences.system.ui_scale or 1.0
        wide = min(WIDE * big, region.width - 2 * PAD * big)
        if wide < 120 * big or region.height < (TALL + 2 * PAD) * big:   # (too small a view for it)
            return
        if self.asked and self.lives is None:   # (from when it's first seen: a big scene takes a while to draw)
            self.lives = time.monotonic()
        alive = time.monotonic() - self.lives if self.asked else None
        clear = 1.0 if alive is None else min(max((mascot.LASTS + FADES - alive) / FADES, 0.0), 1.0)
        tall, pad = TALL * big, PAD * big
        side = min(BUILT * big, wide - 2 * pad)
        x, y = round((region.width - wide) / 2), round(max(region.height * 0.08, pad))
        gpu.state.blend_set("ALPHA")
        _rounded(x - big, y - big, wide + 2 * big, tall + 2 * big, 9 * big, (*GOLD, clear))
        _rounded(x, y, wide, tall, 8 * big, (*CARD, clear))
        if self.lighter is None:
            self.lighter = _made_lighter(x + wide / 2, y + tall / 2)
            _rounded(x, y, wide, tall, 8 * big, (*CARD, 1.0))
        self._picture(x + pad, y + (tall - side) / 2, round(side), alive, clear)
        left = x + pad + side + 14 * big
        room = x + wide - pad - left
        words = [(say("Importing {}").format(self.name), 14, 96, (1.0, 1.0, 1.0)), (f"{self.percent}%", 30, 56, GOLD), (self.said, 11, 34, QUIET), (say("Esc to stop."), 11, 16, QUIET)]
        for text, size, up, colour in words if alive is None else [(self.name, 14, 74, (1.0, 1.0, 1.0)), (f"{self.percent}%", 30, 34, GOLD)]:
            if room < 40 * big:   # (only it, in a narrow view)
                break
            blf.size(0, size * big)
            blf.color(0, *colour, clear)
            blf.position(0, left, y + up * big, 0)
            blf.draw(0, shortened(text, room, lambda t, s=size: _measured(t, s * big)))
        gpu.state.blend_set("NONE")

    def _picture(self, x: float, y: float, side: int, alive: float | None, clear: float) -> None:
        """The mascot, as it is by now."""
        when = side, self.percent, alive if alive is None else round(alive * 30)
        if when not in self.held:
            dots = mascot.picture(self.part, side, alive)
            dots[..., 3] *= clear
            if self.lighter:
                colours = dots[..., :3]
                dots[..., :3] = numpy.where(colours <= 0.04045, colours / 12.92, ((colours + 0.055) / 1.055) ** 2.4)
            self.held = {when: _texture(dots)}
        _shown(self.held[when], x, y, side)


def _texture(dots):
    """A picture (as many dots across as up), as the graphics card has them."""
    return gpu.types.GPUTexture((dots.shape[1], dots.shape[0]), format="RGBA16F", data=gpu.types.Buffer("FLOAT", dots.size, dots.astype(numpy.float32).ravel()))


def _shown(texture, x: float, y: float, side: float) -> None:
    """Draw one."""
    corners = {"pos": ((x, y), (x + side, y), (x + side, y + side), (x, y + side)), "texCoord": ((0, 0), (1, 0), (1, 1), (0, 1))}
    shader = gpu.shader.from_builtin("IMAGE")
    shader.bind()
    shader.uniform_sampler("image", texture)
    batch_for_shader(shader, "TRIS", corners, indices=((0, 1, 2), (0, 2, 3))).draw(shader)


def _made_lighter(x: float, y: float) -> bool:
    """Does Blender take a picture's colours for light, and so show them lighter than they are, as older ones do? It draws a grey one there, and looks."""
    try:
        _shown(_texture(numpy.full((4, 4, 4), (0.5, 0.5, 0.5, 1.0), numpy.float32)), round(x) - 4, round(y) - 4, 8)
        left, low = gpu.state.viewport_get()[:2]
        seen = gpu.state.active_framebuffer_get().read_color(left + round(x), low + round(y), 1, 1, 4, 0, "FLOAT").to_list()
        while isinstance(seen[0], list):
            seen = seen[0]
        return seen[0] > 0.6
    except (RuntimeError, ValueError, TypeError, SystemError, AttributeError):
        return bpy.app.version < (5, 0, 0)


def _living() -> float | None:
    """While it's alive: draw it again and again. Returns how soon to be called again; None once it's gone."""
    bar = session.state.alive
    if bar is None:
        return None
    now = time.monotonic()
    if now - (bar.lives or bar.asked + 3.0) > mascot.LASTS + FADES:   # (or nobody sees it)
        leave()
        return None
    session.redraw()
    return 0.04


def leave() -> None:
    """The one that's alive, if there is one, goes."""
    if session.state.alive is not None:
        session.state.alive.gone()
        session.state.alive = None


def _keep(part: float) -> None:
    """Draw the tab's picture of it."""
    pictures = session.state.pictures
    if pictures is not None:
        held = pictures.get(KEPT) or pictures.new(KEPT)
        held.image_size = SIDE, SIDE
        held.image_pixels_float.foreach_set(mascot.picture(part, SIDE, behind=CARD).ravel())


def icon() -> int:
    """The tab's picture of it, as Blender's layouts take one; 0 when there's none."""
    held = session.state.pictures.get(KEPT) if session.state.pictures is not None else None
    return held.icon_id if held is not None else 0
