"""Hoard's signed capability policy: which store operations official builds may do (docs/CAPABILITY-POLICY.md).

A marketplace's rules can change after a release ships. A build can only obey a restriction it knows how to obey, so
official builds read a small policy from Hoard's own website, hoard.furryup.link/api/policy.json, with a detached
Ed25519 signature beside it (policy.json.sig) made by a key the build trusts (TRUSTED_KEYS). It names, for a store,
which of its CAPABILITIES are switched off, and the oldest Hoard that may reach stores at all.

What it is and isn't:
- It only restricts. A store a build doesn't reach (stores/policy.py's RETIRED) stays out of reach whatever a policy
  says, and a policy can't switch on anything the build doesn't do.
- It's about reaching stores. Your library, downloads, Local, sets, projects and Hoard for Unity work whatever it
  says, offline or not: nothing is deleted, locked or uninstalled, and Hoard never stops working.
- It carries no account, no ID and nothing about you: the request for it is a plain one, as for any web page.
- Builds without trusted keys (anything built from source, until the maintainer adds the official key) neither
  fetch it nor obey one: stores/policy.py's compiled rules are all there is.

With trusted keys (enforced()), a store operation needs a valid policy: signed by a trusted key, not expired, not
older than one already seen (no replaying an old policy to undo a newer one), issued no more than MAX_VALIDITY
before it expires. It's fetched as Hoard starts, every REFRESH while it runs, and before a store task when it's
older than that; between fetches, the last valid one stays in force until it expires. With none valid, Hoard
doesn't reach stores (and says why), and everything local works as ever. So a restriction reaches a running Hoard
within REFRESH, and one that can't fetch a new policy within MAX_VALIDITY at the most.
"""
from __future__ import annotations

import base64
import hashlib
import json
import threading
import time
from datetime import datetime, timezone

from . import ed25519

HOST = "hoard.furryup.link"
URL = f"https://{HOST}/api/policy.json"
SIG_URL = URL + ".sig"
SCHEMA = "capability-policy-v1.schema.json"
REFRESH = 6 * 3600          # seconds: how often a running Hoard fetches it again
RETRY = 15 * 60             # seconds after a fetch that got no answer before a task tries again (each waits on it)
MAX_VALIDITY = 7 * 86400    # seconds: the longest a policy may say it's valid for (bounds how long a lost one lasts)
SKEW = 10 * 60              # seconds a computer's clock may be ahead of the website's
MAX_POLICY = 64 * 1024      # bytes: a policy is a few hundred
MAX_SIGNATURE = 1024
# What a store can be asked to do online, each switched off by a policy separately (manual_management, what you do
# with what you already have, is never off: a policy may say so, and it changes nothing)
CAPABILITIES = ("authentication", "inventory_sync", "downloads", "metadata_fetch", "wishlist_sync")
LOCAL = "manual_management"
# The keys the official build trusts, by key_id(): base64 of each 32-byte Ed25519 public key. More than one while a
# key is replaced (a policy signed by either checks out); a key is retired by a build that no longer lists it. Empty
# here: the maintainer adds the official key (scripts/capability_policy.py keygen prints the line to add).
TRUSTED_KEYS: dict[str, str] = {}
# What Hoard says when a policy switches something off, by its reason ({store}: the store's name)
REASONS = {
    "MARKETPLACE_POLICY": "{store} doesn't allow apps to do this, so Hoard doesn't.",
    "TEMPORARY": "Hoard has paused this for {store} for now. It's back when Hoard's policy says so.",
}
OTHER_REASON = "Hoard's policy doesn't allow this for {store} at the moment."
NO_POLICY = ("Hoard couldn't check which store tasks it may do: it reads that from its own website "
             f"({HOST}), and has no up-to-date answer. Your library and downloads work as ever; try again once "
             "you're online.")
TOO_OLD = "This version of Hoard no longer reaches stores. Update to {version} or newer to use them again."

_lock = threading.RLock()
_cache: dict = {}   # the policy in force: {"policy", "bytes", "checked_at"}, once read from disk or fetched
_refused: dict = {}   # the files on disk that didn't check out ({"stamp"}): not checked again until they change
_tried: dict = {}     # when a fetch last got no answer ({"at"}): not tried again by a task within RETRY


