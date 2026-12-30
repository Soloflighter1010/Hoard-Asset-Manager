"""Every request Hoard makes for a store's pages, data or files goes through here.

The rules, checked for every hop, including each redirect, which is followed one at a time rather than automatically:

- https only. No plain http, no other schemes, no user names in addresses, no system proxies or .netrc logins.
- Public addresses only. The host is looked up once, every address it gives must be public (not this computer,
  your network, link-local or reserved), and the connection goes to exactly the address that was checked, so a
  name can't answer the check with one address and the connection with another (DNS rebinding).
- A store's cookies only go to that store's own sites. Any other host (a file CDN, a storage bucket) is fetched
  with a separate session that has no cookies at all.

Images from stores' public CDNs have their own small fetcher with the same address rules (safety.fetch_public).
"""
from __future__ import annotations

import http.cookiejar
import json
import os
import re
import ssl
import threading
import time
import weakref
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.connection import HTTPSConnection
from urllib3.connectionpool import HTTPSConnectionPool

from . import pace
from .browser import _on_sites
from .safety import _connect_public, move_into_place, note_connection, open_part

try:
    from tqdm import tqdm
except ImportError:  # progress bars are optional
    tqdm = None

MAX_HOPS = 8

# Tests only: origins ("http://127.0.0.1:9300") excused from the https and public-address checks, so stand-in stores
# on this computer can be used. The store-site and cookie rules still apply to them. Never set by Hoard itself; a
# security test checks it's empty.
_TEST_ORIGINS: set[str] = set()


class UnsafeRequest(Exception):
    """A request, or a redirect, that Hoard refuses to make."""


class Incomplete(RuntimeError):
    """A download that stopped before the whole file came (the connection dropped part way): its .part file is kept,
    so trying it again carries on from there rather than counting as the store turning it away."""


class _PublicConnection(HTTPSConnection):
    """An HTTPS connection that reaches only an address checked to be public, then verifies the certificate
    for the host name as usual."""

    def _new_conn(self):
        """Connect to exactly the checked public address (noted as this lane's, for Force stop)."""
        sock = _connect_public(self._dns_host, self.port, self.timeout)
        note_connection(self)
        return sock


class _PublicPool(HTTPSConnectionPool):
    """A connection pool whose connections only ever go to public addresses, checked as they connect."""
    ConnectionCls = _PublicConnection


_TLS: "ssl.SSLContext | None" = None
_TLS_LOCK = threading.Lock()


def _tls() -> ssl.SSLContext:
    """The certificates Hoard's requests trust: the system's (Windows' own store, most Linux) and certifi's, as
    safety.tls_context, which Hoard's other requests use. requests on its own trusts certifi's alone, so where security
    software or a VPN looks inside secure connections with a certificate of its own (one it put in the system's store),
    every VPM repository failed its certificate check while the Creator Companion, ALCOM and the browser reached them.
    One of its own, made once: urllib3 sets the connection's checks on the context it's given."""
    global _TLS
    with _TLS_LOCK:
        if _TLS is None:
            context = ssl.create_default_context()
            try:
                import certifi
                context.load_verify_locations(cafile=certifi.where())
            except (ImportError, OSError, ssl.SSLError):
                pass   # the system's certificates alone
            _TLS = context
        return _TLS


class _PublicAdapter(HTTPAdapter):
    """requests' adapter, with every https connection going through the public-only connection, its certificate
    checked against the system's certificates and certifi's (_tls)."""

    def init_poolmanager(self, *args, **kwargs):
        """Use the public-address pool for every https connection."""
        super().init_poolmanager(*args, **kwargs)
        self.poolmanager.pool_classes_by_scheme = {"https": _PublicPool}

    def build_connection_pool_key_attributes(self, request, verify, cert=None):
        """Every connection checks the certificate: against _tls's certificates, or (the tests' stand-in sites) a
        file of them given as verify, in a context of its own so _tls's is never changed. Never unchecked."""
        host_params, pool_kwargs = super().build_connection_pool_key_attributes(request, verify, cert)
        if verify is True:
            pool_kwargs["ssl_context"] = _tls()
        elif isinstance(verify, str) and verify:
            pool_kwargs["ssl_context"] = ssl.create_default_context(cafile=verify)
        else:
            raise UnsafeRequest("Hoard always checks a site's certificate")
        return host_params, pool_kwargs

    def cert_verify(self, conn, url, verify, cert):
        """As requests does, except that with verify=True it doesn't name certifi's file, which urllib3 would then
        load into the connection's context: _tls's certificates are already in it."""
        if verify is not True and not (isinstance(verify, str) and verify):
            raise UnsafeRequest("Hoard always checks a site's certificate")
        super().cert_verify(conn, url, verify, cert)
        if verify is True:
            conn.ca_certs = conn.ca_cert_dir = None


