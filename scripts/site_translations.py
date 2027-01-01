"""The website in other languages: a copy of each page (site/*.html) in a folder of its own (ja/, ko/, pt-br/), made from
the English page and the language's words (site/i18n/ja.json) when the site is deployed, so they're never out of step.

    python3 scripts/site_translations.py             checks every page's words have a translation, and none is left over
    python3 scripts/site_translations.py --list      writes out what has none, as JSON to fill in
    python3 scripts/site_translations.py OUT_FOLDER  makes the pages, in the built website (build-listing.yml)

What's translated is a run of words: a paragraph, a heading, a button, with the elements in it written as <0>...</0>
(or <0/>, for one with no words: a line break, an icon), numbered as they come, so a translation can put them in
another order. An element's title, label and picture description are too, and the page's own title and description.
{0} in a translation's English stands for words that change (a package's name). Names, code, files of the repository
and anything marked translate="no" or in a language of its own (lang) stay as they are.

A link goes to the same page in the language where there is one: the site's own pages, the docs (docs/ja/, at the
same heading there: scripts/build_site_docs.py) and Try Hoard (demo/ja/). A picture is the one in the language
where there is one (img/ja/: the screenshots, from scripts/site_images.py, and the cards a link shows, from
scripts/make_social_cards.py). The rest (styles, scripts, the changelog) are the English site's, a folder up. The docs'
bar and footer are translated the same way (chrome).

What a page's script draws (site-ui/) is translated as it's drawn, by the app's own translator (hoard/web/shared.js's
I18N, written out as words.js), from the words listed for that script (site/i18n/ja.scripts.json). Standard library
only.
"""
from __future__ import annotations

import html
import json
import re
import sys
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site"
WORDS = SITE / "i18n"
ADDRESS = "https://hoard.furryup.link/"
# Each language the website is in, but English: its folder on the site, and its name in its own words (the lists of
# languages are in this order, English first)
LANGS = {"ja": {"folder": "ja/", "name": "日本語"}, "ko": {"folder": "ko/", "name": "한국어"},
         "pt-BR": {"folder": "pt-br/", "name": "Português (Brasil)"}}
ENGLISH_ONLY = {"404.html"}   # (GitHub Pages has one 404 page, for every address: it says so in each language)

