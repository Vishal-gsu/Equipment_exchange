"""OTP switches, listing review, bulk needs, and request close-out."""

import pytest

from app.accounts import ensure_operator
from app.db import SessionLocal
from app.seed import DEMO_PASSWORD
from test_flow import as_user

CSRF = {"X-Requested-With": "equip"}


def _listing(categories, **overrides):
    payload = {
        "category_id": categories[0]["id"],
        "equipment_name": "Review pump",
        "original_brand": "Edwards",
        "original_model": "nXDS",
        "serial_number": "RV-PUMP-1",
        "operational_status": "down",
        "working_condition": "not_working",
        "parts": [{"part_name": "Seal", "condition_code": "working", "offered": True, "offer_kind": "sell", "price_inr": 400}],
    }
    payload.update(overrides)
    return payload


def test_channels_stay_off_without_mail_or_sms(client, monkeypatch):
    monkeypatch.setenv("OTP_EMAIL", "true")
    monkeypatch.setenv("OTP_PHONE", "true")
    monkeypatch.setenv("SMTP_HOST", "")
    monkeypatch.setenv("SMTP_FROM", "")
    monkeypatch.setenv("SMS_URL", "")
    monkeypatch.setenv("SMS_KEY", "")
    monkeypatch.setenv("SMS_SENDER", "")
    body = client.get("/api/auth/channels").json()
    assert body == {"email": False, "phone": False, "forgot": False}
    signed = client.post("/api/auth/login", json={"email": "meera@northshore.example", "password": DEMO_PASSWORD})
    assert signed.status_code == 200
    assert signed.json()["actor"]["email"] == "meera@northshore.example"


