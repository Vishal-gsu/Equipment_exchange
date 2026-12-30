import os
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.accounts import (
    accept_invite,
    authenticate,
    bootstrap_institute,
    check_password_rules,
    complete_invited_register,
    invite_prefill,
    normalize_email,
    refuse_if_institute_open,
    register_institute,
    revoke_token,
    set_password,
    start_session,
)
from app.declarations import record_register, require_register
from app.config import get_settings
from app.db import get_db
from app.deps import client_ip, current_actor, presented_token, signed_in
from app.limiter import limiter
from app.logic import RuleError, audit, load_actor
from app.models import User
from app.uploads import detected_mime, max_bytes, safe_path, write_bytes
from app.otp import channels, check_code, send_code
from app.schemas import AcceptInviteIn, BootstrapIn, DevLoginIn, ForgotIn, LoginIn, OtpVerifyIn, RegisterIn, ResetIn
from app.security import CSRF_HEADER, CSRF_VALUE, attach_session_cookie, clear_session_cookie, hash_password, token_matches
from app.seed import BENCH_EMAILS, bench_groups

router = APIRouter()


def _limited(request: Request, key: str, limit: int, window: int) -> None:
    if limiter.allow(f"{key}:{client_ip(request)}", limit, window):
        return
    raise HTTPException(
        status_code=429,
        detail="Too many attempts. Wait and try again.",
        headers={"Retry-After": str(window)},
    )


def _open_session(response: Response, db: Session, user, remember: bool = False) -> dict:
    raw = start_session(db, user, remember=remember)
    attach_session_cookie(response, raw, remember=remember)
    return {"actor": load_actor(db, user.id), "auth": "session"}


def _development_only() -> None:
    settings = get_settings()
    if settings.app_env == "production" or not settings.seed_demo:
        raise HTTPException(status_code=404, detail="Not available.")


def _send_enabled(db: Session, *, purpose: str, email: str, phone: str, payload: dict) -> dict:
    available = channels()
    sent = []
    if available["email"]:
        send_code(db, purpose=purpose, channel="email", destination=email, payload=payload)
        sent.append("email")
    if available["phone"]:
        if not phone:
            raise RuleError("invalid", "Enter the phone number for the code.")
        send_code(db, purpose=purpose, channel="phone", destination=phone, payload=payload)
        sent.append("phone")
    return {"pending": True, "channels": sent, "email": email, "phone": phone, "remember": bool(payload.get("remember"))}


def _require_codes(db: Session, *, purpose: str, email: str, phone: str, codes: dict) -> dict:
    available = channels()
    payload = {}
    if available["email"]:
        payload = check_code(db, purpose=purpose, channel="email", destination=email, code=codes.get("email") or "")
    if available["phone"]:
        payload = check_code(db, purpose=purpose, channel="phone", destination=phone, code=codes.get("phone") or "") or payload
    return payload


@router.get("/api/auth/channels")
def auth_channels():
    available = channels()
    return {"email": available["email"], "phone": available["phone"], "forgot": available["any"]}


@router.get("/api/dev/bench")
def dev_bench(db: Session = Depends(get_db)):
    _development_only()
    return bench_groups(db)


