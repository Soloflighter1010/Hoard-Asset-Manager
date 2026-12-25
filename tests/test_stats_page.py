"""Hoard in numbers: the counter (stats/worker.mjs), with its own Node tests, and the website's page that draws its
snapshot (site/stats.html, site-ui/StatsPage.svelte). What's counted is Hoard's side: tests/test_usage.py."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

from tests.isolation import IsolatedTestCase

try:
    from tests.test_packages import BROWSER
except ImportError:
    BROWSER = False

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
        self.parts = {f.name: f.read_text("utf-8") for f in [REPO / "site-ui" / "stats.js", REPO / "site-ui" / "stats-core.js",
                                                              *(REPO / "site-ui").glob("Stats*.svelte")]}

    def test_it_reads_the_counter_and_nothing_else(self):
        self.assertEqual([x for part in self.parts.values() for x in re.findall(r"fetch\(([A-Z]+)", part)], ["STATS"])
        self.assertEqual(sum(part.count("fetch(") for part in self.parts.values()), 1)
        self.assertIn(f'const STATS = "https://{HOST}/v1/stats"', self.parts["StatsPage.svelte"])
        self.assertEqual((REPO / "site" / "stats.js").read_text("utf-8").count("fetch("), 1, "nor does what's built from them")
        csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', self.html)[1]
        self.assertIn(f"connect-src https://{HOST};", csp)
        self.assertIn("default-src 'none'", csp)
        self.assertIn("script-src 'self'", csp)

    def test_what_it_reads_is_text_never_markup(self):
        for name, part in self.parts.items():
            for markup in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "{@html"):
                self.assertNotIn(markup, part, name)

    def test_it_says_what_is_counted(self):
        said = self.html + self.parts["StatsPage.svelte"]
        for words in ("Share anonymous counts", "Show what's sent", "the version of Hoard, the month it was installed",
                      "rounded to the nearest 10", "No ID", "never keeps your IP address", "fewer than 3",
                      "Every number here is a rough estimate", "How rough these numbers are", "Downloads aren't people"):
            self.assertIn(words, said)
        self.assertIn("needs JavaScript", re.search(r"<noscript>.*?</noscript>", self.html, re.S)[0])
        self.assertIn('href="stats.html">Hoard in numbers</a>', (REPO / "site" / "index.html").read_text("utf-8"),
                      "every page's footer links it")

    def test_the_sums(self):
        """What the page shows of a snapshot (site-ui/stats-core.js), in Node on a sample one."""
        if not NODE:
            self.skipTest("needs Node.js")
        run = subprocess.run([NODE, str(REPO / "tests" / "data" / "stats_page_check.mjs")], capture_output=True,
                             text=True, encoding="utf-8", cwd=REPO, timeout=60)
        self.assertEqual(run.returncode, 0, run.stdout[-3000:] + run.stderr[-2000:])

    @unittest.skipUnless(BROWSER, "needs Playwright's Chromium (python -m playwright install chromium)")
    def test_the_page_draws_a_snapshot(self):
        """The page on a sample snapshot: every number and chart, Verified Hoards only, the charts' choices and what's
        under the pointer; and, when the counter can't be read, that it says so."""
        from playwright.sync_api import sync_playwright
        sample = json.loads((REPO / "tests" / "data" / "stats-sample.json").read_text("utf-8"))
        latest, site, answer, errors, asked = sample["latest"], REPO / "site", {"status": 200}, [], []
        kinds = {"html": "text/html", "js": "text/javascript", "css": "text/css", "woff2": "font/woff2"}

        def serve(route):
            url = route.request.url
            if url.startswith("https://hoard.furryup.link/"):
                f = site / url.split("hoard.furryup.link/", 1)[1].split("#")[0].split("?")[0]
                return route.fulfill(path=str(f), content_type=kinds.get(f.suffix[1:], "application/octet-stream")) if f.is_file() else route.fulfill(status=404)
            asked.append(url)
            return route.fulfill(status=answer["status"], json=sample, headers={"Access-Control-Allow-Origin": "https://hoard.furryup.link"})
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1200, "height": 900})
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.route("**/*", serve)
            page.goto("https://hoard.furryup.link/stats.html")
            page.locator("#trendChart .line").wait_for()
            text = lambda sel: page.locator(sel).inner_text()  # noqa: E731
            self.assertEqual([text("#tileHoards"), text("#tileAssets"), text("#tileVersion"), text("#tileDownloads")],
                             [f"{latest['hoards']:,}", f"{latest['assets']:,}", "5.3.4", f"{sample['downloads']['total']:,}"])
            self.assertRegex(text("#statsUpdated"), r"^Updated .+ The numbers are rough estimates for Dec 22, 2026, and change every 12 hours\.$")
            count = lambda sel: page.locator(sel).count()  # noqa: E731
            self.assertEqual([count("#versionsChart .row"), count("#sizesChart .row"), count("#releasesChart .row"), count("#sinceChart .col")],
                             [len(latest["versions"]), 6, len(sample["downloads"]["releases"]), len(latest["since"])])
            self.assertEqual(page.locator("#trendTable tbody tr").count(), min(90, len(sample["days"])))
            self.assertEqual([h.strip() for h in page.locator("main h1, main h2").all_inner_texts()][0], "Hoard in numbers")
            self.assertGreater(page.locator("#roughTitle").bounding_box()["y"], page.locator("#releasesChart").bounding_box()["y"])
            # the day under the pointer
            page.locator("#trendChart").scroll_into_view_if_needed()
            box = page.locator("#trendChart .hit").bounding_box()
            page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            self.assertRegex(text("#trendChart .chart-tip"), r", 2026\s*About [\d,]+ hoards$")
            page.click("[data-trend=assets]")
            self.assertRegex(page.locator("#trendChart svg").get_attribute("aria-label"), r"^Assets counted each day")
            page.click("[data-range='30']")
            self.assertEqual(count("#trendTable tbody tr"), min(30, len(sample["days"])))
            page.locator("#versionsChart .row").first.hover()
            self.assertIn("Hoards (", text("#versionsChart .chart-tip"))
            # Verified Hoards only: every number from theirs, GitHub's downloads hidden, and remembered
            self.assertEqual(count(".downloads-part:visible"), 2)
            page.check("#verifiedOnly")
            self.assertEqual([text("#tileHoards"), count("#versionsChart .row"), count(".downloads-part:visible")],
                             [f"{latest['verified']['hoards']:,}", len(latest["verified"]["versions"]), 0])
            self.assertIn("Showing verified Hoards only.", text("#statsUpdated"))
            page.reload()
            page.locator("#trendChart .line").wait_for()
            self.assertTrue(page.locator("#verifiedOnly").is_checked())
            # a phone: the charts as wide as it, and nothing past its edge
            page.set_viewport_size({"width": 390, "height": 800})
            page.wait_for_function("() => document.querySelector('#trendChart svg').getBoundingClientRect().right <= innerWidth")
            self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
            answer["status"] = 503
            page.reload()
            page.locator("#statsUpdated", has_text="The numbers aren't available right now. Try again later.").wait_for()
            self.assertIn("stats-missing", page.locator("main").get_attribute("class"))
            browser.close()
        self.assertEqual((errors, set(asked)), ([], {f"https://{HOST}/v1/stats"}))


if __name__ == "__main__":
    unittest.main()
