"""Keeping data and the web safe: clean text, careful reads and writes, seals, links and the local pages' rules."""
from __future__ import annotations

import base64
import hashlib
import hmac
import html
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import stat
import ssl
import sys
import tempfile
import threading
import time
import unicodedata
import weakref
import zlib
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urljoin, urlparse

from .paths import data_dir


LOOPBACK = {"127.0.0.1", "::1", "localhost"}


# ----------------------------------------------------------------------------- data files
#
# Everything these tools write (manifests, catalog.json, tags.json, asset.json, the library list, your
# tags, images) may be read back later, by these tools or by other programs such as a Unity plugin, and
# may sit somewhere others can reach, like a shared drive. So text from stores is cleaned before it's
# stored, data files are read defensively, and files are written in a way that can't be redirected.

MAX_DATA_FILE = 64 * 1024 * 1024  # no data file these tools write is anywhere near this


class DataFileError(ValueError):
    """A data file that's too large, isn't valid JSON, or is nested absurdly deep."""


def clean_text(value, limit: int = 300) -> str:
    """Text from a store or a data file, made safe to show and to store.

    Control characters and invisible formatting characters (such as right-to-left overrides and
    zero-width spaces, which can make a name look like something else) are removed, runs of
    whitespace become single spaces, and the result is at most `limit` characters.
    """
    s = unicodedata.normalize("NFC", value if isinstance(value, str) else "" if value is None else str(value))
    s = "".join(" " if unicodedata.category(c) == "Cc" else "" if unicodedata.category(c)[0] == "C" else c for c in s)
    return re.sub(r"\s+", " ", s).strip()[:limit].strip()


MAX_CHOSEN_PICTURE = 512 * 1024   # bytes: a picture you choose for a set or a Local item (the page makes it smaller)


def picture_kind(data: bytes) -> str | None:
    """"png", "jpg" or "webp", from a picture's first bytes; None for anything else."""
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    return "jpg" if data.startswith(b"\xff\xd8\xff") else None


def chosen_picture(value, limit: int = MAX_CHOSEN_PICTURE) -> tuple[bytes, str]:
    """A picture a page sends (a data: address, or just its base64): its bytes and kind, worked out from the bytes,
    never from what the page says it is. Raises ValueError with a plain explanation."""
    if not isinstance(value, str) or not value:
        raise ValueError("That isn't a picture.")
    if len(value) > limit * 4 // 3 + 200:
        raise ValueError("That picture is too large.")
    if value.startswith("data:"):
        value = value.partition(",")[2]
    try:
        data = base64.b64decode(value, validate=True)
    except ValueError:
        raise ValueError("That isn't a picture.") from None
    if len(data) > limit:
        raise ValueError("That picture is too large.")
    kind = picture_kind(data)
    if not kind:
        raise ValueError("Choose a PNG, JPEG or WebP picture.")
    return data, kind


def read_json_file(path: Path, max_bytes: int = MAX_DATA_FILE):
    """Read a JSON data file defensively, raising DataFileError when it's too big or damaged."""
    return parse_json_data(path, read_data_bytes(path, max_bytes))


def read_data_bytes(path: Path, max_bytes: int = MAX_DATA_FILE) -> bytes:
    """A data file's bytes, raising DataFileError when it's too big (read_json_file's first half)."""
    size = path.stat().st_size
    if size > max_bytes:
        raise DataFileError(f"{path.name} is unexpectedly large ({size // 1048576} MB)")
    return path.read_bytes()


def parse_json_data(path: Path, raw: bytes):
    """A data file's bytes as JSON, raising DataFileError when they're damaged (read_json_file's second half)."""
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, RecursionError, UnicodeDecodeError) as e:
        raise DataFileError(f"{path.name} is damaged ({e.__class__.__name__})") from None


def set_aside(path: Path) -> Path:
    """Rename a damaged data file out of the way (keeping it, in case it matters) and return its new path."""
    aside = path.with_name(f"{path.stem}.damaged-{time.strftime('%Y%m%d-%H%M%S')}{path.suffix}")
    os.replace(path, aside)
    return aside


def write_file_safely(path: Path, data, root: Path | None = None) -> None:
    """Write a file through a new temporary file in the same folder, then swap it into place.

    A reader never sees half a file, and a symlink planted where the file goes is replaced rather than
    followed. With root, the file's folder must also really be inside root (checked after resolving links).
    """
    if root is not None:
        base, folder = root.resolve(), path.parent.resolve()
        if folder != base and base not in folder.parents:
            raise PermissionError(f"refused to write {path}: its folder leads outside {root}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)  # created new, so never a planted link
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data.encode("utf-8") if isinstance(data, str) else data)
        for attempt in range(10):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:  # Windows: another program is reading the old file this instant
                if attempt == 9:
                    raise
                time.sleep(0.2)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


# Every link to a store must lead to that store's own website (or a subdomain of it, such as a Booth
# shop's <shop>.booth.pm), over HTTPS. Hoard never downloads from a stored link; they're only for you to
# open, so this is what stops an edited record turning "Open on Booth" into a lookalike sign-in page.
STORE_LINK_SITES = {"booth": ("booth.pm",), "gumroad": ("gumroad.com",), "jinxxy": ("jinxxy.com",), "payhip": ("payhip.com",),
                    "itch": ("itch.io",)}


# Sites you've added for a store (Payhip shops on their own domains), on top of the store's own website.
_EXTRA_SITES: dict[str, tuple] = {}


def set_extra_sites(store: str, hosts) -> None:
    """Also count these hosts as the store's own website (the Payhip shops listed in your settings)."""
    _EXTRA_SITES[store] = tuple(sorted({h.lower() for h in hosts}))


def store_sites() -> dict:
    """Every store's own sites, including any you've added, for the pages' link check."""
    return {s: list(sites) + list(_EXTRA_SITES.get(s, ())) for s, sites in STORE_LINK_SITES.items()}


def store_link(store, url) -> str | None:
    """url if it's an https address on the given store's own website (or a site you added for it), otherwise None."""
    if not isinstance(url, str) or not isinstance(store, str):
        return None
    url = url.strip()
    try:
        u = urlparse(url)
        port = u.port
    except ValueError:
        return None
    host = (u.hostname or "").rstrip(".")
    if u.scheme != "https" or u.username or u.password or port not in (None, 443) or not host.isascii():
        return None
    sites = STORE_LINK_SITES.get(store.lower(), ()) + _EXTRA_SITES.get(store.lower(), ())
    return url if any(host == s or host.endswith("." + s) for s in sites) else None


# Seals. The tools seal each data file they write (manifests, the catalog files, Hoard's library list)
# with an HMAC-SHA256 keyed by a random key kept private to your user account. Reading a file back, a
# broken or missing seal means something else edited it, so its links aren't trusted until they're
# fetched from the store again. docs/DATA-FORMATS.md describes the seal for other programs.
_integrity_key: bytes | None = None


