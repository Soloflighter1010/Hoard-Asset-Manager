"""Hoard's mascot, being built as an avatar while an import is under way (progressing.py): hollow and grey, then with a little armature inside it,
then coloured in, and once it's all there it comes to life. It's drawn here, by hand, as hoard/web/mascot.js has it: a picture for each step of the way.
"""
from __future__ import annotations

import math

import numpy

LEFT, TOP, ACROSS = -52.0, -53.0, 104.0   # what of the drawing is in the picture. (It counts down, as hoard/web/mascot.js does.)
GOLD, DARK, BONE, INK = (240, 180, 41), (33, 28, 24), (244, 237, 227), (42, 29, 0)   # its box, that one's outline, its arms and legs, and its face
CHEEK, SPARK, SHADOW = (255, 98, 89), (255, 248, 230), (0, 0, 0)
GREY, PALE, DIM, NEW = (128, 128, 130), (214, 216, 220), (160, 163, 170), (255, 150, 40)   # hollow; a bone, its other side, and the one being made
SIDE, ROUND, EDGE = 30.0, 15.3, 4.3       # half its box, how round that is, and half its outline
ARMATURE, COLOURED = 0.40, 0.98           # how far an import has got once its bones are all there, and once it's all coloured in
LASTS = 2.0                               # seconds that it's alive for, before it goes

# Its bones, a pair at a time: (from, to), and how wide
BONES = ((((0, 23), (0, 10)), 3.4), (((0, 10), (0, -5)), 3.4), (((0, -5), (0, -21)), 3.0), (((2, -1), (15, 0)), 2.2), (((15, 0), (28, 4)), 2.2), (((28, 4), (41, 15)), 1.5),
         (((2, 23), (11, 27)), 2.0), (((11, 27), (11, 43.5)), 1.5), (((11, 43.5), (17.5, 44)), 1.3))


class _Paper:
    """A picture being drawn on: side by side dots, see-through to begin with."""

    def __init__(self, side: int):
        self.side, self.big = side, side / ACROSS
        at = (numpy.arange(side, dtype=numpy.float32) + 0.5) / self.big
        self.x, self.y = numpy.meshgrid(at + LEFT, at + TOP)
        self.dots = numpy.zeros((side, side, 4), numpy.float32)   # (its colours as they're seen through it)
        self.up, self.squash, self.low = 0.0, 1.0, 0.0

    def lift(self, up: float, squash: float, low: float) -> None:
        """What's drawn from now on is that much higher, and so many times as tall, from there up."""
        self.up, self.squash, self.low = up, squash, low
        self.y = (self.y + up - low) / squash + low

    def near(self, points, room: float) -> tuple:
        """The part of it that's no further than that from some places."""
        (left, top), (right, low) = numpy.min(points, axis=0) - room, numpy.max(points, axis=0) + room
        top, low = ((v - self.low) * self.squash + self.low - self.up for v in (top, low))
        cut = lambda v, begins: min(max(int((v - begins) * self.big), 0), self.side)   # noqa: E731
        return slice(cut(top, TOP), cut(low, TOP) + 1), slice(cut(left, LEFT), cut(right, LEFT) + 1)

    def paint(self, far, colour: tuple, much=1.0, where: tuple = (slice(None), slice(None))) -> None:
        """Colour in what's no further than 0 from a shape (far: how far each dot is from it), with a soft edge. much: how little can be seen through it."""
        over = numpy.clip(0.5 - far * self.big, 0.0, 1.0) * much
        held = self.dots[where]
        held *= (1.0 - over)[..., None]
        held += over[..., None] * numpy.array((*(c / 255 for c in colour), 1.0), numpy.float32)

    def line(self, points, half: float):
        """(how far each dot is from the edge of a line with round ends, the part of the picture that is about)."""
        points = numpy.asarray(points, numpy.float32)
        where = self.near(points, half + 2 / self.big)
        x, y = self.x[where], self.y[where]
        far = numpy.full(x.shape, 1e9, numpy.float32)
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            wide, tall = bx - ax, by - ay
            on = numpy.clip(((x - ax) * wide + (y - ay) * tall) / max(wide * wide + tall * tall, 1e-9), 0.0, 1.0)
            far = numpy.minimum(far, (x - ax - on * wide) ** 2 + (y - ay - on * tall) ** 2)
        return numpy.sqrt(far) - half, where

    def shape(self, points):
        """(how far each dot is from the edge of a shape with straight sides, less than 0 inside, the part of the picture that is about)."""
        points = [*points, points[0]]
        far, where = self.line(points, 0.0)
        x, y, inside = self.x[where], self.y[where], numpy.zeros(far.shape, bool)
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            if ay != by:
                inside ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
        return numpy.where(inside, -far, far), where

    def box(self, half: float, corner: float):
        """How far each dot is from the edge of its box."""
        x, y = numpy.abs(self.x) - half + corner, numpy.abs(self.y) - half + corner
        return numpy.hypot(numpy.maximum(x, 0), numpy.maximum(y, 0)) + numpy.minimum(numpy.maximum(x, y), 0) - corner

    def done(self):
        """The picture: from its lowest row up, as Blender has them."""
        clear = self.dots[..., 3:]
        self.dots[..., :3] /= numpy.maximum(clear, 1e-6)
        return self.dots[::-1]


