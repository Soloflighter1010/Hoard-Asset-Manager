"""What a Unity prefab, a scene or a material needs from the downloads it's in: everything it names by its GUID, however many
prefabs deep, and nothing else. What it comes to is worked out here too, beside Blender. No Blender in this file."""
from __future__ import annotations

import copy
import re
from pathlib import Path

from . import contents
from .shared import animators, constraints, dressing, lightmaps, packagereader, particles, prefabparts, prefabs, toggles, unitymaterials

MOST_TEXT = 512 << 20            # of prefabs and materials, kept in memory while one is worked out
MOST_IN_ROOM = 40                # parts of a scene put together at once: a top object with more is put together a part at a time, between
                                 # looks at Esc and at how much memory is left (an avatar, or a model, is always put together whole)
FEW = 80                         # pictures that come out with the models, rather than in a reading of their own
_GREY = b"alphaUsage: 2"          # in a picture's settings: how see-through it is comes from how light it is (its alpha says nothing)
_GUID = re.compile(rb"guid: ([0-9a-f]{32})")
# What an avatar's switches are made of, by how it begins: an animator, an animation, a tree of them, or a script's settings
_SWITCHES = re.compile(rb"%YAML[^\n]*\n(?:%TAG[^\n]*\n)?--- !u!(74|91|114|206|221|1101|1102|1107|1109) ")


class Package(prefabs.Files):
    """A product's Unity packages, as a prefab sees them: by GUID."""

    def __init__(self, held: contents.Contents, first: tuple):
        """held: what's in the product's downloads. first: the package the prefab is in, whose own files come first."""
        self.items: dict[str, contents.Item] = {}
        for item in sorted((i for i in held.items if i.guid), key=lambda i: i.archive != first):
            self.items.setdefault(item.guid, item)
        self.switches: dict[str, tuple] = {}   # {the GUID of an animator, an animation, a menu or a list of settings: the package it's in}
        for where, looks in sorted(held.looks.items(), key=lambda w: w[0] != first):
            for guid in looks.get("switches", ()) if isinstance(looks, dict) else ():
                if isinstance(guid, str):
                    self.switches.setdefault(guid, where)
        self.packages = [where for where in held.looks if where]   # (every one of the product's, also those with nothing listed)
        self.texts: dict[str, bytes] = {}
        self.metas: dict[str, str] = {}
        self.greys: set[str] = set()           # the pictures whose settings take how see-through they are from how light they are
        self.where: dict[contents.Item, Path] = {}
        self.materials: dict[str, unitymaterials.Material | None] = {}

    def path(self, guid: str) -> str:
        """Its path in the project."""
        return self.items[guid].path if guid in self.items else ""

    def data(self, guid: str, limit: int) -> bytes | None:
        """A prefab's or a material's text, or a model that's been taken out."""
        if guid in self.texts:
            return self.texts[guid]
        path = self.where.get(self.items.get(guid))
        return path.read_bytes() if path and path.stat().st_size <= limit else None

    def meta(self, guid: str) -> str:
        """A model's settings."""
        return self.metas.get(guid, "")

    def grey(self, guid: str) -> bool:
        """Does Unity take how see-through a picture is from how light it is?"""
        return guid in self.greys

    def material(self, guid: str) -> unitymaterials.Material | None:
        """A material, read once."""
        if guid not in self.materials:
            self.materials[guid] = unitymaterials.read(self.texts[guid]) if guid in self.texts else None
        return self.materials[guid]

    def look(self, guid: str) -> dict | None:
        """What a material looks like, with what it takes from the one it's a variant of."""
        m = self.material(guid)
        return unitymaterials.look(unitymaterials.whole_of(m, self.material)) if m else None

    def painted(self, guid: str) -> tuple[dict, dict | None]:
        """What a particle's material comes to (particles.painted), and what it would look like on anything else: Unity's own dot, for one of
        Unity's, or one that isn't here."""
        m = self.material(guid) if guid else None
        if m is None:
            return particles.dotted(), None
        m = unitymaterials.whole_of(m, self.material)
        return particles.painted(m, self.path(m.shader).rsplit("/", 1)[-1]), unitymaterials.look(m)

    def picture(self, guid: str) -> Path | None:
        """Where a picture has been taken out to."""
        return self.where.get(self.items.get(guid))

    def pictures_of(self, guids, those=()) -> list[contents.Item]:
        """The pictures these materials show; and those, which are particles'."""
        looks = [look for look in map(self.look, guids) if look]
        wanted = [guid for look in looks for guid in unitymaterials.needed(look)]
        for said, _ in map(self.painted, those):
            wanted += [said[k]["guid"] for k in ("main", "glows") if said[k]]
        return [self.items[g] for g in dict.fromkeys(wanted) if g in self.items and self.items[g].kind == contents.IMAGE]


