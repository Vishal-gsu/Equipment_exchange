"""Required declarations at register, sell, and buy."""

import pytest

from app.db import SessionLocal
from app.models import Declaration
from app.seed import DEMO_PASSWORD
from test_flow import as_user


pytestmark = pytest.mark.raw_declarations


def _rows(user_id: int) -> list[Declaration]:
    db = SessionLocal()
    try:
        return list(db.query(Declaration).filter(Declaration.user_id == user_id).all())
    finally:
        db.close()


def test_register_requires_unchecked_declarations(client):
    refused = client.post(
        "/api/auth/register",
        json={
            "institute_name": "Bare Lab",
            "email": "bare@bare.example",
            "password": "Bare-spare-1",
        },
    )
    assert refused.status_code == 400, refused.text
    accepted = client.post(
        "/api/auth/register",
        json={
            "institute_name": "Declared Lab",
            "email": "asha@declared.example",
            "password": "Declared-spare-1",
            "authority_declaration": True,
            "terms_accepted": True,
        },
    )
    assert accepted.status_code == 200, accepted.text
    user_id = accepted.json()["actor"]["user_id"]
    rows = _rows(user_id)
    actions = {row.action for row in rows}
    assert actions == {"register_authority", "register_terms"}
    assert all(row.version == "draft-2026-12" for row in rows)
    assert all(row.accepted_at is not None for row in rows)
    assert all(row.user_id == user_id for row in rows)


def test_sell_and_buy_store_declaration_rows(client):
    categories = client.get("/api/categories").json()
    headers = as_user(client, "kabir@southridge.example")
    sell_body = {
        "category_id": categories[0]["id"],
        "equipment_name": "Declared pump",
        "original_brand": "Edwards",
        "original_model": "nXDS",
        "serial_number": "SR-DECL-1",
        "operational_status": "down",
        "working_condition": "not_working",
        "parts": [{"part_name": "Seal", "condition_code": "working", "offered": True, "price_inr": 500}],
    }
    refused_sell = client.post("/api/equipment", headers=headers, json=sell_body)
    assert refused_sell.status_code == 400, refused_sell.text
    sold = client.post("/api/equipment", headers=headers, json={**sell_body, "declaration": True})
    assert sold.status_code == 200, sold.text
    buy_body = {
        "category_id": categories[0]["id"],
        "equipment_name": "Declared microscope",
        "original_brand": "Olympus",
        "original_model": "BX53",
        "serial_number": "SR-DECL-2",
        "operational_status": "down",
        "working_condition": "not_working",
        "part_name": "Lamp",
        "note": "The lamp failed.",
        "notify": False,
    }
    refused_buy = client.post("/api/needs", headers=headers, json=buy_body)
    assert refused_buy.status_code == 400, refused_buy.text
    bought = client.post("/api/needs", headers=headers, json={**buy_body, "declaration": True})
    assert bought.status_code == 200, bought.text
    people = client.get("/api/dev/actors").json()
    user_id = next(row["user_id"] for row in people if row["email"] == "kabir@southridge.example")
    rows = _rows(user_id)
    sell = next(row for row in rows if row.action == "sell" and row.equipment_id == sold.json()["id"])
    buy = next(row for row in rows if row.action == "buy" and row.need_id == bought.json()["id"])
    assert sell.version == "draft-2026-12"
    assert buy.version == "draft-2026-12"
    assert sell.accepted_at is not None
    assert buy.accepted_at is not None
    assert sell.user_id == user_id
    assert buy.user_id == user_id


def test_login_does_not_need_a_new_declaration(client):
    signed = client.post(
        "/api/auth/login",
        json={"email": "riya@northshore.example", "password": DEMO_PASSWORD},
    )
    assert signed.status_code == 200, signed.text
