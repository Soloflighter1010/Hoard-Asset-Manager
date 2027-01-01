"""Hoard's website (site/, issue #27), deployed to GitHub Pages in front of the VCC listing by build-listing.yml:
complete, loading nothing from elsewhere, pointing at the real listing and downloads, and laid out on deploy so
that VCC's addresses keep working."""
from __future__ import annotations

import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from tests.isolation import IsolatedTestCase
from tests.installed import needs
from tests.serving import serve
from html.parser import HTMLParser
from urllib.parse import unquote
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SITE = REPO / "site"
WORKFLOW = REPO / ".github" / "workflows" / "build-listing.yml"
RELEASES = "https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/latest"

sys.path.insert(0, str(REPO / "scripts"))
import build_site_changelog as changelog  # noqa: E402
import build_site_docs as docs  # noqa: E402
import docs_map  # noqa: E402
import build_press_kit as press  # noqa: E402
import example_product as example  # noqa: E402
import build_extension  # noqa: E402
import version_assets  # noqa: E402
import site_chrome  # noqa: E402
import site_translations  # noqa: E402
import build_vcc_page  # noqa: E402
import build_theme_presets  # noqa: E402


# a picture in place of each video's thumbnail (a 1 x 1 GIF: a browser shows it, whatever its name says)
PIXEL = bytes.fromhex("47494638396101000100800000000000ffffff21f90401000000002c00000000010001000002024401003b")


def deployed_videos(out: Path) -> None:
    """The videos the deploy puts in videos/ from the media release (each film's landscape ones and their
    thumbnails, in each language): empty stand-ins, named as the release names them."""
    folder = out / "videos"
    folder.mkdir(exist_ok=True)
    for film in (REPO / "promo" / "films").glob("*.json"):
        for lang in ("en", "ja", "ko"):
            (folder / f"hoard-{film.stem}-{lang}-landscape.mp4").write_bytes(b"")
            (folder / f"hoard-{film.stem}-{lang}-landscape.jpg").write_bytes(PIXEL)


def built_site() -> Path:
    """The site as deployed: site/ with its What's new page built from CHANGELOG.md, its pages in other languages, the
    videos from the media release, and the docs from wiki/."""
    out = Path(tempfile.mkdtemp()) / "site"
    shutil.copytree(SITE, out)
    changelog.main([str(out / "changelog.html")])
    site_translations.build(out)
    deployed_videos(out)
    docs.build(out / "docs")
    press.build(out)
    example.build(out / "examples")   # (the asset manifest's example product: manifest.html's download)
    build_extension.for_site(out)      # (and its browser extension's, for Chrome and Firefox)
    return out


PAGES = ("index.html", "testers.html", "changelog.html", "credits.html", "how-it-works.html", "trust.html", "ai.html",
         "stores.html", "set.html", "save-for-hoard.html", "send-to-hoard.html", "press.html", "manifest.html", "404.html",
         "theme-builder.html", "stats.html")


def every_page(site: Path) -> list[str]:
    """Every page of the built site, the docs' too, in every language, by its path in the site."""
    return list(PAGES) + sorted(p.relative_to(site).as_posix() for folder in ("docs", *TRANSLATED) for p in (site / folder).rglob("*.html"))


# The folders of the pages in other languages: the site's own, and the docs' (their bar and footer are translated too)
TRANSLATED = tuple(info["folder"].rstrip("/") for info in site_translations.LANGS.values())


def site_sources(entry: Path) -> list[Path]:
    """A page script's sources (site-ui/: scripts/build_site_ui.mjs builds it from them): its entry, and each module and
    Svelte part followed from it through what it imports."""
    found, todo = [], [entry]
    while todo:
        part = todo.pop()
        if part in found or not part.is_file():   # (an entry not written yet: scripts/build_site_ui.mjs --check says so)
            continue
        found.append(part)
        todo += [(part.parent / name).resolve() for name in re.findall(r'from "(\./[\w.-]+\.(?:svelte|js))"', part.read_text("utf-8"))]
    return found


def drawn_ids(html: str) -> set[str]:
    """The ids a page's own scripts draw in it: those in the Svelte parts (site-ui/) its script is built from."""
    built = dict((src, entry) for entry, src in re.findall(r"'(site-ui/[\w-]+\.js)': '(site/[\w-]+\.js)'",
                                                        (REPO / "scripts" / "build_site_ui.mjs").read_text("utf-8")))
    return {i for src in re.findall(r'<script src="(?:\.\./)*([\w-]+\.js)"', html) if f"site/{src}" in built
            for part in site_sources(REPO / built[f"site/{src}"]) for i in re.findall(r'\bid="([A-Za-z][\w-]*)"', part.read_text("utf-8"))}


class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids, self.external_loads = [], set(), []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        for key in ("href", "src", "srcset"):
            v = a.get(key)
            if not v:
                continue
            # a srcset lists several files, each with its width ("img/a-800.webp 800w, img/a.webp 1600w")
            for one in ([c.split()[0] for c in v.split(",") if c.strip()] if key == "srcset" else [v]):
                self.refs.append((tag, key, one))
                loads = tag in ("script", "img", "source") or (tag == "link" and a.get("rel") in ("stylesheet", "icon", "preload"))
                if loads and re.match(r"https?://", one):
                    self.external_loads.append(one)


