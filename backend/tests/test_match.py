"""Name search, the model rank, and PDF text."""

from test_flow import as_user

from app.pdftext import read_pdf, text_pdf


def test_text_pdf_is_read_without_ocr():
    raw = text_pdf("Pump seal and detector for the HPLC system")
    assert "Pump seal" in read_pdf(raw)


def test_a_short_page_asks_the_ocr_model(monkeypatch):
    monkeypatch.setattr("app.pdftext._ocr_pdf_pages", lambda _raw, _indexes: "x-ray tube")
    assert "x-ray tube" in read_pdf(text_pdf(" "))


def test_catalog_table_runs_from_category_to_spare(client):
    rows = client.get("/api/catalog/table", headers=as_user(client, "meera@northshore.example")).json()
    powder = next(row for row in rows if row["equipment"] == "Powder XRD")
    assert powder["category"] == "Diffraction"
    assert "X-ray tube" in [part["part_name"] for part in powder["parts"]]


def test_name_match_uses_the_catalog_and_skips_the_model(client, monkeypatch):
    def fail(_system, _user):
        raise AssertionError("The model was called.")

    monkeypatch.setattr("app.llm.complete_json", fail)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    response = client.post(
        "/api/match",
        headers=as_user(client, "meera@northshore.example"),
        json={"query": "pump seal", "ask_model": True},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["called"] is False
    assert body["configured"] is False
    assert any(row["part"] == "Pump seal" for row in body["catalog"])
    assert any(row["part"] == "Pump seal" for row in body["listings"])
    assert "serial_number" not in response.text


def test_model_ranks_only_rows_that_were_found(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    seen = {}

    def fake(system, user):
        seen["system"] = system
        seen["user"] = user
        first = next(line.split(" | ", 1)[0] for line in user.splitlines() if line.startswith(("c", "l")))
        return {"picks": [{"id": first, "why": "Same spare name."}, {"id": "nope", "why": "Ignore"}]}

    monkeypatch.setattr("app.llm.complete_json", fake)
    response = client.post(
        "/api/match",
        headers=as_user(client, "meera@northshore.example"),
        json={"query": "pump seal", "ask_model": True},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["called"] is True
    assert body["suggestions"]
    assert body["suggestions"][0]["why"] == "Same spare name."
    assert all(item["ref"] != "nope" for item in body["suggestions"])
    assert "980000" not in seen["user"]
    assert "catalog" in seen["system"].lower() or "Catalog" in seen["system"] or "category" in seen["system"]


def test_an_open_need_matches_the_same_spare_elsewhere(client):
    bench = client.get("/api/dev/bench").json()["institutes"]
    kanpur = next(row for row in bench if row["name"] == "IIT Kanpur")
    signed = client.post("/api/dev/login", json={"user_id": kanpur["people"][0]["user_id"]})
    assert signed.status_code == 200, signed.text
    board = client.get("/api/matches").json()
    need = next(item for item in board if item["part_name"] == "Pump seal" and item["equipment_name"] == "HPLC system")
    assert need["match_count"] >= 1
    assert all(item["institution_name"] != "IIT Kanpur" for item in need["matches"])
    assert all(item["price_inr"] for item in need["matches"])
    assert all(item["source"] == "exact" for item in need["matches"])
    assert "possible_matches" in need
    assert all(item["source"] == "possible" for item in need["possible_matches"])
    assert "serial_number" not in client.get("/api/matches").text
    one = client.get(f"/api/matches/{need['id']}").json()
    assert one["id"] == need["id"]
    assert len(one["matches"]) == need["match_count"]
    assert len(one["possible_matches"]) == one["possible_count"]


def test_a_development_institute_holds_ten_instruments(client):
    bench = client.get("/api/dev/bench").json()["institutes"]
    kanpur = next(row for row in bench if row["name"] == "IIT Kanpur")
    signed = client.post("/api/dev/login", json={"user_id": kanpur["people"][0]["user_id"]})
    assert signed.status_code == 200, signed.text
    own = client.get("/api/equipment").json()
    assert len(own["approved"]) >= 10
    assert all(item["image_id"] for item in own["approved"])
    requests = client.get("/api/requests").json()
    assert len([item for item in requests if item["status"] == "requested"]) >= 3


def test_llm_check_stays_quiet_without_a_key(client, monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)

    def fail(_system, _user):
        raise AssertionError("The model was called.")

    monkeypatch.setattr("app.llm.complete_json", fail)
    response = client.post(
        "/api/llm/check",
        headers=as_user(client, "meera@northshore.example"),
        json={"ping": True},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["configured"] is False
    assert body["called"] is False
    assert "category" in body["prompts"]["spare_match"]
