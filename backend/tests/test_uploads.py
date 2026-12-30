import base64

from app.uploads import safe_path

PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def dev(client, email):
    rows = client.get("/api/dev/actors").json()
    user_id = next(row["user_id"] for row in rows if row["email"] == email)
    return {"X-Actor-Id": str(user_id)}


def test_rejects_a_file_that_is_not_an_image(client):
    categories = client.get("/api/categories").json()
    created = client.post(
        "/api/equipment",
        headers=dev(client, "lata@northshore.example"),
        json={
            "category_id": categories[0]["id"],
            "equipment_name": "Upload bench",
            "original_brand": "Local",
            "original_model": "Bench",
            "serial_number": "NS-UPLOAD-1",
            "operational_status": "down",
            "working_condition": "not_working",
            "parts": [],
        },
    )
    assert created.status_code == 200, created.text
    rejected = client.post(
        f"/api/equipment/{created.json()['id']}/files",
        headers=dev(client, "lata@northshore.example"),
        data={"kind": "image"},
        files={"upload": ("notes.txt", b"this is not a photograph", "text/plain")},
    )
    assert rejected.status_code == 400
    saved = client.post(
        f"/api/equipment/{created.json()['id']}/files",
        headers=dev(client, "lata@northshore.example"),
        data={"kind": "image"},
        files={"upload": ("dot.png", PNG, "image/png")},
    )
    assert saved.status_code == 200, saved.text
    shown = client.get(f"/api/files/{saved.json()['id']}", headers=dev(client, "lata@northshore.example"))
    assert shown.status_code == 200
    assert shown.content.startswith(b"\x89PNG")
    hidden = client.get(f"/api/files/{saved.json()['id']}")
    assert hidden.status_code == 404
    huge = b"\x89PNG\r\n\x1a\n" + (b"\x00" * 4_000_000)
    oversized = client.post(
        f"/api/equipment/{created.json()['id']}/files",
        headers=dev(client, "lata@northshore.example"),
        data={"kind": "image"},
        files={"upload": ("huge.png", huge, "image/png")},
    )
    assert oversized.status_code == 400
    assert "4 MB" in oversized.json()["detail"]


def test_stored_names_cannot_leave_the_folder(tmp_path):
    assert safe_path(tmp_path, "../secret") is None
    assert safe_path(tmp_path, "..\\secret") is None
    assert safe_path(tmp_path, "ok.png") == (tmp_path / "ok.png").resolve()
