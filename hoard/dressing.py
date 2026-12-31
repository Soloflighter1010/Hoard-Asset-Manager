"""Who the avatar is in a prefab, and which of its bones each outfit goes on.

In Unity an outfit keeps its own skeleton, and VRCFury or Modular Avatar joins it to the avatar's as the avatar is built
(or nothing does, and it only stands in the same place). In Blender it should be on the avatar's own skeleton. dress()
says how: by what those tools' components say, and by the bones' names for what has none. It says what shows as the
avatar begins too: its toggles and its animators as they start (toggles.py). Plain Python: Hoard for Blender does the
rest.
"""
from __future__ import annotations

import re

from .prefabs import Files, Node, Prefab
from .unityyaml import num, unquoted, whole

AVATAR = ("67cc4cb7839cd3741b63733d5adf0442", 542108242)   # VRChat's avatar descriptor
# Unity's human bones, by their numbers
HUMAN = ("Hips LeftUpperLeg RightUpperLeg LeftLowerLeg RightLowerLeg LeftFoot RightFoot Spine Chest Neck Head LeftShoulder RightShoulder "
         "LeftUpperArm RightUpperArm LeftLowerArm RightLowerArm LeftHand RightHand LeftToes RightToes LeftEye RightEye Jaw").split() + [
    f"{side} {finger} {part}" for side in ("Left", "Right") for finger in ("Thumb", "Index", "Middle", "Ring", "Little")
    for part in ("Proximal", "Intermediate", "Distal")] + ["UpperChest"]
_WORDS = {"hips": "Hips", "hip": "Hips", "pelvis": "Hips", "spine": "Spine", "chest": "Chest", "upperchest": "UpperChest", "neck": "Neck", "head": "Head",
          "upperleg": "UpperLeg", "thigh": "UpperLeg", "upleg": "UpperLeg", "leg": "LowerLeg", "lowerleg": "LowerLeg", "calf": "LowerLeg", "knee": "LowerLeg",
          "shin": "LowerLeg", "foot": "Foot", "ankle": "Foot", "toe": "Toes", "toes": "Toes", "toebase": "Toes", "shoulder": "Shoulder", "clavicle": "Shoulder",
          "upperarm": "UpperArm", "arm": "UpperArm", "lowerarm": "LowerArm", "forearm": "LowerArm", "elbow": "LowerArm", "hand": "Hand", "wrist": "Hand"}
_SIDED = {"UpperLeg", "LowerLeg", "Foot", "Toes", "Shoulder", "UpperArm", "LowerArm", "Hand"}
EDITOR_ONLY = "EditorOnly"       # the tag of what Unity leaves out of the game
ENOUGH = 8                       # human bones that make a skeleton one an outfit is made for


def plain(name: str) -> tuple[str, str]:
    """A bone's name without how it's written, and its side ("L", "R" or ""): Upper Arm_L, upperarm.L and LeftUpperArm are
    one name."""
    words = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name.rsplit(":", 1)[-1])   # (mixamorig:LeftArm)
    words = [w for w in re.split(r"[\s_.\-]+", words.lower()) if w]
    side = ""
    kept = []
    for w in words:
        if w in ("l", "left") and not side:
            side = "L"
        elif w in ("r", "right") and not side:
            side = "R"
        else:
            kept.append(w)
    return "".join(kept), side


def human_name(name: str) -> str:
    """Which human bone a name says it is ("LeftUpperArm"), or ""."""
    word, side = plain(re.sub(r"^(?:Bip0*1[\s_]|J_Bip_(?:C_)?)", "", name))   # (3ds Max's, and VRoid's: J_Bip_C_Head, J_Bip_L_Hand)
    found = _WORDS.get(word, "")
    if not found or (found in _SIDED) != bool(side):
        return ""
    return {"L": "Left", "R": "Right", "": ""}[side] + found


def humans_in(meta: str) -> dict[str, str]:
    """{a human bone: the name of the model's bone for it}, as its settings in Unity have them."""
    return {human: unquoted(bone) for bone, human in re.findall(r"^    - boneName: ([^\r\n]*?)\s*?\r?\n      humanName: ([^\r\n]*?)\s*?$", meta, re.M)}


