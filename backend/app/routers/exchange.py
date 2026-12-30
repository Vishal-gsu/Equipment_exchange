import logging
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db
from app.deps import current_actor, signed_in
from app.logic import (
    RuleError,
    audit,
    create_equipment,
    choose_inquiry,
    create_inquiry,
    decide_inquiry,
    hand_over_inquiry,
    directory,
    directory_one,
    file_allowed,
    get_inquiry,
    list_inquiries,
    list_own_equipment,
    list_notices,
    list_notifications,
    auto_matches,
    list_open_needs,
    mark_notification,
    offer_equipment,
    own_equipment,
    profile,
    publish_equipment,
    release_inquiry,
    remove_inquiry,
    request_code,
    restore_equipment,
    update_equipment,
    withdraw_equipment,
    withdraw_need,
    create_need,
    listing_report,
    list_catalog_names,
    lookup_catalog,
    prepare_catalog,
    search_catalog,
    suggest_catalog,
)
from app.llm import status as llm_status
from app.matching import catalog_table, match_spares
from app.models import Equipment, EquipmentFile
from app.pdftext import read_pdf
from app.schemas import CatalogPrepareIn, CatalogSuggestIn, DecideIn, EquipmentIn, InquiryIn, LlmCheckIn, MatchIn, NeedIn, ReleaseIn

logger = logging.getLogger("equip")
from app.uploads import detected_mime, max_bytes, safe_path, stored_name, write_bytes

router = APIRouter()


@router.get("/api/equipment")
def equipment_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return list_own_equipment(db, actor)