class PolicyRefused(ValueError):
    """A policy (or its signature) that doesn't check out, and why."""


def key_id(public: bytes) -> str:
    """A public key's ID: the first 16 hex digits of its SHA-256."""
    return hashlib.sha256(public).hexdigest()[:16]


def trusted() -> dict[str, bytes]:
    """The keys this build trusts, by ID (a malformed entry is left out, never trusted)."""
    keys = {}
    for kid, b64 in TRUSTED_KEYS.items():
        try:
            pub = base64.b64decode(b64, validate=True)
        except (ValueError, TypeError):
            continue
        if len(pub) == 32 and key_id(pub) == kid:
            keys[kid] = pub
    return keys


def enforced() -> bool:
    """Whether this build obeys a signed policy: only one that trusts a key (the official build)."""
    return bool(trusted())


def _when(text: str) -> float:
    """A policy's UTC time ("2026-12-02T18:00:00Z") as seconds since 1970."""
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def _no_duplicates(pairs):
    """A JSON object's members, refusing a name given twice."""
    seen = {}
    for k, v in pairs:
        if k in seen:
            raise PolicyRefused(f"{k} is given more than once")
        seen[k] = v
    return seen


def signature_of(sig_bytes: bytes) -> tuple[str, bytes]:
    """The key ID and signature in a policy.json.sig: {"key_id": "<16 hex>", "signature": "<base64 of 64 bytes>"}."""
    if not isinstance(sig_bytes, bytes) or len(sig_bytes) > MAX_SIGNATURE:
        raise PolicyRefused("the signature file isn't one")
    try:
        env = json.loads(sig_bytes.decode("utf-8"), object_pairs_hook=_no_duplicates)
        kid, sig = env["key_id"], base64.b64decode(env["signature"], validate=True)
    except (ValueError, KeyError, TypeError, UnicodeDecodeError) as e:
        raise PolicyRefused(f"the signature file isn't one ({e})") from None
    if set(env) != {"key_id", "signature"} or not isinstance(kid, str) or len(sig) != 64:
        raise PolicyRefused("the signature file isn't one")
    return kid, sig


def check(policy_bytes: bytes, sig_bytes: bytes, now: float | None = None, seen: dict | None = None,
          keys: dict[str, bytes] | None = None) -> dict:
    """A policy, if it checks out: signed (over its exact bytes) by a trusted key, its shape the schema's, valid now,
    for no more than MAX_VALIDITY, and not older than the newest one seen ({"revision", "sha256"}: the same revision
    only with the same bytes). Raises PolicyRefused saying why."""
    from .schema import errors
    from .versions import version_of
    now = time.time() if now is None else now
    keys = trusted() if keys is None else keys
    if not isinstance(policy_bytes, bytes) or len(policy_bytes) > MAX_POLICY:
        raise PolicyRefused("the policy isn't one")
    kid, sig = signature_of(sig_bytes)
    if kid not in keys:
        raise PolicyRefused(f"it's signed by a key this build doesn't trust ({kid[:16]})")
    if not ed25519.verify(keys[kid], policy_bytes, sig):
        raise PolicyRefused("its signature doesn't match it")
    try:
        policy = json.loads(policy_bytes.decode("utf-8"), object_pairs_hook=_no_duplicates)
    except (ValueError, UnicodeDecodeError) as e:
        raise PolicyRefused(f"it isn't JSON ({e})") from None
    problems = errors(policy, SCHEMA)
    if problems:
        raise PolicyRefused("; ".join(problems))
    bad = [s for s in policy["stores"] if not (s.isascii() and s.isalnum() and s == s.lower() and len(s) <= 30)]
    if bad:
        raise PolicyRefused(f"a store's name isn't one: {bad[0][:30]!r}")
    if version_of(policy["minimum_online_version"]) is None:
        raise PolicyRefused("its minimum version isn't a Hoard version")
    issued, expires = _when(policy["issued_at"]), _when(policy["expires_at"])
    if issued > now + SKEW:
        raise PolicyRefused("it was issued in the future (is this computer's clock right?)")
    if expires <= now:
        raise PolicyRefused("it has expired")
    if expires <= issued or expires - issued > MAX_VALIDITY:
        raise PolicyRefused(f"it says it's valid for longer than {MAX_VALIDITY // 86400} days")
    seen = seen or {}
    digest = hashlib.sha256(policy_bytes).hexdigest()
    if policy["policy_revision"] < seen.get("revision", 0):
        raise PolicyRefused(f"it's older (revision {policy['policy_revision']}) than one already seen "
                            f"({seen['revision']})")
    if policy["policy_revision"] == seen.get("revision") and digest != seen.get("sha256"):
        raise PolicyRefused("it differs from the one already seen with the same revision")
    return policy


