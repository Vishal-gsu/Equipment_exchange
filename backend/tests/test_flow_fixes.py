"""Match KPIs, buy instrument check, and ID card storage."""

from io import BytesIO

from test_flow import as_user

PNG = (
    b"\x89PNG\r\n\x1a\n"
    b"\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x00\x03\x00\x01\x00\x05\xfe\xd4\xef"
    b"\x00\x00\x00\x00IEND\xaeB`\x82"
)


def test_match_board_counts_institutes_and_requests(client):
    board = client.get("/api/matches", headers=as_user(client, "meera@northshore.example")).json()
    assert board
    need = board[0]
    assert "institute_count" in need
    assert "request_sent" in need
    assert "request_accepted" in need
    assert "requests" in need
    assert need["institute_count"] >= 0
    assert need["request_sent"] == len(need["requests"])
    one = client.get(f"/api/matches/{need['id']}", headers=as_user(client, "meera@northshore.example")).json()
    assert one["request_sent"] == need["request_sent"]
    payload = str(one.get("requests"))
    assert "serial_number" not in payload
    assert "own_serial" not in payload


def test_buy_refuses_an_instrument_the_catalog_already_denied(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    calls = {"n": 0}

    def fake(_system, user):
        calls["n"] += 1
        assert "pocket television remote" in user.lower()
        assert "NS-BUY-REMOTE" not in user
        return {"allow": False, "reason": "A TV remote is not a lab instrument.", "parts": []}

    monkeypatch.setattr("app.llm.complete_json", fake)
    categories = client.get("/api/categories").json()
    category_id = next(item["id"] for item in categories if item["name"] == "Other scientific R and D")
    headers = as_user(client, "meera@northshore.example")
    refused = client.post(
        "/api/needs",
        headers=headers,
        json={
            "category_id": category_id,
            "equipment_name": "pocket television remote",
            "original_brand": "Samsung",
            "original_model": "TV",
            "serial_number": "NS-BUY-REMOTE",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Battery",
            "note": "The remote does not switch the instrument on.",
        },
    )
    assert refused.status_code == 400, refused.text
    assert "not a lab instrument" in refused.json()["detail"].lower() or "not listed" in refused.json()["detail"].lower()
    assert calls["n"] == 1
    again = client.post(
        "/api/needs",
        headers=headers,
        json={
            "category_id": category_id,
            "equipment_name": "Pocket television remote",
            "original_brand": "Samsung",
            "original_model": "TV",
            "serial_number": "NS-BUY-REMOTE-2",
            "operational_status": "down",
            "working_condition": "not_working",
            "part_name": "Battery",
            "note": "The remote does not switch the instrument on.",
        },
    )
    assert again.status_code == 400, again.text
    assert calls["n"] == 1


def test_id_card_is_stored_with_the_account(client):
    headers = as_user(client, "meera@northshore.example")
    missing = client.get("/api/me/id-card", headers=headers)
    assert missing.status_code == 404
    saved = client.post(
        "/api/me/id-card",
        headers=headers,
        files={"upload": ("staff-card.png", BytesIO(PNG), "image/png")},
    )
    assert saved.status_code == 200, saved.text
    me = client.get("/api/me", headers=headers).json()
    assert me["actor"]["has_id_card"] is True
    opened = client.get("/api/me/id-card", headers=headers)
    assert opened.status_code == 200
    assert opened.headers["content-type"].startswith("image/png")
    other = client.get("/api/me/id-card", headers=as_user(client, "kabir@southridge.example"))
    assert other.status_code == 404
