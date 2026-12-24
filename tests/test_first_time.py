"""What someone new to Hoard ran into on their first go through it (24 December 2026, docs/audit-2026-12-24.md): what the
Library says is downloaded, which product a click opens, getting back to the Library, small windows, and sets."""
from __future__ import annotations

import contextlib
import io
import json
import types
import unittest
import zipfile
from unittest import mock

from tests.isolation import IsolatedTestCase
from tests import test_quick_changes as quick
from tests.test_quick_changes import BROWSER, a_library
from hoard import downloader, downloads, library, server

with contextlib.suppress(ImportError):
    from playwright.sync_api import sync_playwright


class WhatsDownloaded(IsolatedTestCase):
    """The Library answered with the downloads as they were before the last change, so a download that had ended was "Not
    downloaded yet", and one whose files were deleted was "On disk", until something else was read again."""

    def setUp(self):
        a_library(self, ["Rusk", "Anko", "Hat"])

    call = quick.Server.call

    def on_disk(self) -> dict:
        return {i["name"]: i["on_disk"] for i in self.call("/api/library")[1]["items"]}

    def numbers(self) -> dict:
        return {a["name"]: a["id"] for a in self.call("/api/assets")[1]["assets"]}

    def test_the_library_says_so_as_soon_as_its_deleted(self):
        before = self.on_disk()
        self.assertTrue(all(n is not None for n in before.values()), before)
        key = next(i["tag_key"] for i in self.call("/api/library")[1]["items"] if i["name"] == "Anko")
        self.assertEqual(self.call("/api/delete-files", {"keys": [key], "confirm": True})[0], 200)
        self.assertEqual({n: d is not None for n, d in self.on_disk().items()}, {"Rusk": True, "Anko": False, "Hat": True})

    def test_the_library_says_so_as_soon_as_its_downloaded(self):
        self.on_disk()
        folder = self.root / "Booth" / "Maker" / "New"
        folder.mkdir()
        (folder / "a.zip").write_bytes(b"x")
        book = self.root / "Booth" / "_manifest.json"
        data = json.loads(book.read_text("utf-8"))
        data["assets"]["9"] = {"key": "9", "name": "New", "creator": "Maker", "folder": "Maker/New", "url": "https://booth.pm/en/items/9",
                               "files": {"9": {"path": "a.zip", "size": 1}}}
        book.write_text(json.dumps(data), "utf-8")
        self.srv.lib.merge_store("booth", [library.item("booth", "9", name="New", creator="Maker")])
        self.srv.forget_index()   # (as a download that has ended does)
        self.assertIsNotNone(self.on_disk()["New"])

    def test_a_download_keeps_its_number(self):
        """The number was its place in the list: with one before it deleted, Show in Downloads (and the details left
        open, and what's ticked) named the product after it."""
        was = self.numbers()
        key = next(i["tag_key"] for i in self.call("/api/library")[1]["items"] if i["name"] == "Anko")
        self.call("/api/delete-files", {"keys": [key], "confirm": True})
        now = self.numbers()
        self.assertEqual(now, {n: was[n] for n in ("Rusk", "Hat")})
        self.assertEqual({n: d for n, d in self.on_disk().items() if d is not None}, now, "the same in the Library")

    def test_a_number_is_never_anothers(self):
        looks, numbers = {}, {}
        entry = lambda n: {"store": "Booth", "name": n, "creator": "M", "folder": f"Booth/Maker/{n}", "files": ["a.zip"]}   # noqa: E731
        ids = lambda *names: {a["name"]: a["id"] for a in downloads.build_index(  # noqa: E731
            self.root, [entry(n) for n in names], looks=looks, numbers=numbers)["assets"]}
        first = ids("Anko", "Hat", "Rusk")
        self.assertEqual(sorted(first.values()), [0, 1, 2])
        self.assertEqual(ids("Hat", "Rusk"), {n: first[n] for n in ("Hat", "Rusk")})
        self.assertEqual(ids("Rusk", "Anko", "Hat"), first, "back again, by the number it had")
        same = downloads.build_index(self.root, [entry("Hat"), entry("Hat")], looks={}, numbers={})["assets"]
        self.assertEqual(len({a["id"] for a in same}), 2, "two records of one folder")


class OnlyTheOneChosen(IsolatedTestCase):
    """Download, on a product in the Library, brought every product whose name had its name in it."""

    def skipped(self, name, product_id, **asked):
        args = types.SimpleNamespace(**{"only": "Moe Hoodie", "keys": None, "items": {"booth:7"}, "skip": None, **asked})
        return downloader.skip_product(args, "booth", name, "Studio", product_id)

    def test_by_its_id(self):
        self.assertFalse(self.skipped("Moe Hoodie", "7"))
        self.assertTrue(self.skipped("Moe Hoodie Textures", "8"))
        self.assertFalse(self.skipped("Moe Hoodie, renamed on the store", "7"), "the id says which it is, whatever its name")

    def test_one_the_store_has_under_another_id(self):
        self.assertFalse(self.skipped("moe hoodie", "99"), "by its whole name")

    def test_another_stores_choice_and_a_name_alone(self):
        self.assertFalse(self.skipped("Moe Hoodie Textures", "8", items=None), "--only is still any part of a name")
        self.assertTrue(self.skipped("Rusk Boots", "9", items={"gumroad:1"}))


