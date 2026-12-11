"""Hoard's design tokens (issue #466): every theme's colours in light and dark, the kinds of file's, the colour-blind
store colours and the fonts, from hoard/themes.py, as one file in the Design Tokens Community Group's format
(design/tokens.json). Figma (as variables, through a tokens import) and Canva (a brand kit's colours and fonts) read
what's in it, so a design made there uses Hoard's own colours. docs/DESIGN-ASSETS.md says how.

    python3 scripts/export_design_tokens.py           writes design/tokens.json
    python3 scripts/export_design_tokens.py --check   says whether it's what hoard/themes.py has (1 if not)

The file carries the Hoard version its colours were last changed in (--check leaves the version out, so a new
version alone doesn't make it out of date); git's history of design/ is each archived revision, with its commit.
Standard library only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from hoard import __version__, themes  # noqa: E402

OUT = REPO / "design" / "tokens.json"
# What each of a theme's colours is for (hoard/themes.py says the same, above KEYS)
ROLES = {"cave": "the page", "ledge": "panels and tiles' ground", "stone": "hover", "seam": "lines",
         "bone": "text", "dust": "quieter text", "gold": "the accent: yours, or do this", "gold-ink": "text on the accent",
         "gold-text": "the accent as text", "warn": "problems", "local": "Local, your own files"}
FONTS = {"display": ("Dela Gothic One", "headings and the wordmark (400)"),
         "body": ("Zen Maru Gothic", "everything else (500, and 700 for bold)")}


def colour(value: str, description: str | None = None) -> dict:
    """One colour token."""
    token = {"$type": "color", "$value": value}
    if description:
        token["$description"] = description
    return token


def tokens() -> dict:
    """Every token, grouped as Figma's and Canva's imports read them: colour/theme/mode/name."""
    looks = {**themes.THEMES, "fall": themes.FALL}
    out = {
        "$description": f"Hoard {__version__}'s colours and fonts (hoard/themes.py, issue #466).",
        "$extensions": {"hoard": {"version": __version__, "source": "hoard/themes.py",
                                  "made_by": "scripts/export_design_tokens.py"}},
        "color": {},
        "font": {name: {"$type": "fontFamily", "$value": family, "$description": what}
                 for name, (family, what) in FONTS.items()},
    }
    for key, look in looks.items():
        out["color"][key] = {"$description": f"{look['name']}: {look['mood']}"}
        for mode in ("dark", "light"):
            values = look[mode]
            out["color"][key][mode] = {
                name: colour(values[name], ROLES.get(name) or (f"{name}'s store colour" if name in themes.STORES else None))
                for name in themes.KEYS if isinstance(values.get(name), str) and values[name].startswith("#")}
    out["color"]["kind"] = {"$description": "Each kind of file's colour, the same in every theme (Disk space's charts)"}
    for mode in ("dark", "light"):
        out["color"]["kind"][mode] = {kind: colour(value) for kind, value in themes.KIND_COLOURS[mode].items()}
    out["color"]["colourblind-stores"] = {"$description": "Store colours easier to tell apart with colour blindness "
                                                          "(Okabe and Ito), as Settings offers them"}
    for mode in ("dark", "light"):
        out["color"]["colourblind-stores"][mode] = {s: colour(v) for s, v in themes.COLOURBLIND[mode].items()}
    return out


def text() -> str:
    """The file, as written."""
    return json.dumps(tokens(), indent=1, ensure_ascii=False) + "\n"


def same(a: dict, b: dict) -> bool:
    """Are two token files the same, but for the Hoard version each says it was made in?"""
    def bare(t):
        """The tokens without their version."""
        t = json.loads(json.dumps(t))
        t.get("$extensions", {}).get("hoard", {}).pop("version", None)
        t["$description"] = ""
        return t
    return bare(a) == bare(b)


def main(argv: list[str]) -> int:
    """Write the tokens (only when they changed, so the version says when they last did), or check they're current."""
    try:
        kept = json.loads(OUT.read_text("utf-8"))
    except (OSError, ValueError):
        kept = None
    if "--check" in argv:
        if kept is None or not same(kept, tokens()):
            print("design/tokens.json isn't what hoard/themes.py has: run python3 scripts/export_design_tokens.py")
            return 1
        return 0
    if kept is not None and same(kept, tokens()):
        print(f"{OUT.relative_to(REPO)} is current (Hoard {kept['$extensions']['hoard']['version']}'s colours)")
        return 0
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(text(), "utf-8")
    print(f"Wrote {OUT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
