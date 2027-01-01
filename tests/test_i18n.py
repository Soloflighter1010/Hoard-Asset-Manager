"""Hoard in Japanese, Korean and Brazilian Portuguese: the catalogs (hoard/web/i18n), choosing the language, serving it with the page, and
both pages drawn in each language with nothing left in English but names. The browser part is skipped when
Playwright's Chromium isn't installed, as in test_pages.py.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from tests.isolation import IsolatedTestCase
from unittest import mock
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

from hoard import config, i18n, server  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _p:
        _p.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False

WEB = REPO / "hoard" / "web"
PLACES = re.compile(r"\{\d+\}")
TAGS = re.compile(r"</?\d+/?>")
OTHERS = ("ja", "ko", "pt-BR")   # the languages with a catalog


def catalog(lang: str) -> dict:
    return json.loads((WEB / "i18n" / f"{lang}.json").read_text("utf-8"))


def script_keys() -> set[str]:
    """The words the pages' scripts pass to tr() and trHTML(): each string the first argument can be (either side of
    a ?:, and "a" + "b" joined), as tr() looks them up."""
    from scripts.translation_keys import calls
    return {call["key"] for call in calls()}


class Catalogs(IsolatedTestCase):
    def test_every_language_has_every_key(self):
        ja = catalog("ja")
        self.assertGreater(len(ja), 1000)
        for lang in OTHERS:
            self.assertEqual(set(catalog(lang)), set(ja), lang)

    def test_translations_keep_the_placeholders_and_elements(self):
        for lang in OTHERS:
            for en, text in catalog(lang).items():
                with self.subTest(lang=lang, en=en):
                    self.assertIsInstance(text, str)
                    self.assertTrue(text.strip())
                    self.assertEqual(sorted(PLACES.findall(en)), sorted(PLACES.findall(text)))
                    self.assertEqual(sorted(TAGS.findall(en)), sorted(TAGS.findall(text)))

    def test_keys_are_written_as_the_page_reads_them(self):
        # one space between words, none at either end, as shared.js's norm() makes what it reads
        for en in catalog("ja"):
            self.assertEqual(en, re.sub(r"\s+", " ", en).strip(), en)

    def test_what_the_scripts_ask_for_is_translated(self):
        keys = script_keys()
        self.assertGreater(len(keys), 150)
        for lang in OTHERS:
            missing = sorted(k for k in keys if k not in catalog(lang))
            from scripts.translation_keys import missing_message
            self.assertEqual(missing, [], f"{lang}: {missing_message(missing, catalog(lang), keys)}")


class ChoosingTheLanguage(IsolatedTestCase):
    def test_from_the_browser(self):
        self.assertEqual(i18n.from_header("ja-JP,ja;q=0.9,en;q=0.8"), "ja")
        self.assertEqual(i18n.from_header("ko-KR,ko;q=0.9"), "ko")
        self.assertEqual(i18n.from_header("en-US,en;q=0.9,ja;q=0.5"), "en")
        self.assertEqual(i18n.from_header("fr-FR,ko;q=0.4"), "ko")
        self.assertEqual(i18n.from_header("de-DE"), "en")
        self.assertEqual(i18n.from_header(None), "en")
        self.assertEqual(i18n.from_header("ja;q=0"), "en")
        for asked in ("pt-BR,pt;q=0.9,en;q=0.8", "pt", "PT-br", "pt-PT,en;q=0.5"):   # (Brazil's is the Portuguese it has)
            self.assertEqual(i18n.from_header(asked), "pt-BR", asked)

    def test_setting_wins_over_the_browser(self):
        for chosen in ("en", *OTHERS):
            self.assertEqual(i18n.language({"display": {"language": chosen}}, "ko-KR" if chosen != "ko" else "ja"), chosen)
        self.assertEqual(i18n.language({"display": {"language": "system"}}, "ko-KR"), "ko")
        self.assertEqual(i18n.language({"display": {"language": "xx"}}, "ja"), "ja")   # not one of the choices
        self.assertEqual(i18n.language({}, None), "en")

    def test_only_hoards_own_catalogs_are_read(self):
        # what a window asks for picks a catalog, never names a file
        for asked in ("../config", "ja/../../x", "ja.json", "JA", "", "en", "fr", "pt", "pt-br"):
            self.assertEqual(i18n.catalog(asked), {}, asked)
        self.assertEqual(set(i18n.CATALOG_FILES), set(OTHERS))
        self.assertEqual(i18n.from_header("JA-jp"), "ja")

    def test_the_setting_is_checked(self):
        self.assertEqual(config.DEFAULT_CONFIG["display"]["language"], "system")
        self.assertEqual(set(i18n.SETTINGS), {"system", "en", *OTHERS})


class Served(IsolatedTestCase):
    def test_page_carries_its_language(self):
        for lang in OTHERS:
            html = server.page_source("library.html", {"display": {"language": lang}}).decode("utf-8")
            self.assertIn(f'<html lang="{lang}" data-i18n>', html)
            data = re.search(r'<script type="application/json" id="i18n">(.*?)</script>', html, re.S)
            self.assertIsNotNone(data)
            self.assertNotIn("<", data.group(1))   # nothing in it can end the script early
            self.assertEqual(json.loads(data.group(1)), i18n.catalog(lang))
            self.assertLess(html.index('id="i18n"'), html.index("\n<script>\n"))   # read before the page's script runs

    def test_english_is_the_page_as_written(self):
        html = server.page_source("downloads.html", {"display": {"language": "en"}}).decode("utf-8")
        self.assertIn('<html lang="en">', html)
        self.assertNotIn('id="i18n"', html)
        self.assertEqual(server.page_source("downloads.html", {"display": {"language": "system"}}, "de-DE").decode("utf-8"), html)


@unittest.skipUnless(BROWSER, "Playwright's Chromium isn't installed")
class Drawn(IsolatedTestCase):
    """Both pages, stepped through their panels and views (scripts/i18n_strings.py): what's left untranslated is only
    the sample's names, stores, paths and file names, and Hoard's own name."""
    NAMES = {"Booth", "Gumroad", "Jinxxy", "Payhip", "itch.io", "Hoard", "GitHub", "Microsoft Edge", "Google Chrome",
             "PIN", "OK", ".unitypackage", "rusk.unitypackage", "D:\\Packages\\My Textures",
             # Apprise's services, and the example address in Discord's field (the setup assistant's notifications)
             "Discord", "Telegram", "ntfy", "Pushover", "Slack", "Matrix", "Gotify", "https://discord.com/api/webhooks/...",
             "myshop.store", "myshop.store payhip.com/AnotherShop", "discord://..."}   # (boxes' examples)
    SAMPLE = re.compile(r"^(Rusk|Mochi|Anko|Yuzu|Kinako)\(|^/|^[A-Z]:\\")

    def test_nothing_left_in_english(self):
        # (the languages side by side, each in a Python of its own: one after another took minutes)
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        drawing = {lang: subprocess.Popen([sys.executable, str(REPO / "scripts" / "i18n_strings.py"), lang, "--json"],
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env) for lang in OTHERS}
        for lang, run in drawing.items():
            out, wrong = run.communicate(timeout=600)
            with self.subTest(lang=lang):
                self.assertEqual(run.returncode, 0, wrong.decode("utf-8", "replace")[-2000:])
                left = [k for k in json.loads(out) if k not in self.NAMES and not self.SAMPLE.search(k)]
                self.assertEqual(left, [])


@unittest.skipUnless(BROWSER, "Playwright's Chromium isn't installed")
class Patterns(IsolatedTestCase):
    def test_a_message_with_no_translation_stays_whole(self):
        """A pattern's {0} takes a name, a number or a message of its own, never a run of English words: Hoard's
        messages with no translation stay in English, not half translated ("{0} of {1}", "Sync: {0}")."""
        import threading
        import i18n_strings
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(Path(tmp.name) / "data")})   # (the sample's set)
        env.start()
        self.addCleanup(env.stop)
        srv = i18n_strings.sample_server(Path(tmp.name), "ja")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(srv.entry_url())
            page.wait_for_function("() => typeof I18N === 'object'")
            look = lambda s: page.evaluate("s => I18N.lookup(s)", s)  # noqa: E731
            self.assertIsNone(look("Some 12 files of 3 folders are not where anyone put them."))
            self.assertEqual(look("Checked 1,200 files. 2 are missing."), "ファイル1,200個を確認しました。2個見つかりません。", "a sentence at a time")
            self.assertIsNone(look("Checked 1,200 files. Nobody put this one in the catalog."), "all of them, or none")
            self.assertEqual(look("Took Vol. 2 Outfit out of Local."), "Vol. 2 Outfitをローカルから外しました。", "a name with a full stop in it")
            self.assertIsNone(look("Sync: the store said something went wrong"))
            self.assertEqual(look("Sync: Booth, Gumroad"), "同期:Booth, Gumroad")
            self.assertEqual(look("12.3 MB of 40.0 MB"), "12.3 MB / 40.0 MB")
            self.assertEqual(look("Checked 3 minutes ago:"), "3分前に確認:")
            self.assertEqual(page.evaluate("tr('{0} of {1}', 'a b c', 'd')"), "a b c / d")   # the script's own words
            browser.close()

    def test_portuguese(self):
        """Portuguese is written in English's letters, so what's translated could be taken for English as the page is
        looked over again: no translation is another text's English. Its numbers have the comma and the point the
        other way round, what's counted is a number, and a search needs no accents."""
        import threading
        import i18n_strings
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = mock.patch.dict(os.environ, {"HOARD_DATA_DIR": str(Path(tmp.name) / "data")})
        env.start()
        self.addCleanup(env.stop)
        srv = i18n_strings.sample_server(Path(tmp.name), "pt-BR")
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            page.goto(srv.entry_url())
            page.wait_for_function("() => typeof I18N === 'object'")
            twice = page.evaluate("""texts => texts.flatMap(([en, pt]) => [["3", "7", "12", "9", "5"], ["Foo Bar", "Zed Qux", "Kip", "Lor", "Dee"]]
                .map(with_ => pt.replace(/\\{(\\d+)\\}/g, (_, n) => with_[n])).map(said => [en, said, I18N.lookup(said)])
                .filter(([, said, again]) => again !== null && again !== said))""", list(catalog("pt-BR").items()))
            self.assertEqual(twice, [])
            look = lambda s: page.evaluate("s => I18N.lookup(s)", s)  # noqa: E731
            self.assertEqual(look("1,200 from Booth"), "1.200 do Booth")
            self.assertEqual(look("12.3 MB of 1,040.0 MB"), "12,3 MB de 1.040,0 MB")
            self.assertEqual(look("Folder Hats, 3 products"), "Pasta Hats, 3 produtos")
            self.assertEqual(look("Hoard 5.3.5"), None, "a version stays as it's written")
            self.assertIsNone(look("Sync: the store said something went wrong"))
            self.assertEqual(page.evaluate("[sizeText(1536), sizeText(5), norm('Configurações ｶﾞ 가')]"),
                             ["1,5 KB", "5 bytes", "configuracoes ガ 가"])
            browser.close()