def test_email_otp_holds_the_session_until_the_code_matches(client, monkeypatch):
    monkeypatch.setenv("OTP_EMAIL", "true")
    monkeypatch.setenv("SMTP_HOST", "smtp.example")
    monkeypatch.setenv("SMTP_FROM", "repair@example")
    sent = {}

    def fake_send(to_address, subject, text, html):
        sent["text"] = text

    monkeypatch.setattr("app.otp.send_plain", fake_send)
    started = client.post("/api/auth/login", json={"email": "meera@northshore.example", "password": DEMO_PASSWORD})
    assert started.status_code == 200, started.text
    assert started.json()["pending"] is True
    assert client.get("/api/me").json()["actor"] is None
    code = sent["text"].split("is ")[1].split(".")[0]
    verified = client.post(
        "/api/auth/login/verify",
        json={"purpose": "login", "email": "meera@northshore.example", "codes": {"email": code}},
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["actor"]["email"] == "meera@northshore.example"


def test_phone_otp_holds_the_session_until_the_code_matches(client, monkeypatch):
    monkeypatch.setenv("OTP_PHONE", "true")
    monkeypatch.setenv("SMS_URL", "https://sms.example/send")
    monkeypatch.setenv("SMS_KEY", "sms-key")
    monkeypatch.setenv("SMS_SENDER", "REPAIR")
    sent = {}

    def fake_sms(phone, text):
        sent["phone"] = phone
        sent["text"] = text

    monkeypatch.setattr("app.otp._send_sms", fake_sms)
    started = client.post("/api/auth/login", json={"email": "meera@northshore.example", "password": DEMO_PASSWORD})
    assert started.status_code == 200, started.text
    assert started.json()["pending"] is True
    assert client.get("/api/me").json()["actor"] is None
    code = sent["text"].split("is ")[1].split(".")[0]
    verified = client.post(
        "/api/auth/login/verify",
        json={"purpose": "login", "email": "meera@northshore.example", "phone": "9800000001", "codes": {"phone": code}},
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["actor"]["email"] == "meera@northshore.example"


def test_register_waits_for_the_email_code(client, monkeypatch):
    monkeypatch.setenv("OTP_EMAIL", "true")
    monkeypatch.setenv("SMTP_HOST", "smtp.example")
    monkeypatch.setenv("SMTP_FROM", "repair@example")
    sent = {}

    def fake_send(to_address, subject, text, html):
        sent["text"] = text

    monkeypatch.setattr("app.otp.send_plain", fake_send)
    started = client.post(
        "/api/auth/register",
        json={
            "institute_name": "Code Lab",
            "address": "4 Code Street",
            "city": "Pune",
            "state": "Maharashtra",
            "display_name": "Ravi Shah",
            "position": "Custodian",
            "email": "ravi@code.example",
            "password": "Code-spare-1",
        },
    )
    assert started.status_code == 200, started.text
    assert started.json()["pending"] is True
    assert client.get("/api/me").json()["actor"] is None
    code = sent["text"].split("is ")[1].split(".")[0]
    verified = client.post(
        "/api/auth/register/verify",
        json={"purpose": "register", "email": "ravi@code.example", "codes": {"email": code}},
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["actor"]["position"] == "Custodian"
    assert verified.json()["actor"]["city"] == "Pune"


def test_forgot_password_sets_a_new_password_after_the_code(client, monkeypatch):
    created = client.post(
        "/api/auth/register",
        json={
            "institute_name": "Reset Lab",
            "address": "8 Reset Road",
            "city": "Pune",
            "state": "Maharashtra",
            "display_name": "Nina Bose",
            "position": "Manager",
            "email": "nina@reset.example",
            "password": "Reset-spare-1",
        },
    )
    assert created.status_code == 200, created.text
    monkeypatch.setenv("OTP_EMAIL", "true")
    monkeypatch.setenv("SMTP_HOST", "smtp.example")
    monkeypatch.setenv("SMTP_FROM", "repair@example")
    sent = {}

    def fake_send(to_address, subject, text, html):
        sent["text"] = text

    monkeypatch.setattr("app.otp.send_plain", fake_send)
    asked = client.post("/api/auth/forgot", json={"email": "nina@reset.example", "channel": "email"})
    assert asked.status_code == 200, asked.text
    code = sent["text"].split("is ")[1].split(".")[0]
    reset = client.post(
        "/api/auth/reset",
        json={"email": "nina@reset.example", "channel": "email", "code": code, "password": "Reset-spare-2"},
    )
    assert reset.status_code == 200, reset.text
    monkeypatch.setenv("OTP_EMAIL", "false")
    old = client.post("/api/auth/login", json={"email": "nina@reset.example", "password": "Reset-spare-1"})
    assert old.status_code == 401
    fresh = client.post("/api/auth/login", json={"email": "nina@reset.example", "password": "Reset-spare-2"})
    assert fresh.status_code == 200, fresh.text


def test_register_stores_address_and_position(client):
    created = client.post(
        "/api/auth/register",
        json={
            "institute_name": "Lake Lab",
            "address": "12 Lake Road",
            "city": "Pune",
            "state": "Maharashtra",
            "display_name": "Asha Rao",
            "position": "Lab manager",
            "email": "asha@lake.example",
            "password": "Lake-spare-1",
        },
    )
    assert created.status_code == 200, created.text
    actor = created.json()["actor"]
    assert actor["display_name"] == "Asha Rao"
    assert actor["position"] == "Lab manager"
    assert actor["city"] == "Pune"


def test_bulk_needs_each_get_their_own_id(client):
    categories = client.get("/api/categories").json()
    created = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Two part scope",
            "original_brand": "Olympus",
            "original_model": "BX53",
            "serial_number": "NS-BULK-1",
            "listing_reason": "down",
            "note": "Two parts have failed.",
            "parts": [{"part_name": "Lamp"}, {"part_name": "Filter"}],
        },
    )
    assert created.status_code == 200, created.text
    needs = created.json()["needs"]
    assert len(needs) == 2
    assert needs[0]["id"] != needs[1]["id"]
    first = client.get(f"/api/matches/{needs[0]['id']}", headers=as_user(client, "meera@northshore.example"))
    second = client.get(f"/api/matches/{needs[1]['id']}", headers=as_user(client, "meera@northshore.example"))
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["part_name"] != second.json()["part_name"]


def test_faulty_part_cannot_be_sold_and_donate_has_no_price(client):
    categories = client.get("/api/categories").json()
    faulty = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(categories, serial_number="SR-FAULT-1", parts=[{"part_name": "Seal", "condition_code": "faulty", "offer_kind": "sell", "price_inr": 400}]),
    )
    assert faulty.status_code == 400
    donated = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(
            categories,
            serial_number="SR-DONATE-1",
            equipment_name="Donate pump",
            parts=[{"part_name": "Seal", "condition_code": "working", "offer_kind": "donate", "price_inr": 400}],
        ),
    )
    assert donated.status_code == 200, donated.text
    card = client.get(f"/api/equipment/{donated.json()['id']}", headers=as_user(client, "kabir@southridge.example")).json()
    assert card["parts"][0]["offer_kind"] == "donate"
    assert card["parts"][0]["price_inr"] is None


