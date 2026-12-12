import pytest
from fastapi.testclient import TestClient

from app.db import conn as db_conn
from app.db import init_db
from app.main import app
from app.security import create_access_token


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-ci-at-least-32-chars")
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "sellers_test.db"))
    init_db()
    with TestClient(app) as test_client:
        yield test_client


def _create_seller(client: TestClient, phone: str, email: str) -> int:
    response = client.post(
        "/api/seller",
        json={
            "name": "Test Seller",
            "phone": phone,
            "address": "Test address",
            "email": email,
            "password": "TestPassword123!",
            "business_name": "Test Business",
        },
    )
    assert response.status_code == 200
    assert "password_hash" not in response.json()
    return response.json()["id"]


def test_get_seller_requires_authentication(client):
    response = client.get("/api/seller", params={"phone": "919900000001"})
    assert response.status_code == 401


def test_get_seller_forbids_cross_seller_lookup(client):
    seller_a_id = _create_seller(client, "919900000001", "a@example.com")
    _create_seller(client, "919900000002", "b@example.com")
    token_a = create_access_token(seller_a_id)

    response = client.get(
        "/api/seller",
        params={"phone": "919900000002"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert response.status_code == 403


def test_get_seller_by_phone_returns_own_seller(client):
    seller_id = _create_seller(client, "919900000001", "a@example.com")
    token = create_access_token(seller_id)

    response = client.get(
        "/api/seller",
        params={"phone": "919900000001"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == seller_id
    assert data["phone"] == "919900000001"
    assert data["name"] == "Test Seller"
    assert "password_hash" not in data


def test_get_seller_me_returns_authenticated_profile(client):
    seller_id = _create_seller(client, "919900000001", "a@example.com")
    token = create_access_token(seller_id)

    response = client.get(
        "/api/seller/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == seller_id
    assert data["email"] == "a@example.com"
    assert "fssai_verified" in data
    assert "password_hash" not in data


@pytest.mark.parametrize(
    "override",
    [
        {"email": "not-an-email"},
        {"password": "short"},
        {"name": ""},
        {"phone": ""},
        {"address": ""},
        {"business_name": ""},
    ],
)
def test_create_seller_validates_fields(client, override):
    payload = {
        "name": "Test Seller",
        "phone": "919900000001",
        "address": "Test address",
        "email": "valid@example.com",
        "password": "TestPassword123!",
        "business_name": "Test Business",
        **override,
    }
    response = client.post("/api/seller", json=payload)
    assert response.status_code == 422


def test_patch_seller_me_requires_authentication(client):
    response = client.patch("/api/seller/me", json={"address": "New address"})
    assert response.status_code == 401


def test_patch_seller_me_partial_update_and_persistence(client):
    seller_id = _create_seller(client, "919900000001", "a@example.com")
    other_id = _create_seller(client, "919900000002", "b@example.com")
    token = create_access_token(seller_id)

    res = client.patch(
        "/api/seller/me",
        json={"address": "  42 MG Road, Hubballi  ", "customer_care": "919900000001"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["address"] == "42 MG Road, Hubballi"
    assert data["customer_care"] == "919900000001"
    assert data["name"] == "Test Seller"
    assert data["business_name"] == "Test Business"
    assert "password_hash" not in data

    # Verify persistence via GET /api/seller/me and isolation of other seller
    me = client.get("/api/seller/me", headers={"Authorization": f"Bearer {token}"}).json()
    assert me["address"] == "42 MG Road, Hubballi"
    other = client.get(
        "/api/seller/me",
        headers={"Authorization": f"Bearer {create_access_token(other_id)}"},
    ).json()
    assert other["address"] == "Test address"


def test_patch_seller_me_recalculates_fssai_verification(client):
    seller_id = _create_seller(client, "919900000001", "a@example.com")
    token = create_access_token(seller_id)

    valid_res = client.patch(
        "/api/seller/me",
        json={
            "annual_turnover_paise": 50_000_000,
            "fssai_number": "21226999000123",
            "fssai_type": "basic_registration",
            "fssai_valid_until": "2029-12-31",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert valid_res.status_code == 200
    assert valid_res.json()["fssai_verified"] == 1

    expired_res = client.patch(
        "/api/seller/me",
        json={"fssai_valid_until": "2020-01-01"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert expired_res.status_code == 200
    assert expired_res.json()["fssai_verified"] == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "   "},
        {"business_name": ""},
        {"address": "\t\n"},
        {"annual_turnover_paise": -1},
        {"customer_care": "1" * 33},
        {"fssai_number": "12345"},
        {"fssai_number": "2122699900012A"},
        {"fssai_type": "invalid_type"},
        {"fssai_valid_until": "31-12-2029"},
    ],
)
def test_patch_seller_me_rejects_invalid_fields(client, payload):
    seller_id = _create_seller(client, "919900000001", "a@example.com")
    token = create_access_token(seller_id)

    res = client.patch(
        "/api/seller/me",
        json=payload,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 422


def test_patch_seller_me_cannot_modify_protected_fields(client):
    seller_id = _create_seller(client, "919900000001", "a@example.com")
    token = create_access_token(seller_id)

    res = client.patch(
        "/api/seller/me",
        json={
            "id": 999,
            "phone": "910000000000",
            "email": "hacked@example.com",
            "password_hash": "plain",
            "fssai_verified": 1,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["id"] == seller_id
    assert data["phone"] == "919900000001"
    assert data["email"] == "a@example.com"
    assert data["fssai_verified"] == 0
    assert "password_hash" not in data