class Dressed:
    """avatar (the avatar's own node, or None), body (the top node of the model that has its skeleton), human ({a human bone: its
    node}), onto ({a node: the avatar's node it becomes}), snapped ({those that go exactly where the avatar's bone is, as VRCFury
    does it, rather than staying where they stand: how big they are there}, as sized() has it), follow ([(a node with a mesh, the node whose shape keys it follows, None
    for all or {its shape: the other's})]), shows ({a node: whether it's on as the avatar begins}), keys ([(a node with a mesh, or
    None for all of them, a shape key, 0 to 100)], as it begins), wants ({a node of an outfit that has no avatar with it: the
    human bone, or the bone's name, it's to go on}), after ([(a node with a mesh, the name of the avatar's mesh whose shape keys
    it's to follow, as in follow)], for the same), switches (its toggles, as toggles.Switch has them), rest ({a node a switch turns on or off:
    whether it's on with all of them off}), from_switches (how
    many of keys come before those of the switches that begin on), cut ({a node with a mesh: [(which of its materials, which of
    its UV maps, {(across, up)})]}: the tiles of that map its shader doesn't draw) and kept ([(a node with a mesh, a shape key, what the
    prefab sets it to, what an animator would have begun it at)]: those left as the prefab has them)."""

    def __init__(self):
        self.avatar: Node | None = None
        self.body: Node | None = None
        self.human: dict[str, Node] = {}
        self.onto: dict[Node, Node] = {}
        self.snapped: dict[Node, tuple[Node, Node, float | str]] = {}
        self.follow: list[tuple[Node, Node, dict | None]] = []
        self.shows: dict[Node, bool] = {}
        self.keys: list[tuple[Node | None, str, float]] = []
        self.wants: dict[Node, str] = {}
        self.after: list[tuple[Node, str, dict | None]] = []
        self.switches: list = []
        self.live = None   # the animators of its menu's switches, kept with it (toggles.Kept), or None
        self.watched: list[tuple[Node, str]] = []   # [(a node with a mesh, a shape key)]: those its switches only set together, or along a slider
        self.beyond: list[str] = []    # those of its menu's toggles and sliders that do nothing you'd see here (a sound, or a game's setting)
        self.rest: dict[Node, bool] = {}
        self.from_switches = 0
        self.cut: dict[Node, list[tuple[int, int, set[tuple[int, int]]]]] = {}
        self.kept: list[tuple[Node, str, float, float]] = []

    def visible(self, node: Node) -> bool:
        """Does a node show as the avatar begins, with its toggles as they're set?"""
        above = node
        while above is not None:
            if not self.shows.get(above, above.shows) or above.tag == EDITOR_ONLY:
                return False
            above = above.parent
        return node.draws

    def bone(self, node: Node | None) -> Node | None:
        """The avatar's node that a node is on: what it, or the nearest thing it's in, becomes, or one of the avatar's own."""
        while node is not None:
            if node in self.onto:
                return self.onto[node]
            if self.body is not None and node.whose is self.body:
                return node
            node = node.parent
        return None


def _own(top: Node):
    """A model's own nodes, the nearest the top first: not an outfit's, put in the avatar's top node beside its skeleton. Of
    nodes that are no model's (it was unpacked in Unity), those that are no model's either."""
    level = [top]
    while level:
        yield from (n for n in level if n is top or (n.whose is top if top.model else n.model is None))
        level = [c for n in level for c in n.children if top.model or c.model is None]


def skeleton(top: Node) -> dict[str, Node]:
    """{a human bone: its node}, by the names of what's in a model's top node: the nearest the top, where two say so. All but the hips are in
    the hips: something else beside them that's called Head, say, isn't one."""
    named_so = [(human, node) for node in _own(top) if node is not top and node.mesh is None and (human := human_name(node.name))]
    hips = next((node for human, node in named_so if human == "Hips"), None)
    theirs = set(hips.walk()) if hips is not None else None
    out: dict[str, Node] = {}
    for human, node in named_so:
        if theirs is None or node in theirs:
            out.setdefault(human, node)
    return out


def named(top: Node, names: dict[str, str]) -> dict[str, Node]:
    """{a human bone: its node}, for the names a model's settings give them."""
    nodes: dict[str, Node] = {}
    for node in _own(top):
        nodes.setdefault(node.name, node)
    return {human: nodes[bone] for human, bone in names.items() if bone in nodes}


