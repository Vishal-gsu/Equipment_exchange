"""Development institutes each hold ten instruments, with parts, a photograph, and three requests.

This runs only when sample data is on. Production never calls it.
Requests use spare names the automated checks do not use, so those checks stay stable.
"""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import (
    CatalogModel,
    CatalogPart,
    Category,
    Equipment,
    EquipmentFile,
    EquipmentPart,
    Inquiry,
    Institute,
    PartNeed,
    User,
)
from app.pdftext import text_pdf
from app.pictures import instrument_png
from app.seed import CATALOG, SAMPLE_PRICE, _fold
from app.uploads import write_bytes

PREFIX = {
    "Northshore Research Institute": "NS",
    "Southridge Technical Institute": "SR",
    "IIT Delhi": "IITD",
    "IIT Bombay": "IITB",
    "IIT Madras": "IITM",
    "IIT Kanpur": "IITK",
    "IIT Kharagpur": "IITKGP",
}

# Spare names the test suite asks for. Fleet requests stay off this list.
_RESERVED = {
    "lamp",
    "mirror",
    "eyepiece",
    "gasket",
    "valve",
    "quiet seal",
    "injector",
    "bearing",
}


def ensure_demo_fleet(db: Session) -> None:
    settings = get_settings()
    if settings.app_env == "production" or not settings.seed_demo:
        return
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    institutes = []
    for name in PREFIX:
        row = db.scalar(select(Institute).where(Institute.name == name))
        if row is None:
            continue
        admin = db.scalar(select(User).where(User.institute_id == row.id, User.entity == "IN"))
        if admin is None:
            continue
        institutes.append((row, admin))
    if not institutes:
        return
    changed = False
    for index, (institute, admin) in enumerate(institutes):
        if _fill_equipment(db, institute, admin, index):
            changed = True
        if _fill_images(db, settings.storage_dir, institute, admin):
            changed = True
        if _fill_datasheet(db, settings.storage_dir, institute, admin):
            changed = True
    if _fill_requests(db, institutes):
        changed = True
    if _fill_match_need(db, institutes):
        changed = True
    if changed:
        db.commit()


