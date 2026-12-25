"""The press kit's logos (site/press.html): Hoard's logo and its mark, as the website's bar draws them, made into
files of their own, each colour written out (the site's take them from its stylesheet), for dark backgrounds and
for light ones, as SVG and as PNG with a see-through background. And its mascot (issue #637): the box from Hoard's
bar (hoard/web/mascot.js), standing still, for dark backgrounds and light ones the same way, and as animated GIFs: one
of a few of its poses, and one of each pose and each moment (promo/mascot_gifs.py's, smaller; with Pillow, from
promo/requirements.txt).

    python3 scripts/make_press_kit.py      writes site/img/press/hoard-*.svg, .png and hoard-mascot*.gif

Run it after the logo changes (scripts/site_chrome.py has it); the files are kept in the repository. The press kit's
download, with these and the screenshots, is made when the site is built (scripts/build_press_kit.py). Needs
Playwright (as the tests do) for the PNGs.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from site_chrome import LOGO, MARK, REPO  # noqa: E402

OUT = REPO / "site" / "img" / "press"
DARK, LIGHT = "#211C18", "#F4EDE3"   # the site's cave and bone: its background and its words, in the dark theme
# name: (the SVG, the outline round its boxes (the background it's on), the word's colour, width of its PNG)
LOGOS = {
    "hoard-logo-on-dark": (LOGO, DARK, LIGHT, 1800),
    "hoard-logo-on-light": (LOGO, DARK, DARK, 1800),   # (the Heap's boxes are outlined in the cave on light too)
    "hoard-mark": (MARK, DARK, None, 1024),
}


def standalone(svg: str, outline: str, word: str | None) -> str:
    """The logo as a file of its own: the outline and the word's colour written in, and no label or size of the
    page's."""
    svg = svg.replace('style="stroke: var(--cave)"', f'stroke="{outline}"')
    svg = svg.replace('<g class="word">', f'<g fill="{word}">') if word else svg
    svg = re.sub(r"<svg [^>]*>", lambda m: re.sub(r' (?:role|aria-label|aria-hidden|width|height)="[^"]*"', "", m[0]),
                 svg, count=1)   # (the page's label and size: the <svg> tag's own, not its boxes')
    svg = re.sub(r'<g class="boxes[^"]*"', "<g", svg)
    svg = re.sub(r' class="hb" data-box="[^"]*" style="[^"]*"', "", svg)   # (what the site's animations move)
    return svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1) + "\n"


WEB = REPO / "hoard" / "web"
# name: (its limbs' colour, the background it's for), as a theme's --bone and --cave give them
MASCOTS = {"hoard-mascot-on-dark": ("#F4EDE3", DARK), "hoard-mascot-on-light": (DARK, LIGHT)}
MASCOT_PNG = 1024   # its PNG's width
MASCOT_GIF = (320, 20)   # a GIF's size and frames a second: small enough for a post


def mascot_svg(page, limbs: str, light: bool) -> str:
    """The mascot standing still (idle, at its clearest) as a file of its own: each part as mascot.css draws it, its
    colours, strokes and turns written in, and what doesn't show left out, so it needs no stylesheet."""
    css, js = (WEB / "mascot.css").read_text("utf-8"), (WEB / "mascot.js").read_text("utf-8")
    page.set_content(f"<style>:root {{ --bone: {limbs}; }}\n{css}</style><div id='m'></div><script>{js}</script>")
    return page.evaluate("""light => {
        const m = document.getElementById('m');
        m.innerHTML = mascotMarkup('idle');
        const svg = m.firstElementChild;
        svg.classList.add('hm-still');
        if (light) svg.classList.add('hm-light');
        const keep = ['fill', 'stroke', 'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'opacity', 'fill-opacity'];
        for (const el of [...svg.querySelectorAll('*')].reverse()) {   // (the innermost first: a part, then its group)
          const cs = getComputedStyle(el);
          if (cs.display === 'none') { el.remove(); continue; }
          if (/^(path|rect|circle|ellipse)$/.test(el.tagName))
            for (const k of keep) el.setAttribute(k, cs.getPropertyValue(k));
          else if (cs.opacity !== '1') el.setAttribute('opacity', cs.opacity);   // (a group's own: the cheeks' blush)
          if (cs.transform && cs.transform !== 'none') {   // (where it's placed and turned: its own transform, or the
            const box = cs.transformBox === 'fill-box' ? el.getBBox() : { x: 0, y: 0 };   // stylesheet's in its place,
            const [ox, oy] = cs.transformOrigin.split(' ').map(parseFloat);                  // about its own point)
            const x = box.x + ox, y = box.y + oy;
            el.setAttribute('transform', x || y ? `translate(${x} ${y}) ${cs.transform} translate(${-x} ${-y})` : cs.transform);
          } else el.removeAttribute('transform');
          el.removeAttribute('class');
        }
        for (const k of ['class', 'data-pose', 'aria-hidden', 'focusable', 'role', 'aria-label']) svg.removeAttribute(k);
        svg.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
        return svg.outerHTML;
    }""", light) + "\n"