INLINE = {"a", "strong", "b", "em", "i", "code", "kbd", "span", "small", "br", "abbr", "mark", "sup", "sub", "u", "s", "q", "time", "svg", "img", "wbr"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
WHOLE = {"svg", "img", "br", "wbr"}   # in a sentence, one of these is <0/>: nothing in it to translate
SKIP = {"script", "style", "pre", "svg", "textarea", "template"}
ATTRS = ("title", "alt", "aria-label", "placeholder", "data-then", "data-label")
METAS = {"description", "og:title", "og:description", "og:image:alt", "twitter:title", "twitter:description", "twitter:image:alt"}
LETTERS = re.compile(r"[^\W\d_]{2}")
# A file or folder of the repository (hoard/browser.py, stats/), or a page's address: a name, in every language
FILE = re.compile(r"[\w.-]+(?:/[\w.-]+)*\.(?:py|mjs|js|json|html|yml|md|cs|rs|txt|css|svelte|link)|(?:[\w.-]+/)+")
PART = re.compile(r"<(\d+)/>|<(\d+)>|</(\d+)>")


class Node:
    """A page's element (or its text, or what's neither), as it's written: its tag, its opening and closing as they
    are in the page, and what's in it."""

    def __init__(self, tag: str = "", raw: str = "", attrs=(), parent: "Node | None" = None):
        self.tag, self.raw, self.attrs, self.parent, self.kids, self.end = tag, raw, dict(attrs), parent, [], ""

    def write(self) -> str:
        """The element as the page has it."""
        return self.raw + "".join(k.write() for k in self.kids) + self.end

    @property
    def kept(self) -> bool:
        """Whether it stays as it is: code to copy, a name, or words in a language of their own (日本語)."""
        return self.tag in SKIP or self.attrs.get("translate") == "no" or ("lang" in self.attrs and self.tag != "html")


class Reader(HTMLParser):
    """Reads a page into its elements, each as it's written, so what isn't translated comes out the same to the byte."""

    def __init__(self, page: str):
        super().__init__(convert_charrefs=False)
        self.page, self.at, self.root = page, 0, Node()
        self.here = self.root
        self.lines = [0]
        for line in page.splitlines(keepends=True):
            self.lines.append(self.lines[-1] + len(line))
        self.feed(page)
        self.close()
        self._up_to(len(page))
        if self.here is not self.root:
            raise ValueError(f"<{self.here.tag}> isn't closed")

    def _place(self) -> int:
        """Where in the page the parser is."""
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def _up_to(self, place: int) -> None:
        """What's between the last element and this one, as text (or a comment, which is kept as it is)."""
        if place > self.at:
            self.here.kids.append(Node("#", self.page[self.at:place], parent=self.here))
            self.at = place

    def handle_starttag(self, tag, attrs):
        """An element begins."""
        self._up_to(self._place())
        raw = self.get_starttag_text()
        node = Node(tag, raw, attrs, self.here)
        self.here.kids.append(node)
        self.at += len(raw)
        if tag not in VOID and not raw.endswith("/>"):
            self.here = node

    handle_startendtag = handle_starttag

    def handle_endtag(self, tag):
        """An element ends."""
        self._up_to(self._place())
        if self.here.tag != tag:
            raise ValueError(f"</{tag}> closes <{self.here.tag}> (line {self.getpos()[0]})")
        end = self.page.index(">", self.at) + 1
        self.here.end, self.at = self.page[self.at:end], end
        self.here = self.here.parent

    def _as_it_is(self, raw: str) -> None:
        """What's neither an element nor words, kept as it's written."""
        self._up_to(self._place())
        self.here.kids.append(Node("!", raw, parent=self.here))
        self.at += len(raw)

    def handle_comment(self, data):
        """A comment, kept as it is."""
        self._as_it_is(f"<!--{data}-->")

    def handle_decl(self, decl):
        """<!doctype html>, kept as it is."""
        self._as_it_is(f"<!{decl}>")
# the pages' own scripts, each with Hoard's mascot in it (site-ui/mascots.js): its words are "mascot" in the scripts' words
MASCOT = {"site.js", "set.js", "manifest.js", "theme-builder.js"}


def _norm(text: str) -> str:
    """Text with its spaces and line breaks run together, as it shows."""
    return re.sub(r"\s+", " ", text).strip()


def _text(raw: str) -> str:
    """Text as it's read, with <, > and & written as in a page, so an element's place is never mistaken for them."""
    return html.unescape(raw).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def runs(node: Node):
    """The runs of words in an element: (its element, where among what's in it the run starts, and ends)."""
    if node.kept:
        return
    start = None
    for i, kid in enumerate([*node.kids, None]):
        inline = kid is not None and (kid.tag == "#" or kid.tag in INLINE and not _block_in(kid))
        if inline and start is None:
            start = i
        if not inline:
            if start is not None:
                yield from _run(node, start, i)
                start = None
            if kid is not None and kid.tag not in ("!", "#"):
                yield from runs(kid)


def _block_in(node: Node) -> bool:
    """Whether an inline element holds one that isn't (a link round a card's paragraphs), so it isn't part of a run."""
    return node.tag not in SKIP and any(k.tag not in ("#", "!") and (k.tag not in INLINE or _block_in(k)) for k in node.kids)


def _run(node: Node, a: int, b: int):
    """One run: as it is when it has words of its own, or, when it's only elements side by side, each one's."""
    kids = node.kids[a:b]
    if any(k.tag == "#" and LETTERS.search(_text(k.raw)) for k in kids):
        while kids and kids[0].tag == "#" and not kids[0].raw.strip():
            kids, a = kids[1:], a + 1
        while kids and kids[-1].tag == "#" and not kids[-1].raw.strip():
            kids, b = kids[:-1], b - 1
        yield node, a, b
        return
    for k in kids:
        if k.tag != "#":
            yield from runs(k)


def key(kids: list[Node]) -> tuple[str, list[Node]]:
    """A run's words, its elements numbered, as the translations are listed; and those elements."""
    held: list[Node] = []

    def said(k: Node) -> str:
        """One of the run's parts, as the translations list it."""
        if k.tag == "#":
            return _text(k.raw)
        n = len(held)
        held.append(k)
        inside = "" if k.tag in WHOLE or k.kept else "".join(map(said, k.kids))
        return f"<{n}>{inside}</{n}>" if inside else f"<{n}/>"
    return _norm("".join(map(said, kids))), held


def _filled(words: str, held: list[Node], page: str) -> str:
    """A translation, with its elements put back where it has them."""
    out, at, opened, used = [], 0, [], set()
    for m in PART.finditer(words):
        out.append(words[at:m.start()])
        at, n = m.end(), int(next(g for g in m.groups() if g))
        if n >= len(held):
            raise ValueError(f"{page}: no element {n} in {words!r}")
        if m.group(1):
            out.append(held[n].write())
        elif m.group(2):
            opened.append(n)
            out.append(held[n].raw)
        else:
            if not opened or opened.pop() != n:
                raise ValueError(f"{page}: <{n}> isn't closed where it should be in {words!r}")
            out.append(held[n].end)
        if not m.group(3):
            used.add(n)
    if opened or used != set(range(len(held))):
        raise ValueError(f"{page}: every element of the English has to be in {words!r}, once")
    return "".join(out) + words[at:]


def spoken(root: Node):
    """Everything of a page's that's read or said, in turn: ("words", element, start, end) for a run, ("attr", element,
    its name) for a title, a label or a description."""
    todo = [root]
    while todo:
        node = todo.pop(0)
        if node.kept and node.tag != "svg" or node.tag in ("script", "style", "template"):
            continue
        for a in ATTRS:
            if LETTERS.search(node.attrs.get(a) or ""):
                yield "attr", node, a
        if node.tag == "meta" and (node.attrs.get("name") or node.attrs.get("property")) in METAS:
            yield "attr", node, "content"
        todo = [k for k in node.kids if k.tag not in ("#", "!")] + todo
    for node, a, b in runs(root):
        yield "words", node, a, b


def keys(page: str) -> list[str]:
    """Each piece of English on a page, as the translations list it. (Not the names of files.)"""
    out = []
    for kind, node, *at in spoken(Reader(page).root):
        out.append(key(node.kids[at[0]:at[1]])[0] if kind == "words" else _text(_norm(node.attrs[at[0]])))
    return [k for k in dict.fromkeys(out) if not FILE.fullmatch(k)]


class Words:
    """A language's words: each English piece's translation, exactly, or by one with {0} in it."""

    def __init__(self, catalog: dict[str, str]):
        self.exact = {k: v for k, v in catalog.items() if "{0}" not in k}
        self.patterns = [(re.compile("(.+?)".join(map(re.escape, re.split(r"\{\d\}", k)))), k, v) for k, v in catalog.items() if "{0}" in k]
        self.used: set[str] = set()   # (the English used so far, to find what's left over)

    def find(self, english: str) -> str | None:
        """A piece's translation, or None."""
        if english in self.exact:
            self.used.add(english)
            return self.exact[english]
        for rx, k, v in self.patterns:
            m = rx.fullmatch(english)
            if m:
                self.used.add(k)
                return re.sub(r"\{(\d)\}", lambda n: m.group(int(n.group(1)) + 1), v)
        return None


def words(lang: str) -> Words:
    """The website's words in a language (site/i18n/)."""
    return Words(json.loads((WORDS / f"{lang}.json").read_text("utf-8")))


def _set(node: Node, name: str, value: str) -> None:
    """Change one of an element's attributes, the rest of it as it's written."""
    node.attrs[name] = value
    node.raw = re.sub(rf'(\s{re.escape(name)}=")[^"]*(")', lambda m: m.group(1) + html.escape(value) + m.group(2), node.raw, count=1)


def _translate(root: Node, said: Words, name: str) -> None:
    """Put a page's words in another language, in place; what has no translation stays in English."""
    # (from the last, so a run's place among its neighbours holds; titles and labels first, as a run is written out with
    # the elements in it as they are by then)
    for kind, node, *at in sorted(reversed(list(spoken(root))), key=lambda part: part[0] == "words"):
        if kind == "words":
            a, b = at
            kids = node.kids[a:b]
            english, held = key(kids)
            to = said.find(english)
            if to is None or to == english:
                continue
            first, last = kids[0], kids[-1]
            lead = re.match(r"\s*", first.raw).group() if first.tag == "#" else ""
            tail = re.search(r"\s*$", last.raw).group() if last.tag == "#" else ""
            node.kids[a:b] = [Node("#", lead + _filled(to, held, name) + tail, parent=node)]
        else:
            to = said.find(_text(_norm(node.attrs[at[0]])))
            if to is not None:
                _set(node, at[0], html.unescape(to))


# ---------- links

@lru_cache
def pages() -> frozenset[str]:
    """The site's pages that are in every language, by file name."""
    return frozenset(p.name for p in SITE.glob("*.html")) - ENGLISH_ONLY


def places(here: str) -> dict[str, str]:
    """A page's address in each language, from the site's root. here: its English one ("" for the front page)."""
    return {"en": here, **{code: info["folder"] + here for code, info in LANGS.items()}}


@lru_cache
def docs(lang: str) -> dict[str, dict[str, str]]:
    """The docs' pages in a language ({page: {an English heading's anchor: the same heading's, translated}})."""
    from build_site_docs import WIKI, Pages, headings
    if not (WIKI / lang).is_dir():
        return {}
    english = Pages(WIKI)
    out = {}
    for name, page in Pages(WIKI / lang, english).source.items():
        if not name.startswith("_"):
            ours, theirs = headings(english.text[page]), headings((WIKI / lang / f"{name}.md").read_text("utf-8"))
            if len(ours) != len(theirs):
                raise ValueError(f"wiki/{lang}/{name}.md has {len(theirs)} headings, and wiki/{page}.md {len(ours)}: a link can't be matched")
            out["index.html" if page == "Home" else f"{page}.html"] = dict(zip(ours, theirs))
    return out


def in_language(target: str, lang: str) -> str:
    """Where a link goes (an address from the site's root) for a reader in this language."""
    folder = LANGS[lang]["folder"]
    path, mark, anchor = target.partition("#")
    if path in ("", "./"):
        return folder + mark + anchor
    if path in pages():
        return folder + path + mark + anchor
    if path.startswith("demo/"):
        return f"demo/{folder}{path[5:]}{mark}{anchor}"
    if path.startswith("docs/"):
        page = docs(lang).get(path[5:] or "index.html")
        if page is not None:
            if anchor and anchor not in page:
                raise ValueError(f"{target}: no such heading in the docs")
            return f"docs/{folder}{path[5:]}{mark}{page.get(anchor, '')}"
    return target


def picture(path: str, lang: str) -> str:
    """A picture (its address from the site's root) in this language, where there's one (img/ja/)."""
    ours = path.replace("img/", f"img/{LANGS[lang]['folder']}", 1)
    return ours if path.startswith("img/") and (SITE / ours).is_file() else path


def _from(folder: str, path: str) -> str:
    """An address from the site's root, as a page in folder ("ja/") links to it."""
    if not path.startswith(folder):
        return "../" * folder.count("/") + path
    here = path[len(folder):]
    return "./" + here if here[:1] in ("", "#") else here


def _relink(root: Node, lang: str, folder: str) -> None:
    """Point a page's links, pictures, styles and scripts at where they are from its folder."""
    todo = [root]
    while todo:
        node = todo.pop()
        todo += [k for k in node.kids if k.tag not in ("#", "!")]
        for name in ("href", "src", "poster"):
            to = node.attrs.get(name)
            if to and not re.match(r"[a-z][a-z0-9+.-]*:|#|//", to, re.I):
                _set(node, name, _from(folder, in_language(to, lang) if node.tag == "a" and "lang" not in node.attrs else picture(to, lang)))
        if node.attrs.get("srcset"):
            files = (part.split() for part in node.attrs["srcset"].split(","))
            _set(node, "srcset", ", ".join(" ".join([_from(folder, picture(file, lang)), *width]) for file, *width in files))
        if node.tag == "meta" and node.attrs.get("property") == "og:image":
            _set(node, "content", ADDRESS + picture(node.attrs["content"].removeprefix(ADDRESS), lang))


def _other_languages(root: Node, lang: str, langs: dict[str, str]) -> None:
    """The bar's list of languages for the page in this one, and the footer's links to the others: where the English page
    has one to each but English, this has one to each but its own (langs: the page's address in each language, from the
    site's root)."""
    from site_chrome import NAMES, menu
    folder = langs[lang].rpartition("/")[0] + "/"
    others = iter([code for code in langs if code != lang])
    todo = [root]
    while todo:   # (as the page reads: a link on the page is the next of the others')
        node = todo.pop(0)
        kinds = (node.attrs.get("class") or "").split()
        if node.tag == "details" and "langs" in kinds:
            node.kids = Reader(menu(langs, lang, "../" * folder.count("/"))).root.kids[0].kids
            for kid in node.kids:
                kid.parent = node
            continue
        todo = [k for k in node.kids if k.tag not in ("#", "!")] + todo
        if "lang-link" in kinds:
            code = next(others)
            for name, value in (("href", _from(folder, langs[code])), ("lang", code), ("hreflang", code)):
                _set(node, name, value)
            node.kids = [Node("#", NAMES[code], parent=node)]


def chrome(part: str, lang: str, langs: dict[str, str], folder: str, said: Words) -> str:
    """The bar or the footer (site_chrome.py's, as at the site's root) for a page in another language that isn't one
    of site/'s: the docs'. langs: the page's address in each language, from the root; folder: the translated page's."""
    root = Reader(part).root
    _relink(root, lang, folder)   # (before its words: a sentence is put together with its links in it)
    _other_languages(root, lang, langs)
    _translate(root, said, langs["en"])
    return root.write()


def translated(name: str, lang: str, said: Words, scripts: dict[str, dict[str, str]]) -> str:
    """One of the site's pages (name: its file) in another language, as it's put in the language's folder."""
    folder = LANGS[lang]["folder"]
    root = Reader((SITE / name).read_text("utf-8")).root
    _relink(root, lang, folder)   # (before its words: a sentence is put together with its links in it)
    here = "" if name == "index.html" else name
    _other_languages(root, lang, places(here))
    _translate(root, said, name)
    text = root.write()
    text = text.replace('<html lang="en"', f'<html lang="{lang}" data-folder="{folder}"', 1)
    text = text.replace(f'<meta property="og:url" content="{ADDRESS}{here}">', f'<meta property="og:url" content="{ADDRESS}{folder}{here}">', 1)
    return with_words(text, scripts)


def with_words(text: str, scripts: dict[str, dict[str, str]]) -> str:
    """A page in another language (one of the site's, or the docs') with the words of what its scripts draw, and the
    translator (words.js), before the first of them."""
    body = text.index("<body")
    loads = re.findall(r'<script src="(?:\.\./)+([\w-]+\.js)"', text)
    if MASCOT.intersection(loads):
        loads.append("mascot")
    drawn = {k: v for script in loads for k, v in scripts.get(script, {}).items()}
    first = re.search(r'(?m)^ *<script src="((?:\.\./)+)', text[body:])
    at, up = (body + first.start(), first.group(1)) if first else (text.index("</body>"), "../")
    blob = json.dumps(drawn, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'{text[:at]}  <script type="application/json" id="i18n">{blob}</script>\n  <script src="{up}words.js"></script>\n{text[at:]}'


def translator() -> str:
    """words.js: the app's translator (hoard/web/shared.js's I18N), for what the site's scripts draw."""
    shared = (REPO / "hoard" / "web" / "shared.js").read_text("utf-8")
    block = re.search(r"^const I18N = \(\(\) => \{.*?^\}\)\(\);\n", shared, re.S | re.M).group()
    return ("// Generated by scripts/site_translations.py from hoard/web/shared.js: the app's translator, for what the website's\n"
            "// scripts draw on a page in another language, with the words in the page (its #i18n). HOARD_TR is for the scripts'\n"
            "// own use (site-ui/say.js).\n"
            f"(() => {{\n{block}window.HOARD_TR = I18N.t;\nwindow.HOARD_I18N = I18N;\nI18N.start(false);\n}})();\n")


def scripts_words(lang: str) -> dict[str, dict[str, str]]:
    """What each of the site's scripts says, in a language: {the script's file: {English: translation}}."""
    return json.loads((WORDS / f"{lang}.scripts.json").read_text("utf-8"))


def missing(lang: str) -> tuple[dict[str, list[str]], list[str]]:
    """What has no translation, by page, and the translations no page uses."""
    from site_chrome import footer, header
    said, none = words(lang), {}
    for name in sorted(pages()):
        gone = [k for k in keys((SITE / name).read_text("utf-8")) if said.find(k) is None]
        if gone:
            none[name] = gone
    for k in keys(header()) + keys(footer()):
        said.find(k)
    return none, sorted((said.exact.keys() | {k for _, k, _ in said.patterns}) - said.used)


def build(out: Path) -> list[str]:
    """Write every page in every language into the built website, with words.js. Returns what's written."""
    written = []
    (out / "words.js").write_text(translator(), "utf-8")
    for lang, info in LANGS.items():
        said, scripts = words(lang), scripts_words(lang)
        (out / info["folder"]).mkdir(parents=True, exist_ok=True)
        for name in sorted(pages()):
            (out / info["folder"] / name).write_text(translated(name, lang, said, scripts), "utf-8")
            written.append(info["folder"] + name)
    return written


def main(argv: list[str]) -> int:
    """Check the translations, list what's missing, or make the pages. 1 when a piece has none, or one is left over."""
    if argv and not argv[0].startswith("-"):
        print(f"Made {len(build(Path(argv[0])))} pages in {argv[0]}")
        return 0
    bad = 0
    for lang in LANGS:
        none, over = missing(lang)
        if "--list" in argv:
            print(json.dumps({k: "" for page in none.values() for k in page}, ensure_ascii=False, indent=1))
            continue
        for page, gone in none.items():
            print(f"{page}: no {lang} for " + "; ".join(repr(k[:100]) for k in gone[:8]) + (f" and {len(gone) - 8} more" if len(gone) > 8 else ""))
        if over:
            print(f"site/i18n/{lang}.json has words no page has: " + "; ".join(repr(k[:100]) for k in over[:8]) + (f" and {len(over) - 8} more" if len(over) > 8 else ""))
        bad += len(none) + len(over)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main(sys.argv[1:]))