class TheSite(IsolatedTestCase):

    def setUp(self):
        self.html = (SITE / "index.html").read_text("utf-8")
        self.page = Refs()
        self.page.feed(self.html)

    def test_everything_it_uses_is_here(self):
        import posixpath
        site = built_site()
        ids = {}
        for name in every_page(site):
            refs = Refs()
            refs.feed((site / name).read_text("utf-8"))
            ids[name] = refs.ids | drawn_ids((site / name).read_text("utf-8"))   # (and what its script draws)
        for name in every_page(site):
            page = Refs()
            page.feed((site / name).read_text("utf-8"))
            page.ids = ids[name]
            for tag, key, value in page.refs:
                if re.match(r"(https?|vcc|mailto|hoard):", value):   # (hoard://: Open in Hoard, issue #396)
                    continue
                if tag == "base":   # 404.html, shown at any address: its links from the site's root
                    self.assertEqual((name, value), ("404.html", "/"))
                    continue
                if value.startswith("javascript:"):   # Save for Hoard's and Send to Hoard's bookmarks: on their own pages, to drag
                    self.assertIn((name.rsplit("/", 1)[-1], tag), {("save-for-hoard.html", "a"), ("send-to-hoard.html", "a")},
                                  f"{name}: a javascript: link")
                    continue
                if value.startswith("#"):
                    self.assertIn(value[1:], page.ids, f"{name}: {value}")
                    continue
                path, _, anchor = value.partition("#")
                target = posixpath.normpath(posixpath.join(posixpath.dirname(name), path)) if path else name
                if target == "vcc":
                    continue   # the listing's page, put at vcc/ on deploy
                if target == "demo" or target.startswith("demo/"):
                    continue   # Try Hoard (issue #394), built at demo/ on deploy: test_site_demo builds and checks it
                if target in (".", "docs") or path.endswith("/"):
                    target = posixpath.join("" if target == "." else target, "index.html")
                self.assertTrue((site / target).is_file(), f"{name}: {value}")
                if anchor and target in ids:   # a section of a page
                    self.assertIn(anchor, ids[target], f"{name}: {value}")
            self.assertEqual(page.external_loads, [], f"{name} loads nothing from other sites")
        css = (SITE / "styles.css").read_text("utf-8")
        for url in re.findall(r"url\(([^)]+)\)", css):
            self.assertTrue((SITE / url.strip("\"'")).is_file(), url)

    def test_it_loads_nothing_from_other_sites(self):
        self.assertEqual(self.page.external_loads, [])
        css = (SITE / "styles.css").read_text("utf-8")
        self.assertNotRegex(css, r"url\(\s*[\"']?https?://|@import")
        # (site.js is built from site-ui/site.js and the Svelte parts it draws with: scripts/build_site_ui.mjs)
        js = "".join(p.read_text("utf-8") for p in site_sources(REPO / "site-ui" / "site.js"))
        self.assertEqual(set(re.findall(r"fetch\((?:new URL\()?[`'\"]([^`'\"]*)", js)), {"latest.json", "search.json", "blender/index.json"},
                         "only the latest release's files, Hoard for Blender's listing and the docs' search list, all from the site itself")
        self.assertNotIn("api.github.com", js, "a visit never asks GitHub: the deploy writes latest.json")
        deploy = (REPO / ".github" / "workflows" / "build-listing.yml").read_text("utf-8")
        self.assertIn("releases/latest", deploy)
        self.assertIn("/latest.json", deploy)
        self.assertNotIn("innerHTML", js, "nothing from GitHub's answer becomes page markup")
        self.assertNotIn("{@html", js, "nothing from GitHub's answer becomes page markup")
        built = (SITE / "site.js").read_text("utf-8")
        self.assertEqual(built.count("fetch("), 3, "and what's built from them asks for nothing more")
        self.assertNotIn("api.github.com", built)

    def test_each_page_links_its_stylesheet_by_version(self):
        """Issue #312: a page never shows with the stylesheet a browser kept from the deploy before. The deploy's last
        step gives each link to the site's own .css and .js the file's version; another site's, a missing file's and
        one already versioned are left alone, and running it again changes nothing."""
        site = Path(tempfile.mkdtemp())
        (site / "docs" / "ja").mkdir(parents=True)
        (site / "styles.css").write_text("body{}", "utf-8")
        (site / "site.js").write_text("1", "utf-8")
        (site / "index.html").write_text('<link rel="stylesheet" href="styles.css"><script src="site.js" defer></script>'
                                         '<script src="https://cdn.example/x.js"></script><link href="gone.css">'
                                         '<a href="docs/index.html">docs</a>', "utf-8")
        (site / "docs" / "ja" / "page.html").write_text('<link href="../../styles.css"><script src="../../site.js?v=1">'
                                                        '</script>', "utf-8")
        self.assertEqual(version_assets.stamp(site), 3)
        css, js = (hashlib.sha256(b).hexdigest()[:10] for b in (b"body{}", b"1"))
        self.assertEqual((site / "index.html").read_text("utf-8"),
                         f'<link rel="stylesheet" href="styles.css?v={css}"><script src="site.js?v={js}" defer></script>'
                         '<script src="https://cdn.example/x.js"></script><link href="gone.css"><a href="docs/index.html">docs</a>')
        self.assertEqual((site / "docs" / "ja" / "page.html").read_text("utf-8"),
                         f'<link href="../../styles.css?v={css}"><script src="../../site.js?v=1"></script>')
        self.assertEqual(version_assets.stamp(site), 0, "once is enough")
        deploy = WORKFLOW.read_text("utf-8")
        step = deploy.index("python3 scripts/version_assets.py")
        for before in ("python3 scripts/build_site_docs.py", "build_site_changelog.py", "build_press_kit.py",
                       'cp -r "$GITHUB_WORKSPACE/site/." .'):
            self.assertLess(deploy.index(before), step, f"after {before}: every page is there")
        self.assertLess(step, deploy.index("actions/upload-pages-artifact"))

    def test_the_videos_are_put_on_the_site_when_it_deploys(self):
        """The videos come from the newest media release on each deploy (each Media run makes one, media-<date>), before
        the docs are built (which play them, or link to that release), so they're never in the repository."""
        deploy = WORKFLOW.read_text("utf-8")
        step = deploy.index('gh release download "$tag"')
        self.assertIn('(.tag_name | test("^media(-[0-9-]+)?$"))', deploy, "the rule build_site_docs.py has")
        self.assertIn("grep -Eqx 'media(-[0-9-]+)?'", deploy)
        self.assertIn("tag=media", deploy, "the first media release's, when the newest can't be found")
        self.assertIn("sort_by(.published_at) | last", deploy, "the newest published one")
        self.assertIn('echo "MEDIA_TAG=$tag" >> "$GITHUB_ENV"', deploy, "for the docs' links to it")
        self.assertLess(step, deploy.index("python3 scripts/build_site_docs.py"))
        self.assertIn("--pattern 'hoard-*-landscape.mp4' --pattern 'hoard-*-landscape.jpg'", deploy)
        self.assertIn('"${{ env.listPublishDirectory }}/videos"', deploy[step - 300:step + 200])
        self.assertEqual([p for p in REPO.glob("site/**/*") if p.suffix in (".mp4", ".webm", ".mov")], [])
        for value in re.findall(r'(?:src|poster|href)="(videos/[^"]+)"', self.html):   # the front page's, on the release
            self.assertRegex(value, r"^videos/hoard-promo-(short|long)-(en|ja|ko)-landscape\.(mp4|jpg)$")

    def test_a_wiki_video_plays_on_the_site(self):
        """A video's line in the wiki (its thumbnail, linking to it) is a player on the site, its thumbnail shown
        until it plays; when the video isn't on the site, a link to it on the media release."""
        line = ("[![Video: how to fix it](https://hoard.furryup.link/videos/hoard-help-x-en-landscape.jpg)]"
                "(https://hoard.furryup.link/videos/hoard-help-x-en-landscape.mp4)")
        videos = Path(tempfile.mkdtemp())
        r = docs.Renderer(lambda t: t, up="../", videos=videos)
        self.assertEqual(r.blocks([line]), '<p><a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/'
                                           'download/media/hoard-help-x-en-landscape.mp4">Video: how to fix it</a></p>')
        (videos / "hoard-help-x-en-landscape.mp4").write_bytes(b"")
        (videos / "hoard-help-x-en-landscape.jpg").write_bytes(PIXEL)
        out = r.blocks(["Before.", "", line, "", "After."])
        self.assertIn('<video controls preload="none" playsinline width="1920" height="1080" '
                      'poster="../videos/hoard-help-x-en-landscape.jpg" src="../videos/hoard-help-x-en-landscape.mp4"', out)
        self.assertIn("<figcaption>Video: how to fix it</figcaption>", out)
        self.assertTrue(out.startswith("<p>Before.</p>") and out.endswith("<p>After.</p>"))

    def test_a_wiki_picture_opens_at_its_full_size(self):
        """A picture's line in the wiki is the picture on the site, with its size, so the page doesn't move as it loads;
        in a list's step too. One that isn't there, or isn't a picture, stops the build."""
        r = docs.Renderer(lambda t: t, up="../")
        line = "![The \"Library\"](https://hoard.furryup.link/img/docs/%s.webp)"
        self.assertEqual(r.blocks([line % "library-en"]),
                         '<figure class="doc-pic"><a href="../img/docs/library-en.webp"><img src="../img/docs/library-en.webp" '
                         'alt="The &quot;Library&quot;" width="1600" height="1000" loading="lazy" decoding="async"></a></figure>')
        self.assertIn('class="doc-pic tall"', r.blocks([line % "library-details-ko"]))
        self.assertIn('class="doc-pic"', r.blocks([line % "stores-en"]))   # (a little taller than it's wide: as wide as the rest)
        out = r.blocks(["1. One.", "", "   " + line % "library-en", "", "   1. A number.", "", "2. Two."])
        self.assertEqual((out.count("<figure"), out.count("<ol"), out.count("<li>")), (1, 2, 3))
        with self.assertRaises(FileNotFoundError):
            r.blocks([line % "nothing-en"])
        folder = Path(tempfile.mkdtemp())
        (folder / "bad-en.webp").write_bytes(PIXEL)
        with mock.patch.object(docs, "PICTURES", folder), self.assertRaises(ValueError):
            r.blocks([line % "bad-en"])

    def test_a_video_not_on_the_site_links_the_newest_media_release(self):
        """Each Media run makes a new release (media-<date>): build-listing.yml gives the newest as MEDIA_TAG, and only
        a media release's own name is taken from it."""
        import importlib
        line = "[![Video: x](https://hoard.furryup.link/videos/hoard-help-x-en-landscape.jpg)](https://hoard.furryup.link/videos/hoard-help-x-en-landscape.mp4)"
        try:
            for given, used in (("media-2026-12-10-1140", "media-2026-12-10-1140"), ("media", "media"),
                                ('media"><script>', "media"), ("v5.3.1", "media"), ("", "media")):
                with mock.patch.dict(os.environ, {"MEDIA_TAG": given}):
                    importlib.reload(docs)
                r = docs.Renderer(lambda t: t, up="../", videos=Path(tempfile.mkdtemp()))
                self.assertIn(f"/releases/download/{used}/hoard-help-x-en-landscape.mp4", r.blocks([line]), given)
        finally:
            with mock.patch.dict(os.environ, {"MEDIA_TAG": ""}):
                importlib.reload(docs)

    def test_every_wiki_video_is_one_the_release_has(self):
        """Each video the wiki shows is a help video's, in its page's language: one promo/ makes and the media release
        has."""
        films = {p.stem for p in (REPO / "promo" / "films").glob("help-*.json")}
        found = 0
        for page in (REPO / "wiki").rglob("*.md"):
            lang = page.parent.name if page.parent.name in ("ja", "ko") else "en"
            for line in page.read_text("utf-8").splitlines():
                if "hoard.furryup.link/videos/" not in line:
                    continue
                m = docs.VIDEO.match(line.strip())
                self.assertTrue(m, f"{page.name}: a video's line as the docs read it: {line}")
                film, said = re.match(r"hoard-(help-[\w-]+)-(en|ja|ko)-landscape$", m.group(2)).groups()
                self.assertIn(film, films, page.name)
                self.assertEqual(said, lang, f"{page.name}: {m.group(2)}")
                found += 1
        self.assertGreaterEqual(found, 27)

    def test_the_glow_is_the_apps(self):
        """The app's glow behind the page: every store's colour, as the app has them, decorative, and still for
        anyone who asks their system for less motion."""
        css = (SITE / "styles.css").read_text("utf-8")
        app = (REPO / "hoard" / "web" / "library.html").read_text("utf-8")
        for store in ("booth", "gumroad", "jinxxy", "payhip", "itch"):
            standard = "\n".join(re.findall(r"^\s*:root \{.*?\n\s*\}", app, re.M | re.S))   # not the colour-blind set
            for colour in re.findall(rf"--{store}: (#[0-9A-F]{{6}})", standard):
                self.assertIn(f"--{store}: {colour}", css, f"{store}'s colour matches the app's")
            self.assertIn(f"var(--{store}) var(--glow)", css)
        self.assertIn('<div class="glow" aria-hidden="true">', self.html)
        self.assertRegex(css, r"@media \(prefers-reduced-motion: reduce\) \{ \.glow-in \{ animation: none; \} \}")
        self.assertRegex(css, r"\.glow \{[^}]*pointer-events: none")

    def test_the_front_page_says_what_it_means_to_a_newcomer(self):
        """The front page reads to someone who has never used Hoard: the letters on the feature cards are
        only their look, never read out ("OL .library"), the Everything tab has no number that isn't the library's, no half-sentences
        ("your products put in", "What takes its room"), and the heading over the services Hoard talks to says what
        the list does ("Nothing is sent anywhere" sat over seven of them)."""
        self.assertNotRegex(self.html, r'<span class="ph[^"]*"><b>', "the feature cards' letters aren't read out")
        self.assertIn('data-store="">Everything</button>', self.html)
        for awkward in ("your products put in", "What takes its room", "what went in from your library",
                        "products put in from the library", "Nothing is sent anywhere"):
            self.assertNotIn(awkward, self.html)
        trust = re.search(r'<section class="trust".*?</section>', self.html, re.S).group(0)
        self.assertIn("<strong>It talks only to what you use.</strong>", trust)
        self.assertIn("GitHub to check for a newer Hoard (you can turn that off in Settings)", trust,
                      "update checks are on unless you turn them off (hoard/config.py)")

    def test_every_feature_card_has_its_letters(self):
        """Each feature card's square has its big letters and its small word, as a product without a picture has in
        Hoard: without them the front page is a column of blank squares."""
        features = re.search(r'<section id="features".*?</section>', self.html, re.S).group(0)
        cards = re.findall(r'<div class="art">(.*?)</div>\s*<h3 class="nm">(.*?)</h3>', features, re.S)
        self.assertEqual(len(cards), features.count('<article class="slot">'))
        for art, title in cards:
            self.assertRegex(art, r'^<span class="ph h\d" aria-hidden="true"><b>[A-Z]{2}</b><small>\.[a-z]+</small></span>', title)

    def test_downloads_work_without_its_script(self):
        buttons = re.findall(r'<a class="button[^"]*" data-file="([^"]+)" href="([^"]+)"', self.html)
        self.assertEqual({f for f, _ in buttons}, {"-windows-setup.exe", "-macos-apple-silicon.dmg", "-macos-intel.dmg",
                                                   "-linux-x86_64.AppImage", "-linux-amd64.deb", "-linux-x86_64.flatpak"})
        self.assertTrue(all(h == RELEASES for _, h in buttons), "each opens the latest release until the script finds its file")

    def test_it_adds_the_real_listing(self):
        listing = json.loads((REPO / "source.json").read_text("utf-8"))["url"]
        self.assertIn(f'value="{listing}"', self.html)
        from urllib.parse import quote
        self.assertIn(f'href="vcc://vpm/addRepo?url={quote(listing, safe="")}"', self.html)

    def test_its_fonts_and_pictures_are_small_and_licensed(self):
        for f in SITE.glob("fonts/*.woff2"):
            self.assertLess(f.stat().st_size, 100_000, f"{f.name}: cut down to the characters the site uses")
        self.assertTrue((SITE / "fonts" / "DelaGothicOne-OFL.txt").is_file())
        self.assertTrue((SITE / "fonts" / "ZenMaruGothic-OFL.txt").is_file())
        for f in SITE.glob("img/*.webp"):
            self.assertLess(f.stat().st_size, 300_000, f.name)
        self.assertIn('media="(prefers-color-scheme: light)"', self.html, "the screenshot matches your light or dark")

    def test_a_shared_link_shows_a_picture(self):
        """A link to the site shared on Discord, X and the like showed no picture: every page names one, by its full
        address (embeds don't follow relative ones), and it's here, the size those sites expect, and small."""
        def jpeg_size(data: bytes):
            """(width, height) from a JPEG's frame header, or None if it isn't a JPEG."""
            if data[:2] != b"\xff\xd8":
                return None
            i = 2
            while i + 9 < len(data):
                marker, length = data[i + 1], int.from_bytes(data[i + 2:i + 4], "big")
                if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                    return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
                i += 2 + length
            return None
        base = "https://hoard.furryup.link/"
        site = built_site()
        cards = set()
        for name in ("index.html", "testers.html", "changelog.html", "credits.html", "how-it-works.html", "trust.html", "ai.html",
                     "stores.html", "set.html", "press.html", "docs/index.html", "docs/Settings.html"):
            html = (site / name).read_text("utf-8")
            image = re.search(r'<meta property="og:image" content="([^"]+)">', html)
            self.assertIsNotNone(image, f"{name}: no og:image")
            self.assertTrue(image.group(1).startswith(base), f"{name}: the picture's full address")
            self.assertIn('<meta name="twitter:card" content="summary_large_image">', html, name)
            for tag in ("og:title", "og:description", "og:url", "og:image:alt"):
                self.assertIn(f'<meta property="{tag}" content="', html, f"{name}: {tag}")
            picture = SITE / image.group(1)[len(base):]
            self.assertTrue(picture.is_file(), image.group(1))
            self.assertLess(picture.stat().st_size, 300_000)
            self.assertEqual(jpeg_size(picture.read_bytes()), (1200, 630), "a JPEG every site shows, at 1.91:1")
            self.assertIn('<meta name="theme-color" content="#F0B429">', html, f"{name}: the embed's edge in Hoard's gold")
            cards.add(image.group(1))
        self.assertEqual(len(cards), 11, "each page its own card, with its name on it (the docs share one)")
        self.assertEqual({p.name for p in SITE.glob("img/social*.jpg")}, {c.rsplit("/", 1)[1] for c in cards},
                         "scripts/make_social_cards.py draws just the cards the pages show")

    def test_the_press_kit_has_everything_it_says(self):
        """press.html: its logos as SVG and PNG, linked; its download, made on deploy, with the logos, every
        screenshot the site shows (full size, dark and light) and the page's words; and every page links it."""
        import zipfile
        page = (SITE / "press.html").read_text("utf-8")
        for name in ("hoard-logo-on-dark", "hoard-logo-on-light", "hoard-mark"):
            for kind in ("svg", "png"):
                self.assertIn(f'href="img/press/{name}.{kind}"', page)
                self.assertTrue((SITE / "img" / "press" / f"{name}.{kind}").is_file(), f"{name}.{kind}")
            svg = (SITE / "img" / "press" / f"{name}.svg").read_text("utf-8")
            self.assertNotIn("var(--", svg, "a file of its own: its colours written in")
            self.assertIn('xmlns="http://www.w3.org/2000/svg"', svg)
        site = built_site()
        # the mascot's GIFs: one of each pose and each moment that Hoard draws (hoard/web/mascot.js)
        drawn = (SITE.parent / "hoard" / "web" / "mascot.js").read_text("utf-8")
        poses = re.findall(r'"(\w+)"', re.search(r"const MASCOT_POSES = \[(.*?)\]", drawn, re.S)[1])
        moments = re.findall(r"(\w+): \d+", re.search(r"const MASCOT_ACT_MS = \{(.*?)\}", drawn)[1])
        self.assertEqual((len(poses), len(moments)), (13, 5))
        gifs = ["hoard-mascot.gif", *(f"hoard-mascot-{n}.gif" for n in poses + moments)]
        for name in gifs:
            self.assertIn(f'href="img/press/{name}" download', page)
            self.assertEqual((SITE / "img" / "press" / name).read_bytes()[:6], b"GIF89a", name)
        self.assertEqual(sorted(p.name for p in (SITE / "img" / "press").glob("*.gif")), sorted(gifs), "and no others")
        with zipfile.ZipFile(site / "press" / "hoard-press-kit.zip") as z:
            names = set(z.namelist())
            about = z.read("hoard-press-kit/About Hoard.txt").decode()
        shots = {f"hoard-press-kit/screenshots/{p.name}" for p in SITE.glob("img/*-dark.webp")} | \
                {f"hoard-press-kit/screenshots/{p.name}" for p in SITE.glob("img/*-light.webp")}
        self.assertTrue(shots and shots <= names, "every screenshot, full size")
        self.assertFalse(any(n.endswith(("-800.webp", "-1200.webp")) for n in names), "not the smaller copies too")
        self.assertIn("hoard-press-kit/logos/hoard-logo-on-dark.svg", names)
        self.assertLessEqual({f"hoard-press-kit/logos/{name}" for name in gifs}, set(names))
        for words in ("In a sentence", "Hoard is a free, open-source desktop app", "Runs on: Windows 10 and 11",
                      "Get in touch"):
            self.assertIn(words, about)
        self.assertNotIn("<", about, "words, not markup")
        for name in PAGES:
            self.assertIn('<a href="press.html">Press kit</a>', (site / name).read_text("utf-8"), f"{name} links it")

    def test_the_chosen_store_tab_has_no_line_on_top(self):
        """The app took the coloured line off the chosen tab's top (with the Local tab); the site follows."""
        self.assertNotRegex((SITE / "styles.css").read_text("utf-8"), r'\.seg button\[aria-checked="true"\]::after')

    def test_it_works_on_a_phone(self):
        self.assertIn('name="viewport" content="width=device-width, initial-scale=1"', self.html)
        self.assertIn("@media (max-width: 760px)", (SITE / "styles.css").read_text("utf-8"))


