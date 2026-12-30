from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Institute, User
from app.seed import DEMO_PASSWORD


def test_register_opens_the_exchange(client):
    created = client.post(
        "/api/auth/register",
        json={
            "institute_name": "River Lab",
            "email": "asha@river.example",
            "password": "River-spare-1",
        },
    )
    assert created.status_code == 200, created.text
    actor = created.json()["actor"]
    assert actor["institution_name"] == "River Lab"
    assert actor["email"] == "asha@river.example"
    assert actor["display_name"] == "Asha"
    assert "IN" in actor["roles"]
    home = client.get("/api/equipment")
    assert home.status_code == 200, home.text


def test_second_register_cannot_join_an_open_institute(client):
    refused = client.post(
        "/api/auth/register",
        json={
            "institute_name": "iit delhi",
            "email": "colleague@iitd.example",
            "password": "Delhi-spare-1",
        },
    )
    assert refused.status_code == 400, refused.text
    assert refused.json()["detail"] == "This institute name is already registered. Use a different name, or open Register from an invite."
    assert refused.json()["code"] == "institute_open"
    assert client.get("/api/me").json()["actor"] is None
    db = SessionLocal()
    try:
        institute = db.scalar(select(Institute).where(func.lower(Institute.name) == "iit delhi"))
        assert institute is not None
        assert db.scalar(select(User.id).where(func.lower(User.email) == "colleague@iitd.example")) is None
        members = db.scalars(select(User.email).where(User.institute_id == institute.id)).all()
        assert "colleague@iitd.example" not in members
    finally:
        db.close()


def test_hierarchy_off_lets_a_member_move(client, monkeypatch):
    monkeypatch.setenv("HIERARCHY", "false")
    signed = client.post(
        "/api/auth/login",
        json={"email": "riya@northshore.example", "password": DEMO_PASSWORD},
    )
    assert signed.status_code == 200, signed.text
    assert signed.json()["actor"]["roles"] == ["MEMBER"]
    assert signed.json()["actor"]["hierarchy"] is False
    opened = client.get("/api/equipment")
    assert opened.status_code == 200, opened.text