def _folder():
    """Where the policy in force is kept, as fetched: policy.json and policy.json.sig, byte for byte, and what's
    been seen (state.json)."""
    from .paths import data_dir
    return data_dir() / "capability-policy"


def _seen() -> dict:
    """The newest policy seen ({"revision", "sha256", "checked_at"}), or {} (a file that isn't one counts as none,
    which only ever makes Hoard stricter: a policy then has to check out afresh)."""
    try:
        raw = json.loads((_folder() / "state.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    ok = (isinstance(raw, dict) and type(raw.get("revision")) is int and isinstance(raw.get("sha256"), str)
          and type(raw.get("checked_at")) in (int, float))
    return raw if ok else {}


def _keep(policy_bytes: bytes, sig_bytes: bytes, policy: dict, now: float) -> None:
    """Keep a policy that checked out as the one in force, and note it as seen. One that can't be saved (a full or
    locked disk) is in force all the same while Hoard runs, and fetched again as it next starts."""
    from .safety import write_file_safely
    _cache.update(policy=policy, bytes=policy_bytes, checked_at=now)
    _refused.clear()
    try:
        folder = _folder()
        folder.mkdir(parents=True, exist_ok=True)
        write_file_safely(folder / "policy.json", policy_bytes)
        write_file_safely(folder / "policy.json.sig", sig_bytes)
        write_file_safely(folder / "state.json", json.dumps({"revision": policy["policy_revision"], "checked_at": now,
                                                             "sha256": hashlib.sha256(policy_bytes).hexdigest()}))
    except OSError as e:
        print(f"Hoard couldn't save its store policy ({type(e).__name__}): it's in force until Hoard closes.", flush=True)


def current(now: float | None = None) -> dict | None:
    """The policy in force (checked again as it's read from disk), or None: none kept, or it has expired. Never
    reaches the network."""
    now = time.time() if now is None else now
    with _lock:
        if not _cache:
            folder = _folder()
            try:   # (files that didn't check out aren't checked again, signature and all, until they change)
                stamp = tuple((p.stat().st_mtime_ns, p.stat().st_size) for p in (folder / "policy.json",
                                                                                folder / "policy.json.sig"))
            except OSError:
                return None
            if _refused.get("stamp") == stamp:
                return None
            seen = _seen()
            try:
                raw, sig = (folder / "policy.json").read_bytes(), (folder / "policy.json.sig").read_bytes()
                policy = check(raw, sig, now, seen)
                _cache.update(policy=policy, bytes=raw, checked_at=seen.get("checked_at", 0))
            except (OSError, PolicyRefused):
                _refused["stamp"] = stamp
                return None
        policy = _cache.get("policy")
        return policy if policy and _when(policy["expires_at"]) > now else None


def refresh(force: bool = False, now: float | None = None) -> str:
    """Fetch the policy again when it's due (or force): "off" (this build doesn't obey one), "fresh" (fetched under
    REFRESH ago), "updated" (a newer one is in force), "same", or "kept: <why>" when none was fetched or it didn't
    check out (the one in force stays, until it expires). Only from HOST, with nothing but a plain request."""
    if not enforced():
        return "off"
    now = time.time() if now is None else now
    with _lock:
        if not force and current(now) is not None and now - _cache.get("checked_at", 0) < REFRESH:
            return "fresh"
        if not force and now - _tried.get("at", -RETRY) < RETRY:   # (no answer a moment ago: no task waits again)
            return "kept: Hoard's website didn't answer a few minutes ago"
    # (fetched without holding the lock: a page asking what's allowed never waits on the network)
    got = _fetch(URL, MAX_POLICY)
    sig = _fetch(SIG_URL, MAX_SIGNATURE) if got else None
    if not got or not sig:
        _tried["at"] = now
        return "kept: Hoard's website didn't answer"
    _tried.clear()
    with _lock:
        seen = _seen()
        try:
            policy = check(got, sig, now, seen)
        except PolicyRefused as e:
            return f"kept: {e}"
        same = policy["policy_revision"] == seen.get("revision")
        _keep(got, sig, policy, now)
        return "same" if same else "updated"


def _fetch(url: str, max_bytes: int) -> bytes | None:
    """One of the policy's two files, from HOST only, with nothing but a plain request: straight there (safety's
    public connection), else through this computer's proxy where there is one (on a network that only lets a proxy
    out, as the store browser goes). Through a proxy it's the same https address, never redirected, and the policy
    is trusted for its signature alone, wherever it came from."""
    import urllib.request
    from .safety import fetch_public, tls_context
    headers = {"Accept": "application/json", "Cache-Control": "no-cache"}
    got = fetch_public(url, headers, max_bytes, timeout=15, hosts=(HOST,))
    if got:
        return got[0]
    proxies = {k: v for k, v in urllib.request.getproxies().items() if k == "https"}
    if not proxies or urllib.request.proxy_bypass(HOST):
        return None
    opener = urllib.request.OpenerDirector()   # (https and the proxy only: no redirects, no file:, no other scheme)
    for handler in (urllib.request.ProxyHandler(proxies), urllib.request.HTTPSHandler(context=tls_context()),
                    urllib.request.HTTPErrorProcessor(), urllib.request.HTTPDefaultErrorHandler()):
        opener.add_handler(handler)
    try:
        with opener.open(urllib.request.Request(url, headers=headers), timeout=15) as r:
            data = r.read(max_bytes + 1)
            return data if r.status == 200 and len(data) <= max_bytes else None
    except Exception:   # (refused, cut off, or not the proxy's to reach: no answer)
        return None


def restriction(store: str, capability: str, now: float | None = None) -> str:
    """Why the policy doesn't allow a store's capability now, or "" when it does (and always, in a build that doesn't
    obey one). Never reaches the network: refresh() does, beforehand."""
    if not enforced() or capability not in CAPABILITIES:
        return ""
    from . import __version__
    from .versions import version_of
    policy = current(now)
    if policy is None:
        return NO_POLICY
    floor = policy["minimum_online_version"]
    if (version_of(__version__) or (0,)) < version_of(floor):
        return TOO_OLD.format(version=floor)
    entry = policy["stores"].get(str(store).lower()) or {}
    if entry.get(capability) is False:
        from .library import STORES
        label = (STORES.get(str(store).lower()) or {}).get("label", str(store))
        return REASONS.get(entry.get("reason", ""), OTHER_REASON).format(store=label)
    return ""


def status(now: float | None = None) -> dict:
    """What the page and a support report can say about it: whether it's obeyed, and the one in force (its revision,
    when it expires, when it was last fetched), or why none is."""
    if not enforced():
        return {"enforced": False}
    policy = current(now)
    if policy is None:
        return {"enforced": True, "problem": NO_POLICY}
    return {"enforced": True, "revision": policy["policy_revision"], "expires_at": policy["expires_at"],
            "checked_at": _cache.get("checked_at"),
            "restricted": {s: [c for c in CAPABILITIES if e.get(c) is False] for s, e in policy["stores"].items()
                           if any(e.get(c) is False for c in CAPABILITIES)}}


def forget() -> None:
    """Forget the policy held in memory (tests; the one on disk is read again when next asked)."""
    with _lock:
        _cache.clear()
        _refused.clear()
        _tried.clear()
