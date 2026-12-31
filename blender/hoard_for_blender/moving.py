"""What an avatar's toggles and sliders move, turn and make bigger or smaller: its bones (a bigger tail, ears that turn), and parts that hang on them.

Unity has a bone somewhere, turned some way and so big, in what it's in. Blender has it so in its own axes, from how it rests. Between the two
is one thing before and one after, that don't change: plan() works them out as the avatar comes in, and settle() puts each bone where its animators
have it now. What you've posed since is on top of that, and stays.
"""
from __future__ import annotations

import bpy
from mathutils import Matrix, Quaternion, Vector

from .assembling import BACK, TURN, undone

PLACED = "hoard_placed"          # on a part that's in nothing: how it was made bigger, and moved, as it came in
MOVED = "hoard_moved_"           # on a pose bone, or a part, with a prefab's mark after it: which of its movers it is, where its animators had it last,
                                 # and what you've done to it since: (3 numbers, 4 and 3) each
LEAST = 1e-5                     # something made nothing is this big: Blender can't work out what's on a bone that's nothing
NOTHING = (0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)   # at its place, not turned (w x y z), as big as it is


def placed(at, turn, size) -> Matrix:
    """A place, a turn (x y z w) and a size, as Unity has them."""
    x, y, z, w = turn
    way = Quaternion((w, x, y, z))
    return Matrix.LocRotScale(Vector(at), way.normalized() if way.magnitude > 1e-9 else Quaternion(), Vector([s if abs(s) > LEAST else LEAST for s in size]))


def _rows(m: Matrix) -> list[float]:
    """The numbers of a matrix, but for its last row, that's always the same."""
    return [v for row in m[:3] for v in row]


def _matrix(rows) -> Matrix:
    """The way back."""
    return Matrix((rows[:4], rows[4:8], rows[8:12], (0.0, 0.0, 0.0, 1.0)))


def _parts(m: Matrix) -> tuple:
    """Where, turned how and how big: ten numbers."""
    at, turn, size = m.decompose()
    return (*at, *turn, *size)


def _whole(p) -> Matrix:
    """The way back."""
    return Matrix.LocRotScale(Vector(p[:3]), Quaternion(p[3:7]), Vector(p[7:]))


def _near(a, b) -> bool:
    """Are these two one place, near enough?"""
    if any(abs(x - y) > 1e-4 * max(1.0, abs(x)) for x, y in zip((*a[:3], *a[7:]), (*b[:3], *b[7:]))):
        return False
    return abs(sum(x * y for x, y in zip(a[3:7], b[3:7]))) > 1 - 1e-6


def _both(last, since) -> tuple:
    """Where its animators have it, with what you've done to it since."""
    return (*(a + b for a, b in zip(last[:3], since[:3])), *(Quaternion(last[3:7]) @ Quaternion(since[3:7])), *(a * b for a, b in zip(last[7:], since[7:])))


def _since(now, last) -> tuple:
    """What you've done to it since its animators had it there."""
    return (*(a - b for a, b in zip(now[:3], last[:3])), *(Quaternion(last[3:7]).inverted() @ Quaternion(now[3:7])),
            *(a / b if abs(b) > 2 * LEAST else 1.0 for a, b in zip(now[7:], last[7:])))


def plan(work, dressed, kept) -> tuple[dict, list, set]:
    """({"nodes": [[where, turned how (x y z w), how big]], as each is with no animator, "of": [[which animator, a path, which of those, whether
    it's only sized]], "movers": [[before, [which nodes, from the outside in], after]]}, [what each mover moves: a pose bone, or an object],
    the nodes that are moved). work: the Assembler that made it all. kept: what of it its animators move (toggles.Kept)."""
    nodes: dict = {}
    movers, moves = [], []

    def chain_to(node, above) -> list | None:
        """The nodes from below one, or from the top of the avatar, to this one; None when none of them is moved, or one isn't where it says."""
        out = []
        while node is not None and node is not above and node is not dressed.avatar:
            out.append(node)
            node = node.parent
        return out[::-1] if any(n in kept.moved for n in out) and not any(n in dressed.snapped for n in out) else None

    def add(thing, before: Matrix, chain: list, after: Matrix) -> None:
        """One of them, when that's where it is now. (One that's been put somewhere else since isn't there, nor what isn't a number.)"""
        mover = [_rows(before), [nodes.get(n, len(nodes) + k) for k, n in enumerate(chain)], _rows(after)]
        out = before.copy()
        for n in chain:
            out = out @ placed(n.at, n.turn, n.size)
        out, now = out @ after, thing.matrix_basis
        most = max(1.0, *(abs(v) for row in after for v in row))
        if all(abs(v) < 1e9 for m in (before, after) for row in m for v in row) and all(abs(a - b) < 1e-3 * most for r, s in zip(out, now) for a, b in zip(r, s)):
            mover[1] = [nodes.setdefault(n, len(nodes)) for n in chain]
            movers.append(mover)
            moves.append(thing)
    of_bone = {}   # {(a Rig, one of its bones): its node}
    for rig in work.rigs:
        those = {**rig.nodes, **{name: node for node, (name, *_) in rig.added.items()}}
        bones = rig.ob.data.bones
        for bone in bones:
            node = those.get(bone.name)
            if node is None:
                continue
            of_bone[(rig, bone.name)] = node
            on, offset = bone.parent, bone.parent.matrix_local.inverted() @ bone.matrix_local if bone.parent else bone.matrix_local
            while on is not None and on.name not in those:   # (one Unity hasn't got goes with the one it's in)
                on, offset = on.parent, on.parent.matrix_local.inverted() @ on.matrix_local @ offset if on.parent else on.matrix_local @ offset
            above = those[on.name] if on is not None else None
            chain = chain_to(node, above)
            if chain is None:
                continue
            held = lambda b, rig=rig, those=those: rig.after.get(b.name) or undone(TURN @ work.stands(those[b.name])) @ rig.moves[b.name] @ b.matrix_local   # noqa: E731
            over = chain[0].parent
            if on is None:
                before = undone(rig.world) @ TURN @ (work.stands(over) if over is not None else Matrix())
            else:
                before = undone(held(on)) @ (undone(work.stands(above)) @ work.stands(over) if over is not above and over is not None else Matrix())
            add(rig.ob.pose.bones[bone.name], undone(offset) @ before, chain, held(bone))
    for node, ob in work.made.items():
        hangs = work.hangs.get(node)
        if node not in work.after or hangs and hangs[0] not in work.rigs or not hangs and ob.parent is not None and ob.parent not in [r.ob for r in work.rigs]:
            continue   # (one that's been put on an avatar that was here stays as that has it)
        on = of_bone.get(hangs)
        chain = chain_to(node, on)
        if chain is not None:
            over = chain[0].parent
            add(ob, TURN @ (work.stands(over) if over is not None else Matrix()), chain, work.after[node])
    if not movers:
        return {}, [], set()
    return {"nodes": [[list(n.at), list(n.turn), list(n.size)] for n in nodes],
            "of": [[n, path, nodes[node], bool(kept.moved[node])] for (n, path), node in kept.where.items() if node in nodes and node in kept.moved],
            "movers": movers}, moves, set(nodes) & set(kept.moved)


