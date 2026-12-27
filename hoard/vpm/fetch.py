"""Fetching repositories and packages, through egress.fetch: https to public addresses only, as every request Hoard
makes.

A repository can ask for headers (a key for a private repository, say), and a package can add its own. They go to
the address's own host only: a redirect to another host (GitHub sends its release files to a storage host) is
followed without them, so a key never reaches a host it wasn't meant for.
"""
from __future__ import annotations

import hashlib
import os
import socket
import ssl
import time
from pathlib import Path

import requests

from .. import __version__, egress

# VRChat's package server refuses a request whose user agent doesn't name the program, its version and where to
# find it
USER_AGENT = f"Hoard/{__version__} (Hoard Asset Manager; +https://github.com/Soloflighter1010/Hoard-Asset-Manager)"
STALL_SECONDS = 120


class FetchError(Exception):
    """A repository or package that couldn't be fetched, in words to show."""


def get_json_bytes(url: str, headers: dict | None = None, etag: str | None = None,
                   max_bytes: int = 64 << 20, timeout: int = 60) -> tuple[bytes | None, str | None]:
    """A repository's listing: (its bytes, its ETag), or (None, the ETag) when it hasn't changed since etag."""
    want = dict(headers or {})
    if etag:
        want["If-None-Match"] = etag
    try:
        with egress.fetch(url, want, None, USER_AGENT, stream=True, timeout=(20, timeout)) as r:
            if etag and r.status_code == 304:
                return None, etag
            if r.status_code >= 400:
                raise FetchError(f"the server answered {r.status_code}")
            data = bytearray()
            for chunk in r.iter_content(1 << 16):
                data += chunk
                if len(data) > max_bytes:
                    raise FetchError("the listing is larger than any real one")
            return bytes(data), r.headers.get("ETag")
    except egress.UnsafeRequest as e:
        raise FetchError(str(e)) from None
    except requests.RequestException as e:
        raise FetchError(_why(e)) from None


def download(url: str, dest: Path, headers: dict | None = None, max_bytes: int = 4 << 30, progress=None) -> str:
    """Download a package's zip to dest (through dest.part), returning its SHA-256. progress(bytes, whole or None)
    is called as it comes in, and may raise to stop."""
    part = dest.with_name(dest.name + ".part")
    sha = hashlib.sha256()
    try:
        with egress.fetch(url, headers, {"Accept-Encoding": "identity"}, USER_AGENT, stream=True,
                          timeout=(20, STALL_SECONDS)) as r:
            if r.status_code >= 400:
                raise FetchError(f"the server answered {r.status_code}")
            try:
                whole = int(r.headers.get("Content-Length") or "")
            except ValueError:
                whole = None
            if whole is not None and whole > max_bytes:
                raise FetchError("the package is larger than any real one")
            dest.parent.mkdir(parents=True, exist_ok=True)
            got, said = 0, 0.0
            with open(part, "wb") as fh:
                for chunk in r.iter_content(1 << 18):
                    fh.write(chunk)
                    sha.update(chunk)
                    got += len(chunk)
                    if got > max_bytes:
                        raise FetchError("the package is larger than any real one")
                    if progress and time.monotonic() - said >= 0.5:
                        said = time.monotonic()
                        progress(got, whole)
            if whole is not None and got != whole:
                raise FetchError(f"the download stopped at {got} of {whole} bytes")
        os.replace(part, dest)
    except egress.UnsafeRequest as e:
        raise FetchError(str(e)) from None
    except requests.RequestException as e:
        raise FetchError(_why(e)) from None
    finally:
        part.unlink(missing_ok=True)
    return sha.hexdigest()


def _why(e: Exception) -> str:
    """Why a repository or a download couldn't be fetched, in plain words. Each failing connection is "Max retries
    exceeded" to requests, so without looking deeper a certificate that couldn't be checked, or a firewall's block,
    read as "is this computer online?" for every repository at once, though the computer was."""
    from ..net import blocked_here, is_network_error, plain_error
    chain, stack, seen = [], [e], set()   # (the error and what's inside it: requests' wraps urllib3's wraps ssl's)
    while stack and len(chain) < 30:
        x = stack.pop(0)
        if not isinstance(x, BaseException) or id(x) in seen:
            continue
        seen.add(id(x))
        chain.append(x)
        stack += [x.__cause__, getattr(x, "reason", None), *(getattr(x, "args", None) or ()), x.__context__]
    text = " ".join(str(x) for x in chain)
    for x in chain:   # (Hoard's own refusals, as they say them: a DNS filter's block, an address on your network,
                      # a retired store's site)
        said = str(x)
        if isinstance(x, OSError) and not isinstance(x, requests.RequestException) \
                and ("points at an address on this computer" in said or "Hoard doesn't connect" in said
                     or "is blocked by a DNS filter" in said):
            return said[:300]
    if any(isinstance(x, ssl.SSLCertVerificationError) for x in chain) or "CERTIFICATE_VERIFY_FAILED" in text:
        return ("its security certificate couldn't be checked (security software or a VPN that looks inside secure "
                "connections can do this: allow Hoard through it, or turn that off for Hoard)")
    if blocked_here(chain[0]):
        return ("something on this computer stopped Hoard connecting to it: usually security software (an antivirus's "
                "web protection, or a firewall) or a VPN. Allow Hoard through it (Hoard.exe on Windows)")
    if any(isinstance(x, (ssl.SSLError, requests.exceptions.SSLError)) for x in chain):
        return "a secure connection to it couldn't be made"
    if any(isinstance(x, (requests.exceptions.Timeout, TimeoutError, socket.timeout)) for x in chain):
        return "it didn't answer in time"
    if any(isinstance(x, socket.gaierror) for x in chain) or "getaddrinfo" in text or "Name or service" in text:
        return "its address couldn't be looked up (is this computer online?)"
    if is_network_error(chain[0]):
        return "it couldn't be reached (is this computer online?)"
    return plain_error(chain[0])