class InProject(Package):
    """A Unity project, as a prefab in it sees it: its files are read where they are."""

    def __init__(self, lib, project, held: contents.Contents):
        super().__init__(held, ())
        self.lib, self.project, self.guids = lib, project, held.guids

    def path(self, guid: str) -> str:
        """Its path in the project."""
        return self.guids.get(guid, "")

    def picture(self, guid: str) -> Path | None:
        """Where a file is, when it's really there."""
        rel = self.guids.get(guid)
        return self.lib.path(self.project, rel) if rel else None

    def data(self, guid: str, limit: int) -> bytes | None:
        """What's in a file, up to a size."""
        path = self.picture(guid)
        try:
            return path.read_bytes() if path and path.stat().st_size <= limit else None
        except OSError:
            return None

    def meta(self, guid: str) -> str:
        """A model's settings, read once (a scene can ask for one model's many times)."""
        if guid not in self.metas:
            path = self.picture(guid)
            try:
                with open(f"{path}.meta", "rb") as fh:
                    self.metas[guid] = fh.read(unitymaterials.MAX_READ).decode("utf-8", "replace") if path else ""
            except OSError:
                self.metas[guid] = ""
        return self.metas[guid]

    def grey(self, guid: str) -> bool:
        """Does Unity take how see-through a picture is from how light it is?"""
        return _GREY in self.meta(guid).encode()

    def material(self, guid: str) -> unitymaterials.Material | None:
        """A material, read once."""
        if guid not in self.materials:
            data = self.data(guid, unitymaterials.MAX_READ) if self.path(guid).lower().endswith(".mat") else None
            self.materials[guid] = unitymaterials.read(data) if data else None
        return self.materials[guid]


class _Found(Exception):
    """What was looked for in a package is found: the rest of it needn't be read."""


def _find_lighting(lib, product, item, package: Package, tell, stop) -> None:
    """The file a scene's baked lighting is in, among the package's texts: from the scene's own package, or any other of the product's, which
    can hold a scene's lighting by itself."""
    guid = lightmaps.named(package.texts.get(item.guid) or b"")
    if guid is None or guid in package.texts:
        return

    def read(found, part, size, gz) -> bool:
        """That one."""
        if found != guid or part != "asset" or size > lightmaps.MAX_LIGHTING:
            return False
        data = gz.read(size)
        if len(data) == size:
            package.texts[guid] = data
        raise _Found
    places = list(dict.fromkeys([item.archive, *package.packages]))
    for n, where in enumerate(places):
        try:
            contents.through(lib, product, where, read, lambda part, n=n: tell((n + part) / len(places)), stop)
        except _Found:
            return
        except contents.CantOpen:   # (the scene is here: it only has no lighting from this one)
            continue


