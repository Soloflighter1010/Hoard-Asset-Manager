"""How far an import has got, where it can't be missed: a bar over every 3D View, one at the top of the Hoard tab (panel.py), and the status
bar's words. One bar for the whole import, from reading it to its last texture, that never goes back.
"""
from __future__ import annotations

import blf
import bpy
import gpu

from . import session
from .carrying import _measured, _rounded, shortened
from .words import say

WIDE, TALL, PAD = 440, 84, 16    # of the bar's card, and the room inside its edge, before Blender's own scale
FILLED, EMPTY = (0.95, 0.70, 0.18), (0.24, 0.24, 0.25)   # (Hoard's gold)


class Bar:
    """One import's: name (what's coming in), said (what's being done now), part (how much of all of it is done, 0 to 1), waits (Blender is
    held until it's over, but for Esc), and stopped (Stop has been pressed)."""

    def __init__(self, name: str):
        """Show it, until over()."""
        self.name, self.said, self.part, self.waits, self.stopped, self.told = name, say("Reading it"), 0.0, False, False, False
        self.drawn = bpy.types.SpaceView3D.draw_handler_add(self.draw, (), "WINDOW", "POST_PIXEL")
        self.at(self.said, 0.0)

    def at(self, said: str | None, part: float, waits: bool = False) -> None:
        """Where it's got to now. said: None leaves what it says."""
        shown = self.said, self.percent, self.waits
        self.said, self.part, self.waits = said or self.said, min(max(part, self.part), 1.0), waits
        if shown == (self.said, self.percent, self.waits) and self.told:   # (drawing a big scene again takes a while)
            return
        self.told = True
        bpy.context.workspace.status_text_set(f"Hoard: {self.said} ({self.percent}%). " + say("Esc to stop."))
        session.redraw()

    @property
    def percent(self) -> int:
        """How much of it is done, in words."""
        return int(self.part * 100)

    def over(self) -> None:
        """It's done, or it's been stopped: take it away."""
        if self.drawn is not None:
            bpy.types.SpaceView3D.draw_handler_remove(self.drawn, "WINDOW")
            self.drawn = None
            for workspace in bpy.data.workspaces:   # (you can have gone to another since it began)
                workspace.status_text_set(None)
            session.redraw()

    def draw(self) -> None:
        """In one 3D View: a card near its bottom, in the middle."""
        region, big = bpy.context.region, bpy.context.preferences.system.ui_scale or 1.0
        wide = min(WIDE * big, region.width - 2 * PAD * big)
        if wide < 120 * big or region.height < (TALL + 2 * PAD) * big:   # (too small a view for it)
            return
        tall, pad = TALL * big, PAD * big
        x, y = round((region.width - wide) / 2), round(max(region.height * 0.08, pad))
        gpu.state.blend_set("ALPHA")
        _rounded(x - big, y - big, wide + 2 * big, tall + 2 * big, 9 * big, (*FILLED, 1.0))
        _rounded(x, y, wide, tall, 8 * big, (0.10, 0.10, 0.11, 1.0))
        room = wide - 2 * pad
        many = f"{self.percent}%"
        for text, size, up, colour, at in ((say("Importing {}").format(self.name), 14, 58, (1.0, 1.0, 1.0), "LEFT"), (many, 14, 58, FILLED, "RIGHT"),
                                           (self.said, 11, 12, (0.78, 0.78, 0.78), "LEFT"), (say("Esc to stop."), 11, 12, (0.78, 0.78, 0.78), "RIGHT")):
            held = _measured(text, size * big)
            if at == "LEFT":
                beside = _measured(many if size == 14 else say("Esc to stop."), size * big) + 12 * big
                text = shortened(text, room - beside, lambda t, s=size: _measured(t, s * big))
            blf.size(0, size * big)
            blf.color(0, *colour, 1.0)
            blf.position(0, x + pad if at == "LEFT" else x + wide - pad - held, y + up * big, 0)
            blf.draw(0, text)
        thick = 12 * big
        _rounded(x + pad, y + 34 * big, room, thick, thick / 2, (*EMPTY, 1.0))
        if self.part > 0:
            _rounded(x + pad, y + 34 * big, max(room * self.part, thick), thick, thick / 2, (*FILLED, 1.0))
        gpu.state.blend_set("NONE")
