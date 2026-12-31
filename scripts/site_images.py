"""Smaller copies of the website's screenshots: python scripts/site_images.py

The screenshots (scripts/screenshots.py, copied to site/img/<part>-<theme>.webp) are 1600 pixels wide, sharp on a
wide screen at twice the pixels, but most of that is thrown away on a phone or in the two-column tour (Lighthouse:
"Improve image delivery", 450 KB more than needed on a phone). This writes <part>-<theme>-800.webp and -1200.webp
beside each, which the pages list in srcset, so the browser takes the smallest that's still sharp. It makes the
copies that are missing; after replacing a screenshot, run it with --all. --check says whether any is missing.

The website's pages in another language show Hoard in it, from a folder of their own (img/pt-br/). To put a new set there:
python scripts/screenshots.py PRODUCTS OUT --lang=pt-BR, then python scripts/site_images.py --from=OUT --lang=pt-BR.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_translations import LANGS  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
IMG = REPO / "site" / "img"
WIDTHS = (800, 1200)


def screenshots() -> list[Path]:
    """The full-size screenshots: <part>-dark.webp and <part>-light.webp, the other languages' too."""
    folders = [IMG, *(IMG / info["folder"] for info in LANGS.values())]
    return sorted(p for folder in folders for p in folder.glob("*.webp") if p.stem.endswith(("-dark", "-light")))


def take(taken: Path, lang: str) -> list[str]:
    """Put screenshots.py's pictures in a language where its pages look for them, at each size: those of the screenshots
    the English pages show, by the same names. Returns the ones it has none of."""
    folder, none = IMG / LANGS[lang]["folder"], []
    folder.mkdir(exist_ok=True)
    for shot in sorted(IMG.glob("*.webp")):
        name = shot.stem.removesuffix("-800").removesuffix("-1200")
        file = taken / f"{name}-{lang}{shot.stem.removeprefix(name)}.webp"
        if file.is_file():
            shutil.copy2(file, folder / shot.name)
        else:
            none.append(shot.name)
    return none


def copy_of(shot: Path, width: int) -> Path:
    """A screenshot's smaller copy for the website, at that width."""
    return shot.with_name(f"{shot.stem}-{width}.webp")


def main(argv: list[str]) -> int:
    """Make the website's smaller copies of the screenshots (or only check they're there, with --check); or put the
    screenshots of another language in place (--from=OUT --lang=pt-BR)."""
    given = dict(a[2:].split("=", 1) for a in argv if a.startswith("--") and "=" in a)
    if "from" in given:
        none = take(Path(given["from"]), given["lang"])
        print(f"Not in {given['from']}: {', '.join(none)}" if none else "Every screenshot is in place.")
        return 0
    stale = [copy_of(s, w) for s in screenshots() for w in WIDTHS if "--all" in argv or not copy_of(s, w).is_file()]
    if "--check" in argv:
        if stale:
            print("Missing: " + ", ".join(p.name for p in stale) + ". Run python3 scripts/site_images.py.")
            return 1
        return 0
    from PIL import Image
    for out in stale:
        shot = out.with_name(out.stem.rsplit("-", 1)[0] + ".webp")
        width = int(out.stem.rsplit("-", 1)[1])
        with Image.open(shot) as im:
            im.resize((width, round(im.height * width / im.width)), Image.Resampling.LANCZOS).save(out, quality=82, method=6)
        print(f"{out.name}: {out.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
