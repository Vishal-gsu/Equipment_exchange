"""Equipment-exchange rules carried from the spare portal.

A match is a candidate. It does not certify fit or safety.
Serial numbers and PDFs stay inside the owning institute until that
institute accepts the spare request.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.mail import deliver_unsent, mail_configured
from app.models import (
    AuditLog,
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
        "entity": user.entity,
        "roles": unique,
        "can_review": is_manager(unique),
        "can_people": is_manager(unique) if hierarchy_on() else "IN" in unique,
        "hierarchy": hierarchy_on(),
    }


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
        cleaned.append(
            {
                "part_name": name[:120],
                "condition_code": condition,
                "offered": offered,
                "price_inr": _money(part.get("price_inr"), offered),
                "catalog_part_id": _optional_id(part.get("catalog_part_id")),
            }
        )
    return cleaned


def _bind_model(db: Session, category_id: int, name: str, catalog_model_id: int | None) -> CatalogModel:
    if catalog_model_id:
        row = db.get(CatalogModel, catalog_model_id)
        if row is None or row.category_id != category_id:
            raise RuleError("invalid", "Choose an instrument from this category.")
        return row
    key = fold_match(name)
    row = db.scalar(
        select(CatalogModel).where(CatalogModel.category_id == category_id, CatalogModel.name_key == key)
    )
    if row is not None:
        return row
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
    operational = payload.get("operational_status") or ""
    working = payload.get("working_condition") or ""
    if operational not in OPERATIONAL or working not in WORKING:
        raise RuleError("invalid", "Choose a working condition and whether the instrument is down, condemned, or operational.")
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
    data = _validate_equipment(payload)
    if db.get(Category, data["category_id"]) is None:
        raise RuleError("invalid", "Choose a category.")
    if _serial_taken(db, actor["institution_id"], data["serial_number"]):
        raise RuleError("serial", "That serial is already registered for your institution.")
    status = "approved" if is_manager(actor["roles"]) else "draft"
    now = utcnow()
    parts = data.pop("parts")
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
    audit(db, actor, "equipment.create", "equipment", row.id, {"publication_status": status})
    if status == "draft":
        _notify(
            db,
            _manager_ids(db, actor["institution_id"]),
            kind="listing_waiting",
            title="A listing is waiting",
            body=f"{row.equipment_name} can be listed in the directory.",
            href="/profile#equipment",
            except_user_id=actor["user_id"],
        )
    announce_listing(db, row)
    if status == "approved":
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
    model = _bind_model(db, data["category_id"], data["equipment_name"], _optional_id(payload.get("catalog_model_id")))
    data["catalog_model_id"] = model.id
    data["equipment_name"] = model.name
    for key, value in data.items():
        setattr(row, key, value)
    row.updated_at = utcnow()
    _replace_parts(db, row, parts)
    audit(db, actor, "equipment.update", "equipment", row.id, {})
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
    audit(db, actor, action, "equipment", row.id, {})
    if target == "approved":
        announce_listing(db, row)
        _notify_listing_result(db, actor, row, listing_report(db, row))
    return row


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
        card["can_publish"] = is_manager(actor["roles"]) and row.offered and row.publication_status == "draft"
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
    card["can_publish"] = is_manager(actor["roles"]) and row.offered and row.publication_status == "draft"
    card["can_withdraw"] = is_manager(actor["roles"]) and row.offered and row.publication_status == "approved"
    card["can_restore"] = is_manager(actor["roles"]) and row.offered and row.publication_status == "rejected"
    return card


def directory(db: Session, actor: dict, query: str = "", category_id: int = 0) -> list[dict]:
    require_role(actor)
    stmt = select(Equipment).where(
        Equipment.publication_status == "approved",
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
        cards.append(equipment_card(db, row, include_serial=False))
    return cards


def directory_one(db: Session, actor: dict, equipment_id: int) -> dict:
    require_role(actor)
    row = db.get(Equipment, equipment_id)
    if row is None or row.publication_status != "approved" or not row.offered or row.institution_id == actor["institution_id"]:
        raise RuleError("missing", "That listing is not in the directory.")
    card = equipment_card(db, row, include_serial=False)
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


def create_inquiry(db: Session, actor: dict, equipment_id: int, own_equipment_id: int, spare: str, note: str) -> Inquiry:
    require_role(actor)
    spare = spare.strip()
    note = note.strip()
    if not spare or not note:
        raise RuleError("invalid", "Name the spare and say which instrument of yours needs it.")
    target = db.get(Equipment, equipment_id)
    if target is None or target.publication_status != "approved" or target.institution_id == actor["institution_id"]:
        raise RuleError("missing", "That listing is not open for a request.")
    own = db.get(Equipment, own_equipment_id)
    held_here = own is not None and own.institution_id == actor["institution_id"] and (own.publication_status == "approved" or not own.offered)
    if not held_here:
        raise RuleError("missing", "Choose one of your instruments that is already in the directory, or the one you recorded for this part.")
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
        status=status,
        request_note=note[:1000],
        spare_part_name=spare[:120],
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
        incoming = manager and target.institution_id == actor["institution_id"] and row.status not in ("institute", "home_refused")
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
    accepted = row.status == "approved"
    show_private = incoming or accepted
    image = _latest_file(db, target.id, "image")
    pdf = _latest_file(db, target.id, "pdf") if show_private else None
    labels = {
        ("outgoing", "institute"): "Waiting for your institute approval",
        ("outgoing", "requested"): "Waiting from other institute",
        ("outgoing", "approved"): "Accepted",
        ("outgoing", "refused"): "Refused",
        ("outgoing", "home_refused"): "Refused by your institute",
        ("incoming", "requested"): "Waiting for your approval",
        ("incoming", "approved"): "Accepted",
        ("incoming", "refused"): "Refused",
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
        "can_release": (not incoming) and row.status == "institute" and is_manager(actor["roles"]),
        "can_decide": incoming and row.status == "requested" and is_manager(actor["roles"]),
        "can_ask_again": row.status in ("approved", "refused", "home_refused"),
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
    row = db.get(Inquiry, inquiry_id)
    if row is None or row.requesting_institution_id != actor["institution_id"] or row.status != "institute":
        raise RuleError("denied", "This request is not waiting for your institute.")
    if send:
        row.status = "requested"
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
        title="The request was accepted" if decision == "approved" else "The request was refused",
        body=row.spare_part_name,
        href=f"/requests/{row.id}",
    )
    return row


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
    audit(db, actor, "equipment.offered", "equipment", row.id, {"publication_status": row.publication_status})
    announce_listing(db, row)
    return row


def fold_match(value: str) -> str:
    return " ".join((value or "").lower().split())


def exact_matches(db: Session, *, catalog_model_id: int | None, catalog_part_id: int | None, except_institution_id: int) -> list[dict]:
    """Same catalog instrument and the same catalog part. Brand and model stay on the card."""
    if not catalog_model_id or not catalog_part_id:
        return []
    rows = db.scalars(
        select(Equipment).where(
            Equipment.publication_status == "approved",
            Equipment.offered.is_(True),
            Equipment.catalog_model_id == catalog_model_id,
            Equipment.institution_id != except_institution_id,
        )
    ).all()
    found = []
    for row in rows:
        part = db.scalar(
            select(EquipmentPart).where(
                EquipmentPart.equipment_id == row.id,
                EquipmentPart.catalog_part_id == catalog_part_id,
                EquipmentPart.offered.is_(True),
            )
        )
        if part is None:
            continue
        institute = db.get(Institute, row.institution_id)
        image = _latest_file(db, row.id, "image")
        found.append(
            {
                "equipment_id": row.id,
                "equipment_name": row.equipment_name,
                "original_brand": row.original_brand,
                "original_model": row.original_model,
                "institution_name": institute.name if institute else "",
                "part_name": part.part_name,
                "price_inr": _price_out(part.price_inr),
                "image_id": image.id if image else None,
                "source": "exact",
            }
        )
    found.sort(key=lambda item: (item["institution_name"], item["equipment_name"]))
    return found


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
    listed = equipment.publication_status == "approved" and equipment.offered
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
    if not equipment.offered or equipment.publication_status != "approved" or not equipment.catalog_model_id:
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
            continue
        candidates.append((need, held))
    candidates = candidates[:30]
    if not candidates:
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
    except Exception:
        logger.exception("suggestion skipped")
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


def search_catalog(db: Session, category_id: int, query: str) -> list[dict]:
    needle = fold_match(query)
    stmt = select(CatalogModel).where(CatalogModel.category_id == category_id)
    if needle:
        stmt = stmt.where(
            or_(CatalogModel.name_key.contains(needle), func.lower(CatalogModel.name).contains(needle))
        )
    rows = db.scalars(stmt.order_by(CatalogModel.name).limit(12)).all()
    return [_catalog_view(db, row) for row in rows]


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
    if existing is not None:
        view = _catalog_view(db, existing)
        view["configured"] = configured()
        view["called"] = False
        return view
    if not configured():
        return {"id": None, "name": typed, "category_id": category_id, "parts": [], "configured": False, "called": False}
    try:
        from app.prompts import CATALOG_SYSTEM, catalog_user

        data = complete_json(CATALOG_SYSTEM, catalog_user(category.name, typed))
    except Exception as exc:
        logger.exception("catalog suggestion failed")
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
    part_name = (payload.get("part_name") or "").strip()
    note = (payload.get("note") or "").strip()
    if not part_name or not note:
        raise RuleError("invalid", "Name the part and say what the instrument needs it for.")
    data = _validate_equipment({**payload, "parts": []})
    if db.get(Category, data["category_id"]) is None:
        raise RuleError("invalid", "Choose a category.")
    if _serial_taken(db, actor["institution_id"], data["serial_number"]):
        raise RuleError("serial", "That serial is already registered for your institution.")
    data.pop("parts")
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
    audit(db, actor, "need.create", "part_need", need.id, {"equipment_id": row.id, "notify": need.notify})
    matches = exact_matches(
        db,
        catalog_model_id=row.catalog_model_id,
        catalog_part_id=need.catalog_part_id,
        except_institution_id=actor["institution_id"],
    )
    count = len(matches)
    if count:
        title = "Available"
        body = f"{count} institute{'s' if count != 1 else ''} listed {need.part_name} for {row.equipment_name}."
    else:
        title = "Not available"
        body = f"No other institute has listed {need.part_name} for {row.equipment_name} yet."
    _notify(db, [actor["user_id"]], kind="need_result", title=title, body=body, href=f"/match/{need.id}")
    return {
        "id": need.id,
        "equipment_id": row.id,
        "part_name": need.part_name,
        "notify": need.notify,
        "available": count > 0,
        "matches": matches,
        "mail_configured": mail_configured(),
    }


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
        }
        if need.status == "open" and equipment is not None:
            view["matches"] = exact_matches(
                db,
                catalog_model_id=equipment.catalog_model_id,
                catalog_part_id=need.catalog_part_id,
                except_institution_id=actor["institution_id"],
            )
        views.append(view)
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
    rows = db.scalars(
        select(PartNeed)
        .where(PartNeed.institution_id == actor["institution_id"], PartNeed.status == "open")
        .order_by(PartNeed.id.desc())
    ).all()
    waiting = _open_request_pairs(db, actor["institution_id"])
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
        matches = exact_matches(
            db,
            catalog_model_id=equipment.catalog_model_id,
            catalog_part_id=need.catalog_part_id,
            except_institution_id=actor["institution_id"],
        )
        for match in matches:
            match["requested"] = (match["equipment_id"], need.part_name.lower()) in waiting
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
                "matches": matches,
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
    row = db.get(Inquiry, inquiry_id)
    if row is None or row.removed_at is not None:
        raise RuleError("missing", "That request is not on your list.")
    view = _inquiry_view(db, actor, row)
    allowed = view["side"] == "outgoing" and row.requesting_institution_id == actor["institution_id"]
    if view["side"] == "incoming":
        allowed = is_manager(actor["roles"])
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
        line = "After another institute accepts, they see these people."
    else:
        line = "After a request is accepted, the other institute sees the person who accepted."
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
        return same or equipment.publication_status == "approved"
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
    waiting = sum(1 for status in statuses if status in ("institute", "requested"))
    accepted = sum(1 for status in statuses if status == "approved")
    refused = sum(1 for status in statuses if status in ("refused", "home_refused"))
    decided = accepted + refused
    return {
        "waiting": waiting,
        "accepted": accepted,
        "refused": refused,
        "acceptance_rate": round(100 * accepted / decided) if decided else None,
    }


def admin_summary(db: Session, actor: dict) -> dict:
    """Counts for the institute admin. Serials, phones, and other institutes' notes stay out."""
    require_role(actor)
    _require_manager(actor)
    institute_id = actor["institution_id"]
    listed = (
        Equipment.institution_id == institute_id,
        Equipment.record_kind == "offer",
        Equipment.offered.is_(True),
        Equipment.publication_status == "approved",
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
            "requests_waiting": _count(
                db,
                select(func.count(Inquiry.id)).where(
                    Inquiry.removed_at.is_(None),
                    Inquiry.status.in_(("institute", "requested")),
                ),
            ),
            "requests_accepted": _count(
                db,
                select(func.count(Inquiry.id)).where(Inquiry.removed_at.is_(None), Inquiry.status == "approved"),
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
