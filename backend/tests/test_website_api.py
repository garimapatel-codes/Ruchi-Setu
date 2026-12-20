"""Website API tests: real database, real tools; only the AI and label maker are faked."""

import pytest
from fastapi.testclient import TestClient

from app.db import conn as db_conn
from app.db.seed import seed
from app.models import (
    CertificateRead,
    FssaiType,
    IntakeIntent,
    IntakeItem,
    IntakeResult,
    LabelResult,
    StoryResult,
)
from app.orchestrator import product_setup, router
from app.security import create_access_token


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-characters")
    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "test.db"))
    seed()

    monkeypatch.setattr(
        product_setup,
        "run_story",
        lambda product, maker=None, place=None: StoryResult(product_id=product.id, note="Note."),
    )

    monkeypatch.setattr(
        router,
        "make_label",
        lambda item_id, batch_id: LabelResult(
            order_item_id=item_id,
            batch_id=batch_id,
            pdf_path=f"data/labels/{item_id}-{batch_id}.pdf",
            qr_url="http://localhost/p/x",
        ),
    )

    sent = []
    monkeypatch.setattr("app.api.orders.deliver", lambda msg, seller_phone=None: sent.append(msg))

    from app.main import app

    client = TestClient(app)
    client.headers["Authorization"] = f"Bearer {create_access_token(1)}"
    client.sent = sent
    return client


def test_login_required(api):
    assert (
        api.get(
            "/api/products",
            headers={"Authorization": "Bearer nope"},
        ).status_code
        == 401
    )


def test_products_come_with_real_cost(api):
    products = api.get("/api/products").json()
    mango = next(p for p in products if p["name"] == "Mango Pickle")
    cost = mango["pack_sizes"][0]["cost"]

    assert cost["total_paise"] > 0
    assert cost["mrp_paise"] == 12000


def test_add_product_from_form(api):
    body = {
        "name": "Lemon Pickle",
        "ingredients": [
            {
                "name": "lemons",
                "qty_per_batch": 4,
                "unit": "kg",
                "cost_per_unit_paise": 8000,
            },
            {
                "name": "salt",
                "qty_per_batch": 0.6,
                "unit": "kg",
                "cost_per_unit_paise": 2000,
            },
        ],
        "pack_sizes": [
            {
                "label": "200 g jar",
                "net_qty_g": 200,
                "mrp_paise": 11000,
                "units_per_batch": 25,
            }
        ],
        "shelf_life_days": 180,
        "packaging_paise": 1500,
        "fuel_paise": 300,
        "labour_paise": 800,
    }

    res = api.post("/api/products", json=body)

    assert res.status_code == 201
    product = res.json()
    assert product["story"] == "Note."
    assert product["pack_sizes"][0]["cost"]["total_paise"] == 3928
    assert api.post(f"/api/products/{product['id']}/confirm").json()["prices_confirmed"]


def test_product_without_shelf_life_is_refused(api):
    body = {
        "name": "X",
        "ingredients": [],
        "pack_sizes": [],
        "shelf_life_days": 0,
    }

    assert api.post("/api/products", json=body).status_code == 422


def test_stock_add_batch_and_lookup(api):
    before = api.get("/api/stock").json()
    assert all("days_left" in b and "product" in b for b in before)

    res = api.post(
        "/api/batches",
        json={
            "product_id": 1,
            "pack_size_id": 1,
            "qty": 30,
            "made_on": "2026-12-11",
        },
    )

    assert res.status_code == 201
    batch_no = res.json()["batch_no"]

    lookup = api.get(f"/api/batches/{batch_no}").json()
    assert lookup["qty_made"] == 30
    assert lookup["orders"] == []
    assert api.get("/api/batches/NOPE").status_code == 404


def test_typed_order_then_confirm_then_approve(api, monkeypatch):
    monkeypatch.setattr(
        router,
        "run_intake",
        lambda text, products, today: IntakeResult(
            intent=IntakeIntent.new_order,
            items=[
                IntakeItem(
                    product_id=1,
                    pack_size_label="200 g jar",
                    quantity=2,
                )
            ],
            buyer_name="Ramesh Stores",
            buyer_phone="919900000002",
            delivery_date="2026-12-20",
            confidence=0.9,
        ),
    )

    replies = api.post(
        "/api/orders",
        json={"text": "Ramesh wants 2 mango"},
    ).json()

    assert "Total ₹240" in replies[0]["text"]

    order_id = int(replies[0]["buttons"][0]["id"].split(":")[1])

    replies = api.post(f"/api/orders/{order_id}/confirm").json()
    assert any(r["kind"] == "document" for r in replies)

    replies = api.post(f"/api/orders/{order_id}/approve").json()
    assert "Sent to Ramesh Stores" in replies[-1]["text"]
    assert {m.to for m in api.sent} == {"919900000002"}

    orders = api.get(
        "/api/orders",
        params={"from": "2026-12-20", "to": "2026-12-20"},
    ).json()

    assert [o["status"] for o in orders] == ["approved"]
    assert orders[0]["total_paise"] == 24000


