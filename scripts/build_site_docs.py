"""Build the website's docs (docs/ on the site) from the wiki's pages (wiki/*.md), so the docs and the GitHub wiki
are the same pages, written once, in wiki/. The wiki's pages in other languages (wiki/ja/, wiki/ko/, wiki/pt-BR/: see
scripts/wiki_translations.py) become docs/ja/, docs/ko/ and docs/pt-br/, each page at its English page's address there.
In a language the website is in too (scripts/site_translations.py), the site's bar and footer are as well; the docs in
the others have them in English.

Run on deploy by build-listing.yml; nothing generated is kept in the repository. The wiki's long pages are cut into
shorter ones here, as scripts/docs_map.py says: each becomes an area, its first page a card for each of its parts, and
each part a page of its own. An old link to a heading that moved goes on to where it is now (site-ui/site.js).

Each page gets the site's bar and footer (scripts/site_chrome.py), a sidebar from wiki/_Sidebar.md with the pages of the
area it's in, a link on every heading, the page's headings beside it, and the page before and after it; search.json lets
the docs' search box find any section. A link to a page or heading that isn't there stops the build, so a broken link
never reaches the site.

    python3 scripts/build_site_docs.py OUT_FOLDER

The wiki uses a small part of Markdown, and this reads just that: "## " and "### " headings, paragraphs, "- " and
"1. " lists (nested by indenting, with continuation lines indented), tables, ``` code blocks, **bold**, `code`,
[links](Page#heading) and [links](https://...). Everything is escaped first, so nothing in a page becomes markup of
its own; raw HTML (the logo at the top of Home) is left out. Standard library only.

A video is a line of its own: its thumbnail, linking to it, both at the site's videos/ (put there on deploy, from the
`media` release: build-listing.yml), so the GitHub wiki, which can't play a video from elsewhere, shows the thumbnail
and opens the video:

    [![Video: how to fix it (under a minute)](https://hoard.furryup.link/videos/NAME.jpg)](https://hoard.furryup.link/videos/NAME.mp4)

On the site it's a player, its thumbnail before it starts. When the video isn't there (the release couldn't be read
on deploy), it's a link to it on the release instead.

A picture is a line of its own too, one of those scripts/docs_pictures.py takes, in the page's own language:

    ![What it shows](https://hoard.furryup.link/img/docs/NAME-en.webp)

A list after it says what each number on it is. On the site, choosing the picture opens it at its full size. One that
isn't in site/img/docs/ stops the build.
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

REPO = Path(__file__).resolve().parent.parent
WIKI = REPO / "wiki"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import docs_map  # noqa: E402
import site_translations  # noqa: E402
from site_chrome import COMPARE, GITHUB, footer, header, preloads  # noqa: E402
from wiki_translations import FIRST, ISSUE, LANGS, UNTRANSLATED  # noqa: E402

# The newest media release (build-listing.yml finds it: each Media run makes one, media-<date>), for a video the site
# hasn't got to link to; the first was "media".
_MEDIA = os.environ.get("MEDIA_TAG", "")
MEDIA_TAG = _MEDIA if re.fullmatch(r"media(-[0-9-]+)?", _MEDIA) else "media"

SITE = "https://hoard.furryup.link/docs/"
# each language's folder in docs/
FOLDER = {"en": "", **{code: f"{code.lower()}/" for code in LANGS}}
# The docs' own words in each language the wiki is in
UI = {
    "en": {"name": "English", "docs": "Hoard docs", "skip": "Skip to the page", "search": "Search the docs",
           "none": "Nothing in the docs matches that.", "pages": "Docs pages", "toc": "On this page",
           "anchor": "Link to this section", "before": "Previous", "after": "Next",
           "edit": "These docs are written in the repository's <code>wiki/</code> folder, and are also\n"
                   '        <a href="{wiki}">on GitHub\'s wiki</a>.\n        <a href="{source}">Suggest a change to this page</a>.'},
    "ja": {"docs": "Hoardドキュメント", "skip": "本文へ移動", "search": "ドキュメントを検索",
           "none": "一致するものがありません。", "pages": "ドキュメントのページ", "toc": "このページの内容",
           "anchor": "このセクションへのリンク", "before": "前のページ", "after": "次のページ",
           "edit": 'このページはリポジトリの <code>wiki/ja/</code> フォルダーで書かれていて、<a href="{wiki}">GitHubのwiki</a>にもあります。'
                   'AIの助けを借りて<a href="{english}">英語版</a>から翻訳したので、内容が違うときは英語版が正しい情報です。'
                   '<a href="{issue}">翻訳の修正</a>で教えてください。'},
    "ko": {"docs": "Hoard 문서", "skip": "본문으로 건너뛰기", "search": "문서 검색",
           "none": "맞는 것이 없어요.", "pages": "문서 페이지", "toc": "이 페이지의 내용",
           "anchor": "이 섹션으로 가는 링크", "before": "이전 페이지", "after": "다음 페이지",
           "edit": '이 페이지는 저장소의 <code>wiki/ko/</code> 폴더에서 쓰고, <a href="{wiki}">GitHub wiki</a>에도 있어요. '
                   'AI의 도움을 받아 <a href="{english}">영어판</a>에서 번역해서, 내용이 다르면 영어판이 맞는 정보예요. '
                   '<a href="{issue}">번역 수정</a>으로 알려 주세요.'},
    "pt-BR": {"docs": "Documentação do Hoard", "skip": "Ir para o conteúdo", "search": "Buscar na documentação",
              "none": "Nada na documentação corresponde a isso.", "pages": "Páginas da documentação", "toc": "Nesta página",
              "anchor": "Link para esta seção", "before": "Página anterior", "after": "Próxima página",
              "edit": 'Esta página é escrita na pasta <code>wiki/pt-BR/</code> do repositório e também está <a href="{wiki}">na wiki do '
                      'GitHub</a>. Foi traduzida da <a href="{english}">versão em inglês</a> com a ajuda de IA: se as duas disserem coisas '
                      'diferentes, vale a em inglês. Conte em <a href="{issue}">correção de tradução</a>.'},
}
for _code, _info in LANGS.items():
    UI[_code]["name"] = _info["name"]
# The picture a link to the docs shows (scripts/make_social_cards.py), and what it says is on it
CARD = {"en": ("img/social-docs.jpg", "Hoard's logo and “Hoard docs”, beside a shelf of tiles in each store's colour"),
        "ja": ("img/ja/social-docs.jpg", "Hoardのロゴと「Hoardドキュメント」の文字。横に、ストアごとの色のタイルが並んだ棚"),
        "ko": ("img/ko/social-docs.jpg", "Hoard 로고와 “Hoard 문서”, 그 옆에 스토어마다 다른 색의 타일이 놓인 선반"),
        "pt-BR": ("img/pt-br/social-docs.jpg", "O logo do Hoard e “Documentação do Hoard”, ao lado de uma prateleira de quadros nas cores de cada loja")}

LIST = re.compile(r"^( *)([-*]|\d+\.) +(.*)$")
FENCE = re.compile(r"^ *```")
HEADING = re.compile(r"^(#{1,6}) +(.+?) *#* *$")
SEPARATOR = re.compile(r"^ *\|? *:?-{3,}:? *(\| *:?-{3,}:? *)*\|? *$")
VIDEO = re.compile(r"^\[!\[([^\]]+)\]\(https://hoard\.furryup\.link/videos/([\w-]+)\.jpg\)\]"
                   r"\(https://hoard\.furryup\.link/videos/\2\.mp4\)$")
PICTURE = re.compile(r"^!\[([^\]]+)\]\(https://hoard\.furryup\.link/img/docs/([\w-]+\.webp)\)$")
PICTURES = REPO / "site" / "img" / "docs"


class BrokenLink(ValueError):
    """A wiki link to a page or heading that isn't there."""
    pass


