"""Reading what Unity saves in its own binary form (a scene's baked lighting, say), without Unity.

The editor writes such a file with a description of its own layout: for each kind of object, the name, kind and size of every
field, one inside another. This reads that, and by it the objects someone asks for, as unityyaml has the ones saved as text:
dicts, lists and numbers. Nothing is run, and nothing is made of what's read but those. Files come from downloads anyone could
have made, so every count is checked against what's left of the file, and one that doesn't add up is refused. Plain Python,
shared with Hoard for Blender.
"""
from __future__ import annotations

import struct

MAX_TYPES = 4_000                # kinds of object in one file
MAX_FIELDS = 200_000             # fields in all of a file's kinds of object, with those inside
MAX_OBJECTS = 400_000
MAX_OUTSIDE = 100_000            # other files one names
MAX_DEEP = 40                    # fields inside fields
MAX_VALUES = 8_000_000           # read for one object
OLDEST, NEWEST = 17, 22          # the forms it reads: Unity 2017.3 to 2022 (and 6, which writes the last of them)
ALIGNED = 0x4000                 # (after a field with this mark, what's next begins at a multiple of four)
# The names Unity gives as a place in a list of its own, rather than writing them out: that list, in its order
COMMON = (
    "AABB AnimationClip AnimationCurve AnimationState Array Base BitField bitset bool char ColorRGBA Component data deque double "
    "dynamic_array FastPropertyName first float Font GameObject Generic~Mono GradientNEW GUID GUIStyle int list long~long map Matrix4x4f "
    "MdFour MonoBehaviour MonoScript m_ByteSize m_Curve m_EditorClassIdentifier m_EditorHideFlags m_Enabled m_ExtensionPtr m_GameObject "
    "m_Index m_IsArray m_IsStatic m_MetaFlag m_Name m_ObjectHideFlags m_PrefabInternal m_PrefabParentObject m_Script m_StaticEditorFlags "
    "m_Type m_Version Object pair PPtr<Component> PPtr<GameObject> PPtr<Material> PPtr<MonoBehaviour> PPtr<MonoScript> PPtr<Object> "
    "PPtr<Prefab> PPtr<Sprite> PPtr<TextAsset> PPtr<Texture> PPtr<Texture2D> PPtr<Transform> Prefab Quaternionf Rectf RectInt RectOffset "
    "second set short size SInt16 SInt32 SInt64 SInt8 staticvector string TextAsset TextMesh Texture Texture2D Transform TypelessData "
    "UInt16 UInt32 UInt64 UInt8 unsigned~int unsigned~long~long unsigned~short vector Vector2f Vector3f Vector4f "
    "m_ScriptingClassIdentifier Gradient Type* int2_storage int3_storage BoundsInt m_CorrespondingSourceObject m_PrefabInstance "
    "m_PrefabAsset FileSize Hash128 RenderingLayerMask").replace(" ", "\0").replace("~", " ").encode() + b"\0"
NUMBERS = {"bool": "?", "char": "B", "UInt8": "B", "SInt8": "b", "short": "h", "SInt16": "h", "unsigned short": "H", "UInt16": "H", "int": "i",
           "SInt32": "i", "unsigned int": "I", "UInt32": "I", "Type*": "I", "long long": "q", "SInt64": "q", "unsigned long long": "Q",
           "UInt64": "Q", "FileSize": "Q", "float": "f", "double": "d"}


class Unreadable(ValueError):
    """Why a file can't be read."""


class _Field:
    """A field, as the file describes it: sort (what kind of thing it is), name, an array or not, aligned, and those inside it."""
    __slots__ = ("sort", "name", "array", "aligned", "inside", "number")

    def __init__(self, sort: str, name: str, array: bool, aligned: bool):
        self.sort, self.name, self.array, self.aligned, self.inside = sort, name, array, aligned, []
        self.number = NUMBERS.get(sort)


class _Reader:
    """A place in some bytes, and what's read from there on. Never past the end."""

    def __init__(self, data, at: int, end: int, order: str = "<"):
        self.data, self.at, self.end, self.order = data, at, end, order
        if not 0 <= at <= end <= len(data):
            raise Unreadable("it ends partway")

    def take(self, size: int) -> bytes:
        """The next bytes."""
        if size < 0 or size > self.end - self.at:
            raise Unreadable("it ends partway")
        self.at += size
        return bytes(self.data[self.at - size:self.at])

    def get(self, what: str):
        """The next number (or numbers), as struct names them."""
        got = struct.unpack(self.order + what, self.take(struct.calcsize(self.order + what)))
        return got if len(got) > 1 else got[0]

    def count(self, most: int) -> int:
        """How many of something come next: never more than there could be."""
        n = self.get("i")
        if not 0 <= n <= min(most, self.end - self.at):
            raise Unreadable("it doesn't add up")
        return n

    def words(self, most: int = 4096) -> str:
        """Text that ends with a zero."""
        end = bytes(self.data[self.at:min(self.at + most, self.end)]).find(b"\0")
        if end < 0:
            raise Unreadable("it doesn't add up")
        return self.take(end + 1)[:-1].decode("utf-8", "replace")

    def align(self, begin: int = 0) -> None:
        """On to a multiple of four, counted from begin."""
        self.at = min(self.at + (begin - self.at) % 4, self.end)