@pytest.mark.real_review
def test_missing_key_holds_a_listing_for_the_operator(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("ADMIN_EMAIL", "operator@spare.example")
    monkeypatch.setenv("ADMIN_PASSWORD", "Operator-check-1")
    db = SessionLocal()
    try:
        ensure_operator(db)
        db.commit()
    finally:
        db.close()
    categories = client.get("/api/categories").json()
    created = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(categories, serial_number="SR-HOLD-1", equipment_name="Held pump"),
    )
    assert created.status_code == 200, created.text
    assert created.json()["publication_status"] == "draft"
    hidden = client.get("/api/directory", headers=as_user(client, "meera@northshore.example")).json()
    assert all(card["equipment_name"] != "Held pump" for card in hidden)
    denied = client.post(
        f"/api/operator/listings/{created.json()['id']}/allow",
        headers=as_user(client, "kabir@southridge.example"),
        json={"reason": ""},
    )
    assert denied.status_code == 403
    signed = client.post("/api/auth/login", json={"email": "operator@spare.example", "password": "Operator-check-1"})
    assert signed.status_code == 200, signed.text
    allowed = client.post(f"/api/operator/listings/{created.json()['id']}/allow", headers=CSRF, json={"reason": "Lab instrument"})
    assert allowed.status_code == 200, allowed.text
    shown = client.get("/api/directory", headers=as_user(client, "meera@northshore.example")).json()
    assert any(card["equipment_name"] == "Held pump" for card in shown)
    removed = client.post(f"/api/operator/listings/{created.json()['id']}/remove", headers=CSRF, json={"reason": "Not a lab instrument"})
    assert removed.status_code == 200
    hidden_again = client.get("/api/directory", headers=as_user(client, "meera@northshore.example")).json()
    assert all(card["equipment_name"] != "Held pump" for card in hidden_again)


@pytest.mark.real_review
def test_model_hold_keeps_a_listing_out(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.review.review_listing",
        lambda **kwargs: {"verdict": "hold", "reason": "This is not a lab instrument."},
    )
    categories = client.get("/api/categories").json()
    created = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(categories, serial_number="SR-MODEL-1", equipment_name="Office chair"),
    )
    assert created.status_code == 200, created.text
    assert created.json()["publication_status"] == "draft"
    hidden = client.get("/api/directory", headers=as_user(client, "meera@northshore.example")).json()
    assert all(card["equipment_name"] != "Office chair" for card in hidden)