class NotCopies(IsolatedTestCase):
    """One creator's "Neon Horns [Moe]" and "Neon Horns [Manuka]" were stacked as copies of one product."""

    def stacks(self, *names, creators=None):
        items = [{"store": "booth", "name": n, "creator": (creators or {}).get(n, "Pome"), "id": str(i)} for i, n in enumerate(names)]
        library.stack_by_picture(items, looks={})
        found = {}
        for i in items:
            if i["stack_key"]:
                found.setdefault(i["stack_key"], []).append(i["name"])
        return sorted(found.values())

    def test_labels_that_name_different_things(self):
        self.assertEqual(self.stacks("Neon Horns [Moe]", "Neon Horns [Manuka]", "Neon Horns 【Rusk】"), [])

    def test_labels_that_only_say_what_listings_say(self):
        self.assertEqual(self.stacks("Neon Horns [VRChat]", "Neon Horns 【Unity Package】", "Neon Horns"),
                         [["Neon Horns [VRChat]", "Neon Horns 【Unity Package】", "Neon Horns"]])

    def test_one_with_its_label_and_one_without(self):
        self.assertEqual(self.stacks("Neon Horns [Moe]", "Neon Horns"), [["Neon Horns [Moe]", "Neon Horns"]])
        self.assertEqual(self.stacks("Neon Horns [Moe]", "Neon Horns [Moe]", "Neon Horns [Rusk]"), [["Neon Horns [Moe]", "Neon Horns [Moe]"]])


class Files(IsolatedTestCase):
    def setUp(self):
        a_library(self, ["Rusk Hoodie"])
        self.srv.cfg["edits_root"] = str(self.base / "Edits")

    call = quick.Server.call

    def test_whats_taken_out_goes_in_a_folder_named_for_the_product(self):
        with zipfile.ZipFile(self.root / "Booth" / "Maker" / "Rusk Hoodie" / "a.zip", "w") as z:
            z.writestr("readme.txt", "hello")
        status, got = self.call("/api/look-inside/extract", {"path": "Booth/Maker/Rusk Hoodie/a.zip", "picks": ["all"], "open": False})
        self.assertEqual(status, 200, got)
        self.assertEqual([p.name for p in (self.base / "Edits" / downloader.EXTRACTED).iterdir()], ["Rusk Hoodie - a"])

    def test_nothing_to_open_folders_with(self):
        folder = self.root / "Booth" / "Maker" / "Rusk Hoodie"
        with mock.patch.object(downloads.sys, "platform", "linux"), \
                mock.patch.object(downloads.subprocess, "Popen", side_effect=FileNotFoundError(2, "No such file", "xdg-open")), \
                self.assertRaisesRegex(OSError, "nothing on this computer to open folders with") as why:
            downloads.reveal(folder)
        with mock.patch.object(server, "reveal", side_effect=why.exception):
            self.assertEqual(self.call("/api/open", {"path": "Booth/Maker/Rusk Hoodie"}),
                             (500, {"error": f"Hoard found nothing on this computer to open folders with. It's here: {folder}"}))


