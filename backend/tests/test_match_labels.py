"""Exact matches, possible cross-equipment matches, and split request counts."""

from test_flow import as_user
from test_review_plan import CSRF, _listing


def test_same_spare_on_another_instrument_is_a_possible_match(client):
    categories = client.get("/api/categories").json()
    category_id = categories[0]["id"]
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(
            categories,
            serial_number="SR-POSS-1",
            equipment_name="Possible pump",
            original_brand="Edwards",
            original_model="XDS-possible",
            parts=[{"part_name": "Cross seal", "condition_code": "working", "offer_kind": "sell", "price_inr": 410}],
        ),
    )
    assert listed.status_code == 200, listed.text
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Held possible scope",
            "original_brand": "Olympus",
            "original_model": "BX-possible",
            "serial_number": "NS-POSS-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Cross seal",
            "note": "The seal failed.",
        },
    )
    assert need.status_code == 200, need.text
    body = need.json()
    assert body["available"] is False
    assert body["matches"] == []
    possible = next(item for item in body["possible_matches"] if item["equipment_id"] == listed.json()["id"])
    assert possible["source"] == "possible"
    assert possible["source"] != "exact"
    assert possible["match_label"] == "Possible match"
    assert possible["needs_technical_check"] is True
    assert possible["original_brand"] == "Edwards"
    assert possible["original_model"] == "XDS-possible"
    assert possible["missing_fields"] == [
        "component make",
        "component model",
        "OEM part number",
        "specs",
        "quantity",
    ]
    assert "serial_number" not in possible
    board = client.get(f"/api/matches/{body['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert board["match_count"] == 0
    assert board["possible_count"] >= 1
    assert all(item["source"] != "exact" for item in board["possible_matches"])
    asked = client.post(
        f"/api/directory/{listed.json()['id']}/requests",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "own_equipment_id": body["equipment_id"],
            "spare_part_name": "Cross seal",
            "note": "The seal failed.",
            "need_id": body["id"],
        },
    )
    assert asked.status_code == 200, asked.text
    assert asked.json()["status"] == "requested"


def test_request_counts_keep_chosen_and_handover_apart_from_accepted(client):
    categories = client.get("/api/categories").json()
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(
            categories,
            serial_number="SR-COUNT-1",
            equipment_name="Count pump",
            original_model="CountModel",
            parts=[{"part_name": "Count seal", "condition_code": "working", "offer_kind": "sell", "price_inr": 220}],
        ),
    )
    assert listed.status_code == 200, listed.text
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Count pump",
            "original_brand": "Edwards",
            "original_model": "CountModel",
            "serial_number": "NS-COUNT-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Count seal",
            "note": "Need the seal.",
        },
    )
    assert need.status_code == 200, need.text
    asked = client.post(
        f"/api/directory/{listed.json()['id']}/requests",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "own_equipment_id": need.json()["equipment_id"],
            "spare_part_name": "Count seal",
            "note": "Need the seal.",
            "need_id": need.json()["id"],
        },
    )
    assert asked.status_code == 200, asked.text
    waiting = client.get("/api/admin/summary", headers=as_user(client, "meera@northshore.example")).json()["institute"]["requests_sent"]
    assert waiting["requested"] >= 1
    assert waiting["waiting"] >= 1
    accepted = client.post(
        f"/api/inquiries/{asked.json()['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": ""},
    )
    assert accepted.status_code == 200, accepted.text
    after_accept = client.get("/api/admin/summary", headers=as_user(client, "meera@northshore.example")).json()["institute"]["requests_sent"]
    assert after_accept["accepted"] >= 1
    assert after_accept["chosen"] == waiting["chosen"]
    assert after_accept["handed_over"] == waiting["handed_over"]
    chosen = client.post(
        f"/api/inquiries/{asked.json()['id']}/choose",
        headers=as_user(client, "meera@northshore.example"),
    )
    assert chosen.status_code == 200, chosen.text
    after_choose = client.get("/api/admin/summary", headers=as_user(client, "meera@northshore.example")).json()["institute"]["requests_sent"]
    assert after_choose["chosen"] >= 1
    assert after_choose["accepted"] == after_accept["accepted"] - 1
    handed = client.post(
        f"/api/inquiries/{asked.json()['id']}/handover",
        headers=as_user(client, "kabir@southridge.example"),
    )
    assert handed.status_code == 200, handed.text
    after_hand = client.get("/api/admin/summary", headers=as_user(client, "meera@northshore.example")).json()
    sent = after_hand["institute"]["requests_sent"]
    assert sent["handed_over"] >= 1
    assert sent["chosen"] == after_choose["chosen"] - 1
    assert sent["accepted"] == after_choose["accepted"]
    assert sent["expired"] >= 0
    assert after_hand["exchange"]["requests_handed_over"] >= 1
    view = client.get(f"/api/requests/{asked.json()['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert view["status"] == "handed_over"
    assert view["label"] == "Part handed over"