_sealed_ids: set | None = None


def _hoard_folder() -> Path:
    """Hoard's private folder in this user account's app data."""
    return data_dir()


_key_lock = threading.Lock()


def integrity_key() -> bytes:
    """This install's sealing key: 32 random bytes, made on first use, readable only by your account.

    Two of Hoard's threads, or Hoard and its command line, can want it first at the same moment. The key appears
    whole or not at all (written beside its place, then linked into it), so neither reads the other's half-written
    one and sets it aside as damaged; where a link can't be made, a file found empty is waited for instead."""
    global _integrity_key
    if _integrity_key:
        return _integrity_key
    with _key_lock:
        if _integrity_key:
            return _integrity_key
        path = _hoard_folder() / "integrity.key"
        path.parent.mkdir(parents=True, exist_ok=True)
        if os.name == "posix":
            os.chmod(path.parent, 0o700)
        for _attempt in range(3):
            try:
                text = path.read_text("ascii").strip()
                for _wait in range(20):   # (another Hoard is writing it this moment)
                    if text:
                        break
                    time.sleep(0.05)
                    text = path.read_text("ascii").strip()
                key = bytes.fromhex(text)
                if len(key) == 32:
                    _integrity_key = key
                    return key
                set_aside(path)  # not a key these tools made: keep it, and make a new one
            except FileNotFoundError:
                pass
            except (ValueError, UnicodeDecodeError):
                set_aside(path)
            _make_key(path)
        raise OSError(f"Couldn't read or create {path}")


def _make_key(path: Path) -> None:
    """A new key at path, unless one is there already (another Hoard made it a moment ago: theirs is used)."""
    draft = path.with_name(f"{path.name}.{os.getpid()}.{secrets.token_hex(4)}.new")
    try:
        fd = os.open(draft, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(secrets.token_hex(32))
        try:
            os.link(draft, path)   # there whole, or (FileExistsError) not at all
            return
        except FileExistsError:
            return
        except OSError:
            pass   # (a drive that can't link: made in place, below)
    finally:
        try:
            os.unlink(draft)
        except OSError:
            pass
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(secrets.token_hex(32))
    except FileExistsError:
        pass


def _canonical(obj) -> bytes:
    """The exact bytes a seal covers: JSON with sorted keys, no spaces, UTF-8."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _key_id(key: bytes) -> str:
    """A short id for a sealing key (the start of its SHA-256), so a record says which key sealed it without giving it
    away."""
    return hashlib.sha256(key).hexdigest()[:16]


def seal(obj: dict) -> dict:
    """obj plus an "integrity" field sealing everything else in it."""
    body = {k: v for k, v in obj.items() if k != "integrity"}
    key = integrity_key()
    return {**body, "integrity": {"alg": "HMAC-SHA256", "key_id": _key_id(key),
                                  "mac": hmac.new(key, _canonical(body), hashlib.sha256).hexdigest()}}


def _path_id(path: Path) -> str:
    """A short id for a file's real path, to remember which files Hoard sealed itself."""
    return hashlib.sha256(os.path.normcase(os.path.realpath(path)).encode("utf-8", "surrogatepass")).hexdigest()[:32]


def _sealed_file_ids() -> set:
    """Which files this install has sealed (by a hash of their location), so a removed seal is noticed."""
    global _sealed_ids
    from .storage import read_document as read_json_file
    if _sealed_ids is None:
        try:
            data = read_json_file(_hoard_folder() / "sealed-files.json", 4 * 1024 * 1024)
            _sealed_ids = {x for x in data.get("files", []) if isinstance(x, str)} if isinstance(data, dict) else set()
        except (OSError, DataFileError):
            _sealed_ids = set()
    return _sealed_ids


def remember_sealed(path: Path) -> None:
    """Note that this install has sealed the file at path. Nothing is ever forgotten: a forgotten file whose seal
    was then removed would pass as one written by an older version. Only files that can't be rebuilt are noted
    (each store's _manifest.json and the library list), a handful per downloads folder, so the list stays small."""
    from .storage import write_document as write_file_safely
    ids = _sealed_file_ids()
    pid = _path_id(path)
    if pid not in ids:
        ids.add(pid)
        write_file_safely(_hoard_folder() / "sealed-files.json", json.dumps({"files": sorted(ids)}))


def check_seal(obj, path: Path | None = None) -> str:
    """How far to trust a data file just read.

    "sealed": this install wrote it and nothing has changed it. "unsealed": it has no seal and this install
    never sealed it (written by an older version). "foreign": another install sealed it (say, Hoard on a
    second computer sharing the folder). "changed": edited after this install sealed it, or its seal removed.
    """
    if not isinstance(obj, dict) or not isinstance(obj.get("integrity"), dict):
        return "changed" if path is not None and _path_id(path) in _sealed_file_ids() else "unsealed"
    info, key = obj["integrity"], integrity_key()
    if info.get("key_id") != _key_id(key):
        return "foreign"
    body = {k: v for k, v in obj.items() if k != "integrity"}
    expected = hmac.new(key, _canonical(body), hashlib.sha256).hexdigest()
    return "sealed" if hmac.compare_digest(expected, str(info.get("mac"))) else "changed"


# ----------------------------------------------------------------------------- web safety
#
# The page runs on your own computer, but the text and links it shows come from store pages and
# from saved pages you import, so none of it is trusted:
#   - links are only kept when they are ordinary http(s) addresses (no javascript: or file:),
#   - server-side fetches only go to public internet addresses, never your home network or this PC,
#   - every page is sent with a Content-Security-Policy that only runs the page's own script, and
#     with headers that stop other sites from framing it or reading its responses,
#   - every request for data, images or an action needs the access key made at start-up, from this
#     computer too: other programs, and other people's accounts on a shared computer, can reach
#     127.0.0.1 as well, so being on this computer doesn't make a request Hoard's own.

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
}


_csp_cache: dict = {}


def safe_url(value) -> str | None:
    """Return value if it's a plain http(s) address, otherwise None."""
    if not isinstance(value, str):
        return None
    u = urlparse(value.strip())
    return value.strip() if u.scheme in ("http", "https") and u.netloc else None


_VIDEO_FILE = re.compile(r"\.(?:mp4|m4v|webm|mov|mkv|ogv|avi)\Z", re.I)


def is_video_address(value) -> bool:
    """Is this the address of a video rather than a picture (a store whose first picture of a product is a video,
    issue #212)? Hoard never fetches those for a tile: it looks for the product's still instead."""
    return isinstance(value, str) and bool(_VIDEO_FILE.search(urlparse(value.strip()).path))


