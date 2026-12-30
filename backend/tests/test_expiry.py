"""Unreplied request expiry, accept as contact permission, and supply handover."""

from datetime import timedelta

from app.db import SessionLocal
from app.logic import expire_unreplied, remind_unconfirmed
from sqlalchemy import select

from app.models import EquipmentPart, Inquiry, Notification, utcnow
from test_flow import as_user
from test_review_plan import _listing


def _need(categories, **overrides):
    payload = {
        "category_id": categories[0]["id"],
        "equipment_name": "Expiry pump",
        "original_brand": "Edwards",
        "original_model": "nXDS",
        "serial_number": "NS-EXP-1",
        "operational_status": "down",
        "working_condition": "not_working",
        "part_name": "Expiry seal",
        "note": "The seal failed.",
    }
    payload.update(overrides)
    return payload


def _open_request(client, *, serial_listing, serial_need, part_name, equipment_name, asker="meera@northshore.example"):
    categories = client.get("/api/categories").json()
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(
            categories,
            serial_number=serial_listing,
            equipment_name=equipment_name,
            parts=[{"part_name": part_name, "condition_code": "working", "offer_kind": "sell", "price_inr": 300}],
        ),
    )
    assert listed.status_code == 200, listed.text
    need = client.post(
        "/api/needs",
        headers=as_user(client, asker),
        json=_need(
            categories,
            serial_number=serial_need,
            equipment_name=equipment_name,
            part_name=part_name,
        ),
    )
    assert need.status_code == 200, need.text
    asked = client.post(
        f"/api/directory/{listed.json()['id']}/requests",
        headers=as_user(client, asker),
        json={
            "own_equipment_id": need.json()["equipment_id"],
            "spare_part_name": part_name,
            "note": "The seal failed.",
            "need_id": need.json()["id"],
        },
    )
    assert asked.status_code == 200, asked.text
    return listed.json(), need.json(), asked.json()


def _backdate(inquiry_id, *, days, field="waiting_since"):
    db = SessionLocal()
    try:
        row = db.get(Inquiry, inquiry_id)
        stamp = utcnow() - timedelta(days=days)
        setattr(row, field, stamp)
        if field == "waiting_since":
            row.created_at = stamp
        db.commit()
    finally:
        db.close()


