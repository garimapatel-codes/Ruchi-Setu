
from fastapi.testclient import TestClient

from app.api import auth
from app.main import app

client = TestClient(app)


def test_login_returns_401_for_unknown_email(monkeypatch):
    class FakeCursor:
        def fetchone(self):
            return None

    class FakeConnection:
        def execute(self, query, params):
            return FakeCursor()

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            pass

    monkeypatch.setattr(auth, "get_conn", lambda: FakeConnection())

    response = client.post(
        "/api/auth/login",
        json={"email": "unknown@example.com", "password": "password123"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password."


def test_register_rejects_short_password():
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test Seller",
            "email": "seller@example.com",
            "phone": "9876543210",
            "password": "short",
            "business_name": "Test Kitchen",
            "address": "Test address",
        },
    )

    assert response.status_code == 422


def test_register_rejects_invalid_email():
    response = client.post(
        "/api/auth/register",
        json={
            "name": "Test Seller",
            "email": "not-an-email",
            "phone": "9876543210",
            "password": "password123",
            "business_name": "Test Kitchen",
            "address": "Test address",
        },
    )

    assert response.status_code == 422


def test_login_succeeds_with_valid_credentials(monkeypatch):
    class FakeCursor:
        def fetchone(self):
            return {
                "id": 42,
                "name": "Test Seller",
                "email": "seller@example.com",
                "password_hash": "stored-hash",
            }

    class FakeConnection:
        def execute(self, query, params):
            return FakeCursor()

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            pass

    monkeypatch.setattr(auth, "get_conn", lambda: FakeConnection())
    monkeypatch.setattr(
        auth,
        "verify_password",
        lambda password, hashed: password == "password123" and hashed == "stored-hash",
    )
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-ci-at-least-32-chars")

    response = client.post(
        "/api/auth/login",
        json={"email": "seller@example.com", "password": "password123"},
    )

    assert response.status_code == 200
    assert response.json()["seller_id"] == 42
    assert response.json()["email"] == "seller@example.com"
    assert "password_hash" not in response.json()
