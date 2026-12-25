"""Security regression tests for Hoard and Hoard Downloader.

Run from the repository root:  python -m unittest discover -s tests -v

They need the packages in requirements.txt but no network, no store accounts and no browser, so they
run the same on any computer and in GitHub Actions. Each test names the review finding it guards.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import socket
import ssl
import sqlite3
import stat
import sys
import tempfile
import threading
import time
import unittest
from tests.isolation import IsolatedTestCase
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from hoard import browser, common, config, downloader, library, rules, safety, server, tags  # noqa: E402
downloader.RETRY_WAITS = (0.0, 0.0, 0.0)   # failed downloads are still tried again, without the wait


def reset_keys():
    """Start with no sealing key and no record of sealed files (as on a fresh install)."""
    import shutil
    from hoard import storage
    storage.close_all()
    shutil.rmtree(Path(os.environ["HOARD_DATA_DIR"]), ignore_errors=True)
    safety._integrity_key, safety._sealed_ids = None, None


WEB_SAFETY = (safety,)
SIGN_INS = (browser,)
class _Served:
    """A page as Hoard serves it (server.page_source: with what both pages share in its script), read like a file."""

    def __init__(self, name: str):
        self.name = name

    def read_bytes(self) -> bytes:
        from hoard import server
        return server.page_source(self.name)

    def read_text(self, encoding: str = "utf-8") -> str:
        return self.read_bytes().decode(encoding)


PAGES = (_Served("library.html"), _Served("downloads.html"))


def fake_addrinfo(*ips):
    """getaddrinfo results for the given addresses."""
    out = []
    for ip in ips:
        family = socket.AF_INET6 if ":" in ip else socket.AF_INET
        out.append((family, socket.SOCK_STREAM, 6, "", (ip, 443) if family == socket.AF_INET else (ip, 443, 0, 0)))
    return out


class OneCopy(IsolatedTestCase):
    """Every piece of security code exists exactly once, so a fix can never miss a copy."""

    def test_each_is_defined_once(self):
        import ast as _ast
        seen = {}
        for f in (REPO / "hoard").glob("*.py"):
            for n in _ast.parse(f.read_text("utf-8")).body:
                if isinstance(n, (_ast.FunctionDef, _ast.ClassDef)):
                    seen.setdefault(n.name, []).append(f.stem)
        for name in ("safe_url", "_connect_public", "fetch_public", "content_security_policy", "check_access",
                     "network_tls", "store_link", "seal", "check_seal", "write_file_safely", "read_json_file",
                     "clean_text", "safe_name", "rel_to_path", "launch_context", "sign_out", "check_saved_signin",
                     "TagStore", "clean_tag", "tag_key"):
            self.assertEqual(len(seen.get(name, [])), 1, f"{name} is defined in {seen.get(name)}")


class Links(IsolatedTestCase):
    """Store text and links are untrusted: only plain web addresses become links."""

    def test_only_http_links(self):
        for m in WEB_SAFETY:
            for bad in ("javascript:alert(1)", "JaVaScRiPt:alert(1)", "file:///etc/passwd", "data:text/html,x",
                        "/relative", "", None, 42, "https://"):
                self.assertIsNone(m.safe_url(bad), (m.__name__, bad))
            self.assertEqual(m.safe_url("https://booth.pm/ja/items/1"), "https://booth.pm/ja/items/1")

    def test_pages_only_link_checked_addresses(self):
        for page in PAGES:
            html = page.read_text("utf-8")
            unchecked = re.findall(r'href="\$\{esc\((?!safeUrl|storeUrl)[^)]*\)\}"', html)
            self.assertEqual(unchecked, [], f"{page.name} builds links without safeUrl: {unchecked}")
            self.assertNotRegex(html, r'rel="noopener"(?! noreferrer)', f"{page.name}: links should use noopener noreferrer")

    def test_downloader_only_follows_store_links(self):
        self.assertTrue(downloader.store_url("https://booth.pm/downloadables/1", ["booth.pm"]))
        self.assertFalse(downloader.store_url("https://evil.example/downloadables/1", ["booth.pm"]))
        self.assertFalse(downloader.store_url("https://booth.pm.evil.example/x", ["booth.pm"]))
        self.assertFalse(downloader.store_url("javascript:alert(1)", ["payhip.com"]))


class PublicOnlyFetching(IsolatedTestCase):
    """H-01: server-side fetches only reach public addresses, with no gap for DNS rebinding."""

    def test_private_addresses_are_not_public(self):
        import ipaddress
        for m in WEB_SAFETY:
            for ip in ("127.0.0.1", "10.1.2.3", "192.168.1.1", "172.16.0.1", "169.254.169.254", "0.0.0.0",
                       "::1", "fc00::1", "fe80::1", "100.64.0.1", "224.0.0.1"):
                self.assertFalse(m._is_public(ipaddress.ip_address(ip)), (m.__name__, ip))
            self.assertTrue(m._is_public(ipaddress.ip_address("93.184.216.34")))

    def test_any_private_answer_blocks_the_host(self):
        for m in WEB_SAFETY:
            with mock.patch.object(m.socket, "getaddrinfo", return_value=fake_addrinfo("93.184.216.34", "10.0.0.5")):
                with self.assertRaises(PermissionError):
                    m._public_addresses("mixed.example", 443)

    def test_connection_uses_the_address_that_was_checked(self):
        """A rebinding name answers public first, then private. The connection must use the first answer."""
        for m in WEB_SAFETY:
            answers = [fake_addrinfo("93.184.216.34"), fake_addrinfo("127.0.0.1")]
            connected = []

            class FakeSocket:
                def __init__(self, *a, **k): pass
                def settimeout(self, t): pass
                def connect(self, addr): connected.append(addr[0])
                def close(self): pass

            with mock.patch.object(m.socket, "getaddrinfo", side_effect=lambda *a, **k: answers.pop(0)), \
                    mock.patch.object(m.socket, "socket", FakeSocket):
                m._connect_public("rebind.example", 443, 5)
            self.assertEqual(connected, ["93.184.216.34"], m.__name__)
            self.assertEqual(len(answers), 1, f"{m.__name__} looked the name up more than once")

    def test_refuses_this_computer_and_other_schemes(self):
        server = _test_server()
        try:
            for m in WEB_SAFETY:
                self.assertIsNone(m.fetch_public(f"http://127.0.0.1:{server.server_port}/x.png", {}, 1000), m.__name__)
                self.assertIsNone(m.fetch_public(f"http://localhost:{server.server_port}/x.png", {}, 1000), m.__name__)
                self.assertIsNone(m.fetch_public("file:///etc/hostname", {}, 1000), m.__name__)
        finally:
            server.shutdown()
            server.server_close()

    def test_certificates_are_checked_even_without_the_systems(self):
        """2.10's Mac app loaded no store pictures: its Python looked for the system's certificates where they were
        on the computer that built it, so every certificate failed (silently). Hoard now always trusts the certifi
        bundle too, and still checks every certificate and host name."""
        import ssl
        bare = lambda *a, **k: ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)   # a Python that finds no certificates
        # Managed runtimes can inject their own CA into every context. Hoard must
        # still add the public authorities, without weakening verification.
        initial_authorities = bare().cert_store_stats()["x509_ca"]
        with mock.patch.object(safety, "_TLS", None), mock.patch.object(safety.ssl, "create_default_context", bare):
            context = safety.tls_context()
        self.assertGreater(context.cert_store_stats()["x509_ca"], 50, "the usual authorities, from certifi")
        self.assertGreater(context.cert_store_stats()["x509_ca"], initial_authorities)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_a_picture_that_cant_be_fetched_says_why_once(self):
        import contextlib
        import io
        out = io.StringIO()
        failing = mock.Mock(side_effect=urllib.error.URLError(ssl.SSLCertVerificationError("certificate verify failed")))
        with mock.patch.object(safety, "_FETCH_FAILURES", set()), contextlib.redirect_stdout(out), \
                mock.patch.object(safety.urllib.request.OpenerDirector, "open", failing):
            for _ in range(3):
                self.assertIsNone(safety.fetch_public("https://images.example/a.png", {}, 1000))
        self.assertEqual(out.getvalue().count("Couldn't fetch a store picture"), 1)
        self.assertIn("certificate verify failed", out.getvalue())

    def test_redirects_to_other_schemes_are_refused(self):
        for m in WEB_SAFETY:
            with self.assertRaises(urllib.error.URLError):
                m._PublicRedirects().redirect_request(urllib.request.Request("https://a.example/"), None, 302, "Found",
                                                      {}, "file:///etc/passwd")

    def test_force_stop_cuts_a_quiet_connection(self):
        """Issue #201: a store that sends part of a file and goes quiet kept a task waiting until its connection timed
        out. Force stop cuts the connections its lane opened, so the wait ends at once."""
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        self.addCleanup(listener.close)
        held = []

        def serve():   # half a picture, then nothing
            conn, _ = listener.accept()
            held.append(conn)
            conn.recv(4096)
            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: image/png\r\nContent-Length: 100000\r\n\r\n\x89PNG")
        threading.Thread(target=serve, daemon=True).start()
        self.addCleanup(lambda: [c.close() for c in held])
        here = [(socket.AF_INET, ("127.0.0.1", listener.getsockname()[1]))]
        got = []
        with mock.patch.object(safety, "_public_addresses", lambda host, port: here):
            def read():   # as a job's own thread does (jobs.py sets its lane)
                common.set_lane("main")
                got.append(safety.fetch_public("http://quiet.example/a.png", {}, 1 << 20, timeout=30))
            reader = threading.Thread(target=read)
            reader.start()
            for _ in range(200):
                if held and safety._open_connections.get("main"):
                    break
                time.sleep(0.02)
            started = time.monotonic()
            self.assertGreaterEqual(safety.cut_connections("main"), 1)
            reader.join(5)
        self.assertFalse(reader.is_alive(), "still waiting on the quiet store")
        self.assertLess(time.monotonic() - started, 3)
        self.assertEqual(got, [None])

    def test_only_a_jobs_connections_are_cut(self):
        """A connection opened by anything but a job (a page's request, the update's download, a picture fetched in
        the background) isn't noted, so Force stop on the main lane can't cut it."""
        class Conn:
            sock = None
        theirs, a_jobs = Conn(), Conn()

        def job():
            common.set_lane("main")
            safety.note_connection(a_jobs)
        for t in (threading.Thread(target=safety.note_connection, args=(theirs,)), threading.Thread(target=job)):
            t.start()
            t.join()
        noted = safety._open_connections.get("main", ())
        self.assertNotIn(theirs, noted)
        self.assertIn(a_jobs, noted)
        safety.cut_connections("main")

    def test_kept_to_its_sites_when_given_them(self):
        """A photo site's page is read from that site only: not a link elsewhere, and not after a redirect elsewhere."""
        for m in WEB_SAFETY:
            follow = m._PublicRedirects(("imgur.com", "www.imgur.com"))
            ask = urllib.request.Request("https://imgur.com/a")
            self.assertIsNotNone(follow.redirect_request(ask, None, 302, "Found", {}, "https://www.imgur.com/a"))
            for elsewhere in ("https://evil.example/a", "http://imgur.com/a", "https://imgur.com.evil.example/a"):
                with self.assertRaises(urllib.error.URLError, msg=elsewhere):
                    follow.redirect_request(ask, None, 302, "Found", {}, elsewhere)
            opened = mock.Mock()
            with mock.patch.object(m.urllib.request.OpenerDirector, "open", opened):
                self.assertIsNone(m.fetch_public("https://evil.example/a", {}, 1000, hosts=("imgur.com",)))
                self.assertIsNone(m.fetch_public("http://imgur.com/a", {}, 1000, hosts=("imgur.com",)))
            opened.assert_not_called()


