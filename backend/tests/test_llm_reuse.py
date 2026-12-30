"""LLM call log, catalog reuse, and listing-review fingerprints."""

import pytest
from sqlalchemy import select

from app.db import SessionLocal
from app.models import LlmCall
from app.review import listing_fingerprint
from test_flow import as_user


def _category(categories, name):
    return next(item["id"] for item in categories if item["name"] == name)


def _calls(*, purpose=None, key_contains=None):
    db = SessionLocal()
    try:
        rows = list(db.scalars(select(LlmCall).order_by(LlmCall.id)).all())
    finally:
        db.close()
    if purpose:
        rows = [row for row in rows if row.purpose == purpose]
    if key_contains:
        rows = [row for row in rows if key_contains in row.input_key]
    return rows


def _assert_no_private(rows, *needles):
    blob = " ".join(f"{row.purpose} {row.input_key} {row.model}" for row in rows)
    for needle in needles:
        assert needle not in blob


def test_fingerprint_ignores_serial_and_uses_public_fields():
    first = listing_fingerprint(
        category="Spectroscopy",
        name="HPLC system",
        brand="Agilent",
        model="1260",
        parts=["Pump seal"],
        photo=False,
    )
    same = listing_fingerprint(
        category="Spectroscopy",
        name="HPLC system",
        brand="Agilent",
        model="1260",
        parts=["Pump seal"],
        photo=False,
    )
    changed = listing_fingerprint(
        category="Spectroscopy",
        name="HPLC system",
        brand="Shimadzu",
        model="1260",
        parts=["Pump seal"],
        photo=False,
    )
    assert first == same
    assert first != changed
    assert "NS-SECRET" not in first


def test_known_prepare_logs_reuse_and_skips_the_model(client, monkeypatch):
    def fail(_system, _user):
        raise AssertionError("The model was called.")

    monkeypatch.setattr("app.llm.complete_json", fail)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Spectroscopy")
    prepared = client.post(
        "/api/catalog/prepare",
        headers=as_user(client, "meera@northshore.example"),
        json={"category_id": category_id, "name": "HPLC system", "brand": "Agilent", "model": "1260"},
    )
    assert prepared.status_code == 200, prepared.text
    assert prepared.json()["called"] is False
    rows = _calls(purpose="catalog_prepare", key_contains="hplc system")
    assert rows
    assert rows[-1].reused is True
    _assert_no_private(rows, "NS-", "980000")


def test_unknown_prepare_is_logged_once_then_reused(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    calls = {"n": 0}

    def fake(_system, user):
        calls["n"] += 1
        assert "LL-SECRET-1" not in user
        assert "9800001111" not in user
        return {"allow": True, "reason": "Lab diffractometer.", "parts": ["X-ray tube"]}

    monkeypatch.setattr("app.llm.complete_json", fake)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Diffraction")
    headers = as_user(client, "meera@northshore.example")
    first = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "Logged diffractometer", "brand": "Local", "model": "LD-1"},
    )
    assert first.status_code == 200, first.text
    assert first.json()["called"] is True
    second = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "Logged diffractometer", "brand": "Local", "model": "LD-1"},
    )
    assert second.json()["called"] is False
    assert calls["n"] == 1
    rows = _calls(purpose="catalog_prepare", key_contains="logged diffractometer")
    assert [row.reused for row in rows] == [False, True]
    _assert_no_private(rows, "LL-SECRET-1", "9800001111")


def test_denied_name_is_reused_from_the_stored_decision(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    calls = {"n": 0}

    def fake(_system, _user):
        calls["n"] += 1
        return {"allow": False, "reason": "A TV remote is not a lab instrument.", "parts": []}

    monkeypatch.setattr("app.llm.complete_json", fake)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Other scientific R and D")
    headers = as_user(client, "meera@northshore.example")
    first = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "logged tv remote", "brand": "Samsung", "model": "TV"},
    )
    assert first.json()["allowed"] is False
    second = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "Logged TV remote", "brand": "Samsung", "model": "TV"},
    )
    assert second.json()["called"] is False
    assert calls["n"] == 1
    rows = _calls(purpose="catalog_prepare", key_contains="logged tv remote")
    assert [row.reused for row in rows] == [False, True]