@router.post("/api/dev/login")
def dev_login(body: DevLoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _development_only()
    settings = get_settings()
    _limited(request, "login", settings.login_limit, settings.login_window_seconds)
    user = db.scalar(select(User).where(User.id == body.user_id))
    if user is None or not user.is_active or user.email not in BENCH_EMAILS:
        raise HTTPException(status_code=404, detail="Not available.")
    return _open_session(response, db, user)


@router.post("/api/auth/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    settings = get_settings()
    _limited(request, "login", settings.login_limit, settings.login_window_seconds)
    user = authenticate(db, body.email, body.password)
    if channels()["any"]:
        return _send_enabled(
            db,
            purpose="login",
            email=user.email,
            phone=user.phone,
            payload={"user_id": user.id, "remember": body.remember},
        )
    return _open_session(response, db, user, remember=body.remember)


@router.post("/api/auth/login/verify")
def login_verify(body: OtpVerifyIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _limited(request, "login", get_settings().login_limit, get_settings().login_window_seconds)
    payload = _require_codes(db, purpose="login", email=body.email, phone=body.phone, codes=body.codes)
    user = db.get(User, int(payload.get("user_id") or 0))
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Sign in again.")
    return _open_session(response, db, user, remember=bool(payload.get("remember") or body.remember))


@router.post("/api/auth/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token, source = presented_token(request)
    if source == "cookie" and request.headers.get(CSRF_HEADER) != CSRF_VALUE:
        raise HTTPException(status_code=403, detail="This action was refused.")
    revoke_token(db, token)
    clear_session_cookie(response)
    return {"ok": True}


@router.get("/api/auth/invite")
def read_invite(token: str = "", db: Session = Depends(get_db)):
    return invite_prefill(db, token)


@router.post("/api/auth/register")
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _limited(request, "register", get_settings().register_limit, 3600)
    require_register(body.authority_declaration, body.terms_accepted)
    invite_token = (body.invite_token or "").strip()
    if channels()["any"]:
        check_password_rules(body.password)
        email = normalize_email(body.email)
        if invite_token:
            prefill = invite_prefill(db, invite_token)
            if email != prefill["email"]:
                raise RuleError("invalid", "Use the email address that received the invite.")
        else:
            refuse_if_institute_open(db, body.institute_name)
        payload = {
            "institute_name": body.institute_name,
            "email": email,
            "password_hash": hash_password(body.password),
            "address": body.address,
            "city": body.city,
            "state": body.state,
            "display_name": body.display_name,
            "position": body.position,
            "phone": body.phone,
            "authority_declaration": True,
            "terms_accepted": True,
            "invite_token": invite_token,
        }
        return _send_enabled(db, purpose="register", email=email, phone=body.phone, payload=payload)
    if invite_token:
        user = complete_invited_register(
            db,
            token=invite_token,
            email=body.email,
            password=body.password,
            display_name=body.display_name,
            position=body.position,
            phone=body.phone,
        )
        record_register(db, user.id)
        return _open_session(response, db, user)
    user = register_institute(
        db,
        institute_name=body.institute_name,
        email=body.email,
        password=body.password,
        address=body.address,
        city=body.city,
        state=body.state,
        display_name=body.display_name,
        position=body.position,
        phone=body.phone,
    )
    record_register(db, user.id)
    return _open_session(response, db, user)


@router.post("/api/auth/register/verify")
def register_verify(body: OtpVerifyIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _limited(request, "register", get_settings().register_limit, 3600)
    payload = _require_codes(db, purpose="register", email=body.email, phone=body.phone, codes=body.codes)
    require_register(bool(payload.get("authority_declaration")), bool(payload.get("terms_accepted")))
    invite_token = str(payload.get("invite_token") or "")
    if invite_token:
        user = complete_invited_register(
            db,
            token=invite_token,
            email=str(payload.get("email") or body.email),
            password=body.password or "unused-password-1",
            display_name=str(payload.get("display_name") or ""),
            position=str(payload.get("position") or ""),
            phone=str(payload.get("phone") or body.phone),
        )
        if payload.get("password_hash"):
            user.password_hash = str(payload["password_hash"])
        record_register(db, user.id)
        return _open_session(response, db, user)
    user = bootstrap_institute(
        db,
        institute_name=str(payload.get("institute_name") or ""),
        email=str(payload.get("email") or body.email),
        display_name=str(payload.get("display_name") or ""),
        phone=str(payload.get("phone") or body.phone),
        password=body.password or "unused-password-1",
        address=str(payload.get("address") or ""),
        city=str(payload.get("city") or ""),
        state=str(payload.get("state") or ""),
        position=str(payload.get("position") or ""),
    )
    if payload.get("password_hash"):
        user.password_hash = str(payload["password_hash"])
    record_register(db, user.id)
    return _open_session(response, db, user)


@router.post("/api/auth/forgot")
def forgot(body: ForgotIn, request: Request, db: Session = Depends(get_db)):
    _limited(request, "forgot", 8, 3600)
    if not channels()["any"]:
        raise HTTPException(status_code=404, detail="Not available.")
    email = normalize_email(body.email)
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user is None:
        return {"pending": True, "channels": []}
    channel = body.channel if body.channel in {"email", "phone"} else "email"
    destination = user.email if channel == "email" else user.phone
    send_code(db, purpose="reset", channel=channel, destination=destination, payload={"user_id": user.id})
    return {"pending": True, "channels": [channel]}


@router.post("/api/auth/reset")
def reset(body: ResetIn, request: Request, db: Session = Depends(get_db)):
    _limited(request, "reset", 8, 3600)
    if not channels()["any"]:
        raise HTTPException(status_code=404, detail="Not available.")
    email = normalize_email(body.email)
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user is None:
        raise RuleError("invalid", "That code does not match.")
    destination = user.email if body.channel != "phone" else user.phone
    check_code(db, purpose="reset", channel="phone" if body.channel == "phone" else "email", destination=destination, code=body.code)
    set_password(db, user, body.password)
    return {"ok": True}


@router.post("/api/auth/bootstrap")
def bootstrap(body: BootstrapIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _limited(request, "bootstrap", 5, 3600)
    settings = get_settings()
    if not token_matches(body.token, settings.bootstrap_token):
        raise HTTPException(status_code=403, detail="Institute setup is closed.")
    user = bootstrap_institute(
        db,
        institute_name=body.institute_name,
        email=body.email,
        display_name=body.display_name,
        phone=body.phone,
        password=body.password,
    )
    return _open_session(response, db, user)


@router.post("/api/auth/accept-invite")
def accept(body: AcceptInviteIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _limited(request, "accept", 10, 3600)
    user = accept_invite(db, body.token, body.password)
    return _open_session(response, db, user)


@router.get("/api/me")
def me(request: Request, actor: dict | None = Depends(current_actor)):
    auth = getattr(request.state, "auth_source", None) if actor else None
    return {"actor": actor, "auth": auth}


def _id_card_kind(raw: bytes) -> str:
    if raw.startswith(b"%PDF-"):
        return "pdf"
    return "image"


@router.post("/api/me/id-card")
def save_id_card(
    upload: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    user = db.get(User, actor["user_id"])
    if user is None:
        raise RuleError("missing", "That account is not available.")
    raw = upload.file.read(max_bytes("pdf") + 1)
    kind = _id_card_kind(raw)
    mime = detected_mime(kind, raw)
    suffix = {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/gif": ".gif",
        "image/webp": ".webp",
        "application/pdf": ".pdf",
    }[mime]
    name = f"idcard-{user.id}-{os.urandom(8).hex()}{suffix}"
    original = Path(upload.filename or "id-card").name.replace("\x00", "")[:200] or "id-card"
    path = get_settings().storage_dir / name
    write_bytes(path, raw)
    previous = user.id_card_stored
    user.id_card_stored = name
    user.id_card_mime = mime
    user.id_card_name = original
    db.flush()
    if previous and previous != name:
        old = safe_path(get_settings().storage_dir, previous)
        if old is not None:
            old.unlink(missing_ok=True)
    audit(db, actor, "account.id_card", "user", user.id, {"mime": mime})
    return {"ok": True, "name": original, "mime": mime}


@router.get("/api/me/id-card")
def read_id_card(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    user = db.get(User, actor["user_id"])
    if user is None or not user.id_card_stored:
        raise HTTPException(status_code=404, detail="No ID card is stored for this account.")
    path = safe_path(get_settings().storage_dir, user.id_card_stored)
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="No ID card is stored for this account.")
    disposition = "attachment" if user.id_card_mime == "application/pdf" else "inline"
    return FileResponse(path, media_type=user.id_card_mime, filename=user.id_card_name or "id-card", content_disposition_type=disposition)
