from app.accounts import ensure_operator
from app.db import SessionLocal
from app.seed import DEMO_PASSWORD
from test_flow import as_user


def test_admin_env_signs_in_and_can_open_figures(client, monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "operator@spare.example")
    monkeypatch.setenv("ADMIN_PASSWORD", "Operator-check-1")
    monkeypatch.setenv("ADMIN_INSTITUTE", "Spare desk")
    db = SessionLocal()
    try:
        ensure_operator(db)
        db.commit()
    finally:
        db.close()
    signed = client.post(
        "/api/auth/login",
        json={"email": "operator@spare.example", "password": "Operator-check-1"},
    )
    assert signed.status_code == 200, signed.text
    actor = signed.json()["actor"]
    assert actor["institution_name"] == "Spare desk"
    assert "IN" in actor["roles"]
    figures = client.get("/api/admin/summary")
    assert figures.status_code == 200, figures.text


def test_empty_admin_env_does_nothing(monkeypatch):
    monkeypatch.setenv("ADMIN_EMAIL", "")
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    db = SessionLocal()
    try:
        ensure_operator(db)
        db.commit()
    finally:
        db.close()


def test_session_cookie_uses_the_base_path(client, monkeypatch):
    monkeypatch.setenv("BASE_PATH", "/spare")
    signed = client.post(
        "/api/auth/login",
        json={"email": "meera@northshore.example", "password": DEMO_PASSWORD},
    )
    assert signed.status_code == 200, signed.text
    assert "path=/spare" in signed.headers["set-cookie"].lower()


def test_model_status_hides_the_key(client, monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("SMTP_HOST", "")
    monkeypatch.setenv("SMTP_FROM", "")
    status = client.get("/api/llm/status", headers=as_user(client, "meera@northshore.example"))
    assert status.status_code == 200, status.text
    assert status.json() == {"configured": False, "mail_configured": False}
