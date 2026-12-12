from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.api import auth
from app.db import conn as db_conn
from app.db import init_db
from app.main import app
from app.security import verify_password

client = TestClient(app)


@pytest.fixture
def auth_db(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-ci-at-least-32-chars")
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "auth_test.db"))
    init_db()
    return TestClient(app)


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


def test_register_login_and_me_flow_with_real_db(auth_db):
    payload = {
        "name": "Asha Patil",
        "email": "asha@example.com",
        "phone": "919876543210",
        "password": "StrongPassword123!",
        "business_name": "Asha Pickles",
        "address": "10 Main Road, Hubballi",
    }

    # 1. Successful registration
    reg = auth_db.post("/api/auth/register", json=payload)
    assert reg.status_code == 201
    seller_id = reg.json()["seller_id"]
    assert isinstance(seller_id, int)

    # 8. Password is securely hashed with Argon2 in the database
    with db_conn.get_conn() as conn:
        row = conn.execute(
            "SELECT password_hash FROM sellers WHERE id = ?", (seller_id,)
        ).fetchone()
    assert row is not None
    assert row["password_hash"] != payload["password"]
    assert row["password_hash"].startswith("$argon2")
    assert verify_password(payload["password"], row["password_hash"])

    # 2. Duplicate registration rejected (same email or same phone)
    dup_email = auth_db.post(
        "/api/auth/register",
        json={**payload, "phone": "919876543211"},
    )
    assert dup_email.status_code == 409

    dup_phone = auth_db.post(
        "/api/auth/register",
        json={**payload, "email": "other@example.com"},
    )
    assert dup_phone.status_code == 409

    # 4. Incorrect password rejected
    bad_login = auth_db.post(
        "/api/auth/login",
        json={"email": payload["email"], "password": "WrongPassword123!"},
    )
    assert bad_login.status_code == 401

    # 3. Successful login returns JWT
    login = auth_db.post(
        "/api/auth/login",
        json={"email": payload["email"], "password": payload["password"]},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert login.json()["token_type"] == "bearer"
    assert login.json()["seller_id"] == seller_id

    # 5 & 7. Valid JWT grants access to GET /api/seller/me without password_hash
    me = auth_db.get("/api/seller/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    me_data = me.json()
    assert me_data["id"] == seller_id
    assert me_data["email"] == payload["email"]
    assert me_data["phone"] == payload["phone"]
    assert me_data["business_name"] == payload["business_name"]
    assert "fssai_verified" in me_data
    assert "password_hash" not in me_data

    # 6. Invalid and expired JWT rejected on GET /api/seller/me
    invalid_me = auth_db.get(
        "/api/seller/me", headers={"Authorization": "Bearer invalid.jwt.token"}
    )
    assert invalid_me.status_code == 401

    expired_token = jwt.encode(
        {"sub": str(seller_id), "exp": datetime.now(UTC) - timedelta(minutes=1)},
        "test-secret-key-for-ci-at-least-32-chars",
        algorithm="HS256",
    )
    expired_me = auth_db.get("/api/seller/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert expired_me.status_code == 401


def test_seller_created_via_api_seller_can_login(auth_db):
    create_res = auth_db.post(
        "/api/seller",
        json={
            "name": "Meera",
            "phone": "919811112222",
            "address": "2nd Cross, Mysuru",
            "email": "meera@example.com",
            "password": "MeeraPassword123!",
            "business_name": "Meera Snacks",
        },
    )
    assert create_res.status_code == 200

    login_res = auth_db.post(
        "/api/auth/login",
        json={"email": "meera@example.com", "password": "MeeraPassword123!"},
    )
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()
