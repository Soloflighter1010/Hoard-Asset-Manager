"""Reading what Unity saves as text (a prefab, a scene, a material, a .meta) without Unity.

Unity writes a small, regular part of YAML: a file is a list of objects, each with its kind, its number and its fields.
This reads those and nothing else: no tags of its own, no anchors, nothing that could run or build anything. Every value
is text, a list or a dict; num() reads a number. Files come from downloads anyone could have made, so what's too deep or
too big is refused, and what can't be made sense of is passed by. Plain Python, shared with Hoard for Blender.
"""
from __future__ import annotations

import json
import re

MAX_DEPTH = 60                   # how deep an object's fields go
MAX_OBJECTS = 400_000            # objects in one file

_HEAD = re.compile(r"^--- !u!(\d+) &(-?\d+)([^\n]*)$", re.M)
_KEY = re.compile(r"([^\s:{}\[\]\"'][^:]*|\"[^\"]*\"|'[^']*'):(?: (.*)|)$")
_FLAT = re.compile(r"\s*([^,:{}\[\]]+?)\s*:\s*([^,{}\[\]\"']*?)\s*(?:,|$)")


class Unreadable(ValueError):
    """This isn't text Unity wrote, or not text this reads."""


def unquoted(value: str) -> str:
    """A value as Unity writes it, as itself: one with a character YAML would misread is in quotes, and Japanese and
    Korean are \\uXXXX in them."""
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        try:
            return json.loads(re.sub(r"\\x([0-9A-Fa-f]{2})", r"\\u00\1", value), strict=False)
        except ValueError:
            return value[1:-1]
    if len(value) >= 2 and value[0] == value[-1] == "'":
        return value[1:-1].replace("''", "'")
    return value


def num(value, otherwise: float = 0.0) -> float:
    """A number from a value, or otherwise."""
    try:
        out = float(value)
    except (TypeError, ValueError):
        return otherwise
    return out if out == out and abs(out) < 1e30 else otherwise


def whole(value, otherwise: int = 0) -> int:
    """A whole number from a value (a fileID, which a float can't hold), or otherwise."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return otherwise


def _flow(text: str):
    """{fileID: 1, guid: ab, type: 3}, [a, b], {} or []."""
    inner = text.strip()
    if inner in ("{}", "[]"):
        return {} if inner == "{}" else []
    if inner[:1] == "{" and inner[-1:] == "}" and "{" not in inner[1:] and "[" not in inner and '"' not in inner and "'" not in inner:
        return {k: v for k, v in _FLAT.findall(inner[1:-1])}
    return _nested(inner, 0, 0)[0]


def _nested(text: str, at: int, deep: int):
    """A flow value with others in it, or with quotes."""
    if deep > MAX_DEPTH:
        raise Unreadable("it's too deep")
    opened, out = text[at], {} if text[at] == "{" else []
    at += 1
    while at < len(text):
        while at < len(text) and text[at] in " ,\t":
            at += 1
        if at >= len(text) or text[at] in "}]":
            return out, at + 1
        key = None
        if opened == "{":
            end = text.find(":", at)
            if end < 0:
                break
            key, at = unquoted(text[at:end]), end + 1
            while at < len(text) and text[at] == " ":
                at += 1
            if at >= len(text):
                break
        if text[at] in "{[":
            value, at = _nested(text, at, deep + 1)
        elif text[at] in "\"'":
            quote, end = text[at], at + 1
            while end < len(text) and (text[end] != quote or (quote == '"' and text[end - 1] == "\\")):
                end += 1
            value, at = unquoted(text[at:end + 1]), end + 1
        else:
            end = at
            while end < len(text) and text[end] not in ",}]":
                end += 1
            value, at = text[at:end].strip(), end
        if key is None:
            out.append(value)
        else:
            out[key] = value
    return out, at


class _Reader:
    """One object's lines, read into dicts, lists and text."""

    def __init__(self, lines: list[str]):
        self.lines, self.at = lines, 0

    def scalar(self, text: str, indent: int):
        """A value on its key's line, with the lines it goes on over (deeper than indent)."""
        first, lines = text[:1], self.lines
        if first in "{[" and first:
            while text.count("{") + text.count("[") > text.count("}") + text.count("]") and self.at < len(lines):
                text += " " + lines[self.at].strip()
                self.at += 1
            return _flow(text)
        if first in "\"'" and first:
            while not (len(text) > 1 and self._closed(text, first)) and self.at < len(lines):
                more = lines[self.at].strip()
                text = (text[:-1] if first == '"' and text.endswith("\\") else text + (" " if more else "\n")) + more
                self.at += 1
            return unquoted(text)
        while self.at < len(lines) and lines[self.at].strip() and len(lines[self.at]) - len(lines[self.at].lstrip(" ")) > indent:
            text += " " + lines[self.at].strip()
            self.at += 1
        return text

    @staticmethod
    def _closed(text: str, quote: str) -> bool:
        """Does a quoted value end here?"""
        body = text[1:]
        if not body.endswith(quote):
            return False
        if quote == "'":
            return (len(body) - len(body.rstrip("'"))) % 2 == 1
        inner = body[:-1]
        return (len(inner) - len(inner.rstrip("\\"))) % 2 == 0

    def block(self, indent: int, deep: int = 0):
        """The fields, or the list, at this indent."""
        if deep > MAX_DEPTH:
            raise Unreadable("it's too deep")
        line = self.lines[self.at]
        return self.items(indent, deep) if line[indent:indent + 2] in ("- ", "-") else self.fields(indent, deep)

    def _after(self, indent: int, deep: int):
        """What a key with nothing on its line has: the fields under it, a list (as deep as the key itself, as Unity writes
        one), or nothing."""
        while self.at < len(self.lines) and not self.lines[self.at].strip():
            self.at += 1
        if self.at >= len(self.lines):
            return ""
        line = self.lines[self.at]
        inner = len(line) - len(line.lstrip(" "))
        if inner > indent:
            return self.block(inner, deep + 1)
        if inner == indent and line[indent:indent + 2] in ("- ", "-"):
            return self.items(indent, deep + 1)
        return ""

    def fields(self, indent: int, deep: int) -> dict:
        """key: value, line after line."""
        out, lines = {}, self.lines
        while self.at < len(lines):
            line = lines[self.at]
            if not line.strip():
                self.at += 1
                continue
            if len(line) - len(line.lstrip(" ")) != indent or line[indent:indent + 2] == "- ":
                break
            found = _KEY.match(line, indent)
            self.at += 1
            if not found:
                continue
            key, value = found[1], found[2]
            key = unquoted(key) if key[0] in "\"'" else key
            out[key] = self.scalar(value, indent) if value else self._after(indent, deep)
        return out

    def items(self, indent: int, deep: int) -> list:
        """- one after another."""
        out, lines = [], self.lines
        while self.at < len(lines):
            line = lines[self.at]
            if len(line) - len(line.lstrip(" ")) != indent or line[indent:indent + 2] not in ("- ", "-"):
                break
            rest = line[indent + 2:]
            if rest[:1] not in ("{", "[", '"', "'") and (rest.startswith("- ") or _KEY.match(rest)):
                lines[self.at] = " " * (indent + 2) + rest
                out.append(self.block(indent + 2, deep + 1))
                continue
            self.at += 1
            out.append(self.scalar(rest, indent) if rest.strip() else self._after(indent + 1, deep))
        return out