def slug(heading: str) -> str:
    """The anchor GitHub gives a heading (as tests/test_wiki.py checks the wiki's links by): lower case,
    punctuation dropped, each space a hyphen."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def marks(text: str) -> list[tuple[int, int, str]]:
    """Every heading on a page, in turn: the line it's on, its level and its words. (A # in a code block isn't one.)"""
    out, code = [], False
    for n, line in enumerate(text.splitlines()):
        if FENCE.match(line):
            code = not code
        m = None if code else HEADING.match(line)
        if m:
            out.append((n, len(m.group(1)), m.group(2)))
    return out


def headings(text: str) -> list[str]:
    """Every heading's anchor on a page, in turn."""
    return [slug(words) for _, _, words in marks(text)]


def page_file(name: str) -> str:
    """A wiki page's file on the website."""
    return "index.html" if name == "Home" else f"{name}.html"


@dataclass
class Doc:
    """One of the website's docs pages: a wiki page, or a part of one (docs_map.py). file: its file; name: the wiki page
    it's from, in its language, and page: that page in English; text: its Markdown; title: a part's (its first heading);
    at: the anchor of that heading, on the wiki's page; also: its headings' English anchors, in a translation."""
    file: str
    name: str
    page: str
    text: str
    title: str = ""
    at: str = ""
    also: dict[str, str] = field(default_factory=dict)


def cut(text: str, english: list[str], parts: list[tuple[str, list[str]]]) -> tuple[str, list[tuple[str, str, str]], dict[int, str]]:
    """A wiki page cut into its parts (docs_map.py's: each one's file, and the English anchors of the headings on it).
    english: the page's headings in English, in turn, so a translation is cut in the same places. Returns what's left for
    the area's first page, each part's title, its heading's anchor and its text, and the part each heading went to, by
    its number. A part's first heading is its title, and what's under it moves up to match."""
    lines, found = text.splitlines(), marks(text)
    wanted = {a: (n, k) for n, (_, anchors) in enumerate(parts) for k, a in enumerate(anchors)}
    missing = [a for a in wanted if a not in english]
    if missing:
        raise BrokenLink(f"docs_map.py: no heading #{missing[0]}")
    ends = [n for n, _, _ in found[1:]] + [len(lines)]
    above: list[tuple[int, tuple[int, int] | None, int]] = []   # the headings this one is under: (level, its place, where that began)
    pieces: dict[tuple[int, int], list[str]] = {}
    left, went = lines[:found[0][0]] if found else lines, {}
    titles: dict[int, tuple[str, str]] = {}
    for k, (line, level, words) in enumerate(found):
        above = [a for a in above if a[0] < level]
        place, top = (wanted[english[k]], level) if english[k] in wanted else (above[-1][1:] if above else (None, 0))
        above.append((level, place, top))
        body = lines[line + 1:ends[k]]
        if place is None:
            left += lines[line:ends[k]] if english[k] not in docs_map.NOT_ON_THE_SITE else []
            continue
        went[k] = parts[place[0]][0]
        if english[k] in wanted and place[1] == 0:
            titles[place[0]] = (re.sub(r"[*`]", "", words), slug(words))
            pieces.setdefault(place, []).extend(body)
        else:   # (under the title, a level 2 heading; under that, a level 3 one)
            pieces.setdefault(place, []).extend(["", "#" * (level - top + (1 if place[1] == 0 else 2)) + f" {words}", *body])
    out = [(*titles[n], "\n".join(line for k in range(len(anchors)) for line in [*pieces.get((n, k), []), ""]))
           for n, (_, anchors) in enumerate(parts)]
    return "\n".join(left), out, went