class Deploying(IsolatedTestCase):
    """The site's workflow: a push that changes what builds it builds it again."""

    def test_every_script_it_runs_is_in_its_paths(self):
        """A commit changing only a script the deploy runs (the press kit's, say) deploys the site (issue #184)."""
        flow = (REPO / ".github" / "workflows" / "build-listing.yml").read_text("utf-8")
        paths = re.search(r"push:\s*\n\s*branches: \[main\]\s*\n\s*paths: \[(.*?)\]", flow, re.S)[1]
        listed = set(re.findall(r'"([^"]+)"', paths))
        run = set(re.findall(r"python3? (scripts/[\w.]+\.py)", flow))
        self.assertTrue(run, "it runs scripts")
        self.assertEqual(run - listed, set(), "every script it runs, in its paths")

    def test_a_deploy_waits_for_its_own_upload(self):
        """deploy-pages looks for the site's upload once. Half a second after it's sent GitHub may not list it yet, and in
        a re-run it found the first run's too, by the same name: both stopped a deploy on 24 December 2026. So each
        attempt's upload has its own name, and is waited for until it's listed."""
        import yaml
        flow = yaml.safe_load((REPO / ".github" / "workflows" / "build-listing.yml").read_text("utf-8"))
        steps = flow["jobs"]["build-listing"]["steps"][-3:]
        upload, wait, deploy = steps
        self.assertIn("actions/upload-pages-artifact@", upload["uses"])
        self.assertIn("actions/deploy-pages@", deploy["uses"])
        name = "github-pages-${{ github.run_attempt }}"
        self.assertEqual((upload["with"]["name"], wait["env"]["ARTIFACT"], deploy["with"]["artifact_name"]), (name,) * 3)

    @unittest.skipIf(os.name == "nt", "the step runs in bash, on Linux")
    def test_the_wait_for_the_upload(self):
        """It looks again after an error or an empty list, gives GitHub 5 seconds more once the upload is listed, and
        stops the deploy, saying why, when it isn't in 2 minutes."""
        import yaml
        flow = yaml.safe_load((REPO / ".github" / "workflows" / "build-listing.yml").read_text("utf-8"))
        wait = flow["jobs"]["build-listing"]["steps"][-2]
        folder = Path(tempfile.mkdtemp())
        # gh stands in for GitHub: an error, then none listed, then the upload; sleep only notes how long
        (folder / "gh").write_text(f"""#!/bin/bash
echo "$2" >> {folder}/asked
case $(wc -l < {folder}/asked) in 1) echo oops >&2; exit 1 ;; 2) echo 0 ;; *) echo "${{LISTED:-1}}" ;; esac
""", "utf-8")
        (folder / "sleep").write_text(f"#!/bin/bash\necho $1 >> {folder}/slept\n", "utf-8")
        for tool in ("gh", "sleep"):
            (folder / tool).chmod(0o755)

        def run(listed):
            """The step as GitHub's runner runs it, with this many uploads listed from the third look on."""
            for note in ("asked", "slept"):
                (folder / note).unlink(missing_ok=True)
            env = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "LISTED": listed, "ARTIFACT": "github-pages-2",
                   "GITHUB_REPOSITORY": "a/b", "GITHUB_RUN_ID": "7"}
            done = subprocess.run(["bash", "-e", "-c", wait["run"]], env=env, capture_output=True, text=True, timeout=60)
            return done, (folder / "asked").read_text("utf-8").splitlines(), sum(map(int, (folder / "slept").read_text("utf-8").split()))
        done, asked, waited = run("1")
        self.assertEqual((done.returncode, len(asked), waited), (0, 3, 15), done.stderr)
        self.assertEqual(asked[0], "repos/a/b/actions/runs/7/artifacts?name=github-pages-2")
        done, asked, waited = run("0")
        self.assertEqual((done.returncode, len(asked), waited), (1, 24, 120))
        self.assertIn("::error::GitHub still doesn't list the website's upload", done.stdout)