def read(text: str) -> dict:
    """The fields of a file that's one object with no head of its own (a .meta)."""
    lines = [line for line in text.splitlines() if not line.startswith(("%", "---"))]
    return _Reader(lines).fields(0, 0) if lines else {}


class Thing:
    """One object of a file: kind (Unity's number for what it is: 1, a GameObject), id (its number in the file), stripped
    (only a stand-in for one that's in a prefab this one uses), and its fields, read when they're first asked for."""
    __slots__ = ("kind", "id", "stripped", "_text", "_fields")

    def __init__(self, kind: int, id_: int, stripped: bool, text: str):
        self.kind, self.id, self.stripped, self._text, self._fields = kind, id_, stripped, text, None

    @property
    def fields(self) -> dict:
        """What it says, under its kind's name."""
        if self._fields is None:
            held = _Reader(self._text.splitlines()).fields(0, 0)
            inner = next(iter(held.values()), None)
            self._fields, self._text = inner if isinstance(inner, dict) else {}, ""
        return self._fields

    def forget(self) -> None:
        """Let go of what it says, once that's been read."""
        self._fields, self._text = {}, ""

    def mentions(self, word: str) -> bool:
        """Does its text have this in it, before its fields are read? (False once they have been.)"""
        return word in self._text

    @property
    def script(self) -> tuple[str, int]:
        """The script a MonoBehaviour runs: its GUID, and its number in the .dll that GUID can be."""
        held = self.fields.get("m_Script")
        return (str(held.get("guid", "")), whole(held.get("fileID"))) if isinstance(held, dict) else ("", 0)


def objects(text: str) -> list[Thing]:
    """A file's objects. Raises Unreadable for one that isn't Unity's text (a prefab can be saved as binary)."""
    if not text.lstrip("\ufeff").startswith("%YAML"):
        raise Unreadable("it isn't saved as text")
    heads = list(_HEAD.finditer(text))
    if len(heads) > MAX_OBJECTS:
        raise Unreadable("it has too many objects")
    ends = [h.start() for h in heads[1:]] + [len(text)]
    return [Thing(int(h[1]), int(h[2]), "stripped" in h[3], text[h.end():end]) for h, end in zip(heads, ends)]
