"""Catalog names, prices, and a model call that is stored instead of repeated."""

from test_flow import as_user


def _category(categories, name):
    return next(item["id"] for item in categories if item["name"] == name)


def test_offered_part_needs_a_price(client):
    categories = client.get("/api/categories").json()
    response = client.post(
        "/api/equipment",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": _category(categories, "Spectroscopy"),
            "equipment_name": "Price bench",
            "original_brand": "Local",
            "original_model": "PB-1",
            "serial_number": "NS-PRICE-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Board", "condition_code": "working", "offered": True}],
        },
    )
    assert response.status_code == 400
    assert "price" in response.json()["detail"].lower()


def test_same_instrument_matches_when_the_brand_differs(client):
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Spectroscopy")
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Shared chromatograph",
            "original_brand": "Alpha",
            "original_model": "A-1",
            "serial_number": "NS-CAT-1",
            "operational_status": "operational",
            "working_condition": "partially_working",
            "part_name": "Injector",
            "note": "The injector failed.",
            "notify": False,
        },
    )
    assert need.status_code == 200, need.text
    decoy = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Other chromatograph",
            "original_brand": "Alpha",
            "original_model": "A-1",
            "serial_number": "SR-CAT-DECOY",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Injector", "condition_code": "working", "offered": True, "price_inr": 800}],
        },
    )
    assert decoy.status_code == 200, decoy.text
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Shared chromatograph",
            "original_brand": "Beta",
            "original_model": "B-9",
            "serial_number": "SR-CAT-MATCH",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Injector", "condition_code": "working", "offered": True, "price_inr": 900}],
        },
    )
    assert listed.status_code == 200, listed.text
    profile = client.get("/api/profile", headers=as_user(client, "meera@northshore.example")).json()
    saved = next(item for item in profile["needs"] if item["part_name"] == "Injector" and item["equipment_name"] == "Shared chromatograph")
    assert [item["equipment_id"] for item in saved["matches"]] == [listed.json()["id"]]
    assert saved["matches"][0]["source"] == "exact"
    assert saved["matches"][0]["original_brand"] == "Beta"
    assert saved["matches"][0]["original_model"] == "B-9"
    assert "component make" in saved["matches"][0]["missing_fields"]
    possible_ids = [item["equipment_id"] for item in saved["possible_matches"]]
    assert decoy.json()["id"] in possible_ids
    assert listed.json()["id"] not in possible_ids
    possible = next(item for item in saved["possible_matches"] if item["equipment_id"] == decoy.json()["id"])
    assert possible["source"] == "possible"
    assert possible["match_label"] == "Possible match"
    assert possible["needs_technical_check"] is True
    assert possible["original_brand"] == "Alpha"
    assert possible["original_model"] == "A-1"
    notices = client.get("/api/notifications", headers=as_user(client, "meera@northshore.example")).json()
    match = next(item for item in notices["items"] if item["kind"] == "match_exact" and item["href"] == f"/directory/{listed.json()['id']}")
    opened = client.post(f"/api/notifications/{match['id']}/read", headers=as_user(client, "meera@northshore.example"))
    assert opened.status_code == 200
    assert opened.json()["href"] == f"/directory/{listed.json()['id']}"


def test_unknown_instrument_is_asked_once(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    calls = {"n": 0}

    def fake(_system, _user):
        calls["n"] += 1
        return {"name": "Desktop diffractometer", "parts": ["X-ray tube", "Detector"]}

    monkeypatch.setattr("app.llm.complete_json", fake)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Diffraction")
    headers = as_user(client, "meera@northshore.example")
    first = client.post("/api/catalog/suggest", headers=headers, json={"category_id": category_id, "name": "desktop diffractometer"})
    assert first.status_code == 200, first.text
    assert first.json()["called"] is True
    assert [part["part_name"] for part in first.json()["parts"]] == ["Detector", "X-ray tube"]
    second = client.post("/api/catalog/suggest", headers=headers, json={"category_id": category_id, "name": "Desktop diffractometer"})
    assert second.status_code == 200, second.text
    assert second.json()["called"] is False
    assert second.json()["id"] == first.json()["id"]
    assert calls["n"] == 1


def test_suggestion_does_not_create_a_request(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.llm.complete_json",
        lambda _system, _user: {"allow": True, "reason": "Allowed.", "parts": ["Bearing"], "need_ids": []},
    )
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Vacuum and cryogenics")
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Held pump",
            "original_brand": "Edwards",
            "original_model": "nXDS",
            "serial_number": "NS-SUG-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Bearing",
            "note": "The bearing failed.",
            "notify": True,
        },
    )
    assert need.status_code == 200, need.text
    assert need.json()["matches"] == []
    monkeypatch.setattr("app.llm.complete_json", lambda _system, _user: {"need_ids": [need.json()["id"]]})
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json={
            "category_id": category_id,
            "equipment_name": "Spare turbo",
            "original_brand": "Pfeiffer",
            "original_model": "HiPace",
            "serial_number": "SR-SUG-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Bearing", "condition_code": "working", "offered": True, "price_inr": 700}],
        },
    )
    assert listed.status_code == 200, listed.text
    notices = client.get("/api/notices", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["equipment_id"] != listed.json()["id"] for item in notices)
    inbox = client.get("/api/notifications", headers=as_user(client, "meera@northshore.example")).json()
    assert any(item["kind"] == "match_suggested" and item["href"] == f"/directory/{listed.json()['id']}" for item in inbox["items"])
    requests = client.get("/api/requests", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["spare_part_name"] != "Bearing" for item in requests)


