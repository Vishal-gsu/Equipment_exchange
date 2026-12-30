"""Required register, sell, and buy declarations.

Each accepted box is stored with the policy version, time, user, and action.
"""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.logic import RuleError
from app.models import Declaration, utcnow

REGISTER_VERSION = "draft-2026-12"
SELL_VERSION = "draft-2026-12"
BUY_VERSION = "draft-2026-12"


def require_register(authority: bool, terms: bool) -> None:
    if not authority:
        raise RuleError("invalid", "Confirm that you are authorised to act for this institute.")
    if not terms:
        raise RuleError("invalid", "Read and agree to the Terms of Use and Listing Guidelines.")


def require_sell(accepted: bool) -> None:
    if not accepted:
        raise RuleError("invalid", "Confirm the supply listing declaration before saving.")


def require_buy(accepted: bool) -> None:
    if not accepted:
        raise RuleError("invalid", "Confirm the demand listing declaration before saving.")


def record(
    db: Session,
    user_id: int,
    action: str,
    version: str,
    *,
    equipment_id: int | None = None,
    need_id: int | None = None,
) -> Declaration:
    row = Declaration(
        user_id=user_id,
        action=action,
        version=version,
        equipment_id=equipment_id,
        need_id=need_id,
        accepted_at=utcnow(),
    )
    db.add(row)
    db.flush()
    return row


def record_register(db: Session, user_id: int) -> None:
    record(db, user_id, "register_authority", REGISTER_VERSION)
    record(db, user_id, "register_terms", REGISTER_VERSION)
