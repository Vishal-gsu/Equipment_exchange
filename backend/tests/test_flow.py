def actors(client):
    rows = client.get("/api/dev/actors").json()
    return {row["email"]: row for row in rows}


def as_user(client, email):
    return {"X-Actor-Id": str(actors(client)[email]["user_id"])}


def test_health(client):
    assert client.get("/api/health").json()["ok"] is True
    assert client.get("/api/ready").json()["ok"] is True


def test_no_duty_stays_on_the_explanation(client):
    response = client.get("/api/equipment", headers=as_user(client, "riya@northshore.example"))
    assert response.status_code == 403


def test_custodian_listing_waits_and_admin_listing_is_public(client):
    categories = client.get("/api/categories").json()
    category_id = categories[0]["id"]
    body = {
        "category_id": category_id,
        "equipment_name": "Spare pump",
        "original_brand": "Edwards",
        "original_model": "nXDS",
        "serial_number": "NS-PUMP-9",
        "operational_status": "down",
        "working_condition": "not_working",
        "parts": [{"part_name": "Seal", "condition_code": "working", "offered": True, "price_inr": 500}],
    }
    draft = client.post("/api/equipment", headers=as_user(client, "lata@northshore.example"), json=body)
    assert draft.status_code == 200
    assert draft.json()["publication_status"] == "draft"
    body["serial_number"] = "SR-PUMP-9"
    body["equipment_name"] = "South pump"
    approved = client.post("/api/equipment", headers=as_user(client, "kabir@southridge.example"), json=body)
    assert approved.json()["publication_status"] == "approved"
    hidden = client.get("/api/directory", headers=as_user(client, "dev@southridge.example")).json()
    assert all(card["serial_number"] == "" for card in hidden)
    assert all(card["pdf_id"] is None for card in hidden)
    assert any(card["equipment_name"] == "Raman spectrometer" for card in hidden)
    assert all(card["equipment_name"] != "South pump" for card in hidden)


def test_hierarchy_and_request_path(client):
    people = actors(client)
    nodal = as_user(client, "arun@northshore.example")
    denied = client.post(
        "/api/people/assign",
        headers=nodal,
        json={"user_id": people["riya@northshore.example"]["user_id"], "role_code": "NODAL"},
    )
    assert denied.status_code == 403
    named = client.post(
        "/api/people/assign",
        headers=nodal,
        json={"user_id": people["riya@northshore.example"]["user_id"], "role_code": "CUSTODIAN"},
    )
    assert named.status_code == 200
    client.post(
        "/api/people/withdraw",
        headers=nodal,
        json={"user_id": people["riya@northshore.example"]["user_id"], "role_code": "CUSTODIAN"},
    )

    directory = client.get("/api/directory", headers=as_user(client, "lata@northshore.example")).json()
    target = next(
        card
        for card in directory
        if card["equipment_name"] == "Upright microscope" and card["institution_name"] == "Southridge Technical Institute"
    )
    own = client.get("/api/equipment", headers=as_user(client, "lata@northshore.example")).json()["approved"]
    mine = next(card for card in own if card["equipment_name"] == "Raman spectrometer")
    created = client.post(
        f"/api/directory/{target['id']}/requests",
        headers=as_user(client, "lata@northshore.example"),
        json={"own_equipment_id": mine["id"], "spare_part_name": "Lamp", "note": "Our lamp has failed."},
    )
    assert created.status_code == 200
    assert created.json()["status"] == "institute"
    assert created.json()["code"].startswith("SR-")
    again = client.post(
        f"/api/directory/{target['id']}/requests",
        headers=as_user(client, "lata@northshore.example"),
        json={"own_equipment_id": mine["id"], "spare_part_name": "lamp", "note": "Asking twice."},
    )
    assert again.status_code == 400
    hidden = client.get("/api/approvals", headers=as_user(client, "kabir@southridge.example")).json()
    assert all(item["id"] != created.json()["id"] for item in hidden)

    sent = client.post(
        f"/api/inquiries/{created.json()['id']}/release",
        headers=as_user(client, "meera@northshore.example"),
        json={"send": True, "note": ""},
    )
    assert sent.status_code == 200
    waiting = client.get("/api/approvals", headers=as_user(client, "nisha@southridge.example")).json()
    row = next(item for item in waiting if item["id"] == created.json()["id"])
    assert row["label"] == "Waiting for your approval"
    assert row["serial_number"]
    bare = client.post(
        f"/api/inquiries/{created.json()['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "refused", "note": ""},
    )
    assert bare.status_code == 400
    accepted = client.post(
        f"/api/inquiries/{created.json()['id']}/decide",
        headers=as_user(client, "kabir@southridge.example"),
        json={"decision": "approved", "note": "You can collect the lamp."},
    )
    assert accepted.status_code == 200
    outgoing = client.get("/api/requests", headers=as_user(client, "lata@northshore.example")).json()
    row = next(item for item in outgoing if item["id"] == created.json()["id"])
    assert row["contact"]
    assert row["contact"][0]["kind"] == "nodal"
    assert row["serial_number"]


def test_duplicate_serial_is_refused(client):
    categories = client.get("/api/categories").json()
    body = {
        "category_id": categories[0]["id"],
        "equipment_name": "Duplicate pump",
        "original_brand": "Edwards",
        "original_model": "nXDS",
        "serial_number": "NS-DUP-1",
        "operational_status": "down",
        "working_condition": "not_working",
        "parts": [],
    }
    headers = as_user(client, "lata@northshore.example")
    assert client.post("/api/equipment", headers=headers, json=body).status_code == 200
    again = client.post("/api/equipment", headers=headers, json=body)
    assert again.status_code == 400
    assert "serial" in again.json()["detail"].lower()


def test_home_refusal_stays_inside_the_asking_institute(client):
    directory = client.get("/api/directory", headers=as_user(client, "lata@northshore.example")).json()
    target = next(
        card
        for card in directory
        if card["equipment_name"] == "Upright microscope" and card["institution_name"] == "Southridge Technical Institute"
    )
    own = client.get("/api/equipment", headers=as_user(client, "lata@northshore.example")).json()["approved"]
    mine = next(card for card in own if card["equipment_name"] == "Raman spectrometer")
    created = client.post(
        f"/api/directory/{target['id']}/requests",
        headers=as_user(client, "lata@northshore.example"),
        json={"own_equipment_id": mine["id"], "spare_part_name": "Mirror", "note": "The mirror is cracked."},
    )
    assert created.status_code == 200, created.text
    refused = client.post(
        f"/api/inquiries/{created.json()['id']}/release",
        headers=as_user(client, "meera@northshore.example"),
        json={"send": False, "note": "We will repair it here."},
    )
    assert refused.status_code == 200, refused.text
    south = client.get("/api/approvals", headers=as_user(client, "kabir@southridge.example")).json()
    assert all(item["id"] != created.json()["id"] for item in south)
    outgoing = client.get("/api/requests", headers=as_user(client, "lata@northshore.example")).json()
    row = next(item for item in outgoing if item["id"] == created.json()["id"])
    assert row["status"] == "home_refused"