def _fill_equipment(db: Session, institute: Institute, admin: User, index: int) -> bool:
    rows = db.scalars(
        select(Equipment).where(
            Equipment.institution_id == institute.id,
            Equipment.record_kind == "offer",
        )
    ).all()
    names = {row.equipment_name for row in rows}
    approved = [row for row in rows if row.publication_status == "approved" and row.offered]
    order = list(CATALOG[index % len(CATALOG) :] + CATALOG[: index % len(CATALOG)])
    changed = False
    cursor = 0
    while len(approved) < 10:
        added = False
        for item in order:
            code, name, _parts, brand, model_name = item
            if name in names:
                continue
            category = db.scalar(select(Category).where(Category.code == code))
            catalog = db.scalar(select(CatalogModel).where(CatalogModel.name_key == _fold(name)))
            if category is None or catalog is None:
                continue
            cursor += 1
            serial = f"{PREFIX.get(institute.name, 'EQ')}-FLEET-{cursor:02d}"
            while db.scalar(
                select(Equipment.id).where(
                    Equipment.institution_id == institute.id,
                    Equipment.serial_number == serial,
                )
            ):
                cursor += 1
                serial = f"{PREFIX.get(institute.name, 'EQ')}-FLEET-{cursor:02d}"
            listed = Equipment(
                institution_id=institute.id,
                custodian_user_id=admin.id,
                category_id=category.id,
                catalog_model_id=catalog.id,
                equipment_name=name,
                original_brand=brand,
                original_model=model_name,
                serial_number=serial,
                operational_status="down",
                working_condition="not_working",
                publication_status="approved",
                offered=True,
                reviewed_by=admin.id,
            )
            db.add(listed)
            db.flush()
            parts = db.scalars(
                select(CatalogPart).where(CatalogPart.catalog_model_id == catalog.id).order_by(CatalogPart.part_name)
            ).all()
            for part in parts:
                db.add(
                    EquipmentPart(
                        equipment_id=listed.id,
                        part_name=part.part_name,
                        catalog_part_id=part.id,
                        condition_code="faulty",
                        offered=True,
                        price_inr=_price(part.part_name),
                    )
                )
            names.add(name)
            approved.append(listed)
            changed = True
            added = True
            if len(approved) >= 10:
                break
        if not added:
            break
    if "HPLC system" not in names:
        hplc = next((item for item in CATALOG if item[1] == "HPLC system"), None)
        if hplc is not None:
            code, name, _parts, brand, model_name = hplc
            category = db.scalar(select(Category).where(Category.code == code))
            catalog = db.scalar(select(CatalogModel).where(CatalogModel.name_key == _fold(name)))
            if category is not None and catalog is not None:
                cursor += 1
                serial = f"{PREFIX.get(institute.name, 'EQ')}-FLEET-{cursor:02d}"
                listed = Equipment(
                    institution_id=institute.id,
                    custodian_user_id=admin.id,
                    category_id=category.id,
                    catalog_model_id=catalog.id,
                    equipment_name=name,
                    original_brand=brand,
                    original_model=model_name,
                    serial_number=serial,
                    operational_status="down",
                    working_condition="not_working",
                    publication_status="approved",
                    offered=True,
                    reviewed_by=admin.id,
                )
                db.add(listed)
                db.flush()
                parts = db.scalars(
                    select(CatalogPart).where(CatalogPart.catalog_model_id == catalog.id).order_by(CatalogPart.part_name)
                ).all()
                for part in parts:
                    db.add(
                        EquipmentPart(
                            equipment_id=listed.id,
                            part_name=part.part_name,
                            catalog_part_id=part.id,
                            condition_code="faulty",
                            offered=True,
                            price_inr=_price(part.part_name),
                        )
                    )
                names.add(name)
                approved.append(listed)
                changed = True
    return changed


def _fill_images(db: Session, storage, institute: Institute, admin: User) -> bool:
    changed = False
    pictures: dict[str, bytes] = {}
    rows = db.scalars(
        select(Equipment).where(
            Equipment.institution_id == institute.id,
            Equipment.record_kind == "offer",
        )
    ).all()
    for row in rows:
        exists = db.scalar(
            select(EquipmentFile.id).where(EquipmentFile.equipment_id == row.id, EquipmentFile.kind == "image")
        )
        if exists:
            continue
        png = pictures.get(row.equipment_name)
        if png is None:
            png = instrument_png(row.equipment_name)
            pictures[row.equipment_name] = png
        stored = f"demo-{row.id}-image.png"
        write_bytes(storage / stored, png)
        db.add(
            EquipmentFile(
                equipment_id=row.id,
                kind="image",
                stored_name=stored,
                original_name=f"{row.equipment_name}.png",
                mime="image/png",
                byte_size=len(png),
                uploaded_by=admin.id,
            )
        )
        changed = True
    return changed


def _fill_datasheet(db: Session, storage, institute: Institute, admin: User) -> bool:
    listed = db.scalars(
        select(Equipment)
        .where(
            Equipment.institution_id == institute.id,
            Equipment.publication_status == "approved",
            Equipment.offered.is_(True),
        )
        .order_by(Equipment.id)
    ).first()
    if listed is None:
        return False
    exists = db.scalar(
        select(EquipmentFile.id).where(EquipmentFile.equipment_id == listed.id, EquipmentFile.kind == "pdf")
    )
    if exists:
        return False
    parts = db.scalars(select(EquipmentPart.part_name).where(EquipmentPart.equipment_id == listed.id)).all()
    sentence = f"Datasheet for {listed.equipment_name}. Spare parts: {', '.join(parts)}."
    raw = text_pdf(sentence)
    stored = f"demo-{listed.id}-datasheet.pdf"
    write_bytes(storage / stored, raw)
    db.add(
        EquipmentFile(
            equipment_id=listed.id,
            kind="pdf",
            stored_name=stored,
            original_name=f"{listed.equipment_name}.pdf",
            mime="application/pdf",
            byte_size=len(raw),
            uploaded_by=admin.id,
            extracted_text=sentence,
        )
    )
    return True