def test_orders_of_another_seller_are_hidden(api):
    assert api.post("/api/orders/99999/confirm").status_code == 404


def test_fssai_status_and_certificate_upload(api, monkeypatch):
    assert api.get("/api/seller/fssai").json()["ok_to_label"] is True

    monkeypatch.setattr(
        "app.api.fssai.read_certificate",
        lambda image: CertificateRead(
            fssai_number="21225017000421",
            fssai_type=FssaiType.basic_registration,
            valid_until="2026-03-31",
            confidence=0.9,
        ),
    )

    res = api.post(
        "/api/seller/certificate",
        files={"photo": ("c.png", b"img", "image/png")},
    )

    assert res.status_code == 200
    assert res.json()["manual_number_required"] is False

    status = res.json()["status"]
    assert status["ok_to_label"] is False
    assert status["not_expired"] is False


def test_low_confidence_certificate_requests_manual_number(api, monkeypatch):
    original = api.get("/api/seller/me").json()["fssai_number"]

    monkeypatch.setattr(
        "app.api.fssai.read_certificate",
        lambda image: CertificateRead(
            fssai_number="99999999999999",
            fssai_type=FssaiType.basic_registration,
            valid_until="2027-03-31",
            confidence=0.79,
        ),
    )

    res = api.post(
        "/api/seller/certificate",
        files={"photo": ("c.png", b"img", "image/png")},
    )

    assert res.status_code == 200
    assert res.json()["manual_number_required"] is True
    assert "enter your 14-digit FSSAI number manually" in res.json()["message"]

    # Low-confidence extraction must not overwrite the existing number.
    assert api.get("/api/seller/me").json()["fssai_number"] == original


def test_certificate_at_confidence_threshold_is_accepted(api, monkeypatch):
    monkeypatch.setattr(
        "app.api.fssai.read_certificate",
        lambda image: CertificateRead(
            fssai_number="21225017000421",
            fssai_type=FssaiType.basic_registration,
            valid_until="2027-03-31",
            confidence=0.8,
        ),
    )

    res = api.post(
        "/api/seller/certificate",
        files={"photo": ("c.png", b"img", "image/png")},
    )

    assert res.status_code == 200
    assert res.json()["manual_number_required"] is False
    assert res.json()["status"]["ok_to_label"] is True


def test_public_batch_page_has_no_buyer_details(api):
    batch_no = api.get("/api/stock").json()[0]["batch_no"]

    page = api.get(
        f"/p/{batch_no}",
        headers={"Authorization": ""},
    )

    assert page.status_code == 200
    assert batch_no in page.text
    assert "Lakshmi Home Foods" in page.text
    assert "Ramesh" not in page.text


def test_chat_endpoint(api):
    replies = api.post(
        "/api/chat",
        json={"text": "add product"},
    ).json()

    assert "Tell me about your product" in replies[0]["text"]
    assert api.post("/api/chat", json={}).status_code == 422


def test_product_from_website_form_survives_refresh(api):
    """Regression: a product added on the Products page must still be there
    after a page refresh (a fresh GET), in the shape the website sends."""
    body = {  # exactly what dashboard/src/pages/ProductsPage.jsx sends
        "name": "Ragi Cookies",
        "veg": True,
        "ingredients": [
            {
                "name": "ragi flour",
                "qty_per_batch": 1000,
                "unit": "g",
                "nutrition_key": "ragi_flour",
            },
            {"name": "jaggery", "qty_per_batch": 400, "unit": "g", "nutrition_key": "jaggery"},
        ],
        "pack_sizes": [
            {"label": "150 g pack", "net_qty_g": 150, "mrp_paise": 8000, "units_per_batch": 8}
        ],
        "shelf_life_days": 60,
        "storage_instructions": "Keep in an airtight container.",
        "batch_yield_g": 1200,
    }
    created = api.post("/api/products", json=body)
    assert created.status_code == 201

    # "Refresh": a brand-new request for the product list.
    names = [p["name"] for p in api.get("/api/products").json()]
    assert "Ragi Cookies" in names
    saved = api.get(f"/api/products/{created.json()['id']}").json()
    assert saved["pack_sizes"][0]["label"] == "150 g pack"