def _is_public(ip) -> bool:
    """True for addresses on the public internet (not this computer, your network, or reserved ranges)."""
    return ip.is_global and not (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
                                 or ip.is_reserved or ip.is_unspecified)


def _public_addresses(host: str, port: int) -> list[tuple]:
    """Look host up once and return its addresses, provided every one of them is public."""
    found = []
    for family, _type, _proto, _name, sockaddr in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM):
        if not _is_public(ipaddress.ip_address(sockaddr[0].split("%")[0])):
            raise PermissionError(f"{host} points at an address on this computer or your network")
        found.append((family, sockaddr))
    if not found:
        raise OSError(f"{host} has no address")
    return found


def public_http_url(url: str) -> bool:
    """True when url is http(s) and its host currently resolves only to public addresses."""
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        return False
    try:
        _public_addresses(u.hostname, u.port or (443 if u.scheme == "https" else 80))
        return True
    except (OSError, UnicodeError, ValueError):
        return False


_open_connections: dict = {}   # lane -> its connections to the stores and their pictures (WeakSet), for Force stop
_open_lock = threading.Lock()


def note_connection(conn) -> None:
    """Remember a connection Hoard opened (to a store, or for a picture) as its lane's, so Force stop can cut it:
    a socket, or a connection that keeps its socket as .sock (urllib3's, while its answer is read). Only a job's: one
    opened by anything else (a page's request, the update's download) is never cut by Force stop."""
    from .common import job_lane
    lane = job_lane()
    if lane is None:
        return
    with _open_lock:
        _open_connections.setdefault(lane, weakref.WeakSet()).add(conn)


def cut_connections(lane: str) -> int:
    """Force stop (issue #201): end every connection lane's job has open, so one waiting on a store that went quiet
    (a download part way through, a page being read) ends at once instead of when it times out. Returns how many
    were cut. (Shut down rather than closed, elsewhere: closing doesn't wake a thread waiting to read from it. On
    Windows it's the other way round: shutting down doesn't, and closing the socket's handle does.)"""
    with _open_lock:
        conns = list(_open_connections.pop(lane, ()))
    cut = 0
    for conn in conns:
        # (a connection's socket as it is now: wrapped for TLS once it connected)
        sock = conn if isinstance(conn, socket.socket) else getattr(conn, "sock", None)
        if sock is None:
            continue
        try:
            sock.shutdown(socket.SHUT_RDWR)
            cut += 1
        except OSError:
            continue   # already closed
        if os.name == "nt":
            # a response being read holds the socket open (close() waits for it), so its handle is closed itself
            try:
                socket.close(sock.detach())
            except (OSError, ValueError):
                pass
    return cut


def _connect_public(host: str, port: int, timeout) -> socket.socket:
    """Connect to one of the public addresses host resolved to, using exactly the address that was checked.

    Checking a name and then letting the connection look it up again would leave a gap that DNS rebinding
    can use (a name that answers with a public address for the check and a private one for the connection). A
    retired store's host (stores/policy.py) is refused before it's even looked up.
    """
    from .stores.policy import retired_host, why
    if retired_host(host):   # a store Hoard no longer reaches (stores/policy.py): never, whatever asked for it
        raise OSError(f"Hoard doesn't connect to {host}: {why(retired_host(host))}")
    last: Exception | None = None
    tried = []
    for family, sockaddr in _public_addresses(host, port):
        sock = socket.socket(family, socket.SOCK_STREAM)
        if timeout is not None and timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
            sock.settimeout(timeout)
        try:
            sock.connect(sockaddr)
            return sock
        except OSError as e:
            last = e
            tried.append(f"{sockaddr[0]}: {type(e).__name__} {getattr(e, 'winerror', None) or e.errno or ''}".strip())
            sock.close()
    if len(tried) > 1:   # (only the last one's error goes on: Hoard's log says how each went, for a support report)
        print(f"Couldn't connect to {host} at any of its addresses: {'; '.join(tried)}", flush=True)
    raise last or OSError(f"couldn't connect to {host}")


class _PublicHTTPConnection(http.client.HTTPConnection):
    """An HTTP connection that only ever reaches a checked public address."""

    def connect(self):
        """Connect to a checked public address instead of looking the host up again."""
        self.sock = _connect_public(self.host, self.port, self.timeout)
        note_connection(self.sock)   # (the socket: urllib lets go of the connection's once the answer starts)