def test_suggest_without_a_key_does_not_call_out(client, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    def fail(_system, _user):
        raise AssertionError("The model was called.")

    monkeypatch.setattr("app.llm.complete_json", fail)
    categories = client.get("/api/categories").json()
    response = client.post(
        "/api/catalog/suggest",
        headers=as_user(client, "meera@northshore.example"),
        json={"category_id": _category(categories, "Diffraction"), "name": "Unlisted diffractometer"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["configured"] is False
    assert response.json()["called"] is False
    assert response.json()["id"] is None


def test_catalog_lookup_finds_a_known_instrument_without_the_model(client, monkeypatch):
    def fail(_system, _user):
        raise AssertionError("The model was called.")

    monkeypatch.setattr("app.llm.complete_json", fail)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Spectroscopy")
    headers = as_user(client, "meera@northshore.example")
    found = client.get(f"/api/catalog/lookup?category_id={category_id}&name=HPLC system", headers=headers)
    assert found.status_code == 200, found.text
    body = found.json()
    assert body["exact"]["name"] == "HPLC system"
    assert "Pump seal" in [part["part_name"] for part in body["exact"]["parts"]]
    missing = client.get(f"/api/catalog/lookup?category_id={category_id}&name=tv remote", headers=headers)
    assert missing.status_code == 200, missing.text
    assert missing.json()["exact"] is None
    assert missing.json()["matches"] == []


def test_prepare_uses_catalog_parts_without_the_model(client, monkeypatch):
    def fail(_system, _user):
        raise AssertionError("The model was called.")

    monkeypatch.setattr("app.llm.complete_json", fail)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Spectroscopy")
    headers = as_user(client, "meera@northshore.example")
    names = client.get(f"/api/catalog/names?category_id={category_id}", headers=headers)
    assert names.status_code == 200, names.text
    assert any(item["name"] == "HPLC system" for item in names.json())
    prepared = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "HPLC system", "brand": "Agilent", "model": "1260"},
    )
    assert prepared.status_code == 200, prepared.text
    body = prepared.json()
    assert body["allowed"] is True
    assert body["known"] is True
    assert body["called"] is False
    assert "Pump seal" in [part["part_name"] for part in body["instrument"]["parts"]]


def test_prepare_refuses_a_new_name_in_one_call(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    calls = {"n": 0}

    def fake(_system, user):
        calls["n"] += 1
        assert "tv remote" in user.lower()
        assert "2342" not in user
        return {"allow": False, "reason": "A TV remote is not a lab instrument.", "parts": []}

    monkeypatch.setattr("app.llm.complete_json", fake)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Other scientific R and D")
    headers = as_user(client, "meera@northshore.example")
    first = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "tv remote", "brand": "Samsung", "model": "TV"},
    )
    assert first.status_code == 200, first.text
    assert first.json()["allowed"] is False
    assert first.json()["called"] is True
    second = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "TV remote", "brand": "Samsung", "model": "TV"},
    )
    assert second.status_code == 200, second.text
    assert second.json()["allowed"] is False
    assert second.json()["called"] is False
    assert calls["n"] == 1
    blocked = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json={
            "category_id": category_id,
            "equipment_name": "tv remote",
            "original_brand": "Samsung",
            "original_model": "TV",
            "serial_number": "SR-REMOTE-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [{"part_name": "Battery", "condition_code": "working", "offered": True, "price_inr": 200}],
        },
    )
    assert blocked.status_code == 400
    names = client.get(f"/api/catalog/names?category_id={category_id}", headers=headers).json()
    assert all(item["name"].lower() != "tv remote" for item in names)


def test_prepare_keeps_parts_for_an_allowed_new_instrument(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    calls = {"n": 0}

    def fake(_system, _user):
        calls["n"] += 1
        return {"allow": True, "reason": "Lab diffractometer.", "parts": ["X-ray tube", "Detector"]}

    monkeypatch.setattr("app.llm.complete_json", fake)
    categories = client.get("/api/categories").json()
    category_id = _category(categories, "Diffraction")
    headers = as_user(client, "meera@northshore.example")
    first = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "Benchtop diffractometer", "brand": "Local", "model": "BD-1"},
    )
    assert first.status_code == 200, first.text
    assert first.json()["allowed"] is True
    assert first.json()["known"] is False
    assert first.json()["called"] is True
    assert [part["part_name"] for part in first.json()["instrument"]["parts"]] == ["Detector", "X-ray tube"]
    second = client.post(
        "/api/catalog/prepare",
        headers=headers,
        json={"category_id": category_id, "name": "Benchtop diffractometer", "brand": "Local", "model": "BD-1"},
    )
    assert second.status_code == 200, second.text
    assert second.json()["known"] is True
    assert second.json()["called"] is False
    assert calls["n"] == 1


def test_color_lab_stays_off_unless_development_asks_for_it(client, monkeypatch):
    monkeypatch.setenv("COLOR_LAB", "true")
    monkeypatch.setenv("APP_ENV", "development")
    assert client.get("/api/dev/ui").json() == {"color_lab": True}
    monkeypatch.setenv("APP_ENV", "production")
    assert client.get("/api/dev/ui").json() == {"color_lab": False}
