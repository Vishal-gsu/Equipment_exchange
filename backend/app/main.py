import logging
import threading
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.config import database_label, get_settings
from app.db import SessionLocal, init_db
from app.errors import register_exception_handlers
from app.routers import admin, auth, exchange, meta, people
from app.accounts import ensure_operator
from app.fleet import ensure_demo_fleet
from app.seed import ensure_demo_passwords, ensure_dev_bench, link_catalog, seed_catalog, seed_categories, seed_if_empty

logger = logging.getLogger("equip")


def configure_logging(level: str) -> None:
    logger.setLevel(getattr(logging, level, logging.INFO))
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        logger.addHandler(handler)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    init_db()
    settings.storage_dir.mkdir(exist_ok=True)
    if settings.app_env == "production" and not settings.bootstrap_token:
        logger.warning("BOOTSTRAP_TOKEN is empty, so institute setup is closed.")
    db = SessionLocal()
    try:
        seed_categories(db)
        seed_catalog(db)
        if settings.seed_demo and settings.app_env != "production":
            seed_if_empty(db)
            ensure_demo_passwords(db)
            ensure_dev_bench(db)
            ensure_demo_fleet(db)
        link_catalog(db)
        ensure_operator(db)
        db.commit()
    finally:
        db.close()
    logger.info(
        "RePair ready env=%s database=%s mail=%s model=%s",
        settings.app_env,
        database_label(settings.database_url),
        "on" if settings.smtp_host and settings.smtp_from else "off",
        "on" if settings.llm_api_key else "off",
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    production = settings.app_env == "production"
    app = FastAPI(
        title="RePair",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None if production else "/docs",
        redoc_url=None if production else "/redoc",
        openapi_url=None if production else "/openapi.json",
    )
    register_exception_handlers(app)

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex
        request.state.request_id = request_id
        started = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request failed id=%s %s %s", request_id, request.method, request.url.path)
            raise
        response.headers["X-Request-Id"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        if request.url.path not in {"/api/health", "/api/ready"}:
            logger.info(
                "%s %s %s %.0fms id=%s",
                request.method,
                request.url.path,
                response.status_code,
                (time.perf_counter() - started) * 1000,
                request_id,
            )
        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            from app.mail import deliver_mail_jobs, mail_configured

            if mail_configured():
                threading.Thread(target=deliver_mail_jobs, daemon=True).start()
        return response

    if settings.trusted_hosts:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Actor-Id", "X-Requested-With", "X-Request-Id"],
    )
    app.include_router(meta.router)
    app.include_router(auth.router)
    app.include_router(people.router)
    app.include_router(admin.router)
    app.include_router(exchange.router)
    return app


app = create_app()