def _read_texts(lib, product, where: tuple, package: Package, tell, stop) -> None:
    """Every prefab, material and animator in one package, its models' settings, and which of its pictures are see-through by how light they are."""
    kinds = {g: i.kind for g, i in package.items.items() if i.archive == where}
    total = 0

    def read(guid, part, size, gz) -> bool:
        """The ones that are read."""
        nonlocal total
        which = kinds.get(guid)
        if which == contents.IMAGE and part == "asset.meta" and size <= packagereader.MAX_CODE_META:
            if _GREY in gz.read(size):
                package.greys.add(guid)
            return True
        text, other = part == "asset" and which in contents.TEXTS, part == "asset" and guid not in package.items
        if other and guid in package.texts:   # (one read from a package before this: the prefab's own comes first)
            return False
        if not (text or part == "asset.meta" and which == contents.MODEL) and not (other and size <= animators.MAX_CONTROLLER) or \
                size > prefabs.MAX_PREFAB or total + size > MOST_TEXT:
            return False
        data = gz.read(size)
        if len(data) != size:
            raise packagereader.NotAPackage("the package ends partway")
        if other:
            found = _SWITCHES.match(data)
            if not found or found[1] == b"74" and size > animators.MAX_CLIP:
                return True
        total += size
        if text or other:
            package.texts[guid] = data
        else:
            package.metas[guid] = data.decode("utf-8", "replace")
        return True
    contents.through(lib, product, where, read, tell, stop)


def _named(package: Package, first: str) -> tuple[set[str], set[tuple]]:
    """(everything a prefab names, and what that does, by GUID; the packages of this product that hold some of it and haven't
    been read)."""
    seen, waiting, more = {first}, [first], set()
    while waiting:
        guid = waiting.pop()
        item = package.items.get(guid)
        if item is not None and item.kind in contents.TEXTS and guid not in package.texts:
            more.add(item.archive)
        elif item is None and guid not in package.texts and guid in package.switches:   # (an animator in another of its packages)
            more.add(package.switches[guid])
        text = package.texts.get(guid) or package.metas.get(guid, "").encode()
        for found in map(bytes.decode, _GUID.findall(text)):
            if found not in seen:
                seen.add(found)
                if found in package.items or found in package.texts or found in package.switches:
                    waiting.append(found)
    return seen, more


def parts(lib, product, item, held, folder: Path, stop) -> dict:
    """What a prefab is made of, to read (prefabparts.said). Its models are taken out into folder. Raises contents.CantOpen."""
    got = prefab(lib, product, item, held, folder, lambda part: None, stop, pictures=False)
    return {**prefabparts.said(got.prefab, got.dressed, got.package), "left": dict(got.prefab.left)}


class Unpacked:
    """A prefab ready to be put together: prefab, dressed, package (where its files are), and missing (how many of what it uses
    isn't in the product: {"a model": 2, "a material": 1}) and used (its parts' materials, by GUID). A scene's has rooms too: [(one of
    its top objects, as a prefab of its own, and how that's dressed)], each put together by itself, since each can be an avatar; and baked, its baked lighting (lightmaps.Baked), when that
    was asked for."""

    def __init__(self, prefab, dressed, package, missing, used, rooms=(), baked=None):
        self.prefab, self.dressed, self.package, self.missing, self.used, self.rooms = prefab, dressed, package, missing, used, list(rooms)
        self.baked, self.picked = baked, None   # picked: the one object of a scene that's all that's brought in, or None


class Room(prefabs.Prefab):
    """A part of a scene, put together as a prefab of its own: what's known of its models is the scene's, shared. top: the scene's top object
    it's in (or is). alone: only its root, whose children are put together as parts of their own."""

    @property
    def nodes(self):
        """Every node of it."""
        return list(self.roots) if self.alone else [n for r in self.roots for n in r.walk()]


def room(made: prefabs.Prefab, root: prefabs.Node, alone: bool = False) -> Room:
    """One of a scene's parts, as a prefab of its own."""
    out = Room()
    out.__dict__.update(copy.copy(made).__dict__)
    out.roots, out.alone = [root], alone
    out.top = root
    while out.top.parent is not None:
        out.top = out.top.parent
    return out