def dress(prefab: Prefab, files: Files) -> Dressed:
    """How a prefab's outfits go on its avatar. files: where the prefab came from, for its models' settings."""
    out, meta = Dressed(), files.meta
    nodes = prefab.nodes
    out.avatar = next((n for n in nodes if any(s == AVATAR for s, _ in n.scripts)), None)
    within = list(out.avatar.walk()) if out.avatar is not None else nodes
    bodies = []
    for top in within:
        if not (top.model and top.whose is None):
            continue
        human = named(top, humans_in(meta(top.model)))
        human = human if len(human) >= ENOUGH else skeleton(top)
        meshes = sum(1 for n in top.walk() if n.skinned and n.whose is top)
        bodies.append((len(human) >= ENOUGH, len(human), meshes, top, human))
    top = out.avatar or (prefab.roots[0] if prefab.roots else None)
    if top is not None and not top.model:   # (its model may have been unpacked: the skeleton is the prefab's own nodes)
        human = skeleton(top)
        bodies.append((len(human) >= ENOUGH and "Hips" in human, len(human), 0, top, human))
    # the avatar's own is the one whose hips are nearest its top; an outfit's can have as many bones
    depth = lambda n: 0 if n.parent is None or n is out.avatar else 1 + depth(n.parent)   # noqa: E731
    good = [b for b in bodies if b[0]]
    if good:
        _, _, _, out.body, out.human = min(good, key=lambda b: (depth(b[4].get("Hips", b[3])), -b[1], -b[2]))
        if not out.body.model:
            first = out.human["Hips"]
            while first.parent is not None and first.parent is not out.body:
                first = first.parent
            for node in _own(first):   # (the whole of that skeleton is the avatar's, and nothing beside it)
                if node.mesh is None:
                    node.whose = out.body
    if out.avatar is None:
        for node in within:
            for script, fields in node.scripts:
                try:
                    _wanting(out, prefab, node, fields)
                except (TypeError, ValueError, AttributeError, KeyError):
                    continue
    if out.body is None:
        return out
    inside = _paths(out.avatar or out.body)
    for node in within:
        for script, fields in node.scripts:
            try:
                _joined(out, prefab, node, fields, inside)
            except (TypeError, ValueError, AttributeError, KeyError):
                continue   # (one of these components changed by a newer version of its tool: the names decide)
    _by_name(out, within)
    return out


def _paths(top: Node) -> dict[str, Node]:
    """{a path from the avatar: its node}, as these tools write one."""
    out, waiting = {}, [(top, "")]
    while waiting:
        node, path = waiting.pop()
        out.setdefault(path, node)
        waiting += [(c, f"{path}/{c.name}" if path else c.name) for c in node.children[::-1]]
    return out


def _named_object(prefab: Prefab, value) -> Node | None:
    """The node a script's {fileID: n} names."""
    return prefab.by_number.get(whole(value.get("fileID"))) if isinstance(value, dict) and not value.get("guid") else None


def sized(data: dict) -> float | str:
    """How big VRCFury's Armature Link has a bone, where the avatar's is: so many times that one, by the number it's given; "tens" or
    "auto", as many as its first bone is of the avatar's, to the nearest 10, 100... or exactly; or "own", its size as it was."""
    if str(data.get("alignScale", "1")) != "1":
        return "own"
    if str(data.get("autoScaleFactor", "1")) != "1":
        return num(data.get("skinRewriteScalingFactor")) or 1.0
    return "tens" if str(data.get("scalingFactorPowersOf10Only", "1")) == "1" else "auto"


def _onto(out: Dressed, node: Node, bone: Node, renamed, below: bool, snapped: float | str | None) -> None:
    """node becomes bone; and below: what's in it becomes what's in bone, by name (renamed(a name): as the avatar has it). snapped: it goes
    exactly there, this big (sized)."""
    first = (node, bone)
    waiting = [(node, bone)]
    while waiting:
        node, bone = waiting.pop()
        if node is bone or node in out.onto:
            continue
        out.onto[node] = bone
        if snapped is not None:
            out.snapped[node] = (*first, snapped)
        if below:
            theirs = {c.name: c for c in bone.children[::-1]}
            alike = {plain(c.name): c for c in bone.children[::-1]}
            for child in node.children:
                name = renamed(child.name)
                found = theirs.get(name) or (alike.get(plain(name)) if child.mesh is None else None)
                if found is not None and found.mesh is None and child.mesh is None:
                    waiting.append((child, found))


