import base64
import hashlib

from cryptography.fernet import Fernet


def make_fernet(password: str) -> Fernet:
    digest = hashlib.sha256(password.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def key_hash(key: str) -> str:
    return hashlib.sha256(key.strip().encode("utf-8")).hexdigest()


def mask_key(key: str) -> str:
    value = key.strip()
    if len(value) <= 12:
        return f"{value[:4]}..."
    return f"{value[:8]}...{value[-6:]}"

