"""The website's bar and footer, the same on every page (site/*.html, the What's new page and the docs), as the app
has them: the logo, the pages as tabs, GitHub and a gold Download; the mark, the links and the small print.

    python3 scripts/site_chrome.py          checks site/*.html carry them as written here
    python3 scripts/site_chrome.py --write  writes them into site/*.html

A page in a folder (the docs, in docs/) gets the same, its links one folder up. Every page also asks for the
site's fonts with its stylesheet (preloads), and says where it is in the site's other languages (alternates; the
pages themselves: scripts/site_translations.py). Standard library only (and hoard/heap.py, which is too).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
GITHUB = "https://github.com/Soloflighter1010/Hoard-Asset-Manager"
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from hoard import heap  # noqa: E402   (the Heap, Hoard's logo: issue #280)
from site_translations import ADDRESS, ENGLISH_ONLY, LANGS  # noqa: E402

LOGO = ('<svg viewBox="0 0 226 64" role="img" aria-label="Hoard, home"><g class="boxes heap">\n'
        f'{heap.boxes_svg(heap.FULL, line_style="stroke: var(--cave)", indent="  ")}\n</g><g class="word">{heap.word()}</g></svg>')
MARK = ('<svg viewBox="0 0 64 64" aria-hidden="true" width="22" height="22"><g class="boxes heap">\n'
        f'{heap.boxes_svg(heap.FULL, line_style="stroke: var(--cave)", indent="  ")}\n</g></svg>')
DISCORD = "https://discord.gg/psNsAGj75Q"   # Hoard's Discord server (issue #204)
COMPARE = "docs/Hoard-and-Other-Tools.html"   # Hoard with the Creator Companion, ALCOM and KonoAsset (issue #293)
TABS = [("./", "Home"), ("demo/", "Try it"), ("how-it-works.html", "How it works"), (COMPARE, "Compare"), ("trust.html", "Trust"), ("./#unity", "Unity"),
        ("./#blender", "Blender"), ("docs/", "Docs"), ("changelog.html", "What's new"), ("testers.html", "Thanks to testers")]
FOOT_LINKS = [("docs/", "Docs"), ("how-it-works.html", "How it works"), (COMPARE, "Hoard compared with other tools"), ("changelog.html", "What's new"),
              ("testers.html", "Thanks to testers"), ("credits.html", "Picture credits"), (f"{GITHUB}/issues", "Report a problem"),
              (f"{GITHUB}/blob/main/PRIVACY.md", "Privacy"), (f"{GITHUB}/blob/main/TERMS.md", "Terms"),
              ("vcc/", "VCC listing"), ("trust.html", "How you can trust Hoard"),
              ("stores.html", "For stores"), ("manifest.html", "For creators"), ("theme-builder.html", "Theme builder"),
              ("ai.html", "AI disclosure"), ("acknowledgements.html", "Acknowledgements"), ("press.html", "Press kit"),
              ("stats.html", "Hoard in numbers"),
              (DISCORD, "Discord"), (GITHUB, "GitHub")]
# which tab each page is (the rest are none, or are in docs/)
CURRENT = {"index.html": "./", "how-it-works.html": "how-it-works.html", "trust.html": "trust.html",
           "testers.html": "testers.html", "changelog.html": "changelog.html"}


# The fonts every page uses, asked for with the page instead of once its stylesheet has arrived (Lighthouse, on a
# phone: the page, then styles.css, then each font, 0.7 s before any text could show in them).
FONTS = ("DelaGothicOne-Regular", "ZenMaruGothic-Medium", "ZenMaruGothic-Bold")


def preloads(up: str = "") -> str:
    """The <link rel="preload"> lines for the fonts, for a page that many folders down (up: "" or "../"); and the
    script that puts on a theme you made in the theme builder (site-theme.js), there in the head so the page is drawn
    in it from the start."""
    return "".join(f'  <link rel="preload" href="{up}fonts/{f}.woff2" as="font" type="font/woff2" crossorigin>\n'
                   for f in FONTS) + f'  <script src="{up}site-theme.js"></script>\n'



def _href(h: str, up: str) -> str:
    """A link on the site, from a page that many folders down (up: "" or "../")."""
    if not up or re.match(r"https?:", h):
        return h
    return up + (h[2:] if h.startswith("./") else h)


# Each language's own name for itself: the website's, and the docs' (the wiki's)
NAMES = {"en": "English", "ja": "日本語", "ko": "한국어", **{code: lang["name"] for code, lang in LANGS.items()}}
# Translation's usual sign, a character of one script beside a letter of another: 文 and A
TRANSLATE = ('<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
             'stroke-linejoin="round" aria-hidden="true"><path d="M2.5 6h11.5M8.2 2.8V6M11.6 6c-.9 4.2-4 7.9-8.6 9.9M4.9 6c1 3.3 2.9 5.9 5.6 7.7"/>'
             '<path d="M11.8 21.2l4.9-11.4 4.9 11.4M13.5 17.4h6.4"/></svg>')


def menu(langs: dict[str, str], here: str = "en", up: str = "") -> str:
    """The bar's languages: a button with the sign for translation, which opens the list of those this page is in, each by
    its own name for itself. It opens without scripts; site-theme.js closes it when you go elsewhere. langs: the page's
    address in each, from the site's root; here: the one this page is in."""
    listed = "".join(f'<b lang="{code}" translate="no" aria-current="true">{NAMES[code]}</b>' if code == here else
                     f'<a class="lang-link" href="{up}{there}" lang="{code}" hreflang="{code}" translate="no">{NAMES[code]}</a>'
                     for code, there in langs.items())
    return f'<details class="langs"><summary class="ghost" aria-label="Language" title="Language">{TRANSLATE}</summary><div class="langs-list">{listed}</div></details>'