class TheOtherPages(IsolatedTestCase):

    def test_every_tester_is_thanked(self):
        page = (SITE / "testers.html").read_text("utf-8")
        names = re.findall(r'<li class="tester (\w+)">([^<]+)</li>', page)
        self.assertEqual(len(names), 13)
        self.assertIn(("booth", "puzzlella"), names)
        self.assertIn("cheapthrill", [n for _, n in names])
        self.assertIn(("gumroad", "petra.synth"), names)
        self.assertIn(("jinxxy", "xkittygoddessx"), names)
        self.assertTrue({c for c, _ in names} <= {"booth", "gumroad", "jinxxy", "payhip", "itch"})

    def test_the_testers_link_says_its_a_thank_you(self):
        """The testers page thanks the people who tested Hoard, so its link says so: "Testers" on its own read like a
        page to sign up on."""
        page = (SITE / "testers.html").read_text("utf-8")
        self.assertIn("<h1>Thank you, testers</h1>", page)
        self.assertIn(("testers.html", "Thanks to testers"), site_chrome.TABS)
        self.assertIn(("testers.html", "Thanks to testers"), site_chrome.FOOT_LINKS)
        self.assertNotIn(">Testers</a>", (SITE / "index.html").read_text("utf-8"))

    def test_every_page_has_the_same_header_and_the_glow(self):
        site = built_site()
        for name in PAGES:
            page = (site / name).read_text("utf-8")
            self.assertIn('<div class="glow" aria-hidden="true">', page, name)
            self.assertIn('href="changelog.html"', page, name)
            self.assertIn('href="testers.html"', page, name)
            self.assertIn('href="how-it-works.html"', page, name)
            self.assertIn('href="trust.html"', page, name)
            self.assertIn('href="ai.html"', page, f"{name}: the AI disclosure, from every page")
            self.assertIn('name="viewport" content="width=device-width, initial-scale=1"', page, name)

    def test_it_looks_like_the_app(self):
        """Every page has the app's bar (its logo, the pages as tabs, GitHub and a gold Download) and its footer, the
        same everywhere (scripts/site_chrome.py) but for which tab is the page you're on and the page in the other
        language; the docs', one folder down, with their links going up one. In another language, the same bar and
        footer in it."""
        site = built_site()
        self.assertEqual(site_chrome.main([]), 0, "site/*.html carry scripts/site_chrome.py's bar and footer")
        for name in every_page(site):
            page = (site / name).read_text("utf-8")
            bar = re.search(r'<header class="bar">.*?</header>', page, re.S).group(0)
            foot = re.search(r'<footer class="foot">.*?</footer>', page, re.S).group(0)
            there = [lang for lang, info in site_translations.LANGS.items() if info["folder"].rstrip("/") in name.split("/")[:-1]]
            if there:
                said = json.loads((SITE / "i18n" / f"{there[0]}.json").read_text("utf-8"))
                self.assertIn(f">{said['Download']}</a>", bar, name)
                self.assertIn(next(v for k, v in said.items() if k.startswith("Free and open source under")).split("<0>")[0], foot, name)
                for part in (bar, foot):   # (the way to the same page in each other language)
                    self.assertEqual(re.findall(r'<a class="lang-link"[^>]* lang="([^"]+)" hreflang="\1"[^>]*>', part),
                                     [code for code in ("en", *site_translations.LANGS) if code != there[0]], name)
            elif name.startswith("docs/"):
                up = "../" * name.count("/")
                compare = name.rsplit("/", 1)[-1] == "Hoard-and-Other-Tools.html"   # (issue #293: a tab of its own)
                tab = site_chrome.COMPARE if compare else "docs/"
                # (Home, and the pages that are only in English: the docs' first page there)
                file = "" if re.search(r"/(index|Development|[Rr]eleasing[\w-]*)\.html$", name) else name.rsplit("/", 1)[-1]
                langs = {"en": name.removesuffix("index.html"), **{code: f"docs/{info['folder']}{file}" for code, info in site_translations.LANGS.items()}}
                self.assertEqual(bar, site_chrome.header(tab, up=up, langs=langs), name)
                self.assertEqual(foot, site_chrome.footer(up=up, langs=langs), name)
                self.assertIn(f'<a href="{up}{tab}" aria-current="page">{"Compare" if compare else "Docs"}</a>', bar)
            else:
                langs = site_translations.places(name if name in site_translations.pages() and name != "index.html" else "")
                self.assertEqual(bar, site_chrome.header(site_chrome.CURRENT.get(name), langs=langs), name)
                self.assertIn(foot, (site_chrome.footer(langs=langs), site_chrome.footer(
                    ' This page is built from <a href="https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/CHANGELOG.md">CHANGELOG.md</a>.',
                    langs=langs)), name)
            self.assertIn('class="boxes heap"', bar, f"{name}: the app's logo, the Heap")
            self.assertIn('class="hb"', bar, f"{name}: whose boxes move")
        css = (SITE / "styles.css").read_text("utf-8")
        self.assertIn(".seg button[aria-checked=\"true\"]", css, "the store tabs are the app's folder tabs")
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)

    def test_the_docs_are_the_wikis_pages(self):
        """Every wiki page is a docs page, and so is each part docs_map.py cuts a long one into, with the sidebar, a link on
        each heading, and search; raw HTML (Home's logo) stays out, and nothing in a page becomes markup of its own."""
        site = built_site()
        wiki = {p.stem for p in (REPO / "wiki").glob("*.md") if not p.name.startswith("_")}
        built = {p.stem for p in (site / "docs").glob("*.html")}
        parts = {stem for groups in docs_map.AREAS.values() for _, those in groups for stem, _ in those}
        self.assertEqual(built, (wiki - {"Home"}) | {"index"} | parts)
        settings = (site / "docs" / "Settings.html").read_text("utf-8")
        self.assertIn('<a href="Settings.html" aria-current="page">Settings</a>', settings, "the sidebar marks the page")
        config = (site / "docs" / "settings-config-json.html").read_text("utf-8")
        self.assertIn("<h1>Settings only in config.json</h1>", config, "a part's heading is its page's title")
        self.assertIn('<div class="table"><table>', config)
        look = (site / "docs" / "settings-look.html").read_text("utf-8")
        self.assertRegex(look, r'<h2 id="themes">Themes<a class="anchor"', "and what's under it moves up")
        cli = (site / "docs" / "Command-Line.html").read_text("utf-8")
        self.assertIn("<pre><code>hoard-cli sync --dry-run</code></pre>", cli)
        self.assertIn('<td data-label="Command"><code>login &lt;store&gt;</code></td>', cli,
                      "code in a table, escaped, under its column's name (a card per row on a phone)")
        home = (site / "docs" / "index.html").read_text("utf-8")
        self.assertNotIn("<picture>", home, "the wiki's raw HTML isn't the site's")
        self.assertIn('href="Installing-Hoard.html"', home, "wiki links go to the docs page")
        self.assertIn("<title>Hoard docs</title>", home, "the docs' home is named once")
        self.assertIn("<title>Settings · Hoard docs</title>", settings)
        index = json.loads((site / "docs" / "search.json").read_text("utf-8"))
        self.assertTrue(any(s["page"] == "store-payhip.html" and s["title"] == "Stores" for s in index))
        self.assertTrue(any(s["page"] == "settings-look.html" and s["anchor"] == "themes" and s["title"] == "Settings › Look and feel" for s in index))
        self.assertIn('<b lang="en">English</b> · <a href="ja/Settings.html" lang="ja" hreflang="ja">日本語</a>', settings)

    def test_the_docs_in_other_languages(self):
        """The wiki's translations are docs/ja/, docs/ko/ and docs/pt-br/, each page at its English page's address there, in its
        own language: its words, its sidebar (an English page it has no translation of linked from the English
        docs), its search, and the same page in each language a click away."""
        site = built_site()
        english = {p.stem for p in (site / "docs").glob("*.html")}
        for lang, folder, home, settings_title, title in (
                ("ja", "ja", "ホーム", "設定", "Hoardドキュメント"), ("ko", "ko", "홈", "설정", "Hoard 문서"),
                ("pt-BR", "pt-br", "Início", "Configurações", "Documentação do Hoard")):
            built = {p.stem for p in (site / "docs" / folder).glob("*.html")}
            self.assertEqual(built, {p for p in english if not re.match("Development|[Rr]eleasing", p)}, lang)
            page = (site / "docs" / folder / "Settings.html").read_text("utf-8")
            self.assertIn(f'<html lang="{lang}" data-folder="{folder}/">', page)
            self.assertIn(f"<title>{settings_title} · {title}</title>", page)
            self.assertIn(f'<a href="Settings.html" aria-current="page">{settings_title}</a>', page)
            self.assertIn('<a href="../Development.html"><b>Development</b>', (site / "docs" / folder / "index.html").read_text("utf-8"),
                          "the English page, where there's no translation")
            self.assertIn('<p class="docs-langs"><a href="../Settings.html" lang="en" hreflang="en">English</a> · ', page)
            self.assertIn(f'<b lang="{lang}">', page)
            self.assertIn(f'<link rel="alternate" hreflang="{lang}" href="https://hoard.furryup.link/docs/{folder}/Settings.html">', page)
            self.assertIn('data-none="', page)
            self.assertNotIn("Translated from", page, "the wiki's first lines are the wiki's")
            self.assertIn(f"<title>{title}</title>", (site / "docs" / folder / "index.html").read_text("utf-8"))
            self.assertIn(f"{home}", (site / "docs" / folder / "index.html").read_text("utf-8"))
            index = json.loads((site / "docs" / folder / "search.json").read_text("utf-8"))
            self.assertTrue(any(s["page"] == "store-payhip.html" for s in index))

    def test_the_docs_are_short_pages_with_a_way_between_them(self):
        """The wiki's long pages are areas on the website: the first page has a card for each part, in the sidebar too, and
        each part has the way back to it and the pages before and after. None is the endless scroll the guide for Blender
        was (17,000 words on one page), in any language."""
        site = built_site()
        for lang in ("", "ja/", "ko/", "pt-br/"):
            at = site / "docs" / lang
            for page, groups in docs_map.AREAS.items():
                if not (at / f"{page}.html").is_file():
                    continue   # (Releasing, in English only)
                first = docs_map.FIRST_PAGE.get(page, page)
                text = (at / f"{first}.html").read_text("utf-8")
                cards = "".join(re.findall(r'<ul class="doc-cards">(.*?)</ul>', text, re.S))
                made = re.findall(r'<a href="([\w.-]+)"', cards)
                self.assertEqual(made, [f"{stem}.html" for _, those in groups for stem, _ in those], f"{lang}{first}: a card each, in order")
                for stem in (stem for _, those in groups for stem, _ in those):
                    part = (at / f"{stem}.html").read_text("utf-8")
                    self.assertIn(f'<a href="{stem}.html" aria-current="page">', part, "marked in the sidebar")
                    self.assertRegex(part, rf'<p class="doc-crumbs"><a href="\./">[^<]+</a> <span aria-hidden="true">›</span> <a href="{first}\.html">')
                    self.assertIn('<a class="prev" rel="prev" ', part, stem)
        for page in (site / "docs").glob("*.html"):
            body = re.search(r'<main id="main" class="doc">(.*?)</main>', page.read_text("utf-8"), re.S).group(1)
            words = len(docs.plain(re.sub(r'<ul class="doc-cards">.*?</ul>', "", body, flags=re.S)).split())
            self.assertLess(words, 1300, f"{page.name}: cut it in docs_map.py")

    def test_an_old_link_into_the_docs_goes_on_to_the_new_page(self):
        """A heading that has a page of its own now, or is on one, was on its area's first page: what linked to it there
        (by its English anchor, or its own in a translation) still leads to it, and every place it leads to is there."""
        site = built_site()
        settings = (site / "docs" / "Settings.html").read_text("utf-8")
        self.assertIn('<span id="notifications" data-to="settings-notifications.html"></span>', settings)
        self.assertIn('<span id="themes" data-to="settings-look.html#themes"></span>', settings)
        japanese = (site / "docs" / "ja" / "Settings.html").read_text("utf-8")
        self.assertIn('<span id="themes" data-to="settings-look.html#テーマ"></span>', japanese)
        self.assertIn('<span id="テーマ" data-to="settings-look.html#テーマ"></span>', japanese)
        for page in (site / "docs").rglob("*.html"):
            text = page.read_text("utf-8")
            ids = re.findall(r' id="([^"]+)"', text)
            self.assertEqual(len(ids), len(set(ids)), f"{page.relative_to(site)}: an anchor twice")
            for to in re.findall(r' data-to="([^"]+)"', text):
                file, _, anchor = html.unescape(to).partition("#")
                there = (page.parent / file).read_text("utf-8")
                self.assertTrue(not anchor or f' id="{html.escape(anchor)}"' in there, f"{page.name}: {to}")
        for old in ("whats-new-in-0200", "whats-new-in-080"):
            self.assertIn(f'<span id="{old}" data-to="Hoard-for-Blender-Updates.html"></span>', (site / "docs" / "Hoard-for-Blender-Guide.html").read_text("utf-8"))

    def test_the_map_of_the_docs_has_headings_that_are_there(self):
        """A part that names a heading the wiki's page hasn't got stops the build, and so does a translation that can't be
        cut in the same places."""
        with tempfile.TemporaryDirectory() as tmp:
            wiki = Path(tmp) / "wiki"
            (wiki / "ja").mkdir(parents=True)
            (wiki / "Home.md").write_text("[Settings](Settings#two)\n", "utf-8")
            (wiki / "Settings.md").write_text("Words.\n\n## One\n\nFirst.\n\n### Two\n\n```\n# not a heading\n```\n\n## Three\n\nThird.\n", "utf-8")
            areas = {"Settings": [(None, [("settings-one", ["one"])])]}
            docs.build(Path(tmp) / "out", wiki, areas)
            one = (Path(tmp) / "out" / "settings-one.html").read_text("utf-8")
            self.assertIn("<h1>One</h1>", one)
            self.assertRegex(one, r'<h2 id="two">Two<a')
            self.assertNotIn("Third.", one)
            self.assertIn("# not a heading", one)
            first = (Path(tmp) / "out" / "Settings.html").read_text("utf-8")
            self.assertIn("Third.", first)
            self.assertNotIn("# not a heading", first)
            self.assertIn('<a href="settings-one.html#two">Settings</a>', (Path(tmp) / "out" / "index.html").read_text("utf-8"), "a link goes to where it is now")
            with self.assertRaises(docs.BrokenLink):
                docs.build(Path(tmp) / "out", wiki, {"Settings": [(None, [("settings-four", ["four"])])]})
            (wiki / "ja" / "設定.md").write_text(f"<!-- Translated from Settings (English {'0' * 12}). -->\n<p></p>\n\n## 一\n", "utf-8")
            with self.assertRaises(docs.BrokenLink):
                docs.build(Path(tmp) / "out", wiki, areas)

    def test_the_docs_sidebar_is_for_people_using_hoard(self):
        """The pages for working on Hoard itself (Development, Releasing) aren't in the sidebar of every page someone
        using Hoard reads: Home links them, and on their own pages the sidebar shows them."""
        site = built_site()
        for lang in ("", "ja/", "ko/", "pt-br/"):
            stores = (site / "docs" / f"{lang}Stores.html").read_text("utf-8")
            side = re.search(r'<nav id="docNav"[^>]*>(.*?)</nav>', stores, re.S).group(1)
            self.assertNotIn("Development.html", side, lang)
            self.assertNotIn("Releasing.html", side, lang)
            self.assertIn("Development.html", (site / "docs" / f"{lang}index.html").read_text("utf-8"), f"{lang}: Home links it")
        development = (site / "docs" / "Development.html").read_text("utf-8")
        self.assertIn("<h2>Working on Hoard</h2>", development)
        self.assertIn('<a href="Development.html" aria-current="page">Development</a>', development)

    def test_each_docs_page_describes_itself_in_whole_sentences(self):
        """A page's description (in search results and link previews) is its opening sentences, never one cut part
        way through ("...up to date when creators")."""
        site = built_site()
        home = (site / "docs" / "index.html").read_text("utf-8")
        self.assertIn('<meta name="description" content="Point Hoard at the folders you already keep, and it shows what&#x27;s in them as '
                      'one library with pictures, search and tags, beside the Unity projects you use them in. Your files stay where they are.">', home)
        for page in sorted((site / "docs").rglob("*.html")):
            said = re.search(r'<meta name="description" content="([^"]*)">', page.read_text("utf-8")).group(1)
            self.assertLessEqual(len(html.unescape(said)), 200, page.name)
            self.assertRegex(said, r"[.!?。！？…:)]$", f"{page.relative_to(site)}: {said}")
        self.assertEqual(docs.describe("One. Two."), "One. Two.")
        self.assertEqual(docs.describe("A first sentence. " + "word " * 60), "A first sentence.")
        self.assertEqual(docs.describe("word " * 60, limit=20), "word word word word…")
        self.assertEqual(docs.describe("Its releases on GitHub , or here."), "Its releases on GitHub, or here.")

    def test_the_comparison_has_one_name(self):
        """The page comparing Hoard with the Creator Companion, ALCOM and KonoAsset goes by one name: its title, the
        footer's link and the sidebar say the same, and the bar's tab, Compare, is short for it."""
        site = built_site()
        page = (site / "docs" / "Hoard-and-Other-Tools.html").read_text("utf-8")
        title = re.search(r"<h1>([^<]+)</h1>", page).group(1)
        self.assertEqual(title, "Hoard compared with other tools")
        self.assertIn((site_chrome.COMPARE, title), site_chrome.FOOT_LINKS)
        self.assertIn((site_chrome.COMPARE, "Compare"), site_chrome.TABS)
        for name in every_page(site):
            text = (site / name).read_text("utf-8")
            self.assertNotIn(">Hoard and other tools<", text, name)

    def test_a_broken_link_stops_the_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            wiki = Path(tmp) / "wiki"
            wiki.mkdir()
            (wiki / "Home.md").write_text("See [Settings](Settings#nowhere).\n\n<script>alert(1)</script>\n\n"
                                          "A **<b>bold</b>** [link](javascript:alert(1)).\n", "utf-8")
            (wiki / "Settings.md").write_text("## Somewhere\n", "utf-8")
            with self.assertRaises(docs.BrokenLink):
                docs.build(Path(tmp) / "out", wiki)
            (wiki / "Home.md").write_text("See [Settings](Settings#somewhere).\n\n<script>alert(1)</script>\n\n"
                                          "A **<b>bold</b>** [link](javascript:alert(1)).\n", "utf-8")
            with self.assertRaises(docs.BrokenLink, msg="only pages, headings and https addresses"):
                docs.build(Path(tmp) / "out", wiki)
            (wiki / "Home.md").write_text("See [Settings](Settings#somewhere).\n\n<script>alert(1)</script>\n\n"
                                          "A **<b>bold</b>**.\n", "utf-8")
            docs.build(Path(tmp) / "out", wiki)
            page = (Path(tmp) / "out" / "index.html").read_text("utf-8")
            self.assertIn('<a href="Settings.html#somewhere">Settings</a>', page)
            self.assertNotIn("<script>alert", page)
            self.assertIn("<strong>&lt;b&gt;bold&lt;/b&gt;</strong>", page)

    def test_the_store_tabs_say_what_hoard_does_on_each(self):
        html = (SITE / "index.html").read_text("utf-8")
        tabs = re.findall(r'role="radio" aria-checked="(true|false)" data-store="(\w*)"', html)
        self.assertEqual([s for _, s in tabs], ["", "booth", "gumroad", "payhip", "itch"], "the four stores Hoard reads")
        self.assertIn('data-store="">Everything</button>', html, "and Everything, with no count that isn't the library's")
        self.assertEqual([c for c, _ in tabs].count("true"), 1, "Everything, to start with")
        notes = re.findall(r'<p data-for="(\w*)">', html)
        self.assertEqual(sorted(notes), sorted(s for _, s in tabs), "each store has its line, shown when it's chosen")
        self.assertIn(".js .store-notes p:not(.here) { display: none; }", (SITE / "styles.css").read_text("utf-8"),
                      "without the script, every store's line shows")

    def test_how_it_works_covers_every_store_and_step(self):
        page = (SITE / "how-it-works.html").read_text("utf-8")
        for store in ("booth", "gumroad", "payhip", "itch"):   # (not Jinxxy, which Hoard no longer reaches: 5.2.1)
            self.assertIn(f'class="store {store}"', page)
        self.assertNotIn('class="store jinxxy"', page)
        steps = re.findall(r"<li>\s*<h3>([^<]+)</h3>", page)
        self.assertEqual(len(steps), 8, steps)
        self.assertLess(steps.index("You show it your folders"), steps.index("You can sign in to a store, on its own page"), "your own files first")
        self.assertIn("It looks after your projects", steps)
        self.assertIn('aria-current="page"', page)

    def test_trust_and_the_ai_disclosure_link_their_sources(self):
        """Each point on How you can trust Hoard, and on the AI disclosure, says where to check it."""
        for name, points in (("trust.html", 8), ("ai.html", 7)):
            page = (SITE / name).read_text("utf-8")
            cards = re.findall(r"<li>\s*<h3>.*?</li>", page, re.S)
            self.assertEqual(len(cards), points, name)
            for c in cards:
                self.assertIn('class="sources"><a href="', c, f"{name}: every point links where to check it")
        trust = (SITE / "trust.html").read_text("utf-8")
        for doc in ("SECURITY.md", "PRIVACY.md", "release.yml", "check.yml", "LICENSE", "ai.html"):
            self.assertIn(doc, trust)

    def test_the_page_for_stores_links_its_code(self):
        """Hoard and your store (stores.html): each code link is pinned to one commit, so its lines don't move, and
        every one is also in the table of code references; it asks for a customer API and has the AI disclosure."""
        page = (SITE / "stores.html").read_text("utf-8")
        code = r'https://github\.com/Soloflighter1010/Hoard-Asset-Manager/blob/([0-9a-f]+)/[^"#]+#L\d+(?:-L\d+)?'
        links = re.findall(f'href="({code})"', page)
        self.assertGreater(len(links), 30)
        self.assertEqual({len(sha) for _, sha in links}, {40}, "pinned to a full commit ID, not a branch")
        self.assertEqual(len({sha for _, sha in links}), 1, "all to the same commit")
        table = re.search(r'<section id="code">.*?</section>', page, re.S).group(0)
        in_table = {url for url, _ in re.findall(f'href="({code})"', table)}
        self.assertEqual({url for url, _ in links}, in_table, "every code link is in the table")
        for part in ('id="api"', 'id="ai"', 'href="#code"', "AI-DISCLOSURE.md"):
            self.assertIn(part, page)

    def test_a_missing_page_finds_its_way_home(self):
        """GitHub Pages shows 404.html for any address the site doesn't have, at that address (docs/gone, say): its
        links and styles come from the site's root, and search engines leave it out."""
        page = (SITE / "404.html").read_text("utf-8")
        self.assertIn('<base href="/">', page)
        self.assertIn('<meta name="robots" content="noindex">', page)
        self.assertIn('<a class="button primary" href="./">', page, "the way home")

    def test_the_save_for_hoard_page_carries_hoards_own_bookmark(self):
        """A link can't be dragged out of Hoard's window into another browser, so the Payhip bookmark has a page on the
        website to drag it from (Hoard links to it): the same bookmark as Hoard copies, never a copy of its own."""
        sys.path.insert(0, str(REPO / "scripts"))
        import save_for_hoard
        self.assertEqual(save_for_hoard.main([]), 0, "run python3 scripts/save_for_hoard.py --write")
        page = (SITE / "save-for-hoard.html").read_text("utf-8")
        href = re.search(r'<a class="bookmarklet" id="saver" href="([^"]+)"', page).group(1)
        self.assertTrue(href.startswith("javascript:void (async"), href[:40])
        self.assertIn("b-account", unquote(href), "the Payhip saver itself")
        app = (REPO / "hoard" / "web" / "library.html").read_text("utf-8")
        self.assertIn('href="https://hoard.furryup.link/save-for-hoard.html" target="_blank"', app, "Hoard opens it in the browser")
        self.assertNotIn('draggable="true"', app.split('id="payhipSaver"', 1)[1][:200], "nothing to drag in Hoard's window")

    def test_writing_the_bookmark_pages_is_all_or_nothing(self):
        """A page that has lost its bookmark link stops --write before any page is written, so none is left half done."""
        sys.path.insert(0, str(REPO / "scripts"))
        import save_for_hoard
        d = Path(tempfile.mkdtemp(prefix="hoard-bookmarks-"))
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        first, second = (name for name, *_ in save_for_hoard.BOOKMARKS)
        stale = (SITE / first).read_text("utf-8").replace('id="saver" href="javascript:', 'id="saver" href="javascript:stale')
        (d / first).write_text(stale, "utf-8")
        (d / second).write_text((SITE / second).read_text("utf-8").replace('id="sender"', 'id="gone"'), "utf-8")
        with mock.patch.object(save_for_hoard, "SITE", d), mock.patch("builtins.print"):
            self.assertEqual(save_for_hoard.main(["--write"]), 1)
        self.assertEqual((d / first).read_text("utf-8"), stale, "written though another page had no link")

    def test_the_send_to_hoard_page_carries_hoards_own_bookmark(self):
        """Send to Hoard (issue #413), the same way: its page carries the very bookmark Hoard copies, and Hoard links to it."""
        sys.path.insert(0, str(REPO / "scripts"))
        import save_for_hoard
        self.assertEqual(save_for_hoard.main([]), 0, "run python3 scripts/save_for_hoard.py --write")
        page = (SITE / "send-to-hoard.html").read_text("utf-8")
        href = re.search(r'<a class="bookmarklet" id="sender" href="([^"]+)"', page).group(1)
        self.assertTrue(unquote(href).startswith("javascript:void (() =>"), href[:40])
        self.assertIn("hoard://add?link=", unquote(href), "Send to Hoard itself")
        # (the link is in a Svelte part now, Sets and Wishlists' head: issue #444)
        app = "".join(f.read_text("utf-8") for f in [REPO / "hoard" / "web" / "shared.js", *sorted((REPO / "ui").glob("*.svelte"))])
        self.assertIn('href="https://hoard.furryup.link/send-to-hoard.html" target="_blank"', app, "Hoard opens it in the browser")

    def test_the_changelog_has_every_release_newest_first(self):
        md = (REPO / "CHANGELOG.md").read_text("utf-8")
        versions = [v for v in re.findall(r"^## (.+)$", md, re.M) if "-beta." not in v and v != "Unreleased"]
        page = changelog.page(md, {})
        self.assertEqual(re.findall(r'<h2><a href="#[^"]+">([^<]+)</a></h2>', page), versions)
        self.assertEqual(page.count('class="latest-badge"'), 1)
        self.assertLess(page.index("latest-badge"), page.index(f">{versions[1]}<"), "the newest is the one marked")
        self.assertNotIn("<time", page, "no dates without GitHub's list")

    def test_dates_come_from_the_releases(self):
        md = "## 2.11.1\n\n- One.\n\n## 2.11.0\n\n- Two.\n"
        page = changelog.page(md, {"v2.11.1": "2026-10-01T09:15:00Z"})
        self.assertIn('<time datetime="2026-10-01">October 1, 2026</time>', page)
        self.assertEqual(page.count("<time"), 1, "a release GitHub doesn't list has no date")

    def test_nothing_in_the_changelog_becomes_markup(self):
        md = ("## 9.9.9\n\nA <script>alert(1)</script> & **bold** `<b>code</b>` [link](https://example.com) "
              "[bad](javascript:alert(1))\n")
        page = changelog.page(md, {})
        self.assertNotIn("<script>alert", page)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt; &amp; <strong>bold</strong>", page)
        self.assertIn("<code>&lt;b&gt;code&lt;/b&gt;</code>", page)
        self.assertIn('<a href="https://example.com">link</a>', page)
        self.assertNotIn('href="javascript:', page)

    def test_bold_around_code_and_bare_addresses(self):
        """As GitHub shows them: bold that contains code (2.9.2's install folder showed its asterisks), and a bare
        https address as a link, without the full stop after it."""
        line = changelog.inline("**Installs into `%LOCALAPPDATA%\\Programs\\Hoard` (#21),** see https://example.com/a.")
        self.assertEqual(line, "<strong>Installs into <code>%LOCALAPPDATA%\\Programs\\Hoard</code> (#21),</strong> see "
                               '<a href="https://example.com/a">https://example.com/a</a>.')
        self.assertEqual(changelog.inline("[the wiki](https://example.com/w)"), '<a href="https://example.com/w">the wiki</a>')
        self.assertEqual(changelog.inline("`**not bold**` and `<b>`"), "<code>**not bold**</code> and <code>&lt;b&gt;</code>")
        self.assertEqual(changelog.inline("a ` stray"), "a ` stray")
        # an address in a link's text stays text: a link inside a link isn't HTML
        self.assertEqual(changelog.inline("[see https://example.com/d](https://github.com/x)"),
                         '<a href="https://github.com/x">see https://example.com/d</a>')
        # the website, What's new and the updater agree on what's a beta
        from hoard import updater, versions
        for v in ("3.1.0-beta.2", "3.1.0", "3.1.0-beta.rc", "3.1.0-beta.1 (hotfix)"):
            self.assertEqual(changelog.is_beta(v), updater.is_beta(v), v)
            self.assertIs(changelog.is_beta, versions.is_beta)
        whole = changelog.page((REPO / "CHANGELOG.md").read_text("utf-8"), {})
        self.assertNotIn("**", re.sub(r"<code>.*?</code>", "", whole, flags=re.S), "every bold in the changelog closes")

    def test_lists_nest_and_carry_on_over_lines(self):
        md = "## 1.0.0\n\n- First\n  carried on.\n  - Inside\n- Second\n\nAfter.\n\n### Fixed\n\n- Third\n"
        body = changelog.blocks(md.split("\n")[2:])
        flat = re.sub(r"\s+", " ", body)
        self.assertIn("<ul> <li> First carried on. <ul> <li> Inside </li></ul> </li> <li> Second </li></ul>", flat)
        self.assertIn("<p>After.</p> <h4>Fixed</h4> <ul> <li> Third </li></ul>", flat)
        built = (built_site() / "changelog.html").read_text("utf-8")
        self.assertEqual(built.count("<ul>"), built.count("</ul>"))
        self.assertEqual(len(re.findall(r"<li[ >]", built)), built.count("</li>"))


