"""One-time codes for register, login, and a forgotten password.

A channel is offered only when its switch is on and its service is filled.
Codes are stored hashed. A missing mailbox or SMS account leaves password
sign-in as it is.
"""

from __future__ import annotations

import json
import logging
import secrets
from datetime import timedelta

import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.accounts import as_utc
from app.logic import RuleError
from app.mail import send_plain
from app.models import OtpChallenge, utcnow
from app.security import hash_token

logger = logging.getLogger("equip")

CODE_MINUTES = 10
MAX_TRIES = 5
MAX_SENDS = 5


def channels() -> dict:
    settings = get_settings()
    email_on = bool(settings.otp_email and settings.smtp_host and settings.smtp_from)
    phone_on = bool(settings.otp_phone and settings.sms_url and settings.sms_key and settings.sms_sender)
    return {"email": email_on, "phone": phone_on, "any": email_on or phone_on}


def _hash_code(code: str) -> str:
    return hash_token(code)


def _new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _rate_ok(db: Session, destination: str) -> bool:
    since = utcnow() - timedelta(minutes=10)
    count = db.scalar(
        select(func.count()).select_from(OtpChallenge).where(
            OtpChallenge.destination == destination,
            OtpChallenge.created_at >= since,
        )
    )
    return int(count or 0) < MAX_SENDS


def send_code(db: Session, *, purpose: str, channel: str, destination: str, payload: dict | None = None) -> None:
    available = channels()
    if channel == "email" and not available["email"]:
        raise RuleError("invalid", "Email codes are not available.")
    if channel == "phone" and not available["phone"]:
        raise RuleError("invalid", "Phone codes are not available.")
    destination = destination.strip().lower() if channel == "email" else destination.strip()
    if not destination:
        raise RuleError("invalid", "Enter where the code should be sent.")
    if not _rate_ok(db, destination):
        raise RuleError("invalid", "Too many codes were sent. Wait a few minutes.")
    code = _new_code()
    db.add(
        OtpChallenge(
            purpose=purpose,
            channel=channel,
            destination=destination,
            code_hash=_hash_code(code),
            payload_json=json.dumps(payload or {}),
            expires_at=utcnow() + timedelta(minutes=CODE_MINUTES),
        )
    )
    db.flush()
    if channel == "email":
        send_plain(
            destination,
            "Your RePair code",
            f"Your RePair code is {code}. It expires in {CODE_MINUTES} minutes.",
            f"<p>Your RePair code is <strong>{code}</strong>.</p><p>It expires in {CODE_MINUTES} minutes.</p>",
        )
    else:
        _send_sms(destination, f"Your RePair code is {code}. It expires in {CODE_MINUTES} minutes.")


def check_code(db: Session, *, purpose: str, channel: str, destination: str, code: str) -> dict:
    destination = destination.strip().lower() if channel == "email" else destination.strip()
    row = db.scalar(
        select(OtpChallenge)
        .where(
            OtpChallenge.purpose == purpose,
            OtpChallenge.channel == channel,
            OtpChallenge.destination == destination,
            OtpChallenge.consumed_at.is_(None),
        )
        .order_by(OtpChallenge.id.desc())
    )
    if row is None or as_utc(row.expires_at) < utcnow():
        raise RuleError("invalid", "That code has expired. Ask for a new one.")
    if row.attempts >= MAX_TRIES:
        raise RuleError("invalid", "That code can no longer be used. Ask for a new one.")
    row.attempts += 1
    presented = _hash_code((code or "").strip())
    if not secrets.compare_digest(presented, row.code_hash):
        db.flush()
        raise RuleError("invalid", "That code does not match.")
    row.consumed_at = utcnow()
    db.flush()
    try:
        payload = json.loads(row.payload_json or "{}")
    except json.JSONDecodeError:
        payload = {}
    return payload if isinstance(payload, dict) else {}


def _send_sms(phone: str, text: str) -> None:
    settings = get_settings()
    try:
        response = httpx.post(
            settings.sms_url,
            headers={"Authorization": f"Bearer {settings.sms_key}"},
            json={"to": phone, "from": settings.sms_sender, "text": text},
            timeout=15,
        )
        response.raise_for_status()
    except Exception:
        logger.exception("sms failed")
        raise RuleError("invalid", "The phone code could not be sent.")
