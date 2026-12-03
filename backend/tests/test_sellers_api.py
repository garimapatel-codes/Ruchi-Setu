from fastapi.testclient import TestClient
import uuid
from app.main import app

client = TestClient(app)


def test_get_seller_by_phone_returns_seller():
    phone = str(uuid.uuid4().int % 10**10)

    create_response = client.post(
        "/api/seller",
        json={
            "name": "Test Seller",
            "phone": phone,
            "address": "Test address",
        },
    )
    assert create_response.status_code == 200

    response = client.get("/api/seller", params={"phone": phone})

    assert response.status_code == 200
    assert response.json()["phone"] == phone
    assert response.json()["name"] == "Test Seller"


def test_get_seller_by_phone_returns_404_when_missing():
    response = client.get("/api/seller", params={"phone": "8888888888"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Seller not found."