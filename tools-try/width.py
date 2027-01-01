"""Temporary, never merged: the width test's own steps over and over on Windows, and what's wrong when a page is too wide."""
import functools, http.server, json, sys, threading, time
sys.path.insert(0, ".")
import tests.test_site_languages as t
from tests import serving


class Old(http.server.SimpleHTTPRequestHandler):
    """The server the test had: a connection for every file."""
    def log_message(self, *a):
        pass


def old(folder):
    """The same, started."""
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Old, directory=str(folder)))
    srv.handle_error = lambda *a: None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


LOOK = """() => { const d = document.documentElement, w = innerWidth; return { wide: d.scrollWidth, inner: w, client: d.clientWidth, body: document.body.scrollWidth,
  state: document.readyState, sheets: [...document.styleSheets].map(s => { let n = -1; try { n = s.cssRules.length } catch (e) { n = String(e) } return [s.href, n] }),
  fonts: [...document.fonts].map(f => f.family + ' ' + f.weight + ' ' + f.status), h1: getComputedStyle(document.querySelector('h1')).font, ms: Math.round(performance.now()),
  out: [...document.querySelectorAll('body *')].map(e => [e, e.getBoundingClientRect()]).filter(([e, r]) => r.right > w + .5).map(([e, r]) =>
    e.tagName + '.' + (e.getAttribute('class') || '') + ' ' + Math.round(r.left) + '-' + Math.round(r.right) + ' y' + Math.round(r.top)).slice(0, 12),
  slow: performance.getEntriesByType('resource').map(r => [r.name.split('/').pop(), Math.round(r.startTime), Math.round(r.duration), r.responseStatus, r.transferSize]) } }"""
which, minutes = sys.argv[1], float(sys.argv[2])
if which == "old":
    t.serve = old
X = type("X", (t.Opened, t.IsolatedTestCase), {"runTest": lambda self: None})
X.setUpClass()
bad, rounds, until = 0, 0, time.time() + minutes * 60
try:
    while time.time() < until:
        rounds += 1
        X.browser.close()
        X.browser = X.pw.chromium.launch()
        x = X()
        x.setUp()
        p = x.page
        for folder in ("", *t.LANGS.values()):
            for width in (360, 390, 1280):
                x.missing.clear()
                p.set_viewport_size({"width": width, "height": 800})
                p.goto(X.base + folder)
                if p.evaluate("document.documentElement.scrollWidth > innerWidth"):
                    bad += 1
                    first = p.evaluate(LOOK)
                    p.wait_for_timeout(700)
                    later = p.evaluate("[document.documentElement.scrollWidth, innerWidth]")
                    print("WIDE", rounds, folder or "en", width, "missing", x.missing, "later", later, json.dumps(first), flush=True)
                    p.screenshot(path=f"wide-{bad}.png")
                p.locator(".langs summary").click()
                p.locator(".langs-list").bounding_box()
        x.doCleanups()
finally:
    print(f"{which}: {rounds} rounds, {bad} pages too wide", flush=True)
    X.tearDownClass()
