from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from app.core.config import settings

_password_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2)


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def new_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def hash_otp(code: str) -> str:
    return sha256(f"{settings.session_secret}:{code}".encode("utf-8")).hexdigest()


def _fernet() -> Fernet:
    # Derive a stable Fernet key from the configured secret for local/dev convenience.
    raw = settings.credentials_fernet_key.encode("utf-8")
    try:
        # Accept a real Fernet key if provided.
        return Fernet(raw)
    except (ValueError, InvalidToken):
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"sohoz-credentials-v1",
            iterations=120_000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(raw))
        return Fernet(key)


def encrypt_text(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_text(ciphertext: str) -> str:
    return _fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")


def sign_storage_key(storage_key: str, expires_at: datetime) -> str:
    payload = f"{storage_key}.{int(expires_at.timestamp())}"
    digest = hmac.new(
        settings.session_secret.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload}.{digest}"


def verify_signed_storage_key(token: str) -> str | None:
    try:
        storage_key, exp_raw, digest = token.rsplit(".", 2)
        expected = hmac.new(
            settings.session_secret.encode("utf-8"),
            f"{storage_key}.{exp_raw}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, digest):
            return None
        if datetime.now(UTC) > datetime.fromtimestamp(int(exp_raw), tz=UTC):
            return None
        return storage_key
    except (ValueError, OSError):
        return None


def signed_url_expiry() -> datetime:
    return datetime.now(UTC) + timedelta(seconds=settings.signed_url_ttl_seconds)
