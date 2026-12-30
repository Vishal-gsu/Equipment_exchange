import pytest
from sqlalchemy import select

from app.config import get_settings, validate_production
from app.db import SessionLocal
from app.models import AuditLog
from app.seed import DEMO_PASSWORD

CSRF = {"X-Requested-With": "equip"}


def dev(client, email):
    rows = client.get("/api/dev/actors").json()
    user_id = next(row["user_id"] for row in rows if row["email"] == email)
    return {"X-Actor-Id": str(user_id)}


def test_demo_login_and_logout(client):
    signed = client.post(
        "/api/auth/login",
        json={"email": "meera@northshore.example", "password": DEMO_PASSWORD},
    )
    assert signed.status_code == 200, signed.text
    body = signed.json()
    assert body["auth"] == "session"
    assert body["actor"]["display_name"] == "Meera Shah"
    assert "IN" in body["actor"]["roles"]
    me = client.get("/api/me")
    assert me.json()["auth"] == "session"
    assert me.json()["actor"]["email"] == "meera@northshore.example"
    left = client.post("/api/auth/logout", headers=CSRF)
    assert left.status_code == 200, left.text
    assert client.get("/api/me").json()["actor"] is None


def test_wrong_password_is_generic_and_audited(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "meera@northshore.example", "password": "not-the-password-1"},
    )
    assert response.status_code == 401
    assert response.json()["detail"] == "Email or password is not right."
    db = SessionLocal()
    try:
        row = db.scalar(select(AuditLog).where(AuditLog.action == "auth.login_failed").order_by(AuditLog.id.desc()))
        assert row is not None
    finally:
        db.close()


def test_cookie_changes_require_the_site_header(client):
    signed = client.post(
        "/api/auth/login",
        json={"email": "meera@northshore.example", "password": DEMO_PASSWORD},
    )
    assert signed.status_code == 200, signed.text
    blocked = client.post(
        "/api/people/invites",
        json={"email": "nobody@northshore.example", "display_name": "Nobody Rao", "phone": ""},
    )
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "This action was refused."


def test_bootstrap_invite_and_disable(client):
    closed = client.post(
        "/api/auth/bootstrap",
        json={
            "token": "wrong-token",
            "institute_name": "Harbor Metrology Centre",
            "display_name": "Anil Bose",
            "email": "anil@harbor.example",
            "phone": "9800000091",
            "password": "Harbor-admin-1",
        },
    )
    assert closed.status_code == 403
    opened = client.post(
        "/api/auth/bootstrap",
        json={
            "token": "test-bootstrap-token",
            "institute_name": "Harbor Metrology Centre",
            "display_name": "Anil Bose",
            "email": "anil@harbor.example",
            "phone": "9800000091",
            "password": "Harbor-admin-1",
        },
    )
    assert opened.status_code == 200, opened.text
    assert opened.json()["actor"]["roles"] == ["IN"]
    invited = client.post(
        "/api/people/invites",
        headers=CSRF,
        json={"email": "analyst@harbor.example", "display_name": "Sara Iqbal", "phone": "9800000092"},
    )
    assert invited.status_code == 200, invited.text
    token = invited.json()["register_path"].split("invite=", 1)[1]
    pending_id = invited.json()["user_id"]
    prefill = client.get("/api/auth/invite", params={"token": token})
    assert prefill.status_code == 200, prefill.text
    assert prefill.json()["user_id"] == pending_id
    assert prefill.json()["display_name"] == "Sara Iqbal"
    assert prefill.json()["email"] == "analyst@harbor.example"
    assert "address" not in prefill.json()
    assert "city" not in prefill.json()
    unfinished = client.post(
        "/api/auth/login",
        json={"email": "analyst@harbor.example", "password": "Harbor-join-1"},
    )
    assert unfinished.status_code == 401
    refused_accept = client.post(
        "/api/auth/accept-invite",
        json={"token": token, "password": "Harbor-join-1"},
    )
    assert refused_accept.status_code == 400
    client.post("/api/auth/logout", headers=CSRF)
    client.cookies.clear()
    joined = client.post(
        "/api/auth/register",
        json={
            "institute_name": "Harbor Metrology Centre",
            "email": "analyst@harbor.example",
            "password": "Harbor-join-1",
            "display_name": "Sara Iqbal",
            "position": "Analyst",
            "invite_token": token,
        },
    )
    assert joined.status_code == 200, joined.text
    member_id = joined.json()["actor"]["user_id"]
    assert member_id == pending_id
    assert joined.json()["actor"]["roles"] == []
    assert joined.json()["actor"]["institution_name"] == "Harbor Metrology Centre"
    waiting = client.get("/api/equipment")
    assert waiting.status_code == 403
    client.post("/api/auth/logout", headers=CSRF)
    client.cookies.clear()
    disabled = client.post(
        "/api/people/active",
        headers=dev(client, "anil@harbor.example"),
        json={"user_id": member_id, "active": False},
    )
    assert disabled.status_code == 200, disabled.text
    blocked = client.post(
        "/api/auth/login",
        json={"email": "analyst@harbor.example", "password": "Harbor-join-1"},
    )
    assert blocked.status_code == 403
    assert "disabled" in blocked.json()["detail"].lower()


