"""Open needs, exact matches, and the mail outbox."""

from test_flow import as_user


def _body(categories, **overrides):
    payload = {
        "category_id": categories[0]["id"],
        "equipment_name": "Held chromatograph",
        "original_brand": "NeedBrand",
        "original_model": "NB-9",
        "serial_number": "NS-NEED-1",
        "operational_status": "operational",
        "working_condition": "partially_working",
        "part_name": "Gasket",
        "note": "The gasket failed and the rest of the instrument is fine.",
        "notify": True,
    }
    payload.update(overrides)
    return payload


def _listing(categories, **overrides):
    payload = {
        "category_id": categories[0]["id"],
        "equipment_name": "Held chromatograph",
        "original_brand": "NeedBrand",
        "original_model": "NB-9",
        "serial_number": "SR-NEED-1",
        "operational_status": "down",
        "working_condition": "not_working",
        "parts": [{"part_name": "Gasket", "condition_code": "working", "offered": True, "price_inr": 500}],
    }
    payload.update(overrides)
    return payload


def test_need_is_visible_and_matches_without_private_fields(client):
    categories = client.get("/api/categories").json()
    created = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json=_body(
            categories,
            category_id=next(item["id"] for item in categories if item["name"] == "Microscopy"),
            equipment_name="Upright microscope",
            original_brand="Olympus",
            original_model="BX53",
            serial_number="NS-NEED-BX-1",
            part_name="Lamp",
            note="Our lamp has failed.",
        ),
    )
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["matches"]
    match = body["matches"][0]
    assert match["equipment_name"] == "Upright microscope"
    assert match["source"] == "exact"
    assert "serial_number" not in match
    assert "NS-NEED-BX-1" not in created.text
    assert "SR-BX-2002" not in created.text

    own = client.get("/api/equipment", headers=as_user(client, "meera@northshore.example")).json()
    listed_ids = [item["id"] for band in own.values() for item in band]
    assert body["equipment_id"] not in listed_ids
    listed = client.get("/api/directory", headers=as_user(client, "kabir@southridge.example")).json()
    assert all(card["id"] != body["equipment_id"] for card in listed)
    refused = client.post(
        f"/api/equipment/{body['equipment_id']}/offer",
        headers=as_user(client, "meera@northshore.example"),
    )
    assert refused.status_code == 403

    public = client.get("/api/needs", headers=as_user(client, "kabir@southridge.example")).json()
    shown = next(item for item in public if item["part_name"] == "Lamp" and item["equipment_name"] == "Upright microscope")
    assert shown["institution_name"] == "Northshore Research Institute"
    assert "serial" not in shown
    assert "9800000002" not in client.get("/api/needs", headers=as_user(client, "kabir@southridge.example")).text
    home = client.get("/api/needs", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["id"] != shown["id"] for item in home)

    profile = client.get("/api/profile", headers=as_user(client, "meera@northshore.example")).json()
    assert any(person["display_name"] == "Arun Rao" for person in profile["contact"])
    assert all("phone" in person for person in profile["contact"])


def test_custodian_can_request_from_a_private_instrument(client):
    categories = client.get("/api/categories").json()
    created = client.post(
        "/api/needs",
        headers=as_user(client, "lata@northshore.example"),
        json=_body(
            categories,
            equipment_name="Bench scope",
            original_brand="Olympus",
            original_model="BX53",
            serial_number="NS-NEED-BX-2",
            part_name="Eyepiece",
            note="The eyepiece is scratched.",
            notify=False,
        ),
    )
    assert created.status_code == 200, created.text
    directory = client.get("/api/directory", headers=as_user(client, "lata@northshore.example")).json()
    target = next(card for card in directory if card["equipment_name"] == "Upright microscope")
    requested = client.post(
        f"/api/directory/{target['id']}/requests",
        headers=as_user(client, "lata@northshore.example"),
        json={
            "own_equipment_id": created.json()["equipment_id"],
            "spare_part_name": "Eyepiece",
            "note": "The eyepiece is scratched.",
        },
    )
    assert requested.status_code == 200, requested.text
    assert requested.json()["status"] == "institute"
    south = client.get("/api/approvals", headers=as_user(client, "kabir@southridge.example")).json()
    assert all(item["id"] != requested.json()["id"] for item in south)