class Pages:
    """The wiki's pages in one language, by the name their address uses, and the headings on each, for checking
    links. A translation's pages (english: the English ones) each go at its English page's address, and can link to
    an English page that has no translation. areas: how its long pages are cut (docs_map.py's, for the wiki itself)."""

    def __init__(self, folder: Path = WIKI, english: Pages | None = None, areas: dict | None = None):
        self.text = {p.stem: p.read_text("utf-8") for p in sorted(folder.glob("*.md"))}
        self.anchors = {n: headings(t) for n, t in self.text.items()}
        self.english = english
        self.areas = english.areas if english else areas if areas is not None else docs_map.AREAS if folder == WIKI else {}
        self.source = {}   # each page's English page, by its own name
        for name, text in self.text.items():
            m = FIRST.match(text) if english else None
            self.source[name] = m.group("page") if m else name
        self.named = {en: name for name, en in self.source.items() if not name.startswith("_")}   # and back
        self.docs: dict[str, Doc] = {}   # the website's pages, by their files
        self.moved: dict[tuple[str, str], tuple[str, str]] = {}   # where a heading went: (its page, its anchor): (the file, the anchor there)
        for name in self.text:
            if not name.startswith("_"):
                self._cut(name)

    def _cut(self, name: str) -> None:
        """A wiki page as the website's: its first page, and a page for each of its parts."""
        page, text = self.source[name], self.text[name]
        here, there = self.anchors[name], (self.english or self).anchors.get(page, [])
        same = len(here) == len(there)   # (a translation has its English page's headings, in the same order)
        names = {t: e for t, e in zip(here, there) if e not in set(here)} if self.english and same else {}   # (not one a heading of its own has)
        parts = [part for _, those in self.areas.get(page, []) for part in those]
        if not parts:
            self.docs[page_file(page)] = Doc(page_file(page), name, page, text, also=names)
            return
        if not same:
            raise BrokenLink(f"{name}: {len(here)} headings, and {page} has {len(there)}, so it can't be cut in the same places")
        left, pieces, went = cut(text, there, parts)
        self.docs[page_file(page)] = Doc(page_file(page), name, page, left, also=names)
        for (stem, _), (title, at, piece) in zip(parts, pieces):
            self.docs[f"{stem}.html"] = Doc(f"{stem}.html", name, page, piece, title, at, names)
        titles = {at for _, at, _ in pieces}
        for k, stem in went.items():
            self.moved[name, here[k]] = (f"{stem}.html", "" if here[k] in titles else here[k])

    def href(self, target: str, here: str, file: str) -> str:
        """Where a link on one of the website's pages goes (file: that page's, from the wiki's page here): another page
        (and a heading on it), a heading on this one, or an https address. Anything else is a broken link."""
        if re.match(r"https://[^\s\"<>]+$", target):
            return target
        name, _, anchor = target.partition("#")
        name = name or here
        pages, up = self, ""
        if (name not in self.text or name.startswith("_")) and self.english:   # an English page with no translation
            pages, up = self.english, "../"
        if name not in pages.text or name.startswith("_"):
            raise BrokenLink(f"{here}: a link to {target}: no page {name}")
        if anchor and anchor not in pages.anchors[name]:
            raise BrokenLink(f"{here}: a link to {target}: no heading #{anchor} on {name}")
        there, anchor = pages.moved.get((name, anchor), (page_file(pages.source[name]), anchor))
        return ("" if not up and there == file and anchor else up + there) + (f"#{anchor}" if anchor else "")


def inline(text: str, link) -> str:
    """One line as HTML: escaped, with `code`, **bold** and [links](...) (link: where each goes), and bare https
    addresses as links. Code is set aside while the rest is escaped and marked up."""
    parts = [text] if text.count("`") % 2 else text.split("`")
    codes = [f"<code>{html.escape(p)}</code>" for p in parts[1::2]]
    rest = "".join(html.escape(p.replace("\x00", ""), quote=True) + (f"\x00{n}\x00" if n < len(codes) else "")
                   for n, p in enumerate(parts[0::2]))
    rest = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", rest)
    rest = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
                  lambda m: f'<a href="{html.escape(link(html.unescape(m.group(2))), quote=True)}">{m.group(1)}</a>', rest)
    rest = "".join(part if part.startswith("<a ") else
                   re.sub(r'(?<![="\w>])(https://[^\s<>"\x00]*[^\s<>"\x00.,;:!?)])', r'<a href="\1">\1</a>', part)
                   for part in re.split(r"(<a [^>]*>.*?</a>)", rest))
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], rest)


def cells(row: str) -> list[str]:
    """A table row's cells: split on |, but not on one inside `code`."""
    row = row.strip()
    row = row[1:] if row.startswith("|") else row
    row = row[:-1] if row.endswith("|") and not row.endswith("\\|") else row
    out, cur, code = [], "", False
    for ch in row:
        if ch == "`":
            code = not code
        if ch == "|" and not code:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    out.append(cur.strip())
    return out


def indent_of(line: str) -> int:
    """How many spaces a line starts with."""
    return len(line) - len(line.lstrip(" "))


def starts_block(line: str) -> bool:
    """Whether a line starts a block of its own (a list, code, a heading, a picture or a table), ending a paragraph."""
    return bool(LIST.match(line) or FENCE.match(line) or HEADING.match(line) or PICTURE.match(line.strip()) or line.lstrip().startswith("|"))