def _ragi(api):
    body = {
        "name": "Ragi Cookies",
        "veg": True,
        "ingredients": [
            {"name": "jaggery", "qty_per_batch": 400, "unit": "g", "nutrition_key": "jaggery"},
            {"name": "eggs", "qty_per_batch": 6, "unit": "pcs"},
        ],
        "pack_sizes": [
            {"label": "150 g pack", "net_qty_g": 150, "mrp_paise": 8000, "units_per_batch": 8}
        ],
        "shelf_life_days": 60,
        "batch_yield_g": 1200,
    }
    return api.post("/api/products", json=body).json()


def test_edit_prices_makes_costing_work(api):
    product = _ragi(api)
    pack = product["pack_sizes"][0]
    assert "error" in pack["cost"]  # no ingredient prices yet

    res = api.patch(
        f"/api/products/{product['id']}",
        json={
            "ingredient_prices": [
                {"index": 0, "cost_per_unit_paise": 6000},  # Rs 60 per kg
                {"index": 1, "cost_per_unit_paise": 700},  # Rs 7 per egg
            ],
            "packs": [{"id": pack["id"], "packaging_paise": 500, "mrp_paise": 9000}],
        },
    )
    assert res.status_code == 200
    updated = res.json()
    # 0.4 kg x 6000 + 6 x 700 = 6600 paise per batch / 8 packs = 825
    cost = updated["pack_sizes"][0]["cost"]
    assert cost["ingredients_paise"] == 825
    assert cost["total_paise"] == 1325
    assert updated["pack_sizes"][0]["mrp_paise"] == 9000
    assert updated["ingredients"][0]["unit"] == "kg"  # 400 g stored as 0.4 kg


def test_edit_allergens_and_lab_nutrition(api):
    product = _ragi(api)
    pid = product["id"]
    res = api.patch(
        f"/api/products/{pid}",
        json={"allergens": ["Egg", " gluten "], "allergens_confirmed": True},
    ).json()
    assert res["allergens"] == ["egg", "gluten"] and res["allergens_confirmed"]

    lab = {"energy_kcal": 450, "protein_g": 7, "total_fat_g": 18}
    res = api.patch(f"/api/products/{pid}", json={"lab_nutrition": lab}).json()
    assert res["nutrition"]["energy_kcal"] == 450 and res["nutrition_is_estimate"] is False

    res = api.patch(f"/api/products/{pid}", json={"use_ifct_estimate": True}).json()
    assert res["nutrition_is_estimate"] is True


def test_cannot_edit_another_sellers_product(api):
    assert api.patch("/api/products/9999", json={}).status_code == 404


def test_stock_correction_is_saved_and_logged(api):
    batch = api.get("/api/stock").json()[0]
    res = api.patch(
        f"/api/batches/{batch['id']}",
        json={"qty_left": batch["qty_left"] - 2, "reason": "2 broken"},
    )
    assert res.status_code == 200
    again = next(b for b in api.get("/api/stock").json() if b["id"] == batch["id"])
    assert again["qty_left"] == batch["qty_left"] - 2
    history = api.get("/api/stock/history").json()
    fix = next(h for h in history if h["kind"] == "corrected")
    assert fix["old_qty"] == batch["qty_left"] and fix["reason"] == "2 broken"
    assert api.patch(f"/api/batches/{batch['id']}", json={"qty_left": -1}).status_code == 422
    assert api.patch("/api/batches/99999", json={"qty_left": 1}).status_code == 404


def test_only_approved_orders_can_be_delivered(api):
    from app.db import get_conn

    order_id = api.get("/api/orders").json()[0]["id"]
    assert api.post(f"/api/orders/{order_id}/deliver").status_code == 409
    with get_conn() as conn:
        conn.execute("UPDATE orders SET status = 'approved' WHERE id = ?", (order_id,))
    assert api.post(f"/api/orders/{order_id}/deliver").status_code == 200
    order = next(o for o in api.get("/api/orders").json() if o["id"] == order_id)
    assert order["status"] == "delivered"


def test_forgot_and_reset_password(api, caplog):
    import re

    api.headers.pop("Authorization", None)
    unknown = api.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    known = api.post("/api/auth/forgot-password", json={"email": "lakshmi@example.com"})
    assert unknown.json() == known.json()  # never reveals who is registered

    token = re.search(r"token=([\w-]+)", caplog.text).group(1)
    bad = api.post("/api/auth/reset-password", json={"token": "x" * 30, "password": "newpass123"})
    assert bad.status_code == 400
    ok = api.post("/api/auth/reset-password", json={"token": token, "password": "newpass123"})
    assert ok.status_code == 200
    again = api.post("/api/auth/reset-password", json={"token": token, "password": "other12345"})
    assert again.status_code == 400  # one use only

    login = {"email": "lakshmi@example.com", "password": "newpass123"}
    assert api.post("/api/auth/login", json=login).status_code == 200


