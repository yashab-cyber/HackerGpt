import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import get_settings


def _get_fernet() -> Fernet:
    settings = get_settings()
    if settings.ENCRYPTION_KEY:
        key_bytes = settings.ENCRYPTION_KEY.encode("utf-8")
        try:
            return Fernet(key_bytes)
        except Exception:
            pass
    # Derive deterministic 32-byte Fernet key via HKDF from SECRET_KEY
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b"hackergpt-fernet-v1-salt",
        info=b"hackergpt-secrets-at-rest",
    )
    derived = base64.urlsafe_b64encode(hkdf.derive(settings.SECRET_KEY.encode("utf-8")))
    return Fernet(derived)


def encrypt_str(plaintext: str) -> str:
    if not plaintext:
        return ""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_str(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt stored secret; check ENCRYPTION_KEY / SECRET_KEY.") from exc


def encrypt_json(data: dict[str, Any]) -> str:
    return encrypt_str(json.dumps(data, separators=(",", ":")))


def decrypt_json(ciphertext: str) -> dict[str, Any]:
    if not ciphertext:
        return {}
    raw = decrypt_str(ciphertext)
    parsed = json.loads(raw)
    return parsed if isinstance(parsed, dict) else {}


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def mask_secret(value: str) -> str:
    if not value:
        return ""
    if len(value) <= 8:
        return "****"
    return f"{value[:4]}...{value[-4:]}"