def mascot_gifs(page, out: Path) -> list[Path]:
    """The mascot's GIFs, on the dark background: promo/mascot_gifs.py's sampler (hoard-mascot.gif), smaller, a loop of
    each of its poses (hoard-mascot-<pose>.gif), and each of its moments (hoard-mascot-<moment>.gif). None without
    Pillow."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("mascot_gifs", REPO / "promo" / "mascot_gifs.py")
        gifs = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gifs)
        from PIL import Image  # noqa: F401
    except ImportError:
        print("hoard-mascot*.gif: left as they are (they need Pillow: pip install -r promo/requirements.txt)")
        return []
    size, fps = MASCOT_GIF
    page.set_viewport_size({"width": size, "height": size})
    page.set_content(gifs.page_html("dark", size))
    shots, made = [], [out / "hoard-mascot.gif"]
    poses, moments = page.evaluate("() => [MASCOT_POSES, Object.keys(MASCOT_ACT_MS)]")
    loops = {pose: gifs.frames(page, pose, fps) for pose in poses}
    for pose in gifs.SAMPLER:
        shots += [loops[pose][n % len(loops[pose])] for n in range(max(len(loops[pose]), 2 * fps))]
    gifs.save_gif(shots, made[0], fps)
    for name, loop in [*loops.items(), *((act, gifs.moment_frames(page, act, fps)) for act in moments)]:
        made.append(out / f"hoard-mascot-{name}.gif")
        gifs.save_gif(loop, made[-1], fps)
    return made


def main() -> int:
    """Make the press kit's pictures and logos, and its zip."""
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        for name, (svg, outline, word, width) in LOGOS.items():
            text = standalone(svg, outline, word)
            (OUT / f"{name}.svg").write_text(text, "utf-8")
            box = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', text)
            height = round(width * float(box[2]) / float(box[1]))
            page.set_viewport_size({"width": width, "height": height})
            page.set_content(f'<body style="margin:0;background:transparent">'
                             f'{text.replace("<svg ", f"<svg width={width} height={height} ", 1)}</body>')
            page.locator("svg").screenshot(path=str(OUT / f"{name}.png"), omit_background=True)
            print(f"{name}: {width} × {height}")
        for name, (limbs, ground) in MASCOTS.items():
            text = mascot_svg(page, limbs, ground == LIGHT)
            (OUT / f"{name}.svg").write_text(text, "utf-8")
            box = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', text)
            height = round(MASCOT_PNG * float(box[4]) / float(box[3]))
            page.set_viewport_size({"width": MASCOT_PNG, "height": height})
            page.set_content(f'<body style="margin:0;background:transparent">'
                             f'{text.replace("<svg ", f"<svg width={MASCOT_PNG} height={height} ", 1)}</body>')
            page.locator("svg").screenshot(path=str(OUT / f"{name}.png"), omit_background=True)
            print(f"{name}: {MASCOT_PNG} × {height}")
        for path in mascot_gifs(page, OUT):
            print(f"{path.name}: {MASCOT_GIF[0]} × {MASCOT_GIF[0]}")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