class _Refuse(HTTPAdapter):
    """For every scheme but https: refuse."""

    def send(self, request, **kwargs):
        """Refuse a plain http request."""
        raise UnsafeRequest(f"refused a plain {urlparse(request.url).scheme} request")


def session(user_agent: str = "") -> requests.Session:
    """A new session that only makes https requests to public addresses, ignoring system proxies and .netrc."""
    s = requests.Session()
    s.trust_env = False
    # (Redirects are never followed by requests itself: every call passes allow_redirects=False and follows them
    # one checked hop at a time. Don't set max_redirects = 0 here: requests checks it even then, and would refuse
    # every redirect answer outright.)
    s.mount("https://", _PublicAdapter())
    s.mount("http://", _Refuse())
    if user_agent:
        s.headers["User-Agent"] = user_agent
    return s


class _NoCookies(http.cookiejar.DefaultCookiePolicy):
    """Keeps no cookie at all: the session for other sites stays cookie-free however many requests it makes."""

    def set_ok(self, cookie, request):
        """Refuse every cookie (a request to a host that isn't the store's goes without any)."""
        return False


def _anon_for(store_sess: requests.Session) -> requests.Session:
    """The cookie-free session for hops off a store's own sites (a file host it sends you to), made once per store
    session and reused, so each request doesn't open (and leave open) connections of its own. Closed with it."""
    anon = getattr(store_sess, "__dict__", {}).get("_hoard_anon")
    agent = store_sess.headers.get("User-Agent", "")
    if anon is None:
        anon = session(agent)
        anon.cookies.set_policy(_NoCookies())
        try:
            store_sess._hoard_anon = anon
            weakref.finalize(store_sess, anon.close)
        except (AttributeError, TypeError):
            pass   # (a session that can't carry it: this request's own, as before)
    elif agent:
        anon.headers["User-Agent"] = agent
    return anon


def _test_origin(url: str) -> bool:
    """Is this address one the tests' stand-in stores use (excused from the https and public-address rules)?"""
    u = urlparse(url)
    return f"{u.scheme}://{u.netloc}" in _TEST_ORIGINS


def check_hop(url: str) -> None:
    """Refuse anything but a plain https address (addresses themselves are checked when connecting)."""
    if _test_origin(url):
        return
    u = urlparse(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password:
        raise UnsafeRequest(f"refused {u.scheme or 'an'} address {u.hostname or url[:60]!r}: only https is allowed")


def _send(store_sess: requests.Session, anon: requests.Session, url: str, sites, **kwargs) -> requests.Response:
    """One hop: the store's session for its own sites, the cookie-free one for anything else (kept to Jinxxy's limit:
    pace.py)."""
    check_hop(url)
    pace.sending(url)
    host = urlparse(url).hostname or ""
    sess = store_sess if _on_sites(host, sites) else anon
    if _test_origin(url):   # tests only: stand-in stores on this computer, plain http
        plain = requests.Session()
        plain.trust_env = False
        plain.cookies = sess.cookies
        plain.headers.update(sess.headers)
        sess = plain
    return sess.get(url, allow_redirects=False, **kwargs)


def get(store_sess: requests.Session, url: str, sites, *, stay_on_sites: bool = True, follow: bool = True,
        **kwargs) -> requests.Response:
    """GET a store page or API, following redirects one checked hop at a time. With stay_on_sites (the default for
    pages and APIs), a redirect off the store's own sites is refused rather than followed. With follow=False,
    the first answer is returned as it is, redirect or not."""
    anon = _anon_for(store_sess)
    timeout = kwargs.pop("timeout", 60)
    for _ in range(MAX_HOPS):
        r = _send(store_sess, anon, url, sites, timeout=timeout, **kwargs)
        if not r.is_redirect or not follow:
            return r
        nxt = urljoin(url, r.headers.get("Location", ""))
        r.close()
        if stay_on_sites and not _on_sites(urlparse(nxt).hostname or "", sites):
            raise UnsafeRequest(f"{urlparse(url).hostname} redirected off its own site, to {urlparse(nxt).hostname}")
        kwargs.pop("params", None)   # the redirect's address already says what it wants
        url = nxt
    raise UnsafeRequest("too many redirects")


def send(method: str, url: str, user_agent: str = "", **kwargs) -> requests.Response:
    """One request to a site that isn't a store's (Hoard's share server: shortlinks.py), of any method: https to a
    public address only, with no cookies, and no redirect followed. The answer is read in full."""
    check_hop(url)
    if _test_origin(url):   # tests only: a stand-in server on this computer, plain http
        sess = requests.Session()
        sess.trust_env = False
    else:
        sess = session(user_agent)
    with sess:
        r = sess.request(method, url, allow_redirects=False, **kwargs)
        r.content   # (read now: the session closes)
        return r


def fetch(url: str, headers: dict | None = None, carry: dict | None = None, user_agent: str = "",
          **kwargs) -> requests.Response:
    """GET a site that isn't a store's (a VPM repository and the files it lists: vpm/fetch.py), with no cookies,
    following redirects one checked hop at a time. headers (a repository's key, say) go to the first address's
    host only, never to a host it redirects to; carry goes to every host. The answer isn't read: use it in a with."""
    host = urlparse(url).hostname
    sess = session(user_agent)
    try:
        for _ in range(MAX_HOPS):
            check_hop(url)
            hop = dict(carry or {}, **(headers or {} if urlparse(url).hostname == host else {}))
            if _test_origin(url):   # tests only: a stand-in server on this computer, plain http
                plain = requests.Session()
                plain.trust_env = False
                plain.headers.update(sess.headers)
                r = plain.get(url, headers=hop, allow_redirects=False, **kwargs)
            else:
                r = sess.get(url, headers=hop, allow_redirects=False, **kwargs)
            if not r.is_redirect:
                weakref.finalize(r, sess.close)   # (the session lives as long as the answer being read)
                return r
            url = urljoin(url, r.headers.get("Location", ""))
            r.close()
    except BaseException:
        sess.close()
        raise
    sess.close()
    raise UnsafeRequest("too many redirects")


def _content_range(r: requests.Response) -> tuple[int, int, int | None] | None:
    """A 206 answer's Content-Range, as (first byte, last byte, the whole file's size or None), or None when it has
    none that makes sense."""
    m = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+|\*)", (r.headers.get("Content-Range") or "").strip())
    if not m:
        return None
    first, last, whole = int(m[1]), int(m[2]), None if m[3] == "*" else int(m[3])
    return None if last < first or (whole is not None and last >= whole) else (first, last, whole)