class KeptOpen(IsolatedTestCase):
    """PublicPages: a store's products' pages one after another over one connection (kept open between them) and
    compressed, with fetch_public's checks: only the hosts given, by https, each connection to a checked address."""

    def setUp(self):
        import gzip
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        self.connections, self.asked = [], []
        test = self
        page = b"<html>" + b"a product's page " * 2000 + b"</html>"

        class Store(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def setup(self):
                super().setup()
                test.connections.append(self.client_address)

            def log_message(self, *a):
                pass

            def send(self, code, body=b"", **headers):
                self.send_response(code)
                for k, v in {"Content-Length": str(len(body)), "Content-Type": "text/html", **headers}.items():
                    self.send_header(k.replace("_", "-"), v)
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                test.asked.append((self.path, self.headers.get("Accept-Encoding"), self.headers.get("Cookie")))
                if self.path.startswith("/page"):
                    zipped = "gzip" in (self.headers.get("Accept-Encoding") or "")
                    self.send(200, gzip.compress(page) if zipped else page, **({"Content_Encoding": "gzip"} if zipped else {}))
                elif self.path == "/moved":
                    self.send(302, b"moved", Location="/page/2")
                elif self.path == "/away":
                    self.send(302, b"moved", Location="https://evil.example/page")
                elif self.path == "/big":
                    self.send(200, b"x" * 5000)
                elif self.path == "/bomb":   # (small as sent, huge once unpacked)
                    self.send(200, gzip.compress(b"\0" * (10 << 20)), Content_Encoding="gzip")
                elif self.path == "/short":   # (says more than it sends, then closes)
                    self.send_response(200)
                    self.send_header("Content-Length", "1000")
                    self.end_headers()
                    self.wfile.write(b"cut")
                    self.close_connection = True
                else:
                    self.send(404, b"gone")
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Store)
        self.server.handle_error = lambda request, address: None   # (a connection the test closes on purpose)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        port = self.server.server_port
        made = []

        def connection(host, port_, timeout=None, context=None):   # (the test's store, on this computer, over plain HTTP)
            made.append(host)
            return http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
        self.made = made
        patch = mock.patch.object(safety, "_PublicHTTPSConnection", connection)
        patch.start()
        self.addCleanup(patch.stop)
        self.page = page

    def test_one_connection_many_pages(self):
        with safety.PublicPages({"User-Agent": "Hoard"}, 1 << 20) as pages:
            for n in range(5):
                self.assertEqual(pages(f"https://shop.example/page/{n}", ("shop.example",)), (self.page, "text/html"), "unpacked")
            self.assertIsNone(pages("https://shop.example/missing", ("shop.example",)), "gone")
            self.assertEqual(pages("https://shop.example/moved", ("shop.example",))[0], self.page, "sent on, on the same site")
        self.assertEqual(len(self.connections), 1, "one connection for all of them")
        self.assertEqual({a[1] for a in self.asked}, {"gzip"}, "asked for them compressed")
        self.assertEqual({a[2] for a in self.asked}, {None}, "and sent no sign-in")

    def test_what_it_refuses(self):
        with safety.PublicPages({}, 4096) as pages:
            for url, why in (("http://shop.example/page/1", "not https"), ("https://elsewhere.example/page/1", "another site"),
                             ("https://user:pw@shop.example/page/1", "an address with a sign-in in it"),
                             ("https://shop.example:8443/page/1", "another port"),
                             ("https://shop.example/away", "sent on to another site"),
                             ("https://shop.example/big", "bigger than it may be"),
                             ("https://shop.example/bomb", "bigger than it may be once unpacked"),
                             ("https://shop.example/short", "cut short")):
                self.assertIsNone(pages(url, ("shop.example",)), why)
            self.assertNotIn("evil.example", self.made, "never connected to the site it was sent on to")
            self.assertEqual(pages("https://shop.example/page/1", ("shop.example",)), None, "4 KB at most, unpacked too")
        with safety.PublicPages({}, 1 << 20) as pages:
            self.assertEqual(pages("https://shop.example/page/1", ("shop.example",))[0], self.page, "after all that, still reads")

    def test_a_connection_the_site_closed_is_made_again(self):
        with safety.PublicPages({}, 1 << 20) as pages:
            self.assertIsNotNone(pages("https://shop.example/page/1", ("shop.example",)))
            for conn in pages._conns.values():   # (the site closed it while it was kept)
                conn.sock.shutdown(socket.SHUT_RDWR)
            self.assertEqual(pages("https://shop.example/page/2", ("shop.example",))[0], self.page)
        self.assertEqual(len(self.connections), 2)

    def test_jinxxys_count_to_its_limit(self):
        from hoard import pace
        with mock.patch.object(pace, "sending") as sending, safety.PublicPages({}, 1 << 20) as pages:
            pages("https://jinxxy.com/page/1", ("jinxxy.com",))
        sending.assert_called_once_with("https://jinxxy.com/page/1")


class Pages(IsolatedTestCase):
    """The pages run only their own script, and nothing else from the server runs as a page."""

    def test_policy_allows_only_the_pages_own_script(self):
        for page in PAGES:
            body = page.read_bytes()
            csp = safety.content_security_policy(body)
            self.assertIn("script-src 'sha256-", csp)
            self.assertNotIn("unsafe-inline' https", csp)
            self.assertNotRegex(csp.split("script-src")[1].split(";")[0], "unsafe-inline")
            self.assertIn("frame-ancestors 'none'", csp)
            self.assertIn("font-src 'self'", csp)

    def test_scripts_run_in_strict_mode(self):
        """"use strict" only counts as a script's very first statement: code put above it (the splash, in 2.8.4's
        pages) quietly switched it off for the whole page."""
        for page in PAGES:
            (script,) = safety.inline_scripts(page.read_bytes())
            self.assertTrue(script.lstrip().startswith(b'"use strict";'), page.name)

    def test_every_request_carries_the_key(self):
        """S-01: the pages reach Hoard's server only through api() (the key in a header) and keyed() (images)."""
        for page in PAGES:
            script = safety.inline_scripts(page.read_bytes())[0].decode("utf-8")
            # The Save for Hoard bookmark's script is only text here: it runs in your own browser, on a Payhip shop,
            # where it reads that shop's own library pages and nothing else
            saver = re.search(r"const PAYHIP_SAVER = String\.raw`(.*?)`;", script, re.S)
            if saver:
                self.assertEqual(re.findall(r"\bfetch\(([^,)]*)", saver.group(1)), ["url"])
                self.assertIn("n.origin === location.origin", saver.group(1), "the next page only from the same shop")
                script = script.replace(saver.group(0), "")
            self.assertEqual(len(re.findall(r"\bfetch\(", script)), 2, f"{page.name}: api() and the one-time link only")
            self.assertIn(f'"{safety.ACCESS_HEADER}": ACCESS.key', script, page.name)
            self.assertNotRegex(script, r"""src=["'`]/(thumb|files)/""", f"{page.name}: an image without the key")

    def test_pages_have_no_inline_handlers_or_outside_resources(self):
        for page in PAGES:
            html = page.read_text("utf-8")
            scripts = safety.inline_scripts(page.read_bytes())
            markup = html
            for script in scripts:   # the markup around the one script
                markup = markup.replace(script.decode("utf-8"), "", 1)
            self.assertNotRegex(markup, r"\son[a-z]+=", f"{page.name}: inline event handler")
            self.assertEqual(len(scripts), 1, page.name)
            self.assertEqual(len(re.findall(r"(?i)<script\b", html)), 1, page.name)
            self.assertNotRegex(html, r'<(link|script)[^>]+(href|src)="https?://', f"{page.name} loads something from outside")

    def test_page_compressed_for_another_device(self):
        """The page is sent gzipped to another device that accepts it (a third of its 1.7 MB), with the policy of the
        page itself; never compressed on this computer, where sending it takes no time."""
        import gzip
        from hoard.api import settings as page_routes
        with tempfile.TemporaryDirectory() as tmp:
            srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp}, lan=False)
            try:
                def sent(client, accepts):
                    handler = server.Handler.__new__(server.Handler)
                    handler.server, handler.path, handler.client_address = srv, "/", (client, 50000)
                    handler.headers = {"Accept-Encoding": accepts} if accepts else {}
                    out = []
                    handler._send = lambda status, body, ctype, headers=None, page=None: out.append((body, headers or {}, page))
                    page_routes.get_page(handler, "/", None, {})
                    return out[0]
                plain, headers, _ = sent("127.0.0.1", "gzip, deflate")
                self.assertNotIn("Content-Encoding", headers)
                self.assertTrue(plain.startswith(b"<!DOCTYPE") or b"<html" in plain[:200])
                for accepts in ("", "br"):
                    self.assertNotIn("Content-Encoding", sent("192.168.1.20", accepts)[1])
                body, headers, page = sent("192.168.1.20", "gzip, deflate, br")
                self.assertEqual((headers["Content-Encoding"], headers["Vary"]), ("gzip", "Accept-Encoding"))
                self.assertEqual(gzip.decompress(body), page)
                self.assertEqual(page, plain, "the same page, compressed")
                self.assertLess(len(body), len(page) / 2)
                self.assertIs(sent("192.168.1.20", "gzip")[0], body, "compressed once for the page as built")
            finally:
                srv.server_close()

    def test_server_headers(self):
        with tempfile.TemporaryDirectory() as tmp:
            srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp}, lan=False)
            t = threading.Thread(target=srv.serve_forever, daemon=True)
            t.start()
            try:
                port = srv.server_port
                key = {safety.ACCESS_HEADER: srv.key}
                def get(path, headers=None, method="GET", body=None):
                    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                    c.request(method, path, body=body, headers=headers or {})
                    r = c.getresponse()
                    r.read()
                    return r
                page = get("/")
                self.assertIn("script-src 'sha256-", page.getheader("Content-Security-Policy"))
                self.assertEqual(page.getheader("X-Frame-Options"), "DENY")
                self.assertEqual(get("/api/assets", key).getheader("Content-Security-Policy"), "default-src 'none'; sandbox")
                self.assertEqual(get("/", {"Host": "evil.example"}).status, 403)              # DNS rebinding of the page
                self.assertEqual(get("/files/..%2F..%2Fetc%2Fpasswd", key).status, 404)       # path traversal
                self.assertEqual(get("/api/open", {"Content-Type": "application/x-www-form-urlencoded"},
                                     "POST", "path=x").status, 403)                            # cross-site form post
            finally:
                srv.shutdown()
                srv.server_close()


class NetworkMode(IsolatedTestCase):
    """H-02: sharing on the network needs HTTPS or an explicit statement that the network is encrypted."""

    def test_network_mode_needs_https_or_plain_http_opt_in(self):
        for m in WEB_SAFETY:
            self.assertIsNone(m.network_tls("127.0.0.1", None, None, False))
            with self.assertRaises(SystemExit):
                m.network_tls("0.0.0.0", None, None, False)
            self.assertIsNone(m.network_tls("0.0.0.0", None, None, True))

    def _access(self, m, *, key, path="/api/library", header=None, cookie=None, in_address=False):
        handler = mock.Mock()
        handler.headers = {"Host": "hoard.lan:8766", **({m.ACCESS_HEADER: header} if header is not None else {}),
                           **({"Cookie": cookie} if cookie else {})}
        handler.client_address = ("192.0.2.7", 50000)
        handler.path = path
        return m.check_access(handler, key, in_address=in_address)

    def test_other_devices_need_the_key(self):
        for m in WEB_SAFETY:
            self.assertFalse(self._access(m, key="s3cret"))
            self.assertFalse(self._access(m, key="s3cret", header="wrong"))
            self.assertFalse(self._access(m, key="s3cret", header="s3cre"))
            self.assertFalse(self._access(m, key="s3cret", header="s3crét"))   # not ASCII: refused, no error
            self.assertTrue(self._access(m, key="s3cret", header="s3cret"))
            self.assertFalse(self._access(m, key=None, header=""), "no key made: nothing gets in")

    def test_the_key_never_comes_from_a_cookie(self):
        """A browser sends a cookie for 127.0.0.1 to every program listening there, whatever its port."""
        for m in WEB_SAFETY:
            self.assertFalse(self._access(m, key="s3cret", cookie="hoard_key=s3cret"))

    def test_only_images_carry_the_key_in_their_address(self):
        for m in WEB_SAFETY:
            self.assertFalse(self._access(m, key="s3cret", path="/api/library?k=s3cret"))
            self.assertTrue(self._access(m, key="s3cret", path="/files/a.png?k=s3cret", in_address=True))
            self.assertFalse(self._access(m, key="s3cret", path="/files/a.png?k=wrong", in_address=True))


