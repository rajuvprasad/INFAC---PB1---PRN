"""Password hashing."""

from __future__ import annotations

import base64
import binascii
import hashlib
import hmac
import os

_PREFIX = "pbkdf2_sha256"
_ITERATIONS = 600_000


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return "$".join(
        (_PREFIX, str(_ITERATIONS), base64.b64encode(salt).decode(), base64.b64encode(digest).decode())
    )


def verify_password(password: str, stored: str) -> bool:
    if stored.startswith(_PREFIX + "$"):
        _, iterations, salt, digest = stored.split("$")
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), base64.b64decode(salt), int(iterations)
        )
        return hmac.compare_digest(actual, base64.b64decode(digest))
    return _verify_legacy(password, stored)


def _verify_legacy(password: str, stored: str) -> bool:
    """Check a hash made by the C# application: base64(SHA-512(password + salt) + salt)."""
    try:
        raw = base64.b64decode(stored, validate=True)
    except binascii.Error:
        return False
    size = hashlib.sha512().digest_size
    if len(raw) < size:
        return False
    digest, salt = raw[:size], raw[size:]
    return hmac.compare_digest(hashlib.sha512(password.encode() + salt).digest(), digest)
