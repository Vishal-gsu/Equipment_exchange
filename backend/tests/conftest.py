import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["APP_ENV"] = "development"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production-use!!"
os.environ["BOOTSTRAP_TOKEN"] = "test-bootstrap-token"
os.environ["SEED_DEMO"] = "true"
os.environ["AUTO_MIGRATE"] = "false"
os.environ["LOGIN_LIMIT"] = "100"
os.environ["HIERARCHY"] = "true"
os.environ["SMTP_HOST"] = ""
os.environ["SMTP_FROM"] = ""
os.environ["OTP_EMAIL"] = "false"
os.environ["OTP_PHONE"] = "false"

import pytest
from fastapi.testclient import TestClient

from app.limiter import limiter
from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def _clear_session(client):
    limiter._events.clear()
    client.cookies.clear()
    yield
    limiter._events.clear()
    client.cookies.clear()


@pytest.fixture(autouse=True)
def _allow_listings(monkeypatch, request):
    if request.node.get_closest_marker("real_review"):
        return
    monkeypatch.setattr(
        "app.review.review_listing",
        lambda **kwargs: {"verdict": "allow", "reason": "Allowed for this test."},
    )