def begun(said: dict, moves: list, mark: str) -> None:
    """Have each thing that's moved know which mover it is, and that it's where that has it, as it came in."""
    for n, (thing, mover) in enumerate(zip(moves, said["movers"])):
        thing[MOVED + mark] = [float(n), *_parts(_where(mover, said["nodes"])), *NOTHING]


def _where(mover: list, places: list) -> Matrix:
    """Where one of them has what it moves, as Blender has it. places: [where, turned how, how big] of every node, as they are now."""
    before, chain, after = mover
    out = _matrix(before)
    for n in chain:
        out = out @ placed(*places[n])
    return out @ _matrix(after)


def moved_by(said: dict, live, state: dict) -> list:
    """Where every node is, by its animators (animators.Live), with their settings as state has them: [[where, turned how, how big]]."""
    of = {(int(n), str(path)): (int(node), bool(sized)) for n, path, node, sized in said["of"]}

    def which(n: int, path: str, kind: str) -> int | None:
        """Which node a path of one of the animators is, when it's for it to move."""
        node, sized = of.get((n, path), (None, True))
        return node if not sized or kind == "m_LocalScale" else None
    now = live.moved(state, which, lambda node: said["nodes"][node])
    return [now.get(n, was) for n, was in enumerate(said["nodes"])]


def settle(said: dict, places: list, things: list, mark: str) -> None:
    """Put everything that's moved where its animators have it now. things: the pose bones and parts that may have one of these movers."""
    no_size = lambda place: all(abs(s) < 1e-4 for s in place[2])   # noqa: E731
    nothing = {n for n, (place, own) in enumerate(zip(places, said["nodes"])) if no_size(place) and not no_size(own)}
    for thing in things:
        held = thing.get(MOVED + mark)
        if held is None or len(held) != 21 or not 0 <= int(held[0]) < len(said["movers"]):
            continue
        if isinstance(thing, bpy.types.Object) and nothing & set(said["movers"][int(held[0])][1]):
            continue   # (a part that's made nothing is hidden, and stays as big as it was, to show when you like. One that's nothing to begin with isn't)
        last, since, now = tuple(held[1:11]), tuple(held[11:]), _parts(thing.matrix_basis)
        if not _near(now, _both(last, since)):   # (you've posed it since; and one whose pose you've cleared begins again)
            since = NOTHING if _near(now, NOTHING) else _since(now, last)
        to = _where(said["movers"][int(held[0])], places)
        on = thing.get(PLACED) if isinstance(thing, bpy.types.Object) else None
        to = _parts(_matrix(tuple(on)) @ to if on is not None and len(on) == 12 else to)
        if _near(to, last) and _near(now, _both(last, since)):
            continue
        thing.matrix_basis = _whole(_both(to, since))
        thing[MOVED + mark] = [held[0], *to, *since]


def placed_by(ob, move: Matrix) -> None:
    """A part that's in nothing was put somewhere else, or made bigger, as it came in: its movers go on from there."""
    for name in [k for k in ob.keys() if k.startswith(MOVED)]:
        held = ob[name]
        if len(held) == 21:
            ob[name] = [held[0], *_parts(move @ _whole(tuple(held[1:11]))), *held[11:]]
            on = ob.get(PLACED)
            ob[PLACED] = _rows(move @ _matrix(tuple(on)) if on is not None and len(on) == 12 else move)


def things_of(holder, holder_of) -> list:
    """The pose bones and parts of an avatar, and those that are in nothing (a prop's: what's marked on each says whose it is). holder_of(an
    object): the one that has the toggles it's part of."""
    mine = [ob for ob in bpy.data.objects if holder_of(ob) in (holder, None)]
    return [*(bone for ob in mine if ob.type == "ARMATURE" for bone in ob.pose.bones), *mine]
