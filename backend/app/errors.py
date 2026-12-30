import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.logic import RuleError, audit

logger = logging.getLogger("equip")


def status_for(code: str) -> int:
    if code == "unauthorized":
        return 401
    if code in {"denied", "no_duty"}:
        return 403
    if code == "missing":
        return 404
    return 400


def _persist_audit(event: dict | None) -> None:
    if not event:
        return
    from app.db import SessionLocal

    db = SessionLocal()
    try:
        audit(
            db,
            event.get("actor"),
            event["action"],
            event["entity_type"],
            event.get("entity_id"),
            event.get("details"),
        )
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("The audit row could not be saved")
    finally:
        db.close()


def integrity_message(exc: IntegrityError) -> tuple[int, str]:
    text = str(getattr(exc, "orig", exc)).lower()
    if "serial" in text or "equipment_institute_serial" in text:
        return 400, "That serial is already registered for your institution."
    if "one_open" in text or "spare_part" in text:
        return 400, "That part is already waiting. You can ask again after it is accepted or refused."
    if "email" in text:
        return 400, "That email already has an account."
    if "institute" in text and "name" in text:
        return 400, "This institute name is already registered. Use a different name, or open Register from an invite."
    return 400, "That change conflicts with a record already saved."


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RuleError)
    async def rule_error(_request: Request, exc: RuleError):
        _persist_audit(exc.audit_event)
        return JSONResponse(status_code=status_for(exc.code), content={"detail": exc.message, "code": exc.code})

    @app.exception_handler(IntegrityError)
    async def integrity_error(_request: Request, exc: IntegrityError):
        status, message = integrity_message(exc)
        logger.info("integrity conflict: %s", message)
        return JSONResponse(status_code=status, content={"detail": message, "code": "conflict"})

    @app.exception_handler(RequestValidationError)
    async def validation_error(_request: Request, exc: RequestValidationError):
        message = "Check the form and try again."
        errors = exc.errors()
        if len(errors) == 1:
            item = errors[0]
            loc = [str(part) for part in item.get("loc", []) if part not in {"body", "query"}]
            detail = item.get("msg", message)
            message = f"{' '.join(loc)}: {detail}" if loc else str(detail)
        return JSONResponse(status_code=422, content={"detail": message, "code": "invalid"})

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        if isinstance(exc, HTTPException):
            return await http_exception_handler(request, exc)
        logger.exception("request failed id=%s", getattr(request.state, "request_id", "-"))
        return JSONResponse(status_code=500, content={"detail": "That did not save.", "code": "error"})
