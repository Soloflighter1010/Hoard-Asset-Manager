"""The wiki: the pages in wiki/, which .github/workflows/wiki.yml publishes to the repository's GitHub wiki, and their
Japanese, Korean and Brazilian Portuguese translations in wiki/ja/, wiki/ko/ and wiki/pt-BR/. Every link leads somewhere,
every page can be reached, every translation says what its English page says now, and what the pages say about commands and settings matches
the code, so the wiki can't quietly drift from the app.
"""
from __future__ import annotations

import ast
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from tests.isolation import IsolatedTestCase
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import wiki_translations  # noqa: E402
from hoard import config  # noqa: E402

WIKI = REPO / "wiki"
BLOB = "https://github.com/Soloflighter1010/Hoard-Asset-Manager/blob/main/"
LINK = re.compile(r"\]\(([^)\s]+)\)")
PICTURE = re.compile(r"^ *!\[([^\]]+)\]\(https://hoard\.furryup\.link/img/docs/([\w-]+)-(en|ja|ko|pt-BR)\.webp\)\n(?:\n((?: *\d+\. .+\n(?: +\S.*\n)*)+))?", re.M)


def pages() -> dict[str, str]:
    """Every page, by the name its address uses."""
    return {p.stem: p.read_text("utf-8") for p in sorted(WIKI.glob("*.md"))}


def taken() -> dict[str, int]:
    """The pictures scripts/docs_pictures.py takes, and those of Hoard for Blender (docs_pictures_blender.py's, in Blender), and
    how many things are numbered on each (read without importing them: the first makes a made-up data folder, and the other
    needs Blender)."""
    found = {}
    for file, first in (("scripts/docs_pictures.py", ""), ("promo/blender/docs.py", "blender-")):
        for call in ast.walk(ast.parse((REPO / file).read_text("utf-8"))):
            how = getattr(call.func, "attr", getattr(call.func, "id", None)) if isinstance(call, ast.Call) else None
            if how == "snap":
                found[first + call.args[0].value] = len(call.args[1].elts)
            elif how == "another" and first:   # (another of Blender's editors: nothing on it is numbered)
                found[first + call.args[0].value] = 0
    return found


def translated(lang: str) -> dict[str, str]:
    """A translation's pages, by the name each one's address uses."""
    return {p.stem: p.read_text("utf-8") for p in sorted((WIKI / lang).glob("*.md"))}


def every_page() -> dict[str, str]:
    """The English pages and every translation's, by where each is (Settings, ja/設定)."""
    out = dict(pages())
    for lang in wiki_translations.LANGS:
        out.update({f"{lang}/{name}": text for name, text in translated(lang).items()})
    return out


