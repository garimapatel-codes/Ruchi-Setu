"""Tests for the Delete Product API, referential integrity, and cross-module consistency."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.db import conn as db_conn
from app.db import get_conn
from app.db.seed import demo_seller_phone, seed
from app.labels import label as label_mod
from app.models import (
    InboundKind,
    InboundMessage,
    IntakeIntent,
    IntakeItem,
    IntakeResult,
    StoryResult,
)
from app.orchestrator import low_stock, product_setup, router, store
from app.security import create_access_token


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-characters")
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://demo.ruchi.in")
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "delete_product.db"))
    monkeypatch.setattr(label_mod, "LABELS_DIR", tmp_path / "labels")
    seed()

    monkeypatch.setattr("app.api.orders.deliver", lambda msg, seller_phone=None: None)
    monkeypatch.setattr(
        product_setup,
        "run_story",
        lambda product, maker=None, place=None: StoryResult(product_id=product.id, note="Note."),
    )

    from app.main import app

    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(1)}"
    return client


def _create_unused_product(
    client: TestClient, name: str = "Turmeric Powder", mrp: int = 9500
) -> dict:
    res = client.post(
        "/api/products",
        json={
            "name": name,
            "veg": True,
            "ingredients": [
                {
                    "name": "turmeric",
                    "qty_per_batch": 2,
                    "unit": "kg",
                    "cost_per_unit_paise": 20000,
                }
            ],
            "pack_sizes": [
                {
                    "label": "200 g pack",
                    "net_qty_g": 200,
                    "mrp_paise": mrp,
                    "units_per_batch": 10,
                }
            ],
            "shelf_life_days": 180,
            "storage_instructions": "Store in a dry jar.",
            "batch_yield_g": 2000,
            "packaging_paise": 500,
            "fuel_paise": 100,
            "labour_paise": 200,
        },
    )
    assert res.status_code == 201
    return res.json()


def test_delete_unused_product_permanently_removes_it_and_persists(api):
    created = _create_unused_product(api, "Fresh Garam Masala")
    pid = created["id"]
    pack_id = created["pack_sizes"][0]["id"]

    # Also set a low-stock alert level on the unused product to verify config cleanup.
    assert api.put(f"/api/stock/levels/{pack_id}", json={"alert_below": 5}).status_code == 200

    res = api.delete(f"/api/products/{pid}")
    assert res.status_code == 200
    body = res.json()
    assert body["deleted"] is True
    assert body["id"] == pid

    # Permanently removed from products, pack_sizes, cost_settings, stock_alert_levels.
    with get_conn() as conn:
        assert conn.execute("SELECT 1 FROM products WHERE id = ?", (pid,)).fetchone() is None
        assert (
            conn.execute("SELECT 1 FROM pack_sizes WHERE product_id = ?", (pid,)).fetchone() is None
        )
        assert (
            conn.execute(
                "SELECT 1 FROM cost_settings WHERE pack_size_id = ?", (pack_id,)
            ).fetchone()
            is None
        )
        assert (
            conn.execute(
                "SELECT 1 FROM stock_alert_levels WHERE pack_size_id = ?", (pack_id,)
            ).fetchone()
            is None
        )

    # Disappears from active listings and stock levels, and cannot be fetched or ordered.
    assert all(p["id"] != pid for p in api.get("/api/products").json())
    assert api.get(f"/api/products/{pid}").status_code == 404
    assert all(row["product_id"] != pid for row in api.get("/api/stock/levels").json())
    assert all(ref.product_id != pid for ref in store.product_refs(1))
    assert (
        api.post(
            "/api/batches",
            json={"product_id": pid, "pack_size_id": pack_id, "qty": 5, "made_on": "2026-12-10"},
        ).status_code
        == 404
    )
    assert (
        api.post(
            "/api/orders",
            json={
                "buyer_name": "Test Buyer",
                "buyer_phone": "9900000099",
                "delivery_date": "2026-12-20",
                "items": [{"product_id": pid, "pack_size_id": pack_id, "quantity": 1}],
            },
        ).status_code
        == 404
    )

    # Fresh login ("refresh / new session") still does not see the deleted product.
    login = api.post(
        "/api/auth/login", json={"email": "lakshmi@example.com", "password": "demo1234"}
    )
    assert login.status_code == 200
    fresh_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assert all(p["id"] != pid for p in api.get("/api/products", headers=fresh_headers).json())


def test_delete_requires_authentication(api):
    res = api.delete("/api/products/3", headers={"Authorization": ""})
    assert res.status_code == 401


def test_seller_cannot_delete_another_sellers_product(api):
    # Seller 2 creates an unused product.
    seller2_headers = {"Authorization": f"Bearer {create_access_token(2)}"}
    res2 = api.post(
        "/api/products",
        headers=seller2_headers,
        json={
            "name": "Seller Two Spice",
            "veg": True,
            "ingredients": [
                {"name": "salt", "qty_per_batch": 1, "unit": "kg", "cost_per_unit_paise": 2000}
            ],
            "pack_sizes": [
                {"label": "100 g pack", "net_qty_g": 100, "mrp_paise": 5000, "units_per_batch": 10}
            ],
            "shelf_life_days": 90,
            "batch_yield_g": 1000,
        },
    )
    assert res2.status_code == 201
    seller2_pid = res2.json()["id"]

    # Seller 1 tries to delete Seller 2's product -> 404 and product stays intact.
    assert api.delete(f"/api/products/{seller2_pid}").status_code == 404
    assert api.get(f"/api/products/{seller2_pid}", headers=seller2_headers).status_code == 200

    # Seller 2 tries to delete Seller 1's unused product (Spiced Peanut Mix, id=3) -> 404.
    assert api.delete("/api/products/3", headers=seller2_headers).status_code == 404
    assert api.get("/api/products/3").status_code == 200


@pytest.mark.parametrize("bad_id", ["abc", "0", "-1", "1.5"])
def test_invalid_product_ids_are_rejected(api, bad_id):
    assert api.delete(f"/api/products/{bad_id}").status_code == 422


def test_nonexistent_product_and_repeated_delete_return_404(api):
    assert api.delete("/api/products/999999").status_code == 404

    created = _create_unused_product(api, "One-Time Product")
    pid = created["id"]
    assert api.delete(f"/api/products/{pid}").status_code == 200
    assert api.delete(f"/api/products/{pid}").status_code == 404


def test_product_with_batch_cannot_be_deleted(api):
    created = _create_unused_product(api, "Batch Protected Pickle")
    pid = created["id"]
    pack_id = created["pack_sizes"][0]["id"]

    batch_res = api.post(
        "/api/batches",
        json={"product_id": pid, "pack_size_id": pack_id, "qty": 10, "made_on": "2026-12-10"},
    )
    assert batch_res.status_code == 201
    batch_no = batch_res.json()["batch_no"]

    res = api.delete(f"/api/products/{pid}")
    assert res.status_code == 409
    assert "cannot be deleted" in res.json()["detail"].lower()

    # Product, batch, stock, and public QR verification remain completely intact.
    assert api.get(f"/api/products/{pid}").status_code == 200
    assert api.get(f"/api/batches/{batch_no}").status_code == 200
    assert api.get(f"/p/{batch_no}", headers={"Authorization": ""}).status_code == 200


def test_product_with_stock_adjustment_cannot_be_deleted(api):
    created = _create_unused_product(api, "Adjusted Stock Product")
    pid = created["id"]
    pack_id = created["pack_sizes"][0]["id"]

    batch = api.post(
        "/api/batches",
        json={"product_id": pid, "pack_size_id": pack_id, "qty": 5, "made_on": "2026-12-10"},
    ).json()
    assert (
        api.patch(
            f"/api/batches/{batch['id']}", json={"qty_left": 0, "reason": "spoilt"}
        ).status_code
        == 200
    )

    res = api.delete(f"/api/products/{pid}")
    assert res.status_code == 409
    assert api.get(f"/api/products/{pid}").status_code == 200
    assert any(h["batch_no"] == batch["batch_no"] for h in api.get("/api/stock/history").json())


def test_product_with_order_cannot_be_deleted_even_if_cancelled(api):
    created = _create_unused_product(api, "Ordered Product")
    pid = created["id"]
    pack_id = created["pack_sizes"][0]["id"]

    order_replies = api.post(
        "/api/orders",
        json={
            "buyer_name": "Kaveri Mart",
            "buyer_phone": "9900000077",
            "delivery_date": "2026-12-22",
            "items": [{"product_id": pid, "pack_size_id": pack_id, "quantity": 2}],
        },
    ).json()
    order_id = int(order_replies[0]["buttons"][0]["id"].split(":")[1])

    # Blocked while awaiting_confirm.
    assert api.delete(f"/api/products/{pid}").status_code == 409

    # Still blocked after order cancellation because historical order_items remain.
    assert api.post(f"/api/orders/{order_id}/cancel").status_code == 200
    assert api.delete(f"/api/products/{pid}").status_code == 409
    orders = api.get("/api/orders").json()
    saved_order = next(o for o in orders if o["id"] == order_id)
    assert saved_order["items"][0]["product"] == "Ordered Product"


def test_seeded_products_with_allocations_labels_and_qr_cannot_be_deleted(api):
    # Create & confirm an order for Mango Pickle (id=1) to produce real allocations, PDF & QR.
    order_replies = api.post(
        "/api/orders",
        json={
            "buyer_name": "Asha Stores",
            "buyer_phone": "9900000055",
            "delivery_date": "2026-12-20",
            "items": [{"product_id": 1, "pack_size_id": 1, "quantity": 2}],
        },
    ).json()
    order_id = int(order_replies[0]["buttons"][0]["id"].split(":")[1])
    assert api.post(f"/api/orders/{order_id}/confirm").status_code == 200
    assert api.delete("/api/products/1").status_code == 409
    assert api.delete("/api/products/2").status_code == 409

    # Mango Pickle and Rice Chakli remain intact, along with orders, labels, and QR page.
    assert api.get("/api/products/1").status_code == 200
    assert api.get("/api/products/2").status_code == 200
    saved_order = next(o for o in api.get("/api/orders").json() if o["id"] == order_id)
    assert len(saved_order["labels"]) >= 1
    batch_no = saved_order["labels"][0]["batch_no"]
    assert api.get(f"/p/{batch_no}", headers={"Authorization": ""}).status_code == 200

    # Spiced Peanut Mix (id=3) has no batches and no orders -> can be permanently deleted.
    assert api.delete("/api/products/3").status_code == 200
    assert api.get("/api/products/3").status_code == 404


def test_database_error_during_delete_rolls_back_atomically(api, monkeypatch):
    created = _create_unused_product(api, "Atomic Rollback Product")
    pid = created["id"]
    pack_id = created["pack_sizes"][0]["id"]

    real_get_conn = db_conn.get_conn

    class FailingConn:
        def __init__(self, inner):
            self._inner = inner

        def execute(self, sql, params=()):
            if "DELETE FROM products" in sql:
                raise sqlite3.OperationalError("simulated disk error")
            return self._inner.execute(sql, params)

        def __getattr__(self, name):
            return getattr(self._inner, name)

    monkeypatch.setattr("app.api.products.get_conn", lambda: FailingConn(real_get_conn()))

    with pytest.raises(sqlite3.OperationalError, match="simulated disk error"):
        api.delete(f"/api/products/{pid}")

    # Restore real connection and verify zero partial deletion happened.
    monkeypatch.setattr("app.api.products.get_conn", real_get_conn)
    with get_conn() as conn:
        assert conn.execute("SELECT 1 FROM products WHERE id = ?", (pid,)).fetchone() is not None
        assert (
            conn.execute("SELECT 1 FROM pack_sizes WHERE id = ?", (pack_id,)).fetchone() is not None
        )
        assert (
            conn.execute(
                "SELECT 1 FROM cost_settings WHERE pack_size_id = ?", (pack_id,)
            ).fetchone()
            is not None
        )


def test_existing_workflows_continue_after_deleting_a_product(api, monkeypatch):
    # Delete unused product 3, then verify creation, batching, ordering, labeling & QR work.
    assert api.delete("/api/products/3").status_code == 200
    assert all(item.product_id != 3 for item in low_stock.summary(1, "2026-12-16"))

    new_prod = _create_unused_product(api, "Amla Candy")
    batch = api.post(
        "/api/batches",
        json={
            "product_id": new_prod["id"],
            "pack_size_id": new_prod["pack_sizes"][0]["id"],
            "qty": 12,
            "made_on": "2026-12-10",
        },
    )
    assert batch.status_code == 201
    batch_no = batch.json()["batch_no"]
    assert api.get(f"/p/{batch_no}", headers={"Authorization": ""}).status_code == 200

    # Low-stock check excludes the deleted product and includes the newly created one.
    levels = low_stock.summary(1, "2026-12-16")
    assert all(item.product != "Spiced Peanut Mix" for item in levels)
    assert any(item.product == "Amla Candy" for item in levels)

    # Intake / order flow still works cleanly for Mango Pickle.
    monkeypatch.setattr(
        router,
        "run_intake",
        lambda text, products, today: IntakeResult(
            intent=IntakeIntent.new_order,
            items=[IntakeItem(product_id=1, pack_size_label="200 g jar", quantity=1)],
            buyer_name="Meera Mart",
            buyer_phone="919900000044",
            delivery_date="2026-12-21",
            confidence=0.95,
        ),
    )
    replies = api.post("/api/orders", json={"text": "Meera Mart wants 1 mango pickle 200g"}).json()
    order_id = int(replies[0]["buttons"][0]["id"].split(":")[1])
    assert api.post(f"/api/orders/{order_id}/confirm").status_code == 200
    assert api.post(f"/api/orders/{order_id}/approve").status_code == 200


def test_deleting_product_mid_whatsapp_draft_never_crashes(api, monkeypatch):
    phone = demo_seller_phone()
    monkeypatch.setattr(
        router,
        "run_intake",
        lambda text, products, today: IntakeResult(
            intent=IntakeIntent.not_an_order,
        ),
    )

    # 1. Active order draft waiting on pack -> delete product -> reply & PACK button are safe.
    created = _create_unused_product(api, "Draft Order Spice")
    pid = created["id"]
    pack_id = created["pack_sizes"][0]["id"]
    store.set_state(
        phone,
        "filling_order",
        {
            "draft": {
                "items": [
                    {"raw": "spice", "product_id": pid, "pack": None, "qty": 2, "price": None}
                ],
                "buyer_name": "Ramesh",
                "buyer_phone": "919900000002",
                "date": "2026-12-20",
                "today": "2026-12-16",
            },
            "asking": "pack",
            "item": 0,
        },
    )
    assert api.delete(f"/api/products/{pid}").status_code == 200

    out_pack_btn = router.handle_message(
        InboundMessage(
            phone=phone,
            kind=InboundKind.button,
            button_payload=f"PACK:{pack_id}",
            received_at="2026-12-16T10:00",
        )
    )
    assert out_pack_btn and "couldn't read" in out_pack_btn[0].text.lower()
    assert store.get_state(phone)[0] == "idle"

    # Re-enter filling_order with deleted product and send text reply.
    store.set_state(
        phone,
        "filling_order",
        {
            "draft": {
                "items": [
                    {"raw": "spice", "product_id": pid, "pack": None, "qty": 2, "price": None}
                ],
                "buyer_name": None,
                "buyer_phone": None,
                "date": None,
                "today": "2026-12-16",
            },
            "asking": "pack",
            "item": 0,
        },
    )
    out_text = router.handle_message(
        InboundMessage(
            phone=phone,
            kind=InboundKind.text,
            text="200 g pack",
            received_at="2026-12-16T10:01",
        )
    )
    assert out_text and "couldn't read" in out_text[0].text.lower()
    assert store.get_state(phone)[0] == "idle"

    # 2. Active stock-in draft (filling_stock & awaiting_stock_ok) after deletion.
    created2 = _create_unused_product(api, "Draft Stock Spice")
    pid2 = created2["id"]
    pack_id2 = created2["pack_sizes"][0]["id"]
    store.set_state(
        phone,
        "filling_stock",
        {
            "draft": {
                "product_id": pid2,
                "raw": "spice",
                "pack": None,
                "qty": None,
                "made_on": "2026-12-16",
                "today": "2026-12-16",
            },
            "asking": "pack",
        },
    )
    assert api.delete(f"/api/products/{pid2}").status_code == 200
    out_stock_text = router.handle_message(
        InboundMessage(
            phone=phone,
            kind=InboundKind.text,
            text="200 g pack",
            received_at="2026-12-16T10:02",
        )
    )
    assert out_stock_text and "couldn't read" in out_stock_text[0].text.lower()
    assert store.get_state(phone)[0] == "idle"

    store.set_state(
        phone,
        "awaiting_stock_ok",
        {
            "stock": {
                "product_id": pid2,
                "pack_size_id": pack_id2,
                "qty": 5,
                "made_on": "2026-12-16",
            }
        },
    )
    out_stock_ok = router.handle_message(
        InboundMessage(
            phone=phone,
            kind=InboundKind.button,
            button_payload="STOCK_OK:0",
            received_at="2026-12-16T10:03",
        )
    )
    assert out_stock_ok and "couldn't read" in out_stock_ok[0].text.lower()
    assert store.get_state(phone)[0] == "idle"

    # 3. Active MRP edit draft (awaiting_new_mrp & awaiting_price_ok) after deletion.
    created3 = _create_unused_product(api, "Draft Price Spice")
    pid3 = created3["id"]
    pack_id3 = created3["pack_sizes"][0]["id"]
    store.set_state(phone, "awaiting_new_mrp", {"product_id": pid3, "pack_ids": [pack_id3], "i": 0})
    assert api.delete(f"/api/products/{pid3}").status_code == 200

    out_mrp = router.handle_message(
        InboundMessage(
            phone=phone,
            kind=InboundKind.text,
            text="150",
            received_at="2026-12-16T10:04",
        )
    )
    assert out_mrp and "couldn't read" in out_mrp[0].text.lower()
    assert store.get_state(phone)[0] == "idle"

    out_price_btn = router.handle_message(
        InboundMessage(
            phone=phone,
            kind=InboundKind.button,
            button_payload=f"PRICE_OK:{pid3}",
            received_at="2026-12-16T10:05",
        )
    )
    assert out_price_btn and out_price_btn[0].text


def test_concurrent_delete_and_batch_creation_maintains_integrity(api):
    created = _create_unused_product(api, "Concurrent Spice")
    pid = created["id"]
    pack_id = created["pack_sizes"][0]["id"]

    from app.main import app

    def do_delete():
        with TestClient(app) as client:
            return client.delete(
                f"/api/products/{pid}",
                headers={"Authorization": api.headers["Authorization"]},
            ).status_code

    def do_batch():
        with TestClient(app) as client:
            try:
                return client.post(
                    "/api/batches",
                    headers={"Authorization": api.headers["Authorization"]},
                    json={
                        "product_id": pid,
                        "pack_size_id": pack_id,
                        "qty": 5,
                        "made_on": "2026-12-16",
                    },
                ).status_code
            except sqlite3.IntegrityError:
                return 409

    with ThreadPoolExecutor(max_workers=2) as pool:
        f_del = pool.submit(do_delete)
        f_bat = pool.submit(do_batch)
        del_status = f_del.result()
        bat_status = f_bat.result()

    # Either delete won (200 + batch rejected) or batch won (201 + delete blocked with 409).
    with get_conn() as conn:
        prod_exists = conn.execute("SELECT 1 FROM products WHERE id = ?", (pid,)).fetchone()
        batch_exists = conn.execute("SELECT 1 FROM batches WHERE product_id = ?", (pid,)).fetchone()

    if del_status == 200:
        assert bat_status in (404, 409, 422)
        assert prod_exists is None
        assert batch_exists is None
    else:
        assert del_status == 409
        assert bat_status == 201
        assert prod_exists is not None
        assert batch_exists is not None
