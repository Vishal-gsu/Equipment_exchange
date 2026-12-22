from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.accounts import actor_from_token
from app.config import get_settings
from app.db import get_db
from app.logic import load_actor
from app.models import User
from app.security import CSRF_HEADER, CSRF_VALUE, SESSION_COOKIE

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def client_ip(request: Request) -> str:
    if get_settings().trust_proxy:
        forwarded = request.headers.get("x-forwarded-for", "")
        if forwarded:
            return forwarded.split(",")[0].strip()[:80] or "unknown"
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def presented_token(request: Request) -> tuple[str | None, str]:
    authorization = request.headers.get("authorization", "")
    if authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        return (token or None), "bearer"
    cookie = request.cookies.get(SESSION_COOKIE)
    if cookie:
        return cookie, "cookie"
    return None, ""


def _development_actor(db: Session, request: Request) -> dict | None:
    raw = request.headers.get("x-actor-id")
    if raw is None and request.method == "GET" and request.url.path.startswith("/api/files/"):
        raw = request.query_params.get("actor")
    if raw is None or raw == "":
        return None
    if get_settings().app_env == "production":
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    try:
        user_id = int(raw)
    except ValueError:
        raise HTTPException(status_code=400, detail="Choose a person from the development list.")
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=400, detail="That person is not in this development database.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account is disabled.")
    actor = load_actor(db, user_id)
    if actor is None:
        raise HTTPException(status_code=400, detail="That person is not in this development database.")
    return actor


def current_actor(request: Request, db: Session = Depends(get_db)) -> dict | None:
    token, source = presented_token(request)
    if token:
        if source == "cookie" and request.method not in SAFE_METHODS:
            if request.headers.get(CSRF_HEADER) != CSRF_VALUE:
                raise HTTPException(status_code=403, detail="This action was refused.")
        actor = actor_from_token(db, token)
        if actor is None:
            raise HTTPException(status_code=401, detail="Sign in again.")
        request.state.auth_source = "session"
        return actor
    actor = _development_actor(db, request)
    if actor is not None:
        request.state.auth_source = "development"
    return actor


def signed_in(actor: dict | None = Depends(current_actor)) -> dict:
    if actor is None:
        raise HTTPException(status_code=401, detail="Sign in to continue.")
    return actor
