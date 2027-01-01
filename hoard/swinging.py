"""What swings by itself on an avatar in VRChat: its hair, ears, tail, skirt and whatever else has a PhysBone, read from a prefab that prefabs.py has worked
out. Plain Python, shared with Hoard for Blender, where nothing swings by itself: it gives each of these a control instead. Nothing is run.
"""
from __future__ import annotations

from .prefabs import Node, Prefab
from .unityyaml import num, whole

PHYSBONE = ("2a2c05204084d904aa4945ccff20d8e5", 1661641543)   # the .dll VRChat's are in, and which of what's in it one is
FIELDS = ("rootTransform", "ignoreTransforms", "multiChildType", "endpointPosition")   # what of one is read here
STILL = 0                        # multiChildType: one with several in it doesn't swing itself (the others: it goes with the first of them, or with all)
MOST = 400                       # strands of one prefab, and bones of one


def strands(prefab: Prefab) -> list[list[Node]]:
    """Each strand that swings, from where it begins to its tip: one that divides is several. Each node is in one at most: the one whose PhysBone begins
    nearest to it, as that's the one you'd change to have it swing another way."""
    found = [(top, fields) for node in prefab.nodes for script, fields in node.scripts if script == PHYSBONE for top in [_begins(prefab, node, fields)]]
    tops, out = {id(top) for top, _ in found}, []
    for top, fields in found:
        if id(top) in tops:   # (the second of two on the same one has nothing left to swing)
            tops.discard(id(top))
            _along(prefab, top, fields, {id(other) for other, _ in found if other is not top}, out)
    return out


def _begins(prefab: Prefab, node: Node, fields: dict) -> Node:
    """What a PhysBone begins with: what it says, or what it's on."""
    return _named(prefab, fields.get("rootTransform")) or node


def _named(prefab: Prefab, value) -> Node | None:
    """The node a field names."""
    return prefab.by_number.get(whole(value.get("fileID"))) if isinstance(value, dict) and not value.get("guid") else None


def _along(prefab: Prefab, top: Node, fields: dict, others: set, out: list) -> None:
    """Add the strands of one PhysBone. others: where the rest of them begin, which are left to those."""
    ignored = fields.get("ignoreTransforms")
    left = {id(node) for value in (ignored[:MOST] if isinstance(ignored, list) else ()) for node in [_named(prefab, value)] if node is not None}
    stays, ends = whole(fields.get("multiChildType")) == STILL, _far(fields.get("endpointPosition"))
    begins = [top] if id(top) not in left else []
    while begins and len(out) < MOST:
        way, on = [], [begins.pop(0)]
        while on and len(way) < MOST:
            way.append(on[0])
            left.add(id(on[0]))   # (never round in a circle, in a file that's damaged)
            inside = [child for child in way[-1].children if id(child) not in left]
            on = [child for child in inside if id(child) not in others]
            if len(inside) > 1:
                begins += on if stays else on[1:]
                if stays:
                    way.pop()
                    break
        else:
            if way and not ends and not inside:
                way.pop()   # (nothing says where the last one points, so it doesn't swing)
        if way:
            out.append(way)


def _far(value) -> bool:
    """Does a PhysBone go on past its last bone?"""
    return isinstance(value, dict) and any(abs(num(value.get(way))) > 1e-9 for way in "xyz")
