"""Issue #476: short tasks were slow to show as done. The page looked at what's running every 4 seconds whatever was
going on, so a task that took a second showed as done up to 4 seconds later, or, ended between two looks, was never
seen at all (and what it changed wasn't read again). A change to one product wrote every product's asset.json again,
and checking a product's files resolved its folder again for each file. Each is checked here; the timings, and how
they were taken, are in the PR (scripts/time_short_tasks.py takes them again)."""
from __future__ import annotations

import math
import os
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from tests.serving import not_come
from hoard import config, downloader, local, safety

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False
# How long after an answer to a look the page may count what it says (ms): it reads the answer, then does what it does
# for what changed. Well under the busy look's half second, so a page that missed an answer still fails.
READ_MS = 250


class WrittenOnlyWhenChanged(IsolatedTestCase):
    """build_catalog writes a product's asset.json only when what it says has changed."""

    def setUp(self):
        self.base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base, True)
        self.root = self.base / "Hoard"
        self.root.mkdir()
        self.cfg = {**config.load_config(), "root": str(self.root)}
        for name in ("Fox", "Cat", "Owl"):
            src = self.base / "src" / name
            src.mkdir(parents=True)
            (src / "tex.png").write_bytes(b"png")
            local.add(self.cfg, self.root, str(src), copy=False)   # (listed where it is: rescanned in place)

    def written(self):
        """The asset.json files build_catalog writes, by their product's folder name."""
        got = []
        real = downloader.write_file_safely

        def note(path, data, root=None):
            if Path(path).name == "asset.json":
                got.append(Path(path).parent.name)
            return real(path, data, root)
        with mock.patch.object(downloader, "write_file_safely", note):
            downloader.build_catalog(self.cfg, self.root)
        return sorted(got)

    def test_one_change_writes_one(self):
        self.assertEqual(self.written(), [], "nothing changed: none written again")
        key, rec = next((k, r) for k, r in downloader.Manifest(self.root / "Local").assets.items() if r["name"] == "Cat")
        entry = next(e for e in downloader.collect_catalog(self.cfg, self.root)[0] if e["name"] == "Cat")
        target = safety.rel_to_path(self.root, entry["folder"]) / "asset.json"
        self.assertTrue(target.is_file())
        (Path(rec["location"]) / "more.png").write_bytes(b"more")
        local.rescan(self.cfg, self.root, key)   # (which writes the catalog itself)
        self.assertIn("more.png", target.read_text("utf-8"), "its asset.json, up to date")
        self.assertEqual(self.written(), [], "and not written again after")
        target.write_text("{}", "utf-8")   # (changed by something else: written again, as it should be)
        self.assertEqual(self.written(), [target.parent.name])
        self.assertIn("more.png", target.read_text("utf-8"))


class OneResolvePerFolder(IsolatedTestCase):
    """rel_to_path and safe_join given their folder resolved already: the same answers, links out still refused."""

    def test_the_same_with_the_folder_resolved_once(self):
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, True)
        (base / "pack").mkdir()
        (base / "pack" / "a.png").write_bytes(b"a")
        outside = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, outside, True)
        try:
            os.symlink(outside, base / "pack" / "out")
        except (OSError, NotImplementedError):
            self.skipTest("no symlinks here")
        folder, inside = base / "pack", (base / "pack").resolve()
        self.assertEqual(safety.rel_to_path(folder, "a.png", inside), safety.rel_to_path(folder, "a.png"))
        for given in (None, inside):
            with self.assertRaises(safety.UnsafePath):
                safety.rel_to_path(folder, "out/secret.txt", given)
            with self.assertRaises(safety.UnsafePath):
                safety.rel_to_path(folder, "../pack/a.png", given)
            self.assertIsNone(safety.safe_join(folder, "out/secret.txt", given), "a link out of it")
            self.assertEqual(safety.safe_join(folder, "a.png", given), inside / "a.png")


