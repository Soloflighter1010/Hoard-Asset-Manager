"""The Hoard Ready badge: for a creator's product page, when what they sell carries an asset-manifest.json that checks
out (docs/ASSET-MANIFEST.md). Hoard's logo (the Heap and its wordmark) and a gold READY tag, drawn in code, as the
banners and social cards are: no picture of anyone's product.

    python3 scripts/make_ready_badge.py           writes site/img/hoard-ready{,-light}.svg and .png
    python3 scripts/make_ready_badge.py --check   says whether the SVGs are what this script draws (1 if not)

The SVGs carry the one font they use (Dela Gothic One, cut down to the site's characters, under the SIL Open Font
License, which allows embedding it), so they look the same wherever they're shown, as an image or not. The PNGs
(776 x 160, for stores that take only pictures) are drawn from them by Playwright's Chromium, as the tests use.
"""
from __future__ import annotations

import base64
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
from hoard import heap  # noqa: E402

OUT = REPO / "site" / "img"
FONT = REPO / "site" / "fonts" / "DelaGothicOne-Regular.woff2"
CAVE, BONE, GOLD = "#211C18", "#F4EDE3", "#F0B429"
WIDTH, HEIGHT = 388, 80   # (the wordmark ends at x 232; READY is 85 wide)
LABEL = "Hoard Ready: this asset comes with an asset-manifest.json Hoard reads"
VARIANTS = {"hoard-ready": (CAVE, BONE), "hoard-ready-light": (BONE, CAVE)}   # (its background, its words)


def badge(background: str, words: str) -> str:
    """The badge as an SVG file: the logo, its outlines in the badge's own background as the site draws it, and the
    READY tag, with a tick, in Hoard's gold."""
    font = base64.b64encode(FONT.read_bytes()).decode("ascii")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" '
            f'role="img" aria-label="{LABEL}">\n'
            f'<!-- Hoard Ready (hoard.furryup.link/manifest.html). Dela Gothic One: SIL Open Font License 1.1 -->\n'
            f'<style>@font-face{{font-family:"Dela Gothic One";src:url(data:font/woff2;base64,{font}) format("woff2")}}'
            f'.r{{font:18px "Dela Gothic One",sans-serif;letter-spacing:.06em}}</style>\n'
            f'<rect x="1.5" y="1.5" width="{WIDTH - 3}" height="{HEIGHT - 3}" rx="18" fill="{background}" '
            f'stroke="{GOLD}" stroke-width="3"/>\n'
            f'<g transform="translate(10 8)"><g class="boxes">\n{heap.boxes_svg(heap.FULL, background, indent="  ")}\n</g>'
            f'<g class="word" fill="{words}">{heap.word()}</g></g>\n'
            f'<rect x="246" y="24" width="129" height="32" rx="10" fill="{GOLD}"/>\n'
            f'<path d="M258 40.5 l5 5 9-10" fill="none" stroke="{CAVE}" stroke-width="3.2" stroke-linecap="round" '
            f'stroke-linejoin="round"/>\n'
            f'<text class="r" x="278" y="47" fill="{CAVE}">READY</text>\n'
            '</svg>\n')


def check() -> int:
    """1 when an SVG isn't what badge() draws (it's drawn again with this script), else 0."""
    wrong = [n for n, (bg, fg) in VARIANTS.items() if not (OUT / f"{n}.svg").is_file()
             or (OUT / f"{n}.svg").read_text("utf-8") != badge(bg, fg)]
    if wrong:
        print("Not the badge this script draws: " + ", ".join(wrong) + ". Run python3 scripts/make_ready_badge.py.")
    return 1 if wrong else 0


def main(argv: list[str]) -> int:
    """Write the SVGs, then draw each as a PNG at twice its size, its corners see-through."""
    if "--check" in argv:
        return check()
    from playwright.sync_api import sync_playwright
    for name, (bg, fg) in VARIANTS.items():
        (OUT / f"{name}.svg").write_text(badge(bg, fg), "utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(device_scale_factor=2, viewport={"width": WIDTH + 40, "height": HEIGHT + 40})
        for name in VARIANTS:
            page.set_content(f'<body style="margin:20px;background:transparent">{(OUT / f"{name}.svg").read_text("utf-8")}</body>')
            page.wait_for_function("document.fonts.status === 'loaded'")
            page.locator("svg").screenshot(path=str(OUT / f"{name}.png"), omit_background=True)
        browser.close()
    print("Wrote " + ", ".join(f"site/img/{n}.svg and .png" for n in VARIANTS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
