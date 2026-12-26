"""What holds an avatar's parts together besides its skeleton: VRChat's constraints, and Unity's own older ones, read from a prefab
that prefabs.py has worked out. Each says which part goes with which others, how much, and along which ways. Plain Python, shared with
Hoard for Blender, which makes Blender's constraints from them. Nothing is run.
"""
from __future__ import annotations

from .prefabs import CONSTRAINT, Node, Prefab
from .unityyaml import num, whole

VRCHATS = "58e2f01a24261a14cb82e6d3399e8b16"   # the .dll VRChat's own are in: which of them one is, its fields say
MOST = 64                        # sources of one


class Constraint:
    """node (what's held), kind ("parent", "position", "rotation", "scale", "aim" or "look"), sources ([(Node, how much it counts)], as it's
    set now), how_much (0 to 1), moves, turns and sizes (whether it does, along Unity's x, y and z), local (it's held within what it's in, not in
    the world), aim and up (which of its own ways points at the source, and which stays up)."""

    def __init__(self, node: Node, kind: str):
        self.node, self.kind, self.sources, self.how_much, self.local = node, kind, [], 1.0, False
        self.moves, self.turns, self.sizes = (False,) * 3, (False,) * 3, (False,) * 3
        self.aim, self.up = (0.0, 0.0, 1.0), (0.0, 1.0, 0.0)


def _three(value, otherwise) -> tuple[float, float, float]:
    """An x, y, z."""
    return tuple(num(value.get(k), o) for k, o in zip("xyz", otherwise)) if isinstance(value, dict) else otherwise


def _on(fields: dict, name: str) -> tuple[bool, bool, bool]:
    """Which of x, y and z something is done along."""
    return tuple(str(fields.get(name + k, "1")) != "0" for k in "XYZ")


def _kind(f: dict) -> str:
    """Which of VRChat's constraints these fields are."""
    if "ScaleAtRest" in f:
        return "scale"
    if "AimAxis" in f:
        return "aim"
    if "PositionAtRest" in f:
        return "parent" if "RotationAtRest" in f else "position"
    return "" if "RotationAtRest" not in f else "rotation" if "RotationOffset" in f and "UseUpTransform" not in f and "Roll" not in f else "look"


def read(prefab: Prefab) -> list[Constraint]:
    """Every constraint of a prefab that's on, with something to go with."""
    out = []
    for node in prefab.nodes:
        for (script, _), f in node.scripts:
            made = _vrchats(prefab, node, f) if script == VRCHATS else _unitys(prefab, node, f, script[len(CONSTRAINT):]) if script.startswith(CONSTRAINT) else None
            if made is not None and made.sources and made.how_much > 0:
                out.append(made)
    return out


def _named(prefab: Prefab, value) -> Node | None:
    """The node a field names."""
    return prefab.by_number.get(whole(value.get("fileID"))) if isinstance(value, dict) and not value.get("guid") else None


def _shares(found: list, fill: bool) -> list:
    """The sources that count, and how much: together no more than 1, and (fill) no less."""
    found = [(node, share) for node, share in found if node is not None and share > 0]
    total = sum(share for _, share in found)
    return [(node, share / total) for node, share in found] if found and (fill or total > 1) else found


def _vrchats(prefab: Prefab, node: Node, f: dict) -> Constraint | None:
    """One of VRChat's."""
    kind = _kind(f)
    if not kind or str(f.get("IsActive", "1")) == "0" or str(f.get("FreezeToWorld", "0")) == "1":
        return None
    out = Constraint(_named(prefab, f.get("TargetTransform")) or node, kind)
    held = f.get("Sources") if isinstance(f.get("Sources"), dict) else {}
    many = min(whole(held.get("totalLength"), 16), MOST)
    listed = [held.get(f"source{n}") for n in range(min(many, 16))] + (held.get("overflowList") or [])[:max(many - 16, 0)]
    out.sources = _shares([(_named(prefab, s.get("SourceTransform")), num(s.get("Weight"))) for s in listed if isinstance(s, dict)], True)
    out.how_much, out.local = min(max(num(f.get("GlobalWeight"), 1.0), 0.0), 1.0), str(f.get("SolveInLocalSpace", "0")) == "1"
    if kind in ("parent", "position"):
        out.moves = _on(f, "AffectsPosition")
    if kind in ("parent", "rotation", "aim", "look"):
        out.turns = _on(f, "AffectsRotation")
    if kind == "scale":
        out.sizes = _on(f, "AffectsScale")
    out.aim, out.up = _three(f.get("AimAxis"), out.aim), _three(f.get("UpAxis"), out.up)
    return out


def _unitys(prefab: Prefab, node: Node, f: dict, kind: str) -> Constraint | None:
    """One of Unity's own."""
    if str(f.get("m_Active", "1")) == "0":
        return None
    out = Constraint(node, kind)
    out.sources = _shares([(_named(prefab, s.get("sourceTransform")), num(s.get("weight"))) for s in (f.get("m_Sources") or [])[:MOST] if isinstance(s, dict)], False)
    out.how_much = min(max(num(f.get("m_Weight"), 1.0), 0.0), 1.0)
    if kind in ("parent", "position"):
        out.moves = _on(f, "m_AffectTranslation")
    if kind in ("parent", "rotation", "aim", "look"):
        out.turns = _on(f, "m_AffectRotation")
    if kind == "scale":
        out.sizes = _on(f, "m_AffectScaling")
    out.aim, out.up = _three(f.get("m_AimVector"), out.aim), _three(f.get("m_UpVector"), out.up)
    return out