def test_invite_register_waits_for_the_email_code(client, monkeypatch):
    monkeypatch.setenv("OTP_EMAIL", "true")
    monkeypatch.setenv("SMTP_HOST", "smtp.example")
    monkeypatch.setenv("SMTP_FROM", "repair@example")
    sent = {}

    def fake_send(to_address, subject, text, html):
        sent["text"] = text
        sent["to"] = to_address

    monkeypatch.setattr("app.otp.send_plain", fake_send)
    signed = client.post(
        "/api/auth/login",
        json={"email": "meera@northshore.example", "password": DEMO_PASSWORD},
    )
    assert signed.status_code == 200, signed.text
    if signed.json().get("pending"):
        code = sent["text"].split("is ")[1].split(".")[0]
        verified_login = client.post(
            "/api/auth/login/verify",
            json={"purpose": "login", "email": "meera@northshore.example", "codes": {"email": code}},
        )
        assert verified_login.status_code == 200, verified_login.text
    invited = client.post(
        "/api/people/invites",
        headers=CSRF,
        json={"email": "otp.invite@northshore.example", "display_name": "Otp Invitee"},
    )
    assert invited.status_code == 200, invited.text
    token = invited.json()["register_path"].split("invite=", 1)[1]
    pending_id = invited.json()["user_id"]
    client.post("/api/auth/logout", headers=CSRF)
    client.cookies.clear()
    started = client.post(
        "/api/auth/register",
        json={
            "institute_name": "Northshore Research Institute",
            "email": "otp.invite@northshore.example",
            "password": "Invite-otp-1",
            "display_name": "Otp Invitee",
            "position": "Scientist",
            "invite_token": token,
        },
    )
    assert started.status_code == 200, started.text
    assert started.json()["pending"] is True
    assert client.get("/api/me").json()["actor"] is None
    still_open = client.get("/api/auth/invite", params={"token": token})
    assert still_open.status_code == 200, still_open.text
    blocked = client.post(
        "/api/auth/login",
        json={"email": "otp.invite@northshore.example", "password": "Invite-otp-1"},
    )
    assert blocked.status_code == 401
    code = sent["text"].split("is ")[1].split(".")[0]
    verified = client.post(
        "/api/auth/register/verify",
        json={"purpose": "register", "email": "otp.invite@northshore.example", "codes": {"email": code}},
    )
    assert verified.status_code == 200, verified.text
    assert verified.json()["actor"]["user_id"] == pending_id
    assert verified.json()["actor"]["institution_name"] == "Northshore Research Institute"
    assert verified.json()["actor"]["position"] == "Scientist"


def test_nodal_officer_cannot_invite(client):
    response = client.post(
        "/api/people/invites",
        headers=dev(client, "arun@northshore.example"),
        json={"email": "extra@northshore.example", "display_name": "Extra Person", "phone": ""},
    )
    assert response.status_code == 403