def _joined(out: Dressed, prefab: Prefab, node: Node, fields: dict, inside: dict[str, Node]) -> None:
    """What one component says: VRCFury's Armature Link and Blendshape Link, or Modular Avatar's Merge Armature, Bone Proxy and
    Blendshape Sync (known by their fields: it's a script like any other in the file)."""
    held = fields.get("references")
    for r in (held.get("RefIds") or []) if isinstance(held, dict) else []:   # VRCFury keeps its own in here
        kind, data = str((r.get("type") or {}).get("class", "")), r.get("data") or {}
        if not isinstance(data, dict):
            continue
        if kind == "ArmatureLink":
            prop = _named_object(prefab, data.get("propBone"))
            for to in data.get("linkTo") or []:
                bone = out.human.get(HUMAN[whole(to.get("bone"))]) if str(to.get("useBone")) == "1" and 0 <= whole(to.get("bone")) < len(HUMAN) else (
                    _named_object(prefab, to.get("obj")) if str(to.get("useObj")) == "1" else out.avatar or out.body)
                for step in str(to.get("offset") or "").split("/"):
                    bone = next((c for c in bone.children if c.name == step), None) if bone is not None and step else bone
                if prop is not None and bone is not None:
                    suffix = str(data.get("removeBoneSuffix") or "")
                    snapped = str(data.get("alignPosition", "0")) == "1" and str(data.get("alignRotation", "0")) == "1"
                    _onto(out, prop, bone, lambda name: name.replace(suffix, "") if suffix else name, str(data.get("recursive", "1")) == "1", sized(data) if snapped else None)
                    break
        elif kind == "ShowInFirstPerson" and (bone := out.human.get("Head")) is not None and bone not in _above(node):   # (VRCFury puts it in the head)
            _onto(out, node, bone, str, False, None)
        elif kind == "BlendShapeLink":
            base = _mesh_at(out, inside, str(data.get("baseObj") or "Body"))
            skins = [_named_object(prefab, s.get("renderer")) for s in data.get("linkSkins") or []] + [_named_object(prefab, o) for o in data.get("objs") or []]
            given = {str(i.get("nameOnLinked") or i.get("nameOnBase")): str(i.get("nameOnBase")) for i in data.get("includes") or [] if i.get("nameOnBase")}
            if base is not None:
                out.follow += [(s, base, None if str(data.get("includeAll", "1")) == "1" else given) for s in skins if s is not None and s is not base]
    if isinstance(fields.get("mergeTarget"), dict):
        bone = inside.get(str(fields["mergeTarget"].get("referencePath") or "")) or _named_object(prefab, fields["mergeTarget"].get("targetObject"))
        if bone is not None:
            before, after = str(fields.get("prefix") or ""), str(fields.get("suffix") or "")
            _onto(out, node, bone, lambda name: name[len(before) if name.startswith(before) else 0:len(name) - len(after) if after and name.endswith(after) else None],
                  True, None)
    elif "boneReference" in fields and "attachmentMode" in fields:
        which = whole(fields.get("boneReference"), 55)
        bone = out.human.get(HUMAN[which]) if 0 <= which < len(HUMAN) else out.avatar or out.body
        for step in str(fields.get("subPath") or "").split("/"):
            bone = next((c for c in bone.children if c.name == step), None) if bone is not None and step and step != "$$AVATAR" else bone
        if bone is not None:
            _onto(out, node, bone, str, False, "own" if whole(fields.get("attachmentMode")) == 1 else None)
    elif isinstance(fields.get("Bindings"), list):
        for b in fields["Bindings"]:
            base = inside.get(str((b.get("ReferenceMesh") or {}).get("referencePath") or "")) if isinstance(b, dict) else None
            if base is not None and base.mesh:
                theirs = str(b.get("Blendshape") or "")
                last = out.follow[-1] if out.follow else None
                if last and last[0] is node and last[1] is base and last[2] is not None:
                    last[2][str(b.get("LocalBlendshape") or "") or theirs] = theirs
                else:
                    out.follow.append((node, base, {str(b.get("LocalBlendshape") or "") or theirs: theirs}))


