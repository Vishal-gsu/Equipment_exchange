"""Equipment-exchange rules carried from the spare portal.

A match is a candidate. It does not certify fit or safety.
Serial numbers and PDFs stay inside the owning institute until that
institute accepts the spare request.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.llm_log import input_key, record_llm_call
from app.mail import deliver_unsent, mail_configured
from app.models import (
    AuditLog,
    CatalogDecision,
    CatalogModel,
    CatalogPart,
    Category,
    Duty,
    Equipment,
    EquipmentFile,
    EquipmentPart,
    Inquiry,
    Institute,
    MatchNotice,
    MatchSuggestion,
    Notification,
    PartNeed,
    User,
    utcnow,
)

logger = logging.getLogger("equip")

OPERATIONAL = {"down", "condemned", "operational"}
WORKING = {"fully_working", "partially_working", "not_working"}
PART_CONDITIONS = {"working", "faulty", "missing"}
UNREPLIED = ("institute", "requested")
EXPIRY_DAYS = 14
HANDOVER_REMINDER_DAYS = 3


class RuleError(Exception):
    def __init__(self, code: str, message: str, audit_event: dict | None = None):
        self.code = code
        self.message = message
        self.audit_event = audit_event
        super().__init__(message)


def hierarchy_on() -> bool:
    from app.config import get_settings

    return get_settings().hierarchy


def is_manager(roles: list[str]) -> bool:
    if not hierarchy_on():
        return bool(roles)
    return "IN" in roles or "NODAL" in roles


def _manager_ids(db: Session, institute_id: int) -> list[int]:
    admins = db.scalars(
        select(User.id).where(User.institute_id == institute_id, User.entity == "IN", User.is_active.is_(True))
    ).all()
    nodals = db.scalars(
        select(Duty.user_id).where(
            Duty.institute_id == institute_id,
            Duty.role_code == "NODAL",
            Duty.status == "active",
        )
    ).all()
    return [*admins, *nodals]


def _notify(db: Session, user_ids: list[int], *, kind: str, title: str, body: str, href: str, except_user_id: int | None = None) -> None:
    seen: set[int] = set()
    for user_id in user_ids:
        if user_id is None or user_id == except_user_id or user_id in seen:
            continue
        seen.add(user_id)
        already = db.scalar(
            select(Notification.id).where(
                Notification.user_id == user_id,
                Notification.kind == kind,
                Notification.href == href,
            )
        )
        if already:
            continue
        db.add(
            Notification(
                user_id=user_id,
                kind=kind,
                title=title[:160],
                body=body[:400],
                href=href[:200],
            )
        )


def request_code(inquiry_id: int) -> str:
    return f"SR-{inquiry_id:05d}"


def audit(db: Session, actor: dict | None, action: str, entity_type: str, entity_id: int | None, details: dict | None = None) -> None:
    db.add(
        AuditLog(
            actor_user_id=None if actor is None else actor["user_id"],
            institute_id=None if actor is None else actor.get("institution_id") or None,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details_json=json.dumps(details or {}),
        )
    )


def load_actor(db: Session, user_id: int) -> dict | None:
    user = db.get(User, user_id)
    if user is None:
        return None
    institute = db.get(Institute, user.institute_id)
    roles: list[str] = []
    if user.entity == "IN":
        roles.append("IN")
    duties = db.scalars(
        select(Duty.role_code).where(
            Duty.user_id == user.id,
            Duty.institute_id == user.institute_id,
            Duty.status == "active",
        )
    ).all()
    roles.extend(duties)
    unique = list(dict.fromkeys(roles))
    if not hierarchy_on() and not unique:
        unique = ["MEMBER"]
    return {
        "user_id": user.id,
        "institution_id": user.institute_id,
        "institution_name": institute.name if institute else "",
        "display_name": user.display_name,
        "email": user.email,
        "phone": user.phone,
        "position": user.position,
        "city": institute.city if institute else "",
        "entity": user.entity,
        "roles": unique,
        "can_review": is_manager(unique),
        "can_people": is_manager(unique) if hierarchy_on() else "IN" in unique,
        "can_operate": _is_operator(user),
        "hierarchy": hierarchy_on(),
        "has_id_card": bool(user.id_card_stored),
    }


def _is_operator(user: User) -> bool:
    from app.config import get_settings

    address = (get_settings().admin_email or "").strip().lower()
    return bool(address) and user.email.lower() == address


def require_role(actor: dict | None) -> dict:
    if actor is None or not actor["roles"]:
        raise RuleError("no_duty", "This page opens after an institute admin names you nodal officer or custodian.")
    return actor


def _require_manager(actor: dict) -> None:
    if not is_manager(actor["roles"]):
        raise RuleError("denied", "Only an institute admin or a nodal officer can do this.")


def people(db: Session, actor: dict) -> list[dict]:
    require_role(actor)
    _require_manager(actor)
    users = db.scalars(select(User).where(User.institute_id == actor["institution_id"]).order_by(User.display_name)).all()
    rows = []
    for user in users:
        if user.id == actor["user_id"]:
            continue
        if not user.password_hash:
            continue
        person = load_actor(db, user.id)
        rows.append(
            {
                "user_id": user.id,
                "display_name": user.display_name,
                "email": user.email,
                "phone": user.phone,
                "entity": user.entity,
                "is_active": user.is_active,
                "roles": person["roles"] if person else [],
            }
        )
    return rows


def assign_duty(db: Session, actor: dict, user_id: int, role_code: str) -> None:
    require_role(actor)
    if role_code not in ("NODAL", "CUSTODIAN"):
        raise RuleError("denied", "That duty is not used here.")
    if role_code == "NODAL" and "IN" not in actor["roles"]:
        raise RuleError("denied", "Only an institute admin can name a nodal officer.")
    if role_code == "CUSTODIAN" and not is_manager(actor["roles"]):
        raise RuleError("denied", "Only an institute admin or a nodal officer can name a custodian.")
    if user_id == actor["user_id"]:
        raise RuleError("denied", "You are already signed in, so you are not in this list.")
    person = db.get(User, user_id)
    if person is None or person.institute_id != actor["institution_id"]:
        raise RuleError("other", "That person is not at your institute.")
    if not person.password_hash:
        raise RuleError("denied", "That person still needs to finish Register.")
    existing = db.scalar(
        select(Duty).where(
            Duty.user_id == user_id,
            Duty.institute_id == actor["institution_id"],
            Duty.role_code == role_code,
        )
    )
    if existing and existing.status == "active":
        raise RuleError("already", "That duty is already active.")
    if existing:
        existing.status = "active"
        existing.assigned_by = actor["user_id"]
    else:
        db.add(
            Duty(
                user_id=user_id,
                institute_id=actor["institution_id"],
                role_code=role_code,
                status="active",
                assigned_by=actor["user_id"],
            )
        )
    audit(db, actor, "duty.assigned", "duty", user_id, {"role_code": role_code})


def withdraw_duty(db: Session, actor: dict, user_id: int, role_code: str) -> None:
    require_role(actor)
    if role_code == "NODAL" and "IN" not in actor["roles"]:
        raise RuleError("denied", "Only an institute admin can withdraw a nodal officer.")
    if role_code == "CUSTODIAN" and not is_manager(actor["roles"]):
        raise RuleError("denied", "Only an institute admin or a nodal officer can withdraw a custodian.")
    if role_code not in ("NODAL", "CUSTODIAN"):
        raise RuleError("denied", "That duty is not used here.")
    duty = db.scalar(
        select(Duty).where(
            Duty.user_id == user_id,
            Duty.institute_id == actor["institution_id"],
            Duty.role_code == role_code,
            Duty.status == "active",
        )
    )
    if duty is None:
        raise RuleError("missing", "That duty is not active.")
    duty.status = "inactive"
    audit(db, actor, "duty.withdrawn", "duty", user_id, {"role_code": role_code})


def _optional_id(value) -> int | None:
    if value in (None, "", 0, "0"):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number or None


def _money(value, offered: bool) -> Decimal | None:
    if not offered:
        return None
    if value is None or value == "":
        raise RuleError("invalid", "An offered part needs a price in rupees.")
    try:
        amount = Decimal(str(value))
    except Exception as exc:
        raise RuleError("invalid", "Enter the price in rupees.") from exc
    amount = amount.quantize(Decimal("0.01"))
    if amount <= 0 or amount > Decimal("100000000"):
        raise RuleError("invalid", "Enter a price greater than zero.")
    return amount


def _price_out(value) -> float | None:
    if value is None:
        return None
    return float(value)


def _clean_parts(parts: list[dict]) -> list[dict]:
    if len(parts) > 50:
        raise RuleError("invalid", "List at most 50 parts.")
    cleaned = []
    for part in parts:
        name = (part.get("part_name") or "").strip()
        condition = part.get("condition_code") or ""
        if not name:
            continue
        if condition not in PART_CONDITIONS:
            raise RuleError("invalid", "Each part needs a condition of working, faulty, or missing.")
        offered = part.get("offered", True)
        if not isinstance(offered, bool):
            offered = str(offered).strip().lower() in {"1", "true", "yes", "on"}
        kind = str(part.get("offer_kind") or "").strip().lower()
        if offered and not kind:
            kind = "sell"
        if kind not in {"", "sell", "donate"}:
            raise RuleError("invalid", "Choose sell or donate.")
        if kind:
            offered = True
        if offered and condition != "working":
            raise RuleError("invalid", "Only a working part can be sold or donated.")
        price = None if kind == "donate" else _money(part.get("price_inr"), offered)
        cleaned.append(
            {
                "part_name": name[:120],
                "condition_code": condition,
                "offered": offered,
                "offer_kind": kind if offered else "",
                "price_inr": price,
                "catalog_part_id": _optional_id(part.get("catalog_part_id")),
            }
        )
    return cleaned


def _decision(db: Session, category_id: int, name: str) -> CatalogDecision | None:
    key = fold_match(name)
    if not key:
        return None
    return db.scalar(
        select(CatalogDecision).where(
            CatalogDecision.category_id == category_id,
            CatalogDecision.name_key == key,
        )
    )


def _store_decision(db: Session, category_id: int, name: str, allowed: bool, reason: str) -> CatalogDecision:
    key = fold_match(name)[:160]
    row = _decision(db, category_id, name)
    if row is None:
        row = CatalogDecision(
            category_id=category_id,
            name=name[:160],
            name_key=key,
            allowed=allowed,
            reason=(reason or "")[:400],
        )
        db.add(row)
    else:
        row.allowed = allowed
        row.reason = (reason or "")[:400]
        row.name = name[:160]
    db.flush()
    return row


def _require_wanted(db: Session, category_id: int, name: str) -> None:
    row = _decision(db, category_id, name)
    if row is not None and not row.allowed:
        raise RuleError("invalid", row.reason or "This equipment is not listed on this portal.")


def _already_wanted(db: Session, category_id: int, name: str, catalog_model_id: int | None) -> bool:
    decided = _decision(db, category_id, name)
    if decided is not None:
        return decided.allowed
    if catalog_model_id:
        row = db.get(CatalogModel, catalog_model_id)
        if row is not None and row.category_id == category_id:
            decided = _decision(db, row.category_id, row.name)
            if decided is not None:
                return decided.allowed
    return False


def _known_model(db: Session, category_id: int, name: str, catalog_model_id: int | None) -> CatalogModel | None:
    if catalog_model_id:
        row = db.get(CatalogModel, catalog_model_id)
        if row is None or row.category_id != category_id:
            raise RuleError("invalid", "Choose an instrument from this category.")
        return row
    key = fold_match(name)
    if not key:
        return None
    row = db.scalar(
        select(CatalogModel).where(CatalogModel.category_id == category_id, CatalogModel.name_key == key)
    )
    if row is not None and fold_match(row.name) != key:
        return None
    return row


def _bind_model(db: Session, category_id: int, name: str, catalog_model_id: int | None) -> CatalogModel:
    _require_wanted(db, category_id, name)
    row = _known_model(db, category_id, name, catalog_model_id)
    if row is not None:
        _require_wanted(db, category_id, row.name)
        return row
    key = fold_match(name)
    row = CatalogModel(category_id=category_id, name=name[:160], name_key=key[:160])
    db.add(row)
    db.flush()
    return row


def _bind_part(db: Session, model: CatalogModel, part_name: str, catalog_part_id: int | None) -> CatalogPart:
    if catalog_part_id:
        row = db.get(CatalogPart, catalog_part_id)
        if row is None or row.catalog_model_id != model.id:
            raise RuleError("invalid", "Choose a part of this instrument.")
        return row
    key = fold_match(part_name)
    row = db.scalar(
        select(CatalogPart).where(CatalogPart.catalog_model_id == model.id, CatalogPart.part_key == key)
    )
    if row is not None:
        return row
    row = CatalogPart(catalog_model_id=model.id, part_name=part_name[:120], part_key=key[:120])
    db.add(row)
    db.flush()
    return row


def _replace_parts(db: Session, equipment: Equipment, parts: list[dict]) -> None:
    model = db.get(CatalogModel, equipment.catalog_model_id) if equipment.catalog_model_id else None
    for old in db.scalars(select(EquipmentPart).where(EquipmentPart.equipment_id == equipment.id)).all():
        db.delete(old)
    db.flush()
    for part in parts:
        catalog_part = _bind_part(db, model, part["part_name"], part.get("catalog_part_id")) if model else None
        db.add(
            EquipmentPart(
                equipment_id=equipment.id,
                part_name=catalog_part.part_name if catalog_part else part["part_name"],
                catalog_part_id=catalog_part.id if catalog_part else None,
                condition_code=part["condition_code"],
                offered=part["offered"],
                offer_kind=part.get("offer_kind") or "",
                price_inr=part["price_inr"],
            )
        )


def _validate_equipment(payload: dict) -> dict:
    name = (payload.get("equipment_name") or "").strip()
    brand = (payload.get("original_brand") or "").strip()
    model = (payload.get("original_model") or "").strip()
    serial = (payload.get("serial_number") or "").strip()
    if not name or not brand or not model or not serial:
        raise RuleError("invalid", "Equipment name, manufacturer, model, and serial number are needed.")
    reason = (payload.get("listing_reason") or "").strip()
    operational = payload.get("operational_status") or ""
    working = payload.get("working_condition") or ""
    if reason == "down":
        operational, working = "down", "not_working"
    elif reason == "runs_failed":
        operational, working = "operational", "partially_working"
    elif reason == "retired":
        operational, working = "condemned", "not_working"
    elif reason == "down_parts":
        operational, working = "down", "partially_working"
    if operational not in OPERATIONAL or working not in WORKING:
        raise RuleError("invalid", "Say why this instrument needs a part, or why these parts are available.")
    category_id = int(payload.get("category_id") or 0)
    if category_id < 1:
        raise RuleError("invalid", "Choose a category.")
    return {
        "category_id": category_id,
        "equipment_name": name[:160],
        "original_brand": brand[:120],
        "original_model": model[:120],
        "instrument_revision": (payload.get("instrument_revision") or "").strip()[:80],
        "serial_number": serial[:120],
        "local_asset_number": (payload.get("local_asset_number") or "").strip()[:120],
        "operational_status": operational,
        "working_condition": working,
        "consolidation_opt_in": bool(payload.get("consolidation_opt_in")),
        "parts": _clean_parts(payload.get("parts") or []),
    }


def _serial_taken(db: Session, institution_id: int, serial: str, except_id: int = 0) -> bool:
    stmt = select(Equipment.id).where(
        Equipment.institution_id == institution_id,
        func.lower(Equipment.serial_number) == serial.lower(),
    )
    if except_id:
        stmt = stmt.where(Equipment.id != except_id)
    return db.scalar(stmt) is not None


def create_equipment(db: Session, actor: dict, payload: dict) -> Equipment:
    require_role(actor)
    from app.declarations import SELL_VERSION, record, require_sell

    require_sell(bool(payload.get("declaration")))
    data = _validate_equipment(payload)
    if db.get(Category, data["category_id"]) is None:
        raise RuleError("invalid", "Choose a category.")
    if _serial_taken(db, actor["institution_id"], data["serial_number"]):
        raise RuleError("serial", "That serial is already registered for your institution.")
    status = "approved" if is_manager(actor["roles"]) else "draft"
    now = utcnow()
    parts = data.pop("parts")
    wanted = _already_wanted(db, data["category_id"], data["equipment_name"], _optional_id(payload.get("catalog_model_id")))
    model = _bind_model(db, data["category_id"], data["equipment_name"], _optional_id(payload.get("catalog_model_id")))
    data["catalog_model_id"] = model.id
    data["equipment_name"] = model.name
    row = Equipment(
        institution_id=actor["institution_id"],
        custodian_user_id=actor["user_id"],
        reviewed_by=actor["user_id"] if status == "approved" else None,
        reviewed_at=now if status == "approved" else None,
        publication_status=status,
        offered=True,
        record_kind="offer",
        **data,
    )
    db.add(row)
    db.flush()
    _replace_parts(db, row, parts)
    if status == "approved":
        _admit_for_directory(db, actor, row, wanted)
    record(db, actor["user_id"], "sell", SELL_VERSION, equipment_id=row.id)
    audit(db, actor, "equipment.create", "equipment", row.id, {"publication_status": row.publication_status})
    if row.publication_status == "draft":
        _notify(
            db,
            _manager_ids(db, actor["institution_id"]),
            kind="listing_waiting",
            title="A listing is waiting",
            body=f"{row.equipment_name} can be listed in the directory.",
            href="/profile#equipment",
            except_user_id=actor["user_id"],
        )
    if row.publication_status == "approved" and row.review_status == "allowed":
        announce_listing(db, row)
        _notify_listing_result(db, actor, row, listing_report(db, row))
    return row


def update_equipment(db: Session, actor: dict, equipment_id: int, payload: dict) -> Equipment:
    require_role(actor)
    row = db.get(Equipment, equipment_id)
    if row is None or row.institution_id != actor["institution_id"]:
        raise RuleError("missing", "That equipment is not at your institute.")
    if "CUSTODIAN" in actor["roles"] and not is_manager(actor["roles"]) and row.custodian_user_id != actor["user_id"]:
        raise RuleError("denied", "You can edit the equipment you listed.")
    data = _validate_equipment(payload)
    if _serial_taken(db, actor["institution_id"], data["serial_number"], row.id):
        raise RuleError("serial", "That serial is already registered for your institution.")
    parts = data.pop("parts")
    wanted = _already_wanted(db, data["category_id"], data["equipment_name"], _optional_id(payload.get("catalog_model_id")))
    model = _bind_model(db, data["category_id"], data["equipment_name"], _optional_id(payload.get("catalog_model_id")))
    data["catalog_model_id"] = model.id
    data["equipment_name"] = model.name
    for key, value in data.items():
        setattr(row, key, value)
    row.updated_at = utcnow()
    _replace_parts(db, row, parts)
    audit(db, actor, "equipment.update", "equipment", row.id, {})
    if row.offered and row.publication_status == "draft" and is_manager(actor["roles"]):
        row.publication_status = "approved"
        row.reviewed_by = actor["user_id"]
        row.reviewed_at = utcnow()
        _admit_for_directory(db, actor, row, wanted)
    announce_listing(db, row)
    return row


def _change_publication(db: Session, actor: dict, equipment_id: int, source: str, target: str, action: str) -> Equipment:
    require_role(actor)
    _require_manager(actor)
    row = db.get(Equipment, equipment_id)
    if row is None or row.institution_id != actor["institution_id"] or row.publication_status != source:
        raise RuleError("denied", "That equipment cannot be moved from its current place.")
    row.publication_status = target
    row.reviewed_by = actor["user_id"]
    row.reviewed_at = utcnow()
    if target == "approved":
        wanted = _already_wanted(db, row.category_id, row.equipment_name, row.catalog_model_id)
        _admit_for_directory(db, actor, row, wanted)
    audit(db, actor, action, "equipment", row.id, {"review_status": row.review_status})
    if row.publication_status == "approved" and row.review_status == "allowed":
        announce_listing(db, row)
        _notify_listing_result(db, actor, row, listing_report(db, row))
    return row


def _listed(row: Equipment) -> bool:
    return row.publication_status == "approved" and row.offered and row.review_status == "allowed"


def _has_offered_part(db: Session, equipment_id: int) -> bool:
    return db.scalar(
        select(EquipmentPart.id).where(
            EquipmentPart.equipment_id == equipment_id,
            EquipmentPart.offered.is_(True),
        ).limit(1)
    ) is not None


def _directory_open(db: Session, row: Equipment | None) -> bool:
    return row is not None and _listed(row) and _has_offered_part(db, row.id)


def _close_listing_if_empty(db: Session, row: Equipment | None) -> None:
    if row is None or not row.offered:
        return
    if not _has_offered_part(db, row.id):
        row.offered = False


def _offered_parts(db: Session, equipment_id: int) -> list[dict]:
    return [part for part in _parts(db, equipment_id) if part["offered"]]


def _admit_for_directory(db: Session, actor: dict | None, row: Equipment, wanted: bool) -> None:
    _require_wanted(db, row.category_id, row.equipment_name)
    if wanted:
        row.review_status = "allowed"
        row.review_note = ""
        row.publication_status = "approved"
        _store_decision(db, row.category_id, row.equipment_name, True, "Already in the catalog.")
        record_llm_call(
            db,
            purpose="listing_review",
            key=input_key("catalog", row.category_id, fold_match(row.equipment_name)),
            reused=True,
        )
        return
    _review_for_directory(db, actor, row)


def _review_fields(db: Session, row: Equipment) -> dict:
    category = db.get(Category, row.category_id)
    return {
        "category": category.name if category else "",
        "name": row.equipment_name,
        "brand": row.original_brand,
        "model": row.original_model,
        "parts": [part["part_name"] for part in _parts(db, row.id)],
        "photo": _latest_file(db, row.id, "image") is not None,
    }


def _apply_stored_review(row: Equipment) -> None:
    if row.review_status == "allowed":
        row.publication_status = "approved"
        return
    row.publication_status = "draft"


def _review_for_directory(db: Session, actor: dict | None, row: Equipment) -> None:
    from app.review import listing_fingerprint, review_listing

    fields = _review_fields(db, row)
    fingerprint = listing_fingerprint(**fields)
    key = input_key("review", row.id, fingerprint)
    if row.review_fingerprint == fingerprint and row.review_status in {"allowed", "held", "refused"}:
        record_llm_call(db, purpose="listing_review", key=key, reused=True)
        _apply_stored_review(row)
        return
    from app.llm import configured

    called = configured()
    result = review_listing(**fields)
    if called:
        record_llm_call(db, purpose="listing_review", key=key, reused=False)
    verdict = result["verdict"]
    row.review_note = result.get("reason") or ""
    if verdict == "allow":
        row.review_status = "allowed"
        row.publication_status = "approved"
        row.review_fingerprint = fingerprint
        _store_decision(db, row.category_id, row.equipment_name, True, row.review_note or "Allowed for the directory.")
        return
    row.publication_status = "draft"
    row.review_status = {"pending": "pending", "hold": "held", "refuse": "refused"}.get(verdict, "held")
    if row.review_status in {"held", "refused"}:
        row.review_fingerprint = fingerprint
    if row.review_status == "refused":
        _store_decision(db, row.category_id, row.equipment_name, False, row.review_note or "This equipment is not listed on this portal.")
    if actor is not None:
        title = {
            "refused": "This listing was not added to the directory",
            "pending": "This listing is waiting for review",
        }.get(row.review_status, "This listing was held back from the directory")
        _notify(
            db,
            [row.custodian_user_id, *_manager_ids(db, row.institution_id)],
            kind="listing_review",
            title=title,
            body=row.review_note or row.equipment_name,
            href="/profile#equipment",
        )
        from app.mail import listing_review_copy, public_link, queue_mail

        user = db.get(User, row.custodian_user_id)
        if user and user.email:
            subject, text, html = listing_review_copy(
                verdict=row.review_status,
                instrument=row.equipment_name,
                parts=", ".join(fields["parts"]) or "the listed parts",
                reason=row.review_note,
                link=public_link("/profile"),
            )
            queue_mail(db, user_id=user.id, to_address=user.email, subject=subject, text=text, html=html)


def publish_equipment(db: Session, actor: dict, equipment_id: int) -> Equipment:
    return _change_publication(db, actor, equipment_id, "draft", "approved", "equipment.published")


def withdraw_equipment(db: Session, actor: dict, equipment_id: int) -> Equipment:
    return _change_publication(db, actor, equipment_id, "approved", "rejected", "equipment.withdrawn")


def restore_equipment(db: Session, actor: dict, equipment_id: int) -> Equipment:
    return _change_publication(db, actor, equipment_id, "rejected", "approved", "equipment.restored")


def _latest_file(db: Session, equipment_id: int, kind: str) -> EquipmentFile | None:
    return db.scalar(
        select(EquipmentFile)
        .where(EquipmentFile.equipment_id == equipment_id, EquipmentFile.kind == kind)
        .order_by(EquipmentFile.id.desc())
        .limit(1)
    )


def _parts(db: Session, equipment_id: int) -> list[dict]:
    rows = db.scalars(select(EquipmentPart).where(EquipmentPart.equipment_id == equipment_id).order_by(EquipmentPart.id)).all()
    return [
        {
            "part_name": row.part_name,
            "condition_code": row.condition_code,
            "offered": row.offered,
            "offer_kind": row.offer_kind,
            "catalog_part_id": row.catalog_part_id,
            "price_inr": _price_out(row.price_inr),
        }
        for row in rows
    ]


def equipment_card(db: Session, row: Equipment, *, include_serial: bool) -> dict:
    category = db.get(Category, row.category_id)
    institute = db.get(Institute, row.institution_id)
    image = _latest_file(db, row.id, "image")
    pdf = _latest_file(db, row.id, "pdf")
    card = {
        "id": row.id,
        "institution_id": row.institution_id,
        "institution_name": institute.name if institute else "",
        "equipment_name": row.equipment_name,
        "original_brand": row.original_brand,
        "original_model": row.original_model,
        "instrument_revision": row.instrument_revision,
        "operational_status": row.operational_status,
        "working_condition": row.working_condition,
        "publication_status": row.publication_status,
        "review_status": row.review_status,
        "review_note": row.review_note,
        "category_id": row.category_id,
        "category_name": category.name if category else "",
        "local_asset_number": row.local_asset_number,
        "consolidation_opt_in": row.consolidation_opt_in,
        "offered": row.offered,
        "catalog_model_id": row.catalog_model_id,
        "parts": _parts(db, row.id),
        "image_id": image.id if image else None,
        "pdf_id": pdf.id if pdf and include_serial else None,
        "serial_number": row.serial_number if include_serial else "",
    }
    return card


def list_own_equipment(db: Session, actor: dict) -> dict:
    require_role(actor)
    rows = db.scalars(
        select(Equipment)
        .where(
            Equipment.institution_id == actor["institution_id"],
            Equipment.record_kind == "offer",
        )
        .order_by(Equipment.equipment_name, Equipment.id)
    ).all()
    bands = {"private": [], "draft": [], "approved": [], "rejected": []}
    for row in rows:
        card = equipment_card(db, row, include_serial=True)
        card["can_offer"] = not row.offered
        card["can_publish"] = (
            is_manager(actor["roles"])
            and row.offered
            and row.publication_status == "draft"
            and row.review_status == "pending"
        )
        card["can_withdraw"] = is_manager(actor["roles"]) and row.offered and row.publication_status == "approved"
        card["can_restore"] = is_manager(actor["roles"]) and row.offered and row.publication_status == "rejected"
        if not row.offered:
            bands["private"].append(card)
        else:
            bands[row.publication_status].append(card)
    return bands


def own_equipment(db: Session, actor: dict, equipment_id: int) -> dict:
    require_role(actor)
    row = db.get(Equipment, equipment_id)
    if row is None or row.institution_id != actor["institution_id"]:
        raise RuleError("missing", "That equipment is not at your institute.")
    card = equipment_card(db, row, include_serial=True)
    card["can_offer"] = not row.offered
    card["can_publish"] = (
        is_manager(actor["roles"])
        and row.offered
        and row.publication_status == "draft"
        and row.review_status == "pending"
    )
    card["can_withdraw"] = is_manager(actor["roles"]) and row.offered and row.publication_status == "approved"
    card["can_restore"] = is_manager(actor["roles"]) and row.offered and row.publication_status == "rejected"
    return card


def directory(db: Session, actor: dict, query: str = "", category_id: int = 0) -> list[dict]:
    require_role(actor)
    stmt = select(Equipment).where(
        Equipment.publication_status == "approved",
        Equipment.review_status == "allowed",
        Equipment.offered.is_(True),
        Equipment.institution_id != actor["institution_id"],
    )
    if category_id:
        stmt = stmt.where(Equipment.category_id == category_id)
    needle = query.strip().lower()
    rows = db.scalars(stmt.order_by(Equipment.equipment_name, Equipment.id)).all()
    cards = []
    for row in rows:
        if needle and needle not in " ".join(
            [row.equipment_name, row.original_brand, row.original_model, row.instrument_revision]
        ).lower():
            continue
        if not _has_offered_part(db, row.id):
            continue
        card = equipment_card(db, row, include_serial=False)
        card["parts"] = _offered_parts(db, row.id)
        cards.append(card)
    return cards


def directory_one(db: Session, actor: dict, equipment_id: int) -> dict:
    require_role(actor)
    row = db.get(Equipment, equipment_id)
    if row is None or not _directory_open(db, row) or row.institution_id == actor["institution_id"]:
        raise RuleError("missing", "That listing is not in the directory.")
    card = equipment_card(db, row, include_serial=False)
    card["parts"] = _offered_parts(db, row.id)
    card["my_equipment"] = [
        {
            "id": item.id,
            "equipment_name": item.equipment_name,
            "original_model": item.original_model,
            "private": not item.offered,
        }
        for item in db.scalars(
            select(Equipment).where(
                Equipment.institution_id == actor["institution_id"],
                or_(Equipment.publication_status == "approved", Equipment.offered.is_(False)),
            ).order_by(Equipment.equipment_name)
        ).all()
    ]
    return card


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _waiting_since(row: Inquiry) -> datetime:
    return _as_utc(row.waiting_since) or _as_utc(row.created_at) or utcnow()


def sweep_request_clocks(db: Session) -> None:
    """Expire unreplied requests after 14 days, then send the 3-day handover reminder."""
    expire_unreplied(db)
    retire_handed_over_parts(db)
    remind_unconfirmed(db)


def retire_handed_over_parts(db: Session) -> int:
    """A confirmed handover takes that spare out of matching, including older rows."""
    rows = db.scalars(
        select(Inquiry).where(
            Inquiry.status == "handed_over",
            Inquiry.removed_at.is_(None),
        )
    ).all()
    retired = 0
    for row in rows:
        target = db.get(Equipment, row.equipment_id)
        if target is None:
            continue
        part = _named_part(db, target.id, row.spare_part_name, row.equipment_part_id)
        if part is None:
            continue
        row.equipment_part_id = part.id
        if part.offered:
            part.offered = False
            part.offer_kind = ""
            retired += 1
        _close_listing_if_empty(db, target)
    if retired:
        db.flush()
    return retired


def expire_unreplied(db: Session) -> int:
    cutoff = utcnow() - timedelta(days=EXPIRY_DAYS)
    rows = db.scalars(
        select(Inquiry).where(
            Inquiry.status.in_(UNREPLIED),
            Inquiry.removed_at.is_(None),
        )
    ).all()
    expired = 0
    for row in rows:
        if _waiting_since(row) > cutoff:
            continue
        previous = row.status
        row.status = "expired"
        row.close_reason = "unreplied_home" if previous == "institute" else "unreplied"
        row.decision_note = "Expired: no reply in 14 days."
        row.decided_at = utcnow()
        audit(db, None, "inquiry.expired", "inquiry", row.id, {"previous": previous})
        _notify_expiry(db, row, previous)
        expired += 1
    if expired:
        db.flush()
    return expired


def _notify_expiry(db: Session, row: Inquiry, previous: str) -> None:
    from app.mail import notice_copy, public_link, queue_mail

    target = db.get(Equipment, row.equipment_id)
    asking_ids = [row.requested_by, *_manager_ids(db, row.requesting_institution_id)]
    _notify(
        db,
        asking_ids,
        kind="request_expired",
        title="A spare request expired",
        body=f"{row.spare_part_name} had no reply in 14 days.",
        href=f"/requests/{row.id}",
    )
    requester = db.get(User, row.requested_by)
    if requester and requester.email and target is not None:
        subject, text, html = notice_copy(
            title="A spare request expired",
            instrument=target.equipment_name,
            part=row.spare_part_name,
            code=request_code(row.id),
            link=public_link(f"/requests/{row.id}"),
            extra="There was no reply in 14 days.",
        )
        queue_mail(db, user_id=requester.id, to_address=requester.email, subject=subject, text=text, html=html)
    if previous != "requested" or target is None:
        return
    supply_ids = [target.custodian_user_id, *_manager_ids(db, target.institution_id)]
    _notify(
        db,
        supply_ids,
        kind="request_expired",
        title="A spare request expired",
        body=f"{row.spare_part_name} had no reply in 14 days.",
        href=f"/approvals?request={row.id}",
    )
    seen = set()
    for user_id in supply_ids:
        user = db.get(User, user_id)
        if user is None or not user.email or user.id in seen:
            continue
        seen.add(user.id)
        subject, text, html = notice_copy(
            title="A spare request expired",
            instrument=target.equipment_name,
            part=row.spare_part_name,
            code=request_code(row.id),
            link=public_link("/approvals"),
            extra="There was no reply in 14 days.",
        )
        queue_mail(db, user_id=user.id, to_address=user.email, subject=subject, text=text, html=html)


def create_inquiry(db: Session, actor: dict, equipment_id: int, own_equipment_id: int, spare: str, note: str, need_id: int | None = None) -> Inquiry:
    require_role(actor)
    sweep_request_clocks(db)
    spare = spare.strip()
    note = note.strip()
    if not spare or not note:
        raise RuleError("invalid", "Name the spare and say which instrument of yours needs it.")
    target = db.get(Equipment, equipment_id)
    if target is None or not _directory_open(db, target) or target.institution_id == actor["institution_id"]:
        raise RuleError("missing", "That listing is not open for a request.")
    own = db.get(Equipment, own_equipment_id)
    held_here = own is not None and own.institution_id == actor["institution_id"] and (own.publication_status == "approved" or not own.offered)
    if not held_here:
        raise RuleError("missing", "Choose one of your instruments that is already in the directory, or the one you recorded for this part.")
    need = db.get(PartNeed, need_id) if need_id else None
    if need is not None and (need.institution_id != actor["institution_id"] or need.status != "open"):
        raise RuleError("missing", "That spare ask is not open at your institute.")
    part = db.scalar(
        select(EquipmentPart).where(
            EquipmentPart.equipment_id == equipment_id,
            EquipmentPart.offered.is_(True),
            func.lower(EquipmentPart.part_name) == spare.lower(),
        )
    )
    if part is None and need is not None and need.catalog_part_id:
        part = db.scalar(
            select(EquipmentPart).where(
                EquipmentPart.equipment_id == equipment_id,
                EquipmentPart.offered.is_(True),
                EquipmentPart.catalog_part_id == need.catalog_part_id,
            )
        )
    if part is None:
        named = db.scalar(
            select(EquipmentPart).where(
                EquipmentPart.equipment_id == equipment_id,
                func.lower(EquipmentPart.part_name) == spare.lower(),
            )
        )
        if named is not None and not named.offered:
            raise RuleError("missing", "That spare is not offered.")
    waiting = db.scalar(
        select(Inquiry.id).where(
            Inquiry.requesting_institution_id == actor["institution_id"],
            Inquiry.equipment_id == equipment_id,
            Inquiry.status.in_(("institute", "requested")),
            func.lower(Inquiry.spare_part_name) == spare.lower(),
        )
    )
    if waiting:
        raise RuleError("open", "That part is already waiting. You can ask again after it is accepted or refused.")
    status = "requested" if is_manager(actor["roles"]) else "institute"
    row = Inquiry(
        equipment_id=equipment_id,
        requesting_institution_id=actor["institution_id"],
        requested_by=actor["user_id"],
        requester_equipment_id=own_equipment_id,
        need_id=need.id if need else None,
        equipment_part_id=part.id if part else None,
        status=status,
        request_note=note[:1000],
        spare_part_name=spare[:120],
        waiting_since=utcnow(),
    )
    db.add(row)
    db.flush()
    audit(db, actor, "inquiry.create", "inquiry", row.id, {"equipment_id": equipment_id, "status": status})
    if status == "institute":
        _notify(
            db,
            _manager_ids(db, actor["institution_id"]),
            kind="request_waiting",
            title="A request is waiting",
            body=f"{spare} is waiting for your institute to send it on.",
            href=f"/requests/{row.id}",
            except_user_id=actor["user_id"],
        )
    else:
        _notify(
            db,
            [target.custodian_user_id, *_manager_ids(db, target.institution_id)],
            kind="request_received",
            title="Someone asked for a spare",
            body=f"{spare} on {target.equipment_name}.",
            href=f"/approvals?request={row.id}",
            except_user_id=actor["user_id"],
        )
        _queue_request_mail(db, row, "A request is waiting for your institute")
    return row


def _visible_inquiries(db: Session, actor: dict) -> list[Inquiry]:
    manager = is_manager(actor["roles"])
    rows = db.scalars(select(Inquiry).order_by(Inquiry.id.desc())).all()
    visible = []
    for row in rows:
        if row.removed_at is not None:
            continue
        target = db.get(Equipment, row.equipment_id)
        if target is None:
            continue
        outgoing = row.requesting_institution_id == actor["institution_id"] and (
            manager or row.requested_by == actor["user_id"]
        )
        hidden_from_holder = row.status in ("institute", "home_refused") or (
            row.status == "expired" and row.close_reason == "unreplied_home"
        )
        incoming = manager and target.institution_id == actor["institution_id"] and not hidden_from_holder
        if outgoing or incoming:
            visible.append(row)
    return visible


def _inquiry_view(db: Session, actor: dict, row: Inquiry) -> dict:
    target = db.get(Equipment, row.equipment_id)
    own = db.get(Equipment, row.requester_equipment_id)
    owner = db.get(Institute, target.institution_id)
    asking = db.get(Institute, row.requesting_institution_id)
    requester = db.get(User, row.requested_by)
    incoming = target.institution_id == actor["institution_id"]
    accepted = row.status in ("approved", "chosen", "handed_over")
    show_private = incoming or accepted
    image = _latest_file(db, target.id, "image")
    pdf = _latest_file(db, target.id, "pdf") if show_private else None
    labels = {
        ("outgoing", "institute"): "Waiting for your institute approval",
        ("outgoing", "requested"): "Waiting from other institute",
        ("outgoing", "approved"): "Contact shared",
        ("outgoing", "chosen"): "We will take this part",
        ("outgoing", "handed_over"): "Part handed over",
        ("outgoing", "closed"): "Closed: another institute was chosen",
        ("outgoing", "refused"): "Refused",
        ("outgoing", "home_refused"): "Refused by your institute",
        ("outgoing", "expired"): "Expired: no reply in 14 days",
        ("incoming", "requested"): "Waiting for your approval",
        ("incoming", "approved"): "Contact shared",
        ("incoming", "chosen"): "The other institute will take this part",
        ("incoming", "handed_over"): "Part handed over",
        ("incoming", "closed"): "Closed: another institute was chosen",
        ("incoming", "refused"): "Refused",
        ("incoming", "expired"): "Expired: no reply in 14 days",
    }
    side = "incoming" if incoming else "outgoing"
    contact = []
    if accepted and incoming and requester:
        contact = [{"display_name": requester.display_name, "email": requester.email, "phone": requester.phone, "kind": "requester"}]
    elif accepted and not incoming:
        nodals = _nodal_contacts(db, target.institution_id)
        if nodals:
            contact = nodals
        elif row.decided_by:
            decider = db.get(User, row.decided_by)
            if decider:
                contact = [{"display_name": decider.display_name, "email": decider.email, "phone": decider.phone, "kind": "accepted_by"}]
    return {
        "id": row.id,
        "code": request_code(row.id),
        "side": side,
        "status": row.status,
        "label": labels.get((side, row.status), row.status),
        "spare_part_name": row.spare_part_name,
        "request_note": row.request_note,
        "decision_note": row.decision_note,
        "created_at": row.created_at.isoformat() if row.created_at else "",
        "equipment_name": target.equipment_name,
        "original_brand": target.original_brand,
        "original_model": target.original_model,
        "owner_name": owner.name if owner else "",
        "requester_institution": asking.name if asking else "",
        "own_equipment_name": own.equipment_name if own else "",
        "own_model": own.original_model if own else "",
        "serial_number": target.serial_number if show_private else "",
        "own_serial": own.serial_number if own and not incoming else "",
        "image_id": image.id if image else None,
        "pdf_id": pdf.id if pdf else None,
        "pdf_name": pdf.original_name if pdf else "",
        "contact": contact,
        "city": (asking.city if incoming and asking else owner.city if owner else ""),
        "need_id": row.need_id,
        "equipment_part_id": row.equipment_part_id,
        "close_reason": row.close_reason,
        "handover": "unconfirmed" if row.status in ("approved", "chosen") else ("handed_over" if row.status == "handed_over" else ""),
        "can_release": (not incoming) and row.status == "institute" and is_manager(actor["roles"]),
        "can_decide": incoming and row.status == "requested" and is_manager(actor["roles"]),
        "can_choose": (not incoming) and row.status == "approved",
        "can_hand_over": incoming and row.status in ("approved", "chosen") and is_manager(actor["roles"]),
        "can_ask_again": row.status in ("approved", "refused", "home_refused", "closed", "expired"),
    }


def _nodal_contacts(db: Session, institution_id: int) -> list[dict]:
    duties = db.scalars(
        select(Duty).where(
            Duty.institute_id == institution_id,
            Duty.role_code == "NODAL",
            Duty.status == "active",
        )
    ).all()
    people_rows = []
    for duty in duties:
        user = db.get(User, duty.user_id)
        if user:
            people_rows.append(
                {"display_name": user.display_name, "email": user.email, "phone": user.phone, "kind": "nodal"}
            )
    people_rows.sort(key=lambda item: item["display_name"])
    return people_rows


def list_inquiries(db: Session, actor: dict, side: str) -> list[dict]:
    require_role(actor)
    sweep_request_clocks(db)
    if side == "approvals" and not is_manager(actor["roles"]):
        raise RuleError("denied", "Approvals are for the institute admin and the nodal officer.")
    views = []
    for row in _visible_inquiries(db, actor):
        view = _inquiry_view(db, actor, row)
        if side == "requests" and view["side"] != "outgoing":
            continue
        if side == "approvals" and view["side"] != "incoming":
            continue
        views.append(view)
    return views


def release_inquiry(db: Session, actor: dict, inquiry_id: int, send: bool, note: str) -> Inquiry:
    require_role(actor)
    _require_manager(actor)
    sweep_request_clocks(db)
    row = db.get(Inquiry, inquiry_id)
    if row is None or row.requesting_institution_id != actor["institution_id"] or row.status != "institute":
        raise RuleError("denied", "This request is not waiting for your institute.")
    if send:
        row.status = "requested"
        row.waiting_since = utcnow()
        audit(db, actor, "inquiry.release", "inquiry", row.id, {})
        target = db.get(Equipment, row.equipment_id)
        if target is not None:
            _notify(
                db,
                [target.custodian_user_id, *_manager_ids(db, target.institution_id)],
                kind="request_received",
                title="Someone asked for a spare",
                body=f"{row.spare_part_name} on {target.equipment_name}.",
                href=f"/approvals?request={row.id}",
            )
    else:
        note = note.strip()
        if not note:
            raise RuleError("invalid", "A refusal needs a note.")
        row.status = "home_refused"
        row.decision_note = note[:1000]
        row.decided_by = actor["user_id"]
        row.decided_at = datetime.now(timezone.utc)
        audit(db, actor, "inquiry.home_refused", "inquiry", row.id, {})
        _notify(
            db,
            [row.requested_by],
            kind="request_decided",
            title="Your institute refused the request",
            body=row.spare_part_name,
            href=f"/requests/{row.id}",
        )
    return row


def decide_inquiry(db: Session, actor: dict, inquiry_id: int, decision: str, note: str) -> Inquiry:
    require_role(actor)
    _require_manager(actor)
    if decision not in ("approved", "refused"):
        raise RuleError("denied", "Accept or refuse this request.")
    if decision == "refused" and not note.strip():
        raise RuleError("invalid", "A refusal needs a note.")
    sweep_request_clocks(db)
    row = db.get(Inquiry, inquiry_id)
    target = db.get(Equipment, row.equipment_id) if row else None
    if row is None or target is None or target.institution_id != actor["institution_id"] or row.status != "requested":
        raise RuleError("denied", "This request is not waiting for your approval.")
    row.status = decision
    row.decision_note = note.strip()[:1000]
    row.decided_by = actor["user_id"]
    row.decided_at = datetime.now(timezone.utc)
    audit(db, actor, f"inquiry.{decision}", "inquiry", row.id, {})
    _notify(
        db,
        [row.requested_by],
        kind="request_decided",
        title="Contact was shared" if decision == "approved" else "The request was refused",
        body=row.spare_part_name if decision != "approved" else f"{row.spare_part_name}. This is contact permission, not a completed transfer.",
        href=f"/requests/{row.id}",
    )
    if decision == "approved":
        contact = _contact_line(db, target.institution_id, row.decided_by)
        extra = "This is permission to share contact. It is not a completed transfer."
        if contact:
            extra = f"{extra} {contact}"
        _queue_request_mail(db, row, "Contact was shared", extra=extra, to_requester=True)
    else:
        _queue_request_mail(db, row, "A request was refused", extra=row.decision_note, to_requester=True)
    return row


def _contact_line(db: Session, institution_id: int, decided_by: int | None) -> str:
    institute = db.get(Institute, institution_id)
    city = institute.city if institute and institute.city else ""
    nodals = _nodal_contacts(db, institution_id)
    person = nodals[0] if nodals else None
    if person is None and decided_by:
        user = db.get(User, decided_by)
        if user:
            person = {"display_name": user.display_name, "email": user.email, "phone": user.phone}
    bits = [institute.name if institute else "", city]
    if person:
        bits.extend([person.get("display_name") or "", person.get("email") or "", person.get("phone") or ""])
    return " · ".join(bit for bit in bits if bit)


def _queue_request_mail(db: Session, row: Inquiry, title: str, extra: str = "", to_requester: bool = False) -> None:
    from app.mail import notice_copy, public_link, queue_mail

    target = db.get(Equipment, row.equipment_id)
    if target is None:
        return
    if to_requester:
        user = db.get(User, row.requested_by)
        recipients = [user] if user else []
        link = public_link(f"/requests/{row.id}")
    else:
        recipients = [db.get(User, user_id) for user_id in [target.custodian_user_id, *_manager_ids(db, target.institution_id)]]
        link = public_link("/approvals")
    subject, text, html = notice_copy(
        title=title,
        instrument=f"{target.equipment_name}, {target.original_brand} {target.original_model}".strip(),
        part=row.spare_part_name,
        code=request_code(row.id),
        link=link,
        extra=extra,
    )
    seen = set()
    for user in recipients:
        if user is None or not user.email or user.id in seen:
            continue
        seen.add(user.id)
        queue_mail(db, user_id=user.id, to_address=user.email, subject=subject, text=text, html=html)


def choose_inquiry(db: Session, actor: dict, inquiry_id: int) -> Inquiry:
    """Buyer marks the accepted request they will take. Other requests for that need close."""
    require_role(actor)
    row = db.get(Inquiry, inquiry_id)
    if row is None or row.requesting_institution_id != actor["institution_id"] or row.status != "approved":
        raise RuleError("denied", "Choose an accepted request from your institute.")
    if not is_manager(actor["roles"]) and row.requested_by != actor["user_id"]:
        raise RuleError("denied", "You can choose the request you sent.")
    need = db.get(PartNeed, row.need_id) if row.need_id else None
    row.status = "chosen"
    row.close_reason = ""
    if need is not None:
        need.status = "fulfilled"
        others = db.scalars(
            select(Inquiry).where(
                Inquiry.need_id == need.id,
                Inquiry.id != row.id,
                Inquiry.removed_at.is_(None),
                Inquiry.status.in_(("institute", "requested", "approved")),
            )
        ).all()
        for other in others:
            other.status = "closed"
            other.close_reason = "another_institute"
            other.decision_note = "Closed: another institute was chosen"
            other.decided_at = utcnow()
    audit(
        db,
        actor,
        "inquiry.chosen",
        "inquiry",
        row.id,
        {"need_id": row.need_id, "equipment_part_id": row.equipment_part_id},
    )
    return row


def _named_part(db: Session, equipment_id: int, spare: str, part_id: int | None) -> EquipmentPart | None:
    if part_id:
        part = db.get(EquipmentPart, part_id)
        if part is not None and part.equipment_id == equipment_id:
            return part
    return db.scalar(
        select(EquipmentPart).where(
            EquipmentPart.equipment_id == equipment_id,
            func.lower(EquipmentPart.part_name) == spare.lower(),
        )
    )


def hand_over_inquiry(db: Session, actor: dict, inquiry_id: int) -> Inquiry:
    """Seller marks the part handed over. The same part cannot go to two buyers."""
    require_role(actor)
    _require_manager(actor)
    row = db.get(Inquiry, inquiry_id)
    target = db.get(Equipment, row.equipment_id) if row else None
    if row is None or target is None or target.institution_id != actor["institution_id"] or row.status not in ("approved", "chosen"):
        raise RuleError("denied", "This request is not waiting for handover.")
    part = _named_part(db, target.id, row.spare_part_name, row.equipment_part_id)
    if part is not None:
        row.equipment_part_id = part.id
        taken = db.scalar(
            select(Inquiry.id).where(
                Inquiry.equipment_part_id == part.id,
                Inquiry.id != row.id,
                Inquiry.status == "handed_over",
            )
        )
        if taken:
            raise RuleError("denied", "That part has already been handed over.")
        part.offered = False
        part.offer_kind = ""
        db.flush()
        _close_listing_if_empty(db, target)
    row.status = "handed_over"
    if row.need_id:
        need = db.get(PartNeed, row.need_id)
        if need is not None and need.status == "open":
            need.status = "fulfilled"
    others = db.scalars(
        select(Inquiry).where(
            Inquiry.equipment_id == target.id,
            Inquiry.id != row.id,
            Inquiry.removed_at.is_(None),
            Inquiry.status.in_(("institute", "requested", "approved", "chosen")),
            func.lower(Inquiry.spare_part_name) == row.spare_part_name.lower(),
        )
    ).all()
    for other in others:
        other.status = "closed"
        other.close_reason = "handed_over"
        other.decision_note = "Closed: the part was handed over"
    audit(
        db,
        actor,
        "inquiry.handed_over",
        "inquiry",
        row.id,
        {"need_id": row.need_id, "equipment_part_id": row.equipment_part_id},
    )
    return row


def remind_unconfirmed(db: Session) -> int:
    from app.mail import notice_copy, public_link, queue_mail

    cutoff = utcnow() - timedelta(days=HANDOVER_REMINDER_DAYS)
    rows = db.scalars(
        select(Inquiry).where(
            Inquiry.status.in_(("approved", "chosen")),
            Inquiry.removed_at.is_(None),
            Inquiry.decided_at.is_not(None),
            Inquiry.decided_at <= cutoff,
        )
    ).all()
    sent = 0
    for row in rows:
        already = db.scalar(
            select(Notification.id).where(
                Notification.kind == "handover_reminder",
                Notification.href == f"/requests/{row.id}",
            )
        )
        if already:
            continue
        target = db.get(Equipment, row.equipment_id)
        if target is None:
            continue
        _notify(
            db,
            [row.requested_by, target.custodian_user_id],
            kind="handover_reminder",
            title="Handover is not confirmed",
            body=row.spare_part_name,
            href=f"/requests/{row.id}",
        )
        user = db.get(User, row.requested_by)
        if user and user.email:
            subject, text, html = notice_copy(
                title="Reminder: an accepted request is still waiting for handover",
                instrument=target.equipment_name,
                part=row.spare_part_name,
                code=request_code(row.id),
                link=public_link(f"/requests/{row.id}"),
                extra="Handover is not confirmed.",
            )
            queue_mail(db, user_id=user.id, to_address=user.email, subject=subject, text=text, html=html)
        sent += 1
    return sent


def offer_equipment(db: Session, actor: dict, equipment_id: int) -> Equipment:
    """Move a private instrument onto the listing path."""
    require_role(actor)
    row = db.get(Equipment, equipment_id)
    if row is None or row.institution_id != actor["institution_id"] or row.offered:
        raise RuleError("denied", "That instrument is not waiting to be added.")
    if row.record_kind == "need":
        raise RuleError("denied", "This instrument was recorded because it needs a spare. It stays off the directory.")
    if "CUSTODIAN" in actor["roles"] and not is_manager(actor["roles"]) and row.custodian_user_id != actor["user_id"]:
        raise RuleError("denied", "You can list the instrument you recorded.")
    row.offered = True
    if is_manager(actor["roles"]) and row.publication_status == "draft":
        row.publication_status = "approved"
        row.reviewed_by = actor["user_id"]
        row.reviewed_at = utcnow()
        wanted = _already_wanted(db, row.category_id, row.equipment_name, row.catalog_model_id)
        _admit_for_directory(db, actor, row, wanted)
    audit(db, actor, "equipment.offered", "equipment", row.id, {"publication_status": row.publication_status})
    if _listed(row):
        announce_listing(db, row)
    return row


def fold_match(value: str) -> str:
    return " ".join((value or "").lower().split())


UNRECORDED_PART_FIELDS = (
    "component make",
    "component model",
    "OEM part number",
    "specs",
    "quantity",
)


def unrecorded_part_fields() -> list[str]:
    """Part fields the portal does not store yet. Cards show them as missing."""
    return list(UNRECORDED_PART_FIELDS)


def _listed_offer_rows(db: Session, except_institution_id: int) -> list[Equipment]:
    return list(
        db.scalars(
            select(Equipment).where(
                Equipment.publication_status == "approved",
                Equipment.review_status == "allowed",
                Equipment.offered.is_(True),
                Equipment.institution_id != except_institution_id,
            )
        ).all()
    )


def _match_cards(
    db: Session,
    rows: list[Equipment],
    part_by_equipment: dict[int, EquipmentPart],
    *,
    source: str,
    match_label: str,
    needs_technical_check: bool,
) -> list[dict]:
    if not rows:
        return []
    ids = [row.id for row in rows]
    institutes = {
        item.id: item
        for item in db.scalars(select(Institute).where(Institute.id.in_({row.institution_id for row in rows}))).all()
    }
    categories = {
        item.id: item
        for item in db.scalars(select(Category).where(Category.id.in_({row.category_id for row in rows}))).all()
    }
    images = {}
    for image in db.scalars(
        select(EquipmentFile).where(EquipmentFile.equipment_id.in_(ids), EquipmentFile.kind == "image").order_by(EquipmentFile.id)
    ).all():
        images[image.equipment_id] = image
    found = []
    missing = unrecorded_part_fields()
    for row in rows:
        part = part_by_equipment.get(row.id)
        if part is None:
            continue
        institute = institutes.get(row.institution_id)
        category = categories.get(row.category_id)
        image = images.get(row.id)
        found.append(
            {
                "equipment_id": row.id,
                "equipment_part_id": part.id,
                "equipment_name": row.equipment_name,
                "original_brand": row.original_brand,
                "original_model": row.original_model,
                "institution_name": institute.name if institute else "",
                "city": institute.city if institute else "",
                "category_name": category.name if category else "",
                "part_name": part.part_name,
                "offer_kind": part.offer_kind or "sell",
                "price_inr": _price_out(part.price_inr),
                "image_id": image.id if image else None,
                "source": source,
                "match_label": match_label,
                "needs_technical_check": needs_technical_check,
                "missing_fields": missing,
            }
        )
    found.sort(key=lambda item: (item["institution_name"], item["equipment_name"]))
    return found


def exact_matches(db: Session, *, catalog_model_id: int | None, catalog_part_id: int | None, except_institution_id: int) -> list[dict]:
    """Same catalog instrument and the same catalog part. Brand and model stay on the card."""
    if not catalog_model_id or not catalog_part_id:
        return []
    rows = [row for row in _listed_offer_rows(db, except_institution_id) if row.catalog_model_id == catalog_model_id]
    if not rows:
        return []
    ids = [row.id for row in rows]
    parts = db.scalars(
        select(EquipmentPart).where(
            EquipmentPart.equipment_id.in_(ids),
            EquipmentPart.catalog_part_id == catalog_part_id,
            EquipmentPart.offered.is_(True),
        )
    ).all()
    part_by_equipment = {part.equipment_id: part for part in parts}
    return _match_cards(
        db,
        rows,
        part_by_equipment,
        source="exact",
        match_label="Exact match",
        needs_technical_check=False,
    )


def possible_matches(
    db: Session,
    *,
    catalog_model_id: int | None,
    part_name: str,
    except_institution_id: int,
    skip_equipment_ids: set[int] | None = None,
) -> list[dict]:
    """Same spare name on a different catalog instrument. Not an exact match."""
    key = fold_match(part_name)
    if not key:
        return []
    skip = skip_equipment_ids or set()
    rows = []
    for row in _listed_offer_rows(db, except_institution_id):
        if row.id in skip:
            continue
        if catalog_model_id and row.catalog_model_id == catalog_model_id:
            continue
        rows.append(row)
    if not rows:
        return []
    ids = [row.id for row in rows]
    parts = db.scalars(
        select(EquipmentPart).where(
            EquipmentPart.equipment_id.in_(ids),
            EquipmentPart.offered.is_(True),
        )
    ).all()
    part_by_equipment: dict[int, EquipmentPart] = {}
    for part in parts:
        if fold_match(part.part_name) != key:
            continue
        part_by_equipment.setdefault(part.equipment_id, part)
    matched_rows = [row for row in rows if row.id in part_by_equipment]
    return _match_cards(
        db,
        matched_rows,
        part_by_equipment,
        source="possible",
        match_label="Possible match",
        needs_technical_check=True,
    )


def matches_for_need(
    db: Session,
    *,
    catalog_model_id: int | None,
    catalog_part_id: int | None,
    part_name: str,
    except_institution_id: int,
) -> tuple[list[dict], list[dict]]:
    exact = exact_matches(
        db,
        catalog_model_id=catalog_model_id,
        catalog_part_id=catalog_part_id,
        except_institution_id=except_institution_id,
    )
    possible = possible_matches(
        db,
        catalog_model_id=catalog_model_id,
        part_name=part_name,
        except_institution_id=except_institution_id,
        skip_equipment_ids={item["equipment_id"] for item in exact},
    )
    return exact, possible


def listing_report(db: Session, equipment: Equipment) -> dict:
    """Open asks from other institutes for the parts on this listing."""
    part_names = []
    offered_ids: set[int] = set()
    if equipment.offered and equipment.catalog_model_id:
        parts = db.scalars(
            select(EquipmentPart).where(
                EquipmentPart.equipment_id == equipment.id,
                EquipmentPart.offered.is_(True),
                EquipmentPart.catalog_part_id.is_not(None),
            )
        ).all()
        offered_ids = {part.catalog_part_id for part in parts}
        part_names = [part.part_name for part in parts]
    listed = _listed(equipment)
    asks = []
    if listed and offered_ids:
        needs = db.scalars(
            select(PartNeed).where(
                PartNeed.status == "open",
                PartNeed.institution_id != equipment.institution_id,
                PartNeed.catalog_part_id.in_(offered_ids),
            )
        ).all()
        for need in needs:
            held = db.get(Equipment, need.equipment_id)
            if held is None or held.catalog_model_id != equipment.catalog_model_id:
                continue
            view = _public_need(db, need)
            view["id"] = need.id
            asks.append(view)
    asks.sort(key=lambda item: (item["institution_name"], item["part_name"]))
    return {
        "equipment_id": equipment.id,
        "equipment_name": equipment.equipment_name,
        "original_brand": equipment.original_brand,
        "original_model": equipment.original_model,
        "listed": listed,
        "available": bool(asks),
        "part_names": part_names,
        "asks": asks,
        "publication_status": equipment.publication_status,
        "review_status": equipment.review_status,
        "review_note": equipment.review_note,
    }


def _notify_listing_result(db: Session, actor: dict, equipment: Equipment, report: dict) -> None:
    count = len(report["asks"])
    if count:
        title = "Someone is asking for a part you listed"
        body = f"{count} open ask{'s' if count != 1 else ''} for {equipment.equipment_name}."
    else:
        title = "No one is asking yet"
        body = f"{equipment.equipment_name} is listed. No open ask matches it right now."
    _notify(
        db,
        [actor["user_id"]],
        kind="listing_result",
        title=title,
        body=body,
        href=f"/sell/result/{equipment.id}",
    )


def announce_listing(db: Session, equipment: Equipment) -> int:
    """Tell people whose open need names the same catalog instrument and part. Drafts do not match."""
    if not _listed(equipment) or not equipment.catalog_model_id:
        return 0
    db.flush()
    offered_parts = db.scalars(
        select(EquipmentPart).where(
            EquipmentPart.equipment_id == equipment.id,
            EquipmentPart.offered.is_(True),
            EquipmentPart.catalog_part_id.is_not(None),
        )
    ).all()
    if not offered_parts:
        return 0
    offered_ids = {part.catalog_part_id for part in offered_parts}
    needs = db.scalars(
        select(PartNeed).where(
            PartNeed.status == "open",
            PartNeed.institution_id != equipment.institution_id,
        )
    ).all()
    matched = 0
    created = 0
    for need in needs:
        held = db.get(Equipment, need.equipment_id)
        if held is None or held.catalog_model_id != equipment.catalog_model_id:
            continue
        if need.catalog_part_id not in offered_ids:
            continue
        matched += 1
        _notify(
            db,
            [need.requested_by],
            kind="match_exact",
            title="A listed part matches",
            body=f"{need.part_name} on {equipment.equipment_name}. A match does not certify fit or safety.",
            href=f"/directory/{equipment.id}",
        )
        if not need.notify:
            continue
        already = db.scalar(
            select(MatchNotice.id).where(
                MatchNotice.need_id == need.id,
                MatchNotice.equipment_id == equipment.id,
            )
        )
        if already:
            continue
        db.add(
            MatchNotice(
                user_id=need.requested_by,
                need_id=need.id,
                equipment_id=equipment.id,
                part_name=need.part_name,
            )
        )
        created += 1
    if created:
        db.flush()
        audit(db, None, "match.queued", "equipment", equipment.id, {"count": created})
        deliver_unsent(db)
    if matched == 0:
        _suggest_matches(db, equipment, offered_parts)
    return created


def _suggest_matches(db: Session, equipment: Equipment, offered_parts: list[EquipmentPart]) -> None:
    """One model call when nothing matched exactly. A suggestion never creates a request."""
    from app.llm import complete_json, configured

    if not configured() or not equipment.catalog_model_id:
        return
    needs = db.scalars(
        select(PartNeed).where(PartNeed.status == "open", PartNeed.institution_id != equipment.institution_id)
    ).all()
    candidates = []
    reused_pairs = 0
    for need in needs:
        held = db.get(Equipment, need.equipment_id)
        if held is None or held.category_id != equipment.category_id:
            continue
        seen = db.scalar(
            select(MatchSuggestion.id).where(
                MatchSuggestion.need_id == need.id,
                MatchSuggestion.equipment_id == equipment.id,
            )
        )
        if seen:
            reused_pairs += 1
            continue
        candidates.append((need, held))
    candidates = candidates[:30]
    if not candidates:
        if reused_pairs:
            record_llm_call(
                db,
                purpose="match_suggestion",
                key=input_key("suggestion", equipment.id),
                reused=True,
            )
        return
    lines = [f"{need.id} | {held.equipment_name} | {need.part_name}" for need, held in candidates]
    offered = ", ".join(part.part_name for part in offered_parts)
    try:
        from app.prompts import SUGGEST_SYSTEM

        data = complete_json(
            SUGGEST_SYSTEM,
            "Listing instrument: "
            + equipment.equipment_name
            + "\nOffered parts: "
            + offered
            + "\nOpen needs, one per line, as id | instrument | part:\n"
            + "\n".join(lines)
            + '\nReturn {"need_ids": []} containing only ids that are the same kind of instrument and the same spare part. Spelling differences count. Different instruments do not.',
        )
        record_llm_call(
            db,
            purpose="match_suggestion",
            key=input_key("suggestion", equipment.id, *[need.id for need, _held in candidates]),
            reused=False,
        )
    except Exception:
        logger.exception("suggestion skipped")
        record_llm_call(
            db,
            purpose="match_suggestion",
            key=input_key("suggestion", equipment.id, *[need.id for need, _held in candidates]),
            reused=False,
        )
        return
    allowed = {need.id for need, _held in candidates}
    raw_ids = data.get("need_ids") if isinstance(data, dict) else []
    accepted = set()
    if isinstance(raw_ids, list):
        for item in raw_ids:
            try:
                number = int(item)
            except (TypeError, ValueError):
                continue
            if number in allowed:
                accepted.add(number)
    for need, _held in candidates:
        db.add(
            MatchSuggestion(
                need_id=need.id,
                equipment_id=equipment.id,
                accepted=need.id in accepted,
            )
        )
        if need.id in accepted:
            _notify(
                db,
                [need.requested_by],
                kind="match_suggested",
                title="A possible match",
                body=f"{need.part_name} on {equipment.equipment_name}. This is a suggestion. It does not certify fit or safety.",
                href=f"/directory/{equipment.id}",
            )


def _catalog_view(db: Session, row: CatalogModel) -> dict:
    parts = db.scalars(
        select(CatalogPart).where(CatalogPart.catalog_model_id == row.id).order_by(CatalogPart.part_name)
    ).all()
    return {
        "id": row.id,
        "name": row.name,
        "category_id": row.category_id,
        "parts": [{"id": part.id, "part_name": part.part_name} for part in parts],
    }


def _denied_keys(db: Session, category_id: int) -> set[str]:
    rows = db.scalars(
        select(CatalogDecision.name_key).where(
            CatalogDecision.category_id == category_id,
            CatalogDecision.allowed.is_(False),
        )
    ).all()
    return set(rows)


def lookup_catalog(db: Session, category_id: int, name: str) -> dict:
    typed = (name or "").strip()
    if category_id < 1 or len(typed) < 2:
        raise RuleError("invalid", "Choose a category and name the instrument.")
    if db.get(Category, category_id) is None:
        raise RuleError("invalid", "Choose a category.")
    exact = db.scalar(
        select(CatalogModel).where(
            CatalogModel.category_id == category_id,
            CatalogModel.name_key == fold_match(typed),
        )
    )
    if exact is not None and fold_match(exact.name) != fold_match(typed):
        exact = None
    denied = _decision(db, category_id, typed)
    if denied is not None and not denied.allowed:
        exact = None
    matches = search_catalog(db, category_id, typed)
    if exact is not None:
        matches = [row for row in matches if row["id"] != exact.id]
    return {
        "typed": typed,
        "exact": _catalog_view(db, exact) if exact is not None else None,
        "matches": matches,
    }


def list_catalog_names(db: Session, category_id: int) -> list[dict]:
    if category_id < 1 or db.get(Category, category_id) is None:
        raise RuleError("invalid", "Choose a category.")
    denied = _denied_keys(db, category_id)
    rows = db.scalars(
        select(CatalogModel).where(CatalogModel.category_id == category_id).order_by(CatalogModel.name)
    ).all()
    return [{"id": row.id, "name": row.name} for row in rows if row.name_key not in denied]


def search_catalog(db: Session, category_id: int, query: str) -> list[dict]:
    needle = fold_match(query)
    denied = _denied_keys(db, category_id)
    stmt = select(CatalogModel).where(CatalogModel.category_id == category_id)
    if needle:
        stmt = stmt.where(
            or_(CatalogModel.name_key.contains(needle), func.lower(CatalogModel.name).contains(needle))
        )
    rows = db.scalars(stmt.order_by(CatalogModel.name).limit(12)).all()
    return [_catalog_view(db, row) for row in rows if row.name_key not in denied]


def _part_names(raw) -> list[str]:
    if not isinstance(raw, list):
        return []
    names = []
    seen = set()
    for item in raw[:12]:
        if isinstance(item, dict):
            part_name = str(item.get("part_name") or item.get("name") or "").strip()[:120]
        else:
            part_name = str(item).strip()[:120]
        key = fold_match(part_name)
        if not key or key in seen:
            continue
        seen.add(key)
        names.append(part_name)
    return names


def _store_catalog_parts(db: Session, model: CatalogModel, parts: list[str]) -> None:
    have = set(db.scalars(select(CatalogPart.part_key).where(CatalogPart.catalog_model_id == model.id)).all())
    for part_name in parts:
        key = fold_match(part_name)[:120]
        if not key or key in have:
            continue
        db.add(CatalogPart(catalog_model_id=model.id, part_name=part_name, part_key=key))
        have.add(key)
    db.flush()


def _allow_flag(value) -> bool:
    if value is True:
        return True
    if isinstance(value, str):
        return value.strip().lower() in {"true", "yes", "allow", "1"}
    return False


def prepare_catalog(db: Session, category_id: int, name: str, brand: str = "", model: str = "") -> dict:
    from app.llm import complete_json, configured

    category = db.get(Category, category_id)
    typed = (name or "").strip()
    if category is None or len(typed) < 2:
        raise RuleError("invalid", "Choose a category and name the instrument.")
    decided = _decision(db, category_id, typed)
    prepare_key = input_key("prepare", category_id, fold_match(typed))
    if decided is not None and not decided.allowed:
        record_llm_call(db, purpose="catalog_prepare", key=prepare_key, reused=True)
        return {
            "allowed": False,
            "known": False,
            "reason": decided.reason or "This equipment is not listed on this portal.",
            "instrument": None,
            "configured": configured(),
            "called": False,
        }
    exact = db.scalar(
        select(CatalogModel).where(
            CatalogModel.category_id == category_id,
            CatalogModel.name_key == fold_match(typed),
        )
    )
    if exact is None:
        exact = next(
            (
                row
                for row in db.scalars(select(CatalogModel).where(CatalogModel.category_id == category_id)).all()
                if fold_match(row.name) == fold_match(typed)
            ),
            None,
        )
    if exact is not None and fold_match(exact.name) != fold_match(typed):
        exact = None
    if exact is not None:
        if decided is None:
            _store_decision(db, category_id, exact.name, True, "Already in the catalog.")
        view = _catalog_view(db, exact)
        record_llm_call(db, purpose="catalog_prepare", key=prepare_key, reused=True)
        return {
            "allowed": True,
            "known": True,
            "reason": "",
            "instrument": view,
            "configured": configured(),
            "called": False,
        }
    if not configured():
        return {
            "allowed": True,
            "known": False,
            "reason": "",
            "instrument": {"id": None, "name": typed, "category_id": category_id, "parts": []},
            "configured": False,
            "called": False,
        }
    try:
        from app.prompts import PREPARE_SYSTEM, prepare_user

        data = complete_json(PREPARE_SYSTEM, prepare_user(category.name, typed, brand.strip(), model.strip()))
        record_llm_call(db, purpose="catalog_prepare", key=prepare_key, reused=False)
    except Exception as exc:
        logger.exception("instrument prepare failed")
        record_llm_call(db, purpose="catalog_prepare", key=prepare_key, reused=False)
        raise RuleError("invalid", "This instrument could not be checked. Try Next again.") from exc
    reason = str(data.get("reason") or "").strip()[:400]
    if not _allow_flag(data.get("allow")):
        note = reason or "This equipment is not listed on this portal."
        _store_decision(db, category_id, typed, False, note)
        return {
            "allowed": False,
            "known": False,
            "reason": note,
            "instrument": None,
            "configured": True,
            "called": True,
        }
    catalog = CatalogModel(category_id=category_id, name=typed[:160], name_key=fold_match(typed)[:160])
    db.add(catalog)
    db.flush()
    _store_catalog_parts(db, catalog, _part_names(data.get("parts")))
    _store_decision(db, category_id, typed, True, reason or "Allowed for the directory.")
    return {
        "allowed": True,
        "known": False,
        "reason": reason,
        "instrument": _catalog_view(db, catalog),
        "configured": True,
        "called": True,
    }


def suggest_catalog(db: Session, category_id: int, name: str) -> dict:
    from app.llm import complete_json, configured

    category = db.get(Category, category_id)
    typed = (name or "").strip()
    if category is None or len(typed) < 2:
        raise RuleError("invalid", "Choose a category and name the instrument.")
    existing = db.scalar(
        select(CatalogModel).where(
            CatalogModel.category_id == category_id,
            CatalogModel.name_key == fold_match(typed),
        )
    )
    suggest_key = input_key("suggest", category_id, fold_match(typed))
    decided = _decision(db, category_id, typed)
    if decided is not None and not decided.allowed:
        record_llm_call(db, purpose="catalog_suggest", key=suggest_key, reused=True)
        return {
            "id": None,
            "name": typed,
            "category_id": category_id,
            "parts": [],
            "configured": configured(),
            "called": False,
            "allowed": False,
            "reason": decided.reason or "This equipment is not listed on this portal.",
        }
    if existing is not None:
        view = _catalog_view(db, existing)
        view["configured"] = configured()
        view["called"] = False
        record_llm_call(db, purpose="catalog_suggest", key=suggest_key, reused=True)
        return view
    if not configured():
        return {"id": None, "name": typed, "category_id": category_id, "parts": [], "configured": False, "called": False}
    try:
        from app.prompts import CATALOG_SYSTEM, catalog_user

        data = complete_json(CATALOG_SYSTEM, catalog_user(category.name, typed))
        record_llm_call(db, purpose="catalog_suggest", key=suggest_key, reused=False)
    except Exception as exc:
        logger.exception("catalog suggestion failed")
        record_llm_call(db, purpose="catalog_suggest", key=suggest_key, reused=False)
        raise RuleError("invalid", "The part list could not be prepared. You can add the parts yourself.") from exc
    canonical = str(data.get("name") or typed).strip()[:160] or typed
    model = CatalogModel(category_id=category_id, name=canonical, name_key=fold_match(typed)[:160])
    db.add(model)
    db.flush()
    raw_parts = data.get("parts") if isinstance(data.get("parts"), list) else []
    seen = set()
    for item in raw_parts[:12]:
        part_name = str(item).strip()[:120]
        key = fold_match(part_name)
        if not key or key in seen:
            continue
        seen.add(key)
        db.add(CatalogPart(catalog_model_id=model.id, part_name=part_name, part_key=key[:120]))
    db.flush()
    view = _catalog_view(db, model)
    view["configured"] = True
    view["called"] = True
    return view


def create_need(db: Session, actor: dict, payload: dict) -> dict:
    require_role(actor)
    from app.declarations import BUY_VERSION, record, require_buy

    require_buy(bool(payload.get("declaration")))
    extra_parts = payload.get("parts") if isinstance(payload.get("parts"), list) else []
    part_name = (payload.get("part_name") or "").strip()
    note = (payload.get("note") or "").strip()
    if extra_parts and not part_name:
        first = extra_parts[0] if extra_parts else {}
        part_name = str(first.get("part_name") or "").strip()
        if not payload.get("catalog_part_id"):
            payload = {**payload, "catalog_part_id": first.get("catalog_part_id")}
    if not part_name or not note:
        raise RuleError("invalid", "Name the part and say what the instrument needs it for.")
    data = _validate_equipment({**payload, "parts": []})
    if db.get(Category, data["category_id"]) is None:
        raise RuleError("invalid", "Choose a category.")
    if _serial_taken(db, actor["institution_id"], data["serial_number"]):
        raise RuleError("serial", "That serial is already registered for your institution.")
    data.pop("parts")
    prepared = prepare_catalog(
        db,
        data["category_id"],
        data["equipment_name"],
        data.get("original_brand") or "",
        data.get("original_model") or "",
    )
    if not prepared.get("allowed"):
        db.commit()
        raise RuleError("invalid", prepared.get("reason") or "This equipment is not listed on this portal.")
    _require_wanted(db, data["category_id"], data["equipment_name"])
    model = _bind_model(db, data["category_id"], data["equipment_name"], _optional_id(payload.get("catalog_model_id")))
    catalog_part = _bind_part(db, model, part_name, _optional_id(payload.get("catalog_part_id")))
    data["catalog_model_id"] = model.id
    data["equipment_name"] = model.name
    row = Equipment(
        institution_id=actor["institution_id"],
        custodian_user_id=actor["user_id"],
        publication_status="draft",
        offered=False,
        record_kind="need",
        **data,
    )
    db.add(row)
    db.flush()
    db.add(
        EquipmentPart(
            equipment_id=row.id,
            part_name=catalog_part.part_name,
            catalog_part_id=catalog_part.id,
            condition_code="faulty",
            offered=False,
        )
    )
    need = PartNeed(
        institution_id=actor["institution_id"],
        requested_by=actor["user_id"],
        equipment_id=row.id,
        part_name=catalog_part.part_name,
        catalog_part_id=catalog_part.id,
        note=note[:1000],
        notify=bool(payload.get("notify")),
        status="open",
    )
    db.add(need)
    db.flush()
    record(db, actor["user_id"], "buy", BUY_VERSION, equipment_id=row.id, need_id=need.id)
    audit(db, actor, "need.create", "part_need", need.id, {"equipment_id": row.id, "notify": need.notify})
    matches, possible = matches_for_need(
        db,
        catalog_model_id=row.catalog_model_id,
        catalog_part_id=need.catalog_part_id,
        part_name=need.part_name,
        except_institution_id=actor["institution_id"],
    )
    count = len(matches)
    if count:
        title = "Available"
        body = f"{count} institute{'s' if count != 1 else ''} listed {need.part_name} for {row.equipment_name}."
    elif possible:
        title = "Possible match"
        body = (
            f"{need.part_name} is listed on a different instrument. "
            "This needs a technical check. It is not an exact match."
        )
    else:
        title = "Not available"
        body = f"No other institute has listed {need.part_name} for {row.equipment_name} yet."
    _notify(db, [actor["user_id"]], kind="need_result", title=title, body=body, href=f"/match/{need.id}")
    created = {
        "id": need.id,
        "equipment_id": row.id,
        "part_name": need.part_name,
        "notify": need.notify,
        "available": count > 0,
        "matches": matches,
        "possible_matches": possible,
        "mail_configured": mail_configured(),
        "needs": [{"id": need.id, "part_name": need.part_name}],
    }
    for item in extra_parts[1:]:
        name = str(item.get("part_name") or "").strip()
        if not name:
            continue
        catalog_part = _bind_part(db, model, name, _optional_id(item.get("catalog_part_id")))
        db.add(
            EquipmentPart(
                equipment_id=row.id,
                part_name=catalog_part.part_name,
                catalog_part_id=catalog_part.id,
                condition_code="faulty",
                offered=False,
            )
        )
        extra = PartNeed(
            institution_id=actor["institution_id"],
            requested_by=actor["user_id"],
            equipment_id=row.id,
            part_name=catalog_part.part_name,
            catalog_part_id=catalog_part.id,
            note=note[:1000],
            notify=bool(payload.get("notify")),
            status="open",
        )
        db.add(extra)
        db.flush()
        audit(db, actor, "need.create", "part_need", extra.id, {"equipment_id": row.id, "notify": extra.notify})
        created["needs"].append({"id": extra.id, "part_name": extra.part_name})
    return created


def _need_visible(actor: dict, need: PartNeed) -> bool:
    if need.institution_id != actor["institution_id"]:
        return False
    return is_manager(actor["roles"]) or need.requested_by == actor["user_id"]


def _public_need(db: Session, need: PartNeed) -> dict:
    equipment = db.get(Equipment, need.equipment_id)
    institute = db.get(Institute, need.institution_id)
    category = db.get(Category, equipment.category_id) if equipment else None
    return {
        "id": need.id,
        "institution_name": institute.name if institute else "",
        "equipment_name": equipment.equipment_name if equipment else "",
        "original_brand": equipment.original_brand if equipment else "",
        "original_model": equipment.original_model if equipment else "",
        "instrument_revision": equipment.instrument_revision if equipment else "",
        "category_name": category.name if category else "",
        "part_name": need.part_name,
    }


def list_open_needs(db: Session, actor: dict) -> list[dict]:
    require_role(actor)
    rows = db.scalars(
        select(PartNeed)
        .where(PartNeed.status == "open", PartNeed.institution_id != actor["institution_id"])
        .order_by(PartNeed.id.desc())
    ).all()
    return [_public_need(db, row) for row in rows]


def list_my_needs(db: Session, actor: dict) -> list[dict]:
    require_role(actor)
    rows = db.scalars(
        select(PartNeed).where(PartNeed.institution_id == actor["institution_id"]).order_by(PartNeed.id.desc())
    ).all()
    views = []
    for need in rows:
        if not _need_visible(actor, need):
            continue
        equipment = db.get(Equipment, need.equipment_id)
        view = {
            "id": need.id,
            "part_name": need.part_name,
            "note": need.note,
            "notify": need.notify,
            "status": need.status,
            "equipment_id": need.equipment_id,
            "equipment_name": equipment.equipment_name if equipment else "",
            "original_brand": equipment.original_brand if equipment else "",
            "original_model": equipment.original_model if equipment else "",
            "matches": [],
            "possible_matches": [],
        }
        if need.status == "open" and equipment is not None:
            view["matches"], view["possible_matches"] = matches_for_need(
                db,
                catalog_model_id=equipment.catalog_model_id,
                catalog_part_id=need.catalog_part_id,
                part_name=need.part_name,
                except_institution_id=actor["institution_id"],
            )
        views.append(view)
    return views


def _match_rank(status: str) -> int:
    order = {"approved": 0, "chosen": 0, "handed_over": 0, "institute": 1, "requested": 1, "": 2, "refused": 3, "home_refused": 3, "closed": 4, "expired": 4}
    return order.get(status, 5)


def _match_label(status: str) -> str:
    return {
        "": "Request",
        "institute": "Waiting",
        "requested": "Waiting",
        "approved": "Accepted",
        "chosen": "Chosen",
        "handed_over": "Handed over",
        "expired": "Expired",
        "refused": "Refused",
        "home_refused": "Refused",
        "closed": "Closed",
        "expired": "Expired",
    }.get(status, "Request")


def _request_states(db: Session, institution_id: int) -> dict:
    rows = db.scalars(
        select(Inquiry).where(
            Inquiry.requesting_institution_id == institution_id,
            Inquiry.removed_at.is_(None),
        ).order_by(Inquiry.id)
    ).all()
    found = {}
    for row in rows:
        view = {
            "id": row.id,
            "status": row.status,
            "code": request_code(row.id),
            "note": row.decision_note,
            "contact": [],
        }
        if row.status in ("approved", "chosen", "handed_over"):
            target = db.get(Equipment, row.equipment_id)
            if target is not None:
                nodals = _nodal_contacts(db, target.institution_id)
                view["contact"] = nodals
        if row.need_id:
            found[(row.need_id, row.equipment_id)] = view
        found[(0, row.equipment_id, row.spare_part_name.lower())] = view
    return found


def _need_requests(db: Session, actor: dict, need: PartNeed) -> list[dict]:
    rows = db.scalars(
        select(Inquiry).where(
            Inquiry.need_id == need.id,
            Inquiry.requesting_institution_id == actor["institution_id"],
            Inquiry.removed_at.is_(None),
        )
    ).all()
    views = []
    for row in rows:
        view = _inquiry_view(db, actor, row)
        views.append(
            {
                "id": view["id"],
                "code": view["code"],
                "status": view["status"],
                "label": view["label"],
                "spare_part_name": view["spare_part_name"],
                "decision_note": view["decision_note"],
                "equipment_name": view["equipment_name"],
                "original_brand": view["original_brand"],
                "original_model": view["original_model"],
                "owner_name": view["owner_name"],
                "contact": view["contact"],
                "handover": view["handover"],
            }
        )
    views.sort(key=lambda item: (_match_rank(item.get("status") or ""), item["id"]))
    return views


def _open_request_pairs(db: Session, institution_id: int) -> set[tuple[int, str]]:
    rows = db.scalars(
        select(Inquiry).where(
            Inquiry.requesting_institution_id == institution_id,
            Inquiry.status.in_(("institute", "requested")),
        )
    ).all()
    return {(row.equipment_id, row.spare_part_name.lower()) for row in rows}


def auto_matches(db: Session, actor: dict, need_id: int = 0) -> list[dict]:
    """Open needs at this institute, each with the same spare listed elsewhere.

    The match is the catalog instrument plus the catalog spare. It is read
    again on every visit, so a listing approved later shows up without a new ask.
    """
    require_role(actor)
    sweep_request_clocks(db)
    stmt = select(PartNeed).where(PartNeed.institution_id == actor["institution_id"])
    if need_id:
        stmt = stmt.where(PartNeed.id == need_id, PartNeed.status.in_(("open", "fulfilled")))
    else:
        stmt = stmt.where(PartNeed.status == "open")
    rows = db.scalars(stmt.order_by(PartNeed.id.desc())).all()
    waiting = _open_request_pairs(db, actor["institution_id"])
    states = _request_states(db, actor["institution_id"])
    board = []
    for need in rows:
        if need_id and need.id != need_id:
            continue
        if not _need_visible(actor, need):
            continue
        equipment = db.get(Equipment, need.equipment_id)
        if equipment is None:
            continue
        category = db.get(Category, equipment.category_id)
        held_image = _latest_file(db, equipment.id, "image")
        matches, possible = matches_for_need(
            db,
            catalog_model_id=equipment.catalog_model_id,
            catalog_part_id=need.catalog_part_id,
            part_name=need.part_name,
            except_institution_id=actor["institution_id"],
        )
        for match in [*matches, *possible]:
            match["requested"] = (match["equipment_id"], need.part_name.lower()) in waiting
            state = states.get((need.id, match["equipment_id"])) or states.get((0, match["equipment_id"], need.part_name.lower()))
            match["request_status"] = state["status"] if state else ""
            match["request_id"] = state["id"] if state else None
            match["request_code"] = state["code"] if state else ""
            match["decision_note"] = state["note"] if state else ""
            match["contact"] = state["contact"] if state else []
            match["request_label"] = _match_label(match["request_status"])
        matches.sort(key=lambda item: (_match_rank(item.get("request_status") or ""), item["institution_name"]))
        possible.sort(key=lambda item: (_match_rank(item.get("request_status") or ""), item["institution_name"]))
        requests = _need_requests(db, actor, need)
        counts = _request_counts([row["status"] for row in requests])
        institutes = {item["institution_name"] for item in [*matches, *possible] if item.get("institution_name")}
        board.append(
            {
                "id": need.id,
                "part_name": need.part_name,
                "note": need.note,
                "equipment_id": need.equipment_id,
                "equipment_name": equipment.equipment_name,
                "original_brand": equipment.original_brand,
                "original_model": equipment.original_model,
                "category_name": category.name if category else "",
                "image_id": held_image.id if held_image else None,
                "match_count": len(matches),
                "possible_count": len(possible),
                "institute_count": len(institutes),
                "request_sent": counts["requested"],
                "request_accepted": counts["accepted"] + counts["chosen"] + counts["handed_over"],
                "request_counts": counts,
                "requests": requests,
                "matches": matches,
                "possible_matches": possible,
            }
        )
    if need_id and not board:
        raise RuleError("missing", "That spare is not an open request at your institute.")
    return board


def _remove_inquiry_row(db: Session, actor: dict, row: Inquiry) -> None:
    """Take one spare request off the order list, whatever its answer was."""
    if row.removed_at is not None:
        return
    previous = row.status
    row.removed_at = utcnow()
    if previous in ("institute", "requested", "approved"):
        row.status = "home_refused"
        if not (row.decision_note or "").strip():
            row.decision_note = "Removed by the requester."
        row.decided_by = actor["user_id"]
        row.decided_at = utcnow()
    audit(db, actor, "inquiry.removed", "inquiry", row.id, {"previous": previous})
    if previous in ("requested", "approved"):
        target = db.get(Equipment, row.equipment_id)
        if target is not None:
            _notify(
                db,
                [target.custodian_user_id, *_manager_ids(db, target.institution_id)],
                kind="request_decided",
                title="A request was removed",
                body=row.spare_part_name,
                href="/approvals",
                except_user_id=actor["user_id"],
            )


def remove_inquiry(db: Session, actor: dict, inquiry_id: int) -> None:
    require_role(actor)
    row = db.get(Inquiry, inquiry_id)
    if row is None or row.removed_at is not None or row.requesting_institution_id != actor["institution_id"]:
        raise RuleError("missing", "That request is not on your list.")
    if not is_manager(actor["roles"]) and row.requested_by != actor["user_id"]:
        raise RuleError("denied", "You can remove a request you sent.")
    _remove_inquiry_row(db, actor, row)


def get_inquiry(db: Session, actor: dict, inquiry_id: int) -> dict:
    require_role(actor)
    sweep_request_clocks(db)
    row = db.get(Inquiry, inquiry_id)
    if row is None or row.removed_at is not None:
        raise RuleError("missing", "That request is not on your list.")
    view = _inquiry_view(db, actor, row)
    hidden_from_holder = row.status in ("institute", "home_refused") or (
        row.status == "expired" and row.close_reason == "unreplied_home"
    )
    allowed = view["side"] == "outgoing" and row.requesting_institution_id == actor["institution_id"]
    if view["side"] == "incoming":
        allowed = is_manager(actor["roles"]) and not hidden_from_holder
    if not allowed or (not is_manager(actor["roles"]) and row.requested_by != actor["user_id"] and view["side"] == "outgoing"):
        raise RuleError("missing", "That request is not on your list.")
    return view


def withdraw_need(db: Session, actor: dict, need_id: int) -> None:
    require_role(actor)
    need = db.get(PartNeed, need_id)
    if need is None or not _need_visible(actor, need) or need.status != "open":
        raise RuleError("missing", "That part is not open.")
    tied = db.scalars(
        select(Inquiry).where(
            Inquiry.requesting_institution_id == need.institution_id,
            Inquiry.requester_equipment_id == need.equipment_id,
            func.lower(Inquiry.spare_part_name) == need.part_name.lower(),
            Inquiry.removed_at.is_(None),
        )
    ).all()
    for row in tied:
        _remove_inquiry_row(db, actor, row)
    need.status = "withdrawn"
    audit(db, actor, "need.withdrawn", "part_need", need.id, {})


def list_notifications(db: Session, actor: dict) -> dict:
    require_role(actor)
    sweep_request_clocks(db)
    rows = db.scalars(
        select(Notification).where(Notification.user_id == actor["user_id"]).order_by(Notification.id.desc()).limit(100)
    ).all()
    unread = db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == actor["user_id"],
            Notification.read_at.is_(None),
        )
    )
    return {
        "unread": int(unread or 0),
        "items": [
            {
                "id": row.id,
                "kind": row.kind,
                "title": row.title,
                "body": row.body,
                "href": row.href,
                "read": row.read_at is not None,
                "created_at": row.created_at.isoformat() if row.created_at else "",
            }
            for row in rows
        ],
    }


def mark_notification(db: Session, actor: dict, notice_id: int) -> str:
    require_role(actor)
    row = db.get(Notification, notice_id)
    if row is None or row.user_id != actor["user_id"]:
        raise RuleError("missing", "That notice is not yours.")
    if row.read_at is None:
        row.read_at = utcnow()
    return row.href


def list_notices(db: Session, actor: dict) -> list[dict]:
    require_role(actor)
    rows = db.scalars(
        select(MatchNotice).where(MatchNotice.user_id == actor["user_id"]).order_by(MatchNotice.id.desc())
    ).all()
    views = []
    for notice in rows:
        equipment = db.get(Equipment, notice.equipment_id)
        if equipment is None:
            continue
        institute = db.get(Institute, equipment.institution_id)
        views.append(
            {
                "id": notice.id,
                "part_name": notice.part_name,
                "equipment_id": equipment.id,
                "equipment_name": equipment.equipment_name,
                "original_brand": equipment.original_brand,
                "original_model": equipment.original_model,
                "institution_name": institute.name if institute else "",
                "created_at": notice.created_at.isoformat() if notice.created_at else "",
                "sent": notice.sent_at is not None,
            }
        )
    return views


def shared_contact(db: Session, actor: dict) -> dict:
    require_role(actor)
    people_rows = _nodal_contacts(db, actor["institution_id"])
    if people_rows:
        line = "After another institute accepts, they see these people. That is contact permission, not a completed transfer."
    else:
        line = "After a request is accepted, the other institute sees the person who accepted. That is contact permission, not a completed transfer."
    return {"people": people_rows, "line": line, "mail_configured": mail_configured()}


def profile(db: Session, actor: dict) -> dict:
    contact = shared_contact(db, actor)
    return {
        "contact": contact["people"],
        "contact_line": contact["line"],
        "mail_configured": contact["mail_configured"],
        "needs": list_my_needs(db, actor),
        "notices": list_notices(db, actor),
    }


def file_allowed(db: Session, actor: dict, file_row: EquipmentFile) -> bool:
    if not actor or not actor["roles"]:
        return False
    equipment = db.get(Equipment, file_row.equipment_id)
    if equipment is None:
        return False
    same = equipment.institution_id == actor["institution_id"]
    if file_row.kind == "image":
        return same or _listed(equipment)
    if same:
        return True
    approved = db.scalar(
        select(Inquiry.id).where(
            Inquiry.equipment_id == equipment.id,
            Inquiry.requested_by == actor["user_id"],
            Inquiry.status == "approved",
        )
    )
    return approved is not None


def _count(db: Session, statement) -> int:
    return int(db.scalar(statement) or 0)


def _request_counts(statuses: list[str]) -> dict:
    requested = len(statuses)
    waiting = sum(1 for status in statuses if status in ("institute", "requested"))
    accepted = sum(1 for status in statuses if status == "approved")
    chosen = sum(1 for status in statuses if status == "chosen")
    refused = sum(1 for status in statuses if status in ("refused", "home_refused"))
    expired = sum(1 for status in statuses if status == "expired")
    handed_over = sum(1 for status in statuses if status == "handed_over")
    accepted_any = accepted + chosen + handed_over
    decided = accepted_any + refused
    return {
        "requested": requested,
        "waiting": waiting,
        "accepted": accepted,
        "chosen": chosen,
        "refused": refused,
        "expired": expired,
        "handed_over": handed_over,
        "acceptance_rate": round(100 * accepted_any / decided) if decided else None,
    }


def admin_summary(db: Session, actor: dict) -> dict:
    """Counts for the institute admin. Serials, phones, and other institutes' notes stay out."""
    require_role(actor)
    _require_manager(actor)
    sweep_request_clocks(db)
    institute_id = actor["institution_id"]
    listed = (
        Equipment.institution_id == institute_id,
        Equipment.record_kind == "offer",
        Equipment.offered.is_(True),
        Equipment.publication_status == "approved",
        Equipment.review_status == "allowed",
    )
    listed_ids = select(Equipment.id).where(*listed)
    sent = db.scalars(
        select(Inquiry.status).where(
            Inquiry.requesting_institution_id == institute_id,
            Inquiry.removed_at.is_(None),
        )
    ).all()
    received = db.scalars(
        select(Inquiry.status)
        .join(Equipment, Equipment.id == Inquiry.equipment_id)
        .where(Equipment.institution_id == institute_id, Inquiry.removed_at.is_(None))
    ).all()
    value = db.scalar(
        select(func.coalesce(func.sum(EquipmentPart.price_inr), 0)).where(
            EquipmentPart.equipment_id.in_(listed_ids),
            EquipmentPart.offered.is_(True),
        )
    )
    categories = db.execute(
        select(Category.name, func.count(Equipment.id))
        .join(Equipment, Equipment.category_id == Category.id)
        .where(*listed)
        .group_by(Category.name)
        .order_by(func.count(Equipment.id).desc(), Category.name)
    ).all()
    asks = db.execute(
        select(Category.name, func.count(PartNeed.id))
        .join(Equipment, Equipment.id == PartNeed.equipment_id)
        .join(Category, Category.id == Equipment.category_id)
        .where(PartNeed.institution_id == institute_id, PartNeed.status == "open")
        .group_by(Category.name)
    ).all()
    asks_by_category = {name: int(count) for name, count in asks}
    parts = db.execute(
        select(PartNeed.part_name, func.count(PartNeed.id))
        .where(PartNeed.institution_id == institute_id, PartNeed.status == "open")
        .group_by(PartNeed.part_name)
        .order_by(func.count(PartNeed.id).desc(), PartNeed.part_name)
        .limit(8)
    ).all()
    exchange_listed = (
        Equipment.record_kind == "offer",
        Equipment.offered.is_(True),
        Equipment.publication_status == "approved",
        Equipment.review_status == "allowed",
    )
    return {
        "institute_name": actor["institution_name"],
        "institute": {
            "people": _count(db, select(func.count(User.id)).where(User.institute_id == institute_id)),
            "people_active": _count(
                db,
                select(func.count(User.id)).where(User.institute_id == institute_id, User.is_active.is_(True)),
            ),
            "listed_instruments": _count(db, select(func.count(Equipment.id)).where(*listed)),
            "waiting_listings": _count(
                db,
                select(func.count(Equipment.id)).where(
                    Equipment.institution_id == institute_id,
                    Equipment.record_kind == "offer",
                    Equipment.offered.is_(True),
                    Equipment.publication_status == "draft",
                ),
            ),
            "held_instruments": _count(
                db,
                select(func.count(Equipment.id)).where(
                    Equipment.institution_id == institute_id,
                    Equipment.record_kind == "need",
                ),
            ),
            "open_spare_asks": _count(
                db,
                select(func.count(PartNeed.id)).where(
                    PartNeed.institution_id == institute_id,
                    PartNeed.status == "open",
                ),
            ),
            "offered_parts": _count(
                db,
                select(func.count(EquipmentPart.id)).where(
                    EquipmentPart.equipment_id.in_(listed_ids),
                    EquipmentPart.offered.is_(True),
                ),
            ),
            "listed_value_inr": f"{Decimal(value or 0):.2f}",
            "requests_sent": _request_counts(list(sent)),
            "requests_received": _request_counts(list(received)),
        },
        "exchange": {
            "institutes": _count(db, select(func.count(Institute.id))),
            "listed_instruments": _count(db, select(func.count(Equipment.id)).where(*exchange_listed)),
            "open_spare_asks": _count(db, select(func.count(PartNeed.id)).where(PartNeed.status == "open")),
            "requests_requested": _count(
                db,
                select(func.count(Inquiry.id)).where(Inquiry.removed_at.is_(None)),
            ),
            "requests_waiting": _count(
                db,
                select(func.count(Inquiry.id)).where(
                    Inquiry.removed_at.is_(None),
                    Inquiry.status.in_(("institute", "requested")),
                ),
            ),
            "requests_accepted": _count(
                db,
                select(func.count(Inquiry.id)).where(
                    Inquiry.removed_at.is_(None),
                    Inquiry.status == "approved",
                ),
            ),
            "requests_chosen": _count(
                db,
                select(func.count(Inquiry.id)).where(
                    Inquiry.removed_at.is_(None),
                    Inquiry.status == "chosen",
                ),
            ),
            "requests_refused": _count(
                db,
                select(func.count(Inquiry.id)).where(
                    Inquiry.removed_at.is_(None),
                    Inquiry.status.in_(("refused", "home_refused")),
                ),
            ),
            "requests_expired": _count(
                db,
                select(func.count(Inquiry.id)).where(
                    Inquiry.removed_at.is_(None),
                    Inquiry.status == "expired",
                ),
            ),
            "requests_handed_over": _count(
                db,
                select(func.count(Inquiry.id)).where(
                    Inquiry.removed_at.is_(None),
                    Inquiry.status == "handed_over",
                ),
            ),
        },
        "by_category": [
            {
                "name": name,
                "listed": int(count),
                "open_asks": asks_by_category.get(name, 0),
            }
            for name, count in categories
        ],
        "parts_asked": [{"part_name": name, "asks": int(count)} for name, count in parts],
    }


