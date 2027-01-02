"""The tools of yours that refit an outfit for another avatar, which Hoard can hand one to: Vulpes Tailoring (a Blender add-on) and
Kisetter (in Unity). Hoard has neither and copies nothing of them: it only looks for the copy you've installed yourself, and does
nothing with a tool that isn't there. No Blender in this file: it only reads names and folders.
"""
from __future__ import annotations

import re
from pathlib import Path

VULPES = "vulpes_tailoring"      # the add-on's module, as Blender has it (in bl_ext.<repository>. once it's an extension)
# Where Kisetter's unitypackage puts it in a project (or where you may have moved it), and its code, a Kisetter*.dll in one of
# its folders. By what's there, not by a version: its files may be named or placed a little differently in another.
KISETTER = (("Assets", "@Eden_Tools", "Kisetter"), ("Assets", "Kisetter"))
KISETTER_DEEP = 3                # folders down, in Kisetter's, that its code is looked for
CUSTOM = "Custom_Variant"        # Vulpes' bases of your own making, which need meshes of yours that only its own tab takes
SHORTEST = 4                     # letters: a base's name shorter than this isn't looked for in a product's


def vulpes_in(modules) -> str | None:
    """The module of Vulpes Tailoring among the add-ons that are switched on, or None when it isn't one of them."""
    return next((m for m in modules if m == VULPES or m.endswith("." + VULPES)), None)


def kisetter_in(project: Path) -> bool:
    """Is Kisetter in this Unity project? Only where its unitypackage puts it, with its code there, and through no link, so a folder
    of that name with nothing of Kisetter's in it, or one that leads out of the project, isn't taken for it."""
    for where in KISETTER:
        at, linked = Path(project), False
        for part in where:
            at = at / part
            linked = linked or at.is_symlink()
        if not linked and at.is_dir() and _has_code(at, KISETTER_DEEP):
            return True
    return False


def _has_code(folder: Path, deep: int) -> bool:
    """Is one of Kisetter's .dll files in this folder, or in one inside it, no more than deep down and through no link?"""
    try:
        inside = list(folder.iterdir())
    except OSError:
        return False
    for f in inside:
        if f.is_symlink():
            continue
        if f.is_file() and f.suffix.lower() == ".dll" and f.name.lower().startswith("kisetter"):
            return True
    return deep > 0 and any(_has_code(f, deep - 1) for f in inside if not f.is_symlink() and f.is_dir())


def bases(items) -> list[tuple[str, str]]:
    """Vulpes' bases as its own list has them, (what it calls each, its name), without the ones of your own making."""
    return [(key, name) for key, name, *_ in items if key and not key.startswith(CUSTOM)]


def _letters(text: str) -> str:
    """Only the letters and digits, in lower case, so "Northern Aspil" and "NorthernAspil" are the same."""
    return re.sub(r"[\W_]+", "", text.casefold())


def _words(text: str) -> set[str]:
    """Each word, in lower case, a name's own parts too ("NorthernAspil_Fem": northern, aspil, fem)."""
    return {w.casefold() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", text)}


def guess(bases_: list[tuple[str, str]], *said: str) -> str | None:
    """Which of Vulpes' bases something is for, from what it says of itself (the product it came from, and its own name): the one
    whose name is in them, with most of its other words there too ("NorthernAspil_Fem" over "NorthernAspil_Masc" for "Aspil fem
    hoodie"). None when none is, or two fit as well as each other, so you choose."""
    letters, words = _letters(" ".join(said)), set().union(*(_words(s) for s in said)) if said else set()
    best: list[tuple[int, int, str]] = []
    for key, name in bases_:
        first, *more = re.split(r"[_\s]+", name.strip()) or [""]
        if len(_letters(first)) < SHORTEST or _letters(first) not in letters:
            continue
        score = (len(_letters(first)), sum(1 for w in more for p in _words(w) if p in words))
        best.append((*score, key))
    if not best:
        return None
    top = max(b[:2] for b in best)
    ties = [b for b in best if b[:2] == top]
    return ties[0][2] if len(ties) == 1 else None


def reason(said: str) -> str:
    """What an operator that stopped said, without what Blender wraps it in: the last line of its traceback, with no name of its
    exception before it."""
    lines = [line.strip() for line in said.splitlines() if line.strip() and not line.strip().startswith("Location:")]
    last = lines[-1] if lines else ""
    return re.sub(r"^(?:Error: )?(?:Python: )?(?:[A-Za-z_][\w.]*(?:Error|Exception)?: )?", "", last).strip()