def test_catalog_lookup_does_not_call_the_model(client, monkeypatch):
    def fail(_system, _user):
        raise AssertionError("The model was called.")

    monkeypatch.setattr("app.llm.complete_json", fail)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Spectroscopy")
    headers = as_user(client, "meera@northshore.example")
    before = len(_calls())
    typed = client.get(f"/api/catalog?category_id={category_id}&q=HP", headers=headers)
    lookup = client.get(f"/api/catalog/lookup?category_id={category_id}&name=HPLC", headers=headers)
    assert typed.status_code == 200
    assert lookup.status_code == 200
    assert len(_calls()) == before


@pytest.mark.real_review
def test_review_reuses_an_unchanged_listing_fingerprint(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    calls = {"n": 0}

    def fake(_system, user):
        calls["n"] += 1
        assert "SR-FINGER-1" not in user
        assert "980000" not in user
        return {"verdict": "hold", "reason": "Needs a closer look."}

    monkeypatch.setattr("app.llm.complete_json", fake)
    categories = client.get("/api/categories").json()
    payload = {
        "category_id": _category(categories, "Other scientific R and D"),
        "equipment_name": "Fingerprint scanner bench",
        "original_brand": "Local",
        "original_model": "FS-1",
        "serial_number": "SR-FINGER-1",
        "operational_status": "down",
        "working_condition": "not_working",
        "parts": [{"part_name": "Lamp", "condition_code": "working", "offered": True, "price_inr": 200}],
    }
    headers = as_user(client, "kabir@southridge.example")
    created = client.post("/api/equipment", headers=headers, json=payload)
    assert created.status_code == 200, created.text
    assert created.json()["publication_status"] == "draft"
    assert calls["n"] == 1
    again = client.patch(f"/api/equipment/{created.json()['id']}", headers=headers, json=payload)
    assert again.status_code == 200, again.text
    assert calls["n"] == 1
    rows = _calls(purpose="listing_review", key_contains=f"review|{created.json()['id']}|")
    assert any(row.reused is False for row in rows)
    assert any(row.reused is True for row in rows)
    _assert_no_private(rows, "SR-FINGER-1")
    payload["original_brand"] = "Other"
    changed = client.patch(f"/api/equipment/{created.json()['id']}", headers=headers, json=payload)
    assert changed.status_code == 200, changed.text
    assert calls["n"] == 2


def test_match_suggestion_reuse_is_logged(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    calls = {"n": 0}

    def fake(_system, user):
        calls["n"] += 1
        assert "NS-SUG-LOG" not in user
        assert "SR-SUG-LOG" not in user
        return {"allow": True, "reason": "Allowed.", "parts": ["Logged bearing"], "need_ids": []}

    monkeypatch.setattr("app.llm.complete_json", fake)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Vacuum and cryogenics")
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Logged held pump",
            "original_brand": "Edwards",
            "original_model": "nXDS",
            "serial_number": "NS-SUG-LOG",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Logged bearing",
            "note": "The bearing failed.",
            "notify": False,
        },
    )
    assert need.status_code == 200, need.text
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Logged spare turbo",
            "original_brand": "Pfeiffer",
            "original_model": "HiPace",
            "serial_number": "SR-SUG-LOG",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Logged bearing", "condition_code": "working", "offered": True, "price_inr": 700}],
        },
    )
    assert listed.status_code == 200, listed.text
    first_calls = calls["n"]
    assert first_calls >= 1
    updated = client.patch(
        f"/api/equipment/{listed.json()['id']}",
        headers=as_user(client, "kabir@southridge.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Logged spare turbo",
            "original_brand": "Pfeiffer",
            "original_model": "HiPace",
            "serial_number": "SR-SUG-LOG",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Logged bearing", "condition_code": "working", "offered": True, "price_inr": 700}],
        },
    )
    assert updated.status_code == 200, updated.text
    assert calls["n"] == first_calls
    rows = _calls(purpose="match_suggestion")
    assert any(row.reused is False for row in rows)
    assert any(row.reused is True for row in rows)
    _assert_no_private(rows, "NS-SUG-LOG", "SR-SUG-LOG")