class Renderer:
    """Turns a wiki page's Markdown into the website's HTML, collecting its headings for its contents. up: the way
    from the page to the site's root ("../"); videos: the site's videos/ folder, to see which videos are there."""
    def __init__(self, link, anchor_label: str = UI["en"]["anchor"], up: str = "", videos: Path | None = None,
                 also: dict[str, str] | None = None):
        self.link = link
        self.also = also or {}   # (a translation's headings: each one's English anchor, that a link to it there has)
        self.anchor_label = anchor_label
        self.up, self.videos = up, videos
        self.headings: list[tuple[int, str, str]] = []   # (level, id, text), for the page's own contents

    def video(self, alt: str, name: str) -> str:
        """A video's player, its thumbnail shown until it plays; or, when it isn't on the site, a link to it on the
        media release."""
        label = html.escape(alt, quote=True)
        if not (self.videos and (self.videos / f"{name}.mp4").is_file()):
            return f'<p><a href="{GITHUB}/releases/download/{MEDIA_TAG}/{name}.mp4">{label}</a></p>'
        src = f"{self.up}videos/{name}"
        poster = f' poster="{src}.jpg"' if (self.videos / f"{name}.jpg").is_file() else ""
        return (f'<figure class="doc-video"><video controls preload="none" playsinline width="1920" height="1080"{poster} '
                f'src="{src}.mp4" aria-label="{label}"><a href="{src}.mp4">{label}</a></video>'
                f"<figcaption>{label}</figcaption></figure>")

    def picture(self, alt: str, name: str) -> str:
        """A picture of Hoard, with its size (so the page doesn't move as it loads), that opens at its full size."""
        head = (PICTURES / name).read_bytes()[:30]   # (a lossy WebP, as docs_pictures.py saves them: its size is in its first frame)
        if head[:4] != b"RIFF" or head[8:16] != b"WEBPVP8 ":
            raise ValueError(f"{name}: not a picture as docs_pictures.py saves them")
        width, height = (int.from_bytes(head[k:k + 2], "little") & 0x3fff for k in (26, 28))
        src, label = f"{self.up}img/docs/{name}", html.escape(alt, quote=True)
        return (f'<figure class="doc-pic{" tall" if height > 1.25 * width else ""}"><a href="{src}"><img src="{src}" alt="{label}" width="{width}" height="{height}" '
                f'loading="lazy" decoding="async"></a></figure>')

    def inline(self, text: str) -> str:
        """A line's inline Markdown (links, code, emphasis) as HTML."""
        return inline(text, self.link)

    def blocks(self, lines: list[str]) -> str:
        """Lines of Markdown as HTML blocks: paragraphs, lists, code, headings, tables and notes."""
        out, i, n = [], 0, len(lines)
        while i < n:
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            if FENCE.match(line):   # a code block, as it is
                pad, i, code = indent_of(line), i + 1, []
                while i < n and not FENCE.match(lines[i]):
                    code.append(lines[i][min(pad, indent_of(lines[i])):])
                    i += 1
                i += 1
                out.append(f"<pre><code>{html.escape(chr(10).join(code))}</code></pre>")
                continue
            m = VIDEO.match(line.strip())
            if m:   # a video: its player (see the top of this file)
                out.append(self.video(m.group(1), m.group(2)))
                i += 1
                continue
            m = PICTURE.match(line.strip())
            if m:
                out.append(self.picture(m.group(1), m.group(2)))
                i += 1
                continue
            if line.lstrip().startswith("<"):   # raw HTML (Home's logo): not on the site
                while i < n and lines[i].strip():
                    i += 1
                continue
            m = HEADING.match(line)
            if m:
                level, text = len(m.group(1)), m.group(2)
                anchor = slug(text)
                level = max(level, 2)   # (the page's title is its only <h1>)
                self.headings.append((level, anchor, re.sub(r"[*`]", "", text)))
                english = self.also.get(anchor, anchor)
                other = f'<span id="{html.escape(english, quote=True)}"></span>' if english != anchor else ""
                out.append(f'<h{level} id="{html.escape(anchor, quote=True)}">{other}{self.inline(text)}'
                           f'<a class="anchor" href="#{html.escape(anchor, quote=True)}" aria-label="{self.anchor_label}">#</a></h{level}>')
                i += 1
                continue
            if line.lstrip().startswith("|") and i + 1 < n and SEPARATOR.match(lines[i + 1]):
                head, i, rows = cells(line), i + 2, []
                while i < n and lines[i].lstrip().startswith("|"):
                    rows.append(cells(lines[i]))
                    i += 1
                # each cell names its column (data-label): on a phone, a row is a card with its values under them
                labels = [html.escape(plain(self.inline(c)), quote=True) for c in head]
                out.append('<div class="table"><table><thead><tr>' + "".join(f"<th>{self.inline(c)}</th>" for c in head)
                           + "</tr></thead><tbody>" + "".join(
                               "<tr>" + "".join((f'<td data-label="{labels[k]}">' if k < len(labels) and labels[k] else "<td>")
                                                + f"{self.inline(c)}</td>" for k, c in enumerate(r)) + "</tr>" for r in rows)
                           + "</tbody></table></div>")
                continue
            m = LIST.match(line)
            if m:
                i = self.list(lines, i, out)
                continue
            para = []
            while i < n and lines[i].strip() and not (para and starts_block(lines[i])):
                para.append(lines[i].strip())
                i += 1
            out.append(f"<p>{self.inline(' '.join(para))}</p>")
        return "\n".join(out)

    def list(self, lines: list[str], i: int, out: list[str]) -> int:
        """A list from line i (its items, each with whatever is indented under it), and where it ends."""
        n = len(lines)
        first = LIST.match(lines[i])
        indent, ordered = len(first.group(1)), first.group(2)[0].isdigit()
        items = []
        while i < n:
            m = LIST.match(lines[i])
            if not m or len(m.group(1)) != indent or m.group(2)[0].isdigit() != ordered:
                break
            inner = indent + len(m.group(2)) + 1
            body, i = [m.group(3)], i + 1
            while i < n:
                line = lines[i]
                if not line.strip():   # a blank line: the item goes on if what follows is indented under it
                    j = i
                    while j < n and not lines[j].strip():
                        j += 1
                    if j < n and indent_of(lines[j]) > indent:
                        body.extend([""] * (j - i))
                        i = j
                        continue
                    break
                if indent_of(line) <= indent:
                    break
                body.append(line[min(inner, indent_of(line)):])
                i += 1
            items.append(body)
            j = i
            while j < n and not lines[j].strip():
                j += 1
            after = LIST.match(lines[j]) if j < n else None
            if after and after.group(2) != "1.":   # the list goes on after a blank line (one from 1 is another list)
                i = j
        tag = "ol" if ordered else "ul"
        start = int(first.group(2)[:-1]) if ordered else 1
        out.append(f"<{tag}{f' start={start}' if ordered and start != 1 else ''}>")
        for body in items:
            inner_html = self.blocks(body)
            if inner_html.count("<p>") == 1 and inner_html.startswith("<p>"):   # a short item: no paragraph in it
                inner_html = inner_html[3:].replace("</p>", "", 1)
            out.append(f"<li>{inner_html}</li>")
        out.append(f"</{tag}>")
        return i