class TheThreeZeroChangelog(IsolatedTestCase):
    """3.0.0's changelog (the betas folded into one) uses only what the What's new page can show."""

    def test_3_0_0_reads_on_the_whats_new_page(self):
        text = (REPO / "CHANGELOG.md").read_text("utf-8")
        body = text.split("## 3.0.0\n", 1)[1].split("\n## ", 1)[0]
        page = changelog.page("## 3.0.0\n" + body, {})
        plain = re.sub(r"<code>.*?</code>", "", page, flags=re.S)
        self.assertNotIn("**", plain, "every bold closes")
        self.assertNotIn("`", plain, "every code span closes")
        self.assertEqual(page.count("<ul>"), page.count("</ul>"))
        self.assertEqual(len(re.findall(r"<li[ >]", page)), page.count("</li>"))
        self.assertNotRegex(body, r"^\s*(\d+\.|\||>|```)", "no numbered lists, tables, quotes or code blocks")
        for heading in ("Hoard on every computer", "Signing in, your way", "Downloads you can leave running",
                        "Upgrading from 2.8"):
            self.assertIn(f"<h4>{heading}</h4>", page)
        self.assertNotIn("## 3.0.0-beta", text, "the betas are folded into 3.0.0")


class TheDeploy(IsolatedTestCase):

    def setUp(self):
        self.text = WORKFLOW.read_text("utf-8")

    def test_it_deploys_when_the_site_changes(self):
        self.assertRegex(self.text, r'push:\n\s+branches: \[main\]\n\s+paths: \[[^\]]*"site/\*\*"')
        paths = re.search(r"paths: \[([^\]]*)\]", self.text).group(1)
        self.assertIn('"CHANGELOG.md"', paths, "and when the changelog does, for its What's new page")
        self.assertIn('"scripts/build_site_changelog.py"', paths)
        for docs_source in ('"wiki/**"', '"scripts/build_site_docs.py"', '"scripts/docs_map.py"', '"scripts/site_chrome.py"'):
            self.assertIn(docs_source, paths, "and when the docs, or every page's bar, change")
        self.assertIn('python3 scripts/build_site_docs.py "${{ env.listPublishDirectory }}/docs"', self.text)
        for renderer in ('"hoard/changelog.py"', '"hoard/versions.py"'):   # the page is made by these too
            self.assertIn(renderer, paths)

    def test_the_listing_build_waits_out_a_release_being_made(self):
        """Hoard for Unity 0.3.0's listing builds failed twice ("Could not find valid zip file"): each ran while the
        release was still being made. The build is tried again, a few times, before it fails."""
        step = self.text.split("- name: Build the listing from every release", 1)[1].split("- name:", 1)[0]
        self.assertIn("for attempt in 1 2 3 4; do", step)
        self.assertIn("sleep 30", step)
        self.assertIn("exit 0", step, "it stops at the first success")
        self.assertRegex(step, r"echo \"::error::[^\n]*\"\n\s+exit 1", "and fails when every try fails")
        bash = shutil.which("bash")
        if not bash or os.name == "nt":
            self.skipTest("the step runs on Linux (needs bash)")
        script = step.split("run: |", 1)[1]
        script = "\n".join(line[10:] for line in script.splitlines() if line.strip())
        script = script.replace("${{ env.pathToCi }}", "./ci").replace("${{ env.listPublishDirectory }}", "Website") \
                       .replace("${{ github.repository_owner }}", "owner").replace("sleep 30", "sleep 0")
        for fails, ok in ((0, True), (2, True), (4, False)):
            work = Path(tempfile.mkdtemp())
            (work / "ci").mkdir()
            builder = work / "ci" / "build.cmd"   # fails its first `fails` runs, then works
            builder.write_text(f'#!/bin/bash\nn=$(cat count 2>/dev/null || echo 0); echo $((n+1)) > count\n[ "$n" -ge {fails} ]\n')
            builder.chmod(0o755)
            run = subprocess.run([bash, "-e", "-c", script], cwd=work, capture_output=True, text=True,
                                 env={**os.environ, "GITHUB_WORKSPACE": str(work), "PACKAGE_NAME": "p"})
            self.assertEqual(run.returncode == 0, ok, (fails, run.stdout, run.stderr))
            self.assertEqual(int((work / "count").read_text()), min(fails + 1, 4), "tries until it works, at most 4")

    def test_it_builds_the_whats_new_page(self):
        step = self.text.split("- name: Build the What's new page from the changelog", 1)[1].split("- uses:", 1)[0]
        self.assertIn("scripts/build_site_changelog.py", step)
        self.assertIn("--json tagName,publishedAt", step)
        self.assertIn('|| echo "[]"', step, "a failed lookup still builds the page, without dates")
        self.assertLess(self.text.index("Put Hoard's website in front"), self.text.index("Build the What's new page"))

    def test_the_listing_keeps_its_addresses(self):
        """The deploy step, run on a copy of the listing's files: the site takes the root, the listing's page moves
        to vcc/ with what it loads, and index.json, vpm/index.json and the banner stay where VCC finds them."""
        step = self.text.split("- name: Put Hoard's website in front, and the listing's page at vcc/", 1)[1]
        script = step.split("run: |", 1)[1].split("\n\n", 1)[0]
        script = "\n".join(line[10:] for line in script.splitlines() if line.strip())
        work = Path(tempfile.mkdtemp())
        pub = work / "Website"
        shutil.copytree(REPO / "Website", pub)
        (pub / "index.html").write_text("<p>rendered listing</p>")   # as the listing builder leaves it
        (pub / "index.json").write_text("{}")
        (pub / "vpm").mkdir()
        (pub / "vpm" / "index.json").write_text("{}")
        shutil.copytree(SITE, work / "site")
        bash = shutil.which("bash")
        if not bash or os.name == "nt":
            self.skipTest("the step runs on Linux (needs bash)")
        run = subprocess.run([bash, "-e", "-c", script], cwd=pub, env={**os.environ, "GITHUB_WORKSPACE": str(work)},
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual((pub / "index.html").read_text("utf-8"), (SITE / "index.html").read_text("utf-8"))
        self.assertEqual((pub / "vcc" / "index.html").read_text(), "<p>rendered listing</p>")
        for f in ("app.js", "styles.css", "favicon.ico", "banner.png", "vendor"):
            self.assertTrue((pub / "vcc" / f).exists(), f)
        for f in ("index.json", "vpm/index.json", "banner.png", "site.js", "img/library-dark.webp"):
            self.assertTrue((pub / f).exists(), f)



class TheListingPage(IsolatedTestCase):
    """The Unity listing's page (Website/, deployed at vcc/): it says what Hoard for Unity is, which version and which
    Unity it's for, that the Hoard app comes first and how to add it, from the package's own data."""

    PACKAGE = REPO / "Packages" / "soloflighter.hoard" / "package.json"

    def page(self) -> str:
        """The page as the deploy leaves it for the listing builder: filled in from the package's package.json."""
        work = Path(tempfile.mkdtemp())
        shutil.copytree(REPO / "Website", work / "Website")
        self.assertEqual(build_vcc_page.main([str(work / "Website"), str(self.PACKAGE)]), 0)
        return (work / "Website" / "index.html").read_text("utf-8")

    def test_it_says_what_a_newcomer_needs_from_the_packages_own_data(self):
        package = json.loads(self.PACKAGE.read_text("utf-8"))
        page = self.page()
        self.assertNotIn("@HOARD_", page, "every marker filled in")
        self.assertNotIn("<title>VCC Listing</title>", page)
        self.assertIn(f"<title>{package['displayName']} for Unity", page)
        started = page.split('id="gettingStarted"', 1)[1].split("</section>", 1)[0]
        self.assertIn("Version {{ package.Version }}", started, "the released version, as the listing builder has it")
        self.assertIn(f"for Unity {package['unity']}", started, "the Unity version, from package.json")
        self.assertIn('package.Name == "' + package["name"] + '"', started)
        self.assertIn("You need the Hoard app first", started)
        self.assertIn('href="../#download"', started, "with where to get it")
        self.assertIn("/releases/tag/unity-v{{ package.Version }}", started, "and, without VCC, the release to download")
        for step in ("<strong>Add to VCC</strong>", "<strong>Manage Project</strong>", "<strong>Hoard › Open Hoard</strong>"):
            self.assertIn(step, started)
        self.assertLess(page.index('id="gettingStarted"'), page.index('id="vccAddRepoButton"'), "above the button it names")
        row = page.split("{{~ for package in packages ~}}")[-1]
        self.assertIn("Version {{ package.Version }}", row, "each package's row says its version")
        self.assertNotIn("Lean More", page)

    def test_a_marker_it_doesnt_know_stops_the_deploy(self):
        with self.assertRaises(ValueError):
            build_vcc_page.fill("<p>@HOARD_UNTIY@</p>", {"name": "x", "unity": "2022.3"})

    def test_the_deploy_fills_it_in_before_the_listing_builder_renders_it(self):
        deploy = WORKFLOW.read_text("utf-8")
        fill = deploy.index('python3 scripts/build_vcc_page.py "${{ env.listPublishDirectory }}"')
        self.assertLess(fill, deploy.index("- name: Build the listing from every release"))
        paths = re.search(r"paths: \[([^\]]*)\]", deploy).group(1)
        self.assertIn('"scripts/build_vcc_page.py"', paths)
        self.assertIn('"Packages/soloflighter.hoard/package.json"', paths, "a new Unity version shows on the page")


def _browser() -> bool:
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:  # no Playwright browser here
        return False


@unittest.skipUnless(_browser(), "needs Playwright's Chromium (python -m playwright install chromium)")
class InABrowser(IsolatedTestCase):
    """The front page's store tabs, as the app's: choosing one raises it and says what Hoard does there; and the
    things to find, as in the app. Opened from disk, so nothing is fetched (the download buttons keep their links)."""

    def test_the_store_tabs_and_things_to_find(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.route("https://**", lambda route: route.abort())   # (GitHub's list of downloads: not from a test)
            page.goto((SITE / "index.html").as_uri())
            visible = lambda: page.eval_on_selector_all(".store-notes p", "ps => ps.filter(p => p.offsetParent).map(p => p.dataset.for)")  # noqa: E731
            page.wait_for_function("() => document.documentElement.classList.contains('js')")
            self.assertEqual(visible(), [""], "Everything, to start with")
            page.click('.seg [data-store="payhip"]')
            self.assertEqual(visible(), ["payhip"])
            self.assertEqual(page.get_attribute('.seg [data-store="payhip"]', "aria-checked"), "true")
            self.assertIn("payhip", page.eval_on_selector(".glow-in", "g => g.style.backgroundImage"), "the glow takes its colour")
            page.keyboard.press("ArrowRight")
            self.assertEqual(visible(), ["itch"], "arrow keys move along the tabs")
            page.click("h1")
            for key in ["ArrowUp", "ArrowUp", "ArrowDown", "ArrowDown", "ArrowLeft", "ArrowRight", "ArrowLeft", "ArrowRight", "b", "a"]:
                page.keyboard.press(key)
            page.locator(".confetti i").first.wait_for(state="attached")
            page.get_by_text("A fine hoard.").wait_for()
            page.evaluate("scrollTo(0, 0)")
            for _ in range(5):
                page.click(".brand")
            page.get_by_text("somebody's treasure").wait_for()
            browser.close()

    def test_each_download_button_gets_its_own_file(self):
        """Issue #464: each button, the Linux card's three among them, links straight to its file on the latest
        release (as GitHub names them), and the version it says is that release's. The Windows and Mac buttons
        looked for names releases stopped using (Hoard-Setup-, .pkg), so they opened the releases page instead."""
        from playwright.sync_api import sync_playwright
        names = ["Hoard-5.2.1-linux-amd64.deb", "Hoard-5.2.1-linux-x86_64.AppImage", "Hoard-5.2.1-linux-x86_64.flatpak",
                 "Hoard-5.2.1-macos-apple-silicon.app.tar.gz", "Hoard-5.2.1-macos-apple-silicon.dmg",
                 "Hoard-5.2.1-macos-intel.app.tar.gz", "Hoard-5.2.1-macos-intel.dmg", "Hoard-5.2.1-windows-setup.exe",
                 "Hoard-5.2.1.zip", "Hoard-update.json", "SHA256SUMS-flatpak.txt", "SHA256SUMS.txt"]
        dl = "https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases/download/v5.2.1/"
        latest = json.dumps({"tag_name": "v5.2.1", "assets": [{"name": n, "browser_download_url": dl + n} for n in names]})
        srv = serve(SITE)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.route("https://**", lambda route: route.abort())
            page.route("**/latest.json", lambda route: route.fulfill(body=latest, content_type="application/json"))
            page.goto(f"http://127.0.0.1:{srv.server_address[1]}/index.html")
            page.wait_for_function("() => document.getElementById('latest').textContent.startsWith('Hoard 5.2.1')")
            got = dict(page.eval_on_selector_all("a[data-file]", "as => as.map(a => [a.dataset.file, a.href])"))
            browser.close()
        self.assertEqual(got, {"-windows-setup.exe": dl + "Hoard-5.2.1-windows-setup.exe",
                               "-macos-apple-silicon.dmg": dl + "Hoard-5.2.1-macos-apple-silicon.dmg",
                               "-macos-intel.dmg": dl + "Hoard-5.2.1-macos-intel.dmg",
                               "-linux-x86_64.AppImage": dl + "Hoard-5.2.1-linux-x86_64.AppImage",
                               "-linux-amd64.deb": dl + "Hoard-5.2.1-linux-amd64.deb",
                               "-linux-x86_64.flatpak": dl + "Hoard-5.2.1-linux-x86_64.flatpak"})

    def test_the_front_pages_videos(self):
        """Which video, and in which language, plays in the front page's player (each pick a link to its video, so it
        works without the script); and a site deployed without the videos leaves the player out."""
        from playwright.sync_api import sync_playwright
        site = built_site()
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.route("https://**", lambda route: route.abort())
            page.goto((site / "index.html").as_uri())
            page.wait_for_function("() => document.documentElement.classList.contains('js')")
            player = lambda: page.eval_on_selector("#player", "v => [v.getAttribute('src'), v.getAttribute('poster')]")  # noqa: E731
            self.assertEqual(player(), ["videos/hoard-promo-short-en-landscape.mp4", "videos/hoard-promo-short-en-landscape.jpg"])
            page.click('#watch [data-lang="ja"]')
            page.click('#watch [data-video="promo-long"]')
            self.assertEqual(player(), ["videos/hoard-promo-long-ja-landscape.mp4", "videos/hoard-promo-long-ja-landscape.jpg"])
            self.assertEqual(page.get_attribute('#watch [data-lang="ja"]', "aria-current"), "true")
            self.assertIsNone(page.get_attribute('#watch [data-lang="en"]', "aria-current"))
            self.assertEqual(page.get_attribute('#watch [data-lang="ko"]', "href"), "videos/hoard-promo-long-ko-landscape.mp4")
            self.assertEqual(page.get_attribute('#watch [data-video="promo-short"]', "href"), "videos/hoard-promo-short-ja-landscape.mp4")
            self.assertFalse(page.eval_on_selector("#watch", "s => s.hidden"))
            page.goto((SITE / "index.html").as_uri())   # (site/ as it is in the repository: no videos)
            page.wait_for_function("() => document.getElementById('watch').hidden")
            browser.close()

    def test_hoard_for_blender_is_on_the_front_page(self):
        """Hoard for Blender had words and a button there, and no picture: it has one now, and a way to it from the top
        and the bar. Its address and VCC's each have a button that copies it."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            page.route("https://**", lambda route: route.abort())
            page.add_init_script("""window.copied = [];
                Object.defineProperty(navigator, "clipboard", { value: { writeText: async t => { window.copied.push(t); } } });""")
            page.goto((SITE / "index.html").as_uri())
            page.wait_for_function("() => document.documentElement.classList.contains('js')")
            self.assertEqual(page.locator('.bar a[href="./#blender"], .hero a[href="#blender"]').count(), 2)
            picture = page.locator("#blender figure img")
            picture.scroll_into_view_if_needed()
            page.wait_for_function("() => document.querySelector('#blender figure img').naturalWidth > 0")
            self.assertGreater(len(picture.get_attribute("alt")), 60)
            for field, where in (("listingUrl", "VCC"), ("blenderUrl", "Blender")):
                page.click(f'button[data-copies="{field}"]')
                page.wait_for_function("n => window.copied.at(-1) === document.getElementById(n).value", arg=field)
                self.assertIn(f"Paste it in {where} ", page.inner_text("body"))
            self.assertEqual(page.evaluate("window.copied"), ["https://hoard.furryup.link/index.json", "https://hoard.furryup.link/blender/index.json"])
            page.set_viewport_size({"width": 340, "height": 800})
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), 340, "nothing off a phone's side")
            browser.close()

    def test_the_bar_stays_on_one_line(self):
        """Its tabs had 12 px to spare, and letters are wider where each takes a whole number of pixels: the bar took two
        lines there. The tabs give way now."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            for hinting in ("none", "full"):
                browser = p.chromium.launch(args=[f"--font-render-hinting={hinting}"])
                page = browser.new_page(viewport={"width": 1280, "height": 860})
                page.route("https://**", lambda route: route.abort())
                page.goto((SITE / "index.html").as_uri())
                page.evaluate("document.fonts.ready.then(() => 0)")
                for wide in (1920, 1280, 1200):
                    page.set_viewport_size({"width": wide, "height": 860})
                    self.assertLess(page.locator(".bar").bounding_box()["height"], 80, f"{hinting}, {wide} wide")
                browser.close()

    def test_get_hoard_for_blender_gets_it(self):
        """The button opened a search of GitHub's releases, which found none. It's the newest .zip itself now, from this
        site, with what Blender reads when the button is dragged into it; without the listing, or with another site's
        address in it, the button opens the releases by name."""
        from playwright.sync_api import sync_playwright
        listing = {"version": "v1", "blocklist": [], "data": [{"id": "hoard_for_blender", "version": "0.2.0", "blender_version_min": "4.2.0"}]}
        by_name = re.escape("https://github.com/Soloflighter1010/Hoard-Asset-Manager/releases?q=%22Hoard+for+Blender%22&expanded=true")
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for address, there in (("./hoard-for-blender-0.2.0.zip", True), ("https://elsewhere.example/hoard-for-blender-0.2.0.zip", False),
                                   ("../hoard-for-blender-0.2.0.zip", False), (None, False)):
                listing["data"][0]["archive_url"] = address
                page = browser.new_page(viewport={"width": 1280, "height": 860})

                def serve(route):
                    """This site's own files, and its listing when there's one."""
                    name = route.request.url.split("hoard.furryup.link/", 1)[-1].split("?")[0] or "index.html"
                    if name == "blender/index.json" and listing["data"][0]["archive_url"]:
                        return route.fulfill(body=json.dumps(listing), content_type="application/json")
                    if name.endswith(".zip"):
                        return route.fulfill(status=204)   # (a download: the page stays)
                    return route.fulfill(path=str(SITE / name)) if (SITE / name).is_file() else route.fulfill(status=404)
                page.route("**/*", serve)
                page.goto("https://hoard.furryup.link/", wait_until="networkidle")   # (its listing asked for, and read)
                button = page.locator("#getBlender")
                if there:
                    self.assertEqual(button.get_attribute("href"), "https://hoard.furryup.link/blender/hoard-for-blender-0.2.0.zip"
                                     "?repository=https%3A%2F%2Fhoard.furryup.link%2Fblender%2Findex.json&blender_version_min=4.2.0")
                    button.click()
                    page.get_by_text("add the repository below instead", exact=False).last.wait_for()
                else:
                    self.assertRegex(button.get_attribute("href"), by_name)
                page.close()
            browser.close()

    def test_a_screenshot_opens_bigger(self):
        """A screenshot clicked (or chosen with the keyboard) opens full size over the page, with its caption and the
        others a key away; Escape closes it, and the keyboard goes back to where it was."""
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 860})
            page.route("https://**", lambda route: route.abort())
            page.goto((SITE / "index.html").as_uri())
            page.wait_for_function("() => document.documentElement.classList.contains('js')")
            shots = page.locator(".hero .shot img, .gallery figure img, .unity figure img")
            total = shots.count()
            shots.nth(1).click()
            page.wait_for_selector("dialog.lightbox[open]")
            self.assertRegex(page.get_attribute(".lightbox img", "src"), r"/img/[a-z-]+-(dark|light)\.webp$", "its full size, in the light or dark shown")
            self.assertEqual(page.inner_text(".lb-count"), f"2 of {total}")
            self.assertTrue(page.inner_text(".lightbox figcaption").strip(), "its caption")
            page.keyboard.press("ArrowRight")
            self.assertEqual(page.inner_text(".lb-count"), f"3 of {total}")
            page.keyboard.press("ArrowLeft")
            page.keyboard.press("ArrowLeft")
            page.keyboard.press("ArrowLeft")
            self.assertEqual(page.inner_text(".lb-count"), f"{total} of {total}", "round from the first to the last")
            page.keyboard.press("Escape")
            self.assertFalse(page.eval_on_selector("dialog.lightbox", "d => d.open"))
            self.assertEqual(page.evaluate("document.activeElement === document.querySelectorAll('.hero .shot img, .gallery figure img')[1]"), True)
            page.keyboard.press("Enter")
            page.wait_for_selector("dialog.lightbox[open]")
            browser.close()

