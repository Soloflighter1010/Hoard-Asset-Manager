"""Hoard in Japanese and Korean: the catalogs (hoard/web/i18n), choosing the language, serving it with the page, and
both pages drawn in each language with nothing left in English but names. The browser part is skipped when
Playwright's Chromium isn't installed, as in test_pages.py.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import unittest
from tests.isolation import IsolatedTestCase
from tests.installed import needs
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


def catalog(lang: str) -> dict:
    return json.loads((WEB / "i18n" / f"{lang}.json").read_text("utf-8"))


def script_keys() -> set[str]:
    """The words the pages' scripts pass to tr() and trParts(): each string the first argument can be (either side of
    a ?:, and "a" + "b" joined), as tr() looks them up."""
    from scripts.translation_keys import calls
    return {call["key"] for call in calls()}


class Catalogs(IsolatedTestCase):
    def test_every_language_has_every_key(self):
        ja, ko = catalog("ja"), catalog("ko")
        self.assertEqual(set(ja), set(ko))
        self.assertGreater(len(ja), 1000)

    def test_translations_keep_the_placeholders_and_elements(self):
        for lang in ("ja", "ko"):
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

    @needs("acorn")
    def test_what_the_scripts_ask_for_is_translated(self):
        keys = script_keys()
        self.assertGreater(len(keys), 150)
        for lang in ("ja", "ko"):
            missing = sorted(k for k in keys if k not in catalog(lang))
            from scripts.translation_keys import missing_message
            self.assertEqual(missing, [], f"{lang}: {missing_message(missing, catalog(lang), keys)}")


    @needs("acorn")
    def test_what_the_parts_have_in_their_markup_is_translated(self):
        """Whatever the sample library shows: Downloads' Removed was in English, and "Remove from Local" was put
        together from "{0} from {1}", with a count's word after it."""
        from scripts.translation_keys import written
        words = written()
        self.assertGreater(len(words), 150)
        for lang in ("ja", "ko"):
            has = catalog(lang)
            self.assertEqual([w for w in words if w["key"] not in has and w["key"] not in self.EXAMPLES], [], lang)

    def test_background_work_is_named_in_every_language(self):
        """What Hoard does in the background is named in Tasks and by the mascot: each name (AppServer.start_worker's and start_beside's,
        and the scheduler's own that show) is translated. The pages' test only met one that ran as it looked, so
        "Saving the pictures of sets and wishlists for offline use" was in English, and rarely seen."""
        import ast
        named = set()
        for path in sorted((REPO / "hoard").rglob("*.py")):
            for call in (n for n in ast.walk(ast.parse(path.read_text("utf-8"))) if isinstance(n, ast.Call) and n.args):
                to = getattr(call.func, "attr", "")
                shows = to == "call" and any(k.arg == "visible" and getattr(k.value, "value", None) is True for k in call.keywords)
                if to not in ("start_worker", "start_beside") and not shows:
                    continue
                if isinstance(call.args[0], ast.Constant):
                    named.add(call.args[0].value)
                elif isinstance(call.args[0], ast.JoinedStr):   # (a name with something in it: its pattern)
                    parts, n = [], 0
                    for v in call.args[0].values:
                        parts.append(v.value if isinstance(v, ast.Constant) else f"{{{n}}}")
                        n += not isinstance(v, ast.Constant)
                    named.add("".join(parts))
        self.assertGreaterEqual(len(named), 9)
        for lang in ("ja", "ko"):
            self.assertEqual(sorted(n for n in named if n not in catalog(lang)), [], lang)

    EXAMPLES = {"zip", "https://booth.pm/...", "myshop.store"}   # (shown in a box to fill in, and a kind of file)


class ChoosingTheLanguage(IsolatedTestCase):
    def test_from_the_browser(self):
        self.assertEqual(i18n.from_header("ja-JP,ja;q=0.9,en;q=0.8"), "ja")
        self.assertEqual(i18n.from_header("ko-KR,ko;q=0.9"), "ko")
        self.assertEqual(i18n.from_header("en-US,en;q=0.9,ja;q=0.5"), "en")
        self.assertEqual(i18n.from_header("fr-FR,ko;q=0.4"), "ko")
        self.assertEqual(i18n.from_header("de-DE"), "en")
        self.assertEqual(i18n.from_header(None), "en")
        self.assertEqual(i18n.from_header("ja;q=0"), "en")

    def test_setting_wins_over_the_browser(self):
        for chosen in ("en", "ja", "ko"):
            self.assertEqual(i18n.language({"display": {"language": chosen}}, "ko-KR" if chosen != "ko" else "ja"), chosen)
        self.assertEqual(i18n.language({"display": {"language": "system"}}, "ko-KR"), "ko")
        self.assertEqual(i18n.language({"display": {"language": "xx"}}, "ja"), "ja")   # not one of the choices
        self.assertEqual(i18n.language({}, None), "en")

    def test_only_hoards_own_catalogs_are_read(self):
        # what a window asks for picks a catalog, never names a file
        for asked in ("../config", "ja/../../x", "ja.json", "JA", "", "en", "fr"):
            self.assertEqual(i18n.catalog(asked), {}, asked)
        self.assertEqual(set(i18n.CATALOG_FILES), {"ja", "ko"})
        self.assertEqual(i18n.from_header("JA-jp"), "ja")

    def test_the_setting_is_checked(self):
        self.assertEqual(config.DEFAULT_CONFIG["display"]["language"], "system")
        self.assertEqual(set(i18n.SETTINGS), {"system", "en", "ja", "ko"})


class Served(IsolatedTestCase):
    def test_page_carries_its_language(self):
        for lang in ("ja", "ko"):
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
        import i18n_strings
        for lang in ("ja", "ko"):
            with self.subTest(lang=lang):
                left = [k for k in i18n_strings.collect(lang) if k not in self.NAMES and not self.SAMPLE.search(k)]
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
            self.assertIsNone(look("All 12 files of 3 downloads are as Hoard downloaded them."))
            self.assertIsNone(look("Sync: the store said something went wrong"))
            self.assertEqual(look("Sync: Booth, Gumroad"), "同期:Booth, Gumroad")
            self.assertEqual(look("12.3 MB of 40.0 MB"), "12.3 MB / 40.0 MB")
            self.assertEqual(look("Checked 3 minutes ago:"), "3分前に確認:")
            self.assertEqual(look("1,200 from Booth"), "Boothから1,200件")
            self.assertIsNone(look("Sent from somewhere"), "only a number is counted")
            self.assertEqual(page.evaluate("tr('{0} of {1}', 'a b c', 'd')"), "a b c / d")   # the script's own words
            browser.close()


@unittest.skipUnless(BROWSER, "Playwright's Chromium isn't installed")
class SetupAsks(IsolatedTestCase):
    def test_the_first_step_is_the_language(self):
        """Someone new, whose computer is in Korean: the assistant opens on the language, in Korean and written in
        all three; choosing Japanese saves it and brings the assistant back in Japanese, one step on."""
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