def contents(pages: Pages, lang: str = "en") -> tuple[list[tuple[str, list[str]]], dict[str, str]]:
    """What the docs' sidebar lists, from wiki/_Sidebar.md: each group's name, in the docs' language, and its pages (by
    their English names); and each page's title as it names it. In a translation, each page has its own name, and an
    English page with no translation its English one."""
    english = pages.english or pages
    titles, groups = {}, []
    for line in english.text.get("_Sidebar", "").splitlines():
        line = line.strip()
        m = re.match(r"^(?:- )?\*{0,2}\[([^\]]+)\]\(([^)#]+)\)\*{0,2}$", line)
        if m:
            titles[m.group(2)] = m.group(1)
            if not groups:
                groups.append(("", []))
            groups[-1][1].append(m.group(2))
            continue
        m = re.match(r"^\*\*(.+)\*\*$", line)
        if m:
            groups.append((LANGS[lang]["groups"].get(m.group(1), m.group(1)) if pages.english else m.group(1), []))
    if pages.english:
        for name in titles:
            if name in pages.named:
                titles[name] = LANGS[lang]["home"] if name == "Home" else pages.named[name].replace("-", " ")
    return groups, titles


def parts_of(pages: Pages, page: str, lang: str) -> list[tuple[str, str, list[Doc]]]:
    """The parts of a wiki page's area, in their groups: each group's name in English and in the docs' language ("" for an
    area with no groups), and its pages. The area whose first page is another wiki page has those of both (docs_map.py)."""
    page = next((of for of, first in docs_map.FIRST_PAGE.items() if first == page and of in pages.areas), page)
    return [(group["en"] if group else "", group[lang] if group else "", [pages.docs[f"{stem}.html"] for stem, _ in those])
            for group, those in pages.areas.get(page, [])] if page in pages.named else []


def sidebar(pages: Pages, doc: Doc, lang: str = "en") -> str:
    """The docs' sidebar: its groups and pages, and under the one you're in, that area's own pages (in groups that open
    and close, in a long area), with the one you're on marked."""
    groups, titles = contents(pages, lang)
    area = docs_map.FIRST_PAGE.get(doc.page, doc.page)

    def link(file: str, title: str) -> str:
        """A page's line, marked when it's this one."""
        here = ' aria-current="page"' if file == doc.file else ""
        return f'<a href="{file}"{here}>{html.escape(title)}</a>'

    def inside(name: str) -> str:
        """The pages of the area you're in, under its line."""
        out = []
        for _, group, docs in parts_of(pages, name, lang):
            these = "".join(f"<li>{link(d.file, d.title)}</li>" for d in docs)
            opened = " open" if doc in docs else ""
            out.append(f"<li><details{opened}><summary>{html.escape(group)}</summary><ul>{these}</ul></details></li>" if group else these)
        return f'<ul class="docs-area">{"".join(out)}</ul>' if out else ""

    parts = []
    for label, names in groups:
        if area not in names and set(names) <= UNTRANSLATED:
            continue   # (Development and Releasing, for people working on Hoard itself: linked from Home, not listed)
        if label:
            parts.append(f"<h2>{html.escape(label)}</h2>")
        lines = []
        for n in (n for n in names if n not in docs_map.FIRST_PAGE or docs_map.FIRST_PAGE[n] not in names):
            away = "../" if pages.english and n not in pages.named else ""   # (an English page, from a translation)
            lines.append(f"<li>{link(away + page_file(n), titles[n])}{inside(n) if n == area and not away else ''}</li>")
        parts.append("<ul>" + "".join(lines) + "</ul>")
    return "\n".join(parts)


def in_order(pages: Pages, lang: str) -> list[tuple[str, str]]:
    """Every page's file and title in the order they're read: the sidebar's, each area's parts after its first page."""
    groups, titles = contents(pages, lang)
    out = []
    for _, names in groups:
        for name in names:
            if name in pages.named and name not in docs_map.FIRST_PAGE:
                out.append((page_file(name), titles[name]))
                out += [(d.file, d.title) for _, _, docs in parts_of(pages, name, lang) for d in docs]
    return out