class _PublicHTTPSConnection(http.client.HTTPSConnection):
    """An HTTPS connection that only ever reaches a checked public address, with the certificate checked for the host."""

    def connect(self):
        """Connect to a checked public address, then start TLS for the original host name."""
        sock = _connect_public(self.host, self.port, self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
        note_connection(self.sock)


class _PublicHTTPHandler(urllib.request.HTTPHandler):
    """urllib's http:// handler, using the public-only connection."""

    def http_open(self, req):
        """Open http:// addresses through the public-only connection."""
        return self.do_open(_PublicHTTPConnection, req)


_TLS: "ssl.SSLContext | None" = None


def tls_context() -> ssl.SSLContext:
    """Certificate checking for Hoard's own HTTPS requests: the system's trusted certificates where Python finds
    them (Windows, most Linux), and always the certifi bundle that requests uses too. Hoard's Mac app is built with
    a Python that looks for the system's certificates where they were on the computer that built it, so without
    certifi every certificate failed there, and no store picture loaded."""
    global _TLS
    if _TLS is None:
        context = ssl.create_default_context()
        try:
            import certifi
            context.load_verify_locations(cafile=certifi.where())
        except (ImportError, OSError, ssl.SSLError):
            pass   # the system's certificates alone, as before
        _TLS = context
    return _TLS


class _PublicHTTPSHandler(urllib.request.HTTPSHandler):
    """urllib's https:// handler, using the public-only connection."""

    def https_open(self, req):
        """Open https:// addresses through the public-only connection, verifying certificates."""
        return self.do_open(_PublicHTTPSConnection, req, context=tls_context())


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to another http(s) address (and, given hosts, only to an https one on those hosts); the
    connection itself then checks it's public."""

    def __init__(self, hosts: "tuple[str, ...] | None" = None):
        super().__init__()
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Refuse redirects to anything but http(s), or, given hosts, to anywhere else."""
        u = urlparse(newurl)
        if u.scheme not in ("http", "https"):
            raise urllib.error.URLError(f"refused a redirect to {u.scheme}:")
        if self.hosts is not None and not _on_hosts(u, self.hosts):
            raise urllib.error.URLError(f"refused a redirect to {u.hostname}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _on_hosts(u, hosts: "tuple[str, ...]") -> bool:
    """True when the parsed address u is https on one of these hosts."""
    return u.scheme == "https" and (u.hostname or "").rstrip(".").lower() in hosts


def fetch_public(url: str, headers: dict, max_bytes: int, timeout: int = 20,
                 hosts: "tuple[str, ...] | None" = None) -> tuple[bytes, str] | None:
    """Download a small file from a public http(s) address. Returns (data, content type) or None.

    Every connection, including each redirect, goes only to an address that was checked to be public. Given hosts,
    it also goes only to those (https), redirects included.
    """
    if urlparse(url).scheme not in ("http", "https") or (hosts is not None and not _on_hosts(urlparse(url), hosts)):
        return None
    opener = urllib.request.OpenerDirector()  # http(s) only: no file://, ftp:// or data: handlers, no proxies
    for handler in (_PublicHTTPHandler(), _PublicHTTPSHandler(), _PublicRedirects(hosts),
                    urllib.request.HTTPErrorProcessor(), urllib.request.HTTPDefaultErrorHandler()):
        opener.add_handler(handler)
    try:
        with opener.open(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
            data = r.read(max_bytes + 1)
            if len(data) > max_bytes:
                return None
            length = (r.headers.get("Content-Length") or "").strip()
            if length.isdigit() and len(data) < int(length):
                return None   # cut short (a dropped connection, or Force stop): never kept as if it were the picture
            return data, r.headers.get_content_type()
    except urllib.error.HTTPError:
        return None   # the store said no (a picture that's gone): nothing to note
    except Exception as e:
        _note_fetch_failure(e)
        return None


class PublicPages:
    """Small public pages, one after another, from a few https hosts (a store's products' pages): as fetch_public
    reads them (every connection only to a checked public address, redirects only to those hosts, nothing sent but
    the headers given), but over one connection to each host, kept open from one page to the next (HTTP/1.1
    keep-alive: no new connection and TLS handshake for each), and compressed (gzip) where the site will.
    Called as fetch_public is, with hosts: (data, content type) or None. One page at a time; close() when done
    (or use it in a with). Jinxxy's are counted to its limit (pace.py), as Hoard's other requests to it are.
    checks: a page Cloudflare answered with its check (HTTP 403, 429 or 503 marked cf-mitigated: challenge) is
    given as it is, for the caller to tell from one that's gone (wishlists.refused_page); otherwise it's None too."""

    REDIRECTS = 5
    _AGAIN = (http.client.RemoteDisconnected, http.client.BadStatusLine, ConnectionResetError, BrokenPipeError)

    def __init__(self, headers: dict, max_bytes: int, timeout: int = 20, checks: bool = False):
        self.headers, self.max_bytes, self.timeout, self.checks = dict(headers), max_bytes, timeout, checks
        self._conns: dict[str, http.client.HTTPSConnection] = {}
        self._lock = threading.Lock()

    def __enter__(self) -> "PublicPages":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        """Close every connection kept open."""
        with self._lock:
            conns, self._conns = list(self._conns.values()), {}
        for conn in conns:
            self._shut(conn)

    @staticmethod
    def _shut(conn) -> None:
        """Close one connection, whatever state it's in."""
        try:
            conn.close()
        except OSError:
            pass

    def __call__(self, url: str, hosts: "tuple[str, ...]", headers: dict | None = None) -> tuple[bytes, str] | None:
        """One page (following its redirects on those hosts), or None: refused, not there, too big or cut short."""
        with self._lock:
            try:
                return self._get(url, hosts, headers or {})
            except urllib.error.URLError:
                return None
            except Exception as e:
                _note_fetch_failure(e)
                return None

    def _get(self, url: str, hosts, headers: dict):
        """Ask for url, then each address it's sent on to, on those hosts only."""
        from . import pace
        for _ in range(self.REDIRECTS + 1):
            u = urlparse(url)
            if not _on_hosts(u, hosts) or u.port not in (None, 443) or u.username or u.password:
                return None
            host = (u.hostname or "").rstrip(".").lower()
            pace.sending(url)   # (Jinxxy's: kept to its limit, issue #262)
            conn, r = self._ask(host, (u.path or "/") + (f"?{u.query}" if u.query else ""), headers)
            if r.status in (301, 302, 303, 307, 308) and r.getheader("Location"):
                url = urljoin(url, r.getheader("Location"))
                self._finish(host, conn, r)
                continue
            if self.checks and r.status in (403, 429, 503) and (r.getheader("cf-mitigated") or "").lower() == "challenge":
                return self._body(host, conn, r)   # (Cloudflare's check, not the page: the caller tells them apart)
            if r.status != 200:   # (the store said no: a page that's gone)
                self._finish(host, conn, r)
                return None
            return self._body(host, conn, r)
        return None

    def _ask(self, host: str, path: str, headers: dict):
        """Send the request on the connection kept for host (a new one, checked public, when there's none or the one
        kept was closed by the site meanwhile)."""
        sent = {**self.headers, **headers, "Accept-Encoding": "gzip"}
        for attempt in (0, 1):
            conn = self._conns.get(host)
            kept = conn is not None
            if conn is None:
                conn = self._conns[host] = _PublicHTTPSConnection(host, 443, timeout=self.timeout, context=tls_context())
            try:
                conn.request("GET", path, headers=sent)
                return conn, conn.getresponse()
            except self._AGAIN:
                self._conns.pop(host, None)
                self._shut(conn)
                if not kept or attempt:   # (a fresh connection that failed: that's the answer)
                    raise
            except BaseException:
                self._conns.pop(host, None)
                self._shut(conn)
                raise
        raise OSError(f"couldn't ask {host}")

    def _finish(self, host: str, conn, r) -> None:
        """Done with an answer whose body isn't wanted: read a small one through, so the connection can be kept;
        close it otherwise."""
        try:
            r.read(64 * 1024)
        except Exception:
            pass
        if not r.isclosed() or r.will_close:
            self._conns.pop(host, None)
            self._shut(conn)

    def _body(self, host: str, conn, r):
        """The page itself: no bigger than max_bytes (as sent, and once unpacked), and all of it."""
        encoding = (r.getheader("Content-Encoding") or "").strip().lower()
        length = (r.getheader("Content-Length") or "").strip()
        kind = r.msg.get_content_type()
        try:
            raw = r.read(self.max_bytes + 1)
        except BaseException:
            self._conns.pop(host, None)
            self._shut(conn)
            raise
        whole = r.isclosed() and len(raw) <= self.max_bytes and not (length.isdigit() and len(raw) < int(length))
        if not whole or r.will_close:   # (too big, or cut short: the rest isn't read; or the site closes it)
            self._conns.pop(host, None)
            self._shut(conn)
        if not whole:
            return None
        if encoding == "gzip":
            unpack = zlib.decompressobj(16 + zlib.MAX_WBITS)
            try:
                data = unpack.decompress(raw, self.max_bytes + 1)
            except zlib.error:
                return None
            if len(data) > self.max_bytes or unpack.unconsumed_tail or not unpack.eof:
                return None   # (bigger than it may be once unpacked, or cut short)
            return data, kind
        return (raw, kind) if encoding in ("", "identity") else None   # (no encoding Hoard didn't ask for)


_FETCH_FAILURES: set = set()


def _note_fetch_failure(e: Exception) -> None:
    """Say in Hoard's log, once for each kind of failure, why a store picture couldn't be fetched: pictures that
    never load were otherwise silent (and every one failing the same way, as on 2.10's Mac app, looked like a slow
    connection)."""
    why = getattr(e, "reason", e)
    kind = f"{type(why).__name__}: {why}"[:300]
    if kind not in _FETCH_FAILURES and len(_FETCH_FAILURES) < 20:
        _FETCH_FAILURES.add(kind)
        print(f"Couldn't fetch a store picture ({kind})", flush=True)


def network_tls(host: str, tls_cert: str | None, tls_key: str | None, plain_http: bool) -> "ssl.SSLContext | None":
    """What to use when serving beyond this computer: an HTTPS context from your certificate, or None for
    plain HTTP when you've said the network is already encrypted. Stops with an explanation otherwise."""
    if host in LOOPBACK:
        return None
    if tls_cert and tls_key:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        try:
            context.load_cert_chain(tls_cert, tls_key)
        except (OSError, ssl.SSLError) as e:
            sys.exit(f"Couldn't load the certificate or its key: {e}")
        return context
    if plain_http:
        return None
    sys.exit("Showing this to other devices sends your library and its access key across your network, so it needs "
             "HTTPS. Start it with --tls-cert and --tls-key (a certificate for this computer; the free tool mkcert "
             "makes one). If the other devices reach this computer over an encrypted VPN such as Tailscale or "
             "WireGuard, add --plain-http instead.")


class TLSServerMixin:
    """Adds HTTPS to a ThreadingHTTPServer. The TLS handshake happens in each request's own thread."""
    tls_context = None
    tls = False

    def finish_request(self, request, client_address):
        """Wrap the connection in TLS (when enabled) before handling it."""
        if self.tls_context:
            request.settimeout(30)
            try:
                request = self.tls_context.wrap_socket(request, server_side=True)
            except (ssl.SSLError, OSError):
                return
        super().finish_request(request, client_address)


def _script_end(lower: bytes, start: int) -> int:
    """Where the next </script> end tag begins in an already lower-cased page, from start, or -1. An end tag is
    "</script" followed by whitespace, "/" or ">", as browsers read it (so "</script >" and "</SCRIPT>" count)."""
    while True:
        at = lower.find(b"</script", start)
        if at < 0:
            return -1
        after = lower[at + 8:at + 9]
        if not after or after in b" \t\n\r\f/>":
            return at
        start = at + 8


def inline_scripts(page: bytes) -> list[bytes]:
    """The text of each inline <script> in one of Hoard's own pages, exactly as a browser hashes it for the
    Content-Security-Policy. Read by looking for the tags, case-insensitively and allowing attributes and spaces,
    rather than with a pattern, so no way of writing a script tag is missed. (Hoard's pages are its own files:
    this is not for cleaning pages from anywhere else; see inert_html for that.)"""
    lower, found, at = page.lower(), [], 0
    while True:
        at = lower.find(b"<script", at)
        if at < 0:
            return found
        after = lower[at + 7:at + 8]
        if after and after not in b" \t\n\r\f/>":   # e.g. <scripts>: not a script tag
            at += 7
            continue
        close = lower.find(b">", at)
        if close < 0:
            return found
        end = _script_end(lower, close + 1)
        if end < 0:   # never closed: the browser runs the rest of the page as the script
            end = len(page)
        found.append(page[close + 1:end])
        at = end + 1


def content_security_policy(page: bytes) -> str:
    """A policy that runs only the page's own inline script (by its hash) and loads nothing unexpected."""
    key = hashlib.sha256(page).hexdigest()
    if key not in _csp_cache:
        scripts = inline_scripts(page)
        # Browsers hash a script as HTML parsing leaves it, with every CRLF or CR turned into LF, so the same is
        # done here: a page saved with Windows line endings would otherwise have its script refused.
        hashes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.replace(b"\r\n", b"\n").replace(b"\r", b"\n")).digest()).decode()
                          + "'" for s in scripts)
        script_src = hashes or "'none'"
        _csp_cache[key] = ("default-src 'none'; "
                           f"script-src {script_src}; "
                           "style-src 'self' 'unsafe-inline'; "
                           "font-src 'self'; img-src 'self' data:; connect-src 'self'; "
                           "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
    return _csp_cache[key]


ACCESS_HEADER = "X-Hoard-Key"


def check_access(handler, key: str | None, in_address: bool = False) -> bool:
    """Does this request carry this run's access key? True when it does.

    The pages send it in a header (ACCESS_HEADER), never in a cookie: a browser sends a cookie for 127.0.0.1
    to every program listening on 127.0.0.1, whatever its port. Images, which the browser loads by itself,
    carry it in their address (?k=...) when in_address is True.
    """
    given = handler.headers.get(ACCESS_HEADER) or ""
    if not given and in_address:
        given = (parse_qs(urlparse(handler.path).query).get("k") or [""])[0]
    return bool(key and given) and hmac.compare_digest(given.encode("utf-8", "surrogateescape"), key.encode("utf-8"))


WIN_RESERVED = {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$",
                *(f"COM{i}" for i in (*range(1, 10), "\u00b9", "\u00b2", "\u00b3")),
                *(f"LPT{i}" for i in (*range(1, 10), "\u00b9", "\u00b2", "\u00b3"))}   # (¹ ² ³ are reserved too)

# Most file systems take a name of at most 255 bytes (ext4, APFS: in UTF-8) or 255 characters (NTFS: in UTF-16).
# A name is kept 10 shorter, so the ".part-info" a download keeps beside it while it's under way fits too.
NAME_ROOM = 245
NAME_IN_UTF16 = os.name == "nt"


def name_size(s: str) -> int:
    """How long a name is as this system's file systems count it: UTF-16 code units on Windows, UTF-8 bytes
    elsewhere (where a Japanese or Korean character takes 3)."""
    return len(s.encode("utf-16-le")) // 2 if NAME_IN_UTF16 else len(s.encode("utf-8"))


def _reserved(s: str) -> bool:
    """Is s a name Windows keeps for a device (CON, NUL.txt, "CON .txt": Windows ignores the space)?"""
    return s.split(".")[0].rstrip(" ").upper() in WIN_RESERVED


def _shorten(s: str, maxlen: int) -> str:
    """s cut to at most maxlen characters and NAME_ROOM in name_size, keeping a short extension."""
    def cut(text: str, chars: int, room: int) -> str:
        """text's first chars characters, without as many more from its end as it takes to fit room in name_size."""
        text = text[:chars]
        while text and name_size(text) > room:
            text = text[:-1]
        return text.rstrip(" .")
    if len(s) <= maxlen and name_size(s) <= NAME_ROOM:
        return s   # (every name that fits stays as it was: a name already downloaded is found again by it)
    stem, dot, ext = s.rpartition(".")
    if dot and stem and 0 < len(ext) <= 16:
        return cut(stem, maxlen - len(ext) - 1, NAME_ROOM - name_size(ext) - 1) + "." + ext
    return cut(s, maxlen, NAME_ROOM)


def safe_name(value, maxlen: int = 80) -> str:
    """Make a string safe as a single Windows/Linux path component: no more than maxlen characters, and short
    enough for the file system however many bytes its characters take."""
    s = unicodedata.normalize("NFC", str(value or ""))
    # Invisible formatting characters go entirely: a right-to-left override could make "photo\u202egpj.exe"
    # show as "photoexe.jpg". Control characters and characters Windows forbids become "_".
    s = "".join(c for c in s if unicodedata.category(c) == "Cc" or unicodedata.category(c)[0] != "C")
    s = re.sub(r'[<>:"/\\|?*\x00-\x1f\x7f-\x9f]', "_", s)
    s = re.sub(r"\s+", " ", s).strip().strip(".").strip()
    if not s:
        s = "_"
    if _reserved(s):
        s = "_" + s
    s = _shorten(s, maxlen)
    if _reserved(s):   # shortening can leave one ("CON something.txt" cut to "CON.txt")
        s = _shorten("_" + s, maxlen)
    return s


class UnsafePath(ValueError):
    """A path from a data file that isn't a plain relative path inside its folder."""


def valid_rel(rel) -> bool:
    """True for a relative path written with /, made only of plain names: no "..", drives, streams or hidden characters."""
    if not isinstance(rel, str) or not rel or len(rel) > 1000 or rel.startswith("/"):
        return False
    for part in rel.split("/"):
        if (part in ("", ".", "..") or part != part.strip() or re.search(r'[<>:"\\|?*\x00-\x1f\x7f-\x9f]', part)
                or any(unicodedata.category(c)[0] == "C" for c in part)):
            return False
    return True


def _straight(inside: Path, parts) -> Path | None:
    """inside (resolved already) joined with these names, when nothing on the way is a link or, on Windows, anything
    else that leads elsewhere: what resolving it would give, for a look at each name rather than at every folder from
    the drive down. None when that can't be said, and the caller resolves it."""
    path = str(inside)
    try:
        for i, part in enumerate(parts):
            # (names Windows reads as another: a drive or stream, one ending in dots or spaces, a short name)
            if ":" in part or "/" in part or "\\" in part or part in ("", ".", "..") or part[-1] in ". " \
                    or (os.name == "nt" and "~" in part):
                return None
            path = os.path.join(path, part)
            st = os.lstat(path)
            if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & _REPARSE:
                return None
    except FileNotFoundError:   # (nothing from here on is there, so there's no link in it either)
        return inside.joinpath(*parts) if all(p and p[-1] not in ". " and not set(p) & set(":/\\") for p in parts[i:]) else None
    except (OSError, ValueError):
        return None
    return inside.joinpath(*parts)


def rel_to_path(base: Path, rel: str, inside: Path | None = None) -> Path:
    """Turn a path from a data file (always written with /) into a real path inside base.

    Raises UnsafePath when the path isn't plain, or leads outside base, including through a symlink. inside: base
    resolved already, by a caller checking many paths in one folder (each file of a record: issue #476).
    """
    if not valid_rel(rel):
        raise UnsafePath(f"refused the path {rel!r}")
    path = base.joinpath(*rel.split("/"))
    if inside is not None and _straight(inside, rel.split("/")) is not None:
        return path
    inside, target = inside or base.resolve(), path.resolve()
    if target != inside and inside not in target.parents:
        raise UnsafePath(f"refused {rel!r}: it leads outside {base}")
    return path


# ----------------------------------------------------------------------------- opening files without being redirected
#
# Checking "is this a link?" and then opening the path leaves a gap in which another process with write access to
# the folder could swap in a link. These functions make the decision and the opening one step (POSIX: O_NOFOLLOW,
# O_EXCL, and folder handles), and on Windows, where os.open can't refuse links, confirm afterwards where the open
# file really is (GetFinalPathNameByHandle) and refuse it if that isn't the expected place.

_REPARSE = 0x400               # FILE_ATTRIBUTE_REPARSE_POINT: links and junctions, but cloud files too (below)
_NAME_SURROGATE = 0x20000000   # a reparse tag with this bit stands for another file or folder (IsReparseTagNameSurrogate)


def _is_link(st: os.stat_result) -> bool:
    """A link: a symlink, or on Windows a reparse point that stands for somewhere else (a symlink, a junction, a
    mount point). Windows marks other files as reparse points too, and those hold their own data: OneDrive's
    (and other sync apps') cloud files, IO_REPARSE_TAG_CLOUD_*, and deduplicated files. Treating those as links
    refused every browser download into a OneDrive folder, whose files OneDrive marks as it syncs them (issue #32).
    A reparse point whose tag can't be read is still taken as a link."""
    if stat.S_ISLNK(st.st_mode):
        return True
    if not getattr(st, "st_file_attributes", 0) & _REPARSE:
        return False
    tag = getattr(st, "st_reparse_tag", 0)
    return not tag or bool(tag & _NAME_SURROGATE)


def _final_path(fd: int) -> str | None:
    """Windows: the real, fully resolved path of an open file. None elsewhere, or if it can't be found."""
    if sys.platform != "win32":
        return None
    import ctypes
    import msvcrt
    buf = ctypes.create_unicode_buffer(32768)
    n = ctypes.windll.kernel32.GetFinalPathNameByHandleW(msvcrt.get_osfhandle(fd), buf, 32768, 0)
    if not n:
        return None
    path = buf.value
    if path.startswith("\\\\?\\UNC\\"):      # \\?\UNC\server\share\... -> \\server\share\...
        return "\\\\" + path[8:]
    return path.removeprefix("\\\\?\\")


def _same_place(a: str, b: Path) -> bool:
    """Do two paths name the same place (case and separators as the system compares them)?"""
    return os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(str(b)))


