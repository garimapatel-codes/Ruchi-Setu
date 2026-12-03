import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_get_seller_by_phone_returns_seller(client):
    phone = str(uuid.uuid4().int % 10**10)

    create_response = client.post(
        "/api/seller",
        json={
            "name": "Test Seller",
            "phone": phone,
            "address": "Test address",
            "email": f"{phone}@example.com",
            "password": "TestPassword123!",
            "business_name": "Test Business",
        },
    )

    assert create_response.status_code == 200

    response = client.get("/api/seller", params={"phone": phone})

    assert response.status_code == 200
    assert response.json()["phone"] == phone
    assert response.json()["name"] == "Test Seller"
    assert "password_hash" not in response.json()


def test_get_seller_by_phone_returns_404_when_missing(client):
    response = client.get(
        "/api/seller",
        params={"phone": "8888888888"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Seller not found."