# The theme builder's sums (site/theme-core.js) run in Node.js and answer as JSON: what Hoard's own themes and some
# made ones come to there, to hold against hoard/themes.py's.
CORE_RUN = r"""
globalThis.window = globalThis;
require(process.argv[1] + "/theme-presets.js");
const C = require(process.argv[1] + "/theme-core.js");
const bad = JSON.parse(require("fs").readFileSync(0, "utf8"));
const out = { files: {}, problems: {}, refused: [], made: [], links: [], ratios: [] };
for (const t of C.rules.themes) {
  const th = C.preset(t.id);
  out.problems[t.id] = C.problems(th);
  if (t.id !== "fall") out.files[t.id] = C.fileText(th);
}
for (const text of bad) { try { C.read(text); out.refused.push(false); } catch (e) { out.refused.push(e instanceof C.ThemeError); } }
for (let i = 0; i < 300; i++) {
  const t = C.generate({ accent: C.fromHsl(i * 37, 15 + (i * 13) % 85, 15 + (i * 7) % 75), tint: C.fromHsl(i * 53, (i * 11) % 70, 40), depth: (i * 17) % 101 });
  out.made.push(C.fileText(t));
  const f = C.flip(C.generate({ accent: C.fromHsl(i * 29, 80, 55) }), i % 2 ? "dark" : "light");
  out.made.push(C.fileText(f));
  const broken = C.preset("hoard"); broken.dark.dust = broken.dark.ledge; broken.light.booth = broken.light.gold;
  broken.dark.gold = C.fromHsl(i * 41, 70, 20);
  C.fix(broken);
  out.made.push(C.fileText(broken));
}
const lagoon = C.preset("frost"); lagoon.name = "Lagoon ✨ 夜"; lagoon.author = "Sam"; lagoon.shapes = "cut";
const back = C.fromLink(C.toLink(lagoon));
out.links.push([C.fileText(lagoon), C.fileText(back)]);
for (const [a, b] of [["#000000", "#FFFFFF"], ["#F0B429", "#211C18"], ["#8AD4FF", "#19222D"]]) out.ratios.push([C.contrast(a, b), C.distance(a, b)]);
console.log(JSON.stringify(out));
"""