def _language(there: str, up: str) -> str:
    """The footer's link to the page in the site's other language (there: its address in Portuguese, from the site's root; on
    the page in Portuguese, scripts/site_translations.py makes it the way back to English)."""
    [(code, info)] = LANGS.items()   # (one so far)
    return f'<a class="lang-link" href="{up}{there}" lang="{code}" hreflang="{code}">{info["name"]}</a>'


def alternates(name: str) -> str:
    """The <link rel="alternate"> lines for one of site/'s pages: where it is in each language, for search engines and
    for the note that offers it (site-theme.js)."""
    here = "" if name == "index.html" else name
    return "".join(f'  <link rel="alternate" hreflang="{code}" href="{ADDRESS}{folder}{here}">\n'
                   for code, folder in (("en", ""), *((c, i["folder"]) for c, i in LANGS.items()), ("x-default", "")))


def header(current: str | None = None, up: str = "", there: str = "pt-br/", langs: dict[str, str] | None = None, here: str = "en") -> str:
    """The bar, with the tab for the page you're on marked (current: its href in TABS). there: the page in Portuguese,
    from the site's root (the front page there, for one that's only in English); langs, here: as menu takes them, for a page
    that's in more languages (the docs)."""
    mark = ' aria-current="page"'
    tabs = "\n".join(f'      <a href="{_href(h, up)}"{mark if h == current else ""}>{t}</a>' for h, t in TABS)
    return f"""<header class="bar">
    <a class="brand" href="{_href('./', up)}">{LOGO}</a>
    <nav class="apptabs" aria-label="Site">
{tabs}
    </nav>
    <div class="bar-tools">
      {menu(langs or {"en": "", **dict.fromkeys(LANGS, there)}, here, up)}
      <a class="ghost star-us" href="{GITHUB}" title="Star Hoard on GitHub: it helps others find it"><svg class="star" viewBox="0 0 16 16" width="14" height="14" fill="currentColor" aria-hidden="true"><path d="M8 1.2l2.05 4.3 4.7.55-3.47 3.22.92 4.65L8 11.6l-4.2 2.32.92-4.65L1.25 6.05l4.7-.55z"/></svg>Star on GitHub</a>
      <a class="primary" href="{_href('./#download', up)}">Download</a>
    </div>
  </header>"""


def footer(extra: str = "", up: str = "", there: str = "pt-br/") -> str:
    """The footer; extra: a sentence of the page's own (where it's built from), in the small print. there: the page in
    Portuguese (header)."""
    links = "\n".join(f'      <a href="{_href(h, up)}">{t}</a>' for h, t in FOOT_LINKS)
    return f"""<footer class="foot">
    <div class="foot-brand">{MARK}<span>Hoard</span></div>
    <nav class="foot-links" aria-label="About Hoard">
{links}
      {_language(there, up)}
    </nav>
    <p class="foot-note">Free and open source under the MIT license. Made by <a href="https://x.com/SoloFlighter101" rel="noopener">@SoloFlighter101</a>.{extra}
      Not affiliated with VRChat, Booth, Gumroad, Jinxxy, Payhip or itch.io.</p>
  </footer>"""


def apply(page: str, name: str) -> str:
    """A page of site/ with the bar, footer, font preloads and alternates as written here."""
    there = "pt-br/" if name in ENGLISH_ONLY or name == "index.html" else f"pt-br/{name}"
    page, n1 = re.subn(r'<header class="bar">.*?</header>', lambda m: header(CURRENT.get(name), there=there), page, count=1, flags=re.S)
    page, n2 = re.subn(r'<footer class="foot">.*?</footer>', lambda m: footer(there=there), page, count=1, flags=re.S)
    page, n3 = re.subn(r'(?:  <link rel="preload" href="[^"]*" as="font"[^>]*>\n|  <script src="site-theme\.js"></script>\n)*(  <link rel="stylesheet" href="styles\.css">)',
                       lambda m: preloads() + m.group(1), page, count=1)
    page, n4 = re.subn(r'(?:  <link rel="alternate" [^>]*>\n)*(  <link rel="icon")',
                       lambda m: ("" if name in ENGLISH_ONLY else alternates(name)) + m.group(1), page, count=1)
    if (n1, n2, n3, n4) != (1, 1, 1, 1):
        raise ValueError(f"{name}: no bar, footer, stylesheet or icon to place them by")
    return page


def main(argv: list[str]) -> int:
    """Check every page's bar and footer are the site's, or write them with --write. 1 when any isn't."""
    wrong = []
    for p in sorted((REPO / "site").glob("*.html")):
        text = p.read_text("utf-8")
        new = apply(text, p.name)
        if new != text:
            if "--write" in argv:
                p.write_text(new, "utf-8")
            else:
                wrong.append(p.name)
    if wrong:
        print("Not the site's bar and footer: " + ", ".join(wrong) + ". Run python3 scripts/site_chrome.py --write.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