def test_request_returns_without_waiting_for_mail_and_close_out(client, monkeypatch):
    monkeypatch.setattr("app.mail.deliver_unsent", lambda db: (_ for _ in ()).throw(RuntimeError("mail waited")))
    categories = client.get("/api/categories").json()
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(categories, serial_number="SR-CLOSE-1", equipment_name="Close pump", parts=[{"part_name": "Close seal", "condition_code": "working", "offer_kind": "sell", "price_inr": 300}]),
    )
    assert listed.status_code == 200, listed.text
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Close pump",
            "original_brand": "Edwards",
            "original_model": "nXDS",
            "serial_number": "NS-CLOSE-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Close seal",
            "note": "The seal failed.",
        },
    )
    assert need.status_code == 200, need.text
    matches = client.get(f"/api/matches/{need.json()['id']}", headers=as_user(client, "meera@northshore.example")).json()
    target = next(item for item in matches["matches"] if item["equipment_id"] == listed.json()["id"])
    asked = client.post(
        f"/api/directory/{target['equipment_id']}/requests",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "own_equipment_id": need.json()["equipment_id"],
            "spare_part_name": "Close seal",
            "note": "The seal failed.",
            "need_id": need.json()["id"],
        },
    )
    assert asked.status_code == 200, asked.text
    assert asked.json()["id"]
    accepted = client.post(
        f"/api/inquiries/{asked.json()['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    assert accepted.status_code == 200, accepted.text
    board = client.get(f"/api/matches/{need.json()['id']}", headers=as_user(client, "meera@northshore.example")).json()
    card = next(item for item in board["matches"] if item["equipment_id"] == listed.json()["id"])
    assert card["request_status"] == "approved"
    assert card["contact"]
    chosen = client.post(f"/api/inquiries/{asked.json()['id']}/choose", headers=as_user(client, "meera@northshore.example"))
    assert chosen.status_code == 200, chosen.text
    handed = client.post(f"/api/inquiries/{asked.json()['id']}/handover", headers=as_user(client, "kabir@southridge.example"))
    assert handed.status_code == 200, handed.text
    again = client.post(f"/api/inquiries/{asked.json()['id']}/handover", headers=as_user(client, "kabir@southridge.example"))
    assert again.status_code == 403


def test_unconfirmed_handover_stays_unconfirmed_after_the_reminder(client):
    from datetime import timedelta

    from app.db import SessionLocal
    from app.logic import remind_unconfirmed
    from app.models import Inquiry, utcnow

    categories = client.get("/api/categories").json()
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(categories, serial_number="SR-REMIND-1", equipment_name="Remind pump", parts=[{"part_name": "Remind seal", "condition_code": "working", "offer_kind": "sell", "price_inr": 300}]),
    )
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Remind pump",
            "original_brand": "Edwards",
            "original_model": "nXDS",
            "serial_number": "NS-REMIND-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Remind seal",
            "note": "The seal failed.",
        },
    )
    asked = client.post(
        f"/api/directory/{listed.json()['id']}/requests",
        headers=as_user(client, "meera@northshore.example"),
        json={"own_equipment_id": need.json()["equipment_id"], "spare_part_name": "Remind seal", "note": "The seal failed.", "need_id": need.json()["id"]},
    )
    client.post(
        f"/api/inquiries/{asked.json()['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    db = SessionLocal()
    try:
        row = db.get(Inquiry, asked.json()["id"])
        row.decided_at = utcnow() - timedelta(days=4)
        db.commit()
        remind_unconfirmed(db)
        db.commit()
        row = db.get(Inquiry, asked.json()["id"])
        assert row.status == "approved"
    finally:
        db.close()
    view = client.get(f"/api/requests/{asked.json()['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert view["handover"] == "unconfirmed"
    assert view["status"] == "approved"


def test_choosing_one_accepted_request_closes_the_others(client):
    categories = client.get("/api/categories").json()
    first = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(categories, serial_number="SR-TWO-1", equipment_name="Twin close pump", original_model="CloseModel", parts=[{"part_name": "Twin seal", "condition_code": "working", "offer_kind": "sell", "price_inr": 200}]),
    )
    second = client.post(
        "/api/equipment",
        headers=as_user(client, "dev@southridge.example"),
        json=_listing(categories, serial_number="SR-TWO-2", equipment_name="South close two", original_model="CloseModel", parts=[{"part_name": "Twin seal", "condition_code": "working", "offer_kind": "donate"}]),
    )
    # Southridge may have only one manager. Use the seeded second institute listing plus a new northshore listing from another institute if needed.
    assert first.status_code == 200, first.text
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Twin close pump",
            "original_brand": "Edwards",
            "original_model": "CloseModel",
            "serial_number": "NS-TWO-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Twin seal",
            "note": "Need one seal.",
        },
    )
    assert need.status_code == 200, need.text
    # Create a second listing at a different institute by registering one.
    other = client.post(
        "/api/auth/register",
        json={"institute_name": "West Lab", "email": "west@close.example", "password": "West-spare-1"},
    )
    assert other.status_code == 200, other.text
    west = client.post(
        "/api/equipment",
        headers=CSRF,
        json=_listing(categories, serial_number="WL-TWO-1", equipment_name="Twin close pump", original_model="CloseModel", parts=[{"part_name": "Twin seal", "condition_code": "working", "offer_kind": "sell", "price_inr": 250}]),
    )
    assert west.status_code == 200, west.text
    client.post("/api/auth/login", json={"email": "meera@northshore.example", "password": DEMO_PASSWORD})
    board = client.get(f"/api/matches/{need.json()['id']}").json()
    ids = []
    for match in board["matches"]:
        asked = client.post(
            f"/api/directory/{match['equipment_id']}/requests",
            headers=CSRF,
            json={"own_equipment_id": need.json()["equipment_id"], "spare_part_name": "Twin seal", "note": "Need one seal.", "need_id": need.json()["id"]},
        )
        assert asked.status_code == 200, asked.text
        ids.append((asked.json()["id"], match["institution_name"]))
    for inquiry_id, owner in ids:
        if owner == "Southridge Technical Institute":
            client.post("/api/auth/login", json={"email": "kabir@southridge.example", "password": DEMO_PASSWORD})
        else:
            client.post("/api/auth/login", json={"email": "west@close.example", "password": "West-spare-1"})
        decided = client.post(f"/api/inquiries/{inquiry_id}/decide", headers=CSRF, json={"decision": "approved", "note": ""})
        assert decided.status_code == 200, decided.text
    client.post("/api/auth/login", json={"email": "meera@northshore.example", "password": DEMO_PASSWORD})
    chosen = client.post(f"/api/inquiries/{ids[0][0]}/choose", headers=CSRF)
    assert chosen.status_code == 200, chosen.text
    leftover = client.get(f"/api/requests/{ids[1][0]}").json()
    assert leftover["status"] == "closed"
    assert "another institute" in leftover["label"].lower()