class LocalAccess(IsolatedTestCase):
    """S-01 (2.3.1 review): being on this computer isn't enough. Other programs, and other people's accounts on a
    shared computer, can reach 127.0.0.1 too, so every request for data, images or an action needs this run's
    access key. Without it, nothing can read your library or, say, point Hoard's downloads folder elsewhere."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        Path(self.tmp.name, "a.png").write_bytes(b"\x89PNG\r\n\x1a\n")
        self.srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": self.tmp.name}, lan=False)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.tmp.cleanup()

    def call(self, method, path, body=None, key=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=10)
        c.request(method, path, body=json.dumps(body) if body is not None else None,
                  headers={**({"Content-Type": "application/json"} if body is not None else {}),
                           **({safety.ACCESS_HEADER: key} if key else {}), **(headers or {})})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, data

    def test_data_needs_the_key(self):
        for path in ("/api/library", "/api/assets", "/api/settings", "/api/status", "/api/setup"):
            self.assertEqual(self.call("GET", path)[0], 401, path)
            self.assertEqual(self.call("GET", path, key="wrong")[0], 401, path)
            self.assertEqual(self.call("GET", path, key=self.srv.key)[0], 200, path)

    def test_actions_need_the_key(self):
        root = self.srv.cfg["root"]
        self.assertEqual(self.call("POST", "/api/settings", {"root": str(Path(self.tmp.name, "elsewhere"))})[0], 401)
        self.assertEqual(self.srv.cfg["root"], root, "the downloads folder stays where it was")
        for path in ("/api/sync", "/api/logout", "/api/tags", "/api/open", "/api/quit", "/api/unlock"):
            self.assertEqual(self.call("POST", path, {})[0], 401, path)
        self.assertEqual(self.call("POST", "/api/cancel", {}, key=self.srv.key)[0], 200)

    def test_a_refusal_reads_what_was_sent_first(self):
        """Windows resets a connection closed with bytes it hasn't read, and the answer can be lost on the way
        (WinError 10053): a refused action reads its small body first, and leaves a large one unread."""
        import io
        h = server.Handler.__new__(server.Handler)
        for length, read in ((2, 2), (64 * 1024, 64 * 1024), (64 * 1024 + 1, 0)):
            h.headers, h.rfile = {"Content-Length": str(length)}, io.BytesIO(b"x" * length)
            h._drop_body()
            self.assertEqual(h.rfile.tell(), read, length)
        self.assertEqual(self.call("POST", "/api/quit", {"x": "y" * 2000})[0], 401, "and answers")

    def test_one_connection_answers_many_requests(self):
        """A page's requests share their connections (HTTP/1.1 keep-alive): on Windows each closed one held on to its
        port for minutes, and a page that asks often ran out of them (ERR_NO_BUFFER_SPACE, a change lost with it)."""
        key = {safety.ACCESS_HEADER: self.srv.key}
        c = http.client.HTTPConnection("127.0.0.1", self.srv.server_port, timeout=10)
        try:
            ports = set()
            for method, path, body in (("GET", "/api/status", None), ("POST", "/api/cancel", b"{}"),
                                       ("POST", "/api/quit", b'{"x": 1}'), ("GET", "/api/status", None)):
                headers = {**({"Content-Type": "application/json"} if body else {}), **({} if path == "/api/quit" else key)}
                c.request(method, path, body=body, headers=headers)
                r = c.getresponse()
                r.read()
                self.assertEqual((r.status, r.version), (401 if path == "/api/quit" else 200, 11), path)
                self.assertFalse(r.will_close, path)
                ports.add(c.sock.getsockname()[1])
            self.assertEqual(len(ports), 1, "the same connection each time, a refusal's included")
            # (and with no wait between a reply's headers and its body: Nagle's algorithm held each ~40 ms on Linux)
            self.assertTrue(server.Handler.disable_nagle_algorithm)
            # A reply sent before its request's body was read closes the connection, so what's left of the body is
            # never read as the next request
            c.putrequest("POST", "/api/quit")
            c.putheader("Content-Type", "application/json")
            c.putheader("Content-Length", str(64 * 1024 + 1))
            c.endheaders()
            r = c.getresponse()
            r.read()
            self.assertEqual(r.status, 401)
            self.assertEqual(r.getheader("Connection"), "close")
            self.assertTrue(r.will_close)
        finally:
            c.close()
        h = server.Handler.__new__(server.Handler)
        for headers, read, closes in (({}, False, False), ({"Content-Length": "2"}, True, False),
                                      ({"Content-Length": "2"}, False, True), ({"Content-Length": "-1"}, False, True),
                                      ({"Content-Length": "x"}, False, True), ({"Transfer-Encoding": "chunked"}, False, True)):
            h.headers, h._body_read, h.close_connection = headers, read, False
            with mock.patch.object(h, "send_response"), mock.patch.object(h, "send_header") as sent, \
                    mock.patch.object(h, "end_headers"), mock.patch.object(h, "wfile", create=True):
                h._send(200, b"", "text/plain")
            self.assertEqual((h.close_connection, mock.call("Connection", "close") in sent.call_args_list),
                             (closes, closes), headers)

    def test_not_from_a_cookie_or_the_address(self):
        """A browser sends a cookie for 127.0.0.1 to every port there, and addresses end up in histories."""
        self.assertEqual(self.call("GET", "/api/settings", headers={"Cookie": f"hoard_key={self.srv.key}"})[0], 401)
        self.assertEqual(self.call("GET", f"/api/settings?k={self.srv.key}")[0], 401)
        self.assertEqual(self.call("GET", f"/api/settings?key={self.srv.key}")[0], 401)

    def test_images_carry_the_key_in_their_address(self):
        self.assertEqual(self.call("GET", "/files/a.png")[0], 401)
        self.assertEqual(self.call("GET", "/files/a.png?k=wrong")[0], 401)
        self.assertEqual(self.call("GET", f"/files/a.png?k={self.srv.key}")[0], 200)
        self.assertEqual(self.call("GET", "/thumb/booth%3A1")[0], 401)
        self.assertEqual(self.call("GET", f"/thumb/booth%3A1?k={self.srv.key}")[0], 404)

    def test_pages_and_fonts_hold_nothing_private(self):
        for path in ("/", "/downloads", "/fonts/DelaGothicOne-Regular.woff2"):
            self.assertEqual(self.call("GET", path)[0], 200, path)

    def test_one_time_links(self):
        link = self.srv.entry_url()
        self.assertTrue(link.startswith(self.srv.url + "#enter="), link)
        self.assertNotIn(self.srv.key, link, "the key itself never appears in a link Hoard opens")
        token = link.split("#enter=", 1)[1]
        status, data = self.call("POST", "/api/enter", {"token": token})
        self.assertEqual((status, json.loads(data)["key"]), (200, self.srv.key))
        self.assertEqual(self.call("POST", "/api/enter", {"token": token})[0], 403, "each link works once")
        for bad in ({"token": "guess"}, {"token": ""}, {"token": 7}, {}):
            self.assertEqual(self.call("POST", "/api/enter", bad)[0], 403, bad)
        old = self.srv.entry_url().split("#enter=", 1)[1]
        self.srv._entries[old] = time.time() - 1   # as if it had waited longer than ENTRY_SECONDS
        self.assertEqual(self.call("POST", "/api/enter", {"token": old})[0], 403, "an unused link runs out")

    def test_a_new_key_each_start(self):
        other = server.AppServer(("127.0.0.1", 0), config.load_config(), lan=False)
        try:
            self.assertNotEqual(other.key, self.srv.key)
            self.assertGreaterEqual(len(self.srv.key), 43)   # 32 random bytes
        finally:
            other.server_close()


class Thumbnails(IsolatedTestCase):
    """H-07: only raster images are kept; SVG is never fetched into the cache or served."""

    def test_svg_is_refused_and_old_svg_is_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = mock.Mock()
            lib.thumbnail_for.return_value = ("https://img.example/a.svg", "https://booth.pm/")
            with mock.patch.object(library, "THUMB_DIR", Path(tmp)), \
                    mock.patch.object(library, "fetch_public", return_value=(b"<svg onload=alert(1)/>", "image/svg+xml")):
                self.assertIsNone(library.fetch_thumbnail("booth:1", lib))
            with mock.patch.object(library, "THUMB_DIR", Path(tmp)), \
                    mock.patch.object(library, "fetch_public", return_value=(b"\x89PNG....", "image/png")):
                self.assertEqual(library.fetch_thumbnail("booth:1", lib)[1], "image/png")
            import hashlib
            old = Path(tmp) / (hashlib.sha1(b"https://img.example/b.svg").hexdigest() + ".svg")
            old.write_text("<svg/>")
            lib.thumbnail_for.return_value = ("https://img.example/b.svg", "https://booth.pm/")
            with mock.patch.object(library, "THUMB_DIR", Path(tmp)), mock.patch.object(library, "fetch_public", return_value=None):
                self.assertIsNone(library.fetch_thumbnail("booth:2", lib))
            self.assertFalse(old.exists())


class SignIns(IsolatedTestCase):
    """CRED-01, CRED-03, CRED-06: sign-ins are per store, protected, locked and verifiably removed."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg = {"profile_dir": str(Path(self.tmp.name) / "sign-ins")}

    def tearDown(self):
        self.tmp.cleanup()

    def test_each_store_has_its_own_folder(self):
        for m in SIGN_INS:
            dirs = {m.profile_dir(self.cfg, s) for s in m.STORE_SITES}
            self.assertEqual(len(dirs), len(m.STORE_SITES))
            self.assertEqual(m.signins_root({"profile_dir": ".browser-profile"}), m.app_data_dir() / "sign-ins")

    @unittest.skipUnless(os.name == "posix", "folder modes are a Linux and macOS feature")
    def test_folders_are_private(self):
        for m in SIGN_INS:
            target = m.profile_dir(self.cfg, "booth")
            m._lock_down(target)
            self.assertEqual(stat.S_IMODE(target.stat().st_mode), 0o700)

    def test_one_program_at_a_time(self):
        for m in SIGN_INS:
            target = m.profile_dir(self.cfg, "gumroad")
            first, other, again = (m.ProfileLock(target), m.ProfileLock(m.profile_dir(self.cfg, "booth")),
                                   m.ProfileLock(target))
            first.acquire()
            try:
                with self.assertRaises(m.ProfileBusy):
                    m.ProfileLock(target).acquire()
                other.acquire()  # another store is independent
            finally:
                first.release()
                other.release()
            again.acquire()      # free again once released
            again.release()

    def test_linux_without_keyring_refuses_to_save(self):
        for m in SIGN_INS:
            with mock.patch.object(m.sys, "platform", "linux"), mock.patch.object(m, "linux_keyring", return_value=None):
                with self.assertRaises(m.SigninsUnprotected):
                    m._launch(None, self.cfg, m.profile_dir(self.cfg, "booth"), True)
                self.assertIn("not saved", m.signin_protection(self.cfg))

    def test_the_same_browser_with_and_without_a_window(self):
        """Issue #33: with no window, Playwright starts its "headless shell" unless a channel is named, and on a Mac
        that program always uses a stand-in for the Keychain (headless/app/headless_shell.cc appends
        --use-mock-keychain), so it couldn't read sign-ins saved from the sign-in window. Hoard names the channel
        every time, Hoard's own browser ("chromium") included, and keeps the switches that weaken the key off."""
        class Chromium:
            def __init__(self):
                self.calls = []

            def launch_persistent_context(self, **kwargs):
                self.calls.append(kwargs)
                return kwargs

        for m in SIGN_INS:
            fake = type("P", (), {"chromium": Chromium()})()
            with mock.patch.object(m.sys, "platform", "darwin"), mock.patch.object(m, "use_channel", return_value="chromium"):
                for headless in (False, True):
                    m._launch(fake, self.cfg, m.profile_dir(self.cfg, "booth"), headless)
            with mock.patch.object(m.sys, "platform", "win32"), mock.patch.object(m, "use_channel", return_value="msedge"):
                m._launch(fake, self.cfg, m.profile_dir(self.cfg, "booth"), True)
            window, background, edge = fake.chromium.calls
            self.assertEqual(window["channel"], "chromium")
            self.assertEqual(background["channel"], "chromium", "the same Chromium, not the headless shell")
            self.assertTrue(background["headless"])
            self.assertEqual(edge["channel"], "msedge")
            for call in fake.chromium.calls:
                self.assertEqual(call["ignore_default_args"], m.WEAK_KEY_SWITCHES)

    @unittest.skipUnless(sys.platform.startswith("linux") and Path("/proc/self/exe").exists(), "reads /proc")
    def test_no_window_still_runs_the_full_chromium(self):
        """The real thing: the program Hoard's headless browser runs is Playwright's Chromium, the one its sign-in
        window uses, and not chrome-headless-shell."""
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                full = p.chromium.executable_path
                if not Path(full).is_file():
                    self.skipTest("Playwright's Chromium isn't installed")
                cfg = {**self.cfg, "browser_channel": "chromium", "allow_unprotected_signins": True}
                profile = browser.profile_dir(cfg, "booth")
                with mock.patch.object(browser, "linux_keyring", return_value=None):
                    ctx = browser._launch(p, cfg, profile, True)
                try:
                    running = set()
                    for pid in filter(str.isdigit, os.listdir("/proc")):
                        try:
                            args = Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0")
                            if any(str(profile).encode() in a for a in args) and not any(a.startswith(b"--type=") for a in args):
                                running.add(os.path.realpath(f"/proc/{pid}/exe"))
                        except OSError:
                            continue
                finally:
                    ctx.close()
        except ImportError:
            self.skipTest("Playwright isn't installed")
        self.assertEqual(running, {os.path.realpath(full)})

    def _cookie_db(self, profile, values):
        db = profile / "Default" / "Network" / "Cookies"
        db.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(db)
        con.execute("CREATE TABLE cookies (host_key TEXT, encrypted_value BLOB, value TEXT)")
        con.executemany("INSERT INTO cookies VALUES (?, ?, ?)", values)
        con.commit()
        con.close()

    def test_unprotected_cookies_are_detected_and_deleted(self):
        for m in SIGN_INS:
            target = m.profile_dir(self.cfg, "booth")
            self._cookie_db(target, [(".booth.pm", b"v10fixedkey", ""), (".booth.pm", b"v11keyring", "")])
            with mock.patch.object(m.sys, "platform", "linux"):
                self.assertEqual(m.unprotected_cookie_count(target), 1)
                with self.assertRaises(m.SigninsUnprotected):
                    m.check_saved_signin(self.cfg, "booth")
            self.assertFalse(target.exists(), "an unprotected sign-in must not be kept")

    def test_sign_out_deletes_and_reports(self):
        for m in SIGN_INS:
            target = m.profile_dir(self.cfg, "jinxxy")
            self._cookie_db(target, [(".jinxxy.com", b"v11a", ""), (".jinxxy.com", b"v11b", "")])
            with mock.patch.object(m, "_end_store_session", return_value=False):
                said = m.sign_out(None, self.cfg, "jinxxy", online=True)
            self.assertFalse(target.exists())
            self.assertIn("2 cookies", said)
            self.assertIn("sign out on its website", said)
            self.assertIn("no saved sign-in", m.sign_out(None, self.cfg, "jinxxy", online=True))


class GumroadCookie(IsolatedTestCase):
    """H-03 / CRED-02: a copied Gumroad session cookie is never read from files or the environment."""

    def test_config_and_environment_cookies_are_ignored(self):
        self.assertNotIn("session_cookie", config.DEFAULT_CONFIG["gumroad"])
        cfg = json.loads(json.dumps(config.DEFAULT_CONFIG))
        cfg["gumroad"]["session_cookie"] = "stolen-looking-value"
        with mock.patch.dict(os.environ, {"HOARD_GUMROAD_SESSION": "another"}), \
                mock.patch.object(downloader, "browser_cookies", return_value=([], "UA")) as from_browser:
            with self.assertRaises(common.NotLoggedIn):
                downloader.gumroad_session(cfg)
        from_browser.assert_called_once()