@router.post("/api/equipment")
def equipment_create(body: EquipmentIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    row = create_equipment(db, actor, body.model_dump())
    return {"id": row.id, "publication_status": row.publication_status}


@router.get("/api/equipment/{equipment_id}/asks")
def equipment_asks(equipment_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    row = db.get(Equipment, equipment_id)
    if row is None or row.institution_id != actor["institution_id"] or row.record_kind != "offer":
        raise HTTPException(status_code=404, detail="That listing is not at your institute.")
    return listing_report(db, row)


@router.get("/api/equipment/{equipment_id}")
def equipment_show(equipment_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return own_equipment(db, actor, equipment_id)


@router.patch("/api/equipment/{equipment_id}")
def equipment_update(
    equipment_id: int,
    body: EquipmentIn,
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    update_equipment(db, actor, equipment_id, body.model_dump())
    return {"ok": True}


@router.post("/api/equipment/{equipment_id}/offer")
def equipment_offer(equipment_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    row = offer_equipment(db, actor, equipment_id)
    return {"ok": True, "publication_status": row.publication_status}


@router.post("/api/equipment/{equipment_id}/publish")
def equipment_publish(equipment_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    publish_equipment(db, actor, equipment_id)
    return {"ok": True}


@router.post("/api/equipment/{equipment_id}/withdraw")
def equipment_withdraw(equipment_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    withdraw_equipment(db, actor, equipment_id)
    return {"ok": True}


@router.post("/api/equipment/{equipment_id}/restore")
def equipment_restore(equipment_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    restore_equipment(db, actor, equipment_id)
    return {"ok": True}


@router.post("/api/equipment/{equipment_id}/files")
def equipment_file(
    equipment_id: int,
    kind: str = Form(...),
    upload: UploadFile = File(...),
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    if not actor["roles"]:
        raise RuleError("no_duty", "This page opens after an institute admin names you nodal officer or custodian.")
    row = db.get(Equipment, equipment_id)
    if row is None or row.institution_id != actor["institution_id"]:
        raise RuleError("missing", "That equipment is not at your institute.")
    raw = upload.file.read(max_bytes(kind) + 1)
    mime = detected_mime(kind, raw)
    name = stored_name(equipment_id, kind, mime)
    original = Path(upload.filename or kind).name.replace("\x00", "")[:200] or kind
    path = get_settings().storage_dir / name
    write_bytes(path, raw)
    extracted = ""
    if kind == "pdf":
        try:
            extracted = read_pdf(raw)
        except Exception:
            logger.exception("pdf read failed")
    record = EquipmentFile(
        equipment_id=equipment_id,
        kind=kind,
        stored_name=name,
        original_name=original,
        mime=mime,
        byte_size=len(raw),
        uploaded_by=actor["user_id"],
        extracted_text=extracted,
    )
    db.add(record)
    try:
        db.flush()
    except Exception:
        path.unlink(missing_ok=True)
        raise
    audit(db, actor, "equipment.file", "equipment", equipment_id, {"kind": kind, "file_id": record.id})
    return {"id": record.id}


@router.get("/api/files/{file_id}")
def file_show(file_id: int, db: Session = Depends(get_db), actor: dict | None = Depends(current_actor)):
    record = db.get(EquipmentFile, file_id)
    if record is None or not file_allowed(db, actor, record):
        raise HTTPException(status_code=404, detail="That file is not available.")
    path = safe_path(get_settings().storage_dir, record.stored_name)
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="That file is not available.")
    disposition = "attachment" if record.kind == "pdf" else "inline"
    return FileResponse(path, media_type=record.mime, filename=record.original_name, content_disposition_type=disposition)


@router.post("/api/needs")
def needs_create(body: NeedIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return create_need(db, actor, body.model_dump())


@router.get("/api/needs")
def needs_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return list_open_needs(db, actor)


@router.post("/api/needs/{need_id}/withdraw")
def needs_withdraw(need_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    withdraw_need(db, actor, need_id)
    return {"ok": True}


@router.get("/api/catalog/lookup")
def catalog_lookup(
    category_id: int = 0,
    name: str = "",
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    del actor
    return lookup_catalog(db, category_id, name)


@router.get("/api/catalog/names")
def catalog_names(
    category_id: int = 0,
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    del actor
    return list_catalog_names(db, category_id)


@router.post("/api/catalog/prepare")
def catalog_prepare(body: CatalogPrepareIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    del actor
    return prepare_catalog(db, body.category_id, body.name, body.brand, body.model)


@router.get("/api/catalog")
def catalog_index(
    category_id: int = 0,
    q: str = "",
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    del actor
    if category_id < 1:
        return []
    return search_catalog(db, category_id, q)


@router.post("/api/catalog/suggest")
def catalog_suggest(body: CatalogSuggestIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    del actor
    return suggest_catalog(db, body.category_id, body.name)


@router.get("/api/catalog/table")
def catalog_table_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    del actor
    return catalog_table(db)


@router.get("/api/matches")
def matches_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return auto_matches(db, actor)


@router.get("/api/matches/{need_id}")
def matches_one(need_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return auto_matches(db, actor, need_id)[0]


@router.post("/api/match")
def match_index(body: MatchIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return match_spares(db, actor, body.query, body.category_id, body.ask_model)


@router.get("/api/llm/status")
def llm_ready(actor: dict = Depends(signed_in)):
    del actor
    from app.llm import configured
    from app.mail import mail_configured

    return {"configured": configured(), "mail_configured": mail_configured()}


@router.post("/api/llm/check")
def llm_check(body: LlmCheckIn, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    del actor
    return llm_status(body.ping, db)


@router.get("/api/notifications")
def notifications_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return list_notifications(db, actor)


@router.post("/api/notifications/{notice_id}/read")
def notifications_read(notice_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return {"ok": True, "href": mark_notification(db, actor, notice_id)}


@router.get("/api/notices")
def notices_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return list_notices(db, actor)


@router.get("/api/profile")
def profile_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return profile(db, actor)


@router.get("/api/directory")
def directory_index(
    q: str = "",
    category_id: int = 0,
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    return directory(db, actor, q, category_id)


@router.get("/api/directory/{equipment_id}")
def directory_show(equipment_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return directory_one(db, actor, equipment_id)


@router.post("/api/directory/{equipment_id}/requests")
def directory_request(
    equipment_id: int,
    body: InquiryIn,
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    row = create_inquiry(db, actor, equipment_id, body.own_equipment_id, body.spare_part_name, body.note, body.need_id)
    return {"id": row.id, "code": request_code(row.id), "status": row.status}


@router.get("/api/requests")
def requests_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return list_inquiries(db, actor, "requests")


@router.get("/api/requests/{inquiry_id}")
def requests_show(inquiry_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return get_inquiry(db, actor, inquiry_id)


@router.get("/api/approvals")
def approvals_index(db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    return list_inquiries(db, actor, "approvals")


@router.post("/api/inquiries/{inquiry_id}/remove")
def inquiry_remove(inquiry_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    remove_inquiry(db, actor, inquiry_id)
    return {"ok": True}


@router.post("/api/inquiries/{inquiry_id}/release")
def inquiry_release(
    inquiry_id: int,
    body: ReleaseIn,
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    release_inquiry(db, actor, inquiry_id, body.send, body.note)
    return {"ok": True}


@router.post("/api/inquiries/{inquiry_id}/decide")
def inquiry_decide(
    inquiry_id: int,
    body: DecideIn,
    db: Session = Depends(get_db),
    actor: dict = Depends(signed_in),
):
    decide_inquiry(db, actor, inquiry_id, body.decision, body.note)
    return {"ok": True}


@router.post("/api/inquiries/{inquiry_id}/choose")
def inquiry_choose(inquiry_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    row = choose_inquiry(db, actor, inquiry_id)
    return {"id": row.id, "status": row.status, "need_id": row.need_id}


@router.post("/api/inquiries/{inquiry_id}/handover")
def inquiry_handover(inquiry_id: int, db: Session = Depends(get_db), actor: dict = Depends(signed_in)):
    row = hand_over_inquiry(db, actor, inquiry_id)
    return {"id": row.id, "status": row.status, "equipment_part_id": row.equipment_part_id}