def test_dev_bench_signs_in_a_chosen_person(client):
    bench = client.get("/api/dev/bench")
    assert bench.status_code == 200, bench.text
    institutes = bench.json()["institutes"]
    assert [row["name"] for row in institutes] == ["IIT Delhi", "IIT Bombay", "IIT Madras", "IIT Kanpur", "IIT Kharagpur"]
    for institute in institutes:
        assert [person["role"] for person in institute["people"]] == ["IN", "NODAL", "CUSTODIAN"]
    nodal = institutes[0]["people"][1]
    signed = client.post("/api/dev/login", json={"user_id": nodal["user_id"]})
    assert signed.status_code == 200, signed.text
    assert signed.json()["auth"] == "session"
    assert signed.json()["actor"]["roles"] == ["NODAL"]
    assert signed.json()["actor"]["institution_name"] == "IIT Delhi"
    client.post("/api/auth/logout", headers=CSRF)
    meera = next(row for row in client.get("/api/dev/actors").json() if row["email"] == "meera@northshore.example")
    refused = client.post("/api/dev/login", json={"user_id": meera["user_id"]})
    assert refused.status_code == 404


def test_production_rejects_the_development_header(client, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    assert client.get("/api/dev/actors").status_code == 404
    assert client.get("/api/dev/bench").status_code == 404
    assert client.post("/api/dev/login", json={"user_id": 1}).status_code == 404
    assert client.get("/api/me", headers={"X-Actor-Id": "1"}).status_code == 401
    signed = client.post(
        "/api/auth/login",
        json={"email": "kabir@southridge.example", "password": DEMO_PASSWORD},
    )
    assert signed.status_code == 200, signed.text
    assert signed.json()["auth"] == "session"
    assert "secure" in signed.headers["set-cookie"].lower()


def test_legacy_sqlite_gains_the_open_request_index(tmp_path):
    from sqlalchemy import create_engine, text

    from app.db import ensure_schema

    path = tmp_path / "legacy.db"
    legacy = create_engine("sqlite:///" + path.as_posix())
    with legacy.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE inquiries (
                    id INTEGER PRIMARY KEY,
                    equipment_id INTEGER NOT NULL,
                    requesting_institution_id INTEGER NOT NULL,
                    requested_by INTEGER NOT NULL,
                    requester_equipment_id INTEGER NOT NULL,
                    status VARCHAR(16) NOT NULL,
                    request_note VARCHAR(1000) NOT NULL,
                    spare_part_name VARCHAR(120) NOT NULL,
                    decision_note VARCHAR(1000) NOT NULL DEFAULT '',
                    decided_by INTEGER,
                    decided_at DATETIME,
                    created_at DATETIME
                )
                """
            )
        )
    ensure_schema(legacy)
    names = {
        row[0]
        for row in legacy.connect().execute(text("SELECT name FROM sqlite_master WHERE type = 'index'"))
    }
    assert "inquiries_one_open_part" in names
    legacy.dispose()


def test_remember_device_keeps_the_cookie_for_thirty_days(client):
    kept = client.post(
        "/api/auth/login",
        json={"email": "meera@northshore.example", "password": DEMO_PASSWORD, "remember": True},
    )
    assert kept.status_code == 200, kept.text
    assert "max-age=2592000" in kept.headers["set-cookie"].lower()
    client.cookies.clear()
    brief = client.post(
        "/api/auth/login",
        json={"email": "meera@northshore.example", "password": DEMO_PASSWORD},
    )
    assert brief.status_code == 200, brief.text
    assert "max-age" not in brief.headers["set-cookie"].lower()


def test_production_refuses_sqlite_and_a_default_secret(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("SEED_DEMO", "false")
    monkeypatch.setenv("CORS_ORIGINS", "https://exchange.example")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./equip.db")
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    with pytest.raises(RuntimeError, match="Postgres"):
        validate_production(get_settings())
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@localhost:5432/equip_exchange")
    monkeypatch.setenv("SECRET_KEY", "dev-only-change-me-not-for-production")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        validate_production(get_settings())
