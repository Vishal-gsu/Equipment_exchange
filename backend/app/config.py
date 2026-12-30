"""Runtime settings.

Process environment wins over `backend/.env`. DATABASE_URL is read when the
engine is created, which is at import, so set it before starting the process.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parent.parent


def load_local_env() -> None:
    path = BACKEND_ROOT / ".env"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env()


def _flag(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _base_path(raw: str) -> str:
    value = (raw or "").strip()
    if not value or value == "/":
        return ""
    if not value.startswith("/"):
        value = "/" + value
    return value.rstrip("/")


def _list(name: str, default: str) -> list[str]:
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_env: str
    secret_key: str
    database_url: str
    cors_origins: list[str]
    session_hours: int
    seed_demo: bool
    bootstrap_token: str
    hierarchy: bool
    auto_migrate: bool
    log_level: str
    trusted_hosts: list[str]
    trust_proxy: bool
    storage_dir: Path
    login_limit: int
    login_window_seconds: int
    register_limit: int
    smtp_host: str
    smtp_port: int
    smtp_user: str
    smtp_password: str
    smtp_from: str
    smtp_tls: bool
    public_base_url: str
    base_path: str
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    admin_email: str
    admin_password: str
    admin_institute: str
    otp_email: bool
    otp_phone: bool
    sms_url: str
    sms_key: str
    sms_sender: str
    color_lab: bool


def get_settings() -> Settings:
    app_env = os.environ.get("APP_ENV", "development").strip().lower()
    session_hours = int(os.environ.get("SESSION_HOURS", "12") or "12")
    session_hours = min(max(session_hours, 1), 24 * 14)
    return Settings(
        app_env=app_env,
        secret_key=os.environ.get("SECRET_KEY", "dev-only-change-me-not-for-production"),
        database_url=os.environ.get("DATABASE_URL", "sqlite:///./equip.db"),
        cors_origins=_list("CORS_ORIGINS", "http://127.0.0.1:3000,http://localhost:3000"),
        session_hours=session_hours,
        seed_demo=_flag("SEED_DEMO", app_env != "production"),
        bootstrap_token=os.environ.get("BOOTSTRAP_TOKEN", "").strip(),
        hierarchy=_flag("HIERARCHY", True),
        auto_migrate=_flag("AUTO_MIGRATE", True),
        log_level=os.environ.get("LOG_LEVEL", "INFO").strip().upper(),
        trusted_hosts=_list("TRUSTED_HOSTS", ""),
        trust_proxy=_flag("TRUST_PROXY", False),
        storage_dir=BACKEND_ROOT / "storage",
        login_limit=int(os.environ.get("LOGIN_LIMIT", "10") or "10"),
        login_window_seconds=int(os.environ.get("LOGIN_WINDOW_SECONDS", "300") or "300"),
        register_limit=int(os.environ.get("REGISTER_LIMIT", "8") or "8"),
        smtp_host=os.environ.get("SMTP_HOST", "").strip(),
        smtp_port=int(os.environ.get("SMTP_PORT", "587") or "587"),
        smtp_user=os.environ.get("SMTP_USER", "").strip(),
        smtp_password=os.environ.get("SMTP_PASSWORD", ""),
        smtp_from=os.environ.get("SMTP_FROM", "").strip(),
        smtp_tls=_flag("SMTP_TLS", True),
        public_base_url=os.environ.get("PUBLIC_BASE_URL", "http://127.0.0.1:3001").strip().rstrip("/"),
        base_path=_base_path(os.environ.get("BASE_PATH", "")),
        llm_api_key=os.environ.get("LLM_API_KEY", "").strip(),
        llm_base_url=os.environ.get("LLM_BASE_URL", "https://api.x.ai/v1").strip().rstrip("/"),
        llm_model=os.environ.get("LLM_MODEL", "grok-4.3").strip(),
        admin_email=os.environ.get("ADMIN_EMAIL", "").strip(),
        admin_password=os.environ.get("ADMIN_PASSWORD", ""),
        admin_institute=os.environ.get("ADMIN_INSTITUTE", "RePair").strip() or "RePair",
        otp_email=_flag("OTP_EMAIL", False),
        otp_phone=_flag("OTP_PHONE", False),
        sms_url=os.environ.get("SMS_URL", "").strip(),
        sms_key=os.environ.get("SMS_KEY", "").strip(),
        sms_sender=os.environ.get("SMS_SENDER", "").strip(),
        color_lab=_flag("COLOR_LAB", False),
    )


def validate_production(settings: Settings) -> None:
    if settings.app_env not in {"development", "test", "production"}:
        raise RuntimeError("APP_ENV must be development, test, or production.")
    if settings.app_env != "production":
        return
    secret = settings.secret_key
    if len(secret) < 32 or secret.startswith("dev-only"):
        raise RuntimeError("Set SECRET_KEY to a unique secret of at least 32 characters before production.")
    if settings.database_url.startswith("sqlite"):
        raise RuntimeError("Production requires Postgres. Set DATABASE_URL to a postgresql+psycopg URL.")
    if settings.seed_demo:
        raise RuntimeError("Set SEED_DEMO=false in production. Sample people must not be created there.")
    if not settings.cors_origins:
        raise RuntimeError("Set CORS_ORIGINS to the public site origin.")


def database_label(url: str) -> str:
    if url.startswith("sqlite"):
        return "sqlite"
    if url.startswith("postgres"):
        return "postgres"
    return "other"