class File:
    """A file: unity (the version it's from), objects ({an object's number: what kind it is}), outside (the GUIDs of the other files it
    names, in its order; "" for one of Unity's own); and read(number), an object's fields. Raises Unreadable."""

    def __init__(self, data):
        self.data = data
        top = _Reader(data, 0, len(data), ">")
        meta, size, form, begin = top.get("4I")
        order, _ = top.get("B3s")
        if form == 22:
            meta, size, begin, _ = top.get("Iqqq")
        if not OLDEST <= form <= NEWEST or order not in (0, 1) or size > len(data) or not 0 < begin <= size or meta > size:
            raise Unreadable("it isn't a file Unity saved in its binary form, or it's from a version this doesn't read")
        r = _Reader(data, top.at, min(top.at + meta, len(data)), ">" if order else "<")
        self.form, self.begin, self.order, self.unity = form, begin, r.order, r.words(64)
        _platform, described = r.get("i?")
        if not described:
            raise Unreadable("it doesn't say how it's laid out")
        self.fields = 0
        self.kinds: list[tuple[int, _Field | None]] = [self.kind(r) for _ in range(r.count(MAX_TYPES))]
        self.places: dict[int, tuple[int, int, int]] = {}
        for _ in range(r.count(MAX_OBJECTS)):
            r.align(top.at)
            number, where, long, which = r.get("qqIi" if form >= 22 else "qIIi")
            if not 0 <= which < len(self.kinds) or where < 0 or begin + where + long > len(data):
                raise Unreadable("it doesn't add up")
            self.places[number] = (begin + where, long, which)
        self.objects = {n: self.kinds[which][0] for n, (_, _, which) in self.places.items()}
        for _ in range(r.count(MAX_OUTSIDE)):   # (scripts: not needed)
            r.take(4)
            r.align(top.at)
            r.take(8)
        self.outside = [self.other(r) for _ in range(r.count(MAX_OUTSIDE))]

    def kind(self, r: _Reader) -> tuple[int, _Field | None]:
        """One kind of object: (its number, its fields)."""
        number, _stripped, _script = r.get("i?h")
        r.take(32 if number == 114 else 16)
        count, letters = r.count(MAX_FIELDS - self.fields), r.count(1 << 24)
        self.fields += count
        held = [(*r.get("HBBIIiii"), r.take(8) if self.form >= 19 else b"") for _ in range(count)]
        text = r.take(letters)
        if self.form >= 21:
            r.take(4 * r.count(1 << 24))

        def said(at: int) -> str:
            """A name: from this file's own list of them, or Unity's."""
            names, at = (COMMON, at & 0x7FFFFFFF) if at >> 31 else (text, at)
            end = names.find(b"\0", at)
            return names[at:end].decode("utf-8", "replace") if 0 <= at < end else ""
        above: list[_Field] = []
        for _version, level, flags, sort, name, _size, _index, marks, _ in held:
            field = _Field(said(sort), said(name), bool(flags & 1), bool(marks & ALIGNED))
            if level > min(len(above), MAX_DEEP) or level == 0 and above:
                raise Unreadable("it doesn't add up")
            del above[level:]
            if above:
                above[-1].inside.append(field)
            above.append(field)
        return number, above[0] if above else None

    def other(self, r: _Reader) -> str:
        """Another file this one names, by its GUID: written with each pair of its letters the other way round."""
        r.words()
        guid = r.take(16)
        r.take(4)
        r.words()
        return "".join(f"{b & 15:x}{b >> 4:x}" for b in guid) if any(guid) else ""

    def read(self, number: int, only=None) -> dict:
        """An object's fields. only: the names of those wanted, of its own (the others are passed by)."""
        where, long, which = self.places[number]
        field = self.kinds[which][1]
        if field is None:
            raise Unreadable("it doesn't say how it's laid out")
        self.left = MAX_VALUES
        r, out = _Reader(self.data, where, where + long, self.order), {}
        for one in field.inside:
            if only is not None and len(out) == len(only):
                break
            value = self.value(r, one, where, 0)
            if only is None or one.name in only:
                out[one.name] = value
        return out

    def value(self, r: _Reader, field: _Field, begin: int, deep: int):
        """One field's: a number, words, a list, or a dict of those inside it."""
        self.left -= 1
        if self.left < 0 or deep > MAX_DEEP:
            raise Unreadable("it's too large")
        if field.number:
            out = r.get(field.number)
        elif field.array or field.inside and field.inside[0].array:
            holder = field if field.array else field.inside[0]
            if len(holder.inside) != 2:
                raise Unreadable("it doesn't add up")
            count, one = r.count(1 << 30), holder.inside[1]
            if one.number and not one.aligned:   # (many of one number: all at once)
                self.left -= count if one.number not in "Bb" else 0   # (bytes stay together, no more of them than the file has)
                if self.left < 0:
                    raise Unreadable("it's too large")
                held = r.take(count * struct.calcsize(one.number))
                out = held.decode("utf-8", "replace") if field.sort == "string" else held if one.number in "Bb" else \
                    list(struct.unpack(f"{self.order}{count}{one.number}", held))
            else:
                out = [self.value(r, one, begin, deep + 1) for _ in range(count)]
            if holder.aligned:
                r.align(begin)
        elif field.sort == "TypelessData":
            out = r.take(r.count(1 << 30))
        else:
            out = {f.name: self.value(r, f, begin, deep + 1) for f in field.inside}
        if field.aligned:
            r.align(begin)
        return out