def _require_operator(actor: dict) -> None:
    if not actor.get("can_operate"):
        raise RuleError("denied", "Only the portal operator can do this.")


def operator_listings(db: Session, actor: dict) -> list[dict]:
    require_role(actor)
    _require_operator(actor)
    rows = db.scalars(
        select(Equipment)
        .where(Equipment.record_kind == "offer", Equipment.offered.is_(True))
        .order_by(Equipment.id.desc())
    ).all()
    cards = []
    for row in rows:
        card = equipment_card(db, row, include_serial=False)
        card["review_status"] = row.review_status
        card["review_note"] = row.review_note
        cards.append(card)
    return cards


def operator_review(db: Session, actor: dict, equipment_id: int, action: str, reason: str) -> Equipment:
    require_role(actor)
    _require_operator(actor)
    row = db.get(Equipment, equipment_id)
    if row is None or row.record_kind != "offer":
        raise RuleError("missing", "That listing is not on the portal.")
    from app.review import listing_fingerprint

    fingerprint = listing_fingerprint(**_review_fields(db, row))
    if action == "allow":
        row.review_status = "allowed"
        row.publication_status = "approved"
        row.review_note = reason.strip()[:400]
        row.review_fingerprint = fingerprint
        announce_listing(db, row)
    elif action == "hold":
        row.review_status = "held"
        row.publication_status = "draft"
        row.review_note = reason.strip()[:400] or "Held by the portal operator."
        row.review_fingerprint = fingerprint
    elif action == "remove":
        row.review_status = "refused"
        row.publication_status = "rejected"
        row.review_note = reason.strip()[:400] or "Removed by the portal operator."
        row.review_fingerprint = fingerprint
    elif action == "restore":
        row.review_status = "allowed"
        row.publication_status = "approved"
        row.review_note = reason.strip()[:400]
        row.review_fingerprint = fingerprint
        announce_listing(db, row)
    else:
        raise RuleError("invalid", "Allow, hold, remove, or restore this listing.")
    row.reviewed_by = actor["user_id"]
    row.reviewed_at = utcnow()
    audit(db, actor, f"listing.{action}", "equipment", row.id, {"reason": row.review_note})
    if action in {"hold", "remove"}:
        from app.mail import listing_review_copy, public_link, queue_mail

        user = db.get(User, row.custodian_user_id)
        if user and user.email:
            subject, text, html = listing_review_copy(
                verdict="refused" if action == "remove" else "held",
                instrument=row.equipment_name,
                parts="the listed parts",
                reason=row.review_note,
                link=public_link("/profile"),
            )
            queue_mail(db, user_id=user.id, to_address=user.email, subject=subject, text=text, html=html)
    return row