def open_part(path: Path, resume: bool):
    """Open a download's .part file for writing: a fresh file created exclusively, or (resume) the existing one.
    Never follows a link. Returns (file object, identity), identity being what move_into_place checks."""
    base = os.O_WRONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0) | getattr(os, "O_CLOEXEC", 0)
    if resume:
        flags = base | os.O_APPEND
    else:
        try:
            os.unlink(path)     # whatever is there, a link included, is removed, never followed
        except FileNotFoundError:
            pass
        flags = base | os.O_CREAT | os.O_EXCL
    try:
        fd = os.open(path, flags, 0o600)
    except OSError as e:
        raise UnsafePath(f"{path.name} couldn't be opened safely ({e.strerror or e})") from None
    try:
        st, here = os.fstat(fd), os.stat(path, follow_symlinks=False)
        real = _final_path(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or _is_link(here)
                or (st.st_dev, st.st_ino) != (here.st_dev, here.st_ino)
                or (real is not None and not _same_place(real, path.resolve()))):
            raise UnsafePath(f"{path.name} isn't a plain file of its own, so it wasn't written")
    except BaseException:
        os.close(fd)
        raise
    return os.fdopen(fd, "ab" if resume else "wb"), (st.st_dev, st.st_ino)


def move_into_place(part: Path, dest: Path, identity: tuple) -> None:
    """Rename a finished .part file to its final name, provided it's still the very file that was written."""
    here = os.stat(part, follow_symlinks=False)
    if _is_link(here) or (here.st_dev, here.st_ino) != identity:
        raise UnsafePath(f"{part.name} was replaced while downloading, so it wasn't used")
    from . import previous
    previous.keep(dest)   # the file an update replaces is kept, as a previous version (hoard/previous.py)
    os.replace(part, dest)
    now = os.stat(dest, follow_symlinks=False)
    if _is_link(now) or (now.st_dev, now.st_ino) != identity:
        os.unlink(dest)   # something was swapped in between the check and the rename: remove it, never follow it
        raise UnsafePath(f"{dest.name} was replaced while being saved, so it was removed")