def _whole(node: prefabs.Node) -> bool:
    """Is it put together in one go: a model, or an avatar (each with what's on its bones)?"""
    return node.model is not None and node.whose is None or any(s == dressing.AVATAR for s, _ in node.scripts)


def parts_of(root: prefabs.Node) -> list[tuple[prefabs.Node, bool]]:
    """A scene's top object, in the parts it's put together in: [(a node, alone)], in the order Unity has them. One of MOST_IN_ROOM parts
    or fewer is put together whole; a bigger one, a child at a time (and itself alone, when it has a mesh), down to those small enough."""
    seen = {}
    waiting = [(root, False)]
    while waiting:   # (how many meshes each has, those inside first)
        node, done = waiting.pop()
        if done:
            seen[id(node)] = node.seen + sum(seen[id(c)] for c in node.children)
            continue
        waiting.append((node, True))
        waiting += [(c, False) for c in node.children]
    out, waiting = [], [root]
    while waiting:
        node = waiting.pop()
        count = seen.get(id(node), 0)
        if not count:
            continue
        if count <= MOST_IN_ROOM or _whole(node) or not node.children:
            out.append((node, False))
            continue
        if node.seen:
            out.append((node, True))
        waiting += node.children[::-1]
    return out


def _all_texts(lib, product, item, package: Package, tell, stop) -> set[str]:
    """The prefabs and materials it needs read, from each package they're in; everything it names."""
    read, todo = set(), {item.archive}
    while todo:
        for where in todo:
            _read_texts(lib, product, where, package, tell, stop)
        read |= todo
        named, more = _named(package, item.guid)
        todo = more - read
    return named


def prefab(lib, product, item, held, folder: Path, tell, stop, pictures: bool = True, baked: bool = False, only: str = "") -> Unpacked:
    """Everything a prefab (or a scene) needs, taken out into folder, and what it comes to. pictures: its materials' too. baked: a scene's
    baked lighting too. only: of a scene, one object and what's in it, where prefabparts.place_of() says it is. Raises contents.CantOpen."""
    if held.guids is not None:
        return _put_together(item, InProject(lib, product, held), stop, baked, only)
    package = Package(held, item.archive)
    named = _all_texts(lib, product, item, package, lambda part: tell(part * (0.2 if baked else 0.3)), stop)
    if baked:
        _find_lighting(lib, product, item, package, lambda part: tell(0.2 + part * 0.1), stop)
    of = lambda which: [package.items[g] for g in named if g in package.items and package.items[g].kind == which]   # noqa: E731
    models = [i for i in of(contents.MODEL) if i.name.lower().endswith(".fbx")]
    materials = [i.guid for i in of(contents.MATERIAL)]
    early = package.pictures_of(materials) if pictures else []
    early = early if len(early) <= FEW else []
    if models or early:
        package.where.update(contents.take_out(lib, product, [*models, *early], folder / "a", lambda part: tell(0.3 + part * 0.5), stop))
    out = _put_together(item, package, stop, baked, only)
    theirs = dict.fromkeys(ref[0] for n in out.prefab.nodes if n.particles for ref in (n.materials or [])[:1] if ref[0])
    late = [i for i in package.pictures_of(out.used, theirs) if i not in package.where] if pictures else []
    lights = [package.items[g] for g in dict.fromkeys(out.baked.maps if out.baked else ()) if g in package.items]
    lights += [package.items[g] for g in out.more if g in package.items] if pictures else []   # (and those its toggles need, as they change its materials)
    late += [i for i in lights if i.kind == contents.IMAGE and i not in package.where and i not in late]
    if late:
        package.where.update(contents.take_out(lib, product, late, folder / "b", lambda part: tell(0.8 + part * 0.2), stop))
    return out