class Files(IsolatedTestCase):
    """Names from stores can't escape the download folder or hit reserved Windows names."""

    def test_safe_names(self):
        for bad in ("..", "../..", "a/b\\c", "CON", "nul.txt", "a:b*c?d", " .hidden. "):
            name = safety.safe_name(bad)
            self.assertNotIn("/", name)
            self.assertNotIn("\\", name)
            self.assertNotIn("..", name.strip("_"))
            self.assertNotEqual(name.split(".")[0].upper(), "CON")

    def test_every_reserved_windows_name_is_made_safe(self):
        for bad in ("CON .txt", "con . zip", "COM\u00b9", "lpt\u00b3.zip", "CONIN$", "conout$.log", "LPT9 .unitypackage"):
            self.assertTrue(safety.safe_name(bad).startswith("_"), bad)
        # cutting a long name short can't leave one either
        self.assertEqual(safety.safe_name("NUL" + " x" * 100 + ".zip", 7), "_NU.zip")
        for fine in ("CONSOLE.txt", "COM10", "Auxiliary hat.zip"):
            self.assertEqual(safety.safe_name(fine), fine)

    def test_long_japanese_and_korean_names_fit_the_file_system(self):
        # ext4 and APFS take 255 bytes, and a Japanese or Korean character is 3 of them
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(rules, "NAME_IN_UTF16", False):
            for long, ext in (("【VRChat想定】オリジナル3Dモデル用パーカー" * 8 + ".unitypackage", ".unitypackage"),
                              ("한국어 의상 " * 40 + ".zip", ".zip"), ("パーカー" * 60, ""), ("\U0001f98a" * 100 + ".png", ".png")):
                name = safety.safe_name(long, 150)
                self.assertLessEqual(len(name.encode("utf-8")), 245, name)
                self.assertTrue(name.endswith(ext), name)
                (Path(tmp) / (name + ".part-info")).write_bytes(b"")   # (what a download writes beside it)
            # a name that already fits is left as it was, so a file already downloaded is still found by it
            fits = "【VRChat想定】パーカー Ver1.2.unitypackage"
            self.assertEqual(safety.safe_name(fits, 150), fits)
            self.assertEqual(safety.safe_name("パーカー" * 20), "パーカー" * 20)   # (a folder: 240 bytes)
            self.assertEqual(safety.safe_name("x" * 200 + ".zip", 150), "x" * 146 + ".zip")
        with mock.patch.object(rules, "NAME_IN_UTF16", True):   # Windows counts characters, so its names are unchanged
            self.assertEqual(safety.safe_name("パーカー" * 60 + ".zip", 150), "パーカー" * 36 + "パー.zip")

    def test_downloads_browser_stays_inside_the_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for attempt in ("../../etc/passwd", "..\\..\\windows\\win.ini", "/etc/passwd", "a/../../b"):
                joined = safety.safe_join(root, attempt)
                self.assertTrue(joined is None or joined == root or root in joined.parents, attempt)


