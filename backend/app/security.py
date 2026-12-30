"""Passwords and session tokens.

Passwords are hashed with bcrypt over a SHA-256 hex digest so the full
password is used. Bcrypt alone would ignore anything past 72 bytes.
"""

from __future__ import annotations

import hashlib
import secrets

import bcrypt
from fastapi import Response

from app.config import get_settings

SESSION_COOKIE = "equip_session"
CSRF_HEADER = "x-requested-with"
CSRF_VALUE = "equip"


def _password_material(password: str) -> bytes:
    return hashlib.sha256(password.encode("utf-8")).hexdigest().encode("ascii")


def hash_password(password: str) -> str:
    hashed = bcrypt.hashpw(_password_material(password), bcrypt.gensalt(rounds=12))
    return hashed.decode("ascii")


def verify_password(password: str, stored: str | None) -> bool:
    if not stored or len(password) > 128:
        return False
    try:
        return bcrypt.checkpw(_password_material(password), stored.encode("ascii"))
    except (ValueError, TypeError):
        return False


def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def new_token() -> str:
    return secrets.token_urlsafe(32)


def token_matches(presented: str, expected: str) -> bool:
    if not presented or not expected:
        return False
    try:
        return secrets.compare_digest(presented.encode("utf-8"), expected.encode("utf-8"))
    except Exception:
        return False


def cookie_path() -> str:
    return get_settings().base_path or "/"


def attach_session_cookie(response: Response, raw_token: str, remember: bool = False) -> None:
    settings = get_settings()
    cookie = {
        "httponly": True,
        "secure": settings.app_env == "production",
        "samesite": "lax",
        "path": cookie_path(),
    }
    if remember:
        cookie["max_age"] = 30 * 24 * 3600
    response.set_cookie(SESSION_COOKIE, raw_token, **cookie)


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path=cookie_path())