def _put_together(item, package: Package, stop, baked: bool = False, only: str = "") -> Unpacked:
    """What a prefab comes to, once everything it needs is where the package says. only: as prefab() has it."""
    try:
        made = prefabs.open_prefab(package, item.guid, stop=stop)
    except prefabs.CantOpen as e:
        raise contents.CantOpen(str(e)) from e
    rooms, lit, picked = [], None, None
    if item.kind == contents.SCENE and only:   # (one of its objects: only the models in that are brought in)
        picked = prefabparts.at_place(made, only)
        if picked is None:
            raise contents.CantOpen("That isn't in the scene any more. Choose What's in It again.")
        within = list(picked.walk())
        wanted = {n.mesh[0] for n in within if n.mesh} | {n.model for n in within if n.model}
        made.models = [guid for guid in made.models if guid in wanted]
    if item.kind == contents.SCENE:   # (each top object by itself: a scene can hold several avatars, none of which is another's outfit)
        dressed = dressing.Dressed()
        lit = lightmaps.baked(made, package.data(item.guid, prefabs.MAX_PREFAB) or b"", package.data) if baked else None
        for root in [picked] if picked is not None else made.roots:
            for node, alone in parts_of(root):
                stop()
                part = room(made, node, alone)
                rooms.append((part, dressing.dress(part, package)))
                toggles.begin(rooms[-1][1], part, package, stop)
                dressed.shows.update(rooms[-1][1].shows)
        _let_go(made, package)
    else:
        dressed = dressing.dress(made, package)
        toggles.begin(dressed, made, package, stop)
    used = list(dict.fromkeys(ref[0] for n in (picked.walk() if picked is not None else made.nodes) if n.seen for ref in n.materials or [] if ref[0]))
    missing: dict[str, int] = {}
    for sort in [*made.missing.values(), *("a material" for g in used if g not in package.items and g not in made.parts and g != _DEFAULT)]:
        missing[sort] = missing.get(sort, 0) + 1
    kept = [d.live for d in (dressed, *(d for _, d in rooms)) if d.live is not None]   # (the materials its menu's toggles put on: their pictures are needed too)
    used += [g for g in dict.fromkeys(ref[0] for k in kept for slots in k.worn.values() for refs in slots.values() for ref in refs if ref and ref[0])
             if g in package.items and g not in used]
    out = Unpacked(made, dressed, package, missing, used, rooms, lit)
    out.more = list(dict.fromkeys(guid for k in kept for guid, _ in k.pictures))
    out.picked = picked
    return out


_DEFAULT = "0000000000000000f000000000000000"   # Unity's own materials


def _let_go(made: prefabs.Prefab, package: Package) -> None:
    """Once a scene is worked out, what it no longer needs: the text of its prefabs and of the scene itself (its materials' is read again), and
    its scripts' settings but for its constraints'. A big scene's can be more than the rest of it."""
    for guid in [g for g, item in package.items.items() if g in package.texts and item.kind != contents.MATERIAL]:
        del package.texts[guid]
    for guid in [g for g in package.texts if g not in package.items]:   # (its animators')
        del package.texts[guid]
    for node in made.nodes:
        if node.scripts:
            node.scripts = [s for s in node.scripts if s[0][0] == constraints.VRCHATS or s[0][0].startswith(prefabs.CONSTRAINT)]


def material(lib, product, item, held, folder: Path, tell, stop) -> tuple[dict, Package]:
    """(what a material looks like, its files), with its pictures taken out into folder. Raises contents.CantOpen."""
    package = Package(held, item.archive) if held.guids is None else InProject(lib, product, held)
    if held.guids is None:
        _all_texts(lib, product, item, package, lambda part: tell(part * 0.5), stop)
    look = package.look(item.guid)
    if look is None:
        raise contents.CantOpen("It isn't a material this can read.")
    pictures = package.pictures_of([item.guid]) if held.guids is None else []
    if pictures:
        package.where.update(contents.take_out(lib, product, pictures, folder, lambda part: tell(0.5 + part * 0.5), stop))
    return look, package