class Tags(IsolatedTestCase):
    """Tag names are cleaned, and two programs saving at once lose nothing."""

    def test_clean_tag(self):
        self.assertEqual(tags.clean_tag("  #Rusk, Outfits  "), "rusk outfits")
        self.assertEqual(len(tags.clean_tag("x" * 100)), 40)

    def test_concurrent_saves(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = tags.TagStore(Path(tmp) / "tags.json")
            def work(n):
                for i in range(25):
                    store.change({"action": "assign", "keys": [f"booth:item{n}x{i}"], "add": [f"t{n}"]})
            threads = [threading.Thread(target=work, args=(n,)) for n in range(4)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            self.assertEqual(len(store.load()["items"]), 100)


class Names(IsolatedTestCase):
    """File, folder and item names can't hide their real meaning or contents."""

    SPOOF = "Cute Hoodie\u202egpj.exe"   # shows as "Cute Hoodieexe.jpg" where the override is honoured

    def test_invisible_characters_never_reach_file_names(self):
        for bad in (self.SPOOF, "zero\u200bwidth", "bom\ufeffname", "private\ue000use"):
            name = safety.safe_name(bad)
            self.assertFalse(any(__import__("unicodedata").category(c)[0] == "C" for c in name), repr(name))
        self.assertEqual(safety.safe_name(self.SPOOF), "Cute Hoodiegpj.exe")
        self.assertEqual(safety.safe_name("【VRChat想定】パーカー"), "【VRChat想定】パーカー")

    def test_clean_text(self):
        for m in (safety,):
            self.assertEqual(m.clean_text("  A\u202eB\u200bC\x07D\n\tE  "), "AB C D E".replace("B C", "BC ") if False else "ABC D E")
            self.assertEqual(len(m.clean_text("x" * 1000, 300)), 300)
            self.assertEqual(m.clean_text(None), "")


class Paths(IsolatedTestCase):
    """Paths read from data files can never lead outside their folder."""

    def test_only_plain_relative_paths(self):
        for bad in ("../x", "a/../../b", "/etc/passwd", "C:/Windows", "a\\b", "a:stream", "a/./b", "a//b", " a", "",
                    None, 5, "a/\u202eb", "x" * 1001):
            self.assertFalse(safety.valid_rel(bad), repr(bad))
        for good in ("Kitsu Studio/Rusk Avatar Base", "Creator/Name (2)/sub/file.zip", "作者/パーカー"):
            self.assertTrue(safety.valid_rel(good), good)

    def test_rel_to_path_refuses_escapes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "downloads"
            (root / "Booth").mkdir(parents=True)
            with self.assertRaises(safety.UnsafePath):
                safety.rel_to_path(root, "../outside")
            self.assertEqual(safety.rel_to_path(root, "Booth/x"), root / "Booth" / "x")

    @unittest.skipUnless(hasattr(os, "symlink") and os.name == "posix", "needs symlinks")
    def test_rel_to_path_refuses_links_that_lead_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, outside = Path(tmp) / "downloads", Path(tmp) / "elsewhere"
            (root / "Booth").mkdir(parents=True)
            outside.mkdir()
            os.symlink(outside, root / "Booth" / "Trap")
            with self.assertRaises(safety.UnsafePath):
                safety.rel_to_path(root, "Booth/Trap/file.zip")


class DataFiles(IsolatedTestCase):
    """Manifests, the catalog, tags and the library list are read defensively and written safely."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "downloads"
        (self.root / "Booth" / "Good Creator" / "Good Item").mkdir(parents=True)
        (self.root / "Booth" / "Good Creator" / "Good Item" / "item.zip").write_bytes(b"zip")

    def tearDown(self):
        self.tmp.cleanup()

    def _tampered_manifest(self):
        good = {"folder": "Good Creator/Good Item", "name": "Good\u202eItem", "creator": "Good Creator",
                "url": "javascript:alert(1)", "files": {"f": {"path": "item.zip"}, "g": {"path": "../../evil.zip"}}}
        evil = {"folder": "../../../Startup", "name": "Evil", "creator": "X", "files": {"f": {"path": "a.exe"}}}
        (self.root / "Booth" / "_manifest.json").write_text(json.dumps({"assets": {"1": good, "2": evil, "3": "nonsense"}}))

    def test_tampered_manifest_is_cleaned(self):
        self._tampered_manifest()
        man = downloader.Manifest(self.root / "Booth")
        self.assertEqual(list(man.assets), ["1"])
        rec = man.assets["1"]
        self.assertEqual(rec["name"], "GoodItem")
        self.assertIsNone(rec["url"])
        self.assertEqual(list(rec["files"]), ["f"])

    def test_damaged_manifest_is_kept_aside(self):
        (self.root / "Booth" / "_manifest.json").write_text("{not json")
        man = downloader.Manifest(self.root / "Booth")
        self.assertEqual(man.assets, {})
        self.assertTrue(list((self.root / "Booth").glob("_manifest.damaged-*.json")))

    def test_catalog_keeps_its_promises(self):
        self._tampered_manifest()
        cfg = json.loads(json.dumps(config.DEFAULT_CONFIG))
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": self.tmp.name, "LOCALAPPDATA": self.tmp.name}):
            downloader.build_catalog(cfg, self.root)
        catalog = json.loads((self.root / "catalog.json").read_text("utf-8"))
        self.assertEqual((catalog["format"], catalog["version"]), ("hoard-catalog", 3))
        self.assertEqual(len(catalog["assets"]), 1)
        for entry in catalog["assets"]:
            self.assertEqual(downloader.validate_catalog_entry(entry), [])
        asset = json.loads((self.root / "Booth" / "Good Creator" / "Good Item" / "asset.json").read_text("utf-8"))
        self.assertEqual(asset["format"], "hoard-asset")
        self.assertFalse((Path(self.tmp.name) / "Startup").exists(), "nothing may be written outside the downloads")
        tags = json.loads((self.root / "tags.json").read_text("utf-8"))
        self.assertEqual(tags["format"], "hoard-tags")

    def test_validator_catches_broken_entries(self):
        bad = {"store": "Booth", "name": "A\u202eB", "creator": "C", "folder": "Booth/../x", "files": ["../y"],
               "url": "javascript:x", "tags": ["<b>"], "suggested_tags": []}
        self.assertGreaterEqual(len(downloader.validate_catalog_entry(bad)), 5)

    @unittest.skipUnless(hasattr(os, "symlink") and os.name == "posix", "needs symlinks")
    def test_writes_replace_planted_links(self):
        victim = Path(self.tmp.name) / "victim.txt"
        victim.write_text("keep me")
        link = self.root / "catalog.json"
        os.symlink(victim, link)
        safety.write_file_safely(link, "{}", self.root)
        self.assertEqual(victim.read_text(), "keep me")
        self.assertFalse(link.is_symlink())
        with self.assertRaises(PermissionError):
            safety.write_file_safely(Path(self.tmp.name) / "out.json", "{}", self.root)

    @unittest.skipUnless(hasattr(os, "symlink") and os.name == "posix", "needs symlinks")
    def test_partial_downloads_never_follow_links(self):
        victim = Path(self.tmp.name) / "victim.bin"
        victim.write_text("keep me")
        part = self.root / "file.zip.part"
        os.symlink(victim, part)
        safety.no_link(part)
        self.assertFalse(part.exists())
        self.assertEqual(victim.read_text(), "keep me")

    def test_oversized_and_deep_json_are_refused(self):
        big = Path(self.tmp.name) / "big.json"
        big.write_text("[" * 100000 + "]" * 100000)
        with self.assertRaises(safety.DataFileError):
            safety.read_json_file(big)
        with self.assertRaises(safety.DataFileError):
            safety.read_json_file(big, max_bytes=1000)

    def test_library_list_is_cleaned_and_damage_kept_aside(self):
        path = Path(self.tmp.name) / "library.json"
        path.write_text(json.dumps({"items": [
            {"store": "booth", "id": "1", "name": "Hood\u202eie", "url": "javascript:alert(1)", "files": [{"url": "file:///x"}]},
            {"store": "nowhere", "id": "2"}, "junk"], "stores": {"booth": {"count": "lots", "error": "x\u200by"}}}))
        lib = library.Library(path)
        self.assertEqual(len(lib.data["items"]), 1)
        self.assertEqual(lib.data["items"][0]["name"], "Hoodie")
        self.assertIsNone(lib.data["items"][0]["url"])
        self.assertEqual(lib.data["items"][0]["files"], [])
        self.assertEqual(lib.data["stores"]["booth"]["count"], 0)
        path.write_text("{damaged")
        self.assertEqual(library.Library(path).data["items"], [])
        self.assertTrue(list(Path(self.tmp.name).glob("library.damaged-*.json")))


class TagHardening(IsolatedTestCase):
    """Tags can't carry markup, invisible characters or object-breaking names, and tags.json is checked."""

    def test_tag_characters(self):
        for m in (tags,):
            self.assertEqual(m.clean_tag("<script>alert(1)</script>"), "script alert 1 script")
            self.assertEqual(m.clean_tag("rusk\u202efits"), "rusk fits")
            self.assertEqual(m.clean_tag("パーカー"), "パーカー")
            for name in ("__proto__", "constructor", "prototype", "__defineGetter__"):
                self.assertNotIn(m.clean_tag(name), m.TAG_RESERVED, name)
            self.assertEqual(m.clean_tag('a"b`c'), "a b c")

    def test_product_keys_must_be_real(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = tags.TagStore(Path(tmp) / "tags.json")
            for bad in ("booth:../../x", "evil:item", "booth:", "booth:<b>", "booth:a b"):
                with self.assertRaises(ValueError):
                    store.change({"action": "assign", "keys": [bad], "add": ["x"]})
            store.change({"action": "assign", "keys": [tags.tag_key("booth", "Rusk Avatar Base")], "add": ["x"]})
            self.assertEqual(len(store.load()["items"]), 1)
            self.assertTrue(tags.TAG_KEY_RX.match(tags.tag_key("booth", "♡♡♡")))

    def test_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = tags.TagStore(Path(tmp) / "tags.json")
            data = store.empty()
            data["tags"] = {f"tag{i}": {"match": None} for i in range(tags.TAG_LIMITS["tags"])}
            store._save(data)
            with self.assertRaises(ValueError):
                store.change({"action": "create", "name": "one too many"})
            with self.assertRaises(ValueError):
                store.change({"action": "assign", "keys": ["booth:a"] * (tags.TAG_LIMITS["keys_per_change"] + 1), "add": ["x"]})

    def test_tampered_file_is_cleaned(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tags.json"
            path.write_text(json.dumps({"tags": {"ok": {"match": "ok"}, "<b>": {}, "__proto__": {}, "bad\u202e": None,
                                                 "fine": "not a dict"},
                                        "items": {"booth:item": ["ok", "<b>", 5], "../x": ["ok"], "booth:y": "ok"},
                                        "excluded": [], "hidden": ["good", "<bad>", 7]}))
            data = tags.TagStore(path).load()
            for name in data["tags"]:
                self.assertEqual(tags.clean_tag(name), name)
                self.assertNotIn(name, tags.TAG_RESERVED)
            self.assertEqual(sorted(data["tags"]), ["b", "bad", "fine", "ok", "proto"])  # converted, never raw
            self.assertEqual(data["items"], {"booth:item": ["b", "ok"]})
            self.assertEqual(data["hidden"], ["good"])

    def test_old_tag_names_are_converted_not_lost(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tags.json"
            path.write_text(json.dumps({"tags": {"fox/dog": {"match": None}, "fox dog": {"match": "fox"}},
                                        "items": {"booth:a": ["fox/dog"], "booth:b": ["fox dog"]}}))
            data = tags.TagStore(path).load()
            self.assertEqual(data["tags"], {"fox dog": {"match": "fox"}})
            self.assertEqual(data["items"], {"booth:a": ["fox dog"], "booth:b": ["fox dog"]})

    def test_damaged_file_is_kept_not_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "tags.json"
            path.write_text("{this is damaged")
            store = tags.TagStore(path)
            store.change({"action": "create", "name": "new"})
            self.assertEqual(sorted(store.load()["tags"]), ["new"])
            aside = list(Path(tmp).glob("tags.damaged-*.json"))
            self.assertEqual(len(aside), 1)
            self.assertEqual(aside[0].read_text(), "{this is damaged")

    @unittest.skipUnless(os.name == "posix", "file modes are a Linux and macOS feature")
    def test_tags_file_is_private(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = tags.TagStore(Path(tmp) / "Hoard" / "tags.json")
            store.change({"action": "create", "name": "x"})
            self.assertEqual(stat.S_IMODE(store.path.stat().st_mode), 0o600)

    def test_requests_are_small_and_flat(self):
        with tempfile.TemporaryDirectory() as tmp:
            srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp}, lan=False)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                def post(body, claimed=None):
                    c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
                    c.putrequest("POST", "/api/tags")
                    c.putheader("Content-Type", "application/json")
                    c.putheader(safety.ACCESS_HEADER, srv.key)
                    c.putheader("Content-Length", str(claimed or len(body)))
                    c.endheaders(body)
                    r = c.getresponse(); r.read(); c.close()
                    return r.status
                self.assertEqual(post(b"{}", claimed=2 * 1024 * 1024), 413)  # refused from its size, unread
                self.assertEqual(post(b"[" * 50000 + b"]" * 50000), 400)
                self.assertEqual(post(b"[1, 2]"), 400)
            finally:
                srv.shutdown()
                srv.server_close()


class StoreLinks(IsolatedTestCase):
    """An edited record can't send you anywhere but the item's own store."""

    def test_rule(self):
        for m in (safety,):
            ok = [("booth", "https://booth.pm/ja/items/1"), ("Booth", "https://kitsu.booth.pm/items/2"),
                  ("gumroad", "https://app.gumroad.com/d/abc"), ("gumroad", "https://creator.gumroad.com/l/x"),
                  ("jinxxy", "https://jinxxy.com/creator/item"), ("payhip", "https://payhip.com/b/AbC1"),
                  ("itch", "https://kitsu.itch.io/paw-suit"), ("Itch", "https://kitsu.itch.io/paw-suit/download/AbC123xyz"),
                  ("itch", "https://itch.io/my-purchases")]
            bad = [("booth", "https://booth.pm.evil.example/"), ("booth", "https://evil.example/booth.pm"),
                   ("booth", "https://booth.pm@evil.example/"), ("booth", "http://booth.pm/items/1"),
                   ("booth", "https://b\u043e\u043eth.pm/"), ("booth", "https://xn--bth-ted.pm/"),
                   ("booth", "https://app.gumroad.com/d/x"), ("payhip", "https://payhip.com:8443/b/x"),
                   ("booth", "javascript:alert(1)"), ("nowhere", "https://booth.pm/"), ("booth", None),
                   ("itch", "https://itch.io.evil.example/"), ("itch", "https://evil-itch.io/"), ("itch", "https://img.itch.zone/x.png"),
                   ("itch", "https://kitsu.itch.io@evil.example/"), ("booth", "https://kitsu.itch.io/paw-suit")]
            for store, url in ok:
                self.assertEqual(m.store_link(store, url), url, (m.__name__, url))
            for store, url in bad:
                self.assertIsNone(m.store_link(store, url), (m.__name__, store, url))

    def test_pages_use_the_same_rule(self):
        for page in PAGES:
            html = page.read_text("utf-8")
            js = re.search(r"const STORE_SITES = (\{.*?\});", html).group(1)
            sites = json.loads(re.sub(r"(\w+):", r'"\1":', js))
            self.assertEqual({k: tuple(v) for k, v in sites.items()}, safety.STORE_LINK_SITES, page.name)
            for field in ("a.url", "a.download_url", "a.creator_url", "f.url"):
                for use in re.findall(r"href=\"\$\{esc\((\w+)\([^)]*" + re.escape(field) + r"\)\)\}", html):
                    self.assertEqual(use, "storeUrl", f"{page.name}: {field} must be checked with storeUrl")


class Seals(IsolatedTestCase):
    """Edits made by other programs are noticed, and their links aren't trusted."""

    def setUp(self):
        reset_keys()
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_states(self):
        for m in (safety,):
            reset_keys()
            path = self.dir / f"{m.__name__}.json"
            sealed = m.seal({"assets": {"1": {"url": "https://booth.pm/ja/items/1"}}})
            self.assertEqual(m.check_seal(sealed, path), "sealed")
            edited = json.loads(json.dumps(sealed))
            edited["assets"]["1"]["url"] = "https://booth.pm/ja/items/666"
            self.assertEqual(m.check_seal(edited, path), "changed")
            stripped = {k: v for k, v in sealed.items() if k != "integrity"}
            self.assertEqual(m.check_seal(stripped, path), "unsealed")   # never sealed there: an older version's file
            m.remember_sealed(path)
            self.assertEqual(m.check_seal(stripped, path), "changed")    # sealed there before: the seal was removed
            other = json.loads(json.dumps(sealed))
            other["integrity"]["key_id"] = "0" * 16
            self.assertEqual(m.check_seal(other, path), "foreign")

    def test_nothing_sealed_is_forgotten(self):
        """S-05 (2.3.1 review): the list of sealed files kept only its 20,000 alphabetically last entries, so any
        other could be dropped, and a seal later removed from that file would pass as an older version's file."""
        reset_keys()
        self.addCleanup(reset_keys)
        first = self.dir / "first.json"
        safety.remember_sealed(first)
        safety._sealed_file_ids().update(f"z{n:031x}" for n in range(20000))   # 20,000 more, all sorting after it
        safety.remember_sealed(self.dir / "latest.json")
        safety._sealed_ids = None   # read back from the file, as the next start would
        stripped = {"assets": {}}
        self.assertEqual(safety.check_seal(stripped, first), "changed", "still known as sealed: its seal was removed")

    def test_key_is_private_and_shared_by_the_tools(self):
        key = safety.integrity_key()
        self.assertEqual(safety.integrity_key(), key)
        self.assertEqual(safety.integrity_key(), key)
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE((Path(os.environ["HOARD_DATA_DIR"]) / "integrity.key").stat().st_mode), 0o600)

    def _download_folder(self):
        root = self.dir / "downloads"
        folder = root / "Booth" / "Kitsu Studio" / "Rusk"
        folder.mkdir(parents=True)
        (folder / "rusk.zip").write_bytes(b"zip")
        man = downloader.Manifest(root / "Booth")
        rec = man.record("111", "Kitsu Studio", "Rusk")
        rec.update(name="Rusk", creator="Kitsu Studio", url="https://booth.pm/ja/items/111")
        rec["files"]["f1"] = {"path": "rusk.zip", "size": 3}
        man.save()
        return root

    def test_a_tool_changing_a_manifest_link_is_caught(self):
        root = self._download_folder()
        path = root / "Booth" / "_manifest.json"
        data = json.loads(path.read_text("utf-8"))
        data["assets"]["111"]["url"] = "https://booth.pm/ja/items/666"   # same store, different page: only the seal notices
        path.write_text(json.dumps(data))
        cfg = json.loads(json.dumps(config.DEFAULT_CONFIG))
        self.assertEqual(downloader.cmd_verify(cfg, root), 1, "verify reports the change")
        self.assertEqual(downloader.cmd_verify(cfg, root), 0, "and settles it: records kept, links dropped, sealed again")
        man = downloader.Manifest(root / "Booth")
        self.assertIsNone(man.assets["111"]["url"], "a changed manifest's links must not be used")
        self.assertIn("rusk.zip", [f["path"] for f in man.assets["111"]["files"].values()], "records are kept")
        self.assertTrue(list((root / "Booth").glob("_manifest.changed-*.json")), "a copy is kept to look at")

    def test_a_changed_manifest_is_copied_once(self):
        """Opened again and again before a sync saves it (checks, moves, the Downloads page), a changed manifest was
        copied each time, without limit. One copy of each changed version is kept."""
        root = self._download_folder()
        path = root / "Booth" / "_manifest.json"
        data = json.loads(path.read_text("utf-8"))
        data["assets"]["111"]["url"] = "https://booth.pm/ja/items/666"
        path.write_text(json.dumps(data))
        for _ in range(3):
            downloader.Manifest(root / "Booth")
        self.assertEqual(len(list((root / "Booth").glob("_manifest.changed-*.json"))), 1)

    def test_older_unsealed_manifests_keep_only_store_links(self):
        root = self.dir / "downloads"
        (root / "Booth" / "A" / "B").mkdir(parents=True)
        (root / "Booth" / "_manifest.json").write_text(json.dumps({"assets": {
            "1": {"folder": "A/B", "name": "Good", "creator": "A", "url": "https://booth.pm/ja/items/1", "files": {}},
            "2": {"folder": "A/B", "name": "Phish", "creator": "A", "url": "https://booth-login.example/", "files": {}}}}))
        man = downloader.Manifest(root / "Booth")
        self.assertEqual(man.assets["1"]["url"], "https://booth.pm/ja/items/1")
        self.assertIsNone(man.assets["2"]["url"])

    def test_a_tool_changing_asset_json_is_caught_and_repaired(self):
        root = self._download_folder()
        cfg = json.loads(json.dumps(config.DEFAULT_CONFIG))
        downloader.build_catalog(cfg, root)
        asset_path = root / "Booth" / "Kitsu Studio" / "Rusk" / "asset.json"
        for name in ("catalog.json", "tags.json"):
            self.assertEqual(safety.check_seal(json.loads((root / name).read_text("utf-8"))), "sealed", name)
        asset = json.loads(asset_path.read_text("utf-8"))
        self.assertEqual(safety.check_seal(asset), "sealed")
        asset["url"] = "https://booth-login.example/"
        asset_path.write_text(json.dumps(asset))
        self.assertEqual(safety.check_seal(json.loads(asset_path.read_text("utf-8"))), "changed")
        self.assertEqual(downloader.cmd_verify(cfg, root), 1, "verify reports the change")
        repaired = json.loads(asset_path.read_text("utf-8"))
        self.assertEqual(repaired["url"], "https://booth.pm/ja/items/111")
        self.assertEqual(safety.check_seal(repaired), "sealed")
        self.assertEqual(downloader.cmd_verify(cfg, root), 0)

    def test_a_tool_changing_hoards_list_is_caught(self):
        path = self.dir / "library.json"
        lib = library.Library(path)
        lib.data["items"] = [library.item("booth", "1", name="Rusk", url="https://booth.pm/ja/items/1",
                                          download_url="https://accounts.booth.pm/orders/1", thumbnail="https://booth.pximg.net/x.jpg")]
        lib.data["stores"] = {"booth": {"count": 1}}
        lib.save()
        self.assertEqual(library.Library(path).data["items"][0]["url"], "https://booth.pm/ja/items/1")
        data = json.loads(path.read_text("utf-8"))
        data["items"][0]["download_url"] = "https://booth.pm/ja/items/666"
        path.write_text(json.dumps(data))
        reloaded = library.Library(path)
        item = reloaded.data["items"][0]
        self.assertEqual((item["url"], item["download_url"], item["thumbnail"]), (None, None, None))
        self.assertIn("changed by something other than Hoard", reloaded.data["stores"]["booth"]["error"])

    def test_hoard_drops_links_to_other_sites_even_in_old_lists(self):
        path = self.dir / "old-library.json"
        path.write_text(json.dumps({"items": [{"store": "booth", "id": "1", "name": "X",
                                               "url": "https://booth-login.example/", "download_url": "https://booth.pm/ja/items/1"}]}))
        item = library.Library(path).data["items"][0]
        self.assertIsNone(item["url"])
        self.assertEqual(item["download_url"], "https://booth.pm/ja/items/1")


class SupplyChain(IsolatedTestCase):
    """H-04, H-05, H-06: dependencies are locked with hashes, and workflow actions pinned to commits."""

    def test_requirements_are_locked(self):
        text = (REPO / "requirements.txt").read_text("utf-8")
        blocks = re.split(r"\n(?=[A-Za-z0-9_.-]+==)", text)
        pinned = [b for b in blocks if re.match(r"[A-Za-z0-9_.-]+==", b)]
        self.assertTrue(pinned)
        for block in pinned:
            self.assertIn("--hash=sha256:", block, f"{block.splitlines()[0]} has no hash")
        versions = dict(re.findall(r"^([A-Za-z0-9_.-]+)==([^\s\\]+)", text, re.M))
        self.assertGreaterEqual(tuple(int(x) for x in versions["requests"].split(".")[:3]), (2, 32, 4),
                                "requests below 2.32.4 has known vulnerabilities")

    def test_setup_checks_hashes(self):
        self.assertIn("--require-hashes", (REPO / "Setup.bat").read_text("utf-8"))
        self.assertIn("--require-hashes", (REPO / "setup.sh").read_text("utf-8"))

    def test_no_hidden_characters_in_the_project(self):
        """Invisible formatting characters can make code or text read differently from how it runs ("Trojan Source").
        Hoard's own files, its pages' scripts and Svelte parts, and the bundle built from npm's packages, which is what
        of them ships (hoard/web/ui.generated.js); not the packages as npm installed them (node_modules, from the lock
        file's hashes, as .venv is from pip's), whose own data has them: iconv-lite's Korean table, a soft hyphen."""
        import unicodedata
        found = []
        for path in REPO.rglob("*"):
            if (path.is_file() and path.suffix in (".py", ".html", ".md", ".yml", ".bat", ".sh", ".json", ".in", ".txt",
                                                    ".js", ".mjs", ".svelte", ".css")
                    and not {"dist", ".git", ".venv", "__pycache__", "node_modules"} & set(path.parts)):
                for n, line in enumerate(path.read_text("utf-8", errors="replace").splitlines(), 1):
                    found += [f"{path.relative_to(REPO)}:{n} U+{ord(c):04X}" for c in line if unicodedata.category(c) == "Cf"]
        self.assertEqual(found, [], "hidden characters found")

    def test_actions_are_pinned_to_commits(self):
        for wf in (REPO / ".github" / "workflows").glob("*.yml"):
            for ref in re.findall(r"uses:\s*(\S+)", wf.read_text("utf-8")):
                self.assertRegex(ref, r"@[0-9a-f]{40}$", f"{wf.name}: {ref} isn't pinned to a commit")


def _test_server():
    """A tiny local web server, to prove fetches refuse this computer."""
    import http.server as hs

    class H(hs.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.end_headers()
            self.wfile.write(b"\x89PNG")

        def log_message(self, *a):
            pass

    srv = hs.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


# ----------------------------------------------------------------------------- the 2.1.0 audit (H-01 to H-12)

import http.server  # noqa: E402

from hoard import downloads, egress  # noqa: E402


class _Hops(http.server.BaseHTTPRequestHandler):
    """A test server: /go?to=<address> redirects there; /file sends a file; every request is recorded."""
    seen: list = []

    def do_GET(self):
        type(self).seen.append((self.server.server_port, self.path, self.headers.get("Cookie")))
        if self.path.startswith("/go?to="):
            self.send_response(302)
            self.send_header("Location", safety.header_safe(urllib.parse.unquote(self.path[len("/go?to="):])))
            self.end_headers()
        else:
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", "4")
            self.end_headers()
            self.wfile.write(b"DATA")

    def log_message(self, *a):
        pass


def _hop_server():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Hops)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class Egress(IsolatedTestCase):
    """Every store download and request goes through one checked path (H-01, H-02, H-03)."""

    @classmethod
    def setUpClass(cls):
        cls.store, cls.other = _hop_server(), _hop_server()
        cls.store_origin = f"http://127.0.0.1:{cls.store.server_port}"

    @classmethod
    def tearDownClass(cls):
        for srv in (cls.store, cls.other):
            srv.shutdown()
            srv.server_close()

    def setUp(self):
        egress._TEST_ORIGINS.clear()
        egress._TEST_ORIGINS.add(self.store_origin)   # only the stand-in store itself; everything else is real
        _Hops.seen.clear()
        self.addCleanup(egress._TEST_ORIGINS.clear)
        self.dest = Path(tempfile.mkdtemp()) / "file.bin"

    def redirect(self, *targets):
        url = targets[-1]
        for hop in reversed(targets[:-1]):
            url = f"{hop}/go?to={urllib.parse.quote(url, safe='')}"
        return url

    def test_no_test_origins_in_normal_use(self):
        self.assertEqual(egress._TEST_ORIGINS - {self.store_origin}, set())
        egress._TEST_ORIGINS.clear()
        import importlib
        self.assertEqual(importlib.reload(egress)._TEST_ORIGINS, set())

    def test_redirects_to_this_computer_or_network_are_refused(self):
        other = self.other.server_port
        for target in (f"http://127.0.0.1:{other}/secret", f"https://127.0.0.1:{other}/secret", "https://localhost/secret",
                       "https://169.254.169.254/latest/meta-data/", "https://10.0.0.1/", "https://[::1]/", "https://192.168.1.1/",
                       "file:///etc/passwd", "ftp://example.com/x"):
            for chain in ((self.store_origin, target), (self.store_origin, self.store_origin, self.store_origin, target)):
                with self.subTest(target=target, hops=len(chain)):
                    _Hops.seen.clear()
                    with self.assertRaises(Exception):
                        egress.download(egress.session(), self.redirect(*chain), self.dest, ["127.0.0.1"])
                    self.assertFalse(self.dest.exists(), "nothing is written")
                    self.assertFalse([s for s in _Hops.seen if s[0] == other], "the refused address is never contacted")

    def test_store_cookies_never_leave_the_store(self):
        other_origin = f"http://localhost:{self.other.server_port}"
        egress._TEST_ORIGINS.add(other_origin)      # a stand-in "CDN" the store redirects to
        sess = egress.session()
        sess.cookies.set("store_session", "secret", domain="127.0.0.1", path="/")
        size = egress.download(sess, self.redirect(self.store_origin, f"{other_origin}/file"), self.dest, ["127.0.0.1"])
        self.assertEqual(size, 4)
        cookies = {port: cookie for port, _path, cookie in _Hops.seen}
        self.assertIn("store_session=secret", cookies[self.store.server_port] or "")
        self.assertIsNone(cookies[self.other.server_port], "the file host gets no cookies at all")

    def test_api_redirects_stay_on_the_store(self):
        other_origin = f"http://localhost:{self.other.server_port}"
        egress._TEST_ORIGINS.add(other_origin)
        with self.assertRaises(egress.UnsafeRequest):
            egress.get(egress.session(), self.redirect(self.store_origin, f"{other_origin}/api"), ["127.0.0.1"])

    def test_plain_http_and_credentials_are_refused(self):
        egress._TEST_ORIGINS.clear()
        for url in ("http://booth.pm/downloadables/1", "https://user:pw@booth.pm/x"):
            with self.assertRaises(egress.UnsafeRequest):
                egress.check_hop(url)
            with self.assertRaises(Exception):
                egress.session().get(url.replace("https://user:pw@", "http://"), timeout=5)
        self.assertFalse(downloader.store_url("http://booth.pm/downloadables/1", ["booth.pm"]), "store links are https only")
        self.assertTrue(downloader.store_url("https://booth.pm/downloadables/1", ["booth.pm"]))

    def test_no_other_way_out(self):
        """No module makes its own requests: only egress (store traffic) and safety.fetch_public (public images)."""
        for f in (REPO / "hoard").rglob("*.py"):
            if f.relative_to(REPO / "hoard").as_posix() in ("egress.py", "safety.py"):
                continue
            text = f.read_text("utf-8")
            if f.name == "app.py":   # Hoard talking to itself: one call, behind a check that it's this computer only
                self.assertEqual(text.count("urlopen("), 1)
                self.assertIn("if not re_local.match(url):", text)
                text = text.replace("urllib.request.urlopen(req, timeout=timeout)", "")
            self.assertNotRegex(text, r"requests\.(get|post|Session)\(|\bsess\.get\(|urlopen\(", f.name)
        from hoard import app
        for url in ("https://example.com/", "http://127.0.0.1.evil.example/", "http://localhost:80/", "file:///etc/passwd"):
            with self.assertRaises(ValueError):
                app.local_request(url)


FILE = bytes(range(256)) * 4   # 1024 bytes: any misplaced part shows


class _Ranges(http.server.BaseHTTPRequestHandler):
    """A test server for resumed downloads: /file sends `file`, answering a Range the way `mode` says."""
    file, mode, asked = FILE, "honest", []

    def do_GET(self):
        body, rng, mode = type(self).file, self.headers.get("Range"), type(self).mode
        type(self).asked.append(rng)
        if not rng:
            return self.reply(200, body)
        start = int(rng[len("bytes="):-1])
        whole = len(body)
        if start >= whole:
            return self.reply(416, b"", {} if mode == "416 without a size" else {"Content-Range": f"bytes */{whole}"})
        if mode == "the wrong part":
            start //= 2
        end = min(start + 100, whole) if mode == "a short part" else whole
        headers = {} if mode == "no Content-Range" else {"Content-Range": f"bytes {start}-{end - 1}/{whole}"}
        return self.reply(206, body[start:end], headers)

    def reply(self, status, body, headers=None):
        self.send_response(status)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class Resuming(IsolatedTestCase):
    """B-03 (2.3.1 review): a .part file left from last time is only added to with the part that follows it, and only
    counts as finished when the store says the file ends there. Otherwise the file starts again, rather than being
    joined from two different ones; and a file shorter than the store said is never put in place."""

    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Ranges)
        cls.srv.daemon_threads = True
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.origin = f"http://127.0.0.1:{cls.srv.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        egress._TEST_ORIGINS.clear()
        egress._TEST_ORIGINS.add(self.origin)
        self.addCleanup(egress._TEST_ORIGINS.clear)
        _Ranges.file, _Ranges.mode, _Ranges.asked = FILE, "honest", []
        self.dest = Path(tempfile.mkdtemp()) / "file.bin"
        self.part = self.dest.with_name("file.bin.part")

    def download(self):
        return egress.download(egress.session(), f"{self.origin}/file", self.dest, ["127.0.0.1"])

    def test_the_rest_is_added(self):
        self.part.write_bytes(FILE[:300])
        self.assertEqual(self.download(), len(FILE))
        self.assertEqual(self.dest.read_bytes(), FILE)
        self.assertEqual(_Ranges.asked, ["bytes=300-"])

    def test_the_wrong_part_is_never_added(self):
        for mode in ("the wrong part", "no Content-Range"):
            with self.subTest(mode):
                _Ranges.mode, _Ranges.asked = mode, []
                self.part.write_bytes(FILE[:600])
                self.dest.unlink(missing_ok=True)
                self.download()
                self.assertEqual(self.dest.read_bytes(), FILE)
                self.assertEqual(_Ranges.asked, ["bytes=600-", None], "started again, from the beginning")

    def test_a_finished_part_is_used(self):
        self.part.write_bytes(FILE)
        self.assertEqual(self.download(), len(FILE))
        self.assertEqual(self.dest.read_bytes(), FILE)
        self.assertEqual(_Ranges.asked, ["bytes=1024-"], "nothing downloaded again")

    def test_an_old_part_of_a_changed_file_isnt_used(self):
        """The creator uploaded a smaller version: the store has nothing past the .part file, but it isn't this file."""
        _Ranges.file = b"new version" * 10
        self.part.write_bytes(FILE)
        self.download()
        self.assertEqual(self.dest.read_bytes(), b"new version" * 10)
        self.assertEqual(_Ranges.asked, ["bytes=1024-", None])

    def test_a_finished_part_needs_the_store_to_say_so(self):
        _Ranges.mode = "416 without a size"
        self.part.write_bytes(FILE)
        self.download()
        self.assertEqual(self.dest.read_bytes(), FILE)
        self.assertEqual(_Ranges.asked, ["bytes=1024-", None])

    def test_a_short_answer_waits_for_next_time(self):
        _Ranges.mode = "a short part"
        self.part.write_bytes(FILE[:300])
        with self.assertRaises(RuntimeError):
            self.download()
        self.assertFalse(self.dest.exists(), "never put in place while it's short")
        self.assertEqual(self.part.read_bytes(), FILE[:400], "what arrived is kept")
        _Ranges.mode = "honest"
        self.download()
        self.assertEqual(self.dest.read_bytes(), FILE)
        self.assertEqual(_Ranges.asked[-1], "bytes=400-")

    def test_downloads_ask_for_the_files_own_bytes(self):
        """Compression would make sizes and byte ranges mean something else."""
        seen = []
        real = egress._send
        with mock.patch.object(egress, "_send", lambda *a, **k: seen.append(k["headers"]) or real(*a, **k)):
            self.download()
        self.assertEqual(seen[0].get("Accept-Encoding"), "identity")


class EgressOverHTTPS(IsolatedTestCase):
    """The real HTTPS path (not the tests' plain-http stand-ins): a store redirecting to its file host, as Gumroad
    and Booth do. Names ending .localhost stand for public hosts; every other name is checked as usual."""

    @classmethod
    def setUpClass(cls):
        import ssl
        data = REPO / "tests" / "data"
        cls.cert = str(data / "localhost-cert.pem")
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Hops)
        tls = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        tls.minimum_version = ssl.TLSVersion.TLSv1_2   # the stand-in store is held to what Hoard itself accepts
        tls.load_cert_chain(cls.cert, str(data / "localhost-key.pem"))
        srv.socket = tls.wrap_socket(srv.socket, server_side=True)
        srv.daemon_threads = True
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        cls.srv, cls.port = srv, srv.server_port

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def setUp(self):
        import socket
        real_lookup, real_session = safety._public_addresses, egress.session

        def lookup(host, port):
            if host.endswith(".localhost"):   # stands for a public host, served by the test server
                return [(socket.AF_INET, ("127.0.0.1", port))]
            return real_lookup(host, port)

        def trusting(user_agent=""):
            sess = real_session(user_agent)
            sess.verify = self.cert
            return sess
        safety._public_addresses, egress.session = lookup, trusting
        self.addCleanup(setattr, safety, "_public_addresses", real_lookup)
        self.addCleanup(setattr, egress, "session", real_session)
        _Hops.seen.clear()
        self.dest = Path(tempfile.mkdtemp()) / "file.bin"

    def test_a_store_redirecting_to_its_file_host(self):
        """What Gumroad does for every file: 2.1.1 refused the redirect outright ("Exceeded 0 redirects")."""
        sess = egress.session()
        sess.cookies.set("store_session", "secret", domain="store.localhost", path="/")
        cdn = urllib.parse.quote(f"https://cdn.localhost:{self.port}/file", safe="")
        self.assertEqual(egress.download(sess, f"https://store.localhost:{self.port}/go?to={cdn}", self.dest, ["store.localhost"]), 4)
        self.assertEqual(self.dest.read_bytes(), b"DATA")
        cookies = [cookie for _port, path, cookie in _Hops.seen]
        self.assertEqual(cookies, ["store_session=secret", None], "the store gets its cookie; the file host none")
        r = egress.get(sess, f"https://store.localhost:{self.port}/go?to=" +
                       urllib.parse.quote(f"https://store.localhost:{self.port}/page", safe=""), ["store.localhost"])
        self.assertEqual(r.status_code, 200, "pages and APIs follow redirects on the store's own site")

    def test_redirects_home_are_still_refused(self):
        home = urllib.parse.quote(f"https://localhost:{self.port}/secret", safe="")
        with self.assertRaises(Exception):
            egress.download(egress.session(), f"https://store.localhost:{self.port}/go?to={home}", self.dest, ["store.localhost"])
        self.assertEqual([path for _port, path, _c in _Hops.seen if path == "/secret"], [], "never contacted")
        self.assertFalse(self.dest.exists())

    def test_session_settings(self):
        sess = egress.session()
        self.assertFalse(sess.trust_env)
        self.assertGreater(sess.max_redirects, 0, "requests refuses every redirect answer at 0, even when not following")


@unittest.skipUnless(hasattr(os, "symlink") and os.name == "posix", "needs symlinks")
class FileRaces(IsolatedTestCase):
    """Files are written and served without being redirected by a link or a swap (H-04, H-05)."""

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.outside = Path(tempfile.mkdtemp()) / "victim.txt"
        self.outside.write_text("keep me")

    def test_a_planted_link_is_never_written_through(self):
        part = self.dir / "file.zip.part"
        part.symlink_to(self.outside)
        with self.assertRaises(safety.UnsafePath):
            safety.open_part(part, resume=True)          # resuming never follows a link
        fh, identity = safety.open_part(part, resume=False)   # starting fresh removes the link, never follows it
        with fh:
            fh.write(b"new")
        self.assertEqual(self.outside.read_text(), "keep me")
        safety.move_into_place(part, self.dir / "file.zip", identity)
        self.assertEqual((self.dir / "file.zip").read_bytes(), b"new")

    def test_a_swapped_part_file_is_not_used(self):
        part = self.dir / "file.zip.part"
        fh, identity = safety.open_part(part, resume=False)
        with fh:
            fh.write(b"real")
        part.unlink()
        part.symlink_to(self.outside)                    # swapped for a link after writing
        with self.assertRaises(safety.UnsafePath):
            safety.move_into_place(part, self.dir / "file.zip", identity)
        self.assertFalse((self.dir / "file.zip").exists())
        self.assertEqual(self.outside.read_text(), "keep me")

    def test_served_files_never_follow_links(self):
        (self.dir / "Booth" / "Creator" / "Item").mkdir(parents=True)
        (self.dir / "Booth" / "Creator" / "Item" / "_thumbnail.png").write_bytes(b"PNG")
        with safety.open_under(self.dir, "Booth/Creator/Item/_thumbnail.png") as fh:
            self.assertEqual(fh.read(), b"PNG")
        (self.dir / "Booth" / "Creator" / "Leak").symlink_to(self.outside.parent)
        (self.dir / "Booth" / "Creator" / "Item" / "_link.png").symlink_to(self.outside)
        for rel in ("Booth/Creator/Leak/victim.txt", "Booth/Creator/Item/_link.png", "../x", "Booth/../../x"):
            with self.subTest(rel=rel), self.assertRaises(safety.UnsafePath):
                safety.open_under(self.dir, rel).close()


class CloudFolders(IsolatedTestCase):
    """Issue #32: downloads into a OneDrive folder. Windows marks OneDrive's files (and other sync apps' and
    deduplicated ones) as reparse points, like links, but they hold their own data. Only a reparse point that
    stands for somewhere else (a symlink, junction or mount point) is a link."""

    CLOUD = 0x9000001A        # IO_REPARSE_TAG_CLOUD (OneDrive Files On-Demand uses CLOUD_1 to CLOUD_F too)
    SYMLINK = 0xA000000C      # IO_REPARSE_TAG_SYMLINK
    JUNCTION = 0xA0000003     # IO_REPARSE_TAG_MOUNT_POINT
    DEDUP = 0x80000013        # IO_REPARSE_TAG_DEDUP

    class Stat:
        """A Windows stat result: a real one, with Windows' file attributes and reparse tag laid over it."""
        def __init__(self, real, attributes=0, tag=0):
            self._real, self.st_file_attributes, self.st_reparse_tag = real, attributes, tag

        def __getattr__(self, name):
            return getattr(self._real, name)

    def windows_stat(self, attributes, tag=0):
        real = os.stat(__file__)
        return self.Stat(real, attributes, tag)

    def test_what_counts_as_a_link(self):
        cases = {(0, 0): False, (0x20, 0): False,                                  # plain files
                 (0x400 | 0x20, self.CLOUD): False, (0x400 | 0x20 | 0x400000, self.CLOUD | 0x3000): False,
                 (0x400, self.DEDUP): False,
                 (0x400, self.SYMLINK): True, (0x400 | 0x10, self.JUNCTION): True,
                 (0x400, 0): True}                                                 # a tag that couldn't be read
        for (attributes, tag), link in cases.items():
            with self.subTest(attributes=hex(attributes), tag=hex(tag)):
                self.assertIs(safety._is_link(self.windows_stat(attributes, tag)), link)

    def _cloudy_stat(self, folder):
        """os.stat, with every file under folder showing up as a OneDrive file, as it does once OneDrive syncs it."""
        real_stat = os.stat

        def fake(path, *args, **kwargs):
            st = real_stat(path, *args, **kwargs)
            inside = str(folder) in str(path)
            return self.Stat(st, 0x400 | 0x20, self.CLOUD) if inside and stat.S_ISREG(st.st_mode) else st
        return fake

    def test_a_browser_download_into_onedrive(self):
        folder = Path(tempfile.mkdtemp()) / "OneDrive" / "Hoard" / "Jinxxy" / "Creator" / "Item"

        class Download:
            def save_as(self, path):
                Path(path).write_bytes(b"unitypackage")

            def failure(self):
                return None

        with mock.patch.object(safety.os, "stat", self._cloudy_stat(folder.parent.parent.parent)):
            saved = safety.save_browser_download(Download(), folder, "Item.unitypackage")
        self.assertEqual(saved.read_bytes(), b"unitypackage")
        self.assertEqual([p.name for p in folder.iterdir()], ["Item.unitypackage"], "and the staging folder is gone")

    def test_a_staging_folder_held_open_for_a_moment(self):
        folder = Path(tempfile.mkdtemp())

        class Download:
            def save_as(self, path):
                Path(path).write_bytes(b"zip")

            def failure(self):
                return None

        real_rmdir, calls = Path.rmdir, []

        def busy_once(path):
            calls.append(path)
            if len(calls) == 1:
                raise PermissionError(13, "The process cannot access the file", str(path))
            real_rmdir(path)

        with mock.patch.object(Path, "rmdir", busy_once), mock.patch.object(safety.time, "sleep"):
            saved = safety.save_browser_download(Download(), folder, "file.zip")
        self.assertEqual(saved.read_bytes(), b"zip")
        self.assertEqual(len(calls), 2)
        self.assertEqual([p.name for p in folder.iterdir()], ["file.zip"])

        with mock.patch.object(Path, "rmdir", side_effect=PermissionError(13, "held")), \
                mock.patch.object(safety.time, "sleep"):
            saved = safety.save_browser_download(Download(), folder, "other.zip")   # still saved, folder left behind
        self.assertEqual(saved.read_bytes(), b"zip")

    def test_a_real_link_is_still_refused(self):
        folder = Path(tempfile.mkdtemp())
        outside = Path(tempfile.mkdtemp()) / "victim.txt"
        outside.write_text("keep me")

        class Download:
            def save_as(self, path):
                Path(path).symlink_to(outside)

            def failure(self):
                return None

        with self.assertRaises(safety.UnsafePath):
            safety.save_browser_download(Download(), folder, "file.zip")
        self.assertFalse((folder / "file.zip").exists())
        self.assertEqual(outside.read_text(), "keep me")


class NameCollisions(IsolatedTestCase):
    """Names that clean up alike never share a folder or overwrite each other (H-08)."""

    def test_folders(self):
        man = downloader.Manifest(Path(tempfile.mkdtemp()) / "Booth")
        a = man.record("1", "Creator", "My:Asset")
        b = man.record("2", "Creator", "My?Asset")
        c = man.record("3", "creator", "MY_ASSET")      # the same folder on Windows and macOS
        self.assertEqual(len({x["folder"].casefold() for x in (a, b, c)}), 3)
        self.assertEqual(man.record("2", "Creator", "My?Asset")["folder"], b["folder"], "stable across runs")

    def test_files(self):
        rec = {"files": {"101": {"path": "Model_v1.zip"}}}
        self.assertEqual(downloader.distinct_name("model_v1.zip", "101", rec, {"101", "102"}), "model_v1.zip")
        tagged = downloader.distinct_name("Model:v1.zip".replace(":", "_"), "102", rec, {"101", "102"})
        self.assertNotEqual(tagged.casefold(), "model_v1.zip", "both files are still offered: keep both")
        self.assertTrue(tagged.endswith(".zip"))
        self.assertEqual(downloader.distinct_name("Model_v1.zip", "103", rec, {"103"}), "Model_v1.zip",
                         "the old file is no longer offered: this is the creator's update, which replaces it")


class Diagnostics(IsolatedTestCase):
    """What the troubleshooting commands save is scrubbed by default (H-09)."""

    def test_scrub(self):
        page = ('<meta name="csrf-token" content="abcDEF123"><input value="QWERT-12345-ASDFG-67890">'
                '<p>me@example.com</p><a href="https://cdn.example/f.zip?X-Amz-Signature=deadbeef&Expires=99">f</a>'
                '<div data-transaction-key="0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c"></div>')
        clean = safety.scrub(page)
        for secret in ("abcDEF123", "QWERT-12345", "me@example.com", "deadbeef", "0f1e2d3c4b5a69788796a5b4c3d2e1f00f1e2d3c"):
            self.assertNotIn(secret, clean)
        self.assertIn("X-Amz-Signature=", clean, "the page's structure stays")
        # an itch.io download key opens that download page for anyone: short ones too, and as page data writes them
        keyed = ('<a href="https://kitsu.itch.io/paw-suit/download/Ab12Cd34">Download</a>'
                 '<script>{"url":"https:\\/\\/kitsu.itch.io\\/paw-suit\\/download\\/Zy98Xw76"}</script>')
        clean = safety.scrub(keyed)
        self.assertNotIn("Ab12Cd34", clean)
        self.assertNotIn("Zy98Xw76", clean)
        self.assertIn("kitsu.itch.io/paw-suit/download/", clean)
        from hoard import cli
        self.assertEqual(cli.reader_summary([{"name": "Secret Purchase", "files": [1, 2]}, {"name": ""}]),
                         {"items": 2, "fields_filled": {"name": 1, "files": 1}, "files": 2})


class SmallerFindings(IsolatedTestCase):
    """H-07 (shop names), H-10 (manifests), H-11 (server limits), H-12 (sign-in location)."""

    def test_deceptive_shop_names_are_refused(self):
        for bad in ("xn--pypal-4ve.store", "shop.xn--p1ai", "-shop.store", "shop-.store", "a..b.store"):
            self.assertIsNone(config.clean_payhip_shop(bad), bad)

    def test_odd_manifests_dont_break_the_index(self):
        root = Path(tempfile.mkdtemp())
        for store, text in (("Booth", '{"assets": []}'), ("Gumroad", "[1, 2]"), ("Jinxxy", '{"assets": {"a": "x"}}'),
                            ("Payhip", "[" * 100000)):
            (root / store).mkdir()
            (root / store / "_manifest.json").write_text(text)
        status = downloads.library_status(root)
        self.assertTrue(all(s["assets"] in (0, -1) for s in status["stores"].values()))

    def test_server_limits(self):
        self.assertTrue(0 < server.Handler.timeout <= 60)
        self.assertTrue(0 < server.MAX_CONNECTIONS <= 256)

    def test_sign_in_location(self):
        cfg = {**config.load_config(), "profile_dir": str(Path(tempfile.mkdtemp()) / "elsewhere")}
        self.assertEqual(browser.signins_root(cfg), browser.app_data_dir() / "sign-ins", "ignored without advanced mode")
        cfg["advanced_signin_location"] = True
        self.assertEqual(browser.signins_root(cfg), Path(cfg["profile_dir"]))
        self.assertIn("folder you chose", browser.signin_protection(cfg))
        cfg["profile_dir"] = "//fileserver/share/signins"
        with self.assertRaises(browser.SigninsUnprotected):
            browser.signins_root(cfg)


class ScriptHashLineEndings(IsolatedTestCase):
    """A page's script runs whatever line endings the file has: browsers hash it after turning CRLF into LF."""

    def test_crlf_page(self):
        import base64
        import hashlib
        script = "\nconst a = 1;\nconsole.log(a);\n"
        want = "'sha256-" + base64.b64encode(hashlib.sha256(script.encode()).digest()).decode() + "'"
        for ending in ("\n", "\r\n", "\r"):
            page = ("<html><body><script>" + script.replace("\n", ending) + "</script></body></html>").encode()
            self.assertIn(want, safety.content_security_policy(page), repr(ending))


class CodeScanningFindings(IsolatedTestCase):
    """The CodeQL findings of September 2026 (code-scanning alerts 1-22): each test names the alerts it guards."""

    def test_inline_scripts_are_found_however_the_tags_are_written(self):
        """Alerts 9, 11, 12: the page scripts' hashes don't depend on one way of writing <script>."""
        cases = {b"<script>a</script>": [b"a"], b"<SCRIPT>b</SCRIPT >": [b"b"], b"<script type=x>c</script\n>": [b"c"],
                 b"<script>d</script\t\n bar>": [b"d"], b"<scripts>no</scripts>": [], b"<script>e</scriptx></script>": [b"e</scriptx>"],
                 b"<script>unclosed": [b"unclosed"]}
        for page, want in cases.items():
            self.assertEqual(safety.inline_scripts(page), want, page)

    def test_imported_pages_lose_everything_that_runs(self):
        """Alerts 8, 10, 13, 14: imported pages are read with an HTML parser, not patterns."""
        hostile = [
            "<SCRIPT>ran()</SCRIPT >", "<script>ran()</script\t\n bar>", "<ScRiPt src=x></sCrIpT>",
            "<img src=x onerror=ran()>", "<IMG SRC=x ONLOAD='ran()'>", '<a href=" jav&#x09;ascript:ran()">x</a>',
            '<a href="JaVaScRiPt:ran()">x</a>', "<iframe srcdoc='<script>ran()</script>'></iframe>",
            '<meta http-equiv="refresh" content="0;url=javascript:ran()">', '<base href="javascript:ran()//">',
            "<svg><style><img src=x onerror=ran()></style></svg>", "<object data=x><param>ran()</object>",
            '<svg><set attributeName="onclick" to="ran()"/><animate attributeName="href" values="javascript:ran()"/></svg>',
            "<embed src=x>", "<!-- <script>ran()</script> -->",
        ]
        from html.parser import HTMLParser

        class Tags(HTMLParser):   # every tag and attribute in the cleaned page, as a browser would read them
            def __init__(self):
                super().__init__()
                self.seen = []

            def handle_starttag(self, tag, attrs):
                self.seen.append((tag, dict(attrs)))

            handle_startendtag = handle_starttag

        for page in hostile:
            clean = safety.inert_html(f"<html><head></head><body><p>kept</p>{page}</body></html>")
            self.assertIn("<p>kept</p>", clean, page)
            self.assertNotIn("javascript:", clean.lower(), page)
            reader = Tags()
            reader.feed(clean.replace("<style>", "<div>").replace("</style>", "</div>"))   # style read as markup too (SVG)
            for tag, attrs in reader.seen:
                self.assertNotIn(tag, ("script", "iframe", "object", "embed", "base"), page)
                self.assertFalse(tag == "meta" and "http-equiv" in attrs, page)
                self.assertFalse([a for a in attrs if a.startswith("on") or a == "srcdoc"], page)
                self.assertFalse(str(attrs.get("attributename", "")).lower().startswith("on"), page)

    def test_imported_pages_keep_what_is_read(self):
        """The readers still see the page's cards, links, text and attributes as they were."""
        page = ('<!DOCTYPE html><html><head><title>A &amp; B</title><style>a>b{color:red}</style></head><body>'
                '<div class="card" data-id="7"><a href="https://booth.pm/items/7">Paw &lt;Suit&gt; &#9829;</a>'
                "<img src='https://booth.pximg.net/x.png' alt='\"q\"'><br/></div></body></html>")
        clean = safety.inert_html(page)
        for kept in ('<!DOCTYPE html>', '<title>A &amp; B</title>', "<style>a>b{color:red}</style>",
                     '<div class="card" data-id="7">', '<a href="https://booth.pm/items/7">Paw &lt;Suit&gt; &#9829;</a>',
                     '<img src="https://booth.pximg.net/x.png" alt="&quot;q&quot;">', "<br />"):
            self.assertIn(kept, clean)

    def test_a_long_line_in_a_support_report_is_quick(self):
        """Alerts 21, 22: hiding asset names in logs takes the same short time on any line."""
        from hoard import diagnostics
        started = time.monotonic()
        for line in ("[Booth] " + " " * 50000 + "x", "saved: " + " " * 50000 + "x", "[Booth] a" + " " * 50000 + "/",
                     "[Gumroad] " + "/" * 50000):
            diagnostics._anon_assets(line)
        self.assertLess(time.monotonic() - started, 2)
        self.assertEqual(diagnostics._anon_assets("[Booth] Maker  /  Paw Suit  \n  saved:  Paw Suit\nfailed: [x]"),
                         "[Booth] <CREATOR_001> / <ASSET_001>\n  saved:  <ASSET_001>\nfailed: [x]")

    def test_jinxxy_links_are_checked_by_host(self):
        """Alert 16: "jinxxy.com" somewhere in an address doesn't make it Jinxxy's."""
        from urllib.parse import urlparse
        for good in ("https://jinxxy.com/my/inventory?page=2", "https://www.jinxxy.com/x", "https://JINXXY.com:443/x"):
            self.assertTrue(downloader.jinxxy_link(urlparse(good)), good)
        for bad in ("https://notjinxxy.com/x", "https://jinxxy.com.example.net/x", "https://example.net/?u=jinxxy.com",
                    "http://jinxxy.com/x", "https://user@jinxxy.com/x", "https://jinxxy.com:8443/x",
                    "https://jinxxy.com:bad/x", "javascript://jinxxy.com/%0aran()"):
            self.assertFalse(downloader.jinxxy_link(urlparse(bad)), bad)

    def test_headers_cant_carry_a_line_break(self):
        """Alerts 17-20: no header Hoard sends (or its tests' stand-in servers send) can start another."""
        self.assertEqual(safety.header_safe("image/png"), "image/png")
        for bad in ("a\r\nSet-Cookie: x=1", "a\nb", "a\rb", "a\x00b"):
            with self.assertRaises(ValueError):
                safety.header_safe(bad)

    def test_paths_from_requests_stay_inside(self):
        """Alerts 2-7: a path in a request is rebuilt from a checked path inside its folder, or refused."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(safety.contained_rel(root, "Booth/Maker/a.png"), "Booth/Maker/a.png")
            for bad in ("../a.png", "a/../../b.png", "/etc/passwd", "C:/x.png", "a\\..\\b.png", "", "a//b.png", " a.png"):
                self.assertIsNone(safety.contained_rel(root, bad), bad)
        self.assertIsNone(server.font_path("../library.html"))
        self.assertIsNone(server.font_path("x.woff2"))
        self.assertIsNotNone(server.font_path(server.FONT_FILES[0]))
        from hoard.downloads import IMAGE_EXT
        self.assertEqual(set(server.SERVED_IMAGE_TYPES), IMAGE_EXT, "every image the Downloads page shows has a type")

    def test_files_are_served_with_their_fixed_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.webp").write_bytes(b"RIFF0000WEBP")
            Path(tmp, "b.txt").write_bytes(b"text")
            srv = server.AppServer(("127.0.0.1", 0), {**config.load_config(), "root": tmp}, lan=False)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                def get(path):
                    c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
                    c.request("GET", path + f"?k={srv.key}")
                    r = c.getresponse()
                    r.read()
                    c.close()
                    return r
                got = get("/files/a.webp")
                self.assertEqual((got.status, got.getheader("Content-Type")), (200, "image/webp"))
                for bad in ("/files/b.txt", "/files/..%2Fa.webp", "/files/%2e%2e/a.webp", "/files/a.webp%0d%0aX-Bad:%201",
                            "/fonts/..%2Flibrary.html"):
                    self.assertEqual(get(bad).status, 404, bad)
            finally:
                srv.shutdown()
                srv.server_close()

    def test_a_pages_script_tags_are_read_in_one_pass(self):
        """Alerts 52, 53 (October 2026): a saved page full of unclosed <script tags is read quickly. The expressions
        it replaced (<script[^>]*...>(.*?)</script>) took 45 seconds on a 70 KB page like these."""
        started = time.monotonic()
        for page in ("<script js-react-on-rails-component" * 20000, "<script" * 50000,
                     '<script data-page="app">' * 20000, "<script>" + "</scrip" * 50000):
            self.assertIsNone(library.extract_page_json(page))
        self.assertLess(time.monotonic() - started, 1)
        app = '<script>other()</script><script type="x" data-page="app">{"component": "Library"}</script>'
        self.assertEqual(library.extract_page_json(app), {"component": "Library"})
        self.assertIsNone(library.extract_page_json('<script xdata-page="app">{}</script>'), "the attribute, not part of one")
        rails = ('<script class="js-react-on-rails-component" data-component-name="Small">{"a": 1}</script>'
                 '<script data-component-name="Big" class="js-react-on-rails-component">{"a": 1, "b": 2}</script>'
                 '<script data-component-name="NotRails">{"a": 1, "b": 2, "c": 3}</script>')
        self.assertEqual(library.extract_page_json(rails), {"component": "Big", "props": {"a": 1, "b": 2}}, "its largest")
        self.assertEqual(list(library.script_tags('<p><script a=1>x</script><script>y</script><script>z')),
                         [(" a=1", "x"), ("", "y")], "an unclosed last tag is left out")

    def test_a_products_page_is_read_from_its_store_only(self):
        """Alert 38 (October 2026): Add products by link reads a page at an address put back together from the link's
        host and path, each checked where the address is made: the store's site or a creator's on it, and a page's
        path, whatever was pasted."""
        from hoard import wishlists
        for store, url in (("gumroad", "https://mochi.gumroad.com/l/snowcap"), ("gumroad", "https://gumroad.com/l/snowcap"),
                           ("jinxxy", "https://jinxxy.com/Kitsu/Tail"), ("jinxxy", "https://www.jinxxy.com/Kitsu/Tail"),
                           ("payhip", "https://payhip.com/b/AbC12"), ("itch", "https://kitsu.itch.io/tail-pack")):
            self.assertEqual(wishlists.page_address(store, url), url, url)
        for store, url in (("gumroad", "https://evil.example/l/x"), ("gumroad", "https://gumroad.com.evil.example/l/x"),
                           ("gumroad", "https://a.b.gumroad.com/l/x"),
                           ("itch", "https://itch.io/x"), ("itch", "https://kitsu.itch.io/"), ("jinxxy", "https://jinxxy.com/a/b/c"),
                           ("jinxxy", "https://jinxxy.com/a%2F..%2Fb"), ("booth", "https://booth.pm/en/items/1")):
            self.assertIsNone(wishlists.page_address(store, url), url)
        self.assertEqual(wishlists.page_address("payhip", "https://payhip.com/b/x?next=https://evil.example#y"),
                         "https://payhip.com/b/x", "only the host and path")
        self.assertEqual(wishlists.page_address("gumroad", "https://x:y@mochi.gumroad.com/l/x"), "https://mochi.gumroad.com/l/x")
        asked = []
        with self.assertRaises(wishlists.LinkError):
            wishlists.from_product_page("https://Kitsu.itch.io/tail-pack/", lambda url, hosts: asked.append(url))
        self.assertEqual(asked, ["https://kitsu.itch.io/tail-pack"], "the address as Hoard put it together")


class CodeScanningNovember(IsolatedTestCase):
    """The CodeQL findings on 5.2.0 beta 4 (code-scanning alerts 56-59): what each pattern was is read in its parts
    now, each part checked whole, so none can take longer than the text's length; each says the same as before."""

    def _quick(self, fn, texts):
        started = time.monotonic()
        for t in texts:
            try:
                fn(t)
            except Exception:   # (refused, as it should be: only how long it took matters here)
                pass
        self.assertLess(time.monotonic() - started, 2)

    def test_a_remotes_address_is_read_as_it_was(self):
        """Alerts 57, 58: a Git remote's scheme, and user@host:path, in their parts (the same addresses taken)."""
        from hoard.vpm import git
        for u in ("https://github.com/you/p.git", "ssh://git@host/p", "git@github.com:you/p.git", "a.b-c_d@h-1.x:p/q",
                  "file:///srv/repo.git", "a@b.c:d:e@f", "x@y:z://w", "HTTPS://Example.com/p"):
            self.assertEqual(git.check_url(u), u)
        for u in ("git+ssh://host/p", "ab:x://host", "a@b@c:d", "a@b:", "@b:c", "a@:c", "a@b", "1http://x", "a_b@c_d:e",
                  "https://you:token@github.com/p", "https:///p", "ext::sh -c x"):
            with self.assertRaises(git.GitError, msg=u):
                git.check_url(u)
        self._quick(git.check_url, ["A" * 1990 + "!", "a" * 1990 + ":/", "a@" + "-" * 1990, "a@" + "-" * 1990 + "!"])

    def test_a_servers_name_is_read_as_it_was(self):
        """Alert 56: a notification address's server, in its parts (its port, its last label)."""
        from hoard import alerts
        was = re.compile(r"[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?::\d{1,5})?|localhost(?::\d{1,5})?|[\d.]+(?::\d{1,5})?")
        for host in ("example.com", "ntfy.sh", "a-b.c.example.org:8080", "localhost", "localhost:80", "10.0.0.2:443",
                     "1.2.3.4", "example.c", "example.", ".com", "x.com:", "x.com:123456", "x.com:8a", "x.com:1:2",
                     "local", "LOCALHOST", "-.--", "a_b.com", "a.b.c1", "", ":80", "user:pw@example.com", "x@y@z.com:9"):
            self.assertEqual(alerts._host(host), host.rsplit("@", 1)[-1] if was.fullmatch(host.rsplit("@", 1)[-1]) else "", host)
        started = time.monotonic()
        for host in ("-" * 50000, "-" * 50000 + ".", "a" + "-." * 25000 + "1", "1" * 50000 + ":x"):
            alerts._host(host)
        self.assertLess(time.monotonic() - started, 2)

    def test_a_pages_data_is_read_as_it_was(self):
        """Alert 59: the strings in a page's data are read by JSON's own scanner, to their closing quote."""
        page = 'x.push({"a": "q\\"uote\\\\", "b": [1, undefined, "u{n}"], "c": "\\u00e9"}) rest'
        start = page.index("(") + 1
        value, end = library.js_data(page, start)
        self.assertEqual(value, {"a": 'q"uote\\', "b": [1, None, "u{n}"], "c": "\u00e9"})
        self.assertEqual(page[end:], ") rest")
        for bad in ('{"a": "unfinished', '{"a": "\\q"}', '{"a": 1'):
            with self.assertRaises(ValueError, msg=bad):
                library.js_data(bad, 0)
        self._quick(lambda t: library.js_data(t, 0), ['{"' + '\\"' * 100000, '{"a": "' + "x" * 200000,
                                                      "[" + '"\\\\",' * 50000])


if __name__ == "__main__":
    unittest.main()
