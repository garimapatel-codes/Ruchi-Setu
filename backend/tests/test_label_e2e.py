"""End-to-end integration test for the PDF label and QR workflow.

Uses real SQLite, fssai.check, stock.reserve, make_label, public QR page,
protected PDF download, and approval logic. Only AI intake and Meta sending
are mocked.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.db import conn as db_conn
from app.db.seed import seed
from app.labels import label as label_mod
from app.main import app
from app.models import IntakeIntent, IntakeItem, IntakeResult, OutboundKind
from app.orchestrator import router
from app.security import create_access_token


@pytest.fixture
def e2e_api(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-for-ci-at-least-32-chars")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://demo.ruchi.in")
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "e2e.db"))
    monkeypatch.setattr(label_mod, "LABELS_DIR", tmp_path / "labels")
    seed()

    # Populate story and nutrition on Mango Pickle so PDF, QR page, and buyer note include them.
    nutrition = {
        "energy_kcal": 210.0,
        "protein_g": 2.5,
        "carbohydrate_g": 18.0,
        "total_sugars_g": 4.2,
        "added_sugars_g": 0.0,
        "total_fat_g": 14.0,
        "saturated_fat_g": 1.8,
        "trans_fat_g": 0.0,
        "cholesterol_mg": 0.0,
        "sodium_mg": 950.0,
    }
    with db_conn.get_conn() as conn:
        conn.execute(
            "UPDATE products SET story = ?, nutrition_json = ? WHERE id = 1",
            ("Traditional sun-cured Hubballi mango pickle.", json.dumps(nutrition)),
        )

    sent = []
    monkeypatch.setattr("app.api.orders.deliver", lambda msg, seller_phone=None: sent.append(msg))
    monkeypatch.setattr(
        router,
        "run_intake",
        lambda text, products, today: IntakeResult(
            intent=IntakeIntent.new_order,
            items=[
                IntakeItem(
                    product_id=1,
                    product_name_raw="mango pickle",
                    pack_size_label="200 g jar",
                    quantity=2,
                )
            ],
            buyer_name="Asha Stores",
            buyer_phone="919900000055",
            delivery_date="2026-12-20",
            confidence=0.95,
        ),
    )

    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(1)}"
    client.sent = sent
    client.labels_dir = tmp_path / "labels"
    return client


def test_complete_pdf_label_and_qr_workflow_end_to_end(e2e_api):
    # A. Create order via API
    create_res = e2e_api.post(
        "/api/orders",
        json={"text": "Asha Stores 9900000055 wants 2 mango pickle 200g by 2026-12-20"},
    )
    assert create_res.status_code == 200
    create_replies = create_res.json()
    assert create_replies[0]["kind"] == "buttons"
    order_id = int(create_replies[0]["buttons"][0]["id"].split(":")[1])

    # B. Confirm order -> real fssai.check + stock.reserve + make_label()
    confirm_res = e2e_api.post(f"/api/orders/{order_id}/confirm")
    assert confirm_res.status_code == 200
    confirm_replies = confirm_res.json()
    doc_replies = [r for r in confirm_replies if r["kind"] == "document"]
    assert len(doc_replies) == 1

    with db_conn.get_conn() as conn:
        alloc = conn.execute(
            """
            SELECT oa.order_item_id, oa.batch_id, oa.qty, b.batch_no
            FROM order_allocations oa
            JOIN order_items oi ON oi.id = oa.order_item_id
            JOIN batches b ON b.id = oa.batch_id
            WHERE oi.order_id = ?
            """,
            (order_id,),
        ).fetchone()
        label_row = conn.execute(
            """
            SELECT l.id, l.order_item_id, l.batch_id, l.pdf_path, l.qr_url, l.approved_at
            FROM labels l
            WHERE l.order_item_id = ? AND l.batch_id = ?
            """,
            (alloc["order_item_id"], alloc["batch_id"]),
        ).fetchone()

    assert alloc is not None and alloc["qty"] == 2
    assert label_row is not None
    expected_qr_url = f"https://demo.ruchi.in/p/{alloc['batch_no']}"
    assert label_row["qr_url"] == expected_qr_url
    pdf_file = Path(label_row["pdf_path"])
    assert pdf_file.is_file()
    assert pdf_file.parent == e2e_api.labels_dir
    assert pdf_file.read_bytes().startswith(b"%PDF-")

    # C. Fetch GET /api/orders and verify label metadata
    orders_res = e2e_api.get("/api/orders", params={"from": "2026-12-20", "to": "2026-12-20"})
    assert orders_res.status_code == 200
    orders = orders_res.json()
    assert len(orders) == 1
    assert orders[0]["id"] == order_id
    assert len(orders[0]["labels"]) == 1
    api_label = orders[0]["labels"][0]
    assert api_label["id"] == label_row["id"]
    assert api_label["qr_url"] == expected_qr_url

    # D. Fetch public QR batch page (and verify 404 for unknown batch)
    batch_no = expected_qr_url.rsplit("/p/", 1)[1]
    qr_page = e2e_api.get(f"/p/{batch_no}", headers={"Authorization": ""})
    assert qr_page.status_code == 200
    assert "Mango Pickle" in qr_page.text
    assert batch_no in qr_page.text
    assert "Lakshmi Home Foods" in qr_page.text
    assert "Asha Stores" not in qr_page.text
    assert "919900000055" not in qr_page.text

    unknown_page = e2e_api.get("/p/NO-SUCH-BATCH", headers={"Authorization": ""})
    assert unknown_page.status_code == 404

    # E. Download generated PDF via protected endpoint
    dl_res = e2e_api.get(f"/api/labels/{api_label['id']}/pdf")
    assert dl_res.status_code == 200
    assert dl_res.headers["content-type"] == "application/pdf"
    assert dl_res.content == pdf_file.read_bytes()

    # F. Approve order -> verify status, approved_at, buyer story + single PDF document
    approve_res = e2e_api.post(f"/api/orders/{order_id}/approve")
    assert approve_res.status_code == 200
    assert "Sent to Asha Stores" in approve_res.json()[-1]["text"]

    with db_conn.get_conn() as conn:
        updated_order = conn.execute(
            "SELECT status FROM orders WHERE id = ?", (order_id,)
        ).fetchone()
        updated_label = conn.execute(
            "SELECT approved_at FROM labels WHERE id = ?", (label_row["id"],)
        ).fetchone()
    assert updated_order["status"] == "approved"
    assert updated_label["approved_at"] is not None

    buyer_texts = [m for m in e2e_api.sent if m.kind == OutboundKind.text]
    buyer_docs = [m for m in e2e_api.sent if m.kind == OutboundKind.document]
    assert len(buyer_texts) == 1
    assert buyer_texts[0].to == "919900000055"
    assert "Traditional sun-cured Hubballi mango pickle." in buyer_texts[0].text
    assert len(buyer_docs) == 1
    assert buyer_docs[0].to == "919900000055"
    assert buyer_docs[0].document_path == str(pdf_file)
    assert "pdf_path" not in api_label
    assert api_label["download_url"] == f"/api/labels/{api_label['id']}/pdf"


def test_redo_does_not_approve_and_expired_fssai_blocks_website_labels(e2e_api):
    # 1. Create and confirm an order -> label_pending
    create_res = e2e_api.post(
        "/api/orders",
        json={"text": "Asha Stores 9900000055 wants 2 mango pickle 200g by 2026-12-20"},
    )
    order_id = int(create_res.json()[0]["buttons"][0]["id"].split(":")[1])
    assert e2e_api.post(f"/api/orders/{order_id}/confirm").status_code == 200

    # 2. Duplicate confirm is rejected (409) without duplicating allocations
    assert e2e_api.post(f"/api/orders/{order_id}/confirm").status_code == 409

    # 3. Request REDO -> cancels order and leaves labels unapproved; duplicate REDO -> 409
    redo_res = e2e_api.post(f"/api/orders/{order_id}/redo")
    assert redo_res.status_code == 200
    assert e2e_api.post(f"/api/orders/{order_id}/redo").status_code == 409
    assert e2e_api.post(f"/api/orders/{order_id}/approve").status_code == 409
    with db_conn.get_conn() as conn:
        order_row = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
        labels = conn.execute(
            "SELECT approved_at FROM labels l "
            "JOIN order_items oi ON oi.id = l.order_item_id WHERE oi.order_id = ?",
            (order_id,),
        ).fetchall()
    assert order_row["status"] == "cancelled"
    assert labels and all(row["approved_at"] is None for row in labels)

    # 3. Second seller with expired FSSAI is blocked on POST /api/orders/{id}/labels
    with db_conn.get_conn() as conn:
        conn.execute(
            """
            INSERT INTO sellers (
                id, name, phone, address, email, password_hash, business_name,
                annual_turnover_paise, fssai_number, fssai_type, fssai_valid_until, fssai_verified
            )
            VALUES (
                99, 'Expired Seller', '919900000077', 'Hubballi', 'exp@example.com', 'h',
                'Expired Kitchen', 50000000, '21226999000124', 'basic_registration',
                '2020-01-01', 0
            )
            """
        )
        conn.execute(
            "INSERT INTO orders VALUES (77, 99, NULL, 'web', '2026-12-20', "
            "'awaiting_confirm', '2026-12-10T10:00:00')"
        )
    token2 = create_access_token(99)
    blocked = e2e_api.post(
        "/api/orders/77/labels",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert blocked.status_code == 400
    assert "foscos.fssai.gov.in" in blocked.json()["detail"]["guidance"]


def test_structured_order_creation_and_validation(e2e_api):
    # Valid structured order (discounted sale price 11000 <= MRP 12000)
    res = e2e_api.post(
        "/api/orders",
        json={
            "buyer_name": "Kaveri Mart",
            "buyer_phone": "9900000088",
            "delivery_date": "2026-12-22",
            "items": [
                {
                    "product_id": 1,
                    "pack_size_id": 1,
                    "quantity": 3,
                    "sale_price_paise": 11000,
                }
            ],
        },
    )
    assert res.status_code == 200
    replies = res.json()
    assert replies[0]["kind"] == "buttons"
    assert "Kaveri Mart" in replies[0]["text"]
    assert "₹330" in replies[0]["text"]

    # Missing required fields -> 422
    assert (
        e2e_api.post(
            "/api/orders",
            json={
                "buyer_name": "",
                "buyer_phone": "9900000088",
                "delivery_date": "2026-12-22",
                "items": [{"product_id": 1, "pack_size_id": 1, "quantity": 1}],
            },
        ).status_code
        == 422
    )
    assert (
        e2e_api.post(
            "/api/orders",
            json={
                "buyer_name": "Kaveri Mart",
                "buyer_phone": "123",
                "delivery_date": "2026-12-22",
                "items": [{"product_id": 1, "pack_size_id": 1, "quantity": 1}],
            },
        ).status_code
        == 422
    )
    assert (
        e2e_api.post(
            "/api/orders",
            json={
                "buyer_name": "Kaveri Mart",
                "buyer_phone": "9900000088",
                "delivery_date": "2026-12-22",
                "items": [],
            },
        ).status_code
        == 422
    )
    # Sale price above MRP -> 422
    assert (
        e2e_api.post(
            "/api/orders",
            json={
                "buyer_name": "Kaveri Mart",
                "buyer_phone": "9900000088",
                "delivery_date": "2026-12-22",
                "items": [
                    {
                        "product_id": 1,
                        "pack_size_id": 1,
                        "quantity": 1,
                        "sale_price_paise": 15000,
                    }
                ],
            },
        ).status_code
        == 422
    )