def test_cancel_order_from_website(api):
    from app.db import get_conn

    order_id = api.get("/api/orders").json()[0]["id"]
    with get_conn() as conn:
        conn.execute("UPDATE orders SET status = 'awaiting_confirm' WHERE id = ?", (order_id,))
    assert api.post(f"/api/orders/{order_id}/cancel").status_code == 200
    order = next(o for o in api.get("/api/orders").json() if o["id"] == order_id)
    assert order["status"] == "cancelled"
    assert api.post(f"/api/orders/{order_id}/cancel").status_code == 409


def test_demo_seller_phone_comes_from_env(tmp_path, monkeypatch):
    from app.db import conn as db_conn
    from app.db import get_conn
    from app.db.seed import seed

    monkeypatch.setattr(db_conn, "DB_PATH", str(tmp_path / "phone.db"))
    monkeypatch.setenv("DEMO_SELLER_PHONE", "+919812345678")
    seed()
    with get_conn() as conn:
        phone = conn.execute("SELECT phone FROM sellers WHERE id = 1").fetchone()[0]
    assert phone == "919812345678"


def test_demo_order_with_seeded_reservation_can_be_confirmed(api):
    """The demo data reserves stock for order 1; confirming it must not crash."""
    response = api.post("/api/orders/1/confirm")

    assert response.status_code == 200
    assert response.json()


def test_units_per_batch_is_computed_from_yield_and_cannot_be_spoofed(api):
    """Backend always derives units_per_batch = batch_yield_g // net_qty_g when yield is set."""
    body = {
        "name": "Millet Laddu",
        "veg": True,
        "ingredients": [
            {"name": "jaggery", "qty_per_batch": 1, "unit": "kg", "cost_per_unit_paise": 6000}
        ],
        "pack_sizes": [
            {
                "label": "200 g box",
                "net_qty_g": 200,
                "mrp_paise": 12000,
                "units_per_batch": 999,  # spoofed value must be ignored
            },
            {
                "label": "300 g box",
                "net_qty_g": 300,
                "mrp_paise": 17000,
                # omitted units_per_batch must also work
            },
        ],
        "shelf_life_days": 45,
        "batch_yield_g": 5000,
    }

    res = api.post("/api/products", json=body)
    assert res.status_code == 201
    saved = res.json()
    assert saved["pack_sizes"][0]["units_per_batch"] == 25  # 5000 // 200
    assert saved["pack_sizes"][1]["units_per_batch"] == 16  # 5000 // 300


@pytest.mark.parametrize(
    ("batch_yield_g", "net_qty_g"),
    [
        (0, 200),
        (-500, 200),
        (5000, 0),
        (5000, -100),
        (100, 200),  # yields 0 units
    ],
)
def test_units_per_batch_rejects_invalid_yield_or_net_qty(api, batch_yield_g, net_qty_g):
    body = {
        "name": "Invalid Yield Product",
        "veg": True,
        "ingredients": [{"name": "jaggery", "qty_per_batch": 1, "unit": "kg"}],
        "pack_sizes": [
            {
                "label": "200 g box",
                "net_qty_g": net_qty_g,
                "mrp_paise": 12000,
                "units_per_batch": 10,
            }
        ],
        "shelf_life_days": 30,
        "batch_yield_g": batch_yield_g,
    }
    assert api.post("/api/products", json=body).status_code == 422


def _create_short_peanut_order(api, buyer_name: str, qty: int, delivery_date: str) -> int:
    res = api.post(
        "/api/orders",
        json={
            "buyer_name": buyer_name,
            "buyer_phone": "9876543210",
            "delivery_date": delivery_date,
            "items": [{"product_id": 3, "pack_size_id": 4, "quantity": qty}],
        },
    )
    assert res.status_code == 200
    order_id = int(res.json()[0]["buttons"][0]["id"].split(":")[1])
    confirm = api.post(f"/api/orders/{order_id}/confirm")
    assert confirm.status_code == 200
    orders = {o["id"]: o for o in api.get("/api/orders").json()}
    assert orders[order_id]["status"] == "short"
    return order_id


