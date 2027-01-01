"""What the add-on says, in Blender's language: English, Japanese, Korean or Brazilian Portuguese (words.json), as Hoard itself.

Blender translates the labels of buttons and panels by itself once it's been given the words; say() is for text put
together here.

Blender's own words come first when it has some for the same English, and they can mean something else ("Project" is a
projection to it). So ours are under a name of our own as well (OWN), which Blender has none under: say() looks there, and
so does a setting that's told to (translation_context=words.OWN), as one Blender has a word for has to be.
"""
from __future__ import annotations

import json
from pathlib import Path

import bpy

LANGUAGES = {"ja": "ja_JP", "ko": "ko_KR", "pt-BR": "pt_BR"}   # Hoard's names for them, and Blender's
OWN = "Hoard"


def say(text: str) -> str:
    """This text in the language Blender is shown in."""
    said = bpy.app.translations.pgettext_iface(text, OWN)
    return said if said != text else bpy.app.translations.pgettext_iface(text)


def start() -> None:
    """Give Blender the words. It looks a button's up as an operator's, and everything else's plainly."""
    held = json.loads((Path(__file__).parent / "words.json").read_text("utf-8"))
    bpy.app.translations.register(__package__, {
        LANGUAGES[lang]: {(context, english): said for english, said in words.items() for context in ("*", "Operator", OWN)}
        for lang, words in held.items() if lang in LANGUAGES})


def end() -> None:
    """Take them back."""
    bpy.app.translations.unregister(__package__)