@unittest.skipUnless(BROWSER, "Playwright's Chromium isn't installed")
class SetupAsks(IsolatedTestCase):
    def test_the_first_step_is_the_language(self):
        """Someone new, whose computer is in Korean: the assistant opens on the language, in Korean and written in
        each one; choosing Japanese saves it and brings the assistant back in Japanese, one step on."""
        import threading
        from unittest import mock
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp.name, "setup_done": False,
                                                  "display": {"language": "system"}}, lan=False)
        with srv.lib.lock:
            srv.lib.data["items"], srv.lib.data["stores"] = [], {}
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as p, mock.patch.object(server, "save_config"):
            browser = p.chromium.launch()
            page = browser.new_context(locale="ko-KR").new_page()
            page.goto(srv.entry_url())
            page.locator("#setup:not([hidden])").wait_for()
            self.assertEqual(page.evaluate("document.documentElement.lang"), "ko")
            self.assertEqual(page.locator("#setupTitle").inner_text(), "언어를 선택하세요")
            self.assertIn("言語を選んでください", page.locator("#setupBody").inner_text())
            self.assertIn("Escolha o seu idioma", page.locator("#setupBody").inner_text())
            self.assertTrue(page.locator('#setupBody input[value="system"]').is_checked())
            page.check('#setupBody input[value="ja"]')
            page.click("#setupNext")
            page.wait_for_function("() => document.documentElement.lang === 'ja'")
            page.locator("#setup:not([hidden])").wait_for()
            self.assertEqual(page.locator("#setupTitle").inner_text(), "Hoardを使いやすくする")   # one step on
            self.assertEqual(srv.cfg["display"]["language"], "ja")
            page.click("#setupBack")
            self.assertTrue(page.locator('#setupBody input[value="ja"]').is_checked())
            browser.close()


if __name__ == "__main__":
    unittest.main()
