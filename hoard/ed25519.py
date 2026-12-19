"""Ed25519 signatures (RFC 8032), in plain Python: checking that Hoard's capability policy (capability_policy.py) was
signed by a key the build trusts, and signing one with the maintainer's own tool (scripts/capability_policy.py).

This is the RFC's reference algorithm, kept strict where it leaves a choice: a point's encoding must be canonical
(its y below the field's prime, and no "negative zero" x), and a signature's S must be below the group's order, so
no signature has a second, altered form that also checks out. Verification is cofactorless ([S]B = R + [k]A).
It's slow (some milliseconds a signature) and not hardened against timing measurement, which doesn't matter for
checking public signatures; the maintainer's signing tool runs on their own computer. Standard library only.
"""
from __future__ import annotations

import hashlib

P = 2 ** 255 - 19                                                  # the field's prime
L = 2 ** 252 + 27742317777372353535851937790883648493              # the order of the base point's group
D = -121665 * pow(121666, P - 2, P) % P
SQRT_M1 = pow(2, (P - 1) // 4, P)


def _add(a, b):
    """The sum of two points, in extended coordinates (x, y, z, t)."""
    A, B = (a[1] - a[0]) * (b[1] - b[0]) % P, (a[1] + a[0]) * (b[1] + b[0]) % P
    C, E = 2 * a[3] * b[3] * D % P, 2 * a[2] * b[2] % P
    e, f, g, h = B - A, E - C, E + C, B + A
    return e * f % P, g * h % P, f * g % P, e * h % P


def _mul(s: int, point):
    """s times a point, by doubling and adding."""
    q = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            q = _add(q, point)
        point = _add(point, point)
        s >>= 1
    return q


def _equal(a, b) -> bool:
    """Whether two points in extended coordinates are the same point."""
    return (a[0] * b[2] - b[0] * a[2]) % P == 0 and (a[1] * b[2] - b[1] * a[2]) % P == 0


def _x(y: int, sign: int) -> int | None:
    """The x of a point with this y and x's lowest bit, or None when there's none (or the encoding isn't canonical)."""
    if y >= P:
        return None
    x2 = (y * y - 1) * pow(D * y * y + 1, P - 2, P) % P
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P:
        x = x * SQRT_M1 % P
    if (x * x - x2) % P:
        return None
    return P - x if (x & 1) != sign else x


_GY = 4 * pow(5, P - 2, P) % P
_GX = _x(_GY, 0)
G = (_GX, _GY, 1, _GX * _GY % P)


def _encode(point) -> bytes:
    """A point as its 32 bytes: y, with x's lowest bit in the top bit."""
    zinv = pow(point[2], P - 2, P)
    x, y = point[0] * zinv % P, point[1] * zinv % P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _decode(data: bytes):
    """A point from its 32 bytes, or None when they aren't a canonical encoding of one."""
    if len(data) != 32:
        return None
    y = int.from_bytes(data, "little")
    sign, y = y >> 255, y & ((1 << 255) - 1)
    x = _x(y, sign)
    return None if x is None else (x, y, 1, x * y % P)


def _hash_int(data: bytes) -> int:
    """SHA-512 of data, as a number modulo L."""
    return int.from_bytes(hashlib.sha512(data).digest(), "little") % L


def _expand(secret: bytes) -> tuple[int, bytes]:
    """A secret key's scalar and the prefix its signatures' nonces are made from."""
    if len(secret) != 32:
        raise ValueError("an Ed25519 secret key is 32 bytes")
    h = hashlib.sha512(secret).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(secret: bytes) -> bytes:
    """The 32-byte public key of a 32-byte secret key."""
    return _encode(_mul(_expand(secret)[0], G))


def sign(secret: bytes, message: bytes) -> bytes:
    """message's 64-byte signature with a secret key."""
    a, prefix = _expand(secret)
    pub = _encode(_mul(a, G))
    r = _hash_int(prefix + message)
    R = _encode(_mul(r, G))
    s = (r + _hash_int(R + pub + message) * a) % L
    return R + s.to_bytes(32, "little")


def verify(public: bytes, message: bytes, signature: bytes) -> bool:
    """Whether signature is message's, made with public's secret key. Never raises for malformed input: False."""
    if not isinstance(public, bytes) or not isinstance(signature, bytes) or len(public) != 32 or len(signature) != 64:
        return False
    A, R = _decode(public), _decode(signature[:32])
    if A is None or R is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= L:
        return False
    k = _hash_int(signature[:32] + public + message)
    return _equal(_mul(s, G), _add(R, _mul(k, A)))
