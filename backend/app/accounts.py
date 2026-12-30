"""Institute accounts.

A person registers with an email and a password. The first person to use a
new institute name opens that institute. An invite is optional help: it
creates an ID and prefills Register. Register still finishes the account.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.logic import RuleError, audit, load_actor
from app.mail import public_link, queue_mail
from app.models import AuthSession, Institute, Invite, User, utcnow
from app.security import hash_password, hash_token, new_token, verify_password

logger = logging.getLogger("equip")

INSTITUTE_OPEN = "This institute name is already registered. Use a different name, or open Register from an invite."

_DUMMY_HASH: str | None = None


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def normalize_email(value: str) -> str:
    email = (value or "").strip().lower()
    if len(email) > 160 or email.count("@") != 1 or " " in email:
        raise RuleError("invalid", "Enter a valid email.")
    local, domain = email.split("@")
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        raise RuleError("invalid", "Enter a valid email.")
    return email


def check_password_rules(password: str) -> None:
    if not isinstance(password, str) or len(password) < 10 or len(password) > 128:
        raise RuleError("invalid", "Use a password of 10 to 128 characters.")
    if password != password.strip():
        raise RuleError("invalid", "The password cannot start or end with a space.")
    if not any(character.isalpha() for character in password) or not any(character.isdigit() for character in password):
        raise RuleError("invalid", "Use at least one letter and one number in the password.")


def _dummy_hash() -> str:
    global _DUMMY_HASH
    if _DUMMY_HASH is None:
        _DUMMY_HASH = hash_password("not-a-real-password")
    return _DUMMY_HASH


def authenticate(db: Session, email: str, password: str) -> User:
    key = (email or "").strip().lower()
    user = None
    if key and len(key) <= 160:
        user = db.scalar(select(User).where(func.lower(User.email) == key))
    valid = verify_password(password, user.password_hash) if user else False
    if user is None:
        verify_password("not-a-real-password", _dummy_hash())
    if user is None or not valid:
        raise RuleError(
            "unauthorized",
            "Email or password is not right.",
            audit_event={"actor": None, "action": "auth.login_failed", "entity_type": "user", "entity_id": None, "details": {"email": key[:160]}},
        )
    if not user.is_active:
        raise RuleError(
            "denied",
            "This account is disabled.",
            audit_event={
                "actor": {"user_id": user.id, "institution_id": user.institute_id},
                "action": "auth.login_disabled",
                "entity_type": "user",
                "entity_id": user.id,
                "details": {},
            },
        )
    audit(db, {"user_id": user.id, "institution_id": user.institute_id}, "auth.login", "user", user.id, {})
    return user


def set_password(db: Session, user: User, password: str) -> None:
    check_password_rules(password)
    user.password_hash = hash_password(password)
    db.flush()


def start_session(db: Session, user: User, remember: bool = False) -> str:
    raw = new_token()
    now = utcnow()
    hours = 24 * 30 if remember else get_settings().session_hours
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(raw),
            expires_at=now + timedelta(hours=hours),
            last_seen_at=now,
        )
    )
    db.flush()
    return raw


def revoke_token(db: Session, raw: str | None) -> None:
    if not raw:
        return
    row = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(raw)))
    if row is None or row.revoked_at is not None:
        return
    row.revoked_at = utcnow()
    audit(db, {"user_id": row.user_id, "institution_id": None}, "auth.logout", "user", row.user_id, {})


def actor_from_token(db: Session, raw: str) -> dict | None:
    if not raw or len(raw) > 200:
        return None
    row = db.scalar(select(AuthSession).where(AuthSession.token_hash == hash_token(raw)))
    if row is None or row.revoked_at is not None:
        return None
    if as_utc(row.expires_at) <= utcnow():
        return None
    user = db.get(User, row.user_id)
    if user is None or not user.is_active or not user.password_hash:
        return None
    seen = row.last_seen_at
    if seen is None or (utcnow() - as_utc(seen)) > timedelta(minutes=5):
        row.last_seen_at = utcnow()
    actor = load_actor(db, user.id)
    return actor


def refuse_if_institute_open(db: Session, institute_name: str) -> str:
    name = (institute_name or "").strip()
    if len(name) < 2 or len(name) > 160:
        raise RuleError("invalid", "Enter the institute name.")
    if db.scalar(select(Institute.id).where(func.lower(Institute.name) == name.lower())):
        raise RuleError("institute_open", INSTITUTE_OPEN)
    return name


def name_from_email(email: str) -> str:
    local = email.split("@", 1)[0]
    bits = [bit for bit in re.split(r"[^A-Za-z0-9]+", local) if bit]
    name = " ".join(bit[:1].upper() + bit[1:].lower() for bit in bits).strip()
    if len(name) < 2:
        name = "Member"
    return name[:160]


def ensure_operator(db: Session) -> None:
    """Create or refresh the sign-in named in ADMIN_EMAIL and ADMIN_PASSWORD."""
    settings = get_settings()
    if not settings.admin_email or not settings.admin_password:
        return
    try:
        address = normalize_email(settings.admin_email)
        check_password_rules(settings.admin_password)
    except RuleError as exc:
        logger.warning("The admin sign-in in the env was not used: %s", exc.message)
        return
    user = db.scalar(select(User).where(func.lower(User.email) == address))
    if user is None:
        institute = db.scalar(
            select(Institute).where(func.lower(Institute.name) == settings.admin_institute.lower())
        )
        if institute is None:
            institute = Institute(name=settings.admin_institute[:160])
            db.add(institute)
            db.flush()
        user = User(
            institute_id=institute.id,
            email=address,
            display_name=name_from_email(address),
            phone="",
            entity="IN",
            password_hash=hash_password(settings.admin_password),
            is_active=True,
        )
        db.add(user)
    else:
        user.password_hash = hash_password(settings.admin_password)
        user.is_active = True
        user.entity = "IN"
    db.flush()


def register_institute(
    db: Session,
    *,
    institute_name: str,
    email: str,
    password: str,
    address: str = "",
    city: str = "",
    state: str = "",
    display_name: str = "",
    position: str = "",
    phone: str = "",
) -> User:
    email_address = normalize_email(email)
    person = (display_name or "").strip() or name_from_email(email_address)
    user = bootstrap_institute(
        db,
        institute_name=institute_name,
        email=email_address,
        display_name=person,
        phone=phone,
        password=password,
        address=address,
        city=city,
        state=state,
        position=position,
    )
    return user


def bootstrap_institute(
    db: Session,
    *,
    institute_name: str,
    email: str,
    display_name: str,
    phone: str,
    password: str,
    address: str = "",
    city: str = "",
    state: str = "",
    position: str = "",
) -> User:
    check_password_rules(password)
    email_address = normalize_email(email)
    name = refuse_if_institute_open(db, institute_name)
    person_name = (display_name or "").strip()
    if len(person_name) < 2 or len(person_name) > 160:
        raise RuleError("invalid", "Enter the admin's name.")
    if db.scalar(select(User.id).where(func.lower(User.email) == email_address)):
        raise RuleError("already", "That email already has an account.")
    institute = Institute(
        name=name,
        address=(address or "").strip()[:240],
        city=(city or "").strip()[:80],
        state=(state or "").strip()[:80],
    )
    db.add(institute)
    db.flush()
    user = User(
        institute_id=institute.id,
        email=email_address,
        display_name=person_name,
        phone=(phone or "").strip()[:40],
        position=(position or "").strip()[:120],
        entity="IN",
        password_hash=hash_password(password),
        is_active=True,
    )
    db.add(user)
    db.flush()
    audit(
        db,
        {"user_id": user.id, "institution_id": institute.id},
        "institute.bootstrap",
        "institute",
        institute.id,
        {"email": email_address},
    )
    return user


def _open_invite(db: Session, token: str) -> Invite:
    if not token or len(token) > 200:
        raise RuleError("missing", "This invite is not valid.")
    row = db.scalar(select(Invite).where(Invite.token_hash == hash_token(token)))
    if row is None or row.accepted_at is not None:
        raise RuleError("missing", "This invite is not valid.")
    if as_utc(row.expires_at) <= utcnow():
        raise RuleError("invalid", "This invite has expired. Ask your institute admin for a new one.")
    return row


def _pending_user(db: Session, invite: Invite) -> User:
    user = db.scalar(select(User).where(func.lower(User.email) == invite.email))
    if user is None or user.institute_id != invite.institute_id:
        raise RuleError("missing", "This invite is not valid.")
    if user.password_hash:
        raise RuleError("already", "That email already has an account.")
    return user


def invite_prefill(db: Session, token: str) -> dict:
    invite = _open_invite(db, token)
    user = _pending_user(db, invite)
    institute = db.get(Institute, invite.institute_id)
    if institute is None:
        raise RuleError("missing", "This invite is not valid.")
    return {
        "institute_id": institute.id,
        "institute_name": institute.name,
        "display_name": user.display_name,
        "user_id": user.id,
        "email": user.email,
    }


def invite_member(db: Session, actor: dict, email: str, display_name: str, phone: str = "") -> tuple[str, User]:
    if actor is None or "IN" not in actor["roles"]:
        raise RuleError("denied", "Only an institute admin can invite someone.")
    address = normalize_email(email)
    person_name = (display_name or "").strip()
    if len(person_name) < 2 or len(person_name) > 160:
        raise RuleError("invalid", "Enter the person's name.")
    existing_user = db.scalar(select(User).where(func.lower(User.email) == address))
    if existing_user is not None and existing_user.password_hash:
        raise RuleError("already", "That email already has an account.")
    if existing_user is not None and existing_user.institute_id != actor["institution_id"]:
        raise RuleError("already", "That email already has an invite.")
    raw = new_token()
    expires = utcnow() + timedelta(days=7)
    existing = db.scalar(select(Invite).where(func.lower(Invite.email) == address, Invite.accepted_at.is_(None)))
    if existing is not None:
        if existing.institute_id != actor["institution_id"]:
            raise RuleError("already", "That email already has an invite.")
        existing.display_name = person_name
        existing.phone = (phone or "").strip()[:40]
        existing.token_hash = hash_token(raw)
        existing.expires_at = expires
        existing.invited_by = actor["user_id"]
    else:
        db.add(
            Invite(
                institute_id=actor["institution_id"],
                email=address,
                display_name=person_name,
                phone=(phone or "").strip()[:40],
                token_hash=hash_token(raw),
                invited_by=actor["user_id"],
                expires_at=expires,
            )
        )
    if existing_user is None:
        existing_user = User(
            institute_id=actor["institution_id"],
            email=address,
            display_name=person_name,
            phone=(phone or "").strip()[:40],
            entity="member",
            password_hash=None,
            is_active=True,
        )
        db.add(existing_user)
    else:
        existing_user.display_name = person_name
        existing_user.phone = (phone or "").strip()[:40]
    db.flush()
    link = public_link(f"/register?invite={raw}")
    queue_mail(
        db,
        user_id=existing_user.id,
        to_address=address,
        subject="Register on RePair",
        text=(
            f"{person_name},\n\n"
            "Open this link to register. Your name and ID are already filled. "
            "Finish the remaining fields and the code if asked.\n\n"
            f"{link}\n\n"
            "This invite creates your ID. It does not finish the account."
        ),
        html=(
            f"<p>{person_name},</p>"
            "<p>Open this link to register. Your name and ID are already filled. "
            "Finish the remaining fields and the code if asked.</p>"
            f"<p><a href=\"{link}\">{link}</a></p>"
            "<p>This invite creates your ID. It does not finish the account.</p>"
        ),
    )
    audit(db, actor, "person.invited", "user", existing_user.id, {"email": address})
    return raw, existing_user


def complete_invited_register(
    db: Session,
    *,
    token: str,
    email: str,
    password: str,
    display_name: str = "",
    position: str = "",
    phone: str = "",
) -> User:
    check_password_rules(password)
    invite = _open_invite(db, token)
    user = _pending_user(db, invite)
    address = normalize_email(email)
    if address != invite.email:
        raise RuleError("invalid", "Use the email address that received the invite.")
    person_name = (display_name or "").strip() or user.display_name
    if len(person_name) < 2 or len(person_name) > 160:
        raise RuleError("invalid", "Enter your name.")
    user.display_name = person_name
    user.position = (position or "").strip()[:120]
    user.phone = (phone or "").strip()[:40]
    user.password_hash = hash_password(password)
    user.is_active = True
    invite.accepted_at = utcnow()
    db.flush()
    audit(
        db,
        {"user_id": user.id, "institution_id": user.institute_id},
        "person.joined",
        "user",
        user.id,
        {},
    )
    return user


def accept_invite(db: Session, token: str, password: str) -> User:
    raise RuleError("invalid", "Finish Register to create the account. The invite only creates the ID.")


def set_member_active(db: Session, actor: dict, user_id: int, active: bool) -> None:
    if actor is None or "IN" not in actor["roles"]:
        raise RuleError("denied", "Only an institute admin can enable or disable an account.")
    if user_id == actor["user_id"]:
        raise RuleError("denied", "You cannot change your own account this way.")
    person = db.get(User, user_id)
    if person is None or person.institute_id != actor["institution_id"]:
        raise RuleError("other", "That person is not at your institute.")
    if person.entity == "IN":
        raise RuleError("denied", "An institute admin account stays active.")
    person.is_active = bool(active)
    if not person.is_active:
        open_sessions = db.scalars(
            select(AuthSession).where(AuthSession.user_id == person.id, AuthSession.revoked_at.is_(None))
        ).all()
        now = utcnow()
        for session in open_sessions:
            session.revoked_at = now
    audit(
        db,
        actor,
        "person.enabled" if person.is_active else "person.disabled",
        "user",
        person.id,
        {},
    )
