"""The maintainer's tool for Hoard's signed capability policy (docs/CAPABILITY-POLICY.md, hoard/capability_policy.py).

    python3 scripts/capability_policy.py keygen --out ~/hoard-policy.key
        makes a signing key: the secret goes only to that file (made readable by you alone, never printed, never
        overwritten); prints its ID and the TRUSTED_KEYS line for hoard/capability_policy.py
    python3 scripts/capability_policy.py template --revision 2 --days 3 --min 5.2.1 --off jinxxy=all:MARKETPLACE_POLICY
        prints a policy to start from (issued now, expiring in --days); --off store=capabilities:REASON, repeated,
        switches capabilities off ("all" for every one)
    python3 scripts/capability_policy.py sign site/api/policy.json --key ~/hoard-policy.key
        checks the policy as Hoard will, then writes its detached signature, site/api/policy.json.sig
    python3 scripts/capability_policy.py verify site/api/policy.json [--public <base64>]
        checks a policy and its signature, with the keys this copy of Hoard trusts (or the one given)

Keep the key file off this repository, the website and any shared folder: whoever has it can tell every official
Hoard what not to do. Standard library only.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import secrets
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hoard import capability_policy as cp, ed25519   # noqa: E402


def _secret(path: Path) -> bytes:
    """The 32-byte secret key in a key file (base64, one line)."""
    if os.name != "nt" and path.stat().st_mode & 0o077:
        print(f"Warning: {path} can be read by others than you (chmod 600 it).", file=sys.stderr)
    secret = base64.b64decode(path.read_text("ascii").strip(), validate=True)
    if len(secret) != 32:
        raise SystemExit(f"{path} isn't a signing key made by keygen.")
    return secret


def keygen(out: Path) -> int:
    """Make a new signing key in out (never over another file), and say what to add to Hoard."""
    secret = secrets.token_bytes(32)
    fd = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as fh:
        fh.write(base64.b64encode(secret).decode("ascii") + "\n")
    public = ed25519.public_key(secret)
    kid = cp.key_id(public)
    print(f"Signing key written to {out} (keep it private, and backed up somewhere safe).")
    print(f"Key ID: {kid}")
    print("Add this line to TRUSTED_KEYS in hoard/capability_policy.py:")
    print(f'    "{kid}": "{base64.b64encode(public).decode("ascii")}",')
    return 0


def template(revision: int, days: float, minimum: str, off: list[str]) -> int:
    """Print a policy to start from: issued now, expiring in days, with the given capabilities switched off."""
    now = time.time()
    stamp = lambda t: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))   # noqa: E731
    stores = {}
    for item in off:
        store, _, rest = item.partition("=")
        caps, _, reason = rest.partition(":")
        names = cp.CAPABILITIES if caps == "all" else tuple(c for c in caps.split(",") if c)
        unknown = [c for c in names if c not in cp.CAPABILITIES]
        if not store or unknown:
            raise SystemExit(f"--off {item}: store=capability,capability:REASON (capabilities: {', '.join(cp.CAPABILITIES)}, or all)")
        stores[store.lower()] = {**{c: False for c in names}, cp.LOCAL: True,
                                 **({"reason": reason} if reason else {})}
    policy = {"schema_version": 1, "policy_revision": revision, "issued_at": stamp(now),
              "expires_at": stamp(now + days * 86400), "minimum_online_version": minimum, "stores": stores}
    print(json.dumps(policy, indent=2))
    return 0


def sign(policy_path: Path, key_path: Path, out: Path | None) -> int:
    """Sign a policy's exact bytes, once it checks out as Hoard will check it."""
    secret = _secret(key_path)
    public = ed25519.public_key(secret)
    kid = cp.key_id(public)
    data = policy_path.read_bytes()
    signature = json.dumps({"key_id": kid, "signature": base64.b64encode(ed25519.sign(secret, data)).decode("ascii")})
    try:
        policy = cp.check(data, signature.encode(), keys={kid: public})
    except cp.PolicyRefused as e:
        raise SystemExit(f"Not signed: {policy_path} wouldn't check out in Hoard ({e}).") from None
    if kid not in cp.trusted():
        print(f"Warning: key {kid} isn't in this copy's TRUSTED_KEYS, so builds from it won't take this policy.",
              file=sys.stderr)
    target = out or policy_path.with_name(policy_path.name + ".sig")
    target.write_text(signature + "\n", "utf-8")
    print(f"Signed revision {policy['policy_revision']} (expires {policy['expires_at']}) with key {kid}: {target}")
    return 0


def verify(policy_path: Path, sig_path: Path | None, public: str | None) -> int:
    """Check a policy and its signature as Hoard does (with the given public key, or this copy's trusted ones)."""
    keys = cp.trusted()
    if public:
        pub = base64.b64decode(public, validate=True)
        keys = {cp.key_id(pub): pub}
    if not keys:
        raise SystemExit("No key to check with: give --public, or add one to TRUSTED_KEYS.")
    sig = (sig_path or policy_path.with_name(policy_path.name + ".sig")).read_bytes().strip()
    try:
        policy = cp.check(policy_path.read_bytes(), sig, keys=keys)
    except cp.PolicyRefused as e:
        print(f"Refused: {e}")
        return 2
    print(f"OK: revision {policy['policy_revision']}, expires {policy['expires_at']}, "
          f"minimum online version {policy['minimum_online_version']}, "
          f"{len(policy['stores'])} {'store' if len(policy['stores']) == 1 else 'stores'} named")
    return 0


def main(argv: list[str]) -> int:
    """The command line above."""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("keygen")
    s.add_argument("--out", type=Path, required=True)
    s = sub.add_parser("template")
    s.add_argument("--revision", type=int, required=True)
    s.add_argument("--days", type=float, default=3)
    s.add_argument("--min", dest="minimum", default="5.2.1")
    s.add_argument("--off", action="append", default=[])
    s = sub.add_parser("sign")
    s.add_argument("policy", type=Path)
    s.add_argument("--key", type=Path, required=True)
    s.add_argument("--out", type=Path)
    s = sub.add_parser("verify")
    s.add_argument("policy", type=Path)
    s.add_argument("--sig", type=Path)
    s.add_argument("--public")
    args = ap.parse_args(argv)
    if args.cmd == "keygen":
        return keygen(args.out)
    if args.cmd == "template":
        return template(args.revision, args.days, args.minimum, args.off)
    if args.cmd == "sign":
        return sign(args.policy, args.key, args.out)
    return verify(args.policy, args.sig, args.public)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