def languages(lang: str, file: str, have: dict[str, set[str]]) -> tuple[str, str]:
    """This page in each language the docs are in (that language's first page, where it has no such page): links for
    the sidebar, and the <link rel="alternate"> lines for search engines."""
    links, alternates = [], []
    for code in have:
        path = FOLDER[code] + (file if file in have[code] else "index.html")
        if file in have[code]:
            alternates.append(f'  <link rel="alternate" hreflang="{code}" href="{SITE}{path}">\n')
        if code == lang:
            links.append(f'<b lang="{code}">{UI[code]["name"]}</b>')
        else:
            links.append(f'<a href="{"" if lang == "en" else "../"}{path}" lang="{code}" hreflang="{code}">{UI[code]["name"]}</a>')
    if len(alternates) > 1:
        alternates.append(f'  <link rel="alternate" hreflang="x-default" href="{SITE}{file}">\n')
    else:
        alternates = []
    return f'<p class="docs-langs">{" · ".join(links)}</p>', "".join(alternates)


PAGE = """<!doctype html>
<html lang="{lang}"{folder}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{headtitle}</title>
  <meta name="description" content="{description}">
  <meta property="og:site_name" content="Hoard">
  <meta property="og:title" content="{headtitle}">
  <meta property="og:description" content="{description}">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{SITE}{file}">
  <meta property="og:image" content="https://hoard.furryup.link/{card}">
  <meta property="og:image:type" content="image/jpeg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="{card_said}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="theme-color" content="#F0B429">
  <meta name="color-scheme" content="dark light">
{alternates}  <link rel="icon" href="{up}favicon.ico">
{preloads}  <link rel="stylesheet" href="{up}styles.css">
</head>
<body>
  <div class="glow" aria-hidden="true"><div class="glow-in"></div></div>
  <a class="skip" href="#main">{skip}</a>
  {header}

  <div class="docs">
    <aside class="docs-side" aria-label="{docs}">
      {langs}
      <div class="docs-search" role="search">
        <input id="docSearch" type="search" placeholder="{search}" aria-label="{search}" autocomplete="off" data-none="{none}">
        <ol id="docResults" hidden></ol>
      </div>
      <button type="button" class="docs-open" popovertarget="docNav">{pages}</button>
      <nav id="docNav" aria-label="{pages}" popover>
{sidebar}
      </nav>
    </aside>
    <main id="main" class="doc">
{crumbs}      <h1>{title}</h1>
{body}
{beside}      <p class="doc-edit small">{edit}</p>
    </main>
    <nav class="doc-toc" aria-label="{toc}">{tocs}</nav>
  </div>

  {footer}
  <script src="{up}site.js" defer></script>
</body>
</html>
"""


def plain(fragment: str) -> str:
    """Text of an HTML fragment, for search and the description: no space where a bold word or a link begins and ends."""
    text = re.sub(r"</?(?:a|b|i|em|strong|code|kbd|span)\b[^>]*>", "", fragment)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def opening(body: str) -> str:
    """What a page says before its first heading, without its pictures, or its tables and commands, whose words make no
    sentence. Where there's only a table, what its rows say."""
    first = re.sub(r"<figure.*?</figure>", "", body.split("<h2", 1)[0], flags=re.S)
    said = plain(re.sub(r"<table>.*?</table>|<pre.*?</pre>", "", first, flags=re.S))
    return said or ". ".join(plain(row).rstrip(".") for row in re.findall(r"<tr><td[^>]*>.*?</td><td[^>]*>(.*?)</td>", first, re.S))


def describe(text: str, limit: int = 200) -> str:
    """A page's description, for search engines and link previews, from its opening text: the whole sentences that
    fit in limit characters, so it never stops part way through one ("...up to date when creators"). A first sentence
    longer than that ends at a word, with an ellipsis."""
    text = re.sub(r"\s+([,.;:!?)、。])(?=\s|$)", r"\1", text)   # (no space left before a comma where a link was)
    sentences = re.split(r"(?<=[.!?])(?<!\.\.\.)\s+|(?<=[。！？])\s*", text)   # (a button's "Share..." ends none)
    out = ""
    for sentence in filter(None, sentences):
        joined = f"{out} {sentence}".strip() if not re.search(r"[。！？]$", out) else out + sentence
        if len(joined) > limit:
            break
        out = joined
    if out or len(text) <= limit:
        return out or text
    cut = text[:limit - 1]
    if " " in cut and not text[limit - 1].isspace():   # (not part way through a word)
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(",;: ") + "…"


def build(out: Path, folder: Path = WIKI, areas: dict | None = None) -> list[str]:
    """Write every page to out (a folder: docs/ on the site) with search.json, and each translation's to its own
    folder in it (docs/ja/, docs/pt-br/). Returns the pages written. Raises BrokenLink for a link to a page or heading that isn't
    there. areas: how the long pages are cut, when not as docs_map.py says."""
    english = Pages(folder, areas=areas)
    every = {"en": english}
    every.update({lang: Pages(folder / lang, english) for lang in LANGS if (folder / lang).is_dir()})
    have = {lang: set(pages.docs) for lang, pages in every.items()}
    written = []
    for lang, pages in every.items():
        written += [FOLDER[lang] + f for f in _build(lang, pages, out / FOLDER[lang], have, out.parent / "videos")]
    return written