def open_under(root: Path, rel: str):
    """Open a plain file inside root for reading, without following a link anywhere below root.
    Returns a binary file object, or raises UnsafePath."""
    parts = [p for p in rel.split("/") if p]
    if not parts or not valid_rel(rel):
        raise UnsafePath("not a plain relative path")
    if os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"):
        folder = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            for name in parts[:-1]:
                inner = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=folder)
                os.close(folder)
                folder = inner
            fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0), dir_fd=folder)
        except OSError:
            raise UnsafePath("not a plain file inside the folder") from None
        finally:
            os.close(folder)
    else:   # Windows: open, then confirm the file really is where it should be
        path = Path(root).resolve().joinpath(*parts)
        try:
            fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0))
        except OSError:
            raise UnsafePath("not a plain file inside the folder") from None
        real = _final_path(fd)
        if real is None or not _same_place(real, path):
            os.close(fd)
            raise UnsafePath("that file is somewhere else than it appears")
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise UnsafePath("not a plain file")
    return os.fdopen(fd, "rb")


# ----------------------------------------------------------------------------- pages you saved

# Read with Python's HTML parser and written out again, rather than cleaned with patterns: a pattern can always
# miss some way of writing a tag (<SCRIPT>, </script >, </script\t\nfoo>, a tag split over lines), and the
# parser reads tags much as a browser does. Everything written out is either a tag rebuilt from what the parser
# read, with its attributes quoted and escaped again, or text escaped again, so the browser reading the result
# sees the same tags the parser saw.