def _whole_size(r: requests.Response) -> int | None:
    """The file's size from a 416 answer's Content-Range ("bytes */1234"), or None."""
    m = re.fullmatch(r"bytes \*/(\d+)", (r.headers.get("Content-Range") or "").strip())
    return int(m[1]) if m else None


def _length(r: requests.Response) -> int | None:
    """The size a response says it has (Content-Length), or None."""
    try:
        n = int(r.headers.get("Content-Length") or "")
    except ValueError:
        return None
    return n if n >= 0 else None


STALL_SECONDS = 120    # a download that sends nothing for this long has stalled: it's stopped (and tried again)
PROGRESS_EVERY = 1.0   # seconds between progress reports while downloading


def download(store_sess: requests.Session, url: str, dest: Path, sites, desc: str = "", progress=None,
             verify=None) -> int:
    """Download url to dest through a .part file (resuming one left from last time), following redirects one checked
    hop at a time. Returns the file's size. Refuses anything that isn't https to a public address.

    A .part file is only added to when the store answers with exactly the part that follows it (206, Content-Range
    starting where the .part file ends), and only counts as finished when the store says the file ends there (416,
    Content-Range naming that size). Anything else starts the file again rather than joining two different ones. A
    file is only put in place once it's as long as the store said it would be; otherwise the .part file is kept, and
    the next sync resumes it. The file's own bytes are asked for (no compression), so every size is exact.

    A store that sends nothing for STALL_SECONDS is given up on (the .part file is kept). progress(bytes so far,
    whole size or None) is called as the file starts coming in and every PROGRESS_EVERY seconds after; it may raise
    to stop. verify(path of the finished .part file), when given, is called before the file is put in place; it may
    raise to refuse it (a checksum that doesn't match), and then the .part file is deleted and the file already in
    place, if any, is left as it was."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    anon = _anon_for(store_sess)
    try:
        have = os.stat(part, follow_symlinks=False).st_size if part.is_file() and not part.is_symlink() else 0
    except OSError:
        have = 0
    # what the .part file is part of (the store's ETag or Last-Modified, and the whole size), kept beside it: a
    # resume asks for the rest only if the file is still that one (If-Range), so a creator's new upload under the
    # same name is downloaded whole rather than joined onto the old one's start
    known = _part_info(part) if have else {}
    for _ in range(MAX_HOPS):
        validator = known.get("etag") or known.get("modified") if have else None
        r = _send(store_sess, anon, url, sites, stream=True, timeout=(20, STALL_SECONDS),
                  headers={"Accept-Encoding": "identity", **({"Range": f"bytes={have}-"} if have else {}),
                           **({"If-Range": validator} if validator else {})})
        with r:
            if r.is_redirect:
                url = urljoin(url, r.headers.get("Location", ""))
                continue
            if have and r.status_code == 416:   # nothing past the end of the .part file
                if _whole_size(r) == have:      # and the store says the file ends there: the .part file is all of it
                    fh, identity = open_part(part, resume=True)
                    fh.close()
                    _check(part, verify)
                    move_into_place(part, dest, identity)
                    return dest.stat().st_size
                have = 0    # the file on the store isn't the one the .part file was part of: start again
                continue
            encoded = r.headers.get("Content-Encoding", "identity").lower() != "identity"
            span = _content_range(r) if r.status_code == 206 else None
            if r.status_code == 206 and (span is None or span[0] != have or encoded
                                         or (known.get("size") and span[2] is not None and span[2] != known["size"])):
                if not have:
                    raise RuntimeError("the store sent only part of the file, in a way that can't be checked")
                have = 0    # not the part that follows the .part file (or a file of another size now): the whole file
                continue
            resume = r.status_code == 206 and have > 0
            if r.status_code != 206:
                r.raise_for_status()
                have = 0    # the whole file, from the start
            if r.headers.get("Content-Type", "").startswith("text/html") and not dest.suffix.lower().startswith(".htm"):
                raise RuntimeError("store returned a web page instead of the file (file may be unavailable)")
            length = _length(r)
            if encoded:
                expected = None     # compressed on the way despite asking not to: its length isn't the file's
            elif span and span[2] is not None:
                expected = span[2]
            else:
                expected = have + length if length is not None else None
            bar = tqdm(total=expected, initial=have, unit="B", unit_scale=True, unit_divisor=1024,
                       desc=desc[:40], leave=False) if tqdm else None
            written = have
            fh, identity = open_part(part, resume=resume)
            if not resume:   # a new .part file: note which file it's part of, for resuming it
                known = {"etag": _strong_etag(r), "modified": r.headers.get("Last-Modified"), "size": expected}
                _save_part_info(part, known)
            said = time.monotonic()
            with fh:
                if progress:
                    progress(written, expected)
                for chunk in r.iter_content(1 << 18):   # a piece at a time, so progress (and Stop) come often
                    fh.write(chunk)
                    written += len(chunk)
                    if bar:
                        bar.update(len(chunk))
                    if progress and time.monotonic() - said >= PROGRESS_EVERY:
                        said = time.monotonic()
                        progress(written, expected)
            if bar:
                bar.close()
            if expected is not None and written != expected:
                raise Incomplete(f"the download stopped at {written} of {expected} bytes; the next sync resumes it")
            _check(part, verify)
            move_into_place(part, dest, identity)
            _info_path(part).unlink(missing_ok=True)
            return dest.stat().st_size
    raise UnsafeRequest("too many redirects")


def _check(part: Path, verify) -> None:
    """Run verify on a finished .part file. When it refuses the file, the .part file (and what's noted about it)
    goes, so the next try downloads the file whole rather than resuming the bad one."""
    if verify is None:
        return
    try:
        verify(part)
    except Exception:
        part.unlink(missing_ok=True)
        _info_path(part).unlink(missing_ok=True)
        raise


def _info_path(part: Path) -> Path:
    """Where what the store said about a half-downloaded file is kept, beside its .part."""
    return part.with_name(part.name + "-info")


def _strong_etag(r) -> str | None:
    """The response's ETag when it can be used with If-Range (a weak one, W/"...", can't)."""
    tag = (r.headers.get("ETag") or "").strip()
    return tag if tag.startswith('"') and len(tag) <= 300 else None


def _part_info(part: Path) -> dict:
    """What a .part file was part of, as noted when it was started; {} for one started before Hoard noted it."""
    try:
        raw = json.loads(_info_path(part).read_text("utf-8")[:2000])
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict):
        return {}
    size = raw.get("size")
    return {"etag": raw.get("etag") if isinstance(raw.get("etag"), str) else None,
            "modified": raw.get("modified") if isinstance(raw.get("modified"), str) else None,
            "size": size if isinstance(size, int) and not isinstance(size, bool) else None}


def _save_part_info(part: Path, info: dict) -> None:
    """Keep what the store said about a file being downloaded (its ETag, date and size), to resume it only if it's the
    same file."""
    try:
        _info_path(part).write_text(json.dumps(info), "utf-8")
    except OSError:
        pass   # resuming falls back to checking the size