def test_draft_listing_does_not_notify_until_it_is_listed(client):
    categories = client.get("/api/categories").json()
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json=_body(categories, serial_number="NS-NEED-VALVE", part_name="Valve", notify=True),
    )
    assert need.status_code == 200, need.text
    assert need.json()["matches"] == []
    draft = client.post(
        "/api/equipment",
        headers=as_user(client, "dev@southridge.example"),
        json=_listing(categories, serial_number="SR-DRAFT-VALVE", parts=[{"part_name": "Valve", "condition_code": "working", "offered": True, "price_inr": 500}]),
    )
    assert draft.status_code == 200, draft.text
    assert draft.json()["publication_status"] == "draft"
    quiet = client.get("/api/notices", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["part_name"] != "Valve" for item in quiet)

    published = client.post(
        f"/api/equipment/{draft.json()['id']}/publish",
        headers=as_user(client, "kabir@southridge.example"),
    )
    assert published.status_code == 200, published.text
    notices = client.get("/api/notices", headers=as_user(client, "meera@northshore.example")).json()
    valve = [item for item in notices if item["part_name"] == "Valve"]
    assert len(valve) == 1
    assert valve[0]["sent"] is False
    assert "NS-NEED-VALVE" not in str(valve)
    again = client.patch(
        f"/api/equipment/{draft.json()['id']}",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(categories, serial_number="SR-DRAFT-VALVE", parts=[{"part_name": "Valve", "condition_code": "working", "offered": True, "price_inr": 500}]),
    )
    assert again.status_code == 200, again.text
    notices = client.get("/api/notices", headers=as_user(client, "meera@northshore.example")).json()
    assert len([item for item in notices if item["part_name"] == "Valve"]) == 1


def test_notify_off_keeps_the_need_without_a_mail(client):
    categories = client.get("/api/categories").json()
    need = client.post(
        "/api/needs",
        headers=as_user(client, "kabir@southridge.example"),
        json=_body(
            categories,
            equipment_name="South held",
            serial_number="SR-NEED-QUIET",
            part_name="Quiet seal",
            notify=False,
        ),
    )
    assert need.status_code == 200, need.text
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "meera@northshore.example"),
        json=_listing(
            categories,
            equipment_name="South held",
            serial_number="NS-QUIET-SEAL",
            parts=[{"part_name": "Quiet seal", "condition_code": "working", "offered": True, "price_inr": 500}],
        ),
    )
    assert listed.status_code == 200, listed.text
    assert listed.json()["publication_status"] == "approved"
    notices = client.get("/api/notices", headers=as_user(client, "kabir@southridge.example")).json()
    assert all(item["part_name"] != "Quiet seal" for item in notices)
    mine = client.get("/api/profile", headers=as_user(client, "kabir@southridge.example")).json()["needs"]
    saved = next(item for item in mine if item["part_name"] == "Quiet seal")
    assert saved["matches"]
    public = client.get("/api/needs", headers=as_user(client, "meera@northshore.example")).json()
    assert any(item["part_name"] == "Quiet seal" for item in public)


def test_mail_sends_when_smtp_is_configured(client, monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example")
    monkeypatch.setenv("SMTP_FROM", "exchange@example.com")
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout=10):
            sent["host"] = host

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def starttls(self):
            sent["tls"] = True

        def login(self, user, password):
            sent["login"] = user

        def send_message(self, message):
            part = message.get_body(preferencelist=("plain",))
            body = part.get_content() if part is not None else message.get_content()
            sent.setdefault("bodies", []).append(body)
            sent["body"] = body

    monkeypatch.setattr("app.mail.smtplib.SMTP", FakeSMTP)
    categories = client.get("/api/categories").json()
    need = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json=_body(categories, serial_number="NS-NEED-MAIL", part_name="Mail valve", notify=True),
    )
    assert need.status_code == 200, need.text
    listed = client.post(
        "/api/equipment",
        headers=as_user(client, "kabir@southridge.example"),
        json=_listing(
            categories,
            serial_number="SR-MAIL-VALVE",
            parts=[{"part_name": "Mail valve", "condition_code": "working", "offered": True, "price_inr": 500}],
        ),
    )
    assert listed.status_code == 200, listed.text
    notices = client.get("/api/notices", headers=as_user(client, "meera@northshore.example")).json()
    mailed = next(item for item in notices if item["part_name"] == "Mail valve")
    assert mailed["sent"] is True
    mailed_body = next(body for body in sent["bodies"] if "Mail valve" in body)
    assert "does not certify fit or safety" in mailed_body
    assert "SR-MAIL-VALVE" not in mailed_body
    assert "NS-NEED-MAIL" not in mailed_body
    assert "9800000001" not in mailed_body


def test_withdraw_drops_the_request_from_matches(client):
    categories = client.get("/api/categories").json()
    created = client.post(
        "/api/needs",
        headers=as_user(client, "meera@northshore.example"),
        json=_body(categories, serial_number="NS-NEED-DROP", part_name="Drop seal", note="No longer needed."),
    )
    assert created.status_code == 200, created.text
    need_id = created.json()["id"]
    removed = client.post(f"/api/needs/{need_id}/withdraw", headers=as_user(client, "meera@northshore.example"))
    assert removed.status_code == 200, removed.text
    board = client.get("/api/matches", headers=as_user(client, "meera@northshore.example")).json()
    assert all(item["id"] != need_id for item in board)
