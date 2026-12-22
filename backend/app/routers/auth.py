from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.accounts import accept_invite, authenticate, bootstrap_institute, register_institute, revoke_token, start_session
from app.config import get_settings
from app.db import get_db
from app.deps import client_ip, current_actor, presented_token
from app.limiter import limiter
from app.logic import load_actor
from app.models import User
from app.schemas import AcceptInviteIn, BootstrapIn, DevLoginIn, LoginIn, RegisterIn
from app.security import CSRF_HEADER, CSRF_VALUE, attach_session_cookie, clear_session_cookie, token_matches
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


def _open_session(response: Response, db: Session, user) -> dict:
    raw = start_session(db, user)
    attach_session_cookie(response, raw)
    return {"actor": load_actor(db, user.id), "auth": "session"}


def _development_only() -> None:
    settings = get_settings()
    if settings.app_env == "production" or not settings.seed_demo:
        raise HTTPException(status_code=404, detail="Not available.")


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
    return _open_session(response, db, user)


@router.post("/api/auth/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    token, source = presented_token(request)
    if source == "cookie" and request.headers.get(CSRF_HEADER) != CSRF_VALUE:
        raise HTTPException(status_code=403, detail="This action was refused.")
    revoke_token(db, token)
    clear_session_cookie(response)
    return {"ok": True}


@router.post("/api/auth/register")
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db)):
    _limited(request, "register", 8, 3600)
    user = register_institute(
        db,
        institute_name=body.institute_name,
        email=body.email,
        password=body.password,
    )
    return _open_session(response, db, user)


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
