"""Password hashing with scrypt from the standard library. Stored as `scrypt$<salt>$<hash>`."""

import hashlib
import hmac
import secrets

MIN_LENGTH = 12
# n=2**14, r=8, p=1 is the interactive-login setting scrypt's author recommends.
_PARAMS = {"n": 2**14, "r": 8, "p": 1, "dklen": 32}


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, **_PARAMS)
    return f"scrypt${salt.hex()}${digest.hex()}"


# Checked when the account does not exist, so a wrong email takes as long as a wrong password.
_NOBODY = hash_password(secrets.token_urlsafe(32))


def verify_password(password: str, stored: str | None) -> bool:
    _, salt, digest = (stored or _NOBODY).split("$")
    candidate = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), **_PARAMS)
    return hmac.compare_digest(candidate.hex(), digest) and stored is not None
