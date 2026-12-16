"""Small symmetric encryption for workspace-stored credentials."""

from __future__ import annotations

import base64
import copy
import hashlib

from cryptography.fernet import Fernet

from .config import get_settings


def _fernet() -> Fernet:
    key = base64.urlsafe_b64encode(
        hashlib.sha256(get_settings().zentriq_secret_key.encode("utf-8")).digest()
    )
    return Fernet(key)


def encrypt(value: str) -> str:
    return _fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt(value: str) -> str:
    return _fernet().decrypt(value.encode("utf-8")).decode("utf-8")


ENC_PREFIX = "enc:v1:"


def _enc_value(value: object) -> object:
    if not isinstance(value, str) or not value or value.startswith(ENC_PREFIX):
        return value
    return ENC_PREFIX + encrypt(value)


def _dec_value(value: object) -> object:
    if not isinstance(value, str) or not value.startswith(ENC_PREFIX):
        return value
    try:
        return decrypt(value[len(ENC_PREFIX):])
    except Exception:  # noqa: BLE001 - old/corrupt values stay untouched
        return value


def encrypt_config_secrets(config: dict | None) -> dict:
    """Encrypt auth header/cookie/login values before storing run.config in Postgres."""
    result = copy.deepcopy(config or {})
    auth = result.get("auth")
    if not isinstance(auth, dict):
        return result
    for key in ("headers", "cookies"):
        mapping = auth.get(key)
        if isinstance(mapping, dict):
            auth[key] = {str(k): _enc_value(v) for k, v in mapping.items()}
    login = auth.get("login")
    if isinstance(login, dict):
        login = dict(login)
        if "password" in login:
            login["password"] = _enc_value(login.get("password"))
        auth["login"] = login
    return result


def decrypt_config_secrets(config: dict | None) -> dict:
    """Decrypt auth header/cookie/login values for runtime execution."""
    result = copy.deepcopy(config or {})
    auth = result.get("auth")
    if not isinstance(auth, dict):
        return result
    for key in ("headers", "cookies"):
        mapping = auth.get(key)
        if isinstance(mapping, dict):
            auth[key] = {str(k): _dec_value(v) for k, v in mapping.items()}
    login = auth.get("login")
    if isinstance(login, dict):
        login = dict(login)
        if "password" in login:
            login["password"] = _dec_value(login.get("password"))
        auth["login"] = login
    return result