def test_adding_stock_updates_short_order_to_awaiting_confirm(api):
    """Insufficient stock -> short; adding partial stock keeps short; enough -> awaiting_confirm."""
    from app.db import get_conn

    # 1. Place and confirm an order when stock is 0 (product 3, pack 4 has 0 batches in seed).
    order_id = _create_short_peanut_order(api, "Shortage Buyer", 10, "2026-12-22")

    # Also keep an unrelated order status (cancelled) and an unrelated short order (product 2).
    unrelated_short_id = (
        api.post(
            "/api/orders",
            json={
                "buyer_name": "Other Product Buyer",
                "buyer_phone": "9876543211",
                "delivery_date": "2026-12-23",
                "items": [{"product_id": 2, "pack_size_id": 3, "quantity": 50}],
            },
        )
        .json()[0]["buttons"][0]["id"]
        .split(":")[1]
    )
    unrelated_short_id = int(unrelated_short_id)
    api.post(f"/api/orders/{unrelated_short_id}/confirm")

    with get_conn() as conn:
        conn.execute("UPDATE orders SET status = 'cancelled' WHERE id = 1")

    # 2. Add insufficient stock (4 < 10) -> order stays 'short'.
    res = api.post(
        "/api/batches",
        json={"product_id": 3, "pack_size_id": 4, "qty": 4, "made_on": "2026-12-10"},
    )
    assert res.status_code == 201
    orders = {o["id"]: o for o in api.get("/api/orders").json()}
    assert orders[order_id]["status"] == "short"

    # 3. Add enough additional stock (6 -> total 10) -> moves to 'awaiting_confirm'.
    res2 = api.post(
        "/api/batches",
        json={"product_id": 3, "pack_size_id": 4, "qty": 6, "made_on": "2026-12-11"},
    )
    assert res2.status_code == 201

    # Fresh GET (simulating Orders page refresh) shows persisted 'awaiting_confirm'.
    orders = {o["id"]: o for o in api.get("/api/orders").json()}
    assert orders[order_id]["status"] == "awaiting_confirm"
    assert orders[unrelated_short_id]["status"] == "short"
    assert orders[1]["status"] == "cancelled"

    # 4. Seller can now confirm the recovered order without double-deducting stock.
    confirm_again = api.post(f"/api/orders/{order_id}/confirm")
    assert confirm_again.status_code == 200
    orders = {o["id"]: o for o in api.get("/api/orders").json()}
    assert orders[order_id]["status"] == "label_pending"
    with get_conn() as conn:
        negatives = conn.execute("SELECT COUNT(*) FROM batches WHERE qty_left < 0").fetchone()[0]
        total_left = conn.execute(
            "SELECT COALESCE(SUM(qty_left), 0) FROM batches WHERE product_id = 3"
        ).fetchone()[0]
    assert negatives == 0
    assert total_left == 0


def test_multiple_short_orders_do_not_overallocate_and_patch_correct_updates_short(api):
    """Multiple short orders never share the same inventory; PATCH /batches also re-evaluates."""
    from app.db import get_conn

    earlier_id = _create_short_peanut_order(api, "Earlier Buyer", 6, "2026-12-20")
    later_id = _create_short_peanut_order(api, "Later Buyer", 5, "2026-12-25")

    # Add 7 units: covers Earlier Buyer (6), leaves 1 — NOT enough for Later Buyer (5).
    batch_res = api.post(
        "/api/batches",
        json={"product_id": 3, "pack_size_id": 4, "qty": 7, "made_on": "2026-12-10"},
    )
    assert batch_res.status_code == 201
    batch_id = batch_res.json()["id"]

    orders = {o["id"]: o for o in api.get("/api/orders").json()}
    assert orders[earlier_id]["status"] == "awaiting_confirm"
    assert orders[later_id]["status"] == "short"

    # Inventory must never go negative or be double-allocated across both orders.
    with get_conn() as conn:
        batch_row = conn.execute(
            "SELECT qty_made, qty_left FROM batches WHERE id = ?", (batch_id,)
        ).fetchone()
        allocated_sum = conn.execute(
            "SELECT COALESCE(SUM(qty), 0) FROM order_allocations WHERE batch_id = ?", (batch_id,)
        ).fetchone()[0]
    assert batch_row["qty_left"] >= 0
    assert batch_row["qty_left"] + allocated_sum == batch_row["qty_made"]

    # Increasing remaining count on the batch via PATCH /api/batches/{id} covers Later Buyer too.
    patch_res = api.patch(
        f"/api/batches/{batch_id}",
        json={"qty_left": 5, "reason": "found extra jars"},
    )
    assert patch_res.status_code == 200
    orders = {o["id"]: o for o in api.get("/api/orders").json()}
    assert orders[earlier_id]["status"] == "awaiting_confirm"
    assert orders[later_id]["status"] == "awaiting_confirm"