def picture(part: float, side: int, alive: float | None = None, behind: tuple | None = None):
    """It, once that much of an import is done (0 to 1): an array of (side, side, 4). alive: how many seconds ago it was all done. behind: the colour of
    a card that it's on."""
    paper = _Paper(side)
    if behind is not None:
        paper.dots[:] = *behind, 1.0
    t = alive if alive is not None else -1.0
    done = min(max((part - ARMATURE) / (COLOURED - ARMATURE), 0.0), 1.0) if t < 0 else 1.0
    level = 48.0 - 86.0 * done                                     # (what's lower than that has its colours)
    up, squash = _hop(t)
    paper.paint((numpy.hypot(paper.x / 22, (paper.y - 47) / 3.4) - 1) * 3.4, SHADOW, 0.35 * (1 - up / 14))
    paper.lift(up, squash, 46.0)                                   # (from its feet)
    under = numpy.clip((paper.y - level) / 6, 0.0, 1.0)            # (how much each dot has of them)

    waves = _wave(t)
    limbs = [[(-11, 28), (-11, 44), (-17, 44)], [(11, 28), (11, 44), (17, 44)], [(-28, 4), (-41, 15)], [(28, 4), waves]]
    hands = [(-41, 15), waves]
    box = paper.box(SIDE, ROUND)
    outside = numpy.clip((box - EDGE) * paper.big + 0.5, 0.0, 1.0)   # (they're behind it)
    limb = numpy.full(paper.x.shape, 1e9, numpy.float32)
    for points, half in [(points, 1.8) for points in limbs] + [([at, at], 3.8) for at in hands]:
        far, where = paper.line(points, half)
        limb[where] = numpy.minimum(limb[where], far)
    paper.paint(numpy.abs(limb + 0.6) - 0.6, GREY, (1 - under) * (box > 0))
    paper.paint(limb, BONE, under * outside)
    paper.paint(numpy.abs(box) - 1.1, GREY, 1 - under)
    if done < 1:
        far, where = paper.line([(-SIDE, -12), (SIDE, -12)], 0.7)   # (where its lid is)
        paper.paint(far, GREY, (1 - under[where]) * 0.8 * (box[where] < 0), where)
        _bones(paper, min(max(part / ARMATURE, 0.0), 1.0), under)
        _scribble(paper, level, box)
    paper.paint(box, GOLD, numpy.clip((paper.y - level - 6) / 12, 0.0, 1.0) if done < 1 else 1.0)
    paper.paint(numpy.abs(box) - EDGE, DARK, under)
    _face(paper, level, t)
    return paper.done()


def _hop(t: float) -> tuple:
    """How high it is, and how tall it is by then, so long after it came to life: it gathers itself, and hops for joy, twice."""
    for begins, lasts, high in ((0.25, 0.42, 7.0), (0.72, 0.30, 3.5)):
        if begins <= t <= begins + lasts:
            return high * math.sin(math.pi * (t - begins) / lasts), 1.03
    near = min(abs(t - at) for at in (0.18, 0.69, 1.04))           # (before one, and as it lands)
    return 0.0, 1.0 - 0.07 * max(1 - near / 0.09, 0.0) if t >= 0 else 1.0


