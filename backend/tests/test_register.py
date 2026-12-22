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