def bar_and_footer(lang: str, doc: Doc, up: str, have: dict[str, set[str]]) -> tuple[str, str]:
    """The site's bar and footer for a docs page, with the links to it in the docs' other languages (the docs' first page
    there, for a page one hasn't got), themselves in the page's language."""
    tab = COMPARE if doc.page == "Hoard-and-Other-Tools" else "docs/"   # (the comparison has a tab of its own)
    langs = {code: f"docs/{FOLDER[code]}" + (doc.file if doc.file in there and doc.page != "Home" else "") for code, there in have.items()}
    if lang == "en":
        return header(tab, up=up, langs=langs), footer(up=up, langs=langs)
    folder, said = f"docs/{FOLDER[lang]}", site_translations.words(lang)
    return tuple(site_translations.chrome(part, lang, langs, folder, said) for part in (header(tab, langs=langs), footer(langs=langs)))


@dataclass
class Drawn:
    """A docs page's HTML, with what other pages say of it: its title, its opening words, its headings and its first
    picture."""
    body: str
    title: str
    intro: str
    headings: list[tuple[int, str, str]]
    picture: str


def card(file: str, title: str, said: str, picture: str = "", old: str = "") -> str:
    """One card on an area's first page (or the docs'): a page's title, what it's about, and its first picture. old: the
    old anchors of what's on it now."""
    shown = f'<img src="{picture}" alt="" loading="lazy" decoding="async">' if picture else ""
    return (f'<li{" class=has-picture" if picture else ""}>{old}<a href="{html.escape(file, quote=True)}">{shown}<b>{html.escape(title)}</b>'
            f"<span>{html.escape(said)}</span></a></li>")


def about(drawn: Drawn) -> str:
    """What a page's card says: its opening words, or its first headings where it starts with one."""
    if drawn.intro:
        return describe(drawn.intro, 140)
    first, *more = [words for level, _, words in drawn.headings if level == 2] or [""]
    for words in more:
        if len(first) + len(words) > 140:
            break
        first += f" · {words}"
    return first


def cards(pages: Pages, doc: Doc, drawn: dict[str, Drawn], lang: str) -> str:
    """The cards on an area's first page, in their groups. Each has the anchors its sections had while they were on this
    page, in the docs' language and in English, with where each is now (site-ui/site.js sends an old link there)."""
    groups = parts_of(pages, doc.page, lang)
    was: dict[str, dict[str, str]] = {}   # {the part's file: {an old anchor: where it is now}}
    for (name, anchor), (file, now) in pages.moved.items():
        if name == doc.name:
            for old in (anchor, doc.also.get(anchor, anchor)):
                was.setdefault(file, {})[old] = file + (f"#{now}" if now else "")
    for old, stem in docs_map.MOVED.get(doc.page, {}).items():
        if f"{stem}.html" in pages.docs:
            was.setdefault(f"{stem}.html", {})[old] = f"{stem}.html"
    out = []
    for english, group, docs in groups:
        if group:
            out.append(f'<h2 id="part-{slug(english)}">{html.escape(group)}</h2>')
        out.append('<ul class="doc-cards">' + "".join(
            card(d.file, drawn[d.file].title, about(drawn[d.file]), drawn[d.file].picture, "".join(
                f'<span id="{html.escape(old, quote=True)}" data-to="{html.escape(to, quote=True)}"></span>' for old, to in was.get(d.file, {}).items()))
            for d in docs) + "</ul>")
    shown = {d.file for _, _, docs in groups for d in docs}
    away = "".join(f'<span id="{html.escape(old, quote=True)}" data-to="{html.escape(to, quote=True)}"></span>'
                   for file, those in was.items() if file not in shown for old, to in those.items())
    return "\n".join([*out, *([f"<p hidden>{away}</p>"] if away else [])]) if out else ""


def find_your_way(body: str, pages: Pages, drawn: dict[str, Drawn], up: str) -> str:
    """Home's table of what to read for what, as cards: a page each, with what it's for."""
    table = re.search(r'<div class="table"><table>(?:(?!</table>).)*?</table></div>', body, re.S)
    if not table:
        return body
    made, had = [], set()
    for row in re.findall(r"<tr>(<td.*?)</tr>", table.group(0), re.S):
        want, where = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)[:2]
        for to, title in re.findall(r'<a href="([^"]+)">(.*?)</a>', where):
            file = html.unescape(to).partition("#")[0]
            if to in had or not drawn.get(file) and not to.startswith("../"):
                continue
            had.add(to)
            picture = drawn[file].picture if file in drawn else ""
            made.append(card(html.unescape(to), plain(title), plain(want), picture))
    return body[:table.start()] + f'<ul class="doc-cards">{"".join(made)}</ul>' + body[table.end():] if made else body


