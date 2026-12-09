"""Hoard's design parts for Figma and Canva (issue #466): the Settings switch and a product tile, in their states, in
light and dark, drawn from the pages themselves, so they're the components as Hoard shows them.

    python3 scripts/export_design_parts.py           writes design/parts-dark.svg, design/parts-light.svg, design/parts.pdf
    python3 scripts/export_design_parts.py --check   says whether they're what the pages draw now (1 if not)
    ... --shots FOLDER                               also saves a picture of each sheet as the page drew it

It serves the style guide (/styleguide) as Hoard does, in the Hoard theme, Standard style, in Dark and then Light. On
it, the Settings switch is ui/Settings.svelte's own, mounted as Settings mounts it (HoardUI.settings.frame), each in
one of its states; the tiles are the Library's (hoard/web/library.html's .slot), as the style guide shows them. They're
laid out on a sheet with their states named, and scripts/design_parts.js writes the sheet out as SVG for Figma: its
boxes as shapes with their colours and corners, its words as text in Hoard's fonts, its icons as paths. The PDF, for
Canva, is the two SVGs printed by the same browser, a page each, so its words stay text too.

Each sheet says the Hoard version it was drawn in; its <metadata> also says the commit. They're rewritten only when
a colour, a word, a font or a part changes (--check compares those, not where each lands to the pixel), so a new
version alone doesn't mark them out of date. Git's history of design/ is each archived revision. Needs Playwright's
Chromium (python -m playwright install chromium); docs/DESIGN-ASSETS.md says what's done with them.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
if __name__ == "__main__":   # a Hoard of its own, so nothing of yours is drawn (the tests give it theirs)
    _data = tempfile.TemporaryDirectory(prefix="hoard-design-parts-")
    os.environ["HOARD_DATA_DIR"] = str(Path(_data.name) / "data")
from hoard import __version__  # noqa: E402

OUT = REPO / "design"
MODES = ("dark", "light")
SVG = {mode: OUT / f"parts-{mode}.svg" for mode in MODES}
PDF = OUT / "parts.pdf"
DRAW = REPO / "scripts" / "design_parts.js"
THEME = "hoard"
# The switch's states: the Features part whose switch shows it, and what the state is
SWITCHES = [("local", "On"), ("wishlists", "Off"), ("prices", "Off, with the part it's in"),
            ("projects", "Keyboard focus")]
TURNED_OFF = {"wishlists": False}   # (Prices is in Wishlists: off with it, its switch greyed)
# The tile's states: the style guide's tile that shows it (by its name), and what the state is
TILES = [("Rusk", "Downloaded, new"), ("Winter Hoodie", "Copies stacked, a gift"), ("Fox Ears", "Not downloaded yet"),
         ("Shader Pack", "Chosen, archived")]
# Each part's layers, named as Figma shows them
LAYERS = {".set-switch": "Switch row", ".set-switch-words": "Words", ".set-switch-words b": "Name",
          ".set-switch-words small": "About", ".set-switch-words .set-needs": "Needs", "input": "Switch",
          ".slot": "Tile", ".art": "Picture", ".ph": "Placeholder", ".ph b": "Initials", ".notch": "Store spine",
          ".ondisk-mark": "Downloaded mark", ".badges": "Badges", ".badge": "Badge", ".nm-t": "Name", ".cr": "Creator"}

SHEET = r"""
([version, mode, switches, off, tiles, layers]) => {
  // Settings' frame, as Settings draws it, its Features card with each part's switch
  const panel = document.createElement('div');
  panel.innerHTML = '<div class="set-body"></div><div id="setFrame"></div>';
  document.body.append(panel);
  HoardUI.settings.frame(panel, { on: off, tr: (s, ...a) => s.replace(/\{(\d)\}/g, (m, i) => a[i]) });   // (in English)
  const card = panel.querySelector('#card-features');
  const tile = name => [...document.querySelectorAll('#tiles ~ .sg-item .slot')].find(s => s.querySelector('.nm-t').textContent === name);
  const sheet = document.createElement('div');
  sheet.id = 'dp';
  sheet.dataset.layer = 'Sheet';
  const say = (tag, cls, text, layer) => { const el = document.createElement(tag); el.className = cls; el.textContent = text; el.dataset.layer = layer; return el; };
  sheet.append(say('p', 'dp-stamp', `Hoard ${version} · Hoard theme, ${mode === 'dark' ? 'Dark' : 'Light'}`, 'Stamp'),
    say('h2', 'dp-h', 'Settings switch', 'Heading'),
    say('p', 'dp-src', "ui/Settings.svelte: Features, and every setting that's one thing on or off", 'Source'));
  const row = (cls, layer) => { const el = document.createElement('div'); el.className = 'dp-row ' + cls; el.dataset.layer = layer; return el; };
  const sw = row('dp-switches', 'Settings switch');
  for (const [key, what] of switches) {
    const state = row('dp-state', `Settings switch / ${what}`), ground = card.cloneNode(false), list = document.createElement('div');
    ground.removeAttribute('id');
    ground.dataset.layer = 'Card';
    list.className = card.querySelector('.set-switches').className;
    list.dataset.layer = 'Rows';
    list.append(card.querySelector(`[data-feature-switch="${key}"]`));
    ground.append(list);
    state.append(say('p', 'dp-cap', what, 'State'), ground);
    sw.append(state);
  }
  const tl = row('dp-tiles', 'Product tile');
  for (const [name, what] of tiles) {
    const state = row('dp-state', `Product tile / ${what}`), grid = document.createElement('div');
    grid.className = 'grid';
    grid.dataset.layer = 'Grid';
    grid.append(tile(name).cloneNode(true));
    state.append(say('p', 'dp-cap', what, 'State'), grid);
    tl.append(state);
  }
  sheet.append(sw, say('h2', 'dp-h', 'Product tile', 'Heading'),
    say('p', 'dp-src', "The Library's and Downloads' tiles: hoard/web/library.html, .slot", 'Source'), tl);
  for (const [sel, name] of Object.entries(layers)) for (const el of sheet.querySelectorAll(sel)) el.dataset.layer = name;
  for (const el of sheet.querySelectorAll('input')) el.dataset.layerAfter = 'Knob';
  const style = document.createElement('style');
  style.textContent = `
    body > :not(#dp, style) { display: none !important; }
    #dp *, #dp *::before, #dp *::after { animation: none !important; transition: none !important; }   /* (at rest) */
    body { margin: 0; padding: 0; background: var(--cave); }
    #dp { position: absolute; left: 0; top: 0; width: 856px; padding: 28px 36px 36px; background: var(--cave);
      color: var(--bone); font: 500 14px var(--body); }
    #dp .dp-stamp { margin: 0; color: var(--dust); font: 500 12px var(--body); }
    #dp .dp-h { margin: 22px 0 2px; font: 400 24px/1.25 var(--display); color: var(--bone); }
    #dp .dp-src { margin: 0 0 14px; color: var(--dust); font: 500 13px var(--body); }
    #dp .dp-row.dp-switches { display: grid; grid-template-columns: 1fr 1fr; gap: 16px 24px; }
    #dp .dp-row.dp-tiles { display: grid; grid-template-columns: repeat(4, 172px); gap: 16px 40px; }   /* (clear of the glow) */
    #dp .dp-cap { margin: 0 0 8px; color: var(--dust); font: 700 12.5px var(--body); }
    #dp .set-card { margin: 0; }
    #dp .set-switches { border-top: 0; }   /* (its line is under the card's heading, not drawn here) */
    #dp .grid { grid-template-columns: 172px; padding-top: 10px; }`;
  document.body.append(style);
  document.body.append(sheet);
  sheet.querySelector('[data-feature-switch="projects"] input').focus({ focusVisible: true });
  return sheet.querySelector('[data-feature-switch="projects"] input').matches(':focus-visible');
}
"""


def commit() -> str:
    """The commit the parts were drawn from ('' outside a git checkout)."""
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def render(shots: Path | None = None) -> tuple[dict[str, str], bytes]:
    """Each mode's sheet as SVG, and the PDF of both, drawn by the style guide as Hoard serves it. shots: a folder
    for a picture of each sheet as the browser drew it, to hold the SVG up against."""
    from playwright.sync_api import sync_playwright
    from hoard import config, server
    srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "setup_done": True}, lan=False)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = srv.entry_url().split("/#")[0].rstrip("/")
    meta = {"hoard": __version__, "commit": commit(), "theme": THEME, "style": "standard",
            "made_by": "scripts/export_design_parts.py", "sources": ["ui/Settings.svelte", "hoard/web/library.html",
                                                                      "hoard/web/styleguide.html", "hoard/themes.py"]}
    svgs = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1000, "height": 900}, bypass_csp=True)   # (the sheet is added to the page)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            for mode in MODES:
                page.goto(f"{base}/styleguide?theme={THEME}&mode={mode}&page=library")
                page.add_script_tag(path=str(DRAW))
                focused = page.evaluate(SHEET, [__version__, mode, SWITCHES, TURNED_OFF, TILES, LAYERS])
                if not focused:
                    raise RuntimeError("The keyboard focus state didn't show (:focus-visible)")
                page.evaluate("document.fonts.ready")
                if shots:
                    page.locator("#dp").screenshot(path=str(shots / f"page-{mode}.png"), animations="disabled")
                title = f"Hoard {__version__}: the Settings switch and a product tile, {mode}"
                svgs[mode] = page.evaluate("([t, m]) => hoardSvg(document.getElementById('dp'), {title: t, meta: m})",
                                           [title, {**meta, "mode": mode}])
            if errors:
                raise RuntimeError("The page's errors: " + "; ".join(errors))
            # The PDF: both sheets, a page each, printed from the SVG (its words stay words), in Hoard's own fonts
            w, h = (float(v) for v in re.search(r'width="([\d.]+)" height="([\d.]+)"', svgs["dark"]).groups())
            page.evaluate("""([svgs, w, h]) => {
              document.head.innerHTML = `<style>
                @font-face { font-family: "Dela Gothic One"; src: url("/fonts/DelaGothicOne-Regular.woff2"); font-weight: 400; }
                @font-face { font-family: "Zen Maru Gothic"; src: url("/fonts/ZenMaruGothic-Medium.woff2"); font-weight: 500; }
                @font-face { font-family: "Zen Maru Gothic"; src: url("/fonts/ZenMaruGothic-Bold.woff2"); font-weight: 700; }
                @page { size: ${w}px ${h}px; margin: 0; }
                html, body { margin: 0; padding: 0; background: none; }
                svg { display: block; break-after: page; }</style>`;
              document.body.removeAttribute('class');
              document.body.innerHTML = svgs.join('');
            }""", [[svgs[m] for m in MODES], w, h])
            page.evaluate("document.fonts.ready")
            pdf = page.pdf(print_background=True, prefer_css_page_size=True)
            browser.close()
    finally:
        srv.shutdown()
        srv.server_close()
    return svgs, pdf


def essence(svg: str) -> dict:
    """What a sheet is, to compare: its parts (by their layers' names), its words with their fonts and colours, and
    every colour in it. Not the version it says it was drawn in, nor where each part lands to the pixel."""
    svg = re.sub(r"<metadata>.*?</metadata>|<title>.*?</title>", "", svg, flags=re.S)
    svg = re.sub(r'<g id="Stamp">.*?</g>', "", svg, flags=re.S)
    lines = re.findall(r'<text [^>]*font-family="([^"]+)" font-size="([\d.]+)" font-weight="(\d+)"[^>]*fill="(#\w+)"[^>]*>([^<]*)</text>', svg)
    words = []   # (a run of lines in one style is one run of words: where a browser breaks the lines can differ by a word)
    for *style, text in lines:
        if words and words[-1][:4] == tuple(style):
            words[-1] = (*style, words[-1][4] + " " + text)
        else:
            words.append((*style, text))
    return {"layers": re.findall(r'<g id="([^"]+)"', svg), "words": words,
            "colours": sorted(set(re.findall(r'(?:fill|stroke)="(#[0-9A-F]{6})"', svg)))}


def current(kept: dict[str, str | None], made: dict[str, str]) -> bool:
    """Are the kept sheets what the pages draw now (the same parts, words, fonts and colours)?"""
    return all(kept.get(m) and essence(kept[m]) == essence(made[m]) for m in MODES)


def kept() -> dict[str, str | None]:
    """The sheets in design/, as they are."""
    return {m: SVG[m].read_text("utf-8") if SVG[m].is_file() else None for m in MODES}


def main(argv: list[str]) -> int:
    """Write the sheets and the PDF (only when they changed), or check they're current."""
    shots = Path(argv[argv.index("--shots") + 1]) if "--shots" in argv[:-1] else None
    svgs, pdf = render(shots)
    if "--check" in argv:
        if not current(kept(), svgs) or not PDF.is_file():
            print("design/parts-*.svg aren't what the pages draw: run python3 scripts/export_design_parts.py")
            return 1
        return 0
    if current(kept(), svgs) and PDF.is_file():
        print(f"design/parts-*.svg and design/parts.pdf are current (drawn in Hoard "
              f"{json.loads(re.search(r'<metadata>(.*?)</metadata>', kept()['dark'], re.S).group(1).replace('&quot;', chr(34)))['hoard']})")
        return 0
    OUT.mkdir(exist_ok=True)
    for mode in MODES:
        SVG[mode].write_text(svgs[mode], "utf-8")
    PDF.write_bytes(pdf)
    print("Wrote " + ", ".join(str(p.relative_to(REPO)) for p in [*SVG.values(), PDF]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
