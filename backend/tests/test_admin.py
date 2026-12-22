def as_user(client, email):
    rows = client.get("/api/dev/actors").json()
    user_id = next(row["user_id"] for row in rows if row["email"] == email)
    return {"X-Actor-Id": str(user_id)}


def test_admin_summary_is_for_the_institute_admin(client):
    denied = client.get("/api/admin/summary", headers=as_user(client, "lata@northshore.example"))
    assert denied.status_code == 403
    unsigned = client.get("/api/admin/summary")
    assert unsigned.status_code == 401

    response = client.get("/api/admin/summary", headers=as_user(client, "meera@northshore.example"))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["institute_name"] == "Northshore Research Institute"
    assert body["institute"]["people"] >= 1
    assert body["institute"]["listed_instruments"] >= 1
    assert "serial" not in response.text.lower()
    assert "phone" not in response.text.lower()
    assert body["exchange"]["institutes"] >= 2
    assert body["exchange"]["listed_instruments"] >= body["institute"]["listed_instruments"]


def test_nodal_officer_can_open_the_summary(client):
    response = client.get("/api/admin/summary", headers=as_user(client, "arun@northshore.example"))
    assert response.status_code == 200, response.text
    assert response.json()["institute"]["requests_sent"]["waiting"] >= 0