def test_unreplied_requested_row_expires_after_14_days_and_notifies_both_sides(client):
    listed, need, asked = _open_request(
        client,
        serial_listing="SR-EXP-REQ",
        serial_need="NS-EXP-REQ",
        part_name="Asked seal",
        equipment_name="Asked expiry pump",
    )
    _backdate(asked["id"], days=15)
    outgoing = client.get(f"/api/requests/{asked['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert outgoing["status"] == "expired"
    assert "14 days" in outgoing["label"]
    incoming = client.get("/api/approvals", headers=as_user(client, "kabir@southridge.example")).json()
    row = next(item for item in incoming if item["id"] == asked["id"])
    assert row["status"] == "expired"
    asking_notices = client.get("/api/notifications", headers=as_user(client, "meera@northshore.example")).json()["items"]
    holding_notices = client.get("/api/notifications", headers=as_user(client, "kabir@southridge.example")).json()["items"]
    assert any(item["kind"] == "request_expired" and item["href"] == f"/requests/{asked['id']}" for item in asking_notices)
    assert any(item["kind"] == "request_expired" and f"request={asked['id']}" in item["href"] for item in holding_notices)
    board = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    card = next(item for item in board["matches"] if item["equipment_id"] == listed["id"])
    assert card["request_status"] == "expired"
    counts = client.get("/api/admin/summary", headers=as_user(client, "meera@northshore.example")).json()
    assert counts["institute"]["requests_sent"]["expired"] >= 1
    refused = client.post(
        f"/api/inquiries/{asked['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    assert refused.status_code == 403


def test_unreplied_institute_row_expires_after_14_days(client):
    categories = client.get("/api/categories").json()
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(
            categories,
            serial_number="SR-EXP-HOME",
            equipment_name="Home expiry pump",
            parts=[{"part_name": "Home seal", "condition_code": "working", "offer_kind": "sell", "price_inr": 300}],
        ),
    )
    own = client.get("/api/equipment", headers=as_user(client, "lata@northshore.example")).json()["approved"]
    mine = next(card for card in own if card["equipment_name"] == "Raman spectrometer")
    created = client.post(
        f"/api/directory/{listed.json()['id']}/requests",
        headers=as_user(client, "lata@northshore.example"),
        json={"own_equipment_id": mine["id"], "spare_part_name": "Home seal", "note": "Need the seal."},
    )
    assert created.status_code == 200, created.text
    assert created.json()["status"] == "institute"
    _backdate(created.json()["id"], days=15)
    view = client.get(f"/api/requests/{created.json()['id']}", headers=as_user(client, "lata@northshore.example")).json()
    assert view["status"] == "expired"
    hidden = client.get("/api/approvals", headers=as_user(client, "kabir@southridge.example")).json()
    assert all(item["id"] != created.json()["id"] for item in hidden)
    notices = client.get("/api/notifications", headers=as_user(client, "lata@northshore.example")).json()["items"]
    assert any(item["kind"] == "request_expired" for item in notices)


def test_accepted_request_does_not_expire_by_the_14_day_rule(client):
    listed, need, asked = _open_request(
        client,
        serial_listing="SR-EXP-ACC",
        serial_need="NS-EXP-ACC",
        part_name="Kept seal",
        equipment_name="Kept expiry pump",
    )
    accepted = client.post(
        f"/api/inquiries/{asked['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    assert accepted.status_code == 200, accepted.text
    db = SessionLocal()
    try:
        row = db.get(Inquiry, asked["id"])
        row.created_at = utcnow() - timedelta(days=20)
        row.waiting_since = utcnow() - timedelta(days=20)
        row.decided_at = utcnow() - timedelta(days=20)
        db.commit()
        expire_unreplied(db)
        db.commit()
        row = db.get(Inquiry, asked["id"])
        assert row.status == "approved"
        part = db.get(EquipmentPart, row.equipment_part_id)
        assert part is not None and part.offered is True
    finally:
        db.close()
    view = client.get(f"/api/requests/{asked['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert view["status"] == "approved"
    assert view["label"] == "Contact shared"
    assert view["contact"]
    assert view["handover"] == "unconfirmed"
    board = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    card = next(item for item in board["matches"] if item["equipment_id"] == listed["id"])
    assert card["request_status"] == "approved"
    directory = client.get("/api/directory", headers=as_user(client, "meera@northshore.example")).json()
    listing = next(item for item in directory if item["id"] == listed["id"])
    assert any(part["part_name"] == "Kept seal" and part["offered"] for part in listing["parts"])


def test_handover_removes_the_spare_from_directory_matching(client):
    listed, need, asked = _open_request(
        client,
        serial_listing="SR-EXP-HAND",
        serial_need="NS-EXP-HAND",
        part_name="Gone seal",
        equipment_name="Gone expiry pump",
    )
    accepted = client.post(
        f"/api/inquiries/{asked['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    assert accepted.status_code == 200, accepted.text
    before = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert any(item["equipment_id"] == listed["id"] for item in before["matches"])
    handed = client.post(
        f"/api/inquiries/{asked['id']}/handover",
        headers=as_user(client, "kabir@southridge.example"),
    )
    assert handed.status_code == 200, handed.text
    view = client.get(f"/api/requests/{asked['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert view["status"] == "handed_over"
    assert view["handover"] == "handed_over"
    after = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["equipment_id"] != listed["id"] for item in after["matches"])
    directory = client.get("/api/directory", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["id"] != listed["id"] for item in directory)
    detail = client.get(f"/api/directory/{listed['id']}", headers=as_user(client, "meera@northshore.example"))
    assert detail.status_code == 404
    again = client.post(
        f"/api/directory/{listed['id']}/requests",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "own_equipment_id": need["equipment_id"],
            "spare_part_name": "Gone seal",
            "note": "Asking after handover.",
        },
    )
    assert again.status_code in (400, 404)
    db = SessionLocal()
    try:
        row = db.get(Inquiry, asked["id"])
        part = db.get(EquipmentPart, row.equipment_part_id)
        assert part is not None and part.offered is False
    finally:
        db.close()


def test_handover_without_a_stored_part_id_still_removes_the_spare(client):
    listed, need, asked = _open_request(
        client,
        serial_listing="SR-EXP-UNLINKED",
        serial_need="NS-EXP-UNLINKED",
        part_name="Unlinked seal",
        equipment_name="Unlinked expiry pump",
    )
    db = SessionLocal()
    try:
        row = db.get(Inquiry, asked["id"])
        row.equipment_part_id = None
        db.commit()
    finally:
        db.close()
    accepted = client.post(
        f"/api/inquiries/{asked['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    assert accepted.status_code == 200, accepted.text
    handed = client.post(
        f"/api/inquiries/{asked['id']}/handover",
        headers=as_user(client, "kabir@southridge.example"),
    )
    assert handed.status_code == 200, handed.text
    after = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["equipment_id"] != listed["id"] for item in after["matches"])
    db = SessionLocal()
    try:
        row = db.get(Inquiry, asked["id"])
        part = db.get(EquipmentPart, row.equipment_part_id)
        assert part is not None and part.offered is False
    finally:
        db.close()


def test_old_handover_without_part_id_is_retired_from_matching(client):
    listed, need, asked = _open_request(
        client,
        serial_listing="SR-EXP-OLDHAND",
        serial_need="NS-EXP-OLDHAND",
        part_name="Old hand seal",
        equipment_name="Old handover pump",
    )
    client.post(
        f"/api/inquiries/{asked['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    db = SessionLocal()
    try:
        row = db.get(Inquiry, asked["id"])
        part_id = row.equipment_part_id
        row.status = "handed_over"
        row.equipment_part_id = None
        part = db.get(EquipmentPart, part_id)
        part.offered = True
        db.commit()
    finally:
        db.close()
    after = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["equipment_id"] != listed["id"] for item in after["matches"])
    db = SessionLocal()
    try:
        row = db.get(Inquiry, asked["id"])
        part = db.get(EquipmentPart, row.equipment_part_id)
        assert part is not None and part.offered is False
    finally:
        db.close()


def test_three_day_handover_reminder_stays_and_does_not_expire_the_accept(client):
    listed, need, asked = _open_request(
        client,
        serial_listing="SR-EXP-REM",
        serial_need="NS-EXP-REM",
        part_name="Remind expiry seal",
        equipment_name="Remind expiry pump",
    )
    client.post(
        f"/api/inquiries/{asked['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    db = SessionLocal()
    try:
        row = db.get(Inquiry, asked["id"])
        row.decided_at = utcnow() - timedelta(days=4)
        db.commit()
        remind_unconfirmed(db)
        expire_unreplied(db)
        db.commit()
        row = db.get(Inquiry, asked["id"])
        assert row.status == "approved"
        notice = db.scalar(
            select(Notification.id).where(
                Notification.kind == "handover_reminder",
                Notification.href == f"/requests/{asked['id']}",
            )
        )
        assert notice is not None
    finally:
        db.close()
    view = client.get(f"/api/requests/{asked['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert view["status"] == "approved"
    assert view["handover"] == "unconfirmed"
    del listed, need


def test_expired_request_can_be_sent_again_from_directory_and_match_board(client):
    listed, need, asked = _open_request(
        client,
        serial_listing="SR-EXP-AGAIN",
        serial_need="NS-EXP-AGAIN",
        part_name="Again seal",
        equipment_name="Again expiry pump",
    )
    _backdate(asked["id"], days=15)
    expired = client.get(f"/api/requests/{asked['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert expired["status"] == "expired"
    assert expired["can_ask_again"] is True
    board = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    card = next(item for item in board["matches"] if item["equipment_id"] == listed["id"])
    assert card["request_status"] == "expired"
    listing = client.get(f"/api/directory/{listed['id']}", headers=as_user(client, "meera@northshore.example"))
    assert listing.status_code == 200, listing.text
    again = client.post(
        f"/api/directory/{listed['id']}/requests",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "own_equipment_id": need["equipment_id"],
            "spare_part_name": "Again seal",
            "note": "Asking after expiry.",
            "need_id": need["id"],
        },
    )
    assert again.status_code == 200, again.text
    assert again.json()["id"] != asked["id"]
    assert again.json()["status"] == "requested"
    board = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    card = next(item for item in board["matches"] if item["equipment_id"] == listed["id"])
    assert card["request_status"] == "requested"
    assert card["request_id"] == again.json()["id"]