class ThemeBuilder(IsolatedTestCase):
    """The theme builder (site/theme-builder.html): it makes theme files Hoard imports (hoard/themes.py), checks them
    as Hoard does, and runs in the page alone: nothing loaded from elsewhere, nothing sent anywhere, nothing from a
    file put in as markup."""

    def test_hoards_own_themes_and_rules_are_the_apps(self):
        """site/theme-presets.js is written from hoard/themes.py (scripts/build_theme_presets.py), so a theme changed
        there can't leave the builder behind."""
        self.assertEqual(build_theme_presets.main(["--check"]), 0)
        from hoard import themes
        data = json.loads((SITE / "theme-presets.js").read_text("utf-8").split("window.HOARD_THEMES = ", 1)[1].rstrip(";\n"))
        self.assertEqual([t["id"] for t in data["themes"]], [*themes.THEMES, "fall"])
        self.assertEqual(data["readable"], [[fg, list(g), n] for fg, g, n in themes.READABLE])

    def test_it_stays_in_the_page(self):
        page = (SITE / "theme-builder.html").read_text("utf-8")
        csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', page).group(1)
        for rule in ("default-src 'none'", "script-src 'self'", "form-action 'none'", "base-uri 'none'",
                     "connect-src https://hoard-share.furryup.link;"):   # (only Hoard's share server: a theme's short link)
            self.assertIn(rule, csp)
        self.assertEqual(re.findall(r'<script src="([^"]+)"', page),
                         ["site-theme.js", "theme-presets.js", "theme-core.js", "theme-link.js", "theme-builder.js"])
        link = (SITE / "theme-link.js").read_text("utf-8")   # (its one request, to the share server, with nothing of yours)
        self.assertEqual(re.findall(r"fetch\((`[^`]*`)", link), ["`${SHARE_SERVER}/v1/themes`", "`${SHARE_SERVER}/v1/themes/${m[1]}`"])
        self.assertEqual(link.count("fetch("), 2)
        self.assertIn('const SHARE_SERVER = "https://hoard-share.furryup.link";', link)
        self.assertIn('credentials: "omit"', link)
        # the builder itself is site-ui/ThemeBuilder.svelte and its parts, built into theme-builder.js: what's written
        # for it puts nothing in as markup, and nothing in what's built (Svelte's own code too) asks anything of the
        # network or runs text as code
        ui = REPO / "site-ui"
        for path in (SITE / "theme-core.js", SITE / "site-theme.js", ui / "theme-builder.js", ui / "ThemeBuilder.svelte",
                     ui / "ThemePreview.svelte"):
            js = path.read_text("utf-8")
            for never in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function",
                          "fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "importScripts", "{@html"):
                self.assertNotIn(never, js, f"{path.name}: {never}")
        built = (SITE / "theme-builder.js").read_text("utf-8")
        for never in ("eval(", "new Function", "fetch(", "XMLHttpRequest", "WebSocket", "sendBeacon", "importScripts",
                      "document.write"):
            self.assertNotIn(never, built, f"theme-builder.js: {never}")
        self.assertIn('href="theme-builder.html"', site_chrome.footer(), "linked from every page's footer")

    def test_every_page_can_wear_your_theme(self):
        """Show Hoard's website in it: every page asks for site-theme.js in its head, before its stylesheet, so it's
        drawn in the theme you made from the start; and that script takes nothing but colours from what it keeps."""
        site = built_site()
        for name in every_page(site):
            page = (site / name).read_text("utf-8")
            head = page.split("</head>", 1)[0]
            self.assertRegex(head, r'<script src="(\.\./)*site-theme\.js"></script>\n\s*<link rel="stylesheet"', name)
        js = (SITE / "site-theme.js").read_text("utf-8")
        self.assertIn("/^#[0-9a-fA-F]{6}$/", js)
        self.assertIn(".textContent", js)

    def test_the_settings_link_in_hoard_opens_it(self):
        html = (REPO / "hoard" / "web" / "library.html").read_text("utf-8")
        self.assertIn('href="https://hoard.furryup.link/theme-builder.html"', html)

    def test_it_reads_writes_and_checks_as_hoard_does(self):
        """Run the builder's sums in Node.js: Hoard's own themes pass its checks there as here; the file it writes for
        one is, to the character, the one Hoard writes; it refuses what Hoard refuses; and every theme it makes from a
        colour, or turns from dark to light, or fixes, is one Hoard imports with nothing to warn about."""
        import shutil as _shutil
        node = _shutil.which("node")
        if not node:
            self.skipTest("needs Node.js")
        from hoard import themes
        good = {"format": "hoard-theme", "version": 1, "name": "Lagoon", "dark": dict(themes.THEMES["frost"]["dark"]),
                "light": dict(themes.THEMES["frost"]["light"])}
        bad = ["not json", "[]", json.dumps({"format": "x"}), json.dumps({**good, "version": 2}), json.dumps({**good, "name": " "}),
               json.dumps({**good, "shapes": "star"}), json.dumps({**good, "light": None}), " " * (themes.MAX_FILE + 1)]
        for value in ("red", "#12345g", "url(x)", "#000000; }", "var(--gold)", 0, None):
            bad.append(json.dumps({**good, "dark": {**good["dark"], "cave": value}}))
        for value in (True, 101, "50.5%"):
            bad.append(json.dumps({**good, "dark": {**good["dark"], "ph-l": value}}))
        for text in bad:   # (Hoard refuses each of them too)
            with self.assertRaises(themes.ThemeError, msg=text[:60]):
                themes.read(text)
        run = subprocess.run([node, "-e", CORE_RUN, str(SITE)], input=json.dumps(bad), capture_output=True, text=True,
                             encoding="utf-8", timeout=120)
        self.assertEqual(run.returncode, 0, run.stderr)
        out = json.loads(run.stdout)
        self.assertEqual(out["refused"], [True] * len(bad))
        self.assertEqual({k: v for k, v in out["problems"].items() if v}, {})
        for key, text in out["files"].items():
            self.assertEqual(text, themes.file_text(themes.as_file(key)), key)
        self.assertEqual(len(out["made"]), 900)
        for text in out["made"]:
            theme, unknown = themes.read(text)
            self.assertEqual((unknown, themes.problems(theme)), ([], []), text[:300])
        for before, after in out["links"]:
            self.assertEqual(themes.read(before)[0], themes.read(after)[0], "a link to a theme opens the same theme")
        for (a, b), (ratio, far) in zip([("#000000", "#FFFFFF"), ("#F0B429", "#211C18"), ("#8AD4FF", "#19222D")], out["ratios"]):
            self.assertAlmostEqual(ratio, themes.contrast(a, b), places=9)
            self.assertAlmostEqual(far, themes.distance(a, b), places=6)

    def test_a_short_link_to_a_theme(self):
        """Beta testers found a theme's link, with the whole theme in it, too long to share. Copy a link to it makes a
        short one now: the theme locked in the page and kept on Hoard's share server (share/worker.mjs, stood in for
        here), its key only in the link. It opens the theme; one that's gone says so; and when the share server can't
        keep it, the long link is copied, which still works."""
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                pw.chromium.launch().close()
        except Exception:
            self.skipTest("no Playwright browser here")
        import base64
        srv = serve(SITE)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        here = f"http://127.0.0.1:{srv.server_address[1]}"
        kept, up = {}, [True]

        def share(route):   # Hoard's share server, as share/worker.mjs answers
            cors = {"Access-Control-Allow-Origin": here, "Access-Control-Allow-Headers": "Content-Type",
                    "Access-Control-Allow-Methods": "GET, POST"}
            req = route.request
            if not up[0]:
                return route.abort()
            if req.method == "OPTIONS":
                return route.fulfill(status=204, headers=cors)
            if req.method == "POST":
                made = f"Th{len(kept):08d}"
                kept[made] = json.loads(req.post_data)["data"]
                return route.fulfill(status=201, headers=cors, content_type="application/json",
                                     body=json.dumps({"id": made, "expires": 2000000000}))
            got = kept.get(req.url.rsplit("/", 1)[1])
            route.fulfill(status=200 if got else 404, headers=cors, content_type="application/json",
                          body=json.dumps({"data": got, "expires": 2000000000} if got else {"error": "gone"}))
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("https://hoard-share.furryup.link/**", share)
            page.goto(f"{here}/theme-builder.html")
            page.wait_for_selector("#builder:not([hidden])")
            page.fill("#tbName", "Moss and Ember")
            page.dispatch_event("#tbName", "change")
            page.click("#tbLink")
            page.wait_for_function("() => /^#t=[0-9A-Za-z]{10}\\.[A-Za-z0-9_-]{22}$/.test(location.hash)")
            short = page.url
            self.assertLess(len(short.split("#", 1)[1]), 40, "short")
            locked = base64.urlsafe_b64decode(next(iter(kept.values())) + "==")
            self.assertNotIn(b"Moss", locked, "kept locked: the share server can't read it")
            page.click("#tbLink")
            self.assertEqual((page.url, len(kept)), (short, 1), "the same theme: the same link")
            other = browser.new_page()
            other.on("pageerror", lambda e: errors.append(str(e)))
            other.route("https://hoard-share.furryup.link/**", share)
            other.goto(short)
            other.wait_for_function("() => document.querySelector('#tbNote').textContent === 'Opened the theme in this link.'")
            self.assertEqual(other.input_value("#tbName"), "Moss and Ember")
            other.goto("about:blank")   # (a new page each time: a link that changes only its "#" isn't opened again)
            other.goto(f"{here}/theme-builder.html#t=Th99999999.{'A' * 22}")
            other.wait_for_function("() => /lasts a year/.test(document.querySelector('#tbNote').textContent)")
            self.assertIn("Here's what you were making.", other.text_content("#tbNote"))
            self.assertEqual(other.input_value("#tbName"), "Moss and Ember", "what you were making isn't put aside")
            up[0] = False   # (the share server can't be reached: the long link, which still works)
            page.fill("#tbName", "Moss")
            page.dispatch_event("#tbName", "change")
            page.click("#tbLink")
            page.wait_for_function("() => location.hash.startsWith('#theme=')")
            other.goto("about:blank")
            other.goto(page.url)
            other.wait_for_function("() => document.querySelector('#tbName').value === 'Moss'")
            browser.close()
        self.assertEqual(errors, [])

    @needs("playwright")
    def test_making_one_in_a_browser(self):
        """The page itself: it starts with every check passing; a colour changed so text can't be read fails a
        check, and Fix them for me fixes it (Undo brings the change back); and Save theme file saves a file Hoard
        imports. Nothing in it asks anything of the network."""
        from playwright.sync_api import sync_playwright
        from hoard import themes
        srv = serve(SITE)
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        asked, errors = [], []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(color_scheme="dark", accept_downloads=True)
            page.on("request", lambda r: asked.append(r.url))
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{srv.server_address[1]}/theme-builder.html")
            page.wait_for_selector("#builder:not([hidden])")
            summary = lambda: page.text_content("#tbSummary")  # noqa: E731
            self.assertEqual(summary(), "Every check passes, in dark and in light.")
            ledge = page.input_value("#tbc-ledge")
            page.eval_on_selector("#tbc-dust", "(e, v) => { e.value = v; e.dispatchEvent(new Event('input', {bubbles: true})); "
                                               "e.dispatchEvent(new Event('change', {bubbles: true})); }", ledge)
            self.assertIn("in dark", summary())
            self.assertNotEqual(summary(), "Every check passes, in dark and in light.")
            page.click("#tbFix")
            self.assertEqual(summary(), "Every check passes, in dark and in light.")
            page.click("#tbUndo")
            self.assertNotEqual(summary(), "Every check passes, in dark and in light.")
            page.click("#tbRedo")
            # a page colour of its own, so the site wearing it can be told from Hoard's (#211C18)
            page.eval_on_selector("#tbc-cave", "e => { e.value = '#0b1a2a'; e.dispatchEvent(new Event('input', {bubbles: true})); "
                                               "e.dispatchEvent(new Event('change', {bubbles: true})); }")
            page.fill("#tbName", "Lagoon")
            page.check('input[name="tbShapes"][value="cut"]')
            self.assertTrue(page.eval_on_selector("#tbPreviews .pv", "e => e.classList.contains('cut')"))
            with page.expect_download() as got:
                page.click("#tbSave")
            saved = Path(got.value.path()).read_text("utf-8")
            self.assertEqual(got.value.suggested_filename, "Lagoon.hoardtheme")
            # Show Hoard's website in it (on as it starts): the rest of the site wears it, until it's taken off
            cave = json.loads(saved)["dark"]["cave"]
            page.goto(f"http://127.0.0.1:{srv.server_address[1]}/how-it-works.html")
            look = "() => getComputedStyle(document.documentElement).getPropertyValue('--cave').trim().toUpperCase()"
            self.assertEqual(page.evaluate(look), cave)
            self.assertIn("Lagoon", page.text_content("#wornNote"))
            page.click("#wornNote button")
            self.assertNotEqual(page.evaluate(look), cave)
            self.assertEqual(page.locator("#wornNote").count(), 0)
            page.reload()
            self.assertNotEqual(page.evaluate(look), cave, "taken off for good")
            browser.close()
        theme, unknown = themes.read(saved)
        self.assertEqual((theme["name"], theme["shapes"], theme["dark"]["cave"], unknown, themes.problems(theme)),
                         ("Lagoon", "cut", "#0B1A2A", [], []))
        self.assertEqual(errors, [])
        here = f"http://127.0.0.1:{srv.server_address[1]}/"
        self.assertEqual([u for u in asked if not u.startswith(here) and not u.startswith("blob:")], [], "nothing from elsewhere")


if __name__ == "__main__":
    unittest.main()