def _wave(t: float) -> tuple:
    """Where its hand is: at its side, or waving."""
    raised = min(max((t - 0.45) / 0.2, 0.0), 1.0) * min(max((LASTS - t) / 0.2, 0.0), 1.0) if t >= 0 else 0.0
    turn = math.radians(40.2 - raised * (88 + 20 * math.sin((t - 0.6) * 13)))
    return 28 + 17.03 * math.cos(turn), 4 + 17.03 * math.sin(turn)


def _bones(paper: _Paper, part: float, under) -> None:
    """As much of its armature as there is: each grows from where it begins, as you'd pull one out in Blender, and is orange until the next one does."""
    at = part * len(BONES)
    for n, ((begins, ends), wide) in enumerate(BONES):
        grown = min(at - n, 1.0)
        if grown <= 0:
            return
        new = min(max(at - n - 1, 0.0), 1.0) if part < 1 else 1.0   # (0: it's the newest)
        for flip in (1, -1) if begins[0] or ends[0] else (1,):
            a = numpy.array((begins[0] * flip, begins[1]), float)
            b = a + (numpy.array((ends[0] * flip, ends[1]), float) - a) * (0.15 + 0.85 * grown)
            way = (b - a) / max(float(numpy.hypot(*(b - a))), 1e-6)
            side, thick = numpy.array((-way[1], way[0])) * wide, a + (b - a) * 0.18
            for points, colour in (((a, thick + side, b), PALE), ((a, thick - side, b), DIM)):
                far, where = paper.shape(points)
                paper.paint(far - 0.25, tuple(c * new + o * (1 - new) for c, o in zip(colour, NEW)), 1 - under[where], where)
            for end in (a, b):
                far, where = paper.line((end, end), wide * 0.42)
                paper.paint(far, PALE if new >= 0.5 else NEW, 1 - under[where], where)


def _scribble(paper: _Paper, level: float, box) -> None:
    """What's being coloured in now: a line that goes to and fro, higher and higher."""
    if level >= SIDE:
        return
    points, y, across, step = [], SIDE, -1, 4.4
    while y > level:
        points.append((across * (SIDE + 2), y))
        y, across = y - step, -across
    last = (level - y) / step                                       # (as far across as it has come)
    points.append((-across * (SIDE + 2) + across * 2 * (SIDE + 2) * (1 - last), level))
    points = points[-10:]                                           # (what's under those is all coloured in)
    if len(points) > 1:
        far, where = paper.line(points, 1.5)
        paper.paint(far, GOLD, box[where] < 0, where)


def _face(paper: _Paper, level: float, t: float) -> None:
    """Its face, once it's coloured in: asleep, until it comes to life."""
    shown = min(max((-8 - level) / 10, 0.0), 1.0)
    if not shown:
        return
    lively = t >= 0.12
    blinks = 0.0 if not lively else min(min(abs(t - at) for at in (0.12, 1.35)) / 0.08, 1.0)
    for side in (-1, 1):
        if lively and blinks > 0.25:
            far, where = paper.line([(10 * side, 3 - 2.4 * blinks), (10 * side, 3 + 2.4 * blinks)], 2.6)
        else:
            far, where = paper.line([(10 * side - 4, 3), (10 * side, 4.2), (10 * side + 4, 3)], 1.2)
        paper.paint(far, INK, shown, where)
        if lively:
            far, where = paper.line([(18 * side, 11)] * 2, 3.6)
            paper.paint(far, CHEEK, 0.45 * min((t - 0.12) / 0.3, 1.0), where)
    curve = numpy.linspace(-1, 1, 9)
    if lively:
        far, where = paper.line([(5 * c, 13 + 2.25 * (1 - c * c)) for c in curve], 1.3)
    else:
        far, where = paper.line([(-2.2, 13.6), (2.2, 13.6)], 1.1)
    paper.paint(far, INK, shown, where)
    if lively:
        big = 2.2 * min((t - 0.12) / 0.15, 1.0) * (1 + 0.18 * math.sin(t * 9))
        star = [(14 + big * x, -20 + big * y) for x, y in ((0, -3.7), (1.02, -1.02), (3.7, 0), (1.02, 1.02), (0, 3.7), (-1.02, 1.02), (-3.7, 0), (-1.02, -1.02))]
        far, where = paper.shape(star)
        paper.paint(far, SPARK, 1.0, where)
