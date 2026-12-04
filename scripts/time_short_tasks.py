"""Time Hoard's short tasks (issue #476), the way the PR's timings were taken: a library of N of your own products
(Local, each listed where it is, 5 small files each), on this computer, in a data folder of its own.

    python3 scripts/time_short_tasks.py [N]            (N: 400 by default)

It says how long adding each product took, then, through Hoard's own HTTP API, a one-product Local rescan and the
Downloads and Library reads the page makes after it (three times), and, with a Playwright browser, how soon the page
shows a one-second task running and done (six times, at different moments in the page's own rhythm). Nothing of
yours is read or changed.
"""
from __future__ import annotations

import contextlib
import http.client
import io
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ["HOARD_DATA_DIR"] = tempfile.mkdtemp(prefix="hoard-timing-")


def main(n: int) -> None:
    """Make the library, time each part, and say so."""
    from hoard import config, local, server
    from hoard.safety import ACCESS_HEADER
    base = Path(tempfile.mkdtemp(prefix="hoard-timing-lib-"))
    root = base / "Hoard"
    root.mkdir()
    cfg = {**config.load_config(), "root": str(root), "setup_done": True, "ui": {"toured": True}}
    started = time.perf_counter()
    with contextlib.redirect_stdout(io.StringIO()):
        for i in range(n):
            folder = base / "src" / f"Pack {i:04d}"
            folder.mkdir(parents=True)
            for j in range(5):
                (folder / f"tex{j}.png").write_bytes(b"x" * 1000)
            local.add(cfg, root, str(folder), copy=False)
    print(f"Added {n} Local products: {(time.perf_counter() - started) / n * 1000:.0f} ms each on average")
    srv = server.AppServer(("127.0.0.1", 0), cfg, lan=False)
    for lane in (srv.jobs, srv.side_jobs):   # (Check downloads stands in for a one-second task)
        lane._verify = lambda *a, **k: (time.sleep(1.0), "Checked.")[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def call(method: str, path: str, body=None) -> tuple[float, bytes]:
        """One request to Hoard's API: how long it took, and what came back."""
        c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=120)
        t = time.perf_counter()
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={"Content-Type": "application/json", ACCESS_HEADER: srv.key})
        data = c.getresponse().read()
        c.close()
        return time.perf_counter() - t, data
    with contextlib.redirect_stdout(io.StringIO()):
        cold, warm = call("GET", "/api/assets")[0], call("GET", "/api/assets")[0]
        key = next(iter(json.loads(call("GET", "/api/assets")[1])["assets"]))["folder"]
    print(f"Downloads' list: {cold * 1000:.0f} ms the first time, {warm * 1000:.0f} ms after")
    for _ in range(3):
        with contextlib.redirect_stdout(io.StringIO()):
            rescan = call("POST", "/api/local/rescan", {"folder": "Local/" + key.split("/", 1)[-1]})[0]
            assets, library = call("GET", "/api/assets")[0], call("GET", "/api/library")[0]
        print(f"Rescan one product: {rescan * 1000:.0f} ms; then Downloads' list {assets * 1000:.0f} ms, "
              f"the Library's {library * 1000:.0f} ms")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page()
            page.goto(srv.entry_url())
            page.wait_for_timeout(3000)
            page.evaluate("""() => { window.__counts = []; const was = taskCount;
                taskCount = n => { __counts.push([performance.now(), n]); return was(n); }; }""")
            for i in range(6):
                page.wait_for_timeout(650 * i + 500)
                t0 = page.evaluate("() => { __counts.length = 0; const t = performance.now(); apiPost('/api/verify', {}); return t; }")
                page.wait_for_timeout(7000)
                counts = page.evaluate("__counts")
                shown = next((t - t0 for t, c in counts if c > 0), None)
                ended = next((t - t0 for t, c in counts if c == 0 and shown is not None and t - t0 > shown), None)
                print("A one-second task: " + ("never seen running or done" if shown is None else
                                               f"seen running after {shown:.0f} ms, done after {ended:.0f} ms"))
            browser.close()
    except ImportError:
        print("(No Playwright here: the page's part isn't timed.)")
    srv.shutdown()
    srv.server_close()


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 400)
