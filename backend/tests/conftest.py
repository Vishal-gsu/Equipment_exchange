import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["APP_ENV"] = "development"
os.environ["SECRET_KEY"] = "test-secret-key-not-for-production-use!!"
os.environ["BOOTSTRAP_TOKEN"] = "test-bootstrap-token"
os.environ["SEED_DEMO"] = "true"
os.environ["AUTO_MIGRATE"] = "false"
os.environ["LOGIN_LIMIT"] = "100"
os.environ["HIERARCHY"] = "true"

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def _clear_session(client):
    client.cookies.clear()
    yield
    client.cookies.clear()