@unittest.skipUnless(BROWSER, "needs a Playwright browser")
class ThePageSeesItEnd(IsolatedTestCase):
    """A task of about half a second, started from the page: seen running at once, and seen done within a moment of
    it ending, every time (before issue #476 it showed as done up to 4 seconds later, or not at all).

    What's measured is the page's own rhythm, not how fast a busy machine answers it. Once Hoard has said yes to the
    task, the page looks at what's running at once (or as soon as a look already under way is answered), and the first
    or second answer after that says it's running. Once the task has ended, the page looks again within its busy
    look's half second of the end or of its last answer (JOBS_BUSY_MS, not its idle 4 seconds), and the first or second
    answer after the end says it's done. Counting from the click, or the end, to the answer took in the server's
    slowness too: on CI's Windows runners an answer could take half a second, and the end was seen 1.6 s after it."""

    def test_a_short_task_seen_running_and_done(self):
        from hoard import server
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True,
                                                  "ui": {"toured": True}}, lan=False)
        ends = []   # when each task really ended (ms since the epoch, as the page's clock counts too): when its lane
        # says it isn't running, not when its work returned (its log is written to disk between, which on a busy CI
        # runner took 100 ms, while two looks were told it still ran). Counted just before the lane says so, so any
        # answer that says it's done comes after it.
        # And it lasts until the page has seen it running: an answer that took longer than the task (on a Windows runner,
        # the first look was answered after its half second) said it was over, and the page never saw it run.
        seen = threading.Event()
        for lane in (srv.jobs, srv.side_jobs):
            lane._verify = lambda *a, **k: (time.sleep(0.5), seen.wait(15), "Checked.")[2]
            told = lane._set

            def said(*a, _told=told, **k):
                if k.get("running") is False:
                    ends.append(time.time() * 1000)
                _told(*a, **k)
            lane._set = said
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            missing = not_come(page)
            page.goto(srv.entry_url())
            page.wait_for_function("() => typeof taskCount === 'function' && typeof watchJobsSoon === 'function'")
            page.wait_for_timeout(1500)
            # what the page counts, and each look it takes at what's running (/api/status): when it asked, and when the
            # answer came (ms since the epoch, as the task's end is counted)
            page.evaluate("""() => { window.__counts = []; window.__looks = []; const was = taskCount, asked = api;
                const now = () => performance.timeOrigin + performance.now();
                taskCount = n => { __counts.push([now(), n]); return was(n); };
                api = (url, ...rest) => {
                  if (String(url).startsWith('/api/verify')) return asked(url, ...rest).finally(() => { window.__said = now(); });
                  if (!String(url).startsWith('/api/status')) return asked(url, ...rest);
                  const look = [now(), null]; __looks.push(look);
                  return asked(url, ...rest).finally(() => { look[1] = now(); });
                }; }""")
            def soon(looks, since):
                """How long after since (or the answer to a look under way then) the page looked again, and when the
                second answer after since came (the first may be asked just as what it's about happens). A look asked
                just before since and answered after it can say it already: the page then has no need to look again
                (on a Windows runner the end was counted 1.6 ms after such a look was asked, and it said done). A look
                not yet answered when the page counted is no answer: what the page counted came before it (inf)."""
                after = [(asked, answered) for asked, answered in looks if asked >= since]
                if not after:
                    told = [answered for asked, answered in looks if answered is not None and answered >= since]
                    self.assertTrue(told, f"looked after {since:.0f} ({looks})")
                    return 0, told[0]
                answers = [answered for asked, answered in looks if asked < since and answered is not None and answered <= after[0][0]]
                by = after[min(1, len(after) - 1)][1]
                return after[0][0] - max([since] + answers), math.inf if by is None else by

            def counted(what, js):
                """Wait until the page has counted it, or say what it counted, when it looked and what never came."""
                try:
                    page.wait_for_function("() => { const c = __counts, i = c.findIndex(x => x[1] > 0); return " + js + "; }", timeout=10000)
                except Exception as e:
                    raise AssertionError(f"never seen {what}: {page.evaluate('[__counts, __looks, __said]')}, {missing}, {errors}") from e

            for n in range(3):
                page.wait_for_timeout(900 * n + 300)   # (at different moments in the page's rhythm)
                seen.clear()
                page.evaluate("() => { __counts.length = 0; __looks.length = 0; window.__said = null; apiPost('/api/verify', {}); }")
                counted("running", "i >= 0")
                seen.set()
                counted("done", "c.slice(i).some(x => x[1] === 0)")
                counts, looks, said, end = page.evaluate("__counts"), page.evaluate("__looks"), page.evaluate("__said"), ends[-1]
                shown = next(t for t, c in counts if c > 0)
                done = next(t for t, c in counts if c == 0 and t > shown)
                # seen running: looked at once once Hoard said yes, and told by the first or second answer after that
                # (an answer is counted when it comes, and the page counts once it has read it and done what it does when a
                # task ends: for a check, reading Downloads again. On a busy Ubuntu runner that took over 50 ms, and the end
                # was counted 63 ms after it. A page that missed an answer would count a busy look, half a second, later.)
                wait, by = soon(looks, said)
                self.assertLess(wait, 300, f"looked at once after Hoard said yes ({wait:.0f} ms)")
                self.assertLessEqual(shown, by + READ_MS, f"seen running by the second answer ({shown - said:.0f} ms after the yes, {looks})")
                # seen done: looked again within the busy look's time of the end (or its last answer), and told by the
                # first or second answer after the end
                wait, by = soon(looks, end)
                self.assertLess(wait, 1200, f"looked again soon after it ended ({wait:.0f} ms after the end, or its last answer)")
                self.assertLessEqual(done, by + READ_MS, f"seen done by the second answer after the end ({done - end:.0f} ms after, {looks})")
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
