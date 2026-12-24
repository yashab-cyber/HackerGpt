"""Pure-stdlib RFC 6238 TOTP implementation (SHA-1, 6 digits, 30s period)."""

import base64
import hashlib
import hmac
import secrets
import struct
import time
from urllib.parse import quote


def generate_totp_secret(length_bytes: int = 20) -> str:
    return base64.b32encode(secrets.token_bytes(length_bytes)).decode("ascii").rstrip("=")


def _normalize_b32(secret: str) -> bytes:
    cleaned = secret.strip().replace(" ", "").upper()
    padding = "=" * ((8 - len(cleaned) % 8) % 8)
    return base64.b32decode(cleaned + padding, casefold=True)


def totp_at(secret: str, timestamp: float | None = None, step: int = 30, digits: int = 6) -> str:
    key = _normalize_b32(secret)
    counter = int((time.time() if timestamp is None else timestamp) // step)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (10**digits)
    return str(code).zfill(digits)


def verify_totp(secret: str, code: str, window: int = 1, step: int = 30) -> bool:
    if not secret or not code or not code.isdigit() or len(code) != 6:
        return False
    now = time.time()
    for offset in range(-window, window + 1):
        candidate = totp_at(secret, timestamp=now + offset * step, step=step)
        if hmac.compare_digest(candidate, code):
            return True
    return False


def build_otpauth_uri(secret: str, account_email: str, issuer: str = "HackerGPT") -> str:
    label = quote(f"{issuer}:{account_email}")
    return f"otpauth://totp/{label}?secret={secret}&issuer={quote(issuer)}&algorithm=SHA1&digits=6&period=30"
