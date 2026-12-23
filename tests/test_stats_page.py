"""Hoard in numbers: the counter (stats/worker.mjs), with its own Node tests, and the website's page that draws its
snapshot (site/stats.html, site/stats.js). What's counted is Hoard's side: tests/test_usage.py."""
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase

REPO = Path(__file__).resolve().parent.parent
NODE = shutil.which("node")
HOST = "hoard-stats.furryup.link"


class Counter(IsolatedTestCase):
    def test_the_workers_own_tests(self):
        if not NODE:
            self.skipTest("needs Node.js")
        run = subprocess.run([NODE, "--test", str(REPO / "stats" / "worker.test.mjs")], capture_output=True, text=True,
                             cwd=REPO, timeout=120)
        self.assertEqual(run.returncode, 0, run.stdout[-4000:] + run.stderr[-2000:])

    def test_what_is_deployed(self):
        """The counter answers only at its own address, logs nothing, keeps its totals in one Durable Object, and makes
        a snapshot every 12 hours."""
        toml = (REPO / "stats" / "wrangler.toml").read_text("utf-8")
        self.assertIn('main = "worker.mjs"', toml)
        self.assertIn("workers_dev = false", toml)
        self.assertIn(f'pattern = "{HOST}", custom_domain = true', toml)
        self.assertRegex(toml, r"\[observability\]\nenabled = false")
        self.assertIn('new_sqlite_classes = ["Totals"]', toml)
        self.assertIn('crons = ["5 */12 * * *"]', toml)
        worker = (REPO / "stats" / "worker.mjs").read_text("utf-8")
        self.assertNotIn("console.", worker, "nothing is logged")
        self.assertNotIn("CF-IPCountry", worker)
        self.assertEqual(worker.count("CF-Connecting-IP"), 1, "an address is only ever given to the rate limit")
        self.assertIn('const SITE = "https://hoard.furryup.link"', worker)

    def test_its_only_other_connection_is_githubs_releases(self):
        worker = (REPO / "stats" / "worker.mjs").read_text("utf-8")
        self.assertEqual(re.findall(r"fetcher\(`([^`]+)`", worker),
                         ["https://api.github.com/repos/${REPO}/releases?per_page=100&page=${page}"])
        self.assertNotIn("jinxxy", worker.lower())


class Page(IsolatedTestCase):
    def setUp(self):
        self.html = (REPO / "site" / "stats.html").read_text("utf-8")
        self.js = (REPO / "site" / "stats.js").read_text("utf-8")

    def test_it_reads_the_counter_and_nothing_else(self):
        self.assertEqual(re.findall(r"fetch\(([A-Z]+)", self.js), ["STATS"])
        self.assertIn(f'const STATS = "https://{HOST}/v1/stats";', self.js)
        csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', self.html)[1]
        self.assertIn(f"connect-src https://{HOST};", csp)
        self.assertIn("default-src 'none'", csp)
        self.assertIn("script-src 'self'", csp)

    def test_what_it_reads_is_text_never_markup(self):
        for markup in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
            self.assertNotIn(markup, self.js)

    def test_it_says_what_is_counted(self):
        for words in ("Share anonymous counts", "Show what's sent", "the version of Hoard, the month it was installed",
                      "rounded to the nearest 10", "No ID", "never keeps your IP address", "fewer than 3",
                      "Every number here is a rough estimate", "How rough these numbers are", "Downloads aren't people"):
            self.assertIn(words, self.html)
        self.assertIn('href="stats.html">Hoard in numbers</a>', (REPO / "site" / "index.html").read_text("utf-8"),
                      "every page's footer links it")

    def test_verified_hoards_only_hides_githubs_downloads(self):
        self.assertIn('<span>Verified Hoards only</span><input type="checkbox" role="switch" id="verifiedOnly"></label>', self.html)
        self.assertEqual(self.html.count("downloads-part"), 2, "the downloads tile and the downloads chart")
        self.assertIn('class="stat-tile downloads-part"><span class="stat-label">Installer downloads', self.html)
        self.assertIn('class="stats-panel downloads-part" aria-labelledby="releasesTitle"', self.html)
        css = (REPO / "site" / "styles.css").read_text("utf-8")
        self.assertIn(".verified-only .downloads-part { display: none; }", css)

    def test_the_page_draws_a_snapshot(self):
        """The page's script, run on a sample snapshot in Node with a small stand-in for the page, fills every number
        and chart (and shows "not available" when the counter can't be read)."""
        if not NODE:
            self.skipTest("needs Node.js")
        run = subprocess.run([NODE, str(REPO / "tests" / "data" / "stats_page_check.mjs")], capture_output=True,
                             text=True, cwd=REPO, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout[-3000:] + run.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
