"""Issue #476: short tasks were slow to show as done. The page looked at what's running every 4 seconds whatever was
going on, so a task that took a second showed as done up to 4 seconds later, or, ended between two looks, was never
seen at all (and what it changed wasn't read again). A change to one product wrote every product's asset.json again,
and checking a product's files resolved its folder again for each file. Each is checked here; the timings, and how
they were taken, are in the PR (scripts/time_short_tasks.py takes them again)."""
from __future__ import annotations

import os
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tests.isolation import IsolatedTestCase
from hoard import config, downloader, local, safety

try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as _pw:
        _pw.chromium.launch().close()
    BROWSER = True
except Exception:  # no Playwright browser here
    BROWSER = False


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
    it ending, every time (before issue #476 it showed as done up to 4 seconds later, or not at all). The moment is
    counted from when the task really ended, on the computer's own clock, so a busy machine's slowness in starting
    it isn't counted against the page: CI's Windows runners took up to 1.6 s from the click."""

    def test_a_short_task_seen_running_and_done(self):
        from hoard import server
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": str(root), "setup_done": True,
                                                  "ui": {"toured": True}}, lan=False)
        ends = []   # when each task really ended (ms since the epoch, as the page's clock counts too)
        for lane in (srv.jobs, srv.side_jobs):
            lane._verify = lambda *a, **k: (time.sleep(0.5), ends.append(time.time() * 1000), "Checked.")[2]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(srv.entry_url())
            page.wait_for_function("() => typeof taskCount === 'function' && typeof watchJobsSoon === 'function'")
            page.wait_for_timeout(1500)
            page.evaluate("""() => { window.__counts = []; const was = taskCount;
                taskCount = n => { __counts.push([performance.timeOrigin + performance.now(), n]); return was(n); }; }""")
            for n in range(3):
                page.wait_for_timeout(900 * n + 300)   # (at different moments in the page's rhythm)
                t0 = page.evaluate("() => { __counts.length = 0; const t = performance.timeOrigin + performance.now(); apiPost('/api/verify', {}); return t; }")
                page.wait_for_function("() => { const c = __counts, i = c.findIndex(x => x[1] > 0); return i >= 0 && c.slice(i).some(x => x[1] === 0); }",
                                       timeout=10000)
                counts = page.evaluate("__counts")
                shown = next(t for t, c in counts if c > 0) - t0
                done = next(t for t, c in counts if c == 0 and t - t0 > shown)
                late = done - ends[-1]
                self.assertLess(shown, 400, f"seen running at once ({shown:.0f} ms)")
                # within a few of the page's looks while a task runs (JOBS_BUSY_MS, 500 ms), not its idle 4 seconds
                self.assertLess(late, 1500, f"seen done soon after it ended ({late:.0f} ms after; {done - t0:.0f} ms from the click)")
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main()