def _fill_requests(db: Session, institutes: list[tuple[Institute, User]]) -> bool:
    changed = False
    for institute, admin in institutes:
        open_count = db.scalar(
            select(func.count())
            .select_from(Inquiry)
            .where(
                Inquiry.requesting_institution_id == institute.id,
                Inquiry.status.in_(("institute", "requested")),
            )
        )
        if int(open_count or 0) >= 3:
            continue
        own = db.scalar(
            select(Equipment).where(
                Equipment.institution_id == institute.id,
                Equipment.publication_status == "approved",
            )
        )
        if own is None:
            continue
        made = 0
        needed = 3 - int(open_count or 0)
        for other, _other_admin in institutes:
            if other.id == institute.id:
                continue
            targets = db.scalars(
                select(Equipment).where(
                    Equipment.institution_id == other.id,
                    Equipment.publication_status == "approved",
                    Equipment.offered.is_(True),
                    Equipment.serial_number.contains("FLEET"),
                )
            ).all()
            for target in targets:
                parts = db.scalars(
                    select(EquipmentPart).where(
                        EquipmentPart.equipment_id == target.id,
                        EquipmentPart.offered.is_(True),
                    )
                ).all()
                for part in parts:
                    if _fold(part.part_name) in _RESERVED:
                        continue
                    waiting = db.scalar(
                        select(Inquiry.id).where(
                            Inquiry.requesting_institution_id == institute.id,
                            Inquiry.equipment_id == target.id,
                            Inquiry.status.in_(("institute", "requested")),
                            func.lower(Inquiry.spare_part_name) == part.part_name.lower(),
                        )
                    )
                    if waiting:
                        continue
                    db.add(
                        Inquiry(
                            equipment_id=target.id,
                            requesting_institution_id=institute.id,
                            requested_by=admin.id,
                            requester_equipment_id=own.id,
                            status="requested",
                            request_note=f"Our {own.equipment_name} needs a {part.part_name}. This does not certify fit.",
                            spare_part_name=part.part_name,
                        )
                    )
                    made += 1
                    changed = True
                    if made >= needed:
                        break
                if made >= needed:
                    break
            if made >= needed:
                break
    return changed


def _fill_match_need(db: Session, institutes: list[tuple[Institute, User]]) -> bool:
    """One open HPLC pump-seal need per institute, so the home strip has something to match."""
    changed = False
    for institute, admin in institutes:
        already = db.scalar(
            select(PartNeed.id).where(
                PartNeed.institution_id == institute.id,
                PartNeed.status == "open",
                func.lower(PartNeed.part_name) == "pump seal",
            )
        )
        if already:
            continue
        held = db.scalar(
            select(Equipment)
            .where(
                Equipment.institution_id == institute.id,
                Equipment.equipment_name == "HPLC system",
                Equipment.record_kind == "offer",
            )
            .order_by(Equipment.id)
        )
        catalog = db.scalar(select(CatalogModel).where(CatalogModel.name_key == "hplc system"))
        if held is None or catalog is None:
            continue
        part = db.scalar(
            select(CatalogPart).where(
                CatalogPart.catalog_model_id == catalog.id,
                CatalogPart.part_key == "pump seal",
            )
        )
        if part is None:
            continue
        db.add(
            PartNeed(
                institution_id=institute.id,
                requested_by=admin.id,
                equipment_id=held.id,
                part_name=part.part_name,
                catalog_part_id=part.id,
                note="Our HPLC system needs a pump seal. This does not certify fit.",
                notify=False,
                status="open",
            )
        )
        changed = True
    return changed


def _price(part_name: str) -> Decimal:
    return SAMPLE_PRICE.get(_fold(part_name), Decimal("4500.00"))
