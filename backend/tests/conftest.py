import os
import tempfile

import pytest
from fastapi.testclient import TestClient

_tmpdir = tempfile.mkdtemp(prefix="zeno_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_tmpdir, 'test.db')}"
os.environ["STORAGE_DIR"] = os.path.join(_tmpdir, "storage")
os.environ["AI_PROVIDER"] = "offline"

from app.database.base import init_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    init_db()
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def register_and_login(client: TestClient, name: str, email: str, password: str = "Secret123!") -> dict:
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    assert r.status_code in (201, 409)
    if r.status_code == 201:
        tokens = r.json()
    else:
        r2 = client.post("/api/auth/login", json={"email": email, "password": password})
        assert r2.status_code == 200
        tokens = r2.json()
    return {"Authorization": f"Bearer {tokens['access_token']}"}
