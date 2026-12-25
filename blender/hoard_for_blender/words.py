"""What the add-on says, in Blender's language: English, Japanese or Korean (words.json), as Hoard itself.

Blender translates the labels of buttons and panels by itself once it's been given the words; say() is for text put
together here.
"""
from __future__ import annotations

import json
from pathlib import Path

import bpy

LANGUAGES = {"ja": "ja_JP", "ko": "ko_KR"}   # Hoard's names for them, and Blender's


def say(text: str) -> str:
    """This text in the language Blender is shown in."""
    return bpy.app.translations.pgettext_iface(text)


def start() -> None:
    """Give Blender the words. It looks a button's up as an operator's, and everything else's plainly."""
    held = json.loads((Path(__file__).parent / "words.json").read_text("utf-8"))
    bpy.app.translations.register(__package__, {
        LANGUAGES[lang]: {(context, english): said for english, said in words.items() for context in ("*", "Operator")}
        for lang, words in held.items() if lang in LANGUAGES})


def end() -> None:
    """Take them back."""
    bpy.app.translations.unregister(__package__)
