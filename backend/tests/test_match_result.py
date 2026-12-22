from test_flow import as_user


def test_buy_says_available_or_not_and_notifies(client):
    categories = client.get("/api/categories").json()
    microscopy = next(item["id"] for item in categories if item["name"] == "Microscopy")
    found = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": microscopy,
            "equipment_name": "Upright microscope",
            "original_brand": "Olympus",
            "original_model": "BX53",
            "serial_number": "NS-MATCH-LAMP",
            "operational_status": "operational",
            "working_condition": "partially_working",
            "part_name": "Lamp",
            "note": "The lamp failed.",
            "notify": True,
        },
    )
    assert found.status_code == 200, found.text
    assert found.json()["available"] is True
    assert found.json()["matches"]
    notices = client.get("/api/notifications", headers=as_user(client, "meera@northshore.example")).json()["items"]
    assert any(item["title"] == "Available" and item["href"] == f"/match/{found.json()['id']}" for item in notices)

    missing = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Held chromatograph",
            "original_brand": "NeedBrand",
            "original_model": "NB-9",
            "serial_number": "NS-MATCH-NONE",
            "operational_status": "operational",
            "working_condition": "partially_working",
            "part_name": "Demo collar",
            "note": "The collar cracked.",
            "notify": True,
        },
    )
    assert missing.status_code == 200, missing.text
    assert missing.json()["available"] is False
    assert missing.json()["matches"] == []
    notices = client.get("/api/notifications", headers=as_user(client, "meera@northshore.example")).json()["items"]
    assert any(item["title"] == "Not available" and item["href"] == f"/match/{missing.json()['id']}" for item in notices)


def test_listing_shows_open_asks_or_says_none(client):
    categories = client.get("/api/categories").json()
    need = client.post(
        "/api/needs",
        headers=as_user(client, "kabir@southridge.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Held chromatograph",
            "original_brand": "NeedBrand",
            "original_model": "NB-9",
            "serial_number": "SR-MATCH-ASK",
            "operational_status": "operational",
            "working_condition": "partially_working",
            "part_name": "Demo collar",
            "note": "The collar cracked.",
            "notify": False,
        },
    )
    assert need.status_code == 200, need.text
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Held chromatograph",
            "original_brand": "NeedBrand",
            "original_model": "NB-9",
            "serial_number": "NS-MATCH-ASK",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Demo collar", "condition_code": "working", "offered": True, "price_inr": 500}],
        },
    )
    assert listed.status_code == 200, listed.text
    report = client.get(
        f"/api/equipment/{listed.json()['id']}/asks",
        headers=as_user(client, "meera@northshore.example"),
    )
    assert report.status_code == 200, report.text
    body = report.json()
    assert body["available"] is True
    assert any(ask["part_name"] == "Demo collar" for ask in body["asks"])
    assert "SR-MATCH-ASK" not in report.text
    notices = client.get("/api/notifications", headers=as_user(client, "meera@northshore.example")).json()["items"]
    assert any(item["href"] == f"/sell/result/{listed.json()['id']}" for item in notices)

    quiet = client.post(
        "/api/equipment",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Held chromatograph",
            "original_brand": "NeedBrand",
            "original_model": "NB-9",
            "serial_number": "NS-MATCH-QUIET",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Unused collar", "condition_code": "working", "offered": True, "price_inr": 500}],
        },
    )
    assert quiet.status_code == 200, quiet.text
    empty = client.get(
        f"/api/equipment/{quiet.json()['id']}/asks",
        headers=as_user(client, "meera@northshore.example"),
    ).json()
    assert empty["available"] is False
    assert empty["asks"] == []