def _wanting(out: Dressed, prefab: Prefab, node: Node, fields: dict) -> None:
    """The same, for an outfit on its own: what it's to go on, once there's an avatar."""
    held = fields.get("references")
    for r in (held.get("RefIds") or []) if isinstance(held, dict) else []:
        kind, data = str((r.get("type") or {}).get("class", "")), r.get("data") or {}
        if kind == "ArmatureLink" and isinstance(data, dict):
            prop, to = _named_object(prefab, data.get("propBone")), next(iter(data.get("linkTo") or []), {})
            if prop is not None and str(to.get("useBone")) == "1" and 0 <= whole(to.get("bone")) < len(HUMAN):
                out.wants[prop] = HUMAN[whole(to.get("bone"))]
        elif kind == "ShowInFirstPerson":
            out.wants.setdefault(node, "Head")
        elif kind == "BlendShapeLink" and isinstance(data, dict):
            skins = [_named_object(prefab, s.get("renderer")) for s in data.get("linkSkins") or []] + [_named_object(prefab, o) for o in data.get("objs") or []]
            given = {str(i.get("nameOnLinked") or i.get("nameOnBase")): str(i.get("nameOnBase")) for i in data.get("includes") or [] if i.get("nameOnBase")}
            out.after += [(s, str(data.get("baseObj") or "Body").rsplit("/", 1)[-1], None if str(data.get("includeAll", "1")) == "1" else given)
                          for s in skins if s is not None]
    if isinstance(fields.get("mergeTarget"), dict) and fields["mergeTarget"].get("referencePath"):
        out.wants[node] = str(fields["mergeTarget"]["referencePath"]).rsplit("/", 1)[-1]
    elif "boneReference" in fields and "attachmentMode" in fields:
        which, path = whole(fields.get("boneReference"), 55), str(fields.get("subPath") or "")
        if 0 <= which < len(HUMAN) or path and path != "$$AVATAR":
            out.wants[node] = path.rsplit("/", 1)[-1] if path and path != "$$AVATAR" else HUMAN[which]
    elif isinstance(fields.get("Bindings"), list):
        for b in fields["Bindings"]:
            path, theirs = str((b.get("ReferenceMesh") or {}).get("referencePath") or ""), str(b.get("Blendshape") or "")
            if path and theirs:
                out.after.append((node, path.rsplit("/", 1)[-1], {str(b.get("LocalBlendshape") or "") or theirs: theirs}))


def _above(node: Node | None) -> list[Node]:
    """What a node is in, the nearest first."""
    out = []
    while node is not None and node.parent is not None:
        node = node.parent
        out.append(node)
    return out


def _mesh_at(out: Dressed, inside: dict[str, Node], path: str) -> Node | None:
    """The avatar's mesh at a path, or of that name."""
    found = inside.get(path)
    if found is not None and found.mesh:
        return found
    return next((n for n in (out.avatar or out.body).walk() if n.mesh and n.name == path.rsplit("/", 1)[-1]), None)


def _by_name(out: Dressed, within: list[Node]) -> None:
    """Outfits nothing joins: one whose skeleton is named as the avatar's is (its hips, or most of its bones) goes on it."""
    theirs: dict[tuple[str, str], Node] = {}
    for node in out.body.walk():
        if node.whose is out.body and node.mesh is None:
            theirs.setdefault(plain(node.name), node)
    for top in within:
        apart = top.parent is not None and top.whose is None and top is not out.body and (top.model or any(c.skinned and c.whose is None for c in top.children))
        if not apart or top in out.onto or any(n in out.onto for n in top.walk()):
            continue
        its = skeleton(top)
        for human, node in its.items():
            if human == "Hips" and human in out.human or len(its) == 1 and human in ("Head", "Neck", "Chest") and human in out.human:
                _onto(out, node, out.human[human], str, True, None)
        if not its:   # (no human bones: hair on a bone named as one of the avatar's)
            for node in top.walk():
                bone = theirs.get(plain(node.name)) if node.mesh is None and node.children else None
                if bone is not None and node is not top:
                    _onto(out, node, bone, str, True, None)
                    break


def shapes_of(node: Node) -> dict[int, float]:
    """A mesh's shape keys that are on, 0 to 1."""
    return {n: num(w) / 100 for n, w in node.shapes.items()}