_DROP_WITH_CONTENT = {"script", "iframe", "object", "noembed", "noframes"}   # removed along with everything inside
_NESTS = {"object"}   # the others are text to a browser until their first end tag, so they can't hold another
_DROP_TAG = {"frame", "embed", "base", "applet", "portal", "frameset"}     # removed; what's inside them stays
_URL_ATTRS = {"href", "src", "action", "formaction", "xlink:href", "data", "poster", "background", "codebase",
              "cite", "longdesc", "lowsrc", "dynsrc", "manifest", "ping", "srcset",
              # SVG animation can set any attribute (href included) to these values
              "to", "from", "values", "by"}
_BAD_SCHEMES = ("javascript:", "vbscript:", "livescript:", "mocha:", "data:text/html")
_RAW_TEXT = {"style"}   # the parser reads what's inside as text, but inside SVG a browser reads it as markup


def _bad_link(value: str) -> bool:
    """Would this attribute value run something when followed? Browsers ignore spaces and control characters
    anywhere in a link's scheme, and letter case, so they're ignored here too."""
    squeezed = "".join(c for c in value[:200] if c > " " and c != "\x7f").lower()
    return squeezed.startswith(_BAD_SCHEMES)


class _Inert(HTMLParser):
    """Writes out the page it's fed with everything that could run left out (see inert_html)."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.out: list[str] = []
        self.skip: list[str] = []   # the elements being left out, innermost last, while inside one
        self.raw: str | None = None   # the raw-text element being written, while inside one

    def _attrs(self, attrs) -> str:
        """A tag's attributes as kept: event handlers and nonsense names left out, and links that could run code made
        harmless."""
        kept = []
        for name, value in attrs:
            name = (name or "").lower()
            if (not name or name.startswith("on") or name in ("srcdoc", "formaction")
                    or not all(c.isalnum() or c in "-_:." for c in name)):
                continue   # event handlers (onerror=, onload=, ...), a frame's own page, and nonsense names
            value = "" if value is None else value
            if name in _URL_ATTRS and _bad_link(value):
                value = "about:blank#"
            if name == "attributename" and value.strip().lower().startswith("on"):
                continue   # SVG animation that would set an event handler
            kept.append(f' {name}="{html.escape(value, quote=True)}"')
        return "".join(kept)

    def _dropped(self, tag: str, attrs) -> bool:
        """Is this tag left out (a frame, an embed, a base, a meta refresh), what's inside it kept?"""
        if tag in _DROP_TAG:
            return True
        if tag == "meta" and any((n or "").lower() == "http-equiv" for n, _ in attrs):
            return True   # <meta http-equiv="refresh"> and the like
        return False

    def handle_starttag(self, tag, attrs):
        """An opening tag: kept with safe attributes, left out, or (a script, say) left out with everything inside
        it."""
        if self.skip:
            if tag == self.skip[-1] and tag in _NESTS:
                self.skip.append(tag)
            return
        if tag in _DROP_WITH_CONTENT:
            self.skip.append(tag)
            return
        if self._dropped(tag, attrs):
            return
        self.out.append(f"<{tag}{self._attrs(attrs)}>")
        if tag in _RAW_TEXT:
            self.raw = tag

    def handle_startendtag(self, tag, attrs):
        """A self-closing tag, kept as it was written, with safe attributes, unless it's one left out."""
        if self.skip or tag in _DROP_WITH_CONTENT or self._dropped(tag, attrs):
            return
        self.out.append(f"<{tag}{self._attrs(attrs)} />")   # written as it was, so it's read as it would have been

    def handle_endtag(self, tag):
        """A closing tag: kept, unless its opening tag was left out."""
        if self.skip:
            if tag == self.skip[-1]:
                self.skip.pop()
            return
        if tag in _DROP_WITH_CONTENT or tag in _DROP_TAG:
            return
        if tag == self.raw:
            self.raw = None
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        """Text: escaped, so none of it can be read as a tag (CSS kept as it is, but for <)."""
        if self.skip:
            return
        if self.raw:   # CSS, written as read except for "<": no tag can start inside it, whichever way it's read
            self.out.append(data.replace("<", "&lt;"))
        else:
            self.out.append(html.escape(data, quote=False))

    def handle_entityref(self, name):
        """A named character (&amp;), kept when it's a real name, escaped otherwise."""
        if not self.skip:
            self.out.append(f"&{name};" if name.isalnum() else html.escape(f"&{name}", quote=False))

    def handle_charref(self, name):
        """A numbered character (&#39;), kept when it's a real number, escaped otherwise."""
        if not self.skip:
            self.out.append(f"&#{name};" if name.isalnum() else html.escape(f"&#{name}", quote=False))

    def handle_decl(self, decl):
        """The page's doctype, kept."""
        if not self.skip and decl.lower().startswith("doctype") and ">" not in decl:
            self.out.append(f"<!{decl}>")

    def unknown_decl(self, data):
        """CDATA (text inside SVG), kept as escaped text; anything else left out."""
        if not self.skip and data.startswith("CDATA[") and "]]>" not in data:   # text inside SVG
            self.out.append(html.escape(data[6:], quote=False))

    # comments and processing instructions are left out: nothing in a saved page needs them