def _build(lang: str, pages: Pages, out: Path, have: dict[str, set[str]], videos: Path | None = None) -> list[str]:
    """Write one language's pages, returning the files written. videos: the site's videos/ folder."""
    ui, up = UI[lang], "../" if lang == "en" else "../../"
    out.mkdir(parents=True, exist_ok=True)
    _, titles = contents(pages, lang)
    drawn: dict[str, Drawn] = {}
    for doc in pages.docs.values():
        r = Renderer(lambda target, doc=doc: pages.href(target, doc.name, doc.file), ui["anchor"], up, videos, doc.also)
        body = r.blocks(doc.text.splitlines())
        title = doc.title or (ui["docs"] if doc.page == "Home" else titles.get(doc.page, doc.name.replace("-", " ")))
        first = re.search(r'<figure class="doc-pic[^>]*><a href="([^"]+)"', body)
        drawn[doc.file] = Drawn(body, title, opening(body), r.headings,
                                first.group(1) if first else "")
    for of, docs in ((doc, [d for _, _, those in parts_of(pages, doc.page, lang) for d in those]) for doc in pages.docs.values() if not doc.title):
        if not drawn[of.file].picture:   # (an area with no picture on its first page shows its first part's, on the docs' first page)
            drawn[of.file].picture = next((drawn[d.file].picture for d in docs if drawn[d.file].picture), "")
    order = in_order(pages, lang)
    index = []
    for doc in pages.docs.values():
        page, it = doc.page, drawn[doc.file]
        body, title = it.body, it.title
        found = list(it.headings)
        if doc.page == "Home":
            body = find_your_way(body, pages, drawn, up)
        elif not doc.title:   # an area's first page: its intro, its cards, then what's left
            made = cards(pages, doc, drawn, lang)
            if made:
                intro, h2, rest = body.partition("<h2")
                body = "\n".join(filter(None, (intro.rstrip(), made, h2 + rest)))
                found = [(2, f"part-{slug(english)}", group) for english, group, _ in parts_of(pages, page, lang) if group] + found
        area = docs_map.FIRST_PAGE.get(page, page)
        under = titles.get(area, "") if doc.title else ""   # (the area a part is in)
        intro = describe(it.intro) or f"{f'{under}: ' if under else ''}{title}: Hoard's documentation."
        toc = "".join(f'<a class="l{lvl}" href="#{html.escape(a, quote=True)}">{html.escape(t)}</a>'
                      for lvl, a, t in found if lvl <= 3)
        toc = f"<h2>{ui['toc']}</h2>{toc}" if toc else ""
        langs, alternates = languages(lang, doc.file, have)
        edit = ui["edit"].format(wiki=f"{GITHUB}/wiki/{quote(doc.name)}" + (f"#{quote(doc.at)}" if doc.at else ""),
                                 source=f"{GITHUB}/blob/main/wiki/{quote(doc.name)}.md",
                                 english=f"../{doc.file}", issue=html.escape(ISSUE, quote=True))
        top, foot = bar_and_footer(lang, doc, up, have)
        folder = f' data-folder="{FOLDER[lang]}"' if FOLDER[lang] else ""   # (the site's pages in it: site-ui/say.js)
        social, social_said = CARD[lang]
        headtitle = title if page == "Home" else " · ".join(filter(None, (title, under, ui["docs"])))
        text = (PAGE.replace("{header}", top).replace("{footer}", foot).replace("{folder}", folder)
                .replace("{preloads}", preloads(up)).replace("{alternates}", alternates).replace("{up}", up)
                .replace("{langs}", langs).replace("{sidebar}", sidebar(pages, doc, lang)).replace("{tocs}", toc).replace("{edit}", edit)
                .replace("{crumbs}", crumbs(doc, area, under, ui)).replace("{beside}", beside(doc.file, order, ui))
                .replace("{lang}", lang).replace("{skip}", ui["skip"]).replace("{docs}", ui["docs"])
                .replace("{search}", ui["search"]).replace("{none}", ui["none"]).replace("{pages}", ui["pages"])
                .replace("{toc}", ui["toc"]).replace("{SITE}", SITE).replace("{file}", FOLDER[lang] + doc.file)
                .replace("{card}", social).replace("{card_said}", html.escape(social_said, quote=False))
                .replace("{description}", html.escape(intro, quote=True))
                .replace("{headtitle}", html.escape(headtitle))
                .replace("{title}", html.escape(title))
                .replace("{body}", body))
        if folder:
            text = site_translations.with_words(text, site_translations.scripts_words(lang))
        (out / doc.file).write_text(text, "utf-8")
        # search: each section, by its heading, with its words, and the page it's on
        where = " › ".join(filter(None, (under, title)))
        for sec in re.split(r'(?=<h[23] id=")', it.body):
            m = re.match(r'<h[23] id="([^"]+)">(.*?)<a class="anchor"', sec)
            index.append({"page": doc.file, "title": where if m else under, "anchor": m.group(1) if m else "",
                          "heading": plain(m.group(2)) if m else title, "text": plain(sec)[:1200]})
    (out / "search.json").write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")), "utf-8")
    return list(pages.docs)


def crumbs(doc: Doc, area: str, under: str, ui: dict[str, str]) -> str:
    """The way back from a page, above its title: the docs' first page, and the area a part is in."""
    if doc.page == "Home":
        return ""
    up = f' <span aria-hidden="true">›</span> <a href="{page_file(area)}">{html.escape(under)}</a>' if under else ""
    return f'      <p class="doc-crumbs"><a href="./">{ui["docs"]}</a>{up}</p>\n'


def beside(file: str, order: list[tuple[str, str]], ui: dict[str, str]) -> str:
    """The pages before and after this one, at its foot."""
    at = next((n for n, (f, _) in enumerate(order) if f == file), None)
    if at is None:
        return ""
    links = []
    for n, rel, label in ((at - 1, "prev", ui["before"]), (at + 1, "next", ui["after"])):
        if 0 <= n < len(order):
            to, title = order[n]
            links.append(f'<a class="{rel}" rel="{rel}" href="{"./" if to == "index.html" else to}"><small>{label}</small>{html.escape(title)}</a>')
    return f'      <nav class="doc-beside" aria-label="{ui["before"]}, {ui["after"]}">{"".join(links)}</nav>\n' if links else ""


def main(argv: list[str]) -> int:
    """Build the website's docs from the wiki into the folder given."""
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__.strip().split("\n\n")[1])
        return 2
    try:
        written = build(Path(argv[0]))
    except BrokenLink as e:
        print(f"The docs weren't built: {e}", file=sys.stderr)
        return 1
    print(f"Built {len(written)} pages into {argv[0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