def slug(heading: str) -> str:
    """The anchor GitHub gives a heading: lower case, punctuation dropped, each space a hyphen."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def anchors(text: str) -> set:
    return {slug(h) for h in re.findall(r"^#{1,6}\s+(.+?)\s*$", text, re.M)}


def cli_commands() -> set:
    return set(re.findall(r'add_parser\("([a-z-]+)"', (REPO / "hoard" / "cli.py").read_text("utf-8")))


class Wiki(IsolatedTestCase):

    def test_links_between_pages(self):
        """Every link to another page, and to a heading on one, leads somewhere. A translation links to its own
        language's pages, or to an English page it has no translation of."""
        english = pages()
        for lang in ("", *wiki_translations.LANGS):
            own = translated(lang) if lang else english
            for name, text in own.items():
                for target in LINK.findall(text):
                    if re.match(r"[a-z]+:", target):   # an address elsewhere
                        continue
                    page, _, anchor = target.partition("#")
                    page = page or name
                    there = own if page in own else english
                    self.assertIn(page, there, f"{lang}/{name}: a link to {target}")
                    if anchor:
                        self.assertIn(anchor, anchors(there[page]), f"{lang}/{name}: a link to {target}")

    def test_links_into_the_repository(self):
        for name, text in every_page().items():
            for target in LINK.findall(text):
                if target.startswith(BLOB):
                    path = target[len(BLOB):].partition("#")[0]
                    self.assertTrue((REPO / path).exists(), f"{name}: {target}")

    def test_every_page_is_in_the_sidebar(self):
        """The English sidebar lists every English page, and leads to each translation's first page, which lists
        the rest (GitHub's wiki has one sidebar, and the docs site makes each language's from it)."""
        sidebar = (WIKI / "_Sidebar.md").read_text("utf-8")
        listed = {t.partition("#")[0] for t in LINK.findall(sidebar)}
        self.assertEqual(listed, {p for p in pages() if not p.startswith("_")})
        for lang, info in wiki_translations.LANGS.items():
            home = wiki_translations.names()[lang]["Home"]
            self.assertIn(f'<a href="{home}" lang="{lang}">{info["name"]}</a>', sidebar)
            linked = {t.partition("#")[0] for t in LINK.findall(translated(lang)[home]) if "://" not in t}
            self.assertEqual(linked - set(pages()), set(translated(lang)) - {home}, f"{lang}: its first page lists the rest")

    def test_every_picture_is_there_with_what_its_numbers_are(self):
        """The pictures of Hoard (issue #824): each page shows its own language's, from site/img/docs/, with a list after
        it that says what each number on it is, when it has any; every picture that's taken is shown, in the same places in each language."""
        numbered, folder, shown = taken(), REPO / "site" / "img" / "docs", {}
        self.assertGreaterEqual(len(numbered), 30)
        for lang, texts in (("en", pages()), *((lang, translated(lang)) for lang in wiki_translations.LANGS)):
            english = {name: name for name in texts} if lang == "en" else {
                name: page for page, name in wiki_translations.names()[lang].items()}
            for name, text in texts.items():
                found = PICTURE.findall(text)
                self.assertNotRegex(text, r"/img/docs/[\w-]+\.webp\)\n\n(?:\d+\. .+\n)+\n1\. ",
                                    f"{lang} {name}: GitHub makes one list of a picture's and a list right after it")
                self.assertEqual(len(found), text.count("hoard.furryup.link/img/docs/"), f"{lang} {name}: a picture that isn't on a line of its own")
                for alt, picture, its, points in found:
                    with self.subTest(lang=lang, page=name, picture=picture):
                        self.assertEqual(its, lang)
                        self.assertGreater(len(alt), 5)
                        self.assertTrue((folder / f"{picture}-{lang}.webp").is_file())
                        self.assertEqual([int(n) for n in re.findall(r"^ *(\d+)\. ", points, re.M)],
                                         list(range(1, numbered[picture] + 1)), "a number for each mark on it, and none without")
                    shown.setdefault(lang, []).append((english[name], picture))
        self.assertEqual({picture for _, picture in shown["en"]}, set(numbered))
        for lang in wiki_translations.LANGS:
            self.assertEqual(sorted(shown[lang]), sorted(shown["en"]))
        self.assertEqual({p.name for p in folder.iterdir()}, {f"{n}-{lang}.webp" for n in numbered for lang in shown})
        for p in folder.iterdir():   # (a page of the docs is quick to open)
            self.assertLess(p.stat().st_size, 200_000, p.name)

    def test_every_translation_is_there_and_up_to_date(self):
        """Every English page (but those for working on Hoard itself) has a Japanese, a Korean and a Portuguese translation, each
        saying what the English page does now: when an English page changes, its translations change with it
        (python3 scripts/wiki_translations.py --diff shows what changed)."""
        self.assertEqual(wiki_translations.check(), [])
        for lang in wiki_translations.LANGS:
            self.assertEqual(set(wiki_translations.translations(lang)), set(wiki_translations.english()), lang)
        self.assertEqual(wiki_translations.UNTRANSLATED, {"Development", "Releasing"})

    def test_a_changed_english_page_shows_its_translations_behind(self):
        with tempfile.TemporaryDirectory() as tmp:
            wiki = Path(tmp) / "wiki"
            shutil.copytree(WIKI, wiki)
            with mock.patch.object(wiki_translations, "WIKI", wiki):
                self.assertEqual(wiki_translations.check(), [])
                with open(wiki / "Tags.md", "a", encoding="utf-8") as f:
                    f.write("\nA new sentence.\n")
                behind = wiki_translations.check()
                self.assertEqual(len(behind), len(wiki_translations.LANGS), behind)
                self.assertTrue(all("behind wiki/Tags.md" in b and "--done" in b for b in behind), behind)
                for lang in wiki_translations.LANGS:
                    wiki_translations.done(lang, "Tags")
                self.assertEqual(wiki_translations.check(), [])
                (wiki / "ko" / "태그.md").unlink()
                self.assertIn("wiki/ko: no translation of wiki/Tags.md", wiki_translations.check())
                (wiki / "ja" / "Tags.md").write_text((wiki / "ja" / "タグ.md").read_text("utf-8"), "utf-8")
                self.assertTrue(any("another page is already called Tags" in p for p in wiki_translations.check()))

    def test_a_translation_starts_with_where_it_is_from(self):
        """Its first lines say which English page it's from (for the check above), and link the same page in each
        language, with a note that it was translated with AI's help and the English page is the one to trust. They're
        raw HTML, which the docs site leaves out for its own."""
        names = wiki_translations.names()
        for lang in wiki_translations.LANGS:
            for en, (name, blob) in wiki_translations.translations(lang).items():
                text = translated(lang)[name]
                first = wiki_translations.FIRST.match(text)
                self.assertIsNotNone(first, f"{lang}/{name}")
                self.assertIn(f'<a href="{en}">English</a>', first.group("bar"))
                for other in wiki_translations.LANGS:
                    if other != lang:
                        self.assertIn(f'<a href="{names[other][en]}">', first.group("bar"))
                self.assertIn("translation.yml", first.group("bar"))

    def newcomer_pages(self) -> dict[str, str]:
        """Installing Hoard, Getting started and Troubleshooting, in each language, by where each is."""
        names = wiki_translations.names()
        out = {}
        for page in ("Installing-Hoard", "Getting-Started", "Troubleshooting"):
            out[page] = (WIKI / f"{page}.md").read_text("utf-8")
            for lang in names:
                out[f"{lang}/{names[lang][page]}"] = translated(lang)[names[lang][page]]
        return out

    def test_the_pages_for_newcomers_carry_no_version_tags(self):
        """Someone installing Hoard for the first time reads what it does, not which version each part came in:
        no "(4.1.0)", "(5.2.0 beta 4)", "From 2.11" or "Since 5.2.0 beta 13" in the steps. Only the section for
        people moving from Hoard 5.1 names versions, as it's about them."""
        tag = re.compile(r"\d+\.\d+\.\d+|beta \d+|\(\d+\.\d+\)|(?:[Ff]rom|[Ss]ince) \d+\.\d+|\d+\.\d+(?:から|부터)")
        moving = re.compile(r"^## (?:Moving to the new Hoard|新しいHoardに移る|새 Hoard로 옮기기|Como passar para o novo Hoard)\n.*?(?=^## |\Z)", re.M | re.S)
        for name, text in self.newcomer_pages().items():
            self.assertEqual(tag.findall(moving.sub("", text)), [], name)
        for name, text in self.newcomer_pages().items():
            self.assertNotRegex(text, r"shake|揺れ|흔들", f"{name}: how long before Next moves isn't a newcomer's concern")

    def test_installing_says_what_the_warnings_mean_and_how_to_go_on(self):
        """Windows and macOS warn about a new or unsigned app. Installing Hoard says what each warning looks like,
        that it doesn't mean anything was found, how to go on, and how to tell the real installer, in each language;
        the front page links to both explanations."""
        said = {"": "doesn't mean anything was found", "ja": "見つかったという意味ではありません", "ko": "발견됐다는 뜻은 아니에요",
                "pt-BR": "Não quer dizer que algo foi encontrado"}
        names = wiki_translations.names()
        for lang in said:
            page = "Installing-Hoard" if not lang else f"{lang}/{names[lang]['Installing-Hoard']}"
            text = self.newcomer_pages()[page]
            self.assertEqual(text.count(said[lang]), 2, page)
            headings = re.findall(r"^### (.+)$", text, re.M)
            self.assertEqual(len(headings), 6, f"{page}: Windows' warning, updating, uninstalling, checking, the Mac's warning, the Flatpak")
        english = anchors((WIKI / "Installing-Hoard.md").read_text("utf-8"))
        front = (REPO / "site" / "index.html").read_text("utf-8")
        for page, warning in (("install-on-windows", "if-windows-says-it-protected-your-pc"), ("install-on-a-mac", "if-macos-says-hoard-cant-be-opened")):
            self.assertIn(warning, english)
            self.assertIn(f'href="docs/{page}.html#{warning}"', front)
        for jargon in ("Tauri", "Nuitka", "PyInstaller"):
            self.assertNotIn(jargon, self.newcomer_pages()["Installing-Hoard"])

    def test_troubleshooting_has_one_way_to_report_a_problem(self):
        """Troubleshooting sends every problem to Report a problem, as the app names it in each language, not to
        commands (hoard-cli debug, hoard-cli verify, pkill) where the app has a button."""
        labels = {"": {k: k for k in ("Report a problem", "Create report", "Open GitHub bug report")}}
        for lang in wiki_translations.LANGS:
            strings = json.loads((REPO / "hoard" / "web" / "i18n" / f"{lang}.json").read_text("utf-8"))
            labels[lang] = {k: strings[k] for k in labels[""]}
        app = (REPO / "hoard" / "web" / "library.html").read_text("utf-8")
        names = wiki_translations.names()
        for lang, said in labels.items():
            page = "Troubleshooting" if not lang else f"{lang}/{names[lang]['Troubleshooting']}"
            text = self.newcomer_pages()[page]
            for english, label in said.items():
                self.assertIn(english, app)
                self.assertIn(f"**{label}**", text, page)
            for command in ("hoard-cli debug", "hoard-cli verify", "pkill", "/issues)"):
                self.assertNotIn(command, text, page)

    def test_commands_are_real(self):
        """Every command the wiki shows exists, and the Command line page lists every one."""
        commands = cli_commands()
        mention = re.compile(r"(?:hoard-cli(?:\.exe)?\"?|Hoard\.bat|run\.sh) ([a-z][a-z-]*)")
        for name, text in every_page().items():
            for cmd in mention.findall(text):
                self.assertIn(cmd, commands, f"{name}: {cmd}")
        names = wiki_translations.names()
        for page in ["Command-Line.md"] + [f"{lang}/{names[lang]['Command-Line']}.md" for lang in names]:
            table = set(re.findall(r"^\| `([a-z-]+)", (WIKI / page).read_text("utf-8"), re.M))
            self.assertEqual(table, commands, page)

    def test_settings_are_real(self):
        """Every config.json setting the Settings page names exists, with the default it gives."""
        for row in re.findall(r"^\| (`[a-z_.]+`.*)$", (WIKI / "Settings.md").read_text("utf-8"), re.M):
            names, defaults = row.split(" | ")[:2]
            keys, values = re.findall(r"`([a-z_.]+)`", names), re.findall(r"`([^`]+)`", defaults)
            for i, key in enumerate(keys):
                node = config.DEFAULT_CONFIG
                for part in key.split("."):
                    self.assertIn(part, node, f"Settings: {key}")
                    node = node[part]
                if len(values) == len(keys):
                    self.assertEqual(json.loads(values[i]), node, f"Settings: {key}'s default")

    def test_translated_settings_name_the_same_settings(self):
        """A translated Settings page's table names each setting, and its default, as the English one does: only
        what they mean is translated."""
        def rows(text):   # each row's settings, and its default (a row with none has its meaning second)
            cells = [row.split(" | ")[:2] for row in re.findall(r"^\| (`[a-z_.]+`.*)$", text, re.M)]
            return [(re.findall(r"`[^`]+`", name), default if default.startswith("`") else "") for name, default in cells]
        english = rows((WIKI / "Settings.md").read_text("utf-8"))
        self.assertGreater(len(english), 20)
        for lang, names in wiki_translations.names().items():
            self.assertEqual(rows(translated(lang)[names["Settings"]]), english, lang)

    def test_the_wiki_is_published_from_main_only(self):
        wf = (REPO / ".github" / "workflows" / "wiki.yml").read_text("utf-8")
        self.assertIn('paths: ["wiki/**"', wf)
        self.assertIn(".wiki.git", wf)
        self.assertIn("permissions: {}", wf)
        self.assertIn("contents: write", wf)
        self.assertNotIn("pull_request", wf, "a write token never runs for a pull request")

    def test_the_wiki_is_copied_outside_the_checkout(self):
        """The wiki was cloned into ./site, which broke publishing once the website arrived in site/ ("destination
        path 'site' already exists"). It goes to the runner's temporary folder, so no folder here can clash."""
        wf = (REPO / ".github" / "workflows" / "wiki.yml").read_text("utf-8")
        dest = re.search(r'clone --quiet "https://github.com/\$GITHUB_REPOSITORY\.wiki\.git" (\S+);', wf).group(1)
        self.assertEqual(dest, '"$RUNNER_TEMP/wiki"')
        self.assertIn('cd "$RUNNER_TEMP/wiki"', wf)
        self.assertNotRegex(wf, r"\bcd site\b|cp -R wiki/\. site/")

    def test_translations_are_published_beside_the_english_pages(self):
        """GitHub's wiki keeps every page in one folder (and one sidebar), so the translations are copied in beside
        the English pages, each under its own name."""
        wf = (REPO / ".github" / "workflows" / "wiki.yml").read_text("utf-8")
        self.assertIn('cp wiki/*.md "$RUNNER_TEMP/wiki/"', wf)
        self.assertIn('for lang in wiki/*/; do cp "$lang"*.md "$RUNNER_TEMP/wiki/"; done', wf)
        everything = [p.name for p in WIKI.rglob("*.md")]
        self.assertEqual(len(everything), len(set(everything)), "no two pages share a name")


if __name__ == "__main__":
    unittest.main()