def inert_html(page_html: str) -> str:
    """A saved page with everything that could run removed: scripts, frames and plugins, inline event handlers
    (onerror=, onload=, ...), javascript: links, <base> and <meta http-equiv>. Imported pages are also opened
    with scripts switched off; this is the second layer."""
    parser = _Inert()
    parser.feed(page_html)
    parser.close()
    return "".join(parser.out)


def offline_page(browser):
    """A page for reading a saved file: scripts off, and no network at all."""
    page = browser.new_context(java_script_enabled=False, service_workers="block").new_page()
    page.route("**/*", lambda route: route.abort())
    return page


# ----------------------------------------------------------------------------- diagnostics

_SCRUB = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[email]"),
    (re.compile(r'(?i)(<input\b[^>]*?\bvalue=)(["\'])[^"\']*\2'), r"\1\2[value]\2"),     # form values: keys, codes
    (re.compile(r'(?i)(<meta\b[^>]*?name=["\']csrf[^"\']*["\'][^>]*?content=)(["\'])[^"\']*\2'), r"\1\2[token]\2"),
    (re.compile(r"((?:\\?/)download(?:\\?/))[A-Za-z0-9_-]{6,}"), r"\1[key]"),              # download keys (itch.io)
    (re.compile(r'(?i)([?&][\w.%-]+=)[^&"\'\s<>#]+'), r"\1[value]"),                    # every URL query value
    (re.compile(r'(?i)(data-[\w-]*(?:key|token|id|encrypted)[\w-]*=)(["\'])[^"\']*\2'), r"\1\2[value]\2"),
    (re.compile(r"\b[A-Za-z0-9_-]{32,}\b"), "[token]"),                                 # long opaque tokens
]


def scrub(text: str) -> str:
    """A page with the personal and secret parts replaced: email addresses, form values (license keys, codes),
    security tokens, download keys, every URL query value (signed download addresses) and long opaque tokens. The
    page's structure, which is what troubleshooting needs, is kept."""
    for pattern, replacement in _SCRUB:
        text = pattern.sub(replacement, text)
    return text


def save_browser_download(dl, folder: Path, fname: str) -> Path:
    """Save a download the browser made, into folder/fname. The browser writes it into a new private folder first
    (created by Hoard with only-you permissions), and only that very file is then moved into place."""
    folder.mkdir(parents=True, exist_ok=True)
    private = Path(tempfile.mkdtemp(prefix=".hoard-", dir=folder))
    try:
        staged = private / "download"
        dl.save_as(str(staged))
        if dl.failure():
            raise RuntimeError(f"the download failed ({dl.failure()})")
        here = os.stat(staged, follow_symlinks=False)
        if _is_link(here) or not stat.S_ISREG(here.st_mode):
            raise UnsafePath(f"{fname} wasn't saved as a plain file")
        move_into_place(staged, folder / fname, (here.st_dev, here.st_ino))
        return folder / fname
    finally:
        _remove_staging(private)


def _remove_staging(private: Path) -> None:
    """Remove a download's private staging folder. A sync app such as OneDrive can hold a new folder open for a
    moment, and a folder that stays behind is harmless (the next download makes a new one), so that's no reason
    to call a finished download failed."""
    for attempt in range(10):
        try:
            for leftover in private.glob("*"):
                leftover.unlink(missing_ok=True)
            private.rmdir()
            return
        except FileNotFoundError:
            return
        except OSError:
            time.sleep(0.2)


def no_link(path: Path) -> Path:
    """Remove a symlink planted where a file is about to be written, so writing can't follow it."""
    if path.is_symlink():
        path.unlink()
    return path


def safe_join(root: Path, rel: str, resolved: Path | None = None) -> Path | None:
    """Resolve a /-separated path inside root; None if it would escape root. resolved: root resolved already, by a
    caller joining many paths to one folder (each file of a product: issue #476)."""
    parts = [s for s in rel.replace("\\", "/").split("/") if s not in ("", ".", "..")]
    try:
        base = resolved or root.resolve()
        p = (_straight(base, parts) if parts else None) or base.joinpath(*parts).resolve()
    except (OSError, ValueError):
        return None
    return p if p == base or base in p.parents else None


def contained_rel(root: Path, rel: str) -> str | None:
    """rel, a plain /-separated path (see valid_rel), rebuilt from a normalised full path proven to be inside root.
    None when it isn't plain or would lead outside root.

    This is a check on the path's text: it doesn't follow links, which is left to open_under, so a link inside
    root is still refused there. What's returned is made from the checked path, not from the path asked for.
    """
    if not valid_rel(rel):
        return None
    base = os.path.normpath(os.path.abspath(root))
    full = os.path.normpath(os.path.join(base, *rel.split("/")))
    prefix = base if base.endswith(os.sep) else base + os.sep
    if not full.startswith(prefix):
        return None
    return full[len(prefix):].replace(os.sep, "/")


def header_safe(value) -> str:
    """A response header's name or value, refused if it has a line break (which would let it start another header
    or the body: HTTP response splitting). Every header Hoard's server sends goes through this."""
    text = str(value)
    if "\r" in text or "\n" in text or "\x00" in text:
        raise ValueError("a response header can't contain a line break")
    return text.replace("\r", "").replace("\n", "")
