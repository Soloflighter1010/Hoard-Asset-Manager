"""The website, served to the tests that open it in a browser (not tests themselves: unittest only collects test_*.py)."""
from __future__ import annotations

import functools
import http.server
import sys
import threading


class Files(http.server.SimpleHTTPRequestHandler):
    """A folder's files, without a line for each. The browser's connections stay open from one file to the next, as with
    Hoard's own server: a Windows runner now and then can't make another, and with a new one for every file, a page is
    missing one (check.yml, Ports enough for the tests). Without its style sheet the front page is 1648 pixels wide."""
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True   # (an answer goes out at once, not once the browser has confirmed its headers)

    def log_message(self, *args):
        pass


class Server(http.server.ThreadingHTTPServer):
    """As many connections may wait to be taken as with Hoard's own (the standard is 5: Windows refuses the next)."""
    request_queue_size = 32

    def handle_error(self, request, client_address):
        """A browser that leaves a page before all its files have come isn't a problem; anything else is shown."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


def serve(folder, files=Files) -> Server:
    """A folder, served until its shutdown() and server_close(): its pages are at http://127.0.0.1:{server_port}/."""
    srv = Server(("127.0.0.1", 0), functools.partial(files, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def not_come(page) -> list[str]:
    """What the page asks this computer for that never comes, and why, as it happens: a list for a test to look at, which
    would otherwise blame the page. What it stopped asking for itself (it was left) doesn't count."""
    gone: list[str] = []
    page.on("requestfailed", lambda r: gone.append(f"{r.method} {r.url}: {r.failure}")
            if r.url.startswith("http://127.0.0.1:") and "ERR_ABORTED" not in (r.failure or "") else None)
    return gone
