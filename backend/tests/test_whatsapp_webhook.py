"""End-to-end WhatsApp webhook tests (verification, deduplication, persistence, workflows)."""

import hashlib
import hmac
import json

import pytest
from fastapi.testclient import TestClient

from app.db import conn as db_conn
from app.db.seed import seed
from app.main import app


@pytest.fixture
def wa_client(tmp_path, monkeypatch):
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "wa_test.db"))
    seed()
    monkeypatch.setenv("WHATSAPP_VERIFY_TOKEN", "verify-secret-123")
    monkeypatch.delenv("WHATSAPP_APP_SECRET", raising=False)

    sent = []
    monkeypatch.setattr("app.whatsapp.send", lambda msg: sent.append(msg))

    client = TestClient(app)
    client.sent = sent
    return client


def _text_payload(phone: str, wamid: str, body: str) -> dict:
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": phone,
                                    "id": wamid,
                                    "timestamp": "1796292000",
                                    "type": "text",
                                    "text": {"body": body},
                                }
                            ]
                        }
                    }
                ]
            }
        ],
    }


def test_webhook_verification_succeeds_and_rejects_invalid(wa_client):
    ok = wa_client.get(
        "/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "verify-secret-123",
            "hub.challenge": "challenge-999",
        },
    )
    assert ok.status_code == 200
    assert ok.text == "challenge-999"

    bad = wa_client.get(
        "/webhook",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong-token",
            "hub.challenge": "challenge-999",
        },
    )
    assert bad.status_code == 403


def test_webhook_rejects_malformed_payload(wa_client):
    bad_json = wa_client.post(
        "/webhook",
        content=b"{not-json",
        headers={"Content-Type": "application/json"},
    )
    assert bad_json.status_code == 400

    non_dict = wa_client.post("/webhook", json=["not", "an", "object"])
    assert non_dict.status_code == 400


def test_webhook_ignores_status_notifications_and_unknown_types(wa_client):
    status_res = wa_client.post(
        "/webhook",
        json={
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "statuses": [{"id": "wamid.s1", "status": "read"}],
                            }
                        }
                    ]
                }
            ]
        },
    )
    assert status_res.status_code == 200
    assert wa_client.sent == []

    unknown_res = wa_client.post(
        "/webhook",
        json={
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "messages": [
                                    {
                                        "from": "919900000001",
                                        "id": "wamid.unk1",
                                        "type": "sticker",
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        },
    )
    assert unknown_res.status_code == 200
    assert wa_client.sent == []


def test_webhook_deduplicates_duplicate_wamid_and_logs_messages(wa_client):
    payload = _text_payload("919999999999", "wamid.dup1", "Hi")

    first = wa_client.post("/webhook", json=payload)
    second = wa_client.post("/webhook", json=payload)

    assert first.status_code == 200
    assert second.status_code == 200
    # Unregistered seller gets one register_first reply; duplicate wamid is ignored.
    assert len(wa_client.sent) == 1
    assert "/register" in wa_client.sent[0].text

    with db_conn.get_conn() as conn:
        event = conn.execute(
            "SELECT status FROM webhook_events WHERE message_id = ?", ("wamid.dup1",)
        ).fetchone()
        msgs = conn.execute("SELECT direction, phone FROM messages").fetchall()
    assert event["status"] == "processed"
    assert [(m["direction"], m["phone"]) for m in msgs] == [
        ("in", "919999999999"),
        ("out", "919999999999"),
    ]


def test_webhook_signature_check_when_app_secret_set(wa_client, monkeypatch):
    secret = "meta-app-secret-xyz"
    monkeypatch.setenv("WHATSAPP_APP_SECRET", secret)
    body = json.dumps(_text_payload("919999999999", "wamid.sig1", "Hi")).encode("utf-8")
    sig = "sha256=" + hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()

    bad = wa_client.post(
        "/webhook",
        content=body,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": "sha256=bad"},
    )
    assert bad.status_code == 403

    good = wa_client.post(
        "/webhook",
        content=body,
        headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig},
    )
    assert good.status_code == 200
    assert len(wa_client.sent) == 1


def test_webhook_logs_processing_failure_without_crashing(wa_client, monkeypatch):
    def boom(_msg):
        raise RuntimeError("WhatsApp send failed")

    monkeypatch.setattr("app.whatsapp.send", boom)
    res = wa_client.post(
        "/webhook",
        json=_text_payload("919999999999", "wamid.fail1", "Hi"),
    )
    assert res.status_code == 200

    with db_conn.get_conn() as conn:
        event = conn.execute(
            "SELECT status, error FROM webhook_events WHERE message_id = ?", ("wamid.fail1",)
        ).fetchone()
    assert event["status"] == "failed"
    assert "WhatsApp send failed" in event["error"]


def test_concurrent_seller_conversations_stay_isolated(wa_client):
    # Register a second seller
    with db_conn.get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sellers (id, name, phone, address, email, password_hash, business_name)
            VALUES (2, 'Kavita', '919900000099', 'Pune', 'kavita@example.com', 'h', 'Kavita Foods')
            """
        )

    # Seller 1 starts product setup; Seller 2 sends help/unregistered or starts setup independently
    r1 = wa_client.post("/webhook", json=_text_payload("919900000001", "wamid.c1", "add product"))
    r2 = wa_client.post("/webhook", json=_text_payload("919900000099", "wamid.c2", "Hi"))
    assert r1.status_code == 200 and r2.status_code == 200

    with db_conn.get_conn() as conn:
        s1 = conn.execute(
            "SELECT state FROM conversation_state WHERE phone = ?", ("919900000001",)
        ).fetchone()
        s2 = conn.execute(
            "SELECT state FROM conversation_state WHERE phone = ?", ("919900000099",)
        ).fetchone()
    assert s1["state"] == "awaiting_recipe"
    assert s2 is None