@unittest.skipUnless(BROWSER, "Playwright's Chromium isn't installed")
class ThePage(IsolatedTestCase):
    NAMES = ["Moe Hoodie", "Moe Boots", "Rusk Boots", "Kikyo Hair", "Fox Tail", *(f"Thing {n}" for n in range(20))]

    def setUp(self):
        a_library(self, self.NAMES)
        self.srv.cfg["ui"]["spots"] = "all"
        self.pw = sync_playwright().start()
        self.addCleanup(self.pw.stop)
        self.browser = self.pw.chromium.launch()
        self.addCleanup(self.browser.close)
        self.errors = []

    def tearDown(self):
        self.assertEqual(self.errors, [])

    def open(self, where="/", width=1280, height=860):
        page = self.browser.new_page(viewport={"width": width, "height": height})
        page.on("pageerror", lambda e: self.errors.append(str(e)))
        page.goto(self.srv.entry_url().replace("/#", where + "#"))
        page.locator("#grid .slot").first.wait_for()
        return page

    @staticmethod
    def names(page):
        return page.locator("#grid .slot .nm-t, #grid .slot .nm").all_inner_texts()

    def test_the_library_tab_leaves_archive_and_hidden(self):
        page = self.open()
        page.click('#views [data-view="archive"]')
        page.wait_for_function("() => state.view === 'archive' && location.hash.includes('view=archive')")
        page.locator("#empty").get_by_text("Nothing in your hoard matches that").wait_for()
        page.click('.apptabs a[href="/"]')
        page.locator("#grid .slot").first.wait_for()
        self.assertEqual(page.evaluate("() => state.view"), "library")
        # ...and Back is Archive again, as Downloads' views are; Hidden, locked since, is the Library instead
        page.go_back()
        page.wait_for_function("() => state.view === 'archive'")
        page.evaluate("() => { location.hash = 'view=hidden'; }")
        page.wait_for_function("() => state.view === 'library'")

    def test_filters_in_a_small_window_close_and_open_again(self):
        page = self.open(width=800, height=600)
        for _ in range(2):
            page.click("#filtersToggle")
            self.assertTrue(page.locator("#views").is_visible())
            page.click("#sideFold")
            self.assertFalse(page.locator("#filters").is_visible(), "Hide filters hides them all, with no strip left")
            top = page.locator("#grid .slot").first.bounding_box()["y"]
            self.assertLess(top, 600, "and your products are where they were")
        self.assertFalse(page.evaluate("() => document.body.classList.contains('side-folded')"), "not folded in a wide window either")

    def test_a_folded_sidebar_doesnt_follow_into_a_small_window(self):
        page = self.open()
        page.click("#sideFold")
        page.set_viewport_size({"width": 800, "height": 600})
        page.click("#filtersToggle")
        self.assertTrue(page.locator("#views").is_visible())

    def test_the_right_click_menu_scrolls_to_its_end(self):
        page = self.open(width=800, height=520)
        page.locator("#grid .slot").first.click(button="right")
        page.locator(".selmenu").wait_for()
        page.wait_for_timeout(350)   # (past the moment in which a scroll is what opened it)
        page.hover(".selmenu [role=menuitem]")
        page.mouse.wheel(0, 1500)
        page.wait_for_function("""() => { const m = document.querySelector('.selmenu');
            return m && m.scrollTop > 0 && m.scrollTop + m.clientHeight >= m.scrollHeight - 2; }""")
        self.assertTrue(page.locator(".selmenu .danger").last.is_visible())
        page.mouse.move(5, 510)
        page.mouse.wheel(0, 300)
        page.locator(".selmenu").wait_for(state="detached")   # (the page scrolled: closed, as before)

    def test_the_right_click_menu_stays_open_on_a_busy_computer(self):
        """The page can still be moving as the menu opens. That was let pass for 300 ms, but on a busy computer the next
        frame, and the scroll it tells of, came later than that, and closed the menu as it opened."""
        page = self.open(width=800, height=520)
        page.evaluate("""() => {
            const t = document.querySelector('#grid .slot'), r = t.getBoundingClientRect();
            scrollBy(0, 40);
            t.dispatchEvent(new MouseEvent('contextmenu', { bubbles: true, cancelable: true, clientX: r.left + 20, clientY: r.top + 20 }));
            for (const until = performance.now() + 500; performance.now() < until;) { /* busy */ }
        }""")
        page.evaluate("() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => setTimeout(done, 50))))")
        self.assertEqual(page.locator(".selmenu").count(), 1)
        page.wait_for_timeout(350)
        page.evaluate("() => scrollBy(0, 40)")   # (scrolled since: closed, as before)
        page.locator(".selmenu").wait_for(state="detached")

    def test_the_recovery_phrase_is_never_skipped(self):
        """Its words are the only way to reset a forgotten PIN, so they stay until two of them are typed back."""
        page = self.open()
        page.evaluate("() => { window.answer = null; pinDialog('set').then(x => { answer = x; }); showPhrase('one two three four five six'); }")
        self.assertFalse(page.locator("#pinCancel").is_visible())
        page.keyboard.press("Escape")
        page.click("#pinOk")
        self.assertIn("don't match", page.locator("#pinNote").inner_text())
        self.assertTrue(page.locator("#phraseWords").is_visible())
        self.assertIsNone(page.evaluate("() => answer"))
        page.evaluate("() => { $('#checkWordA').value = PIN.words[PIN.checks[0]]; $('#checkWordB').value = PIN.words[PIN.checks[1]]; }")
        page.click("#pinOk")
        page.wait_for_function("() => window.answer === true")

    def test_another_products_details_start_at_the_top(self):
        page = self.open(height=520)
        page.locator("#grid .slot").nth(0).click()
        page.wait_for_function("() => document.querySelector('#detail').scrollHeight > document.querySelector('#detail').clientHeight + 100")
        page.evaluate("() => { document.querySelector('#detail').scrollTop = 300; showDetail(T.open(), false); }")
        self.assertGreater(page.evaluate("() => document.querySelector('#detail').scrollTop"), 100, "the same one, drawn again, stays put")
        page.evaluate("() => T.closeDetail()")
        page.locator("#grid .slot").nth(1).click()
        self.assertEqual(page.evaluate("() => document.querySelector('#detail').scrollTop"), 0)

    def test_products_added_to_a_set_from_its_page_and_taken_out_from_their_details(self):
        page = self.open()
        made = page.evaluate("async () => (await changeSets({ action: 'create', name: 'Outfit', items: [T.all().find(a => a.name === 'Fox Tail').tag_key] })).made")
        page.evaluate("id => showSet(id)", made)
        page.click('[data-setx="addproducts"]')
        box = page.locator("#setAddDialog")
        self.assertTrue(box.locator("footer .primary").is_disabled())
        self.assertEqual(box.locator("li label").count(), len(self.NAMES) - 1, "all you own but the one in it")
        box.locator("input[type=search]").fill("boots")
        self.assertEqual(box.locator("li label").count(), 2)
        box.get_by_text("Moe Boots").click()
        box.locator("input[type=search]").fill("hair")   # (what's ticked stays ticked, out of sight)
        box.get_by_text("Kikyo Hair").click()
        box.locator("footer .primary").click()
        page.wait_for_function("id => DATA.sets.find(s => s.id === id).items.length === 3", arg=made)
        page.locator("#grid .slot", has_text="Moe Boots").click()
        page.locator('#detail [data-act="unset"]').first.click()
        page.wait_for_function("id => DATA.sets.find(s => s.id === id).items.length === 2", arg=made)
        page.get_by_text("Took it out of Outfit.").wait_for()
        self.assertEqual(sorted(page.evaluate("id => T.all().filter(a => DATA.sets.find(s => s.id === id).items.includes(a.tag_key)).map(a => a.name)", made)),
                         ["Fox Tail", "Kikyo Hair"])
        self.assertEqual(len(self.srv.lib.snapshot()[0]), len(self.NAMES), "still in the library")

    def test_a_library_too_long_to_list_is_found_by_name(self):
        page = self.open()
        page.evaluate("""() => {
            const items = Array.from({ length: 900 }, (_, i) => ({ label: `Product ${i}` }));
            window.answer = null;
            HoardUI.dialogs.open({ kind: 'form', id: 'long', title: 'Long', tr, norm, ok: 'Add',
              blocks: [{ type: 'checks', id: 'x', find: 'Find', required: true, items }] }).then(got => { answer = got; });
        }""")
        box = page.locator("#long")
        self.assertEqual(box.locator("li label").count(), 200)
        self.assertEqual(box.locator(".hint").inner_text(), "And 700 more: type a name to find them. 0 chosen")
        box.locator("input[type=search]").fill("nothing like it")
        self.assertEqual(box.locator("li").all_inner_texts(), ["Nothing has that name."])
        box.locator("input[type=search]").fill("899 product")
        box.locator("li input").click()
        self.assertEqual(box.locator(".hint").inner_text(), "1 chosen")
        box.locator("footer .primary").click()
        page.wait_for_function("() => window.answer")
        self.assertEqual(page.evaluate("() => [answer.ok, answer.fields.x.length, answer.fields.x.indexOf(true)]"), [True, 900, 899])

    def test_a_stores_empty_tab_says_what_the_others_have(self):
        page = self.open()
        self.srv.lib.replace_store("gumroad", [library.item("gumroad", "1", name="Dance Pack", creator="Kuro")])
        page.evaluate("() => load()")
        page.locator('#storeSeg [data-store="gumroad"]').click()
        page.fill("#q", "boots")
        page.get_by_text("Show 2 from your other stores").click()
        page.wait_for_function("() => document.querySelectorAll('#grid .slot').length === 2 && !state.store && state.q === 'boots'")

    def test_enter_in_the_search_goes_to_what_it_found(self):
        page = self.open()
        page.click("#q")
        page.keyboard.type("rusk")
        page.keyboard.press("Enter")
        page.wait_for_function("() => { const s = document.activeElement.closest('#grid .slot'); return s && s.textContent.includes('Rusk Boots'); }")

    def test_a_problem_answering_the_page_is_said_in_words(self):
        page = self.open()
        with mock.patch.object(server, "setup_status", side_effect=KeyError("browser")), contextlib.redirect_stdout(io.StringIO()):
            page.evaluate("() => api('/api/setup')")
        page.evaluate("() => mascotIncidents()")
        said = page.evaluate("() => MASCOT.problems.map(p => p.what + ': ' + p.detail)")
        self.assertTrue(any("couldn't do something it was asked for" in x for x in said), said)
        self.assertFalse(any("KeyError" in x or "/api/" in x for x in said), said)


if __name__ == "__main__":
    unittest.main()