def test_two_handovers_of_the_same_part_are_refused(client):
    categories = client.get("/api/categories").json()
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(
            categories,
            serial_number="SR-HAND-1",
            equipment_name="Handover pump",
            original_model="HandModel",
            parts=[{"part_name": "Hand seal", "condition_code": "working", "offer_kind": "sell", "price_inr": 180}],
        ),
    )
    assert listed.status_code == 200, listed.text
    first_need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Handover pump",
            "original_brand": "Edwards",
            "original_model": "HandModel",
            "serial_number": "NS-HAND-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Hand seal",
            "note": "Need the seal.",
        },
    )
    assert first_need.status_code == 200, first_need.text
    other = client.post(
        "/api/auth/register",
        json={"institute_name": "Hand Lab", "email": "hand@close.example", "password": "Hand-spare-1"},
    )
    assert other.status_code == 200, other.text
    second_need = client.post(
        "/api/needs",
        headers=CSRF,
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Handover pump",
            "original_brand": "Edwards",
            "original_model": "HandModel",
            "serial_number": "HL-HAND-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Hand seal",
            "note": "Need the same seal.",
        },
    )
    assert second_need.status_code == 200, second_need.text
    client.post("/api/auth/login", json={"email": "meera@northshore.example", "password": DEMO_PASSWORD})
    first_ask = client.post(
        f"/api/directory/{listed.json()['id']}/requests",
        headers=CSRF,
        json={
            "own_equipment_id": first_need.json()["equipment_id"],
            "spare_part_name": "Hand seal",
            "note": "Need the seal.",
            "need_id": first_need.json()["id"],
        },
    )
    assert first_ask.status_code == 200, first_ask.text
    client.post("/api/auth/login", json={"email": "hand@close.example", "password": "Hand-spare-1"})
    second_ask = client.post(
        f"/api/directory/{listed.json()['id']}/requests",
        headers=CSRF,
        json={
            "own_equipment_id": second_need.json()["equipment_id"],
            "spare_part_name": "Hand seal",
            "note": "Need the same seal.",
            "need_id": second_need.json()["id"],
        },
    )
    assert second_ask.status_code == 200, second_ask.text
    client.post("/api/auth/login", json={"email": "kabir@southridge.example", "password": DEMO_PASSWORD})
    for inquiry_id in (first_ask.json()["id"], second_ask.json()["id"]):
        decided = client.post(
            f"/api/inquiries/{inquiry_id}/decide",
            headers=CSRF,
            json={"decision": "approved", "note": ""},
        )
        assert decided.status_code == 200, decided.text
    handed = client.post(f"/api/inquiries/{first_ask.json()['id']}/handover", headers=CSRF)
    assert handed.status_code == 200, handed.text
    again = client.post(f"/api/inquiries/{second_ask.json()['id']}/handover", headers=CSRF)
    assert again.status_code == 403
